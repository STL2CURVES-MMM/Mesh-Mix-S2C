"""with Units not on mm, a file of one body was saved 25.4, 10 or 1,000 times too big, and the build's checks took good
planes and cylinders for broken ones. OpenCascade's working unit is the whole process's; reading set it to the model's and left it so.
A file is held here against the same shape saved in mm: the same numbers, under another unit's name.
(2026-12-29.)"""
import collections
import os
import re
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import mms2c  # noqa: E402,F401  (first: the engine's own BLAS kernel)
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeTorus  # noqa: E402
from OCP.Interface import Interface_Static  # noqa: E402
from OCP.gp import gp_Pnt  # noqa: E402

from mms2c import convert as front  # noqa: E402
from mmm import stepio  # noqa: E402

MM = {"mm": 1.0, "cm": 10.0, "m": 1000.0, "in": 25.4, "ft": 304.8, "um": 0.001}
OTHERS = [u for u in MM if u != "mm"]
SETTING = "xstep.cascade.unit"


@pytest.fixture(autouse=True)
def _as_a_new_process():
    def fresh():
        stepio.set_model_unit("mm")
        stepio.STEPControl_Reader()
        Interface_Static.SetCVal_s(SETTING, "MM")
    fresh()
    yield
    fresh()


def _block(x=2.0, y=3.0, z=4.0):
    return BRepPrimAPI_MakeBox(gp_Pnt(1, 1, 1), x, y, z).Shape()


def _points(path):
    """Every point in the file's text, as it stands there."""
    return re.findall(r"CARTESIAN_POINT\('[^']*',\(([^)]*)\)\)", open(path, encoding="latin-1").read())


def _size(shape):
    from OCP.BRepBndLib import BRepBndLib
    from OCP.Bnd import Bnd_Box
    b = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, b, False, False)
    return np.array([b.CornerMax().Coord(i) - b.CornerMin().Coord(i) for i in (1, 2, 3)])


def _size_in_mm(path):
    """As a CAD program reads it: the front end's reader, which asks for no unit."""
    assert Interface_Static.CVal_s(SETTING) == "MM"
    return _size(front.read_step(path))


@pytest.mark.parametrize("unit", OTHERS)
def test_one_body_is_saved_in_its_own_size_whatever_was_read_before(tmp_path, unit):
    mm, first, second = (str(tmp_path / n) for n in ("mm.step", "1.step", "2.step"))
    stepio.write_step(_block(), mm, unit="mm")
    stepio.set_model_unit(unit)
    stepio.write_step(_block(), first, unit=unit)
    stepio.read_step(first)
    stepio.write_step(_block(), second, unit=unit)
    assert _points(first) == _points(second) == _points(mm)
    assert _size_in_mm(second) == pytest.approx(np.array([2.0, 3.0, 4.0]) * MM[unit], rel=1e-9)


@pytest.mark.parametrize("unit", OTHERS)
def test_a_check_that_names_no_unit_reads_back_what_it_wrote(tmp_path, unit):
    # (as cad._broken_when_saved and four others do; the first one of a process came back too small)
    p = str(tmp_path / "a.step")
    stepio.set_model_unit(unit)
    for _ in range(2):
        stepio.write_step(_block(), p)
        assert _size(stepio.read_step(p)) == pytest.approx([2.0, 3.0, 4.0], rel=1e-9)
    stepio.write_step_named([(_block(), "A"), (_block(), "B")], p)
    assert [_size(s) for s, _ in stepio.read_step_named(p)] == [pytest.approx([2.0, 3.0, 4.0], rel=1e-9)] * 2


def test_the_working_unit_is_put_back(tmp_path):
    p, none = str(tmp_path / "a.step"), str(tmp_path / "none.step")
    stepio.set_model_unit("in")
    stepio.write_step_named([(_block(), "A")], p, unit="in")
    for read in (stepio.read_step, stepio.read_step_named):
        read(p)
        assert Interface_Static.CVal_s(SETTING) == "MM"
        with pytest.raises(RuntimeError):
            read(none)
        assert Interface_Static.CVal_s(SETTING) == "MM"


def test_the_front_ends_own_files_keep_their_size_after_a_read_in_inches(tmp_path):
    p, q = str(tmp_path / "a.step"), str(tmp_path / "b.step")
    stepio.set_model_unit("in")
    stepio.write_step(_block(), p)
    stepio.read_step(p)
    front.write_step(_block(), q)
    assert _points(q) and _size_in_mm(q) == pytest.approx([2.0, 3.0, 4.0], rel=1e-9)


def test_a_spindle_torus_keeps_its_size_too(tmp_path):
    # (it goes through a file of its own before the real one: stepio._readable_everywhere)
    mm, p = str(tmp_path / "mm.step"), str(tmp_path / "a.step")
    lemon = BRepPrimAPI_MakeTorus(1.0, 2.0).Shape()
    stepio.write_step(lemon, mm, unit="mm")
    stepio.set_model_unit("in")
    for _ in range(2):
        stepio.write_step(lemon, p, unit="in")
        stepio.read_step(p)
    assert _points(p) == _points(mm)


def _plate(path):
    """A plate of 4 x 3 x 0.5 with a hole of r 0.6, standing at the origin, as an STL."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
    from OCP.StlAPI import StlAPI_Writer
    from OCP.gp import gp_Ax2, gp_Dir
    hole = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(1.5, 1.5, -1), gp_Dir(0, 0, 1)), 0.6, 3.0).Shape()
    s = BRepAlgoAPI_Cut(BRepPrimAPI_MakeBox(4.0, 3.0, 0.5).Shape(), hole).Shape()
    BRepMesh_IncrementalMesh(s, 0.002, False, 0.2, False)
    w = StlAPI_Writer()
    w.ASCIIMode = False
    w.Write(s, path)
    return path


def _kinds(shape):
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    out, ex = collections.Counter(), TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        out[str(BRepAdaptor_Surface(TopoDS.Face(ex.Current())).GetType()).split("_")[-1]] += 1
        ex.Next()
    return dict(out)


@pytest.mark.parametrize("unit", ["in", "m"])
def test_a_plate_of_one_body_converts_the_same_in_any_unit(tmp_path, unit):
    from mmm.pipeline import Options, convert
    src = _plate(str(tmp_path / "plate.stl"))
    out = {}
    for u in (unit, "mm"):                  # (the other unit first: only a process's first build lost its faces)
        out[u] = str(tmp_path / f"{u}.step")
        res = convert(src, out[u], Options(preset="cad", unit=u))
        assert res["check_ok"] and not res.get("checks"), res.get("checks")
    assert _kinds(front.read_step(out[unit])) == {"Plane": 6, "Cylinder": 1}
    assert _points(out[unit]) == _points(out["mm"])
    assert _size_in_mm(out[unit]) == pytest.approx(np.array([4.0, 3.0, 0.5]) * MM[unit], rel=1e-6)
