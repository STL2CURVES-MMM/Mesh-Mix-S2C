"""DESIGN_REPAIR_SCALED (2026-12-03; bandaids programme, off by default): repair's lengths read from the mesh."""
import numpy as np
import pytest

import mms2c  # noqa: F401  (first: the workers' BLAS kernel)
from mms2c import repair


def _cube(s=1.0):
    V = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], float) * s
    F = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6],
                  [3, 0, 4], [3, 4, 7]])
    return V.astype(np.float32).astype(float), F


def test_an_all_flat_mesh_allows_no_more_than_the_file_can_state(monkeypatch):
    """Deflection 0 on an all-flat mesh: the speck limits fall to the file's own floor, so only a patch that moves nothing the
    file can state passes; any other speck is left (and reported in repair.left), never patched past what the mesh shows."""
    monkeypatch.setattr(repair, "SCALED", True)
    V, F = _cube(10.0)
    floor = repair._floor(V, F)
    repair._speck_limits(V, F, floor)
    assert repair._LIMITS["shift"] == repair._LIMITS["worst"] == floor > 0
    repair._LIMITS.clear()


def test_off_keeps_the_old_limits(monkeypatch):
    monkeypatch.setattr(repair, "SCALED", False)
    V, F = _cube(10.0)
    repair._speck_limits(V, F, None)
    assert repair._lim("shift", repair.SPECK_SHIFT) == repair.SPECK_SHIFT and repair._lim("worst", repair.SPECK_WORST) == repair.SPECK_WORST


def test_the_floor_scales_with_the_file():
    """The floor is the file's own number format at its size: x0.1, x1 and x25.4 give it scaled with the part, within one step."""
    got = []
    for s in (0.1, 1.0, 25.4):
        V, F = _cube(10.0 * s)
        V = ((V + np.array([0.1234567, 0.7654321, 0.3141593]) * s) * 1.0).astype(np.float32).astype(float)   # (off any grid)
        got.append(repair._floor(V, F) / s)
    assert max(got) / min(got) <= 2.0, got


def test_one_wide_cut_can_clear_two_linked_specks(monkeypatch):
    """Two specks linked by crossing pairs (triangles of one pass through the other's): today's two-ring cut of the first clears
    both. Chosen speck by speck, a narrow cut for the first left the second's crossings, cut later at far more damage (ABC
    00004562: 0.69 against 0.16). Chosen over the group, the wide cut of the first alone is one of the sets and wins on worst
    stray. Made case: triangles 0-9 the first speck (its own crossing 4-5), 10-19 the second (core 14); the second is linked to
    the first through triangle 0, in the first's margin, so only the first's wide cut clears that pair. Strays: the first's wide
    cut 0.16; its narrow cut 0.08 but it leaves the pair 0-14; any cut of the second 0.69."""
    monkeypatch.setattr(repair, "LEAVE_FAR", False)
    monkeypatch.setitem(repair._LIMITS, "worst", 0.01)
    monkeypatch.setattr(repair, "_patches", lambda pts, tris, members: True)
    tris = np.zeros((20, 3), np.int64)
    pieces = [np.arange(0, 10), np.arange(10, 20)]
    pairs = np.array([[4, 5], [0, 14]])
    core = np.zeros(20, bool)
    core[[4, 5, 14]] = True
    own = np.ones(20, bool)
    around = lambda inner: np.unique(np.r_[inner, inner + 1])          # (one ring: the next triangle along)
    wide_first = set(range(0, 10))

    def stray(union):
        u = set(np.asarray(union).tolist())
        if u == wide_first:
            return 0.05, 0.16
        if u & set(range(10, 20)):
            return 0.4, 0.69
        return 0.02, 0.08
    keep = repair._choose_cuts(np.zeros((1, 3)), tris, pieces, pairs, core, own, around, stray)
    assert set(np.nonzero(keep)[0].tolist()) == wide_first
    repair._LIMITS.clear()


def _soup(seed=3):
    """A triangle soup as an STL holds it: each triangle's corners written again, 32-bit, off any grid."""
    rng = np.random.default_rng(seed)
    corners = rng.uniform(-50, 50, (40, 3)).astype(np.float32).astype(float)
    tris = rng.integers(0, 40, (60, 3))
    tris = tris[(tris[:, 0] != tris[:, 1]) & (tris[:, 1] != tris[:, 2]) & (tris[:, 0] != tris[:, 2])]
    return corners[tris].reshape(-1, 3)


def test_the_weld_numbers_corners_in_the_files_order_at_any_scale():
    """DESIGN_FILE_ORDER / DESIGN_REPAIR_SCALED: welded corners are numbered by first appearance in the file, so the numbering is
    the same for a part and its scaled twins wherever the corners group alike (x1, x8, x1/16 exact; /25.4 re-rounded)."""
    from mms2c import features
    verts = _soup()
    got = []
    for k in (1.0, 8.0, 1 / 16, 1 / 25.4):
        v = (verts * k).astype(np.float32).astype(float)
        key = np.round(v * (1.0 / (1e-6 * k))).astype(np.int64)
        got.append(features._welded(v, key, first=True)[1])
    assert all(np.array_equal(got[0], g) for g in got[1:])


def test_welding_twice_gives_the_same_arrays():
    from mms2c import features
    verts = _soup()
    key = np.round(verts * 1e6).astype(np.int64)
    a = features._welded(verts, key, first=True)
    b = features._welded(verts, key, first=True)
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1])


def test_the_numbering_does_not_depend_on_the_grid_where_the_groups_are_equal():
    """Two grids that group the corners alike number them alike: the order is the file's, not the key's sort."""
    from mms2c import features
    verts = _soup()
    p1, t1 = features._welded(verts, np.round(verts * 1e4).astype(np.int64), first=True)
    p2, t2 = features._welded(verts, np.round(verts * 1e6).astype(np.int64), first=True)
    assert np.array_equal(p1, p2) and np.array_equal(t1, t2)


def test_speck_none_leaves_crossings(monkeypatch):
    """DESIGN_SPECK_NONE: a mesh whose triangles cross keeps every triangle; the crossings are reported as left."""
    from mms2c import repair as R
    # two closed tetrahedra pushed into each other share no corner: their faces cross
    a = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]], float)
    b = a * 0.8 + 0.3
    pts = np.vstack([a, b])
    T = np.array([[0, 2, 1], [0, 1, 3], [1, 2, 3], [0, 3, 2]])
    tris = np.vstack([T, T + 4])
    monkeypatch.setattr(R, "SPECK_NONE", True)
    _, t2, _ = R.repair(pts.copy(), tris.copy())
    assert len(t2) == len(tris)
    assert any("crossing" in x for x in R.repair.left)


def test_scaled_weld_keeps_a_box_on_whole_units(tmp_path, monkeypatch):
    """DESIGN_REPAIR_SCALED: a box whose every corner is a whole number reads as a decimal grid of 1, but rounding to a grid
    never writes one point two ways, so the weld bridges only the number format's spacing: 8 corners, 12 triangles."""
    from mms2c import features
    monkeypatch.setattr(repair, "SCALED", True)
    c = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)], float) * 10
    T = np.array([[0, 2, 3], [0, 3, 1], [4, 5, 7], [4, 7, 6], [0, 1, 5], [0, 5, 4],
                  [2, 6, 7], [2, 7, 3], [0, 4, 6], [0, 6, 2], [1, 3, 7], [1, 7, 5]])
    tri = c[T].astype(np.float32)
    rec = np.zeros(len(tri), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["v"] = tri
    p = tmp_path / "box.stl"
    p.write_bytes(bytes(80) + np.uint32(len(tri)).tobytes() + rec.tobytes())
    assert features._weld_grid(tri.reshape(-1, 3).astype(float)) < 1e-4
    pts, tris = features.load_stl(str(p))
    assert len(pts) == 8 and len(tris) == 12


def test_scaled_cross_weld_moves_no_further_than_the_mesh_shows(monkeypatch):
    """DESIGN_REPAIR_SCALED: corners of crossing triangles 0.5 apart beside edges of about 1.5 are not joined (the move is far
    beyond the mesh's own chord deflection); 0.005 apart they are."""
    monkeypatch.setattr(repair, "SCALED", True)
    monkeypatch.setattr(repair, "_LIMITS", {"shift": 0.02, "worst": 0.04, "shows": 0.04})   # (the near pair is 0.015 apart)

    def mesh(below):
        pts = np.array([[2, 1, 0], [4, 0, 0], [2, 3, 0], [2.01, 1.01, -below], [3, 1.5, 0.5], [3.5, 2, 0.5]], dtype=float)
        tris = np.array([[0, 1, 2], [3, 4, 5], [1, 5, 4], [1, 2, 5]], dtype=np.int64)
        return pts, tris

    pts, tris = mesh(0.005)
    assert repair._weld_crossings(pts, tris)[1] == 1
    pts, tris = mesh(0.5)
    if len(repair.crossing_triangles(pts, tris)):
        assert repair._weld_crossings(pts, tris)[1] == 0


def test_sliver_none_keeps_a_t_junction_outside_crossings(monkeypatch):
    """DESIGN_SLIVER_ZONES_ONLY: a sliver (a corner on its opposite side) away from any crossing is left as the file has it; with the
    switch off it is split, as before."""
    pts = np.array([[0, 0, 0], [2, 0, 0], [1, 0, 0], [1, 1, 0], [1, -1, 0]], float)
    # (corner 2 lies on side 0-1: triangle (0, 1, 2) is a sliver; the two big triangles share corners with it)
    tris = np.array([[0, 2, 3], [2, 1, 3], [0, 1, 2], [0, 4, 1]], dtype=np.int64)
    monkeypatch.setattr(repair, "SLIVER_ZONES_ONLY", False)
    _, t_off, notes_off = repair.repair(pts.copy(), tris.copy())
    monkeypatch.setattr(repair, "SLIVER_ZONES_ONLY", True)
    _, t_on, notes_on = repair.repair(pts.copy(), tris.copy())
    assert not any("sliver" in n for n in notes_on)
    assert any("sliver" in n for n in notes_off)


# (test part 29, corners 2 and 4 stand 0.00012 apart, and corner 5 is 4 away)
_NEEDLE = np.array([[9.4715576, -0.0288086, -0.0288239], [4.0286865, 0.2585449, 0.2585754], [4.1303711, 0.2515869, 0.2515564],
                    [4.0999756, 0.3028564, 0.2921906], [4.1304932, 0.2515869, 0.2515564], [0, 0, 0]], float)
_NEEDLE_TRIS = np.array([[4, 5, 0], [2, 5, 4], [1, 5, 2], [2, 4, 3]], dtype=np.int64)
_NEEDLE_FLOOR = 8.665326455383718e-05


def _set(tris):
    return sorted(tuple(sorted(t)) for t in tris.tolist())


def test_sliver_split_goes_in_circles_without_the_rule(monkeypatch):
    """The fault itself: all 20 rounds are used, and the triangles are the ones it began with, in another order."""
    monkeypatch.setattr(repair, "SLIVER_ENDS", False)
    out, n = repair.remove_slivers(_NEEDLE, _NEEDLE_TRIS, floor=_NEEDLE_FLOOR)
    assert n == 20 and _set(out) == _set(_NEEDLE_TRIS) and out.tolist() != _NEEDLE_TRIS.tolist()


def test_sliver_split_ends_at_the_better_of_the_two(monkeypatch):
    """DESIGN_SLIVER_ENDS: the same patch ends, no lower than it began."""
    monkeypatch.setattr(repair, "SLIVER_ENDS", True)
    out, n = repair.remove_slivers(_NEEDLE, _NEEDLE_TRIS, floor=_NEEDLE_FLOOR)
    assert n < 5 and not repair.remove_slivers.stopped
    assert repair._heights(_NEEDLE, out).min() >= repair._heights(_NEEDLE, _NEEDLE_TRIS).min()


def _fan(k):
    """k - 1 slivers without any area, fanned along the side of one triangle, k triangles under them, and one apart."""
    pts = np.array([[i, 0, 0] for i in range(k + 1)] + [[k / 2, 9, 0], [k / 2, -9, 0], [0, 0, 5]], float)
    fan = [[0, i, i + 1] for i in range(1, k)]
    return pts, np.array([[0, k + 1, k + 3]] + fan + [[0, k, k + 1]] + [[i + 1, i, k + 2] for i in range(k)], dtype=np.int64)


@pytest.mark.parametrize("k", [2, 30])
def test_sliver_split_keeps_the_order_and_the_surface(monkeypatch, k):
    """DESIGN_SLIVER_ENDS: slivers fanned along one side are all split away, and the edges round the patch and its area are
    what they were. With one sliver: only the two rows of the split change."""
    monkeypatch.setattr(repair, "SLIVER_ENDS", True)
    pts, tris = _fan(k)
    out, n = repair.remove_slivers(pts, tris, floor=1e-6)
    assert n >= k - 1 and not repair.remove_slivers.stopped and len(out) == len(tris)
    assert not repair._sliver_flags(pts, out, 0.0, None, 1e-6).any()
    if k == 2:
        assert (out != tris).any(axis=1).sum() == 2

    def area(t):
        return np.linalg.norm(np.cross(pts[t[:, 1]] - pts[t[:, 0]], pts[t[:, 2]] - pts[t[:, 0]]), axis=1).sum()

    def rim(t):
        e = [tuple(x) for x in repair._edges(t).tolist()]
        return sorted(x for x in e if x[::-1] not in e)
    assert area(out) == pytest.approx(area(tris)) and rim(out) == rim(tris)


@pytest.mark.parametrize("tips", [(0, 0), (1e-5, -1e-5), (1e-5, 3e-6), (3e-6, 1e-5), (-1e-5, 1e-5)])
def test_slivers_back_to_back_are_cured_in_two_rounds(monkeypatch, tips):
    """DESIGN_SLIVER_ENDS: two slivers on one long side, tips on the line, on their own sides, folded over or past each other
. The first split makes nothing higher, and is needed all the same."""
    monkeypatch.setattr(repair, "SLIVER_ENDS", True)
    pts = np.array([[0, 0, 0], [10, 0, 0], [3, tips[0], 0], [6, tips[1], 0], [0, 5, 0], [10, 5, 0], [0, -5, 0], [10, -5, 0]], float)
    tris = np.array([[0, 1, 2], [1, 0, 3], [0, 2, 4], [2, 1, 5], [2, 5, 4], [3, 0, 6], [1, 3, 7], [6, 7, 3]], dtype=np.int64)
    out, n = repair.remove_slivers(pts, tris, 1e-5, np.ones(len(pts), bool))
    up = np.cross(pts[out[:, 1]] - pts[out[:, 0]], pts[out[:, 2]] - pts[out[:, 0]])[:, 2]
    assert n and len(out) == len(tris) and (up > 0).all()
    assert not repair._sliver_flags(pts, out, 1e-5, np.ones(len(pts), bool)).any()


def test_sliver_guard_says_when_it_is_reached(monkeypatch):
    monkeypatch.setattr(repair, "SLIVER_ENDS", True)
    monkeypatch.setattr(repair, "SLIVER_ROUNDS", 1)
    pts, tris = _fan(30)
    out, n = repair.remove_slivers(pts, tris, floor=1e-6)
    assert repair.remove_slivers.stopped and 0 < n < 29
    # ... and the repair's own note says it: the same patch, closed by a corner below it
    monkeypatch.setattr(repair, "SLIVER_ZONES_ONLY", False)
    low, tris = len(pts), tris[1:]
    e = [tuple(x) for x in repair._edges(tris).tolist()]
    tris = np.array(tris.tolist() + [[b, a, low] for a, b in e if (b, a) not in e], dtype=np.int64)
    pts = np.vstack([pts, [15, 0, -5]])
    assert any("sliver triangles split away (stopped after 1 rounds" in x for x in repair.repair(pts, tris)[2])
    monkeypatch.setattr(repair, "SLIVER_ROUNDS", 1000)
    assert not any("stopped after" in x for x in repair.repair(pts, tris)[2])
def _loose_triangles(n, spread, seed=3):
    r = np.random.default_rng(seed)
    c = r.uniform(0, spread, (n, 3))
    return (c[:, None] + r.normal(0, 0.1, (n, 3, 3))).reshape(-1, 3), np.arange(3 * n).reshape(-1, 3)


def _by_every_pair(pts, tris):
    """The crossings among the triangles the search compares, each pair tried."""
    T = pts[tris]
    ext = (T.max(axis=1) - T.min(axis=1)).max(axis=1)
    small = ext <= np.percentile(ext, 95) * 2
    a, b = np.triu_indices(len(tris), 1)
    ok = small[a] & small[b] & ~(tris[a][:, :, None] == tris[b][:, None, :]).any(axis=(1, 2))
    a, b = a[ok], b[ok]
    hit = np.zeros(len(a), bool)
    for X, Y in ((T[a], T[b]), (T[b], T[a])):
        for k in range(3):
            hit |= repair._segment_hits_triangle(X[:, k], X[:, (k + 1) % 3], Y)
    return np.c_[a, b][hit]


@pytest.mark.parametrize("n, spread", [(60, 0.3), (900, 0.6), (700, 0.2), (1200, 3.0)])
def test_split_cells_find_every_crossing_in_any_order(monkeypatch, n, spread):
    """DESIGN_CROSS_CELLS: the pairs are those of trying every pair, and the triangles' order plays no part."""
    monkeypatch.setattr(repair, "CROSS_CELLS", True)
    pts, tris = _loose_triangles(n, spread)
    whole = _by_every_pair(pts, tris)
    assert len(whole) and np.array_equal(repair.crossing_triangles(pts, tris), whole)
    o = np.random.default_rng(5).permutation(n)
    turned = {tuple(sorted(p)) for p in o[repair.crossing_triangles(pts, tris[o])].tolist()}
    assert turned == {tuple(p) for p in whole.tolist()}


def test_todays_cap_misses_crossings_in_a_full_cell(monkeypatch):
    """The fault itself: 900 triangles in one spot, each tried against the next 199 only."""
    monkeypatch.setattr(repair, "CROSS_CELLS", False)
    pts, tris = _loose_triangles(900, 0.6)
    assert len(repair.crossing_triangles(pts, tris)) < len(_by_every_pair(pts, tris))


def test_split_cells_part_what_halving_can_and_try_the_rest(monkeypatch):
    """DESIGN_CROSS_CELLS: 400 needles through one point can't be parted by halving; the search ends, and misses none. No
    triangle, one, and two that stand apart give an empty list."""
    monkeypatch.setattr(repair, "CROSS_CELLS", True)
    r = np.random.default_rng(1)
    d = r.normal(size=(400, 3))
    d /= np.linalg.norm(d, axis=1)[:, None]
    side = np.cross(d, r.normal(size=(400, 3)))
    pts = np.stack([-d + 0.02 * side, -d - 0.02 * side, d], axis=1).reshape(-1, 3)
    tris = np.arange(1200).reshape(-1, 3)
    whole = _by_every_pair(pts, tris)
    assert len(whole) and np.array_equal(repair.crossing_triangles(pts, tris), whole)
    pts = np.vstack([np.eye(3), np.eye(3) + 50])
    for tris in ([], [[0, 1, 2]], [[0, 1, 2], [3, 4, 5]]):
        assert repair.crossing_triangles(pts, np.array(tris, dtype=np.int64).reshape(-1, 3)).shape == (0, 2)


def test_a_fan_is_not_tried_against_itself(monkeypatch):
    """DESIGN_CROSS_CELLS: 3,000 triangles round one corner, which no halving parts, and one triangle through them
. The few pairs that share no corner are tried, the fan's own 4.5 million are not."""
    monkeypatch.setattr(repair, "CROSS_CELLS", True)
    k = 3000
    a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    pts = np.vstack([[0, 0, 0], np.c_[np.cos(a), np.sin(a), 0 * a] * 10, [[1, 1, -1], [1.5, 1, 1], [1, 1.5, 1]]])
    tris = np.vstack([np.c_[np.zeros(k, int), np.arange(k) + 1, (np.arange(k) + 1) % k + 1], [[k + 1, k + 2, k + 3]]])
    out = repair.crossing_triangles(pts, tris)
    assert repair._all_crossings.tried < 5 * k
    assert (out[:, 1] == k).all() and 0 < len(out) < k
    assert np.array_equal(out, _by_every_pair(pts, tris))


def test_cells_too_many_for_one_number_stay_apart(monkeypatch):
    """DESIGN_CROSS_CELLS: a small cluster and one triangle so far off that the cells between them pass 2^64 (whose reading found cells counted as one)."""
    monkeypatch.setattr(repair, "CROSS_CELLS", True)
    r = np.random.default_rng(4)
    q = (r.uniform(0, 3e-3, (300, 3))[:, None] + r.normal(0, 4e-4, (300, 3, 3))).reshape(-1, 3)
    T = np.vstack([q, q[:3]]).reshape(-1, 3, 3)      # (the far one has the first one's shape)
    h = np.percentile((T.max(axis=1) - T.min(axis=1)).max(axis=1), 95) * 2
    pts = np.vstack([q, q[:3] + [1000, 2.0 ** 32 * h, 2.0 ** 32 * h]])
    low = np.floor(pts.min(axis=0) / h)
    pts[-3:] += ((low + 2.0 ** 32 - 0.5) * h - pts[-3:].max(axis=0)) * [0, 1, 1]
    tris = np.arange(len(pts)).reshape(-1, 3)
    cells = np.floor(pts.max(axis=0) / h) - low + 1
    assert cells[1] == cells[2] == 2.0 ** 32
    assert np.array_equal(repair.crossing_triangles(pts, tris), _by_every_pair(pts, tris))
