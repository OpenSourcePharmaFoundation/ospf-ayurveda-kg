# Claude Code skills for building the local LLM stack

**Created** 2026-12-02
**Branch** `local-llm-subproject` (work directly on it; **no worktrees** — `CLAUDE.md` forbids them)
**Chain file** `docs/prompts/local-llm-skills-2026-12-02-prompt.md`
**Revised** 2026-12-02 (same day, after step 1 had started): memory safety added —
convention C20, a memory-aware compute gate in place of a plain lock, and a `--need-gb`
budget on every job. Files left by the first attempt at step 1 predate this revision and
must be brought up to it.

---

## Goal

Give this project a set of Claude Code skills (`.claude/skills/llm-*/SKILL.md`) that build,
train, evaluate and wire up the **local AI network** described in
`local-llm/local-ai-network-plan.md`, so that work the project currently buys from remote
LLMs (the `disease-explorer` and `drug-discovery-pipeline` skills and their ~16 expert
agents) is progressively replaced by local analysis: deterministic code, classical ML, the
GNN, a small local language model, and a local synthesis LLM.

Every skill is an **orchestrator**: it launches as many subagents in parallel as the task
allows to do the building work, while keeping the one thing that cannot be parallelised on
a laptop (loading and running local models) strictly serial.

The reader of these skills is a future Claude Code session invoked by the project owner
with `/llm-<name>`. The chain that carries out this plan **writes the skills**; it does not
run them.

---

## Scope

**In scope**
- Sixteen skills under `.claude/skills/llm-*/SKILL.md` (listed under "The skills").
- One shared conventions doc all sixteen read: `local-llm/docs/agent-build-conventions.md`.
- Two small stdlib-only support tools the skills depend on:
  `local-llm/tools/compute_lock.py` (the memory-aware compute gate: admits, serialises,
  watches and cleans up every memory-heavy job) and
  `scripts/check_llm_skills.py` (lints the skills; runnable as `./ospf check_llm_skills`).
- A skills index: `local-llm/docs/skills-index.md`, and a short "Skills" section added to
  `local-llm/README.md`.

**Out of scope — do not do any of this in the chain**
- Installing anything (`brew install`, `pip install`, creating a venv), pulling or
  downloading any model, starting Ollama or Neo4j, training or running any model.
- Writing the tier code itself (`local-llm/intake/`, `subgraph/`, `classical_ml/`,
  `synthesis/`, `pipeline/`, …). The skills, when later invoked, build that.
- Editing any existing skill (`disease-explorer`, `drug-discovery-pipeline`, the expert
  skills, …), `CLAUDE.md`, the repo-root `README.md`, `requirements.txt`, anything under
  `data/` or `src/`.
- Pushing, opening a PR.

---

## Assumptions

1. **Skill names use the prefix `llm-`** (not `local-llm-`): shorter to type, and they
   sort together in the skill list. Every one of them is about the *local* stack.
2. **"Building local LLMs" means the whole local network in `local-ai-network-plan.md`**,
   not only language models: runtime, model selection, fine-tuning, the four tiers, the
   GNN relevance head, evaluation, and porting existing Claude expert skills to local
   code. Training a language model from scratch is not meant; adapting open models is.
3. **Skills follow the project's existing skill format** (see
   `.claude/skills/new-claude-command/SKILL.md` and
   `.claude/skills/drug-discovery-pipeline/SKILL.md`): a directory with a `SKILL.md`,
   YAML frontmatter `name`, `description`, `when_to_use`, `allowed-tools`, an opening
   "reread these files" block, and a closing "Use the text that follows this command
   as …" line.
4. **Chain steps commit their own work with explicit paths**, as the previous chain in this
   repo did (`docs/prompts/retinopathy-paper-fixes-2026-11-29-prompt.md`). The
   `CLAUDE.md` rule "never run `git add` during commit operations" is read as governing
   the interactive `/commit` command. Steps stage and commit **only the files they
   created**, by name.
5. **The repo-root `README.md` has uncommitted changes that belong to the user.** No step
   touches, stages or commits it.
6. **Hardware is taken as measured on 2026-12-02**: Apple M5, 10 cores (4 performance),
   24 GB unified memory, ~680 GB free disk, Homebrew present. Skills must re-measure at
   run time rather than trust these numbers.
6a. **The machine is already short of memory before any model is loaded.** Measured on
   2026-12-02 with only the browser, a VM and several Claude sessions running:
   `sysctl kern.memorystatus_vm_pressure_level` = 2 (warning), `sysctl vm.swapusage` =
   9.2 GB used of 10.2 GB, `memory_pressure` = 39 % free (about 9 GB). So "24 GB minus a
   reserve" is not a usable budget. **Every admission decision is made from memory
   measured at that moment**, and the owner's requirement is explicit: memory use must
   not snowball and consume the machine.
7. **Environment as found on 2026-12-02**: no `./venv`, system `python3` is 3.15 with none
   of torch / torch-geometric / scikit-learn / rdkit / pydantic / rapidfuzz / mlx /
   sentence-transformers importable; Ollama, llama.cpp and MLX-LM are not installed.
   Skills must therefore *check and then ask* before installing, never assume.
8. **Subagents cannot be assumed able to spawn subagents.** All fan-out is owned by the
   session that invoked the skill.
9. **Model names and CLI flags in the skills are starting points, not facts.** The model
   landscape moves quickly; each skill tells its reader to verify current model tags and
   tool flags (`ollama show`, `mlx_lm.lora --help`, vendor docs) before use.

---

## Repos and branches

One repo: this one. Base branch `main`; all work is committed directly on the existing
branch **`local-llm-subproject`**. Do not create a branch. Do not use a worktree. Do not
push.

## Commit format

Conventional, lower-case, as in `git log`: `feat: …`, `docs: …`, `fix: …`. One line under
100 characters, optional body. **No AI attribution of any kind** (no `Co-Authored-By`, no
"generated by" text) — `CLAUDE.md` forbids it.

Stage and commit by explicit path only:

```bash
git add -- <path> [<path> …]
git commit -m "feat: <what>" -- <path> [<path> …]
```

Never `git add -A`, never a bare `git commit`, never `--no-verify`. Never commit
`README.md` at the repo root, the chain file, or anything under `tmp/`.

---

## Background a step needs

Read these before writing any skill (all exist today):

| File | Why |
|---|---|
| `local-llm/local-ai-network-plan.md` | The four-tier design, data contracts (§2), per-tier evaluation (§9), roadmap phases A–J (§10), module layout (§11). The skills build *this*. |
| `local-llm/README.md` | What exists: `local-llm/gnn/` (Phase A done 2026-09-14), results, lessons (model selection on MRR not AUC; GNN only ties the degree heuristic). |
| `docs/notes/local-llm-implementation-plan.md` | Earlier single-LLM GraphRAG design: Cypher templates, prompts, `QUERY_PATTERNS` keyword rules (the Tier 1 baseline). |
| `docs/todos/2026-07-27-local-llm-todo.md` | Original GNN + local LLM plan; the "RAG, not fine-tuning" decision. |
| `.claude/skills/drug-discovery-pipeline/SKILL.md`, `.claude/skills/disease-explorer/SKILL.md` | The remote-LLM pipelines to be replaced, and the house style for an orchestrator skill ("skills as brains, agents as workers", agent spawn templates, JSON return schema). |
| `src/holdout/README.md` | Blinding rules. |
| `CLAUDE.md` | Project rules. |

Facts worth knowing up front:

- Subproject code lives under `local-llm/<slice>/` and writes outputs under
  `local-llm/data/` (decision of 2026-09-14, plan §11). Scrapers stay in `src/scrapers/`.
- `local-llm` has a hyphen, so it is **not an importable package name**; scripts are run by
  path from the repo root (`python local-llm/gnn/predict.py`), as the README shows.
- Past remote-LLM runs are archived under `data/reports/disease-explorer/<disease>/<date>/`
  (with `agents/`, `scoring/`, `consensus-report.md`, …) and
  `data/reports/drug-discovery-pipeline/2026-06-15/`. These are the teacher outputs and the
  end-to-end comparison baseline.
- **Never read** `data/holdout/`, `data/processed-blinded-*/`, or any file whose name
  contains `UNBLINDING`. Never copy their content into a dataset, gold set or skill.
- `data/raw/` is read-only. Do not re-run Cypher import scripts.

---

## Design

### 1. Shared conventions doc — `local-llm/docs/agent-build-conventions.md`

Every `llm-*` skill opens by telling its reader to read this file. It is the single place
the rules below live, so the skills can stay short and cannot drift apart. Step 1 writes it
from this section; it may expand the wording and add examples but must not change the
substance. Target 200–350 lines.

**C1. Principle: remote agents build, local models run.** Subagents (remote Claude) write
code, datasets, configs and reviews. What they produce must then run with no remote LLM
call. An agent must not *do* the analysis the local stack is supposed to do and hand back
the answer. Whenever an agent's own judgement becomes data (a gold label, a teacher
output, a rubric score), that item is tagged `"provenance": "remote-authored"`; anything
computed from project data is tagged `"provenance": "data-derived"`. Prefer data-derived.

**C2. Replacement ladder.** For any task currently done by a remote LLM, pick the lowest
rung that does the job: (1) deterministic code / lookup / Cypher, (2) classical ML
(scikit-learn, RDKit), (3) the GNN, (4) small local LM (3–4B), (5) local synthesis LLM
(7–14B), (6) keep remote — last resort, with the reason recorded. "LLMs do language, not
arithmetic" (network plan §1).

**C3. Three compute classes.** Every unit of work in a skill is labelled:

| Class | What | Concurrency |
|---|---|---|
| **A — agent-parallel** | Reading, writing code/docs/datasets, reviewing | Launch all agents of a wave in **one message** so they run concurrently. At most **6 per wave**. Agents cost little memory themselves; the commands they run are what count, and those fall under C or G. |
| **C — CPU-parallel** | scikit-learn training, feature builds, PPR, RDKit, anything that holds more than ~1 GB without loading a language model | Through the compute gate with `--class c --need-gb N`. At most 3 at once **and** only while their declared sizes fit the measured budget. Quick unit tests and scripts under ~1 GB may run bare. |
| **G — GPU-serial** | Anything that loads a model into unified memory: Ollama inference, MLX fine-tuning, GNN training, embedding encoding | Through the compute gate with `--class g --need-gb N`. **One at a time, machine-wide**, and only when measured free memory covers it. |

**C4. The compute gate.** Every C- and G-class command is run as
`python3 local-llm/tools/compute_lock.py run --name <job> --class <g|c> --need-gb <N> [--on-exit "<cleanup>"] -- <command…>`.
The gate does four things a plain lock does not (full behaviour in Design §4):
(1) **admission** — it starts the job only when the class rule holds, the declared sizes
of all running jobs fit the budget, and *measured* available memory covers `--need-gb`
plus headroom; otherwise it waits, and after a bounded wait it **refuses** rather than
starting anyway; (2) **watchdog** — while the job runs it watches the job's memory, system
memory pressure and swap growth, and kills the job's whole process group if a limit is
crossed; (3) **cleanup** — it always runs the `--on-exit` command (for example
`ollama stop <model>`), because an Ollama model's memory lives in the server, not in the
client the gate launched; (4) **measurement** — it appends each job's peak memory to
`local-llm/data/runtime/memory_log.jsonl`, so the next `--need-gb` is a measurement, not a
guess. Agents may *prepare* gated commands and either run them through the gate or hand
them back in `g_jobs_requested` for the orchestrator. Nothing C- or G-class is ever run
bare, and nobody passes a flag to skip admission — there is none.

**C5. One working tree, disjoint ownership.** No worktrees. Every agent prompt lists the
exact files that agent may create or edit; no two agents in a wave share a file. Shared
files (`requirements.txt`, `local-llm/README.md`, any `schemas.py`, `__init__.py`,
`local-llm/config/models.json`, `local-llm/docs/build-status.md`) are edited **only by the
orchestrating session**, after the agents return. Agents never run `git add`, `commit`,
`stash`, `checkout` or `reset`.

**C6. Contract first (Wave 0).** Before any fan-out the orchestrator fixes the interface
the wave codes against — the pydantic models, file formats, column names, CLI signatures —
and writes it to disk. Parallel agents then build against a frozen contract. A skill that
skips Wave 0 gets agents that each invent their own schema.

**C7. Workers do not delegate.** Assume a spawned agent cannot spawn agents. The session
that invoked the skill owns all fan-out. A skill that needs another skill's work either
tells the user to run it, or (in `llm-build`) flattens that skill's agent plan into its
own waves.

**C8. Agent prompt contents.** Every spawn prompt contains: role; the files to read first
(`CLAUDE.md`, the conventions doc, the relevant plan section); the frozen contract; the
task; **owned files**; forbidden paths; checks to run with exact commands; compute class of
each command; and the return format. Brief the agent like a peer: say what is already
known and ruled out.

**C9. Agent return format.** Every agent ends with one JSON object:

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

**C10. Independent review.** Work that is judged rather than tested (gold labels, prompts,
dataset quality, parity with a remote agent) is reviewed by a *different* agent than the
one that wrote it, and that reviewer is given the artefact, not the author's conclusion.

**C11. Directory layout** (creates as needed; all under `local-llm/`):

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
| `data/.locks/` | Compute lock (git-ignored) |

**C12. Status ledger.** `local-llm/docs/build-status.md` holds one table of roadmap phases
A–J (plan §10) with state, date, evidence path and exit-criterion result. Every skill
appends a dated entry when it finishes. `llm-readiness` and `llm-build` read it.

**C13. Memory budget — measured, never assumed.** The machine has 24 GB, but the usable
figure is whatever `python3 local-llm/tools/compute_lock.py probe` reports *now*
(assumption 6a: about 9 GB was free on the day this was written). Rules of thumb for a
first `--need-gb`, to be replaced by `memory_log.jsonl` measurements as soon as they
exist: 4-bit 3–4B model 3 GB; 7–8B 6–7 GB; 12–14B 10–11 GB; sentence encoder 1–2 GB; add
1–2 GB for a long context. Hard ceilings: **no single job above 12 GB; declared total of
all running jobs never above 16 GB; one language model in memory at a time.** If the
probe shows less free memory than a job needs, the answer is a smaller model, a smaller
context or closing other applications (ask the user) — never "try it and see".

**C14. Ask before changing the machine.** Confirm with the user before `brew install`,
creating a venv, `pip install`, or any download over ~2 GB; state the size. Reading and
measuring need no confirmation.

**C15. Verify, do not recall.** Model tags, sizes, licences and CLI flags are checked at
run time (`ollama show`, `--help`, official docs via web search) before being written into
code or the registry.

**C16. Local-only proof.** A slice is "local" only when (1) a grep of the slice finds no
remote LLM SDK import or host (`anthropic`, `openai`, `generativelanguage`, `api.` hosts
other than data sources); and (2) its smoke command passes with remote hosts unreachable,
e.g. `env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 <cmd>`;
and (3) the result is recorded in the status ledger.

**C17. Data rules.** Never read `data/holdout/`, `data/processed-blinded-*/` or any
`UNBLINDING*` file. `data/raw/` is read-only. Do not re-run Cypher imports. Training data
never contains gold items (check against `eval/gold/MANIFEST.json`) and is split by entity
(disease-held-out, scaffold-held-out) rather than by row.

**C18. Honest evaluation.** Every model ships with a baseline it must beat (plan §9), a
model card, and the positive-label count that trained it. Do not say a tier works unless
its roadmap exit criterion passed. Select on MRR / Hits@K where global AUC is misleading
(the Phase A lesson).

**C19. Commits.** Skills do not commit. They end by listing the files ready to stage; the
user commits with `/commit`.

**C20. Memory safety — memory use must not snowball.** macOS does not kill a process that
over-allocates; it compresses and swaps until the machine stops responding. Every skill
therefore follows these rules, and its Serial Compute section shows how:

1. **Probe first.** Before the first gated job of a session run
   `compute_lock.py probe`; record available GB, pressure level and swap used. If pressure
   is *critical*, or available memory is below the smallest job's need, stop and tell the
   user what is holding memory (the probe lists the largest processes).
2. **Every heavy job declares its size** with `--need-gb` and goes through the gate (C4).
   The gate refusing a job is a result to act on, not an obstacle: reduce the model,
   quantisation, context length or batch size, or report. Never loop retrying the same
   job, and never run it bare instead.
3. **One model resident at a time.** The Ollama server is configured for a single loaded
   model and a single request at a time, with a short keep-alive (expected settings:
   `OLLAMA_MAX_LOADED_MODELS=1`, `OLLAMA_NUM_PARALLEL=1`, `OLLAMA_KEEP_ALIVE` of 30 s or
   less — confirm the names against current Ollama docs, C15). Between models in a batch,
   and at the end of every job, unload explicitly (`ollama stop <model>` as the gate's
   `--on-exit`) and confirm `ollama ps` is empty. The intake and synthesis models are not
   held in memory together unless their measured peaks sum to under the measured budget.
4. **Cap the context.** Memory grows with context length. Set `num_ctx` explicitly on
   every call (start: 4096 for intake, 8192 for synthesis) and raise it only with a
   measured peak that fits.
5. **Climb, do not leap.** Bake-offs and fine-tunes run the smallest candidate or
   configuration first, read its measured peak from `memory_log.jsonl`, and move up only
   if the next size is projected to fit. Fine-tuning starts at batch size 1, a short
   maximum sequence length and few adapted layers; a 7–8B fine-tune is attempted only
   when the probe shows at least 14 GB available; nothing larger is fine-tuned.
6. **Streaming data discipline.** Read JSONL line by line; encode embeddings in fixed
   batches and write them out incrementally; score candidate pairs in batches and never
   build a dense all-pairs matrix; load CSVs with only the columns needed.
7. **Bound the workers.** A C-class job caps its own parallelism (`n_jobs` ≤ 2, BLAS/OMP
   threads ≤ 4): process-pool workers each copy the data. For PyTorch on MPS cap the
   allocator (expected: `PYTORCH_MPS_HIGH_WATERMARK_RATIO`; confirm, C15) or use the CPU —
   this graph is small enough.
8. **Agents do not start servers.** Only the orchestrating session starts or stops
   Ollama, Neo4j or a dev server. Neo4j's heap and page cache count against the budget;
   prefer the CSV mirror and NetworkX when a live database is not needed, and ask the
   user before stopping Neo4j to make room.
9. **Leave nothing behind.** A skill ends by showing `compute_lock.py status` has no
   running jobs, `ollama ps` (if Ollama is installed) has no loaded model, and no stray
   trainer process remains. A killed or timed-out job is cleaned up by the gate's
   process-group kill and `--on-exit` hook; the skill verifies it.
10. **Every gated job has a timeout**, so a hung job cannot hold memory indefinitely.
11. **Record what happened.** Each skill's status-ledger entry includes the peak memory of
    its largest job and any refusal or kill by the gate.

### 2. Skill contract (every `llm-*` skill)

Frontmatter:

```yaml
---
name: llm-<name>            # equals the directory name
description: <one line, what it does>
when_to_use: <one line, when to reach for it>
allowed-tools: Bash Read Edit Write Agent SendMessage    # add WebSearch WebFetch where listed below
---
```

Body, in this order, with **exactly these `##` headings** (the linter checks them):

1. Opening block (no heading): "First, reread …" — `CLAUDE.md`, this skill file,
   `local-llm/docs/agent-build-conventions.md`, and the plan sections it implements.
2. `## Role` — what this orchestrator does and does not do itself.
3. `## Preconditions` — what must already exist, the exact commands that check it, and
   which other `llm-*` skill to run if it does not.
4. `## Parallel Agent Plan` — a table of waves: wave, agent, task, **owned files**,
   compute class (A/C/G), depends on. Wave 0 is the contract. At least three agents run
   in parallel in some wave.
5. `## Agent Prompt Templates` — the spawn prompt(s), written out, with placeholders in
   `[BRACKETS]`, ending in the C9 return format.
6. `## Serial Compute` — a table of every C- and G-class job: name, class, the full gate
   command including `--need-gb`, `--timeout` and (for Ollama jobs) `--on-exit`, expected
   duration, and what to do if the gate refuses or kills it (C20.2); followed by the
   probe-first and leave-nothing-behind steps (C20.1, C20.9). Or "None — this skill runs
   no gated jobs."
7. `## Integration and Verification` — what the orchestrator does after agents return:
   merge shared files, run checks (exact commands), the exit criterion, what to do when
   it fails.
8. `## Local-Only Proof` — how C16 is shown for this skill's output; or why it does not
   apply (for skills whose output is a document).
9. `## Outputs` — files produced, the status-ledger entry, what to tell the user.
10. `## Guardrails`.
11. Closing line: `Use the text that follows this command as …`.

Quality bar: 160–380 lines each; specific to this project (real paths, real file names,
real numbers); every path a skill claims **exists today** has been checked with `ls`, and
paths it will create are marked "(creates)". No generic LLM advice that would be true of
any project.

### 3. The skills

`+web` means `allowed-tools` also lists `WebSearch WebFetch`.

#### Planning and environment

**`llm-offload-audit`** — *Find every place the project depends on a remote LLM and decide
what replaces it.*
Agents (wave 1, class A, read-only): four **expert-skill auditors**, each given a quarter
of the sixteen domain skills (admet-predictor, chemist, sar-analyst, target-profiler,
pathway-analyst, disease-modeler, safety-pharmacologist, drug-repurposing-strategist,
natural-product-scout, candidate-ranker, combination-designer,
clinical-feasibility-assessor, clinical-landscape, literature-reviewer,
ethnobotany-expert, cancer-researcher), to break each into atomic tasks (lookup, filter,
calculation, rubric score, ranking, literature retrieval, free-text judgement, prose) and
place each on the C2 ladder with the data file/column that makes it computable; an
**orchestrator auditor** for `disease-explorer` and `drug-discovery-pipeline` (which
phases are plumbing vs reasoning); a **code auditor** (grep `src/`, `scripts/`,
`local-llm/`, `frontend-demo/` for remote API use); a **report auditor** sampling
`data/reports/` to find which report sections are derivable from data.
Wave 2: orchestrator merges into `local-llm/docs/offload-backlog.md` — one row per task:
current remote owner, replacement rung, target local module, data prerequisite, effort
S/M/L, expected saving, risk — ranked, plus an explicit "keep remote, because" list.
No G jobs. Output is a document.

**`llm-readiness`** — *Read-only go/no-go for every roadmap phase.*
Agents (wave 1, class A/C, read-only, five in parallel): **hardware + runtime probe**
(cores, disk, Ollama / MLX-LM / llama.cpp presence and versions, models already pulled);
**memory probe** (`compute_lock.py probe`: available GB, pressure level, swap used,
largest processes, any model still loaded in `ollama ps`, stray trainer processes, any
gated job left in the ledger, Neo4j heap and page-cache settings — and from that, the
largest model size that can be admitted *right now*); **Python env probe** (venv, importability of torch, torch_geometric, sklearn,
rdkit, pydantic, rapidfuzz, mlx_lm, sentence_transformers, MPS availability); **data
probe** (the plan §8 table re-measured: row counts of ChEMBL mechanisms / targets /
indications, PubChem descriptor coverage, `SAME_AS` coverage, name index); **graph probe**
(Neo4j reachable? GDS? else the CSV mirror and `local-llm/data/graph/`); **phase probe**
(which deliverables of phases A–J exist, with model cards, gold sets, registry).
That is six probes in one wave. Output: `local-llm/data/readiness/<date>.json`, a READY / BLOCKED-by table per phase with
the skill to run next, a **memory verdict** (the biggest job the gate would admit, and
what to close to raise it), and a refreshed `build-status.md`. Installs nothing and runs
no gated job.

**`llm-runtime-setup`** (+web) — *Install and prove a local model runtime sized to this
machine.*
Wave 0: read the readiness snapshot; show the user what will be installed and each
download size; get a yes (C14).
Wave 1 (class A, parallel): **runtime researcher** (current Ollama and MLX-LM install
steps, current model tags per role, sizes, licences → shortlist that fits C13);
**client author** → `local-llm/runtime/client.py` (one `generate(role, prompt,
schema=None)` entry point reading `config/models.json`, JSON-schema-constrained output,
retry-with-repair, per-call latency/token log to `local-llm/data/runtime/calls.jsonl`);
**smoke author** → `local-llm/runtime/smoke.py`; **dependency planner** (proposes
`requirements.txt` additions; the orchestrator applies them).
The client sets `num_ctx` explicitly on every call and exposes it per role (C20.4).
Serial (G, orchestrator, every model-loading command through the gate): install;
configure the Ollama server for one loaded model, one parallel request and a short
keep-alive (C20.3), and record how that was done so it survives a restart; pull models
one at a time, **smallest first**; smoke each with `--on-exit "ollama stop <model>"`;
read tokens/s and peak memory from `memory_log.jsonl`; do not pull the next size up
unless the measured peak says it will fit (C20.5); offline check (C16); write
`config/models.json` with the **measured** peak and the `num_ctx` it was measured at.
Ends with `ollama ps` empty.

#### Data and evaluation assets

**`llm-gold-sets`** — *Build the per-tier gold sets every other skill is scored on.*
Wave 0: freeze each gold file's JSONL schema from plan §2 and §9.
Wave 1 (class A, one agent per set, parallel): **intake** (60–100 questions → expected
`QueryPlan`, split over 2–3 agents by intent for variety); **pruning** (evidence paths of
known disease drugs, computed from DrugBank / TTD / ChEMBL indication files, not
invented); **ranking** (disease-held-out known positives); **synthesis** (20
`AnalysisResult` fixtures with allowed-entity lists and a rubric); **end-to-end** (top-10
consensus candidates extracted from archived `disease-explorer` reports); **baseline**
(the `QUERY_PATTERNS` keyword router as a runnable baseline).
Wave 2 (class A): **cross-reviewers** — each reviews a set it did not write (C10); a
validator script confirms every entity named exists in project data.
Output: `local-llm/eval/gold/<tier>/*.jsonl`, `gold_card.json` per set (counts,
provenance, reviewer), `MANIFEST.json`. No G jobs.

**`llm-distill-dataset`** — *Turn the knowledge graph and archived remote-LLM output into
training data for local models (teacher → student).*
Wave 1 (class A/C, one agent per source, parallel): **graph-templated** pairs (questions
generated from graph facts → `QueryPlan`; fully data-derived); **archived-report** pairs
(evidence → prose, from `data/reports/**` agent files, for synthesis style);
**rubric** examples (expert skill scoring rubrics → worked instruction examples);
**paraphrase teacher** (a budgeted batch of remote-authored paraphrases and hard
negatives); **clarification** examples (unlinkable or ambiguous entities → a clarifying
reply).
Wave 2 (class A/C, parallel): **validators** — schema check, dedupe, leakage check against
`eval/gold/MANIFEST.json` and the holdout rule, closed-world check on synthesis targets;
entity-held-out split.
Output: `local-llm/data/datasets/<task>/<date>/` with `dataset_card.json` (sources,
counts, provenance mix, split rule). No G jobs.

**`llm-embedding-index`** (+web) — *Build a local embedding model and name index so entity
linking and retrieval need no remote embedding API.*
Wave 1 (class A, parallel): **name-index builder** → `local-llm/embeddings/build_name_index.py`
(name, synonyms, label, key for every node, from `data/processed/` or Neo4j);
**encoder researcher** (verify candidate encoders — general and biomedical — and their
sizes); **retrieval gold author** (paraphrase → node pairs such as "mouth sores from
chemo" → Oral mucositis, reusing intake gold entities); **index author** →
`encode.py`, `search.py` (plain cosine is enough at ~25K nodes; optional Neo4j vector
index).
Serial (G, gated): encode with each candidate, one at a time, in fixed batches written
out incrementally (C20.6); recall@1/@5 and latency.
Exit: beats a rapidfuzz-only baseline on the paraphrase set. Records the `embedding` role
in `config/models.json`.

#### Model building

**`llm-model-bakeoff`** (+web) — *Choose the model, prompt and decoding settings for a role
by measurement, not reputation.*
Wave 1 (class A, parallel): **harness author** → `local-llm/bakeoff/run.py` (iterates a
model × prompt × settings grid through the runtime client, stores raw outputs);
**scorer authors**, one per role (intake: intent accuracy, entity precision/recall, JSON
validity, latency; synthesis: closed-world violation rate, section completeness,
tokens/s); **prompt authors** ×2–3, each writing a distinct strategy (schema-only,
few-shot, decomposed); **candidate verifier** (tags exist, fit C13).
Serial (G, gated): the grid, one model at a time, smallest first (pull → run with
`--on-exit "ollama stop <model>"` → confirm `ollama ps` empty → next). A candidate the
gate refuses is recorded as "does not fit this machine" — a valid bake-off result — and
the grid moves on (C20.2, C20.5). Peak memory is a scored column alongside accuracy.
Wave 3 (class A, parallel): **analysts** per role build an error taxonomy from sampled
failures and recommend; orchestrator writes
`local-llm/docs/decisions/<date>-model-selection-<role>.md` and updates the registry.
Remote agents may *judge* synthesis quality against a fixed rubric, tagged
remote-judged; that never replaces the expert review in plan §9.

**`llm-finetune`** (+web) — *LoRA-adapt a small local model when prompting alone misses the
exit criterion.*
Precondition: a bake-off result showing the gap, and a dataset from `llm-distill-dataset`.
Fine-tuning is for narrow format/style tasks (intake JSON, synthesis register), **never
for injecting facts** — facts come from the graph (the July "RAG, not fine-tuning"
decision).
Wave 1 (class A, parallel): **trainer researcher** (pin the current MLX-LM LoRA command
and flags from `--help`/docs; C15); **data formatter** (dataset → trainer format,
token-length stats, truncation policy); **config authors** (2–4 hyperparameter configs as
files); **eval hook author** (score an adapter with the bake-off scorers);
**export author** (fuse, convert, write an Ollama Modelfile, register `ospf-<role>:<date>`).
Serial (G, gated): training runs queued one at a time. The first run is always the
smallest configuration (batch 1, short maximum sequence length, few adapted layers) to
measure peak memory; later configurations are admitted only if projected to fit (C20.5).
Ollama is unloaded before training starts. Loss curve and peak memory logged per run.
Wave 3 (class A): **analysts** compare against base model + best prompt on the *test* gold
(never trained on), check overfitting, write the model card. Register only if it wins.

**`llm-eval`** — *Run every tier's evaluation and the end-to-end comparison against the
remote pipeline; track regressions.*
Wave 1 (parallel): one **tier runner** per tier — Tier 2 pruning recall, Tier 3 ranking
and linker evals run concurrently (class C); Tier 1 and Tier 4 runners prepare G jobs; an
**end-to-end runner** prepares the comparison against archived `disease-explorer` reports;
a **cost accountant** computes local wall-clock per tier against the remote run's cost.
Serial (gated): the class C tier runs with `--need-gb` each; then Tier 1, Tier 4 and
end-to-end as G jobs, unloading the intake model before the synthesis model loads
(C20.3). Peak memory per tier goes in the summary.
Wave 3 (class A, parallel): **regression analyst** (diff against the previous run in
`local-llm/data/eval/`); **failure triagers** per failing tier (bad linking / bad subgraph
/ bad score / bad prose → which builder skill to rerun).
Output: `local-llm/data/eval/<date>-<label>/` with `summary.md`, exit-criterion pass/fail
per phase in the ledger, and a "share of the remote pipeline now local" scorecard.

#### Tier builders

**`llm-intake-builder`** — *Tier 1 (plan §3, Phase C): question → `QueryPlan`.*
Wave 0: `local-llm/intake/schemas.py` (`QueryPlan`, `SeedEntity`, `Constraints`).
Wave 1 (class A, parallel): **router** → `router.py` (SLM call with JSON schema, retry
with repair; extracts surface strings only); **linker** → `linker.py` (exact/normalised →
rapidfuzz → embedding nearest-neighbour; multi-label seeds kept; unlinked → clarification);
**baseline** → `baseline_rules.py`; **evaluator** → `evaluate.py`; **tests** →
`tests/` (stdlib `unittest`).
Serial (G): gold-set evaluation with the SLM.
Exit: ≥ 90 % intent accuracy on the gold set and better than the keyword baseline; linker
precision/recall reported.

**`llm-subgraph-builder`** — *Tier 2 (plan §4, Phases B and G): seed expansion, budgeted
pruning, GNN relevance.*
Wave 0: `local-llm/subgraph/schemas.py` (`ScoredSubgraph`, `PruningTrace`).
Wave 1 (class A, parallel): **expander** → `expand.py` (k-hop with per-intent
relationship whitelist + Personalized PageRank, NetworkX on the export or GDS if
present); **pruner** → `prune.py` (plan §4c rules 1–5, every drop recorded);
**path-recall evaluator**; **relevance labeller** (labels from validated treatment
paths); **relevance trainer** → `local-llm/gnn/train_relevance.py` reusing
`local-llm/gnn/model.py`; **explainer** → `local-llm/gnn/explain.py`.
Serial (G, gated): GNN training, on CPU unless MPS is shown to fit with its allocator
capped (C20.7); PPR over the full graph is a class C job.
Exit: Phase B — known disease-drug paths survive at budget 500; Phase G — beats PPR-only
at equal budget. The classical stage ships first and stays as the fallback.

**`llm-analysis-builder`** — *Tier 3 (plan §5, Phases D and H): classical ML over the
pruned subgraph.* The most parallel builder: one agent per model.
Wave 0: `local-llm/classical_ml/schemas.py` (`AnalysisResult`, `Candidate`, `ModelCard`,
`EvidencePath`) and the feature-table column contract.
Wave 1: **feature builder** → `features.py`.
Wave 2 (class A then C, parallel): **ranker** (`rank.py`, gradient-boosted trees / random
forest, disease-held-out CV); **classifier** (`classify.py`, SVM); **clusterer**
(`cluster.py`); **comparer** (`compare.py`, embedding cosine + RDKit Tanimoto);
**safety rules** (`safety.py`, no ML); **descriptor fetcher** (PubChem descriptors, in
`src/scrapers/pubchem/descriptors.py`, respecting rate limits); **baselines** (PPR-only,
degree-only).
Training is class C and goes through the gate (`--class c --need-gb`), with `n_jobs` and
thread counts capped (C20.7). Exit: known disease drugs in the top 20 on held-out data, each model
beats its baseline and ships a model card; otherwise ship rule-based with an explicit
"unsupervised" caveat (plan §12).

**`llm-synthesis-builder`** — *Tier 4 (plan §6, Phase E): evidence-grounded prose with a
closed-world verifier.*
Wave 0: the `Answer` schema and section structure.
Wave 1 (class A, parallel): **prompt author** → `local-llm/synthesis/prompts.py`;
**generator** → `generate.py` (section-by-section generation sized to a small context
window; follow-ups emitted as `QueryPlan` stubs); **verifier** → `verify.py` (every
entity, number and PMID in the answer must appear in the `AnalysisResult`; flag or
regenerate); **red-teamer** (adversarial fixtures: empty evidence, conflicting scores, a
tempting but unsupported entity); **tests**.
Serial (G): generation over the 20 gold fixtures, general vs biomedical model.
Exit: zero unverifiable entities on the 20 fixtures.

**`llm-pipeline-builder`** — *Orchestrator and sessions (plan §7, Phases F and I).*
Wave 0: the `answer()` signature, session directory layout, cache key.
Wave 1 (class A, parallel): **session store**; **re-entry logic** (re-run from the lowest
tier whose inputs changed); **CLI** → `local-llm/pipeline/cli.py`; **tier stubs** (so the
pipeline is testable before every tier exists); **cost meter** (wall-clock and tokens per
tier); **API wrapper** (optional, FastAPI).
Serial (G, gated): end-to-end smoke. The pipeline itself must obey C20 at run time, not
only while being built: it loads one model at a time, sets `num_ctx`, unloads between
Tier 1 and Tier 4 unless both are measured to fit, and refuses to start a tier when the
probe shows too little memory, returning a clear message instead.
Exit: a test proves a follow-up re-runs only the changed tiers; C16 holds for the whole
pipeline.

#### Porting and orchestration

**`llm-expert-port`** — *Port an existing Claude expert skill to a local implementation.*
Input: skill names, or "top N of the offload backlog".
Wave 1 (class A, one **porter** per skill, parallel; each owns
`local-llm/experts/<name>/`): split the skill's `SKILL.md` into deterministic calculators
(RDKit descriptors, rule sets, target-overlap counts), lookups over `data/processed/`, a
scoring model, and the residual narrative as a local-LLM prompt over the computed JSON.
The output JSON keeps the remote agent's schema so it is a drop-in.
Wave 2 (class A, parallel, different agents — C10): **parity checkers** compare the local
expert with the archived remote agent output for the same candidates (score correlation,
rank agreement, a list of disagreements with a judgement on which side is right).
Serial (G): narrative generation.
Output: `compute.py`, `prompt.py`, `run.py`, `PARITY.md` per expert; backlog updated; a
*proposed* hybrid routing ("run local first, escalate flagged items to remote") — the
existing skills are not edited without the user's approval.

**`llm-build`** — *Master orchestrator: work out what can be built now and build it in
parallel.*
Modes: `status`, `next`, `phase <letter>`, `all`.
Reads the ledger and the readiness snapshot, applies the dependency graph below, and for
every unblocked skill **flattens that skill's Parallel Agent Plan into its own waves**
(C7), launching the workers of several skills in one message. It then performs each
skill's integration step, puts **all** gated jobs from every skill into one queue run
through the gate (smallest first), and updates the ledger. It probes memory before each
wave and between gated jobs, never launches more than 6 agents in a wave, and stops the
build — rather than pressing on — if the gate refuses or kills a job twice.
For builds too large for one session it offers **chain mode**: write a chain file with
`/create-chain`, one step per skill, for the user to launch — each step is a full session
and can fan out by itself.

Dependency graph (`→` = must precede):

```
llm-readiness ─────────────→ everything (cheap, always first)
llm-offload-audit ─────────→ llm-expert-port
llm-runtime-setup ─────────→ embedding-index, model-bakeoff, intake-builder (eval),
                             synthesis-builder (eval), finetune, expert-port (narrative)
llm-gold-sets ─────────────→ model-bakeoff, distill-dataset, every builder's eval, llm-eval
llm-embedding-index ───────→ intake-builder (linker stage 3)
llm-distill-dataset + llm-model-bakeoff → llm-finetune
graph export (Phase A, done) → subgraph-builder (B) → analysis-builder (D)
intake (C) + analysis (D) + synthesis (E) → pipeline-builder (F) → llm-eval end-to-end
```

Independent, so launchable together on a fresh checkout: readiness, offload-audit,
gold-sets, runtime-setup, subgraph-builder (classical stage).

### 4. Support tools

**`local-llm/tools/compute_lock.py`** — the memory-aware compute gate (C4, C20). Stdlib
only, runnable with the bare system `python3`. The file name is kept from the first draft
of this plan; it is more than a lock.

*Measurement* (macOS; each with a fallback if the command is missing or unparsable):
total memory from `sysctl -n hw.memsize`; **available GB** from the "System-wide memory
free percentage" line of `/usr/bin/memory_pressure` × total, falling back to
free + inactive + speculative + purgeable pages from `vm_stat`; **pressure level** from
`sysctl -n kern.memorystatus_vm_pressure_level` (1 normal, 2 warning, 4 critical);
**swap used** from `sysctl -n vm.swapusage`; a job's own footprint as the summed RSS of
its process group (`ps`), plus the RSS of any process whose name matches
`--also-measure <substring>` (for example `ollama`, whose runner holds the model).

*Subcommands*
- `probe` — print one JSON object: total, available, pressure level, swap used, the
  declared total of running gated jobs, and the eight largest processes by RSS.
- `status` — the running gated jobs (name, class, need, pid, started, current footprint)
  and the probe line; "free" when there are none.
- `run --name <job> --class <g|c> --need-gb <N> [--max-gb <N>] [--timeout <s>]
  [--admit-timeout <s>] [--swap-growth-gb <N>] [--also-measure <substr>]
  [--on-exit "<shell command>"] -- <command…>`
  - `--need-gb` is required. Defaults: `--max-gb` = need × 1.25; `--timeout` 7200;
    `--admit-timeout` 900; `--swap-growth-gb` 2.
  - **Admission**, re-checked every 10 s until it passes or `--admit-timeout` expires:
    (a) class rule — no other `g` job running for a `g` job; at most 3 `c` jobs;
    (b) `--need-gb` ≤ 12, and declared total of running jobs + this one ≤ 16;
    (c) measured available ≥ need + 2 GB headroom; (d) pressure level is not critical.
    On expiry exit **75** without starting the command, printing which rule failed and
    the largest processes. There is no force flag.
  - **Watchdog**, every 2 s while the command runs. Kill the job's process group
    (SIGTERM, then SIGKILL after 10 s) and exit **99** when: its measured footprint
    exceeds `--max-gb`; pressure level is critical on 3 consecutive polls; swap used has
    grown more than `--swap-growth-gb` since the job started; available memory is under
    1 GB on 3 consecutive polls; or `--timeout` passes.
  - **Cleanup**: run `--on-exit` whether the command succeeded, failed or was killed;
    remove the job from the ledger; reclaim ledger entries whose pid is dead.
  - **Log**: append one line to `local-llm/data/runtime/memory_log.jsonl` — name, class,
    need, peak footprint, minimum available, swap delta, maximum pressure level,
    duration, exit code, kill reason.
  - Otherwise exit with the command's own exit code.
- `selftest` — must itself stay under 0.5 GB and finish in under two minutes. Asserts:
  two `g` jobs do not overlap in time; two `c` jobs do overlap; a job that allocates
  ~300 MB under `--max-gb 0.1` is killed with exit 99 and its `--on-exit` hook ran; a job
  with `--need-gb 999 --admit-timeout 1` is refused with exit 75 and its command never
  started; every run left a line in the memory log (use a temporary log and ledger
  directory for the self-test so it does not pollute the real ones).

State lives under `local-llm/data/.locks/` (one JSON file per running job, updates guarded
by an atomically created mutex directory). Add `.locks/` and `runtime/` to
`local-llm/data/.gitignore`.

**`scripts/check_llm_skills.py`** — stdlib only; first docstring line is its one-line
description so `./ospf help` lists it. Formatted with `black` if available.
- Checks, for every `.claude/skills/llm-*/SKILL.md`: frontmatter parses; `name` equals
  the directory; `description`, `when_to_use`, `allowed-tools` present; `allowed-tools`
  includes `Agent`; the nine required `##` headings are present and in order; the file
  mentions `local-llm/docs/agent-build-conventions.md`; the Parallel Agent Plan contains
  a markdown table; the file ends with a "Use the text that follows this command" line;
  every `llm-…` skill name mentioned is one of the sixteen expected names; length is
  within 120–450 lines (outside → warning, not error).
- Memory rules: every line containing `compute_lock.py run` also contains `--need-gb` and
  `--class`; a skill that mentions `ollama` anywhere mentions `ollama stop` or
  `--on-exit`; every skill cites `C20`; no skill contains a bare instruction to run
  `ollama run`, `ollama serve`, `mlx_lm` or a training script outside a gate command
  (heuristic: such a command inside a fenced code block that does not also contain
  `compute_lock.py` → error; allow `ollama ps`, `ollama stop`, `ollama list`,
  `ollama show`, `ollama pull` and `--help`).
- Skill-name matching must not trip on other strings that contain `llm-`: the branch
  `local-llm-subproject`, the directory `local-llm/`, and file names such as
  `local-llm-implementation-plan.md` and `2026-07-27-local-llm-todo.md`. Count a token as
  a skill reference only when it is written `/llm-<name>` or `` `llm-<name>` `` and is not
  preceded by `local-`.
- `--only a,b,c` limits the check to named skills. `--expect-all` additionally fails if
  any of the sixteen is missing and if the conventions doc, lock tool or skills index is
  missing.
- Exit 0 when there are no errors; print one line per finding.

---

## Steps

Each step is one chain step. Each ends with its files committed on `local-llm-subproject`
and a status section appended to this document.

For **every skill a step writes**, the step also runs a **cold-read test**: spawn one fresh
subagent that is given only the path of the new `SKILL.md` (and told to read what the
skill tells it to read) and asked to return (a) the agents it would launch in each wave
with the files each owns, (b) every G-class job and how it would run it, (c) anything
ambiguous, contradictory or missing. The subagent must not carry anything out. Fix what
it trips on, then re-lint. Launch the cold-read agents for a step's skills in parallel.

### Step 1 — Foundation

Delivers:
- `local-llm/docs/agent-build-conventions.md` (Design §1)
- `local-llm/tools/compute_lock.py` (the gate), and `.locks/` and `runtime/` added to
  `local-llm/data/.gitignore`
- `scripts/check_llm_skills.py` (Design §4)
- Skills `llm-readiness`, `llm-runtime-setup`, `llm-offload-audit`

Checks:
```bash
python3 local-llm/tools/compute_lock.py selftest
python3 local-llm/tools/compute_lock.py probe
python3 local-llm/tools/compute_lock.py status
python3 scripts/check_llm_skills.py --only llm-readiness,llm-runtime-setup,llm-offload-audit
./ospf help | grep check_llm_skills
```

### Step 2 — Data and evaluation assets

Delivers skills `llm-gold-sets`, `llm-distill-dataset`, `llm-embedding-index`.

Check:
```bash
python3 scripts/check_llm_skills.py --only llm-gold-sets,llm-distill-dataset,llm-embedding-index
```

### Step 3 — Model building and evaluation

Delivers skills `llm-model-bakeoff`, `llm-finetune`, `llm-eval`.

Check:
```bash
python3 scripts/check_llm_skills.py --only llm-model-bakeoff,llm-finetune,llm-eval
```

### Step 4 — Tier builders, part 1

Delivers skills `llm-intake-builder`, `llm-subgraph-builder`, `llm-analysis-builder`.

Check:
```bash
python3 scripts/check_llm_skills.py --only llm-intake-builder,llm-subgraph-builder,llm-analysis-builder
```

### Step 5 — Tier builders, part 2, and porting

Delivers skills `llm-synthesis-builder`, `llm-pipeline-builder`, `llm-expert-port`.

Check:
```bash
python3 scripts/check_llm_skills.py --only llm-synthesis-builder,llm-pipeline-builder,llm-expert-port
```

### Step 6 — Master orchestrator and index

Delivers:
- Skill `llm-build`, written after reading all fifteen others so its dependency graph and
  flattened waves match what they actually say.
- `local-llm/docs/skills-index.md`: one table (skill, what it builds, roadmap phase,
  parallel agents, G jobs, depends on, typical invocation) and a "where to start" path.
- A short "Skills" section in `local-llm/README.md` pointing at the index. Edit only that
  file's new section; leave the rest as it is.

Check:
```bash
python3 scripts/check_llm_skills.py --expect-all
```

### Step 7 — Final verification

Checks the whole feature against this plan. Fixes small defects; records anything larger.

```bash
python3 scripts/check_llm_skills.py --expect-all
python3 local-llm/tools/compute_lock.py selftest
ls -d .claude/skills/llm-*/ | wc -l          # expect 16
git status --short                            # only README.md (user's) and the chain file may remain
git log --oneline -12
```

Plus, by reading:
- every path a skill says exists today does exist;
- file ownership is consistent across skills (no two skills claim to create the same file
  with different contents or contracts; shared schemas have one owner);
- the dependency graph in `llm-build` and the `Preconditions` of each skill agree;
- no skill tells its reader to commit, to read holdout data, to run a C- or G-class job
  outside the gate, or to install without asking;
- **memory safety (C20) holds in every skill**: each gated command carries `--need-gb`
  and a timeout; Ollama jobs unload on exit; sizes climb smallest-first; a gate refusal
  leads to "reduce or report", never to a retry loop or a bare run; each skill ends by
  showing nothing is left loaded;
- nothing outside the Scope list was modified (`git diff --stat 5e3dbc3..HEAD` shows only
  `.claude/skills/llm-*`, `local-llm/docs/`, `local-llm/tools/`, `local-llm/data/.gitignore`,
  `local-llm/README.md`, `scripts/check_llm_skills.py`, and this plan doc).

Writes a final status section saying what works, what does not, and the first command the
user should run.

---

## Risks

- **A step writes generic skills.** The value is in project-specific detail. If a skill
  reads like it could belong to any repo, it is not done: go back to the network plan and
  the data files and name real things.
- **Skills drift from each other.** The conventions doc and the linter exist to stop this.
  A later step that finds an earlier skill contradicting the conventions fixes the skill,
  not the conventions, and says so in its status section.
- **Editing under `.claude/` asks for permission.** `.claude/skills/` is normally
  writable. If a write there is refused, do not work around it: record it in the status
  section and stop with a `result:` line that says so.
- **The linter is too strict or too loose.** If a heading rule blocks a skill that is
  otherwise right, change the skill to fit; change the linter only if the rule is wrong,
  and re-run it over every skill written so far.
- **A step is tempted to run what it describes.** Do not install, download or run models.
  The only programs a step runs are the lock tool's self-test, the linter, `git`, and
  read-only shell commands.
- **Memory snowball when the skills are later used.** This is the owner's stated concern
  and the reason for C20 and the gate. A skill that lets a model-loading or
  data-heavy command run outside the gate, omits `--need-gb`, leaves a model loaded, or
  tells its reader to retry after a refusal is defective, however good the rest is.
- **The gate's self-test on a machine already under pressure.** The self-test allocates
  about 300 MB and must not make things worse. If the machine is at critical pressure
  when a step runs it, wait and retry a few minutes later rather than weakening the
  thresholds; if it still cannot pass, record the probe output and say so.
- **macOS probes differ from what this plan expects.** The three probe commands were
  confirmed present on this machine on 2026-12-02. If their output format is not what the
  tool parses, fix the parser and keep the fallback; do not drop the check.
- **A rerun.** Each step first checks what already exists (`git log`, the status sections
  below, `ls .claude/skills/`) and continues from there.

---

## Status

## Status — 2026-12-02 — step 2: data and evaluation assets

**Delivered**
- `.claude/skills/llm-gold-sets/SKILL.md` (331 lines), `.claude/skills/llm-distill-dataset/SKILL.md`
  (324), `.claude/skills/llm-embedding-index/SKILL.md` (322, `+web`). All three lint clean:
  `python3 scripts/check_llm_skills.py --only llm-gold-sets,llm-distill-dataset,llm-embedding-index`
  → 0 errors, 0 warnings.

**Found at start: step 1 had not finished.** Both step-1 sessions had stopped, and no `llm-*`
skill existed. While this step ran, the owner committed the foundation files as step 1 had left
them: `52923be` (conventions doc, `compute_lock.py`, `.gitignore` with `.locks/` but not
`runtime/`) and `ebfe1ba` (linter). The committed conventions doc and linter predate the
memory-safety revision: C3/C4 describe a plain lock, there is no C20, and the linter has none of
the Design §4 memory rules. This step's skills cite C20, and their cold-readers need it, so this
step brings both up to the plan:
- `local-llm/docs/agent-build-conventions.md`: C3 rewritten (≤ 6 agents per wave; C jobs gated);
  C4 rewritten as the compute gate; C13 rewritten as a measured budget; C20 added verbatim in
  substance from Design §1; a `data/runtime/` row added to C11; the gate command added to the
  quick reference. Now 360 lines, 10 over the 200–350 target.
- `scripts/check_llm_skills.py`: the four memory rules added. These are `compute_lock.py run` lines
  carrying `--need-gb` and `--class`; `ollama` ⇒ `ollama stop`/`--on-exit`; the file cites C20; no
  `ollama run|serve`, `mlx_lm` or `train*.py` in a fenced block without `compute_lock.py`.
  Self-test cases added (`--selftest` passes). Re-run over every `llm-*` skill present (only these
  three exist): clean. `black` is not installed, so the file was not reformatted.
- **Left for step 1 to finish** (not touched here): `local-llm/tools/compute_lock.py` (its
  self-test was not run in this step), the missing `runtime/` line in `local-llm/data/.gitignore`,
  and the skills `llm-readiness`, `llm-runtime-setup`, `llm-offload-audit`. The chain should re-run
  step 1 before step 6's `--expect-all`.

**Cold-read tests.** Three fresh agents ran in parallel, one per skill. Everything they reported
has been fixed; the main fixes:
- Shared helper `local-llm/eval/gold/goldlib.py`, created by llm-gold-sets in Wave 0. One
  normalisation, `text_sha1`, `bucket`, `split_key`, `norm_pmid` and `is_forbidden` for all
  three skills, so gold hashes, splits and the forbidden-path test cannot drift. The gold split
  key skips context entities (`Disease/Oral mucositis` and its alias nodes); otherwise one
  disease would pull every item into one split.
- Real OM label surface found and handled. 40 ChEMBL drugs carry mucositis/stomatitis
  labels in `chembl_approved_drugs.csv`, and `CsvSource` links 9 Indication/Therapeutic_Area
  alias nodes to the OM Disease. The ranking gold now holds out all of them and lists the edges to
  mask, with a `chembl_label` source flagged as noisy.
- `RETIRED.jsonl` keeps retired gold (with `text_sha1`) excluded after a manifest rebuild.
- Distill: an explicit validator → split hand-off (`validated.jsonl`, and `drops.jsonl` holding
  no text), plus a `--recheck` of the final files. The diabetic-retinopathy run is dropped from
  the distill allowlist entirely, because an `agents/*.md` glob would match a held-out file.
  Every report file that holds a final ranking is excluded (those are the end-to-end gold
  references). `rubric_explain` now explains code-computed scores rather than learning to score
  (C2). `RouterOutput` and the system texts are moved inside the frozen contract.
- Embedding: the encoder winner is chosen on the gold **dev** split, and test runs once. Ollama
  encoders are out of scope, because their memory sits in the server outside the gate. The
  refusal handling is now real: `--admit-timeout`, and no re-submitting the same `--need-gb`.
  The name-index joins are specified, and imports are lazy so the fuzzy baseline never loads
  torch.

**Assumptions recorded**
- Builders' first runs go through the gate as class C (`--need-gb 1`) rather than bare. This
  gives every script a watchdog and a measured peak.
- The OM end-to-end reference is the "Final Integrated Ranking" in
  `data/reports/drug-discovery-pipeline/2026-06-15/2026-06-15_debate_raw_transcripts.md`; there is
  no archived OM disease-explorer run. C. difficile and diabetic retinopathy are not graph diseases,
  so those items carry `runnable_now: false`.
- Name index output is `local-llm/data/embeddings/name_index.jsonl`, not the plan's
  `data/processed/node_name_index.parquet` (outputs live under `local-llm/data/`; Parquet is not stdlib).

**For later steps**
- Step 4 `llm-intake-builder`: `router.py` must emit `RouterOutput` (defined in llm-distill-dataset's
  contract: QueryPlan without node keys); `baseline_rules.py` should wrap
  `local-llm/eval/baselines/keyword_router.py`; linker stage 3 reads the `embedding` registry entry.
- Step 4 `llm-analysis-builder`: the ranker must honour `MANIFEST.json` `held_out_entities` and the
  ranking gold's `mask_edges`; `classical_ml/schemas.py` must accept the gold `AnalysisResult` shape.
- Step 3 `llm-model-bakeoff`/`llm-finetune`: select on gold `dev`, report on `test`; Ollama-served
  embedding models were deferred to the bake-off.
- `local-llm/data/datasets/`, `embeddings/`, `eval/` and `runtime/` are not git-ignored; the skills
  tell the user to decide rather than editing `.gitignore`.

No gated job, model, install or download was run in this step.

## Status — 2026-12-02 — step 3: model building and evaluation

**Delivered**
- `.claude/skills/llm-model-bakeoff/SKILL.md` (380 lines, `+web`), `.claude/skills/llm-finetune/SKILL.md`
  (366, `+web`), `.claude/skills/llm-eval/SKILL.md` (357). All three lint clean:
  `python3 scripts/check_llm_skills.py --only llm-model-bakeoff,llm-finetune,llm-eval` → 0 errors,
  0 warnings. The whole set (six `llm-*` skills) also lints clean. The linter was not changed.
- **Concurrent commits during this step.** Another actor working in this checkout committed
  my first drafts as `675efdc` (bake-off) and `baa8e2e` (fine-tune). It briefly checked out
  `main` and fast-forwarded it to `675efdc`, then returned to `local-llm-subproject`. This step's
  commit carries the post-cold-read versions of both on top of those commits. `main` now
  contains the bake-off draft; whether that was intended is for the owner to decide.

**Memory discipline as written**
- Every model-loading or training command is a one-line gate command with `--class g`,
  `--need-gb`, `--timeout` and `--admit-timeout`. Ollama jobs add `--also-measure ollama` and
  `--on-exit "ollama stop <tag>"`. Each skill probes before its first gated job and ends with
  `status` free, `ollama ps` empty and `pgrep` clean. Every candidate or configuration is
  checked against its projection *before* submission. A refusal or kill leads to one
  measured re-declaration or to a report, never a retry loop.
- Bake-off: "does not fit this machine" is a recorded status, and peak GB is a scored column.
  With about 9 GB available, the skill tells its reader to expect the first 7–8B synthesis
  candidate to stop at the projection check.
- Fine-tune: c0 is batch 1, p90 length, 4 layers, run only to measure. Each later config
  raises one dimension, and its projection is `w + (p0 − w) × r + 0.5`. 7–8B needs ≥ 14 GB
  available; every export step must be ≤ 12 GB.
- Eval: G jobs run in dependency order (router before link). An encoder and a language model
  are never loaded together. The end-to-end job declares the largest model, not the sum, and a
  peak near the sum is reported as a pipeline C20 defect.

**Cold-read tests.** Three fresh agents ran in parallel, one per skill, and every finding was
fixed. The main ones:
- Bake-off:
  - Order was wrong: test now runs after the Wave 3 analysts and judge, once, for the winner.
  - The skill no longer edits `runtime/client.py`; it states what it needs from the client and
    stops if the client lacks it.
  - A footprint kill's logged peak is a lower bound (it was cut off at `--max-gb`), so the one
    re-run declares `--max-gb` + 1.
  - Timeout is now distinct from a memory failure.
  - The `gold_to_router` rule is spelled out; strategies get a field whitelist.
  - Gene matching is case-sensitive as stored, since 1,724 gene names are not all-caps.
  - Number checks are separated from the Phase E entity rate.
  - The few-shot author no longer reads gold text; the reviewer runs the similarity check.
  - `collect.py` builds the cross-model dev table; the keyword baseline runs on dev too.
- Fine-tune:
  - Formatting now runs before the data reviewer.
  - One formatted directory per sequence length (p90, p99), so long examples are dropped,
    never truncated.
  - Every export step must fit ≤ 12 GB, or the route is null and nothing is registered.
  - The memory cap and projections are written by the orchestrator after c0.
  - c0's peak is the largest of three readings (gate, trainer, probe drop), and training jobs
    use `--swap-growth-gb 1`, because the gate's `ps` RSS may not see Metal allocations.
  - An Ollama dev check catches quality lost in export.
  - Test output is scored.
  - The synthesis base is the best ≤ 8B bake-off candidate.
- Eval:
  - One file per phase or stage (`R/<tier>/<phase>.json`) instead of one per tier.
  - Exact thresholds for B, D and G; G is `not decidable` when PPR-only is already at 1.0.
  - The split ruling (below).
  - Class C jobs also run under the C16 environment, so `local_only` can be true.
  - Runners run their C jobs serially (at most three concurrent).
  - A Wave 2 adapter reviewer was added.
  - Previous runs are found through `summary.json`.
  - `duration_s`, the gate's real key, is used.

**Assumptions recorded**
- **Split ruling (eval).** Tier 1 is decided on test only. Phase E is "zero on all 20" (plan
  §10), with test-only reported beside it, because the bake-off selected on the dev fixtures.
  Pruning, ranking and end-to-end use every item unless a builder's card says it tuned on dev.
- **Ollama-served embedding models** stay deferred in both `llm-model-bakeoff` and
  `llm-embedding-index`: they need an embed entry point in the runtime client. I fixed
  `llm-embedding-index`, which said they "belong to `llm-model-bakeoff`" and so contradicted
  the bake-off's scope. That is the only edit to an earlier skill. No skill contradicting the
  conventions doc was found; every gate command in all six skills carries `--timeout`.
- Bake-off outputs go to `local-llm/data/eval/<date>-bakeoff-<role>/`. Fine-tune formatted data
  goes to `local-llm/data/datasets/<task>/<dsdate>/mlx/L<n>/`, and runs to
  `local-llm/data/models/<task>/<date>-<cfg>/` (git-ignored). Eval adapters go to
  `local-llm/eval/tiers/`. The registry key other skills read for a role's measured memory is
  `peak_gb`.
- `local-llm/bakeoff/schemas.py` uses stdlib dataclasses rather than pydantic (C6), so the dry
  run works with the system `python3`.

**For later steps**
- **Step 1 (`llm-runtime-setup`, still unwritten).** `local-llm/runtime/client.py` must accept
  chat `messages`, a per-call `model=` override, per-call `options` (`num_ctx`, `temperature`,
  `num_predict`), and return prompt and completion token counts and a `repaired` flag. The
  bake-off, fine-tune test and eval all depend on this. The skill should also record the
  Ollama server start method where `/llm-model-bakeoff` can find it.
- **Step 4/5 builders.** `llm-eval` expects these, and notes their absence as an open issue for
  the builder rather than failing:
  - each slice exposes an evaluation entry point, and its peaks are logged under a name prefix
    (`intake-`, `subgraph-`, `analysis-`)
  - the subgraph evaluator takes a `--device cpu` option
  - the ranker's model card lists the masked edges
  - `verify.py` matches `local-llm/bakeoff/score_synthesis.py`'s `closed_world()`
  - `cli.py` has a session-directory option
  - `router.py` and `linker.py` can run as separate stages.
- **Step 6 (`llm-build`).** Dependencies:
  - bake-off ← runtime-setup + gold-sets
  - fine-tune ← bake-off (`meets_exit: false`) + distill
  - eval ← gold-sets + at least one built tier + the registry.

No gated job, model, install or download was run in this step.

## Status — 2026-12-02 — coordinator note: run order changed

Written by the session supervising the chain, not by a step.

- **Step 1 did not finish.** Its two sessions stopped after writing the conventions doc,
  the compute gate and the linter, and before writing `llm-readiness`,
  `llm-runtime-setup` and `llm-offload-audit`. The runner recorded it as complete because
  the session had gone idle.
- **Step 4 did not start writing.** Its session ended about three minutes in, after a
  safety classifier withheld one of its responses. Nothing was written or committed. The
  runner recorded it as complete for the same reason.
- **Step 5 was stopped on purpose** a few minutes in, because it builds on step 4.
- Steps 2 and 3 finished and are committed (six skills).
- **The compute gate was checked here:** `python3 local-llm/tools/compute_lock.py selftest`
  passed all 17 checks in 19 s on 2026-12-02; `probe` reported 15.4 GB available, pressure
  normal, 9.7 GB swap used.
- The remaining work runs from `docs/prompts/local-llm-skills-remaining-2026-12-02-prompt.md`
  in dependency order: step 1's three skills, then steps 4, 5, 6, 7.
- The owner committed two things alongside this work: `aa989cc` (repo-root `README.md`)
  and `2a97387` (the first chain prompt). Assumption 5 about an uncommitted `README.md` no
  longer applies; the rule "do not touch the repo-root `README.md`" stands.


## Status — 2026-12-02 — step 1: foundation (completed)

**Delivered (this session, finishing the two stopped step-1 sessions)**
- `.claude/skills/llm-readiness/SKILL.md` (377 lines), `.claude/skills/llm-runtime-setup/SKILL.md`
  (388, `+web`), `.claude/skills/llm-offload-audit/SKILL.md` (380). All three lint clean, and the
  whole set of nine `llm-*` skills lints clean (0 errors, 0 warnings). `llm-runtime-setup` is 8
  lines over the Design §2 quality bar of 380; it is under the linter's 450, and trimming further
  would have dropped rules the cold-read asked for.
- `runtime/` added to `local-llm/data/.gitignore`; `git check-ignore` confirms
  `local-llm/data/runtime/memory_log.jsonl` is ignored.
- `local-llm/tools/compute_lock.py` checked against Design §4, item by item, and **left unchanged:
  it matches.** It has:
  - all four measurements, with fallbacks (memory_pressure → vm_stat → /proc), and
    `--also-measure`
  - `probe` (adds `admissible_need_gb_now`), `status` with orphan detection, and `run` with every
    flag and default
  - admission (a)–(d), re-checked every 10 s, with exit 75, no force flag, and the reason plus
    the largest processes on refusal
  - all five watchdog conditions, with a process-group SIGTERM then SIGKILL after 10 s, and exit 99
  - `--on-exit` in a `finally`, ledger removal and reclaim, and every log field Design §4 names
  - a `selftest` in a temp ledger and log.

  The gate does not log the available memory at job start. `llm-runtime-setup` works around this
  by probing just before each job. It is not a §4 requirement, so the gate was not changed.
- `scripts/check_llm_skills.py` and the conventions doc were not changed.

**Checks run**
```
python3 local-llm/tools/compute_lock.py selftest   → all 17 checks passed in 19 s (largest footprint 0.31 GB)
python3 local-llm/tools/compute_lock.py status     → free
python3 scripts/check_llm_skills.py --only llm-readiness,llm-runtime-setup,llm-offload-audit → 0 errors, 0 warnings
python3 scripts/check_llm_skills.py                → 9 skills, 0 errors, 0 warnings
./ospf help | grep check_llm_skills               → listed
```
`probe` output (2026-12-02T02:06:58-05:00): total 24.0 GB, **available 15.84 GB** (memory_pressure),
pressure 1 (normal), **swap 9.67 of 11.0 GB used**, 0 running jobs, admissible_need_gb_now 12.0.
Largest processes: com.apple.Virtualization.VirtualMachine 2.72 GB, Google Chrome 0.70 GB, Chrome
renderers 0.69, 0.50, 0.38 and 0.36 GB, and two `claude bg-spare` at 0.40 and 0.38 GB.

**Memory discipline as written**
- **llm-readiness:** no gated job. Its one process over 100 MB is a single conditional
  `import torch`, run only at normal pressure with at least 3 GB available. The verdict comes
  straight from the gate's `admissible_need_gb_now`, so readiness and the gate cannot disagree.
  It writes `verdict.memory.nothing_heavy` and `model_class`.
- **llm-runtime-setup:** every load is a one-line gate command with `--class g`, `--need-gb`,
  `--timeout`, `--admit-timeout`, `--also-measure ollama` and `--on-exit "ollama stop <tag>"`.
  - Intake goes first. The synthesis model is pulled only if its projection fits.
  - The probe runs just before each smoke. The recorded peak is the largest of three readings:
    gate RSS, the probe drop, and `/api/ps` size.
  - Each exit code has a rule. There is one re-run on a footprint kill; anything else is
    reported, never retried.
  - It ends with `status` free, `ollama ps` empty and a clean `pgrep`.
- **llm-offload-audit:** no gated job. Everything is a bare read or a streaming count, and C20 is
  cited.

**Cold-read tests.** Three fresh agents ran in parallel, one per skill. Their findings were fixed
as follows.
- **Readiness:**
  - Parts use a per-run `<stem>`, so a same-day rerun keeps the earlier evidence.
  - Snapshots carry `scope` (`full` or `memory`). Readers take the newest full snapshot and
    re-probe memory themselves.
  - `nothing_heavy` and `model_class` are now fields; `/llm-runtime-setup` reads the bool.
  - Neo4j commands are recorded with `$NEO4J_PASSWORD` unexpanded.
  - Distill is no longer called "always runnable", and an absent skill shows `"not written"`.
  - The ledger never changes a `done` row, and Date changes only when State does.
  - Peaks are keyed by full job name.
  - The MPS check takes the Wave 0 probe from the prompt and needs normal pressure.
  - Phase deliverables are full paths; D needs A's `embeddings.pt`.
  - There is now a data-status rule, `g_jobs_requested` is used for "report only" needs, the
    interpreter glob is fixed, and the README anchor is corrected.
- **Runtime-setup:**
  - Tests and dry-runs can no longer write the real `calls.jsonl`: an injected transport disables
    logging, and `log_path` and `$OSPF_CALLS_LOG` can redirect it.
  - The smoke author moved to Wave 2, after the client, and uses the new `api()` and `loaded()`.
  - The client takes `format` and `keep_alive` per call.
  - The keep-alive check's last call omits `keep_alive`, so it proves the server's setting.
  - `ts` uses the gate's format.
  - `ctx_above_measured` applies only when the call's tag matches the registry's.
  - Exit codes 1 and 127 have rules.
  - "Re-prove" means stop, then start; the start script rotates the old log.
  - A registry entry with no `status` is never overwritten.
  - The stop script checks the pid; the reviewer covers both scripts.
  - The low-memory precondition uses a fresh probe.
- **Offload-audit:**
  - The `saving` input is now computable. An explicit filename-to-skill map excludes the `.json`
    twins, the `*-partial*` copy and the stray `agents/data/` copy. OM transcripts are split on
    `# AGENT n:`. `words_per_run` is the mean across runs, and `null` saving ranks last.
  - Run-root files are measured for pipeline rows.
  - `report-` ids are folded into owner rows; verifier 2 covers them; the challenger takes rung
    4 and above.
  - Expert prose goes to `experts/<name>/prompt.py`.
  - The backlog table gains `mechanism`, `source`, `archive` and `data` columns, and defines its
    status values (`local (C16 pass <date>)`).
  - Rung 6 has its own section, and the row-count check reads only `## Backlog`.
  - C1 hardening: count, never filter or score; never run a pipeline command.
  - Corrected facts: disease-explorer's Phase 2 spawns 5, and drug-discovery-pipeline has no
    adaptation or saving sections. Word totals are measured: 168,980 agent, 34,005 run-root,
    8,411 OM.

**Assumptions recorded**
- **Offload-audit's Wave 1 has four expert auditors, an orchestrator auditor and a report
  auditor; the code audit moved into Wave 0.** Design §3's separate code auditor would make seven agents, over C3's six. The code sweep is
  a few greps with a known answer (C16; `scripts/chain.sh` drives the `claude` CLI as development
  tooling, and the frontend only fetches `/data/analysis/`).
- **The diabetic-retinopathy run is excluded from the offload audit in full**, as
  `llm-distill-dataset` excludes it.
- **The runtime client is stdlib-only, using HTTP to `127.0.0.1:11434`** (no `ollama` SDK), so the
  system `python3` and the venv both run it. Its contract is a superset of the plan's
  `generate(role, prompt, schema=None)`, which covers bake-off's needs: chat `messages`, a per-call
  `model` and `options`, token counts and `repaired`.
- **The Ollama start method** is recorded in `local-llm/runtime/SERVER.md` plus
  `start_server.sh`/`stop_server.sh`. The server is started from that script with explicit
  environment variables, not as a login item, so settings survive a restart.
- **Runtime-setup pulls one model per role** and registers it `provisional`. The bake-off pulls
  the rest just in time and replaces the entry.

**For later steps (found, not fixed: existing skills and docs are outside this step's scope)**
- **`llm-model-bakeoff`:**
  - It sets `--need-gb` from `memory_log` peaks matched by slug. It should also take the registry
    `peak_gb`, which is the larger of three readings and can exceed the gate's RSS peak.
  - Its reading list should name `local-llm/runtime/SERVER.md` and `start_server.sh`.
  - It could pass `format=` per call, since the client now accepts it.
- **`llm-eval` cost accountant:** the gate stamps `ts` before admission, while `duration_s`
  counts from launch. A window of `ts` to `ts + duration_s` can miss the last calls of a job that
  waited for admission. Widen it by the wait, or match on `caller`. `llm-eval` and
  `llm-finetune` have no "server down" step; they should point to `start_server.sh`.
- **`llm-embedding-index`:** its registry entry must use the key `peak_gb`, which `llm-eval` and
  `llm-readiness` read.
- **`llm-gold-sets`:** its Preconditions list
  `data/reports/disease-explorer/diabetic-retinopathy/2026-10-05/scoring/predictions-final.json`
  as a deliberate exception. Step 7 should confirm that exception against C17.
- **Conventions doc:**
  - C12's Phase A evidence anchor should be `#phase-a-status-2026-09-14`.
  - C12 should fix one lowercase state vocabulary: `not started`, `ready`, `blocked`,
    `in progress`, `done`, `external`.
- **Step 6 (`llm-build`):**
  - Read the newest readiness snapshot with `scope: "full"`, and run a fresh probe for memory.
  - `verdict.skills` lists `"not written"` for absent skills.
  - The backlog's top 5 feed `/llm-expert-port`.

No model, install, download or server was run in this step. The only gated jobs were the
self-test's own tiny ones, in a temporary ledger.

## Status — 2026-12-02 — step 5: tier builders part 2 and porting

**Done**
- `.claude/skills/llm-synthesis-builder/SKILL.md` (449 lines): Tier 4, Phase E. Six Wave 1
  agents (prompt author, generator, verifier, follow-ups, red-teamer, contract tester); Wave 2
  has a verifier attacker that is not the verifier's author. It runs dev rounds through the
  gate and one final over all 20 fixtures.
- `.claude/skills/llm-pipeline-builder/SKILL.md` (449 lines): Phases F and I. Session store,
  cache keys k2–k4, re-entry rules R0–R4, tier stubs, a self-gating CLI and a localhost API.
  Plan §7's follow-ups are re-based on real nodes (chlorhexidine for curcumin, Panchathikthaka
  Ghrita for Triphala); the curcumin wording becomes a clarification test. The Phase F exit
  test is written by an agent that wrote none of the code.
- `.claude/skills/llm-expert-port/SKILL.md` (378 lines): one porter per expert, at most 5 per
  batch. Parity is checked by a different agent against tables parsed from the archived
  reports. Remote JSON schema kept, plus one key, `local_provenance`. Routing is proposed in
  `ROUTING-PROPOSAL.md` and applied only after the user's yes. Includes the 16-expert
  portability table.
- **Earlier skill fixed:** `llm-eval`'s `eval-e2e` command now sets `OSPF_PIPELINE_GATED=1`.
  Without it, the pipeline CLI inside eval's g job would try to open a second g gate, wait,
  and be refused (75): a C4/C20 contradiction found by the pipeline cold-read.

**Verified**
- `python3 scripts/check_llm_skills.py` over all 12 `llm-*` skills: 0 errors, 0 warnings. The
  linter was not changed.
- Paths claimed to exist were checked with `ls`; created paths are marked "(creates)". Node
  keys were checked against `local-llm/data/graph/graph_node_index.csv`.
- Cold-read tests (three agents launched in one message):
  - **synthesis:** fixed the `unknown_term` rule (dictionary-based, so "Benzydamine" and
    non-node names are caught), index names that are plain words, `raw_text` stored so
    `after_regen` is recomputed offline rather than self-reported, PMIDs extracted before
    numbers, frozen sibling APIs for parallel Wave 1, `--resume`, red-team ≥ 24 items, the
    biomedical comparison moved to the same 20 inputs after the final, no re-run of the model
    after a verifier fix, and known limits listed (swapped ranks, plain-word non-nodes).
  - **pipeline:** fixed three blockers (nested gate from `/llm-eval`; the API now runs bare
    and each request gates itself; the guard unloads the intake model before the linker's
    encoder and before T2/T3) and dropped the two-models-resident exception. Added
    `loader.py`, a `versions` seam, the missing fixture questions, the `followup_script.json`
    format, `os.wait4` per-child RSS, one `<D>` matching `/llm-eval`, and a triage rule for
    real-tier mismatches (curcumene, the chlorhexidine gluconate salt).
  - **expert-port:** the cold-read agent was stopped by the API's usage safeguards before it
    reported anything (request id `req_011ChcX24AEFYr2syMR8yL1G`). Per that notice it was not
    redone. Its line citations were corrected by hand (drug-discovery-pipeline 97–116,
    disease-explorer 374–396). **This skill has had no independent cold-read.**

**Assumptions**
- Step 4's skills (`llm-intake-builder`, `llm-subgraph-builder`, `llm-analysis-builder`) do not
  exist. Ownership follows Design §3: `AnalysisResult` in `classical_ml/schemas.py`, `QueryPlan`
  in `intake/schemas.py`. The new skills validate the gold fixtures' dict shapes until those
  exist.
- The synthesis slice is stdlib-only, so the verifier runs bare under the system `python3`.
- The pipeline copies `goldlib`'s normalisation into `cachekeys.py` (with an equality test),
  so stub mode needs no gold set.
- Curcumin and Triphala are not graph nodes; only two `Formulation` nodes exist.
- Archived expert scores are in markdown tables, not JSON, so parity parses tables.
- Plan §7's "keep both models if they fit" is dropped: one language model at a time, always.

**For later steps**
- Step 4 builders must expose the stage entry points the pipeline's `BINDINGS.md` expects:
  router and linker as separate stages, `--device cpu` / `n_jobs` for T2 and T3, and the
  gold `analysis_result` dict shape (or re-run `/llm-gold-sets`).
- `/llm-expert-port` reuses synthesis `verify_text` with its own `Allowed`.
- `llm-expert-port` should get a cold-read in a later session.
- Both builder skills are at 449 lines, above Design §2's 380-line quality bar (the linter
  allows 450). Trim if a later edit adds text.
- Step 6 (`llm-build`) should order: synthesis after runtime-setup and gold-sets (ideally
  bake-off); pipeline stub mode any time; expert-port after offload-audit.

No gated job, model, install, download or server was run in this step.

## Status — 2026-12-02 — step 6: master orchestrator and index (could not proceed)

**Stopped at the precondition check. Nothing was written apart from this section.**

- `ls .claude/skills/ | grep '^llm-'` lists **12** skills. Step 6 needs 15. The three Step 4 skills
  are missing:
  - `llm-intake-builder` (Tier 1, Phase C)
  - `llm-subgraph-builder` (Tier 2, Phases B and G)
  - `llm-analysis-builder` (Tier 3, Phases D and H)
- `git log --oneline -15` has no Step 4 commit. The newest is `c0be318` (Step 5: synthesis,
  pipeline, expert-port), and before it `1d366c3` (Step 1's three skills). The coordinator note
  above records that Step 4's first session wrote nothing. Step 5's status section says the
  Step 4 skills did not exist when it ran. The re-run Step 4 from
  `docs/prompts/local-llm-skills-remaining-2026-12-02-prompt.md` has also left no files or
  commit.
- `python3 scripts/check_llm_skills.py --expect-all` exits 1 with 5 errors: the three Step 4
  skills, `llm-build` and `local-llm/docs/skills-index.md` are missing. The 12 existing skills
  lint clean.
- As the step instructions say, this step did **not** write the missing skills. It did not
  write `llm-build`, the skills index or the `local-llm/README.md` section either, because
  `llm-build`'s dependency graph has to come from what all fifteen `Preconditions` sections
  actually say. Nothing was committed. This section is the only change, and it is left
  uncommitted in the working tree.

**What re-running needs**
1. Run Step 4 ("Tier builder skills part 1" in the remaining-work chain file) to completion. It
   must commit `llm-intake-builder`, `llm-subgraph-builder` and `llm-analysis-builder` and lint
   them clean with
   `python3 scripts/check_llm_skills.py --only llm-intake-builder,llm-subgraph-builder,llm-analysis-builder`.
   Step 4 must also meet the Step 5 hand-offs recorded above: router and linker as separate
   stages; `--device cpu` / `n_jobs` for T2 and T3; the gold `analysis_result` dict shape;
   evaluation entry points with `intake-` / `subgraph-` / `analysis-` gate-name prefixes; the
   ranker honouring `MANIFEST.json` `held_out_entities` and `mask_edges`.
2. Then re-run this Step 6 unchanged. The existing notes for it still apply:
   - read the newest readiness snapshot with `scope: "full"` and re-probe memory
   - treat `"not written"` entries in `verdict.skills` as absent
   - feed the backlog's top 5 to `/llm-expert-port`
   - order bake-off ← runtime-setup + gold-sets, fine-tune ← bake-off (`meets_exit: false`) +
     distill, eval ← gold-sets + one built tier + registry, synthesis after runtime-setup and
     gold-sets, pipeline stub mode any time, expert-port after offload-audit
   - give `llm-expert-port` the cold-read it never had.

No gated job, model, install, download or server was run in this step.

## Status — 2026-12-07 — coordinator note: step 4 split into three steps

Written by the session supervising the chain, not by a step.

- Step 1 is complete (`llm-readiness`, `llm-runtime-setup`, `llm-offload-audit`) and step 5
  is complete (`llm-synthesis-builder`, `llm-pipeline-builder`, `llm-expert-port`). Twelve
  skills exist.
- **Step 4's second session also ended early**, again after a safety classifier withheld
  one of its responses, and again before any skill was written. `llm-intake-builder`,
  `llm-subgraph-builder` and `llm-analysis-builder` do not exist yet.
- Step 4 now runs as three single-skill steps (4a, 4b, 4c) from
  `docs/prompts/local-llm-skills-final-2026-12-07-prompt.md`, followed by steps 6 and 7.
  Because step 5 ran first, each tier builder must fit what the later skills already
  expect of it.
- This is the last attempt at step 4 by chain. A tier-builder skill still missing after
  it is reported as not built.

## Status — 2026-12-07 — step 4a: llm-intake-builder

**Delivered**
- `.claude/skills/llm-intake-builder/SKILL.md` (449 lines): Tier 1, Phase C. Wave 0 writes
  `local-llm/intake/CONTRACT.md`, `schemas.py` and `linker_config.json`. Wave 1 has five agents:
  router author, linker author, baseline author, evaluator author and contract tester. Wave 2 has
  three C10 reviewers, including a linker attacker who wrote no linker code. Then come the gated
  router dev job, encoder calibration, at most three link rounds, a freeze, and one test pass.
- **Earlier skill changed:** in `llm-embedding-index`, the search API gains a keyword-only
  `model_dir` argument, defaulting to the registry `embedding.index_dir`. The cold-read showed that
  linker stage 3 could not tell `search()` which vector directory to read; only the CLI had
  `--model-dir`. This is a one-line contract change; no conventions conflict was found.

**Verified**
- `python3 scripts/check_llm_skills.py --only llm-intake-builder` → 0 errors, 0 warnings.
- `python3 scripts/check_llm_skills.py` over all 13 `llm-*` skills → 0 errors, 0 warnings.
- The linter was not changed.
- Paths claimed to exist were checked with `ls`: `graph_node_index.csv`,
  `medicinal_plants_with_uses.csv`, `chembl_approved_drugs.csv`, the July plan's `QUERY_PATTERNS`
  at line 148, and `compute_lock.py`. Other skills' outputs are named "from `/llm-…`", and this
  skill's own as "(creates)".
- The linker facts were measured in `graph_node_index.csv`:
  - 930 names sit on more than one label (Melatonin is `Compound` and `Drug/CHEMBL45`), and 152
    repeat within a label (Chlorhexidine is `CHEMBL790` and `name:Chlorhexidine`; `CHEMBL4297088`
    is a salt).
  - Curcumin, Benzydamine and Triphala are not nodes.
  - `IL6` sits next to `IL16` and `IL6R`.
  - The graph spells `Plant/Tinspora cordifolia`, and BSI calls *Azadirachta indica* "Nim".
- **Cold-read** (one fresh agent): two blockers, 14 should-fix items and nits. All were fixed:
  - **Stage 3 had no model directory:** the `search()` change above, plus `model_dir` in
    `linker_config.json`.
  - **The `link-gold` gate could not be decided:** it is now `gold_rule`, stage 1 restricted to
    `name` aliases and ChEMBL `Drug` synonyms (the rule the gold seeds were defined by), and it
    passes on zero unexplained differences.
  - **`plan_to_router` order:** "not found → last", copied from the bake-off's `gold_to_router`.
  - **`surfaces` definition:** the bake-off rule wins over distill's wording, so unlinked
    surfaces are included and clarification can trigger.
  - **Decomposed strategy:** its per-call schemas are forwarded.
  - **A failed bake-off is detected:** a decision record exists while the entry is still
    `provisional`.
  - **Port-check source:** registry `intake.dev_metrics`.
  - **`link-gold`** runs on dev before the freeze and on test after it.
  - **Defined:** the `metrics.json` keys, the `link_gold.json` file name, and the default
    `--router-out` path.
  - **Linker CLI:** takes `--question`, `--context-plan` and `--follow-up-of`. A router failure
    raises `RouterFailed`.
  - **`baseline_rules.py`** calls `keyword_router.py`'s per-question function.
  - **Stage-2 ties** go to `unlinked`.
  - **Preconditions:** a no-venv branch; and asking before stopping a model the user loaded.
  - **Directories:** `router-r<m>/` and `link-r<n>/` are separate, so they no longer collide.
  - **Scoring:** a scoring step after every job.
  - **`--fallback keyword`** is defined on both CLIs.
  - **Memory:** the probe threshold is the router's need, with a re-probe before each G job, and
    the test `--need-gb` uses the measured dev peak.
  - **Ownership:** each untested requirement now has an owner, and the linker author owns
    `linker_index.jsonl`.
  - **Every gate command** has the C16 environment written in full; the earlier `<C16>`
    shorthand is gone.

**Assumptions**
- **Stdlib dataclasses, not pydantic,** for `intake/schemas.py`, as `synthesis/`, `pipeline/` and
  `bakeoff/` do. Field names and types follow plan §2.
- **Class ownership:** `intake/schemas.py` owns `QueryPlan`, `SeedEntity`, `Constraints` and the
  `RouterOutput` class. `RouterOutput`'s JSON shape stays `/llm-distill-dataset`'s, and
  `gold_to_router` stays the bake-off's.
- **`QueryPlan` fields:** it adds `name`, `stage` and `score` to each seed, because the pipeline
  groups seeds by `normalise(name)`. It also adds `is_follow_up`, `suggestions` and `router`.
  Scoring uses only the gold fields.
- **The linker's import of `local-llm/embeddings/search.py`** (lazy, by path) is the slice's one
  cross-slice import. The embeddings slice exists as stage 3's library.
- **Prompt:** the router ports the registered `prompt_module`, keeping the bake-off strategy
  interface, and a parity test checks the port. It does not import the bake-off at run time. The
  prompt is not re-tuned here; there is no router dev round beyond the port check.
- **Phase C** is decided on test only, following `/llm-eval`. If it misses, the model-free parts
  ship and Phase C stays `in progress`.

**For later steps**
- **Step 4b/4c (`llm-subgraph-builder`, `llm-analysis-builder`):** consume the `QueryPlan` from
  `local-llm/intake/schemas.py`. Seeds carry `label`, `node_key`, `surface` and `name`, and
  constraints have exactly three keys. Tier 3 applies the constraints with
  `chembl_approved_drugs.csv` `natural_product`, `max_phase` and `withdrawn_flag`.
- **Step 6 (`llm-build`):** intake-builder ← gold-sets + runtime-setup + the embedding-index name
  index (bake-off preferred; stage 3 only with an `embedding` entry). Gate-name prefix `intake-`.
- **Open for `/llm-gold-sets` when run:** `keyword_router.py` should expose a per-question
  function, since `baseline_rules.py` imports it.
- **Open for `/llm-runtime-setup` when run:** `jsonschema_lite` should accept a nullable integer.
  `RouterOutput.constraints.min_max_phase` is int or null.

No gated job, model, install, download or server was run in this step.

## Status — 2026-12-07 — step 4b: llm-subgraph-builder

**Delivered**
- `.claude/skills/llm-subgraph-builder/SKILL.md` (450 lines) covers Tier 2, Phases B and G.
- Wave 0 writes `local-llm/subgraph/CONTRACT.md`, `schemas.py`, `intent_config.json` and the
  fixtures: a mini graph from real rows, one plan per intent, a mask, fake pruning gold and
  predicted rows.
- Wave 1 has five agents: graph author, expander, pruner, evaluator, contract tester. Wave 2 has two
  C10 reviewers, including a pruning attacker who wrote no pruning code.
- Serial B jobs: export, `b-r1`, smoke.
- G work, only when B and D are done:
  - Wave 4: a labeller, then the labels job.
  - Wave 5: label reviewer, trainer and explainer in parallel; then a G code reviewer.
  - Serial G jobs: c0 → c2, climbing smallest first; g-eval; explain.
- **Earlier skills changed:**
  - `llm-eval`: the Phase G row now decides at the builder's `g_budget`. Its rule had been
    "strictly higher at 500; `not decidable` if PPR-only is 1.0", which can never be met once B
    passes, because B's pass *is* PPR-only = 1.0 at 500.
  - `llm-eval`: `eval-t2-G` is sized from `subgraph-g-eval`'s peak, not a torch-free B peak. Its t2
    runner finds the model via `intent_config.json` `relevance_model`, else `CARD.md`.
  - `llm-pipeline-builder`: `v2` now also hashes `subgraph/intent_config.json` and
    `graph_t2_edges.csv`. Without that, a config change or the relevance switch would serve stale
    `k2` cache.
  - No conventions conflict was found; the conventions doc and the linter are unchanged.

**Verified**
- `python3 scripts/check_llm_skills.py --only llm-subgraph-builder` → 0 errors, 0 warnings.
- `python3 scripts/check_llm_skills.py` (all 14 `llm-*` skills) → 0 errors, 0 warnings.
- Facts measured in `graph_node_index.csv` and `data/processed/`:
  - 25,200 nodes; one `Disease` node (OM)
  - 109 DisGeNET OM genes; 227 compounds directly target one
  - hub compound counts: TNF 137, CAT 106, IL1B 99
  - the CSV mirror has no `METABOLIZED_BY`; only DrugBank/TTD drugs carry `TARGETS`
  - `data/processed/` changed 2026-11-17, after the node index (2026-09-14)
  - the predictions CSV's join columns.
- Cold-read: one fresh agent. It found five blockers, all fixed:
  - **G undecidable:** fixed by `g_budget`, frozen from b-r1's sweep before training.
  - **Label leakage through message passing:** `mask` is now on every `score_region`, `encode` and
    `explain`, and training removes `train_mask.json`.
  - **No way to pass a relevance model:** `build()` and the CLI gained `relevance_model`.
  - **Rules 2 and 4 underspecified:** now first fit, a unit costs only nodes not yet kept, and the
    `DropRecord.rule` vocabulary is enumerated.
  - **Determinism against the schema:** timings moved to a sidecar; `plan_sha1` hashes only intent
    and seeds.
- Should-fix items, also fixed:
  - PPR is now defined: full graph, simple undirected, dangling mass back to the seeds, with a
    networkx oracle.
  - `graph.py` uses literal columns and never imports torch.
  - `SeedNotInGraph` is owned by `schemas.py`; `load_mask` accepts both input shapes.
  - Unowned fixtures now belong to Wave 0, and `test_export_edges` no longer runs `CsvSource`.
  - The export SHA-256s are written after the export.
  - ChEMBL mechanism relations and `INDICATED_FOR` were added to the `find_candidates` rels.
  - The labels job runs before the trainer is written.
  - Re-run rules were added, and the footprint-kill re-run sizing is fixed.

**Assumptions**
- **B is decided by `b-r1` alone, untuned, on all items.** The cold-read estimated only one or two
  `direct` items; a dev split would be empty, and b-r1 has already exposed every item. A rule change
  is a new run, noted in the card. This is stricter than `llm-eval`'s "test only if tuned", and
  consistent with it.
- **Label edges are masked in every exit evaluation** (the ranking gold's `mask_edges`). Without the
  mask, rule 1 plus rule 4 keeps every known OM drug, because each is one `TREATS` hop away.
- **Graph source:** a new export to `local-llm/data/graph/graph_t2_*` via `gnn/export_graph.py`'s
  `CsvSource`. The tracked `graph_node_index.csv` is never overwritten. Neo4j and GDS are not used
  (C20.8).
- **PPR is stdlib**, so Phase B runs without numpy, scipy or networkx; networkx is only a test oracle.
- **Relevance labels:** non-OM `Indication`/`Therapeutic_Area` seeds with half their drugs masked
  as targets. Only OM has gene associations, so the regions are drug-centric. A dataset with
  `blocked: labels` (under 30 train seeds, or no Gene/Protein positives) stops G honestly.
- **Ownership:**
  - `subgraph/schemas.py` owns `ScoredSubgraph`, `PruningTrace`, `PredictedEdge`, `Region`,
    `KeptPath`, `DropRecord` and `SeedNotInGraph`; stdlib dataclasses.
  - `KeptPath.path` uses the gold pruning-path format, so Tier 3 owns `EvidencePath` and wraps it.
  - `node_ids` hold graph keys, not Neo4j internal ids.
- **New `gnn/` files** (`relevance.py`, `train_relevance.py`, `explain.py`, `tests/`) are created
  at run time; existing `gnn/*.py` files are never edited.

**For later steps**
- **Step 4c (`llm-analysis-builder`):** read `ScoredSubgraph` from `subgraph/schemas.py`. It gives
  `node_ppr`, `node_relevance`, `node_hops` (per seed), `provenance.kept_paths` (gold path format),
  and `embeddings_path` (null in ppr mode: read Phase A's embeddings instead). Edges carry no
  evidence properties (`pmid`, `gdaScore`), so join them from `data/processed/`. Tier 2 ignores
  constraints; Tier 3 applies them. Build with the ranking `mask_edges` passed to `build(mask=…)`.
- **`llm-pipeline-builder`, when run:** T2 binds `prune.build()`; per-intent budgets are in
  `intent_config.json`. Once `relevance_model` is set, T2 loads the GNN and must be a G-class stage,
  but its BINDINGS currently treat a model-free T2 as class C. Gate prefix `subgraph-`.
- **Step 6 (`llm-build`):** subgraph-builder B ← gold-sets only (no model, no runtime); G ← B and D
  done. It can launch on a fresh checkout alongside readiness, offload-audit, gold-sets and
  runtime-setup, but it needs the venv for the export.

No gated job, model, install, download or server was run in this step.

## Status — 2026-12-07 — step 6: master orchestrator and index (could not proceed, second attempt)

**Stopped at the precondition check. This section is the only change. It is left uncommitted.**

- `ls .claude/skills/ | grep '^llm-'` lists **14** skills. Step 6 needs 15. The one missing is
  **`llm-analysis-builder`** (Tier 3, Phases D and H, step 4c). There is no directory for it,
  and no commit after `b000816` (step 4b).
- **Step 4c's session ended early, a third time.** Its job, "[C] Local LLM skills final [3/5]
  Step 4c Analysis builder skill", started at 03:16:57 UTC on 2026-12-08 (evening of 2026-12-07
  local time). Its last timeline entry, at 03:18:26, was "reading gold-set contracts before
  writing llm-analysis-builder". After that it was `stopped`, with no result line, no output and
  about 8k tokens used. This matches the two earlier step 4 sessions, which both ended before
  writing anything. Step 4a and 4b, run as separate sessions, did complete.
- `python3 scripts/check_llm_skills.py --expect-all` exits 1 with 3 errors:
  `llm-analysis-builder` and `llm-build` are missing, and so is
  `local-llm/docs/skills-index.md`. Without `--expect-all`, the 14 existing skills lint clean
  (0 errors, 0 warnings).
- As the step instructions say, this step did **not** write `llm-analysis-builder`. It did not
  write `llm-build`, the skills index or the `local-llm/README.md` section either. `llm-build`'s
  dependency graph and flattened waves must come from all fifteen `Preconditions` and Parallel
  Agent Plan sections. Tier 3 is also the node that D, H, G (subgraph-builder's G needs D),
  pipeline T3 binding and eval's t3 all depend on. Nothing was committed.

**What re-running needs**
1. Get `llm-analysis-builder` written and committed, linting clean with
   `python3 scripts/check_llm_skills.py --only llm-analysis-builder`. Step 4c is in
   `docs/prompts/local-llm-skills-final-2026-12-07-prompt.md` (`## Step 4c`). The chain has
   failed three times on a step 4 session that stops before writing, so step 4c may need to be
   written in an interactive session instead of by chain. The coordinator note says a builder
   still missing after this chain is "reported as not built". If the owner instead wants
   `llm-build` written over 14 skills, with Tier 3 marked "not built", that is a decision for
   the owner. This step's instructions forbid it.
2. Step 4c must meet the hand-offs already recorded:
   - consume `QueryPlan` (`intake/schemas.py`) and `ScoredSubgraph` (`subgraph/schemas.py`);
     own `EvidencePath`, wrapping `KeptPath`
   - apply constraints using `chembl_approved_drugs.csv` `natural_product`, `max_phase` and
     `withdrawn_flag`
   - join edge evidence (`pmid`, `gdaScore`) from `data/processed/`
   - honour `MANIFEST.json` `held_out_entities` and `mask_edges`
   - use the gold `analysis_result` dict shape
   - `--device cpu` / `n_jobs`
   - use the gate-name prefix `analysis-`
3. Then re-run this step 6 unchanged. The notes the earlier step 6 attempt recorded still apply,
   plus the step 4a and 4b orderings:
   - intake-builder ← gold-sets + runtime-setup + embedding-index name index
   - subgraph-builder B ← gold-sets only; subgraph-builder G ← B and D done

No gated job, model, install, download or server was run in this step.

## Status — 2026-12-07 — step 7: final verification

**Verdict: the feature is not complete and cannot be called working.** Fourteen of the sixteen skills exist,
lint clean and read as usable. `llm-analysis-builder` (step 4c) and `llm-build` (step 6) were never written,
and neither were `local-llm/docs/skills-index.md` and the "Skills" section of `local-llm/README.md`.
`python3 scripts/check_llm_skills.py --expect-all` exits 1 for that reason. This step did not write them: a
missing skill is larger than a small defect (step 7 rule), and `llm-build`'s dependency graph has to come from
all fifteen others.

**Command output (2026-12-07, branch `local-llm-subproject`)**
```
python3 scripts/check_llm_skills.py --expect-all
  ERROR llm-analysis-builder: expected skill is missing
  ERROR llm-build: expected skill is missing
  ERROR support: local-llm/docs/skills-index.md is missing
  checked 14 skill(s): 3 error(s), 0 warning(s)          exit=1
python3 scripts/check_llm_skills.py        (after this step's fixes)
  checked 14 skill(s): 0 error(s), 0 warning(s)          exit=0
python3 local-llm/tools/compute_lock.py selftest
  all checks passed: 17 checks, 19 s, largest footprint 0.31 GB (the deliberate 300 MB allocation)
python3 local-llm/tools/compute_lock.py probe
  total 24.0 GB, available 16.08 GB (memory_pressure), pressure 1 normal, swap 7.99 of 9.0 GB used,
  0 running jobs, admissible_need_gb_now 12.0. Largest: Virtualization VM 2.82 GB, Chrome 0.80 GB.
python3 local-llm/tools/compute_lock.py status
  free
grep -L 'C20' .claude/skills/llm-*/SKILL.md                      → nothing (all 14 cite C20)
grep -n 'compute_lock.py run' .claude/skills/llm-*/SKILL.md | grep -v -- '--need-gb'   → nothing
ls -d .claude/skills/llm-*/ | wc -l                              → 14 (expected 16)
git status --short (before edits)                                → M this plan doc; ?? docs/prompts/local-llm-skills-final-2026-12-07-prompt.md
git log --oneline -3                                             → b000816 subgraph-builder, 8bd241c intake-builder, 3f19576 plan note
```
`git diff --stat 5e3dbc3..HEAD` touches more than the expected list. The extra files are the owner's own commits,
not chain output: `a4c9884` (retinopathy paper under `data/reports/…/diabetic-retinopathy/…/export/paper/`,
`scripts/export_paper/`, `docs/todos/todo-retinopathy-paper-fixes.md`), `aa989cc` (repo-root `README.md`), and the
chain prompt files under `docs/prompts/`. Everything else is `.claude/skills/llm-*`, `local-llm/docs/`,
`local-llm/tools/`, `local-llm/data/.gitignore`, `scripts/check_llm_skills.py` and this plan doc, as expected.
`local-llm/README.md` is untouched, since the Skills section was never written.

**Checked by reading** (conventions doc, the gate, and every skill's Role, Preconditions, wave table, Serial
Compute and Guardrails; four sidekick agents did the path-existence audit, one group of three or four skills
each, launched in one message)
1. *Paths claimed to exist.* All four audits found no false "exists today" claim. Every absent path is another
   skill's output, and the Preconditions say "else /llm-…". Spot checks passed: `graph_node_index.csv` has 25,200
   nodes; `QUERY_PATTERNS` at line 148; `SYSTEM_PROMPT` at 303 and `USER_PROMPT_TEMPLATE` at 321; the line ranges
   `llm-expert-port` cites in `drug-discovery-pipeline` (97–116) and `disease-explorer` (31–142, 374–396); the
   expert skills' line counts.
2. *Ownership.* `QueryPlan` is owned by `llm-intake-builder`, `ScoredSubgraph` by `llm-subgraph-builder`, `Answer`
   by `llm-synthesis-builder`, and `RouterOutput`'s JSON shape by `llm-distill-dataset`. **`AnalysisResult` has no
   owning skill today**: `llm-synthesis-builder`, `llm-subgraph-builder`, `llm-eval`, `llm-pipeline-builder` and
   `llm-readiness` all name `/llm-analysis-builder` as the owner, so they fall back to the gold fixtures' dict
   shape. No two skills create the same file with different contracts.
3. *Dependency graph.* `llm-build` and the skills index do not exist, so there is nothing to compare. The fourteen
   Preconditions agree with each other and with the plan's graph, with two deliberate departures that the skills
   state: `llm-embedding-index` needs no runtime (it loads no Ollama model), and `llm-subgraph-builder` Phase B
   needs only gold sets.
4. *Producer/consumer formats.* Consistent for the gold sets and `MANIFEST.json` (`items`, `retired`,
   `test_split_keys`, `held_out_entities`, `mask_edges`), the registry key `peak_gb` (51 uses; the only other key is
   runtime-setup's `peak_measured_at_num_ctx`), `config/models.json`, dataset directories (`intake_router`,
   `synthesis_style`, `rubric_explain`, `relevance`), `name_index.jsonl`, `intent_config.json` and `calls.jsonl`.
5. *Commits, holdout, bare commands, installs.* No skill tells its reader to commit (the one `git add` hit is
   readiness's forbidden list). No skill reads `data/holdout/`, `processed-blinded-*` or `UNBLINDING*`. A scan of
   fenced blocks found no `ollama run|serve`, `mlx_lm` or trainer command outside the gate; the two `mlx_lm`
   hits are a version check and a `pgrep`. Every install or venv step asks first (C14).
5a. *Memory safety.* `compute_lock.py` was read against Design §4 and matches it: admission rules (a)–(d), the
   five watchdog conditions with process-group SIGTERM then SIGKILL, exit 75 and 99, `--on-exit` in a `finally`,
   ledger reclaim, the memory log, and no force flag. The self-test exercises each of them. In all 14 skills:
   every gate command has `--class`, `--need-gb` and `--timeout`; every Ollama gate command has `--on-exit`
   (scripted check, no exceptions); sizes climb smallest-first from `memory_log.jsonl`; a refusal or kill leads
   to one measured re-declaration or a report, never a retry loop or a bare run; each probes first and ends with
   `status` free, `ollama ps` empty and `pgrep` clean (the four no-model skills say "None" and still cite C20).
6. *Waves, templates, C9.* Every skill has written-out templates and the C9 keys. Thirteen have a wave of three
   or more parallel agents; `llm-expert-port` shows two in its table because the porters are written `×1–5`, and
   its default top-5 batch makes six.
7. *Project specificity.* All 14 use real files, node keys and measured counts.

**Fixed in this step** (both in the commit)
- `llm-expert-port`: the leave-nothing-behind `memory_log.jsonl` read was unguarded and would crash when the
  narrative step is skipped and no gated job ran. It now has `[ -f … ] &&`, as in `llm-pipeline-builder`. The
  other skills read the log only after a gated job, and a refusal is logged too.
- `llm-pipeline-builder`: T2 never accounted for a GNN. Once `subgraph/intent_config.json` sets `relevance_model`,
  `prune.build()` loads a model, and the skill would still have gated it as class C. T2 is now a model stage
  that takes the class `g` self-gate (the open item recorded at step 4b). The same edit tightened the `<D>`
  bullet to stay at the 450-line cap.

**Still wrong or open** (not fixed here)
1. **`llm-analysis-builder` is not written** (Tier 3, Phases D and H). Step 4c's session has ended early three
   times. It must meet the hand-offs recorded under steps 4a, 4b and 6 above, including owning `AnalysisResult`.
   Write it in an interactive session.
2. **`llm-build`, `local-llm/docs/skills-index.md` and the README "Skills" section are not written** (step 6).
   Run step 6 once item 1 is done, then re-run only the changed parts of this step. A rerun should also confirm
   the `--expect-all` exit.
3. **`llm-expert-port` has had no independent cold-read** (its step-5 reader was stopped by the API before it
   reported). Run one.
4. **Owner decision on C17:** `llm-gold-sets` deliberately reads
   `data/reports/disease-explorer/diabetic-retinopathy/2026-10-05/scoring/predictions-final.json`, for a
   `runnable_now: false` end-to-end reference. The path is not on the C17 list (`holdout/`, `processed-blinded-*`,
   `UNBLINDING*`) and is the pipeline's blind prediction, not a score, but the same run holds `score-final.json`
   and `BENCHMARK-RESULT.md`, and `llm-offload-audit` and `llm-distill-dataset` exclude the whole run. I did not
   open it, and left the exception in place. Dropping it from `goldlib.is_forbidden` and the Preconditions
   would make the three skills agree.
5. Nits, left alone: `llm-pipeline-builder` and `llm-subgraph-builder` sit at the 450-line cap; the conventions doc
   is 363 lines (target 200–350); C17 cites `…/diabetic-retinopathy/BENCHMARK-RESULT.md`, while the file is under
   `2026-10-05/`; C11 calls `local-llm/data/models/` an "existing convention", though it is absent on this
   checkout; `llm-expert-port`'s hard `ls offload-backlog.md` precondition fails until `/llm-offload-audit` runs
   (by design).
6. Nothing has been run end to end. No model, install, download or server was run in this step; the only gated
   jobs were the self-test's own, in a temporary ledger.

**One-line verdict per skill**
- `llm-readiness` (380): ready, read-only, no gated job; its "sixteen skills" count tolerates absent ones as `not written`.
- `llm-runtime-setup` (390): ready; every load gated, smallest first, one retry rule per exit code.
- `llm-offload-audit` (383): ready; document only; excludes the retinopathy run.
- `llm-gold-sets` (337): ready; one C17 decision pending (item 4).
- `llm-distill-dataset` (326): ready; leakage rules tie to `MANIFEST.json`; no model.
- `llm-embedding-index` (326): ready; needs a venv, and asks first.
- `llm-model-bakeoff` (383): ready; "does not fit" is a recorded result.
- `llm-finetune` (368): ready; c0 measures, later configs are projected, and export steps are capped at 12 GB.
- `llm-eval` (362): ready; evaluation never "reduces", it reports `not evaluated`.
- `llm-intake-builder` (449): ready (Tier 1).
- `llm-subgraph-builder` (450): ready (Tier 2, Phases B and G); G needs D, which needs the missing skill.
- `llm-synthesis-builder` (450): ready (Tier 4); uses the gold dict shape until `AnalysisResult` has an owner.
- `llm-pipeline-builder` (450): ready after the T2 fix; stub mode runs bare.
- `llm-expert-port` (386): ready after the log guard; never cold-read (item 3).
- `llm-analysis-builder`: **not built.** `llm-build`: **not built.**

**First command for the user:** `/llm-readiness`. It is read-only, runs no gated job and says which skill to run
next. In practice the order that works today is `/llm-readiness`, then `/llm-gold-sets` and
`/llm-offload-audit` (no venv needed), then `/llm-runtime-setup` once the user approves the installs.

## Status — 2026-12-07 — coordinator note: llm-analysis-builder left unbuilt

Written by the session supervising the chain, not by a step.

- `llm-analysis-builder` (Tier 3, Phases D and H) is **not built and will not be built by
  this chain**. Three separate sessions were each ended by a safety classifier before
  writing it, including one given that skill alone. It is left alone and reported.
- `llm-build`, `local-llm/docs/skills-index.md` and the README "Skills" section are being
  written from `docs/prompts/local-llm-skills-orchestrator-2026-12-07-prompt.md` on top of
  the fourteen skills that exist. `llm-build` treats the absent skill's phases as blocked.
- `python3 scripts/check_llm_skills.py --expect-all` is expected to keep reporting one
  error, the missing skill.

## Status — 2026-12-07 — step 6: master orchestrator and index

**Delivered**
- `.claude/skills/llm-build/SKILL.md` (447 lines): the master orchestrator, with modes `status`
  (the default), `next`, `phase <letter>`, `all` and `all chain`.
  - **Flattening (C7):** it launches each skill's own workers, filled from that skill's templates
    plus a short build-context addendum, packing whole skill-waves into messages of at most six agents.
  - **Gated queue:** one queue, smallest declared need first, one job at a time, and never during
    an agent wave. The build stops on the second refusal or kill.
  - **Ownership:** per-skill roots, a check for prefix collisions, cross-skill Forbidden lines, and
    shared files edited only at integration.
  - **Same-round table:** which skills may share a round, and why.
  - **Chain mode:** it writes a chain file through `/create-chain`, one step per skill, after asking
    every install question up front. It never launches the chain.
  - **Absent skills:** it lists `.claude/skills/llm-*/`, and any phase whose builder is absent is
    `BLOCKED — no builder skill`.
- `local-llm/docs/skills-index.md`: all sixteen skills in one table (`llm-analysis-builder` shown
  only as "not built"), the dependency graph, and a "where to start" path beginning with
  `/llm-build status`.
- `local-llm/README.md`: a "Skills" section only (11 added lines; no other line changed).

**Where the dependency graph follows the skills, not Design §3** (the skills win):
- `llm-embedding-index` needs gold-sets and venv packages, not runtime-setup. It loads no Ollama model.
- `llm-subgraph-builder` Phase B needs gold-sets and the venv, so it cannot run in the very first
  round as Design §3 suggested. G needs B and D done.
- `llm-synthesis-builder` needs gold-sets and a registry `synthesis` entry (provisional is enough).
  It builds on the gold fixtures' `analysis_result` shape, not on D.
- `llm-pipeline-builder` stub mode needs nothing. `pipe-e2e` needs C, D and E done.
- `llm-intake-builder` hard-needs the name index (`index only` is enough), as well as gold-sets and
  runtime-setup.
- `llm-finetune` and `llm-distill-dataset` are warranted only by a decision record with
  `meets_exit: false`, not by any bake-off.
- `llm-eval` needs gold-sets, the registry and at least one built tier.

**Blocked by the missing `llm-analysis-builder`:**
- D and H: `BLOCKED — no builder skill`.
- G: blocked (needs D).
- F: stays `in progress`, stub-proven only.
- I: can be built, but not finished.
- J: blocked.
- `llm-eval` runs no D, H, G or end-to-end evaluation.

**Fresh-checkout path:**
1. Round 0: readiness alone.
2. Round 1: gold-sets, offload-audit and runtime-setup.
3. Then, typically:
   - embedding-index, subgraph `classical` and bake-off
   - intake and synthesis (after distill and finetune where `meets_exit: false`)
   - pipeline and expert-port
   - eval.

**Cold read.** One fresh general-purpose agent, given only the skill path, reported what `next`
would launch on this checkout. Round 0 matched the six readiness probes and their owned files
exactly; round 1 matched the gold, offload and runtime waves. It found no blockers and seven
should-fix items, all fixed:
- A failed skill whose files exist no longer counts as `done`: there is a `failed` state.
- Skills whose own "When it fails" says the outputs still ship (subgraph B, offload-audit) may be
  continued past.
- Needs that wait on a user's yes are eligible and asked about, not `waiting` (the old rule deadlocked).
- Fix waves and between-wave steps are packed explicitly.
- The worker addendum now allows a skill's one reduced re-run.
- "Does not fit" now records a result instead of stopping the build. A skill's "stop the queue" is
  scoped to that skill.
- The build record's `state`, `returned` and `result` fields, which resuming needs, are now defined.

The nits were fixed too: the `<stem>` rules, foreign versus own `ollama stop`, the shared
`<date>-keyword-baseline/` directory, the plan-doc path, the bake-off scope, and re-applying the
D and H rows after readiness. One was not acted on: `general-purpose` stays the worker type, since
the user's sidekick rule concerns the session's own delegation, not skill workers.

**Verification**
- `python3 scripts/check_llm_skills.py`: 15 skills, 0 errors, 0 warnings, exit 0.
- `python3 scripts/check_llm_skills.py --expect-all`: exactly one error,
  `llm-analysis-builder: expected skill is missing`.
- No gated job was run, nothing was installed, and no model was loaded.

**Assumptions**
- A "round" (the skills built together) is distinct from a "wave" (one message, at most six agents).
  `next` runs one round.
- Readiness runs alone in round 0. It is a hard precondition of runtime-setup, and its memory
  verdict sizes later rounds.
- Chain mode applies when a plan has more than two rounds or more than four skill runs. A chain step
  is a full session, so it is not flattened.
- `local-llm/data/build/<stem>.json` is a new small JSON record. Whether to ignore it in git is left
  to the user.

**For step 7:**
- Re-run both linter checks.
- Optionally cold-read `llm-expert-port`, which never had one.
- Confirm that the index's agent counts still match the skills' tables if any skill changes.

## Status — 2026-12-07 — step 7: verification of the orchestrator

**Verdict: the orchestrator and the index are sound. The feature is not complete.** Fifteen of the sixteen
skills exist and lint clean. `llm-analysis-builder` (Tier 3, Phases D and H) is not built and was not
written in this step. `--expect-all` reports exactly that one error.

**Command output (2026-12-07, branch `local-llm-subproject`, before the three fixes below)**
```
python3 scripts/check_llm_skills.py
  checked 15 skill(s): 0 error(s), 0 warning(s)                      exit=0
python3 scripts/check_llm_skills.py --expect-all
  ERROR llm-analysis-builder: expected skill is missing
  checked 15 skill(s): 1 error(s), 0 warning(s)                      exit=1
python3 local-llm/tools/compute_lock.py selftest
  all checks passed (18/18 log lines; 19 s; largest footprint 0.31 GB, the deliberate 300 MB allocation)
python3 local-llm/tools/compute_lock.py status
  free   (probe: available 15.6 GB, pressure normal, swap used 7.97 GB, 0 declared running, admissible 12.0 GB)
grep -L 'C20' .claude/skills/llm-*/SKILL.md                          -> nothing
grep -n 'compute_lock.py run' .claude/skills/llm-*/SKILL.md | grep -v -- '--need-gb'   -> nothing
ls -d .claude/skills/llm-*/ | wc -l                                  -> 15
git status --short                                                   -> only the two untracked chain files under docs/prompts/
```
After the fixes the linter was re-run: 0 errors, 0 warnings, and `--expect-all` still exits 1 with the same
single error. `llm-build` is 448 lines (limit 450).

**Checked by reading** (`llm-build`, the index and the README section, against the fourteen other skills'
Preconditions and `agent-build-conventions.md`)
1. *Dependency graph vs Preconditions.* Every row for the other thirteen builders agrees with that skill's own
   Preconditions: hard needs, soft needs, scope names (`classical`, `index only`, `stub`, `top N`, `phase <X>`)
   and "done" files. The index table and graph agree with `llm-build`. Disagreements found:
   - **`llm-distill-dataset`:** `llm-build` and the index called a `meets_exit: false` record a hard need. The skill's
     own Preconditions have no such rule. It builds with gold-sets alone and only warns "speculative" if no decision
     record exists. This is a scheduling policy of `llm-build`, a sensible one. **Fixed by relabelling it** as
     build policy in both documents, so the graph no longer claims to come from the skill's Preconditions.
   - **`llm-eval`:** its Preconditions require `./venv`, which the `llm-build` row and the index row omitted.
     **Fixed** (both).
   - Not a disagreement, noted: `llm-subgraph-builder` lists `networkx` in its Preconditions as a PPR test oracle
     only, so it is not a hard need, and `llm-build` is right to leave it out.
2. *Absent skill.* Honest. Phases D and H are `BLOCKED — no builder skill`; the Guardrails forbid inventing,
   sketching or stubbing the missing skill or writing `local-llm/classical_ml/`. Downstream skills run only in the
   forms their own text allows: subgraph `classical` (its G scope needs B and D), pipeline `stub`/`auto` with T3 a
   stub and `pipe-e2e` never queued (the skill runs it only when C, D and E are done), eval `phase <X>` for built
   phases only (never D, H, G or end-to-end), expert-port with a local minimal rule where a tier module is absent
   (its own text says so), synthesis on the gold fixtures' dict shape. Confirmed against each skill's text.
3. *Memory safety (C20).* One queue, smallest declared need first, one job at a time, never during an agent wave;
   the gate command shape and both worked examples carry `--class`, `--need-gb`, `--timeout` and `--admit-timeout`
   (and `--on-exit` for Ollama); at most six agents per wave; a build-wide counter stops the build on the second
   gate exit 75 or 99, and at once for a swap, pressure or low-memory kill; the round ends with `status`,
   `ollama ps` and two `pgrep` checks. **One defect, fixed:** queue rule 1 probed memory only before waves "whose
   agents run gated C jobs". It now probes before every wave and between jobs, as the Design and C20.1 say.
4. *Flattening (C7).* Holds. `llm-build` launches each skill's workers itself (never `fork`, never an agent that
   runs a skill), packs whole skill-waves into messages of at most six, checks owned paths pairwise for collisions
   and prefix collisions, appends cross-skill Forbidden lines, keeps shared files for integration, and has a
   "Which skills may share a round" table. The table is consistent with the graph: every skill that hard-needs
   another is excluded from its round. The round-1 packing (6; 6; 3+3; 4+2; 1) matches the gold, offload and
   runtime wave sizes.
5. *Chain mode.* Writes `docs/prompts/llm-build-<date>-prompt.md` through `/create-chain`, asks every C14 question
   first, writes no step for an absent skill, and says "Do not launch it. Do not commit the chain file."
6. *Paths.* Everything `llm-build` and the index present as existing today exists: the conventions doc, the network
   plan, `compute_lock.py`, `check_llm_skills.py`, `graph_node_index.csv`, `local-llm/gnn/`, this plan doc, and
   every markdown link in the index and README section. Every other path missing today is another skill's output
   and is described as created by it (`build-status.md`, `offload-backlog.md`, `models.json`, `intake/`,
   `pipeline/`, `runtime/`, `subgraph/CARD.md`, and so on).
7. *README.* `git log -p -1 -- local-llm/README.md` (`52c97cd`) shows 11 added lines forming one "Skills" section
   and no other change.

**Fixed in this step** (three small wording defects, in `.claude/skills/llm-build/SKILL.md` and
`local-llm/docs/skills-index.md`): the probe-before-every-wave rule, the distill policy label, and the venv in the
eval rows. No other skill was changed.

**Assumptions**
- The distill relabel is the smaller fix. The alternative, dropping the `meets_exit` rule so `llm-build` builds
  datasets on a bare checkout, is a policy change for the owner; speculative datasets are what the rule avoids.
- "Probe before each wave" is read as every agent wave, including read-only ones (the probe is a few `sysctl` calls).
- The index's agent counts (largest wave / total) were spot-checked only for gold, offload and runtime, whose
  wave sizes sum correctly (10, 9 and 6). The other rows were not re-counted against each skill's table.

**Still open** (not fixed here)
1. **`llm-analysis-builder` is not built** (Tier 3, Phases D and H). It must own `AnalysisResult` and meet the
   hand-offs under steps 4a, 4b and the first step-6 attempt. Until it exists, D, H and G are blocked, F stays
   `in progress` on stubs, I cannot be finished and J is blocked.
2. `llm-expert-port` has had no independent cold-read.
3. The C17 owner decision about `predictions-final.json` in `llm-gold-sets` (step 7 item 4 of 2026-12-07) is unchanged.
4. Nothing has been run end to end. No model, install, download or server was run in this step; the only gated jobs
   were the self-test's own, in a temporary ledger. `local-llm/data/build/*.json` is a new file type, and whether
   to git-ignore it is the owner's call.

**First command for the owner:** `/llm-build status`. It is read-only, writes nothing, lists which skills exist,
shows the phase table with D and H blocked, and names the next round (on this checkout, `llm-readiness` alone).
