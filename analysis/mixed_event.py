#!/usr/bin/env python3
"""Rule set A with a rate and an airtime per station: the event simulator of
`analysis/closed_form_model.simulate` (Mohamed's), extended for the mixed swarm (work package B,
`docs/prompts/MODEL_IMPROVEMENTS_PROMPT.md` §3). Development evidence only, never scored.

The loop is the original's, with two changes and nothing else:
* each arrival carries its station's class, so a sent group's busy period ends at its first start
  (plus δ if more than one started) plus the LONGEST airtime in the group;
* losses are counted per class.
With one class it makes the same draws in the same order and returns the original's loss
(tests/test_mixed_capacity.py).

    python analysis/mixed_event.py     -> the 8 cells: root, law and simulated crossing
"""
from __future__ import annotations

import math
import random
import sys
from collections.abc import Sequence
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))


def simulate(counts: Sequence[int], fps: Sequence[float], tfs: Sequence[float], *, w: int,
             delta: float, slot: float, difs: float, dur: float = 20.0,
             seed: int = 0) -> tuple[list[int], list[int]]:
    """(sent, lost) per class; the arrivals are drawn class by class, station by station, as the
    original draws them station by station."""
    rnd, arr = random.Random(seed), []
    for k, (n, f) in enumerate(zip(counts, fps, strict=True)):
        per = 1.0 / f
        for _ in range(n):
            j = 0
            while j * per < dur:
                arr.append((j * per + rnd.random() * per, k))
                j += 1
    arr.sort()
    na, ia = len(arr), 0
    sent, lost = [0] * len(counts), [0] * len(counts)
    t_idle, backlog = -1.0, []                    # backlog: (counter, class)
    while ia < na or backlog:
        t0 = t_idle + difs
        tb = t0 + min(c for c, _ in backlog) * slot if backlog else float("inf")
        ta = arr[ia][0] if ia < na else float("inf")
        if ta < tb and ta < t0:
            backlog.append((0, arr[ia][1]))
            ia += 1
            continue
        ts = min(ta, tb)
        n_sl = int(math.floor((ts - t0) / slot + 1e-9)) if ts >= t0 else 0
        lim, group, rest = ts + delta + 1e-12, [], []
        for c, k in backlog:
            if t0 + c * slot <= lim:
                group.append(k)
            else:
                rest.append((c - n_sl, k))
        while ia < na and arr[ia][0] <= ts + delta:
            group.append(arr[ia][1])
            ia += 1
        for k in group:
            sent[k] += 1
            if len(group) > 1:
                lost[k] += 1
        end = (ts + delta if len(group) > 1 else ts) + max(tfs[k] for k in group)
        while ia < na and arr[ia][0] < end:
            rest.append((rnd.randrange(w), arr[ia][1]))
            ia += 1
        backlog, t_idle = rest, end
    return sent, lost


def split(n: int, share_heavy: float) -> tuple[int, int]:
    """(heavy, light) station counts at N, the heavy count rounded (as the ns-3 driver does)."""
    nh = int(round(share_heavy * n))
    return nh, n - nh


def crossing(share_heavy: float, fps: Sequence[float], tfs: Sequence[float], eps: float, *,
             w: int, delta: float, slot: float, difs: float, centre: float,
             seeds: int = 10) -> float:
    """The total-loss crossing of ε, interpolated on N around `centre` (a grid of ±25 %)."""
    ns = sorted({max(2, int(round(centre * k))) for k in (0.75, 0.85, 0.95, 1.05, 1.15, 1.25)})
    tot = []
    for n in ns:
        s = lo = 0
        for sd in range(seeds):
            se, lt = simulate(split(n, share_heavy), fps, tfs, w=w, delta=delta, slot=slot,
                              difs=difs, seed=sd)
            s, lo = s + sum(se), lo + sum(lt)
        tot.append(lo / s)
    for i in range(len(ns) - 1):
        if tot[i] <= eps <= tot[i + 1]:
            return ns[i] + (eps - tot[i]) / (tot[i + 1] - tot[i]) * (ns[i + 1] - ns[i])
    raise RuntimeError(f"ε not bracketed on {ns}: {tot}")


def main() -> None:
    sys.path.insert(0, str(REPO / "analysis"))
    import umix  # noqa: PLC0415

    for c in umix.cells():
        acc = c.acc
        x = crossing(c.share_heavy, (c.heavy_fps, c.light_fps), (c.heavy_tf, c.light_tf), c.eps,
                     w=acc.w, delta=acc.delta_s, slot=acc.slot_s, difs=acc.difs_s,
                     centre=c.root())
        print(f"{c.name}: root {c.root():.2f}  law {c.law():.2f}  rule A sim {x:.2f} "
              f"({100 * (c.root() / x - 1):+.2f} %)", flush=True)


if __name__ == "__main__":
    main()
