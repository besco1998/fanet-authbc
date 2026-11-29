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
  medium is busy; a part slot is lost.
* Every station whose start falls within the detection window δ of the first start also sends,
  having not heard it. Frames that overlap are lost at every receiver (equal power, no capture).

Sources are periodic: each frame at an instant drawn anew in its period (the designated source).

Each lost frame that held a counter and collided with another counter is also classed by where
the counters were drawn (the desk check's diagnosis, 2026-11-29): with one drawn in the same busy
period (`tie_same`), or only with ones drawn in other busy periods (`tie_other`). Counting makes
no random draw, so the losses do not depend on it.
"""

from __future__ import annotations

import bisect
import random
from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class StationRule:
    d_s: float                            # fixed wait after the medium turns idle
    p_defer: tuple[float, ...]            # counter drawn by a frame that finds the medium busy
    p_post: tuple[float, ...]             # counter drawn after the station's own frame


@dataclass(frozen=True)
class Result:
    frames: int
    lost: int
    frames_by_node: tuple[int, ...]
    lost_by_node: tuple[int, ...]
    tie_same: int = 0                     # lost with a counter drawn in the same busy period
    tie_other: int = 0                    # lost only with counters drawn in other busy periods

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
        delta_s: float, sim_time_s: float = 20.0, seed: int = 1, warmup_s: float = 1.0) -> Result:
    """One run of len(rules) stations, each sending frames_per_s frames of airtime_s."""
    n = len(rules)
    if n < 1 or frames_per_s <= 0 or airtime_s <= 0 or slot_s <= 0 or delta_s < 0:
        raise ValueError("bad arguments")
    rng = random.Random(seed)
    draw_defer = [_sampler(r.p_defer, rng) for r in rules]
    draw_post = [_sampler(r.p_post, rng) for r in rules]
    period = 1.0 / frames_per_s
    arrivals = sorted((k * period + rng.random() * period, j)
                      for j in range(n) for k in range(int(sim_time_s / period)))
    queued = [0] * n
    counter: list[int | None] = [None] * n
    drawn_in: list[int | None] = [None] * n   # the busy period a counter was drawn in
    busy = 0                              # busy periods so far
    tie_same = tie_other = 0
    idle_since = 0.0                      # when the medium last turned idle
    frames_by = [0] * n
    lost_by = [0] * n
    i = 0
    inf = float("inf")

    while i < len(arrivals) or any(queued):
        # the next start by a counter that has a frame behind it
        starts = [(idle_since + rules[j].d_s + slot_s * c, j)
                  for j, c in enumerate(counter) if c is not None and queued[j]]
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
                if not queued[j] and idle_since + rules[j].d_s + slot_s * c <= t:
                    counter[j] = drawn_in[j] = None
                else:
                    queued[j] += 1
                    continue
            queued[j] += 1
            if t < idle_since:            # the medium is busy: draw a deferral counter
                counter[j], drawn_in[j] = draw_defer[j](), busy
                continue
            if t < idle_since + rules[j].d_s:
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
            s = idle_since + rules[k].d_s + slot_s * c
            if s < first + delta_s:
                senders[k] = s
        while i < len(arrivals) and arrivals[i][0] < first + delta_s:
            t, k = arrivals[i]
            i += 1
            queued[k] += 1
            if k in senders or counter[k] is not None:
                continue
            s = max(t, idle_since + rules[k].d_s)
            if s < first + delta_s:
                senders[k], drawn_in[k] = s, None
            else:                         # it will find the medium busy: a deferral counter
                counter[k], drawn_in[k] = draw_defer[k](), busy
        # counters of the others: whole idle slots elapsed after each one's own wait
        for k, c in enumerate(counter):
            if k in senders or c is None:
                continue
            elapsed = int((first - idle_since - rules[k].d_s) / slot_s + 1e-9)
            if elapsed > 0:
                counter[k] = max(0, c - elapsed)
                if counter[k] == 0 and not queued[k]:
                    counter[k] = drawn_in[k] = None   # a post-backoff that ran out
        lost = len(senders) > 1
        held = [k for k in senders if drawn_in[k] is not None]
        for k, s in senders.items():
            if s >= warmup_s and k in held and len(held) > 1:
                if any(drawn_in[o] == drawn_in[k] for o in held if o != k):
                    tie_same += 1
                else:
                    tie_other += 1
        for k, s in senders.items():
            queued[k] -= 1
            if s >= warmup_s:
                frames_by[k] += 1
                lost_by[k] += lost
            counter[k], drawn_in[k] = draw_post[k](), busy   # post-transmission backoff
        idle_since = max(senders.values()) + airtime_s
    return Result(sum(frames_by), sum(lost_by), tuple(frames_by), tuple(lost_by), tie_same,
                  tie_other)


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
