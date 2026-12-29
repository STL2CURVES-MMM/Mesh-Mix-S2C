"""(2026-12-25; DESIGN_GRID_SHIFT, off by default): a binary file whose numbers were rounded to a
coarser step before the mesh was moved is read as that, per axis (precision._moved_grid); a file with no such step isn't
given one; switched off nothing changes."""
import math

import numpy as np
import pytest

import mms2c  # noqa: F401
from mmm import precision as P


def _points(n=2000, seed=0, size=60.0):
    """Corners of a round part: no two coordinates on round numbers."""
    rng = np.random.default_rng(seed)
    a, h = rng.uniform(0, 2 * np.pi, n), rng.uniform(0, 15.0, n)
    return np.c_[size / 2 * np.cos(a), size / 2 * np.sin(a), h]


def _f32(V):
    return np.asarray(V, np.float32).astype(np.float64)


def _far(V, out=(1500.0, 1100.0, 0.0), back=(-1391.123456, -893.654321, 0.0)):
    """Stored as float32 far out, where its step is 2^-13, then moved back and stored again (test part 1's case)."""
    return _f32(_f32(V + np.asarray(out)) + np.asarray(back))


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setattr(P, "GRID_SHIFT", True)


def test_a_mesh_stored_far_out_and_moved_back_is_read_at_the_step_it_was_rounded_to(on):
    V = _far(_points())
    w = P.read_writer(V)
    top = float(np.abs(V).max())
    assert "before the mesh was moved" in w.kind
    assert w.u(top) == pytest.approx(2.0 ** -14)                         # half of 2^-13, x and y
    assert w.floor_terms(top) == pytest.approx(math.sqrt(2) * 2.0 ** -14, rel=1e-3)     # z wasn't rounded
    # (the floor bounds what the writing did, checked against the design itself)
    err = np.linalg.norm(V - (_points() + np.array([1500 - 1391.123456, 1100 - 893.654321, 0.0])), axis=1)
    assert err.max() <= w.floor_terms(top) * 1.15 and err.max() > 0.6 * w.floor_terms(top)
    assert P.of_mesh(V, np.zeros((0, 3), int), [], writer=w).floor() == pytest.approx(w.floor_terms(top))


def test_switched_off_the_same_mesh_reads_as_before(monkeypatch):
    V = _far(_points())
    monkeypatch.setattr(P, "GRID_SHIFT", False)
    w = P.read_writer(V)
    assert w.length == 0.0 and w.u_abs == 0.0 and "moved" not in w.kind


@pytest.mark.parametrize("seed", range(20))
def test_a_float32_mesh_without_a_step_is_not_given_one(on, seed):
    V = _f32(_points(seed=seed) + np.random.default_rng(seed).uniform(-200, 200, 3))
    assert P._moved_grid(V) is None


def test_a_decimal_rounding_moved_afterwards_is_read_too(on):
    V = _f32(np.round(_points(), 3) + np.array([0.00037, 0.00012, -0.00041]))
    axes = P._moved_grid(V)
    assert [a["step"] for a in axes] == pytest.approx([1e-3] * 3)
    assert [a["shift"] for a in axes] == pytest.approx([0.00037, 0.00012, -0.00041], abs=1e-5)


def test_a_grid_at_zero_is_left_to_the_readers_that_know_it(on):
    assert P._moved_grid(_f32(np.round(_points(), 3))) is None
    assert P._moved_grid(np.round(_points() * 2 ** 13) / 2 ** 13) is None


def test_one_corner_off_the_step_is_no_rounding(on):
    """(a mesh cut or mended after its rounding: the new corner was never rounded, so the step isn't this file's floor)"""
    V = _far(_points())
    V[7] += 5e-5
    assert P._moved_grid(_f32(V)) is None


def test_a_design_on_round_numbers_with_a_few_finer_ones_is_no_rounding(on):
    # (values on 0.01 but for one in ten on 0.001: the coarser places are the designer's, the few others make no grid)
    rng = np.random.default_rng(5)
    x = np.round(rng.uniform(0, 100, 3000), 2)
    x[::10] = np.round(rng.uniform(0, 100, 300), 3)
    a = P._axis_step(_f32(x + 0.0031))
    assert a is None or a["step"] < 1e-3 * 0.99


def test_too_few_values_say_nothing(on):
    assert P._moved_grid(_far(_points(n=100))) is None


def test_the_length_is_carried_where_a_mesh_is_placed_and_joined(on):
    V = _far(_points())
    w = P.read_writer(V)
    top = float(np.abs(V).max())
    M = np.eye(4)
    M[:3, :3] *= 0.5
    p = P.placed(w, 2.0, M, top)
    assert p.floor_terms(top) == pytest.approx(max(w.floor_terms(top), float(np.spacing(np.float32(top)))))
    plain = P.Writer("text", False, False, 0.0, 1e-3)
    both = P.loosest([("a", w), ("b", plain)])
    assert both.floor_terms(top) == pytest.approx(math.sqrt(3) * 1e-3)
    assert P.loosest([("a", w), ("b", w)]).floor_terms(top) == pytest.approx(w.floor_terms(top))
