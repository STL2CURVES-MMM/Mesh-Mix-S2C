"""A body's "chords" reading (booking.chords) is the Segmenter's own measurement against the body's
fit tolerance, the line stated.applies() cuts at, and each Segmenter asks its tray once (stated_past). The shapes are
made here; no mesh is stored."""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
m3 = pytest.importorskip("manifold3d")

from mms2c import booking, carts as K, route as R  # noqa: E402
from mmm import cad, meshio, stated  # noqa: E402
from mmm.report import NULL  # noqa: E402

STD = {"DESIGN_STATED_COARSE": "1", R.STANDING_MARK: "DESIGN_STATED_COARSE"}
ON = {R.ROUTE_SWITCH: "on"}


def _shell(sides, r=10.0, h=20.0):
    mm = m3.Manifold.cylinder(h, r, r, sides).to_mesh()
    return meshio.Shell(np.asarray(mm.vert_properties, dtype=float)[:, :3], np.asarray(mm.tri_verts, dtype=np.int64))


@pytest.mark.parametrize("sides,past", [(24, True), (96, False)])
def test_the_body_reading_is_the_segmenters_own_line(sides, past):
    sh = _shell(sides)
    tol = 0.01
    seg = cad.Segmenter(sh.V, sh.F, sh.topo, tol, NULL)
    t = booking.chords(None, [sh], tol, tol, None, "body 1")
    r = t.case.reading("chords")
    assert r.value == (K.CHORDS_PAST if past else K.CHORDS_WITHIN)
    # (DESIGN_CASE_SAG: the case reads its own sag, in both directions, and keeps the segmenter's beside it; on a cylinder the two agree)
    assert r.data.get("segmenter", r.data["sag"]) == [pytest.approx(seg.deflection, rel=0, abs=0)] and (seg.deflection > tol) is past
    assert r.data["sag"] == [pytest.approx(seg.deflection, rel=0.01)]


def test_a_flat_body_has_too_little_to_read():
    mm = m3.Manifold.cube((10, 10, 10)).to_mesh()
    sh = meshio.Shell(np.asarray(mm.vert_properties, dtype=float)[:, :3], np.asarray(mm.tri_verts, dtype=np.int64))
    r = booking.chords(None, [sh], 0.01, 0.01, None, "body 1").case.reading("chords")
    assert not r.decided and r.because == R.TOO_LITTLE


@pytest.mark.parametrize("env,want", [({**ON, **STD}, True), (STD, True), ({**ON, "DESIGN_STATED_COARSE": "0"}, False),
                                      ({}, False)])
def test_each_segmenter_asks_its_tray_once(env, want):
    """A coarse cylinder (24 sides, sag past 0.01): the stated rules hold past the tolerance where the tray lays the
    instrument out or the switch forces it, and applies() reads what the Segmenter was told."""
    sh = _shell(24)
    tray = booking.chords(R.REGISTRY.pull(R.Case("file", "test"), env=env), [sh], 0.01, 0.01, None, "body 1")
    with R.working_from(tray):
        seg = cad.Segmenter(sh.V, sh.F, sh.topo, 0.01, NULL)
    assert seg.stated_past is want
    assert stated._past(seg) is want
