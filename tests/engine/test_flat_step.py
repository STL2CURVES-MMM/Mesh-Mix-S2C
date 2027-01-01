"""(2026-12-27; DESIGN_FLAT_STEP, off): a flat part that was turned and then
rounded tells its step by walls that miss being square or parallel by a hair; one drawn on the step doesn't, and neither
does one whose walls have nothing to do with each other; off, nothing is asked."""
import numpy as np
import pytest

import mms2c  # noqa: F401
from mmm import flatstep, precision as P


def _plate(outline, h):
    """A plate over a convex or L-shaped outline whose first corner sees all others: (corners, triangles)."""
    p = np.asarray(outline, float)
    n = len(p)
    V = np.r_[np.c_[p, np.zeros(n)], np.c_[p, np.full(n, float(h))]]
    F = [(0, i + 1, i) for i in range(1, n - 1)] + [(n, n + i, n + i + 1) for i in range(1, n - 1)]
    for i in range(n):
        j = (i + 1) % n
        F += [(i, j, n + j), (i, n + j, n + i)]
    return V, np.array(F)


L = [(12, 12), (12, 70), (0, 70), (0, 0), (90, 0), (90, 12)]        # (its inner corner first)


def _turned(V, seed, step):
    r = np.random.default_rng(seed)
    Q = np.linalg.qr(r.normal(size=(3, 3)))[0]
    if np.linalg.det(Q) < 0:
        Q[:, 0] *= -1
    return (np.round((V @ Q.T + r.uniform(0, 5, 3)) / step) * step).astype(np.float32).astype(float)


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setattr(P, "FLAT_STEP", True)
    P.set_file(None, pin=False)
    yield
    P.set_file(None, pin=False)


@pytest.mark.parametrize("seed", range(12))
@pytest.mark.parametrize("step", [0.01, 0.001, 0.0001])
def test_a_flat_part_turned_and_rounded_tells_its_step(on, seed, step):
    V, F = _plate(L, 15)
    got, why = P.whole_grid(_turned(V, seed, step), F)
    assert got == pytest.approx(step) and "walls" in why


def test_off_it_stays_silent(monkeypatch):
    V, F = _plate(L, 15)
    monkeypatch.setattr(P, "FLAT_STEP", False)      # (a candidate runs the tests with every ready switch on)
    assert P.whole_grid(_turned(V, 0, 0.001), F)[0] is None


@pytest.mark.parametrize("outline", [L, [(0, 0), (51.5, 0), (41.25, 33), (0, 30)], [(0, 0), (40, 0), (40, 25), (0, 25)]])
def test_a_part_drawn_on_round_numbers_is_not_told(on, outline):
    V, F = _plate(outline, 10)
    assert P.whole_grid(V.astype(np.float32).astype(float), F)[0] is None


@pytest.mark.parametrize("seed", range(40))
def test_walls_with_nothing_to_do_with_each_other_are_not_told(on, seed):
    r = np.random.default_rng([212, seed])
    p = np.round(np.array([[0, 0], [1, .1], [.9, 1], [-.1, .8]]) * r.uniform(15, 100, 2) + r.uniform(-4, 4, (4, 2)), 2)
    V, F = _plate(p, 10)
    assert P.whole_grid(V.astype(np.float32).astype(float), F)[0] is None


def test_a_corner_off_the_step_is_no_reading(on):
    V, F = _plate(L, 15)
    V = _turned(V, 3, 0.001)
    V[4, 1] += 0.0004
    assert P.whole_grid(V, F)[0] is None


def test_many_walls_are_bounded():
    r = np.random.default_rng(0)
    T = r.normal(size=(3000, 3, 3)) * 50
    assert flatstep.told(T, 0.001)["walls"] == flatstep.MANY
