You are working in Mohamed's fanet-authbc repository on his machine, with the boards. Task: carry
out **option 2** of the balance study. That means giving node 4 (the TP-Link TL-WN722N,
RTL8188EUS, aircrack-ng/rtl8188eus `af3bf004`, on the Pi 3 B+) the Pi 4s' access timing, then
running one registered session.

**Read first, in this order:**
1. `CLAUDE.md` (the Eight Laws; the status board).
2. `docs/OPEN_ITEMS.md` §1.
3. F145–F150 in `docs/audits/model_provenance.md`.
4. `predictions/J1.md`, `J2.md`, `W1aa.md`.
5. `hw/channel/run_window_plan_tplink_pi.sh` (J2's pin hook), `analysis/hw_overlap.py`,
   `analysis/hw_gain_pin.py`.

Work on the branch that holds J2's results (`5b6b29df`). Pull first. The remote is authoritative.

**The plan:** fetch it with `git fetch origin claude/project-thread-4dn4s2 && git show
FETCH_HEAD:docs/revision/2026-12-08_option2_plan.md`. Copy it into your branch at the same
path and follow it. In short:

**Why.** In the Pis' 11n cell the driver sets a **9 µs slot**. `mlmeext_joinbss_event_callback`
→ `update_capinfo(pmlmeinfo->capability)`, a field filled only in infrastructure mode, so the
IBSS bit is lost: `core/rtw_mlme_ext.c:12697`, `core/rtw_wlan_util.c:3082–3103`. WMM then
gives AIFS 3 × 9 + 16 = 43 µs, and Turbo EDCA rewrites BE to `0x5ea42b` every 2 s, with TXOP
0x5e (`hal/hal_dm.c:356–357`). So the TP-Link starts 50–54 µs after a frame it waited through,
which is exactly where pi-B's re-sends land (40–60 µs, F148). A Pi 4 waits 94 µs after another's
frame, with a counter uniform over 16 slots of 20 µs (C2). **Verify these lines in the source
on the B+ before relying on them (Law 2).**

**Target, written after every join, before window 1:**
* `dis_turboedca` = 1. It does not restore 0x508 by itself (`hal/hal_dm.c:399`).
* 0x51B = `0x14`.
* 0x508 = `0x0000a4XX`: ECWmin 4, ECWmax 10, TXOP 0, AIFS = XX µs.

Use the driver's proc files (`write_reg` takes hex `"addr val len"`; `dis_turboedca` takes
`"%d"`), through a **timing hook** in node 4's runner, built like J2's pin hook. Every per-window
register read must also log 0x51B, 0x508 and `dis_turboedca`. Write tests first (Law 4): the
hook runs once per join, before window 1; its values come from the plan header; the DRY schedule
is unchanged.

**Stage B, bench calibration, unregistered, about 25 min.** Label it calibration in
`docs/LOGBOOK.md`, never scored. Write each step's prediction in the LOGBOOK **before** running
it. Use W1aa's layout and powers.
* **B0 baseline.** Register reads; a TP-Link solo rate-check window; one pi-B + TP-Link pair
  window at the G31 load.
* **B1 slot only.** Turbo off, 0x508 frozen at `0x5ea42b`, 0x51B = `0x14`. Predict the solo cycle
  at 2 025–2 065 µs (+82 ± 20). **Under +40 µs means the slot claim fails: STOP and write a
  Failure Report** (docs/06 §7). Also read the start-after-pi-B p50 to choose between the
  offset model (XX ≈ 86) and the one-slot model (XX ≈ 74).
* **B1b.** 0x508 = `0x00a42b` (TXOP 0); solo cycle.
* **B2.** Set XX; one pair window. Target a start-after p50 of 94 ± 4 µs, with one correction
  step allowed. Also read the same-slot share at pi-B's re-sends (J1's measure), expected
  ≤ 0.10.
* **B3.** Readback after a fresh join.
* **B4 (optional).** One balance check at W1aa's powers.

**Stage R, registration.** `predictions/W1ab.md` (or the next free ID) plus its plan files and
scorer with tests. Commit and tag `prereg-W1ab` **before any scored window**, and never edit it
afterwards.
* **The deviation, stated:** node 4's timing differs from W1j/W1k/W1n. Mohamed chose it on
  2026-12-08.
* **Part A, mechanism:** 6 fresh joins × 2 pair windows. The claims:
  * A1 registers equal in every window (validity);
  * A2 start-after p50 within 94 ± 6 µs in ≥ 11 of 12;
  * A3 same-slot share ≤ 0.15 in every window;
  * A4 a join-to-join deferral bound fixed from B2 and stated.
* **Part B:** W1aa's session plus a tuning preflight at the new timing (W1m's 1 dB rule, six
  steps, 1.25×). **The gate is scored on the long run's own first G31 windows in the same
  join.** On ABORT, rejoin, at most K = 3, with the selection bias stated.
* W1f's predictions, V1–V5 and the 1.5× gate are unchanged.
* State the expectations with their probabilities, as earlier registrations do.
* **Show Mohamed the registration and wait for his approval before board time.**

**Stage S, the session.**
1. F129: one ad-hoc session before scoring after any Pi reboot. Then the 3-minute preflight
   (`analysis/hw_preflight.py`).
2. Part A, scored once and committed.
3. Part B, scored once.
4. Run §Validate-Results (`docs/prompts/T_TEMPLATES.md`).
5. Commit the raw data, the results under the registration, a new F-number, and the CLAUDE.md
   status board. Then run `make all` in a clean venv before pushing, and say green only after CI.

**Rules that override anything above:**
* Plan first: show your step plan and get Mohamed's approval (Law 1).
* Never widen a threshold or re-score.
* A plausible wrong number is worse than a crash.
* Report negative results plainly.
* Do not reboot the Pis right before a session.
* Never quote a void session's ratio as measured.
* No generative-AI statement in the paper or thesis.
* Do not touch Blue 2 or the router.
* Stop at any ⚠️ decision and ask Mohamed.
