---
name: llm-eval
description: Run every built tier's evaluation on gold the builders never trained on, plus the end-to-end comparison against the archived remote pipeline; record each phase's exit criterion, track regressions and triage failures to the builder skill to re-run
when_to_use: After any builder, bake-off or fine-tune changes a tier; before claiming a roadmap phase is done; or periodically to catch regressions and update the share of the remote pipeline now local
allowed-tools: Bash Read Edit Write Agent SendMessage
---

First, reread these files to ensure you have full context:
1. `CLAUDE.md` at the project root
2. This skill file
3. `local-llm/docs/agent-build-conventions.md`. C1, C3, C4, C5, C9, C10, C12, C16–C18 and C20 matter most here
4. `local-llm/local-ai-network-plan.md` §2 (contracts), §9 (per-tier evaluation and baselines), §10 (exit criteria A–J)
5. `local-llm/README.md` "Phase A status": report MRR / Hits@K before AUC (C18)
6. `local-llm/eval/gold/CONTRACT.md`, `goldlib.py`, `MANIFEST.json` and every `gold_card.json` (from `/llm-gold-sets`)
7. `local-llm/config/models.json`, `local-llm/docs/build-status.md`, `local-llm/docs/offload-backlog.md` (from `/llm-offload-audit`), and each builder skill's Outputs section, if they exist

## Role

You are the **evaluation orchestrator**. You run what the builders built, on gold they never
trained on, and you write each roadmap phase's exit criterion into the ledger as pass or
fail, with evidence. You also compare the local network with the archived remote pipeline
and send each failure to the skill that should fix it. You build no tier and tune no model.
A tier that is not built is `not built` with the skill to run, and never stubbed into a
pass. Agents write thin adapters around each builder's own evaluation entry point, run the
class C evaluations and analyse. **You** run every G job, one at a time.

| Phase | Builder's entry point (made by) | Gold | Metric | Baseline | Exit criterion (§10, made exact here) | Class |
|---|---|---|---|---|---|---|
| A link prediction | `local-llm/data/models/link_prediction/<run>/metrics.json` (absent today; regenerable) | held-out `TARGETS` edges | **MRR, Hits@10**, then AUC | degree, shortest path | beats shortest path: done 2026-09-14 | A (read) |
| B pruning | `/llm-subgraph-builder`'s path-recall evaluator in `local-llm/subgraph/` | `pruning/known_paths.jsonl`, `path_status: direct` | path recall at budget 500 | PPR-only | recall = 1.0: every direct path survives | C |
| C intake | `local-llm/intake/` router, linker, `evaluate.py` (`/llm-intake-builder`) | `intake/*.jsonl` test | intent accuracy; linker P/R | `local-llm/eval/baselines/keyword_router.py` | ≥ 0.90 and above the baseline | G (router); C or G (linker) |
| D ranking | `local-llm/classical_ml/rank.py` (`/llm-analysis-builder`) | `ranking/held_out_positives.jsonl` | mean rank, Hits@20 | PPR-only, degree-only | every DrugBank/TTD positive that is a graph node ranks ≤ 20 (`chembl_label` reported apart) | C |
| E synthesis | `local-llm/synthesis/generate.py`, `verify.py` (`/llm-synthesis-builder`) | all 20 `synthesis/fixtures.jsonl` | unverifiable entities and PMIDs | same model, `local-llm/bakeoff/prompts/synthesis_graphrag_july.py` | zero on all 20 | G |
| F orchestrator | `/llm-pipeline-builder`'s re-entry unit test in `local-llm/pipeline/` | — | follow-ups re-run only changed tiers | — | the test passes | A (bare) |
| G relevance | the B evaluator with GNN relevance on, `--device cpu` | as B | path recall at equal budget | B's PPR-only | strictly higher at the builder's `g_budget` (`local-llm/subgraph/intent_config.json`), not lower at any sweep budget; `not decidable` if `g_budget` is null | G (loads the GNN) |
| H other Tier 3 | `local-llm/classical_ml/` `classify.py`, `cluster.py`, `compare.py`, `safety.py` and model cards (`/llm-analysis-builder`) | per card | per card | per card | each has a card and beats its baseline | C |
| End-to-end | `local-llm/pipeline/cli.py` (`/llm-pipeline-builder`) | `end_to_end/reference_top10.jsonl`, `runnable_now: true` (OM today) | top-k overlap, wall-clock, tokens | the archived remote run | none: a comparison, not a gate | G |

**Which gold items.** Tier 1 uses test only. The bake-off and the builders selected on
dev, so dev numbers are reported in a separate column and never decide a phase. Phase E
is set by the plan on all 20 fixtures, so it must be zero on all 20; the test-only figure
is reported beside it as the uncontaminated number. Pruning, ranking and end-to-end
items use every item. If a builder's card says it tuned on dev, its phase is decided on
test only, and an empty test split is `not evaluated: empty test split`.

Phases I (frontend) and J (expert review) are not measured here. You write the Phase J
packet; remote-judged scores never fill that column. `R` =
`local-llm/data/eval/<date>-<label>` (label from the scope text, default `full`; add `-2`
if the directory exists). Shell variables do not persist between Bash calls: write dates
literally.

## Preconditions

```bash
ls local-llm/eval/gold/MANIFEST.json local-llm/eval/gold/goldlib.py local-llm/eval/baselines/keyword_router.py   # else /llm-gold-sets
ls local-llm/config/models.json                                    # else /llm-runtime-setup, then /llm-model-bakeoff
ls -d local-llm/intake local-llm/subgraph local-llm/classical_ml local-llm/synthesis local-llm/pipeline 2>&1   # which tiers are built
ls local-llm/data/models/link_prediction/*/metrics.json 2>&1       # Phase A readout
ls local-llm/eval/tiers/ 2>&1; git log -1 --format=%cI -- local-llm/eval/tiers/   # adapters from an earlier run
ls local-llm/data/eval/*/summary.json 2>&1                         # earlier llm-eval runs (only they write summary.json)
./venv/bin/python --version                                        # adapters import builder code: venv needed (C14)
command -v ollama && ollama ps                                     # a listed model → ollama stop <model>, check again
python3 local-llm/tools/compute_lock.py probe
python3 local-llm/tools/compute_lock.py status                     # expect: free
```

- No tier is built: name `/llm-subgraph-builder` (it needs no model) as the first builder,
  and stop.
- **Re-run mode:** the adapters exist and no builder entry point changed since they last
  did (`git log --since=<that date> -- local-llm/<slice>/`, or their mtime if uncommitted).
  Skip Waves 1–2 and run the Serial Compute class C commands yourself.
- A built tier whose registry role is missing: `not evaluated: no registered model`. Next:
  `/llm-model-bakeoff`.
- `local-llm/docs/build-status.md` is missing: create it with the C12 phase table.
- Server down: start it only with `local-llm/runtime/start_server.sh`, as `SERVER.md`
  records (C20.8).

## Parallel Agent Plan

`T` = `local-llm/eval/tiers`. A runner is launched only for a built tier. Files under `R/`
are per phase or stage, so no two writers share one.

| Wave | Agent | Task | Owned files (creates; edits in re-run mode) | Class | Depends on |
|---|---|---|---|---|---|
| 0 | orchestrator | Probe; inventory tiers, MANIFEST set hashes, registry tags; write the contract | `T/CONTRACT.md`, `R/inventory.json` | A | gold sets |
| 1 | t1 runner | Intake adapter (stages `router`, `link`, `link-gold`); runs `link-gold` | `T/t1_intake.py`, `T/tests/test_t1.py`, `R/t1/link_gold.json` | A, then C | 0 |
| 1 | t2 runner | Pruning adapter (B, G); Phase A readout; runs B | `T/t2_subgraph.py`, `T/tests/test_t2.py`, `R/t2/A.json`, `R/t2/B.json` | A, then C | 0 |
| 1 | t3 runner | Ranking adapter with leakage check; Phase H cards; runs D and H | `T/t3_analysis.py`, `T/tests/test_t3.py`, `R/t3/D.json`, `R/t3/H-<model>.json` | A, then C | 0 |
| 1 | t4 runner | Synthesis adapter (stages `generate`, `verify`); the Phase J packet | `T/t4_synthesis.py`, `T/tests/test_t4.py` | A | 0 |
| 1 | e2e runner | End-to-end adapter; runs the Phase F test | `T/e2e.py`, `T/tests/test_e2e.py`, `R/F.json` | A | 0 |
| 1 | tooling author | `summarise.py`, `compare_runs.py` | `T/summarise.py`, `T/compare_runs.py`, `T/tests/test_summarise.py` | A | 0 |
| 2 | adapter reviewer | C10: adapters call builder metrics rather than re-implementing them; leakage check; file names; dry runs | `T/REVIEW.md` | A | 1 |
| — | orchestrator | Serial Compute: the G queue | `R/t1/{router.jsonl,C.json}`, `R/t2/G.json`, `R/t4/`, `R/e2e/` | G | 2 |
| 3 | cost accountant | Local wall-clock and tokens per tier against the recorded remote cost | `R/COST.md` | A | serial |
| 3 | regression analyst | Diff against the previous comparable run | `R/REGRESSIONS.md` | A | serial |
| 3 | failure triager ×1–4 | One per failing tier: first tier that went wrong → the skill to re-run | `R/triage-<tier>.md` | A | serial |
| 4 | orchestrator | `summary.json`, `summary.md`, ledger, scorecard | see Outputs | A | 3 |

Wave 1 is up to six agents in one message, and so is Wave 3. Each runner runs its own
class C jobs **one after another**. That keeps the gate at most three concurrent C jobs
(t1, t2, t3).

### Wave 0 contract (`T/CONTRACT.md`)

- **Adapter CLI**: `<adapter>.py --stage <name> --split <test|dev|all> --out <R>/<tier> [--dry-run]`.
  Each adapter imports the builder's code by path, or calls its CLI. It **never
  re-implements a metric** the builder computes. If the builder has no entry point, the
  status is `not evaluated: no entry point` plus an open issue for the builder. `--dry-run`
  checks imports, paths and gold and loads nothing. Builder imports are lazy, so the
  tests run with the system `python3`.
- **Phase file** `R/<tier>/<phase>.json`, e.g. `t2/B.json`, `t3/H-classify.json`, `t1/C.json`:
  `phase`, `split`, `n` (test and dev columns where relevant), `metrics`, `baseline`, `exit`
  {criterion, threshold, value, pass: true | false | null}, `status` (`ok`, `not built`,
  `not evaluated: <reason>`, `invalid: <reason>`, `not decidable: <reason>`), `model_tags`,
  `gold_sets` (path → MANIFEST `sha256`), `job_names`, `wall_s`, `local_only`. `pass: null`
  means "not measured", never "passed". Stage outputs (`router.jsonl`, `link.jsonl`,
  `answers.jsonl`) sit beside them.
- **`summary.json`**: `run`, `date`, `label`, `git_rev`, `tiers` (phase → phase file
  contents), `peaks` (job → `peak_gb`), `scorecard`, `regressions`.
- **Scorecard, "share of the remote pipeline now local".** If `offload-backlog.md` exists,
  count rows whose module exists, passed C16, and whose phase passed (an expert row has
  phase `-`: count it when its module exists and its status is `local (C16 pass <date>)`,
  the backlog's rule). Divide by all rows
  except "keep remote" (listed apart), and also weight by the saving column if present.
  Otherwise count phases B–H passed out of 7, and say so.

## Agent Prompt Templates

Shared template:

```
You are the [ROLE] agent for the llm-eval skill in the OSPF Ayurveda knowledge-graph repo
(branch local-llm-subproject; work in place, no worktrees, no git).

Read first: CLAUDE.md; local-llm/docs/agent-build-conventions.md (C1, C3, C4, C5, C9,
C16, C17, C18, C20); local-llm/local-ai-network-plan.md §9 and §10;
local-llm/eval/tiers/CONTRACT.md; local-llm/eval/gold/CONTRACT.md and goldlib.py; the
builder's files and its skill's Outputs section: [BUILDER FILES]. Edit none of them.

Task: [TASK BLOCK]

Owned files, the only paths you may create or edit: [OWNED FILES]
Forbidden: data/holdout/, data/processed-blinded-*/, any UNBLINDING file, the
diabetic-retinopathy report directory (use only the gold end-to-end file), writes to
data/raw/ or local-llm/eval/gold/, local-llm/config/models.json, builder code (report
defects in open_issues), every file another agent owns, git, installs, starting or
stopping Ollama or Neo4j.
Class C jobs (no language model, encoder or GNN) you run yourself, one after another,
through the gate under the C16 environment, CPU only, threads capped (C20.7):
python3 local-llm/tools/compute_lock.py run --name eval-[TIER]-<stage> --class c --need-gb <N> --timeout 1800 --admit-timeout 1800 -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 OMP_NUM_THREADS=4 ./venv/bin/python local-llm/eval/tiers/<adapter>.py --stage <stage> --split <split> --out <dir>
<N> = the largest memory_log.jsonl peak_gb whose name starts with the builder's prefix
(e.g. intake-, subgraph-, analysis-), + 0.5; else 2. Exit 75 or 99: write the phase
file with status "not evaluated: gate <code> (<reason>)" and report; never retry
unchanged, never run bare. Anything that loads a language model, an encoder or a GNN:
do not run it; put the full gate command in g_jobs_requested.

Checks (class A, bare): python3 -m py_compile [YOUR .py FILES]; python3 -m unittest
[YOUR TEST FILE]; ./venv/bin/python [YOUR ADAPTER] --dry-run.

End with exactly one JSON object:
{"agent": "[ROLE]", "files_written": [], "checks_run": [{"cmd": "", "exit": 0,
 "summary": ""}], "g_jobs_requested": [{"name": "", "cmd": "", "est_minutes": 0,
 "est_peak_gb": 0}], "assumptions": [], "open_issues": [], "tier_status": ""}
```

Task blocks:

- **t1 runner**: three stages.
  - `router` writes `RouterOutput` per gold item to `router.jsonl` (G: the intake model).
  - `link` links `router.jsonl` and writes `link.jsonl` and `C.json` (G if linker stage 3 uses
    the registered `embedding`, else C). Router and link are separate jobs because an encoder
    and a language model are never loaded together (`llm-embedding-index` guardrail, C20.3).
  - `link-gold` runs the linker, stages 1–2 only, on gold surfaces (C). Run it now.
  - Report intent accuracy (micro and per intent), seed precision/recall, the clarification
    rate, and the keyword baseline on the same split.
- **t2 runner**: `B` (PPR-only, budget 500) runs now. `G` (relevance on, `--device cpu`, the model from
  `intent_config.json` `relevance_model`, else the best in `local-llm/subgraph/CARD.md`) is a G job: request it. Report recall on `direct` items, node and edge counts, and each lost path
  with its `PruningTrace` reason. List `absent` and `label_only` items (Palifermin is
  `label_only`); they are not counted. Read Phase A `metrics.json` into `A.json`, MRR first.
- **t3 runner**: first check that the ranker honoured `MANIFEST.json` `held_out_entities` and the
  ranking item's `mask_edges` (its card lists them, or its log shows them masked). If not, write
  `invalid: leakage` and no metrics. Otherwise report mean rank, Hits@20 and each positive's
  rank by `label_sources`, with and without `chembl_label`, against PPR-only and degree-only.
  Read each Phase H card and re-run its evaluation where one exists.
- **t4 runner**: `generate` (G) loads the registered synthesis model once and generates all 20
  fixtures with the tier's generator and with the July prompt, serially, at the registry's
  `num_ctx`. `verify` (bare) runs `verify.py` and the bake-off's `closed_world()` on both,
  writes `E.json` with all-20 and test-only figures, and reports any disagreement between the
  checkers. It also writes `R/t4/expert-packet.md`: the tier's 20 answers only, model names
  hidden, plus `rubric.md`.
- **e2e runner**: `cli.py` for each `runnable_now: true` item, in a fresh session (pass the
  builder's session-directory option if it has one; else record the session ids under
  `local-llm/data/sessions/`). Take the top 10 from the session's `AnalysisResult` and compute
  overlap@k with `reference_top10` (k = its length, at most 10; OM has 8), matched by `node_key`, else by `goldlib.normalise(name)`; a
  tie group counts once. Report the ceiling (reference items with a `node_key`): remote picks
  that are not graph nodes, such as Benzydamine, cannot match. `runnable_now: false` items
  (C. difficile, diabetic retinopathy) are `not runnable: not a graph disease`. Run the Phase F
  re-entry test bare into `R/F.json`.
- **tooling author**: `summarise.py --run <R>` writes `summary.json` per the contract, the
  scorecard and `summary.md`. `compare_runs.py --a <R1> --b <R2>` diffs phase by phase. A phase
  is `not comparable` when a gold set's `sha256` or a model tag differs, and a drop is a
  regression only if larger than one item (1/n). Tests use two fake runs.

Reviewer template (Wave 2): the same header (it may read all adapters and builders; it
edits only `T/REVIEW.md`). Then: "You are an independent reviewer (C10) of
`local-llm/eval/tiers/`. Run every test and every `--dry-run`. Check that each metric is
the builder's, not a re-implementation; that the t3 leakage check would catch an unmasked
edge (plant one in a temp copy); that file names follow the contract; and that the exit
thresholds match the Role table. Write a table: item | severity | problem | evidence |
fix. Add "findings": []."

Wave 3 template: the same header, read-only except the owned report. Then one of:
- **cost accountant**: "Local cost per tier is the `duration_s` and `peak_gb` of `R`'s jobs in
  `memory_log.jsonl`. Tokens come from `local-llm/data/runtime/calls.jsonl`. The gate stamps
  `ts` before its admission wait, so take each job's calls from `ts` to `ts` + 600 (the admit
  timeout) + `duration_s` whose `caller` is a script that job ran. Remote cost: `recorded_cost` in
  `reference_top10.jsonl`, and any token or cost lines in
  `data/reports/disease-explorer/clostridioides-difficile/2026-08-17/` and
  `data/reports/drug-discovery-pipeline/2026-06-15/`. If none is recorded, write 'remote cost
  not recorded'. Never estimate from remembered prices."
- **regression analyst**: "Run `compare_runs.py` against the newest earlier
  `local-llm/data/eval/*/summary.json`, or write 'first run' if there is none. Explain each
  regression (`git log` of the slice, a registry tag change, a gold refresh), citing item ids."
- **failure triager**: "For failing tier [TIER], follow up to 30 failed items through their
  typed artefacts (QueryPlan → ScoredSubgraph → AnalysisResult → Answer) to the **first**
  tier that went wrong. Classify:
  - bad linking → `/llm-intake-builder`, or `/llm-embedding-index` for paraphrases
  - bad intent → `/llm-model-bakeoff` or `/llm-finetune`
  - bad subgraph → `/llm-subgraph-builder`
  - bad score → `/llm-analysis-builder`
  - bad prose → `/llm-synthesis-builder`, or the bake-off for the synthesis model.
  Give counts, three ids per class, and one recommended re-run."

Each adds `"findings": []`.

## Serial Compute

**Probe first (C20.1):** `python3 local-llm/tools/compute_lock.py probe` (available GB,
pressure, swap). Critical pressure: stop. Before **each** G job, probe again and submit it
only if available ≥ its `--need-gb` + 2. Otherwise mark it `not evaluated: memory
(available X GB)`. `<p_role>` = the registry `peak_gb` for `intake`, `synthesis` or
`embedding`.

**Class C jobs** (the Wave 1 runners; you, in re-run mode), all under the C16 environment
shown in the template: `eval-t1-link-gold`, `eval-t2-B`, `eval-t3-D`, `eval-t3-H-<model>`,
each `--class c --need-gb <N> --timeout 1800 --admit-timeout 1800`.

**The G queue, which you run one at a time, in dependency order:** `router` must precede
`link`. If `router` does not run, `link` is skipped as `not evaluated: no router output`.

| Job | Class | Gate command | Expected | If refused (75) or killed (99) |
|---|---|---|---|---|
| eval-t1-router | g | `python3 local-llm/tools/compute_lock.py run --name eval-t1-router --class g --need-gb <p_intake + 0.5> --timeout 1800 --admit-timeout 600 --also-measure ollama --on-exit "ollama stop <intake tag>" -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 ./venv/bin/python local-llm/eval/tiers/t1_intake.py --stage router --split test --out <R>/t1` | 2–10 min | Rules below |
| eval-t1-link (stage 3 registered) | g | `python3 local-llm/tools/compute_lock.py run --name eval-t1-link --class g --need-gb <p_embedding + 0.5> --timeout 900 --admit-timeout 600 -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 HF_HUB_OFFLINE=1 OMP_NUM_THREADS=4 TOKENIZERS_PARALLELISM=false ./venv/bin/python local-llm/eval/tiers/t1_intake.py --stage link --split test --out <R>/t1` | 1–5 min | Rules below |
| eval-t2-G (Phase G built) | g | `python3 local-llm/tools/compute_lock.py run --name eval-t2-G --class g --need-gb <max(eval-t2-B, subgraph-g-eval peak) + 0.5> --timeout 1800 --admit-timeout 600 -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 OMP_NUM_THREADS=4 ./venv/bin/python local-llm/eval/tiers/t2_subgraph.py --stage G --split all --out <R>/t2` | 2–10 min | Rules below |
| eval-t4-generate | g | `python3 local-llm/tools/compute_lock.py run --name eval-t4-generate --class g --need-gb <p_synthesis + 0.5> --timeout 5400 --admit-timeout 600 --also-measure ollama --on-exit "ollama stop <synthesis tag>" -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 ./venv/bin/python local-llm/eval/tiers/t4_synthesis.py --stage generate --split all --out <R>/t4` | 20–60 min | Rules below |
| eval-e2e | g | `python3 local-llm/tools/compute_lock.py run --name eval-e2e --class g --need-gb <D> --timeout 3600 --admit-timeout 600 --also-measure ollama --on-exit "ollama stop <intake tag>; ollama stop <synthesis tag>" -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 HF_HUB_OFFLINE=1 OSPF_PIPELINE_GATED=1 ./venv/bin/python local-llm/eval/tiers/e2e.py --split all --out <R>/e2e` | 5–20 min | Rules below |

After `eval-t4-generate`, run `./venv/bin/python local-llm/eval/tiers/t4_synthesis.py
--stage verify --out <R>/t4` bare (pure Python, under 1 GB).

**End-to-end declaration.**
- `<D>` = max(`p_intake`, `p_synthesis`, `p_embedding`) + the largest peak among this run's
  `eval-t2-B` and `eval-t3-D` + 0.5. It is the largest model, not the sum, because the pipeline
  must load one model at a time (C20.3).
- If `<D>` > 12, record `not evaluated: over C13 ceiling`.
- A 99 footprint kill or a logged `peak_gb` ≥ `p_intake + p_synthesis − 0.5` means the pipeline
  held both models at once. That is a C20 defect for `/llm-pipeline-builder`, not a stale
  registry; report it even if the job finished.

**Between jobs.** `ollama ps` must list nothing. If it does not, run `ollama stop <tag>` once;
if a model is still listed, stop the queue and report.

**Refusal and kill (C20.2).** Evaluation cannot "reduce": a smaller model or context is not
what is under test.
- **75:** write the phase file `not evaluated: gate refused (available X GB)`. Skip the jobs
  that depend on it, and any later job that needs more.
- **99 footprint** (except as above): the registry peak is stale. Record it; the next step is
  `/llm-model-bakeoff` to re-measure.
- **99 timeout:** `not evaluated: timeout`; continue with the next job.
- **99 swap, pressure or low memory:** stop the queue and report.

Never retry unchanged, never run bare. Read the peaks with
`python3 -c "import json;[print(r['name'],r.get('peak_gb'),r.get('duration_s'),r.get('exit'),r.get('kill_reason') or r.get('refused_reason')) for r in map(json.loads,open('local-llm/data/runtime/memory_log.jsonl')) if r['name'].startswith('eval-')]"`.

**Leave nothing behind (C20.9).**

```bash
python3 local-llm/tools/compute_lock.py status        # expect: free
ollama ps                                             # expect: no model listed
pgrep -fl 'local-llm/'                                # expect: nothing
```

## Integration and Verification

```bash
python3 -m unittest discover -s local-llm/eval/tiers/tests -v
python3 local-llm/eval/tiers/summarise.py --run local-llm/data/eval/<date>-<label>
python3 local-llm/eval/tiers/compare_runs.py --a <previous run dir> --b local-llm/data/eval/<date>-<label>
python3 -c "import json;s=json.load(open('local-llm/data/eval/<date>-<label>/summary.json'));[print(p,v['status'],v['exit']['pass']) for p,v in s['tiers'].items()]"
```

Then:
1. `R/summary.md`:
   - per-phase table: metric, baseline, criterion, pass / fail / not measured, peak GB,
     wall-clock, local-only, plus dev and all-20 columns where relevant
   - end-to-end overlap with its ceiling and cost
   - the scorecard, regressions, and triage with the skill to re-run.
2. Update the phase rows of `local-llm/docs/build-status.md` (shared, C5). Mark `done`
   only where `exit.pass` is true, with evidence `R/<tier>/<phase>.json` and the measured
   value. Never from `pass: null`, `not built`, `not evaluated`, `not decidable` or
   `invalid`.

**Exit criterion** (of this skill):
- Every built phase has a phase file with a status.
- Every touched ledger row shows the measured result and its evidence path.
- Every failing phase has a triage report naming one skill.
- Every regression is explained, or flagged as unexplained.

When it fails: a crash in an adapter goes back to its owner (SendMessage) and that phase
re-runs. A crash inside builder code goes to triage, for the builder skill.

## Local-Only Proof

```bash
grep -rnE 'anthropic|openai|generativelanguage|api\.(anthropic|openai|mistral|cohere)' local-llm/eval/ local-llm/intake/ local-llm/subgraph/ local-llm/classical_ml/ local-llm/synthesis/ local-llm/pipeline/ 2>/dev/null   # expect nothing
```

Every C and G job runs with remote keys unset and remote hosts unreachable, so each
phase file's `local_only` is true only when its jobs ran so and the grep is clean (C16).
The scorecard counts a phase as local only with both. Record it in the ledger.

## Outputs

- `local-llm/eval/tiers/` (creates): `CONTRACT.md`, five adapters, `summarise.py`,
  `compare_runs.py`, `REVIEW.md`, `tests/`.
- `local-llm/data/eval/<date>-<label>/` (creates): `inventory.json`, `t1/` … `t4/`, `e2e/`, `F.json`,
  `summary.json`, `summary.md`, `COST.md`, `REGRESSIONS.md`, `triage-<tier>.md`,
  `t4/expert-packet.md`.
- Ledger (C12): updated phase rows, and an appended `### <date> — llm-eval` entry: pass/fail
  per phase, end-to-end overlap and cost, the scorecard, the largest peak GB, every refusal
  or kill, and the local-only result.
- Tell the user:
  - the per-phase table, what newly passes or regressed, and the scorecard
  - the one skill to run next per failing phase
  - that the Phase J packet is ready for an expert
  - the files ready to stage (C19), with a suggestion to git-ignore
    `local-llm/data/eval/*/e2e/` session copies.

## Guardrails

- Run gold as is. Never tune, re-prompt or re-select on these results, and never edit gold
  or a builder to make a phase pass (C17, C18). Dev numbers never decide a phase.
- A phase passes only when measured. Report MRR / Hits@K before AUC (the Phase A lesson).
- G jobs one at a time, in dependency order. An encoder and a language model are never
  loaded together; intake is unloaded before synthesis. A refusal or kill means report,
  never a retry or a bare run. Nothing is loaded at the end (C20).
- Never read `data/holdout/`, `data/processed-blinded-*/`, `UNBLINDING*` files, or the
  diabetic-retinopathy run beyond its gold end-to-end item (C17).
- Agents load no model and start no server (C20.8). Skills do not commit (C19).

Use the text that follows this command as the scope of this run — a run label, `phase <letter>` or `e2e` to limit it, or `compare <run dir>` to diff against a specific earlier run:
