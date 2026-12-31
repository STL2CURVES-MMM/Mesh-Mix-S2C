"""The thinning of dense meshes measures only what its yes or no needs, and shares that among threads (simplify.py; 2026-12-31): the triangles are the ones the full measuring gives, whatever the number of threads and the sizes of the pieces."""
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest

import mms2c  # noqa: F401
from mms2c import simplify as S
from mms2c.identify import exporter
from mmm import precision

from test_thin_memory import _slab


def _rows(P, T):
    """The distance as it was written before, row by row: what _point_triangle_pairs must give to the last digit."""
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    ab, ac, ap, bp, cp = b - a, c - a, P - a, P - b, P - c
    d1, d2, d3 = (ab * ap).sum(-1), (ac * ap).sum(-1), (ab * bp).sum(-1)
    d4, d5, d6 = (ac * bp).sum(-1), (ab * cp).sum(-1), (ac * cp).sum(-1)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
    denom = va + vb + vc
    denom = np.where(np.abs(denom) > 1e-300, denom, 1e-300)
    v, w = vb / denom, vc / denom
    inside = (v >= 0) & (w >= 0) & (v + w <= 1)
    dist = np.where(inside, np.linalg.norm(P - (a + ab * v[:, None] + ac * w[:, None]), axis=1), np.inf)
    for e0, e1 in ((a, b), (b, c), (c, a)):
        e = e1 - e0
        t = np.clip(((P - e0) * e).sum(-1) / np.maximum((e * e).sum(-1), 1e-300), 0, 1)
        dist = np.minimum(dist, np.linalg.norm(P - (e0 + e * t[:, None]), axis=1))
    return dist


@pytest.mark.filterwarnings("ignore:overflow")
def test_the_distance_is_the_same_to_the_last_digit():
    r = np.random.default_rng(1)
    m = 20_000
    a, d = np.round(r.normal(size=(2, m, 3)), 2)
    for T in (r.normal(size=(m, 3, 3)) * 10, r.normal(size=(m, 3, 3)) * 0.01 + 200, np.stack([a, a + 50 * d, a + 1e-7 * r.normal(size=(m, 3))], 1),
              np.stack([a, a + d, a + 2 * d], 1), np.repeat(a[:, None], 3, 1)):
        P = np.einsum("ij,ijk->ik", r.dirichlet((1, 1, 1), m), T) + r.normal(size=(m, 3)) * r.choice([0, 1e-9, 1e-3, 1, 30], (m, 1))
        assert np.array_equal(S._point_triangle_pairs(P, T), _rows(P, T))


def _bumpy():
    """A slab whose top waves by more than the thinning may move it, so that many collapses are refused, each for another reason."""
    P, T = _slab(16, bend=0.5)
    P = P + np.random.default_rng(3).normal(size=P.shape) * 0.004
    return P, T


def test_the_quick_yes_or_no_is_the_full_measurings():
    P, T = _bumpy()
    n, limit = len(P), 0.02
    Q, W = S._quadrics(P, T, n)
    gone = near = np.zeros(0, np.int64)
    refused, yes, no, hung = None, 0, 0, 0
    for _ in range(12):
        e = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1), axis=0)
        cs, cd = np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]]
        tri_order, tri_ptr = S._csr(T.ravel(), n)
        gone_order, gone_ptr = S._csr(near, len(T))
        at = P, T, tri_ptr, tri_order // 3, gone, gone_order, gone_ptr, cs, cd, limit
        quick, full = S._check(*at)[0], S._check(*at, attach=True)
        assert np.array_equal(quick, full[0])
        yes, no, hung = yes + int(quick.sum()), no + int((~quick).sum()), max(hung, len(gone))
        done = S._pass(P, T, Q, W, limit, gone, near, refused)
        if done is None:
            break
        T, gone, near, _, refused = done
    assert yes > 200 and no > 200 and hung > 100, (yes, no, hung)


def test_each_removed_corner_hangs_on_the_nearest_triangle():
    """The first of equals, as a stable sort by distance gives: which triangle a corner hangs on decides what is measured next."""
    r = np.random.default_rng(5)
    after = np.round(r.normal(size=(60, 3, 3)))
    kept = np.sort(r.permutation(60)[:45])
    kept_ptr = np.r_[0, 0, 7, 20, 20, 45]        # (the first and the fourth collapse keep no triangle)
    of = r.integers(0, 5, 400)
    P = np.round(r.normal(size=(400, 3)))
    near, best = S._nearest(P, of, after, kept, kept_ptr, which_one=True)
    ties = 0
    for p, c, d, b in zip(P, of, near, best):
        rows = kept[kept_ptr[c]:kept_ptr[c + 1]]
        if not len(rows):
            assert d == np.inf and b == -1
            continue
        every = _rows(np.repeat(p[None], len(rows), 0), after[rows])
        ties += int((every == every.min()).sum() > 1)
        assert d == every.min() and b == rows[np.argmin(every)]
    assert ties > 20


def test_the_triangles_are_the_same_for_any_number_of_threads(monkeypatch):
    P, T = _bumpy()
    got = []
    for threads, gather, piece, pairs, chunk in ((1, 1, 10 ** 9, 10 ** 9, 64), (4, 200, 5, 50, 64), (3, 10 ** 9, 40, 1000, 4096), (1, 1, 1, 7, 1)):
        for name, x in (("THREADS", threads), ("GATHER", gather), ("PIECE", piece), ("PAIRS", pairs), ("CHUNK", chunk)):
            monkeypatch.setattr(S, name, x)
        got.append(S.simplify(P, T, 0.02))
    assert 100 < len(got[0]) < 0.8 * len(T)
    assert all(np.array_equal(got[0], g) for g in got)


def test_the_orders_are_those_of_a_stable_sort(monkeypatch):
    r = np.random.default_rng(0)
    keys = r.integers(0, 50, 1000)
    order, ptr = S._csr(keys, 60)
    assert np.array_equal(order, np.argsort(keys, kind="stable")) and np.array_equal(ptr, np.searchsorted(np.sort(keys), np.arange(61)))
    order, ptr = S._csr(np.zeros(0, np.int64), 4)
    assert len(order) == 0 and ptr.tolist() == [0] * 5
    monkeypatch.setattr(S, "PAIRS", 100)
    with ThreadPoolExecutor(3) as pool:
        for v in (np.round(r.random(5000), 2), np.zeros(700), np.zeros(0), r.random(3)):
            assert np.array_equal(S._in_order(v, pool.map), np.argsort(v, kind="stable"))
    assert S._among(np.array([3, 9, 4, 0]), np.array([0, 3, 8])).tolist() == [True, False, False, True]
    assert S._among(np.array([3, 9]), np.zeros(0, np.int64)).tolist() == [False, False]


def test_the_corners_a_mesh_uses_and_its_edges_are_found_as_before():
    r = np.random.default_rng(2)
    F = r.integers(0, 400, (300, 3))                # (triangles with two corners the same among them)
    assert np.array_equal(precision._used(F), np.unique(F)) and len(precision._used(F[:0])) == 0
    both = np.unique(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]], F[:, [1, 0]], F[:, [2, 1]], F[:, [0, 2]]]), axis=0)
    assert np.array_equal(exporter.edge_table(F, 400)[0], both)
