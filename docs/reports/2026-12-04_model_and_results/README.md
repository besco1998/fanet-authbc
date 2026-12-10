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

## Update 2026-12-10 (the four-radio hardware only)

Copied unchanged into branch `claude/project-thread-a2hb0x` from `claude/project-thread-voac32`
(`449891ff9`), then updated after W1ad and HS2 (`predictions/W1ad.md`, `predictions/HS2.md`):
* **Fig. 5:**
  * the diamonds are the five valid four-radio sessions (W1j, W1k, W1n-s2, W1ac, W1ad);
  * HS2's two runs add the four-radio curve below the crossing, as squares (HS2-L) and triangles
    (HS2-M) with the range of their four windows;
  * a thin line joins the hardware points only, never the curves of N real stations (HS2's
    figure rule);
  * open circles mark the registered four-board prediction at HS2's points;
  * the 802.11b panels start at HS2's lowest points.

  `make_fig5.py` also reads `hs2_predictions.csv`, the two HS2 run files and their windows CSVs,
  and the W1ac and W1ad run files. Its background matches each HS2 run's scored one.
* **`make_fig5.py` restyled:** as written on `voac32` it fails this repository's pre-commit
  lint (style only), so it was restyled. Same printed numbers; the PNG is byte-identical to
  that of the unrestyled update.
* **`results.tex`:** the headline table, the ratio paragraph, the contention list, Fig. 5's
  bullet and caption, and the summary table now cover five sessions and HS2.
* **Two corrections to the 2026-12-04 text:**
  * the board mapping was written as N/4. The sessions ran (N − 1)/3 per board
    (`analysis/dsss_w1f.py`, `board_rate`): each board contends with the load of the other N − 1
    nodes;
  * "one further session failed its balance condition" was two in November: W1h and W1n's first.
* Everything else is as of 2026-12-04. C2 and V1b have since run; see `predictions/C2.md` and
  `predictions/V1b.md`. `model.tex`/`model.pdf` are unchanged.
* Build without latexmk: `pdflatex`, `bibtex`, `pdflatex` ×2 (14 pages, no overfull box).
