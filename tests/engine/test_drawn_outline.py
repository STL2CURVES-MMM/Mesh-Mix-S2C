"""DESIGN_DRAWN_OUTLINE, standing on: a closed outline drawn as a chain of quadratic curves is read from the few corners a mesh gives it, its wall is that
curve pulled straight, in two halves, and the wall's borders lie where it meets a plane or a round surface (mmm/drawnoutline.py). And DESIGN_SAG_FACING, off:
the last check reads the sag it allows a freeform face from the mesh triangle that faces as the surface does."""
import types

import numpy as np
import pytest

import mms2c  # noqa: F401  (before numpy's threads are set)
from mmm import cad, drawnoutline as D, fidelity, fitting, sweep

TURN = np.radians(17.3)
AT = np.array([31.7, -12.9])
R = np.array([[np.cos(TURN), np.sin(TURN)], [-np.sin(TURN), np.cos(TURN)]])
S = float(np.spacing(np.float32(40.0))) / 3         # a coordinate's standard deviation, as the step takes it from the file's floor


def bez(K, t):
    t = np.asarray(t, float)[:, None]
    return (1 - t) ** 2 * K[0] + 2 * t * (1 - t) * K[1] + t * t * K[2]


def star(n=6, out=4.4, hollow=2.7):
    """A star with n rounded tips: each sixth two mirrored halves of a hollow and two of a tip, quadratic curves that run on smoothly."""
    a, curves = np.pi / n, []
    spin = lambda p, w: np.array([p[0] * np.cos(w) - p[1] * np.sin(w), p[0] * np.sin(w) + p[1] * np.cos(w)])
    H, C1, J = np.array([hollow, 0.0]), np.array([hollow, 0.36 * hollow]), np.array([1.31 * hollow, 0.54 * hollow])
    along, tip = (J - C1) / np.linalg.norm(J - C1), out * np.array([np.cos(a), np.sin(a)])
    C2 = J + along * np.linalg.solve(np.c_[along, [np.sin(a), -np.cos(a)]], tip - J)[0]
    mirror = lambda p: np.array([np.cos(2 * a) * p[0] + np.sin(2 * a) * p[1], np.sin(2 * a) * p[0] - np.cos(2 * a) * p[1]])
    half = [(H, C1, J), (J, C2, tip)]
    for k in range(n):
        curves += [np.array([spin(p, 2 * a * k) for p in K]) for K in half + [tuple(mirror(p) for p in K[::-1]) for K in half[::-1]]]
    return curves


def corners(curves, steps):
    """The corners a program lays: for each curve the parameters of its corners but the last, or how many equal steps."""
    out = []
    for K, t in zip(curves, steps):
        out.append(bez(K, np.arange(t) / t if np.isscalar(t) else t))
    return np.vstack(out)


def as_written(P):
    return np.float32(P @ R + AT).astype(float)


def off(curve, curves):
    X = curve.at(np.linspace(0, 1, 4000, endpoint=False))
    fine = np.vstack([bez(K, np.linspace(0, 1, 4000)) for K in curves]) @ R + AT
    from scipy.spatial import cKDTree
    return float(cKDTree(fine).query(X)[0].max())


HALVES = [0.0, 0.25, 0.5, 0.625, 0.75]


@pytest.mark.parametrize("steps", [4, 3, 5, 9, HALVES], ids=["four", "three", "five", "nine", "halves"])
def test_a_star_of_drawn_curves_is_read_whole_and_exactly(steps):
    curves = star()
    got = D.loop(as_written(corners(curves, [steps] * 24)), S, 1e-4, 2e-4)
    assert got is not None and got[1:] == (24, 0)
    assert off(got[0], curves) < 1.5e-3                     # (half the check's own spacing; the chords' sag is far more)
    assert off(got[0], curves) < 0.2 * max(np.linalg.norm(K[0] - 2 * K[1] + K[2]) for K in curves) / 4 / (4 if steps == 3 else 3) ** 2 + 1.5e-3


def cut(K, t):
    """One curve as two that meet at its parameter t."""
    a, b = K[0] + t * (K[1] - K[0]), K[1] + t * (K[2] - K[1])
    M = a + t * (b - a)
    return [np.array([K[0], a, M]), np.array([M, b, K[2]])]


def test_short_curves_are_known_by_their_neighbours():
    """Curves of two chords and of one between curves of four: the one chord by its two directions alone, and it is said."""
    curves = star()
    got = D.read(as_written(corners(curves, [4, 2, 4, 4] * 6)), S)
    assert got is not None and len(got[0]) == 24 and got[1] == 0
    curves = [half for k, K in enumerate(star()) for half in (cut(K, 0.15) if k % 4 == 1 else [K])]
    P = as_written(corners(curves, [1 if k % 5 == 1 else 4 for k in range(30)]))
    assert D.read(P, S)[1] == 6 and len(D.read(P, S)[0]) == 30
    assert off(D.loop(P, S, 1e-4, 2e-4)[0], curves) < 1.5e-3


@pytest.mark.parametrize("n", [1, 2])
def test_two_short_curves_side_by_side_are_left_alone(n):
    curves = star()
    assert D.read(as_written(corners(curves, [4, n, n, 4] * 6)), S) is None


def test_curves_of_two_chords_everywhere_are_left_alone():
    assert D.read(as_written(corners(star(), [2] * 24)), S) is None


def test_one_chord_that_turns_or_stands_off_more_than_the_others_is_no_curve():
    A, B, before, after = np.zeros(2), np.array([1.0, 0.0]), np.array([-1.0, -0.3]), np.array([2.0, -0.3])
    turn, high = 2 * np.arctan(0.3), 0.075
    C = D._one(A, B, before, after, turn * 1.001, high * 1.001)
    assert C is not None and np.allclose(C, [0.5, 0.15])
    assert D._one(A, B, before, after, turn * 0.999, high * 1.001) is None
    assert D._one(A, B, before, after, turn * 1.001, high * 0.999) is None
    assert D._one(A, B, before, np.array([2.0, 0.3]), 3.0, 3.0) is None          # (the two directions never meet between the ends)


def ring(n, f=lambda a: 1.0):
    a = 2 * np.pi * np.arange(n) / n
    return 8 * np.array([f(x) for x in a])[:, None] * np.c_[np.cos(a), np.sin(a)]


@pytest.mark.parametrize("P", [ring(24), ring(96), ring(24, lambda a: 0.7 if round(a * 12 / np.pi) % 2 else 1.0), ring(60, lambda a: 1 + 0.2 * np.cos(3 * a)),
                               np.array([1.0, 0.6]) * ring(48), ring(8)],
                         ids=["round", "fine round", "gear", "waves", "ellipse", "octagon"])
def test_what_isnt_drawn_so_is_left_alone(P):
    assert D.read(as_written(P), S) is None


def test_a_cubic_spline_laid_evenly_is_left_alone():
    from scipy.interpolate import CubicSpline
    a = 2 * np.pi * np.arange(10) / 10
    Q = 8 * (1 + 0.2 * np.sin(5 * a + 1) * np.cos(2 * a))[:, None] * np.c_[np.cos(a), np.sin(a)]
    c = CubicSpline(np.arange(11), np.vstack([Q, Q[:1]]), bc_type="periodic")
    for n in (30, 60, 200):
        assert D.read(as_written(c(np.arange(n) * 10 / n)), S) is None


def test_a_piece_of_a_finely_laid_spline_is_no_curve_of_its_own():
    """Three or four of its corners keep a quadratic curve's places, but so do the next ones along: that is what tells it."""
    from scipy.interpolate import CubicSpline
    a = 2 * np.pi * np.arange(8) / 8
    Q = 8 * (1 + 0.1 * np.sin(3 * a))[:, None] * np.c_[np.cos(a), np.sin(a)]
    P = as_written(CubicSpline(np.arange(9), np.vstack([Q, Q[:1]]), bc_type="periodic")(np.arange(900) * 8 / 900))
    W = P[(np.arange(900)[:, None] + np.arange(4)) % 900]
    assert (D._off(W, np.tile([1 / 3, 2 / 3], (900, 1)))[1] <= 2 * D.SIGMAS * S).sum() > 500
    assert D._curves(P, S) == []


@pytest.mark.parametrize("steps", [4, [4, 2, 4, 4] * 6], ids=["long curves", "one of two chords"])
def test_a_joint_that_isnt_smooth_leaves_the_outline_alone(steps):
    curves = star()
    curves[1] = curves[1] + np.array([[0, 0], [0.004, 0.002], [0, 0]])      # (its middle point moved: a curve still, met at an angle)
    P = as_written(corners(curves, [steps] * 24 if steps == 4 else steps))
    assert D.read(P, S) is None and D.read(as_written(corners(star(), [steps] * 24 if steps == 4 else steps)), S) is not None


def test_a_corner_off_its_place_leaves_the_outline_alone():
    P = as_written(corners(star(), [4] * 24))
    for i in (1, 40):
        Q = P.copy()
        Q[i] += [3e-4, 0.0]
        assert D.read(Q, S) is None


def test_corners_between_the_outlines_own_say_curve_or_flat():
    curves = star()
    P = as_written(corners(curves, [4] * 24))
    on = as_written(np.vstack([bez(K, [0.1, 0.4, 0.85]) for K in curves])) + 1e-3 * np.sin(np.arange(144)).reshape(-1, 2)
    flat = 0.6 * P + 0.4 * np.roll(P, -1, axis=0)
    assert D.loop(P, S, 1e-4, 2e-4, on) is not None
    assert D.loop(P, S, 1e-4, 2e-4, flat) is None
    assert D.loop(P, S, 1e-4, 2e-4, flat[:0]) is not None


def wall(curves=None, steps=4, z=(0.0, 5.0)):
    curves = curves or star()
    P = np.float32(corners(curves, [steps] * len(curves))).astype(float)
    curve = D.loop(P, S / 8, 1e-4, 2e-4)[0]
    mot = sweep.Motion("extrusion", np.zeros(3), [0.0, 0.0, 1.0])
    # (the motion's own plane: its u and v, not the drawing's x and y)
    Q = np.asarray(mot.to_profile(np.c_[P, np.zeros(len(P))])[0], float)[:, :2]
    curve = D.loop(Q, S / 8, 1e-4, 2e-4)[0]
    return sweep.SweptSurface(mot, curve, (0.0, 1.0), z, 1e-4), P


def test_the_two_halves_meet_go_on_exactly_and_are_of_degree_two():
    w, P = wall()
    a, b = w.halves()
    assert a.twin is b and b.twin is a
    for one, other in ((a, b), (b, a)):
        ends = one.curve.at([0.0, 1.0])
        assert np.abs(ends - other.curve.at([1.0, 0.0])).max() < 1e-9
        past = one.curve.at([-0.04, -0.01, 1.01, 1.04])
        assert other.curve.nearest(past)[0].max() < 1e-5            # (past its end a half is the other half's own curve)
        g = one.geom()
        assert (g.UDegree(), g.VDegree(), g.NbVPoles()) == (2, 1, 2) and g.NbUPoles() < 24
        s = np.linspace(-0.05, 1.05, 300)
        X = one.X(s, np.full(300, 2.0))
        u, v = (s + 0.05) / 1.1, (2.0 - one.t_range[0]) / np.ptp(one.t_range)
        assert max(np.linalg.norm(np.array(g.Value(float(x), float(v)).Coord()) - p) for x, p in zip(u, X)) < 1e-9
    half = w.half_of(np.c_[P, np.full(len(P), 1.0)])
    assert 40 < half.sum() < 56
    # (cut in the middles of two hollows that face each other, where the star bends least)
    assert np.allclose(np.linalg.norm(a.curve.at([0.0, 1.0]), axis=1), 2.7, atol=1e-5)


@pytest.mark.parametrize("roll", [0, 5, 22])
def test_the_cut_doesnt_hang_on_where_the_outline_starts(roll):
    P = np.roll(as_written(corners(star(), [4] * 24)), -roll, axis=0)
    c = D.loop(P, S, 1e-4, 2e-4)[0]
    assert np.allclose(np.linalg.norm((c.at([0.0, 0.5]) - AT), axis=1), 2.7, atol=1e-5)


def test_a_half_takes_as_many_curves_past_its_end_as_its_surface_reaches():
    curves = [half for k, K in enumerate(star()) for half in (cut(K, 0.03) if k % 4 == 0 else [K])]
    P = as_written(corners(curves, [4 if np.linalg.norm(K[2] - K[0]) > 0.2 else 1 for K in curves]))
    c, n, single = D.loop(P, S, 1e-4, 2e-4)
    assert (n, single) == (30, 6)
    for h in (c.a, c.b):
        assert h.joints[0] <= -D.PAST and h.joints[-1] >= 1 + D.PAST
        assert c.nearest(h.at(np.linspace(-D.PAST, 1 + D.PAST, 200)))[0].max() < 2e-5


def points_on(curve, n=400):
    return np.array([curve.Value(float(t)).Coord() for t in np.linspace(curve.FirstParameter(), curve.LastParameter(), n)])


@pytest.mark.parametrize("other, height", [
    (fitting.Plane([0, 0, 4.0], [0, 0, 1.0]), lambda p: np.full(len(p), 4.0)),
    (fitting.Plane([0, 0, 4.0], [0.2, -0.1, 1.0]), lambda p: 4.0 - 0.2 * p[:, 0] + 0.1 * p[:, 1]),
    (fitting.Cone([0, 0, 1.0], [0, 0, 1.0], np.radians(71.0)), lambda p: 1.0 + np.linalg.norm(p, axis=1) / np.tan(np.radians(71.0))),
    (fitting.Cylinder([0, 0, 0], [0, 1.0, 0], 7.0), lambda p: np.sqrt(49.0 - p[:, 0] ** 2)),
    (fitting.Sphere([0, 0, -3.0], 9.0), lambda p: -3.0 + np.sqrt(81.0 - (p ** 2).sum(1)))],
    ids=["plane", "slanting plane", "cone", "cylinder", "sphere"])
def test_a_border_lies_where_the_wall_meets_a_plane_or_a_round_surface(other, height):
    w, P = wall(z=(0.0, 9.0))
    for half in w.halves():
        mine = P[half.curve.nearest(np.asarray(w.motion.to_profile(np.c_[P, np.zeros(len(P))])[0], float)[:, :2])[0] < 1e-5]
        s = half.foot(np.c_[mine, np.zeros(len(mine))])[0]
        keep = (s > -1e-9) & (s < 1 + 1e-9)
        mine = mine[keep][np.argsort(s[keep])]
        X = np.c_[mine, height(mine)]
        X[1:-1] += 1e-3 * np.sin(np.arange(3 * len(X) - 6)).reshape(-1, 3)      # (a mesh's corners there are put only nearly)
        for way in (1, -1):
            curve, miss, ends = D.rim(half, other, X[::way], 2e-6)
            C = points_on(curve)
            assert miss <= 2e-6 and ends < 1e-5
            assert np.linalg.norm(C[0] - X[::way][0]) < 1e-5 and np.linalg.norm(C[-1] - X[::way][-1]) < 1e-5
            assert np.abs(other.distance(C)).max() < 4e-6 and np.abs(half.distance(C)).max() < 1.5e-5


def test_there_is_no_border_with_a_surface_the_walls_lines_never_cross():
    w, P = wall(z=(0.0, 9.0))
    half = w.halves()[0]
    s = np.linspace(0.1, 0.4, 9)
    X = half.X(s, np.full(9, 4.0))
    assert D.rim(half, fitting.Plane([0, 0, 0], [1.0, 0, 0]), X, 2e-6) is None                 # (stands along the wall)
    assert D.rim(half, fitting.Sphere([0, 0, 0], 1.0), X, 2e-6) is None                        # (out of reach)
    assert D.rim(half, fitting.Plane([0, 0, 4.0], [0, 0, 1.0]), X[[0, 3, 2, 5]], 2e-6) is None      # (points that go back on themselves)
    assert D.rim(half, types.SimpleNamespace(kind="torus"), X, 2e-6) is None


def prism(P, z=5.0, deep=1):
    """A closed star-shaped block: the outline's wall in two triangles a chord (deep: rows of them), a fan from the middle at top and bottom."""
    n, V = len(P), [np.c_[P, np.full(len(P), z * k / deep)] for k in range(deep + 1)]
    V = np.vstack(V + [[[0, 0, 0], [0, 0, z]]])
    F, j = [], np.roll(np.arange(n), -1)
    for k in range(deep):
        lo, hi = k * n, (k + 1) * n
        F += [(lo + i, lo + j[i], hi + j[i]) for i in range(n)] + [(lo + i, hi + j[i], hi + i) for i in range(n)]
    top = deep * n
    F += [(n * (deep + 1), j[i], i) for i in range(n)] + [(n * (deep + 1) + 1, top + i, top + j[i]) for i in range(n)]
    return np.float32(V).astype(float), np.array(F)


def segment(V, F, tol=1.0):
    from mmm import precision
    N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    N /= np.linalg.norm(N, axis=1)[:, None]
    sides, nb = {}, np.full((len(F), 3), -1)
    for t, f in enumerate(F):
        for c in range(3):
            sides.setdefault(tuple(sorted((int(f[c]), int(f[(c + 1) % 3])))), []).append((t, c))
    for (a, i), (b, j) in sides.values():
        nb[a, i], nb[b, j] = b, a
    said = []
    s = types.SimpleNamespace(V=V, F=F, nb=nb, fn=N, tiny=np.zeros(len(F), bool), label=np.full(len(F), -1), regions=[], tol=tol, tol_mid=0.5, said=said,
                              precision=precision.of_mesh(V, F, [], name="made"), report=types.SimpleNamespace(log=said.append), sense_of=lambda p, f: 1)
    s.flat = np.abs(N[:, 2]) > 0.5
    return s


def laid(s):
    taken = np.zeros(len(s.F), bool)
    return D.lay(s, [np.eye(3)[k] for k in range(3)], s.flat, 0.05, 2.4e-4, 1e-4, taken), taken


@pytest.mark.parametrize("deep", [1, 3])
def test_the_step_takes_the_whole_wall_and_nothing_else(deep):
    s = segment(*prism(corners(star(), [4] * 24), deep=deep))
    n, taken = laid(s)
    assert n == 1 and (taken == ~s.flat).all() and len(s.regions) == 2
    assert all(r.prim.locked and r.prim.stated and r.prim.designed for r in s.regions)
    for k, r in enumerate(s.regions):
        assert (s.label[r.faces] == k).all() and 0.4 < len(r.faces) / taken.sum() < 0.6
        assert np.abs(r.prim.distance(s.V[np.unique(s.F[r.faces])])).max() < 1e-5
    assert "24 curves of degree two" in s.said[0]


def test_corners_with_an_edge_to_another_across_the_wall_state_the_outline_without_a_flat_end():
    s = segment(*prism(corners(star(), [4] * 24)))
    walls, s.flat = ~s.flat, np.zeros(len(s.F), bool)
    n, taken = laid(s)
    assert n == 1 and (taken == walls).all()


def test_strips_that_count_as_big_flats_are_chords_all_the_same():
    s = segment(*prism(corners(star(), [4] * 24)))
    s.flat = s.flat | np.isin(np.arange(len(s.F)), [0, 96, 7, 103])
    n, taken = laid(s)
    assert n == 1 and (taken == (np.abs(s.fn[:, 2]) < 0.5)).all()


@pytest.mark.parametrize("P", [ring(24), ring(24, lambda a: 0.7 if round(a * 12 / np.pi) % 2 else 1.0)], ids=["round", "gear"])
def test_the_step_leaves_other_walls(P):
    s = segment(*prism(P))
    n, taken = laid(s)
    assert n == 0 and not taken.any() and not s.regions and (s.label == -1).all()


def test_an_open_wall_has_no_closed_outline():
    V, F = prism(corners(star(), [4] * 24))
    s = segment(V, F)
    s.tiny[[5, 101]] = True             # (one chord's two triangles aren't gathered)
    assert laid(s)[0] == 0


def test_only_pieces_that_go_round_are_looked_at():
    V, F = prism(ring(12), deep=3)
    s = segment(V, F)
    walls = ~s.flat
    assert [len(w) for w in D._closed_walls(F, s.nb, walls)] == [72]
    for hole in ([30], [30, 42]):               # (a wall with a window in it still goes round)
        gone = walls.copy()
        gone[hole] = False
        assert [len(w) for w in D._closed_walls(F, s.nb, gone)] == [72 - len(hole)]
    cut = walls.copy()
    cut[[3, 15, 27, 39, 51, 63]] = False        # (one chord's strip from top to bottom)
    assert D._closed_walls(F, s.nb, cut) == [] and D._closed_walls(F, s.nb, ~walls) == []
    two = np.vstack([F, F + len(V)])
    s2 = segment(np.vstack([V, V + [40.0, 0, 0]]), two)
    assert [(len(w), w.min() // len(F), w.max() // len(F)) for w in D._closed_walls(two, s2.nb, ~s2.flat)] == [(72, 0, 0), (72, 1, 1)]


def test_corners_over_one_point_are_one_point_and_their_number_costs_no_memory():
    import tracemalloc
    rng = np.random.default_rng(3)
    P = as_written(corners(star(), [4] * 24))
    near = 8 * D.SIGMAS * S
    Q = np.vstack([P + rng.uniform(-3 * S, 3 * S, P.shape) for _ in range(600)])      # (600 rows of corners, each off by the rounding)
    D._one_point(Q[:960], near)
    tracemalloc.start()
    n, node = D._one_point(Q, near)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert n == len(P) and (node.reshape(600, -1) == node[:len(P)]).all() and len(np.unique(node[:len(P)])) == len(P)
    assert peak < 30 * Q.nbytes                 # (all pairs would take 300 times as much as the corners)
    two = np.array([[0.0, 0.0], [0.9 * near, 0.0], [5.0, 5.0], [5.0 + 1.6 * near, 5.0]])
    assert D._one_point(two, near)[0] == 3


def test_the_same_mesh_asked_again_is_answered_from_memory(monkeypatch):
    from mmm import keptcheck
    V, F = prism(corners(star(), [4] * 24))
    kept, calls, real = {}, [], D._read_walls
    monkeypatch.setattr(D, "_read_walls", lambda *a: calls.append(1) or real(*a))
    made = []
    for ask in range(3):
        s = segment(V, F)
        s.label[:] = 0 if ask else -1           # (what was found before doesn't matter)
        taken = np.zeros(len(F), bool)
        assert D.lay(s, [np.eye(3)[k] for k in range(3)], s.flat, 0.05, 2.4e-4, 1e-4, taken, kept) == 1
        made.append((taken, [r.faces for r in s.regions], [r.prim for r in s.regions], list(s.said)))
        if ask == 1:
            monkeypatch.setattr(keptcheck, "ON", True)
    assert len(calls) == 2                      # (the third time only because the check is on: it reads afresh and compares)
    for taken, faces, prims, said in made[1:]:
        assert (taken == made[0][0]).all() and all((a == b).all() for a, b in zip(faces, made[0][1])) and said == made[0][3]
        assert not any(p is q for p in prims for q in made[0][2])       # (each segmentation has surfaces of its own)


def test_a_wall_the_last_check_would_mark_is_left_as_it_was():
    V, F = prism(corners(star(), [4] * 24))
    need = D._needs(V, F, wall()[0], np.flatnonzero(np.abs(segment(V, F).fn[:, 2]) < 0.5))
    assert 1e-4 < need < 0.05
    s = segment(V, F, tol=1.01 * need)
    assert laid(s)[0] == 1
    s = segment(V, F, tol=0.99 * need)
    n, taken = laid(s)
    assert n == 0 and not taken.any() and "left as it was" in s.said[0]


def write(path, V, F):
    rec = np.zeros(len(F), dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    rec["v"] = V[F]
    path.write_bytes(b"made" + bytes(76) + np.uint32(len(F)).tobytes() + rec.tobytes())


@pytest.fixture(scope="module")
def converted(tmp_path_factory):
    """The star block through the whole engine, the switch off and on: (the result, the saved shape) each."""
    from mms2c import merged
    from mmm import stepio
    at, out = tmp_path_factory.mktemp("star"), {}
    V, F = prism(corners(star(), [6] * 24))
    write(at / "star.stl", V, F)
    was = cad._DRAWN_OUTLINE
    try:
        for on in (False, True):
            cad._DRAWN_OUTLINE = on
            path = str(at / f"star_{on}.step")
            out[on] = merged.convert_file(str(at / "star.stl"), path), stepio.read_step(path)
    finally:
        cad._DRAWN_OUTLINE = was
    return V, F, out


def test_the_star_comes_out_as_two_drawn_halves_with_exact_borders(converted):
    from OCP.BRep import BRep_Tool
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    from mmm import stepio
    V, F, out = converted
    res, shape = out[True]
    assert res["valid"] and res["solids"] == 1 and res["faces"] == 4
    x, walls = TopExp_Explorer(shape, TopAbs_FACE), 0
    while x.More():
        a = BRepAdaptor_Surface(TopoDS.Face(x.Current()))
        if not str(a.GetType()).endswith("Plane"):
            walls += 1
            assert (a.BSpline().UDegree(), a.BSpline().VDegree()) == (2, 1)
        x.Next()
    assert walls == 2
    x = TopExp_Explorer(shape, TopAbs_EDGE)
    while x.More():
        assert BRep_Tool.Tolerance_s(TopoDS.Edge(x.Current())) < 2e-5
        x.Next()
    K = np.array(star())
    t = (np.arange(4000) + 0.5) / 4000
    drawn = 5.0 * 0.5 * sum((lambda X, dX: np.mean(X[:, 0] * dX[:, 1] - X[:, 1] * dX[:, 0]))(bez(k, t), 2 * (1 - t)[:, None] * (k[1] - k[0]) + 2 * t[:, None] * (k[2] - k[1])) for k in K)
    assert abs(stepio.volume(shape) / drawn - 1) < 1e-5
    # (with the switch off the wall is no such surface: what this step is for)
    assert abs(stepio.volume(out[False][1]) / drawn - 1) > 1e-5


def test_the_sag_allowed_doesnt_hang_on_the_order_of_the_triangles(converted, monkeypatch):
    """A point on the wall lies over the flat top's triangles too. Which triangle comes first in the file decided what it was allowed."""
    V, F, out = converted
    shape, flat = out[True][1], np.abs(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])[:, 2]) > 1e-6
    tol = 1.2 * D._needs(V, F, wall(steps=6)[0], np.flatnonzero(~flat))
    said = {}
    for cured in (False, True):
        monkeypatch.setattr(fidelity, "SAG_FACING", cured)
        said[cured] = [bool(fidelity.compare(shape, [(V, F[np.argsort(o, kind="stable")])], tol)["face_off"]) for o in (flat, ~flat)]
    assert said[True] == [False, False]
    assert said[False] == [False, True]
