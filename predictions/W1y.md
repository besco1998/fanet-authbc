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

---

## Outcome — added 2026-12-07, about 13:00, after the series ended; nothing above this line was changed

**No session was run. The series ended in a NO-GO at tuning step 6**, as registered: **the Pi 3 B
went under-voltage again, this time inside step 6's R3 window**, on the different charger. Step 6
read 2.152×, so the series would have ended without TUNED in any case. Nothing about the ratio was
measured, so W1y-1 to W1y-6 are not scored.

**Order.**
* Registered at `adb00e2c` (11:59:34), tag `prereg-W1y`. CI on it passed.
* The series started at 11:59:57 and ended at 12:46:27.

| preflight | counts as | windows | pi-A / pi-B / Pi 3 / B+ (mBm) | G31 spread | three-board | pi-A | pi-B | Pi 3 | B+ | rule |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | RETRY, not a step | 12:02:09–12:06:04 | 600 / auto / 1100 / auto | (3.090×) | (1.349×) | 0.57 | 0.65 | 0.77 | 1.77 | RETRY: all four sender-limited, 1 665.8–1 666.2 µs (F129) |
| 2 | **step 1** | 12:08:47–12:12:43 | 600 / auto / 1100 / auto | **2.163×** | **1.259×** | 5.15 | 4.42 | 5.56 | 9.55 | ADJUST |
| 3 | step 2 | 12:15:23–12:19:18 | 500 / 1400 / 1000 / auto | 2.039× | 1.367× | 5.25 | 4.44 | 6.06 | 9.05 | ADJUST |
| 4 | step 3 | 12:21:58–12:25:53 | 400 / 1300 / 900 / auto | 2.109× | 1.559× | 4.87 | 4.16 | 6.48 | 8.77 | ADJUST |
| 5 | step 4 | 12:28:33–12:32:28 | 400 / 1200 / 800 / auto | 2.083× | 1.716× | 4.36 | 4.48 | 7.48 | 9.08 | ADJUST |
| 6 | step 5 | 12:35:23–12:39:18 | 400 / 1100 / 800 / auto | 2.007× | 1.724× | 4.55 | 4.30 | 7.41 | 8.62 | ADJUST |
| 7 | step 6 | 12:42:01–12:45:57 | 400 / 1000 / 800 / auto | 2.152× | 1.736× | 4.24 | 4.50 | 7.36 | 9.12 | **NO-GO**: the Pi 3 B's under-voltage in window 02 (V1, check 5) |

* Losses are in % per sender over the four G31 windows. "Three-board" is the spread among pi-A,
  pi-B and the Pi 3.
* The window times are the first window's start to the last window's end, from the boards' logs
  (32 window ends in every preflight: four boards, eight windows).
* Preflight 1 ran at the rate of a first ad-hoc session after a boot (F129), as expected with pi-B
  and the Pi 3 B freshly booted. Its losses are not comparable; it is reported, not read.
* Files: `results/hw/channel24/w1y_2026-12-07/`.
* **An independent script** (plain Python on the raw JSON) gives all seven spreads and all 28 losses
  exactly as the kit's `tune.csv` does. A second run of each script gives identical output.

**The under-voltage.**
* All 28 board readings at launch were `0x0`. The Pi 3 B read `0x0` before and after every window of
  steps 1–5 and of step 6's windows 00 and 01.
* **After step 6's window 02 (R3, 12:43:02–12:43:27) it read `0x50000`.** Its kernel logged
  "Undervoltage detected!" at 12:43:13 and "Voltage normalised" at 12:43:19: **a 6 s dip.**
* **In window 02 the Pi 3 sends alone**, at 600 frames/s. It was at 8 dBm, the lowest power it ran
  in W1y. It had sent alone in steps 1–5 at 8–11 dBm without a dip. Its sending was not visibly
  changed: 10 061 frames sent (10 116 in step 5), received at 99.57–99.77 % (99.67–99.77 %).
* **This is a different charger and cable from W1x's.** It passed the staged load check at 11:39
  and ran 1 h 17 min from boot before the dip. W1x's adapter dipped in a G31 window, about ten hours
  after its load check.
* Afterwards the Pi 3 B sat idle on the same boot (`e44eeb75`) at 44.5 °C, reading `0x50000`; the
  bits are sticky. Nothing was power-cycled or rebooted.
* No other board set a throttle bit in any window. Every other check held in all six steps:
  * rate checks 2 032.5–2 036.1 / 2 062.0–2 069.0 / 2 214.4–2 242.3 / 2 019.3–2 022.9 µs (pi-A /
    pi-B / Pi 3 / B+);
  * every peer reached;
  * frame burst 0;
  * the powers read back;
  * all windows complete (8 of 8 in every preflight);
  * alone, each sender reached every receiver at ≥ 99.05 %.
* All four boards reverted after every preflight (28 of 28 "reverted OK").

**The registered readings:**

* **(a) The three-board balance: 1.259×, WEAKENED** (held ≤ 1.25×, fails ≥ 1.5×).
  * pi-A 5.15 %, pi-B 4.42 %, the Pi 3 5.56 % at step 1. It misses the held band by 0.009.
  * W1x's 1.083× did not repeat, though 1.259× is still far below the four earlier series'
    1.839–2.147×.
  * **Over the later steps it widened, 1.367 → 1.736×, as the rule turned the Pi 3 down** (11 →
    8 dBm): the Pi 3's loss rose from 5.56 to 7.36–7.48 %, while pi-A's and pi-B's stayed at
    4.2–5.3 %.
* **(b) The four-board spread: 2.163×**, against W1x step 1's 1.923× (no band registered).
  * **The weakest sender is the B+ (9.55 %); the strongest is pi-B (4.42 %).**
  * Over the six steps: **2.007–2.163×**, the narrowest range of any four-Pi series, and never within
    1.25×. The B+ was the weakest sender in every step (8.62–9.55 %).
* **(c) The ≥ 4 dB capture rule, second registered test: HELD, 49 of 49 pairs** over the six steps.
  * **Pooled with W1x: 69 of 69.**
  * Without step 6 (the dip): 41 of 41.
  * Pairs 1–3 dB apart: 6 of 8 in signal order (no prediction).
  * The pairs at one receiver in one step are not independent. Counted as if they were, 49 of 49 has
    a probability of 0.081 at a true rate of 95 % and 0.006 at 90 %. Pooled 69 of 69: 0.029 and
    0.0007.
* **(d) F147 on data it has not seen: HELD, median slope 3.125 dB per commanded dB** (held ≥ 2.0).
  * The Pi 3 took 11, 10, 9, 8, 8 and 8 dBm over the six steps.
  * Its signal fell from −39 to −48 dBm at pi-A, −61 to −70 at pi-B, and −68 to −77 at the B+.
  * The least-squares slope is exactly 25/8 = 3.125 at all three receivers. That is a coincidence of
    the readings, checked by hand.
  * Without step 6: 3.00 / 3.06 / 3.12, median 3.06.
  * **Control, pi-B (14 → 10 dBm): median 1.00** (0.90 without step 6), as in W1w (1.1).
* **(e) Link drift in one layout,** step 1 against W1x's step 1, same layout and start powers:
  * The 12 links moved by **−10 to +4 dB, mean −1.92 dB.**
  * The largest moves are pi-B → Pi 3 −10, Pi 3 → pi-B −9, and pi-A → Pi 3 −9.
  * pi-A → Pi 3 is the link that rose 10 dB in W1x when nothing near it moved. It read −44, −34 and
    −43 dBm in W1w, W1x and W1y.
  * Mohamed reports that nothing moved. pi-B and the Pi 3 B, at the ends of the largest change, are
    the two boards whose power was cut when the charger was changed.
* **(f) The matrices and per-receiver losses** (R1–R4 at mid-window, the receiver's firmware reading;
  G31 loss of each sender at each receiver, from counts):

  | link (dBm) | W1x step 1 | W1y step 1 | W1y step 2 | W1y step 3 | W1y step 4 | W1y step 5 | W1y step 6 |
  |---|---|---|---|---|---|---|---|
  | pi-A → pi-B | −46 | −45 | −48 | −48 | −48 | −48 | −48 |
  | pi-A → Pi 3 | −34 | −43 | −39 | −44 | −44 | −43 | −44 |
  | pi-A → B+ | −75 | −75 | −77 | −78 | −77 | −78 | −77 |
  | pi-B → pi-A | −39 | −39 | −39 | −40 | −40 | −42 | −43 |
  | pi-B → Pi 3 | −48 | −58 | −58 | −60 | −60 | −62 | −64 |
  | pi-B → B+ | −66 | −62 | −65 | −65 | −66 | −66 | −69 |
  | Pi 3 → pi-A | −37 | −39 | −40 | −43 | −47 | −48 | −48 |
  | Pi 3 → pi-B | −52 | −61 | −63 | −65 | −70 | −70 | −70 |
  | Pi 3 → B+ | −67 | −68 | −70 | −74 | −77 | −77 | −77 |
  | B+ → pi-A | −66 | −65 | −67 | −66 | −66 | −66 | −65 |
  | B+ → pi-B | −64 | −62 | −63 | −63 | −62 | −61 | −61 |
  | B+ → Pi 3 | −64 | −64 | −62 | −62 | −62 | −62 | −62 |
  
  | loss at receiver (%) | step 1 | step 2 | step 3 | step 4 | step 5 | step 6 |
  |---|---|---|---|---|---|---|
  | pi-A at pi-B | 3.46 | 3.47 | 3.17 | 3.28 | 3.39 | 3.03 |
  | pi-A at Pi 3 | 2.76 | 2.99 | 2.72 | 2.57 | 2.68 | 2.79 |
  | pi-A at B+ | 9.21 | 9.29 | 8.72 | 7.22 | 7.59 | 6.90 |
  | pi-B at pi-A | 4.08 | 3.70 | 3.15 | 3.46 | 3.37 | 3.21 |
  | pi-B at Pi 3 | 5.79 | 5.83 | 5.63 | 6.31 | 6.25 | 6.21 |
  | pi-B at B+ | 3.37 | 3.78 | 3.69 | 3.68 | 3.26 | 4.08 |
  | Pi 3 at pi-A | 5.37 | 5.52 | 5.49 | 5.71 | 5.79 | 5.64 |
  | Pi 3 at pi-B | 5.54 | 7.17 | 8.07 | 8.65 | 8.37 | 8.42 |
  | Pi 3 at B+ | 5.77 | 5.50 | 5.88 | 8.07 | 8.06 | 8.03 |
  | B+ at pi-A | 9.69 | 9.72 | 9.85 | 9.93 | 9.62 | 10.14 |
  | B+ at pi-B | 9.62 | 8.26 | 7.11 | 7.58 | 6.98 | 7.49 |
  | B+ at Pi 3 | 9.34 | 9.15 | 9.35 | 9.73 | 9.27 | 9.75 |

**Expectations against the outcome:**

| registered expectation | outcome |
|---|---|
| first preflight a RETRY, about 80 % | RETRY (F129) |
| a NO-GO on two RETRYs, about 10 % | no |
| (a) held about 55 %, fails about 20 % | weakened, 1.259× |
| (c) held, about 80 % | held, 49 of 49 |
| (d) applies about 75 %, held about 70 % if it does | applied; held, 3.125 |
| another stop on the Pi 3 B's power, about 20 % | yes, at step 6 |
| TUNED within six steps, about 8 % | no; best 2.007× |

**After the fact (not registered):**
* **The F146 full-order rule** matched at 17 of 19 receiver-steps. Both misses are 1–2 dB ties.
* **A local inversion, three times.** At pi-B in steps 4–6 the B+ lost less than the Pi 3 (6.98–7.58
  against 8.37–8.65 %), although the Pi 3 lost less overall. There the B+ arrived at −61 to −62 dBm
  and the Pi 3, turned down, at −70. This is the capture ordering F146 describes: the order is set
  at each receiver.
* **Turning the Pi 3 down moved the captures, not the balance.** As the Pi 3 fell 9 dB at every
  receiver, pi-A's loss at the B+ fell from 9.21 to 6.90 %, and the B+'s loss at pi-B from 9.62 to
  6.98–7.58 %. At pi-A and the Pi 3, where the B+ is 18–28 dB below the loudest sender, its loss
  stayed at 9.15–10.14 %.

**What W1y shows:**
* **With the B+ where it is, W1m's rule cannot balance these four Pis.** Six four-Pi series (W1t–W1y)
  have not tuned. W1y's six steps stayed at 2.0–2.2×, and the B+ set the spread in every one.
* **The three-board balance of W1x was not repeated** (1.259×, weakened). The rule's moves on the
  Pi 3 then spread the three further, because the Pi 3 steps three times as far as asked.
* **F147 held out of sample** (3.125 against a band at 2.0), with pi-B at 1.00 as the control.
* **The ≥ 4 dB capture rule held again,** 49 of 49 (69 of 69 pooled), still pairs that are not
  independent.
* **Single links move up to 10 dB between two sessions in one layout.**
* **The Pi 3 B's power path failed again, on a second charger and cable,** in a window where it sends
  alone at its lowest power. Its sticky bits need a reboot before any further run. The supply and the
  reboot are Mohamed's.
