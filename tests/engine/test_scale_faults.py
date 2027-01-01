"""Scale faults: a model scaled by a power of two or of ten must be read the same, so a test written in
the model's units fails it. These tests pin the fault and the switch's answer to it. The switch stands on since
2026-12-23 (mms2c.STANDING); "0" gives the old fixed guard."""
import numpy as np
import pytest

from mms2c import repair

# a small flat triangle and one that passes through it (no shared corner), sizes like test part 9's crossing pair (0.024, 0.008)
A = [(0.0, 0.0, 0.0), (0.024, 0.0, 0.0), (0.0, 0.024, 0.0)]
B = [(0.006, 0.006, -0.004), (0.008, 0.006, 0.004), (0.006, 0.008, 0.004)]


def _pairs(k):
    pts = np.array(A + B, float) * k
    tris = np.array([[0, 1, 2], [3, 4, 5]], np.int64)
    return repair.crossing_triangles(pts, tris)


@pytest.mark.parametrize("k", [1.0, 1 / 1000, 1 / 1024, 1000.0, 1024.0])
def test_a_crossing_pair_is_found_at_any_scale_with_the_switch(monkeypatch, k):
    monkeypatch.setattr(repair, "SCALE_CROSS", True)
    assert len(_pairs(k)) == 1


def test_without_the_switch_the_fixed_guard_misses_it_at_a_thousandth(monkeypatch):
    # (the fault itself: a = e1. (d x e2) is ~4.6e-6 at full size and ~4.6e-15 at 1/1000, under the fixed 1e-14)
    monkeypatch.setattr(repair, "SCALE_CROSS", False)
    assert len(_pairs(1.0)) == 1
    assert len(_pairs(1 / 1000)) == 0


@pytest.mark.parametrize("k", [1.0, 1 / 1000, 1000.0])
def test_a_parallel_segment_is_still_no_crossing_with_the_switch(monkeypatch, k):
    # B laid flat just above A's plane: its edges are parallel to A (a = 0), so nothing crosses at any size
    monkeypatch.setattr(repair, "SCALE_CROSS", True)
    pts = np.array(A + [(0.006, 0.006, 0.001), (0.012, 0.006, 0.001), (0.006, 0.012, 0.001)], float) * k
    assert len(repair.crossing_triangles(pts, np.array([[0, 1, 2], [3, 4, 5]], np.int64))) == 0


def _child(extra):
    """repair.SCALE_CROSS in a fresh process: the standing settings are set when stl2curves is imported"""
    import os
    import subprocess
    import sys
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    env = {k: v for k, v in os.environ.items() if not k.startswith("DESIGN_")}
    env.pop("MM_S2C_NO_STANDING", None)
    env.update(extra)
    code = "from mms2c import repair; print(repair.SCALE_CROSS)"
    return subprocess.run([sys.executable, "-s", "-c", code], cwd=root, env=env, capture_output=True, text=True).stdout.strip()


def test_the_switch_stands_on_and_0_is_the_way_back():
    import mms2c
    assert mms2c.STANDING["DESIGN_SCALE_CROSS"] == "1"
    assert _child({}) == "True"
    assert _child({"DESIGN_SCALE_CROSS": "0"}) == "False"
    assert _child({"MM_S2C_NO_STANDING": "1"}) == "False"
