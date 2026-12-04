#!/usr/bin/env python3
"""C2 as calibration (Mohamed, 2026-12-04, after C2 scored "none fits"; plan:
docs/revision/2026-12-04_v1b_and_sweep_plan.md §1). Like C1, the numbers set here are inputs and
score nothing they were measured from.

From C2's session, per radio type:
* **d_rx**, the wait after *another* station's frame: the 0.5th percentile of the gaps from the end
  of one sender's frame to the next start by a different sender (TSFT, all trio windows), rounded
  to the µs. After its own frame the wait stays C1's d.
* **the deferral draw:** the share q0 of fresh deferred frames in slot 0 counted from d_rx, pooled
  over both loads. The Pi 4s' draw is uniform over W_defer slots, W_defer the first slot past which
  the fresh histogram (from d_rx) holds under a tenth of its mean over the slots before; the Pi 3's
  is q0 at zero and the rest uniform over C1's W − 1. The Pi 4s' q0 is reported beside 1/W_defer.
* **the countdown:** legacy (the Pi 4s' frozen frames in slot 0 from d_rx are reported).

    python analysis/c2_calibrate.py SESSION   -> results/raw/c2_calibration.csv
"""
from __future__ import annotations

import csv
import gzip
import io
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "src"), str(REPO / "analysis")]

import c2_frames as cf  # noqa: E402
import c2_score as cs  # noqa: E402
import matched_check as mc  # noqa: E402

from authbc.models import matched_station as ms  # noqa: E402
from authbc.sim import dcf_matched as dm  # noqa: E402

OUT = REPO / "results" / "raw" / "c2_calibration.csv"
GAP_Q = 0.005
GAP_MAX_US = 400.0
TAIL_FRACTION = 0.1


def gaps_after_other(session: Path) -> dict[str, list[float]]:
    """Gaps (µs) from one sender's frame end to the next start by another, by the later's type."""
    import s0  # noqa: PLC0415

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for n in (1, 2, 3):
            shutil.copytree(session / f"node{n}", work / f"node{n}")
        (work / "sniffer").mkdir()
        gz = sorted((session / "sniffer").glob("sniff_*.pcap.gz"))
        raw = sorted((session / "sniffer").glob("sniff_*.pcap"))
        if raw:
            shutil.copy(raw[0], work / "sniffer" / raw[0].name)
        else:
            with gzip.open(gz[0]) as src, (work / "sniffer" / "sniff_c2.pcap").open("wb") as dst:
                shutil.copyfileobj(src, dst)
        frames = s0.sniffer_frames(work)
        for f, t in zip(frames, s0.unwrap_tsft([f.tsft_us or 0 for f in frames]), strict=True):
            f.tsft_us = t
        spans = s0.window_spans(work)
    out: dict[str, list[float]] = {"pi4": [], "pi3": []}
    for tag, span in spans.items():
        if "_ABC_" not in tag:
            continue
        got = sorted((float(f.tsft_us), n) for n in (1, 2, 3) for f in s0.in_window(frames, span, n)
                     if f.tsft_us is not None)
        for (t0, a), (t1, b) in zip(got, got[1:], strict=False):
            g = t1 - t0 - cf.AIRTIME_US
            if a != b and 0 <= g < GAP_MAX_US:
                out[cf.NODE_TYPE[b]].append(g)
    return out


def quantile(v: list[float], q: float) -> float:
    s = sorted(v)
    return s[min(len(s) - 1, int(q * len(s)))]


def calibrate(obs: cs.Obs, d_rx_us: dict[str, float]) -> dict[str, dict[str, float]]:
    """The calibrated deferral rule per type from the pooled observed histograms."""
    c1 = mc.c1_shapes()
    out: dict[str, dict[str, float]] = {}
    for typ in ("pi4", "pi3"):
        d_us = cf.WAIT_US[typ]
        shift = round((d_rx_us[typ] - d_us) / cf.SLOT_US)
        fresh: dict[int, int] = {}
        frozen: dict[int, int] = {}
        for hists in obs.values():
            for kind, acc in (("defer_fresh", fresh), ("defer_frozen", frozen)):
                for s, c in hists.get((typ, kind), {}).items():
                    acc[s - shift] = acc.get(s - shift, 0) + c
        n_fresh, n_frozen = sum(fresh.values()), sum(frozen.values())
        q0 = fresh.get(0, 0) / n_fresh
        w = 1
        while True:
            mean = sum(fresh.get(s, 0) for s in range(w)) / w
            if fresh.get(w, 0) < TAIL_FRACTION * mean:
                break
            w += 1
        out[typ] = {"d_us": d_us, "d_rx_us": d_rx_us[typ], "slot_shift": shift,
                    "fresh_frames": n_fresh, "frozen_frames": n_frozen, "q0_fresh": round(q0, 4),
                    "w_defer": w, "fresh_within_w": round(sum(fresh.get(s, 0) for s in range(w))
                                                          / n_fresh, 4),
                    "frozen_slot0": round(frozen.get(0, 0) / n_frozen, 4),
                    "c1_q0": c1[typ][0], "c1_w_minus_1": c1[typ][1]}
    return out


def rules(cal: dict[str, dict[str, float]]) -> dict[str, dm.StationRule]:
    """The calibrated simulation rule per type: C1's post-transmission draw and wait; C2's wait
    after a received frame and deferral draw; the legacy countdown."""
    out = {}
    for typ, c in cal.items():
        post = ms.zero_mass(c["c1_q0"], int(c["c1_w_minus_1"]))
        if typ == "pi4":
            defer = ms.uniform(int(c["w_defer"]))
        else:
            defer = ms.zero_mass(c["q0_fresh"], int(c["c1_w_minus_1"]))
        out[typ] = dm.StationRule(c["d_us"] * 1e-6, defer, post, early_countdown=False,
                                  d_rx_s=c["d_rx_us"] * 1e-6)
    return out


def read(path: Path = OUT) -> dict[str, dict[str, float]]:
    with path.open() as fh:
        rows = list(csv.DictReader(line for line in fh if not line.startswith("#")))
    return {r["type"]: {k: float(v) for k, v in r.items() if k != "type"} for r in rows}


def main() -> None:
    session = Path(sys.argv[1])
    gaps = gaps_after_other(session)
    d_rx = {t: float(round(quantile(g, GAP_Q))) for t, g in gaps.items()}
    obs = cs.read_observed(REPO / "results" / "raw" / f"c2_{session.name}.csv")
    cal = calibrate(obs, d_rx)
    buf = io.StringIO()
    buf.write(f"# run=c2_calibration\n# session={session.name}\n# gap_quantile={GAP_Q}\n"
              f"# tail_fraction={TAIL_FRACTION}\n")
    w = csv.DictWriter(buf, fieldnames=["type", *next(iter(cal.values()))], lineterminator="\n")
    w.writeheader()
    for typ, c in cal.items():
        w.writerow({"type": typ, **c})
    OUT.write_text(buf.getvalue())
    print(buf.getvalue())


if __name__ == "__main__":
    main()
