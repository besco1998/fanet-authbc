"""A window's senders from its nodes' counter records (`dsss_three.senders_of`).

The regression guard for CI run 47953686094 (2026-12-08). In W1aa's and its tuning checks'
sessions, node 4's kit wrote its first window's field with the plan line's extra columns. The
reducers read whichever record the directory listing gave first, so a runner that listed node 4
first failed. See docs/LOGBOOK.md, 2026-12-08.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "analysis"), str(REPO / "src")]
import dsss_w1f as w1f  # noqa: E402

w1d = w1f.w1d                                     # the module object the reducers actually use
MALFORMED = {"senders": "1 25 1:600,2:auto,3:1100,4:auto"}


class TestSendersOf:
    @pytest.mark.parametrize("order", [(4, 1, 2, 3), (1, 2, 3, 4), (2, 4, 3, 1)])
    def test_a_record_that_does_not_parse_is_passed_over_in_any_order(self, order) -> None:
        records = {1: {"senders": "1"}, 2: {"senders": "1"}, 3: {"senders": "1"}, 4: MALFORMED}
        assert w1d.senders_of({n: records[n] for n in order}) == [1]

    def test_a_list_is_read_whole(self) -> None:
        records = {2: {"senders": "1,2,3,4"}, 1: {"senders": "1,2,3,4"}}
        assert w1d.senders_of(records) == [1, 2, 3, 4]

    def test_parseable_records_that_disagree_are_an_error(self) -> None:
        with pytest.raises(ValueError, match="disagree"):
            w1d.senders_of({1: {"senders": "1,2"}, 2: {"senders": "1,3"}})

    def test_no_parseable_record_is_an_error(self) -> None:
        with pytest.raises(ValueError, match="no node"):
            w1d.senders_of({4: MALFORMED, 1: {}})


DIAGTP_P1 = REPO / "results" / "hw" / "channel24" / "diagtp_2026-12-07" / "diagtp_2026-12-07_p1"


def test_the_reducers_do_not_depend_on_the_listing_order(monkeypatch: pytest.MonkeyPatch) -> None:
    """The CI failure itself: the session read with node 4's records first in every window."""
    normal_w1f, normal_w1d = w1f.window_rows(DIAGTP_P1), w1d.window_rows(DIAGTP_P1)
    files = w1d._files

    def node4_first(session: Path) -> dict:
        return {tag: {kind: dict(sorted(d.items(), key=lambda kv: kv[0] != 4))
                      for kind, d in parts.items()} for tag, parts in files(session).items()}

    monkeypatch.setattr(w1d, "_files", node4_first)
    assert next(iter(node4_first(DIAGTP_P1)["00_R1_600fps"]["ctr"])) == 4
    assert w1f.window_rows(DIAGTP_P1) == normal_w1f
    assert w1d.window_rows(DIAGTP_P1) == normal_w1d
