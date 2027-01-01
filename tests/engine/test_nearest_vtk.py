"""EFF_NEAREST_VTK (2026-12-24): Surface._nearest_vtk against every (point, triangle) pair.

The known answer is brute force with the engine's own point_triangle_distance; a point's triangle is the lowest index among the
triangles within one unit of rounding (np.spacing of the largest coordinate magnitude) of the least distance, the rule the
function states. Cases: a cylinder in long strips (where a local search goes wide), a sphere whose faces keep their own copies of
their corners (a tessellation: ties across welded corners), points placed straight out from corners (every triangle at the corner
ties), and nearest() with the switch on, alone and split among threads."""
import numpy as np
import pytest

from mmm import fidelity


def brute(P, V, F):
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    unit = float(np.spacing(np.abs(V).max()))
    m = len(P)
    dd, _ = fidelity.point_triangle_distance(np.repeat(P, len(F), axis=0), np.tile(A, (m, 1)), np.tile(B, (m, 1)), np.tile(C, (m, 1)))
    dd = dd.reshape(m, len(F))
    least = dd.min(axis=1)
    low = np.argmax(dd <= (least + unit)[:, None], axis=1)
    return least, low, unit


def strips(n=64, r=10.0, length=65.0):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ring = np.c_[r * np.cos(a), r * np.sin(a)]
    V = np.vstack([np.c_[ring, np.zeros(n)], np.c_[ring, np.full(n, length)]])
    F = np.array([t for i in range(n) for t in ([i, (i + 1) % n, n + (i + 1) % n], [i, n + (i + 1) % n, n + i])], dtype=np.int64)
    return V, F


def unwelded_sphere():
    trimesh = pytest.importorskip("trimesh")
    s = trimesh.creation.icosphere(subdivisions=2, radius=12.0)
    V0, F0 = np.asarray(s.vertices, dtype=np.float64), np.asarray(s.faces, dtype=np.int64)
    return V0[F0].reshape(-1, 3), np.arange(3 * len(F0), dtype=np.int64).reshape(-1, 3), V0


def check(S, P, V, F):
    least, low, unit = brute(P, V, F)
    guess = np.zeros(len(P), dtype=np.int64)   # a poor guess: the answer must not lean on it
    d, t = S._nearest_vtk(P, guess)
    assert np.abs(d - least).max() <= unit
    assert (t == low).all(), f"{int((t != low).sum())} of {len(P)} not the lowest tied triangle"
    return d, t


def test_long_strips_against_every_pair():
    V, F = strips()
    rng = np.random.default_rng(5)
    m = 3000
    ang = rng.uniform(0, 2 * np.pi, m)
    rad = 10 + rng.normal(0, 0.05, m) * np.where(rng.random(m) < 0.8, 1.0, 40.0)
    P = np.c_[rad * np.cos(ang), rad * np.sin(ang), rng.uniform(-3, 68, m)]
    S = fidelity.Surface(V, F, 0.25, np.random.default_rng(0))
    check(S, P, V, F)


def test_corners_of_an_unwelded_sphere_go_to_the_lowest_triangle():
    V, F, V0 = unwelded_sphere()
    S = fidelity.Surface(V, F, 0.5, np.random.default_rng(0))
    rng = np.random.default_rng(6)
    out = V0 * (1.0 + rng.uniform(0.001, 0.2, (len(V0), 1)))      # straight out from every corner: all its triangles tie
    near = V[rng.integers(0, len(V), 1500)] + rng.normal(0, 0.3, (1500, 3))
    d, t = check(S, np.vstack([out, near]), V, F)
    corners = V[F[t[:len(V0)]]]                                   # each such point's triangle has that corner
    assert (np.abs(corners - V0[:, None, :]).max(axis=2) == 0).any(axis=1).all()


def test_nearest_with_the_switch_on_alone_and_split(monkeypatch):
    V, F = strips(48)
    rng = np.random.default_rng(8)
    m = 24_000                                                   # over NEAREST_SPLIT_MIN: shared among threads
    ang = rng.uniform(0, 2 * np.pi, m)
    P = np.c_[(10 + rng.normal(0, 0.5, m)) * np.cos(ang), (10 + rng.normal(0, 0.5, m)) * np.sin(ang), rng.uniform(0, 65, m)]
    monkeypatch.setattr(fidelity, "_NEAREST_VTK", True)
    S = fidelity.Surface(V, F, 0.25, np.random.default_rng(0))
    d_split, t_split = S.nearest(P, exact_above=0.0)
    S1 = fidelity.Surface(V, F, 0.25, np.random.default_rng(0))
    S1.workers = 1
    monkeypatch.setattr(fidelity, "_NEAREST_SPLIT", False)
    d_one, t_one = S1.nearest(P, exact_above=0.0)
    assert np.array_equal(d_split, d_one) and np.array_equal(t_split, t_one)
    least, low, unit = brute(P[:4000], V, F)
    assert np.abs(d_one[:4000] - least).max() <= unit and (t_one[:4000] == low).all()
    monkeypatch.setattr(fidelity, "_NEAREST_VTK", False)
    d_off, _t_off = fidelity.Surface(V, F, 0.25, np.random.default_rng(0)).nearest(P[:4000], exact_above=0.0)
    size = float(np.linalg.norm(V.max(0) - V.min(0)))
    assert np.abs(d_off - least).max() <= 1e-12 * size          # the pieces, as before: exact to the part's rounding


def test_an_empty_call():
    V, F = strips(8)
    S = fidelity.Surface(V, F, 0.25, np.random.default_rng(0))
    d, t = S._nearest_vtk(np.zeros((0, 3)), np.zeros(0, dtype=np.int64))
    assert d.shape == (0,) and t.shape == (0,)


def test_without_vtk_the_switch_falls_back_to_the_pieces_and_says_so_once(monkeypatch, capsys):
    import sys
    V, F = strips(24)
    rng = np.random.default_rng(9)
    m = 3000
    ang = rng.uniform(0, 2 * np.pi, m)
    P = np.c_[(10 + rng.normal(0, 0.5, m)) * np.cos(ang), (10 + rng.normal(0, 0.5, m)) * np.sin(ang), rng.uniform(0, 65, m)]
    monkeypatch.setattr(fidelity, "_NEAREST_VTK", False)                       # the pieces' answers, whatever the default
    d_off, t_off = fidelity.Surface(V, F, 0.25, np.random.default_rng(0)).nearest(P, exact_above=0.0)
    capsys.readouterr()
    monkeypatch.setitem(sys.modules, "vtkmodules.vtkCommonDataModel", None)   # an import of it now fails, as in a bundle without vtk
    monkeypatch.setattr(fidelity, "_VTK_STATE", [])
    monkeypatch.setattr(fidelity, "_NEAREST_VTK", True)
    S = fidelity.Surface(V, F, 0.25, np.random.default_rng(0))
    d1, t1 = S.nearest(P, exact_above=0.0)
    d2, t2 = S.nearest(P[::-1], exact_above=0.0)
    err = capsys.readouterr().err
    assert err.count("EFF_NEAREST_VTK is on, but vtk can't be imported here") == 1
    assert np.array_equal(d1, d_off) and np.array_equal(t1, t_off)           # the pieces' answers, bit for bit
    assert np.array_equal(d2, d_off[::-1]) and np.array_equal(t2, t_off[::-1])
    assert getattr(S, "_vtk", None) is None and fidelity._VTK_STATE == [False]


def test_with_the_switch_on_nearest_builds_no_pieces(monkeypatch):
    V, F = strips(24)
    rng = np.random.default_rng(10)
    P = V[rng.integers(0, len(V), 2000)] + rng.normal(0, 0.5, (2000, 3))
    monkeypatch.setattr(fidelity, "_NEAREST_VTK", True)
    S = fidelity.Surface(V, F, 0.25, np.random.default_rng(0))
    S.nearest(P, exact_above=0.0)
    assert S._pc is None and getattr(S, "_vtk", None) is not None
    monkeypatch.setattr(fidelity, "_NEAREST_VTK", False)
    S.nearest(P, exact_above=0.0)
    assert S._pc is not None                                                  # (the check sees pieces when they are built)
