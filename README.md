# About this project

## Objective
The purpose of this project was to build a knowledge graph integrating pathways from Ayurveda and Western medicine relevant to the treatment of Oral Mucositis or Stomatitis (OM). It was created by Smiti Mittal under the mentorship of Dr. Nibedita Rath to aide the Open Source Pharma Foundation (OSPF)'s ongoing efforts to repurpose Ayurvedic formulations. The graph provides insights into possible mechanisms of action for existing use-cases of the included Ayurvedic formulations and can be used to generate novel hypotheses. We hope this project adds to the relatively new field of literature understanding Ayurvedic medicine through a data-driven, scientific lens.

---

## Summary

This is a **drug repurposing engine for Oral Mucositis (OM)** - a painful side effect of chemotherapy that currently has only 4 approved treatments. It finds existing compounds, both pharmaceutical drugs and Ayurvedic plant-derived compounds, that could treat OM.

The project bridges two medical traditions:

- The **Western pharmacology side** has 3,276 approved drugs with known molecular targets, mechanisms, and safety data (from ChemBL, DisGeNET, DrugBank, TTD)
- The **Ayurvedic medicine side** has formulations containing plants with 60,000+ documented phytochemical-protein interactions (from IMPPAT, PubChem, MedPlant DB)
- The **Neo4j knowledge graph** connects them through shared molecular targets and genes

The core hypothesis: if an Ayurvedic plant compound hits the same protein target as an approved drug that treats inflammation, and that protein is linked to OM through gene-disease associations, then that compound is a repurposing candidate worth investigating.

### What this enables

- **Drug repurposing** - Surface hundreds of candidates from 3,276 approved drugs by querying which ones target OM-associated genes
- **Scientific validation of Ayurvedic formulations** - Trace the path from formulation -> plant -> phytochemical -> protein target -> OM-associated gene, giving traditional medicine a molecular-level evidence base
- **Research prioritization** - Rank candidates by target relevance, safety profile, and drug-likeness instead of testing compounds randomly
- **Network pharmacology** - Analyze whether a multi-compound Ayurvedic formulation's ingredients work synergistically across multiple OM pathways

In short, this project translates *"this plant has been used in Ayurveda for mouth sores for centuries"* into *"this plant contains compound X, which inhibits protein Y, which is overexpressed in oral mucositis tissue, and approved drug Z works through the same mechanism"* - turning traditional knowledge into testable scientific hypotheses.

---

## Repository Overview
The project started with Oral Mucositis. The multi-agent analysis pipeline built on top of the knowledge graph has since been generalised to any condition. See [Conditions examined so far](#conditions-examined-so-far) at the bottom of this file for every condition analysed and links to its reports.

| Location | Contents |
|---|---|
| [`src/scrapers/`](src/scrapers/) | One self-contained module per data source (ChemBL, DisGeNET, IMPPAT, PubChem, BSI Medicinal Plant Database, Open Targets). Each scrapes its source and writes Neo4j-ready files to `data/processed/` |
| [`src/analysis/`](src/analysis/) | Analysis code: dataset statistics, Neo4j CSV validation, and the quantitative follow-on modules written for individual condition reports (see [Follow-on analysis code](#follow-on-analysis-code)) |
| [`src/holdout/`](src/holdout/) | Tooling for blinded benchmark runs: redact a condition's known treatments from the data, run the pipeline, then score what it rediscovered |
| [`src/integration/`](src/integration/), [`src/RAG/`](src/RAG/), [`src/utils/`](src/utils/) | Cross-source mapping (ChemBL to IMPPAT), graph-aware retrieval, and shared helpers |
| [`scripts/`](scripts/) | Standalone CLI tools, data backfill scripts, report export ([`export_paper.sh`](scripts/export_paper.sh)), and Neo4j setup. [`scripts/cypher_scripts/`](scripts/cypher_scripts/) holds the numbered Cypher scripts that load the data into Neo4j, plus example analysis queries. `./ospf help` lists every script in `scripts/` as a command |
| [`data/raw/`](data/raw/) | Original input files that were not scraped (do not modify) |
| [`data/processed/`](data/processed/) | Cleaned, Neo4j-ready CSV/JSON/TSV files. Some processed files have no raw counterpart, because the scraper formats the data and writes it straight to the processed file |
| [`data/analysis/`](data/analysis/) | Oral Mucositis analyses and consensus reports, written before the per-condition report layout existed |
| [`data/reports/`](data/reports/) | Multi-agent pipeline output, one folder per condition and run (see [Analysis and report generation](#analysis-and-report-generation)) |
| [`data/holdout/`](data/holdout/) | Answer keys for blinded benchmark runs |
| [`.claude/skills/`](.claude/skills/) | The pipeline orchestrators and the domain-expert role definitions the pipeline's agents work from |
| [`frontend-demo/`](frontend-demo/) | The web application deployed on Vercel (see [Web application](#web-application)) |
| [`local-llm/`](local-llm/) | Plans for running the analysis against the graph with local models instead of cloud calls |
| [`docs/`](docs/) | Database notes, setup guides, research notes, roadmap and todos |

---

## Data Sources
### Ayurvedic Formulation Data
This contains ayurvedic formulation-plant species-phytochemical data and was provided by Dr. Nibedita Rath. We used the plant composition provided by her. The phytochemicals in this original dataset were not used. Instead, we scraped phytochemical data from the IMPPAT database described below.

### DisGeNET
This provides gene-drug associations compiled from several sources. For this project, our raw data was the download of all gene-drug associations for 'Oral Mucositis' and 'Stomatitis.' This can be downloaded from here: https://www.disgenet.org/browser/0/1/1/C1568868::C0038362/_a/_b./ in .xlsx format.

### DrugBank
This contains information on the therapeutic targets of various drugs. We used it to extract the drug targets of existing drugs for 4 indications similar to Oral Mucositis. Raw data is not available since it was scraped from the web programmatically.

### Indian Medicinal Plants, Phytochemistry And Therapeutics (IMPPAT)
This contains information on the phytochemicals in different plant parts and therapeutic uses of plants commonly used in Indian Ayurveda. Raw data is not available since it was scraped from the web programmatically.

### PubChem
We used PubChem to extract information on the chemical-gene and chemical-protein interactions associated with each phytochemical. For a given phytochemical-target interaction, if a protein and gene form are both listed, the interaction is represented as phytochemical-targets->protein, and gene-translates->protein. If only a gene form is mentioned, the interaction is represented as the phytochemical-targets->gene.
We could not find a simple way to determine through webscraping whether a given phytochemical-target interaction takes place at the protein level or by interference in transcription and translation (epigenetic level). So, a mapping from a phytochemical to a protein target may mechanistically be mediated by the corresponding gene. This information is not captured with full accuracy in the knowledge graph.
The compiled chemical-target interaction data is available in data/processed/pubchem_phytochem_target_interactions.csv and data/processed/pubchem-target-interactions/.

### Therapeutic Target Database (TTD)
This contains information on the therapeutic target genes of various drugs. We used it to extract the drug targets of existing drugs linked to Oral Mucositis. The data was compiled through manual search on the TTD website and is available at data/processed.

### ChemBL
Approved drugs and natural products, with their mechanisms, targets, indications, warnings and bioactivities. Scraped by `src/scrapers/chembl/` into the `chembl_*.csv` files in data/processed.

### BSI Medicinal Plant Database
Medicinal plants and their therapeutic uses, from the Botanical Survey of India. Scraped by `src/scrapers/medplant/` into data/processed/medicinal_plants_with_uses.csv.

### Open Targets
Gene-disease associations, used in place of DisGeNET for conditions where the DisGeNET API requires a key the project does not have (so far, diabetic retinopathy and related diabetic complications). Scraped by `src/scrapers/opentargets/` into the `opentargets__*.csv` files in data/processed.

---

## Creating the Neo4j graph
The Cypher queries required to put all the processed data together and create a graph are in the scripts/cypher_scripts folder. These can be run in AuraDB or on Neo4j Desktop. Free instances of AuraDB get auto-deleted in 30 days if they are not used, so we preferred to use Neo4j Desktop for early development. The instructions for creating the graph are as follows:
1.  Create a new DBMS in Neo4j, following [these instructions](https://neo4j.com/docs/desktop-manual/current/operations/create-dbms/#:~:text=When%20you%20first%20open%20Neo4j,dropdown%20menu%20in%20your%20Project).
1.  Add all the files in the data/processed and data/raw folders to the 'import' folder of the Neo4j DBMS in question, following [these instructions](https://neo4j.com/docs/desktop-manual/current/operations/import-csv/#:~:text=Start%20by%20selecting%20a%20project,to%20access%20the%20Import%20folder). We will run the 'LOAD CSV' commands mentioned on this link in Step 4.
2.  Install the APOC plugin for the DBMS you have created, following [these instructions](https://neo4j.com/docs/apoc/current/installation/).
3.  Open the 'Configuration' folder (in the same menu as the 'Import' folder) and copy-paste the 'apoc.conf' file from scripts/cypher_scripts in this repository into the DBMS Configuration folder.
4.  Start the DBMS and open the instance. Run the numbered scripts in the cypher_scripts folder in ascending order. The whole script can be copy-pasted into Neo4j desktop and run at once.
    -   Note: In case a script fails, do not re-run the functions that ran successfully. Re-run the code starting from the failed function. Re-running functions can lead to duplication of nodes and relationships in the graph.

Once the graph has been created, you may run analytical queries on top of the graph. Examples of queries I have already run that generate interesting ranked lists and visuals are included in 'analysis_queries.txt'

If you would like to learn more about the hypotheses our team has generated from this data, our next steps, or our process, please reach out to Smiti Mittal at smitimittal@gmail.com or smiti@berkeley.edu, or Dr. Nibedita Rath at nibedita.rath@ospfound.org.

---

## Analysis and report generation

Beyond queries on the graph itself, the project's main analysis output is a set of **reports produced by a multi-agent drug discovery pipeline**. The pipeline runs in [Claude Code](https://claude.com/claude-code). An orchestrator spawns a team of domain-expert agents that each assess drug candidates for a condition from a different angle. The orchestrator collects their findings, forces disagreements into a structured debate, and writes the result up as a consensus report. The agents read the project's processed data where data for the condition exists. Every score is tagged as data-backed or knowledge-based, so a reader can see what rests on project data and what rests on the model's background knowledge.

These reports are computational analyses. Every candidate in them needs experimental validation before anyone acts on it.

### The two orchestrators

| Skill | Scope | Invoke with |
|---|---|---|
| [`disease-explorer`](.claude/skills/disease-explorer/SKILL.md) | Any condition. Adapts every agent's brief to the condition and handles conditions with little or no project data | `/disease-explorer <research question>` |
| [`drug-discovery-pipeline`](.claude/skills/drug-discovery-pipeline/SKILL.md) | The original version, written for Oral Mucositis only | `/drug-discovery-pipeline <research question>` |

Each expert role is itself a skill under [`.claude/skills/`](.claude/skills/). Each agent is told to read its role's `SKILL.md`, which holds that role's frameworks, scoring rubrics, data locations and output format.

### Pipeline phases (`disease-explorer`)

| Phase | Agents | Purpose |
|---|---|---|
| **0. Disease characterisation** | Disease Research Agent, plus a scan of project data | Builds the disease model (phases, targets, gaps) and the Disease Brief every later agent receives. Always runs |
| **1. Parallel domain analysis** | Medicinal Chemist ([`chemist`](.claude/skills/chemist/SKILL.md)), Clinical Landscape ([`clinical-landscape`](.claude/skills/clinical-landscape/SKILL.md) or [`cancer-researcher`](.claude/skills/cancer-researcher/SKILL.md)), Traditional Medicine ([`ethnobotany-expert`](.claude/skills/ethnobotany-expert/SKILL.md), when relevant), Molecular Target ([`target-profiler`](.claude/skills/target-profiler/SKILL.md)), Pharmacokinetics ([`admet-predictor`](.claude/skills/admet-predictor/SKILL.md)), Disease Biology ([`disease-modeler`](.claude/skills/disease-modeler/SKILL.md)) | Independent first-round assessments of the candidates |
| **Round 1 synthesis** | Orchestrator | Agreements, conflicts and gaps across Phase 1 |
| **2. Targeted deep dives** | [`pathway-analyst`](.claude/skills/pathway-analyst/SKILL.md), [`safety-pharmacologist`](.claude/skills/safety-pharmacologist/SKILL.md), [`drug-repurposing-strategist`](.claude/skills/drug-repurposing-strategist/SKILL.md), [`sar-analyst`](.claude/skills/sar-analyst/SKILL.md), [`literature-reviewer`](.claude/skills/literature-reviewer/SKILL.md) | Resolve the specific conflicts and gaps Round 1 surfaced |
| **Debate round** | Devil's Advocate, Integration Agent | Attack the emerging consensus, then reconcile. Never skipped |
| **3. Final evaluation** | [`candidate-ranker`](.claude/skills/candidate-ranker/SKILL.md), [`combination-designer`](.claude/skills/combination-designer/SKILL.md), [`clinical-feasibility-assessor`](.claude/skills/clinical-feasibility-assessor/SKILL.md) | Ranking, combination strategy, development feasibility |
| **Final synthesis** | Orchestrator | The consensus report |

**Scaling modes.** *Quick* (7-8 agents) runs Phase 0, Phase 1 and the Candidate Ranker only, and is meant for screening. *Standard* (15-17 agents) runs the full pipeline above. *Deep* (19-20 agents) adds a [`natural-product-scout`](.claude/skills/natural-product-scout/SKILL.md) in Phase 0, a second debate round, and several ranked combination strategies.

### Where reports are saved

Each `disease-explorer` run writes to its own folder:

```
data/reports/disease-explorer/<disease-slug>/<date>/
```

Standard files in a run folder:

| File | Contents |
|---|---|
| `consensus-report.md` | The final synthesis, which is the main deliverable |
| `disease-model.md` | The Disease Research Agent's full disease model |
| `disease-brief.md` | The brief sent to every agent |
| `data-inventory.md` | What project data existed for the condition |
| `round1-synthesis.md`, `round2-synthesis.md` | Aggregated Phase 1 and Phase 2 findings |
| `debate-summary.md` | Devil's Advocate and Integration findings |
| `agents/` | Each agent's raw output, prefixed by phase (`p0-`, `p1-`, `p2-`, `debate-`, `p3-`) |

Runs often add more: score matrices, a `scoring/` folder, an `evidence/` folder of pre-computed tables, and, for later runs, a run-level `README.md` that indexes the folder and a consolidated `REPORT.md`.

The original Oral Mucositis runs predate this layout. Their consensus reports are in [`data/analysis/`](data/analysis/), and the raw agent transcripts of the second run are in [`data/reports/drug-discovery-pipeline/2026-06-15/`](data/reports/drug-discovery-pipeline/2026-06-15/).

### Blinded benchmark runs

A run can be blinded to measure whether the pipeline can rediscover a known treatment. [`src/holdout/blind_dataset.py`](src/holdout/blind_dataset.py) builds a copy of `data/processed/` with every indication that would reveal the condition's known treatments redacted. It writes the answer key to `data/holdout/<disease>/answer-key.json`, and the pipeline runs against the blinded copy. [`src/holdout/score_run.py`](src/holdout/score_run.py) then scores the pipeline's ranking against the key. See [`src/holdout/README.md`](src/holdout/README.md), including its caveat that blinding the data does not remove what a language model already knows.

### Exported documents

A report can be exported to DOCX, PDF and HTML for readers outside the repository. Exports go in an `export/` folder inside the run folder. [`scripts/export_paper.sh`](scripts/export_paper.sh) regenerates them: it converts a markdown paper to DOCX with pandoc and to PDF through pandoc HTML and headless Chrome, and writes both next to the markdown (`KEEP_HTML=1` also keeps the HTML). It needs pandoc 3.0 or later and Google Chrome.

```bash
scripts/export_paper.sh                      # the diabetic retinopathy paper (default)
scripts/export_paper.sh path/to/PAPER.md     # any other markdown paper
```

### Follow-on analysis code

Some reports end with open quantitative questions. The code written to answer them lives in [`src/analysis/`](src/analysis/), one module per question, and writes its tables to `data/processed/`. So far these modules all serve the diabetic retinopathy report:

| Module | Purpose |
|---|---|
| [`dr_matrix/`](src/analysis/dr_matrix/) | Rebuilds the compound-target matrix for the condition's gene panel from ChemBL binding data |
| [`retina_expression/`](src/analysis/retina_expression/) | Retinal expression of the gene panel across public bulk and single-cell datasets |
| [`ocular_exposure/`](src/analysis/ocular_exposure/) | Quantitative model of drug exposure at the retina |
| [`fgf21_bridge/`](src/analysis/fgf21_bridge/) | Puts achievable and active FGF21 concentrations on one axis |
| [`efflux_axis/`](src/analysis/efflux_axis/) | Searches for agents acting on the retinal lipid-efflux side |
| [`ppara_ligand_design/`](src/analysis/ppara_ligand_design/) | Designs a non-acidic ligand for the target receptor: cage geometry from deposited structures, head-group screen, efficacy-cost model, candidate scaffolds |

---

## Web application

A prototype web application presents the analysis output for readers who are not working in the repository:

**https://ospf-ayurveda-kg-frontend.vercel.app/**

| | |
|---|---|
| Source | [`frontend-demo/`](frontend-demo/) — React, TypeScript, Vite, Tailwind, shadcn/ui |
| Deployed on | Vercel, from the `OpenSourcePharmaFoundation/ospf-ayurveda-kg` repository |
| Deployment guide | [`docs/setup/frontend-deployment.md`](docs/setup/frontend-deployment.md) |
| Config | [`frontend-demo/vercel.json`](frontend-demo/vercel.json) — build command, output directory, SPA rewrites |

The app reads pre-generated analysis files rather than querying Neo4j, so it needs no backend. Reports it serves live in [`frontend-demo/public/data/analysis/`](frontend-demo/public/data/analysis/) and are registered in [`frontend-demo/src/lib/analysis-registry.ts`](frontend-demo/src/lib/analysis-registry.ts) — add an entry there to surface a new report. It currently presents the Oral Mucositis analyses as a ranked candidate browser, a document reader, and a cross-analysis summary.

**Note on deployment:** Vercel's *Root Directory* must be set to `frontend-demo/`, since the app is not at the repository root. Vercel then only rebuilds on changes within that directory.

Run it locally:

```bash
cd frontend-demo
npm install
npm run dev
```

---

## Conditions examined so far

Each condition below has been through the multi-agent pipeline at least once. Reports are computational analyses requiring experimental validation.

| Condition | Run date | Pipeline | Reports |
|---|---|---|---|
| **Oral Mucositis** (chemotherapy- and radiation-induced) | 2026-01-29 | Single-analysis | [`oral_mucositis_drug_candidates-2026-01-29.md`](data/analysis/oral_mucositis_drug_candidates-2026-01-29.md) |
| | 2026-05-03 | Single-analysis | [`oral_mucositis_drug_candidates-2026-05-03.md`](data/analysis/oral_mucositis_drug_candidates-2026-05-03.md) |
| | 2026-05-04 | Multi-agent, 15 agents | [`oral_mucositis_multi_agent_drug_discovery-2026-05-04.md`](data/analysis/oral_mucositis_multi_agent_drug_discovery-2026-05-04.md) |
| | 2026-06-15 | Multi-agent, 15 agents (run #2) | [`oral_mucositis_multi_agent_discovery_run2-2026-06-15.md`](data/analysis/oral_mucositis_multi_agent_discovery_run2-2026-06-15.md) · raw transcripts in [`data/reports/drug-discovery-pipeline/2026-06-15/`](data/reports/drug-discovery-pipeline/2026-06-15/) |
| **Clostridioides difficile infection** | 2026-08-17 | `disease-explorer`, 17 agents | [`consensus-report.md`](data/reports/disease-explorer/clostridioides-difficile/2026-08-17/consensus-report.md) · [`consensus-report-academic.md`](data/reports/disease-explorer/clostridioides-difficile/2026-08-17/consensus-report-academic.md) · [`final-ranking.md`](data/reports/disease-explorer/clostridioides-difficile/2026-08-17/final-ranking.md) · [full run folder](data/reports/disease-explorer/clostridioides-difficile/2026-08-17/) |
| **Diabetic Retinopathy** | 2026-10-05 | `disease-explorer`, 16 agents, **blinded** | [run index](data/reports/disease-explorer/diabetic-retinopathy/2026-10-05/README.md) · [`REPORT.md`](data/reports/disease-explorer/diabetic-retinopathy/2026-10-05/REPORT.md) · [`BENCHMARK-RESULT.md`](data/reports/disease-explorer/diabetic-retinopathy/2026-10-05/BENCHMARK-RESULT.md) · [`research-program.md`](data/reports/disease-explorer/diabetic-retinopathy/2026-10-05/research-program.md) · [`data-quality-findings.md`](data/reports/disease-explorer/diabetic-retinopathy/2026-10-05/data-quality-findings.md) · [DOCX/PDF/HTML](data/reports/disease-explorer/diabetic-retinopathy/2026-10-05/export/) |

The Diabetic Retinopathy run was the first blinded one, and the first with follow-on code written to settle questions the report left open — see [Blinded benchmark runs](#blinded-benchmark-runs) and [Follow-on analysis code](#follow-on-analysis-code) above, and the working notes in [`docs/notes/`](docs/notes/).

Oral Mucositis predates the `disease-explorer` layout, which is why its reports sit in `data/analysis/` rather than in dated run folders.

---

## Setup

1. Clone the repo.

2. Navigate into the repo folder (in the terminal), and set up a virtual environment:
```
python3 -m venv ./venv
```

3. Activate the virtual environment:
```
source ./venv/bin/activate
```

4. Install required packages:
```
python3 -m pip install -r ./requirements.txt
```
