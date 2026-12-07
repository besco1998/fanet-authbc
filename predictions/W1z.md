# W1z — the layout of the 15:13 balance check, registered before its tuning series

*Registered 2026-12-07, before any W1z preflight. Main open item W1.
* **What happened before.** W1y (tag `prereg-W1y`, outcome `6bd97e1e`) gave no session: not tuned
  at 2.007–2.163× over six steps, then a NO-GO on the Pi 3 B's power.
* **This afternoon, six unregistered one-round balance checks** were run at W1t's start powers while
  Mohamed changed the Pi 3 B's power and moved the boards (table below). **Check 6 read 1.420×**, the
  best four-Pi balance so far; the best registered step had been 1.923× (W1x).
* **Mohamed:** "Can we make it fast then fine tune". W1t's registered tuning series is the
  fine-tune: from the start powers it steps the powers until the spread is ≤ 1.25×, then starts the
  long run.
* **What W1z asks:** whether this layout tunes, and if it does, the ratio session, scored as W1t.

Code, plans and kit at this commit, all unchanged since W1t's registration (`deb72cae`):
* `analysis/dsss_w1t.py` (sha256 `4a599f2cae53…`);
* `experiments/channel24/plan_w1t.txt` (`138831ee44ee4f454e13007019c4c6822c68f4052ffd0285d44ac4053f7134a5`);
* `experiments/channel24/plan_w1t_tune.txt` (`0a099c998979dc4904a4ff7a8ac4f583b6b51246285add2cc831329d2a4de081`).
  * `tests/test_w1t.py` holds these two shas against the tracked files.
* The kit `hw/channel/`, unchanged since `f2dad521`.

**The deviation of W1v–W1y stays:** Blue 2 is off the network, so a long run would go on the four
Pis without the sniffer. Nothing scored, and no validity check, uses the sniffer.

**The predictions are W1f's, unchanged** (`oq.run(4, …)`, no capture: F144).*

## Setup

* **The layout is the one of balance check 6 (15:13:06–15:17:22), untouched since.**
  * Mohamed arranged it in several moves this afternoon ("i moved the b+", "i moved the b+ closer to
    pi-a", and two further rearrangements before checks 5 and 6). The positions were not measured;
    the radio links at check 6 describe it (below).
  * The square on the couch, the boards about 45 cm above the floor, is W1v–W1y's base.
* **The Pi 3 B's power.**
  * W1y ended on its second charger's dip. Then: the official supply (continuous under-voltage at
    idle), a new cable (four dips in 46 s at idle), and from 14:04 **another original cable**.
  * On that cable it dipped at power-on (14:04:30–36) and once at 14:45:20–24, 41 s after a check's
    last window. It held through every window of checks 2–6 (each check's under-voltage check: 0).
* **The Pi 3 B, soft-rebooted by Mohamed at about 16:03** (a clean shutdown record; power stayed on)
  to clear the sticky bits of its 14:04 dip. New boot `bcf298c2` at 16:03:22: `0x0`, no voltage or
  throttle line in its kernel log, clock synced.
  * **Its staged load check** (16:05:07–16:05:38; 1, 2 and 4 cores for 9 s each, stopping at any
    non-zero reading): `0x0` at all 30 readings, 1.2 GHz at every stage, 59.6 °C at the end, no
    process left behind.
  * Necessary, not sufficient: earlier supplies passed this check and dipped later.
* **The other boards:** pi-A on its boot of 14:57 on 2026-12-06 (`898acebf`), pi-B on 11:25:36
  (`2f98c26c`), the B+ on 14:03:54 (`4a76ae23`), all at `0x0`, nothing running. Blue 2 is off the
  network.
* **F129:** the Pi 3 B is freshly booted, so a first RETRY is likely.
* **Everything else as in W1t:**
  * channel 11, 802.11b at 1 Mb/s, frame burst 0;
  * launch order 2, 1, 3, 4;
  * no board rebooted during W1z;
  * the Pis untouched between registration and the end of the long run.

**The links at check 6** (R1–R4 mid-window, dBm; start powers):

| from \ to | pi-A | pi-B | Pi 3 | B+ |
|---|---|---|---|---|
| pi-A | — | −47 | −53 | −74 |
| pi-B | −39 | — | −65 | −55 |
| Pi 3 | −48 | −69 | — | −64 |
| B+ | −63 | −55 | −61 | — |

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
  * **W1z-1:** the bracket (V1).
  * **W1z-2:** the background (V2).
  * **W1z-3:** AUTHBC's crossing **29.50**, within 26.55–32.45.
  * **W1z-4:** per-record's crossing **8.93**, within 8.04–9.82.
  * **W1z-5:** **the ratio 3.304**, within 2.974–3.635, and above 2.5.
  * **W1z-6, repeatability:** the ratio within ±5 % of W1j's 3.280, that is 3.116–3.444.

One session only. Every preflight is reported in the order it ran.

## Registered readings

* **(a) The step-1 spread** (the first preflight at the start powers that is not a RETRY), reported
  against check 6's 1.420×. No band is registered: check 6 is one round.
* **(b) The ≥ 4 dB capture rule, third registered test.** W1x's definition and bands, unchanged
  (held ≥ 95 % of pairs, fails < 90 %), over every preflight of W1z that is not a RETRY. Reported
  alone and pooled with W1x and W1y (69 of 69).
* **(c) Every step's matrix, each sender's loss, and its loss at each receiver.**

## My expectations `[agent]`

* **The first preflight a RETRY,** about 80 % (F129).
* **TUNED within six steps,** about 35 %. Check 6 is 1.420× from one round, and single links have
  moved up to 10 dB between rounds in one layout.
* **A stop on the Pi 3 B's power,** about 25 %.
* **If TUNED:** the gate GO about 70 %; if GO, the ratio inside 2.974–3.635 about 85 % (W1j 3.280,
  W1k 3.272).

## Disclosure

* **Known before this registration:** W1t–W1y in full, and the six unregistered balance checks of
  this afternoon (each one round at the start powers; data in
  `results/hw/channel24/diagbal_2026-12-07b` … `g`):

  | check | windows | after | spread | pi-A | pi-B | Pi 3 | B+ |
  |---|---|---|---|---|---|---|---|
  | 1 | 14:10:26 | the cable swaps | 3.146× | 3.21 | 6.30 | 5.78 | 10.08 |
  | 2 | 14:27:32 | the B+ moved | 1.614× | 5.31 | 6.46 | 5.10 | 8.23 |
  | 3 | 14:40:44 | the B+ closer to pi-A | 1.622× | 5.22 | 6.67 | 5.11 | 8.28 |
  | 4 | 14:53:52 | (Mohamed: "try again now") | 1.945× | 4.32 | 7.66 | 5.02 | 8.41 |
  | 5 | 15:04:43 | (Mohamed: "try again now") | 2.464× | 6.76 | 4.25 | 3.91 | 9.63 |
  | 6 | 15:13:06 | (Mohamed: "try again now") | **1.420×** | 5.17 | 5.28 | 6.65 | 7.35 |

  * Each was formally a NO-GO on the Pi 3 B's sticky bits from its power-on dip; every other check
    held.
  * A seventh attempt at 13:43 was stopped before any window: the Pi 3 B read under-voltage on the
    official supply.
* **This layout was chosen after seeing those checks.** That selects the setup for balance, which is
  what the tuning series needs; it selects nothing that is scored. No long-run data of any kind has
  been seen.
* **The series script** `run_w1z_series.sh` is `run_w1y_series.sh` with the names changed to `w1z`.
  It holds no credentials; the tools it calls do, and those are not in the repo.
* **No preflight or window of W1z has been run.**

---

## Outcome — added 2026-12-07, about 17:15, after the series ended; nothing above this line was changed

**No session was run: not TUNED in six steps**, as registered. The series ended at step 6 at
**1.340×**, the closest a registered four-Pi step has come to 1.25×. Every other check held in every
step, the Pi 3 B's power included. Nothing about the ratio was measured, so W1z-1 to W1z-6 are not
scored.

**Order.**
* Registered at `9d79df64` (16:16:28), tag `prereg-W1z`. CI on it passed.
* The series started at 16:16:45 and ended at 16:56:44.

| preflight | counts as | windows | pi-A / pi-B / Pi 3 / B+ (mBm) | G31 spread | three-board | pi-A | pi-B | Pi 3 | B+ | rule |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **step 1** | 16:18:53–16:22:49 | 600 / auto / 1100 / auto | **1.468×** | 1.284× | 5.09 | 5.36 | 6.53 | 7.47 | ADJUST |
| 2 | step 2 | 16:25:28–16:29:24 | 500 / 1400 / 1100 / auto | 1.544× | 1.266× | 5.05 | 5.25 | 6.40 | 7.80 | ADJUST |
| 3 | step 3 | 16:32:16–16:36:12 | 400 / 1300 / 1100 / auto | 1.398× | 1.245× | 5.26 | 5.21 | 6.49 | 7.28 | ADJUST |
| 4 | step 4 | 16:38:50–16:42:44 | 400 / 1200 / 1100 / auto | 1.505× | 1.305× | 5.06 | 5.28 | 6.61 | 7.62 | ADJUST |
| 5 | step 5 | 16:45:26–16:49:21 | 400 / 1100 / 1100 / auto | 1.501× | 1.285× | 5.10 | 5.64 | 6.55 | 7.65 | ADJUST |
| 6 | step 6 | 16:52:18–16:56:14 | 400 / 1000 / 1100 / auto | **1.340×** | 1.140× | 5.59 | 5.74 | 6.37 | 7.49 | ADJUST; not TUNED in six steps |

* Losses are in % per sender over the four G31 windows. "Three-board" is the spread among pi-A,
  pi-B and the Pi 3.
* The window times are from the boards' logs (32 window ends in every preflight).
* Files: `results/hw/channel24/w1z_2026-12-07/`.
* **An independent script** (plain Python on the raw JSON) gives all six spreads and all 24 losses
  exactly as the kit's `tune.csv` does. A second run of each script gives identical output.

**Validity, every step:**
* **The Pi 3 B held:** all 24 board readings at launch were `0x0`, and so was every window reading
  of every board (no file with a non-zero throttle value). Its kernel logged no voltage line from
  its 16:03 boot to the end.
* rate checks 2 019.2–2 054.0 / 2 023.2–2 069.3 / 2 211.5–2 258.7 / 2 019.8–2 022.9 µs (pi-A / pi-B /
  Pi 3 / B+);
* every peer reached; frame burst 0; the powers read back; all windows complete (8 of 8 in each);
* alone, each sender reached every receiver at ≥ 98.96 %;
* all four boards reverted after every preflight (24 of 24).
* The only failed check, in every step, was the balance (check 6).

**The registered readings:**

* **(a) The step-1 spread: 1.468×**, against check 6's 1.420× an hour earlier. The 12 links read
  within ±1 dB of check 6's: the layout held.
* **(b) The ≥ 4 dB capture rule, third registered test: HELD, 70 of 70 pairs.**
  * **Pooled with W1x and W1y: 139 of 139.**
  * Pairs 1–3 dB apart: 2 of 2 in signal order (no prediction).
  * The pairs at one receiver in one step are not independent.
* **(c) The matrices and per-receiver losses** (R1–R4 at mid-window; G31 loss of each sender at
  each receiver, from counts):

  | link (dBm) | check 6 | W1z step 1 | W1z step 2 | W1z step 3 | W1z step 4 | W1z step 5 | W1z step 6 |
  |---|---|---|---|---|---|---|---|
  | pi-A → pi-B | −47 | −46 | −48 | −49 | −48 | −48 | −49 |
  | pi-A → Pi 3 | −53 | −52 | −47 | −53 | −54 | −45 | −53 |
  | pi-A → B+ | −74 | −74 | −74 | −76 | −75 | −76 | −76 |
  | pi-B → pi-A | −39 | −39 | −40 | −41 | −42 | −42 | −44 |
  | pi-B → Pi 3 | −65 | −66 | −66 | −68 | −69 | −68 | −71 |
  | pi-B → B+ | −55 | −55 | −57 | −58 | −59 | −60 | −62 |
  | Pi 3 → pi-A | −48 | −47 | −47 | −47 | −47 | −47 | −47 |
  | Pi 3 → pi-B | −69 | −70 | −70 | −70 | −70 | −70 | −70 |
  | Pi 3 → B+ | −64 | −64 | −64 | −64 | −64 | −64 | −64 |
  | B+ → pi-A | −63 | −64 | −64 | −63 | −64 | −61 | −63 |
  | B+ → pi-B | −55 | −54 | −54 | −54 | −55 | −56 | −55 |
  | B+ → Pi 3 | −61 | −60 | −61 | −60 | −60 | −61 | −60 |
  
  | loss at receiver (%) | step 1 | step 2 | step 3 | step 4 | step 5 | step 6 |
  |---|---|---|---|---|---|---|
  | pi-A at pi-B | 3.38 | 3.41 | 3.55 | 3.25 | 3.63 | 3.86 |
  | pi-A at Pi 3 | 2.82 | 2.59 | 2.95 | 2.89 | 2.55 | 2.97 |
  | pi-A at B+ | 9.06 | 9.16 | 9.28 | 9.05 | 9.12 | 9.94 |
  | pi-B at pi-A | 3.43 | 3.52 | 3.54 | 3.35 | 3.66 | 3.90 |
  | pi-B at Pi 3 | 8.98 | 8.75 | 8.76 | 8.87 | 9.42 | 9.56 |
  | pi-B at B+ | 3.67 | 3.48 | 3.33 | 3.63 | 3.85 | 3.75 |
  | Pi 3 at pi-A | 5.64 | 5.32 | 5.64 | 5.61 | 5.48 | 5.64 |
  | Pi 3 at pi-B | 8.25 | 8.21 | 8.23 | 8.48 | 8.24 | 8.22 |
  | Pi 3 at B+ | 5.71 | 5.67 | 5.60 | 5.73 | 5.93 | 5.26 |
  | B+ at pi-A | 9.39 | 9.75 | 9.08 | 9.58 | 9.63 | 9.37 |
  | B+ at pi-B | 6.92 | 7.05 | 6.75 | 7.05 | 7.15 | 7.19 |
  | B+ at Pi 3 | 6.10 | 6.61 | 6.02 | 6.24 | 6.17 | 5.91 |

**Expectations against the outcome:**

| registered expectation | outcome |
|---|---|
| first preflight a RETRY, about 80 % (F129) | **no RETRY.** My expectation was wrong: only the Pi 3 B was fresh, and pi-B, which creates the cell, was warm. W1w had shown the same (no RETRY with only the Pi 3 B fresh). |
| TUNED within six steps, about 35 % | no; best 1.340× |
| a stop on the Pi 3 B's power, about 25 % | no; it held through all 48 windows |
| gate and ratio | not reached |

**After the fact (not registered):**
* **The F146 full-order rule** matched at all 24 receiver-steps.
* **Why the rule could not close the gap.** pi-A was at its 4 dBm floor from step 3. The only lever
  left was pi-B, turned 14 → 10 dBm, and its signal fell 4–5 dB at each receiver (slope 1.00, as
  before). But **at every receiver pi-B stayed on the same side of every other sender**, so the
  captures did not change. Its loss moved only 5.21–5.74 %. The step-to-step spread (1.340–1.544×) is
  round-to-round variation around a fixed ranking: the B+ 7.28–7.80 %, the Pi 3 6.37–6.61 %, pi-B
  and pi-A 5.05–5.74 %.
* **The B+'s deficit is at pi-A:** it arrives there at −61 to −64 dBm, 19–25 dB below pi-B and
  14–17 dB below the Pi 3, and loses 9.08–9.75 % there in every step. At pi-B and the Pi 3 it loses
  5.91–7.19 %.
* **At the B+, pi-B (−62 dBm by step 6) was approaching the Pi 3 (−64).** If it had gone below the
  Pi 3 by a few dB, the ≥ 4 dB rule says pi-B would have started to lose there, raising its loss.
  That is a conjecture about steps the rule did not allow; it is not a result.

**What W1z shows:**
* **The best four-Pi balance of the series, held over the 40-minute series:** 1.34–1.54×, with nothing touched
  and the 12 links within ±1 dB of an hour earlier.
* **W1m's rule did not close the last 1.34 → 1.25 here.** It only turns senders down, and in six
  steps its moves took no sender across another at any receiver, so the captures did not change. The B+'s 9–10 % at pi-A is
  the remaining gap.
* **The Pi 3 B's power held** on the third original cable after a soft reboot: 48 windows at `0x0`.
* **The ≥ 4 dB capture rule held a third time,** 70 of 70 (139 of 139 pooled).
