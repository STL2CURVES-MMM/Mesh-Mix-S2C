"""mmm/screwlook.py (DESIGN_THREAD_LOOK): the distance to a thread's faces by the thread's own formula, for all points at once, is the one
OpenCascade's search finds, on true threads and beside them; its triangles lie on the face; a thread's border is known beforehand."""
import numpy as np
import pytest

import mms2c  # noqa: F401
from mms2c import build, threads
from mmm import cad, fidelity, screwlook
from OCP.BRep import BRep_Builder
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_Transform
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.TopoDS import TopoDS, TopoDS_Compound
from OCP.gp import gp_Ax1, gp_Ax3, gp_Cylinder, gp_Dir, gp_Pnt, gp_Trsf

PROFILE = [(0.0, 4.2), (0.55, 4.9), (0.7, 4.9), (1.25, 4.2)]     # a small thread: up a flank, along the crest, down the other, root to the next


@pytest.fixture(autouse=True)
def on(monkeypatch):
    monkeypatch.setattr(screwlook, "ON", True)
    monkeypatch.setattr(screwlook, "_KEPT", [None, None])


def thread(hand=1.0):
    return threads.Helical([0, 0, 0], np.array([0, 0, 1.0]), hand * 1.5 / (2 * np.pi), PROFILE + [(1.5, 4.2)], True)


def face(m, monkeypatch, u=(0.3, 15.0)):
    """One piece of the profile as the build makes it, over the angles u."""
    monkeypatch.setattr(build, "thread_reach", lambda f: (u, (0.0, m.length)))
    return BRepBuilderAPI_MakeFace(build._thread_surface(None, m), 1e-6).Face()


def leaning(shape):
    t = gp_Trsf()
    t.SetRotation(gp_Ax1(gp_Pnt(1, 2, 3), gp_Dir(1, 1, 0.3)), 0.7)
    return TopoDS.Face(BRepBuilderAPI_Transform(shape, t, True).Shape())


def compound(faces):
    b, c = BRep_Builder(), TopoDS_Compound()
    b.MakeCompound(c)
    for f in faces:
        b.Add(c, f)
    return c


def flanks(monkeypatch, hand=1.0):
    h = thread(hand)
    return [threads.Flank(h, PROFILE[0], PROFILE[1]), threads.Flank(h, PROFILE[2], PROFILE[3])]


def points_near(m, n=120, off=0.05, u=(0.3, 15.0)):
    g = np.random.default_rng(3)
    return m.point(g.uniform(-0.1, m.length + 0.1, n), g.uniform(u[0] - 0.2, u[1] + 0.2, n)) + g.normal(scale=off, size=(n, 3))


@pytest.mark.parametrize("hand", [1.0, -1.0])
@pytest.mark.parametrize("off", [0.0, 0.05, 0.6])
def test_same_distance_as_the_search(monkeypatch, hand, off):
    m = flanks(monkeypatch, hand)[0]
    f = face(m, monkeypatch)
    X = points_near(m, 60, off)
    d, near = screwlook.made(f).distance(X)
    monkeypatch.setattr(screwlook, "ON", False)
    want, _ = fidelity.exact_distances(f, X)
    assert np.abs(d - want).max() < 1e-6
    assert np.abs(np.linalg.norm(X - near, axis=1) - d).max() < 1e-9


def test_a_rounded_root_and_a_leaning_axis(monkeypatch):
    h = thread()
    m = threads.ArcFlank(h, (0.2, 4.3), (0.9, 4.3), (0.55, 4.8), float(np.hypot(0.35, 0.5)))
    f = leaning(face(m, monkeypatch))
    look = screwlook.made(f)
    assert look is not None and look.s.kind == "Screw"
    X = np.array([[p.X(), p.Y(), p.Z()] for p in (gp_Pnt(*map(float, q)).Transformed(_lean()) for q in points_near(m, 60))])
    monkeypatch.setattr(screwlook, "ON", False)
    assert np.abs(look.distance(X)[0] - fidelity.exact_distances(f, X)[0]).max() < 1e-6


def _lean():
    t = gp_Trsf()
    t.SetRotation(gp_Ax1(gp_Pnt(1, 2, 3), gp_Dir(1, 1, 0.3)), 0.7)
    return t


def test_triangles_lie_on_the_face_and_cover_it(monkeypatch):
    f = face(flanks(monkeypatch)[0], monkeypatch)
    look = screwlook.made(f)
    P, T, uv = look.triangles(0.004)
    assert look.distance(P)[0].max() < 1e-7
    assert look.distance(P[T].mean(1))[0].max() < 0.004
    g = GProp_GProps()
    BRepGProp.SurfaceProperties_s(f, g, 1e-6)
    a = 0.5 * np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1).sum()
    assert abs(a / g.Mass() - 1) < 2e-3
    # (and tessellate hands them on, turned as the face's outside is)
    for s in (f, TopoDS.Face(f.Reversed())):
        V, F, _ = fidelity.tessellate(s, 0.004)
        n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]).sum(0)
        monkeypatch.setattr(screwlook, "ON", False)
        W, G, _ = fidelity.tessellate(s, 0.004)
        monkeypatch.setattr(screwlook, "ON", True)
        assert n @ np.cross(W[G[:, 1]] - W[G[:, 0]], W[G[:, 2]] - W[G[:, 0]]).sum(0) > 0


@pytest.mark.parametrize("spoil", [0.0, 0.03, 0.2])
def test_the_comparison_says_the_same(monkeypatch, spoil):
    ms = flanks(monkeypatch)
    shape = compound(face(m, monkeypatch) for m in ms)
    Vs, Fs, base = [], [], 0
    for m in ms:
        P, T, _ = screwlook.made(face(m, monkeypatch)).triangles(0.002)
        Vs.append(P + [spoil, 0, 0])
        Fs.append(T + base)
        base += len(P)
    mesh = [(np.vstack(Vs), np.vstack(Fs))]
    said = {}
    for how in (True, False):
        monkeypatch.setattr(screwlook, "ON", how)
        said[how] = fidelity.compare(shape, mesh, 0.01, n_points=3000)
    a, b = (fidelity.Verdict(said[k], 0.01) for k in (True, False))
    assert a.ok == b.ok and a.face_poor == b.face_poor
    assert abs(said[True]["to_shape"]["max"] - said[False]["to_shape"]["max"]) < 0.1 * max(0.01, spoil)


def test_a_band_that_runs_past_one_turn_of_its_cylinder():
    # (its own angles run from -1 to 5: a point at 5.5 - 2 pi is off the face, one at 4.5, which a search names -1.78, is on it)
    f = BRepBuilderAPI_MakeFace(gp_Cylinder(gp_Ax3(), 5.0), -1.0, 5.0, 0.0, 2.0).Face()
    look = screwlook.made(f)
    X = np.array([[5.01 * np.cos(t), 5.01 * np.sin(t), 1.0] for t in (4.5, 5.14, 0.0, -0.99)])
    d = look.distance(X)[0]
    assert np.allclose(d[[0, 2, 3]], 0.01, atol=1e-9) and d[1] > 0.5


def test_what_is_no_thread_is_left_alone(monkeypatch):
    from OCP.Geom import Geom_BSplineSurface
    from OCP.GeomConvert import GeomConvert
    from OCP.Geom import Geom_CylindricalSurface, Geom_RectangularTrimmedSurface
    s = GeomConvert.SurfaceToBSplineSurface_s(Geom_RectangularTrimmedSurface(Geom_CylindricalSurface(gp_Ax3(), 5.0), 0.0, 2.0, 0.0, 3.0))
    f = BRepBuilderAPI_MakeFace(s, 1e-6).Face()
    assert isinstance(s, Geom_BSplineSurface) and screwlook.made(f) is None
    assert screwlook.of(compound([f])) == {}
    monkeypatch.setattr(screwlook, "ON", False)
    assert screwlook.of(compound([face(flanks(monkeypatch)[0], monkeypatch)])) == {}


def test_a_threads_borders_are_built_once():
    from types import SimpleNamespace as N
    from mmm.fitting import Cylinder, Plane
    h = thread()
    flank, up = N(kind="freeform", model=threads.Flank(h, PROFILE[0], PROFILE[1])), np.array([0, 0, 1.0])
    crest, square = Cylinder(np.zeros(3), up, 4.9), Plane(np.array([0, 0, 3.0]), up)
    beside, leaning_plane = Cylinder(np.array([0.5, 0, 0]), up, 4.9), Plane(np.array([0, 0, 3.0]), np.array([0, 0.6, 0.8]))
    assert [cad._cuts_thread([flank, q], 0.01) for q in (crest, square, beside, leaning_plane)] == [True, True, False, False]
    assert not cad._cuts_thread([crest, square], 0.01)
