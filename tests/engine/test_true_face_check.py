"""The fit check blames a face for what its true surface does, not for what OpenCascade's mesher made of it, and a real
dent can't hide among the mesher's far points (2026-11-04, cad._face_points_on_true_face, after helper regr's
synthetic test of 11-03: its first version measured 32 points of a region and hid a 3-point dent in 5 of 5 trials).
The shapes are made here; no mesh is stored."""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
pytest.importorskip("OCP")

from mmm import cad  # noqa: E402
from mmm.fidelity import mesh_surface  # noqa: E402

RADIUS = 9.7        # mm: a wall of a cylinder
NEAR = 0.05         # mm: what counts as far from the mesh here


def _face():
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
    from OCP.gp import gp_Ax3, gp_Cylinder, gp_Dir, gp_Pnt

    return BRepBuilderAPI_MakeFace(gp_Cylinder(gp_Ax3(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1), gp_Dir(1, 0, 0)), RADIUS), -0.5, 0.5, -15.0, 15.0).Face()


def _wall_with_dent():
    """A fine mesh of the wall, with a dent 0.5 mm deep round z = 10, so that the true face stands off it there."""
    th, z = np.linspace(-0.7, 0.7, 301), np.linspace(-20, 20, 401)
    A, Z = np.meshgrid(th, z, indexing="ij")
    V = np.c_[RADIUS * np.cos(A).ravel(), RADIUS * np.sin(A).ravel(), Z.ravel()]
    i = (np.arange(300)[:, None] * 401 + np.arange(400)[None]).ravel()
    F = np.vstack([np.c_[i, i + 401, i + 402], np.c_[i, i + 402, i + 1]])
    on = np.hypot(np.arctan2(V[:, 1], V[:, 0]) * RADIUS, V[:, 2] - 10.0) < 0.6
    V[on, :2] *= ((RADIUS - 0.5) / np.hypot(V[on, 0], V[on, 1]))[:, None]
    return mesh_surface(V, F)[0]


def _points(n_chord, n_dent, rng):
    """Points as the mesher might leave them: under the true face on chords away from the dent, and on the true face over it."""
    a, z, depth = rng.uniform(-0.45, 0.45, n_chord), rng.uniform(-14, 5, n_chord), rng.uniform(0.06, 0.4, n_chord)
    C = np.c_[(RADIUS - depth) * np.cos(a), (RADIUS - depth) * np.sin(a), z]
    b, zd = rng.uniform(-0.02, 0.02, n_dent), rng.uniform(9.8, 10.2, n_dent)
    D = np.c_[RADIUS * np.cos(b), RADIUS * np.sin(b), zd]
    return np.vstack([C, D])


@pytest.mark.parametrize("n_chord, n_dent", [(0, 3), (100, 3), (1000, 3), (1000, 20)])
def test_a_real_dent_stays_far_among_the_meshers_far_points(n_chord, n_dent):
    mesh, rng = _wall_with_dent(), np.random.default_rng(0)
    Q = _points(n_chord, n_dent, rng)
    d = mesh.nearest(Q)[0].copy()
    assert (d[n_chord:] > NEAR).all()
    cad._face_points_on_true_face({0: _face()}, np.zeros(len(Q), dtype=np.int64), Q, d, NEAR, mesh, 0.0, rng)
    assert (d[n_chord:] > NEAR).all(), "the dent's points are far on the true face too"
    assert (d[:n_chord] <= NEAR).all(), "the chords' points aren't: the true face is on the mesh there"


def test_past_the_limit_a_fair_share_stands_for_the_rest(monkeypatch):
    monkeypatch.setattr(cad, "TRUE_FACE_POINTS", 500)
    mesh, rng = _wall_with_dent(), np.random.default_rng(0)
    Q = _points(1500, 500, rng)
    d = mesh.nearest(Q)[0].copy()
    cad._face_points_on_true_face({0: _face()}, np.zeros(len(Q), dtype=np.int64), Q, d, NEAR, mesh, 0.0, rng)
    assert 300 < (d > NEAR).sum() < 700, "a quarter of the far points are the dent's, and about that share stays far"


def test_mesh_points_are_measured_on_the_true_face_each_one():
    rng = np.random.default_rng(0)
    # mesh points 0.2 mm off the face, only 3 of 1,000 of them: a sample would have let the others stand for them
    a, z = rng.uniform(-0.45, 0.45, 1000), rng.uniform(-14, 14, 1000)
    r = np.full(1000, RADIUS)
    r[[10, 500, 900]] -= 0.2
    P = np.c_[r * np.cos(a), r * np.sin(a), z]
    d = np.full(1000, 1.0)      # (all far from the mesher's triangles)
    cad._measure_on_own_face({0: _face()}, np.zeros(1000, dtype=np.int64), P, d, NEAR, rng)
    assert set(np.nonzero(d > NEAR)[0]) == {10, 500, 900}
