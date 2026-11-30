#!/usr/bin/env python3
"""U-CMP: the unified model against published broadcast-DCF models on the same stored ns-3
capacities (work package A, `docs/prompts/MODEL_IMPROVEMENTS_PROMPT.md` §2; registration
`predictions/UCMP.md`, tag `prereg-UCMP`).

No new ns-3 run. The cells are the 40 stored crossings named in the brief:

* the 18 configurations of the direct capacity search (802.11a 6 Mb/s, ε = 5 %, designated
  source), `results/raw/unified_model_vs_ns3.csv`, source `ns3_nmax_direct`;
* the window and loss-target set, 6 cells, sources `ns3_rule_cw31` and `ns3_rule_levels`;
* U-G25's 16 cells at 802.11b and 802.11a, `results/raw/ug25_scored.csv`.

    python analysis/ucmp.py --predict     -> results/raw/ucmp_predictions.csv (no ns-3 column)
    python analysis/ucmp.py --reproduce   -> results/raw/ucmp_reproduction.csv
    python analysis/ucmp.py --score       -> results/raw/ucmp_scored.csv + the table (after the tag)
"""
from __future__ import annotations

import csv
import io
import statistics as st
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "analysis"))

from comparators import common, hvs, ma_chen_2008, mcr, sep  # noqa: E402

from authbc.models import periodic_capacity as pc  # noqa: E402
from authbc.models import phy  # noqa: E402
from authbc.models import unified_capacity as uc  # noqa: E402

RAW = REPO / "results" / "raw"
PRED = RAW / "ucmp_predictions.csv"
REPRO = RAW / "ucmp_reproduction.csv"
SCORED = RAW / "ucmp_scored.csv"
TOL_PCT = 5.0

STORED_SOURCES = {"ns3_nmax_direct", "ns3_rule_cw31", "ns3_rule_levels"}


@dataclass(frozen=True)
class Cell:
    name: str
    group: str            # stored18 | window_eps | ug25
    standard: str
    w: int
    eps: float
    frame_bytes: int
    fps: float

    @property
    def acc(self) -> uc.Access:
        base = uc.A80211B if self.standard == "80211b" else uc.A80211A
        return uc.Access(base.slot_s, base.difs_s, self.w, base.delta_s)

    @property
    def tf_s(self) -> float:
        ph = phy.DSSS_1M if self.standard == "80211b" else phy.OFDM_20MHZ_6M
        return uc.airtime_s(ph, self.frame_bytes)


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as fh:
        return list(csv.DictReader(ln for ln in fh if not ln.startswith("#")))


def cells() -> list[Cell]:
    """The 40 cells, in a fixed order, without their ns-3 crossings."""
    out = []
    for r in _rows(RAW / "unified_model_vs_ns3.csv"):
        src = r["source_file"]
        if src == "ns3_nmax_direct" and r["note"] != "designated source":
            continue
        if src not in STORED_SOURCES:
            continue
        group = "stored18" if src == "ns3_nmax_direct" else "window_eps"
        name = r["cell"] if group == "stored18" else f"{r['cell']}-W{r['window']}-e{r['eps']}"
        out.append(Cell(name, group, r["standard"], int(r["window"]), float(r["eps"]),
                        int(r["frame_bytes"]), float(r["frames_per_s"])))
    import ug25  # noqa: PLC0415  (analysis module; imported late to keep the order above)
    for r in _rows(RAW / "ug25_scored.csv"):
        c = ug25.CELLS[r["cell"]]
        acc_w = 32 if c.standard == "80211b" else 16
        out.append(Cell(f"{r['cell']}-e{r['eps']}", "ug25", c.standard, acc_w, float(r["eps"]),
                        c.frame_bytes, c.fps))
    return out


def ns3_crossings() -> dict[str, float]:
    """Stored ns-3 crossing per cell name (read only by --score)."""
    out = {}
    for r in _rows(RAW / "unified_model_vs_ns3.csv"):
        src = r["source_file"]
        if src not in STORED_SOURCES or (src == "ns3_nmax_direct"
                                         and r["note"] != "designated source"):
            continue
        name = r["cell"] if src == "ns3_nmax_direct" else f"{r['cell']}-W{r['window']}-e{r['eps']}"
        out[name] = float(r["ns3"])
    for r in _rows(RAW / "ug25_scored.csv"):
        out[f"{r['cell']}-e{r['eps']}"] = float(r["ns3_crossing"])
    return out


def _comparator(mod: object) -> Callable[[Cell], float]:
    def cap(c: Cell) -> float:
        a = c.acc
        return common.capacity(lambda n: mod.loss(n, c.fps, c.tf_s, a.slot_s, a.difs_s, a.w),
                               c.eps)
    return cap


MODELS: dict[str, Callable[[Cell], float]] = {
    "ours_root_g25": lambda c: pc.n_root_periodic(c.fps, c.tf_s, c.eps, c.acc),
    "ours_g9": lambda c: uc.n_law(c.fps, c.tf_s, c.eps, c.acc),
    "ours_root_poisson": lambda c: uc.n_root(c.fps, c.tf_s, c.eps, c.acc),
    "hvs": _comparator(hvs),
    "mcr": _comparator(mcr),
    "sep": _comparator(sep),
}
SCORED_MODELS = ("ours_root_g25", "ours_g9", "hvs")   # registered; MCR, SEP not reproduced

# What each model needs (the brief's second table). Inputs counted as the model asks for them.
NEEDS = {
    "ours_root_g25": ("root of (G5) with (G25); a fixed point in p, bisection in N",
                      "N, f, T_f, ε, W, σ, DIFS, δ (8)", "yes, (G25)"),
    "ours_g9": ("explicit closed form, (G9)", "N_max from f, T_f, ε, W, σ, DIFS, δ (7)",
                "no (Poisson); the periodic gain enters only through the root"),
    "ours_root_poisson": ("root of (G5); a fixed point in p, bisection in N",
                          "N, f, T_f, ε, W, σ, DIFS, δ (8)", "no"),
    "hvs": ("fixed point in ρ, p_b, p_dc (eqs. 3, 4, 6, 15); bisection in N",
            "N, λ, T = T_f + DIFS, σ, W (5)", "no (Poisson, assumption A.3)"),
    "mcr": ("fixed point in p0 (Steps 1–6); bisection in N",
            "N, λ, T_f, DIFS, σ, W (6)", "no (Poisson)"),
    "sep": ("closed form in N given the CBR regression; bisection in N",
            "N, λ, T_f, σ + three fitted regression constants (4 + 3)", "no"),
}


def predict() -> list[dict[str, object]]:
    rows = []
    for c in cells():
        row: dict[str, object] = {"cell": c.name, "group": c.group, "standard": c.standard,
                                  "w": c.w, "eps": c.eps, "frame_bytes": c.frame_bytes,
                                  "fps": c.fps, "tf_us": round(c.tf_s * 1e6, 3)}
        for m, fn in MODELS.items():
            row[m] = round(fn(c), 4)
        rows.append(row)
    return rows


def reproduction() -> list[dict[str, object]]:
    out: list[dict[str, object]] = []
    for r in ma_chen_2008.reproduce():
        out.append({"model": "ma_chen_2008", "point": f"W0={r['w0']} n={r['n']}",
                    "printed": r["printed"], "ours": r["ours"],
                    "error": f"{r['rel_err_pct']:+.3f} %", "criterion": "≤ 2 % rel.",
                    "held": abs(r["rel_err_pct"]) <= 2})
    for r in hvs.reproduce():
        out.append({"model": "hvs", "point": f"({r['rate_mbps']},{r['lam']},{r['bytes']}) "
                    f"β={r['beta']}", "printed": r["printed"], "ours": r["ours"],
                    "error": f"{r['abs_err']:+.4f}", "criterion": f"|ΔPDR| ≤ {hvs.READOFF_ABS}",
                    "held": abs(r["abs_err"]) <= hvs.READOFF_ABS})
    for step5 in ("printed", "per_class"):
        for r in mcr.reproduce(step5):
            out.append({"model": f"mcr ({step5})", "point": f"{r['class']} {r['rate_mbps']} "
                        f"β={r['beta']}", "printed": r["printed_ms"], "ours": r["ours_ms"],
                        "error": f"{r['rel_err_pct']:+.2f} %", "criterion": "≤ 2 % rel.",
                        "held": abs(r["rel_err_pct"]) <= 100 * mcr.TOL_REL})
    for r in sep.reproduce():
        out.append({"model": "sep", "point": f"β={r['beta']} λ={r['lam']} DR={r['dr']} "
                    f"Pt={r['pt']}", "printed": r["printed"], "ours": r["ours"],
                    "error": f"{r['abs_err']:+.4f}", "criterion": f"|ΔCBR| ≤ {sep.TOL_ABS}",
                    "held": abs(r["abs_err"]) <= sep.TOL_ABS})
    for r in sep.reproduce_authors_code():
        out.append({"model": "sep (authors' code)", "point": f"β={r['beta']} λ={r['lam']} "
                    f"DR={r['dr']} Pt={r['pt']}", "printed": r["printed"], "ours": r["ours"],
                    "error": f"{r['rel_err_pct']:+.2f} %", "criterion": "≤ 2 % rel.",
                    "held": abs(r["rel_err_pct"]) <= 100 * sep.TOL_REL_AUTHORS})
    return out


def score() -> list[dict[str, object]]:
    truth = ns3_crossings()
    out = []
    for p in _rows(PRED):
        ns3 = truth[p["cell"]]
        row: dict[str, object] = {**p, "ns3": ns3}
        for m in MODELS:
            err = 100 * (float(p[m]) / ns3 - 1)
            row[f"{m}_err_pct"] = round(err, 3)
        out.append(row)
    return out


def summary(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    out = []
    for m in MODELS:
        e = [float(r[f"{m}_err_pct"]) for r in rows]
        out.append({"model": m, "scored": m in SCORED_MODELS, "cells": len(e),
                    "median_abs": round(st.median(abs(x) for x in e), 2),
                    "worst_abs": round(max(abs(x) for x in e), 2),
                    "worst": round(max(e, key=abs), 2),
                    "held_5pct": sum(abs(x) <= TOL_PCT for x in e),
                    "conservative": sum(x < 0 for x in e), "optimistic": sum(x > 0 for x in e)})
    return out


def _write(path: Path, rows: list[dict[str, object]]) -> None:
    from authbc.bench import provenance  # noqa: PLC0415  (reads the environment at write time)
    buf = io.StringIO()
    for k, v in {**provenance.env_block(), "run": path.stem}.items():
        buf.write(f"# {k}={v}\n")
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    path.write_text(buf.getvalue(), encoding="utf-8")


def main() -> None:
    arg = sys.argv[1] if len(sys.argv) > 1 else "--predict"
    if arg == "--predict":
        _write(PRED, predict())
    elif arg == "--reproduce":
        _write(REPRO, reproduction())
    elif arg == "--score":
        rows = score()
        _write(SCORED, rows)
        for s in summary(rows):
            print(s)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
