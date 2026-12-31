"""DESIGN_KEPT_VALUES: the corner's value from DESIGN_ORDER_FREE by itself. A joined
corner keeps the value the file wrote most often, whatever order the triangles come in; the flat merge isn't touched."""
import numpy as np

import mms2c  # noqa: F401
from mms2c import features as F

E = 1e-5
WRITES = [[0, 0, 0], [E, 0, 0], [E, 0, 0], [0, E, 0], [E, 0, 0], [0, 0, 0]]


def _fan(writes):
    """Triangles round one shared corner written as `writes`, one value a triangle."""
    a = 2 * np.pi * np.arange(len(writes) + 1) / len(writes)
    r = np.c_[np.cos(a), np.sin(a), 0 * a]
    return np.asarray([[w, r[k], r[k + 1]] for k, w in enumerate(writes)], float)


def _middle(tris3):
    """The value the shared corner ends up with."""
    v = tris3.reshape(-1, 3)
    pts, tris = F._welded(v, np.round(v / 1e-3).astype(np.int64), first=True)
    assert len(tris) == len(tris3)
    return tuple(pts[np.linalg.norm(pts, axis=1) < 0.5][0])


def test_the_value_written_most_often_in_every_order(monkeypatch):
    monkeypatch.setattr(F, "ORDER_FREE", False)
    monkeypatch.setattr(F, "KEPT_VALUES", True)
    t = _fan(WRITES)
    for s in range(6):
        assert _middle(t[np.random.default_rng(s).permutation(len(t))]) == (E, 0, 0)


def test_off_the_value_written_last_stands(monkeypatch):
    monkeypatch.setattr(F, "ORDER_FREE", False)
    monkeypatch.setattr(F, "KEPT_VALUES", False)
    t = _fan(WRITES)
    assert _middle(t) == (0, 0, 0)              # the last triangle's
    assert _middle(t[[0, 1, 2, 4, 5, 3]]) == (0, E, 0)


def test_the_flat_merge_stays_the_file_s_way(monkeypatch):
    """_by_place belongs to DESIGN_ORDER_FREE alone: with the new switch the points keep their order."""
    monkeypatch.setattr(F, "ORDER_FREE", False)
    monkeypatch.setattr(F, "KEPT_VALUES", True)
    p = np.array([[2.0, 0, 0], [1.0, 0, 0]])
    assert np.array_equal(F._by_place(p), p)
