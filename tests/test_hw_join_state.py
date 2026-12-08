"""J1's scorer (`analysis/hw_join_state.py`, predictions/J1.md): the plan and its join blocks, the
registered classes and verdicts on synthetic joins, the driver-read parsers against node 4's runner,
the runner's schedule against the Pis', and the known answers on the six committed sessions F148
read (every short-session G31 window high, every run window low)."""
from __future__ import annotations

import json
import math
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "analysis"), str(REPO / "src")]
import hw_join_state as js  # noqa: E402

RUNNER4 = REPO / "hw" / "channel" / "run_window_plan_tplink_pi.sh"
RUNNER_PI = REPO / "hw" / "channel" / "run_window_plan2.sh"
H = REPO / "results" / "hw" / "channel24"
SHORT = [H / "diagtp_2026-12-07" / f"diagtp_2026-12-07_{s}" for s in ("p1", "s2", "t2", "t3")] + [
    H / "w1aa_2026-12-07" / "w1aa_2026-12-07_pre1"]
RUN = H / "w1aa_2026-12-07" / "w1aa_2026-12-07_run"


class TestPlan:
    def test_the_committed_plan_is_the_generated_one(self) -> None:
        assert js.PLAN.read_text() == js.plan_text()

    def test_six_joins_each_with_two_probe_windows(self) -> None:
        blocks = js.join_blocks(js.plan_text())
        assert [[k for k, _ in b] for b in blocks] == [[4, 5], [8, 9], [12, 13], [16, 17],
                                                       [20, 21], [24, 25]]
        assert blocks[0] == [(4, "04_G31_125fps"), (5, "05_G31_125fps")]

    def test_the_powers_ride_on_r1_only(self) -> None:
        lines = [ln for ln in js.plan_text().splitlines() if not ln.startswith("#")]
        assert lines[0] == "R1 600 145 1 25 1:600,2:auto,3:900,4:auto"
        assert all(len(ln.split()) == 4 for ln in lines[1:])
        assert all(ln == "J 50 145 0" for ln in lines if ln.startswith("J"))


class TestRegisteredClasses:
    @pytest.mark.parametrize(("same", "waiting", "want"), [
        (59, 59, "unclassed"), (27, 60, "high"), (26, 60, "low"), (0, 200, "low"),
        (200, 200, "high")])
    def test_window_class(self, same: int, waiting: int, want: str) -> None:
        assert js.classify_share(same, waiting) == want

    @pytest.mark.parametrize(("states", "want"), [
        (["low", "low"], "low"), (["high", "high"], "high"), (["low", "high"], "changed"),
        (["high", "unclassed"], "unclassed"), ([], "unclassed")])
    def test_join_state(self, states: list[str], want: str) -> None:
        assert js.join_state(states) == want


class TestLevelVerdict:
    def test_a_mixed_cell_means_set_at_the_join(self) -> None:
        v = {"s1": ["high"] * 5 + ["low"], "s2": ["high"] * 6, "s3": ["high"] * 6}
        assert js.level_verdict(v) == "set at the TP-Link's join"

    def test_uniform_cells_that_differ_mean_set_per_cell(self) -> None:
        v = {"s1": ["low"] * 6, "s2": ["high"] * 6, "s3": ["high"] * 6}
        assert js.level_verdict(v) == "set per cell"

    def test_one_state_everywhere_gives_the_bound(self) -> None:
        v = {"s1": ["high"] * 6, "s2": ["high"] * 6, "s3": ["high"] * 6}
        assert js.level_verdict(v) == ("not separated: all 18 joins high; the low state's rate "
                                       "per join ≤ 0.153 (one-sided 95%)")

    def test_changed_and_unclassed_joins_do_not_count(self) -> None:
        v = {"s1": ["high"] * 4 + ["changed", "unclassed"], "s2": ["high"] * 4,
             "s3": ["low"] * 3}
        assert js.level_verdict(v).startswith("no verdict: 11 usable joins")

    def test_zero_event_bound(self) -> None:
        assert js.zero_event_bound(18) == pytest.approx(0.15332, abs=1e-5)
        assert js.zero_event_bound(1) == pytest.approx(0.95)


class TestTracks:
    @staticmethod
    def _windows(values: dict[str, tuple[str, float]]) -> list[tuple[str, str, float]]:
        return [(j, st, v) for j, (st, v) in values.items() for _ in range(2)]

    def test_a_setting_that_takes_one_value_per_state_tracks_it(self) -> None:
        joins = {f"j{i}": ("low", 0x2B) if i < 2 else ("high", 0x32) for i in range(6)}
        t = js.tracks(self._windows(joins))
        assert t["tracks"] and t["separates"]
        assert t["perm_p"] == pytest.approx(1 / math.comb(6, 2))
        assert t["perm_kind"] == "exhaustive 15"

    def test_one_low_join_is_not_enough(self) -> None:
        joins = {f"j{i}": ("low", 1.0) if i == 0 else ("high", 2.0) for i in range(6)}
        t = js.tracks(self._windows(joins))
        assert t["separates"] and not t["tracks"]

    def test_overlapping_values_do_not_separate(self) -> None:
        joins = {"a": ("low", 1.0), "b": ("low", 3.0), "c": ("high", 2.0), "d": ("high", 4.0)}
        assert not js.tracks(self._windows(joins))["separates"]

    def test_unreadable_values_are_left_out(self) -> None:
        assert js.separates([1.0, math.nan], [2.0])
        assert not js.separates([math.nan], [2.0])


class TestDriverReads:
    def test_the_runner_reads_the_named_registers(self) -> None:
        m = re.search(r'^READ_REGS="([^"]*)"', RUNNER4.read_text(), re.M)
        assert m is not None
        assert tuple(f"0x{a.split(':')[0]}" for a in m.group(1).split()) == js.NAMED[:11]

    def test_a_runner_line_is_parsed(self, tmp_path: Path) -> None:
        regs = {n: "0xa432" for n in js.NAMED[:11]} | {"0x508": "0x5ea42b", "0xa0a": "error"}
        lines = [{"tag": "04_G31_125fps", "when": w, "t": "1.0", "node": 4, "regs": regs,
                  "peers": "d8:3a:dd:16:a7:33,e4:5f:01:67:5f:43", "turbo": "Enable"}
                 for w in ("6s", "13s", "19s")]
        lines[1] = lines[1] | {"regs": regs | {"0x508": "0xa432"}, "peers": ""}
        p = tmp_path / "drv_node4.jsonl"
        p.write_text("".join(json.dumps(x) + "\n" for x in lines))
        med = js.window_medians(js.drv_reads(p)["04_G31_125fps"])
        assert med["0x508"] == 0x5EA42B and med["0x500"] == 0xA432
        assert med["peers"] == 2 and med["turbo"] == 1
        assert math.isnan(med["0xa0a"])

    def test_a_missing_file_reads_as_nothing(self, tmp_path: Path) -> None:
        assert js.drv_reads(tmp_path / "none.jsonl") == {}

    def test_a_register_dump(self) -> None:
        text = ("======= MAC REG =======\n"
                "0x0500 0x002f3232  0x0000a432  0x0000a432  0x0000a432 \n"
                "0x0510 0x00000000  0x0a0a0a0a  0x00000000  0x14000000 \n")
        regs = js.dump_registers(text)
        assert regs[0x500] == 0x2F3232 and regs[0x508] == 0xA432 and regs[0x514] == 0x0A0A0A0A
        assert regs[0x51C] == 0x14000000 and len(regs) == 8


class TestRunner:
    def test_node4s_runner_parses(self) -> None:
        subprocess.run(["bash", "-n", str(RUNNER4)], check=True)

    def test_its_schedule_is_the_pis_line_for_line(self) -> None:
        start = "1796700000"

        def dry(*cmd: str) -> list[str]:
            out = subprocess.run(["bash", *cmd], check=True, capture_output=True, text=True,
                                 env={"DRY": "1", "PATH": "/usr/bin:/bin"}).stdout
            return [" ".join(ln.split()[:13]) for ln in out.splitlines() if ln.startswith("window")]

        pis = dry(str(RUNNER_PI), "1", start, str(js.PLAN))
        n4 = dry(str(RUNNER4), start, str(js.PLAN))
        assert len(pis) == 26 and n4 == pis

    def test_rejoins_are_the_first_j_of_each_pair(self) -> None:
        out = subprocess.run(["bash", str(RUNNER4), "0", str(js.PLAN)], check=True,
                             capture_output=True, text=True,
                             env={"DRY": "1", "PATH": "/usr/bin:/bin"}).stdout
        acts = [ln.split()[-1] for ln in out.splitlines() if ln.startswith("window")]
        assert acts[:8] == ["rx", "rx", "rx", "rx+tx", "rx+tx", "rx+tx", "rejoin", "idle"]
        assert acts.count("rejoin") == js.REJOINS and acts.count("idle") == js.REJOINS


# ---- known answers: the six sessions F148 read ---------------------------------------------
@pytest.fixture(scope="module")
def known() -> dict[tuple[str, str], dict]:
    return {(s.name, t): js.window_state(s, t) for s in [*SHORT, RUN]
            for t in js.ho.tags(s, js.PROBE)}


def test_every_short_session_window_is_high_and_every_run_window_low(known: dict) -> None:
    assert len(known) == 24
    for (session, _), st in known.items():
        assert st["state"] == ("low" if session == RUN.name else "high")
        assert st["waiting_b"] >= js.MIN_WAITING


@pytest.mark.parametrize(("session", "tag", "same", "waiting"), [
    ("diagtp_2026-12-07_p1", "04_G31_125fps", 85, 108),
    ("diagtp_2026-12-07_t3", "06_G31_125fps", 77, 125),       # the lowest high window
    ("w1aa_2026-12-07_run", "04_G31_125fps", 24, 137),
    ("w1aa_2026-12-07_run", "06_G31_125fps", 20, 133)])
def test_pinned_counts(known: dict, session: str, tag: str, same: int, waiting: int) -> None:
    st = known[(session, tag)]
    assert (st["same_b"], st["waiting_b"]) == (same, waiting)


def test_the_gap_between_the_states(known: dict) -> None:
    short = [st["share_b"] for (s, _), st in known.items() if s != RUN.name]
    run = [st["share_b"] for (s, _), st in known.items() if s == RUN.name]
    assert min(short) == pytest.approx(77 / 125) and max(run) == pytest.approx(28 / 122)
    assert max(run) < js.LOW_BELOW <= min(short)


def test_pooled_shares_match_f148(known: dict) -> None:
    def pooled(name: str) -> float:
        rows = [st for (s, _), st in known.items() if s == name]
        return sum(r["same_b"] for r in rows) / sum(r["waiting_b"] for r in rows)
    assert pooled("diagtp_2026-12-07_p1") == pytest.approx(389 / 480)
    assert pooled(RUN.name) == pytest.approx(94 / 507)


# ---- J1's outcome (predictions/J1.md, F149): the committed sessions re-score to the committed rows
J1 = [H / "j1_2026-12-08" / f"j1_2026-12-08_{s}" for s in ("s1", "s2", "s3")]
J1_CSV = REPO / "results" / "raw" / "j1_2026-12-08.csv"


@pytest.fixture(scope="module")
def j1_rows() -> list[dict]:
    plan = js.PLAN.read_text()
    return [r for s in J1 for r in js.score_session(s, plan)]


def test_j1_rescores_to_the_committed_rows(j1_rows: list[dict], tmp_path: Path) -> None:
    out = tmp_path / "j1.csv"
    js._write(out, j1_rows, " ".join(s.name for s in J1))

    def body(p: Path) -> list[list[str]]:   # the '#' header carries the machine; the rows must not
        return [ln.split(",") for ln in p.read_text().splitlines() if not ln.startswith("#")]

    def same(a: str, b: str) -> bool:
        # Counts, classes and verdict fields must match exactly. Times come through the clock maps'
        # np.polyfit, whose last bits differ between numpy builds (CI 2.5.5 vs 2.5.0 differed by
        # ~1e-11 relative in gap_p10/p50, 2026-12-08); so a float field matches to 1e-9 relative.
        if a == b:
            return True
        try:
            return "." in a + b and float(a) == pytest.approx(float(b), rel=1e-9)
        except ValueError:
            return False

    got, want = body(out), body(J1_CSV)
    assert len(got) == len(want) and got[0] == want[0]
    bad = [(i, k, a, b) for i, (r, w) in enumerate(zip(got, want, strict=True))
           for k, (a, b) in enumerate(zip(r, w, strict=True)) if not same(a, b)]
    assert not bad, bad[:5]


def test_j1_verdict(j1_rows: list[dict]) -> None:
    v = js.verdicts(j1_rows)
    assert len(j1_rows) == 36 and all(r["usable"] for r in j1_rows)
    assert v["level"] == ("not separated: all 18 joins high; the low state's rate per join "
                          "≤ 0.153 (one-sided 95%)")
    assert v["changed_joins"] == 0
    assert not any(t["tracks"] for t in v["tracking"].values())


@pytest.mark.parametrize(("session", "tag", "same", "waiting"), [
    ("j1_2026-12-08_s1", "21_G31_125fps", 64, 114),     # the lowest window
    ("j1_2026-12-08_s3", "04_G31_125fps", 93, 111)])
def test_j1_pinned_counts(j1_rows: list[dict], session: str, tag: str, same: int,
                          waiting: int) -> None:
    r = next(r for r in j1_rows if r["session"] == session and r["window"] == tag)
    assert (r["same_b"], r["waiting_b"]) == (same, waiting)
