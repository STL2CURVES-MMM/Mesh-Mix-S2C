"""The sketch step's speed switches (2026-11-23, efficiency group B; mmm/cad.py Segmenter._sketch_first):
EFF_SKETCH_LEAN (the tangent search in batches), EFF_SKETCH_KEPT (a patch that comes to nothing kept for the
mesh's later segmentations) and EFF_SKETCH_AHEAD (the stated arcs and lines searched in the workers) must leave
the segmentation as it was. The shapes are made here; no mesh is stored."""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
m3 = pytest.importorskip("manifold3d")

from mms2c import workers  # noqa: E402
from mmm import cad, meshio  # noqa: E402
from mmm.pipeline import auto_tolerance  # noqa: E402
from mmm.report import NULL  # noqa: E402
from test_seeds_ahead import _blas_core  # noqa: E402


def _outline(kind):
    """A closed outline: "free" has a wavy side no line or circle follows, between straight sides; "round" is a
    slot, two half circles and two lines, meshed finely (long arcs: the tangent test's and the stated pieces' work)."""
    if kind == "free":
        t = np.linspace(0.0, 1.0, 241)
        top = np.c_[40.0 * t, 12.0 + 2.5 * np.sin(5.0 * t) + 1.5 * t * t]
        return np.r_[top, [[40.0, 0.0], [0.0, 0.0]]][::-1]      # (anticlockwise)
    a = np.linspace(-np.pi / 2, np.pi / 2, 181)
    right = np.c_[30.0 + 8.0 * np.cos(a), 8.0 * np.sin(a)]
    left = np.c_[-8.0 * np.cos(a), -8.0 * np.sin(a)]
    return np.r_[right, left]


def _shell(kind):
    solid = m3.Manifold.extrude(m3.CrossSection([_outline(kind).tolist()]), 9.0, 3)
    mm = solid.to_mesh()
    return meshio.Shell(np.asarray(mm.vert_properties, dtype=float)[:, :3], np.asarray(mm.tri_verts, dtype=np.int64))


def _segmented(sh, monkeypatch, lean=False, kept=False, ahead=False):
    for name, on in (("_SKETCH_LEAN", lean), ("_SKETCH_KEPT", kept), ("_SKETCH_AHEAD", ahead)):
        monkeypatch.setattr(cad, name, on)
    monkeypatch.setattr(cad, "_SKETCH_LOG", True)
    tol = auto_tolerance(float(np.linalg.norm(sh.V.max(0) - sh.V.min(0))), "cad", 0.9)
    seg = cad.Segmenter(sh.V, sh.F, sh.topo, tol, NULL)
    SAID[:] = []
    seg.run()
    return seg, list(SAID)


SAID = []       # what each call of the sketch step returned (surfaces made, their triangles, arcs and lines left)
REAL = cad.Segmenter._sketch_first


def _sketch(self, *a, **k):
    out = REAL(self, *a, **k)
    SAID.append(out)
    return out


@pytest.mark.parametrize("kind", ["free", "round"])
def test_the_sketch_switches_leave_the_segmentation_as_it_was(kind, monkeypatch, capsys):
    monkeypatch.setenv("DESIGN_TIERS", "1")
    monkeypatch.setenv("DESIGN_SKETCH", "1")
    monkeypatch.setattr(cad, "SKETCH_AHEAD_POINTS", 20)
    monkeypatch.setattr(cad.Segmenter, "_sketch_first", _sketch)
    monkeypatch.setattr(cad, "_SKETCH_KEEP", {})
    if "OPENBLAS_CORETYPE" not in os.environ:
        core = _blas_core()
        if core is None:
            pytest.skip("the workers can't be put on this process's BLAS kernel")
        monkeypatch.setenv("OPENBLAS_CORETYPE", core)
    workers.stop()      # (workers an earlier test left would be on the kernel they pinned for themselves)
    sh = _shell(kind)
    plain, said0 = _segmented(sh, monkeypatch)
    assert said0, "the sketch step never ran"
    lean, said1 = _segmented(sh, monkeypatch, lean=True)
    assert said1 == said0 and lean._seg_hash() == plain._seg_hash()
    first, said2 = _segmented(sh, monkeypatch, lean=True, kept=True)
    again, said3 = _segmented(sh, monkeypatch, lean=True, kept=True)
    assert said2 == said0 and said3 == said0
    assert first._seg_hash() == plain._seg_hash() and again._seg_hash() == plain._seg_hash()
    if kind == "round":
        assert any(cad._SKETCH_KEEP.values()), "no patch was kept: the test showed nothing"
    workers.start(len(sh.F))
    try:
        assert workers.get() is not None
        capsys.readouterr()
        ahead, said4 = _segmented(sh, monkeypatch, ahead=True)
        out = capsys.readouterr().out
    finally:
        workers.stop()
    assert said4 == said0 and ahead._seg_hash() == plain._seg_hash()
    assert [r.kind for r in ahead.regions] == [r.kind for r in plain.regions]
    assert " 0 with their stated pieces searched" not in out, "the workers took no part: the test showed nothing"
