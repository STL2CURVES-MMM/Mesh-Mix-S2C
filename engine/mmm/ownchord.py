# New file 2026-12-28.
# Part of Mesh-Mix-S2C (stl2curves-mmm), AGPL-3.0. Nothing calls it yet, so it changes no result and has no switch; each caller brings its own.
"""How wide this mesh's own chords are, and whether a flat piece may be one of them.

The corners of a designer's flat often lie on a round: a D-shaft's flat, a bevel, a hexagon's side. So "its corners lie on the surface"
proves nothing. What does tell is the mesh: a program steps its rounds by a setting (so many degrees a chord, so much sag, both, so many
sides), so the chords of a true round are alike, and a designer's flat among them turns further.

**The reading** (``rows``). On a round the corners stand in level rows, circles round its axis, and the edges along a row are its chords. A
stretch of side-by-side chords with one turn is the mesher at work; a designed flat among them has another turn, breaks the stretch and is
not in it. So a flat can't spoil the reading, though the caller hands it in with the round. n chords over an angle A say two things:

- the setting lets a chord turn A / n: it did (``turn``);
- it lets none turn over A / (n - 2), or fewer would have been laid (``most``). The least number that will do gives A / (n - 1); one chord more
  is left for a mesher that rounds the number the other way (OpenCascade, r 50 at 0.1 mm: 71 chords all round, 64 for 330 degrees, not 65).

**The question** (``may_be_chord``) is asked of the round's own other chords first (``own``), then of the part's other rounds (``others``). Of
those one thing is known, whichever of the settings it was: a chord turns no further on a larger round than on a smaller one. So a round lets
smaller ones turn as far as it does, and larger ones no further than its ``most``. How much further a small one turns can't be told from it.

**Not known is an answer,** and the caller then keeps the rule it has. It is the answer wherever a witness is in doubt:

- *What is in doubt is no witness.* Whether one flat belongs to a round is asked of that round's own chords. Whether a whole run of strips is a
  round is asked of the others only: a grip of 16 flats is a perfect round to itself (a 12-sided bar and a 12-chord cylinder
  are the same triangles). At the last check the surface is what is in doubt, so there its own chords may say "no", but their "yes" is worth
  nothing.
- *Others speak only for one setting.* OpenSCAD, Tinkercad and Blender give each object its own number of sides; Fusion holds a sag for each body, and
  a plate may hold bodies of several exports. So hand in the rounds of one body, and state one setting (``one_setting``) only where every arc of the
  file fits it. That identify/exporter.py names a program isn't enough: it lets a tenth of the arcs off (its settings' "arcs": "24 of 26" is two settings).
- *One other round is not enough:* a surface found wrongly turns as it likes. Two have to say so.
- Witnesses that contradict each other leave everything between them open. Drawn grips witness for each other: three knobs of 12 flats say "yes" to the
  smallest. A "yes" is void where another round is stepped too fine for the setting it takes.
- *A thinned mesh* has chords merged in twos and threes, with every corner still on the round. Such a chord turns a whole number of the fine ones, so
  that is never refused where the round's own chords are asked. A thinned file holds no one setting for the others to speak of. (A flat of just such a width is the same triangles.)
- *A side that isn't level* refuses nothing: along the rim a steep cut leaves, a true chord turns up to 1 / cos(slope) further round the axis.

The other rounds have to be read from the mesh before any surface is claimed. Read from those found so far, the answer would hang on the order
of the seeds and on the number of worker processes.

No length is fixed here. ``near`` is the caller's: four times how far a corner may stand off its place (a chord has two ends, and two chords are
compared). That is the file's E, four times precision.floor(), or more where the caller has accepted corners further off.
"""
import math
from typing import NamedTuple

import numpy as np

YES, NO, NOT_KNOWN = 1, -1, 0       # (compare with these: a NO taken for a truth value is true)
EVEN = 3                # chords side by side with one turn: the fewest that show a mesher's step (two alike are any symmetric corner's)
ENOUGH = 6              # chords: the fewest that speak for other rounds. Programs have a least number whatever the setting, 3 for an OpenCascade arc
#                         (measured) and 5 for an OpenSCAD circle: so few say nothing of the setting
ROUNDS = 2              # other rounds that have to say the same
WHOLE = 1.5 * math.pi   # radians: a round seen over less forbids nothing elsewhere. A sag that goes with an edge's size (OpenCascade's "relative") steps a short
#                         arc finer; from three quarters of a turn on an arc is as wide as its circle, however it lies
WIDEST = 2 * math.pi / 8.5      # radians: over this a round would have eight sides or fewer, and those are drawn (casesag.ROUND's line)


class Step(NamedTuple):
    """What some chords say. turn: radians, what they turn, on a round of radius r; most: radians, what none may turn on a round of radius size or
    larger (inf: they don't say); n: how many chords say it."""
    turn: float
    most: float
    n: int
    r: float
    size: float

    @property
    def sag(self):
        """How far the middle of such a chord stands off its round."""
        return self.r * (1 - math.cos(self.turn / 2))


def _sides(T, a, d, near, cut=False):
    """The three sides of each triangle: turn round the axis (point a, direction d; -1 with an end on it), distance from it, whether level, height,
    and the angles of the two ends. cut: also where an end stands inside the round by no more than the side's own sag. Where a program cuts its mesh and
    not the design (OpenSCAD), a flat's corners lie on the chords it met, and one stands further in than the other."""
    d = np.asarray(d, float)
    d = d / np.linalg.norm(d)
    u = np.cross(d, np.eye(3)[int(np.argmin(np.abs(d)))])
    u /= np.linalg.norm(u)
    Q = np.asarray(T, float).reshape(-1, 3, 3) - np.asarray(a, float)
    x, y = Q @ u, Q @ np.cross(d, u)
    h, rho, t = Q @ d, np.hypot(x, y), np.arctan2(y, x)
    i, j = [0, 1, 2], [1, 2, 0]
    off = np.minimum(rho[:, i], rho[:, j]) > near        # (a cone's tip and a ball's pole have no angle)
    turn = np.where(off, np.abs(np.angle(np.exp(1j * (t[:, i] - t[:, j])))), -1.0)
    r = (rho[:, i] + rho[:, j]) / 2
    in_ = near + (r * (1 - np.cos(turn / 2)) if cut else 0)
    level = (np.abs(h[:, i] - h[:, j]) <= near) & (np.abs(rho[:, i] - rho[:, j]) <= in_) & (turn * r > near)
    return turn, r, level, (h[:, i] + h[:, j]) / 2, t[:, i], t[:, j]


def turns(T, a, d, near):
    """How wide each triangle is on a round: (least, widest, r), arrays, for may_be_chord. T: (n, 3, 3) corners; a, d: a point on the axis and its
    direction. A triangle of a true round has a side along a row, and that is its chord; its tip stands in the next row, and rows are often
    staggered, so over all it spans up to two chords (OpenCascade's: 1.96). One without a level side turns no more than it spans, and how much
    less isn't known (least 0: it gets no "no"). One that spans nothing says nothing (nan). A flat of several triangles: ask them all."""
    turn, r, level, *_ = _sides(T, a, d, near, cut=True)
    k, has, span = np.arange(len(turn)), level.any(1), turn.max(1)
    best = np.where(has, np.where(level, turn, -1.0).argmax(1), turn.argmax(1))
    r = r[k, best]
    span, r = np.where(span * r > near, [span, r], np.nan)
    return np.where(has, turn[k, best], 0.0), np.where(has, np.maximum(turn[k, best], span / 2), span), r


def steps_of(ends, r, near):
    """The Steps of one row of chords, one for each stretch of at least EVEN alike and side by side. ends: (n, 2) angles in radians, each chord's
    two ends, in any order and written as often as you like; r: the circle's radius."""
    e = np.asarray(ends, float).reshape(-1, 2)
    slack = near / r
    w = np.angle(np.exp(1j * (e[:, 1] - e[:, 0])))
    lo, w = np.where(w > 0, e[:, 0], e[:, 1]), np.abs(w)
    lo, w = lo[w > slack], w[w > slack]
    if len(lo) < EVEN:
        return []
    # (counted from the middle of a chord, so that none begins where the count does; one written twice, by two triangles, is one)
    first = int(np.argmin(np.mod(lo, 2 * math.pi)))
    lo = np.mod(lo - lo[first] - w[first] / 2, 2 * math.pi)
    o = np.lexsort((w, lo))
    lo, w = lo[o], w[o]
    new = np.r_[True, (np.diff(lo) > slack) | (np.abs(np.diff(w)) > slack)]
    lo, w = lo[new], w[new]
    gap = np.angle(np.exp(1j * (np.roll(lo, -1) - lo - w)))
    joined = (np.abs(gap) <= slack) & (np.abs(np.roll(w, -1) - w) <= slack)     # (chord i goes on into chord i + 1)
    at = (int(np.argmin(joined)) + 1 + np.arange(len(lo))) % len(lo)            # (from behind a break, where there is one)
    out = []
    for run in np.split(at, np.nonzero(~joined[at][:-1])[0] + 1):
        m, whole = len(run), float(w[run].sum())
        if m >= EVEN:
            # (eight sides or fewer may be drawn or meshed: they forbid nothing, and bounds doesn't take their word for a "yes")
            most = max(whole / (m - 2), float(w[run].max())) if whole / m <= WIDEST else math.inf
            out.append(Step(whole / m, most, m, float(r), float(r)))
    return out


def rows(T, a, d, near):
    """One round's Steps from its triangles, for questions about a piece of that same round (own); [] where no row shows any. T: (n, 3, 3) corners;
    a, d: a point on the axis and its direction. A ball or a ring is sure only on three rows or more, which the caller has to know: any
    two rows lie on one. Rounds of two bodies are handed in one by one: they may be cut differently."""
    _, r, level, z, t0, t1 = _sides(T, a, d, near)
    r, z, ends = r[level], z[level], np.c_[t0[level], t1[level]]
    if not len(r):
        return []

    def parts(v, of):
        o = of[np.argsort(v[of], kind="stable")]
        return np.split(o, np.nonzero(np.diff(v[o]) > near)[0] + 1)
    # (by distance from the axis, then by height: a cylinder has all its rows at one distance)
    return [s for ring in parts(r, np.arange(len(r)))[::-1] for mid in [float(np.median(r[ring]))] for q in parts(z, ring) for s in steps_of(ends[q], mid, near)]


def speaks(steps, radius):
    """What one round says to the part's others: a Step, or None. steps: its rows; radius: its largest, whether the mesh reaches it or not (a cone's
    wide rim, a ball's radius, a ring's outermost), for the mesher sized its chords by that. The longest stretch on its farthest row speaks."""
    far = max((s.r for s in steps), default=0.0)
    s = max((s for s in steps if s.r == far), key=lambda s: (s.n, s.turn), default=None)
    if s is None or s.n < ENOUGH or s.turn > WIDEST:
        return None
    return s._replace(most=s.most if s.n * s.turn >= WHOLE else math.inf, size=max(float(radius), far))


class Others:
    """What the part's rounds say of each other. said: what speaks gave for each, None among them. Each round once: its two rims, the two halves
    of a hole, or the bands a groove leaves of it (one axis, one radius) are one witness, or a grip's bands speak for each other. one_setting: whether the
    caller knows that one setting stepped them all, as the module's text asks. If not, they say nothing."""

    def __init__(self, said, *, one_setting):
        self._said = np.array([s if s is not None and one_setting else (0.0, math.inf, 0, 0.0, 0.0) for s in said], float).reshape(-1, 5)

    def but(self, *doubted):
        """All of them but the rounds in doubt (their places in said), for may_be_chord."""
        return np.delete(self._said, list(doubted), 0)


def _largest(v, enough):
    """Of the first k of v, for k from 0 to len(v): the largest (enough 1) or the second largest (enough 2); -inf where there are fewer."""
    v = np.r_[-np.inf, v]
    if enough == 2:
        v[1:] = np.minimum(v[1:], np.maximum.accumulate(v)[:-1])
    return np.maximum.accumulate(v)


def bounds(steps, r, near, enough=1):
    """(least, most), radians, arrays: up to the first a chord may turn on a round of radius r, over the second none does. enough: how many of the
    steps have to say a thing, 1 or 2. Where they contradict each other, everything between them stays open."""
    S = np.array(steps, float).reshape(-1, 5)
    # (a corner that a cut has laid on a chord stands inside the round by that chord's sag, and is still a corner on this round)
    S[:, 4] *= np.cos(S[:, 0] / 2)
    may, forbid = S[np.argsort(-S[:, 3], kind="stable")], S[np.argsort(S[:, 4], kind="stable")]

    def from_(R):               # (how many of the steps lie on a round as large as R or larger)
        return np.searchsorted(-may[:, 3], near - R, "right")
    turn, most = may[:, 0], forbid[:, 1]
    # (what others' chords go past is forbidden nowhere: it was another setting)
    held = np.where(_largest(turn, enough)[from_(forbid[:, 4])] > most, math.inf, most)
    here = np.searchsorted(forbid[:, 4], r + near, "right")
    lets = turn <= WIDEST
    if enough > 1:
        # (whatever is held, a chord is no wider on a smaller round and no shorter on a larger one: one round that breaks this, and it was stepped otherwise.
        # One is enough, since it only takes a "yes" back. A round that says nothing has no size, and forbids nothing)
        smaller, length = np.searchsorted(forbid[:, 4], may[:, 3] + near, "right"), most * np.maximum(forbid[:, 4], np.finfo(float).tiny)
        lets &= (turn <= -_largest(-most, 1)[smaller]) & (turn * may[:, 3] <= -_largest(-length[::-1], 1)[len(S) - smaller])
    least = np.maximum(_largest(np.where(lets, turn, 0.0), enough)[from_(r)], 0.0)
    return np.minimum(least, -_largest(-most, enough)[here]), -_largest(-held, enough)[here]


def may_be_chord(piece, near, own=(), others=(), wide=1):
    """Whether flat pieces on a round may be chords of this mesh: an array of YES, NO and NOT_KNOWN. piece: (least, widest, r) as turns gives them, or
    (turn, turn, r) where the caller knows the turn itself (a crease between two facets, two rows along a ball's profile); own: rows of the same
    round; others: Others(...).but(the round in doubt). The first that knows answers. wide: how many of the rims' chords a true piece may
    span: 2 for a cap on one rim, which cuts across two, and for a cone, ball, ring or freeform surface with rows between its rims, whose inside
    OpenCascade steps twice as wide. It only takes a "no" back, and never makes a "yes"."""
    least, widest, r = np.broadcast_arrays(*(np.atleast_1d(np.asarray(x, float)) for x in piece))
    out, merged = np.full(len(r), NOT_KNOWN, np.int8), np.zeros(len(r), bool)
    for steps, enough in ((own, 1), (others, ROUNDS)):
        if len(steps) and len(r):
            up_to, over = bounds(steps, r, near, enough)
            slack, open_ = near / r, out == NOT_KNOWN
            yes, no = widest <= up_to + slack, least > wide * over + slack
            if enough == 1:
                # (a flat cut from a coarse round is no wider than its chords, but lies deeper: its ends stand on them, its middle further in than theirs.
                # A piece whose ends stand further in too is on another row, of a cone or a ball)
                R = np.sort([s.r for s in steps])
                rim = R[np.minimum(np.searchsorted(R, r - near), len(R) - 1)]
                deepest = rim * np.cos(up_to / 2) - near
                yes &= (r * np.cos(widest / 2) >= deepest) | (r < deepest)
                fine = min(steps, key=lambda s: s.turn)
                k = np.round(least / fine.turn)
                merged = np.abs(least - k * fine.turn) <= slack / 2 * (1 + k / fine.n)     # (two ends off, and k steps known to two ends in n)
            out[open_ & yes] = YES
            out[open_ & no & ~merged] = NO
    return out
