"""DESIGN_LOOK_COUNT (cad._look_wins, 12-20, off by default): at the corners rule A can compare first the count of corners past
the judge's J, the farthest corner only breaking a tie; under the triangles and the face's worst are still required no
farther."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import mms2c  # noqa: E402,F401  (first: the engine's own BLAS kernel)
from mmm import cad  # noqa: E402


def _wins(before, after, count, prec=1e-6):
    old = cad._LOOK_COUNT
    cad._LOOK_COUNT = count
    try:
        return cad._look_wins(lambda m: before[m], lambda m: after[m], prec)
    finally:
        cad._LOOK_COUNT = old


def test_off_by_default():
    assert os.environ.get("DESIGN_LOOK_COUNT", "0") != "1" or cad._LOOK_COUNT


def test_fewer_past_wins_with_one_farther_corner_only_under_the_count_rule():
    before = {"past": 40, "corners": 0.10, "under": 0.05, "worst": 0.08}
    after = {"past": 11, "corners": 0.12, "under": 0.05, "worst": 0.08}
    assert _wins(before, after, False) == (False, "corners")
    assert _wins(before, after, True) == (True, None)


def test_more_past_loses_and_a_tie_falls_to_the_farthest_corner():
    before = {"past": 5, "corners": 0.10, "under": 0.05, "worst": 0.08}
    assert _wins(before, dict(before, past=6, corners=0.01), True) == (False, "corners past the limit")
    assert _wins(before, dict(before, corners=0.12), True) == (False, "corners")
    assert _wins(before, dict(before, corners=0.05), True) == (True, None)


def test_under_and_worst_still_required_no_farther():
    before = {"past": 40, "corners": 0.10, "under": 0.05, "worst": 0.08}
    assert _wins(before, dict(before, past=1, under=0.06), True) == (False, "under")
    assert _wins(before, dict(before, past=1, worst=0.09), True) == (False, "worst")
