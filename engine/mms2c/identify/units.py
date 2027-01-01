# identify/units.py: new 2026-12-26. Read only with DESIGN_UNITS_SCREEN=1 (off by
# default): verdict.Reader asks it for the "units" reading, and nothing in the engine uses that reading yet.
"""In which unit are a mesh's numbers written (millimetres, inches, metres), and in which system was the part designed
(millimetres, inches)? A quick screen of sizes, before any feature is found.

Two answers, kept apart: an inch design is often written in millimetres. The first says what a tabled size is in the file's own
numbers, the second whose table to try first. Neither ever scales the model, and neither offers a size the mesh doesn't allow.

SIZES, never places, so where a part stands does not matter:
  gaps    distances between parallel flats: the largest triangles (at most TOP) are gathered into planes by their normal and
          offset; along each direction, each plane's distance to the largest one and to the next one
  rounds  diameters: on the border of those flats, three corners in a row with two equal chords and a small turn lie on one
          circle; its diameter counts when at least RUN such triples agree

THE SCORE. A reading is a pair (written unit, system); it turns a size v into v x f of the drawing's units. A drawn size is a
multiple of some step of the system's ladder (STEPS), or anything. How much likelier the step makes v than "anything" is the
step over the width the file can tell apart: a coarse step met exactly says much, a fine one little, and a step finer than the
file's precision nothing. The logarithms are added over the distinct sizes. A part has habits of its own (one designer works in
thousandths, another in whole millimetres), so the shares of the steps are drawn round STEPS with the weight of HABIT sizes and
summed out (a Polya urn): many sizes alike count as one habit, not as many proofs. The part's extent leans mildly.

SIZES OF THE OTHER SYSTEM. One of them raises the flag (bridged units) for the rest of the file. A size
round in both systems (6.35 is 1/4 in, and also lies on a step of 0.05 mm) is weighed, the coarse step against the fine.

The scores, the limits and how the margin was chosen are on record."""
import os
from math import lgamma

import numpy as np

SCREEN = os.environ.get("DESIGN_UNITS_SCREEN") == "1"      # (2026-12-26, off) this reading in place of the design grid's

# No constant is a length in file units: the ladders are the drawing's own steps, in millimetres and in inches.
FACTOR = {("mm", "mm"): 1.0, ("mm", "in"): 1 / 25.4, ("in", "mm"): 25.4, ("in", "in"): 1.0, ("m", "mm"): 1e3,
          ("m", "in"): 1e3 / 25.4}                         # (written, system): a size in file units to the drawing's units
MM = {"mm": 1.0, "in": 25.4, "m": 1e3}                     # millimetres in each written unit
NAMES = {"mm": "millimetres", "in": "inches", "m": "metres"}
# Each step of the drawing's ladder, and the share of designers' sizes whose coarsest step it is (counted on 61 metric and 52 inch
# parts, rounded). What is left of each to one: sizes on no step, such as sums, cosines and sizes of the other system.
STEPS = {"mm": {10: .07, 5: .06, 1: .35, .5: .06, .25: .02, .1: .09, .05: .02, .01: .01},
         "in": {1: .02, .5: .04, .25: .10, .125: .08, .1: .09, 1 / 16: .02, .05: .06, 1 / 32: .03, 1 / 64: .01, .01: .16,
                .005: .05, .001: .17}}
MARGIN = 5.0            # logarithm of the odds against the best other answer, under which a word is undecided: the weakest names
#                         let through are then right 19 times in 20 (fixed on 600 files; from 3 to 5, 10 of 62 were wrong)
SURE = 100.0            # times: how far a step must stand over what the file can tell apart, and a coarse step of the other system
#                         over a fine one of the part's own in likelihood, for a size to be called the other system's
TOP = 150_000           # triangles looked at, the largest (the bound on the time)
DIRECTIONS = 40         # directions of flats looked at, the largest area first
KEEP = 60               # sizes of a kind at most, the largest flats' (or the most triples') first
RUN = 4                 # triples that must agree on a diameter
DIGITS = 1e-5           # share of a size it is told to at best, so that no single size outweighs the rest
HABIT = 8.0             # sizes: how firmly a part is held to the common shares of the steps
EXTENT_MM = 60.0        # millimetres: the extent of a common part
SPREAD, FAR = 0.4, 12.0 # decades off EXTENT_MM that cost half a unit of the score, and the most the extent can cost
ALTITUDE = 200          # file steps: a triangle thinner than this has no normal to speak of (its error is the step over its height)
SAME_WAY = 2000         # one over the normals' rounding: flats within about 0.03 degrees are parallel
SAME_PLANE = 4          # file steps between the offsets of one plane's triangles, at most
FLAT_AREA = 2e-4        # share of the squared diagonal: a smaller plane gives no gap
GAP = 20                # file steps: a shorter gap is no size
CHORDS = 0.02           # share by which two chords of one arc may differ (and four file steps)
TURN = (1e-3, 0.8)      # sine of the turn from one chord of an arc to the next, least and most
ROUND_ERR = 0.01        # share of a diameter its error may be, at most


def _groups(rows):
    """A label for each row, equal rows alike."""
    return np.unique(rows, axis=0, return_inverse=True)[1].ravel()


def _flats(X, q):
    """The largest triangles with a normal to speak of: corners (n, 3, 3), the same corners as numbers into the distinct
    ones, their normals (either side alike), and their areas. X: corners (m, 3, 3), centred; q: the file's step."""
    n = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0])
    a2 = np.linalg.norm(n, axis=1)
    if len(X) > TOP:
        k = np.argpartition(-a2, TOP)[:TOP]
        X, n, a2 = X[k], n[k], a2[k]
    longest = np.sqrt(np.max(np.sum((X - np.roll(X, 1, axis=1)) ** 2, axis=2), axis=1)) if len(X) else a2
    k = a2 > ALTITUDE * q * longest
    X, n, a2 = X[k], n[k], a2[k]
    n = n / a2[:, None]
    if len(n):
        s = np.sign(n[np.arange(len(n)), np.argmax(np.abs(n) > 0.5, axis=1)])
        n = n * np.where(s == 0, 1.0, s)[:, None]
    V, F = np.unique(X.reshape(-1, 3) + 0.0, axis=0, return_inverse=True)       # (+0.0 turns -0 into 0)
    return X, V, F.reshape(-1, 3), n, a2 / 2


def _gaps(X, n, area, q, diagonal):
    """([(size, half width, area)], the plane of each triangle or -1)."""
    way = _groups(np.round(n * SAME_WAY).astype(np.int64))
    out, plane, planes = [], np.full(len(X), -1), 0
    for d in np.argsort(-np.bincount(way, area))[:DIRECTIONS]:
        i = np.flatnonzero(way == d)
        h = X[i, 0] @ n[i[np.argmax(area[i])]]
        o = np.argsort(h)
        g = np.empty(len(i), int)
        g[o] = np.concatenate([[0], np.cumsum(np.diff(h[o]) > SAME_PLANE * q)])
        size = np.bincount(g, area[i])
        plane[i] = planes + g
        planes += len(size)
        big = np.flatnonzero(size > FLAT_AREA * diagonal ** 2)
        if len(big) < 2:
            continue
        at, size = np.bincount(g, h * area[i])[big] / size[big], size[big]     # (the groups are numbered along the direction)
        r = np.argmax(size)
        both = [(abs(x - at[r]), s) for x, s in zip(at, size)] + list(zip(np.diff(at), np.minimum(size[1:], size[:-1])))
        out += [(float(v), 2 * q, float(s)) for v, s in both if v > GAP * q]
    return out, plane


def _rounds(V, F, plane, q):
    """[(diameter, half width, triples)] of the arcs on the flats' borders."""
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    G = np.tile(plane, 3)
    E, G = E[G >= 0], G[G >= 0].astype(np.int64)
    nv = len(V)
    key = np.minimum(E[:, 0], E[:, 1]).astype(np.int64) * nv + np.maximum(E[:, 0], E[:, 1])
    o = np.lexsort((key, G))
    key, G, E = key[o], G[o], E[o]
    same = (key[1:] == key[:-1]) & (G[1:] == G[:-1])
    border = np.ones(len(key), bool)
    border[1:] &= ~same
    border[:-1] &= ~same
    E, G = E[border], G[border]
    if len(E) < 3:
        return []
    start, end = G * nv + E[:, 0], G * nv + E[:, 1]          # (a corner on one plane: the next border edge starts where this ends)
    o = np.argsort(start)
    nxt = o[np.minimum(np.searchsorted(start[o], end), len(start) - 1)]
    k = start[nxt] == end
    A, B, C = V[E[k, 0]], V[E[k, 1]], V[E[nxt[k], 1]]
    u, v = B - A, C - B
    lu, lv = np.linalg.norm(u, axis=1), np.linalg.norm(v, axis=1)
    cross = np.linalg.norm(np.cross(u, v), axis=1)
    turn = cross / np.maximum(lu * lv, 1e-300)
    k = (np.abs(lu - lv) < CHORDS * lu + 4 * q) & (turn > TURN[0]) & (turn < TURN[1]) & (np.sum(u * v, axis=1) > 0)
    A, C, lu, lv, cross, turn = A[k], C[k], lu[k], lv[k], cross[k], turn[k]
    dia = lu * lv * np.linalg.norm(C - A, axis=1) / cross    # (the circle through three corners)
    err = dia * 4 * q / (np.minimum(lu, lv) * turn)
    k = err < ROUND_ERR * dia
    dia, err = dia[k], err[k]
    if not len(dia):
        return []
    o = np.argsort(dia)
    dia, err = dia[o], err[o]
    g = np.concatenate([[0], np.cumsum(np.diff(dia) > 2 * np.minimum(err[1:], err[:-1]))])
    out = []
    for t in np.flatnonzero(np.bincount(g) >= RUN):
        k = g == t
        w = 1 / err[k] ** 2
        out.append((float((dia[k] * w).sum() / w.sum()), float(max(2 * q, err[k].min() / 2)), float(k.sum())))
    return out


def sizes(X, q):
    """[(size, half width)] in file units, the distinct sizes in order. X: corners (n, 3, 3), centred."""
    diagonal = float(np.linalg.norm(np.ptp(X.reshape(-1, 3), axis=0)))
    X, V, F, n, area = _flats(X, q)
    if len(X) < 2:
        return []
    gaps, plane = _gaps(X, n, area, q, diagonal)
    found = sorted(gaps, key=lambda t: -t[2])[:KEEP] + sorted(_rounds(V, F, plane, q), key=lambda t: -t[2])[:KEEP]
    out = []
    for v, w, _ in sorted(found, key=lambda t: t[0]):
        if not out or v - out[-1][0] > 2 * max(w, out[-1][1]):
            out.append((v, w))
    return out


def _score(S, extent, reading):
    """One reading's score, and for each size: whether it is round, how far its step stands over what the file can tell apart,
    and the step's own likelihood (its share times its length), both as logarithms."""
    steps = sorted(STEPS[reading[1]], reverse=True)
    share = np.array([STEPS[reading[1]][s] for s in steps] + [0.0])
    share[-1] = 1 - share.sum()
    step = np.array(steps) / FACTOR[reading]
    v, w = (np.array([t[k] for t in S], float) for k in (0, 1))
    on = (np.abs(v[:, None] - np.maximum(np.round(v[:, None] / step), 1) * step) <= 1.5 * w[:, None]) & (step > 6 * w[:, None])
    is_round = on.any(axis=1)
    which = np.where(is_round, on.argmax(axis=1), len(steps))                   # (the coarsest step it lies on, or none)
    over, likely = np.zeros(len(v)), np.full(len(v), -np.inf)
    k = which[is_round]
    over[is_round] = np.log(step[k] / (3 * np.maximum(w, DIGITS * v)[is_round]))
    likely[is_round] = np.log(share[k] * step[k])
    n, a = np.bincount(which, minlength=len(share)), HABIT * share
    habit = lgamma(HABIT) - lgamma(HABIT + len(v)) + sum(lgamma(x + y) - lgamma(x) for x, y in zip(a, n))
    decades = np.log10(extent * MM[reading[0]] / EXTENT_MM)
    return float(over.sum() + habit - min(0.5 * (decades / SPREAD) ** 2, FAR)), is_round, over, likely


def judge(S, extent):
    """The answer from the sizes alone: {"written", "system"} (mm, in, m; None: undecided), each with its margin, the sizes of the
    other system in file units (none while either word is undecided) and the number of sizes read."""
    R = {r: _score(S, extent, r) for r in FACTOR}
    best = max(R, key=lambda r: R[r][0])
    written, system = best
    margin = [R[best][0] - max(R[r][0] for r in R if r[k] != best[k]) for k in (0, 1)]
    _, own, _, own_likely = R[best]
    if not own.any():                       # (the extent only leans: alone it would name millimetres for any part some 60 across)
        margin = [0.0, 0.0]
    other = []
    if min(margin) >= MARGIN:
        _, theirs, over, likely = R[(written, "in" if system == "mm" else "mm")]
        with np.errstate(invalid="ignore"):                                     # (round in neither: no difference to weigh)
            k = theirs & (over > np.log(SURE)) & (~own | (likely - own_likely > np.log(SURE)))
        other = [S[i][0] for i in np.flatnonzero(k)]
    return {"written": written if margin[0] >= MARGIN else None, "system": system if margin[1] >= MARGIN else None,
            "margin_written": round(margin[0], 1), "margin_system": round(margin[1], 1), "other_sizes": other, "sizes": len(S)}


def read(tris, step):
    """judge()'s answer for a mesh. tris: its triangles (n, 3, 3) as written; step: the width the file's numbers are told to, in
    file units. None where there is nothing to read."""
    X = np.asarray(tris, float)
    if not len(X):
        return None
    lo, hi = X.min(axis=(0, 1)), X.max(axis=(0, 1))
    extent = float((hi - lo).max())
    if not extent > 0 or not step > 0:
        return None
    return judge(sizes(X - (lo + hi) / 2, step), extent)


def joined(answers):
    """One answer for a file from its objects' (a 3MF's). Each word is taken by itself: the one all objects that name it agree on,
    None where they differ or none names it. A size of the other system in one object flags the file, as it does within a mesh."""
    out = {}
    for k in ("written", "system"):
        named = {a[k] for a in answers if a[k] is not None}
        out[k] = named.pop() if len(named) == 1 else None
        out["margin_" + k] = min([a["margin_" + k] for a in answers if a[k] is not None], default=0.0) if out[k] else 0.0
    out["other_sizes"] = [v for a in answers for v in a["other_sizes"]] if out["written"] and out["system"] else []
    out["sizes"] = sum(a["sizes"] for a in answers)
    return out


def words(a):
    """The reading's value in words, or None where both answers are undecided."""
    if a["written"] is None and a["system"] is None:
        return None
    return (f"written in {NAMES[a['written']]}" if a["written"] else "written unit undecided") + ", " + \
        (f"designed in {NAMES[a['system']]}" if a["system"] else "system undecided") + (", bridged" if a["other_sizes"] else "")
