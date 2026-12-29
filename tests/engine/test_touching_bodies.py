"""Closed bodies touching along a wall stay apart (DESIGN_TOUCH_BODIES
). Two cubes sharing a face, the face written once each way, are two bodies; a fin inside one body,
an open side, or no pair leaves today's repair; body_of gives each copy of the wall its own body; _partners_many pairs as
_partners does."""
import numpy as np
import pytest

import mms2c  # noqa: F401
from mms2c import bodies

SCALES = (0.1, 1.0, 25.4)
OFF = np.array([3.1415926, -2.7182818, 1.4142136])


def _cube(x0, s, xmin_diagonal_04=False):
    V = np.array([[x0, 0, 0], [x0 + s, 0, 0], [x0 + s, s, 0], [x0, s, 0],
                  [x0, 0, s], [x0 + s, 0, s], [x0 + s, s, s], [x0, s, s]], float)
    F = [[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6]]
    # (the face at x = x0, facing -x; its diagonal 0-7 matches the neighbour's 1-6 on the same square)
    F += [[0, 4, 7], [0, 7, 3]] if xmin_diagonal_04 else [[3, 0, 4], [3, 4, 7]]
    return V, np.array(F)


def _weld(V, F):
    u, inv = np.unique(V.round(9), axis=0, return_inverse=True)
    return u, inv.ravel()[F]


def two_cubes(k=1.0, s=10.0):
    """Cube A [0, s] and cube B [s, 2s] along x, the square at x = s written by each, once each way, on the same diagonal."""
    Va, Fa = _cube(0.0, s)
    Vb, Fb = _cube(s, s, xmin_diagonal_04=True)
    V = (np.r_[Va, Vb] + OFF) * k
    return _weld(V, np.r_[Fa, Fb + 8])


@pytest.mark.parametrize("k", SCALES)
def test_two_cubes_sharing_a_face_are_two_bodies(k):
    P, T = two_cubes(k)
    key = np.sort(T, axis=1)
    assert np.unique(key, axis=0, return_counts=True)[1].max() == 2      # (the wall is there, once each way)
    lab = bodies.touching(P, T)
    assert lab is not None
    assert sorted(np.bincount(lab).tolist()) == [12, 12]
    assert len(set(lab[:12].tolist())) == 1 and len(set(lab[12:].tolist())) == 1 and lab[0] != lab[12]


def test_no_pair_is_left_to_today():
    V, F = _cube(0.0, 10.0)
    assert bodies.touching(V, F) is None


def test_a_fin_inside_one_body_is_left_to_today():
    """A cube with a square fin inside it, written once each way, hung on one of the cube's edges: every pair lies in one body."""
    V, F = _cube(0.0, 10.0)
    # (the fin: the cube's bottom edge 0-1 and two corners half way up inside)
    V = np.r_[V, [[0.0, 5.0, 5.0], [10.0, 5.0, 5.0]]]
    fin = np.array([[0, 1, 9], [0, 9, 8]])
    T = np.r_[F, fin, fin[:, ::-1]]
    assert bodies.touching(V, T) is None


def test_an_open_side_is_left_to_today():
    P, T = two_cubes()
    assert bodies.touching(P, T[:-1]) is None


def test_body_of_gives_each_copy_its_own_body(monkeypatch):
    P, T = two_cubes()
    monkeypatch.setattr(bodies, "TOUCH", True)
    lab = bodies.body_of(P, T)
    key = np.sort(T, axis=1)
    _, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    inv = inv.ravel()
    for g in np.nonzero(cnt > 1)[0]:
        m = np.nonzero(inv == g)[0]
        assert len(set(lab[m].tolist())) == 2        # (sorted corners gave both copies one body)


def test_partners_many_pairs_as_partners():
    P, T = two_cubes()
    e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1)
    owner = np.tile(np.arange(len(T)), 3)
    key = e[:, 0] * (len(P) + 1) + e[:, 1]
    order = np.argsort(key, kind="stable")
    _, st, cnt = np.unique(key[order], return_index=True, return_counts=True)
    edges = [(list(owner[order[s:s + c]]), *e[order[s]]) for s, c in zip(st[cnt > 2], cnt[cnt > 2])]
    assert edges
    one = [[tuple(map(int, p)) for p in bodies._partners(P, T, ts, u, v)] for ts, u, v in edges]
    many = [[tuple(map(int, p)) for p in got] for got in bodies._partners_many(P, T, edges)]
    assert one == many
