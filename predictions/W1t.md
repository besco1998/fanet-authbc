# W1t — W1j repeated on four Raspberry Pis: the Pi 3 B+ as node 4, the TP-Link back to sniffing

*Registered 2026-12-06, before any W1t preflight. Main open item W1.
* **Mohamed (2026-12-06):** "four stations at 2.4 GHz with the sniffer", then, of the options put to
  him, "Repeat W1j on 4 Pis".
* **What changes from W1j:**
  * node 4 is a Raspberry Pi 3 Model B+ (`pi-d`), not the USB TP-Link on Blue 2;
  * the TP-Link sniffs from the square's centre, as in C2 and V1b.
* **Why.** W1j, W1k and W1n measured the AUTHBC / per-record capacity ratio with the TP-Link as the
  fourth station (3.280, 3.272, 3.297). W1t asks whether it holds on four Pi stations. It also
  gives a first reading of chip against host: the B+ runs the Pi 4s' radio chip and firmware on a
  Pi 3-class processor.

Code, plan and kit at this commit:
* **New:**
  * `analysis/dsss_w1t.py` (sha256 `4a599f2cae53…`);
  * `tests/test_w1t.py`, 29 tests;
  * `experiments/channel24/plan_w1t.txt` (`138831ee44ee…`): `plan_w1h.txt`'s 52 windows
    (`e1c02ea05072…`) verbatim, under `# nodes: 1,2,3,4`, the start powers on the first window;
  * `experiments/channel24/plan_w1t_tune.txt` (`0a099c998979…`): R1–R4, then G31 four times.
  * Both parse with `DRY=1 run_window_plan2.sh`: 52 windows in 1 680 s and 8 windows in 360 s,
    each with the kit's 120 s start margin.
* **Reused, registered, unchanged:**
  * W1f's predictions and reducer (`dsss_w1f.registered`, `dsss_w1f.window_rows`);
  * W1g's per-sender loss, balance rule and crossing estimator;
  * W1i's power notation;
  * W1m's 1 dB grid, 1.25× target and six-step limit;
  * the preflight's sender-limited rule (0.98 of the offered rate) and link rule (97 %),
    `hw_preflight.py`.
* **The kit** `hw/channel/` is unchanged since `f2dad521` (`run_window_plan2.sh` `7eb6cb4a6c55…`,
  `run_sniffer2.sh` `c48da9875006…`).

**Two deviations from the approved plan, stated here:**
* `pis_preflight.py` is not given a `--nodes` option. `dsss_w1t.preflight` carries the four-Pi
  preflight instead, so the three-Pi tool stays as it was.
* The plan asked Mohamed to state the corner layout before registration. It was not stated (see
  Setup). Nothing scored depends on it.

**The predictions are W1f's, unchanged.** They come from the event simulation (the own-queue DCF
simulation with four identical standard stations, `oq.run(4, …)`), not from the closed form.
Nothing in them belongs to a particular radio. F144 found that this simulation has no capture and
counts 11–45 % too few collisions; its fixes wait on Mohamed and are not applied here.*

## Setup

* **The square**, set by Mohamed on 2026-12-05: "the 4 rpi boards in a 1 m square with the bbb
  with tblink in the middle of this square".
* **Not stated before this registration:** which board is on which corner, the heights, the
  antennas' orientation. None of them enters a prediction or a rule.
  * **The radio geometry is recorded by the run itself.** In each rate check Rk only node k sends,
    so every other node's firmware RSSI in that window is node k's signal at that receiver: a 4×4
    matrix from R1–R4, before and after.
  * The kit's per-peer readings are not used for this. In V1b's logs they equal the zero-address
    reading (the firmware's last frame), so they are not per peer in ad-hoc mode.
  * A photo, if Mohamed sends one, is added below the line as a record.
* **The boards** (read only, 05:26, 2026-12-06):

  | node | board | radio | booted | kernel |
  |---|---|---|---|---|
  | 1 | pi-A, Pi 4 | BCM4345/6 | 2026-11-30 10:30 | 6.12.109 |
  | 2 | pi-B, Pi 4 | BCM4345/6 | 2026-11-30 10:30 | 6.12.93 |
  | 3 | Pi 3 Model B | BCM43430/1 | 2026-12-06 02:56 | 6.12.109 |
  | 4 | Pi 3 Model B+ (`pi-d`) | BCM4345/6 | 2026-12-05 23:50 | 6.12.119 |

  * The B+'s firmware is the Pi 4s', byte for byte: 7.45.265, FWID `01-b677b91b`, the same `.bin`,
    `.txt` and `clm_blob`.
  * All four run Raspberry Pi OS Bookworm with NetworkManager and country EG; every one read
    `throttled=0x0`, NTP synchronized, no job running.
  * Node 4 passed the kit's own checks by hand: passwordless `sudo`, `/usr/sbin/iw`,
    `frameburst.sh get` → 1 (the driver's default; the kit sets 0 and reads it back),
    `rssi.sh any` → −75 dBm to the LAN router (pi-A −48 dBm), the `iw info` power line at `auto`.
* **Power supplies.** After the adapter swaps of 2026-12-05/06 every Pi reads `0x0`. Blue 2 is on
  the weakest adapter; it is not a station, and its capture drops are reported.
* **The sniffer:** Blue 2's TP-Link with the TSF build of `8188eu` (srcversion `491D54E9…`, S0's),
  Blue 2 booted 2026-12-05 22:30.
  * Between captures `tplink0` is down, with no NetworkManager and no `wpa_supplicant`, so it
    sends nothing during the preflights.
* **The rest:**
  * channel 11, 802.11b at 1 Mb/s, frame burst 0;
  * Bluetooth as booted, as in every earlier session.
* **Launch order 2, 1, 3, 4:** pi-B, warm, creates the cell (F129). The Pi 3 B and the B+ have had
  no ad-hoc session since their boot.
* **No board is rebooted during W1t,** and the Pis are not touched between TUNED and the long run.
* **No ad-hoc window has been run in this square.**

## The tuning series (W1m's structure, every preflight read at 1.25×)

**Powers P** start at `1:600,2:auto,3:1100,4:auto`: W1j's for nodes 1–3, the B+ at `auto`.

1. **A tuning preflight at P.**
   * The plan: `dsss_w1t.py --tune-plan --powers P`.
   * It runs on the four Pis only, with no capture, as C2's and V1b's preflights did.
   * It is read by `dsss_w1t.py --step <dir> --powers P`, which applies seven checks:

     | check | what |
     |---|---|
     | 1 | each node's rate check in 1.9–2.6 ms and not sender-limited |
     | 3 | no throttle bit; every peer reached at join; frame burst 0 before and after; each power read back, then the kit's restore |
     | 4 | all eight windows complete |
     | 5 | no window under-voltage |
     | 6 | the four G31 windows usable, the senders' losses within **1.25×** |
     | 7 | alone in its rate check, each sender reaches every receiver ≥ 97 % |

   * **TUNED** (every check held): the long run starts at once at P.
   * **RETRY** (only sender-limited rate checks failed, checks 3–5 held): the same P once more.
     A RETRY is not a step. A second RETRY in a row is a NO-GO.
   * **ADJUST** (only check 6 failed): the rule gives the next P.
   * **STOP** (no knob can move), **NO-GO** (any check but 6 failed), or **no TUNED within six
     steps**: no session. The readings are reported.
2. **The rule:** W1m's (`dsss_w1m.next_powers`) without its TP-Link clause, since every node is a
   Pi.
   * Every node too strong (its loss below L_max / 1.25) goes down 1 dB, if above the 4 dBm floor.
   * The weakest sender, if held below `auto`, goes up 1 dB.
   * The grid: `auto`, then 14 → 4 dBm.
   * `tests/test_w1t.py` holds that it moves exactly as `dsss_w1m.next_powers` wherever node 4 is
     neither too strong nor the weakest.
3. **One long run at P,** with the TP-Link capturing for its whole length (`run_sniffer2.sh`,
   channel 11).
   * The plan: `dsss_w1t.py --plan --powers P`, that is W1h's 52 windows, about 26 minutes. At the
     start powers it is the tracked `plan_w1t.txt`. Its sha is quoted in the outcome.
   * **The gate, read after the run** (W1h's, on four Pis): the four G31 windows usable and within
     1.5×.
   * **GO:** the run is the session, scored once by `dsss_w1t.py --score <dir> --powers P`.
   * **ABORT:** void, and W1t ends.

One session only. Every preflight is reported in the order it ran; none is dropped and none is
repeated in place.

## Validity: the session is void if any of these fails (`dsss_w1t.score`)

* **V1:** the eight rate checks (R1–R4, before and after) in 1.9–2.6 ms, and the throttle
  read-back `0x0` in every window on every board.
* **V2:** b ≤ 1 %.
* **V3:** each Pi reached each of the three others at join, none `UNREACHABLE`.
* **V4:** frame burst reads 0 on all four, before and after the windows.
* **V5:** the session's own A31 spread within **1.5×**, not widened.
* **V6:** each node's power line reads its setting in P (a held power read back at that power),
  and the run ends with the kit's restore (`reverted OK`), which sets `auto`.
  * The restore does not read the power back. That last step is stated, not tested.

## Scored (W1f's bands, unchanged)

* **W1t-1:** the bracket (V1).
* **W1t-2:** the background (V2).
* **W1t-3:** AUTHBC's crossing **29.50**, within 26.55–32.45.
* **W1t-4:** per-record's crossing **8.93**, within 8.04–9.82.
* **W1t-5:** **the ratio 3.304**, within 2.974–3.635, and above 2.5.
* **W1t-6, repeatability:** the ratio within ±5 % of W1j's 3.280, that is 3.116–3.444 (W1m-6's and
  W1n-6's band).

## Reported, not scored

* **(a) The B+'s rate-check cycle.**
  * The mean of its two rate checks, against the Pi 4s' four and the Pi 3's two.
  * Nearer the Pi 4s points to the radio chip; nearer the Pi 3, to the host.
  * One board in one session: a pointer, not a finding.
* **(b) The sniffer census:** the frames captured from each Pi (10.0.0.1–4) and from anything
  else, the kernel's drop line, and the raw pcap's sha256 (gzipped after scoring). No collision or
  capture analysis here; that is a separate, later item.
* **(c) The RSSI matrix** from R1–R4, as in Setup.

## My expectations `[agent]`

* **The first preflight may be a RETRY,** perhaps one chance in three. The Pi 3 B and the B+ have
  had no ad-hoc session since boot (F129), but pi-B, warm, creates the cell.
* **The balance is the least sure part.**
  * The square is new, and the start powers were chosen in W1j's layout.
  * W1m failed to tune in six steps in a rebuilt square. W1n tuned in one step (1.218×), and
    the same setting had drifted to 1.619× 40 minutes later.
  * I expect the first balance reading outside 1.25×, and TUNED within six steps with about one
    chance in two.
* **V3 holds:** the B+ joins the cell like the Pi 4s.
* **The B+'s cycle nearer the Pi 4s,** with low confidence (about 60 %). Its access timing is the
  chip's firmware, but part of the Pi 3's longer cycle may be its host, which the B+ partly
  shares.
* **If a session runs:**
  * V5 is a coin toss more than a likelihood. W1j held it at 1.208×; W1n's two tuned-or-GO long
    runs gave 1.643× (void) and 1.495× (held by 0.005×); one setting has wandered 0.12–0.18×
    between readings (W1i, W1m). I put V5 holding at about one chance in two;
  * the crossings lie above the model's (capture, F127 and F144), near 30.5–31.1 and 9.3–9.4;
  * the ratio is within 3.25–3.35, inside W1t-6.
* **If the ratio moves outside 3.25–3.35,** the TP-Link's own access timing was part of the earlier
  results. That would be a finding, reported as one.

## Disclosure

* **Known before this registration:**
  * W1j (3.280), W1k (3.272), W1l, W1m (no session), W1n (s2 valid, 3.297; s1 void);
  * W1p–W1s, S0, C1, C2;
  * V1a, and V1b with HS1, diagnosed in F144.
* **Today's board checks** (above) were read only. No window has been run in this square.
* **The launch and collect tools hold credentials** and are not in the repo. Each is derived line
  by line from the tools used for W1p–V1b, with node 4 added. They do only what this file states.
* **No preflight or window of W1t has been run.**

---

## Outcome — added 2026-12-06, 07:40, after the series ended; nothing above this line was changed

**No session was run. The series ended in tuning: not TUNED in six steps, as registered.**
Nothing about the ratio was measured.

**Order.**
* Registered at `deb72cae` (05:53:09), tag `prereg-W1t`; CI green on it at 06:45:20.
* The series started at 06:46:32, and the first preflight's windows at 06:48:42. It ended at
  07:26:20.

**Every step failed on check 6 (balance) alone.** Held in all six:
* each Pi's rate check in band, none sender-limited, so no RETRY;
* every Pi reached the other three at join;
* frame burst 0 on all four, before and after;
* each power read back at its setting (`auto` reads back as 31 dBm), then the kit's restore;
* no throttle bit and no under-voltage in any window, all 48 windows complete;
* alone, each sender reached every receiver at ≥ 97 %. The closest call was the B+ at 0.970 in
  step 1; it read 0.991–0.994 after that.

All four boards reverted after every step (24 of 24 logs), and were idle at `0x0` on unchanged
boots afterwards.

| step | windows | pi-A / pi-B / Pi 3 / B+ (mBm) | G31 spread | pi-A | pi-B | Pi 3 | B+ | the rule's next move |
|---|---|---|---|---|---|---|---|---|
| 1 | 06:48:42–06:52:37 | 600 / auto / 1100 / auto | **3.109×** | 6.03 | 3.40 | 7.04 | 10.56 | pi-A, pi-B and the Pi 3 down |
| 2 | 06:55:17–06:59:13 | 500 / 1400 / 1000 / auto | 2.822× | 5.31 | 3.20 | 7.71 | 9.04 | pi-A and pi-B down |
| 3 | 07:01:52–07:05:48 | 400 / 1300 / 1000 / auto | 2.747× | 5.30 | 3.29 | 7.22 | 9.03 | pi-B and the Pi 3 down |
| 4 | 07:08:41–07:12:38 | 400 / 1200 / 900 / auto | 2.737× | 5.58 | 3.34 | 7.77 | 9.15 | pi-B down |
| 5 | 07:15:18–07:19:14 | 400 / 1100 / 900 / auto | 2.862× | 5.89 | 3.38 | 8.10 | 9.66 | pi-B down |
| 6 | 07:21:54–07:25:49 | 400 / 1000 / 900 / auto | 2.758× | 5.60 | 3.39 | 7.86 | 9.35 | (the sixth step: the series ends) |

* Losses are in % per sender over the four G31 windows.
* Times run from each step's START to its last window's end, from the boards' logs.
* Step 1's plan is the tracked `plan_w1t_tune.txt` (`0a099c998979…`); steps 2–6 carry their own
  powers.
* Files: `results/hw/channel24/w1t_2026-12-06/`. It holds the series log and, per step, the plan,
  the launch, collect and step logs, `tune.csv`, and `node1`–`node4`.
* **An independent script** (plain Python on the raw JSON, the formula of `crosscheck_w1g.py`)
  gives all six spreads and all 24 losses exactly.

**Against the expectations:**
* "The first preflight may be a RETRY, perhaps one chance in three": **no RETRY.** The Pi 3 B and
  the B+ ran at 1 Mb/s in their first ad-hoc session since boot, with pi-B (warm) creating the
  cell.
* "The first balance reading outside 1.25×": **held**, at 3.109×.
* "TUNED within six steps, about one chance in two": **it did not tune.**
* "V3 holds: the B+ joins the cell like the Pi 4s": **held** in all six steps.
* The rest was registered for the session, so it is not reached. The B+'s cycle (a) is reported
  below from the preflights' rate checks, which is not the registered reading.

**What the steps show** (reported, not scored):
* **The B+ was the weakest sender in every step, at full power (`auto`), at 9.0–10.6 %.** The
  rule has no knob to raise it; it could only bring the others down.
* **pi-B was the strongest sender in every step, at 3.20–3.40 %,** at every power from `auto`
  down to 10 dBm, with no trend against its power.
  * Its signal at pi-A fell from −49 to −55 dBm over the six steps, and at the B+ from −69 to −74.
  * At `auto` and at 14 dBm its signal at the three others was the same (−49 / −58 / −69 and
    −50 / −57 / −69 dBm). That suggests `auto` transmits at about 14 dBm here, although `iw`
    reports 31 dBm. One reading per step: a pointer, not a measurement of transmitted power.
* **The RSSI matrix** (R1–R4, step 1, at the start powers; receiver's firmware reading, dBm):

  | sender → | pi-A | pi-B | Pi 3 | B+ |
  |---|---|---|---|---|
  | pi-A (6 dBm) | — | −57 | −77 | −76 |
  | pi-B (auto) | −49 | — | −58 | −69 |
  | Pi 3 (11 dBm) | −70 | −61 | — | −85 |
  | B+ (auto) | −71 | −66 | −84 | — |

  **The weakest pair is the Pi 3 and the B+, at −81 to −90 dBm both ways in all six steps,**
  yet each reached the other at ≥ 99 % alone.
* **Each sender's loss at each receiver** (%, over the six steps):
  * pi-B: 2.7–3.9 at every receiver.
  * pi-A: 3.2–3.8 at pi-B; 6.1–7.2 at the Pi 3 and the B+.
  * The Pi 3: 5.5–6.0 at pi-B; 7.1–9.2 at pi-A and the B+.
  * The B+: 7.0–9.3 at pi-A; 9.5–10.4 at pi-B; 9.9–12.3 at the Pi 3.
* **The B+'s rate-check cycle** in the six preflights was 2 019.5–2 023.5 µs. The Pi 4s read
  2 022.0–2 062.4 µs and the Pi 3 2 221.7–2 243.7 µs. That is nearer the Pi 4s, as expected, but
  from preflights, not the registered session.

**A hypothesis, not tested here.**
* The Pi 3 and the B+ may decode each other's frames without always deferring to them. F141 found
  in simulation that a station whose links are weak is partly hidden: others start over its
  frames.
* If so, the two would collide more often with each other than carrier sense allows. Capture
  would then decide which survives at each receiver.
* The receiver pattern fits this:
  * pi-A hears the B+ about as strongly as the Pi 3 (from 1 dB below to 5 dB above, step by
    step). In all six steps the B+ lost less there than at pi-B (7.0–9.3 % against 9.5–10.4 %).
  * pi-B hears the Pi 3 2–5 dB above the B+. There the Pi 3 lost least (5.5–6.0 %) and the B+
    more.
* **The same pattern also follows from ordinary collisions with capture, so it does not separate
  the two.** What would separate them is the sniffer's start offsets for overlapping Pi 3 / B+
  frames: a start more than a slot plus the CCA reaction time into the other's frame means the
  starter did not sense it (F141's criterion). The preflights ran without the sniffer, so it is
  not measured.

**What it means.** In this square, power alone does not balance four Pis within 1.25×:
* the weakest sender is already at full power;
* the strongest does not respond to its own power over the grid;
* the spread stayed at 2.7–3.1× across six steps.

As in W1m, the lever left is physical: the layout, which is Mohamed's to set. Nothing about the
ratio was measured.
