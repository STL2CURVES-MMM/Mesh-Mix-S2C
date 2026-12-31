"""Spindle tori and surfaces of revolution go into the STEP file as B-spline surfaces: Fusion misreads them."""
import numpy as np
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeWire
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeRevol
from OCP.Geom import Geom_ToroidalSurface
from OCP.GeomAPI import GeomAPI_PointsToBSpline
from OCP.GProp import GProp_GProps
from OCP.STEPControl import STEPControl_Reader
from OCP.collections import Array1_gp_Pnt
from OCP.gp import gp_Ax1, gp_Ax3, gp_Dir, gp_Pnt

from mmm import stepio


def _volume(shape):
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, g)
    return g.Mass()


def _turned():
    """A solid turned from a curved profile, which OpenCascade holds as a surface of revolution."""
    pts = [(10, 0, 0), (12, 0, 4), (11, 0, 8), (9, 0, 12)]
    arr = Array1_gp_Pnt(1, len(pts))
    for i, p in enumerate(pts):
        arr.SetValue(i + 1, gp_Pnt(*p))
    curve = GeomAPI_PointsToBSpline(arr).Curve()
    wire = BRepBuilderAPI_MakeWire()
    wire.Add(BRepBuilderAPI_MakeEdge(curve).Edge())
    for a, b in ((pts[-1], (0, 0, 12)), ((0, 0, 12), (0, 0, 0)), ((0, 0, 0), pts[0])):
        wire.Add(BRepBuilderAPI_MakeEdge(gp_Pnt(*a), gp_Pnt(*b)).Edge())
    face = BRepBuilderAPI_MakeFace(wire.Wire()).Face()
    return BRepPrimAPI_MakeRevol(face, gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1))).Shape()


def _read(path):
    r = STEPControl_Reader()
    r.ReadFile(str(path))
    r.TransferRoots()
    return r.OneShape()


def test_a_turned_solid_is_saved_without_a_surface_of_revolution(tmp_path):
    shape = _turned()
    path = tmp_path / "turned.step"
    stepio.write_step(shape, str(path))
    assert "SURFACE_OF_REVOLUTION" not in path.read_text(encoding="latin-1")
    back = _read(path)
    assert BRepCheck_Analyzer(back).IsValid()
    assert abs(_volume(back) - _volume(shape)) < 1e-4 * _volume(shape)


def test_named_parts_are_saved_without_one_too(tmp_path):
    path = tmp_path / "named.step"
    stepio.write_step_named([(_turned(), "a")], str(path))
    assert "SURFACE_OF_REVOLUTION" not in path.read_text(encoding="latin-1")


def test_a_shape_without_one_is_left_alone():
    box = BRepPrimAPI_MakeBox(1.0, 2.0, 3.0).Shape()
    assert stepio._readable_everywhere(box).IsSame(box)


def test_a_spindle_torus_is_saved_without_a_surface_of_revolution(tmp_path):
    # (OpenCascade's writer would make one of it)
    torus = Geom_ToroidalSurface(gp_Ax3(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), 5.0, 8.0)
    face = BRepBuilderAPI_MakeFace(torus, 0.2, 1.0, 0.3, 1.1, 1e-6).Face()
    path = tmp_path / "spindle.step"
    stepio.write_step(face, str(path))
    text = path.read_text(encoding="latin-1")
    assert "SURFACE_OF_REVOLUTION" not in text and "TOROIDAL_SURFACE" not in text
    g, h = GProp_GProps(), GProp_GProps()
    BRepGProp.SurfaceProperties_s(face, g)
    BRepGProp.SurfaceProperties_s(_read(path), h)
    assert abs(g.Mass() - h.Mass()) < 1e-3 * g.Mass()


def test_a_ring_torus_stays_a_torus():
    torus = Geom_ToroidalSurface(gp_Ax3(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), 8.0, 5.0)
    face = BRepBuilderAPI_MakeFace(torus, 0.2, 1.0, 0.3, 1.1, 1e-6).Face()
    assert stepio._readable_everywhere(face).IsSame(face)
