"""readback.py (DESIGN_TRUE_UNCERTAINTY): the stated uncertainty and the faces as read back."""
import os

import pytest

from mmm import readback, stepio


def _box(tmp_path):
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir
    box = BRepPrimAPI_MakeBox(20.0, 20.0, 10.0).Shape()
    hole = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(10, 10, -1), gp_Dir(0, 0, 1)), 4.0, 12.0).Shape()
    return BRepAlgoAPI_Cut(box, hole).Shape()


def test_standing():
    # (12-18: on by default through the standing table, "0" the way back)
    import mms2c
    assert mms2c.STANDING["DESIGN_TRUE_UNCERTAINTY"] == "1"
    assert readback.ON == (os.environ.get("DESIGN_TRUE_UNCERTAINTY") == "1")


def test_states_the_larger_value(tmp_path, monkeypatch):
    p = tmp_path / "a.step"
    p.write_text("#1=UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(5.E-03),#2,'distance_accuracy_value','x');\n"
                 "#9=UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(5.E-03),#2,'distance_accuracy_value','x');\n",
                 encoding="latin-1")
    monkeypatch.setattr(readback, "written_gap", lambda shapes: 0.3446)
    before, after = readback.state_true(str(p), [])
    assert before == 0.005 and after == pytest.approx(0.3446 * 1.001)
    txt = p.read_text(encoding="latin-1")
    assert txt.count("LENGTH_MEASURE(3.449446E-01)") == 2      # (every body's statement, one value)


def test_never_lowers(tmp_path, monkeypatch):
    p = tmp_path / "a.step"
    p.write_text("#1=UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(2.E-02),#2,'d','x');\n", encoding="latin-1")
    monkeypatch.setattr(readback, "written_gap", lambda shapes: 1e-4)
    assert readback.state_true(str(p), []) == (0.02, 0.02)
    assert "LENGTH_MEASURE(2.E-02)" in p.read_text(encoding="latin-1")


def test_no_statement(tmp_path):
    p = tmp_path / "a.step"
    p.write_text("ISO-10303-21;\n", encoding="latin-1")
    assert readback.state_true(str(p), []) is None


def test_exact_solid_reads_back_whole(tmp_path):
    s = _box(tmp_path)
    assert readback.written_gap([s]) < 1e-6
    path = str(tmp_path / "box.step")
    stepio.write_step(s, path)
    got = readback.faces_as_read([s], path, stepio.read_step)
    assert got["faces"] == got["read"] == 7
    assert got["unmatched"] == 0 and got["ambiguous"] == 0
    assert got["open"] == 0 and got["turned"] == 0


def test_inside_out_face_is_counted_from_the_read_back(tmp_path):
    # (a face whose loop runs against its flag reads a negative area; the count takes the sign from the read-back only)
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace
    from OCP.BRep import BRep_Builder, BRep_Tool
    from OCP.BRepLib import BRepLib
    from OCP.TopoDS import TopoDS_Face
    from OCP.gp import gp_Pnt, gp_Pln
    poly = BRepBuilderAPI_MakePolygon(gp_Pnt(0, 0, 0), gp_Pnt(10, 0, 0), gp_Pnt(10, 10, 0), gp_Pnt(0, 10, 0), True)
    good = BRepBuilderAPI_MakeFace(gp_Pln(), poly.Wire(), True).Face()
    bad, b = TopoDS_Face(), BRep_Builder()
    b.MakeFace(bad, BRep_Tool.Surface_s(good), 1e-7)
    b.Add(bad, poly.Wire().Reversed())
    BRepLib.BuildCurves3d_s(bad)
    assert readback._area(bad)[0] < 0
    got = readback.faces_as_read([good], "unused", lambda path: bad)
    assert got["turned"] == 1 and got["unmatched"] == 0 and got["open"] == 0


def test_open_loop_is_reported():
    # (a face whose consecutive pcurve ends miss: on test part 3 every face whose GProp area "changed" had one, and its
    # area by an independent sum didn't change)
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace
    from OCP.BRep import BRep_Builder, BRep_Tool
    from OCP.BRepTools import BRepTools_WireExplorer
    from OCP.BRepAdaptor import BRepAdaptor_Curve2d
    from OCP.Geom2d import Geom2d_Line
    from OCP.gp import gp_Pnt, gp_Pln, gp_Pnt2d, gp_Dir2d
    poly = BRepBuilderAPI_MakePolygon(gp_Pnt(0, 0, 0), gp_Pnt(10, 0, 0), gp_Pnt(10, 10, 0), gp_Pnt(0, 10, 0), True)
    f = BRepBuilderAPI_MakeFace(gp_Pln(), poly.Wire(), True).Face()
    assert readback.loop_gap(f) < 1e-9
    e = BRepTools_WireExplorer(poly.Wire(), f).Current()
    c = BRepAdaptor_Curve2d(e, f)          # (a polygon's edge: a line run at unit speed)
    t0, t1 = c.FirstParameter(), c.LastParameter()
    a, b = c.Value(t0), c.Value(t1)
    d = gp_Dir2d(b.X() - a.X(), b.Y() - a.Y())
    line = Geom2d_Line(gp_Pnt2d(a.X() - d.X() * t0, a.Y() - d.Y() * t0 + 0.05), d)     # (the same line moved 0.05)
    BRep_Builder().UpdateEdge(e, line, f, 1e-7)
    assert abs(readback.loop_gap(f) - 0.05) < 1e-9
    got = readback.faces_as_read([f], "unused", lambda path: f, 0.01)
    assert got["open"] == 1 and got["open_past"] == 1 and abs(got["worst_gap"] - 0.05) < 1e-9
