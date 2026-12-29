"""fidelity._FaceDist (EFF_EXACT_FACE) must give exactly what BRepExtrema_DistShapeShape gives, point to face: it only sets the
face's extrema up once and classifies them nearest first. Checked on analytic faces, on the same faces made B-splines (where a
point has several surface extrema), and on faces cut by holes (extrema off the trim, and on its outline)."""
import numpy as np
import pytest

from mmm import fidelity


def _faces(shape):
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    out, ex = [], TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        out.append(TopoDS.Face(ex.Current()))
        ex.Next()
    return out


def _shapes():
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.BRepBuilderAPI import BRepBuilderAPI_NurbsConvert
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakeSphere, BRepPrimAPI_MakeTorus
    from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
    box = BRepPrimAPI_MakeBox(gp_Pnt(-5, -5, -5), 10.0, 10.0, 10.0).Shape()
    holed = BRepAlgoAPI_Cut(box, BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(0, 0, -6), gp_Dir(0, 0, 1)), 2.5, 12.0).Shape()).Shape()
    torus = BRepPrimAPI_MakeTorus(6.0, 1.5).Shape()
    ball = BRepAlgoAPI_Cut(BRepPrimAPI_MakeSphere(4.0).Shape(), BRepPrimAPI_MakeBox(gp_Pnt(0, 0, 0), 5.0, 5.0, 5.0).Shape()).Shape()
    out = [holed, torus, ball]
    out += [BRepBuilderAPI_NurbsConvert(s, True).Shape() for s in out]
    return out


def _points(n, half, seed):
    return np.random.default_rng(seed).uniform(-half, half, (n, 3))


@pytest.mark.parametrize("k", range(6))
def test_face_dist_equals_dist_shape_shape(k):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.gp import gp_Pnt
    shape = _shapes()[k]
    X = _points(60, 9.0, k)
    for face in _faces(shape):
        fd = fidelity._FaceDist(face)
        for x in X:
            v = BRepBuilderAPI_MakeVertex(gp_Pnt(*x)).Vertex()
            ref = BRepExtrema_DistShapeShape(v, face)
            got, foot = fd.distance(x, v)
            assert ref.IsDone() and ref.NbSolution()
            assert got == pytest.approx(ref.Value(), abs=1e-12, rel=0)
            assert np.linalg.norm(np.array(foot) - x) == pytest.approx(got, abs=1e-9)


@pytest.mark.parametrize("vtol", [1e-5, 1e-6])
def test_edge_end_left_to_the_vertex(vtol):
    """An edge's own end point can lie off its vertex (test part 2's rims, 6e-6): DistShapeShape leaves an edge extremum at the
    range's end to the vertex when the vertex is within its tolerance of it, and keeps it otherwise (isOnBoundary); _FaceDist
    must do the same, or it reports a foot off the face. A box whose vertices are moved by up to 4e-6 a coordinate, with
    tolerance 1e-5 (left to the vertex) or 1e-6 (kept), probed at points whose foot on an edge is its end."""
    from OCP.BRep import BRep_Builder, BRep_Tool
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy, BRepBuilderAPI_MakeVertex
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    from OCP.TopAbs import TopAbs_VERTEX
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    from OCP.gp import gp_Pnt
    box = BRepBuilderAPI_Copy(BRepPrimAPI_MakeBox(gp_Pnt(-5, -5, -5), 10.0, 10.0, 10.0).Shape()).Shape()
    b, rng, seen, ex = BRep_Builder(), np.random.default_rng(3), [], TopExp_Explorer(box, TopAbs_VERTEX)
    while ex.More():                             # each vertex once (the explorer meets it once per edge)
        v = TopoDS.Vertex(ex.Current())
        ex.Next()
        if any(v.IsSame(w) for w in seen):
            continue
        seen.append(v)
        p = np.array(BRep_Tool.Pnt_s(v).Coord()) + rng.uniform(-4e-6, 4e-6, 3)
        b.UpdateVertex(v, gp_Pnt(*p), vtol)
    X = []
    for c in np.array(np.meshgrid([-5, 5], [-5, 5], [-5, 5])).T.reshape(-1, 3).astype(float):
        for axis in range(3):                    # off the corner, square to one edge through it: the foot is the edge's end
            for s in (1e-6, 3e-6, 2e-5):
                for other in range(3):
                    if other != axis:
                        x = c.copy()
                        x[other] += s * np.sign(c[other])
                        X.append(x)
    for face in _faces(box):
        fd = fidelity._FaceDist(face)
        for x in X:
            v = BRepBuilderAPI_MakeVertex(gp_Pnt(*x)).Vertex()
            ref = BRepExtrema_DistShapeShape(v, face)
            got, _ = fd.distance(x, v)
            assert got == pytest.approx(ref.Value(), abs=1e-12, rel=0)


def test_exact_distances_same_with_and_without(monkeypatch):
    for k, shape in enumerate(_shapes()):
        X = _points(80, 9.0, 10 + k)
        monkeypatch.setattr(fidelity, "EXACT_FACE", False)
        d0, _ = fidelity.exact_distances(shape, X)
        monkeypatch.setattr(fidelity, "EXACT_FACE", True)
        d1, _ = fidelity.exact_distances(shape, X[:40])
        d2, _ = fidelity.exact_distances(shape, X[40:])     # (the faces set up by the first call are used again)
        assert np.array_equal(d0, np.r_[d1, d2])


def test_switch_on_by_default():
    import os
    if os.environ.get("EFF_EXACT_FACE") is None:
        assert fidelity.EXACT_FACE is True
