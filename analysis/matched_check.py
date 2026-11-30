#!/usr/bin/env python3
"""The desk check of the hardware-matched model (docs/reports/2026-11-29_matched_model/): its two
closed forms against the per-station event simulation (`authbc.sim.dcf_matched`), under both
readings of the busy-medium rule. Not a validation: no hardware loss enters. The only measured
inputs are C1's calibration shapes (`results/raw/c1_c1_2026-11-27.csv`).

* **H-post:** a frame that finds the medium busy draws uniformly over the radio's measured window;
  the mass at zero applies only after its own frame.
* **H-all:** it draws from the measured shape, the mass at zero included.
* **standard:** rule set A, the reference (uniform over 32, DIFS for every radio).
* **H-post early, H-all early:** the same draws with the early countdown, a counter also
  decremented at the DIFS boundary (Mohamed's amendment (b), 2026-11-30).

**Development evidence, not validation** (Mohamed, 2026-11-30): these cells were used to find the
fix. The fixed form's registered test on new cells is U-M1 (`analysis/um1.py`).

Writes, all with one config hash:
* `matched_check.csv`: every cell, model against simulation, with the mean-only form and the
  simulated tie loss split by where the counters were drawn;
* `matched_delta15.csv`: the few-station cells again with a 15 µs detection window;
* `matched_fs_gap.csv`: the tie per count against the finite-station form at U-FS's cells;
* `matched_crosscheck.csv`: one cell recomputed by hand, and simulated on fresh seeds.

    python analysis/matched_check.py
"""

from __future__ import annotations

import csv
import functools
import io
import statistics as st
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from authbc.bench import provenance  # noqa: E402
from authbc.models import finite_station as fs  # noqa: E402
from authbc.models import matched_station as ms  # noqa: E402
from authbc.models import periodic_capacity as pc  # noqa: E402
from authbc.models import phy  # noqa: E402
from authbc.models import unified_capacity as uc  # noqa: E402
from authbc.sim import dcf_matched as dm  # noqa: E402

RAW = REPO / "results" / "raw"
SLOT, DELTA, DELTA_WIDE = 20e-6, 4e-6, 15e-6  # C1's lattice; ns-3's window; a wider one (C2)
TF = uc.airtime_s(phy.DSSS_1M, 173)  # the 145 B UDP frame, as in V1a and W1r
SEEDS = range(1, 61)  # 30 left the low-loss cells ±15 % (0.140 vs 0.171 % by seed half)
FRESH_SEEDS = range(61, 121)
SIM_S = 120.0
HYPS = ("standard", "H-post", "H-all", "H-post early", "H-all early")


@functools.cache
def c1_shapes() -> dict[str, tuple[float, int, float]]:
    """Per radio type: (share sent with no backoff, W − 1, fixed wait in s), the medians over C1's
    saturated windows (Q)."""
    rows = [
        r
        for r in csv.DictReader(
            ln for ln in (RAW / "c1_c1_2026-11-27.csv").open() if not ln.startswith("#")
        )
        if "_Q" in r["window"]
    ]
    out = {}
    for name, senders in (("pi4", ("1", "2")), ("pi3", ("3",))):
        mine = [r for r in rows if r["sender"] in senders]
        out[name] = (
            st.median(float(r["share_k0"]) for r in mine),
            round(st.median(int(r["w_minus_1"]) for r in mine)),
            st.median(float(r["gap_floor_us"]) for r in mine) * 1e-6,
        )
    return out


def observed(raw: tuple[float, ...], early: bool) -> tuple[float, ...]:
    """The slot a raw counter starts in: itself (legacy), or max(c − 1, 0) under the early
    countdown, which merges raw 0 and 1 into slot 0."""
    return (raw[0] + raw[1], *raw[2:]) if early and len(raw) > 1 else raw


def raised(shape: tuple[float, ...]) -> tuple[float, ...]:
    """Under the early countdown, the raw counter whose observed slots are `shape`: shifted up by
    one (C1's shapes are observed slots after the radio's own frame)."""
    return (0.0, *shape)


def radios(hyp: str) -> dict[str, tuple[ms.Radio, dm.StationRule]]:
    """The closed form's radio and the simulation's rule, per type, under a reading: the draw
    (H-post: uniform over the measured window; H-all: C1's shape) and the countdown ("early":
    decremented at the DIFS boundary, Mohamed's amendment (b), 2026-11-30). The window keeps C1's
    observed range: uniform over 0 … W − 1 (legacy) or 0 … W (early). The simulation draws raw
    counters; the model takes the observed slots."""
    out = {}
    early = hyp.endswith("early")
    for name, (q0, w1, d) in c1_shapes().items():
        shape = ms.zero_mass(q0, w1)
        if hyp == "standard":
            defer, post, d = ms.uniform(32), ms.uniform(32), 50e-6
        elif hyp.startswith("H-post"):
            defer = ms.uniform(w1 + 2) if early else ms.uniform(w1 + 1)
            post = raised(shape) if early else shape
        else:
            defer = post = raised(shape) if early else shape
        out[name] = (
            ms.Radio(name, d, observed(defer, early), early_countdown=early),
            dm.StationRule(d, defer, post, early_countdown=early),
        )
    return out


FEW = [  # (label, radio types, frames/s per station)
    *[("trio pi4 pi4 pi3", ("pi4", "pi4", "pi3"), f) for f in (52.0, 70.0, 87.0)],
    *[(f"{n} x pi4", ("pi4",) * n, round(u / (n * TF), 1)) for n in (3, 4, 5) for u in (0.3, 0.5)],
]
MANY = [
    (f"{n} x pi4", ("pi4",) * n, round(u / (n * TF), 2)) for n in (10, 20, 30) for u in (0.3, 0.5)
]
CROSS = ("few", "3 x pi4", ("pi4",) * 3, round(0.5 / (3 * TF), 1), "H-all")


def _sim(job: tuple[str, tuple[str, ...], float, float, int]) -> tuple[int, int, int, int]:
    hyp, types, f, delta, seed = job
    rules = [radios(hyp)[t][1] for t in types]
    r = dm.run(rules, f, TF, slot_s=SLOT, delta_s=delta, seed=seed, sim_time_s=SIM_S)
    return r.frames, r.lost, r.tie_same, r.tie_other


def mean_only_radio(r: ms.Radio, k_max: int = 600) -> ms.Radio:
    """The same radio with its draw replaced by a geometric one of equal mean: Calì, Conti and
    Gregori's p-persistent backoff (IEEE JSAC 18(9), 2000), the model in which only the mean of
    the backoff matters (as Kumar et al. 2007 show for the saturated fixed point)."""
    ratio = r.mean_slots / (1 + r.mean_slots)
    raw = [(1 - ratio) * ratio**k for k in range(k_max)]
    tot = sum(raw)
    return ms.Radio(r.name, r.d_s, tuple(q / tot for q in raw), early_countdown=r.early_countdown)


def _model(kind: str, stations: list[ms.Radio], f: float, delta: float) -> float:
    n = len(stations)
    if kind == "few":
        return ms.mean_loss_few(stations, f, TF, SLOT, delta)
    kr = lambda rho: pc.r_bb(n - 1, rho)  # noqa: E731
    return ms.loss_many((n - 1) * f, TF, {stations[0]: 1.0}, stations[0], SLOT, delta, k_ratio=kr)


Case = tuple[str, str, tuple[str, ...], float, str]


def check(cases: list[Case], delta: float, seeds: range = SEEDS) -> list[dict[str, object]]:
    jobs = [(hyp, types, f, delta, s) for _k, _l, types, f, hyp in cases for s in seeds]
    with ProcessPoolExecutor(6) as ex:
        res = list(ex.map(_sim, jobs, chunksize=6))
    rows, at = [], 0
    for kind, label, types, f, hyp in cases:
        mine = res[at : at + len(seeds)]
        at += len(seeds)
        losses = [m[1] / m[0] for m in mine]
        frames_all = sum(m[0] for m in mine)
        stations = [radios(hyp)[t][0] for t in types]
        model = _model(kind, stations, f, delta)
        mean_only = _model(kind, [mean_only_radio(r) for r in stations], f, delta)
        sim = st.mean(losses)
        rows.append(
            {
                "form": kind,
                "case": label,
                "hypothesis": hyp,
                "n": len(types),
                "fps": f,
                "occupancy": round(len(types) * f * TF, 3),
                "model": model,
                "sim": sim,
                "sim_se": st.stdev(losses) / len(losses) ** 0.5,
                "sim_min": min(losses),
                "sim_max": max(losses),
                "model_over_sim": model / sim,
                "mean_only": mean_only,
                "mean_only_over_sim": mean_only / sim,
                "sim_tie_same": sum(m[2] for m in mine) / frames_all,
                "sim_tie_other": sum(m[3] for m in mine) / frames_all,
            }
        )
    return rows


def all_cases(
    groups: tuple[tuple[str, list[tuple[str, tuple[str, ...], float]]], ...],
) -> list[Case]:
    return [
        (kind, label, types, f, hyp)
        for kind, group in groups
        for label, types, f in group
        for hyp in HYPS
    ]


def fs_gap() -> list[dict[str, object]]:
    """At U-FS's twelve cells, standard inputs: the tie per count of this form against the
    finite-station form's (the gap Mohamed chose to report, 2026-11-29), the losses, and both
    against U-FS's ns-3 losses (seen data: a comparison, not a test)."""
    from ufs import CELLS  # analysis/ufs.py: the registered cells

    ns3 = {
        r["cell"]: float(r["ns3_loss"])
        for r in csv.DictReader(
            ln for ln in (RAW / "ufs_scored.csv").open() if not ln.startswith("#")
        )
    }
    rows = []
    for c in CELLS:
        acc, n_nodes, f, tf = c.access, c.n_nodes, c.fps, c.tf_s
        p = fs.loss(n_nodes, f, tf, acc)
        n, m = n_nodes - 1, n_nodes - 2
        nu = n * f
        share = m / n
        a = share * nu * (tf - acc.delta_s) * (1 - p / 2)
        g, e = share * nu * acc.difs_s, share * nu * acc.slot_s * (acc.w - 1) / 2
        pi = min(1.0, a * (1 + g + 2 * e) / (1 - g - a) / m)
        r = ms.standard(acc)
        matched = ms.loss_few([r] * n_nodes, 0, f, tf, acc.slot_s, acc.delta_s)
        rows.append(
            {
                "cell": c.name,
                "standard": c.standard,
                "w": acc.w,
                "m": m,
                "pi": pi,
                "tie_gap": ms.tie_per_count_gap_from_fs(m, pi, acc.w),
                "fs_loss": p,
                "matched_loss": matched,
                "loss_gap": matched / p - 1,
                "ns3_loss": ns3[c.name],
                "fs_err": p / ns3[c.name] - 1,
                "matched_err": matched / ns3[c.name] - 1,
            }
        )
    return rows


def by_hand(f: float, delta: float) -> dict[str, float]:
    """Three identical Pi 4s under H-all, written out without the module's code: one bystander,
    so every co-waiter drew in the same busy period, and equal waits give κ(k) = p(k)."""
    q0, w1, d = c1_shapes()["pi4"]
    p = [q0] + [(1 - q0) / w1] * w1
    mean, sum_sq = sum(k * x for k, x in enumerate(p)), sum(x * x for x in p)
    n = 2
    nu = n * f
    loss = new = 0.0
    tie = gap = det = 0.0
    for _ in range(500):
        a = nu * (TF - delta) * (1 - loss / 2)
        g, e = nu * d, nu * SLOT * mean
        a1, g1, e1 = a / 2, g / 2, e / 2
        pi = a1 * (1 + g1 + 2 * e1) / (1 - g1 - a1)
        tie = a * pi * sum_sq
        gap = g * ((a / n) * q0 + f * d) + a * q0 * f * d
        det = 2 * delta * nu * (1 + a)
        new = tie + gap + det
        if abs(new - loss) < 1e-15:
            break
        loss = 0.5 * (loss + new)
    return {"loss": new, "tie": tie, "gap": gap, "detection_window": det}


def crosscheck() -> list[dict[str, object]]:
    kind, label, types, f, hyp = CROSS
    hand = by_hand(f, DELTA)
    fresh = check([CROSS], DELTA, FRESH_SEEDS)[0]
    module = _model(kind, [radios(hyp)[t][0] for t in types], f, DELTA)
    return [
        {
            "case": label,
            "hypothesis": hyp,
            "fps": f,
            "hand_loss": hand["loss"],
            "hand_tie": hand["tie"],
            "hand_gap": hand["gap"],
            "hand_detection_window": hand["detection_window"],
            "module_loss": module,
            "fresh_seeds": f"{FRESH_SEEDS.start}-{FRESH_SEEDS.stop - 1}",
            "fresh_sim": fresh["sim"],
            "fresh_sim_se": fresh["sim_se"],
        }
    ]


def _write(path: Path, rows: list[dict[str, object]], run: str) -> None:
    buf = io.StringIO()
    config = {
        "few": FEW,
        "many": MANY,
        "seeds": list(SEEDS),
        "fresh_seeds": list(FRESH_SEEDS),
        "sim_s": SIM_S,
        "slot": SLOT,
        "delta": DELTA,
        "delta_wide": DELTA_WIDE,
        "tf": TF,
        "c1": c1_shapes(),
    }
    for k, v in {
        **provenance.env_block(),
        "run": run,
        "seeds": len(SEEDS),
        "sim_s": SIM_S,
        "c1": str(c1_shapes()),
        "config_hash": provenance.config_hash(config),
    }.items():
        buf.write(f"# {k}={v}\n")
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    path.write_text(buf.getvalue())


def _show(rows: list[dict[str, object]]) -> None:
    for r in rows:
        head = f"{r['form']:4s} {r['case']:16s} {r['hypothesis']:8s} f {r['fps']:6}"
        print(
            f"{head} u {r['occupancy']:.2f}"
            f"  model {100 * float(str(r['model'])):.3f} %  sim {100 * float(str(r['sim'])):.3f}"
            f" ± {100 * float(str(r['sim_se'])):.3f} %  ratio {float(str(r['model_over_sim'])):.2f}"
        )


def main() -> None:
    _write(RAW / "matched_fs_gap.csv", fs_gap(), "matched_fs_gap")
    cross = crosscheck()
    _write(RAW / "matched_crosscheck.csv", cross, "matched_crosscheck")
    print(cross[0])
    wide = check(all_cases((("few", FEW),)), DELTA_WIDE)
    _write(RAW / "matched_delta15.csv", wide, "matched_delta15")
    rows = check(all_cases((("few", FEW), ("many", MANY))), DELTA)
    _write(RAW / "matched_check.csv", rows, "matched_check")
    _show(rows)
    print("-- detection window 15 us --")
    _show(wide)


if __name__ == "__main__":
    main()
