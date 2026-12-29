# New file 2026-12-28. Part of Mesh-Mix-S2C (stl2curves-mmm), AGPL-3.0.
"""mmm/ownchord.py: how wide a mesh's own chords are, and whether a flat piece may be one of them. Every mesh here is made and its step known. Each fault is
shown with the old proof beside it: every corner of the flat lies on the round, so a test of corners takes it."""
import math

import numpy as np
import pytest

from mmm import ownchord as oc
from mmm.ownchord import NO, NOT_KNOWN, YES

O, Z, E = np.zeros(3), np.array([0.0, 0.0, 1.0]), 1e-5


def arc(r, deg):
    t = np.radians(deg)
    return np.c_[r * np.cos(t), r * np.sin(t)]


def ring(r, n, at=0.0):
    return arc(r, at + 360 * np.arange(n) / n)


def walls(p, h=5.0):
    """An outline pushed up: two triangles a side."""
    a = np.c_[p, np.zeros(len(p))]
    b, u = np.roll(a, -1, axis=0), np.array([0, 0, h])
    return np.stack([a, b, b + u, a, b + u, a + u], 1).reshape(-1, 3, 3)


def shaft(r, flat, step):
    """A round with one flat of so many degrees, the rest in the fewest chords of at most step degrees. The flat is the last two triangles."""
    return walls(arc(r, np.linspace(flat / 2, 360 - flat / 2, math.ceil((360 - flat) / step - 1e-9) + 1)))


def cut(p, x):
    """The outline p with all beyond x cut off, pushed up; and which triangles are the flat."""
    out = []
    for a, b in zip(p, np.roll(p, -1, axis=0)):
        if a[0] <= x:
            out.append(a)
        if (a[0] - x) * (b[0] - x) < 0:
            out.append(a + (b - a) * (x - a[0]) / (b[0] - a[0]))
    X = walls(np.array(out))
    return X, (np.abs(X[..., 0] - x) < 1e-9).all(1)


def own(X):
    return oc.rows(X, O, Z, E)


def others(*rounds, known=True):
    """The other rounds of a part: (radius, sides) each."""
    return oc.Others([oc.speaks(own(walls(ring(r, n))), r) for r, n in rounds], one_setting=known).but()


def ask(X, near=E, axis=(O, Z), **k):
    return oc.may_be_chord(oc.turns(X, *axis, near), near, **k)


def on_round(X, r):
    """The old proof."""
    return bool((np.abs(np.hypot(X[..., 0], X[..., 1]) - r) <= E).all())


# ---- the reading

@pytest.mark.parametrize("n", [9, 12, 24, 126])
def test_a_plain_round_reads_its_step(n):
    s = own(walls(ring(4, n)))[0]
    assert s.n == n and s.r == pytest.approx(4) and s.turn == pytest.approx(2 * math.pi / n) and s.most == pytest.approx(2 * math.pi / (n - 2))
    assert s.sag == pytest.approx(4 * (1 - math.cos(math.pi / n)))


def test_a_file_without_a_round_says_nothing():
    for n in (3, 4, 6, 8):
        X = walls(ring(5, n))
        assert (ask(X, own=own(X)) == NOT_KNOWN).all() and oc.speaks(own(X), 5) is None
    assert own(np.zeros((0, 3, 3))) == [] and oc.speaks([], 5) is None
    assert ask(walls(ring(5, 24)))[0] == NOT_KNOWN and ask(walls(ring(5, 24)), others=oc.Others([], one_setting=True).but())[0] == NOT_KNOWN
    assert len(ask(np.zeros((0, 3, 3)), own=own(walls(ring(5, 24))))) == 0


# ---- one flat, asked of its own round (278, 279, 288, 289)

@pytest.mark.parametrize("wide", [1.3, 1.5, 2.2, 3.3, 5.4])       # (not a whole number of chords: see the thinned meshes)
@pytest.mark.parametrize("step", [15.0, 7.5, 2.86])
def test_a_flat_handed_in_with_its_round_neither_spoils_the_reading_nor_passes(step, wide):
    X = shaft(4, wide * step, step)
    got = ask(X, own=own(X))
    assert on_round(X, 4) and (got[-2:] == NO).all() and (got[:-2] == YES).all()


@pytest.mark.parametrize("turned", [0, 3, 10.4])
@pytest.mark.parametrize("n, deep", [(24, 0.5), (48, 0.5), (100, 0.5), (24, 0.19)])       # (the last under two chords wide)
def test_a_flat_cut_from_the_mesh_itself(n, deep, turned):
    """OpenSCAD cuts its polygon, not the circle: the flat's corners stand on two chords, inside the round."""
    X, flat = cut(ring(6, n, turned), 6 - deep)
    assert flat.sum() == 2 and (ask(X, own=own(X)) == np.where(flat, NO, YES)).all()


@pytest.mark.parametrize("r, n, deep", [(8, 12, 0.5), (12, 12, 0.5), (15, 16, 0.4), (20, 24, 0.3), (6, 12, 0.3)])
def test_a_flat_cut_from_a_coarse_round_never_gets_a_yes(r, n, deep):
    """It is no wider than a chord, but lies deeper than one."""
    for turned in np.linspace(0, 360 / n, 24, endpoint=False):
        X, flat = cut(ring(r, n, turned), r - deep)
        got = ask(X, own=own(X))
        assert flat.sum() == 2 and not (got[flat] == YES).any() and (got[~flat] == YES).all()


def test_a_piece_on_another_row_of_a_cone_is_not_taken_for_a_deep_flat():
    assert (ask(walls(ring(3, 24)), own=own(walls(ring(5, 24)))) == YES).all()
    X, flat = cut(ring(12, 12, 9), 11.5)            # (and a deep one at a cone's wide rim is one, whatever its narrow rim says)
    got = ask(X, own=own(np.r_[X, walls(ring(5, 12))]))
    assert not (got[flat] == YES).any() and (got[~flat] == YES).all()


def test_two_flats_across_a_shaft():
    p = arc(4, np.linspace(26, 154, 18))
    X = walls(np.r_[p, -p])
    flat = oc.turns(X, O, Z, E)[0] > math.radians(40)
    assert on_round(X, 4) and flat.sum() == 4 and (ask(X, own=own(X)) == np.where(flat, NO, YES)).all()


def test_a_square_drive_with_its_corners_cut_round():
    X = walls(np.concatenate([arc(4, 90 * k + np.linspace(-7, 7, 4)) for k in range(4)]))      # four arcs of 14 degrees in 3 chords, four flats of 76
    flat = oc.turns(X, O, Z, E)[0] > 1
    assert on_round(X, 4) and flat.sum() == 8 and (ask(X, own=own(X)) == np.where(flat, NO, YES)).all()
    assert oc.speaks(own(X), 4) is None         # (3 chords an arc speak for their own round only)


def test_flats_with_slanted_ends_never_get_a_yes():
    for r, n, flat in ((3, 10, 67.2), (4, 13, 52), (10, 26, 26), (12, 30, 23)):
        p = np.c_[arc(r, [flat / 2, -flat / 2]), [0, 0]]
        a, b = p
        q = np.array([[b + [0, 0, 1], a + [0, 0, 2], a + [0, 0, 9]], [b + [0, 0, 1], a + [0, 0, 9], b + [0, 0, 7]]])
        assert on_round(q, r) and not (ask(q, own=own(walls(ring(r, n, flat / 2)))) == YES).any()


def test_flats_that_look_like_the_reading_are_left_open():
    for k, wide in ((3, 30), (3, 40), (4, 20), (5, 24)):       # so many like flats side by side among chords of 5 degrees
        X = walls(arc(10, np.r_[np.arange(k) * wide, np.linspace(k * wide, 360, round((360 - k * wide) / 5) + 1)[:-1]]))
        got = ask(X, own=own(X))
        assert (got[:2 * k] == NOT_KNOWN).all() and (got[2 * k:] == YES).all()


def test_a_round_whose_one_half_is_meshed_coarsely():
    X = walls(arc(10, np.r_[np.arange(0, 180, 1.2), 180, 240, 300]))         # (ABC 00008748: 150 rows on one half of a ring, three on the other)
    got = ask(X, own=own(X))
    assert (got[-6:] == NOT_KNOWN).all() and (got[:-6] == YES).all()


def test_a_thinned_mesh_is_not_refused_its_own_chords():
    """Chords merged in twos and threes, every corner still on the round, by the engine's own simplify.py and by hand."""
    from mms2c.simplify import simplify
    n, rows, i = 200, 4, np.arange(200)
    j, p, t = (i + 1) % n, np.concatenate([np.c_[ring(10, n), np.full(n, 3.0 * k)] for k in range(rows + 1)] + [[[0, 0, 0], [0, 0, 12]]]), []
    for k in range(rows):
        t += [np.c_[k * n + i, k * n + j, (k + 1) * n + j], np.c_[k * n + i, (k + 1) * n + j, (k + 1) * n + i]]
    t = np.concatenate(t + [np.c_[j, i, np.full(n, len(p) - 2)], np.c_[rows * n + i, rows * n + j, np.full(n, len(p) - 1)]])
    X = p[simplify(p, t, 0.0148, target=1800)]
    X = X[np.ptp(X[..., 2], axis=1) > 1e-6]
    assert on_round(X, 10) and (oc.turns(X, O, Z, E)[0] > math.radians(3)).any()
    assert not (ask(X, own=own(X)) == NO).any()
    Y = walls(arc(10, 1.8 * np.r_[np.arange(0, 100), np.arange(100, 130, 3), np.arange(130, 150, 2), np.arange(150, 200)]))
    Q = walls(arc(10, 1.8 * np.r_[np.arange(0, 180), 183, 185, 187, 189, 191, 193, 195, 197]))       # (merged in twos side by side, and one in threes)
    for X in (Y, Q):
        assert not (ask(X, own=own(X)) == NO).any() and not (ask(X, own=own(X), others=others((3, 200), (5, 200))) == NO).any()
        for at in range(20):            # (two decimals: a corner stands off by up to 0.005 each way)
            c, u = math.cos(at), math.sin(at)
            X2, near = np.round(X @ np.array([[c, u, 0], [-u, c, 0], [0, 0, 1]]), 2), 4 * math.sqrt(3) * 0.005
            assert not (ask(X2, near, own=oc.rows(X2, O, Z, near)) == NO).any()


@pytest.mark.parametrize("wide", [2, 3, 5])
def test_a_flat_a_whole_number_of_chords_wide_is_left_open(wide):
    """The price of that: the same triangles as merged chords."""
    X = shaft(4, wide * 7.5, 7.5)
    got = ask(X, own=own(X))
    assert (got[-2:] == NOT_KNOWN).all() and (got[:-2] == YES).all()


@pytest.mark.parametrize("slope", [65, 70, 80])
def test_a_round_that_ends_in_a_steep_slope_is_not_refused(slope):
    """The rim there is an ellipse. Stepped by equal turns of its own direction, its chords on the flat sides turn up to 1 / cos(slope) round the axis."""
    r, n, s = 5, 126, math.radians(slope)
    q = 2 * math.pi * np.arange(n + 1) / n
    up = np.unwrap(np.arctan2(math.cos(s) * np.sin(q), np.cos(q)))
    low, X, i, j = q, [], 0, 0

    def at(t, top):
        return [r * math.cos(t), r * math.sin(t), 40 + r * math.tan(s) * math.cos(t) if top else 0.0]
    while i < n or j < n:
        if j == n or (i < n and low[i + 1] <= up[j + 1]):
            X.append([at(low[i], 0), at(low[i + 1], 0), at(up[j], 1)])
            i += 1
        else:
            X.append([at(low[i], 0), at(up[j + 1], 1), at(up[j], 1)])
            j += 1
    X = np.array(X)
    assert on_round(X, r) and np.diff(up).max() > 2 * 2 * math.pi / n
    got = ask(X, own=own(X))
    assert not (got == NO).any() and (got == YES).sum() > n


# ---- a whole run, asked of the other rounds (277, 287, and 285 and 239)

@pytest.mark.parametrize("n", [10, 12, 16, 18, 24])
def test_a_grip_of_flats_is_a_round_to_itself_and_none_to_the_others(n):
    X = walls(ring(20, n))
    assert on_round(X, 20) and (ask(X, own=own(X)) == YES).all()
    assert (ask(X, others=others((3, 48), (5, 48))) == NO).all()
    # its place in the list left out, or not: it can't witness for itself alone
    said = oc.Others([oc.speaks(own(walls(ring(r, m))), r) for r, m in ((3, 48), (20, n), (5, 48))], one_setting=True)
    assert (ask(X, others=said.but(1)) == NO).all() and (ask(X, others=said.but()) == NO).all()


def test_knobs_do_not_get_a_yes_from_each_other():
    for knobs, bores in (((8, 8.5, 9), (10, 12)), ((8, 8.5, 9), (10,)), ((8, 8.5, 9), (3, 10)), ((10, 11, 12), (3, 5)), ((10, 11, 12), (3,))):
        said = oc.Others([oc.speaks(own(walls(ring(r, n))), r) for r, n in [(r, 12) for r in knobs] + [(r, 48) for r in bores]], one_setting=True)
        for i, r in enumerate(knobs):
            assert (ask(walls(ring(r, 12)), others=said.but(i)) == NOT_KNOWN).all()
    # (rounds stepped by one sag, or by one length of chord, don't contradict each other)
    for sides in ([round(math.pi / math.acos(1 - 0.05 / r)) for r in (3, 5, 8, 20)], [round(2 * math.pi * r / 0.5) for r in (3, 5, 8, 20)]):
        assert (ask(walls(ring(3, sides[0])), others=others(*zip((5, 8, 20), sides[1:]))) != NO).all()
        assert (ask(walls(ring(3, sides[1])), others=others(*zip((5, 8, 20), sides[1:]))) != NO).all()
        assert (ask(walls(ring(5, sides[2])), others=others(*zip((5, 8, 20), sides[1:]))) == YES).all()


def test_a_grip_in_three_bands_is_one_round():
    band = [walls(ring(20, 16)) + [0, 0, 7 * k] for k in range(3)]
    said = oc.Others([oc.speaks(own(X), 20) for X in band] + [oc.speaks(own(walls(ring(r, 48))), r) for r in (3, 5)], one_setting=True)
    assert (ask(band[0], others=said.but(0)) == NOT_KNOWN).all()       # (its other bands speak for it)
    assert (ask(band[0], others=said.but(0, 1, 2)) == NO).all()
    joined = oc.Others([oc.speaks(own(np.concatenate(band)), 20)] + [oc.speaks(own(walls(ring(r, 48))), r) for r in (3, 5)], one_setting=True)
    assert (ask(np.concatenate(band), others=joined.but(0)) == NO).all()


def test_two_bodies_of_two_exports_are_asked_apart():
    fine, coarse = [(r, 63) for r in (1.5, 2, 3) * 4], [(10, 32)]
    said = oc.Others([oc.speaks(own(walls(ring(r, n))), r) for r, n in coarse], one_setting=True)
    assert (ask(walls(ring(10, 32)), others=said.but(0)) == NOT_KNOWN).all()
    assert (ask(walls(ring(10, 32)), others=others(*fine, known=False)) == NOT_KNOWN).all()
    assert (ask(walls(ring(10, 32)), others=others(*fine)) == NO).all()        # (what a statement that isn't true costs)


def test_a_bar_with_a_bevelled_top():
    q = math.radians(15)
    p = np.array([[5 + 6 * math.cos(q), -6 * math.sin(q)], [5, 0], [-5, 0], [-5 - 6 * math.cos(q), -6 * math.sin(q)]])
    c = np.array([0, (p[0] @ p[0] - p[1] @ p[1]) / (2 * (p[0, 1] - p[1, 1])), 0])
    X = walls(p, 40)[:6]
    assert np.ptp(np.linalg.norm(X[..., :2] - c[:2], axis=2)) < 1e-9      # (top and bevels: every corner on one circle)
    assert (ask(X, axis=(c, Z), others=others((3, 48), (5, 48))) == NO).all()


def test_others_say_nothing_unless_one_setting_is_known():
    for sides, holes in ((12, 100), (60, 100), (48, 64), (20, 64)):     # sides per object: OpenSCAD's $fn, Tinkercad, Blender
        X = walls(ring(25, sides))
        assert (ask(X, others=others((1.6, holes), (2.5, holes), known=False)) == NOT_KNOWN).all()
    with pytest.raises(TypeError):
        oc.Others([])


def test_witnesses_who_contradict_each_other_leave_it_open():
    said = others((4, 24), (5, 24), (3, 100), (3.5, 100))
    assert (ask(walls(ring(4, 24)), others=said) == NOT_KNOWN).all() and (ask(walls(ring(4, 100)), others=said) == NOT_KNOWN).all()
    assert (ask(walls(ring(3, 100)), others=said) == YES).all()         # (the two of 100, which nothing contradicts)
    # (a third round of 24, larger than all of them: the two of 24 have shown that 3.6 degrees isn't the only setting)
    assert (ask(walls(ring(6, 24)), others=said) == NOT_KNOWN).all()
    assert (ask(walls(ring(6, 10)), others=said) == NO).all()       # (wider than either)


def test_one_wrong_round_changes_nothing():
    good, X, Y = ((2, 48), (3, 48), (9, 48), (12, 48)), walls(ring(5, 16)), walls(ring(5, 48))
    for wrong in (7, 9, 16, 30, 200):           # (7: 51 degrees)
        for r in (1, 4, 30):
            said = others(*good, (r, wrong))
            assert (ask(X, others=said) == NO).all() and (ask(Y, others=said) == (NOT_KNOWN if wrong == 200 else YES)).all()     # (a finer one takes a "yes" back)
    assert (ask(X, others=others((3, 48))) == NOT_KNOWN).all()


def test_a_small_round_can_not_be_told_from_larger_ones():
    strip = (math.radians(103), math.radians(103), 0.254)      # ABC 00000293: a fillet meshed as one strip
    for r, n in ((3, 24), (1.25, 24), (1.6, 48)):
        assert oc.may_be_chord(strip, E, others=others((r, n), (r + 1, n)))[0] == NOT_KNOWN


@pytest.mark.parametrize("n", [18, 40, 53])         # (90, 200 and 265 degrees)
def test_short_arcs_forbid_nothing_on_a_whole_round(n):
    corners = [oc.speaks(own(walls(arc(3, np.linspace(0, 5 * n, n + 1)))[:2 * n]), 3)] * 4      # (a sag that goes with the edge's size: 5 degrees there, 7.2 all round)
    assert corners[0].n == n and corners[0].most == math.inf
    assert (ask(walls(ring(10, 50)), others=oc.Others(corners, one_setting=True).but()) == NOT_KNOWN).all()


def test_a_cone_or_ball_speaks_for_its_widest_only():
    s = oc.speaks(own(walls(ring(1, 100))), 20)         # a row near the pole of a ball of 20
    X = walls(ring(3, 48))
    assert s.size == 20 and (ask(X, others=oc.Others([s, s], one_setting=True).but()) == NOT_KNOWN).all()


# ---- pieces wider than a chord by nature

def test_staggered_rows_are_chords_though_a_triangle_spans_two():
    n, X = 24, []
    for k in range(3):
        a, b = np.c_[ring(7, n, k * 180 / n), np.full(n, 2.0 * k)], np.c_[ring(7, n, (k + 1) * 180 / n), np.full(n, 2.0 * k + 2)]
        X += [np.stack([a, np.roll(a, -1, 0), b], 1), np.stack([np.roll(a, -1, 0), np.roll(b, -1, 0), b], 1)]
    X = np.concatenate(X)
    assert (ask(X, own=own(X)) == YES).all()


@pytest.mark.parametrize("n", [9, 12, 24, 48, 100])
def test_a_true_cap_on_a_rim_is_never_refused(n):
    p = np.c_[ring(10, n), np.zeros(n)]
    caps = np.stack([p, np.roll(p, -1, 0), np.roll(p, -2, 0)], 1)
    said = own(walls(ring(10, n)))
    assert (ask(caps, others=others((10, n), (10, n))) == NO).all() and (ask(caps, own=said, wide=2) == NOT_KNOWN).all()


def test_the_step_behind_a_flat_on_a_coarse_pin_is_no_cap():
    for r in (2, 2.5):
        flat = 2 * math.degrees(math.acos(1 - 0.5 / r))
        X, step = shaft(r, flat, 30), np.c_[arc(r, [flat / 2, 0, -flat / 2]), np.zeros(3)][None]
        assert on_round(step, r) and ask(step, own=own(X), wide=2)[0] == NO


def test_the_inside_of_a_curved_face_may_be_stepped_twice_as_wide():
    X = walls(ring(5, 35))[:1]
    assert ask(X, own=own(walls(ring(5, 48))))[0] == NO and ask(X, own=own(walls(ring(5, 48))), wide=2)[0] == NOT_KNOWN


# ---- what the reading leaves out

def test_like_chords_apart_from_each_other_are_no_step():
    lugs = np.concatenate([walls(arc(5, [at, at + 20]))[:2] for at in (0, 60, 120, 240)])
    assert own(lugs) == []


def test_a_chord_written_twice_at_the_start_of_the_count_is_one():
    for n in range(9, 60):
        X = np.round(walls(ring(5, n, 1.234 * n)), 6)
        assert [s.n for s in own(np.r_[X, X[:, ::-1] + 1e-7])] == [n, n]
        X = walls(ring(5, n))                    # (its first corner at angle 0, and once more a hair to either side)
        assert [s.n for s in own(np.r_[X, walls(ring(5, n, -1e-7)), walls(ring(5, n, 1e-7))])] == [n, n]


def test_eight_sides_or_fewer_forbid_nothing():
    X = walls(arc(4, np.linspace(36, 324, 7)))              # (six chords of 48 degrees and a flat of 72)
    assert own(X)[0].most == math.inf and not (ask(X, own=own(X)) == NO).any()


def test_chords_that_widen_bit_by_bit_are_not_refused_by_their_mean():
    w = np.linspace(4, 8, 60)
    X, near = walls(arc(10, np.r_[0, np.cumsum(w)[:-1]])), 0.1
    assert len(oc.rows(X, O, Z, near)) and not (ask(X, near, own=oc.rows(X, O, Z, near)) == NO).any()


def test_a_round_of_more_chords_than_the_file_can_state_evenly():
    near = 4 * math.sqrt(3) * 0.005
    X, w = np.round(walls(ring(10, 200)), 2), oc.speaks(oc.rows(np.round(walls(ring(10, 200)), 9), O, Z, near), 10)
    assert (oc.turns(X, O, Z, near)[0] > w.most).any()           # (rounding alone lifts some over it)
    assert not (ask(X, near, others=oc.Others([w, w], one_setting=True).but()) == NO).any()
    # and a corner that rounding has set a little further in is still on that round
    flat = walls(arc(9.99, [0, 5]))[:2]
    assert (ask(flat, near, others=oc.Others([w, w], one_setting=True).but()) == NO).all()


def test_the_farthest_row_and_its_longest_stretch_speak():
    wide, narrow = own(walls(ring(5, 24))), own(walls(ring(2, 30)))
    for steps in (wide + narrow, narrow + wide):
        assert oc.speaks(steps, 5).n == 24
    X = walls(arc(5, np.r_[np.arange(0, 240, 6), np.arange(240, 360, 15)]))
    assert oc.speaks(own(X), 5).n == 40


def test_a_silent_round_brings_no_warning():
    with np.errstate(all="raise"):
        assert (ask(walls(ring(20, 16)), others=others((1, 5), (3, 48), (5, 48))) == NO).all()


def test_a_wedge_is_as_wide_as_it_spans():
    wedge = np.array([[*arc(4, [0])[0], 0], [*arc(4, [5])[0], 0], [*arc(4, [40])[0], 5]])[None]
    said = own(walls(ring(4, 48)))
    assert ask(wedge, own=said)[0] != YES                   # (its level side alone is narrower than a chord)
    sliver = np.array([[*arc(4, [0])[0], 0], [*arc(4, [0])[0], 0], [*arc(4, [12])[0], 5]])[None]
    assert ask(sliver, own=said)[0] != YES                  # (two corners in one place are no level side)


# ---- balls, cones and grooves

def stack(rs, zs, n):
    """Rows of n chords, one above the other."""
    X = []
    for k in range(len(rs) - 1):
        a, b = np.c_[ring(rs[k], n), np.full(n, zs[k])], np.c_[ring(rs[k + 1], n), np.full(n, zs[k + 1])]
        X += [np.stack([a, np.roll(a, -1, 0), np.roll(b, -1, 0)], 1), np.stack([a, np.roll(b, -1, 0), b], 1)]
    X = np.concatenate(X)
    return X[np.linalg.norm(np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]), axis=1) > 1e-9]


@pytest.mark.parametrize("n", [12, 24, 60])
def test_a_tip_or_a_pole_has_no_angle(n):
    t = np.linspace(-90, 90, 9)
    for X in (stack([6, 3, 0], [0, 3, 6], n), stack(5 * np.cos(np.radians(t)), 5 * np.sin(np.radians(t)), n)):
        assert (ask(X, own=own(X)) == YES).all()
        assert all(s.r > E for s in own(X))
    tip = np.array([[[1e-7, 0, 6], [-1e-7, 0, 6], [6, 0, 0.0]]])       # (a sliver at the tip: its two ends stand across the axis, half a turn apart)
    assert np.isnan(oc.turns(tip, O, Z, E)[2]).all()


def test_two_radii_at_one_height_are_two_rows():
    X, Y = stack([6, 6], [0, 5], 24), stack([4, 4], [0, 5], 33)         # (a groove's two walls)
    assert sorted((round(s.r, 6), s.n) for s in own(np.r_[X, Y])) == [(4, 33), (4, 33), (6, 24), (6, 24)]


def test_edges_across_the_top_of_a_ring_are_no_chords():
    """Two rows at one height, half a step apart: the edges from one to the other lie level and turn half a chord."""
    n = 24
    a, b = np.c_[ring(9, n), np.zeros(n)], np.c_[ring(11, n, 180 / n), np.zeros(n)]
    X = np.concatenate([np.stack([a, np.roll(a, -1, 0), b], 1), np.stack([np.roll(a, -1, 0), np.roll(b, -1, 0), b], 1)])
    assert sorted((round(s.r, 6), s.n) for s in own(X)) == [(9, n), (11, n)] and (ask(X, own=own(X)) == YES).all()


def test_the_length_of_the_axis_does_not_matter():
    X = shaft(4, 57, 7.5)
    for d in (2 * Z, 0.1 * Z, -Z):
        got = oc.may_be_chord(oc.turns(X, O, d, E), E, own=oc.rows(X, O, d, E))
        assert (got[-2:] == NO).all() and (got[:-2] == YES).all()


def test_the_second_largest_so_far():
    assert oc._largest(np.array([5.0, 3, 4, 1, 6]), 2).tolist() == [-math.inf, -math.inf, 3, 4, 4, 5]
    assert oc._largest(np.array([3.0, 1, 4]), 1).tolist() == [-math.inf, 3, 3, 4]


def test_a_wall_in_many_rows_is_read_in_one_go(monkeypatch):
    """The radius of a ring was worked out again for every row on it: 300,000 triangles in 7,500 rows took 13 s."""
    X, calls, median = stack([5] * 41, np.arange(41.0), 24), [], np.median
    monkeypatch.setattr(oc.np, "median", lambda v: calls.append(1) or median(v))
    assert len(own(X)) == 41 and len(calls) == 1


# ---- the same mesh, handed in otherwise

@pytest.mark.parametrize("hurt", ["missing", "twice", "inside out", "mixed", "shuffled", "corners turned"])
def test_a_damaged_file_reads_the_same(hurt):
    X = shaft(4, 57, 7.5)
    Y = {"missing": np.delete(X, 11, 0), "twice": np.r_[X, X], "inside out": X[:, ::-1], "mixed": np.r_[X[::2, ::-1], X[1::2]],
         "shuffled": X[np.random.default_rng(0).permutation(len(X))], "corners turned": np.roll(X, 1, axis=1)}[hurt]
    got = ask(X, own=own(Y))
    assert (got[-2:] == NO).all() and (got[:-2] == YES).all()


@pytest.mark.parametrize("digits", [3, 4])
def test_turned_moved_and_rounded(digits):
    R = np.linalg.qr(np.random.default_rng(2).normal(size=(3, 3)))[0]
    X, a = np.round(shaft(4, 57, 7.5) @ R.T + [30, -20, 10], digits), np.array([30, -20, 10.0])
    near = 4 * math.sqrt(3) * 0.5 * 10.0 ** -digits
    got = ask(X, near, (a, R @ Z), own=oc.rows(X, a, R @ Z, near))
    assert (got[-2:] == NO).all() and (got[:-2] == YES).all()


def test_noisy_corners_read_once_their_stray_is_handed_in():
    U, back = np.unique(np.round(shaft(10, 40, 7.5).reshape(-1, 3), 9), axis=0, return_inverse=True)
    stray = 2e-3
    X = (U + np.random.default_rng(4).uniform(-stray, stray, U.shape) / math.sqrt(3))[back.reshape(-1)].reshape(-1, 3, 3)
    assert oc.rows(X, O, Z, E) == []
    got = ask(X, 4 * stray, own=oc.rows(X, O, Z, 4 * stray))
    assert (got[-2:] == NO).all() and (got[:-2] == YES).all()


def test_the_order_of_the_rounds_does_not_matter():
    said, X = [(4, 24), (5, 30), (3, 100), (3.5, 48), (20, 16)], np.concatenate([walls(ring(r, n)) for r, n in ((4, 24), (6, 12), (30, 40), (2, 20))])
    first = ask(X, others=others(*said))
    for k in range(5):
        assert (ask(X, others=others(*np.array(said)[np.random.default_rng(k).permutation(5)])) == first).all()


def test_pieces_without_a_turn_get_no_answer():
    said = own(walls(ring(4, 24)))
    assert ask(np.array([[[0, 0, 0], [0, 0, 5.0], [4, 0, 0]]]), own=said)[0] == NOT_KNOWN                # one corner off the axis
    assert ask(np.array([[[4, 0, 0], [4, 0, 5.0], [0, 0, 2.0]]]), own=said)[0] == NOT_KNOWN              # it lies along the axis
