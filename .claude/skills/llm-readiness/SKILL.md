---
name: llm-readiness
description: Read-only go/no-go for every roadmap phase A–J of the local AI network — hardware, runtimes, a memory verdict from the compute gate, Python env, data, graph and built deliverables — written as a dated snapshot and a refreshed status ledger
when_to_use: First, before any other llm-* skill on a fresh checkout or in a new session; again after an install, a scrape or a builder finishes; or whenever you need to know the largest job the gate would admit right now
allowed-tools: Bash Read Edit Write Agent SendMessage
---

First, reread these files to ensure you have full context:
1. `CLAUDE.md` at the project root
2. This skill file
3. `local-llm/docs/agent-build-conventions.md`. C3, C4, C5, C7, C9, C11–C14, C17 and C20 matter most here
4. `local-llm/local-ai-network-plan.md` §8 (data readiness), §10 (roadmap phases A–J and their exit criteria), §11 (module layout)
5. `local-llm/README.md` "Phase A status"; `local-llm/docs/build-status.md` and the newest `local-llm/data/readiness/*.json`, if they exist

## Role

You are the **readiness orchestrator**. You answer one question, by measurement: *what can
be built on this machine now, what blocks the rest, and which `llm-*` skill comes next?*
Six read-only probe agents measure in parallel; you merge their parts into a dated snapshot,
derive the **memory verdict** and the per-phase READY/BLOCKED table, and refresh the
status ledger (C12).

This skill **changes nothing on the machine**: no install, no venv, no download, no server
started or stopped (Ollama, Neo4j), no model loaded, no process killed, and **no gated job**.
It reports what would fix a blocker and names the skill or the user decision (C14) that
would do it. It never reuses an old number. Every figure in the snapshot comes from a
command run in this session, and that command is recorded beside it.

**What was measured on 2026-12-02** (for the diff only, never as an answer): Apple M5, 10
cores (4 performance), 24 GB, 682 GB free disk; `python3` is 3.15.0 and there is no
`./venv`; Homebrew present; `ollama`, `llama-cli`/`llama-server` and MLX-LM absent; no
Neo4j Desktop directory under `~/Library/Application Support`. `local-llm/data/graph/`
holds only `graph_node_index.csv` (25,200 nodes: Gene 15,592, Drug 3,282, Indication
2,333, Therapeutic_Area 2,154, Compound 921, Protein 828, …). `graph_heterodata.pt` and
`local-llm/data/models/` are absent, because they are git-ignored and regenerable, so
Phase A is done on paper but its artefacts are not on this checkout.
`chembl_drug_indications.csv` was still the test run (80 lines with the header), and
`chembl_drug_mechanisms_backfill.csv` (2,215 lines) sat beside the 11-line test
`chembl_drug_mechanisms.csv`. `data/processed/chembl_imppat_compound_mapping.csv` (the
Drug↔Compound `SAME_AS` join written by `src/integration/chembl_imppat_mapper.py`) did not
exist, and neither did a PubChem descriptor file. Memory: the
morning probe showed about 9 GB available at pressure "warning" with 9.2 GB swap; a later
gate probe showed 15.4 GB, "normal", 9.7 GB swap. Memory moves by the hour; that is why
this skill exists.

Write `<date>` literally as today's date (shell variables do not persist between calls).
`<stem>` is `<date>`, or `<date>T<HHMM>` if `local-llm/data/readiness/<date>/` already
exists, so a second run on the same day never overwrites the first run's evidence. "Changes
nothing" has one harmless exception: `compute_lock.py probe` and `status` create the
git-ignored mutex directory `local-llm/data/.locks/.mutex/` for an instant.

## Preconditions

None beyond the foundation. This skill is first in the dependency graph.

```bash
git rev-parse --abbrev-ref HEAD && git rev-parse --short HEAD     # record both; a dirty tree is fine
ls local-llm/tools/compute_lock.py local-llm/docs/agent-build-conventions.md local-llm/local-ai-network-plan.md
python3 local-llm/tools/compute_lock.py probe                     # C20.1: before anything else
python3 local-llm/tools/compute_lock.py status                    # expect: free
ls local-llm/data/readiness/ 2>/dev/null                          # earlier snapshots, for the diff
```

- `compute_lock.py` missing: stop. The foundation is not there and nothing else is safe to run.
- `status` lists a running job: record it, do not touch it (another session may own it).
  An `ORPHANED` line: tell the user the `kill -TERM -<pgid>` command it prints; do not run it.
- Pressure `critical`: still run the probes (they are light). The verdict will carry
  `nothing_heavy: true`; list `largest_processes` and tell the user now.

## Parallel Agent Plan

`R` = `local-llm/data/readiness`. Every probe is read-only. The commands it runs are bare and
stay under ~1 GB (C3).

| Wave | Agent | Task | Owned files (all creates) | Class | Depends on |
|---|---|---|---|---|---|
| 0 | orchestrator | Probe + status; create `R/<stem>/`; fix the snapshot contract below | `R/<stem>/` | A | — |
| 1 | hardware + runtime probe | CPU, cores, disk, Homebrew; Ollama / llama.cpp / MLX-LM presence, versions, pulled models, recorded server settings | `R/<stem>/hardware.json` | A | 0 |
| 1 | memory probe | Gate probe and status, `ollama ps`, stray processes, measured peaks and gate refusals/kills, Neo4j heap and page cache; admissible size now | `R/<stem>/memory.json` | A | 0 |
| 1 | Python env probe | System python, `./venv`, package presence and versions without importing, one MPS check, alternative interpreters | `R/<stem>/python.json` | A | 0 |
| 1 | data probe | Plan §8 table re-measured with streaming row counts; full-ChEMBL flag; descriptors; `SAME_AS` join; name index | `R/<stem>/data.json` | A | 0 |
| 1 | graph probe | Neo4j reachable? GDS? read-only counts; else the CSV mirror and `local-llm/data/graph/` | `R/<stem>/graph.json` | A | 0 |
| 1 | phase probe | Which deliverables of phases A–J and which `llm-*` assets exist, with evidence paths | `R/<stem>/phases.json` | A | 0 |
| 2 | orchestrator | Merge; memory verdict; phase and skill tables; ledger | `R/<stem>.json`, `local-llm/docs/build-status.md` | A | 1 |

Wave 1 is six agents in **one message** (C3's maximum). No agent reads another's part. If one
fails or times out, its key becomes `{"unknown": "<why>"}` and the verdict says which
decisions that leaves open. Do not re-run the whole wave for it.

### Wave 0 contract (snapshot shape)

Each probe writes one JSON object to its part file. Every leaf value is a measurement, `null`
(absent), or the string `"unknown: <why>"`. Each part also has `"commands": [...]` (every
command run, verbatim) and `"measured_at"` (ISO time).

- `hardware`: `cpu`, `cores`, `perf_cores`, `memory_gb`, `macos`, `disk_free_gb`,
  `brew {path, version}`, `ollama {path, version, install_method: brew|app|other|null,
  server_running, models_pulled: [{tag, size_gb}], api_version}`, `llama_cpp {path, version}`,
  `mlx_lm_cli {path}`, `server_settings {doc: "local-llm/runtime/SERVER.md" exists?,
  launchctl: {OLLAMA_MAX_LOADED_MODELS, OLLAMA_NUM_PARALLEL, OLLAMA_KEEP_ALIVE,
  OLLAMA_CONTEXT_LENGTH: value|null}}`.
- `memory`: `probe` (the gate's probe JSON, verbatim), `gate_status` (lines), `ollama_ps`
  (`[]`, rows, `"not installed"` or `"server down"`), `stray_processes` [{pid, rss_gb,
  command}], `measured_peaks` {full job name → {peak_gb, ts, exit}} (the latest line per
  name that was not refused), `registry_peaks` {role → `peak_gb` from
  `local-llm/config/models.json`}, `refusals_kills`
  (last 14 days: {name, exit, reason, ts}), `neo4j {running, rss_gb, conf_path, heap_max,
  pagecache}`.
- `python`: `system {path, version}`, `venv {exists, path, version}`, `packages_interpreter`
  (the venv if it exists, else the system `python3`), `packages`
  {distribution → version|null} for `torch`, `torch-geometric`, `scikit-learn`, `rdkit`,
  `pydantic`, `rapidfuzz`, `mlx`, `mlx-lm`, `sentence-transformers`, `numpy`, `pandas`,
  `networkx`, `neo4j`; `mps` (true|false|`"not checked: <why>"`); `alt_interpreters`
  [{path, version}]; `requirements_pins` (from `requirements.txt`).
- `data`: `files` {path → {rows, plan_s8_rows, status}}. `status` is `missing`; `test-run`
  (a ChEMBL file under 100 rows); `thin` (under 50 % of `plan_s8_rows`); `ok`; or `null`
  where plan §8 gives no figure.
  `chembl_full_scrape` (bool), `pubchem_descriptors` ({path, rows}|null),
  `same_as` {mapping_file, rows, chembl_rows_with_inchi_key}, `name_index` ({path,
  rows}|null), `graph_node_index` {rows, by_label}.
- `graph`: `neo4j {bolt_7687_open, http_7474_open, queried: bool, node_count,
  relationship_count, gds_version}`, `csv_mirror {graph_node_index: bool,
  graph_heterodata_pt: bool}`, `predictions {path, rows}`.
- `phases`: `A`…`J` → {`deliverables` {path → bool}, `evidence` (path or null),
  `exit_recorded` (ledger text or null)}; `assets` {`gold_manifest`, `gold_tiers`,
  `baseline`, `registry_roles` {role → {model_tag, peak_gb, num_ctx}},
  `offload_backlog`, `embedding_index`, `datasets` [...], `decisions` [...],
  `runtime_client`, `server_doc`}; `skills_present` (the `llm-*` directories).

The merged `R/<stem>.json` (creates) is `{"date", "scope": "full" | "memory", "branch",
"git_rev", the six keys, "verdict": {"memory": {...}, "phases": {...}, "skills": {...}},
"diff_vs": "<previous snapshot or null>"}`. A `memory` run has only `memory` and
`verdict.memory`. Readers take the newest file **with `scope: "full"`** for everything but
memory. For memory they run a fresh probe, because a snapshot's memory reading is stale
within the hour.

`verdict.memory` is `{available_gb, pressure, swap_used_gb, admissible_need_gb,
model_class: "none" | "encoder" | "3-4B" | "7-8B" | "12-14B", nothing_heavy: bool,
fits_now, does_not_fit, to_raise_it}`. `nothing_heavy` is
`pressure == critical or admissible_need_gb < 3`. `/llm-runtime-setup` reads this bool.

## Agent Prompt Templates

Shared template (one per probe; fill the brackets):

```
You are the [PROBE] probe for the llm-readiness skill in the OSPF Ayurveda
knowledge-graph repo (branch local-llm-subproject; work in place, no worktrees).

Read first: CLAUDE.md; local-llm/docs/agent-build-conventions.md (C3, C4, C13, C14,
C17, C20); local-llm/local-ai-network-plan.md [PLAN SECTIONS]; the "Wave 0 contract"
of .claude/skills/llm-readiness/SKILL.md, key "[KEY]"; [EXTRA READING].

You MEASURE. You change nothing on this machine. Today is [DATE]. The orchestrator's
Wave 0 gate probe, for your use: [PROBE JSON].

Task: [TASK BLOCK]

Owned file, the only path you may write: local-llm/data/readiness/[STEM]/[KEY].json
Forbidden: data/holdout/, data/processed-blinded-*/, any file whose name contains
UNBLINDING, data/reports/disease-explorer/diabetic-retinopathy/; any write elsewhere;
git add/commit/stash/checkout/reset; brew, pip, venv creation, any install or download;
starting, stopping or restarting Ollama, Neo4j or any server; loading a model; killing
or renicing any process; Cypher that writes; scripts/cypher_scripts/.
Every command must be read-only and hold under ~1 GB (class A, bare). If you think you
need one that would load a model or hold more, do not run it: put the full gate command
in g_jobs_requested, marked "report only".
Never guess: write "unknown: <why>" and move on. Record every command in "commands" as
you typed it, with environment variables unexpanded. Never print, echo or record a
secret's value (NEO4J_PASSWORD, any API key).

Checks (class A, bare): python3 -m json.tool local-llm/data/readiness/[STEM]/[KEY].json

End with exactly one JSON object:
{"agent": "[PROBE] probe", "files_written": [], "checks_run": [{"cmd": "", "exit": 0,
 "summary": ""}], "g_jobs_requested": [], "assumptions": [], "open_issues": [],
 "findings": ["<at most 8 one-line headline facts>"]}
```

Task blocks (`[PLAN SECTIONS]` in brackets after each name):

- **hardware + runtime** (§10, §12): `sysctl -n machdep.cpu.brand_string hw.ncpu
  hw.perflevel0.logicalcpu hw.memsize`, `sw_vers -productVersion`, `df -h .`. Then
  `command -v brew ollama llama-cli llama-server mlx_lm.generate`, `brew --version`,
  `brew list --versions ollama llama.cpp`, and `ls -d /Applications/Ollama.app`, which
  decides `install_method`. If `ollama` exists: `ollama --version` (it reports a missing
  server without starting one). Test the API with `curl -s -m 2 http://127.0.0.1:11434/api/version`.
  If it answers, run `ollama list`. If not, read pulled models from
  `ls ~/.ollama/models/manifests/registry.ollama.ai/library/*/` and size them with
  `du -sh ~/.ollama/models/blobs`. **Do not start the server to find out.** Run
  `launchctl getenv` for each of the four variables. Check that
  `local-llm/runtime/SERVER.md` exists. If it does, read it: it is `/llm-runtime-setup`'s
  record of how the server is meant to start.
- **memory** (§12): run `python3 local-llm/tools/compute_lock.py probe` and `status`,
  `sysctl -n kern.memorystatus_vm_pressure_level`, `sysctl vm.swapusage` and
  `memory_pressure | tail -1` (a cross-check of the gate's reading). If the API answers,
  run `ollama ps`. Find stray processes with
  `pgrep -fl 'local-llm/|ollama runner|llama-server|mlx'`, then `ps -o rss= -p <pid>`
  for each. From `local-llm/data/runtime/memory_log.jsonl`, if it exists, read the
  latest non-refused `peak_gb` per **full job name** (e.g. `rt-smoke-intake-<slug>`;
  a prefix alone mixes intake and synthesis models), and every line in the last 14 days
  with `exit` 75 or 99 and its `refused_reason`/`kill_reason`. Copy each role's `peak_gb`
  from `local-llm/config/models.json`, if it exists (`/llm-runtime-setup` creates it), into
  `registry_peaks`. Read the log line by line (C20.6). Neo4j: run
  `pgrep -fl neo4j`, sum its RSS, then
  `find "$HOME/Library/Application Support" "$HOME/.Neo4jDesktop" "$HOME/.Neo4jDesktop2" -maxdepth 8 -name neo4j.conf 2>/dev/null`.
  Read `server.memory.heap.max_size` and `server.memory.pagecache.size` (5.x), or the
  `dbms.memory.*` equivalents (4.x). Neo4j's heap and page cache count against the budget (C20.8).
- **Python env** (§5 deliverables, §12 "Apple Silicon and PyG"): find the system
  `python3` and its version. Find `./venv/bin/python` and its version. Check every
  package in the contract **without importing it**:
  `<python> -c "import importlib.util as u, importlib.metadata as m; …find_spec(<module>)…; m.version(<dist>)"`.
  Module names are `torch`, `torch_geometric`, `sklearn`, `rdkit`, `pydantic`,
  `rapidfuzz`, `mlx`, `mlx_lm`, `sentence_transformers`, `numpy`, `pandas`, `networkx`,
  `neo4j`. Check them with `packages_interpreter`. MPS: **only** if torch is present and
  the Wave 0 probe in this prompt shows pressure `normal` and `available_gb` ≥ 3, run one
  process,
  `./venv/bin/python -c "import torch; print(torch.backends.mps.is_available())"` (about
  0.5 GB, then it exits). Otherwise record `"not checked: <why>"`. List
  `/opt/homebrew/bin/python3.1[0-9]` with versions (`python3.14` was present on
  2026-12-02; the glob skips the `-config` scripts). Note in `open_issues` whether the
  `requirements.txt` pins (`torch==2.14.0`, `torch-geometric==2.8.0.post1`,
  `rdkit==2026.09.1`, …) are likely to need an older interpreter than 3.15.
  `/llm-runtime-setup` verifies that; you do not.
- **data** (§8, §5 "label problem"): count rows with `csv.reader`, streaming, never
  loading a whole file. Some §8 figures are stale (measured 2026-12-02:
  `chembl_drug_metabolism.csv` 1,433 rows, not 10,000; DisGeNET biomarkers 131 and genvars
  82): use the measured figure as the reference for those, so they are not marked `thin`. Count `data/processed/chembl_approved_drugs.csv`,
  `chembl_drug_indications.csv`, `chembl_drug_mechanisms.csv`,
  `chembl_drug_mechanisms_backfill.csv`, `chembl_drug_targets.csv`,
  `chembl_drug_warnings.csv`, `chembl_drug_metabolism.csv`,
  `disgenet__OM_biomarkers.csv`, `disgenet__OM_genvars.csv`, `disgenet__OM_altexps.csv`,
  `drugbank_drug_targets.csv`, `ttd_drug_target_genes.csv`,
  `pubchem_phytochem_target_interactions.csv`, `phytochem_imppatid_pubchem_id_url.csv` and
  `medicinal_plants_with_uses.csv`. Put the plan §8 figure beside each.
  `chembl_full_scrape` is true when indications ≥ 2,000 rows. Look for descriptors:
  `ls data/processed/*descriptor* src/scrapers/pubchem/descriptors.py`.
  `same_as`: count rows of `data/processed/chembl_imppat_compound_mapping.csv` if it
  exists, and `chembl_approved_drugs.csv` rows with a non-empty `inchi_key`. Name index:
  `local-llm/data/embeddings/name_index.jsonl` (from `/llm-embedding-index`). Count
  `local-llm/data/graph/graph_node_index.csv` rows by `label`.
- **graph** (§4a, §8): `nc -z -G 2 127.0.0.1 7687` and `7474`. Only if 7474 is open
  **and** `NEO4J_PASSWORD` is set, run **read-only** statements (record the command with
  `$NEO4J_PASSWORD` unexpanded) through the HTTP API
  (`curl -s -m 10 -u "neo4j:$NEO4J_PASSWORD" -H 'Content-Type: application/json'
  http://127.0.0.1:7474/db/neo4j/tx/commit -d '{"statements":[…]}'`). The statements are
  `MATCH (n) RETURN count(n)`, `MATCH ()-[r]->() RETURN count(r)` and
  `RETURN gds.version()` (an error means no GDS). Otherwise `queried: false`. Check
  `local-llm/data/graph/graph_node_index.csv` and `graph_heterodata.pt`, and count rows
  of `local-llm/data/predictions/gnn_predicted_targets.csv`. Without Neo4j the CSV mirror
  (`CsvSource` in `local-llm/gnn/export_graph.py`) with NetworkX is the PPR route (§4a).
- **phase** (§10, §11): for each phase, `ls` the deliverables in the merge table below
  (Integration and Verification). Look for `model_card.json` under
  `local-llm/data/models/*/*/`, `local-llm/eval/gold/MANIFEST.json` and each
  `gold_card.json`, `local-llm/eval/baselines/keyword_router.py`,
  `local-llm/config/models.json` (the roles with `model_tag`, `peak_gb` and `num_ctx`),
  `local-llm/docs/offload-backlog.md`, `local-llm/data/embeddings/`,
  `local-llm/data/datasets/*/*/dataset_card.json`, `local-llm/docs/decisions/`,
  `local-llm/runtime/client.py` and `SERVER.md`. Copy any exit-criterion result recorded
  in `local-llm/docs/build-status.md`. Use `ls -d .claude/skills/llm-*/` for the skill list.

## Serial Compute

**None — this skill runs no gated jobs.** It loads no model and holds nothing heavy. C20
still governs it:

1. **Probe first (C20.1).** The gate probe in Preconditions runs before Wave 1, and the
   memory probe runs it again. If pressure is critical, the probes still run (each is under
   a few MB, except the one MPS check, which is skipped below 3 GB).
2. **No job may start here (C20.2, C20.8).** A probe that needs a model load or a server
   start puts it in `g_jobs_requested`, marked "report only". You pass it on as a recommendation and never run it.
   Bare torch import is the only process over 100 MB, and it is single, short and
   conditional.
3. **Leave nothing behind (C20.9).** End with:

```bash
python3 local-llm/tools/compute_lock.py status     # expect: free (or the jobs that were running before you started)
pgrep -fl 'local-llm/'                             # expect: nothing this skill started
command -v ollama && ollama ps                     # unchanged from the memory probe; this skill loaded nothing
```

If `ollama ps` lists a model that the memory probe also saw, report it. Unloading it
(`ollama stop <model>`) is the user's call or the next skill's Preconditions step, not this one's.

## Integration and Verification

After Wave 1 returns:

1. `python3 -m json.tool` each part; a missing or invalid part becomes `{"unknown": …}`.
2. **Memory verdict** (the `verdict.memory` shape in the contract). Start from the memory
   part's `probe.admissible_need_gb_now`. The
   gate computes it as min(12, 16 − declared running, available − 2 − reserved), so the
   verdict and the gate cannot disagree. Map it to `model_class`. Use measured peaks where
   they exist (registry `peak_gb` first, then `measured_peaks` for the same role and
   model), else the C13 first estimates: ≥ 11 → `12-14B`; ≥ 7 → `7-8B`; ≥ 3 → `3-4B` at
   `num_ctx` 4096; ≥ 2 → `encoder`; < 2 → `none`. Add 1 GB for synthesis at 8192 context.
   `to_raise_it` lists the largest processes from `largest_processes` with their GB,
   except `kernel_task`, `WindowServer`, `launchd` and other `/System/`, `com.apple.*`
   daemons. Keep the user's own apps, including `com.apple.Virtualization.VirtualMachine`
   (2.7 GB on 2026-12-02), and add Neo4j if it is running. Say "ask the user"; never
   suggest killing.
3. **Phase table.** Apply these rules to the probe parts. States, lowercase, the same as
   the ledger's: `done` (an exit-criterion pass is recorded in the ledger), `in progress`
   (deliverables without that pass), `ready`, `blocked`, `external`. "X done" below means
   X's state is `done`, not merely that its files exist. Paths are under `local-llm/`.

| Phase | Deliverables to `ls` | `ready` when (else `blocked` by the first missing item) | Next |
|---|---|---|---|
| A GNN foundation | `gnn/train_link_prediction.py`, `data/models/link_prediction/*/model_card.json`, `…/embeddings.pt` | done 2026-09-14 (README). If `embeddings.pt` is absent and D or G is next, re-running needs a venv with torch + PyG | the owner runs `local-llm/gnn/` scripts |
| B Classical pruning | `subgraph/expand.py`, `subgraph/prune.py` | graph node index or Neo4j; networkx in the venv | `/llm-subgraph-builder` |
| C Intake | `intake/router.py`, `intake/linker.py` | gold manifest; registry `intake`; Ollama present; name index | `/llm-gold-sets` → `/llm-runtime-setup` → `/llm-model-bakeoff` → `/llm-embedding-index` → `/llm-intake-builder` |
| D Ranker | `classical_ml/features.py`, `classical_ml/rank.py`, `data/models/<task>/*/model_card.json` where `<task>` is not `link_prediction` (that card is Phase A's) | A's `embeddings.pt` on disk; B done; `chembl_full_scrape`; PubChem descriptors; scikit-learn in the venv | `/llm-analysis-builder` (plan §12 fallback: rule-based, "unsupervised" caveat) |
| E Synthesis + verify | `synthesis/generate.py`, `synthesis/verify.py` | gold synthesis fixtures; registry `synthesis`; `peak_gb` ≤ `admissible_need_gb` (plan dependency on D is for real inputs, not to build) | `/llm-synthesis-builder` |
| F Orchestrator | `pipeline/cli.py`, `pipeline/answer.py`, `pipeline/session.py` | C, D, E done | `/llm-pipeline-builder` |
| G GNN relevance | `gnn/train_relevance.py`, `gnn/explain.py` | A's artefacts on disk; B and D done | `/llm-subgraph-builder` |
| H Other Tier 3 | `classical_ml/classify.py`, `cluster.py`, `compare.py`, `safety.py` | D done | `/llm-analysis-builder` |
| I API | `pipeline/api.py` | F done | `/llm-pipeline-builder` |
| J Expert review | none (a ledger entry with rubric scores) | E, F done; then `external` | the owner |

4. **Skill table** (`verdict.skills`): for each of the sixteen skills, `runnable`,
   `blocked_by: [...]` from its own Preconditions, or `"not written"` if its `SKILL.md`
   does not exist yet. Runnable with nothing installed: `/llm-offload-audit` and
   `/llm-gold-sets`. `/llm-distill-dataset` needs `/llm-gold-sets` first.
   `/llm-runtime-setup` is runnable once the user says yes to installs.
5. **Diff** against the previous snapshot: what changed, and what got worse (available
   memory, swap, a model left loaded).
6. Write `R/<stem>.json`. Check it with `python3 -m json.tool`.
7. **Ledger (C12, shared, C5).** Create `local-llm/docs/build-status.md` with the C12 table if
   it is missing. Seed A with "done | 2026-09-14 |
   local-llm/README.md#phase-a-status-2026-09-14 | beats shortest-path (MRR 0.232 vs 0.030);
   ties degree". The conventions doc's C12 example has the anchor without the date, which
   does not resolve. Then:
   - **Never change a row whose State is `done`.**
   - On other rows, set State from the phase table, and change Date only when State changes.
   - Never overwrite an Evidence or Exit-criterion cell a builder or `/llm-eval` wrote.
   - Append `### <date> — llm-readiness`.

**Exit criterion:** all six keys are measured or explicitly unknown; the memory verdict
names a number and a model class; every phase has a state and a next step; the ledger is
updated. If a probe failed, the snapshot still ships, and says which decision it leaves
open.

## Local-Only Proof

Does not apply: the output is a snapshot document, not a slice. The probes make no remote
call. The only network traffic is to `127.0.0.1` (the Ollama API on 11434, Neo4j on
7474/7687). Record "no remote call" in the ledger entry. C16 status per slice is read from
the ledger and reported as found.

## Outputs

- `local-llm/data/readiness/<stem>/` (creates): the six part files.
- `local-llm/data/readiness/<stem>.json` (creates): the merged snapshot. `/llm-runtime-setup`
  reads it in Preconditions and Wave 0; `/llm-build` (`docs/todos/todo-local-llm-skills.md` Design §3) is meant to read it.
  Other skills read the ledger. `local-llm/data/readiness/` is not git-ignored. The snapshots are small,
  so tell the user they may stage them or add the directory to `.gitignore`. Their call.
- `local-llm/docs/build-status.md` (creates or updates): state columns and a log entry with
  the memory verdict, available GB, pressure, swap, any gate refusal or kill seen in the
  log, and "no gated job run".
- Tell the user, in this order:
  1. **The memory verdict:** one line with the number, the model class that fits now, and
     what to close to raise it.
  2. The phase table, as a box-drawn table (`CLAUDE.md` output rule).
  3. Blockers that need **their** decision: installs with sizes (C14), the full ChEMBL
     scrape (8–12 h, plan §8), starting Neo4j.
  4. The one skill to run next.
  5. The files ready to stage (C19).

## Guardrails

- Measure; never fix. No install, venv, download, server start or stop, model load,
  process kill or Cypher write (C14, C20.8). Phase A's absent artefacts are reported, not rebuilt.
- No gated job; nothing over ~1 GB runs bare; the one torch import is conditional (C3, C20).
- Never read `data/holdout/`, `data/processed-blinded-*/`, `UNBLINDING*` files or the
  diabetic-retinopathy benchmark report (C17). The data probe counts rows in
  `data/processed/`; it does not mine content.
- Never present a remembered number as measured. "unknown: <why>" beats a plausible guess.
- Skills do not commit (C19).

Use the text that follows this command as the scope of this run — "full" (default), "memory only" (Preconditions probe, memory probe, verdict; no other agents; `scope: "memory"`), or the phases or skills you want a go/no-go for (all six probes still run, since they are cheap; the report shows only those rows):
