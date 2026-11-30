#!/usr/bin/env python3
"""Work package C: error bars on the predicted capacity from the uncertainty of its inputs
(`docs/prompts/MODEL_IMPROVEMENTS_PROMPT.md` §4). Analysis only: nothing is fitted.

**Elasticities in closed form.** With M = N_max − 1 from (G9),

    M = ρ*/(f·D),   D = κ(T_f − δ) + τ0,   κ = 1 − ε/2,   τ0 = c_eff/g,   g = dp0/dρ (G8),

the elasticity of M with respect to an input x is e_x = x·∂ln M/∂x = x(ρ*_x/ρ* − D_x/D), and −1
more for f. The partial derivatives, written out below (`elasticities`):

* direct: D_T = κ;  D_δ = −κ + 2(1 + ρ*)/g;  D_τ0 = 1;  e_f = −1;
* through τ0 only: D_σ = ρ*²W(W − 1)(1 − ρ*)/(d0²g);  D_DIFS = (ρ*²W(2 − ρ*)/d0² + 2ρ*/W)/g,
  d0 = W − (W − 1)ρ*;
* through ρ* and τ0: ρ*_ε = d0/(2ρ* + ε(W − 1)), ρ*_W = ε(1 − ρ*)/(2ρ* + ε(W − 1)) (implicit
  differentiation of (G6), ρ² + ε(W − 1)ρ − εW = 0); D_ε = −(T_f − δ)/2 + τ0_ρ·ρ*_ε;
  D_W = τ0_W|ρ + τ0_ρ·ρ*_W, with τ0_ρ and τ0_W|ρ from the quotient rule on c_eff/g
  (`_tau0_partials`).

They are checked against sympy (symbolic differentiation of the same G9, a check only) and against
central finite differences of the root of (G5) with (G25) (`fd_root`), the brief's 1 % test.

**Bands** (`bands`), each from a stated source, never fitted:

1. access-rule variants A, B, C, D, S of the model document (unified_closed_form_model.md §6),
   simulated with the existing event simulator (`analysis/closed_form_model.simulate` for A–D) and
   variant S added here (`simulate_s`), as a discrete band of the simulated capacity;
2. δ over the range the standards allow (ns-3's 4 µs; see `DELTA_RANGE`) and, for the hardware-like
   802.11b case, the two timing families (σ 20 µs / DIFS 50 µs, σ 9 µs / DIFS 28 µs; U-H, W1p)
   crossed with the window range W1p left unidentified (W 4–18);
3. the airtime rounding: an OFDM PPDU is rounded up to a whole 4 µs symbol, so the unrounded
   airtime can be up to one symbol shorter; a DSSS 1 Mb/s PPDU is a whole number of µs, no band.

    python analysis/sensitivity_closed_form.py   -> results/raw/sensitivity_{elasticities,bands}.csv
"""
from __future__ import annotations

import csv
import io
import math
import random
import sys
from dataclasses import dataclass, replace
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "analysis"))

import closed_form_model as cfm  # noqa: E402  (Mohamed's simulator, rule set A and B–D flags)

from authbc.models import periodic_capacity as pc  # noqa: E402
from authbc.models import phy  # noqa: E402
from authbc.models import unified_capacity as uc  # noqa: E402

RAW = REPO / "results" / "raw"
ELAST_CSV = RAW / "sensitivity_elasticities.csv"
BANDS_CSV = RAW / "sensitivity_bands.csv"
INPUTS = ("T_f", "f", "delta", "tau0", "eps", "W", "sigma", "DIFS")


@dataclass(frozen=True)
class Point:
    """One operating point: airtime, frame rate, loss target and the access constants."""
    tf: float
    f: float
    eps: float
    w: float
    sigma: float
    difs: float
    delta: float

    def acc(self) -> uc.Access:
        # Access wants an int window only by annotation; the model's arithmetic takes a real W,
        # which the derivative with respect to W needs.
        return uc.Access(self.sigma, self.difs, self.w, self.delta)  # type: ignore[arg-type]


# --- (G6)–(G9) and their partial derivatives ---------------------------------------------------
def _rho(eps: float, w: float) -> float:
    return (-eps * (w - 1) + math.sqrt(eps ** 2 * (w - 1) ** 2 + 4 * eps * w)) / 2


def _c_g(rho: float, w: float, sigma: float, difs: float, delta: float) -> tuple[float, float]:
    """c_eff (G7) and g = dp0/dρ (G8) at a given ρ."""
    d0 = w - (w - 1) * rho
    a = (difs + sigma * (w - 1)) * (1 - rho) + difs
    c = rho ** 2 * w * a / d0 ** 2 + 2 * rho * difs / w + 2 * delta * (1 + rho)
    g = (2 * rho * d0 + (w - 1) * rho ** 2) / d0 ** 2
    return c, g


def m_g9(p: Point) -> float:
    """N_max − 1 by (G9)."""
    rho = _rho(p.eps, p.w)
    c, g = _c_g(rho, p.w, p.sigma, p.difs, p.delta)
    return rho / (p.f * ((1 - p.eps / 2) * (p.tf - p.delta) + c / g))


def _tau0_partials(rho: float, p: Point) -> tuple[float, float]:
    """(∂τ0/∂ρ at fixed W, ∂τ0/∂W at fixed ρ), quotient rule on τ0 = c/g."""
    w, s, df, dl = p.w, p.sigma, p.difs, p.delta
    d0 = w - (w - 1) * rho
    a = (df + s * (w - 1)) * (1 - rho) + df
    h = 2 * rho * d0 + (w - 1) * rho ** 2
    c, g = _c_g(rho, w, s, df, dl)
    # ∂/∂ρ (W fixed): d0_ρ = −(W − 1), A_ρ = −(DIFS + σ(W − 1)), h_ρ = 2·d0
    c_r = (w * (2 * rho * a / d0 ** 2 - rho ** 2 * (df + s * (w - 1)) / d0 ** 2
                + 2 * rho ** 2 * a * (w - 1) / d0 ** 3) + 2 * df / w + 2 * dl)
    g_r = 2 / d0 + 2 * h * (w - 1) / d0 ** 3
    # ∂/∂W (ρ fixed): d0_W = 1 − ρ, A_W = σ(1 − ρ), h_W = 2ρ(1 − ρ) + ρ²
    d0_w, a_w, h_w = 1 - rho, s * (1 - rho), 2 * rho * (1 - rho) + rho ** 2
    c_w = (rho ** 2 * a / d0 ** 2 + rho ** 2 * w * a_w / d0 ** 2
           - 2 * rho ** 2 * w * a * d0_w / d0 ** 3 - 2 * rho * df / w ** 2)
    g_w = h_w / d0 ** 2 - 2 * h * d0_w / d0 ** 3
    return (c_r * g - c * g_r) / g ** 2, (c_w * g - c * g_w) / g ** 2


def elasticities(p: Point) -> dict[str, float]:
    """e_x = x·∂ln(N_max − 1)/∂x for every input of (G9), in closed form."""
    rho = _rho(p.eps, p.w)
    d0 = p.w - (p.w - 1) * rho
    c, g = _c_g(rho, p.w, p.sigma, p.difs, p.delta)
    tau0, kappa = c / g, 1 - p.eps / 2
    big_d = kappa * (p.tf - p.delta) + tau0
    tau0_r, tau0_w = _tau0_partials(rho, p)
    den = 2 * rho + p.eps * (p.w - 1)
    rho_e, rho_w = d0 / den, p.eps * (1 - rho) / den
    d = {
        "T_f": kappa,
        "delta": -kappa + 2 * (1 + rho) / g,
        "tau0": 1.0,
        "sigma": rho ** 2 * p.w * (p.w - 1) * (1 - rho) / d0 ** 2 / g,
        "DIFS": (rho ** 2 * p.w * (2 - rho) / d0 ** 2 + 2 * rho / p.w) / g,
        "eps": -(p.tf - p.delta) / 2 + tau0_r * rho_e,
        "W": tau0_w + tau0_r * rho_w,
    }
    x = {"T_f": p.tf, "delta": p.delta, "tau0": tau0, "sigma": p.sigma, "DIFS": p.difs,
         "eps": p.eps, "W": p.w}
    out = {k: -x[k] * d[k] / big_d for k in d}
    out["eps"] += p.eps * rho_e / rho
    out["W"] += p.w * rho_w / rho
    out["f"] = -1.0
    return {k: out[k] for k in INPUTS}


_FIELD = {"T_f": "tf", "f": "f", "delta": "delta", "eps": "eps", "W": "w", "sigma": "sigma",
          "DIFS": "difs"}


def _fd(fn, p: Point, name: str, h: float = 1e-4) -> float:  # noqa: ANN001 - a model of p
    field = _FIELD[name]
    x = getattr(p, field)
    up, dn = fn(replace(p, **{field: x * (1 + h)})), fn(replace(p, **{field: x * (1 - h)}))
    return (math.log(up) - math.log(dn)) / (2 * h)


def m_root(p: Point) -> float:
    """N_max − 1 from the root of (G5) with (G25) (the scored model of U-CMP)."""
    return pc.n_root_periodic(p.f, p.tf, p.eps, p.acc()) - 1


def fd_g9(p: Point) -> dict[str, float]:
    return {k: _fd(m_g9, p, k) for k in _FIELD}


def fd_root(p: Point, h: float = 2e-3) -> dict[str, float]:
    """Central differences of the root; h large enough that the bisection's 2^-80 is noise-free."""
    return {k: _fd(m_root, p, k, h) for k in _FIELD}


def sympy_check(p: Point) -> dict[str, float]:
    """The same elasticities by sympy's symbolic derivative of (G9): a check, not the derivation."""
    import sympy as sp  # noqa: PLC0415  (dev dependency, used only here)
    tf, f, eps, w, s, df, dl = sp.symbols("tf f eps w s df dl", positive=True)
    rho = (-eps * (w - 1) + sp.sqrt(eps ** 2 * (w - 1) ** 2 + 4 * eps * w)) / 2
    d0 = w - (w - 1) * rho
    c = (rho ** 2 * w * ((df + s * (w - 1)) * (1 - rho) + df) / d0 ** 2 + 2 * rho * df / w
         + 2 * dl * (1 + rho))
    g = (2 * rho * d0 + (w - 1) * rho ** 2) / d0 ** 2
    lnm = sp.log(rho) - sp.log(f) - sp.log((1 - eps / 2) * (tf - dl) + c / g)
    sub = {tf: p.tf, f: p.f, eps: p.eps, w: p.w, s: p.sigma, df: p.difs, dl: p.delta}
    sym = {"T_f": tf, "f": f, "delta": dl, "eps": eps, "W": w, "sigma": s, "DIFS": df}
    return {k: float((v * sp.diff(lnm, v)).subs(sub)) for k, v in sym.items()}


# --- the configurations ------------------------------------------------------------------------
# The thesis configurations of docs/revision/model_derivations_and_validation.md §10.2 (frame bytes,
# frames/s); the 802.11b equivalents carry the same frame at DSSS 1 Mb/s with that PHY's constants.
CONFIGS = {"C": (146, 50.0), "D": (173, 12.5), "H": (218, 12.5), "B": (300, 12.5), "E": (565, 12.5)}
PHYS = {"80211a": (phy.OFDM_20MHZ_6M, uc.A80211A), "80211b": (phy.DSSS_1M, uc.A80211B)}
EPS = 0.05

# δ: ns-3's preamble-detection period is 4 µs at both PHYs (the twin's setting). The standard's
# CCA must signal a busy medium within aCCATime: under 4 µs for the OFDM PHY, at most 15 µs for the
# DSSS PHY (IEEE 802.11-2020, the PHY characteristics tables; quoted from the standard as the
# repository's model documents use it, not re-read here: the standard could not be reached from
# this container). A radio may detect sooner, so the lower end is half of ns-3's value, stated as
# an assumption.
DELTA_RANGE = {"80211a": (2e-6, 4e-6), "80211b": (2e-6, 15e-6)}
# The hardware-like case (802.11b, the Pis): U-H's two timing families and W1p's window range
# (W = 4 under σ 20 µs, 12–13 under σ 9 µs, and 18.4 by the 2/(W + 1) reading it did not adopt).
FAMILIES = {"s20d50": (20e-6, 50e-6), "s9d28": (9e-6, 28e-6)}
W_RANGE_HW = (4, 18)
OFDM_SYMBOL_S = 4e-6


def point(cfg: str, std: str) -> Point:
    size, fps = CONFIGS[cfg]
    ph, acc = PHYS[std]
    return Point(uc.airtime_s(ph, size), fps, EPS, acc.w, acc.slot_s, acc.difs_s, acc.delta_s)


def n_root_of(p: Point) -> float:
    return m_root(p) + 1


# --- variant S, added to Mohamed's loop --------------------------------------------------------
def simulate_s(n: int, f: float, tf: float, w: int, delta: float, slot: float, difs: float,
               dur: float = 20.0, seed: int = 0) -> float:
    """Rule variant S (unified_closed_form_model.md §6): as rule set A, except that a frame that
    reaches an idle medium (or the DIFS gap) is sent DIFS after its OWN arrival, as ns-3.48 does
    (`NeedBackoffUponAccess`). If another start comes first it keeps zero slots and is sent DIFS
    after that busy period. Copied from `closed_form_model.simulate` (same source, same draws for
    the arrivals); returns the lost fraction."""
    rnd, per, arr = random.Random(seed), 1.0 / f, []
    for _ in range(n):
        k = 0
        while k * per < dur:
            arr.append(k * per + rnd.random() * per)
            k += 1
    arr.sort()
    na, ia = len(arr), 0
    t_idle, backlog, pending, sent, lost = -1.0, [], [], 0, 0
    inf = float("inf")
    while ia < na or backlog or pending:
        t0 = t_idle + difs
        tb = t0 + min(backlog) * slot if backlog else inf
        tp = min(pending) if pending else inf
        ta = arr[ia] if ia < na else inf
        ts = min(tb, tp)
        if ta < ts:                       # the medium is idle (busy periods are handled whole)
            pending.append(ta + difs)
            ia += 1
            continue
        n_sl = int(math.floor((ts - t0) / slot + 1e-9)) if ts >= t0 else 0
        lim, tx, rest = ts + delta + 1e-12, 0, []
        for c in backlog:
            if t0 + c * slot <= lim:
                tx += 1
            else:
                rest.append(c - n_sl)
        for tq in pending:
            if tq <= lim:
                tx += 1
            else:
                rest.append(0)            # deferred with zero slots: DIFS after the busy period
        while ia < na and arr[ia] <= ts + delta:
            rest.append(0)                # reaches a medium it has not yet sensed busy: waits
            ia += 1
        sent += tx
        if tx > 1:
            lost += tx
        end = (ts + delta if tx > 1 else ts) + tf
        while ia < na and arr[ia] < end:
            rest.append(rnd.randrange(w))
            ia += 1
        backlog, pending, t_idle = rest, [], end
    return lost / sent


RULES = ("A", "B", "C", "D", "S")


def _sim(rule: str, n: int, p: Point, std: str, seed: int) -> float:
    w = int(round(p.w))
    kw = {"W": w, "delta": p.delta, "slot": p.sigma, "difs": p.difs, "seed": seed}
    if rule == "S":
        return simulate_s(n, p.f, p.tf, w, p.delta, p.sigma, p.difs, seed=seed)
    return cfm.simulate(n, p.f, p.tf, gap_backoff=rule in "BD", join=rule not in "CD", **kw)


def sim_capacity(rule: str, p: Point, std: str, seeds: int = 6) -> float:
    """The crossing of ε by linear interpolation over a grid around the model's root (as
    `closed_form_model.sim_capacity`, with more seeds and a grid that always brackets)."""
    g = n_root_of(p)
    ks = (0.80, 0.88, 0.96, 1.04, 1.12, 1.20, 1.30)
    ns = sorted({max(2, int(round(g * k))) for k in ks})
    ps = [sum(_sim(rule, n, p, std, s) for s in range(seeds)) / seeds for n in ns]
    for i in range(len(ns) - 1):
        if ps[i] <= p.eps <= ps[i + 1]:
            return ns[i] + (p.eps - ps[i]) / (ps[i + 1] - ps[i]) * (ns[i + 1] - ns[i])
    raise RuntimeError(f"rule {rule}: ε not bracketed on {ns}: {ps}")


# --- bands -------------------------------------------------------------------------------------
def param_band(p: Point, std: str) -> dict[str, tuple[float, float]]:
    """(low, high) of the root's N_max over each stated input range, others at nominal."""
    lo_d, hi_d = DELTA_RANGE[std]
    out = {"delta": tuple(sorted(n_root_of(replace(p, delta=d)) for d in (lo_d, hi_d)))}
    if std == "80211a":
        out["airtime rounding"] = tuple(sorted(
            n_root_of(replace(p, tf=t)) for t in (p.tf - OFDM_SYMBOL_S, p.tf)))
    else:
        out["airtime rounding"] = (n_root_of(p), n_root_of(p))
    return out  # type: ignore[return-value]


def hardware_band(p: Point) -> dict[str, tuple[float, float]]:
    """The hardware-like 802.11b case: W over W1p's range within each timing family, and the
    family at the window each family itself gave the Pi 4s (12 under σ 9 µs, 4 under σ 20 µs is
    the range's end; the family comparison is made at W = 12, inside the range)."""
    out = {}
    for name, (s, d) in FAMILIES.items():
        out[f"W 4–18 ({name})"] = tuple(sorted(n_root_of(replace(p, sigma=s, difs=d, w=w))
                                               for w in W_RANGE_HW))
    out["family at W = 12"] = tuple(sorted(n_root_of(replace(p, sigma=s, difs=d, w=12))
                                           for s, d in FAMILIES.values()))
    every = [n_root_of(replace(p, sigma=s, difs=d, w=w))
             for s, d in FAMILIES.values() for w in W_RANGE_HW]
    out["all"] = (min(every), max(every))
    return out  # type: ignore[return-value]


def _span(b: dict[str, tuple[float, float]]) -> tuple[float, float, str]:
    widest = max(b, key=lambda k: b[k][1] - b[k][0])
    return min(x[0] for x in b.values()), max(x[1] for x in b.values()), widest


def table(seeds: int = 20) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    erows, brows = [], []
    for std in PHYS:
        for cfg in CONFIGS:
            p = point(cfg, std)
            e, froot = elasticities(p), fd_root(p)
            for k in INPUTS:
                fr = froot.get(k)
                erows.append({"config": cfg, "standard": std, "input": k,
                              "elasticity_g9": round(e[k], 5),
                              "fd_root_g5_g25": "" if fr is None else round(fr, 5),
                              "rel_diff_pct": "" if fr is None else
                              round(100 * (e[k] - fr) / abs(fr), 2)})
            nom = n_root_of(p)
            rules = {r: sim_capacity(r, p, std, seeds) for r in RULES}
            bands = param_band(p, std)
            # the rule band is the simulated spread over A–D, S, carried onto the root (A = root)
            bands["access rule"] = (nom * min(rules.values()) / rules["A"],
                                    nom * max(rules.values()) / rules["A"])
            no_delta = {k: v for k, v in bands.items() if k != "delta"}
            lo, hi, dom = _span(bands)
            lo2, hi2, dom2 = _span(no_delta)
            row: dict[str, object] = {
                "config": cfg, "standard": std, "tf_us": round(p.tf * 1e6, 1), "fps": p.f,
                "nominal_root_g25": round(nom, 2), "g9": round(m_g9(p) + 1, 2),
                **{f"rule_{r}": round(v, 2) for r, v in rules.items()},
                **{f"band_{k}": f"{b[0]:.1f}–{b[1]:.1f}" for k, b in bands.items()},
                "band_standard": f"{lo:.1f}–{hi:.1f}", "dominant": dom,
                "band_without_assumed_delta": f"{lo2:.1f}–{hi2:.1f}",
                "dominant_without_delta": dom2}
            if std == "80211b":
                hw = hardware_band(p)
                row.update({f"hw_{k}": f"{b[0]:.1f}–{b[1]:.1f}" for k, b in hw.items()})
                parts = {k: v for k, v in hw.items() if k != "all"}
                row["hw_dominant"] = max(parts, key=lambda k: parts[k][1] - parts[k][0])
            brows.append(row)
    return erows, brows


def _write(path: Path, rows: list[dict[str, object]]) -> None:
    from authbc.bench import provenance  # noqa: PLC0415
    buf = io.StringIO()
    for k, v in {**provenance.env_block(), "run": path.stem}.items():
        buf.write(f"# {k}={v}\n")
    fields: list[str] = []
    for r in rows:
        fields += [k for k in r if k not in fields]
    wr = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n", restval="")
    wr.writeheader()
    wr.writerows(rows)
    path.write_text(buf.getvalue(), encoding="utf-8")


def main() -> None:
    erows, brows = table()
    _write(ELAST_CSV, erows)
    _write(BANDS_CSV, brows)
    for r in brows:
        print(r)


if __name__ == "__main__":
    main()
