# Agent build conventions for the `llm-*` skills

_Created 2026-12-02 · source: `docs/todos/todo-local-llm-skills.md`, Design §1_

Every `.claude/skills/llm-*/SKILL.md` tells its reader to read this file first. The rules
are numbered **C1–C20** so a skill can cite them ("owned files per C5") instead of
repeating them. If a skill and this file disagree, this file wins and the skill is the
thing to fix.

What the skills build is the four-tier local network in
`local-llm/local-ai-network-plan.md`: Tier 1 intake SLM → Tier 2 subgraph + GNN pruning →
Tier 3 classical ML → Tier 4 synthesis LLM. What they replace is the remote-LLM analysis in
the `disease-explorer` and `drug-discovery-pipeline` skills and their ~16 expert agents.

---

## C1. Principle: remote agents build, local models run

Subagents (remote Claude) write code, datasets, configs and reviews. What they produce must
then **run with no remote LLM call**. An agent must not *do* the analysis the local stack is
supposed to do and hand back the answer.

- Wrong: "Agent, rank these 40 compounds for oral mucositis and write the result to
  `ranking.json`." That is the remote pipeline again, with extra steps.
- Right: "Agent, write `local-llm/classical_ml/rank.py`, which ranks candidates from the
  feature table; run its unit tests."

Whenever an agent's own judgement becomes data — a gold label, a teacher output, a rubric
score, a paraphrase — that item carries `"provenance": "remote-authored"`. Anything computed
from project data (`data/processed/`, the graph export, a model run) carries
`"provenance": "data-derived"`. Prefer data-derived. A dataset card or gold card reports
the count of each.

## C2. Replacement ladder

For any task a remote LLM does today, pick the **lowest rung that does the job**:

| Rung | Mechanism | Example in this project |
|---|---|---|
| 1 | Deterministic code, lookup, Cypher | Lipinski violations from `ro5_violations` in `data/processed/chembl_approved_drugs.csv` |
| 2 | Classical ML (scikit-learn, RDKit) | Tanimoto similarity of a phytochemical to an approved drug |
| 3 | The GNN (`local-llm/gnn/`) | Predicted Compound → Gene edges (`local-llm/data/predictions/gnn_predicted_targets.csv`) |
| 4 | Small local LM (3–4B) | Question → `QueryPlan` JSON (Tier 1) |
| 5 | Local synthesis LLM (7–14B) | `AnalysisResult` → cited prose (Tier 4) |
| 6 | Keep remote | Last resort; the reason is written down in `local-llm/docs/offload-backlog.md` |

"LLMs do language, not arithmetic" (network plan §1). A score, a count, a filter or a
traversal is never rung 4 or above.

## C3. Three compute classes

Every unit of work in a skill is labelled with one class:

| Class | What | Concurrency |
|---|---|---|
| **A — agent-parallel** | Reading, writing code/docs/datasets, reviewing | Launch all agents of a wave in **one message** so they run concurrently. At most **6 per wave**. Agents cost little memory themselves; the commands they run are what count, and those fall under C or G. |
| **C — CPU-parallel** | scikit-learn training, feature builds, PPR, RDKit, anything that holds more than ~1 GB without loading a language model | Through the compute gate (C4) with `--class c --need-gb N`. At most 3 at once **and** only while their declared sizes fit the measured budget. Quick unit tests and scripts under ~1 GB may run bare. |
| **G — GPU-serial** | Anything that loads a model into unified memory: Ollama inference, MLX fine-tuning, GNN training, embedding encoding | Through the compute gate with `--class g --need-gb N`. **One at a time, machine-wide**, and only when measured free memory covers it. |

A wave is a set of agents launched together. Wave N+1 starts only when every agent of wave
N has returned (or been abandoned with the reason recorded).

## C4. The compute gate

Every C- and G-class command is run as:

```bash
python3 local-llm/tools/compute_lock.py run --name <job> --class <g|c> --need-gb <N> --timeout <s> [--on-exit "<cleanup>"] -- <command…>
# e.g.
python3 local-llm/tools/compute_lock.py run --name gnn-relevance-train --class g --need-gb 3 --timeout 3600 -- ./venv/bin/python local-llm/gnn/train_relevance.py --epochs 200
```

The gate (`local-llm/tools/compute_lock.py`, stdlib only, runs with the system `python3`)
does four things a plain lock does not:

1. **Admission** — it starts the job only when the class rule holds (no other `g` job for
   a `g` job; at most 3 `c` jobs), `--need-gb` ≤ 12 and the declared total of running
   jobs plus this one ≤ 16, *measured* available memory covers `--need-gb` + 2 GB headroom,
   and pressure is not critical. Otherwise it waits, re-checking every 10 s; after
   `--admit-timeout` (default 900 s) it **refuses** with exit **75** and never starts the
   command.
2. **Watchdog** — every 2 s it measures the job's process group (plus processes named by
   `--also-measure`, e.g. `ollama`, whose runner holds the model) and kills the group with
   exit **99** if the footprint passes `--max-gb` (default need × 1.25), pressure is
   critical on 3 polls, swap grows more than `--swap-growth-gb` (default 2), available
   memory stays under 1 GB, or `--timeout` passes.
3. **Cleanup** — it always runs `--on-exit` (e.g. `ollama stop <model>`), because an
   Ollama model's memory lives in the server, not in the client the gate launched.
4. **Measurement** — it appends each job's peak footprint, minimum available memory, swap
   delta and exit reason to `local-llm/data/runtime/memory_log.jsonl`, so the next
   `--need-gb` is a measurement, not a guess.

`python3 local-llm/tools/compute_lock.py probe` prints the memory state as JSON;
`… status` lists running gated jobs or prints `free`. Agents may *prepare* gated commands
and either run them through the gate or hand them back in `g_jobs_requested` (C9) for the
orchestrator. **Nothing C- or G-class is ever run bare**, including a "quick" one-prompt
`ollama run` smoke test, and there is no flag that skips admission.

## C5. One working tree, disjoint ownership

No worktrees (`CLAUDE.md` forbids them). Every agent prompt lists the **exact files that
agent may create or edit**; no two agents in a wave share a file.

Shared files are edited **only by the orchestrating session**, after the agents return:

- `requirements.txt`
- `local-llm/README.md`
- any `schemas.py` and any `__init__.py`
- `local-llm/config/models.json`
- `local-llm/docs/build-status.md`

An agent that needs a change in a shared file says so in `open_issues` (or proposes the
exact lines in its return JSON). Agents never run `git add`, `commit`, `stash`, `checkout`
or `reset`.

## C6. Contract first (Wave 0)

Before any fan-out the orchestrator fixes the interface the wave codes against — the
pydantic models, file formats, column names, CLI signatures — and **writes it to disk**.
Parallel agents then build against a frozen contract. A skill that skips Wave 0 gets agents
that each invent their own schema.

Example: before launching the router, linker and evaluator for Tier 1, the orchestrator
writes `local-llm/intake/schemas.py` with `QueryPlan`, `SeedEntity` and `Constraints`
exactly as in network plan §2. The agents import it; none of them edits it.

## C7. Workers do not delegate

Assume a spawned agent **cannot spawn agents**. The session that invoked the skill owns all
fan-out. A skill that needs another skill's work either tells the user to run it
(`/llm-readiness`, then `/llm-runtime-setup`), or — in `llm-build` only — flattens that
skill's agent plan into its own waves.

## C8. Agent prompt contents

Every spawn prompt contains, in this order:

1. **Role** — one line.
2. **Read first** — `CLAUDE.md`, this file, the relevant section of
   `local-llm/local-ai-network-plan.md`, plus task-specific files.
3. **Frozen contract** — the path of the Wave 0 artefact, or the schema inline.
4. **Task** — what to build, and what is already known or ruled out.
5. **Owned files** — the only paths the agent may create or edit.
6. **Forbidden paths** — at least the C17 list, plus any file another agent owns.
7. **Checks** — exact commands, each with its compute class.
8. **Return format** — the C9 JSON object.

Brief the agent like a peer. The prompt is the only context it has.

## C9. Agent return format

Every agent ends its reply with exactly one JSON object:

```json
{
  "agent": "<role>",
  "files_written": ["…"],
  "checks_run": [{"cmd": "…", "exit": 0, "summary": "…"}],
  "g_jobs_requested": [{"name": "…", "cmd": "…", "est_minutes": 0, "est_peak_gb": 0}],
  "assumptions": ["…"],
  "open_issues": ["…"]
}
```

Skills may add task-specific keys (e.g. `"findings": […]` for a read-only auditor) but
never drop these six. An empty list is `[]`, not omitted.

## C10. Independent review

Work that is judged rather than tested — gold labels, prompts, dataset quality, parity with
a remote agent — is reviewed by a **different agent** than the one that wrote it, and that
reviewer is given the artefact, not the author's conclusion. "Check that `intake/gold.jsonl`
is right" is a review; "the author says the gold set is fine, confirm" is not.

## C11. Directory layout

Created as needed; all paths are under `local-llm/`. Code is run by path from the repo root
(`local-llm` has a hyphen and is not an importable package).

| Path | Holds |
|---|---|
| `<slice>/` | Code, one vertical slice per tier: `gnn/` (exists), `runtime/`, `intake/`, `embeddings/`, `subgraph/`, `classical_ml/`, `synthesis/`, `pipeline/`, `experts/<name>/`, `bakeoff/`, `finetune/`, `distill/` |
| `tools/` | Support tools (`compute_lock.py`) |
| `config/models.json` | Model registry: role (`intake`, `synthesis`, `embedding`) → runtime, model tag, quantisation, context length, measured tokens/s and peak memory, date chosen, decision-record path |
| `eval/gold/<tier>/*.jsonl` + `gold_card.json`, `eval/gold/MANIFEST.json` | Gold sets (tracked in git); the manifest lists every gold item id so training data can exclude them |
| `docs/` | `agent-build-conventions.md`, `skills-index.md`, `build-status.md`, `offload-backlog.md`, `decisions/<date>-<topic>.md` |
| `data/datasets/<task>/<date>/` | `train.jsonl`, `valid.jsonl`, `test.jsonl`, `dataset_card.json` |
| `data/models/<task>/<run>/` | Weights/adapters + `model_card.json` (git-ignored, existing convention) |
| `data/eval/<date>-<label>/` | Evaluation runs and `summary.md` |
| `data/readiness/<date>.json` | Readiness snapshots |
| `data/sessions/<id>/` | Pipeline session artefacts |
| `data/runtime/` | `memory_log.jsonl` (one line per gated job, written by the gate), `calls.jsonl` (runtime client log) — git-ignored |
| `data/.locks/` | Compute gate ledger (git-ignored) |

Note: network plan §3–§7 still names `src/intake/`, `src/subgraph/` etc.; the 2026-09-14
decision in plan §11 moved them under `local-llm/`. Use the `local-llm/` paths. The one
exception is the PubChem descriptor fetcher, which is a scraper and lives in
`src/scrapers/pubchem/`.

## C12. Status ledger

`local-llm/docs/build-status.md` holds one table of roadmap phases A–J (plan §10) with
state, date, evidence path and exit-criterion result:

```markdown
| Phase | State | Date | Evidence | Exit criterion |
|---|---|---|---|---|
| A GNN foundation | done | 2026-09-14 | local-llm/README.md#phase-a-status-2026-09-14 | beats shortest-path (MRR 0.232 vs 0.030); ties degree |
| B Classical pruning | not started | | | |
```

State is one of these, in lower case: `not started`, `ready`, `blocked`, `in progress`,
`done`, `external`.

Below the table, an append-only log: every skill appends a dated entry when it finishes
(`### 2026-12-03 — llm-readiness` + 3–6 lines). `llm-readiness` and `llm-build` read it.
Only the orchestrating session edits it (C5).

## C13. Memory budget — measured, never assumed

The machine (measured 2026-12-02): Apple M5, 10 cores (4 performance), **24 GB unified
memory**, ~680 GB free disk. But the usable figure is whatever
`python3 local-llm/tools/compute_lock.py probe` reports **now**: on 2026-12-02, before any
model was loaded, pressure was already "warning", 9.2 GB of swap was in use and only about
9 GB was free. "24 GB minus a reserve" is not a budget.

- First `--need-gb` estimates, to be replaced by `memory_log.jsonl` measurements as soon
  as they exist: 4-bit 3–4B model 3 GB; 7–8B 6–7 GB; 12–14B 10–11 GB; sentence encoder
  1–2 GB; add 1–2 GB for a long context.
- Hard ceilings: **no single job above 12 GB; declared total of all running jobs never
  above 16 GB; one language model in memory at a time.**
- If the probe shows less available memory than a job needs, the answer is a smaller
  model, a smaller context, or closing other applications (ask the user) — never "try it
  and see".

## C14. Ask before changing the machine

Confirm with the user before `brew install`, creating a venv, `pip install`, or any
download over ~2 GB; **state the size**. Reading and measuring need no confirmation.
`requirements.txt` already pins `torch`, `torch-geometric`, `scikit-learn`, `rdkit`,
`networkx` and `neo4j`, but there is no `./venv` today, so none of them are importable
until the user agrees to create one.

## C15. Verify, do not recall

Model tags, sizes, licences and CLI flags are checked at run time — `ollama show <tag>`,
`<tool> --help`, official docs via web search — before being written into code or the
registry. The tags in network plan §3 and §6 (`qwen2.5:3b-instruct`, `llama3.1:8b`,
`qwen2.5:14b`, …) are starting points from 2026-09; they may be superseded.

## C16. Local-only proof

A slice is "local" only when all three hold:

1. A grep of the slice finds no remote LLM SDK import or host:
   ```bash
   grep -rnE 'anthropic|openai|generativelanguage|api\.(anthropic|openai|mistral|cohere)' local-llm/<slice>/
   ```
   Data-source hosts (`ebi.ac.uk`, `pubchem.ncbi.nlm.nih.gov`, …) are allowed.
2. Its smoke command passes with remote hosts unreachable:
   ```bash
   env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 \
       HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 <cmd>
   ```
3. The result is recorded in the status ledger (C12).

As of 2026-12-02 no code in `src/`, `scripts/`, `local-llm/` or `frontend-demo/src/`
imports a remote LLM SDK; the remote dependency lives entirely in the Claude skills.

## C17. Data rules

- **Never read** `data/holdout/`, `data/processed-blinded-*/`, or any file whose name
  contains `UNBLINDING`. Never copy their content into a dataset, gold set or skill. The
  diabetic-retinopathy run in `data/reports/disease-explorer/diabetic-retinopathy/` was a
  blinded benchmark; treat its `BENCHMARK-RESULT.md` as held-out scoring and do not mine it.
  `src/holdout/README.md` explains why: a leak description is itself a leak.
- `data/raw/` is read-only. Do not re-run Cypher import scripts
  (`scripts/cypher_scripts/*`) — they duplicate nodes.
- Training data never contains gold items (check against `eval/gold/MANIFEST.json`) and is
  split **by entity** (disease-held-out, scaffold-held-out), not by row.

## C18. Honest evaluation

Every model ships with a baseline it must beat (plan §9), a model card, and the
positive-label count that trained it. Do not say a tier works unless its roadmap exit
criterion passed. Select on MRR / Hits@K where global AUC is misleading — the Phase A
lesson: the GNN's Compound → Gene AUC was 0.716 against the degree heuristic's 0.838, yet
their MRR tied at 0.232, because most of the 921 compounds have no edges and random
negatives are trivially separable.

## C19. Commits

Skills do not commit. They end by listing the files ready to stage; the user commits with
`/commit`.

## C20. Memory safety — memory use must not snowball

macOS does not kill a process that over-allocates; it compresses and swaps until the
machine stops responding. The owner's requirement is explicit: memory use must not
snowball and consume the machine. Every skill follows these rules, and its Serial Compute
section shows how:

1. **Probe first.** Before the first gated job of a session run
   `python3 local-llm/tools/compute_lock.py probe`; record available GB, pressure level
   and swap used. If pressure is *critical*, or available memory is below the smallest
   job's need, stop and tell the user what is holding memory (the probe lists the largest
   processes).
2. **Every heavy job declares its size** with `--need-gb` and goes through the gate (C4).
   A refusal (exit 75) or kill (exit 99) is a result to act on, not an obstacle: reduce
   the model, quantisation, context length or batch size, or report. **Never loop
   retrying the same job, and never run it bare instead.**
3. **One model resident at a time.** The Ollama server is configured for a single loaded
   model and a single request at a time, with a short keep-alive (expected:
   `OLLAMA_MAX_LOADED_MODELS=1`, `OLLAMA_NUM_PARALLEL=1`, `OLLAMA_KEEP_ALIVE` of 30 s or
   less — confirm the names against current Ollama docs, C15). Between models in a batch,
   and at the end of every job, unload explicitly (`ollama stop <model>` as the gate's
   `--on-exit`) and confirm `ollama ps` is empty. The intake and synthesis models are not
   held together unless their measured peaks sum to under the measured budget.
4. **Cap the context.** Set `num_ctx` explicitly on every call (start: 4096 for intake,
   8192 for synthesis) and raise it only with a measured peak that fits.
5. **Climb, do not leap.** Bake-offs, encoders and fine-tunes run the smallest candidate
   or configuration first, read its measured peak from `memory_log.jsonl`, and move up
   only if the next size is projected to fit. Fine-tuning starts at batch size 1, a short
   maximum sequence length and few adapted layers; a 7–8B fine-tune is attempted only when
   the probe shows at least 14 GB available; nothing larger is fine-tuned.
6. **Streaming data discipline.** Read JSONL line by line; encode embeddings in fixed
   batches and write them out incrementally; score candidate pairs in batches and never
   build a dense all-pairs matrix; load CSVs with only the columns needed.
7. **Bound the workers.** A C-class job caps its own parallelism (`n_jobs` ≤ 2, BLAS/OMP
   threads ≤ 4): process-pool workers each copy the data. For PyTorch on MPS cap the
   allocator (expected: `PYTORCH_MPS_HIGH_WATERMARK_RATIO`; confirm, C15) or use the CPU —
   this graph is small enough.
8. **Agents do not start servers.** Only the orchestrating session starts or stops Ollama,
   Neo4j or a dev server. Neo4j's heap and page cache count against the budget; prefer the
   CSV mirror and NetworkX when a live database is not needed, and ask the user before
   stopping Neo4j to make room.
9. **Leave nothing behind.** A skill ends by showing `compute_lock.py status` prints
   `free`, `ollama ps` (if Ollama is installed) lists no model, and no stray trainer or
   encoder process remains (`pgrep -fl 'local-llm/'`). A killed or timed-out job is cleaned
   up by the gate's process-group kill and `--on-exit` hook; the skill verifies it.
10. **Every gated job has a timeout** (`--timeout`), so a hung job cannot hold memory
    indefinitely.
11. **Record what happened.** Each skill's status-ledger entry (C12) includes the peak
    memory of its largest job and any refusal or kill by the gate.

A skill with no heavy work says so in its Serial Compute section ("None — this skill runs
no gated jobs") and still cites C20, because the rules also govern what its agents may run.

---

## Quick reference for skill authors

- Skill contract (frontmatter, the nine `##` headings, closing line):
  `docs/todos/todo-local-llm-skills.md`, Design §2. Lint with
  `python3 scripts/check_llm_skills.py --only llm-<name>` (or `./ospf check_llm_skills`).
- The sixteen skills: `llm-offload-audit`, `llm-readiness`, `llm-runtime-setup`,
  `llm-gold-sets`, `llm-distill-dataset`, `llm-embedding-index`, `llm-model-bakeoff`,
  `llm-finetune`, `llm-eval`, `llm-intake-builder`, `llm-subgraph-builder`,
  `llm-analysis-builder`, `llm-synthesis-builder`, `llm-pipeline-builder`,
  `llm-expert-port`, `llm-build`.
- Gate command, one line, every C/G job:
  `python3 local-llm/tools/compute_lock.py run --name <job> --class <g|c> --need-gb <N> --timeout <s> [--on-exit "ollama stop <model>"] -- <command…>`
- A wave plan row: `| 1 | linker | write linker.py | local-llm/intake/linker.py | A | Wave 0 |`.
