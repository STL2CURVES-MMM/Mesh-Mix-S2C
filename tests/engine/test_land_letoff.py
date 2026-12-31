"""DESIGN_LAND_LETOFF: a thread land's far point is let off as the chord of its own triangle only when that triangle's corners lie on
the land's cylinder within seg.tol and the point stands within the triangle's own sag plus seg.tol. Built on a cylinder of
radius 8.88 with long triangles round it (as a land's run along the helix): a chord's middle is excused, a point past its own
triangle's sag is not, and nor is one whose triangle's corners are off the cylinder; a region not marked as land is left alone."""
import math
import os
import sys
from types import SimpleNamespace

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import mms2c  # noqa: E402,F401
from mmm import cad  # noqa: E402

R = 8.88


class Cyl:
    def __init__(self, land=True):
        self.thread_land = land

    def distance(self, P):
        P = np.atleast_2d(P)
        return np.hypot(P[:, 0], P[:, 1]) - R


def _strip(off=0.0):
    """Triangles round the cylinder 0.18 rad apart (a chord's sag R(1 - cos 0.09) = 0.036), corners on it (or `off` outside)."""
    a = np.arange(0, 2 * math.pi, 0.18)
    V = []
    for t in a:
        V += [[(R + off) * math.cos(t), (R + off) * math.sin(t), 0.0], [(R + off) * math.cos(t), (R + off) * math.sin(t), 0.6]]
    V = np.array(V)
    n = len(a)
    F = []
    for i in range(n - 1):
        F += [[2 * i, 2 * i + 2, 2 * i + 1], [2 * i + 1, 2 * i + 2, 2 * i + 3]]
    return V, np.array(F)


def _run(V, F, land, d):
    seg = SimpleNamespace(V=V, F=F, tol=0.005)
    regions = [SimpleNamespace(prim=Cyl(land))]
    reg_of = np.zeros(len(d), dtype=np.int64)
    tris = np.array([0, 2, 4])                    # (three triangles of the strip)
    out = np.array(d, dtype=float)
    cad._land_chords_let_off(seg, regions, reg_of, tris, out, near=0.0146)
    return out


def test_a_chord_is_let_off_and_a_real_miss_is_not():
    V, F = _strip()
    sag = R * (1 - math.cos(0.09))                # (about 0.036)
    d = [0.9 * sag, sag + 0.004, sag + 0.05]      # (a chord's middle, within the margin, a real miss)
    out = _run(V, F, True, d)
    assert out[0] == 0.0 and out[1] == 0.0 and out[2] == d[2]


def test_corners_off_the_cylinder_or_no_land_mark_excuse_nothing():
    V, F = _strip(off=0.02)                       # (the triangles' corners 0.02 off, past seg.tol)
    d = [0.03, 0.03, 0.03]
    assert np.array_equal(_run(V, F, True, d), d)
    V, F = _strip()
    assert np.array_equal(_run(V, F, False, d), d)
