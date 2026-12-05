# Why the calibrated simulation loses more than the radios in HS1: a diagnosis

*2026-12-05. Asked by Mohamed after V1b's outcome ("deeply investigate the simulation").
**A diagnosis, not a registration.** It scores nothing. Every number below comes from sessions that
have already been scored (V1a, C2, V1b), and anything it suggests must be registered and run on a new
session before it is a result. Code: `analysis/v1b_diagnose.py` (test `tests/test_v1b_diagnose.py`).
Table: `results/raw/v1b_diagnosis.csv`.*

## The answer in brief

The simulation's loss is the product of **two errors of opposite sign**:

1. **It has no capture, but these radios capture.** When two trio frames collide, the third board
   receives one of them about **half the time per frame** (κ = 0.50–0.60 at every load, in all three
   sessions). In other words, the third board nearly always decodes one of the two frames, and it is
   almost always the stronger sender's (pi-A > pi-B > Pi 3, about 90 %). So the measured pair loss is
   about **¾ of the collision rate**. The simulation counts a collided frame as lost at both
   receivers, so on this count alone it is **about +33 % pessimistic**.
2. **It counts too few collisions:** **−11 … −45 %** of the hardware's collision rate, worst at the
   lowest loads. Most of the gap at high load is the pair of Pi 4s. Two causes are found:
   * **δ = 4 µs is short for DSSS** (it is ns-3's OFDM figure; the standard allows a DSSS radio up
     to 15 µs to sense a busy medium);
   * **a numerical knife edge:** C2's calibration put the Pi 4's wait after another's frame
     (94 µs) exactly 2 slots + 4 µs after its wait after its own (50 µs), and 4 µs is δ.

Together they give the sweep's **+4 … +39 %**: about 1.33 × (0.83 ± noise).
* **The four misses (P9, A22, A25, A31)** are the points where the collision count happened to be
  least short, so capture's +33 % showed almost whole.
* **The V1b points held for the same reason in reverse:** at 44–78 frames/s the collision count is
  25–45 % short, and capture's +33 % nearly cancels it.

⚠️ **So V1b's 3/3 and the V1a development check (−8 … +5 %) are agreements of two errors that
cancel**, the CLAUDE.md "fourth mechanism". The pass stands as registered, but it must not be read
as the simulation being right at those loads.

## 1. What each lost frame tells (method)

The receivers keep every sequence number they got, so each trio frame's fate is known at both of
the other boards. In a collision of s and t:
* t loses s's frame, because it is sending (half-duplex);
* the third board u loses it unless it decodes it (capture).

Per frame:
* **C** (the collision rate) = P(lost at ≥ 1 receiver) − 2b. This is what the simulation's loss
  counts.
* **κ** (the capture share) = (P(lost at exactly one) − 2b) / C.
* **The pairwise rates** C₁₂, C₁₃ and C₂₃ come from the three senders' own collision rates.

The tests build outcomes with known collisions, capture and link loss, and the decomposition
recovers each exactly.

**A check that needs no model:** if every collision is a pair and the third board always decodes
exactly one of the two, the three per-receiver sums of pair losses are equal. At every V1b point
from 100 frames/s up, the two Pi 4 receivers' sums agree within 1–8 %. The Pi 3's sum is lower by
about 0.003, a constant offset; the likeliest cause is link loss that differs by pair, and it is not
resolved.

## 2. Ruled out

* **Beacons and foreign networks.** The sniffer saw about 9.4 IBSS beacons/s, plus about 13
  frames/s from four foreign networks on channel 11 (an air conditioner, a hidden SSID, two home
  APs).
  * Matched against each lost frame's estimated start, fewer than 1 in 50 lost frames had a beacon
    or foreign frame over it, and no trio frame.
  * At low load, the lost frames with nothing over them are lost at one receiver only, at a rate
    near the background b. That is link loss, not interference.
* **Sampling noise, as the main cause.** The sign is the same at all 13 sweep points, and the same
  decomposition gives the same picture in V1a and C2 (§3).
* **A22, by itself, is noise or an unknown.** Its hardware collision rate (0.0079 ± 0.0004) is
  below V1b's at 78 frames/s (0.0083) with the same frame at more load. That is about five
  standard errors under the trend of its neighbours, and no cause was found.
  * The sweep ran in ascending N without rotation, so time and load are confounded within it.
  * A22 was the first point after the two saturated points (P12, P13).

## 3. The numbers (`results/raw/v1b_diagnosis.csv`; simulation 10 seeds × 120 s)

| session, point | hw collision rate C | κ | sim C (δ = 4) vs hw C | sim vs measured pair loss |
|---|---|---|---|---|
| V1a 52 / 70 / 87 | 0.0040 / 0.0067 / 0.0093 | 0.51 / 0.51 / 0.50 | −26 / −28 / −17 % | −0 / −2 / +10 % |
| C2 52 / 87 | 0.0049 / 0.0104 | 0.60 / 0.55 | −40 / −26 % | −15 / +2 % |
| V1b 44 / 62 / 78 | 0.0033 / 0.0061 / 0.0083 | 0.55 / 0.57 / 0.54 | −45 / −36 / −25 % | −24 / −10 / +2 % |
| HS1 P6 … P11 | 0.0099 … 0.0663 | 0.50 – 0.54 | −22 … −11 % | +7 … +20 % |
| HS1 A22 … A40 | 0.0079 … 0.0785 | 0.50 – 0.54 | +7 … −22 % | +5 … +43 % |

**Where the collisions are missing:**
* **Pairwise at high load (P9–P11, A31–A40):** the simulation has **0.70–0.77** of the hardware's
  Pi 4–Pi 4 collisions and **0.85–0.95** of the pairs with the Pi 3.
* **Who wins at the third board:** pi-B decodes pi-A over the Pi 3 in 0.85–0.92 of their
  collisions; pi-A decodes pi-B over the Pi 3 in 0.86–0.92; the Pi 3 decodes pi-A over pi-B in
  about all.
  * This agrees with W1q (the Pi 3 kept the stronger frame 93.7 % at ΔRSSI 1.5 dB) and with W1f
    (loss depends on the sender).
  * These shares are unreliable at the three lowest loads, where link loss is a large part of what
    is counted.

## 4. The two causes of the missing collisions

**(a) The knife edge.**
* **The mechanism:** after a Pi 4's frame, that Pi 4 counts its post-backoff from d = 50 µs, and
  the other Pi 4 counts its deferral from d_rx = 94 µs. Their slot grids are offset by 44 µs, which
  is 2 × 20 + **4** µs, and **4 µs is δ**. The simulation's test is `start < first + δ`, so whether
  such a pair collides is decided by floating-point rounding at equality.
* **The evidence:**

  | δ | loss at 78 frames/s | loss at A40 |
  |---|---|---|
  | 3.999 µs | 0.00612 | 0.06516 |
  | 4.000 µs | 0.00615 | 0.06487 |
  | 4.001 µs | 0.00629 | 0.06849 |

  A thousandth of a microsecond moves the loss by 2–6 %. The Pi 4 pair's share rises from about
  0.75 to 0.90 of the hardware's.
* **What it means for the hardware:** a radio that starts 4 µs after another cannot have sensed
  it, so on the hardware these are collisions.
* **It is a defect of the simulation's rule at equality**, and the coincidence came from the
  calibration. Nobody chose it.

**(b) δ itself.**
* **Where 4 µs comes from:** ns-3's preamble-detection period (OFDM).
* **What the standard allows:** the DSSS PHY's aCCATime is at most 15 µs. This is quoted as the
  repository's model documents use it (`analysis/sensitivity_closed_form.py`); the standard was
  not re-read here.
* **Larger δ at low load:** most collisions there are two frames that find the medium idle within
  δ of each other, so they grow with δ.
* **A sweep of δ over these sessions** (columns `sim_C_d*`):

  | δ | the simulation's collision rate vs the hardware's |
  |---|---|
  | 4.1 µs | −43 … −7 % (A22 +9 %) |
  | 8 µs | −24 … +6 % (A22 +36 %) |
  | 10 µs | −14 … +15 %, at 21 of the 22 points (A22 +40 %) |
  | 12 µs | −6 … +22 % (A22 +54 %) |

⚠️ **δ ≈ 10 µs is a fit to these same sessions, one parameter on 22 points, and is not a
result.** It says only that a DSSS-sized δ, with the knife edge removed and capture added, would
put the simulation in the band at every point but A22.

## 5. What would settle it (for Mohamed's decision; nothing started)

1. **The knife edge:** make the rule at equality explicit (a start within δ, ties included,
   collides), with a regression test at d_rx − d = 2 slots + δ. This is a change to the model
   (Law 8).
2. **Capture in the simulation:** at the third board, the stronger of two colliding frames is
   received, with the per-pair winners measured on C2 (calibration, as C1 and C2 are) and **not on
   V1b**.
3. **δ for DSSS:** measured, not fitted. One way: the start-to-start offsets of collided pairs seen
   by a sniffer that captures both frames. The TP-Link captures one at most, and an AR9271 adapter
   was never bought. The other way is to state δ's range and carry it as a sensitivity.
4. **Then a new registration on a new session,** including A22's load again in a rotated order.

**The paper and thesis are unchanged.** HS1's curve and V1b's outcome stand as registered. This
page explains them.
