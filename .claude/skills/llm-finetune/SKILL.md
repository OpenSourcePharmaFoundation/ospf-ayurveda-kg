---
name: llm-finetune
description: LoRA-adapt the chosen small local model for a narrow format or register task (intake JSON, synthesis style) when the bake-off shows prompting alone misses the exit criterion, measuring memory from the smallest configuration up
when_to_use: Only after llm-model-bakeoff recorded meets_exit false for a role and llm-distill-dataset built that role's dataset; never to teach the model facts
allowed-tools: Bash Read Edit Write Agent SendMessage WebSearch WebFetch
---

First, reread these files to ensure you have full context:
1. `CLAUDE.md` at the project root
2. This skill file
3. `local-llm/docs/agent-build-conventions.md`. C1, C2, C4, C5, C9, C10, C13–C15, C17, C18 and C20 matter most; C20.5 sets the fine-tuning limits
4. `docs/todos/2026-07-27-local-llm-todo.md` "Step 2: Give the LLM access to graph data (RAG, not fine-tuning)": facts come from the graph at query time, never from weights
5. `local-llm/local-ai-network-plan.md` §3, §6, §9, §12 ("SLM JSON reliability")
6. The newest `local-llm/docs/decisions/<date>-model-selection-<role>.md` and `local-llm/bakeoff/CONTRACT.md` (from `/llm-model-bakeoff`)
7. `local-llm/distill/CONTRACT.md` and the dataset's `dataset_card.json` (from `/llm-distill-dataset`); `local-llm/eval/gold/MANIFEST.json`; `local-llm/docs/build-status.md` if it exists

## Role

You are the **fine-tuning orchestrator**. You adapt a base model with LoRA so that it
does a **narrow format or register task** better than prompting alone:

| Role | Dataset task | Primary metric (gold, bake-off scorer) | Base |
|---|---|---|---|
| `intake` | `intake_router` | intent accuracy; JSON validity is a gate | the registered intake model (3–4B): the normal case |
| `synthesis` | `synthesis_style` | entity + PMID violation rate, then section completeness | the best ≤ 8B bake-off candidate that ran. Only with ≥ 14 GB available (C20.5). With about 9 GB typical, expect "not attempted" |

**Never for injecting facts.** Refuse any request to "teach the model the graph", the
drugs or the OM genes, citing the July decision. An adapter that raises closed-world
violations has learned facts, and it is rejected. Nothing above 8B is fine-tuned; no job
exceeds 12 GB (C13). `rubric_explain` is out of scope unless the scope text names it.
With no scope text, the roles are those whose newest decision record has the line
`meets_exit: false`.

Agents pin the trainer's command and flags, and write the formatter, configurations,
evaluation hook and exporter. They also review and analyse. **You** run every gated job,
one at a time. **The first training run is always the smallest configuration, run only
to measure.** Later configurations are admitted only if their projected peak fits.

**Verify, do not recall (C15).** This file states no trainer flag, base repository or
export command as fact. MLX-LM's LoRA entry point and flags change between versions. The
Hugging Face weights MLX trains on are not the Ollama file the bake-off measured. The way
back into Ollama depends on the architecture. The trainer researcher verifies all of this
and writes it to `trainer.json`; everything else reads that file.

Shell variables do not persist between Bash calls: write dates literally. `<task>` =
the role's dataset task; `<dsdate>` = the dataset date; `<run>` = `<date>-<cfg>`.

## Preconditions

```bash
grep -l '^meets_exit: false' local-llm/docs/decisions/*-model-selection-*.md   # else /llm-model-bakeoff, or not warranted
ls local-llm/data/datasets/<task>/<dsdate>/train.jsonl local-llm/data/datasets/<task>/<dsdate>/valid.jsonl \
   local-llm/data/datasets/<task>/<dsdate>/test.jsonl local-llm/data/datasets/<task>/<dsdate>/dataset_card.json   # else /llm-distill-dataset
ls local-llm/bakeoff/run.py local-llm/bakeoff/score_intake.py local-llm/bakeoff/score_synthesis.py \
   local-llm/distill/validate_dataset.py local-llm/config/models.json local-llm/eval/gold/MANIFEST.json
ls ./venv/bin/python && ./venv/bin/python -c "import mlx_lm; print(mlx_lm.__version__)"
command -v ollama && ollama ps                                     # must list no model
python3 local-llm/tools/compute_lock.py probe
python3 local-llm/tools/compute_lock.py status                     # expect: free
```

- The newest record says `meets_exit: true`: fine-tuning is not warranted. Stop unless
  the user insists, and if they do, note it in the model card.
- No `./venv`, or `mlx_lm` not importable: show the user the command and download size,
  and get a yes for each (C14). You, not an agent, add the line to `requirements.txt` (C5).
- Synthesis with under 14 GB available: record `not attempted: needs ≥ 14 GB, probe shows
  X GB` in the ledger, say what holds memory, and stop for that role. Never try anyway.
- `ollama ps` lists a model: run `ollama stop <model>` and check again. Ollama is unloaded
  before any training (C20.3).
- Server down (needed from the Ollama dev run on): start it only with
  `local-llm/runtime/start_server.sh`, as `SERVER.md` records (C20.8).

## Parallel Agent Plan

`F` = `local-llm/finetune`; `M` = `local-llm/data/models/<task>/<run>` (git-ignored by
`local-llm/data/.gitignore` `models/`); `X` = `local-llm/data/datasets/<task>/<dsdate>/mlx`.

| Wave | Agent | Task | Owned files (all creates) | Class | Depends on |
|---|---|---|---|---|---|
| 0 | orchestrator | Probe; read the decision record and the dataset card; write the contract | `F/CONTRACT.md` | A | bake-off, dataset |
| 1 | trainer researcher (+web) | Pin the command, flags, data format, base repository, memory reporting and cap, and an export route that fits ≤ 12 GB; the wrapper | `F/trainer.json`, `F/TRAINER.md`, `F/train.py`, `F/tests/test_train.py` | A | 0 |
| 1 | data formatter | Dataset → trainer format, one directory per sequence length; drop, never truncate | `F/format_data.py`, `F/tests/test_format.py` | A | 0 |
| 1 | config author | `c0` (measure) to `c3`, plus the projection rule | `F/configs/<role>-c0.json` … `-c3.json`, `F/configs/README.md` | A | 0 |
| 1 | eval-hook author | Score an adapter on gold dev with the bake-off scorers; the fine-tuned prompt module | `F/eval_adapter.py`, `F/prompts/<role>_finetuned.py`, `F/tests/test_eval_adapter.py` | A | 0 |
| 1 | export author | One step per call, from `trainer.json` `export_route`; writes the Modelfile | `F/export.py`, `F/tests/test_export.py` | A | 0 |
| — | orchestrator | Show the base download and get a yes; download; the `ft-format` job | `X/` | C | 1 |
| 2 | data-and-config reviewer | C10: leakage, drop counts, configs climb, projections | `F/REVIEW-data.md` | A | format |
| 2 | code reviewer | C10: wrappers match `trainer.json`; dry runs; no recalled flag | `F/REVIEW-code.md` | A | 1 |
| — | orchestrator | Serial Compute: c0, climb, export, test | `M/`, `F/configs/*` (`projected_gb`, `memory_cap_gb` after c0) | G | 2 |
| 3 | comparison analyst | Fine-tuned against base + best prompt on test gold | `local-llm/data/eval/<date>-finetune-<role>/COMPARISON.md` | A | serial |
| 3 | overfitting analyst | Loss curves, dev-to-test drop, memorisation and closed-world probe | `local-llm/data/eval/<date>-finetune-<role>/OVERFIT.md` | A | serial |
| 4 | orchestrator | Model card, registry (only if it wins), ledger | see Outputs | A | 3 |

Wave 1 is five agents in one message; Waves 2 and 3 are two each. Once Wave 1's agents
have returned, their configs are yours to update (C5): `projected_gb` and
`memory_cap_gb`. If the researcher finds a data format that differs from the default,
update `F/CONTRACT.md` and message the formatter before `ft-format`.

### Wave 0 contract (`F/CONTRACT.md`)

- **`trainer.json`** has these keys:
  - `verified_on`, `mlx_lm_version`, `train_argv` (the argv prefix)
  - `flag_map`: config key → flag, for `batch_size`, `max_seq_len`, `num_layers`, `lora_rank`,
    `learning_rate`, `iters`, `steps_per_eval`, `save_every`, `adapter_path`, `data_dir`,
    `grad_checkpoint`, `seed`
  - `data_format`; `chat_template_note` (whether training's template matches the Ollama base tag's)
  - `base`: `hf_repo`, `revision`, `quantisation`, `download_gb`, `download_cmd`, `matches_ollama_tag`
  - `memory_cap`: `{kind: flag|api|null, how}`; `peak_report` (how the trainer prints its peak);
    `generate_api`
  - `export_route`: ordered steps `{name, argv, est_peak_gb, needs_install}`, every
    `est_peak_gb` ≤ 12 or the route is `null`; `urls`

  Unknown values are `null` with a note, never guessed.
- **Config** keys: `role`, `task`, `dataset`, `batch_size` (1 or 2), `max_seq_len` (`"p90"` |
  `"p99"`, resolved by `train.py` from `format_report.json`), `num_layers`, `lora_rank` (fixed
  across configs), `learning_rate`, `iters`, `steps_per_eval`, `save_every`, `grad_checkpoint`
  (fixed), `seed` 13, `purpose` (`measure` | `quality`), `projected_gb`, `memory_cap_gb`
  (both null until you set them after c0).
- **Formatted data** `X/L<n>/{train,valid,test}.jsonl`, one directory each for the p90 and p99
  token lengths (rounded up to 64), plus `X/L<n>/ids.jsonl`, the source example `id` per line in
  the same order. `X/format_report.json` holds counts, drops per length per intent or kind,
  token p50/p90/p99/max, and `exact` or `estimated`. A line is `{"messages": [...]}`: the
  dataset's messages with the assistant turn last. If the last message is not `assistant`, the
  turn is compact JSON of `target_json` (intake). A prose task with no assistant message is
  refused and reported to `/llm-distill-dataset`. **Over-length examples are dropped, never
  truncated:** a cut JSON target teaches broken JSON.
- **Run directory `M/`**: `config.json` (resolved), `adapters/`, `train_log.jsonl` (`step`,
  `train_loss`, `valid_loss`, `tokens_per_s`, `trainer_peak_gb`), `dev/` (bake-off `raw.jsonl`,
  `metrics.json`), `model_card.json`, and after export `fused/`, `Modelfile`, `ollama_dev/`.
- **Evaluation**: gold items are rendered exactly as the dataset's user content was:
  compact JSON for synthesis (`question`, `query_plan`, `analysis_result`); question text,
  plus the previous `RouterOutput` for follow-ups, for intake.
  `F/prompts/<role>_finetuned.py` follows the bake-off strategy interface and sends the
  dataset's system text verbatim. The Modelfile sets no SYSTEM, so it is never sent twice.
  MLX evaluation has no constrained decoding, so every config is compared under
  `format: none`. Constrained decoding returns only in the Ollama runs.

## Agent Prompt Templates

Shared template:

```
You are the [ROLE] agent for the llm-finetune skill in the OSPF Ayurveda knowledge-graph
repo (branch local-llm-subproject; work in place, no worktrees, no git).

Read first: CLAUDE.md; local-llm/docs/agent-build-conventions.md (C1, C4, C5, C9, C14,
C15, C17, C20); local-llm/finetune/CONTRACT.md; local-llm/docs/decisions/[DECISION
RECORD]; local-llm/distill/CONTRACT.md; local-llm/bakeoff/CONTRACT.md; [EXTRA READING].
Edit none of them.

Task: [TASK BLOCK]

Owned files, the only paths you may create or edit: [OWNED FILES]
Forbidden: data/holdout/, data/processed-blinded-*/, any UNBLINDING file, writes to
data/raw/, local-llm/eval/gold/ text (MANIFEST.json and validate_dataset.py --recheck
are allowed), requirements.txt, local-llm/config/models.json, every file another agent
owns, git, installs, weight downloads, starting or stopping Ollama.
You may not load a model, train, fuse or convert. Each such command goes in
g_jobs_requested as a full gate command, e.g.
python3 local-llm/tools/compute_lock.py run --name ft-<job> --class g --need-gb <N> --timeout <s> -- ./venv/bin/python local-llm/finetune/train.py --config <cfg> --run <run>
Every script has --dry-run (prints argv or steps, loads nothing) and imports mlx_lm
lazily, so its tests run bare with the system python3. No flag, repository or command
from memory: read local-llm/finetune/trainer.json (C15).

Checks (class A, bare): python3 -m py_compile [YOUR .py FILES]; [CHECK COMMANDS]

End with exactly one JSON object:
{"agent": "[ROLE]", "files_written": [], "checks_run": [{"cmd": "", "exit": 0,
 "summary": ""}], "g_jobs_requested": [], "assumptions": [], "open_issues": []}
```

Task blocks:

- **trainer researcher** (+web; checks: `python3 -m json.tool local-llm/finetune/trainer.json`,
  `python3 -m unittest local-llm/finetune/tests/test_train.py`).
  - If the venv has MLX-LM, read the LoRA entry point's `--help` (bare: it loads nothing). Read
    current MLX-LM docs on LoRA/QLoRA, data format, fusing and memory.
  - Find the MLX-format repository for the base family, size and instruction tuning. Prefer one
    already 4-bit-quantised (QLoRA).
  - Find how the trainer reports its peak and whether a flag or API caps it.
  - Find an export route to Ollama at the base tag's quantisation, **every step ≤ 12 GB**: for
    example, fusing into the quantised base, or an Ollama adapter import if supported for this
    architecture. Mark any step that needs a new tool (`needs_install`).
  - Check whether training's chat template matches the Ollama base tag's.
  - Write `train.py --config <f> --run <id> [--dry-run]`. It resolves `max_seq_len` and the `X/L<n>`
    directory from `format_report.json`, builds argv from `flag_map`, and applies `memory_cap_gb`
    through `memory_cap` (when the cap is an API, `train.py` must call the trainer in-process).
    It copies the resolved config into `M/` and parses report lines into `train_log.jsonl` as
    they arrive. Adapters are saved every `save_every` steps, so a killed run keeps a checkpoint.
- **data formatter** (check: `python3 -m unittest local-llm/finetune/tests/test_format.py`):
  `format_data.py --task <t> --date <dsdate> [--tokenizer <hf repo>] --out X [--dry-run]`.
  First run `validate_dataset.py --task <t> --date <dsdate> --recheck` on the three dataset
  files, and refuse if it fails. Stream (C20.6). Write the contract's per-length directories
  and `ids.jsonl`. Token counts use the base tokenizer if given, else characters ÷ 4 marked
  `estimated`. Report drops per intent or kind, so dropping long examples cannot quietly
  remove an intent. Tests use 20 fake lines.
- **config author** (check: `python3 -c` that every config parses with every contract key).
  - `c0`: `purpose: measure`, batch 1, `max_seq_len: "p90"`, 4 layers, a small rank, `iters`
    just long enough for a stable peak.
  - Each next config **raises exactly one dimension**, cumulatively: c1 layers 4 → 8; c2
    `max_seq_len` p90 → p99; c3 `iters` doubled (the learning rate unchanged).
  - `configs/README.md` states the projection: `projected_gb = w + (p0 − w) × r + 0.5`. Here
    `w` is the base's measured inference peak (registry `peak_gb`), `p0` is c0's measured peak,
    and `r` = (batch × resolved max_seq_len × num_layers) ÷ c0's product. Rank and checkpointing
    are fixed, so they cancel out.
- **eval-hook author** (check: its unit test with `--dry-run`): `eval_adapter.py --config <f>
  --run <id> --split dev [--gold <default per role>] [--index local-llm/data/graph/graph_node_index.csv]
  --out M/dev [--dry-run]`. Load base + adapter through `generate_api`, serially, using the
  bake-off winner's `temperature`, `num_ctx` as the context limit and `num_predict` as the
  maximum new tokens. Write `raw.jsonl` in the bake-off shape: `model_digest` =
  `mlx:<repo>@<revision>+<run>`, `truncated` when generation hit the token limit, `repaired`
  false. Then call `score_<role>.py` into `M/dev/`. Also write `F/prompts/<role>_finetuned.py`.
- **export author** (check: its unit test with `--dry-run`): `export.py --run <id> --tag
  ospf-<role>:<date> --step <name> [--dry-run]`, with one call per `export_route` step plus
  `modelfile`. The Modelfile has no SYSTEM and copies the base tag's TEMPLATE and `num_ctx`
  (shown by `ollama show`; confirm the option, C15). After `create`, print `ollama show` for
  the new tag.

Reviewer template (Wave 2): use the same header (reviewers may read every finetune file).
Then:

```
You are an independent reviewer (C10) of [PATHS]; you wrote none of it. [Data/config:
confirm every id in X/L*/ids.jsonl is in the rechecked dataset files; no example
truncated; the assistant turn equals its target; drop counts per intent; c0 smallest
on every dimension and each later config raises exactly one; recompute one projection.]
[Code: run every unit test and --dry-run; check each printed flag against trainer.json
and the help text cited in TRAINER.md; checkpointing; the memory cap actually applied;
train and inference share the system text; every export step's est_peak_gb ≤ 12.]
Write [REVIEW PATH] as a table: item | severity (error|warn) | problem | evidence | fix.
Add "findings": [] to your JSON.
```

Analyst template (Wave 3): the same header. Read
`local-llm/data/models/<task>/*/train_log.jsonl` and `*/dev/metrics.json`, the fine-tuned
`test/metrics.json`, and the bake-off's test cell for the winning strategy (date from the
decision record). Then:
- Comparison: per-intent or per-kind deltas with item ids; is the gain larger than one
  test item (1/n)?
- Overfitting: the train/valid loss gap and where valid loss turned up; the MLX-dev to
  Ollama-dev to test drops; surfaces in outputs that are absent from the question (intake);
  closed-world violations against the base (synthesis: a rise means learned facts).

Write the report path. Add "findings": [].

## Serial Compute

**Probe first (C20.1):** `python3 local-llm/tools/compute_lock.py probe` (available GB,
pressure, swap). If pressure is critical, or available memory is under c0's need + 2,
stop and say what holds memory. `ollama ps` must list nothing. `<w>` = the base's
registry `peak_gb` (or the C13 estimate). Training jobs set `--swap-growth-gb 1`: the
gate may not see Metal memory (below), and swap growth is the kill it does see.

| Job | Class | Gate command | Expected | If refused (75) or killed (99) |
|---|---|---|---|---|
| download base (after the yes) | none: download | `download_cmd` from `trainer.json` | minutes | Report |
| ft-format-`<role>` | c | `python3 local-llm/tools/compute_lock.py run --name ft-format-<role> --class c --need-gb 1 --timeout 900 --admit-timeout 600 -- ./venv/bin/python local-llm/finetune/format_data.py --task <task> --date <dsdate> --tokenizer <hf repo> --out local-llm/data/datasets/<task>/<dsdate>/mlx` | < 3 min | Make it leaner, or report |
| ft-train-`<role>`-c0 | g | `python3 local-llm/tools/compute_lock.py run --name ft-train-<role>-c0 --class g --need-gb <w + 2> --timeout 2700 --admit-timeout 600 --swap-growth-gb 1 -- ./venv/bin/python local-llm/finetune/train.py --config local-llm/finetune/configs/<role>-c0.json --run <date>-c0` | 10–40 min | 75: **one** reduced c0r (2 layers, the same length, need = C13 estimate + 1); refused again → report. 99 footprint: the peak was cut off at `--max-gb`; one run of the reduced c0r with need = that `--max-gb`, if ≤ 12 and it fits, else report. 99 swap, pressure or timeout: stop and report |
| ft-dev-`<role>`-`<cfg>` (after each train) | g | `python3 local-llm/tools/compute_lock.py run --name ft-dev-<role>-<cfg> --class g --need-gb <w + 1> --timeout 1800 --admit-timeout 600 -- env HF_HUB_OFFLINE=1 ./venv/bin/python local-llm/finetune/eval_adapter.py --config local-llm/finetune/configs/<role>-<cfg>.json --run <date>-<cfg> --split dev --out local-llm/data/models/<task>/<date>-<cfg>/dev` | 5–20 min | Report; stop the climb |
| ft-train-`<role>`-c`<k>` | g | as c0 with `--name ft-train-<role>-c<k> --need-gb <projected_gb>`, `--config …/<role>-c<k>.json --run <date>-c<k>` | 15–90 min | 75: `does not fit (projected X)`. 99: record the peak. Either way skip larger configs; never retry unchanged |
| ft-export-`<role>`-`<step>` (each route step) | g | `python3 local-llm/tools/compute_lock.py run --name ft-export-<role>-<step> --class g --need-gb <step est_peak_gb> --timeout 1800 --admit-timeout 600 --also-measure ollama --on-exit "ollama stop ospf-<role>:<date>" -- ./venv/bin/python local-llm/finetune/export.py --run <date>-<best> --tag ospf-<role>:<date> --step <step>` | 5–15 min each | Report; the adapter is kept and nothing is registered |
| ft-ollama-dev-`<role>` | g | as ft-test below with `--name ft-ollama-dev-<role> --split dev --out local-llm/data/models/<task>/<date>-<best>/ollama_dev` | 5–20 min | Report |
| ft-test-`<role>` (once) | g | `python3 local-llm/tools/compute_lock.py run --name ft-test-<role> --class g --need-gb <w + 0.5> --timeout 3600 --admit-timeout 600 --also-measure ollama --on-exit "ollama stop ospf-<role>:<date>" -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 ./venv/bin/python local-llm/bakeoff/run.py --role <role> --model ospf-<role>:<date> --prompts local-llm/finetune/prompts/<role>_finetuned.py --settings <winner setting> --split test --out local-llm/data/eval/<date>-finetune-<role>/test` | 5–40 min | Report |

**Notes on the queue:**
- After the two Ollama runs, score bare with `python3 local-llm/bakeoff/score_<role>.py
  --raw <out>/raw.jsonl --out <out>`.
- `--step modelfile` writes a file and loads nothing: run it bare.
- A non-zero `on_exit_status` after an export step only means nothing was loaded.
- If `export_route` is `null`, or a step needs an install, ask the user (C14) or stop with
  the adapter kept.
- If the Ollama dev score falls more than one item below the MLX dev score, the export lost
  quality. Report that before testing.

**c0 measures; check the measurement.** MLX allocates through Metal, which the gate's `ps`
RSS may not count. After c0, `p0` is the largest of three figures: the gate's `peak_gb`,
the trainer's `trainer_peak_gb`, and the probe's drop in available memory. Set
`memory_cap_gb` = each later config's `--need-gb` (if `trainer.json` has a cap). Tell the
user when the gate read lower: its `--max-gb` kill then does not protect, but the swap kill
still does.

**Climb, do not leap (C20.5).** Read the peaks:
`python3 -c "import json;[print(r['name'],r.get('peak_gb'),r.get('exit'),r.get('kill_reason') or r.get('refused_reason')) for r in map(json.loads,open('local-llm/data/runtime/memory_log.jsonl')) if r['name'].startswith('ft-')]"`.
Write each config's `projected_gb` with the README rule. Submit only if it is ≤ 12 and
the probe shows available ≥ projection + 2; otherwise record `does not fit (projected X GB,
available Y GB)` and stop climbing. If a run's measured peak is over 25 % above its
projection, recompute the remaining projections from it.

**Choosing the config: on gold dev, not on loss.** Rank by the primary metric in
`M/dev/metrics.json`; valid loss only detects overfitting. That is the Phase A lesson again:
the easy aggregate (AUC there, loss here) can disagree with the task metric. On a tie,
prefer the smaller config. Export only the chosen config.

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
ls local-llm/data/models/<task>/*/train_log.jsonl local-llm/data/models/<task>/*/dev/metrics.json local-llm/data/eval/<date>-finetune-<role>/test/metrics.json
```

Write `M/model_card.json` for the chosen run. It holds:
- the base (Ollama tag, repository, revision) and the dataset path with its card's SHA-256
- training examples per intent or kind with the provenance mix (C18)
- the resolved config, the trainer version, and final train and valid loss
- peak GB (gate, trainer, probe drop)
- MLX dev, Ollama dev and test metrics beside base + best prompt
- the verdict, and `known_limits` ("format and register only; facts come from the graph").

**Exit criterion: register only if it wins.** On test, the fine-tuned model must beat the
bake-off's base + best prompt (and, for synthesis, the registered model) on the primary
metric by more than one test item. It must be no worse on the gates: JSON validity and
truncation for intake; no rise in violations for synthesis. Its peak GB must be no more than
base + 1. Then update only that role's key in `local-llm/config/models.json` (C5): tag
`ospf-<role>:<date>`, `prompt_module`, `peak_gb`, the model card path, with the old entry under
`previous`. Add a "Fine-tune" section to the decision record.

When it fails: register nothing. Record the result in the decision record and the ledger.
Tell the user whether more data could close the gap (Wave 3 → `/llm-distill-dataset`) or
this machine cannot (memory).

## Local-Only Proof

```bash
grep -rnE 'anthropic|openai|generativelanguage|api\.(anthropic|openai|mistral|cohere)' local-llm/finetune/   # expect nothing
```

`ft-test` runs the fine-tuned model through Ollama with remote keys unset and remote hosts
unreachable (C16). The MLX dev runs use `HF_HUB_OFFLINE=1` (confirm the name, C15). Record
both in the ledger. The base download is a build-time step, not a runtime dependency.

## Outputs

- `local-llm/finetune/` (creates): `CONTRACT.md`, `trainer.json`, `TRAINER.md`, `train.py`,
  `format_data.py`, `eval_adapter.py`, `export.py`, `configs/`, `prompts/`, reviews, `tests/`.
- `local-llm/data/datasets/<task>/<dsdate>/mlx/`, `local-llm/data/models/<task>/<run>/` (git-ignored),
  `local-llm/data/eval/<date>-finetune-<role>/` (all creates); the tag `ospf-<role>:<date>`.
- Ledger (C12): append `### <date> — llm-finetune` to `local-llm/docs/build-status.md`
  (create it with the C12 table if missing). Record the configs run and not run with their
  projections, c0's three peak figures, the chosen config's dev and test against base,
  whether it was registered, every refusal or kill, and the local-only proof.
- Tell the user: the comparison, the memory climb, whether it was registered, the disk used,
  and the files ready to stage (C19). Next: `/llm-eval`.

## Guardrails

- Format and register only, never facts. Gold never trains: recheck before formatting,
  test once (C17, C18).
- Smallest configuration first, run to measure. 7–8B only with ≥ 14 GB available; nothing
  larger; no job or export step above 12 GB. A refusal or kill means reduce or report, never
  retry unchanged or run bare (C20). Ollama is unloaded before training; nothing is loaded
  at the end.
- Every flag, repository and export step comes from `trainer.json`, verified (C15). Ask
  before every install and download (C14). Never read `data/holdout/`,
  `data/processed-blinded-*/` or `UNBLINDING*` files (C17).
- Agents load nothing and start no server (C20.8). Skills do not commit (C19).

Use the text that follows this command as the scope of this run — the role (intake or synthesis), a dataset date, or a cap on configurations to try:
