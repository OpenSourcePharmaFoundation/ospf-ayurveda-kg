---
name: llm-model-bakeoff
description: Choose the local model, prompt strategy and decoding settings for the intake and synthesis roles by measuring them on the gold dev split, smallest model first, with peak memory as a scored column
when_to_use: After llm-runtime-setup and llm-gold-sets, before llm-intake-builder or llm-synthesis-builder fix a model; when a newer model generation appears; or when llm-eval shows a model regression
allowed-tools: Bash Read Edit Write Agent SendMessage WebSearch WebFetch
---

First, reread these files to ensure you have full context:
1. `CLAUDE.md` at the project root
2. This skill file
3. `local-llm/docs/agent-build-conventions.md`. C1, C4, C5, C9, C10, C13, C15, C17, C18 and C20 matter most here
4. `local-llm/local-ai-network-plan.md` §3 (Tier 1 job and candidates), §6 (Tier 4 constraints and candidates), §9 (baselines), §12 ("SLM JSON reliability", "Biomedical vs. general LLM")
5. `local-llm/README.md` "Phase A status": the GNN tied the degree heuristic on MRR while losing on AUC, so an easy aggregate can hide what matters
6. `local-llm/eval/gold/CONTRACT.md`, `goldlib.py`, `MANIFEST.json` (from `/llm-gold-sets`); `local-llm/distill/CONTRACT.md` (the `RouterOutput` shape and system texts, from `/llm-distill-dataset`, if present)
7. `local-llm/config/models.json`, `local-llm/runtime/client.py` and the Ollama server settings recorded by `/llm-runtime-setup`; `local-llm/docs/build-status.md` if it exists

## Role

You are the **bake-off orchestrator**. You choose, **by measurement and not by reputation**,
the model, prompt strategy and decoding settings for two roles:

| Role | Job (plan) | Scored on | Baseline (plan §9) |
|---|---|---|---|
| `intake` | question → `RouterOutput` JSON (surfaces only; the deterministic linker does node keys, §3) | intent accuracy, surface precision/recall, constraint accuracy, JSON validity, latency, peak GB | `local-llm/eval/baselines/keyword_router.py` (from `/llm-gold-sets`) |
| `synthesis` | gold `AnalysisResult` fixture → sectioned, cited prose (§6) | closed-world violation rate, section completeness, caveat recall, tokens/s, peak GB | the same model with the July single-LLM GraphRAG prompt (`docs/notes/local-llm-implementation-plan.md` line 303, `SYSTEM_PROMPT`) |

Agents write the harness, scorers and prompt strategies, verify candidate tags and
analyse failures. **You** run every model-loading job, one model at a time, through the
compute gate. You do not write Tier 1 or Tier 4 code: `llm-intake-builder` and
`llm-synthesis-builder` port the winning prompt. No agent answers a gold question itself
(C1).

**Candidates are starting points, not facts (C15).** Plan §3 and §6 named, in 2026-09:
intake `qwen2.5:3b-instruct`, `llama3.2:3b`, `phi4-mini`, `gemma3:4b`; synthesis
`llama3.1:8b`, `mistral-nemo:12b`, `qwen2.5:14b`, and a biomedical model
(BioMistral-7B or Meditron) as a comparison. Newer generations may supersede them. The
candidate verifier confirms current tags, sizes and licences on the web, and you confirm
each again with `ollama show <tag>` after pulling. A tag that does not exist is recorded as
"tag not found", never guessed at.

**What the memory budget means here (C13, C20).** On 2026-12-02 about 9 GB was available
with 9.2 GB of swap already used. The gate admits a job only when available memory covers
`--need-gb` + 2 GB. So on that day a 7–8B synthesis model was borderline and a 12–14B one
would be refused. **"Does not fit this machine" is a valid bake-off result.** It goes in
the table with the measured or projected figure. Peak GB is a scored column beside
accuracy.

**Out of scope.** Ollama-served embedding models were deferred here by
`llm-embedding-index`. They need an embed entry point in `local-llm/runtime/client.py`,
which `/llm-runtime-setup` does not specify. If the scope text asks for them, record that
as an open item in the decision record and stop. Do not improvise it.

Set `DATE=$(date +%F)` once and use it for every `<date>`. `<slug>` = the tag with `:` and
`/` replaced by `_`.

## Preconditions

```bash
ls local-llm/eval/gold/MANIFEST.json local-llm/eval/gold/goldlib.py local-llm/eval/gold/intake/ \
   local-llm/eval/gold/synthesis/fixtures.jsonl local-llm/eval/gold/synthesis/rubric.md \
   local-llm/eval/baselines/keyword_router.py                      # else /llm-gold-sets
ls local-llm/runtime/client.py local-llm/runtime/smoke.py local-llm/config/models.json   # else /llm-runtime-setup
ls docs/notes/local-llm-implementation-plan.md local-llm/data/graph/graph_node_index.csv
./venv/bin/python --version                                        # the runtime client's interpreter
command -v ollama && ollama --version && ollama ps && ollama list  # ps must list no model
python3 local-llm/tools/compute_lock.py probe
python3 local-llm/tools/compute_lock.py status                     # expect: free
ls local-llm/distill/CONTRACT.md local-llm/data/datasets/intake_router/ 2>/dev/null   # optional: few-shot source
```

- Ollama missing, or the server is not running: tell the user to run `/llm-runtime-setup`.
  Start the server only in the way that skill recorded (C20.8), and check that its settings
  allow one loaded model, one parallel request and a short keep-alive (C20.3).
- `ollama ps` lists a model: run `ollama stop <model>`, then check again before going on.
- `local-llm/distill/CONTRACT.md` is absent: Wave 0 defines `RouterOutput` itself from
  `docs/todos/todo-local-llm-skills.md` Design §3 and the `llm-distill-dataset` skill
  text. The shape is intent, surfaces, constraints, analysis_task and is_follow_up, with
  no node keys.
- Pulls are downloads, and a 7–14B tag is several GB (C14). Before the first pull, show
  the user each candidate's size and the total, and get a yes. Pull **just in time**: a
  candidate is pulled only when the climb reaches it.

## Parallel Agent Plan

`B` = `local-llm/bakeoff`; `E` = `local-llm/data/eval/<date>-bakeoff-<role>`.

| Wave | Agent | Task | Owned files (all creates) | Class | Depends on |
|---|---|---|---|---|---|
| 0 | orchestrator | Probe; read the client signature and the registry; write the contract; create directories | `B/CONTRACT.md`, `B/schemas.py`, `B/grid.json` | A | gold sets, runtime |
| 1 | harness author | `run.py`: model × strategy × settings grid through the runtime client; `--dry-run` fake client | `B/run.py`, `B/tests/test_run.py` | A | 0 |
| 1 | intake scorer | `score_intake.py` | `B/score_intake.py`, `B/tests/test_score_intake.py` | A | 0 |
| 1 | synthesis scorer | `score_synthesis.py` with the closed-world check | `B/score_synthesis.py`, `B/tests/test_score_synthesis.py` | A | 0 |
| 1 | prompt author 1 | Strategies `schema_only` (both roles) and `graphrag_july` (synthesis baseline, ported verbatim) | `B/prompts/intake_schema_only.py`, `B/prompts/synthesis_schema_only.py`, `B/prompts/synthesis_graphrag_july.py` | A | 0 |
| 1 | prompt author 2 | Strategies `few_shot` and `decomposed` (both roles) | `B/prompts/intake_few_shot.py`, `B/prompts/intake_decomposed.py`, `B/prompts/synthesis_few_shot.py`, `B/prompts/synthesis_decomposed.py` | A | 0 |
| 1 | candidate verifier (+web) | Current tags per role, sizes, quantisation, licence, context length; sorted smallest first | `B/candidates.json`, `B/CANDIDATES.md` | A | 0 |
| 2 | prompt reviewer | C10: leakage of gold into few-shot examples; strategies really distinct; prompt length fits `num_ctx` | `B/prompts/REVIEW.md` | A | 1 |
| 2 | code reviewer | C10: harness and scorers; runs tests and the dry run | `B/REVIEW.md` | A | 1 |
| — | orchestrator | Serial Compute: pulls and gated grid, smallest first | `E/<slug>/`, `E/test/` | G | 2 |
| 3 | intake analyst | Error taxonomy from sampled dev failures; recommendation | `E/ANALYSIS.md` (intake) | A | serial |
| 3 | synthesis analyst | Same, for synthesis | `E/ANALYSIS.md` (synthesis) | A | serial |
| 3 | blind judge (optional) | Rubric scores for anonymised synthesis dev outputs, tagged `remote-judged` | `E/judge.jsonl` (synthesis) | A | serial |
| 4 | orchestrator | Decision records, registry, ledger | see Outputs | A | 3 |

Wave 1 is six agents in one message. Wave 3 is two or three agents in one message. Review
findings go back to the owning author by SendMessage. The reviewer re-checks only what
changed. If an agent has gone, spawn a fresh one that owns the same files.

### Wave 0 contract (`B/CONTRACT.md`; `B/schemas.py` holds the same as dataclasses)

- **Client call.** The harness calls `local-llm/runtime/client.py` and nothing else. If its
  `generate(role, prompt, schema=None)` has no per-call model override and no options
  override, you add keyword-only `model=` and `options=` in Wave 0 (keeping the old
  signature) and record that in the decision record. `options` always carries `num_ctx`
  (C20.4).
- **Strategy module**: `ROLE`, `STRATEGY`, `answer(item: dict, call) -> dict`, where `call(messages,
  schema=None) -> {"text", "prompt_tokens", "completion_tokens", "latency_ms"}` is supplied by
  the harness, and the return is `{"output": <parsed dict | prose str | None>, "n_calls": int,
  "repaired": bool}`. A strategy never sees the gold `expected` or `allowed_*` fields. The harness
  strips them before calling.
- **`grid.json`**: `{role: {"strategies": [...], "settings": [{"id", "temperature", "num_ctx",
  "num_predict", "format": "schema"|"none"}]}}`. Start: intake `num_ctx` 4096, temperature 0,
  `format` schema and none; synthesis `num_ctx` 8192, temperature 0 and 0.3, format none. At most
  4 strategies × 2 settings per role. Raising `num_ctx` needs a measured peak that fits.
- **`raw.jsonl`** (one line per item × strategy × setting): `run_id`, `role`, `model_tag`,
  `model_digest`, `strategy`, `settings_id`, `item_id`, `split`, `output`, `json_valid`,
  `repaired`, `n_calls`, `prompt_tokens`, `completion_tokens`, `latency_ms`, `truncated`
  (prompt tokens ≥ `num_ctx` − `num_predict`: scored as a failure), `error`. No gold field.
- **`metrics.json`** per (model, strategy, setting), and `cells.csv` across them, with the
  columns of the Role table plus `n`, `split`, `peak_gb` (from `memory_log.jsonl` by job name)
  and `status`.
- **Candidate statuses**: `ran`, `does not fit (projected)`, `refused by gate`, `killed (<reason>)`,
  `not attempted (larger than one that did not fit)`, `tag not found`.

## Agent Prompt Templates

Shared template:

```
You are the [ROLE] agent for the llm-model-bakeoff skill in the OSPF Ayurveda
knowledge-graph repo (branch local-llm-subproject; work in place, no worktrees, no git).

Read first: CLAUDE.md; local-llm/docs/agent-build-conventions.md (C1, C4, C5, C9, C10,
C15, C17, C20); local-llm/local-ai-network-plan.md [PLAN SECTIONS]; the frozen contract
local-llm/bakeoff/CONTRACT.md and schemas.py; local-llm/eval/gold/CONTRACT.md and
goldlib.py (import by path; edit none of these); [EXTRA READING].

Task: [TASK BLOCK]

Owned files, the only paths you may create or edit: [OWNED FILES]
Forbidden: data/holdout/, data/processed-blinded-*/, any UNBLINDING file, the
diabetic-retinopathy report directory, writes to data/raw/, requirements.txt,
local-llm/config/models.json, local-llm/runtime/, every file another agent owns, git,
pip/brew installs, starting or stopping Ollama, pulling a model.
You may not load a model or run anything that does: no Ollama generation, no
`ollama run`. Tests use the harness's fake client and run bare (class A). If a check
needs a real model, put the full gate command in g_jobs_requested, e.g.
python3 local-llm/tools/compute_lock.py run --name bakeoff-<job> --class g --need-gb <N> --timeout <s> --also-measure ollama --on-exit "ollama stop <tag>" -- <command>
local-llm is not a package: import by path (importlib.util.spec_from_file_location).

Checks (class A, bare): python3 -m py_compile [YOUR .py FILES]; [CHECK COMMANDS]

End with exactly one JSON object:
{"agent": "[ROLE]", "files_written": [], "checks_run": [{"cmd": "", "exit": 0,
 "summary": ""}], "g_jobs_requested": [], "assumptions": [], "open_issues": []}
```

Task blocks:

- **harness author** (§2, §3, §6; check: `python3 -m unittest local-llm/bakeoff/tests/test_run.py`):
  `run.py --role <intake|synthesis> --model <tag> --prompts <all|name,…|path.py,…> --grid
  local-llm/bakeoff/grid.json [--settings <id>] --split <dev|test|all> --out <dir> [--limit N]
  [--dry-run]`. Read gold line by line, strip gold-only fields, and call strategies serially (one
  request at a time, C20.3). Append each result to `raw.jsonl` as it completes, so a killed job
  keeps its partial output. Record `ollama show`'s digest once per run. `--dry-run` swaps in a
  fake client that returns canned valid, invalid and truncated replies. It must load no model,
  and it is how agents and reviewers test the pipeline. Module paths in `--prompts` let
  `/llm-finetune` evaluate its own prompt module.
- **intake scorer** (§3, §9; check: its unit test): `score_intake.py --raw <raw.jsonl> --gold
  '<glob>' --out <dir>`. Convert gold to `RouterOutput` by the rule in
  `local-llm/distill/CONTRACT.md`: surfaces are the distinct `seeds[].surface` plus `unlinked`, in
  order of mention, compared after `goldlib.normalise`. Report intent accuracy (micro and
  per intent), surface precision/recall/F1, constraint exact-match, `analysis_task` and
  `is_follow_up` accuracy, JSON validity before and after repair, truncation count, and p50/p95
  latency. Report the keyword baseline's metrics from its `metrics.json` in the same table.
- **synthesis scorer** (§6, §9; check: its unit test): `score_synthesis.py --raw … --gold
  local-llm/eval/gold/synthesis/fixtures.jsonl --index local-llm/data/graph/graph_node_index.csv
  --out <dir>`. Closed-world check: find every node name in the prose, using word n-grams up
  to 5 against the index. Match `Gene` names case-sensitively and only as all-caps tokens, so
  "CAT" the gene is not "cat". Match other labels case-insensitively. Find every number outside
  list markers, and every PMID by `goldlib.norm_pmid`. Each must be in the fixture's
  `allowed_entities` / `allowed_numbers` / `allowed_pmids`. A violation is `{item_id, kind, text}`.
  Also report section completeness (Candidates, Mechanism, Evidence strength, Caveats,
  Suggested follow-ups, plan §6), caveat recall (fixture caveat numbers found in the Caveats
  section) and tokens/s. Expose `closed_world(text, fixture, index)` as a function:
  `llm-synthesis-builder`'s `verify.py` should match it.
- **prompt author 1** (§3, §6): `schema_only` (instructions + JSON schema for intake; the five
  sections for synthesis) and `graphrag_july`: that file's `SYSTEM_PROMPT` copied verbatim, with
  the fixture rendered as its context block. It is the baseline, so do not improve it.
- **prompt author 2** (§3, §6): `few_shot` takes 4–8 examples from
  `local-llm/data/datasets/intake_router/<latest>/train.jsonl` if it exists. Otherwise write them
  yourself and tag them `remote-authored`. Either way, check each against `MANIFEST.json`:
  `text_sha1` not in `items` or `retired`, no entity whose key is in `test_split_keys`, and
  character-trigram Jaccard < 0.8 against every gold question. Synthesis few-shot uses one short
  example built from `data/processed/` rows that appear in no gold fixture. `decomposed` means
  two calls for intake (intent + constraints, then surfaces) and one call per section for
  synthesis. Estimate each strategy's prompt tokens (characters ÷ 4). Intake must stay under
  2,000 tokens so 4096 leaves room for the question and output; synthesis under 6,000.
- **candidate verifier** (+web; check: `python3 -m json.tool local-llm/bakeoff/candidates.json`):
  start from the plan's tags in the Role section, then find current successors. Verify on the
  Ollama library pages and model cards (WebSearch/WebFetch), not from memory: the tag, parameter
  count, default quantisation, download size, context length, licence, and whether
  JSON-schema `format` is supported. Set `est_need_gb` by C13 (4-bit 3–4B 3; 7–8B 6–7; 12–14B
  10–11; +1 for synthesis at `num_ctx` 8192). Mark anything over 12 GB `excluded: over C13
  ceiling`. Give 3–5 per role, sorted ascending by download size, and list the URLs read in
  `findings`.

Reviewer template (Wave 2): use the same header. The reviewer may read every bake-off file
and the gold files, and edits only its review file. Then:

```
You are an independent reviewer (C10) of [PATHS]; you wrote none of it. Judge the code
and prompts, not anyone's account of them. [Prompts: recompute the MANIFEST checks for
every few-shot example; confirm no strategy can see gold-only fields; confirm the four
strategies differ in kind, not wording; recount the token estimates.] [Code: run every
unit test and `python3 local-llm/bakeoff/run.py --role intake --model fake --prompts all
--split dev --limit 5 --dry-run --out <tmp>` then the scorer on its output; check raw
lines are appended per item, truncation is a failure, gold fields never reach a
strategy, Gene matching is case-sensitive.] Write [REVIEW PATH] as a table:
item | severity (error|warn) | problem | evidence | fix. Add "findings": [] to your JSON.
```

Analyst template (Wave 3): same header, then: "Sample 40 failed dev items per model ×
best strategy from `[E]/*/raw.jsonl` (seed 13) and classify each. Intake: wrong intent,
missed surface, extra surface, wrong constraint, invalid JSON, truncated. Synthesis:
invented entity, invented number, missing section, caveat dropped, hedging absent on
`thin-evidence`. Write `[E]/ANALYSIS.md` with counts per class per model, three cited
item ids per class, and a recommendation. Is the gap one prompting can close, or one for
`/llm-finetune` (format and register only, never facts)? Add "findings": []."

Blind judge (optional; spend it only when the closed-world rates tie): "You get
`local-llm/eval/gold/synthesis/rubric.md`, each dev fixture, and its answers labelled A, B, C…
with model and strategy hidden. Score each answer 1–5 on correct, useful and appropriately
hedged. Write `judge.jsonl` lines `{item_id, label, scores, provenance: "remote-judged"}`." You
hold the label key. Judge scores only break ties. They never replace the plan §9 expert review
(Phase J).

## Serial Compute

**Probe first (C20.1).** Run `python3 local-llm/tools/compute_lock.py probe` and record
available GB, pressure and swap. If pressure is critical, or less than 5 GB is available
(the smallest intake job's 3 GB plus the gate's 2 GB headroom), stop and tell the user
which processes hold memory. Confirm `ollama ps` lists nothing.

**The queue.** You run every job, strictly one at a time: all intake candidates
smallest-first, then all synthesis candidates smallest-first, then one test run per role.
The intake and synthesis models are never resident together (C20.3).

| Job | Class | Gate command | Expected | If refused (75) or killed (99) |
|---|---|---|---|---|
| pull `<tag>` (just in time) | none: download, no load | `ollama pull <tag>` after the user's yes; then `ollama show <tag>` to confirm size, quantisation and context; correct `candidates.json` | minutes | Tag missing: status `tag not found`, next candidate |
| bakeoff-intake-`<slug>` | g | `python3 local-llm/tools/compute_lock.py run --name bakeoff-intake-<slug> --class g --need-gb <N> --timeout 1800 --admit-timeout 600 --also-measure ollama --on-exit "ollama stop <tag>" -- ./venv/bin/python local-llm/bakeoff/run.py --role intake --model <tag> --prompts all --grid local-llm/bakeoff/grid.json --split dev --out local-llm/data/eval/<date>-bakeoff-intake/<slug>` | 5–20 min | See rules below |
| bakeoff-synthesis-`<slug>` | g | `python3 local-llm/tools/compute_lock.py run --name bakeoff-synthesis-<slug> --class g --need-gb <N> --timeout 5400 --admit-timeout 600 --also-measure ollama --on-exit "ollama stop <tag>" -- ./venv/bin/python local-llm/bakeoff/run.py --role synthesis --model <tag> --prompts all --grid local-llm/bakeoff/grid.json --split dev --out local-llm/data/eval/<date>-bakeoff-synthesis/<slug>` | 20–90 min | See rules below |
| bakeoff-`<role>`-test (winner, once) | g | `python3 local-llm/tools/compute_lock.py run --name bakeoff-<role>-test --class g --need-gb <winner peak + 0.5> --timeout 3600 --admit-timeout 600 --also-measure ollama --on-exit "ollama stop <tag>" -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 ./venv/bin/python local-llm/bakeoff/run.py --role <role> --model <tag> --prompts <winning strategy>[,synthesis_graphrag_july] --grid local-llm/bakeoff/grid.json --settings <id> --split test --out local-llm/data/eval/<date>-bakeoff-<role>/test` | 5–40 min | Report; never pick another winner on test |

Scoring is pure Python over JSONL and stays under 1 GB, so it runs bare after each job:
`python3 local-llm/bakeoff/score_<role>.py --raw <dir>/raw.jsonl … --out <dir>`. For
intake, if the keyword baseline's test metrics are missing, run
`python3 local-llm/eval/baselines/keyword_router.py --gold 'local-llm/eval/gold/intake/*.jsonl' --split test --out local-llm/data/eval/<date>-keyword-baseline`
(stdlib, bare).

**Climb, do not leap (C20.5).** The first candidate's `--need-gb` is the larger of its
`est_need_gb` and any measured peak for that tag (from a `/llm-runtime-setup` smoke run).
Before each later candidate, read measured peaks by job name:
`python3 -c "import json;[print(r['name'],r.get('peak_gb'),r.get('exit'),r.get('kill_reason') or r.get('refused_reason')) for r in map(json.loads,open('local-llm/data/runtime/memory_log.jsonl')) if r['name'].startswith('bakeoff-')]"`.
Project the next candidate's need as `max(est_need_gb, previous peak × next size ÷ previous
size) + 0.5`, using download sizes. Then run `probe`. Submit only if the projection is ≤ 12
**and** available ≥ projection + 2. Otherwise record `does not fit (projected X GB,
available Y GB)`. Mark every larger candidate in that role `not attempted`, and do not pull
them.

**Between jobs.** The `--on-exit` hook unloads the model. Confirm with `ollama ps`, which
must list nothing. If a model is still listed, run `ollama stop <tag>` once and check
again. If it is still loaded, stop the bake-off and report: never load the next model on
top of it.

**Refusal and kill (C20.2).** Never re-submit a job unchanged and never run it bare.
- **75 refused:** record `refused by gate` with the probe figures. Stop that role's climb.
  The user may close applications and re-run with the scope `resume <role> from <tag>`.
- **99 over `--max-gb`:** the logged peak is the measurement. Allow **one** re-run with
  `--need-gb` = logged peak + 0.5, only if that is ≤ 12 and fits the probe; the harness
  keeps completed items. Otherwise record `killed (footprint)`.
- **99 for swap growth, critical pressure, low memory or timeout:** stop the whole queue,
  record it, and report. The machine has no room for a larger model today.

**Choosing the winner: on dev only.** Pick the best (model, strategy, setting) cell.
- **Intake:** JSON validity after repair ≥ 0.98 and truncation 0 are gates, not selectors.
  Under constrained decoding nearly every model passes them, as nearly every model scored a
  high AUC in Phase A. Rank on dev intent accuracy. Break ties by worst per-intent accuracy,
  then surface F1, then lower peak GB, then p95 latency.
- **Synthesis:** rank on the lowest closed-world violation rate, then section completeness,
  then caveat recall. Next comes the blind judge mean, if it was run. Then lower peak GB, then
  tokens/s.
- With about 7 synthesis dev fixtures, a difference of one fixture is noise: prefer the
  smaller model.
- Then run the test job once, for the winner only.

**Leave nothing behind (C20.9).**

```bash
python3 local-llm/tools/compute_lock.py status        # expect: free
ollama ps                                             # expect: no model listed
pgrep -fl 'local-llm/'                                # expect: nothing
```

## Integration and Verification

```bash
python3 -m unittest discover -s local-llm/bakeoff/tests -v
python3 local-llm/bakeoff/run.py --role synthesis --model fake --prompts all --split dev --limit 3 --dry-run --out "$TMPDIR/bakeoff-dry"
for r in intake synthesis; do ls local-llm/data/eval/$DATE-bakeoff-$r/*/metrics.json local-llm/data/eval/$DATE-bakeoff-$r/test/metrics.json; done
```

Then:
1. Write `local-llm/docs/decisions/<date>-model-selection-<role>.md` (creates) per role.
   Include: the candidates table (tag, digest, download GB, quantisation, licence, status,
   peak GB); the dev cell table; the winner and why; test metrics beside the baseline;
   Wave 3's error taxonomy. Add a **Gap** section: intake against Phase C (≥ 90 % intent
   accuracy and above the keyword baseline), synthesis against Phase E (zero unverifiable
   entities). Then `meets_exit: true|false` and the next step.
2. Update only the `intake` / `synthesis` key of `local-llm/config/models.json` (shared, C5).
   Fields: runtime `ollama`, tag, digest, quantisation, `num_ctx`, decoding settings, prompt
   module path, measured tokens/s and peak GB, dev and test metrics, `meets_exit`, date and
   decision-record path. Keep the replaced entry under `previous`.

**Exit criterion** (of this skill): each role has a measured winner chosen on dev and
reported on test against its baseline, or a decision record saying that no candidate fits
this machine; every candidate has a status; peak GB is recorded for every job that ran.

When it fails: if no intake candidate beats the keyword baseline on test, register
nothing for intake and say so. If the winner misses its phase exit, set `meets_exit:
false` and name `/llm-distill-dataset` then `/llm-finetune` as the next step. Fine-tuning
fixes format and register, not facts.

## Local-Only Proof

```bash
grep -rnE 'anthropic|openai|generativelanguage|api\.(anthropic|openai|mistral|cohere)' local-llm/bakeoff/   # expect nothing
```

The test job above runs with remote keys unset and remote hosts unreachable (C16), so its
success is the proof. Record it in the ledger. The blind judge is build-time evaluation
tagged `remote-judged`, not a runtime dependency.

## Outputs

- `local-llm/bakeoff/` (creates): `CONTRACT.md`, `schemas.py`, `grid.json`, `run.py`,
  `score_intake.py`, `score_synthesis.py`, `prompts/*.py`, `candidates.json`,
  `CANDIDATES.md`, `REVIEW.md`, `prompts/REVIEW.md`, `tests/`.
- `local-llm/data/eval/<date>-bakeoff-<role>/` (creates): per-model `raw.jsonl`,
  `metrics.json`, `cells.csv`; `test/`; `ANALYSIS.md`; `judge.jsonl` if run.
- `local-llm/docs/decisions/<date>-model-selection-<role>.md` (creates) and the registry
  keys.
- Ledger (C12): append `### <date> — llm-model-bakeoff` to `local-llm/docs/build-status.md`
  (create it with the C12 phase table if missing). Include each winner with dev and test
  metrics against its baseline, `meets_exit`, the largest job's peak GB, every refusal or
  kill, and the local-only proof.
- Tell the user: the per-role table with peak GB, which candidates did not fit and what
  would free room, the files ready to stage (C19), and any pulled models they may want to
  remove (ask before `ollama rm`). Next: `/llm-intake-builder` and `/llm-synthesis-builder`,
  or `/llm-distill-dataset` → `/llm-finetune` if `meets_exit` is false.

## Guardrails

- Every model load goes through the gate with `--need-gb`, `--timeout`, `--also-measure
  ollama` and `--on-exit "ollama stop <tag>"`. Never a bare `ollama run`, not even for one
  prompt (C4).
- Climb smallest first. A refusal or kill means reduce or report, never retry. One model
  resident at a time, and `ollama ps` is empty between jobs (C20).
- Select on dev and report test once. Gold never appears in a prompt, few-shot example
  or training set (C17, C18). Do not edit gold to make a model win.
- Verify tags, sizes and licences at run time (C15); ask before each download (C14).
- Never read `data/holdout/`, `data/processed-blinded-*/` or `UNBLINDING*` files (C17).
- Agents start no server and load no model (C20.8). Skills do not commit (C19).

Use the text that follows this command as the scope of this run — which role(s), extra candidate tags, a smaller grid, or `resume <role> from <tag>`:
