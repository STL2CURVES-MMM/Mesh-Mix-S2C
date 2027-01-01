"""mmm/cad.py _cusp_crossing looks only at a border holding two circular arcs, all it looks for (its watched
child now runs the check itself):
asked about a thread's helical borders read back from a file, the native check ended a conversion in an access violation
(f_long_d8_l12, 2026-11-08). _circular_edges counts them."""
import os
import sys
from types import SimpleNamespace

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import OCP.BRepCheck as brepcheck  # noqa: E402
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeWire  # noqa: E402
from OCP.GC import GC_MakeArcOfCircle  # noqa: E402
from OCP.gp import gp_Pnt  # noqa: E402
from OCP.TopAbs import TopAbs_WIRE  # noqa: E402
from OCP.TopExp import TopExp_Explorer  # noqa: E402
from OCP.TopoDS import TopoDS  # noqa: E402

from mmm import cad  # noqa: E402


def _face(*pieces):
    """A flat face bounded by straight pieces ((x, y), (x, y)) and arcs ((x, y), (x, y), (x, y)) through three points."""
    wire = BRepBuilderAPI_MakeWire()
    for p in pieces:
        pts = [gp_Pnt(x, y, 0.0) for x, y in p]
        if len(pts) == 2:
            wire.Add(BRepBuilderAPI_MakeEdge(pts[0], pts[1]).Edge())
        else:
            wire.Add(BRepBuilderAPI_MakeEdge(GC_MakeArcOfCircle(*pts).Value()).Edge())
    return BRepBuilderAPI_MakeFace(wire.Wire(), True).Face()


def _wire(face):
    return TopoDS.Wire(TopExp_Explorer(face, TopAbs_WIRE).Current())


SQUARE = _face(((0, 0), (2, 0)), ((2, 0), (2, 2)), ((2, 2), (0, 2)), ((0, 2), (0, 0)))
HALF_DISC = _face(((0, 0), (2, 0)), ((2, 0), (1, 1), (0, 0)))
STADIUM = _face(((0, 0), (2, 0)), ((2, 0), (3, 1), (2, 2)), ((2, 2), (0, 2)), ((0, 2), (-1, 1), (0, 0)))


def test_circular_edges_are_counted():
    assert cad._circular_edges(_wire(SQUARE)) == 0
    assert cad._circular_edges(_wire(HALF_DISC)) == 1
    assert cad._circular_edges(_wire(STADIUM)) == 2


def _edges(face):
    from OCP.TopAbs import TopAbs_EDGE
    out, ex = [], TopExp_Explorer(face, TopAbs_EDGE)
    while ex.More():
        out.append(TopoDS.Edge(ex.Current()))
        ex.Next()
    return out


def test_a_crossing_off_the_arcs_does_not_stop_the_look(monkeypatch):
    """The watched child reports every wire that crosses itself; only one holding two arcs is looked at, and one
    that isn't, or names no two edges, is passed over for the face's other borders (2026-11-09)."""
    from mmm import meshguard

    sq, st = _edges(SQUARE), _edges(STADIUM)
    hits = [meshguard.Crossing(_wire(SQUARE), sq[0], sq[1]), meshguard.Crossing(_wire(STADIUM), None, None),
            meshguard.Crossing(_wire(STADIUM), st[0], st[2])]
    monkeypatch.setattr(meshguard, "self_crossings", lambda faces, flag=False: [hits])
    seen = []
    real = cad._circular_edges

    def counting(wire):
        seen.append(real(wire))
        return seen[-1]

    monkeypatch.setattr(cad, "_circular_edges", counting)
    assert cad._cusp_crossing(SimpleNamespace(region_faces={0: STADIUM}), 0) == []
    # (the square's crossing and the unnamed one were passed over; the stadium's two straight edges ended the look)
    assert seen == [0, 2]


def test_a_face_the_check_died_on_has_no_cusp(monkeypatch):
    from mmm import meshguard

    monkeypatch.setattr(meshguard, "self_crossings", lambda faces, flag=False: [[meshguard.Crossing(died=True)]])
    assert cad._cusp_crossing(SimpleNamespace(region_faces={0: STADIUM}), 0) == []
