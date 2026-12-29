"""A shell with nothing to bound (2026-12-13): the fault file's shell record and its nesting test read a Bnd_Box, and a void
box's corners raise Standard_ConstructionError. Such a shell is recorded with no box, and the nesting test gives it the
empty box (cad._face_box's rule, test part 21 unthinned). The shapes are made here; no mesh is stored."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from mmm import faultlog  # noqa: E402


def _solid_with_an_empty_shell():
    from OCP.BRep import BRep_Builder
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_SHELL
    from OCP.TopoDS import TopoDS, TopoDS_Shell, TopoDS_Solid
    bb = BRep_Builder()
    solid = TopoDS_Solid()
    bb.MakeSolid(solid)
    ex = TopExp_Explorer(BRepPrimAPI_MakeBox(10.0, 10.0, 10.0).Solid(), TopAbs_SHELL)
    bb.Add(solid, TopoDS.Shell(ex.Current()))
    empty = TopoDS_Shell()
    bb.MakeShell(empty)
    bb.Add(solid, empty)
    return solid


def test_a_shell_with_nothing_to_bound_is_recorded_without_a_box():
    recs = faultlog._shells([(_solid_with_an_empty_shell(), "p")])
    boxes = [s["box"] for r in recs for s in r["shells"]]
    assert len(boxes) == 2 and boxes.count(None) == 1


def test_the_nesting_test_takes_a_shell_with_nothing_to_bound():
    faultlog._misclassified(_solid_with_an_empty_shell())
