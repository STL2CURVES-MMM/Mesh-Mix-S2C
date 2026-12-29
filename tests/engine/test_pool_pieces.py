"""Neighbouring pieces that are one surface join it (2026-11-05, mmm/cad.py Segmenter._pool_pieces, from run()). A smooth area
the fits broke into tiles (allen's grip: two drawn B-spline faces became about 80 planes, cylinders and tori; knob's 8 drawn
blends 28 tori and 11 planes) met itself along borders at 0.1-15 degrees with no exact curve, and every corner on them read back
loose. The shapes are made here: a quarter of a cylinder with a drawn flat tangent to it, its curved vertices jittered as a
mesh's are, and a smooth hump no simple surface holds."""
import numpy as np

import mms2c  # noqa: F401  (pins OpenBLAS before numpy is used)
from mmm import cad, meshio
from mmm.fitting import Cylinder, Plane
from mmm.report import NULL

TOL = 0.02
R = 10.0


def _grid_idx(idx):
    """Triangles over a grid of vertex indices, oriented one way."""
    a, b, c, d = idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]
    return np.vstack([np.c_[a.ravel(), b.ravel(), c.ravel()], np.c_[a.ravel(), c.ravel(), d.ravel()]])


def _shape(seed=1, jitter=0.001, flat_w=10.0):
    """A quarter cylinder (axis z, radius R, 0 to 90 degrees, 20 tall) in 24 x 8 steps, and the flat tangent to it along
    its 90-degree edge, 10 wide. The cylinder's vertices moved along its normal by up to `jitter`, like a mesh's rounding;
    the flat's lie on it exactly, as a drawn face's do. Returns V, F, the cylinder triangles' column (0-23), how many
    cylinder triangles."""
    rng = np.random.default_rng(seed)
    th = np.linspace(0, np.pi / 2, 25)
    z = np.linspace(0, 20, 9)
    T, Z = np.meshgrid(th, z, indexing="ij")
    cyl = np.stack([R * np.cos(T), R * np.sin(T), Z], axis=-1).reshape(-1, 3)
    n_cv = len(cyl)
    x = np.linspace(0, -flat_w, 9)
    X, Z2 = np.meshgrid(x, z, indexing="ij")
    flat = np.stack([X, np.full_like(X, R), Z2], axis=-1)[1:].reshape(-1, 3)   # (its first row is the cylinder's last)
    V = np.vstack([cyl, flat])
    idx_cyl = np.arange(n_cv).reshape(25, 9)
    idx_flat = np.vstack([idx_cyl[-1][None], n_cv + np.arange(8 * 9).reshape(8, 9)])
    Fc, Ff = _grid_idx(idx_cyl), _grid_idx(idx_flat)
    F = np.vstack([Fc, Ff])
    nrm = np.c_[np.cos(T).ravel(), np.sin(T).ravel(), np.zeros(T.size)]
    amount = rng.uniform(-jitter, jitter, n_cv)
    amount[-9:] = 0.0                                   # (the row shared with the flat stays on it)
    V[:n_cv] += nrm * amount[:, None]
    col = np.repeat(np.arange(24), 8)
    col = np.r_[col, col]
    return V, F, col, len(Fc)


def _hump(seed=4, jitter=0.0005):
    """A smooth hump z = 0.4 cos(pi x / 20) cos(pi y / 20) over a 20 x 20 square in 24 x 24 steps, with its
    vertices jittered a little: no plane, cylinder or sphere holds it within TOL, a bicubic does. Returns V, F and
    the triangles' column (0-23)."""
    rng = np.random.default_rng(seed)
    x = np.linspace(-10, 10, 25)
    X, Y = np.meshgrid(x, x, indexing="ij")
    Z = 0.4 * np.cos(np.pi * X / 20) * np.cos(np.pi * Y / 20)
    V = np.stack([X, Y, Z], axis=-1).reshape(-1, 3)
    V[:, 2] += rng.uniform(-jitter, jitter, len(V))
    F = _grid_idx(np.arange(len(V)).reshape(25, 25))
    col = np.repeat(np.arange(24), 24)
    return V, F, np.r_[col, col]


def _segmenter(V, F):
    sh = meshio.Shell(V, F)
    return cad.Segmenter(sh.V, sh.F, sh.topo, TOL, NULL)


def _set(seg, groups, prims=None):
    """The regions: each group of triangles with its surface, or with the plane fitted to it."""
    labels = np.zeros(len(seg.F), dtype=np.int64)
    regions = []
    for r, g in enumerate(groups):
        g = np.asarray(g, dtype=np.int64)
        labels[g] = r
        if prims is not None and prims[r] is not None:
            prim = prims[r]
        else:
            P, N, ok, W = seg.region_points(g, True)
            prim = Plane.fit(P, (seg.fn[g] * seg.fa[g, None]), W=W)
        regions.append(cad.Region(prim, g, seg.sense_of(prim, g)))
    seg.regions, seg.label = regions, labels
    return seg


def test_two_pieces_of_one_cylinder_join_it_and_the_drawn_tangent_flat_stays_apart():
    V, F, col, n_cyl = _shape()
    seg = _segmenter(V, F)
    cyl = np.arange(n_cyl)
    a, b = cyl[col < 12], cyl[col >= 12]
    flat = np.arange(n_cyl, len(F))
    # (each half fitted a little off, as tiles are: radii 10.004 and 9.997, axes 0.003 apart)
    prims = [Cylinder([0.0, 0.003, 0.0], [0, 0, 1], R + 0.004), Cylinder([0.002, 0.0, 0.0], [0, 0, 1], R - 0.003),
             Plane([0, R, 0], [0, 1, 0])]
    _set(seg, [a, b, flat], prims)
    seg._pool_pieces()
    assert sorted(r.kind for r in seg.regions) == ["cylinder", "plane"]
    c = next(r for r in seg.regions if r.kind == "cylinder")
    assert len(c.faces) == n_cyl and abs(c.prim.r - R) < 0.003
    assert seg.pooled == 1


def test_a_drawn_flat_is_never_refitted_but_a_piece_on_it_joins_it():
    """The first flat piece's vertices lie exactly on its plane: it is fixed. The second, fitted a hair off and jittered,
    joins it, and the first's own surface is kept as it was."""
    V, F, col, n_cyl = _shape(jitter=0.0)
    rng = np.random.default_rng(3)
    flat = np.arange(n_cyl, len(F))
    fa, fb = flat[: len(flat) // 2], flat[len(flat) // 2:]
    own = np.setdiff1d(np.unique(F[fb].ravel()), np.unique(F[fa].ravel()))
    V[own, 1] += rng.uniform(-0.004, 0.004, len(own))
    seg = _segmenter(V, F)
    exact = Plane([0, R, 0], [0, 1, 0])
    prims = [Cylinder([0, 0, 0], [0, 0, 1], R), exact, Plane([0, R + 0.002, 0], [0.0005, 1, 0])]
    _set(seg, [np.arange(n_cyl), fa, fb], prims)
    seg._pool_pieces()
    assert len(seg.regions) == 2
    p = next(r for r in seg.regions if r.kind == "plane")
    assert p.prim is exact and len(p.faces) == len(flat)


def test_four_tiles_of_a_cylinder_join_as_one_cluster():
    V, F, col, n_cyl = _shape(seed=2)
    seg = _segmenter(V, F)
    cyl = np.arange(n_cyl)
    tiles = [cyl[(col >= 6 * k) & (col < 6 * (k + 1))] for k in range(4)]
    prims = [Cylinder([0.002 * k, -0.001 * k, 0.0], [0, 0, 1], R + 0.002 * (k - 1.5)) for k in range(4)]
    prims.append(Plane([0, R, 0], [0, 1, 0]))
    _set(seg, tiles + [np.arange(n_cyl, len(F))], prims)
    seg._pool_pieces()
    assert sorted(r.kind for r in seg.regions) == ["cylinder", "plane"]
    assert seg.pooled == 3


def test_a_failed_pair_is_remembered():
    V, F, col, n_cyl = _shape()
    seg = _segmenter(V, F)
    flat = np.arange(n_cyl, len(F))
    prims = [Cylinder([0, 0.003, 0], [0, 0, 1], R + 0.004), Plane([0, R, 0], [0, 1, 0])]
    _set(seg, [np.arange(n_cyl), flat], prims)
    seg._pool_pieces()
    # (remembered twice: as a pair for one surface, and as a cluster for a cell)
    assert len(seg.regions) == 2 and len(seg._pool_failed) == 2
    calls = []
    orig = seg._robust_fit
    seg._robust_fit = lambda *a, **k: calls.append(1) or orig(*a, **k)
    seg._pool_pieces()
    assert calls == []


def test_tiles_of_a_smooth_hump_become_one_freeform_cell():
    """Four plane tiles of the hump, each flat within the tolerance on its own, hold no simple surface together: they
    become one B-spline cell (POOL_FREEFORM), fewer faces that follow the mesh."""
    V, F, col = _hump()
    seg = _segmenter(V, F)
    tiles = [np.nonzero((col >= 6 * k) & (col < 6 * (k + 1)))[0] for k in range(4)]
    _set(seg, tiles)
    assert all(r.kind == "plane" for r in seg.regions)
    n = seg._pool_pieces()
    assert n == 3 and len(seg.regions) == 1
    assert seg.regions[0].kind == "freeform" and seg.regions[0].prim.dev <= max(TOL, seg.deflection)


def test_two_flats_meeting_at_a_crease_are_not_one_cell():
    """Two jittered flats meeting at 10 degrees: their own facets bend by a fraction of a degree, the border by 10, so
    it is a drawn crease (POOL_CREASE), and they stay two faces."""
    rng = np.random.default_rng(5)
    x = np.linspace(0, 10, 11)
    X, Y = np.meshgrid(x, x, indexing="ij")
    Z = np.where(X <= 5, 0.0, (X - 5) * np.tan(np.radians(10)))
    V = np.stack([X, Y, Z], axis=-1).reshape(-1, 3)
    V[:, 2] += rng.uniform(-0.003, 0.003, len(V))
    F = _grid_idx(np.arange(len(V)).reshape(11, 11))
    col = np.r_[np.repeat(np.arange(10), 10), np.repeat(np.arange(10), 10)]
    seg = _segmenter(V, F)
    _set(seg, [np.nonzero(col < 5)[0], np.nonzero(col >= 5)[0]])
    assert seg._pool_pieces() == 0 and len(seg.regions) == 2


def test_cylinder_tiles_of_a_draft_cone_join_as_the_cone():
    """A 1-degree draft, a quarter turn and 20 tall, fitted as two cylinder tiles (the fits a draft gets): no cylinder
    holds both, and a cone, which a cylinder generalises to, does. The exact answer a designer drew."""
    from mmm.fitting import Cone

    rng = np.random.default_rng(7)
    th = np.linspace(0, np.pi / 2, 25)
    z = np.linspace(0, 20, 9)
    T, Z = np.meshgrid(th, z, indexing="ij")
    rad = R + Z * np.tan(np.radians(1.0))
    V = np.stack([rad * np.cos(T), rad * np.sin(T), Z], axis=-1).reshape(-1, 3)
    V += np.c_[np.cos(T).ravel(), np.sin(T).ravel(), np.zeros(T.size)] * rng.uniform(-0.001, 0.001, (len(V), 1))
    F = _grid_idx(np.arange(len(V)).reshape(25, 9))
    col = np.r_[np.repeat(np.arange(24), 8), np.repeat(np.arange(24), 8)]
    seg = _segmenter(V, F)
    a, b = np.nonzero(col < 12)[0], np.nonzero(col >= 12)[0]
    _set(seg, [a, b], [Cylinder([0.01, 0, 0], [0, 0, 1], R + 0.17), Cylinder([0, 0.01, 0], [0, 0, 1], R + 0.18)])
    seg._pool_pieces()
    assert len(seg.regions) == 1 and seg.regions[0].kind == "cone"
    assert abs(np.degrees(seg.regions[0].prim.alpha) - 1.0) < 0.1


def test_a_pooled_surface_goes_back_to_its_pieces_when_its_face_fails():
    """The build rounds give a pooled surface whose face didn't build back to the pieces it was made of (_unpool), the
    labels following, and renumber the other failed regions past the ones removed."""
    V, F, col, n_cyl = _shape()
    seg = _segmenter(V, F)
    cyl = np.arange(n_cyl)
    a, b = cyl[col < 12], cyl[col >= 12]
    flat = np.arange(n_cyl, len(F))
    _set(seg, [a, b, flat], [Cylinder([0.0, 0.003, 0.0], [0, 0, 1], R + 0.004), Cylinder([0.002, 0.0, 0.0], [0, 0, 1], R - 0.003),
                            Plane([0, R, 0], [0, 1, 0])])
    seg._pool_pieces()
    pooled = next(i for i, r in enumerate(seg.regions) if r.kind == "cylinder")
    assert seg.regions[pooled].pooled and cad._parts_cover(seg.regions[pooled])
    seg._rebuild_regions()                                  # (the rebuild after pooling keeps what it was made of)
    pooled = next(i for i, r in enumerate(seg.regions) if r.kind == "cylinder")
    assert seg.regions[pooled].pooled and cad._parts_cover(seg.regions[pooled])
    labels, regions = cad._unpool(seg.label, seg.regions, {pooled})
    assert len(regions) == 3 and sorted(len(r.faces) for r in regions) == sorted([len(a), len(b), len(flat)])
    for i, r in enumerate(regions):
        assert (labels[r.faces] == i).all()
    assert (labels >= 0).all()
    assert cad._renumbered({0, 2, 5}, {1}) == {0, 1, 4} and cad._renumbered({1, 3}, {1, 2}) == {1}


def test_a_drawn_cylinder_with_a_ring_of_its_neighbour_at_the_border_stays_out_of_the_cells():
    """A small piece of the drawn cylinder (its last six columns) holds the flat's first column too, one triangle wide:
    its outer vertices, a seventh of the piece's, stand 0.007 mm off the cylinder (within the tolerance, as MMM's
    growth takes them, and seven times the exactness), all on the piece's border. By
    all its vertices it reads as a tile; by its interior ones it is the drawn cylinder, so the jittered flat beside it
    (a tile) can't take it into a cell, and the rest of the cylinder, exact, joins it as one cylinder."""
    V, F, col, n_cyl = _shape(jitter=0.0, flat_w=3.0)
    rng = np.random.default_rng(9)
    flat = np.arange(n_cyl, len(F))
    fcol = np.r_[np.repeat(np.arange(8), 8), np.repeat(np.arange(8), 8)]       # (the flat's columns, 0 at the cylinder)
    ring, rest = flat[fcol == 0], flat[fcol >= 1]
    own = np.setdiff1d(np.unique(F[rest].ravel()), np.unique(F[ring].ravel()))
    V[own, 1] += rng.uniform(-0.004, 0.004, len(own))                           # (the rest of the flat jittered: a tile)
    seg = _segmenter(V, F)
    cyl = np.arange(n_cyl)
    piece, other = np.r_[cyl[col >= 18], ring], cyl[col < 18]
    _set(seg, [piece, other, rest], [Cylinder([0, 0, 0], [0, 0, 1], R), Cylinder([0, 0, 0], [0, 0, 1], R),
                                     Plane([0, R + 0.002, 0], [0.0005, 1, 0])])
    vid = np.unique(F[piece])
    assert np.percentile(seg.regions[0].prim.distance(V[vid]), 90) > 0.004     # (by all its vertices it would be a tile)
    seg._pool_pieces()
    assert sorted(r.kind for r in seg.regions) == ["cylinder", "plane"]
    c = next(r for r in seg.regions if r.kind == "cylinder")
    assert len(c.faces) == len(piece) + len(other) and abs(c.prim.r - R) < 1e-6


def test_a_piece_holding_a_drawn_flat_is_never_a_cell():
    """A plane piece made of half the drawn flat (exact facets) and two columns of the cylinder, fitted as one tilted
    plane, beside cylinder tiles: the drawn flat inside it protects it, and no cylinder can hold the flat exactly."""
    V, F, col, n_cyl = _shape(jitter=0.0)
    seg = _segmenter(V, F)
    fine = min(seg.tol * 0.05, 2e-6 * seg.ext)
    seg.sf_lab = cad.planar_regions(seg.V, seg.F, seg.topo, seg.fn, seg.fa, max(fine, 1e-9))[0]
    flat = np.arange(n_cyl, len(F))
    fcol = np.r_[np.repeat(np.arange(8), 8), np.repeat(np.arange(8), 8)]
    cyl = np.arange(n_cyl)
    mixed = np.r_[flat[fcol < 4], cyl[col >= 22]]
    tiles = [cyl[(col >= 6 * k) & (col < 6 * (k + 1)) & (col < 22)] for k in range(4)]
    prims = [Cylinder([0.002 * k, -0.001 * k, 0.0], [0, 0, 1], R + 0.002 * (k - 1.5)) for k in range(4)]
    _set(seg, tiles + [mixed, flat[fcol >= 4]], prims + [None, None])
    seg._pool_pieces()
    kinds = sorted(r.kind for r in seg.regions)
    assert "freeform" not in kinds
    m = next(r for r in seg.regions if r.kind == "plane" and len(r.faces) == len(mixed))
    assert sorted(m.faces.tolist()) == sorted(mixed.tolist())


def _gentle(seed=5, jitter=0.002, amp=0.4):
    """A ridge z = amp cos(pi x / 20) over a 20 x 20 square in 24 x 24 steps, its vertices jittered as a mesh's are: a
    two-column tile of it lies on its own plane within the mesh's scatter (exact by the pool's rule, which allows
    POOL_NOISE times that), while no plane holds the whole (0.4 against TOL 0.02) and a B-spline cell holds every tile
    as closely as its own plane did. Returns V, F and the triangles' column (0-23)."""
    rng = np.random.default_rng(seed)
    x = np.linspace(-10, 10, 25)
    X, Y = np.meshgrid(x, x, indexing="ij")
    Z = amp * np.cos(np.pi * X / 20)
    V = np.stack([X, Y, Z], axis=-1).reshape(-1, 3)
    V[:, 2] += rng.uniform(-jitter, jitter, len(V))
    F = _grid_idx(np.arange(len(V)).reshape(25, 25))
    col = np.repeat(np.arange(24), 24)
    return V, F, np.r_[col, col]


def test_exact_tiles_a_cell_holds_join_it():
    """Twelve two-column tiles of the ridge, each exact (the exactness that kept test part 41's 183 blend tiles out of
    cells, and on an earlier version would have kept these out): the cell holds them as closely as their own planes did, so they
    join it (2026-11-06)."""
    V, F, col = _gentle()
    seg = _segmenter(V, F)
    tiles = [np.nonzero((col >= 2 * k) & (col < 2 * (k + 1)))[0] for k in range(12)]
    _set(seg, tiles)
    exact_at = max(cad.POOL_EXACT, cad.POOL_NOISE * float(getattr(seg, "noise", 0.0)))
    for r in seg.regions:
        fc = np.asarray(r.faces, dtype=np.int64)
        assert cad._lies_on(r.prim, seg.V[cad._held_vertices(seg, fc, None)], exact_at)
    n = seg._pool_pieces()
    assert n == 11 and len(seg.regions) == 1 and seg.regions[0].kind == "freeform"
    assert seg.pool_stats["cells joined"] == 1 and seg.pool_stats["members left out"] == 0


def test_a_member_a_cell_does_not_hold_stays_out(monkeypatch):
    """The same tiles, with the cells made to miss one tile's vertices by a hundredth (as a cell did 17 of 66 tiles on
    test part 41 and test part 25): that tile leaves the cluster and keeps its plane, the others join the cells."""
    V, F, col = _gentle()
    seg = _segmenter(V, F)
    tiles = [np.nonzero((col >= 2 * k) & (col < 2 * (k + 1)))[0] for k in range(12)]
    _set(seg, tiles)
    odd = tiles[5]
    odd_x = (V[F[odd]][:, :, 0].min(), V[F[odd]][:, :, 0].max())
    real = cad.fit_freeform_cells

    def missing(seg_, faces, *a, **k):
        cells = real(seg_, faces, *a, **k)
        for c in cells:
            dist = c.prim.distance

            def far(P, dist=dist):
                P = np.asarray(P)
                d = np.asarray(dist(P), dtype=float)
                inside = (P[:, 0] > odd_x[0] + 1e-9) & (P[:, 0] < odd_x[1] - 1e-9)
                return np.where(inside, d + 0.01, d)

            c.prim.distance = far
        return cells

    monkeypatch.setattr(cad, "fit_freeform_cells", missing)
    seg._pool_pieces()
    kept = [r for r in seg.regions if r.kind == "plane"]
    # (the odd tile, or the pair the first stage made of it and a neighbour, keeps its plane; the rest are cells)
    assert len(kept) == 1 and set(odd.tolist()) <= set(kept[0].faces.tolist())
    assert all(r.kind == "freeform" for r in seg.regions if r is not kept[0]) and len(seg.regions) <= 3
    assert seg.pool_stats["members left out"] == 1


def test_a_sliver_of_a_neighbours_drawn_flat_protects_nothing():
    """A plane piece of two cylinder columns with eight triangles of the drawn flat at its border (a sixteenth of the
    flat): that is the flat's neighbour's ring, not a drawn flat inside the piece, so its exactness is judged on its own
    interior vertices, and the flat is the piece that holds the rest (2026-11-06: designed_flats' verdict, most of the
    flat in the piece, no floor in triangles)."""
    V, F, col, n_cyl = _shape(jitter=0.0)
    seg = _segmenter(V, F)
    fine = min(seg.tol * 0.05, 2e-6 * seg.ext)
    seg.sf_lab = cad.planar_regions(seg.V, seg.F, seg.topo, seg.fn, seg.fa, max(fine, 1e-9))[0]
    flat = np.arange(n_cyl, len(F))
    fcol = np.r_[np.repeat(np.arange(8), 8), np.repeat(np.arange(8), 8)]
    sliver = flat[fcol < 1][:8]
    n_groups = int(seg.sf_lab.max()) + 1
    from mmm.fidelity import designed_flats
    drawn = (seg.sf_lab, designed_flats(seg.V, seg.F, seg.fn, seg.fa, seg.sf_lab, n_groups), np.bincount(seg.sf_lab, minlength=n_groups))
    assert drawn[1][seg.sf_lab[flat[0]]]
    mixed = np.r_[sliver, np.arange(n_cyl)[col >= 22]]
    held = cad._held_vertices(seg, mixed, drawn)
    assert not np.isin(held, np.unique(F[sliver])).all()
    rest = np.setdiff1d(flat, sliver)
    held = cad._held_vertices(seg, rest, drawn)
    assert np.isin(held, np.unique(F[rest])).all() and len(held) == len(np.unique(F[rest]))


def _ridge_with_plateau(amp=0.4, jitter=0.002, seed=6):
    """The ridge of _gentle for x > -5, and a flat plateau at the ridge's height for x <= -5, meeting it at 2.5 degrees:
    the plateau is one exact facet group that designed_flats calls a plane (a drawn flat), its vertices unjittered."""
    rng = np.random.default_rng(seed)
    x = np.linspace(-10, 10, 25)
    X, Y = np.meshgrid(x, x, indexing="ij")
    Z = amp * np.cos(np.pi * np.maximum(X, -5.0) / 20)
    V = np.stack([X, Y, Z], axis=-1).reshape(-1, 3)
    V[:, 2] += np.where(V[:, 0] > -5.0 + 1e-9, rng.uniform(-jitter, jitter, len(V)), 0.0)
    F = _grid_idx(np.arange(len(V)).reshape(25, 25))
    col = np.repeat(np.arange(24), 24)
    return V, F, np.r_[col, col]


def test_a_drawn_flat_a_cell_would_hold_still_stays_out_of_it(monkeypatch):
    """The plateau (a drawn flat, 100 mm2) beside the ridge's tiles, with the cells made to hold everything perfectly:
    the tiles become a cell, the plateau keeps its plane. A plane the designer drew must come out a plane face, which
    can be picked, offset and sketched on; a B-spline that holds it within a micron is still a loss (MM-S2C,
    2026-11-06)."""
    V, F, col = _ridge_with_plateau()
    seg = _segmenter(V, F)
    fine = min(seg.tol * 0.05, 2e-6 * seg.ext)
    seg.sf_lab = cad.planar_regions(seg.V, seg.F, seg.topo, seg.fn, seg.fa, max(fine, 1e-9))[0]
    plateau = np.nonzero(col < 6)[0]
    tiles = [np.nonzero((col >= 6 + 2 * k) & (col < 8 + 2 * k))[0] for k in range(9)]
    _set(seg, [plateau] + tiles)
    from mmm.fidelity import designed_flats
    n_groups = int(seg.sf_lab.max()) + 1
    flat = designed_flats(seg.V, seg.F, seg.fn, seg.fa, seg.sf_lab, n_groups)
    assert len(cad._drawn_flats_in(plateau, (seg.sf_lab, flat, np.bincount(seg.sf_lab, minlength=n_groups)))) == 1
    real = cad.fit_freeform_cells

    def perfect(seg_, faces, *a, **k):
        cells = real(seg_, faces, *a, **k)
        for c in cells:
            c.prim.distance = lambda P: np.zeros(len(np.asarray(P)))
            c.prim.dev = 0.0
        return cells

    monkeypatch.setattr(cad, "fit_freeform_cells", perfect)
    seg._pool_pieces()
    planes = [r for r in seg.regions if r.kind == "plane"]
    assert len(planes) == 1 and sorted(planes[0].faces.tolist()) == sorted(plateau.tolist())
    assert any(r.kind == "freeform" for r in seg.regions) and seg.pool_stats["drawn flat"] >= 1


def _bend(R_major=2.0, r_tube=1.0, turn=60.0, seed=8):
    """A 1 mm fillet bending round a 2 mm centre through 60 degrees (a torus R 2, r 1), meshed 30 x 12 and jittered a
    hair, as three cylinder tiles of 20 degrees each with their axes 20 degrees apart. Returns V, F, the tiles and
    their cylinders."""
    rng = np.random.default_rng(seed)
    u = np.radians(np.linspace(0, turn, 31))
    v = np.linspace(0.3, 2.8, 13)
    U, Vv = np.meshgrid(u, v, indexing="ij")
    X = (R_major + r_tube * np.cos(Vv)) * np.cos(U)
    Y = (R_major + r_tube * np.cos(Vv)) * np.sin(U)
    Z = r_tube * np.sin(Vv)
    V = np.stack([X, Y, Z], axis=-1).reshape(-1, 3)
    V += rng.uniform(-0.0005, 0.0005, V.shape)
    F = _grid_idx(np.arange(len(V)).reshape(31, 13))
    col = np.r_[np.repeat(np.arange(30), 12), np.repeat(np.arange(30), 12)]
    tiles = [np.nonzero((col >= 10 * k) & (col < 10 * (k + 1)))[0] for k in range(3)]
    prims = []
    for k in range(3):
        mid = np.radians(turn * (2 * k + 1) / 6)
        centre = np.array([R_major * np.cos(mid), R_major * np.sin(mid), 0.0])
        axis = np.array([-np.sin(mid), np.cos(mid), 0.0])
        prims.append(Cylinder(centre, axis, r_tube))
    return V, F, tiles, prims


def test_a_fillet_bending_round_a_centre_joins_as_the_torus():
    """Three cylinder tiles of a 1 mm fillet round a 2 mm bend, axes 20 degrees apart: a torus R 2, r 1, which is a ring
    (r/R 0.5), bends (axes beyond POOL_BEND) and keeps the tiles' radius as its tube (within POOL_LIMIT): the join
    every rule of 2026-11-06 must let through."""
    V, F, tiles, prims = _bend()
    seg = _segmenter(V, F)
    _set(seg, tiles, prims)
    seg._pool_pieces()
    assert len(seg.regions) == 1 and seg.regions[0].kind == "torus"
    t = seg.regions[0].prim
    assert abs(t.R - 2.0) < 0.05 and abs(t.r - 1.0) < 0.05
    assert seg.pool_stats.get("spindle refused", 0) == 0 and seg.pool_stats.get("kind held back", 0) == 0
    # (a pair of tiles tried first may fit a torus off their radius and be refused; the bend as a whole is on it)


def test_a_plane_member_keeps_a_cluster_off_torus_and_cone(monkeypatch):
    """Two cylinder tiles of a draft and a plane piece in one cluster: the kinds tried are plane and cylinder, never
    cone or torus (tc: a cylinder tile with a few plane triangles was fitted as a spindle torus with r 10 times R)."""
    V, F, col, n_cyl = _shape(jitter=0.0)
    seg = _segmenter(V, F)
    flat = np.arange(n_cyl, len(F))
    cyl = np.arange(n_cyl)
    tiles = [cyl[col < 12], cyl[col >= 12], flat]
    prims = [Cylinder([0.01, 0, 0], [0, 0, 1], R + 0.01), Cylinder([0, 0.01, 0], [0, 0, 1], R - 0.01), None]
    _set(seg, tiles, prims)
    asked = []
    real = cad.Segmenter._robust_fit

    def spy(self, cls, *a, **k):
        asked.append(cls.kind)
        return real(self, cls, *a, **k)

    monkeypatch.setattr(cad.Segmenter, "_robust_fit", spy)
    seg._pool_pieces()
    assert "torus" not in asked and "cone" not in asked
    assert all(r.kind in ("plane", "cylinder") for r in seg.regions)


def test_a_spindle_torus_is_refused(monkeypatch):
    """The bend's tiles, with the torus fit made to answer a spindle (r 2 R): refused, the tiles stay cylinders."""
    from mmm.fitting import Torus

    V, F, tiles, prims = _bend()
    seg = _segmenter(V, F)
    _set(seg, tiles, prims)
    real = cad.Segmenter._robust_fit

    def spindle(self, cls, *a, **k):
        if cls.kind == "torus":
            return Torus([0.0, 0.0, 0.0], [0.0, 0.0, 1.0], 1.0, 2.0)
        return real(self, cls, *a, **k)

    monkeypatch.setattr(cad.Segmenter, "_robust_fit", spindle)
    seg._pool_pieces()
    assert seg.pool_stats.get("spindle refused", 0) >= 1
    assert all(r.kind != "torus" for r in seg.regions)


def test_two_pooled_surfaces_the_rebuild_merges_keep_their_pieces():
    """Two pooled joins of one cylinder that _merge_equal merges (as the rebuild after pooling does) make a region that
    is still pooled and holds both joins' pieces, so a face that doesn't build goes back to the four pieces (_unpool)
    instead of to freeform cells: test part 25's rim, two pooled tori merged into one, had nothing to go back to and became
    7 cells with the drawn cylinder tiles between the torus pieces in them (2026-11-07)."""
    V, F, col, n_cyl = _shape()
    seg = _segmenter(V, F)
    cyl = np.arange(n_cyl)
    a, b, c, d = cyl[col < 6], cyl[(col >= 6) & (col < 12)], cyl[(col >= 12) & (col < 18)], cyl[col >= 18]
    flat = np.arange(n_cyl, len(F))
    one = Cylinder([0.0, 0.003, 0.0], [0, 0, 1], R + 0.004)
    two = Cylinder([0.002, 0.0, 0.0], [0, 0, 1], R - 0.003)
    _set(seg, [np.concatenate([a, b]), np.concatenate([c, d]), flat], [one, two, Plane([0, R, 0], [0, 1, 0])])
    for k, tiles in ((0, (a, b)), (1, (c, d))):
        reg = seg.regions[k]
        reg.pooled = True
        reg.parts = [cad.Region(reg.prim, t, reg.sense) for t in tiles]
        assert cad._parts_cover(reg)
    seg._merge_equal()
    cyls = [i for i, r in enumerate(seg.regions) if r.kind == "cylinder"]
    assert len(cyls) == 1, "the two joins of one cylinder merge"
    merged = seg.regions[cyls[0]]
    assert merged.pooled and len(merged.parts) == 4 and cad._parts_cover(merged)
    labels, regions = cad._unpool(seg.label, seg.regions, {cyls[0]})
    assert sorted(len(r.faces) for r in regions) == sorted([len(a), len(b), len(c), len(d), len(flat)])
    for i, r in enumerate(regions):
        assert (labels[r.faces] == i).all()
    assert (labels >= 0).all()
