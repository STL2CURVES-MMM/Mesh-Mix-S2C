"""On a file shown to be rounded (DESIGN_PLANES_SOLVED, standing on; DESIGN_ROUNDED_TESTS and DESIGN_DRAW_HALF, off): whether the corners state a
surface and what it may take is asked at two of the file's floors, a plane is solved on the corners it holds, and two rows of corners are no ball."""
import numpy as np
import pytest

from mms2c import route
from mmm import cad, meshio, precision, stated
from mmm.fitting import Cone, Cylinder, Plane, Sphere, Torus
from mmm.pipeline import auto_tolerance
from mmm.report import NULL

SWITCHES = ("_ROUNDED_TESTS", "_PLANES_SOLVED", "_POOL_STATED", "_DRAW_HALF")


def turned(V, seed=5):
    q, _ = np.linalg.qr(np.random.default_rng(seed).normal(size=(3, 3)))
    return V @ (q * np.sign(np.linalg.det(q))) + [31.234, 17.891, 22.456]


def written(V, digits):
    return (V if digits is None else np.round(V, digits)).astype(np.float32).astype(float)


def tube(n=90, r=(8.0, 10.0), h=30.0):
    """A closed tube: its two flat ends are rings of thin triangles."""
    a = 2 * np.pi * np.arange(n) / n
    ring = lambda q, z: np.c_[q * np.cos(a), q * np.sin(a), np.full(n, z)]
    V = np.vstack([ring(r[1], 0.0), ring(r[1], h), ring(r[0], 0.0), ring(r[0], h)])
    i, j = np.arange(n), (np.arange(n) + 1) % n
    quad = lambda p, q, s, t: np.r_[np.c_[p, q, s], np.c_[p, s, t]]
    return V, np.r_[quad(i, j, j + n, i + n), quad(j + 2 * n, i + 2 * n, i + 3 * n, j + 3 * n),
                    quad(j, i, i + 2 * n, j + 2 * n), quad(i + n, j + n, j + 3 * n, i + 3 * n)]


@pytest.fixture
def segmenter(monkeypatch):
    """A segmenter of a mesh written so; rounded: what the reading of the file says (its own tests are elsewhere)."""
    def make(V, F, rounded=True, **on):
        for s in SWITCHES:
            monkeypatch.setattr(cad, s, bool(on.get(s)))
        monkeypatch.setattr(precision, "shown_rounding", lambda V, F, writer=None: (0.001, "made so") if rounded else (None, "drawn on round sizes"), raising=False)
        T = V[F]
        precision.set_file(precision.read_file(T.reshape(-1, 3), tris=np.arange(3 * len(T)).reshape(-1, 3)))
        tol = auto_tolerance(float(np.linalg.norm(np.ptp(V, axis=0))), "tight", 0.7)
        s = cad.Segmenter(V, F, meshio.EdgeTopology(V, F), tol, NULL)
        s.detail = 0.9
        return s, cad.planar_regions(V, F, meshio.EdgeTopology(V, F), s.fn, s.fa, max(min(tol * 0.05, 2e-6 * s.ext), 1e-9))[0]
    yield make
    precision.set_file(None)


def run(s):
    with route.working_from(route.REGISTRY.pull(route.Case("file", "made", {}).child("body", "body 1"))):
        s.run()
    return s


def test_only_the_tests_get_a_number_of_their_own(segmenter):
    V, F = tube()
    V = written(turned(V), 3)
    s, sf = segmenter(V, F)
    today = s._stated_accuracy(sf)
    assert s.test_lim == s.draw_lim == today and not s.rounded and not s.refit_planes      # (all off: one number, as before)
    s, sf = segmenter(V, F, _ROUNDED_TESTS=True)
    assert s._stated_accuracy(sf) == today == s.draw_lim                 # (what else hangs on it keeps today's)
    floor = s.precision.floor()
    assert s.test_lim == pytest.approx(max(today, floor, min(2 * floor, 0.5 * s.tol))) and floor <= s.test_lim <= 4 * floor
    s.exact_lim = today
    assert s._tests() == s.test_lim == stated._tests(s)


@pytest.mark.parametrize("digits, rounded", [(None, True), (3, False)])
def test_a_plain_file_and_one_drawn_on_round_sizes_are_left_alone(segmenter, digits, rounded):
    V, F = tube()
    V = written(turned(V), digits)
    on = dict.fromkeys(SWITCHES, True)
    s, sf = segmenter(V, F, rounded, **on)
    lim = s._stated_accuracy(sf)
    assert (s.test_lim, s.draw_lim, s.rounded, s.refit_planes) == (lim, lim, False, False)


def test_the_files_own_numbers_are_asked(segmenter, monkeypatch):
    """No stand-in: the reading itself (precision.shown_rounding) on a turned tube in 32 bits, with 3 decimals, and with 5 digits past 100."""
    real = precision.shown_rounding
    V, F = tube(n=180)
    V = turned(V)
    far = V + [100.0, 0.0, 0.0]
    five = np.array([float(f"{x:.5g}") for x in far.ravel()]).reshape(V.shape).astype(np.float32).astype(float)
    for W, step in ((written(V, None), None), (written(V, 3), 1e-3), (five, 1e-2)):
        s, sf = segmenter(W, F, _ROUNDED_TESTS=True)
        monkeypatch.setattr(precision, "shown_rounding", real)
        s._stated_accuracy(sf)
        assert s.rounded is (step is not None)
        if step:
            assert s.rounding_floor == pytest.approx(0.5 * np.sqrt(3) * step, rel=0.2) and s.test_lim >= s.rounding_floor


def test_the_tests_are_never_under_one_floor(segmenter):
    V, F = tube(r=(2.0, 2.5), h=6.0)                                    # (small: half of the fit tolerance is under a floor)
    s, sf = segmenter(written(turned(V), 2), F, _ROUNDED_TESTS=True)
    s._stated_accuracy(sf)
    assert 0.5 * s.tol < s.precision.floor() and s.test_lim == pytest.approx(s.precision.floor())


def test_a_plane_is_solved_on_the_corners_it_holds(segmenter):
    V, F = tube()
    V = written(turned(V), 3)
    worst = {}
    for solved in (False, True):
        s = run(segmenter(V, F, _ROUNDED_TESTS=True, _PLANES_SOLVED=solved)[0])
        flats = [r for r in s.regions if r.kind == "plane" and len(r.faces) > 20]
        worst[solved] = max((float(r.prim.distance(V[np.unique(F[r.faces])]).max()) for r in flats), default=np.inf) / s.precision.floor()
    assert sum(len(r.faces) for r in flats) == 4 * 90 and len(flats) == 2 and worst[True] <= 1.5 and worst[True] < worst[False]


def test_two_rows_of_corners_are_a_cone_and_no_ball(segmenter):
    """A neck that widens by 0.035 over 6 between two shoulders, on a grid of 0.01: a ball through its two rows stood 0.48 off between them."""
    n, a = 24, 2 * np.pi * np.arange(24) / 24
    ring = lambda q, z: np.c_[q * np.cos(a), q * np.sin(a), np.full(n, z)]
    V = np.vstack([ring(8.0, 0.0), ring(8.035, 6.0)]) + [100.0, 100.0, 100.0]
    i, j = np.arange(n), (np.arange(n) + 1) % n
    F = np.r_[np.c_[i, j, j + n], np.c_[i, j + n, i + n]]
    V = written(V, 2)
    s, sf = segmenter(V, F, _ROUNDED_TESTS=True)
    s.exact_lim = s._stated_accuracy(sf)
    c = np.array([100.0, 100.0, 103.0 + 0.047])
    ball = Sphere(c, 8.55)
    ball.axis = np.array([0.0, 0.0, 1.0])
    s.regions = [cad.Region(ball, np.arange(len(F)), 1.0, False)]
    s.label[:] = 0
    assert stated._rings(c, ball.axis, V) > 2 >= stated._rings(c, ball.axis, V, None, s._row_lengths()[0])      # (by 0.002 the rows fall apart)
    stated._two_ring_pass(s)
    got = s.regions[0].prim
    assert got.kind in ("cone", "cylinder") and not isinstance(got, Sphere)
    mid = np.vstack([(ring(8.0, 0.0) + ring(8.035, 6.0)) / 2]) + [100.0, 100.0, 100.0]
    assert float(np.abs(got.distance(mid)).max()) < 0.02 < float(np.abs(ball.distance(mid)).max())
    assert not isinstance(got, Cone) or np.degrees(got.alpha) < 1.0


def band(r0, r1, h=6.0, n=24, at=(100.0, 100.0, 100.0), rows=2):
    """The wall of a turned neck, open at both ends: its corners on rows round the axis."""
    a = 2 * np.pi * np.arange(n) / n
    t = np.linspace(0.0, 1.0, rows)
    V = np.vstack([np.c_[(r0 + (r1 - r0) * x) * np.cos(a), (r0 + (r1 - r0) * x) * np.sin(a), np.full(n, h * x)] for x in t]) + np.asarray(at)
    i, j = np.arange(n), (np.arange(n) + 1) % n
    return V, np.vstack([np.r_[np.c_[i, j, j + n], np.c_[i, j + n, i + n]] + n * k for k in range(rows - 1)])


def judged(s, sf, prim, F):
    s.exact_lim = s._stated_accuracy(sf)
    return stated.judge(s, cad.Region(prim, np.arange(len(F)), 1.0, False))


def test_a_neck_that_widens_by_three_steps_is_its_cone(segmenter):
    """Our front end hands over a cylinder there. Solved again at today's small limit it went through one of its two rows of corners, 126 floors off the other, and passed: the
    middle corner was near."""
    V, F = band(8.0, 8.026)
    V = written(V, 2)
    s, sf = segmenter(V, F, _ROUNDED_TESTS=True)
    ok, got, _, _ = judged(s, sf, Cylinder(np.array([100.0, 100.0, 0.0]), np.array([0.0, 0.0, 1.0]), 8.013), F)
    assert ok and got.kind == "cone" and 0.15 < np.degrees(got.alpha) < 0.35 and float(got.distance(V).max()) <= s._tests()
    V, F = band(8.0, 8.0)                                               # (and one that doesn't widen stays a cylinder)
    V = written(V, 2)
    s, sf = segmenter(V, F, _ROUNDED_TESTS=True)
    ok, got, _, _ = judged(s, sf, Cylinder(np.array([100.0, 100.0, 0.0]), np.array([0.0, 0.0, 1.0]), 8.0), F)
    assert ok and got.kind == "cylinder" and float(got.distance(V).max()) <= s._tests()


def test_a_ball_on_a_strip_round_a_tube_goes_to_the_tube(segmenter):
    """Two circles next to each other round a ring's tube aren't parallel, and a ball passes through both, well off the tube between them: two rows of corners, though not round one axis."""
    m, n, R, r = 60, 32, 30.0, 4.0
    i, j = (x.ravel() for x in np.meshgrid(np.arange(m), np.arange(n), indexing="ij"))
    u, v = 2 * np.pi * i / m, 2 * np.pi * j / n
    V = np.c_[(R + r * np.cos(v)) * np.cos(u), (R + r * np.cos(v)) * np.sin(u), r * np.sin(v)]
    at = lambda a, b: (a % m) * n + b % n
    F = np.r_[np.c_[at(i, j), at(i + 1, j), at(i + 1, j + 1)], np.c_[at(i, j), at(i + 1, j + 1), at(i, j + 1)]]
    mid = np.pi / m                                                     # (a circle of the tube itself, halfway between the first two)
    w = 2 * np.pi * np.arange(n) / n
    between = np.c_[(R + r * np.cos(w)) * np.cos(mid), (R + r * np.cos(w)) * np.sin(mid), r * np.sin(w)]
    both = turned(np.vstack([V, between, np.zeros((1, 3)), [[0.0, 0.0, 1.0]]]))
    V, between, (o, z) = written(both[:len(V)], 3), both[len(V):-2], both[-2:]
    strip = np.r_[np.arange(n), len(i) + np.arange(n)]                  # (the triangles between those two circles)
    rest = np.setdiff1d(np.arange(len(F)), strip)
    P = V[np.unique(F[strip])]
    c = np.linalg.lstsq(np.c_[2 * P, np.ones(len(P))], (P ** 2).sum(1), rcond=None)[0]
    for on in (False, True):
        s, sf = segmenter(V, F, _ROUNDED_TESTS=on)
        s.scan = False                                                  # (so coarse a ring reads as a scan, which isn't what is asked here)
        s.exact_lim, s.tiers = s._stated_accuracy(sf), True
        tube, ball = Torus(o, z - o, R, r), Sphere(c[:3], float(np.sqrt(c[3] + c[:3] @ c[:3])))
        assert float(ball.distance(P).max()) < 2 * s.precision.floor() and float(ball.distance(between).max()) > 10 * s.precision.floor()
        tube.exact = ball.exact = s._tests()
        s.regions = [cad.Region(tube, rest, 1.0, False), cad.Region(ball, strip, 1.0, False)]
        s.label[rest], s.label[strip] = 0, 1
        assert stated._strip_ball(s, s.regions[1]) is on and not stated._strip_ball(s, s.regions[0])
        stated._two_ring_pass(s)
        assert (getattr(s.regions[1].prim, "exact", None) is None) is on
    stated.final_pass(s)
    left = [reg for reg in s.regions if len(reg.faces)]
    assert [reg.prim.kind for reg in left] == ["torus"] and len(left[0].faces) == len(F)


def test_a_surface_with_half_of_its_corners_far_off_is_not_stated(segmenter):
    V, F = band(8.0, 8.0, h=12.0, rows=4)
    V[48:] += [0.3, 0.0, 0.0]                                           # (two rows on the cylinder, two beside it)
    V = written(V, 2)
    on = Cylinder(np.array([100.0, 100.0, 0.0]), np.array([0.0, 0.0, 1.0]), 8.0)
    s, sf = segmenter(V, F, _ROUNDED_TESTS=True)
    ok, got, m0, _ = judged(s, sf, on, F)
    assert not ok and (m0 > stated.STATED_LIM or not stated._nine_in_ten(s, on, np.arange(len(F))))


def test_a_pair_of_triangles_on_a_gentle_bump_is_no_flat(segmenter):
    n = 9
    x, y = np.meshgrid(np.linspace(0, 8, n), np.linspace(0, 8, n), indexing="ij")
    V = np.c_[x.ravel(), y.ravel(), 0.06 * np.sin(np.pi * x.ravel() / 8) * np.sin(np.pi * y.ravel() / 8)]
    i, j = (k.ravel() for k in np.meshgrid(np.arange(n - 1), np.arange(n - 1), indexing="ij"))
    a, b, c, d = i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1
    F = np.vstack([np.c_[a, b, c], np.c_[a, c, d]])
    V = written(turned(V), 3)
    pair = np.array([27, 27 + len(a)])                                  # (one square of the grid)
    P = V[np.unique(F[pair])]
    plane = Plane.fit(P)
    for on, want in ((False, True), (True, False)):                     # (today two triangles are enough; at two floors the neighbours must stand clearly off)
        s, sf = segmenter(V, F, _ROUNDED_TESTS=on)
        s.exact_lim = s._stated_accuracy(sf)
        assert s._over_determined(plane, pair) is want
    W, G = np.array([[0, 0, 0], [10, 0, 0], [10, 6, 0], [0, 6, 0], [0, 0, 4], [10, 0, 4], [10, 6, 4], [0, 6, 4]], float), np.array(
        [[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]])
    W = written(turned(W), 3)                                           # (a box's side: two triangles as well, and its neighbours stand well off)
    s, sf = segmenter(W, G, _ROUNDED_TESTS=True)
    s.exact_lim = s._stated_accuracy(sf)
    assert s._over_determined(Plane.fit(W[np.unique(G[:2])]), np.array([0, 1]))


def test_a_merged_plane_keeps_what_the_claim_wrote_on_it(segmenter):
    """Without its mark "stated" a ring of 48 triangles, 0.2 floors off its solved plane, was judged again at today's small limit and went to freeform."""
    V, F = tube()
    V = written(turned(V), 3)
    s, sf = segmenter(V, F, _PLANES_SOLVED=True)
    s.exact_lim = s._stated_accuracy(sf)
    ring, few = np.arange(360, 540), np.r_[360:370, 450:460]            # (the lower end, and ten of its ninety squares: a short arc leans by the rounding)
    n = np.cross(V[F[ring[0], 1]] - V[F[ring[0], 0]], V[F[ring[0], 2]] - V[F[ring[0], 0]])
    arc, rest = Plane.fit(V[np.unique(F[few])], n[None]), Plane.fit(V[np.unique(F[np.setdiff1d(ring, few)])], n[None])
    arc.exact = s.exact_lim
    s.regions = [cad.Region(arc, few, 1.0, False), cad.Region(rest, np.setdiff1d(ring, few), 1.0, False),
                 cad.Region(Plane(V[0], [0.0, 0.0, 1.0]), np.setdiff1d(np.arange(len(F)), ring), 1.0, True)]
    for k, r in enumerate(s.regions):
        s.label[r.faces] = k
    s._merge_equal()
    whole = max((r for r in s.regions if not r.weak), key=lambda r: len(r.faces))
    assert len(whole.faces) == 180 and whole.prim is not arc and whole.prim is not rest      # (merged, and solved again)
    assert whole.prim.exact == s.exact_lim and float(whole.prim.distance(V[np.unique(F[ring])]).max()) < float(arc.distance(V[np.unique(F[ring])]).max())


@pytest.mark.parametrize("on", [False, True])
def test_a_pooled_plane_of_stated_pieces_is_stated(segmenter, on):
    """The end ring of a tube with five digits: two halves, each stated, were joined by a plane without their mark. Judged again at today's limit, a quarter of a floor, it went to freeform."""
    V, F = tube()
    V = written(turned(V), 3)
    s, sf = segmenter(V, F, _PLANES_SOLVED=True, _POOL_STATED=on)
    s.exact_lim = s._stated_accuracy(sf)
    ring = np.arange(360, 540)                                          # (the lower end, in two halves: each one's plane leans a little by the rounding)
    half = [np.r_[360:405, 450:495], np.r_[405:450, 495:540]]
    n = np.cross(V[F[ring[0], 1]] - V[F[ring[0], 0]], V[F[ring[0], 2]] - V[F[ring[0], 0]])
    s.regions = [cad.Region(Plane.fit(V[np.unique(F[h])], n[None]), h, 1.0, False) for h in half]
    for r in s.regions:
        r.prim.exact = s.exact_lim
    s.regions.append(cad.Region(Plane(V[0], [0.0, 0.0, 1.0]), np.setdiff1d(np.arange(len(F)), ring), 1.0, True))
    for k, r in enumerate(s.regions):
        s.label[r.faces] = k
    assert s._pool_pieces()
    whole = max((r for r in s.regions if not r.weak), key=lambda r: len(r.faces))
    P = V[np.unique(F[ring])]
    assert len(whole.faces) == 180 and whole.pooled and float(whole.prim.distance(P).max()) < 2 * s.rounding_floor
    mark = getattr(whole.prim, "exact", None)
    assert (mark is not None) is on and (not on or float(whole.prim.distance(P).max()) <= mark < 2 * s.rounding_floor)      # (held to its own mark, a plane must hold its own corners)
    assert not on or s.accept(whole.prim, whole.sense, ring).all()
