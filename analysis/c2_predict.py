#!/usr/bin/env python3
"""C2's predictions and scoring rule, fixed before any C2 data exist (Mohamed's amendment (b),
2026-11-30; docs/revision/2026-11-30_c2_plan_draft.md). A draft for his approval: nothing here is
registered until he approves the session plan.

C2 must tell four readings of the radios' access rule apart: the draw (H-post: a frame that finds
the medium busy draws uniformly; H-all: it draws C1's shape) and the countdown (legacy, or early:
also decremented at the DIFS boundary). For each reading the event simulation
(`authbc.sim.dcf_matched`), fed only C1's calibration shapes, predicts two histograms per sender
type of the slot a frame starts in after the busy period before it, (start − end − d)/σ:

* **deferred, fresh:** frames that found the medium busy and had no counter running, sent in the
  first idle period after it (this tells the draw);
* **deferred, frozen:** the same frames when another start came first, at the idle period they are
  sent in (this tells the countdown: under the legacy countdown a counter that had been counting is
  never in slot 0; under the early one, a leftover of 1 starts there. A Pi 3 counter preempted
  during its longer wait keeps its value, so a few of its frozen frames are in slot 0 either way).

**The scoring rule:**
* **Bins:** slots 0 … S one by one, where S is the last slot that any reading predicts at 1 % or
  more; the rest in one tail bin. A predicted probability below `FLOOR` is raised to it and the
  bins renormalised (a reading that predicts a bin empty is not ruled out by one stray frame).
* **Choice:** the reading with the highest multinomial log-likelihood of the observed counts,
  summed over the histograms, is chosen if it beats the next by a likelihood ratio of at least
  `LR_MIN`.
* **Fit:** and if each Pi 4 histogram lies within its threshold of the reading's prediction in
  total-variation distance over coarse bins ({0}, {1}, 2–4, 5–9, 10–14, 15 and above). The
  threshold of a histogram is half the smallest coarse distance between two readings that it
  separates, a pair being separated when their distance exceeds three times the simulation's own
  noise (the distance between two halves of the seeds). Only the Pi 4 histograms are fit-checked:
  they separate the readings strongly, while the Pi 3's 43 µs longer wait blurs its own, which
  enter the likelihood only.
* Otherwise the outcome is "undecided" (no ratio of 100) or "none fits" (the closest is too far),
  reported as such.

    python analysis/c2_predict.py   -> results/raw/c2_predicted.csv
"""

from __future__ import annotations

import csv
import io
import math
import sys
from collections.abc import Mapping
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "src"), str(REPO / "analysis")]

import matched_check as mc  # noqa: E402

from authbc.bench import provenance  # noqa: E402
from authbc.sim import dcf_matched as dm  # noqa: E402

OUT = REPO / "results" / "raw" / "c2_predicted.csv"
READINGS = ("H-post", "H-all", "H-post early", "H-all early")
TYPES = ("pi4", "pi4", "pi3")  # W1s's 1 m triangle: pi-A, pi-B and the Pi 3
LOADS = (52.0, 87.0)  # frames/s per board: u ≈ 0.29 and 0.49
KINDS = ("defer_fresh", "defer_frozen")
SEEDS = range(1, 31)
SIM_S = 120.0
FLOOR = 1e-3
LR_MIN = 100.0
COARSE: list[tuple[int, int | None]] = [(0, 0), (1, 1), (2, 4), (5, 9), (10, 14), (15, None)]
FIT_TYPES = ("pi4",)

Hist = dict[int, float]
Key = tuple[str, str]  # (sender type, kind)


def _run(job: tuple[str, float, int]) -> dict[tuple[str, str, int], int]:
    reading, f, seed = job
    rules = [mc.radios(reading)[t][1] for t in TYPES]
    r = dm.run(rules, f, mc.TF, slot_s=mc.SLOT, delta_s=mc.DELTA, seed=seed, sim_time_s=SIM_S)
    out: dict[tuple[str, str, int], int] = {}
    for station, kind, slot, count in r.slots:
        if kind in KINDS:
            key = (TYPES[station], kind, slot)
            out[key] = out.get(key, 0) + count
    return out


def simulate(seeds: range = SEEDS) -> dict[tuple[float, str], dict[Key, dict[int, int]]]:
    """Counts per (load, reading) → (type, kind) → slot."""
    jobs = [(rd, f, s) for f in LOADS for rd in READINGS for s in seeds]
    with ProcessPoolExecutor(6) as ex:
        res = list(ex.map(_run, jobs, chunksize=4))
    out: dict[tuple[float, str], dict[Key, dict[int, int]]] = {}
    for (rd, f, _s), counts in zip(jobs, res, strict=True):
        cell = out.setdefault((f, rd), {})
        for (typ, kind, slot), c in counts.items():
            h = cell.setdefault((typ, kind), {})
            h[slot] = h.get(slot, 0) + c
    return out


def normalise(counts: Mapping[int, float]) -> Hist:
    tot = sum(counts.values())
    return {k: v / tot for k, v in counts.items()} if tot else {}


def bins(preds: list[Hist]) -> list[tuple[int, int | None]]:
    """Slots 0 … S one by one, S the last slot any prediction puts 1 % or more in; then a tail."""
    last = max((k for p in preds for k, v in p.items() if v >= 0.01), default=0)
    return [*((k, k) for k in range(last + 1)), (last + 1, None)]


def binned(h: Mapping[int, float], edges: list[tuple[int, int | None]]) -> list[float]:
    return [sum(v for k, v in h.items() if k >= lo and (hi is None or k <= hi)) for lo, hi in edges]


def floored(p: list[float]) -> list[float]:
    q = [max(x, FLOOR) for x in p]
    tot = sum(q)
    return [x / tot for x in q]


def tv(p: list[float], q: list[float]) -> float:
    return 0.5 * sum(abs(a - b) for a, b in zip(p, q, strict=True))


def thresholds(
    pred: Mapping[str, Mapping[Key, Hist]], noise: Mapping[Key, float]
) -> dict[Key, float]:
    """Per histogram: half the smallest distance between two readings it separates."""
    out = {}
    keys = {k for p in pred.values() for k in p}
    for key in keys:
        hs = {rd: binned(p[key], COARSE) for rd, p in pred.items() if key in p}
        names = sorted(hs)
        dists = [tv(hs[a], hs[b]) for i, a in enumerate(names) for b in names[i + 1 :]]
        apart = [d for d in dists if d > 3 * noise.get(key, 0.0)]
        out[key] = 0.5 * min(apart) if apart else 0.0
    return out


def score(
    observed: Mapping[Key, Mapping[int, int]],
    pred: Mapping[str, Mapping[Key, Hist]],
    thr: Mapping[Key, float],
) -> dict[str, object]:
    """The decision of the scoring rule for one load's observed counts."""
    ll = {rd: 0.0 for rd in pred}
    fit = {rd: True for rd in pred}
    for key, counts in observed.items():
        if not counts or not all(key in p for p in pred.values()):
            continue
        edges = bins([p[key] for p in pred.values()])
        n = binned({k: float(v) for k, v in counts.items()}, edges)
        tot = sum(n)
        for rd, p in pred.items():
            q = floored(binned(p[key], edges))
            ll[rd] += sum(c * math.log(x) for c, x in zip(n, q, strict=True))
            coarse = binned({k: v / tot for k, v in counts.items()}, COARSE)
            if key[0] in FIT_TYPES and tv(coarse, binned(p[key], COARSE)) > thr[key]:
                fit[rd] = False
    order = sorted(ll, key=lambda rd: -ll[rd])
    best, second = order[0], order[1]
    log_lr = ll[best] - ll[second]
    if log_lr < math.log(LR_MIN):
        verdict = "undecided"
    elif not fit[best]:
        verdict = "none fits"
    else:
        verdict = "chosen"
    return {
        "verdict": verdict,
        "best": best,
        "second": second,
        "log_lr": log_lr,
        "fits": [rd for rd in order if fit[rd]],
    }


def predictions(
    sim: dict[tuple[float, str], dict[Key, dict[int, int]]], f: float
) -> dict[str, dict[Key, Hist]]:
    return {rd: {k: normalise(h) for k, h in sim[(f, rd)].items()} for rd in READINGS}


def main() -> None:
    sim = simulate()
    first, second = simulate(range(1, 16)), simulate(range(16, 31))
    rows = []
    for f in LOADS:
        pred = predictions(sim, f)
        noise: dict[Key, float] = {}
        for rd in READINGS:
            for key in pred[rd]:
                a = normalise(first[(f, rd)].get(key, {}))
                b = normalise(second[(f, rd)].get(key, {}))
                noise[key] = max(noise.get(key, 0.0), tv(binned(a, COARSE), binned(b, COARSE)))
        thr = thresholds(pred, noise)
        for rd in READINGS:
            for (typ, kind), h in sorted(sim[(f, rd)].items()):
                for slot in sorted(h):
                    rows.append(
                        {
                            "fps": f,
                            "reading": rd,
                            "type": typ,
                            "kind": kind,
                            "slot": slot,
                            "frames": h[slot],
                            "prob": h[slot] / sum(h.values()),
                            "threshold": thr[(typ, kind)],
                            "noise": noise[(typ, kind)],
                        }
                    )
    buf = io.StringIO()
    config = {
        "types": TYPES,
        "loads": LOADS,
        "seeds": list(SEEDS),
        "sim_s": SIM_S,
        "slot": mc.SLOT,
        "delta": mc.DELTA,
        "tf": mc.TF,
        "c1": mc.c1_shapes(),
        "floor": FLOOR,
        "lr_min": LR_MIN,
        "coarse": COARSE,
        "fit_types": FIT_TYPES,
    }
    for k, v in {
        **provenance.env_block(),
        "run": "c2_predicted",
        "config_hash": provenance.config_hash(config),
    }.items():
        buf.write(f"# {k}={v}\n")
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    OUT.write_text(buf.getvalue())
    for f in LOADS:
        for rd in READINGS:
            for key in sorted(sim[(f, rd)]):
                share = normalise(sim[(f, rd)][key])
                print(
                    f"{f:5g} {rd:12s} {key[0]} {key[1]:13s} n {sum(sim[(f, rd)][key].values()):6d}"
                    f"  slot0 {100 * share.get(0, 0):5.1f} %  slot1 {100 * share.get(1, 0):5.1f} %"
                )


if __name__ == "__main__":
    main()
