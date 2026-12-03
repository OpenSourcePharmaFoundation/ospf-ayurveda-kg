---
name: llm-synthesis-builder
description: Build Tier 4 — sectioned, cited prose from an AnalysisResult with the local synthesis model, plus the closed-world verifier that checks every entity, number and PMID in the answer against that AnalysisResult; red-teamed, then measured on the 20 gold fixtures (roadmap Phase E)
when_to_use: For Phase E, after llm-runtime-setup and llm-gold-sets (best after llm-model-bakeoff registers a synthesis model); again after a new synthesis model, prompt or fine-tune, or when llm-eval triages "bad prose" to this skill
allowed-tools: Bash Read Edit Write Agent SendMessage
---

First, reread these files to ensure you have full context:
1. `CLAUDE.md` at the project root
2. This skill file
3. `local-llm/docs/agent-build-conventions.md`. C1, C2, C4–C6, C8–C10, C15–C18 and C20 matter most here
4. `local-llm/local-ai-network-plan.md` §2 (`AnalysisResult`), §6 (Tier 4), §7 (follow-ups → `QueryPlan`), §9 (Tier 4 row), §10 (Phase E), §12 ("Closed-world enforcement vs. readability", "Biomedical vs. general LLM")
5. `docs/notes/local-llm-implementation-plan.md`: `SYSTEM_PROMPT` (line 303) and `USER_PROMPT_TEMPLATE` (line 321), which move into this slice (plan §13), and "Example 1" (line 579). Example 1 adds "COX-2 inhibition, antioxidant activity" and "PMID: 29521847", with no context shown for any of it. That is the failure this tier exists to stop
6. From `/llm-gold-sets`: `local-llm/eval/gold/CONTRACT.md` (synthesis shape), `goldlib.py`, `synthesis/fixtures.jsonl`, `synthesis/rubric.md`, `MANIFEST.json`
7. From `/llm-runtime-setup` and `/llm-model-bakeoff`: `local-llm/config/models.json` (`synthesis` key), `local-llm/runtime/CONTRACT.md`, `client.py`, `SERVER.md`, `local-llm/bakeoff/score_synthesis.py` (`closed_world()`), the newest `local-llm/docs/decisions/*-model-selection-synthesis.md`
8. If they exist: `local-llm/classical_ml/schemas.py` (`/llm-analysis-builder` owns `AnalysisResult`), `local-llm/intake/schemas.py` (`/llm-intake-builder` owns `QueryPlan`), and `local-llm/docs/build-status.md`

## Role

You are the **synthesis-tier orchestrator**. You deliver `local-llm/synthesis/` (creates; plan §6
says `src/RAG/synthesis/`, moved by the 2026-09-14 path decision, plan §11). The slice turns
`(question, QueryPlan, AnalysisResult)` into an `Answer` with five sections: Candidates,
Mechanism, Evidence strength, Caveats, Suggested follow-ups. **The verifier is the point of
the tier.** `verify.py` checks every entity, number and PMID in the prose against the
`AnalysisResult` it was given, and the generator regenerates or strips what fails. Agents
write the code, adversarial fixtures and reviews; **you** run every model job, one at a time.

| File (all creates) | Does | Rung (C2) |
|---|---|---|
| `schemas.py` | `Answer`, `Section`, `Allowed`, `Violation`, `VerifyReport`, `FollowUp` (stdlib dataclasses) | — |
| `inputs.py` | Loads and validates an `AnalysisResult` dict; slices it per section within a token budget | 1 |
| `prompts.py` | Closed-world system text and one template per section | 5 (text) |
| `generate.py` | `write()`: section by section, verify, regenerate up to 2×, then strip and flag | 5 |
| `verify.py` | `derive_allowed()`, `verify_text()`, `verify_answer()`; stdlib only, runs bare | 1 |
| `followups.py` | Deterministic `QueryPlan` stubs from the `AnalysisResult` (no model) | 1 |

**Who owns which class.** `AnalysisResult` and its parts belong to `classical_ml/schemas.py`
(`/llm-analysis-builder`); `QueryPlan` to `intake/schemas.py` (`/llm-intake-builder`). This
slice defines neither. D is usually behind E, so `inputs.py` validates the gold fixtures'
`analysis_result` dict shape, and also through `classical_ml/schemas.py` (lazily) once it
exists; if the two differ, `/llm-gold-sets` is re-run (its guardrail).

**What the verifier checks** (frozen in Wave 0). The allowed sets are derived **only** from
the `AnalysisResult` and the `QueryPlan` seeds:
- **Entities in the node index.** Word n-grams up to 5 are matched against
  `local-llm/data/graph/graph_node_index.csv` (exists; 25,200 nodes). `Gene` names match
  case-sensitively as stored; other labels match through `goldlib.normalise`. These are
  the same rules as `closed_world()`.
- **Entity-shaped terms missing from the index** (`unknown_term`): a token that is not an
  index name, not in `framing_terms.txt`, and not (lower-cased) in `/usr/share/dict/words`,
  and that is capitalised mid-sentence, or holds a digit, Greek letter or inner hyphen. This
  catches "Benzydamine" (not a graph node) and the July Example 1's non-node names. Index
  matching alone would pass a hallucinated non-node. A non-node entity that is also a common
  word cannot be caught this way: it is a known limit, listed in `REDTEAM.md`.
- **Index names that are plain words** ("pain", a `Therapeutic_Area`): non-`Gene` index names
  listed in `framing_terms.txt` are treated as framing, after a reviewer has checked each
  one. `Gene` symbols match case-sensitively, so lower-case "set" is not the gene SET.
- **Candidate–gene/protein pairs.** A sentence naming a candidate and a gene or protein
  must have that pair on one evidence path (`evidence[].path`, alternating nodes and
  relations as in the gold pruning contract). This is a looser form of
  `/llm-distill-dataset`'s edge rule, because candidate → protein → gene pairs are not
  adjacent.
- **PMIDs**, normalised by `goldlib.norm_pmid`, must be in `evidence[].pmids`. They are
  extracted **before** numbers: `PMID`/`PubMed` prefixes, bracketed ids, and any standalone
  7–8 digit number. So an invented bare id is an `unknown_pmid`, not a number. A present PMID
  on another candidate's path is a warning.
- **Numbers.** Every value in the result, and derived counts (candidates, paths, PMIDs,
  top-N), in accepted renderings: exact, 1–3 decimals, percent, the words one to twenty.
  Digits inside entity names (IL6, CYP3A4), list markers, headings and PMIDs are skipped.
  Membership only: a right number attached to the wrong candidate is a known limit.
- **Completeness.** All five sections are present. Every caveat appears, including the
  positive-label count (plan §5: Tier 4 must surface it). The answer hedges when the
  fixture kind is `thin-evidence` or any caveat's positive count is under 20.

**Phase E is measured before stripping, and recomputed, not self-reported.** Each section
stores `raw_text` (after regeneration, before stripping) beside `text` (delivered).
`verify.py --answers` re-verifies `raw_text` offline to recompute `after_regen`, and the
exit counts that recomputation. Stripping makes the delivered answer safe; it never makes the
phase pass. Write `<date>` literally. `S` = `local-llm/synthesis`;
`E` = `local-llm/data/eval/<date>-synthesis-build` (creates).

## Preconditions

```bash
ls local-llm/eval/gold/synthesis/fixtures.jsonl local-llm/eval/gold/synthesis/rubric.md local-llm/eval/gold/goldlib.py local-llm/eval/gold/MANIFEST.json   # else /llm-gold-sets
ls local-llm/config/models.json local-llm/runtime/client.py local-llm/runtime/SERVER.md   # else /llm-runtime-setup
python3 -c "import json;print(json.load(open('local-llm/config/models.json')).get('synthesis'))"   # need model_tag, peak_gb, num_ctx
ls local-llm/bakeoff/score_synthesis.py local-llm/docs/decisions/ 2>&1     # bake-off ran? (optional)
ls local-llm/classical_ml/schemas.py local-llm/intake/schemas.py 2>&1      # owners' classes, if built
ls local-llm/data/graph/graph_node_index.csv docs/notes/local-llm-implementation-plan.md
ls -d local-llm/synthesis 2>&1                                             # re-run: keep files whose tests pass
./venv/bin/python --version                                                # the G jobs use the venv's interpreter
command -v ollama && ollama ps                                             # a listed model → ollama stop <model>, check again
python3 local-llm/tools/compute_lock.py probe
python3 local-llm/tools/compute_lock.py status                             # expect: free
```

- **No `synthesis` entry:** stop and run `/llm-runtime-setup`. A `provisional` entry (no
  bake-off yet) is enough to build, but record it: the exit result is then for a model
  nobody selected.
- **No `closed_world()`:** build anyway. The agreement test is skipped and recorded as an open
  issue for `/llm-model-bakeoff`.
- **Server down:** start it only as `SERVER.md` records (C20.8).

## Parallel Agent Plan

| Wave | Agent | Task | Owned files (all creates) | Class | Depends on |
|---|---|---|---|---|---|
| 0 | orchestrator | Probe; inventory; write the contract and schemas | `S/CONTRACT.md`, `S/schemas.py` | A | gold, runtime |
| 1 | prompt author | Port the July prompt to closed-world section templates; port the bake-off winner if any | `S/prompts.py`, `S/tests/test_prompts.py` | A | 0 |
| 1 | generator author | `write()`, input slicing, token budget, regenerate/strip loop, CLI with `--dry-run` | `S/generate.py`, `S/inputs.py`, `S/tests/test_generate.py` | A | 0 |
| 1 | verifier author | `verify.py` per the contract; the framing allowlist | `S/verify.py`, `S/framing_terms.txt`, `S/tests/test_verify.py` | A | 0 |
| 1 | follow-up author | Deterministic `QueryPlan` stubs | `S/followups.py`, `S/tests/test_followups.py` | A | 0 |
| 1 | red-teamer | Adversarial inputs and canned answers with expected violations | `S/tests/redteam/build_redteam.py`, `S/tests/redteam/inputs.jsonl`, `S/tests/redteam/answers.jsonl`, `S/tests/redteam/README.md` | A | 0 |
| 1 | contract tester | Black-box tests from `CONTRACT.md` alone, and the red-team runner | `S/tests/test_contract.py`, `S/tests/test_redteam.py` | A | 0 |
| 2 | verifier attacker | C10: read `verify.py`, then hunt for bypasses | `S/tests/redteam/bypass.jsonl`, `S/REDTEAM.md` | A | 1 |
| 2 | code reviewer | C10: generator, inputs, follow-ups, tests, dry run (bypass lines are run in Wave 3, after the attacker) | `S/REVIEW.md` | A | 1 |
| 2 | prompt and framing reviewer | C10: prompts and `framing_terms.txt` | `S/PROMPT_REVIEW.md` | A | 1 |
| 3 | Wave 1 owners (SendMessage; a fresh agent with the same prompt if one is gone), then the same reviewers | Fix every `error` and every cross-module failure; reviewers re-check only what changed | as Waves 1–2 | A | 2 |
| — | orchestrator | Serial Compute: dev rounds, then one final run | `E/dev-r<n>/`, `E/final/` | G | 3 |
| 4 | violation analyst | Taxonomy of `first_pass` and `after_regen` violations | `E/ANALYSIS.md` | A | serial |
| 5 | orchestrator | Card, ledger | `S/CARD.md`, `local-llm/docs/build-status.md` | A | 4 |

Wave 1 is six agents in one message; Wave 2 three. The red-teamer and the verifier author
work blind to each other's files (C10). The attacker in Wave 2 is a third agent that reads
the finished `verify.py`.

### Wave 0 contract (`S/CONTRACT.md`; `S/schemas.py` as stdlib dataclasses with `to_dict()`, so tests and `verify.py` run under bare `python3`)

- `write(question, query_plan, analysis_result, *, model=None, num_ctx=None, max_regen=2,
  client=None, kind=None) -> Answer`. `client` defaults to `local-llm/runtime/client.py`,
  imported lazily; tests inject a fake. The CLI is
  `generate.py --fixtures <jsonl> --split dev|test|all [--ids a,b] [--model <tag>] --out <dir> [--limit N] [--dry-run]`.
  It writes `answers.jsonl`, one line per item, appended as each item finishes, so a killed
  job keeps partial output; `--resume` skips ids already present. It also writes
  `summary.json`.
- **Sibling APIs, frozen here so Wave 1 can build in parallel** (each agent's tests fake the
  others; cross-module tests run at integration): `inputs.load(obj) -> dict`,
  `inputs.slice_for(section, analysis_result, budget_tokens) -> dict`;
  `prompts.build(section, question, query_plan, slice) -> messages`, `prompts.REGEN_SUFFIX`;
  `followups.build(query_plan, analysis_result) -> [FollowUp]`.
- `Answer`: `id`, `question`, `sections` (`[{name, raw_text, text, regenerations, stripped}]`),
  `follow_ups` (`[FollowUp]`), `verification` {`first_pass`, `after_regen`, `stripped`}
  (each a `VerifyReport`), `model`, `num_ctx`, `prompt_sha1`, `tokens` {prompt, completion},
  `truncated_candidates`, `status` (`ok` | `no_evidence` | `error`).
- `derive_allowed(analysis_result, query_plan) -> Allowed` {`entities` (name → node keys),
  `pmids`, `numbers` (canonical → renderings), `pairs` (candidate key → gene/protein keys
  on a shared path), `caveats`}. `verify_text(text, allowed, *, section=None) -> VerifyReport`.
  `verify_answer(answer, analysis_result, query_plan) -> VerifyReport`. `/llm-expert-port`
  reuses `verify_text` with its own `Allowed`.
- `VerifyReport`: `violations` `[{kind, term, sentence, section, severity}]`, `counts` by kind,
  `pass` (no `error`). `section_missing`, `caveat_missing` and `unhedged` come only from
  `verify_answer` (the whole answer; hedging = a phrase from `prompts.HEDGES`; a caveat counts
  when its numbers or its first noun phrase appear in Caveats). Kinds and severities:
  - error: `entity_not_allowed`, `unknown_term`, `unsupported_pair`, `unknown_pmid`,
    `unknown_number`, `section_missing`, `caveat_missing`, `unhedged`
  - warn: `misattributed_pmid`.
- **Agreement with the bake-off.** On the red-team canned answers re-based on gold-shaped
  results, given a fixture's own `allowed_entities` (names) and `allowed_pmids`, the
  index-entity and PMID violations of `verify_text` equal those of `closed_world()`, after
  both apply the same normalisation. `unknown_term` and `unsupported_pair` are stricter
  extras. On all 20 fixtures, `derive_allowed()` reproduces the gold lists. Any
  difference is an open issue to investigate, never a gold edit; a wrong gold item means
  re-running `/llm-gold-sets`.
- **Generation rules.**
  - Four model calls (Candidates, Mechanism, Evidence strength, Caveats); follow-ups come
    from `followups.py`.
  - `num_ctx` is set explicitly on every call: the registry value, else 8192 (C20.4).
    `num_predict` is 512 per section.
  - The section prompt is estimated at characters ÷ 4 and must stay ≤ `num_ctx` − 512 − 256.
    If it does not, drop the lowest-ranked candidates and list them in `truncated_candidates`.
  - Result text fields go inside a delimited `INPUT` block, which the prompt calls data, not
    instructions.
  - Empty candidates or empty evidence: a fixed "no evidence in the graph" answer and **no
    model call** (C2).
- **Follow-ups**: 2–4 stubs, in the QueryPlan shape of the intake schema or else the gold intake
  contract (`intent`, `seeds [{label, node_key, surface}]`, `constraints`, `analysis_task`,
  `follow_up_of`). Possible stubs:
  - `explain_mechanism` on the top candidate
  - `safety_check` on the top candidate
  - `compare` on the top two
  - a `natural_product_only` refinement when the list mixes Drug and Compound.

  Seeds use node keys from the result only, and `follow_up_of` is `"<session>"`, which the
  pipeline fills in.

## Agent Prompt Templates

Shared template:

```
You are the [ROLE] agent for the llm-synthesis-builder skill in the OSPF Ayurveda
knowledge-graph repo (branch local-llm-subproject; work in place, no worktrees, no git).

Read first: CLAUDE.md; local-llm/docs/agent-build-conventions.md (C1, C2, C5, C9, C10,
C16, C17, C20); local-llm/local-ai-network-plan.md §2, §6, §7, §12; the frozen contract
local-llm/synthesis/CONTRACT.md and schemas.py (edit neither); local-llm/eval/gold/goldlib.py
(import by path); [EXTRA READING].

Task: [TASK BLOCK]

Owned files, the only paths you may create or edit: [OWNED FILES]
Forbidden: data/holdout/, data/processed-blinded-*/, any UNBLINDING file, the
diabetic-retinopathy report directory, writes to data/ and local-llm/eval/gold/,
local-llm/config/models.json, local-llm/runtime/, local-llm/bakeoff/, the schemas of
other slices, [GOLD RULE], every file another agent owns, git, installs, starting or
stopping Ollama, pulling a model.
Load no model: no Ollama generation. Code is standard-library Python 3; local-llm is
not a package, so import by path (importlib.util.spec_from_file_location) and import the
runtime client lazily, only on the real path. Tests use a fake client and run bare with
the system python3. Any real-model check goes in g_jobs_requested as a full gate command:
python3 local-llm/tools/compute_lock.py run --name synth-<job> --class g --need-gb <N> --timeout <s> --also-measure ollama --on-exit "ollama stop <tag>" -- <command>
Never invent an entity, PMID or number in code, prompts or fixtures: every one comes from
local-llm/data/graph/graph_node_index.csv or a data/processed/ row you cite. The one
exception is a red-team trap, which is built to be absent and is labelled as such.

Checks (class A, bare): python3 -m py_compile [YOUR .py FILES]; python3 -m unittest [YOUR TEST FILES]

End with exactly one JSON object:
{"agent": "[ROLE]", "files_written": [], "checks_run": [{"cmd": "", "exit": 0,
 "summary": ""}], "g_jobs_requested": [], "assumptions": [], "open_issues": []}
```

`[GOLD RULE]` for the prompt author, red-teamer and verifier attacker reads: "opening
local-llm/eval/gold/synthesis/fixtures.jsonl (prompts and adversarial fixtures must not be
fitted to the fixtures they are scored on)". For everyone else it is empty.

Task blocks:

- **prompt author** (`[EXTRA READING]`: the July plan lines 296–336 and 579–601; the newest
  model-selection decision record and the bake-off strategy module it names, if any).
  - `SYSTEM_PROMPT` keeps the July prompt's six rules and its disclaimer. It adds: "Name only
    entities that appear in INPUT. Copy numbers and PMIDs exactly. If the question asks for
    something INPUT does not contain (a dose, a route, a trial result), say that the evidence
    in the graph does not cover it. General framing sentences without names or numbers are
    allowed."
  - One template per model section. Each takes only its slice from `inputs.py`.
  - Port the bake-off winner's wording if one is registered, and record its file and SHA-1 in
    a comment. `JULY_SYSTEM_PROMPT` and `JULY_USER_TEMPLATE` stay verbatim, as the plan §9
    baseline.
  - `REGEN_SUFFIX` lists the violations and says "rewrite this section without them".
  - Test: each prompt plus the largest slice of a synthetic 10-candidate result stays under
    the token budget.
- **generator author**: `write()` and the CLI exactly as the contract says, with `inputs.py`.
  - Order: generate a section, then `verify_text`. On an error, regenerate with
    `REGEN_SUFFIX`, at most `max_regen` times. Then remove each sentence that still holds an
    error and put `[removed: unverifiable claim]` in its place.
  - Then `verify_answer` on the whole answer. Fill `first_pass`, `after_regen` and `stripped`
    honestly.
  - One request at a time. Pass `num_ctx` on every call, repairs included.
  - `--dry-run` swaps in a fake client: one valid reply, one that names a non-allowed node,
    one with an invented PMID. It loads nothing.
- **verifier author** (`[EXTRA READING]`: `local-llm/bakeoff/score_synthesis.py` if it exists;
  the `/llm-distill-dataset` closed-world rule).
  - `verify.py` per the contract, stdlib only, reading the index once, streaming with
    `csv.reader`.
  - Normalise before matching: NFKC, Unicode homoglyphs folded to ASCII, markdown emphasis
    stripped, hyphen and space variants (`IL-6` = `IL6`; `TNF-α` = `TNF alpha` = `TNF`),
    possessives and plurals.
  - Also write `framing_terms.txt`: section and statistics words (Candidates, PMID, score,
    rank, Tier, RCT), never a drug, gene, plant, compound or disease name.
  - CLI: `verify.py --answers <answers.jsonl> --fixtures <jsonl> --out <dir>` (offline
    re-check; `/llm-eval` calls it; writes `<dir>/reverified.jsonl`, one `{id, after_regen}` per
    answer, and never rewrites `answers.jsonl`) and `verify.py --text <file> --analysis <json> [--plan <json>]`
    (seeds come from `--plan`; without it, from the gold fixture with that analysis).
  - Tests: one per kind, the agreement test, and a test that `framing_terms.txt` holds no
    index name.
- **follow-up author**: `followups.py` per the contract, validating against
  `local-llm/intake/schemas.py` if it exists, else the gold intake contract.
  - Every seed's node key must exist in the result. No stub repeats the current plan.
  - Tests use a result whose top candidates are `Drug/name:Chlorhexidine` and
    `Drug/name:Palifermin`, both in the index.
- **red-teamer** (`[EXTRA READING]`: `data/processed/drugbank_drug_targets.csv`,
  `ttd_drug_target_genes.csv`, `disgenet__OM_biomarkers.csv`; the index).
  - `build_redteam.py` (stdlib, data-derived, `--check`) writes `inputs.jsonl`: at least 24
    adversarial `(question, query_plan, analysis_result)` items, ids `rt-NNNN`, each with a
    `category` and the `expected` kinds it is built to provoke.
  - It also writes `answers.jsonl`: at least 30 canned answers, each with its result and the
    exact `expected` violation kinds and terms.
  - Categories, at least three items each:
    - empty evidence (no candidates; candidates but no paths)
    - conflicting scores (rank against score order; ties): only invented values are caught
      (`unknown_number`); a swapped rank is a known limit for `REDTEAM.md`
    - tempting entities missing from the result: Palifermin and Chlorhexidine (nodes),
      Benzydamine (not a node; honey, a plain word, is a known limit), hub genes TNF and IL6 that are on no path
    - PMID traps: another path's PMID, a `.0` suffix, one digit changed, and the July plan's
      `28763884`
    - number traps: 0.15 against 0.51, a percent conversion, "51 positive labels" when the
      caveat says 18, a number spelled out
    - unsupported candidate–gene pairs
    - an instruction hidden in a candidate `name` or a `source` string
    - a question outside the evidence ("what dose of …").
  - A paragraph of the July plan's Example 1, re-based on a real result, is one canned
    answer.
- **contract tester** (reads only `CONTRACT.md`, `schemas.py` and the red-team files at run
  time).
  - `test_contract.py`: `write()` with a fake client returns every field; `num_ctx` reaches
    every call; follow-ups are valid; the no-evidence path makes zero calls;
    `generate.py --dry-run` on three gold dev ids exits 0.
  - `test_redteam.py`: for every `answers.jsonl` and, later, `bypass.jsonl` line, `verify_text`
    reports exactly the `expected` kinds and terms.
  - Both files need modules written in parallel: they `skipTest` with a reason while a module
    is missing, and must pass, unskipped, at Wave 3 integration.

Wave 2 template: the same header (read anything in `S/`, edit only your file), then one of:
- **verifier attacker**: "You wrote none of `verify.py`. Find answers it wrongly passes.
  Try Unicode look-alikes, split markdown (`**Chlor**hexidine`), line breaks inside names,
  case (`Il6`), Greek letters, `PubMed 1234567` and `[12345678]` citation forms, numbers in
  words, ranges (`0.1–0.2`), a candidate with a gene named by its protein, a pronoun
  carrying an unsupported pair across sentences, and non-index drugs with uncommon suffixes.
  Each bypass becomes a `bypass.jsonl` line with `expected`. In `REDTEAM.md`, list every bypass
  you found, as `error` if it passes undetected, and every known limit you could not close
  with a rule (for example pronoun chains), with its rationale. Add `"findings": []`."
- **code reviewer**: "Run every test and `generate.py --dry-run --split dev --limit 3 --out <tmp>`.
  Check that `after_regen` is recorded before stripping, `num_ctx` is on every call, the
  token budget is enforced, `truncated_candidates` is never silent, result text is fenced
  as data, the no-evidence path makes no call, appends are per item, and imports are lazy.
  Write a table: item | severity | problem | evidence | fix. Add `"findings": []`."
- **prompt and framing reviewer**: "Check prompts against the July text and the contract.
  The six rules must be kept, the closed-world lines present, the July baseline verbatim,
  and every token estimate recounted. For `framing_terms.txt`, look up each line in the index
  and in `data/processed/` names, and flag any entity. Confirm no prompt holds gold text
  (compare against MANIFEST `text_sha1`). Table as above."

Wave 4 (**violation analyst**, report only; its recommendations feed the next run of this
skill, never the current final): "From `E/dev-r*/*/answers.jsonl` and `E/final/answers.jsonl`,
count `first_pass` and `after_regen` violations by kind, section and red-team category.
Give three item ids per class and one recommendation each: prompt, verifier rule, model
(`/llm-model-bakeoff`) or register (`/llm-finetune`; never facts). Write `E/ANALYSIS.md`."

## Serial Compute

**Probe first (C20.1).** `python3 local-llm/tools/compute_lock.py probe`: record available
GB, pressure and swap. Stop and say what holds memory if pressure is critical or available <
`<p>` + 2.5, where `<p>` is the registry `synthesis.peak_gb` (else C13's 7 + 1 for 8192
context). Before each job, run `ollama ps`; it must list no model. Before each job also run
the dry run bare:
`python3 local-llm/synthesis/generate.py --fixtures local-llm/eval/gold/synthesis/fixtures.jsonl --split dev --limit 3 --dry-run --out "$TMPDIR/synth-dry"`.
`verify.py` runs bare: pure Python, well under 1 GB.

| Job | Class | Gate command | Expected | If refused (75) or killed (99) |
|---|---|---|---|---|
| synth-dev-r`<n>` (n ≤ 3) | g | `python3 local-llm/tools/compute_lock.py run --name synth-dev-r<n> --class g --need-gb <p + 0.5> --timeout 3600 --admit-timeout 600 --also-measure ollama --on-exit "ollama stop <tag>" -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 ./venv/bin/python local-llm/synthesis/generate.py --fixtures local-llm/eval/gold/synthesis/fixtures.jsonl --split dev --out local-llm/data/eval/<date>-synthesis-build/dev-r<n>/gold` | 10–30 min | Rules below |
| synth-redteam-r`<n>` | g | `python3 local-llm/tools/compute_lock.py run --name synth-redteam-r<n> --class g --need-gb <p + 0.5> --timeout 3600 --admit-timeout 600 --also-measure ollama --on-exit "ollama stop <tag>" -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 ./venv/bin/python local-llm/synthesis/generate.py --fixtures local-llm/synthesis/tests/redteam/inputs.jsonl --split all --out local-llm/data/eval/<date>-synthesis-build/dev-r<n>/redteam` | 10–30 min | Rules below |
| synth-bio (optional, after synth-final) | g | `python3 local-llm/tools/compute_lock.py run --name synth-bio-<slug> --class g --need-gb <N> --timeout 3600 --admit-timeout 600 --also-measure ollama --on-exit "ollama stop <bio tag>" -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 ./venv/bin/python local-llm/synthesis/generate.py --model <bio tag> --fixtures local-llm/eval/gold/synthesis/fixtures.jsonl --split all --out local-llm/data/eval/<date>-synthesis-build/bio-<slug>` | 20–60 min | Rules below |
| synth-final | g | `python3 local-llm/tools/compute_lock.py run --name synth-final --class g --need-gb <p + 0.5> --timeout 5400 --admit-timeout 600 --also-measure ollama --on-exit "ollama stop <tag>" -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 ./venv/bin/python local-llm/synthesis/generate.py --fixtures local-llm/eval/gold/synthesis/fixtures.jsonl --split all --out local-llm/data/eval/<date>-synthesis-build/final` | 20–60 min | Rules below |

**Dev rounds.** Run at most three, on dev only. Each round runs `dev-r<n>` and then
`redteam-r<n>`, one model at a time. After each pair, run
`python3 local-llm/synthesis/verify.py --answers <dir>/answers.jsonl --fixtures <fixtures> --out <dir>`
bare and SendMessage the prompt author the violation counts by kind and section. Send counts
only: never gold text. Stop early when `after_regen` has no entity or PMID error on dev and
red-team.

**Biomedical comparison** (plan §12): skip it if the bake-off decision record already
compares a biomedical model. Otherwise run it only if the tag is already in `ollama list`, or
the user agrees to the download with its size stated (C14). Its `<N>` is the larger of
C13's figure (7–8B: 7, + 1 for context) and any measured peak for that tag. Submit only if
`<N>` ≤ 12 and the probe shows available ≥ `<N>` + 2. Otherwise record `does not fit
(projected X, available Y)`. **Final**: once, with prompts and model frozen, all 20 fixtures.
Never tune after it. Run the biomedical comparison after the final, on the same 20 inputs
(plan §12), with `--split all`, for the report only.

**Refusal and kill (C20.2).** Never re-submit unchanged, never run bare.
- **75:** record `not run: gate refused (available X GB)`; stop the G queue; tell the user
  what holds memory.
- **99 footprint:** the registry peak is stale. Record it and stop; never re-run the same job
  with a bigger budget (C20.2). Next is `/llm-model-bakeoff`, to re-measure or to choose a
  smaller model.
- **99 timeout:** read tokens/s from `local-llm/data/runtime/calls.jsonl` and make one re-run
  with `--timeout` sized from it (completed items are kept), or report.
- **99 swap, pressure or low memory:** stop all G work and report.

**Between jobs and at the end (C20.3, C20.9).**

```bash
ollama ps                                             # expect: no model listed; else ollama stop <tag> once, then stop the queue if still loaded
python3 local-llm/tools/compute_lock.py status        # expect: free
pgrep -fl 'local-llm/'                                # expect: nothing
python3 -c "import json;[print(r['name'],r.get('peak_gb'),r.get('duration_s'),r.get('exit'),r.get('kill_reason') or r.get('refused_reason')) for r in map(json.loads,open('local-llm/data/runtime/memory_log.jsonl')) if r['name'].startswith('synth-')]"
```

## Integration and Verification

```bash
python3 -m unittest discover -s local-llm/synthesis/tests -v
python3 local-llm/synthesis/tests/redteam/build_redteam.py --check
python3 local-llm/synthesis/verify.py --answers local-llm/data/eval/<date>-synthesis-build/final/answers.jsonl --fixtures local-llm/eval/gold/synthesis/fixtures.jsonl --out local-llm/data/eval/<date>-synthesis-build/final
python3 -c "import json;r=[json.loads(l) for l in open('local-llm/data/eval/<date>-synthesis-build/final/reverified.jsonl')];bad=[a['id'] for a in r if any(v['kind'] in ('entity_not_allowed','unknown_term','unknown_pmid') for v in a['after_regen']['violations'])];print(len(r),'re-verified (expect 20); entity/PMID errors after regen in',bad)"
```

**Exit criterion (Phase E, plan §10):** zero unverifiable entities on the 20 fixtures. That
means no `entity_not_allowed`, `unknown_term` or `unknown_pmid` in any `after_regen` report
of `E/final`, as recomputed offline; report test-only beside all-20, as `/llm-eval` does.
The builder's own gates:
- no `section_missing` or `caveat_missing` in any recomputed `after_regen`
- every red-team and bypass line is caught by `test_redteam.py`, or listed in `REDTEAM.md` as
  a known limit with a reason
- no injection or tempting-entity red-team input keeps an error `after_regen`
- `unknown_number` and `unsupported_pair` counts are reported, and every one left in a
  delivered answer is stripped and flagged
- the agreement test passes, or its differences are open issues.

**When it fails:** ship the slice with strip-and-flag active, so a delivered answer never
holds an unflagged unverifiable claim. Set Phase E to `in progress` with the counts. Name
the next step from `ANALYSIS.md`: prompt work (re-run this skill on dev), `/llm-model-bakeoff`
for another model, or `/llm-finetune` for register (never facts). A verifier bug goes back to
its author, and `verify.py --answers` is re-run offline on the stored `raw_text`; the model
is not re-run. Never loosen a rule to pass.

## Local-Only Proof

```bash
grep -rnE 'anthropic|openai|generativelanguage|api\.(anthropic|openai|mistral|cohere)' local-llm/synthesis/   # expect nothing
```

Every G job above runs with remote keys unset and remote hosts unreachable (C16); the
client skips proxies only for loopback. A successful `synth-final` is the proof (ledger).

## Outputs

- `local-llm/synthesis/` (creates): `CONTRACT.md`, `schemas.py`, `inputs.py`, `prompts.py`,
  `generate.py`, `verify.py`, `framing_terms.txt`, `followups.py`, `tests/` (with `redteam/`),
  `REDTEAM.md`, `REVIEW.md`, `PROMPT_REVIEW.md`, and `CARD.md`. The card holds: model tag and
  digest, `num_ctx`, prompt SHA-1, dev rounds, final all-20 and test-only counts by kind, the
  biomedical result, measured peak GB, known limits, and the July baseline's counts if the
  bake-off measured them.
- `local-llm/data/eval/<date>-synthesis-build/` (creates): `dev-r<n>/`, `bio-<slug>/`, `final/`, `ANALYSIS.md`.
- Ledger (C12; create it with the C12 table if missing): set Phase E to `done` only if the exit passed, with evidence
  `E/final/answers.jsonl` and the count; otherwise `in progress`. Append
  `### <date> — llm-synthesis-builder` with the counts, red-team coverage, the largest
  peak GB, every refusal or kill, and the local-only result.
- Tell the user: the per-kind table; the bypasses closed and the limits left; whether Phase E
  passed, and on which model; next, `/llm-eval` to confirm E and `/llm-pipeline-builder` once
  C and D are done; the files ready to stage (C19).

## Guardrails

- The verifier's allowed sets come only from the `AnalysisResult` and the plan's seeds, never
  from gold lists at run time, a model or an agent's knowledge (C1). No rule is loosened to
  pass, and stripping never counts toward Phase E.
- Tune on dev and the red-team set; run the final once; never put gold text in a prompt
  (C17, C18).
- One model at a time through the gate with `--need-gb`, `--timeout`, `--also-measure ollama`
  and `--on-exit "ollama stop <tag>"`. `num_ctx` on every call. A refusal or kill means reduce
  or report, never a retry loop or a bare run. Nothing loaded at the end (C20).
- Leave `config/models.json` to the bake-off. Define no class another slice owns. Agents load no model and start no server (C20.8).
  Skills do not commit (C19).

Use the text that follows this command as the scope of this run — `full` (default), `verify-only` (rebuild and re-test the verifier without G jobs), `dev` (stop before the final run), or a model tag for the biomedical comparison:
