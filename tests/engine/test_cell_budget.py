"""The long-triangle sample budget in mmm.freeform.fit_cell (LONG_SAMPLE_BUDGET, _long_step; 2026-11-27).
00000071 mount_PETG asked for 4.6e8 samples in one cell (54.8 GiB): the samples' step comes from the cell's extent in
its own plane, their number from the triangles' area in 3D, so a cell thin in projection but not in space explodes."""
import numpy as np

import mms2c  # noqa: F401  (before numpy-heavy imports, as the engine's scripts do)
from mmm import freeform as FF
from mms2c.freeform import _long_samples


def test_the_count_is_what_long_samples_lays():
    rng = np.random.default_rng(3)
    for _ in range(40):
        tri = rng.normal(size=(3, 3)) * rng.uniform(0.5, 20)
        step = rng.uniform(0.2, 3.0)
        assert FF._long_count(tri[None], step) == len(_long_samples(tri, step))


def test_a_cell_within_the_budget_keeps_its_step():
    tri = np.array([[[0, 0, 0], [20, 0, 0], [0, 1, 0]]], dtype=float)
    assert FF._long_step(tri, 0.5)[0] == 0.5


def _wall(n_strips=20, length=20.0, height=8.0):
    """A wall standing in the x-z plane, n_strips long triangles pairs side by side along x."""
    xs = np.linspace(0, length, n_strips + 1)
    V = np.array([(x, 0.0, z) for x in xs for z in (0.0, height)])
    F = []
    for i in range(n_strips):
        a, b, c, d = 2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 3
        F += [[a, c, b], [b, c, d]]
    return V, np.array(F)


def test_a_thin_tilted_cell_fits_within_the_budget(monkeypatch):
    """A wall seen almost edge-on from its cell's plane (normal tilted 89.9 degrees from the wall's): its extent in that
    plane is thin, so the knot step is tiny, while its triangles are 8 mm tall in space. Unbounded it asks for
    hundreds of millions of samples; held to the budget it fits."""
    V, F = _wall(n_strips=200)
    t = np.radians(89.9)
    n = np.array([0.0, np.cos(t), np.sin(t)])     # (89.9 degrees from the wall's normal, the y axis)
    laid = []
    real = FF._long_samples

    def counting(tri, step):
        out = real(tri, step)
        laid.append(len(out))
        return out

    monkeypatch.setattr(FF, "_long_samples", counting)
    est = []
    real_step = FF._long_step

    def watching(tri, step, budget=None):
        est.append(FF._long_count(tri, step))
        return real_step(tri, step, budget)

    monkeypatch.setattr(FF, "_long_step", watching)
    surf = FF.fit_cell(V, F, np.arange(len(F)), n, 0.01, detail=0.8, max_ctrl=40)
    assert surf is not None
    assert max(est) > 10 * FF.LONG_SAMPLE_BUDGET, "the case must ask for far more than the budget"
    # (per attempt the laid samples are summed; attempts are at most 4)
    assert sum(laid) <= 4 * FF.LONG_SAMPLE_BUDGET
