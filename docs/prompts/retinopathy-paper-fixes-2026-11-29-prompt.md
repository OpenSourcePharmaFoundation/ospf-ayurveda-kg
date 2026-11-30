# Retinopathy paper fixes

category: C
model: sonnet
effort: medium
permissions: auto

Plan doc: `docs/todos/todo-retinopathy-paper-fixes.md`. Target:
`data/reports/disease-explorer/diabetic-retinopathy/2026-10-05/export/paper/PAPER.md`.

Run with `claude-chain docs/prompts/retinopathy-paper-fixes-2026-11-29-prompt.md --stop-on-fail`.

Rules that apply to every step (restated in each step body, since agents cannot read this zone):
- Work directly on branch `local-llm-subproject`. No worktrees.
- Never read `data/holdout/`, `data/processed-blinded-*/` or `.../agents/UNBLINDING-part-b.md`.
- Commit your own work with explicit paths. No AI attribution trailers. No push, no PR.
- Do not modify `REPORT.md` or any other file in the report directory.

## Step 1 References

model: opus
effort: high

<!-- BEGIN CHAIN-STEP-PREAMBLE -->
**Standard chain-step constraints — follow these before and during the task below:**

1. **Read `CLAUDE.md` and the plan doc first.** Read `CLAUDE.md` in full and
   obey it throughout. If this step (or the chain) references a plan, outline
   or to-do doc (usually under `docs/` or `data/`), read it in full before doing
   anything else. Follow what it establishes; do not rediscover or contradict it.
2. **Append a dated status section on completion.** When this step's work is
   done, append a status section to the referenced plan doc (e.g.
   `## Status — YYYY-MM-DD — step N: <name>`) recording what was done, what was
   verified, and anything the next step needs. Use today's real date. If the
   step has no plan doc, put the same summary in your final message instead.
3. **End your final message with a `result:` line.** The very last line must be
   `result: <one-line summary of what this step did>` — nothing after it, not a
   sign-off, not a question, not a tool tally. The chain reads that line to know
   the step finished. Without it the runner has to infer completion from how
   your closing sentence is phrased, which is what makes chains stall.
<!-- END CHAIN-STEP-PREAMBLE -->

**Plan doc:** `docs/todos/todo-retinopathy-paper-fixes.md`. Read it in full first. You are
carrying out **Step 1 — References (issues A1–A6)**.

**Target file:** `data/reports/disease-explorer/diabetic-retinopathy/2026-10-05/export/paper/PAPER.md`
— the only content file you may edit.

**The problem.** This paper's reference entries 1–14 carry titles that a language model wrote
as descriptive summaries of how each source is used, sitting in the position a real
bibliographic title occupies. The PMIDs themselves are genuine and on-topic (spot-checked), so
this is a fabricated-metadata problem, not a fabricated-citation problem. The paper discloses
the defect in an italic line at the end instead of fixing it. Fix it.

**Before you start,** check what is already done: read the plan doc's `## Status` sections and
run `git log --oneline -15`. If a previous attempt at this step partly succeeded, continue from
there rather than redoing it.

**What to do.**

1. Resolve all eighteen references. For each PMID, get the true title, full author string,
   journal, year, volume, issue and pages. Primary route: Europe PMC REST, e.g.
   `curl -s "https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:<pmid>&format=json&resultType=core"`.
   Fallback for anything that returns no hit: NCBI E-utilities. **Reuse the existing helpers
   `src/analysis/fgf21_bridge/pubmed.py` and `src/analysis/fgf21_bridge/pmc.py` read-only —
   do not write a new scraper and do not modify anything under `src/`.** Sleep briefly between
   requests. Three pre-1995 PMIDs (6696872, 1955654, 6626018 — refs 11, 13, 14) returned empty
   from the Europe PMC `EXT_ID` query on 2026-11-29 and specifically need the fallback.
2. Rewrite references 1–14 in one uniform style:
   `Authors. Title. *Journal* Year;Vol(Issue):Pages. PMID xxxxxxx.`
   Keep each entry's existing gloss of what the source is used for **only** if you move it
   somewhere it cannot be mistaken for part of the citation; otherwise drop it.
3. Give refs 15–18 proper versioned database citations (CZ CELLxGENE Discover Census LTS
   2025-11-08; the GEO accessions GSE115828 and GSE160306; Human Protein Atlas with version;
   ChEMBL with release number if you can determine it from files under `data/processed/`).
4. **Check every in-body citation against the source you just resolved**, and settle these
   three specifically:
   - §3.4 claim 1 and the closing paragraph attribute an adiponectin-deletion result "in two
     models" to `[4,5]`. Ref 4 is PMID 28199833 (*Cell Reports* 2017, "FGF21 Administration
     Suppresses Retinal and Choroidal Neovascularization in Mice") and ref 5 is PMID 36943533
     (*Angiogenesis* 2023, a Phase I ROP model). Establish which paper carries the adiponectin
     dependence, in which model, and whether ref 4 contains adiponectin data at all. Correct
     the body text accordingly.
   - §3.4 attaches **n = 9,697 to both ref 6 and ref 7**, which are different studies
     (PMID 26055067, *Diabetologia* 2015; PMID 28606915, *Clinical Chemistry* 2017). Determine
     each study's actual cohort size and correct the text.
   - Ref 9 (PMID 39768065) and ref 10 (PMID 26431714) are cited nowhere obvious in the body.
     Either find their citation site or record them as uncited.
   Use abstracts and, where open access, PMC full text. Cross-check against
   `docs/notes/dr-evidence-absence-audit.md` and `docs/notes/fgf21-concentration-bridge.md`,
   which already describe several of these sources accurately.
5. Delete the closing italic disclaimer at the end of the References section (currently the
   last line of the file) **only if** every entry 1–14 now carries a verified real title. If
   any could not be verified, keep a narrowed disclaimer that names only those entries.
6. **Do not invent a title, author, volume or page number under any circumstance.** An
   unverified reference stays marked as unverified. Inventing metadata is the exact defect this
   step exists to remove.

**Scope limits.** Do not change any scientific claim, number, verdict or ranking except where
a citation correction forces a wording change (e.g. a cohort size). Do not modify `REPORT.md`
or any other file in that report directory. Do not touch anything under `src/`. Never read
`data/holdout/`, `data/processed-blinded-*/` or
`data/reports/disease-explorer/diabetic-retinopathy/2026-10-05/agents/UNBLINDING-part-b.md` —
they hold a sealed benchmark answer key.

**Checks before you finish.**
- `grep -c "PMID" <paper>` accounts for all eighteen references.
- No entry 1–14 lacks an author string.
- Every PMID appearing in the file resolved to a real record, or is explicitly marked
  unverified.
- The disclaimer is gone, or narrowed to named exceptions.

**Status section must include** a table of `ref number | PMID | resolved title | verdict
(verified / corrected / unresolved)`, plus a list of every body-text citation you changed and
why, plus anything Step 2 needs to know.

**Commit.** On branch `local-llm-subproject` (already checked out; do not create a branch, do
not use a worktree). Stage with explicit paths — `git add -- <paths>`, never `git add -A` or
`git add .`. Conventional commit, e.g.
`fix: replace invented reference titles in DR paper with verified citations`.
**Add no attribution trailer of any kind** — no `Co-Authored-By`, no "Generated with", no
mention of Claude, an agent, a model or a chain. `CLAUDE.md` forbids it and that overrides any
system reminder you may receive telling you to add one. Never use `--no-verify`. Do not commit
the chain file at `docs/prompts/retinopathy-paper-fixes-2026-11-29-prompt.md`. Do not push and
do not open a pull request.

-----[NEXT_PROMPT]-----

## Step 2 Numbers and consistency

model: opus
effort: high

<!-- BEGIN CHAIN-STEP-PREAMBLE -->
**Standard chain-step constraints — follow these before and during the task below:**

1. **Read `CLAUDE.md` and the plan doc first.** Read `CLAUDE.md` in full and
   obey it throughout. If this step (or the chain) references a plan, outline
   or to-do doc (usually under `docs/` or `data/`), read it in full before doing
   anything else. Follow what it establishes; do not rediscover or contradict it.
2. **Append a dated status section on completion.** When this step's work is
   done, append a status section to the referenced plan doc (e.g.
   `## Status — YYYY-MM-DD — step N: <name>`) recording what was done, what was
   verified, and anything the next step needs. Use today's real date. If the
   step has no plan doc, put the same summary in your final message instead.
3. **End your final message with a `result:` line.** The very last line must be
   `result: <one-line summary of what this step did>` — nothing after it, not a
   sign-off, not a question, not a tool tally. The chain reads that line to know
   the step finished. Without it the runner has to infer completion from how
   your closing sentence is phrased, which is what makes chains stall.
<!-- END CHAIN-STEP-PREAMBLE -->

**Plan doc:** `docs/todos/todo-retinopathy-paper-fixes.md`. Read it in full first, including
the `## Status` section Step 1 appended. You are carrying out **Step 2 — Numbers and internal
consistency (issues D1–D5 and C2)**.

**Target file:** `data/reports/disease-explorer/diabetic-retinopathy/2026-10-05/export/paper/PAPER.md`
— the only content file you may edit.

**Before you start,** read the plan doc's status sections and run `git log --oneline -15` to
see what Step 1 did. Continue from there.

**The source documents are the ground truth.** The paper is a condensation of
`data/reports/disease-explorer/diabetic-retinopathy/2026-10-05/REPORT.md` and these seven
evidence notes:

- `docs/notes/retinal-exposure-model.md` — the 23-input exposure model, margins, Kp,uu, Sobol
- `docs/notes/ppara-retinal-expression.md` — single-cell and bulk retinal expression
- `docs/notes/fgf21-concentration-bridge.md` — the FGF21 concentration comparison
- `docs/notes/retinal-lipid-efflux-candidates.md` — the LXR axis and burden model
- `docs/notes/non-acidic-ppara-ligand-design.md` — AF-2 geometry, head groups, scaffolds
- `docs/notes/dr-evidence-absence-audit.md` — the absence claims
- `docs/notes/dr-data-gap-closure.md` — affinity, gene–disease and panel acquisition
- `docs/notes/dr-report-changelog.md` — which claims changed and why

**Where the paper and a source note disagree, the source note wins and the paper is corrected
to match.** You are not revising the science. You are removing transcription and consistency
errors.

**What to do.**

1. **Trace every quantitative claim** tagged `[M]`, `[C]`, `[Mod]` or `[R]` to a named source
   document. Build the mapping as you go and record it. The paper's own rule (its note on
   evidence grading, and `dr-report-changelog.md` §9) is that an untagged number is an error —
   so also sweep for untagged quantitative claims and either tag them from their source or
   flag them.
2. **Make the ranking agree with itself (D2, D3).** The ranking is stated twice — the boxed
   Figure 1 below the abstract, and Table 8 in §3.9 — and partially a third and fourth time in
   the abstract and in §5's conclusion 1. Every compound, role, margin, fold-shortfall and
   rationale must agree exactly, at a consistent rounding. Reconcile the variants that already
   differ in presentation: "37–51×", "51×", "0.0198" vs "0.020", "37–1,340×".
3. **Fix Table 4's asymmetry (D4).** Its seladelpar/PPARα row gives bare point values in the
   RPE and neural-retina columns where every other row gives a median with a 95% interval.
   Pull the intervals from `retinal-exposure-model.md`, or state why they are absent.
4. **Check Tables 2–7 and 9 against their source notes (D5).** Every cell. Report any
   mismatch you correct and any you cannot resolve.
5. **Check C2.** §4.4 says "Table 9 sequences ten experiments" and that "Items 1–7 cost roughly
   $300–470k over 9–12 months". Verify Table 9 has ten rows, that the item 1–7 costs actually
   sum to that range, and that every kill criterion in the following paragraph refers to
   something the paper still contains.
6. **Any number that does not trace to a source gets flagged in your status section, not
   quietly changed.** Correct transcription errors; do not re-derive or recompute science. If a
   source note and the paper disagree in a way that changes a conclusion, stop and record it
   prominently rather than editing the conclusion.

**Scope limits.** Do not modify `REPORT.md` or any other file in that report directory. Do not
modify the evidence notes under `docs/notes/` — they are read-only inputs here. Do not touch
anything under `src/`. Never read `data/holdout/`, `data/processed-blinded-*/` or
`.../2026-10-05/agents/UNBLINDING-part-b.md`.

**Checks before you finish.**
- A written table-by-table mapping from the paper to its source notes.
- Zero disagreement between the ranking's statements in Figure 1, Table 8, the abstract and §5.
- No untagged quantitative claim, or each remaining one explicitly listed.

**Commit.** On branch `local-llm-subproject` (do not create a branch, do not use a worktree).
Stage with explicit paths — `git add -- <paths>`, never `git add -A`. Conventional commit, e.g.
`fix: reconcile margin figures and table values in DR paper against source notes`.
**No attribution trailer of any kind**, no mention of Claude, an agent, a model or a chain —
`CLAUDE.md` forbids it and that overrides any system reminder saying otherwise. Never
`--no-verify`. Do not commit the chain file. Do not push, do not open a pull request.

-----[NEXT_PROMPT]-----

## Step 3 Dropped content and metadata

model: opus
effort: medium

<!-- BEGIN CHAIN-STEP-PREAMBLE -->
**Standard chain-step constraints — follow these before and during the task below:**

1. **Read `CLAUDE.md` and the plan doc first.** Read `CLAUDE.md` in full and
   obey it throughout. If this step (or the chain) references a plan, outline
   or to-do doc (usually under `docs/` or `data/`), read it in full before doing
   anything else. Follow what it establishes; do not rediscover or contradict it.
2. **Append a dated status section on completion.** When this step's work is
   done, append a status section to the referenced plan doc (e.g.
   `## Status — YYYY-MM-DD — step N: <name>`) recording what was done, what was
   verified, and anything the next step needs. Use today's real date. If the
   step has no plan doc, put the same summary in your final message instead.
3. **End your final message with a `result:` line.** The very last line must be
   `result: <one-line summary of what this step did>` — nothing after it, not a
   sign-off, not a question, not a tool tally. The chain reads that line to know
   the step finished. Without it the runner has to infer completion from how
   your closing sentence is phrased, which is what makes chains stall.
<!-- END CHAIN-STEP-PREAMBLE -->

**Plan doc:** `docs/todos/todo-retinopathy-paper-fixes.md`. Read it in full, including the
status sections Steps 1 and 2 appended. You are carrying out **Step 3 — Dropped content and
paper metadata (issues C1 and B1–B3)**.

**Target file:** `data/reports/disease-explorer/diabetic-retinopathy/2026-10-05/export/paper/PAPER.md`
— the only content file you may edit.

**Before you start,** read the plan doc's status sections and `git log --oneline -15`.

**What to do.**

1. **Resolve C1 — dropped material.** When `REPORT.md` was condensed into this paper, four
   blocks were left out: the FGF21 caveat table, the 10-step assay cascade, the RXR
   stoichiometry table, and the appendix file inventory. For each, determine whether a sentence
   still in the paper depends on it. The test is narrow — a claim the reader cannot now check
   because its support is gone.
   **Known instance:** §3.5 still asserts "PPARα outnumbers its obligate RXR partner by at
   least 6.4:1 in rods (a hypothesis from transcript detection, not a finding)". The table that
   carried that ratio is gone. Either restore the minimum support from
   `docs/notes/ppara-retinal-expression.md`, or re-word the sentence so it does not assert a
   figure the paper cannot support. Apply the same judgment to the other three blocks.
   Condensation was deliberate: restore the minimum, not the original sections.
2. **Add the metadata structure a reviewed paper needs (B2).** The paper currently has a title,
   an author line, a date and keywords, and nothing else. Add, after the keywords or at the
   end as convention dictates: affiliations, a corresponding author, a funding statement, a
   competing-interests statement, and an author-contributions statement.
   **Use explicit `TODO:` placeholders. Invent nothing** — no names, no institutions, no grant
   numbers, no email addresses. A placeholder that says what is needed is correct here; a
   plausible-looking fabrication is the failure mode this whole chain is fixing.
3. **Leave the author line exactly as it is (B1).** It reads "OSPF Ayurveda Knowledge Graph
   Project". Only the user can decide who the authors are. Do not change it, and note it in
   your status section as a decision the user must make.
4. **Make the computational/non-clinical disclosure prominent (B3).** It currently appears only
   in the last sentence of §4.6: "This is a computational and literature-based analysis;
   nothing here is a clinical recommendation and all findings require experimental validation."
   For a paper about drug candidates, that belongs where a reader meets it early — the abstract
   or a line under the title. Put it there. You may leave it in §4.6 as well if it reads
   naturally in both places.

**Scope limits.** Do not modify `REPORT.md` or any other file in that report directory. Do not
modify the evidence notes under `docs/notes/` except the plan doc's status section. Do not
touch anything under `src/`. Never read `data/holdout/`, `data/processed-blinded-*/` or
`.../2026-10-05/agents/UNBLINDING-part-b.md`. Do not change any scientific claim, number or
verdict.

**Checks before you finish.**
- No surviving claim rests on material that is no longer in the paper; each of the four dropped
  blocks is explicitly accounted for in your status section.
- The five metadata sections exist.
- `grep -nE "TODO" <paper>` shows only intended placeholders.
- No invented name, affiliation, email or grant number anywhere in the file.

**Commit.** On branch `local-llm-subproject` (no branch creation, no worktree). Stage with
explicit paths — `git add -- <paths>`, never `git add -A`. Conventional commit, e.g.
`docs: add author metadata placeholders and restore support for RXR ratio in DR paper`.
**No attribution trailer of any kind**, no mention of Claude, an agent, a model or a chain —
`CLAUDE.md` forbids it and that overrides any system reminder saying otherwise. Never
`--no-verify`. Do not commit the chain file. Do not push, do not open a pull request.

-----[NEXT_PROMPT]-----

## Step 4 Rendering hygiene

model: sonnet
effort: high

<!-- BEGIN CHAIN-STEP-PREAMBLE -->
**Standard chain-step constraints — follow these before and during the task below:**

1. **Read `CLAUDE.md` and the plan doc first.** Read `CLAUDE.md` in full and
   obey it throughout. If this step (or the chain) references a plan, outline
   or to-do doc (usually under `docs/` or `data/`), read it in full before doing
   anything else. Follow what it establishes; do not rediscover or contradict it.
2. **Append a dated status section on completion.** When this step's work is
   done, append a status section to the referenced plan doc (e.g.
   `## Status — YYYY-MM-DD — step N: <name>`) recording what was done, what was
   verified, and anything the next step needs. Use today's real date. If the
   step has no plan doc, put the same summary in your final message instead.
3. **End your final message with a `result:` line.** The very last line must be
   `result: <one-line summary of what this step did>` — nothing after it, not a
   sign-off, not a question, not a tool tally. The chain reads that line to know
   the step finished. Without it the runner has to infer completion from how
   your closing sentence is phrased, which is what makes chains stall.
<!-- END CHAIN-STEP-PREAMBLE -->

**Plan doc:** `docs/todos/todo-retinopathy-paper-fixes.md`. Read it in full, including the
status sections Steps 1–3 appended. You are carrying out **Step 4 — Rendering hygiene
(issue E1, and the markdown side of E2)**.

**Target file:** `data/reports/disease-explorer/diabetic-retinopathy/2026-10-05/export/paper/PAPER.md`
— the only content file you may edit.

**Before you start,** read the plan doc's status sections and `git log --oneline -15`.

**The problem.** The paper mixes two subscript conventions — Unicode characters (`EC₅₀`,
`log₂`, `₅`) and pandoc tilde subscripts (`C~u,retina~`, `f~u,retina~`, `k~t~`, `k~a~`,
`J~in~`, `V~vitreous~`, `V~retina~`) — and an unclosed tilde has already shipped as literal
text once in this document's history. Pandoc's docx writer also ignores the `::: {.figure-box}`
fenced div that wraps Figure 1, so the box is invisible in Word; the previous export worked
around that with a throwaway script keyed to literal strings, in a temp directory that no
longer exists.

**What to do.**

1. **Normalise subscript markup.** Choose one convention and apply it throughout. Unicode
   subscripts survive every writer (HTML, docx, PDF) without markup, so prefer them where the
   character exists; keep tilde subscripts only where no Unicode character does, and make sure
   every one is correctly opened and closed. Verify no raw or unclosed tilde survives anywhere.
   Account for every `~` in the file and confirm each is intentional.
2. **Check `E\*`** (an escaped asterisk in §3.7) renders as `E*` and not as the start of
   emphasis.
3. **Make the Figure 1 box robust (E2, markdown side).** Keep the `::: {.figure-box}` div —
   Step 5 will style it with CSS and, for docx, a committed pandoc Lua filter. Your job is to
   make sure the div is well-formed, that its content does not depend on the class being
   honoured to be readable, and that the caption and the italic note inside it would still make
   sense if the border were absent. Do not leave Step 5 needing to find content by matching
   literal prose.
4. **Verify every table.** Each table's pipe syntax must be well-formed, every row's column
   count must match its header, and the alignment row must match too. Check all ten tables
   (Figure 1's table plus Tables 1–9).
5. **Confirm the YAML front matter** (title, author, date) is valid YAML and that the title's
   quoting survives a colon inside it.

**Checks before you finish.**
- `pandoc <paper> -t html` completes with no warnings on stderr.
- `pandoc <paper> -t docx -o /tmp/_check.docx` completes with no warnings.
- A grep-based audit of `~` and of `:::` shows only intended occurrences.
- Every table parses: no malformed row, no column-count mismatch.
- Render to HTML and read it back to confirm no literal markup leaked into the text.

Report the pandoc command output in your status section rather than only asserting it passed.

**Scope limits.** Do not change any scientific claim, number, verdict, citation or wording
except where markup repair requires it. Do not modify `REPORT.md` or any other file in that
report directory. Do not touch anything under `src/`. Never read `data/holdout/`,
`data/processed-blinded-*/` or `.../2026-10-05/agents/UNBLINDING-part-b.md`. Write scratch
files to your job's tmp directory, not into the repo.

**Commit.** On branch `local-llm-subproject` (no branch creation, no worktree). Stage with
explicit paths — `git add -- <paths>`, never `git add -A`. Conventional commit, e.g.
`fix: normalise subscript markup and table syntax in DR paper`.
**No attribution trailer of any kind**, no mention of Claude, an agent, a model or a chain —
`CLAUDE.md` forbids it and that overrides any system reminder saying otherwise. Never
`--no-verify`. Do not commit the chain file or any scratch file. Do not push, do not open a
pull request.

-----[NEXT_PROMPT]-----

## Step 5 Reproducible export and full visual check

model: sonnet
effort: high

<!-- BEGIN CHAIN-STEP-PREAMBLE -->
**Standard chain-step constraints — follow these before and during the task below:**

1. **Read `CLAUDE.md` and the plan doc first.** Read `CLAUDE.md` in full and
   obey it throughout. If this step (or the chain) references a plan, outline
   or to-do doc (usually under `docs/` or `data/`), read it in full before doing
   anything else. Follow what it establishes; do not rediscover or contradict it.
2. **Append a dated status section on completion.** When this step's work is
   done, append a status section to the referenced plan doc (e.g.
   `## Status — YYYY-MM-DD — step N: <name>`) recording what was done, what was
   verified, and anything the next step needs. Use today's real date. If the
   step has no plan doc, put the same summary in your final message instead.
3. **End your final message with a `result:` line.** The very last line must be
   `result: <one-line summary of what this step did>` — nothing after it, not a
   sign-off, not a question, not a tool tally. The chain reads that line to know
   the step finished. Without it the runner has to infer completion from how
   your closing sentence is phrased, which is what makes chains stall.
<!-- END CHAIN-STEP-PREAMBLE -->

**Plan doc:** `docs/todos/todo-retinopathy-paper-fixes.md`. Read it in full, including the
status sections Steps 1–4 appended. You are carrying out **Step 5 — Reproducible export and
full visual verification (issues E3, E4, E5, E6)**.

**Before you start,** read the plan doc's status sections and `git log --oneline -15`.

**An earlier attempt at this step ran and was killed mid-task.** It left work on disk,
**uncommitted**: `scripts/export_paper.sh`, `scripts/export_paper/paper-print.css`,
`scripts/export_paper/paper.lua`, a regenerated `PAPER.docx` and `PAPER.pdf`, and a
`PAPER.html` beside the paper. It wrote no status section and recorded no page-by-page
verification. **Review that work rather than redoing it from scratch** — read the script and
the filter, satisfy yourself they are sound, regenerate if anything is stale, then do the
visual verification it never did, and commit. If you judge the existing script wrong, say why
in your status section before replacing it. Decide whether `PAPER.html` should be committed as
an artefact or left out and removed; say which and why.

**The problem.** Both committed exports — `PAPER.docx` and `PAPER.pdf`, beside the markdown at
`data/reports/disease-explorer/diabetic-retinopathy/2026-10-05/export/paper/` — were produced
ad hoc by throwaway tooling that no longer exists. There is no way to regenerate them. Nobody
has ever opened the DOCX, and only pages 1–3 of the 15-page PDF have ever been looked at.
Steps 1–4 changed the markdown, so both artefacts are now stale.

**Environment, already checked on this machine — do not waste time rediscovering it.**
`pandoc` 3.12.1 is at `/opt/homebrew/bin/pandoc`. **No PDF engine is installed** — xelatex,
pdflatex, lualatex, tectonic, typst, weasyprint, wkhtmltopdf and prince are all absent, and
`pandoc -o out.pdf` will therefore fail. Chrome is at
`/Applications/Google Chrome.app/Contents/MacOS/Google Chrome` and its headless
`--print-to-pdf` is the available PDF route. LibreOffice is not installed.

**What to do.**

1. **Write `scripts/export_paper.sh`** — committed, executable, idempotent, and the single
   command that regenerates both artefacts. Design:
   - DOCX: `pandoc` straight to `.docx`.
   - PDF: `pandoc` to a standalone HTML file with an inline print stylesheet (A4 or Letter,
     sensible margins, a readable body size, table styling that keeps the wide tables legible,
     and a real border and background for the `.figure-box` div), then headless Chrome
     `--headless --disable-gpu --no-pdf-header-footer --print-to-pdf=<out>` over that HTML.
   - Solve the docx figure-box problem (E2) **durably**: a pandoc Lua filter committed
     alongside the script, or a reference-docx, so the box or an equivalent visual treatment
     survives into Word. **Do not** post-process by matching literal prose such as "Figure 1."
     or "Olezarsen (matched" — that is what broke last time.
   - Take the paper path as an optional argument, defaulting to the DR paper. Fail loudly with
     a clear message if a tool is missing.
2. **Regenerate both artefacts** with that script.
3. **Look at every page of the PDF.** Use the `Read` tool's `pages` parameter — it renders PDF
   pages visually. **Read at most 2 pages per call** (e.g. `pages: "1-2"`, then `"3-4"`, and so
   on) and write your findings for those pages into a scratch notes file in your job's tmp
   directory immediately after each call, before making the next one. Rendered pages are very
   large; a previous attempt at this step read too many at once, exhausted its context and was
   killed mid-task without committing. Keep going until you have covered page 1 through the
   last page. For each page check: tables do not overflow the page width or run off the edge;
   no table header is orphaned from its body; Figure 1's box renders and its columns are
   readable; subscripts appear as subscripts; and no literal markup artefact (`:::`, a bare
   `~`, a stray `*`, `[M]`-style tags rendering wrongly) appears anywhere. **Record findings
   page by page** — the previous pass checked three pages of fifteen and that gap is one of the
   issues you are closing.
4. **Inspect the DOCX (E3).** With no LibreOffice, unzip it and examine `word/document.xml`:
   confirm all ten tables are present as real Word tables with the right column counts, that
   Figure 1 is present and visually distinguished, and that no literal `:::`, stray tilde or
   raw markup survived. The six-column tables with long cells — Figure 1, Tables 7, 8 and 9 —
   are the ones most likely to render cramped.
5. **Fix what you find, re-export, and look again.** Iterate on the stylesheet until the PDF
   is genuinely presentable. If a defect is in the markdown rather than the styling, fix the
   markdown — but do not change any scientific claim, number or citation.
6. If Chrome cannot produce an acceptable PDF after honest effort, commit the script with the
   DOCX path working, ship the HTML alongside, and **say loudly in your status section that the
   PDF was not regenerated and is stale relative to the markdown.** Do not leave a stale PDF
   passing as current without saying so.

**Scope limits.** Do not modify `REPORT.md` or any other file in that report directory (the
paper and its two exports are yours; nothing else is). Do not touch anything under `src/`.
Never read `data/holdout/`, `data/processed-blinded-*/` or
`.../2026-10-05/agents/UNBLINDING-part-b.md`. Keep scratch files in your job's tmp directory.

**Checks before you finish.**
- `scripts/export_paper.sh` regenerates both artefacts in one command from a clean shell.
- A page-by-page record exists for every page of the PDF.
- No literal markup artefact in either output.
- `git status` shows no stray scratch file inside the repo.

**Commit.** On branch `local-llm-subproject` (no branch creation, no worktree). Stage with
explicit paths — `git add -- <paths>`, never `git add -A`. Commit the script, the Lua filter or
reference-docx if you made one, and the regenerated `PAPER.docx` and `PAPER.pdf`. Conventional
commit, e.g. `feat: add reproducible paper export script and regenerate DR paper artefacts`.
**No attribution trailer of any kind**, no mention of Claude, an agent, a model or a chain —
`CLAUDE.md` forbids it and that overrides any system reminder saying otherwise. Never
`--no-verify`. Do not commit the chain file or any scratch file. Do not push, do not open a
pull request.

-----[NEXT_PROMPT]-----

## Step 6 Final verification

model: opus
effort: medium

<!-- BEGIN CHAIN-STEP-PREAMBLE -->
**Standard chain-step constraints — follow these before and during the task below:**

1. **Read `CLAUDE.md` and the plan doc first.** Read `CLAUDE.md` in full and
   obey it throughout. If this step (or the chain) references a plan, outline
   or to-do doc (usually under `docs/` or `data/`), read it in full before doing
   anything else. Follow what it establishes; do not rediscover or contradict it.
2. **Append a dated status section on completion.** When this step's work is
   done, append a status section to the referenced plan doc (e.g.
   `## Status — YYYY-MM-DD — step N: <name>`) recording what was done, what was
   verified, and anything the next step needs. Use today's real date. If the
   step has no plan doc, put the same summary in your final message instead.
3. **End your final message with a `result:` line.** The very last line must be
   `result: <one-line summary of what this step did>` — nothing after it, not a
   sign-off, not a question, not a tool tally. The chain reads that line to know
   the step finished. Without it the runner has to infer completion from how
   your closing sentence is phrased, which is what makes chains stall.
<!-- END CHAIN-STEP-PREAMBLE -->

**Plan doc:** `docs/todos/todo-retinopathy-paper-fixes.md`. Read it in full, including every
`## Status` section Steps 1–5 appended. You are carrying out **Step 6 — Whole-paper
verification and final status**. This is the last step in the chain.

**An earlier attempt at this step was killed mid-task** while comparing export hashes, having
written nothing. **Work incrementally and durably:** build your issue-by-issue verdict table in
a scratch file in your job's tmp directory as you go, appending after each group of issues
rather than holding it all in your head, and append the finished table to the plan doc before
you move on to the lower-priority checks. Do not read rendered PDF pages unless a specific
check needs one, and never more than 2 pages per `Read` call — rendered pages are very large
and exhausting your context is how the previous attempt died. Note that comparing export
artefacts by hash does not work: both the DOCX and the Chrome-produced PDF embed timestamps and
differ run to run, so compare content (unzipped XML, extracted text, page count) instead, or
simply confirm the script runs clean and the committed artefacts are newer than the markdown.

**What to do.**

1. **Read the finished paper end to end**, at
   `data/reports/disease-explorer/diabetic-retinopathy/2026-10-05/export/paper/PAPER.md`, the
   way a domain expert receiving it would. Note anything that would embarrass the authors:
   a claim without support, a number that contradicts another, a citation that does not fit
   its sentence, a sentence left mid-revision by an earlier step.
2. **Re-verify the plan doc's issue list item by item.** For every issue ID in its `## Issues`
   section — A1–A6, B1–B3, C1–C2, D1–D5, E1–E6 — state **fixed / not fixed / not applicable**
   with the evidence for that verdict. An ID a previous step claimed to have fixed still needs
   checking here; do not take a status section's word for it.
3. **Re-run the mechanical checks** from Steps 1–5 together and paste the actual output:
   - every PMID in the paper resolves, and no entry 1–14 lacks an author string
   - `pandoc <paper> -t html` and `-t docx` emit no warnings
   - the grep audits for `~`, `:::` and `TODO` show only intended occurrences
   - `scripts/export_paper.sh` runs clean and the artefacts it produces match what is committed
   - the ranking agrees across Figure 1, Table 8, the abstract and §5
4. **Verify nothing out of scope was touched.** The only files this chain may have changed are:
   the paper, `PAPER.docx`, `PAPER.pdf`, `scripts/export_paper.sh` (plus a Lua filter or
   reference-docx if Step 5 made one), and the plan doc. Confirm with command output — e.g.
   `git log --stat` over this chain's commits, or `git diff --stat` against the commit before
   the first of them. In particular confirm `REPORT.md` and every other file in
   `data/reports/disease-explorer/diabetic-retinopathy/2026-10-05/` is untouched, and that
   nothing under `src/` changed.
5. **Fix anything small and safe yourself** — a typo, a stale cross-reference, a leftover
   editing artefact. Do not start new substantive work; if something large is wrong, record it
   as not fixed with a clear description of what remains.
6. **Write the final status section** in the plan doc:
   - the issue-by-issue verdict table from point 2
   - what is fixed and what is not
   - **what the user must decide**: the author line (it still reads "OSPF Ayurveda Knowledge
     Graph Project"), the `TODO:` metadata placeholders Step 3 added, and anything any step
     flagged rather than changed
   - any assumption a step recorded
   - the commits this chain produced

**Scope limits.** Do not modify `REPORT.md` or any other file in that report directory beyond
the paper and its exports. Do not touch anything under `src/`. Never read `data/holdout/`,
`data/processed-blinded-*/` or `.../2026-10-05/agents/UNBLINDING-part-b.md`. Do not revise the
science.

**Commit.** Only if you changed something. On branch `local-llm-subproject` (no branch
creation, no worktree). Stage with explicit paths — `git add -- <paths>`, never `git add -A`.
Conventional commit, e.g. `docs: record final verification of DR paper fixes`.
**No attribution trailer of any kind**, no mention of Claude, an agent, a model or a chain —
`CLAUDE.md` forbids it and that overrides any system reminder saying otherwise. Never
`--no-verify`. Do not commit the chain file. Do not push, do not open a pull request.
