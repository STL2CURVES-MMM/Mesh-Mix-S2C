"""DESIGN_LOOK_PREDICTED, standing on: the second look keeps a face's trial only where it also comes nearer to the surface that the mesh's
corners predict (mmm/lookpredict.py). Made walls, cut into triangles with every corner on the wall, and faces that hold them whole or in pieces."""
import os
import types

import numpy as np
import pytest

import mms2c  # noqa: F401  (before numpy's threads are set)
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon
from OCP.collections import Array2_gp_Pnt
from OCP.GeomAPI import GeomAPI_PointsToBSplineSurface
from OCP.gp import gp_Pnt
from mmm import cad, lookpredict


def grid(z, xs, ys):
    """The triangles of the wall z(x, y) over a grid, their corners on it, as the look has a segmenter."""
    V = np.array([(x, y, z(x, y)) for x in xs for y in ys], float)
    m = len(ys)
    F = np.array([t for i in range(len(xs) - 1) for j in range(m - 1) for t in ((i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1), (i * m + j, (i + 1) * m + j + 1, i * m + j + 1))])
    N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    a = np.linalg.norm(N, axis=1)
    return types.SimpleNamespace(V=V, F=F, fn=N / a[:, None], fa=a / 2)


def smooth(z, x0, x1, y0, y1, n=24):
    """One freeform face through the wall z(x, y)."""
    P = Array2_gp_Pnt(1, n, 1, n)
    for i, x in enumerate(np.linspace(x0, x1, n)):
        for j, y in enumerate(np.linspace(y0, y1, n)):
            P.SetValue(i + 1, j + 1, gp_Pnt(float(x), float(y), float(z(x, y))))
    return BRepBuilderAPI_MakeFace(GeomAPI_PointsToBSplineSurface(P).Surface(), 1e-6).Face()


def flats(seg, T):
    """The pieces that hug the chords: each triangle a flat face."""
    out = []
    for t in T:
        p = BRepBuilderAPI_MakePolygon()
        for v in seg.F[t]:
            p.Add(gp_Pnt(*map(float, seg.V[v])))
        p.Close()
        out.append(BRepBuilderAPI_MakeFace(p.Wire()).Face())
    return out


def nearer(seg, whole, cut):
    return lookpredict.nearer(seg, np.arange(len(seg.F)), 7, whole, cut)


def round_wall(x, y):
    """A wall as test part 33's: curved along x, coarse chords of 3 over a radius of 15 (0.075 off their middles), gently along y."""
    return np.sqrt(15.0 ** 2 - x * x) + 0.002 * y * y


COARSE = np.linspace(-9, 9, 7), np.linspace(0, 12, 5)


def test_the_switch_is_off_unless_it_is_set():
    assert lookpredict.ON is (os.environ.get("DESIGN_LOOK_PREDICTED", "0") == "1")


def test_the_predicted_depth_is_a_circles_sag():
    seg = grid(lambda x, y: np.sqrt(15.0 ** 2 - x * x), *COARSE)
    m = lookpredict.depths(seg.V, seg.F, seg.fn, seg.fa, np.arange(len(seg.F)))
    X, along = seg.V[seg.F], 0
    for c, (i, j) in enumerate(((0, 1), (1, 2), (2, 0))):
        d = X[:, j] - X[:, i]
        inner = (np.abs(X[:, i, 0]) < 6.1) & (np.abs(X[:, j, 0]) < 6.1)        # (at the wall's ends a corner has triangles on one side alone)
        run = inner & (np.abs(d[:, 0]) > 1) & (np.abs(d[:, 1]) < 1e-9)
        along += run.sum()
        assert np.allclose(m[run, c], (d[run] ** 2).sum(1) / (8 * 15.0), rtol=0.1)
        assert np.allclose(m[(np.abs(d[:, 0]) < 1e-9), c], 0, atol=1e-9)         # (along the wall it is straight)
    assert along == 2 * 4 * 4                                                    # (two sides of each inner square)
    up = np.sign(m[np.abs(m) > 1e-6])
    assert (up == up[0]).all() and up[0] > 0                                     # (outward: the wall is round, its normals lean apart)


def test_a_right_wall_over_coarse_chords_stays_whole():
    seg = grid(round_wall, *COARSE)
    T = np.arange(len(seg.F))
    won, whole, cut = nearer(seg, [smooth(round_wall, -9, 9, 0, 12)], flats(seg, T))
    assert not won and whole < cut
    assert cut[1] > 0.05                                                          # (the pieces lie on the mesh itself: the prediction is what they miss)
    P = lookpredict.points(seg.V, seg.F, seg.fn, seg.fa, T, 7)
    P = P[np.abs(P[:, 0]) < 6]                                                    # (away from the ends, where a corner has triangles on one side alone, it is far nearer)
    d = [lookpredict.distances(f, P).max() for f in ([smooth(round_wall, -9, 9, 0, 12)], flats(seg, T))]
    assert d[0] < 0.25 * d[1]


def test_a_wall_that_bulges_between_its_corners_is_cut():
    """test part 9's wall 89: flat by all its corners, and a face through them that stands 0.13 off between."""
    flat = lambda x, y: 0.0 * x
    seg = grid(flat, np.linspace(0, 20, 5), np.linspace(0, 10, 3))
    bulge = smooth(lambda x, y: 0.13 * np.sin(np.pi * x / 5) ** 2, 0, 20, 0, 10, n=41)
    won, whole, cut = nearer(seg, [bulge], [smooth(flat, 0, 20, 0, 10)])
    assert won and whole[1] > 0.1 and cut[1] < 1e-6


def test_a_curved_wall_that_bulges_beyond_its_curve_is_cut():
    """test part 3's face 64: round, and bulging on top of that."""
    seg = grid(round_wall, *COARSE)
    bulge = smooth(lambda x, y: round_wall(x, y) + 0.3 * np.sin(np.pi * (x + 9) / 3) ** 2, -9, 9, 0, 12, n=61)
    assert nearer(seg, [bulge], [smooth(round_wall, -9, 9, 0, 12)])[0]
    assert not nearer(seg, [smooth(round_wall, -9, 9, 0, 12)], [bulge])[0]


def test_with_nothing_to_predict_from_the_mesh_decides():
    """A lone triangle has no neighbour whose normal could lean: the form nearer to the mesh wins, as without the rule."""
    seg = types.SimpleNamespace(V=np.array([[0.0, 0, 0], [8, 0, 0], [0, 6, 0]]), F=np.array([[0, 1, 2]]), fn=np.array([[0.0, 0, 1]]), fa=np.array([24.0]))
    assert not lookpredict.depths(seg.V, seg.F, seg.fn, seg.fa, np.array([0])).any()
    domed = smooth(lambda x, y: 0.02 * x * (8 - x) / 16, -1, 9, -1, 7)
    assert nearer(seg, [domed], flats(seg, [0]))[0] and not nearer(seg, flats(seg, [0]), [domed])[0]


def test_a_whole_face_that_ends_short_of_its_triangles_is_cut():
    """The test part 4: along the triangles' normals the face is where it should be, but it stops 0.25 before their end."""
    flat = lambda x, y: 0.0 * x
    seg = grid(flat, np.linspace(0, 20, 5), np.linspace(0, 10, 3))
    won, whole, cut = nearer(seg, [smooth(flat, 0, 19, 0, 10)], [smooth(flat, 0, 20, 0, 10)])
    assert won and whole[1] > 0.9 and cut[1] < 1e-6


def test_equal_forms_and_a_missing_face_win_nothing():
    seg = grid(round_wall, *COARSE)
    f = smooth(round_wall, -9, 9, 0, 12)
    assert not nearer(seg, [f], [f])[0]
    assert nearer(seg, [f], [f, None]) == (False, None, None)


def test_a_missed_distance_is_found_on_the_faces_own_surface(monkeypatch):
    """OpenCascade's distance to a face can give the border's in place of the nearest point."""
    import OCP.BRepExtrema as X

    class Misses:
        def __init__(self, *a):
            pass

        def IsDone(self):
            return True

        def Value(self):
            return 9.0
    f = smooth(lambda x, y: 0.0 * x, 0, 10, 0, 10)
    monkeypatch.setattr(X, "BRepExtrema_DistShapeShape", Misses)
    assert np.allclose(lookpredict.distances([f], np.array([[4.0, 5.0, 0.5]])), [0.5], atol=1e-6)
    from OCP.BRep import BRep_Tool
    half = BRepBuilderAPI_MakeFace(BRep_Tool.Surface_s(f), 0.0, 0.5, 0.0, 1.0, 1e-6).Face()                 # (trimmed to x up to 5)
    assert np.allclose(lookpredict.distances([half], np.array([[4.0, 5.0, 0.5], [8.0, 5.0, 0.5]])), [0.5, 9.0], atol=1e-6)      # (a foot where the face is cut away doesn't count)


@pytest.mark.parametrize("on, kept", [(False, True), (True, False)])
def test_the_look_asks_it_only_when_it_is_on(monkeypatch, on, kept):
    """_second_look with the building and measuring left out: a trial that comes closer to the mesh is kept, and with the switch on it isn't where the rule
    says the whole face is nearer to the prediction."""
    seg = grid(round_wall, *COARSE)
    seg.label, seg.regions = np.zeros(len(seg.F), int), [types.SimpleNamespace(prim=object(), faces=np.arange(len(seg.F)), kind="freeform")]
    seg.precision = types.SimpleNamespace(floor=lambda: 1e-6)
    before, after = types.SimpleNamespace(region_faces={0: "whole"}), types.SimpleNamespace(region_faces={0: "a", 1: "b"})
    halves = np.r_[np.zeros(len(seg.F) // 2, int), np.ones(len(seg.F) - len(seg.F) // 2, int)]
    pieces = [types.SimpleNamespace(prim=object(), faces=np.nonzero(halves == k)[0], kind="freeform") for k in (0, 1)]
    monkeypatch.setattr(cad, "_look_witnesses", lambda *a: ({0: 0.5}, set()))
    monkeypatch.setattr(cad, "_look_measure", lambda s, a, *rest: 1.0 if a is before else 0.1)
    monkeypatch.setattr(cad, "_inaccurate_regions", lambda *a, **k: [])
    monkeypatch.setattr(lookpredict, "ON", on)
    asked = []
    monkeypatch.setattr(lookpredict, "nearer", lambda s, T, seed, whole, cut: asked.append((whole, cut)) or (False, (0.01, 0.02), (0.05, 0.06)))
    report = types.SimpleNamespace(log=lambda *a: None, note=lambda *a: None, warn=lambda *a: None)
    lab, regs, asm, *_ = cad._second_look(seg, np.zeros(len(seg.F), int), seg.regions, before, None, set(), 0.01, lambda l, r: (l, r, after, None, set()), report, None, lambda l, r, rs: (halves, pieces))
    assert (asm is after) is kept and asked == ([] if not on else [(["whole"], ["a", "b"])])
