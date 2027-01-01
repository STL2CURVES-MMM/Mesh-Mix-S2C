"""DESIGN_FAR_OWN: each owner's points in the build's fit check are its own draw (fidelity.sample_owned), so they don't
change when another owner changes, or with the order owners are drawn in."""
import numpy as np

import mms2c  # noqa: F401  (imported before numpy's kernels are picked, as the engine does)
from mmm.fidelity import own_seed, sample_owned


def _strip(n):
    """A strip of 2n triangles along x, unit squares, owners 0..n-1 (two triangles each)."""
    V = np.array([[i, j, 0.0] for i in range(n + 1) for j in (0, 1)])
    F = []
    for i in range(n):
        a, b, c, d = 2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 3
        F += [[a, c, b], [b, c, d]]
    return V, np.array(F), np.repeat(np.arange(n), 2)


def _of(P, tri, owner, o):
    return P[owner[tri] == o]


def test_an_owners_points_stand_alone():
    V, F, owner = _strip(5)
    seeds = {o: own_seed(b"mesh", np.nonzero(owner == o)[0]) for o in range(5)}
    P1, t1, _, x1 = sample_owned(V, F, 30.0, owner, seeds, 60)
    # another owner left out, and one drawn with another seed: owner 2's points are the same
    s2 = {o: s for o, s in seeds.items() if o != 4}
    s2[0] = 12345
    P2, t2, _, x2 = sample_owned(V, F, 30.0, owner, s2, 60)
    assert np.array_equal(_of(P1, t1, owner, 2), _of(P2, t2, owner, 2))
    assert not np.array_equal(_of(P1, t1, owner, 0), _of(P2, t2, owner, 0))
    assert not len(_of(P2, t2, owner, 4))


def test_the_floor_marks_its_extra_points():
    V, F, owner = _strip(3)
    seeds = {o: own_seed(np.int64(o)) for o in range(3)}
    P, t, placed, x = sample_owned(V, F, 2.0, owner, seeds, 60)
    for o in range(3):
        k = owner[t] == o
        assert k.sum() >= 60
        assert (~x[k]).sum() < 60          # the area's draw at 2 a unit area is short of 60; the rest is the floor's
    assert not placed.any()
    # every point lies on the strip
    assert (P[:, 2] == 0).all() and (P[:, 0] >= 0).all() and (P[:, 0] <= 3).all()


def test_own_seed_is_what_the_thing_is():
    f = np.array([3, 7, 9], dtype=np.int64)
    assert own_seed(b"mesh", f) == own_seed(b"mesh", f.copy())
    assert own_seed(b"mesh", f) != own_seed(b"mesh", f[:2])


def test_the_search_misses_no_point_past_far():
    # (our triangles lie in the plane z = 0; the target is that plane with a square pit, a pyramid 1 deep under a hole 2
    # wide: the plane's points over the pit stand up to 0.707 off the target, and those past far = 0.6 make a small spot.
    # Every point past far lies within the reach of a piece the search keeps, in its own triangle, and the area it finds
    # past far is the true one within 10%)
    from mmm.cad import _far_search
    from mmm.fidelity import point_triangle_distance
    x0, w, h = np.array([6.0, 3.0]), 1.0, 1.0
    q = [x0 + [-w, -w], x0 + [w, -w], x0 + [w, w], x0 + [-w, w]]
    TV = np.array([[*p, 0.0] for p in q] + [[-50, -50, 0], [60, -50, 0], [60, 60, 0], [-50, 60, 0], [*x0, -h]])
    TF = np.array([[0, 1, 8], [1, 2, 8], [2, 3, 8], [3, 0, 8],             # the pit's walls
                   [4, 5, 1], [4, 1, 0], [5, 6, 2], [5, 2, 1], [6, 7, 3], [6, 3, 2], [7, 4, 0], [7, 0, 3]])

    def dist(P):
        P = np.atleast_2d(P)
        A, B_, C = TV[TF[:, 0]], TV[TF[:, 1]], TV[TF[:, 2]]
        d = np.stack([point_triangle_distance(P, np.broadcast_to(A[j], P.shape), np.broadcast_to(B_[j], P.shape),
                                              np.broadcast_to(C[j], P.shape))[0] for j in range(len(TF))], axis=1)
        return d.min(axis=1), d.argmin(axis=1)
    X = np.array([[0.0, 0, 0], [10.0, 0, 0], [0.0, 10.0, 0], [10.0, 10.0, 0], [3.0, 0.4, 0]])
    FF = np.array([[0, 1, 2], [1, 3, 2], [0, 4, 2]])          # two big triangles and a sliver
    far, fine = 0.6, 0.01
    t, B, sh, rf, whole, ub = _far_search(X, FF, np.arange(len(FF)), np.zeros(len(FF)), dist, far, fine, (TV, TF))
    assert len(t) and len(t) < 20000
    C = np.einsum('mi,mik->mk', B.mean(axis=1), X[FF[t]])
    rng = np.random.default_rng(5)
    for i in range(len(FF)):
        Z = rng.dirichlet(np.ones(3), 20000) @ X[FF[i]]
        Z = Z[dist(Z)[0] > far]
        mine = t == i
        for z in Z:
            assert (np.linalg.norm(C[mine] - z, axis=1) <= rf[mine]).any()
    T = X[FF]
    area = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
    found = float((sh * area[t])[dist(C)[0] > far].sum())
    g = np.linspace(-w, w, 801)
    G = np.array([[x0[0] + a, x0[1] + b, 0.0] for a in g for b in g])
    true = float((dist(G)[0] > far).mean() * (2 * w) ** 2)
    assert true > 0 and abs(found - true) < 0.1 * true

    # (every piece's bound is at least its centroid's distance)
    assert (ub >= dist(C)[0] - 1e-9).all()

    # (the early decision: the two big triangles are a region that may stop, the sliver one that may not. Once the pieces
    # proved past far weigh the spot, the first region's search ends: the proved area reaches the spot and is no more than
    # the true area, with fewer pieces, and the sliver's pieces are those of the full search)
    from mmm.cad import _far_interval
    reg = np.array([0, 0, 1])
    spot = np.array([0.3 * true, 0.3 * true])
    dec = {"reg": reg, "wt": area, "spot": spot, "may": np.array([True, False]), "past": np.full(2, far), "ok": None}
    t2, B2, sh2, rf2, w2, ub2 = _far_search(X, FF, np.arange(len(FF)), np.zeros(len(FF)), dist, far, fine, (TV, TF), decide=dec)
    assert set(dec["decided"]) == {0} and spot[0] <= dec["decided"][0] <= true
    C2 = np.einsum('mi,mik->mk', B2.mean(axis=1), X[FF[t2]])
    assert (dist(C2)[0][w2] > far).all()
    assert (reg[t2] == 0).sum() < (reg[t] == 0).sum()
    assert np.array_equal(np.sort(sh2[t2 == 2]), np.sort(sh[t == 2]))
    lower, upper, settled = _far_interval(reg[t2], sh2 * area[t2], dec, 2)
    assert settled[0] and lower[0] >= spot[0]
    # (a region whose spot isn't reached is never stopped; its interval holds the true area)
    dec = {"reg": reg, "wt": area, "spot": np.array([2.0 * true, 2.0 * true]), "may": np.array([True, True]),
           "past": np.full(2, far), "ok": None}
    t3, B3, sh3, rf3, w3, ub3 = _far_search(X, FF, np.arange(len(FF)), np.zeros(len(FF)), dist, far, fine, (TV, TF), decide=dec)
    assert not dec["decided"]
    lower, upper, settled = _far_interval(reg[t3], sh3 * area[t3], dec, 2)
    assert lower[0] <= true <= upper[0] and settled[1]
    # (an ok that refuses proves nothing)
    dec = dict(dec, ok=lambda P3, L: np.zeros(len(P3), dtype=bool), proved=np.zeros(2), decided={})
    _far_search(X, FF, np.arange(len(FF)), np.zeros(len(FF)), dist, far, fine, (TV, TF), decide=dec)
    assert not dec["proved"].any()
    # (the target's own doubt: with res, no piece is cut finer than it, and still none past far is missed)
    res = np.full(len(FF), 0.05)
    t4, B4, sh4, rf4, w4, ub4 = _far_search(X, FF, np.arange(len(FF)), np.zeros(len(FF)), dist, far, fine, (TV, TF), res=res)
    assert len(t4) < len(t)
    C4 = np.einsum('mi,mik->mk', B4.mean(axis=1), X[FF[t4]])
    for i in range(len(FF)):
        Z = rng.dirichlet(np.ones(3), 5000) @ X[FF[i]]
        Z = Z[dist(Z)[0] > far]
        for z in Z:
            assert (np.linalg.norm(C4[t4 == i] - z, axis=1) <= rf4[t4 == i]).any()


def test_the_spot_is_count_points_or_the_floor_share():
    from mmm.cad import _far_spot_area
    s = _far_spot_area(np.array([1000.0, 0.5]), 100.0, 200, 3)
    assert np.isclose(s[0], 3 / 100.0)          # a big region: what 3 points of the draw stand for
    assert np.isclose(s[1], 3 * 0.5 / 200)      # a small one: 3 of its floor of 200


def test_mesh_triangles_on_simple_surfaces_are_bounded_by_corners_and_sag():
    # (triangles with corners on (or a little off) a plane, sphere, cylinder, cone and torus: every point inside stands no
    # farther from the untrimmed surface than _settled_on_surface says, measured by each surface's own distance formula,
    # and on the plane, sphere and cylinder the bound is not loose: within the corners' offset plus twice the true depth;
    # the cone's and torus' take the least radius of curvature, so they may be)
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
    from OCP.gp import gp_Pln, gp_Sphere, gp_Cylinder, gp_Cone, gp_Torus, gp_Ax3, gp_Pnt, gp_Dir
    from mmm.cad import _settled_on_surface
    rng = np.random.default_rng(7)
    ax = gp_Ax3(gp_Pnt(1.0, -2.0, 0.5), gp_Dir(0.0, 0.0, 1.0))
    R, r, a, r0 = 10.0, 3.0, 0.4, 6.0

    def cyl_pt(u, v, rad):
        return np.array([1.0 + rad * np.cos(u), -2.0 + rad * np.sin(u), 0.5 + v])
    cases = {
        "plane": (gp_Pln(ax), lambda u, v: np.array([1.0 + 5 * u, -2.0 + 5 * v, 0.5]),
                  lambda P: np.abs(P[:, 2] - 0.5)),
        "sphere": (gp_Sphere(ax, R), lambda u, v: cyl_pt(u, 0, R * np.cos(v)) + [0, 0, R * np.sin(v)],
                   lambda P: np.abs(np.linalg.norm(P - [1.0, -2.0, 0.5], axis=1) - R)),
        "cylinder": (gp_Cylinder(ax, R), lambda u, v: cyl_pt(u, 5 * v, R),
                     lambda P: np.abs(np.hypot(P[:, 0] - 1.0, P[:, 1] + 2.0) - R)),
        "cone": (gp_Cone(ax, a, r0), lambda u, v: cyl_pt(u, 5 * v, r0 + 5 * v * np.tan(a)),
                 lambda P: np.abs((np.hypot(P[:, 0] - 1.0, P[:, 1] + 2.0) - r0 - (P[:, 2] - 0.5) * np.tan(a)) * np.cos(a))),
        "torus": (gp_Torus(ax, R, r), lambda u, v: cyl_pt(u, r * np.sin(v), R + r * np.cos(v)),
                  lambda P: np.abs(np.hypot(np.hypot(P[:, 0] - 1.0, P[:, 1] + 2.0) - R, P[:, 2] - 0.5) - r)),
    }
    for name, (g, at, dist) in cases.items():
        face = BRepBuilderAPI_MakeFace(g).Face() if name != "plane" else BRepBuilderAPI_MakeFace(g, -9, 9, -9, 9).Face()
        T = []
        for size in (0.05, 0.2, 0.5):
            for _ in range(40):
                u, v = rng.uniform(0, 2 * np.pi), rng.uniform(-0.6, 0.6)
                du = rng.uniform(-size, size, 3)
                dv = rng.uniform(-size, size, 3)
                T.append([at(u + du[i], v + dv[i]) + rng.normal(0, 1e-3, 3) for i in range(3)])
        T = np.array(T)
        V, F = T.reshape(-1, 3), np.arange(3 * len(T)).reshape(-1, 3)
        b = _settled_on_surface(V, F, face)
        W = rng.dirichlet(np.ones(3), 400)
        for i in range(len(T)):
            Pin = W @ T[i]
            worst = dist(Pin).max()
            if np.isfinite(b[i]):
                assert worst <= b[i] + 1e-9, (name, i, worst, b[i])
                assert b[i] <= dist(T[i]).max() + 2 * worst + 0.05 * b[i] + 1e-6 or name in ("cone", "torus"), (name, i, worst, b[i])
        assert np.isfinite(b).mean() > 0.5, name


def test_a_mesh_point_is_searched_against_its_own_face():
    # (the gap; its own face is the plane z = 0 trimmed at
    # x = 0.3, and a neighbouring face lies at z = 0.04 beyond it. near 0.03, far 0.08. A point at x = 1 stands 0.04 from
    # the shape, past near, so the check measures it to its own face, 0.7 away, past far. Searched against the whole
    # shape, the triangle is dropped (no point past far from it); searched against its own face, the point is kept)
    from mmm.cad import _far_search
    from mmm.fidelity import point_triangle_distance

    def tess(x0, x1, z):
        V = np.array([[x0, -1, z], [x1, -1, z], [x1, 2, z], [x0, 2, z]], float)
        return V, np.array([[0, 1, 2], [0, 2, 3]])

    def dist_to(TV, TF):
        def dist(P):
            P = np.atleast_2d(P)
            d = np.stack([point_triangle_distance(P, np.broadcast_to(TV[f[0]], P.shape), np.broadcast_to(TV[f[1]], P.shape),
                                                  np.broadcast_to(TV[f[2]], P.shape))[0] for f in TF], axis=1)
            return d.min(axis=1), d.argmin(axis=1)
        return dist
    AV, AF = tess(-1.0, 0.3, 0.0)
    BV, BF = tess(0.3, 2.0, 0.04)
    WV, WF = np.vstack([AV, BV]), np.vstack([AF, BF + 4])
    X = np.array([[0.0, 0, 0], [1.0, 0, 0], [1.0, 1.0, 0], [0.0, 1.0, 0]])
    FF = np.array([[0, 1, 2], [0, 2, 3]])
    far, near, fine = 0.08, 0.03, 0.01
    whole = _far_search(X, FF, np.arange(2), np.zeros(2), dist_to(WV, WF), far, fine, (WV, WF))
    assert not len(whole[0])
    own = _far_search(X, FF, np.arange(2), np.zeros(2), dist_to(AV, AF), far, fine, (AV, AF))
    C = np.einsum('mi,mik->mk', own[1].mean(axis=1), X[FF[own[0]]])
    d_shape = dist_to(WV, WF)(C)[0]
    d_own = dist_to(AV, AF)(C)[0]
    assert ((d_shape > near) & (d_own > far)).any()



def test_second_look_keeps_a_refit_only_when_it_is_no_farther_and_closer_in_one():
    """DESIGN_NEAR_LOOK, rule A: corners, under the triangles and the face's worst; a tie within the file's precision is
    equal, and one of the three must be closer by more than it. A missing figure (a face that didn't build) never wins.
    The measures are asked cheapest first and no further than the first that is farther: the same decision."""
    from mmm.cad import _look_wins, _look_key, LOOK_ORDER
    prec = 1e-5

    def asked(vals, log):
        def f(m):
            log.append(m)
            return None if vals is None else dict(zip(LOOK_ORDER, vals))[m]
        return f

    def wins(b, a, log=None):
        log = [] if log is None else log
        return _look_wins(asked(b, log), asked(a, log), prec)[0]

    before = (0.0276, 0.172, 0.217)
    assert wins(before, (0.0014, 0.0076, 0.007))                        # closer in all three (one part's refit)
    log = []
    assert not wins((4.5e-6, 0.029, 0.035), (0.0058, 0.009, 0.009), log)   # shaft 0: its corners move off
    assert set(log) == {"corners"}                                      # ... and nothing else is measured
    assert not wins(before, before)                                     # the same surface: no closer in any
    assert not wins(before, (0.0276 + 0.5e-5, 0.172, 0.217))            # a tie only: not closer
    assert wins(before, (0.0276 + 0.5e-5, 0.10, 0.217))                 # a tie at the corners, closer under them
    assert not wins(before, None) and not wins(None, before)
    # the staged answer is the all-three answer on every mix
    rng = np.random.default_rng(3)
    for _ in range(500):
        b = tuple(rng.choice([0.01, 0.02, 0.03], 3))
        a = tuple(x + rng.choice([-2e-5, -5e-6, 0.0, 5e-6, 2e-5]) for x in b)
        full = all(x <= y + prec for x, y in zip(a, b)) and any(x < y - prec for x, y in zip(a, b))
        assert wins(b, a) == full


def test_same_surface_tells_a_refit_that_gives_back_the_same_surface():
    """DESIGN_NEAR_LOOK: a trial whose refit gives back the same surface counts as nothing tried, not as a refusal."""
    import copy
    from mmm.cad import _same_surface
    from mmm.freeform import FreeformSurface
    s = FreeformSurface(np.zeros(3), np.array([0, 0, 1.0]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]),
                        np.array([0, 0, 0, 0, 1, 1, 1, 1.0]), np.array([0, 0, 0, 0, 1, 1, 1, 1.0]),
                        np.zeros((4, 4, 3)), 0.0)
    t = copy.deepcopy(s)
    assert _same_surface(s, t)
    t.ctrl = t.ctrl.copy()
    t.ctrl[1, 2, 2] = 1e-9
    assert not _same_surface(s, t)


def test_look_key_is_by_triangles():
    from mmm.cad import _look_key
    T = np.array([5, 3, 9])
    assert _look_key(T) == _look_key(T[::-1]) != _look_key(np.array([5, 3]))   # by its triangles, not their order
