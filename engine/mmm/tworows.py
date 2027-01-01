# New file 2026-12-28.
# Part of Mesh Mix-S2C, AGPL-3.0.
"""A strip of triangles between two rows of corners round one axis: which surface may stand on it?

Through two circles round one axis go one cone (or cylinder), one ball and a whole family of rings, and every corner lies on each of them. So no test of
corners can choose, and the last check lets the points between the rows off as chords, since the corners lie on the surface. A wall, a shallow cone, a flange's slope,
a chamfer round a corner came out as a ball bulging up to 0.4 off its triangles, and nobody was told.

**The answer is the straight surface:** in doubt a wall is straight. It is the one that lies on the mesh between the rows too. It is asked only
where the strip has more corners than that surface has numbers (``corners``): a cone goes through any five. A ball or a ring stays where the mesh speaks for it (``speaks``):

- **a round beside it that the mesh states** holds the strip's corners too, and has strips so wide itself (``joins``): the strip is a piece of that ball or ring. A bore turned in
  a ring has both its rims on the ring as well, but turns further than the ring's strips do;
- **both neighbours lead into one round** (for a ring): at each rim the neighbour's own surface turns away from the strip by the same angle and to the same side, as a fillet's walls do. An arc
  that touches both turns by twice that angle, whatever ring was found: two rows don't fix a ring's radius. A ball gets nothing from that: the round they lead into is a ring, and a
  ball that touches neither is not it (ABC 00002457: ten cones with two like legs stayed balls for it, and the ball at its two true rounds stood as far off as a cone). A chamfer with two like legs does the same, so its rims are asked as
  well: a program that steps the rims finely would have given a round that wide another row;
- **the found surface itself touches a neighbour** along a rim, a dome that runs into its wall. Its rims are asked too.

The neighbours are read by their surfaces, not by their triangles: a neighbour drawn coarsely turns away by half its own strip more. One that is freeform, or a ball or ring on two rows
itself, says nothing.

No length is fixed: ``near`` is the caller's, how far a corner may stand off the surface it took. The rest are counts, shares and angles.
"""
import math
from typing import NamedTuple

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from . import ownchord
from .fitting import Cone, Cylinder

TRIES = 16              # places along the strip's outline from which a row's plane is tried, for each distance along it
ALONG = 0.5             # of the outline's sides, more than this run along the rows (the rest are the two ends of a strip that doesn't close)
MOST = 0.5              # of each rim's length, more than this has to say the same. A tie says nothing: more means by more than the rim's sides can be off, near for each of them (on a part that is
#                         its own mirror image exactly half a rim may speak, and the order of the triangles decided)
TANGENT = math.radians(0.1)     # how far apart two directions may be and still be one, beside what the corners' places make of it
SKIPPED = 2             # a round's own strip may turn this many times what its steps do: one was left out
FINER = 2               # a side may be half as wide as its program allows (an arc cut in two where it just missed one). So a round turning more than this many times what the rims' widest
#                         side turns, and bulging more than its square times as much, would have been given another row, whether the program goes by the angle or by the sag


class Strip(NamedTuple):
    """o, d: the rows' axis; r, h: each row's radius and height (radius 0: a tip); row: which row each triangle's corners stand in (n, 3)."""
    o: np.ndarray
    d: np.ndarray
    r: np.ndarray
    h: np.ndarray
    row: np.ndarray


def _axes(P, a, b, d):
    """Directions that may be the rows' axis: d where the caller knows one, then those square to planes through three corners along the outline (a[i] to b[i]),
    a quarter of a row apart at first, where they lean least. Only those that part the corners into two thin layers."""
    if d is not None:
        yield np.asarray(d, float) / np.linalg.norm(d)
    on, back = np.arange(len(P)), np.arange(len(P))
    on[a], back[b] = b, a
    v = np.sort(a)[::max(1, len(a) // TRIES)]
    m = max(1, len(a) // 8)
    while m and len(v):
        p, q = v, v
        for _ in range(m):
            p, q = back[p], on[q]
        N = np.cross(P[p] - P[v], P[q] - P[v])
        L = np.linalg.norm(N, axis=1)
        N = N[L > 0] / L[L > 0, None]
        H = P @ N.T
        lo, hi = H.min(0), H.max(0)
        up = H > (lo + hi) / 2
        thick = np.maximum(np.where(up, lo, H).max(0) - lo, hi - np.where(up, H, hi).min(0))
        yield from N[thick < (hi - lo) / 4]
        m //= 2


def places(P, near):
    """(which place each point is, how many there are): points within near of each other are one"""
    from scipy.spatial import cKDTree
    pairs = cKDTree(P).query_pairs(near, output_type="ndarray")
    k, lab = connected_components(coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), (len(P), len(P))), directed=False)
    return lab, k


def strip(V, F, faces, near, d=None):
    """The Strip these triangles make, or None: every corner within near of one of two circles round one axis, three corners or more on each (or a tip on the
    axis), and the triangles' outline running along them. That last tells the rows from planes through two of a cone's straight lines, which hold as many
    corners where a row has four. d: the axis, where the claimed surface has one."""
    ids, T = np.unique(F[faces], return_inverse=True)
    T, P = T.reshape(-1, 3), V[ids]
    lab, k = places(P, near)
    if k < len(P):          # (a corner written twice tears the outline)
        P = P[np.unique(lab, return_index=True)[1]]
        T = lab[T]
    mid = P.mean(0)
    P = P - mid
    a, b = T.ravel(), np.roll(T, -1, 1).ravel()
    out = ~np.isin(a * len(P) + b, b * len(P) + a)
    a, b = a[out], b[out]
    for d in _axes(P, a, b, d):
        h = P @ d
        low = h <= (h.min() + h.max()) / 2
        if low.all():
            continue
        # (solved on both rows at once: three corners close together lean)
        d2 = np.linalg.svd(P - np.where(low[:, None], P[low].mean(0), P[~low].mean(0)), full_matrices=False)[2][2]
        d = d2 if d2 @ d > 0 else -d2
        h, lab = P @ d, (~low).astype(int)
        if max(np.ptp(h[low]), np.ptp(h[~low])) > 2 * near or h[~low].min() - h[low].max() <= 2 * near:
            continue
        u = np.cross(d, np.eye(3)[int(np.argmin(np.abs(d)))])
        u /= np.linalg.norm(u)
        w = np.cross(d, u)
        x, y = P @ u, P @ w
        s = np.linalg.lstsq(np.c_[2 * x, 2 * y, low, ~low].astype(float), x * x + y * y, rcond=None)[0]
        r, n = np.sqrt(np.maximum(s[2:] + s[:2] @ s[:2], 0)), np.bincount(lab)
        if not all(k > 2 or k == 1 and q <= near for k, q in zip(n, r)) or np.abs(np.hypot(x - s[0], y - s[1]) - r[lab]).max() > near:
            continue
        if (lab[a] == lab[b]).sum() <= ALONG * len(a):
            continue
        return Strip(mid + s[0] * u + s[1] * w, d, np.where(n == 1, 0.0, r), np.array([h[low].mean(), h[~low].mean()]), lab[T])
    return None


def between(s):
    """Which of the strip's triangles go from row to row; the others are flat pieces inside one, which no straight surface through both holds."""
    return np.ptp(s.row, axis=1) > 0


def straight(s, near):
    """The cylinder or cone through the two rows. A cylinder where the radii differ by no more than the corners can say: on a turned part they always differ by a
    hair, and a cone of a millionth of a degree has its tip a kilometre off."""
    (r0, r1), (h0, h1) = s.r, s.h
    if abs(r1 - r0) <= near:
        return Cylinder(s.o, s.d, (r0 + r1) / 2)
    k = (r1 - r0) / (h1 - h0)
    return Cone(s.o + (h0 - r0 / k) * s.d, s.d if k > 0 else -s.d, math.atan(abs(k)))


def _profile(s, prim):
    """(the centre of the ball's or ring's profile, distance from the axis and height; how far it turns from row to row; where on it the middle between them is),
    angles, or None where it goes round another axis."""
    w = np.asarray(prim.c, float) - s.o
    z = float(w @ s.d)
    if np.linalg.norm(w - z * s.d) > 1e-3 * prim.r or prim.kind == "torus" and abs(prim.d @ s.d) < 1 - 1e-6:
        return None
    c = np.array([prim.R if prim.kind == "torus" else 0.0, z])
    a = np.arctan2(s.h - c[1], s.r - c[0])
    t = math.remainder(a[1] - a[0], 2 * math.pi)
    return c, abs(t), a[0] + t / 2


def corners(s, V, F, faces, near):
    """How many places the corners of the strip's own triangles stand on (a corner written twice, a hair apart, is one)."""
    return places(V[np.unique(F[np.asarray(faces)[between(s)]])], near)[1]


def _angle(a, b):
    """from a to b, plane vectors (n, 2), counterclockwise"""
    return np.arctan2(a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0], (a * b).sum(-1))


def _bends(s, V, F, faces, nb, label, regions, own, states):
    """For every side of the strip along a rim: which rim, its length, its corner angle's half round the axis, and how far the neighbour's surface turns there from the strip's straight
    profile, signed, seen from the lower row to the upper (nan where nothing can be read). states: whether a neighbouring ball or ring is determined."""
    i, j = np.nonzero((s.row == np.roll(s.row, -1, 1)) & between(s)[:, None])
    f = np.asarray(faces)[i]
    rim, a, b, g = s.row[i, j], V[F[f, j]], V[F[f, (j + 1) % 3]], nb[f, j]
    long = np.linalg.norm(b - a, axis=1)
    half = np.arcsin(np.minimum(long / 2 / np.maximum(s.r[rim], 1e-300), 1.0))
    chord = np.array([s.r[1] - s.r[0], s.h[1] - s.h[0]])
    turn = np.full(len(f), np.nan)
    of = np.where(g >= 0, label[np.maximum(g, 0)], -1)
    for k in np.unique(of[of >= 0]).tolist():
        o = regions[k]
        if k == own or hasattr(o.prim, "motion") or hasattr(o.prim, "geom") or o.kind not in ("plane", "cylinder", "cone", "sphere", "torus") or o.kind in ("sphere", "torus") and not states(k):
            continue
        m = np.flatnonzero(of == k)
        w = a[m] - s.o
        z = w @ s.d
        out = w - z[:, None] * s.d
        out /= np.maximum(np.linalg.norm(out, axis=1), 1e-300)[:, None]
        N = np.asarray(o.prim.normal(a[m]), float)
        n = np.c_[(N * out).sum(1), N @ s.d]            # (in the plane through the axis: out from it, and along it)
        ok = np.linalg.norm(n, axis=1) > 0.5
        t = np.c_[-n[:, 1], n[:, 0]]
        c = V[F[g[m]]].mean(1) - a[m]
        c = np.c_[(c * out).sum(1), c @ s.d]
        t *= np.where((c * t).sum(1) < 0, -1.0, 1.0)[:, None]           # (the way that leads off into the neighbour)
        turn[m] = np.where(ok, np.where(rim[m] == 1, _angle(chord, t), _angle(-t, chord)), np.nan)
    return rim, long, half, turn


def _rounds(regions):
    """The balls and rings among the regions as arrays: which region, centre, axis, the two radii (a ball: a ring of no size)."""
    at = [k for k, o in enumerate(regions) if o.kind in ("sphere", "torus") and len(o.faces) and not hasattr(o.prim, "motion") and not hasattr(o.prim, "geom")]
    P = [regions[k].prim for k in at]
    return (np.array(at, dtype=np.int64), np.array([p.c for p in P], float).reshape(-1, 3), np.array([p.d if p.kind == "torus" else (0.0, 0.0, 1.0) for p in P], float).reshape(-1, 3),
            np.array([p.R if p.kind == "torus" else 0.0 for p in P], float), np.array([p.r for p in P], float))


def _near_by(p, rounds, near):
    """The regions of _rounds whose surface passes within near of the point p, in their order, and those a hair beyond it (these are other sums than the surfaces' own). Asked of all at
    once: a plate with 3,200 chamfered pins took 76 s one by one."""
    at, c, d, R, r = rounds
    w = p - c
    z = (w * d).sum(1)
    out = np.linalg.norm(w - z[:, None] * d, axis=1)
    return at[np.abs(np.hypot(out - R, z) - r) <= 1.01 * near + 1e-12 * (R + r)].tolist()


def speaks(s, V, F, faces, nb, label, regions, own, near, known):
    """In words, what in the mesh speaks for a ball or ring on this strip, "" for nothing. own: the strip's region. known: states' answers and the part's rounds, kept for the next strip
    (the regions must be the same), and "tie", how close the closest vote was. See the module's text."""
    from .stated import FREEDOMS
    prim, P = regions[own].prim, V[np.unique(F[np.asarray(faces)[between(s)]])]

    def states(k):
        """whether region k, a ball or ring, stands on more than two rows, and on more corners than it has numbers"""
        if k not in known:
            o = regions[k]
            f = np.asarray(o.faces)
            known[k] = len(f) > 1 and places(V[np.unique(F[f])], near)[1] > FREEDOMS[o.kind] and strip(V, F, f, near, getattr(o.prim, "d", None)) is None
        return known[k]

    def beyond(k):
        """whether region k has a corner off the strip's two rows: a scrap of the strip itself, with two corners on a rim, is no strip and shows no more than the strip does"""
        Q = V[np.unique(F[np.asarray(regions[k].faces)])] - s.o
        h = Q @ s.d
        return bool((np.maximum(np.abs(h[:, None] - s.h), np.abs(np.linalg.norm(Q - h[:, None] * s.d, axis=1)[:, None] - s.r)).min(1) > 2 * near).any())
    held = False
    if "rounds" not in known:
        known["rounds"] = _rounds(regions)
    # (one of the strip's corners first, then every one by the round's own measure)
    for k in _near_by(P[0], known["rounds"], near):
        o = regions[k]
        if k != own and float(np.abs(np.asarray(o.prim.distance(P))).max()) <= near and states(k) and beyond(k):
            # (a known round holds the strip's corners: it is one of its strips, or a wall turned in it, which no strip of it is as wide as. All that hold them are asked: one ball may lie there in
            # pieces, and only one of them have strips so wide)
            if joins(V, F, np.asarray(faces)[between(s)], o.prim, np.asarray(o.faces), near):
                return "it is a strip of the round beside it"
            held = True
    if held:
        return ""
    rim, long, half, turn = _bends(s, V, F, faces, nb, label, regions, own, states)
    if not len(rim):
        return ""
    L = math.hypot(s.r[1] - s.r[0], s.h[1] - s.h[0])
    slack = TANGENT + 4 * near / L

    sag = (s.r[rim] * (1 - np.cos(half))).max()

    def drawn(angle):
        """whether the program that stepped the rims so may have drawn a round turning by twice this angle in one strip"""
        return slack < abs(angle) < math.pi / 2 - slack and (abs(angle) <= FINER * half.max() or L / 2 * math.tan(abs(angle) / 2) <= FINER ** 2 * sag)

    def most(k, angle):
        """whether more of rim k than not turns away by this angle"""
        here = rim == k
        if not here.any():
            return False
        whole = long[here].sum()
        over = long[here & (np.abs(np.nan_to_num(turn, nan=np.inf) - angle) <= slack)].sum() - MOST * whole
        known["tie"] = min(known.get("tie", math.inf), abs(over) / whole)
        return over > near * here.sum()
    # (both neighbours: the angle that most of the lower rim shows. Where two halves tie it is one of the two by chance, but then neither has more than half, so most says no to both)
    low = (rim == 0) & np.isfinite(turn)
    if prim.kind == "torus" and low.any() and (rim == 1).any():
        order = np.argsort(turn[low])
        w = np.cumsum(long[low][order])
        angle = float(turn[low][order][np.searchsorted(w, w[-1] / 2)])
        if drawn(angle) and most(0, angle) and most(1, angle):
            return "both its neighbours lead into one round"
    got = _profile(s, prim)
    if got is not None:
        c, angle, mid = got
        a0 = math.atan2(s.h[0] - c[1], s.r[0] - c[0])
        angle = math.copysign(angle, math.remainder(mid - a0, 2 * math.pi)) / 2
        if drawn(angle) and (most(0, angle) or most(1, angle)):
            return "it runs into its neighbour without an edge"
    return ""


def joins(V, F, faces, prim, mates, near, beside=()):
    """Whether a piece whose corners lie on a ball or ring (prim, found on the triangles mates) may be part of it. Only a strip on two rows is asked. beside: the
    triangles of the pieces that touch it, one like it with a row in common being its witness."""
    s = strip(V, F, faces, near, getattr(prim, "d", None))
    got = None if s is None else _profile(s, prim)
    if got is None:
        return True
    c, turn, mid = got
    # the round's own strips, as chords of its profile
    Q = V[F[np.asarray(mates)]] - s.o
    h = Q @ s.d
    t = np.arctan2(h - c[1], np.linalg.norm(Q - h[..., None] * s.d, axis=2) - c[0])
    ends = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    # (OpenCascade leaves out a step here and there on a ring or ball, near a cut: beside strips of 14.11 degrees a ring with a hole drilled through its tube had
    # one of 19.95. ownchord's own question isn't asked, since it lets any whole number of steps pass, and a bore may turn just so many. Where no steps can be
    # read, the widest strip there is)
    most = SKIPPED * float(ownchord.bounds(ownchord.steps_of(ends, prim.r, near), prim.r, near)[0])
    if not most:
        most = np.abs(np.angle(np.exp(1j * (ends[:, 0] - ends[:, 1])))).max()
    slack = 2 * near / prim.r
    if turn <= most + slack:
        return True
    for other in beside:
        o = strip(V, F, other, near, s.d)
        o = None if o is None or np.abs(prim.distance(V[np.unique(F[other])])).max() > near else _profile(o, prim)
        if o is not None and abs(abs(math.remainder(o[2] - mid, 2 * math.pi)) - turn) <= slack:         # (their middles a strip apart: as wide, and next to it)
            return True
    return False
