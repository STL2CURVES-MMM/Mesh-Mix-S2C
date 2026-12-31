"""EFF_PROFILE_CELLS (2026-12-30, mmm/stated.py _profile_points): which corners of a turned surface are one point of its profile, found cell by cell. The same points with the same
numbers as from every pair of corners, and work that grows with the corners, not with their square."""
import time

import mms2c  # noqa: F401  (first, before numpy: it pins the numbers library)
import numpy as np

from mmm import stated
from oldway import old_way  # noqa: E402,F401  (each test turns its own switch on)


def _both(Q, g, monkeypatch):
    out = []
    for on in (False, True):
        monkeypatch.setattr(stated, "PROFILE_CELLS", on)
        monkeypatch.setattr(stated, "PROFILE_CELLS_FROM", 1)
        monkeypatch.setattr(stated, "PROFILE_CROWD", 0)      # (cells also where they don't pay)
        out.append(stated._profile_points(Q, g))
    return out


def test_the_same_points_with_the_same_numbers(monkeypatch):
    rng = np.random.default_rng(4)
    seen = set()
    for k in range(240):
        n = int(rng.integers(1, 500))
        sort = k % 6
        if sort == 0:           # rows, each corner a hair off its row
            Q = np.c_[rng.integers(0, 7, n) * rng.uniform(.01, 3), np.full(n, 5.0)] + rng.normal(0, 10.0 ** -rng.integers(3, 9), (n, 2))
        elif sort == 1:         # all along an arc
            t = rng.uniform(0, 2, n)
            Q = np.c_[np.cos(t), np.sin(t)] * rng.uniform(1, 40)
        elif sort == 2:         # anywhere
            Q = rng.uniform(-3, 3, (n, 2))
        elif sort == 3:         # on a lattice whose step is the reach itself: every pair a tie
            Q = rng.integers(0, 40, (n, 2)) * 0.25
        elif sort == 4:         # one place
            Q = np.tile(rng.normal(0, 1, 2), (n, 1))
        else:                   # clumps
            Q = rng.normal(0, 4, (9, 2))[rng.integers(0, 9, n)] + rng.normal(0, .05, (n, 2))
        size = float(np.linalg.norm(np.ptp(Q, axis=0)))
        g = 0.25 if sort == 3 else 0.02 * size * rng.choice([1, 1, 3]) or 0.1
        (n0, r0), (n1, r1) = _both(Q, g, monkeypatch)
        assert n0 == n1 and np.array_equal(r0, r1), (k, sort)
        seen.add(min(n0, 9))
    assert len(seen) > 5


def test_corners_that_fill_the_profile_are_asked_by_pairs(monkeypatch):
    """As many cells as corners, each looked round one by one, took twenty times what the few pairs take."""
    from scipy.spatial import cKDTree
    pairs = []
    monkeypatch.setattr("scipy.spatial.cKDTree", type("T", (cKDTree,), {"query_pairs": lambda self, *a, **k: pairs.append(self.n) or cKDTree.query_pairs(self, *a, **k)}))
    monkeypatch.setattr(stated, "PROFILE_CELLS", True)
    rng = np.random.default_rng(2)
    stated._profile_points(rng.uniform(0, 1, (5000, 2)), 0.01)
    assert pairs == [5000]
    stated._profile_points(np.c_[rng.integers(0, 3, 5000) * 0.4, np.zeros(5000)], 0.01)
    assert pairs == [5000]


def test_a_hundred_thousand_corners_on_three_rows_take_no_time(monkeypatch):
    """(from pairs: 1.7 thousand million of them, 27 GB)"""
    monkeypatch.setattr(stated, "PROFILE_CELLS", True)
    rng = np.random.default_rng(1)
    Q = np.c_[rng.integers(0, 3, 100_000) * 4.0, np.full(100_000, 9.0)] + rng.normal(0, 1e-5, (100_000, 2))
    b = time.process_time()
    n, ring = stated._profile_points(Q, 0.16)
    assert n == 3 and len(np.unique(ring)) == 3
    assert time.process_time() - b < 5
