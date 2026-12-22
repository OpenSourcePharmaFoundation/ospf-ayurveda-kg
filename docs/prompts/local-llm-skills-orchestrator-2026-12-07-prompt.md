# Local LLM skills orchestrator

category: C
model: opus
effort: high
permissions: auto

Plan doc: `docs/todos/todo-local-llm-skills.md`. Writes `llm-build`, the skills index and
the README section on top of the fourteen skills that exist, then verifies them.
`llm-analysis-builder` was not written and is not written here.

Run with `claude-chain docs/prompts/local-llm-skills-orchestrator-2026-12-07-prompt.md --stop-on-fail`.

## Step 6 Master orchestrator and index with fourteen skills

<!-- BEGIN CHAIN-STEP-PREAMBLE -->
**Standard chain-step constraints — follow these before and during the task below:**

1. **Read `CLAUDE.md` and the plan doc first.** Read `CLAUDE.md` in full and
   obey it throughout. If this step (or the chain) references a plan, outline
   or to-do doc (usually under `docs/` or `data/`), read it in full before doing
   anything else. Follow what it establishes; do not rediscover or contradict it.
2. **Append a dated status section on completion.** When this step's work is
   done, append a status section to the referenced plan doc (e.g.
   `## Status — YYYY-MM-DD — step N: <name>`) recording what was done, what was
   verified, and anything the next step needs. Use today's real date. If the
   step has no plan doc, put the same summary in your final message instead.
3. **End your final message with a `result:` line.** The very last line must be
   `result: <one-line summary of what this step did>` — nothing after it, not a
   sign-off, not a question, not a tool tally. The chain reads that line to know
   the step finished. Without it the runner has to infer completion from how
   your closing sentence is phrased, which is what makes chains stall.
<!-- END CHAIN-STEP-PREAMBLE -->

**Plan doc:** `docs/todos/todo-local-llm-skills.md`. Read it in full first, including the
`## Status` sections earlier steps appended. You are carrying out **Step 6 — Master
orchestrator and index**.

**What this chain is for.** The project wants to replace its remote-LLM analysis pipelines
with a local AI network (`local-llm/local-ai-network-plan.md`). This chain writes sixteen
Claude Code skills that will later *build* that network, each by launching subagents in
parallel. Fourteen exist; you write the one that drives the others, and the index.
You write skills; you do not run them.

**Before you start,** check what is already done: `git log --oneline -15`,
`ls .claude/skills/ | grep '^llm-'`, and the plan doc's status sections (two earlier attempts
at this step stopped because they were told to wait for fifteen skills; that instruction is
withdrawn).

**Fourteen skills exist and that is what you build on.** `llm-analysis-builder` (Tier 3,
roadmap Phases D and H) was not written and **you must not write it**, in whole or in part,
and must not sketch its agent plan, prompts or contents inside `llm-build` or the index.
Treat it as a skill that is absent. If fewer than fourteen skills exist, record which are
missing and end with a `result:` line saying the step could not proceed.

**Read for context:** `local-llm/docs/agent-build-conventions.md`, **all fourteen**
`.claude/skills/llm-*/SKILL.md` in full, `local-llm/local-ai-network-plan.md` §10 (roadmap
and dependencies), `local-llm/README.md`, and `.claude/skills/drug-discovery-pipeline/SKILL.md`
(the project's model for an orchestrator that runs phases of parallel agents).

**What to deliver.**

1. `.claude/skills/llm-build/SKILL.md` — the master orchestrator, per the skill contract
   in plan doc Design §2 and its specification in Design §3. Specifics:
   - Modes `status`, `next`, `phase <letter>`, `all`, chosen from the text after the
     command.
   - It reads `local-llm/docs/build-status.md` and the newest
     `local-llm/data/readiness/*.json`, and applies a dependency graph. Build that graph
     from what the fourteen skills' `Preconditions` sections **actually say**, not only
     from the plan doc. Where they disagree with the plan doc's graph, the skills win;
     note the difference in your status section.
   - **Flattening** (convention C7): a spawned agent cannot be assumed able to spawn
     agents, so `llm-build` does not launch "an agent that runs a skill". For each
     unblocked skill it reads that skill's Parallel Agent Plan and Agent Prompt Templates
     and launches those workers itself, the workers of several skills in one message,
     then carries out each skill's Integration and Verification section. Say exactly how
     to keep file ownership disjoint across skills launched together, and include a table
     of which skills can safely run in the same wave.
   - All gated jobs from every skill go into one queue run through the compute gate,
     smallest first. It probes memory before each wave and between gated jobs, never
     launches more than six agents in a wave, and stops the build if the gate refuses or
     kills a job twice (convention C20).
   - **Chain mode** for builds too big for one session: use `/create-chain` to write a
     chain file with one step per skill for the user to launch with `claude-chain`. Each
     step is a full session and fans out by itself. The skill writes the chain file; it
     does not launch it.
   - It stops and reports rather than building past a failed exit criterion.
   - **A missing skill is a blocked phase, not something to improvise.** Before planning
     a wave, `llm-build` lists `.claude/skills/llm-*/` and, for any skill its graph names
     that is not there, marks the roadmap phases that skill would build as
     `BLOCKED — no builder skill` and tells the user. It never invents the missing
     skill's agents, and it does not launch a skill whose Preconditions depend on the
     blocked phase's output unless that skill documents a way to run without it (stub
     mode, gold fixtures). Today this applies to `llm-analysis-builder`: Phases D and H
     are blocked, and what that means for each downstream skill must be taken from what
     the fourteen skills' own Preconditions say.
2. `local-llm/docs/skills-index.md` — one table of all sixteen planned skills, with
   `llm-analysis-builder` shown as "not built" and no other detail about it (skill, what it
   builds, roadmap phase, number of parallel agents, G-class jobs, depends on, typical
   invocation), the dependency graph, and a "where to start" path for a fresh checkout
   (which begins with `/llm-readiness` or `/llm-build status`).
3. A short "Skills" section added to `local-llm/README.md` pointing at the index and the
   conventions doc. Add that section only; leave every other line of the file as it is.

Run a cold-read test of `llm-build` as the plan doc's "Steps" section describes: one fresh
subagent given only the skill path, asked what it would launch on a fresh checkout in
`next` mode, with which owned files, and what is ambiguous. Fix what it trips on.

**Check that must pass before you commit:**

```bash
python3 scripts/check_llm_skills.py
python3 scripts/check_llm_skills.py --expect-all
```

The first must exit 0 over fifteen skills. The second must report **exactly one** error,
`llm-analysis-builder: expected skill is missing`; that error is correct and stays. Fix
anything else either check flags. Do not change the linter to hide the missing skill.

**Memory safety is a hard requirement (convention C20, plan doc assumption 6a).** This Mac
has 24 GB and was already at memory-pressure "warning" with 9 GB of swap in use before any
model was loaded. The owner's instruction is that memory use must not snowball and consume
the machine. In every skill you write: each C- or G-class command is shown as a full gate
command (`python3 local-llm/tools/compute_lock.py run --name <job> --class <g|c> --need-gb <N> --timeout <s> [--on-exit "ollama stop <model>"] -- <command…>`);
the skill probes memory (`compute_lock.py probe`) before its first gated job; model and
configuration sizes climb smallest-first using measured peaks from
`local-llm/data/runtime/memory_log.jsonl`; a refusal or kill by the gate leads to "reduce
or report", never to a retry loop or a bare run; one language model is resident at a time;
and the skill ends by showing nothing is left loaded. A skill with no heavy work says so in
its Serial Compute section and still cites C20. You yourself run no gated job in this step.

**Rules.**
- Work directly on branch `local-llm-subproject`. Do not create a branch. No worktrees
  (`CLAUDE.md` forbids them). Do not push, do not open a PR.
- Do not install anything, download anything, create a venv, start Ollama or Neo4j, or run
  any model.
- Do not edit any existing non-`llm-` skill, `CLAUDE.md`, `requirements.txt`, anything
  under `data/` or `src/`, or the **repo-root** `README.md` (it has the user's uncommitted
  changes — do not stage or commit it; `local-llm/README.md` is a different file and is
  the one you edit).
- You cannot ask anyone a question. If the plan is unclear, choose the most reasonable
  reading, record the assumption in your status section, and carry on.

**Commit** when the check passes: only the files you created or changed, by explicit path,
plus the plan doc with your status section.

```bash
git add -- <paths>
git commit -m "feat: add llm-build orchestrator skill and local LLM skills index" -- <paths>
```

Conventional lower-case message, one line under 100 characters. **No AI attribution of any
kind.** Never `git add -A`, never a bare `git commit`, never `--no-verify`. Do not commit
the chain file under `docs/prompts/` or anything under `tmp/`.

-----[NEXT_PROMPT]-----
## Step 7 Verification of the orchestrator

model: sonnet
effort: high

<!-- BEGIN CHAIN-STEP-PREAMBLE -->
**Standard chain-step constraints — follow these before and during the task below:**

1. **Read `CLAUDE.md` and the plan doc first.** Read `CLAUDE.md` in full and
   obey it throughout. If this step (or the chain) references a plan, outline
   or to-do doc (usually under `docs/` or `data/`), read it in full before doing
   anything else. Follow what it establishes; do not rediscover or contradict it.
2. **Append a dated status section on completion.** When this step's work is
   done, append a status section to the referenced plan doc (e.g.
   `## Status — YYYY-MM-DD — step N: <name>`) recording what was done, what was
   verified, and anything the next step needs. Use today's real date. If the
   step has no plan doc, put the same summary in your final message instead.
3. **End your final message with a `result:` line.** The very last line must be
   `result: <one-line summary of what this step did>` — nothing after it, not a
   sign-off, not a question, not a tool tally. The chain reads that line to know
   the step finished. Without it the runner has to infer completion from how
   your closing sentence is phrased, which is what makes chains stall.
<!-- END CHAIN-STEP-PREAMBLE -->

**Plan doc:** `docs/todos/todo-local-llm-skills.md`. Read it in full first, including every
`## Status` section — in particular `step 7: final verification` of 2026-12-07, which
checked the fourteen skills that existed then. You are verifying what was added since:
`.claude/skills/llm-build/SKILL.md`, `local-llm/docs/skills-index.md` and the "Skills"
section of `local-llm/README.md`.

**Standing facts.** Fifteen `llm-*` skills should now exist. `llm-analysis-builder` (Tier 3,
Phases D and H) was not written. **Do not write it**, in whole or in part. Its absence is
expected and is to be reported, not repaired.

**Before you start,** check what is already done: `git log --oneline -10` and the plan
doc's status sections. If `llm-build` or the index is missing, record that and end with a
`result:` line saying so.

**Run these and record the output of each in your status section:**

```bash
python3 scripts/check_llm_skills.py; echo "exit=$?"
python3 scripts/check_llm_skills.py --expect-all; echo "exit=$?"
python3 local-llm/tools/compute_lock.py selftest
python3 local-llm/tools/compute_lock.py status
grep -L 'C20' .claude/skills/llm-*/SKILL.md
grep -n 'compute_lock.py run' .claude/skills/llm-*/SKILL.md | grep -v -- '--need-gb'
ls -d .claude/skills/llm-*/ | wc -l
git status --short
```

Expected: the first linter run exits 0; `--expect-all` reports exactly one error
(`llm-analysis-builder` missing); the self-test passes; `status` is free; both `grep`
commands print nothing; fifteen skill directories.

**Then check by reading** `llm-build`, the index and the README section against the
fourteen other skills and `local-llm/docs/agent-build-conventions.md`:

1. The dependency graph in `llm-build` and the table in the index agree with each skill's
   own `Preconditions` section. List every disagreement.
2. `llm-build` handles the absent skill honestly: Phases D and H are shown as blocked, no
   agent plan for the missing skill is invented, and downstream skills are launched only
   in the modes their own Preconditions allow without Tier 3.
3. Memory safety (convention C20) in `llm-build`: one queue for all gated jobs, smallest
   first, every gate command with `--class`, `--need-gb` and a timeout; a memory probe
   before each wave and between gated jobs; at most six agents per wave; the build stops
   after the gate refuses or kills a job twice; it ends by showing nothing is left loaded.
4. Flattening (convention C7): `llm-build` launches other skills' workers itself, keeps
   file ownership disjoint across skills launched together, and says which skills may
   share a wave.
5. Chain mode writes a chain file and does not launch it.
6. Every path `llm-build` and the index say exists today does exist.
7. The README edit added one section and changed nothing else
   (`git log -p -1 -- local-llm/README.md`).

**Fix small defects yourself** and re-run the linter. Record anything larger precisely.

**Write the final status section** (`## Status — <date> — step 7: verification of the
orchestrator`): the command outputs, what you checked and fixed, what remains open, and
the first command the owner should run to start using the skills.

**Rules.**
- Work directly on branch `local-llm-subproject`. Do not create a branch. No worktrees
  (`CLAUDE.md` forbids them). Do not push, do not open a PR.
- Do not install anything, download anything, create a venv, start Ollama or Neo4j, or run
  any model. Do not invoke any of the `llm-*` skills. The only gated jobs you run are the
  tiny ones inside the gate's own self-test.
- Never read `data/holdout/`, `data/processed-blinded-*/`, or any `UNBLINDING*` file.
- Do not edit any existing non-`llm-` skill, `CLAUDE.md`, `requirements.txt`, anything
  under `data/` or `src/`, or the repo-root `README.md`.
- You cannot ask anyone a question. If something is unclear, choose the most reasonable
  reading, record the assumption in your status section, and carry on.
- Do not say the feature is complete: one planned skill is missing.

**Commit** your fixes and the plan doc with its status section, by explicit path:

```bash
git add -- <paths>
git commit -m "docs: record verification of llm-build orchestrator and skills index" -- <paths>
```

Use `fix: …` instead if you changed skills. Conventional lower-case message, one line under
100 characters. **No AI attribution of any kind.** Never `git add -A`, never a bare
`git commit`, never `--no-verify`. Do not commit chain files under `docs/prompts/` or
anything under `tmp/`.
