"""J2's scorer (`analysis/hw_gain_pin.py`, predictions/J2.md): the plan and its balance, the label
parse, the effect's permutation and bootstrap on cases worked by hand, the registered verdicts,
node 4's pin hook against the Pis' schedule, and two known answers on J1's committed data: the
natural contrast by gain (d = 0.199) and the scorer's measures and gain check on J1's windows."""
from __future__ import annotations

import csv
import io
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "analysis"), str(REPO / "src")]
import hw_gain_pin as gp  # noqa: E402
import hw_join_state as js  # noqa: E402

RUNNER4 = REPO / "hw" / "channel" / "run_window_plan_tplink_pi.sh"
RUNNER_PI = REPO / "hw" / "channel" / "run_window_plan2.sh"
J1_CSV = REPO / "results" / "raw" / "j1_2026-12-08.csv"
J1_S1 = REPO / "results" / "hw" / "channel24" / "j1_2026-12-08" / "j1_2026-12-08_s1"


def _j1_rows() -> list[dict[str, str]]:
    text = "".join(ln for ln in J1_CSV.read_text().splitlines(True) if not ln.startswith("#"))
    return list(csv.DictReader(io.StringIO(text)))


Windows = list[tuple[str, int, float]]


def _windows(by_session: dict[str, tuple[list[float], list[float]]]) -> Windows:
    """(session, value, measure) from {session: (P56 measures, P59 measures)}."""
    return [(s, v, m) for s, (lo, hi) in by_session.items()
            for v, ms in ((gp.LOW, lo), (gp.HIGH, hi)) for m in ms]


class TestPlan:
    def test_the_committed_plan_is_the_generated_one(self) -> None:
        assert gp.PLAN.read_text() == gp.plan_text()

    def test_j1s_link_check_and_powers_then_two_natural_windows(self) -> None:
        lines = [ln for ln in gp.plan_text().splitlines() if not ln.startswith("#")]
        assert lines[:6] == ["R1 600 145 1 25 1:600,2:auto,3:900,4:auto", "R2 600 145 2",
                             "R3 600 145 3", "R4 600 145 4", "G31 125 145 1,2,3,4",
                             "G31 125 145 1,2,3,4"]
        assert len(lines) == 22 and all(ln.endswith(" 125 145 1,2,3,4") for ln in lines[4:])

    def test_eight_windows_per_value_balanced_against_linear_drift(self) -> None:
        pins = [pin for _, pin in gp.scored_windows(gp.plan_text())][2:]
        assert len(pins) == 16
        for v in (gp.LOW, gp.HIGH):
            pos = [i for i, p in enumerate(pins) if p == v]
            assert len(pos) == 8 and sum(pos) == sum(range(16)) // 2

    def test_scored_windows_are_the_natural_and_pinned_ones(self) -> None:
        got = gp.scored_windows(gp.plan_text())
        assert got[:4] == [("04_G31_125fps", None), ("05_G31_125fps", None),
                           ("06_P56_125fps", 56), ("07_P59_125fps", 59)]
        assert got[-1] == ("21_P59_125fps", 59)


class TestLabels:
    @pytest.mark.parametrize(("label", "want"), [("P56", 56), ("P59", 59), ("P7", 7),
                                                 ("G31", None), ("P", None), ("P5x", None),
                                                 ("R1", None), ("J", None), ("xP56", None)])
    def test_pinned_value(self, label: str, want: int | None) -> None:
        assert gp.pinned_value(label) == want


class TestEffect:
    def test_one_session_exhaustive_by_hand(self) -> None:
        # Six relabellings of four windows; d over them: -0.2 -0.1 0 0 0.1 0.2; observed 0.2.
        e = gp.effect(_windows({"s": ([0.1, 0.2], [0.3, 0.4])}))
        assert e["d"] == pytest.approx(0.2) and e["perm_kind"] == "exhaustive 6"
        assert e["p"] == pytest.approx(1 / 6) and e["p_mirror"] == 1.0

    def test_labels_are_permuted_within_sessions_only(self) -> None:
        # Within sessions: 2 x 2 relabellings, d = -0.25, 0.15, -0.15, 0.25 -> p = 1/4. Pooled
        # across sessions it would be 6 relabellings and p = 2/6.
        e = gp.effect(_windows({"a": ([0.1], [0.2]), "b": ([0.5], [0.9])}))
        assert e["d"] == pytest.approx(0.25) and e["perm_kind"] == "exhaustive 4"
        assert e["p"] == pytest.approx(0.25)

    def test_the_bootstrap_resamples_within_session_and_value(self) -> None:
        # Constant cells: every resample gives the same d, so the interval is the point.
        e = gp.effect(_windows({"a": ([0.1] * 3, [0.3] * 3), "b": ([0.2] * 3, [0.4] * 3)}))
        assert e["ci_lo"] == pytest.approx(0.2) and e["ci_hi"] == pytest.approx(0.2)

    def test_drawn_p_at_its_floor_and_reproducible(self) -> None:
        rng = np.random.default_rng(1)
        w = _windows({s: (list(0.05 + 0.01 * rng.random(8)), list(0.25 + 0.01 * rng.random(8)))
                      for s in ("s1", "s2", "s3")})
        e = gp.effect(w)
        assert e["perm_kind"] == f"{gp.PERM_DRAWS} draws"
        assert e["p"] == 1 / (gp.PERM_DRAWS + 1) and e["p_mirror"] == 1.0
        assert gp.effect(w) == e

    def test_empty_and_one_sided_inputs_give_no_effect(self) -> None:
        for w in ([], _windows({"s": ([0.1, 0.2], [])})):
            e = gp.effect(w)
            assert math.isnan(e["d"]) and gp.verdict(e).startswith("no verdict")


class TestVerdict:
    @staticmethod
    def _e(d: float, p: float = 0.5, p_mirror: float = 0.5, ci: tuple[float, float] = (-1, 1),
           n: tuple[int, int] = (24, 24)) -> dict[str, float]:
        return {"n_low": n[0], "n_high": n[1], "d": d, "p": p, "p_mirror": p_mirror,
                "ci_lo": ci[0], "ci_hi": ci[1]}

    def test_sets(self) -> None:
        assert gp.verdict(self._e(0.10, p=0.01)) == "the gain sets the shift"
        assert gp.verdict(self._e(0.0999, p=0.001)) != "the gain sets the shift"
        assert gp.verdict(self._e(0.2, p=0.0101)) == "not decided"

    def test_reversed(self) -> None:
        assert gp.verdict(self._e(-0.10, p_mirror=0.01, ci=(-0.2, 0.0))) == "reversed"

    def test_does_not(self) -> None:
        assert gp.verdict(self._e(0.01, ci=(-0.02, 0.0999))) == "the gain does not set it"
        assert gp.verdict(self._e(0.01, ci=(-0.02, 0.10))) == "not decided"

    def test_too_few_valid_windows(self) -> None:
        assert gp.verdict(self._e(0.3, p=1e-4, n=(12, 11))).startswith("no verdict: 12 valid P56")
        assert gp.verdict(self._e(0.3, p=1e-4, n=(12, 12))) == "the gain sets the shift"

    def test_every_verdict_has_its_words(self) -> None:
        for v in ("the gain sets the shift", "the gain does not set it", "reversed",
                  "not decided"):
            assert v in gp.VERDICT_WORDS
        assert "EDCCA threshold tied to it" in gp.VERDICT_WORDS["the gain sets the shift"]

    def test_synthetic_sessions_reach_the_two_registered_outcomes(self) -> None:
        rng = np.random.default_rng(2)

        def arm(level: float) -> list[float]:
            return list(level + 0.03 * rng.standard_normal(8))

        late = gp.effect(_windows({s: (arm(0.07), arm(0.27)) for s in ("s1", "s2", "s3")}))
        flat = gp.effect(_windows({s: (arm(0.27), arm(0.27)) for s in ("s1", "s2", "s3")}))
        assert gp.verdict(late) == "the gain sets the shift"
        assert gp.verdict(flat) == "the gain does not set it"


class TestDriverReads:
    def test_in_window_takes_the_6_13_19_s_reads_not_the_pin_line(self) -> None:
        lines = [{"when": "pin", "regs": {"0xc50": "0x3b"}},
                 {"when": "6s", "regs": {"0xc50": "0x38"}},
                 {"when": "19s", "regs": {"0xc50": "error"}}]
        got = gp.in_window(lines, "0xc50")
        assert got[0] == 56.0 and math.isnan(got[1]) and math.isnan(got[2])

    def test_rssi_mid_reads_a_missing_reading_as_nan(self, tmp_path: Path) -> None:
        p = tmp_path / "rssi_node4.jsonl"
        p.write_text(json.dumps({"tag": "06_P56_125fps", "when": "mid", "peers": {
            "10.0.0.1": {"mac": "x", "rssi": "-41"},
            "10.0.0.3": {"mac": "y", "rssi": "error: no reading"}}}) + "\n")
        got = gp.rssi_mid(p)["06_P56_125fps"]
        assert got[1] == -41.0 and math.isnan(got[3])


class TestRunner:
    @staticmethod
    def _dry(*cmd: str) -> list[str]:
        out = subprocess.run(["bash", *cmd], check=True, capture_output=True, text=True,
                             env={"DRY": "1", "PATH": "/usr/bin:/bin"}).stdout
        return [ln for ln in out.splitlines() if ln.startswith("window")]

    def test_its_schedule_is_the_pis_and_it_pins_the_p_windows(self) -> None:
        start = "1796700000"
        pis = self._dry(str(RUNNER_PI), "1", start, str(gp.PLAN))
        n4 = self._dry(str(RUNNER4), start, str(gp.PLAN))
        assert len(pis) == 22 and [" ".join(ln.split()[:13]) for ln in n4] == [
            " ".join(ln.split()[:13]) for ln in pis]
        pins = [int(m.group(1)) if (m := re.search(r" pin (\d+) ", ln)) else None for ln in n4]
        assert pins == [None] * 6 + [p for _, p in gp.scored_windows(gp.plan_text())][2:]
        assert all(ln.split()[-1] in ("rx", "rx+tx") for ln in n4)

    def test_it_resumes_dig_only_while_holding_a_pin(self) -> None:
        # A resume with no earlier pause writes a stale stored gain (possibly 0).
        text = RUNNER4.read_text()
        resumes = [ln for ln in text.splitlines()
                   if "pause 0 3 1" in ln and not ln.lstrip().startswith("#")]
        assert resumes and all('[ -n "$PIN_HELD" ]' in ln for ln in resumes)

    def test_it_reads_the_edcca_thresholds(self) -> None:
        m = re.search(r'^EXTRA_REGS="([^"]*)"', RUNNER4.read_text(), re.M)
        assert m and "c4c:4" in m.group(1).split()


# ---- known answers on J1's committed data ----------------------------------------------------
class TestJ1KnownAnswers:
    def test_the_natural_contrast_by_gain(self) -> None:
        # J1's 36 windows, gain 59 against 56-58 (F149): 8 against 28. s3 has no window at 59, so
        # the relabellings are C(12,2) x C(12,6) = 60 984, and the observed one is the extreme.
        w = [(r["session"], gp.HIGH if float(r["drv_0xc50"]) == 59 else gp.LOW,
              int(r["deferred_b"]) / int(r["waiting_b"])) for r in _j1_rows()]
        e = gp.effect(w)
        assert (e["n_low"], e["n_high"], e["perm_kind"]) == (28, 8, "exhaustive 60984")
        assert e["d"] == pytest.approx(0.19906109547570539, rel=1e-9)
        assert e["p"] == 1 / 60984 and e["p_mirror"] == 1.0
        assert 0.16 < e["ci_lo"] < e["d"] < e["ci_hi"] < 0.24
        assert gp.D_MIN == pytest.approx(e["d"] / 2, abs=0.001)

    def test_the_scorer_reproduces_j1s_measures_and_checks_the_gain(self) -> None:
        rows = gp.score_session(J1_S1, js.PLAN.read_text())
        ref = {r["window"]: r for r in _j1_rows() if r["session"] == J1_S1.name}
        assert [r["window"] for r in rows] == list(ref) and all(r["valid"] for r in rows)
        for r in rows:
            q = ref[r["window"]]
            assert r["measure"] == int(q["deferred_b"]) / int(q["waiting_b"])
            assert r["c50_13s"] == float(q["drv_0xc50"]) and r["pin_reads"] == 0
        st = js.window_state(J1_S1, "04_G31_125fps")
        meta = js.join_meta(J1_S1, 0)
        gains = [rows[0][f"c50_{w}"] for w in gp.READS]
        assert gains == [57.0] * 3
        assert gp.window_problems(J1_S1, "04_G31_125fps", 57, st, meta, gains) == []
        assert gp.window_problems(J1_S1, "04_G31_125fps", 56, st, meta, gains) == [
            "gain reads [57.0, 57.0, 57.0] (pin 56)"]


# ---- J2's outcome (predictions/J2.md, F150): the committed sessions re-score to the committed rows
J2 = [REPO / "results" / "hw" / "channel24" / "j2_2026-12-08" / f"j2_2026-12-08_{s}"
      for s in ("s1", "s2", "s3")]
J2_CSV = REPO / "results" / "raw" / "j2_2026-12-08.csv"


@pytest.fixture(scope="module")
def j2_rows() -> list[dict]:
    plan = gp.PLAN.read_text()
    return [r for s in J2 for r in gp.score_session(s, plan)]


def test_j2_rescores_to_the_committed_rows(j2_rows: list[dict], tmp_path: Path) -> None:
    out = tmp_path / "j2.csv"
    gp._write(out, j2_rows, " ".join(s.name for s in J2))

    def body(p: Path) -> list[list[str]]:   # the '#' header carries the machine; the rows must not
        return [ln.split(",") for ln in p.read_text().splitlines() if not ln.startswith("#")]

    def same(a: str, b: str) -> bool:
        # Counts, pins and validity exactly; floats to 1e-9 relative, since the clock maps'
        # np.polyfit differs in its last bits between numpy builds (J1, CI 2026-12-08).
        if a == b:
            return True
        try:
            return "." in a + b and float(a) == pytest.approx(float(b), rel=1e-9)
        except ValueError:
            return False

    got, want = body(out), body(J2_CSV)
    assert len(got) == len(want) == 55 and got[0] == want[0]
    bad = [(i, k, a, b) for i, (r, w) in enumerate(zip(got, want, strict=True))
           for k, (a, b) in enumerate(zip(r, w, strict=True)) if not same(a, b)]
    assert not bad, bad[:5]


def test_j2_verdict(j2_rows: list[dict]) -> None:
    assert len(j2_rows) == 54 and all(r["valid"] for r in j2_rows)
    e = gp.effect(gp.pinned(j2_rows))
    assert (e["n_low"], e["n_high"], e["perm_kind"]) == (24, 24, "20000 draws")
    assert e["d"] == pytest.approx(0.04985058696516273, rel=1e-9)
    assert e["p"] == 1 / (gp.PERM_DRAWS + 1) and e["p_mirror"] == 1.0
    assert 0.03 < e["ci_lo"] < e["d"] < e["ci_hi"] < gp.D_MIN
    assert gp.verdict(e) == "the gain does not set it"


def test_j2_the_start_gap_separates_by_pin(j2_rows: list[dict]) -> None:
    # Reported, not registered: every window held at 59 started later than every window at 56.
    p50 = {v: [r["gap_p50_us"] for r in j2_rows if r["pin"] == v] for v in (gp.LOW, gp.HIGH)}
    assert min(p50[gp.HIGH]) > max(p50[gp.LOW])
    assert 52.7 < min(p50[gp.HIGH]) and max(p50[gp.LOW]) < 51.2


@pytest.mark.parametrize(("session", "tag", "waiting", "deferred", "same_b"), [
    ("j2_2026-12-08_s2", "13_P59_125fps", 123, 13, 106),     # recounted via window_rows
    ("j2_2026-12-08_s3", "06_P56_125fps", 136, 7, 120)])
def test_j2_pinned_counts(j2_rows: list[dict], session: str, tag: str, waiting: int,
                          deferred: int, same_b: int) -> None:
    r = next(r for r in j2_rows if r["session"] == session and r["window"] == tag)
    assert (r["waiting_b"], r["deferred_b"], r["same_b"]) == (waiting, deferred, same_b)
