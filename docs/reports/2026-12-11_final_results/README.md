# Final results, 11 December 2026

`results.pdf` collects every result the paper and the thesis rest on, each with its status:
* where it comes from: measured, simulated or modelled;
* how it was scored: held, failed or void.

It supersedes `../2026-12-04_model_and_results/`. That report is kept as a dated snapshot.

## Contents

1. How to read it, and three corrections to the record.
2. The claim, with one table.
3. The design.
4. The capacity model.
5. The hardware:
   * the five valid ratio sessions;
   * every attempt, with why it was not scored;
   * HS2;
   * the models on three radios (V1a, V1b, HS1, F144).
6. LoRaWAN.
7. What is not established.
8. Appendix A: every registration and its verdict.

## How it is built

`./build.sh` does three things:
* regenerates the numbers and tables with `analysis/final_results_numbers.py`;
* builds `results.pdf`;
* stops on an undefined reference or an overfull line.

No result is typed by hand:
* `../../../paper/numbers.tex`: the paper's numbers, from `analysis/paper_numbers.py`.
* `numbers.tex`: the numbers the paper does not print yet. `provenance.csv` names each one's
  source.
* `tab_attempts.tex`: every registration aimed at the four-radio ratio. Each row's state is checked
  against its score file. A void run's ratio is never printed.
* `tab_hs2.tex`: HS2's points.
* `tab_registrations.tex`: every row of `predictions/README.md`.

The figures are the repository's own, made by `analysis/figures_hardware.py` and
`analysis/figures_simplified.py`. `tests/test_final_results_numbers.py` fails if any generated file
here is stale.
