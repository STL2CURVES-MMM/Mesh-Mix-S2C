"""The freeform cells' loops done over arrays give the answers the loops gave (2026-12-29, EFF_SMOOTH_ARRAYS and
EFF_SMOOTH_NEAR, speed only). What could differ: which of two equally near seeds a triangle goes to, a middle shared by two
triangles, a surface that folds back, a nearest place on the rim, a matrix that can't be solved."""
import os
import re
import sys

import numpy as np
import pytest
from scipy import sparse

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from mmm import cad, freeform, smooth, smootharrays  # noqa: E402


def _grid(n, squash=1.0):
    """A flat square of 2 n n triangles: (V, F, middles, neighbours). Its steps are whole numbers, so ties are everywhere."""
    x, y = np.meshgrid(np.arange(n + 1.0), np.arange(n + 1.0), indexing="ij")
    V = np.stack([x.ravel() * 3 * squash, y.ravel() * 3, 0 * x.ravel()], 1)
    a = (np.arange(n)[:, None] * (n + 1) + np.arange(n)).ravel()
    F = np.concatenate([np.c_[a, a + n + 1, a + 1], np.c_[a + n + 1, a + n + 2, a + 1]])
    at = {}
    for f, t in enumerate(F.tolist()):
        for k in range(3):
            at[t[k], t[(k + 1) % 3]] = f
    nb = np.array([[at.get((t[(k + 1) % 3], t[k]), -1) for k in range(3)] for t in F.tolist()])
    return V, F, V[F].mean(1), nb


def _both(monkeypatch, name, run):
    got = []
    for on in (False, True):
        monkeypatch.setattr(freeform, name, on)
        got.append(run())
    return got


def _same(a, b):
    return len(a) == len(b) and all(np.array_equal(x, y) for x, y in zip(a, b))


@pytest.mark.parametrize("k", [2, 3, 5])
def test_ties_go_where_the_heap_sent_them(monkeypatch, k):
    _, F, cen, nb = _grid(14)
    rng = np.random.default_rng(3)
    asked = []
    real = smootharrays.Walk.nearest

    def nearest(self, seeds):
        got = real(self, seeds)
        asked.append(got is not None)
        return got

    monkeypatch.setattr(smootharrays.Walk, "nearest", nearest)
    for _ in range(4):
        faces = rng.permutation(len(F))[:len(F) - 40]       # (holes, and pieces nothing reaches)
        old, new = _both(monkeypatch, "ARRAYS", lambda: freeform._geodesic_split(faces, cen, nb, k))
        assert _same(old, new)
        seeds = rng.choice(faces, k, replace=False)
        old, new = _both(monkeypatch, "ARRAYS", lambda: freeform.seeded_partition(faces, seeds, cen, nb))
        assert _same(old, new)
        old, new = _both(monkeypatch, "ARRAYS", lambda: freeform._components(faces, nb))
        assert _same(old, new)
    assert len(asked) == 8 and all(asked)


def test_two_triangles_with_one_middle_are_left_to_the_old_loop(monkeypatch):
    _, F, cen, nb = _grid(6)
    cen[1::3] = cen[nb[1::3].max(axis=1)]
    assert not smootharrays.Walk(np.arange(len(F)), cen, nb).ready
    old, new = _both(monkeypatch, "ARRAYS", lambda: freeform._geodesic_split(np.arange(len(F)), cen, nb))
    assert _same(old, new)


def _surface(point, n=9):
    """A cell's surface with these control points: point(u, v) at the parameters' own control values, over 0..10 each way."""
    t = freeform._knots(n, 0.0, 10.0)
    g = (t[1:-3] + t[2:-2] + t[3:-1]) / 3
    u, v = np.meshgrid(g, g, indexing="ij")
    return freeform.FreeformSurface(np.zeros(3), np.array([0, 0, 1.0]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), t, t, point(u, v), 0.0)


def _round(u, v):
    return np.stack([u, v, 0.03 * (u - 5) ** 2 + 0.02 * v * u / 5], 2)


def test_a_foot_is_opencascades_to_the_last_digits(monkeypatch):
    s = _surface(_round)
    rng = np.random.default_rng(0)
    q = rng.uniform(1, 9, (200, 2))
    P = s.evaluate(q[:, 0], q[:, 1]) + rng.normal(0, 0.05, (200, 3))
    P[:20] = s.evaluate(q[:20, 0], q[:20, 1])       # (on the surface, where a short last step would show in full)
    old, new = _both(monkeypatch, "NEAR", lambda: s.distance(P))
    assert np.abs(old - new).max() < 1e-12
    assert smootharrays.feet(s, P)[1].mean() > 0.9


def test_a_place_on_the_rim_is_left_to_opencascade(monkeypatch):
    s = _surface(_round)
    P = np.array([[-1.0, 5, 1], [11, 5, 1], [5, -2, 0], [-1, -1, 0]])
    assert not smootharrays.feet(s, P)[1].any()
    old, new = _both(monkeypatch, "NEAR", lambda: s.distance(P))
    assert np.array_equal(old, new)


def test_a_surface_that_folds_back_is_measured_to_its_near_side(monkeypatch):
    # (from the point's own place in the plane Newton's walk ends on the lower sheet; the upper one, folded back over it, is nearer)
    def folded(u, v):
        return np.stack([np.where(u < 6, u, 12 - u), v, np.where(u < 6, 0 * u, (u - 6) * 0.5)], 2)

    s = _surface(folded, 14)
    x, y = np.meshgrid(np.linspace(3, 5.5, 12), np.linspace(2, 8, 5))
    P = np.concatenate([np.c_[x.ravel(), y.ravel(), np.full(x.size, h)] for h in (0.05, 0.6, 1.2)])
    d, proven = smootharrays.feet(s, P)
    old, new = _both(monkeypatch, "NEAR", lambda: s.distance(P))
    assert np.abs(old - new).max() < 1e-12
    wrong = np.abs(d - old) > 1e-6
    assert wrong.any() and not proven[wrong].any()


def test_one_factoring_gives_the_three_solves_digits():
    rng = np.random.default_rng(5)
    A = sparse.random(300, 80, 0.08, random_state=5) + sparse.eye(300, 80)
    M, rhs = (A.T @ A).tocsc(), rng.normal(size=(80, 3))
    old = np.column_stack([freeform.spsolve(M, rhs[:, k]) for k in range(3)])
    assert np.array_equal(old, freeform._solve_three(M, rhs))
    M = sparse.csc_matrix(np.diag([1.0, 0.0, 2.0]))     # (no answer: nothing is raised, and fit_cell sees numbers that aren't)
    with pytest.warns(Warning):
        assert not np.isfinite(freeform._solve_three(M, np.ones((3, 3)))).all()


def test_the_cage_moves_by_less_than_a_files_step(monkeypatch):
    n = 40
    line = sparse.diags([-np.ones(n - 1), 2.01 * np.ones(n), -np.ones(n - 1)], [-1, 0, 1])
    A = sparse.kronsum(line, line).tocsr()
    rhs = np.random.default_rng(2).normal(size=(n * n, 3))
    got = []
    for on in (False, True):
        monkeypatch.setattr(smooth, "NEAR", on)
        got.append(smooth._solve(A, rhs, rhs))
    assert np.abs(got[0] - got[1]).max() < 1e-10


def test_the_same_file_from_a_whole_shell(monkeypatch, tmp_path):
    """A ball pressed out of shape, through the CAD way's cells: the saved file is the same, character for character."""
    from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
    from mmm import meshio
    from mmm.report import NULL
    a, b = np.meshgrid(np.linspace(0, np.pi, 25)[1:-1], np.arange(20) * np.pi / 10, indexing="ij")
    D = np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a)], 2).reshape(-1, 3)
    D = np.concatenate([D, [[0, 0, 1.0], [0, 0, -1.0]]])
    V = D * (20 + 2 * np.sin(2 * D[:, 0] + 1) + 1.5 * np.cos(3 * D[:, 1]))[:, None]
    i = np.arange(22)[:, None] * 20 + np.arange(20)
    j = np.arange(22)[:, None] * 20 + (np.arange(20) + 1) % 20
    r, t, o = np.arange(20), (np.arange(20) + 1) % 20, 22 * 20
    F = np.concatenate([np.c_[i.ravel(), i.ravel() + 20, j.ravel()], np.c_[j.ravel(), i.ravel() + 20, j.ravel() + 20],
                        np.c_[np.full(20, len(V) - 2), r, t], np.c_[np.full(20, len(V) - 1), o + t, o + r]])
    files, checks = [], []
    real = cad._pcurve_stray
    for on in (False, True):
        for m, name in ((freeform, "ARRAYS"), (cad, "_SMOOTH_ARRAYS")):
            monkeypatch.setattr(m, name, on)
        cad._cache["clean"].clear()
        count = []
        monkeypatch.setattr(cad, "_pcurve_stray", lambda *x, **k: count.append(1) or real(*x, **k))
        shell = cad.build_freeform_shell(meshio.Shell(V.copy(), F.copy()), 0.3, NULL)
        w = STEPControl_Writer()
        w.Transfer(shell, STEPControl_AsIs)
        path = str(tmp_path / f"{on}.step")
        w.Write(path)
        text = open(path).read()
        # (the part's name aside: OpenCascade numbers what one process writes, after whatever name the last file had)
        files.append(re.sub(r"PRODUCT\('.*?','.*?'", "PRODUCT(", re.sub(r"translator [\d.]+ \d+", "", text[text.index("DATA;"):])))
        checks.append(len(count))
    assert files[0] == files[1]
    assert checks[1] < checks[0]        # (a border was drawn again, and with fewer measurings)
