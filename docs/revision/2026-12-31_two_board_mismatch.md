# Why the fixed simulation misses the two-board points

*2026-12-31. Follows `2026-12-31_fixed_hw_simulation_trial.md`; stored measurements only. **A
diagnosis, not a registration:** it scores nothing, and no registered outcome, nor the paper or
thesis, changes.*

Code: `analysis/w1r_pairs_diagnose.py`; tests: `tests/test_w1r_pairs_diagnose.py`; tables:
`results/raw/w1r_pairs_waiting.csv`, `w1r_pairs_collisions.csv`.

## The answer

* **What goes wrong is found: on the radios, frames wait in the queue longer than in the
  simulation.** More waiting means both boards more often have a frame ready when the medium turns
  idle, which is when they collide.
* **Why they wait is not proven.** The best candidate is other networks on the channel. At the 4 %
  of airtime the sniffer recorded on 4 December (C2, V1b), the simulated pairs come into range:
  **8 of 9** points, against 6 of 9 before; the ninth, BC at 222, is 4 % short at 15 µs, within its
  ±7 %. **But W1r ran without a sniffer**, so its traffic that evening is unknown.
* **The same correction spoils the three-board agreement.** With 4 % other traffic V1a and V1b fall
  from 16–17 of 19 points in range to **7–10 of 19**, all misses too high.
* **So the 17 of 19 of the first report was partly errors cancelling again.** V1b's own queues need
  about that traffic, and with it the simulation has too many collisions at high load. That excess
  is **not explained**.
* **The stored data cannot settle it. I stop here.**

## 1. Frames wait longer on the radios

The wait is the time a frame went on air less the time its sender offered it (the schedule is
seeded, so it is known). Shown: the share of frames that waited over 1.9 ms, about one frame's
airtime. The simulation uses the corrected draw of §2 and δ = 10 µs.

| point | radios | simulation, no other traffic | simulation, 4 % other traffic |
|---|---|---|---|
| W1r AB / AC / BC at 131 | 0.09 / 0.10 / 0.09 | 0.04 / 0.03 / 0.03 | 0.06 / 0.05 / 0.05 |
| W1r AB / AC / BC at 183 | 0.12 / 0.14 / 0.16 | 0.09 / 0.07 / 0.07 | 0.12 / 0.11 / 0.11 |
| **W1r AB / AC / BC at 222** | **0.31 / 0.34 / 0.35** | **0.18 / 0.16 / 0.16** | 0.27 / 0.25 / 0.25 |
| V1b P10 / A37 | 0.29 / 0.39 | 0.21 / 0.29 | 0.28 / 0.39 |
| V1b P11 / A40 | 0.50 / 0.60 | 0.38 / 0.48 | 0.53 / 0.64 |

* **Within a point, the windows that waited more lost more:** at AB 222 and at AC 222 the four
  windows have the same order by waiting and by loss. BC 222's four windows are nearly equal in
  both. This also explains AB's and AC's wide intervals.
* V1b's queues match 4 % other traffic. W1r's at 222 are longer still.
* At low load part of the measured wait is the boards' own timing jitter, so those rows are weaker.

## 2. A second error, real but not the cause

The simulation takes the backoff after a radio's own frame from C1, where the radio was alone and
saturated. The calibration sessions show that this does not carry over:
* **The Pi 4s send in twos.** In C1, after a frame that took a backoff the next follows at once in
  about three of four cases; after one that followed at once, in about one of five. The
  simulation drew 46 % every time. In C2, below saturation, the first share is 89 %.
* **The Pi 3 draws from 16 slots in C2,** not the 24 read from C1.

Corrected from C1 and C2 only, the simulation gets right which board's frame a collision follows
(AC at 131, per 1 000 frames on air: radios 0.78 after pi-A and 1.19 after the Pi 3; corrected
0.78 and 1.20; before 0.96 and 1.04; δ = 10 µs; a one-off check, not in the stored tables). **But the pairs' total gets worse, not better**
(4 of 9 in range), so this error was hiding part of the miss.

## 3. The pairs and the trio cannot both be right yet

Points whose measured collision rate lies inside the simulation's 4–15 µs range:

| simulation | W1r pairs (9) | V1a and V1b, three boards (19) | median error of the three boards at 10 µs |
|---|---|---|---|
| as in the first report | 6 | 17 | +1 % |
| + corrected draw | 4 | 16 | +1 % |
| + 4 % other traffic | 7 | 10 | +26 % |
| + both | **8** | **7** | +25 % |

With both, V1b's points at high load (P10, P11, A34, A37, A40) are 10–21 % too high even at δ = 4 µs.
Other traffic is modelled as one ordinary station with frames of our length; real beacons are
shorter or longer and some are too weak for a board to wait for. That may matter and was not tested.

## What would settle it

A session **with the sniffer running** that has pairs and trios in rotated order. It would give the
other networks' traffic and the queues for both, together. This is a possible later session, for
Mohamed to decide; **nothing in the paper needs it**: the paper does not claim to predict the
absolute loss on these radios, and the measured capacity ratio (3.28) does not use this simulation.
