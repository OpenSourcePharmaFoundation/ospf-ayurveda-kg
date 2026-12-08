---
name: llm-embedding-index
description: Build the node name index and choose a local sentence encoder by measurement, so entity linking and retrieval need no remote embedding API
when_to_use: Before llm-intake-builder needs linker stage 3 (embedding nearest-neighbour), when the graph export or project data has changed, or to re-run the encoder comparison
allowed-tools: Bash Read Edit Write Agent SendMessage WebSearch WebFetch
---

First, reread these files to ensure you have full context:
1. `CLAUDE.md` at the project root
2. This skill file
3. `local-llm/docs/agent-build-conventions.md` — C4, C5, C9, C10, C12–C20 matter most here
4. `local-llm/local-ai-network-plan.md` §3 "Entity linking is deterministic, not generative" (stages 1–4) and §9
5. `src/RAG/retrieval/docs/retrieval-info.md` — the Neo4j vector index the plan refers to
6. `local-llm/eval/gold/CONTRACT.md` (the `retrieval` record shape), `local-llm/eval/gold/goldlib.py` (splits, normalisation, forbidden paths), and the refresh rules in `.claude/skills/llm-gold-sets/SKILL.md`
7. `local-llm/docs/build-status.md`, if it exists

## Role

You are the **embedding-index orchestrator**. You build what linker stage 3 needs: an
index of every node alias, a local encoder chosen by measured recall rather than
reputation, and a search function, so "mouth sores from chemo" finds `Disease/Oral
mucositis` with no remote call. Agents write the code, verify the candidate encoders and
author the retrieval gold set; **you** run every model-loading job, one at a time, through
the compute gate, and record the winner as the `embedding` role in
`local-llm/config/models.json`.

Scale, measured 2026-12-02: `local-llm/data/graph/graph_node_index.csv` holds 25,200 nodes
(Gene 15,592; Drug 3,282; Indication 2,333; Therapeutic_Area 2,154; Compound 921; Protein
828; 8 small labels, including only 13 `Plant` nodes). With ChEMBL `synonyms` (about 10
per drug) the alias count is tens of thousands, so plain cosine over NumPy shards is
enough; no vector database is needed.

**Scope: `sentence-transformers` encoders only.** An Ollama-served embedding model keeps
its weights in the Ollama server, outside the gate's process group, so every query-time
call would need its own measurement and unload. It is deferred: it needs an embed entry point
in `local-llm/runtime/client.py`, and `llm-model-bakeoff` records it as an open item without
building it. Here Ollama is only checked to be idle (`ollama ps` empty, else
`ollama stop <model>`, C20.3).

Set `DATE=$(date +%F)` once at the start and use it for every `<date>` below.

## Preconditions

```bash
ls local-llm/data/graph/graph_node_index.csv data/processed/chembl_approved_drugs.csv \
   data/processed/drugbank_drug_targets.csv data/processed/pubchem_phytochem_target_interactions.csv \
   data/processed/phytochem_imppatid_pubchem_id_url.csv data/processed/medicinal_plants_with_uses.csv
ls local-llm/eval/gold/MANIFEST.json local-llm/eval/gold/intake/        # else run /llm-gold-sets first
ls ./venv/bin/python && ./venv/bin/python -c "import numpy, sentence_transformers, rapidfuzz; print('ok')"
python3 local-llm/tools/compute_lock.py probe
command -v ollama && ollama ps                                          # if installed: must list no model
```

- No venv, or the imports fail: stop and ask (C14). Show the user the exact command
  (`./venv/bin/pip install sentence-transformers rapidfuzz`) and the download size (it
  pulls PyTorch). After a yes, you — not an agent — add `numpy`, `sentence-transformers`
  and `rapidfuzz` to `requirements.txt` (a shared file, C5). `/llm-readiness` reports this
  state; this skill does not need `/llm-runtime-setup`, because it loads no Ollama model.
- Encoder weights download on first use (0.1–0.5 GB each). Tell the user the total before
  the first encode; anything over ~2 GB needs a yes (C14).

## Parallel Agent Plan

| Wave | Agent | Task | Owned files | Class | Depends on |
|---|---|---|---|---|---|
| 0 | orchestrator | Probe; write the contract below; create directories | `local-llm/embeddings/CONTRACT.md` (creates) | A | — |
| 1 | name-index builder | Every alias of every node → one index file | `local-llm/embeddings/build_name_index.py`, `local-llm/embeddings/tests/test_name_index.py` (creates) | A | 0 |
| 1 | encoder researcher (+web) | Verify 4–6 candidate encoders, general and biomedical; order smallest first | `local-llm/embeddings/candidates.json` (creates) | A | 0 |
| 1 | retrieval gold author | 150–250 query → node pairs | `local-llm/eval/gold/retrieval/queries.jsonl` (creates); refresh mode also appends to `local-llm/eval/gold/RETIRED.jsonl` | A | 0 |
| 1 | index author | Batch encoder with incremental shards; cosine search | `local-llm/embeddings/encode.py`, `local-llm/embeddings/search.py`, `local-llm/embeddings/tests/test_search.py` (creates) | A | 0 |
| 1 | evaluator author | Recall@1/@5, MRR, latency; rapidfuzz baseline; fuzzy→embedding cascade | `local-llm/embeddings/evaluate.py`, `local-llm/embeddings/tests/test_evaluate.py` (creates) | A | 0 |
| 2 | retrieval gold reviewer | Independent review of the gold pairs (C10) | `local-llm/eval/gold/retrieval/REVIEW.md` (creates) | A | 1 |
| 2 | code reviewer | Review the four scripts for C20.6 streaming, lazy imports and correctness; run the unit tests | `local-llm/embeddings/REVIEW.md` (creates) | A | 1 |
| 3 | orchestrator | Serial Compute below; card, manifest, decision record, registry | see Outputs | C, G | 2 |

Wave 1 runs five agents in one message. Review findings go back to the owning author by
SendMessage; a changed gold file goes back to the reviewer before Wave 3 (as in
`llm-gold-sets`).

### Wave 0 contract (copy into `local-llm/embeddings/CONTRACT.md`)

- **Name index**, default output `local-llm/data/embeddings/name_index.jsonl` (creates;
  `--out` overrides), one alias per line: `alias_id` (first 16 hex of
  `sha1(label|node_key|normalised)`), `label`, `node_key`, `name`, `alias`, `alias_type`
  (`name` | `synonym` | `common_name` | `gene_symbol` | `external_id` | `source_name`),
  `normalised` (`goldlib.normalise`, the same function the gold sets use),
  `ambiguous` (true when the same `normalised` alias points at more than one node of one
  label), `source`. Joins, mirroring `CsvSource` in `local-llm/gnn/export_graph.py`:
  every node gets its `name`, `key` and `external_id`; ChEMBL `pref_name` and `synonyms`
  (`; `-separated, deduped) attach to `Drug/<chembl_id>`; DrugBank `Drug_name` to
  `Drug/name:<Drug_name>`, and `Target_synons` (comma-separated; drop EC numbers such as
  `2.7.10.1`) to the Protein keyed by `Target_name`; PubChem `pubchem_name` and
  `source_cmpnd_name` reach a Compound only through `cid` → `PubChem ID` → `Name` in
  `phytochem_imppatid_pubchem_id_url.csv`; BSI common names (`medicinal_plants_with_uses.csv`)
  attach only where the BSI name, stripped of its authority and extra spaces, equals a
  `Plant` node name — print the plants with no match (`Tinspora cordifolia` is spelled
  `Tinospora` in BSI; `Adhatoda vasica` is `Justicia adhatoda`). This replaces the plan's
  `data/processed/node_name_index.parquet`: outputs live under `local-llm/data/` (plan
  §11), and Parquet would need a non-stdlib library.
- **Vectors** `local-llm/data/embeddings/<slug>/` (creates; `<slug>` = repo id with `/`
  replaced by `__`): `vectors_00000.npy`, … (float32, L2-normalised, 8,192 rows each,
  written as each fills), `rows.txt` (`alias_id` per row), `meta.json` (model id,
  revision, dim, pooling, max_seq_len, count, device, seconds, date, and the SHA-256 of
  the name index; `encode.py --resume` and `search.py` refuse a mismatched index).
- **Search API** `search(queries: list[str], k: int = 5, *, model_dir: str | None = None) -> list[list[Hit]]`
  (`model_dir` defaults to the registry `embedding.index_dir`; the intake linker passes it),
  `Hit = {label, node_key, name, alias, score}`. Loads shards with
  `numpy.load(mmap_mode="r")`, scores query batches of 64 against one shard at a time,
  keeps the top `10·k` aliases per shard, then aggregates per node (best alias wins) —
  never a full query × alias matrix (C20.6). CLI: `search.py --model-dir <dir> --query
  "<text>" --k 5`.
- **Metrics** `evaluate.py --method <fuzzy|embedding|cascade> [--model-dir <dir>]
  --index <name_index.jsonl> --gold local-llm/eval/gold/retrieval/queries.jsonl --split
  <dev|test> --batch 64 --out <dir>` writes `metrics.json`: recall@1, recall@5 (a hit is
  **any** expected key in the top k), MRR, per-`kind` recall, p50/p95 latency ms, n.
  `cascade` takes rapidfuzz when its best score ≥ 90, else embedding — the linker's stage
  2 → 3 order.
- **Lazy imports**: `torch` and `sentence_transformers` are imported only inside the
  embedding code path, so `--method fuzzy` and the unit tests never load them.
- **Thread caps** for every encoder process: `OMP_NUM_THREADS=4`,
  `TOKENIZERS_PARALLELISM=false`, `torch.set_num_threads(4)`, `--device cpu` unless MPS is
  measured to fit with its allocator capped (C20.7).

## Agent Prompt Templates

Shared template:

```
You are the [ROLE] agent for the llm-embedding-index skill in the OSPF Ayurveda
knowledge-graph repo (branch local-llm-subproject; work in place, no worktrees, no git).

Read first: CLAUDE.md; local-llm/docs/agent-build-conventions.md (C1, C4, C5, C9, C10,
C15, C17, C20); local-llm/local-ai-network-plan.md §3; the frozen contract
local-llm/embeddings/CONTRACT.md and local-llm/eval/gold/goldlib.py (import goldlib by
path for normalisation; edit neither); [EXTRA READING].

Task: [TASK BLOCK]

Owned files — the only paths you may create or edit: [OWNED FILES]
Forbidden: data/holdout/, data/processed-blinded-*/, any UNBLINDING file, data/raw/
writes, requirements.txt, local-llm/config/models.json, every file another agent owns,
git commands, pip/brew installs, starting Ollama or Neo4j.
You may not load an encoder or run anything that does. Put any such command in
g_jobs_requested as a full gate command, e.g.
python3 local-llm/tools/compute_lock.py run --name <job> --class g --need-gb <N> --timeout <s> -- <command>
with your estimate of peak GB (C4, C13, C20). Unit tests use tiny fake vectors, mock the
encoder, and run bare. Write any trial output to a temp directory, not local-llm/data/.

Checks (class A, bare): python3 -m py_compile [YOUR .py FILES]; [CHECK COMMANDS]

End with exactly one JSON object:
{"agent": "[ROLE]", "files_written": [], "checks_run": [{"cmd": "", "exit": 0,
 "summary": ""}], "g_jobs_requested": [{"name": "", "cmd": "", "est_minutes": 0,
 "est_peak_gb": 0}], "assumptions": [], "open_issues": []}
```

Task blocks (each with its `[CHECK COMMANDS]`):

- **name-index builder**: implement the name-index contract with the stdlib only (system
  `python3`), streaming each CSV with only the needed columns; print counts per label and
  `alias_type`, and the unmatched plants. An optional `--neo4j` flag may read names from a
  running database when `NEO4J_PASSWORD` is set; it imports the `neo4j` driver (venv) only
  under that flag, and never starts Neo4j. Tests: normalisation, synonym dedupe, EC-number
  drop, and that `name:Chlorhexidine` and `CHEMBL790` both index "chlorhexidine". Checks:
  `python3 -m unittest local-llm/embeddings/tests/test_name_index.py`;
  `/usr/bin/time -l python3 local-llm/embeddings/build_name_index.py --out <tmp>/idx.jsonl`
  (report the maximum resident size; it must be under 1 GB).
- **encoder researcher**: verify on the model cards with WebSearch/WebFetch (C15), not
  from memory, 4–6 `sentence-transformers`-loadable candidates spanning general (e.g.
  `all-MiniLM-L6-v2`, `bge-small-en-v1.5`) and biomedical (e.g. `BioLORD-2023`,
  `SapBERT-from-PubMedBERT`) encoders. For each: repo id, pinned revision (commit hash),
  parameter count, dim, pooling, max sequence length, download size, licence, and
  `est_need_gb` (C13: sentence encoder 1–2 GB). Sort ascending by parameter count. Add
  "findings" with the URLs read. Check: `python3 -m json.tool local-llm/embeddings/candidates.json`.
- **retrieval gold author**: follow the `retrieval` record shape in
  `local-llm/eval/gold/CONTRACT.md` with `tier: "retrieval"` and ids `retrieval-NNNN`:
  150–250 queries, at least 30 per `kind`, reusing the seed entities of
  `local-llm/eval/gold/intake/*.jsonl` and adding others, e.g. "mouth sores from chemo" →
  `Disease/Oral mucositis`; "neem" → `Plant/Azadirachta indica`; "COX-2" → `Gene/PTGS2`
  and `Protein/Prostaglandin G/H synthase 2`; "Tinospora cordifolia" → `Plant/Tinspora
  cordifolia` (the graph's own spelling). Turmeric is not a graph node. List every correct
  key; take `split` from `goldlib.py` (by entity, never by hand); never copy an intake gold
  question; `provenance: "remote-authored"`. In refresh mode keep the ids of unchanged
  queries and append dropped ones to `local-llm/eval/gold/RETIRED.jsonl`. Check:
  `python3 local-llm/eval/gold/validate_gold.py --only local-llm/eval/gold/retrieval/queries.jsonl`.
- **index author**: `encode.py --model <repo id> --revision <hash> --index <name_index.jsonl>
  --out <dir> --batch 256 --device cpu [--limit N] [--resume]` encodes in fixed batches,
  writes each full shard to disk, resumes from the last complete shard, and never holds
  more than one shard of vectors. `search.py` per the contract. Check:
  `python3 -m unittest local-llm/embeddings/tests/test_search.py` (mocked encoder, fake shards).
- **evaluator author**: `evaluate.py` per the contract; `fuzzy` uses rapidfuzz
  `process.extract` with `token_set_ratio` on `normalised` aliases, in query batches;
  latency per query after a warm-up. Tests use a 20-alias fake index. Check:
  `./venv/bin/python -m unittest local-llm/embeddings/tests/test_evaluate.py`.

Reviewers reuse the header; their task: "You are an independent reviewer (C10) of [PATHS].
You did not write them. [Gold: open the node-index row for every expected key in a sample
of 60 queries; flag a missing correct key, an ambiguous wording, or a near-copy of an
intake gold question.] [Code: check streaming and batch limits, the mmap load, lazy
imports, thread caps, the index-hash check; run the unit tests.] Write a table to [REVIEW
PATH]: item | problem | evidence | fix. Add "findings": [] to your JSON."

## Serial Compute

**Probe first (C20.1)**: `python3 local-llm/tools/compute_lock.py probe`. Record available
GB, pressure and swap. If pressure is critical, or less than 4 GB is available (the
smallest encode's need plus the gate's 2 GB headroom), stop and tell the user what is
holding memory. If swap is within 2 GB of its limit, say so: the machine has no room to
absorb a mistake. Then, strictly one after another:

| Job | Class | Gate command | Expected | If refused (75) or killed (99) |
|---|---|---|---|---|
| name-index | bare (stdlib, measured < 1 GB in Wave 1) | `python3 local-llm/embeddings/build_name_index.py` | < 1 min | Over 1 GB is a streaming bug: send it back, do not gate around it |
| fuzzy-dev | c | `python3 local-llm/tools/compute_lock.py run --name embed-fuzzy-dev --class c --need-gb 1 --timeout 900 --admit-timeout 300 -- ./venv/bin/python local-llm/embeddings/evaluate.py --method fuzzy --index local-llm/data/embeddings/name_index.jsonl --gold local-llm/eval/gold/retrieval/queries.jsonl --split dev --batch 64 --out local-llm/data/eval/<date>-embedding-index/fuzzy-dev` | 1–3 min | 99: re-run once with `--batch 16` and `--need-gb` = logged peak + 0.5. 75: report |
| encode-<slug>, smallest first | g | `python3 local-llm/tools/compute_lock.py run --name embed-encode-<slug> --class g --need-gb <N> --timeout 2700 --admit-timeout 300 -- env OMP_NUM_THREADS=4 TOKENIZERS_PARALLELISM=false ./venv/bin/python local-llm/embeddings/encode.py --model <repo id> --revision <hash> --index local-llm/data/embeddings/name_index.jsonl --device cpu --batch 256 --out local-llm/data/embeddings/<slug>` | 2–20 min | 75: record "does not fit today", skip to the end of the climb. 99 over `--max-gb`: one re-run with `--batch 64 --resume` and the logged peak + 0.5. 99 for swap, pressure or low memory: stop and report |
| eval-dev-<slug> (after each encode) | g | `python3 local-llm/tools/compute_lock.py run --name embed-eval-dev-<slug> --class g --need-gb <N> --timeout 900 --admit-timeout 300 -- env OMP_NUM_THREADS=4 TOKENIZERS_PARALLELISM=false ./venv/bin/python local-llm/embeddings/evaluate.py --method embedding --model-dir local-llm/data/embeddings/<slug> --index local-llm/data/embeddings/name_index.jsonl --gold local-llm/eval/gold/retrieval/queries.jsonl --split dev --batch 64 --out local-llm/data/eval/<date>-embedding-index/<slug>-dev` | 1–3 min | As encode, with `--batch 16` |
| cascade-dev-<best> | g | as eval-dev with `--name embed-cascade-dev --method cascade` and `--out …/cascade-dev` | 1–3 min | As encode |
| test-final (winner and fuzzy only, once) | g | as eval-dev with `--name embed-test-final --method <winning method> --split test --out …/final-test`; the fuzzy row as fuzzy-dev with `--split test --out …/fuzzy-test` | 1–3 min | As encode |

Never re-submit a job with the same `--need-gb` after a refusal; the only re-run allowed
is one with a smaller configuration and a `--need-gb` taken from a measured peak (C20.2).

**Climb, do not leap (C20.5).** Each candidate is encoded and evaluated before the next
is loaded. The first uses the researcher's `est_need_gb`. Before each later one, read the
measured peaks by job name, not by tail position:
`python3 -c "import json;[print(r['name'],r.get('peak_gb')) for r in map(json.loads,open('local-llm/data/runtime/memory_log.jsonl')) if r['name'].startswith('embed-')]"`.
Its `--need-gb` is the larger of its own `est_need_gb` and the previous measured peak +
0.5 GB; run it only if the probe's available memory covers that plus 2 GB. Each eval's
`--need-gb` is its encoder's measured encode peak. A refusal is a valid result; never
close the user's applications without asking.

**Choosing the winner — on dev only.** Highest dev recall@5; ties broken by dev recall@1
on `kind = paraphrase`, then lower measured peak GB, then lower p95 latency. The test split
is run once, for the winner and the fuzzy baseline, after the choice is made. Choosing
among encoders on test scores would be tuning on gold (C17, C18).

**Leave nothing behind (C20.9)** — end with all three:

```bash
python3 local-llm/tools/compute_lock.py status        # expect: free
command -v ollama && ollama ps                        # expect: no model listed
pgrep -fl 'local-llm/'                                # expect: nothing
```

## Integration and Verification

```bash
./venv/bin/python -m unittest discover -s local-llm/embeddings/tests -v
python3 local-llm/eval/gold/validate_gold.py --only local-llm/eval/gold/retrieval/queries.jsonl
wc -l local-llm/data/embeddings/name_index.jsonl
for d in local-llm/data/eval/$DATE-embedding-index/*/; do echo "$d"; cat "$d/metrics.json"; done
```

Then, in this order:

1. Write `local-llm/eval/gold/retrieval/gold_card.json` with the same fields as the
   `llm-gold-sets` cards (`set`, `count`, `by_split`, `by_kind`, `provenance`, `authors`,
   `reviewer`, `review_date`, `source_files`, `created`, `skill`, `known_limits`).
2. `python3 local-llm/eval/gold/validate_gold.py --write-manifest` — adds the retrieval
   items to `MANIFEST.json`, so they are excluded from all training data.
3. `local-llm/data/eval/<date>-embedding-index/summary.md`: method × dev recall@1,
   recall@5, MRR, p95 latency, peak GB (from `memory_log.jsonl`), encode seconds; the
   winner's and fuzzy's test scores; per-`kind` recall; ten sampled misses.
4. `local-llm/docs/decisions/<date>-embedding-model.md` (creates): candidates, refusals,
   the winner and why, and the optional Neo4j vector index (Cypher only, not run).
5. The `embedding` entry in `local-llm/config/models.json` (shared, C5; create
   `{"embedding": {...}}` if missing, else change only that key): runtime
   `sentence-transformers`, `model_tag` (the repo id), revision, dim, `max_seq_len`,
   `index_dir`, method (`embedding` or `cascade` with its fuzzy threshold), `peak_gb` (the
   measured peak; `/llm-readiness`, `/llm-eval` and `/llm-pipeline-builder` read these two
   keys), aliases per second, test recall@1/@5, date chosen, decision-record path.

**Exit criterion** (Design §3 of `docs/todos/todo-local-llm-skills.md`): on the test
split the chosen method beats the rapidfuzz-only baseline on recall@5 overall and on
recall@1 for `kind = paraphrase`.

When it fails: record "embedding stage adds no recall on this graph" in the decision
record, register nothing, and tell the user `llm-intake-builder` should ship linker stages
1–2 only. Do not edit the gold set to make a model win.

## Local-Only Proof

```bash
grep -rnE 'anthropic|openai|generativelanguage|api\.(anthropic|openai|mistral|cohere)' local-llm/embeddings/   # expect nothing
python3 local-llm/tools/compute_lock.py run --name embed-offline-proof --class g --need-gb <winner eval peak + 0.5> --timeout 600 --admit-timeout 300 -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 HF_HUB_OFFLINE=1 OMP_NUM_THREADS=4 TOKENIZERS_PARALLELISM=false ./venv/bin/python local-llm/embeddings/search.py --model-dir local-llm/data/embeddings/<winner slug> --query "mouth sores from chemo" --k 5
```

`HF_HUB_OFFLINE=1` proves the weights are cached and nothing is fetched at query time
(confirm the variable name against current Hugging Face docs, C15). Record the result in
the ledger.

## Outputs

- `local-llm/embeddings/` (creates): `CONTRACT.md`, `build_name_index.py`, `encode.py`,
  `search.py`, `evaluate.py`, `candidates.json`, `REVIEW.md`, `tests/`.
- `local-llm/eval/gold/retrieval/queries.jsonl`, `gold_card.json`, `REVIEW.md` (creates),
  and the regenerated `MANIFEST.json`.
- `local-llm/data/embeddings/name_index.jsonl` and `<slug>/` vector directories (creates;
  regenerable — suggest the user git-ignore `local-llm/data/embeddings/*/` and
  `local-llm/data/eval/`).
- `local-llm/data/eval/<date>-embedding-index/summary.md`, the decision record, the
  `embedding` registry entry, and the `requirements.txt` lines if you added them.
- Ledger (C12): append `### <date> — llm-embedding-index` to
  `local-llm/docs/build-status.md` (create it with the C12 phase table if missing): winner
  and recall vs baseline, peak GB of the largest encode, any refusal or kill, the
  local-only proof. This supports Phase C (linker stage 3).
- Tell the user: the comparison table, the winner (or "none beat fuzzy"), the disk used,
  the files ready to stage (C19). Next: `/llm-intake-builder`.

## Guardrails

- Every encoder load is G-class through the gate with `--need-gb`, `--timeout` and
  `--admit-timeout`; candidates climb smallest first; a refusal or kill means reduce or
  report, never a retry loop or a bare run (C20). Never two encoders, or an encoder and a
  language model, loaded at once.
- Stream everything: aliases line by line, vectors shard by shard, queries in batches; no
  dense all-pairs matrix (C20.6).
- Select on dev, report test once. The retrieval gold set is gold: reviewed by a
  non-author, listed in `MANIFEST.json`, never used to train or to tune an encoder (C10,
  C17, C18).
- Ask before installing packages or downloading over ~2 GB (C14). Pin verified model
  revisions (C15).
- Never read `data/holdout/`, `data/processed-blinded-*/` or `UNBLINDING*` files (C17).
- Agents start no server (C20.8); this skill needs none. Skills do not commit (C19).

Use the text that follows this command as the scope of this run — extra candidate encoders, a re-run after a data change, or "index only" to rebuild the name index without encoding:
