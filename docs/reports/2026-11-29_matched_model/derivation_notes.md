# Derivation notes for the hardware-matched model (design, 2026-11-29)

> **Superseded by `matched_model.tex`** for everything the model states. Two changes since these
> notes, both from the desk check: co-waiters of two kinds (fresh draw against a leftover counter,
> eq. H6, with the shares H4 and H10); and a new event simulation (`authbc.sim.dcf_matched`) in
> place of extending `dcf_own_queue`. Kept as the design record.

*Working notes, kept so the design survives a context reset. The document itself states each
equation with its Source. Symbols follow the model report (`notation.tex`).*

## Inputs (measured or standard)

| symbol | meaning | value (source) |
|---|---|---|
| p_j(k) | backoff counter distribution of station j (k ≥ 0 slots) | C1 histograms (`analysis/hw_mac_timing.py`) |
| d_j | fixed wait after the medium turns idle | Pi 4 50 µs, Pi 3 93 µs (C1 floors) |
| σ | slot | 20 µs (C1 lattice) |
| δ | detection window: starts closer than δ cannot sense each other | ns-3 4 µs; radios unknown (C2) |
| T_f | airtime | 192 µs + 8 µs/B × MPDU (C1 fit) |

## The collision kernel (generalises Tinnirello and Bianchi 2009, Eq. 1)

* Station j that contends after a busy period starts at t_j = d_j + σ c_j, with c_j ~ p_j.
* Two contenders transmit together iff |t_i − t_j| < δ.
* **Deferred against deferred** (tagged counter k):
  κ_ij(k) = Σ_l p_j(l) 1{|d_j + σ l − d_i − σ k| < δ}.
* **Known answer:** equal d, δ < σ, uniform 0…W−1 gives κ = 1/W for every k. With whole-slot
  offsets this is Tinnirello and Bianchi's "same minimum of counter plus offset".
* **Against a gap (immediate) frame** of station j, which starts at d_j:
  g_ij(t) = 1{|d_j − t| < δ}.
  * Pi 3 against Pi 4: |93 − 50| = 43 µs > δ, so their immediate frames never collide.

## The tie term per count (why 1 − ∏(1 − κ))

* Counters decrement together and freeze together, so co-waiting frames go out in counter order,
  and ties collide.
* So the tagged frame (counter k) is lost to a tie iff some co-waiter j starts within δ:
  P = 1 − ∏_j (1 − κ_ij(k)), averaged over k ~ p_i.
* **The many-station limit, an exact identity:** for M geometric with mean K (G4's busy-period
  count), E[(1 − 1/W)^M] = 1/(1 + K/W), so E[1 − (1 − 1/W)^M] = K/(W + K): exactly (G5)'s tie
  term. With classes c of shares x_c and κ̄_i(k) = Σ_c x_c κ_ic(k):
  * E over geometric M of ∏ (1 − κ) = 1/(1 + K κ̄_i(k));
  * **H-tie (many):** tie_i = a Σ_k p_i(k) K κ̄_i(k) / (1 + K κ̄_i(k)).
  * This reduces exactly to (G5)'s aK/(W + K) for uniform windows and equal offsets.
* **Few stations:** bystander j co-waits with probability π_j (FS's K_N/m, per station), so
  E ∏_j (1 − π_j κ_ij(k)) (a Poisson-binomial, closed form):
  * **H-tie (few):** tie_i = a [1 − Σ_k p_i(k) ∏_{j∈B} (1 − π_j κ_ij(k))].
  * For uniform windows and equal offsets this is a [1 − (1 − π/W)^m]. **FS used** k/(W + k) per
    count instead of 1 − (1 − 1/W)^k (stated in the FS derivation as first-order equal).
  * So the matched few-station form equals FS only to first order in K/W, not exactly: a deviation
    from the plan's "reduces exactly to FS", to state to Mohamed. Report the size at the U-FS
    cells.
  * It reduces exactly to the independent-counter tie probability, and its many-station limit
    reduces exactly to (G5).

## The DIFS-gap term (generalises G5's γ(2a/W + γ))

* **The tagged frame is a gap frame** (probability γ): it starts at d_i and collides with
  * a deferred frame of j with |d_j + σ l − d_i| < δ, probability a·q_j(d_i), where
    q_j(t) = Σ_l p_j(l) 1{|d_j + σ l − t| < δ};
  * another gap frame of j with |d_j − d_i| < δ.
* **The tagged frame is deferred with counter k** (probability a·p_i(k)): it collides with a gap
  frame of j with |d_j − d_i − σ k| < δ.
* **Known answer:** for equal d and uniform windows the terms are γ(a/W + γ) + aγ/W = γ(2a/W + γ),
  which is (G5).

## The detection-window term

2δν(1 + a), unchanged from (G5): it does not depend on the backoff distribution, only on starts
falling within δ.

## The busy-medium rule: two hypotheses (C2 decides)

* **H-post:** the measured mass at zero applies only after the station's own frame (Bianchi 2007's
  forwarding-delay mechanism). A frame that finds the medium busy draws from the deferral
  distribution, uniform over the measured window (Pi 4: 0…13).
* **H-all:** a deferral also draws from the measured p_j (47 % at zero).
* At telemetry loads the post-transmission counter rarely matters: the period is much longer than
  a frame, so a station's next frame finds its MAC idle and goes out by immediate access.
* **NOT to be decided from V1a:** V1b is a new session. Only C2 chooses.

## Event-simulation check (desk, not validation)

* `dcf_own_queue` gains per-node rules: q_zero, w_post, w_defer, an extra fixed delay, and a
  deferral distribution.
* The check compares both forms under both hypotheses at N = 3–5 (u ≤ 0.5) and N = 8–40.
