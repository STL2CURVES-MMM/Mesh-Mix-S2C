"""EFF_TESS_SHAPE (mmm/cad.py _kept_by_shape, mmm/fidelity.py same_triangles; 2026-12-30, speed only): the triangles a building round measures by are kept by a face's shape
alone, without its stated tolerances. What is kept must be, to the last bit, what meshing the face again gives, whatever its tolerance has become; a face whose shape changed
is meshed. The faces are made here."""
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import mms2c  # noqa: E402,F401  (first: the engine's own BLAS kernel)
from mmm import cad, fidelity, keptcheck, roundcores  # noqa: E402

GAPS = (1e-7, 1e-5, 1e-3, 3e-3, 1e-2, 5e-2)       # stated edge tolerances, from a face that fits its outline to one that hardly does


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    monkeypatch.setattr(cad, "_TESS_SHAPE", True)
    monkeypatch.setattr(fidelity, "TESS_TRUE", True)
    monkeypatch.setattr(roundcores, "pool", lambda: None)
    cad._cache_clear()
    yield
    cad._cache_clear()


def _ring(R=32.5, w=0.01):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeWire
    from OCP.gp import gp_Ax2, gp_Circ, gp_Dir, gp_Pln, gp_Pnt
    ax = gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1))
    outer, inner = (BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(gp_Circ(ax, r)).Edge()).Wire() for r in (R, R - w))
    mk = BRepBuilderAPI_MakeFace(gp_Pln(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), outer)
    inner.Reverse()
    mk.Add(inner)
    return mk.Face()


def _strip(bend=0.4, off=0.0, length=6.0):
    """A long narrow freeform strip, its end edge standing ``off`` the surface, as a rounded edge of ours between two walls."""
    from OCP.BRep import BRep_Builder, BRep_Tool
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_NurbsConvert
    from OCP.gp import gp_Ax3, gp_Cylinder, gp_Dir, gp_Pnt
    f = roundcores._faces_in(BRepBuilderAPI_NurbsConvert(BRepBuilderAPI_MakeFace(gp_Cylinder(gp_Ax3(gp_Pnt(1, 2, 3), gp_Dir(0, 1, 2)), bend), 0.1, 1.2, 0.0, length).Face()).Shape())[0]
    if off:
        from OCP.TopAbs import TopAbs_EDGE
        from OCP.TopExp import TopExp_Explorer
        from OCP.TopLoc import TopLoc_Location
        from OCP.TopoDS import TopoDS
        from OCP.gp import gp_Vec
        e = TopoDS.Edge(TopExp_Explorer(f, TopAbs_EDGE).Current())
        c = BRep_Tool.Curve_s(e, 0.0, 1.0)
        BRep_Builder().UpdateEdge(e, c.Translated(gp_Vec(0, off, 0)), TopLoc_Location(), off)
    return f


def _stated(face, gap):
    """The same face, its edges stating ``gap``."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
    from OCP.ShapeFix import ShapeFix_ShapeTolerance
    from OCP.TopAbs import TopAbs_EDGE
    c = BRepBuilderAPI_Copy(face, True, False).Shape()
    ShapeFix_ShapeTolerance().SetTolerance(c, gap, TopAbs_EDGE)
    return roundcores._faces_in(c)[0]


def _asked(faces, d):
    V, F, own, UV, frm = cad._tessellated_uv(faces, d)
    return V.tobytes(), F.tobytes(), own.tobytes(), UV.tobytes(), tuple(sorted(frm))


def _kept():
    return cad._cache["n"]["faces' triangles kept by shape"]


FACES = {"ring": (_ring, 0.05), "strip": (_strip, 0.01), "strip with a loose end": (lambda: _strip(off=0.02), 0.01), "short strip": (lambda: _strip(0.05, length=0.03), 0.01)}


@pytest.mark.parametrize("name", FACES)
def test_what_is_kept_is_what_meshing_again_gives(name):
    make, d = FACES[name]
    face, took = make(), 0
    fresh = {}
    for g in GAPS:
        cad._cache_clear()
        fresh[g] = _asked([_stated(face, g)], d)
    for a in GAPS:
        for b in GAPS:
            cad._cache_clear()
            assert _asked([_stated(face, a)], d) == fresh[a]
            assert _asked([_stated(face, b)], d) == fresh[b], (a, b)
            took += _kept() and a != b
    assert took         # (kept at least somewhere: the test would pass with nothing kept)


def _judged(w, spill, gap, d=0.01):
    """How _true_to_face takes a flat strip 10 by ``w`` whose first triangles reach ``spill`` past its side, and what it judged them by."""
    from OCP.BRep import BRep_Tool
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
    from OCP.TopLoc import TopLoc_Location
    from OCP.gp import gp_Dir, gp_Pln, gp_Pnt

    from mmm import meshguard
    plane, loc = gp_Pln(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), TopLoc_Location()
    face, wide = (BRepBuilderAPI_MakeFace(plane, 0.0, 10.0, 0.0, x).Face() for x in (w, w + spill))
    meshguard.mesh(wide, d)
    seen = {}
    tri, keep, how, _ = fidelity._true_to_face(face, BRep_Tool.Triangulation_s(wide, loc), loc, d, 0.25, gap, seen)
    return how, tri.NbTriangles() if keep is None else int(keep.sum()), {**seen, "how": how}


@pytest.mark.parametrize("w, spill", [(4.0, 0.0), (4.0, 0.01), (4.0, 0.1), (4.0, 0.5), (0.02, 0.0), (0.02, 0.004), (0.02, 0.03)])
def test_the_stated_tolerance_decides_only_where_it_does(w, spill):
    """Triangles that reach past the face are taken with a large stated tolerance and made finer with a small one. What was learned with one answers for another
    exactly where the engine, asked again, takes the same first triangles."""
    got = {g: _judged(w, spill, g) for g in GAPS}
    for a in GAPS:
        for b in GAPS:
            if fidelity.same_triangles(got[a][2], b):
                assert got[a][:2] == got[b][:2], (a, b)
            elif got[a][0] == "true":
                assert got[b][0] != "true", (a, b)      # (nothing is asked again without need)
    if spill >= 0.1:
        assert {got[g][0] == "true" for g in GAPS} == {True, False} or spill == 0.5


def test_another_shape_or_fineness_or_side_is_meshed():
    face = _strip()
    _asked([face], 0.01)
    _asked([_strip(length=6.0 + 1e-9)], 0.01)
    _asked([_stated(face, 1e-3)], 0.02)
    _asked([cad.TopoDS.Face(_stated(face, 1e-3).Reversed())], 0.01)
    assert _kept() == 0
    _asked([_stated(face, 1e-3)], 0.01)
    assert _kept() == 1


def test_the_face_handed_on_is_the_one_asked_about():
    a, b = _stated(_strip(), 1e-3), _stated(_strip(), 4e-3)
    cad._tessellated_uv([a], 0.01)
    frm = cad._tessellated_uv([b], 0.01)[4]
    assert _kept() == 1 and fidelity._edge_gaps(cad.make_compound([frm[0]])) == [4e-3]


def test_off_nothing_is_kept_by_shape(monkeypatch):
    monkeypatch.setattr(cad, "_TESS_SHAPE", False)
    _asked([_stated(_strip(), 1e-3)], 0.01)
    _asked([_stated(_strip(), 4e-3)], 0.01)
    assert _kept() == 0 and not cad._cache["tess_shape"]


def test_with_workers_the_same(monkeypatch):
    """The workers' answers are kept as those made here, and only what changed is sent."""
    faces = [_strip(length=2.0 + 0.1 * k) for k in range(10)]
    here = _asked([_stated(f, 2e-3) for f in faces], 0.01)
    cad._cache_clear()
    sent, own = [], roundcores.triangles
    monkeypatch.setattr(roundcores, "triangles", lambda fs, d, held=None: sent.append(len(fs)) or own(fs, d, held))
    with ThreadPoolExecutor(2) as p:
        monkeypatch.setattr(roundcores, "pool", lambda: p)
        _asked([_stated(f, 1e-3) for f in faces], 0.01)
        assert len(cad._cache["tess_shape"]) == 10
        assert _asked([_stated(f, 2e-3) for f in faces], 0.01) == here
    assert sent == [10] and _kept() == 10


def test_the_audit_sees_a_wrong_answer(monkeypatch):
    monkeypatch.setattr(keptcheck, "ON", True)
    a, b, c = (_stated(_strip(), g) for g in (1e-3, 2e-3, 4e-3))
    n0 = keptcheck.counts().get("face triangles by shape", (0, 0))
    _asked([a], 0.01)
    _asked([b], 0.01)
    n1 = keptcheck.counts()["face triangles by shape"]
    assert (n1[0] - n0[0], n1[1] - n0[1]) == (1, 0)
    (key, (x, why)), = cad._cache["tess_shape"].items()
    cad._cache["tess_shape"][key] = (x[0] + 1.0, x[1], x[2]), why
    _asked([c], 0.01)
    n2 = keptcheck.counts()["face triangles by shape"]
    keptcheck.reset()       # (the planted one is no finding: conftest.py)
    assert (n2[0] - n1[0], n2[1] - n1[1]) == (1, 1)
