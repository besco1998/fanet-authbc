"""HS2 (predictions/HS2.md, `analysis/dsss_hs2.py`): the four-radio delivery curve below the
crossing.

The grid, the model column and the scored set against Mohamed's plan (§5.1, recomputed here); the
run plans; HS2-1's estimator (W1f-3's, unchanged) with a known answer on W1ac's run 1; the run
score and HS2-2's count.
"""
from __future__ import annotations

import csv
import statistics as st
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "analysis"), str(REPO / "src")]
import dsss_hs2 as hs2  # noqa: E402
import dsss_w1ab as ab  # noqa: E402
import dsss_w1ac as ac  # noqa: E402
import dsss_w1ad as ad  # noqa: E402
import hw_timing as ht  # noqa: E402

PLANS = REPO / "experiments" / "channel24"
RUNNER4 = REPO / "hw" / "channel" / "run_window_plan_tplink_pi.sh"
RUNNER_PI = REPO / "hw" / "channel" / "run_window_plan2.sh"
HW = REPO / "results" / "hw" / "channel24"
W1AC_RUN1 = HW / "w1ac_2026-12-09" / "w1ac_2026-12-09_run1"
W1AC_P = {1: 800, 2: None, 3: None, 4: None}
W1AB_RUN1 = HW / "w1ab_2026-12-09" / "w1ab_2026-12-09_run1"
W1AB_P = {1: 700, 2: None, 3: 1400, 4: None}
START = "1796700000"
# Mohamed's plan §5.1: board rate, u, model delivery (SE)
PLAN_5_1 = {"P3": (33.333, 0.226, 0.99850, 0.00019), "P4": (50.000, 0.340, 0.99709, 0.00024),
            "P5": (66.667, 0.453, 0.99447, 0.00027), "P6": (83.333, 0.566, 0.99140, 0.00027),
            "P7": (100.000, 0.679, 0.98564, 0.00034), "P8": (116.667, 0.792, 0.97601, 0.00040),
            "A10": (37.500, 0.287, 0.99768, 0.00019), "A13": (50.000, 0.383, 0.99670, 0.00025),
            "A16": (62.500, 0.478, 0.99425, 0.00029), "A19": (75.000, 0.574, 0.99095, 0.00031),
            "A22": (87.500, 0.670, 0.98650, 0.00037), "A25": (100.000, 0.766, 0.97937, 0.00037),
            "A28": (112.500, 0.861, 0.96551, 0.00038)}
SCORED = {"P5", "P6", "P7", "P8", "A16", "A19", "A22", "A25", "A28", "A29", "A30", "P9", "P9.25"}


def _windows(lines: list[str]) -> list[str]:
    return [ln for ln in lines if ln.strip() and not ln.startswith("#")]


def _dry(runner: Path, *args: str) -> list[str]:
    return subprocess.run(["bash", str(runner), *args], check=True, capture_output=True,
                          text=True, env={"DRY": "1", "PATH": "/usr/bin:/bin"}).stdout.splitlines()


@pytest.fixture(scope="module")
def predicted() -> dict[str, dict]:
    return {r["label"]: r for r in hs2.predict(workers=4)}


# ------------------------------------------------------------------------------------ grid
class TestTheGrid:
    def test_the_points_and_their_order(self) -> None:
        assert [hs2.w1f.label(*p) for p in hs2.order("L")] == ["A10", "P3", "A13", "P4", "A16",
                                                                "P5"]
        assert [hs2.w1f.label(*p) for p in hs2.order("M")] == ["A19", "P6", "A22", "P7", "A25",
                                                                "P8", "A28"]

    @pytest.mark.parametrize("label", sorted(PLAN_5_1))
    def test_rate_and_load_as_the_plan(self, label: str) -> None:
        d, n = hs2.point_of(label)
        assert hs2.w1f.board_rate(d, n) == pytest.approx(PLAN_5_1[label][0], abs=5e-4)
        assert hs2.w1f.offered_load(d, n) == pytest.approx(PLAN_5_1[label][1], abs=6e-4)

    def test_the_mapping_is_w1fs(self) -> None:
        # each board contends with the load of N - 1 nodes: (N - 1) / 3 x the per-node rate
        assert hs2.w1f.board_rate("per-record", 7) == 6 * 50.0 / 3
        assert hs2.w1f.board_rate("AUTHBC", 13) == 12 * 12.5 / 3


class TestTheModel:
    @pytest.mark.parametrize("label", sorted(PLAN_5_1))
    def test_within_two_standard_errors_of_the_plan(self, predicted: dict, label: str) -> None:
        r = predicted[label]
        assert abs(r["model"] - PLAN_5_1[label][2]) <= 2 * r["se"]

    def test_the_crossing_points_are_w1fs_model(self, predicted: dict) -> None:
        losses = {k: round(predicted[k]["model_loss"] * 100, 2) for k in ("A29", "A30", "P9",
                                                                          "P9.25")}
        assert losses == {"A29": 4.31, "A30": 5.69, "P9": 5.26, "P9.25": 6.69}

    def test_the_scored_set_is_the_rule(self, predicted: dict) -> None:
        assert {k for k, r in predicted.items() if r["scored"] == "yes"} == SCORED
        assert {k for k, r in predicted.items() if r["scored"] != "yes"} == {"P3", "P4", "A10",
                                                                            "A13"}
        # the rule, read on W1h's grid: A31 and P9.5 are at u >= 0.95
        assert hs2.w1f.offered_load("AUTHBC", 31) >= hs2.SCORE_MAX_U
        assert hs2.w1f.offered_load("per-record", 9.5) >= hs2.SCORE_MAX_U

    def test_the_band_is_w1f_3s(self, predicted: dict) -> None:
        assert hs2.BAND == (0.3, 1.4)
        for k in SCORED:
            r = predicted[k]
            assert r["band_lo"] == round(0.3 * r["model_loss"], 6)
            assert r["band_hi"] == round(1.4 * r["model_loss"], 6)

    def test_the_tracked_predictions_are_these(self, predicted: dict) -> None:
        with hs2.PREDICTIONS.open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(ln for ln in fh if not ln.startswith("#")))
        assert [r["label"] for r in rows] == list(predicted)
        for r in rows:
            p = predicted[r["label"]]
            assert float(r["model"]) == p["model"] and float(r["model_loss"]) == p["model_loss"]
            assert r["scored"] == p["scored"]


# ----------------------------------------------------------------------------------- plans
class TestPlans:
    @pytest.mark.parametrize("part,n", [("L", 42), ("M", 47)])
    def test_the_run_structure(self, part: str, n: int) -> None:
        w = _windows(hs2.run_plan(part))
        assert len(w) == n
        labels = [ln.split()[0] for ln in w]
        assert labels[:8] == ["R1", "R2", "R3", "R4"] + ["G31"] * 4
        assert labels[-4:] == ["R1", "R2", "R3", "R4"]
        body = labels[8:-4]
        pts = [hs2.w1f.label(*p) for p in hs2.order(part)]
        expect = []
        for i, p in enumerate(pts):
            expect += [p] * 4 + [f"B{i % 4 + 1}"]
        assert body == expect

    def test_the_first_window_carries_the_powers(self) -> None:
        w = _windows(hs2.run_plan("L", {1: 500, 2: None, 3: 1000, 4: None}))
        assert w[0] == "R1 600 145 1 25 1:500,2:auto,3:1000,4:auto"
        assert all(len(ln.split()) == 4 for ln in w[1:])

    def test_the_point_lines(self) -> None:
        w = _windows(hs2.run_plan("M"))
        assert "P6 83.333 118 1,2,3,4" in w and "A28 112.5 145 1,2,3,4" in w

    @pytest.mark.parametrize("part", ["L", "M", "preflight"])
    def test_every_plan_is_timed_and_watched(self, part: str) -> None:
        lines = hs2.PLAN_OF[part]()
        assert lines[0] == "# nodes: 1,2,3" and lines.count("# watch: 4") == 1
        assert "predictions/HS2.md" in lines[2]
        assert set(ht.timings(ab.text_of(lines)).values()) == {ab.TIMING}

    def test_the_preflight_is_w1ads_step(self) -> None:
        assert _windows(hs2.preflight_plan()) == _windows(ad.tune_plan())

    @pytest.mark.parametrize("part", ["L", "M", "preflight"])
    def test_tracked_plans_are_generated(self, part: str) -> None:
        assert hs2.PLAN_FILE[part].read_text() == ab.text_of(hs2.PLAN_OF[part]())

    @pytest.mark.parametrize("part", ["L", "M"])
    def test_the_runners_print_the_watch_and_one_schedule(self, part: str,
                                                          tmp_path: Path) -> None:
        plan = tmp_path / f"{part}.txt"
        plan.write_text(ab.text_of(hs2.run_plan(part)))
        pis, n4 = _dry(RUNNER_PI, "1", START, str(plan)), _dry(RUNNER4, START, str(plan))
        assert pis[0] == n4[0] == "watch 4"
        wp = [" ".join(ln.split()[:13]) for ln in pis if ln.startswith("window")]
        w4 = [" ".join(ln.split()[:13]) for ln in n4 if ln.startswith("window")]
        assert w4 == wp and len(w4) == len(_windows(hs2.run_plan(part)))


# --------------------------------------------------------------------------------- HS2-1
def _independent_loss(label: str) -> tuple[float, float]:
    """W1f-3's arithmetic from the committed per-window CSV, not through the module."""
    with (HW / "w1ac_2026-12-09_run1_windows.csv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(ln for ln in fh if not ln.startswith("#")))
    controls = [float(r["loss"]) for r in rows if r["label"] in ("B1", "B2", "B3", "B4")
                and r["power_ok"] == "True" and r["node4_ok"] == "True" and r["loss"] != ""]
    b = st.mean(controls)
    good = [1 - float(r["delivered_frac"]) for r in rows
            if r["label"] == label and r["usable"] == "True"]
    return st.mean(good) - b, b


class TestHS2Point:
    @pytest.mark.parametrize("label", ["A29", "A30", "P9", "P9.25"])
    def test_w1acs_points_through_the_estimator(self, label: str) -> None:
        windows = hs2.w1aa.window_rows(W1AC_RUN1)
        b, _ = hs2.background(windows)
        want, b_ind = _independent_loss(label)
        assert b == pytest.approx(b_ind, abs=1e-12)
        row = hs2.point_row(windows, label, b, hs2.registered(), valid=True)
        assert row["measured"] == round(want, 6)
        assert row["what"] == "HS2-1" and row["held"] is True     # 0.66-0.76x of the model

    def test_w1acs_a29_ratio(self) -> None:
        windows = hs2.w1aa.window_rows(W1AC_RUN1)
        b, _ = hs2.background(windows)
        row = hs2.point_row(windows, "A29", b, hs2.registered(), valid=True)
        assert row["note"].startswith("measured/model 0.75")

    def test_fewer_than_three_usable_is_not_scored(self) -> None:
        windows = [{"label": "P5", "usable": k < 2, "delivered_frac": 0.995} for k in range(4)]
        row = hs2.point_row(windows, "P5", 0.0, hs2.registered(), valid=True)
        assert row["held"] == "not scored (fewer than 3 usable windows)"
        assert hs2.counts_as_held(row) is False

    def test_a_reported_point_is_never_scored(self) -> None:
        windows = [{"label": "P3", "usable": True, "delivered_frac": 0.998} for _ in range(4)]
        row = hs2.point_row(windows, "P3", 0.0, hs2.registered(), valid=True)
        assert row["what"] == "point (reported)" and row["held"] == "reported"

    def test_a_void_session_voids_its_points(self) -> None:
        windows = [{"label": "P5", "usable": True, "delivered_frac": 0.995} for _ in range(4)]
        row = hs2.point_row(windows, "P5", 0.0, hs2.registered(), valid=False)
        assert str(row["held"]).startswith("void (session)")
        assert hs2.counts_as_held(row) is False


class TestHS2Count:
    def _rows(self, held: int) -> list[dict]:
        return [{"what": "HS2-1", "held": k < held} for k in range(13)]

    @pytest.mark.parametrize("held,ok", [(13, True), (11, True), (10, False), (0, False)])
    def test_at_least_eleven_of_thirteen(self, held: int, ok: bool) -> None:
        row = hs2.count_row(self._rows(held), all_valid=True)
        assert row["what"] == "HS2-2" and row["held"] is ok
        assert row["measured"] == f"{held}/13"

    def test_not_thirteen_rows_is_refused(self) -> None:
        with pytest.raises(ValueError):
            hs2.count_row(self._rows(5)[:12], all_valid=True)

    def test_a_void_session_leaves_it_undetermined(self) -> None:
        assert hs2.count_row(self._rows(13), all_valid=False)["held"] == \
            "not determined (a session is void)"


# --------------------------------------------------------------------------------- the run
class TestTheRunScore:
    def test_w1acs_run_1_as_an_hs2_run(self) -> None:
        # W1ac's plan read by HS2's run score: gate GO 1.268, valid without V5, its points read
        _, rows = hs2._score(W1AC_RUN1, W1AC_P, ac.plan(W1AC_P), ac.PLAN.name)
        assert rows[0]["group"] == "GO" and rows[0]["measured"] == 1.268
        head = next(r for r in rows if r["what"] == "session")
        assert head["group"] == "valid"
        assert not any("V5" in str(r["what"]) for r in rows)
        pts = {r["group"]: r for r in rows if r["what"] in ("HS2-1", "point (reported)")}
        assert set(pts) == {"A29", "A30", "P9", "P9.25"}      # the points HS2 has a model for
        assert all(r["held"] is True for r in pts.values())
        assert hs2.exit_of(rows) == 0

    def test_a_departure_is_stopped(self) -> None:
        _, rows = hs2._score(W1AB_RUN1, W1AB_P, ab.plan(W1AB_P), ab.PLAN.name)
        assert rows[0]["group"] == "STOPPED" and hs2.exit_of(rows) == 7

    def test_the_wrong_plan_copy_is_refused(self, tmp_path: Path) -> None:
        (tmp_path / hs2.PLAN_FILE["L"].name).write_text(ab.text_of(hs2.run_plan("M")))
        with pytest.raises(ValueError, match="not the plan generated"):
            hs2.score_run(tmp_path, "L", ad.START_POWERS)

    def test_k_is_two_per_run(self) -> None:
        assert hs2.ATTEMPTS == 2 and hs2.EXIT_SCORE == ac.EXIT_SCORE


class TestThePreflight:
    """Another evening: one W1ac-style step at W1ad's session powers, GO on the preflight's checks
    at 1.5x, no power change (Mohamed, 2026-12-10)."""

    def test_w1acs_step_4_is_go(self) -> None:
        t4 = HW / "w1ac_2026-12-09" / "w1ac_2026-12-09_t4"
        verdict, rows = hs2._preflight(t4, W1AC_P, ac.tune_plan(W1AC_P), ac.TUNE_PLAN.name)
        assert verdict == "GO" and hs2.EXIT_PREFLIGHT[verdict] == 0
        assert rows[-1]["group"] == "none"            # reading (d): no departure

    def test_w1acs_step_1_is_no_go_on_the_spread(self) -> None:
        t1, p = HW / "w1ac_2026-12-09" / "w1ac_2026-12-09_t1", {1: 700, 2: None, 3: 1400, 4: None}
        verdict, _ = hs2._preflight(t1, p, ac.tune_plan(p), ac.TUNE_PLAN.name)
        assert verdict == "NO-GO" and hs2.EXIT_PREFLIGHT[verdict] == 3      # 1.571x > 1.5x

    def test_a_departure_is_a_retry(self) -> None:
        verdict, _ = hs2._preflight(W1AB_RUN1, W1AB_P, ab.plan(W1AB_P), ab.PLAN.name)
        assert verdict == "RETRY" and hs2.EXIT_PREFLIGHT[verdict] == 4


class TestThePower:
    """Law 6: HS2-2's count against its power, from the windows' scatter at W1j and W1ac."""

    def test_the_scatter_is_sixteen_point_sessions(self) -> None:
        sc = hs2.scatter()
        assert len(sc) == 16 and {s["session"] for s in sc} == {"W1j", "W1ac"}
        assert round(st.mean(s["phi"] for s in sc), 1) == 4.5
        assert round(max(s["phi"] for s in sc), 1) == 15.2

    def test_the_trend_is_fitted_on_eleven_points(self) -> None:
        a, slope = hs2.trend()
        assert (round(a, 3), round(slope, 3)) == (0.967, -0.261)

    def test_it_is_seeded(self) -> None:
        assert hs2.power(sims=2000) == hs2.power(sims=2000)

    def test_far_outside_the_band_it_fails(self) -> None:
        for r in hs2.power(sims=4000):
            if "far" in r["scenario"]:
                assert r["p_ge_11"] < 0.01, r

    def test_the_tracked_power_is_this(self) -> None:
        rows = [r for r in csv.DictReader(ln for ln in hs2.POWER.read_text().splitlines()
                                          if not ln.startswith("#"))]
        assert [(r["scenario"], r["phi"], float(r["p_ge_11"])) for r in rows] == \
            [(r["scenario"], r["phi"], r["p_ge_11"]) for r in hs2.power()]
