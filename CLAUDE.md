# CLAUDE.md — Standing Policy for the AUTHBC Agent

## Project (agent owns execution end-to-end; Mohamed owns decisions only)
AUTHBC: co-optimizing encoding × authentication placement × signature scheme × batching
for blockchain-grade UAV telemetry ledgers over 802.11 (LoRa arm later). Specs in `docs/00–06`
(03 archived); the whole project explained in `docs/PROJECT_GUIDE.md`. Owner: Mohamed A. Farouk.
Thesis deadline: March 2027.

## Read-first order (every new session)
1) this file → 2) `docs/OPEN_ITEMS.md` §1 (where the work is, what waits on Mohamed, what an agent
may do) → 3) `docs/PROJECT_GUIDE.md` when the whole picture is needed → 4) ONLY the docs sections
the task needs (`docs/README.md` is the index) → 5) docs/06 for the tools you're about to touch.
Templates: `docs/prompts/T_TEMPLATES.md` (§Resume, §Validate-Results, §Debug). The July phase
prompts and parallel plan are archived in `docs/archive/PLANNING_HISTORY.md`.

## The Eight Laws (non-negotiable)
1. **Plan first.** Restate objective, risks, step plan + acceptance criteria; get approval
   (plan mode) before executing. No unplanned side quests.
2. **Verify before assuming.** Unsure about an API/version/constant/formula? Inspect the
   installed package, source, or official docs BEFORE writing code against it.
3. **Never bypass a failure.** Failing test/install/KAT/determinism/odd number ⇒ STOP →
   Failure Report (docs/06 §7) → root cause → fix → regression test → green → continue.
   Forbidden forever: skipping tests, commenting out asserts, widening tolerances,
   mocking real data, proceeding "temporarily".
4. **TDD.** Vectors/tests with or before code. `main` is always green.
5. **Audit–attack–fix–iterate.** After each module and phase: attack scientifically
   (formula conformance vs docs/01–02, units, edge cases, stats per 02§8) and as an
   engineer (determinism, seeds, error paths). Findings → docs/audits/p<N>.md → fix →
   re-test.
6. **Check your results.** Before recording/committing ANY number, table, or figure, run
   §Validate-Results (docs/prompts/T_TEMPLATES.md): state the EXPECTED value/shape/sign/
   magnitude in advance and compare; run sanity gates; cross-check one point independently;
   confirm determinism + provenance. If a result is surprising, borderline, self-
   contradictory, or you're unsure finding-vs-bug — DO NOT average it away or assume it's
   fine: reproduce, hypothesize, explain-with-evidence or §Debug; if still ambiguous, raise
   to Mohamed. A plausible-looking WRONG number is worse than a crash.
7. **Scientific integrity.** Seeded runs; raw CSVs with config-hash + env headers; no
   fabricated/extrapolated numbers; >10% model-vs-measurement gaps investigated in writing
   (no hidden correction factors); negative results reported plainly.
8. **Decision points.** Items marked ⚠️ (D0–D7 in docs/00) and ANY spec deviation: stop and
   ask Mohamed. You created the repo and run everything; Mohamed only decides.
Plus: **Autonomous chaining** — after a green phase tag, continue with the next item of
`docs/OPEN_ITEMS.md` §1 (the July phase prompts are archived); stop only at ⚠️ gates/failures; write a §Handoff every phase. **Parallel discipline
(if D7≠serial)** — one session per worktree; edit only your lane's owned paths (07 §3, archived in `docs/archive/PLANNING_HISTORY.md`);
shared files are P0-frozen; merges at SYNC points only.

## Commands (the only supported entry points)
`make setup | lint | test | verify-frozen | bench-micro | bench-macro | exp-e1..e5 |
sim-ns3 | sim-ns3-matrix | sim-ns3-dcf | hw-capture | hw-reduce | figures`

## Environment facts
WSL2 Ubuntu 24.04; repo on Linux FS only (never /mnt/c); Python 3.12 venv; pins in
pyproject (cbor2==5.8.0 is deliberate); NS-3 **3.48** from source (docs/06 §2; migrated from 3.41 — see paper §Limitations); GitHub via
`gh`, private repo, conventional commits, push at green checkpoints, tag `p<N>-done`.

## Style
Small pure functions; every module docstring cites the docs section it implements;
type hints; no dead code; comments explain WHY, not what.

## Current status board (agent updates this section every session)
- **2026-12-30 — every security property is proven in ONE Tamarin model (F153, `predictions/A6b.md`, `formal/authbc_one.spthy`). Branch `tamarin-one-model`, LOCAL, not pushed.** 43 of 43 verdicts as registered (a confirmation: they were seen in an exploration first); five models broken on purpose each give a trace. ⚠️ **The tag `prereg-A6b` must be pushed with the branch**, or the registration test fails in CI. ⚠️ Continuity follows from signature and sequence number for an honest sender; the link's part is the shared predecessor. ⚠️ Never write "fully verified", "the protocol is proven secure" or "the implementation is verified": the model has whole frames, one clock, one session per key, no key/delta records and no group MAC.
- **2026-12-28 — headings, a frame figure and a visible comparison (branch `claude/project-thread-u2sob5`, from `paper-restructure`; not merged).** Mohamed's four asks, recorded in `docs/DECISIONS.md`. Section 7 is **Limitations**; Fig. 2 is the frame; Fig. 5 (`fig_prior_work.png`) sets AUTHBC beside the published schemes; Title since 2026-12-29: **"One Signature per Frame: Capacity of Authenticated UAV Telemetry Broadcast on a Shared Channel"**; QEdgeChainDB and RFC 9575's Wrapper are not named as related proposals (Mohamed, 2026-12-29). No result moved. ⚠️ Never write that signing several records at once is ours.
- **2026-12-27 — the introduction leads with the capacity model (one commit, `e029fa78`), five corrections, all Tamarin proofs rerun. LOCAL, not pushed.** ⚠️ Above occupancy 0.82 the model's error is **−0.3 to +7.7 %** (nine cells), mostly optimistic. ⚠️ Never quote "40 of 40" as validation: 24 cells were known; on the 16 registered ones our form of R holds on 16, the published one on 11. ⚠️ The capacity model needs the PHY/MAC timing and W, not only frame length and rate. ⚠️ `TestTheSentLog`: closed (whole-machine stalls up to 10.5 s against a 0.3 s window; it now sends for 30 s, `OPEN_ITEMS` E-SK). (Its security note, three models not composed, is superseded: 2026-12-30.)
- **2026-12-26 — the final referee review (A1–A28) and the Eq. (8) source corrections are applied to paper and thesis, LOCAL commits on `paper-final`, not pushed.** No result moved. ⚠️ **Twelve long runs, not ten** (6 void, each with its own reason). ⚠️ **TESLA with b = 4 carries 141.3 nodes, more than AUTHBC**: never write that AUTHBC beats every scheme; it leads among those that meet the deadline and give non-repudiation. ⚠️ The capacity model holds **below occupancy 0.82** (one stored cell above it is 7.7 % optimistic). ⚠️ Eq. (8)'s 1 − ρ and its normalisation are **ours**, not Norros's. Choices in `docs/DECISIONS.md`.
- **2026-12-26 — ONE final version of the paper on `paper-final` (Mohamed's 26 Dec approval).** Title then **"One Signature per Frame: How Many UAVs Can Broadcast Authenticated Telemetry on One Channel"** (replaced 2026-12-29; paper only; thesis keeps its title); topic headings; names **capacity model** (Eqs. 7–8) / **event simulation** (ours) / **ns-3**; Eq. (B3) is the **airtime rule of thumb** (no "envelope", no "capacity law", no "contention model" in the paper — tests enforce it). 3.30 is credited to the event simulation everywhere; the capacity model's 3.12 vs the converted ≈3.2 (factor 0.976 = 3.20/3.28 from a PAIRED event-simulation run, `model_check_emulation.csv`, not 3.23/3.30) and "was not the registered prediction". Hostile review: 25 issues (1 major: no batch is feasible at 10 rec/s, 100 ms — `design_map.csv` b* = 0), 22 fixed; list kept in the session scratchpad and in the final report. ⚠️ **`test_session_kit::TestTheSentLog` is intermittent (IndexError under load) and OPEN — not to be loosened, skipped or retried (Mohamed); find the cause in a separate session.** Declarations untouched (Author contributions placeholder). Do not merge `paper-final` into the default branch.
- **2026-12-24 — hardware presentation (Mohamed): the paper's hardware section shows only the four-radio ratio.** 3.28 over five valid sessions against **3.30 from the contention model (event simulation, `dcf_own_queue`, W1f's registered prediction) — not the equations, not ns-3**; Eqs. (6)–(7) give **3.12** for N separate nodes at 802.11b (`\eqDsssRatio`, δ = 4 µs) and have no form for four boards; about 3.2 = 3.28 × 0.976 (`\emScale`). Stated as agreement on the ratio only. Three-radio test (V1a): one sentence in Limitations + paper Appendix C.5; history and other checks in Appendix C.4. Figure legends no longer carry codes (thesis copies of the two figures updated by its byte-identity test; thesis text untouched).
- **2026-12-22 — the two branches merged on `paper-final` (from `a2hb0x`, `txnjyq` merged in).** Kept from `a2hb0x`: Eq. (6) by who had waited, the (1 + a) and detection-window derivations, Norros 1991 for Eq. (7) and its stored check, four boards ≠ N stations with ns-3's N-station ratio printed once (`\nsDsssRatio`, 3.19). Kept from `txnjyq`: plain names, §6.2 prior-work comparison, the δ table, the finite-station form (`eq:finite`, binomial count renamed k, two to five stations), numbered assumptions, the decision-table row, r = 2 out of the recommendations. Dropped: `\hwNstaRatio`/`\hwEmulGapPct` (a second N-station value from w1b.csv), the sentence "R lies between …" (no stored evidence), "Eq. (6) holds only as a total" (contradicts the who-waited check; now: by start distance only the total holds), the duplicate key `roberts1991superposition`. Generated files regenerated, not hand-merged.
- **2026-12-20 — the model's corrections are in the paper and thesis; U-W1 and U-T1 held (F151, F152).** Eq. (6) printed by who had waited, (1 + a) derived, Eq. (7) sourced and checked, the three-radio test named, four boards ≠ N stations (3.28 measured ↔ 3.16–3.20 for N). ⚠️ **"The traffic source does not matter" holds at 802.11a only:** strict timers at 802.11b give 3.06, not 3.19. ⚠️ Each part of Eq. (6) holds (17/18, 16/18), but "one waited" is 12–29 % short with ~20 stations and long frames. **Waiting on Mohamed:** appendix B rows for UW1/UT1.
- **2026-12-17 — every equation and proof of the paper and thesis reviewed (`docs/audits/2026-12-17_math_review.md`; branch `claude/project-thread-txnjyq`, from `a2hb0x`).** No printed number wrong (the model re-implemented from the paper's text gives 34.3/121.4/83.5/300.9). Fixed: Corollary 1's law is a SECANT, not a tangent; "ε ≤ p ⇒ r = 1 / n_max = 1" holds only at p = ε; the thesis window equation lost b/Λ; A4 W = CWmin+1; A7 DSSS note; A8 (Poisson) added; Prop. 1 proof and the gap and (1+a) terms derived; Roberts & Virtamo 1991 cited for (G25); loss written p (L is the link), law slope α. At the margin rule's p ≤ 3 %, r = 2 would meet V ≥ 0.95 (to 3.37 %); **Mohamed 2026-12-18: not in the recommendations**, target stays ε = 5 %, the design keeps r = 1. DSSS δ: sensitivity table at 4/10/15 µs (his decision). Done since: codes written out in full, the prior-work comparison in the paper's main text (§6.2). Mohamed's wider asks: no internal codes in paper/thesis, a prior-work comparison, DSSS fixed, all text checked against the experiments.
- **2026-12-11 — final results written up; paper main text pp. 2–27 (nothing deleted); thesis brought up to date (170 pp).** Report `docs/reports/2026-12-11_final_results/` (15 pp); paper moves in `paper/CHANGES_2026-12-11.md`; thesis changes in `thesis/STATUS.md` (ch. 8 `sec:closed-form`, ch. 9 W1l–HS2, appendix B `tab:prereg-late`, 50 rows, wording a draft). **Waiting on Mohamed:** UCMP/UMIX tags (committed untagged, not in appendix B); S0b has no outcome recorded; F-numbers for W1ad/HS2; cut beyond 25 pp. ⚠️ T70 = the Pi 4s' slot and window with a SHORTER wait after another's frame (70 µs target vs their ~94 µs), never "the Pi 4s' start timing".
- **NEXT SESSION: read §1 of `docs/OPEN_ITEMS.md` first** — where the work is, what waits on Mohamed, what an agent may do. Docs were tidied on 2026-11-01 (about 70 → 25; `docs/README.md` maps every old path to its new place).
- ⚠️ **Repo is PUBLIC and history was REWRITTEN** to purge the 84 MB vendored NS-3 tree. **The remote is authoritative — never force-push an older local branch over it.** Copyrighted PDFs in `docs/literature/` stay by Mohamed's decision (risk accepted, `DECISIONS.md`).
- **Phase: P11 — the reviewer revision and the review of 2026-10-27, both applied; waiting on Mohamed (journal, author details, thesis reading, PR #1).** Branch `p11-reviewer-revision` (PR #2, draft), which contains `p10-followups` and `p9-supervisor-revision` (PR #1). Work from any machine: `git clone`, `git checkout p11-reviewer-revision`, `make setup && make all`; `make paper` also needs the Springer template files (`paper/README.md`).
- **2026-10-24 — the reviewer revision (A1–A17) is in the paper and the thesis.** Branch `p11-reviewer-revision`, PR #2 (draft). Every reviewer point has a figure or table (`analysis/figures_revision.py`, `tests/test_figures_revision.py`); the paper's registration appendix was removed on 2026-10-25 (Mohamed); the thesis keeps its Appendix B. ⚠️ **Mohamed's rules (2026-10-24):** no generative-AI statement and nothing showing AI made the paper or thesis; A14 and B1–B5 not stated anywhere, not even as future work, until he buys the hardware; A12 left out. See `docs/DECISIONS.md` (2026-10-24 table).
- **2026-10-27 — the review of the 18-page paper (`docs/review 27-10-2026/`) is applied.** Every item → change → place, with the options left to Mohamed: `docs/review 27-10-2026/CHANGE_LOG.md` (the folder is NOT in git: public repo, his call). The paper is now in **Springer Nature `sn-jnl`** (his earlier Communications Engineering submission's layout), **nothing cut**, 802.11 first everywhere. ⚠️ `paper/sn-jnl.cls` and `paper/sn-mathphys-num.bst` are **git-ignored** (the class's distribution clause): a fresh clone must download the template before `make paper`. ⚠️ `main.tex` was assembled by scripts in the session scratchpad; **edit `paper/main.tex` directly from now on**. S-01 registered and run (`prereg-S01`): capacity at 97 % delivery **27.6 → 97.3**, both predictions held. Fig. 1 is TikZ (`paper/fig_overview_tikz.tex`), shared with the thesis.
- **2026-11-05 — the desk work on the main open items (W1–W9, `docs/OPEN_ITEMS.md` §2a).** **W1(a)** (F116): AUTHBC's ratio survives the windows real cards use, 3.48/3.52 against 3.53 (ns-3). **W4(a)** (F117): no telemetry of the schema reverses the ordering, 2.75× at worst. **W6** (F118): encoding proven injective (docs/02 §11); GNSS holdover 10–15 h with a TCXO (§12). Wording for the paper: Q12–Q14. ⚠️ Hardware corrected: only the two Pi 4 are 5 GHz; the Pi 3 Model B and two BeagleBone Blue are 2.4 GHz → the **2.4 GHz campaign** (802.11b, 1 Mb/s): Phase 0 = W1b (model vs ns-3 at 802.11b) and W1c (hardware predictions). New tags are held in `NOT_YET_IN_THE_THESIS` until Q11.
- **2026-11-05 — the boards, and W1d stopped at S0 (F120, F121).** The Blues have **no ad-hoc mode** (−95; `wlcore` dropped it in 2015) → W1c superseded by **W1d** (pi-A, pi-B, Pi 3; channel 11, clear of the router on ch 1; `prereg-W1d`). S0: background 0.09 %, both Pi 4 at 1 946 µs (short of the standard's 2 224, as at 5 GHz) — **the Pi 3 failed the rate check** (4.7–5.0 ms); by the registered stop rule S1 was **not run**. ⚠️ **F121's reading ("the radio throttles itself") is WITHDRAWN (F122):** repeated at 12:53 with the Pi 3 moved beside the Pi 4s and Blue 2 unplugged, the Pi 3 ran at 2.45–2.51 ms and held 422–454 frames/s with no decay — the cause was outside it (place or Blue 2: confounded; Mohamed will not use Blue 2). No board can capture frames (the Blues' monitor mode delivers 0 frames; the Pi 4 has none). ⚠️ Kit: `hw/channel/run_window_plan.sh` + `run_sniffer.sh` (the sniffer does not work on the Blues). **Q15 → W1e** (Mohamed): the three Pis side by side 10–15 cm apart, both Blues unplugged, W1d's contention windows between one rate check per board before and after — void unless all six in band (`prereg-W1e`). **W1e ran 13:34–14:07: valid; 11 of 12 contention points held (F123)** — the miss A–B at 0.50 by 0.0075 points; loss above the model at low load and below at high in every group (W2's symptom, second band). TP-Link (RTL8188EUS) on Blue 2: joins the cell, but broadcasts ≥3.9× faster per frame and the kernel driver cannot slow it (F124); no route in the kernel driver (source read); the community driver's `rate_ctl` (`echo "0x00 0"`) would fix broadcasts at 1 Mb/s — built with Mohamed's approval: **probe 3 (F125): at `rate_ctl` 1 Mb/s the TP-Link saturates at 1 963 µs (Pi 4s 1 945), tx_dropped 0, a fourth station of the model.** ⚠️ ~~froze in the revert~~ **F126: no freeze. The revert succeeded and Blue 2 reset seconds later** (hardware event, power suspected; 14 later exits on PC USB clean; probe 3 on a 5 V micro-USB adapter; reproduced there 0/11, so 1 reset in 26 exits, cause undetermined, Fisher p = 0.46). Session safeguards in F126. Watchdog 30 s now on. **W1f (F127): 4 radios, valid; N = 4 contention 3/3; AUTHBC crossing 31.57 vs model 29.50 (+7 %); per-record not determined, so the hardware ratio is NOT measured (< 3.32). Loss depends on the sender (capture by the stronger one), all 14 points above the model.** **W1g (F128): VOID** (senders unbalanced, spread 5.08×; Pi 3 out of its band at 2 780 µs). ⚠️ ~~balance lost after a reboot; the ratio is not measurable with this kit~~ **corrected: cause UNDETERMINED.** Blue 2 and its dongle were found displaced at about 08:25, when unknown; my "reception unchanged, so it did not move" was invalid; the per-boot explanation is unproven. → **W1h (F130): VOID by a hair.** Gate GO (1.433×), the session's A31 spread 1.549× (rule ≤ 1.5×); all else held. Reported, NOT scored: ratio 3.32 (model 3.30). ⚠️ Never quote 3.32 as measured. **W1i (F131): no session**: the adaptive preflight did not tune in five; the balance wanders more than a 2 dB step moves it at 10–15 cm spacing. Next lever: physical layout (new registration). ✅ **W1j (F132): VALID — the hardware ratio is 3.280 vs model 3.304 (−0.7 %), all five scored claims held** (1 m square, Pi 3 35 cm inward, pi-A 6 dBm, Pi 3 11 dBm; gate 1.092×, V5 1.208×). **W1k (F133) repeats it: 3.272.** Limits: 802.11b 1 Mb/s, 4 boards, one setup. **W3a (F134): loss measured on air** (1–30 %, three walls, 1 Mb/s): all three claims held; long frames 2.0× vs the BER model's 5.0×; AUTHBC's length penalty 1.24 (95 % 1.06–1.45) vs 1.14. ⚠️ **F129: the Pis broadcast at 6 Mb/s in their FIRST ad-hoc session after a boot** (1 Mb/s later): never reboot the Pis right before a session, run one ad-hoc session first. No board is reachable during a session. **Before every long hardware run: the 3-minute PREFLIGHT** (`analysis/hw_preflight.py`, `hw/channel/README.md`; Mohamed 2026-11-06): Pis at 1 Mb/s, TP-Link rate, pi-B power, node 4 join, supply, balance; GO or the long run does not start. The Pis' probe folder lacked `revert_adhoc.sh` (my deploy slip; the reboot deadman recovered them). Blue 2 boot races fixed (driver `ifname=tplink0`; iwd after the TI `wlan0`).
- **2026-12-04/05 — C2, V1b and HS1 (branch `claude/project-thread-a2hb0x`).** C2 valid, none fits → used as calibration (d_rx: Pi 4 94 µs, Pi 3 91 µs). **V1b held 3/3, HS1 held 9 of 13** (every sweep error positive, the simulation pessimistic; `predictions/V1b.md`). ⚠️ **F144: both are two errors of opposite sign** — the radios capture (the third board receives about half of collided frames) and the simulation counts 11–45 % too few collisions (δ = 4 µs short for DSSS; a knife edge at d_rx − d = 2 slots + δ). Diagnosis `docs/revision/2026-12-05_v1b_sweep_diagnosis.md`; the fixes wait on Mohamed. Never read V1b's pass as the simulation being right at those loads.
- **2026-12-08 — J1 DONE (F149; `predictions/J1.md` Outcome).** Valid: 3 sessions, 18/18 joins usable, all 36 G31 windows high (0.561–0.938). **The low state (W1aa's run) was not seen: level "not separated", low rate ≤ 0.153 per join (one-sided 95 %); tracking not testable.** Registration slip: its expected registers came from the TP-Link's own cell; in the Pis' WMM/HT cell the slot is 9 µs, OFDM SIFS 0x0e, and VO reads `0x97` from a driver misparse of its own WMM element (source-traced; broadcasts stay on BE). Post hoc, hypothesis only: 4 joins started ~3 µs later and deferred 26.5 % (vs 6.8 %) with high-state collisions; gain 0xC50 = 59 in exactly those, = the weakest peer's signal % in 36/36 windows (every peer −41; W1aa's run also −41, pi-B 2–5 dB up). Next (pinned-gain test, more joins, or neither) is Mohamed's.
- **2026-12-08 — J2 DONE (F150; `predictions/J2.md` Outcome).** Mohamed: "A pinned-gain test", then "go". 3 sessions, 54/54 windows valid, every pin held (0xC50 = pin in all reads; 0xC4C moved with it as predicted). **Registered verdict "the gain does not set it": d = 0.050 (95 % 0.031–0.069) < 0.10.** ⚠️ Not zero: positive in all 3 sessions, p = 1/20 001 — a quarter of J1's 0.199. **Reported: the start gap followed the pin entirely** (every 59-window p50 52.8–54.3 µs vs every 56-window 49.7–51.1), so J1's late start is the gain setting's (with its EDCCA threshold); the spread unchanged. Post hoc, hypothesis: J1's large deferral needed gain 59 and pi-B at −41 together. Limit: driver RSSI constant within a join (maybe join-time). Next is Mohamed's.
- **2026-12-09 — Option 2: Stage B DONE (calibration); W1ab run: no valid session (LOGBOOK 2026-12-09).**
  * **The step.** Mohamed chose option 2: node 4 on the Pi 4s' timing
    (`docs/revision/2026-12-08_option2_plan.md`), swept at 70/82/94 µs ("Sweep 3 targets").
  * **Stage B.** The slot register sets the backoff. Under Turbo EDCA's TXOP the TP-Link bursts,
    and TXOP 0 stops it. o = 10 µs. **pi-B's re-sends were solved at every target** (share
    0–0.004), but **the spread rose at every target** (T70 1.90–2.35×, the TP-Link the strongest;
    defaults 1.40×). The rule picked 94 µs on a tie, the worst target on every readout: the Pi 3 B's
    lost collisions are invisible to the measure.
  * **W1ab (`predictions/W1ab.md`): Mohamed "Go for 1", T70, chosen after its loss was seen, stated
    as such** (the balance note's §3 caveat applies). Part A: the mechanism in 6 fresh joins
    (A1–A4). Part B: W1m's tuning at 1.25× from W1aa's powers, then W1h's long run, up to 3 runs.
    My expectation: TUNED about one chance in five.
  * **Kit bug found at registration and fixed:** J2's gain-pin hook read W1h's P9 windows as a gain
    of 9. Two-digit labels only now; no data affected.
  * **W1ab ran (Mohamed: "First start the session").** Part A: valid 6/6, A1/A3/A4 held, A2 missed
    (10/12, the start ~4 µs earlier than Stage B's), PROCEED. **Part B: TUNED at step 6 (1.217×), gate
    GO (1.267×), the session VOID.** Node 4 left the Pis' cell in window 27 (first time in 18 TP-Link
    sessions; cause unknown; ~14 min into the first T70 join longer than 8 windows). Afterwards the
    driver rewrote its EDCA (BE AIFS 60 → 50 µs), and the timing row failed in 24/52 windows. "One
    session only": **W1ab ends; never quote its void rows.** The scorer crashed on the run (no
    receiver for a solo window); fixed in `126e1e1d` with a regression test.
  * **W1ac drafted (`predictions/W1ac.md`; Mohamed: "Draft a new registration with the live stop").**
    W1ab's session again with a live stop: node 4 stops when its BSSID is empty or its own cell, each
    Pi when it got 0 of node 4's frames (`chip_check.sh` 3rd arg; only with a plan's `# watch: 4`).
    A departure is a RETRY in tuning and voids a long run whatever its gate, the next run following
    (K = 3 with ABORTs). Tuning from W1ab's tuned P; no Part A. Neither trigger fires in any other
    TP-Link session (min ~~2 382~~ **1 096** frames: the first scan missed W1aa; corrected in the
    outcome). Private chain `run_w1ac.sh` + early collector, stub-tested.
  * **W1ac registered (`prereg-W1ac`, Mohamed: "Yes, start the run"; no board moved; boards W1ab's
    boots, `0x0`).**
  * **W1ac DONE 2026-12-09: VALID at run 1, all six held.** TUNED at step 4 (1.22×); gate GO
    1.268×; no departure (node 4 in the cell 52/52, 25.7 min). AUTHBC 30.661, per-record 9.346,
    **ratio 3.2806** (model 3.304, W1j 3.280; valid W1j/W1k/W1n-s2 3.272–3.297). Node 4's timing (T70) did not
    move the ratio in this layout. One session; T70 and P₀ post hoc (the paper must say so).
    Recount exact, re-score identical. Next is Mohamed's.
  * **W1ad and HS2 drafted 2026-12-10, NOT tagged** (Mohamed's plan
    `docs/revision/2026-12-09_W1ad_HS2_plan.md`, Stage 0 approved). **W1ad:** W1ac repeated with T70
    and P₀ `1:800,2:auto,3:auto,4:auto` fixed before any window; W1ad-6 = the ratio in 3.117–3.445;
    the first tuning step is the preflight (Mohamed). **HS2:** the four-radio curve below the
    crossing (W1f's mapping), 13 scored points, runs L (42 windows) and M (47) at W1ad's session
    powers; HS2-1 = W1f-3's 0.3–1.4×, HS2-2 ≥ 11/13 (power-checked: resolvable, but cannot tell 0.7×
    from 1.0×). Four plan errors reported (§2 u = 1 at 32.35; §3's preflight tool; §5.3 42/47
    windows; §5.5's risk from W1e's three radios). Private chains `run_w1ad.sh`, `run_hs2.sh`,
    stub-tested.
  * **W1ad and HS2 registered 2026-12-10** (`prereg-W1ad`, `prereg-HS2`; Mohamed: "I approve and
    start now"; no board moved; the four Pis on W1ac's boots, `0x0`).
  * **W1ad DONE 2026-12-10: VALID at run 1, all six held.** TUNED at step 1 (the preflight, 1.237×,
    P₀); gate GO 1.313×, V5 1.334×, no departure (52/52, 25.7 min). AUTHBC 30.601, per-record 9.306,
    **ratio 3.2885** (W1ac 3.2806, +0.24 %): **W1ac repeats with T70 and P₀ fixed in advance.**
    Pooled over the five valid sessions 3.2836 (SD 0.0097). Recount and re-score exact.
    HS2 started at once at P₀ (09:20).
  * **HS2 DONE 2026-12-10: HS2-2 held, 13/13.** HS2-L (gate GO 1.347×) and HS2-M (GO 1.299×) each
    valid at run 1, no departure. Every scored point inside W1f-3's 0.3–1.4×; measured/model 0.70–1.00,
    falling with load (post hoc fit 1.209 − 0.526·u vs the registered trend 0.967 − 0.261·u; they
    meet at the crossing). Low points (reported) 0.83–1.34×: A13 1.34× may be a low-load excess.
    Recount and re-scores exact.
  * **Fig. 5 updated** (`docs/reports/2026-12-04_model_and_results/`, copied from `voac32`):
    * five-session diamonds plus HS2's curve, joined to hardware points only;
    * the registered four-board prediction at HS2's points.

    **Two errors in the 2026-12-04 text, corrected and flagged for Mohamed:**
    * the board mapping was written N/4; the sessions ran (N − 1)/3;
    * "one further" void November session was two (W1h, W1n s1).
- **2026-12-08 — desk study after W1aa (F148, `analysis/hw_overlap.py`), no board time.** The void was the TP-Link's response to **pi-B's immediate re-sends**. In five sessions it started in the same slot with them (75–85 % of its waiting cases); in the run it deferred (19 % same slot). The state held all 26 minutes of the run, so it is set per session; its cause is unknown. In this layout every loss is a collision decided by capture. Collisions between two Pis that no one sees were found by bracketing each frame no Pi received (partners for 86–99 %, null about 20 %). **The balance bound:** with the TP-Link and pi-B as measured in the two states, no common level for pi-A and the Pi 3 does better than **1.347×**: 1.5× is possible at best with 0.15 to spare, and 1.25× is not. The TP-Link's receiver reports −41 dBm for every peer, so captures there cannot be predicted. The levers (node 4's radio, the state, attempt-until-GO, power) are Mohamed's.
- **2026-12-07/08 — W1aa: the TP-Link as node 4 on the B+, no valid session.** `prereg-W1aa` at `828b7ac1`. The preflight read GO at 1.120×. The long run's gate read **ABORT at 1.763×** on the same seeded windows (V5 1.710×). Reported, not scored: ratio 3.2797. ⚠️ My ±0.08× noise estimate came from one pair of sessions.
- **2026-12-07 — W1z: the layout of six unregistered balance checks (best 1.420×), no session.** `prereg-W1z` at `9d79df64`; the Pi 3 B on its third original cable, soft-rebooted by Mohamed, **held `0x0` in all 48 windows**. **Not TUNED in six steps: 1.340–1.544×** (step 6 1.340×, the closest registered four-Pi step). The rule's moves (pi-A to its floor, pi-B 14 → 10 dBm) crossed no sender at any receiver, so the losses did not change; the B+ loses 9.08–9.75 % at pi-A (14–25 dB below the others there). **(b) ≥ 4 dB rule held 70/70 (139/139 pooled).** Next four-Pi step is Mohamed's.
- **2026-12-07 — W1y: W1x's layout, the Pi 3 B on a second charger, no session.** `prereg-W1y` at `adb00e2c`; RETRY (F129), then **not tuned at 2.007–2.163× over six steps** (the B+ weakest in every one), and **NO-GO at step 6: the Pi 3 B dipped 6 s inside its own solo window** (second charger; `0x50000`, sticky). (a) W1x's three-board balance **not repeated: 1.259×, weakened**. **(c) the ≥ 4 dB rule held, 49/49 (69/69 pooled). (d) F147 held out of sample: 3.125 dB/dB** (pi-B 1.00). (e) Links move −10..+4 dB in one layout. The Pi 3 B's power, its reboot, and whether the four-Pi arm goes on are Mohamed's.
- **2026-12-07 — W1x: pi-B rebooted, raised ~50 cm and moved 30 cm out, no session.** `prereg-W1x` at `7b73c015`; RETRY (F129), step 1 **1.923×** (lowest four-Pi first step; pi-A/pi-B/Pi 3 at 4.98–5.39 %, the B+ 9.58 %), then **NO-GO at step 2: the Pi 3 B's new adapter dipped 4 s inside a G31 window** (`0x50000`, sticky). (a) R −4.7 dB, not separable from drift. **(c) the ≥ 4 dB capture rule held at its first registered test, 20/20** (small sample). (d) F147 not applicable. The Pi 3 B's power and reboot are Mohamed's.
- **2026-12-06 — W1w: the couch setup with the B+ rotated 90° ccw and the Pi 3 B on a new adapter, no session.** `prereg-W1w` at `13062934`; no RETRY, every check held, **not TUNED in six steps** (2.19–2.81×; step 1 2.557×, between the bands). **(a) The B+'s gap 22.5 dB: no change** — its links moved −5..+2 dB, within the −4..+7 of links it did not touch. **(c) F146's capture rule out of sample: 19/24 = 79.2 %, WEAKENED**; all five misses at 1–3 dB signal gaps, and 0 of 4 discriminating cases followed the local order. After the fact: pairs ≥ 4 dB apart 202/202 over four series (a threshold rule needs its own registration). **F147:** the Pi 3 B's output falls ~3 dB per commanded dB (pi-B ~1:1), so the rule overshoots it. The next four-Pi step is Mohamed's.
- **2026-12-06 — W1v: the four Pis 45 cm up on a couch, no session.** `prereg-W1v` at `70c5ec09`; RETRY (fresh boots, F129), step 1 3.008× (no improvement), then **NO-GO at step 2: the Pi 3 B read `0x50000`** (under-voltage between step 1 and 2, outside any window) — fix its power path before any run. Every link 8–26 dB stronger, balance no better. **F146:** each receiver's losses follow the signal order there (55/56 receiver-steps over W1t/W1u/W1v); the B+ is 14–30 dB below pi-B both ways, beyond power's ~10 dB range — the lever is the B+'s antenna path, not power. Next is Mohamed's.
- **2026-12-06 — W1u: W1t with the B+ moved to 25 cm from the centre, no session.** `prereg-W1u` at `56280464`; not TUNED in six steps (2.68–3.01×). The B+'s own links moved ≤ 3 dB, while the Pi 3 ↔ pi-A link (neither board moved) rose 12–14 dB, so a taped layout does not fix the radio geometry. Across W1t + W1u, pi-B (3.2–3.9 %) and the B+ (9.0–11.4 %) are fixed ends: power cannot balance these four Pis. Post-hoc, untested: at the Pi 3's 8 dBm (−90/−91 at the B+) the pair's losses at each other jump, which fits not deferring. Next step is Mohamed's: a registered sniffer test, or stop the four-Pi arm (W1j/W1k/W1n stand).
- **2026-12-06 — W1t: W1j on four Pis, no session (branch `claude/project-thread-a2hb0x`).** A Pi 3 B+ (`pi-d`; the Pi 4s' BCM4345/6 and firmware on a 1.4 GHz Pi 3 host) as node 4, the TP-Link sniffing from the centre of a new 1 m square (Mohamed). `prereg-W1t` at `deb72cae`; **not TUNED in six steps** (3.109 → 2.758×; every other check held): the B+ the weakest at full power, pi-B the strongest at every power, so power cannot balance this square — the layout is Mohamed's. **F145:** the B+ cycles like the Pi 4s (2 020 µs against the Pi 3 B's 2 230), so the Pi 3's slower cycle is its radio's. Untested hypothesis in `predictions/W1t.md`: the Pi 3 / B+ pair (−81 to −90 dBm) may not always defer to each other; the sniffer's start offsets would tell.
- **2026-11-29/30 — the hardware-matched model (branch `p14-frame-level-campaign`).** The radios' window cannot be set, so a model with each radio's measured rule as input: `docs/reports/2026-11-29_matched_model/` (logged survey, 440 works). Accepted by Mohamed 2026-11-30 with two amendments (DECISIONS). The development check (75 cells) is NOT validation; a simulation bug was found and fixed (F143); two limits recorded with no tolerance change (H-all many-station optimistic up to 8 %; few-station up to 14 % at N = 3, u ≥ 0.45). **U-M1 (registered, `prereg-UM1`) held 64/64.** Next: C2's plan draft (`docs/revision/2026-11-30_c2_plan_draft.md`) waits on Mohamed, then C2, then V1b.
- **2026-11-30/12-01 — three model improvements, no hardware (branch `p14-model-improvements`; report `docs/revision/2026-11-30_model_improvements.md`).** **A `prereg-UCMP`:** on 40 stored ns-3 cells the root of (G5)+(G25) is within ±5 % on 40/40, (G9) 26/40, **HVS 12/40** (nearer than ours on 8 802.11a cells); MCR and SEP not reproduced, not scored (Mohamed). Say only "on these cells, compared with HVS". **B `prereg-UMIX` held 8/8** (mixed swarm, two classes: −3.2 … −1.2 % at 802.11a, +0.6 … +1.7 % at 802.11b; the light class binds in ns-3 too). **C:** G9's elasticities exact but fail the brief's 1 % test against the root; **Mohamed 2026-12-01: quote G9's closed form with the root's finite differences beside it**; hardware band dominated by W. ⚠️ Tags `prereg-UCMP`/`prereg-UMIX` are local only (cloud proxy 403): Mohamed pushes them.
- **2026-11-19/21 — the next phase (`docs/prompts/NEXT_PHASE_PROMPT.md`), branch `p13-sending-pattern` from `p12-unified-model` (not merged).** Mohamed's decisions: `docs/DECISIONS.md` 2026-11-19 and 2026-11-20. **Every future session plan logs per-sender signal strength.** **Done:** A; ch. 5's line count and its guard removed (Mohamed). **B `prereg-UG25` held 16/16** ((G25) −3.45…+0.31 %; Poisson −3.6…−7.8 %). **D `prereg-UCAP` failed as registered 430/460** (my misreading of `CaptureNewFrame`'s window) → **`prereg-UCAP2` held 552/552**; `capture.THETA_NS3` = 4 dB. **C:** the finite-station form **`prereg-UFS` held 12/12** at N = 3–5, u ≤ 0.5; Malone–Duffy–Leith adapted to broadcast does **not** hold at N = 2 → no closed form at N = 2 (U6). **F137:** `dcf_ns3rule` loses 0.14–0.79 of ns-3's loss at N = 2–3; rule A tracks ns-3. **E `prereg-UC7` 12/18**, `prereg-UC7B` held; LoRa per-node loss is **bimodal at C = 1, 3** (every-sender criterion). **U5:** no LoRa N_max moves; printed deliveries move up to +0.0134 / −0.0053 → **decision request** (`docs/revision/2026-11-20_u5_frozen_lora.md`). **G1:** capture lower bound 1.4–2.0 % median (1 m square). Session plans for approval: `docs/revision/2026-11-20_session_plans.md`. **F `prereg-UF`: (G23) 12/16, (G24) 2/16, the outlier failed — every miss optimistic.** (G23) fails only at 802.11b cell C (+5.05…+7.26 %): (G25)'s curve at occupancy ≈ 0.85 (**F140**) plus q's missing half-duplex factor (N − 2)/(N − 1) (**F138**). (G24)'s misses are my registration error: the statistic was a sample minimum (**F139**, the fifth small-sample instance). The outlier is a partially hidden station: one −82 dBm threshold for reception and carrier sense (**F141**). Per pair, (G22)'s geometry holds (correlation within 0.021 of its noise ceiling). **H (a)** 5 GHz anchor: saturated pair matches W = 16, one-sender cycle W ≈ 10 (F115 inside ns-3). **H (b)** W1f at 65 fps: hardware 0.00573 between the 9 µs-slot family's capture ends (0.00513–0.00620), below every 20 µs-family run; **not** used to pick the family (Mohamed's rule). **G1** survives a count-noise null (square 6.6–8.8× it; side by side only 2.3–3.1×). **Reported:** `docs/revision/2026-11-21_sending_pattern_and_capture.md`. **2026-11-21, Mohamed decided** F (a)–(d), U5, the sessions (`DECISIONS.md`). **(c) `prereg-UG25H`:** (G25) past occupancy 0.78 without capture is optimistic by +1.2…+2.4 % (F140's +3.6…+5.5 % held at none). **(d):** the model is limited to swarms where every station hears every other (F141). **(a), (b) `prereg-UF2`: 24 of 24 held, every one conservative** ((a) −0.12…−0.86 %; (G24a) per 20 s −1.30…−4.79 %; (G24) pooled −0.15…−1.41 %; the half-duplex factor not separated from its absence, −0.69…+1.42 % without it). **U5:** the N ≥ 20 drift CLOSED (clean-tree rebuild = today's build, 480/480; libm upgraded twice since July, untested); the ch. 10 note approved and inserted 2026-11-22 (narrowed to the deliveries its subsection prints; guarded). **Hardware:** kit (`rssi.sh` per-peer firmware RSSI — `iw station dump` is empty in IBSS on brcmfmac; `run_window_plan2.sh`; receive timestamps) and `prereg-W1p` (session 3), `prereg-W1r` (session 2) tagged; `prereg-W1q` (session 1) tagged 2026-11-22 (P0 = fixed 15 dBm, confirmed: `auto` reads back the 31 dBm cap). Board time ≈ 2 h 40 min. **2026-11-22 at the boards:** preflight GO on the first ad-hoc session after a boot (Pi-only, `plan_w1pqr_preflight.txt`); **W1p ran, all 15 windows; pi-B's chip then locked in the revert** (159 s, no address; the 09:54 soft reboot did not clear it, a power cut did) — the revert now logs each step and keeps the kernel log (DECISIONS). **W1p scored: neither family consistent** (pair loss 0.1029 at 262.7 fps vs 0.413/331 and 0.169/288); W not identified within the two, σ 9 µs nearer, not adopted; per-peer RSSI rejected at all three → fallback. Both families were fitted to W1f's frame-burst-on cycle; today's are 4.7/7.8 % longer (seen after scoring). **W1q** (1 m triangle) **5 of 6 held**: the 0 dB step and the optional step (pi-B receives) held; at the 3 dB step the Pi 3 kept the stronger frame 93.7 % at ΔRSSI 1.5 dB (4 dB rule: none). Steps 6–15 void: the fallback averages an after-window reading that is not the sender's (seen after scoring; mid-only would need a fresh check). **W1r** (side by side, 20 cm: a deviation Mohamed chose before the run) **valid; reported, not scored** (W1p chose no family): σ 20 inside at 2 of 12 points, σ 9 at 1 of 12; the hardware lies between them; pairs with the Pi 3 lose 1.01–1.63× AB where ns-3 gives 0.20–0.52× (seen after scoring, hypothesis untested). All three sessions done. **Mohamed, 2026-11-23:** `p12-unified-model` merged into `main` (fast-forward, `2713629e`); one last session **W1s** (capture curve on unseen steps; the window re-derived once; the Pi 3's timing) with a fixed end, then **U3 closes whatever the outcome**, no more hardware this phase; then this branch into `main`; thesis/paper drafting on `main` only (U8: a new chapter for the unified model, placement approved). **W1s ran 2026-11-23, valid:** the capture curve not used (2 of 3 mirrored steps); the window not identifiable without a frame sniffer; the Pi 3's timing an unexplained property of the BCM43430. **U3 CLOSED.** p13 merged into `main` (`f476d2a3`). **Then, same day: U3 REOPENED (Mohamed) for a frame-level campaign on branch `p14-frame-level-campaign`**: gate S0 (the TP-Link on Blue 2 in monitor mode, the F125 build), calibration C1–C3 → parameter file → his review → validation V1–V4. **U8 paused** until it reports.
- **2026-11-18 — the unified-model task is reported:** `docs/revision/2026-11-18_unified_model_validation.md` (three tables, the failures, C5, the audit, open questions, §Handoff). Five decisions wait on Mohamed (U1, D4, the burst, C6/C7, merging).
- **2026-11-17 — the unified closed-form model (branch `p12-unified-model`).** Mohamed's task: score the model against
  ns-3, audit ns-3, add 802.11b. Done:
  * the model module (every test vector);
  * 74 stored crossings scored;
  * the audit (13 items; `docs/audits/2026-11-17_ns3_implementation_audit.md`);
  * U-C1 run: 17 of 48 held (the totals hold, the three-term split does not);
  * ✅ U-C2 run: 6 of 6 held (b = 16/32/64: law −1.96/−2.93/−2.70 %, root −2.84/−3.37/−2.87 % of
    ns-3's 366.72/547.15/717.27); the gain bends away from b as the law says;
  * ⚠️ U-D run (802.11b, standard configuration): **D1 Pb1B 10/10, Pb1D 1/18** (the model 4.97–6.34 %
    below ns-3 at 15–37 stations, outside the registered ±5 %); **D2 12/12**; **D3 18/48**. The model
    is below ns-3 at all 24 crossings; the evidence points to its Poisson assumption. Tolerance NOT
    widened — Mohamed's call (`predictions/UD.md`);
  * the twin's options for C3–C5 (`--sizePattern`, `--burst`, `--rxPowerDbm`) built and gated at
    their defaults (9 / 9 identical), and checked on short runs (`ns3/check_twin_options.py`, 6 / 6);
  * 2026-11-18, Mohamed: Pb1D recorded as failed; go on with C3–C5, then the validation document;
    open item **U1** (a finite-station, periodic-source loss expression) waits for his go-ahead.
    U-C3 (key record, r = 2 / 4) and U-C4 (unit over n = 2 / 3 frames) registered;
  * C5 respecified by `docs/prompts/CAPTURE_PROMPT.md` §8 (Mohamed, plan approved 2026-11-18):
    **F135** — at 6 Mb/s with constant power ns-3 receives a frame perfectly or not at all (the
    decoding threshold lies below the −82 dBm / 4 dB detection floor), so R5 does not apply there.
    D1 (48 Mb/s, −77.17 dBm) registered: best batch b = 8 at 51.70. D2 (6 Mb/s, Nakagami) next;
  * ✅ U-C3 **4/4 held** (key record, r = 2 / 4: law +0.10 / +2.80 %, root −2.73 / −1.71 %).
    ⚠️ U-C4 **failed** (unit over n = 2 / 3 frames: root +35 / +62 %, optimistic): the unit rule
    holds, but a unit's frames sent together lose 1.7–2.3 × the expression's per-frame share;
    spread out they lose 0.95 × (diagnostic, unregistered). Mohamed: record it; register the spread
    case and a burst correction, each tested on new runs/cells;
  * ✅ U-C5-D1 **held**: at 48 Mb/s the measured best batch is b = 8 (52.78 against 51.70); capacity
    rises, falls and is zero at b = 32 — R5 holds in ns-3;
  * ✅ U-C4S **2/2 held** (fragments spread: root −2.79 / −2.81 %; verification wait 40.0 / 53.3 ms, as
    (n − 1)/(n·f) says). ⚠️ U-C4B **failed** where scored (the burst correction +8.8 / +8.9 %,
    optimistic; it removes 63–75 % of the excess). For Mohamed;
    the twin rebuilt with `--nakagamiM` for D2 and gated;
  * **F136** (C5 D2): with per-frame fading at 6 Mb/s a frame is still error-free or undetected
    (ns-3 holds one fading draw over a frame), so no length dependence; D2 recorded with no
    capacity runs (Mohamed). Hardware best batch from W3a's measured loss (`analysis/c5_hardware_link.py`):
    interior optima 67 / 35 / 3 records on three links; beyond the measured range on three.

  ⚠️ ns-3 does not follow rule A (an idle arrival waits DIFS), but capacity moves ≤ 0.40 %. EIFS
  never starts. 802.11p airtime is up to 4 µs short. ⚠️ The access-delay claim failed as
  registered (a defective registration); see the logbook.
- **2026-11-08 — the models as mathematics; W1l, W1m no session; ✅ W1n VALID: the hardware ratio repeats a third time, 3.297.**
  * **Derivation.** Paper Appendix B (37 pp) and thesis ch. 8 now state assumptions A1–A7,
    Lemmas 1–3, Proposition 1 (the closed form) and Corollary 1 (the airtime law as its tangent).
    **Sepulcre et al., IEEE TVT 2022** is cited as support.
  * **Deck, revision 4.** 72 slides: the derivation; recent work 2020–2026; recent schemes
    modeled; capture explaining the four-board gap; Tamarin's prior use, models and real verdicts;
    defenses illustrated. Git-excluded.
  * **W1l: no session.** The square was rebuilt by eye. At W1j's powers the preflight was
    NO-GO on balance alone (1.769×); as registered, nothing was re-tuned.
  * **W1m: no session** (`prereg-W1m`): not TUNED in six steps, 1.52–2.22×. Mohamed: "use the same power rules as session 1 and 2
    registered".
    * Each session starts at W1j's powers (600 / auto / 1100) under W1k's 1.5× preflight.
    * Only a balance NO-GO re-tunes, by W1i's rule on W1j's 1 dB grid (`dsss_w1m.py --step`).
    * Driver: `scratchpad/run_w1m_series.sh`; a STOP_W1M file ends it after the running session.
    * pi-A stays the strongest at every power down to the 4 dBm floor; pi-B is the weakest at
      full power; the Pi 3 flips between 8 and 9 dBm. **The lever left is the layout (Mohamed).**
    * `prereg-W1l`/`-W1m`/`-W1n` are held in `NOT_YET_IN_THE_THESIS` until written into the thesis.
  * ✅ **W1n** (`prereg-W1n`): W1j's layout re-measured with a tape (Mohamed), W1m's rules.
    * **s2 VALID, all six held: ratio 3.297 against the model's 3.304 (−0.2 %)**, crossings
      31.11 / 9.43, at pi-A 5 dBm, the Pi 3 11 dBm. ⚠️ V5 passed at 1.495×, by 0.005×.
    * s1 VOID on V5 (1.643×). ⚠️ Its ratio 3.286 is never to be quoted as measured.
    * s3 ended in tuning on check 7: the Pi 3 at 10 dBm reached node 4 at only 76.7 %.
    * **Valid hardware ratios (W1j, W1k, W1n-s2): mean 3.283, SD 0.013, range 3.272–3.297.**
      **Written into the paper, thesis and deck** (Mohamed, "Deck, paper and thesis"): three sessions,
      Table 9 / 9.5 gain a row, the abstract gives 3.27–3.30, the void session is stated in the
      paper and thesis (in the deck only in the notes); crossings 3–6 % above the model.
  * **W1o registered** (`prereg-W1o`): W1n's series with tuning floors (pi-A ≥ 500, the Pi 3 ≥ 1100
    mBm); a STOP at the floors ends it. ⚠️ **Not started: Blue 2 off the LAN after a power cut at
    about 13:39** (the PC restarted too, so /tmp was wiped). The hardware tools were rebuilt from
    the transcript into `~/.authbc_hw_tools/` (never commit them).
- **2026-11-07, late — the seminar deck rebuilt as one story; the two capacity models' prior
  work found.**
  * **Bazzi et al., IEEE PIMRC 2016** posed the airtime law's question first: the highest beacon
    rate at a collision target, solved numerically, with the same busy-and-same-slot loss. It is
    now **cited in paper §3.5 and in thesis ch. 2 and ch. 8** (F9/F65 a third time; the pages
    are unchanged).
  * **Official counterparts, used on the slides only:**
    * the IEEE 802.11 airtime link metric;
    * ETSI TS 102 687's channel busy ratio, which budgets airtime (CBR target 0.68). No
      numerical equivalence is claimed.
  * **Kumar et al. 2019** (the equivalent-load method of the hardware) is **now cited** in
    paper §3.5 and thesis ch. 9 (on "Continue", 2026-11-07). The paper is still 42 pp; the
    thesis is 159 pp.
  * **Hassan et al. 2011** was not obtained, so it is not cited.
  * **The deck:** `docs/seminar_final_2026-11.pptx`, 54 slides, git-excluded.
- **2026-11-07 — W3a written in; the novelty framed against the prior art.**
  * **Read:** IACR ePrint 2022/133 (Cominetti et al., V2X message chaining; CC BY, held in `docs/literature/`). Every message keeps its signature and adds 16–48 B: the verifier's-work axis.
  * **The paper and thesis now state what is known and what is added.** The larger step of the capacity gain, sharing the frame (2.2×), is 802.11n aggregation's principle and is applied at relays by Rotta & Mykytyn. One signature per frame adds 1.6×.
  * **Positioning table** `tab:position` in both documents.
  * **W3a in the paper** (§3.2 "Loss on Air", Limitations "Loss Models") **and the thesis** (`sec:loss-air`, appendix B row 13). Macros come from `on_air()`.
  * ⚠️ **Two reported W3a figures corrected** (addendum below the outcome): bursts at the higher powers 1.01–1.38, not 1.01–1.15; the trace nearest 5 % 4.70 %, not 4.71 % (rounded twice). The score is unchanged.
  * **The paper grew 40 → 42 pp** (41.4 of content). **Mohamed, 2026-11-07: keep 42 pp until the journal is chosen (I1)**; its limit decides what to cut.
- **2026-11-03 — G27 done (F114, F115; `predictions/G27.md`, registered `5ec2eda`).** Five rules for how the radio sends its own queued frames, each set from the single sender's spacing: **no rule fits** both the saturated runs and F73's 36 windows, so F76's reading ("the shortfall is the radio's own-queue handling") is withdrawn; the paper's "cause not established" stands. Found first: **the frozen contention model let a station collide with itself** — no capacity moves, F73's model column was 1–2 % high (F114); the corrected loop is `src/authbc/sim/dcf_own_queue.py`. A stray tag `prereg-G27`, pushed by mistake at `f06b55a`, was deleted with Mohamed's approval (Q10); the registration has no tag. Open for Mohamed: Q8 (thesis sentence), Q9 (paper ratios).
- ⚠️ **`make all` green on this machine is NOT the claim — CI green is** (2026-10-08: the gate passed here and failed on a clean install over an undeclared package). **Before every push run the WHOLE of `make all VENV=<a venv built from pip install -e '.[dev]' alone>`** — never a hand-picked subset of tests (the fix for that failure broke the build again exactly that way: a figure was regenerated and its copy in `thesis/` was not) — and do not say green until CI on the pushed commit has finished. Guards: `tests/test_declared_dependencies.py`, and no figure may embed a library version.
- ⚠️ **TWO COPIES OF THIS FILE EXIST.** Sessions that start in `~/authbc_package` auto-load `~/authbc_package/CLAUDE.md`, which is an OLD copy. **This file, in the repository, is the status board.** A stale count read from the other one was "corrected" into the thesis on 2026-10-06 and had to be reverted.
- **Green:** 3748 fast + **45** frozen-gate tests (**3793**, 2026-12-31, branch `claude/project-thread-fo4kdi`), `ruff` clean, **`mypy` clean (0 / 74 files)**, paper builds (**40 pp** + **22 pp** supplement in the Springer Nature layout, 0 overfull; the cloud build uses the unmodified December 2024 class and style, which rebuild `8335e85c` at its 37 + 22 pp; **58 refs**, 0 undefined, abstract **172 w** by the board's counter), methods paper 4 pp, thesis **179 pp** (77 refs, 0 overfull, 2 markers left — both Mohamed's). `make all` parts run separately: lint, typecheck, `make test` (21 min) and `make verify-frozen` (16 min, alone, 8 GB cap).
- **METHODOLOGY (Mohamed):** this is an optimization problem — *state everything, choose what to stick with, state the trade-offs for every decision*. **`docs/DECISIONS.md` is required reading before quoting any number.**
- **LICENSE = all rights reserved** (© 2026 Mohamed A. Farouk). Vendored NS-3 + `signetlabdei/lorawan` stay GPLv2, **not** redistributed.

### ⚠️⚠️ OCTOBER 2026 — THE DESIGN WAS BUILT, AND THREE HEADLINE RESULTS CHANGED. READ THIS FIRST

**Mohamed's supervisor reviewed the paper. Every statement of the review held; behind several of
them was one cause it did not name: the headline design was a SUM OF SIZES and had never existed
as a frame** (a record size from one module, a header measured on frames of another encoding, a
signature length). Findings **F45–F71**; method and wrong turns in the top entry of
`docs/LOGBOOK.md`; decisions **R1–R18** in `docs/DECISIONS.md`; what is open in
`docs/OPEN_ITEMS.md` §G.

**What exists now that did not:** a second frame format (`placement/wire_v2.py`, "lean") with a
sender and a receiver (`session_v2.py`); one definition of a frame (`models/frame.py`) held equal
to emitted frames by a test; nine experiments on it (E9–E17, `make exp-frames`); a direct ns-3
capacity search (`make sim-ns3-nmax`); **and no typed results** — `analysis/paper_numbers.py`
writes every number the paper prints into `paper/numbers.tex` and stops if an artifact no longer
supports a sentence. ⚠️ The first format (`wire.py`) and every pre-October artifact are untouched
and bit-identical (D6).

**What it cost — everything below this section that contradicts these is SUPERSEDED:**

| below, you will read | what is true |
|---|---|
| total bytes **−58.68 %**, 72.0 B/record | that design verifies **0.881** of its records at p = 0.05, not 0.95 (F46: a delta-coded frame needs its predecessor). With a keyframe in every frame: **74.96 B (−56.98 %)** first format, **43.25 B (−70.33 %)** lean format |
| "**three** of seven" (or "four") EU868 rates excluded; F44; `wire_profile.py` | **F44 is WITHDRAWN** and the file deleted. **Eight of twelve** EU863-870 data rates cannot carry one self-contained, chained, signed frame — five by the signature alone, three by header + link + signature (F47). Four stated conditions |
| capacities 31→100, 88→213, ratios "1.9–3.2×" from the ceiling **U = 2.435** | **the ceiling is not N-invariant (F50; a pre-registered ±10 % prediction FAILED).** Capacities are simulated per configuration, 30 seeds, bootstrap interval — quote them from `results/raw/design_ladder.csv`, never from the ceiling |
| "ratios are protected by construction" | **withdrawn** — the ceiling's error depends on the frame and does not cancel |
| "Bor et al." | **Haxhibeqiri, Van den Abeele, Moerman & Hoebeke** (F49). Renamed everywhere |

### ⚠️⚠️ 2026-10-09, night — FOUR WEAK POINTS OF THE REVIEW WORKED (F84, F85)

- **Nodes spread out + capture (F85):** baseline / design capacity **39.6 / 140.4** nodes in a
  15 m disc and **39.4 / 139.3** at 100 m, against 35.3 / 124.6 with equal power. Four
  predictions registered first (`db0bca1`), ALL HELD, model within 0.5 %. **The published
  equal-power capacities are conservative by about an eighth; the ratio stays 3.5.**
  ⚠️ **Hidden stations are NOT tested — G35, the weak point that remains.** Never write that
  the capacities were validated for a realistic channel.
- **The Pi's four cores, measured (F84, `eb2751b`):** 56 / 106 / 150 / 187 nodes with 1–4
  receiver processes; scaling 1.90 / 2.70 / 3.36 (**the last two FAILED their registered
  ranges**). ⚠️ **124 nodes need THREE cores, not 2.2** — "2.2" survives only in the thesis as
  what the arithmetic gave. One core in a loop serves **56**, the frame-time figure is 57.
- **Abstract:** "batching gains nothing unless record rate times deadline exceeds two".
  New figure `fig_capacity_vs_deadline.png`.
- **The paper's introduction leads with the capacity rule**; abstract and section order still
  lead with the exclusion (the supervisor's request, held by tests) — **G36, Mohamed's**.
- Appendix B: **twenty-two** registrations, **eight** failed in whole or in part.

### ⚠️⚠️ 2026-10-09, afternoon — THE PAPER REVIEWED AS A SUPERVISOR WOULD (F80), and Mohamed's five decisions on it CARRIED OUT (F81, F82)

- **F80, the review:** seven places where the paper contradicted its own results, fixed; ten
  informal phrases removed; five paragraphs rewritten. Verdict given in session: sound within
  its stated scope; novelty is the accounting and the capacity rule, not batching.
- ⚠️ **THE RECEIVER NOW KEEPS FRAMES (F81, G28 closed).** Until that day it kept records and no
  signature, so "transferable evidence" was not implemented. `LeanReceiver.frame_of`,
  `.evidence`; a third party runs `session_v2.verified_records` / `proves_equivocation` with
  the public key only. **Never write that a record alone is evidence: it is, with its frame.**
  TDD found a second defect: an equivocation behind a duplicate first record was refused as a
  replay.
- **Receiver re-timed on pi-B against a control, expectation committed first (`61a4b4f`):**
  **1.43 ms** per four-record frame (was 1.41), +10 µs = 0.7 %; **57 nodes per core stands, by
  0.18 %**. ⚠️ `tests/test_bench_session_hw.py` holds the SHA-256 of `session_v2.py`,
  `store.py`, `wire_v2.py` as timed: **edit one and the receive time must be re-measured on the
  board.** Sender times stay the morning's (the energy runs were registered against them).
- ⚠️ **Exclusion: say "eight: five cannot hold the signature in any format, three more cannot
  hold our frame".** Macros `exclSigCount`, `exclFmtCount`, `exRoomAfterCrypto` (19 B). Scope
  has FIVE conditions (G29 closed).
- ⚠️ **Certificates: two columns now.** Per 5 frames 184.57 / 52.95 B per record; **per 500 ms
  159.93 / 51.41**. The per-frame one favours the design and the text says so (G30 closed).
- **The scheme sentence is out of the paper's abstract** (G32 closed).
- ⚠️ **F80's "8.1 % closed form" was already in the repo, better: 5.5 %** (docs/02 §6g, F5,
  tested). I had read the paper and not the registration (G33 rewritten).
- **Batches of 2, 3 and 8 records simulated (F82, G31 closed), six predictions registered first
  (`64322fc`), ALL SIX HELD:** crossings **66.7 / 96.5 / 222.3** nodes; ≤ 1.6 % from the airtime
  line, ≤ 0.8 % from the access-rule model. ⚠️ The deadlines 60 / 80 / 180 ms are NOT operating
  points of this work: only the channel was evaluated at them. Appendix B now lists **twenty**
  registrations (seven failed in whole or in part, unchanged).
- **Four sources read and cited (F83, G34 closed):** frame aggregation (Skordoulis 2008 —
  802.11n aggregates **exclude broadcast**, which is why batching at the application is not
  redundant; ⚠️ the fixed-cost argument is prior art, do not claim it), erasure-coded stream
  authentication (Pannetrat & Molva 2003), ADS-B (Strohmeier 2015), age of information (Yates
  2021). ⚠️ **The freshness bound D(b) IS the peak age of information** when no frame is lost
  — an observation from the survey's definition, not a result of ours.
- **The no-fit closed form is quoted in the paper (F83, G33 closed):** 5.5 % (mean 2.3 %),
  generated. **Nothing from the review of F80 is open.** Not held (closed access): Kaul 2012,
  Park 2003 (SAIDA).
- ⚠️ **The paper is 11 pages since F83** (it had been held at 10). No page count is fixed: the
  venue is a journal and the class changes then.

### ⚠️⚠️ 2026-10-09, night — THE BOARDS WERE ON: contention measured on two radios, and an August figure WITHDRAWN (F72–F79)

- **Two saturated radios lose 12.4 % of frames on air; the standard's rule gives 11.8 %
  (F76, registered `9a85afa`, HELD).** First hardware measurement of the contention mechanism.
  ⚠️ *(F115, 2026-11-03: it does not isolate the contention. Every saturated station holds a
  queue, and no tested own-queue rule that gives the single sender's spacing fits it with frame
  burst on. The cause of F73's shortfall is not established.)*
  ⚠️ Two stations, saturated: it is **not** a capacity. Say "within 6 %", not 5.
- **Below saturation the registered prediction (`456a4e7`) held at two loads and FAILED at the
  third (F73):** 0.29 / 0.51 / **0.64 %** against 0.29 / 0.64 / 1.40 %. Pooled over three
  sessions (36 windows): 0.33 / 0.50 / 0.78 % = **1.13 / 0.79 / 0.56** times the model.
  ⚠️ **Never quote the registered run alone** — window-to-window scatter is 0.20 pp at the top
  load, where independent pairs would give 0.13.
- ⚠️ **WITHDRAWN (F74): "airtime 1.995 ms against 1.99 ms predicted, 0.36 %".** Two errors that
  cancelled: the sender's own rate (counts queued frames) and a prediction without the frame's
  headers. On air: **2.019 ms**; the standard: **2.078 ms**. **Fourth mechanism of a plausible
  wrong number: two errors of opposite sign.** Read a rate at the RECEIVER
  (`analysis/frame_spacing_hw.py`); derive a predicted value a second way.
- ⚠️ **Frame burst (F75): do NOT say it explains anything about loss.** The Linux driver turns
  the chip's frame-burst mode on (kernel `a3bdc6d`); off, one sender's spacing moves 2.019 →
  2.050 ms. All four registered predictions (`06f1bfa`) failed, two at the top load only, and **the registered
  repeat is what stopped a false claim** (0.64 % on, 0.84 % off, then 0.86 % on again).
- ⚠️ **A two-board test below saturation mixes contention with how a radio sends its OWN
  queue** — each board must send often to fill the medium. The capacities are reached with one
  frame per station. Three to five boards, each sending rarely, is the test that matters (G4).
- **Lean codec on the Pi 4 (F77):** sender **0.87 ms**, receiver **1.41 ms** per four-record
  frame = 5.4 × its verification. **One core of the prototype serves 57 nodes, not 296; 124
  nodes need 2.2 cores.** "The channel binds first" is true of a compiled receiver only.
  Ed25519 batch of 64: **0.46** of the cost per signature (G19 closed).
- ⚠️ **pi-A WAS RE-INSTALLED (Debian 13, Python 3.13, `sudo` with password, hostname `pi-a`).**
  July's reference software is now only on **pi-B** (`authbc-pi4b`, 192.168.1.20), which logs an
  under-voltage at every boot — judge a run there by the kernel log and by the signature
  timings, not by `get_throttled`. **The energy rig is not whole: the sync wire is on neither
  board** (G26). No energy was measured; do not try another way without Mohamed.
- **Five papers Mohamed downloaded were read (F72)**; Ma, Chen & Refai 2009 is credited for the
  tie mechanism; Kurkowski 2005 is cited directly. **Bianchi et al., INFOCOM 2007** (commercial
  cards do not keep the standard's backoff) is the prior work for F74–F75 — found by searching
  after the anomaly and before writing.
- ⚠️ **HARDWARE AUDIT, same day (F78) — read before any energy work.**
  * **July's energy figures reproduce row for row from their raw captures**
    (`tests/test_energy_reduction.py`; before that day NO test ran the energy scripts).
  * **`hw/rig_check.py` must print PASSED before any energy figure** (`hw/RIG.md` §8 item 7;
    board side `hw/rig_selftest.py`). It was written after a loose ground made pi-B's voltage
    reading move 0.29 V with the sync line — invisible in an energy run. It then refused the
    rig three more times: **the sensor-1 branch has 0.47 Ω and browns a board out at four
    cores (1.17 A → 4.73 V → throttled in 40 ms); sensor 2's has 0.18 Ω and holds.** July's
    captures were made on branch 1 and loaded one core only. Do not measure on a failing rig;
    relaxing the rule is Mohamed's decision, not the agent's (G26).
  * **Since the swap of 2026-10-09 the rig PASSES: pi-B = device under test = meter CHANNEL 2**
    (pi-A is on channel 1; in July pi-A was the device, on channel 1). Channel ↔ board is
    wiring, not software: the check identifies the board by loading it. Reduce with
    `--channel 2`.
  * ⚠️ **The energy table's "model" uses a power that is the median of the same metered runs.**
    The table tests the composition of TIMES, not power. Never write "separately measured
    powers".
  * **The lean sender IS metered since that morning (F79), on the passing rig, four registered
    ranges held: 155.4 µJ/record with four records to a frame, 273.1 with one (−43 %);
    control (July's baseline row on this rig) 116.2 vs July's 118.8; JSON row 120.9, ten of ten
    repetitions.** ⚠️ **The lean sender costs 2.7× the first format's energy per record**
    (155 vs 58) — say so whenever energy is quoted. ⚠️ Do not log in to the board while a run is
    being metered: my logins raised one repetition of the control by 4 %.
  * `manifest_d1_reduced.json` had hand-entered metadata, two values wrong (Python 3.11.2, a
    local time labelled UTC); corrected with a note in the file; no measured value changed.
  * Window validity now also counts the kernel's under-voltage events (`energy_loop.py`).
- Kit: `hw/channel/frameburst.sh`; a last argument `keep|0|1` on both session scripts;
  `analysis/contention_hw.py --reduce N … --tag X | --saturated N …`;
  `results/hw/channel/CONTENTION_RESULTS.md` is the record of the eight sessions.

### ⚠️ 2026-10-09 — "solve all the issues": what closed, and what needs a browser or the boards (F68–F71)

- **Contention on radios was registered here (F70) and RUN the same night — see the section
  above (F73–F76).** Registration `456a4e7`,
  `predictions/CONTENTION_HW_EXPECTATIONS.md`; kit in `hw/channel/` (`run_adhoc_contention.sh` — use `probe` first); `analysis/contention_hw.py --predict|--ns3-check|--commands|--reduce`.
  **If the boards answer `ssh pi@<addr>`, the agent can run it** — two Pi 4 suffice for the sharp
  case (no third radio, so no capture). Predicted loss with two boards: 0.29 / 0.64 / 1.40 %.
  ⚠️ The event model is **9–18 % above ns-3 at N = 2** (agrees within 5 % at 3–5): a bias at the
  smallest network, inside the registered band.
- ⚠️ **"n messages cost n times one" was true of one link only (F68).** Aggregate-signature
  schemes: each signer still sends its own full message (583–859 B), but the *aggregator*
  forwards a compact aggregate (Wang et al.: 388 B single, 784 B for a hundred). Say which link.
  Batching = placement B (own records); aggregation = placement C (an intermediary).
- **Superseded figures and the old envelope table are in thesis Appendix C**, not in the results
  chapters. `sec:envelope-history`, `tab:envelope`, `fig:e5`, `fig:lorachain` live there.
- **`one_period_ms(fps)`** in the ns-3 driver: 1000/fps can exceed the scenario's one-period
  guard by one ulp (116 frames/s aborted, F69). Never pass 1000/fps directly.
- **Sources:** 54 in the thesis, 38 in the paper; 14 held locally. ⚠️ Publishers (Springer,
  Hindawi/Wiley, SAGE) and CORE refuse scripted download even of CC BY papers — **do not work
  round it**; list the DOI for Mohamed (G23, G24). A long source read in part is recorded as
  such in `docs/literature/README.md`.
- ⚠️ **To split a working tree into two commits, do not edit a file after `git stash
  --keep-index`** — it conflicted on pop (three count lines; resolved, verified identical).

### ⚠️ 2026-10-08, later — the built paper and thesis audited whole (F63–F67). READ BEFORE EDITING EITHER

Mohamed asked that both be "strong and complete". Both were read from the built PDFs, end to end.
- **No result moved.** The paper had twelve defects of presentation (F63): four references with
  no identifier, a table whose total and margin did not add up, "124 neighbours" for 124 *nodes*,
  the generator's 50 ms spacing unexplained against a 20 ms operating point (now a test).
- ⚠️ **N counts NODES.** A neighbourhood of N nodes; each hears N−1. Never write "N neighbours".
- ⚠️ **The thesis held typed statements that were wrong or stale (F64):** T2a's boundary is
  **232.0 B** (not 232.7 — that was H_f = 40) and 22.3 B at M = 242; batching needs
  **Λ > 2/D_max**; ch. 12 contradicted ch. 7 in four places. **A corrected chapter does not
  correct the chapters that summarise it** — after any change to ch. 7–10, re-read ch. 1, 11, 12.
- ⚠️ **The derivation of F58 had prior work and no search had been made (F65)** — Cao et al.,
  arXiv:2102.07023: the *tie* mechanism for periodic 802.11p broadcast. Credited in paper and
  thesis; ours adds the detection window, the ns-3 comparison and registered predictions.
  **Search BEFORE deriving. This was F9 a second time.**
- **Energy (F66):** ratios and the meter-vs-model gap are sound; the sensor was **never
  calibrated against a reference load**, so absolute µJ values carry its unmeasured gain error.
  Step 0 of `hw/BENCH_SESSION.md`.
- **Thesis (F67): 117 pp, no red status boxes, no layout warnings.** Added: module figure, one
  frame byte by byte (`analysis/worked_frame.py`), receiver outcomes, generator, energy rig and
  uncertainty, RQ3's numbers, mobility (§10.4.6), credibility literature, RQ answers, two
  appendices. **Appendix B lists thirteen registrations by commit hash** — ⚠️ **merge pull
  requests with a MERGE COMMIT, never squash** (G25); CI fetches full history for that test.
- **Still Mohamed's:** degree, department, declaration, AI statement, acknowledgements;
  affiliation and supervisor's name in the paper. **Still unread:** G23, G24.

### ⚠️ 2026-10-08 — every open point decided; what was done under those decisions (F58–F61)
Branch **`p10-followups`** (cut from `p9-supervisor-revision`). ⚠️ **Pull request #1
(`p9-supervisor-revision` → `main`) is open and is MOHAMED'S to merge after he has read it. Do
not merge it.** What a later session must know:
- **Why the capacities are what they are (F58).** A frame is lost in two ways: two backoff
  counters reach zero in the same slot, or a station sends inside the 4 µs in which it cannot
  yet sense another. `src/authbc/sim/dcf_unsaturated.py` simulates that rule and nothing else —
  no fitted constant, no ns-3 code — and reproduces **all 18 simulated crossings within 1.2 %**
  (`results/raw/dcf_model_vs_ns3.csv`). The airtime line's slope 0.071 is ρ/(W(1−ρ)) at the
  *mean* occupancy of the crossings. ⚠️ **That agreement is a comparison, not a prediction** —
  the model was completed beside one of those cells. **The predictions came after, and held
  (F62, follow-up F5):** six crossings registered before any run — window doubled, 2 % and
  10 % loss, baseline and design — all inside the ±3 % band, **worst 1.73 %** (1,080
  ns-3 runs). Doubling the contention window buys **11–12 %** capacity (35.3→39.2, 124.6→139.6),
  not a doubling: stations that count down for longer wait together more often.
- ⚠️ **The receiver-CPU figures (296 / 77 / 10) charge CRYPTOGRAPHY ONLY (F59).** The Python
  prototype's decoder costs several times the verification. "The channel binds first" is true
  of a compiled receiver, not of the prototype. **Measured 2026-10-09 (F77): the prototype
  serves 57 nodes per core.**
- **Records at 50 Hz (F60):** PX4 v1.17.0 in software-in-the-loop — every delta record 9 B; the
  design costs **42.47 B/record** (generator 43.25). Its 50 Hz stream holds **20.0 ms ± 0.37 ms**:
  nearer to strictly periodic senders than to the redrawn source. Two of that measurement's
  predictions did not hold as written and are recorded so.
- **The two traffic sources have the same mean delivery (F61):** the +0.003 of seeds 1–30 did
  not replicate on 1,260 fresh runs. ⚠️ **"Capacities read from the periodic source are 1–9 %
  lower" is WITHDRAWN** — the crossing rule is unbiased; that was one fluctuation.
- **The bench session** (`hw/BENCH_SESSION.md`): steps 1 and 5 were run on 2026-10-09; steps
  0, 2, 3 wait for the rig (G26), step 4 for the smaller boards. **Contention among three to
  five radios waits for one or two more 5 GHz stations** (`OPEN_ITEMS` G4).
- ⚠️ **On this machine the wall clock is stepped back under load** — a timing statistic was
  lost to it. Stamp with a monotonic clock. ⚠️ **`pkill -f X` kills its own shell if X appears
  anywhere in the command line**, bracket trick or not.
- PX4 lives OUTSIDE the repository at `~/projects/px4/` (source tree, build, its own Python
  environment). Nothing of it is committed; the flight's raw files are, in
  `results/raw/px4_sitl/quadx/`.

### ⚠️ SECOND PASS 2026-10-07 — the revision was audited again, against the built PDF (F55–F57)
Mohamed asked for a re-audit against the review. **Eleven places in the paper said less than the
response claimed, and the thesis still carried the review's own example of an over-claim in four
places** ("no choice of existing cryptography helps"). All fixed, each with a test. What a later
session must know:
- ⚠️ **AUDIT THE DELIVERABLE, NOT THE DESCRIPTION OF IT.** Look each "done" up in the built PDF.
  And re-read the thesis whole — a claim the paper lost was still standing in a chapter.
- ⚠️ **Not every size is an emitted frame.** In the ladder, lean rows 5, 6 and 8 are; row 7 (no
  delta coding) and all four first-format rows are sums of measured parts and are marked †
  (`design_ladder.csv`, column `sized_from`). Never write "all lean sizes are emitted frames".
- **The curve** (`fig_bytes_vs_batch.png`, `analysis/figures_frames.py`): of the 31.71 B/record
  between the two designs at b = 4, **24 B is where the chain link sits**; the first format with
  one link per frame would be 50.96 B. A link in every record costs 54.32 B at twelve records.
- ⚠️ **The first format's "45 B record" is 13 B of telemetry + 32 B of chain link.** Signature
  and link are 96 of 109 B = **88 %**; φ = 58.7 % counted the link as data.
- **LoRa capacity was simulated at 218 B / six records / 0.165 rec/s** (the simulator's module
  carries 222 B at most), not at the 242 B / eight-record frame. Quote the pair together.
- **Stream-signing baselines are now simulated as frames** (follow-up F3, predictions committed
  first) — sizes from the schemes' definitions; ⚠️ for the three whose packets do not verify alone
  a simulated delivery is an *upper bound*.
- **New PDFs:** a CC BY one may be committed (Rajasekaran et al. 2022 was); a copyrighted one
  goes in `HELD_LOCALLY.csv`. MDPI article pages refuse scripts; the publisher's static server
  does not (`paper/SUBMISSION_CHECKLIST.md`).
- ⚠️ **Never send Mohamed's e-mail address to an outside service.** It went to one (Unpaywall)
  on 2026-10-07, by mistake; reported to him.

### The headline numbers, current (2026-10)
- **43.25 B/record** against 145.77 B for a signature on every record: **−70.33 %** (lean format, emitted frames). First format: 74.96 against 174.25, −56.98 %.
- **Capacity at V ≥ 0.95, ns-3 direct search, 30 seeds, bootstrap interval** (`design_ladder.csv`):

  | | per-record signing | design | ratio |
  |---|---|---|---|
  | adopted (50 rec/s, 100 ms), lean | 35 [35, 35] | **124** [124, 125] | 3.5× |
  | adopted, first format | 32 [32, 32] | 88 [88, 89] | 2.8× |
  | relaxed (20 rec/s, 250 ms), lean | 85 [85, 86] | 306 [306, 308] | 3.6× |
  | relaxed, first format | 78 [77, 78] | 219 [215, 221] | 2.8× |

  Ladder at the adopted point: first 32 → 56 → 76 → 88; lean 35 → 76 → 108 → 124. ⚠️ **The ratio depends on the FORMAT and hardly on the operating point** — quote it with the format; "1.9–3.2×" is dead. ⚠️ Never quote a capacity for a rung that was not simulated; the artifact leaves those cells empty on purpose.
- **A closed form that passed a held-out test (F54):** N_max ≈ 0.05 / (f·(a·T + c)), f = Λ/b frames/s, T = airtime + DIFS, **a = 0.0710, c = 8 µs**. Seven configurations it was not fitted to, predicted before they were simulated, all within **3.4 %** (tolerance 6 %). ⚠️ **A fit, with a narrow domain** — 5 % loss level only, 802.11a 6 Mb/s, 5–50 frames/s, ns-3; residuals ordered by frame rate. **Never quote it as a capacity; quote the simulated value.**
- **Exclusion: eight of twelve** EU863-870 data rates, with its four conditions. ⚠️ Never without the conditions; never "no cryptography helps" (a 48 B signature fits 51 B; a 13 B tag fits 115 B).
- **Receiver CPU:** one Pi 4 core verifies **296** neighbours (Ed25519, one signature per frame), **77** (a signature per record), **10** (BLS).
- ⚠️ **At equal BIT error rate the design is BELOW its V target at the 5 % point (0.943)** — a batch is a longer frame. Stated in the paper; every comparison is at equal *frame* loss.
- **Real telemetry (12 public PX4 logs):** delta 11.06 B vs the generator's 10.83 at 0.2 s. ⚠️ Logs are 5 Hz; nothing is tested at 50 Hz.
- **The one-line message:** *batching and header design decide what can run; among standard 64 B elliptic-curve signatures the scheme does not change it.* ⚠️ Not "no signature scheme changes that".

### ⚠️ THE PATTERN of October — three classes seeds, audits and tests could not catch
- **C7 — a composite that was never built.** Each part was right, so re-deriving any number reproduced it. **What composes facts is building the thing they describe and making it run.**
- **C8 — a simulated source more regular than any real one.** Strictly periodic senders freeze their phases; ns-3 raises carrier sense only after a 4 µs preamble-detection period. In the worst run 4 of 29 nodes deliver nothing and 22 lose nothing. **All capacities use a send time redrawn each period** (`nmax_source: period`). ⚠️ The two sources differ by **+0.003** in mean delivery (≈ 2 standard errors) — inside the registered tolerance, not zero, not explained (G6).
- **C9 — a source taken on trust.** A wrong author list for two months; a survey quoted in the methods paper that was never held. `make verify-citations` now compares every entry with its registry record.
- ⚠️ **AN EXPLANATION IS A CLAIM.** On 2026-10-06 I explained a result away ("the seeds share phase draws across cells") from reading code, committed it, and it was false — one correlation on data already on disk refuted it. Check explanations like numbers.
- ⚠️ **A `pgrep -f pattern` WAITER MUST NOT MATCH ITSELF** — use `'[p]attern'`. One sat four hours after the campaign it was watching had finished (docs/06 §10).
- ⚠️ **CHECK THE PLAN AGAINST THE DELIVERABLE, ROW BY ROW.** The first rewrite of the paper silently departed from the approved plan (a new title; the exclusion after the 802.11 results) and left two approved items undone. No test could see that.

### Decisions of the revision — ALL TAKEN by Mohamed on 2026-10-08 (do not re-open without new evidence)
The table is in `docs/DECISIONS.md` ("Decided by Mohamed, 2026-10-08"). In one line each: **one
chain link per frame on both arms — confirmed** · the name's wording and the paper's title —
**kept** · **single author**, the supervisor thanked (⚠️ name, affiliation, ORCID and funding
statement still to come from him) · **venue: a networking journal without page charges, after
the contention experiment** · the analysis of the review **stays private** (`~/authbc_package/docs/`)
· the response goes to the supervisor **after the bench session** · the revision reaches `main`
by **pull request, merged only after he has read it** · the methods paper keeps "Nine Ways…" and
waits · contention on radios: **find one or two more radios first** (G4) · **one bench session**
for G9, G11, G15, G19 · **no** real LoRa link · **PX4 software-in-the-loop** for 50 Hz records
and stream timing · **fresh seeds and a derivation** for the two simulator questions · stream
baselines and implicit certificates left as stated · thesis next: **chapter 2**.

**DECIDED by Mohamed 2026-10-07 — new PDFs are not published.** Eleven of the twelve sources added in October were stripped from the branch before its first push; the unpublished commits from `e9d9e44` on were rewritten for that (dates preserved; the four pre-registration commits before it kept their hashes). ⚠️ **A new source goes in `HELD_LOCALLY.csv` and `.gitignore`, not in a commit, unless its licence allows redistribution.** A local branch `p9-backup-before-strip` still holds the old commits — **never push it.**

### Hardware 802.11 channel validation — DONE 2026-08-05 (F35), the 802.11 arm is no longer simulation-only
- Two-Pi ad-hoc IBSS, **5 GHz ch 36**: broadcast **link loss p = 2.3 × 10⁻⁴** (99.9773 % pooled, 8 windows, σ = 0.024 pp, 0 duplicates) and ~~airtime 1.995 ms/frame vs 1.99 ms predicted~~ — ⚠️ **WITHDRAWN 2026-10-09 (F74): two errors that cancelled; on air it is 2.019 ms and the standard gives 2.078 ms.**
- ⚠️ **One transmitter ⇒ zero contention.** Two radios contending were measured on 2026-10-09 (section near the top).
- ⚠️ **Use 5 GHz, never 2.4 GHz.** A first 2.4 GHz sweep gave a tidy 97.45 % that was **saturation at the 802.11b 1 Mb/s broadcast basic rate**, not channel loss. Caught by the pre-stated prediction plus a load sweep; kept labelled as `adhoc_sweep_2g4.csv`.
- ⚠️ `eth0` still has **no carrier** on either Pi — every session severs its own SSH path and relies on the deadman + reboot timer. **Never put a deadman marker in `/tmp`** (systemd `PrivateTmp`). Plugging in ethernet removes the whole risk class.

### Mobility (E20) — ANSWERED 2026-08-05 (F36 + F37): measured, and the effect is null
- Survey pilot in `docs/DEFERRED_PLANS.md`; scenario `ns3/authbc-lora-capacity-mobile.cc` (separate new file), driver `ns3/run_lora_mobility.py`, artifact `results/raw/lora_mobility.csv` (140 runs).
- **ANSWERED (F37): mobility does NOT change the LoRa capacity result.** 30 seeds under **goursaud** (capture, the physical model): Gauss-Markov 5 m/s **−0.24 pp**, G-M 20 m/s **−0.03 pp**, RWP 20 m/s **+0.36 pp** vs static — every arm within **0.06 σ**, |t| ≤ 0.22, at 816–967 m mean displacement. Under **aloha** all four arms are **byte-identical** (mobility structurally cannot act). **Same conclusion under both matrices, which is what makes it robust.** So C3's static assumption is **tested**, not merely excused.
- **Both Law-8 questions are now settled empirically, not by preference:** we ran *both* matrices (conclusion identical), and *both* mobility models — **Gauss-Markov and RWP are statistically indistinguishable** (0.06 σ apart), so the "not Random Waypoint" argument in `MOBILITY_PLAN.md` §M1 carries no weight in this result.
- ⚠️ **Per-frame Doppler is still unmodelled** (~50 coherence intervals inside one 364 ms LoRa frame). The null result means "mobility does not change *collision-limited capacity*", NOT "mobility is harmless to a LoRa link".
- ⚠️ **The confound that nearly produced a false 5-point mobility penalty:** ns-3 assigns RNG streams by creation order, so installing a mobility model shifts every sender's stream. Fixed by pinning sender streams per node id. `ns3/run_lora_mobility.py --verify` asserts **two** properties before any sweep: `--pinStreams=false --speed=0` reproduces the frozen scenario bit-identically, and pinned `aloha` arms are all equal.

### ⚠️ Scientific-implementation audit 2026-08-05 — read `docs/audits/AUDIT_HISTORY.md`
- ⚠️ **S3 — `N_max` was certified on a MEAN, not a distribution.** At the certified N=3, **9 of 30 seeds fail** V≥0.95. Correct reporting: **N_max = 3, 95 % CI [2, 3]** (knife edge). Under a **per-realisation** reading (≥95 % of runs meet V) it is **1**. ⚠️ **Which criterion the paper quotes is Mohamed's decision** — both are emitted (`lora_capacity_ci.csv`).
- ⚠️ **S7 — `make sim-ns3-delay` did not reproduce `ns3_delay.csv`** (defaults stopped at U=1.34 vs the artifact's 6.69). Fixed. ⚠️ **U ≈ 2.435 is an INTERPOLATION** between measured U=2.23 and U=3.34 — label it as such.
- **S4** delay driver now emits min/max/σ (it was means-only, against the project's own post-F30 standard). **O5** `channel_utilisation` no longer returns 0.0 at N=1 — and ⚠️ **a unit test had asserted that defect**.
- **S5 checked CLEAN:** F25/E9/A2 are **not** RNG-confounded (`sent` invariant). Guarded by `make verify-rng-isolation`.
- **DECISION (Mohamed, 2026-08-06): report BOTH criteria, headline the mean.** Paper table now has three N_max columns (U<1 / V≥0.95 mean / V≥0.95 per-run) and a paragraph explaining why. **The co-design ratio survives either reading** — every combination lies in 1.9×–3.3×.
- ⚠️ **CORRECTED stale numbers:** the paper's `tab:envelope` V≥0.95 column still held the pre-F30 crossing — **233/116, now 213/100** — while the prose already said 213/100. Two ratios were stale too: **3.31→3.23** and **2.24→2.42**. The four combinations are now **1.94× / 2.42× / 3.22× / 3.23×**; quote the range **1.9–3.2×**.
- **Drift is now impossible:** `tests/test_paper_matches_artifacts.py` parses the LaTeX table and compares every cell to `capacity_envelope.csv`.
- **O2 CLOSED — `p` is not load-bearing.** The optimizer picks `delta/ed25519/B, b=4` at *every* feasible p (2.3e-4 → 0.05). ⚠️ But feasibility needs **p ≤ ε identically**, so p=ε=0.05 has **zero model margin**; hardware (F35) puts the real link ~200× inside it.
- **O4 CLOSED — the unicast small-frame bias is the anomalous slot.** Predicted bound −3.32 % (72 B) → **−0.44 % (1400 B)** against measured −2.60 % → **−0.40 %**: right sign, bounded everywhere, and the 1/T_s scaling matches over a 20× frame range. Broadcast is unaffected (±0.21 % at 72 B), so the headline is untouched.
- ⚠️ **NEW S8 — no committed generator for `lora_phase_artifact_*.csv`.** The 300 runs behind Direction C cannot be regenerated. Also fixed: `analyse_phase_artifact.py` had a **hardcoded agent-scratchpad path**.
- **F38 — the last six 3-seed artifacts are gone.** All re-run at 30 seeds with jitter and dispersion. ⚠️ **A2's capture table is CORRECTED**: +3.3→**+2.7 pts** at N=8, 1.36×→**1.29×** at N=50. The ALOHA baseline at N=50 moved **0.2532→0.3755** (48 % relative) because those runs were frozen-phase as well as 3-seed. A2's conclusion survives; its numbers did not.
- **Confirmed, not moved:** E9's EU `N_max = 8` holds ⚠️ **but 95 % CI [5, 8]** — never quote it bare. F25's shadowing null holds and is now *structural*: under `aloha`, radius and shadowing act only through power, which cannot matter (F36) — `shadow500` and `repro` returned **byte-identical** bootstrap distributions. 802.11 geometry sensitivity moved ≤2.93 pp.
- ⚠️ **Three provenance defects fixed:** `config_hash` could not distinguish its own runs (shadow500/shadow1000/repro shared one hash); `sensitivity.py` recorded `ns3_version=3.41` while running **3.48**; its `--seeds` default was still 3.
- **S8 closed** — `make sim-lora-phase-artifact` regenerates Direction C's 300 runs. ⚠️ **NEW S9**: that artifact cites a pre-registration file `scratchpad/C1_EXPECTATIONS.md` **not in the repo**, so its pre-registration claim is unverifiable.
- ⚠️ **F39 — the four-axis "co-design" claim was OVERSTATED, now precise.** Factorial ablation: **placement×batching couple exactly** (benefit is `g_a(1−1/b)`, so **exactly zero at b=1** — A and B are byte-identical on a single-record frame), **encoding is perfectly separable** (every interaction exactly 0; `s` is additive so it *cannot* interact), scheme is byte-degenerate. The old "smaller payload increases the value of batching" line was a **ratio-scale artifact**: the absolute saving is **81.0 B for every encoding**. Abstract/intro/Related-Work corrected. ⚠️ Note `1−1/b` is the same term as the bare-75 % warning — the coupling and the flattering headline are the same algebra. **No number moved.**
- **F40 — S9 closed by WITHDRAWING a pre-registration claim**, not reconstructing it: writing an expectations file after the results are known would manufacture evidence. F32/F33 stand as ordinary analyses.
- **PQC projection** (`make exp-pqc`): ML-DSA **9.2×**, SPHINCS+ **28.1×** per record; batching cannot rescue it — freshness caps b at 5 and an ML-DSA signature **+ header (2464 B) exceeds the 1500 B MTU alone**. Projection only, prior art cited.
- **References 29 → 39 rendered.** ⚠️ Short of the 45–60 target **deliberately**: 39 is every held source that has been *read*. `arxiv2309.15340` is a **Chinese-language paper we cannot read**; `sensors2025_...` is still `TOREAD`. Padding would repeat the failure this audit removed.
- ⚠️ **IDEA/FRAMING audit 2026-08-07 — the first pass to question the premise, not the numbers.** Four framing defects, and the pattern is the same one that produced every earlier contradiction: **prose no test compares against anything.**
  - **I1** the paper disagreed with itself about its own best contribution — the abstract filed the payload-exclusion result under "applications of established results", the conclusion called it "the more durable contribution". **Promoted to first result**, because it is *arithmetic*: 64 B does not fit in 51 B, so unlike every performance number here (four of which this audit moved) **it cannot drift**.
  - **I2** the conclusion said "≈3× stable under either threshold" — the phrasing this file forbids, contradicting §Results in the same paper, and wrong (**3.22× vs 2.42×**). Fixed.
  - **I3** the abstract was **693 words** (IEEE Access ~250) and defensive: more words qualifying than claiming. Rewritten to **267**, ordered exclusion → feasibility → bytes. ⚠️ **The rewrite deleted an honesty disclosure** (the criterion's verifiability half is satisfied *by construction*) that lived only in the abstract — restored to §Results, expanded. Improving impact silently removed a self-criticism; caught only by checking.
  - **P1 CHECKED AND TRUE:** the pre-registration is real and third-party verifiable — criterion in `3354ec1` (2026-07-03), result in `a51486a` (2026-07-05). Unlike S9, this one survived scrutiny.
  - **P2** "all results are reproduced by an automated staleness gate" covered **16/41**. Four ungated artifacts were pure model computation — **gated rather than the sentence softened** (frozen suite 14 → 18). Every remaining ungated artifact now has a stated reason.
- **DIRECTION C IS RETIRED as a second paper (Mohamed, 2026-08-07)** — folded into the main paper as a methods contribution in §Reproducibility: the traffic model inflates CV **2–8×**, which is *why* every capacity figure is 30 seeds with a distribution. Protocol/harness/artifact kept for resumption.
- ⚠️ **DIRECTION C, 2026-08-07 (F42) — two self-corrections, both from pre-registering the protocol first.**
  - **The protocol was committed BEFORE any data** (`predictions/DIRECTION_C_SURVEY_PROTOCOL.md`, `eb3eda5`, data-free) — the F40 lesson applied. Harness `make survey-direction-c`; artifact `results/raw/direction_c_survey.csv` with every keyword hit adjudicated in writing.
  - ⚠️ **The phenomenon has PRIOR ART.** Durand & Booysen 2025 attribute their own bimodal delivery to nodes that "always transmit on a specific SF, time, and channel", giving "certain packet collisions being repeated for every transmission cycle". **Direction C did not discover the frozen-phase artifact.** What remains ours is the *quantification* (2–8× CV inflation) and the link to replication reporting. Any draft saying it is unobserved must be corrected.
  - ⚠️ **"9 of 9" was inflated and is RETRACTED.** Under the pre-registered inclusion criteria only **4** papers qualify (Haxhibeqiri et al. used **their own simulator, not ns-3**; Mehta is a **survey**; Bhatt is **802.11ah not LoRa**). Honest baseline: **4/4 report no replication.** The paper said "nine studies" for a few hours today; corrected.
  - ⚠️ **UNREADABLE (<2000 chars extracted) is EXCLUDED from the denominator** — scoring a scanned PDF as "reports nothing" would manufacture support for our own hypothesis. Zirak extracts 5 characters.
- **The taxonomy to check new numbers against:** C1 small-sample mean vs threshold · C2 unverified constant on the measurement path · C3 threshold applied to a mean not a distribution · C4 config change perturbing the random realisation · C5 claim wider than the experiment. **Only C1 is fixed by more seeds.**

### ⚠️ PAPER FRAMING CHANGED 2026-08-07 — feasibility boundary, not co-design optimization
- **Retitled** *"Feasibility Boundaries for Authenticated UAV Telemetry — An Exclusion Bound, a Capacity Envelope, and Hardware Validation"*. §Results opens with **three boundaries ordered by durability**: impossible (arithmetic, cannot move) → capacity-limited (1.9–3.2×) → runs (58.7 %, now the *mechanism*, not the headline).
- **Rationale:** as a co-design paper the work is mid-tier (the optimisation is closed-form; F39 found one real interaction). As a boundary paper the same evidence is stronger — **an impossibility cannot drift, and four performance numbers here did.** ⚠️ Do not revert without re-reading F39 and F42.
- **Second paper: `paper/methods.tex`** (`make paper-methods`, 2 pp) — the five-class defect taxonomy as a methodological note in the Kurkowski 2005 / SIGCOMM-CCR 2018 credibility lineage. Self-audit by design: 10 results moved, only 4 catchable by seeds, 2 protected by passing tests, 3 paper-vs-artifact contradictions.

### ⚠️ MATH AUDIT 2026-08-28 (F43, F44, M4) — read before quoting the exclusion

**Mohamed: "audit all the math deeply and compare it against the simulation."** Every published
number reproduced. **Nothing was a wrong number.** Every finding is a convention or a limit that
decides a headline and was never written down — defect class **C2**, the one class the post-F30
30-seed discipline cannot touch.

- ⚠️ **THE HEADLINE MOVED: "four of seven EU868 rates" is now THREE (F44).** Authorised knowing it
  might cost the claim. The frame header is 29 B of CBOR **text key names**; the same seven keys as
  integers cost 7 B, so **H_f 44 → 22 B**, DR3's budget goes 7 B → 29 B, and **DR3 becomes
  feasible**. docs/01 §2a always said the header was untuned; docs/02 T6 always depended on it;
  nobody composed them. **What survives is the strong half** — DR0–DR2 stay excluded at a
  *zero-byte header and a one-byte record* (64 B will not fit 51 B), and the boundary is now
  **constructive**: it names what would have to change. ⚠️ The wire format is **NOT** changed (D6);
  `placement/wire_profile.py` measures an alternative and a test fails if it leaks into the wire.
- ⚠️ **The pre-registered ≥40 % criterion could not have failed (F43c).** It reduces exactly to
  **1 − 1/b**, so the threshold is `b ≥ 2`, independent of encoding, scheme, placement, H_f and
  g_a; the V half is satisfied by construction (E17). **The ordering is genuine** and independently
  verified (`3354ec1` → `a51486a`, ~1.8 days). Keep the date; the abstract no longer implies risk.
- ⚠️ **H_f is a RANGE, 38–44 B (F43b)**, varying with `src`/`base_seq` because canonical CBOR
  integers are variable-length. 44 B is the end **most favourable to the exclusion** —
  `s_max = M − H_f − g_a`. docs/01 §2a analysed the bias for the byte comparison and never for T6,
  where the sign is opposite.
- **`D(b)` names the oldest record's age and computes the batch window (F43a).** Simulation
  confirms both closed forms exactly. `b/Λ` **survives as the worst case** — it is `(b−1)/Λ` plus
  one sampling quantum — and is kept. ⚠️ Cost stated: the tight reading admits b=5 (**−61.78 %**)
  where we publish b=4 (−58.68 %). ⚠️ docs/02 §7a's "knife-edge" was an artifact of the convention.
- **`s` depends on the generator window (F43d).** `e1_dominance` and `p1_sizes` disagree by up to
  3.7 B on the same quantity and both are right for their protocol. E1's ±0.02 B CI is **~150×**
  narrower than the systematic term. Direction is conservative.
- **Haxhibeqiri et al.'s `N_max`=4 sits inside their own fit's unreliable region (F43e)** — 40 % of their predicted
  loss at N=4 is a non-physical intercept. ⚠️ **Never quote "≈2× more pessimistic" as one number:**
  it is 0.91× at N=2 (*we* are more optimistic there) and 2.1× from N=10 up.
- **M4 CLOSED by measurement.** The U ceiling is frame-size invariant: crossing **2.367** at 174 B
  vs **2.435** at 288 B — **0.45 σ**, indistinguishable across a 1.66× change. `tab:envelope`'s
  absolute 213/100/88/31 keep support they previously only assumed. ⚠️ **N-invariance is still
  untested** (both arms N=50). ⚠️ My own pre-registration made a *directional* prediction the run
  had no power to resolve — recorded as a flaw: **a directional prediction needs a power estimate.**
- **Verified CLEAN against simulation:** OFDM PPDU exact; Ma & Chen vs the independent slot-exact
  simulator **≤0.08 %** at N=5–50 and vs NS-3 ≤0.51 %; the CFP mechanism reproduced (16.9× at N=50);
  Bianchi unicast −0.40…+1.29 %; fixed-point residual ≤7×10⁻¹³; the `N_max` first-failure search
  identical to a full scan over 7 configs × 4 ceilings. ⚠️ Ma & Chen's S(n) is **non-monotone** in N
  (all three implementations agree — real physics); the search is safe only because U(n)'s explicit
  factor n outruns it. **Safe by arithmetic, not by construction** — now guarded.

### The headline numbers as of AUGUST 2026 — ⚠️ SUPERSEDED, see the October section at the top
- **Total on-air bytes −58.68 %**, as a **decomposition** (placement×batching 79.2 %, encoding 20.8 %, scheme byte-neutral). ⚠️ **Never quote the bare 75 %** — it is algebraically **1 − 1/b**.
- **Adopted operating point: Λ=50 Hz, D_max=100 ms** (PX4 `MAVLINK_MODE_ONBOARD`, TS 22.125 compliant). Capacity **18→35** (U<1), **31→100** (V≥0.95). Relaxed (20 Hz/250 ms): 25/32→**103**, 55/88→**213**.
- ⚠️ **Do NOT say "≈3× holds across readings"** — the four combinations are **1.94× / 3.23× / 3.22× / 2.42×**. Quote the **range 1.9–3.2×**. (Recomputed 2026-08-07 from `capacity_envelope.csv`: Λ=50 U<1 18→35, V 31→100; Λ=20 U<1 32→103, V 88→213. The board previously said 2.24/3.31 and "1.9–3.3×" — both wrong; guarded now by `test_abstract_ratio_range_matches_artifact`.)
- **LoRa `N_max` = 3** (not 5), and only within **≈500 m**. Composed with measured link loss, **V≥0.95 admits no multi-node network**; V≥0.90 restores 3.
- **Validation, 30 seeds:** unicast **+1.29/−0.40 %**, broadcast goodput **±0.51 %**, crossing **U=2.435**. ⚠️ Unicast has a real **−1.4..−2.6 % bias at 72 B** — quote the band as measured at 1400 B.

### ⚠️ THE PATTERN of the whole audit — read this before trusting any new number
**Four headline numbers were distorted by small-sample means against thresholds. NONE was a modelling error; every one was sampling.** Drivers now default to **30 seeds** and emit min/max/σ. Before reporting any threshold crossing, look at the *distribution*.
> ⚠️ **And a table survived the purge.** Six 3-seed artifacts were deleted (F38), but `tab:lora-external` was still built on `lora_capacity_3seed_SUPERSEDED.csv` — matching it to three decimals — until 2026-08-07. It quoted `N_max`=5 where the 30-seed run gives **3**. It survived three read-throughs because the *other* column (Haxhibeqiri et al.) was correct: **a half-correct table reads as verified.** Purging an artifact is not enough — re-derive everything that consumed it.

### External baselines (A7 closed)
- **Haxhibeqiri et al. 2017 implemented** (`lora.haxhibeqiri2017_loss_pct`), validated against their own four figures: **their N_max=4 vs our 3**; closed-form periodic ALOHA also gives 3.
- **Zirak et al. 2021** — the only **hardware** air-to-air LoRa PDR-vs-range data; it range-limits our result.
- **CLAS (F34).** ⚠️ **The finding is the AXIS, not the ratio:** every published CLAS overhead is **linear in message count** (583–859 B/rec) because aggregation compresses the *verifier's work*, not the wire; ours is **80.1 B/rec** with certificates charged at the standards policy (162 B every 5th frame, NDSS 2024). **Do NOT claim we beat CLAS** — they buy conditional privacy we do not offer, and their group element is 128 B vs our 64 B.
- ⚠️ **METHOD RULE:** the certificate-byte term was added **BEFORE** the CLAS numbers were fetched. Doing it after would have been fitting the correction to the answer. Defaults are 0/1 so frozen artifacts stay bit-identical.

### Retractions, kept visible
**WITHDRAWN 2026-08-08 — the Direction C literature claim.** We claimed ns-3 LoRa studies do not report replication. Pre-registered threshold: abandon at ≥25 % reporting. As retrieval improved the estimate walked to **21.7 % (5/23), 95 % CI [7.5, 43.7]** — **the interval contains the threshold**, so the test cannot answer its own question. Claim cut from the paper; corpus and protocol kept in-repo as a null result. ⚠️ Two temptations resisted and recorded: the point estimate sits on the favourable side of 25 %, and the non-arXiv subset reads **28.6 %** (above threshold, p=0.61, *not* reported as a finding). Guarded by `TestDirectionCSurvey`, which fails if the claim returns.
**T7** (capacity excludes at U≥1) · **F15** (the ≤0.36 % validation) · **F74** (the 0.36 % hardware airtime check of August — two errors that cancelled) · **F18** (I claimed we were the *more optimistic* model vs Haxhibeqiri et al. — I quoted their **pure-ALOHA** figure as their LoRa result). ⚠️ **Quoting the PDF is not enough: quote the FIGURE.**
> ⚠️ **F18 came back.** On 2026-08-07 it was found still printed in `tab:lora-external` ("we are more optimistic" at N=5) — 100 lines below a bold sentence saying the opposite. **Retracting a finding in the register does not remove it from the paper.** When you retract, grep the paper. Guarded now by `test_no_row_revives_the_retracted_optimism_claim`, which checks the *artifact* rather than the wording.

### Where things live
`docs/README.md` is the index (and maps every pre-2026-11-01 path to its new place). The project explained: `docs/PROJECT_GUIDE.md`. Findings **F1–F153** in `docs/audits/model_provenance.md`; every past audit in `docs/audits/AUDIT_HISTORY.md`. Open items, next steps and questions **only** in `docs/OPEN_ITEMS.md`. Decisions **and** the trade-off register in `docs/DECISIONS.md`. Method and failed attempts in `docs/LOGBOOK.md`. **Every registration in `predictions/`**, indexed in `predictions/README.md` (never edit one). Deferred work in `docs/DEFERRED_PLANS.md`; history in `docs/archive/`. **58 PDFs** in `docs/literature/` with each source's ROLE stated, and **31 more held on Mohamed's machine but NOT redistributed** (`docs/literature/HELD_LOCALLY.csv`, git-ignored files — ⚠️ never `git add -f` them); every bibliography entry is checked against its registry record by `make verify-citations` (the August A3 record, now a section of `docs/literature/README.md`, is of a check that turned out not to compare authors — F49).

### Deferred by Mohamed — plans written, DO NOT START unprompted
- **Mobility (E20)** — `docs/DEFERRED_PLANS.md`. **Separate NEW scenario files**, literature survey first. Not for the 802.11 arm (Bianchi/Ma&Chen have no position term).
- **Direction C** — the LoRaWAN frozen-phase artifact as a second short paper. Needs the full 56-paper survey (5 done) and a defensible jitter value.

### Accepted limitations, stated in the paper
E8 single SF · E10 half-duplex + full replication · E11 duty enforced at app level · E14 no capture · E15 static nodes · E12 propagation too optimistic · D5 cross-platform hardware (optional) · B5/C3/C5/C6.
