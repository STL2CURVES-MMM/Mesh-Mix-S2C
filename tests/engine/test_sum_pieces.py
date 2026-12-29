"""DESIGN_SUM_PIECES (2026-12-26): a long matrix product is summed in fixed pieces, so its last digits
depend neither on the library's threads nor on its block length, and the places where a decision reads one go through that sum."""
import os
import subprocess
import sys
from types import SimpleNamespace

import numpy as np
import pytest

import mms2c  # noqa: F401
from mms2c import features, freeform, longsum, screws, workers
from mmm import cad, fitting, pipeline, quadface, sweep

RNG = np.random.default_rng(3)


class Watched(np.ndarray):
    """An array that notes how many rows each product of it sums."""
    seen = []

    def __matmul__(self, other):
        Watched.seen.append(self.shape[-1])
        return np.asarray(self) @ np.asarray(other)


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setattr(longsum, "SUM_PIECES", True)


def test_off_is_the_plain_product(monkeypatch):
    monkeypatch.setattr(longsum, "SUM_PIECES", False)
    A = RNG.random((40_000, 6))
    assert np.array_equal(longsum.product(A.T, A), A.T @ A)


@pytest.mark.parametrize("n", [1, 255, 256, 257, 511, 512, 513, 5_000, 40_001])
def test_the_library_never_sees_a_long_sum(on, n):
    A = RNG.random((n, 6))
    for a, b in ((A.T, A), (A.T, A[:, 0]), (A[:, 0], A), (A[:, 0], A[:, 1])):
        Watched.seen = []
        got = longsum.product(a.view(Watched), b)
        assert max(Watched.seen) <= longsum.PIECE and sum(Watched.seen) == n
        assert np.shape(got) == np.shape(a @ b) and np.allclose(got, a @ b, rtol=1e-12, atol=0)


def test_one_answer_at_every_number_of_threads():
    """(the plain product gives several here on a machine of many cores)"""
    code = ("import hashlib, numpy as np; from mms2c.longsum import product; r = np.random.default_rng(1); h = hashlib.md5()\n"
            "for n in (300, 9001, 40003, 120001):\n    A = r.random((n, 6)); h.update(product(A.T, A).tobytes()); h.update(np.float64(product(A[:, 0], A[:, 1])).tobytes())\n"
            "print(h.hexdigest())")
    got = set()
    for t in ("1", "3", "8", None):
        env = {k: v for k, v in os.environ.items() if k != "OPENBLAS_NUM_THREADS"} | {"DESIGN_SUM_PIECES": "1"} | ({"OPENBLAS_NUM_THREADS": t} if t else {})
        got.add(subprocess.run([sys.executable, "-s", "-c", code], env=env, capture_output=True, text=True, check=True).stdout.strip())
    assert len(got) == 1


def _round(n=700, slope=0.0):
    """Points and normals of a cylinder (slope 0) or a cone round z."""
    t, z = RNG.uniform(0, 2 * np.pi, n), RNG.uniform(1, 9, n)
    r = 5 + slope * z
    N = np.c_[np.cos(t), np.sin(t), np.full(n, -slope)] / np.hypot(1, slope)
    return np.c_[r * np.cos(t), r * np.sin(t), z], N


P0, N0 = _round()
P1, N1 = _round(slope=0.4)
W = np.ones(len(P0))
PLACES = {
    "motion": (screws, lambda: screws.motion(P0, N0, W)),
    "fit_motion": (sweep, lambda: sweep.fit_motion(P1, N1)),
    "fit_taper": (sweep, lambda: sweep.fit_taper(P1, N1)),
    "_cone": (features, lambda: features._cone(N1, P1)),
    "_extruded_share": (pipeline, lambda: pipeline._extruded_share(P0, N0, W)),
    "axis_from_normals": (fitting, lambda: fitting.Cylinder.axis_from_normals(N0)),
    "_fit_from_normals": (fitting, lambda: fitting.Cone._fit_from_normals(P1, N1, None)),
    "_radius_sigma": (cad, lambda: cad._radius_sigma(SimpleNamespace(d=np.array([0, 0, 1.0]), a=np.zeros(3), r=5.0), P0)),
    "curve_fit": (quadface, lambda: quadface.curve_fit(np.linspace(0, 1, 700), P0, np.r_[[0] * 4, 0.25, 0.5, 0.75, [1] * 4].astype(float), P0[0], P0[-1])),
    "numbers": (workers, workers.numbers),
    "_bases": (freeform, lambda: freeform._bases(P0, N0, W, P0)),
}


@pytest.mark.parametrize("place", PLACES)
def test_the_places_sum_through_it(monkeypatch, place):
    module, run = PLACES[place]
    lengths = []

    def noted(a, b):
        lengths.append(b.shape[0])
        return longsum.product(a, b)

    monkeypatch.setattr(module, "product", noted)
    run()
    assert lengths and max(lengths) > longsum.PIECE


def test_the_guard_of_the_workers_still_tells_one_number(on):
    assert workers.numbers() == workers.numbers()
