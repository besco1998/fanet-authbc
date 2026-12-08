# Balancing the four boards without new hardware — what it is for, and the options ranked

*2026-12-08. Desk study only: no board was touched. Inputs: F145–F150, W1t–W1aa, J1, J2
(branch `claude/project-thread-a2hb0x`), C2's diagnostic, and the sources at the end.*

## 1. What result the balance is meant to secure

* **The result:** the AUTHBC / per-record capacity **ratio measured on four radios** (W1j's
  question, now with three Pis and the TP-Link on the B+), set against the model's **3.304**. That
  model value comes from **four identical standard stations** (`oq.run(4, …)`).
* **What the balance gate does for it.** V5 and the gate (spread ≤ 1.5×) check that the cell
  behaves like the model's identical stations. If one sender loses far more (by capture), the
  crossing reflects that sender's handicap, not contention among equals. So the gate protects
  **the comparison with the model**. The 1.25× figure is only the tuning target, set to leave a
  margin under the 1.5× gate.
* **What the data already say about the ratio itself.** Every session that measured one, valid or
  void:

  | session | spread (V5/gate) | ratio | status |
  |---|---|---|---|
  | W1j | 1.208× | 3.280 | valid |
  | W1k | ≤ 1.5× | 3.272 | valid |
  | W1n s2 | 1.495× | 3.297 | valid |
  | W1h | 1.549× | 3.32 | void, never quoted |
  | W1n s1 | 1.643× | 3.286 | void, never quoted |
  | W1aa | 1.710 / 1.763× | 3.280 | void, never quoted |

  Across 1.2–1.76× the ratio stays within 3.27–3.32. That is expected: both crossings are read
  in the same cell, so a sender's capture handicap moves both of them. **The void ratios stay
  unquotable.** But this pattern means the balance protects the *model-comparison framing* more
  than the *number*. That opens an analysis-side option (B4).
* **What blocks the gate now (F148–F150).** It is not the power setting. It is a **state of node
  4's radio that can change between joins**. W1aa's preflight read 1.120× in one join and the run
  read 1.763× in another. Power alone cannot cover both states (bound 1.347×). Within one state,
  power has reached 1.12–1.18×. So the job is to **pin the state, or measure the gate in the join
  the run uses**, and only then tune power.

## 2. Options ranked (quickest sound first)

Columns: board time needed; registration needed; Mohamed's decision needed (a change to node
4's configuration or a validity rule is a spec deviation, Law 8).

| # | option | board time | registration | decision |
|---|---|---|---|---|
| A1 | Gate inside the run's own join | one session (~35 min) | yes | yes (session design) |
| A2 | Make node 4's timing match the Pis' (slot, AIFS, Turbo EDCA off) | ~10 min bench + a session | yes | yes (node 4 config) |
| A3 | Finer power: quarter-dB on the Pis, 0.5 dB TX-AGC on the TP-Link | ~10 min bench | only the session using it | no (a tuning tool) |
| B4 | Per-sender-ratio validity rule (analysis) | none to register; a session to test | yes | yes (validity rule) |
| B5 | Equal-distance layout screened by the R1–R4 matrix | ~5 min per layout | yes, for the session | no |
| B6 | Pin the Pis' receive-gain mitigation mode | read-only check first | if used | no |

### A1. Measure the gate in the same join as the run (no new knobs)
* F148 shows the state is **set per join** and held for the whole join (36 windows, 26 min).
  W1aa's preflight and run were **separate joins**, which is why a 1.12× preflight did not carry
  over.
* Put R1–R4 and the four G31 windows **at the head of the long plan, in one join**. Score the
  gate on them and stop the join at once on > 1.5×. On ABORT, rejoin and try again, up to K joins
  set in advance (W1h's attempt-until-GO, **with its selection bias stated**).
* J1 and J2 saw the low state in **0 of 18 joins and in no window of 54**, with the bound ≤ 15 %.
  So most joins should GO at the 1.178× powers.
* **Cost:** a kit change (concatenate plans; an early-stop check); no new settings.
* **Limit:** it selects the state rather than removing it. The thesis must say so.

### A2. Make node 4 a station with the Pis' timing (register writes it already has)
* **Found in J1's register reads, which are already in the repository.** In the Pis' cell the
  TP-Link runs a **9 µs slot** (0x51B = `0x09`), because the join's mode includes 11n. Turbo
  EDCA then rewrites BE to **AIFS 43 µs** (0x508 = `0x5ea42b`: 16 + 3 × 9) every 2 s. The Pis
  count down in 20 µs slots, wait about 50 µs after their own frame and about 94 µs after
  another's (C2).
* **Why it matters.** 43 + one 9 µs slot = 52 µs, which is exactly the TP-Link's measured start
  of 50–54 µs (F149/F150). It is also exactly where pi-B's immediate re-sends land, 40–60 µs (F148).
  So the TP-Link's short slot and AIFS put it in the same slot as pi-B's re-sends, and the coin
  flip between "same slot" and "defer" is F148's state.
  ⚠️ J1 said these registers "do not act on the broadcasts". That holds for VO/VI/BK, but **the
  slot register is global and sets the BE backoff countdown too.** This deserves a check against
  the source.
* **Supporting evidence.** The TP-Link's rate-check cycle is **1 962 µs**, against the Pi 4s'
  **2 022–2 062 µs** (F145, W1aa). The difference of about 80 µs is what a 9 µs slot plus AIFS 43
  saves against 20 µs slots and DIFS 50 (7.5 × 11 + 7 ≈ 90 µs).
* **The lever.** Write `dis_turboedca` = 1, slot 0x51B = `0x14` (20 µs), and BE 0x508 with an AIFS
  that reproduces the Pis' wait. Re-read all three in every window, as J1's kit already does.
* **A prediction that can be stated before the bench:** the TP-Link's solo cycle rises from
  ~1 962 µs into the Pi 4s' band, about 2 040–2 060 µs. One R window checks it.
* **What it buys, if the hypothesis holds:** a node 4 whose access timing is the Pis'. That removes
  the per-join same-slot state at its source, after which power tuning, which reached 1.12–1.18×
  within a state, has a fixed target.
* **Cost / risk:** node 4 differs from the TP-Link of W1j/W1k/W1n, which ran with the driver's
  defaults, so this is a new setup, Mohamed's call. The driver may rewrite the slot on a cell
  update; the per-window reads would show it.

### A3. Finer power steps (a tool, not a fix)
* **Pis:** brcmfmac converts `iw … set txpower` to whole dBm, but the firmware's `qtxpower`
  iovar is in **quarter-dBm**. The kit already sends firmware commands through the nl80211 vendor
  path (`frameburst.sh`), so `qtxpower` is reachable the same way. This matters most on the
  Pi 3 B, where one commanded dB moves about 3 dB (F147): a quarter step would move it about
  0.75 dB. Whether this firmware honours sub-dB values must be read back on a board.
* **TP-Link:** it has no power step now (`auto`). Its CCK TX-AGC index (0.5 dB per step) is
  writable through the same `write_reg` path used for 0xC50, with power tracking (`dis_pwt_ctl`)
  held off.
* Power cannot bridge the two states (bound 1.347×), so A3 only helps after A1 or A2.

### B4. Make the validity rule test what the ratio needs (analysis; Mohamed's decision)
* **Option:** keep V5 as reported, but make validity a **per-sender ratio rule**. Compute each
  sender's own crossings in both arms. The session is valid if the four per-sender ratios agree
  within a registered tolerance. This tests directly whether capture imbalance moves the ratio.
* It can be **registered at the desk and first scored on the existing sessions**. The per-sender
  ratios have never been computed. The pooled values are known, which must be stated. It is then
  confirmed on the next session.
* **Not acceptable:** simply widening the 1.5× gate, or weighting senders so the spread
  disappears. Both hide capture instead of testing it.

### B5. Layout (lower; costs board time per try)
* At every receiver, pairs ≥ 4 dB apart lose in signal order (202/202, then 69/69). Pairs 1–3 dB
  apart behave like a coin flip. Balance therefore needs **every receiver to hear its three
  senders within ~3 dB**.
* The geometry that gives that is **equal distances**: a regular tetrahedron (a 1 m triangle on
  the floor, the fourth board about 0.82 m above its centre). Screen each candidate with R1–R4
  alone (about 5 min) against "≤ 3 dB at every Pi receiver" before any G31.
* **Limits:** the TP-Link reads −41 dBm for every peer, so its receiver cannot be screened. Board
  differences (pi-B loud, the Pi 3 B's steps) remain, but in an equal-distance layout a power trim
  moves a sender equally at every receiver, which a square does not allow.

### B6. Pi receive gain (speculative; read first)
* The Broadcom firmware has an interference-mitigation mode (WLC_GET/SET_INTERFERENCE_MODE,
  211/212) that adapts receive gain, the Pis' counterpart to the TP-Link's DIG. Reading it on
  each Pi is harmless. Pinning it could remove one source of session-to-session change at the
  Pi receivers. There is no evidence yet that it moves.

## 3. Not useful or not valid for the thesis
* **Retry limits and ACK settings:** broadcasts have neither, so there is nothing to tune.
* **Per-sender CW / AIFS / TXOP chosen to equalise loss** (Ganu et al. 2006 restore fairness this
  way): it compensates one station against the others and changes the access rule the model is
  tested on. Contrast A2, which harmonises node 4 to the others.
* **TDMA / token slots:** they remove the contention being measured.
* **Different send rates or pacing per sender:** the loads would no longer be equal.
* **A different PHY rate per sender:** 1 Mb/s is the experiment's setting.
* **nexmon:** not needed, because the vendor-command path already reaches the firmware. It is also
  tied to firmware builds other than the boards' 7.45.265 / 7.45.98.
* **More power series as before:** bounded at 1.347× while the state can change (F148).

## 4. Recommended order
1. A1 alone is the quickest route to a valid four-board session: kit change plus one session.
2. In parallel at the desk: register B4 and check A2's slot claim against the driver source.
3. If Mohamed accepts a node-4 change: a ~10 min A2 bench (the cycle prediction), then A1 at the
   re-tuned powers, with A3 for the last steps.

## Sources
* Ganu, Ramachandran, Gruteser, Seskar, Deng, "Methods for restoring MAC layer fairness in IEEE
  802.11 networks with physical layer capture", REALMAN 2006 —
  https://winlab.rutgers.edu/~kishore/papers/realman-2006.pdf
* Broadcom firmware command numbers (WLC_GET/SET_VAR 262/263, WLC_SET_FAKEFRAG 219,
  WLC_SET_INTERFERENCE_MODE 212, power in 0.25 dBm units) —
  https://fuchsia.googlesource.com/third_party/bcmdhd/+/4ad366b77c123c4e5c93af7292b6afaa58bb14b8/include/devctrl_if/wlioctl_defs.h
* brcmfmac reads EDCA through the `wme_ac_sta` iovar —
  https://lore.kernel.org/all/1588661487-21884-3-git-send-email-chi-hsien.lin@cypress.com/T/
* Realtek EDCA register 0x508 layout (AIFS in µs, ECWmin/max, TXOP) —
  https://lkml.iu.edu/hypermail/linux/kernel/2210.3/01532.html
* In the repository: F145–F150 (`docs/audits/model_provenance.md`), `predictions/J1.md`,
  `predictions/W1aa.md`, `hw/channel/frameburst.sh`.
