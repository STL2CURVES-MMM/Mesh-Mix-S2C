"""DESIGN_LOOP_SIGN (mmm/cad.py _loop_against_flag, _signed_area, _no_area): a face whose outer loop runs against its flag
is inside out and counts as a face of negative area, whatever BRepGProp says in memory. test part 3's NEARAXIS cone came out FORWARD
with a clockwise loop, read +4.35e-4 in memory and -4.35e-4 once saved. A sound face, either way round, is left alone.
(2026-12-18.)"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import mms2c  # noqa: E402,F401  (first: the engine's own BLAS kernel)
from mmm import cad  # noqa: E402


def _faces():
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    out = []
    for shape in (BRepPrimAPI_MakeBox(10.0, 20.0, 30.0).Shape(), BRepPrimAPI_MakeCylinder(5.0, 12.0).Shape()):
        ex = TopExp_Explorer(shape, TopAbs_FACE)
        while ex.More():
            out.append(TopoDS.Face(ex.Current()))
            ex.Next()
    return out


def _inside_out(face):
    """a FORWARD face on the same surface whose outer wire is the face's own (as seen from its FORWARD side) walked the other
    way. (Built FORWARD and then given the face's flag, the orientations compose back to the sound face.)"""
    from OCP.BRep import BRep_Builder, BRep_Tool
    from OCP.BRepTools import BRepTools
    from OCP.TopAbs import TopAbs_FORWARD
    from OCP.TopoDS import TopoDS, TopoDS_Face
    b = BRep_Builder()
    nf = TopoDS_Face()
    b.MakeFace(nf, BRep_Tool.Surface_s(face), BRep_Tool.Tolerance_s(face))
    b.Add(nf, BRepTools.OuterWire_s(TopoDS.Face(face.Oriented(TopAbs_FORWARD))).Reversed())
    return nf


def test_sound_faces_either_way_round_are_left_alone():
    from OCP.TopoDS import TopoDS
    for f in _faces():
        assert not cad._loop_against_flag(f)
        assert not cad._loop_against_flag(TopoDS.Face(f.Reversed()))


def test_a_face_inside_out_is_found_and_its_area_counts_negative(monkeypatch):
    from OCP.TopoDS import TopoDS
    f = _faces()[0]
    bad = TopoDS.Face(_inside_out(f))
    assert cad._loop_against_flag(bad)
    monkeypatch.setattr(cad, "LOOP_SIGN", False)
    off = cad._signed_area(bad)
    monkeypatch.setattr(cad, "LOOP_SIGN", True)
    on = cad._signed_area(bad)
    assert on < 0 and abs(on) == abs(off)
    # (a sound face keeps its area with the switch on)
    assert cad._signed_area(f) > 0


def test_the_end_check_takes_an_inside_out_face_only_with_the_switch(monkeypatch):
    from OCP.TopoDS import TopoDS

    class Region:
        faces = [0, 1]

    class Asm:
        pass

    asm = Asm()
    good = _faces()[0]
    asm.region_faces = {0: good, 1: TopoDS.Face(_inside_out(good))}
    regions = [Region(), Region()]
    monkeypatch.setattr(cad, "LOOP_SIGN", False)
    assert cad._no_area(asm, None, regions) == set()
    monkeypatch.setattr(cad, "LOOP_SIGN", True)
    assert cad._no_area(asm, None, regions) == {1}
