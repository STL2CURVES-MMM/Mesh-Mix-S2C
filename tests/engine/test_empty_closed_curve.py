"""A closed curve asked about no points at all must answer with none. FITPACK refuses it as "Invalid input data", and on a
closed pipe that ended a whole conversion: straightening a border found no free triangles near it (test part 11's nut.stl)."""
import numpy as np

from mmm.sweep import ProfileCurve


def _circle(n=40):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.c_[np.cos(t), np.sin(t)] * 10


def test_no_points_on_a_closed_curve_gives_no_points():
    c = ProfileCurve(_circle(), 0.01, closed=True)
    assert c.closed
    assert c.at(np.zeros(0)).shape == (0, c.dim)
    assert c.at(np.array([0.25])).shape == (1, c.dim)


def test_an_open_curve_answers_the_same():
    c = ProfileCurve(_circle(), 0.01, closed=False)
    assert c.at(np.zeros(0)).shape[0] == 0
