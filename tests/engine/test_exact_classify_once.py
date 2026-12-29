"""Exact distances on thread faces took about 0.9 s a point (an M6 screw: 10 hours for the
judge's 40,000 points). On a thread flank (a strip 1,211 x 2 poles, 53 outline edges), 85-90% of the time was the face
classifier, called once per seed, and the ~45 seeds of a point settled on 3 distinct feet. With classify_once (the
judge's), each distinct foot is classified once and the answers are the same."""
import numpy as np
import pytest

pytest.importorskip("OCP")
import mms2c  # noqa: F401,E402  (first: the workers' BLAS kernel)
import OCP.BRepClass  # noqa: E402
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace  # noqa: E402
from OCP.Geom import Geom_CylindricalSurface, Geom_RectangularTrimmedSurface  # noqa: E402
from OCP.GeomConvert import GeomConvert  # noqa: E402
from OCP.gp import gp_Ax3, gp_Dir, gp_Pnt  # noqa: E402

from mms2c import judge as J  # noqa: E402
from mmm import fidelity  # noqa: E402


def _face():
    """A B-spline strip of a cylinder (r 10, a third of a turn, 30 high): seeded when EXACT_POLES is lowered."""
    cyl = Geom_CylindricalSurface(gp_Ax3(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), 10.0)
    bs = GeomConvert.SurfaceToBSplineSurface_s(Geom_RectangularTrimmedSurface(cyl, 0.0, 2.6, 0.0, 30.0))
    return BRepBuilderAPI_MakeFace(bs, 0.3, 2.3, 0.0, 30.0, 1e-7).Face()


def _seeds(face):
    # (the judge's lengths for a part 40 across, put back after: _set_lengths sets module globals, and TRUE_SEAM left
    # at 0.1 turned test_judge_honest's seam case odd when it ran later in the same process)
    g = {k: getattr(J, k) for k in J.UNIT_SCALED}
    try:
        J._set_lengths(40.0)
        return _seeds_at(face)
    finally:
        for k, v in g.items():
            setattr(J, k, v)


def _seeds_at(face):
    notes = {}
    tess, owner, _ = J.tessellate(face, [face], J.DEFLECTION * 50, notes=notes)
    return (np.asarray(tess.vertices), np.asarray(tess.faces), owner, notes["_uv"])


def test_classify_once_gives_the_same_answers_with_fewer_classifications(monkeypatch):
    monkeypatch.setattr(fidelity, "EXACT_POLES", 1)
    face = _face()
    seeds = _seeds(face)
    rng = np.random.default_rng(3)
    t = rng.uniform(0.3, 2.3, 200)
    X = np.c_[10 * np.cos(t), 10 * np.sin(t), rng.uniform(0, 30, 200)] + rng.normal(size=(200, 3)) * 0.5
    calls = [0]
    real = OCP.BRepClass.BRepClass_FaceClassifier

    def counted(*a):
        calls[0] += 1
        return real(*a)

    monkeypatch.setattr(OCP.BRepClass, "BRepClass_FaceClassifier", counted)
    fidelity._FACE_DIST[0] = None
    before = dict(fidelity.EXACT_STATS)
    d0, n0 = fidelity.exact_distances(face, X, seeds=seeds)
    assert fidelity.EXACT_STATS["seeded"] > before["seeded"]     # (the seeded path ran)
    c0, calls[0] = calls[0], 0
    d1, n1 = fidelity.exact_distances(face, X, seeds=seeds, classify_once=True)
    c1 = calls[0]
    assert np.array_equal(d0, d1) and np.array_equal(n0, n1)
    assert c1 < c0, (c0, c1)
