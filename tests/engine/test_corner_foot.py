"""DESIGN_CORNER_FOOT (fidelity._nearer, 2026-12-29, off by default): the face rule reads a mesh corner's distance to a face by its own foot on
the face too. OpenCascade's point-to-face distance can miss that foot and give the way to the face's border; the corner then seemed nearest the
neighbouring face, which was called off the mesh. A face that really stands off is still called."""
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import mms2c  # noqa: E402,F401
import trimesh  # noqa: E402
from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse  # noqa: E402
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder  # noqa: E402
from OCP.TopAbs import TopAbs_FACE  # noqa: E402
from OCP.TopExp import TopExp_Explorer  # noqa: E402
from OCP.TopoDS import TopoDS  # noqa: E402
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt  # noqa: E402
from mmm import fidelity as fid  # noqa: E402


def _boss(r=6.0, top=14.0, plate=5.0):
    """A plate 40 x 30 with a round boss on it."""
    box = BRepPrimAPI_MakeBox(40.0, 30.0, plate).Shape()
    pin = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(20, 15, 0), gp_Dir(0, 0, 1)), r, top).Shape()
    return BRepAlgoAPI_Fuse(box, pin).Shape()


def _faces(shape):
    out, e = [], TopExp_Explorer(shape, TopAbs_FACE)
    while e.More():
        out.append(TopoDS.Face(e.Current()))
        e.Next()
    return out


class _Shell:
    closed = True

    def __init__(self, V, F):
        self.V, self.F = V, F


def _mesh(shape, tmp_path, lin=0.01):
    """The shape's own triangles, its corners on the true faces, welded."""
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.StlAPI import StlAPI_Writer
    BRepMesh_IncrementalMesh(shape, lin, False, 0.2, False)
    p = str(tmp_path / "m.stl")
    StlAPI_Writer().Write(shape, p)
    m = trimesh.load(p, process=True)
    return np.asarray(m.vertices, float), np.asarray(m.faces)


def _verdict(shape, V, F, tol, monkeypatch, on, lie=None):
    monkeypatch.setattr(fid, "CORNER_FOOT", on)
    monkeypatch.setattr(fid, "VERDICT_FACE", True)
    monkeypatch.setattr(fid, "JUDGE_SURFACE", True)
    monkeypatch.setattr(fid, "FACE_D4", True)
    monkeypatch.setattr(fid, "D4A", True)
    if lie:
        monkeypatch.setattr(fid, "_point_to", lie)
    v = fid.judge(shape, [_Shell(V, F)], tol)
    return v.face_poor, v.face_off


@pytest.mark.parametrize("on", [False, True], ids=["off", "on"])
def test_a_sound_part_is_not_called(tmp_path, monkeypatch, on):
    shape = _boss()
    assert _verdict(shape, *_mesh(shape, tmp_path), 0.02, monkeypatch, on)[0] is False


@pytest.mark.parametrize("by", [0.05, 0.15, 0.5])
@pytest.mark.parametrize("what", ["round", "top"])
def test_a_face_that_stands_off_is_called_as_before(tmp_path, monkeypatch, what, by):
    """The same call with the switch on as off: the same face, the same place, the same distance."""
    V, F = _mesh(_boss(), tmp_path)
    moved = _boss(r=6.0 + by) if what == "round" else _boss(top=14.0 + by)
    off, on = (_verdict(moved, V, F, 0.02, monkeypatch, s) for s in (False, True))
    assert off[0] and on[0]
    assert (on[1]["face"], on[1]["kind"]) == (off[1]["face"], off[1]["kind"]) and on[1]["kind"] == ("cylinder" if what == "round" else "plane")
    assert on[1]["distance"] == pytest.approx(off[1]["distance"], abs=1e-6) and on[1]["distance"] == pytest.approx(by, rel=0.35)


def _knob(R=2.75, r=12.5, low=-0.9, high=0.9):
    """A turned body whose wall is a torus with its tube wider than its ring, as a made knob's is, and a flat at each end."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeWire, BRepBuilderAPI_Sewing
    from OCP.gp import gp_Ax3, gp_Circ, gp_Torus
    up = gp_Dir(0, 0, 1)
    sew = BRepBuilderAPI_Sewing(1e-6)
    sew.Add(BRepBuilderAPI_MakeFace(gp_Torus(gp_Ax3(gp_Pnt(0, 0, 0), up), R, r), 0.0, 2 * np.pi, low, high).Face())
    for v in (low, high):
        rim = gp_Circ(gp_Ax2(gp_Pnt(0, 0, r * float(np.sin(v))), up), R + r * float(np.cos(v)))
        sew.Add(BRepBuilderAPI_MakeFace(BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(rim).Edge()).Wire(), True).Face())
    sew.Perform()
    return sew.SewedShape()


def test_a_missed_foot_no_longer_blames_the_neighbour(tmp_path, monkeypatch):
    """OpenCascade made to miss, as it did on two made parts: the corners round the boss's foot, on the plate's top, are measured to the
    shape as if the top weren't there. The boss's wall is then the nearest face, and is called; with the corner's own foot it isn't."""
    shape = _boss()
    V, F = _mesh(shape, tmp_path)
    # the rim round the boss's foot is moved out onto the plate's top by 0.3: corners of the wall's own triangles, on the shape all the same
    rim = (np.abs(V[:, 2] - 5.0) < 1e-6) & (np.abs(np.hypot(V[:, 0] - 20, V[:, 1] - 15) - 6.0) < 1e-3)
    assert rim.sum() > 8
    out = V[rim, :2] - [20, 15]
    V[rim, :2] = [20, 15] + out * (6.3 / np.linalg.norm(out, axis=1))[:, None]
    real = fid._point_to

    def misses(p, s):
        d, away = real(p, s), float(np.hypot(p[0] - 20, p[1] - 15) - 6.0)
        return away if d < 1e-6 and abs(p[2] - 5.0) < 1e-6 and 0.2 < away < 0.4 else d

    off, on = (_verdict(shape, V, F, 0.02, monkeypatch, s, misses) for s in (False, True))
    assert off[0] and off[1]["kind"] == "cylinder" and off[1]["distance"] == pytest.approx(0.3, abs=0.01)
    assert not (on[1] and on[1]["kind"] == "cylinder" and on[1]["distance"] > 0.25)


@pytest.mark.parametrize("by", [0.0, 0.05, 0.15, 0.5])
def test_a_wall_like_the_knobs(tmp_path, monkeypatch, by):
    """The kind of face on which OpenCascade's distance goes wrong: right, it isn't called; pushed off, the part is, by what it was
    pushed (the wall and the ends that moved with it tie), and the same with the switch on as off."""
    V, F = _mesh(_knob(), tmp_path, 0.008)
    off, on = (_verdict(_knob(r=12.5 + by), V, F, 0.02, monkeypatch, s) for s in (False, True))
    assert on[0] is off[0] is (by > 0)
    if by:
        assert on[1]["face"] == off[1]["face"] and on[1]["distance"] == pytest.approx(off[1]["distance"], abs=1e-6)
        assert on[1]["distance"] == pytest.approx(by, rel=0.05)


def test_the_foot_is_the_true_distance():
    faces = _faces(_boss())
    wall = next(f for f in faces if _is_wall(f))
    assert fid._foot(np.array([29.0, 15, 9]), wall, {}, 0) == pytest.approx(3.0, abs=1e-6)
    assert fid._foot(np.array([20.0, 15, 10]), wall, {}, 0) == pytest.approx(6.0, abs=1e-6)
    assert fid._foot(np.array([26.0, 15, 17]), wall, {}, 0) == float("inf")      # (its foot lies above the wall's end)


def _is_wall(f):
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Cylinder
    return BRepAdaptor_Surface(f).GetType() == GeomAbs_Cylinder
