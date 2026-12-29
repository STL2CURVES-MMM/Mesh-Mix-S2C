"""DESIGN_STRADDLE_FILE (features._absorb_straddlers, 2026-12-28): a flat the mesh states joins a neighbouring patch only if the
corners inside it lie on that surface within what the file states. ABC 00001187: a flat 0.2 wide, its far corners 0.004 off a cylinder of 5, was given to it."""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from mms2c import features as F  # noqa: E402

R, WIDE, LONG = 5.0, 0.2016, 205.0


def _bar(n=84, foot=-14.0, top=-2.0, wide=WIDE):
    """The strip and the flat as that file's mesh has them, on a bar along X, every other side flat. Convex, so each triangle is turned outwards."""
    at = lambda q, r=R: np.array([r * np.cos(np.radians(q)), r * np.sin(np.radians(q))])
    a, b, c = at(foot), at((foot + top) / 2), at(top)
    way = np.array([-np.sin(np.radians(top)), np.cos(np.radians(top))])
    m, e = c + way * wide / 2, c + way * wide
    p, q = np.array([-5.0, e[1]]), np.array([-5.0, a[1]])
    x = np.linspace(0.0, LONG, n + 1)
    V, F = [], []

    def row(xs, yz):
        V.extend([[u, *yz] for u in np.atleast_1d(xs)])
        return list(range(len(V) - len(np.atleast_1d(xs)), len(V)))
    A, C, E = row(x, a), row(x, c), row(x, e)
    M = row((x[1:] + x[:-1]) / 2, m)
    inner = 0.4 * (x[1] - x[0])
    B = row([0.0, inner, LONG - inner, LONG], b)
    Pp, Q = row([0.0, LONG], p), row([0.0, LONG], q)
    for i, j, u, v in ((0, 1, B[0], B[1]), (n, n - 1, B[3], B[2])):         # (the ends of the strip, where the middle row is)
        F += [(A[i], A[j], v), (A[i], v, u), (u, v, C[i]), (C[i], v, C[j]), (v, A[j], C[j])]
    for i in range(1, n - 1):
        F += [(A[i], A[i + 1], C[i + 1]), (A[i], C[i + 1], C[i])]
    for side in (C, E):                                                    # (the flat, with a row of corners along its middle)
        F += [(side[i], side[i + 1], M[i]) for i in range(n)] + [(side[i + 1], M[i + 1], M[i]) for i in range(n - 1)]
    F += [(C[0], M[0], E[0]), (C[n], M[n - 1], E[n])]
    for side, far in ((E, Pp), (A, Q)):
        F += [(side[i], side[i + 1], far[0]) for i in range(n)] + [(side[n], far[0], far[1])]
    F += [(Pp[0], Pp[1], Q[1]), (Pp[0], Q[1], Q[0])]
    for k, i, u in ((0, 0, B[0]), (1, n, B[3])):
        F += [(Q[k], A[i], u), (Q[k], u, C[i]), (Q[k], C[i], E[i]), (Q[k], E[i], Pp[k])]
    V, F = np.array(V), np.array(F)
    T = V[F]
    out = (np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]) * (T.mean(1) - [LONG / 2, 0.0, -0.5])).sum(1) > 0
    F[~out] = F[~out][:, ::-1]
    V = np.asarray(V, np.float32).astype(float)              # (as an STL writes them, joined where they are the same)
    _, first, inv = np.unique(V, axis=0, return_index=True, return_inverse=True)
    return V[first], inv.reshape(-1)[F].astype(np.int64)


def _after(on, monkeypatch, leave, move=0.0, seed=0):
    """The bar's strip as a cylinder of ours that lacks the facets leave() picks, then the step: (mesh, the facets left out, the patch after it)"""
    monkeypatch.setattr(F, "STRADDLE_FILE", on)
    monkeypatch.setattr(F, "_mesh_tol", F.TOL)
    V, T = _bar()
    mesh = F.Mesh(V + np.random.default_rng(seed).uniform(-move, move, V.shape), T)
    far = np.array([np.abs(np.hypot(*mesh.pts[v][:, 1:].T) - R).max() for v in mesh.fverts])
    strip = np.flatnonzero((far < 1e-5 + 2 * move) & (np.abs(mesh.fn[:, 0]) < 0.5))
    out = leave(mesh, strip)
    cyl = F.Revolved(np.zeros(3), np.array([1.0, 0.0, 0.0]), line=(R, 0.0))
    monkeypatch.setattr(F, "_loose", True)             # (a strip that turns 12 degrees is a patch of its own only where its surface is known already)
    monkeypatch.setattr(F, "_anchored", True)
    patch = F._feature(mesh, cyl, np.setdiff1d(strip, out), True)
    monkeypatch.setattr(F, "_loose", False)
    monkeypatch.setattr(F, "_anchored", False)
    assert patch is not None
    got = F._absorb_straddlers(mesh, [patch])
    return mesh, out, got[0]


def _flat(mesh, strip):
    (f,) = [i for i in range(len(mesh.farea)) if len(mesh.ftris[i]) == 336]
    return np.array([f])


@pytest.mark.parametrize("on", [False, True], ids=["off", "on"])
def test_a_flat_beside_a_cylinder_is_not_given_to_it(on, monkeypatch):
    mesh, out, got = _after(on, monkeypatch, _flat)
    assert (out[0] in got.facets) is (not on)


def _a_strip(mesh, strip):
    """one of the cylinder's own narrow facets at the bar's end, where the middle row of corners is"""
    two = np.array([f for f in strip if len(mesh.ftris[f]) == 2])
    return two[[int(np.argmin(mesh.farea[two]))]]


@pytest.mark.parametrize("move", [0.0, 2e-6], ids=["as written", "rounded"])
def test_a_leftover_of_the_cylinder_itself_still_joins(move, monkeypatch):
    for on in (False, True):
        mesh, out, got = _after(on, monkeypatch, _a_strip, move)
        assert out[0] in got.facets, on


@pytest.mark.parametrize("on", [False, True], ids=["off", "on"])
def test_the_flat_is_handed_over_as_a_face_of_its_own(on, monkeypatch):
    """Left open, the cylinder grows over it at the loose tolerance before anything asks what it is."""
    from mms2c import merged
    mesh, (flat,), got = _after(on, monkeypatch, _flat)
    pieces = merged._shells_of(mesh.pts, mesh.tris)
    (seeds,) = merged.part_seeds(mesh, [got], mesh.pts, mesh.tris, pieces)
    planes = [(s, t) for s, t in seeds if s.kind == "plane"]
    if not on:
        assert not planes
        return
    (surf, tris), = planes
    assert len(tris) == 336 and set(tris.tolist()) == set(np.asarray(mesh.ftris[flat]).tolist())
    assert surf.distance(mesh.pts[mesh.fverts[flat]]).max() < 1e-5 and surf.on_design


def test_only_a_flat_with_corners_of_its_own_inside_is_kept(monkeypatch):
    """The same flat without its middle row: every corner on its border, as a chord of a curved wall has them, however many (the critic's ovals; on f05, a strip
    of one round and a sliver of the next). It goes as before."""
    real = F._inner_corners
    mesh, (flat,), got = _after(True, monkeypatch, _flat)
    assert len(real(mesh, flat)) == 84 and flat not in got.facets
    monkeypatch.setattr(F, "_inner_corners", lambda mesh, f: real(mesh, f)[:0])
    mesh, (flat,), got = _after(True, monkeypatch, _flat)
    assert flat in got.facets and not mesh.__dict__["kept_flats"]


def test_the_corners_inside_a_facet():
    V = np.array([[0, 0, 0], [2, 0, 0], [2, 2, 0], [0, 2, 0], [1, 1, 0], [1, 0, -1.0]], float)
    F_ = np.array([[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [1, 0, 5]])
    mesh = F.Mesh(V, F_)
    square = max(range(len(mesh.farea)), key=lambda f: len(mesh.ftris[f]))
    assert mesh.pts[F._inner_corners(mesh, square)].tolist() == [[1.0, 1.0, 0.0]]
    assert all(len(F._inner_corners(mesh, f)) == 0 for f in range(len(mesh.farea)) if f != square)
