# New 2026-12-23: tests of the turned reading's profile stage (DESIGN_TURNED_PROFILE).
"""The turned profile read along the mesh's section (mmm/turned_profile.py) and the
tools it stands on (mmm/profile/).

- The piece-to-spline step on known curves: it passes the feet, a straight design span stays exactly straight (a drawn plane, one chord between two fillets, must come out a line), an arc
  stays on its circle, a G1 junction stays C1, and a corner between two lines stays a crease.
- The whole reading on a synthetic turned face meshed on rings, with the between-chords check.
"""
import hashlib
import pathlib
import re

import numpy as np
import pytest

import mms2c  # noqa: F401  (the engine's own BLAS kernel first)
from mmm import turned_profile as TP

PROFILE = pathlib.Path(TP.__file__).with_name("profile")
END = b"# (end of the engine copy's header)\n"


def _feet_arc(c, r, a0, a1, n):
    t = np.linspace(a0, a1, n)
    return np.c_[c[0] + r * np.cos(t), c[1] + r * np.sin(t)]


def _top_between_fillets():
    """A fillet (radius 2, 10 feet over 90 degrees), the top plane as ONE chord 5 long, and another fillet: the shape of a
    top whose design is a plane between two fillets and whose mesh has a single chord across it."""
    A = _feet_arc((8.0, 5.0), 2.0, 0.0, np.pi / 2, 10)          # (10, 5) up to (8, 7)
    C = _feet_arc((3.0, 5.0), 2.0, np.pi / 2, np.pi, 10)        # (3, 7) down to (1, 5)
    return np.vstack([A, C])                                     # the span (8, 7) to (3, 7) is the chord between them


def _spline(P, a0, a1, crease):
    """the read profile's own segments, one a chord (no two joined)"""
    return TP.spline_of_segments(P, TP.joined(P, a0, a1, crease, -1.0)[0], crease)


def _at_feet(spl, P):
    L = np.linalg.norm(np.diff(P, axis=0), axis=1)
    u = np.r_[0.0, np.cumsum(L)] / L.sum()
    return u, np.asarray(spl(u)).T


def test_spline_passes_feet_and_is_c1():
    rng = np.random.default_rng(3)
    P = np.cumsum(rng.uniform(0.2, 1.0, (12, 2)), axis=0)
    th = rng.uniform(-np.pi, np.pi, 12)
    spl = _spline(P, th[:-1], th[1:], np.zeros(12, bool))
    u, got = _at_feet(spl, P)
    assert np.abs(got - P).max() < 1e-9
    d = spl.derivative()
    for k in range(1, 11):
        left, right = np.asarray(d(u[k] - 1e-9)).ravel(), np.asarray(d(u[k] + 1e-9)).ravel()
        assert np.linalg.norm(left - right) < 1e-5 * np.linalg.norm(left)


def test_straight_span_stays_straight():
    P = _top_between_fillets()
    spans = [(0, 9, "circle"), (9, 10, "line"), (10, 19, "circle")]
    a0, a1, crease = TP.tangents(P, spans, None, 1e-4)
    assert not crease.any()                                     # the design is G1 at both ends of the plane
    spl = _spline(P, a0, a1, crease)
    u, got = _at_feet(spl, P)
    assert np.abs(got - P).max() < 1e-9
    s = np.linspace(u[9], u[10], 2001)
    on = np.asarray(spl(s)).T
    assert np.abs(on[:, 1] - 7.0).max() < 1e-12                 # exactly straight: height 7 all along
    assert on[:, 0].max() <= 8.0 + 1e-12 and on[:, 0].min() >= 3.0 - 1e-12


def test_arc_stays_on_its_circle():
    P = _feet_arc((0.0, 0.0), 5.0, 0.2, 1.4, 12)
    a0, a1, crease = TP.tangents(P, [(0, 11, "circle")], None, 1e-4)
    spl = _spline(P, a0, a1, crease)
    on = np.asarray(spl(np.linspace(0, 1, 4001))).T
    assert np.abs(np.linalg.norm(on, axis=1) - 5.0).max() < 1e-4   # a cubic Hermite per 6.5-degree chord: about 1e-6 here


def test_corner_between_two_lines_is_a_crease():
    P = np.r_[np.c_[np.arange(6.0), np.zeros(6)], np.c_[np.full(5, 5.0), np.arange(1.0, 6.0)]]
    a0, a1, crease = TP.tangents(P, [(0, 5, "line"), (5, 10, "line")], None, 1e-4)
    assert crease[5] and crease.sum() == 1
    spl = _spline(P, a0, a1, crease)
    u, _ = _at_feet(spl, P)
    first = np.asarray(spl(np.linspace(0, u[5], 500))).T
    second = np.asarray(spl(np.linspace(u[5], 1, 500))).T
    assert np.abs(first[:, 1]).max() < 1e-12 and np.abs(second[:, 0] - 5.0).max() < 1e-12


def _ring_mesh(P, turn=np.pi / 3, around=24):
    """corners on rings about the z axis through each profile foot (radius, height), over a part turn, and the strips of
    triangles between consecutive rings"""
    phi = np.linspace(0.0, turn, around)
    V = np.array([[r * np.cos(f), r * np.sin(f), z] for r, z in P for f in phi])
    F = []
    for i in range(len(P) - 1):
        for j in range(around - 1):
            a, b, c, d = i * around + j, i * around + j + 1, (i + 1) * around + j, (i + 1) * around + j + 1
            F += [(a, b, d), (a, d, c)]
    return V, np.asarray(F)


def test_reading_a_ringed_turned_face():
    from mmm.sweep import Motion, ProfileCurve

    P = _top_between_fillets()
    V, F = _ring_mesh(P)
    mot = Motion("revolution", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
    Q, _ = mot.to_profile(V)
    lim = 1e-4
    spl, info = TP.read(Q, F, lim)
    assert spl is not None, info
    assert info["order"] == "mesh" and info["feet"] == len(P) and info["creases"] == 0
    assert info["pieces"]["line"]["pieces"] == 1 and info["pieces"]["circle"]["pieces"] == 2
    curve = ProfileCurve.from_spline(Q, 0.01, False, spl, TP.samples(info["length"], lim))
    d, _ = curve.nearest(Q)
    assert d.max() <= lim
    held, gaps = TP.between(mot, curve, V, F, lim)
    assert held and gaps["judged"] is False and gaps["edges"] > 0


def test_not_one_curve_is_declined():
    P1 = _feet_arc((0.0, 0.0), 5.0, 0.2, 1.0, 8)
    P2 = P1 + [20.0, 0.0]
    V1, F1 = _ring_mesh(P1)
    V2, F2 = _ring_mesh(P2)
    from mmm.sweep import Motion

    V, F = np.vstack([V1, V2]), np.vstack([F1, F2 + len(V1)])
    Q, _ = Motion("revolution", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0)).to_profile(V)
    spl, info = TP.read(Q, F, 1e-4)
    assert spl is None and info["why"] == "not one curve"


def _asked(monkeypatch, V, F, look):
    """fit_turned's answer for a ringed face about the z axis, and how many times its axis was polished in full"""
    from mmm import sweep

    polished = []
    whole = sweep.refine_revolution_fine
    monkeypatch.setattr(sweep, "TURNED_PROFILE", True)
    monkeypatch.setattr(sweep, "TURNED_LOOK", look)
    monkeypatch.setattr(sweep, "refine_revolution_fine", lambda *a, brief=False: (brief or polished.append(1)) and None or whole(*a, brief=brief))
    C = V[F].mean(1)
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    w = np.linalg.norm(n, axis=1)
    mot = sweep.Motion("revolution", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
    surf, dev, why = sweep.fit_turned(C, n / w[:, None], w / 2, 0.02, V, 1e-4, motion=mot, tris=F)
    monkeypatch.undo()
    return surf, dev, why, len(polished)


def test_a_face_that_is_not_one_curve_is_refused_before_its_axis_is_polished(monkeypatch):
    P1 = _feet_arc((0.0, 0.0), 5.0, 0.2, 1.0, 8)
    V1, F1 = _ring_mesh(P1)
    V2, F2 = _ring_mesh(P1 + [20.0, 3.0])
    V, F = np.vstack([V1, V2]), np.vstack([F1, F2 + len(V1)])
    surf, _, why, polished = _asked(monkeypatch, V, F, True)
    assert surf is None and why == "not one curve at the first look" and polished == 0
    surf, _, why, polished = _asked(monkeypatch, V, F, False)
    assert surf is None and why == "not one curve" and polished > 0


def test_a_turned_face_answers_the_same_with_the_first_look(monkeypatch):
    V, F = _ring_mesh(_top_between_fillets())
    on, off = _asked(monkeypatch, V, F, True), _asked(monkeypatch, V, F, False)
    assert on[2] == off[2] == "taken" and on[1] == off[1] and on[3] == off[3]


def test_the_first_look_allows_for_an_axis_far_off(monkeypatch):
    # (ring_cut, 12-24: two right faces read as 3 and 11 curves about the axis their normals gave, 5,500 J off: such an answer is
    # asked again about a briefly polished axis, at a width of twice what the polish moved the corners)
    from mmm import sweep
    from mmm.profile import section_v1

    V, F = _ring_mesh(_top_between_fillets())
    off, tol, lim = 0.02, 0.002, 1e-4
    mot = sweep.Motion("revolution", (off, 0.0, 0.0), (0.0, 0.0, 1.0))
    widths = []

    def feet(first_wide):
        def order(Q, tris, h):
            widths.append(h)
            return ([0] if h >= first_wide else [0, 1, 2],)
        return order

    monkeypatch.setattr(section_v1, "order_feet", feet(off))
    assert sweep._one_curve(mot, V, F, tol, lim)
    assert widths[0] == tol and lim + 1.5 * off < widths[1] < lim + 2.5 * off   # (the polish finds the true axis, off away)
    monkeypatch.setattr(section_v1, "order_feet", feet(np.inf))
    assert not sweep._one_curve(mot, V, F, tol, lim)


def test_a_refused_face_is_the_same_question_only_to_the_last_digit():
    from mmm.cad import Segmenter
    from mmm.sweep import Motion

    seg = Segmenter.__new__(Segmenter)
    seg.tol = 0.02
    mot = Motion("revolution", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
    asked = seg._turned_asked(np.array([3, 1, 2]), mot)
    assert asked == seg._turned_asked([3, 1, 2], Motion("revolution", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0)))
    assert asked != seg._turned_asked([1, 2, 3], mot)
    assert asked != seg._turned_asked([3, 1, 2], Motion("revolution", (1e-15, 0.0, 0.0), (0.0, 0.0, 1.0)))
    seg.tol = 0.03
    assert asked != seg._turned_asked([3, 1, 2], mot)


def test_a_closed_section_is_known_where_no_edge_joins_its_very_ends():
    # (the known-answer ring, 12-24: a closed section read as open, 202 triangles across the gap)
    n = 24
    t = np.linspace(0.0, 2 * np.pi, n, endpoint=False)
    pos = np.c_[10.0 + 2.0 * np.cos(t), 2.0 * np.sin(t)]
    seq, foot = list(range(n)), np.arange(n)
    skipping = np.array([[i, i + 1, i + 2] for i in range(n - 2)])
    assert not TP.closes(seq, foot, pos, skipping)                      # open: edges only along the run
    across = np.vstack([skipping, [[n - 2, n - 3, 1]]])                 # an edge from the last foot but one to the second
    assert TP.closes(seq, foot, pos, across)


def test_a_line_becomes_one_segment():
    rng = np.random.default_rng(5)
    P = np.c_[np.linspace(1.0, 9.0, 40), np.full(40, 2.0)] + rng.uniform(-1e-5, 1e-5, (40, 2))
    lim = 1e-4
    a0, a1, crease = TP.tangents(P, [(0, 39, "line")], None, lim)
    segs, stray = TP.joined(P, a0, a1, crease, TP.JOIN_SHARE * lim)
    assert len(segs) == 1 and stray <= TP.JOIN_SHARE * lim
    on = np.asarray(TP.spline_of_segments(P, segs, crease)(np.linspace(0, 1, 2001))).T
    assert np.abs(on[:, 1] - 2.0).max() < 3e-5


def test_an_arc_becomes_a_few_segments_on_its_circle():
    P = _feet_arc((0.0, 0.0), 6.0, 0.1, 0.1 + np.pi / 2, 200)
    lim = 6e-5
    a0, a1, crease = TP.tangents(P, [(0, 199, "circle")], None, lim)
    segs, stray = TP.joined(P, a0, a1, crease, TP.JOIN_SHARE * lim)
    assert 2 <= len(segs) <= 4 and stray <= TP.JOIN_SHARE * lim
    spl = TP.spline_of_segments(P, segs, crease)
    on = np.asarray(spl(np.linspace(0, 1, 20001))).T
    assert np.abs(np.linalg.norm(on, axis=1) - 6.0).max() <= 1.01 * TP.JOIN_SHARE * lim
    d = spl.derivative()
    for u in np.unique(spl.t)[1:-1]:                            # C1 at every joint
        left, right = np.asarray(d(u - 1e-9)).ravel(), np.asarray(d(u + 1e-9)).ravel()
        assert np.linalg.norm(left - right) < 1e-5 * np.linalg.norm(left)


def test_joining_holds_a_free_curve_and_stops_at_a_crease():
    x = np.linspace(0.0, 4.0, 161)
    P = np.c_[x, np.where(x <= 2.0, 0.3 * np.sin(3 * x), 0.3 * np.sin(6.0) + 1.5 * (x - 2.0))]   # smooth, a corner at x 2, a line
    P[80] = [2.0, 0.3 * np.sin(6.0)]
    a0 = np.arctan2(0.9 * np.cos(3 * x[:-1]), 1.0)
    a1 = np.arctan2(0.9 * np.cos(3 * x[1:]), 1.0)
    a0[80:] = a1[80:] = np.arctan2(1.5, 1.0)
    crease = np.zeros(161, bool)
    crease[80] = True
    bound = 1e-5
    segs, stray = TP.joined(P, a0, a1, crease, bound)
    assert stray <= bound and len(segs) < 60
    assert any(j == 80 for _, j, _, _, _ in segs)               # a joint at the crease
    assert segs[-1][0] == 80 and segs[-1][1] == 160             # the line past it is one segment
    read = np.asarray(_spline(P, a0, a1, crease)(np.linspace(0, 1, 4001))).T
    from scipy.spatial import cKDTree
    dense = np.asarray(TP.spline_of_segments(P, segs, crease)(np.linspace(0, 1, 400001))).T
    assert cKDTree(dense).query(read)[0].max() <= 1.5 * bound   # (between the held points as well)


def test_the_exact_surface_keeps_the_joints_and_creases():
    from mmm.sweep import Motion, ProfileCurve, SweptSurface

    P = np.r_[_top_between_fillets(), [[1.0, 2.0]], [[4.0, 0.0]]]         # the two fillets, then down a wall and out along a slope: a crease
    V, F = _ring_mesh(P)
    mot = Motion("revolution", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
    Q, t = mot.to_profile(V)
    lim = 1e-4
    spl, info = TP.read(Q, F, lim)
    assert spl is not None and info["creases"] == 1 and info["segments"] < info["feet"] - 1
    curve = ProfileCurve.from_spline(Q, 0.01, False, spl, TP.samples(info["length"], lim))
    d, _ = curve.nearest(Q)
    assert d.max() <= lim / 2
    sw = SweptSurface(mot, curve, (-0.05, 1.05), (t.min() - 0.05, t.max() + 0.05), 0.01)
    sw.dev, sw.lim = float(d.max()), lim
    g = sw._exact_revolution()
    assert g is not None
    mults = [g.UMultiplicity(i) for i in range(2, g.NbUKnots())]
    assert mults.count(3) == 1 and set(mults) <= {2, 3}
    assert g.NbUPoles() == 4 + sum(mults)


def test_a_loose_edge_is_laid_at_its_foot(monkeypatch):
    """An edge that stands off an exactly written turned surface: laid at the surface's own foot it is held as closely as by the
    global projection, without one call to it, and no point is added once the edge's own distance is reached."""
    import OCP.ShapeAnalysis as SA
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
    from OCP.Geom import Geom_Circle
    from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt

    from mmm import sweep

    P = _top_between_fillets()
    V, F = _ring_mesh(P)
    mot = sweep.Motion("revolution", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
    Q, t = mot.to_profile(V)
    spl, info = TP.read(Q, F, 1e-4)
    curve = sweep.ProfileCurve.from_spline(Q, 0.01, False, spl, TP.samples(info["length"], 1e-4))
    sw = sweep.SweptSurface(mot, curve, (-0.05, 1.05), (t.min() - 0.05, t.max() + 0.05), 0.01)
    sw.dev, sw.lim = float(curve.nearest(Q)[0].max()), 1e-4
    monkeypatch.setattr(sweep, "TURNED_EXACT", True)
    monkeypatch.setattr(sweep, "SWEPT_PCURVE_RESEAT", True)
    g = sw.geom()
    assert sw.exact
    # a circle about the axis, moved by 0.003 both ways so that it stands off a floor and a wall alike (the target is 0.0005)
    rho, z = Q[len(Q) // 2]
    ax = gp_Ax2(gp_Pnt(0.0, 0.0, float(z) + 0.003), gp_Dir(0.0, 0.0, 1.0))
    X = V[np.argsort(t)[[len(t) // 4, 3 * len(t) // 4]]]
    a, b = np.arctan2(X[:, 1], X[:, 0])
    edge = BRepBuilderAPI_MakeEdge(Geom_Circle(ax, float(rho) + 0.003), min(a, b), max(a, b)).Edge()
    calls = {"walk": 0, "global": 0}

    class Counted(SA.ShapeAnalysis_Surface):
        def NextValueOfUV(self, *k):
            calls["walk"] += 1
            return super().NextValueOfUV(*k)

        def ValueOfUV(self, *k):
            calls["global"] += 1
            return super().ValueOfUV(*k)

    monkeypatch.setattr(SA, "ShapeAnalysis_Surface", Counted)
    gaps, n = {}, {}
    circle = Geom_Circle(ax, float(rho) + 0.003)
    for on in (False, True):
        monkeypatch.setattr(sweep, "TURNED_PROFILE", on)
        calls.update(walk=0, **{"global": 0})
        pc = sw.pcurve(edge)
        n[on] = dict(calls)
        gaps[on] = max(circle.Value(float(x)).Distance(g.Value(pc.Value(float(x)).X(), pc.Value(float(x)).Y()))
                       for x in np.linspace(min(a, b), max(a, b), 101))
    assert n[False]["global"] > 0 and n[True]["global"] == 0
    assert n[True]["walk"] < n[False]["walk"]
    assert gaps[True] <= gaps[False] + 1e-6


def _half_taken(monkeypatch, limit=1e-4):
    """a segmenter holding one turned mesh as two regions: the profile's first 15 strips, taken as a turned face, and its last 4 as
    a locked sphere of the front end that misses its own corners"""
    from types import SimpleNamespace

    from mmm import cad, sweep

    monkeypatch.setattr(sweep, "TURNED_PROFILE", True)
    monkeypatch.setattr(cad, "_TURNED_PROFILE", True)
    V, F = _ring_mesh(_top_between_fillets())
    strips = np.arange(len(F)) // (2 * 23)
    seg = object.__new__(cad.Segmenter)
    seg.V, seg.F, seg.tol = V, F, 0.01
    seg.label = np.where(strips < 15, 0, 1)
    sides = {}
    for f, t in enumerate(F):
        for i in range(3):
            sides.setdefault(tuple(sorted((int(t[i]), int(t[(i + 1) % 3])))), []).append((f, i))
    seg.nb = np.full((len(F), 3), -1)
    for q in sides.values():
        if len(q) == 2:
            (a, i), (b, j) = q
            seg.nb[a, i], seg.nb[b, j] = b, a
    off = SimpleNamespace(locked=True, distance=lambda X: np.ones(len(X)))
    seg.regions = [SimpleNamespace(prim=None, kind="freeform"), SimpleNamespace(prim=off, kind="sphere")]
    monkeypatch.setattr(seg, "_turned_limit", lambda: limit, raising=False)
    monkeypatch.setattr(seg, "_turned_rule", lambda: {"verdict": "no rule"}, raising=False)
    return seg, np.nonzero(seg.label == 0)[0], sweep.Motion("revolution", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0))


def test_a_profile_takes_a_piece_beyond_its_end(monkeypatch):
    # (12-24, on two parts: every such piece was refused as "no triangles")
    seg, faces, mot = _half_taken(monkeypatch)
    surf, worst, why = seg._turned_refit(mot, faces)
    assert why == "taken" and worst <= 1e-4
    assert np.asarray(surf.distance(seg.V[np.unique(seg.F[seg.label == 1])])).max() > 1e-4      # the piece lies beyond the profile's end
    got, s2, took = seg._turned_takes_pieces(faces, surf)
    assert took["beyond"] == [1] and not took["refused"]
    assert len(got) == len(seg.F) and float(np.asarray(s2.distance(seg.V)).max()) <= 1e-4
    assert not TP.LAST


def test_a_piece_off_the_profile_is_refused_and_kept_for_the_log(monkeypatch):
    seg, faces, mot = _half_taken(monkeypatch)
    surf, _, _ = seg._turned_refit(mot, faces)
    far = np.setdiff1d(np.unique(seg.F[seg.label == 1]), np.unique(seg.F[seg.label == 0]))
    seg.V = seg.V.copy()
    seg.V[far] += np.random.default_rng(1).normal(0.0, 0.05, (len(far), 3))        # no turned surface holds these corners
    got, s2, took = seg._turned_takes_pieces(faces, surf)
    assert took is None and len(got) == len(faces) and s2 is surf
    assert [r for r, _ in seg._turned_refused] == [1]


def test_a_held_axis_reads_the_triangles_too(monkeypatch):
    seg, faces, mot = _half_taken(monkeypatch)
    seg._turned_axes = [mot]
    vid = np.unique(seg.F[faces])
    surf, dev = seg._turned_on_held_axis(seg.V[vid], faces)
    assert surf is not None and dev <= 1e-4


def _strip_beside(monkeypatch, first, last):
    """a turned mesh whose rows `first` and `last` are joined by one band of triangles across a third of it,
    with no row between them there; that band is a locked cone of the front end through its two rows, the rest the turned face"""
    from types import SimpleNamespace

    from mmm import cad

    seg, _, mot = _half_taken(monkeypatch)
    m, n = 24, 23                                               # (_ring_mesh's corners a row, and squares a strip)
    tri = np.arange(len(seg.F))
    strip, col = tri // (2 * n), (tri // 2) % n
    cols = n // 3
    F = seg.F[~((strip >= first) & (strip < last) & (col < cols))]
    j = np.arange(cols)
    a, b, c, d = first * m + j, first * m + j + 1, last * m + j + 1, last * m + j
    band = np.vstack([np.c_[a, b, c], np.c_[a, c, d]])
    seg.F = np.vstack([F, band])
    seg.label = np.r_[np.zeros(len(F), int), np.ones(len(band), int)]
    sides = {}
    for f, x in enumerate(seg.F):
        for i in range(3):
            sides.setdefault(tuple(sorted((int(x[i]), int(x[(i + 1) % 3])))), []).append((f, i))
    seg.nb = np.full((len(seg.F), 3), -1)
    for e in sides.values():
        if len(e) == 2:
            (f, i), (g, k) = e
            seg.nb[f, i], seg.nb[g, k] = g, f
    Q = mot.to_profile(seg.V)[0]
    p, r = Q[first * m], Q[last * m]
    u = (r - p) / np.linalg.norm(r - p)
    cone = SimpleNamespace(locked=True, distance=lambda X: np.abs((mot.to_profile(X)[0] - p) @ np.array([u[1], -u[0]])))
    seg.regions = [seg.regions[0], SimpleNamespace(prim=cone, kind="cone")]
    faces = np.arange(len(F))
    surf, _, why = seg._turned_refit(mot, faces)
    assert why == "taken" and cone.distance(seg.V[np.unique(band)]).max() < 1e-9       # (it holds its own corners exactly)
    return cad, seg, faces, surf, seg.V[np.unique(band)]


def test_a_strip_its_neighbours_rows_contradict_joins(monkeypatch):
    # (12-24, ring_cut: cones and spheres of the front end on two rows across a third of the turn stood 340 to 710 limits off)
    cad, seg, faces, surf, C = _strip_beside(monkeypatch, 2, 5)
    monkeypatch.setattr(cad, "_TURNED_ROWS", False)
    assert seg._misses_rows(surf, faces, seg.regions[1].prim, C, 1e-4)
    got, _, took = seg._turned_takes_pieces(faces, surf)
    assert took["inside"] == [1] and len(got) == len(seg.F)
    monkeypatch.setattr(cad, "_TURNED_PROFILE", False)
    assert seg._turned_takes_pieces(faces, surf)[2] is None


def test_a_piece_with_no_rows_beside_it_or_that_holds_them_stays(monkeypatch):
    from types import SimpleNamespace

    cad, seg, faces, surf, C = _strip_beside(monkeypatch, 2, 3)            # (the neighbours show no row between its two)
    monkeypatch.setattr(cad, "_TURNED_ROWS", False)
    assert not seg._misses_rows(surf, faces, seg.regions[1].prim, C, 1e-4)
    assert seg._turned_takes_pieces(faces, surf)[2] is None
    cad, seg, faces, surf, C = _strip_beside(monkeypatch, 2, 5)            # (a surface that holds the neighbours' rows: a true one)
    assert not seg._misses_rows(surf, faces, SimpleNamespace(distance=surf.distance), C, 1e-4)


def _face_with_a_top(monkeypatch, kind="plane", prim=None):
    """the turned mesh of _top_between_fillets taken as one face, its flat top (the one chord between the two fillets, 2 rows at height 7) a
    region of its own that the segmenter had found"""
    from types import SimpleNamespace

    from mmm import cad

    seg, _, mot = _half_taken(monkeypatch)
    strips = np.arange(len(seg.F)) // (2 * 23)
    seg.label = np.where(strips == 9, 1, 0)                              # (feet 9 and 10 are (8, 7) and (3, 7))
    top = prim or SimpleNamespace(distance=lambda X: np.abs(np.asarray(X)[:, 2] - 7.0))
    seg.regions = [SimpleNamespace(prim=None, kind="freeform"), SimpleNamespace(prim=top, kind=kind)]
    seg.fn, seg.fa = cad.face_normals_areas(seg.V, seg.F)
    faces = np.arange(len(seg.F))
    surf, _, why = seg._turned_refit(mot, faces)
    assert why == "taken"
    assert top.distance(seg.V[np.unique(seg.F[seg.label == 1])]).max() < 1e-9
    return cad, seg, faces, surf


def test_a_drawn_plane_stays_out_of_a_turned_face(monkeypatch):
    # (12-24, test part 5: the flat top went into spline faces, whose profile held it exactly)
    _, seg, faces, surf = _face_with_a_top(monkeypatch)
    (r, kind, core, rows), = seg._stands_alone(surf, faces, 1e-4)
    assert (r, kind, rows) == (1, "plane", 2) and np.array_equal(core, np.nonzero(seg.label == 1)[0])


def test_the_triangles_a_plane_holds_past_its_border_go_with_the_rest(monkeypatch):
    # (12-24, test part 5' top: 469 triangles exactly flat and one that rises 3.5 limits past the plane's edge)
    _, seg, faces, surf = _face_with_a_top(monkeypatch)
    flat = np.nonzero(seg.label == 1)[0]
    seg.label[np.arange(len(seg.F)) // (2 * 23) == 10] = 1               # the first strip of the fillet beside it, down from the plane's edge
    assert seg.regions[1].prim.distance(seg.V[np.unique(seg.F[seg.label == 1])]).max() > 1e-4
    (r, _, core, rows), = seg._stands_alone(surf, faces, 1e-4)
    assert r == 1 and rows == 2 and np.array_equal(core, flat)
    seg.label[:] = 1                                                     # a region that lies mostly elsewhere is no plane
    assert seg._stands_alone(surf, faces, 1e-4) == []


def test_two_rows_do_not_determine_a_cone_or_a_sphere(monkeypatch):
    from types import SimpleNamespace

    # (each holds both rows exactly, as any surface of its kind through two rows does: that proves nothing)
    ball = SimpleNamespace(distance=lambda X: np.abs(np.asarray(X)[:, 2] - 7.0))
    for kind in ("cone", "sphere", "torus"):
        _, seg, faces, surf = _face_with_a_top(monkeypatch, kind, ball)
        assert seg._stands_alone(surf, faces, 1e-4) == []


def test_a_plane_or_ball_off_the_axis_or_against_the_rows_does_not_stand_alone(monkeypatch):
    from types import SimpleNamespace

    _, seg, faces, surf = _face_with_a_top(monkeypatch)
    C = seg.V[np.unique(seg.F[seg.label == 1])]
    # it holds its own corners and no others: turned a quarter of the way round it does not
    side = SimpleNamespace(distance=lambda X: np.where(np.asarray(X)[:, 1] >= -1e-9, np.abs(np.asarray(X)[:, 2] - 7.0), 1.0))
    seg.regions[1].prim = side
    assert side.distance(C).max() < 1e-9 and seg._stands_alone(surf, faces, 1e-4) == []
    # the plane is centred on the axis, but the face shows another row between its two: a dip there
    seg.regions[1].prim = SimpleNamespace(distance=lambda X: np.abs(np.asarray(X)[:, 2] - 7.0))
    monkeypatch.setattr(seg, "_misses_rows", lambda *k: True, raising=False)
    assert seg._stands_alone(surf, faces, 1e-4) == []


def _freeform_beside(monkeypatch, on=True):
    """_half_taken's mesh, its last 4 strips a freeform face of the front end instead of a sphere"""
    from types import SimpleNamespace

    from mmm import cad

    seg, faces, mot = _half_taken(monkeypatch)
    monkeypatch.setattr(cad, "_TURNED_FREEFORM", on)
    seg.regions[1] = SimpleNamespace(prim=SimpleNamespace(locked=True), kind="freeform")
    return cad, seg, faces, seg._turned_refit(mot, faces)[0]


def test_a_turned_face_takes_the_freeform_face_its_profile_holds(monkeypatch):
    # (12-24, the known-answer ring: one profile holds 88 of its 90 regions, most of them freeform, which were never offered)
    cad, seg, faces, surf = _freeform_beside(monkeypatch)
    got, s2, took = seg._turned_takes_pieces(faces, surf)
    assert took["freeform"] == [1] and len(got) == len(seg.F)
    assert float(np.asarray(s2.distance(seg.V)).max()) <= 1e-4
    cad, seg, faces, surf = _freeform_beside(monkeypatch, on=False)
    assert cad._TURNED_FREEFORM is False and seg._turned_takes_pieces(faces, surf)[2] is None


def test_a_freeform_face_off_the_profile_stays(monkeypatch):
    cad, seg, faces, surf = _freeform_beside(monkeypatch)
    far = np.setdiff1d(np.unique(seg.F[seg.label == 1]), np.unique(seg.F[seg.label == 0]))
    seg.V = seg.V.copy()
    seg.V[far] += np.random.default_rng(1).normal(0.0, 0.05, (len(far), 3))
    got, s2, took = seg._turned_takes_pieces(faces, surf)
    assert took is None and len(got) == len(faces) and s2 is surf


def test_a_speck_beyond_the_end_proves_nothing(monkeypatch):
    # (two triangles past the end: any profile runs through their corners)
    cad, seg, faces, surf = _freeform_beside(monkeypatch)
    speck = np.nonzero(seg.label == 1)[0][:2]
    seg.label = seg.label.copy()
    seg.label[seg.label == 1] = -1
    seg.label[speck] = 1
    assert seg._turned_takes_pieces(faces, surf)[2] is None


def test_what_is_offered_whole():
    from types import SimpleNamespace as N

    from mmm import cad

    turn, slide = N(kind="revolution"), N(kind="extrusion")
    assert cad._offered_whole(N(kind="freeform", prim=N()))
    assert cad._offered_whole(N(kind="freeform", prim=N(motion=turn, lim=1e-4)))
    assert not cad._offered_whole(N(kind="freeform", prim=N(motion=turn, lim=None)))
    assert not cad._offered_whole(N(kind="freeform", prim=N(motion=slide, lim=1e-4)))
    assert not cad._offered_whole(N(kind="cone", prim=N())) and not cad._offered_whole(None)
