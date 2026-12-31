"""An event simulation of broadcast DCF with a different access rule per station, continuous time:
the desk check of the hardware-matched model (docs/reports/2026-11-29_matched_model/). It shares
no code with `authbc.models.matched_station`.

Each station j has:
* **a fixed wait d_j** after the medium turns idle (DIFS, or more: the Pi 3 waits 43 µs longer);
* **a deferral distribution:** the counter, in slots, that a frame finding the medium busy draws;
* **a post-transmission distribution:** the counter drawn after the station's own frame. It runs
  even with an empty queue, and a frame that arrives while it runs waits for it (the standard's
  post-backoff).

The rule, otherwise the standard's for broadcast (no ACK, no retransmission, the window fixed):
* A frame that arrives when its station has no counter running and the medium has been idle for
  d_j is sent at once. One that arrives earlier in that wait is sent when it ends (a gap frame).
* Counters fall by one per whole idle slot after the station's own wait and freeze while the
  medium is busy; a part slot is lost (the legacy countdown). With `early_countdown` a counter is
  also decremented at the end of the station's wait, the DIFS boundary: a counter c held when the
  medium turns idle starts at d_j + σ·max(c − 1, 0), so a frozen counter of 1 sends at the end of
  DIFS (Mohamed's amendment (b), 2026-11-30; DECISIONS). Counters are then *raw*: the observed
  slot of a fresh one is max(c − 1, 0).
* Every station whose start falls within the detection window δ of the first start also sends,
  having not heard it. Frames that overlap are lost at every receiver (equal power, no capture).
  A start *exactly* δ after the first is decided by floating-point rounding, which C2's calibration
  makes a common case (F144). With `tie_collides` it collides, whatever the rounding: a radio
  cannot have sensed what began δ ago. The default keeps every registered prediction bit for bit.
* Who overlapped with whom is counted per sender (`Result.collisions`), so a caller can apply a
  capture rule at the boards that were listening; counting makes no random draw.

Sources are periodic: each frame at an instant drawn anew in its period (the designated source).

Each lost frame that held a counter and collided with another counter is also classed by where
the counters were drawn (the desk check's diagnosis, 2026-11-29): with one drawn in the same busy
period (`tie_same`), or only with ones drawn in other busy periods (`tie_other`). And every sent
frame that held a counter is counted by its observed slot after the busy period, (start − end −
d_j)/σ, by kind (C2's histograms): `defer` or `post` by how its counter was drawn, `fresh` if the
counter was drawn in the busy period that just ended, `frozen` if it was carried over. Counting
makes no random draw, so the losses do not depend on it.
"""

from __future__ import annotations

import bisect
import random
from collections import deque
from collections.abc import Sequence
from dataclasses import dataclass

TIE_S = 1e-9                              # rounding margin of `tie_collides`: far under any wait


@dataclass(frozen=True)
class StationRule:
    d_s: float                            # fixed wait after the medium turns idle
    p_defer: tuple[float, ...]            # counter drawn by a frame that finds the medium busy
    p_post: tuple[float, ...]             # counter drawn after the station's own frame
    early_countdown: bool = False         # also decremented at the end of the wait (DIFS boundary)
    d_rx_s: float | None = None           # the wait after another station's frame; None: d_s (C2)
    p_post_second: tuple[float, ...] | None = None   # drawn after a frame that itself followed the
    #                                       station's own frame with no backoff; None: p_post


@dataclass(frozen=True)
class Result:
    frames: int
    lost: int
    frames_by_node: tuple[int, ...]
    lost_by_node: tuple[int, ...]
    tie_same: int = 0                     # lost with a counter drawn in the same busy period
    tie_other: int = 0                    # lost only with counters drawn in other busy periods
    slots: tuple[tuple[int, str, int, int], ...] = ()   # (station, kind, observed slot, frames)
    collisions: tuple[tuple[int, tuple[int, ...], int], ...] = ()   # (sender, all senders, frames)

    @property
    def loss(self) -> float:
        return self.lost / self.frames if self.frames else 0.0


def _sampler(dist: Sequence[float], rng: random.Random):  # noqa: ANN202 - a small closure
    cum, acc = [], 0.0
    for q in dist:
        acc += q
        cum.append(acc)
    return lambda: min(bisect.bisect_left(cum, rng.random() * acc), len(cum) - 1)


def run(rules: Sequence[StationRule], frames_per_s: float, airtime_s: float, *, slot_s: float,
        delta_s: float, sim_time_s: float = 20.0, seed: int = 1, warmup_s: float = 1.0,
        tie_collides: bool = False, rates: Sequence[float] | None = None,
        trace: list[tuple[int, float, float, bool]] | None = None) -> Result:
    """One run of len(rules) stations, each sending frames_per_s frames of airtime_s, or station j
    sending rates[j] (a stand-in for other networks' traffic).

    With `trace`, every frame sent after the warm-up is appended to it as (station, arrival, start,
    lost): the record a sniffer and the senders' logs give, for testing C2's classifier
    (`analysis/c2_frames.py`) against this simulation's own labels. Tracing makes no random draw."""
    n = len(rules)
    if rates is not None and len(rates) != n:
        raise ValueError("one rate per station")
    if n < 1 or frames_per_s <= 0 or airtime_s <= 0 or slot_s <= 0 or delta_s < 0:
        raise ValueError("bad arguments")
    rng = random.Random(seed)
    window = delta_s + TIE_S if tie_collides else delta_s
    collided: dict[tuple[int, tuple[int, ...]], int] = {}
    draw_defer = [_sampler(r.p_defer, rng) for r in rules]
    draw_post = [_sampler(r.p_post, rng) for r in rules]
    draw_second = [_sampler(r.p_post_second or r.p_post, rng) for r in rules]
    periods = [1.0 / f for f in (rates or [frames_per_s] * n)]
    arrivals = sorted((k * p + rng.random() * p, j)
                      for j, p in enumerate(periods) for k in range(int(sim_time_s / p)))
    queued = [0] * n
    pending: list[deque[float]] = [deque() for _ in range(n)]   # arrival times, traced only
    counter: list[int | None] = [None] * n
    drawn_in: list[int | None] = [None] * n   # the busy period a counter was drawn in
    busy = 0                              # busy periods so far
    tie_same = tie_other = 0
    early = [r.early_countdown for r in rules]
    deferred = [False] * n                # whether the held counter was a deferral draw
    slot_count: dict[tuple[int, str, int], int] = {}
    idle_since = 0.0                      # when the medium last turned idle
    frames_by = [0] * n
    lost_by = [0] * n
    i = 0
    inf = float("inf")

    own_last = [False] * n                # whether the last busy period was station k's frame alone

    def wait(k: int) -> float:
        """Station k's wait after the busy period that just ended: d after its own frame alone,
        d_rx after any other (C2, 2026-12-04; the radios wait longer after a received frame)."""
        d_rx = rules[k].d_rx_s
        return rules[k].d_s if own_last[k] or d_rx is None else d_rx

    def start_of(k: int, c: int) -> float:
        """When station k's counter c starts, the medium having turned idle at idle_since."""
        return idle_since + wait(k) + slot_s * (max(c - 1, 0) if early[k] else c)

    while i < len(arrivals) or any(queued):
        # the next start by a counter that has a frame behind it
        starts = [(start_of(j, c), j) for j, c in enumerate(counter) if c is not None and queued[j]]
        t_counter, j_counter = min(starts, default=(inf, -1))
        # post-backoff counters with no frame expire silently when they reach zero
        t_arr = arrivals[i][0] if i < len(arrivals) else inf
        if t_arr == inf and t_counter == inf:
            break
        if t_arr < t_counter:
            t, j = arrivals[i]
            i += 1
            c = counter[j]
            if c is not None:
                # does the post-backoff run out before this arrival? then it is gone
                if not queued[j] and start_of(j, c) <= t:
                    counter[j] = drawn_in[j] = None
                else:
                    queued[j] += 1
                    if trace is not None:
                        pending[j].append(t)
                    continue
            queued[j] += 1
            if trace is not None:
                pending[j].append(t)
            if t < idle_since:            # the medium is busy: draw a deferral counter
                counter[j], drawn_in[j], deferred[j] = draw_defer[j](), busy, True
                continue
            if t < idle_since + wait(j):
                # inside its wait: it goes when the wait ends, like a counter at zero, so that a
                # counter elsewhere that fires earlier is served first
                counter[j], drawn_in[j] = 0, None
                continue
            first, drawn_in[j] = t, None  # the medium has been idle for d_j: at once
            senders = {j: first}
        else:
            first = t_counter
            senders = {j_counter: t_counter}
        busy += 1                         # the busy period that this start opens
        # everyone else who starts within δ of the first start: by counter, or by arrival
        for k, c in enumerate(counter):
            if k in senders or c is None or not queued[k]:
                continue
            s = start_of(k, c)
            if s < first + window:
                senders[k] = s
        while i < len(arrivals) and arrivals[i][0] < first + window:
            t, k = arrivals[i]
            i += 1
            queued[k] += 1
            if trace is not None:
                pending[k].append(t)
            if k in senders:
                continue
            c = counter[k]
            if c is not None:
                if queued[k] == 1 and start_of(k, c) <= t:
                    counter[k] = drawn_in[k] = None   # its post-backoff had run out: no counter
                else:
                    continue
            s = max(t, idle_since + wait(k))
            if s < first + window:
                senders[k], drawn_in[k] = s, None
            else:                         # it will find the medium busy: a deferral counter
                counter[k], drawn_in[k], deferred[k] = draw_defer[k](), busy, True
        # counters of the others: whole idle slots elapsed after each one's own wait
        for k, c in enumerate(counter):
            if k in senders or c is None:
                continue
            if not queued[k] and start_of(k, c) < first + window:
                # a post-backoff that ran out before the medium was sensed busy (the sender rule's
                # threshold), a counter of 0 at the end of the wait included: no counter is left
                # for a later frame to wait behind (fixed 2026-11-30, LOGBOOK)
                counter[k] = drawn_in[k] = None
                continue
            if early[k]:
                # one decrement at the end of the wait, if it was reached, then one per whole slot
                into = (first - idle_since - wait(k)) / slot_s
                if into >= -1e-9:
                    counter[k] = c - 1 - int(into + 1e-9)
                continue
            elapsed = int((first - idle_since - wait(k)) / slot_s + 1e-9)
            if elapsed > 0:
                counter[k] = c - elapsed
        lost = len(senders) > 1
        held = [k for k in senders if drawn_in[k] is not None]
        for k, s in senders.items():
            if s >= warmup_s and k in held and len(held) > 1:
                if any(drawn_in[o] == drawn_in[k] for o in held if o != k):
                    tie_same += 1
                else:
                    tie_other += 1
        for k in held:
            if senders[k] >= warmup_s:
                kind = ("defer" if deferred[k] else "post") + (
                    "_fresh" if drawn_in[k] == busy - 1 else "_frozen")
                key = (k, kind, round((senders[k] - idle_since - wait(k)) / slot_s))
                slot_count[key] = slot_count.get(key, 0) + 1
        for k, s in senders.items():
            queued[k] -= 1
            if trace is not None:
                arrived = pending[k].popleft()
                if s >= warmup_s:
                    trace.append((k, arrived, s, lost))
            if s >= warmup_s:
                frames_by[k] += 1
                lost_by[k] += lost
                if lost:
                    who = (k, tuple(sorted(senders)))
                    collided[who] = collided.get(who, 0) + 1
            second = own_last[k] and k in held and round(
                (s - idle_since - wait(k)) / slot_s) == 0
            draw = draw_second[k] if second else draw_post[k]
            counter[k], drawn_in[k], deferred[k] = draw(), busy, False   # post-backoff
        idle_since = max(senders.values()) + airtime_s
        own_last = [len(senders) == 1 and k in senders for k in range(n)]
    return Result(sum(frames_by), sum(lost_by), tuple(frames_by), tuple(lost_by), tie_same,
                  tie_other, tuple(sorted((k, kd, sl, c) for (k, kd, sl), c in slot_count.items())),
                  tuple((k, who, c) for (k, who), c in sorted(collided.items())))


def mean_loss(rules: Sequence[StationRule], frames_per_s: float, airtime_s: float, *,
              slot_s: float, delta_s: float, seeds: int = 10, sim_time_s: float = 20.0) -> float:
    """The loss over all stations and seeds 1..seeds (pooled frames)."""
    tot = lost = 0
    for s in range(1, seeds + 1):
        r = run(rules, frames_per_s, airtime_s, slot_s=slot_s, delta_s=delta_s, seed=s,
                sim_time_s=sim_time_s)
        tot += r.frames
        lost += r.lost
    return lost / tot
