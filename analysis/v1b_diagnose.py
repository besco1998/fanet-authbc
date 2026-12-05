#!/usr/bin/env python3
"""Why the calibrated simulation's loss is above the hardware's in HS1 (V1b's outcome,
predictions/V1b.md; Mohamed, 2026-12-05: "deeply investigate the simulation"). A diagnosis, not a
registration: it scores nothing, and whatever it suggests must be registered and run on a new
session before it is a result. Report: docs/revision/2026-12-05_v1b_sweep_diagnosis.md.

The receivers keep every sequence number they received, so each trio frame's outcome is known at
both of the other boards. In a collision of s and t the board t loses s's frame (it is sending:
half-duplex); the third board u loses it too unless it decodes it (capture). So, per frame:
* lost at **both** receivers: a collision the third board did not decode;
* lost at **one**: a collision the third board decoded, or plain link loss (b per receiver);
* the **collision rate** C = P(lost at ≥ 1) − 2b, which is what the simulation's loss counts
  (`dcf_matched`: overlapping frames are lost at every receiver);
* the **capture share** κ = (P(lost at exactly one) − 2b) / C: the share of collided frames that
  the third board still received. With every collision a pair and the third board always decoding
  exactly one of the two, κ = 1/2, the measured pair loss is b + C(1 − κ/2), and the three
  per-receiver sums of pair losses are equal (`receiver_sums`).
* the **pairwise** rates C_12, C_13, C_23 from the three senders' collision rates.

    python analysis/v1b_diagnose.py   -> results/raw/v1b_diagnosis.csv
"""
from __future__ import annotations

import ast
import csv
import io
import json
import statistics as st
import sys
from collections.abc import Iterable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "src"), str(REPO / "analysis")]

import c2_calibrate as cc  # noqa: E402
import dsss_three as w1d  # noqa: E402
import matched_check as mc  # noqa: E402
import v1b  # noqa: E402

from authbc.bench import provenance  # noqa: E402
from authbc.models import phy  # noqa: E402
from authbc.models import unified_capacity as uc  # noqa: E402
from authbc.sim import dcf_matched as dm  # noqa: E402

SESSIONS = ("v1a_2026-11-28", "c2_2026-12-04", "v1b_2026-12-04")
TRIO = (1, 2, 3)
UDP_TO_FRAME = 28          # the 145 B UDP payload is the 173 B frame of the predictions
DELTAS_US = (4.0, 4.1, 8.0, 10.0, 12.0)
SEEDS = range(1, 11)
SIM_S = 120.0
OUT = REPO / "results" / "raw" / "v1b_diagnosis.csv"


@dataclass
class Tally:
    """Per sender: frames sent, frames lost at exactly k receivers, and losses per (s, r)."""
    sent: dict[int, int] = field(default_factory=dict)
    lost_at: dict[tuple[int, int], int] = field(default_factory=dict)   # (s, k) -> frames
    pair: dict[tuple[int, int], int] = field(default_factory=dict)      # (s, r) -> frames

    def add(self, s: int, sent: int, received: dict[int, set[int]]) -> None:
        """received: {receiver: the seqs of s it received}, for both receivers."""
        self.sent[s] = self.sent.get(s, 0) + sent
        for r, got in received.items():
            self.pair[(s, r)] = self.pair.get((s, r), 0) + sum(q not in got for q in range(sent))
        for q in range(sent):
            k = sum(q not in got for got in received.values())
            if k:
                self.lost_at[(s, k)] = self.lost_at.get((s, k), 0) + 1


def decompose(t: Tally, b: float) -> dict[str, float]:
    """C, κ, the pair loss less b, the pairwise collision rates and the receiver sums."""
    n = sum(t.sent.values())
    one = sum(v for (_s, k), v in t.lost_at.items() if k == 1) / n
    both = sum(v for (_s, k), v in t.lost_at.items() if k == 2) / n
    c = one + both - 2 * b
    cs = {s: sum(v for (x, _k), v in t.lost_at.items() if x == s) / t.sent[s] - 2 * b
          for s in TRIO}
    loss = {p: v / t.sent[p[0]] - b for p, v in t.pair.items()}
    return {"hw_C": c, "kappa": (one - 2 * b) / c if c > 0 else float("nan"),
            "pair_loss": (one + 2 * both) / 2 - b,
            "C12": (cs[1] + cs[2] - cs[3]) / 2, "C13": (cs[1] + cs[3] - cs[2]) / 2,
            "C23": (cs[2] + cs[3] - cs[1]) / 2,
            **{f"sum_rx{r}": sum(v for (s, x), v in loss.items() if x == r) for r in TRIO}}


def _rx(session: Path, node: int, tag: str) -> dict[str, Any]:
    d = json.loads((session / f"node{node}" / f"rx_node{node}_{tag}.json").read_text())["by_source"]
    return ast.literal_eval(d) if isinstance(d, str) else d


def _tx(session: Path, node: int, tag: str) -> dict[str, Any]:
    return json.loads((session / f"node{node}" / f"tx_node{node}_{tag}.json").read_text())


def tallies(session: Path) -> tuple[float, dict[tuple[str, float], tuple[Tally, int]]]:
    """The session's background b and, per (label, rate), the usable trio windows' tally and the
    UDP payload."""
    rows = w1d.window_rows(session)
    b = st.mean(r["loss"] for r in rows if w1d.CONTROL.fullmatch(r["label"]) and r["power_ok"])
    out: dict[tuple[str, float], tuple[Tally, int]] = {}
    for r in rows:
        if r["senders"] != "1,2,3" or not r.get("usable"):
            continue
        tag = r["window"]
        rx = {n: _rx(session, n, tag) for n in TRIO}
        t, payload = out.get((r["label"], r["rate_fps"]), (Tally(), 0))
        for s in TRIO:
            tx = _tx(session, s, tag)
            got = {n: set(rx[n].get(f"10.0.0.{s}", {}).get("seqs", [])) for n in TRIO if n != s}
            t.add(s, tx["sent"], got)
            payload = tx["bytes"]
        out[(r["label"], r["rate_fps"])] = (t, payload)
    return b, out


def _sim(job: tuple[float, float, int, int]) -> tuple[int, int, int]:
    delta_us, fps, frame, seed = job
    cal = cc.rules(cc.read())
    r = dm.run([cal[t] for t in v1b.TYPES], fps, uc.airtime_s(phy.DSSS_1M, frame),
               slot_s=mc.SLOT, delta_s=delta_us * 1e-6, seed=seed, sim_time_s=SIM_S)
    return r.lost, r.frames, seed


def simulated(points: Iterable[tuple[float, int]], workers: int = 4
              ) -> dict[tuple[float, float, int], float]:
    """{(δ µs, fps, frame): the simulation's loss (= its collision rate), pooled over SEEDS}."""
    pts = sorted(set(points))
    jobs = [(d, f, fr, s) for d in DELTAS_US for f, fr in pts for s in SEEDS]
    with ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(_sim, jobs, chunksize=4))
    acc: dict[tuple[float, float, int], list[int]] = {}
    for (d, f, fr, _s), (lost, frames, _seed) in zip(jobs, res, strict=True):
        a = acc.setdefault((d, f, fr), [0, 0])
        a[0] += lost
        a[1] += frames
    return {k: v[0] / v[1] for k, v in acc.items()}


def rows() -> list[dict[str, Any]]:
    found = []
    for name in SESSIONS:
        b, tal = tallies(REPO / "results" / "hw" / "channel24" / name)
        for (label, fps), (t, payload) in tal.items():
            found.append((name, b, label, fps, payload + UDP_TO_FRAME, t))
    sims = simulated((fps, frame) for _n, _b, _l, fps, frame, _t in found)
    out = []
    for name, b, label, fps, frame, t in found:
        d = decompose(t, b)
        row: dict[str, Any] = {"session": name, "point": label, "fps_per_board": fps,
                               "frame": frame, "frames": sum(t.sent.values()), "b": round(b, 6)}
        row |= {k: round(v, 5) for k, v in d.items()}
        for delta in DELTAS_US:
            row[f"sim_C_d{delta:g}"] = round(sims[(delta, fps, frame)], 5)
        row["sim_over_hw_C_d4"] = round(row["sim_C_d4"] / d["hw_C"] - 1, 3)
        row["sim_over_pair_loss_d4"] = round(row["sim_C_d4"] / d["pair_loss"] - 1, 3)
        out.append(row)
    return out


def main() -> None:
    out = rows()
    buf = io.StringIO()
    head = {**provenance.env_block(), "run": "v1b_diagnosis",
            "config_hash": provenance.config_hash({"sessions": SESSIONS, "deltas": DELTAS_US,
                                                   "seeds": list(SEEDS), "sim_s": SIM_S})}
    for k, v in head.items():
        buf.write(f"# {k}={v}\n")
    w = csv.DictWriter(buf, fieldnames=list(out[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(out)
    OUT.write_text(buf.getvalue())
    print(buf.getvalue())


if __name__ == "__main__":
    main()
