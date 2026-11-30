# Proposed changes to the model documents (2026-11-30) — for Mohamed; not applied

The brief asks that `docs/revision/unified_closed_form_model.md` and
`docs/revision/model_derivations_and_validation.md` are not edited. These are the changes I propose,
each with its evidence in `docs/revision/2026-11-30_model_improvements.md`.

1. **Comparison with published models (new subsection after §10.3 of the derivations document).**
   "On the 40 stored ns-3 cells, compared with HVS (Hassan, Vu & Sakurai 2011), adapted to one
   collision domain with equal power: the root of (G5) with (G25) is within ±5 % on 40, HVS on 12
   (median 7.9 %, worst −19.0 %); HVS is nearer on 8 of the 18 stored 802.11a cells. MCR and SEP did
   not reproduce their own published figures and are not compared. Ma & Chen 2008 is saturated and
   has no frame-rate input." Table A of the report beside it.
2. **The mixed swarm (new section after §8 of the model document).** The sums over the others class
   by class; (G25) with n_eff = (Σu_j)²/Σu_j²; the generalised law
   N_max = (ρ* + c_L)/(h c_H + (1 − h)c_L) with the light station binding. Validation row added to
   §10.1 when U-MIX is scored.
3. **Sensitivity (new short section in §7 "Limits").** The closed-form elasticities of (G9) and
   the statement that they are (G9)'s, not the root's (64 of 70 differ by more than 1 % from the
   root's finite differences). The band table for C, D, H, B, E at both PHYs. The sentence for the
   hardware: "the contention window, not the slot/DIFS family, dominates the hardware band".
4. **§7, "The constants belong to a rule set".** Add that variants C and D (a backoff expiry exempt
   from the detection window) raise capacity by up to 4.7 % at 802.11a and under 1.5 % at 802.11b
   at the thesis configurations; A, B and S stay within 1 % of each other.
5. **Literature note.** Ma & Chen 2008: two apparent misprints (eq. (19)'s last line; Table IV's
   "W0 = 64" rows are W0 = 128), no erratum found.
