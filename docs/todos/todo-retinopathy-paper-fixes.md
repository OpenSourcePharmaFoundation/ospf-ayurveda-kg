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
