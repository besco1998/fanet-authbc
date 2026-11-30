# The survey protocol for the hardware-matched model

*Written 2026-11-29, before any search of this survey. Decided by Mohamed on 2026-11-29: a focused,
documented survey of about 30–40 sources, from which every formula of the hardware-matched model is
derived (`docs/DECISIONS.md`). The plan is `~/.claude/plans/indexed-shimmying-willow.md` §A.*

## Why

The closed form, tested as stated on the three radios (V1a, 2026-11-28), predicts 1.74–1.84 times
too little loss. ns-3 with the standard access rule misses alike, so the difference is the radios'
access rule. C1 (2026-11-27) measured that rule:
* the Pi 4s send about 47 % of their frames at DIFS with no backoff, and spread the rest over about
  14 slots instead of 32;
* the Pi 3 waits a fixed 43 µs more than DIFS, over about 24–26 slots.

The rule cannot be changed on these radios. The brcmfmac driver has no `set_txq_params` operation,
and the backoff lives in closed firmware (checked 2026-11-28). The model must therefore take the
measured rule as its input. This survey finds what the literature already gives for that, so the
model is derived from published work and adds only what is missing.

## The questions

| | question | what it must give the model |
|---|---|---|
| **Q1** | collision and attempt models for an **arbitrary backoff distribution** | the collision probability when the backoff is not uniform over 0…W−1 |
| **Q2** | stations with **different windows and different fixed waits** (802.11e EDCA, AIFS differentiation; selfish small-window stations) | collisions between stations whose counters start at different offsets and run over different windows |
| **Q3** | **unsaturated** DCF with **immediate access** and **post-backoff** | which frames skip the backoff, and when, at telemetry loads |
| **Q4** | **broadcast** DCF with **periodic** sources: fixed window, no ACK, no retransmission | the loss of a periodic broadcast frame (the setting of the closed form) |
| **Q5** | **measurements** of commercial 802.11 cards' real backoff and timing | how real cards depart from the standard, and how it was modelled |

## Where to search

* **Crossref** (`api.crossref.org`): bibliographic queries, paced, with a generic client name and
  no personal details.
* **OpenAlex** (`api.openalex.org`): search, abstracts, open-access links, and the citing and
  cited lists for snowballing. *Changed on 2026-11-29 before any result was used: Semantic
  Scholar's keyless API refused the second query (rate limit), so OpenAlex, an open index with the
  same functions, replaced it.*
* **arXiv** (`export.arxiv.org`): search, and open copies.
* **Web search:** discovery only. A hit is used only after it is found on Crossref (or arXiv) and
  read in the paper itself.

## Search strings (per question; each run is logged with its date and hit count)

* **Q1:**
  * "802.11 DCF arbitrary backoff distribution collision probability";
  * "fixed point analysis 802.11 backoff general distribution";
  * "decoupling approximation CSMA/CA attempt rate";
  * "non-uniform backoff 802.11 analytical model".
* **Q2:**
  * "802.11e EDCA AIFS differentiation analytical model";
  * "heterogeneous contention window 802.11 analysis";
  * "AIFS CWmin service differentiation Markov chain";
  * "selfish behavior CSMA/CA contention window".
* **Q3:**
  * "802.11 non-saturated post-backoff analytical model";
  * "802.11 immediate transmission idle medium unsaturated model";
  * "802.11 DCF unsaturated heterogeneous model".
* **Q4:**
  * "802.11 broadcast periodic safety message analytical model";
  * "802.11p beacon broadcast reliability analysis";
  * "DSRC broadcast packet delivery ratio model";
  * "IEEE 802.11 broadcast reception probability Markov".
* **Q5:**
  * "measurement backoff commercial 802.11 cards";
  * "802.11 MAC timing measurement contention window firmware";
  * "experimental characterization 802.11 backoff";
  * "802.11 cards deviate from standard measurement".

## Snowballing

Backward (the references) and forward (the citing works, from OpenAlex) from the anchors:

| anchor | venue, date | DOI |
|---|---|---|
| Bianchi | JSAC, 2000 | 10.1109/49.840210 |
| Kumar, Altman, Miorandi, Goyal | IEEE/ACM ToN, 2007 | 10.1109/TNET.2007.893091 |
| Ramaiyan, Kumar, Altman | ToN, 2008 | 10.1109/TNET.2007.911429 |
| Kong, Tsang, Bensaou, Gao | JSAC, 2004 | 10.1109/JSAC.2004.836019 |
| Robinson, Randhawa | JSAC, 2004 | 10.1109/JSAC.2004.826929 |
| Malone, Duffy, Leith | ToN, 2007 | 10.1109/TNET.2006.890136 |
| Felemban, Ekici | IEEE TWC, 2011 | 10.1109/TWC.2011.072511.101227 |
| Ma, Chen | IEEE TVT, 2008 | |
| Hassan, Vu, Sakurai | IEEE TVT, 2011 | 10.1109/TVT.2011.2162755 |
| Cagalj, Ganeriwal, Aad, Hubaux | INFOCOM, 2005 | 10.1109/INFCOM.2005.1498536 |
| Bianchi et al. | INFOCOM, 2007 | |
| Giustiniano, Malone, Leith, Papagiannaki | ToN, 2010 | 10.1109/TNET.2010.2051038 |

Missing DOIs are filled from Crossref when the anchor is logged.

## Inclusion and exclusion

* **Included:** a work that gives an analytical relation, or a measurement, that the matched model
  uses or must be compared with, for single-hop 802.11 (or CSMA/CA with slotted backoff).
* **Excluded:**
  * simulation-only work;
  * multi-hop and routing;
  * non-802.11 MACs, unless the relation is general CSMA/CA;
  * work whose relation is already in an earlier source of the list, which is the one cited.
* **Every candidate is logged** in `survey_log.csv`: source, the query or snowball that found it,
  the decision (included, excluded, duplicate) and the reason.

## Verification of each included source

* **DOI, authors, venue and publication date from Crossref** (arXiv identifier for preprints).
* **Each equation the model uses is read in the paper itself:**
  * open access where it exists (arXiv, author copies);
  * otherwise a PDF held locally, never committed, with a row in `docs/literature/HELD_LOCALLY.csv`
    and a line in `.gitignore` (the rule of 2026-10-07).
  * A source read only in abstract is listed but supplies no equation.
* **The equation is quoted with its number and page** in the survey table, so it can be checked.

## Prior work first

If a source already models what the matched model needs — heterogeneous broadcast DCF with
arbitrary backoff distributions and unequal fixed waits — the model adopts it, credits it, and
states only what it adds. That case stops the survey for a decision by Mohamed: how to frame what
is added.

## Output

* **`survey_log.csv`:** every candidate and its decision.
* **The survey table in the document:** source, date, question, what it gives, the equation
  quoted, and which equation of the matched model uses it.
* **`docs/literature/README.md` and `HELD_LOCALLY.csv`** updated for every source read.

## Where downloads go (Mohamed, 2026-11-30)

Every full text downloaded for this survey goes straight into `docs/literature/` (or its
`matched_survey/` folder, git-ignored), never the scratchpad: a reboot on 2026-11-29 wiped the
scratchpad's copies. Each file gets its row in `HELD_LOCALLY.csv` when it is saved.
