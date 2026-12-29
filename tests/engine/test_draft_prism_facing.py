"""A hole and a boss of one radius on one axis (mms2c/prism.py, DESIGN_PRISM_FACING): two features, each facing its own way. Made meshes."""
import mms2c  # noqa: F401  (before numpy)
import numpy as np
import pytest

from mms2c import prism
from mms2c.features import FLOAT_TOL, TOL, Mesh


@pytest.fixture(autouse=True)
def _no_grid_search(monkeypatch):
    """The search for the grid a file was written on takes a good part of a second a mesh, and the extrusion reading doesn't use its answer."""
    from mmm import precision
    monkeypatch.setattr(precision, "step_of", lambda V, F: None)


def _wheel(neck, path):
    """A cable wheel for two bearings: a seat of radius 11 in each flange, a neck of radius neck between them, a bore of 7."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
    from OCP.StlAPI import StlAPI_Writer
    from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
    from mms2c.features import load_stl
    from mmm import meshguard
    cyl = lambda r, h, z=0.0: BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(0, 0, z), gp_Dir(0, 0, 1)), r, h).Shape()
    s = cyl(25, 9)
    for b in (cyl(neck, 38), cyl(25, 9, 29)):
        s = BRepAlgoAPI_Fuse(s, b).Shape()
    for b in (cyl(7, 60, -10), cyl(11, 8, -1), cyl(11, 8, 31)):
        s = BRepAlgoAPI_Cut(s, b).Shape()
    meshguard.mesh(s, 0.1, False, 0.5, True)
    StlAPI_Writer().Write(s, str(path))
    return load_stl(str(path))


def _read(V, F):
    size = float(np.linalg.norm(V.max(0) - V.min(0)))
    return prism.read(V, F, 5e-4 * size * 0.98, TOL + FLOAT_TOL * float(np.abs(V).max()), groups=Mesh(V, F).ftris)


def _facing(V, F, a):
    """Whether each of the arc's triangles faces away from its axis (along z)."""
    T = V[F[a.tris]]
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    return ((T.mean(1) - a.axis)[:, :2] * n[:, :2]).sum(1) > 0


def test_a_seat_and_a_neck_of_one_radius_are_two_features(tmp_path, monkeypatch):
    V, F = _wheel(11, tmp_path / "w.stl")
    monkeypatch.setattr(prism, "FACING", False)
    old = [a for a in _read(V, F).arcs if abs(a.radius - 11) < 1e-3]
    assert len(old) == 1 and len(set(_facing(V, F, old[0]))) == 2           # (today: one hole, its neck inside out)
    monkeypatch.setattr(prism, "FACING", True)
    for order in (F, F[np.random.default_rng(1).permutation(len(F))]):
        new = [a for a in _read(V, order).arcs if abs(a.radius - 11) < 1e-3]
        assert sorted(a.convex for a in new) == [False, True]
        assert all((_facing(V, order, a) == a.convex).all() for a in new)
        assert sum(len(a.tris) for a in new) == len(old[0].tris)


def test_a_sliver_whose_normal_is_rounding_makes_no_feature_of_its_own(monkeypatch):
    """A strip of the wall one rounding step wide, written inside out: it stays with the round."""
    t = np.r_[np.radians(np.arange(0, 360, 10)), np.radians(90) + 1e-7]
    t = np.sort(t)
    m = len(t)
    V = np.vstack([np.c_[8 * np.cos(t), 8 * np.sin(t), np.full(m, z)] for z in (0.0, 10.0)] + [[[0, 0, 0], [0, 0, 10]]])
    i, j = np.arange(m), (np.arange(m) + 1) % m
    F = np.vstack([np.c_[np.full(m, 2 * m), j, i], np.c_[np.full(m, 2 * m + 1), i + m, j + m], np.c_[i, j, j + m], np.c_[i, j + m, i + m]])
    k = 2 * m + int(np.argmin(np.diff(t)))
    F[k] = F[k][::-1]
    monkeypatch.setattr(prism, "FACING", True)
    arcs = _read(V, F).arcs
    assert len(arcs) == 1 and arcs[0].convex and k in arcs[0].tris


def test_sound_files_are_read_as_before(tmp_path, monkeypatch):
    for neck in (11.1, 14):
        V, F = _wheel(neck, tmp_path / "w.stl")
        got = []
        for on in (False, True):
            monkeypatch.setattr(prism, "FACING", on)
            R = _read(V, F)
            got.append(([P.tobytes() for P in R.loops], R.stated, R.walls.tobytes(),
                        [(a.centre.tobytes(), a.radius, a.span, a.convex, a.tris.tobytes()) for a in R.arcs]))
        assert got[0] == got[1] and len(got[0][-1]) == 2                    # (the lowest outline's: the flange and the seats)
