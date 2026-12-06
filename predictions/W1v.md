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
