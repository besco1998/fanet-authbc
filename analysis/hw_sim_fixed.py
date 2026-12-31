#!/usr/bin/env python3
"""The calibrated hardware simulation with F144's errors fixed, against the stored sessions
(Mohamed, 2026-12-31: try it on what is stored, no board session). Diagnosis and fixes:
docs/revision/2026-12-05_v1b_sweep_diagnosis.md §5; report:
docs/revision/2026-12-31_fixed_hw_simulation_trial.md.

**A development check, not a validation:** V1a, C2 and V1b are the sessions the errors were found
on. W1r was in neither the calibration nor the diagnosis, but its results were already published.

1. **The tie rule:** a start exactly δ after the first collides (`dcf_matched`, `tie_collides`).
2. **Capture at the listening board:** when two of the trio collide, the third decodes s with
   probability w_u(s | s, t). The six are solved from C2's loss counts alone (`capture_from`): with
   b the link loss and C_st the pairwise collision rate (`v1b_diagnose.decompose`),
       loss(s → u) − b = C_su + C_st · (1 − w_u(s | s, t)).
   It is applied as an expectation to the simulation's counted collisions, with no random draw. In
   a three-way collision nobody listens and all is lost.
3. **δ is not measured for these radios**, so it is a range, 4 to 15 µs (ns-3's figure to the
   standard's bound; Mohamed, 2026-12-17). No value in it is chosen by its agreement.

    python analysis/hw_sim_fixed.py [--workers W]   -> results/raw/hw_sim_fixed.csv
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
import dsss_three as w1d  # noqa: E402
import matched_check as mc  # noqa: E402
import v1b  # noqa: E402
import v1b_diagnose as vd  # noqa: E402

from authbc.bench import provenance  # noqa: E402
from authbc.bench.stats import t_interval  # noqa: E402
from authbc.models import phy  # noqa: E402
from authbc.models import unified_capacity as uc  # noqa: E402
from authbc.sim import dcf_matched as dm  # noqa: E402

CALIBRATION = "c2_2026-12-04"
SESSIONS = ("v1a_2026-11-28", CALIBRATION, "v1b_2026-12-04", "w1r_2026-11-22")
SAME_LAYOUT = SESSIONS[:3]            # the 1 m triangle; W1r is side by side, so C2's winners
DELTAS_US = (4.0, 8.0, 10.0, 12.0, 15.0)  # do not carry over to it
OLD = "old"                           # δ = 4 µs, the tie left to rounding, no capture (V1b's)
SIM_S = 120.0
TARGET_FRAMES = 1_000_000             # simulated per point and variant, over seeds 1, 2, …
OUT = REPO / "results" / "raw" / "hw_sim_fixed.csv"

PAIRS = ((1, 2), (1, 3), (2, 3))
Winners = dict[tuple[int, int, int], float]      # (listener u, decoded s, other t) -> probability
Group = tuple[int, ...]


def capture_from(t: vd.Tally, b: float) -> Winners:
    """w_u(s | s, t) for the trio, each clipped to [0, 1], from one session's loss counts."""
    d = vd.decompose(t, b)
    c = {frozenset(p): d[f"C{p[0]}{p[1]}"] for p in PAIRS}
    out = {}
    for (s, u), lost in t.pair.items():
        o = 6 - s - u
        w = 1 - (lost / t.sent[s] - b - c[frozenset((s, u))]) / c[frozenset((s, o))]
        out[(u, s, o)] = min(1.0, max(0.0, w))
    return out


def link_losses(frames: dict[int, int], collisions: dict[tuple[int, Group], int],
                winners: Winners | None) -> dict[tuple[int, int], float]:
    """{(s, r): expected share of s's frames that r loses to collisions}; no winners, no capture."""
    lost = {(s, r): 0.0 for s in frames for r in frames if r != s}
    for (s, who), n in collisions.items():
        for r in frames:
            if r == s:
                continue
            decoded = 0.0
            if winners is not None and len(who) == 2 and r not in who:
                decoded = winners[(r, s, next(x for x in who if x != s))]
            lost[(s, r)] += n * (1 - decoded)
    return {(s, r): v / frames[s] for (s, r), v in lost.items()}


def observed(name: str) -> tuple[float, dict[tuple[str, float], dict[str, Any]]]:
    """The background b and, per point, the pooled tally and each usable window's own."""
    session = REPO / "results" / "hw" / "channel24" / name
    rows = w1d.window_rows(session)
    b = st.mean(r["loss"] for r in rows if w1d.CONTROL.fullmatch(r["label"]) and r["power_ok"])
    out: dict[tuple[str, float], dict[str, Any]] = {}
    for r in rows:
        if not r.get("usable"):
            continue
        tag, nodes = r["window"], tuple(int(x) for x in r["senders"].split(","))
        p = out.setdefault((r["label"], r["rate_fps"]),
                           {"nodes": nodes, "tally": vd.Tally(), "windows": []})
        w = vd.Tally()
        for s in nodes:
            tx = vd._tx(session, s, tag)
            got = {n: set(vd._rx(session, n, tag).get(f"10.0.0.{s}", {}).get("seqs", []))
                   for n in nodes if n != s}
            for t in (p["tally"], w):
                t.add(s, tx["sent"], got)
            p["frame"] = tx["bytes"] + vd.UDP_TO_FRAME
        p["windows"].append(w)
    return b, out


def measure(t: vd.Tally, b: float) -> tuple[float, float]:
    """(collision rate, pair loss less b). With two stations each hears the other only by not
    sending, so the pair loss is the collision rate and capture plays no part."""
    if len(t.sent) == 3:
        d = vd.decompose(t, b)
        return d["hw_C"], d["pair_loss"]
    loss = sum(t.pair.values()) / sum(t.sent.values()) - b
    return loss, loss


def pair_rate(frames: dict[int, int], collisions: dict[tuple[int, Group], int],
              pair: tuple[int, int]) -> float:
    """The simulation's C_st as `v1b_diagnose.decompose` takes it from the radios: half of the two
    senders' collision rates less the third's."""
    c = {s: sum(n for (x, _w), n in collisions.items() if x == s) / frames[s] for s in frames}
    o = 6 - sum(pair)
    return (c[pair[0]] + c[pair[1]] - c[o]) / 2


def _job(job: tuple[Group, float, int, float | str, int]
         ) -> tuple[dict[int, int], dict[tuple[int, Group], int]]:
    nodes, fps, frame, variant, seed = job
    cal = cc.rules(cc.read())
    delta = 4.0 if variant == OLD else float(variant)
    r = dm.run([cal[v1b.TYPES[n - 1]] for n in nodes], fps, uc.airtime_s(phy.DSSS_1M, frame),
               slot_s=mc.SLOT, delta_s=delta * 1e-6, seed=seed, sim_time_s=SIM_S,
               tie_collides=variant != OLD)
    return (dict(zip(nodes, r.frames_by_node, strict=True)),
            {(nodes[k], tuple(nodes[x] for x in who)): c for k, who, c in r.collisions})


def simulate(points: set[tuple[Group, float, int]], workers: int) -> dict[Any, Any]:
    """{(point, variant): (frames per node, collisions)} pooled over the seeds."""
    jobs = [(*p, v, s) for p in sorted(points) for v in (OLD, *DELTAS_US)
            for s in range(1, math.ceil(TARGET_FRAMES / (len(p[0]) * p[1] * SIM_S)) + 1)]
    acc: dict[Any, Any] = {}
    with ProcessPoolExecutor(workers) as ex:
        for j, (fr, co) in zip(jobs, ex.map(_job, jobs, chunksize=4), strict=True):
            f, c = acc.setdefault((j[:3], j[3]), ({}, {}))
            for k, n in fr.items():
                f[k] = f.get(k, 0) + n
            for w, n in co.items():
                c[w] = c.get(w, 0) + n
    return acc


def rows(workers: int = 4) -> list[dict[str, Any]]:
    obs = {name: observed(name) for name in SESSIONS}
    b2, cal = obs[CALIBRATION]
    pooled = vd.Tally()
    for p in cal.values():
        for mine, theirs in ((pooled.sent, p["tally"].sent), (pooled.pair, p["tally"].pair),
                             (pooled.lost_at, p["tally"].lost_at)):
            for k, v in theirs.items():
                mine[k] = mine.get(k, 0) + v  # type: ignore[index]
    winners = capture_from(pooled, b2)
    sims = simulate({(p["nodes"], fps, p["frame"]) for _b, pts in obs.values()
                     for (_l, fps), p in pts.items()}, workers)
    out: list[dict[str, Any]] = []
    for name, (b, pts) in obs.items():
        for (label, fps), p in pts.items():
            c, loss = measure(p["tally"], b)
            each = [measure(w, b) for w in p["windows"]]
            row: dict[str, Any] = {
                "session": name, "point": label, "fps_per_board": fps, "frame": p["frame"],
                "windows": len(each), "hw_C": round(c, 5), "hw_loss": round(loss, 5)}
            for key, i in (("hw_C", 0), ("hw_loss", 1)):
                lo, hi = t_interval([e[i] for e in each])
                row[f"{key}_ci95"] = round((hi - lo) / 2, 5)
            trio = len(p["nodes"]) == 3
            if trio:
                d = vd.decompose(p["tally"], b)
                row |= {f"hw_C{s}{t}": round(d[f"C{s}{t}"], 5) for s, t in PAIRS}
            for v in (OLD, *DELTAS_US):
                fr, co = sims[((p["nodes"], fps, p["frame"]), v)]
                tag = OLD if v == OLD else f"d{v:g}"
                row[f"C_{tag}"] = round(sum(co.values()) / sum(fr.values()), 5)
                if trio:
                    row |= {f"C{s}{t}_{tag}": round(pair_rate(fr, co, (s, t)), 5)
                            for s, t in PAIRS}
                if trio and name in SAME_LAYOUT:
                    ll = link_losses(fr, co, None if v == OLD else winners)
                    row[f"loss_{tag}"] = round(st.mean(ll.values()), 5)
            out.append(row)
    for (u, s, o), w in sorted(winners.items()):
        print(f"board {u} decodes {s} over {o}: {w:.3f}")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    out = rows(ap.parse_args().workers)
    buf = io.StringIO()
    head = {**provenance.env_block(), "run": "hw_sim_fixed",
            "config_hash": provenance.config_hash(
                {"sessions": SESSIONS, "deltas": DELTAS_US, "frames": TARGET_FRAMES,
                 "sim_s": SIM_S, "calibration": cc.read()})}
    for k, v in head.items():
        buf.write(f"# {k}={v}\n")
    keys = list(dict.fromkeys(k for r in out for k in r))
    w = csv.DictWriter(buf, fieldnames=keys, lineterminator="\n")
    w.writeheader()
    w.writerows(out)
    OUT.write_text(buf.getvalue())


if __name__ == "__main__":
    main()
