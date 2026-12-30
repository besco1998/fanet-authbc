# Logbook — what was done, what was tried, what was found, in order

*Purpose: the one place that records **method and trial**, not just outcome. The findings register
(`audits/model_provenance.md`) says what is true; the decision log (`DECISIONS.md`) says what was
chosen; this says **how we got there, including the paths that failed**. A wrong turn that is not
written down gets taken twice.*

**How to use it.** Newest first. Each entry: what we were doing → what we tried → what happened →
where the durable record lives. If you want the conclusion only, follow the pointer.

**Index of every document** → [`docs/README.md`](README.md).

---

# 2026-12-30 — the frame protocol proven in one Tamarin model (A6b)

**Asked by Mohamed**, with the cause and the fix from an exploration on another machine. Branch
`tamarin-one-model`, in its own worktree.

* **Before the run:** the table of partial deconstructions was reproduced here (9, 9, none, none, 18).
  The new model has none left. Registered as `d74c728`.
* **The run:** 43 lemma runs in under two minutes, four at a time, 6 GB cap; the whole file in 20.5 s
  and 53 s; the broken models in about a minute. Every verdict as registered (F153).
* **The wrong turn it corrects:** on 2026-10-20 the search was read as a matter of memory and helper
  lemmas, and the clock and the chain were put into separate models. `--precompute-only` reports the
  cause in seconds. **Look at the partial deconstructions first.**
* **A trap, seen in the exploration:** Tamarin assumes `[reuse]` lemmas. In a broken model a false
  helper "verifies" the property. Two of the broken models are therefore run without the helpers.

# 2026-12-20 — the model's corrections applied to paper and thesis; U-W1 and U-T1 registered, run and held

**WHAT.** Mohamed: "apply the patch and run the two ns-3 checks". The patch came from a review of the
whole project on 17 December and a plan of fixes on 19 December.

**The two checks** (registered and tagged at `6066b63b` before any run; 3 580 ns-3 runs in 23.5 min at
12 at a time, under a memory cap; scored once; recomputed by a script that shares no code):
* **U-W1 held** (F151): the loss expression's three parts, sorted by who had waited, 17 of 18 at
  802.11a and 16 of 18 at 802.11b, the least that counts. I had expected 802.11b to fail.
* **U-T1 held, all eight statements** (F152): with strict timers the ratio at 802.11b is 3.06, not 3.19.
  F61's general wording ("the source does not matter") is limited to 802.11a, where it was tested.

**What the paper and the thesis now say differently** (no capacity moved):
* Eq. (6) is printed by who had waited, with (1 + a) derived; Eq. (7) has its source (Norros *et al.*
  1991, Eq. (3.4)) and a check on the quantity it scales; the few-station form is printed and no
  longer called exact.
* The three-radio test names the form it tested (43–46 % below); Eqs. (6)–(7) were 21–27 % below and
  ns-3 35–39 %.
* Four boards are said not to be N stations: the measured 3.28 corresponds to 3.16–3.20 for N stations.
* The sweep below the crossing is read by its intervals: nine points of 13 wholly below the model, on the
  line 0.69 L + 0.18 %. The capture reading is after the fact and says so.
* The 10 Hz row of the decision table says "per record", with the stricter age convention in its note.
* New code: `analysis/model_checks.py` (the counts behind Eq. (7) and the four-board emulation), 56 new
  macros, no typed result.

**What the checks caught, each a plausible wrong sentence of mine:**
* **"Each part holds by itself"** was drafted from 802.11a traces alone. The stored 802.11b traces, read
  on 20 December, gave 11 of 24. They are disclosed in the registration and in the paper.
* **"A receiver keeps one of two colliding frames about half the time."** The measured share is per
  frame: the third radio receives *one of the two* nearly always, so each survives there half the time.
  The slope of 0.67 was right; the sentence was not.
* **Two numbers rounded twice:** 0.19 % for 0.18 %, and 3.21 for 3.20. Generating them from the files
  found both.
* A test of mine assumed that Eq. (7) misses the *backlog* for two senders. It does not. What it misses
  with three to five stations is the number of frames *met* (16–44 % too high), which is the paper's
  stated limit, and that is what the test now checks.
* The 11 December report reads the live registration index, so any new registration broke it. It now
  reads the index as of its own date.
* **The gate itself:** running the test files in parallel exposed two tests that slept a fixed time
  before sending UDP frames to a receiver still starting (0 of 3 frames). Reproduced by starting the
  receiver 1.5 s late; both now wait for its port to open (`tests/udp_port.py`), and the loopback test
  listens for 10 s instead of 3. The frozen gate peaked at 5.0 GB and was killed under a 4.5 GB cap,
  which a waiter that only waited had reported as finished.

**Open for Mohamed:** appendix B's rows for UW1 and UT1 (held by name in `NOT_YET_IN_THE_THESIS`).

# 2026-12-11 — final results written up; the paper simplified to about 25 pages; the thesis brought up to date

**WHAT.** Mohamed: "document the final results for now, produce the graphs and start editing and
simplifying the paper". His answers: main text about 25 pp, a new final-results report, the thesis
in this round too. Plan approved the same day (four stages, each gated, committed and pushed).
* **Stage 1, figures:** `analysis/figures_hardware.py` (new) draws the four-radio and three-radio
  hardware figures from the score files; it and `figures_simplified.py` are now in the frozen gate.
* **Stage 2, report:** `docs/reports/2026-12-11_final_results/` (15 pp), every number generated by
  `analysis/final_results_numbers.py`, which also writes the attempts table and the table of all
  93 registrations.
* **Stage 3, paper:** the main text runs p. 2 to p. 27 (Appendix A started on p. 30); nothing
  deleted, every removed paragraph moved to an appendix; five hardware sessions, HS2, V1a and F144
  in Results III. `paper/CHANGES_2026-12-11.md` lists every move.
* **Stage 4, thesis:** ch. 8 gains the completed closed form and its tests; ch. 9 the hardware from
  W1l to HS2 with both figures; appendix B a fourth table of the fifty tagged registrations of
  8 November – 10 December; `NOT_YET_IN_THE_THESIS` is empty. 170 pp.

**Failure Report (gate of 14:18):** `test_a_sender_and_a_receiver_on_the_loopback` failed with one
frame sent in a 1 s run at 100 frames/s. Root cause: the loaded host did not schedule the sender for
about a second, and the sender correctly stops at its deadline (monotonic clock). The rate is now
checked on a clock the test owns (stricter: exactly 100 sends at their drawn instants); the
loopback test keeps only what its name says. Details in the Stage 1+2 commit.

**What the checks caught (each a plausible wrong sentence):**
* The paper set this model's *mean* absolute error against HVS's *median*: both are now means
  (2.0 % against 9.1 %).
* My report and paper drafts called T70 "the Pi 4s' start timing". It gives the adapter the Pi 4s'
  slot and window but a shorter wait after another station's frame (a 70 µs target,
  `predictions/W1ab.md`), where the Pi 4s wait about 94 µs (C2).
* The report said each receiver's losses follow the signal order. W1w weakened that out of sample
  (19/24, misses at 1–3 dB); only the ≥ 4 dB rule held in every registered case (139/139).
* The ladder figure's labels did not say which bar has delta records.
* A records gap: W1o was never run (its index row said "running"); S0b has no outcome anywhere;
  the tags `prereg-UCMP` and `prereg-UMIX` were never created.
* Two paper tests caught my rewording of two pinned citation sentences while moving them; the
  original wording is restored.

**Open for Mohamed:** the UCMP/UMIX tags; S0b's outcome; F-numbers for W1ad and HS2; the wording of
appendix B's new rows.

# 2026-12-10 — HS2 ran: HS2-2 held, 13 of 13; the four-radio curve below the crossing

**WHAT.** HS2 started at 09:20:25, at once after W1ad's valid session and at its powers, with no
preflight. The chain ended at 10:10:56.
* **HS2-L** (09:22–09:43): gate **GO 1.347×**, valid, no departure. Both scored points held: A16
  0.999× the model, P5 0.896×.
* **HS2-M** (09:46–10:10): gate **GO 1.299×**, valid, no departure. All seven scored points held:
  0.73–0.96×.
* **The summary:** with W1ad's A29, A30, P9 and P9.25 (0.70–0.75×), **HS2-2 holds at 13 of 13.**

**What it shows.** The four-radio hardware follows the model within W1f-3's band at every scored
point, from u 0.45 to the crossing. The ratio measured/model falls with load: about 0.9–1.0 at u
0.45–0.57 and 0.70–0.75 at the crossing.
* A fit made after the fact, 1.209 − 0.526·u, is steeper than the registered trend
  (0.967 − 0.261·u). The two agree at the crossing.
* So the model is close at light load, and the hardware loses progressively less as collisions
  become frequent. That is consistent with capture (F132), which this run does not test.
* At the four unscored low points the ratio is 0.83–1.34×. A13's 1.34× may be a low-load excess like
  W1e's three-radio one, but the intervals there are wide.

**Where my expectations missed** (stated before each score):
* A16 at 0.999 against my 0.84;
* P6 above my 0.8–0.95 range, and A28 below it.

All were inside the registered bands. HS2-2 was registered as unable to separate 0.7× from 1.0×,
and the measured ratios span exactly that range.

**Checks.**
* An independent recount from the raw files matched every point and background.
* Re-scores of both runs and a re-run of the summary were byte-identical.
* **Two slips in my first Outcome draft, fixed before the commit:**
  * A16's u was rounded to three digits from the CSV's four-digit 0.4785. The Outcome now shows the
    CSV's digits.
  * "pi-B most at 11 of 13" counted HS2's 13 points, not the 13 scored ones. It is now stated, with
    P4 and P5's exceptions.

**Durable record:** `predictions/HS2.md` (Outcome), `results/hw/channel24/hs2_2026-12-10/`, the
windows, run and summary CSVs.

**Fig. 5 (the plan's Stage S).** `docs/reports/2026-12-04_model_and_results/` was copied from
`claude/project-thread-voac32` (`449891ff9`) in its own commit.
* **Before changing it:** the unchanged script, run here, reproduced every number the document
  prints.
* **The update:**
  * the diamonds are now the five valid sessions;
  * HS2's runs are drawn as their own markers, with a thin line that joins hardware points only;
  * open circles mark the registered four-board prediction at HS2's points;
  * the 802.11b panels extend down to P3 and A10.
* **Each HS2 point is plotted the way the diamonds are,** as delivered / (1 − b). The script
  asserts that its b matches each run's scored background.
* **Two errors in the 2026-12-04 text, found while updating it:**
  * the board mapping was written N/4; the sessions ran (N − 1)/3, per `dsss_w1f.board_rate`;
  * "one further session failed its balance condition" was two (W1h, and W1n's first).

  Both are corrected with dated notes, and Mohamed is told.
* **What was not updated:** C2 and V1b are still "pending" in that document, which says so in its
  header.
* **The script fails this repository's pre-commit lint as written on `voac32`.** It was left out of
  the verbatim-copy commit and restyled, rather than committed with the hook skipped. Its numbers
  are identical, and its PNG is byte-identical to the unrestyled update's.

---

# 2026-12-10 — W1ad ran: a VALID session at run 1, ratio 3.2885; W1ac's result repeats out of sample

**WHAT.** Mohamed: "I approve and start now". Read just before the tag, the four Pis were on
W1ac's boots, `0x0`, with no runner active. `prereg-W1ad` and `prereg-HS2` were tagged at
`ff2fc358`. The chain started at 08:44:11 and ended at 09:20:04.
* **The tuning:** step 1, the preflight, read **TUNED at 1.237×** at P₀. Every check held, and
  there was no departure.
* **The long run** (windows 08:53:00–09:19:00): gate **GO at 1.313×**, node 4 in the Pis' cell in
  all 52 windows, every validity row held (V5 1.334×, background 0.0947 %, T70 52/52).
* **Scored once:** AUTHBC **30.601** (29.50 predicted), per-record **9.306** (8.93), **ratio 3.2885**
  (3.304; W1ac 3.2806, +0.24 %). All six rows held.
* The pooled ratio over the five valid four-radio sessions is **3.2836** (SD 0.0097).

**What it settles.** W1ac's ratio was measured after two choices made post hoc: node 4's timing T70
and the start powers. With both fixed in advance, the ratio is back within 0.24 %. The first step
tuned and the first run was the session, so the selection was the smallest it can be in this
protocol.

**Checks.**
* Expected values were stated before the score, and every value landed inside them except the
  gate (1.313× against 1.2–1.3×).
* An independent recount from the raw files matched to six digits.
* **My recount first used 1 − (loss − b),** which differed by 3.5e-5. The scorer's
  delivered / (1 − b) is W1f's registered form, and it matched.
* A re-score was byte-identical.
* Two claims in my first Outcome draft were wrong and were corrected before the commit:
  * "both crossings 4–5 % above": they are +3.7 % and +4.2 %; across the valid sessions the range
    is 3–6 %;
  * "two T70 runs": there are three, and W1ab's departed.

**Durable record:** `predictions/W1ad.md` (Outcome), `results/hw/channel24/w1ad_2026-12-10/`, the
two CSVs. HS2 started at once at the session's powers (09:20:25).

---

# 2026-12-10 — W1ad and HS2 drafted: W1ac repeated with its settings fixed, and the four-radio curve below the crossing

**WHAT.** Mohamed's plan (`docs/revision/2026-12-09_W1ad_HS2_plan.md`, copied unchanged from branch
`claude/project-thread-2x5te0`) asks for two registered measurements at W1ac's setup:
* **W1ad:** W1ac again, with T70 and P₀ = `1:800,2:auto,3:auto,4:auto` fixed before any window.
  W1ad-6 asks for W1ac's ratio within ±5 %: 3.117–3.445.
* **HS2:** the four-radio curve below the crossing, under W1f's mapping, at 13 scored points, in
  two runs (L 42 windows, M 47). HS2-1 is W1f-3's band (0.3–1.4×); HS2-2 needs ≥ 11 of 13.

Both are drafts (`predictions/W1ad.md`, `predictions/HS2.md`), not tagged. Nothing touches the
boards before his approval.

**His decisions (2026-12-10):** the first tuning step is W1ad's preflight; HS2 on another evening
first runs one W1ac-style step at W1ad's session powers (GO at 1.5×, no power change); one evening
if time allows.

**Four errors found in the plan at Stage 0,** reported to him and not copied:
1. §2 puts u = 1 at AUTHBC N ≈ 30.5; `dsss_w1f` gives **32.35** (u = 0.95 at 30.78; per-record 9.83).
2. §3 names `analysis/hw_preflight.py`, which has no T70 lines, no `# watch: 4`, and reads Blue 2.
3. §5.3's run lengths: **42 and 47** windows, not 44–48.
4. §5.5 takes the low-load risk from W1e's **three** radios; W1f-3 with four found it did not recur.

**My own error, found while checking the plan:** W1ac's outcome listed W1n s1 (VOID, V5 1.643×) among
the valid sessions. Struck with a dated note (`5202f82b`). The valid four are W1j, W1k, W1n-s2 and
W1ac; no conclusion changed.

**The power check before the count was written (Law 6).** HS2-2's count of 11 was simulated, seeded,
from W1j's and W1ac's 16 point-sessions (overdispersion φ 4.5 pooled, 15.2 the largest), with session
and point effects. P(≥ 11 of 13):
* 1.000 under the expected trend and under the model being right;
* 0.989 / 0.951 under W1e's three-radio excess;
* ≤ 0.003 when the hardware loses 0.25× or 1.6× of the model.

So the count is resolvable and kept. **What it cannot do, written into HS2.md:** tell a hardware loss
0.7× of the model's from 1.0×. The shape is reported, not scored.

**Known answers before any board time.** The model column was recomputed through the module and
agrees with the plan at 13/13 points within 0.02 SE.
* W1ac run 1 read as an HS2 run: GO 1.268×, valid without V5, A29 at 0.756×.
* W1ac step 4 is preflight GO; step 1 is NO-GO at 1.571×.
* W1ab run 1 is STOPPED.
* Re-scored through `dsss_w1ad`, W1ac run 1 gives W1ac's rows, with W1ad-6 held.

**Slips caught on the way:**
* `signal_rows` first read the TP-Link's RSSI as a receiver (a KeyError). Its reads are not
  signal levels (F148), so it reads the Pis only.
* HS2.md's hand table was double-rounded (A29's upper band 6.030 vs 6.0295). It is regenerated
  from the CSV.
* One claim was rounded the wrong way. "Fails with probability ≥ 0.997" at 0.25× was 0.9968; it
  now reads ≥ 0.996.
* **The private HS2 chain's stub test first passed two cases for the wrong reason.** A command
  substitution ate the newline after `# watch: 4`, so every stub plan failed the live-stop check.
  The "scorer failure" case was therefore stopping at the plan. Fixed; that case now asserts that
  the launch happened.
* **A trace I tried with only the guard stubbed was refused by the permission check.** It could
  have reached the boards. The chains are run only with every board call stubbed.

**Durable record:** `predictions/W1ad.md`, `predictions/HS2.md`, `analysis/dsss_w1ad.py`,
`analysis/dsss_hs2.py`, `tests/test_w1ad.py`, `tests/test_hs2.py`, the five plans in
`experiments/channel24/`, `results/raw/hs2_predictions.csv`, `results/raw/hs2_power.csv`.

---

# 2026-12-09 — W1ac ran: a VALID session at run 1, ratio 3.2806, all six scored rows held

**WHAT.** `prereg-W1ac` at `dc9918d2` (Mohamed: "Yes, start the run"). The chain started at
22:38:38 and ended at 23:34:47.
* **The tuning** from P₀ = W1ab's tuned powers: 1.571 → 1.397 → 1.445 → **1.22× (TUNED at step 4)**,
  at `1:800,2:auto,3:auto,4:auto`.
* **The long run** (23:07:40–23:33:40): gate **GO at 1.268×**, node 4 in the Pis' cell in all 52
  windows, and **every validity row held** (timing 52/52, V5 1.352×, background 0.0909 %, both
  brackets in band).
* **Scored once:** AUTHBC **30.661** (29.50 predicted), per-record **9.346** (8.93), **ratio 3.2806**
  (3.304; W1j 3.280). All six rows held.
* **Readings:** (b) −57 vs −56 dBm, no prediction; (c) 2 115.8 | 2 113.8 µs, inside; (d) **no
  departure**, in the steps or the run. Node 4 held the cell through window 51, 25.7 minutes after
  the join; W1ab's departure came at 13.7.
* Full record: `predictions/W1ac.md`, Outcome.

**What it shows.** With node 4 on the Pi 4s' start timing the ratio is 3.2806. At the driver's
timing it was 3.272–3.297 (W1j, W1k, W1n-s2). In this layout node 4's timing did not move the ratio.
Both crossings sit 4–5 % above the model, like every earlier valid session, and the shift cancels in the
ratio. One session; T70 and P₀ were chosen post hoc, and the paper must say so.

**Checks.**
* The expected values were stated before scoring.
* An independent recount from the raw counts matched to every printed digit.
* The re-score was byte-identical.
* The crossings and ratio lie inside the earlier valid sessions' ranges.
* ⚠️ **Corrected 2026-12-10:** the outcome's comparison table first listed W1n s1, which is VOID
  (V5 1.643×), among the valid sessions. Struck out there with a note; the valid-only ranges
  still contain W1ac, so no conclusion changes.

**The same powers gave different spreads in different joins.**
* At `8, auto, auto`: 1.397× (step 2), 1.22× (step 4), 1.268× (the run's gate).
* At P₀: 1.217× and 1.267× in W1ab, 1.571× in W1ac's step 1.

So the tuning selects a join as well as a P. The gate in the run's own join is what decides; this
is stated as selection.

**A wrong number found in my own registration.** Writing the live stop's margins, the run's fewest
node-4 count (1 098, a 50 fps solo window) was below the registration's "fewest 2 382 over 474
Pi-windows". The sum of 474 showed why:
* the scan picked sessions by a node-4 driver file that W1aa's folders predate, so it covered 15 of
  the 17 earlier sessions;
* over all 17 the fewest is **1 096** (W1aa's window 47_B4);
* the trigger is 0 frames, so the conclusion stands, and the departure rule gives None on W1aa too.

The registration is not edited. The correction is in its outcome and in the draft entry below.
**Lesson:** a scan's session list is checked against the sessions it claims to cover, by count,
before its number is quoted.

**The live stop was armed and never fired.**
* The plan copies carry `# watch: 4`, and the boards ran the registered kit (hashes in the
  preflight).
* Both runners print `watch 4` in a dry run of the run's own plan copy.
* A passing check logs nothing, so there is no per-window record that it ran; that is a limit.

**Durable record:** `predictions/W1ac.md` (Outcome), `results/hw/channel24/w1ac_2026-12-09/`,
`results/raw/w1ac_w1ac_2026-12-09_run1.csv`, `results/hw/channel24/w1ac_2026-12-09_run1_windows.csv`.

---

# 2026-12-09 — W1ac drafted: W1ab's session again, with a live stop when node 4 leaves the cell

**WHAT.** Mohamed: "Draft a new registration with the live stop". His answers to the three open
choices:
* a run in which node 4 leaves the cell is void and followed by a new run, counted in K = 3 with gate
  ABORTs (in tuning, a RETRY);
* the tuning starts from W1ab's tuned P;
* no Part A.

The draft is `predictions/W1ac.md`. It is not tagged; nothing runs before his approval.

**The live stop.** It is on only with a plan's `# watch: 4`, so earlier plans run exactly as before.
* **Node 4** checks, after each window, the BSSID its record holds. Empty, or its own cell, means
  `LIVE STOP`, no more windows, and the revert.
* **Each Pi** stops (`chip_check.sh`'s new third argument) when node 4 sent in the previous window
  and the Pi received none of those frames.
* **A new collector** polls from the start, so the early return is collected at once.

**The check before choosing the triggers.** A trigger that fires on a good run would void it.
* Across the 18 TP-Link sessions, node 4's BSSID read empty only in W1ab run 1, from window 27 on.
  The other empty BSSIDs in the archive are B+ own-radio sessions, whose runner never records one.
* ~~Excluding run 1, the fewest frames a Pi received from node 4 in a window it sent in was **2 382**,
  over 474 Pi-windows.~~ **Corrected after the run (see the W1ac outcome entry):** that scan missed
  W1aa's two sessions. Over all 17 the fewest is **1 096** (609 Pi-windows, W1aa's 50 fps solo
  window 47_B4). The trigger is 0 frames, so the conclusion stands.
* Replayed on run 1, node 4 stops after window 27 and each Pi before window 29 (0 frames in
  window 28). About 11.5 of the 12 minutes are saved.
* One choice made on purpose: a Pi whose own receive file cannot be read logs it and does not stop.
  One receiver fault must not end the run.

**Kept from W1ab:**
* W1ab's step logic reproduces W1ab's own verdict on W1ab's step 6 (TUNED, 1.217×) through
  `dsss_w1ac.step_verdict`;
* the departure rule gives None on W1ab's Part A and t1–t6, J1, J2 and Stage B;
* `dsss_w1ab` is unchanged.

**A slip caught by the linter, not a test:** I inserted the new kit test class in the middle of
`TestAStoppedChipStopsItsBoard`, so its last test moved into the new class. It still passed there,
which is why no test caught it; ruff's line-length report showed the location. It has been moved
back.

**Durable record:** `predictions/W1ac.md`, `analysis/dsss_w1ac.py`, `tests/test_w1ac.py`, the kit
diff (`hw/channel/`).

---

# 2026-12-09 — W1ab Part B: TUNED at step 6, gate GO (1.267×), the session VOID — node 4 left the Pis' cell in window 27; two Failure Reports

**WHAT.**
* The tuning reached **TUNED at step 6 (1.217×)** at `1:700,2:auto,3:1400,4:auto`. I had expected
  about one chance in five.
* The long run (`w1ab_2026-12-09_run1`, 15:28:51–15:54:51) read **gate GO at 1.267×** on windows
  4–7. So under the registration it is the session.
* **In window 27 node 4 (the TP-Link) left the Pis' cell.** It went on sending, but from 10.3 s into
  that window no Pi received its frames, and it received nothing either way through window 51.
* **The session is VOID** on the bracket's closing rate checks, V5 (A31 2.932×, the TP-Link 100 %
  lost) and the timing row (28/52).
* "One session only": a void after GO is not an ABORT, so **W1ab ends with no valid session.**
  Full record: `predictions/W1ab.md`, Outcome — Part B.

**Failure Report 1: the registered scorer crashed on the run.**
* **What.** At 15:55:36 `dsss_w1ab.py --score` raised `StatisticsError` (mean requires at least one
  data point) in W1d's reducer, `dsss_three.window_rows`.
* **Root cause.** A solo window's loss is the mean over the receivers that recorded its sender.
  Node 4's solo windows 47_B4 and 51_R4 had none, because it had left the cell. No earlier session
  had such a window, so the empty case was never handled.
* **Fix** (`126e1e1d`).
  * Such a window keeps only `sent`, with no loss and no cycle.
  * The W1f-line scorers (W1t, W1aa, W1ab) already skip windows without `loss` / `cycle_us`. W1d's
    own background now has the same guard.
  * No committed output changes.
* **Regression test** (`tests/test_dsss_three.py`): a rate check and a control that nobody heard.
  It fails on the old code with the same error.
* **Green:** the clean-worktree suite on `126e1e1d`, 3 511 passed, 2 skipped. On the first run of
  that suite the documented count (3 512) failed; it was updated in the same unpushed commit.
* **Then:** scored once. A re-score was byte-identical. The gate was recounted from raw counts
  (1.2665).

**Failure Report 2: node 4's timing did not read T70 in windows 28–51.** The registration says "A
drift voids the session and is a Failure Report".
* **What.** From window 28's first read:
  * BE `0x0000a43c` → `0x0000a432` (AIFS 60 → 50 µs);
  * VO, VI, BK, 0x514 and 0x63c also changed;
  * the slot (`0x14`) and Turbo EDCA off held.
* **Root cause, from the order in the logs.**
  1. Window 27's three reads still show T70 while its peers drop 3 → 1 → 1.
  2. Window 28's first read shows 0 peers and the new words.
  * So the driver rewrote its EDCA **after** losing the cell. AIFS 50 µs = SIFS 10 + 2 × 20 µs, the
    driver's WMM-off setup at a join or a cell creation (source read at Stage B). Which path ran is
    not logged.
  * The drift is a consequence of the departure, not its cause. The hook did what was registered: it
    wrote the timing at the join, once.
* **Fix: none in the kit.** Re-applying the timing after a drift would not have saved the session,
  because node 4 was already out of the cell. The scorer's timing row caught the drift as designed.
* **For Mohamed (not done).** A live watch of node 4's peer count, stopping a long run as soon as
  node 4 leaves, would have saved about 12 minutes of board time. That would change the kit, so it
  needs a registration.

**A correction to my own first reading.**
* When the run stopped, I read node 4's state at the end of the run and window 27's reads. I said
  its registers had held T70 through the departure.
* **That was wrong for every window after 27.** The registered scorer's timing row showed it; the
  per-window reads confirm it.
* This is the "diagnosis from one read, never checked against every window's logged state" pattern.
  The rule I keep: before stating what a register did over a run, read it in every window.

**The cause of the departure is unknown.**
* In 17 earlier TP-Link sessions it ended in the Pis' cell every time, including W1aa's 52 windows at
  default timing.
* This was the first time T70 held in one join for longer than 8 windows (about 4 minutes). The
  departure came about 14 minutes after the join.
* One event cannot separate the timing from chance.

**Durable record:** `predictions/W1ab.md` (Outcome — Part B);
`results/hw/channel24/w1ab_2026-12-09/` (t1–t6, run1, the series log);
`results/raw/w1ab_w1ab_2026-12-09_run1.csv`; `results/hw/channel24/w1ab_2026-12-09_run1_windows.csv`.

---

# 2026-12-09 — W1ab, Failure Report: my chain stopped at TUNED on one ssh timeout to pi-A; fixed, tested, resumed 1.6 min later

**WHAT.**
* At 15:25:16 tuning step 6 read **TUNED (1.217×)** at `1:700,2:auto,3:1400,4:auto`. The
  registration says: "TUNED … the long run starts at once at P".
* At 15:25:23 the chain's own pre-launch board check (private `run_w1ab.sh`, `boards_ok`) got
  `ssh: connect to host 192.168.1.25 port 22: Connection timed out` from pi-A.
  * It treated that as "a board is not as registered", returned 9, and the chain ended
    (15:25:27).
  * **No window had been launched.** The run1 folder held only its plan.

**Root cause.**
* Step 6's collection had finished at 15:25:02. Every board reported "reverted OK", and pi-A's
  files were fetched.
* At 15:25:41 pi-A answered normally: the same boot `898acebf`, `0x0`, `wlan0` up, nothing running.
  Ping 3/3.
* So the timeout was transient, during pi-A's return to the home Wi-Fi after the revert. **The bug
  is mine:** the check did not retry a failed connection and treated it like a wrong board.

**Fix.**
* `boards_ok` now retries a failed connection up to 3 times, 10 s apart. A board that answers
  wrongly (boot, throttle, a runner active) is never retried.
* A `RESUME_RUN_P` mode starts the chain at the long run with the tuned P, skipping Part A and the
  tuning. TUNED was already read; there is no re-tuning.

**Regression test** (private `~/.authbc_hw_tools/test_run_w1ab_retry.sh`, stubbed board reads):

| case | result | calls |
|---|---|---|
| two timeouts, then an answer | passes | 3 |
| a wrong boot | fails | 1 |
| never answers | fails | 3 |

**Resumed:**
* 15:26:40, unit `authbc-w1ab-run`, same P, same generated plan (sha256 `a3d00d275c0b`). Launched
  15:26:52, windows 15:28:51–15:54:51.
* **The deviation: the long run started 1.6 minutes after TUNED rather than at once.** No board was
  touched in between. The decision to resume depended on no outcome.
* Not asked first: waiting for an answer would have let the tuned state age, and resuming carries
  out the registered rule. It is stated in the outcome for Mohamed to judge.

---

# 2026-12-09 — W1ab registered at T70 (Mohamed: "Go for 1"); a kit bug found on the way; A4 redrafted after it failed a negative control

**WHAT.**
* **Decision:** Mohamed chose option 1 of "How should option 2 go on?": register W1ab at 70 µs,
  departing from the rule's pick (94 µs), stated as chosen after seeing loss.
* **Written:** `analysis/dsss_w1ab.py`, `tests/test_w1ab.py` (30 tests), the three plans,
  `predictions/W1ab.md`, and the private chain `~/.authbc_hw_tools/run_w1ab.sh`.
  * `dsss_w1aa` gained three keyword parameters (spread limit, extra validity rows, reading (c)'s
    band). Their defaults keep W1aa unchanged: W1aa's long run re-scored to byte-identical files.
* **The boards, read-only at 03:40 (the four Pis only, not Blue 2):** W1aa's boots, all `0x0`, no
  window runner active.

**A kit bug, found while listing the long run's labels.**
* J2's gain-pin hook (`pin_of`, since `06f5eb6c`) read any label `P<digits>` as "hold the TP-Link's
  gain at <digits>".
* W1h's long run labels four windows P9 (nine records per frame). A dry run of `plan_w1aa.txt`
  showed `pin 9` on all four, so W1ab's long run would have tried to pin the gain at 9.
* **No data was affected:** only J2 and Stage B ran since the hook went in, and neither has a P9
  label.
* **Fix:** two-digit labels only (J2's P56 / P59). J2's dry run still pins its 16 windows.
  Regression tests are in `tests/test_w1ab.py`.

**A4 failed its negative control in the first draft, so it was redrafted before registration.**
* First draft: the span of the per-join TP-Link start-after p50, ≤ 10 µs.
* Scored on J1's three untimed sessions it read 2.9 / 3.7 / 1.1 µs, so it **held in the very state
  it should reject**. The join state that matters (F148) is in pi-B's re-send share, not in the
  start time.
* Redraft: the plan's own form, the per-join deferral share 1 − `share_b`, max/min ≤ 1.05.
  * J1 reads 3.87 / 3.22 / 1.94× (fails, as it should).
  * Stage B's two T70 joins read 0.9958 / 1.0 (passes).
  * The span is kept as a reported reading.
* A correction to my own message: I first said J1 would read "~7×"; the computed values are
  1.94–3.87×.

**The positive and negative controls, kept as tests.**
* **Untimed data:**
  * J1's sessions STOP on A1, with A2–A4 failing;
  * W1aa's tuning rounds t3 / p1 are NO-GO on the timing row (and with that row stubbed held, t3
    is TUNED and p1 is ADJUSTed exactly as `dsss_w1m.next_powers`);
  * W1aa's long run is VOID on the timing row (0/52). Every other row equals W1aa's.
* **Timed data (Stage B run 2):** every T70 / A70 window passes A2 and A3. A2 rejects every T82 /
  T94 window.

**The chain's loop** was exercised with stubbed launches: tune at step 6; no TUNED in six; RETRY
then ADJUST then RETRY RETRY (NO-GO); three gate ABORTs; RETRY then TUNED then ABORT, GO; ADJUST
then NO-GO. Each ended as the registration states.

**What I expect, before any W1ab window** (also in the registration): TUNED within six steps
about one chance in five. At T70 the TP-Link is the strongest sender (3.4–3.8 %), its power cannot
move, and the rule's first move (from Stage B's losses) lowers pi-A to 5 dBm and raises the Pi 3 to
10 dBm. The most likely outcome is no session, ended in tuning.

---

# 2026-12-09 — Option 2 Stage B run 2 (calibration): the rule picked 94 µs on a tie, the worst target on every readout; the both-waiting measure was blind to the Pi 3 B's lost collisions

**WHAT.**
* **Go:** Mohamed: "Start run 2".
* **Launch:** at 02:34, from the private `run_opt2.sh b2`, unit `authbc-opt2-b2`. 14 windows ran
  02:37:11–02:44:11.
* **The boards** before and after: unchanged boots, `0x0`.
* **The hook:** 10 timings written, all read back (0 failed).
* **The rejoin** landed in the same cell, and the hook re-applied the timing after it.
* **Every one of the 12 scored windows was valid:** reads equal to the timing, ≥ 99 % sent, clock
  maps ≤ 8.7 µs.
* **Scored once:** `results/raw/opt2_bench_b2_2026-12-09.csv`. A re-score is byte-identical.

**The pick, by the rule fixed before run 1** (`hw_timing.pick`, the nine Latin-square windows):

| target (AIFS) | both / same vs pi-A | vs pi-B | vs Pi 3 B | worst share | pi-B re-send share |
|---|---|---|---|---|---|
| T70 (60 µs) | 4 421 / 129 | 4 447 / 167 | 3 584 / 0 | 0.0376 | 0.004 |
| T82 (72 µs) | 4 702 / 131 | 4 831 / 177 | 3 464 / 0 | 0.0366 | 0 |
| T94 (84 µs) | 4 329 / 164 | 4 308 / 214 | 2 276 / 0 | 0.0497 | 0 |

* **All three are eligible**, and all three lie within the 0.02 tie band of the lowest (T82). A tie
  goes to the target nearest 94, so **the rule picked 94 µs**.
* **The rule is not changed and nothing is re-scored.**

**Against the expectations written before run 2:**
* **Reads: as expected.**
* **pi-B's re-sends: solved at every target** (0–0.004, against 0.80 at B0). That is better than
  expected at T70.
* **The TP-Link's waited start:** its mode lands where intended: 60–70, 80–90 and 90–100 µs. Its p50
  is 93 / 116 / 133 µs, above the T to T + 15 I wrote. The cause is a counter tail on a 20 µs
  lattice (AIFS + about 8 + k × 20 µs).
* **The same-slot share against the Pi 3 B stayed 0 at every target**, where I expected it to rise
  toward T94. But its *unresolved* cases doubled:

  | target | unresolved per window |
  |---|---|
  | T70 | 342–443 |
  | T82 | 494–508 |
  | T94 | 728–833 |

  Over the same range its resolved cases fell from 1 248 to 728–790.

**Readouts, reported and never used by the rule** (loss is W1g's: each sender averaged over the
other three receivers; scratchpad `opt2/b2_inspect.py`):

| window | pi-A | pi-B | Pi 3 B | TP-Link | spread |
|---|---|---|---|---|---|
| B0 G31 (run 1, defaults) | 6.97 % | 8.96 % | 6.39 % | 6.86 % | 1.40 |
| B1G (run 1, slot 20, AIFS 43, TXOP 0x5e) | 7.62 % | 7.50 % | 6.88 % | 6.99 % | 1.11 |
| T70 ×3, A70 | 5.2–5.9 % | 5.8–6.5 % | 6.4–8.4 % | 3.4–3.8 % | 1.90–2.35 |
| T82 ×3, A82 | 5.3–5.8 % | 5.8–6.4 % | 9.5–11.6 % | 3.9–4.5 % | 2.15–2.58 |
| T94 ×3, A94 | 4.6–4.9 % | 5.3–5.9 % | **15.2–17.8 %** | 7.4–7.6 % | **3.33–3.89** |

**Reading.**
* **The blind spot flagged before the run is what happened.** The T94 mode (90–100 µs) is the Pi 3
  B's fixed start. Its losses climb from about 6 % to about 17 %, and its untimed frames from about
  180 to about 470 per window.
* The colliding Pi 3 B frames are lost at every other monitor, so the measure counts them as
  unresolved, never as same-slot.
* **The pick (94 µs) is therefore the worst target on every readout.**
* **No target restores balance as it stands.**
  * Every target spreads the losses more than the defaults (1.40). B1G's 1.11 is a single window
    and post hoc.
  * At T70 the TP-Link stops landing on pi-B's re-sends. Every sender's loss drops except the Pi 3
    B's, which stays near its default (6.4–8.4 %). The spread rises because the TP-Link is now the
    *strongest* sender (3.4–3.8 %).
  * The plan's Part B (a power-tuning preflight at the new timing) is meant to handle exactly that
    level difference. At T94 the Pi 3 B's losses are collisions, which power does not remove.
* The rejoin windows (A70/A82/A94) reproduce their targets, so the per-target state carries across
  a join.
* **⚠️ Decision for Mohamed:** keep the rule's pick, or depart from it (post hoc, stated as such), or
  stop option 2. Not decided by me.

---

# 2026-12-09 — Option 2 Stage B run 1 (calibration): the slot register sets the backoff; the TP-Link bursts under Turbo EDCA's TXOP; o = 10

**WHAT.**
* **Go:** Mohamed answered "continue" to "Do you approve the both-waiting change, and may I start
  run 1 … with the layout and powers as in J2?" I took that as yes to both.
* **Launch:** at 01:46, from the private `run_opt2.sh b01`, unit `authbc-opt2-b01`. Windows ran
  01:49:10–01:52:40.
* **The boards** before and after: J1's and J2's boots, `0x0`.
* **The join** found all three Pis.
* **Both timings were applied and read back** (0x508, 0x51B, `Disable`). Every window was valid:
  reads equal to the timing, ≥ 99 % sent, clock maps ≤ 8.4 µs.
* **Scored once:** `results/raw/opt2_bench_b01_2026-12-09.csv`. A re-score is byte-identical.
* **Expectations** were written during the windows, before any reading (scratchpad
  `opt2/expect_b01.md`).

| step | TP-Link solo cycle (µs) | predicted | TP-Link start-after p50 (µs) |
|---|---|---|---|
| B0: driver defaults | 1 962.6 | 1 950–1 975 ✓ | 48.3 (PB), 50.6 (G31) |
| B1: slot 20 µs, 0x508 frozen at `0x5ea42b` | 2 007.4 (+44.8) | 2 025–2 065 **✗** | 49.1 (B1P), 54.4 (B1G) |
| B1b: slot 20 µs, TXOP 0 (`0xa42b`) | 2 099.9 (+92.5 on B1) | "as B1 unless it bursts" **✗** | — |

**Inspected before going on** (Law 6): the TP-Link's gap between consecutive frames in the three solo
windows, on the common clock. The script is scratchpad `opt2/solo_gaps.py`.

| step | gaps under 30 µs (bursts, ~SIFS) | the other gaps |
|---|---|---|
| B0 | 0.497 | uniform over about 40–180 µs |
| B1 | 0.491 | uniform over about 40–360 µs, 20 µs lattice |
| B1b | 0.005 | uniform over about 40–360 µs, 20 µs lattice |

* **The slot register sets the backoff slot**, and the backoff is uniform over 0–15 slots
  (ECWmin 4). The source's reading holds.
* **The TP-Link bursts.** Under Turbo EDCA's uplink word (TXOP 0x5e, about 3 ms), half of its
  saturated frames go out back to back about SIFS apart, with no backoff. TXOP 0 stops it. This is
  the plan's B1b question, answered "yes".
* **So B1's prediction failed on a wrong premise** (no bursts), not on the slot. With half the frames
  bursting, the expected shift is about 0.5 × 82.5 ≈ +41 µs; measured +44.8. The stop line (+40)
  was not crossed.
* **For option 2:** the target's TXOP 0 is necessary, not cosmetic.
* **For earlier sessions:** every TP-Link rate check since W1j ran with these bursts. Mohamed should
  decide whether this gets an F-number.
* **Cross-check, an independent route:** the receivers' span/seq cycle equals the airtime plus the
  timeline's mean gap: 1 962.6 / 2 007.3 / 2 099.9 µs.

**The waited start** (start-after, `opt2/b1_startafter.py`):
* At B1 its mode stays at 40–60 µs, so the delay is a fixed offset after AIFS, not one slot.
* What changes at 20 µs is a tail from 60 to 250 µs on a 20 µs lattice. Starts above 70 µs rise
  from 5 % (B0) to 32 % (B1).
* **Reading (hypothesis):** a frozen counter left from its own frames resumes after the wait. With
  20 µs slots that counter lasts longer, so another station's frame interrupts it more often.
* **The offset by the rule fixed in advance:** o = round(52.93 − 43) = **10**, pooled over B1P and
  B1G (the mode alone would give about 8).
* Run 2's AIFS: 60, 72 and 84 µs (`plan_opt2_b2.txt`; a test holds it equal to `plan_b2(10)`).

**Expectations for run 2, written now, before it:**
* **Every window's reads equal its timing.** The hook writes 7 times in the Latin square (it
  re-writes only on a change) and 3 times after the rejoin.
* **The TP-Link's start-after mode** sits about 10 µs above each AIFS (≈ T). Its p50 is T to T + 15,
  pulled up by the counter tail (TXOP 0 means every frame of its own now leaves a counter).
* **pi-B's re-send share (eligibility)** falls as T moves past pi-B's re-sends (44–55 µs). At T70
  the gap is only 15–21 µs, so it may stay above 0.10 under the 20 µs same-slot rule.
* **The same-slot share against the Pi 3 B** rises as T nears its ~91 µs fixed start, highest at
  T94. Against the Pi 4s it rises at T94 (their first slot, about 110 µs).
* **So no target may be clean:** T70 risks pi-B, T82 and T94 risk the Pi 3 B. The rule picks the
  least bad eligible one, or reports "none eligible".

---

# 2026-12-09 — Option 2 prepared: source checked, 94 µs target replaced by a three-target sweep, timing hook and bench module written; no board touched

**WHAT.**
* Mohamed chose option 2 of `docs/revision/2026-12-08_balance_without_new_hardware.md`: give node 4
  (the TP-Link on the Pi 3 B+) the Pi 4s' access timing, then run one registered session.
* The plan, `docs/revision/2026-12-08_option2_plan.md`, and the note it cites are copied verbatim
  from `origin claude/project-thread-4dn4s2` (`0740c4e8`).
* The step plan asked for approval once the read-only checks below were done. The approval dialog
  closed before it returned an answer; Mohamed then wrote "continue". I took that as approval of the
  desk steps only. Board time waits for his explicit go.

**1. Law 2: the B+'s driver source** (rtl8188eus `af3bf004`, read-only over ssh).
* **Confirmed:**
  * `update_capinfo` (`core/rtw_wlan_util.c:3082–3103`) sets the slot. It is called only at
    create or join time: `rtw_mlme_ext.c:11523/11584/12697`, plus `rtw_ap.c` in AP mode.
  * `rtl8188e_hal_init.c:2656` also writes 0x09.
  * The only register write is through `HW_VAR_SLOT_TIME` (`:4022`). A hook that runs after the
    join is therefore the last writer.
  * With `dis_turboedca` set, `hal/hal_dm.c` returns before any write or restore. Its proc entry
    takes `"%d"` and reads back "Turbo-EDCA :Disable".
  * `write_reg` takes hex `addr val len`, with len 1, 2 or 4.
  * `HW_VAR_AC_PARAM_BE` writes `REG_EDCA_BE_PARAM`.
* **Corrections to the plan (none changes the design):**
  * The Turbo EDCA constants are at `hal_dm.c:376–377`; the plan cites 356–357.
  * With WMM off, `WMMOnAssocRsp` sets AIFS = SIFS + 2 × slot (34 µs at a 9 µs slot). The 0x2b
    seen on the board is Turbo EDCA's constant, not WMM's.
  * J2's reads of 0x508: `0x5ea42b` in 204, `0x00a42b` in 33. Turbo EDCA switches the TXOP by
    itself.
  * The plan's "ECWmin 4, uniform 0–15 as the Pi 4s" holds only after the TP-Link's own frames.
    After waiting, it draws nothing (item 2).

**2. Desk check on J2's committed G31 windows** (post hoc, read-only). The measure is each station's
start after the end of the last other frame, for frames that waited through that frame
(`hw_join_state.start_gaps`), cut at 600 µs instead of 100:

| station | n | p0.5 / p5 / p50 / p90 (µs) | share < 100 µs |
|---|---|---|---|
| pi-A (Pi 4) | 6 847 | 85 / 110 / 181.5 / 314 | 0.032 |
| pi-B (Pi 4) | 6 804 | 62 / 109 / 177.0 / 311 | 0.035 |
| Pi 3 B | 6 645 | 55 / 86 / 98.7 / 216 | 0.509 (80–99 µs: 3 226) |
| TP-Link | 1 273 | 9.5 / 38 / 50.7 / 66 | 0.958 |

* **The TP-Link draws no backoff after waiting.** It starts at a near-fixed delay (IQR 47.6–54.4
  µs). The Pi 4s draw (a 20 µs lattice from about 110 µs). The Pi 3 B also starts at a near-fixed
  delay, about 91 µs.
* **The plan's 94 µs is the Pi 4s' earliest start** (C2's 0.5th percentile), not their median.
* A TP-Link moved to 94 µs would start on the Pi 3 B's fixed start. The plan's checks (B2, A3) look
  only at pi-B.
* **Why the TP-Link has a fifth of the Pis' n:**
  * It rarely waits through a whole frame: about 220 such frames per window, against about 1 300
    for each Pi.
  * Its access delay (start minus the earliest start its schedule allows) has p50 1.0 ms. The Pis'
    is 1.8–2.5 ms.
  * So it goes first after nearly every busy period. That is F148's priority, seen directly.
    Post hoc.

**3. Mohamed's decision**, asked with item 2's evidence: **"Sweep 3 targets (Recommended)"**. Stage B
tries starts of about 70, 82 and 94 µs with all four sending. A rule fixed in advance (item 6)
picks one, never loss or ratio. The registration then fixes the value.

**4. Kit: node 4's timing hook** (`hw/channel/run_window_plan_tplink_pi.sh`, in J2's pin-hook
pattern).
* **The header line:** `# timing <LABEL> slot=0x<hh> be=0x<hhhhhhhh>` gives every window with that
  label a timing.
* **Before such a window** (open − 3 s), if that timing is not the one held, the hook:
  1. writes `dis_turboedca` 1;
  2. writes `write_reg 508`, then `51b`;
  3. reads all three back, and logs `timing …` or `TIMING FAILED`. A driver line goes to
     `drv_node4.jsonl` with when = `timing`.
* **Every join drops the held timing.** The reload resets the driver, and the join rewrites 0x51B
  and 0x508.
* **The DRY check refuses** an untimed window after a timed one unless a rejoin lies between, and
  refuses a malformed timing line.
* Windows without a timing line run exactly as before. J1's and J2's runner tests pass.

**5. Bench module** `analysis/hw_timing.py` (calibration, not scored). It writes the plans
`plan_opt2_b01.txt` and, after run 1, `plan_opt2_b2.txt`, and computes, per window:
* start-after with the cut as a parameter;
* access delay;
* the TP-Link's solo cycle, by `dsss_three`'s formula;
* the driver reads against the label's timing;
* pi-B's re-send share (`window_state`);
* **both waiting** against each Pi.

**One change from the approved step plan, made before any bench data.**
* **The step plan defined "both waiting" as** the TP-Link's waited-through frames (scheduled before
  the frame began) with y also waiting.
* **Coded, that population is about 213 TP-Link frames per window.** These are the cases where the
  TP-Link had just lost a contention, so the measure selects on an earlier loss.
* **It now counts every instant E at which the medium goes idle** (no other timed frame on air)
  and both stations had a frame offered by E. That is the "waiting" of J1's registered re-send
  measure (`hw_overlap.resend_response`), and it includes immediate re-sends.
* **It also reports carrier-sense misses** both ways: the TP-Link starting on y's frame (`tp_late`),
  and y starting on the TP-Link's (`y_late`).
* **"Unresolved" counts the blind spot:** a frame offered by E that no monitor timed. A collision
  lost at both other monitors looks like this.
* **It will be raised with Mohamed when I ask for board time.**

**6. Validate.**
* `start_after` at cut 100 equals `js.start_gaps` bit for bit, in every window and for every station.
* At cut 600 it reproduces item 2's figures exactly (n, counts below 100 µs, p50 to 1e-9).
* `both_waiting` equals an independent brute-force loop over every frame end (scratchpad
  `opt2/brute_both.py`) on J2 s2 `05_G31`: all 15 counts, and 10 395 idle instants.
* **At the driver's defaults** (J2 G31, s1–s3 pooled):

  | | pi-A | pi-B | Pi 3 B |
  |---|---|---|---|
  | same-slot share | 0.105 (597/5 690) | 0.115 (651/5 663) | 0.000 (0/4 743) |
  | unresolved | 399 | 642 | 1 345 |

  * The Pi 3 B, at about 91 µs, is never in the TP-Link's slot at about 51.
  * pi-B's count includes its re-sends: J1's measure reads 0.84–0.90 per window.
  * The blind spot is largest for the Pi 3 B.
* **Tests:** 32 in `tests/test_hw_timing.py`:
  * the register word and the plans (a 3 × 3 Latin square, then a rejoin);
  * the hook's DRY schedule equals the Pis', with the timing on the mapped windows;
  * the refusals;
  * Turbo EDCA stopped before 0x508 is written;
  * the join dropping the timing;
  * worked cases for the counts;
  * every branch of the rule;
  * the J2 known answers above.

**7. Predictions for run 1, written before it** (`plan_opt2_b01.txt`, about 4 min of windows):
* **B0 (defaults):**
  * reads 0x51B `0x9`, 0x508 `0x5ea42b` or `0xa42b`, Turbo Enable;
  * the TP-Link's solo cycle (R4) ≈ 1 962 µs (J2 s1: 1 962.4);
  * its start-after p50 over PB and G31: 50–54 µs.
* **B1** (slot 0x14, 0x508 frozen at `0x5ea42b`, Turbo off):
  * reads equal the set values;
  * solo cycle **2 025–2 065 µs**, +82 ± 20 over B0. **A move of less than +40 µs stops the run:
    Failure Report (Law 3)**;
  * start-after p50 ≈ 51 µs if the delay is a fixed offset, ≈ 63 µs if it waits one slot.
  * o = round(p50 − 43), pooled over B1P and B1G, sets run 2's AIFS = T − o.
* **B1b** (TXOP 0): solo cycle as B1's, unless the TP-Link bursts broadcasts. A shorter cycle at
  B1 than at B1b is a finding to report.

**8. The rule for run 2, fixed now** (`hw_timing.pick`).
* **Windows:** the nine T-windows (3 per target, Latin square), valid ones only:
  * every read of 0x51B, 0x508 and Turbo equals the timing;
  * every board sent ≥ 99 %;
  * clock maps ≤ 100 µs.
* **Eligible:** pooled pi-B re-send share ≤ 0.10.
* **Pick:** the eligible target with the lowest worst same-slot share over the three Pis. Within
  0.02 of it is a tie, and a tie goes to the target nearest 94 µs.
* **Fewer than 50 both-waiting cases against any Pi at any target:** repeat once, with three more
  windows per target.
* **No eligible target:** stop and report.
* **Loss, spread and ratio are reported, never used.**

**Where it lives:** `docs/revision/2026-12-08_option2_plan.md`, `analysis/hw_timing.py`,
`tests/test_hw_timing.py`, `experiments/channel24/plan_opt2_b01.txt`, and node 4's runner.

---

# 2026-12-08 — J2 run and scored: the held gain reproduced J1's late start in full, a quarter of its deferral; verdict "the gain does not set it"

**WHAT.** Mohamed: "go" (in answer to "confirm the layout is untouched since J1 and say go"). J2 ran
as registered. Outcome in `predictions/J2.md`, finding F150. Nothing was tuned; only the pins were
written.

**1. The run** (unit `authbc-j2`, private launcher `run_j2.sh`; 19:27–20:08).
* Three sessions, launched and collected one after another; 22/22 windows on every board in each.
* Each session: one join in the Pi cell (26.7 s, done 10.6–11.0 s before window 0), 12 pins, no
  failure, `set_result = 1` in 23/23 commands, 79 driver lines.
* A per-session health check (operational only, no measure computed) after each collection: every
  pinned window's gain reads equal its pin; 0xC4C and 0xA0A as predicted; no throttling; node 4's
  boot unchanged. Boards after s3: J1's boot IDs, `0x0`.

**2. Scored once** (`hw_gain_pin.py --score`), after writing the expectations (scratchpad
`j2/validate_expect.md`, 19:35, during s1).
* 54/54 valid. d = 0.050 (0.031–0.069), p = 1/20 001, per session 0.028/0.058/0.063.
* **Verdict: "the gain does not set it."**

**3. Validate-Results.**
* **The surprise:** d lies between the two outcomes I had expected (≈ 0.2 or ≈ 0), in the band I had
  written down as one to inspect before writing anything. Inspected:
  * a second scoring gave a byte-identical CSV and summary;
  * two windows recounted through `hw_overlap.window_rows` agree exactly (s2 13: 123/13/106; s3 06:
    136/7/120);
  * per-session d by hand from the CSV rows agree;
  * the raw windows show no outlier carrying d. The P59 shares spread over 0.073–0.226, the P56 ones
    over 0.018–0.136; s1 drifts up in both values alike, which the ABBA order cancels.
* **What the raw windows did show:** the start gap p50 separates completely, every P59 window
  (52.8–54.3 µs) above every P56 window (49.7–51.1 µs). That is J1's late start in full.
* So the result is not a bug. It is a partial effect: the setting moves the start fully and the
  deferral by a quarter.
* **Provenance:** the CSV header carries the environment and `config_hash`; all three plan copies
  equal the registered plan; the kit's sha prefixes were checked before launch.

**4. Post hoc** (F150's table, hypothesis only): J1 and J2 together. Gain 59 with pi-B at −43/−44
(J2) gives 0.11–0.13; pi-B at −41 with gain 57–58 (J1) gives normal levels; only J1's late joins (gain
59 and every peer −41) reached 0.27.

**5. A limit I noticed while reading the windows.** The RSSI the driver reports did not change within
any join: 22 windows over 11 minutes in each J2 session. So it may be a join-time value. F149's gain
relation and the post-hoc table both rest on it. Stated in F150.

**6. Tests:** five outcome tests in `tests/test_hw_gain_pin.py`. The committed sessions re-score to
the committed rows (counts exact, floats to 1e-9 relative, as J1). They also pin the verdict, the
start-gap separation and the two recounted windows' counts.

**Where it lives:** `predictions/J2.md` (Outcome), F150, `results/raw/j2_2026-12-08.csv`,
`results/hw/channel24/j2_2026-12-08/`.

---

# 2026-12-08 — J2 registered: the TP-Link's gain held at 56 and at 59; the bench showed a pin moves the EDCCA thresholds with it

**WHAT.** After J1 (F149), Mohamed chose "A pinned-gain test". The plan was approved; the bench check
then refuted one of its premises (below), and Mohamed answered "Run J2 as planned (Recommended)".
Registered as `predictions/J2.md`, tag `prereg-J2`. No J2 window has run.

**1. The source reading** (aircrack-ng/rtl8188eus `af3bf004`, the copy built on the B+, read over
ssh, read-only).
* **The pin.** `odm/cmd` takes `pause <func> <type> <level> <value…>`, parsed as hex.
  * `pause 0 1 1 <v>` is `phydm_pause_func(F00_DIG, PHYDM_PAUSE, 1)`. It writes the gain through
    `odm_write_dig` and stores the value it replaced.
  * While paused, `phydm_dig` returns before touching the gain (`phydm_dig.c:331`).
  * `pause 0 3 1` resumes and writes the stored value back. With nothing paused, that value is stale
    (possibly 0), so the runner never resumes without a pin held.
  * A pause at a level not above the one held fails, so a change of value is resume, then pause.
  * The scan path also pauses DIG, at level 0, and its resume would release a pin. So every window's
    three gain reads must equal its pin (a validity criterion).
* **Who reads the gain** (`grep cur_ig_value`, the CE build, the 8188E's branches):
  * `phydm_adaptivity` and `odm_dm_reset` set the **EDCCA thresholds 0xC4C** from it;
  * `phydm_ccx` sets the **NHM/FAHM thresholds** (0x890/0x898/0x89C/0xE28) from it, measurement only;
  * DIG itself;
  * the CCK threshold's gain-based branch is AP-only. The CE branch, once linked, gives 0xcd whenever
    the weakest peer's percentage exceeds 35 (`phydm_cck_pd.c:147`), which J1's 56–59 always did;
  * the LNA-saturation check is not built for CE (`phydm_features_ce.h:44`).
* **The EDCCA thresholds.** `phydm_adaptivity` runs whenever `edcca_enable` is 1, adaptivity on or
  off.
  * The 8188E is not a gain-index EDCCA chip (`phydm_pre_define.h:381`). Its branch sets
    L2H = `th_l2h_ini` + 0x32 − gain and H2L = L2H − 8, with lower bounds 0 (`phydm_adaptivity.c:689–699`).
  * With `th_l2h_ini` 0x14 that is L2H = 70 − gain. All 18 of J1's join dumps fit it (gains 56–58).
  * Whether the threshold acts on channel access is not settled. `0x524[11]`, which the source sets
    only when adaptivity is on (`phydm_adaptivity.c:711`), reads 1 in J1's and the bench's dumps, set
    elsewhere; the source does not say what it gates.
* **The RSSI** of a CCK frame is LNA gain − 2 × VGA index from the AGC's own report
  (`phydm_cck_rssi_8188e`, `phydm_phystatus.c:827`), not 0xC50. So a pin should not move it.

**2. The bench check** (16:33–16:35; the B+ alone on the LAN, the Pis untouched; scratch script run as
root: driver reload, join a cell of its own, then the steps).
* `odm/adaptivity`: `RTW_ADAPTIVITY_EN_DISABLE`, `edcca_enable 1`, `th_l2h_ini 0x14`, difference 8.
* Unlinked, DIG held the gain at `0x1c`.
* Pin `0x38`: 11 ms, `set_result = 1`; 16 reads 2 s apart, all `0x38`. Resume and pin `0x3b`:
  11 + 12 ms; 16 reads, all `0x3b`. Resume: 15 ms; `0x1c` within 1 s, 10 reads.
* The full dumps before and during the pin at 56 (about 30 s apart) differed in **38 words**. Each
  was classed against the source (`predictions/J2.md` lists them):
  * the gain 0xC50 and the EDCCA thresholds 0xC4C (`0x8122032a` → `0x8106030e`) follow the pin;
  * the NHM thresholds follow it too, measurement only;
  * 0xA0A went 0x83 → 0x40: the unlinked branch, on the false-alarm average, which fell with the
    higher gain;
  * the rest are counters, reports, the TSF, FIFO and beacon-queue pointers, the sequence counter,
    the rate adapter's report timer, and two words the source does not name for the 8188E. No
    reader of the gain writes any of them.
* The bench cannot show DIG taking the gain back to a linked value: the cell had no peers. Stated in
  the registration.

**3. A premise of my plan was wrong.** The plan said: adaptivity is compiled off, so no EDCCA
threshold follows the gain. The bench showed 0xC4C moving with the pin.
* **Why I was wrong:** "adaptivity disabled" switches off the adaptive *mode*, not the code path.
  `phydm_adaptivity` still runs and still sets the thresholds from the gain, as long as
  `edcca_enable` is 1. I had read the compile flag, not the function.
* I stopped and asked Mohamed. The options: run as planned, reading 0xC4C in every window and
  wording the verdict for both; separate gain and threshold now (a 2×2 with the thresholds pinned
  through the adaptivity pause, after another bench check, about twice the board time); or stop and
  run no J2. **His answer: "Run J2 as planned (Recommended)".**
* **What changed:** 0xC4C is read in every window, and the verdict is worded "the driver's gain
  setting, with the threshold tied to it" against "the signal levels". The windows, the measure and
  the thresholds of the plan are unchanged.

**4. The kit.** Node 4's runner gets a pin hook: before a `P<v>` window (open − 3 s), if v differs from
the pin held, it resumes the held pin (if any) and pauses DIG at v. The result goes to the session
log, a read tagged `pin` to `drv_node4.jsonl`.
* Also 0xC4C in the window reads and `odm/adaptivity` in the join dump.
* The DRY schedule equals the Pis' for all 22 windows (fields 1–13). J1's 40 tests pass with the
  edited runner: the pin field sits before `action`, and `READ_REGS` is unchanged.

**5. The analysis** (`analysis/hw_gain_pin.py`, 31 tests).
* **Known answers on J1's committed data:**
  * grouped by natural gain (59 against 56–58), `effect()` gives d = 0.1991, p = 1/60 984
    (exhaustive, the observed labelling the extreme) and a 95 % interval of 0.169–0.226.
    Hand check, s1: 0.3277 − 0.0655 = 0.2622 = its per-session d;
  * the scorer reproduces s1's 12 measures exactly and flags a gain read that differs from a pin.
* **A bug, caught in the first smoke run:** `effect([])` raised a `TypeError`, since an empty list
  gives a float array and `~` needs bools (reached through the per-session d of a session with no
  pinned windows). Fixed with an explicit bool dtype; regression test
  `test_empty_and_one_sided_inputs_give_no_effect`.
* **Expected width:** J1's per-window SD was 0.024 (normal) and 0.056 (late). With 24 windows a
  value, the 95 % half-width is 0.014–0.032, well inside the 0.10 margin either way.

**6. Boards at 17:41 (read-only):** J1's boots on all four, every one `0x0`, nothing running. Blue 2
did not answer; it is not part of J2.

**Where it lives:** `predictions/J2.md`; `analysis/hw_gain_pin.py`; `tests/test_hw_gain_pin.py`;
`experiments/channel24/plan_j2.txt`; node 4's runner.

---

# 2026-12-08 — J1 run and scored: no low join in 18; the registration's expected registers were the wrong cell's; post hoc, a late-start state at gain 59

**WHAT.** Mohamed: "i confirm and go" (boards untouched since W1aa). J1 ran as registered. Outcome in
`predictions/J1.md`, finding F149. Nothing was tuned, pinned or written.

**1. The run** (unit `authbc-j1`, private launcher; 13:04–13:48).
* Three sessions, launched and collected one after another.
* Every session: 26/26 windows on every board, all four reverted OK, 5 rejoins, 0 overran.
  * The rejoins took 26.1–26.2 s, done 33.1 s before their first G31 window.
  * Every join was in the session's Pi cell (one BSSID per session), `FIXED CCK_1M`, 3/3 peers.
  * 54 driver lines per session (6 joins + 16 read windows × 3).
* Boards on their registered boots and `0x0` before s1 and after every session.
* An operational check of each session (scratch, no states computed) was run as it was collected.

**2. Reads outside the registered set: checked against the source before use, as J1 requires.**
s1's reads gave 0x51B `0x09`, 0x514 `0x0e0a0e0a`, 0x63C `0x0e0e0808`, VO `0x97`, VI `0x5ea324` and
BK `0xa44f`, the same in all 162 reads of J1. The source trace (rtl8188eus `af3bf004`):
* **The slip.** The expected set came from the bench check, where the TP-Link *created* a cell
  (`start_create_ibss`). J1 *joins* the Pis' cell (`start_clnt_join`), whose beacons carry WMM and HT.
  * `rtw_joinbss_cmd` (`core/rtw_cmd.c:1462–1493`) then builds a WMM IE and an HT-cap IE:
    `qos_option=1`, `ht_option=1` in every join dump (the bench read 0/0).
  * **This morning's entry is wrong for the join path.** "Slot: IBSS ⇒ 20 µs" and "SIFS is fixed"
    hold only when the TP-Link creates the cell.
* **Slot 9 µs.** The join callback calls `update_capinfo(pmlmeinfo->capability)`
  (`core/rtw_mlme_ext.c:12697`). `capability` is set only by an association response
  (`:3267`), so it is 0 in IBSS, which takes the non-IBSS branch: 11n ⇒ short slot
  (`core/rtw_wlan_util.c:3087`). `SetBeaconRelatedRegisters8188E` also writes 9
  (`rtl8188e_hal_init.c:2656`).
* **OFDM SIFS 0x0e:** `HW_VAR_RESP_SIFS` (`rtl8188e_hal_init.c:4281`), whenever the mode is not exactly
  11g or 11bg.
* **VO 0x97: a misparse.**
  * The join's IE loop (`core/rtw_mlme_ext.c:14281`) matches the 4-byte WMM OUI on the driver's own
    rebuilt 7-byte *information* element.
  * `WMM_param_handler` copies an 18-byte *parameter* element from it with no length check
    (`core/rtw_wlan_util.c:1511`; the beacon path checks the length, `:2603`).
  * So `ac_param[1]` is the HT-cap's MCS bytes {0xFF, 0, 0, 0}: ACI 3 (VO), AIFSN 15, CW 0, TXOP 0.
    The AIFS is 15 × 9 + 16 = 151 = `0x97`.
  * VI and BK are never written and keep the chip's init values (`usb_halinit.c:679–680`).
  * BE gets 0x10 until Turbo EDCA's first run. Turbo EDCA's writes also overwrite the value its
    "restore" puts back (`rtl8188e_hal_init.c:4074`), so BE stays a Turbo value from then on.
* **Broadcasts are unaffected.**
  * In ad hoc, `update_attrib` takes the AP/mesh/ad-hoc branch (`core/rtw_xmit.c:1477`); the bc/mc
    entry's `qos_en=0` gives priority 0, the BE queue.
  * The ACM downgrade is only in the station branch (`:1500`).
* **Effect on J1: none.** Registers are not validity criteria, and these were constant, so they
  could not separate states.

**3. Validate-Results.** Expectations were written before scoring: shapes, the bands, and "a window
in 0.30–0.60 is inspected before use".
* **Scored once** (`hw_join_state.py --score s1 s2 s3`, capped).
  * A second run gave a byte-identical CSV (sha256 `f3c48ec32f1a799d…`).
  * Code, plan and kit hashes equal the registered prefixes.
* **Recount.** Four windows were recounted through `hw_overlap.window_rows`: s1 20 (77/115), s1 21
  (64/114), s3 04 (93/111), s2 16 (90/137). All agree.
  * The same script reproduced F148's p1 04 (85/108) first.
* **Inspected:** s1 window 21, share 0.561, the one window in the 0.30–0.60 zone.
  * All four boards sent 2 750 frames; the clock maps' SD was 3.9 and 8.1 µs.
  * Timed shares and losses match its normal neighbour (window 24).
  * The TP-Link simply started in pi-B's slot less often (90 same-slot against 121). A real
    measurement.
* **0x508 as registered:** `0x5ea42b` in all 108 G31 reads; `0x00a42b` only in R1–R3.

**4. Result** (registered; `predictions/J1.md`).
* 18/18 usable; 36/36 windows high; no changed join.
* Level: **not separated**, low rate ≤ 0.153 per join.
* Tracking: not testable (no low joins).

**5. Post hoc, after the outcome was fixed** (F149; hypotheses only).
* **The late group.** The registered secondaries (start gap, deferrals) split the joins:
  * 4 late joins: gap p50 53.4–54.5 µs, deferred 17–37 % per window;
  * 14 normal joins: 50.2–52.6 µs, 2–12 %;
  * both windows of every join on one side.
* **The gain.** The registered per-window gain 0xC50 was 59 in exactly the late joins and 56–58
  elsewhere, with no gradient below 59.
* **The gain is the weakest peer's signal percentage.** That was seen only when the RSSI file was
  read next: equal in 36/36 windows. Every peer read −41 in the late joins.
* **The committed sessions**, read last:
  * F148's high sessions: weakest peer −42/−43.
  * W1aa's run: −41, with pi-B at −36..−41.
* **Order matters here.** The split, the gain match and the RSSI link were each found by looking,
  in that order. Hence "hypothesis" and a separating test (pinned gain), not a claim.
* **Caught on the way.**
  * I first wrote "the gain changes only at rejoins". There are no reads in the J windows, so drift
    over ~2 min fits as well. Corrected in F149 and in the limits.
  * The registered level question has the same confound: rejoin and elapsed time go together in J1.

**Where it lives:** `predictions/J1.md` (Outcome), F149, `results/raw/j1_2026-12-08.csv`, sessions
in `results/hw/channel24/j1_2026-12-08/`.

**6. Failure report: CI red on the outcome commit (`f4bf2e63`, run 48056617794).**
* **Symptom.** `test_j1_rescores_to_the_committed_rows` failed on CI. Every count, class and verdict
  field matched. The float fields `gap_p10_us` and `gap_p50_us` differed in their last digits, for
  example 43.77995206823107 against 43.77995206785854 (about 1e-11 relative).
* **Root cause.**
  * numpy is not pinned: 2.5.0 here, 2.5.5 on CI.
  * The clock maps' `np.polyfit` (LAPACK) rounds differently in the last bits on the two.
  * My new test demanded bit-identical floats across machines: a wrong specification, not a wrong
    result.
  * The locally written CSV and its byte-identical re-run were both made on this machine, so they
    could not show it.
* **Fix.** The test now compares counts, classes and strings exactly and float fields to 1e-9
  relative, with the reason in the test. I checked that it rejects a changed count (121/122), a
  changed register value and a changed share.
* **Not changed:** the scorer, the committed rows, the verdict.
* Same class as this morning's CI failure: a property of the machine leaking into a comparison.

---

# 2026-12-08 — J1 registered: what sets the TP-Link's same-slot state at each join

**WHAT.** Mohamed: "test what sets the TP-Link's behaviour at each join" (F148's second lever).
Planned and registered: `predictions/J1.md`, `prereg-J1`. No J1 window has run.

**1. Desk check while planning** (read-only; the six committed sessions; `hw_overlap`'s
`timeline`, `scheduled_starts`, `resend_response`, with each Pi's send log as its schedule). It asked
whose behaviour changed between the short sessions and W1aa's run.
* **Per-window spread of F148's measure** (TP-Link same slot at pi-B's re-sends, waiting cases):
  * 0.62–0.89 in all 20 short-session G31 windows (t3's window 06 lowest, 77/125);
  * 0.15–0.23 in the run's four G31 windows, and 0.09–0.26 in all 20 of its 145 B four-sender
    windows.
  * Waiting cases per window: 104–137. The gap between the states is clean.
* **pi-B did not change.** The gap of an immediate re-send after its own frame was p10/p50/p90 =
  44/49/55 µs, pi-A's and pi-B's alike, in all six sessions.
* **The TP-Link did.** Measured: its start minus the end of the frame before it, when it had waited
  through that frame.
  * Median 51.3–53.4 µs in the short sessions, 54.5 µs in the run. Per window: 50.9–53.8 against
    54.4–54.7.
  * p10: 44.6–45.8 against 47.6 µs.
  * Its same-slot share at pi-A's re-sends fell less: 0.75–0.82 against 0.71.
* **A Pi never started in the same slot as another Pi's re-send** (0 of 725–917 waiting cases per
  pair and session; the Pi 3 makes no immediate re-sends). Only the TP-Link goes without a backoff after deferring.
* **Reading:** the state is the TP-Link's, about 2 µs in when it starts once the medium is idle.
  * This is close to the several-µs per-event error, but it is a shift of a median over hundreds of
    cases.
  * Exploratory: it is registered in J1 as a secondary readout, not decided on.

**2. The driver's source** (aircrack-ng/rtl8188eus `af3bf004`): what is set at a join, or later.
* **The BE register 0x508** is written at the join (`core/rtw_wlan_util.c:1536`, `WMMOnAssocRsp`).
  Without WMM: AIFS = SIFS + 2 slots = 50 µs; CWmin 15 (b/g mode) or 31 (b only).
* **Turbo EDCA** (`hal/hal_dm.c:370`) rewrites 0x508 every watchdog (2 s): `0x5ea42b` or `0x00a42b`,
  both AIFS 43 µs, chosen by whether the received bytes exceed 4× the sent ones.
  * It runs while the driver counts itself linked. In ad hoc, that needs more than two station
    entries (`core/rtw_mi.c:228`).
  * `dis_turboedca` only stops it. It does not restore the join's value.
* **CCK carrier sense 0xA0A** (`hal/phydm/phydm_cck_pd.c:156`): 0xcd or 0x83 by the minimum RSSI, and
  in the middle band by a hysteresis on the CCK false-alarm average. **Gain 0xC50:** DIG.
* **Slot** (`update_capinfo`): IBSS ⇒ 20 µs. **SIFS** is fixed (`update_wireless_mode`:
  `0x0a0a0808`).
* **The TP-Link's broadcasts use the BE queue** (`core/rtw_xmit.c:4313`; the high queue is AP power
  save only).
* **No single candidate fits the 2 µs shift on its own.** Turbo on/off would be 7 µs; HT's SIFS
  would be 6 µs. Hence a test that reads them all, not a guess.

**3. Bench check on the B+ alone** (about 09:30; on the LAN, the Pis untouched; the runner's join
on a cell of the TP-Link's own):
* driver reload 7.4 s; the join's 10 s wait done at 20.0 s; pings to absent peers (the worst case)
  done at 29.2 s.
* `read_reg` works, 9–14 ms per register. `mac_reg_dump` and `bb_reg_dump` take 117 ms each.
* `mstat` is not compiled in. The peer count comes from `all_sta_info`.
* Read outside a cell of peers:
  * 0x500 `0x2f3232`; 0x504/0x508/0x50C `0xa432`; 0x514 `0x0a0a0a0a`; 0x51B `0x14`;
    0x63C `0x0a0a0808`; 0xA0A `0x83`; 0xC50 `0x1c`;
  * `qos_option=0`, `ht_option=0`, Turbo-EDCA Enable.
  * All as the source predicts.
* Afterwards the TP-Link was left as the revert leaves it, and the B+ was on the LAN throughout.

**4. Design** (the plan approved by Mohamed): three sessions at W1aa's layout and powers. Each
session is R1–R4, two G31 windows, then five times `J J G31 G31`: 18 joins and 36 G31 windows.
* At each J pair node 4 rejoins exactly as at the session's start.
* It reads 11 registers, its peer table and Turbo EDCA's switch in every window, at 6, 13 and 19 s.
* It dumps the driver's whole state at each join.
* Verdicts and validity are in `predictions/J1.md`.

**Code.**
* `analysis/hw_join_state.py`, 36 tests: the plan, the classes and verdicts, the parsers against
  the runner, the runner's DRY schedule equal to the Pis', and known answers on all 24 committed
  G31 windows.
* **Node 4's runner** gains the rejoin, the reads and DRY. It now takes a window's senders from the
  plan's fourth column alone, which closes the "seen but not fixed" note of the entry below.

**Slip.** In one test I first wrote the 18-join bound as 0.15338. The value is 1 − 0.05^(1/18) =
0.15332; the test was corrected, the code was right.

---

# 2026-12-08 — CI failed on F148's commit: the reducers read a window's senders from whichever record came first

**WHAT.**
* CI run 47953686094 on `46ac0915`: 6 failed, 3 363 passed.
* All six failures were in `tests/test_w1aa.py`'s preflight tests (p1, s2, t2, t3), at
  `analysis/dsss_w1f.py:238`: `ValueError: invalid literal for int() with base 10: '1 25 1:600'`.
* Locally, and in CI on `828b7ac1` and `7d00bbde`, the same tests passed.

**ROOT CAUSE: two faults together.**
* **The data.** Node 4's kit on the B+ wrote its first window's (`00_R1`) `senders` field with
  the plan line's extra columns: `"1 25 1:600,2:auto,3:1100,4:auto"`.
  * Every session it ran has this: the four diagtp sessions and W1aa's pre1 and run.
  * The three Pis wrote `"1"`.
  * The raw files stay as they are.
* **The code.** W1d's, W1f's and S0's reducers took the field from
  `next(iter(ctr.values()))`, the record the directory listing happened to give first.
  * Locally that is a Pi's record. On this runner it was node 4's.
  * The two earlier green runs were luck of the listing order.

**Why no registered number was at risk.** The malformed field cannot be parsed, so a bad order
raises; it cannot give a wrong value. Every parseable record agrees in every committed session.

**FIX.**
* `dsss_three.senders_of` reads the records in node order and passes over one that does not parse.
  It raises if the parseable records disagree, or if none parses.
* The three reducers call it.
* **Verification against the old code:** every committed session was run through W1d's, W1f's and
  S0's readers before and after the change.
  * All 429 outputs that succeeded before are identical after.
  * The 18 that differ were already errors: sessions of the older kit, whose records carry no
    `senders` at all. They now fail with a clearer message.

**REGRESSION GUARD.** `tests/test_senders_record.py`, 7 tests:
* the malformed record in three orders;
* disagreement and no parseable record, each an error;
* the CI failure itself: diagtp p1 read with node 4's records listed first, giving the same rows
  as the normal order.

With the fix stashed, the guard fails.

**Seen but not fixed:** the kit's mismatch with the plan line's extra columns. It did not change
what node 4 sent: it is not a sender in `00_R1`, and the field is only a log.

---

# 2026-12-08 — desk study after W1aa: what changed between the preflight and the run, and whether the balance margin can hold every time

**Asked (Mohamed):** "Look into the TP-Link/pi-B overlap at the desk first", then "Also study if we
can increase the balance margin to be always in the safe range". The plan was approved with these
terms: desk only, after the fact, and every finding is a hypothesis for a registered test. No paper
or thesis text changes.

**Method.**
* **Code:** `analysis/hw_overlap.py`, with 18 tests in `tests/test_hw_overlap.py`.
* **Data:** the six sessions of 2026-12-07 at one layout:
  * diagtp p1 and s2, with the Pi 3 at 11 dBm;
  * t2, at 10 dBm;
  * t3, W1aa pre1 and the W1aa run, at 9 dBm.
* **Rows:**
  * `results/raw/overlap_desk_2026-12-08.csv`, the 24 G31 windows;
  * `results/raw/overlap_desk_2026-12-08_run_all.csv`, the run's 36 windows in which all four
    boards sent.
* **One clock.** The three Pis' receive times were mapped onto pi-A's clock by W1p's line, trimmed
  at 5 robust SDs.
  * The residual SD was 2.8–4.7 µs for pi-B and 7.3–9.8 µs for the Pi 3, well under the plan's
    100 µs gate.
  * Every frame some Pi received is placed. The shares placed were 99.3–99.8 % of pi-A's frames,
    96.1–97.6 % of pi-B's, 92.5–94.7 % of the Pi 3's and 99.0–99.9 % of the TP-Link's.
* **The TP-Link's schedule** was rebuilt from the kit's seed (`N·1000 + k`). Seed 2004 reproduces
  pi-B's own send log within ±22 µs, and a wrong seed misses by milliseconds.
* **Timing error at the frame boundary.** 7–9 % of the TP-Link's frames classed as half duplex at
  pi-A were received there, which cannot happen. That share is timing error at the boundary. Same-slot
  counts are not affected.

**Part A — what changed.**
* **The overlap separates the sessions completely.** TP-Link–pi-B overlaps per G31 window: 116–155
  in the 20 short-session windows against 39–47 in the run's four. Same-slot overlaps: 99–132
  against 27–36. The control pair, the TP-Link with pi-A, was unchanged.
* **An independent recount agrees.** It uses two monitors, a piecewise-median clock and no module
  code, and it gives the same same-slot counts in pre1 and the run (127 and 27). It is kept as a test.
* **Where the collisions come from: pi-B's immediate re-sends.** An immediate re-send is pi-B's next
  frame 40–60 µs after its own; there were 1 710–1 812 per session.
  * The TP-Link had a frame waiting at 25–28 % of them in all six sessions, since the schedules are
    identical.
  * Waiting, it started in the same slot as pi-B in 75–85 % of cases in the five short sessions,
    against 19 % in the run.
  * In the run it deferred instead, and went just after pi-B's re-send in 74 % of cases.
  * At pi-A's re-sends: 78–82 % against 71 %.
* **The losses.** The class decomposition reproduces every monitor's loss exactly. From pre1 to the
  run, almost all of each change is in this pair's class; what is left is within 0.4 points:
  * pi-B at the Pi 3 fell 3.21 points, and its TP-Link-overlap class 3.33 (the TP-Link wins there);
  * the TP-Link at pi-A fell 3.48, and its pi-B-overlap class 3.26 (pi-B wins there);
  * the TP-Link at pi-B fell 3.70, and its half-duplex class 3.33.
* **The state held for the whole 26-minute run.** In all 36 of its four-sender windows the
  TP-Link–pi-B same-slot rate was 5–18 per 1 000 TP-Link frames, against 36–48 in every short
  session's G31 windows. The TP-Link–pi-A rate was 18–60, rising with load.
* **The noise, measured properly.** A bootstrap over each session's four windows (seeded, 4 000
  draws) gives these 90 % intervals: pre1 1.087–1.191 and the run 1.669–1.924. Across the five short
  sessions the intervals lie between 1.087 and 1.543, depending on the Pi 3's power. None reaches
  the run's.
* **Not resolved: why the TP-Link defers in one session and not in others.**
  * A scratch measure (not kept) put its starts about 2 µs later in the run, after every Pi's frames.
  * The per-event timing error is several µs, so a carrier-sense threshold cannot be tested with
    these data.

**Part B — the balance margin.**
* **Every loss here is a collision decided by capture.**
  * Collisions between two Pis are seen only where the third Pi captured one frame. The rest leave
    both frames unplaced.
  * The hidden-partner test brackets each unplaced frame by its own sender's queue. It found a
    partner for 86–93 % of pi-B's and 97–99 % of the Pi 3's isolated unplaced frames, against a
    null of 19–23 %.
  * The partners are the ones the ≥ 4 dB rule predicts at the third Pi.
  * At the three Pis, the eight sender pairs 4 dB or more apart (R-window readings) lost in signal
    order. The ninth pair, 3 dB apart, is mixed.
  * **At the TP-Link the driver reports −41 dBm for every peer, so its captures cannot be predicted.**
* **Power moves losses only by moving a sender across another at some receiver** (W1z, F146).
  * The Pi 3's 11 → 9 dBm moved essentially one loss: the Pi 3's at the TP-Link, 3.7 → 6.2 %.
* **Step 7, the out-of-sample check: passed, but weak.**
  * Interpolating each sender's loss between the 11 and 9 dBm sessions predicts t2's spread at
    1.227. The measured value is 1.273, inside t2's interval of 1.191–1.353.
  * Beyond that range the model needs the TP-Link's captures, which are not observed. So, by the
    plan's gate, the grid of what-ifs over pi-A's and pi-B's powers was not run.
* **The bound** (`common_level_bound`).
  * The TP-Link read 6.68 % in pre1 and 4.12 % in the run; pi-B read 7.48 % and 5.31 %.
  * Even if pi-A's and the Pi 3's losses could be put at any common level, the worst spread over the
    two states cannot go below **√(7.48/4.12) = 1.347×**.
  * **Inside 1.5× is possible in principle, with 0.15 to spare. ≤ 1.25× is not possible unless the
    TP-Link's or pi-B's own losses move.**
  * The flips that would move them at the Pis need 10–15 dB. pi-B's is beyond its range.
  * Every other flip acts at the TP-Link's receiver, which is unobserved.
* **"Always" cannot be promised.**
  * One low-overlap session was seen in six, and other values may occur.
  * If the TP-Link–pi-B coincidences vanished altogether (a state not seen), the same arithmetic
    gives about 1.55×.

**The levers, each with what it would take** (step 10):
1. **Node 4's radio.** The TP-Link's response to pi-B changes between sessions, and no power setting
   removes that.
2. **The state.** It held a whole session, so it is set at the join or before. Its mechanism is
   unknown. A test would read the TP-Link's settings at the join over several sessions. That needs
   board time and a registration.
3. **The session design** (W1h's attempt-until-GO). The gate's G31 windows come first in the run, so
   a failed attempt costs minutes. The state also changes the A/P windows, so the registration would
   have to say how selecting on it could bias the crossings.
4. **Power.** At best the 1.347× bound, and only through captures at the unobserved receiver.

**Slips, caught by the tests:**
* A bootstrap test I wrote with a wrong premise (one sender's values did not average to the rest).
  The case was corrected, not the code.
* A relative `--out` path broke the CLI's last print, after the file had been written.

**Records:** F148 in `audits/model_provenance.md`; the W1 row in `OPEN_ITEMS.md`. Next is
Mohamed's.

---

# 2026-12-07/08 night — W1aa: the preflight GO at 1.120×, the same windows 1.763× in the long run

**Asked:** Mohamed's registration rule (`predictions/W1aa.md`, `prereg-W1aa` at `828b7ac1`): a
confirming preflight at the tuned powers, GO at ≤ 1.5×, the spread reported either way, no re-tuning.

**Method.** `analysis/dsss_w1aa.py` was written test-first. Only registered functions were composed:
W1f's node-4 rules, W1t's Pi checks, the preflight's rate rows, W1g's crossings. Its known answers
were:
* W1n s2: crossings 31.108 / 9.434, ratio 3.2973, background 0.004356, V5 1.495, gate 1.41;
* the four rounds' verdicts: p1, t2, t3 GO; s2 NO-GO on V6 alone.

The RETRY rule first used W1t's checks 3–5. The registered preflight (`hw_preflight.check`) also
requires check 2, the TP-Link's rate check, so the rule was aligned to it before registering.
**A slip caught before commit:** I wrote the capture-pair test's s2 and t2 dBm values from memory
(−57/−64, −56/−64). Read from the raw files they are −56/−63 and −57/−65. The test now carries the
read values.

**The run** (23:28–00:04, CI green first):
* The preflight read GO at 1.120×, every check held.
* The long run completed 52/52 windows on all four boards.
* **The gate read ABORT at 1.763×, and V5 failed at 1.710×: void.**
* Reported, not scored: ratio 3.2797.

**What the evidence says** (details in the outcome section of `predictions/W1aa.md`):
* The G31 windows of the preflight and of the run are the same windows, with identical seeded send
  schedules. Every link moved by at most 1 dB.
* The whole change sits in the TP-Link–pi-B pair, in the four losses that need the two to transmit
  at once. They overlapped less in the run.
* Each session is consistent across its four G31 windows. Over tonight's five short sessions (20 G31
  windows) the TP-Link lost 7.82–10.29 % at pi-A; in the run 5.20–6.11 %. The ranges do not
  overlap, so this is a session-level state.
* **The cause is not known.** The fresh join is a candidate (a new BSSID each session, and the
  TP-Link's driver reloaded).
* ⚠️ **My "±0.08× repeat noise" came from one pair of sessions** and Mohamed's rule rested on it. At
  one setting, three sessions read 1.178, 1.120 and 1.763×. This is the small-sample pattern again: a
  spread from two samples is not a noise estimate.
* **Window 43:** the TP-Link heard none of pi-B's first 1 092 frames while hearing the other Pis. It
  lies past the crossing, so it is reported only.

**Checks.** An independent recount from the raw JSON (no repo code) was first checked against W1n
s2's known answers. It reproduces every number of the run. The scorer re-run gives identical rows.

---

# 2026-12-07 evening — the TP-Link on the Pi 3 B+: a community driver built there, and 1.425 → 1.178× in three steps

**Asked:** after W1z, Mohamed moved boards and asked for quick balance checks; then "use the tplink on pi3
b+ … plan correctly to use it instead to try to balance the boards"; then "go with B, run the quick
steps". All of it unregistered; the registration that follows is `predictions/W1aa.md`.

**Three more checks with the B+'s own radio** (`diagbal_2026-12-07h/i/j`, one round each at W1t's start
powers): **1.488 / 1.569 / 1.970×**. Moving the B+ "closer to pi-A" raised its signal there by 1 dB. At 17:28
the B+'s links moved by at most 4 dB while pi-B's rose about 7 dB and Pi 3 → pi-A fell 14 dB; at 17:42
the B+–Pi 3 link fell 10–12 dB. Read after the fact, the loss
order followed **where each board ranks at each receiver** (loudest / middle / quietest): in the three
checks without near-ties, the boards loudest at two receivers lost least and a board loudest nowhere lost
most. The B+ was loudest nowhere in every layout tried.

**The TP-Link as the B+'s radio.**
* The in-kernel `rtl8xxxu` drives it on the B+, and lists **no IBSS mode** (managed and monitor only), so it
  cannot join the cell. The only route found: the community driver approved for Blue 2 (aircrack-ng/
  rtl8188eus `af3bf004`, F124–F125), built on the B+ (kernel 6.12.119, arm64). No `git` there: cloned in
  WSL, the commit verified, copied as an archive (sha matched both ends); `bc` installed for the Makefile.
* **The build failed once, on one line:** the Raspberry Pi 6.12 tree's `set_monitor_channel` takes a
  `net_device`, the driver's does not. Stopped and reported; Mohamed approved a three-line signature-only
  patch ("patch it and rebuild"); the callback is for monitor mode, which node 4 does not use. Rebuilt
  at `-j1` with `-k` so that any further error would show in one pass: none.
* **The first build (`-j2`) took the B+ past its 60 °C soft limit:** sticky `0x80000`, cleared only by a
  reboot, which Mohamed did. The `-j1` rebuild peaked near 54 °C. Lesson: compile on a Pi at `-j1`.
* Installed as on Blue 2 (`ifname=tplink0`, `rtl8xxxu` blacklisted), plus a NetworkManager drop-in that
  leaves it unmanaged; it comes up by itself at boot. Rollback: two files and the module out, `depmod`,
  `modprobe rtl8xxxu`.
* **The runner** `hw/channel/run_window_plan_tplink_pi.sh` (77b43454) is Blue 2's line for line but for
  the host: NetworkManager instead of iwd; a driver reload before the join instead of Blue 2's fresh boot;
  the B+'s throttle state in every window's counters; a mid-window `iw station get` of the Pis.
* **A timing trap avoided before it was hit:** the Pis' runner pings every node of the plan's `# nodes:`
  line 12 s after its own join and aborts if one is missing, while the TP-Link joins 40 s before the
  first window, about 80 s later. W1h/W1j's plans listed `1,2,3`; so does `plan_tplink_pi_tune.txt`.
* **Not usable: the TP-Link's own signal readings of the Pis** were identical to the dB in all 8 windows
  of a round (−40 / −42 / −41); the driver does not appear to refresh them in ad-hoc mode.

**The rounds** (`diagtp_2026-12-07/`; read by a scratch composition of registered functions whose known
answers it reproduced first: W1m tune2's checks and 1.584×, W1z step 1's 1.468×; every spread and loss
then recounted from the raw files by an independent script, identical):

| round | Pi 3 | pi-A | pi-B | Pi 3 | TP-Link | spread | verdict |
|---|---|---|---|---|---|---|---|
| p1 | 11 dBm | 7.08 | 7.68 | 5.39 | 6.72 | 1.425× | ADJUST |
| s2 | 11 dBm (bug) | 6.90 | 7.61 | 5.65 | 6.79 | 1.345× | NO-GO (V6) |
| t2 | 10 dBm | 7.22 | 7.98 | 6.27 | 6.65 | 1.273× | ADJUST |
| t3 | 9 dBm | 6.89 | 7.42 | 6.75 | 6.30 | **1.178×** | **TUNED** (21 of 21 checks) |

* **The TP-Link did what it was put there for, partly:** its signal rose 20 dB at the Pi 3 (now loudest
  there, 1.08 % loss) and 7 dB at pi-A, where it is still 11 dB under pi-B and loses 8.8–9.8 %.
* **s2 was my bug.** The series wrapper passed each step's powers to the reader but launched the same plan
  file, whose first window carries the powers the Pis set; the Pi 3 stayed at 11 dBm and the reader's V6
  caught it. Fixed: each step's plan is generated (`dsss_w1t.py --tune-plan` under the TP plan's header;
  at the start powers it equals the committed plan byte for byte), and the wrapper refuses a plan whose
  R1 line lacks the step's powers. The accident measured repeatability: the same setting read 1.425 and
  1.345×, about ±0.08×.
* Every TP-Link rate check 1 961.5–1 962.6 µs (W1m: 1 962.9–1 977.5); `rate_ctl` fixed at every join.

**The capture rule on these rounds** (W1x's definition, receivers limited to the three Pis because node 4
has no zero-address reading): **25 of 29.** **All four misses are one pair:** at pi-B the TP-Link is
louder than the Pi 3 by 4 / 7 / 8 / 11 dB and loses more (9.33 / 9.40 / 9.32 / 8.90 % against 6.25 /
6.87 / 7.14 / 7.17 %). Every other pair held, 15 of them with the TP-Link. Not explained.
⚠️ **A correction to what I told Mohamed:** I said the first miss's two signals were read by different
methods. They were not: every signal in these matrices is the receiver's zero-address reading mid-way
through the sender's solo rate window, the TP-Link's included.

**Where it lives:** the registration `predictions/W1aa.md`; the decision in `DECISIONS.md` (2026-12-07);
the driver facts in this entry and the private tools folder (patch, wrappers, launcher).

---

# 2026-12-07 — the afternoon's balance checks, then W1z: 1.340× at best, not tuned; the Pi 3 B held

**Asked:** after W1y, Mohamed: "test the balance now in quick manner, don't ask questions". Then he
worked on the Pi 3 B's power and moved the boards between checks. Then: "Can we make it fast then
fine tune". Record: `predictions/W1z.md`; F146 updated.

**The unregistered balance checks** (one round each at W1t's start powers; script
`run_diag_balance.sh`, private; data `results/hw/channel24/diagbal_2026-12-07*`):
* **13:43, stopped before any window.** The Pi 3 B read `0x50005` on the official supply: under-
  voltage now, continuously at idle. The launcher had started three boards; they found the B+
  missing, reverted and disarmed their timers on their own.
* **A new cable** gave four dips in 46 s at idle (not run). **Another original cable** dipped once at
  power-on (14:04) and held under a staged load check.
* **Six checks, 14:10–15:17:** 3.146 / 1.614 / 1.622 / 1.945 / 2.464 / **1.420×**, each after a
  change Mohamed made. Every one was formally a NO-GO on the Pi 3 B's sticky bits from its power-on
  dip; every other check held. The B+'s links moved by up to 19 dB between checks; handling a board
  moves its links by more than tuning can.
* **A method change, stated:** the first check after a fresh boot would have hidden F129's fast
  round behind the sticky-bit NO-GO, so the diagnostic script repeats a round that shows the
  post-boot rate, not only a RETRY verdict.

**W1z (registered).**
* Mohamed soft-rebooted the Pi 3 B at 16:03 (my own reboot command was refused by the session's
  permission check, and was not worked around). Boot `bcf298c2`: `0x0`, load check 30 of 30.
* Not TUNED in six steps: **1.468 / 1.544 / 1.398 / 1.505 / 1.501 / 1.340×.** No RETRY (pi-B was
  warm; my 80 % expectation of a RETRY had ignored that F129 follows the cell's creator, as W1w had
  already shown).
* **The Pi 3 B held `0x0` in all 48 windows.** Every other check held.
* **(b) ≥ 4 dB rule: 70 of 70** (139 of 139 pooled).
* **Why it did not tune** (after the fact): pi-A reached its floor at step 3, and pi-B's 14 → 10 dBm
  took it across no other sender at any receiver, so nothing changed but round-to-round variation.
  The B+ loses 9.08–9.75 % at pi-A, where it is 14–25 dB below the others.

**Method notes.**
* All numbers generated from counts and cross-checked against the kit (36 of 36 losses, 6 of 6
  spreads); re-runs identical. Three wording errors in the first outcome draft were caught against
  the tables before commit (a 4–7 dB that was 4–5, a 16–25 dB that was 14–25, two re-rounded ranges).

**Left open (Mohamed):** whether the four-Pi arm goes on. If it does, the remaining gap is the B+ at
pi-A, a layout question, not a power one; the rule's six steps cannot move it.

---

# 2026-12-07 — W1y: W1x's layout again; not tuned, a second charger failed, F147 and the ≥ 4 dB rule held

**Asked:** Mohamed changed the Pi 3 B's charger and cable: "reboot it and try again". The layout is
W1x's, unchanged (his answer). Record: `predictions/W1y.md`; F146 and F147 updated.

**Before registering.**
* **The charger change cut power to pi-B and the Pi 3 B** (no shutdown record on either; new boots at
  11:25 and 11:26). That cleared the Pi 3 B's sticky bits, so the soft reboot he asked for was not
  done, and he was told why.
* The Pi 3 B read `0x0` at all 30 readings of the staged 1 / 2 / 4-core load check.

**What was registered, and why.**
* (a) **W1x's three-board balance** (1.083×, found after the fact) now needed its own registered
  check (the rule for corrected or after-the-fact readings).
* (c) the ≥ 4 dB rule again, and (d) F147, which W1x could not test.
* (e) link drift between two sessions in one layout, without a prediction: a null for single links.

**What happened.**
* RETRY first (F129), then five ADJUSTs and **a NO-GO at step 6: the Pi 3 B dipped for 6 s inside
  its own solo window** (R3, 8 dBm, 12:43:13–19), 1 h 17 min after boot, on the second charger.
  Step 6 read 2.152×, so there was no session either way.
* **Not tuned: 2.007–2.163× over six steps**, the B+ weakest in every one.
* (a) **1.259×, weakened** (held at ≤ 1.25×). It widened to 1.74× as the rule turned the Pi 3 down.
* (c) **Held, 49 of 49** (69 of 69 with W1x). (d) **Held: 3.125 dB/dB** (pi-B 1.00).
* (e) Links moved −10..+4 dB with nothing moved; pi-A → Pi 3 read −44 / −34 / −43 in W1w / W1x / W1y.

**Method notes.**
* **A clean-tree trap.** The first clean suite was built with `git archive` and failed 16 tests:
  registration tests run `git show <commit>:<path>`, and the copy has no `.git`. Read from one
  failing test before acting; rebuilt as a `git worktree`; 3 325 collected, green.
* **`gh run list --commit` needs the full sha.** With a 12-character prefix it returned nothing and
  the CI watcher failed at once; the run was found by listing and watched by id.
* **(d)'s three equal slopes (25/8 at each receiver) were checked by hand** before they were
  reported: the readings happen to give the same weighted sum.
* **Every number in the outcome was generated from counts** (one rounding), the tables included, and
  cross-checked against the kit's `tune.csv`: 28 of 28 losses, 7 of 7 spreads.
* **The clean run of the outcome commit failed one test, recorded here, not hidden:**
  `test_contention_hw.py::…on_the_loopback`, at `assert … 95 <= sent["sent"] <= 100`: the sender
  sent fewer than 95 of 100 frames in its 1 s window. The commit changes no code.
  * Run alone it passed.
  * The sender sent 100 of 100 in 15 runs unloaded and in 15 runs with 32 busy loops on 16 cores.
  * Its loop sends overdue frames at once after any delay, so it loses frames only if the whole
    process pauses for more than about 50 ms across its 1 s deadline. CPU contention does not do
    that; a pause of the WSL VM would. That is a hypothesis, not shown: the run kept only the tail
    of its output, so the count is not known.
  * It is the second time this test has failed under load in a clean run. The first, on its
    receive count, was a race with the receiver's bind (above, the U-F entry).
  * **Not fixed:** the fix is a change to the test's timing assumption, which is Mohamed's to
    decide (Law 3: no widened tolerance). The next clean run decides the push.

**Left open (Mohamed):**
* the Pi 3 B's power path: two chargers have now dipped inside a window;
* its reboot, to clear the sticky bits;
* whether to go on with the four-Pi arm. Six series have not tuned with the B+ where it is.

---

# 2026-12-07 — W1x: pi-B raised and moved out; NO-GO on the Pi 3 B's power, and the ≥ 4 dB rule held

**Asked:** after W1w, Mohamed had pi-B rebooted ("reboot pi b now"), then moved it about 50 cm
higher than the square and 30 cm diagonally out from its corner: "test the setup again". Record:
`predictions/W1x.md`; F146 and F147 updated.

**What was registered, and why.**
* (a) pi-B's link change **net of drift.** The drift was learned in W1w: links a change did not touch
  moved by −4..+7 dB. Unmoved boards gave R between −5.3 and +4.7, so the band was set at ±7.
* (c) the ≥ 4 dB rule, fitted after the fact in W1w, now registered.
* (d) F147, registered for its first out-of-sample test.

**What happened.**
* RETRY first (F129; pi-B fresh), as expected.
* Step 1 read **1.923×**, the lowest first step of the four-Pi series. pi-A, pi-B and the Pi 3 lost
  4.98–5.39 %; the B+ 9.58 %.
* **Step 2 was a NO-GO.** The Pi 3 B's new adapter dipped for 4 s inside the last G31 window
  (kernel log, 02:41:23–27). It had passed a staged load check and W1w's 48 windows at `0x0`.
* (a) R −4.7 dB, not separable. The change sits on pi-B ↔ Pi 3 (−11 / −12 dB), but an untouched
  link rose 10 dB.
* (c) **Held, 20 of 20** (a small sample). (d) Not applicable (two powers).

**Method notes.**
* **A date rollover** was caught at planning: the series script's default date was the only date in
  the tools, and it was set to the new day.
* **The kit's "usable 3/4" was checked in the code before it was described.** It gates the balance
  check; it does not drop the window from the spread. The spread without that window (2.198×) is
  reported beside it.

**Left open (Mohamed):** the Pi 3 B's power supply (a known-good supply or a shorter, thicker cable),
then its reboot to clear the sticky bits. Then decide: another attempt in this layout, three Pis, or
stop the four-Pi arm.

---

# 2026-12-06 — W1w: the B+ rotated 90°; no session, and F146's capture rule weakened out of sample

**Asked:** Mohamed fixed the Pi 3 B's power and rotated the B+ 90° counter-clockwise: "try again".
The Pi 3 B, rebooted with his approval, still showed a 6 s under-voltage at start-up, so he changed
its adapter. It then read `0x0` from boot and under a staged 1 / 2 / 4-core load. Record:
`predictions/W1w.md`; F146 (updated), F147.

**What was registered, and why.**
* **(a) Did the rotation close the B+'s gap?**
* **(c) F146's capture rule, on data it had not seen.** F146 came from after-the-fact counting, and
  a corrected or newly found reading is used only after a fresh registered check.

**What happened.**
* No RETRY (only the Pi 3 B was cold; pi-B, which creates the cell, was warm). Every check held in
  all six steps. **Not TUNED in six steps** (2.19–2.81×).
* **(a) No change: 22.5 dB.** The B+'s links moved −5..+2 dB, inside the −4..+7 dB that links it
  did not touch moved by between the two series.
* **(c) Weakened: 19 of 24 (79.2 %).** Every miss was a pair of senders 1–3 dB apart at that
  receiver, and none of the four discriminating cases followed the local order. F146's 8-of-9 did
  not replicate.

**What was learned, after the fact (stated as such in the record).**
* Every sender pair ≥ 4 dB apart lost in signal order, over all four series: 202 of 202. A single
  RSSI reading carries 3–7 dB of noise, so near-tie orders mean little. This threshold is fitted;
  it needs its own registration.
* **F147:** the Pi 3 B's output falls about 3 dB per commanded dB, so a 1 dB step of the rule
  overshoots it. Seen because the rule stepped it over 5 dB for the first time.

**Method notes.**
* **The recount script was checked against W1v's recorded numbers before W1w ran** (3.008×, the
  four losses, the 24.5 dB gap, −61.3 dBm): exact.
* **A unit-name trap repeated:** the first wait on the clean suite watched `w1w-fast`, not
  `authbc-w1w-fast`, and "finished" at once with Result=success. Caught by listing the units.
* **A plan hash that changes at every step** looked like a plan change. It is the tune plan with
  that step's powers written in; the same powers give the same hash in every series.

**Left open (Mohamed):** the B+'s gap survived a move, a new setup and a rotation. The options are
to swap the B+ for another board, to drop it and run three Pis, or to stop the four-Pi arm.

---

# 2026-12-06 — W1v: the four Pis on a couch, 45 cm up; no session, and why power cannot balance them

**Asked:** Mohamed rebuilt the square on a couch, the boards 45 cm up with the cables managed, in
W1t's corner order, without Blue 2: "test and evaluate this setup ... then give me insights".
Record: `predictions/W1v.md`; F146.

**What happened.**
* All four Pis had been unplugged for the move, so the first preflight was a RETRY (F129), as
  expected.
* Step 1 read 3.008×, no better than W1t or W1u, although every link was 8–26 dB stronger.
* Between step 1 and step 2, outside any measured window, the Pi 3 B went under-voltage. Its
  sticky bits ended the series at step 2 (NO-GO on V1). Its power path in the new setup is the
  suspect.

**The insight came from putting the three series side by side.**
* Each receiver's losses follow the order of the signals there: 55 of 56 receiver-steps.
* The B+ sits 14–30 dB below pi-B at the receivers both reach, in both directions.
* So no power rule within the kit's 10 dB range can balance these four boards. The lever is the
  B+'s antenna path.
* **A check that mattered:** the rank match alone could have come from a sender-level effect
  (pi-B loud everywhere, the B+ quiet everywhere). Only the receivers where the local order
  differs from the overall order separate the two, and they followed the local order (8 of 9; the
  ninth is a tie).

**Caught before committing:**
* the kit stores RSSI as text, so a sort compared strings until the values were cast;
* a filter meant to drop the RETRY preflight from one count did not apply. The count was redone
  by hand (55/56, not 59/60);
* three ranges in the outcome draft were wrong: the link gains (8–26 dB, not 13–19 or my
  "10–25"), the board averages (16–24 dB), and the rate checks (0.6–2.5 %). All were recomputed
  from the matrices.
* **Found after the commit:** the RETRY filter looked for "RETRY" in `tune.csv`, where it never appears. W1v's RETRY
  preflight stayed in the B+ gap and board means (22.0 → 22.2 dB; board means moved 0.1–0.2 dB). Corrected in place
  with a visible note; RETRY is now read from `step.log`.
* **One slip:** a launcher excerpt shown during planning included a line with Blue 2's sudo
  password, in the tool output only. Output of private tools is now filtered for such lines.

**Left open (Mohamed):** fix the Pi 3 B's power path, then either a short registered check of the
B+'s antenna path (rotate or swap it, R1–R4 only), or stop the four-Pi arm.

---

# 2026-12-06 — W1u: W1t in a new layout (the B+ 25 cm from the centre); no session

**Asked:** after W1t, Mohamed moved the B+ in toward the centre ("about 25 cm" from it). The B+ and
the Pi 3 are on neighbouring corners, and pi-A is diagonal to the Pi 3. Record:
`predictions/W1u.md`.

**Method.**
* W1t's code, plans, rule and score were reused unchanged, from the same start powers. So step 1
  compares directly with W1t's step 1.
* The thresholds for the discriminating reading (the Pi 3's loss) were sized before registering,
  from W1t's raw per-window losses. They were recounted at full precision after a first pass on
  one-decimal values gave a slightly wrong SD (0.5 against 0.42).
* **The CI wait was dropped for this run, at Mohamed's question.** W1u adds no analysis code, and
  the clean-worktree suite had passed. CI passed one minute after the series started, before its
  first window. The rule is now: wait for CI before board time only when a registration adds
  analysis code.

**What happened.**
* Not TUNED in six steps (2.68–3.01×). Every other check held, and all boards reverted.
* After step 1, the matrix showed the Pi 3 ↔ pi-A link 12–14 dB stronger than in all six W1t
  steps, although neither board had moved. Mohamed confirmed nothing else changed. That broke the
  premise of the registered reading (c): the Pi 3's small improvement came only at pi-A.
* The B+'s own links barely moved, by 3 dB or less.

**Caught before committing:** two values on a rounding edge (11.3455 and 8.8455) had been written
as 11.4 and 8.9, read from a two-decimal printout. They were recomputed from the counts.

**Left open (Mohamed):** a registered sniffer test of the post-hoc pattern at the Pi 3's 8 dBm, or
an end to the four-Pi arm.

---

# 2026-12-06 — W1t: W1j on four Pis with a Pi 3 B+; no session

**Asked:** Mohamed got a Pi 3 Model B+ (2026-12-05) and chose "four stations at 2.4 GHz with the
sniffer", then "Repeat W1j on 4 Pis". Record: `predictions/W1t.md`; F145.

**Bring-up (2026-12-05/06).**
* The B+ runs the Pi 4s' radio firmware byte for byte (BCM4345/6, 7.45.265).
* **Two power adapters were weak:** the one sold as official, and Blue 2's. The board read
  under-voltage on both. Swapping adapters fixed every Pi (`0x0`); Blue 2 kept the weakest.
* **A slip of mine:** a CPU load test meant to check the supply took the B+ off the network. Its
  busy loops survived `kill $(jobs -p)` inside `sh -c`, on a board that was already
  under-voltage, and Mohamed had to replug it. Since then:
  * each load process gets its own `timeout`;
  * no board showing under-voltage is load-tested.

**Before registering.**
* **The kit's helpers were run on the B+ by hand,** piped over ssh so nothing was written to the
  board: frame burst, RSSI, the `auto` power line.
* **The parsers were run on V1b's real files,** not only on synthetic sessions. That showed the
  kit's per-peer RSSI equals the zero-address reading in ad-hoc mode, so it is not per peer. The
  geometry record became the R1–R4 matrix, from the single-sender windows.
* **The TP-Link is down between captures,** so it sends nothing during preflights.
* **The clean-worktree suite failed once,** on the pick-up guide's stated count: 3291 fast tests
  against 3320 collected, the 29 new ones. Fixed in the guide in the registration commit.
* The series driver's four branches (RETRY, two RETRYs, six ADJUSTs, NO-GO) were dry-run with stub
  boards before any board time.

**The series (06:46–07:26): no session.**
* Six preflights, every one failing on balance alone: 3.109 / 2.822 / 2.747 / 2.737 / 2.862 /
  2.758×.
* The B+ was the weakest sender throughout, at full power; pi-B the strongest at every power from
  `auto` to 10 dBm. Its loss did not follow its power.
* An independent script reproduces all six spreads and 24 losses exactly.

**My first draft of the outcome had two wrong ranges and a wrong reference,** found by checking
each sentence against the per-step tables before committing:
* "pi-A hears the B+ 2–3 dB above the Pi 3": it is −1 to +5 dB, step by step;
* "pi-B hears the Pi 3 3–5 dB above": it is 2–5 dB;
* F145's first draft said the Pi 3 B's long cycle dated from W1d. In W1d it was 3.8–5.5 ms, a
  different regime.

I also first read the per-receiver losses as "mixed" against a hidden-pair hypothesis, then as
fitting it. Both readings fit plain capture too, so the outcome states the hypothesis as untested
and names the measurement that would separate the two (F141's start-offset criterion, with the
sniffer).

---

# 2026-11-30 — Mohamed's amendments; a bug in the matched event simulation (failure report)

**Asked:** the amendments of 2026-11-30 (DECISIONS): the 45 cells are development evidence; register
the fixed form (U-M1, ±10 %); state the countdown assumption and add an early-countdown variant.

**Failure report — `authbc.sim.dcf_matched`, a stale post-backoff counter.**
* **WHAT:** adding the early-countdown variant, the new slot histograms showed *legacy* frames
  carried over a busy period starting in slot 0: 2.1 % of them under H-post, 9.8 % under H-all
  (three Pi 4s, u = 0.5, 60 seeds). Under the legacy countdown a carried-over counter is at least 1,
  so this cannot happen.
* **CONTEXT:** commit 41718ddb, the simulation of the 2026-11-29 desk check.
* **REPRO:** a traced copy of the loop, seed 1: station 1 sends, draws a post-backoff counter of 0,
  has no frame; another station starts exactly at the end of DIFS (slot 0, common under H-all).
* **ROOT CAUSE:** the freeze step expired a post-backoff counter only when a whole slot had passed
  (`if elapsed > 0`), so a counter of 0 met at the end of DIFS survived as a stale 0. The station's
  next frame, arriving during the busy period, queued behind it instead of drawing a deferral
  counter, and went out in slot 0 of the next idle period. A second path: a frame arriving inside
  the detection window δ behind a post-backoff that had already run out waited for it, where the
  simulation's own rule makes a station with no counter send (it cannot sense the start).
* **FIX:** a post-backoff counter with no frame expires whenever it would have started before the
  medium was sensed busy (start < first + δ, the sender rule's threshold); a frame arriving in the δ
  window behind an expired post-backoff is treated as having no counter.
* **REGRESSION GUARD:** `tests/test_dcf_matched.py::test_a_legacy_leftover_never_starts_in_slot_zero`
  (two post shapes × two deferral draws); it fails on the old code in all four (13, 71, 6, 7 frames).
* **EFFECT:** many-station cells move by under 1 SE; few-station cells by 0.6–5.4 SE, more loss. The
  committed development range 0.92–1.18 (45 cells) becomes 0.857–1.072 (75 cells, five readings).
  At three stations and u ≈ 0.5 the few-station form is now optimistic by 10–14 % under every
  reading, the standard rule included (FS itself): U-FS found the same against ns-3 at N = 3,
  u = 0.5 (−9.3 %, −11.9 %). The bug had hidden it. The first form's recorded 1.18–1.29× stays as
  measured; against the corrected simulation it is 0.94–1.29×.
* **A second artefact withdrawn:** at δ = 15 µs the old simulation had every rule over-predicting
  (up to 27 %), read on 2026-11-29 as a fault of (G5)'s window term. The bug's second path
  suppressed collisions of frames arriving inside the window, more of them the wider it is; with
  the corrected simulation every reading is within 0.94–1.07 there.
* **Two method choices changed on the way, both before any registered run:**
  * *The early countdown's raw counter.* The plan had "q₀′ at zero, flat above" to keep C1's
    observed shape; for the Pi 3 that needs q₀′ = (25 q₀ − 1)/24 < 0 (its measured zero share,
    3.4 %, is below its 4 % per slot). The raw counter is instead C1's shape raised one slot,
    whose observed shape is C1's exactly, for both radios.
  * *C2's fit check.* As first written, a histogram that separated no pair of readings beyond the
    simulation's noise got a threshold of 0 (the Pi 3's), so every observation would have read
    "none fits"; and total variation over 25 sparse slot bins is mostly sampling noise. The fit
    check now uses coarse bins and the Pi 4 histograms only; the likelihood still uses every
    histogram, slot by slot. A Pi 3 counter preempted during its longer wait keeps its value, so a
    few of its frozen frames are in slot 0 under the legacy countdown too: "a legacy leftover is
    never in slot 0" holds only for a station whose wait had ended.
* **U-M1** (registered `97708268`, tag `prereg-UM1`, before any run): 64 of 64 held, 0.901–1.086.
  The closest call, the trio at 78 frames/s under H-post early (0.9008), held by less than the
  simulated mean's relative standard error (1.4 %); fresh seeds 181–240 give 0.937. Recorded as
  scored; the predictions/README index also gained UJ, UD2 and V1a, missing since 2026-11-28.
* **Plan's stop rule met** (early variant beyond 10 % in development: 0.857 at three Pi 4s, H-post
  early, u = 0.5): reported to Mohamed before anything is registered.

---

# 2026-11-29 — the hardware-matched model: the window check, the survey, the derivation, and a desk check whose first form failed

**Asked** (Mohamed): check whether the Pi's window can be set; if it is a blocked road, a separate
model that matches the hardware, from a proper literature survey, every formula with its reference.

**The window is a blocked road** (read-only): `iw` 5.19 sets only queue limits; the RPi kernel's
`brcmfmac` has no `set_txq_params` and only reads `wme_ac_sta`; the backoff is in closed firmware.
Nexmon is not proposed. Recorded in DECISIONS 2026-11-29 and OPEN_ITEMS U9.

**The survey.** Protocol first (`docs/reports/2026-11-29_matched_model/survey_protocol.md`).
Semantic Scholar refused automated access (429), so OpenAlex. 440 works logged one by one in
`survey_log.csv`, 38 included. Eighteen full texts were behind paywalls or bot checks (HAL's was
not circumvented); Mohamed downloaded them. Two works already cited in the model report (Bazzi
2016, Hu 2020) had been screened out by title; they are included now, with the correction stated
in the log. **Prior work found on the way:** the busy-medium share of (G5) is Hassan et al. 2011's
Eq. 6, earlier than the Sepulcre 2022 we credited; the report was corrected (Mohamed's choice).

**The derivation** (`src/authbc/models/matched_station.py`, 26 unit tests): a collision kernel
from Tinnirello and Bianchi's per-cycle model, with times in place of whole-slot offsets; with the
standard rule it is (G5) and (G25) to 1e-12, and the few-station form differs from FS only in the
tie per count (Mohamed chose the exact form; at N = 3 the gap is exactly 1/W).

**The desk check** (`analysis/matched_check.py` against a new event simulation,
`src/authbc/sim/dcf_matched.py`, which shares no code with the model).
* **The first run used 30 seeds of 60 s and was too noisy at the lowest losses:** the trio under
  the standard rule gave 0.140 % at 52 frames/s and three Pi 4s 0.178 % at 53.6, the same rule and
  nearly the same load; sixty seeds gave 0.155 and 0.165 %, the first thirty 0.140 and the next
  thirty 0.171. The check now runs 60 seeds of 120 s. *Small-sample means again.*
* **The first form failed under H-all:** model over simulation 0.98–1.24 (few) and 1.18–1.29
  (many), where the standard rule and H-post sat within ±10 %. Kept as
  `results/raw/matched_check_unsplit.csv` (30 seeds; its model column is the first form).
* **Cause, found before changing anything:** an instrumented copy of the simulation counted the
  co-waiting frames (K) and split tie losses by where the colliding counters were drawn. Under
  the standard rule the two kinds tie equally (0.71 vs 0.70 % at 30 Pi 4s, u = 0.5); under H-all
  4.73 vs 0.54 %. A counter left from an earlier busy period is never zero (a counter at zero
  sends), so a fresh draw of zero cannot tie with it: κ against leftovers is (1 − q0)/(W − 1) =
  0.041, not Σp² = 0.237. Tinnirello and Bianchi's model uses the counter carried into the cycle
  (§III-C Eq. 2; Case 2). The split is now counted by the simulation itself (`tie_same`,
  `tie_other`; no random draw added, the losses bit-identical).
* **A second, smaller miss found on the way:** at three stations (G4)'s split put 11–22 % of the
  co-waiters in other busy periods where the simulation showed 2–10 %. With periodic sources the
  station that made the busy period does not send again within the wait, so a different-period
  co-waiter needs a third bystander: share (m − 1)/m. The first form had matched at N = 3 only
  because two errors cancelled (too few same-period, too many different-period co-waiters).
* **After the fix:** every cell within 0.92–1.18 (the 1.18 is FS with the standard rule, at 0.15 %
  loss); under H-post and H-all within 8 %. Under H-all the many-station form is optimistic by up to
  8 % at u = 0.5. A mean-only form (geometric draw, Calì 2000) gives 0.54–0.83 under H-all: the
  shape matters. At δ = 15 µs every rule over-predicts, the standard one too: the window term of
  (G5), not the kernel. *(Withdrawn 2026-11-30: an artefact of the simulation bug, F143; with the corrected
  simulation every reading is within 0.94–1.07 at 15 µs.)*
* An independent recomputation by hand matched the module to 6e-13; fresh seeds 61–120 gave
  1.952 ± 0.013 % against 1.929 ± 0.015 %.

**Lost and recovered.** The machine rebooted at 15:59 and /tmp was wiped, with the 22 open PDFs
fetched to scratch and their URLs. Re-fetched through OpenAlex into `docs/literature/matched_survey/`
(held, git-ignored); two IEEE Xplore copies could not be fetched again (bot refusal, not
circumvented). Nothing in the repository was lost. Manifest:
`docs/reports/2026-11-29_matched_model/HELD_LOCALLY.csv`.

**Where it lives.** The document `docs/reports/2026-11-29_matched_model/matched_model.tex` (16 pages,
`build.sh`; numbers by `analysis/matched_numbers.py`, checked by `tests/test_matched_document.py`).
**A proposal:** nothing registered until Mohamed accepts the derivation.

---

# 2026-11-05, night — the boards, W1d's S0, and a stop

**Asked:** set up the boards; "use a channel that does not overlap my home Wi-Fi after
surveying"; then "continue" (run the 3-radio campaign).

**The boards.**
* Both Blues' factory hotspot broke iwd's scans, and their saved network had the wrong SSID
  case. Both were fixed; the hotspot is disabled with Mohamed's approval.
* The Blues proved to have no ad-hoc mode (F120), so W1c gave way to W1d: three radios on
  channel 11.
* A one-window probe of the kit was clean and is disclosed in W1d.

**S0 ran and stopped the campaign.** The Pi 3 failed the rate check: 4.7–5.0 ms where 1.9–2.6
was required. The registered stop rule applies, so S1 was not run. Diagnostics then ruled out,
in turn:
1. the CPU (idle while the sender fell behind);
2. power save and Bluetooth (an A/B run, whose last repeat was the slowest);
3. what was left: a limit inside the radio that tightens with sending and relaxes with rest.
   Predicted before the run that if it were heat-like, a rested board would start near 250/s
   and decay; it started at 266/s and fell to 183/s.

**What failed, and the lesson.**
* **The sniffer was never tested against a known source before the session.** Both Blues
  captured 0 frames through S0. Two later checks against the router's beacons on channel 1 also
  gave 0. It cost nothing scored, because the sniffer was "reported, not scored", but a kit part
  is not ready until it has seen a frame it must see.
* A diagnostic on a Blue had no deadman, and its Wi-Fi took about six minutes to come back. Every
  board job now gets one.
* Twice a cleanup pattern (`rm -f diag*`) deleted the diagnostic script it was meant to keep.
  Each time this was caught by the launch failing.
* Launching with `cd && nohup … &` over ssh hung the ssh (the known trap). `systemd-run` returns
  at once.

**Record:** `predictions/W1d.md` outcome, F121, `results/hw/channel24/`, Q15.

**Afternoon: F121's reading withdrawn (F122).** Mohamed moved the Pi 3 beside the Pi 4s, unplugged
one Blue and asked for the tests again. Unchanged, the Pi 3 ran at 2.45–2.51 ms and held 422–454 frames/s with no decay. I had
expected the opposite and said so before the run. My three diagnostics had varied only the
board's own settings, so they could not clear the room. I placed the cause inside the radio from
two decaying sequences that shared one unknown condition. **Vary one thing outside the board
before you blame the board.**

**W1e (F123).** Q15 was answered, and the registration was committed, tagged and pushed before the
session. A first commit had gone in on a failing test, because `pytest | tail` hides the exit code.
The cause was harmless: the uncommitted W1e tests changed the collected count. Since then, gates
read exit codes, never pipes. The session ran valid, with 11 of 12 points in band.

While it ran, Mohamed plugged a USB adapter into the PC and then powered a Blue. Both events are
disclosed with their windows. I could not reach the Blue on the LAN: it was on the PC's USB link,
and it was Blue 2, not Blue 1. Its radios were quieted over USB before the last rate check.

**The TP-Link (F124).** Building the community driver was blocked by the permission check:
external kernel code, as root. That is Mohamed's call, so the kernel's own driver was tried first.

Ad-hoc mode is refused while the interface is down and accepted once it is up. On the Blue, a boot
with the adapter attached can give the Blue's own radio the name `wlan1`, and DHCP was bound to
`wlan0`. It is now matched by MAC address (`/etc/systemd/network/05-authbc-ti-radio.network`).

Two probes followed. They showed that the adapter joins and receives, but broadcasts far faster
than 1 Mb/s, and that the kernel driver's rate setting does not reach broadcasts. A cycle of
1 666 µs equal to 1/600 s was the clue: a sender that never saturates shows only its offered rate.

**Evening: the community driver, probe 3, and a freeze (F125).** Mohamed: "do it". The driver was
built on Blue 2 at a pinned commit and probed. **The TP-Link now saturates at 1 963 µs**, inside
the band and within 1 % of the Pi 4s, and waits rather than drops. It took five slips to get
there, each caught:
1. **A file I said was written was empty.** At 14:40 I reported the Blue's MAC-matched network
   file as in place. It was empty until 15:37, because `printf … | (echo pw | sudo -S tee …)`
   made sudo's password and the file's content share one stdin. Root files are now written with
   `sudo -S sh -c "printf … > file"` and read back.
2. **A udev rename lost a boot race.** iwd had the adapter up 6 s before udev reached it, and a
   link that is up cannot be renamed. The adapter took the home Wi-Fi. The driver now names it
   itself (`ifname=tplink0`).
3. **I assumed the driver's folder name.** I had read the source for the write format but took
   the folder as `rtl8188eu`; it is `8188eu`. Read every path from the source too.
4. **I deployed the Pis' probe folder without `revert_adhoc.sh`.** The reboot deadman recovered
   both Pis 10 minutes later, at no cost to any window. Launches now check every file the session
   script calls.
5. **Blue 2 froze when its revert took the adapter out of ad-hoc mode.** Then, on four restarts,
   iwd's start raced the Blue's own radio and never connected it, so it looked like one long hang.
   * Mohamed's USB cable gave a serial console.
   * The log's lost tail (177 bytes, exactly the three lines after window 03) placed the freeze in
     the revert.
   * The iwd race is fixed and verified by a reboot. The freeze itself is not yet explained.

**Lesson:** a board with no running watchdog and a fresh out-of-tree driver needs a way back that
does not depend on its network. Here, that was the USB serial console.

**Night: the "freeze" was a reset (F126).** Mohamed: "intensively find why". Five tests on Blue 2
(two alone, a 10-cycle loop, two replays of probe 3 with the Pis) never froze it. Then, reading
every boot's journal, I found a boot nobody had known about (`bae4c597`). Probe 3's boot ends at
17:38:00.448 with the revert complete, on the home Wi-Fi with time synced, and then the board
restarted. Its 77 minutes off the LAN were the iwd race.

What went wrong in my method, each caught:
1. **I read "the journal is cut off" as "it froze".** A cut-off journal only says that the
   power or the CPU stopped; listing the boots says which.
2. **`journalctl -k` searches only the current boot.** My first "no VBUS errors anywhere" covered
   one boot of 18.
3. **Replay 1 was not faithful.** The driver joins or creates according to its stale scan list,
   so the TP-Link founded its own cell. The BSSID in the log showed it; replay 2 started from a
   fresh boot.
4. **I first wrote the power story too firmly.** I said probe 3 ran on micro-USB, but the boot
   that spanned the change to the "official supply" never restarted, which points to the 12 V
   jack. The finding now says it is not known, and asks.

**Lesson:** before naming a failure (freeze, hang, crash), list the boots. The board's own records
tell a reset from a hang.

**Late night: W1f, the four-station campaign (F127).** Mohamed: "do 1 plan for it correctly then
excecute the plan and give me the results". The plan was approved in plan mode. The order of work:
1. **Code first, with tests, and the registration before any window.** `analysis/dsss_w1f.py`
   imports W1c and W1d unchanged; node 4 got its own kit. 23 tests ran on made-up sessions, plus
   one on replay 3's real files. The predictions were run twice and are byte-identical.
2. **A timing trap, found while planning.** The Pis abort if a peer named in the plan's header is
   missing at their early ping, and the TP-Link must join *after* their cell exists. So the header
   names only the Pis, and node 4 checks the Pis itself (V3).
3. **The pilot** (two windows) proved the kit and the reducer end to end, before the session.
4. **The session ran clean:** 78 of 78 windows usable, no reset.

**The result.**
* Contention at N = 4 held 3 of 3.
* AUTHBC's crossing landed at +7 % of the model.
* **The per-record crossing fell outside the grid, so the ratio is not measured.** I had foreseen
  that risk only for AUTHBC.
* Before writing anything I looked at the per-window values: tight, and every window at the last
  per-record point is above 0.95. I recomputed from the raw files with a separate script, and
  broke the loss down by ordered pair. That last step found the cause: **the sender decides the
  loss, not the receiver**, which is capture by the stronger radio.

**Slips caught on the way.**
* My expected value in a test used nominal fractions where the made-up files held rounded counts.
  The code was right and the test wrong.
* A reported bootstrap crashed on unequal window counts. It is now skipped, with the reason given.
* `scp` with `{a,b}` braces fails under SFTP; collection is now `tar` over ssh.
* A `pgrep` check matched its own command line, twice. A pattern only a running session can
  match is now used.

# 2026-11-23 — Mohamed's last decisions of the phase; p12 into main; W1s, and U3 closed

**Decisions** (DECISIONS 2026-11-23): one last session, W1s, with a fixed end; U3 closes after it
whatever the outcome; the thesis gets all five results and a new chapter for the unified model
(placement approved, drafting on `main` only, U8); `p12-unified-model` merged into `main` now. I
fast-forwarded `main` to p12's CI-green `2713629e` on his instruction; PRs #1 and #2 then showed as
merged. While registering, the curve's step 10 turned out to fail the same test as step 15 (pi-A's
link 5.73 %); asked, Mohamed made it a rule for every step (≤ 1 % single-sender loss) and added a
negative-side step with pi-B at 18 dBm.

**The kit:** `chip_check.sh` before every window (a board out of the cell, or a sender whose last
window sent nothing, stops its own windows). **Known before the session, and disclosed:** the
re-derived windows already fail W1p's 145 B point, and the predicted loss does not depend on the
frame length, so part B's loss nearly repeated that test.

**W1s** (1 m triangle, 05:06–05:27, valid, no chip stop). A: the curve not used, 2 of 3 scored
steps held. Δ was negative at every step (−4 to −7 dB; W1q's +7 at equal power reversed in the
same 1 m legs), so only the mirror was tested; q_A was negative at pi-A 10 dBm. B: neither family;
the window is not identifiable without a frame sniffer; the loss lies between the families, the
rate just below both. C: d/c = 0.60, unresolved, recorded as an unexplained property of the
BCM43430. My independent recompute, importing no project code, matched every value. Seen after
scoring: 37–46 % of the Pi 4s' gaps sit at DIFS with no backoff, so no board's gaps fit DIFS + a
uniform backoff, the model both the part C statistic and the cycle-to-W step assumed. **U3 is
closed.**

# 2026-11-22 — W1q tagged; U5's note in ch. 10, narrowed on insertion

**Mohamed confirmed W1q's fixed 15 dBm** and approved the note's wording; W1q is tagged.

**The approved note, checked before it went in, was true only for the values beside it.**
* It said the downlinks raise "the printed deliveries" by 0.0021–0.0134, and the true duty
  lowers them by 0.0004–0.0053.
* Recomputed from the runs, those ranges are exactly the five deliveries its own subsection
  prints. But the chapter prints three more: 0.960 and 0.917 (the peer cliff) and 0.871 (the
  cross-check). Those move by at most +0.0006 under (a) and −0.0016 under (b), outside the
  stated ranges.
* So the note now says "the deliveries printed in this subsection". No number changed. The change
  was reported to Mohamed, and a guard test ties every figure in the note to `u5_lora{,_runs}.csv`.

**U-F2 scored: 24 of 24 held, every one conservative.** The largest error is (G24a)'s, −4.79 %
at 802.11b with fading, and an independent recomputation from the traces agrees to 6 × 10⁻⁵ of N.
Two readings were kept from going further than the result:
* the half-duplex factor is not separated from its absence (both hold; it helps only where N is
  small);
* the z_N closed form lands nearer ns-3 than the exact form, because it drops the spread of p_j
  over senders, which pushes against the independence error. Two approximations offset, so this
  is not evidence of independence.

**At the boards.** The preflight said GO on the boards' first ad-hoc session after their 08:10
boot (all three at 1 Mb/s, unlike F129's first sessions). W1p ran all 15 windows. pi-A and the
Pi 3 reverted at 09:44, but **pi-B never rejoined the LAN**, and its own deadmen (revert at
≈ 09:49, reboot at ≈ 09:54) did not bring it back either. The other two boards' files show it sent
in every window it had, so the fault came after its windows. W1p is unscored until pi-B's card is
collected. W1q and W1r wait for pi-B.

**pi-B's lock-up, found from what survived.** From the LAN it was gone at every address (its MAC
in no ARP entry after a sweep) and from the air (no ad-hoc cell in pi-A's or the Pi 3's scans).
Its journal is volatile, so the evidence is its session log and `last -x` (wtmp):
* the revert took 159 s and ended with no address, twice (09:44 and the deadman's 09:49); pi-B's
  earlier reverts took 9–13 s, and this morning's preflight took 31 s;
* **the reboot deadman did fire** (shutdown and boot at 09:54:44), and the board then ran until
  about 15:57 without a LAN address (fake-hwclock saved 15:17);
* only a power cut recovered it (Mohamed powered all three at about 15:57; no shutdown record).
  Its LAN signal after that was −54 dBm, joined at once.
* **So the chip locked in a way a soft reboot does not clear.** Today's sessions are the first in
  which pi-B ran the frame-burst switch and the per-peer RSSI query in-session; pi-A ran both and
  reverted in 9 s. The cause is not established. **The revert now logs each step and keeps the
  kernel log on the card** (approved by Mohamed, DECISIONS); a locked chip needs a power cut.

**W1p scored** (outcome in `predictions/W1p.md`). Validity held. **Neither family is consistent:**
the pair lost 0.1029 (0.0979–0.1079) at 262.7 frames/s, against 0.413 / 331 and 0.169 / 288. W is
not identified within the two families; σ 9 µs is the nearer by loss, reported and not adopted. The
per-peer RSSI was rejected at all three boards, so W1q and W1r use the fallback. My independent
recompute matched to four places. Seen after scoring: both families were fitted to W1f's cycle,
taken with frame burst on; with it off today's Pi 4 cycles are 4.7 % and 7.8 % longer. A W
re-derived from them would need a fresh registered check.

**W1q.** The triangle, 1 m on every side (`results/hw/channel24/w1q_2026-11-22/LAYOUT.md`). The
first preflight after the power cut came back RETRY (every cycle 1 666 µs, the offered rate: F129's
fresh-boot fast rate); the second, warm, said GO (2 047 / 2 131 / 2 317 µs). W1q launched 16:34.

**W1q scored, 5 of 6 held** (outcome in `predictions/W1q.md`). The Pi 3 heard pi-A 5.0 dB louder at
equal set power and kept its frame 98.5 % of the time; at the 3 dB step (ΔRSSI 1.5 dB) it still
kept it 93.7 %, where ns-3's 4 dB rule keeps none. Steps 6, 10 and 15 were void. Looking at why,
after scoring: the fallback averages a reading taken after each single-sender window, when the
sender has stopped, and at pi-A's low powers that reading is 5–6 dB above the halfway one. The
halfway readings alone give pi-A's falls as 0, 4, 7, 10, 13 dB. A fresh registered check would be
needed to use them. At pi-A's lowest powers its link to pi-B, the partner the method uses,
weakens (5.7 % and 2.0 % lost alone), consistent with q_A < 0 at 10 dB and q_A + q_B > 1 at 15 dB.
The optional step (pi-B receiving, 19:47, Mohamed's answer came about three hours after the
question) held.

**W1r.** Mohamed set the boards side by side 20 cm apart; the registration says 10–15 cm. Asked
before the preflight, he chose to keep 20 cm and record it (`LAYOUT.md`, DECISIONS). The preflight
said GO (2 022.5 / 2 158.6 / 2 572.0 µs); W1r ran 22:09:47–23:19:07, all 66 windows, every board
reverted.

**W1r reported** (outcome in `predictions/W1r.md`). Valid: frame burst 0 before and after, the six
rate checks in band, background 0.0009, 48 of 48 contention windows usable, every sender at least
26 lost frames per window. W1p chose no family, so as registered nothing was scored. σ 20/DIFS 50
lies inside the hardware's interval at 2 of 12 points and σ 9/DIFS 28 at 1; the hardware lies
between them, as in W1p. My independent recompute, importing no project code, gave the same
values, and the receivers' JSON counts equal their timestamp files in every window. Seen after
scoring: the pairs with the Pi 3 lose 1.01–1.63× what AB loses, where ns-3 gives 0.20–0.52×,
because ns-3 gives the Pi 3 a large window inferred from its longer cycle. Both directions of
every pair lose about equally. A hypothesis, untested: the Pi 3's extra time per frame is not
spent in a wider backoff. Against W1e the loss is higher at 11 of 12 points, but frame burst,
spacing and day all changed, so no cause is assigned.

# 2026-11-21 — U-F's outcome and its three causes; Mohamed's decisions; the kit and registrations for three sessions

**U-F scored:** (G23) 12 of 16, (G24) 2 of 16, the outlier failed, every miss optimistic. The
unregistered diagnostics found three causes, none a bug in the runs:
* F138: q omits the half-duplex partner;
* F139: the every-sender statistic was a sample minimum, a registration error of mine;
* F141: a station at the edge of reception is also at the edge of carrier sense.
* And one limit: F140, (G25) at 802.11b past occupancy 0.78.

**G1 needed a null too.** Its range across receivers is itself a sample extreme; it survives a
count-noise null (6.6–8.8 times it in the 1 m square, 2.3–3.1 times side by side).

**Mohamed decided** F (a)–(d), U5 and the three session plans (`DECISIONS.md` 2026-11-21).

**Planning found three things the approved plans could not do as written:**
* **`iw station dump` is empty in ad-hoc mode on brcmfmac** (driver source, rpi-6.12.y): station
  queries ignore the address. Mohamed's choice is a per-peer firmware query (`rssi.sh`, through
  the vendor command), checked at the boards, with single-sender RSSI as the fallback.
* **"pi-A at its default power" has no value:** `auto` reads back 31.00 dBm, the driver's cap.
  W1q registers a fixed 15 dBm instead, for Mohamed to confirm.
* **The twin drew each placement from the run's seed,** so (G24)'s pooled statistic needed
  `--positionsFile` (gated 9/9; 18/18 option checks).

**A test caught an estimator's limit, and the test was kept as written.** W1p's jitter estimator
recovered a 5 µs jitter as −1.5 µs beside 12 and 25 µs. Each J² is a difference of pair variances,
so the smallest is lost in their sampling error. The fix was the standard error and 60 s windows,
not a wider tolerance; the test now checks recovery within three standard errors.

**U5's drift, closed:**
* a clean-tree rebuild with ccache off equals today's main build in all 480 runs, so the build
  tree is not the cause;
* the C library (libm) was upgraded twice since the July runs; that is untested.

# 2026-11-20 — the next phase: (G25) held 16/16; the capture curve failed by my misreading; C proposed; C7 met a module limit

**Asked:** `docs/prompts/NEXT_PHASE_PROMPT.md`, with Mohamed's answers of 2026-11-19 (D4 → H, no
guessed values; F116 is literature; the capture end is an assumed channel; D, E and F go on while C
waits).

**Done, in order:**
* **A.** The (G25) and capture modules, with every §3 vector.
  * **A thesis guard failed** in the clean worktree: ch. 5's "about nine thousand lines" against
    9 569.
  * **Mohamed:** remove the line count and the rule. Done (`d145586a`).
* **Tooling.** Twin options for F; the PHY-level capture program; the LoRa twin with `--channels`.
  One relink, then the gates: 9/9 and 8/8.
* **B (`prereg-UG25`): held, 16 of 16.**
  * The (G25) roots lie −3.45 … +0.31 % from ns-3, against the Poisson root's −3.6 … −7.8 %.
  * Recomputed independently from the raw runs, to the digit.
* **D (`prereg-UCAP`): failed as registered, 430 of 460.**
  * Every failure is one case: no capture at Δ = 19 µs.
  * `SimpleFrameCaptureModel::CaptureNewFrame` also requires the current frame's *start* + 16 µs.
    I had read the window from detection alone. With that line, 552 of 552 points agree (post
    hoc).
  * **A stop:** the corrected reading waits for Mohamed.
* **C: the finite-station form,** derived and tested against rule A and ns-3's rule. It works for
  N = 3–5 at u ≤ 0.5. It fails at N = 2 and at high load, where the transmitter's own next frame
  co-waits. **Proposed to Mohamed with three options; not registered.**
* **E (`prereg-UC7`): 12 of 18 held.** d = 0.1 %: all six. The d = 1 % misses lie inside their bootstrap intervals (nearly frozen phases).
  * **A module limit:** Class A receive windows (RX1 1 s, RX2 2 s) hold each uplink back. At
    d = 10 % with 20 B (period 0.67 s) the devices reach 2.4 % duty, not 9.1 %. **A stop (§7)
    for those cells.**

* **Later the same day:**
  * U-CAP2 held, 552 of 552, so the corrected capture rule is used for F and H;
  * U-C7B: the SF8 cell held, and per-node LoRa loss is bimodal at C = 1 and 3;
  * **U-FS held 12 of 12, against my expectation of N = 3 failures.** That expectation came
    from `dcf_ns3rule`, which an unregistered ns-3 diagnostic then showed loses 0.14–0.79 of
    ns-3's loss at N = 2–3, while rule A tracks ns-3 (F137).
  * **Malone–Duffy–Leith's unsaturated model, adapted to broadcast, does not hold at N = 2**
    (0.49–2.96 at 802.11b, 0.65–1.04 at 802.11a, against rule A; criterion committed first).
    So no closed form is claimed at N = 2 (U6).
  * **A clean-worktree run failed one test:** `test_contention_hw.py::…on_the_loopback`, 99 of 100
    datagrams. It overlapped ten LoRa workers. Run alone it passed 5 of 5. The test sleeps 0.7 s
    before sending and assumes the receiver has bound its socket by then; under load it had
    not. A timing race in the test, recorded here, not hidden. The next clean run decides the
    push.
  * **The PC powered off at 13:37** (a clean shutdown, not an out-of-memory kill) and `/tmp`
    went with it. Only run scripts and traces were lost; every result had been committed.
    The orchestration now lives in the repo (`ns3/run_uc7b.py`).

**Slips, caught before anything was recorded:**
* `authbc-capture` first sent at power level 0. ns-3.48 numbers levels from 1, so the run aborted
  at once with no result.
* The LoRa twin's `--channels`:
  * segfaulted: the gateway MAC lacked the RX2 sub-band;
  * then capped at three channels: the network server's ADR LinkAdrReq masks devices back to
    0–2;
  * and ADRACKReq, set whatever ADR is, drew downlinks that made the gateway deaf.
  * The `--channels` path now builds no network server. Every check of it was at an unregistered
    setting.
* Section 4 of C's document stated two ranges wrongly against its own table. Corrected from the
  table before commit.

**Found about the frozen LoRa arm (not touched; questions for Mohamed):**
* the original scenario has a network server. So each device's ADRACKReq, from the 65th uplink,
  draws a downlink, and the gateway hears nothing while it sends;
* `lora.frame_time_on_air_s` counts a 4 B MIC that the module does not send. The period was set
  for 118.0 ms where the module sends 112.9 ms (50 B, SF7): about 0.96 % duty, not 1 %.

# 2026-11-18 — U-D recorded as failed; C3, C4 and C5-D1 registered; F135

**Decided (Mohamed):**
* the Pb1D failure is recorded as failed, on the conservative side; go on with C3–C5, then the
  validation document; open item U1 (a periodic-source loss expression) waits for him;
* C5 follows work package D of `docs/prompts/CAPTURE_PROMPT.md` (plan approved; (G19) defined in
  the prompt the same morning).

**Done:**
* **Tooling, tested before use** (`ns3/check_twin_options.py`, 6 / 6 on real runs):
  * the twin's `--sizePattern`, `--burst` and `--rxPowerDbm`;
  * the driver's verified share (`src/authbc/sim/verified.py`).
* **U-C3 and U-C4 registered and tagged.**
  * **The C4 pilot missed:** ns-3's crossing lies below its ±15 % grid. The unit rule holds:
    verified ≈ (1 − p)^n on the measured per-frame loss, +0.001 … +0.006. The per-frame loss is
    above the model's, so the burst of a unit's frames is the suspect. A second pilot runs
    further down.
* **F135:** at 6 Mb/s with constant power, ns-3 receives a frame perfectly or not at all. A PER
  calculator on ns-3's own error model (`ns3/authbc-per.cc`) matches the PHY over 23 seeds.
* **U-C5-D1 registered:** 48 Mb/s at −77.17 dBm; best batch b = 8 at 51.70; (G19) 17.6.

**Failure report — a launch that exited 127 (U-C3 measurement, 07:54).**
* **What failed.** One ns-3 process (K2, N = 104, seed 3) exited 127 at launch, and the driver
  stopped as designed. 53 of 210 runs were on file.
* **The evidence:**
  * 127 comes from the dynamic loader after exec. An ns-3 abort would be SIGABRT; a missing
    executable would raise in Python;
  * the same command ran cleanly at 07:55;
  * nothing in `build/lib` or `build/scratch` changed after 07:40;
  * the slice never reached its limit (`memory.events` max 0, peak 6.76 GB of 8 GB). There was
    no OOM and no swap in use.
* **Root cause: undetermined.** The stderr was not kept.
* **Fix:** `run_checked()` now raises with the exit code and the child's stderr
  (`tests/test_run_unified_driver.py`). There is no automatic retry, which would hide a
  recurrence.
* **Continued** by resuming the driver. It re-runs the failed launch in full and skips the
  completed runs. Those completed runs are sound: one reproduced identically.

**Also checked:**
* **Adding a scratch program re-ran ns-3's configure and relinked every library** (1 007
  objects, through ccache) at 07:34, under the running U-C3 job. Afterwards:
  * a completed U-C3 run reproduced identically;
  * the twin gate held, 9 / 9 and byte-identical.
* **Rule for later:** build new programs only when no run is in flight.

**Slips, caught before they mattered:**
* the board said findings run to F134 after F135 was added, caught by the clean-worktree suite;
* a pilot script's strict count stopped on a frame received 63 µs after its receiver
  application stopped. That is an end-of-run artefact, now excluded with its reason;
* a probe path was cut by `with_suffix` at "-70.0".

**Later the same day: results, and Mohamed's decisions on them.**
* **U-C3 held 4 / 4:** the key record at r = 2 and 4. The law is +0.10 / +2.80 % from ns-3, the
  root −2.73 / −1.71 %.
* **U-C4 failed.** For the unit over 2 and 3 frames, the root is +35 / +62 %, optimistic.
  * The unit rule holds. The frames sent together lose 1.7–2.3 times the expression's per-frame
    share.
  * An unregistered diagnostic, with the same frames spread out, loses 0.94–0.95 times.
  * Mohamed: record it; register the spread case (U-C4S, new seeds) and a burst correction
    (U-C4B, new cells). Both are registered and running.
* **U-C5-D1 held:** at 48 Mb/s the measured best batch is the predicted 8 (52.78 against 51.70).
  * R5 holds in ns-3.
  * The 8-record curve crosses 0.95 three times; the scorer reports all three.
* **D2 met the stop condition (F136):** with fading at 6 Mb/s there is still no length-dependent
  loss.
  * Mohamed: record it with the reason, no capacity runs, and predict the hardware's best batch
    from W3a's measured loss. Done: 67 / 35 / 3 records on three links.
* **Slips:**
  * D2's first count missed frames faded below the −101 dBm sensitivity. ns-3 drops them without
    a trace, which made the loss look 7 % below the exponential tail; with them it is −1.9 σ.
  * A spread-frame diagnostic stopped on the unit guard (frames sent one by one need not be whole
    units). That needed per-source counting, now in `verified_units(sent_by_src=…)`.
  * A typed loss, 4.46 %, should have read 4.45 % (196 / 4 400). This is the double rounding the
    W3a note warns of, caught by checking every table entry against its counts.

# 2026-11-17 — the unified closed-form model: stored runs scored, ns-3 audited, C1/C2 registered

**Asked:** Mohamed's task: validate the unified closed-form model in ns-3, audit the ns-3 arm, and
add an 802.11b arm. The plan was approved with his defaults on six questions. The work is on
branch `p12-unified-model`.

**What happened.**
* **The model.** `src/authbc/models/unified_capacity.py`, with every test vector of the spec
  (`docs/revision/2026-11-17_unified_model_spec.md`) reproduced to the digits shown. It agrees
  with Mohamed's reference `analysis/closed_form_model.py`, committed unchanged.
* **74 stored crossings scored** (`unified_model_vs_ns3.csv`):
  * every exception the author named reproduces: 24 Mb/s law +8.4 / +8.9 %; 802.11b −8.2 / −5.5 %;
    the Falcon frame −7.8 %;
  * **the law is outside ±5 % in two unnamed rows:** cell C with the strictly periodic source
    (+6.36 %) and cell C at window 4 (−5.06 %);
  * the root is outside ±5 % in six unnamed rows.
* **The 802.11b −5.5 % is the Poisson assumption** (`unified_gap_event.csv`). Every periodic event
  model lands within 0.4 % of ns-3, and Poisson rule A at −6.9 %. **Pb1B hides two errors that
  partly cancel:** the expression is 11.6 % above its own Poisson simulator.
* **Trace claims** (`unified_trace_claims.csv`):
  * the age-of-information tail held 8 / 8; Gilbert verifiability held 24 / 24 on ns-3 traces and
    81 / 81 on W3a's;
  * **mean access delay failed as registered:** the registration defined ρ = ν·T_f and left T
    undefined.
  * **Mohamed: T is T_f + DIFS, as in (M16), in ρ too.** That reading holds 7 / 9 in-range rows
    measured as delay − (T_f + DIFS), and 9 / 9 against the file's column. It is not adopted
    after the fact. A corrected formula is to be registered and tested on new runs.
* **The ns-3 audit, 13 items** (`docs/audits/2026-11-17_ns3_implementation_audit.md`):
  * the audit twin is byte-identical to the published scenario (9 / 9);
  * **ns-3 sends an idle arrival DIFS after it arrives, not at once (rule A)**, but the two rules
    give the same 18 capacities within 0.40 %;
  * **EIFS never starts:** no reception ends in error, because every collision's starts fall
    within 4 µs;
  * **at 802.11p, ns-3 rounds payloads to 4 µs:** 2 of 6 frames are 4 µs short of the standard;
  * everything else: no effect. That includes an asserts-on build (9 / 9 identical) and a second
    seed set (35.08 against 35.26).
* **U-C1 and U-C2 registered.** The C1 classifier was built and tested on a hand trace and on
  the audit's one trace, which is not a registered load.

**Decisions (Mohamed).** The library-size guard moves to 9 500, with the thesis untouched.

**Slips, caught before commit:**
* "0 of 41 205" should have read 41 409;
* "90 %" should have read 89–94 %;
* a law range typed by eye ("−4.4 … +1.6 %") should have read −4.55 … −0.01 %;
* a memory figure was stated without being measured;
* two test files of Mohamed's, not committed (`test_figures_hw_simulation.py`,
  `test_ns3_presentation_curves.py`), skew the local count of the fast suite. A clean worktree
  collects 2 804, which is what CI sees.

**Later the same day: U-C2 scored, 6 of 6 held** (`predictions/UC2.md`, `analysis/unified_c2.py`).
* 630 runs at b = 16, 32 and 64, 30 seeds each; ns-3 crosses at 366.72 / 547.15 / 717.27.
* The law lies −1.96 / −2.93 / −2.70 % from ns-3 and the root −2.84 / −3.37 / −2.87 %: the
  same side and size as the 40 stored crossings at 6 Mb/s.
* Not scored: the gain bends away from b, 20.91 at b = 64, and the design law follows it within
  0.95 % at every b from 2 to 64.
* **Method.** The three crossings were recomputed from the raw counts by a separate script
  before the scorer ran, and agreed to the digits shown. The scorer's model values are tested
  against the registered ones. The fast suite is now 2 809.

**Then U-D, the 802.11b arm** (`predictions/UD.md`, `analysis/unified_d.py`; D3 by
`analysis/unified_c1.py` with U-C1's rules):
* 80 traced runs, 600 pilot runs and 2 520 measurement runs.
* All 24 crossings were recomputed from the raw counts before scoring.
* **D1: Pb1B 10 / 10 held, Pb1D 1 / 18.** At 15–37 stations the law and root lie 4.97–6.34 %
  below ns-3, outside the registered ±5 %.
* **D2: 12 / 12** (−2.78 … −4.76 %). **D3: 18 / 48**: a 8 / 8; p, K and tie 0 / 8.
* **The model is below ns-3 at all 24 crossings.** Work package A's event models point to the
  Poisson assumption. No bug found. The tolerance was not widened; raised to Mohamed.
* **Slips caught before commit:**
  * a 3-decimal CSV value re-rounded to 2 decimals gave 8.38 and 399.86 where the registration
    has 8.39 and 399.85. Fixed: the tables are generated from the model functions, rounded once;
  * a range typed by eye ("−7.8 … −10.8 % at Pb1B") should have read −4.75 … −10.79 %;
  * a wait on `authbc-twin-gate` ended at once: `capped.sh` names the unit `authbc-<NAME>`, and
    `systemctl show` of a missing unit prints Result=success. The gate's file had not changed,
    which is how it was caught;
  * a clean-worktree "pass" read `tail`'s exit code, not pytest's. It was re-run: 2 807 passed,
    2 skipped.

# 2026-11-08 — the models as mathematics (paper, thesis, deck); recent work; W1l started

**Asked:**
* "the proves and theory looks like not professional": no stated assumptions, and a table where
  a derivation belonged;
* recent (≤ 5 years) prior work, also in the results;
* each validation point explained, and the four-radio gap;
* Tamarin's prior use, its three models and its real results;
* the defenses illustrated;
* a new future-work point.

Decided: deck, paper and thesis; recent schemes modeled; swarm key management.

**The derivation, restated** (paper Appendix B; thesis ch. 8 §why; deck slides 25–34):
* Assumptions A1–A7.
* Lemma 1 (a tie, 1/W).
* Lemma 2 (deferral with probability ρ; K = ρ/(1−ρ) waiting together, M/D/1).
* Lemma 3 (the detection window, (N−1)f·2δ).
* Proposition 1 (the closed form, 18 capacities within 5.5 %).
* Corollary 1 (the airtime law as its tangent: a = ρ/(W(1−ρ)) = 0.071 at ρ = 0.533, c = 2δ).
* New support: **Sepulcre et al., IEEE TVT 2022.** Concurrent transmissions within a slot; λ·T
  and the CBR; earlier models assuming A1–A2; a receiver that decodes the stronger packet. Read
  from the accepted version and cited. The paper is 43 pp, the thesis 160.

**Recent schemes modeled** (`scratchpad/recent_schemes.py`):
* The contention model reproduced its six stored crossings exactly first (SM, ST, SG, SE, SW, C).
* Then: Rotta 2024 (16 B tag, 98 B) 41.9; TBRD 2025 (68 B message, 150 B) 34.7; Cominetti 2022
  (+16/+32/+48 B) 33.5/31.7/30.3 drones.
* Deck only, labelled MODELED.

**The four-radio gap of slide 44:** capture.
* At four boards and 111 frames/s, each sender's loss: pi-A 3.09, pi-B 2.92, Pi 3 1.64, TP-Link
  0.96 %, against 3.18 % predicted for all.
* Loss follows the sender, not the receiver (F127, read from `sender_receiver.txt`).

**Tamarin in published work** (abstracts read):
* 5G AKA (CCS 2018), EMV (S&P 2021), a post-quantum EDHOC for UAVs (SBSeg 2026), TESLA-for-5G
  (2026 preprint).
* Real verdicts and step counts taken from `formal/proofs/authbc_counters.out` and registration
  A6.

**Not obtained:**
* three 2025 *Drones* papers: MDPI refused, and the static-server route was refused as a bot check
  and not worked around;
* a DRIP-in-Tamarin paper;
* Hassan et al. 2011.

**Slips:**
* My ch. 2 sentence first said all four analyses check against simulations "not taken from the
  standard's reference implementation", and that none has a detection term. Sepulcre used
  Veins, and has a slot-time window. Corrected before any build.
* A paper sentence said the radios meet "none of A1–A7". Corrected: A2 and A7 do not hold on
  them.
* A name collision (`STEPS`) in the deck build; renamed.
* A deck note first said the model reproduces the published schemes "exactly". That held for its
  own stored values; against ns-3 it is within 0.9 %, and the note says so.

**W1l started 01:12** (Mohamed: "take as measurments as you can till i say stop"):
* registered at `prereg-W1l` before any session;
* a series driver that repeats W1k's chain until a STOP file exists;
* the outcome is appended to `predictions/W1l.md` when it ends.

**W1l ended with no session (01:29).**
* Preflight 1 RETRY (6 Mb/s, F129).
* Preflight 2 NO-GO on balance alone: 1.769×. pi-A (3.49 %) and the Pi 3 (4.06 %) are now the
  strong senders; pi-B (6.18 %) is the weakest.

**W1m registered (`prereg-W1m`, 02:16).**
* Mohamed chose to auto-tune, then: "use the same power rules as session 1 and 2 registered".
* W1i's ladder (auto/1000/800/600/400) has no rung at 1100 mBm, the Pi 3's power in W1j and W1k:
  `dsss_w1i.py --step` raised `ValueError` on W1l's reading.
* **So:** W1j's powers and W1k's preflight per session. Only a balance NO-GO starts a tuning, by
  W1i's rule word for word on the 1 dB grid W1j chose from. `dsss_w1m.py`, 18 tests.
* **A toy plant was tried and dropped.** A smooth power-share plant fitted to W1l's reading does
  not converge under the rule. But W1j's own preflights show a threshold instead: 1 dB of the
  Pi 3 moved the spread 0.1–0.2×, and 2 dB flipped it from weakest to strongest. No convergence is
  claimed; there is a limit of six steps.
* **The driver was dry-run on stubs** fed W1l's real NO-GO preflight. It took every branch as
  registered: NO-GO on balance → ADJUST to 500/auto/1000 → TUNED → long run.
  * The stub score wrote two files into `results/` under session 1's names. Deleted before the
    launch.

**W1m ended with no session (03:06).**
* W1k's preflight at W1j's powers: 1.524×, NO-GO on balance alone.
* Five tuning preflights: 1.584 / 1.582 / 2.216 / 1.697 / 2.037×. Not TUNED in six steps.
* An independent script reproduces all six spreads exactly.
* **What the data say:**
  * pi-A's loss (3.1–4.3 %) does not follow its power from 6 down to 4 dBm;
  * the Pi 3 flips between 8 and 9 dBm;
  * the same setting read 0.18× apart within 16½ minutes.
* Power cannot balance this placement: the decision goes back to Mohamed (layout).
* **My first draft of the outcome had four wrong statements**, found on rereading it against the
  table before committing:
  * window times inferred from the cadence;
  * "pi-B the weakest in five of six";
  * "the Pi 3 the weakest at 8 dBm" (only in one of the two steps);
  * "1.52× is pi-A against pi-B" (it is the TP-Link, pi-B 0.07 behind).

  Each was corrected from the logs. The slip: a pattern read by eye and written down without being
  checked against every row.

**W1n (`prereg-W1n`, 09:00): W1j's layout re-measured with a tape; W1m's rules.**
* Mohamed chose to re-measure W1j's layout.
* **No measured distances were reported**, and none are stated.
* No board rebooted in the move.
* **s1:**
  * the preflight GO at 1.410×;
  * gate GO at 1.478×;
  * **VOID on V5, 1.643×**: pi-A strengthened through the session, 4.56 → 4.26 → 3.84 %;
  * reported, not scored, ratio 3.286.
* **s2:**
  * NO-GO at 1.558×;
  * pi-A down 1 dB, then TUNED at 1.218× (500 / auto / 1100);
  * **VALID; ratio 3.297 (model 3.304)**;
  * V5 passed at 1.495×.
* **s3:**
  * NO-GO at 1.619× at the tuned setting, 40 minutes later;
  * step 1 to 400 / auto / 1000;
  * step 2 balanced better (1.299×), but **check 7 failed: the Pi 3 at 10 dBm reached node 4 at
    76.7 %**, pi-A at 4 dBm at 95.2 %;
  * the series ended as registered.
* **The cross-check:** the independent script agrees exactly on s1 and s2. The three valid
  hardware ratios have mean 3.283 and SD 0.013.
* **The registration's header says 09:05; the commit is 09:00:36.** I wrote an estimate as a time.
  Corrected below the outcome line, since the header is frozen.
* **On rereading the outcome row by row, before the commit, four more slips:**
  * a top rate of 2 219 µs (2 218.3);
  * "2.6 thousandths" for 0.026;
  * "about an hour" for 40 minutes;
  * "at most 1.5 %" for 1.54 %.

  The habit works only when it is done every time.

**Afternoon: a power cut, W1o registered, the third session written in.**
* **The power cut, at about 13:39.** The three Pis rebooted (uptime 2.96 h at 16:36). The PC
  restarted too: WSL has been up since 16:16, with /tmp empty.
  * Every hardware tool was in the scratchpad under /tmp, and all of them were gone.
  * Blue 2 did not come back onto the LAN. Mohamed: a power cut; nothing in the square moved.
* **The tools were rebuilt, not rewritten.**
  * `launch_w1g.sh` and `collect_w1h.sh`: each recorded creation and edit was replayed in order
    from the session transcript (13 steps for the launcher, 2 for the collector).
  * The checks: the launcher's lines 67–76, which the transcript had printed verbatim, match; so
    do the message order of W1n's real launch log and its collect log.
  * The rest came from their full text printed in the session.
  * Kept in `~/.authbc_hw_tools/` (mode 700), outside the repo.
* **W1o** (`prereg-W1o`, 16:41): W1n's series with floors on the tuning, pi-A ≥ 500 and the Pi 3
  ≥ 1100 mBm. Mohamed: a STOP at the floors ends the series, as in W1n.
  * `dsss_w1o.py`, 18 tests.
  * The driver was dry-run on stubs fed W1n's session-3 preflight: STOP, the series ends, no long
    run.
* **The third valid session went into the paper, thesis and deck** (Mohamed's choice).
  * New generated macros. The paper stays at 43 pp and the thesis at 160 pp, with 0 overfull and
    0 undefined.
  * **A sentence already wrong was corrected:** "both crossings 3–4 % above the model" was false
    for W1k's per-record crossing (+4.9 %). The range is now generated: 3–6 %.
  * At two decimals W1n's 3.2973 prints as 3.30, equal to the model's 3.30. That is correct
    rounding, and the deck's notes give 3.297.
  * The abstract, at its 185-word limit, gives the range 3.27–3.30.
  * **The deck was edited in place.** Its build inputs in /tmp were lost, and the build script
    carries the same change for a later rebuild. Before touching anything, its two existing
    sessions were asserted equal to the score files. Rendered through PowerPoint, slides 54, 55 and
    66 were inspected.

# 2026-11-07, evening — the deck's third revision; Kumar et al. 2019 credited

**The deck, revision 3** (Mohamed's slide-by-slide review; plan approved; 61 slides, git-excluded):
* **Structure.** The guide moved to the top. The order is models → simulation → hardware. LoRa
  is renamed "LPWAN link". The Boundaries section was distributed and Security made its own
  section. The research questions were removed.
* **Explanations.** Why 130 B (paper 1, 18 keyed fields with the hash) became 24 B (9 keyless
  fields; the hash, sender and sequence number moved to the frame). Where 50/s (PX4), 100 ms (3GPP
  TS 22.125) and 95 % (our target) come from.
* **Worked numbers.** Model 1 gives 302/338 µs → 34/125 drones against ns-3's 35/124. Model 2
  gives a = ρ/(16(1−ρ)) with ρ = 0.533, hence a = 0.071.
* **New plots,** read from `results/raw` and asserted against the macros:
  * the model against ns-3 at 18 configurations;
  * the hardware contention points, predicted against measured;
  * delivery against load in both ratio sessions;
  * W3a, records verified against frames received.
* **The architecture redrawn** as editable shapes: `docs/seminar_assets/`, git-excluded.

**Slips.**
* My delta size first used the standard frame's mean record (23.77 B) in place of the key record
  (24.0 B). An assertion against paper Fig. 1 (24 + 3 × 9) caught it.
* `ax is ch.category_axis` is always False in python-pptx: each call returns a new proxy. So the
  y tick spacing went onto the x axis and smeared it. Found by rendering.

**Then, on "Continue": Kumar, Choi & Kim (EURASIP JWCN 2019) credited.** Their §6.2 lets each of
two 802.11p transmitters send every 1 ms "to emulate 100 vehicles", and "there are no access
collisions because the two transmitters are hidden terminals to each other". That is our
equivalent-load device; ours contend. It was held and read on 2026-10-21, and the register said
to credit it, but the paper did not. This is F9/F65 in its mildest form: the search had been
done and the citation was never written. It is now cited in paper §3.5 and thesis ch. 9.
* Counts: paper 54 refs, still 42 pp; thesis 73 refs, 159 pp. The new key adds two tests, so the
  fast suite has 2720.

# 2026-11-07, late — the seminar deck rebuilt as one story; prior work of the two capacity models found

**Asked:** the first deck was hard to follow: the capacity ratio, the models and the fitted
constant were never defined, and nobody could tell whether the law was derived here or taken
from a source; too many numbers; no story. Then: "find if the airtime capacity law has any prior
work or official law, apply it also for contention model"; nothing framed as a weakness;
hardware as 802.11b only; strong points of comparison.

**What the search found** (each source read from its own text; the register entry "Added
2026-11-07 (evening)" has the quotes):
* **Bazzi et al., IEEE PIMRC 2016** already asked the law's question for vehicle beacons, the
  highest beacon rate at a collision target, solved numerically. They also counted our first
  loss mechanism, busy and then the same slot, with our occupancy (N−1)·f·(t_DIFS + t_pk). They
  have no detection term. **The paper and the thesis did not cite it. This is F9/F65 a third
  time**, caught before submission. It is now credited in one sentence in paper §3.5 and in ch.
  2 and ch. 8 of the thesis; the pages are unchanged (42 / 158).
* **The official counterparts**, used on the slides only:
  * the IEEE 802.11-2012 §13.9 airtime link metric, (O + B_t/r)/(1 − e_f), read in ns-3's source;
  * ETSI TS 102 687 V1.2.1, whose channel busy ratio is airtime (CBR_target 0.68,
    δ_max 0.03).
  No numerical equivalence with our occupancy is claimed: CBR excludes the DIFS that our T
  includes.
* **Hassan, Vu & Sakurai 2011**, the origin Bazzi credits, could not be obtained (CORE refused
  the request). It is not cited.
* **Kumar, Choi & Kim 2019** (held, read on 2026-10-21) is prior work for the hardware's
  equivalent load. The register says to credit it wherever the method is described, **but the
  paper does not cite it.** It is credited on the slide; the paper is left to Mohamed.

**The deck** (54 slides, git-excluded):
* **Story devices.** An eight-question story, a trail in every footer, claim titles, a bridge
  line on every slide, and dividers that restate the answer so far.
* **Definitions.** A slide of definitions.
* **Models.** A slide on where each model comes from. The airtime law is shown in three steps,
  with its one fitted constant named. The contention model gives a = 0.0712 against 0.0710
  fitted (at the mean occupancy 0.53; checked in code to within 0.002).
* **Numbers.** One headline number per result slide; exact values in the notes.
* **Removed at Mohamed's request:** the limitations slide and the 5 GHz two-radio work. Both
  stay in the paper.
* Rendered through PowerPoint and checked slide by slide.

**Slip.** The Write tool stored `×` as a literal ×, so a later scripted replacement missed
it. The script asserts a single match before replacing, so it stopped and wrote nothing.

# 2026-11-07, night — W3a written in; ePrint 2022/133 read; the novelty framed against the prior art

**Asked:** "Do it" (W3a into the paper and thesis); read IACR ePrint 2022/133; "take care of the
novelty framing in the whole work … honestly and scientifically"; strengthen the paper's framing;
update the project guide. Plan approved before any edit.

**Reading.**
* **The ePrint's direct link was behind a browser check.** The PDF came from the Internet Archive's
  copy (CC BY, one version, 2022-02-09) and the journal version's metadata from Crossref by DOI.
  No personal identifier was sent.
* **What it does:** every V2X message keeps its signature and carries 16–48 B of predecessors'
  hashes. That saves verifications (about 90 %; more than 65 % at 20 % loss) and adds bytes.
* **Rotta & Mykytyn re-read in the PDF:** their relays aggregate messages of several sources into
  one 802.11 frame, each keeping its tag.

**The framing (what changed and why).**
* The paper's own numbers say the larger step of the capacity gain is the established one,
  sharing the frame (35 → 76), and that one signature per frame adds 1.6×. The intro did not say
  so, and its gap sentence claimed "on which links such a frame does not fit" without crediting
  Gündoğan et al.
* Both are now stated, with a positioning table (`tab:position`) in the paper and thesis.

**W3a written in, and two of its reported figures found wrong.**
* Generating the macros and comparing them with W3a.md's own table (Validate-Results) showed:
  * the bursts at the higher powers were quoted as 1.01–1.15; they are 1.01–1.38, with one trace
    left out;
  * the trace nearest 5 % was quoted as 4.71 %; it is 4.70 %, rounded twice.
* **My own first macros made the same double-rounding error** (4.46 for 196/4400 = 4.4545 %).
* `on_air()` now computes from the counts and refuses a value rounded twice. Correction addendum
  below W3a's outcome; F134 addendum. No scored claim moved.
* **Added after the outcome, for reporting only:** the window counts
  (`w3a_w3a_2026-11-06_cycles.csv`) and the bootstrap of the length penalty. It reproduces
  1.242 / 1.062–1.448 exactly, and is tested.

**Side effect found:** the new Table 1 renumbered every later table. The guide's table numbers
were already one behind since `tab:hw` (2026-11-06); all 46 are remapped.

**Decided by Mohamed:** the paper is 42 pages (41.4 of content), past the one-page growth the
plan allowed. He chose to keep it until the journal is chosen (I1).

# 2026-11-07, small hours — W3a: loss measured on air (F134); the work re-evaluated; the project guide updated

**Asked:** "do the packet-loss measurement"; pi-A moved to a second room (one wall), then to a third
(three walls). Then, while it ran: re-evaluate the work's strengths and weaknesses, summarise the
whole work simply, and update the project guide.

**What happened:**
1. **One wall was not enough,** even at pi-A's 1 dBm minimum. Three walls put pi-B and the TP-Link
   at 3–5 % at 4 dBm.
2. **Two rules were tightened before registering,** so that agreement within noise could not read
   as failure. W3a-1 and W3a-3 became one-sided interval tests.
3. **Valid, all three claims held.** The one surprise, AUTHBC's length penalty 1.24 against 1.14,
   has an interval containing the model's once it is bootstrapped over cycles. Loss swings between
   windows by factors of 2–10.

**Lesson.** When the channel changes between windows, the unit of independence is the window, not
the frame. A per-frame interval would have called the 1.24 a finding.

# 2026-11-06, night — W1k repeats the ratio (F133); the paper and thesis finished with November's results

**Asked:** "Start a second run and in parallel finish the paper and thesis and also in parallel tell
me what is next"; then "apply all six as drafted" (Q8, Q9, Q11–Q14).

**Done:**
1. **W1k was registered and run while the writing went on. Valid: the ratio 3.272** against W1j's
   3.280. One control window read 2.58 %; without it the ratio moves by 0.04 %.
2. **The paper:** every new number is a macro generated from its registered result, and the build
   refuses if a source session or a claim does not hold. Abstract, methods, results (a new
   paragraph and Table *tab:hw*), limitations (Q12–Q14), conclusion, and the Q9 footnote. Still
   40 pages, clean.
3. **The thesis:** ch. 9 gains three subsections, with ch. 1, 3, 7, 8 and 12 brought in line, and
   App. B gains a third table (Q11). 156 pages, clean.

**What went wrong and was caught:**
* **Q9's drafted "0.81" was rounded twice.** Generated, it is 0.80. My first generation used the
  wrong denominator (1.23 / 0.83 / 0.58); comparing with F114 caught it before anything was
  printed.
* **The footnote overflowed a page by 5 pt.** A build of the committed version showed the
  warning was mine; the footnote was shortened.
* **An annotated tag's object hash is not its commit.** The test that matches App. B to the tags
  now reads the commit.

# 2026-11-06, evening — W1i did not tune; the square layout; W1j valid: hardware ratio 3.28 against 3.30 (F131, F132)

**Asked:**
* "go 1 … adaptive" → W1i;
* then "what can i do physically";
* then the 1 m square, the swap, the Pi 3 moved 35 cm in;
* then "run the long test directly".

**What happened:**
1. **W1i: no session.** Five tuning preflights, none tuned (F131). Power steps moved the balance
   less than it wandered, with the boards 10–15 cm apart.
2. **The square** (Mohamed): pi-A, pi-B and the TP-Link came within 1.2× at default power. The Pi 3
   was slow (3.2–3.5 ms) at either corner: it follows the board, Bluetooth was not the cause, and
   moving it 35 cm inward cured it.
3. **Power now acted, steeply.** Whoever is strongest wins with about 3 %. The Pi 3 went from
   weakest at 10 dBm to strongest at 12; 11 dBm balanced (1.249×).
4. **W1j was registered in minutes, no new code,** and run: **valid; the ratio 3.280 against the
   model's 3.304; every scored claim held.**

**Lessons:**
* **Geometry before software.** At 10–15 cm (about a wavelength) power barely acts and the balance
  wanders. At 1 m it acts, predictably if steeply.
* **Changing one thing at a time found the Pi 3's fault in two tests:** the swap showed the board,
  the move showed the distance.
* **Short preflights between physical moves** turned an evening of 30-minute failures into
  8-minute readings.

# 2026-11-06, afternoon — the preflight, two placements, W1h void by a hair (F130)

**Asked:**
* "plan doing a short test run before any long run … to make a faster decision": the preflight;
* then "Re-place, guided by preflights", 120 cm;
* then "pi-A at 8 dBm, preflight".

**What happened, in order.**
1. **Attempt 1 was aborted by its gate:** the Pi 3 at 2 613 µs, and the TP-Link dominant (5.23×).
2. **The preflight was built**, six checks and a 3-minute run. It then stopped three long runs
   before they started:
   * at 90 cm (5.35×);
   * at 120 cm, where node 4 never started;
   * at 120 cm again (1.97×, now pi-A against the Pi 3).
3. **pi-A was held at 8 dBm:** the preflight read 1.499×, GO. Attempt 2's gate read 1.433×, GO,
   so it was the session.
4. **The session was void on V5: A31 spread 1.549×.** Everything else held. Reported, not scored:
   ratio 3.32 (model 3.30).

**What went wrong, mine:**
* the launcher did not check that node 4 had started, so the Pis once ran alone;
* the runner trusted a WSL-timed sleep, and collected seconds early.

Both were fixed: node 4 is started first and verified, START comes from a Pi's clock, and
collection waits for every board's own revert line.

**Lessons:**
* A preflight turns a 30-minute failure into an 8-minute one. It stopped three runs today.
* **A balance near its rule's edge passes or fails by drift.** 1.43× became 1.55× in 12 minutes. A
  rule met with no margin decides nothing.
* The temptation after a void by 0.049 with a ratio of 3.32 is plain. The rule stands as
  registered.

# 2026-11-06, morning — W1g's cause undetermined (F128 corrected); W1h

**Asked:** "i have restarted the pi3, try again". Mohamed then found **Blue 2 and its dongle
displaced closer to the Pis** (about 08:25) and restored them to 90 cm; later, "Try again i have
rebooted the blue 2".

**What went wrong, mine, twice.**
1. **An invalid inference.** I told Mohamed the TP-Link "still heard the Pis as in calibration, so
   it hadn't moved", and wrote "its transmit strength changed between boots" into W1g.md, F128,
   the session README and memory.
   * At the TP-Link, the Pis' frames compete only with each other, and their relative strengths
     barely change when the TP-Link moves. So its reception could not exclude a move.
   * I found the flaw while planning the re-run, before his message.
2. **Nearly an unproven replacement.** With the displacement found, I drafted "the move explains
   W1g". Before committing, I checked what could date the move.
   * Blue 2's TI radio logs the router's signal at each reconnect: −79/−80 dBm through
     calibration and W1g, then −92 when Mohamed moved it at 08:27.
   * It also swung −90 → −74 dBm across a power-cycle with nothing moved, so it dates nothing.
   * **The cause stays undetermined:** a move before W1g, or a difference between boots.

   Rewritten so before the commit.

**Also this morning.** The first W1h pilot stopped before any window, at its first step: Blue 2
did not return to the LAN after its reboot.
* Its journal, selected by boot ID, shows the radio scanning but never finding the router. That
  is consistent with the −90/−92 dBm read just after it was moved at 08:27.
* `journalctl -b -1` mixed in an older boot, because a journal file is truncated. **Select a boot
  by `_BOOT_ID`.**
* The wall times in `--list-boots` were the restored clock, not real time.

**Lessons:**
* Before using a measurement to exclude a cause, ask whether that cause would have changed it.
* A fact found later is not a cause until its time is known.

**The W1h pilot and three diagnostics (F129).**
* **No board can be reached during a session.** Node 4's kit takes Blue 2's own radio off the air.
  I had checked that its SSH server allows forwarding, not that it stays on the LAN.
* **After a fresh reboot the Pis broadcast at 6 Mb/s.** They sent 600 frames/s with nothing late,
  impossible at 1 Mb/s. The rate measured from two frame sizes: 6 Mb/s in the first ad-hoc session
  after a boot (twice), 1 Mb/s in later ones (twice).
* My plan's "reboot every board before each attempt" would have voided every session. The rate
  checks would have caught it; the pilot caught it first.
* Mohamed chose "Revised W1h": the gate read after each attempt, and no Pi reboots.

**Lesson:** a pilot of the real chain, run before registering, found two faults in an approved
plan, both of which reading the code had missed.

**Next:** W1h, W1g's session scored only on an attempt whose own gate windows are balanced.

# 2026-11-06, small hours — equal senders, the calibration, and W1g void (F128)

**Asked:** "what is the recommended option according to the scientific honest" → equal the
senders. Then "do whatever is correct", "Now", "Re-scoped W1g".

**What was tried, in order.**
1. **The drivers, read before acting.** The TP-Link's `iw … set txpower` and its `/proc` power
   offset are both stored and never applied; the Pis' brcmfmac power setting is real. So the
   TP-Link can only be weakened by distance.
2. **The rule was written and pushed before any calibration run** (`PROTOCOL.md`, `fde2ca8`):
   every sender within 1.5×.
3. **Three calibration runs.** Moving the TP-Link to 90 cm ended its dominance, and pi-B at 8 dBm
   met the rule (1.30×). **But the same data showed my rule was the wrong proxy.** Total loss
   stayed 0.59–0.65× of the model, because equal sender means do not remove capture: each receiver
   keeps its own strongest sender. I said so before running anything further. Mohamed chose to
   measure the ratio with capture present.
4. **W1g was registered (`26f3ba8`), the power step put in the repo kit and tested alone first,
   and the session run. It was void:**
   * the TP-Link was dominant again (spread 5.08×), with its reception unchanged, so its transmit
     strength changed between boots;
   * the Pi 3's cycle had drifted above its band (2 780 µs). That drift has grown session by
     session since midday.

**Lessons.**
* **A balance that holds in calibration is not a property of the setup until it survives a reboot
  of the boards that set it.** Calibrate across the same reboot the session will have.
* **Ask what a proxy rule would let through before fixing it.** Equal means, unequal pairs.
* **A slow drift in one station shows only by comparing sessions.** Read each session's bracket
  next to the last before starting the next.
* The scratchpad was emptied overnight, and with it the launcher. The registered parts live in the
  repo; the launcher holds credentials and is rebuilt from the record.

---

# 2026-11-04/05 — the desk work on the main weaknesses, and a hardware list corrected

**Asked:** "treat the problems in our work as the main opened items … for now do the desk work",
then the hardware question, then "do only phase 0 now".

**Done, each registered before it was run:**
* **W1(a), F116.** Closed form, then event model, then ns-3 at windows of 4 and 8. The ratio held
  at 3.48 / 3.52.
* **W4(a), F117.** Bound frames built by the real encoder. The ordering holds at the worst.
* **W6, F118.** Injectivity proven and property-tested. Holdover derived from A5's file, with the
  oscillator offsets read from the NIST PDF itself; a web fetch returned raw PDF bytes, so the
  text was extracted locally in an isolated interpreter.

**What went wrong and was caught:**
* A new `prereg-*` tag broke the thesis test that every tag is named in appendix B. A named holding
  list was added and the question went to Mohamed (Q11); this was not a silent exclusion.
* A W1b grid missed one split's N_eq; a test caught it.
* My band in a W1a test was tighter than two roundings allow; it was corrected with the reason
  stated.
* W4a-5 held by 0.01 points and is reported that way.

**The hardware list was wrong in my notes.** It said 2× Pi 3B+ and 2× BeagleBone Black; Mohamed
has one Pi 3 **Model B** and two BeagleBone **Blue**, all 2.4 GHz. The 5 GHz contention test with a
third board is impossible without a purchase. That turned W1(b) into the 2.4 GHz campaign
(802.11b, 1 Mb/s, five boards).

**Phase 0 began:**
* 802.11b in the PHY model and in ns-3, with the identity check unchanged after the rebuild.
* The model's prediction that A12's equivalence holds up to the crossing and fails beyond it,
  registered in W1b.

---

# 2026-11-03 — G27: rules for the radio's own queued frames; none fits, and the model had a defect

**Asked:** "do g27". Plan approved in plan mode. The full record is in `predictions/G27.md`, F114
and F115.

**What was tried, in order.**
1. **Read Bianchi et al. 2007 §IV-A and §IV-B in full first.** The candidate rules come from its
   measured cards (smaller windows, zero counters, cards that misbehave alone and behave in
   contention), plus the vendor's burst mode. A shorter slot was added with no source, and
   labelled so.
2. **While planning, found that F76's reading had a gap.** Its registration assumed that an
   own-queue rule cannot act when both stations are saturated. Every saturated station holds a
   queue, so the saturated runs became a screen for each rule, not a separation.
3. **Copied the frozen event loop and parametrised it. The first test failed.** One saturated
   sender came out at 94.6 µs where the arithmetic says 101.5 µs, and at 27.9 µs, below DIFS,
   with zero counters. The hypothesis was a station joining its own group. It was counted directly
   from the frozen model's `on_send` groups, and confirmed: **F114**. Fixed in the new module only.
   The frozen file stays as registered.
4. **A smaller oddity, chased instead of tolerated.** The standard gap came out +0.39 µs high. The
   cause is the frozen model's slot grid moving to each arrival. The excess was checked against
   that convention's prediction at six offered rates and matched. Kept and documented.
5. **The size of the defect was measured wherever the model is used.** Capacity cells: nothing.
   F73's loads: 1–2 %. That turned up **one printed number that moves in its second digit**:
   the paper's ratios (Q9).
6. **The fast suite failed once:** thesis ch. 5's line count, which the new module raised to
   8924. The thesis now says "about nine thousand". That is a factual edit, flagged to Mohamed.
7. ⚠️ **My error: a stray tag.** `git commit` failed because the pre-commit hook could not find its
   program outside the venv. `git tag` and `git push` ran on the next lines anyway and published
   `prereg-G27` at the old head. Deleting it from the remote was refused by this session's
   permissions. The registration is identified by its commit, `5ec2eda`. Mohamed approved the
   deletion (Q10), and the tag is gone, locally and on the remote. The stray tag had also failed a
   thesis test: every `prereg-*` tag must be named in appendix B.
   **Lesson:** chain a commit, its tag and its push with `&&` inside one command; never put them
   on separate lines after a heredoc. Commit with the venv on PATH.
8. **Registered at `5ec2eda`, then run.** No rule survives in either state, and the result is the
   same under every calibration. All five registered expectations held. No verdict rests on a
   close call.

**Seen after scoring, kept apart.** A burst only while no other station is heard would fit both
the windows and the saturated runs. It was formed from these results, so it needs its own
registration and new measurements before it is anything.

---

# 2026-11-01 — the documents tidied: about 70 became about 25, nothing lost

**Asked:** "make them as few documents as possible … don't delete any data unless really old or
redundant … arranged clean and well documented … then update the guide too." Mohamed chose to move
every registration to `predictions/` and to merge old documents into `docs/archive/`.

**Done** (the plan and its map: `docs/README.md`, "Where did it go?"):
* The eight registrations in `docs/` were moved to `predictions/` with `git mv`, and an index was
  written. `git log --follow` reaches their first commits.
* Historical documents were merged verbatim, each under a heading naming its old path, into
  `audits/AUDIT_HISTORY.md` and three archive files. `TRADEOFFS.md` became the end of
  `DECISIONS.md`. The current part of `NEXT_STEPS.md` became `OPEN_ITEMS.md` §1. Every source line
  was checked present in its destination before the source was removed.
* About 120 files had their references re-pointed by a script, then checked by hand.

**Found on the way — the old path is sometimes data, not a pointer:**
* `src/authbc/ledger/store.py` is hash-pinned as timed on the board (`test_bench_session_hw`);
  editing its docstring would have invalidated the board timing.
* `src/authbc/sim/dcf_unsaturated.py` is checked byte-identical to its registered version
  (`test_spread_capacity`).
* Two tests read a registration *at its commit* (`git show 64322fc:docs/…`), where the new path
  does not exist.
* Three generators write the path into result-file headers.

All of these were restored to the old path, and the index lists them. The pattern is the
project's own: a reference can be evidence, and checking for a hash or a historical read before
rewriting is what separated the two.

**Also:** about 25 docstring lines went past the 100-character limit when paths grew, and were
rewrapped. `CLAUDE.md` said 28 literature PDFs were held locally; there are 29 (Kleinrock &
Tobagi was added on 2026-10-27).

---

# 2026-10-28 — Mohamed's choices on the review's options

He took every recommendation: see `DECISIONS.md`, 2026-10-28. Two changed what is printed:
* **Table 8 follows Eq. (4):** `nodes_by_eq4` in the generator. The raw file holds
  1/((Λ/b)t) unrounded, labelled "Eq. (4)", but without the 1 + ⌊·⌋. Rust becomes 290 and
  deferred 629; Python (57) and batches (643) do not move, because their brackets round up
  anyway.
* **Fig. 10 is recolored:** purple, orange and aqua. Blue against purple failed the validator
  under deuteranopia (ΔE 7.5) and aqua passes every pair (10.2). Red is kept for per-record
  signing, as in every other figure.

**Then the tracking documents were brought up to date** (OPEN_ITEMS G35/G36/H9 closed and a new
section I, NEXT_STEPS's current top, thesis/STATUS). **And the built PDF was read end to end as a
reviewer would:** twelve fixes, all wording or layout, listed in the change log. The one
substantive one: §2.3 still said "five constraints" over a list of six, with bytes, the
objective, counted as a constraint. That is the inconsistency S-04 was about, reintroduced by the
rewrite. A text dump of a PDF drops the cells that hold only digits, so the tables were checked
on the rendered pages.

---

# 2026-10-27 — the review of the 18-page paper, in the Springer Nature layout

**Doing:** applying `docs/review 27-10-2026/` (S-01…S-36, L-01…L-38) after Mohamed's decisions
(`DECISIONS.md`, 2026-10-27). The record of each item is
`docs/review 27-10-2026/CHANGE_LOG.md`; the sourced answers are in
`docs/revision/REVIEW_2026-10-27_FACTS.md`.

**How:** five workstreams in parallel. Four ran as forked agents in their own git worktrees
(`~/.cache/authbc-wt/{figs,fig1,refs,facts}`), each owning disjoint files and committing on its
own branch. I converted the paper in the main tree and merged their branches. All four hit the
session limit mid-task and were resumed from their transcripts after the reset; none lost work.
`main.tex` was assembled from a new body (`sn-jnl`, IMRaD) and the floats of the IEEE version,
followed by a script of edits.

**S-01, registered and run:** 420 ns-3 runs at 97 % delivery. Both crossings fell inside the
contention model's ±3 % bands (C 27.56 against 27.53, D 97.30 against 97.89), and all 90 repeated
runs were bit-identical. Outcome in `predictions/S01.md`.

**Found while doing it:**
* Fig. 6 printed 124.6 for a crossing of 124.549, rounded twice (summary to 0.01, then label to
  0.1). It now computes the crossing from the runs (workstream E found it).
* sn-jnl sets `\footnotesize` to 7 pt and `\scriptsize` to 9 pt. Tables now use the class's 8 bp
  table font, and the TikZ figure fixes its own sizes (workstream C).
* The "broken diacritics" of L-17 came from the class's OT1 encoding, not from the bib (D).
* S-11: both receivers check the group MAC before decoding (read in the code). Only a table note
  was ambiguous.

**Wrong turns, for next time:**
* A caption-rewriting regex, `\caption\{(.*?)\}\s*\\label\{X\}` with DOTALL, matched from the
  *first* caption in the file to X's label and deleted everything between. `main.tex` fell
  from 97 KB to 36 KB. It was rebuilt from the assembly plus a replayable edit script. Captions
  are now found backwards from the label and matched by braces.
* `scripts/capped.sh` returns as soon as systemd has the job: its exit 0 means "started". I
  took it twice for a green suite; the first run had stopped on a real failure (the status
  board's reference count).

---

# 2026-10-25 — readability: names, figures at print size, a copy-edited paper

Mohamed:
* remove Appendix B;
* Fig. 4 is hard to read;
* use scientific, readable names ("I don't know what the first and lean formats are");
* review every page and give options;
* then do all the recommendations except L2 and L3, in the thesis as well, with the same names in
  every graph and table.

1. **Names.**
   * "first format" → **record-linked format**; "lean format" → **frame-linked format**. The
     names say where the chain link travels, which is what moves the bytes (Fig. 3).
   * "keyframe" → **key record**: "frame" already means the radio frame.
   * The configuration is **AUTHBC**; the baseline is **per-record signing**.
   * Smaller terms are in `docs/DECISIONS.md`.
   * Code identifiers and data columns keep `lean`/`first`, so no artifact changes.
2. **Figures at print size.** Most were drawn 4.4–7.2 in wide and shrunk into a 3.5 in column, so
   their 8 pt text printed at 4–6 pt. All are now drawn at 3.5 in.
   * The exclusion figure's axis said "payload N" where the paper's payload is M.
   * Fig. 6 drew AUTHBC green where every other figure draws it blue.
   * Fig. 4 became a grouped dot plot with a colour-blind-safe palette.
   * Lesson: chaining `ruff && redraw` silently skipped the redraw twice when lint failed. I
     caught it only by looking at the images.
3. **The copy-edit** was assembled from a prose template plus the float blocks extracted from the
   file, so no number macro could be retyped into a wrong cell. Section VIII was split into
   Results, Robustness and Security Evaluation; the capacity derivation moved to Appendix B; the
   peak-age remark became a footnote; the paper gained a notation table and the sentence that
   explains "registered".
4. **Two of my recommendations reversed earlier decisions of Mohamed's**, and the review did not
   say so:
   * T5, the expansion of AUTHBC (2026-10-08);
   * L5, the exclusion as the first result.

   The tests that encode them failed and showed it. Both are applied, as instructed; both were put
   to him, and the tests now record the new decisions.
5. **One recommended term was wrong:** "analytical contention model". The model is an event
   simulation, so the paper says "contention model".

# 2026-10-24 — the revision written into Mohamed's 2026-10-12 paper

Mohamed: "edit the latest uncommitted main.tex"; hardware items not to be stated, not even as
future work, until purchased.

1. **His version committed as his** (87bd25a), then made green (6764ce1).
   * The block diagram and the capacity figure shared the label `fig:nmax`, so the capacity
     figure's references pointed at the diagram.
   * Two captions were over two lines.
   * The AI-use statement had been removed, and was restored.
   * Tests that matched lowercase run-in labels now accept his Title Case.
2. **The revision text, every number through `paper_numbers.py`.** Sixteen new generator
   functions, each refusing to run where its artifact stops saying what the text says in words.
   Two of those guards fired on claims I had written earlier:
   * the trace link count (36 000 counted where 3 000 were traced, rows repeated per batch);
   * F104's "within 1.5 % at frames of 178 µs and longer". 802.11p at 12 Mb/s is 2.9 % off at
     226 µs; what holds is by rate.
3. **Six references added and checked against their registries.** Three held PDFs I added on
   2026-10-21 had no manifest row; they have one now. The paper is 15 pages.
4. **A12 left out:** it only prepared a hardware test.
5. **The first clean gate failed four quote tests, and they were right.** Rewriting the
   Limitations and the energy table, I had dropped four disclosures that earlier tests pin by
   their words, and renamed the table's rows:
   * the batches of two, three and eight serve the capacity rule alone;
   * hidden stations, which would lower the capacity, are not in the two-disc test;
   * the first format's codec is the slower one in this prototype;
   * unequal power with capture raises the capacities.

   All four are restored word for word, and the table's rows have their names back.
6. **Mohamed, the same afternoon:**
   * use his block diagram;
   * remove the generative-AI statement and anything that shows AI made the paper;
   * give every result a figure or table that answers its reviewer point;
   * then the thesis.

   The diagram was his file all along, byte for byte, but squeezed into one column; it is now
   full width with a caption for the whole system. Five figures (`analysis/figures_revision.py`)
   and six tables were added, and the registration table went into the appendix (his choice over
   a supplement).
7. **Drawing the figures found five things the text had wrong.** Each was checked against its
   source before it was fixed.
   * **The batch controller's peak ages.** Fixed b = 4 showed 124 ms against Age Under Loss's
     84 ms. The capacity source sends each frame within the *next* period, so peak age is 1.5
     periods; the text now says so (F113). The letter's "20 ms" saving was 21 ms.
   * **The margin claim was too wide.** "Wherever p ≤ ε − 0.02, intervals included" holds at the
     paper's ε = 0.05 only. The new generator guard (`margin_rule`) refused to run: the design
     misses by its interval at ε = 0.1, p = 0.08 under Gilbert-8 *and* under bit errors. I had
     found only the first.
   * **"5 of 192 bursty cells" in three documents.** The source says 5 of 192 cells, all
     bursty: the 192 are the four equal-loss processes.
   * **My first description of the flood rig.** I described a sender host; it is a second process
     on the same board.
   * **An unsupported cause, and a false origin.** A "likely cause" for the model's fast-rate error
     contradicted F104 ("not established"). "An external review" was written for experiments that
     answer objections the revision plan *anticipated*: the reviews have not arrived.
8. **The thesis carries the revision, chapter by chapter** (his choice over one new chapter). It
   is 151 pages. The AI paragraph of the front matter is gone. Future work no longer lists the
   hardware items (more radios, meter calibration) or what is now done (compiled receiver,
   spread swarm).

# 2026-10-22, evening — A8's energy, and why the SIH airplane dived after takeoff

Mohamed: assume the sensor calibrated, re-fly the fixed wing for completeness (plan approved).

**A8 energy.**

* The Arduino was re-attached by `usbipd`, and the rig check passed twice (live, then against
  the board's record).
* The board timed the compiled sender first. The expectation was registered, then the meter
  read in three runs, nobody on the board.
* The control landed inside October's range (118.0 µJ).
* The compiled sender metered 17.1 and 60.7 µJ per record, both below my ranges, because the
  compiled loop draws 0.65 W, not Python's 0.75. The plan's statement held (F112).

**The airplane's descent: one wrong diagnosis, then the right one.**

1. While choosing the fast profile, a checker found that every airplane flight, registered
   ones included, touched the ground after takeoff for 80–100 s; GPS and the global altitude
   agreed.
2. I read PX4's controller, found the altitude first-order hold, and committed it as the cause
   with a climb-out waypoint as the fix. The waypoint changed nothing, and a 25 m/s airplane
   circled it for 15 minutes.
3. One flight with the controller's setpoints logged showed the cause directly: TECS's
   reference altitude started at sea level, 490 m under the airfield, and climbed at 3–5 m/s.
4. Three seconds in manual mode before the mission (a gap re-initialises TECS) fixed it. The
   addendum was corrected in place, with the first attribution kept visibly.

Lesson in the memory notes: log the internal state an explanation predicts before calling it
the cause.

**A9-fast.**

* Profile chosen on mission 98 by a ladder fixed in the plan: the airplane with the brake
  removed and 12 N; the VTOL with the brake removed only, since raising its thrust failed its
  takeoff ("unable to reach heading").
* Registered with every development flight listed. All 20 missions flew at the first attempt,
  each within 1 m/s of its drawn speed, with no touchdown.

# 2026-10-22 — A9's thirty flights, and two clean gates that failed

**The fixed wing would not fly the registered speeds.** The registered script set
`FW_AIRSPD_TRIM` to the drawn cruise and left `FW_AIRSPD_MAX` at PX4's default, below it. Airplane
mission 2 circled its first waypoint for 20 minutes. Keeping the maximum 5 m/s above the trim
(3fd8fa3) was not enough: SIH's airplane never went faster than about 15 m/s through the air.
Missions 2 and 6, commanded at 19–20 m/s, dipped and circled again. The failed logs showed this
(altitude, airspeed, mission sequence), so I asked rather than tuned. Mohamed capped the cruise
at 15 m/s (299571a). All 30 missions then flew at the first attempt. The attempts flown under
the earlier procedures are kept, unused, and listed in `predictions/A9.md`.

**A surprise in the sizes, run down before writing.** Half of the airplane's position deltas
were exactly zero at 12 m/s. The raw topic had none. Its samples alternate 16 and 24 ms apart,
and holding them on the 20 ms grid repeats every other one. A nearest-sample option measured
the effect: ratios move by ≤ 0.007. But my A9-3 held at 9 fields only through this artefact,
which the outcome says (F105).

**Clean gate 1 (23784c6) failed** `test_fast_suite_size`: two new tests, and the guide's count
not updated. Local runs could not show it, because Mohamed's uncommitted `refs.bib` adds two
citation tests here (2389 local, 2387 committed). The count is now taken from the clean
worktree.

**Clean gate 2 (6696614) failed a test untouched since July:** an ECDSA test asserting a 70–72 B
DER length, which fails once in about 512 runs (F106). The test was fixed to an exact length,
not widened. A deterministic case was added.

**Later: pi-B switched on (H4), and why the fixed wing stopped at 14 m/s.**

* **Board set-up, nothing system-wide.** pi-B got a worktree of the branch beside its old
  clone, which has uncommitted July edits and was left untouched. It also got a project venv,
  rustup 1.99.1 in `~` (the host's compiler) and liboqs 0.16.0 with the host's options, built
  with cmake and ninja from a throwaway venv.
* **Harnesses committed before any timing.** The A7 flood harness and the A8/A13 driver were
  committed first (8824e91, 2719fba); the board printed their SHA-256 before running.
* **Runs.** One sequence, no logins while it ran. A8/A13 and A7's costs finished.
* **The reboot.** The board rebooted at ~10:17, 16 minutes into the flood: Mohamed had jostled
  its power supply (flags were clean before and after every part). The flood was repeated whole rather than
  completed, and the interrupted rows kept: they agree within 0.013.
* **The fixed wing.** Throttle was pinned at 100 % with airspeed stuck at 14 m/s. The source
  showed SIH's linear damper; one diagnostic flight with it removed, and one with doubled
  thrust, each reached 21 m/s (F107). I had reported the commanded 15 m/s as flown: corrected.

# 2026-10-20 — the reviewer revision (`docs/revision/REVISION_PLAN.md`): two failures and a proof

Branch `p11-reviewer-revision`; per item, `docs/revision/STATUS.md`; registrations and outcomes,
`predictions/`.

**The machine ran out of memory at 01:02** (WSL's own init was OOM-killed). Cause: two uncapped
Tamarin proofs (5.7 GB and growing), the frozen test gate (4.2 GB), ten ns-3 runs (3.4 GB) and the
editor, against 14 GB + 4 GB swap. Lost: about 2.5 h of A2 runs, because the driver wrote its
checkpoint in submission order, and everything under `/tmp`. Fixed at the cause, not the symptom:
every long job is a memory-capped systemd unit (`scripts/capped.sh`, one slice capped at 8 GB),
drivers checkpoint in completion order, logs and the clean gate live under `~/.cache`.

**The clean fast gate failed one test on 3b06582:** `test_nearly_eight_thousand_lines` — the
revision's new modules (freshness rule, admission, stream schemes, ledger audit) took `src/authbc`
from under 8 000 lines to 8 617, and ch. 5 still said "nearly eight thousand". A count that went
stale, caught by the test written for exactly that; local runs of the touched test files had not
included it. Fix: the sentence says "about eight and a half thousand", the test holds 8 250–8 750
and now also checks the sentence. The thesis PDF is rebuilt after H1 (it would pick up the
uncommitted `thesis/numbers.tex`). **The next gate (6029148) failed one test the same way:**
A9's flight script imports `pymavlink`, which is kept out of the declared dependencies and was
allowed in one named file only; the A9 commit had been checked with its own test file alone. The
allowance now names both flight scripts. Twice in a day: a commit is checked against the whole
fast suite, not the files it touched.

**Tamarin (A6): what made the proofs end.** The registered model settled 3 of 9 lemmas; a model
without the hash chain still did not settle its two counter invariants (heap, 1 GB), and the six
lemmas that "verified" in seconds there had used those unproven invariants as `[reuse]`
assumptions. **Those verdicts were never counted.** Bisection on theories of five lines found two
causes: (1) a counter kept in a state fact keyed by a public name — keyed by a fresh session id,
Tamarin treats the fact as injective and the invariant proves (sender: 2 steps; receiver: 1 474);
(2) a receiver whose first acceptance also drew the fresh id — with a start rule of its own, the
induction ends. A gap written as `%last %+ %1 %+ %k` in the pattern did not end either; the
registered `Less` restriction does. Durable record: `predictions/A6.md` (outcome), the models in
`formal/`, the proof output in `formal/proofs/`.

**A traced ns-3 run was not its untraced run (F87).** A smoke test of the spatial driver's new
`--trace-links` ran one seed with and without the option: 471 against 470 frames. The links
were picked by a variable built with `CreateObject` and then given stream 12288 — but building
it took the next automatic stream index first, shifting every later stream (F37's mechanism).
The A10 queue had started 12 s earlier on the links binary with the same pattern; stopped,
nothing written. Fixed with the stream as a construction attribute; the links identity record
now holds traced = untraced = published, digit for digit, for C (seeds 1, 2) and D (seed 1).

---

# 2026-10-09, night — four weak points of the review, worked in parallel (F84, F85)

**What we were doing.** Mohamed: "fix the first 4 weak points as recommended in parallel" — the
idealised channel, the applicability of the design, what the introduction leads with, and the
prototype on more than one core.

**How "in parallel" was done.** Two things needed machines and time: the board (six minutes)
and the simulator (two hours). Both were registered first and started; the writing was done
while they ran. The order was set by the longest job's registration, not by the numbering.

**The channel.** Before writing a model I read the simulator's source for what it does with
two preambles that arrive together: it keeps the strongest and asks whether it is 4 dB above
the rest. That made the model one rule on top of the access-rule model, with a threshold that
is read and not chosen. An exploratory run (disclosed) sized the grids. Then the part that
took judgement: at a realistic radius most stations sense each other by preamble, and a
station that locks onto neither of two colliding frames may think the medium idle. The model
cannot show that. I did not try to model it in an evening; I registered a *bracket* for that
radius and a point for the radius where the effect cannot occur, and wrote down that I
expected the larger radius to come out "a few percent" lower. It came out 0.5–0.7 % lower.
All four predictions held, and the model is within half a percent of each.
⚠️ **A number of mine was wrong on the way:** I wrote the energy-detection range as 30 m in a
draft of docs/02; computing it gave 36.9 m. The small disc had been planned at 18 m radius —
36 m across, 0.2 dB inside the range — and was reduced to 15 m before registration. The
verification of constants (Law 2) was done after the sentence was written, not before; it
caught the error only because it was done at all.

**The board.** Expected near-linear scaling; got 1.90, 2.70, 3.36. Two of five registered lines
failed. "2.2 cores" had been in the paper and the thesis since the morning as if it were a
property of the board; it was a product of three numbers. The board needs three cores. This
time nobody logged in during the run: started 16:31:29Z, first read 16:37:58Z.

**The introduction.** Reordered to lead with the capacity rule. The first draft of the new
first item credited the fitted constant to the mechanism that earlier analyses lack — the
wrong way round (they have the ties; they lack the detection window). Caught on a proof-read
of the built text, before any commit.

**What is left open by it:** hidden stations (G35) — the real remaining doubt about the
capacity; the asymmetry between the abstract and the reordered introduction (G36, Mohamed's);
why the cores do not add up (G37, optional).

**Record:** F84, F85; `hw/BENCH_SESSION.md` (multi-core, with outcome);
`predictions/NMAX_DIRECT_EXPECTATIONS.md` F7; `docs/02` §6h.

---

# 2026-10-09, evening — the review's last two items: four sources read, the closed form quoted (F83)

**What we were doing.** Mohamed: "yes for both" — the four related-work gaps and the no-fit
closed form.

**How the sources were found and obtained.** Each of the four starting papers was looked up in
OpenAlex for an open copy (no account, no e-mail in the request). Two had one: a university
repository copy of the aggregation paper, and an arXiv version of the ADS-B survey. Two were
closed (Kaul 2012, Park 2003), so I looked for an open source that covers the same ground and
found the survey by the first paper's own group (arXiv) and Pannetrat & Molva on the NDSS
site, which also describes Park's scheme. Each file went into its own empty folder, was
checked to be the paper it claimed to be, and was read as extracted text. Nothing behind a
login was fetched.

**Read before written.** Two were read whole (8 and 12 pages). For the two surveys (22 and 30
pages) I read the sections that bear on this paper and recorded which in the register — the
rule for long sources since Bianchi 2007. Every sentence the paper gained quotes a figure or a
phrase I can point to a page for.

**What reading changed.** I expected four sentences of positioning. The age-of-information
survey gave more: its *peak age* is our freshness expression term for term, including the
b/Λ that the thesis had kept as a "worst case" without a better reason than sampling
quantisation. I checked the identity against the survey's Eq. 6 before writing it, and wrote
it as what it is — an observation from someone else's definition, made late.
*And one sentence I had drafted was wrong until I read the paper:* I had meant to write that
802.11n aggregation "is not used for broadcast". The source is stronger and more specific:
the aggregate formats require one receiver address, and it says so in terms. The sentence
quotes that.

**The page count.** Five sentences and four references took the paper from 10 pages to 11.
I had trimmed twice that day to hold 10 and looked for a third 250 words; what was left to cut
was content. No decision fixes a page count, so it stays at 11 and is reported.

**Record:** F83; `docs/literature/README.md` (the 2026-10-09 section); `HELD_LOCALLY.csv` (24);
`tests/test_citations.py::TestTheFourSourcesAReviewNamedAsMissing`.

---

# 2026-10-09, later — the review's five decisions carried out (F81, F82)

**What we were doing.** Mohamed: "go ahead for decisions 1–5" — the receiver keeps frames; other
batch sizes simulated; the certificate column read in time; the exclusion count split by cause;
the scheme sentence out of the abstract.

**Order, and why.** The batch-size runs first, because their predictions had to be committed
before any run and the runs take two hours (`64322fc`, then 630 runs in the background). Then
the receiver, because its time is in the paper and must be re-measured on the board.

**The receiver, test-first.** The tests were written against the receiver as it was and failed
on import, as they should. One of them was written from a suspicion formed while reading the
receive loop: *the first record the store declines decides the frame* — so what if the first
record is a harmless duplicate and the third is the lie? The test built that frame (records 0
and 1 repeated, a different record 2, properly signed) and the old receiver called it a replay.
⚠️ **The fix for "evidence is not kept" would have kept evidence of only some equivocations had
the tests been written after the code.**

**Re-timing: a control before the change, in the same session.** The morning's figure was from
another boot of the board. Rather than compare the new receiver with it, the old receiver was
timed again first (1.4159 ms against the morning's 1.4112, 0.34 % apart), then the new one
(1.4260). The expectation — 1.00 to 1.02 times the control — was committed before either run
and before the new receiver existed in the repository (`61a4b4f`).
*What went less well:* I logged in to the board four times during the second run. This is the
same mistake as during the morning's energy control, a few hours later. The figure is a median
and the sender's rows did not move, but the rule I wrote for myself that morning was "nothing
is asked of the board until a run's expected end" and I did not keep it.

**A name I did not change.** The receiver's new dictionary is `_frames`; the sender in the same
file already has a counter called `_frames`. I noticed after the board had timed the file.
Renaming would have made the repository's receiver differ from the timed one by a few bytes
that change nothing — and then the hash test, added for exactly that purpose, would be holding
a file that was never timed. The name stays.

**Certificates.** The review's hand arithmetic (159.9 and 51.4 B per record) was written down
before the code; the regenerated ladder gives 159.925 and 51.41. Every other cell of the file
was compared with its previous value before the new one was accepted.

**A correction to my own review.** F80 offered an "8.1 % closed form" as something new. While
registering the batch runs I read the registration of F5 again: the exact closed form, 5.5 %,
has been in `docs/02` and under test since 2026-10-08. It is the lesson of F9 and F65 a third
time — search before deriving — and the prior work this time was the project's own.

**The batch sizes, when they came in.** 630 runs, two hours. All six predictions inside their
bands; where the line and the model parted (eight records, 2.4 %) the simulator is nearer the
model. The weaker expectation I had written beside them was right about the trend and wrong
about the middle cell, and is reported so.
*One thing I did while waiting:* looked at the finished cells with ninety runs still to go, and
saw that the scoring function would already have scored the unfinished one. I tightened it
before writing any result. Looking early changed no number; it is said in the outcome anyway,
because "I looked, and then changed the analysis" is a sentence that should never be left for
someone else to find.

**Record:** F81 (receiver, certificates, exclusion split), F82 (batch sizes);
`hw/BENCH_SESSION.md` (re-timing, with outcome); `predictions/NMAX_DIRECT_EXPECTATIONS.md` F6.

---

# 2026-10-09, afternoon — the paper read as a supervisor would read it (F80)

**What we were doing.** Mohamed asked for the paper to be audited as a supervisor would:
contradictions, tone, passages hard to read, and whether the concept is sound and publishable.

**How it was read.** Start to finish, once for the argument and once line by line, with
`paper/numbers.tex` open beside it; every suspected contradiction was then checked against the
result file or the code before a word was changed. Six of the candidate contradictions were of
one kind: a sentence written before the hardware session of the night before and not revisited
after it (the abstract's "contention is simulated", the Method's "the same board", the
receiver's "the channel binds first").

**What reading the code found that reading the paper could not.** The threat model promises
"transferable evidence" of equivocation. The store keeps two records and no signature. The
test for it (`test_two_different_signed_records_for_one_sequence_number_are_kept_as_evidence`)
had always passed: it counts the pairs and never asks whether a pair can be checked.
⚠️ **A test named for a property is not a test of the property.**

**Two things I checked and did not change.** The certificate column (per frame against per
500 ms) and the exclusion count (three of eight rest on the format): both are stated in the
text now, and both are Mohamed's to decide on (G29, G30). The numbers were not touched.

**One number computed and deliberately not recorded as a result:** the closed form with nothing
fitted, 8.1 % at worst over the eighteen crossings. Computed after the data, for the review.

**Fitting it in ten pages.** The rewrites took the paper to eleven. It came back by saying once
what had been said three times (freshness-not-MTU is in the introduction, the constraints and
the conclusion; it was also in two results paragraphs).

**Record:** F80; open items G28–G34; `tests/test_evidence_claim.py`.

---

# 2026-10-09, night — the boards were switched on

**What we were doing.** Mohamed switched on the two Raspberry Pi 4, wired the meter and
downloaded five papers. The plan: read the papers; run the contention experiment registered
that morning; then the bench session.

**The papers (F72).** Read before anything was written from them. Nothing overturned; two
things became firmer (the tie mechanism has two independent sources; the linear cost of
aggregate signatures on the sender's link is one scheme's own statement).

**The boards as found.** pi-A answered with a new host key: re-installed, Debian 13, Python
3.13, `sudo` with a password. The meter read 1 V until a common ground was wired. Neither was
worked around silently: the radio sessions on pi-A were started as root through `systemd-run`,
nothing was installed on it, and the timings went to pi-B, which still has July's software.

**The contention experiment — what was tried, in order.**

1. *Probe, then the registered session.* The kit worked first time. Two points inside the
   band, the third at 0.46 of the prediction. Losses paired by direction: collisions.
2. *Looked for the cause instead of averaging.* First thought: the link (control: 0 lost of
   17 600 — no). Then the model's make-up at two boards (ties and a 4 µs window — no variant
   fitted all three points). Then **August's own files**: the receiver's timestamps put one
   saturated sender's frames 2.019 ms apart, where the standard gives 2.078 ms.
3. ⚠️ **A wrong turn, caught by arithmetic.** I had dismissed a "burst" explanation ten
   minutes earlier *because* August's write-up said 1.995 ms, matching a prediction of 1.99.
   Recomputing the prediction from the frame's real length gave 2.010 ms before any backoff —
   more than the "measurement". Both August figures were wrong (F74). **A number I trusted
   because it had been validated was the thing hiding the answer.**
4. *Searched before explaining* (the rule of F65, kept this time): Bianchi et al., INFOCOM
   2007 — six commercial cards, none keeps the standard's backoff; and the kernel commit that
   switches Broadcom's frame burst on.
5. *Registered a follow-up, then ran it* (`06f1bfa`): frame burst off, one sender, a repeat.
   All four predictions failed, two of them at the top load only. ⚠️ **After the first of them I believed frame burst
   explained a third of the gap; the repeat I had registered gave the same number with it on.**
   Without the repeat that sentence would be in the thesis.
6. *Registered the textbook case* (`9a85afa`), writing down that I expected about 7 %. Two
   saturated radios lost 12.4 %; the standard gives 11.8 %. **The prediction held and my
   expectation was wrong** — the contention is the standard's; what is not is how a radio sends
   its own queue.
7. ⚠️ **What I should have seen when designing the experiment:** two boards can fill the
   medium only if each sends often, so each often holds two frames — a state the capacities
   never visit. The "sharp" two-board case was sharp about capture and blunt about this.

**The bench.** pi-B logs an under-voltage at every boot, which blinds the script's throttling
test; validity was taken from the kernel's log and from the signature timings matching July's
within 0.4 %. Lean sender 0.87 ms, receiver 1.41 ms: both under the ranges written down,
because the desktop baseline had been taken on a busy machine. Batch verification 0.46,
inside its range. **The meter's sync wire is on neither board; no energy was measured, and no
substitute method was improvised.**

**Small things that cost time.** `pkill -f` killed its own shell again (the string was in the
command line). A backgrounded `cd … && nohup …` over ssh keeps the channel open. The boards'
`awk` has no hex conversion. The PC slept and dropped the Arduino's USB link.

**Durable record:** findings F72–F77; `results/hw/channel/CONTENTION_RESULTS.md`; the three
registrations; `docs/OPEN_ITEMS.md` G4, G9, G19, G26, G27.

**Later the same morning — "make sure the hardware side is correct and honest" (F78).**
Mohamed attached the sync wire to pi-B. Before using it:

1. *Tested the wire with a known pattern.* The window flag followed an 8.00 s window exactly.
   The same capture showed the voltage reading 0.28 V lower with the line high. Repeated with
   the line alone, five cycles, and an unconnected pin as a control: a loose ground.
2. *Asked whether the published numbers had the same fault,* before anything else. July's raw
   captures: −1 to −4 mV. Then re-ran the reducer on all five stored pairs: identical, row for
   row. ⚠️ No test had ever run that reducer.
3. *Read the three scripts and the sketch against the datasheet.* The calibration is the
   0.1 Ω one. The validation script described itself wrongly ("a fixed record rate"; it is a
   tight loop) and carried a flag that could not be switched off.
4. *A manifest with hand-entered metadata.* The design row's run said Python 3.11.2 where the
   other three said 3.12.13. Tested rather than assumed: the same pipeline on pi-B under
   3.12.13 gives 98.9 % of that run's rate; the system 3.11.2 cannot import the crypto library.
   The entry was wrong, the measurement was not.
5. *Wrote the check that would have refused this rig* (`hw/rig_check.py`), with limits from
   July's captures, and ran it. Ground: passed (re-seated meanwhile). ⚠️ **It then failed on
   something I had not been looking for**: four busy cores brown the board out in 40 ms.
6. ⚠️ **Did not measure.** The tempting argument — energy windows load one core, and one core
   holds — would have relaxed a rule on the morning it was written. Twice of two tries failed.
7. *Found on the way:* the paper said the model was "composed from separately measured times
   and powers", and the power is the median of the same metered runs; and both documents still
   said the lean codec had not been timed, four hours after it was. And the lean sender, by
   its timing, costs nearly three times the energy per record of the first format the table
   shows — now printed, as an estimate.

**Durable record:** F78; `results/hw/energy/rig/README.md`; `hw/RIG.md` §8 item 7; G26.

**And then the rig passed, and four runs were metered (F79).** Mohamed swapped the two boards'
supplies and sensors; the branch that holds four cores now feeds pi-B.

1. *The check failed twice more before it passed, for reasons of mine and of the PC's.* On a
   board just booted the script's fallback for driving the sync pin gave up before the system
   had made the pin writable (it waits now). Then the PC had dropped the Arduino. Then: every
   line passed, +3.49 W with four cores at 5.07 V.
2. *Wrote the four expected ranges and committed them* (`a38994f`) before starting anything.
   The first run is a control — July's baseline row on this board and sensor — because the
   power constant in every prediction came from the other board through the other sensor.
3. *Control: 116.2 µJ, 2.2 % from July's.* The rigs agree.
4. ⚠️ *I disturbed my own measurement.* Checking progress, I logged in to the board during the
   control's second load window; that repetition reads 4 % high. Kept, reported, and from then
   on nothing was asked of the board during a run. The next run's five repetitions agree
   within ±0.25 %.
5. *Lean sender: 155.4 µJ with four records, 273.1 with one; JSON row 120.9.* All four inside
   their ranges. The lean sender costs 2.7 times the first format's energy per record — the
   number the energy table had never carried.

**Durable record:** F79; `results/hw/energy/e2e_2026-10-09/README.md`;
`results/raw/energy_runs.csv`; `hw/BENCH_SESSION.md`.

---

# 2026-10-09 — "solve all the issues": what could be closed from here, and what could not

*Mohamed, after the audit: "solve all the issues and contradictions except the front matter".
The audit had left five: contention never measured; three older papers not obtained; few
references and two gaps of reading; superseded figures among the results; the sensor never
calibrated. Durable records: F68–F71; registration `456a4e7`.*

## What was reachable

Nothing physical. No board answered and no meter was attached, so every hardware item was
reduced to its last step and left there, said plainly. Papers were sought through open indexes
(OpenAlex, Crossref, Semantic Scholar, CORE, arXiv) with no identifier of the user in any
request.

## Reading

Two sources were obtained and read: a general survey of UAV networks (Gupta et al.) and one of
the four aggregate-signature schemes the thesis knew only through another paper's table (Wang
et al.). **The second corrected a claim (F68).** Both documents said the cost of n messages is n
times the cost of one. That is what each signer sends; what the *aggregator* forwards is one
compact aggregate. The claim had been written from a table that counts the first link. It is
the supervisor's kind of comment — an assertion one size too wide — found by doing the reading
the thesis had said it lacked.

**Tried and not obtained.** Three CC BY papers are served only behind a script challenge, by
their publishers and by the public aggregator alike. I did not work round it. Three more are
closed access. They are listed by DOI for a browser (G23, G24, G8).

**A source read in part is now recorded as read in part.** The thesis said every source was
read in full. For a 32-page survey and a 60-page standard that was not true of every section.
The sentence now says what is true, and the register says which parts.

## Contention

A real experiment was designed for the boards on hand, and registered before any board was
switched on. The useful idea came from asking what two radios can show that three cannot:
with two, the only receiver is the other transmitter, so capture — the thing that would blur
a comparison with a model that has none — cannot happen.

**Checked before registering, and it found something.** The model had only ever been compared
with ns-3 at 28 nodes and more. Run at two to five, ns-3 agrees within 5 % from three nodes up
and is 9–18 % below the model at two. A prediction registered without that check would have
carried an unknown bias into the one case meant to be sharp.

**The check itself first crashed.** ns-3 aborted at 116 frames per second: the driver's "one
period" of jitter exceeded the scenario's guard by one unit in the last place (F69). Diagnosed
by running the binary by hand; fixed in the driver with a test over a sweep of rates.

## Tried and wrong

* **Splitting the work into two commits.** The registration had to be a commit of its own. I
  staged it, stashed the rest, found that the test counts differ in that tree (two fewer
  bibliography entries mean fewer parametrised tests), corrected three count lines — and the
  stash then conflicted on those lines when restored. Resolved by hand and verified identical
  to what had been set aside, file by file, before the stash was dropped. Do the count before
  the stash.
* **A test that needed a PDF library nobody had declared.** Written, then caught by the guard
  added yesterday before it was ever committed. The guard earned its place in a day.
* **Two locally held PDFs appeared as "in the repository"** while their manifest lines were
  stashed. An artifact of the split, not of the repository; they were moved aside for the check.

## Layout

The three superseded figures and the old envelope table moved to an appendix of their own.
The history is as visible as before; the results chapters now show only what is current.

---

# 2026-10-08, later — the paper and the thesis read whole, as built

*Mohamed: "audit the paper and the thesis and make sure they are strong and complete and will
not have any future comments from any supervisor". Nobody can promise the last part. What could
be done was to read both documents as an examiner would and remove everything that reading
found. Durable records: F63–F67; open items G22–G25.*

## Method

1. **The deliverable, not its source.** Both PDFs were converted to text and read end to end —
   10 pages and 100 — beside a list of the *kinds* of comment the supervisor's review had made
   (a headline that does not match its table; a count that moves; a claim wider than its
   evidence; a missing comparison; a name never defined).
2. **Mechanical checks first**: LaTeX and BibTeX logs, placeholders, references that print
   without an identifier, phrases the review had objected to.
3. **Every suspicion checked at the source before a word was changed** — a number against its
   CSV, a formula against the code, a sentence against the chapter it summarises.
4. **Everything typed in the fix is pinned by a test.**

## What it found

The paper: no result moved; twelve defects of presentation (F63). The thesis: six statements
that were wrong and seven that had gone stale, a test cited in the conclusions and reported
nowhere, seventeen places where a table ran off the page (F64, F67). And one thing that matters
more than the rest:

**The derivation written this morning had prior work, and no search had been made (F65).** One
query found a 2021 analysis of periodic 802.11p broadcast with the same first mechanism. It is
now credited, and what this work adds to it is stated. That is F9 a second time: in July the
project rediscovered a published broadcast model and lost a novelty claim, and wrote down
"search before deriving". The rule did not survive one busy day.

## Tried and wrong

* **A false alarm of my own.** Checking that the generator's default stream was unchanged, I
  compared lists of records from two copies of the module and got "different" — the two copies
  define two classes, and a dataclass is equal only to its own class. Compared field by field
  they are identical. A check has to be checked.
* **A guard I nearly widened.** The registry lists RFC 9575's editor apart from its authors, so
  my entry failed the citation check. The quick fix was the override that exists for registry
  abbreviations; a test allows that override for exactly one entry and requires a held file.
  The entry now cites the RFC as the registry does, with the editor in a note.
* **Three sources I could not get.** The open-access paper by the authors of the broadcast model
  is behind a cookie redirect that refuses scripts. I did not work around it; it is G23.
* **The module figure** first drew an arrow through two boxes, and the byte table wrapped its
  hex column. Both were seen only by rendering the page and looking.

## What was not done, on purpose

Superseded figures stay where they are (a choice of style, for Mohamed). No new experiment was
run. Nothing was added to the reference list that was not read.

---

# 2026-10-08 — eighteen decisions taken, and the work they asked for

*Mohamed answered every open point with an option, and: "handle all in parallel but in the
correct logical order to save time and credit". The decisions are in `DECISIONS.md`. This entry
is what was done under them, in the order it was done, and why that order.*

## The order, and why

Long unattended jobs first, each after its prediction was committed; writing while they ran.

1. The decisions recorded, the pull request to `main` opened (not merged — his to merge), and a
   new branch cut so the request he reads stays fixed.
2. PX4 download and build started; the fresh-seed campaign (F4) registered, committed, launched.
3. While both ran: the derivation, the bench-session kit, one paper read, thesis chapter 2.
4. The simulated flight, registered before it was flown.
5. The derivation's predictions (F5), registered before their runs; queued behind F4 because the
   doubled contention window needs a rebuilt binary, and a campaign's binary is not replaced
   while it runs.

## The derivation (decision 14-c) — F58

The airtime line had a fitted slope "near 1/W₀" that nobody had explained. Writing down how a
frame can be lost here gave two mechanisms — a tie between backoff counters, and the 4 µs in
which a transmission cannot yet be sensed — and a closed form with no free constant that put
the eighteen crossings within 5.5 %. An event simulator of the access rule, 150 lines sharing
nothing with ns-3, then reproduced all eighteen within 1.2 %.

**Tried and wrong the first time.**
* The simulator's first version delivered 0.005 too much everywhere. It handled a frame arriving
  within 4 µs *after* a counter runs out and not one arriving just *before*: half the window.
  Found by comparing with one ns-3 cell — which is why the agreement with the eighteen is
  recorded as a comparison and not as a prediction.
* Its first loop never ended when the detection window was set to zero (a unit test found it).
* I wrote that the fit "had found the slope to three figures". It had not: the tie term's slope
  equals the fitted 0.071 at the *mean* occupancy of the crossings and varies by ±25 % cell by
  cell. Corrected, with a dated note in the registration, before any F5 run.

**Then it was asked for something it had not seen (F5 → F62).** Six crossings were registered
before any of their runs, with a ±3 % band: the contention window doubled, and loss levels of
2 % and 10 %, each for the baseline and the design. The doubled window needed a new option in
the ns-3 scenario; the rebuilt binary first reproduced nine stored runs bit for bit, and the
option at its default value gave the default's output. 1,080 runs later:

| case | registered | ns-3 | error |
|---|---|---|---|
| baseline, window doubled | 39.09 | 39.18 | +0.23 % |
| design, window doubled | 139.03 | 139.61 | +0.42 % |
| baseline, 10 % loss | 46.77 | 47.36 | +1.26 % |
| design, 10 % loss | 165.30 | 166.79 | +0.90 % |
| baseline, 2 % loss | 22.49 | 22.40 | −0.39 % |
| design, 2 % loss | 79.65 | 78.27 | −1.73 % |

All six inside the band, recounted from the run files by a second route. Two simpler readings
were written down beside the first case before its runs and both missed: scaling the fitted
line by 1/W gives 53.4, the closed form 42.6; ns-3 gave 39.2. Doubling the window buys 11–12 %
more neighbours, not twice as many — stations that count down for longer wait together more
often, so the tie probability does not halve.

## The simulated flight (decision 13-a) — F60

PX4 v1.17.0 needed no system packages, but its recursive download stalled for twenty minutes on
simulator models the build does not use; killing it left four small libraries cloned and empty,
and the build failed twice until each was checked out by hand.

The sizes came out as predicted and slightly better than the generator's. Two predictions did
not hold as written: the 0.2 s comparison missed its range by 0.04 B (the flight is more dynamic
than the real logs), and the timing statistic could not be scored because **the measuring host's
wall clock was stepped back eight times during the flight**. The stream's regularity was
recovered from an interquantile spread and a second capture on a monotonic clock: 20.0 ms,
±0.37 ms.

**Tried and wrong the first time.**
* The first flight hung at 28 m waiting to reach 29: the vehicle settles under the commanded
  height. The climb is now over when the altitude stops changing.
* ⚠️ `pkill -f` killed its own shell **twice more** today. The bracket trick protects against the
  pattern matching *itself*; it does nothing when the same string appears elsewhere in the
  command line (here, a file name passed to the next command). Kill in a command of its own.

## The traffic-source question (decision 14-b) — F61

Fresh seeds, registered first: the +0.0031 between the two sources **did not replicate**
(+0.0004 ± 0.0009 on 1,260 runs). Closed.

**And an explanation of mine did not survive its own check.** I had written into the same
registration that the crossing rule reads low on noisy means, to account for all six crossings
being lower under periodic senders. Resampling showed the rule is unbiased; the six were one
fluctuation of one set of thirty seeds. The paper's sentence quoting "1–9 % lower" is withdrawn.
Designing the test also changed it for the better: the periodic source carries nearly all the
noise, so it got sixty fresh seeds and the redrawn source thirty — the same machine time bought
a standard error of 0.0009 instead of 0.0014.

## A caveat found by preparing a measurement — F59

Timing the lean receiver for the bench kit showed that the prototype spends several times more
on decoding than on verifying. The paper's receiver-CPU ceiling charges cryptography only, so
"the channel binds first" is true of a compiled receiver and not of the prototype. The paper and
thesis now say so; the bench session will put a number on it.

## A failure: the frozen gate was green here and red on a clean install

Worked through in the structure of `docs/06` §7.

* **WHAT.** After the push of `1a5baf7`, CI's `make verify-frozen` failed, 1 of 38:
  `tests/test_px4_sitl.py::TestTheFlightThatWasRegistered::test_the_artifacts_are_the_analysis_of_the_raw_files`
  — `ModuleNotFoundError: No module named 'pyulog'` at `analysis/px4_log_sizes.py:160`.
  Lint, types and the 1951 fast tests had passed there. `make all` had exited 0 on this machine
  minutes before.
* **CONTEXT.** Branch `p10-followups`. The test was added with the simulated flight (`989fac9`);
  it re-derives `px4_sitl_sizes.csv` and `px4_sitl_stream_timing.csv` from the committed
  `flight.ulg`. No earlier CI run had seen it: the branch was pushed for the first time today.
* **REPRO.** `sys.modules["pyulog"] = None`, then that one test: the same error, here.
* **HYPOTHESES.** H1, the package is missing from CI's environment — supported at once by the
  message, and by `pyproject.toml`, which does not name it. H2, a platform difference in the
  log parser — killed: the import fails before any parsing.
* **ROOT CAUSE.** `pyulog` was installed by hand in August for the public-log measurement,
  which is outside the gate because it needs the network, and was deliberately left out of the
  dependencies. I then wrote a **gate** test on top of it without declaring it. From inside an
  environment that has the package, nothing can show this: the local check answers "does it
  pass here", and the question was "does it pass from the declarations".
* **FIX.** `pyulog==1.2.4` is a pinned development dependency (`pyproject.toml`, `docs/archive/03` §2).
  The test was not skipped, guarded or moved out of the gate: the raw log is in the repository,
  so the gate should be able to read it everywhere. Six places that said the package was not a
  dependency now say what is true.
* **REGRESSION GUARD.** `tests/test_declared_dependencies.py` reads every import statement in
  `src/`, `analysis/`, `tests/` and the `ns3/` drivers and requires each third-party package to
  be declared. Before the fix it failed naming exactly `pyulog`. Two packages stay outside on
  purpose (`pymavlink`, `pypdf`), each tied to the one file that may import it, and only inside
  a function.
* **VERIFICATION.** A new virtual environment built from `pip install -e '.[dev]'` alone
  (`make all VENV=<that environment>`): `ruff` clean, `mypy` 0 / 57 files, **1955 fast tests
  and all 38 gate tests passed**. Then CI on the fixed commit.

**Found by the verification itself.** Running the gate in that second environment left one
committed figure modified, `results/figures/e4_crossover.png` — same size, **zero pixels
different**. `figures_e4.py` was the only one of seven generators that saved without
`metadata={"Software": None}`, so its file named the matplotlib release that drew it (3.11.0
here, 3.11.2 there), against the reproduction guide's statement that the figures are
byte-stable. Fixed in the generator; the regenerated file is byte-identical under both
releases and pixel-identical to the one it replaces. Guard:
`test_no_figure_embeds_the_plotting_library_version` reads the text chunks of every figure.
The same lesson twice in one hour: an environment-dependent output is invisible until a second
environment runs it.

**And then I broke the build with the fix.** CI on `445731f` failed in the fast suite:
`thesis/e4_crossover.png is stale`. The thesis keeps byte copies of the figures (`make thesis`
makes them, a test compares them); I regenerated the figure and did not refresh its copy.
*Root cause:* before that push I ran the tests I judged to be affected — four files — and not
the suite. The one that failed was not among them, and no amount of care in choosing would
have been as good as running everything. *Fix:* `make thesis`; the copy matches, 100 pages.
*Guard:* the test that caught it already exists; what was missing was running it. The status
board now says: **the whole of `make all`, in the clean environment, before every push** — a
subset is for iterating, never for deciding to push.

**What it teaches.** "Green on my machine" was the claim I had just made about a gate whose
purpose is that anyone can re-derive the results. A check run inside the author's environment
tests the author's environment. The guard reads declarations because that is the only place
this defect is visible.

## Also

* **Bench session** (decision 11-a): `hw/BENCH_SESSION.md`, five steps, with the expected ranges
  written first. Ed25519 batch verification, dry-run on x86: 0.49× per signature at a batch of 64.
* **SSDBFAN** (decision 17-a): read, not cited — it aggregates *data* at cluster heads and gives
  no per-message byte budget.
* **Thesis chapter 2** (decision 18-a): drafted from the sources held; two gaps of reading are
  marked in the chapter instead of being written round.
* **Implicit certificates** (decision 16-a): one sentence; the certificate column is an upper
  bound.

**Durable records:** F58–F62 in `audits/model_provenance.md`; follow-ups F4 and F5 in
`predictions/NMAX_DIRECT_EXPECTATIONS.md`; the flight in `predictions/PX4_LOGS_EXPECTATIONS.md`; `docs/02` §6g.

---

# 2026-10-07 — the second pass: auditing the revision, not the description of it

*Mohamed: "think deeply of the current state and the remaining open and decision points and give
me options for each, then edit the paper and thesis and re-audit them against the latest reviewer
comment".*

## Method

The review was read again in full, from the PDF. Each request was then looked up **in the built
paper**, not in the response that had been written about it, and not from memory of the edit.
The thesis was read against the same list, because a claim the paper had lost could still be
standing in a chapter.

## What it found

Eleven places in the paper where the response said "done" and the text did not yet do it (F55).
The three that matter:

* **The LoRa paragraph had re-created the mismatch the review listed** — the batch and rate of a
  242 B frame beside the capacity of a simulation run at 222 B.
* **"All lean sizes are emitted frames" was false for one row** of the ladder, in the paper, the
  thesis and the checklist; and every first-format row is a sum of parts too. This is the review's
  root concern in miniature, written by the revision that answered it.
* **The curve the review asked for did not exist.** Drawing it gave the cleanest statement yet of
  what the lean format buys: 24 of the 31.7 B per record between the two designs are *where the
  chain link sits*, and a link in every record costs more at twelve records per frame than one
  link per frame costs at four.

And in the thesis, which the first pass had corrected chapter by chapter but not re-read whole:

* **"No choice of existing cryptography helps"** — the review's own example of an over-claim —
  **was still in four places**: the abstract, research question 5, the positioning section and the
  closing paragraph. The paper had lost it; the thesis had not.
* The abstract still gave the payload as "45–190 B", sizes that include the record's own 32 B
  chain link. Chapters 1, 4 and 7 never said so. A remark now does: 13 B of telemetry, 32 B of
  link; signature and link are 88 % of what is sent, not the 58.7 % that φ gave.
* Ed25519 batch verification was mentioned in the paper and not in the thesis.

## Tried and did NOT work, or was wrong the first time

* **A response row written before measuring.** I wrote "related work is about half the length
  (about 540 words)" from the edit I intended; the count after the edit was 587. Corrected before
  anything was sent. Cutting further would have removed a prior-art citation, so the length stays
  and the response states the real figure.
* **The figure's first labels** overlapped the legend, and matplotlib printed 43.25 as "43.2"
  where the paper prints 43.3. Labels are now rounded half-up, as the generator rounds.
* **The project's red/green pair fails a colour-blindness check** (ΔE 2.5 under deuteranopia).
  The new figure uses a checked three-colour set with different markers. The older two-panel
  figure is not affected in practice — its series are in separate, titled panels.
* **Unpaywall was queried with the author's e-mail address in the URL** while looking for an
  open-access copy. That was a mistake: the address is for identification only. One request, to
  one service; reported to Mohamed.

## The baselines got the same instrument as the design (follow-up F3)

The stream-signing schemes had a saturation bound where the design had a simulated capacity. Five
more cells went through the direct search, their crossings predicted with the airtime line and
committed first (`f72db7f`). **All five held**, 3.5–4.2 % above the line — the offset written
down beforehand for cells at 50 frames per second. A 13 B tag in place of a 64 B signature takes
the neighbourhood from 35 to 42; four records in a frame take it to 124 (F56).

**And the scoring caught a defect in the readers.** Its first table had four rows. The summary
stores the send jitter to six significant figures and three readers looked it up by the exact
period — invisible while every period was a round number of milliseconds, fatal for EMSS's
1000/50.5. Fixed at the root with one function and three regression tests. It was caught only
because the scorer's output was compared with the list of cells it was supposed to contain.

## A source that "needed a browser" did not

Rajasekaran et al. 2022 had been on the checklist since August as a missing FANET comparator.
The publisher's article page refuses scripts; its static file server does not. Read in full,
checked against Crossref (five authors, not the four the checklist listed), cited in one
sentence. It supports the same point as the CLAS table: its communication cost for n
authentications is n times the cost of one (F57).

## The pattern

*A response to a review is one more document that can drift from the text it describes.* The
project already had the rule at two levels — check the figure, not the quotation; build the
object, not the sum. This is the third: **audit the deliverable, not the description of it.**

**Durable records:** F55–F57 in `audits/model_provenance.md`; open items G19–G21 in
`OPEN_ITEMS.md`; follow-up F3 in `predictions/NMAX_DIRECT_EXPECTATIONS.md`.

---

# 2026-10-06 — an outside reader: the design had never been built

*Mohamed's supervisor reviewed the paper. Mohamed: "understand and analyse it deeply … plan how to
fix these comments", then "re-read and re-audit the comments and don't skip any tiny detail",
then "think deeper while fixing, do the recommended decision, and double-check everything after
editing or running".*

## What the review found that two audits had not

Not a wrong number. **A missing object.** The configuration every result headlined — delta
records, one signature per four — was a *sum*: a record size from one module, a header measured
on frames of a different encoding, a signature length. No frame carrying delta records had ever
been encoded, sent or decoded, and the receiver that would decode one did not exist. Each part was
right, so re-deriving any number reproduced it — which is exactly what the August audits did.

Four errors followed from that one (F45–F48), and a fifth was unrelated (F49, a paper cited for
two months under another paper's authors).

## Method: build it, then recompute everything from the one definition

1. **A second frame format, `wire_v2` ("lean")**, with a sender and a receiver
   (`placement/session_v2.py`): integer keys, one chain link per frame, a keyframe then deltas.
   The first format is untouched and its artifacts are bit-identical (D6).
2. **One definition of a frame** (`models/frame.py`), whose arithmetic a test holds equal to the
   frames the code emits. Bytes, loss and exclusion are all computed from it.
3. **Nine experiments on that object** (E9–E17, `make exp-frames`), all in the frozen gate.
4. **No typed results.** `analysis/paper_numbers.py` writes every number the paper and the
   corrected thesis chapters print, from the artifacts, and refuses to run if an artifact stops
   supporting a sentence ("eight of twelve", "does not meet the target").
5. **The paper was rewritten** around the frame, not patched. Retraction history moved to the
   methods paper and thesis ch. 11 (decision R12); the low-rate section became the exclusion
   matrix and one paragraph, the rest moving to thesis ch. 10 (R11).

## What it cost

* **The design misses its own target as published.** One keyframe per four frames at p = 0.05
  verifies 0.881 of records, not 0.95 (T3′). Fixed by a keyframe in every frame: +3 B per record
  in the first format.
* **"Three of seven" excluded data rates is withdrawn** — and so is F44, the August finding that
  produced it. With the chain link and a record that decodes alone charged, over the twelve rates
  the standard defines, **eight** cannot carry one frame.
* **The LoRa batch was sized with a record measured at the wrong time scale** (50 ms spacing used
  at 5.5 s): five records per frame in the first format, not seven.
* **Every 802.11 capacity changed**, because the review asked for confidence intervals and
  producing them meant simulating each configuration (below).

## The capacity search — a prediction that failed, and what chasing it found

Pre-registered data-free (`6f82599`): direct simulation would agree with the single load ceiling
U = 2.435 within ±10 %. **It did not** (−23 % for the lean design, +8 % for the long-frame cell).
The ceiling was measured at one N with one frame and is not invariant (F50).

The per-run spread then looked wrong: at node counts well under the crossing, a few runs in
thirty fell below 0.95. Per-node output showed why — in the worst run four nodes delivered
nothing and 22 lost nothing. Strictly periodic senders keep their phases; the simulator raises
carrier sense only after a 4 µs preamble-detection period; a pair inside that window collides
every period (F51).

**Tried, each registered before it was run:**

| follow-up | prediction | outcome |
|---|---|---|
| F1 | the source moves the mean by under 0.005 | **held** — and later data put the difference at +0.003, of one sign in all six cells; see below |
| F1 | 1 ms of send jitter halves the per-run spread | **failed** |
| F1b | a ±5000 ppm rate offset brings the spread under 0.004 | **failed** |
| F1b | the offset source and the redraw-every-period source agree in the mean | **held** |

By the rule F1b registered, every reported capacity uses a send time redrawn within each period.

**A wrong explanation, written down and committed before it was checked.** When all six cells
had been run under both sources, every crossing was higher with redrawn phases. I explained the
common sign away: seed *s*, I wrote, draws the same start offsets in every cell, so the thirty
strictly periodic runs are one sample six times over. That came from reading the scenario. The
runs file was on disk; one correlation would have tested it. It was false — per-seed delivery is
uncorrelated between node counts, because ns-3 assigns random streams in creation order — and it
went into the pre-registration document, a commit message (`fad28e0`), the findings register and
the thesis within ten minutes. The correct reading is duller: fourteen nearly independent
differences averaging +0.003 ± 0.0014. Weak evidence of something real, with no mechanism.
**The lesson is the project's own, again: an explanation is a claim, and it gets checked like
one.**

**The one prediction that held.** Looking at the six crossings suggested a line in airtime,
0.05 = N·f·(a·T + c). It was found by looking, so it was tested as a hypothesis: seven
configurations it had not seen, its value for each written down with a ±6 % tolerance, committed,
then simulated (1470 runs). All seven fell within 3.4 %; the old ceiling misses them by up to
15 %. It replaces the ceiling as the closed form the paper states — with a domain, and with the
residual pattern (ordered by frame rate) written beside it (F54).

## Tried and did NOT work, or was wrong the first time

* **The driver printed the wrong estimate** — the median of the bootstrap replicates instead of
  the sample's own crossing. They differed in one cell (31 against 29). Caught before a number
  was quoted.
* **Three sentences in my own outcome text were wrong against the raw data** ("at least three of
  30" was two to five; "three of 60" was five; "−11 %" was −10.5 %). Found by re-reading each
  claim against the CSV, not by a test.
* **The keyframe-size prediction for real flight logs missed** by 0.02 B (F52). Recorded as a miss.
* **PX4 logs carry position at 5 Hz, not 50.** The prediction had to be amended to 0.2 s spacing
  — done, and committed, before any size was computed. The 20 ms delta stays untested.
* **Two approved items were found undelivered on a second pass** over the decision list: the
  analytic table of classical stream-signing schemes, and loss that grows with frame length.
  Both are now in (E17; the `ber` rows of E10). The second cost the design something: at equal
  bit error rate its longer frame is lost more often and V = 0.943 at the 5 % point.
* **A citation check found the methods paper misquoting a source that was never held** —
  survey years wrong, a figure attributed to the wrong paper, another unsupported. Corrected to
  what the held follow-up reports. This is the F49 class again, in the document written to
  describe it.
* **The first rewrite of the paper departed from the approved plan twice, silently.** It carried a
  new, design-first title, and it put the exclusion after the 802.11 results. The plan Mohamed
  approved said to drop one phrase from the title and to put the exclusion *first*. Found by
  re-reading the plan row by row against the paper, not by any test; both undone, and a test now
  holds the order. The same pass found the abstract did not state the condition under which the
  exclusion holds, the paper never said what a receiver does after a lost frame, and the
  receiver-CPU paragraph lacked the batch-verification sentence the plan promised.
* **Four hours lost to a wait that could not end.** The loop waiting for the held-out campaign
  grepped the process list for a string its own command line contained. The campaign finished at
  05:31; the loop was still "waiting" at 09:20.
* **`thirteen hundred tests`**: I "corrected" this to eleven hundred from a stale copy of the
  status board, checked the repository's own, and reverted. The copy of `CLAUDE.md` outside the
  repository is older than the one inside it.

## Before publication: eleven PDFs taken out of the branch (2026-10-07)

Asked before the first push, Mohamed chose not to publish the new PDFs. The unpublished commits
from the one that added them were rewritten with `git filter-branch`: the eleven files removed,
nothing else changed, dates kept. Because documents and commit messages cite commit hashes, the
same pass rewrote each cited hash to its new value as it went (filter-branch's `map`), so no
reference dangles. The four pre-registration commits that precede the PDFs kept their hashes.
Checked afterwards: no stripped file reachable from the branch; the old and new tips differ only
by those files and eight lines of hash references; committer dates identical.

What "held and read" means changed with it. It used to be checkable by cloning. Now a manifest
gives each withheld file's SHA-256 and where to obtain it, and the tests check the hash wherever
the file is present.

## The pattern

The August chapter ended: *a register that stores facts separately does not compose them; only
re-derivation does.* That was not enough — these errors were re-derived, repeatedly, and
reproduced, because each part was right. **What composes facts is building the thing they
describe and making it run.** A design that exists only as a sum has no receiver to refuse a
frame it cannot decode.

**Durable records:** findings F45–F54 in `audits/model_provenance.md`; pre-registrations
`predictions/NMAX_DIRECT_EXPECTATIONS.md`, `predictions/PX4_LOGS_EXPECTATIONS.md`; decisions R1–R16 in `DECISIONS.md`;
what is still open in `OPEN_ITEMS.md` §G.

---

# 2026-08-28 — the math audit: nothing was wrong, and the headline still moved

*Mohamed: "analyze then audit deeply each scientific claim, number, result, implementation,
literature comparison, value, methods and placement", then "audit all the math deeply and compare
it against the simulation", then "fix them with the correct simulation and verify with the correct
math".*

## Method, because it is the point

Re-derive each quantity from its equations, then check it against a simulation written for the
purpose — never re-read the project's own conclusion about it. That distinction is what made the
session productive: **every published number reproduced**, so nothing was found by recomputing
arithmetic. What was found was found by asking *what does this constant actually mean*.

## What it cost

**The headline.** "Four of seven EU868 rates excluded" is now **three** (F44). The frame header is
29 B of CBOR text key names; as integers they cost 7 B, so H_f halves to 22 B, DR3's budget goes
7 B → 29 B, and DR3 becomes feasible. `docs/01 §2a` had always said the header was untuned and
`docs/02` T6 had always depended on it. **Nobody composed the two facts.**

⚠️ Mohamed authorised the investigation *knowing* it might do this. It did, and the honest version
is stronger: the boundary is now constructive — it names what would have to change — and the half
that survives (DR0–DR2, where a 64 B signature will not fit a 51 B payload at a zero-byte header)
was always the durable half.

## The pattern, and why 30 seeds could not have caught any of it

Every finding is **class C2 — an unverified constant on the measurement path**. The 30-seed
discipline installed after F30 protects against C1, the failure that had already happened. It gives
no protection at all against a constant that is precisely reproducible and means something other
than its label:

* `D(b)` **names** the oldest record's age and **computes** the batch window. Simulation confirms
  both forms exactly. `b/Λ` survives as the worst case (it is `(b−1)/Λ` plus one sampling quantum)
  — but the "knife-edge" argument in §7a was an artifact of the convention, not a fact about the
  design space.
* `H_f` is a **range**, 38–44 B, and 44 is the end most favourable to the exclusion.
* `s` depends on how long the generator runs; two committed artifacts disagree by 3.7 B and both
  are right for their own protocol; the quoted CI is ~150× narrower than the systematic term.
* The pre-registered ≥40 % criterion reduces to **1 − 1/b** — met by any b ≥ 2. The *ordering* is
  genuine and verifiable in git; the *risk* was not.

## What was tried and did NOT find anything

Recorded because a clean result is only useful if you can see what was tested. Ma & Chen's closed
form against `sim.dcf_ladder` — an independent slot-exact Monte Carlo written *before* the paper
was found — agrees to **≤0.08 %** at N=5–50, and to ≤0.51 % against NS-3. Disabling the CFP head
start collapses the simulator onto the discarded naive reduction with a **16.9× gap at N=50**,
reproducing F9's mechanism attribution exactly. Bianchi's unicast band re-measured at
−0.40…+1.29 %, matching the status board. Fixed-point residuals ≤7×10⁻¹³. The `N_max` first-failure
search checked exhaustively against a full scan over 7 configurations × 4 ceilings: identical
everywhere.

⚠️ One clean result is clean **by accident**: Ma & Chen's S(n) is non-monotone in N — all three
implementations agree, so it is real physics of the CFP series — and the search is safe only
because U(n)'s explicit factor n outruns the recovery. Nothing had tested that. Now guarded.

## M4, and a flaw in my own pre-registration

The U ceiling was measured at a second frame size (174 B, the A+CBOR baseline frame): crossing
**2.367** against 288 B's **2.435**, a **0.45 σ** difference. Indistinguishable across a 1.66×
change, so the universal ceiling is justified and no published number moves.

⚠️ But the pre-registration also predicted a *direction* — that the crossing would drift higher —
with a mechanism. It drifted lower, and the experiment has **no power to resolve the sign**. Had
the noise fallen the other way I would have recorded a confirmation I had not earned. Kept visible:
**a directional prediction needs a power estimate or must be stated as a band.** The load-bearing
prediction did carry one (±15 %) and is the only reason the run answers its question.

## The lesson worth carrying

Three times now a claim has survived because two facts were each recorded and never put side by
side — F18 (quoting the PDF instead of the figure), docs/02 §9c (asserting `N_max = 3` one line
above a table of 3-seed data saying otherwise), and now F44. **A register that stores facts
separately does not compose them. Only re-derivation does.**

# 2026-08-05 … 08-08 — ⚠️ BACKFILL, written 2026-08-28

> ⚠️ **This entry is retrospective and says so.** The logbook's whole value is that it is
> contemporaneous, and between 2026-07-30 and 2026-08-28 it was not written at all — a three-week
> hole covering the project's most productive stretch. Reconstructed from
> `docs/audits/model_provenance.md` (F35–F42), `docs/audits/AUDIT_HISTORY.md`
> and the git history, all of which *were* written at the time. **Treat those as the record and
> this as an index to them.** Method and trial that were never written down are simply lost;
> nothing here is reconstructed from memory.

## What happened, in order

**2026-08-05 — hardware, and mobility answered.** The 802.11 arm stopped being simulation-only
(**F35**): two Raspberry Pis, ad-hoc IBSS at 5 GHz, broadcast link loss **p = 2.3 × 10⁻⁴** and
airtime **1.995 ms/frame against 1.99 predicted**. ⚠️ A first 2.4 GHz sweep gave a tidy 97.45 % that
was **saturation at the 802.11b 1 Mb/s broadcast basic rate**, not channel loss — caught by a
pre-stated prediction plus a load sweep, and kept labelled rather than deleted. Mobility (**F36**,
**F37**) came back **null**: 30 seeds of Gauss-Markov 5/20 m/s and RWP 20 m/s all within 0.06 σ of
static. ⚠️ The confound that nearly produced a false 5-point penalty was ns-3 assigning RNG streams
by object-creation order, so installing a mobility model shifted every sender's stream.

**2026-08-05/06 — the scientific-implementation audit.** The question was narrower and harder than
formula conformance: *does each number measure what it is claimed to measure?* It produced the
five-class defect taxonomy (C1–C5) the project now checks against, and **S3**: `N_max` applied
V ≥ 0.95 to a **mean across seeds**, while nine of thirty runs at the certified N=3 fail the very
criterion. **S3b** found the same defect in the 802.11 arm's U crossing. ⚠️ **S7** — `make
sim-ns3-delay` did not reproduce its own artifact. **O5** — `channel_utilisation` returned 0.0 at
N=1, **and a unit test asserted the defect**.

**2026-08-06 — the purge, the ablation, and a withdrawal.** **F38** re-ran the last six 3-seed
artifacts at 30 seeds; A2's capture table was corrected. **F39**'s factorial ablation **narrowed our
own claim**: placement×batching couple exactly by `g_a(1−1/b)`, encoding is perfectly separable, and
the apparent encoding coupling was a **ratio-scale artifact**. **F40** withdrew a pre-registration
claim rather than reconstruct it — writing the expectations file after the results were known would
have manufactured evidence.

**2026-08-07 — the framing audit, and the reframe.** The first pass to question the premise rather
than the numbers. The paper disagreed with itself about its own best contribution (**I1**); the
conclusion used the phrasing the project forbids (**I2**); the abstract was **693 words** and
defensive (**I3**) — and ⚠️ the rewrite that fixed it **deleted an honesty disclosure**, caught only
by checking. Mohamed reframed the paper from co-design optimization to **feasibility boundary**,
because an impossibility cannot drift and four performance numbers here had. **F41**: reading the
one unread source produced a finding, not a citation. **F42**: Direction C's phenomenon has **prior
art**, and its "9 of 9" was inflated — only 4 papers qualify.

**2026-08-08 — a claim withdrawn, and the submission package.** The Direction C literature claim was
**retracted**: the pre-registered threshold was 25 %, the estimate walked to 21.7 % [7.5, 43.7], and
**the interval contains the threshold**, so the test cannot answer its own question. ⚠️ Two
temptations recorded because both were real — the point estimate sits on the favourable side, and
the non-arXiv subset reads 28.6 %. Then the venue-agnostic submission package.

## The lesson this hole itself teaches

The logbook is the one document with no automated guard, because "was method recorded?" is not
checkable by a test. Every other staleness class in this project has been closed by a gate; this
one was closed by nobody, and three weeks vanished. ⚠️ **A discipline that depends on remembering
to write is the one that fails first when the work gets interesting.**

# 2026-07-30 (cont.) — the audit session: four wrong numbers, two retractions, one external baseline

The longest correction run in the project. Everything below was found by attacking our own work.

## What moved

**Four headline numbers were wrong, and every one was sampling — not modelling.** LoRa `N_max`
5→3; the delay crossing U 2.797→2.435; a broadcast band endpoint −1.44→−0.51 %; capacity at V≥0.95
233/116→213/100. The models were right the whole time. Drivers now default to 30 seeds and emit
min/max/σ so the next instance is visible in the artifact.

**Two of my own claims were retracted.** F18 (I said we were the *more optimistic* model vs Haxhibeqiri et al. —
I had quoted their pure-ALOHA figure as their LoRa one) and the "no capture" correction, where I had
attributed our low-N margin to capture that our interference matrix does not implement.

**The external baseline finally exists** (F34), and the interesting part is that it is not a score:
CLAS overheads are linear in message count because aggregation compresses verification, not
airtime. Different axis, not a competitor.

**The hardware stage was audited and largely vindicated.** I wrongly reported the Pi-B sync wire as
undocumented — `hw/RIG.md:40-42` states it explicitly, and my three failed reduction attempts simply
re-derived the design note's own rationale ("no wall-clock alignment"). Two real defects were fixed:
Pi-B's venv lacked `gpiod`, and the capture recorded no per-sample host time.

## What was decided and deferred

Mobility (separate new scenario files, literature survey first) and Direction C — the LoRaWAN
frozen-phase artifact, a possible second short paper. Both have written plans; neither is started.

## The lesson worth carrying

Three times this session a number changed after re-sampling, and once a claim inverted after reading
which *figure* a quotation came from. Quoting the PDF is not enough — quote the figure. And a mean
of a few samples near a threshold is where sampling error turns into a wrong categorical answer.

# 2026-07-30 — Literature sweep, licensing, and a type gate that found real defects

Pre-commit hardening. Nothing was committed on this day either; the working tree is still
uncommitted pending Mohamed's green light.

## 1. Licensing settled (Mohamed's decision)

**All rights reserved.** `LICENSE` rewritten from a permissive placeholder to an explicit
all-rights-reserved grant, © 2026 Mohamed A. Farouk, with a third-party section recording that the
vendored NS-3 and `signetlabdei/lorawan` remain GPLv2 and are **not redistributed** by this repo
(they are fetched by the setup scripts and git-ignored). `CITATION.cff` updated to point at it.

*Why it needed saying:* a private thesis repo with an unclear licence is a problem the moment it is
shared with an examiner or a collaborator, and the GPLv2 dependencies make "all rights reserved"
alone an incomplete statement.

## 2. Deep literature sweep — the part Mohamed asked to be done "like we did" for F9

Four questions were put to the literature, and each got a different answer:

**(a) Does T2a have prior art?** Yes, and it is not close. Batching amortizing per-transmission
overhead with diminishing returns, and the resulting latency trade-off, are thoroughly established
(packet aggregation, the alpha-beta cost model). **T2a is analysis, not a novel theorem** — the same
disposition as T6 (F16). It remains a correct and useful statement of *which ceiling binds*, and it
is presented that way. `OPEN_ITEMS` A6 **closed**.

**(b) Is there a true external baseline?** The nearest comparators are **certificateless aggregate
signature (CLAS) schemes for VANET** — they aggregate n signatures for vehicular safety beacons,
which is the same problem shape. But the contribution axis differs: they build *new cryptographic
constructions*; we ask which combination of *existing, standardised* primitives and system
parameters is feasible on a given link. That contrast is now the closing sentence of §Related Work.

**(c) Is TBRD a baseline?** **No — and Mohamed was right to ask.** TESLA is symmetric with delayed
key disclosure, so it provides **no non-repudiation**, which a provenance ledger requires. The two
are not substitutes and a byte-for-byte comparison would mislead. **The TBRD subsection was moved
out of §Results into §Related Work (f)**, keeping the comparison table but reframing it as a
design-space contrast — both buy authentication bytes with latency, but spend it at opposite ends of
the link. `OPEN_ITEMS` A7 reframed from "missing baseline" to an accepted, argued limitation.

**(d) Does the LoRa capacity result survive contact with the literature?** This one nearly went
wrong. See §3.

## 3. `N_max = 5` checked against published measurements — and a secondary source caught lying

**The trap.** A search summary attributed *"32 % loss at 1000 nodes"* to Haxhibeqiri et al. 2017. Reading
the PDF: **"For 1000 nodes per gateway, around 90 % of packets collide."** Using the snippet would
have manufactured a disagreement with our own result that does not exist. **This is the third time
the rule has paid: quote the PDF, never the summary** (cf. F9, F16).

**The reconciliation, computed with our own `frame_time_on_air_s`.** Their 1000 nodes at 20 B every
180 s = 0.040 % channel occupancy each; ours at 218 B every 36.4 s = 1.000 % — **25× per node**. So
their 1000-node point is ≈40 AUTHBC-equivalent nodes, where they report ~90 % collisions and we
measure 59–75 %. **We are the more optimistic of the two**, which is the useful direction: `N_max=5`
is not a simulator artifact.

**Second check** against pure ALOHA `e^(−2G)`: we sit *above* it at low load (capture) and *below*
it at high load (finite gateway demodulation paths) — both physically expected. A model that matched
pure ALOHA exactly would have meant the simulator was ignoring LoRa physics.

**What it cost us:** a limitation we had not stated. Because the data rate is a design variable,
each run fixes one DR and therefore forfeits SF quasi-orthogonality. `N_max = 5` is a
**within-one-SF bound at maximum legal rate, not a LoRaWAN network capacity.** Now in the paper, in
`OPEN_ITEMS` E8, and in F18.

## 4. `docs/literature/` built out

Mohamed asked that every source found be kept for reuse. The directory now holds **8 PDFs** plus
`README.md`, a register that states for each source **what role it plays** — `USED`, `VALIDATES`,
`PRIOR ART`, `POSITIONING` — because a citation with no stated role is one nobody will check. Two
sources could not be redistributed automatically (Gündoğan et al. is ACM-DL only; the DOI is
recorded instead). Existing PDFs were renamed to a sortable `author-year-topic` convention and the
WSL `Zone.Identifier` turds removed.

## 5. `mypy` added — expected to find nothing, found three real defects

**Stated expectation before running: 0 substantive findings, some annotation noise.** Wrong. 18
errors, of which three were genuine (**F17**):

1. **An LSP violation across the entire `Framer` hierarchy** — subclasses had silently diverging
   `pack`/`unpack` signatures, so polymorphic use could `TypeError`. The tests never caught it
   because every call site instantiates a concrete placement. The root cause turned out to be a
   *modelling* fact worth documenting: placement C is genuinely different (it aggregates other
   senders' signatures, and carries its own public keys), and the hierarchy had encoded that
   asymmetry by diverging instead of stating it.
2. **`aggregate`/`aggregate_verify` called through `SignatureScheme`**, which does not declare them
   — the docstring was ahead of the types. Now an `AggregateScheme` protocol.
3. **Three dead `# type: ignore`s**, found only because `warn_unused_ignores` was switched on.

**Every one fixed at the design level; none suppressed.** `make typecheck` is now in `make all` and
pre-commit. *Lesson worth keeping: 1077 tests are why the numbers are trustworthy, but tests
exercise the paths that get called, and this defect lived in the path nobody calls.*

## 6. Mohamed's three corrections, and what each cost

**(a) "Haxhibeqiri et al. said 90 % is pure ALOHA and 32 % is LoRaWAN."** Correct. I had quoted their Fig. 14
(pure ALOHA) as their LoRa result — after "correcting" a search snippet that had it right. F18
retracted, F19 written, and the wrong wording chased out of four other files with a grep on the
*wording*, not the name (the F9 rule).

**(b) "What is our actual model — pure ALOHA or LoRaWAN?"** Neither label was in our docs, which is
itself the finding. Reading `lorawan-mac-helper.cc`: `LorawanMacHelper::ALOHA` provisions **1 channel
and 1 demodulation path**; `EU` provisions **3 and 8**. We simulate the **LoRaWAN PHY on the harshest
MAC preset**. `N_max = 5` is a worst case, relabelled everywhere. A `--gwRegion` flag now exists to
bracket it (E9, needs an NS-3 rebuild, not yet run).

**(c) "Why didn't we implement their model and run it with our optimizer?"** No good reason — I read
the paper after the result existed and treated it as a yardstick rather than a model. It is stated in
closed form. Now implemented (`lora.haxhibeqiri2017_loss_pct`), validated against their own four prose
figures, and run at our operating point: **their N_max = 4, ours = 5.** That closed A7 for the LoRa
arm and is a far stronger statement than the one F18 claimed. Implementing it also surfaced two
defects in *their* published fit — a 1.78 % intercept at N=0 and a non-monotone stretch at
x ≈ 723–923 — both asserted in tests so nobody later mistakes them for our bugs.

**(d) B3 resolved:** report the region, adopt the compliant point. Primary is now **50 Hz / 100 ms**
(PX4 `MAVLINK_MODE_ONBOARD`, TS 22.125 compliant). Bytes identical (b ≤ Λ·D_max ⇒ b=4 either way);
compliance costs ~2× swarm. **New finding: the region has a floor** — b≥4 under 100 ms needs
Λ ≥ 40 Hz, below which the saving collapses to 12.2 %.

**(e) Abstract corrected.** It claimed "≈3×, a ratio that holds" across thresholds; measured, the
four combinations give **1.94× / 2.24× / 3.22× / 3.31×**. Now stated as a range.
> ⚠️ **Superseded 2026-08-07.** Two of those four were themselves stale: recomputed from
> `capacity_envelope.csv` the set is **1.94× / 3.23× / 3.22× / 2.42×**, so the range is
> **1.9–3.2×**, not 1.9–3.3×. The status board carried the wrong pair for weeks while a later
> line in the same file carried the right one — CLAUDE.md contradicted itself. Guarded now by
> `TestAbstractRatioRange`. Kept above as written, because the entry records what was believed. It also said
compliance costs "a factor of two" — true at V≥0.95 (2.01×), but 2.94× at saturation. Both fixed.

---

# 2026-07-29 — Audit, hardware, NS-3 migration, paper restructure

The longest working day in the project. Ordered by when each thing was done.

## 1. Pre-P8 full audit (morning)

**Method.** Systematic scan rather than recall: inventory every doc and artifact, grep for
unverified markers, cross-check every documented number against the frozen CSVs, then adversarial
review ("what would an examiner attack?").

**What it found — the big one, [F13](audits/model_provenance.md).** The headline auth-byte cut is
**algebraically `1 − 1/b`**. Both baseline and optimized carry the same `H_f + g_a`; one divides by
1, the other by b, so every symbol cancels. Verified by substitution over H_f ∈ {20,40,80,200} ×
g_a ∈ {48,64,96} — **all twelve give 75.0000 %** — and cross-checked against frozen E2 by an
independent route (`bytes_per_rec − s`): auth overhead is identical to three decimals across all
four encodings. **The encoding and scheme axes contribute nothing to that number**, and b=4 is
itself ⌊Λ·D_max⌋ minus an airtime correction, i.e. fixed by two inputs.

*Consequence:* the four-axis framing was retired. Headline became **total bytes −58.68 %** reported
as a decomposition, with the **feasibility envelope** as the load-bearing claim.

**Documentation inconsistencies found and fixed** (each was a real contradiction, not a typo):

| what | reality |
|---|---|
| narrative's E5 table said ECDSA / b=28 / 3.71 B | F10 updated the prose beneath it but not the table |
| docs/01 said BLS = 48 B in three places | code and DECISIONS say 96 B |
| docs/01 listed `T_fx ≈ 123 µs` | D9 deleted it; a test asserts it is absent |
| paper §Results said "nominal power" | paper §Limitations, same document, said "measured" |
| charter said "no LoRa in this arm" | contradicted Mohamed's decision |
| charter said "4× Raspberry Pi 4" | real inventory is 2× (hw/SETUP.md already knew) |
| docs/04 named only E1–E5 | three runnable experiments had no entry |
| `H_f = 40 B` | a bare table default feeding every formula, never derived |

**Also found:** `lora_eu868.csv`, `lora_codesign.csv`, `capacity_envelope.csv` were **outside the
frozen gate** — the F1-class hole the gate exists to close, and one I had created myself by adding
experiments without extending it.

## 2. Closing the audit's open items

### B1 — H_f measured, not assumed
**Method.** Encode real frames with `placement/wire.py`, subtract record and auth bytes.
**Result: 44 B**, not 40. Placement-dependent in reality (A 45→51 with b, D 81); the flat 44 B
understates A by 1 B and D by 37 B, **both conservative**. Predicted the full ripple *before*
re-running and it matched exactly: headline unmoved (H_f cancels — the first real test of F13),
b_max 31→30, total cut 58.30→58.68 %.

### A4 — autopilot rates, read at source
Opened the actual files rather than trusting the earlier search. PX4 confirmed
(NORMAL 5, OSD/CONFIG 10, **ONBOARD 50** Hz). **ArduPilot corrected**: the default is
*vehicle-specific* — Plane/Rover 1 Hz, Sub 3 Hz, **Copter 0 Hz** (GCS requests on demand) — not the
universal 1 Hz our table claimed, and Copter is exactly the FANET vehicle class.

### The 3GPP anchor (found while doing A4)
**TS 22.125 §5.2.2** specifies *direct UAV-to-UAV local broadcast* — precisely this system.
R-5.2.2-010 ≥10 msg/s · R-5.2.2-011 **≤100 ms** · R-5.2.2-008 payload "50–1500 B, **not including
security-related message component(s)**" — the standard itself separates auth bytes from payload,
which is the φ metric this thesis optimises.

⚠️ **Our D_max = 250 ms exceeds the standard.** Recoverable because only the *product* Λ·D_max
matters: (50 Hz, 100 ms) is compliant, PX4-real, and gives the identical b=4. **Still Mohamed's
decision** (item B3).

### B3 reframed as optimization (Mohamed's instruction)
> *"it's an optimization problem … state everything, choose what to stick with, but state all the
> trade-offs for all decisions."*

That changed the task: Λ and D_max are **decision variables**, not constants to defend. Built
`operating_region.csv` (70 points) with compliance flags. The answer is a **bound, not a choice** —
under full compliance at N=50 the best achievable auth cut is 50 %, not 75 %. Reference point kept
**with its cost stated**. Produced [`TRADEOFFS.md`](DECISIONS.md) (now the trade-off register in `DECISIONS.md`).

### A5, B2, B4
A5: 48 B floor cited to draft-irtf-cfrg-bls-signature-05 — which **corrected us**: BLS12-381 targets
**126**-bit security, not 128. B2: N_local reported as a *curve* (N_max 25/32/103). B4: loss grid
justified by *mechanism* (802.11 broadcast has no ACK, so the receiver sees raw channel error).

## 3. Hardware: D1, D6, D7

**D1 — the model's output had never been measured.** Powers and timings were measured; the composed
µJ/record never was.

**Two defects in my own harness, found by running it:** the prediction included `t_verify` while the
pipeline never verifies (inflating it ~1.9×), and the manifest schema didn't match the reducer.
Both fixed at source.

**Measured (INA219, 5 reps/config):** model under-predicts sender-side CPU energy by **~32 %**.
Root-caused to two equal halves — **D7** (no chain-hash term; SHA-256 measured **2745.5 ns** on ARM,
now charged 2×/record) and **D6** (`p_cpu_w` from *isolated primitives* understates a *composed*
pipeline: 0.634 → **0.749 W**). After both fixes the residual is **+7.5…+14.3 %**, all uncharged
CPython framing, deliberately not charged. **Energy figures are lower bounds by ~10–14 %.**

⚠️ **A claim of mine was retracted here.** I had inferred from x86 timings that the model
"overstates the optimized config's energy advantage by ~4 points". The measurement says the
opposite — 2.035× measured vs 1.985× predicted. **D6's premise was also wrong**: `p_cpu_w` is *not*
configuration-dependent (four configs spread only 3.8 %); the isolated-primitive *methodology* was
the error.

## 4. D3 — the delay validation, and the theorem it killed

**Method.** The saturated scenario cannot measure delay (a backlogged queue diverges by
construction), so a **new non-saturated scenario** was written, timestamping each frame on entering
the MAC queue.

**Result: C1 is closed and the answer is "negligible"** — the omitted DCF access delay is
**+0.033 ms** at the reference point against a 250 ms budget. The structural reason matters more
than the number: **802.11 broadcast has no ARQ and cannot queue**, so overload degrades *delivery*,
never latency (mean delay <2.7 ms across a 60× load range).

### ⚠️ RETRACTION 1 — theorem T7, withdrawn hours after being written
I had promoted a finding to a named theorem: *capacity excludes what frame size permits, at U ≥ 1*.
Its own validation experiment — **already scheduled as D3** — refuted it: NS-3 delivers **98.8 % at
U = 1.00**, and the V=0.95 crossing is at **U ≈ 2.80**. Saturation throughput understates usable
capacity ~2.8×.

**Consequences:** the 3GPP-compliant point *is* feasible, so the 75 % cut **is** achievable at the
standard's deadline; the "50 % compliant ceiling" was an artifact of the wrong threshold; every
N_max computed at U<1 is a **conservative lower bound**. T7 is struck through, not deleted.

**Lesson recorded:** the claim was published into docs *and the paper* before running the experiment
already queued to test it.

## 5. NS-3 3.41 → 3.48 migration (Mohamed's direction)

Motivation: the LoRaWAN module pins ns-3.48 exactly, and the LoRa arm needs a capacity envelope no
analytical model can supply.

**Method — both trees kept.** You cannot show results didn't move by deleting the simulator that
produced them. Built `ns3_paths.py` (the path was hardcoded in **five** drivers, making a two-version
comparison impossible) and `compare_versions.py` with **tolerance stated before looking**.

**Trials and obstacles, in order:**

| what happened | resolution |
|---|---|
| `ns-allinone-3.48` 404s | not released yet; used the plain tarball |
| build kept killing WSL | **7.8 GB RAM, 16 cores → ninja defaults `-j 15`**; NS-3 TUs need 1–2 GB each. OOM killer takes WSL down, which reads as "the build broke". Fixed: `-j 3` under `nohup` |
| ruff reported **1172 errors** | it was linting NS-3's own source; the old tree escaped only by its `ns-allinone-*` name |
| lorawan wouldn't compile | 57 sources use `NS_LOG_*`, none include `ns3/log.h`; our optimized profile breaks the transitive include. Wrote idempotent `patch_lorawan.py` rather than change profile (which would confound version with profile) |
| `WifiPhy::GetAckTxTime()` removed | now `GetEstimatedAckTxTime(txVector)`; OFDM/BPSK yields the same 44 µs, and the scenario now **asserts** that equivalence |

**Gate result — PASSED.** matrix 2.56 % · DCF trace 2.62 % · smoke 2.44 % · delay crossing
**identical (U=2.80)**. Agreement bands re-measured and **both directions reported**: unicast↔Bianchi
+0.6/−2.9 % → **+1.28/−0.49 %** (improved); broadcast↔Ma&Chen ≤0.75 % → **≤2.49 %** (widened).

⚠️ **Sensitivity moved a lot at marginal SNR:** `realistic_500m` **−26.5 %**, `nakagami1` **−18.2 %**,
near-field all <2 %. Coherent with 3.48's `InterferenceHelper`/`WifiPhy` fixes. **Paper limitations
updated**: idealised model is **39 % optimistic at 500 m** (was 15.7 %), Rayleigh fading costs **27
points** (was 9).

### ⚠️ RETRACTION 2 — audit F15, withdrawn the same day
I claimed the "≤0.36 % on every quantity" validation was one comparison restated three times.
**Both arguments were wrong.** (i) `ns3_dcf_residual.csv` holds **both unicast and broadcast rows**
and I aggregated across both; filtering correctly reproduces the audit's table **to the digit**.
(ii) I argued that p_s and throughput ratios tracking to 2×10⁻⁴ proved back-derivation — but they
come from the same trace and S is a monotone function of the success rate, so they **must** track.
I treated an expected correlation as evidence of fabrication.

**What survived:** "≤0.36 % on every quantity" was always slightly optimistic (the idle column
reaches **0.75 %** at N=10, visible in the audit's own table), and on 3.48 the bound is **≤2.49 %**.

**How it was caught:** `test_broadcast_residual.py` expected p_s ≈ 0.214 where my analysis produced
0.506. **The tests refuted me** — after I had already propagated the wrong finding to five
documents.

## 6. D2 — the LoRa arm, closed by simulation

**Debugging trail, recorded because it cost hours:**

1. Wrote a scenario from scratch. Every component reported correct — 10 apps, DR=5, live PHY — and
   **it transmitted nothing**.
2. Concluded the module was broken because the stock example "printed 0 0". **That was my
   misreading**: `tail -5` shows the SF8–SF12 rows, which are zero by construction. The **first**
   row had the real numbers. The module was fine all along.
3. Bisected parameters, regions (EU vs ALOHA), TX power, the network server — none of it.
4. Stopped guessing and **re-derived the scenario from the module's working example**, changing only
   what the study needs. That worked immediately.
5. Then bisected payload: **the module caps DR5 at exactly 222 B** — RP002 **Table 12**
   (repeater-compatible) — while our model uses **Table 13**'s 242 B. An independent implementation
   reads the standard the other way. At DR5 that caps b at 6, not 7.

**A guard earned its place:** the scenario aborts if zero packets were sent, so a broken run cannot
be written out as `delivered_frac = 0` and read as a capacity result.

**Result: N_max = 5** at DR5 (V≥0.95) — a sharp ALOHA cliff (1.000 at N=5 → 0.866 at N=8), because
there is no carrier sense and no backoff to absorb contention. **The two penalties compound:**
121× slower per node **and** 21× smaller per domain = **≈2500× less aggregate capacity** than the
802.11 arm.

## 7. F1 — the paper restructure

Three stale claims fixed en route: T5 still said "largest MTU-feasible batch" (pre-F10), the energy
model had no chain-hash term (D7 never reached the paper), and E4 led with the x86 verify ratio while
κ* beside it was already ARM.

⚠️ **And one repeat offence caught before shipping:** the feasibility paragraph claimed the baselines
are "unrunnable at N=50" — **the exact error retracted with T7**. Rewritten to report both thresholds
and make the ~3× *ratio* the claim, since that survives either reading.

## 8. Consolidation and tidy-up (this entry)

**A pattern worth naming.** The withdrawn-T7 error — treating `U ≥ 1` as infeasible when it is only
"above saturation throughput" — turned up in **four** separate places: the theorem itself, the
paper's feasibility paragraph, docs/02 §7a's trade-off table, and docs/04's E8 row. Each was written
at a different time from the same wrong mental model. Fixing the theorem did not fix the phrase,
because the phrase had already been copied. **When a claim is retracted, grep for its wording, not
just its name.**

**Found: I had committed the entire ns-3.48 source tree — 5,439 files — plus two tarballs (84 MB).**
`.gitignore` covered `ns-3.41` and `ns-allinone-*`; the new tree matched neither. `.git` is now
183 MB. Pattern generalised to `ns3/ns-3.*/` and `ns3/*.tar.bz2`; the tree is untracked (files stay
on disk). **The history still contains it** — see the open question in the handover.

## 9. Code documentation and the reproduction guide (2026-07-30)

**Audit first.** Checked module-docstring coverage across our own code (the vendored NS-3 trees
skew any naive `find`): **112 of 115 Python files** already carried one, all nine packages had a
package-level docstring, and all four C++ scenarios had header comments. The three gaps were empty
`__init__.py` files, now filled — including `experiments/e4/__init__.py`, which explains *why* E4 is
a standalone script rather than a registry runner.

**So the gap was not docstrings — it was the map and the on-ramp.** Written as
[`05_REPRODUCTION_GUIDE.md`](05_REPRODUCTION_GUIDE.md) (slot 05 was free in the numbering):

* **Four paths by cost** — analytical (~10 min, reproduces the headline), 802.11 simulation, LoRa
  simulation, hardware — because most readers need only the first.
* **What every source file does**, package by package, with the non-obvious properties stated
  (delta encoders are stateful; `wire.py` owns the signature boundary; `dcf_ladder` is deliberately
  independent of the model it checks).
* **The artifact dependency graph** — measured vs derived, and which is re-checked by the gate.
* **Verification spot-checks** with expected values, including the one that must *not* move: the
  auth cut stays 75.00 % under any H_f or g_a, because it is 1 − 1/b.
* **Troubleshooting from the traps we actually hit** — the OOM that reads as a broken build, the
  LoRaWAN `log.h` patch, ruff linting the vendored tree, the "prints 0 0" misread, and
  `bench-micro` silently swapping ARM timings for x86 ones.

**Verified rather than assumed.** Every `make` target the guide names was checked to exist — which
caught `exp-operating-region` **missing from the Makefile** (the runner was registered during the B3
work but no target was added). Every file path checked; every quoted number re-derived from the
frozen CSVs; and grepped for machine-specific paths — none, so the guide is genuinely portable.

## 10. Pre-commit review: prior art, external baseline, repo hygiene (2026-07-30)

Mohamed asked what we still lacked scientifically, developmentally and professionally, before
committing. The review found four things worth acting on and two worth flagging.

### The one that mattered — T6 is not novel (F16)
A deep prior-art search, run the way the A4/B3 citation work was run. **Gündoğan et al. (ACM ICN
2021) compute exactly `M − H_f − g_a = s_max`** for 802.15.4/NDN: 55 B of headers leave 73 B, and a
64 B Ed25519 signature reduces application data to 9 B. The post-quantum literature independently
reports NIST signatures as incompatible with 5G SIB1's 372 B limit — our tier 1. And `(1−p)^n`
fragmented delivery is standard 6LoWPAN material, with "sliced signatures" an actively proposed
workaround.

**T6 was demoted from theorem to applied bound**, in docs/02, the paper (now "five theorems… and we
apply a known payload-exclusion bound") and the abstract. What survives is narrow and stated as
such: the *composition* (the sliced-signature escape is foreclosed when ε ≤ p) and the EU868
partition.

**This is the F9 lesson applied in time.** F9 cost a retraction because a claim went out before the
literature was read; here we searched first and downgraded a claim we liked. **T2a has NOT had the
equivalent check** — logged as A6, and no novelty may be implied for it until it does.

### External baseline
Searched for a published comparator and found **TBRD (2025)**, a TESLA-based authenticator for UAS
Remote ID reporting a 50 % overhead reduction versus digital signatures. Added as a structural
comparison, and it turns out to be the *interesting* kind: both approaches buy authentication bytes
with latency, but TESLA delays **verification** while batching delays **transmission**. For a
tamper-evident ledger that difference decides it — a record that cannot yet be verified cannot yet
be committed — and TESLA additionally forfeits non-repudiation. **We claim no superiority**; the
comparison is qualitative, which is logged as A7.

### Repo hygiene
`LICENSE` (MIT, with an explicit note that the vendored ns-3 and LoRaWAN module remain GPLv2) and
`CITATION.cff` were both absent — real gaps for a repo meant to accompany a thesis. Added.
`docs/failures/` documented a per-failure report process that had **never been used** while the
failures went into audits and the LOGBOOK; rather than leave the repo describing a process it does
not follow, it now redirects here. Dead `lane2` worktree and branch removed after confirming they
held no unique commits.

### mypy
Ran it for the first time: 18 errors, of which **two were real annotation errors and are fixed** —
`block_agg._buf` was typed `dict[int, …]` while the code correctly uses a `(src, block_id)` tuple
key (the comment even said so), and a `bytes` value in `json_enc` was never narrowed. The remaining
16 are design smells (LSP violations in the `Framer` hierarchy; BLS-only methods missing from the
`SignatureScheme` protocol), not bugs. Logged as E7 rather than half-fixed before a commit.

---

# Earlier phases (pointers)

P0–P7 are recorded in `audits/p0.md` … `audits/p7.md`, with the cross-cutting findings in
`audits/model_provenance.md`. Highlights worth knowing without reading them:

- **F9** — the broadcast residual. Our in-house reduction τ=2/(W+1) was wrong by 16× at N=50; the
  mechanism is *published* (Ma & Chen's backoff-counter Consecutive Freeze Process). **No novelty is
  claimed**; two earlier explanations ("18× capture", "we discovered the head start") were retracted.
- **F10** — freshness was specified as a hard constraint and had been softened to an annotation, so
  b=31 was reported as optimal while sitting **6.2× over** the latency bound. Headline moved
  96.77 % → 75.00 %.
- **F8** — NS-3 sinks outlived the sources, inflating every goodput ~4.8 %.
- **D9** — airtime is an OFDM-symbol *step* function; `T_fx` deleted, a test asserts its absence.
- **F4** — one 30-seed sizing protocol; single-seed sampling had drifted 4.1 %.
- **F1** — a decision (BLS 96 B) landed but a frozen artifact kept the old value. **This is why the
  staleness gate exists.**
