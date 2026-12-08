---
name: llm-subgraph-builder
description: Build Tier 2 — a linked QueryPlan becomes a budgeted ScoredSubgraph. Classical stage first (per-intent k-hop expansion + Personalized PageRank, then plan §4c pruning rules 1–5 with every drop traced; roadmap Phase B), then the learned stage (a GNN node-relevance head reusing gnn/model.py, plus an explainer; roadmap Phase G), each measured on the pruning gold against PPR-only
when_to_use: For Phase B as soon as the gold sets exist (it needs no language model, so it can run first on a fresh checkout); for Phase G once B and D are done in the ledger; again when llm-eval triages "bad subgraph" to this skill, after the graph export or data/processed changes, or when a new intent needs an expansion pattern
allowed-tools: Bash Read Edit Write Agent SendMessage
---

First, reread these files to ensure you have full context:
1. `CLAUDE.md` at the project root
2. This skill file
3. `local-llm/docs/agent-build-conventions.md`. C1, C2, C4–C6, C8–C11, C16–C18 and C20 matter most here
4. `local-llm/local-ai-network-plan.md` §2 (`ScoredSubgraph`), §4 (4a expansion, 4b relevance, 4c rules 1–5), §8 (GDS, `SAME_AS`), §9 (Tier 2 rows), §10 (Phases B, G), §11, §12 ("Hub nodes")
5. `docs/notes/local-llm-implementation-plan.md` lines 102–170: the Cypher paths that become expansion patterns (plan §13)
6. `local-llm/README.md` "Phase A status" and `local-llm/gnn/` (`export_graph.py`, `schema.py`, `model.py`, `evaluate.py`, `train_link_prediction.py`, `predict.py`): reused, never edited
7. From `/llm-gold-sets`: `local-llm/eval/gold/CONTRACT.md` (pruning and ranking shapes), `goldlib.py`, `MANIFEST.json`
8. What calls this slice: the t2-runner block and Phase B/G rows of `.claude/skills/llm-eval/SKILL.md`; the Bindings, keys (`k2`, `v2`) and run-time memory rules of `.claude/skills/llm-pipeline-builder/SKILL.md`; `local-llm/intake/CONTRACT.md` (`QueryPlan`) if it exists

## Role

You are the **subgraph-tier orchestrator**. You deliver `local-llm/subgraph/` (creates; plan §4's
`src/subgraph/`, moved by the 2026-09-14 path decision, plan §11; run by path) and three new files in
`local-llm/gnn/`. Agents write code, tests and reviews; **you** run every gated job. No language model
is involved (C2 rungs 1, 3). `S` = `local-llm/subgraph`, `E` = `local-llm/data/eval/<date>-subgraph-build`,
`L` = `local-llm/data/datasets/relevance/<date>`, `M<n>` = `local-llm/data/models/relevance/<date>-c<n>`
(all create; `M` git-ignored). Write today's date for `<date>` (shell variables do not persist).

| File (creates) | Does | Phase |
|---|---|---|
| `S/export_edges.py` | Runs `gnn/export_graph.py`'s `CsvSource` → `local-llm/data/graph/graph_t2_{edges.csv,node_index.csv,heterodata.pt,meta.json}` | B |
| `S/graph.py`, `S/ppr.py`, `S/expand.py` | Stdlib edge-list loader and masks; Personalized PageRank; per-intent k-hop region | B |
| `S/prune.py`, `S/predicted.py` | Rules 1–5, edge cap, `PREDICTED_TARGETS`; `build()` is the stage entry point | B |
| `S/evaluate.py` | Path recall on the pruning gold, budget sweep, lost-path reasons | B, G |
| `S/relevance_labels.py` | Node-relevance labels from masked treatment paths (stdlib) | G |
| `gnn/relevance.py`, `gnn/train_relevance.py`, `gnn/explain.py` | Relevance head on `model.py`'s encoder; training; edge-mask explanations | G |

**Who owns which class.** `S/schemas.py` owns `ScoredSubgraph`, `PruningTrace`, `PredictedEdge`,
`Region`, `KeptPath`, `DropRecord` and the `SeedNotInGraph` error. It defines no `QueryPlan`
(`local-llm/intake/schemas.py`) and no `EvidencePath`, `Candidate`, `AnalysisResult` or `ModelCard`
(`local-llm/classical_ml/schemas.py`, `/llm-analysis-builder`). `KeptPath.path` uses the gold pruning-path
format (alternating `{label, node_key}` and `{rel, dir}`), which Tier 3 wraps into `EvidencePath`.
Stdlib dataclasses with `from_dict()`/`to_dict()`, as `intake/`, `synthesis/`, `pipeline/` (plan §2
says pydantic). **Plan §2's `node_ids` are Neo4j internal ids; here they are graph keys** (refs
`"<Label>/<key>"`, split on the first `/`): the CSV export has no internal ids, and they change per import.

**Facts** (measured 2026-12-07; Wave 0 re-measures them into `CONTRACT.md`):
- `local-llm/data/graph/graph_node_index.csv` (exists, 2026-09-14): 25,200 nodes (Gene 15,592, Drug
  3,282, Indication 2,333, Therapeutic_Area 2,154, Compound 921, Protein 828). **One `Disease`, `Oral
  mucositis`.** Edges live only in the git-ignored, absent `graph_heterodata.pt`; `data/processed/`
  changed 2026-11-17, after the index, so a fresh export can differ: diff, never overwrite.
- OM has 109 DisGeNET genes (`data/processed/disgenet__OM_{biomarkers,genvars,altexps}.csv`). 227
  IMPPAT compounds `TARGETS` one directly. Hub compound counts: TNF 137, CASP3 129, IL6 114, CAT 106,
  IL1B 99; TNF, CAT and IL1B are OM genes, so rule 1 alone would pull in hundreds of compounds.
- **Every known OM drug (DrugBank: Chlorhexidine, Palifermin, Diphenhydramine) is one `TREATS` hop
  from OM.** Rule 1 plus rule 4 would make recall 1.0 by construction, so evaluation masks the
  ranking gold's `mask_edges`, and known drugs must be reached through biology.
- In the CSV mirror only DrugBank/TTD drugs have `TARGETS`; ChEMBL drugs reach biology through
  `HAS_MECHANISM → ACTS_ON → Target -SAME_AS/ENCODED_BY→` (10 mechanisms in the test scrape).
  Metabolism is skipped (no `METABOLIZED_BY`); `safety_check` has 9 `Warning` nodes. `MoleculeType`
  is one node joined to every Drug by `IS_TYPE`; no whitelist walks it.
- `local-llm/data/predictions/gnn_predicted_targets.csv` (exists): 5,000 Compound → Gene rows (`source_name`
  = Compound key, `target_name` = Gene key), hub-heavy, ~4,485 ≥ 0.95. The pruning gold is small (few
  `direct` items), so recall moves in large steps: report counts beside every recall.

## Preconditions

```bash
ls local-llm/data/graph/graph_node_index.csv local-llm/gnn/export_graph.py local-llm/gnn/model.py local-llm/data/predictions/gnn_predicted_targets.csv
ls local-llm/eval/gold/MANIFEST.json local-llm/eval/gold/goldlib.py local-llm/eval/gold/CONTRACT.md local-llm/eval/gold/pruning/known_paths.jsonl local-llm/eval/gold/ranking/held_out_positives.jsonl   # else /llm-gold-sets
ls local-llm/intake/CONTRACT.md local-llm/intake/schemas.py 2>&1        # optional: QueryPlan cross-check
ls local-llm/data/graph/graph_t2_meta.json local-llm/subgraph/CARD.md 2>&1   # re-run: see below
ls local-llm/data/models/link_prediction/*/model.pt 2>&1                # optional warm start for G
grep -E '^\| (B|D|G) ' local-llm/docs/build-status.md 2>&1              # G needs B and D done
./venv/bin/python -c "import torch, torch_geometric, pandas; print(torch.__version__, torch_geometric.__version__)"
./venv/bin/python -c "import networkx; print(networkx.__version__)"     # PPR test oracle only
command -v ollama && ollama ps                                          # this tier loads no language model
python3 local-llm/tools/compute_lock.py probe
python3 local-llm/tools/compute_lock.py status                          # expect: free
```

- **No `./venv`** (as on 2026-12-07) or no torch/PyG/pandas (the export needs them): stop and ask
  before creating or installing (C14); `requirements.txt` pins them. **No gold:** `/llm-gold-sets` first.
- **G scope** needs B and D `done` in the ledger (plan §10 "A, B, D (for labels)"; `/llm-readiness`);
  otherwise build B only, G `blocked` by the missing phase. A failed B re-run here also blocks G.
- **Re-run:** with `S/CARD.md` present and no change to `S/*.py` or `data/processed/` since its date
  (`git log --since`), skip Waves 0–3; re-export only if `graph_t2_meta.json` is older than
  `data/processed/`. `full` with B already `done` goes straight to Wave 4.
- `ollama ps` lists a model (memory this tier does not use): ask the user before `ollama stop <model>`.
  Neo4j is never started (C20.8): export from the CSV mirror; GDS-backed PPR is deferred.

## Parallel Agent Plan

| Wave | Agent | Task | Owned files (all creates) | Class | Depends on |
|---|---|---|---|---|---|
| 0 | orchestrator | Probe; measure Facts; write contract, schemas, config, fixtures | `S/CONTRACT.md`, `S/schemas.py`, `S/intent_config.json`, `S/tests/fixtures/mini_graph/{nodes.csv,edges.csv,README.md}`, `S/tests/fixtures/{plans.json,mask_edges.json,gold_pruning.jsonl,predicted_targets.csv}` | A | gold sets |
| 1 | graph author | Export wrapper, loader, masks, diff against the tracked index | `S/export_edges.py`, `S/graph.py`, `S/tests/test_graph.py`, `S/tests/test_export_edges.py` | A | 0 |
| 1 | expander | PPR and per-intent k-hop region with cap | `S/ppr.py`, `S/expand.py`, `S/tests/test_ppr.py`, `S/tests/test_expand.py` | A | 0 |
| 1 | pruner | Rules 1–5, edge cap, predicted edges, `build()` and CLI | `S/prune.py`, `S/predicted.py`, `S/tests/test_prune.py`, `S/tests/test_predicted.py` | A | 0 |
| 1 | evaluator | Path recall, sweep, lost paths with trace reasons | `S/evaluate.py`, `S/tests/test_evaluate.py` | A | 0 |
| 1 | contract tester | Black-box tests from `CONTRACT.md`; gold, intake and pipeline agreement | `S/tests/test_contract.py` | A | 0 |
| 2 | pruning attacker | C10: wrote no pruning code; hunts for paths lost or kept wrongly | `S/tests/fixtures/attacks.jsonl`, `S/PRUNING_REVIEW.md` | A | 1 |
| 2 | code reviewer | C10: tests, dry runs, determinism, lazy imports, C16 grep | `S/REVIEW.md` | A | 1 |
| 3 | Wave 1 owners (SendMessage; a fresh agent with the same prompt if one is gone), then the same reviewers | Fix every `error` and cross-module failure; reviewers re-check only what changed | as Waves 1–2 | A | 2 |
| — | orchestrator | Serial B: export, b-r1, smoke; `graph` SHA-256s and `g_budget` into the config | `local-llm/data/graph/graph_t2_*`, `E/b-r1/`, `E/smoke/`, `S/intent_config.json` | C | 3 |
| 4 | relevance labeller (G) | Labels from masked treatment paths, split by seed | `S/relevance_labels.py`, `S/tests/test_relevance_labels.py` | A | B serial |
| — | orchestrator | Serial: the labels job; stop here if `blocked: labels` | `L/` | C | 4 |
| 5 | label reviewer, relevance trainer, explainer (G) | C10 label review; head and training; explanations | `S/LABELS_REVIEW.md`; `local-llm/gnn/relevance.py`, `local-llm/gnn/train_relevance.py`, `local-llm/gnn/tests/test_relevance.py`; `local-llm/gnn/explain.py`, `local-llm/gnn/tests/test_explain.py` | A | labels |
| 6 | G code reviewer | C10: code, mask handling, memory, dry runs | `S/REVIEW_G.md` | A | 5 |
| 7 | Wave 4–5 owners, then the reviewers | Fix every `error` | as Waves 4–6 | A | 6 |
| — | orchestrator | Serial G: c0 → c2, g-eval, explain | `M0/`–`M2/`, `E/g/` | G | 7 |
| 8 | error analyst | Lost-path and hub taxonomy | `E/ANALYSIS.md` | A | serial |
| 9 | orchestrator | Card, config switch, ledger | `S/CARD.md`, `S/intent_config.json` (`relevance_model`), `local-llm/docs/build-status.md` | A | 8 |

Wave 1 is five agents in one message, Wave 5 three; each codes against the frozen contract and
fixtures, faking siblings until its fix wave. Existing `local-llm/gnn/*.py` are imported, never edited.

### Wave 0 contract (`S/CONTRACT.md`; classes in `S/schemas.py`, stdlib only)

- **Input:** a linked QueryPlan dict; Tier 2 reads only `intent` and `seeds[].label`/`node_key`.
  **Constraints and `analysis_task` are ignored**: the pipeline's `k2` key leaves them out, so a
  subgraph depending on them would be served stale from cache. An unknown seed raises `SeedNotInGraph`.
- **Fixtures** (yours, from real rows cited in `mini_graph/README.md`): a 150–300-edge mini graph (OM
  and its aliases, five OM genes incl. TNF and CAT, the DrugBank drugs and targets, TNF compounds, a
  Plant → Compound chain, a ChEMBL mechanism chain, a `Warning`); `plans.json`, one plan per intent
  with seeds in **both** the mini graph and the real index (dry run and smoke share it);
  `mask_edges.json` in the gold element shape, copied exactly; `gold_pruning.jsonl` (one `direct`
  that survives, one a tight budget loses, one `label_only`); `predicted_targets.csv` (20 real rows).
- **`intent_config.json`** (only the orchestrator edits it, C5):
  per intent `k`, `whitelist`, `label_rels` (walked only when unmasked), `budget_nodes`,
  `budget_edges` (4 × nodes), `candidate_labels`, `source`; global `rule1_cap_frac` 0.5, `region_cap`
  3000 (plan §4a), `ppr` {`alpha` 0.15, `tol` 1e-10, `max_iter` 200}, `predicted_min_score` 0.95,
  `predicted_max` 200 (the real cap), `relevance_model` null, `g_budget` null, `graph` (`graph_t2_*`
  paths and SHA-256s, written after the export). Starting values:

| Intent | k | Whitelist (`label_rels` after `;`) | Nodes | Candidates | Source |
|---|---|---|---|---|---|
| `find_candidates` | 3 | BIOMARKER, EXPRESSION_ASSOCIATION, VARIANT_ASSOCIATION, TRANSLATION, TARGETS, PRODUCES, CONTAINS, HAS_MECHANISM, ACTS_ON, ENCODED_BY, SAME_AS, RELATED_TO; TREATS, TREATS_INDICATION, INDICATED_FOR | 500 | Drug, Compound | plan §4a, §4c; July lines 107, 114 |
| `explain_mechanism` | 3 | every type except IS_TYPE | 100 | Protein, Gene | plan §4c |
| `compare` | 2 | TARGETS, TRANSLATION, SAME_AS, ENCODED_BY, HAS_MECHANISM, ACTS_ON, BIOMARKER, EXPRESSION_ASSOCIATION, VARIANT_ASSOCIATION | 200 | Protein, Gene | builder default |
| `find_formulations` | 5 | `find_candidates`'s, plus TREATS (Plant → Therapeutic_Area) as a whitelist rel | 500 | Formulation, Plant | July line 120 |
| `predict_targets` | 2 | TARGETS, TRANSLATION, SAME_AS, ENCODED_BY, ACTS_ON, HAS_MECHANISM | 300 | Gene, Protein | builder default |
| `safety_check` | 2 | HAS_WARNING, CATEGORY, METABOLIZED_BY (absent in CSV), HAS_MECHANISM, TARGETS | 100 | Warning, ToxicityCategory | plan §4a |

- **`graph.load(edges_csv=None, nodes_csv=None) -> Graph`** streams the CSV, with columns
  `src_label,rel,dst_label,src_key,dst_key` and `label,index,key,name,external_id` (literal: never
  import `gnn/schema.py`, which loads torch), into int ids held in `array`s. API: `id(ref)`,
  `ref(i)`, `name(i)`, `label(i)`, `neighbours(i, rels, mask) -> [(j, rel, dir)]`, and
  `load_mask(path)`, which accepts a JSON list or the ranking gold JSONL (its `mask_edges` field) and
  returns a set of `(src_ref, rel, dst_ref)`.
- **`ppr.personalized_pagerank(graph, seeds, rels, mask, *, alpha, tol, max_iter) -> {id: float}`**:
  power iteration on the **full** graph restricted to `rels` minus `mask`, as a simple undirected
  graph (parallel edges between a pair collapse to weight 1). Uniform restart over the seeds; a
  dangling node's mass returns to the seeds. Stdlib and deterministic, never a dense matrix (C20.6).
  The oracle is `networkx.pagerank(nx.Graph, alpha=1-alpha, personalization=…, dangling=…)`.
- **`expand.expand(plan, graph, *, config, mask=None) -> Region`**: the union of ≤ k-hop
  neighbourhoods over `whitelist` ∪ `label_rels` minus `mask`. Above `region_cap`, keep the top by
  PPR (seeds always). `Region` = `intent`, `seeds`, `k`, `rels`, `nodes`, `ppr`, `hops` (per seed),
  `edges` (induced), `masked_count`, `capped_from`.
- **`prune.build(plan, *, budget=None, mode=None, mask=None, relevance_model=None, device="cpu", graph=None, session_id=None, explain=0) -> ScoredSubgraph`**.
  `relevance_model` resolves as the argument, then the config's, else `relevance` mode raises.
  Node score is relevance in `relevance` mode, else PPR; ties go to `(label, key)`.
  1. **Rule 1:** keep the seeds, then direct neighbours in score order up to `rule1_cap_frac` ×
     budget. The rest go into rule 2's queue with `detail: rule1_cap`.
  2. **Rules 2 and 4 (first fit):** walk every remaining region node once, in score order, to the
     end. A non-candidate is a unit of one; a candidate-label node's unit adds its shortest in-region
     path to a seed (ties: higher minimum score along it, then keys). A unit costs only its nodes not
     yet kept: admitted if that fits, else dropped as `budget`, and the scan continues.
  3. **Rule 3:** take the edges induced among kept nodes; drop kept non-seed nodes with no kept edge
     (`isolated`).
  4. **Edge cap:** above `budget_edges`, drop edges that are on no kept path, lowest
     min-endpoint-score first (`edge_cap`), then re-apply rule 3.
  5. **Rule 5:** every region node not kept has exactly one `DropRecord` {`ref`, `rule`, `score`,
     `detail`}, with `rule` ∈ `region_cap | budget | isolated | edge_cap`. Dropped edges are counted
     per `rel|reason` (`masked` included). `budget_overrun` is 0 or the build fails.

  Then attach `PREDICTED_TARGETS` with both ends kept and `score ≥ predicted_min_score`, the top
  `predicted_max` by score. They are flagged `observed: false` and never walked, scored or counted for
  recall. The rules are identical in both modes. A seed that is not a candidate label still anchors
  rule 4.
- **Determinism.** Same plan, config and graph → byte-identical `subgraph.json` (`sort_keys`).
  Timings go to a sidecar `<out>.timings.json`. `plan_sha1` hashes only `intent` and the sorted seed
  refs.
- **`ScoredSubgraph`**: `session_id`, `plan_sha1`, `intent`, `seeds`, `mode`, `budget`, `node_ids`
  (label → keys), `edge_index` (`"Src|REL|Dst"` → `[[skey, dkey]]`), `node_ppr`, `node_relevance`
  (empty in `ppr` mode), `node_hops` (ref → {seed: d}), `predicted_edges`, `embeddings_path` (null in
  `ppr` mode; else `subgraph.pt` beside the JSON), and `provenance`. `provenance` is a `PruningTrace`:
  `region_nodes`, `region_edges`, `capped_from`, `masked_edges` {count, sha1}, `rule_counts`,
  `drops`, `edge_drops`, `kept_paths`, `explanations` (null, or ref → top-5 `{src, rel, dst, weight}`),
  `budget_overrun`, `versions` {code_sha1, graph_sha256, intent_config_sha1, relevance_model}.
- **CLIs** (each takes `--dry-run`: mini graph, no torch): `prune.py --plan <json> --out <path> [--budget N] [--mode ppr|relevance] [--relevance-model <dir>] [--mask <file>] [--device cpu] [--session-id ID] [--explain N]`
  (a plan list writes `<out>/<intent>.json`; the pipeline's T2 shim calls `build()`, child process,
  900 s); `expand.py --plan <json> --out <region.json>`; `export_edges.py --source csv --out-dir local-llm/data/graph`.
- **Graph files.** `export_edges.py` imports `local-llm/gnn/export_graph.py` by path: `CsvSource().load()`,
  `build_hetero_data`, `save_graph(data, node_index, out_pt=…/graph_t2_heterodata.pt)` (writes
  `graph_t2_node_index.csv`). A pure `write_outputs(tables, out_dir, tracked_index, gold_keys)` writes
  `graph_t2_edges.csv` and `graph_t2_meta.json` (counts per label and `(src, rel, dst)`, SHA-256s,
  newest `data/processed` mtime, `(label, key)` added/removed against the tracked index). Exit 2 if a
  gold `node_key` is missing. It never writes `graph_node_index.csv` or `graph_heterodata.pt`.
- **`evaluate.py --mode <ppr|relevance> --budget N [--sweep 50,100,250,500] --split <all|dev|test> --out <dir> [--relevance-model <dir>] [--device cpu] [--no-mask] [--gold <jsonl>] [--limit N] [--dry-run]`**
  is what `/llm-eval`'s t2 adapter calls. Plan: `find_candidates`, seeds `Disease/Oral mucositis` plus
  every node whose index name equals "oral mucositis" (the gold intake seed rule); mask: the ranking
  item's `mask_edges` (`--no-mask` diagnoses, never decides). One build per budget. An item survives
  when **one** of its `paths` has every node and every `(rel, dir)` edge in the subgraph; only
  `path_status: direct` items count (none → `not evaluated: no direct items`). Writes
  `<out>/metrics.json` (`mode`, `budget`, `split`, `n_direct`, `recall`, `survived`, `lost` [{id,
  drug, missing, rule, detail}], `absent`, `label_only`, `nodes`, `edges`, `sweep` {budget: {recall,
  n_survived, nodes, edges}}, `masked_edges_sha1`, `versions`, `tuned_on` `none`),
  `<out>/subgraph-<mode>-<budget>.json` and `<out>/lost_paths.jsonl`.
- **G APIs** (frozen so `prune` can fake them; lazy, `relevance` mode only; `mask` is removed from the
  message-passing graph before every encode): `gnn/relevance.py` `score_region(region, *, model_dir, mask, device="cpu", threads=4) -> {ref: float}`
  and `encode(refs, *, model_dir, mask) -> Tensor` (into `subgraph.pt`); `gnn/explain.py`
  `explain(subgraph, *, model_dir, mask, top=10, device="cpu") -> {ref: [...]}`.

## Agent Prompt Templates

Shared template:

```
You are the [ROLE] agent for the llm-subgraph-builder skill in the OSPF Ayurveda
knowledge-graph repo (branch local-llm-subproject; work in place, no worktrees, no git).

Read first: CLAUDE.md; local-llm/docs/agent-build-conventions.md (C1, C2, C5, C9, C10,
C16, C17, C20); local-llm/local-ai-network-plan.md §2, §4, §9, §10, §12; the frozen
contract local-llm/subgraph/CONTRACT.md, schemas.py and intent_config.json (edit none);
local-llm/eval/gold/CONTRACT.md and goldlib.py (import goldlib by path); [EXTRA READING].

Task: [TASK BLOCK]

Owned files, the only paths you may create or edit: [OWNED FILES]
Forbidden: data/holdout/, data/processed-blinded-*/, any UNBLINDING file, writes to data/
and local-llm/eval/, local-llm/data/graph/graph_node_index.csv, every existing file in
local-llm/gnn/ (import model.py, schema.py, export_graph.py; never edit them), other
slices' schemas, requirements.txt, every file another agent owns, git, installs, starting
or stopping Ollama or Neo4j.
local-llm is not a package: import by path (importlib.util.spec_from_file_location);
gnn/ code may insert local-llm/ on sys.path as train_link_prediction.py does. torch,
torch_geometric and pandas are imported lazily, only on the path that needs them: the
ppr-mode build and every --dry-run import none of them. No process pools; torch uses
torch.set_num_threads(<= 4) on the CPU (C20.7). Stream CSV and JSONL line by line; no
dense all-pairs matrix (C20.6). Bare `python3 -m unittest` passes, with torch tests
skipped with a reason; ./venv/bin/python passes with none skipped. Tests use
local-llm/subgraph/tests/fixtures/ only: never the full export, never CsvSource on
data/processed. Anything over ~1 GB, any training, and any run on the full graph goes in
g_jobs_requested as a full gate command, never run by you:
python3 local-llm/tools/compute_lock.py run --name subgraph-<job> --class <c|g> --need-gb <N> --timeout <s> --admit-timeout 600 -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 OMP_NUM_THREADS=4 ./venv/bin/python <command>
Never invent a node key: cite the graph_node_index.csv or data/processed row.

Checks (class A, bare): python3 -m py_compile [YOUR .py FILES]; python3 -m unittest [YOUR TEST FILES]; ./venv/bin/python -m unittest [YOUR TEST FILES]

End with exactly one JSON object:
{"agent": "[ROLE]", "files_written": [], "checks_run": [{"cmd": "", "exit": 0,
 "summary": ""}], "g_jobs_requested": [], "assumptions": [], "open_issues": []}
```

Task blocks (`[EXTRA READING]` in brackets):

- **graph author** [`local-llm/gnn/export_graph.py`, `schema.py`, `local-llm/README.md`]: `export_edges.py`
  per the Graph files rule, tested through `write_outputs` on a fake tables object (diff, gold-key
  exit, SHA-256s); `graph.py` tests the mini graph's counts, `ref` round-trips of keys holding `:` and
  `,` (`Indication/name:oral mucositis`), a masked edge absent both ways, unknown relations refused.
- **expander** [July plan lines 102–170; plan §12 "Hub nodes"]: `ppr.py`, `expand.py`. Tests match the
  networkx oracle to 1e-6 (`skipTest` without networkx) and a hand-computed 4-node case; a masked
  `TREATS` edge stops expansion; `k`, `whitelist`, `label_rels` hold per intent; the cap keeps seeds.
- **pruner** [`fixtures/predicted_targets.csv`]: `prune.py`, `predicted.py`. Tests: one per rule and
  the edge cap; budget never exceeded; equal bytes on two builds; drops ∪ kept = region; every kept
  candidate has a full kept path; predicted edges never walked; a fake `score_region` changes order,
  not rules; the CLI `--dry-run` exits 0; every `attacks.jsonl` line once that file exists.
- **evaluator** [the pruning and ranking gold shapes; `/llm-eval` t2 block]: `evaluate.py`, gold read
  line by line; `lost` names the first missing element and its `DropRecord` (or `masked`, `not in
  region`). Tests on `fixtures/gold_pruning.jsonl` via `--gold`: one survives, one lost to `budget`
  at a tight budget, the `label_only` item not counted.
- **contract tester** [only the contract files and fixtures; at run time gold and intake files]:
  `test_contract.py` checks every class round-trips; budgets and whitelists match the table; the real
  ranking gold loads with `load_mask`; every gold pruning path's relations are in the
  `find_candidates` rels; the intent set equals `local-llm/intake/schemas.py`'s (`skipTest` if
  absent); changed constraints give equal bytes (`k2`); the CLI writes every contract key; `ppr` mode
  imports no torch (`sys.modules`). Tests of parallel modules `skipTest` until Wave 3, then pass unskipped.
- **relevance labeller** (G) [plan §4b; MANIFEST `held_out_entities`; the gold pruning and ranking
  files]. **Seeds:** `Indication`/`Therapeutic_Area` nodes with ≥ 4 label drugs (`TREATS_INDICATION`,
  `INDICATED_FOR`, `TREATS`), excluding `held_out_entities` whose `applies_to` lists `relevance`,
  every OM alias, and every node key in a pruning or ranking gold item. **Targets:** order a seed's
  drugs by `goldlib.bucket(key, 1000)`; the first half stay as context, the second half are targets
  with their label edges masked. **Positives:** expanding as `find_candidates`, the targets plus every
  non-seed node on a shortest path (≤ k) from the seed to a target. **Split** by
  `goldlib.bucket(seed_ref, 10)`: 0–6 train, 7–8 valid, 9 test. **Writes** `train/valid/test.jsonl`
  (per seed: `seed`, `region`, `positives`, `mask`, `n_region`, `n_pos`); `train_mask.json` (every
  target edge plus the held-out entities' edges, removed from the training graph); `dataset_card.json`
  (counts, positives by label, `provenance: data-derived`, exclusions, split rule, `blocked` = under
  30 train seeds or no Gene/Protein positive). CLI `--out <dir> [--max-seeds N] [--dry-run]`, one seed at a time.
- **relevance trainer** (G) [`model.py`, `train_link_prediction.py`, `predict.py`, `L/dataset_card.json`]:
  `relevance.py` = `HeteroLinkPredictor`'s embeddings and encoder (decoder unused) + a 2-layer MLP over
  [z ‖ log PPR ‖ is_seed ‖ hop one-hot], `mask` applied before encoding.
  `train_relevance.py --labels <dir> --graph local-llm/data/graph/graph_t2_heterodata.pt --hidden N --layers N --epochs 100 --patience 10 --device cpu --threads 4 [--init-from <model.pt>] --out-dir <dir>`
  trains full-graph minus `train_mask.json` with BCE (positive weight from the card); selects on valid
  path recall at budget 100 inside each seed's region, then average precision, never AUC (Phase A
  lesson, C18); `--init-from` loads only on equal metadata, else says why. Writes `model.pt`,
  `metrics.json`, `training_curve.csv`, `model_card.json` (positives, seeds, exclusions, config,
  test-seed metrics). Test: 2 epochs on a tiny synthetic `HeteroData`, then `score_region`, `encode`.
- **explainer** (G) [PyG `torch_geometric.explain`: confirm class and argument names in the installed
  version (C15) first]: `explain()` per contract, an edge-mask explanation of the relevance score for
  the top `N` kept nodes inside the subgraph (top 5 edges each). CLI `--model-dir <dir> --subgraph <json> --top N --device cpu --out <json>`;
  its test builds its own tiny module with the contract signature rather than waiting for `relevance.py`.

Review template (Waves 2, 5, 6): the same header (read anything in `S/` and the new `gnn/` files; edit only your files), then one of:
- **pruning attacker**: "You wrote none of `expand.py` or `prune.py`. Find inputs where a known path
  is lost wrongly or a node is kept wrongly. Try a hub seed (`Gene/TNF`, `explain_mechanism`, 100)
  overflowing rule 1; a hub gene on a path; a unit larger than the budget left; an edge cap cutting a
  kept path; a masked edge used as a path; ties; a non-candidate seed; two seeds of one entity
  (`Drug/CHEMBL790`, `Drug/name:Chlorhexidine`); `PREDICTED_TARGETS` leaking into recall. Write each as an `attacks.jsonl` line `{plan, budget, mask, expect, why}` over the mini graph. In
  `PRUNING_REVIEW.md` mark each `error` (wrong today) or `ok`. Add `"findings": []`."
- **code reviewer** / **G code reviewer**: "Run every test, bare and under `./venv/bin/python`, and
  every `--dry-run`. Check: ppr mode imports no torch, pandas or networkx (`sys.modules`); streaming,
  determinism, `num_threads`; the mask before every encode (G); `git status local-llm/gnn/` shows no
  existing file changed; the C16 grep; the keys `/llm-eval` and `/llm-pipeline-builder` read. Write a table: item | severity | problem | evidence | fix. Add `"findings": []`."
- **label reviewer**: "Labels are data-derived but judged (C10). Check: no OM alias, held-out or gold
  entity as a seed or target; target label edges masked in the region and in `train_mask.json`; splits
  follow the bucket rule; the share of Gene/Protein (biology) versus Drug/Indication (label structure)
  positives; 10 sampled positives traced to `data/processed` rows. Write the table and `"findings": []`."

Wave 8 (**error analyst**, report only): "From `E/b-r1/`, `E/g/` and `E/smoke/`, classify every lost
`direct` path (rule 1 cap then budget, unit too large, edge cap, not in region, masked, graph gap);
then the hubs in each kept set, each smoke intent's size against its budget, and for G the nodes
relevance kept that PPR dropped. Counts, three ids per class, one fix per class: intent config (this
skill), gold (`/llm-gold-sets`), data (full ChEMBL scrape, plan §8) or labels. Write `E/ANALYSIS.md`."

## Serial Compute

**Probe first (C20.1).** Run `python3 local-llm/tools/compute_lock.py probe` and record available GB,
pressure and swap. Stop and name what holds memory if pressure is critical or available < 5 (the
export's 3 GB + 2 headroom). Before each job, probe again. Submit only if available ≥ its `--need-gb`
+ 2; else record `not run: memory (available X GB)`. First run the bare dry runs (mini graph, well under 1 GB):
`python3 local-llm/subgraph/evaluate.py --mode ppr --budget 500 --split all --dry-run --out "$TMPDIR/sg-dry"`
and `python3 local-llm/subgraph/prune.py --plan local-llm/subgraph/tests/fixtures/plans.json --out "$TMPDIR/sg-dry/" --dry-run`,
then `rm -rf "$TMPDIR/sg-dry"`. `peak(x)` = the `peak_gb` of job `x` in `memory_log.jsonl`; if `x` did
not run, use its row's own fixed value. Every command is one line.

| Job | Class | Gate command | Expected | If refused (75) or killed (99) |
|---|---|---|---|---|
| subgraph-export | c | `python3 local-llm/tools/compute_lock.py run --name subgraph-export --class c --need-gb 3 --timeout 1800 --admit-timeout 600 -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 OMP_NUM_THREADS=4 ./venv/bin/python local-llm/subgraph/export_edges.py --source csv --out-dir local-llm/data/graph` | 2–10 min | Rules below; exit 2 = gold keys missing: stop, `/llm-gold-sets` refresh |
| subgraph-b-r1 | c | `python3 local-llm/tools/compute_lock.py run --name subgraph-b-r1 --class c --need-gb 1.5 --timeout 1800 --admit-timeout 600 -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 OMP_NUM_THREADS=4 ./venv/bin/python local-llm/subgraph/evaluate.py --mode ppr --budget 500 --sweep 50,100,250,500 --split all --out local-llm/data/eval/<date>-subgraph-build/b-r1` | 1–5 min | Rules below |
| subgraph-smoke | c | `python3 local-llm/tools/compute_lock.py run --name subgraph-smoke --class c --need-gb <peak(subgraph-b-r1) + 0.5> --timeout 900 --admit-timeout 600 -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 OMP_NUM_THREADS=4 ./venv/bin/python local-llm/subgraph/prune.py --plan local-llm/subgraph/tests/fixtures/plans.json --out local-llm/data/eval/<date>-subgraph-build/smoke/` | < 3 min | Rules below |
| subgraph-relevance-labels | c | `python3 local-llm/tools/compute_lock.py run --name subgraph-relevance-labels --class c --need-gb 2 --timeout 3600 --admit-timeout 600 -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 OMP_NUM_THREADS=4 ./venv/bin/python local-llm/subgraph/relevance_labels.py --max-seeds 400 --out local-llm/data/datasets/relevance/<date>` | 5–40 min | Rules below |
| subgraph-relevance-c0 | g | `python3 local-llm/tools/compute_lock.py run --name subgraph-relevance-c0 --class g --need-gb 2 --timeout 3600 --admit-timeout 600 -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 OMP_NUM_THREADS=4 ./venv/bin/python local-llm/gnn/train_relevance.py --labels local-llm/data/datasets/relevance/<date> --graph local-llm/data/graph/graph_t2_heterodata.pt --hidden 32 --layers 1 --epochs 100 --patience 10 --device cpu --threads 4 --out-dir local-llm/data/models/relevance/<date>-c0` | 5–30 min | Rules below |
| subgraph-relevance-c1, c2 | g | the c0 row with `--name subgraph-relevance-c<n>`, `--need-gb <1.5 × peak(subgraph-relevance-c<n−1>) + 0.5>`, `--hidden 64 --layers 2` (c1) or `--hidden 128 --layers 2` (c2, Phase A's size; add `--init-from <newest link_prediction model.pt>` if one exists), `--out-dir …/<date>-c<n>` | 5–40 min | Rules below |
| subgraph-g-eval | g | `python3 local-llm/tools/compute_lock.py run --name subgraph-g-eval --class g --need-gb <peak(subgraph-relevance-c<best>) + 0.5> --timeout 1800 --admit-timeout 600 -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 OMP_NUM_THREADS=4 ./venv/bin/python local-llm/subgraph/evaluate.py --mode relevance --relevance-model local-llm/data/models/relevance/<date>-c<best> --budget 500 --sweep 50,100,250,500 --split all --device cpu --out local-llm/data/eval/<date>-subgraph-build/g` | 2–10 min | Rules below |
| subgraph-g-explain | g | `python3 local-llm/tools/compute_lock.py run --name subgraph-g-explain --class g --need-gb <peak(subgraph-g-eval) + 0.5> --timeout 1800 --admit-timeout 600 -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 OMP_NUM_THREADS=4 ./venv/bin/python local-llm/gnn/explain.py --model-dir local-llm/data/models/relevance/<date>-c<best> --subgraph local-llm/data/eval/<date>-subgraph-build/g/subgraph-relevance-500.json --top 10 --device cpu --out local-llm/data/eval/<date>-subgraph-build/g/explanations.json` | 2–15 min | Rules below |

**Order.**
1. **Export**; write the `graph_t2_*` SHA-256s into `intent_config.json`; list removed keys in
   `CARD.md` and check the `/llm-embedding-index` name index still matches.
2. **b-r1**, once, rules as frozen, all items, untuned. **It alone decides B**: it has shown every
   item, so there is no tuning round on this gold; a rule change is a new skill run, noted in the card.
3. **Freeze `g_budget`** = the largest sweep budget where b-r1 recall < 1.0, or null. Then smoke.
4. **G only:** labels; stop as `blocked: labels` if the card says `blocked`; then c0. **Climb, do not
   leap (C20.5):** submit c<n+1> only if c<n> improved valid path recall@100 over c<n−1> (always after
   c0), its `--need-gb` ≤ 12 and ≤ available − 2. Best = highest valid recall@100. Then g-eval, explain.

**Refusal and kill (C20.2).** Never re-submit unchanged, never run bare.
- **75:** record `not run: gate refused (available X GB)`, stop the queue, say what holds memory. In
  training the only reduction is keeping the previous (smaller) config.
- **99 footprint:** a ppr-mode job fits 1.5 GB by design: a streaming bug for its owner, not a larger
  `--need-gb`. In training the logged peak is a lower bound (cut at `--max-gb`): re-run once with
  `--need-gb` = that peak + 1 if ≤ 12; killed again → keep the previous config.
- **99 timeout:** one re-run sized from the logged `duration_s` (labels: a smaller `--max-seeds`), or report.
- **99 swap, pressure or low memory:** stop all gated work and report.

**Between jobs and at the end (C20.3, C20.9).**

```bash
python3 local-llm/tools/compute_lock.py status        # expect: free
pgrep -fl 'local-llm/'                                # expect: nothing
command -v ollama && ollama ps                        # expect: no model (this tier loads none)
python3 -c "import json;[print(r['name'],r.get('peak_gb'),r.get('duration_s'),r.get('exit'),r.get('kill_reason') or r.get('refused_reason')) for r in map(json.loads,open('local-llm/data/runtime/memory_log.jsonl')) if r['name'].startswith('subgraph-')]"
```

## Integration and Verification

```bash
python3 -m unittest discover -s local-llm/subgraph/tests -v                # bare: torch tests skip with a reason
./venv/bin/python -m unittest discover -s local-llm/subgraph/tests -v      # venv: no skips
./venv/bin/python -m unittest discover -s local-llm/gnn/tests -v           # G scope
git status --short local-llm/gnn/ local-llm/data/graph/graph_node_index.csv   # only new gnn files and gnn/tests/
python3 -c "import json;m=json.load(open('local-llm/data/eval/<date>-subgraph-build/b-r1/metrics.json'));print('B recall',m['recall'],'n',m['n_direct'],'nodes',m['nodes'],'edges',m['edges'],'sweep',m['sweep'],'lost',[(l['drug'],l['rule']) for l in m['lost']])"
```

Merge (C5): Wave 0 files and `intent_config.json` are yours; `g_jobs_requested` become gated rows.
**Exit criteria.**
- **Phase B.** Plan §10: "Known OM drug paths survive at budget 500". Plan §9: "Recall of
  known-positive paths at budget N; subgraph size", baseline "PPR-only pruning (no GNN)". Made exact
  by `/llm-eval`: recall = 1.0 on `path_status: direct` items at budget 500 in `ppr` mode, with the
  label mask on, from b-r1. `label_only` (Palifermin) and `absent` items are listed, not counted.
- **Phase G.** Plan §10: "Beats PPR-only on path recall at equal budget". Decided at `g_budget`,
  frozen before training (at 500 a passed B leaves no room to be strictly higher): g-eval recall
  strictly higher than b-r1 there and not lower at any other sweep budget. `g_budget` null →
  `not decidable`. Selection used non-OM seeds only, so OM items count in full (`tuned_on: none`).
- Builder gates: no `attacks.jsonl` line `error` after Wave 3; `budget_overrun` 0 in every smoke
  output; every kept candidate has a kept path; two builds of one plan byte-identical.

**What ships if missed.**
- **B missed:** the slice ships anyway (plan §4: "the classical stage ships first and stays as the
  fallback"), and the pipeline can bind `build()`. B goes to `in progress` with the lost paths and
  their rules. Next, from `ANALYSIS.md`: an intent-config change (a new run of this skill), a gold
  slip (`/llm-gold-sets`), or a data gap (full ChEMBL scrape, plan §8).
- **G missed, `not decidable` or `blocked: labels`:** the code and models ship; `relevance_model`
  stays null, so PPR remains the default. G goes to `in progress` or `blocked` with the numbers.
- **When G passes:** set `relevance_model` to the best `M<n>`; T2 then loads the GNN and must run
  G-class: tell `/llm-pipeline-builder` (its BINDINGS treat a model-free T2 as class C). Never loosen a gate, unmask labels, tune on the OM gold or edit gold.

## Local-Only Proof

```bash
grep -rnE 'anthropic|openai|generativelanguage|api\.(anthropic|openai|mistral|cohere)' local-llm/subgraph/ local-llm/gnn/   # expect nothing
```

Every gated job runs with remote keys unset and remote hosts unreachable (C16); successful
`subgraph-b-r1` (and `subgraph-g-eval`) jobs are the proof, recorded in the ledger.

## Outputs

- `local-llm/subgraph/` (creates): `CONTRACT.md`, `schemas.py`, `intent_config.json`, `graph.py`,
  `export_edges.py`, `ppr.py`, `expand.py`, `prune.py`, `predicted.py`, `evaluate.py`,
  `relevance_labels.py` (G), `tests/` (with `fixtures/`), `PRUNING_REVIEW.md`, `REVIEW.md`,
  `REVIEW_G.md`, `LABELS_REVIEW.md`, `CARD.md`. The card holds the graph SHA-256s and diff, the frozen
  config, `g_budget`, B and G recall with counts and sweep, sizes per intent, lost paths with rules,
  label counts, each job's peak GB, and known limits: no `METABOLIZED_BY` in the CSV mirror; relevance
  labels come from non-OM indications whose regions are drug-centric (only OM has gene associations);
  `PREDICTED_TARGETS` are hub-heavy priors; a small gold makes recall coarse.
- `local-llm/gnn/` (creates): `relevance.py`, `train_relevance.py`, `explain.py`, `tests/`.
- `local-llm/data/graph/graph_t2_*`, `E/` and `L/` (creates). Suggest git-ignoring `local-llm/data/eval/`,
  `local-llm/data/datasets/` and `graph_t2_edges.csv`; do not edit `.gitignore`.
- **Ledger (C12)** (create `build-status.md` with the C12 table if missing): B `done` only on a pass,
  evidence `E/b-r1/metrics.json`; G likewise with `E/g/metrics.json`. Append `### <date> —
  llm-subgraph-builder`: recall against PPR-only, nodes and edges, largest peak GB, every refusal or
  kill, the local-only result.
- **Tell the user:** the recall table (B, G, sweep) with counts; lost paths and why; whether B and G
  passed; next, `/llm-eval` to confirm, then `/llm-analysis-builder` (reads `ScoredSubgraph` and
  `KeptPath`) and `/llm-pipeline-builder` (T2 binds `build()`; budgets in `intent_config.json`); the
  files ready to stage (C19).

## Guardrails

- Graph keys from the export only, never invented or recalled (C1, C2). Label edges masked in every
  exit evaluation and every encode; relevance training excludes `held_out_entities` and gold entities.
  Never read `data/holdout/`, `data/processed-blinded-*/` or `UNBLINDING*` files (C17).
- B decided once, untuned; G selected on non-OM valid seeds, never on the OM gold (C18).
- Every job through the gate with `--need-gb` and `--timeout`, CPU, ≤ 4 threads, configs smallest
  first; refusal or kill → reduce or report, never a retry loop or bare run; nothing left running (C20).
- Never edit an existing `local-llm/gnn/` file or the tracked `graph_node_index.csv`; define no class
  another slice owns; agents start no server (C20.8); skills do not commit (C19).

Use the text that follows this command as the scope of this run — `classical` (default: Phase B), `relevance` (Phase G only; B and D must be done), `full` (B, then G if its preconditions hold), or `eval-only` (re-run b-r1 and, with a relevance model, g-eval on existing code; no agents):
