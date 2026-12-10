#!/usr/bin/env python3
"""HS2: the four-radio delivery curve below the crossing, at W1ad's setup and session powers.

predictions/HS2.md; the plan is docs/revision/2026-12-09_W1ad_HS2_plan.md §5. The four-radio
hardware had been measured only near the crossings (A29-A32, P9-P9.75). HS2 measures the curve
from low N up to the crossing under **W1f's mapping** (`dsss_w1f.board_rate`: each board contends
with the load of N - 1 nodes), so that it passes through the four-radio diamonds. Past the
crossing the four boards are in overload (their queues grow and the senders fall short of their
rate, HS1's P12/P13), so the curve is not measurable there.

* **The points:** HS2-L = P3, P4, P5, A10, A13, A16; HS2-M = P6, P7, P8, A19, A22, A25, A28. W1ad's
  A29, A30, P9 and P9.25 complete the scored set.
* **The model** is W1f's (`oq.run(4, ...)`, 30 seeds): four identical standard-DCF stations.
* **Each run** (a fresh join at W1ad's session powers, no tuning): R1-R4, the gate's four G31
  windows, the points (W1f's order: the designs alternate, each ascending) with four windows each
  and a control after each, R1-R4. Node 4 at T70 in every window, watched (the live stop).
* **Read as W1ac:** the gate (W1t's, 1.5x), a departure is STOPPED, K = 2 per run; the validity is
  W1ac's without V5 (there is no A31).
* **HS2-1** at each scored point (model loss >= 0.5 % and u < 0.95): W1f-3's estimator unchanged,
  the mean loss of the usable windows minus the background, within 0.3-1.4x the model's loss.
  **HS2-2:** HS2-1 holds at >= 11 of 13; a point with fewer than three usable windows is a miss.
* **Another evening** (Mohamed, 2026-12-10): first one W1ac-style step at W1ad's session powers, GO
  on the preflight's checks at 1.5x, with no power change.

    python analysis/dsss_hs2.py --predict [--workers W]    -> results/raw/hs2_predictions.csv
    python analysis/dsss_hs2.py --power                    -> results/raw/hs2_power.csv
    python analysis/dsss_hs2.py --plan L|M|preflight [--powers P] [--out FILE]
    python analysis/dsss_hs2.py --preflight DIR --powers P  -> exit 0 GO, 4 RETRY, 3 NO-GO
    python analysis/dsss_hs2.py --score DIR --part L|M --powers P
        -> exit 0 gate GO, 6 gate ABORT, 7 STOPPED (node 4 left the cell)
    python analysis/dsss_hs2.py --summary --w1ad DIR --w1ad-powers P --l DIR --m DIR --powers P
        -> results/raw/hs2_summary_<W1ad session>.csv (HS2-1 at 13 points, HS2-2)
"""
from __future__ import annotations

import argparse
import csv
import io
import statistics as st
import sys
from collections.abc import Callable
from multiprocessing import Pool
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "analysis"))

import dsss_w1aa as w1aa  # noqa: E402
import dsss_w1ab as ab  # noqa: E402
import dsss_w1ac as ac  # noqa: E402
import dsss_w1ad as ad  # noqa: E402
import dsss_w1m as w1m  # noqa: E402

from authbc.bench import provenance  # noqa: E402
from authbc.bench.stats import t_interval  # noqa: E402

w1t, w1g, w1f, w1d = w1aa.w1t, w1aa.w1g, w1aa.w1f, w1aa.w1d
Powers = w1aa.Powers
GRID: dict[str, dict[str, tuple[int, ...]]] = {
    "L": {"AUTHBC": (10, 13, 16), "per-record": (3, 4, 5)},
    "M": {"AUTHBC": (19, 22, 25, 28), "per-record": (6, 7, 8)}}
W1AD_POINTS = (("AUTHBC", 29), ("AUTHBC", 30), ("per-record", 9), ("per-record", 9.25))
SCORE_MIN_LOSS = 0.005                    # below it the background is a fifth of the signal
SCORE_MAX_U = 0.95                        # above it the boards' queues grow (HS1's P12/P13)
BAND = (0.3, 1.4)                         # W1f-3's band for N = 4 contention, not new
COUNT_MIN = 11                            # HS2-2: of 13 scored points
N_SCORED = 13
POINT_WINDOWS = w1f.WINDOWS_PER_POINT     # 4
ATTEMPTS = 2                              # K per run, departures and gate ABORTs together
EXIT_SCORE = ac.EXIT_SCORE
EXIT_PREFLIGHT = {"GO": 0, "RETRY": 4, "NO-GO": 3}
START_POWERS: Powers = ad.START_POWERS    # the tracked plans; each run's plan is generated at P
PREDICTIONS = w1d.RAW / "hs2_predictions.csv"
POWER = w1d.RAW / "hs2_power.csv"
PLAN_FILE = {"L": w1d.PLANS / "plan_hs2_l.txt", "M": w1d.PLANS / "plan_hs2_m.txt",
             "preflight": w1d.PLANS / "plan_hs2_preflight.txt"}
POINT_LABEL = w1f.LABEL                   # {"AUTHBC": "A", "per-record": "P"}


# ------------------------------------------------------------------------------------ grid
def order(part: str) -> list[tuple[str, float]]:
    """W1f's order: the designs alternate (AUTHBC first), each in ascending load."""
    a = [("AUTHBC", float(n)) for n in GRID[part]["AUTHBC"]]
    p = [("per-record", float(n)) for n in GRID[part]["per-record"]]
    out: list[tuple[str, float]] = []
    while a or p:
        if a:
            out.append(a.pop(0))
        if p:
            out.append(p.pop(0))
    return out


def all_points() -> list[tuple[str, str, float]]:
    """(part, design, N) for every point with a prediction: HS2-L, HS2-M, then W1ad's four."""
    return ([("L", d, n) for d, n in order("L")] + [("M", d, n) for d, n in order("M")]
            + [("W1ad", d, float(n)) for d, n in W1AD_POINTS])


def point_of(label: str) -> tuple[str, float]:
    design = next(d for d, c in POINT_LABEL.items() if label.startswith(c))
    return design, float(label[1:])


# ------------------------------------------------------------------------------- the model
def predict(workers: int = 4, seeds: int = w1f.SEEDS) -> list[dict]:
    """W1f's model at every point: the delivered fraction's mean and SE over the seeds, its loss,
    and the scored rule; the band is W1f-3's on the registered (rounded) model loss."""
    pts = all_points()
    jobs = [(w1f.N_BOARDS, w1f.board_rate(d, n), w1f.w1c.DESIGNS[d][0], s)
            for _, d, n in pts for s in range(1, seeds + 1)]
    with Pool(workers) as pool:
        got = pool.map(w1f._job, jobs, chunksize=8)
    by: dict[tuple[float, int], list[float]] = {}
    for _, fps, mac, delivered in got:
        by.setdefault((fps, mac), []).append(delivered)
    rows = []
    for part, d, n in pts:
        vals = by[(w1f.board_rate(d, n), w1f.w1c.DESIGNS[d][0])]
        m, u = st.mean(vals), w1f.offered_load(d, n)
        loss = round(1 - m, 6)
        scored = loss >= SCORE_MIN_LOSS and u < SCORE_MAX_U
        rows.append({"label": w1f.label(d, n), "part": part, "design": d, "n_eq": n,
                     "fps_per_board": round(w1f.board_rate(d, n), 3),
                     "udp_payload": w1f.payload(d), "offered_load": round(u, 4),
                     "model": round(m, 5), "se": round(st.stdev(vals) / len(vals) ** 0.5, 5),
                     "model_loss": loss,
                     "band_lo": round(BAND[0] * loss, 6) if scored else "",
                     "band_hi": round(BAND[1] * loss, 6) if scored else "",
                     "scored": "yes" if scored else "reported"})
    return rows


def registered() -> dict[str, dict[str, Any]]:
    """The tracked predictions, as registered: the scorer reads these, never a fresh run."""
    with PREDICTIONS.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(ln for ln in fh if not ln.startswith("#")))
    return {r["label"]: {"model_loss": float(r["model_loss"]), "scored": r["scored"] == "yes",
                         "band_lo": float(r["band_lo"]) if r["band_lo"] else None,
                         "band_hi": float(r["band_hi"]) if r["band_hi"] else None}
            for r in rows}


# ----------------------------------------------------------------------------------- plans
def _header(what: str) -> list[str]:
    return ["# nodes: 1,2,3", ac.WATCH,
            f"# HS2 {what} (predictions/HS2.md): every window at node 4's timing T70; node 4"
            " watched (the live stop); the powers set before the first window hold until the"
            " revert"]


def _point_line(design: str, n: float) -> str:
    return f"{w1f.label(design, n)} {w1f._rate(w1f.board_rate(design, n))} {w1f.payload(design)}" \
           f" {','.join(map(str, w1f.BOARDS))}"


def run_plan(part: str, powers: Powers = START_POWERS) -> list[str]:
    """R1-R4, four G31 windows, each point four times then a control (B1-B4 in turn), R1-R4."""
    body = w1t._source_windows()
    rates = [ln for ln in body if w1d.RATE_CHECK.fullmatch(ln.split()[0])][:len(w1f.BOARDS)]
    gate = next(ln for ln in body if ln.split()[0] == w1t.GATE_LABEL)
    controls = list(dict.fromkeys(ln for ln in body if w1d.CONTROL.fullmatch(ln.split()[0])))
    windows = [w1t._with_powers(rates[0], powers)] + rates[1:] + [gate] * w1t.GATE_WINDOWS
    for i, (d, n) in enumerate(order(part)):
        windows += [_point_line(d, n)] * POINT_WINDOWS + [controls[i % len(controls)]]
    return ab._timed(_header(f"run {part}"), windows + rates)


def preflight_plan(powers: Powers = START_POWERS) -> list[str]:
    """Another evening's preflight: W1ad's tuning-step windows (rate checks, then G31)."""
    return ab._timed(_header("preflight (another evening; a W1ac-style step, no power change)"),
                     ab._windows(w1aa.tune_plan(powers)))


PLAN_OF: dict[str, Callable[[], list[str]]] = {"L": lambda: run_plan("L"),
                                               "M": lambda: run_plan("M"),
                                               "preflight": preflight_plan}


# ------------------------------------------------------------------------------- the reads
def background(windows: list[dict]) -> tuple[float, int]:
    """The controls' mean loss, by the rule `dsss_w1aa.score` and W1f-2 use."""
    controls = [w["loss"] for w in windows if w1d.CONTROL.fullmatch(w["label"])
                and w["power_ok"] and w["node4_ok"] and "loss" in w]
    return (st.mean(controls) if controls else float("nan")), len(controls)


def point_row(windows: list[dict], label: str, b: float, reg: dict[str, dict[str, Any]],
              valid: bool) -> dict:
    """HS2-1 (W1f-3's estimator: the mean loss of the usable windows minus b) at a scored point, or
    the same reading reported at a low one."""
    r = reg[label]
    mine = [w for w in windows if w["label"] == label]
    good = [1 - w["delivered_frac"] for w in mine if w.get("usable")]
    loss = st.mean(good) - b if good else float("nan")
    enough = len(good) >= w1d.MIN_USABLE
    note = ""
    if good:
        note = f"measured/model {loss / r['model_loss']:.3f}"
        if len(good) >= 2:
            lo, hi = t_interval(good)
            note += f"; 95 % t interval {lo - b:.6f}-{hi - b:.6f}"
    held: object
    if not r["scored"]:
        held = "reported"
    elif not enough:
        held = "not scored (fewer than 3 usable windows)"
    else:
        held = r["band_lo"] <= loss <= r["band_hi"]
    if not valid and held != "reported":
        held = f"void (session): {held}"
    return {"what": "HS2-1" if r["scored"] else "point (reported)", "group": label,
            "measured": round(loss, 6) if good else "", "predicted": r["model_loss"],
            "band_lo": r["band_lo"] if r["scored"] else "",
            "band_hi": r["band_hi"] if r["scored"] else "", "held": held,
            "windows": f"{len(good)}/{len(mine)}", "note": note}


def counts_as_held(row: dict) -> bool:
    return row["held"] is True


def count_row(rows: list[dict], all_valid: bool) -> dict:
    """HS2-2: HS2-1 held at >= 11 of the 13 scored points; anything else at a point is a miss."""
    scored = [r for r in rows if r["what"] == "HS2-1"]
    if len(scored) != N_SCORED:
        raise ValueError(f"HS2-2 needs {N_SCORED} HS2-1 rows, got {len(scored)}")
    k = sum(1 for r in scored if counts_as_held(r))
    held: object = k >= COUNT_MIN if all_valid else "not determined (a session is void)"
    return w1t._row("HS2-2", f"HS2-1 held at >= {COUNT_MIN} of {N_SCORED}", f"{k}/{N_SCORED}",
                    False, band_lo=COUNT_MIN) | {"held": held}


def spread_row(session: Path, label: str) -> dict:
    """Reported: the per-sender spread at a point (each sender's loss over the other three)."""
    means = w1g.sender_means(session, label)
    ok = len(means) == w1f.N_BOARDS and min(means.values(), default=0) > 0
    return w1t._row("per-sender spread (reported)", label,
                    round(max(means.values()) / min(means.values()), 3) if ok else "", False,
                    note=" ".join(f"{w1aa.BOARDS[s].split(' (')[0]}={100 * v:.2f}%"
                                  for s, v in means.items())) | {"held": "reported"}


def signal_rows(session: Path) -> list[dict]:
    """Reported (the standing rule): each sender's signal at each Pi, from its rate check. Only the
    Pis are receivers here: the TP-Link's reads are not signal levels (F148)."""
    out = []
    for s in w1aa.NODES:
        got = {rx: w1aa._signal(session, s, rx) for rx in w1aa.PIS if rx != s}
        out.append(w1t._row("signal at each Pi (reported)", w1aa.BOARDS[s], "", False,
                            note=" ".join(f"rx{rx}={'' if v is None else round(v, 1)} dBm"
                                          for rx, v in got.items())) | {"held": "reported"})
    return out


def _point_labels(lines: list[str], reg: dict[str, dict[str, Any]]) -> list[str]:
    return list(dict.fromkeys(ln.split()[0] for ln in ab._windows(lines)
                              if ln.split()[0] in reg))


# --------------------------------------------------------------------------- score a run
def _score(session: Path, powers: Powers, lines: list[str],
           name: str) -> tuple[list[dict], list[dict]]:
    """A run read as W1ac reads one (departure, gate, validity without V5), then its points."""
    ab.check_copy(session, name, lines)
    w1aa.check_powers(powers)
    dep = ac.departure(session)
    if dep is not None:
        return w1aa.window_rows(session), [
            w1t._row("verdict (void: node 4 left the cell, the next run follows)", "STOPPED",
                     dep["window"], False),
            ac.departure_row(dep)]
    windows = w1aa.window_rows(session)
    marks = [w1aa._named(m) for m in w1t.sentinels(windows)]
    b, n_controls = background(windows)
    bg = w1t._row("background", "controls", round(b, 6), b <= w1d.BACKGROUND_STOP,
                  band_hi=w1d.BACKGROUND_STOP, windows=n_controls)
    setup = ([w1aa._named(r) for r in w1aa.setup_checks(session, powers)]
             + [ab.timing_row(session, lines)])
    valid = (len(marks) == 2 * len(w1f.BOARDS) and all(m["held"] is True for m in marks)
             and bg["held"] is True and all(r["held"] is True for r in setup))
    head = w1t._row("session", "valid" if valid else "VOID", "", valid, windows=len(windows))
    reg = registered()
    labels = _point_labels(lines, reg)
    points = [point_row(windows, lb, b, reg, valid) for lb in labels]
    spreads = [spread_row(session, lb) for lb in labels]
    return windows, ([w1aa._named(w1t.gate(session, windows)), head] + setup + marks + [bg]
                     + points + spreads + signal_rows(session)
                     + [w1aa.tplink_cycles(marks, ab.CYCLE_US), ac.departure_row(None)])


def score_run(session: Path, part: str, powers: Powers) -> tuple[list[dict], list[dict]]:
    return _score(session, powers, run_plan(part, powers), PLAN_FILE[part].name)


def exit_of(rows: list[dict]) -> int:
    return ac.exit_of(rows)


# --------------------------------------------------------------------------- the preflight
def _preflight(folder: Path, powers: Powers, lines: list[str],
               name: str) -> tuple[str, list[dict]]:
    """W1ac's step read at 1.5x with no tuning: a departure is a RETRY; the spread alone failing
    is NO-GO here (no power change on another evening)."""
    ab.check_copy(folder, name, lines)
    dep = ac.departure(folder)
    if dep is not None:
        return "RETRY", [ac.departure_row(dep) | {"check": "d"}]
    rows, _ = w1aa.preflight(folder, powers, w1aa.SPREAD_MAX)
    rows.append(ab.timing_row(folder, lines) | {"check": 3})
    verdict = w1aa.decide(rows)
    return ("NO-GO" if verdict == "ABORT" else verdict), rows + [
        ac.departure_row(None) | {"check": "d"}]


def preflight(folder: Path, powers: Powers) -> tuple[str, list[dict]]:
    return _preflight(folder, powers, preflight_plan(powers), PLAN_FILE["preflight"].name)


# ----------------------------------------------------------------------------- the summary
def summary(w1ad_session: Path, w1ad_powers: Powers, runs: dict[str, Path],
            powers: Powers) -> list[dict]:
    """HS2-1 at the 13 scored points (W1ad's four from its own session and background), and
    HS2-2. A void session leaves HS2-2 undetermined and its points are never quoted."""
    reg = registered()
    windows, rows = ad.score_rows(w1ad_session, w1ad_powers)
    w1ad_valid = rows[0]["group"] != "STOPPED" and next(
        r for r in rows if r["what"] == "session")["group"] == "valid"
    b, _ = background(windows)
    out = [point_row(windows, w1f.label(d, float(n)), b, reg, w1ad_valid)
           | {"note_run": w1ad_session.name} for d, n in W1AD_POINTS]
    valid = [w1ad_valid]
    for part, session in runs.items():
        win, rr = score_run(session, part, powers)
        ok = rr[0]["group"] == "GO" and next(
            r for r in rr if r["what"] == "session")["group"] == "valid"
        valid.append(ok)
        out += [r | {"note_run": session.name} for r in rr
                if r["what"] in ("HS2-1", "point (reported)")]
    return out + [count_row(out, all(valid))]


# ----------------------------------------------------------------------- HS2-2's power (Law 6)
SCATTER_SESSIONS = {"W1j": w1d.HW / "w1j_2026-11-06_run_windows.csv",
                    "W1ac": w1d.HW / "w1ac_2026-12-09_run1_windows.csv"}
W1F_SCORED = w1d.RAW / "w1f_w1f_2026-11-05.csv"
W1F_PREDICTIONS = w1d.RAW / "w1f_predictions.csv"
SEND_S = 22.0          # a window's sending time: W1ac's A29 sent 10 264 = 4 x 116.667 x 22.0
CONTROLS = {"W1ad": 8, "L": len(order("L")), "M": len(order("M"))}
POWER_SIMS = 20_000
POWER_SEED = 20261210


def _csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as fh:
        return list(csv.DictReader(ln for ln in fh if not ln.startswith("#")))


def scatter() -> list[dict[str, Any]]:
    """Per point and session, the window-to-window SD of loss against the binomial SD of its
    receptions (three per frame): phi = (SD / binomial SD)^2; and the measured/model ratio."""
    reg = registered()
    out = []
    for name, path in SCATTER_SESSIONS.items():
        rows = _csv(path)
        ctr = [float(r["loss"]) for r in rows if w1d.CONTROL.fullmatch(r["label"])
               and r["loss"] != "" and r["power_ok"] == "True" and r["node4_ok"] == "True"]
        b = st.mean(ctr)
        for label in sorted({r["label"] for r in rows if r["label"][0] in "AP"}):
            good = [r for r in rows if r["label"] == label and r["usable"] == "True"]
            if len(good) < 2:
                continue
            loss = [1 - float(r["delivered_frac"]) for r in good]
            m, sent = st.mean(loss), st.mean(int(r["sent"]) for r in good)
            sd_b = (m * (1 - m) / (3 * sent)) ** 0.5
            out.append({"session": name, "label": label, "loss": m, "sd": st.stdev(loss),
                        "phi": (st.stdev(loss) / sd_b) ** 2, "control_sd": st.stdev(ctr),
                        "ratio": (m - b) / reg[label]["model_loss"] if label in reg else None,
                        "u": w1f.offered_load(*point_of(label))})
    return out


def trend() -> tuple[float, float]:
    """The measured/model ratio against u, by least squares over W1f-3's three four-radio rows
    and the W1j/W1ac points HS2 has a model for: (intercept, slope)."""
    pred = {r["fps_per_board"]: float(r["offered_load"]) for r in _csv(W1F_PREDICTIONS)
            if r["what"] == "contention"}
    pts = [(pred[r["group"].split()[-1].rstrip("/s")],
            float(r["measured"]) / float(r["predicted"]))
           for r in _csv(W1F_SCORED) if r["what"] == "contention"]
    pts += [(s["u"], s["ratio"]) for s in scatter() if s["ratio"] is not None]
    mu, mr = st.mean(u for u, _ in pts), st.mean(r for _, r in pts)
    slope = (sum((u - mu) * (r - mr) for u, r in pts) / sum((u - mu) ** 2 for u, _ in pts))
    return mr - slope * mu, slope


def power(sims: int = POWER_SIMS, seed: int = POWER_SEED) -> list[dict[str, Any]]:
    """P(HS2-2 holds) by simulation under several true ratios (measured/model), with the windows'
    scatter (phi pooled, and the largest seen), a session effect and a point effect (both SD 0.05,
    from W1j against W1ac), and the background's own error from its controls."""
    import numpy as np

    reg = registered()
    sc = scatter()
    phis = {"pooled": st.mean(s["phi"] for s in sc), "largest seen": max(s["phi"] for s in sc)}
    ctrl_sd = st.mean(s["control_sd"] for s in {s["session"]: s for s in sc}.values())
    a, slope = trend()
    pts = [(p, d, n) for p, d, n in all_points() if reg[w1f.label(d, n)]["scored"]]
    m = np.array([reg[w1f.label(d, n)]["model_loss"] for _, d, n in pts])
    u = np.array([w1f.offered_load(d, n) for _, d, n in pts])
    recv = np.array([3 * w1f.N_BOARDS * w1f.board_rate(d, n) * SEND_S for _, d, n in pts])
    run = np.array([list(CONTROLS).index(p) for p, _, _ in pts])
    n_ctrl = np.array([CONTROLS[p] for p, _, _ in pts])
    scen: dict[str, Any] = {
        "expected (W1f-3 and W1j/W1ac trend)": a + slope * u,
        "model right (1.0x)": np.ones_like(u),
        "W1e's three-radio excess (1.3x low, 0.75x at the crossing)":
            np.interp(u, [0.5, 0.93], [1.3, 0.75]),
        "near the lower edge (0.4x)": np.full_like(u, 0.4),
        "near the upper edge (1.25x)": np.full_like(u, 1.25),
        "hardware loses far less (0.25x)": np.full_like(u, 0.25),
        "hardware loses far more (1.6x)": np.full_like(u, 1.6)}
    rng = np.random.default_rng(seed)
    out = []
    for phi_name, phi in phis.items():
        for name, r0 in scen.items():
            r = (r0 + rng.normal(0, 0.05, (sims, len(CONTROLS)))[:, run]
                 + rng.normal(0, 0.05, (sims, len(m))))
            p = np.clip(r * m, 0, None)
            sd_w = np.sqrt(phi * p * (1 - p) / recv)
            est = (p + rng.normal(0, 1, (sims, len(m))) * sd_w / 2
                   - rng.normal(0, 1, (sims, len(m))) * ctrl_sd / np.sqrt(n_ctrl))
            held = ((est >= BAND[0] * m) & (est <= BAND[1] * m)).sum(axis=1)
            out.append({"scenario": name, "phi": f"{phi_name} {phi:.1f}",
                        "mean_count": round(float(held.mean()), 2),
                        **{f"p_ge_{k}": round(float((held >= k).mean()), 4)
                           for k in (10, 11, 12, 13)}})
    return out


# ----------------------------------------------------------------------------------- output
def _write(path: Path, rows: list[dict], run: str) -> None:
    buf = io.StringIO()
    config = {"grid": GRID, "w1ad_points": W1AD_POINTS, "score_min_loss": SCORE_MIN_LOSS,
              "score_max_u": SCORE_MAX_U, "band": BAND, "count_min": COUNT_MIN,
              "n_scored": N_SCORED, "attempts": ATTEMPTS, "timing": [ab.TIMING[0], ab.TIMING[1]],
              "spread_max": w1aa.SPREAD_MAX, "min_usable": w1d.MIN_USABLE,
              "seeds": w1f.SEEDS, "power_sims": POWER_SIMS, "power_seed": POWER_SEED,
              "send_s": SEND_S, "controls": CONTROLS}
    for k, v in {**provenance.env_block(), "run": run,
                 "config_hash": provenance.config_hash(config)}.items():
        buf.write(f"# {k}={v}\n")
    fields = list(dict.fromkeys(k for r in rows for k in r))
    w = csv.DictWriter(buf, fieldnames=fields, restval="", lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(buf.getvalue())


def _print(rows: list[dict]) -> None:
    for r in rows:
        print("  " + "  ".join(f"{k}={v}" for k, v in r.items() if v != ""))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--predict", action="store_true")
    what.add_argument("--plan", choices=sorted(PLAN_FILE))
    what.add_argument("--preflight", type=Path, metavar="STEP_DIR")
    what.add_argument("--score", type=Path, metavar="SESSION_DIR")
    what.add_argument("--summary", action="store_true")
    what.add_argument("--power", action="store_true")
    ap.add_argument("--part", choices=("L", "M"))
    ap.add_argument("--powers", metavar="1:800,2:auto,3:auto,4:auto")
    ap.add_argument("--w1ad", type=Path)
    ap.add_argument("--w1ad-powers")
    ap.add_argument("--l", type=Path)
    ap.add_argument("--m", type=Path)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", type=Path, help="where a plan is written (default: tracked)")
    args = ap.parse_args()
    powers = w1m.parse_powers(args.powers) if args.powers else dict(START_POWERS)
    try:
        w1aa.check_powers(powers)
    except ValueError as e:
        ap.error(str(e))
    if args.predict:
        _write(PREDICTIONS, predict(args.workers), "hs2_predictions")
        print(PREDICTIONS.read_text(), end="")
        return
    if args.power:
        _write(POWER, power(), "hs2_power")
        print(POWER.read_text(), end="")
        return
    if args.plan:
        lines = run_plan(args.plan, powers) if args.plan in ("L", "M") else preflight_plan(powers)
        w1t._write_plan(lines, args.out or PLAN_FILE[args.plan])
        return
    if args.preflight is not None:
        verdict, rows = preflight(args.preflight, powers)
        _write(args.preflight / "preflight.csv", rows, "hs2_preflight")
        _print(rows)
        print(f"{verdict} POWERS={w1m.format_powers(powers)}")
        sys.exit(EXIT_PREFLIGHT[verdict])
    if args.score is not None:
        if args.part is None:
            ap.error("--score needs --part L|M")
        windows, rows = score_run(args.score, args.part, powers)
        _write(w1d.HW / f"{args.score.name}_windows.csv", windows, "hs2_windows")
        _write(w1d.RAW / f"hs2_{args.score.name}.csv", rows, "hs2")
        _print(rows)
        sys.exit(exit_of(rows))
    if None in (args.w1ad, args.w1ad_powers, args.l, args.m):
        ap.error("--summary needs --w1ad, --w1ad-powers, --l and --m")
    rows = summary(args.w1ad, w1m.parse_powers(args.w1ad_powers), {"L": args.l, "M": args.m},
                   powers)
    _write(w1d.RAW / f"hs2_summary_{args.w1ad.name}.csv", rows, "hs2_summary")
    _print(rows)


if __name__ == "__main__":
    main()
