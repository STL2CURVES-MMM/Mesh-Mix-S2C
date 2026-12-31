"""EFF_THREAD_FIND (mms2c/threadfind.py): the quicker thread search, and the two misreadings it cures. The meshes are made here."""
import math
import os
import sys

import numpy as np
import pytest
from scipy.spatial import cKDTree

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import mms2c  # noqa: E402,F401  (before numpy is used)
from mms2c import features, screws, threadfind, threads  # noqa: E402


def _thread(prof, lead, turns, per_turn=48, around=2 * math.pi):
    """the surface a profile (height, radius) over one lead sweeps, on part of a circle or all of it, its ends open"""
    prof = np.asarray(prof, float)
    steps = max(2, int(round(per_turn * around / (2 * math.pi))))
    V, F = [], []
    # one strip a turn, each `around` wide
    for t in range(turns if around < 2 * math.pi else 1):
        n = steps if around < 2 * math.pi else per_turn * turns
        u = np.linspace(0, around if around < 2 * math.pi else 2 * math.pi * turns, n + 1)
        P = np.array([[(r * math.cos(x), r * math.sin(x), h + lead * (t + x / (2 * math.pi))) for h, r in prof] for x in u])
        idx = sum(len(v) for v in V) + np.arange(P.shape[0] * P.shape[1]).reshape(P.shape[:2])
        a, b, c, d = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()
        V.append(P.reshape(-1, 3))
        F.append(np.r_[np.c_[a, b, c], np.c_[a, c, d]])
    V, at = np.unique(np.concatenate(V).round(9), axis=0, return_inverse=True)
    return V, at.reshape(-1)[np.concatenate(F)]


BOLT = [[0.0, 7.0], [0.5, 7.0], [1.0, 8.0], [1.5, 8.0], [2.0, 7.0]]


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setattr(threadfind, "ON", True)
    monkeypatch.setattr(screws, "_CELLS_MARKED", True)


def _found(V, F):
    m = features.Mesh(V, F)
    return m, threads.find(m, np.arange(len(m.farea)))


def test_a_bolt_is_read_as_before_with_far_fewer_points(monkeypatch):
    V, F = _thread(BOLT, 2.0, 6)
    asked, near = [0], type(screws.surface_of(V, F)).nearest
    monkeypatch.setattr(type(screws.surface_of(V, F)), "nearest", lambda self, P, *a, **k: asked.__setitem__(0, asked[0] + len(P)) or near(self, P, *a, **k))
    said = []
    for ON in (False, True):
        monkeypatch.setattr(threadfind, "ON", ON)
        asked[0] = 0
        m, got = _found(V, F)
        assert len(got) == 1
        h, facets = got[0]
        said.append((h.lead, np.sort(h.profile[:-1, 1]), len(facets), asked[0]))
    (L0, R0, n0, p0), (L1, R1, n1, p1) = said
    assert abs(L0 - 2.0) < 1e-4 and abs(L1 - 2.0) < 1e-4 and n0 == n1
    assert np.allclose(R0, [7, 7, 8, 8], atol=0.02) and np.allclose(R1, [7, 7, 8, 8], atol=0.02)
    assert p1 < 0.4 * p0


def test_a_narrow_groove_at_a_long_lead_is_read_to_the_rods_surface(on):
    # (an 8 mm rod with one groove 1 wide at a lead of 4: turned, its flanks' tops land beside the rod, and the crest was read at 3.899)
    V, F = _thread([[0.0, 4.0], [0.43, 3.25], [0.55, 3.25], [0.98, 4.0], [4.0, 4.0]], 4.0, 4)
    m, got = _found(V, F)
    assert len(got) == 1
    h, facets = got[0]
    assert abs(h.profile[:, 1].max() - 4.0) < 0.005 and abs(h.profile[:, 1].min() - 3.25) < 0.005
    assert len(facets) > 0.95 * len(m.farea)


def test_the_sharpest_lead_is_followed_past_the_span():
    r = dict(lead=0.4903, turns=11.7)
    got = threadfind.lead_beyond(lambda L: abs(L - 0.5002), r, threads.SHARPEN_SPAN, threads.SHARPEN_COARSE)
    assert abs(got - 0.5002) < 0.0006
    # (not further than the turns can slide before they lie on their neighbours)
    assert threadfind.lead_beyond(lambda L: abs(L - 0.6), r, threads.SHARPEN_SPAN, threads.SHARPEN_COARSE) is None


def test_a_part_threads_lead_two_per_cent_off_is_put_right(on):
    V, F = _thread([[0.0, 2.7], [0.09, 2.7], [0.265, 3.0], [0.325, 3.0], [0.5, 2.7]], 0.5, 12, per_turn=72, around=math.radians(60))
    r = dict(c=np.array([0, 0, 1.0]), a=np.zeros(3), lead=0.4903, hand=1, k=0.0, z=(0.2, 5.8), turns=11.7, rho=(2.7, 3.0), sc=0.5)
    rng = np.random.default_rng(1)
    X = screws.points(V, F, rng, 12000)[0]
    landed, lands = threads.threadfind, threads._lands_as_read
    old = screws.landed, threads._lands_as_read
    try:
        screws.landed, threads._lands_as_read = lambda *a, **k: X, lambda *a: True
        assert abs(threads._sharpened(None, V, F, r)[0]["lead"] - 0.5) < 2e-4
    finally:
        screws.landed, threads._lands_as_read = old


def test_thickness_is_the_same_number(monkeypatch):
    rng = np.random.default_rng(2)
    X = np.c_[rng.random((5000, 2)) * 4 - 2, rng.random(5000) * 9]
    r = dict(c=np.array([0, 0, 1.0]), a=np.zeros(3), hand=1, k=0.0, z=(0.0, 9.0))
    said = []
    for ON in (False, True):
        monkeypatch.setattr(threadfind, "ON", ON)
        said.append(threads._thickness(X, r, 1.7))
    assert abs(said[0] - said[1]) < 1e-12


def test_near_points_get_the_very_same_samples_and_far_ones_nearly():
    rng = np.random.default_rng(3)
    P = rng.random((40000, 3)) * [10, 10, 0]
    tree, spacing = cKDTree(P), math.sqrt(100 / 40000)
    far = threadfind.FarTree(tree, spacing)
    near = np.c_[rng.random((300, 2)) * 8 + 1, rng.random(300) * 0.2]
    assert (far.query(near, k=8)[1] == tree.query(near, k=8)[1]).all()
    off = np.c_[rng.random((300, 2)) * 8 + 1, 2 + rng.random(300) * 30]
    d = np.linalg.norm(P[far.query(off, k=8)[1][:, 0]] - off, axis=1)
    assert (d <= tree.query(off)[0] * (1 + 1 / 32)).all()


def test_landing_as_asked_is_landing_as_measured():
    V, F = _thread(BOLT, 2.0, 5)
    S = screws.surface_of(V, F)
    X = screws.points(V, F, np.random.default_rng(4), 1500)[0]
    r = dict(c=np.array([0, 0, 1.0]), a=np.zeros(3), lead=2.0, hand=1, k=0.0)
    D = screws.landing(S, X, r["a"], r["c"], 1 / math.pi, 0.0)
    ask = threadfind._Landing(S, X, r)
    for limit in (np.full(1500, 0.02), np.random.default_rng(5).random(1500) * 0.3):
        assert (ask(limit) == (D <= limit)).all()


def test_it_is_off_unless_asked_for():
    assert threadfind.ON == (os.environ.get("EFF_THREAD_FIND", "0") == "1")
