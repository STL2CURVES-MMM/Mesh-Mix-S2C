"""EFF_FIT_LEAN (2026-12-30, mmm/fitting.py: _circles, _solved, _kept): the fits come out the same to the last bit, on clouds of every sort, good and hopeless. What the lean way leaves
out is scipy's outer layer, so a new scipy whose least_squares asks its solver otherwise fails here."""
import mms2c  # noqa: F401  (first, before numpy: it pins the numbers library)
import numpy as np
import pytest

from mmm import fitting
from oldway import old_way  # noqa: E402,F401  (each test turns its own switch on)


def _cloud(rng, sort):
    n = int(rng.integers(6, 700))
    a, b = rng.uniform(0, rng.uniform(.2, 6.3), n), rng.uniform(0, rng.uniform(.2, 6.3), n)
    ring = np.c_[np.cos(a), np.sin(a), 0 * a]
    out = ring * np.cos(b)[:, None] + np.outer(np.sin(b), [0, 0, 1])
    R, r = rng.uniform(3, 40), rng.uniform(.2, 3)
    X, N = {"torus": (ring * R + r * out, out), "sphere": (out * R, out), "cylinder": (ring * R + np.outer(9 * b, [0, 0, 1]), ring),
            "cone": (ring * (R + b)[:, None] + np.outer(2 * b, [0, 0, 1]), (ring * 2 - [0, 0, 1]) / np.sqrt(5)), "anything": (rng.normal(0, 5, (n, 3)), out),
            "one place": (np.zeros((n, 3)), out), "a line": (np.outer(b, [1.0, 2, 3]), ring)}[sort]
    M = np.linalg.qr(rng.standard_normal((3, 3)))[0]
    X = (X + rng.normal(0, 10.0 ** -rng.integers(1, 8), X.shape)) @ M.T + rng.uniform(-90, 90, 3)
    return X, N @ M.T, None if rng.random() < .2 else rng.uniform(.01, 1, n)


@pytest.mark.parametrize("sort", ["torus", "sphere", "cylinder", "cone", "anything", "one place", "a line"])
def test_the_lean_fits_are_the_same_to_the_last_bit(sort, monkeypatch):
    rng = np.random.default_rng(sum(map(ord, sort)))
    found = 0
    for _ in range(12):
        X, N, W = _cloud(rng, sort)
        for cls in (fitting.Plane, fitting.Sphere, fitting.Cylinder, fitting.Cone, fitting.Torus):
            got = []
            for lean in (False, True):
                monkeypatch.setattr(fitting, "FIT_LEAN", lean)
                p = cls.fit(X, N, ext=50.0, W=W)
                q = None if p is None else p.refit(X[::2], N[::2], None if W is None else W[::2])
                got.append([None if s is None else {k: np.asarray(v).tobytes() for k, v in s.__dict__.items()} for s in (p, q)])
            assert got[0] == got[1], cls.__name__
            found += got[0][0] is not None
    assert found


def test_the_solver_refuses_what_least_squares_refuses(monkeypatch):
    monkeypatch.setattr(fitting, "FIT_LEAN", True)
    assert fitting._lsq(lambda p: np.array([p[0], np.nan, 1.0]), np.zeros(2), 10) is None     # (misses that aren't numbers)
    assert fitting._lsq(lambda p: p[:1], np.zeros(2), 10) is None                              # (fewer misses than numbers sought)


def test_a_solve_looks_no_more_often_than_it_must(monkeypatch):
    """(without this the switch could stand on and do nothing)"""
    counts = []
    for lean in (False, True):
        monkeypatch.setattr(fitting, "FIT_LEAN", lean)
        seen = []
        norm = np.linalg.norm
        monkeypatch.setattr(np.linalg, "norm", lambda *a, **k: seen.append(1) or norm(*a, **k))
        X, N, W = _cloud(np.random.default_rng(1), "torus")
        fitting.Torus.fit(X, N, ext=50.0, W=W)
        monkeypatch.setattr(np.linalg, "norm", norm)
        counts.append(len(seen))
    assert counts[1] < 0.75 * counts[0]
