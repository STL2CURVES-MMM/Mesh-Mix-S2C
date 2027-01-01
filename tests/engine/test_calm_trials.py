"""The calm net's trials reckoned before they are solved (EFF_CALM_TRIALS, mmm/calmtrial.py): the same crosses to the last bit, for a fraction of the solves."""
import numpy as np
import pytest

import mms2c  # noqa: F401
from mmm import calmnet, calmtrial
from test_calm_net import ball, can, ring
from oldway import old_way  # noqa: E402,F401  (each test turns its own switch on)


def frame(k=2, n=6):
    """a flat square frame of blocks with k x k holes: a body with holes, all its edges sharp"""
    m = 2 * k + 1
    full = np.array([[not (i % 2 and j % 2) for j in range(m)] for i in range(m)])
    full = np.kron(full, np.ones((n // 2, n // 2), bool))
    a = len(full)
    at = lambda i, j, z: (i * (a + 1) + j) * 2 + z      # noqa: E731
    quads = []
    for i in range(a):
        for j in range(a):
            if not full[i, j]:
                continue
            quads += [(at(i, j, 1), at(i + 1, j, 1), at(i + 1, j + 1, 1), at(i, j + 1, 1)), (at(i, j, 0), at(i, j + 1, 0), at(i + 1, j + 1, 0), at(i + 1, j, 0))]
            for di, dj, p, q in ((-1, 0, (i, j + 1), (i, j)), (1, 0, (i + 1, j), (i + 1, j + 1)), (0, -1, (i, j), (i + 1, j)), (0, 1, (i + 1, j + 1), (i, j + 1))):
                u, v = i + di, j + dj
                if not (0 <= u < a and 0 <= v < a and full[u, v]):
                    quads.append((at(*p, 0), at(*q, 0), at(*q, 1), at(*p, 1)))
    Q = np.array(quads)
    F = np.vstack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
    i, j, z = np.meshgrid(np.arange(a + 1), np.arange(a + 1), np.arange(2), indexing="ij")
    V = np.c_[i.ravel(), j.ravel(), 1.5 * z.ravel()].astype(float)
    used, F = np.unique(F, return_inverse=True)
    return V[used], F.reshape(-1, 3)


def crosses(V, F, on, monkeypatch):
    """(the crosses, the full solves they took)"""
    solves = [0]
    real = calmnet.Field.solve

    def solve(self, p):
        solves[0] += 1
        return real(self, p)
    with monkeypatch.context() as mp:
        mp.setattr(calmnet.Field, "solve", solve)
        mp.setattr(calmtrial, "ON", on)
        c = calmnet.CalmNet(V, F)
        # (and the way a pair closer than a quad is cancelled in any case)
        near = calmnet.calm_field(c.m, c.field, c.p, near=3 * float(np.median(c.m.len)))
    return (c.p, c.t, c.k, c.gone, *near), solves[0]


@pytest.mark.parametrize("shape", (lambda: ball(4), ring, can, frame))
def test_the_same_crosses_for_fewer_solves(shape, monkeypatch):
    V, F = shape()
    old, many = crosses(V, F, False, monkeypatch)
    new, few = crosses(V, F, True, monkeypatch)
    for a, b in zip(old, new):
        assert np.array_equal(a, b)
    assert few < many / 2


def test_what_is_reckoned_is_what_is_solved():
    """one way, one way with two loops, and one edge: against the solve itself"""
    V, F = frame()
    m = calmnet.Tri(V + np.random.default_rng(0).uniform(-1e-3, 1e-3, V.shape), F)
    p, t0 = calmnet.first_field(m)
    fl = calmnet.Field(m, t0)
    t, left, E = fl.solve(p)
    tr = calmtrial.Trials(fl)
    tr.now(t, left, E)

    def turned(q, half, s):
        q = q.copy()
        for h in half:
            q[h] += s
            q[m.twin[h]] -= s
        return q
    r = np.random.default_rng(1)
    a, b, c = (r.integers(0, 3 * m.n, k) for k in (5, 40, 1))
    A, B, C = tr.way(a, 1), tr.way(b, -1), tr.way(b, -1).back()
    for way, half, s in ((A, a, 1), (B, b, -1), (C, b, 1), (tr.edge(c[0], 1), c, 1)):
        assert tr.alone(way) == pytest.approx(fl.solve(turned(p, half, s))[2], rel=calmtrial.NEAR / 100)
        assert tr.fall(way) + E <= tr.alone(way) + 1e-9 * E         # (what is passed over without a solve can't help)
    both = tr.alone(A) + tr.alone(B) - E + tr.cross(A, B)
    assert both == pytest.approx(fl.solve(turned(turned(p, a, 1), b, -1))[2], rel=calmtrial.NEAR / 100)


def test_figures_too_close_are_solved():
    """two trials that turn the field alike are told apart by the solve, as before"""
    V, F = ring(20, 10)
    m = calmnet.Tri(V, F)
    p, t0 = calmnet.first_field(m)
    fl = calmnet.Field(m, t0)
    tr = calmtrial.Trials(fl)
    tr.now(*fl.solve(p))
    w = tr.way([0], 1)
    with pytest.raises(calmtrial.Unsure):
        tr.least([w, tr.way([0], 1)])
    with pytest.raises(calmtrial.Unsure):
        tr.helps(w, tr.alone(w))
