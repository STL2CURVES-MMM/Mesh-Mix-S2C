"""EFF_CELLS_MARKED (screws._occupied; 2026-12-29): speed only. The thread scan's filled cells are counted
by marking them in a table, not by sorting them. Every count and every row is the same. The meshes are made here."""
import math
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import mms2c  # noqa: E402,F401  (before numpy is used)
from mms2c import screws  # noqa: E402


@pytest.fixture
def sorts(monkeypatch):
    """how often _occupied sorted: np.unique counted, its answer untouched"""
    said, unique = [], np.unique

    def counted(*a, **k):
        said.append(1)
        return unique(*a, **k)
    monkeypatch.setattr(screws.np, "unique", counted)
    return said


def _both(monkeypatch, *a):
    got = []
    for on in (False, True):
        monkeypatch.setattr(screws, "_CELLS_MARKED", on)
        got.append(screws._occupied(*a))
    return got


def _points(n, rows, seed=1):
    """n points whose radii reach over exactly this many rows of cells of 0.02"""
    rng = np.random.default_rng(seed)
    rho = 5.0 + 0.02 * (rng.random(n) * (rows - 1) + 0.25)
    rho[0], rho[-1] = 5.0, 5.0 + 0.02 * (rows - 0.5)
    return rho, rng.random(n) * 30 - 10, rng.random(n) * 2 * math.pi - math.pi


@pytest.mark.parametrize("seed", range(6))
@pytest.mark.parametrize("lead, hand", [(0.15, 1), (0.8, -1), (2.5, 1), (40.0, -1)])
def test_the_count_is_the_same(monkeypatch, sorts, seed, lead, hand):
    rho, z, th = _points(9000, 40 + 10 * seed, seed)
    old, new = _both(monkeypatch, rho, z, th, lead, hand, 0.02)
    assert old == new and type(old) is type(new) is int
    assert len(sorts) == 1                      # (the second was marked, not sorted)


def test_a_table_as_large_as_the_points_are_many_is_marked_and_one_larger_is_not(monkeypatch, sorts):
    rows = 50
    n = screws.PHASE_BINS * rows
    old, new = _both(monkeypatch, *_points(n, rows), 1.3, 1, 0.02)
    assert old == new and len(sorts) == 1
    del sorts[:]
    old, new = _both(monkeypatch, *_points(n - 1, rows), 1.3, 1, 0.02)
    assert old == new and len(sorts) == 2       # (the old way stays)


def test_the_last_cell_of_the_table_is_counted(monkeypatch, sorts):
    # (a phase a hair under a whole turn, at the largest radius: the highest number a cell can have)
    rho, z, th = _points(screws.PHASE_BINS * 3, 3)
    z[:], th[:] = 0.0, 0.0
    z[-1] = np.nextafter(1.0, 0.0)
    old, new = _both(monkeypatch, rho, z, th, 1.0, 1, 0.02)
    assert old == new and len(sorts) == 1


def test_one_point_and_equal_points(monkeypatch):
    one = np.array([3.0]), np.array([0.2]), np.array([0.1])
    assert _both(monkeypatch, *one, 1.0, 1, 0.02) == [1, 1]
    same = [np.full(500, v) for v in (3.0, 0.2, 0.1)]
    assert _both(monkeypatch, *same, 1.0, 1, 0.02) == [1, 1]


def test_no_points_are_refused_alike(monkeypatch):
    for on in (False, True):
        monkeypatch.setattr(screws, "_CELLS_MARKED", on)
        with pytest.raises(ValueError):
            screws._occupied(np.zeros(0), np.zeros(0), np.zeros(0), 1.0, 1, 0.02)


@pytest.mark.filterwarnings("ignore:invalid value")
def test_a_point_that_is_not_finite_is_left_to_the_old_way(monkeypatch, sorts):
    # (an odd number of rows: with an even one the number such a point gets wraps round to nought, and nothing is seen)
    rho, z, th = _points(9000, 41)
    z[7] = np.nan
    old, new = _both(monkeypatch, rho, z, th, 1.0, 1, 0.02)
    assert old == new and len(sorts) == 2


def _bolt(lead=2.0, turns=5, per_turn=40):
    """a trapezoid thread round a core, its ends left open"""
    prof = np.array([[0.0, 7.0], [0.5, 7.0], [1.0, 8.0], [1.5, 8.0], [2.0, 7.0]]) * [lead / 2.0, 1.0]
    u = np.linspace(0, 2 * math.pi * turns, per_turn * turns + 1)
    P = np.array([[(r * math.cos(t), r * math.sin(t), h + lead * t / (2 * math.pi)) for h, r in prof] for t in u])
    idx = np.arange(P.shape[0] * P.shape[1]).reshape(P.shape[:2])
    a, b, c, d = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()
    return P.reshape(-1, 3), np.r_[np.c_[a, b, c], np.c_[a, c, d]]


def _box():
    V = np.array([[x, y, z] for x in (0, 30.0) for y in (0, 20.0) for z in (0, 10.0)])
    F = [[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]]
    return V, np.array(F)


def _told(rows):
    return [sorted((k, np.asarray(v).tobytes()) for k, v in r.items() if isinstance(v, (int, float, np.ndarray, np.floating, np.bool_))) for r in rows]


@pytest.mark.parametrize("shape, threads", [(_bolt, 1), (_box, 0)])
def test_the_whole_search_says_the_same(monkeypatch, shape, threads):
    # (fewer points and leads than in use, so that the test takes seconds; the scan runs on both shapes: with no
    # reading believed on the bolt, its lead is found by the scan)
    for name, few in (("READ_POINTS", 12000), ("SCAN_POINTS", 20000), ("SCAN_LEADS", 90), ("TEST_POINTS", 900)):
        monkeypatch.setattr(screws, name, few)
    V, F = shape()
    calls, real = [], screws._occupied
    monkeypatch.setattr(screws, "_occupied", lambda *a: calls.append(1) or real(*a))
    monkeypatch.setattr(screws, "_readings_of", lambda members: [])
    said = []
    for on in (False, True):
        monkeypatch.setattr(screws, "_CELLS_MARKED", on)
        said.append(_told(screws.motions(V, F)[1]))
    assert calls, "nothing was scanned, so nothing was tested"
    assert len(said[0]) == threads
    assert said[1] == said[0]


def test_it_is_off_unless_asked_for():
    assert screws._CELLS_MARKED == (os.environ.get("EFF_CELLS_MARKED", "0") == "1")
