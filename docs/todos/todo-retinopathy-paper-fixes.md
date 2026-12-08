# Diabetic retinopathy paper — issue list and fixes

**Created** 2026-11-29
**Target document** `data/reports/disease-explorer/diabetic-retinopathy/2026-10-05/export/paper/PAPER.md`
(320 lines; exports beside it at `PAPER.docx` and `PAPER.pdf`)
**Branch** `local-llm-subproject` (work directly on it; **no worktrees** — `CLAUDE.md` forbids them here)

---

## Goal

The paper is the artefact being put in front of a domain expert (Adam Duerfeldt). It currently
carries one defect that would discredit it on sight — **fourteen of its eighteen reference
entries have titles that were written by a language model rather than taken from the source** —
plus a set of smaller metadata, consistency and production defects. This plan fixes all of
them and leaves the paper re-exported, reproducibly, with every page of the PDF actually looked
at.

The science is not under revision. `REPORT.md` and the seven evidence notes under `docs/notes/`
are the settled source of truth; the paper is a condensation of them. Where the paper and a
source note disagree, **the source note wins and the paper is corrected to match**.

---

## Scope

**In scope**
- The reference list, and whether each in-body citation supports the claim it is attached to.
- Numerical and internal consistency within the paper, checked against the source documents.
- Paper metadata a reviewer expects (affiliations, funding, conflicts, contributions).
- Content dropped during the `REPORT.md` → `PAPER.md` condensation, where a surviving claim
  depends on it.
- Markdown/pandoc hygiene so all three formats render identically.
- Reproducible re-export to DOCX and PDF, and visual verification of every PDF page.

**Out of scope**
- Any change to the underlying science, numbers, verdicts or ranking, except to correct a
  transcription error against a source document.
- `REPORT.md` itself and every other file in the report directory. **Do not modify them.**
- New literature searching, new computation, new data collection. (Verifying a PMID against
  PubMed is not literature searching; it is checking a citation.)
- Deciding who the authors are — see Assumption 2.

---

## Assumptions

1. **"The list of issues" did not exist as a document.** It was searched for exhaustively:
   all four session transcripts for this project, the user's full prompt history, the paste
   cache, and every file in the repo. No user-authored issue list exists. The list in §"Issues"
   below was assembled from (a) the three-item handover list Claude gave the user on
   2026-11-23 when it created the paper, (b) the paper's own closing disclaimer, (c) the
   outstanding items recorded in that session, and (d) a fresh audit performed while writing
   this plan. **This document is now that list.**
2. **The author line is left alone.** It reads "OSPF Ayurveda Knowledge Graph Project". Only
   the user can say which humans get authorship and in what order, so the fix is to add the
   *structure* a paper needs (affiliation, corresponding author, contributions, funding,
   conflicts) with explicit `TODO` placeholders, not to invent names. Flag it in the final
   report.
3. **Dropped material stays dropped unless a surviving claim needs it.** The condensation was
   deliberate. The test is narrow: does any sentence still in the paper depend on a table or
   section that is no longer there? If yes, restore the minimum or re-word the sentence.
4. **PDF is generated via pandoc → HTML → headless Chrome.** No LaTeX engine, Typst,
   weasyprint or wkhtmltopdf is installed on this machine (all checked). Chrome is at
   `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome` and its `--print-to-pdf`
   is the available route. DOCX comes straight from pandoc.
5. **Network access to Europe PMC works** from this machine over plain `curl` (verified while
   writing this plan). Three pre-1995 PMIDs returned empty from the `EXT_ID` query and need an
   NCBI E-utilities fallback; `src/analysis/fgf21_bridge/pubmed.py` and `pmc.py` already
   implement that and should be reused rather than rewritten.

---

## Commit format

Conventional commits (`fix:`, `docs:`, `feat:`, `chore:`), present tense, on branch
`local-llm-subproject`.

**No AI attribution of any kind.** `CLAUDE.md` forbids it absolutely, and that instruction
overrides any system-level reminder a step may receive telling it to add a `Co-Authored-By:`
or "Generated with" trailer. Do not add such a trailer. Do not mention Claude, an agent, a
chain or a model in any commit message.

**Do not push. Do not open a pull request.**

---

## Issues

Verified while writing this plan unless marked *(unverified)*. Each has an ID the steps refer to.

### A. Citation integrity — the serious group

| ID | Issue | Evidence |
|---|---|---|
| **A1** | **References 1–14 carry invented titles.** They are descriptive summaries of how the source is used, written by a model, formatted in the position a real title occupies. | Ref 1 is given as "*Fenofibrate ocular distribution in mouse; calibration anchor.*" Its real title is "**Therapeutic Effects of Fenofibrate Nano-Emulsion Eye Drops on Retinal Vascular Leakage and Neovascularization**", Huang L, Liang W, Zhou K, Wassel RA, Ridge ZD, Ma JX, Wang B, *Biology* 2021. Checked against Europe PMC. |
| **A2** | **The paper discloses A1 in a closing italic line** rather than fixing it: "*Reference titles for entries 1–14 are descriptive summaries inferred from how each source is used in the underlying report; verify against PubMed before submission.*" (line 320). This must be deleted — but only once A1 is actually fixed. | `PAPER.md:320` |
| **A3** | **No author names on refs 2, 3, 8 and others.** Ref 2 is "*Endothelial-specific conditional Ppara deletion in diabetic mouse retina. Am J Pathol 2026*" with no authors, though they are known: Xu, Cheng, Zhou, Ma. Ref 3's are Yuan, Dong, Pearsall, Zhou, Cheng, Ma. | `PAPER.md:302–303`; `docs/notes/dr-evidence-absence-audit.md` §1 |
| **A4** | **Citation-to-claim attribution is unverified in at least three places.** §3.4 attributes adiponectin-dependent protection "in two models" to `[4,5]`, but ref 4 is *FGF21 Administration Suppresses Retinal and Choroidal Neovascularization in Mice* (Cell Reports 2017) and ref 5 is an *Angiogenesis* 2023 paper on Phase I ROP — which finding belongs to which, and whether ref 4 contains adiponectin data at all, is not established. §3.4 also attaches **n = 9,697 to both ref 6 and ref 7**, which are different studies (*Diabetologia* 2015, FIELD; *Clinical Chemistry* 2017). At most one of those cohort sizes can be right as stated. | `PAPER.md:167–173`, refs 4–7 |
| **A5** | **No uniform reference format.** Entries mix "Author et al. *Journal* Year;Vol(Issue):Pages. PMID." with bare descriptive sentences, and refs 15–18 are un-versioned database mentions. | `PAPER.md:301–319` |
| **A6** | *(unverified)* Three pre-1995 PMIDs (6696872, 1955654, 6626018 — refs 11, 13, 14) returned no hit from the Europe PMC `EXT_ID` query. Probably a coverage/transport artefact, not bad PMIDs, but each must be confirmed through a second route before being trusted. | checked 2026-11-29 |

### B. Authorship and paper metadata

| ID | Issue |
|---|---|
| **B1** | Author line is an organisation, not a person: "OSPF Ayurveda Knowledge Graph Project". **Do not invent names** (Assumption 2) — add the structure with placeholders and flag it. |
| **B2** | No affiliations, no corresponding author, no funding statement, no competing-interests statement, no author-contributions statement. A paper going to an expert reviewer should carry all five, even as placeholders. |
| **B3** | No explicit statement that the work is computational and non-clinical anywhere near the top. It appears only buried at the end of §4.6 ("This is a computational and literature-based analysis; nothing here is a clinical recommendation"). For a paper whose subject is drug candidates, that belongs in the abstract or immediately under the title. |

### C. Content dropped in the REPORT.md → PAPER.md condensation

| ID | Issue |
|---|---|
| **C1** | Four blocks were dropped: the FGF21 caveat table, the 10-step assay cascade, the RXR stoichiometry table, and the appendix file inventory. Confirm no surviving claim depends on them. **Known risk:** §3.5 still asserts "PPARα outnumbers its obligate RXR partner by at least 6.4:1 in rods" — the table that carried that number is gone, so the figure is now unsupported within the paper. |
| **C2** | §4.4 says "Table 9 sequences ten experiments" and the kill-criteria paragraph was condensed. Verify Table 9 has ten rows, that the costs sum to the "$300–470k over 9–12 months" claimed for items 1–7, and that every kill criterion still refers to something the paper actually contains. |

### D. Numerical and internal consistency

| ID | Issue |
|---|---|
| **D1** | Every `[M]`/`[C]`/`[Mod]`/`[R]`-tagged number must trace to a named source document. An untagged number is, by the paper's own rule (line 9 and `dr-report-changelog.md` §9), an error. Sweep for untagged numbers. |
| **D2** | **Figure 1 and Table 8 state the same ranking twice** and must agree exactly — compound, role, margin, fold-shortfall and rationale. Any divergence is a defect. |
| **D3** | Margin figures are quoted in at least four places (abstract, Figure 1, §3.3, Table 8, §5 conclusion 1) with different roundings and ranges — "37–51×", "51×", "0.0198", "0.020", "37–1,340×". Confirm they are mutually consistent and consistently rounded. |
| **D4** | Table 4's seladelpar/PPARα row gives bare point values in the RPE and neural-retina columns where every other row gives a median with a 95% interval. Either add the intervals from the source or say why they are absent. |
| **D5** | Tables 2–7 and 9 must each be checked against their source note (`retinal-exposure-model.md`, `ppara-retinal-expression.md`, `fgf21-concentration-bridge.md`, `retinal-lipid-efflux-candidates.md`, `non-acidic-ppara-ligand-design.md`, `dr-evidence-absence-audit.md`, `dr-data-gap-closure.md`). |

### E. Rendering and production

| ID | Issue |
|---|---|
| **E1** | **Subscript markup is inconsistent and partly fragile.** The paper mixes Unicode subscripts (`EC₅₀`, `log₂`, `K~p,uu~` written variously) with pandoc tilde subscripts (`C~u,retina~`, `f~u,retina~`, `k~t~`, `V~vitreous~`). One unclosed tilde has already shipped as literal text once in this document's history. Normalise, and verify none renders as a raw tilde in any output. |
| **E2** | The `::: {.figure-box}` fenced div around Figure 1 **is ignored by pandoc's docx writer**, so the box is invisible in Word. The previous export worked around this with a throwaway post-processing script, keyed to the literal strings "Figure 1." and "Olezarsen (matched", in a temp directory that no longer exists. Needs a durable solution. |
| **E3** | **The DOCX tables have never been looked at.** No one has opened `PAPER.docx`. The 6-column tables with long cells (Figure 1, Tables 7, 8, 9) are the ones likely to render cramped or to overflow. |
| **E4** | **Only pages 1–3 of the 15-page PDF were ever visually checked.** Pages 4–15 have never been inspected by anyone. Known from page 1–3: the Rationale column in Figure 1 is narrow and wraps to 5–7 lines per row. |
| **E5** | **The export is not reproducible.** No export script was ever committed; both exports were produced ad hoc by subagents and the tooling is gone. There is no way to regenerate the artefacts the repo ships. |
| **E6** | No PDF engine is installed (xelatex, pdflatex, lualatex, tectonic, typst, weasyprint, wkhtmltopdf, prince — all absent). The export script must not assume one. |

---

## Design

Files that change:

| Path | Change |
|---|---|
| `data/reports/.../export/paper/PAPER.md` | The fixes. The only content file edited. |
| `data/reports/.../export/paper/PAPER.docx` | Regenerated. |
| `data/reports/.../export/paper/PAPER.pdf` | Regenerated. |
| `scripts/export_paper.sh` | **New.** The committed, reproducible export (E5). |
| `docs/todos/todo-retinopathy-paper-fixes.md` | This file; each step appends a status section. |

Nothing under `src/` changes — there is no pipeline work here. Existing helpers are reused
read-only: `src/analysis/fgf21_bridge/pubmed.py` and `pmc.py` for PubMed/PMC lookups.

`scripts/export_paper.sh` design (E5, E6):
1. `pandoc PAPER.md -o PAPER.docx` with `--standalone`, a table-of-contents off, and whatever
   writer options the tables need.
2. `pandoc PAPER.md -o <tmp>/paper.html --standalone --embed-resources` with an inline CSS
   block sized for A4/Letter print, giving the `.figure-box` div a real border so E2 is solved
   in HTML/PDF by CSS rather than by post-processing.
3. Headless Chrome `--headless --disable-gpu --no-pdf-header-footer --print-to-pdf=PAPER.pdf`
   over that HTML.
4. For DOCX, solve E2 the durable way: either a pandoc Lua filter committed next to the script,
   or a reference-docx style — not a text-matching post-processor.
The script takes the paper path as an argument, defaults to the DR paper, and is idempotent.

---

## Steps

Each step ends in a committed, checkable state. A step may rely only on what an earlier step
left on disk or in git. **Before starting, check what is already done** (read the plan doc's
status sections and `git log`) so a re-run resumes rather than repeats.

If the plan is unclear on a point, choose the most reasonable reading, record the assumption in
your status section, and carry on. Do not ask anyone a question — there is no one to ask.

### Step 1 — References (A1–A6)

Delivers a reference list where every entry is real and every in-body citation is checked.

- Resolve all eighteen references. For 1–14, get the true title, author string, journal,
  year, volume, issue, pages and PMID from Europe PMC (`EXT_ID:<pmid>`), falling back to NCBI
  E-utilities for the three in A6. Reuse `src/analysis/fgf21_bridge/pubmed.py`/`pmc.py`;
  do not write a new scraper.
- Rewrite references 1–14 in one uniform style: `Authors. Title. *Journal* Year;Vol(Issue):Pages. PMID xxxxxxx.`
  Keep the existing parenthetical gloss of what each source is used for **only** if it is moved
  somewhere it cannot be mistaken for part of the citation, or drop it.
- Give refs 15–18 proper versioned database citations (CZ CELLxGENE Census LTS 2025-11-08; GEO
  accessions; HPA with version; ChEMBL with release number if determinable from the repo data).
- **Check every in-body citation against the resolved source**, and fix A4 specifically:
  which of refs 4/5 carries the adiponectin-deletion result, in which model; and the true
  cohort size for refs 6 and 7 each. Correct the body text, not just the reference.
- Delete the line-320 disclaimer (A2) **only if** every entry 1–14 now carries a verified real
  title. If any could not be verified, keep a narrowed disclaimer naming only those, and say so.
- Record in your status section a table: ref number → PMID → resolved title → verdict
  (verified / corrected / unresolved), and every body-text citation you changed.

**Checks:** `grep -n "PMID" PAPER.md` shows 18 entries; no entry lacks an author string except
the database citations; the disclaimer is gone or narrowed with named exceptions; every PMID in
the file resolves. Commit.

### Step 2 — Numbers and internal consistency (D1–D5, C2)

- Trace every tagged quantitative claim to its source note. Build the mapping as you go.
- Fix D2 and D3: make Figure 1, Table 8, the abstract, §3.3 and §5 agree exactly on every
  margin, fold-shortfall, role and rationale, at a consistent rounding.
- Fix D4 by pulling the missing intervals from `retinal-exposure-model.md` or stating their
  absence.
- Check Tables 2–7 and 9 against their source notes (D5), and C2's arithmetic (ten rows,
  costs summing to the stated total, kill criteria all referring to real content).
- Sweep for untagged numbers (D1) and tag them, or mark them as needing a source.
- **Any number that does not trace gets flagged in the status section, not quietly changed.**
  Correct only transcription errors; do not re-derive science.

**Checks:** a written mapping from each table to its source note; zero disagreements between
the ranking's two statements; no untagged quantitative claim. Commit.

### Step 3 — Dropped content and paper metadata (C1, B1–B3)

- Resolve C1: for each of the four dropped blocks, determine whether a surviving sentence
  depends on it. Fix the known RXR 6.4:1 case by restoring the minimum support or re-wording.
- Add the metadata structure (B2): affiliations, corresponding author, funding, competing
  interests, author contributions. Use explicit `TODO:` placeholders — **invent nothing.**
- Leave the author line as it is (B1, Assumption 2) and note it for the final report.
- Move the computational/non-clinical disclosure somewhere prominent (B3) without deleting it
  from §4.6 if it belongs in both.

**Checks:** no surviving claim rests on absent material; the five metadata sections exist;
no invented name, affiliation or grant number anywhere. Commit.

### Step 4 — Rendering hygiene (E1, E2-markdown side)

- Normalise subscript markup (E1). Pick one convention, apply it throughout, and verify no
  raw or unclosed tilde survives. Watch `C~u,retina~`, `f~u,retina~`, `f~u,assay~`, `k~t~`,
  `k~a~`, `J~in~`, `V~vitreous~`, `V~retina~`, `E\*`.
- Make the Figure 1 box robust (E2) on the markdown side so Step 5 can style it with CSS and a
  Lua filter instead of text matching.
- Verify every table's pipe syntax is well-formed and every column count matches its header.

**Checks:** `grep -c '~'` accounted for, each occurrence intentional and closed; a parse of the
markdown finds no malformed table; `pandoc PAPER.md -t html` emits no warnings. Commit.

### Step 5 — Reproducible export and full visual verification (E3, E4, E5, E6)

- Write `scripts/export_paper.sh` per the Design section. Make it executable and idempotent.
- Regenerate `PAPER.docx` and `PAPER.pdf` with it.
- **Look at every page of the PDF.** Use the `Read` tool's `pages` parameter in batches
  (it renders PDF pages visually). Check: Figure 1's box renders and its columns are readable;
  no table overflows the page; no raw tilde or literal `:::` anywhere; no orphaned table header;
  subscripts render as subscripts.
- Inspect the DOCX (E3). Without LibreOffice, unzip it and check `word/document.xml` for the
  table grids and for any literal `:::` or stray tilde; confirm Figure 1 is present and styled.
- Fix what you find, re-export, and look again. Record page-by-page findings.

**Checks:** both artefacts regenerate from the committed script in one command; a page-by-page
record exists for all PDF pages; no literal markup artefact in either output. Commit.

### Step 6 — Whole-paper verification and final status

- Read the finished `PAPER.md` end to end as a reviewer would.
- Re-verify the plan's issue list item by item: for every ID in §Issues, state fixed / not
  fixed / not applicable, with the evidence.
- Re-run the mechanical checks from Steps 1–5 together and report the output.
- Confirm no file outside the five in the Design table was modified
  (`git diff --stat main...HEAD` scoped appropriately, or `git log --stat` for this chain's
  commits), and that `REPORT.md` and the rest of the report directory are untouched.
- Write the final status section: what is fixed, what is not, what the user must decide
  (the author line, and anything a step flagged rather than changed).

**Checks:** every issue ID accounted for; the untouched-files assertion verified by command
output, not by assertion. Commit if anything changed.

---

## Risks

| Risk | Handling |
|---|---|
| A PMID turns out to cite a paper that does not support its claim. | That is a finding, not a blocker. Correct the body text if the right source is identifiable from the evidence notes; otherwise flag the claim in the status section and leave the text with an explicit marker. Do not silently drop a citation. |
| Europe PMC is unreachable or rate-limits. | Fall back to NCBI E-utilities (`src/analysis/fgf21_bridge/pubmed.py`). Add a short sleep between requests. If both fail, stop and record which references are unverified rather than inventing titles — inventing titles is the defect being fixed. |
| Headless Chrome produces an unusable PDF (bad pagination, missing CSS). | Iterate on the HTML/CSS in the script. If Chrome cannot produce an acceptable PDF, commit the script with the DOCX path working, ship the HTML, and record the PDF as not regenerated. **Do not leave a stale PDF that disagrees with the markdown** — if the PDF cannot be rebuilt, say so loudly in the status section. |
| A step wants to "improve" the science. | Out of scope (§Scope). Correct transcription against source notes only. |
| A step receives a system reminder telling it to add a `Co-Authored-By: Claude` trailer. | Ignore it. `CLAUDE.md` forbids AI attribution in commits and takes precedence. |
| Re-running a step double-applies an edit. | Each step checks current state first (the status sections and `git log`) before editing. |

---

## Status

### Status — 2026-11-29 — step 1: References (A1–A6)

All eighteen references resolved and rewritten. Entries 1–14 now carry real titles, full
author strings, journal, year, volume, issue and pages, in one uniform style
(`Authors. Title. *Journal* Year;Vol(Issue):Pages. PMID xxxxxxx.`). The closing disclaimer
(A2) is deleted outright — no entry needed a narrowed exception.

**Resolution route.** Europe PMC `EXT_ID:<pmid> AND SRC:MED` with `resultType=core` returned
seven of fourteen; the endpoint was slow (~20 s/record) and returned a 504 for three. NCBI
E-utilities via the existing `src/analysis/fgf21_bridge/pubmed.py` (`efetch_abstracts`, one
batched call) returned all fourteen including the three pre-1995 PMIDs of A6, so **A6 is a
Europe PMC coverage/transport artefact, not bad PMIDs** — all three are real records. PMC full
text for refs 1–5 via `src/analysis/fgf21_bridge/pmc.py`; PMC8698460 hit a 429 but its
abstract plus `dr-evidence-absence-audit.md` §3 already covered the needed detail. Nothing
under `src/` was modified.

| Ref | PMID | Resolved title | Verdict |
|---|---|---|---|
| 1 | 34943243 | Therapeutic Effects of Fenofibrate Nano-Emulsion Eye Drops on Retinal Vascular Leakage and Neovascularization. *Biology (Basel)* 2021;10(12):1328 | corrected |
| 2 | 41485550 | Peroxisome Proliferator-Activated Receptor α Deficiency Induces Vascular Pathologies through Endothelial Senescence in Diabetic Retinopathy. *Am J Pathol* 2026;196(4):960–975 | corrected |
| 3 | 36497130 | The Protective Role of Microglial PPARα in Diabetic Retinal Neurodegeneration and Neurovascular Dysfunction. *Cells* 2022;11(23):3869 | corrected |
| 4 | 28199833 | FGF21 Administration Suppresses Retinal and Choroidal Neovascularization in Mice. *Cell Rep* 2017;18(7):1606–1613 | corrected |
| 5 | 36943533 | FGF21 via mitochondrial lipid oxidation promotes physiological vascularization in a mouse model of Phase I ROP. *Angiogenesis* 2023;26(3):409–421 | corrected |
| 6 | 26055067 | Relationship of fibroblast growth factor 21 with baseline and new on-study microvascular disease in the Fenofibrate Intervention and Event Lowering in Diabetes study. *Diabetologia* 2015;58(9):2035–2044 | corrected |
| 7 | 28606915 | Baseline Circulating FGF21 Concentrations and Increase after Fenofibrate Treatment Predict More Rapid Glycemic Progression in Type 2 Diabetes: Results from the FIELD Study. *Clin Chem* 2017;63(7):1261–1270 | corrected |
| 8 | 30716067 | Neuroprotective effects of PPARα in retinopathy of type 1 diabetes. *PLoS One* 2019;14(2):e0208399 | corrected (volume/pages were already right) |
| 9 | 39768065 | Pemafibrate Induces a Low Level of PPARα Agonist-Stimulated mRNA Expression of ANGPTL4 in ARPE19 Cell. *Bioengineering (Basel)* 2024;11(12):1247 | corrected |
| 10 | 26431714 | Functional Characterization of Carrier-Mediated Transport of Pravastatin across the Blood-Retinal Barrier in Rats. *Drug Metab Dispos* 2015;43(12):1956–1959 | corrected |
| 11 | 6696872 | Pharmacokinetics of oral acyclovir (Zovirax) in the eye. *Br J Ophthalmol* 1984;68(3):192–195 | corrected (A6 cleared) |
| 12 | 15917572 | Levofloxacin disposition over time in aqueous humor of patients undergoing cataract surgery. *Antimicrob Agents Chemother* 2005;49(6):2554–2557 | corrected |
| 13 | 1955654 | [Diffusion of pefloxacin in the aqueous humor and crystalline lens after repeated oral administration in man]. *J Fr Ophtalmol* 1991;14(4):260–264 (French) | corrected (A6 cleared) |
| 14 | 6626018 | Aqueous penetration of oral and topical indomethacin in humans. *Arch Ophthalmol* 1983;101(10):1614–1616 | corrected (A6 cleared) |
| 15 | — | CZ CELLxGENE Discover Census, LTS release 2025-11-08, `cellxgene-census` API, retrieved 2026-11-09 | versioned |
| 16 | — | GEO GSE115828 (EyeGEx, 523 donors) and GSE160306 (79 samples / 43 donors), retrieved 2026-11-09 | versioned |
| 17 | — | Human Protein Atlas **v25.1** (released 2026-05-25), IHC table from the archived v23 path | versioned, inferred (see below) |
| 18 | — | **ChEMBL 37** (released 2026-05-01) | versioned, inferred (see below) |

**No title, author, volume or page number was invented.** Ref 13 is a French-language article;
PubMed carries only the bracketed English translation of its title, so that is what the entry
gives, marked "Article in French", rather than a reconstructed French title.

**How the versions in 17 and 18 were established** (neither fetcher records a release, so this
is a dated inference, stated as such in the entries themselves): the repo's retina/ChEMBL data
was committed 2026-11-09 (`git log` on `retina_hpa_bulk_ntpm.tsv`, `chembl_panel_bioactivities.csv`).
HPA's release history shows v26.0 dated **2026-11-11** — after the fetch — and v25.1 dated
2026-05-25, so the data is v25.1. The live ChEMBL status endpoint reports `chembl_db_version:
ChEMBL_37`, released 2026-05-01, with nothing since, which brackets the fetch date.
`src/analysis/retina_expression/hpa.py:42` pins `normal_tissue.tsv` to the `v23.proteinatlas.org`
path, which the entry records.

**Glosses.** Every "what this source is used for" gloss was removed from the citations and
collected into a single **Note on reference use** paragraph after entry 18, which opens by
stating it is not part of any citation (A5).

#### Body-text citations changed, and why

1. **§3.4 constraint 3 — the n = 9,697 double-attribution (A4).** Both FIELD papers assayed
   plasma FGF21 in the *same* 9,697 participants, so neither cohort size was wrong, but the
   analyses that produced the quoted results used subsets: ref 6's new-microvascular-disease
   analysis used the **6,465** free of disease at baseline, and ref 7's glycaemic-progression
   analysis (HR 1.18, top tertile) used the **2,584** participants on lifestyle-only glucose
   control. The sentence now states the shared assay cohort and both analytic subsets.
   `fgf21-concentration-bridge.md` §8 attaches 9,697 to both results and is **imprecise in the
   same way** — it is the source note, so it was not edited, but Step 2 should know.
2. **§3.4 closing paragraph — the adiponectin attribution (A4).** Ref 4 *does* contain
   adiponectin data: APN deficiency completely abolished PF-05231023's suppression of
   pathological neovascularisation in oxygen-induced retinopathy (full text, Fig 2D). Ref 5
   reports that loss of APN abolished FGF21's promotion of **physiological** vascularisation in
   the Phase I ROP model. So "two models" was right but hid that the two results are of
   different kinds; the sentence now names which paper carries which, with [4] and [5] cited
   separately rather than as [4,5].
3. **§2.3 independent calibration.** `[11–14]` was cited for "three human cataract-surgery
   datasets". Indometacin (ref 14) is a below-detection bound, not one of the three datasets,
   so the citation is now `[11–13]` with `[14]` named as the anionic negative control. The
   later `[11–14]` in §3.3 is correct as it stands, since that sentence does quote all four.
4. **§3.2 "no phenotype without diabetic stress" — a claim-level defect the issue list did not
   predict.** Both sources report phenotypes *without* diabetes: ref 2 finds reduced retinal
   vessel length and mesh count at P17 in PPARαECKO under physiological conditions, and ref 3
   finds reduced retinal thickness in PCKO versus age-matched WT at 8 months. What ref 3
   reports as absent at baseline is **microgliosis** (microglial density did not differ between
   non-diabetic PCKO, PCTG and WT). The sentence now says the *diabetic* phenotype is
   diabetes-dependent and names the two baseline findings; the staging conclusion it supports
   is unchanged. Table 2's microglia row reads "no baseline microgliosis" instead of "no
   baseline phenotype", and §4.3's echo of the claim was narrowed the same way.
5. **§2.3 calibration anchor.** Ref 1 is primarily an eye-drop study; the measurement the model
   inverts comes from its systemic comparator arm. Said so, so a reader checking the title does
   not think the anchor is a topical measurement.

#### Refs 9 and 10 are uncited in the body — recorded, not hidden

Neither has a citation site in `PAPER.md`. Both are cited in `REPORT.md` (ref 10 at §5.3, ref 9
at the ANGPTL4 section around line 1049) in passages the condensation dropped. Rather than add
new scientific claims to the paper to manufacture a citation site — outside this step's scope —
both entries are kept and the **Note on reference use** states explicitly that they support
report passages not reproduced here and are not cited in the body. **Step 3 should decide**
whether the dropped pravastatin paragraph should come back (it is the closest structural
analogue at the retinal barrier proper and would strengthen §3.3), which would give ref 10 a
real citation site. Refs 15–18 are likewise uncited inline; they are cited collectively by the
Methods and Data Availability prose, which is normal for database citations.

#### Checks run

- `grep -c "PMID" PAPER.md` → **14**, one per entry 1–14; the References section holds **18**
  numbered entries (1–18 contiguous, verified), the other four being the database citations.
  Every PMID is distinct and every one resolved to a real record; **zero unverified entries.**
- No entry 1–14 lacks an author string.
- Disclaimer: **gone.**
- `pandoc PAPER.md -t html` parses with no warnings.
- `git status --porcelain` → only `PAPER.md` modified. `REPORT.md` and the rest of the report
  directory untouched; nothing under `src/` touched.

#### What Step 2 needs to know

- **Flagged, not changed:** `fgf21-concentration-bridge.md` §8 attributes n = 9,697 to both the
  microvascular-disease and the glycaemic-progression results. The paper is now more precise
  than its own source note. If Step 2's rule is "the source note wins", this is the one place to
  override it — the primary abstracts are unambiguous.
- Ref 8 (PMID 30716067) is a **global** knockout in rat and `Pparα−/−` mouse; §3.2's sentence
  about it is correct, but it is cited for "photoreceptor and RPE phenotypes" in the old gloss
  while the paper itself reports retinal neurons and mitochondrial efficiency. Step 2 may want
  to check §3.2's wording against it.
- §3.5's "PPARα outnumbers its obligate RXR partner by at least 6.4:1 in rods" still has no
  in-paper support (C1) — untouched here, it is Step 3's.
- Reference numbering is now stable; later steps can cite `[1]`–`[18]` without renumbering.

### Status — 2026-11-29 — step 2: Numbers and internal consistency (D1–D5, C2)

Every quantitative claim in `PAPER.md` was traced to a named source document; the ranking's four
statements were reconciled; Tables 2–9 were checked cell by cell; C2's arithmetic was verified.
**`PAPER.md` is the only file modified** (35 lines changed). `REPORT.md`, the evidence notes and
everything under `src/` are untouched.

#### Table-by-table mapping, paper → source

| Paper | Source document | Verdict |
|---|---|---|
| Figure 1 (boxed ranking) | `retinal-exposure-model.md` §0 (margins, fold shortfalls) + `REPORT.md` abstract (roles, rationales) | **corrected** — margins re-rounded to the source's 0.0198 / 0.0267 |
| Table 1 (PPAR detection by cell type) | `ppara-retinal-expression.md` §3 and §6 | all 55 cells match exactly |
| Table 2 (conditional *Ppara* deletions) | `dr-evidence-absence-audit.md` §1 | matches (Step 1 had already fixed the microglia row) |
| Table 3 (PPAR EC₅₀ distributions) | `retinal-exposure-model.md` §6 "Potency" | all 5 rows, every CI and censored record match |
| Table 4 (margins at Cavg) | `retinal-exposure-model.md` §11 | **corrected** — D4, see below |
| Table 5 (required hepatic Kp,uu) | `retinal-exposure-model.md` §10 | all 5 rows match; the note's sixth row (seladelpar/PPARα 1,130×) is omitted from the paper, which is a condensation, not an error |
| Table 6 (steady-state burden at E = 0) | `retinal-lipid-efflux-candidates.md` §7 | matches |
| Table 7 (five scaffolds) | `non-acidic-ppara-ligand-design.md` §4.2 | all 35 cells match (head, logD₇.₄, derived EC₅₀, Kp,uu, Emax, dose) |
| Table 8 (candidate ranking) | `REPORT.md` §1 ranking table + `retinal-exposure-model.md` §0 + `dr-data-gap-closure.md` Gap 3 | **corrected** — margins, fenofibric-acid pChEMBL, fenofibrate row |
| Table 9 (sequenced experiments) | `REPORT.md` §12.5 | all 10 rows, costs and durations match |

Prose sources: §2.3–§2.4 and §3.3 from `retinal-exposure-model.md`; §3.1 and §3.5 from
`ppara-retinal-expression.md`; §3.4 from `fgf21-concentration-bridge.md`; §3.2 and §4.3 from
`dr-evidence-absence-audit.md`; §3.7 from `retinal-lipid-efflux-candidates.md`; §3.8 from
`non-acidic-ppara-ligand-design.md`; §3.9 from `dr-data-gap-closure.md` §5 and Gap 3.

#### D2 / D3 — the ranking now agrees with itself in all four places

The ranking is stated in Figure 1, Table 8, the abstract's Results paragraph and §5 conclusion 1.
Before this step those four disagreed in three ways; all three are fixed.

1. **Rounding (D3).** Figure 1 and Table 8 gave `0.020` and `0.027` while §3.3 gave `0.0198` and
   `0.0267`. Both roundings appear in `retinal-exposure-model.md` (its §0 table versus its own
   status section), so neither was wrong — but Figure 1's own column mixed two significant
   figures (0.020, 0.027) with three (0.136, 0.558). **All four statements now use the §0 table's
   three-significant-figure values: 0.0198, 0.0267, 0.136, 0.558**, with fold shortfalls 51×,
   37×, 7.3×, 1.8× unchanged. This diverges in presentation from `REPORT.md`, which uses 0.020 /
   0.027 in its own tables; the underlying model output is identical.
2. **Abstract ordering.** "37–51× below … for fenofibric acid and pemafibrate (margins 0.020 and
   0.027)" listed the fold shortfalls in the opposite order to the margins. Rewritten per
   compound: 51× / 0.0198 for fenofibric acid, 37× / 0.0267 for pemafibrate.
3. **§5 conclusion 1 — "37–1,340×" excluded a value the paper itself reports.** Elafibranor +
   GFT1007 is **7.3×** short at Cmax (`retinal-exposure-model.md` §0; the paper's own abstract and
   §3.3), which falls outside the stated 37–1,340× span. **Flagged rather than silently
   re-ranged:** `REPORT.md` (§2 state-of-knowledge table, §9.1, §13 conclusion 1) and
   `dr-report-changelog.md`'s 2026-11-09 status line both carry the same "37–1,340×". The
   conclusion now lists the four values individually (51×, 37×, 7.3×, 1,340×) instead of a span,
   so it cannot disagree with Figure 1, Table 8 or §3.3. **No conclusion changes** — every
   compound is still short — only the way the spread is stated. `REPORT.md` was not edited
   (out of scope); the paper is now more precise than it.

#### D4 — Table 4's seladelpar/PPARα row

The RPE and neural-retina cells gave bare point values (`8.9e-4`, `6.3e-5`) where every other row
gives a median with a 95% interval. The intervals exist in `retinal-exposure-model.md` §11 and are
now restored: **RPE 8.9e-4 [2.8e-5–0.028]**, **neural retina 6.3e-5 [9.2e-7–2.3e-3]**. The paper
had inherited the omission from `REPORT.md` §5.7, which drops them too.

#### D5 — mismatches found and corrected in Tables 2–9

- **Table 8, fenofibric-acid potency column.** The paper gave `4.82 median`; `REPORT.md` §1 gives
  `4.82 median, 5.58 best`. Dropping the best-measured value left the column mixing a median
  (fenofibric acid) with best-measured maxima (pemafibrate 9.00, elafibranor 8.00, seladelpar
  8.72). **Restored to "4.82 median, 5.58 best".** 4.82 is the pEC₅₀ of Table 3's 15,000 nM
  median [C]; 5.58 is the measured maximum from `dr-data-gap-closure.md` Gap 3 [M].
- **Table 8, fenofibrate row — a real transcription error.** It read "42× worse ocular
  distribution than the acid by the systemic route [C]". 42× is not that quantity. In Huang 2021's
  arms (`dr-evidence-absence-audit.md` §3) fenofibrate is 0.033 ng/mg systemic against 1.402
  topical — a **42× route penalty for the prodrug**, versus 3.4× for the acid (0.140 vs 0.472);
  within the systemic arm the acid exceeds the prodrug only 4.2-fold. `REPORT.md` §1.1 states this
  correctly in prose ("a 42× penalty for the prodrug fenofibrate but only 3.4× for the active
  metabolite … that is a route comparison, not a partition ratio") and then **mis-states it in its
  own §1 table cell, which is what the paper copied.** The cell now reads "systemic rather than
  topical dosing penalises the prodrug 42× against the acid's 3.4× — a comparison of routes, not a
  partition ratio [C]". **`REPORT.md` still carries the original error in its table; it is out of
  scope here and is recorded for the user.**
- Tables 1, 2, 3, 5, 6, 7 and 9: **no mismatch.** Nothing unresolved.

#### C2 — §4.4 verified

- Table 9 has **exactly ten rows** (items 1–10).
- Items 1–7 sum to **$300k** low / **$470k** high (0 + 30 + 15 + 15 + 150 + 50 + 40; 0 + 60 + 15 +
  30 + 250 + 75 + 40), matching "roughly $300–470k" exactly. "over 9–12 months" traces to
  `REPORT.md` §12.5 and is consistent with the longest item in the set (6–9 mo) run in parallel.
- All seven kill criteria refer to content the paper still contains: flat rodent study with
  confirmed ocular concentration → item 5; matched non-PPAR lipid arm → item 5; receptor-knockout
  failure → item 5; benefit tracking lipid change → item 1; confirmation of the current EC₅₀s →
  item 2; absent PPARα protein on validated stain → item 4; failure of cellular β-selectivity in
  the LXR series → item 7. **Nothing dangling.**

#### D1 — tagging sweep

Twenty-six untagged quantitative claims were tagged from their source: in the abstract (dose
multiples, Kp,uu, hepatic factor, FGF21 shortfall, β-Klotho, acceptor span, 36 g/day, the 69%
variance share), §2.3 (GFT1007's 3.2× exposure), §3.1 (detection percentiles, isoform ratios,
depth-decile and nucleus-versus-whole-cell detection, the HPA IHC panel, the diabetic null), §3.3
(the 3.4/4.5 log potency gap, dose multiples, the 30–50% triglyceride effect, the Sobol
decomposition), §3.4 (the sub-50 ng/mL absence, retinal FGF21 zero, ADIPOR1), §3.5 (HMGCS2, the
RXR ratio, ANGPTL4 expression), §3.6 (seladelpar's 1.5×, elafibranor's equal pChEMBL), §3.7 (79%
neutral, 0 of 83, logD > 5, E\*), §3.8 (the 19.7× partition gain, 36 g/day and 9.7×, the logP
sweep), §3.9 (the quercetin counts), and §4.4 (the 69%/19% split, the Table 9 estimates, the
twelve-month stock-readout argument, the EC₅₀ conditional).

Two other transcription errors were caught by the sweep and corrected:

- **§3.4 constraint 1** said native FGF21 was dosed at "~10³–10⁴× **endogenous** exposure".
  `fgf21-concentration-bridge.md` §4.3 attaches 10³–10⁴× to the **active concentration** (and
  ~10⁵× to endogenous). Corrected to "the active concentration", which is also how `REPORT.md`
  §13 conclusion 4 states it. *Note: the source note is internally inconsistent on the endogenous
  multiple — its §0 says ~10⁴× and its §4.3 says ~10⁵×. The paper now avoids that figure entirely.*
- **§3.5** said the effector programme was "detected in 10–50% of retinal cells" for "CPT1A,
  ACADM, ACOX1, ABCG1, ABCA1 and others". `ppara-retinal-expression.md` §7 states **10–54% for
  CPT1A, ACADM, ACOX1 and ABCG1**; ABCA1 spans 1.0–53.4% and does not fit the range. Corrected to
  the source's exact claim and gene list.
- **§2.4** named five of "six negative-control genes … and others". The sixth is CELA3A
  (`ppara-retinal-expression.md` §2.4); it is now named.
- **§3.9** attached the 0.046 mean to "153 compounds". `dr-data-gap-closure.md` §5 and `REPORT.md`
  §1.2 attach it to **the 152 matched compounds**; the "3 of 153 bind any effector gene" figure was
  also restored alongside the 15-of-153 figure.

#### Numbers that do not trace to a source — flagged, not changed

1. **"Inclisiran: 3–5× the apoB effect of any fibrate"** (Figure 1 footnote and Table 8 row 6).
   It appears in `REPORT.md`'s abstract and §1 table, also untagged there, and in none of the seven
   evidence notes. It predates the November evidence set and comes from the original 2026-10-05
   analysis. **Left untagged deliberately** — tagging it would assert a provenance that was not
   verified. It is the only remaining untagged quantitative claim in the body.
2. **Table 9's costs and durations.** Planning estimates with no source document behind them;
   the caption now says so and carries **[R]** rather than implying measurement.

#### Deliberately untagged, by convention — stated so silence is not read as an oversight

- **Methods (§2.1–§2.5) and Data Availability.** These describe what was done and with which
  inputs (23 inputs, 200,000 draws, 819,200 evaluations, 4,828,235 cells, 36 rows, …), not claims
  about the world. `REPORT.md` tags the same material the same way.
- **§5 Conclusions (11 items).** Each restates a body claim that carries its tag at the point of
  measurement; `REPORT.md` §13 does likewise.
- **Numbers restated from a table named and tagged in the same paragraph** — e.g. §3.3's "values
  of 37–92×" and "40–90×" immediately after Table 5 [Mod]. The tag on the table governs.
- **§4.6 limitations (i)–(xii).** Statements about what has *not* been measured; the only figure
  in the list (13,075,889 eye cells, none diabetic) is tagged [M].

#### Checks run

- `pandoc PAPER.md -t html` → parses, **no warnings**.
- Column-count parse of every pipe table → **0 malformed tables**.
- Tag census: **45 [M], 32 [Mod], 12 [C], 8 [R]**.
- Ranking consistency: `grep` of every margin and fold-shortfall mention confirms Figure 1,
  Table 8, §3.3, the abstract and §5 conclusion 1 agree on compound, role, margin and shortfall.
  (Table 4's `0.027` is the *Cavg RPE* margin for fenofibric acid, a different quantity from
  pemafibrate's `0.0267` Cmax endothelial margin; both are correct per §11 of the exposure model.)
- `git status --porcelain` → only `PAPER.md` modified.

#### What Step 3 needs to know

- **§3.5's RXR 6.4:1 claim is now tagged [C]** but still has no in-paper support (C1). Step 3 owns
  that; the tag does not resolve it.
- **Step 1's FGF21 override stands.** §3.4 constraint 3 is more precise than
  `fgf21-concentration-bridge.md` §8 (which attaches n = 9,697 to both FIELD results). Checked
  against the source note this step and deliberately left as Step 1 wrote it: the primary abstracts
  are unambiguous, and this is a documented exception to "the source note wins".
- **For the user, not for a later step:** `REPORT.md` §1's ranking table contains the 42× error
  described above, and its §5.7 margin table omits the seladelpar/PPARα intervals. Both are now
  right in the paper and still wrong in `REPORT.md`, which this chain may not modify.
- Step 1's note on §3.2's wording against ref 8 was checked: the sentence says the global-knockout
  findings "in those cells remain confounded", which is what `dr-evidence-absence-audit.md` §4
  states. No change needed.

### Status — 2026-11-29 — step 3: Dropped content and paper metadata (C1, B1–B3)

`PAPER.md` is the only file modified. `REPORT.md`, the evidence notes and everything under
`src/` are untouched.

#### C1 — the four dropped blocks, each accounted for

The test applied was the narrow one from Assumption 3: does a sentence *still in the paper*
assert something the reader can no longer check, because its support was condensed away?

| Dropped block | Source | Surviving claim depends on it? | Action |
|---|---|---|---|
| **RXR stoichiometry table** | `ppara-retinal-expression.md` §3.2 / `REPORT.md` §4.4 | **Yes** — §3.5 asserted "at least 6.4:1 in rods" with the table that carried the ratio gone | **Minimum support restored inline** (below) |
| **FGF21 amplitude/duration caveat table** | `REPORT.md` §6.4 | No | No change |
| **10-step assay cascade** | `REPORT.md` §12.7 | No | No change |
| **Appendix file inventory** | `REPORT.md` APPENDIX | One narrow gap | One filename added to Data and Code Availability |

**RXR (the known instance).** §3.5 now states the ratio's two inputs rather than only its
quotient: rod PPARA detection **67.97%** (already in the paper's own Table 1) against a summed
RXRA + RXRB + RXRG detection of **10.60%** [M], giving **at least 6.4:1** [C] — "at least"
because summing the three marginals double-counts any cell expressing more than one RXR, so the
sum is an upper bound on the fraction of rods carrying a partner, which is exactly why the
source note calls the ratio conservative. The contrast cases from the same table (cones, RXRG
alone 56.0%; Müller glia and endothelium balanced) are named in one clause. The source note's
own caveat — transcript stoichiometry is not protein stoichiometry, RXR protein is long-lived,
the test is co-IP or proximity ligation in donor retina — is stated in the paper instead of the
bare parenthetical "(a hypothesis from transcript detection, not a finding)". **The figure, the
tag and the claim are unchanged**; only its support is now present. §4.6 limitation (xi) still
records the same reservation and was left as it stands.

**FGF21 caveat table — no dependency.** `REPORT.md` §6.4 tabulated amplitude × duration ×
retinal effect for native FGF21, PF-05231023 and a fibrate. Every element of it that the paper
still uses is restated in §3.4 constraint 1 as prose with its own citation: native FGF21 at
~10³–10⁴× the active concentration (5 mg/kg BID) had no effect, while the 28-h half-life
conjugate was protective [4] [M]. The paper does not quote the table's "0.04× active" row; it
quotes the Monte-Carlo 25.0× [6.3–98.7×] shortfall, which is derived in §3.4 itself. The
dropped material is the *counter-argument* (duration might substitute for amplitude) and its
rebuttal — an argument the paper never makes, so nothing in it dangles. Restoring it would add
new argument, not support an existing claim.

**10-step assay cascade — no dependency.** `REPORT.md` §12.7's cascade (rows 0–8, ten rows) is a
*different table* from the paper's Table 9, which comes from `REPORT.md` §12.5 and which Step 2
verified at ten rows. §4.4's "Table 9 sequences ten experiments" therefore refers to content the
paper contains. Two claims that touch cascade material carry their own numbers where they
appear: §3.3's serum correction (2.3×/3.8×/5.2×/5.0× [C]) and §3.8's assay-bias sentence
(tissue Emax 57–82% against 92–98% in a coactivator-rich reporter; H12 rank correlations 0.73
and 0.59 [Mod]). Neither points at the cascade.

**Appendix file inventory — one narrow gap, closed.** The paper's Data and Code Availability
section already re-expresses the inventory's substance (the six `src/analysis/` components and
the processed outputs with their row counts). The exception: §2.4 asserts that PPARA, PPARD and
PPARG were in the feature space of all 24 datasets, "so every reported zero is a measured
non-detection" — a claim that rests on `retina_sc_gene_presence.tsv`, which the appendix listed
and the paper's availability section did not. That filename is now listed, with one clause
saying what it distinguishes and which section depends on it. The inventory's two ⚠ notes
(the `opentargets__*` leakage columns and the held-out answer key) are benchmark-protocol
instructions, not support for any claim in the paper, and stay out.

**Decided against: reviving the dropped pravastatin paragraph.** Step 1 asked whether
`REPORT.md` §5.3's pravastatin passage should come back to give reference 10 an in-body citation
site. **No.** Reference 10 being uncited is a bibliographic untidiness, not an unsupported
claim, and the **Note on reference use** already states plainly that [9] and [10] support report
passages this condensation does not reproduce. Restoring the paragraph would add a scientific
claim to the paper, which this step is forbidden to do. The same reasoning applies to [9].

#### B2 — the five metadata sections now exist

Placement follows journal convention: identity at the front, declarations at the back.

| Section | Where | Content |
|---|---|---|
| Affiliations | under the keywords | `TODO:` — department, institution, city, country, numbered against the author list |
| Corresponding author | under the keywords | `TODO:` — name, postal address, email |
| Funding | after Data and Code Availability, before References | `TODO:` — grants with funder and award number, or an explicit "no external funding", plus any funder role |
| Competing Interests | same | `TODO:` — financial and non-financial, per author, or an explicit "none declared"; notes that the eight assessed compounds have identifiable sponsors |
| Author Contributions | same | `TODO:` — per author, CRediT roles; names the six computational components that need attribution |

**Nothing was invented.** `grep -nE "TODO" PAPER.md` → **5 hits, all of them the five
placeholders above.** No name, institution, department, city, email address, grant number or
funder name appears anywhere in the file. The placeholders say what is needed and who must
supply it; each is a sentence a human can replace without having to reconstruct what was meant.

#### B1 — the author line is unchanged, and this is the user's decision

`author: "OSPF Ayurveda Knowledge Graph Project"` is untouched, per Assumption 2.

> **For the user.** The paper is attributed to an organisation, not to people. Journals require
> named human authors who each meet authorship criteria, in an agreed order, with a named
> corresponding author. Only you can decide who those people are. Until you do, the five
> placeholders above cannot be filled, and three of them (affiliations, corresponding author,
> contributions) are per-author and cannot even be drafted. This is the one blocking item in
> this chain that no step can resolve.

#### B3 — the computational/non-clinical disclosure is now prominent

A bold standalone line sits immediately under the title block, before the keywords: the work is
computational and literature-based, contains no new experimental data, is not a clinical
recommendation, and every candidate, margin and ranking requires experimental validation. The
sentence at the end of §4.6 was **kept** — it reads naturally as the close of the limitations
list, and a reader who starts at the discussion still meets it. The two statements agree; the
front one is the stronger, adding "no new experimental data" and naming the ranking explicitly,
which matters for a paper whose subject is drug candidates.

#### Checks run

- `grep -nE "TODO" PAPER.md` → **5**, each an intended placeholder (listed above).
- No invented name, affiliation, email, city, grant number or funder anywhere: verified by
  reading the full diff of added lines.
- `pandoc PAPER.md -t html` → parses, **no warnings**.
- Author line byte-identical to before this step.
- The 6.4:1 figure, its [C] tag and the "hypothesis, not a finding" qualification are unchanged;
  no scientific claim, number or verdict was altered in this step.
- `git status --porcelain` → only `PAPER.md` modified.

#### What Step 4 needs to know

- **New prose to check for rendering hygiene:** the §3.5 RXR sentence (contains `RXRA + RXRB +
  RXRG`, no subscripts), the front-matter disclosure line, the two front-matter metadata
  paragraphs, the three new back-matter `#` sections, and the lengthened
  `retina_sc_gene_presence.tsv` clause in Data and Code Availability. None uses tilde subscripts;
  the em dashes and `≥`/`×` characters match the paper's existing usage.
- The three new back-matter sections are `#`-level headings, matching `# Data and Code
  Availability` and `# References`. They will appear in any generated table of contents and
  must not be mistaken for body sections when Step 5 checks pagination.
- §3.5 is now a longer paragraph than before; Step 5 should confirm it does not create a bad
  page break in the PDF.

### Status — 2026-11-29 — step 4: Rendering hygiene (E1, E2 markdown side)

`PAPER.md` is the only content file modified (19 insertions, 15 deletions). `REPORT.md`, the rest
of the report directory and everything under `src/` are untouched. **Every change is markup-only:**
reversing each edit mechanically on the new file reproduces the previous commit byte for byte.
No claim, number, verdict, citation or wording changed. (The one wording-adjacent edit, the label
on the Figure 1 note, is described under E2.)

#### E1 — the convention chosen, and why

The paper had three things sharing the `~` character plus Unicode subscripts: 26 tilde-subscript
delimiters (13 closed pairs), 14 approximation signs ("~10%", "~$15k") that were never
subscripts, and digit subscripts already in Unicode (`EC₅₀`, `log₂`, `log₁₀`, `pEC₅₀`). The 14
approximation tildes were the real hazard: pandoc only treats `~…~` as a subscript when no
whitespace lies between the pair, which is why they happened not to pair up, but nothing in the
markup protected them.

**Rule applied.**

1. **Digits, and short index labels whose every character has a Unicode subscript → Unicode.**
   Digit subscripts were already Unicode and are unchanged. `J~in~`, `k~t~`, `k~a~` became
   `Jᵢₙ`, `kₜ`, `kₐ` (§2.5 burden model and §3.7's E\* expression). Rendered in headless Chrome
   to confirm the glyphs exist and sit correctly before committing to them.
2. **Descriptive word labels → pandoc tilde subscript, all kept and all closed.**
   `C~u,retina~`, `V~vitreous~`, `V~retina~`, `f~u,retina~`, `f~u,assay~`, `C~aqueous~`,
   `C~plasma,total~`, `f~u,plasma~`. Unicode has no subscript `q` or `y`, so `aqueous` and `assay`
   cannot be written in Unicode at all. Writing only the representable ones in Unicode would
   leave `(C~aqueous~/Cₚₗₐₛₘₐ,ₜₒₜₐₗ)` mixing two conventions *inside one formula*, and
   `fᵤ,ᵣₑₜᵢₙₐ` beside `f~u,assay~` inside one sentence. Keeping the whole word-label family in
   tilde markup avoids that, and pandoc emits a real `<sub>` / `w:vertAlign` for them in every
   writer. **This reads the instruction ("prefer Unicode where the character exists") as
   applying to symbols and indices, not to whole words.** If an all-Unicode paper is wanted
   instead, it is a mechanical substitution except for the three labels containing `q`/`y`.
3. **`logD`.** No Unicode subscript full stop exists, so `logD₇.₄` (Table 7) became `logD~7.4~`.
   §2.3's `logD(7.4)` was the same quantity in function notation and was normalised to
   `logD~7.4~` so the paper has one spelling of it. This is the only notation change outside the
   rule's letter subscripts; say so if a reviewer prefers the function form.
4. **Approximation signs → `\~`.** All 14 escaped. They render as a literal `~` in every writer
   and can no longer be captured by a subscript pair.

**Left alone deliberately:** `Cavg,ss`, `Cavg`, `Cmax`, `Kp,uu`, `EC₅₀,free` and
`EC₅₀,nominal` are plain text with no subscript markup anywhere in the paper. Subscripting them would add
markup rather than repair it, and they are consistent with each other. Noted so it is not read as
an oversight.

**Accounting for every `~` (34 in the file).**

| Kind | Count | Where |
|---|---|---|
| Tilde-subscript delimiters (unescaped) | 20 = 10 closed pairs | `f~u,assay~` (§2.3), `C~u,retina~`, `V~vitreous~`, `V~retina~`, `f~u,retina~` (the §2.3 equation), `C~aqueous~`, `C~plasma,total~`, `f~u,plasma~` (§2.3 calibration), `logD~7.4~` ×2 (§2.3 Ionisation, Table 7) |
| Escaped `\~` (approximation) | 14 | §2.3 ~10% protein; §2.5 ~190 kDa; §3.3 ~1.0; §3.4 ~90%, ~1,000, ~10³–10⁴×; §3.7 ~2.73, ~1.55; §3.8 ~20×, ~1.8; Table 9 ~$0, ~$15k, ~$40k, ~$75k |

`grep -oP '(?<!\\)~'` → 20; `grep -o '\\~'` → 14; 20 + 14 = 34 = `grep -o '~'`. No unclosed or raw tilde.

#### `E\*` (§3.7)

Renders as `E*` in HTML and DOCX; no `<em>` is opened by it (`grep -c 'E<em>\|<em>\*\|E\*</em>'` → 0).
Kept as `E\*`. The line now reads `E* = kₐ·A/(kₜ·(F−1)) ≈ 0.011`.

#### E2 — Figure 1 box, markdown side

The fenced div was already well-formed. It now has structural hooks so Step 5 never has to match
prose. The AST is:

```
Div .figure-box   children: Div, Table, Div
  Div .figure-caption   children: Para      (the bold caption)
  Div .figure-note      children: Para      (the italic note)
```

- `::: {.figure-box}` is kept exactly as it was, and its colon fences are unchanged.
- The caption and the note each sit in their own class so a CSS rule or a Lua filter can address
  all three by class alone. Nothing depends on the words "Figure 1." or "Olezarsen (matched".
- **Reads correctly with the border absent:** the caption is self-contained ("Figure 1. … ranked
  by certainty … Margin is …"). The note was an unlabelled italic paragraph whose only link to
  the figure was its position inside the box. It now opens "*Note to Figure 1: olezarsen …*".
  That label is the one non-markup character change in this step, made because the task asks
  that the note stand without the border. The sentence after it is unchanged except for the
  capital letter that began it.
- Rendered read-back with the class ignored (pandoc → plain) gives caption, table, note in order,
  each legible on its own.
- Not done, by design: no `custom-style=` attribute (pandoc's docx writer *does* honour that and
  would give a markdown-side route to a Word box, but the plan assigns the docx solution to
  Step 5's committed Lua filter), and no `id` on the div.

#### Tables — all ten checked two independent ways

Raw-line parse (split on unescaped `|`, header vs alignment row vs every body row) against
pandoc's own AST (`-t json`, colspec count vs header cells vs every body-row cell count):

| Table | Line | Columns | Body rows | Raw parse | AST |
|---|---|---|---|---|---|
| Figure 1 | 33 | 5 | 4 | OK | OK |
| 1 | 100 | 6 | 11 | OK | OK |
| 2 | 126 | 4 | 2 | OK | OK |
| 3 | 139 | 6 | 5 | OK | OK |
| 4 | 151 | 6 | 5 | OK | OK |
| 5 | 165 | 4 | 5 | OK | OK |
| 6 | 203 | 2 | 4 | OK | OK |
| 7 | 218 | 6 | 6 | OK | OK |
| 8 | 235 | 6 | 8 | OK | OK |
| 9 | 268 | 5 | 10 | OK | OK |

`malformed tables: 0`, `AST Table blocks: 10`. Header, alignment row and every body row have
the same column count in all ten. Table 7's empty first header cell is intentional and counted.
Each alignment row was checked for well-formed cells (three or more dashes, optional trailing
colon); right-alignment (`---:`) appears on the numeric columns of Tables 1, 3, 4 and 5.

#### YAML front matter

Valid. Parsed with an independent parser (Ruby Psych `safe_load`) as well as pandoc's own:
`title`, `author`, `date` are all strings, and the title **contains `": "`** which is safe
because the whole value is double-quoted. Pandoc returns the title intact
(`…Diabetic Retinopathy: A Quantitative Exposure Analysis…`). Exactly two `---` delimiter lines
open the file. **No change was needed.**

#### Checks run, with output

```
$ pandoc PAPER.md -t html -o <scratch>/paper_body.html
exit=0  stderr_bytes=0

$ pandoc PAPER.md -t docx -o /tmp/_check.docx
exit=0  stderr_bytes=0        (/tmp/_check.docx written, 37,666 bytes)

$ pandoc PAPER.md -t html --fail-if-warnings -o /dev/null
exit=0

$ pandoc PAPER.md -t html --standalone -o <scratch>/paper_full.html
exit=0  stderr=0B
```

`grep -n ':::' PAPER.md` → six lines, all intended: the outer `.figure-box` open (27) and close
(44), and the `.figure-caption` (29/31) and `.figure-note` (40/42) open/close pairs.

HTML read-back (rendered to plain text, then scanned): `:::` → 0, `{.` → 0, backslash → 0,
`[@` → 0, `figure-box` → 0, raw `<sub>` → 0. Literal `~` → 14, each one an intended
approximation sign (printed and read, all 14 in context). The HTML carries exactly **10
`<sub>` elements** (`7.4`×2, `aqueous`, `plasma,total`, `retina`, `u,assay`, `u,plasma`,
`u,retina`×2, `vitreous`) matching the 10 intended pairs.

DOCX read-back: `:::` → 0, `{.` → 0, literal `~` → 14, and **10 `w:vertAlign="subscript"` runs**
in `word/document.xml`, again matching. Unicode glyphs `kₜ kₐ Jᵢₙ` survive in both. The figure-box
is, as expected, not visible in the docx: that is Step 5's job.

#### What Step 5 needs to know

- **Hooks:** target `.figure-box`, `.figure-caption`, `.figure-note` by class in both the CSS and
  the Lua filter. Pandoc's docx writer ignores all three unless a filter acts on them, so the
  filter must wrap or restyle the Div itself (a bordered single-cell table or paragraph borders
  via a custom style). The plain-text fallback for Word is the caption, the table and the note
  in order, which already reads correctly.
- **Column widths come from the alignment-row dash counts.** Every pipe-table row in this paper
  exceeds pandoc's `--columns` (72), so pandoc ignores content width and assigns relative column
  widths from the dashes in the `|---|---|` row. All separator rows use an identical `---` per
  column, giving **equal-width columns**, which is the cause of E4's narrow Rationale column in
  Figure 1 and likely of cramped long-text columns in Tables 7–9. Changing the dash counts is a
  zero-content-change markdown lever Step 5 can use; it was not touched here because it is a
  layout decision, not a hygiene one.
- Tilde subscripts survive to PDF via HTML (`<sub>`), as does the Unicode set, so Step 5 should
  see no raw tildes; the 14 `~` that do appear in the PDF are intentional.
- Line numbers in `PAPER.md` have shifted by +4 after the Figure 1 box (new div fences).

---

## Status — 2026-12-07 — step 7: independent adversarial audit of steps 1–6

Steps 1–6 were each verified by the same pass that performed them, in this document. That is
self-report, not verification. This pass re-checked all twenty issues with ten read-only
subagents, each given the **source note** as its authority and told explicitly that the status
sections above are not evidence. A single writer held edit authority on `PAPER.md`; the agents
reported and did not edit.

Agents and their skills: `literature-reviewer` (references), `admet-predictor` (exposure
model), `target-profiler` (expression and genetics), `pathway-analyst` (FGF21 relay and efflux
axis), `sar-analyst` (ligand design), `safety-pharmacologist` (safety framing and hazard
language), `candidate-ranker` (Figure 1 and Table 8), `clinical-feasibility-assessor`
(Table 9 and the experimental programme), `avoid-ai-writing` (prose), and one production agent
(E1–E6, PDF and DOCX internals).

Triage rule applied, unchanged from the plan: transcription errors, arithmetic errors and
internal contradictions were corrected; anything that would require inventing a number or
re-deriving the science was **flagged below and left in place**.

### Convergent findings — independently reported by two or more agents

These carry the most weight, because the agents did not see each other's work.

| Finding | Agents | Disposition |
|---|---|---|
| "4.5 log median-versus-median" contradicts the paper's own Tables 3 and 8, which both give 4.18 | 2 | Fixed → "4.2 median-versus-median (15,000 nM against 1.0 nM)", retagged `[M]` → `[C]` |
| Table 8's pChEMBL column mixes one **median** (fenofibric acid 4.82) with seven best-measured **maxima**, and the asymmetry runs in the direction that widens the gap between rows 1 and 3 | 3 | Fixed → header now says "best measured"; caption gives every median |
| FIELD and ACCORD-Eye, the paper's foundational premise, were cited nowhere in the reference list | 3 | Fixed → added as refs [19] and [20], PMIDs 17988728 and 20587587, both resolved against NCBI E-utilities |
| §4.1's "explained by none of the four proposed limbs" contradicts its own next clause, resolution (i) | 2 | Fixed → names the excluded limb; the systemic limb now "survives by elimination rather than by positive evidence" |
| "the most robust conclusion in this work" ranks an `[R]`-anchored inference above the paper's `[M]`-graded power-bounded null | 2 | Fixed → overclaim removed, staging stated as reasoned |
| Figure 1's "Probe, 12 wk" — the twelve weeks is supported nowhere in the paper and matches no Table 9 item | 2 | Fixed → "Mechanistic probe (preclinical)" |
| §4.5's "macrophage uptake is the only catabolic route" is the opposite sign to §3.7's own burden model, which puts all three scavenger receptors in the influx term | 2 | Fixed → contradiction now stated explicitly as unresolved, with the condition that decides it |
| `ocular_exposure_margins.tsv` does not reproduce the published margins directly | 2 | Flagged, see below |

### Errors found and fixed, by issue

**A1–A6 (citation integrity) — verified clean, and extended.** The `literature-reviewer` agent
re-resolved all fourteen references against Europe PMC and NCBI E-utilities and found **zero
bibliographic mismatches** — every title, author list, journal, year, volume, pages and PMID
matches. The four database versions in [15]–[18] were re-confirmed against each provider's own
live release endpoint (Census `release.json`, HPA release history, ChEMBL `status.json`, GEO).
Step 1's work holds. A2's disclosure line is confirmed deleted.

What Step 1 missed: six load-bearing sources were cited nowhere. Added as [19] FIELD,
[20] ACCORD-Eye, [21] the retinal FGF21 concentration–response that anchors the entire active
concentration of §3.4, and [22] the hepatic Kp,uu comparator of §3.3. The remaining two classes —
the four FDA labels and the nine PDB entries — are now named at the point of use and under
Data and code availability, and the reference-use note states that they are deliberately not
list entries. Numbering 1–18 was left stable and the new entries appended, so no existing
citation moved.

**A4 (attribution) — one escalated conflict resolved against the source note.** An agent
proposed changing §3.2 to say the microglial model "reports no baseline phenotype", on the
plan's rule that the source note wins. Primary text of ref [3] was fetched: **the paper is
right and the source note is imprecise.** Applying the rule mechanically would have introduced
an error into a correct sentence. A second agent reached the same conclusion from the same
text independently. No change made. The rule needs the qualifier that it yields to primary text.

Two genuine attribution defects were found and fixed, both in Table 2, and both the exact
conflation §3.2 exists to warn against: the mitochondrial-dysfunction and senescence readouts
were measured in **cultured brain endothelium from the global knockout**, not the conditional
retina; and the TNFα rise was measured in **global-knockout primary microglia**, not the
conditional retina. Both rows now say so.

**C1 (dropped content) — one restoration.** `REPORT.md` §1's observation that no compound in
the ranking accelerates lipid *clearance* from the retina — every one reduces what arrives — was
dropped in condensation, while §3.7 and conclusion 9 continue to rest on it. Restored as a note
after Table 8. §3.2's omission of ref [2]'s oxygen-induced-retinopathy arm was also restored:
it is a non-diabetic **disease** phenotype, and it weakens the diabetes-dependence inference
that §4.3's staging argument is built on.

**D1 (tagging) — eleven tags corrected.** Found by three agents separately. `[M]` → `[C]` where
the number is arithmetic rather than measurement (the isoform-reversal multiples, the summed RXR
detection, the 79%-neutral count, the log-gap figures); `[M]` → `[R]` where no computation exists
(the detection-artefact claim, the logD from an assumed pKa, the HPA-cohort isoform lead);
`[C]` → `[Mod]` where the figure is Monte-Carlo output (the serum-correction factors, the
logD > 5 count); and `[C]` → `[Mod]` for the hepatoselectivity ordering. Three previously
untagged quantitative claims now carry tags: the inclisiran apoB comparison `[R]`, the
apoA-I/rHDL/cyclodextrin barrier claim `[R]`, and the PPARδ pro-angiogenic direction `[R]`.
The last of these matters most: it is the assumption the paper's central hazard finding rests on,
and it was stated as fact.

**D5 (table consistency) — self-refuting arithmetic in two places.**

1. §3.4 said PF-05231023 at 50–100 ng/mL equals 10,263–20,526 pg/mL of FGF21 "once the ~90%
   scaffold mass is removed". Removing 90% of 100 ng/mL gives 10,000 pg/mL, not 20,526 — the
   sentence contradicts itself by exactly 2×. The conjugate carries **two** 19.5 kDa arms on
   ~190 kDa, so the hormone is 20.5% of the mass and the scaffold is **79%**; ~90% is the
   single-arm fraction. The source note carries the same error, but this one is falsifiable from
   masses stated in the paper's own §2.5, so "the source note wins" does not protect it.
   Corrected to ~79%, with the stoichiometry now shown. **Four prior passes left this standing.**
2. §3.7 said going neutral gives "a 1.16 log advantage" between 2.73 and 1.55 log units.
   2.73 − 1.55 = 1.18. The selectivity grid adjudicates it at 1.186 and its own column
   differences are 1.19, 1.19, 1.18. Corrected to 1.54 and 1.19, with the derivation shown.

Also fixed: "Twenty-six PPARα EC₅₀ determinations" was 25 uncensored plus 6 censored (found
independently by two agents); `0.00074` was not self-reciprocal with its own "1,340×";
"two-compartment burden model" has one state variable, not two; Table 6 was missing the
acceptor-0.5 row and marking as **controlled** a row its own model output marks
`controlled=False`; three of 3,732 activities were unaccounted for; Table 5 was missing its
seladelpar row; and Table 7's doses were bare medians of intervals spanning ~400-fold.

**C2, D2, D3, D4 — verified, no change needed.** Table 9 has exactly ten rows; items 1–7 sum to
exactly $300–470k; all seven kill criteria map to real content. All four margins and their
fold-shortfalls now agree across all five statement sites — Step 2's fix holds. The 10× EC₅₀
conditional in §4.4 is arithmetically true and correctly excludes the two compounds it omits.
The Sobol indices 19% and 69% are correct against the source. Table 4's two superficially
similar values (0.027 and 0.0267) are different quantities and both right — a naive text search
false-positives here.

**E1–E6 — see the production note below.**

### Flagged, not changed — these need a decision

Per the plan's rule, *any number that does not trace gets flagged here, not quietly changed.*

1. **B1, the author line.** Unchanged, as Assumption 2 requires. "OSPF Ayurveda Knowledge Graph
   Project" is an organisation. Only the user can supply author names. Five placeholder sections
   now exist and all carry `TODO:`. **This is the one item in the whole list that no amount of
   further work can close.**
2. **Table 9's costs and durations are likely low by 2–4×.** The `clinical-feasibility-assessor`
   agent judged items 1–7 to run roughly $900k–2.0M over 24–36 months against the stated
   $300–470k over 9–12 months, driven by item 5 (the cited diabetic model runs six months of
   STZ diabetes before any readout, two Cre lines need compound-genotype breeding, and ocular
   LC-MS needs separate pooled cohorts), item 7 (the five LXR candidates are patent compounds
   requiring synthesis, not catalogue items), item 6 (diabetic donor-eye accrual, which the
   paper's own limitation (ix) says does not exist) and item 8 (the only human-subjects row,
   costed with no ethics, consent or data-use line anywhere). **Re-costing would invent numbers
   no source carries.** The caption now states the assumptions these figures depend on and names
   the items that depend on resources that may not exist, without changing any figure.
3. **"30–50% triglyceride reduction `[M]`" has no named source.** `retinal-exposure-model.md`
   names none either, so the `[M]` tag's own "source named" requirement is unearned. This is
   load-bearing: the 37–92× hepatic concentration back-calculation and conclusion 2 both rest
   on it. Fixing it requires adding a citation no source note supplies.
4. **`ocular_exposure_margins.tsv` does not reproduce the published margins directly** (two
   agents). The file has 36 rows and the published figures are recoverable only by re-running the
   model, not by reading the table. Nothing in the paper is wrong; the reproducibility claim
   under Data and code availability is weaker than it reads.
5. **The 5 > 6 > 7 > 8 ordering of Table 8's non-margin rows traces to no source.** Rows 5–8
   carry no margin and no pChEMBL, so nothing in the table orders them, and the two upstream
   agent reports disagree: `consensus-report.md` scored olezarsen, inclisiran and candesartan
   5.0/5.0/5.0 (a tie) while `p2-repurpose.md` scored inclisiran 6 and candesartan 6 against
   olezarsen 5, which would reverse rows 5 and 6. Not renumbered.
6. **FIELD's and ACCORD-Eye's primary results are recorded nowhere in this repository.** Adding
   the citations was in scope and is done. Re-characterising what the trials showed is not, and
   the one qualifier added — that FIELD's prespecified ocular outcome was the need for first
   laser therapy — comes from the trial's own title. The agents' fuller characterisations of the
   trials were not repo-verified and were **not** incorporated.
7. **§3.8's scaffold doses rest on a two-point potency anchor.** The neutral LLE ceiling is
   fitted on the only two neutral PPARα ligands with reported activity, and reproduces one of
   them at the bottom of a 25-fold measured range. Every derived dose is soft by more than a log
   in both directions. Now stated in the text and as limitation (xiv); the numbers are unchanged
   because re-deriving them is out of scope.
8. **Informational, no change:** 51×, 7.3× and 1.8× are each correct but not reproducible from
   the printed three-significant-figure margins (1/0.136 = 7.35, which rounds to 7.4).

### What this pass adds to the paper's own argument

Three changes are substantive enough to name, because each removes a conclusion the sources do
not support:

- **§3.4's FGF21 verdict was stated more firmly than its source note.** The source devotes a
  section to the native-FGF21 experiment being "the strongest argument *in favour* of the relay"
  — it isolates duration, not amplitude — and a further section to "one honest point against my
  verdict", that *Fgf21*^−/−^ mice show **increased** neovascularisation. Neither appeared in the
  paper. Both now do, in §3.4 and limitation (x).
- **The surviving adiponectin route inherits the same shortfall it was taken to escape.** The
  source states that the FGF21-to-adiponectin step has been shown in humans only at analog
  concentrations a fibrate cannot reach. The paper called that step merely "unquantified", and
  conclusion 4 implied an open question where the source says the single human demonstration is
  out of reach. Both corrected.
- **Conclusion 9 attributed the favourable efflux arithmetic to LXR**, the arm the source says
  **fails** in the regime that defines the disease: "if retinal ABCA1 is as suppressed as the
  lesion requires, the inducer is the wrong arm and the direct acceptor is the right one." The
  conclusion now splits the arm in two and names the parameter that decides between them.

A safety-scope statement was added as limitation (xiii): no systematic safety, toxicology or
drug–drug-interaction assessment was performed, hazards are noted only where they bear on target
engagement or the retinal endpoint, and their absence elsewhere is not evidence of safety. The
paper ranks candidates and had no such statement.

### Prose

Scanned for roughly fifty AI-writing patterns: **zero hits.** Markdown structure verified
mechanically — ten tables, zero column-count mismatches.
