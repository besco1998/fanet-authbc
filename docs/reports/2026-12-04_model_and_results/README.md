# Model and results documents (2026-12-04)

Two stand-alone LaTeX documents written at Mohamed's request (2026-12-04):

* `model.tex` / `model.pdf` — the problem and method in brief, then the capacity model in full:
  inputs and why, prior work used or compared, every derivation, worked example, notation.
* `results.tex` / `results.pdf` — the model against ns-3, the hardware and published models.

Build: `latexmk -pdf model.tex results.tex` (bibliography style `unsrtnat`).

* `refs.bib` is copied verbatim from `paper/refs.bib` and
  `docs/reports/2026-11-27_model_report/refs.bib`; no new entry.
* `figs/` are the IEEE-style figures of the model-improvements work (project files,
  `model_improvements/ieee/`, made by `make_ieee_figures.py` there), except
  `fig5_operating_point`, made here by `make_fig5.py` (run from the repository root; needs
  matplotlib) from `ns3_nmax_direct_runs.csv`, `ns3_links_w1b_runs.csv` and the three valid
  hardware session files. The HVS 802.11b crossings (8.09, 27.20) were computed for it, not registered.
* Every number comes from a scored artifact or a registration outcome named in the table
  captions. The 802.11b model capacities of the two designs (9.89, 30.84) were computed for this
  document with `authbc.models.periodic_capacity.n_root_periodic`; they were not registered.
* C2 and V1b are marked pending. Neither `paper/` nor `thesis/` was edited.
