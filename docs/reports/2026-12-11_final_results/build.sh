#!/usr/bin/env bash
# Builds results.pdf: regenerates the numbers and tables, then pdflatex, bibtex, pdflatex twice
# (latexmk is not installed). Stops on an undefined reference or an overfull line.
set -euo pipefail
cd "$(dirname "$0")"
REPO=../../..
"$REPO/.venv/bin/python" "$REPO/analysis/final_results_numbers.py"
run() { pdflatex -interaction=nonstopmode -halt-on-error results.tex >/dev/null; }
run; bibtex results >/dev/null; run; run
grep -E "undefined|Rerun to get|multiply defined|Overfull" results.log && exit 1 || true
grep -o "Output written on .* pages" results.log
