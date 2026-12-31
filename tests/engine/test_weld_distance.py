"""The load weld by distance (DESIGN_WELD_DISTANCE): corners join when every two of them
lie within the step, wherever the grid's bins would fall; a chain whose ends lie further apart is left as written."""
import numpy as np

import mms2c  # noqa: F401
from mms2c import features as F


def _groups(verts, step):
    lab = F._distance_labels(np.asarray(verts, float), step)
    return [sorted(np.nonzero(lab == k)[0].tolist()) for k in np.unique(lab)]


def test_pair_across_a_bin_edge_joins():
    # 0.3 steps apart, straddling the grid's bin edge at 0.5: the bin weld leaves them apart, the distance weld joins them
    step = 1e-3
    v = [[0.49 * step, 0, 0], [0.79 * step, 0, 0], [5 * step, 0, 0]]
    assert np.round(np.array(v)[0, 0] / step) != np.round(np.array(v)[1, 0] / step)
    assert _groups(v, step) == [[0, 1], [2]]


def test_group_within_the_step_joins_as_one():
    step = 1.0
    v = [[0, 0, 0], [0.5, 0, 0], [0.25, 0.4, 0]]
    assert _groups(v, step) == [[0, 1, 2]]


def test_chain_longer_than_the_step_is_left_as_written():
    # each corner 0.6 steps from the next, the ends 1.2 apart: not one corner written twice, so none of it is joined
    step = 1.0
    v = [[0, 0, 0], [0.6, 0, 0], [1.2, 0, 0]]
    assert _groups(v, step) == [[0], [1], [2]]


def test_identical_corners_always_join():
    # (the exact weld's own case: one corner written twice the same, also inside a long chain)
    step = 1.0
    v = [[0, 0, 0], [0.6, 0, 0], [1.2, 0, 0], [1.2, 0, 0]]
    assert _groups(v, step) == [[0], [1], [2, 3]]


def test_same_at_every_scale():
    rng = np.random.default_rng(3)
    base = rng.uniform(0, 50, (400, 3))
    near = base[:60] + rng.uniform(-1, 1, (60, 3)) * 2e-4       # 60 second writes, within 0.35 of a step of 1e-3
    v = np.vstack([base, near])
    ref = _groups(v, 1e-3)
    for k in (0.1, 25.4, 1 / 16, 8):
        assert _groups(v * k, 1e-3 * k) == ref
