# U-T1 — the capacity ratio at 802.11b when the senders' timers are strict

*Registered 2026-12-20, before any U-T1 run; the time is the commit's. Decided by Mohamed on
2026-12-20 ("run the two ns-3 checks"). Code: `analysis/ut1.py`, `analysis/access_rule_sim.c`
(`tests/test_ut1.py`); runs: `ns3/run_uw1_ut1.py`; cells in `ns3/run_unified.py`, imported from it.*

## Why

Capacities are simulated with the **designated source**, which draws each frame's instant anew in
its period. A telemetry timer keeps its phase. The paper states that the two sources deliver the
same on average, from runs at 802.11a. An event simulation of the standard's access rule agrees at
802.11a. At 802.11b, with about ten stations, it does not: the crossing of per-record signing rises,
AUTHBC's hardly moves, and the ratio falls from 3.20 to 3.05. U-T1 tests that in ns-3.

## The cells

802.11b at 1 Mb/s, equal power, W = 32, the crossing of 95 % mean delivery. Two designs and two
sources:

| | frame | frames/s | node counts |
|---|---|---|---|
| per-record signing | 146 B | 50 | 9, 10, 11 |
| AUTHBC | 173 B | 12.5 | 28, 30, 32, 34 |

* **FZ:** strictly periodic, each station's phase drawn once and frozen for the run.
* **J01:** the same, with every frame delayed by U(0, 0.1 ms), as a real timer jitters.
* The designated source's crossings are stored: 9.72 and 31.03, ratio 3.19
  (`results/raw/unified_d1_runs.csv`, 30 seeds). They are not run again.

## Predictions (`python analysis/ut1.py --predict`, 12 streams of 400 runs of 20 s per point)

| source | per-record signing | AUTHBC | ratio |
|---|---|---|---|
| redrawn | 9.66 | 30.95 | 3.204 |
| FZ | 10.21 | 31.22 | 3.057 |
| J01 | 10.24 | 31.16 | 3.043 |

## What is run

The audit twin (gate 9/9 today), 20 simulated seconds, **200 seeds** (1–200) at every point: 2 800
runs. Frozen phases make one run depend on its phases, so the spread between runs is about seven
times the designated source's. With 200 seeds the standard error of the ratio is about 0.03.

## Scored, for each source

* **T1, T2:** ns-3's crossing lies within ±3 % of the prediction, for per-record signing and AUTHBC.
* **T3:** ns-3's ratio lies within ±3 % of the prediction.
* **T4, the claim that matters:** the ratio is lower than the designated source's. It holds if the
  bootstrap 95 % interval of the difference lies wholly below zero (seeds resampled separately at
  every point; 10 000 resamples).

If a mean curve does not cross 0.95 inside its grid, the scorer stops and Mohamed is asked. Nothing
is re-gridded.

## Outcomes, fixed before the runs

| result | what the paper and the thesis then say |
|---|---|
| T4 holds for both sources | the statement that the two sources deliver the same is limited to 802.11a, and ns-3's own crossings and ratio for strict timers are given |
| T4 holds for one source only | the same limit, with both ratios given and the difference stated |
| T4 fails for both | no effect of the source on the ratio is claimed; the statement stays limited to 802.11a, where it was tested |

A miss of T1–T3 with T4 held is reported as the event simulation's error, and ns-3's numbers are the
ones quoted.

## Expectations `[agent]`

* T4 holds for both sources. T1 and T3 hold. T2 holds, with the widest interval.

## Disclosure

* **Seen before:** the designated source's crossings; U-J's frozen and jittered sources at 802.11a,
  where frozen phases gave crossings 4 % lower in both cells and 0.1 ms of jitter 2 % higher, each
  from 30 seeds with wide intervals; the follow-up of October on 1 260 fresh runs, where the sources
  agreed.
* **The event simulation is not independent of ns-3's rule:** both follow the standard's access rule.
  They differ in how each station counts its slots.
* No U-T1 run has been made.
