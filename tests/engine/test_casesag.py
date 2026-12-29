"""The case's own coarse reading, in both directions of a curve (mms2c/casesag.py), on made meshes whose sag is known by formula."""
import numpy as np
import pytest

from mms2c import casesag, kinds as K
from mmm import meshio

from kinds_made import drum


def lathe(profile, sides, caps=True):
    """The closed mesh of a profile (r, z), from bottom to top, turned about z."""
    a = 2 * np.pi * np.arange(sides) / sides
    V = np.concatenate([np.c_[r * np.cos(a), r * np.sin(a), np.full(sides, z)] for r, z in profile])
    i, j = np.arange(sides), (np.arange(sides) + 1) % sides
    F = [np.r_[np.c_[k * sides + i, k * sides + j, (k + 1) * sides + j], np.c_[k * sides + i, (k + 1) * sides + j, (k + 1) * sides + i]]
         for k in range(len(profile) - 1)]
    n, top = len(V), (len(profile) - 1) * sides
    V = np.r_[V, [[0, 0, profile[0][1]], [0, 0, profile[-1][1]]]]
    return V, np.concatenate(F + [np.c_[np.full(sides, n), j, i], np.c_[np.full(sides, n + 1), top + i, top + j]])


def band(R, deg, n):
    """The middle belt of a ball, n rings of cells between the latitudes -deg and deg."""
    t = np.radians(np.linspace(-deg, deg, n + 1))
    return [(R * np.cos(x), R * np.sin(x)) for x in t]



def test_a_cylinder_reads_as_before():
    V, F = drum(24)
    want = 10 * (1 - np.cos(np.pi / 24))
    assert casesag.sag(V, F)[0] == pytest.approx(want, rel=0.02)


def test_a_balls_square_cells_count_in_both_directions():
    # cells of 5 degrees each way near the equator: w = 10 x 0.0873, the whole sag w^2 / 4R, twice one edge's
    V, F = lathe(band(10, 30, 12), 72)
    w = 10 * np.radians(5)
    assert casesag.sag(V, F)[0] == pytest.approx(w * w / 40, rel=0.08)


def test_a_saddles_two_bends_do_not_add_up():
    # the inner side of a ring: hollow along the axis, round about it, cells of like size
    r, R = 10.0, 20.0
    t = np.radians(np.linspace(-30, 30, 13))
    V, F = lathe([(R - r * np.cos(x), r * np.sin(x)) for x in t], 72)      # (walls 10 to 11.3 from the axis: a waist)
    a, b = (r * np.radians(5)) ** 2 / (8 * r), (11.3 * np.radians(5)) ** 2 / (8 * 11.3)
    assert casesag.sag(V, F)[0] <= 1.1 * max(a, b)


def test_a_cones_wide_end_sets_the_sag():
    V, F = lathe([(10, 0), (2, 20)], 36)
    # the strip's width at the wide end, and the bend across it (less than 10 degrees: the wall leans)
    lean = np.cos(np.arctan2(8, 20))
    w, turn = 2 * 10 * np.sin(np.pi / 36), 2 * np.arcsin(lean * np.sin(np.pi / 36))
    assert casesag.sag(V, F)[0] == pytest.approx(w * turn / 8, rel=0.03)


def test_a_box_with_every_edge_chamfered_is_flat():
    # 6 faces, 12 chamfers, 8 corner triangles: the hull of the 24 points (+-1, +-0.8, +-0.8)
    from scipy.spatial import ConvexHull
    P = np.array([np.roll([s * 10.0, u * 8.0, v * 8.0], k) for k in range(3) for s in (1, -1) for u in (1, -1) for v in (1, -1)])
    H = ConvexHull(P)
    F = np.array([t if np.dot(np.cross(P[t[1]] - P[t[0]], P[t[2]] - P[t[0]]), e[:3]) > 0 else t[::-1] for t, e in zip(H.simplices, H.equations)])
    assert casesag.sag(P, F) == (0.0, 0)


def test_two_fillets_that_meet_at_a_mitre_read_as_one_fillet():
    # a bar 40 x 20 with its long upper edge and an end's upper edge rounded alike (radius 4, 8 strips): the strips meet along a mitre and
    # turn against each other there by up to 35 degrees, at the end of strips 20 to 40 long. The sag is the strip's own.
    from scipy.spatial import ConvexHull
    r, n = 4.0, 8
    a = np.radians(np.linspace(0, 90, n + 1))
    out, up = r - r * np.cos(a), r * np.sin(a) - r         # from the wall (a = 0) to the top
    P = np.concatenate([[[x, 0.0, z], [x, 20.0 - x, z], [40.0, 20.0 - x, z]] for x, z in zip(out, up)]
                       + [[[0, 0, -15.0], [40, 0, -15.0], [0, 20, -15.0], [40, 20, -15.0]]])
    H = ConvexHull(P)
    F = np.array([t if np.dot(np.cross(P[t[1]] - P[t[0]], P[t[2]] - P[t[0]]), e[:3]) > 0 else t[::-1] for t, e in zip(H.simplices, H.equations)])
    assert casesag.sag(P, F)[0] == pytest.approx(r * (1 - np.cos(np.radians(90 / n / 2))), rel=0.1)


def test_a_flat_beside_a_fillets_first_ring_is_left_out():
    # a boss on a plate with a round foot (radius 2 in 30 rows): the first ring turns by so little from cell to cell that it hangs
    # together as if it were one flat as wide as the boss
    r = 2.0
    a = np.radians(np.linspace(0, 90, 31))
    foot = [(12 - r * np.sin(x), r - r * np.cos(x)) for x in a]
    V, F = lathe([(30, -5), (30, 0)] + foot + [(10, 20)], 100)
    assert casesag.sag(V, F)[0] == pytest.approx(30 * (1 - np.cos(np.pi / 100)), rel=0.35)


def test_a_few_bends_are_enough():
    # a quarter round of six strips on a block: chord_stats wants ten bends and reads nothing
    a = np.radians(np.linspace(0, 90, 7))
    ring = np.r_[np.c_[10 * np.cos(a), 10 * np.sin(a)], [[-30.0, 10.0], [-30.0, -30.0], [10.0, -30.0]]]
    n = len(ring)
    V = np.r_[np.c_[ring, np.zeros(n)], np.c_[ring, np.full(n, 40.0)], [[-10, -10, 0], [-10, -10, 40]]]
    i, j = np.arange(n), (np.arange(n) + 1) % n
    F = np.r_[np.c_[i, j, j + n], np.c_[i, j + n, i + n], np.c_[np.full(n, 2 * n), j, i], np.c_[np.full(n, 2 * n + 1), i + n, j + n]]
    assert casesag.sag(V, F)[0] == pytest.approx(10 * (1 - np.cos(np.radians(7.5))), rel=0.05)


def test_flat_and_empty_meshes_read_nothing():
    from kinds_made import blocks
    V, F = blocks(np.ones((2, 2, 2)), 1.0)[:2]
    assert casesag.sag(V, F) == (0.0, 0)
    assert casesag.sag(np.zeros((0, 3)), np.zeros((0, 3), int)) == (0.0, 0)


def test_size_and_turn_do_not_matter():
    V, F = lathe(band(10, 30, 12), 72)
    q, _ = np.linalg.qr(np.random.default_rng(3).normal(size=(3, 3)))
    a = casesag.sag(V, F)[0]
    assert casesag.sag(V @ q * 25.4, F if np.linalg.det(q) > 0 else F[:, ::-1])[0] == pytest.approx(25.4 * a, rel=0.01)


def test_the_switch(monkeypatch):
    V, F = lathe(band(10, 30, 12), 72)
    b = K.Body((meshio.Shell(V, F),), 0.014, 0.014)
    monkeypatch.setattr(K, "CASE_SAG", False)
    r = K._chords(b)
    assert r.value == K.CHORDS_WITHIN and "segmenter" not in r.data
    monkeypatch.setattr(K, "CASE_SAG", True)
    q = K._chords(b)
    assert q.value == K.CHORDS_PAST and q.data["segmenter"] == r.data["sag"]


def fan(n, r, depth, wall=10.0, across=None):
    """A prism of n sides, r wide, with a point on its top: a pyramid (depth over 0) or a dimple (under 0). across: the top is a square plate of
    that half width, and the point stands on an n-sided part of it."""
    a = 2 * np.pi * (np.arange(n) + 0.31) / n
    ring = np.c_[r * np.cos(a), r * np.sin(a)]
    i, j = np.arange(n), (np.arange(n) + 1) % n
    if across is None:
        V = np.r_[np.c_[ring, np.full(n, -wall)], np.c_[ring, np.zeros(n)], [[0, 0, -wall], [0, 0, depth]]]
        return V, np.r_[np.c_[i, j, n + j], np.c_[i, n + j, n + i], np.c_[np.full(n, 2 * n), j, i], np.c_[np.full(n, 2 * n + 1), n + i, n + j]]
    m3 = pytest.importorskip("manifold3d")
    box = m3.Manifold.cube([2 * across, 2 * across, wall]).translate([-across, -across, -wall])
    tool = m3.Manifold.hull_points(np.r_[np.c_[ring, np.zeros(n)], np.c_[ring, np.ones(n)], [[0, 0, depth]]])
    m = (box - tool).to_mesh()
    return np.asarray(m.vert_properties, float)[:, :3], np.asarray(m.tri_verts)


@pytest.mark.parametrize("n", [3, 4, 5, 6, 7, 8])
@pytest.mark.parametrize("steep", [5, 15, 30])
def test_a_low_pyramid_is_no_curve(n, steep):
    # its sides face nearly the same way, so they bend by a few degrees; round its axis each turns by 45 or more
    assert casesag.sag(*fan(n, 20.0, 20 * np.tan(np.radians(steep))))[0] == 0


@pytest.mark.parametrize("n", [3, 4, 5, 6, 7, 8])
@pytest.mark.parametrize("steep", [5, 15, 30])
def test_a_dimple_with_flat_sides_is_no_curve(n, steep):
    # each side is one triangle bent on all three, as on a ball, but its rim bends the other way; and across the plate round it a rim is
    # followed by the opposite one, with the hole between them and not the plate
    assert casesag.sag(*fan(n, 20.0, -20 * np.tan(np.radians(steep)), 40.0, 35.0))[0] == 0


@pytest.mark.parametrize("n", [12, 24])
def test_a_low_pointed_cone_is_still_a_curve(n):
    # the sag at its foot: the gap of the round, leaning with the slope
    h = 20 * np.tan(np.radians(20))
    assert casesag.sag(*fan(n, 20.0, h))[0] >= 0.9 * 20 * (1 - np.cos(np.pi / n)) * np.sin(np.radians(20))


def test_a_ball_of_lone_triangles_is_still_a_curve():
    from scipy.spatial import ConvexHull
    k = np.arange(300) + 0.5
    z, a = 1 - 2 * k / 300, np.pi * (1 + 5 ** 0.5) * k
    P = 10 * np.c_[np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z]
    H = ConvexHull(P)
    F = np.array([t if np.dot(np.cross(P[t[1]] - P[t[0]], P[t[2]] - P[t[0]]), e[:3]) > 0 else t[::-1] for t, e in zip(H.simplices, H.equations)])
    gap = 10 + H.equations[:, 3]        # (how far each triangle stands off the ball)
    assert np.median(gap) <= casesag.sag(P, F)[0] <= gap.max()


def test_a_tube_of_triangles_pointing_up_and_down_keeps_its_sag():
    # two rings half a step apart: every triangle is bent on two sides that meet in a point, as a cone's are, but not in one they share
    n, R = 24, 10.0
    a = 2 * np.pi * np.arange(n) / n
    b = a + np.pi / n
    V = np.r_[np.c_[R * np.cos(a), R * np.sin(a), np.zeros(n)], np.c_[R * np.cos(b), R * np.sin(b), np.full(n, 30.0)], [[0, 0, 0], [0, 0, 30.0]]]
    i, j = np.arange(n), (np.arange(n) + 1) % n
    F = np.r_[np.c_[i, j, n + i], np.c_[j, n + j, n + i], np.c_[np.full(n, 2 * n), j, i], np.c_[np.full(n, 2 * n + 1), n + i, n + j]]
    assert casesag.sag(V, F)[0] == pytest.approx(R * (1 - np.cos(np.pi / n)), rel=0.02)
