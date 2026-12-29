"""DESIGN_TURNED_SPANS (sweep._spans_held, 12-20, off by default): a turned profile is determined by its rows only when every
knot span holds a row by its foot on the fitted curve; a knot in a span no row reaches is dropped and the curve refitted on
the knots left."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import mms2c  # noqa: E402,F401  (first: the engine's own BLAS kernel)
import numpy as np  # noqa: E402
from scipy.interpolate import make_lsq_spline, make_splprep, splprep  # noqa: E402
from mmm import sweep  # noqa: E402


def _open(O, t_inner):
    seg = np.linalg.norm(np.diff(O, axis=0), axis=1)
    u = np.r_[0.0, np.cumsum(seg)]
    u /= u[-1]      # (its own last value: seg.sum() adds in another order, and the end could lie just past the last knot)
    spl = make_lsq_spline(u, O.T, np.r_[[0.0] * 4, t_inner, [1.0] * 4], k=3, axis=1)
    return spl, u


def test_off_by_default():
    assert os.environ.get("DESIGN_TURNED_SPANS", "0") != "1" or sweep.TURNED_SPANS


def test_every_span_holding_a_row_keeps_the_spline():
    th = np.linspace(0.0, 1.0, 60)
    O = np.c_[10.0 + np.cos(th), np.sin(th)]
    spl, u = _open(O, [0.25, 0.5, 0.75])
    curve = sweep.ProfileCurve.from_spline(O, 0.01, False, spl, 4000)
    assert sweep._spans_held(spl, u, O, False, curve) is spl


def test_a_knot_in_a_gap_without_rows_is_dropped_and_the_curve_refitted():
    # rows on two stretches with a gap between them; two knots fall in the gap
    th = np.r_[np.linspace(0.0, 0.4, 30), np.linspace(0.6, 1.0, 30)]
    O = np.c_[10.0 + np.cos(th), np.sin(th)]
    seg = np.linalg.norm(np.diff(O, axis=0), axis=1)
    u = np.r_[0.0, np.cumsum(seg)]
    u /= u[-1]      # (its own last value: seg.sum() adds in another order, and the end could lie just past the last knot)
    gap = (u[29] + u[30]) / 2
    spl = make_lsq_spline(u, O.T, np.r_[[0.0] * 4, [0.2, gap - 0.001, gap + 0.001, 0.8], [1.0] * 4], k=3, axis=1)
    curve = sweep.ProfileCurve.from_spline(O, 0.01, False, spl, 4000)
    out = sweep._spans_held(spl, u, O, False, curve)
    assert out is not None and out is not spl
    assert len(out.t) < len(spl.t)
    # every span of the new knots holds a row
    br = np.unique(out.t[3:len(out.t) - 3])
    assert (np.histogram(u, bins=br)[0] > 0).all()
    # and it still passes through the rows
    assert np.abs(np.asarray(out(u)).T - O).max() < 1e-3


def test_a_closed_profile_is_handled_too():
    a = np.linspace(0.0, 2 * np.pi, 80, endpoint=False)
    O = np.c_[10.0 + np.cos(a), 0.6 * np.sin(a)]
    seg = np.linalg.norm(np.diff(np.vstack([O, O[:1]]), axis=0), axis=1)
    u = np.r_[0.0, np.cumsum(seg[:-1])] / seg.sum()
    tck, _ = splprep(np.vstack([O, O[:1]]).T, u=np.r_[u, 1.0], k=3, per=1, s=1e-8)
    curve = sweep.ProfileCurve.from_spline(O, 0.01, True, tck, 4000)
    out = sweep._spans_held(tck, u, O, True, curve)
    assert out is not None


def test_held_limit_guard_is_off_by_default_and_reads_the_surface_limit():
    """DESIGN_TURNED_GUARD (cad._held_limit): a surface a profile reading held to the limit carries lim; off, nothing is held."""
    import types
    from mmm import cad
    p = types.SimpleNamespace(lim=3e-5)
    old = cad._TURNED_GUARD
    try:
        cad._TURNED_GUARD = False
        assert cad._held_limit(p) == 0.0
        cad._TURNED_GUARD = True
        assert cad._held_limit(p) == 3e-5
        assert cad._held_limit(types.SimpleNamespace()) == 0.0
        assert cad._held_limit(types.SimpleNamespace(lim=None)) == 0.0
    finally:
        cad._TURNED_GUARD = old


def test_rows_are_corners_chained_within_the_limit():
    """DESIGN_TURNED_ROWS (cad._turned_rows): two rings of corners about the axis are two rows, whatever their count."""
    from mmm import cad
    lim = 1e-4
    g = np.random.default_rng(3)
    Q = np.vstack([np.c_[np.full(40, 10.0), np.zeros(40)], np.c_[np.full(30, 10.5), np.full(30, 0.5)]])
    Q = Q + g.uniform(-0.2 * lim, 0.2 * lim, Q.shape)
    assert cad._turned_rows(Q, lim) == 2
    R = cad._turned_rows(Q, lim, means=True)
    assert len(R) == 2 and np.allclose(sorted(R[:, 0]), [10.0, 10.5], atol=lim)
    assert cad._turned_rows(np.zeros((0, 2)), lim) == 0
    assert cad.ROW_FREEDOMS == {"cylinder": 1, "cone": 2, "sphere": 2, "torus": 3}


def test_tangent_break_seen_at_a_chamfer_and_not_on_a_smooth_run():
    """DESIGN_TURNED_ROWS (Segmenter._tangent_break): rows that turn at the piece's end beyond what its own turn and the limit
    allow are a break (a chamfer between two walls); rows running on straight are not."""
    import types
    from mmm import cad
    lim = 1e-4

    class Mot:
        def to_profile(self, X):
            return np.asarray(X, float)[:, :2], None

    def seg_with(rows_in, rows_out):
        V = np.vstack([rows_in, rows_out]); V = np.c_[V, np.zeros(len(V))]
        n_in = len(rows_in)
        # a strip of triangles: the piece's are those with every corner in the piece's rows
        F, k = [], len(V)
        order = np.argsort(V[:, 0] + V[:, 1])
        for i in range(len(order) - 2):
            F.append(order[i:i + 3])
        F = np.array(F)
        nb = np.full((len(F), 3), -1)
        for i in range(len(F)):
            nb[i, 0] = i - 1 if i else -1
            nb[i, 1] = i + 1 if i + 1 < len(F) else -1
        g = np.nonzero((F < n_in).all(1))[0]
        s = types.SimpleNamespace(V=V, F=F, nb=nb, label=np.zeros(len(F), int))
        return s, g, V[np.unique(F[g])]

    def rows(pts):
        return np.repeat(np.asarray(pts, float), 3, axis=0)
    surf = types.SimpleNamespace(motion=Mot())
    # straight on: a two-row cone piece with the wall running on along its line both ways
    s, g, C = seg_with(rows([[1, 1], [2, 2]]), rows([[0, 0], [-1, -1], [3, 3], [4, 4]]))
    assert not cad.Segmenter._tangent_break(s, surf, g, C, lim)
    # a chamfer: walls along x and along y on either side of a 45-degree piece
    s, g, C = seg_with(rows([[1, 0], [2, 1]]), rows([[0, 0], [-1, 0], [2, 2], [2, 3]]))
    assert cad.Segmenter._tangent_break(s, surf, g, C, lim)
