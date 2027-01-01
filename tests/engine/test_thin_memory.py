"""The thinning of dense meshes (simplify.py; 2026-12-26): the distances are measured a bounded number at
a time, and the triangles don't depend on how many."""
import tracemalloc

import numpy as np

import mms2c  # noqa: F401
from mms2c import simplify as S


def _slab(n, bend=0.0):
    """A closed plate of 2 n x n squares a side, its top bent by a little: flat faces, on which most corners go and hang on few triangles."""
    g = np.arange(n + 1)
    x, y = (a.ravel().astype(float) for a in np.meshgrid(g, g, indexing="ij"))
    m = len(x)
    P = np.vstack([np.c_[x, y, 0 * x], np.c_[x, y, 5 + bend * np.sin(x / 3)]])
    i = (g[:-1, None] * (n + 1) + g[None, :-1]).ravel()
    a, b, c, d = i, i + n + 1, i + n + 2, i + 1
    T = [np.c_[a, c, b], np.c_[a, d, c], np.c_[a, b, c] + m, np.c_[a, c, d] + m]
    rim = np.r_[g[:-1] * (n + 1), n * (n + 1) + g[:-1], (g[:0:-1]) * (n + 1) + n, g[:0:-1]]
    nxt = np.roll(rim, -1)
    T += [np.c_[rim, nxt, nxt + m], np.c_[rim, nxt + m, rim + m]]
    return P, np.vstack(T)


def test_runs_cut_everything_once():
    size = np.array([3, 0, 9, 1, 1, 0, 20, 2])
    runs = list(S._runs(size, 10))
    assert [k for i, j in runs for k in range(i, j)] == list(range(len(size)))
    assert all(size[i:j].sum() <= 10 or j == i + 1 for i, j in runs)
    assert list(S._runs(np.zeros(0, int), 10)) == []


def test_the_triangles_are_the_same_at_any_size(monkeypatch):
    P, T = _slab(12, bend=0.4)
    got = []
    for pairs in (40, 5_000, 10 ** 9):
        monkeypatch.setattr(S, "PAIRS", pairs)
        got.append(S.simplify(P, T, 0.02))
    assert len(got[0]) < len(T) / 2
    assert all(np.array_equal(got[0], g) for g in got)


def test_the_memory_stays_bounded(monkeypatch):
    P, T = _slab(80)          # (so small a plate has too little to measure at once)
    monkeypatch.setattr(S, "PAIRS", 2 ** 12)
    tracemalloc.start()
    S.simplify(P, T, 0.01)
    few = tracemalloc.get_traced_memory()[1]
    monkeypatch.setattr(S, "PAIRS", 10 ** 9)
    tracemalloc.reset_peak()
    S.simplify(P, T, 0.01)
    all_at_once = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert few < all_at_once / 2, (few, all_at_once)
