"""DESIGN_HORN_TORUS (2026-12-05; tube() 2026-12-06): one spindle test, fitting.ring_radius, shared by every place that refuses
spindle tori. A horn torus (R = r within what the file states) is kept with R = r; a spindle further below stays refused;
with the switch off every place asks R > r, as before."""
from types import SimpleNamespace

import numpy as np
import pytest

from mms2c import features as F
from mms2c import merged
from mmm import fitting


@pytest.fixture
def horn_on(monkeypatch):
    monkeypatch.setattr(fitting, "HORN_TORUS", True)


@pytest.fixture
def horn_off(monkeypatch):
    monkeypatch.setattr(fitting, "HORN_TORUS", False)


def test_switch_off_keeps_only_ring_tori(horn_off):
    assert fitting.ring_radius(0.6, 0.5, 1e-4) == 0.6
    assert fitting.ring_radius(0.5, 0.5, 1e-4) is None
    assert fitting.ring_radius(0.4999955, 0.4999978, 1e-4) is None


def test_ring_and_tube_within_the_floor_make_a_horn_torus(horn_on):
    """test part 36's two tori (12-05): R 2e-6 and 6e-6 below r, the file's floor 6.1e-5 (float32 at 552 mm)."""
    floor = float(np.spacing(np.float32(552.69)))
    assert fitting.ring_radius(0.4999955, 0.4999978, floor) == 0.4999978
    assert fitting.ring_radius(0.4999938, 0.5, floor) == 0.5
    assert fitting.ring_radius(0.5000100, 0.5, floor) == 0.5      # (above r but within the floor: the same design)


def test_a_spindle_beyond_the_floor_stays_refused(horn_on):
    assert fitting.ring_radius(1.0, 3.0, 1e-4) is None
    assert fitting.ring_radius(0.5 - 2e-4, 0.5, 1e-4) is None


def test_a_ring_torus_beyond_the_floor_keeps_its_own_radius(horn_on):
    assert fitting.ring_radius(0.5 + 2e-4, 0.5, 1e-4) == 0.5 + 2e-4


def _horn_feature(R, r, floor=6.1e-5):
    """One of our torus features (round the z axis, centre at the origin) and a stub mesh carrying its measured precision
    (merged._flat_precision keeps it on the mesh), so the floor is the given one: test part 36's float32 spacing by
    default. (A stub's few corners, measured, read as a coarse grid: its floor would be anything.)"""
    m = F.Revolved(np.zeros(3), np.array([0.0, 0.0, 1.0]), circle=(R, 0.0, r))
    mesh = SimpleNamespace(pts=np.zeros((3, 3)), tris=np.array([[0, 1, 2]]), ftris=[np.array([0])],
                           _precision=SimpleNamespace(floor=lambda: floor))
    return SimpleNamespace(kind="revolve", model=m), mesh


def test_the_hand_over_keeps_a_horn_torus_with_the_switch(horn_on):
    feature, mesh = _horn_feature(0.4999938, 0.5)
    prim = merged.mmm_surface(feature, mesh)
    assert prim is not None and prim.kind == "torus"
    assert prim.R == prim.r == 0.5
    assert prim.locked


def test_the_hand_over_refuses_it_without_the_switch(horn_off):
    feature, mesh = _horn_feature(0.4999938, 0.5)
    assert merged.mmm_surface(feature, mesh) is None


def test_the_hand_over_still_refuses_a_spindle(horn_on):
    feature, mesh = _horn_feature(1.0, 3.0, floor=1e-4)
    assert merged.mmm_surface(feature, mesh) is None


def _assembler_torus(R, r, floor):
    """The OCC surface MMM's assembler makes for one torus region (a stub region on a tetrahedron's triangles: the
    surface's making reads them only for its seam), with the given floor handed over as build_cad_shell does."""
    from mmm import cad, meshio
    from mmm.topology import RegionGraph
    V = np.array([[0.0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]])
    Fc = np.array([[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]])
    sh = meshio.Shell(V, Fc)
    reg = cad.Region(fitting.Torus(np.zeros(3), np.array([0.0, 0, 1]), R, r), np.arange(4), 1.0)
    rg = RegionGraph(sh.V, sh.F, np.zeros(4, dtype=np.int64), sh.topo)
    asm = cad.CADAssembler(sh.V, rg, [reg], 0.01)
    asm.horn_floor = floor
    return asm._make_surface(reg)


def _saved(surf, tmp_path):
    """A face cut from the surface (a quarter of the tube round the whole ring), the save's spindle check on it, and the
    STEP text it is saved as."""
    import math
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
    from mmm import stepio
    face = BRepBuilderAPI_MakeFace(surf, 0.0, 2 * math.pi, 0.0, math.pi / 2, 1e-7).Face()
    spindle = stepio._revolved_when_written(face)
    path = str(tmp_path / "torus.step")
    stepio.write_step(face, path)
    return spindle, open(path, encoding="latin-1").read()


def test_a_horn_torus_reaches_the_save_with_equal_radii(horn_on, tmp_path):
    """The coarse horn_boss (12-05): MMM's claim solved its torus at R = 2 - 1.4e-12, r = 2, and the save's check, strict as
    OCC's writer is, made it a B-spline. Made by the assembler with the rule, R == r exactly: a plain toroidal surface."""
    surf = _assembler_torus(2.0 - 1.4e-12, 2.0, 1e-6)
    assert surf.MajorRadius() == surf.MinorRadius() == 2.0
    spindle, text = _saved(surf, tmp_path)
    assert not spindle
    assert "TOROIDAL_SURFACE('',#" in text and ",2.,2.)" in text
    assert "B_SPLINE_SURFACE" not in text and "SURFACE_OF_REVOLUTION" not in text


def test_the_save_check_stays_strict_without_the_switch(horn_off, tmp_path):
    """The check mirrors OCC's writer and is not where the rule lives: off, the same torus is a spindle to it."""
    surf = _assembler_torus(2.0 - 1.4e-12, 2.0, 1e-6)
    assert surf.MajorRadius() < surf.MinorRadius()
    spindle, text = _saved(surf, tmp_path)
    assert spindle
    assert "TOROIDAL_SURFACE" not in text


def test_the_assembler_keeps_a_spindle_beyond_the_floor_as_fitted(horn_on):
    surf = _assembler_torus(1.0, 3.0, 1e-4)
    assert (surf.MajorRadius(), surf.MinorRadius()) == (1.0, 3.0)


def _fillet_pieces(R, r, floor=6.1e-5, cells=24, per_piece=2):
    """A fillet on the torus round the z axis (centre circle R, tube r): the quarter of the tube from the outer equator to
    the top, a quarter of the way round the axis, as a mesh of one facet per triangle, cut along the axis into pieces that
    are little spheres of the tube radius (a coarse mesh's band, as _band_tori finds them), with the mesh's precision
    stubbed to the given floor. Returns the mesh, one region holding every facet, and the pieces."""
    th = np.linspace(0.0, np.pi / 2, cells + 1)
    ph = np.linspace(0.0, np.pi / 2, 7)
    T, Ph = np.meshgrid(th, ph, indexing="ij")
    rho = R + r * np.cos(Ph)
    pts = np.c_[(rho * np.cos(T)).ravel(), (rho * np.sin(T)).ravel(), (r * np.sin(Ph)).ravel()]
    at = lambda i, j: i * len(ph) + j  # noqa: E731
    tris, piece_of = [], []
    for i in range(cells):
        for j in range(len(ph) - 1):
            tris += [(at(i, j), at(i + 1, j), at(i + 1, j + 1)), (at(i, j), at(i + 1, j + 1), at(i, j + 1))]
            piece_of += [i // per_piece] * 2
    tris = np.array(tris)
    fverts = [t.copy() for t in tris]
    a, b, c = pts[tris[:, 0]], pts[tris[:, 1]], pts[tris[:, 2]]
    farea = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    mesh = SimpleNamespace(pts=pts, fverts=fverts, farea=farea, precision=SimpleNamespace(floor=lambda: floor))
    piece_of = np.array(piece_of)
    pieces = []
    for k in range(cells // per_piece):
        mid = (k + 0.5) * per_piece * (np.pi / 2) / cells
        pieces.append(SimpleNamespace(kind="ball", model=F.Sphere(np.array([R * np.cos(mid), R * np.sin(mid), 0.0]), r),
                                      facets=np.flatnonzero(piece_of == k)))
    region = SimpleNamespace(facets=np.arange(len(tris)), free=np.zeros(len(tris), dtype=bool))
    return mesh, region, pieces


def _tubes_offered(monkeypatch, R, r, floor=6.1e-5):
    """The models _band_tori's tube() hands on to be regrown (F._candidate, stubbed to record them and grow nothing)."""
    offered = []
    monkeypatch.setattr(F, "_candidate", lambda mesh, region, model, seeds, axis_fixed=False: offered.append(model))
    monkeypatch.setattr(F, "_mesh_tol", 0.01)
    mesh, region, pieces = _fillet_pieces(R, r, floor)
    F._band_tori(mesh, [region], pieces)
    return offered


def test_a_horn_fillet_from_tube_pieces_is_kept_with_the_switch(horn_on, monkeypatch):
    """A horn fillet assembled from tube pieces, R fitted a few millionths below r, was
    refused by tube()'s own R <= r test. With the switch it asks fitting.ring_radius: kept, R = r."""
    offered = _tubes_offered(monkeypatch, 0.5 - 3e-6, 0.5)
    tori = [m for m in offered if m.kind == "torus"]
    assert tori and len(tori) == len(offered)
    assert all(m.circle[0] == m.circle[2] for m in tori)
    assert all(abs(m.circle[2] - 0.5) < 1e-6 for m in tori)


def test_the_horn_fillet_from_tube_pieces_is_refused_without_the_switch(horn_off, monkeypatch):
    assert _tubes_offered(monkeypatch, 0.5 - 3e-6, 0.5) == []


def test_a_spindle_fillet_from_tube_pieces_stays_refused(horn_on, monkeypatch):
    assert not [m for m in _tubes_offered(monkeypatch, 0.4, 0.5) if m.kind == "torus"]


def test_a_ring_fillet_from_tube_pieces_keeps_its_radius(horn_on, monkeypatch):
    offered = _tubes_offered(monkeypatch, 2.0, 0.5)
    assert offered and all(m.kind == "torus" and abs(m.circle[0] - 2.0) < 1e-6 for m in offered)
