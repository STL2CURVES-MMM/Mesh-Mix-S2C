"""DESIGN_PROVED_PATCH (features._proves_itself, 2026-12-28): a whole smooth area of the mesh whose own corners state its
surface is not refused for its small turn. ABC 00006562: a ring round the part's axis, cut into tiles of 7 degrees by grooves; the search found the designer's
ring on every facet of a tile and let it go. The shapes are made here, with known answers; those that must be refused are the critic's."""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from mms2c import blends, features as F  # noqa: E402

RING, TUBE = 27.43, 18.87       # the designer's ring round the x axis: the tube's circle, the tube
AXIS = (np.zeros(3), np.array([1.0, 0.0, 0.0]), 60.0)
SIDE = 6                        # columns of corners beyond each side of the tile


def _tile(rows=18, across=8, half=3.0, turn=7.0, slant=0.0, sides="crease", outer=None, off=None, seed=0):
    """One tile of the ring as a mesh: x from -half to half in so many rows, `turn` degrees wide. Its sides are the walls of grooves (a crease of 70
    degrees), or go on smoothly in a round of 0.8 that rolls inwards. slant: how much wider one end is than the other, so that the sides leave the ring's
    own lines. outer: the tile lies on the outside of a ring of that size instead. off(x, s): moves the tile's corners along the radius. float32, as a file has it, each square cut in two either way. (mesh, the tile's facets)"""
    rng = np.random.default_rng(seed)
    x = np.linspace(-half, half, rows + 1)
    rho = RING - np.sqrt(TUBE ** 2 - x ** 2) if outer is None else outer + np.sqrt(TUBE ** 2 - x ** 2)
    k = np.arange(1, SIDE + 1)
    V = []
    for i in range(rows + 1):
        w = np.radians(turn) / 2 * (1 + slant * x[i] / half)
        s = np.linspace(-w, w, across + 1)
        r = rho[i] + (off(x[i], s) if off else 0.0)
        row = np.c_[r * np.cos(s), r * np.sin(s)]
        for side in (-1, 1):
            n, t = np.array([np.cos(w), side * np.sin(w)]), np.array([-np.sin(w), side * np.cos(w)])
            edge = row[0 if side < 0 else -1]
            if sides == "smooth" or sides == "one smooth" and side > 0:
                q = np.radians(70.0) * k / SIDE
                more = edge - 0.8 * n + 0.8 * (np.cos(q)[:, None] * n + np.sin(q)[:, None] * t)
            else:
                q = np.radians(70.0)
                more = edge + 0.2 * k[:, None] * (np.cos(q) * t - np.sin(q) * n)
            row = np.r_[more[::-1], row] if side < 0 else np.r_[row, more]
        V.append(np.c_[np.full(len(row), x[i]), row])
    n = len(V[0])
    V = np.concatenate(V).astype(np.float32).astype(float)
    T = []
    for i in range(rows):
        for j in range(n - 1):
            a, b, c, d = i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j
            T += [(a, b, c), (a, c, d)] if rng.integers(2) else [(a, b, d), (b, c, d)]
    T = np.array(T)
    N = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    flip = (N * (V[T].mean(1) * [0, 1, 1])).sum(1) < 0
    T[flip] = T[flip][:, ::-1]
    mesh = F.Mesh(V, T)
    j = lambda f: [int(v) % n for v in T[mesh.ftris[f]].ravel()]
    return mesh, np.array([f for f in range(len(mesh.farea)) if min(j(f)) >= SIDE and max(j(f)) <= SIDE + across])


def _search(monkeypatch, on, **shape):
    """What the search round the x axis makes of the tile's smooth area: (its rings, the tile's facets)"""
    monkeypatch.setattr(F, "PROVED_PATCH", on)
    monkeypatch.setattr(F, "_mesh_tol", F.TOL)
    mesh, tile = _tile(**shape)
    regions = [F.Region(mesh, g) for g in mesh.smooth_regions()]
    return [g for g in F._axis_pass(mesh, regions, [AXIS]) if g.model.kind == "torus"], tile


SHAPES = [dict(), dict(slant=0.2)]          # (its sides on the ring's own lines, and off them)


@pytest.mark.parametrize("shape", SHAPES)
def test_without_the_rule_the_ring_is_found_and_let_go(monkeypatch, shape):
    got, _ = _search(monkeypatch, False, **shape)
    assert got == []


@pytest.mark.parametrize("shape", SHAPES)
def test_a_tile_of_a_ring_is_the_designers_ring(monkeypatch, shape):
    (ring,), tile = _search(monkeypatch, True, **shape)
    assert np.allclose([ring.model.circle[0], ring.model.circle[2]], [RING, TUBE], atol=1e-4) and abs(ring.model.circle[1]) < 1e-4
    assert set(tile) == set(ring.facets)


@pytest.mark.parametrize("shape", SHAPES)
def test_a_tile_that_goes_on_smoothly_is_refused_as_before(monkeypatch, shape):
    got, _ = _search(monkeypatch, True, sides="smooth", **shape)
    assert got == []


def _asked(mesh, facets, model):
    e, c = F._edge_counts(mesh.tris[np.concatenate([mesh.ftris[f] for f in facets])], len(mesh.pts))
    return bool(F._proves_itself(mesh, model, facets, e[c == 1]))


def _ring(r=TUBE, ring=RING):
    return F.Revolved(np.zeros(3), np.array([1.0, 0.0, 0.0]), circle=(ring, 0.0, r))


@pytest.mark.parametrize("what,shape,proves", [
    ("the tile", {}, True),
    ("corners a thousandth off", dict(off=lambda x, s: 0.001 * np.sin(9 * x + 40 * s)), False),
    ("two rows: a ball holds them as well", dict(rows=2), False),
    ("too short to state the tube", dict(half=0.06), False),
    ("too narrow to state the ring", dict(turn=0.3), False),
    ("a round beside it that it meets smoothly", dict(sides="smooth"), False),
    ("one side of four without a crease", dict(sides="one smooth"), False),
])
def test_what_proves_a_patch(what, shape, proves):
    mesh, tile = _tile(**shape)
    assert _asked(mesh, tile, _ring()) is proves, what


def test_a_leftover_proves_nothing():
    """The critic's: beside a patch already taken, what is left of a free surface holds its corners on a ring of its own. So would any part of this tile."""
    mesh, tile = _tile()
    left = np.array([f for f in tile if mesh.pts[mesh.fverts[f]][:, 0].max() < 1.5])
    assert len(left) > 100 and not _asked(mesh, left, _ring())


def test_a_face_that_curls_at_its_edge_proves_nothing(monkeypatch):
    """The critic's second way in: inside, every corner holds; the last row lifts, well within the mesh's tolerance."""
    mesh, tile = _tile()
    monkeypatch.setattr(F, "_mesh_tol", F.TOL)
    lim = F._net_precision(mesh).limit_j()
    assert F.TOL > 10 * lim
    ends = np.array([v for v in range(len(mesh.pts)) if abs(mesh.pts[v][0]) > 2.99])
    away = mesh.pts[ends] * [0, 1, 1]
    away /= np.linalg.norm(away, axis=1)[:, None]
    keep = mesh.pts[ends].copy()
    mesh.pts[ends] = keep + 1.4 * lim * away
    assert _asked(mesh, tile, _ring())
    mesh.pts[ends] = keep + 3.0 * lim * away
    assert not _asked(mesh, tile, _ring())


def test_a_free_face_that_is_a_ring_over_a_short_stretch_is_let_go(monkeypatch):
    """The tile's tube bends a little more towards its ends (a third-order term, 0.004 at the ends): in its middle the ring holds every corner at the
    file's precision, over the whole tile no ring does."""
    soft = lambda x, s: 0.004 * (x / 3.0) ** 3 * np.ones_like(s)
    mesh, tile = _tile(rows=40, off=soft)
    middle = np.array([f for f in tile if np.abs(mesh.pts[mesh.fverts[f]][:, 0]).max() < 0.5])
    assert np.abs(_ring().signed(mesh.pts[np.unique(np.concatenate([mesh.fverts[f] for f in middle]))])).max() < 3e-5
    assert not _asked(mesh, middle, _ring())
    got, _ = _search(monkeypatch, True, rows=40, off=soft)
    assert got == []


def test_no_room_no_proof(monkeypatch):
    mesh, tile = _tile()
    lim = F._net_precision(mesh).limit_j()
    monkeypatch.setattr(F, "_mesh_tol", 5 * lim)
    assert _asked(mesh, tile, _ring())
    monkeypatch.setattr(F, "_mesh_tol", 3 * lim)
    assert not _asked(mesh, tile, _ring())


def test_another_ring_through_the_same_tile_proves_nothing():
    """25.72/6.86 is what one such tile of ABC 00006562 was saved as: near it, not on it."""
    mesh, tile = _tile()
    assert not _asked(mesh, tile, _ring(r=TUBE + 0.05, ring=RING + 0.05))


@pytest.mark.parametrize("ring,proves", [(20.0, True), (8.56, False)])
def test_a_ring_that_crosses_its_own_axis_proves_nothing(ring, proves):
    """Tiles on the outside of a tube of 18.87 whose middle runs 20 or 8.56 from the axis: every corner of both on it, but no stage after the search can
    keep the second."""
    mesh, tile = _tile(outer=ring)
    assert float(np.abs(_ring(ring=ring).signed(mesh.pts[np.unique(np.concatenate([mesh.fverts[f] for f in tile]))])).max()) < 1e-5
    assert _asked(mesh, tile, _ring(ring=ring)) is proves


@pytest.mark.parametrize("on", [False, True])
def test_a_proved_tile_is_no_scrap(monkeypatch, on):
    """The step after the search took each tile for a stand-in of a freeform area, by its turn (18 degrees) and size."""
    mesh, tile = _tile()
    monkeypatch.setattr(F, "_mesh_tol", F.TOL)
    monkeypatch.setattr(F, "PROVED_PATCH", True)
    patch = F._feature(mesh, _ring(), tile, True)
    monkeypatch.setattr(F, "PROVED_PATCH", on)
    assert blends._scrap(mesh, patch, any_count=True) is (not on)


def test_off_by_default():
    assert os.environ.get("DESIGN_PROVED_PATCH") == "1" or not F.PROVED_PATCH
