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

## Outcome — added 2026-12-04, after the session; nothing above this line was changed

* **The session:** `results/hw/channel24/v1b_2026-12-04` (commit `9e0a1d48`), run remotely from
  Mohamed's PC. Preflight **GO** on the first run (2 020.6 / 2 067.4 / 2 345.3 µs). The plan's sha256
  `33f49815c5e2…` was deployed unchanged on all three nodes; 88 of 88 windows ran; every power read
  back 15 dBm; frame burst 0; throttling 0; no transmit drop. The sniffer dropped 0 packets. Rate
  checks 2 019.7–2 367.7 µs, background b 0.091 %, each board's control loss ≤ 0.18 %. **Valid.**
* **Scored** (`python analysis/v1b.py --score …`, `results/raw/v1b_v1b_2026-12-04.csv`):

| point | measured loss (95 % interval) | simulation | error | held |
|---|---|---|---|---|
| V1b 44/s | 0.00238 (0.00193–0.00283) | 0.00206 | −13.3 % | **yes** |
| V1b 62/s | 0.00437 (0.00349–0.00526) | 0.00382 | −12.6 % | **yes** |
| V1b 78/s | 0.00602 (0.00491–0.00713) | 0.00614 | +2.0 % | **yes** |
| P6 | 0.00725 | 0.00779 | +7.4 % | yes |
| P7 | 0.01092 | 0.01139 | +4.3 % | yes |
| P8 | 0.01414 | 0.01549 | +9.5 % | yes |
| P9 | 0.01732 (0.01497–0.01968) | 0.02102 | +21.4 % | **no** |
| P10 | 0.02732 | 0.03037 | +11.1 % | yes |
| P11 | 0.04970 | 0.05600 | +12.7 % | yes |
| P12, P13 | 0/4 usable windows each (senders short of their rate) | | | not scored |
| A22 | 0.00589 (0.00510–0.00668) | 0.00820 | +39.2 % | **no** |
| A25 | 0.00918 (0.00761–0.01076) | 0.01130 | +23.1 % | **no** |
| A28 | 0.01328 | 0.01441 | +8.5 % | yes |
| A31 | 0.01562 (0.01088–0.02035) | 0.01845 | +18.1 % | **no** |
| A34 | 0.02147 | 0.02444 | +13.8 % | yes |
| A37 | 0.03161 | 0.03498 | +10.7 % | yes |
| A40 | 0.05881 | 0.06541 | +11.2 % | yes |

* **V1b held at all three points.** The first test of a hardware-calibrated model of these radios on
  loads it was not calibrated on: −13.3, −12.6 and +2.0 %.
* **HS1 held at 9 of 13 scored points; it failed at P9, A22, A25 and A31.** Every one of the 13
  errors is positive: **the simulation loses more than the hardware at every sweep point** (+4 … +39 %).
* **My expectations:** V1b held, right. HS1: I expected misses at the top loads (P11, A37, A40), on
  the side where the hardware loses less. The side was right, but the places were wrong: the top
  loads held, and the misses came at A22–A31 and P9.
* **Read from the measured curve (not scored):** loss reaches 5 % between P10 and P11 (at about
  N = 11.0) and between A37 and A40 (about N = 39.0). The simulation's crossings are 10.8 and 38.5.
  **This is a three-radio curve; it is not the four-radio diamonds and not N real stations.**
