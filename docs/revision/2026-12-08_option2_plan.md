# Option 2 — the TP-Link on the Pi 4s' timing: plan

*2026-12-08. Mohamed chose option 2 of `2026-12-08_balance_without_new_hardware.md`. The plan
is checked against the driver source: aircrack-ng/rtl8188eus at `af3bf004`, the commit node 4
runs. Nothing here has touched a board.*

## 1. What the source says (checked, with file:line)

**The 9 µs slot is a driver path, not the cell's mode as such.**
* `core/rtw_wlan_util.c:3082–3103` (`update_capinfo`) sets the slot: **20 µs if the capability
  has the IBSS bit**; otherwise **9 µs if the wireless mode includes 11n**. It writes the result
  through `HW_VAR_SLOT_TIME` → `REG_SLOT` 0x51B (`hal/rtl8188e/rtl8188e_hal_init.c:4022`).
* On joining a cell, `start_clnt_join` first calls it with the cell's capabilities, giving 20 µs
  (`core/rtw_mlme_ext.c:11584`).
* Then `mlmeext_joinbss_event_callback` calls it again with `pmlmeinfo->capability`
  (`core/rtw_mlme_ext.c:12697`). That field is filled only from an infrastructure association
  response (`:3267`), never in ad-hoc. So the IBSS bit is missing, the Pis' cell is 11n, and the
  **slot becomes 9 µs**. J1 read 0x51B = `0x09` in all 162 reads.
* In a cell the TP-Link creates itself (J1's bench), the mode is not 11n and the slot stays 20
  (`0x14`). That is also what J1 read.
* (`SetBeaconRelatedRegisters8188E` also writes 0x09 at `rtl8188e_hal_init.c:2656`.)

**The AIFS follows from the same slot.**
* `WMMOnAssocRsp` (`core/rtw_wlan_util.c:~1554–1605`) computes AIFS = AIFSN × slot + SIFS, with
  SIFS 16 µs in an 11n mode. For BE with AIFSN 3: 3 × 9 + 16 = **43 µs = 0x2b**.
* **Turbo EDCA** (`hal/hal_dm.c:356–357`) then rewrites BE every 2 s with fixed constants:
  `0x5ea42b` (uplink: AIFS 43, ECWmin 4, ECWmax 10, **TXOP 0x5e ≈ 3.0 ms**) or `0x00a42b`
  (downlink: TXOP 0).
* `dis_turboedca` stops it (`hal/hal_dm.c:399`), but **it does not restore** the join's value.
  So 0x508 must be written after disabling it.
* Proc interfaces: `dis_turboedca` in the driver's proc directory (the one the J2 kit already uses) takes `"%d"`
  (`os_dep/linux/rtw_proc.c:1083`); `write_reg` takes hex `"addr val len"`
  (`core/rtw_debug.c:643`). The J2 kit already uses the same path for 0xC50.

**What this means for F148.** The TP-Link starts **50–54 µs** after a frame it waited through
(J1/J2: AIFS 43 plus about 7–10 µs). pi-B's immediate re-sends come **40–60 µs** after its own
frame. A Pi 4, by contrast, waits **94 µs** after another station's frame (C2) and draws a
counter uniform over 16 slots of 20 µs. So the Pis never land on each other's re-sends, but the
TP-Link does. The TP-Link's solo cycle is 1 962 µs against the Pi 4s' 2 022–2 062 µs, which is
consistent with 9 µs slots.

**One thing the source does not settle:** whether the MAC times BE backoff by 0x51B. Every
Realtek MAC is documented that way, but the bench (step B1) tests it directly. If it does not,
the plan reduces to the AIFS change alone.

## 2. Target setting for node 4 (after every join, before the first window)

| register | now | target | why |
|---|---|---|---|
| `dis_turboedca` | 0 (Enable) | **1** | stops the 2 s rewrites of 0x508 |
| 0x51B slot | `0x09` | **`0x14`** (20 µs) | the Pis' and 802.11b's slot |
| 0x508 BE | `0x5ea42b` / `0x00a42b` | **`0x0000a4XX`** | ECWmin 4 (uniform 0–15, as the Pi 4s), ECWmax 10, **TXOP 0** (no bursts, as the Pis' frame burst 0), AIFS = XX µs |

**XX is set by the bench (B2)** so that the TP-Link's start after another station's frame
matches the Pi 4s' 94 µs. Two models give the candidate:
* **offset model:** start ≈ AIFS + 8 µs, so XX ≈ 86 (`0x56`);
* **one-slot model:** start ≈ AIFS + one slot, so XX ≈ 74 (`0x4a`).

B1 tells the two apart.

**Stated trade-off:** a Pi 4 waits 50 µs after its *own* frame and 94 µs after another's. The
Realtek MAC has one AIFS, so the TP-Link cannot match both. We match the *after-another's* wait,
because that is the one that creates the same-slot coincidence (F148). Consequence: its solo
cycle will be about 25–65 µs longer than a Pi 4's. That is stated, and it affects only
saturated rate checks.

## 3. Stage B — bench calibration, unregistered (about 25 min of board time)

Labelled as calibration in the LOGBOOK. **Never scored.** It sets XX and checks the mechanism
before any registration. Layout and powers are W1aa's tuned ones (P = `1:600,2:auto,3:900,4:auto`).

* **B0 baseline (~3 min).** Read 0x51B, 0x508, `dis_turboedca`. Then one solo rate-check window
  for the TP-Link (R4), and one pair window, pi-B + TP-Link at the G31 load.
  * Expect: `0x09`, `0x5ea42b`, Enable; cycle ≈ 1 962 µs; start-after p50 ≈ 50–54 µs.
* **B1 slot only (~3 min).** `dis_turboedca` = 1, 0x508 = `0x5ea42b` (the same value, now
  frozen), 0x51B = `0x14`. Same two windows.
  * **Prediction, stated in the LOGBOOK before the run:** solo cycle +82 ± 20 µs (7.5 mean slots
    × 11 µs), so **2 025–2 065 µs**.
  * The start after pi-B's frame stays ≈ 50–54 µs under the offset model, or moves to ≈ 63 µs
    under the one-slot model.
  * **If the cycle does not move by ≥ 40 µs, the slot claim is wrong: STOP and write a Failure
    Report (Law 3).**
* **B1b TXOP 0 (~2 min).** 0x508 = `0x00a42b`. Solo cycle.
  * Expect no change if the TP-Link does not burst broadcasts. A shorter-cycle reading at B0/B1
    with TXOP 0x5e would mean it did, which is a finding to report.
* **B2 AIFS (~5 min).** Set XX from B1's model. One pair window, pi-B + TP-Link.
  * **Target:** start after pi-B's frame p50 within **94 ± 4 µs**. One correction step is
    allowed, then fix XX.
  * Also read the same-slot share at pi-B's re-sends (J1's measure). Expect **≤ 0.10**, against
    0.82–0.94 at default and 0.19 in W1aa's low state.
* **B3 readback (~2 min).** Every window's register reads must equal the set values. Re-read
  after a fresh join to confirm the hook re-applies them.
* **B4 one balance check (~7 min, optional).** W1t's tuning windows at P, to see where the spread
  lands in the new state before choosing start powers. It is calibration, not scored.

**Kit change:** node 4's runner (`run_window_plan_tplink_pi.sh`) gets a **timing hook**, the same
pattern as J2's pin hook. After the join and before the first window it applies the three writes.
Every register read adds 0x51B and 0x508 (already read since J1) and `dis_turboedca`. A test
holds that the hook runs once per join, before window 1, and that its values come from the
plan's header.

## 4. Stage R — registration (desk), for Mohamed's approval before board time

One registration, the next free ID (suggest **W1ab**), committed and tagged `prereg-W1ab`
before any scored window. It states:
* **The deviation:** node 4's timing differs from W1j/W1k/W1n's TP-Link (driver defaults). Mohamed
  chose this on 2026-12-08. The valid ratios stay on the old setup.
* **Part A, mechanism (about 15 min, 6 fresh joins × 2 pair windows).** Registered claims, with
  thresholds fixed now:
  * A1: in every window, 0x51B, 0x508 and `dis_turboedca` equal the set values (validity);
  * A2: the start after pi-B's frame has p50 within 94 ± 6 µs in ≥ 11 of 12 windows;
  * A3: same-slot share at pi-B's re-sends ≤ 0.15 in every window (the default state is
    0.66–0.94);
  * A4: no join-to-join state: the max/min of the per-join deferral share ≤ the registered bound
    (set from B2's two windows and stated).
* **Part B, the ratio session.** As W1aa, with two changes:
  * a power-tuning preflight at the new timing (W1m's 1 dB rule, six steps, 1.25× target);
  * **the gate scored on the long run's own first G31 windows, in the same join** (option 1's
    fix). On ABORT, rejoin, up to K = 3 attempts, the selection bias stated.
  * Predictions W1f's unchanged (3.304, bands as W1aa-3…6); V1–V5 unchanged.
* **Stop rules:** a Failure Report on any register drift (A1), a void on V5 or the gate, and no
  re-tuning after the gate.

## 5. Stage S — the session (about 1 h 15 min of board time)

1. Fresh boot rules (F129: one ad-hoc session before scoring after a Pi reboot) and the 3-minute
   preflight (`hw_preflight.py`).
2. Part A (15 min). Score A once and commit the results.
3. Part B: tuning preflight (up to about 40 min), then the long run (about 30 min) with the
   in-join gate.
4. Score once. Commit raw data, the scorer's output, the F-number entry, and update the status
   board.

## 6. Risks and what they would mean
* **Slot not used for backoff (B1 fails):** stop, report, and fall back to AIFS alone. Rule A3
  still tests the mechanism.
* **The driver re-writes on a cell update:** caught by A1 in every window. If it happens, move
  the hook to every window.
* **The TP-Link ends up the *weakest* (it defers more):** the balance then needs power, and A3
  of the first note (TX-AGC on the TP-Link) becomes the next lever. Power tuning works within a
  fixed state (1.12–1.18× seen).
* **Interpretation:** this makes node 4 *more* like the other stations, which is what the
  model's "identical stations" assumes. It is not loss compensation (Ganu et al.), because the
  target is the Pis' own measured timing, chosen before any loss is seen.
