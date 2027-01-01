# roundings.py: new 2026-12-28 (290 and 299). Asked by precision.shown_rounding, which changes nothing by itself;
# mmm/gridstep.py and mmm/exactflats.py (DESIGN_EXACT_FLATS=1, standing on) take a print's step from it. Nothing else asks it.
"""What a rounding leaves on a mesh's surfaces: whether short numbers were rounded by a program or drawn so.

The numbers can't say; the surfaces can. A program works a round's corners out on a circle and a flat's in a plane, and writing the numbers
short moves each corner off by up to half a step a coordinate. A shape that is short by design (an octagon on whole sizes, a chamfered box)
lies on its circles and planes exactly. How far the corners stand off is laid beside how far this very rounding would have put them, which can
be worked out (``stand``):

- Every written number is moved by itself, evenly between half a step down and half a step up, and moves all the corners that carry it.
  The surface is fitted again, and what is left is a known sum of squares of those moves. So an upright wall comes out at nothing, whose
  corners share x and y in pairs, and so do four corners of a square.
- A number whose last two places are zeros, a radius of 10 say, is taken for the design's own: it isn't expected to have moved.
- Round a middle that stands on the print itself, or half a step off, 12 + a and 12 - a are rounded alike, and so are x and y at one
  distance from it: one move.
- Along an open arc the fit also takes up the twofold waves, which is all that a parabola or another smooth curve leaves beside a circle.
  Its middle isn't known to a step, so it is taken for a round one: the moves are counted low rather than high.
- What is seen over what is expected is about 1 for a rounding (SHOWN) and 0 for a drawn shape. It counts on FREE independent moves (the
  trace of the moves' covariance squared over the sum of its squares), and not on one surface alone among several.
- It also takes a body of STEPS_MIN steps across: on fewer a round may have been typed or snapped to a grid corner by corner, and there the
  design is the polygon.

A surface shows the rounding or says nothing. That its corners lie on it is no proof of the contrary: the four corners of a leaning
rectangle do so after a rounding two times in three, for each of the three coordinates.

A print is written ("f", d), d decimals; ("e", d), d decimals before an exponent, d + 1 digits; or ("s", s), any one step s.

Two forms before this one: short numbers on even arcs (a critic made 29 files that broke it: that a circle's corners can't all be short is
true only for round places, square to the axes), and the farthest corner's distance with limits picked by hand (it needed eight of them).
Both, with what each missed, and why the reading of a text by its own characters did not stay, is on record."""
import math

import numpy as np

STEP_MOST = 61.0        # degrees: the longest step of an arc asked here: a hexagon's 60, and one more for its rounding. A square's 90 is no round
EVEN = 5.7              # half steps of the print: how far two chords of an even arc may differ. 4 x sqrt 2: each end moves by up to sqrt 2 half steps in the plane
ROUND = 4.0             # half steps: how far a corner may stand off the arc's circle as first fitted: sqrt 3, and as much again for the fit
STEP_KNOWN = 0.1        # share of an arc's step the rounding may blur (exporter.describe_chain's eps). PICKED: true rounds stand at 0.002 and less, small ones
#                         printed coarsely up to 0.2
JOINED = 2.5            # half steps: two triangles are one flat when each lies this near the larger one's plane (sqrt 3 for the corner, the rest for the plane's own)
GAP, GENTLE, GAP_SHARE = 10.0, 30.0, 0.25      # flats speak only where they are plainly flats: at most a quarter as many neighbours stand JOINED to GAP half steps off, bent
#                         by under GENTLE degrees, as stand nearer. (The corner of a small chamfer stands as near and is bent by 35 and more)
NEARLY = 0.05          # half steps: nearer to a plane than this is in it
MOST_OFF = 2.0          # half steps: a surface with a corner farther off after the fit is none that this rounding explains (it moves a corner by sqrt 3 at most)
SHOWN = (0.07, 3.0)     # what is seen over what is expected. PICKED in a gap: all 546 files rounded on purpose that have a surface that can say show it, closed rounds at 0.2
#                         to 2.1; of 2,892 smooth curves on round numbers none stands over 0.012, of 470 flat parts drawn on round sizes none over 0, the worst drawn polygon
#                         at 0.042; and the number format's own noise, COARSER times finer than the print, leaves 0.0625 at most
FREE = {"closed": 0.9, "open": 0.9, "flats": 2.5}       # independent moves this must rest on. One is enough on a round of five figures: nothing drawn stands off its circle there. 16
#                         sides about a round middle give 1.9, a hexagon 1. A flat may be off by its design, so it takes about three
SHORT = 100             # steps: a number standing on so many times the print's step was the design's own (by a rounding 1 time in 100)
COARSER = 4.0           # a number tells where the print's step is so many times the finest it could have been written on
SLIGHT = 0.05           # of the largest push a rounding gives a corner of the surface: numbers under it needn't tell. (A print of digits steps finer on a small number than a
#                         32-bit number does: 0.0499 on a post's circle had silenced the whole post)
STEPS_MIN = 10000       # steps of the print across the body, at least: a print of five figures (precision.FEW_DIGITS). Sizes that people type or snap to have four at most, 12.5 or
#                         the 1,600 of a bench in whole millimetres, and an arch typed at its stations stands off its circle as a rounded one does
FAN = 60                # neighbours: a corner of more, a cone's tip or a cap's fan, starts no arc and an arc ends there (a cost bound: the pairs of neighbours grow as
#                         the square, 1.25 billion at a tip of 50,000). A round's own corners have a handful
MOST = 100000           # triangles: no surfaces are looked for in a larger mesh (a cost bound; few numbers in so many triangles: none met)
PIECES_MOST = 300       # rounds, arcs or flats asked, the flats of most triangles first; corners of one of them; different moves of one kind (cost bounds: a ring of 20,000
CORNERS_MOST = 400      #                         sides alone would lay 20,000 corners beside 40,000 numbers. Three moves say it already)
MOVES_MOST = 1500



def decade(a):
    """The power of ten of each size a > 0."""
    e = np.floor(np.log10(a)).astype(int)
    # (a logarithm rounded down at 1000 would say 2: asked again by the power itself)
    return e + (a >= 10.0 ** (e + 1.0)).astype(int) - (a < 10.0 ** e.astype(float)).astype(int)


def step(form, a):
    """The step of this print at each size a > 0."""
    if form[0] == "e":
        return 10.0 ** (decade(a) - form[1]).astype(float)
    return np.full(len(a), float(form[1]) if form[0] == "s" else 10.0 ** -form[1])


# ---------------------------------------------------------------- the surfaces
def _arcs(V, F, step_at):
    """The arcs that are even and round to within half the print's step, each asked at the step of its own largest number: [(its corners, closed,
    middle, axis, radius)]."""
    from mms2c.identify import exporter as X, grid as G
    n = len(V)
    D, start, key, opp = X.edge_table(F, n)
    D = D[np.diff(start)[D[:, 0]] <= FAN]
    start = np.searchsorted(D[:, 0], np.arange(n + 1))
    u = 0.5 * float(step_at(np.array([np.abs(V).max()]))[0])
    # (no limit of time, which would make the answer hang on the machine's load: MOST bounds it)
    chains, _ = G.find_chains_budget(V, D, start, u, math.inf)
    out = []
    for chain, closed in chains:
        top = float(np.abs(V[chain]).max())
        if len(chain) < X.MIN_ARC_SEGMENTS or top == 0.0:
            continue
        h = 0.5 * float(step_at(np.array([top]))[0])
        d = X.describe_chain(chain, closed, V, h, key, opp, n)
        if d is None or d["kind"] != "arc" or d["segments"] < X.MIN_ARC_SEGMENTS or d["step_mean"] > math.radians(STEP_MOST):
            continue
        chord = 2.0 * d["R"] * math.sin(d["step_mean"] / 2.0)
        if d["fit"] <= ROUND and d["spread"] * chord <= EVEN * h and d["eps"] <= STEP_KNOWN:
            out.append((np.array(chain), closed, np.array(d["centre"]), np.array(d["normal"]), d["R"]))
    return out


def _neighbours(V, F, step_at):
    """Every edge of two triangles: (how far the farther corner of the smaller one stands off the larger one's plane, in half steps, infinite where they
    bend by more than 60 degrees; the one triangle; the other; which edges have two that both lean in all three directions; which of those are almost
    flat: off by more than NEARLY and at most GAP half steps, and bent by under GENTLE degrees); and which triangles lean."""
    T = V[F]
    h = 0.5 * step_at(np.abs(T).max(axis=(1, 2)))
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    size = np.linalg.norm(n, axis=1)
    n = n / np.maximum(size, 1e-300)[:, None]
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
    owner, far = np.tile(np.arange(len(F)), 3), np.concatenate([F[:, 2], F[:, 0], F[:, 1]])
    key = e[:, 0] * (len(V) + 1) + e[:, 1]
    order = np.argsort(key, kind="stable")
    _, first, count = np.unique(key[order], return_index=True, return_counts=True)
    first = first[count == 2]
    i, j = order[first], order[first + 1]
    a, b = owner[i], owner[j]
    larger = size[a] >= size[b]
    big, corner = np.where(larger, a, b), np.where(larger, far[j], far[i])
    off = np.abs(np.einsum("ij,ij->i", V[corner] - V[F[big, 0]], n[big])) / np.maximum(h[a], h[b])
    bend = np.einsum("ij,ij->i", n[a], n[b])
    off[bend <= 0.5] = math.inf
    leans = (np.ptp(T, axis=1) > 0).all(axis=1)
    both = leans[a] & leans[b]
    return off, a, b, both, both & (off > NEARLY) & (off <= GAP) & (bend > math.cos(math.radians(GENTLE))), leans


def _flats(V, F, step_at):
    """The flats that lean in all three directions, each the numbers of its corners (four or more), the ones of most triangles first; none where the
    mesh has too many neighbours that are almost flat, a finely cut curve or a hand-drawn figure on a grid."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    off, a, b, both, almost, leans = _neighbours(V, F, step_at)
    if (almost & (off > JOINED)).sum() > GAP_SHARE * (both & (off <= JOINED)).sum():
        return []
    ok = off <= JOINED
    lab = connected_components(coo_matrix((np.ones(int(ok.sum())), (a[ok], b[ok])), shape=(len(F), len(F))), directed=False)[1]
    count = np.bincount(lab)
    start = np.r_[0, np.cumsum(count)]
    order = np.argsort(lab, kind="stable")
    count[np.unique(lab[~leans])] = 0
    out = []
    for g in np.argsort(-count, kind="stable"):
        if count[g] < 2 or len(out) >= PIECES_MOST:
            break
        c = np.unique(F[order[start[g]:start[g + 1]]])
        if len(c) >= 4:
            out.append(c)
    return out


def _some(c):
    """At most CORNERS_MOST of these corners, evenly picked."""
    return c if len(c) <= CORNERS_MOST else c[np.linspace(0, len(c) - 1, CORNERS_MOST).astype(int)]


def stand(V, F, step_at, finest_at):
    """How far the corners stand off their surfaces over how far rounding every number to the print of the step step_at(size) would have put them (see above):
    {"closed" rounds, "open" arcs, "flats": (that ratio, the independent moves it rests on, the ratio without the one surface that shows the most)}, a kind
    left out where no surface of it can say."""
    seen, moves, asked = {}, {}, {}

    def add(kind, c, w, taken, d, middle=None):
        """c: corners; w: how far a move along each axis puts each of them off the surface; taken: what the fit takes up; d: how far off they stand;
        middle: a round's"""
        asked[kind] = asked.get(kind, 0) + 1
        if asked[kind] > PIECES_MOST:
            return
        P = V[c]
        number, sign, half = np.abs(P), np.sign(P), np.zeros(P.shape)
        written = number > 0
        half[written] = 0.5 * step_at(number[written])
        places = np.zeros(P.shape)
        places[written] = np.round(number[written] / (2.0 * half[written]))
        for k in range(3) if middle is not None else ():
            g = 2.0 * half[:, k].max()
            m = round(2 * middle[k] / g) * g / 2 if g else 0.0
            if g and (half[written[:, k], k] == 0.5 * g).all() and (kind == "open" or abs(middle[k] - m) <= 0.05 * g):
                # (one move for every corner at this distance from such a middle, named by minus the distance, which no written number is. Half
                # a step will do for a middle: what is rounded up on one side is rounded down on the other)
                o = np.round(2 * (P[:, k] - m) / g) / 2
                number[:, k], sign[:, k], half[:, k], places[:, k] = -(np.abs(o) + 0.25) * g, np.sign(o), 0.5 * g, np.abs(o)
        half[places % SHORT == 0] = 0.0
        push = np.abs(w * sign) * half
        h = push.max()
        x = np.abs(P[(push > SLIGHT * h) & written])
        if not h or not (step_at(x) >= COARSER * finest_at(x) * (1 - 1e-9)).all():
            return
        q, size, _ = np.linalg.svd(taken, full_matrices=False)
        q = q[:, size > 1e-7 * size[0]]
        r = (d - q @ (q.T @ d)) / h
        if np.abs(r).max() > MOST_OFF:
            return
        names, i = np.unique(number.ravel(), return_inverse=True)
        M = np.zeros((len(c), len(names)))
        np.add.at(M, (np.repeat(np.arange(len(c)), 3), i.ravel()), (w * sign * half / h).ravel())
        M -= q @ (q.T @ M)
        # (covariance laid out by the numbers, not the corners: surfaces that carry the same numbers were moved together and count once)
        if kind not in moves:
            moves[kind] = {}, np.zeros((MOVES_MOST, MOVES_MOST))
        at, C = moves[kind]
        moved = np.flatnonzero((M ** 2).sum(axis=0) > 1e-12)
        if len(at) + sum(x not in at for x in names[moved].tolist()) > MOVES_MOST:
            return
        j = np.array([at.setdefault(x, len(at)) for x in names[moved].tolist()], dtype=np.int64)
        C[np.ix_(j, j)] += M[:, moved].T @ M[:, moved]
        seen.setdefault(kind, []).append((float(r @ r), float((M ** 2).sum())))

    for c, closed, middle, axis, R in _arcs(V, F, step_at):
        c = _some(c)
        x = V[c] - middle
        x -= np.outer(x @ axis, axis)
        l = np.linalg.norm(x, axis=1)
        w = x / l[:, None]
        cs = w @ np.linalg.svd(axis[None])[2][1:].T             # (the cosine and sine of each corner's place on the circle: a moved middle)
        taken = np.c_[np.ones(len(c)), cs]
        add("closed" if closed else "open", c, w, taken if closed else np.c_[taken, cs[:, 0] ** 2 - cs[:, 1] ** 2, cs[:, 0] * cs[:, 1]], l - R, middle)
    for c in _flats(V, F, step_at):
        c = _some(c)
        x = V[c] - V[c].mean(axis=0)
        A = np.linalg.svd(x, full_matrices=False)[2]
        add("flats", c, np.tile(A[2], (len(c), 1)), np.c_[np.ones(len(c)), x @ A[:2].T], x @ A[2])
    out = {}
    for kind, (at, C) in moves.items():
        t = float(np.trace(C))
        if t > 1e-9:
            S = np.array(seen[kind])
            share = lambda S: 3.0 * float(S[:, 0].sum() / S[:, 1].sum())        # (an even move between -1 and 1 has the variance 1/3)
            rest = np.delete(S, int(np.argmax(S[:, 0])), axis=0)
            out[kind] = share(S), t * t / float((C ** 2).sum()), share(rest) if len(rest) > 1 and rest[:, 1].sum() > 1e-9 else share(S)
    return out


def shown(corners, tris, form, finest_at):
    """Whether this mesh's surfaces show that its numbers, all of them on this print, were rounded to it (see above). corners (k, 3); tris: rows of corners, joined
    here where they are equal; finest_at(size): the step they could have been written on, a 32-bit number's spacing."""
    step_at = lambda a: step(form, a)
    V, i = np.unique(np.asarray(corners, dtype=np.float64), axis=0, return_inverse=True)
    F = i.ravel()[np.asarray(tris, dtype=np.int64)]
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])]
    a = np.unique(np.abs(V))
    a = a[a > 0]
    # (a plain 32-bit file ends here: at most its few smallest numbers could tell)
    if not 4 <= len(F) <= MOST or (step_at(a) >= COARSER * finest_at(a) * (1 - 1e-9)).sum() < max(2, 0.1 * len(a)):
        return False
    F = F[_large(V, F, step_at)]
    # (one surface off by its design among many that aren't is no rounding: the rest must show it too)
    return bool(len(F)) and any(SHOWN[0] <= ratio <= SHOWN[1] and rest >= SHOWN[0] and free >= FREE[kind]
                                for kind, (ratio, free, rest) in stand(V, F, step_at, finest_at).items())


def _large(V, F, step_at):
    """Which triangles belong to a body (a piece joined at its corners) of STEPS_MIN steps across, at the step of its own largest number."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n = len(V)
    body = connected_components(coo_matrix((np.ones(2 * len(F)), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), shape=(n, n)), directed=False)[1]
    k = int(body.max()) + 1
    lo, hi = np.full((k, 3), np.inf), np.full((k, 3), -np.inf)
    np.minimum.at(lo, body, V)
    np.maximum.at(hi, body, V)
    top = np.maximum(np.abs(lo).max(axis=1), np.abs(hi).max(axis=1))
    wide = np.zeros(k, bool)
    some = top > 0
    wide[some] = (hi - lo).max(axis=1)[some] >= STEPS_MIN * step_at(top[some])
    return wide[body[F[:, 0]]]
