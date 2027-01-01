"""DESIGN_ORDER_FREE
: the same mesh with its triangles in another order must give the same welded corners and the same flat facets,
compared by geometry. Two places chose by position: the load weld kept the value written last for a joined corner, and the flat
merge (_merge_on_plane) took an equal-corner pair's plane from the lower-numbered facet and broke ties in its distance by pair
number."""
import numpy as np
import pytest

import mms2c  # noqa: F401
from mms2c import features as F


def _tri_sets(pts, tris):
    c = np.asarray(pts, float)[np.asarray(tris)]
    return sorted(tuple(sorted(map(tuple, t.tolist()))) for t in c)


def _orders(n, seeds=(1, 2)):
    yield "reversed", np.arange(n)[::-1].copy()
    for s in seeds:
        yield f"shuffle {s}", np.random.default_rng(s).permutation(n)


# ---------------------------------------------------------------- the load weld

def _fan(writes):
    """Triangles round one shared corner written as `writes` (one value per triangle), rims distinct."""
    tris = []
    for k, w in enumerate(writes):
        a = 2 * np.pi * k / len(writes)
        b = 2 * np.pi * (k + 1) / len(writes)
        tris.append([w, [np.cos(a), np.sin(a), 0.0], [np.cos(b), np.sin(b), 0.0]])
    return np.asarray(tris, float)


def _weld(tris3):
    verts = tris3.reshape(-1, 3)
    key = np.round(verts / 1e-3).astype(np.int64)
    return F._welded(verts, key, first=True)


def test_the_weld_keeps_the_same_corner_in_any_order(monkeypatch):
    monkeypatch.setattr(F, "ORDER_FREE", True)
    e = 1e-5
    tris3 = _fan([[0, 0, 0], [e, 0, 0], [e, 0, 0], [0, e, 0], [e, 0, 0], [0, 0, 0]])
    ref = _tri_sets(*_weld(tris3))
    for name, o in _orders(len(tris3)):
        assert _tri_sets(*_weld(tris3[o])) == ref, name


def test_the_weld_keeps_the_most_frequent_written_value(monkeypatch):
    monkeypatch.setattr(F, "ORDER_FREE", True)
    e = 1e-5
    tris3 = _fan([[0, 0, 0], [e, 0, 0], [e, 0, 0], [0, e, 0], [e, 0, 0], [0, 0, 0]])
    pts, _ = _weld(tris3)
    assert any(np.array_equal(p, [e, 0, 0]) for p in pts)
    assert not any(np.array_equal(p, [0, 0, 0]) or np.array_equal(p, [0, e, 0]) for p in pts)


def test_a_tie_in_the_weld_goes_to_the_smallest_coordinates(monkeypatch):
    monkeypatch.setattr(F, "ORDER_FREE", True)
    e = 1e-5
    for writes in ([[e, 0, 0], [0, e, 0], [e, 0, 0], [0, e, 0]], [[0, e, 0], [e, 0, 0], [0, e, 0], [e, 0, 0]]):
        pts, _ = _weld(_fan(writes))
        assert any(np.array_equal(p, [0, e, 0]) for p in pts)


def test_the_weld_without_the_switch_is_as_today(monkeypatch):
    monkeypatch.setattr(F, "ORDER_FREE", False)
    monkeypatch.setattr(F, "KEPT_VALUES", False)      # (the switch that takes the kept value alone, standing on or not)
    e = 1e-5
    pts, _ = _weld(_fan([[e, 0, 0], [e, 0, 0], [0, 0, 0]]))
    assert any(np.array_equal(p, [0, 0, 0]) for p in pts)          # (the value written last)


# ---------------------------------------------------------------- the flat merge

def _sheet(n=12, k=4e-4, ky=1e-4, seed=5):
    """A curved sheet z = k (10x)^2 + ky (10y)^2 on a grid whose columns are spaced unevenly, cut in two triangles per cell:
    neighbouring facets bend by small, uneven angles, with many equal corner counts, so which joins happen first decides
    which others stand (today's merge gives other facets in other orders here)."""
    rng = np.random.default_rng(seed)
    xs = np.sort(np.r_[0, 1, rng.uniform(0, 1, n - 2)])
    X, Y = np.meshgrid(xs, np.linspace(0, 1, n), indexing="ij")
    pts = np.c_[X.ravel(), Y.ravel(), k * (X.ravel() * 10) ** 2 + ky * (Y.ravel() * 10) ** 2]
    idx = np.arange(n * n).reshape(n, n)
    tris = []
    for i in range(n - 1):
        for j in range(n - 1):
            a, b, c, d = idx[i, j], idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1]
            tris += [[a, b, c], [a, c, d]]
    return pts, np.asarray(tris)


def _merge(pts, tris, lim):
    edges = F._edges(tris)
    owner = np.repeat(np.arange(len(tris)), 3)
    order = np.lexsort((edges[:, 1], edges[:, 0]))
    edges, owner = edges[order], owner[order]
    shared = np.nonzero(np.all(edges[1:] == edges[:-1], axis=1))[0]
    t1, t2 = owner[shared], owner[shared + 1]
    labels = np.arange(len(tris))
    c = pts[tris]
    tarea = np.linalg.norm(np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]), axis=1) / 2
    return F._merge_on_plane(pts, tris, None, tarea, labels, t1, t2, lim)


def _facet_sets(pts, tris, labels):
    c = np.asarray(pts, float)[np.asarray(tris)]
    out = {}
    for t, l in zip(c, labels):
        out.setdefault(int(l), []).append(tuple(sorted(map(tuple, t.tolist()))))
    return {frozenset(v) for v in out.values()}


@pytest.mark.parametrize("lim", [2e-4, 6e-4, 1.5e-3])
def test_the_flat_merge_gives_the_same_facets_in_any_order(monkeypatch, lim):
    monkeypatch.setattr(F, "ORDER_FREE", True)
    pts, tris = _sheet()
    ref = _facet_sets(pts, tris, _merge(pts, tris, lim))
    assert 1 < len(ref) < len(tris)          # (some joins, not all: the order could matter)
    for name, o in _orders(len(tris)):
        assert _facet_sets(pts, tris[o], _merge(pts, tris[o], lim)) == ref, name
    # vertices renumbered too
    perm = np.random.default_rng(5).permutation(len(pts))
    inv = np.empty_like(perm)
    inv[perm] = np.arange(len(pts))
    assert _facet_sets(pts[perm], inv[tris], _merge(pts[perm], inv[tris], lim)) == ref


def test_the_flat_merge_still_keeps_every_facet_on_one_plane(monkeypatch):
    monkeypatch.setattr(F, "ORDER_FREE", True)
    pts, tris = _sheet()
    lim = 6e-4
    lab = _merge(pts, tris, lim)
    for g in F._groups(lab):
        P = pts[np.unique(tris[np.asarray(g)])]
        mid = P.mean(0)
        n = np.linalg.svd(P - mid, full_matrices=False)[2][2]
        assert np.abs((P - mid) @ n).max() <= lim * (1 + 1e-9)
