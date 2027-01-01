"""DESIGN_EDGE_GAP: the edge-gap census measures and logs, and changes nothing."""
import json

from mmm import cad
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.BRep import BRep_Tool
from OCP.TopAbs import TopAbs_FACE, TopAbs_EDGE
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS


class _Report:
    def __init__(self):
        self.lines = []

    def log(self, m):
        self.lines.append(m)


def _box_faces():
    box = BRepPrimAPI_MakeBox(10.0, 20.0, 30.0).Shape()
    faces, ex = {}, TopExp_Explorer(box, TopAbs_FACE)
    while ex.More():
        faces[len(faces)] = TopoDS.Face(ex.Current())
        ex.Next()
    return box, faces


def _tols(shape):
    out, ex = [], TopExp_Explorer(shape, TopAbs_EDGE)
    while ex.More():
        out.append(BRep_Tool.Tolerance_s(TopoDS.Edge(ex.Current())))
        ex.Next()
    return out


def test_census_counts_shared_edges_once_and_finds_no_gap(tmp_path, monkeypatch):
    box, faces = _box_faces()
    before = _tols(box)
    log = tmp_path / "gap.jsonl"
    monkeypatch.setenv("DESIGN_EDGE_GAP_LOG", str(log))
    rep = _Report()
    owners = cad._edge_gap_census(faces, 1e-3, rep)
    assert len(owners) == 12                       # a box's 12 edges, each shared by two faces
    assert all(len(v[1]) == 2 for v in owners.values())
    head = json.loads(log.read_text().splitlines()[0])
    assert head["kinds"]["ok"] == 12 and head["kinds"]["a"] == head["kinds"]["b"] == head["kinds"]["c"] == 0
    cad._edge_gap_after(owners, 1e-3, rep)
    assert _tols(box) == before                    # report only
    assert any("EDGEGAP" in m for m in rep.lines)


def test_census_reads_a_raised_tolerance_after_the_settle(tmp_path, monkeypatch):
    from OCP.BRep import BRep_Builder
    box, faces = _box_faces()
    monkeypatch.delenv("DESIGN_EDGE_GAP_LOG", raising=False)
    rep = _Report()
    owners = cad._edge_gap_census(faces, 1e-3, rep)
    e = next(iter(owners.values()))[0]
    BRep_Builder().UpdateEdge(e, 0.05)
    cad._edge_gap_after(owners, 1e-3, rep)
    assert "1 edges over the limit" in rep.lines[-1]


def test_step1_an_overstated_tolerance_becomes_the_measured_gap():
    """Kind (d): a tolerance stated far above what the curves show comes down to the measure, its corners with it,
    and the solid stays valid."""
    from OCP.BRep import BRep_Builder
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.TopAbs import TopAbs_VERTEX
    box, faces = _box_faces()
    ex = TopExp_Explorer(box, TopAbs_EDGE)
    e = TopoDS.Edge(ex.Current())
    BRep_Builder().UpdateEdge(e, 0.05)
    vx = TopExp_Explorer(box, TopAbs_VERTEX)
    while vx.More():
        BRep_Builder().UpdateVertex(TopoDS.Vertex(vx.Current()), 0.05)
        vx.Next()
    cad._edge_tol_tally.clear()
    cad._measured_tolerances(box, 1e-3)
    assert max(_tols(box)) < 1e-6
    from OCP.TopExp import TopExp
    for v in (TopExp.FirstVertex_s(e), TopExp.LastVertex_s(e)):
        assert BRep_Tool.Tolerance_s(v) < 1e-6      # its corners come down with it; the others are not its business
    assert cad._edge_tol_tally["d"] == 1 and cad._edge_tol_tally["edges"] == 12
    assert BRepCheck_Analyzer(box).IsValid()
    rep = _Report()
    cad._edge_tol_log(rep, "test")
    assert "(d) stated over but measured within 1" in rep.lines[-1] and not cad._edge_tol_tally


def test_step1_a_real_gap_is_kept_as_the_tolerance():
    """An edge whose curves truly disagree keeps what is measured, over the limit, and is counted."""
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRep import BRep_Builder
    from OCP.Geom import Geom_Circle
    from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir
    cyl = BRepPrimAPI_MakeCylinder(5.0, 10.0).Shape()
    # the top circle's 3D curve moved up by 0.01: its faces' curves stay where they were
    ex = TopExp_Explorer(cyl, TopAbs_EDGE)
    top = None
    while ex.More():
        e = TopoDS.Edge(ex.Current())
        ex.Next()
        from OCP.BRepAdaptor import BRepAdaptor_Curve
        c = BRepAdaptor_Curve(e)
        p = c.Value(c.FirstParameter())
        if abs(p.Z() - 10.0) < 1e-9 and not BRep_Tool.Degenerated_s(e) and abs(c.Value(0.5 * (c.FirstParameter() + c.LastParameter())).Z() - 10.0) < 1e-9:
            top = e
    BRep_Builder().UpdateEdge(top, Geom_Circle(gp_Ax2(gp_Pnt(0, 0, 10.01), gp_Dir(0, 0, 1)), 5.0), 0.5)
    cad._edge_tol_tally.clear()
    cad._measured_tolerances(cyl, 1e-3)
    t = BRep_Tool.Tolerance_s(top)
    assert 0.0099 < t < 0.0102
    assert cad._edge_tol_tally["measured over"] == 1
    assert BRepCheck_Analyzer(cyl).IsValid()


def test_step1_leaves_an_edge_within_the_limit_as_stated():
    """An edge stated within the limit is not touched, though its measure is smaller (BRepCheck can read it a hair
    over our samples)."""
    from OCP.BRep import BRep_Builder
    box, faces = _box_faces()
    ex = TopExp_Explorer(box, TopAbs_EDGE)
    e = TopoDS.Edge(ex.Current())
    BRep_Builder().UpdateEdge(e, 5e-4)
    cad._edge_tol_tally.clear()
    cad._measured_tolerances(box, 1e-3)
    assert BRep_Tool.Tolerance_s(e) == 5e-4
    assert "d" not in cad._edge_tol_tally


def _cylinder_top_on_side():
    """A cylinder (radius 5, height 10), its side face and its top circle."""
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.TopAbs import TopAbs_FACE
    from OCP.BRep import BRep_Tool as T
    cyl = BRepPrimAPI_MakeCylinder(5.0, 10.0).Shape()
    side = None
    fx = TopExp_Explorer(cyl, TopAbs_FACE)
    while fx.More():
        f = TopoDS.Face(fx.Current())
        fx.Next()
        if T.Surface_s(f).DynamicType().Name() == "Geom_CylindricalSurface":
            side = f
    top = None
    ex = TopExp_Explorer(side, TopAbs_EDGE)
    while ex.More():
        e = TopoDS.Edge(ex.Current())
        ex.Next()
        c = BRepAdaptor_Curve(e)
        if not T.Degenerated_s(e) and not T.IsClosed_s(e, side) and abs(c.Value(c.FirstParameter()).Z() - 10.0) < 1e-9:
            top = e
    return cyl, side, top


def _step2(cyl, monkeypatch):
    monkeypatch.setattr(cad, "_EDGE_GAP_STEP", 2)
    cad._edge_tol_tally.clear()
    cad._measured_tolerances(cyl, 1e-3)
    return dict(cad._edge_tol_tally)


def test_step2_a_curve_at_another_parameter_is_reprojected(monkeypatch):
    """(b): the side face's curve of the top circle runs the same path 0.3 radians on: the projection puts it back."""
    from OCP.BRep import BRep_Builder
    from OCP.Geom2d import Geom2d_Line
    from OCP.gp import gp_Pnt2d, gp_Dir2d
    from OCP.BRepCheck import BRepCheck_Analyzer
    cyl, side, top = _cylinder_top_on_side()
    BRep_Builder().UpdateEdge(top, Geom2d_Line(gp_Pnt2d(0.3, 10.0), gp_Dir2d(1.0, 0.0)), side, 0.5)
    t = _step2(cyl, monkeypatch)
    assert t.get("(b) repaired") == 1, t
    assert BRep_Tool.Tolerance_s(top) < 1e-3
    assert BRepCheck_Analyzer(cyl).IsValid()


def test_step2_a_curve_on_another_path_is_reprojected(monkeypatch):
    """(c): the side face's curve of the top circle runs 0.2 lower on the side: the projection puts it on the circle."""
    from OCP.BRep import BRep_Builder
    from OCP.Geom2d import Geom2d_Line
    from OCP.gp import gp_Pnt2d, gp_Dir2d
    from OCP.BRepCheck import BRepCheck_Analyzer
    cyl, side, top = _cylinder_top_on_side()
    BRep_Builder().UpdateEdge(top, Geom2d_Line(gp_Pnt2d(0.0, 9.8), gp_Dir2d(1.0, 0.0)), side, 0.5)
    t = _step2(cyl, monkeypatch)
    assert t.get("(c) repaired") == 1, t
    assert BRep_Tool.Tolerance_s(top) < 1e-3
    assert BRepCheck_Analyzer(cyl).IsValid()


def test_step2_leaves_a_curve_off_its_surface_to_step3(monkeypatch):
    """(a): the 3D curve itself is 0.01 above the side: not a projection's to fix."""
    from OCP.BRep import BRep_Builder
    from OCP.Geom import Geom_Circle
    from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir
    cyl, side, top = _cylinder_top_on_side()
    BRep_Builder().UpdateEdge(top, Geom_Circle(gp_Ax2(gp_Pnt(0, 0, 10.01), gp_Dir(0, 0, 1)), 5.0), 0.5)
    t = _step2(cyl, monkeypatch)
    assert not any(k.endswith("repaired") for k in t), t
    assert 0.0099 < BRep_Tool.Tolerance_s(top) < 0.0102


def test_spare_keeps_the_edges_of_a_face_with_a_real_gap(monkeypatch):
    """DESIGN_EDGE_GAP_SPARE: the side face has an edge truly 0.01 off (the lifted top circle), so its bottom circle,
    stated 0.5 though it lies true, keeps 0.5 (step 1 can't make that face pass); without it, it comes down. Either way the
    side face is listed for step 4."""
    from OCP.BRep import BRep_Builder
    from OCP.Geom import Geom_Circle
    from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    for spare in (True, False):
        cyl, side, top = _cylinder_top_on_side()
        bottom = None
        ex = TopExp_Explorer(side, TopAbs_EDGE)
        while ex.More():
            e = TopoDS.Edge(ex.Current())
            ex.Next()
            c = BRepAdaptor_Curve(e)
            if not BRep_Tool.Degenerated_s(e) and not BRep_Tool.IsClosed_s(e, side) and abs(c.Value(c.FirstParameter()).Z()) < 1e-9:
                bottom = e
        BRep_Builder().UpdateEdge(top, Geom_Circle(gp_Ax2(gp_Pnt(0, 0, 10.01), gp_Dir(0, 0, 1)), 5.0), 0.5)
        BRep_Builder().UpdateEdge(bottom, 0.5)
        monkeypatch.setattr(cad, "_EDGE_GAP_SPARE", spare)
        cad._edge_over_faces.clear()
        _step2(cyl, monkeypatch)
        assert side.__hash__() in cad._edge_over_faces
        if spare:
            assert BRep_Tool.Tolerance_s(bottom) == 0.5
        else:
            assert BRep_Tool.Tolerance_s(bottom) < 1e-3
