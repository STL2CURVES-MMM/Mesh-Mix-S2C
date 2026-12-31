"""DESIGN_GRID_ONE: features.grid_noise reads the decimal grid from mmm.precision._grid.

Unrounded float32 values at |p| ~ 160 pass grid_noise's fixed window (2.5e-7 |p|) for a 0.0001 grid most of the time,
though float32 holds them only to 1.5e-5; the one reading tests each value within its own spacing and finds no grid.
A file truly rounded to 0.001 reads the same either way."""
import math

import numpy as np

from mms2c import features


def _unrounded(n=3000, lo=120.0, hi=240.0, seed=3):
    rng = np.random.default_rng(seed)
    return rng.uniform(lo, hi, (n, 3)).astype(np.float32).astype(float)


def test_fixed_steps_read_a_grid_the_floats_cannot_show(monkeypatch):
    monkeypatch.setattr(features, "GRID_ONE", False)
    assert math.isclose(features.grid_noise(_unrounded()), 1e-4 * math.sqrt(3) / 2)


def test_one_reading_finds_no_grid_there(monkeypatch):
    monkeypatch.setattr(features, "GRID_ONE", True)
    assert features.grid_noise(_unrounded()) == 0.0


def test_a_true_grid_reads_the_same_both_ways(monkeypatch):
    rng = np.random.default_rng(5)
    P = (np.round(rng.uniform(-60.0, 60.0, (3000, 3)) / 1e-3) * 1e-3).astype(np.float32).astype(float)
    T = np.arange(3000).reshape(-1, 3)
    monkeypatch.setattr(features, "GRID_ONE", False)
    off = features.grid_noise(P, T)
    monkeypatch.setattr(features, "GRID_ONE", True)
    on = features.grid_noise(P, T)
    assert math.isclose(off, 1e-3 * math.sqrt(3) / 2) and math.isclose(on, off)
