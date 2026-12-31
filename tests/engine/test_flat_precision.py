"""The shared measurement of a mesh's precision (mmm/precision.py, 2026-12-03): it reads the file's number format and grid,
leaves the tier 1 limit, the front end's measure and the prism's accuracy as they were, and gives _cylinder_if_straight its
margin with no fixed length, at any scale. (The hand-over's flat test it once fed, merged._plane_if_flat, is deleted: the
front end's plane merge leaves it nothing to do.) The shapes are made here; no mesh is stored."""
import os
import sys
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from mms2c import merged  # noqa: E402


def _f32(P):
    return np.asarray(np.asarray(P, float).astype(np.float32), float)


def _grid(P, cols, rows):
    """Triangles of a cols x rows grid of points (row-major), two per cell, each cell its own facet."""
    tris, facets = [], []
    for r in range(rows - 1):
        for c in range(cols - 1):
            a, b, d, e = r * cols + c, r * cols + c + 1, (r + 1) * cols + c, (r + 1) * cols + c + 1
            facets.append([len(tris), len(tris) + 1])
            tris += [[a, b, e], [a, e, d]]
    return np.asarray(tris), facets


def _mesh(pieces, noise=0.0, seed=0):
    """A mesh of the given pieces [(points, cols, rows, one_facet)], plus two exactly flat 4x4 plates far away (facets of
    18 triangles each, which _flat_precision measures). Returns (mesh, list of each piece's facet numbers)."""
    rng = np.random.default_rng(seed)
    plates = []
    for z in (100.0, 120.0):
        g = np.linspace(0, 9, 4)
        X, Y = np.meshgrid(g, g)
        Q = np.c_[X.ravel() * 1.0371 + 200.1234567, Y.ravel() * 0.9913 + 0.3456789, np.full(16, z + 0.2718281)]
        if noise:
            Q[:, 2] += rng.normal(0, noise, 16)
        plates.append((Q, 4, 4, True))
    pts, tris, ftris, which = [], [], [], []
    for P, cols, rows, one in list(pieces) + plates:
        t, fac = _grid(P, cols, rows)
        base, tb = sum(len(p) for p in pts), len(tris) and sum(len(x) for x in tris)
        pts.append(_f32(P))
        tris.append(t + base)
        start = len(ftris)
        if one:
            ftris.append(np.arange(len(t)) + tb)
        else:
            ftris += [np.asarray(f) + tb for f in fac]
        which.append(np.arange(start, len(ftris)))
    mesh = SimpleNamespace(pts=np.concatenate(pts), tris=np.concatenate(tris), ftris=ftris)
    return mesh, which[:len(pieces)]


def test_the_shared_measurement_reads_the_files_format_and_grid(monkeypatch):
    from mmm import precision
    # (a flat plate on a 0.01 grid: the grid counts without DESIGN_GRID_CURVED; with it the plate has no corner on a curved
    # or slanted surface, so the grid is not the file's rounding; test_grid_curved holds that rule at three scales)
    # (DESIGN_GRID_STEP, standing on since 2026-12-25, takes the grid's place: sixteen corners 311 steps across read as drawn on
    # round numbers, no grid, which is what DESIGN_GRID_CURVED says too; so the older reading is asked with it off)
    monkeypatch.setattr(precision, "GRID_CURVED", False)
    monkeypatch.setattr(precision, "GRID_STEP", False)
    g = np.linspace(0, 9, 4)
    X, Y = np.meshgrid(g, g)
    V = np.c_[X.ravel() * 1.0371 + 0.123456, Y.ravel() * 0.9913 + 0.3456789, np.full(16, 5.2718281)]
    F, fac = _grid(V, 4, 4)
    p = precision.of_mesh(_f32(V), F, [np.arange(len(F))])
    assert p.f32 and p.grid is None and p.source == "flat groups" and p.n_groups == 1
    q = precision.of_mesh(np.round(V, 2), F, [np.arange(len(F))])
    assert not q.f32 and q.grid == pytest.approx(0.01)
    monkeypatch.setattr(precision, "GRID_CURVED", True)
    older = precision.of_mesh(np.round(V, 2), F, [np.arange(len(F))])
    assert older.grid is None
    monkeypatch.setattr(precision, "GRID_STEP", True)
    newer = precision.of_mesh(np.round(V, 2), F, [np.arange(len(F))])
    assert newer.grid is None and newer.floor() == older.floor()
    monkeypatch.setattr(precision, "GRID_STEP", False)
    monkeypatch.setattr(precision, "GRID_CURVED", False)
    r = precision.of_mesh(V.astype(float), F, [])
    assert r.source == "format" and r.seen_q25 is None and r.limit_e_or_scatter() == pytest.approx(4 * r.rounding)


@pytest.mark.parametrize("solved", [False, True])
def test_the_tier_1_limit_is_what_it_was(monkeypatch, solved):
    # (cad._stated_accuracy now reads precision.of_mesh: the same groups, the same strip test, the same numbers;
    # DESIGN_PLANES_SOLVED solves planes, on or off it moves no limit)
    from mmm import cad
    monkeypatch.setattr(cad, "_PLANES_SOLVED", solved)
    rng = np.random.default_rng(3)
    pts, tris, lab = [], [], []
    for gi in range(12):
        g = np.linspace(0, 3 + gi, 4)
        X, Y = np.meshgrid(g, g)
        Q = np.c_[X.ravel() + 40 * gi, Y.ravel(), rng.normal(0, 10.0 ** -(3 + gi % 4), 16)]
        t, _ = _grid(Q, 4, 4)
        tris.append(t + 16 * gi)
        pts.append(Q)
        lab += [gi] * len(t)
    V, F, lab = _f32(np.concatenate(pts)), np.concatenate(tris), np.asarray(lab)
    seg = SimpleNamespace(V=V, F=F, tol=0.05, scan=False, _strip_like=lambda f: False)
    got = cad.Segmenter._stated_accuracy(seg, lab)
    worst = []
    counts = np.bincount(lab)
    order = np.argsort(lab, kind="stable")
    starts = np.r_[0, np.cumsum(counts)]
    big = np.nonzero(counts >= 4)[0]
    for g_ in big[np.argsort(-counts[big], kind="stable")][:400]:
        P = V[np.unique(F[order[starts[g_]:starts[g_ + 1]]])]
        c = P - P.mean(0)
        worst.append(float(np.abs(c @ np.linalg.svd(c, full_matrices=False)[2][2]).max()))
    old = float(min(max(4.0 * float(np.percentile(worst, 25)), 4.0 * float(np.spacing(np.float32(np.abs(V).max()))), 2e-5), 0.1 * 0.05))
    assert got == old


def test_a_design_drawn_on_round_numbers_is_not_a_rounded_file():
    # (a plate on whole units with a hole's corners off any grid: only the plate's corners are round)
    from mmm import precision
    g = np.linspace(0, 30, 4)
    X, Y = np.meshgrid(g, g)
    plate = np.c_[X.ravel(), Y.ravel(), np.zeros(16)]
    t = np.linspace(0, 2 * np.pi, 60, endpoint=False)
    hole = np.c_[15 + 4.1 * np.cos(t), 15 + 4.1 * np.sin(t), np.zeros(60)]
    hole2 = hole + [0, 0, 5]
    V = _f32(np.r_[plate, hole, hole2])
    assert precision._grid(V) is None


def test_the_front_ends_measure_is_what_it_was():
    # (features._measure_statement now reads precision.of_mesh: its groups, its strip test and its numbers kept)
    from mmm import precision
    rng = np.random.default_rng(5)
    pts, tris, lab = [], [], []
    for gi in range(10):
        g = np.linspace(0, 3 + gi, 4)
        X, Y = np.meshgrid(g, g)
        Q = np.c_[X.ravel() + 40 * gi, Y.ravel() * (0.02 if gi % 3 == 0 else 1.0), rng.normal(0, 10.0 ** -(3 + gi % 4), 16)]
        t, _ = _grid(Q, 4, 4)
        tris.append(t + 16 * gi)
        pts.append(Q)
        lab += [gi] * len(t)
    V, F, lab = _f32(np.concatenate(pts)), np.concatenate(tris), np.asarray(lab)
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    fa = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)

    def strip(gf):
        T = F[gf]
        e = np.sort(np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], axis=1)
        u, cc = np.unique(e, axis=0, return_counts=True)
        out = u[cc == 1]
        if not len(out):
            return False
        lmax = float(np.linalg.norm(V[out[:, 0]] - V[out[:, 1]], axis=1).max())
        return lmax > 0 and lmax >= 3.0 * float(fa[gf].sum()) / lmax
    got = precision.of_mesh(V, F, lab, strip_like=strip).worst.tolist()
    counts = np.bincount(lab)
    big = np.nonzero(counts >= 4)[0]
    order = np.argsort(lab, kind="stable")
    starts = np.r_[0, np.cumsum(counts)]
    old = []
    for g_ in big[np.argsort(-counts[big], kind="stable")][:400]:
        gf = order[starts[g_]:starts[g_ + 1]]
        if strip(gf):
            continue
        P = V[np.unique(F[gf])]
        q = P - P.mean(0)
        old.append(float(np.abs(q @ np.linalg.svd(q, full_matrices=False)[2][2]).max()))
    assert got == old and len(old) < 10


def test_the_prisms_accuracy_is_what_it_was_with_ties_at_the_cut(monkeypatch):
    # (prism.accuracy now reads precision.of_mesh: equal-size groups at the ACC_GROUPS cut keep the caller's order)
    from mms2c import prism
    rng = np.random.default_rng(7)
    pts, groups = [], []
    for gi in range(8):
        g = np.linspace(0, 3, 4)
        X, Y = np.meshgrid(g, g)
        Q = np.c_[X.ravel() + 40 * gi, Y.ravel() * (0.02 if gi == 5 else 1.0), rng.normal(0, 10.0 ** -(3 + gi % 5), 16)]
        t, _ = _grid(Q, 4, 4)
        groups.append(np.arange(len(t)) + 18 * gi)
        pts.append((Q, t + 16 * gi))
    V = _f32(np.concatenate([q for q, _ in pts]))
    F = np.concatenate([t for _, t in pts])
    monkeypatch.setattr(prism, "ACC_GROUPS", 5)

    def old(V, F, groups, tol):
        worst = []
        for g in sorted((g for g in groups if len(g) >= 4), key=len, reverse=True)[:prism.ACC_GROUPS]:
            g = np.asarray(g, np.int64)
            b = prism._boundary(F, g)
            if len(b):
                T = V[F[g]]
                area = 0.5 * float(np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1).sum())
                lmax = float(np.linalg.norm(V[b[:, 1]] - V[b[:, 0]], axis=1).max())
                if lmax > 0 and lmax >= prism.STRIP_ASPECT * area / lmax:
                    continue
            P = V[np.unique(F[g])]
            c = P - P.mean(0)
            worst.append(float(np.abs(c @ np.linalg.svd(c, full_matrices=False)[2][2]).max()))
        rounding = 4.0 * float(np.spacing(np.float32(np.abs(V).max())))
        seen = 4.0 * float(np.percentile(worst, prism.ACC_PCT)) if worst else 0.0
        return float(min(max(seen, rounding, prism.ACC_FLOOR), 0.1 * tol))
    for order in (groups, groups[::-1]):
        assert prism.accuracy(V, F, order, 0.05) == old(V, F, order, 0.05)


@pytest.mark.parametrize("scale", [0.1, 1.0, 25.4])
def test_a_cone_a_cylinder_holds_as_well_is_that_cylinder_at_any_scale(scale):
    # (_cylinder_if_straight: ABC 00003044's slot lips came as cones of slope 1e-11; the cylinder holds
    # their corners as well, to the mesh's precision, at any scale. A real cone does not become a cylinder)
    t = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    ring = lambda r, z: np.c_[r * np.cos(t), r * np.sin(t), np.full(len(t), z)]
    for slope, want in ((1e-11, True), (0.2, False)):
        P = np.r_[ring(5.0, 0.0), ring(5.0 + slope * 4.0, 4.0)] * scale
        mesh, (fac,) = _mesh([(P, 24, 2, True)])
        got = merged._cylinder_if_straight(np.zeros(3), np.array([0.0, 0.0, 1.0]), 5.0 * scale, slope, SimpleNamespace(facets=fac), mesh)
        assert (got is not None) == want
