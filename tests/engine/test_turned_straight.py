# SPDX-License-Identifier: AGPL-3.0-or-later
"""A turned face on one straight piece of its profile is saved as the cone or cylinder that piece is (cad._turned_straight, part of
DESIGN_TURNED_EXACT, 2026-12-24). test part 5's five cone faces came out as splines that ran on past the face with a
30.7 degree crease along its own edge, and Fusion failed to delete two of four. The cone stands on the axis the body's simple surfaces
share, never on the profile's own: a first form took that one, 0.00045 degrees off, and the torus beside it was drawn off its place."""
import os
import sys
from types import SimpleNamespace

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import mms2c  # noqa: E402,F401  (the engine's own BLAS kernel first)
from mmm import cad, sweep  # noqa: E402
from mmm import turned_profile as TP  # noqa: E402

LIM = 1e-4


def _arc(c, r, a0, a1, n):
    t = np.linspace(a0, a1, n)
    return np.c_[c[0] + r * np.cos(t), c[1] + r * np.sin(t)]


def _face(wall, use, axis=((0.0, 0.0, 0.0), (0.0, 0.0, 1.0))):
    """A turned face whose profile is one straight wall and, past a crease, a fillet; the region holds the triangles between
    the profile rows `use` (first, last). Returns the stand-in segmenter, the region and the log's lines."""
    P = np.vstack([wall, _arc((wall[-1][0] - 2.0, wall[-1][1]), 2.0, 0.6, 1.5, 9) + (2.0 - 2.0 * np.cos(0.6), -2.0 * np.sin(0.6))])
    around = np.linspace(0.0, 1.0, 25)
    V = np.array([[p[0] * np.cos(a), p[0] * np.sin(a), p[1]] for p in P for a in around])
    F, rows = [], []
    for i in range(len(P) - 1):
        for j in range(24):
            a, b, c, d = 25 * i + j, 25 * i + j + 1, 25 * (i + 1) + j, 25 * (i + 1) + j + 1
            F += [[a, b, d], [a, d, c]]
            rows += [i, i]
    F, rows = np.array(F), np.array(rows)
    mot = sweep.Motion("revolution", *axis)
    Q, t = mot.to_profile(V)
    spl, info = TP.read(Q, F, LIM)
    assert spl is not None and info["creases"] == 1
    curve = sweep.ProfileCurve.from_spline(Q, 0.01, False, spl, TP.samples(info["length"], LIM))
    prim = sweep.SweptSurface(mot, curve, (-0.05, 1.05), (t.min() - 0.05, t.max() + 0.05), 0.01)
    prim.dev, prim.lim = float(curve.nearest(Q)[0].max()), LIM
    reg = cad.Region(prim, np.nonzero((rows >= use[0]) & (rows < use[1]))[0], 1)
    log = []
    seg = SimpleNamespace(V=V, F=F, sense_of=lambda p, f: -1)
    return seg, reg, SimpleNamespace(log=log.append), log


CONE = [(64.0, 0.0), (64.0 + 6.114 * np.tan(np.radians(5.0)), 6.114)]


def test_a_straight_piece_is_the_cone_it_is():
    seg, reg, rep, log = _face(CONE, (0, 1))
    cad._turned_straight(seg, [reg], rep)
    assert isinstance(reg.prim, cad.Cone) and reg.sense == -1
    assert np.degrees(reg.prim.alpha) == pytest.approx(5.0, abs=1e-6)
    assert abs(reg.prim.apex[0]) < 1e-9 and reg.prim.apex[2] == pytest.approx(-64.0 / np.tan(np.radians(5.0)), rel=1e-6)
    assert reg.prim.distance(seg.V[np.unique(seg.F[reg.faces])]).max() < 1e-6
    assert "1 turned face(s) use one straight piece" in log[0]


def test_a_straight_piece_along_the_axis_is_a_cylinder():
    seg, reg, rep, _ = _face([(20.0, 0.0), (20.0, 5.0)], (0, 1))
    cad._turned_straight(seg, [reg], rep)
    assert isinstance(reg.prim, cad.Cylinder) and reg.prim.r == pytest.approx(20.0, abs=1e-7)


def test_a_face_over_the_turn_stays_turned():
    seg, reg, rep, log = _face(CONE, (0, 4))
    was = reg.prim
    cad._turned_straight(seg, [reg], rep)
    assert reg.prim is was and not log


def test_one_arc_is_counted_and_left():
    seg, reg, rep, log = _face(CONE, (1, 9))
    was = reg.prim
    cad._turned_straight(seg, [reg], rep)
    assert reg.prim is was and "1 use one arc" in log[0]


def test_a_surface_not_held_to_the_files_limit_is_left():
    seg, reg, rep, log = _face(CONE, (0, 1))
    del reg.prim.lim
    was = reg.prim
    cad._turned_straight(seg, [reg], rep)
    assert reg.prim is was and not log


def test_a_corner_the_cone_would_lose_keeps_the_face(monkeypatch):
    seg, reg, rep, _ = _face(CONE, (0, 1))
    was = reg.prim
    monkeypatch.setattr(cad.Cone, "distance", lambda self, P: np.full(len(P), 0.7 * LIM))      # (inside the limit, outside 4 floors of 8)
    cad._turned_straight(seg, [reg], rep)
    assert reg.prim is was


# radians a profile's own axis leans off the body's (test part 5's leaned 7.8e-6; this face goes all the way round, where that
# would lift one side past the limit)
LEAN = 3e-7


def _beside(seg, prim, area=100.0):
    """A simple surface of the body, on triangles of its own as far as its area goes."""
    n = len(seg.F)
    seg.F = np.vstack([seg.F, seg.F[:1]])
    seg.fa = np.r_[getattr(seg, "fa", np.ones(n)), area]
    seg.tol = 0.03
    return cad.Region(prim, np.array([n]), 1)


def test_the_cone_stands_on_the_axis_the_body_shares():
    seg, reg, rep, log = _face(CONE, (0, 1), ((1e-6, 0.0, 0.0), (np.sin(LEAN), 0.0, np.cos(LEAN))))
    big, small = _beside(seg, cad.Cylinder((0.0, 0.0, 9.0), (0.0, 0.0, -1.0), 70.0)), _beside(seg, cad.Cylinder((3e-6, 0.0, 0.0), (0.0, 0.0, 1.0), 60.0), 1.0)
    cad._turned_straight(seg, [reg, small, big], rep)
    assert isinstance(reg.prim, cad.Cone)
    assert np.array_equal(np.abs(reg.prim.d), [0.0, 0.0, 1.0]) and np.array_equal(reg.prim.apex[:2], [0.0, 0.0])
    assert reg.prim.alpha == np.radians(5.0)                # (the designed angle, not one a hair off it)
    assert reg.prim.distance(seg.V[np.unique(seg.F[reg.faces])]).max() < 1e-9
    assert "0 of them on their own axis" in log[0]


def test_a_cylinder_piece_stands_there_too():
    seg, reg, rep, _ = _face([(20.0, 0.0), (20.0, 5.0)], (0, 1), ((1e-6, 0.0, 0.0), (np.sin(LEAN), 0.0, np.cos(LEAN))))
    cad._turned_straight(seg, [reg, _beside(seg, cad.Cylinder((0.0, 0.0, 9.0), (0.0, 0.0, 1.0), 70.0))], rep)
    assert isinstance(reg.prim, cad.Cylinder) and np.array_equal(reg.prim.d, [0.0, 0.0, 1.0]) and np.array_equal(reg.prim.a[:2], [0.0, 0.0])
    assert reg.prim.r == pytest.approx(20.0, abs=1e-12)


def test_a_face_the_shared_axis_does_not_hold_stays_turned():
    # (0.0005 off: one place by the tidying's measure, 0.0015 here, but five times the file's limit)
    seg, reg, rep, log = _face(CONE, (0, 1))
    was = reg.prim
    cad._turned_straight(seg, [reg, _beside(seg, cad.Cylinder((5e-4, 0.0, 0.0), (0.0, 0.0, 1.0), 70.0))], rep)
    assert reg.prim is was and "1 stay turned" in log[0]


def test_an_axis_elsewhere_is_not_shared():
    seg, reg, rep, log = _face(CONE, (0, 1))
    away, across = cad.Cylinder((1.0, 0.0, 0.0), (0.0, 0.0, 1.0), 5.0), cad.Cylinder((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 5.0)
    cad._turned_straight(seg, [reg, _beside(seg, away), _beside(seg, across)], rep)
    assert isinstance(reg.prim, cad.Cone) and "1 of them on their own axis" in log[0]


SHARED = -4e-5      # x of the body's axis, the turned face's own at 0: past the noise a settled surface may move by, inside 4 floors


def _ring(seg, prim, r, z, area, off=0.0):
    """A simple surface of the body with corners of its own: two rings (radius, height) round the axis at x = SHARED, `off` farther
    out at every other one."""
    n, a = len(seg.V), np.linspace(0.0, 2.0 * np.pi, 24, endpoint=False)
    out = np.where(np.arange(24) % 2, off, 0.0)
    P = [SHARED, 0.0, 0.0] + np.vstack([np.c_[(r_ + out) * np.cos(a), (r_ + out) * np.sin(a), np.full(24, z_)] for r_, z_ in zip(r, z)])
    T = np.array([[n + i, n + (i + 1) % 24, n + 24 + i] for i in range(24)])
    k = len(seg.F)
    seg.V, seg.F = np.vstack([seg.V, P]), np.vstack([seg.F, T])
    seg.fa = np.r_[getattr(seg, "fa", np.ones(k)), np.full(24, area / 24)]
    return cad.Region(prim, np.arange(k, k + 24), 1)


def test_the_tidying_leaves_a_loose_torus_beside_the_cone_where_it_was(monkeypatch):
    """test part 5: a cone put on the profile's own axis first refused the place of the body's largest surface, its corners being
    exact, and then gave its own place to a smaller torus whose corners allow more (regular._places)."""
    from mmm import regular
    monkeypatch.setenv("DESIGN_NOISE_VETO", "1")
    z = (1.0, 3.0)

    def body():
        seg, reg, rep, _ = _face(CONE, (0, 1))
        big = _ring(seg, cad.Cylinder((SHARED, 0.0, 0.0), (0.0, 0.0, 1.0), 70.0), (70.0, 70.0), z, 4000.0)
        torus = _ring(seg, cad.Torus((SHARED, 0.0, 0.0), (0.0, 0.0, 1.0), 59.0, 6.0), [59.0 + np.sqrt(36.0 - q * q) for q in z], z, 20.0, off=4e-3)
        seg.tol, seg.nb = 0.03, np.full((len(seg.F), 3), -1)
        return seg, reg, rep, big, torus, np.zeros(len(seg.F), np.int64)

    seg, reg, rep, big, torus, labels = body()
    reg.prim = cad.Cone((0.0, 0.0, -64.0 / np.tan(np.radians(5.0))), (0.0, 0.0, 1.0), np.radians(5.0))
    regular.regularise(seg, labels, [big, reg, torus])
    assert torus.prim.c[0] == 0.0                                       # (what went wrong: drawn off with the cone)

    seg, reg, rep, big, torus, labels = body()
    was = torus.prim.distance(seg.V[np.unique(seg.F[torus.faces])])
    for _ in range(2):                                                  # (every build round tidies again)
        regular.regularise(seg, labels, [big, reg, torus])
        cad._turned_straight(seg, [big, reg, torus], rep)
        assert isinstance(reg.prim, cad.Cone) and np.array_equal(reg.prim.apex[:2], big.prim.a[:2])
        assert np.array_equal(torus.prim.c, [SHARED, 0.0, 0.0])
        assert np.allclose(torus.prim.distance(seg.V[np.unique(seg.F[torus.faces])]), was, rtol=0, atol=1e-12)
