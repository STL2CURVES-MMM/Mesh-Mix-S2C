"""The build's fit check with DESIGN_BUILD_SURFACE (cad._inaccurate_regions): the floor of sample points a small face
gets counts for its far points and not in its shares (cad._point_counts)."""
import numpy as np

import mms2c  # noqa: F401
from mmm import cad


def test_floor_points_count_for_far_points_not_for_shares():
    # region 0: a big face, 1,000 points by area, none far; region 1: a small face, 10 points by area and 190 more from
    # the floor, 5 of its area points and 100 of its floor points far
    reg = np.r_[np.zeros(1000, int), np.ones(200, int)]
    d = np.zeros(1200)
    extra = np.zeros(1200, bool)
    extra[1010:] = True
    d[1000:1005] = 1.0
    d[1010:1110] = 1.0
    w, cnt, n_near, n_far, n_far_w = cad._point_counts(reg, d, 0.5, 0.8, extra)
    assert cnt.tolist() == [1000.0, 10.0], "shares are by area: the floor's points don't count"
    assert n_near.tolist() == [0.0, 5.0]
    assert n_far.tolist() == [0.0, 105.0], "far points: every point drawn, the floor's too"
    assert n_far_w.tolist() == [0.0, 5.0]
    assert w.sum() == 1010.0, "the shell's totals are by area too"


def test_without_a_floor_every_point_counts():
    reg = np.array([0, 0, 1])
    d = np.array([0.0, 1.0, 0.6])
    w, cnt, n_near, n_far, n_far_w = cad._point_counts(reg, d, 0.5, 0.8)
    assert cnt.tolist() == [2.0, 1.0] and n_near.tolist() == [1.0, 1.0] and n_far.tolist() == [1.0, 0.0]
    assert n_far_w.tolist() == n_far.tolist()
