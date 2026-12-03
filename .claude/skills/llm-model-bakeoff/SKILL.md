---
name: llm-model-bakeoff
description: Choose the local model, prompt strategy and decoding settings for the intake and synthesis roles by measuring them on the gold dev split, smallest model first, with peak memory as a scored column
when_to_use: After llm-runtime-setup and llm-gold-sets, before llm-intake-builder or llm-synthesis-builder fix a model; when a newer model generation appears; or when llm-eval shows a model regression
allowed-tools: Bash Read Edit Write Agent SendMessage WebSearch WebFetch
---

First, reread these files to ensure you have full context:
1. `CLAUDE.md` at the project root
2. This skill file
3. `local-llm/docs/agent-build-conventions.md`. C1, C4, C5, C9, C10, C13–C15, C17, C18 and C20 matter most here
4. `local-llm/local-ai-network-plan.md` §3 (Tier 1 and its candidates), §6 (Tier 4 and its candidates), §9 (baselines), §12 ("SLM JSON reliability", "Biomedical vs. general LLM")
5. `local-llm/README.md` "Phase A status": an easy aggregate (AUC) disagreed with the task metric (MRR)
6. `local-llm/eval/gold/CONTRACT.md`, `goldlib.py`, `MANIFEST.json` (from `/llm-gold-sets`); the "Wave 0 contract" of `.claude/skills/llm-distill-dataset/SKILL.md` (`RouterOutput`)
7. `local-llm/config/models.json`, `local-llm/runtime/client.py`, and the Ollama server settings in `local-llm/runtime/SERVER.md` and `start_server.sh` (from `/llm-runtime-setup`); `local-llm/docs/build-status.md` if it exists

## Role

You are the **bake-off orchestrator**. You choose, **by measurement and not by reputation**,
the model, prompt strategy and decoding settings for two roles:

| Role | Job (plan) | Scored on | Baseline (plan §9) |
|---|---|---|---|
| `intake` | question → `RouterOutput` JSON (surfaces only; the deterministic linker assigns node keys, §3) | intent accuracy, surface P/R, constraint accuracy, JSON validity, latency, peak GB | `local-llm/eval/baselines/keyword_router.py` (from `/llm-gold-sets`) |
| `synthesis` | gold `AnalysisResult` fixture → sectioned, cited prose (§6) | entity + PMID violation rate, section completeness, caveat recall, tokens/s, peak GB | the same model with the July prompt (`docs/notes/local-llm-implementation-plan.md`, `SYSTEM_PROMPT` line 303 and `USER_PROMPT_TEMPLATE` line 321) |

Agents write the harness, scorers and prompts, verify tags and analyse failures. **You** run
every model-loading job, one model at a time, through the gate. No Tier 1 or 4 code here:
`llm-intake-builder` and `llm-synthesis-builder` port the winning prompt (C1).

**Candidates are starting points, not facts (C15).** Plan §3 and §6 (2026-09) named intake
`qwen2.5:3b-instruct`, `llama3.2:3b`, `phi4-mini`, `gemma3:4b`; synthesis `llama3.1:8b`,
`mistral-nemo:12b`, `qwen2.5:14b`, plus BioMistral-7B or Meditron. Newer generations may
supersede them: the verifier confirms tags on the web, you confirm each after pulling, and
a missing tag is `tag not found`, never guessed at.

**Memory (C13, C20).** On 2026-12-02 about 9 GB was available (9.2 GB of swap in use), and
the gate admits a job only when available ≥ `--need-gb` + 2: a 7–8B synthesis model would
not have fitted that day. **"Does not fit this machine" is a valid result**, recorded with
its figures; peak GB is a scored column. The gate sums `ps` RSS, which may not fully count
Metal-resident weights: after the first job compare its `peak_gb` with the probe's drop in
available memory, use the larger for every projection, and tell the user if the drop was
larger (the `--max-gb` kill may not fire; swap and pressure kills still protect).

**Client requirements.** `local-llm/runtime/client.py` (owned by `/llm-runtime-setup`) must
take chat `messages`, a per-call model override and per-call `options` (`num_ctx`,
`temperature`, `num_predict`), and return token counts. If it lacks any, stop and tell the
user to extend it there; do not edit it here. **Out of scope:** Ollama-served embedding
models (they need an embed entry point): record them as an open item in the decision record.

Write `<date>` literally (shell variables do not persist); `<slug>` = tag with `:`, `/` → `_`.

## Preconditions

```bash
ls local-llm/eval/gold/MANIFEST.json local-llm/eval/gold/goldlib.py local-llm/eval/gold/intake/ \
   local-llm/eval/gold/synthesis/fixtures.jsonl local-llm/eval/gold/synthesis/rubric.md \
   local-llm/eval/baselines/keyword_router.py                      # else /llm-gold-sets
ls local-llm/runtime/client.py local-llm/config/models.json       # else /llm-runtime-setup
ls docs/notes/local-llm-implementation-plan.md local-llm/data/graph/graph_node_index.csv
./venv/bin/python --version                                        # else /llm-runtime-setup (C14)
command -v ollama && ollama --version && ollama ps && ollama list  # ps must list no model
python3 local-llm/tools/compute_lock.py probe
python3 local-llm/tools/compute_lock.py status                     # expect: free
ls local-llm/data/datasets/intake_router/ 2>/dev/null              # optional few-shot source
```

- Server down: start it only with `local-llm/runtime/start_server.sh` (C20.8); confirm one
  loaded model, one parallel request, short keep-alive (C20.3). A model listed by
  `ollama ps`: `ollama stop <model>`, then check again.
- **Downloads (C14):** after Wave 1, show each candidate's download size and the total;
  one yes covers that list, a tag added later needs its own. Pull **just in time**.

## Parallel Agent Plan

`B` = `local-llm/bakeoff`; `E` = `local-llm/data/eval/<date>-bakeoff-<role>`.

| Wave | Agent | Task | Owned files (all creates) | Class | Depends on |
|---|---|---|---|---|---|
| 0 | orchestrator | Probe; check the client requirements; write the contract | `B/CONTRACT.md`, `B/schemas.py`, `B/grid.json` | A | gold sets, runtime |
| 1 | harness author | `run.py` with a `--dry-run` fake client; `collect.py` (the cross-model table) | `B/run.py`, `B/collect.py`, `B/tests/test_run.py` | A | 0 |
| 1 | intake scorer | `score_intake.py` | `B/score_intake.py`, `B/tests/test_score_intake.py` | A | 0 |
| 1 | synthesis scorer | `score_synthesis.py` with `closed_world()` | `B/score_synthesis.py`, `B/tests/test_score_synthesis.py` | A | 0 |
| 1 | prompt author 1 | `schema_only` (both roles); `graphrag_july` (synthesis baseline) | `B/prompts/intake_schema_only.py`, `B/prompts/synthesis_schema_only.py`, `B/prompts/synthesis_graphrag_july.py` | A | 0 |
| 1 | prompt author 2 | `few_shot` and `decomposed` (both roles) | `B/prompts/intake_few_shot.py`, `B/prompts/intake_decomposed.py`, `B/prompts/synthesis_few_shot.py`, `B/prompts/synthesis_decomposed.py` | A | 0 |
| 1 | candidate verifier (+web) | Current tags, sizes, quantisation, licence, context; smallest first | `B/candidates.json`, `B/CANDIDATES.md` | A | 0 |
| 2 | prompt reviewer | C10: gold leakage into few-shot examples (it alone reads gold text); distinct strategies; token fit | `B/prompts/REVIEW.md` | A | 1 |
| 2 | code reviewer | C10: harness, collector, scorers; tests and dry run | `B/REVIEW.md` | A | 1 |
| — | orchestrator | Serial step 1: pulls and the gated dev grid, smallest first; scoring; `collect.py` | `E/<slug>/`, `E/dev_table.csv` | G | 2 |
| 3 | intake analyst | Error taxonomy from dev failures; recommendation | `local-llm/data/eval/<date>-bakeoff-intake/ANALYSIS.md` | A | serial 1 |
| 3 | synthesis analyst | The same, for synthesis | `local-llm/data/eval/<date>-bakeoff-synthesis/ANALYSIS.md` | A | serial 1 |
| 3 | blind judge (optional) | Rubric scores for anonymised synthesis dev outputs, `remote-judged` | `local-llm/data/eval/<date>-bakeoff-synthesis/judge.jsonl` | A | serial 1 |
| — | orchestrator | Choose the winner on dev; serial step 2: one test job per role | `E/test/` | G | 3 |
| 4 | orchestrator | Decision records, registry, ledger | see Outputs | A | test |

Wave 1 is six agents in one message; Wave 3 two or three. Findings go back to the owner by SendMessage; the reviewer re-checks only what changed.

### Wave 0 contract (`B/CONTRACT.md`; `B/schemas.py` holds it as stdlib dataclasses, so the dry run works with the system `python3`)

- **Strategy module**: `ROLE`, `STRATEGY`, `answer(item, call) -> {"output": dict | str | None, "n_calls": int,
  "repaired": bool}`. `call(messages, schema=None)` is supplied by the harness and returns `{text,
  prompt_tokens, completion_tokens, latency_ms, repaired}`. Repair is the client's
  retry-with-repair; the harness records it. A strategy receives a **whitelist** of fields only.
  Intake gets `id` and `question`, plus `context_plan` converted to `RouterOutput`, so node keys
  never reach the model. Synthesis gets `id`, `question`, `query_plan` and `analysis_result`.
- **Gold → `RouterOutput`** (`schemas.gold_to_router`): `intent`; `surfaces` = the distinct
  `seeds[].surface` and `unlinked` strings, ordered by first case-insensitive position in the
  question (not found → last, in gold order); `constraints`; `analysis_task`; `is_follow_up` =
  `follow_up_of is not None`. If `local-llm/distill/` ships a converter, it must agree on every gold item.
- **`grid.json`**: `{role: {"strategies": [...], "settings": [{"id", "temperature", "num_ctx",
  "num_predict", "format": "schema" | "none"}]}}`. Start with intake `num_ctx` 4096,
  `num_predict` 512, temperature 0, `format` schema and none. Synthesis: `num_ctx` 8192,
  `num_predict` 2048, temperature 0 and 0.3, format none. At most 4 strategies × 2 settings per
  role. `format: none` wins over a strategy's schema. Raising `num_ctx` needs a measured peak.
- **Per model `E/<slug>/`**: `raw.jsonl`, one line per item × strategy × setting, appended as each
  completes. Fields: `run_id`, `role`, `model_tag`, `model_digest`, `strategy`, `settings_id`,
  `item_id`, `split`, `output`, `json_valid`, `repaired`, `n_calls`, `prompt_tokens`,
  `completion_tokens`, `latency_ms`, `truncated` (prompt tokens ≥ `num_ctx` − `num_predict`;
  scored as a failure), `error`. No gold field. The scorer writes `metrics.json` (a list of
  cells) and `cells.csv` there. `collect.py --eval-dir E --role <r>` joins every model's cells
  with that model's job `peak_gb` from `memory_log.jsonl` (peak is per job, so per model, not
  per cell) and its status, writing `E/dev_table.csv`.
- **Candidate statuses**: `ran`, `does not fit (projected)`, `refused by gate`, `killed
  (footprint|timeout|swap|pressure|low memory)`, `not attempted (larger than one that did not fit)`,
  `tag not found`.

## Agent Prompt Templates

Shared template:

```
You are the [ROLE] agent for the llm-model-bakeoff skill in the OSPF Ayurveda
knowledge-graph repo (branch local-llm-subproject; work in place, no worktrees, no git).

Read first: CLAUDE.md; local-llm/docs/agent-build-conventions.md (C1, C4, C5, C9, C10,
C15, C17, C20); local-llm/local-ai-network-plan.md [PLAN SECTIONS];
local-llm/bakeoff/CONTRACT.md and schemas.py; local-llm/eval/gold/CONTRACT.md and
goldlib.py (import by path; edit none of these); [EXTRA READING].

Task: [TASK BLOCK]

Owned files, the only paths you may create or edit: [OWNED FILES]
Forbidden: data/holdout/, data/processed-blinded-*/, any UNBLINDING file, the
diabetic-retinopathy report directory, writes to data/raw/, requirements.txt,
local-llm/config/models.json, local-llm/runtime/, [GOLD RULE], every file another
agent owns, git, installs, starting or stopping Ollama, pulling a model.
You may not load a model: no Ollama generation and no `ollama run`. Tests use the
harness's fake client and run bare with the system python3, so import the runtime
client lazily (only on the real path). Put any real-model check in g_jobs_requested
as a full gate command:
python3 local-llm/tools/compute_lock.py run --name bakeoff-<job> --class g --need-gb <N> --timeout <s> --also-measure ollama --on-exit "ollama stop <tag>" -- <command>
local-llm is not a package: import by path (importlib.util.spec_from_file_location).

Checks (class A, bare): python3 -m py_compile [YOUR .py FILES]; [CHECK COMMANDS]

End with exactly one JSON object:
{"agent": "[ROLE]", "files_written": [], "checks_run": [{"cmd": "", "exit": 0,
 "summary": ""}], "g_jobs_requested": [], "assumptions": [], "open_issues": []}
```

`[GOLD RULE]` for both prompt authors: "the text of local-llm/eval/gold/*/*.jsonl (you may
read MANIFEST.json, which holds hashes and keys, not text)". For everyone else it is empty.

Task blocks:

- **harness author** (check: `python3 -m unittest local-llm/bakeoff/tests/test_run.py`):
  `run.py --role <intake|synthesis> --model <tag> [--prompts all|name,…|path.py,…] [--grid
  local-llm/bakeoff/grid.json] [--settings <id>] [--gold <default per role>] --split
  <dev|test|all> --out <dir> [--limit N] [--dry-run]`. Read gold line by line and pass
  strategies only the whitelist. Make one request at a time (C20.3) and append to `raw.jsonl`
  as each completes, so a killed job keeps partial output. Take digest and size from
  `ollama list`'s ID and SIZE columns, confirming the columns at run time (C15). `--dry-run`
  swaps in a fake client returning canned valid, invalid and truncated replies, and loads
  nothing. Module paths in `--prompts` let `/llm-finetune` evaluate its own prompt. Also
  write `collect.py` per the contract.
- **intake scorer** (check: its unit test): `score_intake.py --raw <raw.jsonl> [--gold
  '<glob>'] [--baseline <metrics.json>] --out <dir>`. Compare `gold_to_router` with the output
  after `goldlib.normalise`. Report intent accuracy (micro and per intent), surface
  P/R/F1, constraint exact-match, `analysis_task` and `is_follow_up` accuracy, JSON validity
  before and after repair, truncation, and p50/p95 latency. Include the keyword baseline's
  row from `--baseline`.
- **synthesis scorer** (check: its unit test): `score_synthesis.py --raw … [--gold
  local-llm/eval/gold/synthesis/fixtures.jsonl] [--index local-llm/data/graph/graph_node_index.csv]
  --out <dir>`. `closed_world(text, fixture, index)` finds node names by word n-grams up to 5.
  `Gene` names match **case-sensitively, exactly as stored** (so `CAT` the gene is not "cat",
  and `Abca17` still matches). Other labels match through `goldlib.normalise`. PMIDs are read by
  `goldlib.norm_pmid`. Each must be in `allowed_entities` / `allowed_pmids`: **the violation rate
  counts entities and PMIDs** (Phase E). Numbers outside list markers, headings and matched
  entity names (IL6) that are not in `allowed_numbers` are reported separately as
  `number_flags`. Also report section completeness (Candidates, Mechanism, Evidence strength,
  Caveats, Suggested follow-ups; plan §6), caveat recall and tokens/s. `graphrag_july` cells
  get no section-completeness score: its instructions name different sections.
  `llm-synthesis-builder`'s `verify.py` should match `closed_world()`.
- **prompt author 1** (§3, §6): `schema_only` gives instructions + JSON schema for intake, and
  the five sections for synthesis. `graphrag_july` copies `SYSTEM_PROMPT` and
  `USER_PROMPT_TEMPLATE` verbatim. `{context}` is the fixture as plain lines: candidates with
  rank and score, evidence paths with PMIDs and source, then caveats. It is the baseline:
  do not improve it.
- **prompt author 2** (§3, §6): for `few_shot`, take 4–8 examples from the newest
  `local-llm/data/datasets/intake_router/*/train.jsonl` if it exists, else write them and tag
  them `remote-authored`. Each must have its `goldlib.text_sha1` outside `MANIFEST.json`
  `items` and `retired`, and no entity key in `test_split_keys`. The reviewer runs the
  text-similarity check. Synthesis few-shot uses one short example built from
  `data/processed/` rows. `decomposed`: intake makes two calls (intent + constraints, then
  surfaces); synthesis makes one call per section. Estimate prompt tokens (characters ÷ 4):
  intake under 2,000, synthesis under 6,000.
- **candidate verifier** (+web; check: `python3 -m json.tool local-llm/bakeoff/candidates.json`):
  start from the Role tags and find current successors. Verify on the Ollama library pages
  and model cards, not from memory: the tag, parameters, default quantisation, download GB,
  context length, licence, and JSON-schema `format` support. Set `est_need_gb` by C13: 4-bit
  3–4B 3; 7–8B 7; 12–14B 11; add 1 for synthesis at 8192 context. Anything over 12 is
  `excluded: over C13 ceiling`. Give 3–5 per role, ascending by download size. Put the URLs
  in `findings`.

Reviewer template (Wave 2): the same header with `[GOLD RULE]` empty (the reviewer edits
only its review file). Then:

```
You are an independent reviewer (C10) of [PATHS]; you wrote none of it. [Prompts: for
every few-shot example recompute the MANIFEST checks and character-trigram Jaccard
against every gold question (flag ≥ 0.8); confirm strategies see only the whitelist;
confirm the four strategies differ in kind; recount the token estimates.] [Code: run
every unit test, then `python3 local-llm/bakeoff/run.py --role intake --model fake
--split dev --limit 5 --dry-run --out <tmp>`, the scorer and collect.py on its output;
check per-item appends, truncation as failure, the gold_to_router order rule, and
case-sensitive Gene matching.] Write [REVIEW PATH] as a table: item | severity
(error|warn) | problem | evidence | fix. Add "findings": [] to your JSON.
```

Analyst template (Wave 3): the same header, then: "Read `[E]/dev_table.csv` and sample
up to 40 failed dev items per model's best cell from `[E]/*/raw.jsonl` (seed 13; all of them
if fewer). Intake classes: wrong intent, missed surface, extra surface, wrong constraint,
invalid JSON, truncated. Synthesis classes: invented entity, invented PMID, missing section,
caveat dropped, no hedging on `thin-evidence`. Write `[E]/ANALYSIS.md` with counts per class
per model, three item ids per class, and a recommendation. Can prompting close the gap, or
is it one for `/llm-finetune` (format and register only, never facts)? Add "findings": []."

Blind judge (optional; only when violation rates tie): "Given `rubric.md`, each dev fixture
and its answers labelled A, B, C… (model and strategy hidden), score each 1–5 on correct,
useful, appropriately hedged; write `judge.jsonl` lines `{item_id, label, scores,
provenance: "remote-judged"}`." The key stays in `E/judge_key.json`, unseen by the judge.
Judge scores only break ties; they never replace the plan §9 expert review (Phase J).

## Serial Compute

**Probe first (C20.1).** `python3 local-llm/tools/compute_lock.py probe`: record available GB,
pressure, swap. Critical pressure or under 5 GB available (smallest intake job 3 + 2
headroom): stop and tell the user what holds memory. `ollama ps` must list nothing.

**Step 1: the dev grid.** You run every job, one at a time: intake candidates smallest
first, then synthesis smallest first; the two roles are never resident together (C20.3).

| Job | Class | Gate command | Expected | If refused (75) or killed (99) |
|---|---|---|---|---|
| pull `<tag>` (just in time) | none: download, no load | `ollama pull <tag>`, then `ollama show <tag>` and `ollama list`; correct `candidates.json` | minutes | Missing: `tag not found`, next candidate |
| bakeoff-intake-`<slug>` | g | `python3 local-llm/tools/compute_lock.py run --name bakeoff-intake-<slug> --class g --need-gb <N> --timeout 1800 --admit-timeout 600 --also-measure ollama --on-exit "ollama stop <tag>" -- ./venv/bin/python local-llm/bakeoff/run.py --role intake --model <tag> --split dev --out local-llm/data/eval/<date>-bakeoff-intake/<slug>` | 5–20 min | Rules below |
| bakeoff-synthesis-`<slug>` | g | `python3 local-llm/tools/compute_lock.py run --name bakeoff-synthesis-<slug> --class g --need-gb <N> --timeout 5400 --admit-timeout 600 --also-measure ollama --on-exit "ollama stop <tag>" -- ./venv/bin/python local-llm/bakeoff/run.py --role synthesis --model <tag> --split dev --out local-llm/data/eval/<date>-bakeoff-synthesis/<slug>` | 20–90 min | Rules below |

After each job, score and collect bare (pure Python, under 1 GB). Run
`python3 local-llm/bakeoff/score_<role>.py --raw <dir>/raw.jsonl --out <dir>` (intake adds
`--baseline` with the dev baseline metrics), then
`python3 local-llm/bakeoff/collect.py --eval-dir local-llm/data/eval/<date>-bakeoff-<role> --role <role>`.
The keyword baseline runs once per split, stdlib and bare:
`python3 local-llm/eval/baselines/keyword_router.py --gold 'local-llm/eval/gold/intake/*.jsonl' --split dev --out local-llm/data/eval/<date>-keyword-baseline-dev`
(and `--split test` into `…-keyword-baseline`).

**Climb, do not leap (C20.5). Every candidate is checked before it is submitted, including
each role's first.** Its `--need-gb` is the larger of its `est_need_gb` and any measured
peak for that tag (any `memory_log.jsonl` line whose name contains the slug, and the
registry `peak_gb` when that tag is registered, which can exceed the gate's RSS). For a later
candidate in the **same role**, it is also at least `previous peak × next size ÷ previous
size + 0.5` (download sizes). Read peaks by name:
`python3 -c "import json;[print(r['name'],r.get('peak_gb'),r.get('exit'),r.get('kill_reason') or r.get('refused_reason')) for r in map(json.loads,open('local-llm/data/runtime/memory_log.jsonl')) if r['name'].startswith('bakeoff-')]"`.
Run `probe`, and submit only if need ≤ 12 **and** available ≥ need + 2. Otherwise record
`does not fit (projected X GB, available Y GB)` and mark the larger candidates in that role
`not attempted`, without pulling them. With about 9 GB available, expect the first 7–8B
synthesis candidate to stop here. That is the result, not a failure of the skill.

**Between jobs.** The `--on-exit` hook unloads. Confirm `ollama ps` lists nothing. If not,
run `ollama stop <tag>` once and check again. If it is still loaded, stop the bake-off and
report. Never load the next model on top of it.

**Refusal and kill (C20.2).** Never re-submit unchanged and never run bare.
- **75:** record `refused by gate` with the probe figures; stop that role's climb. The user
  may free memory and re-run with `resume <role> from <tag>`.
- **99 footprint:** the logged peak was cut off at `--max-gb` (need × 1.25), a lower bound.
  **One** re-run, only with a smaller configuration: a copy of `grid.json` with `num_ctx`
  halved (`--grid`), into `E/<slug>-ctx<N>/`, with `--need-gb` = that `--max-gb`, if ≤ 12 and
  the probe fits. Otherwise record `killed (footprint)` and stop the climb.
- **99 timeout:** too slow at this grid; record `killed (timeout)` with its tokens/s and
  stop the climb (a larger model is slower). **99 swap, pressure or low memory:** stop the
  whole bake-off and report.

**Choosing the winner: on dev only**, from `E/dev_table.csv` and Wave 3.
- Intake: JSON validity after repair ≥ 0.98 and zero truncation are gates, not selectors
  (nearly every model passes them, as AUC was high for every model in Phase A). Rank on
  intent accuracy, then worst per-intent accuracy, surface F1, lower peak GB, p95 latency.
- Synthesis: lowest entity + PMID violation rate, then section completeness, caveat
  recall, judge mean (if run), lower peak GB, tokens/s. About 7 dev fixtures: one fixture
  is noise, so prefer the smaller model.

**Step 2: test, once per role**, winning cell only (synthesis adds the July baseline on the
same loaded model); score it bare into `…/test/` as in step 1:

| Job | Class | Gate command | Expected | If refused (75) or killed (99) |
|---|---|---|---|---|
| bakeoff-`<role>`-test | g | `python3 local-llm/tools/compute_lock.py run --name bakeoff-<role>-test --class g --need-gb <winner peak + 0.5> --timeout 3600 --admit-timeout 600 --also-measure ollama --on-exit "ollama stop <tag>" -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 ./venv/bin/python local-llm/bakeoff/run.py --role <role> --model <tag> --prompts <winning strategy>[,synthesis_graphrag_july] --settings <id> --split test --out local-llm/data/eval/<date>-bakeoff-<role>/test` | 5–40 min | Report; never pick another winner on test |

**Leave nothing behind (C20.9).**

```bash
python3 local-llm/tools/compute_lock.py status        # expect: free
ollama ps                                             # expect: no model listed
pgrep -fl 'local-llm/'                                # expect: nothing
```

## Integration and Verification

```bash
python3 -m unittest discover -s local-llm/bakeoff/tests -v
python3 local-llm/bakeoff/run.py --role synthesis --model fake --split dev --limit 3 --dry-run --out "$TMPDIR/bakeoff-dry"
ls local-llm/data/eval/<date>-bakeoff-intake/dev_table.csv local-llm/data/eval/<date>-bakeoff-intake/test/metrics.json
ls local-llm/data/eval/<date>-bakeoff-synthesis/dev_table.csv local-llm/data/eval/<date>-bakeoff-synthesis/test/metrics.json
```

Then:
1. Write `local-llm/docs/decisions/<date>-model-selection-<role>.md` (creates) per role:
   the candidates table (tag, digest, download GB, quantisation, licence, status, peak GB);
   the dev table, the winner and why; test metrics beside the baseline; the Wave 3
   taxonomy; a **Gap** section against Phase C (≥ 90 % intent accuracy and above the keyword
   baseline) or Phase E (zero unverifiable entities); a line reading exactly
   `meets_exit: true` or `meets_exit: false`; open items (Ollama embedding models); the next step.
2. Update only the `intake` / `synthesis` key of `local-llm/config/models.json` (shared, C5):
   `runtime: "ollama"`, `model_tag`, `digest`, `quantisation`, `num_ctx`, `num_predict`,
   `temperature`, `format`, `keep_alive: "30s"`, `prompt_module`, `tokens_per_s`, `peak_gb`
   (the measured job peak; other skills read this key), `peak_measured_at_num_ctx` (the
   runtime client reads it), `dev_metrics`, `test_metrics`, `meets_exit`,
   `date_chosen`, `decision_record`, and `previous` (the replaced entry, whole).

**Exit criterion** (of this skill): each role has a winner chosen on dev and reported once
on test beside its baseline, or a record that no candidate fits this machine; every
candidate has a status and every job that ran a peak GB. When it fails: if no intake
candidate beats the keyword baseline on test, register nothing for intake. If the winner
misses its phase exit, set `meets_exit: false`; next is `/llm-distill-dataset` → `/llm-finetune`.

## Local-Only Proof

```bash
grep -rnE 'anthropic|openai|generativelanguage|api\.(anthropic|openai|mistral|cohere)' local-llm/bakeoff/   # expect nothing
```

The test job runs with remote keys unset and remote hosts unreachable (C16): its success
is the proof; record it in the ledger. The blind judge is build-time, `remote-judged`.

## Outputs

- `local-llm/bakeoff/` (creates): `CONTRACT.md`, `schemas.py`, `grid.json`, `run.py`, `collect.py`,
  scorers, `prompts/*.py`, `candidates.json`, `CANDIDATES.md`, reviews, `tests/`.
- `local-llm/data/eval/<date>-bakeoff-<role>/` (creates): per-model `raw.jsonl`, `metrics.json`
  and `cells.csv`; `dev_table.csv`, `test/`, `ANALYSIS.md`; `judge.jsonl` and
  `judge_key.json` if the judge ran. Also the keyword-baseline directories.
- The decision records and the registry keys.
- Ledger (C12): append `### <date> — llm-model-bakeoff` to `local-llm/docs/build-status.md`
  (create it with the C12 phase table if missing). Include the winners with dev and test
  against the baseline, `meets_exit`, the largest peak GB, every refusal or kill, and the
  local-only proof.
- Tell the user: the per-role table with peak GB; which candidates did not fit and what
  would free room; the pulled models they may remove (ask before `ollama rm`); the files
  ready to stage (C19). Next: `/llm-intake-builder` and `/llm-synthesis-builder`, or
  `/llm-distill-dataset` → `/llm-finetune` if `meets_exit` is false.

## Guardrails

- Every model load goes through the gate with `--need-gb`, `--timeout`, `--also-measure
  ollama` and `--on-exit "ollama stop <tag>"`; never a bare `ollama run` (C4). Climb
  smallest first, checking each candidate first; a refusal or kill means reduce or report,
  never a retry; `ollama ps` is empty between jobs (C20).
- Select on dev, test once; no gold text in any prompt; never edit gold (C17, C18). Never
  read `data/holdout/`, `data/processed-blinded-*/` or `UNBLINDING*` files (C17).
- Verify tags at run time (C15); downloads need the user's yes (C14). Agents load no model
  and start no server (C20.8). Skills do not commit (C19).

Use the text that follows this command as the scope of this run — which role(s), extra candidate tags, a smaller grid, or `resume <role> from <tag>`:
