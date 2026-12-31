#!/usr/bin/env python3
"""Why the fixed hardware simulation (`analysis/hw_sim_fixed.py`) misses W1r's two-board points.
A diagnosis on stored sessions, not a registration; report:
docs/revision/2026-12-31_two_board_mismatch.md.

Two candidate causes are put into the simulation, neither fitted to W1r:
* **the draw after a radio's own frame** (`post_rule`), re-read from the calibration sessions. C1's
  saturated frames go out in twos (after a frame that took a backoff the next follows at once in
  three of four; after one that followed at once, in one of five), and in C2, below saturation, the
  Pi 3 draws from 16 slots, not C1's 24;
* **other networks' traffic**: one standard station more, with an occupancy of 4 % of the medium.
  That is what the sniffer recorded in C2 and V1b; W1r had no sniffer, so for W1r it is assumed.

`waiting` measures the time each W1r and V1b frame waited to go on air: its receive time less its
offered instant (the sender's seeded schedule), against the 3 % quantile of that difference with a
straight line for the clocks' drift.

    python analysis/w1r_pairs_diagnose.py [--workers W]
        -> results/raw/w1r_pairs_collisions.csv, results/raw/w1r_pairs_waiting.csv
"""
from __future__ import annotations

import argparse
import csv
import dataclasses
import gzip
import io
import json
import math
import random
import shutil
import sys
import tempfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "src"), str(REPO / "analysis")]

import c2_calibrate as cc  # noqa: E402
import hw_sim_fixed as hf  # noqa: E402
import matched_check as mc  # noqa: E402
import s0  # noqa: E402
import v1b  # noqa: E402
import v1b_diagnose as vd  # noqa: E402

from authbc.bench import provenance  # noqa: E402
from authbc.models import matched_station as ms  # noqa: E402
from authbc.models import phy  # noqa: E402
from authbc.models import unified_capacity as uc  # noqa: E402
from authbc.sim import dcf_matched as dm  # noqa: E402

HW = REPO / "results" / "hw"
RAW = REPO / "results" / "raw"
C1, C2 = HW / "frame_campaign" / "c1_2026-11-27", HW / "channel24" / "c2_2026-12-04"
V1B, W1R = HW / "channel24" / "v1b_2026-12-04", HW / "channel24" / "w1r_2026-11-22"
WAIT_US = {1: 50.0, 2: 50.0, 3: 93.0}       # after the board's own frame (C1)
OTHERS = (0.0, 0.04)                        # occupancy of other networks' frames
DELTAS_US = (4.0, 10.0, 15.0)
SIM_S, TARGET_FRAMES = 120.0, 600_000
W_PI4, W_PI3 = 14, 16                       # slots of the two draws, read off the histograms
LONG_WAIT_MS = 1.9                          # longer than one frame's airtime: behind two or more
Sent = tuple[float, int, int]               # (time in µs, board, sequence number)


def on_air(session: Path) -> dict[str, list[Sent]]:
    """Per window, the boards' frames the sniffer recorded, in order of TSFT."""
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "s"
        shutil.copytree(session, work, ignore=shutil.ignore_patterns("*.gz", "*.sha256"))
        for gz in (session / "sniffer").glob("*.pcap.gz"):
            with gzip.open(gz) as src, (work / "sniffer" / gz.stem).open("wb") as dst:
                shutil.copyfileobj(src, dst)
        frames = s0.sniffer_frames(work)
        for f, t in zip(frames, s0.unwrap_tsft([f.tsft_us or 0 for f in frames]), strict=True):
            f.tsft_us = t
        return {tag: sorted((float(f.tsft_us), n, f.seq) for n in (1, 2, 3)
                            for f in s0.in_window(frames, span, n)
                            if f.tsft_us is not None and f.seq is not None)
                for tag, span in s0.window_spans(work).items()}


def own_gaps(session: Path, windows: dict[str, list[Sent]]
             ) -> dict[tuple[int, bool], list[int]]:
    """{(board, the frame before had no backoff): slots before its next frame}, over consecutive
    sequence numbers with no other board's frame between."""
    out: dict[tuple[int, bool], list[int]] = defaultdict(list)
    for tag, sent in windows.items():
        air = {}
        for n in {n for _t, n, _q in sent}:
            tx = json.loads((session / f"node{n}" / f"tx_node{n}_{tag}.json").read_text())
            air[n] = 1e6 * uc.airtime_s(phy.DSSS_1M, tx["bytes"] + vd.UDP_TO_FRAME)
        before: int | None = None
        for (t0, a, q0), (t1, b, q1) in zip(sent, sent[1:], strict=False):
            if a != b or q1 != q0 + 1:
                before = None
                continue
            slot = max(0, round((t1 - t0 - air[b] - WAIT_US[b]) / (1e6 * mc.SLOT)))
            if before is not None or session == C2:
                out[(b, before == 0)].append(slot)
            before = slot
    return out


def draw_shape(slots: list[int], w: int) -> tuple[float, ...]:
    """The first w slots' shares, less the level of the slots past them (frames that arrived to an
    idle medium, which fall anywhere)."""
    h = np.bincount(np.clip(slots, 0, 40), minlength=41)[:33].astype(float)
    kept = np.maximum(h[:w] - h[w + 3:].mean(), 0)
    return tuple(float(x) for x in kept / kept.sum())


def post_rule() -> dict[str, dm.StationRule]:
    """C2's calibrated rule with the draw after the radio's own frame re-read."""
    cal = cc.rules(cc.read())
    c1 = own_gaps(C1, {t: v for t, v in on_air(C1).items() if t.split("_")[1][0] in "QKR"})
    c2 = own_gaps(C2, {t: v for t, v in on_air(C2).items() if "_ABC_" in t})
    first = draw_shape(c2[(1, False)] + c2[(2, False)], W_PI4)
    second = draw_shape(c1[(1, True)] + c1[(2, True)], W_PI4)
    return {"pi4": dataclasses.replace(cal["pi4"], p_post=first, p_post_second=second),
            "pi3": dataclasses.replace(cal["pi3"], p_post=ms.uniform(W_PI3))}


def station_rules(nodes: tuple[int, ...], rules: dict[str, dm.StationRule], fps: float,
                  air: float, others: float) -> tuple[list[dm.StationRule], list[float]]:
    """The boards' rules and rates, and other networks' station if it has any occupancy."""
    r, f = [rules[v1b.TYPES[n - 1]] for n in nodes], [fps] * len(nodes)
    if others:
        r.append(dm.StationRule(50e-6, ms.uniform(32), ms.uniform(32)))
        f.append(others / air)
    return r, f


def _job(job: tuple[Any, ...]) -> tuple[int, int]:
    nodes, fps, frame, rules, others, delta, seed = job
    air = uc.airtime_s(phy.DSSS_1M, frame)
    r, f = station_rules(nodes, rules, fps, air, others)
    res = dm.run(r, fps, air, slot_s=mc.SLOT, delta_s=delta * 1e-6, seed=seed, rates=f,
                 sim_time_s=SIM_S, tie_collides=True)
    k = len(nodes)                         # a collision needs two of the boards
    lost = sum(c for s, who, c in res.collisions if s < k and sum(w < k for w in who) > 1)
    return lost, sum(res.frames_by_node[:k])


def collisions(new: dict[str, dm.StationRule], workers: int) -> list[dict[str, Any]]:
    variants = [(name, rules, o, d) for name, rules in (("old", cc.rules(cc.read())), ("new", new))
                for o in OTHERS for d in DELTAS_US]
    out, jobs, keys = [], [], []
    for name in hf.SESSIONS:
        b, pts = hf.observed(name)
        for (label, fps), p in pts.items():
            row = {"session": name, "point": label, "fps_per_board": fps, "frame": p["frame"],
                   "hw_C": round(hf.measure(p["tally"], b)[0], 5)}
            for v, rules, o, d in variants:
                n = math.ceil(TARGET_FRAMES / (len(p["nodes"]) * fps * SIM_S))
                jobs += [(p["nodes"], fps, p["frame"], rules, o, d, s) for s in range(1, n + 1)]
                keys += [(len(out), f"C_{v}_o{100 * o:g}_d{d:g}")] * n
            out.append(row)
    acc: dict[tuple[int, str], list[int]] = defaultdict(lambda: [0, 0])
    with ProcessPoolExecutor(workers) as ex:
        for k, (lost, sent) in zip(keys, ex.map(_job, jobs, chunksize=8), strict=True):
            acc[k][0] += lost
            acc[k][1] += sent
    for (i, col), (lost, sent) in acc.items():
        out[i][col] = round(lost / sent, 5)
    return out


def waits(times_s: np.ndarray, offered_s: np.ndarray) -> np.ndarray:
    """Each frame's wait in ms, clocks' offset and drift removed by a line through the 3 %
    quantiles of ten blocks."""
    x = times_s - offered_s
    blocks = np.array_split(np.arange(len(x)), 10)
    line = np.polyfit([offered_s[i].mean() for i in blocks],
                      [np.quantile(x[i], 0.03) for i in blocks], 1)
    return 1e3 * (x - np.polyval(line, offered_s))


def offered(tx: dict[str, Any]) -> np.ndarray:
    """bcast_tx.py's schedule: one instant drawn in each period."""
    rng, rate = random.Random(tx["seed"]), float(tx["rate"])
    return np.array([(k + rng.random()) / rate for k in range(tx["sent"])])


def heard(session: Path, listener: int, tag: str) -> list[Sent]:
    with (session / f"node{listener}" / f"rxts_node{listener}_{tag}.csv").open() as fh:
        return [(int(r["t_ns"]) / 1e3, int(r["src"].rsplit(".", 1)[1]), int(r["seq"]))
                for r in csv.DictReader(fh)]


def waiting(new: dict[str, dm.StationRule]) -> list[dict[str, Any]]:
    """The mean wait and the share that waited longer than a frame, per window: W1r's pairs heard
    by the idle board, V1b's trio by the sniffer; and the simulation's, per point."""
    found: list[tuple[str, str, tuple[int, ...], list[Sent]]] = []
    for f in sorted((W1R / "node1").glob("ctr_node1_*_*_*fps.json")):
        tag = f.stem.split("_", 2)[2]
        nodes = tuple(int(x) for x in json.loads(f.read_text())["senders"].split(","))
        if len(nodes) == 2:
            found.append((W1R.name, tag, nodes, heard(W1R, 6 - sum(nodes), tag)))
    found += [(V1B.name, tag, (1, 2, 3), sent) for tag, sent in on_air(V1B).items()
              if tag.split("_")[1][0] in "PA" and tag.split("_")[1] not in ("P12", "P13")]
    out, sims = [], {}
    for name, tag, nodes, sent in found:
        session = HW / "channel24" / name
        w, lost, total = [], 0, 0
        for n in nodes:
            tx = json.loads((session / f"node{n}" / f"tx_node{n}_{tag}.json").read_text())
            mine = [(t, q) for t, m, q in sent if m == n]
            q = np.array([q for _t, q in mine])
            t = np.array([t for t, _q in mine])
            w.append(waits((t - t[0]) / 1e6, offered(tx)[q]))
            for r in nodes:
                if r != n:
                    lost += tx["sent"] - len(vd._rx(session, r, tag)[f"10.0.0.{n}"]["seqs"])
                    total += tx["sent"]
        fps, frame = float(tx["rate"]), tx["bytes"] + vd.UDP_TO_FRAME
        both = np.concatenate(w)
        row = {"session": name, "window": tag, "boards": "".join(map(str, nodes)),
               "loss": round(lost / total, 5), "hw_wait_ms": round(float(both.mean()), 3),
               "hw_long": round(float((both > LONG_WAIT_MS).mean()), 4)}
        for o in OTHERS:
            key = (nodes, fps, frame, o)
            if key not in sims:
                air = uc.airtime_s(phy.DSSS_1M, frame)
                rules, rates = station_rules(nodes, new, fps, air, o)
                tr: list[tuple[int, float, float, bool]] = []
                dm.run(rules, fps, air, slot_s=mc.SLOT, delta_s=10e-6, rates=rates,
                       sim_time_s=200.0, tie_collides=True, trace=tr)
                y = [np.array([1e3 * (s - a) for k, a, s, _l in tr if k == i])
                     for i in range(len(nodes))]
                z = np.concatenate([v - np.quantile(v, 0.03) for v in y])
                sims[key] = (float(z.mean()), float((z > LONG_WAIT_MS).mean()))
            row |= {f"sim_wait_ms_o{100 * o:g}": round(sims[key][0], 3),
                    f"sim_long_o{100 * o:g}": round(sims[key][1], 4)}
        out.append(row)
    return out


def _write(rows: list[dict[str, Any]], name: str, rules: dict[str, dm.StationRule]) -> None:
    buf = io.StringIO()
    inputs = {k: [round(x, 4) for x in v] for k, v in (
        ("pi4_post", rules["pi4"].p_post), ("pi4_post_second", rules["pi4"].p_post_second or ()))}
    head = {**provenance.env_block(), "run": name, **inputs, "config_hash": provenance.config_hash(
        {"others": OTHERS, "deltas": DELTAS_US, "frames": TARGET_FRAMES, "inputs": inputs})}
    for k, v in head.items():
        buf.write(f"# {k}={v}\n")
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    (RAW / f"{name}.csv").write_text(buf.getvalue())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    new = post_rule()
    _write(waiting(new), "w1r_pairs_waiting", new)
    _write(collisions(new, a.workers), "w1r_pairs_collisions", new)


if __name__ == "__main__":
    main()
