#!/usr/bin/env python3
"""Independent recompute of every number U-MIX scores (brief §0, fixed rules): written from the
derivation in docs/revision/2026-11-30_model_improvements.md §B and the registration
predictions/UMIX.md, importing none of the project's code (`authbc`, `analysis/*`).

From the raw ns-3 runs (`results/raw/umix_<cell>_runs.csv`) it recomputes each cell's crossing
(mean delivery per N over the 30 seeds; the straight line from the last N whose mean is ≥ 1 − ε,
all smaller N passing too, to the next N), and from scratch the mixed root of (G5)+(G25), the
generalised (G9) and the Poisson root. It fails if any differs from `results/raw/umix_scored.csv`
by more than the CSV's rounding (1e-3 nodes, 1e-2 percentage points), or if a verdict differs.

    python3 -I analysis/independent/umix_recompute.py
"""
from __future__ import annotations

import csv
import math
import sys
from pathlib import Path

RAW = Path(__file__).resolve().parents[2] / "results" / "raw"

# standard -> (slot, DIFS, detection δ, W)
PHY = {"80211a": (9e-6, 34e-6, 4e-6, 16), "80211b": (20e-6, 50e-6, 4e-6, 32)}


def airtime(standard: str, payload: int) -> float:
    bits = 8 * (payload + 36)                     # LLC/SNAP 8 + MAC header 24 + FCS 4
    if standard == "80211b":                      # DSSS 1 Mb/s, long PLCP preamble + header
        return 192e-6 + bits / 1e6
    return 20e-6 + 4e-6 * math.ceil((16 + 6 + bits) / 24)   # OFDM 6 Mb/s


def r_periodic(n: float, rho: float) -> float:
    if rho >= 1:
        return 1.0
    c = (1 - rho) * math.sqrt(n / 2)
    ex = ((1 - 1 / (2 * c * c) + 3 / (4 * c**4)) / (c * math.sqrt(math.pi)) if c > 25
          else math.exp(c * c) * math.erfc(c))
    return 2 * (1 - rho) * math.sqrt(math.pi * n / 8) * ex


def frame_loss(others: list[tuple[float, float, float]], eps: float, std: str,
               periodic: bool) -> float:
    """Loss of one frame against `others` = [(count, f, T)], (G5) with the mixed (G25)."""
    slot, difs, d, w = PHY[std]
    nu = sum(n * f for n, f, _ in others)
    a = sum(n * f * (t - d) for n, f, t in others) * (1 - eps / 2)
    g, eta = nu * difs, nu * slot * (w - 1) / 2
    if 1 - g - a <= 0:
        return 1.0
    k = a * (1 + g + 2 * eta) / (1 - g - a)
    if periodic:
        u = [(n, f * t) for n, f, t in others]
        k *= r_periodic(sum(n * x for n, x in u) ** 2 / sum(n * x * x for n, x in u), a + g)
    return min(1.0, a * k / (w + k) + g * (2 * a / w + g) + 2 * d * nu * (1 + a))


def total_loss(n: float, cls: list[tuple[float, float, float]], eps: float, std: str,
               periodic: bool) -> float:
    counts = [h * n for h, _, _ in cls]
    num = den = 0.0
    for i, (_, f, _) in enumerate(cls):
        others = [(c - (1 if k == i else 0), ff, tt) for k, (c, (_, ff, tt))
                  in enumerate(zip(counts, cls, strict=True))]
        num += counts[i] * f * frame_loss(others, eps, std, periodic)
        den += counts[i] * f
    return num / den


def root(cls: list[tuple[float, float, float]], eps: float, std: str, periodic: bool) -> float:
    lo, hi = 2.0, 1 / sum(h * f * t for h, f, t in cls) + 2
    for _ in range(200):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if total_loss(m, cls, eps, std, periodic) < eps else (lo, m)
    return lo


def law(cls: list[tuple[float, float, float]], eps: float, std: str) -> float:
    slot, difs, d, w = PHY[std]
    rho = (-eps * (w - 1) + math.sqrt(eps**2 * (w - 1) ** 2 + 4 * eps * w)) / 2
    big = w - (w - 1) * rho
    c_eff = (rho**2 * w * ((difs + slot * (w - 1)) * (1 - rho) + difs) / big**2
             + 2 * rho * difs / w + 2 * d * (1 + rho))
    tau0 = c_eff / ((2 * rho * big + (w - 1) * rho**2) / big**2)
    c = [(h, f * ((1 - eps / 2) * (t - d) + tau0)) for h, f, t in cls]
    c_bind = min(x for _, x in c)                 # the station with the smallest cost binds
    return (rho + c_bind) / sum(h * x for h, x in c)


def crossing(path: Path, level: float) -> float:
    by: dict[int, list[float]] = {}
    with path.open(encoding="utf-8") as fh:
        for r in csv.DictReader(ln for ln in fh if not ln.startswith("#")):
            by.setdefault(int(r["n_nodes"]), []).append(float(r["delivered_frac"]))
    ns = sorted(by)
    if any(len(by[n]) != 30 for n in ns):
        raise SystemExit(f"{path.name}: not 30 seeds at every N")
    mean = {n: sum(by[n]) / 30 for n in ns}
    last = None
    for n in ns:
        if mean[n] >= level:
            last = n
        else:
            break
    if last is None or last == ns[-1]:
        raise SystemExit(f"{path.name}: crossing not bracketed")
    nxt = ns[ns.index(last) + 1]
    return last + (nxt - last) * (mean[last] - level) / (mean[last] - mean[nxt])


def main() -> int:
    with (RAW / "umix_scored.csv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(ln for ln in fh if not ln.startswith("#")))
    if len(rows) != 8:
        raise SystemExit("expected 8 cells")
    bad = 0
    for r in rows:
        std, h, eps = r["standard"], float(r["share_heavy"]), float(r["eps"])
        cls = [(h, 50.0, airtime(std, 146)), (1 - h, 12.5, airtime(std, 173))]
        x = crossing(RAW / f"umix_{r['cell'].lower()}_runs.csv", round(1 - eps, 6))
        rt, lw, po = root(cls, eps, std, True), law(cls, eps, std), root(cls, eps, std, False)
        err = 100 * (rt / x - 1)
        mine = {"root_mixed_g25": (rt, 1e-3), "law_mixed_g9": (lw, 1e-3),
                "root_mixed_poisson": (po, 1e-3), "ns3_crossing": (x, 1e-3),
                "root_err_pct": (err, 1e-2), "law_err_pct": (100 * (lw / x - 1), 1e-2),
                "poisson_err_pct": (100 * (po / x - 1), 1e-2), "held": (int(abs(err) <= 5), 0)}
        for k, (v, tol) in mine.items():
            ok = abs(v - float(r[k])) <= tol
            bad += not ok
            print(f"{r['cell']:10s} {k:20s} stored {float(r[k]):10.4f} recomputed {v:10.4f}"
                  f" {'ok' if ok else 'DIFFERS'}")
    print(f"{8 * len(mine) - bad} of {8 * len(mine)} agree")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
