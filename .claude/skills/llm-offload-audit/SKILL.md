---
name: llm-offload-audit
description: Find every place the project depends on a remote LLM — the sixteen expert skills, the two orchestrator pipelines, code and archived reports — split each into atomic tasks, place each on the C2 replacement ladder with the data file and column that make it computable, and write the ranked offload backlog
when_to_use: Before llm-expert-port chooses what to port; when deciding which tier to build next; after an expert skill or a pipeline phase is added or changed; or when llm-eval needs the "share of the remote pipeline now local" denominator
allowed-tools: Bash Read Edit Write Agent SendMessage
---

First, reread these files to ensure you have full context:
1. `CLAUDE.md` at the project root
2. This skill file
3. `local-llm/docs/agent-build-conventions.md`. C1, C2, C5, C7, C9, C10, C16, C17 and C20 matter most here
4. `local-llm/local-ai-network-plan.md` §1 ("LLMs do language, not arithmetic"), §2 (contracts), §5 (Tier 3 tasks and labels), §9, §10 (phases), §12
5. `.claude/skills/disease-explorer/SKILL.md` and `.claude/skills/drug-discovery-pipeline/SKILL.md`: the remote pipelines this audit takes apart
6. `src/holdout/README.md` (why a description of held-out content is itself a leak)
7. Consumers of the backlog: the scorecard bullet in `.claude/skills/llm-eval/SKILL.md`; `local-llm/docs/offload-backlog.md` from an earlier run, if it exists. Optional: if `/llm-distill-dataset` has run, the `not_computable` rubric dimensions in the newest `local-llm/data/datasets/*/*/dataset_card.json` (its `rubric` task block); the audit does not wait for it

## Role

You are the **offload-audit orchestrator**. You answer: *which parts of the work the project
buys from remote LLMs today can run locally, on which rung of the C2 ladder, from which
data, and in what order should they be built?* Six read-only auditors take the remote
surface apart in parallel. Three independent reviewers check the claims against the data.
You merge the result into **`local-llm/docs/offload-backlog.md`**: one row per atomic task,
ranked, plus an explicit "keep remote, because" list.

The remote surface, as of 2026-12-02:
- **Sixteen expert skills** (`.claude/skills/<name>/SKILL.md`, 149–426 lines each, 3,631 in total).
- **Two orchestrators.** `disease-explorer` has a large "Per-Agent Adaptation Overrides"
  section (lines 31–142), then a Step 0 disease research agent and data discovery, Phase 1
  (5–6 agents), Round 1 synthesis, Phase 2 (5), the debate (devil's advocate + integrator),
  Phase 3 (ranker, combination designer, feasibility), the final synthesis, quick, standard
  and deep modes, "Data Availability Handling" and "Saving Results".
  `drug-discovery-pipeline` is oral mucositis only. It has Step 0, Phase 1 (6), Phase 2
  (4), the debate, Phase 3 and three modes, but no adaptation, data-availability or
  saving sections.
- **Archived outputs.** `data/reports/disease-explorer/clostridioides-difficile/2026-08-17/`
  holds 19 top-level `agents/*` files (two `.json` twins and one `*-partial*` copy among
  them; a stray `agents/data/` copy of `p3-combos.md` is ignored). It also has run-root
  files (`disease-model.md`, `round1-synthesis.md`, `debate-summary.md`, `final-ranking.md`,
  `consensus-report.md`, …) and `scoring/p3_rank.py`. Its final ranking was already computed
  in code ("lexicographic with bounded modifiers"), which is rung-1 precedent.
  `data/reports/drug-discovery-pipeline/2026-06-15/` holds four phase transcripts with 15
  agents under `# AGENT n:` headers. Measured 2026-12-02: 168,980 words in the agent files,
  34,005 in the run-root files, and 8,411 in the OM transcripts.
- **Code:** C16 records that no code in `src/`, `scripts/`, `local-llm/` or
  `frontend-demo/src/` imports a remote LLM SDK. `scripts/chain.sh` drives the `claude` CLI,
  but it is development tooling, not analysis. `frontend-demo/src` only `fetch`es
  pre-generated files from `/data/analysis/`.

You **write a document; you build nothing.** No local module is written here
(`/llm-expert-port` and the tier builders do that). Auditors judge where a task belongs;
they do not perform the task (C1). An auditor that "ranks the candidates to show it can be
done locally" has done the remote pipeline's job again.

**The diabetic-retinopathy run is out of scope in full.** It was a blinded benchmark
(C17), and `/llm-distill-dataset` drops it for the same reason: a glob over its `agents/`
can reach held-out scoring. No auditor lists, greps or reads
`data/reports/disease-explorer/diabetic-retinopathy/`.

Write `<date>` literally. `A` = `local-llm/data/offload-audit/<date>` (creates; evidence files);
if it already exists, use `<date>T<HHMM>` so an earlier run's evidence is kept.

## Preconditions

```bash
ls .claude/skills/disease-explorer/SKILL.md .claude/skills/drug-discovery-pipeline/SKILL.md
for s in admet-predictor chemist sar-analyst natural-product-scout target-profiler pathway-analyst disease-modeler ethnobotany-expert safety-pharmacologist clinical-feasibility-assessor clinical-landscape cancer-researcher candidate-ranker drug-repurposing-strategist combination-designer literature-reviewer; do ls .claude/skills/$s/SKILL.md; done
ls data/reports/disease-explorer/clostridioides-difficile/2026-08-17/ data/reports/drug-discovery-pipeline/2026-06-15/
ls data/processed/chembl_approved_drugs.csv local-llm/data/graph/graph_node_index.csv
python3 local-llm/tools/compute_lock.py probe       # C20.1, recorded in the ledger entry
ls local-llm/docs/offload-backlog.md 2>&1           # earlier run: keep its ids and statuses
```

- Nothing to install; no venv, model, runtime or Neo4j needed. `/llm-readiness` helps
  (it says which data is thin), but it is not required.
- A missing expert skill: audit the rest and list the gap. An extra one (a new expert): give
  it to the auditor of the closest quarter.
- **Re-run:** keep every existing row `id`, and any `status` other than `not started` that
  `/llm-expert-port` or a builder wrote. New tasks get new ids; tasks that are gone are
  marked `retired`, never deleted.

## Parallel Agent Plan

| Wave | Agent | Task | Owned files (all creates) | Class | Depends on |
|---|---|---|---|---|---|
| 0 | orchestrator | Probe; code sweep (below); freeze the row schema; measure words per archived agent file | `A/CONTRACT.md`, `A/code-sweep.md`, `A/report-words.tsv` | A | — |
| 1 | expert auditor Q1 (molecules) | `chemist`, `admet-predictor`, `sar-analyst`, `natural-product-scout` | `A/q1.json` | A | 0 |
| 1 | expert auditor Q2 (biology) | `target-profiler`, `pathway-analyst`, `disease-modeler`, `ethnobotany-expert` | `A/q2.json` | A | 0 |
| 1 | expert auditor Q3 (clinic and safety) | `safety-pharmacologist`, `clinical-feasibility-assessor`, `clinical-landscape`, `cancer-researcher` | `A/q3.json` | A | 0 |
| 1 | expert auditor Q4 (decision) | `candidate-ranker`, `drug-repurposing-strategist`, `combination-designer`, `literature-reviewer` | `A/q4.json` | A | 0 |
| 1 | orchestrator auditor | Both pipelines, phase by phase: plumbing, calculation, judgement or prose | `A/orchestrators.json` | A | 0 |
| 1 | report auditor | Sample the archived reports: which sections are derivable from data | `A/reports.json` | A | 0 |
| 2 | computability verifier 1 | Every rung 1–3 row from Q1, Q2: does the cited file and column hold enough data? | `A/verify-1.md` | A | 1 |
| 2 | computability verifier 2 | The same for Q3, Q4, orchestrator and `report-` rows | `A/verify-2.md` | A | 1 |
| 2 | keep-remote challenger | Every rung 4–6 row: can a lower rung do it? | `A/challenge.md` | A | 1 |
| 2b | auditor concerned (only if needed) | Fix rows a verifier marked `wrong column` | its own part file | A | 2 |
| 3 | orchestrator | Apply verdicts; rank; write the backlog; ledger | `local-llm/docs/offload-backlog.md`, `local-llm/docs/build-status.md` | A | 2 |

Wave 1 is six agents in **one message** (C3's maximum); Wave 2 three. Every part file has
one owner. The quarters
are grouped by subject, so one auditor sees overlapping tasks together. They balance by
length: 727, 1,041, 1,078 and 785 lines.

**Deviation from the plan, recorded:** Design §3 lists a separate code auditor in Wave 1,
which would make seven, over C3's six. The code sweep is a handful of greps with a known
answer (C16), so you run it in Wave 0 and hand the result to every auditor as fact.

**Code sweep (Wave 0, bare, read-only)** → `A/code-sweep.md`:

```bash
grep -rnE 'anthropic|openai|generativelanguage|api\.(anthropic|openai|mistral|cohere)' src scripts local-llm frontend-demo/src --include='*.py' --include='*.sh' --include='*.ts' --include='*.tsx' --include='*.js'
grep -nE '\bclaude (-p|--bg|agents|stop)|claude --' scripts/chain.sh ospf
grep -rnE 'fetch\(' frontend-demo/src
grep -lE 'Agent tool|spawn' $(ls .claude/skills/*/SKILL.md | grep -v '/llm-')   # skills that fan out to remote agents
```

**Report words (Wave 0)** → `A/report-words.tsv` with columns `run`, `file`, `owner`,
`words`. `owner` is a skill name or `<pipeline>:<step>`. Nobody estimates tokens or prices
from memory.
- **C. difficile (`disease-explorer`).** Count the top-level `agents/*.md` only. Skip the
  `.json` twins, `p3-feasibility-parallel-partial.md` (already folded into
  `p3-feasibility.md`) and `agents/data/`. Map the files to owners:
  - `p1-admet` → `admet-predictor`, `p1-chemist` → `chemist`,
    `p1-clinical-landscape` → `clinical-landscape`, `p1-disease-modeler` → `disease-modeler`,
    `p1-ethnobotany` → `ethnobotany-expert`, `p1-target-profiler` → `target-profiler`
  - `p2-literature` → `literature-reviewer`, `p2-pathway` → `pathway-analyst`,
    `p2-repurposing` → `drug-repurposing-strategist`, `p2-safety` → `safety-pharmacologist`,
    `p2-sar` → `sar-analyst`
  - `p3-combos` → `combination-designer`, `p3-feasibility` → `clinical-feasibility-assessor`,
    `p3-ranker` → `candidate-ranker`
  - `debate-advocate` and `debate-integrator` → `disease-explorer:debate`.

  Map the run-root `.md` files as well: `disease-model`, `data-inventory` →
  `disease-explorer:step0`; `round1-*` → `:round1-synthesis`; `round2-synthesis` →
  `:round2-synthesis`; `debate-summary` → `:debate`; `final-ranking`, `consensus-report*` →
  `:final-synthesis`.
- **OM (`drug-discovery-pipeline`).** Split each transcript on `^# AGENT n:` and count each
  block. AGENT 1 → `chemist`, 2 → `cancer-researcher`, 3 → `ethnobotany-expert`,
  4 → `target-profiler`, 5 → `admet-predictor`, 6 → `disease-modeler`,
  7 → `pathway-analyst`, 8 → `safety-pharmacologist`, 9 → `drug-repurposing-strategist`,
  10 → `sar-analyst`, 13 → `candidate-ranker`, 14 → `combination-designer`,
  15 → `clinical-feasibility-assessor`. AGENT 11 and 12 → `drug-discovery-pipeline:debate`.
  Text before the first header → `drug-discovery-pipeline:<phase>`.
- **Per owner, `words_per_run`** = the mean over the runs in which it appears. An owner
  with no archived words (e.g. `natural-product-scout`, which neither run spawned) gets
  `null`, not 0.

### Wave 0 contract (`A/CONTRACT.md`): one row per atomic task

```json
{"id": "<skill-or-pipeline>-<nn>", "owner": "<skill> | <pipeline>:<step>",
 "task": "<one line, imperative>", "type": "lookup|filter|calculation|rubric_score|ranking|literature_retrieval|judgement|prose",
 "source": ".claude/skills/<name>/SKILL.md:L<from>-L<to>",
 "rung": 1, "mechanism": "<how: pandas filter / RDKit descriptor / GBM rank / SLM prompt / …>",
 "data": [{"file": "data/processed/<f>.csv", "columns": ["…"], "rows_measured": 0}],
 "knowledge_only": false, "target_module": "local-llm/<slice>/<file>.py", "phase": "A-J or -",
 "effort": "S|M|L", "risk": "<what could make the local version wrong>",
 "keep_remote_reason": null, "provenance": "remote-authored"}
```

- **Rung (C2):** 1 deterministic/lookup/Cypher; 2 classical ML or RDKit; 3 the GNN; 4 small
  LM; 5 synthesis LLM; 6 keep remote. A score, count, filter or traversal is never rung 4
  or above (plan §1).
- **`id`**: expert rows `<skill>-<nn>`; pipeline rows `<pipeline>-<step>-<nn>`; the report
  auditor's rows `report-<nn>`. Wave 3 folds them into the owner's row for the same task, or
  keeps them as their own rows.
- **`rows_measured`** = rows in which **every** cited column is non-empty.
- **`knowledge_only: true`** when the agent answers from training knowledge, not project
  data, as disease-explorer's "When NO project data exists" mode does. If no data source
  could supply it, it is rung 6. If one could, give the rung of the mechanism once the data
  exists, and name the scraper (`src/scrapers/…`) as the prerequisite (like the PubChem
  descriptor fetch). Wave 3 marks the row `blocked`.
- **Rung 6 rows:** `target_module` `-`, `phase` `-`, and `keep_remote_reason` required.
- **Effort** is build effort once the data exists. Missing data is the `blocked` status, not
  effort, so it is never counted twice.
- **Wave 3 adds** `words_per_run`, `saving`, `rank`, `prerequisite`, `archive` (the
  archived file holding the owner's output, for `/llm-expert-port` parity) and `status`
  (`not started`, `blocked: <prerequisite>`, `in progress`, `local (C16 pass <date>)`,
  `retired`). Builders and `/llm-expert-port` update `status`.
- **Literature retrieval** is a data task: an E-utilities query is rung 1. Classifying an
  abstract as support or refute is rung 2 or 4 (plan §12). Only the appraisal prose is 5.
- **Target modules** follow C11 and plan §11. Expert-specific calculators go in
  `local-llm/experts/<name>/compute.py` and an expert's own narrative in
  `local-llm/experts/<name>/prompt.py` (phase `-`, built by `/llm-expert-port`).
  Shared work goes to its tier:
  - ranking → `classical_ml/rank.py` (D)
  - safety rules → `classical_ml/safety.py` (H)
  - similarity → `classical_ml/compare.py` (H)
  - target clustering → `classical_ml/cluster.py` (H)
  - candidate retrieval → `subgraph/expand.py` (B)
  - entity resolution → `intake/linker.py` (C)
  - the pipeline's final synthesis prose → `synthesis/` (E)
  - score tabulation and conflict detection → `pipeline/` (F).
- **Effort:** S under a day, M 1–3 days, L longer or blocked on data.

## Agent Prompt Templates

Shared template:

```
You are the [ROLE] for the llm-offload-audit skill in the OSPF Ayurveda knowledge-graph
repo (branch local-llm-subproject; work in place, no worktrees, no git).

Read first: CLAUDE.md; local-llm/docs/agent-build-conventions.md (C1, C2, C9, C11, C16,
C17, C20); local-llm/local-ai-network-plan.md §1, §2, §5, §10, §11;
local-llm/data/offload-audit/[DATE]/CONTRACT.md (the row schema, frozen) and
code-sweep.md (facts; do not redo); [EXTRA READING].

You CLASSIFY work; you do not do it (C1). Never score, rank or assess a candidate
yourself, and never write analysis an expert agent would write. Count non-empty values
only: never filter or score data rows, never name candidates, never apply a threshold to
data, and never execute a command a pipeline skill tells its agents to run.

Task: [TASK BLOCK]

Owned file, the only path you may write: [OWNED FILE]
Forbidden: data/holdout/, data/processed-blinded-*/, any UNBLINDING file, everything
under data/reports/disease-explorer/diabetic-retinopathy/ (do not list it, grep it or
open it); edits to any skill, to data/ or to src/; git; installs; downloads; starting a
server; loading a model.
Commands: read-only, standard-library Python or shell, each under ~1 GB (class A, bare).
Read CSVs with csv.reader, streaming, only the columns you need (C20.6). Nothing here
needs the compute gate; if you think something does, put it in open_issues.
Cite a line range for every task and a measured row count for every data claim. Write
"unknown" rather than guess.

Checks (class A, bare): python3 -m json.tool [OWNED FILE] (JSON parts only)

End with exactly one JSON object:
{"agent": "[ROLE]", "files_written": [], "checks_run": [{"cmd": "", "exit": 0,
 "summary": ""}], "g_jobs_requested": [], "assumptions": [], "open_issues": [],
 "findings": ["<at most 10 headline facts>"]}
```

Task blocks:

- **expert auditor Qn** (`[EXTRA READING]`: its four `SKILL.md` files in full;
  `data/processed/` headers with `head -1`; `local-llm/data/graph/graph_node_index.csv`
  labels). For each skill, list every distinct thing the agent is asked to produce,
  and break each into atomic tasks of one type each. "Assess oral bioavailability", for
  example, splits into Lipinski counts from `ro5_violations`, `psa` and `rtb` (calculation,
  rung 1), a rule-based class (rung 1) and prose (rung 5). Give each its rung with the
  file, columns and **measured** non-empty row count. Look for rubrics and thresholds:
  - every threshold the skill **states** is computable (rung 1–2); record the threshold
    and its column, but never apply it to data
  - one it leaves to the agent's judgement is not; say so
  - a scoring rubric whose inputs are all columns is rung 1 even if the skill calls it
    "expert judgement".

  Mark `knowledge_only` honestly: much of `clinical-landscape` and `cancer-researcher` has
  no project data behind it. Write `{"skills": {name: {"lines": n, "tasks": [rows],
  "words_per_run": n|null}}}`, taking `words_per_run` from `report-words.tsv` by owner.
- **orchestrator auditor** (`[EXTRA READING]`: both pipeline `SKILL.md` files in full).
  For every step, make rows of `owner` `<pipeline>:<step>`. Disease-explorer's steps are the
  "Per-Agent Adaptation Overrides", Step 0 to Step 6, the mode variants, "Data Availability
  Handling" and "Saving Results". Drug-discovery-pipeline's are Step 0 to Step 6 and its
  modes (it has no adaptation, data-availability or saving sections). Classify a data
  discovery grep; do not run it. Tabulating a score matrix, routing questions, file saving and data
  discovery greps are plumbing (rung 1, `pipeline/`, F). Detecting conflicts from score
  gaps is rung 1–2. The devil's advocate and integrator are judgement: is any part a rule
  over the score matrix? The final synthesis is rung 5. Also count remote agent spawns per
  mode (context for the user and `/llm-eval`; not part of `saving`). Write `{"pipelines": {name: {"steps":
  [rows], "spawns": {"quick": n, "standard": n, "deep": n}}}}`.
- **report auditor** (`[EXTRA READING]`: `report-words.tsv`; the C. difficile run's
  `final-ranking.md`, `round1-raw-scores.md`, `consensus-report.md`, `scoring/p3_rank.py`,
  `scoring/p3_sens.py` and six `agents/p1-*`/`p2-*` files of your choice; one Phase 1 and
  one Phase 3 transcript from `data/reports/drug-discovery-pipeline/2026-06-15/`). For each
  report section type ("score table", "mechanism narrative", "data inventory", "ranking
  rationale", …), classify it as one of:
  - `derivable-from-data` (name file and column)
  - `derivable-from-computed-scores`
  - `judgement`
  - `knowledge-not-in-project-data`.

  Give each its share of words. Note the rung-1 precedent in `p3_rank.py`. Write
  `{"sections": [...], "precedents": [...], "rows": [rows with ids report-<nn>]}`. Quote no more than one
  sentence from any report: classify, do not copy.
- **computability verifier n** (C10; you wrote no row). For each assigned row of rung 1–3,
  open each cited file and confirm the columns exist. Count non-empty values with
  `csv.reader` and compare with `rows_measured`. Decide whether the data could support
  the task (e.g. `chembl_drug_indications.csv` is still the test run: 79 rows, not the
  ~2,500 of a full scrape). Write a table: id | verdict (ok | thin | absent | wrong column)
  | measured | note | suggested rung or prerequisite.
- **keep-remote challenger** (C10). For each rung 4–6 row, name the lowest rung that
  could do it with project data or a named scraper, or concede. Describe the mechanism;
  never demonstrate it on candidates. Write a table: id |
  current rung | proposed rung | mechanism | data | concede? — evidence only, no rhetoric.

## Serial Compute

**None — this skill runs no gated jobs.** Every command is a read, a `wc`, a grep or a
streaming `csv.reader` count, bare and well under 1 GB (C3). C20 still applies:

1. **Probe first (C20.1):** `python3 local-llm/tools/compute_lock.py probe` in
   Preconditions; record available GB, pressure and swap in the ledger entry.
2. **Nothing heavy, nothing started (C20.2, C20.8).** No agent loads a model, starts a
   server or runs anything that would need the gate. If one asks to, it is out of scope,
   and you record it as an open issue for the builder skill concerned.
3. **Leave nothing behind (C20.9):** end with `python3 local-llm/tools/compute_lock.py status`
   (expect `free`) and `pgrep -fl 'local-llm/'` (expect nothing). If Ollama is installed,
   `ollama ps` should list nothing; a listed model is not this skill's, so report it and
   leave `ollama stop <model>` to the user.

## Integration and Verification

1. Validate the parts: `for f in local-llm/data/offload-audit/<date>/*.json; do python3 -m json.tool "$f" >/dev/null || echo "bad $f"; done`.
2. Apply the Wave 2 verdicts:
   - `thin`/`absent` keeps the rung and adds the prerequisite (which scrape, which file);
     the row is ranked but marked `blocked`.
   - `wrong column`: send it back to its auditor (Wave 2b, SendMessage), then have the
     verifier re-check only those rows.
   - A challenger proposal is accepted only with data the verifier can check. Otherwise
     the row stays, and the challenger's best argument goes in its `risk`.
   - Fold `report-` rows into the owner's row for the same task (their evidence joins
     `data`); keep the rest as their own rows.
3. **Saving.** Per row, `saving` = the owner's `words_per_run` × (that row's share of the
   owner's rows), in thousands of words per run. Pipeline rows use their `<pipeline>:<step>`
   owner's words. If `words_per_run` is `null`, `saving` is `n/a`.
4. **Rank** by `saving` ÷ effort weight (S 1, M 2, L 4); ties go to the lower rung, then the
   lower risk. Rows with `n/a` saving rank after every measured row, ordered by effort and
   then rung. A `blocked` row ranks below every unblocked row with the same score.
5. Write **`local-llm/docs/offload-backlog.md`** (creates or updates; keep ids, statuses
   and `retired` rows):
   - A header: the date, the git revision, the totals per rung, and the share of
     archived words on rungs 1–3 (context for `/llm-eval`'s scorecard, which counts Backlog
     rows and weights them by `saving`).
   - `## Backlog`: one pipe table holding every row of rung 1–5, with exactly these columns:
     `rank | id | remote owner | task | type | rung | mechanism | target local module | phase | data (file:columns:n) | prerequisite | source | archive | effort | saving (k words/run) | risk | status`.
     For `/llm-eval`'s scorecard, an expert row (phase `-`) counts as local when its module
     exists and its status is `local (C16 pass <date>)`.
   - `## Keep remote, because`: every rung 6 row, each with its reason. These rows are not
     in the Backlog table.
   - `## Precedents and gaps`: `p3_rank.py`, knowledge-only gaps and the scrapers that
     would close them.
   - `## Top 5 for /llm-expert-port`.
6. Check only the Backlog table:
   `python3 -c "import re;s=open('local-llm/docs/offload-backlog.md').read().split('## Backlog',1)[1];s=re.split(r'\n## ',s,1)[0];print(sum(1 for l in s.splitlines() if l.startswith('|'))-2,'rows')"`.
   Confirm that every expert skill and both pipelines own at least one row (Backlog or
   Keep remote).

**Exit criterion:** every one of the sixteen experts and both pipelines is broken into
rows, each with a rung, a module and a verified or flagged data claim. Every rung 6 row
has a reason, and the backlog is ranked. When it fails: list the skills not covered and why
in the ledger, and ship the rest.

## Local-Only Proof

Does not apply: the output is a document, and no slice is built. The audit itself is
remote-authored analysis of skill text, tagged as such (C1). It runs no local model.
C16 applies later, to each `target local module` when `/llm-expert-port` or a builder
builds it. The backlog's `status` column records that proof when it happens.

## Outputs

- `local-llm/docs/offload-backlog.md` (creates or updates): the ranked table, the
  "keep remote, because" list, precedents, gaps and the top 5 for `/llm-expert-port`.
- `local-llm/data/offload-audit/<date>/` (creates): the contract, code sweep, word counts,
  auditor parts and reviews: the evidence behind every row. It is not git-ignored; it is
  small text, so the user decides whether to stage it.
- Ledger (C12): append `### <date> — llm-offload-audit` to `local-llm/docs/build-status.md`
  (create it with the C12 table if missing). Include row counts per rung, the share of
  words on rungs 1–3, the top 5, the probe figures, and "no gated job run".
- Tell the user:
  - the per-rung totals, as a box-drawn table
  - the top 5 with their modules
  - the keep-remote list in one line per row
  - the data gaps that block the most rows (the full ChEMBL scrape, PubChem descriptors)
  - the files ready to stage (C19).

  Next: `/llm-expert-port` with the top N, or the tier builder that owns the most rows.

## Guardrails

- Classify, never perform (C1). No row is filled from an auditor's own domain answer.
- Never read `data/holdout/`, `data/processed-blinded-*/`, `UNBLINDING*` files or anything
  under `data/reports/disease-explorer/diabetic-retinopathy/` (C17). Quote at most one sentence
  from any report.
- Edit no skill. Porting proposals go in the backlog; the existing skills change only with the
  user's approval, through `/llm-expert-port` (C5).
- Every number is measured in this run; no remembered token prices or row counts.
- No gated job, model, install or server (C20). Skills do not commit (C19).

Use the text that follows this command as the scope of this run — "full" (default), a subset of expert skills or one pipeline to re-audit, or "refresh" after a skill or data change:
