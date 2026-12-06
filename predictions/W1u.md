# W1u — W1t repeated in a new layout: the Pi 3 B+ moved in to 25 cm from the centre

*Registered 2026-12-06, before any W1u preflight. Main open item W1.
* **What happened before.** W1t (tag `prereg-W1t`, outcome at `e90c568d`) ran this morning. It
  gave no session: not TUNED in six steps, spread 2.74–3.11×.
  * The B+ was the weakest sender, at full power.
  * The Pi 3 and the B+ heard each other at −81 to −90 dBm both ways.
  * The outcome named the layout as the lever left, and the layout is Mohamed's to set.
* **Mohamed (2026-12-06, about 12:00):** "i moved the b+ toward the centre and the b+ and pi3
  already on neighbouring corners".
  * Asked for the record, he answered that the B+ is now "about 25 cm" from the centre, and that
    pi-A is diagonally opposite the Pi 3.
* **What changes from W1t:** the B+'s position. Nothing else.
  * W1u runs W1t's code, plans, rule, validity, gate and score unchanged.
  * It starts at W1t's start powers, so its first preflight repeats W1t's first with only the
    layout changed.

Code, plans and kit at this commit, all unchanged since W1t's registration (`deb72cae`):
* `analysis/dsss_w1t.py` (sha256 `4a599f2cae53…`);
* `experiments/channel24/plan_w1t.txt` (`138831ee44ee4f454e13007019c4c6822c68f4052ffd0285d44ac4053f7134a5`);
* `experiments/channel24/plan_w1t_tune.txt` (`0a099c998979dc4904a4ff7a8ac4f583b6b51246285add2cc831329d2a4de081`).
  * `tests/test_w1t.py` holds these two shas against the tracked files.
* The kit `hw/channel/`, unchanged since `f2dad521` (`run_window_plan2.sh` `7eb6cb4a6c55…`,
  `run_sniffer2.sh` `c48da9875006…`).

**One naming wart, stated here.** The reused scorer names its outputs after W1t:
* `results/raw/w1t_<session>.csv`, with `run=w1t` in its header;
* `results/hw/channel24/<session>_windows.csv`, and `tune.csv` with `run=w1t_tune`.

W1u's folders carry `w1u` in their names, so nothing of W1t's is overwritten.

**The predictions are W1f's, unchanged,** as in W1t. They come from the event simulation
(`oq.run(4, …)`), with no capture (F144).*

## Setup

* **The square.** The same 1 m square as W1t, with Blue 2 and the TP-Link at its centre.
  * The corners, in order round the square: **the Pi 3 B, the B+'s old corner, pi-A, pi-B.**
    pi-A is diagonal to the Pi 3, and pi-B is diagonal to the B+'s old corner.
  * **The B+ is now about 25 cm from the centre.** The direction is taken as along its diagonal;
    Mohamed said "toward the centre".
  * The B+'s distances change as follows, with what free space alone would add to its signal
    (20 log₁₀ of the ratio):

    | to | in W1t | now | free space |
    |---|---|---|---|
    | the Pi 3 | 1.00 m | 0.75 m | +2.5 dB |
    | pi-A | 1.00 m | 0.75 m | +2.5 dB |
    | pi-B | 1.41 m | 0.96 m | +3.4 dB |

  * **Distance did not set the radio geometry in W1t.** The 1 m Pi 3 ↔ B+ pair read −84 / −85 dBm,
    weaker than the Pi 3's 1.41 m diagonal to pi-A (−70 / −77). Antennas and orientation dominated,
    as in W1s. Heights and orientation are not stated. **The RSSI matrix from R1–R4 records the
    radio geometry**, as W1t registered it.
* **The boards** (read only, 12:11, 2026-12-06): all four Pis read `throttled=0x0`, NTP
  synchronized, no job running, `wlan0` up.
  * Each is on the boot it had in W1t: pi-A and pi-B from 2026-11-30 10:30, the Pi 3 B from
    2026-12-06 02:56, the B+ from 2026-12-05 23:50.
  * The B+ was moved without losing power, so its first-session-after-boot state (F129) does not
    return. Blue 2 is on its boot of 2026-12-05 22:30, with the TSF build of `8188eu`
    (`491D54E9…`) and `tplink0` present.
* **Everything else as in W1t:**
  * channel 11, 802.11b at 1 Mb/s, frame burst 0;
  * launch order 2, 1, 3, 4;
  * the TP-Link idle in the preflights, capturing only in the long run;
  * no board rebooted;
  * the Pis untouched between TUNED and the long run.
* **No ad-hoc window has been run in this layout.**

## Rules, validity, gate and score: W1t's, unchanged

These are the sections of `predictions/W1t.md` at tag `prereg-W1t`: "The tuning series", "Validity"
and "Scored".

* **Powers P start at `1:600,2:auto,3:1100,4:auto`.**
* Each tuning preflight runs `dsss_w1t.py --tune-plan`, on the four Pis only, and is read by
  `dsss_w1t.py --step` at **1.25×**:
  * **TUNED** starts the long run at once;
  * **RETRY** repeats the same P once and is not a step; a second RETRY in a row is NO-GO;
  * **ADJUST** takes the next P from W1m's rule without its TP-Link clause (1 dB grid, floor
    4 dBm);
  * **STOP, NO-GO, or no TUNED within six steps** means no session.
* **On TUNED:** one long run at P (`dsss_w1t.py --plan`, W1h's 52 windows), with the TP-Link
  capturing. Then W1t's gate: G31 usable and within 1.5×. **GO** means it is scored once by
  `dsss_w1t.py --score`; **ABORT** means void, and W1u ends.
* **Validity V1–V6, as W1t:**
  * the bracket;
  * b ≤ 1 %;
  * every peer reached;
  * frame burst 0;
  * the A31 spread ≤ 1.5×;
  * the powers read back.
* **Scored:**
  * **W1u-1:** the bracket (V1).
  * **W1u-2:** the background (V2).
  * **W1u-3:** AUTHBC's crossing **29.50**, within 26.55–32.45.
  * **W1u-4:** per-record's crossing **8.93**, within 8.04–9.82.
  * **W1u-5:** **the ratio 3.304**, within 2.974–3.635, and above 2.5.
  * **W1u-6, repeatability:** the ratio within ±5 % of W1j's 3.280, that is 3.116–3.444.

One session only. Every preflight is reported in the order it ran.

## Reported, not scored: the layout's effect, read against W1t's first preflight

The first preflight at the start powers that is not a RETRY is compared with W1t's step 1 (`w1t_2026-12-06_t1`). Both are at the
same powers, so the B+'s position is the only change between them.

* **(a) The Pi 3 ↔ B+ signal,** both ways, against W1t step 1's −85 dBm (Pi 3 → B+) and −84 dBm
  (B+ → Pi 3). Over W1t's six steps the pair read −81 to −90 dBm. Distance alone expects about
  +2.5 dB.
* **(b) The B+'s loss in G31** (mean over the four windows, as `tune.csv` gives it), against W1t
  step 1's **10.56 %**. W1t's six step means for the B+ ran 9.03–10.56 %. A value below 9.0 % is
  below all six.
* **(c) The Pi 3's loss in G31, against W1t step 1's 7.04 %. This is the reading that can tell the
  two explanations apart.** The Pi 3 did not move, so its signal at each receiver is unchanged.
  * **≤ 6.0 %: fits a partly hidden pair.** If the Pi 3 and the B+ did not always defer to each
    other (F141), a B+ that hears the Pi 3 better collides with it less, and the Pi 3's loss falls.
  * **≥ 7.0 %: fits collisions with capture alone.** A B+ that is stronger at the receivers wins
    more of the collisions it was already having with the Pi 3, so the Pi 3's loss stays or rises.
  * **Between 6.0 and 7.0 %: unresolved.**
  * **The null that sizes the thresholds** (from W1t's raw counts, at full precision):
    * In W1t, the Pi 3's 24 G31 windows ran 6.12–8.33 %. The pooled SD within a step was
      0.42 points.
    * A four-window mean therefore has an SE of about 0.21 points.
    * 6.0 % is about 5 SE below 7.04 %, and below every one of the 24 windows.
    * **That null is within one step only.** W1t never repeated a step at the same powers, so the
      wander from one step to the next is not measured. The Pi 3's six step means ran 7.04–8.10 %,
      while the powers changed. **The 1-point margin is set to cover that wander.** The 6.0 %
      threshold sits about 1 point below 7.04 %, and the 7.0 % threshold sits at 7.04 %.
    * The recount was made before this registration, from W1t's data only (see Disclosure).
  * **Limits, stated now:**
    * The two readings are about five hours apart, under whatever other traffic channel 11
      carries.
    * Moving the B+ also changes capture for every other sender, so pi-A's and pi-B's losses move
      too.
    * **Either way, (c) is a pointer, not a proof.** The proof is the sniffer's start offsets
      (F141's criterion), which no preflight records.
* **(d) Every step's RSSI matrix and per-receiver losses,** as in W1t's outcome.
* **(e) If a session runs:** the B+'s rate-check cycle and the sniffer census, as W1t registered
  them (W1t's (a) and (b)).

## My expectations `[agent]`

* **No RETRY.** Every board is on the boot it had in W1t, and pi-B creates the cell.
* **(a) The Pi 3 ↔ B+ signal up by about 2–3 dB,** low confidence (about 60 %). Orientation moved
  with the board.
* **(b) The B+'s loss below W1t's 10.56 %,** and below 9.0 % about 60 %. It is still the highest
  or second highest of the four.
* **(c) The Pi 3's reading:**

  | result | chance |
  |---|---|
  | ≤ 6.0 % | about 25 % |
  | ≥ 7.0 % | about 35 % |
  | unresolved | about 40 % |

* **TUNED within six steps: about one chance in five.**
  * In W1t, pi-B sat at 3.2–3.4 % at every power from `auto` to 10 dBm. The spread's floor did not
    move with the rule's only knob.
  * If the B+ and the Pi 3 both fall to pi-A's level (about 5.5–6 %), the spread against pi-B's
    3.4 % is still 1.6–1.8×.
  * **Another no-session is the most likely outcome.** It would still give readings (a)–(d).
* **If a session runs:** as W1t expected it. V5 is about a coin toss; the ratio falls within
  3.25–3.35.

## Disclosure

* **Known before this registration:**
  * W1t in full, with its outcome and F145;
  * every earlier W1 session (W1j, W1k, W1n's 3.280 / 3.272 / 3.297; W1m without a session);
  * V1b, HS1 and F144.
* **One new analysis of old data, made to size (c)'s null:** a per-window recount of W1t's G31
  losses, for each sender in each of its six steps. It used plain Python on W1t's raw JSON, which
  is tracked under `results/hw/channel24/w1t_2026-12-06/`. It was made before this registration.
* **Today's board check** (12:11) was read only.
* **The series script** `run_w1u_series.sh` is `run_w1t_series.sh` with the names changed (folders
  `w1u_2026-12-06_*`, board folders `authbc_w1u_*`, stop file `STOP_W1U`). It holds no
  credentials itself; the tools it calls do, and those are not in the repo.
* **No preflight or window of W1u has been run.**

---

## Outcome — added 2026-12-06, about 14:10, after the series ended; nothing above this line was changed

**No session was run. The series ended in tuning: not TUNED in six steps, as registered.**
Nothing about the ratio was measured.

**Order.**
* Registered at `56280464` (12:33:15), tag `prereg-W1u`.
* The series started at 13:10:27, before CI had finished. Mohamed asked why each run waits about
  50 minutes for CI. W1u adds no analysis code, and the clean-worktree suite had passed (3319
  passed, 2 skipped), so the wait was dropped for this run.
* CI passed on `56280464` at 13:11:33, before the first window (13:13:05).
* The series ended at 13:50:29.

**After the first step, Mohamed was asked whether anything but the B+ had moved.** He answered
"Nothing else changed". The question followed reading (a) below.

**Every step failed on check 6 (balance) alone.** Held in all six:
* each Pi's rate check in band, none sender-limited, so no RETRY;
* every Pi reached the other three at join;
* frame burst 0 on all four, before and after;
* each power read back at its setting, then the kit's restore;
* no throttle bit and no under-voltage in any window, all 48 windows complete;
* alone, each sender reached every receiver at ≥ 97 %. The lowest was pi-A at 0.975 in step 5.

All four boards reverted after every step (24 of 24 logs), and were idle at `0x0` on unchanged
boots afterwards.

| step | windows | pi-A / pi-B / Pi 3 / B+ (mBm) | G31 spread | W1t's same step | pi-A | pi-B | Pi 3 | B+ |
|---|---|---|---|---|---|---|---|---|
| 1 | 13:13:05–13:16:36 | 600 / auto / 1100 / auto | **2.762×** | 3.109× | 5.27 | 3.58 | 6.62 | 9.90 |
| 2 | 13:19:50–13:23:20 | 500 / 1400 / 1000 / auto | 2.677× | 2.822× | 5.08 | 3.59 | 6.81 | 9.62 |
| 3 | 13:26:25–13:29:57 | 400 / 1300 / 900 / auto | 2.768× | 2.747× (Pi 3 at 1000) | 5.10 | 3.49 | 6.56 | 9.67 |
| 4 | 13:33:07–13:36:38 | 400 / 1200 / 800 / auto | 2.881× | 2.737× (Pi 3 at 900) | 4.93 | 3.85 | 9.36 | 11.10 |
| 5 | 13:39:46–13:43:17 | 400 / 1100 / 800 / auto | 2.917× | 2.862× (Pi 3 at 900) | 5.09 | 3.86 | 9.35 | 11.26 |
| 6 | 13:46:24–13:49:55 | 400 / 1000 / 800 / auto | 3.006× | 2.758× (Pi 3 at 900) | 4.54 | 3.78 | 9.44 | 11.36 |

* Losses are in % per sender over the four G31 windows.
* The window times are the first window's start to the last window's end, from the boards'
  logs.
* Step 1's plan is the tracked `plan_w1t_tune.txt` (`0a099c998979…`); steps 2–6 carry their own
  powers. From step 3 on, the rule moved the Pi 3 down as well, so steps 3–6 differ from W1t's in
  the Pi 3's power.
* Files: `results/hw/channel24/w1u_2026-12-06/`. It holds the series log and, per step, the plan,
  the launch, collect and step logs, `tune.csv`, and `node1`–`node4`.
* **An independent script** (plain Python on the raw JSON, `crosscheck_w1g.py`'s formula) gives
  all six spreads and all 24 losses exactly.

**The registered readings (a)–(c), step 1 against W1t's step 1 at the same powers:**

* **(a) The Pi 3 ↔ B+ signal: −86 dBm (Pi 3 → B+) and −81 dBm (B+ → Pi 3),** against −85 and −84.
  * That is −1 and +3 dB: no consistent gain, and less than the +2.5 dB that distance alone
    gives.
  * Over the six steps the pair read −86 to −91 and −81 to −82.
* **(b) The B+'s loss: 9.90 %,** against 10.56 %. It is not below 9.0 %. Over the six steps it ran
  9.62–11.36 %, the highest of the four in every step.
* **(c) The Pi 3's loss: 6.62 %, in the registered unresolved band (6.0–7.0 %).**
  * **The reading's premise failed.** It assumed the Pi 3's signal at each receiver was unchanged,
    since the Pi 3 did not move. **At pi-A it was not: the Pi 3 ↔ pi-A link read about 12–14 dB
    stronger in both directions.**

    | | W1t step 1 | W1u step 1 |
    |---|---|---|
    | Pi 3 → pi-A | −70 | −58 |
    | pi-A → Pi 3 | −77 | −63 |

    * It stayed stronger at every step. At 9 dBm, the Pi 3 read −62 at pi-A in W1u against −73
      and −74 in W1t.
  * **The Pi 3's loss moved only where its signal moved:**

    | receiver | W1t step 1 | W1u step 1 |
    |---|---|---|
    | pi-A | 7.11 % | 5.83 % |
    | pi-B | 5.73 % | 5.85 % |
    | B+ | 8.27 % | 8.19 % |

    pi-A's loss at the Pi 3 fell the same way, 7.12 → 5.33 %.
  * **So (c) gives no support for a partly hidden pair.** Its small fall is the pi-A link's.

**The RSSI matrix** (R1–R4, step 1, at the start powers; the receiver's firmware reading, dBm):

| sender → | pi-A | pi-B | Pi 3 | B+ |
|---|---|---|---|---|
| pi-A (6 dBm) | — | −58 | −63 | −77 |
| pi-B (auto) | −49 | — | −58 | −68 |
| Pi 3 (11 dBm) | −58 | −62 | — | −86 |
| B+ (auto) | −69 | −68 | −81 | — |

* **The B+'s own links moved by 3 dB or less in every direction, despite its move** (step 1
  against W1t's step 1). Taken with the
  12–14 dB change on a link between two boards that did not move, this is W1s's lesson again: at
  1 m indoors, the position of a board and its cables sets the other links' multipath. A taped
  layout does not fix the radio geometry.
  * Mohamed says nothing else changed. The two readings are also about six hours apart. **The two
    causes cannot be separated from these data.**

**Reported, not registered: what the later steps show.**

* **The Pi 3's power steps were larger than 1 dB at the receivers.**
  * From 9 to 8 dBm its signal fell 5–6 dB at pi-A (−62 → −67 or −68) and 6 dB at pi-B (−67 →
    −73), in all three 8 dBm steps.
  * From 11 to 9 dBm it fell 4–5 dB.
  * These are single readings per step: a pointer, not a measurement of the transmitted power.
* **A step change at 9 → 8 dBm.** For the pair, the loss at the other member:

  | | Pi 3 at 11 / 10 / 9 dBm (steps 1–3) | Pi 3 at 8 dBm (steps 4–6) |
  |---|---|---|
  | B+'s loss at the Pi 3 | 9.6–9.9 % | 12.1–12.6 % |
  | Pi 3's loss at the B+ | 8.1–8.7 % | 11.3–11.6 % |

  * **The B+'s signal at the Pi 3 did not change** (−81 / −82). The Pi 3 → B+ reading went from
    −86 to −89 over steps 1–3, then to −90 or −91. Alone, the Pi 3 still reached the B+ at
    ≥ 99.5 %.
  * **One explanation fits both directions:** once the B+ hears the Pi 3 only at about −91 dBm, it
    sometimes starts over the Pi 3's frames. Each is then transmitting while the other's frame
    arrives, and a radio cannot receive while it sends.
  * **The pattern at the other receivers fits capture deciding the overlaps:**
    * At pi-B the B+ is the stronger (−68 against −73). There the Pi 3's loss rose (6.1 → 10.9 %)
      and the B+'s fell (9.5 → 8.8 %).
    * pi-B's own power also fell 1 dB at step 4, which cannot raise the B+'s loss at the Pi 3.
  * **This was seen after the fact, in a series not designed for it.** W1t's layout gave a
    different pattern: the B+ lost 12.35 % at the Pi 3 in W1t's step 1, with the Pi 3 at 11 dBm.
    **It is a hypothesis, not a finding.** A registered test would alternate the Pi 3 between 9
    and 8 dBm in one series, with the sniffer recording the start offsets of overlapping Pi 3 and
    B+ frames (F141's criterion).
* **The rate checks:**

  | board | cycle (µs) |
  |---|---|
  | B+ | 2 019.7–2 021.6 |
  | pi-A | 2 022.0–2 025.5 |
  | pi-B | 2 049.1–2 064.8 |
  | Pi 3 | 2 186.5–2 247.2 |

  The B+ again sits with the Pi 4s (F145). The Pi 3's range reaches lower than in W1t
  (2 221.7–2 243.7).

**Against the expectations:**
* "No RETRY": **held.**
* "(a) up by about 2–3 dB, about 60 %": **not held,** −1 and +3 dB.
* "(b) below 10.56 %": held, at 9.90 %. "Below 9.0 % about 60 %": **not held.** "Still the
  highest or second highest": held, the highest in all six steps.
* "(c) unresolved, about 40 %": **unresolved,** and its premise failed (above).
* "TUNED within six steps, about one chance in five": **not TUNED.**

**What it means.**
* In two layouts and twelve steps, power alone did not balance these four Pis within 1.25×.
  The spread ran 2.68–3.11×.
* The ends never moved:
  * **pi-B** was the strongest in every step of both series, at 3.2–3.9 %;
  * **the B+** was the weakest in every step, at 9.0–11.4 %, at full power, which the rule cannot
    raise.
* Moving the B+ 25 cm toward the centre did not change its own links, and changed one it was
  not part of.

Nothing about the ratio was measured. W1j, W1k and W1n stand as the hardware ratio.
