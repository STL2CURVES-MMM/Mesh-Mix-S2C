"""The judge's chord rule (inscribed_left, shown beside the depth column, report-only).

A mesh is inscribed in the design: on a simple surface, a point whose nearest mesh element has its corners on the face
itself is off the mesh by the chord, not by the face. The rule must not excuse a face whose outline is wrong: a crease's
corners lie on both faces' surfaces, so a face that overreaches past the crease, or a neighbour stretched over it, still
has them on its surface; the rule asks for them on the face's outline (an approximate edge taken at its reach: the
last tests). A coarse plate with a round hole: the right faces are left within the limit, a top face reaching 0.3 into
the hole and a wall raised 0.3 above the top are left whole."""
import math

import numpy as np
import pytest

pytest.importorskip("OCP")
import trimesh  # noqa: E402
from OCP.BRep import BRep_Builder  # noqa: E402
from OCP.BRepAdaptor import BRepAdaptor_Surface  # noqa: E402
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut  # noqa: E402
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeWire  # noqa: E402
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder  # noqa: E402
from OCP.Geom import Geom_CylindricalSurface  # noqa: E402
from OCP.gp import gp_Ax2, gp_Ax3, gp_Circ, gp_Dir, gp_Pln, gp_Pnt  # noqa: E402
from OCP.TopAbs import TopAbs_FACE  # noqa: E402
from OCP.TopoDS import TopoDS, TopoDS_Compound  # noqa: E402

from mms2c import judge as J  # noqa: E402

Z = gp_Dir(0, 0, 1)
R, H, HALF, DELTA, LIMIT = 8.0, 10.0, 20.0, 0.3, 1e-5


def _plate():
    box = BRepPrimAPI_MakeBox(gp_Pnt(-HALF, -HALF, 0), 2 * HALF, 2 * HALF, H).Shape()
    return BRepAlgoAPI_Cut(box, BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(0, 0, -1), Z), R, H + 2).Shape()).Shape()


def _faces(shape):
    return [TopoDS.Face(x) for x in J.listed(shape, TopAbs_FACE)]


def _compound(faces):
    c = TopoDS_Compound(); b = BRep_Builder(); b.MakeCompound(c)
    for f in faces:
        b.Add(c, f)
    return c


def _top(r_in):
    wire = BRepBuilderAPI_MakeWire()
    pts = [gp_Pnt(-HALF, -HALF, H), gp_Pnt(HALF, -HALF, H), gp_Pnt(HALF, HALF, H), gp_Pnt(-HALF, HALF, H)]
    for i in range(4):
        wire.Add(BRepBuilderAPI_MakeEdge(pts[i], pts[(i + 1) % 4]).Edge())
    mf = BRepBuilderAPI_MakeFace(gp_Pln(gp_Pnt(0, 0, H), Z), wire.Wire())
    hole = BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(gp_Pnt(0, 0, H), Z), r_in)).Edge()).Wire()
    hole.Reverse(); mf.Add(hole)
    return mf.Face()


def _wall(z0, z1):
    return BRepBuilderAPI_MakeFace(Geom_CylindricalSurface(gp_Ax3(gp_Pnt(0, 0, 0), Z), R), 0.0, 2 * math.pi, z0, z1, 1e-7).Face()


def _sweep(shape, mesh):
    faces = _faces(shape)
    tess, owner, _ = J.tessellate(shape, faces, J.DEFLECTION)
    return J.face_sweep(faces, mesh, tess, owner, LIMIT, budget=20_000)


@pytest.fixture(scope="module")
def mesh():
    plate = _plate()
    coarse, _, _ = J.tessellate(plate, _faces(plate), 0.4, angle=0.6)
    return trimesh.Trimesh(np.asarray(coarse.vertices), np.asarray(coarse.faces), process=True)


def _parts():
    plate = _plate()
    faces = _faces(plate)
    kind = [BRepAdaptor_Surface(f).GetType() for f in faces]
    top = [f for f, k in zip(faces, kind) if k == 0 and abs(BRepAdaptor_Surface(f).Plane().Location().Z() - H) < 1e-9]
    wall = [f for f, k in zip(faces, kind) if k == 1]
    rest = [f for f in faces if not any(f.IsSame(g) for g in top + wall)]
    return plate, top, wall, rest


def test_the_right_plate_is_left_within_the_limit(mesh):
    plate, *_ = _parts()
    sw = _sweep(plate, mesh)
    assert sw["max"] > 100 * LIMIT, "the coarse mesh's chords stand far off the hole's wall"
    assert sw["chord_left_max"] <= LIMIT and sw["chord_left_points"] == 0 and not sw["chord_cut"]


@pytest.mark.parametrize("wrong", ["overreach", "raised_wall"])
def test_a_wrong_outline_is_left_whole(mesh, wrong):
    plate, top, wall, rest = _parts()
    shape = (_compound(rest + wall + [_top(R - DELTA)]) if wrong == "overreach"
             else _compound(rest + top + [_wall(0.0, H + DELTA)]))
    sw = _sweep(shape, mesh)
    assert sw["chord_left_max"] >= 0.5 * DELTA
    assert sw["chord_left_max"] == pytest.approx(sw["max"], rel=1e-9)


# An APPROXIMATE crease: a cone frustum with a cross-hole, the crossing curves saved as B-splines through 11 points of
# them, so the STEP reader measures their tolerance (2.3e-3 to 6.3e-3) far over the limit. The mesh is the exact solid's.
# The right file is left within the limit only by the edge's reach (the mesh's corners sit on both surfaces, off the
# saved curve); a hole 0.003 off, inside what a looser reach once hid, is still left (its surface misses the corners).
XH_K, XH_OFF = 11, 0.003


def _xhole(zc, r):
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCone
    cone = BRepPrimAPI_MakeCone(gp_Ax2(gp_Pnt(0, 0, 0), Z), 10.0, 6.0, 20.0).Shape()
    return BRepAlgoAPI_Cut(cone, BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(-15, 0, zc), gp_Dir(1, 0, 0)), r, 30.0).Shape()).Shape()


def _saved_rough(shape, path):
    """The shape with its approximate crossings' 3D curves replaced by coarser B-splines, written and read back."""
    from OCP.BRep import BRep_Tool
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.BRepLib import BRepLib
    from OCP.collections import Array1_gp_Pnt
    from OCP.GeomAPI import GeomAPI_PointsToBSpline
    from OCP.STEPControl import STEPControl_AsIs, STEPControl_Reader, STEPControl_Writer
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopLoc import TopLoc_Location
    for e in J.listed(shape, TopAbs_EDGE):
        e = TopoDS.Edge(e)
        if BRep_Tool.Tolerance_s(e) > 1.0e-7:
            c = BRepAdaptor_Curve(e); a, b = c.FirstParameter(), c.LastParameter()
            pts = Array1_gp_Pnt(1, XH_K)
            for i in range(XH_K):
                pts.SetValue(i + 1, c.Value(a + (b - a) * i / (XH_K - 1)))
            bs = GeomAPI_PointsToBSpline(pts, 3, 8).Curve()
            BRep_Builder().UpdateEdge(e, bs, TopLoc_Location(), BRep_Tool.Tolerance_s(e))
            BRep_Builder().Range(e, bs.FirstParameter(), bs.LastParameter(), True)
    BRepLib.SameParameter_s(shape, 1e-7, True)
    w = STEPControl_Writer(); w.Transfer(shape, STEPControl_AsIs); assert w.Write(str(path)) == 1
    r = STEPControl_Reader(); r.ReadFile(str(path)); r.TransferRoots()
    return r.OneShape()


@pytest.fixture(scope="module")
def xmesh():
    right = _xhole(10.0, 2.0)
    coarse, _, _ = J.tessellate(right, _faces(right), 0.4, angle=0.6)
    return trimesh.Trimesh(np.asarray(coarse.vertices), np.asarray(coarse.faces), process=True)


def test_an_approximate_crease_is_taken_at_its_reach(xmesh, tmp_path):
    sw = _sweep(_saved_rough(_xhole(10.0, 2.0), tmp_path / "right.step"), xmesh)
    assert sw["max"] > 100 * LIMIT
    assert sw["chord_reach_max"] > LIMIT, "the right file needs the reach: its corners are off the saved curves"
    assert sw["chord_left_max"] <= LIMIT and sw["chord_left_points"] == 0 and not sw["chord_cut"]


@pytest.mark.parametrize("wrong", ["shifted", "wide"])
def test_a_wrong_hole_across_an_approximate_crease_is_left(xmesh, tmp_path, wrong):
    shape = _xhole(10.0 + XH_OFF, 2.0) if wrong == "shifted" else _xhole(10.0, 2.0 + XH_OFF)
    sw = _sweep(_saved_rough(shape, tmp_path / f"{wrong}.step"), xmesh)
    assert sw["chord_left_max"] >= XH_OFF
