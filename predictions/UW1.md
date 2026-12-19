# U-W1 — the loss expression's collisions, sorted by who had waited (802.11a and 802.11b)

*Registered 2026-12-20, before any U-W1 run; the time is the commit's. Decided by Mohamed on
2026-12-20 ("run the two ns-3 checks"). Code: `analysis/uw1.py` (`tests/test_uw1.py`); runs:
`ns3/run_uw1_ut1.py`; cells in `ns3/run_unified.py`, imported from it.*

## Why

U-C1 sorted ns-3's collisions by the time between their starts. The three terms of the loss
expression (the paper's Eq. (6)) then failed one by one, although their total held. The terms can be
regrouped, without changing any number, by which of the colliding frames had **waited**, that is,
had drawn a backoff:

| part | expression |
|---|---|
| both waited | a K̄/(W + K̄) |
| one waited | a (4δν + 2γ/W) |
| neither waited | 2δν(1 − a) + γ² |

On stored traces this sort agrees with ns-3 at 802.11a and not at 802.11b. Both were read after the
fact. U-W1 tests it on cells never simulated.

## The model under test

Eqs. (6)–(7) as printed, at their fixed point (`pc.loss_periodic`, unchanged), split into the three
parts by `analysis/uw1.py:parts`. Nothing is fitted.

## The cells and predictions (`python analysis/uw1.py`, generated)

No stored CSV holds a cell's frame size and rate (`--scan`: 0 rows). Every load lies inside the
stated range of Eq. (7): eight or more other stations, occupancy at most 0.82. The loads are the
node counts nearest the root at 2, 5 and 10 % loss (802.11a) and at 2, 3.5 and 5 % (802.11b, where
10 % lies past 0.82).

| cell | frame | frames/s | seeds | loss level | N | occupancy | both waited | one waited | neither waited | p |
|---|---|---|---|---|---|---|---|---|---|---|
| WA400F20 | 400 B | 20 | 20 | 2 % | 31 | 0.38 | 0.01279 | 0.00436 | 0.00349 | 0.02064 |
| WA400F20 | 400 B | 20 | 20 | 5 % | 45 | 0.55 | 0.03627 | 0.00924 | 0.00429 | 0.04979 |
| WA400F20 | 400 B | 20 | 20 | 10 % | 58 | 0.71 | 0.07965 | 0.01511 | 0.00465 | 0.09941 |
| WA1100F25 | 1100 B | 25 | 80 | 2 % | 12 | 0.46 | 0.01598 | 0.00233 | 0.00137 | 0.01968 |
| WA1100F25 | 1100 B | 25 | 80 | 5 % | 17 | 0.65 | 0.04468 | 0.00485 | 0.00147 | 0.05099 |
| WA1100F25 | 1100 B | 25 | 80 | 10 % | 21 | 0.81 | 0.08759 | 0.00740 | 0.00137 | 0.09635 |
| WB130F16 | 130 B | 16 | 60 | 2 % | 21 | 0.51 | 0.01462 | 0.00294 | 0.00159 | 0.01915 |
| WB130F16 | 130 B | 16 | 60 | 3.5 % | 26 | 0.63 | 0.02903 | 0.00456 | 0.00169 | 0.03528 |
| WB130F16 | 130 B | 16 | 60 | 5 % | 29 | 0.71 | 0.04237 | 0.00567 | 0.00171 | 0.04976 |
| WB250F15 | 250 B | 15 | 100 | 2 % | 15 | 0.56 | 0.01577 | 0.00207 | 0.00092 | 0.01876 |
| WB250F15 | 250 B | 15 | 100 | 3.5 % | 18 | 0.67 | 0.02852 | 0.00303 | 0.00094 | 0.03249 |
| WB250F15 | 250 B | 15 | 100 | 5 % | 21 | 0.78 | 0.04907 | 0.00415 | 0.00089 | 0.05410 |

## What is run

* The audit twin with `--traceMac`, gated bit-identical today (`ns3/verify_audit_twin.py`, 9/9), the
  designated source, 20 simulated seconds, seeds from 1 to the number in the table: 780 runs.
* Each trace is classified by `unified_c1.diagnose`, the code of 2026-11-17, unchanged. A *group* is
  a set of transmissions that overlap. Its frames count as **both** if every frame of the group drew
  a backoff, **neither** if none did, and **one** otherwise.

## Scored

* Each of the three parts at each of the twelve loads: 36 values. A value **holds** if the
  prediction lies within ±10 % of the mean over seeds, or inside its bootstrap 95 % interval. This
  is U-C1's tolerance. It is not widened after the runs.
* **Claim A (802.11a):** each part holds by itself. It holds if at least 16 of the 18 values hold.
* **Claim B (802.11b):** the same, at least 16 of 18.
* **Reported, not scored:** the total p at each load.

## Outcomes, fixed before the runs

| result | what the paper and the thesis then say |
|---|---|
| A holds, B fails | "Sorted by who had waited, each part holds at 802.11a; at 802.11b only the total does" |
| A and B hold | "each part holds", with the stored 802.11b misses stated |
| A fails | no claim about the parts is made; the regrouped form stays as a derivation, and the total as the tested quantity |

## Expectations `[agent]`

* **A holds,** with 16–18 of 18.
* **B fails,** through "one waited" at the higher loads. ns-3 has more of these collisions than the
  expression, and the gap grows with the number of waiting stations.
* The total lies 1–8 % above ns-3 at every load, as in the stored campaigns.

## Disclosure

* **Read before this registration** (`python analysis/uw1.py --stored` → `results/raw/uw1_stored.csv`):
  * U-C1's traces (802.11a, cells C and D, 8 loads): 22 of 24 values within 10 %, −2.6 to +12.2 %;
  * U-D's D3 traces (802.11b, 8 loads): **11 of 24 within 10 %, −66 to +50 %.** Some of those loads
    lie outside Eq. (7)'s stated range.
* The regrouping was found on 19 December, with U-C1's split known. D3's split was read only on
  20 December, after the text of the paper had been drafted from U-C1's alone.
* No U-W1 run has been made.

---

## Outcome (2026-12-20)

*Scored once, after all 780 runs, with the registered code unchanged. Runs:
`results/raw/uw1_runs.csv`; score: `results/raw/uw1_scored.csv`.*

**Claim A (802.11a) holds: 17 of 18. Claim B (802.11b) holds: 16 of 18, the least that counts.**

The expression against ns-3 (positive: the expression is higher):

| cell | N | both waited | one waited | neither waited | total p |
|---|---|---|---|---|---|
| WA400F20 | 31 | +2.5 % | +9.2 % | +3.4 % | +4.0 % |
| WA400F20 | 45 | +2.9 % | +2.7 % | -2.0 % | +2.4 % |
| WA400F20 | 58 | +7.9 % | +5.0 % | +8.4 % | +7.5 % |
| WA1100F25 | 12 | +4.4 % | -3.1 % | -9.2 % | +2.4 % |
| WA1100F25 | 17 | +6.1 % | -5.3 % | -5.4 % | +4.5 % |
| WA1100F25 | 21 | +4.6 % | -19.9 % **missed** | -4.6 % | +2.0 % |
| WB130F16 | 21 | +4.7 % | +3.2 % | +1.4 % | +4.2 % |
| WB130F16 | 26 | +4.6 % | -3.5 % | -0.8 % | +3.2 % |
| WB130F16 | 29 | +4.8 % | -6.8 % | -1.7 % | +3.1 % |
| WB250F15 | 15 | +5.9 % | -1.1 % | -11.9 % | +4.0 % |
| WB250F15 | 18 | +4.0 % | -11.9 % **missed** | +0.5 % | +2.2 % |
| WB250F15 | 21 | +4.1 % | -28.9 % **missed** | -7.6 % | +0.3 % |

* **By the table fixed before the runs, A and B hold:** the paper and the thesis say that each part
  holds, with the stored 802.11b misses stated.
* **All three misses are in "one waited"**, on the low side (−11.9, −19.9 and −28.9 %), with 18–21
  stations at an occupancy of 0.67–0.81.
* **One value held by its interval alone:** "neither waited" of WB250F15 at N = 15, −11.9 %. Without
  it claim B would have failed, so B holds with nothing to spare.
* **Reported: the total** lies 0.3–7.5 % above ns-3 at every load.

### The independent check

A separate script, sharing no project code, read the runs file, solved the expression on its own and
drew its own bootstrap. Every error and every verdict agrees: 17 and 16 of 18. The three parts add up
to 98.9–100.0 % of the frames each run counted as lost.

### My expectations, against the outcome

* **"A holds, with 16–18 of 18":** it held, with 17.
* **"B fails, through 'one waited' at the higher loads":** wrong. B held. The place was right: both
  its misses are in that part at the higher loads of WB250F15.
* **"The total lies 1–8 % above ns-3":** 0.3–7.5 %. Right on the sign, and one load is nearer than
  expected.
