# The hardware simulation with F144's errors fixed: a trial on the stored sessions

*2026-12-31. Asked by Mohamed: try it here first; no board session. **A development check, not a
validation and not a registration.** V1a, C2 and V1b are the sessions the errors were found on. No
registered outcome, and nothing in the paper or thesis, changes.*

Code: `analysis/hw_sim_fixed.py`, `src/authbc/sim/dcf_matched.py` (`tie_collides`, off by default).
Tests: `tests/test_hw_sim_fixed.py`. Table: `results/raw/hw_sim_fixed.csv`.

## Expected, written before the comparison was run

1. **Tie rule alone (δ = 4 µs):** the collision rate rises 2–6 %, as F144's 4.1 µs column; it stays
   under the hardware's at nearly every point (−43 … −7 %).
2. **With capture:** the loss at δ = 4 µs falls to about ¾ of that, so it is now **too low** almost
   everywhere. The old agreement at V1b's three loads disappears. That is the two errors separating.
3. **δ from 4 to 15 µs:** changes the loss by tens of per cent at low load, little at high load. The
   counter grids after a frame are at most 4 µs apart modulo a slot (10, 14, 13, 11 µs), so above
   4 µs only frames that find the medium idle are affected. The hardware should fall inside the
   range at most points, not at A22.
4. **W1r's pairs** (two senders, so capture plays no part; not used in the calibration or the
   diagnosis): the hardware inside the range if (3) is the right cause. This is the most useful check.

---
*Everything above was committed (`600d58e5`) before the comparison ran; below was added after it.*

## The answer

> **Read with `2026-12-31_two_board_mismatch.md`, written later the same day.** The radios' frames
> wait longer than this simulation's. When that is corrected the pairs come into range but the three
> boards leave it, so the 17 of 19 below was partly errors cancelling.

* **The fixes do what the diagnosis said for three boards.** With them, the measured loss lies inside
  the simulation's 4–15 µs range at **17 of 19** points of V1a and V1b. The exceptions are A22 (the
  simulation is above at every δ, +6 … +65 %) and A40 (below at every δ, −14 … −5 %).
* **At δ = 4 µs the fixed simulation is worse than the old one on V1a's and V1b's three loads**
  (−18 … −34 % against −13 … +9 %). That confirms F144: the old agreement was two errors cancelling.
* **Without a measured δ the simulation is not a sharp prediction:** at 44 frames/s the range spans
  −34 … +28 %. It narrows to −12 … +2 % at P11.
* **It does not hold for two boards.** W1r's pairs were in neither the calibration nor the diagnosis,
  and capture plays no part in them. The measured loss is inside the range at **6 of 9**. One miss
  is a hair (−1 %); the other two are the pairs with the Pi 3 at the highest load, where the
  simulation is 22 % and 35 % too low even at 15 µs (AC's measured interval is wide, ±34 %; BC's is
  ±7 %).
* **So F144's two errors are not the whole story.** The simulation still misses
  collisions between two radios that it does not miss with three. **The cause is not identified.** In every pair window the two boards lost
  similar numbers of each other's frames, as real collisions would give, so receiver faults are an
  unlikely cause. W1r is an older session (22 November, side by side, before C1 and C2 calibrated the
  timing rule), so a change in the radios between sessions is not ruled out.

Against the expectations: 1 and 2 held; 3 held except A40, which was not expected; **4 failed at three
of nine points.**

![Simulated against measured loss](2026-12-31_fixed_hw_simulation_trial.png)

## Three boards: the pair loss, simulation against measured

The V1a and V1b points; capture winners from C2 only.

| point | frames/s per board | measured loss (± 95 %) | before | 4 µs | 8 µs | 10 µs | 12 µs | 15 µs |
|---|---|---|---|---|---|---|---|---|
| V1A ABC | 52 | 0.00294 (± 0.00096) | -0 % | -26 % | -6 % | +8 % | +18 % | +35 % |
| V1A ABC | 70 | 0.00501 (± 0.00124) | -3 % | -27 % | -9 % | +0 % | +9 % | +26 % |
| V1A ABC | 87 | 0.00697 (± 0.00101) | +9 % | -18 % | -1 % | +8 % | +14 % | +27 % |
| V1B ABC | 44 | 0.00238 (± 0.00045) | -13 % | -34 % | -12 % | -3 % | +12 % | +28 % |
| V1B ABC | 62 | 0.00437 (± 0.00089) | -10 % | -32 % | -14 % | -5 % | +6 % | +18 % |
| V1B ABC | 78 | 0.00602 (± 0.00111) | +2 % | -23 % | -5 % | +2 % | +14 % | +26 % |
| V1B P6 | 100 | 0.00725 (± 0.00172) | +7 % | -19 % | +1 % | +9 % | +18 % | +30 % |
| V1B P7 | 116.667 | 0.01092 (± 0.00166) | +4 % | -21 % | -6 % | +0 % | +7 % | +18 % |
| V1B P8 | 133.333 | 0.01414 (± 0.00127) | +10 % | -17 % | -3 % | +2 % | +10 % | +19 % |
| V1B P9 | 150 | 0.01732 (± 0.00235) | +20 % | -7 % | +5 % | +11 % | +17 % | +26 % |
| V1B P10 | 166.667 | 0.02732 (± 0.00230) | +11 % | -13 % | -4 % | +0 % | +5 % | +12 % |
| V1B P11 | 183.333 | 0.04970 (± 0.00379) | +13 % | -12 % | -6 % | -5 % | -2 % | +2 % |
| V1B A22 | 91.667 | 0.00589 (± 0.00079) | +39 % | +6 % | +30 % | +38 % | +50 % | +65 % |
| V1B A25 | 104.167 | 0.00918 (± 0.00158) | +23 % | -7 % | +7 % | +15 % | +22 % | +34 % |
| V1B A28 | 116.667 | 0.01328 (± 0.00396) | +9 % | -17 % | -8 % | -2 % | +5 % | +14 % |
| V1B A31 | 129.167 | 0.01562 (± 0.00474) | +19 % | -8 % | +3 % | +9 % | +14 % | +23 % |
| V1B A34 | 141.667 | 0.02147 (± 0.00252) | +14 % | -13 % | -3 % | +2 % | +7 % | +13 % |
| V1B A37 | 154.167 | 0.03161 (± 0.00360) | +11 % | -14 % | -6 % | -1 % | +2 % | +7 % |
| V1B A40 | 166.667 | 0.05881 (± 0.00285) | +11 % | -13 % | -10 % | -9 % | -7 % | -5 % |

About 10 µs fits these points best (18 of 19 within ±15 %; so does 8 µs). **That is not a result:**
they are the points the δ question came from. On W1r's pairs the same 10 µs is within ±15 % at 3 of 9.

## W1r: the collision rate, simulation against measured

The layout differs from C2's, so C2's winners do not apply and only the collision rate is compared.

| point | frames/s per board | measured loss (± 95 %) | before | 4 µs | 8 µs | 10 µs | 12 µs | 15 µs |
|---|---|---|---|---|---|---|---|---|
| W1R AB | 131 | 0.00369 (± 0.00041) | -64 % | -46 % | -19 % | -0 % | +15 % | +36 % |
| W1R AC | 131 | 0.00408 (± 0.00059) | -50 % | -50 % | -24 % | -10 % | +5 % | +25 % |
| W1R BC | 131 | 0.00495 (± 0.00039) | -58 % | -58 % | -37 % | -25 % | -14 % | +3 % |
| W1R ABC | 87 | 0.00902 (± 0.00145) | -16 % | -14 % | +4 % | +13 % | +20 % | +33 % |
| W1R AB | 183 | 0.00813 (± 0.00084) | -75 % | -48 % | -27 % | -15 % | -5 % | +12 % |
| W1R AC | 183 | 0.00821 (± 0.00134) | -41 % | -41 % | -22 % | -11 % | +1 % | +14 % |
| W1R BC | 183 | 0.00941 (± 0.00123) | -48 % | -48 % | -32 % | -23 % | -12 % | -1 % |
| W1R ABC | 122 | 0.01685 (± 0.00315) | -5 % | -1 % | +12 % | +19 % | +25 % | +35 % |
| W1R AB | 222 | 0.01619 (± 0.00667) | -79 % | -40 % | -25 % | -17 % | -10 % | +2 % |
| W1R AC | 222 | 0.02215 (± 0.00750) | -49 % | -49 % | -39 % | -34 % | -28 % | -22 % |
| W1R BC | 222 | 0.02640 (± 0.00197) | -57 % | -57 % | -49 % | -45 % | -40 % | -35 % |
| W1R ABC | 148 | 0.03966 (± 0.00646) | -26 % | -23 % | -15 % | -11 % | -8 % | -3 % |

## Checks

* With the new options off, the simulation gives the same frames, losses and traces as before in 30 of
  30 runs, so the registered predictions are untouched.
* The δ = 4 µs column agrees with the diagnosis's 4.1 µs column (the same simulator, other seeds). A second full run gave an
  identical table. About 10⁶ frames were simulated per point and variant.
* **The capture winners are not stable between sessions.** From C2, pi-A decodes pi-B over the Pi 3
  in 0.75 and pi-B decodes pi-A over the Pi 3 in 0.68; solved from V1b they would be 0.87 and 0.86.
  The mean loss hardly depends on this, because one of the two frames is received either way; the
  loss of a single link does.

## What this means for a new board session

I would **not** register a session on this simulation yet: it would test a wide range, and the pairs
show a known miss. Before that:
1. explain the two-board miss from the stored W1r and C1/C2 records (no boards needed);
2. measure δ, or accept the range and register the range itself as the prediction;
3. then one session with pairs **and** trios, in a rotated order, with A22's load repeated.

The capacity ratio (3.28 measured) does not use this simulation, and the paper already says the model
does not predict absolute loss on these radios.
