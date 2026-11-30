#!/usr/bin/env python3
"""Independent recompute of every number U-CMP scores (brief §0, fixed rules): written from the
model documents and the papers, importing none of the project's code (`authbc`, `analysis/*`).

It reads only the raw CSVs (cells, ns-3 crossings) and `results/raw/ucmp_scored.csv`, recomputes
each model capacity (and, once scored, each error) from scratch, and fails if any differs from
the stored value by more than the CSV's rounding (1e-3 nodes, 1e-2 percentage points).

Sources: docs/revision/unified_closed_form_model.md (rev 21) §3–4 and
docs/revision/model_derivations_and_validation.md §§3, 5, 8 for (G5), (G6)–(G9), (G25);
Hassan, Vu & Sakurai 2011, eqs. (3)–(6), (12)–(30) for HVS.

    python analysis/independent/ucmp_recompute.py
"""
from __future__ import annotations

import csv
import math
import sys
from pathlib import Path

RAW = Path(__file__).resolve().parents[2] / "results" / "raw"

# PHY: (slot, DIFS, detection δ) per standard; airtime with 36 B of LLC + MAC header + FCS.
PHY = {"80211a": (9e-6, 34e-6, 4e-6), "80211b": (20e-6, 50e-6, 4e-6)}


def airtime(standard: str, payload: int) -> float:
    mpdu_bits = 8 * (payload + 36)
    if standard == "80211b":                      # DSSS 1 Mb/s, long preamble + PLCP 192 µs
        return 192e-6 + mpdu_bits / 1e6
    symbols = math.ceil((16 + 6 + mpdu_bits) / 24)  # OFDM 6 Mb/s: 24 data bits per 4 µs symbol
    return 20e-6 + 4e-6 * symbols


def r_periodic(n: float, rho: float) -> float:
    """(G25): R(n, ρ) = 2(1−ρ)·sqrt(πn/8)·e^(c²)·erfc(c), c = (1−ρ)sqrt(n/2)."""
    if rho >= 1:
        return 1.0
    c = (1 - rho) * math.sqrt(n / 2)
    if c > 25:      # e^(c²)erfc(c) ~ (1 − 1/(2c²) + 3/(4c⁴))/(c√π)
        ex = (1 - 1 / (2 * c * c) + 3 / (4 * c**4)) / (c * math.sqrt(math.pi))
    else:
        ex = math.exp(c * c) * math.erfc(c)
    return 2 * (1 - rho) * math.sqrt(math.pi * n / 8) * ex


def g5(n: float, f: float, tf: float, eps: float, w: int, slot: float, difs: float, d: float,
       periodic: bool) -> float:
    """(G5) with p = ε held inside a; (G25) multiplies K̄ by R(N − 1, a + γ)."""
    nu = (n - 1) * f
    a = nu * (tf - d) * (1 - eps / 2)
    g = nu * difs
    eta = nu * slot * (w - 1) / 2
    if 1 - g - a <= 0:
        return 1.0
    k = a * (1 + g + 2 * eta) / (1 - g - a)
    if periodic:
        k *= r_periodic(n - 1, a + g)
    return min(1.0, a * k / (w + k) + g * (2 * a / w + g) + 2 * d * nu * (1 + a))


def root(loss_of_n, lo: float, hi: float, eps: float) -> float:
    for _ in range(100):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if loss_of_n(m) < eps else (lo, m)
    return lo


def g9(f: float, tf: float, eps: float, w: int, slot: float, difs: float, d: float) -> float:
    rho = (-eps * (w - 1) + math.sqrt(eps**2 * (w - 1) ** 2 + 4 * eps * w)) / 2   # (G6)
    big_d = w - (w - 1) * rho
    c_eff = (rho**2 * w * ((difs + slot * (w - 1)) * (1 - rho) + difs) / big_d**2
             + 2 * rho * difs / w + 2 * d * (1 + rho))                           # (G7)
    dp0 = (2 * rho * big_d + (w - 1) * rho**2) / big_d**2                        # (G8)
    tau0 = c_eff / dp0
    return 1 + rho / (f * ((1 - eps / 2) * (tf - d) + tau0))                     # (G9)


def hvs_loss(n: float, lam: float, t: float, slot: float, w: int) -> float:
    """HVS direct collisions: fixed point of eqs. (3), (4), (6), (15)–(30)."""
    wb = (w - 1) / 2
    tau = 1 / (wb + 1)
    tres = t / (1 - math.exp(-lam * t)) - 1 / lam
    rho = pdc = 0.0
    for _ in range(4000):
        pb = (n - 1) * lam * t * (1 - pdc / 2)
        if pb >= 1:
            return 1.0
        eb = (slot + (1 - (1 - rho * tau) ** (n - 1)) * t) * wb
        es = (1 - rho) * pb * (eb + tres) + rho * eb + t
        r2 = lam * es
        if r2 >= 1:
            return 1.0
        p2 = (1 - (1 - r2) * (1 - pb)) * (1 - (1 - r2 * tau) ** (n - 1))
        rho, pdc = (rho + r2) / 2, (pdc + p2) / 2
    return pdc


def main() -> int:
    scored = RAW / "ucmp_scored.csv"
    src = scored if scored.exists() else RAW / "ucmp_predictions.csv"
    with src.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(ln for ln in fh if not ln.startswith("#")))
    bad = 0
    for r in rows:
        std, w, eps = r["standard"], int(r["w"]), float(r["eps"])
        f, size = float(r["fps"]), int(r["frame_bytes"])
        slot, difs, d = PHY[std]
        tf = airtime(std, size)
        ours = {
            "ours_root_g25": root(lambda n, a=(f, tf, eps, w, slot, difs, d): g5(n, *a, True),
                                  2.0, 1 / (f * tf) + 2, eps),
            "ours_g9": g9(f, tf, eps, w, slot, difs, d),
            "hvs": root(lambda n, a=(f, tf + difs, slot, w): hvs_loss(n, *a), 2.0, 4000.0, eps),
        }
        for m, v in ours.items():
            checks = [(m, v)]
            if "ns3" in r:
                checks.append((f"{m}_err_pct", 100 * (v / float(r["ns3"]) - 1)))
            for col, x in checks:
                stored = float(r[col])
                tol = 1e-3 if col == m else 1e-2   # the CSV rounds to 4 and 3 decimals
                if abs(stored - x) > tol:
                    print(f"MISMATCH {r['cell']} {col}: stored {stored} recomputed {x:.6f}")
                    bad += 1
    print(f"{src.name}: {len(rows)} cells, 3 models: {bad} mismatches")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
