"""The grid rule (DESIGN_GRID_CURVED): a decimal grid is the file's
rounding only when corners on curved or slanted surfaces sit on it; a box drawn on round numbers keeps the number format's
floor. Shapes made here at x0.1, x1 and x25.4 (the test meshes aren't in the repository)."""
import math
import os
import subprocess
import sys

import numpy as np
import pytest

import mms2c  # noqa: F401
from mmm import precision as P

SCALES = (0.1, 1.0, 25.4)


def _step(k):
    # (the grid a part at scale k is rounded to: 0.001 at x1, the power of ten nearest 0.001 x k elsewhere)
    return 10.0 ** round(math.log10(1e-3 * k))


def tube(k, n=48):
    """A closed tube (radius 7.3 k, height 11 k) with its corners rounded to the grid _step(k), written as 32-bit values."""
    g = _step(k)
    a = 2 * math.pi * np.arange(n) / n
    ring = np.c_[7.3 * k * np.cos(a), 7.3 * k * np.sin(a)]
    V = np.r_[np.c_[ring, np.zeros(n)], np.c_[ring, np.full(n, 11.0 * k)], [[0, 0, 0], [0, 0, 11.0 * k]]]
    V = (np.round(V / g) * g).astype(np.float32).astype(float)
    F = []
    for i in range(n):
        j = (i + 1) % n
        F += [[i, j, n + j], [i, n + j, n + i], [2 * n, j, i], [2 * n + 1, n + i, n + j]]
    return V, np.array(F)


def box(k):
    """A box drawn on whole multiples of 10 _step(k) units, every face split in two."""
    g = 10 * _step(k)
    x, y, z = 40 * g, 30 * g, 20 * g
    V = np.array([[0, 0, 0], [x, 0, 0], [x, y, 0], [0, y, 0], [0, 0, z], [x, 0, z], [x, y, z], [0, y, z]], float)
    V = V.astype(np.float32).astype(float)
    F = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4],
                  [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]])
    return V, F


@pytest.mark.parametrize("k", SCALES)
def test_a_rounded_tube_keeps_its_grid(k, monkeypatch):
    V, F = tube(k)
    monkeypatch.setattr(P, "GRID_CURVED", False)
    before = P._grid(V, F)
    monkeypatch.setattr(P, "GRID_CURVED", True)
    assert P._grid(V, F) == before
    assert before == pytest.approx(_step(k))


@pytest.mark.parametrize("k", SCALES)
def test_a_box_of_axis_aligned_flats_drops_its_grid(k, monkeypatch):
    V, F = box(k)
    monkeypatch.setattr(P, "GRID_CURVED", False)
    assert P._grid(V, F) is not None          # (today it reads a grid from round numbers alone)
    monkeypatch.setattr(P, "GRID_CURVED", True)
    assert P._grid(V, F) is None


def test_a_slanted_face_counts_as_not_axis_aligned(monkeypatch):
    # a wedge drawn on round numbers: its slanted corners sit on the grid, so it reads as rounded (the rule's own words)
    V = np.array([[0, 0, 0], [40, 0, 0], [40, 30, 0], [0, 30, 0], [0, 0, 20], [0, 30, 20]], float)
    F = np.array([[0, 2, 1], [0, 3, 2], [0, 1, 4], [3, 5, 2], [1, 2, 5], [1, 5, 4], [0, 4, 5], [0, 5, 3]])
    monkeypatch.setattr(P, "GRID_CURVED", True)
    assert P._grid(V, F) is not None


def test_the_wall_tests_pass_with_both_switches_on():
    # (the switches are read at import: a separate interpreter with both set)
    here = os.path.dirname(os.path.abspath(__file__))
    env = dict(os.environ, DESIGN_WALLS_FLOOR="1", DESIGN_GRID_CURVED="1")
    r = subprocess.run([sys.executable, "-E", "-s", "-m", "pytest", "-q", "-p", "no:cacheprovider", os.path.join(here, "test_walls.py")],
                       cwd=os.path.dirname(os.path.dirname(here)), env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-2000:]
