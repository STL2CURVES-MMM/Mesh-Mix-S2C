"""A corner goes where its exact edges really cross, when they run together all the way there (2026-11-04, mmm/cad.py
_corners_where_edges_cross, _crossings_beside). test part 9's floor: a line and an ellipse leaving a corner nearly tangent crossed 0.088 mm
from it, 0.0004 mm apart; a large tolerance hides that in memory, and a STEP file keeps no tolerances. Side small-NUT lost a
1,338 mm2 wall to it. The curves are made here."""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from mmm import cad  # noqa: E402

TOL = 0.02  # mm


def _in_space(P):
    return P, np.c_[P, np.zeros(len(P))]


def _line():
    """Straight along x from the corner."""
    return _in_space(np.c_[np.geomspace(1e-3, 10.0, 32), np.zeros(32)])


def _arc_through(x, radius):
    """A curve from the corner bending away from the line, and crossing it at x first, as a surface a hair into its neighbour does."""
    u = np.geomspace(1e-3, 10.0, 32)
    return _in_space(np.c_[u, (u * (u - x)) / (2 * radius)])


def test_nearly_tangent_edges_cross_where_they_really_meet():
    (a, qa), (b, qb) = _line(), _arc_through(0.09, 5.0)
    got = cad._crossings_beside(a, qa, b, qb, TOL)
    assert len(got) == 1
    assert np.linalg.norm(got[0] - [0.09, 0.0, 0.0]) < 0.01


def test_edges_that_part_before_they_cross_keep_their_corner():
    """They stand 0.1 mm apart on the way there, past the tolerance: nothing says the corner could be at the crossing."""
    a, qa = _line()
    u = np.geomspace(1e-3, 10.0, 32)
    b, qb = _in_space(np.c_[u, 0.4 * np.sin(np.pi * np.minimum(u, 2.0) / 2.0) * (u < 2.0) - 0.01 * (u >= 2.0)])
    assert cad._crossings_beside(a, qa, b, qb, TOL) == []


def test_edges_that_only_look_crossed_in_the_tangent_plane_keep_their_corner():
    """Far round a curved surface two edges cross in the tangent plane that never meet in space."""
    (a, qa), (b, qb) = _line(), _arc_through(0.09, 5.0)
    qb = qb + np.c_[np.zeros((32, 2)), np.full(32, 1.0)]
    assert cad._crossings_beside(a, qa, b, qb, TOL) == []


def test_edges_that_never_cross_keep_their_corner():
    a, qa = _line()
    u = np.geomspace(1e-3, 10.0, 32)
    b, qb = _in_space(np.c_[u, u * u / 10.0])
    assert cad._crossings_beside(a, qa, b, qb, TOL) == []
