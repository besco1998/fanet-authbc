# V1b and HS1 — the calibrated simulation against the hardware: three loads, and a delivery sweep

*Registered 2026-12-04, before the session; the time is the commit's. Plan:
`docs/revision/2026-12-04_v1b_and_sweep_plan.md`. Approved by Mohamed on 2026-12-04:
* option A, three radios in the triangle, one evening;
* "today: simulation only". The closed form with two waits is not scored here; it gets its own
  development check, U-M2 and a hardware test later.

Code: `analysis/v1b.py` (predictions, plan, scoring), `analysis/c2_calibrate.py`
(`results/raw/c2_calibration.csv`), `authbc.sim.dcf_matched` with `d_rx_s`. Tests:
`tests/test_v1b.py`, `tests/test_c2_frames.py`. Predictions: `results/raw/v1b_predictions.csv`.
Plan: `experiments/channel24/plan_v1b.txt` (sha256 `33f49815c5e2…`, 88 windows).*

## The model under test

The matched event simulation of the three boards, δ = 4 µs, 30 seeds × 120 s per point. Its inputs
are all measured on sessions that V1b and HS1 do not score:

| | Pi 4 (pi-A, pi-B) | Pi 3 | from |
|---|---|---|---|
| wait after its own frame | 50 µs | 93 µs | C1 |
| post-transmission draw | 46.4 % at 0, the rest uniform over 1–13 | 3.4 % at 0, the rest over 1–24 | C1 |
| wait after another's frame (d_rx) | 94 µs | 91 µs | C2 (calibration) |
| draw when the medium is busy | uniform over 0–15 | 90.0 % at 0, the rest over 1–24 | C2 (calibration) |
| countdown | legacy | legacy | C2 (calibration) |

Nothing is fitted to the loads below.

## V1b — the trio at three new loads

* **The session:** pi-A, pi-B and the Pi 3 in the 1 m triangle (C2's places, unmoved); the TP-Link
  sniffer on Blue 2 recording; 802.11b at 1 Mb/s, channel 11, frame burst off, every power 15 dBm,
  read back; the 145 B UDP frame, each at an instant drawn anew in its period.
* **Points:** 44, 62 and 78 frames/s per board, none of C2's (52, 87) or V1a's (70). There are five
  rounds, rotated, with a control (one board at 50/s, 25 s) after each.
* **Measured (V1a's definition, `dsss_three.window_rows`):** the trio's frames received by the other
  two boards over frames sent × 2. The loss is 1 − that, less the background b from the controls,
  with a 95 % Student-t interval over the usable windows.
* **Scored:** the simulation's loss within **±15 %** of the measured loss at each point (V1a's
  tolerance, not widened). A point needs three usable windows.

| point | per board (frames/s) | u | simulation's loss (± s.e.) | window (s) |
|---|---|---|---|---|
| ABC 44 | 44 | 0.246 | 0.00206 (0.00011) | 155 |
| ABC 62 | 62 | 0.347 | 0.00382 (0.00010) | 60 |
| ABC 78 | 78 | 0.436 | 0.00614 (0.00010) | 35 |

## HS1 — the delivery sweep, three radios at the equivalent N

* **The same session, after V1b.** Each board sends the offered load of **N/3 nodes** at the design
  operating point:
  * per-record signing: 118 B UDP (ns-3 frame 146 B), 50 frames/s per node, at N = 6 … 13;
  * AUTHBC: 145 B UDP (173 B), 12.5 frames/s per node, at N = 22, 25, … , 40.

  This is ns-3's grid for Fig. 5's 802.11b panels. Points run in ascending N, four windows of
  30 s each, with a control after each design.
* **Measured and scored as V1b** (the loss less b, the same ±15 %), at every point with offered
  occupancy **u < 0.95**.
  * **P12 and P13 (u ≥ 0.95) are reported, not scored.** The boards' queues grow there, and the
    simulation does not count frames never sent.
  * A point with fewer than three usable windows (a sender short of 98 % of its rate, a transmit
    drop, or more than 1 % late) is reported, not scored.
* **It is a three-radio curve.** It is drawn as its own series, never joined to ns-3's or the
  model's curve of N real stations, and never compared with the four-radio diamonds (W1j, W1k,
  W1n).

| point | N | per board (frames/s) | u | simulation's loss (± s.e.) |
|---|---|---|---|---|
| P6 | 6 | 100 | 0.494 | 0.00779 (0.00013) |
| P7 | 7 | 116.667 | 0.577 | 0.01139 (0.00013) |
| P8 | 8 | 133.333 | 0.659 | 0.01549 (0.00017) |
| P9 | 9 | 150 | 0.742 | 0.02102 (0.00014) |
| P10 | 10 | 166.667 | 0.824 | 0.03037 (0.00013) |
| P11 | 11 | 183.333 | 0.906 | 0.05600 (0.00020) |
| P12 | 12 | 200 | 0.989 | 0.08659 (0.00028), reported only |
| P13 | 13 | 216.667 | 1.071 | 0.08571 (0.00021), reported only |
| A22 | 22 | 91.667 | 0.513 | 0.00820 (0.00010) |
| A25 | 25 | 104.167 | 0.583 | 0.01130 (0.00013) |
| A28 | 28 | 116.667 | 0.652 | 0.01441 (0.00016) |
| A31 | 31 | 129.167 | 0.722 | 0.01845 (0.00015) |
| A34 | 34 | 141.667 | 0.792 | 0.02444 (0.00016) |
| A37 | 37 | 154.167 | 0.862 | 0.03498 (0.00021) |
| A40 | 40 | 166.667 | 0.932 | 0.06541 (0.00020) |

## Validity (fixed here)

* The preflight says GO. A first RETRY at 1 666 µs (F129) may be followed by one more, with nothing
  re-tuned.
* The deployed plan's sha256 equals this commit's `plan_v1b.txt` on every node.
* Frame burst is 0 before and after; every power reads back 15 dBm.
* Rate checks lie in 1.9–2.6 ms; the background b ≤ 1 %; each board's control loss ≤ 1 %.
* A failure of any of these voids the session; nothing is scored from a void session.

## My expectations `[agent]`

* **V1b holds at all three points.** The calibrated simulation reproduced V1a's measured loss
  within −8 … +5 % at 52, 70 and 87 frames/s (a development check on V1a's stored windows after
  calibrating on C2; disclosed below).
* **HS1:** the low-N points hold. At u ≥ 0.8 I expect the hardware to lose **less** than the
  simulation, because the radios capture the stronger of two colliding frames and the simulation
  has no capture (W1j's crossings lay 3–6 % above its prediction). P11, A37 and A40 may miss on the
  optimistic side of the hardware.

## Disclosure

* **Known:**
  * C1, C2 (its histograms, its gaps after another's frame, its verdict);
  * V1a and its measured losses at 52, 70 and 87 frames/s;
  * W1j, W1k and W1n's four-radio points;
  * U-M1.
* **The development check, after the calibration and before this registration:** the calibrated
  simulation (δ = 4 µs) gives 0.00271 / 0.00488 / 0.00731 at V1a's 52 / 70 / 87 frames/s, against
  V1a's measured 0.00294 / 0.00501 / 0.00697. With δ = 15 µs it gives 0.00523 / 0.00822 / 0.01160,
  so δ stays at 4 µs as C2 registered. Nothing was tuned on V1a: the calibration uses C2 only.
* None of V1b's or HS1's windows has been run.
