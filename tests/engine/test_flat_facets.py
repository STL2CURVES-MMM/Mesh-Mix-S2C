"""DESIGN_FLAT_FACETS (2026-12-25): the case's flat share tells a wall of two triangles
beside a fillet from a strip of a curve, reads a part the same at any size, and is as before with the switch off. The shapes
are made here, so the flat share is known from their own profile."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from mms2c.identify import cues  # noqa: E402


def _prism(P, flat, height):
    """A convex profile P drawn up to `height`: (V, F, the true flat share). flat[k]: whether side k (P[k] to P[k + 1]) is a
    designed wall, not a chord of an arc."""
    n = len(P)
    V = np.r_[np.c_[P, np.zeros(n)], np.c_[P, np.full(n, height)]]
    k, m = np.arange(n), (np.arange(n) + 1) % n
    fan = np.c_[np.zeros(n - 2, int), np.arange(1, n - 1), np.arange(2, n)]
    F = np.r_[np.c_[k, m, m + n], np.c_[k, m + n, k + n], fan[:, ::-1], fan + n]
    x, y = P.T
    cap = 0.5 * abs(float((x * np.roll(y, -1) - np.roll(x, -1) * y).sum()))
    side = np.linalg.norm(P[m] - P, axis=1) * height
    return V, F, float((2 * cap + side[flat].sum()) / (2 * cap + side.sum()))


def _rounded_block(a=40.0, b=30.0, r=6.0, steps=8, height=25.0):
    """A block whose four upright edges are rounded: its four walls have two triangles each."""
    P, flat = [], []
    for q, (cx, cy) in enumerate([(a - r, b - r), (r, b - r), (r, r), (a - r, r)]):
        for s in range(steps + 1):
            t = np.pi / 2 * (q + s / steps)
            P.append((cx + r * np.cos(t), cy + r * np.sin(t)))
            flat.append(s == steps)
    return _prism(np.array(P), np.array(flat), height)


def _cylinder(n=24, r=10.0, height=40.0):
    t = 2 * np.pi * np.arange(n) / n
    return _prism(np.c_[r * np.cos(t), r * np.sin(t)], np.zeros(n, bool), height)


def _share(monkeypatch, on, V, F):
    monkeypatch.setenv("DESIGN_FLAT_FACETS", "1" if on else "0")
    return cues.flats(V, F)["flat_share"]


def test_a_wall_beside_a_fillet_counts_as_flat(monkeypatch):
    V, F, truth = _rounded_block()
    assert _share(monkeypatch, True, V, F) == pytest.approx(truth, abs=1e-9)
    assert _share(monkeypatch, False, V, F) < truth - 0.3          # (as before: the four walls are left out)


def test_a_curve_s_strips_do_not(monkeypatch):
    V, F, truth = _cylinder()
    for on in (True, False):
        assert _share(monkeypatch, on, V, F) == pytest.approx(truth, abs=1e-9)


def test_a_part_reads_the_same_at_any_size(monkeypatch):
    V, F, truth = _rounded_block()
    for k in (1e-3, 0.1, 25.4, 1000.0):
        assert _share(monkeypatch, True, V * k, F) == pytest.approx(truth, abs=1e-9)


def test_off_by_default(monkeypatch):
    V, F, _ = _rounded_block()
    off = _share(monkeypatch, False, V, F)
    monkeypatch.delenv("DESIGN_FLAT_FACETS")
    assert cues.flats(V, F)["flat_share"] == off


def test_the_engine_s_own_use_of_the_test_keeps_its_floor():
    """designed_flats without `least` is what the engine's stages call: a part a thousandth of the size has no group left."""
    from mmm.fidelity import FLAT_LEAST, designed_flats
    V, F, _ = _rounded_block()
    V = V * 1e-3
    N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    A = np.linalg.norm(N, axis=1) / 2
    N = N / (2 * A)[:, None]
    group = np.unique(np.round(N, 6), axis=0, return_inverse=True)[1].reshape(-1)
    n = group.max() + 1
    assert not designed_flats(V, F, N, A, group, n).any()
    assert (designed_flats(V, F, N, A, group, n) == designed_flats(V, F, N, A, group, n, least=FLAT_LEAST)).all()
    assert designed_flats(V, F, N, A, group, n, least=(0.0, 0.0)).any()
