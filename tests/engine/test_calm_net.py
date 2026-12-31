"""The calm net (DESIGN_CALM_NET): few irregular points, a clean closed net, and nothing changed while the switch is off."""
import numpy as np
import pytest

import mms2c  # noqa: F401
from mmm import calmnet, patchmerge, smooth, smoothborder
from mmm.meshio import Shell


def ball(level, bumps=True):
    """an icosahedron cut finer, on a lumpy ball of about 40 across"""
    g = (1 + 5 ** .5) / 2
    V = np.array([(-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1)], float)
    F = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)])
    for _ in range(level):
        E = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
        u, i = np.unique(E, axis=0, return_inverse=True)
        a, b, c = (i.reshape(3, -1) + len(V))
        V = np.vstack([V, V[u].mean(1)])
        F = np.vstack([np.c_[F[:, 0], a, c], np.c_[F[:, 1], b, a], np.c_[F[:, 2], c, b], np.c_[a, b, c]])
    V = V / np.linalg.norm(V, axis=1)[:, None]
    return (V * (20 + 2 * np.sin(3 * V[:, 0] + 1) * np.cos(2 * V[:, 1]) * bumps + 3 * V[:, 2] ** 2)[:, None] if bumps else V * 20), F


def ring(n=60, k=30):
    a, b = np.meshgrid(np.arange(n), np.arange(k), indexing="ij")
    p, q = 2 * np.pi * a.ravel() / n, 2 * np.pi * b.ravel() / k
    V = np.c_[(20 + 6 * np.cos(q)) * np.cos(p), (20 + 6 * np.cos(q)) * np.sin(p), 6 * np.sin(q)]
    i = lambda x, y: (x % n).ravel() * k + (y % k).ravel()     # noqa: E731
    A, B, C, D = i(a, b), i(a + 1, b), i(a + 1, b + 1), i(a, b + 1)
    return V, np.vstack([np.c_[A, B, C], np.c_[A, C, D]])


@pytest.mark.parametrize("quads", (300, 1400))
def test_a_lumpy_ball_has_a_box_s_eight_points(quads):
    V, F = ball(4)
    X, Q, _ = calmnet.CalmNet(V, F).net(quads)
    assert smooth.check_quad_mesh(X, Q) == (True, "")
    val = np.bincount(Q.ravel())
    assert sorted(val[val != 4]) == [3] * 8
    assert 0.7 * quads < len(Q) < 1.3 * quads
    tri = np.vstack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
    assert smooth.signed_volume(X, tri) > 0


def test_a_ring_needs_none():
    V, F = ring()
    X, Q, _ = calmnet.CalmNet(V, F).net(600)
    assert len(X) == len(Q)                                 # a closed surface with one hole
    assert (np.bincount(Q.ravel()) == 4).all()


def test_a_made_pair_is_cancelled():
    """a five and a three put into the crosses by hand undo each other again"""
    V, F = ball(3)
    m = calmnet.Tri(V, F)
    p, t0 = calmnet.first_field(m)
    fl = calmnet.Field(m, t0)
    p, _, _, E, k, _ = calmnet.calm_field(m, fl, p)
    far = np.nonzero(k == 0)[0]
    h = next(h for h in range(3 * m.n) if m.a[h] in far and m.b[h] in far)
    q = p.copy()
    q[h] += 1
    q[m.twin[h]] -= 1
    assert (fl.index(fl.solve(q)[1]) != 0).sum() == 10
    _, _, _, E2, k2, gone = calmnet.calm_field(m, fl, q)
    assert gone == 1 and (k2 != 0).sum() == 8 and E2 <= E * 1.001


def can(n=96):
    """a round can 20 across and 15 high, its lids fans without a point inside but the middle"""
    a = 2 * np.pi * np.arange(n) / n
    c = np.c_[10 * np.cos(a), 10 * np.sin(a)]
    V = np.vstack([np.c_[c, np.zeros(n)], np.c_[c, np.full(n, 15.0)], [[0, 0, 0], [0, 0, 15]]])
    i, j = np.arange(n), np.roll(np.arange(n), -1)
    return V, np.vstack([np.c_[i, j, n + j], np.c_[i, n + j, n + i], np.c_[np.full(n, 2 * n), j, i], np.c_[np.full(n, 2 * n + 1), n + i, n + j]])


def test_no_face_runs_over_a_sharp_edge(monkeypatch):
    """a can's rims are lines of the net, and its solid keeps them sharp"""
    from OCP.BRepCheck import BRepCheck_Analyzer

    V, F = can()
    X, Q, crease = calmnet.CalmNet(V, F).net(600)
    on = np.unique(Q.reshape(-1)[crease])
    assert len(on) and np.allclose(np.hypot(X[on, 0], X[on, 1]), 10, atol=.1)
    assert np.minimum(abs(X[on, 2]), abs(X[on, 2] - 15)).max() < .1
    monkeypatch.setattr(calmnet, "ON", True)
    sh, info = smooth.smooth_shell(Shell(V, F), 0.05, 1322)
    assert BRepCheck_Analyzer(sh).IsValid()
    assert info["patches"] <= 24 and info["dev99"] <= 0.05


def test_a_chip_on_a_sharp_rim_does_not_open_it():
    """two triangles bridging the rim made both of its neighbours one area, and the rim was lost"""
    V, F = can()
    n = 96
    V = np.vstack([V, (V[0] + V[1] + V[n]) / 3 + [0.0, 0.0, -2.5]])      # a dent beside the rim makes a chip there
    F = np.vstack([F[1:], [[0, 1, len(V) - 1], [1, n + 1, len(V) - 1], [n + 1, 0, len(V) - 1]]])
    m = calmnet.Tri(V, F)
    from scipy import sparse
    from scipy.sparse.csgraph import connected_components
    ok = np.nonzero(~m.sharp)[0]
    k, area = connected_components(sparse.coo_matrix((np.ones(len(ok)), (ok // 3, m.twin[ok] // 3)), shape=(m.n, m.n)), directed=False)
    assert k == 3


def test_an_open_mesh_is_refused():
    V, F = ball(3)
    with pytest.raises(calmnet.CalmError):
        calmnet.CalmNet(V, F[1:])


def test_smooth_shell_gives_few_faces_near_the_mesh(monkeypatch):
    from OCP.BRepCheck import BRepCheck_Analyzer

    V, F = ball(4)
    monkeypatch.setattr(calmnet, "ON", True)
    sh, info = smooth.smooth_shell(Shell(V, F), 0.05, 1322)
    assert BRepCheck_Analyzer(sh).IsValid()
    assert info["patches"] <= 24 and info["devmax"] <= 0.05


def test_off_the_net_is_never_asked(monkeypatch):
    V, F = ball(3)
    monkeypatch.setattr(calmnet, "ON", False)
    monkeypatch.setattr(calmnet, "calm_cage", lambda *a, **k: pytest.fail("asked"))
    assert smooth.smooth_shell(Shell(V, F), 0.05, 200)[1]["patches"] > 6
    assert patchmerge.LARGE_CELLS == 57


@pytest.mark.parametrize("quads", (1500, 3300))
def test_no_irregular_point_falls_on_a_smooth_rim(quads):
    """rounded onto the rim, an irregular point leaves the lid a quad with a corner of 180 degrees, and the lid leaves its plane"""
    V, F = can()
    X, Q, crease = calmnet.CalmNet(V, F).net(quads)
    val = np.bincount(Q.ravel())
    assert (val[np.unique(Q.reshape(-1)[crease])] == 4).all()
    assert sorted(val[val != 4]) == [3] * 8


# ---------------------------------------------------------------- each part of the change, so that none can be taken out unnoticed


def test_a_crease_is_a_true_edge_of_the_fitted_net():
    """Without its own curve on both sides of the rim, the fit rounds it: the can's rim points come off the circle and the lids' corners off their planes.
    The same net is fitted with the curve and without it. How far off either ends changes with the processor (another net), which of the two is closer doesn't."""
    V, F = can()
    X, Q, crease = calmnet.CalmNet(V, F).net(600)
    assert crease.any()
    on = np.unique(Q.reshape(-1)[crease])

    def off(curve):
        cage = calmnet.CreasedCage(X, Q, crease)
        if not curve:                       # (only the curve goes: the net and its sharp edges stay)
            plain = smooth.QuadCage(X, Q)
            cage.Enext, cage.Eprev, cage.Corner = plain.Enext, plain.Eprev, plain.Corner
            cage.bezier = cage._bezier_matrix()
        P = (cage.Corner @ smooth.fit_cage(cage, V, F)[0])[on]
        return np.minimum(abs(P[:, 2]), abs(P[:, 2] - 15)).max(), abs(np.hypot(P[:, 0], P[:, 1]) - 10).max()

    (plane, circle), (plane_without, circle_without) = off(True), off(False)
    assert plane < plane_without
    assert circle < circle_without


def test_a_leaning_wall_does_not_drag_the_foot(monkeypatch):
    """Beside a crease only what turns less than a sharp edge is the same side. A cone's wall and its foot meet at 50 degrees: their normals agree by more than the usual 0.2."""
    seen = []
    real = smooth._same_side_nearest
    monkeypatch.setattr(smooth, "_same_side_nearest", lambda *a, **k: seen.append(k.get("min_cos", 0.2)) or real(*a, **k))
    V, F = can()
    V[:96, :2] *= 2.2                       # (the foot wider than the lid: the wall leans)
    cage = calmnet.CreasedCage(*calmnet.CalmNet(V, F).net(600))
    smooth.fit_cage(cage, V, F, iters=1)
    assert seen and min(seen) == pytest.approx(np.cos(np.radians(calmnet.SHARP)))
    seen.clear()
    V, F = ball(3)
    smooth.fit_cage(calmnet.CreasedCage(*calmnet.CalmNet(V, F).net(400)), V, F, iters=1)
    assert seen and max(seen) == 0.2


def test_one_bad_face_is_halved_alone(monkeypatch):
    """A face that fails the check costs itself, not all the large ones."""
    from OCP import BRepCheck

    V, F = ball(4)
    cage = calmnet.CreasedCage(*calmnet.CalmNet(V, F).net(600))
    X = smooth.fit_cage(cage, V, F)[0]
    whole = patchmerge.build_checked_shell(cage, X, 0.05)[1]
    real, rounds = BRepCheck.BRepCheck_Analyzer, []

    class Once:
        """The first shell is no good, and of its faces the first of more than one patch."""
        def __init__(self, shape):
            self.ok, self.shape = real(shape).IsValid(), shape

        def IsValid(self):
            if str(self.shape.ShapeType()).endswith("SHELL"):
                rounds.append(1)
                return self.ok and len(rounds) > 1
            first = next(f for f, pl in cage.built if len(pl) > 1)
            return self.ok and not self.shape.IsSame(first)
    monkeypatch.setattr(BRepCheck, "BRepCheck_Analyzer", Once)
    made = {}
    sh, n, sound = patchmerge.build_checked_shell(cage, X, 0.05, verts=made)
    assert sound and len(rounds) == 2 and whole < n <= whole + 4
    assert made                             # (the corners of the shell that stands are handed back)


@pytest.mark.parametrize("theirs, calm_stays", [((0.2, 0.9), True), ((0.01, 0.9), True), ((0.01, 0.02), False)])
def test_the_calm_net_goes_only_where_the_other_is_nearer_on_both_counts(monkeypatch, theirs, calm_stays):
    """A flower's petals: the remesher's net nearer for 99% of it and 1.1 off at its worst, the calm one 0.25."""
    V, F = ball(3)
    cage = calmnet.CreasedCage(*calmnet.CalmNet(V, F).net(400))
    X, *_ = smooth.fit_cage(cage, V, F)
    monkeypatch.setattr(calmnet, "ON", True)
    monkeypatch.setattr(calmnet, "calm_cage", lambda *a, **k: (cage, X, 0.09, 0.25, False))
    monkeypatch.setattr(calmnet, "off_mesh", lambda *a, **k: theirs)
    used = []
    real = smooth._shell_of
    monkeypatch.setattr(smooth, "_shell_of", lambda c, *a: used.append(c) or real(c, *a))
    smooth.smooth_shell(Shell(V, F), 0.05, 200)
    assert (used[0] is cage) == calm_stays


def test_a_pair_closer_than_a_quad_or_so_is_cancelled(monkeypatch):
    """A five and a three nearer than CLOSE quads leave a face too thin to draw, whatever the whole field gains by them."""
    V, F = ball(3)
    calm = calmnet.CalmNet(V, F)
    asked = []
    real = calmnet.calm_field
    monkeypatch.setattr(calmnet, "calm_field", lambda m, fl, p, near=0.0: asked.append(near) or real(m, fl, p, near))
    calm.closest = 0.0
    calm._sheet(1.0)
    assert asked == [1.0]
    asked.clear()
    calm.closest = np.inf
    calm._sheet(1.0)
    assert not asked


def test_the_distance_is_read_both_ways():
    """A net with a blister stands off a mesh whose own points all lie on it."""
    V, F = ball(4, bumps=False)
    cage = calmnet.CreasedCage(*calmnet.CalmNet(V, F).net(1200))
    X = smooth.fit_cage(cage, V, F)[0]
    flat = calmnet.off_mesh(cage, X, V, F)[0]
    top = np.argsort(-X[:, 2])[:40]
    Y = X.copy()
    Y[top] *= 1.05
    few = F[(V[F].mean(1)[:, 2] < 17)]              # (the mesh's points under the blister left out: from its side nothing is seen)
    assert flat < 0.05 and calmnet.off_mesh(cage, Y, V, F)[0] > 0.3 and calmnet.off_mesh(cage, Y, V, few)[0] > flat


# ---------------------------------------------------------------- the search for the size, and what is refused


def test_no_size_is_asked_twice_and_a_failure_goes_back():
    """Nets above 2,000 quads can't be had; the search comes back between the last good size and that one, and asks nothing again."""
    asked, fitted = [], []

    def net(size):
        asked.append(size)
        if size > 2000:
            raise calmnet.CalmError("a fold")
        return None, np.zeros((int(size) // 100 * 100, 4))

    def fit(found):
        n = len(found[1])
        fitted.append(n)
        return n, 60.0 / n, 60.0 / n
    best = calmnet.search(net, fit, 0.032, 1000, 9000)
    assert len(set(asked)) == len(asked) and len(set(fitted)) == len(fitted)
    assert best[0] == max(fitted) and 1700 <= best[0] <= 2000 and best[3]


def test_a_size_beside_one_already_asked_is_not_asked_again(monkeypatch):
    """Each size is asked with its neighbours; where the next size lies among them, only the new ones are asked."""
    asked = []

    def fold(size):
        asked.append(size)
        raise calmnet.CalmError("a fold")
    monkeypatch.setattr(calmnet, "NUDGES", (1.0, 1.5, 1.0))
    assert calmnet.search(fold, None, 0.1, 1500, 99999) is None
    assert asked == [1500, 2250, 3375]


def test_two_sizes_without_a_net_are_enough():
    asked = []

    def uneven(size):
        asked.append(size)
        raise calmnet.Uneven("a step came out between two whole numbers")
    assert calmnet.search(uneven, None, 0.1, 1500, 99999) is None and len(asked) == calmnet.BARREN      # (its neighbours were gone through already)
    asked.clear()

    def fold(size):
        asked.append(size)
        raise calmnet.CalmError("a fold")
    assert calmnet.search(fold, None, 0.1, 1500, 99999) is None and len(asked) == calmnet.BARREN * len(calmnet.NUDGES)


def test_a_map_that_folds_before_the_rounding_ends_it(monkeypatch):
    """What is turned over before any number is whole is turned over at every size: no neighbour of the size is asked."""
    V, F = ball(3)
    calm = calmnet.CalmNet(V, F)
    calm.net(400)
    calm._sheets.clear()
    real = calmnet._solver

    def folding(ch, *a):
        ready, free = real(ch, *a)
        free = free.copy()
        free[:5] = free[:5, ::-1]
        return ready, free
    monkeypatch.setattr(calmnet, "_solver", folding)
    asked = []

    def net(size):
        asked.append(size)
        return calm.net(size)
    assert calmnet.search(net, None, 0.1, 400, 99999) is None
    assert len(asked) == calmnet.BARREN


@pytest.mark.parametrize("folded, fits", [((3.0, 3.0, 0, 0), 2), ((3.0, 2.0, 1.0, 1.0), 4), ((3.0, None, 3.0, 0), 4)])
def test_a_finer_net_that_folds_no_less_ends_it(folded, fits):
    """On a thinned figure five nets were fitted, and each folded back on itself."""
    fitted = []

    def fit(found):
        area = folded[len(fitted)]
        fitted.append(area)
        if area == 0:
            return "a net", 0.01, 0.01
        e = calmnet.CalmError("the net folds back on itself")
        e.area = area
        raise e
    best = calmnet.search(lambda size: (None, np.zeros((size, 4))), fit, 0.1, 1500, 999999)
    assert len(fitted) == fits and (best is None) == (0 not in folded[:fits])


def ridge(n=40):
    """A slab whose top has a ridge, sharp at one end and gone at the other."""
    g = np.linspace(-1, 1, n + 1)
    x, y = np.meshgrid(g * 20, g * 20, indexing="ij")
    T = np.stack([x, y, 12 - abs(x) * np.clip((y + 10) / 25, 0, 1)], 2).reshape(-1, 3)
    i = np.arange((n + 1) ** 2).reshape(n + 1, n + 1)
    a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
    return T, np.vstack([np.c_[a, b, c], np.c_[a, c, d]])


def test_an_edge_that_fades_out_is_refused_and_one_that_parts_areas_is_not():
    V, F = ridge()
    assert calmnet.fading(V, F) > 15
    with pytest.raises(calmnet.CalmError, match="ends inside an area"):
        calmnet.refuse_fading(V, F)
    calmnet.refuse_fading(*can())
    calmnet.refuse_fading(*ball(3))


def test_a_field_of_too_many_points_is_refused_early(monkeypatch):
    monkeypatch.setattr(calmnet, "MANY", 5)
    monkeypatch.setattr(calmnet, "calm_field", lambda *a, **k: pytest.fail("the dear part"))
    with pytest.raises(calmnet.CalmError, match="irregular points"):
        calmnet.CalmNet(*ball(3))


# ---------------------------------------------------------------- the calm net between the finds


def test_a_cap_makes_the_softest_rim_sharp():
    """Folded to the side where the area meets it in the sharper edge, whichever way that is."""
    from mmm.meshio import compact, face_normals_areas
    V, F = ball(4, bumps=False)
    for low in (True, False):               # (a ball without its bottom, and the bottom alone: the skin meets the rim from either side)
        top = (V[F].mean(1)[:, 2] > -15) == low
        P, G = compact(V, F[top])
        W, H, loops = smoothborder.capped(P, G, smoothborder.STEEP)
        assert len(loops) == 1 and Shell(W, H).closed
        n, _ = face_normals_areas(W, H)
        h, g = calmnet._edges(H)
        rim = (h // 3 < len(G)) != (g // 3 < len(G))
        assert np.degrees(np.arccos(np.clip((n[h // 3] * n[g // 3]).sum(1), -1, 1)))[rim].min() > calmnet.SHARP + 10


def test_a_foot_and_few_faces(monkeypatch, tmp_path):
    """An egg cut flat: its foot one plane, the rest a handful of faces that end in it, sound when read back."""
    from OCP.BRepCheck import BRepCheck_Analyzer
    from mmm import stepio
    from test_smooth_border import convert, egg, kinds_of

    sh = egg()
    shape, lines = convert(sh, monkeypatch, True, tol=0.06, calm=True)
    stepio.write_step(shape, str(tmp_path / "a.step"))
    back = stepio.read_step(str(tmp_path / "a.step"))
    kinds = kinds_of(back)
    assert BRepCheck_Analyzer(back).IsValid() and kinds.get("plane") == 1 and sum(kinds.values()) <= 13, (kinds, lines)
    assert stepio.volume(back) == pytest.approx(sh.volume, rel=0.003)


def test_where_no_calm_net_comes_the_result_is_the_remeshers_own(monkeypatch):
    """The same faces as with the switch off, and the log says that none was to be had."""
    from test_smooth_border import convert, egg

    def none(*a, **k):
        raise calmnet.CalmError("on purpose")
    monkeypatch.setattr(calmnet, "CalmNet", none)
    sh = egg()
    _, on = convert(sh, monkeypatch, True, calm=True)
    _, off = convert(sh, monkeypatch, True)
    assert [m for m in on if "calm" not in m.lower()] == off and any("on purpose" in m for m in on)


@pytest.mark.parametrize("preset, asked", [("smooth", True), ("auto", False)])
def test_only_the_preset_smooth_asks_for_a_calm_net(monkeypatch, tmp_path, preset, asked):
    """A body that Auto finds sculpted keeps the net it always had, whatever the switch."""
    from mmm import pipeline
    from mmm.meshio import write_stl
    from mmm.report import Reporter

    seen = []
    monkeypatch.setattr(calmnet, "ON", True)
    monkeypatch.setattr(calmnet, "calm_cage", lambda *a, **k: seen.append(1))
    V, F = ball(3)
    write_stl(str(tmp_path / "a.stl"), [[Shell(V, F)]])
    res = pipeline.convert(str(tmp_path / "a.stl"), str(tmp_path / "a.step"), pipeline.Options(preset=preset, quality=0.3), Reporter(quiet=True))
    assert res["preset"] == "smooth" and bool(seen) == asked
