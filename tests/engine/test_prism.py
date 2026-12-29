"""The extrusion reading (mms2c/prism.py, DESIGN_PRISM; Profile Surfaces, 2026-11-25) on shapes with known
answers, made with OpenCascade and meshed as the engine meshes (meshguard): what it must read, and the guards it must
refuse (draft, twist, steps, a hole across the direction, noise)."""
import math
import os

import mms2c  # noqa: F401  (before numpy)
import numpy as np
import pytest

from mms2c import prism
from mms2c.features import Mesh, load_stl, TOL, FLOAT_TOL, grid_noise


def _occ():
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
    from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt

    def cut(a, *bs):
        for b in bs:
            a = BRepAlgoAPI_Cut(a, b).Shape()
        return a

    def add(a, *bs):
        for b in bs:
            a = BRepAlgoAPI_Fuse(a, b).Shape()
        return a

    def box(x, y, z, dx, dy, dz):
        return BRepPrimAPI_MakeBox(gp_Pnt(x, y, z), dx, dy, dz).Shape()

    def cyl(r, h, at=(0, 0, 0), d=(0, 0, 1)):
        return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*at), gp_Dir(*d)), r, h).Shape()

    return cut, add, box, cyl


def _round_vertical_edges(shape, r):
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet
    from OCP.GeomAbs import GeomAbs_Line
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    mk = BRepFilletAPI_MakeFillet(shape)
    ex = TopExp_Explorer(shape, TopAbs_EDGE)
    while ex.More():
        e = TopoDS.Edge_s(ex.Current()) if hasattr(TopoDS, "Edge_s") else TopoDS.Edge(ex.Current())
        c = BRepAdaptor_Curve(e)
        if c.GetType() == GeomAbs_Line and abs(c.Line().Direction().Z()) > 0.999:
            mk.Add(r, e)
        ex.Next()
    return mk.Shape()


def _polygon_prism(n, R, h):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon
    from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
    from OCP.gp import gp_Pnt, gp_Vec
    mk = BRepBuilderAPI_MakePolygon()
    for i in range(n):
        a = 2 * math.pi * i / n
        mk.Add(gp_Pnt(R * math.cos(a), R * math.sin(a), 0))
    mk.Close()
    return BRepPrimAPI_MakePrism(BRepBuilderAPI_MakeFace(mk.Wire()).Face(), gp_Vec(0, 0, h)).Shape()


def _loft(lo, hi, h, turn_deg=0.0):
    """A body between a square of side lo at z = 0 and one of side hi at z = h, turned by turn_deg (draft or twist)."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon
    from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
    from OCP.gp import gp_Pnt

    def square(s, z, t):
        mk = BRepBuilderAPI_MakePolygon()
        for k in range(4):
            a = math.radians(45 + 90 * k + t)
            mk.Add(gp_Pnt(s / math.sqrt(2) * math.cos(a), s / math.sqrt(2) * math.sin(a), z))
        mk.Close()
        return mk.Wire()

    th = BRepOffsetAPI_ThruSections(True, True)
    th.AddWire(square(lo, 0.0, 0.0))
    th.AddWire(square(hi, h, turn_deg))
    th.Build()
    return th.Shape()


def _slotted_bar():
    cut, add, box, cyl = _occ()
    bar = _round_vertical_edges(box(0, 0, 0, 60, 24, 8), 3.0)
    slot = add(cyl(4, 10, (20, 12, -1)), cyl(4, 10, (40, 12, -1)), box(20, 8, -1, 20, 8, 10))
    return cut(bar, slot)


def _mesh(shape, tmp_path, name, deflection=0.01, angle=0.2):
    from OCP.BRepTools import BRepTools
    from OCP.StlAPI import StlAPI_Writer
    from mmm import meshguard
    BRepTools.Clean_s(shape)
    meshguard.mesh(shape, deflection, False, angle, True)
    path = os.path.join(str(tmp_path), name + ".stl")
    StlAPI_Writer().Write(shape, path)
    return load_stl(path)


def _read(V, F):
    M = Mesh(V, F)
    size = float(np.linalg.norm(V.max(0) - V.min(0)))
    return prism.read(M.pts, M.tris, 5e-4 * size * 0.98, TOL + FLOAT_TOL * float(np.abs(V).max()) + grid_noise(V),
                      groups=M.ftris)


def _radii(r):
    return sorted(round(a.radius, 3) for a in r.arcs)


@pytest.mark.parametrize("mesh", [(0.01, 0.2), (0.05, 0.5)])
def test_slotted_bar_reads_its_fillets_and_slot_ends(tmp_path, mesh):
    r = _read(*_mesh(_slotted_bar(), tmp_path, "slotted", *mesh))
    assert not r.refused, r.refused
    assert abs(abs(r.d[2]) - 1) < 1e-9
    assert all(r.stated)
    got = _radii(r)
    assert got.count(3.0) == 4 and got.count(4.0) == 2 and len(got) == 6, got
    assert all(len(a.tris) for a in r.arcs)
    assert sum(1 for a in r.arcs if a.convex) == 4      # (the bar's corners are bosses; the slot's ends are holes)


def test_hex_bar_is_six_flats_not_a_circle(tmp_path):
    r = _read(*_mesh(_polygon_prism(6, 10.0, 40.0), tmp_path, "hex"))
    assert not r.refused, r.refused
    assert r.arcs == [] and all(r.stated)       # (six corners on a circle, each turning 60 degrees: flats)


def test_d_shaft_reads_its_round_and_its_flat(tmp_path):
    cut, add, box, cyl = _occ()
    r = _read(*_mesh(cut(cyl(8, 50), box(6.5, -10, -1, 4, 20, 52)), tmp_path, "dshaft"))
    assert not r.refused, r.refused
    assert _radii(r) == [8.0] and all(r.stated)     # (the flat is one chord on the cap: a flat wall, no line needed)


def test_stepped_prism_is_refused_for_now(tmp_path):
    cut, add, box, cyl = _occ()
    r = _read(*_mesh(cut(add(box(0, 0, 0, 40, 30, 5), box(0, 0, 5, 20, 30, 10)), cyl(3, 20, (10, 15, -1))),
                     tmp_path, "stepped"))
    assert r.refused and "outlines differ" in r.refused
    assert r.arcs == []


@pytest.mark.parametrize("hi, turn", [(29.3, 0.0), (30.0, 6.0)])
def test_draft_and_twist_are_refused(tmp_path, hi, turn):
    r = _read(*_mesh(_loft(30.0, hi, 20.0, turn), tmp_path, f"loft_{hi}_{turn}"))
    assert r.refused, (r.levels, r.cover)
    assert r.arcs == []


def test_a_hole_across_the_direction_is_refused(tmp_path):
    cut, add, box, cyl = _occ()
    r = _read(*_mesh(cut(_slotted_bar(), cyl(1.5, 30, (5, -1, 4), (0, 1, 0))), tmp_path, "cross"))
    assert r.refused and "not one prism" in r.refused


def test_noise_invents_no_radius(tmp_path):
    V, F = _mesh(_slotted_bar(), tmp_path, "noisy")
    rng = np.random.default_rng(7)
    V = V + rng.normal(0.0, 0.01, V.shape)
    r = _read(V, F)
    assert all(abs(a.radius - 3.0) <= 1e-3 or abs(a.radius - 4.0) <= 1e-3 for a in r.arcs), _radii(r)


def test_a_spline_stretch_leaves_its_loop_unclaimed():
    # (an outline of a quarter ellipse closed by two lines: the ellipse is no line and no arc)
    t = np.linspace(0.0, math.pi / 2, 60)
    curve = np.c_[20 * np.cos(t), 8 * np.sin(t)]
    P = np.vstack([np.array([[0.0, 0.0]]), curve, np.array([[0.0, 0.0]])])
    P = np.vstack([P[:-1][::-1], P[:1]])          # (closed, starting at the corner)
    tau = 1e-5
    from mmm import outline
    ka, kl = prism.resolve(P, prism.stated_windows(P, outline.arc_fit, 5, tau),
                           prism.stated_windows(P, outline.line_fit, 3, tau), tau)
    assert not prism.wholly_stated(P, ka + kl)


def test_greedy_scan_misses_an_arc_after_a_tangent_corner_and_windows_find_it():
    # (a line running tangent into a quarter circle of radius 5, then a sharp corner back: faults/pieces_greedy_00008955)
    line = np.c_[np.linspace(-10.0, 0.0, 30), np.full(30, 0.0)]
    t = np.linspace(-math.pi / 2, 0.0, 40)[1:]
    arc = np.c_[5 * np.cos(t), 5 + 5 * np.sin(t)]
    back = np.c_[np.linspace(5.0, -10.0, 30)[1:], np.full(29, 5.0)]
    P = np.vstack([line, arc, back])
    P = np.vstack([P, P[:1]])
    tau = 1e-6
    from mmm import outline
    ka, kl = prism.resolve(P, prism.stated_windows(P, outline.arc_fit, 5, tau),
                           prism.stated_windows(P, outline.line_fit, 3, tau), tau)
    radii = [prism.circle(P[i:j + 1])[1] for i, j in ka]
    assert any(abs(r - 5.0) < 1e-6 for r in radii), radii


@pytest.mark.parametrize("mesh", [(0.01, 0.2), (0.05, 0.5)])
def test_a_flat_on_a_tube_is_not_taken_into_its_cylinder(tmp_path, mesh):
    # (known shape tube_flat_cut: a window cut through one side of a tube, its flat's corners on the outer circle. The
    # flat spans 63.6 degrees round the axis where the coarse mesh's chords span 8: it is the design's, not a chord.)
    cut, add, box, cyl = _occ()
    V, F = _mesh(cut(cut(cyl(10, 40), cyl(7, 42, (0, 0, -1))), box(8.5, -12, 15, 4, 24, 10)), tmp_path, "tube_flat", *mesh)
    r = _read(V, F)
    assert not r.refused, r.refused
    assert _radii(r) == [7.0, 10.0]
    M = Mesh(V, F)
    for a in r.arcs:
        assert not (np.abs(M.pts[M.tris[a.tris]][..., 0] - 8.5) < 1e-4).all(axis=1).any()


def _closed_strip_cylinder(r, h, n=32):
    """A capped cylinder tessellated as an Onshape strip: every corner on the two edge circles, caps as fans."""
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ring = np.c_[r * np.cos(t), r * np.sin(t)]
    pts = np.vstack([np.c_[ring, np.zeros(n)], np.c_[ring, np.full(n, h)], [[0, 0, 0], [0, 0, h]]])
    tris = []
    for i in range(n):
        j = (i + 1) % n
        tris += [[i, j, n + j], [i, n + j, n + i], [2 * n, j, i], [2 * n + 1, n + i, n + j]]
    return pts, np.array(tris)


@pytest.mark.parametrize("r", [152.4, 6.0 * 25.4])
def test_a_closed_arc_keeps_its_seam_triangles_whatever_the_last_bit(r, monkeypatch):
    """A closed outline stores its seam point twice; a seam corner ties between the two copies in the nearest-point
    lookup, and the tie-break moved with the radius's last bit: 152.4 kept all 32 strip facets, 152.39999999999998
    (6.0 * 25.4) only 30, and the cylinder was refused (2026-12-04)."""
    from mms2c import features as F, workers as W
    monkeypatch.setattr(prism, "ON", True)
    monkeypatch.setattr(W, "get", lambda wait=True: None)
    pts, tris = _closed_strip_cylinder(r, 254.0)
    _, feats, _ = F.analyze(pts, tris)
    cyl = [f for f in feats if getattr(f.model, "kind", None) == "cylinder"]
    assert len(cyl) == 1 and len(cyl[0].facets) == 32


def test_the_seam_counts_as_both_its_indices():
    P = np.array([[1.0, 0.0], [0.0, 1.0], [-1.0, 0.0], [0.0, -1.0], [1.0, 0.0]])
    assert prism._in_span(np.array([4]), 0, 3, P).all()          # (the closing copy, on a stretch that starts at 0)
    assert prism._in_span(np.array([0]), 2, 4, P).all()          # (the first copy, on a stretch that ends at the close)
    assert not prism._in_span(np.array([2]), 3, 4, P).any()
    open_P = P[:-1]
    assert not prism._in_span(np.array([0]), 2, 3, open_P).any()  # (an open run has no seam)
