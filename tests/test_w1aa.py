"""W1aa (predictions/W1aa.md): the TP-Link as node 4 on the Pi 3 B+, a confirming preflight at
the tuned powers, then W1j's long run.

Known answers come from the committed data: the four unregistered tuning rounds of 2026-12-07
(`diagtp_2026-12-07_*`) for the preflight and the capture pair, and W1n s2 (the TP-Link on Blue 2,
scored by `dsss_w1i` on 2026-11-08) for the session scorer's crossings, ratio, background and V5.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "analysis"))

import dsss_w1aa as w1aa  # noqa: E402

PLANS = REPO / "experiments" / "channel24"
DIAG = REPO / "results" / "hw" / "channel24" / "diagtp_2026-12-07"
W1N_S2 = REPO / "results" / "hw" / "channel24" / "w1n_2026-11-08_s2" / "w1n_2026-11-08_s2_run"
START = {1: 600, 2: None, 3: 1100, 4: None}


def _round(name: str) -> Path:
    return DIAG / f"diagtp_2026-12-07_{name}"


def _windows(lines: list[str]) -> list[str]:
    return [ln for ln in lines if ln.strip() and not ln.startswith("#")]


# ----------------------------------------------------------------------------------- plans
def test_tune_plan_at_the_start_powers_is_the_committed_tuning_plan():
    want = (PLANS / "plan_tplink_pi_tune.txt").read_text()
    assert "\n".join(w1aa.tune_plan(START)) + "\n" == want


def test_plan_is_w1h_windows_with_the_powers_on_the_first():
    lines = w1aa.plan(w1aa.REGISTERED_POWERS)
    assert lines[0] == "# nodes: 1,2,3"        # the Pis' runner pings only these (as plan_w1h)
    got, src = _windows(lines), _windows((PLANS / "plan_w1h.txt").read_text().splitlines())
    assert len(got) == len(src) == 52
    assert [ln.split()[:4] for ln in got] == [ln.split()[:4] for ln in src]
    assert got[1:] == src[1:]
    assert got[0].endswith(" 25 1:600,2:auto,3:900,4:auto")


def test_tracked_plans_are_the_registered_powers_generated():
    p = w1aa.REGISTERED_POWERS
    assert (PLANS / "plan_w1aa.txt").read_text() == "\n".join(w1aa.plan(p)) + "\n"
    assert (PLANS / "plan_w1aa_preflight.txt").read_text() == "\n".join(w1aa.tune_plan(p)) + "\n"


def test_registered_powers_are_the_tuned_step():
    assert w1aa.REGISTERED_POWERS == {1: 600, 2: None, 3: 900, 4: None}


def test_the_tplink_power_cannot_be_asked():
    with pytest.raises(ValueError, match="node 4"):
        w1aa.check_powers({1: 600, 2: None, 3: 900, 4: 1000})
    with pytest.raises(ValueError, match="nodes"):
        w1aa.check_powers({1: 600, 2: None, 3: 900})


# --------------------------------------------------------------------- the preflight verdict
def _rows(spread_ok: bool = True, **fail: str) -> list[dict]:
    rows = [{"check": c, "what": w, "held": True, "note": ""}
            for c, w in ((1, "rate check"), (2, "TP-Link rate check"), (3, "V6"),
                         (4, "complete"), (5, "under-voltage"), (7, "links"))]
    rows.append({"check": 6, "what": "spread", "held": spread_ok, "note": ""})
    for what, note in fail.items():
        r = next(r for r in rows if r["what"] == what)
        r["held"], r["note"] = False, note
    return rows


def test_decide_go_needs_every_row():
    assert w1aa.decide(_rows()) == "GO"


def test_decide_abort_only_when_the_spread_alone_fails():
    assert w1aa.decide(_rows(spread_ok=False)) == "ABORT"


def test_decide_a_validity_failure_is_no_go_whatever_the_spread():
    assert w1aa.decide(_rows(V6="")) == "NO-GO"
    assert w1aa.decide(_rows(spread_ok=False, V6="")) == "NO-GO"
    assert w1aa.decide(_rows(links="")) == "NO-GO"


def test_decide_retry_when_a_pi_is_sender_limited_and_the_setup_held():
    # W1t's RETRY rule (F129): the links and the spread may fail with it
    limited = "sender-limited: faster than 1 Mb/s (F129)"
    assert w1aa.decide(_rows(**{"rate check": limited})) == "RETRY"
    assert w1aa.decide(_rows(spread_ok=False, links="", **{"rate check": limited})) == "RETRY"
    assert w1aa.decide(_rows(V6="", **{"rate check": limited})) == "NO-GO"
    assert w1aa.decide(_rows(**{"rate check": "outside the band"})) == "NO-GO"
    assert w1aa.decide(_rows(**{"rate check": limited, "TP-Link rate check": ""})) == "NO-GO"


def test_the_spread_limit_is_the_long_runs_gate_inclusive():
    assert w1aa.SPREAD_MAX == 1.5
    at = w1aa.spread_row({1: 0.25, 2: 0.375, 3: 0.3, 4: 0.3})          # exactly 1.5
    over = w1aa.spread_row({1: 0.25, 2: 0.3750001, 3: 0.3, 4: 0.3})
    assert at["measured"] == 1.5 and at["held"] is True
    assert over["held"] is False


# ------------------------------------------------- the preflight on the four tuning rounds
@pytest.mark.parametrize("name, powers, spread", [
    ("p1", START, 1.425),
    ("t2", {1: 600, 2: None, 3: 1000, 4: None}, 1.273),
    ("t3", {1: 600, 2: None, 3: 900, 4: None}, 1.178),
])
def test_preflight_go_on_the_rounds_that_held_every_check(name, powers, spread):
    rows, verdict = w1aa.preflight(_round(name), powers)
    assert verdict == "GO"
    assert [r for r in rows if not r["held"]] == []
    assert w1aa.spread_of(rows) == spread


def test_preflight_s2_is_no_go_on_v6_alone():
    # s2 was launched asking the Pi 3 for 10 dBm; the plan it ran still held 11 (the wrapper bug)
    rows, verdict = w1aa.preflight(_round("s2"), {1: 600, 2: None, 3: 1000, 4: None})
    assert verdict == "NO-GO"
    failed = [r for r in rows if not r["held"]]
    assert [(r["what"], r["group"]) for r in failed] == [
        ("power 10 dBm, then the restore (V6)", w1aa.BOARDS[3])]
    assert w1aa.spread_of(rows) == 1.345             # reported either way


def test_preflight_rows_name_the_tplink_not_the_b_plus_chip():
    rows, _ = w1aa.preflight(_round("t3"), {1: 600, 2: None, 3: 900, 4: None})
    text = " ".join(str(v) for r in rows for v in r.values())
    assert "BCM4345/6)" not in text.replace(w1aa.BOARDS[1], "").replace(w1aa.BOARDS[2], "")
    assert "Blue 2" not in text
    assert w1aa.BOARDS[4] in text


def test_preflight_checks_cover_node_4_and_the_three_pis():
    rows, _ = w1aa.preflight(_round("t3"), {1: 600, 2: None, 3: 900, 4: None})
    what = [r["what"] for r in rows]
    assert sum(w == "rate check" for w in what) == 4
    assert sum(w.endswith("(V3)") for w in what) == 3
    assert sum(w.endswith("(V6)") for w in what) == 3
    assert sum(w.startswith("alone, every receiver") for w in what) == 4
    for must in ("node 4 joined the Pis' cell", "node 4 rate fixed at join",
                 "no throttle bit on any board (V1)", "frame burst 0 before and after (V4)",
                 "every window complete", "node 4's rules in every window",
                 "four G31 windows usable", "no window under-voltage"):
        assert must in what, must


# -------------------------------------------------------------------- the capture pair
@pytest.mark.parametrize("name, tp_dbm, pi3_dbm, tp_loss, pi3_loss", [
    ("p1", -56, -60, 9.33, 6.25),
    ("s2", -56, -63, 9.40, 6.87),
    ("t2", -57, -65, 9.32, 7.14),
    ("t3", -57, -68, 8.90, 7.17),
])
def test_capture_pair_at_pi_b_missed_in_every_round(name, tp_dbm, pi3_dbm, tp_loss, pi3_loss):
    row = w1aa.capture_pair(_round(name))
    assert (row["tplink_dbm"], row["pi3_dbm"]) == (tp_dbm, pi3_dbm)
    assert (row["tplink_loss_pct"], row["pi3_loss_pct"]) == (tp_loss, pi3_loss)
    assert row["group"] == "missed"           # louder by >= 4 dB, yet losing more at pi-B
    assert row["held"] is True                # the registered prediction is a miss again


def test_capture_pair_without_signal_readings_is_not_available():
    row = w1aa.capture_pair(W1N_S2)            # the Blue 2 kit wrote no rssi files
    assert row["group"] == "not available" and row["held"] == "not determined"


def test_capture_rule_status_is_by_the_4_db_rule():
    assert w1aa.capture_status(-56, -60, 0.0933, 0.0625) == "missed"
    assert w1aa.capture_status(-56, -60, 0.05, 0.0625) == "held"
    assert w1aa.capture_status(-58, -60, 0.0933, 0.0625) == "no prediction (under 4 dB)"
    assert w1aa.capture_status(-64, -58, 0.0933, 0.0625) == "held"


# ----------------------------------------------------- the session scorer on W1n s2's data
@pytest.fixture(scope="module")
def w1n_s2():
    return w1aa.score(W1N_S2, {1: 500, 2: None, 3: 1100, 4: None})


def _one(rows: list[dict], what: str, group: str | None = None) -> dict:
    found = [r for r in rows if r["what"] == what and (group is None or r["group"] == group)]
    assert len(found) == 1, (what, group, found)
    return found[0]


def test_score_reproduces_w1n_s2_crossings_and_ratio(w1n_s2):
    _, rows = w1n_s2
    assert _one(rows, "crossing", "AUTHBC")["measured"] == 31.108
    assert _one(rows, "crossing", "per-record")["measured"] == 9.434
    assert _one(rows, "ratio")["measured"] == 3.2973


def test_score_reproduces_w1n_s2_background_and_v5(w1n_s2):
    _, rows = w1n_s2
    assert _one(rows, "background (V2)")["measured"] == 0.004356
    assert _one(rows, "senders within 1.5x (V5)")["measured"] == 1.495


def test_score_gate_on_w1n_s2(w1n_s2):
    _, rows = w1n_s2
    gate = _one(rows, "gate (decides whether this run is the session)")
    assert gate["measured"] == 1.41 and gate["group"] == "GO"


def test_score_rate_checks_and_repeatability_on_w1n_s2(w1n_s2):
    _, rows = w1n_s2
    marks = [r for r in rows if r["what"].startswith("rate check ")]
    assert len(marks) == 8 and all(m["held"] is True for m in marks)
    tp = _one(rows, "TP-Link rate checks (reading c)")
    assert tp["measured"] == "1969.6 | 1965.3" and tp["group"] == "within 1960-1980 us"
    rep = _one(rows, "repeatability (W1aa-6)")
    assert (rep["band_lo"], rep["band_hi"]) == (3.116, 3.444)


def test_score_reads_validity_for_the_w1t_kit_only(w1n_s2):
    # W1n s2 predates the W1t kit (no session.log on the Pis, no throttle fields): the session is
    # VOID under W1aa's validity rows, and its scored rows say so rather than drop them
    _, rows = w1n_s2
    assert _one(rows, "session")["group"] == "VOID"
    assert str(_one(rows, "ratio")["held"]).startswith("void (session)")
