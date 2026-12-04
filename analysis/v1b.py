#!/usr/bin/env python3
"""V1b and HS1 — the calibrated simulation on the hardware, one session (predictions/V1b.md,
predictions/HS1.md; plan docs/revision/2026-12-04_v1b_and_sweep_plan.md, approved by Mohamed on
2026-12-04 with option A, and "today: simulation only").

The model under test is the matched event simulation (`authbc.sim.dcf_matched`) with C1's
post-transmission rule and C2's calibration (`analysis/c2_calibrate.py`,
`results/raw/c2_calibration.csv`): a wait d_rx after another station's frame, the deferral draw
(Pi 4 uniform over 16 slots, Pi 3 at zero in 90 %), the legacy countdown, δ = 4 µs. Nothing is
fitted to V1b's or HS1's loads; C2 scores nothing.

* **V1b:** the trio (pi-A, pi-B, the Pi 3) at 44, 62 and 78 frames/s per board, the 145 B UDP frame;
  five rounds, a control after each, as V1a. Scored: the simulation's loss within ±15 % of the
  measured loss at each point (V1a's measure and tolerance).
* **HS1, the delivery sweep:** the same trio, each board sending the load of N/3 nodes at the
  design operating point: per-record signing (118 B UDP, ns-3 146 B, 50 frames/s per node) at
  N = 6 … 13 and AUTHBC (145 B UDP, 173 B, 12.5 frames/s per node) at N = 22, 25, … , 40; four
  windows of 30 s per point. Scored at each point with offered occupancy u < 0.95: the
  simulation's loss within ±15 % of the measured loss. P12 and P13 (u ≥ 0.95) are reported, not
  scored: the boards' queues grow there and the simulation does not count frames never sent. A
  point with fewer than three usable windows (a sender short of its rate) is reported, not scored.

    python analysis/v1b.py --predict   -> results/raw/v1b_predictions.csv, plan_v1b.txt
    python analysis/v1b.py --score results/hw/channel24/<session>   -> results/raw/v1b_<session>.csv
"""
from __future__ import annotations

import argparse
import csv
import io
import math
import statistics as st
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "src"), str(REPO / "analysis")]

import c2_calibrate as cc  # noqa: E402
import dsss_hardware as w1c  # noqa: E402
import dsss_three as w1d  # noqa: E402
import matched_check as mc  # noqa: E402
import w1r  # noqa: E402

from authbc.bench import provenance  # noqa: E402
from authbc.models import phy  # noqa: E402
from authbc.models import unified_capacity as uc  # noqa: E402
from authbc.sim import dcf_matched as dm  # noqa: E402

NODES = (1, 2, 3)
TYPES = ("pi4", "pi4", "pi3")
V1B_FPS = (44.0, 62.0, 78.0)
ROUNDS = 5
MIN_LOST_POINT = 400
SWEEP_WINDOWS, SWEEP_SECONDS = 4, 30
SWEEP = ([("P", 146, 50.0, n) for n in range(6, 14)]
         + [("A", 173, 12.5, n) for n in range(22, 41, 3)])
U_SCORED_MAX = 0.95   # above it the offered load reaches the medium's capacity: reported only
POWER_MBM = 1500
TOL = 0.15
SEEDS = range(1, 31)
SIM_S = 120.0
OUT = REPO / "results" / "raw" / "v1b_predictions.csv"
PLAN = w1d.PLANS / "plan_v1b.txt"


def per_board(fps_per_node: float, n: int) -> float:
    """A board's rate for the load of n/3 nodes, to the 0.001 frame/s the kit takes."""
    return round(n * fps_per_node / len(NODES), 3)


def _job(job: tuple[float, int, int]) -> float:
    fps, frame, seed = job
    cal = cc.rules(cc.read())
    rules = [cal[t] for t in TYPES]
    tf = uc.airtime_s(phy.DSSS_1M, frame)
    return dm.run(rules, fps, tf, slot_s=mc.SLOT, delta_s=mc.DELTA, seed=seed,
                  sim_time_s=SIM_S).loss


def window_seconds(fps: float, p_min: float) -> int:
    need = 3 + MIN_LOST_POINT / (ROUNDS * len(NODES) * (len(NODES) - 1) * fps * p_min)
    return max(25, 5 * math.ceil(need / 5))


def points() -> list[dict[str, Any]]:
    v1b = [{"test": "V1b", "label": "ABC", "frame": 173, "payload": w1d.PAYLOAD_UDP,
            "n_equiv": "", "fps_per_board": f} for f in V1B_FPS]
    hs1 = [{"test": "HS1", "label": f"{g}{n}", "frame": fr, "payload": w1c.udp_payload(fr),
            "n_equiv": n, "fps_per_board": per_board(rate, n)} for g, fr, rate, n in SWEEP]
    return v1b + hs1


def predict(workers: int = 10) -> list[dict[str, Any]]:
    rows = points()
    jobs = [(r["fps_per_board"], r["frame"], s) for r in rows for s in SEEDS]
    with ProcessPoolExecutor(workers) as ex:
        res = dict(zip(jobs, ex.map(_job, jobs, chunksize=4), strict=True))
    for r in rows:
        v = [res[(r["fps_per_board"], r["frame"], s)] for s in SEEDS]
        r["sim_loss"] = st.mean(v)
        r["sim_loss_se"] = st.stdev(v) / math.sqrt(len(v))
        r["u"] = round(len(NODES) * r["fps_per_board"] * uc.airtime_s(phy.DSSS_1M, r["frame"]), 4)
        if r["test"] == "V1b":
            r["seconds"] = window_seconds(r["fps_per_board"], r["sim_loss"])
        else:
            r["seconds"] = SWEEP_SECONDS
    return rows


def plan(rows: list[dict[str, Any]]) -> list[str]:
    """Rate checks; V1b's five rounds with a control after each; the sweep, four windows per point
    in ascending N, a control after each group; rate checks."""
    checks = [f"R{n} {w1d.RATE_CHECK_FPS} {w1d.PAYLOAD_UDP} {n} 25" for n in NODES]
    first = [checks[0] + " " + ",".join(f"{n}:{POWER_MBM}" for n in NODES), *checks[1:]]
    v1b = [r for r in rows if r["test"] == "V1b"]
    body = []
    for k in range(ROUNDS):
        order = v1b[k % len(v1b):] + v1b[: k % len(v1b)]
        body += [f"ABC {r['fps_per_board']:g} {r['payload']} 1,2,3 {r['seconds']}" for r in order]
        node = NODES[k % len(NODES)]
        body.append(f"B{node} {w1d.CONTROL_FPS} {w1d.PAYLOAD_UDP} {node} 25")
    for g, node in (("P", 1), ("A", 2)):
        for r in (r for r in rows if r["test"] == "HS1" and r["label"].startswith(g)):
            body += [f"{r['label']} {r['fps_per_board']:g} {r['payload']} 1,2,3 {r['seconds']}"
                     ] * SWEEP_WINDOWS
        body.append(f"B{node} {w1d.CONTROL_FPS} {w1d.PAYLOAD_UDP} {node} 25")
    return (["# nodes: 1,2,3",
             "# V1b and HS1 (analysis/v1b.py): the trio at 44/62/78 frames/s, five rounds;"
             " the delivery sweep at N = 6-13 (per-record) and 22-40 (AUTHBC), N/3 per board"]
            + first + body + checks)


def _predictions() -> list[dict[str, str]]:
    with OUT.open() as fh:
        return list(csv.DictReader(ln for ln in fh if not ln.startswith("#")))


def score(session: Path) -> list[dict[str, Any]]:
    import hw_session as hs  # noqa: PLC0415

    windows = w1d.window_rows(session)
    out: list[dict[str, Any]] = [{"what": "frame burst off on every board",
                                  "held": hs.frameburst_off(session)}]
    for w in windows:
        if w["label"] in ("R1", "R2", "R3"):
            c = w["cycle_us"] * 1e-6
            out.append({"what": "rate check", "item": w["window"], "measured": w["cycle_us"],
                        "held": w1d.RATE_BAND_S[0] <= c <= w1d.RATE_BAND_S[1]})
    controls = [w for w in windows if w1d.CONTROL.fullmatch(w["label"]) and w["power_ok"]]
    b = st.mean(w["loss"] for w in controls)
    out.append({"what": "background b", "item": f"{len(controls)} controls",
                "measured": round(b, 6), "held": b <= w1d.BACKGROUND_STOP})
    for n in NODES:
        mine = [w["loss"] for w in controls if w["label"] == f"B{n}"]
        out.append({"what": "link loss alone", "item": w1d.BOARDS[n],
                    "measured": round(max(mine), 6) if mine else "",
                    "held": bool(mine) and max(mine) <= 0.01})
    for p in _predictions():
        fps = float(p["fps_per_board"])
        mine = [w for w in windows if w["label"] == p["label"] and abs(w["rate_fps"] - fps) < 1e-3]
        good = [w for w in mine if w.get("usable")]
        row: dict[str, Any] = {"what": p["test"], "item": f"{p['label']} at {fps:g}/s",
                               "n_equiv": p["n_equiv"], "u": p["u"]}
        if len(good) < w1r.MIN_USABLE:
            out.append(row | {"measured": f"{len(good)}/{len(mine)} usable",
                              "held": "not scored (fewer than 3 usable windows)"})
            continue
        scored = float(p["u"]) < U_SCORED_MAX
        loss = [1 - w["delivered_frac"] - b for w in good]
        m = st.mean(loss)
        h = w1r.T975[len(loss)] * st.stdev(loss) / math.sqrt(len(loss))
        sim = float(p["sim_loss"])
        out.append(row | {"measured": round(m, 6), "ci_lo": round(m - h, 6),
                          "ci_hi": round(m + h, 6), "windows": len(good), "sim": round(sim, 6),
                          "error": round(sim / m - 1, 4) if m > 0 else "",
                          "held": abs(sim - m) <= TOL * m if scored else "reported (u ≥ 0.95)"})
    return out


def _write(rows: list[dict[str, Any]], path: Path, run: str, config: dict | None = None) -> None:
    buf = io.StringIO()
    head = {**provenance.env_block(), "run": run}
    if config is not None:
        head["config_hash"] = provenance.config_hash(config)
    for k, v in head.items():
        buf.write(f"# {k}={v}\n")
    keys = list(dict.fromkeys(k for r in rows for k in r))
    w = csv.DictWriter(buf, fieldnames=keys, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    path.write_text(buf.getvalue())


def main() -> None:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--predict", action="store_true")
    g.add_argument("--score", type=Path)
    a = ap.parse_args()
    if a.predict:
        rows = predict()
        _write(rows, OUT, "v1b_predictions",
               {"calibration": cc.read(), "seeds": list(SEEDS), "sim_s": SIM_S,
                "delta": mc.DELTA, "slot": mc.SLOT, "points": points()})
        PLAN.write_text("\n".join(plan(rows)) + "\n")
        for r in rows:
            print(r)
    else:
        rows = score(a.score)
        _write(rows, REPO / "results" / "raw" / f"v1b_{a.score.name}.csv", "v1b")
        for r in rows:
            print(r)


if __name__ == "__main__":
    main()
