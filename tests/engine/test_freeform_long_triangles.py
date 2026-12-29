"""A freeform surface has to stay on its triangles where it has no corners (2026-11-04).

Fine detail at the two ends of a long strip makes the knots fine all along it, and the long triangles between leave
those spans with no corner in them. test part 27's 120 mm strip dipped 0.69 mm there, its outline 0.72 mm off
the surface, and passed every check on the way to the saved file. (Its outline still stands off by more than its
inside, measured here on the last lines: holding the outline too, duv/ff-rim-parked, changed too many fits, and on
test part 1 and Rak N it did harm.) The shape is made here; no mesh is stored."""
import os
import sys
from types import SimpleNamespace

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from mms2c import freeform  # noqa: E402

LENGTH = 120.0      # mm along the strip
WIDTH = 2.8         # mm across it
RADIUS = 25.0       # mm: the shallow round across it
BUMP = 0.3          # mm: the detail at each end, what asks for fine knots
ROWS = 7            # lines of corners along the strip


def _height(x, y):
    return -y ** 2 / (2 * RADIUS) + BUMP * (np.exp(-(x / 1.0) ** 2) + np.exp(-((LENGTH - x) / 1.0) ** 2))


def _strip():
    """(points, triangles): corners 0.2 mm apart at the ends, and none for the 116 mm between."""
    xs = np.r_[np.arange(0.0, 2.01, 0.2), np.arange(118.0, LENGTH + 0.01, 0.2)]
    ys = np.linspace(-WIDTH / 2, WIDTH / 2, ROWS)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    P = np.c_[X.ravel(), Y.ravel(), _height(X.ravel(), Y.ravel())]
    at = lambda i, j: i * len(ys) + j
    T = []
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            T += [(at(i, j), at(i + 1, j), at(i + 1, j + 1)), (at(i, j), at(i + 1, j + 1), at(i, j + 1))]
    return P, np.array(T)


def _mesh(P, T):
    """What freeform.fit reads of a mesh, each triangle a facet of its own."""
    A = P[T]
    n = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0])
    area = 0.5 * np.linalg.norm(n, axis=1)
    n = n / (2 * area[:, None])
    return SimpleNamespace(pts=P, tris=T, ftris=[np.array([i]) for i in range(len(T))], fn=n, farea=area,
                           fcent=A.mean(axis=1), tn=n, tarea=area)


def _along(a, b, step=0.25):
    w = np.linspace(0, 1, max(2, int(np.ceil(np.linalg.norm(b - a) / step))) + 1)
    return a + w[:, None] * (b - a)


def test_surface_stays_on_long_triangles():
    P, T = _strip()
    model, dev = freeform.fit(_mesh(P, T), np.arange(len(T)))
    assert model is not None
    assert len(model.tu) - 7 > 8, "the detail at the ends should ask for many knots along the strip"
    # the triangles between the two ends, every long edge of them: the outline's two, and those inside
    a = np.flatnonzero(P[:, 0] == 2.0)
    a = a[np.argsort(P[a, 1])]
    b = np.flatnonzero(P[:, 0] == 118.0)
    b = b[np.argsort(P[b, 1])]
    outline = np.vstack([_along(P[a[0]], P[b[0]]), _along(P[a[-1]], P[b[-1]])])
    inside = np.vstack([_along(P[a[j]], P[b[j]]) for j in range(1, ROWS - 1)])
    assert np.abs(model.signed(outline)).max() < 0.1
    assert np.abs(model.signed(inside)).max() < 0.05


def test_long_samples_go_with_area_not_length_squared():
    """A sliver 120 mm long gets a row along it, not a lattice: its points are about half a knot apart along its
    length, and there are nowhere near the (L / spacing)^2 / 2 of an even lattice."""
    tri = np.array([[0.0, 0.0, 0.0], [120.0, 0.0, 0.0], [60.0, 0.05, 0.0]])
    Q = freeform._long_samples(tri, 2.0)
    assert len(Q) < 300
    xs = np.sort(Q[Q[:, 1] == 0.0, 0])
    assert np.diff(xs).max() <= 1.0 + 1e-9
    assert 0.0 < xs.min() and xs.max() < 120.0, "the corners are data already"


def test_ordinary_triangles_keep_their_points():
    """Small triangles are unchanged: only those past the lattice's limit go in rows."""
    tri = np.array([[[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]])
    Q = freeform._inner_samples(tri, 10.0)
    assert len(Q) == 3
    assert {tuple(np.round(q, 6)) for q in Q} == {(0.5, 0.0, 0.0), (0.5, 0.5, 0.0), (0.0, 0.5, 0.0)}


def test_a_freeform_cell_is_held_along_long_triangles_too():
    """MMM's cells have the same fault: points only at a triangle's corners, middle and edge midpoints. (mmm/freeform.py fit_cell)"""
    from mmm.freeform import fit_cell

    P, T = _strip()
    surf = fit_cell(P, T, np.arange(len(T)), np.array([0.0, 0.0, 1.0]), 0.002)
    assert surf is not None
    a = np.flatnonzero(P[:, 0] == 2.0)
    a = a[np.argsort(P[a, 1])]
    b = np.flatnonzero(P[:, 0] == 118.0)
    b = b[np.argsort(P[b, 1])]
    inside = np.vstack([_along(P[a[j]], P[b[j]], 2.0) for j in range(1, ROWS - 1)])
    assert surf.distance(inside).max() < 0.1


def test_rim_points_hold_the_outline(monkeypatch):
    """With DESIGN_FF_RIM, points along the outline's long edges hold the surface there too (the rim half)."""
    monkeypatch.setattr(freeform, "FF_RIM", True)
    P, T = _strip()
    model, dev = freeform.fit(_mesh(P, T), np.arange(len(T)))
    assert model is not None
    a = np.flatnonzero(P[:, 0] == 2.0)
    a = a[np.argsort(P[a, 1])]
    b = np.flatnonzero(P[:, 0] == 118.0)
    b = b[np.argsort(P[b, 1])]
    outline = np.vstack([_along(P[a[0]], P[b[0]]), _along(P[a[-1]], P[b[-1]])])
    assert np.abs(model.signed(outline)).max() < 0.02
