---
name: llm-expert-port
description: Port Claude expert skills (admet-predictor, candidate-ranker, …) to local code — calculators and lookups over project data, the skill's rubric as code, and a verified local-model narrative — keeping the remote agent's JSON output schema so each is a drop-in; parity is checked against archived remote output by a different agent, and hybrid routing is proposed, never applied without approval
when_to_use: After llm-offload-audit has written the backlog, to port named expert skills or the backlog's top N; again after an expert skill, its data or its backlog rows change, or when a parity verdict was "not yet"
allowed-tools: Bash Read Edit Write Agent SendMessage
---

First, reread these files to ensure you have full context:
1. `CLAUDE.md` at the project root
2. This skill file
3. `local-llm/docs/agent-build-conventions.md`. C1, C2, C4, C5, C7–C10, C16, C17, C19 and C20 matter most here
4. `local-llm/local-ai-network-plan.md` §1 ("LLMs do language, not arithmetic"), §5 (Tier 3 tasks, which own the shared work), §11
5. `local-llm/docs/offload-backlog.md` (from `/llm-offload-audit`): the rows, rungs, data, `archive` and `status` of each expert, and its "Top 5 for /llm-expert-port"
6. `.claude/skills/drug-discovery-pipeline/SKILL.md` lines 97–116 (the JSON every remote expert returns) and `.claude/skills/disease-explorer/SKILL.md` lines 31–142 (per-agent adaptation overrides) and 374–396 (the same schema, plus `target_disease`, `evidence_basis`, `data_gaps`)
7. The `SKILL.md` of every expert in this batch, in full; `src/holdout/README.md`
8. If they exist: `local-llm/synthesis/CONTRACT.md` and `verify.py` (`verify_text`, from `/llm-synthesis-builder`), `local-llm/runtime/client.py`, `local-llm/config/models.json`, `local-llm/docs/build-status.md`

## Role

You are the **expert-port orchestrator**. For each expert skill in the batch, a porter builds
`local-llm/experts/<name>/` (creates). It returns **the remote agent's JSON**: the
disease-explorer schema, which is the drug-discovery-pipeline schema plus `target_disease`,
`evidence_basis` and `data_gaps`. So a pipeline can take the local JSON where it took the
remote one. Rubric scores come from data and code, prose comes from a local model over the
computed JSON, and anything the data cannot support is **escalated, not guessed**. A
**different** agent then checks parity against archived remote output (C10). You run the
narrative G jobs, update the backlog and write a *proposed* hybrid routing. **You never edit
an expert skill or a pipeline skill without the user's explicit approval** (C5).

**What the archive holds** (measured 2026-12-02; it decides how parity works). Most scores
sit in markdown tables, but some C. difficile agent files also hold fenced JSON blocks:
`agents/p1-disease-modeler.md` (line 665) has ten candidates in the remote schema, and
`p2-safety.md`, `p2-pathway.md` and `p2-sar.md` use their own shapes. The oral mucositis
transcripts hold none.
- **C. difficile** (`data/reports/disease-explorer/clostridioides-difficile/2026-08-17/`):
  - Phase 1 scores are in `round1-complete-scores.md`, "COMBINED SCORE MATRIX", with columns
    Chemist, Clinical, Target, ADMET, Disease, Ethno over 10 candidates.
  - Each expert's reasoning is in `agents/p1-*.md`, `p2-*.md` and `p3-*.md`.
  - `agents/p2-literature.json` and `p2-repurposing.json` use their own keys (for example
    `evidence_scores_final`).
  - The ranker's scores were computed in `scoring/p3_rank.py`.
  - C. difficile is **not a graph disease**, so only disease-independent calculations (such as
    descriptors) can be compared there.
- **Oral mucositis** (`data/reports/drug-discovery-pipeline/2026-06-15/`): one block per agent
  under `# AGENT n:` in the four transcripts, each with a summary table. For example, AGENT 5
  (ADMET, phase 1, line 557) has "Summary Table: ADMET Verdicts": Candidate | Verdict | Score.
  The AGENT number → skill map is in `.claude/skills/llm-offload-audit/SKILL.md`, "Report words".
- **Diabetic retinopathy is excluded in full** (C17), as in `/llm-offload-audit` and
  `/llm-distill-dataset`.

**Disease context is configuration.** disease-explorer's adaptation overrides change the rubric
per disease. The C. difficile ADMET agent applied a "CDI ADMET inversion" (header of
`agents/p1-admet.md`): luminal action, where poor absorption is good. Each local expert takes
`--context` from its `contexts.json`, and parity runs use the archived run's context.

### Portability starting point: confirm against the backlog

Read from each `SKILL.md` and `data/processed/` headers on 2026-12-02. The backlog's verified
rows override this table.

| Expert | Lines | Looks | Computable today from | Stays judgement or literature | Archived for parity |
|---|---|---|---|---|---|
| `admet-predictor` | 237 | mostly computable | `chembl_approved_drugs.csv` `molecular_weight, alogp, hba, hbd, psa, rtb, ro5_violations, qed_weighted, smiles` → Lipinski, Veber, GSK 4/400, Pfizer 3/75, tiers A–F (L130–L140); RDKit alerts from `smiles` | delivery "rescue" | CDI matrix ADMET; OM AGENT 5 |
| `chemist` | 175 | mostly computable | the same descriptors; RDKit QED and Tanimoto | structural reading | CDI matrix Chemist; OM AGENT 1 |
| `natural-product-scout` | 166 | mostly computable | `pubchem_phytochem_target_interactions.csv` (60,521), `phytochem_imppatid_pubchem_id_url.csv`, IMPPAT JSON vs the 109 OM genes | scaffold "privilege" | **none** (no run spawned it): schema check only |
| `drug-repurposing-strategist` | 219 | mostly computable | target overlap from `chembl_drug_targets.csv`, `drugbank_drug_targets.csv`, `ttd_drug_target_genes.csv` vs `disgenet__OM_*.csv` | repositioning rationale | CDI `p2-repurposing.{md,json}`; OM AGENT 9 |
| `candidate-ranker` | 195 | mostly computable | weighted MCDA over other experts' JSON (weights L29–L42; aggregation L115); MW > 1000 disqualifier | the dimension scores it consumes | CDI `p3-ranker.md` and `scoring/p3_rank.py`; OM AGENT 13 |
| `target-profiler` | 229 | mixed | DisGeNET `gdaScore` and PMIDs; target counts; `local-llm/data/predictions/gnn_predicted_targets.csv` | druggability | CDI matrix Target; OM AGENT 4 |
| `pathway-analyst` | 341 | mixed | OM-gene coverage per candidate | cascade reasoning | CDI `p2-pathway.md`; OM AGENT 7 |
| `sar-analyst` | 149 | mixed | RDKit Murcko scaffolds, analog sets | modification ideas | CDI `p2-sar.md`; OM AGENT 10 |
| `safety-pharmacologist` | 217 | mixed | `chembl_drug_warnings.csv` (9 rows), `chembl_drug_metabolism.csv` (1,433), `withdrawn_flag` | population risk | CDI `p2-safety.md`; OM AGENT 8 |
| `combination-designer` | 209 | mixed | target complementarity sets | synergy | CDI `p3-combos.md`; OM AGENT 14 |
| `ethnobotany-expert` | 233 | mixed | `medicinal_plants_with_uses.csv`, `imppat_plant_therapeutic_uses.json` | traditional reasoning | CDI matrix Ethno; OM AGENT 3 |
| `disease-modeler` | 238 | mixed | phase mapping, given a phase→gene table (OM: 109 DisGeNET genes) | the disease model itself | CDI matrix Disease; OM AGENT 6 |
| `literature-reviewer` | 162 | mostly literature | PMIDs on DisGeNET and TTD rows; E-utilities retrieval is rung 1 (a data host, C16) | evidence levels 1a–7 (L18–L30), verdict | CDI `p2-literature.{md,json}` |
| `clinical-landscape` | 263 | mostly judgement | `max_phase`, `first_approval`, `chembl_drug_indications.csv` (79-row test run) | trials, competition | CDI matrix Clinical |
| `cancer-researcher` | 426 | mostly judgement | indications and mechanisms (test run) | oncology precedent | OM AGENT 2 |
| `clinical-feasibility-assessor` | 172 | mostly judgement | `max_phase`, `withdrawn_flag`, `first_approval` | regulation, cost | CDI `p3-feasibility.md`; OM AGENT 15 |

Shared work belongs to a tier, as the backlog's target modules say: ranking goes to
`classical_ml/rank.py`, safety rules to `safety.py`, similarity to `compare.py`. A porter calls
a tier module by path when it exists. Only when it does not, the porter implements the minimal
rule locally and records the row for that tier's builder. Write `<date>` literally.
`X` = `local-llm/experts`.

## Preconditions

```bash
ls local-llm/docs/offload-backlog.md                     # else /llm-offload-audit (C7)
ls data/reports/disease-explorer/clostridioides-difficile/2026-08-17/round1-complete-scores.md data/reports/drug-discovery-pipeline/2026-06-15/
ls data/processed/chembl_approved_drugs.csv local-llm/data/graph/graph_node_index.csv
ls local-llm/synthesis/verify.py local-llm/runtime/client.py local-llm/config/models.json 2>&1   # narrative step possible?
./venv/bin/python -c "import rdkit" 2>&1                 # experts that need RDKit (chemist, sar-analyst, admet alerts)
ls -d local-llm/experts/*/ 2>&1                          # re-run: keep passing files; keep PARITY.md history
command -v ollama && ollama ps                           # a listed model → ollama stop <model>, check again
python3 local-llm/tools/compute_lock.py probe
python3 local-llm/tools/compute_lock.py status           # expect: free
```

- **Scope.** The text after the command names the experts, or `top N` (taken from the backlog's
  "Top 5" and then by rank). **At most 5 experts per batch**: five porters plus the
  parity-tooling author is C3's six. Larger requests are run in batches, one after another.
- **No venv or RDKit** (C14): ask before creating the venv or installing RDKit, stating the
  size. Until then, port only experts that need no RDKit, or leave those fields escalated.
- **Server down** (narrative step only): start it only as `local-llm/runtime/SERVER.md`
  records, with `start_server.sh` (C20.8).
- **No `verify.py` or no runtime:** port anyway. `assessment` is rendered from a template (rung
  1), and the narrative step waits for `/llm-synthesis-builder` and `/llm-runtime-setup`.

## Parallel Agent Plan

| Wave | Agent | Task | Owned files (all creates) | Class | Depends on |
|---|---|---|---|---|---|
| 0 | orchestrator | Probe; pick the batch; copy each expert's backlog rows; write the contract and shared helpers | `X/CONTRACT.md`, `X/schema.py`, `X/common.py`, `X/BATCH-<date>.json` | A | backlog |
| 1 | porter ×1–5 (one per expert) | Port one expert | `X/<name>/` except `PARITY.md` and `parity/` | A, then C | 0 |
| 1 | parity-tooling author | Archive extractors and parity metrics | `X/parity_lib.py`, `X/extract_archive.py`, `X/tests/test_parity_lib.py` | A | 0 |
| 2 | parity checker ×1–5 (a fresh agent per expert, never its porter) | Extract archived scores, run the local expert on the same candidates, compare, judge disagreements | `X/<name>/PARITY.md`, `X/<name>/parity/` | A, then C | 1 |
| 2 | port reviewer | C10, C1 audit of every `compute.py`, `rules.json` and `prompt.py` | `X/REVIEW-<date>.md` | A | 1 |
| 3 | porters (SendMessage), then the same checkers | Fix `remote right` items and review `error`s; the checker re-runs only the changed candidates | as Waves 1–2 | A, C | 2 |
| — | orchestrator | Serial Compute: narratives, smallest model first | `X/<name>/out/` | G | 3 |
| 4 | orchestrator | Backlog statuses; the routing proposal; ledger | `local-llm/docs/offload-backlog.md`, `X/ROUTING-PROPOSAL.md`, `local-llm/docs/build-status.md` | A | serial |

Wave 1 is up to six agents in one message, and so is Wave 2.

### Wave 0 contract (`X/CONTRACT.md`; `X/schema.py` and `X/common.py` are stdlib, shared, orchestrator-owned per C5)

- **CLI**: `run.py --candidates "<a>;<b>" | --candidates-file <txt> --disease "<name>"
  --context <id from contexts.json> [--narrative none|model] [--model <tag>] [--num-ctx N]
  --out <json> [--dry-run]`. `--num-ctx` is passed on every model call (C20.4).
- **Output**: exactly the remote keys `agent`, `target_disease`, `candidates[{name, score,
  confidence, evidence_basis, assessment, strengths, concerns, key_data_points}]`,
  `cross_cutting_observations`, `strongest_candidate`, `biggest_concern`,
  `question_for_other_agents` and `data_gaps`. Add **one** key, `local_provenance`, holding:
  `expert`, `version` (SHA-1 of the slice files), `backlog_ids`, the `rung` of each field,
  `context`, and per candidate `node_keys`, `inputs_coverage`, `escalate` and
  `escalate_reasons`, plus `narrative {model, verify_pass}`. `schema.py --check <json>`
  enforces it.
- **Field rules** (C1, C2):
  - `score` (0–10) is the skill's rubric as code. Every threshold sits in `rules.json` with
    its `SKILL.md` line. A missing input makes `score` null and sets `escalate`.
  - `confidence` comes from input coverage: ≥ 0.8 `high`, ≥ 0.5 `moderate`, else `low`.
  - `evidence_basis` is `data-backed` or `mixed`, never `knowledge-based`. A local expert has
    no knowledge, so such a candidate escalates.
  - `strengths`, `concerns` and `key_data_points` are fired rules rendered with their value
    and `file:column`.
  - `assessment` is two or three sentences from `prompt.py` through the runtime client, kept
    only if `verify_text` passes against an `Allowed` built from this JSON. Otherwise it is
    a template sentence.
  - `strongest_candidate` = the arg-max score. `biggest_concern` = the most frequent `error`
    concern rule. `question_for_other_agents` = a template naming the largest missing input.
    `data_gaps` = the missing columns and rows, counted.
- **`common.py`**: streaming `csv.reader` that keeps only the named columns (C20.6);
  `resolve(name) -> [label/node_key]` against `graph_node_index.csv`, using goldlib
  normalisation (all matches kept; an unresolved name stays unresolved); `coverage()`;
  provenance helpers.

## Agent Prompt Templates

Shared template:

```
You are the [ROLE] agent for the llm-expert-port skill in the OSPF Ayurveda
knowledge-graph repo (branch local-llm-subproject; work in place, no worktrees, no git).

Read first: CLAUDE.md; local-llm/docs/agent-build-conventions.md (C1, C2, C4, C5, C9,
C10, C16, C17, C20); local-llm/local-ai-network-plan.md §1, §5; the frozen contract
local-llm/experts/CONTRACT.md, schema.py, common.py and BATCH-[DATE].json (edit none);
[EXTRA READING].

Task: [TASK BLOCK]

Owned files, the only paths you may create or edit: [OWNED FILES]
Forbidden: data/holdout/, data/processed-blinded-*/, any UNBLINDING file, everything under
data/reports/disease-explorer/diabetic-retinopathy/ (do not list, grep or open it); writes
to data/; every .claude/skills/ file (proposals go in open_issues); other slices under
local-llm/ (call their code by path, never edit it); local-llm/config/models.json;
local-llm/docs/; requirements.txt; every file another agent owns; git; installs; starting
or stopping Ollama or a server; loading a model.
C1: you build the expert; you never act as it. Put no score, verdict, candidate list or
domain fact into code unless it is in the expert's SKILL.md (cite the line) or computed
from a data/processed/ row. What neither supports is escalated. Code is Python 3,
standard library plus RDKit where the expert needs it; import RDKit, the runtime client
and other slices lazily and by path (local-llm is not a package).
A script under ~1 GB may run bare. Run anything that reads the large CSVs or RDKit over
many molecules once through the gate, recording its peak (C4, C20):
python3 local-llm/tools/compute_lock.py run --name expert-[NAME]-<step> --class c --need-gb 1 --timeout 900 --admit-timeout 600 -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 OMP_NUM_THREADS=4 ./venv/bin/python <script> <args>
Exit 75 or 99: make it leaner (fewer columns, stream, batch) or report; never retry it
unchanged, never run it bare. A narrative run loads a model: do not run it; put the
full gate command in g_jobs_requested.

Checks (class A, bare): python3 -m py_compile [YOUR .py FILES]; python3 -m unittest [YOUR TEST FILES]

End with exactly one JSON object:
{"agent": "[ROLE]", "files_written": [], "checks_run": [{"cmd": "", "exit": 0,
 "summary": ""}], "g_jobs_requested": [], "assumptions": [], "open_issues": []}
```

Task blocks:

- **porter for [NAME]** (`[EXTRA READING]`: `.claude/skills/[NAME]/SKILL.md` in full; its
  backlog rows in `BATCH-<date>.json`; the `head -1` of every file those rows cite; the
  disease-explorer adaptation override for this expert, if any). Write:
  - `PORT.md`: a table of `SKILL.md` line range | task | rung | function, or `escalate` with
    the reason, | backlog id. Every task the skill asks for gets a row.
  - `rules.json`: thresholds, weights and tier criteria copied with line numbers.
  - `contexts.json`: at least `default`, plus each context an archived run used (for
    `admet-predictor`: `topical`, `systemic` and the CDI `luminal` inversion). Each context
    is a rule override, cited to the override text or the archived file header.
  - `compute.py`: lookups and calculators per `PORT.md`, streaming.
  - `prompt.py`: the narrative prompt. Its input is the computed JSON only; its instructions
    are "use only these values; two or three sentences; no names or numbers not given".
  - `run.py`, per the CLI.
  - `tests/test_[NAME].py`: one test per rule on hand-built rows; a `--dry-run` that loads no
    model; `schema.py --check` on the output.

  Then run `run.py --narrative none` once through the gate on the OM candidates of the backlog
  `archive` row, and report coverage and escalation counts.
- **parity-tooling author**: `parity_lib.py`, stdlib: Spearman ρ, Kendall τ-b, top-3 overlap,
  mean absolute difference, and Cohen's κ for verdict classes, each returning `n`.
  - Write `extract_archive.py --expert <name> --out <dir>`, which writes `remote.json`:
    `[{run, disease, source_file, lines, candidate, score, verdict, confidence}]` with numbers
    and names only, no prose.
  - Parsers:
    - (a) the C. difficile combined matrix, mapping columns to experts
    - (b) markdown tables with a `Score`, `Composite` or `Verdict` column inside an OM
      `# AGENT n:` block, using the AGENT map from `llm-offload-audit`
    - (c) `p2-literature.json` and `p2-repurposing.json`
    - (d) a per-expert `parity/archive_map.json` override (file, line range, column), which
      checkers write when the other parsers miss.
    - (e) fenced `json` blocks inside an agent `.md` file. A block in the remote schema is
      preferred over any table for that expert.
  - Use `goldlib.is_forbidden` (`local-llm/eval/gold/goldlib.py`, if it exists) or an
    equivalent check on every path.
  - Tests: synthetic tables, plus row counts on the two real files.

Wave 2 template: the same header, then one of:
- **parity checker for [NAME]**: "You did not port [NAME]; judge the artefacts, not the
  porter's account of them.
  - Run `extract_archive.py` for [NAME]. Where it misses, write `parity/archive_map.json`
    with line citations.
  - Resolve every archived candidate with `common.resolve`; list the unresolved ones.
  - Through the gate, run `run.py --narrative none` per archived run, with that run's disease
    and context, into `parity/local-<run>.json`. Run C. difficile only for disease-independent
    fields.
  - Compute the `parity_lib` metrics per run. With n < 8 they are reported but not decisive.
  - For every candidate with |Δscore| ≥ 2 or a different verdict class, open the data row
    (`file:row`) and judge it:
    - `local right`: the data supports local
    - `remote right`: local misread the data or lacks a `SKILL.md` rule → an `error` for the
      porter
    - `remote used knowledge`: the remote claim has no project data behind it → escalate
    - `undetermined`.

    Use project data, never your own domain view (C1).
  - Write `PARITY.md`: n, unresolved names, metrics, the disagreement table, `schema.py
    --check` results, and a verdict per field and overall:
    - `drop-in`: no `remote right`, no escalation on the archived candidates, and ρ ≥ 0.6
      where n ≥ 8
    - `hybrid`: no `remote right`, but some fields or candidates escalate
    - `not yet`: any unresolved `remote right`, or an invalid schema
    - `no archive: schema only`.

  Quote no report prose. Add `"findings": []`."
- **port reviewer**: "Audit every `X/<name>/` in this batch for C1:
  - a hard-coded score, candidate or domain fact with no `SKILL.md` line or data row
  - a threshold whose cited line does not say it
  - a judgement task marked as computed
  - non-streaming reads, RDKit over all 3,276 drugs at once, or imports at module top.

  Run every test and `--dry-run`. Write a table: item | severity | problem | evidence | fix.
  Add `"findings": []`."

## Serial Compute

**Probe first (C20.1):** `python3 local-llm/tools/compute_lock.py probe`. Record available GB,
pressure and swap; stop if pressure is critical. The class C parity runs above are the agents'
jobs (`--need-gb 1`, through the gate, at most three at once by the gate's rule). If one is
killed for footprint, make the script leaner first (fewer columns, smaller batches); only the
leaner script is re-run, once, with `--need-gb` = the logged peak + 0.5. Otherwise report.

**Narratives: climb, do not leap (C20.5).** These need `local-llm/synthesis/verify.py` and the
runtime client; without them, skip this step and record it. Each job runs every expert of the
batch serially, with one model:

| Job | Class | Gate command | Expected | If refused (75) or killed (99) |
|---|---|---|---|---|
| expert-narrative-small | g | `python3 local-llm/tools/compute_lock.py run --name expert-narrative-small --class g --need-gb <p_intake + 0.5> --timeout 2400 --admit-timeout 600 --also-measure ollama --on-exit "ollama stop <intake tag>" -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 ./venv/bin/python local-llm/experts/run_batch.py --batch local-llm/experts/BATCH-<date>.json --narrative model --model <intake tag> --num-ctx 4096 --out-suffix small` | 5–20 min | Rules below |
| expert-narrative-synth (only if needed) | g | `python3 local-llm/tools/compute_lock.py run --name expert-narrative-synth --class g --need-gb <p_synthesis + 0.5> --timeout 3600 --admit-timeout 600 --also-measure ollama --on-exit "ollama stop <synthesis tag>" -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 ./venv/bin/python local-llm/experts/run_batch.py --batch local-llm/experts/BATCH-<date>.json --narrative model --model <synthesis tag> --num-ctx 8192 --out-suffix synth` | 10–40 min | Rules below |

- **`run_batch.py`** (orchestrator-owned, written after Wave 3, stdlib): calls each expert's
  `run.py` in turn, writing `X/<name>/out/<run>-<suffix>.json`.
- **Model sizes.** `<p_role>` is the registry `peak_gb` for that role. The smaller registered
  model runs first. The synthesis model runs only if the small one produced any
  `verify_pass: false` or invalid assessment, and only if the probe shows available ≥
  `<p_synthesis>` + 2.5. Otherwise record `not attempted (available X GB)`.
- **75:** record `not run: gate refused`; the assessments stay template sentences.
- **99 footprint:** the registry peak is stale; report it, and run `/llm-model-bakeoff` to
  re-measure. **99 timeout:** report the tokens/s; one re-run with a measured timeout, or
  report. **99 swap, pressure or low memory:** stop and report.
- Never re-submit unchanged; never run bare.

**Leave nothing behind (C20.9).**

```bash
ollama ps                                             # expect: no model listed (between the two jobs too)
python3 local-llm/tools/compute_lock.py status        # expect: free
pgrep -fl 'local-llm/'                                # expect: nothing
[ -f local-llm/data/runtime/memory_log.jsonl ] && python3 -c "import json;[print(r['name'],r.get('peak_gb'),r.get('duration_s'),r.get('exit'),r.get('kill_reason') or r.get('refused_reason')) for r in map(json.loads,open('local-llm/data/runtime/memory_log.jsonl')) if r['name'].startswith('expert-')]"   # absent when no gated job ran
```

## Integration and Verification

```bash
python3 -m unittest discover -s local-llm/experts/tests -v
for d in local-llm/experts/*/; do [ -d "$d/tests" ] && python3 -m unittest discover -s "$d/tests"; done
for f in local-llm/experts/*/parity/local-*.json local-llm/experts/*/out/*.json; do python3 local-llm/experts/schema.py --check "$f" || echo "INVALID $f"; done
grep -l 'Verdict' local-llm/experts/*/PARITY.md
```

Then, as the only editor of shared files (C5):
1. **Backlog.** For each ported row in `local-llm/docs/offload-backlog.md`, set `status`:
   - `local (C16 pass <date>)`: module present, Local-Only Proof passed, and the parity verdict
     for that row's field is `drop-in` or `hybrid`
   - `in progress: parity not yet (PARITY.md)`, or `in progress: escalates`
   - leave the ids alone.
2. **`X/ROUTING-PROPOSAL.md`.** For each expert: the verdict; which fields run locally; the
   escalation rule ("run local first; spawn the remote [NAME] agent only for candidates with
   `escalate: true` or fields judged `remote used knowledge`, passing it the local JSON"); and
   the exact proposed text for the spawn step of `disease-explorer` (Step 1/3) and
   `drug-discovery-pipeline` (Step 1/3/5). Each is a proposal: **show it to the user and
   ask**. Make the edits only after an explicit yes. Record the approval and the diff in the
   ledger. With no yes, change nothing.
3. **Exit criterion:**
   - every expert in the batch has `run.py` output that passes `schema.py --check` on its
     archived candidates under the C16 environment
   - a `PARITY.md` with a verdict, written by an agent other than the porter
   - its backlog rows updated, and the routing proposal written.

   The batch passes; an expert with `not yet` does not, and the batch says so.

**When it fails:** a `remote right` goes back to the porter, and the checker re-runs only the
changed candidates. A schema failure blocks that expert. An expert with nothing computable for
its archived candidates is recorded as `hybrid`, with escalation as the default. Never inflate
it to `drop-in`.

## Local-Only Proof

```bash
grep -rnE 'anthropic|openai|generativelanguage|api\.(anthropic|openai|mistral|cohere)' local-llm/experts/   # expect nothing
```

Every parity run and narrative job above runs with remote keys unset and remote hosts
unreachable (C16), so a clean `parity/local-*.json` is the proof for that expert. The
literature reviewer's E-utilities calls (if ported) go to a data host. List that host in
`PARITY.md`, and run that one smoke without the proxy trap, noting why. Record each result in
the ledger and the backlog status.

## Outputs

- `local-llm/experts/` (creates): `CONTRACT.md`, `schema.py`, `common.py`, `parity_lib.py`,
  `extract_archive.py`, `run_batch.py`, `BATCH-<date>.json`, `REVIEW-<date>.md`,
  `ROUTING-PROPOSAL.md`, and `tests/`. Per expert: `PORT.md`, `rules.json`, `contexts.json`,
  `compute.py`, `prompt.py`, `run.py`, `tests/`, `PARITY.md`, `parity/` and `out/`.
- `local-llm/docs/offload-backlog.md`: statuses only.
- Ledger (C12): append `### <date> — llm-expert-port`: the batch, verdicts, the escalation
  share, the largest peak GB, every refusal or kill, local-only results, and whether routing
  was approved.
- Tell the user:
  - a box-drawn verdict table (expert | verdict | ρ (n) | escalates | local fields)
  - the routing proposal, and the question whether to apply it
  - the next batch from the backlog
  - the files ready to stage (C19).

## Guardrails

- Build the expert; never be it (C1). Every number comes from data or a cited `SKILL.md`
  rule. A gap escalates; it is never filled from an agent's knowledge.
- The output keeps the remote schema exactly, plus `local_provenance`. Parity is judged by a
  different agent against data rows (C10).
- Edit no `.claude/skills/` file unless the user approves the shown diff. Edit the backlog's
  statuses only (C5). Never read the diabetic-retinopathy run or held-out data (C17).
- C and G work goes through the gate; the smaller model goes first; one model is resident at
  a time; a refusal or kill means reduce or report; nothing is left loaded (C20). Agents load
  no model and start no server (C20.8). Skills do not commit (C19).

Use the text that follows this command as the batch — up to five expert skill names (e.g. `admet-predictor candidate-ranker`), `top N` from the offload backlog, or `parity <name>` to re-check one expert:
