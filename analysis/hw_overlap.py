#!/usr/bin/env python3
"""The on-air timeline of a contention window, rebuilt from the monitors' receive times. This is
the desk study after W1aa, 2026-12-08: F148 in docs/audits/model_provenance.md, and docs/LOGBOOK.md.
It is exploratory and after the fact; nothing here is scored.

* **One clock.**
  * Each monitor's receive times (`hw_session.timestamps`) are mapped onto the reference monitor's
    clock.
  * The map is a least-squares line through the frames both received from a third sender (W1p's
    line).
  * It is refitted once without the residuals beyond 5 robust SDs. W1p found that rare long delays
    dominate an untrimmed fit.
  * A frame is **timed** if any monitor received it. Its end on air is the mean of its mapped
    receive times.
* **Overlap:** two frames whose ends are closer than T_f.
  * T_f is the airtime of the 145 B frame at 1 Mb/s with the long preamble: 1 864 µs, by C1's law
    (`hw_mac_timing.airtime_us`).
  * **Same slot:** the two ends are within 40 µs.
* **Classes** (`classify`): each sender's frames at each monitor r are put in one class:
  * untimed;
  * half duplex (r itself on air within T_f);
  * an overlap with exactly one other sender, named;
  * an overlap with two or more;
  * clean.

  The classes' losses add up to the monitor's loss. A frame received in the half-duplex class
  cannot happen physically, so those frames measure the timing error at the frame boundary.
* **The response to a re-send** (`resend_response`): x makes an immediate re-send when its next
  frame starts 40–60 µs after its own ends. At each one, the question is what sender y's next frame
  did:
  * was it already waiting (scheduled before x's frame ended)? `bcast_tx.send_offsets` rebuilds
    y's schedule from the kit's seed;
  * did it start in the same slot as x's re-send?
  * or did it defer and start just after it?
* **Hidden partners** (`hidden_partners`):
  * A collision between two monitors is seen only where the third monitor captured one of the
    frames. Elsewhere both frames are untimed.
  * An untimed frame of monitor s is bracketed by its own queue. It went on air:
    * after its send instant plus s's minimum access delay;
    * after s's previous frame;
    * before s's next frame.
  * A partner is a frame another sender put on air inside that bracket, which s did not receive
    (s was sending).
  * The null moves the bracket by ±5, ±9 and ±13 ms.
* **The spread's sampling noise** (`spread_bootstrap`): the windows of one session are resampled
  with replacement and the spread of the resampled means is recomputed. The losses
  (`window_losses`) are W1g's, per window: each sender's loss averaged over the other three
  receivers.
* **The balance bound** (`common_level_bound`): some senders' losses are taken as measured in
  each observed state. The others are placed at one common level L. Over all L, the worst spread
  across the states cannot go below the value returned.

    python analysis/hw_overlap.py SESSION [SESSION ...] [--label G31|all] [--out CSV]

`--label all` takes every window in which all four boards sent.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import io
import json
import math
import sys
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from types import ModuleType
from typing import Any

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "analysis"))

import dsss_three as w1d  # noqa: E402
import dsss_w1f as w1f  # noqa: E402
import hw_mac_timing as mt  # noqa: E402
import hw_session as hs  # noqa: E402

from authbc.bench import provenance  # noqa: E402

FRAME_UDP = 145
T_F_US = mt.airtime_us(FRAME_UDP)             # 1 864 µs
SAME_SLOT_US = 40.0
TRIM_SD = 5.0
MAP_SD_MAX_US = 100.0                         # the plan's gate: beyond it, offsets are not resolved
REF = 1                                       # pi-A's clock
TPLINK = 4
RESEND_GAP_US = (40.0, 60.0)                  # an immediate re-send: DIFS, no backoff
RESEND_SAME_US = 20.0                         # one 20 µs slot
DEFER_US = (30.0, 80.0)                       # started just after the re-send ended
NULL_SHIFTS_US = (-13e3, -9e3, -5e3, 5e3, 9e3, 13e3)
SEED_STRIDE = 1000                            # the kits seed window k of node N with N*1000 + k
BOOT_DRAWS, BOOT_SEED = 4000, 20261208
OUT = REPO / "results" / "raw" / "overlap_desk_2026-12-08.csv"

Rx = dict[int, dict[int, dict[int, int]]]     # monitor -> sender -> seq -> receive time, ns


@dataclass(frozen=True)
class ClockMap:
    a: float                                  # µs
    b: float
    sd_us: float                              # residual SD of the kept frames
    kept: int
    n: int

    def __call__(self, x: Any) -> Any:
        return self.a + self.b * x


IDENTITY = ClockMap(0.0, 1.0, 0.0, 0, 0)


def fit_map(x: np.ndarray, y: np.ndarray, trim: float = TRIM_SD) -> ClockMap:
    """y = a + b·x by least squares, refitted once without residuals beyond `trim` robust SDs."""
    b, a = np.polyfit(x, y, 1)
    res = y - (a + b * x)
    med = np.median(res)
    mad = 1.4826 * float(np.median(np.abs(res - med)))
    keep = np.abs(res - med) <= trim * mad if mad > 0 else np.ones(len(x), bool)
    b, a = np.polyfit(x[keep], y[keep], 1)
    sd = float(np.std(y[keep] - (a + b * x[keep])))
    return ClockMap(float(a), float(b), sd, int(keep.sum()), len(x))


@dataclass(frozen=True)
class Timeline:
    on: dict[int, dict[int, float]]           # sender -> seq -> end on air, µs after t0, ref clock
    maps: dict[int, ClockMap]
    t0_ns: int

    def to_ref(self, node: int, t_ns: int) -> float:
        return float(self.maps[node]((t_ns - self.t0_ns) / 1e3))

    def ends(self, sender: int) -> np.ndarray:
        return np.sort(np.fromiter(self.on.get(sender, {}).values(), float))


def timeline(rx: Rx, ref: int = REF) -> Timeline:
    t0 = min(t for by in rx.values() for d in by.values() for t in d.values())
    us = {r: {s: {q: (t - t0) / 1e3 for q, t in d.items()} for s, d in by.items()}
          for r, by in rx.items()}
    maps = {ref: IDENTITY}
    for r in rx:
        if r == ref:
            continue
        common = [(us[r][s][q], us[ref][s][q]) for s in us[r] if s not in (r, ref)
                  for q in us[r][s] if q in us[ref].get(s, {})]
        x, y = np.array(common).T
        maps[r] = fit_map(x, y)
    acc: dict[int, dict[int, list[float]]] = {}
    for r, by in us.items():
        for s, d in by.items():
            for q, t in d.items():
                acc.setdefault(s, {}).setdefault(q, []).append(float(maps[r](t)))
    on = {s: {q: float(np.mean(v)) for q, v in d.items()} for s, d in acc.items()}
    return Timeline(on, maps, t0)


def near(t: np.ndarray, other: np.ndarray, t_f: float = T_F_US) -> np.ndarray:
    """For each end time in t: does `other` (sorted) hold one closer than t_f?"""
    if not len(other):
        return np.zeros(len(t), bool)
    lo = np.searchsorted(other, t - t_f, side="right")
    hi = np.searchsorted(other, t + t_f, side="left")
    return hi > lo


def overlaps(tl: Timeline, s1: int, s2: int, t_f: float = T_F_US) -> np.ndarray:
    """Offsets (µs, s1's end minus s2's) of every pair of their frames closer than t_f."""
    a, b = tl.ends(s1), tl.ends(s2)
    lo = np.searchsorted(b, a - t_f, side="right")
    hi = np.searchsorted(b, a + t_f, side="left")
    parts = [a[i] - b[lo[i]:hi[i]] for i in range(len(a)) if hi[i] > lo[i]]
    return np.concatenate(parts) if parts else np.empty(0)


def classify(rx: Rx, tl: Timeline, sent: dict[int, int],
             t_f: float = T_F_US) -> dict[tuple[int, int], dict[str, Any]]:
    """{(sender, monitor): {"sent", "lost", class: (frames, lost)}}; the classes partition the
    sender's frames, so their losses add up to "lost"."""
    ends = {s: tl.ends(s) for s in sent}
    out: dict[tuple[int, int], dict[str, Any]] = {}
    for s, n in sent.items():
        seqs = np.arange(n)
        t = np.array([tl.on.get(s, {}).get(q, np.nan) for q in seqs])
        timed = ~np.isnan(t)

        def flag(o: int, t: np.ndarray = t, timed: np.ndarray = timed, n: int = n) -> np.ndarray:
            f = np.zeros(n, bool)
            f[timed] = near(t[timed], ends.get(o, np.empty(0)), t_f)
            return f

        for r in rx:
            if r == s:
                continue
            got = np.isin(seqs, np.fromiter(rx[r].get(s, {}).keys(), int))
            hd = flag(r)
            ov = {o: flag(o) for o in sent if o not in (s, r)}
            k = np.zeros(n, int)
            for v in ov.values():
                k += v
            rest = timed & ~hd
            cls = {"untimed": ~timed, "half_duplex": timed & hd}
            cls |= {f"overlap_{o}": rest & v & (k == 1) for o, v in ov.items()}
            cls |= {"overlap_2+": rest & (k >= 2), "clean": rest & (k == 0)}
            out[(s, r)] = {"sent": n, "lost": int((~got).sum()),
                           **{c: (int(m.sum()), int((m & ~got).sum())) for c, m in cls.items()}}
    return out


@cache
def _bcast_tx() -> ModuleType:
    """The sender the boards run (it imports nothing of ours), for its schedule."""
    path = REPO / "hw" / "channel" / "bcast_tx.py"
    spec = importlib.util.spec_from_file_location("bcast_tx", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def window_index(tag: str) -> int:
    return int(tag.split("_")[0])


def window_rate(tag: str) -> float:
    return float(tag.rsplit("_", 1)[1].removesuffix("fps"))


def schedule_offsets_us(node: int, tag: str, n: int) -> np.ndarray:
    """Each frame's offer instant after the window's start, as the kit drew it."""
    offs = _bcast_tx().send_offsets(n, 1.0 / window_rate(tag), True,
                                    node * SEED_STRIDE + window_index(tag))
    return np.array(offs) * 1e6


def scheduled_starts(tl: Timeline, y: int, offsets_us: np.ndarray,
                     t_f: float = T_F_US) -> np.ndarray:
    """y's earliest starts on the common clock. The schedule is anchored by the 0.5th percentile
    of (end − offset) over y's timed frames: those offered to an idle medium."""
    seqs = np.array(sorted(tl.on[y]))
    end = np.array([tl.on[y][q] for q in seqs])
    return float(np.percentile(end - offsets_us[seqs], 0.5)) + offsets_us - t_f


def resend_response(tl: Timeline, x: int, y: int, sched_y: np.ndarray,
                    t_f: float = T_F_US) -> dict[str, int]:
    """At each immediate re-send of x, y's next frame. Re-sends where y has an untimed frame between
    are skipped."""
    seqs = np.array(sorted(tl.on[y]))
    start = np.array([tl.on[y][q] for q in seqs]) - t_f
    xe = tl.ends(x)
    c = {"resends": 0, "waiting": 0, "same_slot_waiting": 0, "deferred_waiting": 0,
         "same_slot_not_waiting": 0}
    for a, b in zip(xe[:-1], xe[1:], strict=True):
        if not RESEND_GAP_US[0] <= b - a - t_f < RESEND_GAP_US[1]:
            continue
        i = int(np.searchsorted(start, a))
        if i >= len(start) or (i > 0 and seqs[i - 1] != seqs[i] - 1):
            continue
        c["resends"] += 1
        same = abs(start[i] - (b - t_f)) <= RESEND_SAME_US
        if sched_y[seqs[i]] <= a:
            c["waiting"] += 1
            c["same_slot_waiting"] += int(same)
            c["deferred_waiting"] += int(not same and DEFER_US[0] < start[i] - b < DEFER_US[1])
        else:
            c["same_slot_not_waiting"] += int(same)
    return c


def sendlog(session: Path, node: int, tag: str) -> dict[int, int]:
    """{seq: t_ns before sendto} (`bcast_tx.py --sendlog`)."""
    path = hs.node_dirs(session)[node] / f"txlog_node{node}_{tag}.csv"
    with path.open() as fh:
        return {int(r["seq"]): int(r["t_ns"]) for r in csv.DictReader(fh)}


def _any_in(v: np.ndarray, lo: float, hi: float) -> bool:
    return bool(np.searchsorted(v, hi, side="right") > np.searchsorted(v, lo, side="left"))


def hidden_partners(rx: Rx, tl: Timeline, logs: dict[int, dict[int, int]],
                    t_f: float = T_F_US) -> dict[int, dict[str, Any]]:
    """Per monitor s with a send log: its isolated untimed frames (both neighbours timed), how many
    have a partner in their bracket, by partner, and the null's expected count."""
    out: dict[int, dict[str, Any]] = {}
    for s, log in logs.items():
        own = tl.on.get(s, {})
        at = {q: tl.to_ref(s, t) for q, t in log.items()}
        min_delay = float(np.percentile([own[q] - t_f - at[q] for q in own if q in at], 0.5)) - 20
        lost = {o: np.sort(np.array([t - t_f for q, t in d.items() if q not in rx[s].get(o, {})]))
                for o, d in tl.on.items() if o != s}
        res: dict[str, Any] = {"isolated_untimed": 0, "partnered": 0, "null": 0.0, "by": {}}
        for q in log:
            if q in own or (q - 1) not in own or (q + 1) not in own:
                continue
            lo = max(own[q - 1] + RESEND_GAP_US[0], at[q] + min_delay) - RESEND_SAME_US
            hi = own[q + 1] - 2 * t_f - RESEND_GAP_US[0] + RESEND_SAME_US
            if hi < lo:
                continue
            res["isolated_untimed"] += 1
            found = [o for o, v in lost.items() if _any_in(v, lo, hi)]
            if found:
                res["partnered"] += 1
                for o in found:
                    res["by"][o] = res["by"].get(o, 0) + 1
            res["null"] += float(np.mean([any(_any_in(v, lo + sh, hi + sh) for v in lost.values())
                                          for sh in NULL_SHIFTS_US]))
        out[s] = res
    return out


def common_level_bound(fixed: list[list[float]]) -> tuple[float, float]:
    """`fixed`: the losses that stay as measured, one list per observed state. Every other sender
    is put at one common level L. Returns the L that minimises the worst spread (max/min) over the
    states, and that spread. The worst spread is piecewise in L, made of rising branches L/m and
    falling branches M/L, so its minimum lies at a breakpoint or at L = √(M·m)."""
    def worst(level: float) -> float:
        return max(max(*v, level) / min(*v, level) for v in fixed)

    tops = [max(v) for v in fixed]
    bottoms = [min(v) for v in fixed]
    candidates = tops + bottoms + [math.sqrt(t * b) for t in tops for b in bottoms]
    best = min(candidates, key=worst)
    return best, worst(best)


def window_losses(session: Path, label: str) -> dict[str, dict[int, float]]:
    """{tag: {sender: loss}}: W1g's per-sender loss (`dsss_w1g.sender_means`), window by window."""
    out: dict[str, dict[int, float]] = {}
    for tag, parts in sorted(w1d._files(session).items(), key=lambda kv: window_index(kv[0])):
        if tag.split("_")[1] != label:
            continue
        tx, rx = parts.get("tx", {}), parts.get("rx", {})
        for s in w1f.BOARDS:
            if s in tx and all(r in rx for r in w1f.BOARDS if r != s):
                got = [rx[r]["by_source"].get(f"10.0.0.{s}", {}).get("received_unique", 0)
                       for r in w1f.BOARDS if r != s]
                out.setdefault(tag, {})[s] = 1 - float(np.mean(got)) / tx[s]["sent"]
    return out


def spread_bootstrap(windows: list[dict[int, float]], draws: int = BOOT_DRAWS,
                     seed: int = BOOT_SEED) -> tuple[float, float, float]:
    """The 5th, 50th and 95th percentiles of the spread of the window means, the windows resampled
    with replacement."""
    senders = sorted(windows[0])
    m = np.array([[w[s] for s in senders] for w in windows])
    rng = np.random.default_rng(seed)
    means = m[rng.integers(0, len(m), (draws, len(m)))].mean(axis=1)
    spreads = means.max(axis=1) / means.min(axis=1)
    p5, p50, p95 = np.percentile(spreads, [5, 50, 95])
    return float(p5), float(p50), float(p95)


def window_rows(session: Path, tag: str) -> list[dict[str, Any]]:
    """Everything above for one window, as long-format rows."""
    rx: Rx = {r: hs.timestamps(session, r, tag) for r in (1, 2, 3)}
    tl = timeline(rx)
    sent = {s: n for s in (1, 2, 3, 4) if (n := _sent(session, s, tag))}
    base = {"session": session.name, "window": tag}
    rows: list[dict[str, Any]] = []

    def put(measure: str, value: float, s: int | str = "", r: int | str = "",
            cls: str = "") -> None:
        rows.append({**base, "measure": measure, "s": s, "r": r, "cls": cls, "value": value})

    for r, m in tl.maps.items():
        if r != REF:
            put("map_sd_us", round(m.sd_us, 2), r=r)
            put("map_drift_ppm", round((m.b - 1) * 1e6, 3), r=r)
            put("map_kept", m.kept, r=r)
            put("map_n", m.n, r=r)
    for s, n in sent.items():
        put("timed_share", round(len(tl.on.get(s, {})) / n, 5), s=s)
    for s1 in sent:
        for s2 in sent:
            if s1 < s2:
                d = overlaps(tl, s1, s2)
                put("overlaps", len(d), s1, s2)
                put("same_slot", int(np.sum(np.abs(d) <= SAME_SLOT_US)), s1, s2)
    for (s, r), d in classify(rx, tl, sent).items():
        put("sent", d["sent"], s, r)
        put("lost", d["lost"], s, r)
        for c, (frames, lost) in ((c, v) for c, v in d.items() if isinstance(v, tuple)):
            put("class_frames", frames, s, r, c)
            put("class_lost", lost, s, r, c)
    if TPLINK in sent and TPLINK in tl.on:
        sched = scheduled_starts(tl, TPLINK, schedule_offsets_us(TPLINK, tag, sent[TPLINK]))
        for x in (1, 2):
            for k, v in resend_response(tl, x, TPLINK, sched).items():
                put(f"resend_{k}", v, s=x, r=TPLINK)
    logs = {s: sendlog(session, s, tag) for s in (1, 2, 3) if s in sent}
    for s, h in hidden_partners(rx, tl, logs).items():
        put("hidden_isolated_untimed", h["isolated_untimed"], s)
        put("hidden_partnered", h["partnered"], s)
        put("hidden_null", round(h["null"], 3), s)
        for o, c in h["by"].items():
            put("hidden_partner", c, s, o)
    return rows


def _sent(session: Path, node: int, tag: str) -> int:
    path = hs.node_dirs(session).get(node)
    p = path / f"tx_node{node}_{tag}.json" if path else None
    if p is None or not p.exists():
        return 0
    return int(json.loads(p.read_text())["sent"])


def tags(session: Path, label: str) -> list[str]:
    """The windows with that label, or with `all`, every window in which all four boards sent."""
    pattern = "rxts_node1_*.csv" if label == "all" else f"rxts_node1_*_{label}_*.csv"
    found = [p.name[len("rxts_node1_"):-4] for p in hs.node_dirs(session)[1].glob(pattern)]
    if label == "all":
        found = [t for t in found if all(_sent(session, n, t) for n in (1, 2, 3, 4))]
    return sorted(found, key=window_index)


def _write(path: Path, rows: list[dict[str, Any]], run: str) -> None:
    buf = io.StringIO()
    config = {"frame_udp": FRAME_UDP, "t_f_us": T_F_US, "same_slot_us": SAME_SLOT_US,
              "trim_sd": TRIM_SD, "ref": REF, "resend_gap_us": RESEND_GAP_US,
              "resend_same_us": RESEND_SAME_US, "defer_us": DEFER_US,
              "null_shifts_us": NULL_SHIFTS_US, "seed_stride": SEED_STRIDE}
    for k, v in {**provenance.env_block(), "run": run,
                 "config_hash": provenance.config_hash(config)}.items():
        buf.write(f"# {k}={v}\n")
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(buf.getvalue())


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sessions", nargs="+", type=Path)
    ap.add_argument("--label", default="G31")
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    rows = [r for s in a.sessions for t in tags(s, a.label) for r in window_rows(s, t)]
    worst = max(r["value"] for r in rows if r["measure"] == "map_sd_us")
    if worst > MAP_SD_MAX_US:
        sys.exit(f"a clock map's residual SD is {worst} µs (> {MAP_SD_MAX_US}): offsets unresolved")
    _write(a.out, rows, " ".join(s.name for s in a.sessions))
    print(f"{len(rows)} rows -> {a.out}")


if __name__ == "__main__":
    main()
