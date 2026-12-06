# W1w — the couch setup again: the B+ rotated 90° counter-clockwise, the Pi 3 B on a new adapter

*Registered 2026-12-06, before any W1w preflight. Main open item W1.
* **What happened before.** W1v (tag `prereg-W1v`) ran in the couch setup and gave no session.
  * Step 1 read 3.008×, with every link 8–26 dB stronger than in W1t.
  * Step 2 was a NO-GO: the Pi 3 B's under-voltage bits.
  * **F146**, found after the fact over W1t, W1u and W1v:
    * each receiver's losses follow the order of the signals arriving there (55 of 56
      receiver-steps);
    * the B+ sits 14–30 dB below pi-B in both directions, which points to its antenna path;
    * power can move pi-B by about 10 dB at most.
* **Mohamed (2026-12-06, about 16:10):** "i fixed the pi 3 power, rotate the b+ antenna 90 deg ccw
  try again".
  * After the Pi 3 B, rebooted with his approval, showed a 6 s under-voltage at start-up: "i
    changed the pi 3 adapter".
* **What W1w asks:**
  * **(a) did rotating the B+ close its gap to pi-B?**
  * **(c) does F146's capture rule hold on data it has not seen?**
  * And, if the series tunes, the ratio session.

Code, plans and kit at this commit, all unchanged since W1t's registration (`deb72cae`):
* `analysis/dsss_w1t.py` (sha256 `4a599f2cae53…`);
* `experiments/channel24/plan_w1t.txt` (`138831ee44ee4f454e13007019c4c6822c68f4052ffd0285d44ac4053f7134a5`);
* `experiments/channel24/plan_w1t_tune.txt` (`0a099c998979dc4904a4ff7a8ac4f583b6b51246285add2cc831329d2a4de081`).
  * `tests/test_w1t.py` holds these two shas against the tracked files.
* The kit `hw/channel/`, unchanged since `f2dad521`.

**The deviation of W1v stays, stated again:** Blue 2 is still off the network, so a long run would
go on the four Pis without the sniffer. Nothing scored, and no validity check, uses the sniffer.

**The predictions are W1f's, unchanged** (`oq.run(4, …)`, no capture: F144).*

## Setup

* **The square:** W1v's.
  * 1 m on a couch, the boards about 45 cm above the floor, the cables managed.
  * The corner order is unchanged: the Pi 3 B, the B+, pi-A, pi-B.
  * **The B+ is rotated 90° counter-clockwise** from its W1v orientation (Mohamed). The rest is as
    in W1v.
* **The Pi 3 B, on a new adapter:**
  * After W1v, its sticky bits read `0x50000` on the 14:57 boot.
  * Rebooted over ssh at 16:11, with Mohamed's approval: its kernel logged "Undervoltage detected!"
    at 16:11:28 and "Voltage normalised" at 16:11:34, during start-up.
  * Mohamed then changed its adapter. The board came up on a new boot at 16:13:56.
  * Read at 16:15: `0x0`, and no voltage line in its kernel log.
  * **A staged load check** (1, 2 and 4 cores busy for 9 s each, each process under its own
    timeout, stopping at any non-zero throttle reading) read `0x0` throughout, at 1.2 GHz and
    60 °C, with no process left behind.
* **The other boards:** pi-A, pi-B and the B+ are on their 14:57 boots at `0x0`. The B+ kept its
  boot through the rotation. Blue 2 is off the network.
* **F129:** only the Pi 3 B has had no ad-hoc session since its boot. pi-B, which creates the cell,
  is warm, as in W1t, where no RETRY came.
* **Everything else as in W1t:**
  * channel 11, 802.11b at 1 Mb/s, frame burst 0;
  * launch order 2, 1, 3, 4;
  * no board rebooted during W1w;
  * the Pis untouched between TUNED and the long run.
* **No ad-hoc window has been run since the rotation.**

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
  * **W1w-1:** the bracket (V1).
  * **W1w-2:** the background (V2).
  * **W1w-3:** AUTHBC's crossing **29.50**, within 26.55–32.45.
  * **W1w-4:** per-record's crossing **8.93**, within 8.04–9.82.
  * **W1w-5:** **the ratio 3.304**, within 2.974–3.635, and above 2.5.
  * **W1w-6, repeatability:** the ratio within ±5 % of W1j's 3.280, that is 3.116–3.444.

One session only. Every preflight is reported in the order it ran.

## Registered readings

All come from the first preflight at the start powers that is not a RETRY, unless stated. A
RETRY is identified from the step's own verdict in `step.log`.

* **(a) The B+'s gap:** pi-B's signal minus the B+'s, from R1–R4, averaged over the two receivers
  that hear both (pi-A and the Pi 3).

  | | gap |
  |---|---|
  | W1t at the start powers | 24.0 dB |
  | W1u at the start powers | 21.5 dB |
  | W1v at the start powers | 24.5 dB |
  | all 14 earlier usable steps, any powers | 14.5–24.5 dB |

  | W1w gap | reading |
  |---|---|
  | **≤ 15 dB** | **the rotation narrowed it**. This is at least 6.5 dB below every reading at the start powers. |
  | **≥ 20 dB** | **no change** |
  | 15–20 dB | unresolved |

  The B+'s mean link (all six of its links, both directions) is reported beside it, against W1v
  step 1's −61.3 dBm.
* **(b) The G31 spread,** against W1v step 1's 3.008×. ≤ 2.0× is a clear improvement, ≥ 2.6×
  none.
* **(c) F146's capture rule, on data it has not seen.**
  * Over every preflight of W1w that is not a RETRY, take each receiver whose three readings (the
    other three senders' R-window signals there) are all different.
  * The rule predicts that the three senders' losses at that receiver fall in the opposite order:
    the strongest signal loses least.
  * **Held:** the full order matches at ≥ 90 % of those receiver-steps.
  * **Fails:** < 75 %.
  * **Weakened:** between the two.
  * The receiver-steps whose local signal order differs from the senders' overall loss order (the
    cases that separate capture from a sender-level cause) are reported with their result.
* **(d) Every step's matrix, each sender's loss, and its loss at each receiver.**

## My expectations `[agent]`

* **No RETRY,** about 60 %.
* **(a)** Narrowed (≤ 15 dB) about 30 %; no change (≥ 20 dB) about 40 %.
  * A 90° turn can move a small board antenna's pattern by 10 dB or more toward one neighbour, and
    away from another.
* **(b)** follows (a). With the gap still above 15 dB, I expect ≥ 2.6×.
* **(c) held, about 85 %.**
* **TUNED within six steps,** about 15 %. Even a gap of 15 dB is more than the rule moves in six
  1 dB steps.

## Disclosure

* **Known before this registration:** W1t, W1u and W1v in full, and F146.
* **(a)'s table** was computed from their recorded data before this registration.
* **The Pi 3 B's reboot and load check** (above) were done with Mohamed's approval. They used no
  ad-hoc window.
* **The series script** `run_w1w_series.sh` is `run_w1v_series.sh` with the names changed to
  `w1w`. It holds no credentials; the tools it calls do, and those are not in the repo.
* **No preflight or window of W1w has been run.**

---

## Outcome — added 2026-12-06, about 17:40, after the series ended; nothing above this line was changed

**No session was run: the series was not TUNED within six steps**, as registered. All six steps
were ADJUSTs. There was no RETRY and no failed validity check. Nothing about the ratio was
measured, so W1w-1 to W1w-6 are not scored.

**Order.**
* Registered at `13062934` (16:27:38), tag `prereg-W1w`.
* The series started at 16:27:57 and ended at 17:07:27.
* CI on `13062934` ran in parallel, under the rule agreed earlier today (no analysis code was
  added). It passed during the series.

| step | windows | pi-A / pi-B / Pi 3 / B+ (mBm) | G31 spread | pi-A | pi-B | Pi 3 | B+ | rule |
|---|---|---|---|---|---|---|---|---|
| 1 | 16:30:30–16:34:01 | 600 / auto / 1100 / auto | **2.557×** | 7.04 | 3.83 | 4.71 | 9.79 | ADJUST |
| 2 | 16:37:07–16:40:38 | 500 / 1400 / 1000 / auto | 2.192× | 7.01 | 4.18 | 4.43 | 9.16 | ADJUST |
| 3 | 16:43:40–16:47:11 | 400 / 1300 / 900 / auto | 2.282× | 6.59 | 4.35 | 4.73 | 9.92 | ADJUST |
| 4 | 16:50:13–16:53:43 | 400 / 1200 / 800 / auto | 2.806× | 5.51 | 3.37 | 6.48 | 9.45 | ADJUST |
| 5 | 16:56:49–17:00:20 | 400 / 1100 / 700 / auto | 2.676× | 5.27 | 3.49 | 6.50 | 9.33 | ADJUST |
| 6 | 17:03:25–17:06:55 | 400 / 1000 / 600 / auto | 2.675× | 5.21 | 3.44 | 6.56 | 9.21 | ADJUST; not TUNED in six steps |

* Losses are in % per sender over the four G31 windows.
* The window times are the first window's start to the last window's end, from the boards' logs.
* Files: `results/hw/channel24/w1w_2026-12-06/`.
* **An independent script** (plain Python on the raw JSON) gives all six spreads and all 24
  losses exactly. A second run of it gives identical output.

**Every step held every check but balance:**
* rate checks 2 027.8–2 033.0 / 2 032.3–2 050.8 / 2 225.5–2 246.2 / 2 019.9–2 021.7 µs (pi-A / pi-B /
  Pi 3 / B+);
* every peer reached;
* frame burst 0 before and after;
* the powers read back;
* all windows complete (8 of 8 in each step);
* `0x0` at all 24 board launches and in every window (V1), with no window under-voltage;
* alone, each sender reached every receiver at ≥ 98.9 %.

All four boards reverted after every step (24 of 24 "reverted OK"). After the series all four were
on the same boots, at `0x0`, with nothing running.

**The registered readings (step 1, the first preflight, which was not a RETRY):**

* **(a) The B+'s gap: 22.5 dB** (21 at pi-A, 24 at the Pi 3). **No change** (≥ 20 dB).
  * W1v's step 1 read 24.5 (19 and 30).
  * Over W1w's six steps the gap ran 17.5–22.5 dB, as pi-B's power came down. That is inside the
    14.5–24.5 dB of the 14 earlier usable steps.
  * **The B+'s mean link: −63.2 dBm,** against −61.3 in W1v's step 1.
  * **Per link, from W1v's step 1 to W1w's step 1 (same powers):**
    * the B+'s six links moved by −5 to +2 dB (mean −1.8);
    * the six links without the B+ moved by −4 to +7 dB (mean +1.5, SD 4.2).
    * **So the rotation's effect on the B+ is not separable from the session-to-session change of
      links it did not touch.**
  * The largest change is the pi-A ↔ Pi 3 link, up 6–7 dB in both directions. The Pi 3's adapter
    was swapped between the two series. Whether the board moved then was not recorded.
* **(b) The spread: 2.557×**, between the two registered bands: neither a clear improvement
  (≤ 2.0×) nor none (≥ 2.6×).
  * The B+ was the weakest sender (9.16–9.92 %) and pi-B the strongest (3.37–4.35 %) in every
    step, so every spread is the B+'s loss over pi-B's.
  * Against W1v's 3.008×, the drop came mostly from pi-B (3.31 → 3.83 %), not from the B+
    (9.95 → 9.79 %).
  * The lowest spread in the series was 2.192× (step 2).
* **(c) F146's capture rule, out of sample: held at 19 of 24 receiver-steps = 79.2 %, so
  WEAKENED** (between 75 % and 90 %). All 24 receiver-steps had three distinct readings.
  * **The five misses:**

    | step | receiver | signal order there (dBm) | loss order there (%) |
    |---|---|---|---|
    | 2 | B+ | pi-B −64, Pi 3 −66, pi-A −74 | Pi 3 4.25, pi-B 5.43, pi-A 8.93 |
    | 3 | B+ | Pi 3 −67, pi-A −68, pi-B −71 | Pi 3 5.03, pi-B 6.01, pi-A 8.49 |
    | 4 | pi-B | Pi 3 −50, pi-A −51, B+ −53 | pi-A 4.23, Pi 3 5.52, B+ 9.51 |
    | 5 | pi-B | pi-A −51, B+ −54, Pi 3 −55 | pi-A 3.64, Pi 3 5.61, B+ 9.37 |
    | 5 | Pi 3 | pi-A −38, pi-B −40, B+ −63 | pi-B 3.40, pi-A 5.51, B+ 9.20 |

    In every miss, the two senders that swapped were 1–3 dB apart at that receiver.
  * **The discriminating cases** (a receiver's signal order differs from the senders' overall loss
    order): 4. **The local order held in none.** Three followed the senders' overall order (step 4
    at pi-B, step 5 at pi-B and at the Pi 3), and one followed neither (step 3 at the B+).
    F146's after-the-fact count was 8 of 9 for the local order.
* **(d) Every step's matrix and per-receiver losses** (R1–R4 at mid-window, the receiver's firmware
  reading; G31 loss of each sender at each receiver):

  | link (dBm) | step 1 | step 2 | step 3 | step 4 | step 5 | step 6 |
  |---|---|---|---|---|---|---|
  | pi-A → pi-B | −49 | −49 | −50 | −51 | −51 | −50 |
  | pi-A → Pi 3 | −44 | −45 | −44 | −44 | −38 | −44 |
  | pi-A → B+ | −73 | −74 | −68 | −71 | −74 | −73 |
  | pi-B → pi-A | −40 | −41 | −42 | −43 | −45 | −45 |
  | pi-B → Pi 3 | −36 | −37 | −39 | −38 | −40 | −43 |
  | pi-B → B+ | −61 | −64 | −71 | −58 | −59 | −60 |
  | Pi 3 → pi-A | −41 | −43 | −45 | −50 | −52 | −53 |
  | Pi 3 → pi-B | −41 | −43 | −46 | −50 | −55 | −53 |
  | Pi 3 → B+ | −64 | −66 | −67 | −76 | −77 | −79 |
  | B+ → pi-A | −61 | −58 | −64 | −61 | −61 | −60 |
  | B+ → pi-B | −60 | −60 | −68 | −53 | −54 | −54 |
  | B+ → Pi 3 | −60 | −60 | −57 | −64 | −63 | −63 |
  
  | loss at receiver (%) | step 1 | step 2 | step 3 | step 4 | step 5 | step 6 |
  |---|---|---|---|---|---|---|
  | pi-A at pi-B | 6.01 | 6.13 | 5.67 | 4.23 | 3.64 | 3.61 |
  | pi-A at Pi 3 | 5.84 | 5.96 | 5.62 | 5.71 | 5.51 | 5.46 |
  | pi-A at B+ | 9.28 | 8.93 | 8.49 | 6.60 | 6.67 | 6.55 |
  | pi-B at pi-A | 4.65 | 3.90 | 3.63 | 3.41 | 3.49 | 3.35 |
  | pi-B at Pi 3 | 2.92 | 3.21 | 3.41 | 3.09 | 3.40 | 3.51 |
  | pi-B at B+ | 3.92 | 5.43 | 6.01 | 3.60 | 3.57 | 3.47 |
  | Pi 3 at pi-A | 5.35 | 5.79 | 5.60 | 5.69 | 5.72 | 5.57 |
  | Pi 3 at pi-B | 3.11 | 3.25 | 3.55 | 5.52 | 5.61 | 5.81 |
  | Pi 3 at B+ | 5.68 | 4.25 | 5.03 | 8.25 | 8.17 | 8.29 |
  | B+ at pi-A | 9.86 | 9.23 | 10.11 | 9.56 | 9.43 | 9.28 |
  | B+ at pi-B | 9.87 | 9.25 | 9.94 | 9.51 | 9.37 | 9.24 |
  | B+ at Pi 3 | 9.65 | 9.00 | 9.73 | 9.27 | 9.20 | 9.11 |

**Expectations against the outcome:**

| registered expectation | outcome |
|---|---|
| no RETRY, about 60 % | no RETRY |
| (a) narrowed about 30 %, no change about 40 % | no change (22.5 dB) |
| (b) ≥ 2.6× while the gap stays above 15 dB | 2.557×, just under 2.6× |
| (c) held, about 85 % | **weakened**, 79.2 % |
| TUNED within six steps, about 15 % | not TUNED |

**After the fact (not registered; these readings were chosen after seeing the data):**

* **Separation.** Counting every pair of senders at a receiver, over all four series:
  * every pair **≥ 4 dB apart** lost in signal order: **202 of 202** (147 of 147 in W1t/W1u/W1v,
    55 of 55 in W1w);
  * pairs **1–3 dB apart**: 30 of 35 (18 of 18 earlier, 12 of 17 in W1w). All five breaks are W1w's.
  * A single reading is noisy. The kit also logs each peer's own RSSI beside the `any` reading used
    here. The two agree in median (0 dB) at every receiver in every series, but single readings
    differ by up to 3–7 dB. **A 1–3 dB order is within that noise.**
  * A rule of the form "a gap of ≥ 4 dB orders the losses" is fitted to these data. It may be used
    only after a fresh registered check on points it has not seen.
* **The Pi 3 B's power steps are steeper than asked: about 3 dB per dB in W1w.**
  * Over W1w's six steps (6–11 dBm), the Pi 3's signal fell 2.6 / 2.9 / 3.3 dB per commanded dB at
    pi-A / pi-B / the B+ (least squares).
  * Over steps 2–6 (14 → 10 dBm; it was at auto in step 1), pi-B read 1.1 / 1.3 at pi-A / the
    Pi 3. Its slope at the B+ (−2.0) follows the B+ receiver's readings, which moved by up to 13 dB
    between steps.
  * Over narrower ranges, W1t read 1.7–2.3 for the Pi 3 and W1u 1.6–3.8.
  * The driver read back each setting exactly (e.g. "txpower asked 800: txpower 8.00 dBm"), and
    the same receivers read pi-B at close to 1 dB per dB. So the steeper fall is in the Pi 3's
    output, not in the request or the receivers.
  * **Consequence:** each 1 dB step of the rule moved the Pi 3 by about 3 dB. From step 3 to step 4
    it went from 4.73 % (second best) to 6.48 % (second worst), past pi-A, and stayed there.

**What W1w shows:**
* Rotating the B+ by 90° did not close its gap. Its two-way deficit survives a move (W1u), a new
  setup (W1v) and a rotation (W1w).
* The capture rule holds wherever the signals at a receiver are clearly apart (≥ 4 dB: 55 of 55
  pairs in W1w). It did not hold at near-ties. There, W1w's losses followed the senders' overall
  order instead: the sender-level pattern that F146's after-the-fact count (8 of 9) had argued
  against.
* With the B+'s gap (17.5–22.5 dB) beyond power's reach (F146) and the Pi 3's steep power steps,
  W1m's rule cannot balance these four boards. The next step for the four-Pi arm is Mohamed's.
