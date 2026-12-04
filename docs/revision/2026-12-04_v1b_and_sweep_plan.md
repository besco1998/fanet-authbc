# V1b and the hardware delivery sweep: a plan (DRAFT for Mohamed's approval)

*Drafted 2026-12-04. Two requests of that day:
* Mohamed's choice after C2 scored "none fits": **C2 becomes calibration, then V1b tests the model
  on new loads.**
* His request for **hardware delivery curves that sweep the node range as ns-3 does**, not only the
  95 % crossings (Fig. 5 of `results.pdf`).

Nothing below is registered or run until he approves it. Then the predictions go into
`predictions/V1b.md` and `predictions/HS1.md`, each tagged, before the session.*

## 1. What C2 gives as calibration (measured 2026-12-04; `predictions/C2.md`, Outcome)

| | Pi 4 (pi-A, pi-B) | Pi 3 |
|---|---|---|
| wait after **its own** frame (C1) | 50 µs | 93 µs |
| wait after **another's** frame (C2) | **94 µs** (0.5th percentile; starts on 94 + 20k µs) | **91 µs** |
| counter drawn when the medium is busy | **uniform over 16 slots** (0–15; 96 % of fresh frames; each slot 5.6–6.9 %) | **0 in 90 %** of fresh frames (89.5 % at 87/s, 91.1 % at 52/s) |
| countdown | **legacy** (a frozen counter is in slot 0 in 0.8–1.0 % of frames) | starts at its wait in 72–78 % of frozen frames |
| the same at 52 and 87 frames/s? | yes, within 0.2 points | yes, within 1.6 points |

**Not explained:** the 4–5 % of Pi 4 frames past slot 15 (the boards' beacons, 24.8 frames/s, are
not counted as busy; untested), and why the wait is longer after a received frame. **C2 used as
calibration is never used to score anything.** That is the rule C1 already follows.

## 2. What changes in the model (Law 8: a change to the model, for your approval)

* **The event simulation** (`authbc.sim.dcf_matched`): a station gets a second wait, `d_rx`, used
  when the busy period that just ended was another station's frame. Its own frame still uses `d`.
  The deferral draw and the countdown come from §1. A test holds the current behaviour when
  `d_rx = d`.
* **The closed form** (`authbc.models.matched_station`, (H5)–(H13)): it takes one wait per station
  type. With two waits, the kernels change: a deferring station's slots are counted from d_rx, a
  post-backoff's from d. **I propose a development check against the simulation first (not
  validation, as for U-M1), then a registered U-M2 on new cells, before V1b scores the closed form
  on hardware.** If U-M2 fails, V1b scores the simulation only and the closed form's failure is
  recorded.

## 3. V1b, the test (registered after U-M2)

* **The same trio and place as C2:** the 1 m triangle, the TP-Link as sniffer, 802.11b at
  1 Mb/s, 15 dBm, frame burst off, and the preflight first.
* **New loads:** **44, 62 and 78 frames/s** per board (u ≈ 0.25, 0.35, 0.44). They are neither
  C2's 52 and 87 nor V1a's 70.
* **Scored:** each point's measured loss (W1d's definition, background subtracted, 95 % interval
  over five windows) against:
  * the calibrated closed form, **±15 %** (V1a's tolerance, not widened);
  * the calibrated simulation, the same band;
  * ns-3 with the standard rule beside them, reported only.
* **Board time:** 15 trio windows plus 5 controls plus rate checks, **about 30 minutes**.

## 4. The delivery sweep (registered with V1b, the same evening)

The four diamonds in Fig. 5 come from **four** radios (the TP-Link as the fourth station) at the
crossing only. A sweep needs a choice, so here are two options:

| | **A. Three radios, the triangle (recommended)** | B. Four radios, the 1 m square |
|---|---|---|
| radios | pi-A, pi-B, the Pi 3; each sends the load of **N/3** nodes | the four of W1j; each sends N/4 |
| the TP-Link | stays the sniffer: frame-level data for every point | is a station: no sniffer |
| setup | none: the boards stay where they are | rebuild the square and re-balance the powers (W1i, W1l, W1m ended with no session) |
| same evening as V1b | yes | no: V1b needs the triangle and the sniffer |
| compared with the diamonds | **no**: a separate, three-radio curve with its own prediction | yes, the same setup |

**The points**, as ns-3's grid for the 802.11b panels:
* per-record signing (146 B, 50 frames/s per node): N = 6, 7, …, 13 (8 points);
* AUTHBC (173 B, 12.5 frames/s per node): N = 22, 25, …, 40 (7 points);
* 4 windows of 30 s per point, as W1j; controls and rate checks as W1j.

**Board time:** 15 points × 4 × 30 s, plus controls, **about 35 minutes**.

**Registered for each point:** the calibrated simulation of the three (or four) boards at that
equivalent load, with a ±3-point band on delivery. The crossings are read from the measured curve
as in W1j. **The curve is drawn as its own series in Fig. 5,** labelled with its radios. It is never
joined to ns-3's or the model's curve of N real stations. The four-radio diamonds stay as they are.

## 5. One evening, in order (option A)

| step | time |
|---|---|
| preflight (warm boards; F129 may need the first one repeated) | 3–6 min |
| V1b | ~30 min |
| the sweep | ~35 min |
| rate checks, revert, fetch | ~5 min |
| **total** | **about 75 minutes**, run from your PC in VS Code as C2 was |

## 6. Desk work before any board time (mine, about one day)

1. `d_rx` in the simulation, with its test; the C2 calibration as a parameter file.
2. The closed form with two waits; the development check; U-M2 registered and run.
3. V1b's and the sweep's predictions generated; both registered and tagged.
4. You approve the two registrations; then the evening above.
