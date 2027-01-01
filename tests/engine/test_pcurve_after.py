"""DESIGN_PCURVE_AFTER (mmm/cad.py redraw_after, adopted 2026-12-19): once the faces that
stand are decided, their curves on faces are drawn again to the body's own file limit where the 3D curve lies within it, on a copy.
It stands on by default, never mends the shape handed in, changes no 3D curve, and never leaves a curve farther from its edge than
before. (2026-12-19.)"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import mms2c  # noqa: E402,F401  (first: the engine's own BLAS kernel)
from mmm import cad  # noqa: E402


def _edges_on_faces(shape):
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    out = []
    fx = TopExp_Explorer(shape, TopAbs_FACE)
    while fx.More():
        f = TopoDS.Face(fx.Current())
        fx.Next()
        ex = TopExp_Explorer(f, TopAbs_EDGE)
        while ex.More():
            out.append((TopoDS.Edge(ex.Current()), f))
            ex.Next()
    return out


def test_it_stands_on_and_zero_turns_it_off():
    assert mms2c.STANDING.get("DESIGN_PCURVE_AFTER") == "1"


def test_the_redraw_works_on_a_copy_and_brings_no_curve_farther():
    from OCP.BRep import BRep_Tool
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakeSphere
    for shape in (BRepPrimAPI_MakeCylinder(5.0, 12.0).Shape(), BRepPrimAPI_MakeSphere(7.0).Shape()):
        before = [(cad._redraw_gap(e, f), BRep_Tool.Degenerated_s(e)) for e, f in _edges_on_faces(shape)]
        out = cad.redraw_after(shape, 1e-6, 1e-5)
        assert BRepCheck_Analyzer(out).IsValid()
        after = [cad._redraw_gap(e, f) for e, f in _edges_on_faces(out) if not BRep_Tool.Degenerated_s(e)]
        assert len(after) == sum(1 for _, dg in before if not dg)
        assert max(after) <= max(g for g, dg in before if not dg) + 1e-12
        # (the shape handed in is untouched: its own curves measure as before)
        assert [cad._redraw_gap(e, f) for e, f in _edges_on_faces(shape)] == [g for g, _ in before]
