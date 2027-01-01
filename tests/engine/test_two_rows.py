# New file 2026-12-28 (DESIGN_TWO_ROWS, standing on since 2026-12-31). Part of Mesh Mix-S2C, AGPL-3.0.
"""mmm/tworows.py, and the build's step that asks it (cad._straight_where_two_rows, DESIGN_TWO_ROWS). Every mesh is made here, turned by hand in strips, so the drawn surface is known. Each fault is run with the switch off first, which
shows the old answer."""
import math
from types import SimpleNamespace

import numpy as np
import pytest

import mms2c  # noqa: F401  (the engine's numeric kernel first)
from mmm import cad, faults, tworows
from mmm.fitting import Cone, Cylinder, Plane, Sphere, Torus

O, Z, NEAR = np.zeros(3), np.array([0.0, 0.0, 1.0]), 1e-5


def turned(prof, n, turn=None):
    """The closed outline prof, points (radius, height), turned round z in n steps, one strip a side: corners, triangles, the side each lies on. turn: a
    rotation of the whole."""
    a = 2 * math.pi * np.arange(n) / n
    V = np.concatenate([np.c_[r * np.cos(a), r * np.sin(a), np.full(n, z)] for r, z in prof])
    F, own = [], []
    for i in range(len(prof)):
        p, q = i * n + np.arange(n), (i + 1) % len(prof) * n + np.arange(n)
        for t in (np.c_[p, np.roll(p, -1), np.roll(q, -1)], np.c_[p, np.roll(q, -1), q]):
            F.append(t)
            own.append(np.full(n, i))
    V, F, own = V if turn is None else V @ turn.T, np.concatenate(F), np.concatenate(own)
    # (a tip is one corner, and its triangles without area go)
    keep, V2 = np.unique(np.round(V, 9), axis=0, return_inverse=True)
    F = V2.reshape(-1)[F]
    whole = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])
    return keep, F[whole], own[whole]


def beyond(F):
    """(n, 3): the triangle beyond each side."""
    side = {(a, b): t for t, f in enumerate(F.tolist()) for a, b in zip(f, f[1:] + f[:1])}
    return np.array([[side.get((b, a), -1) for a, b in zip(f, f[1:] + f[:1])] for f in F.tolist()])


def arc(R, r, z, a0, a1, n):
    """The points of a ring's profile (its centre R, z) from a0 to a1 degrees in n steps."""
    t = np.radians(np.linspace(a0, a1, n + 1))
    return list(zip(R + r * np.cos(t), z + r * np.sin(t)))


def body(mesh, surfaces):
    """What both places read of a Segmenter. surfaces: for each region its surface and the sides it holds."""
    V, F, own = mesh
    lab = np.full(len(F), -1)
    regs = []
    for prim, sides in surfaces:
        f = np.flatnonzero(np.isin(own, sides))
        lab[f] = len(regs)
        regs.append(SimpleNamespace(prim=prim, faces=f, sense=1.0, kind=prim.kind))
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    n = n / np.linalg.norm(n, axis=1)[:, None]

    def sense_of(prim, faces):
        return float(np.sign((prim.normal(V[F[faces]].mean(1)) * n[faces]).sum(1).sum()))
    return SimpleNamespace(report=SimpleNamespace(log=lambda *a, **k: None), _row_lengths=lambda: (cad.RING_MM, cad.CIRCLE_MM), V=V, F=F, nb=beyond(F), label=lab, regions=regs, tol=1e-3, exact_lim=NEAR, fn=n, sense_of=sense_of)


def told(seg):
    return [(r.prim.describe(), np.asarray(r.faces).tolist(), r.sense) for r in seg.regions]


def ball_through(p, q):
    """The ball round the z axis through two of an outline's points."""
    z = (q[0] ** 2 + q[1] ** 2 - p[0] ** 2 - p[1] ** 2) / 2 / (q[1] - p[1])
    return Sphere([0, 0, z], math.hypot(p[0], p[1] - z))


def off_middles(seg, i):
    r = seg.regions[i]
    return float(np.abs(r.prim.distance(seg.V[seg.F[r.faces]].mean(1))).max())


# ---- the rule itself

@pytest.mark.parametrize("turn", [None, np.linalg.qr(np.random.default_rng(3).normal(size=(3, 3)))[0]])
@pytest.mark.parametrize("n", [3, 4, 5, 12, 48])
def test_a_strip_is_read_the_same_whatever_the_order_of_its_corners(n, turn):
    """Part of a cone in 2 or 3 steps has as many corners in the plane of two of its straight lines as in a row's, so only the outline tells them apart."""
    V, F, own = turned([(4, 0), (6, 0), (5, 2)], n, turn)
    f = np.flatnonzero(own == 1)
    k = max(2, n // 4)
    rng = np.random.default_rng(n)
    for part in (f, np.r_[f[:k], f[n:n + k]]):
        for _ in range(8):
            new = rng.permutation(len(V))
            s = tworows.strip(V[np.argsort(new)], new[F], rng.permutation(part), NEAR)
            assert s is not None and sorted(np.round(s.r, 6)) == [5, 6]
            assert tworows.straight(s, NEAR).alpha == pytest.approx(math.atan(1 / 2))


def test_three_rows_and_a_flat_are_not_asked():
    V, F, own = turned([(0, 0)] + arc(0, 5, 0, 0, 90, 3)[:-1] + [(0, 5)], 24)
    assert tworows.strip(V, F, np.flatnonzero(np.isin(own, [1, 2])), NEAR) is None
    assert tworows.strip(V, F, np.flatnonzero(own == 0), NEAR) is None


def test_a_short_wall_on_a_turned_part_is_a_cylinder():
    """Radii that differ by the file's last digit make a cone whose tip is kilometres off."""
    turn = np.linalg.qr(np.random.default_rng(5).normal(size=(3, 3)))[0]
    V, F, own = turned([(2, 0), (5, 0), (5, 2), (2, 2)], 48, turn)
    V = V.astype(np.float32).astype(float)
    assert isinstance(tworows.straight(tworows.strip(V, F, np.flatnonzero(own == 1), NEAR), NEAR), Cylinder)


# ---- the build's step

@pytest.mark.parametrize("prof, side, deg", [
    ([(5, 0), (30, 0), (30, 6), (10, 6 + 20 * math.tan(math.radians(1.5))), (10, 20), (5, 20)], 2, 88.5),    # a flange that slopes a little
    ([(3, 0), (12, 0), (12, 12), (3, 12 + 9 * math.tan(math.radians(8)))], 2, 82),                             # the top of a boss
    ([(0, 0), (5, 0), (5, 9.5), (4.7, 10), (0, 10)], 2, math.degrees(math.atan(0.6)))])                         # a pin's chamfer
@pytest.mark.parametrize("locked", [False, True])
def test_a_slope_in_one_strip_is_a_cone_not_the_ball_through_its_corners(monkeypatch, prof, side, deg, locked):
    mesh = turned(prof, 48)
    def one():
        ball = ball_through(prof[side], prof[side + 1])
        ball.exact = NEAR
        if locked:
            ball.locked = True
        return body(mesh, [(ball, [side])])
    monkeypatch.setattr(cad, "TWO_ROWS", False)
    seg = one()
    assert np.abs(seg.regions[0].prim.distance(seg.V[np.unique(seg.F[seg.regions[0].faces])])).max() < NEAR      # (every corner lies on the ball)
    cad._straight_where_two_rows(seg, seg.regions)
    before = seg.regions[0].prim.kind
    assert before == "sphere" or locked         # (the old step reads our front end's own surfaces alone, and those by how far they stand off in mm)
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    seg = one()
    faces = seg.regions[0].faces.copy()
    cad._straight_where_two_rows(seg, seg.regions)
    cone = seg.regions[0].prim
    assert cone.kind == "cone" and math.degrees(cone.alpha) == pytest.approx(deg, abs=1e-6)
    assert cone.exact == NEAR and getattr(cone, "locked", False) == locked
    assert (seg.regions[0].faces == faces).all()
    assert off_middles(seg, 0) < 0.05


def test_the_size_of_the_part_does_not_matter(monkeypatch):
    """The old step lets a ball stand unless it is 0.01 mm off, so a boss drawn in inches kept it."""
    prof = [(3 / 25.4, 0), (12 / 25.4, 0), (12 / 25.4, 12 / 25.4), (3 / 25.4, (12 + 9 * math.tan(math.radians(8))) / 25.4)]
    for on, kind in ((False, "sphere"), (True, "cone")):
        monkeypatch.setattr(cad, "TWO_ROWS", on)
        ball = ball_through(prof[2], prof[3])
        ball.locked = True
        seg = body(turned(prof, 96), [(ball, [2])])
        cad._straight_where_two_rows(seg, seg.regions)
        assert seg.regions[0].prim.kind == kind


def test_a_part_of_the_flat_top_the_ball_took_goes_back(monkeypatch):
    """A flat triangle inside the upper row has its three corners on the ball too, and none of it lies on the cone."""
    prof = [(0, 0), (6, 0), (6, 9.5), (4, 10), (0, 10)]
    V, F, own = turned(prof, 24)
    top = np.flatnonzero(own == 3)
    # (the top without its middle: a fan, as programs cut a flat disc)
    rim = [t for f in top.tolist() for t in F[f].tolist() if np.hypot(*V[t, :2]) > 1]
    rim = sorted(set(rim), key=lambda t: math.atan2(V[t, 1], V[t, 0]))
    fan = np.array([[rim[0], rim[i], rim[i + 1]] for i in range(1, len(rim) - 1)])
    F, own = np.concatenate([F[own != 3], fan]), np.concatenate([own[own != 3], np.full(len(fan), 3)])
    own2 = own.copy()
    own2[np.flatnonzero(own == 3)[:5]] = 2          # (the ball holds five of the flat's triangles)
    for on in (False, True):
        monkeypatch.setattr(cad, "TWO_ROWS", on)
        seg = body((V, F, own2), [(ball_through(prof[2], prof[3]), [2]), (Plane([0, 0, 10], Z), [3])])
        cad._straight_where_two_rows(seg, seg.regions)
        kinds = [r.prim.kind for r in seg.regions]
        assert kinds == (["cone", "plane"] if on else ["sphere", "plane"])
        assert len(seg.regions[1].faces) == len(fan) - (0 if on else 5)
        if on:
            assert (seg.label[own == 3] == 1).all() and (seg.label[own == 2] == 0).all()


def rounded(n, rows, R=20, H=10, r=2):
    """A disc's rim rounded with r in so many strips; the sides 2 to 1 + rows are the round."""
    return turned([(8, 0), (R, 0)] + arc(R - r, r, H - r, 0, 90, rows) + [(8, H)], n), Torus([0, 0, H - r], Z, R - r, r)


def _through(p, q):
    if abs(p[0] - q[0]) < 1e-9:
        return Cylinder(O, Z, p[0])
    k = (q[0] - p[0]) / (q[1] - p[1])
    return Cone([0, 0, p[1] - p[0] / k], Z if k > 0 else -Z, math.atan(abs(k)))


# ---- clauses of the rule, one by one

def ring_of(steps, bands=()):
    """A ring 22/8 whose tube turns by these angles from row to row (degrees, 360 in all), from its outermost point on: the mesh."""
    t = np.radians(np.cumsum([0] + list(steps))[:-1])
    return turned(list(zip(22 + 8 * np.cos(t), 8 * np.sin(t))), 48)


def asked(mesh, side, beside=(), mates=None):
    """Whether that side may be the ring's, whose own sides are mates (all but the two asked about)."""
    V, F, own = mesh

    def of(s):
        return np.flatnonzero(np.isin(own, s))
    return tworows.joins(V, F, of([side]), Torus(O, Z, 22, 8), of(mates or [k for k in range(own.max() + 1) if k != side and k not in beside]), NEAR, [of([b]) for b in beside])


def test_a_strip_beside_a_step_left_out_is_the_rings_own():
    """OpenCascade leaves a step out here and there near a cut. A drilled ring's strip of 19.95 degrees beside strips of 14.11 became a cone, and the part wasn't
    built in 200 s."""
    mesh = ring_of([20] + [14] * 10 + [20] + [15] * 12)
    assert asked(mesh, 0)
    assert asked(ring_of([19] + [11] * 31), 0)              # (the only one of its width)
    assert not asked(ring_of([41] + [11] * 29), 0)
    assert asked(mesh, 1, mates=[2, 3]) and not asked(mesh, 0, mates=[2, 3])        # (two strips show no step: no wider than they are)


def test_a_band_as_wide_that_the_ring_holds_already_is_no_witness():
    """A ring that swallowed one turned band would take every other. Its own steps say no, and the band beside is no like strip: they share no row."""
    mesh = ring_of([60] + [12] * 10 + [60] + [12] * 10)
    assert not asked(mesh, 0)
    assert not asked(mesh, 0, beside=[11])


def test_a_witness_beside_is_as_wide_and_shares_a_row():
    mesh = ring_of([40, 40] + [10] * 14 + [40, 30] + [10] * 7)
    assert asked(mesh, 0, beside=[1])
    assert not asked(mesh, 0, beside=[16])          # (as wide, elsewhere)
    assert not asked(mesh, 16, beside=[17])         # (beside, not as wide)


def test_a_round_about_another_axis_says_nothing():
    V, F, own = turned([(4, 0), (6, 0), (5, 2)], 24)
    s = tworows.strip(V, F, np.flatnonzero(own == 1), NEAR)
    assert tworows._profile(s, Sphere([0, 0, 1], 5)) is not None
    assert tworows._profile(s, Sphere([0.1, 0, 1], 5)) is None and tworows._profile(s, Torus(O, [0, 0.1, 1], 5, 1)) is None


def test_a_strip_in_pieces_and_one_with_a_tip_are_read():
    V, F, own = turned([(4, 0), (6, 0), (5, 2)], 48)
    f = np.flatnonzero(own == 1)
    s = tworows.strip(V, F, f[f % 4 != 3], NEAR)            # (twelve pieces of three steps each)
    assert s is not None and sorted(np.round(s.r, 6)) == [5, 6]
    V, F, own = turned([(0, 0), (5, 0), (0, 3)], 24)
    s = tworows.strip(V, F, np.flatnonzero(own == 1), NEAR)
    assert sorted(np.round(s.r, 6)) == [0, 5] and tworows.straight(s, NEAR).alpha == pytest.approx(math.atan(5 / 3))


def test_rows_run_along_the_outline():
    """Three steps of a cylinder stand on two circles round an axis across it as well, and a ring claimed there names that axis."""
    V, F, own = turned([(4, 0), (6, 0), (6, 2), (4, 2)], 12)
    f = np.flatnonzero(own == 1)
    f = np.r_[f[:3], f[12:15]]
    d = V[np.unique(F[f])].mean(0) * [1, 1, 0]
    s = tworows.strip(V, F, f, NEAR, d)
    assert abs(s.d @ Z) == pytest.approx(1) and isinstance(tworows.straight(s, NEAR), Cylinder)


def test_the_axis_comes_from_both_rows():
    """Three corners of one short row lean by degrees in a file of three decimals."""
    for seed in range(20):
        turn = np.linalg.qr(np.random.default_rng(seed).normal(size=(3, 3)))[0]
        V, F, own = turned([(4, 0), (6, 0), (5, 0.4)], 96, turn)
        f = np.flatnonzero(own == 1)
        s = tworows.strip(np.round(V, 3), F, np.r_[f[:8], f[96:104]], 4e-3)
        assert abs(s.d @ turn[:, 2]) > math.cos(math.radians(0.2))          # (0.14 degrees at worst; from three corners 0.78)


def test_what_is_left_alone(monkeypatch):
    """A swept surface that calls itself a ball, and a ball that holds flat triangles no flat beside it takes back."""
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    prof = [(3, 0), (12, 0), (12, 12), (3, 13)]
    for name in ("motion", "geom", None):
        ball = ball_through(prof[2], prof[3])
        if name:
            setattr(ball, name, 1)
        seg = body(turned(prof, 24), [(ball, [2])])
        cad._straight_where_two_rows(seg, seg.regions)
        assert seg.regions[0].prim.kind == ("sphere" if name else "cone")
    prof = [(0, 0), (6, 0), (6, 9.5), (4, 10), (0, 10)]
    V, F, own = turned(prof, 24)
    rim = np.flatnonzero((np.abs(np.hypot(V[:, 0], V[:, 1]) - 4) < 1e-6) & (V[:, 2] > 9.9))
    rim = rim[np.argsort(np.arctan2(V[rim, 1], V[rim, 0]))]
    F, own = np.r_[F[own != 3], [[rim[0], rim[1], rim[2]]]], np.r_[own[own != 3], 2]
    seg = body((V, F, own), [(ball_through(prof[2], prof[3]), [2])])
    before = told(seg)
    cad._straight_where_two_rows(seg, seg.regions)
    assert told(seg) == before


def test_the_side_is_read_again(monkeypatch):
    """A countersink: the ball through it bulged into the material's side, whatever side the region was told before."""
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    seg = body(turned([(3, 0), (12, 0), (12, 8), (5, 8), (3, 6)], 48), [(ball_through((5, 8), (3, 6)), [3])])
    cad._straight_where_two_rows(seg, seg.regions)
    assert seg.regions[0].prim.kind == "cone" and seg.regions[0].sense == -1


def test_a_chamfer_in_a_file_of_few_digits_is_asked_too(monkeypatch):
    """Its corners stand up to 1.4 times the file's limit off the ball, and held to the limit itself they stood on no two rows."""
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    turn = np.linalg.qr(np.random.default_rng(7).normal(size=(3, 3)))[0]
    prof = [(0, 0), (5, 0), (5, 9.5), (4.7, 10), (0, 10)]
    V, F, own = turned(prof, 48, turn)
    ball = ball_through(prof[2], prof[3])
    ball.c = turn @ ball.c          # (of the surface drawn: its rounded corners stand off it)
    V = np.round(V, 3)
    seg = body((V, F, own), [(ball, [2])])
    off = np.abs(ball.distance(V[np.unique(F[own == 2])])).max()
    for share, kind in ((1 / 1.4, "cone"), (1 / 10, "sphere")):
        seg.exact_lim, seg.regions[0].prim = off * share, ball
        assert tworows.strip(V, F, seg.regions[0].faces, off * share) is None
        cad._straight_where_two_rows(seg, seg.regions)
        assert seg.regions[0].prim.kind == kind


# ---- what is right stays

def test_sound_parts_come_out_unchanged(monkeypatch):
    """Rounds on three rows or more, cones, cylinders and flats: the same surfaces with the same triangles in the same order, and the mesh untouched."""
    dome = [(0, 0)] + arc(0, 30, 0, 0, 90, 9)[:-1] + [(0, 30)]
    parts = [(turned(dome, 48), [(Plane(O, -Z), [0]), (Sphere(O, 30), list(range(1, 10)))]),
             (rounded(48, 3)[0], [(Plane(O, -Z), [0]), (Cylinder(O, Z, 20), [1]), (Torus([0, 0, 8], Z, 18, 2), [2, 3, 4]), (Plane([0, 0, 10], Z), [5])]),
             (rounded(12, 2)[0], [(Plane(O, -Z), [0]), (Cylinder(O, Z, 20), [1]), (Torus([0, 0, 8], Z, 18, 2), [2, 3]), (Plane([0, 0, 10], Z), [4])]),
             (turned([(4, 0), (6, 0), (5, 2)], 24), [(Plane(O, -Z), [0]), (_through((6, 0), (5, 2)), [1]), (_through((5, 2), (4, 0)), [2])])]
    for mesh, surfaces in parts:
        out = []
        for on in (False, True):
            monkeypatch.setattr(cad, "TWO_ROWS", on)
            seg = body(tuple(x.copy() for x in mesh), surfaces)
            cad._straight_where_two_rows(seg, seg.regions)
            assert (seg.V == mesh[0]).all() and (seg.F == mesh[1]).all()
            out.append((told(seg), seg.label.tolist()))
        assert out[0] == out[1]
        assert len(out[1][0]) == len(surfaces)


@pytest.mark.parametrize("n, kind", [(4, "sphere"), (5, "sphere"), (6, "cone"), (7, "cone")])
def test_a_straight_surface_needs_more_corners_than_it_has_numbers(monkeypatch, n, kind):
    """ABC 00001934: four triangles round a tip, five corners, where the designer has a small rod. A cone has six numbers and goes through any such fan, as the ball does, and it stood twice
    as far off the rod as the ball. The strips of seven triangles that a designer's cone was meshed with elsewhere have nine corners: those are asked."""
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    V, F, own = turned([(0, 0), (3, 1), (3, -2), (0, -2)], n)
    seg = body((V, F, own), [(Sphere([0, 0, 5], 5), [0])])
    cad._straight_where_two_rows(seg, seg.regions)
    assert seg.regions[0].prim.kind == kind


def test_a_corner_written_twice_is_one(monkeypatch):
    """The same fan with two of its corners doubled a hair apart became a cone, for the corners were counted by number."""
    V, F, own = turned([(0, 0), (3, 1), (3, -2), (0, -2)], 4)
    f = np.flatnonzero(own == 0)
    F, more = F.copy(), []
    for t, c in zip(f[:2], [v for v in np.unique(F[f]) if np.hypot(*V[v, :2]) > 1][:2]):
        t, k = next((q, w) for q in f for w in range(3) if F[q, w] == c)
        more.append(V[c] + [0, 0, 1e-7])
        F[t, k] = len(V) + len(more) - 1
    V = np.vstack([V, more])
    assert len(np.unique(F[f])) == 7
    for locked in (False, True):            # (nor may the old step name it, which has no count)
        monkeypatch.setattr(cad, "TWO_ROWS", True)
        ball = Sphere([0, 0, 5], 5)
        if locked:
            ball.locked = True
        seg = body((V, F, own), [(ball, [0])])
        cad._straight_where_two_rows(seg, seg.regions)
        assert seg.regions[0].prim.kind == "sphere"


# ---- what speaks for a round (in doubt a wall is straight)

def solid(prof, n, found, rest=(), scale=1.0, noise=None):
    """The turned outline with the surface found on side k, found = (k, surface), and the flats, walls and cones of the other sides as their regions (rest: others there)."""
    k, prim = found
    prof = [(r * scale, z * scale) for r, z in prof]
    rest = dict(rest)
    surfaces, m = [(prim, [k])], len(prof)
    for i in range(m):
        a, b = prof[i], prof[(i + 1) % m]
        if i == k or i in rest and rest[i] is None:
            continue
        if i in rest:
            if rest[i][1][0] == i:
                surfaces.append(rest[i])
        else:
            surfaces.append((Plane([0, 0, a[1]], Z) if abs(a[1] - b[1]) < 1e-12 else _through(a, b), [i]))
    seg = body(turned(prof, n), surfaces)
    return seg


def kind_of(seg):
    cad._straight_where_two_rows(seg, seg.regions)
    return seg.regions[0].prim.kind


FILLET = [(8, 0), (20, 0), (20, 8), (18, 10), (8, 10)]


def test_a_fillet_in_one_strip_stays_where_both_walls_lead_into_it(monkeypatch):
    """The wall and the top both turn away by 45 degrees. On rims of 12 steps the maker drew arcs so coarsely that one strip may be a round; on 96 it would have drawn more, and the strip is
    the 45 degree chamfer it looks like."""
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    for n, kind in ((12, "torus"), (24, "torus"), (30, "cone"), (96, "cone")):     # (the sag's limit lies at 25.9 sides)
        assert kind_of(solid(FILLET, n, (2, Torus([0, 0, 8], Z, 18, 2)))) == kind, n
    # (the same with the ring found quite otherwise: two rows don't fix its radius, so the walls are asked, not the ring)
    for r in (1.5, 3.0, 5.0):
        mid, out = np.array([19, 9.0]), np.array([1, 1]) / math.sqrt(2)
        c = mid - out * math.sqrt(r * r - 2)
        ring = Torus([0, 0, c[1]], Z, c[0], r)
        seg = solid(FILLET, 12, (2, ring))
        assert np.abs(ring.distance(seg.V[np.unique(seg.F[seg.regions[0].faces])])).max() < 1e-9
        assert kind_of(seg) == "torus", r


def test_a_ball_gets_nothing_from_walls_that_lead_into_a_ring(monkeypatch):
    """ABC 00002457: ten chamfers with two like legs on coarse rims stayed balls, for their neighbours lead into one round. That round is a ring, and the ball touches neither."""
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    assert kind_of(solid(FILLET, 12, (2, ball_through((20, 8), (18, 10))))) == "cone"
    assert kind_of(solid(FILLET, 12, (2, Torus([0, 0, 8], Z, 18, 2)))) == "torus"


@pytest.mark.parametrize("prof", [
    [(8, 0), (20, 0), (20, 8), (18, 10), (18, 14), (8, 14)],         # it turns as far beyond the upper rim, but the other way
    [(8, 0), (20, 0), (20, 8), (18, 10), (8, 14)],                      # one rim as the ring leaves it, the other not
    [(8, 0), (20, 0), (20, 9), (15, 10), (8, 10)]])                     # a chamfer with unlike legs
def test_walls_that_lead_into_no_round_leave_a_straight_one(monkeypatch, prof):
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    assert kind_of(solid(prof, 12, (2, ball_through(prof[2], prof[3])))) == "cone"


def test_a_wall_between_two_flats_is_straight(monkeypatch):
    """The radius gauge: both flats turn away by a right angle, and the round that touches both turns by half a circle. No strip is that."""
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    prof = [(20, 0), (32, 0), (32, 7.2), (20, 7.2)]
    for n in (12, 53, 200):
        seg = solid(prof, n, (1, Sphere([0, 0, 3.6], math.hypot(32, 3.6))))
        assert kind_of(seg) == "cylinder" and seg.regions[0].prim.r == pytest.approx(32, abs=1e-9)


def test_a_tapered_wall_beside_a_fillet_is_a_cone(monkeypatch):
    """The button: the fillet at the wall's foot is round, but it leads into the wall without a turn, so it speaks for a straight one."""
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    a = math.radians(3)
    foot = [(6 - 0.5 * math.sin(a) + 0.5 * math.cos(a) - 0.5 * math.cos(t), 0.5 - 0.5 * math.sin(t)) for t in np.linspace(math.pi / 2, a, 5)]
    x0, z0 = foot[-1]
    prof = [(3, -2), (12, -2), (12, foot[0][1])] + foot + [(x0 - 3 * math.tan(a), z0 + 3), (3, z0 + 3)]
    k = 2 + len(foot)
    c = np.array([foot[0][0], foot[0][1] + 0.5])
    ring = Torus([0, 0, c[1]], Z, c[0], 0.5)
    seg = solid(prof, 54, (k, ball_through(prof[k], prof[k + 1])), {i: (ring, list(range(3, k))) for i in range(3, k)})
    assert np.abs(ring.distance(seg.V[np.unique(seg.F[np.isin(seg.label, [r for r, x in enumerate(seg.regions) if x.prim is ring])])])).max() < 1e-9
    assert kind_of(seg) == "cone"


def test_a_strip_of_a_ball_beside_it_stays_that_balls(monkeypatch):
    """One strip its own region, the rest of the same ball beside it, or across a groove."""
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    ball = Sphere(O, 10)
    prof = [(0, -12), (10, -12)] + arc(0, 10, 0, 0, 80, 8) + [(0, arc(0, 10, 0, 0, 80, 8)[-1][1])]
    for k in (2, 5, 9):
        rest = {i: (ball, [q for q in range(2, 10) if q != k]) for i in range(2, 10) if i != k}
        if k == 2:
            rest = {i: (ball, list(range(3, 10))) for i in range(3, 10)}
        assert kind_of(solid(prof, 24, (k, Sphere(O, 10)), rest)) == "sphere", k
    a, b = arc(0, 10, 0, 0, 50, 5), arc(0, 10, 0, 60, 70, 1)
    prof = [(0, -12), (10, -12)] + a + [(a[-1][0] - 2, a[-1][1]), (b[0][0] - 2 if b[0][0] - 2 > 0 else 1, b[0][1])] + b + [(0, b[-1][1])]
    k = 2 + len(a) + 2
    assert math.hypot(*prof[k]) == pytest.approx(10) and math.hypot(*prof[k + 1]) == pytest.approx(10)
    assert kind_of(solid(prof, 24, (k, Sphere(O, 10)), {i: (ball, list(range(2, 7))) for i in range(2, 7)})) == "sphere"


def test_a_bore_turned_in_a_ring_is_no_strip_of_it(monkeypatch):
    """Both rims of the bore are the ring's own corners, but it turns further than any strip of the ring."""
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    half = math.degrees(math.acos(6 / 8))
    prof = arc(22, 8, 0, 180 + half, 540 - half, 19)
    m = len(prof)
    ring = Torus(O, Z, 22, 8)
    seg = solid(prof, 96, (m - 1, Torus(O, Z, 22, 8)), {i: (ring, list(range(m - 1))) for i in range(m - 1)})
    assert kind_of(seg) == "cylinder"
    # (on coarse rims too: there the ring's own steps say it, not the rims')
    seg = solid(prof, 12, (m - 1, Torus(O, Z, 22, 8)), {i: (ring, list(range(m - 1))) for i in range(m - 1)})
    assert kind_of(seg) == "cylinder"


def test_two_rounds_one_strip_each_run_into_each_other(monkeypatch):
    """An S of two arcs. Where the other arc is known, it speaks; where it stands on two rows itself nothing can be read from it, and whichever is asked first, both come out alike."""
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    r, a = 5.0, math.radians(30)
    x, z = 20.0, 0.0
    p1 = (x - r * math.sin(a), z + r * (1 - math.cos(a)))
    mid = [(x - r * math.sin(t), z + r * (1 - math.cos(t))) for t in np.linspace(0, a, 4)]
    p2 = (p1[0] - r * math.sin(a), p1[1] + r * (1 - math.cos(a)))
    low, up = Torus([0, 0, r], Z, x, r), Torus([0, 0, p2[1] - r], Z, p2[0], r)
    prof = [(8, -3), (30, -3), (30, 0)] + mid + [p2, (8, p2[1])]
    assert kind_of(solid(prof, 12, (6, up), {i: (low, [3, 4, 5]) for i in (3, 4, 5)})) == "torus"
    prof = [(8, -3), (30, -3), (30, 0), (x, 0), p1, p2, (8, p2[1])]
    got = []
    for first in (3, 4):
        prims = {3: Torus([0, 0, r], Z, x, r), 4: Torus([0, 0, p2[1] - r], Z, p2[0], r)}
        seg = solid(prof, 12, (first, prims[first]), {7 - first: (prims[7 - first], [7 - first])})
        cad._straight_where_two_rows(seg, seg.regions)
        got.append(sorted((float(seg.V[seg.F[q.faces]].mean()), q.prim.kind) for q in seg.regions))
    assert got[0] == got[1]


def test_a_dome_that_runs_into_its_wall_stays(monkeypatch):
    """One rim touched by the ball itself is enough: no wall touches a ball by chance."""
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    a = math.radians(25)
    top = (10 * math.cos(a), 5 + 10 * math.sin(a))
    prof = [(0, 0), (10, 0), (10, 5), top, (0, top[1])]
    assert kind_of(solid(prof, 12, (2, Sphere([0, 0, 5], 10)))) == "sphere"
    # (and a ball that no neighbour touches is a wall)
    prof = [(0, 0), (9, 0), (9, 5), (8, 9), (0, 9)]
    assert kind_of(solid(prof, 12, (2, ball_through((9, 5), (8, 9))))) == "cone"


@pytest.mark.parametrize("scale", [1.0, 1 / 25.4, 1000.0])
def test_the_answers_are_the_same_in_every_unit(monkeypatch, scale):
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    for n, kind in ((12, "torus"), (96, "cone")):
        for locked in (False, True):
            ring = Torus([0, 0, 8 * scale], Z, 18 * scale, 2 * scale)
            if locked and scale > 0.5:
                continue            # (there the old step names our front end's own by how far it stands off in mm, as ever)
            seg = solid(FILLET, n, (2, ring), scale=scale)
            seg.exact_lim, seg.tol = NEAR * scale, 1e-3 * scale
            assert kind_of(seg) == kind


def test_a_small_fillet_our_front_end_found_stays(monkeypatch):
    """A wall of radius 10, a fillet of 0.5 turning by 20 degrees. The old step let it be, and the new one asked nobody."""
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    a = math.radians(20)
    x, z = 9.5 + 0.5 * math.cos(a), 5 + 0.5 * math.sin(a)
    prof = [(4, 0), (10, 0), (10, 5), (x, z), (x - 4 * math.sin(a), z + 4 * math.cos(a)), (4, z + 4 * math.cos(a))]
    ring = Torus([0, 0, 5], Z, 9.5, 0.5)
    ring.locked = True
    assert kind_of(solid(prof, 48, (2, ring))) == "torus"


def test_nothing_raised_and_what_fails_is_said(monkeypatch):
    """A ball on two flat caps at two heights has no triangle from row to row."""
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    V, F, own = turned([(0, 0), (5, 0), (5, 3), (0, 3)], 12)
    seg = body((V, F, own), [(Sphere([0, 0, 1.5], math.hypot(5, 1.5)), [0, 2])])
    keep = np.concatenate([[t for t in np.flatnonzero(own == k) if np.hypot(*V[F[t]][:, :2].T).min() > 1e-9] for k in (0, 2)]).astype(int)
    seg.regions[0].faces = keep if len(keep) > 1 else seg.regions[0].faces
    cad._straight_where_two_rows(seg, seg.regions)
    assert seg.regions[0].prim.kind == "sphere"
    said, caught = [], []
    monkeypatch.setattr(faults, "caught", lambda e: caught.append(e))
    monkeypatch.setattr(tworows, "speaks", lambda *a: 1 / 0)
    seg = solid(FILLET, 96, (2, Torus([0, 0, 8], Z, 18, 2)))
    cad._straight_where_two_rows(seg, seg.regions, SimpleNamespace(log=said.append))
    assert seg.regions[0].prim.kind == "torus" and isinstance(caught[0], ZeroDivisionError) and any("couldn't be asked" in m for m in said)


def test_a_round_radius_stays_round(monkeypatch):
    """3.75 came out as 3.7499999991 from its corners."""
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    prof = [(1, 0), (3.75, 0), (3.75, 2), (1, 2)]
    seg = solid(prof, 48, (1, Sphere([0, 0, 1], math.hypot(3.75, 1))))
    seg.V[:, :2] *= 1 - 3e-10
    assert kind_of(seg) == "cylinder" and seg.regions[0].prim.r == 3.75


def test_the_log_says_what_was_done_and_what_was_not(monkeypatch):
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    said = []
    seg = solid([(20, 0), (32, 0), (32, 7.2), (20, 7.2)], 53, (1, Sphere([0, 0, 3.6], math.hypot(32, 3.6))))
    cad._straight_where_two_rows(seg, seg.regions, SimpleNamespace(log=said.append))
    assert said[1].startswith("TWOROWS 1 named anew: sphere r 32.2") and "a cylinder, 106 triangles" in said[1]
    said.clear()
    cad._straight_where_two_rows(*(lambda q: (q, q.regions))(solid(FILLET, 12, (2, Torus([0, 0, 8], Z, 18, 2)))), SimpleNamespace(log=said.append))
    assert len(said) == 2 and "closest vote" in said[1] and said[0].startswith("TWOROWS 1 on two rows not named anew: torus r 2 ") and "both its neighbours lead into one round" in said[0]


@pytest.mark.parametrize("few", [1, 2])
def test_a_scrap_of_the_same_wall_doesnt_speak_for_the_ball(monkeypatch, few):
    """A slope whose ball was found in two pieces, one of them a side or two of the strip. The scrap has two or three corners on a rim: it is no strip, but it doesn't show the ball anywhere but on
    the two rows either."""
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    prof = [(0, 0), (5, 0), (5, 9.5), (4.4, 10), (0, 10)]
    mesh = turned(prof, 48)
    ball = ball_through(prof[2], prof[3])
    seg = body(mesh, [(ball, [2])])
    faces = seg.regions[0].faces
    at = np.degrees(np.arctan2(*seg.V[seg.F[faces]].mean(1)[:, 1::-1].T)) % 360
    scrap = faces[at < few * 7.5]
    assert len(scrap) == 2 * few
    seg.regions[0].faces = np.setdiff1d(faces, scrap)
    seg.regions.append(SimpleNamespace(prim=ball_through(prof[2], prof[3]), faces=scrap, sense=1.0, kind="sphere"))
    seg.label[scrap] = 1
    cad._straight_where_two_rows(seg, seg.regions)
    assert seg.regions[0].prim.kind == "cone"


def test_every_round_that_holds_the_strip_is_asked(monkeypatch):
    """Two pieces of one ball stand beside the strip, and only the second has strips as wide: which comes first is no reason."""
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    fine, wide = arc(0, 10, 0, 0, 10, 10), arc(0, 10, 0, 20, 60, 4)
    prof = [(0, -12), (10, -12)] + fine + wide + [(0, wide[-1][1])]
    k = 2 + 10          # (the strip from 10 to 20 degrees)
    a, b = list(range(2, k)), list(range(k + 1, k + 5))
    got = []
    for one, two in ((a, b), (b, a)):
        seg = body(turned(prof, 24), [(Sphere(O, 10), one), (Sphere(O, 10), two), (Sphere(O, 10), [k])])
        cad._straight_where_two_rows(seg, seg.regions)
        got.append(seg.regions[2].prim.kind)
    assert got == ["sphere", "sphere"]


def test_the_rounds_near_a_corner_are_those_their_own_measure_finds():
    """Asked all at once, the balls and rings near a point are at least those the surfaces themselves find within the limit, and none more than a hair beyond it."""
    rng = np.random.default_rng(5)
    regs, near = [], 0.4
    for i in range(300):
        c, d = rng.uniform(-5, 5, 3), rng.normal(size=3)
        prim = Sphere(c, rng.uniform(1, 5)) if i % 2 else Torus(c, d / np.linalg.norm(d), rng.uniform(3, 6), rng.uniform(0.5, 2))
        regs.append(SimpleNamespace(prim=prim, kind=prim.kind, faces=np.arange(3)))
    regs.insert(7, SimpleNamespace(prim=Plane(O, Z), kind="plane", faces=np.arange(3)))
    rounds = tworows._rounds(regs)
    some = 0
    for p in rng.uniform(-6, 6, (40, 3)):
        off = [float(np.abs(r.prim.distance(p[None]))[0]) if r.kind != "plane" else np.inf for r in regs]
        got = tworows._near_by(p, rounds, near)
        assert got == sorted(got) and {k for k, x in enumerate(off) if x <= near} <= set(got) and all(off[k] <= 1.011 * near for k in got)
        some += len(got)
    assert some > 40 and tworows._near_by(O, tworows._rounds([]), near) == []


# ---- ties, and rings between walls that don't agree

def ring_through(p, q, r):
    """A ring round z whose profile is an arc of radius r through two of an outline's points, bulging outward."""
    p, q = np.array(p, float), np.array(q, float)
    t = (q - p) / np.linalg.norm(q - p)
    c = (p + q) / 2 - np.array([t[1], -t[0]]) * math.sqrt(r * r - ((q - p) ** 2).sum() / 4)
    return Torus([0, 0, c[1]], Z, c[0], r)


def _half_a_rim(n, seed, more=0):
    """A fillet's strip on n sides, found as a ring that touches neither neighbour. Half of its upper rim borders the flat, the other half (and more sides of it) something nobody can read; the
    strip's triangles come in an order of their own."""
    seg = solid(FILLET, n, (2, ring_through(FILLET[2], FILLET[3], 3.0)))
    k = next(i for i, r in enumerate(seg.regions) if r.kind == "plane" and abs(r.prim.origin[2] - 10) < 1e-9)
    f, mine = seg.regions[k].faces, set(seg.regions[0].faces.tolist())
    rim = [t for t in f.tolist() if mine & set(seg.nb[t].tolist())]
    y = {t: seg.V[[v for v in seg.F[t] if abs(np.hypot(*seg.V[v, :2]) - 18) < 1e-6]].mean(0)[1] for t in rim}
    rim.sort(key=y.get)
    off = np.array(rim[:len(rim) // 2 - more])
    assert len(rim) == n
    seg.regions[k].faces = np.setdiff1d(f, off)
    seg.regions.append(SimpleNamespace(prim=SimpleNamespace(kind="freeform"), faces=off, sense=1.0, kind="freeform"))
    seg.label[off] = len(seg.regions) - 1
    seg.regions[0].faces = np.random.default_rng(seed).permutation(seg.regions[0].faces)
    return seg


@pytest.mark.parametrize("n", [10, 14, 18, 20])
def test_half_a_rim_is_no_more_than_half_whatever_the_order(monkeypatch, n):
    """Exactly half of the rim speaks for a round: rounding decided, and with it the order of the triangles (14 sides: 35 orders gave the ring, 25 the cone)."""
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    assert {kind_of(_half_a_rim(n, seed)) for seed in range(30)} == {"cone"}
    # (a side more on the flat, and it speaks, in every order: the margin takes no side away)
    if n <= 14:         # (finer rims would have been given another row)
        assert {kind_of(_half_a_rim(n, seed, more=1)) for seed in range(10)} == {"torus"}


def test_a_rim_whose_halves_say_two_things_says_nothing(monkeypatch):
    """The lower rim borders a wall on one half and a slope on the other: which of the two angles is the middle one is a tie as well."""
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    got = set()
    for seed in range(20):
        seg = solid(FILLET, 12, (2, ring_through(FILLET[2], FILLET[3], 3.0)))
        k = next(i for i, r in enumerate(seg.regions) if r.kind == "cylinder" and abs(r.prim.r - 20) < 1e-9)
        f = seg.regions[k].faces
        side = np.degrees(np.arctan2(*seg.V[seg.F[f]].mean(1)[:, 1::-1].T)) % 360 < 180
        assert side.sum() * 2 == len(f)
        seg.regions[k].faces = f[side]
        seg.regions.append(SimpleNamespace(prim=_through((22, 0), (20, 8)), faces=f[~side], sense=1.0, kind="cone"))
        seg.label[f[~side]] = len(seg.regions) - 1
        seg.regions[0].faces = np.random.default_rng(seed).permutation(seg.regions[0].faces)
        got.add(kind_of(seg))
    assert got == {"cone"}


@pytest.mark.parametrize("prof", [
    [(8, 0), (20, 0), (20, 8), (18, 10), (18, 14), (8, 14)],
    [(8, 0), (20, 0), (20, 8), (18, 10), (8, 14)]])
def test_a_ring_between_a_wall_and_something_else_is_a_cone(monkeypatch, prof):
    """The wall below turns away as a fillet's does, what stands above doesn't: one of two is not both. The ring found touches neither."""
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    assert kind_of(solid(FILLET, 12, (2, ring_through((20, 8), (18, 10), 3.0)))) == "torus"
    assert kind_of(solid(prof, 12, (2, ring_through((20, 8), (18, 10), 3.0)))) == "cone"


def test_many_are_counted_and_ten_are_named(monkeypatch):
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    prof, said, regs, meshes = [(0, 0), (5, 0), (5, 9.5), (4.4, 10), (0, 10)], [], [], []
    V, F, own = turned(prof, 24)
    n = 25
    for i in range(n):
        ball = ball_through(prof[2], prof[3])
        regs.append((Sphere(np.asarray(ball.c) + [20 * i, 0, 0], ball.r), [i]))
        meshes.append((V + [20 * i, 0, 0], F + i * len(V), np.where(own == 2, i, -1)))
    seg = body(tuple(np.concatenate(x) for x in zip(*meshes)), regs)
    cad._straight_where_two_rows(seg, seg.regions, SimpleNamespace(log=said.append))
    line = next(x for x in said if "named anew" in x)
    assert line.startswith("TWOROWS 25 named anew: ") and line.count("sphere r") == 10 and line.endswith("; and 15 more")
    assert all(r.prim.kind == "cone" for r in seg.regions)


def test_the_log_says_where_the_older_step_had_its_way_and_how_close_a_vote_was(monkeypatch):
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    said = []
    seg = _half_a_rim(14, 1)
    cad._straight_where_two_rows(seg, seg.regions, SimpleNamespace(log=said.append))
    assert "TWOROWS the closest vote: a rim that spoke 0.0000 of its length from half" in said
    ball, prof = Sphere(O, 10), [(0, -12), (10, -12)] + arc(0, 10, 0, 0, 80, 8) + [(0, arc(0, 10, 0, 0, 80, 8)[-1][1])]
    mine = Sphere(O, 10)
    mine.locked, mine.axis = True, Z
    seg, said = solid(prof, 96, (5, mine), {i: (ball, [q for q in range(2, 10) if q != 5]) for i in range(2, 10) if i != 5}), []
    cad._straight_where_two_rows(seg, seg.regions, SimpleNamespace(log=said.append))
    line = next(x for x in said if "not named anew" in x)
    assert "it is a strip of the round beside it" in line
    assert seg.regions[0].prim.kind == "cone" and line.endswith("(the older step makes it a cone all the same)")


def test_a_long_strip_may_be_a_round_by_its_angle(monkeypatch):
    """The two ways a program chooses its steps, by the angle or by the sag: a round of 50 degrees on rims of 12 sides, 40 long, sags more than four times what the rims do, but turns less than twice a side."""
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    a, L = math.radians(25), 40.0
    top = (20 - L * math.sin(a), L * math.cos(a))
    end = (2.0, top[1] + (top[0] - 2.0) / math.tan(2 * a))
    prof = [(1, -10), (20, -10), (20, 0), top, end, (1, end[1])]
    ring = ring_through((20, 0), top, 21.0)
    assert ring.R > 0
    assert L / 2 * math.tan(a / 2) > 4 * 20 * (1 - math.cos(math.pi / 12))
    assert kind_of(solid(prof, 12, (2, ring))) == "torus"


def test_the_edge_of_a_thin_disc_is_a_wall(monkeypatch):
    """Both flats turn away by a right angle to the same side, and so thin an edge sags less than the rims: but two flats square to a wall lead into no fillet, or every disc's edge would be one."""
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    assert kind_of(solid([(8, 0), (20, 0), (20, 1), (8, 1)], 12, (1, ring_through((20, 0), (20, 1), 2.0)))) == "cylinder"


def test_what_speaks_has_more_corners_than_numbers_and_one_off_the_rows(monkeypatch):
    """Pieces of the same ball beside the strip that show nothing: three triangles of the strip itself, on five corners, all on its two rows; and two triangles of the next strip, on four, which hold any ball."""
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    prof = [(0, -12), (10, -12)] + arc(0, 10, 0, 0, 40, 4) + [(0, arc(0, 10, 0, 0, 40, 4)[-1][1])]
    # (and one that shows it: two triangles of the next strip and two of the one after, six corners on three rows)
    for side, count, corners in (([3], 3, 5), ([4], 2, 4), ([4, 5], 4, 6)):
        seg = body(turned(prof, 24), [(Sphere(O, 10), [3])])
        own = turned(prof, 24)[2]
        f = np.flatnonzero(np.isin(own, side))
        f = f[np.argsort(np.degrees(np.arctan2(*seg.V[seg.F[f]].mean(1)[:, 1::-1].T)) % 360)][:count]
        assert len(np.unique(seg.F[f])) == corners
        seg.regions[0].faces = np.setdiff1d(seg.regions[0].faces, f)
        seg.regions.append(SimpleNamespace(prim=Sphere(O, 10), faces=f, sense=1.0, kind="sphere"))
        seg.label[f] = 1
        cad._straight_where_two_rows(seg, seg.regions)
        assert seg.regions[0].prim.kind == ("sphere" if corners == 6 else "cone"), corners


def test_a_neighbour_on_two_rows_itself_says_nothing(monkeypatch):
    """Two rings of one strip each touch along the rim they share, and nothing else touches either: neither is known, so neither speaks for the other."""
    monkeypatch.setattr(cad, "TWO_ROWS", True)
    a = math.radians(40)
    low, up = (16 + 4 * math.cos(a), 8 - 4 * math.sin(a)), (17 + 3 * math.cos(a), 8 + 3 * math.sin(a))
    prof = [(8, low[1]), low, (20, 8), up, (8, up[1])]
    A, B = Torus([0, 0, 8], Z, 16, 4), Torus([0, 0, 8], Z, 17, 3)
    for one, two in (((1, A), (2, B)), ((2, B), (1, A))):
        seg = solid(prof, 12, one, {two[0]: (two[1], [two[0]])})
        cad._straight_where_two_rows(seg, seg.regions)
        assert [r.prim.kind for r in seg.regions[:3]].count("cone") == 2 and all(r.prim.kind != "torus" for r in seg.regions)
