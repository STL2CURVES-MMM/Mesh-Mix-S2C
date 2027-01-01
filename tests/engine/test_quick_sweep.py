"""DESIGN_SMOOTH_SWEEP (mmm/quicksweep.py, 2026-12-29): on Smooth's way a quick look finds the flats and the
whole cylinders, cones, balls and rings the mesh states, and they are built as what they are; a sculpture that has none is
Smooth's as before. The shapes are made here; no mesh is stored."""
import math
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
m3 = pytest.importorskip("manifold3d")

import mms2c  # noqa: E402,F401
from mmm import cad, meshio, quicksweep, smooth, stepio  # noqa: E402
from mmm.report import NULL  # noqa: E402


@pytest.fixture(autouse=True)
def the_cells_alone(monkeypatch):
    """What is tested here holds however the two switches stand: the net that ends at the finds has its own tests (test_smooth_border.py)."""
    from mmm import calmnet
    monkeypatch.setattr(smooth, "BORDER", False)
    monkeypatch.setattr(calmnet, "ON", False)


def _ball(n, dent=0.12, size=15.0):
    """A dented ball, no part of it plain: 20 * 4 ** n triangles."""
    t = (1 + 5 ** 0.5) / 2
    V = np.array([(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
                  (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)], float)
    F = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
                  (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
                  (8, 6, 7), (9, 8, 1)])
    for _ in range(n):
        e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
        u, i = np.unique(e, axis=0, return_inverse=True)
        a, b, c = i.reshape(3, -1) + len(V)
        V = np.concatenate([V, (V[u[:, 0]] + V[u[:, 1]]) / 2])
        F = np.concatenate([np.c_[F[:, 0], a, c], np.c_[F[:, 1], b, a], np.c_[F[:, 2], c, b], np.c_[a, b, c]])
        V /= np.linalg.norm(V, axis=1)[:, None]
    d = V / np.linalg.norm(V, axis=1)[:, None]
    r = size * (1 + dent * np.sin(3 * d[:, 0] + 1) * np.cos(4 * d[:, 1]) + 0.6 * dent * np.sin(5 * d[:, 2] + 2 * d[:, 0]))
    return d * r[:, None], F


def _solid(V, F):
    return m3.Manifold(m3.Mesh(vert_properties=np.asarray(V, np.float32), tri_verts=np.asarray(F, np.uint32)))


def _mesh(m):
    x = m.to_mesh()
    return np.asarray(x.vert_properties, dtype=float)[:, :3], np.asarray(x.tri_verts, dtype=np.int64)


def _figure(n=3):
    V, F = _ball(n)
    return _mesh(_solid(V + [0, 0, 24], F) + m3.Manifold.cylinder(14, 16, 16, 64))


def _turned(V):
    c, s = math.cos(0.6), math.sin(0.6)
    R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, s, -c], [0, c, s]])
    return (V @ R.T + [11.3, -7.9, 23.1]).astype(np.float32).astype(float)


def _rings(P, n):
    """A profile (radius, height) turned round z in n steps, its ends closed by a fan each."""
    a = np.arange(n) * 2 * math.pi / n
    V = np.concatenate([np.c_[r * np.cos(a), r * np.sin(a), np.full(n, z)] for r, z in P] + [[[0, 0, P[0][1]], [0, 0, P[-1][1]]]])
    F = []
    for k in range(len(P) - 1):
        for i in range(n):
            j = (i + 1) % n
            F += [(k * n + i, k * n + j, (k + 1) * n + j), (k * n + i, (k + 1) * n + j, (k + 1) * n + i)]
    m = len(P)
    for i in range(n):
        j = (i + 1) % n
        F += [(m * n, j, i), (m * n + 1, (m - 1) * n + i, (m - 1) * n + j)]
    return V.astype(np.float32).astype(float), np.array(F, np.int64)


def _found(V, F, tol=0.03):
    s = meshio.Shell(np.asarray(V, float), np.asarray(F, np.int64))
    assert s.closed
    return quicksweep.find(s.V, s.F, s.topo, tol)


@pytest.mark.parametrize("place", [lambda V: V, _turned])
def test_the_pedestal_and_its_flats_are_found(place):
    V, F = _figure()
    found, rest = _found(place(V), F)
    assert sorted(s.kind for s, _ in found) == ["cylinder", "plane", "plane"]
    assert next(s.r for s, _ in found if s.kind == "cylinder") == pytest.approx(16, abs=1e-4)
    every = np.concatenate([t for _, t in found] + rest)
    assert len(every) == len(F) == len(np.unique(every))


@pytest.mark.parametrize("n,k", [(24, 14), (60, 30)])
def test_the_facets_of_a_coarse_sphere_are_no_flats(n, k):
    """Each of its quads lies on a plane, and so do the flat caps at its poles."""
    P = [(30 * math.sin(math.pi * (i + 1) / (k + 1)), 30 - 30 * math.cos(math.pi * (i + 1) / (k + 1))) for i in range(k)]
    found, _ = _found(*_rings(P, n))
    assert not found


def test_a_low_polygon_figure_and_a_plain_sculpture_have_nothing_to_find():
    for n in (1, 2, 4):
        assert not _found(*_ball(n))[0]


def test_a_foot_with_a_rounded_edge_is_found():
    r = 2.0
    P = [(18 - r + r * math.cos(x), r + r * math.sin(x)) for x in np.linspace(-math.pi / 2, 0, 9)]
    P += [(18 + 6 * math.sin(math.pi * z), 2 + 50 * z) for z in np.linspace(0, 1, 30)[1:]]
    P += [(18 * math.cos(x), 52 + 18 * math.sin(x)) for x in np.linspace(0, math.pi / 2, 14)[1:-1]]
    found, _ = _found(*_rings(P, 72))
    flats = [s for s, _ in found if s.kind == "plane" and abs(s.origin[2]) < 1e-6]
    assert len(flats) == 1


def _on_a_foot(n, z):
    """A vase whose foot is a fan of n triangles; z(corner's number, 0 to n - 1, or n for the middle) moves its corners."""
    P = [(18 + 6 * math.sin(math.pi * h), 50 * h) for h in np.linspace(0, 1, 30)]
    P += [(18 * math.cos(x), 50 + 18 * math.sin(x)) for x in np.linspace(0, math.pi / 2, 14)[1:-1]]
    V, F = _rings(P, n)
    V[:n, 2] = [z(i) for i in range(n)]
    V[-2, 2] = z(n)
    found, rest = _found(V, F)
    return [t for s, t in found if s.kind == "plane" and abs(s.origin[2]) < 0.01], rest


def test_a_foot_whose_corners_were_moved_by_thinning_is_a_flat():
    """18 triangles, their corners up to 0.0007 off one plane, a thousand steps of the file, as on a thinned sculpture."""
    rng = np.random.default_rng(3)
    off = rng.uniform(-7e-4, 7e-4, 19)
    flats, _ = _on_a_foot(18, lambda i: off[i])
    assert [len(t) for t in flats] == [18]


def test_triangles_in_line_by_chance_are_no_flat():
    """On a fine smooth skin many a neighbour lies on the same plane to the file's precision; here three triangles along a soft
    crease, as on a real flower. A flat stands out all the way round, and not on the crease's side alone."""
    V, F = _ball(5, dent=0.04)
    V[:, 2] -= 0.33 * np.abs(V[:, 0] - 0.4)         # (a ridge all over it, bent by some 36 degrees on top)
    V = V.astype(np.float32).astype(float)
    m = quicksweep._Mesh(V, F)
    crease = np.flatnonzero((m.bend > math.radians(25)) & m.soft)
    beside = {}
    for a, b in m.t:
        beside.setdefault(int(a), set()).add(int(b))
        beside.setdefault(int(b), set()).add(int(a))
    on = {int(t) for t in m.t[crease].ravel()}
    # (two triangles that each have an edge on the crease, with the one between them on the same side)
    strips = [(f, a, b) for f in beside for a in beside[f] & on for b in beside[f] & on if a < b and f not in on
              and m.fn[a] @ m.fn[b] > 0.99]
    assert strips
    tried = 0
    for strip in strips[:40]:
        W = V.copy()
        ids = np.unique(F[list(strip)])
        w, c, _ = quicksweep._plane(W[ids], m.fn[strip[0]])
        W[ids] -= ((W[ids] - c) @ w)[:, None] * w
        s = meshio.Shell(W, F)
        tried += s.closed
        assert not quicksweep.find(s.V, s.F, s.topo, 0.03)[0]
    assert tried > 20


def test_what_covers_less_than_a_cell_leaves_the_piece_as_it_was():
    """A flat of a thousandth of the area isn't worth another way for the whole sculpture."""
    V, F = _ball(4)
    peg = m3.Manifold.cylinder(6, 0.6, 0.6, 24).translate([0, 0, 13])
    V, F = _mesh(_solid(V, F) + peg)
    s = meshio.Shell(V, F)
    assert quicksweep.find(s.V, s.F, s.topo, 0.03)[0]
    assert not quicksweep.find(s.V, s.F, s.topo, 0.03, 80)[0]


@pytest.mark.parametrize("n", [18, 72])
@pytest.mark.parametrize("way", [1, -1])
def test_a_foot_domed_on_purpose_is_no_flat(n, way):
    """As near to one plane as the thinned foot, but every bend goes the same way."""
    flats, rest = _on_a_foot(n, lambda i: way * 0.002 * (i == n))
    assert not flats and n in [len(t) for t in rest]


@pytest.mark.parametrize("n", [8, 12, 24, 96])
@pytest.mark.parametrize("top", [30, 25])
def test_the_ends_of_a_plain_round_base_are_flats(n, top):
    """A disc's corners lie on one circle, so on countless balls and rings too; and on such a body nearly every edge is sharp."""
    found, rest = _found(*_mesh(m3.Manifold.cylinder(8, 30, top, n)))
    kinds = sorted(s.kind for s, _ in found)
    assert kinds.count("plane") >= 2 and not {"sphere", "torus"} & set(kinds)
    if n > 16:
        assert len(kinds) == 3 and not rest


@pytest.mark.parametrize("n, round_", [(10, False), (12, False), (16, False), (17, True), (24, True)])
@pytest.mark.parametrize("top", [16, 9, 0])
def test_a_column_of_few_sides_keeps_them(n, round_, top):
    """Sixteen sides or fewer may have been drawn, as the CAD way tells the user; seventeen are a coarse round, straight or tapered."""
    found, _ = _found(*_mesh(m3.Manifold.cylinder(14, 16, top, n)))
    kinds = [s.kind for s, _ in found]
    assert ("cylinder" in kinds or "cone" in kinds) == round_ and kinds.count("plane") >= (1 if top == 0 else 2)


@pytest.mark.parametrize("n", [8, 10, 24])
def test_a_tip_is_no_ball(n):
    """Its corners, one ring and the tip, always lie on a ball too."""
    found, _ = _found(*_mesh(m3.Manifold.cylinder(6, 10, 0, n)))
    kinds = sorted(s.kind for s, _ in found)
    assert kinds == (["cone", "plane"] if n > 10 else ["plane"])


def test_turrets_on_a_block_have_flat_tops():
    m = m3.Manifold.cube([60, 60, 20], True)
    for x in (-20, 20):
        for y in (-20, 20):
            m += m3.Manifold.cylinder(30, 8, 8, 12).translate([x, y, 0])
    found, _ = _found(*_mesh(m))
    tops = [s for s, t in found if s.kind == "plane" and abs(s.origin[2] - 30) < 1e-6]
    assert len(tops) == 4 and not [s for s, _ in found if s.kind in ("sphere", "torus")]


@pytest.mark.parametrize("cut", [1, 6])
@pytest.mark.parametrize("height", [0.3, 14])
def test_round_walls_are_found_however_they_are_cut(cut, height):
    """The mesh has to bend as the wall does: also a wall far lower than one of its sides is wide, and one of many rows."""
    P = [(16, height * k / cut) for k in range(cut + 1)]
    found, _ = _found(*_rings(P, 24))
    assert [s.r for s, _ in found if s.kind == "cylinder"] == [pytest.approx(16, abs=1e-4)]


def test_a_wall_cut_by_a_mesh_program_is_still_round():
    """A sculpted knob on the wall of a round base of 96 sides: where it cuts the wall, the new corners lie on the wall's flat
    sides, up to 0.009 inside the round."""
    V, F = _ball(4)
    found, _ = _found(*_mesh(_solid(V * 0.4 + [16, 0, 7], F) + m3.Manifold.cylinder(14, 16, 16, 96)), tol=0.1)
    assert [s.r for s, _ in found if s.kind == "cylinder"] == [pytest.approx(16, abs=0.01)]
    assert sum(s.kind == "plane" for s, _ in found) == 2


def test_the_search_stops_once_too_many_areas_are_left(monkeypatch):
    """A skin so rough that most of its edges are sharp: each area left needs a cell, so there is no use in asking on."""
    rng = np.random.default_rng(2)
    n = 40
    P = [(24, 90 * k / n) for k in range(n + 1)]
    V, F = _rings(P, n)
    V[n:-2 - n, :2] *= 1 + 0.15 * rng.normal(0, 1, (len(V) - 2 - 2 * n, 1))
    asked = []
    whole = quicksweep._whole
    monkeypatch.setattr(quicksweep, "_whole", lambda *a: asked.append(1) or whole(*a))
    s = meshio.Shell(V.astype(np.float32).astype(float), F)
    found, rest = quicksweep.find(s.V, s.F, s.topo, 0.03, 10)
    assert (len(rest) == 11 or not found) and len(asked) < 25
    assert len(quicksweep.find(s.V, s.F, s.topo, 0.03)[1]) > 40


def test_a_ball_of_quads_with_its_poles_is_a_ball():
    P = [(30 * math.sin(math.pi * i / 14), 30 - 30 * math.cos(math.pi * i / 14)) for i in range(1, 14)]
    V, F = _rings(P, 24)
    V[-2], V[-1] = (0, 0, 0), (0, 0, 60)
    found, rest = _found(V, F)
    assert [s.kind for s, _ in found] == ["sphere"] and not rest


def test_the_figure_comes_out_as_one_sound_solid():
    from OCP.BRep import BRep_Builder
    from OCP.BRepCheck import BRepCheck_Analyzer
    from mmm.brep import make_solid
    V, F = _figure()
    s = meshio.Shell(V, F)
    sh = quicksweep.swept_shell(s, 0.03, 0.9)
    so = make_solid(BRep_Builder(), [sh])
    assert BRepCheck_Analyzer(so).IsValid()
    assert abs(stepio.volume(so)) == pytest.approx(s.volume, rel=0.01)
    assert stepio.shape_stats(so)["faces"] < 40


def test_a_sculpture_without_plain_surfaces_is_smooths_own(monkeypatch):
    """Nothing found: the net is asked for with the very same arguments, on or off; and only where the caller lets it."""
    asked = []
    monkeypatch.setattr(smooth, "smooth_shell", lambda shell, tol, budget, report=NULL, ask_calm=True: asked.append((len(shell.F), tol, budget, ask_calm)) or (_ for _ in ()).throw(smooth.SmoothError("no")))
    monkeypatch.setattr(cad, "build_freeform_shell", lambda shell, tol, report=NULL: "cells")
    monkeypatch.setattr("mmm.brep.make_solid_checked", lambda B, built, report=None: built)
    from mmm.pipeline import Options
    body = [meshio.Shell(*_ball(3))]
    got = []
    for on, swept in ((False, []), (True, []), (True, None)):
        monkeypatch.setattr(quicksweep, "ON", on)
        got.append((smooth.convert_body_smooth(None, body, 0.03, Options(), swept=swept), swept))
    assert [g for g, _ in got] == [["cells"]] * 3 and not got[1][1]
    assert len(set(asked)) == 1 and len(asked) == 3
    monkeypatch.setattr(quicksweep, "swept_shell", lambda *a: pytest.fail("not asked for"))
    smooth.convert_body_smooth(None, body, 0.03, Options())


def test_too_many_cells_are_left_to_the_net(monkeypatch):
    """The number of cells decides, not a clock; and the log says so."""
    V, F = _figure()
    said = []

    class Says:
        def log(self, text, *a):
            said.append(text)

        def __getattr__(self, name):
            return lambda *a, **k: None
    monkeypatch.setattr(quicksweep, "MOST_CELLS", 2)
    monkeypatch.setattr(quicksweep, "CELLS_PER_1000", 0.0)
    monkeypatch.setattr(cad, "build_cad_shell", lambda *a, **k: pytest.fail("not built"))
    from mmm import freeform
    fits, fit = [], freeform.fit_cell
    monkeypatch.setattr(freeform, "fit_cell", lambda *a, **k: fits.append(1) or fit(*a, **k))
    assert quicksweep.swept_shell(meshio.Shell(V, F), 0.03, 0.9, Says()) is None
    assert "too long" in said[-2] and "its flats too" in said[-1] and len(fits) <= 3
    monkeypatch.setattr(quicksweep, "MOST_CELLS", 80)
    assert quicksweep.swept_shell(meshio.Shell(V, F), 0.03, 0.9, Says(), 5) is None
    assert "no more than 5 faces" in said[-2]


def test_the_borders_lose_their_teeth():
    """Two cells on a flat grid, parted in teeth: straightened they are parted by a shorter line, and no triangle is lost."""
    n = 12
    V = np.array([(x, y, 0.0) for x in range(n + 1) for y in range(n + 1)])
    at = lambda x, y: x * (n + 1) + y       # noqa: E731
    F = np.array([t for x in range(n) for y in range(n) for t in ((at(x, y), at(x + 1, y), at(x + 1, y + 1)), (at(x, y), at(x + 1, y + 1), at(x, y + 1)))])
    topo = meshio.EdgeTopology(V, F)

    class Seg:
        pass
    seg = Seg()
    seg.V, seg.F = V, F
    twin = topo.twin.reshape(len(F), 3)
    seg.nb = np.where(twin >= 0, twin // 3, -1)
    lab = (V[F].mean(axis=1)[:, 0] + (np.arange(len(F)) % 4 == 0) > n / 2).astype(int)

    def border(cells):
        lab = np.empty(len(F), int)
        for i, c in enumerate(cells):
            lab[c] = i
        p = V[F]
        length = np.linalg.norm(p - np.roll(p, -1, axis=1), axis=2)
        return length[(seg.nb >= 0) & (lab[np.maximum(seg.nb, 0)] != lab[:, None])].sum() / 2
    before = [np.flatnonzero(lab == i) for i in (0, 1)]
    after = quicksweep._straightened(seg, before)
    assert np.array_equal(np.sort(np.concatenate(after)), np.arange(len(F)))
    assert border(after) < 0.7 * border(before)
