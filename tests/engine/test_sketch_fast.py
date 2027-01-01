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
from test_seeds_ahead import _blas_core, _fresh_workers  # noqa: E402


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
    if workers.WORKERS < 2:
        # (a machine of two or three cores keeps one worker, and workers.start starts no pool for one: GitHub's
        # Linux machine for private repositories is such a machine, and these tests failed there as "the workers
        # never took part", 2026-12-01, with or without the change under test)
        pytest.skip("this machine has too few cores for a worker pool (workers.WORKERS is 1)")
    _fresh_workers()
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


def _in_and_out(sh, monkeypatch, own, kept):
    """What the sketch step gives in three segmentations of one mesh in one process: with its round walls
    already standing on exact cylinders; as it comes; and with them again: [(surfaces, triangles, arcs left, the labels)]."""
    monkeypatch.setattr(cad, "_SKETCH_KEEP", {})
    monkeypatch.setattr(cad, "_SKETCH_KEPT", kept)
    monkeypatch.setattr(cad, "_SKETCH_KEPT_OWN", own)
    monkeypatch.setattr(cad, "_SKETCH_EXACT_SKIP", True)
    tol = auto_tolerance(float(np.linalg.norm(sh.V.max(0) - sh.V.min(0))), "cad", 0.9)
    out = []
    for walls in (True, False, True):
        seg = cad.Segmenter(sh.V, sh.F, sh.topo, tol, NULL)
        FOUND[:] = []

        def look(self, sf_lab, *a, walls=walls, **k):
            if walls:
                for part in _walls(self):
                    prim = cad.Cylinder(np.array([part[0], 0.0, 0.0]), np.array([0.0, 0.0, 1.0]), part[1])
                    prim.exact, prim.locked = self.exact_lim, True
                    self.label[part[2]] = len(self.regions)
                    self.regions.append(cad.Region(prim, part[2], 1.0))
            got = REAL(self, sf_lab, *a, **k)
            FOUND.append(got + (self.label.copy(),))
            raise _Enough
        monkeypatch.setattr(cad.Segmenter, "_sketch_first", look)
        with pytest.raises(_Enough):
            seg.run()
        out.append(FOUND[0])
    return out


FOUND = []


class _Enough(BaseException):
    pass


def _walls(seg):
    """The slot's wall in two halves, each given to the cylinder of its round end (the straight sides too: the step takes the
    wall as one patch, and asks whether all of it stands on cylinders): (centre's x, radius, triangles)."""
    c = seg.V[seg.F].mean(1)
    side = np.abs(seg.fn[:, 2]) < 0.5
    return [(30.0, 8.0, np.nonzero(side & (c[:, 0] >= 15.0))[0]), (0.0, 8.0, np.nonzero(side & (c[:, 0] < 15.0))[0])]


def test_an_answer_that_hangs_on_the_surfaces_is_not_kept(monkeypatch):
    """a patch standing on exact cylinders in one segmentation is looked at again in the next, where none
    stands yet. With DESIGN_SKETCH_KEPT_OWN the step gives what it gives with nothing kept."""
    monkeypatch.setenv("DESIGN_TIERS", "1")
    monkeypatch.setenv("DESIGN_SKETCH", "1")
    sh = _shell("round")
    plain = _in_and_out(sh, monkeypatch, False, False)
    cured = _in_and_out(sh, monkeypatch, True, True)
    for a, b in zip(plain, cured):
        assert a[:3] == b[:3] and np.array_equal(a[3], b[3])
    assert any(cad._SKETCH_KEEP.values()), "no patch was kept: the test showed nothing"
    monkeypatch.setattr(cad.keptcheck, "ON", False)     # (the check mode uses the fresh answer here: the old fault couldn't show)
    today = _in_and_out(sh, monkeypatch, False, True)
    assert today[0][:3] == plain[0][:3]
    assert today[1][:3] != plain[1][:3], "the memory as it was gives the same here: the test shows nothing"
