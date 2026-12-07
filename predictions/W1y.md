# W1y — W1x's layout again, the Pi 3 B on a different charger

*Registered 2026-12-07, before any W1y preflight. Main open item W1.
* **What happened before.** W1x (tag `prereg-W1x`, outcome `1f63b643`) ran with pi-B raised and
  moved out, and gave no session.
  * RETRY first (F129), then step 1 at **1.923×**: pi-A, pi-B and the Pi 3 lost 4.98 / 5.02 / 5.39 %,
    the B+ 9.58 %.
  * **NO-GO at step 2:** the Pi 3 B's adapter dipped for 4 s inside the last G31 window.
  * The ≥ 4 dB capture rule held 20 of 20 at its first registered test. F147 did not apply (two Pi 3
    powers).
  * After the fact: **the three boards other than the B+ were nearly balanced** at step 1 (1.08×).
* **Mohamed (2026-12-07):** "i changed the pi 3 adapter, reboot it and try again". Asked: the layout
  is **the same as W1x**, and the Pi 3 B is on **a different charger and cable** (not an official
  Raspberry Pi supply).
* **What W1y asks:**
  * **(a) does W1x's three-board balance hold, now registered?**
  * **(b) the four-board spread** in the same layout;
  * **(c) the second registered test of the ≥ 4 dB capture rule;**
  * **(d) F147 on data it has not seen, if the Pi 3 takes three powers;**
  * **(e) how far single links move between two sessions in one layout;**
  * and, if the series tunes, the ratio session.

Code, plans and kit at this commit, all unchanged since W1t's registration (`deb72cae`):
* `analysis/dsss_w1t.py` (sha256 `4a599f2cae53…`);
* `experiments/channel24/plan_w1t.txt` (`138831ee44ee4f454e13007019c4c6822c68f4052ffd0285d44ac4053f7134a5`);
* `experiments/channel24/plan_w1t_tune.txt` (`0a099c998979dc4904a4ff7a8ac4f583b6b51246285add2cc831329d2a4de081`).
  * `tests/test_w1t.py` holds these two shas against the tracked files.
* The kit `hw/channel/`, unchanged since `f2dad521`.

**The deviation of W1v–W1x stays:** Blue 2 is off the network, so a long run would go on the four
Pis without the sniffer. Nothing scored, and no validity check, uses the sniffer.

**The predictions are W1f's, unchanged** (`oq.run(4, …)`, no capture: F144).*

## Setup

* **The layout: W1x's, unchanged** (Mohamed).
  * The couch square, 1 m, the boards about 45 cm above the floor, the cables managed.
  * The corner order: the Pi 3 B, the B+, pi-A, pi-B. The B+ keeps W1w's orientation.
  * pi-B is about 50 cm higher than the square and 30 cm diagonally out from its corner, with a
    clear line of sight.
* **The Pi 3 B, on a different charger and cable** (Mohamed).
* **pi-B and the Pi 3 B both lost power** when the charger was changed. Neither has a shutdown
  record, so neither shut down cleanly.
  * Their uptime puts the new boots at 11:25:36 (pi-B, boot `2f98c26c`) and 11:26:21 (the Pi 3 B,
    boot `e44eeb75`). The 11:17 in `last` is the clock restored at boot, before NTP.
  * Read at 11:30: both `0x0`, no voltage or throttle line in either kernel log, Wi-Fi up, clock
    synced, nothing running.
  * **The soft reboot Mohamed asked for was not done.** The power cut had already cleared the Pi 3 B's
    sticky bits, which is what the reboot was for; a soft reboot would only repeat it.
* **The Pi 3 B's staged load check** (11:38:29–11:39:00, as in W1w): 1, 2 and 4 cores busy for 9 s
  each, each process under its own `timeout`, throttle read every second, stopping at any non-zero
  reading.
  * **`0x0` at all 30 readings**, the arm clock at 1.2 GHz at every stage, 59.1 °C at the end;
  * no process left behind, and no voltage line in the kernel log.
  * **Necessary, not sufficient:** W1x's adapter passed the same check, and W1w's 48 windows, and
    then dipped once ten hours later.
* **pi-A and the B+** are on their boots of 14:57 on 2026-12-06 (`898acebf`, `846dc0e0`), at `0x0`,
  with nothing running. Blue 2 is off the network.
* **F129:** pi-B, which creates the cell, and the Pi 3 B have had no ad-hoc session since their
  boots. So a first RETRY is likely.
* **Everything else as in W1t:**
  * channel 11, 802.11b at 1 Mb/s, frame burst 0;
  * launch order 2, 1, 3, 4;
  * no board rebooted during W1y;
  * the Pis untouched between TUNED and the long run.
* **No ad-hoc window has been run since the power cut.**

## Rules, validity, gate and score: W1t's, unchanged

These are the sections of `predictions/W1t.md` at tag `prereg-W1t`: "The tuning series", "Validity"
and "Scored".

* **Powers P start at `1:600,2:auto,3:1100,4:auto`.**
* Each tuning preflight runs on the four Pis and is read at **1.25×**:
  * **TUNED** starts the long run at once;
  * **RETRY** repeats the same P once and is not a step; a second in a row is NO-GO;
  * **ADJUST** follows W1m's rule without its TP-Link clause;
  * **STOP, NO-GO, or no TUNED within six steps** means no session.
* **On TUNED:** one long run at P on the four Pis, without the sniffer. Then W1t's gate: G31 within
  1.5×. **GO** means it is scored once; **ABORT** means void.
* **Validity V1–V6, as W1t.**
* **Scored:**
  * **W1y-1:** the bracket (V1).
  * **W1y-2:** the background (V2).
  * **W1y-3:** AUTHBC's crossing **29.50**, within 26.55–32.45.
  * **W1y-4:** per-record's crossing **8.93**, within 8.04–9.82.
  * **W1y-5:** **the ratio 3.304**, within 2.974–3.635, and above 2.5.
  * **W1y-6, repeatability:** the ratio within ±5 % of W1j's 3.280, that is 3.116–3.444.

One session only. Every preflight is reported in the order it ran.

## Registered readings

All come from the first preflight at the start powers that is not a RETRY ("step 1"), unless
stated. A RETRY is identified from the step's own verdict, the last line of its `step.log`. Losses
are each sender's G31 loss over the four G31 windows, as the kit computes it. Signals are the R1–R4
mid-window readings (`any`).

* **(a) The three-board balance.** W1x's after-the-fact reading, now registered.
  * The spread of G31 loss among pi-A, pi-B and the Pi 3 at step 1: the highest of the three divided
    by the lowest.

  | spread | reading |
  |---|---|
  | **≤ 1.25×** | **held** |
  | **≥ 1.5×** | **fails** |
  | between | weakened |

  * For context, from counts: step 1 gave **2.071 / 1.847 / 2.147 / 1.839×** in W1t / W1u / W1v /
    W1w, and **1.083×** in W1x, after pi-B's move.
  * It is read in a four-board network. It says nothing about the spread of a three-board session,
    which contends differently.
  * Every later step's three-board spread is reported too.
* **(b) The four-board spread** at step 1, reported against W1x step 1's 1.923×, with the strongest
  and the weakest sender. **No band is registered:** no repeat in one layout exists to set one.
* **(c) The ≥ 4 dB capture rule, second registered test.** W1x's definition, unchanged.
  * In every preflight of W1y that is not a RETRY, take each receiver whose three readings are all
    different.
  * At that receiver, take each of its three sender pairs whose readings differ by **≥ 4 dB**. The
    rule predicts that the stronger of the two has the lower loss there.
  * **Held:** ≥ 95 % of such pairs. **Fails:** < 90 %. **Weakened:** between the two.
  * Reported for W1y alone (the reading) and pooled with W1x's 20 of 20.
  * Pairs 1–3 dB apart are reported, without a prediction.
  * The pairs at one receiver in one step are not independent of each other.
* **(d) F147 on data it has not seen: the Pi 3 B's power slope.** W1x's definition, unchanged.
  * This applies only if the Pi 3's commanded power takes at least three different values over W1y's
    preflights that are not RETRYs. Otherwise it is reported as not applicable. W1x's steps are not
    pooled in: the boots differ.
  * At each of its three receivers, take the least-squares slope of its signal against its
    commanded power, in dB per dB. The reading is the median of the three.
  * **Held:** ≥ 2.0. **Fails:** ≤ 1.5. **Weakened:** between the two.
  * pi-B's slope is reported beside it as the control.
* **(e) Link drift in one layout.** Each of the 12 links at step 1 minus the same link at W1x's
  step 1 (same layout, same start powers). Reported without a prediction. It adds to the null used in
  W1x's reading (a), where a link no move touched rose 10 dB.
* **(f) Every step's matrix, each sender's loss, and its loss at each receiver.**

## My expectations `[agent]`

* **The first preflight a RETRY,** about 80 % (F129). A NO-GO on two RETRYs, about 10 %.
* **(a) held,** about 55 %; **fails,** about 20 %. W1x's 1.083× is one step; the two steps of W1x
  read 1.083× and 1.236×.
* **(c) held,** about 80 %.
* **(d)** Applies about 75 %, and if it does, held about 70 %.
* **Another stop on the Pi 3 B's power,** about 20 %.
* **TUNED within six steps,** about 8 %. The B+ has been the weakest sender in every step of W1t–W1x
  that was not a RETRY (9.03–11.36 %), and it is already at full power.

## Disclosure

* **Known before this registration:** W1t, W1u, W1v, W1w and W1x in full, and F146 and F147.
* **(a)'s context values** were computed from the recorded counts before this registration.
* **The scripts** that compute (a)–(e) were run on W1x's recorded data before this registration,
  and reproduce its spreads 3.235 / 1.923 / 2.169×, its twelve step-1 losses, its 20 of 20 pairs,
  (d) not applicable, and the three-board spreads 1.083 / 1.236×.
* **The power cut and the charger change** were Mohamed's. The load check was a setup check, with
  no ad-hoc window.
* **The series script** `run_w1y_series.sh` is `run_w1x_series.sh` with the names changed to `w1y`.
  Its default date stays 2026-12-07. It holds no credentials; the tools it calls do, and those are not
  in the repo.
* **No preflight or window of W1y has been run.**
