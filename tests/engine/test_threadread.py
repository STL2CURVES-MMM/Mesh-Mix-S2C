"""threadread: a thread's numbers come back from its mesh, and what only looks like a thread is refused with a reason."""
import math
import numpy as np
import pytest

from mms2c import threadread

TAU = 2 * math.pi
VEE = [(0.0, 3.3), (0.3, 3.3), (0.7, 4.0), (0.85, 4.0)]


def turned(d):
    d = np.asarray(d, float) / np.linalg.norm(d)
    x = np.cross(d, [0.3, 0.5, -0.8]); x /= np.linalg.norm(x)
    return np.stack([x, np.cross(d, x), d], 1), np.array([11.0, -7.0, 23.0])


def swept(nodes, lead, turns, steps=48, hand=1, starts=1, taper=0.0, arc=360.0, d=(0.2, -0.5, 0.8), closed=False, flip=False):
    """A surface: the profile's nodes carried along the screw, as float32 would keep it. closed: a wire's section, not one lead of a profile."""
    p = lead / starts
    ring = [(s + j * p, r) for j in range(starts) for s, r in nodes]
    ring = np.array(ring + ([ring[0]] if closed else [(ring[0][0] + lead, ring[0][1])]))
    n = int(round(turns * steps))
    U = np.arange(n + 1) * TAU / steps
    z = ring[:, 0] + lead * U[:, None] / TAU
    r = ring[:, 1] + taper * (z - lead * turns / 2)
    P = np.stack([r * np.cos(hand * U)[:, None], r * np.sin(hand * U)[:, None], z], -1)
    k = len(ring)
    i, j = np.meshgrid(np.arange(n), np.arange(k - 1), indexing="ij")
    keep = (np.degrees(U[:-1]) % 360 < arc - 1e-6)[i]
    a, b = i[keep] * k + j[keep], (i[keep] + 1) * k + j[keep]
    F = np.concatenate([np.stack([a, b, b + 1], 1), np.stack([a, b + 1, a + 1], 1)])
    if (hand < 0) != flip:
        F = F[:, ::-1]
    R, o = turned(d)
    V, F2 = np.unique((P.reshape(-1, 3) @ R.T + o).astype(np.float32), axis=0, return_inverse=True)
    return V.astype(float), F2.reshape(-1)[F]


@pytest.mark.parametrize("kw", [dict(), dict(hand=-1), dict(starts=2, lead=2.5), dict(starts=3, lead=3.75, hand=-1), dict(flip=True), dict(taper=1 / 32), dict(arc=120.0), dict(steps=16), dict(turns=2.0)])
def test_the_numbers_come_back(kw):
    kw = {**dict(lead=1.25, turns=9.0), **kw}
    V, F = swept(VEE, **kw)
    g = threadread.read(V, F)
    assert g.ok, g.words()
    assert abs(g.lead - kw["lead"]) < 1e-5 and g.starts == kw.get("starts", 1) and g.outside == (not kw.get("flip", False))
    # (the direction read may point the other way; the hand doesn't change with it)
    assert g.hand == kw.get("hand", 1) and abs(abs(g.taper) - kw.get("taper", 0.0)) < 1e-6
    R, o = turned((0.2, -0.5, 0.8))
    assert np.linalg.norm(np.cross(g.d, R[:, 2])) < 1e-5 and np.linalg.norm(np.cross(g.a - o, R[:, 2])) < 1e-4
    assert len(g.nodes) == 4 and all(p[0] == "line" for p in g.pieces)
    assert abs(abs(g.crest - g.root) - 0.7) < 1e-5
    assert bool(g.round) == ("arc" in kw)
    if g.round:
        assert len(g.round) == 1 and abs(g.round[0][1] - g.round[0][0] - 120.0) < 1.0


def test_a_rough_start_is_enough():
    V, F = swept(VEE, 1.25, 9.0)
    R, o = turned((0.2, -0.5, 0.8))
    d = R[:, 2] + 1e-3 * R[:, 0]
    g = threadread.read(V, F, start=dict(a=o + 0.01 * R[:, 1], d=d, lead=1.25 * 1.002, hand=1))
    assert g.ok and abs(g.lead - 1.25) < 1e-5


def test_round_crests_are_arcs():
    t = np.radians(np.linspace(-60, 60, 9))
    n = [(0.0, 3.4)] + [(0.7 + 0.25 * math.sin(a), 3.75 + 0.25 * math.cos(a)) for a in t]
    g = threadread.read(*swept(n, 1.4, 8.0))
    arcs = [p for p in g.pieces if p[0] == "arc"]
    assert g.ok and len(arcs) == 1 and abs(arcs[0][4] - 0.25) < 1e-4, g.words()


def test_a_chamfered_crest_is_not_an_arc():
    n = [(0.0, 3.3), (0.2, 3.3), (0.6, 3.9), (0.7, 4.0), (1.0, 4.0), (1.1, 3.9)]
    g = threadread.read(*swept(n, 1.5, 8.0))
    assert g.ok and len(g.nodes) == 6 and all(p[0] == "line" for p in g.pieces), g.words()


def test_the_size_as_drawn_where_the_circle_was_drawn_round():
    out = 1 / math.cos(math.pi / 36)                              # (corners outside the designed radius, as some libraries lay them)
    g = threadread.read(*swept([(s, r * out) for s, r in VEE], 1.25, 9.0, steps=36))
    assert g.ok and abs(2 * g.crest - 8 * out) < 1e-4 and abs(2 * g.design["crest"] - 8.0) < 1e-4 and g.design["steps"] == 36
    assert threadread.read(*swept(VEE, 1.25, 9.0, steps=36)).design == {}


def test_the_finders_profile_stands_in_where_corners_lie_anywhere():
    from mms2c import threads
    V, F = swept([(0.0, 3.3), (0.3, 3.3), (0.7, 4.0), (0.85, 4.0)], 1.25, 9.0, d=(0, 0, 1))
    o, rng = np.array([11.0, -7.0, 23.0]), np.random.default_rng(3)
    prof = np.array([(0.0, 3.3), (0.3, 3.3), (0.7, 4.0), (0.85, 4.0), (1.25, 3.3)])
    th = threads.Helical(o, (0, 0, 1), 1.25 / TAU, prof, True)
    # (a grid laid across the thread's surface at an odd slant: no corner stands on the next one's helix)
    n, k = 9 * 48, 40
    U = np.arange(n + 1) * TAU / 48
    s0 = np.arange(k + 1) / k * 1.25 + 0.0137 * U[:, None] * 1.618
    r = np.interp(np.mod(s0, 1.25), prof[:, 0], prof[:, 1])
    z = s0 + 1.25 * U[:, None] / TAU
    P = np.stack([r * np.cos(U)[:, None], r * np.sin(U)[:, None], z], -1).reshape(-1, 3)
    P = P @ np.stack([th.e1, th.e2, th.d]) + th.a + (o @ th.d) * 0
    i, j = np.meshgrid(np.arange(n), np.arange(k), indexing="ij"); i, j = i.ravel(), j.ravel()
    a, b = i * (k + 1) + j, (i + 1) * (k + 1) + j
    F = np.concatenate([np.stack([a, b, b + 1], 1), np.stack([a, b + 1, a + 1], 1)])
    g = threadread.read(P, F, start=dict(a=th.a, d=th.d, lead=th.lead, hand=1, helical=th))
    assert g.ok and abs(g.lead - 1.25) < 1e-5, g.words()


def test_a_spring_is_refused():
    c = [(0.3 * math.cos(a), 4 - 0.3 * math.sin(a)) for a in np.arange(12) * TAU / 12]
    g = threadread.read(*swept(c, 1.5, 8.0, closed=True))
    assert not g.ok and "spring" in g.why, g.words()


def test_rings_are_refused():
    V, F = swept(VEE, 1.25, 1.0)                        # (one lead of the profile turned, not carried)
    ring = np.array([(s + 1.25 * j, r) for j in range(10) for s, r in VEE])
    U = np.arange(48) * TAU / 48
    P = np.stack([ring[:, 1] * np.cos(U)[:, None], ring[:, 1] * np.sin(U)[:, None], np.tile(ring[:, 0], (48, 1))], -1).reshape(-1, 3)
    k = len(ring); i, j = np.meshgrid(np.arange(48), np.arange(k - 1), indexing="ij"); i, j = i.ravel(), j.ravel()
    a, b = i * k + j, (i + 1) % 48 * k + j
    F = np.concatenate([np.stack([a, b, b + 1], 1), np.stack([a, b + 1, a + 1], 1)])
    for start in (None, dict(a=[0, 0, 0], d=[0, 0, 1], lead=1.25, hand=1)):
        g = threadread.read(P, F, start=start)
        assert not g.ok and g.why, g.words()


def test_a_twist_drill_is_refused():
    g = threadread.read(*swept([(0.0, 2.0), (6.0, 2.0), (8.0, 4.0), (16.0, 4.0)], 40.0, 1.5, starts=2))
    assert not g.ok and "drill" in g.why, g.words()


def test_a_knurl_is_refused():
    nu, nz = 144, 80
    U, Z = np.meshgrid(np.arange(nu) * TAU / nu, np.arange(nz + 1) * 0.1, indexing="ij")
    tri = lambda t: np.abs((t % 1.0) - 0.5) * 2
    r = 5 - 0.5 * np.maximum(tri(24 * U / TAU + Z / 1.6), tri(24 * U / TAU - Z / 1.6))
    P = np.stack([r * np.cos(U), r * np.sin(U), Z], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(nu), np.arange(nz), indexing="ij"); i, j = i.ravel(), j.ravel()
    a, b = i * (nz + 1) + j, (i + 1) % nu * (nz + 1) + j
    F = np.concatenate([np.stack([a, b, b + 1], 1), np.stack([a, b + 1, a + 1], 1)])
    for start in (None, dict(a=[0, 0, 0], d=[0, 0, 1], lead=38.4, hand=1), dict(a=[0, 0, 0], d=[0, 0, 1], lead=1.6, hand=1)):
        g = threadread.read(P, F, start=start)
        assert not g.ok and g.why, g.words()


@pytest.mark.parametrize("long,taken", [(0.4, False), (0.95, True)])
def test_a_part_of_a_turn(long, taken):
    V, F = swept(VEE, 1.25, 3.0)
    R, o = turned((0.2, -0.5, 0.8))
    h = (V - o) @ R[:, 2]
    F = F[((h[F] > 1.25) & (h[F] < 1.25 * (1 + long))).all(1)]          # (cut flush, so much of a lead long)
    g = threadread.read(V, F, start=dict(a=o, d=R[:, 2], lead=1.25, hand=1))
    assert g.ok == taken and g.why, g.words()


def _round_crested(stray, lead=2.0, turns=5.0, steps=96):
    """A thread with a crest rounded by an arc of nine corners, whose lines of corners stray in radius by stray(angle along the helix, which line)."""
    root, top, half = 6.0, 7.0, 0.35
    crest = [(1.0 - half * math.cos(v), top + half * math.sin(v)) for v in np.linspace(math.pi / 6, 5 * math.pi / 6, 9)]
    nodes = [(0.05, root)] + crest + [(1.95, root)]
    ring = np.array(nodes + [(nodes[0][0] + lead, nodes[0][1])])
    n = int(turns * steps)
    U = np.arange(n + 1) * TAU / steps
    r = np.repeat(ring[None, :, 1], n + 1, 0)
    for j in range(1, 10):
        r[:, j] += stray(U, j)
    z = ring[:, 0] + lead * U[:, None] / TAU
    P = np.stack([r * np.cos(U)[:, None], r * np.sin(U)[:, None], z], -1)
    k = len(ring)
    i, j = (v.ravel() for v in np.meshgrid(np.arange(n), np.arange(k - 1), indexing="ij"))
    a, b = i * k + j, (i + 1) * k + j
    R, o = turned((0.2, -0.5, 0.8))
    V, F2 = np.unique((P.reshape(-1, 3) @ R.T + o).astype(np.float32), axis=0, return_inverse=True)
    return V.astype(float), F2.reshape(-1)[np.concatenate([np.stack([a, b, b + 1], 1), np.stack([a, b + 1, a + 1], 1)])]


@pytest.mark.parametrize("swing, waves", [(0.012, 4.37), (0.006, 7.1)])
def test_a_round_that_swings_in_a_regular_wave_is_read_as_the_round_it_swings_about(swing, waves):
    """A thread's rounding can be a spline that swings about the round that was drawn."""
    g = threadread.read(*_round_crested(lambda U, j: swing * np.sin(waves * U + 0.3)))
    assert g.ok, g.words()
    assert g.off["ripple"] == pytest.approx(swing, rel=0.05)
    assert g.crest == pytest.approx(7.35, abs=swing / 5) and g.root == pytest.approx(6.0, abs=1e-4)
    assert [p[0] for p in g.pieces].count("arc") == 1


def test_scatter_and_a_dent_of_the_same_size_are_no_wave():
    rng = np.random.default_rng(4)
    assert not threadread.read(*_round_crested(lambda U, j: 0.012 * rng.uniform(-1, 1, len(U)))).ok
    dent = lambda U, j: -0.024 * np.exp(-((U / TAU - 2.4) / 0.35) ** 2)
    assert not threadread.read(*_round_crested(dent)).ok
    drifts = lambda U, j: 0.012 * np.sin(1.5 * U + 0.35 * U ** 2)        # (no one pitch: quicker and quicker)
    assert not threadread.read(*_round_crested(drifts)).ok
