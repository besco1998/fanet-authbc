# W1aa — the TP-Link as node 4 on the Pi 3 B+: a confirming preflight at the tuned powers, then W1j's session

*Registered 2026-12-07, about 22:45, before any W1aa preflight or window. Main open item W1.
* **What happened before.** W1t–W1z put four Raspberry Pis in the cell, the Pi 3 B+ as node 4 on its
  own radio. None tuned (best registered step 1.340×, W1z). After W1z, three more unregistered balance
  checks with the B+'s own radio read 1.488 / 1.569 / 1.970×. In every layout tried the B+ was the
  loudest sender at no receiver.
* **Mohamed's decision (2026-12-07 evening):** the TP-Link TL-WN722N, node 4's radio in W1j, W1k and
  W1n on BeagleBone Blue 2, becomes the B+'s radio. The community driver was built on the B+ for this
  purpose (LOGBOOK, 2026-12-07 evening). Three quick tuning steps followed, **unregistered**, reaching
  **1.178×** at P = `1:600,2:auto,3:900,4:auto` (`diagtp_2026-12-07_t3`).
* **Mohamed's instruction for this registration (verbatim):** "Make the 7-minute preflight a
  confirming read of the tuned powers. The repeat showed about ±0.08× noise, so 1.178× could read as
  high as about 1.26×. Register in advance that the run goes ahead if the preflight reads at or below
  the long run's 1.5× gate, and that its spread is reported either way. Then the borderline margin
  can't turn into a decision made after the fact. Score the capture-rule miss on steps 2 and 3 before
  registering, so the registration states its final status."
* **What W1aa asks:** the AUTHBC / per-record capacity ratio on four radios, W1j's question, in a
  new setup: three Pis and the TP-Link on the B+, on the couch layout.

Code, plans and kit at this commit:
* `analysis/dsss_w1aa.py` (sha256 `6d1c15779c86…`), tested by `tests/test_w1aa.py`.
  * Its known answers reproduce W1n s2's crossings 31.108 / 9.434, ratio 3.2973, background 0.004356
    and V5 1.495. They also reproduce the four rounds' preflight verdicts and the capture pair below.
* `experiments/channel24/plan_w1aa_preflight.txt`
  (`0fe13254e0983730b0f16bf3833c885b8916a16ebc569a8acbfea01affa0fa10`): W1t's tuning windows at P.
* `experiments/channel24/plan_w1aa.txt`
  (`f879dc8f2c070a1da082f9a98d6931f2396c625b98e0d2373266bf4c1c980d39`): W1h's 52 windows verbatim,
  P on the first.
  * `tests/test_w1aa.py` holds both files equal to what the module generates at P.
* The Pis' kit `hw/channel/run_window_plan2.sh`, unchanged since `a1541a05`. Node 4's runner is
  `hw/channel/run_window_plan_tplink_pi.sh` (`77b43454`): Blue 2's runner line for line, but for the
  host.

**The predictions are W1f's, unchanged** (`oq.run(4, …)`, four identical standard-DCF stations, no
capture: F144). Nothing in them belongs to a particular radio.*

## Setup

* **Node 4 is the TP-Link TL-WN722N (RTL8188EUS) on the Pi 3 B+.**
  * Driver: aircrack-ng/rtl8188eus `af3bf004`, the one approved for Blue 2 (F124–F125). It is built
    on the B+ (kernel 6.12.119) with Mohamed's approved three-line signature patch to
    `set_monitor_channel`, a monitor-mode callback node 4 does not use.
  * `rate_ctl` fixes every frame, broadcasts included, at 1 Mb/s (F125). It is read at every join.
  * The TP-Link's transmit power is never set; its runner has no power step. In the plan's notation
    node 4 is `auto`.
  * The B+'s own radio carries the LAN only, as Blue 2's did.
* **The layout is the one of the four tuning rounds, untouched since the first** (p1, windows from
  20:22:34). The square on the couch, the boards about 45 cm above the floor, is W1v–W1z's base.
  Positions were not measured; the links at t3 (below) describe it.
* **Boards, read at about 22:40 (read-only):**

  | board | boot | up since | `get_throttled` |
  |---|---|---|---|
  | pi-A | `898acebf` | 2026-12-06 14:57 | `0x0` |
  | pi-B | `2f98c26c` | 2026-12-07 11:25 | `0x0` |
  | Pi 3 B | `bcf298c2` | 2026-12-07 16:03 | `0x0` |
  | Pi 3 B+ | `9aca5c12` | 2026-12-07 20:19 | `0x0` |

  The Pi 3 B is on its third original cable, as in W1z. It held `0x0` in all 32 windows of the four
  rounds. The B+ was rebooted by Mohamed at 20:19 to clear a sticky soft-temperature bit from the
  driver's first build.
* **F129:** every Pi has run sessions since its boot, so a RETRY is not expected.
* **No sniffer.** Blue 2 is off the network and the TP-Link is node 4. Nothing scored, and no
  validity check, uses a sniffer.
* **Everything else as in W1t:**
  * channel 11, 802.11b at 1 Mb/s, frame burst 0 on the Pis;
  * launch order 2, 1, 3, 4;
  * no board rebooted during W1aa;
  * no board touched from this registration to the end of the long run. A move would make a new
    layout.

**The links at round t3** (mid-way through each sender's rate check, the receiver's zero-address
reading, dBm, at P). The TP-Link's own readings of the Pis did not change in 8 windows and are not
used. It has no zero-address reading.

| from \ to | pi-A | pi-B | Pi 3 |
|---|---|---|---|
| pi-A (6 dBm) | — | −50 | −55 |
| pi-B (auto) | −42 | — | −60 |
| Pi 3 (9 dBm) | −55 | −68 | — |
| TP-Link | −52 | −57 | −51 |

## Rules

* **One confirming preflight at P,** with `plan_w1aa_preflight.txt`: four rate checks, then four G31
  windows. It is read by `dsss_w1aa.py --preflight`, with the preflight's check numbers:
  1. each Pi's rate check in W1d's band and not sender-limited;
  2. the TP-Link's rate check in band;
  3. the setup: no throttle bit on any of the four boards in any window; node 4 in the Pis' cell at
     join, 1 Mb/s fixed; each Pi reaching the other two at join; frame burst 0 on the Pis; each
     Pi's power read back at P, then the restore;
  4. every window complete; node 4's rules in every window (W1f: one boot, the Pis' cell, 1 Mb/s
     fixed); four G31 windows usable;
  5. no window under-voltage;
  6. **the G31 spread against 1.5×, the long run's own gate, inclusive;**
  7. alone in its rate check, each sender reaching every receiver at ≥ 97 %.
* **The verdict, registered here (Mohamed's rule):**
  * **GO** if every check holds and **the spread is ≤ 1.5×**;
  * **ABORT** if every check holds but the spread is > 1.5×;
  * **NO-GO** on any other failure;
  * **RETRY** if every Pi that failed check 1 was sender-limited (F129) and checks 2–5 held, the
    registered preflight's rule (`hw_preflight.check`). It repeats P once; a second RETRY is NO-GO.
* **The spread is reported whatever the verdict.**
* **No re-tuning.** The preflight confirms P and moves nothing. Anything but GO means no session from
  this registration.
* **On GO, the long run starts at once:** `plan_w1aa.txt`, W1h's 52 windows, about 30 minutes, at P.
* **Then W1t's gate,** read once: the long run's four G31 windows usable and within 1.5×. **GO** is
  scored once; **ABORT** means void.

## Validity

The session is valid only if all of these hold. They are the rows of `dsss_w1aa.score`.
* **The bracket:** the eight rate checks, R1–R4 before and after, in W1d's band (1 900–2 600 µs),
  with no under-voltage and node 4's rules held.
* **The background** of the controls ≤ 1 %.
* **No throttle bit** on any board in any window.
* **One cell:** each Pi reached the other two at join, and node 4 joined the Pis' cell (not its own
  BSSID) and reached all three, at 1 Mb/s fixed.
* **Frame burst 0** before and after on each Pi.
* **Each Pi's power** read back at P, then the restore.
* **V5: the A31 spread ≤ 1.5×.**

Node 4's per-window rules (W1f) decide which windows are usable, as in W1n.

## Scored

* **W1aa-1:** the bracket.
* **W1aa-2:** the background.
* **W1aa-3:** AUTHBC's crossing **29.50**, within 26.55–32.45.
* **W1aa-4:** per-record's crossing **8.93**, within 8.04–9.82.
* **W1aa-5:** **the ratio 3.304**, within 2.974–3.635, and above 2.5.
* **W1aa-6, repeatability:** the ratio within ±5 % of W1j's 3.280, that is 3.116–3.444.

One session only.

## Registered readings

* **(a) The preflight's spread,** against t3's 1.178×. The repeat at one setting read 1.425 and 1.345×
  (about ±0.08×), so no band is registered. It is reported whatever the verdict.
* **(b) The capture pair at pi-B: the TP-Link against the Pi 3.**
  * **Its status before this registration, final** (W1x's ≥ 4 dB rule, receivers limited to the three
    Pis because node 4 has no zero-address reading): **25 of 29 pairs held over the four rounds.
    All four misses are this one pair.** At pi-B the TP-Link was louder than the Pi 3 by 4 / 7 / 8 /
    11 dB, yet lost more: 9.33 / 9.40 / 9.32 / 8.90 % against 6.25 / 6.87 / 7.14 / 7.17 %
    (p1 / s2 / t2 / t3).
  * Every other pair held (25 of 25, 15 of them with the TP-Link). **The cause is not known.**
  * **Reading:** each sender's signal at pi-B is the mean of pi-B's zero-address readings mid-way
    through that sender's rate checks (one each in the preflight, two in the session). Its loss at
    pi-B is averaged over the G31 windows.
  * **Prediction: a miss again,** in the preflight and, if run, in the session. Reported, never
    scored, voids nothing.
* **(c) The TP-Link's rate checks within 1 960–1 980 µs** (tonight 1 961.5–1 962.6; on Blue 2 in W1m
  1 962.9–1 977.5). Reported.
* **(d) The preflight's link matrix, each sender's loss, and its loss at each receiver,** from an
  independent recount of the raw files.

## My expectations `[agent]`

* **Preflight GO,** about 85 %. The spread should read 1.1–1.35×, and the rest is risk: a board's power
  or a lock-up.
* **The gate GO,** about 65 %.
* **The ratio inside 2.974–3.635,** about 85 % if the session is valid, near W1j's 3.280, W1k's 3.272
  and W1n's 3.297.
* **(b) a miss again,** about 80 %.

## Disclosure

* **Known before this registration:** W1t–W1z in full, and this evening's unregistered work
  (LOGBOOK, 2026-12-07 evening; DECISIONS, 2026-12-07):
  * checks h, i, j with the B+'s own radio (`diagbal_2026-12-07h`, `i`, `j`);
  * the four rounds with the TP-Link (`diagtp_2026-12-07/`):

    | round | P (Pi 3) | pi-A | pi-B | Pi 3 | TP-Link | spread | read then |
    |---|---|---|---|---|---|---|---|
    | p1 | 11 dBm | 7.08 | 7.68 | 5.39 | 6.72 | 1.425× | ADJUST (at 1.25×) |
    | s2 | asked 10, ran 11 | 6.90 | 7.61 | 5.65 | 6.79 | 1.345× | NO-GO (V6) |
    | t2 | 10 dBm | 7.22 | 7.98 | 6.27 | 6.65 | 1.273× | ADJUST |
    | t3 | 9 dBm | 6.89 | 7.42 | 6.75 | 6.30 | **1.178×** | TUNED |

  * Under W1aa's rule, p1, t2 and t3 read GO and s2 NO-GO (`tests/test_w1aa.py`).
* **P was chosen after seeing these rounds.** That selects the setting for balance, which is what the
  gate needs; it selects nothing that is scored.
* **s2 was my bug.** The series wrapper launched the same plan at every step, so the Pi 3 stayed at
  11 dBm. The reader's V6 caught it. Each step's plan is now generated, and a guard refuses a plan
  without the step's powers. The same plan generator writes `plan_w1aa_preflight.txt`.
* **A correction already given to Mohamed:** I first said the pair's two signals were read by
  different methods. They were not; every signal is the receiver's zero-address reading.
* **No long-run window has been run with the TP-Link on the B+,** and no W1aa preflight.
* **The run script** (private, `~/.authbc_hw_tools/run_w1aa.sh`) is the TP-Link tuning wrapper with
  the plan from `dsss_w1aa.py`, the verdict from `--preflight`, and on GO the long run with
  `launch_w1t_tp.sh`. It holds no credentials; the tools it calls do, and those are not in the repo.

---

## Outcome — added 2026-12-08, about 00:30, after the long run was scored once; nothing above this line was changed

**No valid session: the gate read ABORT at 1.763×** (rule ≤ 1.5×), so the session is void, as
registered. V5 failed too (A31 1.710×). Every other validity check held:
* the eight rate checks in band;
* background 0.072 %;
* no throttle bit on any board in any window;
* one cell, frame burst 0, every power read back.

W1aa-1 to W1aa-6 are not scored.

* **The confirming preflight (windows 23:30:14–23:34:14): GO at 1.120×,** all 23 checks held.
  * Reading (a): 1.120× against t3's 1.178×.
  * Losses: pi-A 7.07, pi-B 7.48, Pi 3 6.80, TP-Link 6.68 %.
* **The long run (23:36:50–00:02:50):** all 52 windows on all four boards, collected 4/4, no RETRY.
  * Its four G31 windows are the preflight's windows: the same positions (4–7) and the same seeded
    send schedules on every board.
  * They read pi-A 7.27, pi-B 5.31, Pi 3 7.03, TP-Link 4.12 %: **1.763×**.
* **Reported, not scored** (a void session, as W1h): crossings 30.341 (CI 30.27–30.48) and 9.251
  (9.18–9.29), ratio 3.2797. These are not a result. They are stated so that nothing is hidden.
* **(b) The capture pair at pi-B:**
  * **missed in the preflight:** the TP-Link 13 dB louder, losing 9.55 % against 7.33 %;
  * **held in the session:** 12 dB louder, losing 5.85 % against 7.52 %.
  * The prediction "a miss again" held in the preflight and failed in the session.
* **(c) The TP-Link's rate checks:** 1 963.8 µs (preflight), then 1 962.3 and 1 962.7 µs (session).
  Held.
* **(d) Each sender's loss at each receiver, G31** (preflight → session; the receiver's signal in dBm,
  unchanged within 1 dB):

  | sender | at pi-A | at pi-B | at Pi 3 | at TP-Link |
  |---|---|---|---|---|
  | pi-A | — | 3.37 → 3.62 (−50) | 7.65 → 8.11 (−56) | 10.20 → 10.08 |
  | pi-B | 3.39 → 3.44 (−41) | — | **10.81 → 7.60** (−60) | **8.24 → 4.88** |
  | Pi 3 | 6.99 → 7.27 (−55) | 7.33 → 7.52 (−69) | — | 6.09 → 6.30 |
  | TP-Link | **9.26 → 5.78** (−52) | **9.55 → 5.85** (−56) | 1.22 → 0.74 (−50) | — |

**What changed between the preflight and the session** (read after the fact, not registered):
* **Not the links.** Every signal the Pis read moved by at most 1 dB.
* **Not the random draws.** Both kits seed each window by node and window index, so the two sets of
  G31 windows sent identical schedules.
* **The change is confined to the TP-Link–pi-B pair** (bold above). Each of those four losses
  happens when the TP-Link and pi-B transmit at once:
  * at pi-A the louder pi-B wins;
  * at the Pi 3 the louder TP-Link wins;
  * a sender cannot receive while it sends.

  In the session the two overlapped less.
* **A session-level state.** The two sessions are each consistent across their four G31 windows, and
  different from each other. The session's A31, twelve minutes later, agrees (1.710×).
* **The long run is the odd one out.** Over the 20 G31 windows of tonight's five short sessions (p1,
  s2, t2, t3, the preflight):
  * the TP-Link lost 7.82–10.29 % per window at pi-A, against 5.20–6.11 % in the session's four;
  * pi-B lost 9.93–11.56 % at the Pi 3, against 6.11–8.76 %.

  The ranges do not overlap.
* **The cause is not known.** Every session is a fresh join (a new BSSID, the TP-Link's driver
  reloaded). That is a candidate, untested.
* **My ±0.08× noise estimate was wrong.** It came from one pair of sessions (p1, s2). At P, three
  sessions read 1.178, 1.120 and 1.763×. Mohamed's rule rested on that estimate. The rule worked as
  registered (the gate decided, not the preflight), but the preflight's margin did not carry over to
  the session.
* **Window 43 (P9.75):**
  * The TP-Link received none of pi-B's first 1 092 frames (about 7.5 s), while it received pi-A and
    the Pi 3 from the first frame. pi-A and the Pi 3 received pi-B normally.
  * The window passed the usable rule. P9.75 lies past the per-record crossing, so neither the
    crossing nor the gate is affected.
  * It is a receive gap for one peer; the cause is not known.

**Expectations against outcome:** preflight GO (85 %): yes. Gate GO (65 %): no. (b) a miss again
(80 %): yes in the preflight, no in the session.

**Checks on these numbers:**
* The scorer was read once.
* An independent recount from the raw JSON, with no repo code, gives the same values:
  * gate 1.7627 and A31 1.7097;
  * the background and all eight capacity points;
  * the crossings and the ratio;
  * the capture pair and the rate-check cycles.

  It was first checked against W1n s2's known answers, all identical.
* The scorer re-run gives identical rows.

**Data:** `results/hw/channel24/w1aa_2026-12-07/` (the series log, `pre1`, `run`),
`results/hw/channel24/w1aa_2026-12-07_run_windows.csv`, `results/raw/w1aa_w1aa_2026-12-07_run.csv`.

**Next is Mohamed's.**

## Seen after — the desk study, 2026-12-08 (not a result of this registration)

The TP-Link–pi-B difference was traced at the desk (F148, `analysis/hw_overlap.py`). At pi-B's
immediate re-sends, the waiting TP-Link started in the same slot in 75–85 % of cases in the five
short sessions, and in 19 % in the run. The state held for the whole run. Nothing above is changed
by it.
