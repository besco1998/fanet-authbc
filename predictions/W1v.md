# W1v — the W1 attempt in a new setup: the four Pis 45 cm up, on a couch, cables managed

*Registered 2026-12-06, before any W1v preflight. Main open item W1.
* **What happened before.** Two series today gave no session:
  * W1t (tag `prereg-W1t`) in the morning square;
  * W1u (tag `prereg-W1u`), after the B+ was moved 25 cm in from its corner.
  * Neither was TUNED in six steps. **pi-B was the strongest sender and the B+ the weakest in all
    twelve steps.**
  * The Pi 3 ↔ pi-A link changed by 12–14 dB between the two, though neither board moved.
* **Mohamed (2026-12-06, about 15:00):** "i have arranged the setup in a 1 meter square above the
  ground about 45 cm on a big couch with some cable managment and the 2 pi3 s are on neighbouring
  corners test and evaluate this setup".
  * Asked, he answered that **pi-A is diagonally opposite the Pi 3 B**, and that **Blue 2 (the
    TP-Link sniffer) is not in the setup now**.
  * Of the two scopes offered, he chose the full W1 attempt.
* **What W1v is:** W1u run in this setup, with W1t's code, plans, rule, validity, gate and score
  unchanged, from the same start powers.
  * Its first usable preflight is compared with W1t's and W1u's first steps at identical powers.
  * If it tunes, the ratio session runs.

Code, plans and kit at this commit, all unchanged since W1t's registration (`deb72cae`):
* `analysis/dsss_w1t.py` (sha256 `4a599f2cae53…`);
* `experiments/channel24/plan_w1t.txt` (`138831ee44ee4f454e13007019c4c6822c68f4052ffd0285d44ac4053f7134a5`);
* `experiments/channel24/plan_w1t_tune.txt` (`0a099c998979dc4904a4ff7a8ac4f583b6b51246285add2cc831329d2a4de081`).
  * `tests/test_w1t.py` holds these two shas against the tracked files.
* The kit `hw/channel/`, unchanged since `f2dad521`.

**One deviation from W1t, stated here: the long run runs without the sniffer.** Blue 2 is not in
the setup (Mohamed).
* The long run is launched on the four Pis alone, by the same Pi launcher as every preflight.
* W1t's reported item (b), the sniffer census, is dropped.
* Nothing scored, and no validity check, uses the sniffer. The scorer treats the census as
  optional.

**The naming wart of W1u stays:** the reused scorer writes `results/raw/w1t_<session>.csv`. W1v's
folders carry `w1v`.

**The predictions are W1f's, unchanged,** from the event simulation (`oq.run(4, …)`), with no
capture (F144).*

## Setup

* **The square.** 1 m on a side, on a large couch, the boards about **45 cm above the floor**,
  with the cables managed.
  * In W1t and W1u the boards stood in a square at a height not stated.
  * The corners, in order round the square: **the Pi 3 B, the B+, pi-A, pi-B.** pi-A is diagonal
    to the Pi 3 B, and pi-B to the B+.
  * **This is the same order as W1t.** Each board keeps its neighbours, so a board effect cannot
    be separated from a position effect here. That is stated, not tested.
  * Heights within the square and antenna orientation are not stated. **The R1–R4 RSSI matrix
    records the radio geometry.**
* **The boards** (read only, 15:01):
  * **all four Pis were rebooted at 14:57,** when they were unplugged for the move: pi-A and pi-B
    at 14:57:17, the Pi 3 B at 14:57:03, the B+ at 14:57:05;
  * each reads `throttled=0x0`, NTP synchronized, no job running, `wlan0` up.
* **Blue 2 is off the network.** A read-only ping sweep of the home subnet found the router, the
  B+, pi-B and two hosts without ssh; pi-A and the Pi 3 answered ssh. Mohamed confirmed Blue 2 is
  not in the setup.
* **F129 applies to all four boards.** Each has had no ad-hoc session since its boot, and pi-B,
  which creates the cell, is no longer warm.
* **Everything else as in W1t:**
  * channel 11, 802.11b at 1 Mb/s, frame burst 0;
  * launch order 2, 1, 3, 4;
  * no board rebooted during W1v;
  * the Pis untouched between TUNED and the long run.
* **No ad-hoc window has been run in this setup.**

## Rules, validity, gate and score: W1t's, unchanged

These are the sections of `predictions/W1t.md` at tag `prereg-W1t`: "The tuning series", "Validity"
and "Scored".

* **Powers P start at `1:600,2:auto,3:1100,4:auto`.**
* Each tuning preflight runs on the four Pis and is read by `dsss_w1t.py --step` at **1.25×**:
  * **TUNED** starts the long run at once;
  * **RETRY** repeats the same P once and is not a step; a second RETRY in a row is NO-GO;
  * **ADJUST** takes the next P from W1m's rule without its TP-Link clause;
  * **STOP, NO-GO, or no TUNED within six steps** means no session.
* **On TUNED:** one long run at P (W1h's 52 windows) on the four Pis, without the sniffer. Then
  W1t's gate: G31 within 1.5×. **GO** means it is scored once by `dsss_w1t.py --score`; **ABORT**
  means void.
* **Validity V1–V6, as W1t.**
* **Scored:**
  * **W1v-1:** the bracket (V1).
  * **W1v-2:** the background (V2).
  * **W1v-3:** AUTHBC's crossing **29.50**, within 26.55–32.45.
  * **W1v-4:** per-record's crossing **8.93**, within 8.04–9.82.
  * **W1v-5:** **the ratio 3.304**, within 2.974–3.635, and above 2.5.
  * **W1v-6, repeatability:** the ratio within ±5 % of W1j's 3.280, that is 3.116–3.444.

One session only. Every preflight is reported in the order it ran.

## Reported, not scored: the setup, against W1t's and W1u's first step

The first preflight at the start powers that is not a RETRY is compared with W1t's step 1
(`w1t_2026-12-06_t1`) and W1u's step 1 (`w1u_2026-12-06_t1`). All three are at the same powers.

* **(a) The G31 spread,** against **3.109×** (W1t) and **2.762×** (W1u):

  | spread | reading |
  |---|---|
  | ≤ 2.0× | **a clear improvement** |
  | 2.0–2.6× | modest |
  | ≥ 2.6× | no improvement |

  * **The null.** Within W1t and W1u, consecutive steps moved the spread by up to 0.29×, over a
    range of 0.33–0.37× per series, while the powers changed.
  * A spread of 2.0× is 0.76× below W1u's step 1, more than twice that range.
* **(b) The RSSI matrix and its weakest link.** The weakest was Pi 3 → B+ in both earlier series:
  −85 dBm in W1t and −86 in W1u.
* **(c) Each sender's loss, and its loss at each receiver.** Are pi-B and the B+ still the two
  ends? With the same corner order, a "yes" cannot say whether the cause is the board or the
  position.
* **(d) The Pi 3 / B+ pair's losses at each other,** at every step, set beside the Pi 3 → B+
  reading. This is a descriptive look at W1u's post-hoc pattern; it is not a test of it.
* **(e) If a session runs:** the B+'s rate-check cycle, as W1t's (a).

## My expectations `[agent]`

* **The first preflight a RETRY,** about 70 %. All four boards are on fresh boots, and the cell's
  creator is cold too.
* **(a)** A clear improvement about 30 %, modest about 35 %, none about 35 %.
  * Raising the boards off the floor may strengthen the weak links.
  * But W1u showed that one board's move can change a link by 12–14 dB either way, so the sign is
    not predictable.
* **(c) pi-B the strongest again,** about 55 %. **The B+ the weakest again,** about 50 %.
* **TUNED within six steps:** about one chance in four.
* **If a session runs:** as W1t expected it. V5 is about a coin toss, and the ratio falls within
  3.25–3.35.

## Disclosure

* **Known before this registration:** W1t and W1u in full, and every earlier W1 session.
* **Today's checks since the move** were read only: the board check at 15:01, and the ping sweep
  and ssh banner reads that found Blue 2 absent.
* **The series script** `run_w1v_series.sh` is `run_w1u_series.sh` with the names changed to
  `w1v`. Its long run calls the Pi launcher in place of the sniffer launcher, and does not collect
  a sniffer. It holds no credentials itself; the tools it calls do, and those are not in the repo.
* **No preflight or window of W1v has been run.**

---

## Outcome — added 2026-12-06, about 16:30, after the series ended; nothing above this line was changed

**No session was run. The series ended in a NO-GO at tuning step 2**, as registered. The Pi 3 B's
throttle register read `0x50000` ("under-voltage has occurred", "throttling has occurred") at that
step's launch. Nothing about the ratio was measured.

**Order.**
* Registered at `70c5ec09` (15:29:20), tag `prereg-W1v`.
* The series started at 15:29:37 and ended at 15:49:38.
* CI ran in parallel, under the rule agreed earlier today (no analysis code was added). It
  passed before this outcome was committed.

| preflight | counts as | windows | pi-A / pi-B / Pi 3 / B+ (mBm) | G31 spread | pi-A | pi-B | Pi 3 | B+ | rule |
|---|---|---|---|---|---|---|---|---|---|
| 1 | RETRY, not a step | 15:32:13–15:35:43 | 600 / auto / 1100 / auto | (2.058×) | 0.77 | 0.47 | 0.65 | 0.97 | RETRY: all four sender-limited, 1 665.7–1 666.2 µs (F129) |
| 2 | **step 1** | 15:39:01–15:42:32 | 600 / auto / 1100 / auto | **3.008×** | 7.10 | 3.31 | 5.07 | 9.95 | ADJUST |
| 3 | step 2 | 15:45:37–15:49:07 | 500 / 1400 / 1000 / auto | 2.690× | 6.97 | 3.52 | 5.57 | 9.46 | **NO-GO**: the Pi 3's throttle bits (V1) |

* Losses are in % per sender over the four G31 windows.
* The window times are the first window's start to the last window's end, from the boards' logs.
* Preflight 1 ran at the rate the boards use in their first ad-hoc session after a boot (F129), so
  its losses are not comparable. It is reported, not read.
* Files: `results/hw/channel24/w1v_2026-12-06/`.
* **An independent script** (plain Python on the raw JSON) gives all three spreads and all twelve
  losses exactly.

**Step 1 held every check but balance:**
* rate checks 2 039.5 / 2 095.6 / 2 304.2 / 2 050.0 µs (pi-A / pi-B / Pi 3 / B+), in band but
  0.6–2.5 % slower than the slowest W1t or W1u preflight. Step 2 read 2 029.0 / 2 061.7 / 2 261.6 /
  2 020.2 µs;
* every peer reached;
* frame burst 0;
* the powers read back;
* all windows complete, `0x0` before and after each of its eight windows;
* alone, each sender reached every receiver at ≥ 99.4 %.

All four boards reverted after every preflight (12 of 12 logs).

**The under-voltage came between step 1 and step 2, outside any measured window.**
* The Pi 3 read `0x0` at step 1's launch (15:36:37) and before and after every window of step 1.
  The last window ended about 15:42:32.
* It then reverted to the home Wi-Fi (finished 15:42:47) and was collected.
* At step 2's launch (15:43:12) it read `0x50000`.
* In step 2's windows the current under-voltage bit stayed clear (check 5 held), but V1 requires
  `0x0`, so the step was a NO-GO and the series ended.
* Afterwards the board was idle on the same boot, still reading `0x50000`; the bits are sticky.
* **This board read `0x0` throughout W1t and W1u.** The change is the setup's power path (cable or
  adapter after the move), not the measurement. Nothing was power-cycled.

**The registered readings, step 1 against W1t's and W1u's step 1 at the same powers:**

* **(a) The spread: 3.008×,** against 3.109× (W1t) and 2.762× (W1u). **No improvement** (≥ 2.6×).
  Step 2, at the rule's next powers, read 2.690×.
* **(b) The links: every one is much stronger.** The weakest is −68 dBm (pi-A → B+), against −85
  (W1t) and −86 (W1u). Pi 3 → B+ went from −85 / −86 to −66, and B+ → Pi 3 from −84 / −81 to −62.
  The RSSI matrix (R1–R4, step 1; the receiver's firmware reading, dBm):

  | sender → | pi-A | pi-B | Pi 3 | B+ |
  |---|---|---|---|---|
  | pi-A (6 dBm) | — | −49 | −51 | −68 |
  | pi-B (auto) | −41 | — | −32 | −57 |
  | Pi 3 (11 dBm) | −47 | −40 | — | −66 |
  | B+ (auto) | −60 | −55 | −62 | — |

  At the same powers, each link was 8–26 dB stronger than in W1t's step 1. Averaged over both
  directions and all usable preflights, each board's links rose by 16–24 dB:

  | board | W1t | W1v |
  |---|---|---|
  | pi-A | −68.8 | −52.9 |
  | pi-B | −62.3 | −46.4 |
  | Pi 3 | −74.4 | −50.4 |
  | B+ | −77.2 | −61.4 |

* **(c) The ends did not move:** pi-B was the strongest sender (3.31 %, 3.52 %) and the B+ the
  weakest (9.95 %, 9.46 %) in both steps. With the corner order unchanged, this cannot say board
  from position (but see F146 below).
* **(d) The Pi 3 / B+ pair:**
  * The B+ lost 9.83 % at the Pi 3 against 10.05 / 9.98 % at pi-A and pi-B, so there was no
    excess at its neighbour.
  * The Pi 3 lost 6.52 % at the B+ against 5.68 / 3.02 % at the others. That is its middle signal
    at the B+, as capture orders it (below).
  * Step 2 was alike.
  * The pair sat at −66 / −62 dBm, more than 20 dB above where W1u's post-hoc pattern appeared
    (≤ −90). It was not reached here.

**Against the expectations:**
* "The first preflight a RETRY, about 70 %": **held.**
* "(a) None about 35 %": **none** (3.008×).
* "pi-B the strongest again, about 55 %" and "the B+ the weakest again, about 50 %": **both held.**
* "TUNED within six steps, about one in four": the series ended at step 2, on the Pi 3's power.

**Reported, not registered: two patterns across W1t, W1u and W1v** (F146 in
`docs/audits/model_provenance.md`). These are analyses after the fact of the three series'
recorded preflights.

* **Each receiver's losses follow the order of the signals arriving there.**
  * At a receiver, the sender heard strongest lost least, and the one heard weakest lost most.
    This held at **55 of 56** receiver-steps (W1t 24, W1u 24, W1v 8; the RETRY preflight excluded).
    The one miss is a tie in the two readings (−66 / −66 dBm).
  * Where a receiver's own signal order differs from the senders' overall order, the losses there
    followed the receiver's own order in 8 of 9 cases. The ninth is that tie.
  * This is capture (F144) at work: the stronger frame survives an overlap.
* **The B+ is weak in both directions, by 14–30 dB.**
  * At the two receivers that hear both pi-B and the B+ (pi-A, the Pi 3), pi-B's signal was
    14–30 dB above the B+'s in every usable preflight of all three series (means 21.4 / 18.3 /
    22.2 dB).
  * **The pi-B ↔ B+ link is close to symmetric** (0 to 7 dB), with both at full power. Every
    other link's asymmetry follows the power settings. So the B+ hears as weakly as it is heard:
    the cause is in its antenna path (orientation, the board's surroundings or the board itself),
    not in its power setting.

**What it means.**
* **The couch setup made every link stronger, by 8–26 dB, and the balance no better.** The balance is
  set by the order of the signals at each receiver, not by their level.
* **Power cannot fix it.** The B+ arrives 14–30 dB below pi-B wherever both are heard. The power
  settings can move pi-B by at most about 10 dB (from auto, about 14 dBm, to the 4 dBm floor), and
  the B+ is already at full power. No power rule within the kit's range can balance these four
  boards while that gap stands.
* **The lever is the B+'s antenna path:** its orientation, what is next to it, or the board.
* **Before any further run, the Pi 3 B's power path must read `0x0` under load.**

Nothing about the ratio was measured. W1j, W1k and W1n stand as the hardware ratio.

**Correction, 2026-12-06 about 16:25** (after commit `a0880ba1`): the scripts behind three figures above dropped RETRY preflights by looking for the word in `tune.csv`, which a RETRY's `tune.csv` does not contain. So W1v's RETRY preflight was kept. Without it: W1v's mean B+ gap is **22.2 dB** (was 22.0), and the W1v board means are pi-A −52.9, pi-B −46.4, Pi 3 −50.4, B+ −61.4 dBm (were −52.8 / −46.6 / −50.6 / −61.4). The values above are corrected; every range and conclusion is unchanged. The 55/56 count had already excluded it. RETRY is now read from `step.log`.
