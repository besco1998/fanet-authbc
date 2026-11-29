# Survey reading notes (read in the paper itself; equation, page, what it gives)

*Kept as the survey is read, 2026-11-29 on. Page numbers are the journal's, then the PDF page. Each
entry says what the matched model can take from the source and what it cannot.*

## Q1 — arbitrary backoff distributions

### Kumar, Altman, Miorandi, Goyal 2007, IEEE/ACM ToN 15(3):588–601 (`kumar2007.pdf`)
* **Eq. (1), p. 590 (PDF p. 3):** under the decoupling approximation the attempt rate per slot is
  G(γ) = (1 + γ + … + γ^K) / (b₀ + γ b₁ + … + γ^K b_K), with b_k the mean backoff (in slots) at
  the k-th attempt and γ the collision probability; from the renewal–reward theorem,
  β = E(R)/E(X).
* **Remark 1 (p. 590):** "the distribution of the backoff durations does not matter", only the
  means b_k. For broadcast (no retry, K = 0): β = 1/b₀.
* **The coupling equation** (p. 591): γ = 1 − (1 − β)^{n−1}.
* **What it gives:** the attempt rate for any backoff whose mean is known, and the decoupling
  framework.
* **What it cannot give:** the decoupling model attempts with the same probability in every slot.
  A backoff with a large mass at zero (C1: 47 % on the Pi 4s) makes the first slots after a busy
  period different from the rest, which a per-slot model with a single β does not see. This is
  the gap the matched model must close (see Tinnirello and Bianchi 2009, Q2).

## Q2 — different windows and fixed waits

### Tinnirello, Bianchi 2010 (online 2009), IEEE/ACM ToN 18(2):540–553 (`tinnirello2009.pdf`)
* **The critique (p. 540, PDF p. 1):** per-slot transmission and collision probabilities are the
  wrong statistics once stations wait different fixed times after a busy period. The slots right
  after the busy period are not like the others, so "it is no longer possible to define a"
  single per-slot attempt probability.
* **Eq. (1), p. 543 (PDF p. 4): the per-cycle model.**
  * Station k has, at the start of contention cycle t, a backoff counter b_k(t) and an offset
    δ_k = AIFSN_k − 2: whole slots it may not use.
  * The idle time before the next transmission is x(t) = min_{k=1..n} (b_k(t) + δ_k).
  * The cycle ends in a success if the minimum is unique, in a collision if two or more stations
    share it.
  * Fig. 2: the counter resumes one slot before the station's AIFS expires (the EDCA rule), so a
    station with counter 0 at DIFS transmits in the first slot after it.
* **The approximations stated:** (1) decoupling, the counters b_k(t) independent across stations;
  (2) stationarity, the statistics at the start of each cycle independent of the cycle.
* **What it gives the matched model:** the structure of H-equations:
  * a collision is two stations at the same minimum of counter plus offset;
  * the counter's whole distribution, not only its mean, decides the collision probability.
* **What it does not cover:** offsets that are not whole slots (the Pi 3 waits 43 µs = 2.15 slots
  longer); broadcast; unsaturated periodic sources.

### Bianchi 2000, IEEE JSAC 18(3):535–547 (`bianchi2000.pdf`)
* **Eq. (7), p. 539 (PDF p. 5):** τ = 2(1 − 2p) / [(1 − 2p)(W + 1) + pW(1 − (2p)^m)], the
  probability that a station transmits in a randomly chosen slot.
* **Eq. (8), p. 539:** with m = 0, a constant window (the broadcast case: no doubling, no retry),
  τ = 2/(W + 1), independent of p.
* **Eq. (9), p. 539:** p = 1 − (1 − τ)^{n−1}, the "fundamental independence assumption" (each
  transmission sees the system in steady state).
* **Consistency with Kumar 2007:** τ = 2/(W + 1) = 1/b₀ with b₀ = (W + 1)/2 slots, the mean of a
  uniform backoff over 0…W−1, plus the attempt slot.
* **What it gives:** the saturated, per-slot baseline that every later model generalises, and the
  standard rule against which the radios are compared.

## Q5 — measured behaviour of commercial cards

### Bianchi, Di Stefano, Giaconia, Scalia, Terrazzino, Tinnirello 2007, IEEE INFOCOM (`bianchi2007_backoff_commercial_cards_infocom.pdf`)
* **The method (p. 5):** "An objective measurement of the first-stage backoff distribution, and as
  a corollary, of the minimum contention window employed by the card, can be performed by
  observing through an external device the channel status when a single test-card transmits
  continuously." That is C1's method: one radio saturated, a sniffer timing the gaps.
* **Fig. 3 (p. 5), three conditions per card:** (a) sending alone, (b) after another station's
  busy period, (c) after an erroneous frame.
  * The shapes differ between (a) and (b) for most of the six chipsets, Broadcom (Linksys WPC54G)
    included.
  * So the rule a card follows after its own frame does not show its rule after a busy medium.
    This is exactly the H-post / H-all question C2 must answer.
* **The mechanism (p. 6):** "Whenever the forwarding delay is higher than the time required for
  expiring the post-backoff counter, the new frame finds the MAC idle and is transmitted after a
  further DIFS time. This implies that the inter-frame time is not random…"
  * A published mechanism for frames going out after DIFS with no backoff.
  * It makes H-post (the skip only after a station's own frame) a plausible reading of C1.
  * C2 decides.
* **The standard's expectation (p. 6):** with error-free frames the gap should be uniform "from 50
  µs up to 50 + 31·20 = 670 µs … with step 20 µs".

### Ramaiyan, Kumar, Altman 2008, IEEE/ACM ToN 16(5):1080–1093 (`ramaiyan2008.pdf`)
* **Eq. (1), p. 1082 (PDF p. 3):** per node i, G_i(γ_i) = (1 + γ_i + … + γ_i^{K_i}) /
  (b_{i,0} + γ_i b_{i,1} + … + γ_i^{K_i} b_{i,K_i}): Kumar's attempt rate with node-specific mean
  backoffs.
* **Nonhomogeneous coupling, p. 1082:** γ_i = Γ_i(β_1, …, β_n) = 1 − ∏_{j≠i}(1 − β_j), with
  β_j = G_j(γ_j); the vector fixed point γ = Γ(G(γ)) (Eq. 2).
* **Eq. (3), p. 1082:** the necessary and sufficient condition (1 − γ_i)(1 − G_i(γ_i)) =
  ∏_{j=1}^{n}(1 − G_j(γ_j)); its right-hand side is the same for every i.
* **The caution (Remarks 3.1):** unbalanced fixed points can exist and then the balanced one does
  not describe the system (multistability).
* **What it gives the matched model:** the per-class coupling for a swarm that mixes radio types
  (Pi 4-like and Pi 3-like), in the many-station form.
* **What it does not cover:** like Kumar 2007, it is per-slot and mean-only: a large mass of the
  backoff at zero is not represented, and broadcast with unsaturated periodic sources is not its
  setting.

## Q3 and Q4 — unsaturated access and periodic broadcast

### Hassan, Vu, Sakurai 2011, IEEE TVT 60(8):3882–3896 (`hassan2011.pdf`)
* **Three cases for a new packet (p. 3886, PDF p. 5):**
  1. an empty buffer and a channel idle for DIFS: "the vehicle immediately sends the packet
     without performing a backoff process", and a collision is then possible only within the
     propagation delay, which they neglect;
  2. an empty buffer and a busy channel: a backoff;
  3. a nonempty buffer: a backoff.
* **Eq. (3):** ρ = λE[S], an M/G/1/∞ queue per station.
* **τ = 1/(W̄ + 1):** a mean-value approximation, W̄ the mean number of backoff slots (as in Kumar
  2007).
* **Eq. (4):** p_dc = (1 − (1 − ρ)(1 − p_b)) (1 − (1 − ρτ)^{N_tr−1}). Eq. (5): PDR = 1 − p_dc.
* **Eq. (6):** p_b = (N_tr − 1) λ T (1 − p_dc/2), with T the transmission time including DIFS. "If
  we only consider collisions among two packets, the transmission time to send the collided
  packets would be (N_tr − 1)λTp_dc/2."
* **Hidden terminals (§III-C):** events H1 (no hidden terminal transmitting when the tagged one
  starts) and H2 (none starting during it), with P(H2) = e^{−λN_ph(t_data − t_difs)}.
* **What it gives:**
  * **Prior work for the unified model's busy-medium share a = ν(T_f − δ)(1 − p/2):** Hassan
    2011's Eq. (6) has the same form, (N − 1)λT(1 − p/2), and predates Sepulcre 2022. The report
    and the model document should credit Hassan 2011.
  * The immediate-access case (case 1), the published form of rule set A's first rule.
* **What it does not cover:** case 1 collisions are dropped (propagation delay ≈ 0), whereas a
  detection window δ makes them real; per-slot τ, mean-only, so no mass at zero; identical
  stations.

### Felemban, Ekici 2011, IEEE TWC 10(10):3256–3266 (`felemban2011.pdf`)
* **The freezing probability:** P_f, the probability that a node in backoff freezes its counter
  because a third party uses the channel; P_d = p_e P_I (Eq. 4), P_f = 1 − P_d (Eq. 5).
  * "A common problem in most existing saturation DCF analytical models is the inaccuracy in
    modeling the backoff process behavior of DCF, and more specifically, the backoff freezing due
    to channel activity."
* **Its assumptions:**
  * "as assumed in [1] … the conditional collision probability is constant and independent of
    the backoff stage";
  * identical nodes;
  * Poisson arrivals in its simulations.
* **What it gives:** a per-state treatment of decrement and freeze in unsaturated DCF, which is the
  published form of the countdown in rule set A.
* **What it does not cover:** broadcast with no retry is a special case it does not single out;
  identical nodes; mean-based backoff.

### Calì, Conti, Gregori 2000, IEEE JSAC 18(9):1774–1786 (`cali2000.pdf`)
* **The p-persistent protocol:** the backoff "is sampled from a geometric distribution with
  parameter p", and the p-persistent protocol "closely approximates the standard protocol with
  the same average backoff window size" (§II–III).
* **What it gives:** a published equivalence that only the mean backoff matters, for many
  stations.
* **The matched model tests it:** the Pi 4s' measured backoff, 47 % at zero and the rest uniform
  over 1–13 slots, has a mean of about 3.7 slots. A geometric backoff with that mean puts only
  about 21 % at zero. The desk check compares a mean-only form (Calì, Kumar) with the
  full-distribution form (Tinnirello and Bianchi) at three to five stations.
