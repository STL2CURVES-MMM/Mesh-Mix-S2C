"""The second look's largest distance with its early stop (EFF_LOOK_STOP, 2026-12-24): a point is left once one face lies
no farther from it than the worst point so far, the points' own faces asked first. The number must be the present
loop's, bit for bit, in any order of the points and whichever faces are called their own, and the far side is checked by
one distance to the whole compound."""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import mms2c  # noqa: E402,F401
from mmm import cad  # noqa: E402


def _faces():
    """The faces of a ring (two concentric cylinders and two flat rings, whose boxes all hold each other's points) and of a
    ball inside it."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakeSphere
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    face = getattr(TopoDS, "Face_s", None) or TopoDS.Face
    out = []
    ring = BRepAlgoAPI_Cut(BRepPrimAPI_MakeCylinder(10.0, 4.0).Shape(), BRepPrimAPI_MakeCylinder(7.0, 4.0).Shape()).Shape()
    for shape in (ring, BRepPrimAPI_MakeSphere(3.0).Shape()):
        ex = TopExp_Explorer(shape, TopAbs_FACE)
        while ex.More():
            out.append(face(ex.Current()))
            ex.Next()
    return out


def _points(seed, n=60, radius=10.0):
    """Points on a cylinder of the ring pushed off it by up to 0.02, one of them by 0.3."""
    g = np.random.default_rng(seed)
    a, r = g.uniform(0, 2 * np.pi, n), radius + g.uniform(-0.02, 0.02, n)
    r[g.integers(n)] += 0.3
    return np.column_stack([r * np.cos(a), r * np.sin(a), g.uniform(0.5, 3.5, n)])


def _counted(monkeypatch):
    import OCP.BRepExtrema as X
    real, n = X.BRepExtrema_DistShapeShape, [0]

    def ask(*a):
        n[0] += 1
        return real(*a)
    monkeypatch.setattr(X, "BRepExtrema_DistShapeShape", ask)
    return n


@pytest.mark.parametrize("seed", [1, 2, 3, 4])
def test_the_same_number_bit_for_bit(seed):
    faces, P = _faces(), _points(seed)
    want = cad._look_nearest_max(faces, P)
    assert 0.25 < want < 0.35                                # the pushed point decides it
    for own in ([0], [1], [2, 3], list(range(len(faces)))):   # right or wrong about whose points they are
        assert cad._look_nearest_max(faces, P, own) == want
        assert cad._look_nearest_max(faces, P[::-1], own) == want


def test_it_agrees_with_one_distance_to_the_whole_compound():
    from OCP.BRep import BRep_Builder
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.TopoDS import TopoDS_Compound
    from OCP.gp import gp_Pnt

    faces, P = _faces(), _points(7)
    b, comp = BRep_Builder(), TopoDS_Compound()
    b.MakeCompound(comp)
    for f in faces:
        b.Add(comp, f)
    want = max(BRepExtrema_DistShapeShape(BRepBuilderAPI_MakeVertex(gp_Pnt(*map(float, p))).Vertex(), comp).Value() for p in P)
    assert cad._look_nearest_max(faces, P, [0]) == pytest.approx(want, abs=1e-12)


def test_it_asks_far_fewer_faces(monkeypatch):
    """Points on the inner cylinder: the outer one's box holds them all and comes first, so each asked both."""
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Cylinder

    faces, P = _faces(), _points(5, 200, 7.0)
    s = [BRepAdaptor_Surface(f) for f in faces]
    r = [x.Cylinder().Radius() if x.GetType() == GeomAbs_Cylinder else 0.0 for x in s]
    outer, inner = r.index(max(r)), next(i for i, x in enumerate(r) if abs(x - 7.0) < 1e-9)
    faces = [faces[outer], faces[inner]] + [f for i, f in enumerate(faces) if i not in (outer, inner)]
    n = _counted(monkeypatch)
    want = cad._look_nearest_max(faces, P)
    before, n[0] = n[0], 0
    assert cad._look_nearest_max(faces, P, [1]) == want
    assert before >= 2 * len(P)
    assert n[0] <= len(P) + 10 * len(faces)


def test_no_points_and_no_own_faces():
    faces = _faces()
    assert cad._look_nearest_max(faces, np.zeros((0, 3)), [0]) == 0.0
    P = _points(9)
    assert cad._look_nearest_max(faces, P, []) == cad._look_nearest_max(faces, P)


def _around(a, prec):
    """First-build figures on every side of the two comparisons rule A makes with a trial's figure a, to the last bit."""
    out = [0.0, a, a / 3, 3 * a, np.inf]
    for x in (a - prec, a + prec):
        out += [x, np.nextafter(x, -np.inf), np.nextafter(x, np.inf), np.nextafter(np.nextafter(x, np.inf), np.inf)]
    return [float(max(0.0, b)) for b in out]


@pytest.mark.parametrize("prec", [0.0, 1e-9, 1e-3, 1.0])
def test_rule_a_decides_the_same_on_a_trial_measured_only_as_far_as_it_needs(prec):
    faces, P = _faces(), _points(11)
    a = cad._look_nearest_max(faces, P)
    for b in _around(a, prec):
        for own in ([0], [2, 3]):
            for Q in (P, P[::-1]):
                got = cad._look_nearest_max(faces, Q, own, cad._look_against(b, prec))
                want = cad._look_wins(lambda m: b, lambda m: a, prec)
                assert cad._look_wins(lambda m: b, lambda m: got, prec) == want, (b, a, got)
                if a > b + prec:
                    assert b + prec < got <= a                          # it stopped at a point that is past
                elif a >= b - prec:
                    assert got == a                                     # neither comparison settled it early


def test_a_losing_trial_ends_at_its_first_far_point(monkeypatch):
    faces, P = _faces(), _points(12, 200, 7.0)
    n = _counted(monkeypatch)
    cad._look_nearest_max(faces, P, [0, 1])
    whole, n[0] = n[0], 0
    got = cad._look_nearest_max(faces, P, [0, 1], cad._look_against(0.0, 1e-6))
    assert got > 1e-6
    assert n[0] <= len(faces) < whole                                   # one point's faces, no more


def test_the_first_builds_figure_is_asked_before_the_trials():
    """_second_look gives the trial's measure what the first build's was; it reads it from the store."""
    asked = []
    cad._look_wins(lambda m: asked.append(("before", m)) or 1.0, lambda m: asked.append(("after", m)) or 1.0, 0.1)
    assert asked == [(w, m) for m in cad.LOOK_ORDER for w in ("before", "after")]
