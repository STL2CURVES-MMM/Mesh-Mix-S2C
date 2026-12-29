"""DESIGN_SWEEP_TANGENT, standing on: the build's judge lets an extruded or turned surface off a mesh's chord by the bend that the
mesh shows round the triangle's corners, and only where the surface turns away from the triangle no further than the mesh does. Made strips of long
triangles, as a gear's flank has them (ABC 00006562), with swept surfaces through their corners."""
import types

import numpy as np
import pytest

import mms2c  # noqa: F401  (before numpy's threads are set)
from mmm import cad, sweep

TOL = 0.0041
X_AXIS = np.array([1.0, 0.0, 0.0])


def strip(prof, motion, length, slip=0.0):
    """Two rings of corners, the profile at either end of the sweep, and two triangles between neighbouring places of it. slip: the far ring's
    corners lie this share of a step further along the profile, so each quad is twisted."""
    far = prof + slip * np.gradient(prof, axis=0)
    V = np.vstack([motion.from_profile(prof, np.zeros(len(prof))), motion.from_profile(far, np.full(len(prof), length))])
    n = len(prof)
    F = np.array([t for i in range(n - 1) for t in ((i, i + 1, n + i), (i + 1, n + i + 1, n + i))])
    nb = -np.ones((len(F), 3), int)
    sides = {}
    for k, f in enumerate(F):
        for j in range(3):
            sides.setdefault(tuple(sorted((f[j], f[(j + 1) % 3]))), []).append((k, j))
    for pair in (p for p in sides.values() if len(p) == 2):
        (a, ja), (b, jb) = pair
        nb[a, ja], nb[b, jb] = b, a
    return types.SimpleNamespace(V=V, F=F, nb=nb, tol=TOL)


def swept(points, motion, seg):
    curve = sweep.ProfileCurve(points, TOL)
    Q, t = motion.to_profile(seg.V)
    s = curve.nearest(Q)[1]
    return sweep.SweptSurface(motion, curve, (s.min() - 0.05, s.max() + 0.05), (t.min() - 0.3, t.max() + 0.3), TOL)


def far_points(seg, surf):
    """The middles of each triangle's sides and its own, laid on the surface: their triangles and their distances to them."""
    T = seg.V[seg.F]
    P = np.concatenate([(T[:, 0] + T[:, 1]) / 2, (T[:, 1] + T[:, 2]) / 2, (T[:, 2] + T[:, 0]) / 2, T.mean(1)])
    tris = np.tile(np.arange(len(T)), 4)
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    n /= np.linalg.norm(n, axis=1)[:, None]
    d = np.abs(((surf.X(*surf.foot(P)) - T[tris, 0]) * n[tris]).sum(1))
    far = d > 0.5 * TOL
    return tris[far], d[far]


def arc(step=0.3, bump=0.0, end=1.6):
    """The corners of an arc of 1 every ``step``, and the arc drawn finely, pushed out by ``bump`` midway between corners."""
    a, fine = np.arange(0.0, end, step), np.linspace(0.0, np.arange(0.0, end, step)[-1], 200)
    r = 1.0 + bump * np.sin(np.pi * ((fine / step) % 1.0))
    return np.c_[np.cos(a), np.sin(a)], np.c_[r * np.cos(fine), r * np.sin(fine)]


def line(kind="extrusion"):
    return sweep.Motion(kind, np.zeros(3), X_AXIS, pitch=2.0 if kind == "helix" else 0.0)


def wall(crease=0.25, sag=0.03, w=10.0):
    """Two strips w wide that meet at a crease (degrees), and a profile through their corners that leaves the first by ``sag``, bending the mesh's
    way, and comes back to the last corner in the second."""
    from scipy.interpolate import CubicHermiteSpline
    y = lambda x: 4.0 * sag * x * (w - x) / w ** 2
    dy = lambda x: 4.0 * sag * (w - 2.0 * x) / w ** 2
    end, m = -w * np.tan(np.radians(crease)), 1.3 * w
    x = np.linspace(0.0, 2.0 * w, 401)
    back = CubicHermiteSpline([m, 2.0 * w], [y(m), end], [dy(m), 0.0])
    return np.array([[0.0, 0.0], [w, 0.0], [2.0 * w, end]]), np.c_[x, np.where(x <= m, y(x), back(np.maximum(x, m)))]


def let_off(monkeypatch, on, seg, surf, labels=None):
    monkeypatch.setattr(cad, "_SWEEP_TANGENT", on)
    tris, d = far_points(seg, surf)
    assert len(tris)
    return tris, cad._swept_sag_let_off(seg, surf, tris, d, labels)


def test_the_switch_is_off_unless_it_is_set():
    assert cad._SWEEP_TANGENT is (__import__("os").environ.get("DESIGN_SWEEP_TANGENT", "0") == "1")


@pytest.mark.parametrize("slip", [-0.05, 0.0, 0.05])
def test_an_arcs_chords_are_let_off_at_the_faces_end_too(monkeypatch, slip):
    seg = strip(arc(end=1.3)[0], line(), 6.0, slip)
    Q, t = line().to_profile(seg.V)     # (the far ring's corners put back on the arc: only their places along it differ, and each quad is twisted)
    seg.V = line().from_profile(Q / np.linalg.norm(Q, axis=1)[:, None], t)
    surf = swept(arc(end=1.6)[1], line(), seg)
    assert let_off(monkeypatch, True, seg, surf)[1].all()
    tris, off = let_off(monkeypatch, False, seg, surf)
    ends = {0, len(seg.F) - 1}          # (one neighbour across a side, its own other half: without the switch the quad's twist, or no bend at all, speaks)
    assert set(tris[~off]) <= ends
    if slip < 0:
        assert set(tris[~off]) == ends


@pytest.mark.parametrize("on", [False, True], ids=["off", "on"])
@pytest.mark.parametrize("step", [0.2, 0.3, 0.38, 0.5])
def test_a_bump_made_on_purpose_stays_marked(monkeypatch, on, step):
    prof, fine = arc(step, bump=0.02)
    seg = strip(prof, line(), 6.0)
    assert not let_off(monkeypatch, on, seg, swept(fine, line(), seg))[1].any()


def test_a_surface_that_turns_further_than_the_crease_stays_marked(monkeypatch):
    prof, fine = wall()
    seg = strip(prof, line(), 60.0)
    surf = swept(fine, line(), seg)
    tris, off = let_off(monkeypatch, True, seg, surf)
    assert not off[tris < 2].any()
    with monkeypatch.context() as m:        # (the bend alone lets it off: it bends the mesh's way)
        m.setattr(cad, "_turns_past_mesh", lambda seg, surf, ut, *a: np.zeros(len(ut), bool))
        tris, off = let_off(m, True, seg, surf)
        assert off[tris < 2].all()


def test_the_triangle_that_turns_least_vouches(monkeypatch):
    """The side of the wall's first strip ends where three triangles meet: a third, narrow and turned by 8 degrees, vouches for nothing."""
    prof, fine = wall()
    seg = strip(prof, line(), 60.0)
    surf = swept(fine, line(), seg)
    n = len(prof)
    corner = seg.V[1]                       # (the crease's near end, where the first strip's short side ends)
    Q = np.array([[10.0 + 0.5, -0.5 * np.tan(np.radians(8.0))]])
    far = line().from_profile(Q, np.array([-0.04]))[0], line().from_profile(Q, np.array([0.04]))[0]
    seg.V = np.vstack([seg.V, far])
    seg.F = np.vstack([seg.F, [1, 2 * n, 2 * n + 1]])
    assert np.allclose(corner, seg.V[seg.F[-1, 0]])
    seg.nb = np.vstack([seg.nb, [-1, -1, -1]])
    tris = np.array([0, 1])
    T = seg.V[seg.F[tris]]
    nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    nrm /= np.linalg.norm(nrm, axis=1)[:, None]
    s, t = (x.reshape(2, 3) for x in surf.foot(T.reshape(-1, 3)))
    round_ = cad._round_corners(seg.F, tris)
    assert (round_[2] == len(seg.F) - 1).any()              # (it is among the triangles round the corner)
    assert cad._turns_past_mesh(seg, surf, tris, nrm, s, t, round_).all()


def test_nothing_is_allowed_for_the_corners_rounding(monkeypatch):
    prof, fine = wall()
    seg = strip(prof, line(), 60.0)
    seg.precision = types.SimpleNamespace(floor=lambda: 1.0)
    tris, off = let_off(monkeypatch, True, seg, swept(fine, line(), seg))
    assert not off[tris < 2].any()


def test_a_turned_face_is_held_as_an_extruded_one(monkeypatch):
    motion = line("revolution")
    a, fine = np.arange(0.0, 1.6, 0.3), np.linspace(0.0, 1.5, 200)
    for bump, out in ((0.0, True), (0.02, False)):
        r = 1.0 + bump * np.sin(np.pi * ((fine / 0.3) % 1.0))
        prof, drawn = np.c_[50.0 + np.cos(a), np.sin(a)], np.c_[50.0 + r * np.cos(fine), r * np.sin(fine)]
        motion.phi0 = 0.0
        seg = strip(prof, motion, 0.02)
        off = let_off(monkeypatch, True, seg, swept(drawn, motion, seg))[1]
        assert off.all() if out else not off.any()


def test_a_neighbour_on_another_face_says_nothing(monkeypatch):
    prof, fine = arc()
    seg = strip(prof, line(), 6.0)
    surf = swept(fine, line(), seg)
    alone = np.arange(len(seg.F))
    assert not let_off(monkeypatch, True, seg, surf, alone)[1].any()        # (no neighbour of its own face: nothing shows how the mesh bends)
    assert let_off(monkeypatch, True, seg, surf, np.zeros(len(seg.F), int))[1].all()


def test_other_motions_are_judged_as_before(monkeypatch):
    prof, fine = arc()
    motion = line("helix")
    seg = strip(prof, motion, 0.5)
    surf = swept(fine, motion, seg)
    off = let_off(monkeypatch, False, seg, surf)[1]
    monkeypatch.setattr(cad, "_round_corners", None)
    monkeypatch.setattr(cad, "_turns_past_mesh", None)
    assert (let_off(monkeypatch, True, seg, surf)[1] == off).all()


def test_the_triangles_round_a_corner():
    rng = np.random.default_rng(3)
    F = np.array([rng.choice(30, 3, replace=False) for _ in range(60)])
    tris, labels = np.array([4, 17, 40]), rng.integers(0, 2, 60)
    for lab in (None, labels):
        got = sorted(zip(*(x.tolist() for x in cad._round_corners(F, tris, lab))))
        assert got == sorted((i, k, u, j) for i, t in enumerate(tris) for k in range(3) for u in range(60) for j in range(3)
                             if u != t and F[u, j] == F[t, k] and (lab is None or lab[u] == lab[t]))


def test_the_first_of_each_key():
    key, a, b = np.array([1, 0, 1, 1, 0]), np.array([2, 5, 1, 1, 5]), np.array([0, 9, 8, 7, 3])
    assert cad._first_of(key, a, b).tolist() == [4, 3]
    assert cad._first_of(np.array([], int), np.array([])).tolist() == []
