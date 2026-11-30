# U-M1 — the hardware-matched model's fixed form against the event simulation, on new cells

*Registered 2026-11-30, before any U-M1 run; the time is the commit's. Decided by Mohamed on
2026-11-30 (`docs/DECISIONS.md`, "the matched model accepted, with two amendments", and "a bug in
the matched event simulation, and the three-station limit"). Code: `analysis/um1.py`
(`tests/test_um1.py`).*

## Why

* **The derivation** (`docs/reports/2026-11-29_matched_model/`) was accepted with two amendments.
  Its development check (`analysis/matched_check.py`, 75 cells) was used to find the model's
  correction, so it is **development evidence, not validation**. This registration is the test.
* **The first form failed under H-all** (one fresh-draw kernel for every co-waiter): 1.18–1.29 times
  the simulated loss at 10–30 stations, as recorded on 2026-11-29. **It stays failed as recorded.**
  It was a development check, not preregistered, so no tag is backdated for it.
* **The simulation had a bug** (a post-backoff counter of 0 survived as a stale 0), fixed on
  2026-11-30 with a regression test before this registration (LOGBOOK 2026-11-30). U-M1 uses the
  corrected simulation.

## The model under test

`authbc.models.matched_station` at this commit: the kernels (H5)–(H7), the many-station form
(H8)–(H10) and the few-station form (H11)–(H13) of the document. The event simulation is
`authbc.sim.dcf_matched`; the two share no code. The only measured inputs are C1's calibration
shapes (`results/raw/c1_c1_2026-11-27.csv`, medians over the saturated windows).

## The readings

Four, the draw × the countdown (Mohamed's amendment (b), `analysis/matched_check.radios`):

| reading | a frame that finds the medium busy draws | a counter held when the medium turns idle starts after |
|---|---|---|
| H-post | uniform over the measured window | c idle slots (legacy) |
| H-all | C1's shape | c idle slots (legacy) |
| H-post early | uniform, one slot wider (C1's observed range kept) | max(c − 1, 0): decremented at the DIFS boundary |
| H-all early | C1's shape, raised one slot (its observed shape is C1's) | max(c − 1, 0) |

## The cells (new)

* **Sixteen cases, each under the four readings: 64 cells.**
  * **Few stations:** the trio (two Pi 4s and the Pi 3) at 61 and 78 frames/s, not V1a's 52, 70,
    87; four and five Pi 4s at u = 0.35 and 0.45; a mixed four (two Pi 4s, two Pi 3s) at u = 0.40;
    four Pi 4s with a 300 B frame at u = 0.40.
  * **Many stations:** 15, 25 and 40 Pi 4s at u = 0.35 and 0.45; swarms of 15 and 30 with a third
    of them Pi 3s at u = 0.40, the first test of the type mix x_c.
* **New:** `python analysis/um1.py --scan` finds no development cell at any U-M1 cell's stations,
  Pi 3 count, rate and frame. Seeds 121–180; the development check used 1–120.
* **Constants:** 802.11b at 1 Mb/s, slot 20 µs, detection window 4 µs; the Pi 4s wait 50 µs, the
  Pi 3 93 µs; 145 B of UDP payload (T_f 1864 µs) unless stated.

## Predictions (`python analysis/um1.py --markdown`, generated)

| cell | form | stations (Pi 3) | frames/s | frame | T_f (µs) | u | reading | **model loss (%)** | stated limit |
|---|---|---|---|---|---|---|---|---|---|
| M1TRIO61 | few | 3 (1) | 61 | 145 B | 1864 | 0.341 | H-post | **0.269** | — |
| M1TRIO61 | few | 3 (1) | 61 | 145 B | 1864 | 0.341 | H-all | **0.416** | — |
| M1TRIO61 | few | 3 (1) | 61 | 145 B | 1864 | 0.341 | H-post early | **0.273** | — |
| M1TRIO61 | few | 3 (1) | 61 | 145 B | 1864 | 0.341 | H-all early | **0.416** | — |
| M1TRIO78 | few | 3 (1) | 78 | 145 B | 1864 | 0.436 | H-post | **0.414** | at the edge of the three-station limit (u >= 0.45) |
| M1TRIO78 | few | 3 (1) | 78 | 145 B | 1864 | 0.436 | H-all | **0.662** | at the edge of the three-station limit (u >= 0.45) |
| M1TRIO78 | few | 3 (1) | 78 | 145 B | 1864 | 0.436 | H-post early | **0.421** | at the edge of the three-station limit (u >= 0.45) |
| M1TRIO78 | few | 3 (1) | 78 | 145 B | 1864 | 0.436 | H-all early | **0.662** | at the edge of the three-station limit (u >= 0.45) |
| M1F4U35 | few | 4 (0) | 46.94 | 145 B | 1864 | 0.350 | H-post | **0.568** | — |
| M1F4U35 | few | 4 (0) | 46.94 | 145 B | 1864 | 0.350 | H-all | **1.452** | — |
| M1F4U35 | few | 4 (0) | 46.94 | 145 B | 1864 | 0.350 | H-post early | **0.604** | — |
| M1F4U35 | few | 4 (0) | 46.94 | 145 B | 1864 | 0.350 | H-all early | **1.469** | — |
| M1F4U45 | few | 4 (0) | 60.35 | 145 B | 1864 | 0.450 | H-post | **0.944** | — |
| M1F4U45 | few | 4 (0) | 60.35 | 145 B | 1864 | 0.450 | H-all | **2.412** | — |
| M1F4U45 | few | 4 (0) | 60.35 | 145 B | 1864 | 0.450 | H-post early | **1.003** | — |
| M1F4U45 | few | 4 (0) | 60.35 | 145 B | 1864 | 0.450 | H-all early | **2.449** | — |
| M1F5U35 | few | 5 (0) | 37.55 | 145 B | 1864 | 0.350 | H-post | **0.724** | — |
| M1F5U35 | few | 5 (0) | 37.55 | 145 B | 1864 | 0.350 | H-all | **1.799** | — |
| M1F5U35 | few | 5 (0) | 37.55 | 145 B | 1864 | 0.350 | H-post early | **0.768** | — |
| M1F5U35 | few | 5 (0) | 37.55 | 145 B | 1864 | 0.350 | H-all early | **1.834** | — |
| M1F5U45 | few | 5 (0) | 48.28 | 145 B | 1864 | 0.450 | H-post | **1.229** | — |
| M1F5U45 | few | 5 (0) | 48.28 | 145 B | 1864 | 0.450 | H-all | **2.983** | — |
| M1F5U45 | few | 5 (0) | 48.28 | 145 B | 1864 | 0.450 | H-post early | **1.302** | — |
| M1F5U45 | few | 5 (0) | 48.28 | 145 B | 1864 | 0.450 | H-all early | **3.061** | — |
| M1MIX4U40 | few | 4 (2) | 53.65 | 145 B | 1864 | 0.400 | H-post | **0.516** | — |
| M1MIX4U40 | few | 4 (2) | 53.65 | 145 B | 1864 | 0.400 | H-all | **0.640** | — |
| M1MIX4U40 | few | 4 (2) | 53.65 | 145 B | 1864 | 0.400 | H-post early | **0.523** | — |
| M1MIX4U40 | few | 4 (2) | 53.65 | 145 B | 1864 | 0.400 | H-all early | **0.644** | — |
| M1F4B300U40 | few | 4 (0) | 32.22 | 300 B | 3104 | 0.400 | H-post | **0.656** | — |
| M1F4B300U40 | few | 4 (0) | 32.22 | 300 B | 3104 | 0.400 | H-all | **1.765** | — |
| M1F4B300U40 | few | 4 (0) | 32.22 | 300 B | 3104 | 0.400 | H-post early | **0.695** | — |
| M1F4B300U40 | few | 4 (0) | 32.22 | 300 B | 3104 | 0.400 | H-all early | **1.790** | — |
| M1M15U35 | many | 15 (0) | 12.52 | 145 B | 1864 | 0.350 | H-post | **1.250** | — |
| M1M15U35 | many | 15 (0) | 12.52 | 145 B | 1864 | 0.350 | H-all | **2.579** | H-all many-station: optimistic by up to 8 % |
| M1M15U35 | many | 15 (0) | 12.52 | 145 B | 1864 | 0.350 | H-post early | **1.318** | — |
| M1M15U35 | many | 15 (0) | 12.52 | 145 B | 1864 | 0.350 | H-all early | **2.718** | H-all many-station: optimistic by up to 8 % |
| M1M15U45 | many | 15 (0) | 16.09 | 145 B | 1864 | 0.450 | H-post | **2.205** | — |
| M1M15U45 | many | 15 (0) | 16.09 | 145 B | 1864 | 0.450 | H-all | **4.095** | H-all many-station: optimistic by up to 8 % |
| M1M15U45 | many | 15 (0) | 16.09 | 145 B | 1864 | 0.450 | H-post early | **2.311** | — |
| M1M15U45 | many | 15 (0) | 16.09 | 145 B | 1864 | 0.450 | H-all early | **4.401** | H-all many-station: optimistic by up to 8 % |
| M1M25U35 | many | 25 (0) | 7.51 | 145 B | 1864 | 0.350 | H-post | **1.376** | — |
| M1M25U35 | many | 25 (0) | 7.51 | 145 B | 1864 | 0.350 | H-all | **2.804** | H-all many-station: optimistic by up to 8 % |
| M1M25U35 | many | 25 (0) | 7.51 | 145 B | 1864 | 0.350 | H-post early | **1.449** | — |
| M1M25U35 | many | 25 (0) | 7.51 | 145 B | 1864 | 0.350 | H-all early | **2.960** | H-all many-station: optimistic by up to 8 % |
| M1M25U45 | many | 25 (0) | 9.66 | 145 B | 1864 | 0.450 | H-post | **2.464** | — |
| M1M25U45 | many | 25 (0) | 9.66 | 145 B | 1864 | 0.450 | H-all | **4.483** | H-all many-station: optimistic by up to 8 % |
| M1M25U45 | many | 25 (0) | 9.66 | 145 B | 1864 | 0.450 | H-post early | **2.577** | — |
| M1M25U45 | many | 25 (0) | 9.66 | 145 B | 1864 | 0.450 | H-all early | **4.831** | H-all many-station: optimistic by up to 8 % |
| M1M40U35 | many | 40 (0) | 4.69 | 145 B | 1864 | 0.350 | H-post | **1.454** | — |
| M1M40U35 | many | 40 (0) | 4.69 | 145 B | 1864 | 0.350 | H-all | **2.940** | H-all many-station: optimistic by up to 8 %, measured at 10-30 stations only |
| M1M40U35 | many | 40 (0) | 4.69 | 145 B | 1864 | 0.350 | H-post early | **1.530** | — |
| M1M40U35 | many | 40 (0) | 4.69 | 145 B | 1864 | 0.350 | H-all early | **3.107** | H-all many-station: optimistic by up to 8 %, measured at 10-30 stations only |
| M1M40U45 | many | 40 (0) | 6.04 | 145 B | 1864 | 0.450 | H-post | **2.633** | — |
| M1M40U45 | many | 40 (0) | 6.04 | 145 B | 1864 | 0.450 | H-all | **4.731** | H-all many-station: optimistic by up to 8 %, measured at 10-30 stations only |
| M1M40U45 | many | 40 (0) | 6.04 | 145 B | 1864 | 0.450 | H-post early | **2.751** | — |
| M1M40U45 | many | 40 (0) | 6.04 | 145 B | 1864 | 0.450 | H-all early | **5.107** | H-all many-station: optimistic by up to 8 %, measured at 10-30 stations only |
| M1MIX15U40 | many | 15 (5) | 14.31 | 145 B | 1864 | 0.400 | H-post | **1.318** | — |
| M1MIX15U40 | many | 15 (5) | 14.31 | 145 B | 1864 | 0.400 | H-all | **1.972** | H-all many-station: optimistic by up to 8 % |
| M1MIX15U40 | many | 15 (5) | 14.31 | 145 B | 1864 | 0.400 | H-post early | **1.356** | — |
| M1MIX15U40 | many | 15 (5) | 14.31 | 145 B | 1864 | 0.400 | H-all early | **2.069** | H-all many-station: optimistic by up to 8 % |
| M1MIX30U40 | many | 30 (10) | 7.15 | 145 B | 1864 | 0.400 | H-post | **1.495** | — |
| M1MIX30U40 | many | 30 (10) | 7.15 | 145 B | 1864 | 0.400 | H-all | **2.209** | H-all many-station: optimistic by up to 8 % |
| M1MIX30U40 | many | 30 (10) | 7.15 | 145 B | 1864 | 0.400 | H-post early | **1.536** | — |
| M1MIX30U40 | many | 30 (10) | 7.15 | 145 B | 1864 | 0.400 | H-all early | **2.322** | H-all many-station: optimistic by up to 8 % |

## How it is scored

* **A cell holds** if the model's loss is within **±10 %** of the simulated loss, pooled over the
  cell's stations and averaged over 60 seeds of 120 s: |model/sim − 1| ≤ 0.10. Each cell is scored
  on its own. **The tolerance is fixed here and is not widened after the runs.**
* **Stated limits** (recorded 2026-11-30, with no tolerance change), marked in the table:
  * **H-all, many stations:** optimistic by up to 8 % at 10–30 stations, either countdown. At 40
    stations it was not measured.
  * **Three stations, u ≥ 0.45:** optimistic by up to 14 % under every reading, the standard rule
    included. No U-M1 cell is in that region; the trio at 78 frames/s (u = 0.436) is at its edge.
  * A cell inside a stated limit is scored like any other; a miss there is reported as failed, on
    the side the limit predicts or not.
* **Reported beside the verdict:** the simulated standard error, minimum and maximum over the
  seeds, and the side of each miss.
* **One cell recomputed independently** after the run: the model by hand, the simulation on fresh
  seeds.

## Procedure

1. This file, `analysis/um1.py` and `tests/test_um1.py` are committed and tagged `prereg-UM1`
   before any run.
2. `scripts/capped.sh um1 4G <log> -- .venv/bin/python analysis/um1.py --run`, then
   `python analysis/um1.py --score` → `results/raw/um1_runs.csv`, `results/raw/um1_scored.csv`.
3. The outcome is appended below the line. Nothing above it is edited.

## What U-M1 does not test

The radios. U-M1 checks the closed forms against a simulation of the same readings; whether the
radios follow any of them is C2's question, and the loss on hardware is V1b's.

---

## Outcome

*(appended after the run)*
