---
name: llm-gold-sets
description: Build the per-tier gold sets (intake, pruning, ranking, synthesis, end-to-end), the keyword-router baseline and the manifest that keeps gold items out of training data
when_to_use: Before any bake-off, distillation dataset, fine-tune or tier evaluation; when local-llm/eval/gold/ is missing or incomplete; or after the project data the sets were built from has changed (for example after the full ChEMBL scrape)
allowed-tools: Bash Read Edit Write Agent SendMessage
---

First, reread these files to ensure you have full context:
1. `CLAUDE.md` at the project root
2. This skill file
3. `local-llm/docs/agent-build-conventions.md` — C1, C5, C6, C8–C10, C12, C17, C18, C20 matter most here
4. `local-llm/local-ai-network-plan.md` §2 (data contracts), §3 (entity linking), §5 "The label problem", §9 (evaluation)
5. `docs/notes/local-llm-implementation-plan.md` — the `QUERY_PATTERNS` block (around line 148), the Tier 1 baseline
6. `local-llm/gnn/export_graph.py` lines 146–445 (`CsvSource`): the node keys and relationship names of the graph
7. `src/holdout/README.md`, and `local-llm/docs/build-status.md` if it exists (C12)

## Role

You are the **gold-set orchestrator**. Gold sets are the measuring stick for every other
`llm-*` skill (`llm-model-bakeoff`, `llm-distill-dataset`, `llm-embedding-index`,
`llm-finetune`, `llm-eval`, each builder's evaluation). You freeze the format and the
shared helper module (Wave 0), launch authors (Wave 1) and independent reviewers (Wave 2),
route findings back and get changes re-reviewed (Wave 3), then write cards and the
manifest (Wave 4). You write no gold item yourself (C10), and no agent answers a question
the local stack is meant to answer (C1): the end-to-end set copies archived remote answers.

Facts, measured 2026-12-02 (re-count before quoting them in a card):

| Source | Today | Consequence |
|---|---|---|
| `local-llm/data/graph/graph_node_index.csv` | 25,200 nodes, 14 labels, columns `label,index,key,name,external_id`; one `Disease` node, key `Oral mucositis` | Every seed is a `(label, key)` pair from this file |
| `data/processed/drugbank_drug_targets.csv` | 18 rows, 3 drugs: Chlorhexidine, Diphenhydramine, Palifermin | OM positives, keyed `name:<Drug>` in the graph |
| `data/processed/ttd_drug_target_genes.csv` | 4 rows: Palifermin, Hebervis, Lactermin (no gene), AG-013 | OM positives, keyed `name:<Drug>` |
| `data/processed/chembl_approved_drugs.csv` | 40 drugs whose `indication_class` or `therapeutic_areas` mention mucositis or stomatitis (CHEMBL790 Chlorhexidine, CHEMBL657 Diphenhydramine, Glutamine, Lidocaine, Cisplatin, Morphine, …) | Noisy OM labels: some are treatments, some may be causes. Separate `label_source`, flagged |
| OM alias nodes | `Indication` `name:oral mucositis`, `name:mucositis`, `name:stomatitis`, `name:Herpes simplex virus gingivostomatitis`; `Therapeutic_Area` `Mucositis`, `Stomatitis`, `Stomatitis, Aphthous`, `Stomatitis, aphthous`, `Stomatitis, Herpetic` | `CsvSource` links **none** of them to the Disease today (its `RELATED_TO` rule reads only id-keyed rows of `chembl_drug_indications.csv`, which has no such row); IMPPAT adds `Plant -TREATS->` `Stomatitis` and `Stomatitis, aphthous`. Hold all out with the Disease |
| `data/processed/disgenet__OM_{biomarkers,genvars,altexps}.csv` | 131 / 82 / 15 rows, 109 distinct genes, `Disease` "Oral Mucositis" or "Stomatitis", `PMID` as `29995287.0` | Gene → Disease evidence |
| `data/processed/chembl_drug_indications.csv` | 79 rows, 10 drugs, no OM row (test run); Osteomyelitis 5 drugs, Infections 4, Bacterial Infections 4, Urinary Tract Infections 3 | Other diseases stay in ranker training; listed in the card as future held-out options only |

Only Chlorhexidine (ALB) and Hebervis (EGF) have a target gene among the 109 OM genes.
Palifermin's FGFR1, FGFR2 and HSPG2 are not, so it has no mechanistic path: only its
DrugBank and TTD `TREATS` label edges reach OM (`label_only`). Benzydamine, named in plan
§9, is not a graph node. Record both facts; invent no bridge.

## Preconditions

```bash
ls local-llm/data/graph/graph_node_index.csv data/processed/chembl_approved_drugs.csv \
   data/processed/drugbank_drug_targets.csv data/processed/ttd_drug_target_genes.csv \
   data/processed/disgenet__OM_biomarkers.csv data/processed/disgenet__OM_genvars.csv \
   data/processed/disgenet__OM_altexps.csv data/processed/chembl_drug_indications.csv \
   data/processed/pubchem_phytochem_target_interactions.csv \
   data/reports/disease-explorer/clostridioides-difficile/2026-08-17/final-ranking.md \
   data/reports/disease-explorer/diabetic-retinopathy/2026-10-05/scoring/predictions-final.json \
   data/reports/drug-discovery-pipeline/2026-06-15/2026-06-15_debate_raw_transcripts.md
python3 --version                       # system python3 is enough: every script here is stdlib-only
ls local-llm/eval/gold/MANIFEST.json    # present → refresh mode, below
```

- `graph_node_index.csv` missing: stop; it comes from the Phase A export
  (`local-llm/README.md`), which needs the venv. Tell the user; create no venv (C14).
- No venv, model runtime or Neo4j is needed. `/llm-readiness` helps but is not required.
- **Refresh mode**: read every `gold_card.json` and `gold/RETIRED.jsonl`. Builders and
  authors keep the id of every unchanged item (matched by its content key: `text_sha1`
  for questions, drug key for pruning, disease key for ranking, fixture seed for
  synthesis, `source_file` for end-to-end); new items get new ids; a dropped item is
  appended to `RETIRED.jsonl` with its `text_sha1`, so it stays excluded from training.

## Parallel Agent Plan

| Wave | Agent | Task | Owned files (under `local-llm/eval/`) | Class | Depends on |
|---|---|---|---|---|---|
| 0 | orchestrator | Probe; write the contract and `goldlib.py` below; create directories | `gold/CONTRACT.md`, `gold/goldlib.py`, `gold/RETIRED.jsonl` (creates) | A | — |
| 1 | intake-a | 30–50 questions: `find_candidates`, `find_formulations`, `compare` | `gold/intake/questions_a.jsonl` (creates) | A | 0 |
| 1 | intake-b | 40–60 questions: `explain_mechanism`, `predict_targets`, `safety_check`, including ≥ 8 clarification and ≥ 8 follow-up items | `gold/intake/questions_b.jsonl` (creates) | A | 0 |
| 1 | label-sets | Compute pruning and ranking gold from the label files | `gold/build_label_sets.py`, `gold/pruning/known_paths.jsonl`, `gold/ranking/held_out_positives.jsonl` (creates) | A, then C | 0 |
| 1 | synthesis | 20 `AnalysisResult` fixtures from real rows; the rubric | `gold/build_synthesis_fixtures.py`, `gold/synthesis/fixtures.jsonl`, `gold/synthesis/rubric.md` (creates) | A, then C | 0 |
| 1 | end-to-end | Extract each archived run's top-10 | `gold/extract_end_to_end.py`, `gold/end_to_end/reference_top10.jsonl` (creates) | A | 0 |
| 1 | tooling | `QUERY_PATTERNS` baseline; validator; unit tests | `baselines/keyword_router.py`, `gold/validate_gold.py`, `tests/test_gold_tooling.py` (creates) | A | 0 |
| 2 | reviewer-intake | Review both intake files | `gold/intake/REVIEW.md` (creates) | A | 1 |
| 2 | reviewer-labels | Review pruning, ranking and their builder | `gold/pruning/REVIEW.md`, `gold/ranking/REVIEW.md` (creates) | A | 1 |
| 2 | reviewer-synthesis | Review fixtures, rubric and builder | `gold/synthesis/REVIEW.md` (creates) | A | 1 |
| 2 | reviewer-e2e | Review the end-to-end set and the baseline's fidelity to `QUERY_PATTERNS` | `gold/end_to_end/REVIEW.md`, `baselines/REVIEW.md` (creates) | A | 1 |
| 3 | Wave 1 authors (SendMessage), then the same reviewers (SendMessage) | Fix `error` findings; reviewer re-checks only the changed items | As in Waves 1 and 2 | A | 2 |
| 4 | orchestrator | Validate, cards, manifest, baseline run, ledger | `gold/<tier>/gold_card.json`, `gold/MANIFEST.json` (creates) | A | 3 |

Launch each wave in one message (six, then four). If an agent has gone, spawn a fresh
one owning the same files. Between Wave 1 and Wave 2 run `validate_gold.py` yourself and
send any errors back to the authors before reviewers start.

### Wave 0 — `goldlib.py` (stdlib; every gold, distill and embedding script imports it by path)

`normalise(text)`: NFKC, lower-case, every character that is not a letter, digit or space
→ space, whitespace collapsed, stripped. `text_sha1(text)` = SHA-1 hex of
`normalise(text)` as UTF-8. `bucket(key, n)` = `int(sha1(key.encode("utf-8")).hexdigest(), 16) % n`.
`CONTEXT_KEYS` = `Disease/Oral mucositis` plus the OM alias nodes in the table above.
`split_key(item)` = the first seed (in order of mention) whose `label/node_key` is not in
`CONTEXT_KEYS`, as `label/node_key`; else `"id/" + id`. Gold split: `bucket(split_key, 3) == 0`
→ `dev`, else `test`. `norm_pmid(x)` → digits only (`29995287.0` → `29995287`,
`PMID: 19456212` → `19456212`). `is_forbidden(path)`: true for `data/holdout/`,
`data/processed-blinded-`, any `UNBLINDING`, and any path under
`data/reports/disease-explorer/diabetic-retinopathy/` except
`2026-10-05/scoring/predictions-final.json`.

### Wave 0 — `CONTRACT.md` (record shapes)

Every gold line has: `id` (`intake-a-NNNN`, `intake-b-NNNN`, `pruning-NNNN`,
`ranking-NNNN`, `synthesis-NNNN`, `e2e-NNNN`, `retrieval-NNNN`), `tier`, `split` (from
`goldlib`, never chosen by hand), `provenance` (`remote-authored` | `data-derived`, C1),
`author`, `sources` (repo paths read), `notes`. Then per tier:

- **intake**: `question`; `context_plan` (previous QueryPlan for a follow-up, else null);
  `expected` QueryPlan: `intent` (`find_candidates`, `explain_mechanism`, `compare`,
  `find_formulations`, `predict_targets`, `safety_check`); `seeds`
  `[{label, node_key, surface}]` in order of mention, with **every** node whose `name`
  equals the surface case-insensitively, plus ChEMBL Drug keys whose `synonyms` contain it
  ("stomatitis" → its `Indication` and `Therapeutic_Area` keys; salts are separate drugs
  and are not added); `constraints` (`natural_product_only` bool, `min_max_phase` int or
  null, `exclude_withdrawn` bool — no other keys); `analysis_task` fixed by intent
  (`find_candidates`/`find_formulations`→`rank`, `predict_targets`→`classify`,
  `explain_mechanism`→`cluster`, `compare`/`safety_check`→`none`); `follow_up_of` (id or
  null); `needs_clarification`; `unlinked` (surfaces with no node).
- **pruning**: `drug` `{label, node_key, name}` (one item per drug key); `disease`
  `Disease/Oral mucositis`; `label_sources` (subset of `drugbank`, `ttd`, `chembl_label`);
  `paths`, each a list alternating `{label, node_key}` and `{rel, dir: "out"|"in"}`, for
  example `Drug -TARGETS(out)-> Protein -TRANSLATION(in)- Gene -BIOMARKER(out)-> Disease`,
  using only `TARGETS`, `TRANSLATION`, `BIOMARKER`, `VARIANT_ASSOCIATION`,
  `EXPRESSION_ASSOCIATION`, all shortest such paths up to 3 hops; `path_status`
  (`direct` when one exists, `label_only` when the drug reaches OM only through masked
  label edges, else `absent`); `budget` 500.
- **ranking**: one item, `split: "test"`: `held_out_disease` `Disease/Oral mucositis`;
  `held_out_aliases` (the OM alias nodes); `positives` `[{label, node_key, name,
  label_sources}]`; `positive_count` by source; `mask_edges` (every `TREATS` edge to the
  Disease or to an alias node, including IMPPAT's `Plant -TREATS-> Therapeutic_Area`; every
  `TREATS_INDICATION`/`INDICATED_FOR` edge to an alias node; every `RELATED_TO` alias edge,
  none today); `metric` (`mean_rank`, `hits@20`).
- **synthesis**: `question`, `query_plan`, `analysis_result` (`task`, `candidates`
  `[{node_key, name, label, score, rank}]`, `feature_attributions`, `model_card`,
  `evidence` `[{path, pmids, source}]` (`path` alternates nodes and relations, as in a
  pruning path), `caveats`), `allowed_entities`,
  `allowed_numbers`, `allowed_pmids` (normalised), `kind` (`normal` | `thin-evidence`).
- **end_to_end**: `disease`, `question` (always "Which existing drugs or Ayurvedic
  compounds could be repurposed for <disease>?"), `reference_top10` `[{rank, tied, name,
  node_key or null}]` (a tie group takes its first rank and `tied: true`; standard-of-care
  benchmark rows are excluded), `source_file`, `run_date`, `blinded_reference`,
  `runnable_now` (false unless the disease is a graph node — only OM is today),
  `recorded_cost` (or null).
- **retrieval** (written by `llm-embedding-index`): `query`, `expected` `[{label,
  node_key}]` (any one counts as a hit), `kind` (`paraphrase` | `misspelling` |
  `common_name` | `abbreviation` | `synonym`).

**`MANIFEST.json`**, rebuilt by `validate_gold.py --write-manifest` from every
`gold/*/*.jsonl` plus `RETIRED.jsonl`: `updated`; `sets` (path → `count`, `sha256`,
`card`); `items` (`id`, `set`, `split`, `split_key`, `text_sha1` of `question`/`query` or
null); `test_split_keys`; `held_out_entities` (from the ranking item: the disease and its
aliases, `applies_to: ["rank", "relevance"]`, `reason`); `retired` (from `RETIRED.jsonl`,
with `text_sha1`). Other skills read it; nobody edits it by hand.

## Agent Prompt Templates

Shared template; fill each `[BRACKET]` from the table and the task blocks.

```
You are the [ROLE] agent for the llm-gold-sets skill in the OSPF Ayurveda knowledge-graph
repo (branch local-llm-subproject; work in place, no worktrees, no git commands).

Read first: CLAUDE.md; local-llm/docs/agent-build-conventions.md (C1, C5, C9, C10, C17,
C20); local-llm/local-ai-network-plan.md [PLAN SECTIONS]; the frozen contract
local-llm/eval/gold/CONTRACT.md and local-llm/eval/gold/goldlib.py (import it by path;
edit neither).

Task: [TASK BLOCK]

You may edit only: [OWNED FILES]. You may read any other file except these, which you
must never open: data/holdout/, data/processed-blinded-*/, any file whose name contains
UNBLINDING, and every path goldlib.is_forbidden() rejects (in the diabetic-retinopathy
run only scoring/predictions-final.json is readable: it was a blinded benchmark).
data/raw/ is read-only.
Scripts are standard-library Python 3 (no venv exists), take --out-dir (default: the
owned path) so others can rebuild into a temp dir, read CSVs keeping only needed columns,
and run once through the gate, which records their peak memory (C4, C20):
python3 local-llm/tools/compute_lock.py run --name gold-[ROLE] --class c --need-gb 1 --timeout 600 -- python3 <script> --out-dir <tmp>
Exit 75 (refused) or 99 (killed): make the script leaner or report; never retry it
unchanged and never run it bare. Every entity you name must exist in
graph_node_index.csv; unknown ones go in notes or unlinked, never invented.

Checks: [CHECK COMMANDS]
python3 local-llm/eval/gold/validate_gold.py --only [YOUR .jsonl FILES]   # if it exists yet

End with exactly one JSON object:
{"agent": "[ROLE]", "files_written": [], "checks_run": [{"cmd": "", "exit": 0,
 "summary": ""}], "g_jobs_requested": [], "assumptions": [], "open_issues": [],
 "counts": {}}
```

Task blocks (plan sections; checks; provenance):

- **intake-a / intake-b** (§2, §3, §7; check: `python3 -c` that every line parses;
  `remote-authored`): questions a researcher would type, mixing plain words ("mouth
  sores", "neem") with formal names; one or two seeds; every constraint used at least
  twice; `split` from `goldlib`. intake-b's clarification items have a surface with no
  node; its follow-ups use one of its own earlier items as `context_plan`.
- **label-sets** (§4c, §5, §9; checks: its own `--check`, which rebuilds into memory and
  exits 1 if the files differ; `data-derived`): mirror `CsvSource` keys and edges without
  importing it (it needs pandas). Positives: DrugBank, TTD, and the 40 ChEMBL-labelled
  drugs (`chembl_label`). Print the count per `path_status`.
- **synthesis** (§2, §6, §9; check: `--check`; fixtures `data-derived`, `rubric.md`
  `remote-authored`): 20 fixtures (6 `find_candidates`, 4 `explain_mechanism`, 3
  `compare`, 3 `predict_targets`, 2 `safety_check`, 2 `find_formulations`; 3
  `thin-evidence`) from real rows: known OM drugs and PubChem phytochemicals whose
  `gene_name` is an OM gene; PMIDs only from DisGeNET and TTD. Scores come from one stated
  rule (e.g. count of OM genes targeted) named in `model_card`; `caveats` carry the
  positive counts. `rubric.md`: plan §9's "correct, useful, appropriately hedged" as 1–5
  anchors, plus the automated closed-world check.
- **end-to-end** (§9; check: `--check`; `remote-authored`): copy rankings exactly from
  C. difficile `final-ranking.md`, diabetic retinopathy `scoring/predictions-final.json`
  (`blinded_reference: true`), and for oral mucositis the "Final Integrated Ranking" in
  `2026-06-15_debate_raw_transcripts.md` (the only archived OM ranking; plan §9's OM
  disease-explorer report does not exist). That table has 8 rows: a ranking shorter than 10
  keeps its own length; never pad it.
- **tooling** (§3, §9; check: `python3 -m unittest discover -s local-llm/eval/tests`,
  with imports by path since `local-llm` is not a package): `keyword_router.py` ports
  `QUERY_PATTERNS` with its keywords and first-match order intact, matching whole words
  (so `for` hits "for" but not "formulation"); map `treatment_for_side_effect`→
  `find_candidates`, `mechanism_of_action`→`explain_mechanism`, `plant_recommendations`→
  `find_candidates` with `natural_product_only`, no match → `find_candidates`; default
  constraints; `analysis_task` from the intent table; seeds by the longest exact
  case-insensitive `name` match over word n-grams up to 5. CLI `--gold <glob> --split
  <dev|test|all> --out <dir>` → `predictions.jsonl`, `metrics.json` (intent accuracy,
  seed precision/recall). `validate_gold.py [--only <files>] [--write-manifest]` checks
  the contract, unique ids, splits equal `goldlib`'s, node and PMID existence, the
  intent→task table, `is_forbidden` on every `sources` entry, and that every retired id
  stays retired.

Reviewer template (Wave 2), same header (you may read the artefacts; you edit only your
review file), then:

```
You are an independent reviewer (C10) of [SET PATHS]; you wrote none of it. Judge the
artefact, not anyone's account of it. Check every item (sample 40 if more): correct
against the source row it names (open it); the only defensible expected output; nothing
untraceable to project data; split matches goldlib; nothing from a forbidden path.
Rebuild any builder into a temp dir with --out-dir and diff. Write [REVIEW PATH] as a
table: id | severity (error|warn) | problem | evidence (file:row) | fix. Cite ids; never
paste held-out text. Add "findings": [{"id": "", "severity": "", "fix": ""}] to your JSON.
```

## Serial Compute

There is no G-class work: nothing loads a model. The only gated jobs are the builders'
own first runs (class C, `--need-gb 1`, `--timeout 600`, shown in the template), which
read CSVs of at most 60,521 rows with a few columns and should peak well under 1 GB.

1. **Probe first (C20.1)**: at Wave 0 run `python3 local-llm/tools/compute_lock.py probe`
   and record available GB, pressure and swap. If pressure is critical or less than 3 GB
   is available, stop and tell the user what is holding memory.
2. **Refusal or kill (C20.2)**: the gate's exit 75 or 99 on a builder means the script is
   too heavy for what it does — stream rows, drop columns — or the machine is short; report
   it. Never retry unchanged, never run bare.
3. **Leave nothing behind (C20.9)**: end with `python3 local-llm/tools/compute_lock.py status`
   (expect `free`) and `pgrep -fl 'local-llm/'` (expect nothing). If Ollama is installed,
   `ollama ps` should list nothing; a listed model is not this skill's, so report it and
   leave `ollama stop <model>` to the user. Note the largest
   builder peak from `local-llm/data/runtime/memory_log.jsonl` (filter `name` starting
   `gold-`) for the ledger.

## Integration and Verification

```bash
python3 local-llm/eval/gold/validate_gold.py                         # exit 0
python3 -m unittest discover -s local-llm/eval/tests -v
for b in build_label_sets build_synthesis_fixtures extract_end_to_end; do python3 local-llm/eval/gold/$b.py --check; done
grep -rlE 'data/holdout/|processed-blinded|UNBLINDING|BENCHMARK-RESULT|score-final|score-round1|blinding-protocol' local-llm/eval/gold/ \
  | grep -v -e goldlib.py -e CONTRACT.md -e validate_gold.py       # expect nothing
```

After Wave 3, write one `gold_card.json` per tier: `set`, `count`, `by_split`,
`by_intent` or `by_kind`, `provenance` counts, `authors`, `reviewer`, `review_date`,
`source_files`, `created`, `skill: "llm-gold-sets"`, `known_limits` (e.g. "Palifermin
has no mechanistic path to OM"; "40 chembl_label positives are noisy"; "C. difficile and
diabetic retinopathy are not graph diseases"; "intake labels remote-authored, owner
spot-check pending"). Then:

```bash
python3 local-llm/eval/gold/validate_gold.py --write-manifest
python3 local-llm/eval/baselines/keyword_router.py --gold 'local-llm/eval/gold/intake/*.jsonl' --split test --out local-llm/data/eval/<date>-keyword-baseline
```

**Exit criterion**: validator exit 0; intake 70–110 items, all six intents ≥ 8 each,
≥ 8 clarification and ≥ 8 follow-ups, both splits non-empty; one pruning item per graph
key of every positive drug; the OM ranking item with `positive_count` per source and
`mask_edges`; 20 synthesis fixtures; end-to-end items for C. difficile, diabetic
retinopathy and oral mucositis; every set reviewed by a non-author, every `error` fixed and
re-checked; the baseline's test intent accuracy recorded — the number Tier 1 must beat.

When it fails: send validator lines or findings to the owning author (SendMessage), then
back to the reviewer; never hand-edit a reviewed item yourself.

## Local-Only Proof

```bash
grep -rnE 'anthropic|openai|generativelanguage|api\.(anthropic|openai|mistral|cohere)' local-llm/eval/   # expect nothing
env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 \
    NO_PROXY=localhost,127.0.0.1 python3 local-llm/eval/gold/validate_gold.py
```

Record both in the ledger. Remote-authored items were written once at build time; that is
their provenance, not a runtime dependency.

## Outputs

- Under `local-llm/eval/` (creates): `gold/CONTRACT.md`, `goldlib.py`, `RETIRED.jsonl`,
  `MANIFEST.json`; per tier (`intake/`, `pruning/`, `ranking/`, `synthesis/`,
  `end_to_end/`) the `.jsonl` files, `gold_card.json`, `REVIEW.md`; the three builders and
  `validate_gold.py`; `baselines/keyword_router.py` and `REVIEW.md`; `tests/`.
- `local-llm/data/eval/<date>-keyword-baseline/` (creates).
- Ledger (C12): append `### <date> — llm-gold-sets` to `local-llm/docs/build-status.md`
  (create it with the C12 phase table if missing): counts per tier, provenance mix,
  baseline intent accuracy, held-out entities, largest builder peak and any gate refusal,
  local-only proof result.
- Tell the user: the counts; which items need an owner spot-check (plan §9 asks for
  hand-written intake questions); the absent-path drugs; the files ready to stage (C19 —
  do not commit); next: `/llm-embedding-index`, `/llm-distill-dataset`, `/llm-model-bakeoff`.

## Guardrails

- **Never read** what `goldlib.is_forbidden` rejects (C17); never copy held-out content,
  or a description of it, into a gold file, card or review.
- **Gold never trains anything**: `MANIFEST.json` (with `retired`, `test_split_keys` and
  `held_out_entities`) is the exclusion list for `llm-distill-dataset` and `llm-finetune`.
- Splits come from `goldlib` by entity, never by row or by hand. The ranking item holds
  out OM and all its alias nodes, and lists the edges a ranker must mask.
- `llm-intake-builder`'s `baseline_rules.py` should wrap `keyword_router.py`, so there is
  one baseline. Shapes follow plan §2; if a builder's `schemas.py` must differ, re-run this
  skill to migrate the fixtures rather than editing them by hand.
- No model, no install. Skills do not commit (C19).

Use the text that follows this command as the scope of this run — which tiers to (re)build, extra diseases for the ranking or end-to-end sets, or "refresh" after a data change:
