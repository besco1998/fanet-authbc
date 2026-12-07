# W1x — the couch setup with pi-B raised and moved out, after its reboot

*Registered 2026-12-07, before any W1x preflight. Main open item W1.
* **What happened before.** W1w (tag `prereg-W1w`, outcome `f813cad9`) ran in the couch setup with
  the B+ rotated 90°, and gave no session.
  * Not TUNED in six steps (2.19–2.81×). The B+ was the weakest sender (9.2–9.9 %) and pi-B the
    strongest (3.4–4.4 %) in every step.
  * F146's capture rule, out of sample: 19 of 24, weakened. After the fact, every sender pair ≥ 4 dB
    apart at a receiver lost in signal order (202 of 202 over W1t–W1w).
  * **F147:** the Pi 3 B's output falls about 3 dB per commanded dB.
* **Mohamed (2026-12-06, 17:18):** "reboot pi b now". Then: "when it back test the setup again".
  Asked what had changed: "i moved pi b far from the square". It is **about 50 cm higher than the
  square and 30 cm diagonally out from its corner, with a clear line of sight.**
* **What W1x asks:**
  * **(a) did the move change pi-B's links?**
  * **(b) does moving the strongest board up and out balance the four?**
  * **(c) the first registered test of the ≥ 4 dB capture rule;**
  * **(d) F147 on data it has not seen;**
  * and, if the series tunes, the ratio session.

Code, plans and kit at this commit, all unchanged since W1t's registration (`deb72cae`):
* `analysis/dsss_w1t.py` (sha256 `4a599f2cae53…`);
* `experiments/channel24/plan_w1t.txt` (`138831ee44ee4f454e13007019c4c6822c68f4052ffd0285d44ac4053f7134a5`);
* `experiments/channel24/plan_w1t_tune.txt` (`0a099c998979dc4904a4ff7a8ac4f583b6b51246285add2cc831329d2a4de081`).
  * `tests/test_w1t.py` holds these two shas against the tracked files.
* The kit `hw/channel/`, unchanged since `f2dad521`.

**The deviation of W1v and W1w stays:** Blue 2 is off the network, so a long run would go on the
four Pis without the sniffer. Nothing scored, and no validity check, uses the sniffer.

**The predictions are W1f's, unchanged** (`oq.run(4, …)`, no capture: F144).*

## Setup

* **The square:** W1w's.
  * 1 m on a couch, the boards about 45 cm above the floor, the cables managed.
  * The corner order is unchanged: the Pi 3 B, the B+, pi-A, pi-B. pi-B is diagonal to the B+.
  * The B+ keeps W1w's orientation (rotated 90° counter-clockwise).
  * The Pi 3 B is on its new adapter.
* **pi-B, moved (Mohamed):** about 50 cm higher than the square and 30 cm diagonally out from its
  corner, with a clear line of sight to the other three.
  * For context only, not a prediction: in free space its distances grow from about 1.0 m to 1.33 m
    to its neighbours (pi-A, the Pi 3), and from 1.41 m to 1.78 m to the B+. That is about
    2–2.5 dB weaker. Taped distance is not radio geometry, so this is not used to score anything.
* **pi-B, rebooted** over ssh at 17:18:58 on 2026-12-06, at Mohamed's request. New boot `e6f0ff56`:
  `0x0`, no voltage line in its kernel log, Wi-Fi up, clock synced. It was moved afterwards without
  a power cut: at 02:05 it is still on that boot, at `0x0`.
* **The other boards** are on the boots they used in W1w, at `0x0`, with nothing running:
  * pi-A and the B+ since 14:57 on 2026-12-06;
  * the Pi 3 B since 16:13:56.
  * Blue 2 is off the network.
* **F129:** pi-B has had no ad-hoc session since its boot, and it creates the cell. So a first
  RETRY is likely.
* **Everything else as in W1t:**
  * channel 11, 802.11b at 1 Mb/s, frame burst 0;
  * launch order 2, 1, 3, 4;
  * no board rebooted during W1x;
  * the Pis untouched between TUNED and the long run.
* **No ad-hoc window has been run since pi-B's reboot.**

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
  * **W1x-1:** the bracket (V1).
  * **W1x-2:** the background (V2).
  * **W1x-3:** AUTHBC's crossing **29.50**, within 26.55–32.45.
  * **W1x-4:** per-record's crossing **8.93**, within 8.04–9.82.
  * **W1x-5:** **the ratio 3.304**, within 2.974–3.635, and above 2.5.
  * **W1x-6, repeatability:** the ratio within ±5 % of W1j's 3.280, that is 3.116–3.444.

One session only. Every preflight is reported in the order it ran.

## Registered readings

All come from the first preflight at the start powers that is not a RETRY, unless stated. A RETRY
is identified from the step's own verdict, the last line of its `step.log`. Signals are the R1–R4
mid-window readings (`any`); losses are the four G31 windows.

* **(a) Did the move change pi-B's links?**
  * R = (the mean change of pi-B's six links, both directions) − (the mean change of the other six
    links). Both are measured from W1w's step 1 to W1x's, at the same start powers.
  * Subtracting the other links removes the drift between sessions. Boards that did not move gave R
    between **−5.3 and +4.7 dB**: pi-A, pi-B and the Pi 3 from W1t to W1u, and pi-A and pi-B from
    W1v to W1w (−4.0 for pi-B).

  | R | reading |
  |---|---|
  | **≥ +7 dB** | the move **strengthened** pi-B's links |
  | **≤ −7 dB** | the move **weakened** pi-B's links |
  | between | not separable from drift |

  * pi-B's mean link is reported against W1w's −47.8 dBm, and the B+'s gap against W1w's 22.5 dB.
    The gap is pi-B's signal minus the B+'s, averaged over pi-A and the Pi 3.
* **(b) The G31 spread,** against W1w step 1's 2.557×. ≤ 1.8× is a clear improvement, ≥ 2.4× none,
  and between is unresolved. The strongest and weakest senders are reported.
* **(c) The ≥ 4 dB capture rule, first registered test.** The rule was fitted after the fact on
  W1t–W1w (202 of 202 pairs).
  * In every preflight of W1x that is not a RETRY, take each receiver whose three readings are all
    different.
  * At that receiver, take each of its three sender pairs whose readings differ by **≥ 4 dB**. The
    rule predicts that the stronger of the two has the lower loss there.
  * **Held:** ≥ 95 % of such pairs. **Fails:** < 90 %. **Weakened:** between the two.
  * Pairs 1–3 dB apart are reported, without a prediction.
  * The pairs at one receiver in one step are not independent of each other (the third follows from
    the other two when both hold).
* **(d) F147 on data it has not seen: the Pi 3 B's power slope.**
  * This applies only if the Pi 3's commanded power takes at least three different values over the
    preflights that are not RETRYs. Otherwise it is reported as not applicable.
  * At each of its three receivers, take the least-squares slope of its signal against its
    commanded power, in dB per dB. The reading is the median of the three.
  * **Held:** ≥ 2.0. **Fails:** ≤ 1.5. **Weakened:** between the two.
  * pi-B's slope is reported beside it as the control. It read 1.1 in W1w.
* **(e) Every step's matrix, each sender's loss, and its loss at each receiver.**

## My expectations `[agent]`

* **The first preflight a RETRY,** about 75 % (F129). A NO-GO on two RETRYs, about 10 %.
* **(a)** |R| ≥ 7 dB, about 30 %. Most likely weaker, since the free-space estimate is about
  2–2.5 dB.
* **(b)** A clear improvement about 10 %, none about 55 %. pi-B leads the B+ by about 20 dB at the
  receivers both reach, and a move of this size does not close that.
* **(c) held,** about 80 %.
* **(d)** Applies about 80 %, and if it does, held about 70 %.
* **TUNED within six steps,** about 8 %.

## Disclosure

* **Known before this registration:** W1t, W1u, W1v and W1w in full, and F146 and F147.
* **(a)'s null and pi-B's W1w baseline** were computed from recorded data before this registration.
* **The scripts** that compute (a), (c) and (d) were checked against the recorded W1t–W1w values
  before this registration: R of −4.00 / −5.33 / +4.67, the 202 pairs, and the Pi 3's slopes of
  2.63 / 2.86 / 3.34.
* **pi-B's reboot and move** were done at Mohamed's request. No ad-hoc window has been run since.
* **The series script** `run_w1x_series.sh` is `run_w1w_series.sh` with the names changed to `w1x`
  and the default date set to 2026-12-07. It holds no credentials; the tools it calls do, and those
  are not in the repo.
* **No preflight or window of W1x has been run.**

---
