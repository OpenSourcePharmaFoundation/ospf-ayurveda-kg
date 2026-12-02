# Claude Code skills for building the local LLM stack

**Created** 2026-12-02
**Branch** `local-llm-subproject` (work directly on it; **no worktrees** — `CLAUDE.md` forbids them)
**Chain file** `docs/prompts/local-llm-skills-2026-12-02-prompt.md`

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
  `local-llm/tools/compute_lock.py` (serialises model-loading jobs) and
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
| **A — agent-parallel** | Reading, writing code/docs/datasets, reviewing | Fan out freely; launch all agents of a wave in **one message** so they run concurrently. Practical ceiling ~8 per wave. |
| **C — CPU-parallel** | scikit-learn training, feature builds, PPR, unit tests, RDKit | Up to 4 at once (4 performance cores). |
| **G — GPU-serial** | Anything that loads a model into unified memory: Ollama inference, MLX fine-tuning, GNN training on MPS, embedding encoding | **One at a time, machine-wide**, through the compute lock. |

**C4. The compute lock.** G-class commands are run as
`python3 local-llm/tools/compute_lock.py run --name <job> -- <command…>`. The wrapper
blocks until the lock is free, so concurrent sessions and agents queue instead of
exhausting memory. Agents may *prepare* G-class commands and either run them through the
wrapper or hand them back in `g_jobs_requested` for the orchestrator to run. Nothing
G-class is ever run bare.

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

**C13. Memory budget (24 GB, re-measure before relying on it).** Leave ≥ 8 GB for macOS,
Neo4j and Python. Rough 4-bit sizes: 3–4B model 2–3 GB; 7–8B 5–6 GB; 12–14B 8–10 GB;
sentence encoder < 1 GB. LoRA fine-tuning: 3–4B comfortable; 7–8B feasible at 4-bit with a
small batch; 12B+ not advised. Never hold two synthesis-size models at once.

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
6. `## Serial Compute` — every G-class job, the lock command that runs it, expected
   duration and peak memory; or "None — this skill runs no models."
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
(memory, cores, disk, Ollama / MLX-LM / llama.cpp presence and versions, models already
pulled); **Python env probe** (venv, importability of torch, torch_geometric, sklearn,
rdkit, pydantic, rapidfuzz, mlx_lm, sentence_transformers, MPS availability); **data
probe** (the plan §8 table re-measured: row counts of ChEMBL mechanisms / targets /
indications, PubChem descriptor coverage, `SAME_AS` coverage, name index); **graph probe**
(Neo4j reachable? GDS? else the CSV mirror and `local-llm/data/graph/`); **phase probe**
(which deliverables of phases A–J exist, with model cards, gold sets, registry).
Output: `local-llm/data/readiness/<date>.json`, a READY / BLOCKED-by table per phase with
the skill to run next, and a refreshed `build-status.md`. Installs nothing.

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
Serial (G, orchestrator): install; pull models one at a time; smoke each; measure tokens/s
and peak memory; offline check (C16); write `config/models.json`.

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
Serial (G): encode with each candidate, one at a time; recall@1/@5 and latency.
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
Serial (G): the grid, one model at a time (pull → run → optionally remove).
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
Serial (G): training runs queued through the lock, one at a time, with loss curve and
peak memory logged.
Wave 3 (class A): **analysts** compare against base model + best prompt on the *test* gold
(never trained on), check overfitting, write the model card. Register only if it wins.

**`llm-eval`** — *Run every tier's evaluation and the end-to-end comparison against the
remote pipeline; track regressions.*
Wave 1 (parallel): one **tier runner** per tier — Tier 2 pruning recall, Tier 3 ranking
and linker evals run concurrently (class C); Tier 1 and Tier 4 runners prepare G jobs; an
**end-to-end runner** prepares the comparison against archived `disease-explorer` reports;
a **cost accountant** computes local wall-clock per tier against the remote run's cost.
Serial (G): Tier 1, Tier 4 and end-to-end runs.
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
Serial (G): GNN training.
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
Training is class C. Exit: known disease drugs in the top 20 on held-out data, each model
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
Serial (G): end-to-end smoke.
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
skill's integration step, queues all G jobs through the lock, and updates the ledger.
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

**`local-llm/tools/compute_lock.py`** — stdlib only, runnable with the system `python3`.
- `run --name <job> [--timeout <seconds>] -- <command…>`: wait for the lock, run the
  command, release, exit with the command's exit code.
- `status`: print the holder (name, pid, started) or "free".
- `selftest`: start two short jobs concurrently and assert their run intervals do not
  overlap.
- Lock is an atomically created directory `local-llm/data/.locks/compute.lock/` holding
  `holder.json`; a lock whose pid is dead is reclaimed. Add `.locks/` to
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
- `local-llm/tools/compute_lock.py`, and `.locks/` added to `local-llm/data/.gitignore`
- `scripts/check_llm_skills.py` (Design §4)
- Skills `llm-readiness`, `llm-runtime-setup`, `llm-offload-audit`

Checks:
```bash
python3 local-llm/tools/compute_lock.py selftest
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
- no skill tells its reader to commit, to read holdout data, to run a G-class job without
  the lock, or to install without asking;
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
- **A rerun.** Each step first checks what already exists (`git log`, the status sections
  below, `ls .claude/skills/`) and continues from there.

---

## Status
