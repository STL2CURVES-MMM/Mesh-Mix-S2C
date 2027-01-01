"""The check (DESIGN_TESS_TRUE, mmm/fidelity.py _true_to_face): the check's triangles of a face are held to the face
before they are measured. A narrow plane ring like a test part's (r 32.5 and 32.49, 0.01 wide) must come out with its own
area at every deflection, whatever OpenCascade's mesher does with its hole; a plain face is left as meshed.
(2026-12-18; the triangles in hand, 2026-12-29.)"""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import mms2c  # noqa: E402,F401  (first: the engine's own BLAS kernel)
from mmm import fidelity  # noqa: E402


def _ring(R=32.5, w=0.01):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeWire
    from OCP.gp import gp_Ax2, gp_Circ, gp_Dir, gp_Pnt, gp_Pln
    ax = gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1))
    outer = BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(gp_Circ(ax, R)).Edge()).Wire()
    inner = BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(gp_Circ(ax, R - w)).Edge()).Wire()
    mk = BRepBuilderAPI_MakeFace(gp_Pln(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), outer)
    inner.Reverse()
    mk.Add(inner)
    return mk.Face()


def _flat_area(V, F):
    return 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1).sum()


@pytest.mark.parametrize("d", [0.5, 0.2, 0.1, 0.05, 0.02])
def test_a_narrow_ring_keeps_its_own_area(monkeypatch, d):
    monkeypatch.setattr(fidelity, "TESS_TRUE", True)
    true = np.pi * (32.5 ** 2 - 32.49 ** 2)
    notes = {"want_uv": True}
    V, F, _ = fidelity.tessellate(_ring(), d, notes=notes, as_read=True)
    a = _flat_area(V, F)
    # (its triangles may spill past the outline by the deflection at most: deflection x perimeter)
    assert abs(a - true) <= d * 2 * np.pi * (32.5 + 32.49)
    assert notes["face_area"][0] == pytest.approx(true, rel=1e-6)


def test_a_trimmed_face_keeps_one_owner_per_triangle(monkeypatch):
    # (a face trimmed by the check gives fewer triangles than its triangulation holds; each kept triangle has one owner)
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    monkeypatch.setattr(fidelity, "TESS_TRUE", True)

    def drop_first(face, tri, loc, deflection, angle, gap=0.0, seen=None):
        keep = np.ones(tri.NbTriangles(), dtype=bool)
        keep[0] = False
        return tri, keep, "trimmed", (1.0, 1.0)

    monkeypatch.setattr(fidelity, "_true_to_face", drop_first)
    notes = {"want_uv": True}
    V, F, owner = fidelity.tessellate(BRepPrimAPI_MakeBox(10, 20, 30).Shape(), 0.05, notes=notes, as_read=True)
    assert len(owner) == len(F)
    assert len(notes["tess_true"]) == 6


def test_the_stated_edge_gap_is_read_before_it_is_forced(monkeypatch):
    # (each face's largest edge tolerance as the file states it: here a box with one edge loosened to 0.03)
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    from OCP.ShapeFix import ShapeFix_ShapeTolerance
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopExp import TopExp_Explorer
    box = BRepPrimAPI_MakeBox(10, 20, 30).Shape()
    ShapeFix_ShapeTolerance().SetTolerance(TopExp_Explorer(box, TopAbs_EDGE).Current(), 0.03, TopAbs_EDGE)
    g = fidelity._edge_gaps(box)
    assert len(g) == 6 and max(g) == pytest.approx(0.03) and min(g) < 1e-3


def test_a_plain_face_is_left_as_meshed(monkeypatch):
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    monkeypatch.setattr(fidelity, "TESS_TRUE", True)
    notes = {"want_uv": True}
    V1, F1, _ = fidelity.tessellate(BRepPrimAPI_MakeBox(10, 20, 30).Shape(), 0.05, notes=notes, as_read=True)
    assert "tess_true" not in notes
    monkeypatch.setattr(fidelity, "TESS_TRUE", False)
    V0, F0, _ = fidelity.tessellate(BRepPrimAPI_MakeBox(10, 20, 30).Shape(), 0.05, notes={}, as_read=True)
    assert len(F1) == len(F0) and np.allclose(V1, V0)


def _filled(monkeypatch, R, w, again):
    """A ring whose first meshing fills its hole (a disc's triangles laid on it, as OpenCascade's mesher does on narrow rings) and
    whose finer meshings give nothing. again: whether meshing it as at first gives those triangles a second time. Returns the
    ring, 7 up, and the calls' deflections."""
    from OCP.BRep import BRep_Builder, BRep_Tool
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeWire
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS
    from OCP.gp import gp_Ax2, gp_Circ, gp_Dir, gp_Pln, gp_Pnt, gp_Trsf, gp_Vec
    from mmm import meshguard

    edge = BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), R)).Edge()
    disc = BRepBuilderAPI_MakeFace(gp_Pln(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), BRepBuilderAPI_MakeWire(edge).Wire()).Face()
    meshguard._native(disc, 0.05, False, 0.25, False)
    laid = BRep_Tool.Triangulation_s(disc, TopLoc_Location())
    asked = []

    def mesh(shape, deflection, *_):
        asked.append(deflection)
        if len(asked) == 1 or (again and deflection == asked[0]):
            BRep_Builder().UpdateFace(TopoDS.Face(TopExp_Explorer(shape, TopAbs_FACE).Current()), laid)
        return meshguard.Result()

    monkeypatch.setattr(meshguard, "mesh", mesh)
    monkeypatch.setattr(fidelity, "TESS_TRUE", True)
    up = gp_Trsf()
    up.SetTranslation(gp_Vec(0, 0, 7))
    return _ring(R, w).Moved(TopLoc_Location(up)), asked


@pytest.mark.parametrize("again", [True, False])
def test_the_triangles_in_hand_stand_when_the_mesher_gives_no_more(monkeypatch, again):
    # (a face's finer meshing was stopped for time, and meshed again as at first it came out with no
    # triangles at all. The check asked None for its triangles, and the part lost its whole CAD attempt)
    ring, asked = _filled(monkeypatch, 10.0, 6.0, again)
    notes = {"want_uv": True}
    V, F, owner = fidelity.tessellate(ring, 0.05, notes=notes, as_read=True)
    assert asked == [0.05, 0.0125, 0.05]                    # (meshed, finer, as at first; never from the shape itself)
    assert notes["tess_true"] == {0: "trimmed"} and notes["retried"] == set()
    c = V[F].mean(axis=1)
    r = np.linalg.norm(c[:, :2], axis=1)
    assert len(F) and len(owner) == len(F) and r.min() > 4 and np.allclose(c[:, 2], 7)


def test_a_face_whose_triangles_cannot_be_trusted_is_not_measured_as_good(monkeypatch):
    # (none of the triangles in hand lies on this ring: they stand, and the face counts as measured only coarsely)
    ring, _ = _filled(monkeypatch, 32.5, 0.0001, False)
    notes = {"want_uv": True}
    V, F, _ = fidelity.tessellate(ring, 0.05, notes=notes, as_read=True)
    assert notes["tess_true"] == {0: "unsure"} and len(F)
    assert notes["coarse"] == {0: 0.05}
