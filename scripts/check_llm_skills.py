#!/usr/bin/env python3
"""Lint the .claude/skills/llm-* skills against the local LLM skill contract.

Checks every `.claude/skills/llm-*/SKILL.md` (or only those named with --only) against the
skill contract in docs/todos/todo-local-llm-skills.md, Design §2:

  - YAML frontmatter parses; `name` equals the directory; `description`, `when_to_use`
    and `allowed-tools` are present; `allowed-tools` includes Agent
  - the nine required `##` headings are present and in order
  - the file cites local-llm/docs/agent-build-conventions.md
  - the Parallel Agent Plan section contains a markdown table
  - the last non-empty line starts "Use the text that follows this command"
  - every llm-* skill name mentioned is one of the sixteen expected names
  - length is 120-450 lines (warning only)

Memory rules (convention C20):
  - every line containing `compute_lock.py run` also contains `--need-gb` and `--class`
  - a skill that mentions `ollama` anywhere also mentions `ollama stop` or `--on-exit`
  - every skill cites `C20`
  - no fenced code block runs `ollama run`, `ollama serve`, `mlx_lm` or a training script
    (`train*.py`) unless that block also contains `compute_lock.py` (`ollama ps`, `stop`,
    `list`, `show`, `pull` and `--help` lines are allowed)

A token counts as a skill reference only when written `/llm-<name>` or `` `llm-<name>` ``,
so `local-llm-subproject`, `local-llm/` and `local-llm-implementation-plan.md` are never
mistaken for skill names.

Usage:
    python3 scripts/check_llm_skills.py                      # every llm-* skill present
    python3 scripts/check_llm_skills.py --only llm-readiness,llm-eval
    python3 scripts/check_llm_skills.py --expect-all         # also require all 16 + support files
    ./ospf check_llm_skills [same options]

Prints one line per finding (ERROR or WARN) and exits 1 if there is any ERROR.
Standard library only.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO / ".claude" / "skills"
CONVENTIONS = "local-llm/docs/agent-build-conventions.md"

EXPECTED_SKILLS = (
    "llm-offload-audit",
    "llm-readiness",
    "llm-runtime-setup",
    "llm-gold-sets",
    "llm-distill-dataset",
    "llm-embedding-index",
    "llm-model-bakeoff",
    "llm-finetune",
    "llm-eval",
    "llm-intake-builder",
    "llm-subgraph-builder",
    "llm-analysis-builder",
    "llm-synthesis-builder",
    "llm-pipeline-builder",
    "llm-expert-port",
    "llm-build",
)

REQUIRED_HEADINGS = (
    "Role",
    "Preconditions",
    "Parallel Agent Plan",
    "Agent Prompt Templates",
    "Serial Compute",
    "Integration and Verification",
    "Local-Only Proof",
    "Outputs",
    "Guardrails",
)

# Files --expect-all requires besides the skills.
SUPPORT_FILES = (
    CONVENTIONS,
    "local-llm/tools/compute_lock.py",
    "local-llm/docs/skills-index.md",
)

CLOSING_PREFIX = "Use the text that follows this command"
MIN_LINES, MAX_LINES = 120, 450

# `/llm-name` (slash command or path segment) or `llm-name` in backticks. The name must
# start with a letter or digit, so `llm-*` and `llm-<name>` placeholders do not match.
# The negative lookbehind is belt and braces: the slash/backtick prefix already means a
# reference can never be the tail of `local-llm-...`.
_NAME = r"llm-[a-z0-9]+(?:-[a-z0-9]+)*"
SLASH_REF = re.compile(rf"(?<=/)(?<!local-)({_NAME})(?![\w-])")
BACKTICK_REF = re.compile(rf"(?<=`)(?<!local-)({_NAME})(?=`)")


# Commands that load a model or train, and so must run through the compute gate (C4, C20).
HEAVY_CMD = re.compile(
    r"\bollama\s+(?:run|serve)\b|\bmlx_lm\b|\btrain[\w-]*\.py\b", re.IGNORECASE
)


def bare_heavy_commands(lines: list[str]) -> list[tuple[int, str]]:
    """(line number, line) of heavy commands in fenced blocks that lack a gate command."""
    out: list[tuple[int, str]] = []
    block: list[tuple[int, str]] = []
    fenced = False
    for i, line in enumerate(lines, start=1):
        if line.lstrip().startswith("```"):
            if fenced:
                if not any("compute_lock.py" in ln for _, ln in block):
                    for n, ln in block:
                        if HEAVY_CMD.search(ln) and "--help" not in ln:
                            out.append((n, ln.strip()))
                block = []
            fenced = not fenced
            continue
        if fenced:
            block.append((i, line))
    return out


def skill_refs(text: str) -> set[str]:
    """Skill names referenced in `text` as `/llm-x` or `` `llm-x` ``."""
    return set(SLASH_REF.findall(text)) | set(BACKTICK_REF.findall(text))


def parse_frontmatter(lines: list[str]) -> tuple[dict[str, str] | None, int]:
    """Parse a flat `key: value` YAML block. Returns (fields, index after it)."""
    if not lines or lines[0].strip() != "---":
        return None, 0
    fields: dict[str, str] = {}
    for i, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            return fields, i + 1
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*?)\s*$", line)
        if not m:
            return None, 0
        value = m.group(2)
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        fields[m.group(1)] = value
    return None, 0


def h2_headings(lines: list[str]) -> list[tuple[int, str]]:
    """(line index, text) of every `## ` heading outside fenced code blocks."""
    out, fenced = [], False
    for i, line in enumerate(lines):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced and line.startswith("## "):
            out.append((i, line[3:].strip()))
    return out


def section(lines: list[str], heads: list[tuple[int, str]], title: str) -> list[str]:
    for n, (idx, text) in enumerate(heads):
        if text == title:
            end = heads[n + 1][0] if n + 1 < len(heads) else len(lines)
            return lines[idx + 1 : end]
    return []


def has_table(block: list[str]) -> bool:
    for a, b in zip(block, block[1:]):
        if a.strip().startswith("|") and re.match(r"^\s*\|?\s*:?-{3,}", b):
            return True
    return False


def check_skill(name: str, path: Path) -> list[tuple[str, str]]:
    findings: list[tuple[str, str]] = []
    err = lambda msg: findings.append(("ERROR", msg))  # noqa: E731
    warn = lambda msg: findings.append(("WARN", msg))  # noqa: E731

    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()

    fm, body_start = parse_frontmatter(lines)
    if fm is None:
        err("frontmatter missing or does not parse (expected --- key: value --- block)")
        fm = {}
    else:
        if fm.get("name") != name:
            err(f"frontmatter name {fm.get('name')!r} does not equal directory {name!r}")
        for key in ("description", "when_to_use", "allowed-tools"):
            if not fm.get(key):
                err(f"frontmatter field '{key}' missing or empty")
        tools = re.split(r"[\s,]+", fm.get("allowed-tools", ""))
        if not any(t == "Agent" or t.startswith("Agent(") for t in tools):
            err("allowed-tools does not include Agent")

    body = lines[body_start:]
    first = next((ln for ln in body if ln.strip()), "")
    if not first.startswith("First, reread"):
        warn("body does not open with a 'First, reread ...' block")

    heads = h2_headings(lines)
    titles = [t for _, t in heads]
    missing = [h for h in REQUIRED_HEADINGS if h not in titles]
    for h in missing:
        err(f"required heading '## {h}' missing")
    present = [t for t in titles if t in REQUIRED_HEADINGS]
    expected_order = [h for h in REQUIRED_HEADINGS if h in present]
    if present != expected_order:
        err(f"required headings out of order: {present}")
    for t in titles:
        if t not in REQUIRED_HEADINGS:
            warn(f"extra '## {t}' heading (contract lists exactly nine; use ### instead)")

    if CONVENTIONS not in text:
        err(f"does not mention {CONVENTIONS}")

    if "Parallel Agent Plan" in titles and not has_table(
        section(lines, heads, "Parallel Agent Plan")
    ):
        err("'## Parallel Agent Plan' has no markdown table")

    templates = "\n".join(section(lines, heads, "Agent Prompt Templates"))
    if templates and "g_jobs_requested" not in templates:
        warn("Agent Prompt Templates do not include the C9 return format")

    last = next((ln for ln in reversed(lines) if ln.strip()), "")
    if not last.startswith(CLOSING_PREFIX):
        err(f"last non-empty line does not start with '{CLOSING_PREFIX}'")

    for ref in sorted(skill_refs(text) - set(EXPECTED_SKILLS)):
        err(f"mentions unknown skill '{ref}'")

    # Memory rules (C20).
    for n, line in enumerate(lines, start=1):
        if "compute_lock.py run" in line and not (
            "--need-gb" in line and "--class" in line
        ):
            err(f"line {n}: 'compute_lock.py run' without --need-gb and --class on the line")
    if re.search(r"\bollama\b", text, re.IGNORECASE) and not (
        "ollama stop" in text or "--on-exit" in text
    ):
        err("mentions ollama but never 'ollama stop' or --on-exit (C20.3)")
    if "C20" not in text:
        err("does not cite C20 (memory safety)")
    for n, line in bare_heavy_commands(lines):
        err(f"line {n}: model-loading or training command outside a gate block: {line[:80]}")

    if not MIN_LINES <= len(lines) <= MAX_LINES:
        warn(f"{len(lines)} lines (expected {MIN_LINES}-{MAX_LINES})")

    return findings


def selftest() -> int:
    cases = {
        "branch `local-llm-subproject` and dir local-llm/gnn/": set(),
        "see docs/notes/local-llm-implementation-plan.md": set(),
        "docs/todos/2026-07-27-local-llm-todo.md": set(),
        "`local-llm-subproject`": set(),
        "run /llm-readiness then `llm-runtime-setup`.": {
            "llm-readiness",
            "llm-runtime-setup",
        },
        ".claude/skills/llm-eval/SKILL.md and .claude/skills/llm-*/": {"llm-eval"},
        "placeholder `llm-<name>` and prefix `llm-`": set(),
        "`llm-foo` is unknown": {"llm-foo"},
        "`llm-build`'s plan, /llm-build.": {"llm-build"},
    }
    bad = 0
    for text, want in cases.items():
        got = skill_refs(text)
        if got != want:
            bad += 1
            print(f"selftest FAIL: {text!r}: got {sorted(got)}, want {sorted(want)}")
    heavy_cases = [
        (["```bash", "ollama run qwen2.5:3b 'hi'", "```"], 1),
        (["```bash", "ollama ps", "ollama stop x", "ollama pull x", "```"], 0),
        (["```", "python3 local-llm/tools/compute_lock.py run --name t --class g \\", "  --need-gb 3 -- ollama run x", "```"], 0),
        (["```", "./venv/bin/python local-llm/gnn/train_relevance.py --help", "```"], 0),
        (["```", "./venv/bin/python local-llm/gnn/train_relevance.py", "```"], 1),
        (["ollama run x outside a fence is prose"], 0),
    ]
    for block, want in heavy_cases:
        got = len(bare_heavy_commands(block))
        if got != want:
            bad += 1
            print(f"selftest FAIL: heavy-command check on {block!r}: got {got}, want {want}")
    print("selftest: ok" if not bad else f"selftest: {bad} failure(s)")
    return 1 if bad else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--only", help="comma-separated skill names to check")
    ap.add_argument(
        "--expect-all",
        action="store_true",
        help="also fail if any of the 16 skills or the support files is missing",
    )
    ap.add_argument(
        "--selftest", action="store_true", help="test the skill-name matcher and exit"
    )
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()

    present = sorted(p.parent.name for p in SKILLS_DIR.glob("llm-*/SKILL.md"))
    findings: list[tuple[str, str, str]] = []

    if args.only:
        targets = [s.strip() for s in args.only.split(",") if s.strip()]
        for s in targets:
            if s not in EXPECTED_SKILLS:
                findings.append(("ERROR", s, "not one of the sixteen expected skill names"))
            if s not in present:
                findings.append(("ERROR", s, f".claude/skills/{s}/SKILL.md not found"))
        targets = [s for s in targets if s in present]
    else:
        targets = present

    for s in present:
        if s not in EXPECTED_SKILLS and (not args.only or s in targets):
            findings.append(("ERROR", s, "directory name is not one of the sixteen skills"))

    if args.expect_all:
        for s in EXPECTED_SKILLS:
            if s not in present:
                findings.append(("ERROR", s, "expected skill is missing"))
        for f in SUPPORT_FILES:
            if not (REPO / f).is_file():
                findings.append(("ERROR", "support", f"{f} is missing"))

    for s in targets:
        for level, msg in check_skill(s, SKILLS_DIR / s / "SKILL.md"):
            findings.append((level, s, msg))

    for level, who, msg in findings:
        print(f"{level:5} {who}: {msg}")
    errors = sum(1 for f in findings if f[0] == "ERROR")
    warnings = len(findings) - errors
    print(f"checked {len(targets)} skill(s): {errors} error(s), {warnings} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
