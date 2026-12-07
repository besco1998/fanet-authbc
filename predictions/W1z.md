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
