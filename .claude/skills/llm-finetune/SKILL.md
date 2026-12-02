---
name: llm-finetune
description: LoRA-adapt the chosen small local model for a narrow format or register task (intake JSON, synthesis style) when the bake-off shows prompting alone misses the exit criterion, measuring memory from the smallest configuration up
when_to_use: Only after llm-model-bakeoff recorded meets_exit false for a role and llm-distill-dataset built that role's dataset; never to teach the model facts
allowed-tools: Bash Read Edit Write Agent SendMessage WebSearch WebFetch
---

First, reread these files to ensure you have full context:
1. `CLAUDE.md` at the project root
2. This skill file
3. `local-llm/docs/agent-build-conventions.md`. C1, C2, C4, C5, C9, C10, C13–C15, C17, C18 and C20 matter most here; C20.5 sets the fine-tuning limits
4. `docs/todos/2026-07-27-local-llm-todo.md` "Step 2: Give the LLM access to graph data (RAG, not fine-tuning)": facts come from the graph at query time, never from weights
5. `local-llm/local-ai-network-plan.md` §3, §6, §9, §12 ("SLM JSON reliability")
6. `local-llm/docs/decisions/<date>-model-selection-<role>.md` and `local-llm/bakeoff/CONTRACT.md` (from `/llm-model-bakeoff`)
7. `local-llm/distill/CONTRACT.md` and the dataset's `dataset_card.json` (from `/llm-distill-dataset`); `local-llm/eval/gold/MANIFEST.json`; `local-llm/docs/build-status.md` if it exists

## Role

You are the **fine-tuning orchestrator**. You adapt the bake-off's chosen base model with
LoRA so that it does a **narrow format or register task** better than prompting alone:

| Role | Dataset task (from `/llm-distill-dataset`) | Primary metric (gold dev, bake-off scorer) | Base size |
|---|---|---|---|
| `intake` | `intake_router` | intent accuracy, with JSON validity as a gate | 3–4B: the normal case |
| `synthesis` | `synthesis_style` | closed-world violation rate, then section completeness | 7–8B: only when the probe shows ≥ 14 GB available (C20.5) |

**Never for injecting facts.** A request to "teach the model the graph", the drugs or the
OM genes is refused with the July decision as the reason. The distill targets contain no
fact absent from their own input, and an adapter that raises closed-world violations has
learned facts. It is rejected. Nothing above 8B is fine-tuned, and no job exceeds 12 GB
(C13). `rubric_explain` is out of scope unless the scope text names it and
`/llm-expert-port` has a narrative role that consumes it.

Agents pin the trainer's current command and flags, format data, write configurations,
the evaluation hook and the exporter, and review and analyse. **You** run every training,
evaluation and export job, one at a time, through the gate. **The first run is always the
smallest configuration, run only to measure peak memory.** Later configurations are
admitted only if their projected peak fits.

**Verify, do not recall (C15).** This file names no trainer flag, no base repository and
no export command as fact. MLX-LM's LoRA entry point and its flags have changed between
versions. The Hugging Face weights MLX trains on are a different file from the Ollama tag
the bake-off measured. The route back into Ollama (fuse; convert or import; quantise)
depends on the architecture. The trainer researcher verifies all of it from `--help` and
current docs, and writes it to `trainer.json`. Every later step reads that file.

Set `DATE=$(date +%F)` once. `<task>` is the role's dataset task, and `<dsdate>` is the
dataset date.

## Preconditions

```bash
ls local-llm/docs/decisions/*-model-selection-*.md          # needs meets_exit: false for the role; else /llm-model-bakeoff
ls local-llm/data/datasets/<task>/<dsdate>/train.jsonl local-llm/data/datasets/<task>/<dsdate>/valid.jsonl \
   local-llm/data/datasets/<task>/<dsdate>/dataset_card.json   # else /llm-distill-dataset
ls local-llm/bakeoff/run.py local-llm/bakeoff/score_intake.py local-llm/bakeoff/score_synthesis.py \
   local-llm/distill/validate_dataset.py local-llm/config/models.json local-llm/eval/gold/MANIFEST.json
./venv/bin/python -c "import mlx_lm; print(mlx_lm.__version__)"   # fails → ask (C14), below
command -v ollama && ollama ps                                     # must list no model
python3 local-llm/tools/compute_lock.py probe
python3 local-llm/tools/compute_lock.py status                     # expect: free
```

- The decision record says `meets_exit: true`: say that fine-tuning is not warranted, and
  stop unless the user insists. If they do, record that in the model card.
- `mlx_lm` is not importable: show the user the install command and its size, and get a
  yes (C14). You, not an agent, add the line to `requirements.txt` (C5).
- The base weights are a separate download. After Wave 1, show the repository, revision
  and size from `trainer.json` and get a yes before downloading.
- Synthesis: if the probe shows under 14 GB available, record `not attempted: 7–8B
  fine-tune needs ≥ 14 GB available, probe shows X GB` in the ledger, tell the user what
  holds memory, and stop for that role. Never "try it and see".

## Parallel Agent Plan

`F` = `local-llm/finetune`; `M` = `local-llm/data/models/<task>/<run>` (git-ignored via
`local-llm/data/.gitignore` `models/`); `<run>` = `<date>-<cfg>`.

| Wave | Agent | Task | Owned files (all creates) | Class | Depends on |
|---|---|---|---|---|---|
| 0 | orchestrator | Probe; read the decision record and the dataset card; write the contract | `F/CONTRACT.md` | A | bake-off, dataset |
| 1 | trainer researcher (+web) | Pin the trainer command, flags, data format, base repository, memory reporting and export route; wrap them | `F/trainer.json`, `F/TRAINER.md`, `F/train.py`, `F/tests/test_train.py` | A | 0 |
| 1 | data formatter | Dataset → trainer format; token-length stats; drop policy; re-check leakage | `F/format_data.py`, `F/tests/test_format.py` | A | 0 |
| 1 | config author | `c0` (measure) to `c3` as files, with the projection rule | `F/configs/<role>-c0.json` … `-c3.json`, `F/configs/README.md` | A | 0 |
| 1 | eval-hook author | Score an adapter on gold dev with the bake-off scorers; the fine-tuned prompt module | `F/eval_adapter.py`, `F/prompts/<role>_finetuned.py`, `F/tests/test_eval_adapter.py` | A | 0 |
| 1 | export author | Fuse → convert/quantise → Modelfile → `ollama create ospf-<role>:<date>`, one step per call | `F/export.py`, `F/tests/test_export.py` | A | 0 |
| 2 | data-and-config reviewer | C10: leakage, the drop policy, whether the configs climb, the projections | `F/REVIEW-data.md` | A | 1 |
| 2 | code reviewer | C10: wrappers match `trainer.json`; dry runs; no flag recalled | `F/REVIEW-code.md` | A | 1 |
| — | orchestrator | Serial Compute: format, c0, climb, export, test | `M/`, `local-llm/data/datasets/<task>/<dsdate>/mlx/` | C, G | 2 |
| 3 | comparison analyst | Fine-tuned vs base + best prompt on test gold, per intent or per kind | `local-llm/data/eval/<date>-finetune-<role>/COMPARISON.md` | A | serial |
| 3 | overfitting analyst | Loss curves, dev vs test drop, memorisation and closed-world probe | `local-llm/data/eval/<date>-finetune-<role>/OVERFIT.md` | A | serial |
| 4 | orchestrator | Model card, registry (only if it wins), ledger | see Outputs | A | 3 |

Wave 1 is five agents in one message. Wave 2 is two, and Wave 3 two. Fixes go back to the
owner by SendMessage. The researcher may find that the trainer's data format differs from
the contract's default; then you update `F/CONTRACT.md` and message the formatter before
Wave 2.

### Wave 0 contract (`F/CONTRACT.md`)

- **`trainer.json`**: `verified_on`, `mlx_lm_version`, `train_argv` (the argv prefix),
  `flag_map` (config key → flag; for example `batch_size`, `max_seq_len`, `num_layers`, `lora_rank`,
  `learning_rate`, `iters`, `adapter_path`, `data_dir`, `grad_checkpoint`, `seed`), `data_format`,
  `base` (`ollama_tag`, `hf_repo`, `revision`, `quantisation`, `download_gb`, `download_cmd`),
  `memory_cap` (flag or API that bounds the trainer's memory, or null), `peak_report` (how the
  trainer prints its own peak memory, or null), `generate_api` (for `eval_adapter.py`),
  `export_route` (ordered steps with argv), `urls`. Unknown values are `null` with a note, never
  guessed.
- **Config file**: `role`, `task`, `dataset` (path), `batch_size`, `max_seq_len`, `num_layers`,
  `lora_rank`, `learning_rate`, `iters`, `steps_per_eval`, `grad_checkpoint`, `seed` (13),
  `projected_gb` (null for c0), `purpose` (`measure` | `quality`).
- **Formatted data**: `local-llm/data/datasets/<task>/<dsdate>/mlx/{train,valid,test}.jsonl` plus
  `format_report.json` (counts, dropped-over-length count, token p50/p90/p99/max, and whether
  tokens are `exact` or `estimated`). The default line is `{"messages": [...]}`, using the dataset's
  fixed system text. The assistant turn is the target: compact JSON of `target_json` for intake,
  the prose for synthesis. An example over `max_seq_len` is **dropped, never truncated**,
  because a truncated JSON target teaches broken JSON.
- **Run directory `M/`**: `config.json`, `adapters/`, `train_log.jsonl` (`step`, `train_loss`,
  `valid_loss`, `tokens_per_s`, `trainer_peak_gb`), `dev_metrics.json` (bake-off metrics shape),
  `model_card.json`; after export, `fused/` and `Modelfile`.
- **Fine-tuned prompt module** `F/prompts/<role>_finetuned.py` follows the bake-off strategy
  interface. Its system text is the dataset's system text, verbatim. Training and inference
  prompts must match.

## Agent Prompt Templates

Shared template:

```
You are the [ROLE] agent for the llm-finetune skill in the OSPF Ayurveda knowledge-graph
repo (branch local-llm-subproject; work in place, no worktrees, no git).

Read first: CLAUDE.md; local-llm/docs/agent-build-conventions.md (C1, C4, C5, C9, C14,
C15, C17, C20); local-llm/finetune/CONTRACT.md; the decision record
local-llm/docs/decisions/[DECISION RECORD]; local-llm/distill/CONTRACT.md;
local-llm/bakeoff/CONTRACT.md; [EXTRA READING]. Edit none of them.

Task: [TASK BLOCK]

Owned files, the only paths you may create or edit: [OWNED FILES]
Forbidden: data/holdout/, data/processed-blinded-*/, any UNBLINDING file, writes to
data/raw/, local-llm/eval/gold/ (read only through validate_dataset.py --recheck),
requirements.txt, local-llm/config/models.json, every file another agent owns, git,
pip/brew installs, downloads of model weights, starting or stopping Ollama.
You may not load a model, train, fuse or convert. Every such command goes in
g_jobs_requested as a full gate command, e.g.
python3 local-llm/tools/compute_lock.py run --name ft-<job> --class g --need-gb <N> --timeout <s> -- ./venv/bin/python local-llm/finetune/train.py --config <cfg> --run <run>
Each script you write has --dry-run, which prints the exact argv or steps and loads
nothing; tests use it and fake data, and run bare (class A). No flag, repository or
command from memory: read it from local-llm/finetune/trainer.json (C15).

Checks (class A, bare): python3 -m py_compile [YOUR .py FILES]; [CHECK COMMANDS]

End with exactly one JSON object:
{"agent": "[ROLE]", "files_written": [], "checks_run": [{"cmd": "", "exit": 0,
 "summary": ""}], "g_jobs_requested": [], "assumptions": [], "open_issues": []}
```

Task blocks:

- **trainer researcher** (+web; check: `python3 -m json.tool local-llm/finetune/trainer.json` and
  `python3 -m unittest local-llm/finetune/tests/test_train.py`). If the venv has MLX-LM, read the
  LoRA entry point's `--help` (bare: it loads no model). Read the current MLX-LM docs on
  LoRA/QLoRA, fusing and data format. Find the MLX-format repository that matches the
  bake-off winner's family, size and instruction tuning. Prefer an already 4-bit-quantised
  one (QLoRA), because it is the memory-light route. Find how the trainer reports its peak
  memory and whether a flag or API caps it. Find the export route to Ollama that works for
  this architecture, at the same quantisation as the base tag. Fill `trainer.json`. List the
  URLs and anything unverifiable in `TRAINER.md`. Write `train.py --config <f> --run <id>
  [--dry-run]`. It builds argv only from `flag_map`, copies the config into `M/`, and parses
  the trainer's report lines into `train_log.jsonl` as they arrive. It saves adapters at
  every eval step, so a killed run keeps its last checkpoint.
- **data formatter** (check: `python3 -m unittest local-llm/finetune/tests/test_format.py`):
  `format_data.py --task <t> --date <dsdate> [--tokenizer <hf repo>] [--max-tokens N] --out <dir>
  [--dry-run]`. Stream line by line (C20.6). First run `validate_dataset.py --recheck` on the
  three input files and refuse if it fails. Append the assistant turn per the contract.
  Compute token stats with the base tokenizer when `--tokenizer` is given, otherwise characters
  ÷ 4 marked `estimated`. Drop examples over the limit and report the count per intent or
  kind, so that dropping long examples cannot quietly remove one intent. Tests use 20 fake
  lines.
- **config author** (check: `python3 -c` that every config parses and has every contract
  key). `c0` has `purpose: measure`: batch 1, `max_seq_len` = the p90 token length rounded
  up to 64 (cap 1024 intake, 2048 synthesis), 4 adapted layers, a small rank, and
  `iters` just long enough to reach a stable peak. `c1`–`c3` each raise **one** dimension
  (adapted layers, then `max_seq_len`, then `iters` and learning rate). Batch size stays ≤ 2.
  `configs/README.md` states the projection: `projected_gb = w + (p0 − w) × r + 0.5`. Here
  `w` is the base model's measured inference peak (registry `peak_gb`), `p0` is c0's measured
  peak, and `r` = (batch × max_seq_len × num_layers) of the config ÷ the same product for c0.
- **eval-hook author** (check: its unit test with `--dry-run`): `eval_adapter.py --config <f>
  --run <id> --split dev --out M/ [--dry-run]`. Load base + adapter through `generate_api`
  from `trainer.json`. Generate serially, with the same `num_ctx`, temperature and
  `max-tokens` as the bake-off winner's setting. Write `raw.jsonl` in the bake-off shape, then
  call `score_<role>.py` on it. Write `F/prompts/<role>_finetuned.py`.
- **export author** (check: its unit test with `--dry-run`): `export.py --run <id> --tag
  ospf-<role>:<date> --step <fuse|create> [--dry-run]`. Every step is one gated call. The
  Modelfile carries the dataset's system text, the base tag's chat template and `num_ctx`.
  `--step create` runs the `ollama create` route from `trainer.json`. Print `ollama show`
  for the new tag afterwards.

Reviewer template (Wave 2): use the same header (reviewers may read every finetune file),
then:

```
You are an independent reviewer (C10) of [PATHS]; you wrote none of it. [Data/config:
re-run validate_dataset.py --recheck on the formatted files; check no example was
truncated, the per-intent drop counts, that every assistant turn equals its target, that
c0 is the smallest on every dimension and each later config raises one, and recompute
one projection by hand.] [Code: run every unit test and every --dry-run; check each flag
in the printed argv against trainer.json and the help text cited in TRAINER.md, the
adapter checkpointing, that train and inference prompts share the system text, and
that export quantises to the base tag's level.] Write [REVIEW PATH] as a table:
item | severity (error|warn) | problem | evidence | fix. Add "findings": [] to your JSON.
```

Analyst template (Wave 3): same header, then: "Read `M/*/train_log.jsonl`,
`dev_metrics.json`, and the test `metrics.json` of both the fine-tuned model and the
base + best prompt (the bake-off's `test/`). [Comparison: per-intent or per-kind deltas
with item ids; is the gain larger than one test item (1/n)?] [Overfitting: train/valid
loss gap and where valid loss turned up; the dev-to-test drop; surfaces in outputs that
are absent from the question (intake); closed-world violations against the base
(synthesis), where a rise means the adapter learned facts.] Write [REPORT PATH]. Add
"findings": []."

## Serial Compute

**Probe first (C20.1).** Run `python3 local-llm/tools/compute_lock.py probe` and record
available GB, pressure and swap. If pressure is critical, or available memory is below
c0's need + 2 GB, stop and tell the user what holds memory. **Unload Ollama before
training (C20.3):** `ollama ps` must list nothing; `ollama stop <model>` otherwise.

You run every job, strictly one after another. `<w>` = the base's measured `peak_gb` from
the registry, or the C13 estimate if none.

| Job | Class | Gate command | Expected | If refused (75) or killed (99) |
|---|---|---|---|---|
| download base (after the yes) | none: download, no load | `download_cmd` from `trainer.json` | minutes | Report |
| ft-format-`<role>` | c | `python3 local-llm/tools/compute_lock.py run --name ft-format-<role> --class c --need-gb 1 --timeout 900 --admit-timeout 600 -- ./venv/bin/python local-llm/finetune/format_data.py --task <task> --date <dsdate> --tokenizer <hf repo> --out local-llm/data/datasets/<task>/<dsdate>/mlx` | < 3 min | Stream harder or report |
| ft-train-`<role>`-c0 | g | `python3 local-llm/tools/compute_lock.py run --name ft-train-<role>-c0 --class g --need-gb <w + 2> --timeout 2700 --admit-timeout 600 -- ./venv/bin/python local-llm/finetune/train.py --config local-llm/finetune/configs/<role>-c0.json --run <date>-c0` | 10–40 min | 75: report; nothing smaller exists. 99 over `--max-gb`: the logged peak is c0's measurement; one re-run with `--need-gb` = peak + 0.5 if ≤ 12 and it fits. 99 swap, pressure or timeout: stop and report |
| ft-dev-`<role>`-`<cfg>` (after each train) | g | `python3 local-llm/tools/compute_lock.py run --name ft-dev-<role>-<cfg> --class g --need-gb <w + 1> --timeout 1800 --admit-timeout 600 -- env HF_HUB_OFFLINE=1 ./venv/bin/python local-llm/finetune/eval_adapter.py --config local-llm/finetune/configs/<role>-<cfg>.json --run <date>-<cfg> --split dev --out local-llm/data/models/<task>/<date>-<cfg>` | 5–20 min | Report |
| ft-train-`<role>`-c`<k>` (climb) | g | as c0, with `--name ft-train-<role>-c<k> --need-gb <projected_gb>` and `--config …/<role>-c<k>.json --run <date>-c<k>` | 15–90 min | 75: record `does not fit (projected X)`; skip larger configs. 99: record the peak; skip larger. Never retry unchanged |
| ft-fuse-`<role>` (best config) | g | `python3 local-llm/tools/compute_lock.py run --name ft-fuse-<role> --class g --need-gb <w + 2> --timeout 1800 --admit-timeout 600 -- ./venv/bin/python local-llm/finetune/export.py --run <date>-<best> --tag ospf-<role>:<date> --step fuse` | 5–15 min | Report |
| ft-create-`<role>` | g | `python3 local-llm/tools/compute_lock.py run --name ft-create-<role> --class g --need-gb <w + 2> --timeout 1800 --admit-timeout 600 --also-measure ollama --on-exit "ollama stop ospf-<role>:<date>" -- ./venv/bin/python local-llm/finetune/export.py --run <date>-<best> --tag ospf-<role>:<date> --step create` | 5–15 min | Report |
| ft-test-`<role>` (once) | g | `python3 local-llm/tools/compute_lock.py run --name ft-test-<role> --class g --need-gb <w + 0.5> --timeout 3600 --admit-timeout 600 --also-measure ollama --on-exit "ollama stop ospf-<role>:<date>" -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 ./venv/bin/python local-llm/bakeoff/run.py --role <role> --model ospf-<role>:<date> --prompts local-llm/finetune/prompts/<role>_finetuned.py --grid local-llm/bakeoff/grid.json --settings <winner setting> --split test --out local-llm/data/eval/<date>-finetune-<role>/test` | 5–40 min | Report |

`ollama create` does its work inside the Ollama server, which is why that job measures
`ollama` too. Confirm `HF_HUB_OFFLINE` against current Hugging Face docs (C15). It proves
that evaluation fetches nothing.

**c0 measures; check the measurement.** MLX allocates through Metal. After c0, compare
the gate's `peak_gb` with the trainer's own `trainer_peak_gb` and with the drop in the
probe's available memory. If the gate reads lower, it is under-counting Metal memory, and
its `--max-gb` watchdog is not protecting you. Use the largest of the three figures as
`p0`. Set the trainer's `memory_cap` (if `trainer.json` has one) to `--need-gb` on every
later run, and tell the user.

**Climb, do not leap (C20.5).** Read measured peaks by job name:
`python3 -c "import json;[print(r['name'],r.get('peak_gb'),r.get('exit'),r.get('kill_reason') or r.get('refused_reason')) for r in map(json.loads,open('local-llm/data/runtime/memory_log.jsonl')) if r['name'].startswith('ft-')]"`.
Compute each config's `projected_gb` with the README rule from `p0`. Submit it only if it
is ≤ 12 and the probe shows available ≥ projection + 2. Otherwise record `does not fit
(projected X GB, available Y GB)` and stop climbing. After each run, compare its measured
peak with its projection. If it is more than 25 % higher, recompute the rest from the new
measurement before going on.

**Choosing the configuration: on gold dev, not on loss.** Rank by the role's primary
metric in `dev_metrics.json`; valid loss only detects overfitting. This is the Phase A
lesson again: the easy aggregate (AUC there, loss here) can disagree with the task
metric. Prefer the smaller config on ties.

**Leave nothing behind (C20.9).**

```bash
python3 local-llm/tools/compute_lock.py status        # expect: free
ollama ps                                             # expect: no model listed
pgrep -fl 'local-llm/'                                # expect: nothing (no stray trainer)
pgrep -fl mlx_lm                                      # expect: nothing
```

## Integration and Verification

```bash
python3 -m unittest discover -s local-llm/finetune/tests -v
python3 local-llm/tools/compute_lock.py run --name ft-dryrun --class c --need-gb 1 --timeout 300 -- ./venv/bin/python local-llm/finetune/train.py --config local-llm/finetune/configs/<role>-c0.json --run dry --dry-run
cat local-llm/data/datasets/<task>/<dsdate>/mlx/format_report.json
ls local-llm/data/models/<task>/*/train_log.jsonl local-llm/data/models/<task>/*/dev_metrics.json
ls local-llm/data/eval/<date>-finetune-<role>/test/metrics.json local-llm/data/eval/*-bakeoff-<role>/test/metrics.json
```

Write `M/model_card.json` for the best run: base (tag, repository, revision), dataset
path, the card's SHA-256, training example counts per intent or kind with the provenance
mix (C18), the config, the trainer version, final train and valid loss, peak GB (gate and
trainer), dev and test metrics beside base + best prompt, the verdict, and
`known_limits` ("format and register only; facts come from the graph").

**Exit criterion: register only if it wins.** On test, the fine-tuned model beats base +
best prompt on the primary metric by more than one test item. It is no worse on the
gates: JSON validity and truncation for intake; no rise in closed-world violations for
synthesis. Its peak GB is no more than base + 1. Then update only that role's key in
`local-llm/config/models.json` (C5). Use tag `ospf-<role>:<date>` and the prompt module
path, keep the replaced entry under `previous`, and add the model card path. Also add a
"Fine-tune" section to the role's decision record.

When it fails: register nothing. Record the result in the decision record and the ledger.
Tell the user whether the gap is one more data can fix (Wave 3's taxonomy →
`/llm-distill-dataset`) or one this machine cannot (memory).

## Local-Only Proof

```bash
grep -rnE 'anthropic|openai|generativelanguage|api\.(anthropic|openai|mistral|cohere)' local-llm/finetune/   # expect nothing
```

The `ft-test` job runs the fine-tuned model through Ollama with remote keys unset and
remote hosts unreachable (C16). The dev evaluations run with `HF_HUB_OFFLINE=1`. Record
both in the ledger. The base download is a build-time step, not a runtime dependency.

## Outputs

- `local-llm/finetune/` (creates): `CONTRACT.md`, `trainer.json`, `TRAINER.md`, `train.py`,
  `format_data.py`, `eval_adapter.py`, `export.py`, `configs/`, `prompts/`, `REVIEW-*.md`,
  `tests/`.
- `local-llm/data/datasets/<task>/<dsdate>/mlx/` (creates); `local-llm/data/models/<task>/<date>-<cfg>/`
  (creates; git-ignored); `local-llm/data/eval/<date>-finetune-<role>/` with
  `COMPARISON.md`, `OVERFIT.md`, `test/` (creates); the Ollama tag `ospf-<role>:<date>`.
- Ledger (C12): append `### <date> — llm-finetune` to `local-llm/docs/build-status.md`
  (create it with the C12 phase table if missing). Include configs run and not run (with
  projections), c0's peak (gate and trainer), the best config's dev and test against the
  base, registered or not, every refusal or kill, and the local-only proof.
- Tell the user: the comparison table, the memory climb, whether it was registered, the
  disk used by weights and fused models, and the files ready to stage (C19). Next:
  `/llm-eval`, then `/llm-intake-builder` or `/llm-synthesis-builder` if they must adopt the
  new tag.

## Guardrails

- Format and register only, never facts. Gold never trains anything: `--recheck` runs
  before formatting, and test is evaluated once (C17, C18).
- Smallest configuration first, run to measure. 7–8B only with ≥ 14 GB available; nothing
  larger; no job above 12 GB. A refusal or kill means reduce or report, never retry
  unchanged or run bare (C20).
- Ollama is unloaded before training. One model resident at a time. Nothing loaded at the
  end.
- Every flag, repository and export step comes from `trainer.json`, verified at run time
  (C15). Ask before every install and download (C14).
- Never read `data/holdout/`, `data/processed-blinded-*/` or `UNBLINDING*` files (C17).
- Agents load nothing and start no server (C20.8). Skills do not commit (C19).

Use the text that follows this command as the scope of this run — the role (intake or synthesis), a dataset date, or a cap on configurations to try:
