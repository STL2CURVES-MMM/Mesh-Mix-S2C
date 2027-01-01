"""A chord past the mesh's ordinary sag has to turn no further than an ordinary chord, or it isn't on the round
(2026-11-04, cad.Segmenter.face_error). An exporter limits a chord by its sag, its turn, or both, so a real round keeps
one of them ordinary: a big radius a big sag and an ordinary turn, a tiny fillet a big turn and an ordinary sag. A designed
octagon has both big; on test part 9 it passed for a cylinder, 0.45 mm off its sides, because two creases had set the mesh's
high sag 115 times over its typical one. The shapes are made here; no mesh is stored."""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
m3 = pytest.importorskip("manifold3d")

from mmm import cad, meshio  # noqa: E402
from mmm.fitting import Cylinder  # noqa: E402
from mmm.report import NULL  # noqa: E402

BIG_R = 30.0        # mm: a big round, as finely turned as the small ones
SMALL_R = 2.0       # mm
SIDES = 64


def _segmenter(body, tol=0.01):
    mm = body.to_mesh()
    V, F = np.asarray(mm.vert_properties, dtype=float)[:, :3], np.asarray(mm.tri_verts, dtype=np.int64)
    sh = meshio.Shell(V, F)
    return cad.Segmenter(sh.V, sh.F, sh.topo, tol, NULL)


def _bosses():
    """A plate with many small round bosses, an octagonal one and a big one."""
    body = m3.Manifold.cube([200.0, 100.0, 4.0])
    for i in range(12):
        body += m3.Manifold.cylinder(10.0, SMALL_R, SMALL_R, SIDES).translate([10.0 + 6 * i, 10.0, 4.0])
    body += m3.Manifold.cylinder(10.0, 8.0, 8.0, 8).translate([130.0, 20.0, 4.0])
    body += m3.Manifold.cylinder(1.0, BIG_R, BIG_R, SIDES).translate([40.0, 60.0, 4.0])
    return body


def _walls(seg, x, y, r):
    """The side triangles of the round boss standing at (x, y) of radius r."""
    c = seg.V[seg.F].mean(axis=1)
    near = np.abs(np.hypot(c[:, 0] - x, c[:, 1] - y) - r) < 0.15 * r
    upright = np.abs(seg.fn[:, 2]) < 0.1
    return np.nonzero(near & upright & (c[:, 2] > 4.0))[0]


def _ok(seg, x, y, r, sides):
    """How many of the boss's wall triangles its true cylinder takes when every mid-edge miss is let through by the high sag."""
    faces = _walls(seg, x, y, r)
    assert len(faces) >= sides
    seg.tol_mid = 10.0
    d, _ = seg.face_error(Cylinder([x, y, 0.0], [0.0, 0.0, 1.0], r), 1.0, faces)
    return np.isfinite(d).mean()


def test_ordinary_turn_measured_at_the_95th_percentile():
    seg = _segmenter(_bosses())
    assert np.degrees(np.arccos(seg.cos_chord)) == pytest.approx(2 * 360.0 / SIDES, rel=0.2)


def test_octagon_is_not_a_cylinder_though_the_high_sag_would_allow_it():
    seg = _segmenter(_bosses())
    assert _ok(seg, 130.0, 20.0, 8.0, 8) == 0.0


def test_big_round_with_ordinary_turn_stays_a_cylinder():
    seg = _segmenter(_bosses())
    assert _ok(seg, 40.0, 60.0, BIG_R, SIDES) == 1.0


def test_small_round_keeps_its_cylinder():
    seg = _segmenter(_bosses())
    assert _ok(seg, 10.0, 10.0, SMALL_R, SIDES) == 1.0
