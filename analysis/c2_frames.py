#!/usr/bin/env python3
"""C2 — the observed side: from a session's sniffer capture and the senders' logs to the slot
histograms that `c2_predict.score` decides on (predictions/C2.md; the plan approved by Mohamed on
2026-12-04, docs/revision/2026-11-30_c2_plan_draft.md, "How frames are classed").

**Clocks.** The senders log the wall-clock time before `sendto` (`bcast_tx.py --sendlog`); the
sniffer stamps each frame with its TSF (µs). Per sender and window the two are joined by the
sequence number, and the residual r = TSFT − t_send is fitted by a line through its lower envelope
(`align`): the minimum of r in each `BLOCK_US` block, least squares on those points. A frame sent
the moment it was handed over lies on that line, so `t_send + line(t_send)` is the instant the frame
would have started had it gone at once — the simulation's arrival time (`dcf_matched`). The TSFT's
convention (start or end of the frame) cancels: every frame is 145 B at 1 Mb/s, and every time used
below is a difference of two TSFTs or of an aligned send time and a TSFT. A window whose block
minima stray from the line by more than `LINEAR_MAX_US` is void (a clock step).

**Classes** (`classify`), for each captured frame F of sender j, with its aligned enqueue time e:
* **found the medium busy** if e lies inside a busy period of the *other* senders' captured frames
  (their starts to their starts plus the airtime, overlapping frames merged), at least `GUARD_US`
  from either edge (the alignment's jitter, so that an edge is not misread);
* and **no counter of its own was running:** j's previous frame (by sequence number, captured)
  ended at least d_j + W_j·σ before that busy period began (Pi 4: 50 + 13 × 20 µs; Pi 3:
  93 + 24 × 20 µs). If that frame was not captured, F is not used;
* **fresh** if no other frame started between the end of that busy period and F's start, else
  **frozen**; its **slot** is round((start − end of the busy period before it − d_j)/σ).
Frames that started inside another's frame, or before the busy period they were queued in ended,
are counted as excluded and not used. Every exclusion is counted by its reason.

    python analysis/c2_frames.py SESSION   -> results/raw/c2_<session>.csv, and the verdicts
"""
from __future__ import annotations

import bisect
import csv
import io
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "src"), str(REPO / "analysis")]

SLOT_US = 20.0
AIRTIME_US = 1864.0                  # 145 B UDP at 1 Mb/s, long preamble (C1, V1a)
WAIT_US = {"pi4": 50.0, "pi3": 93.0}  # C1's floors
W_MAX = {"pi4": 13, "pi3": 24}        # C1's largest counter (W − 1)
NODE_TYPE = {1: "pi4", 2: "pi4", 3: "pi3"}   # pi-A, pi-B, the Pi 3 (V1a's numbering)
BLOCK_US = 5e6
GUARD_US = 40.0
LINEAR_MAX_US = 100.0  # a clock step is milliseconds; the Pi 3's block minima stray ≤ 45 µs (V1a)
KINDS = ("defer_fresh", "defer_frozen")


@dataclass(frozen=True)
class Sent:
    """One captured frame: its sender, its start on the sniffer's clock (µs), and the sender's
    enqueue time aligned to that clock (µs)."""

    station: int
    start: float
    enq: float
    seq: int


def quiet_us(typ: str) -> float:
    return WAIT_US[typ] + W_MAX[typ] * SLOT_US


def align(pairs: Sequence[tuple[float, float]]) -> tuple[float, float, float]:
    """(slope, intercept, worst stray) of the lower envelope of r = start − t over t, for
    (t, start) pairs in µs: least squares through each block's minimum."""
    if len(pairs) < 2:
        raise ValueError("too few frames to align")
    t0 = min(t for t, _ in pairs)
    best: dict[int, tuple[float, float]] = {}
    for t, s in pairs:
        b, r = int((t - t0) // BLOCK_US), s - t
        if b not in best or r < best[b][1]:
            best[b] = (t, r)
    pts = sorted(best.values())
    if len(pts) == 1:
        return 0.0, pts[0][1], 0.0
    n = len(pts)
    mt = sum(t for t, _ in pts) / n
    mr = sum(r for _, r in pts) / n
    sxx = sum((t - mt) ** 2 for t, _ in pts)
    slope = sum((t - mt) * (r - mr) for t, r in pts) / sxx if sxx else 0.0
    icpt = mr - slope * mt
    stray = max(abs(r - (icpt + slope * t)) for t, r in pts)
    return slope, icpt, stray


def _busy(frames: Sequence[Sent], airtime: float) -> list[tuple[float, float]]:
    """Merged on-air periods (start, end) of frames, in time order."""
    out: list[list[float]] = []
    for f in sorted(frames, key=lambda x: x.start):
        if out and f.start < out[-1][1]:
            out[-1][1] = max(out[-1][1], f.start + airtime)
        else:
            out.append([f.start, f.start + airtime])
    return [(a, b) for a, b in out]


def classify(frames: Sequence[Sent], types: Mapping[int, str], *, airtime: float = AIRTIME_US,
             slot: float = SLOT_US, guard: float = GUARD_US
             ) -> tuple[dict[tuple[str, str], dict[int, int]], Counter[str]]:
    """C2's histograms {(type, kind): {slot: frames}} and the exclusions by reason."""
    hist: dict[tuple[str, str], dict[int, int]] = {}
    why: Counter[str] = Counter()
    by_station: dict[int, dict[int, Sent]] = {}
    for f in frames:
        by_station.setdefault(f.station, {})[f.seq] = f
    for j, own in by_station.items():
        typ = types[j]
        others = [f for f in frames if f.station != j]
        periods = _busy(others, airtime)
        p_starts = [a for a, _ in periods]
        o_starts = sorted(f.start for f in others)
        o_ends = sorted(f.start + airtime for f in others)
        for q, f in own.items():
            i = bisect.bisect_right(p_starts, f.enq) - 1
            if i < 0 or f.enq >= periods[i][1]:
                why["idle"] += 1
                continue
            ps, pe = periods[i]
            if f.enq - ps < guard or pe - f.enq < guard:
                why["edge"] += 1
                continue
            prev = own.get(q - 1)
            if prev is None:
                why["previous not captured"] += 1
                continue
            if prev.start + airtime + quiet_us(typ) > ps:
                why["own counter running"] += 1
                continue
            if f.start < pe:
                why["started before the busy period ended"] += 1
                continue
            k = bisect.bisect_left(o_ends, f.start + 1e-9) - 1   # the last end before F's start
            end_before = o_ends[k]
            inside = bisect.bisect_right(o_starts, f.start - airtime)
            if bisect.bisect_left(o_starts, f.start) > inside:
                why["started inside another frame"] += 1
                continue
            later = bisect.bisect_left(o_starts, pe) < bisect.bisect_left(o_starts, f.start)
            kind = "defer_frozen" if later else "defer_fresh"
            s = round((f.start - end_before - WAIT_US[typ]) / slot)
            if s < 0:
                why["negative slot"] += 1
                continue
            h = hist.setdefault((typ, kind), {})
            h[s] = h.get(s, 0) + 1
    return hist, why


# ---- a session ---------------------------------------------------------------------------------
COMPLETENESS_MIN = 0.90   # Mohamed, 2026-12-04: the TP-Link, with a lower bar (predictions/C2.md)
OUT_DIR = REPO / "results" / "raw"


def window_frames(session: Path, tag: str, frames: list, spans: dict
                  ) -> tuple[list[Sent], list[dict[str, object]]]:
    """A trio window's captured frames, aligned, and one row per sender: completeness, the
    alignment's slope (µs/s) and stray, and whether the sender passes the window's gates."""
    import s0  # noqa: PLC0415 - heavy import chain, needed for sessions only

    out: list[Sent] = []
    rows: list[dict[str, object]] = []
    for n in spans[tag][2]:
        got = s0.in_window(frames, spans[tag], n)
        with (session / f"node{n}" / f"txlog_node{n}_{tag}.csv").open() as fh:
            sent = {int(r["seq"]): int(r["t_ns"]) / 1e3 for r in csv.DictReader(fh)}
        caps = [(f.seq, float(f.tsft_us)) for f in got
                if f.seq in sent and f.seq is not None and f.tsft_us is not None]
        slope, icpt, stray = align([(sent[q], t) for q, t in caps])
        compl = s0.completeness(got, len(sent))
        ok = compl >= COMPLETENESS_MIN and stray <= LINEAR_MAX_US
        rows.append({"window": tag, "sender": n, "type": NODE_TYPE[n], "sent": len(sent),
                     "completeness": round(compl, 4), "drift_us_per_s": round(slope * 1e6, 2),
                     "stray_us": round(stray, 1), "usable": ok})
        out += [Sent(n, t, sent[q] + icpt + slope * sent[q], q) for q, t in caps]
    return out, rows


def session_hists(session: Path) -> tuple[dict[float, dict[tuple[str, str], dict[int, int]]],
                                          list[dict[str, object]], Counter[str]]:
    """Per load, the histograms pooled over the usable trio windows; the per-sender rows; the
    exclusions. A window is used only if every sender in it passes its gates."""
    import s0  # noqa: PLC0415

    frames = s0.sniffer_frames(session)
    for f, t in zip(frames, s0.unwrap_tsft([f.tsft_us or 0 for f in frames]), strict=True):
        f.tsft_us = t
    spans = s0.window_spans(session)
    pooled: dict[float, dict[tuple[str, str], dict[int, int]]] = {}
    rows: list[dict[str, object]] = []
    why: Counter[str] = Counter()
    for tag in sorted(spans, key=lambda x: int(x.split("_")[0])):
        if not tag.split("_")[1].startswith("ABC"):
            continue
        fps = float(tag.rsplit("_", 1)[1].removesuffix("fps"))
        sent, r = window_frames(session, tag, frames, spans)
        rows += r
        if not all(x["usable"] for x in r):
            why["window void"] += 1
            continue
        hist, w = classify(sent, NODE_TYPE)
        why.update(w)
        acc = pooled.setdefault(fps, {})
        for key, h in hist.items():
            a = acc.setdefault(key, {})
            for s, c in h.items():
                a[s] = a.get(s, 0) + c
    return pooled, rows, why


def load_predictions(path: Path = OUT_DIR / "c2_predicted.csv"
                     ) -> tuple[dict[float, dict[str, dict[tuple[str, str], dict[int, float]]]],
                                dict[float, dict[tuple[str, str], float]]]:
    """The registered predictions and fit thresholds, from c2_predict's artifact."""
    pred: dict[float, dict[str, dict[tuple[str, str], dict[int, float]]]] = {}
    thr: dict[float, dict[tuple[str, str], float]] = {}
    with path.open() as fh:
        for r in csv.DictReader(line for line in fh if not line.startswith("#")):
            f, key = float(r["fps"]), (r["type"], r["kind"])
            pred.setdefault(f, {}).setdefault(r["reading"], {}).setdefault(key, {})[
                int(r["slot"])] = float(r["prob"])
            thr.setdefault(f, {})[key] = float(r["threshold"])
    return pred, thr


def main() -> None:
    import c2_predict as cp  # noqa: PLC0415

    session = Path(sys.argv[1])
    pooled, rows, why = session_hists(session)
    pred, thr = load_predictions()
    buf = io.StringIO()
    buf.write(f"# run=c2_{session.name}\n# completeness_min={COMPLETENESS_MIN}\n"
              f"# guard_us={GUARD_US}\n# linear_max_us={LINEAR_MAX_US}\n# block_us={BLOCK_US}\n")
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["fps", "type", "kind", "slot", "frames"])
    for fps in sorted(pooled):
        for (typ, kind), h in sorted(pooled[fps].items()):
            for s in sorted(h):
                w.writerow([fps, typ, kind, s, h[s]])
    (OUT_DIR / f"c2_{session.name}.csv").write_text(buf.getvalue())
    for r in rows:
        print(r)
    print(dict(why))
    for fps in sorted(pooled):
        v = cp.score(pooled[fps], pred[fps], thr[fps])
        print(fps, v)


if __name__ == "__main__":
    main()
