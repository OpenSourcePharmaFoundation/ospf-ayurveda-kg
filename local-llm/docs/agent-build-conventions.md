# Agent build conventions for the `llm-*` skills

_Created 2026-12-02 · source: `docs/todos/todo-local-llm-skills.md`, Design §1_

Every `.claude/skills/llm-*/SKILL.md` tells its reader to read this file first. The rules
are numbered **C1–C19** so a skill can cite them ("owned files per C5") instead of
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
| **A — agent-parallel** | Reading, writing code/docs/datasets, reviewing | Fan out freely; launch all agents of a wave in **one message** so they run concurrently. Practical ceiling ~8 per wave. |
| **C — CPU-parallel** | scikit-learn training, feature builds, PPR, unit tests, RDKit | Up to 4 at once (4 performance cores on the M5). |
| **G — GPU-serial** | Anything that loads a model into unified memory: Ollama inference, MLX fine-tuning, GNN training on MPS, embedding encoding | **One at a time, machine-wide**, through the compute lock (C4). |

A wave is a set of agents launched together. Wave N+1 starts only when every agent of wave
N has returned (or been abandoned with the reason recorded).

## C4. The compute lock

G-class commands are run as:

```bash
python3 local-llm/tools/compute_lock.py run --name <job> -- <command…>
# e.g.
python3 local-llm/tools/compute_lock.py run --name gnn-relevance-train -- \
    ./venv/bin/python local-llm/gnn/train_relevance.py --epochs 200
```

The wrapper blocks until the lock is free, so concurrent sessions and agents queue instead
of exhausting unified memory. `--timeout <seconds>` gives up waiting (exit 75) instead of
blocking forever. `python3 local-llm/tools/compute_lock.py status` shows who holds it.

Agents may *prepare* G-class commands and either run them through the wrapper or hand them
back in `g_jobs_requested` (C9) for the orchestrator to run. **Nothing G-class is ever run
bare**, including a "quick" one-prompt `ollama run` smoke test.

The lock tool is stdlib-only and runs with the system `python3`; it does not need the venv.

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
| `data/.locks/` | Compute lock (git-ignored) |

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
| A GNN foundation | done | 2026-09-14 | local-llm/README.md#phase-a-status | beats shortest-path (MRR 0.232 vs 0.030); ties degree |
| B Classical pruning | not started | | | |
```

Below the table, an append-only log: every skill appends a dated entry when it finishes
(`### 2026-12-03 — llm-readiness` + 3–6 lines). `llm-readiness` and `llm-build` read it.
Only the orchestrating session edits it (C5).

## C13. Memory budget

The machine (measured 2026-12-02): Apple M5, 10 cores (4 performance), **24 GB unified
memory**, ~680 GB free disk. **Re-measure before relying on it**
(`sysctl -n hw.memsize hw.perflevel0.physicalcpu`, `df -h .`).

- Leave ≥ 8 GB for macOS, Neo4j and Python → ~16 GB for models.
- Rough 4-bit sizes: 3–4B model 2–3 GB; 7–8B 5–6 GB; 12–14B 8–10 GB; sentence encoder
  < 1 GB.
- LoRA fine-tuning: 3–4B comfortable; 7–8B feasible at 4-bit with a small batch; 12B+ not
  advised.
- **Never hold two synthesis-size models at once.** An intake model (≤ 3 GB) may stay
  loaded beside one synthesis model.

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
- A wave plan row: `| 1 | linker | write linker.py | local-llm/intake/linker.py | A | Wave 0 |`.
