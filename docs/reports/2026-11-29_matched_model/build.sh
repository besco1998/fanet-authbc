#!/usr/bin/env bash
# Builds the matched-model document: matched_model.pdf. pdflatex, bibtex, pdflatex twice
# (latexmk is not installed). The generated inputs come first: run
#   python analysis/matched_check.py && python analysis/matched_numbers.py &&
#   python analysis/matched_figures.py
# from the repository root when the results change.
set -euo pipefail
cd "$(dirname "$0")"
job=matched_model
pdflatex -interaction=nonstopmode -halt-on-error "$job" >/dev/null
bibtex "$job" >/dev/null
pdflatex -interaction=nonstopmode -halt-on-error "$job" >/dev/null
pdflatex -interaction=nonstopmode -halt-on-error "$job" >/dev/null
grep -E "undefined|Rerun to get|multiply defined" "$job.log" && exit 1 || true
grep -o "Output written on .* pages" "$job.log"   # pdfinfo is not installed
