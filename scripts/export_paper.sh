#!/usr/bin/env bash
#
# export_paper.sh — regenerate PAPER.docx and PAPER.pdf from a paper's markdown.
#
# Usage:
#   scripts/export_paper.sh [path/to/PAPER.md]
#
# With no argument it exports the diabetic-retinopathy paper. Outputs are written
# next to the markdown, named after it (PAPER.md -> PAPER.docx, PAPER.pdf). Existing
# outputs are overwritten; running it twice is safe.
#
# Pipeline
#   DOCX  pandoc -> .docx, with scripts/export_paper/paper.lua wrapping the
#         .figure-box div in a bordered Word table and sizing table columns.
#   PDF   pandoc -> standalone HTML (print stylesheet embedded) -> headless Chrome
#         --print-to-pdf. No LaTeX/Typst/weasyprint engine is needed or used.
#
# Requirements: pandoc (>= 3.0), Google Chrome (or set CHROME=/path/to/chrome).
# Set KEEP_HTML=1 to also leave the intermediate PAPER.html beside the outputs.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SUPPORT_DIR="$REPO_ROOT/scripts/export_paper"
LUA_FILTER="$SUPPORT_DIR/paper.lua"
PRINT_CSS="$SUPPORT_DIR/paper-print.css"

DEFAULT_PAPER="$REPO_ROOT/data/reports/disease-explorer/diabetic-retinopathy/2026-10-05/export/paper/PAPER.md"
PAPER_MD="${1:-$DEFAULT_PAPER}"

CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"

die() { echo "export_paper: ERROR: $*" >&2; exit 1; }

# ---- preflight: fail loudly and specifically --------------------------------
command -v pandoc >/dev/null 2>&1 \
  || die "pandoc not found on PATH. Install it (macOS: 'brew install pandoc')."
[[ -x "$CHROME" ]] \
  || die "Chrome not found or not executable at: $CHROME
       Install Google Chrome, or point CHROME at a Chrome/Chromium binary."
[[ -f "$PAPER_MD" ]] || die "paper markdown not found: $PAPER_MD"
[[ -f "$LUA_FILTER" ]] || die "missing Lua filter: $LUA_FILTER"
[[ -f "$PRINT_CSS" ]] || die "missing print stylesheet: $PRINT_CSS"

PAPER_MD="$(cd "$(dirname "$PAPER_MD")" && pwd)/$(basename "$PAPER_MD")"
OUT_DIR="$(dirname "$PAPER_MD")"
STEM="$(basename "$PAPER_MD" .md)"
OUT_DOCX="$OUT_DIR/$STEM.docx"
OUT_PDF="$OUT_DIR/$STEM.pdf"

# Scratch space (honours $TMPDIR); removed on exit.
SCRATCH="$(mktemp -d "${TMPDIR:-/tmp}/export_paper.XXXXXX")"
trap 'rm -rf "$SCRATCH"' EXIT

# Build into scratch first and move into place only on success, so a failed run
# never leaves a half-written (or silently stale-but-deleted) artefact behind.
TMP_DOCX="$SCRATCH/$STEM.docx"
TMP_HTML="$SCRATCH/$STEM.html"
TMP_PDF="$SCRATCH/$STEM.pdf"

# Pandoc resolves nothing relative to the paper, but run from its directory anyway
# so any future relative image or bibliography path in the markdown just works.
cd "$OUT_DIR"

# Warnings from pandoc are treated as failures: a dropped table or an unresolved
# div is exactly the sort of silent damage this script exists to prevent.
PANDOC_COMMON=(--from markdown --fail-if-warnings --lua-filter "$LUA_FILTER")

echo "export_paper: $PAPER_MD"

# ---- DOCX -------------------------------------------------------------------
echo "export_paper: building DOCX"
pandoc "${PANDOC_COMMON[@]}" --to docx --standalone -o "$TMP_DOCX" "$PAPER_MD"

# ---- HTML -> PDF ------------------------------------------------------------
echo "export_paper: building print HTML"
pandoc "${PANDOC_COMMON[@]}" --to html5 --standalone --embed-resources \
  --metadata document-css=false --css "$PRINT_CSS" \
  -o "$TMP_HTML" "$PAPER_MD"

echo "export_paper: printing PDF with headless Chrome"
# A throwaway profile stops Chrome attaching to (and being swallowed by) an
# already-running browser instance, which makes --print-to-pdf silently no-op.
"$CHROME" --headless --disable-gpu --no-pdf-header-footer \
  --user-data-dir="$SCRATCH/chrome-profile" \
  --run-all-compositor-stages-before-draw --virtual-time-budget=20000 \
  --print-to-pdf="$TMP_PDF" "file://$TMP_HTML" >"$SCRATCH/chrome.log" 2>&1 \
  || { cat "$SCRATCH/chrome.log" >&2; die "Chrome exited non-zero while printing the PDF"; }

[[ -s "$TMP_PDF" ]] || { cat "$SCRATCH/chrome.log" >&2; die "Chrome produced no PDF"; }
head -c 5 "$TMP_PDF" | grep -q '%PDF-' || die "Chrome output is not a PDF"

# ---- install ----------------------------------------------------------------
mv -f "$TMP_DOCX" "$OUT_DOCX"
mv -f "$TMP_PDF" "$OUT_PDF"
if [[ "${KEEP_HTML:-0}" == "1" ]]; then
  mv -f "$TMP_HTML" "$OUT_DIR/$STEM.html"
  echo "export_paper: wrote $OUT_DIR/$STEM.html"
fi

echo "export_paper: wrote $OUT_DOCX"
echo "export_paper: wrote $OUT_PDF"
