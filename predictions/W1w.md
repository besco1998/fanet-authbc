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
