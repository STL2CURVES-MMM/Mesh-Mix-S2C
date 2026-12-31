"""A part's threads taken out, the plain part converted, the threads put back from their numbers (DESIGN_THREAD_PLACED=1, standing on).

The one switch for the whole way: with it on, the thread's words and the choice real or plain (threadnames.py) are on too, unless their own
switch says 0. A thread that can't be placed goes the way it always went, to the same file. (Its own surfaces kept, mmm/threadkept.py, and
measured by formula, mmm/screwlook.py, were on with it until 2026-12-30: one part then came out with 307 faces for 197, and a looser fit.
Only the check of a placed thread measures by the formula: _by_formula.)

A thread is a few numbers: axis, lead, hand, the profile's corners, where it begins and ends, the chamfers at its ends. The steps made for
ordinary faces cut it into hundreds of strips and take minutes over it. So here they never see it:

1. A conversion starts as always. Where its front finds a thread it stops (look, Found), so a part without one pays nothing and comes out as
   before. threads.find finds each thread, threadread reads its numbers from the mesh's corners (_numbers). _seat reads what stands round it: its
   two ends, the cones that cut into it, how much room there is inside and outside of it.
2. _emptied closes the gap in the mesh (manifold3d's exact Boolean): a bolt's thread is cut away, down to a rod where something must hold
   the part together or runs through it; a nut's bore is filled to a narrower plain one. Both stay inside what the placed thread covers.
3. That plain part goes through the engine as it is.
4. _solid builds the thread from its numbers (threadplace.py): a face for each flank, true cylinders for crest and root. _joined fuses it on (a bolt) or cuts it out (a nut)
   with OpenCascade.
5. _confirmed measures the whole against the mesh as it was read. Anything it refuses goes the usual way, and the log says why.
6. With --threads plain a rod or hole of the size's own diameter is joined in the thread's place, once the thread itself was confirmed.
"""
import contextlib
import copy
import json
import math
import os
import shutil
import tempfile
import time

import numpy as np

from mmm import faults, stepio

ON = os.environ.get("DESIGN_THREAD_PLACED", "0") == "1"
TAU = 2 * math.pi
ROD_SIDES = 64          # sides of the plain rod or tube that stands in for a thread in the mesh (none of it is left at the end)
TURN_POINTS = 48        # points a turn a helix's spline goes through, at least
RIPPLE = 5              # points of such a spline from a bend to where its ripple is no longer felt (a thousandth of it is left)
HELIX_OFF = 1e-6        # of the radius: how far such a spline may stand off its helix (a cubic through a circle: step^4 / 384)
PAST = 0.25             # of the lead: how far a cutting shape runs past an open end, so that no two faces lie on each other there
USUAL = 0.75            # the share of a thread's triangles that span no more than one of its flats (the chopped ones span less)
WIDEST = math.pi / 4    # the widest flat a thread may be made of: eight a turn
NEARLY = 0.95           # the share of a mesh's flats that say how far it stands inside what it was made from
SIDEWAYS = 0.5          # sine: a triangle facing further round the axis than this is no part of a thread, but of something that cuts it
MISFIT = 0.99           # the share of a thread's corners whose distance to its numbers says how good these are
ARC_ROWS = 16           # straight pieces that stand for a rounding while distances are measured
JOIN_SIZE = 4e7 * 1e-7  # OpenCascade's own smallest length (1e-7) times this many: a thread's radius is made at least this for a join
SQUARE = 1e-3           # sine: a flat turned less than this from square to a thread's axis is one of its ends
GOLDEN = (3 - 5 ** 0.5) / 2         # of an edge
SHALLOW = 0.02          # of a thread's depth: how far off a part's own tolerance may let it stand
SPREAD = 60000          # points spread over a solid, or over a thread's triangles, to compare them
HALF_ROOM = 0.01        # of half a thread's surroundings: how much a cut of the saved file may differ from the mesh's
MOST_STARTS = 12        # starts looked for
GAP = 0.02              # of the lead: a stretch of heights longer than this where nothing of a thread stands parts it in two
MOSTLY = 0.9            # the share of a run-out's edges whose middles must lie on it too (a chopped one may not: the solid's own check sees it)
SAME_LEAN = 0.02        # sine: triangles leaning along the axis alike to this are of one cone
FLAT = 0.9995           # cosine: a triangle facing nearer than this along the axis, all at one height, lies in a square end
PLAIN_PART = 0.8        # of the progress still to come: the plain part's conversion; the rest is placing the threads (a small bolt: 2 to 4 of 6 to 8 s)
SAME = 1e-5             # share of a file's volume and area by which its one mended body may differ from the file and still be all of it


class NotPlaced(Exception):
    """Why a thread is left to the usual way, in words for the log."""


class Found(BaseException):
    """Ends a conversion whose front found a thread: args are the body's features.Mesh, its triangles as given and what threads.find gave.
    (A BaseException: no handler of the engine's, made for faults, may take it for one.)"""


# whether a found thread ends the conversion in hand; the last find's (mesh, its answer, told); what the front made of the file (front)
_watch = {"on": False, "known": None, "front": None}


def front(part, groups, info, route):
    """convert._prepare_rest, on whichever mesh the front chose, before any feature is looked for: the bodies it keeps apart (part, or None), its groups of triangles,
    what it says of its mending, and the route, which holds the file's case."""
    _watch["front"] = part, len(groups), info, route


def _more_than_one(mesh, tris):
    """Why the body in hand is not all that the front makes of the file, in words, or None. The mesh a thread is taken out of is welded and goes through exact
    Booleans, which make one solid of two bodies that touch along a wall, and whatever is counted on it afterwards has lost the wall as well. So what the file holds is
    asked of the front, as it goes on to build it: one group of triangles, none kept apart, no loose surface beside it, and, for two bodies that overlap are one group
    and are parted only later (merged.bodies_from), one closed piece."""
    if _watch["front"] is None:
        return "it isn't known what else the file holds"
    part, n, info, _ = _watch["front"]
    if info.get("loose"):
        return "a loose open surface lies beside the body"
    from . import merged
    pieces = merged._shells_of(mesh.pts, np.asarray(tris)) if n == 1 and part is None else []
    if len(pieces) != 1:
        return "the file holds more than one body, or a hollow one"
    return None if pieces[0][0].closed else "the body isn't closed"


def look(mesh, tris, pool, told):
    """threads.find for features.analyze. The same body asked again gets the same answer."""
    from . import progress, threads
    had = _watch["known"]
    if had is not None and len(pool) == len(mesh.farea) and all(np.array_equal(getattr(had[0], k), getattr(mesh, k)) for k in ("pts", "tris", "facet_of")):
        told.update(had[2])
        return had[1]
    found = threads.find(mesh, pool, told)
    if _watch["on"] and any(not (t.swept or t.curves) for t, _ in found):
        why = _more_than_one(mesh, tris)
        if why is not None:         # (and the conversion goes on as it is, with nothing lost)
            _watch["on"] = False
            progress.step(f"threads are not placed from their numbers here: {why}. The part is converted the usual way")
            return found
        _watch["known"] = mesh, found, dict(told)
        raise Found(mesh, np.asarray(tris), found)
    return found


class Seat:
    """One thread's numbers and its place in the part: a (a point of the axis), d, x, y (its frame), lead, hand, nodes [(height in one lead,
    radius, bulge of the arc to the next, as in DXF)], k (the radius grows by this for each unit from a on), outside (a bolt), z (its two ends along d from a), cones [(z, r, z, r)] (the chamfers), runouts (the same: where its groove climbs out over a cone), pulls (Pull: where the tool was pulled out of it), off (how far its numbers may be out), and the
    radii its stand-in uses: core and reach (the ring emptied or filled between them), bore (what must stay hollow in a bolt). told: the
    thread in words (threadnames.Thread). plain: the radius of the rod or hole to be made instead of the thread, or None. ridges: for a
    thread that stands as ridges with two flat ends on a round wall (a bottle's neck, a lid), [(its outline's nodes, first and last angle,
    run on without end)]; wall: that wall's radius."""

    plain = told = wall = None
    ridges = runouts = pulls = free = ()
    sag = 0.0


class Pull:
    """An end where the tool that cut a bolt's groove was taken out of it: the groove's own outline is moved out, further at each angle, till it leaves the shank. up: 1 at
    the thread's high end, -1 at its low one. at: the height up to which the thread is whole. grooves: for each start (its outline's nodes from crest to crest, the
    angle it begins to move at, the angle it is out at, how it moves: _Lifted or _Grown, by how much for each angle). How much: how far the groove's floor has moved."""

    def __init__(self, up, at, grooves):
        self.up, self.at, self.grooves = up, at, grooves


class _Lifted:
    """The outline moved straight outward."""
    words = "the tool was lifted straight out of it"

    def __init__(self, line):
        self.H, self.R = np.array(line).T

    def moved(self, h, r):
        """How much the outline has moved where a corner (its height above the helix, its radius) lies on it."""
        return r - np.interp(h, self.H, self.R)

    def base(self, h, much):
        """The height a place of the moved outline had before."""
        return h

    def radius(self, h, much):
        return np.interp(h, self.H, self.R) + much

    def node(self, h, q, much):
        return h + 0.0 * much, q + much


class _Grown(_Lifted):
    """The outline grown about a point of the axis: its radii and its heights above that point by one factor, as a CAD program sweeps a cutter whose scale grows. (Read at
    thirteen angles of a bolt from its corners: they lay within 0.0003 of this, and up to 0.0365 off the outline moved straight.)"""
    words = "its outline grows there till it is out of the shank"

    def __init__(self, line, middle):
        super().__init__(line)
        self.middle, self.floor = middle, float(self.R.min())
        self.slope = (self.H - middle) / self.R

    def moved(self, h, r):
        # (a ray from that point meets the outline once: how much farther out the corner lies on it)
        t = (h - self.middle) / r
        i = np.clip(np.searchsorted(self.slope, t) - 1, 0, len(self.H) - 2)
        dh, dr = self.H[i + 1] - self.H[i], self.R[i + 1] - self.R[i]
        along = np.clip((t * self.R[i] - (self.H[i] - self.middle)) / (dh - t * dr), 0.0, 1.0)
        return (r / (self.R[i] + along * dr) - 1.0) * self.floor

    def base(self, h, much):
        return self.middle + (h - self.middle) / (1.0 + much / self.floor)

    def radius(self, h, much):
        return (1.0 + much / self.floor) * np.interp(self.base(h, much), self.H, self.R)

    def node(self, h, q, much):
        by = 1.0 + much / self.floor
        return self.middle + (h - self.middle) * by, q * by


def _triangle_reach(Q):
    """The least distance from the origin to each triangle of Q (n x 3 x 2), seen along the axis."""
    best = np.full(len(Q), np.inf)
    side = []
    for i in range(3):
        A, B = Q[:, i], Q[:, (i + 1) % 3]
        D = B - A
        t = np.clip(-np.einsum("ij,ij->i", A, D) / np.maximum(np.einsum("ij,ij->i", D, D), 1e-300), 0, 1)
        best = np.minimum(best, np.linalg.norm(A + t[:, None] * D, axis=1))
        side.append(A[:, 0] * D[:, 1] - A[:, 1] * D[:, 0])
    side = np.array(side)
    best[(side > 0).all(0) | (side < 0).all(0)] = 0.0
    return best


def _cone_line(z, r, off):
    """The straight line (z, r, z, r) the corners of a cone's triangles stand on: along the longest side of the upper hull of (z, r),
    since a corner a Boolean put on a triangle's edge stands inside the cone, and through every corner within off of it."""
    k = np.lexsort((-r, z))
    hull = []
    for p in zip(z[k], r[k]):
        while len(hull) > 1 and (hull[-1][0] - hull[-2][0]) * (p[1] - hull[-2][1]) >= (hull[-1][1] - hull[-2][1]) * (p[0] - hull[-2][0]):
            hull.pop()
        if not hull or p[0] > hull[-1][0]:
            hull.append(p)
    if len(hull) < 2:
        raise NotPlaced("a chamfer at its end has no readable cone")
    i = max(range(len(hull) - 1), key=lambda i: math.dist(hull[i], hull[i + 1]))
    (z0, r0), (z1, r1) = hull[i], hull[i + 1]
    slope = (r1 - r0) / (z1 - z0)
    on = np.abs(r0 + slope * (z - z0) - r) <= off
    slope, at = np.polyfit(z[on], r[on], 1)
    return float(z.min()), float(at + slope * z.min()), float(z.max()), float(at + slope * z.max())


def _evened(thread, near):
    """The thread with one outline for all its starts, where most of them agree on it within near and the odd one was misread: the search read five starts of a
    nut's six with a flat of 15.5 and one with a spike of 15.73, and the spike turned the nut away. As it is where they don't."""
    N, L = np.asarray(thread.profile[:-1], float), thread.lead
    off = lambda h: np.abs((h + L / 2) % L - L / 2)
    for n in range(MOST_STARTS, 2, -1):
        p = L / n
        next_ = np.array([(np.hypot(off(N[:, 0] - h - p), N[:, 1] - r) <= near).any() for h, r in N])
        if next_.mean() < 2 / 3:
            continue
        # (each corner of the outline, by where the others of its kind stand in their own start)
        left, one = np.ones(len(N), bool), []
        for i in range(len(N)):
            if not left[i]:
                continue
            d = (N[:, 0] - N[i, 0] + p / 2) % p - p / 2
            kin = left & (np.hypot(d, N[:, 1] - N[i, 1]) <= near)
            left &= ~kin
            if kin.sum() > n / 2:
                one.append(((N[i, 0] + float(np.median(d[kin]))) % p, float(np.median(N[kin, 1]))))
        if len(one) < 2:
            continue
        one.sort()
        from . import threads
        rows = [(h + j * p, r) for j in range(n) for h, r in one]
        new = threads.Helical(thread.a, thread.d, thread.pitch, rows + [(rows[0][0] + L, rows[0][1])], thread.inside, thread.k, thread.zref)
        new.outer = max(r for _, r in one) if thread.inside or not thread.k else thread.outer
        return new
    return thread


def _numbers(mesh, thread, facets):
    """(thread, triangles, bulges) with the numbers read afresh from the mesh's corners (threadread.py), which hold them far closer than the
    search needs to. As the search gave them where the reader doesn't vouch for its own; bulges: of each piece of the outline."""
    from . import threadread, threads
    if thread.swept or thread.curves:
        raise NotPlaced("it is a twisted shape, not a thread")
    got = threadread.read_found(mesh, thread, facets)
    thread.unsure = not got.ok              # (what the mesh doesn't confirm is not kept from today's steps either: threadkept.own)
    if not got.ok:
        if thread.arcs:
            raise NotPlaced(f"its rounded profile isn't read ({got.why})")
        on = np.concatenate([mesh.ftris[f] for f in facets])
        misfit = lambda t: np.quantile(np.abs(t.signed(mesh.pts[np.unique(mesh.tris[on])])), MISFIT)
        even = _evened(thread, 3 * misfit(thread))
        if even is not thread:
            even.unsure = thread.unsure
            # (kept only if the mesh's corners lie on it as well: to within the search's own spread)
            thread = even if misfit(even) <= 1.5 * misfit(thread) else thread
        return thread, on, None
    pitch, up = got.hand * got.lead / TAU, float(got.a @ got.d)
    # (a taper too slight to move the radius past the corners' own misfit, over the thread's length, is no taper)
    k = got.taper if abs(got.taper) * abs(got.z[1] - got.z[0]) > got.off["allowed"] else 0.0
    new = threads.Helical(got.a, got.d, pitch, [[0, 1], [1, 1]], got.outside, k, up + got.zref)
    shift = up - pitch * math.atan2(got.x @ new.e2, got.x @ new.e1)      # (from its frame to a Helical's, which starts its angles elsewhere)
    rows, bulges = [], []
    for j in range(got.starts):
        for kind, p, q, *circle in got.pieces:
            n, b = 1, 0.0
            if kind == "arc":
                (cz, cr), radius = circle
                a0, a1 = (math.atan2(e[1] - cr, e[0] - cz) for e in (p, q))
                sweep = (a1 - a0 + math.pi) % TAU - math.pi
                n, b = ARC_ROWS, -math.tan(sweep / 4)                    # (heights rising, an arc that turns clockwise bulges outward)
            for i in range(n):
                zr = (cz + radius * math.cos(a0 + sweep * i / n), cr + radius * math.sin(a0 + sweep * i / n)) if i else p
                rows.append((zr[0] + j * got.pitch + shift, zr[1]))
                bulges.append(b if i == 0 else None)                     # (None: a row on an arc, for measuring, no corner)
    first = got.lead * math.floor(rows[0][0] / got.lead)                 # (a Helical's outline starts within the first lead)
    rows = [(z - first, q) for z, q in rows]
    new = threads.Helical(got.a, got.d, pitch, rows + [(rows[0][0] + got.lead, rows[0][1])], got.outside, k, up + got.zref)
    new.outer, new.read = thread.outer, got
    return new, got.tris, bulges


def _all_on(mesh, thread, tris):
    """Which of these triangles lie on the thread with their edges too. A part stretched by some whole turns, its section pulled straight, has long triangles
    there with every corner on the thread, at one end or the other, and no thread between them."""
    if not len(tris):
        return np.zeros(0, bool)
    T = mesh.pts[mesh.tris[tris]]
    # (asked at the middle and at the golden cut: over an even number of turns the middle is on the thread again, and the cut is far from any whole number)
    corners, *within = (np.abs(thread.signed(P.reshape(-1, 3))).reshape(-1, 3) for P in [T] + [T + f * (T[:, [1, 2, 0]] - T) for f in (0.5, GOLDEN)])
    middles = np.maximum(*within)
    v = T - thread.a
    u = np.arctan2(v @ thread.e2, v @ thread.e1)
    turn = np.abs(np.angle(np.exp(1j * (u - u[:, [1, 2, 0]])))).max(1)
    # (an edge's middle stands inside the thread by its own chord, and by no more than the corners do besides)
    return (middles <= 3 * float(np.quantile(corners, MISFIT)) + (thread.profile[:, 1].max() * (1 - np.cos(np.minimum(turn, WIDEST) / 2)))[:, None] * 1.5 + 1e-9).all(1)


def _seats(mesh, thread, tris, bulges=None):
    """The Seats of a thread, one for each stretch of it: a hole tapped through several walls is one thread with nothing in the gaps between them, and a tube
    filled in from end to end would stand there."""
    tris = np.asarray(tris)[_all_on(mesh, thread, tris)]
    h = (mesh.pts @ thread.d)[mesh.tris[tris]]
    k = np.argsort(h.min(1), kind="stable")
    low, reach = h.min(1)[k], np.maximum.accumulate(h.max(1)[k])
    cut = np.nonzero(low[1:] > reach[:-1] + GAP * thread.lead)[0] + 1
    # (what is lower than a gap that counts is no stretch of thread, but crumbs beside one)
    parts = np.split(k, cut)
    parts = [part for part in parts if len(part) and np.ptp(h[part]) > GAP * thread.lead] or parts
    return [_seat(mesh, thread, np.asarray(tris)[part], bulges) for part in parts]


def _seat(mesh, thread, tris, bulges=None):
    """The Seat of a thread (threads.Helical, its triangles) in its mesh, or NotPlaced."""
    V, F = mesh.pts, mesh.tris
    s = Seat()
    s.outside, s.lead, s.hand = thread.inside, thread.lead, math.copysign(1.0, thread.pitch)
    s.k = thread.k
    on = np.zeros(len(F), bool)
    on[tris] = True
    corners = np.unique(F[on])
    s.off = float(np.quantile(np.abs(thread.signed(V[corners])), MISFIT)) + 2 * mesh.noise + 4 * float(np.spacing(np.float32(np.abs(V).max())))
    mid = V[corners] @ thread.d
    s.a = thread.a + (mid.min() + mid.max()) / 2 * thread.d
    # the axis stands square to the flat faces near the thread's ends: they tell its direction far closer than the thread itself can
    s.d = thread.d
    square = np.nonzero(np.abs(mesh.fn @ thread.d) > math.sqrt(1 - SQUARE ** 2))[0]
    h, off = V @ thread.d, np.linalg.norm(np.cross(V - thread.a, thread.d), axis=1)
    ends = mid.min() - s.lead, mid.max() + s.lead
    square = [f for f in square if off[mesh.fverts[f]].min() < 2 * thread.outer and ends[0] < h[mesh.fverts[f][0]] < ends[1]]
    if square:
        n = mesh.fn[max(square, key=lambda f: mesh.farea[f])]
        s.d = n * np.sign(n @ thread.d)
    s.x = thread.e1 - (thread.e1 @ s.d) * s.d
    s.x /= np.linalg.norm(s.x)
    s.y = np.cross(s.d, s.x)
    shift = float(s.a @ thread.d)
    held = thread.k * (shift - thread.zref)                 # (heights are from s.a now, and the radii those at s.a)
    bulges = bulges or [0.0] * (len(thread.profile) - 1)
    s.nodes = [(float(z) - shift, float(q) + held, b) for (z, q), b in zip(thread.profile[:-1], bulges) if b is not None]

    Q = V - s.a
    z, u, v = Q @ s.d, Q @ s.x, Q @ s.y
    r = np.hypot(u, v)
    grown = [s.k * float(e - shift) for e in (mid.min(), mid.max())]
    low, high = float(thread.profile[:, 1].min()) + held + min(grown), float(thread.profile[:, 1].max()) + held + max(grown)
    tz, tr = z[F], r[F]
    span = (z[corners].min(), z[corners].max())
    lean = mesh.tn @ s.d
    ends = (np.ptp(tz, axis=1) <= 2 * s.off) & (np.abs(lean) > FLAT)
    turned = (u + 1j * v)[F]
    spans = np.abs(np.angle(turned * np.conj(turned[:, :1]))).max(1)            # (how far round the axis each triangle goes)
    step = float(np.quantile(spans[on & ~ends], USUAL))                          # (and one of the thread's flats)
    s.rise = s.lead * step / TAU                                                 # (how far one of them climbs along the axis)
    if step > WIDEST:
        raise NotPlaced("its mesh is too coarse to say where it runs")
    c = Q[F].mean(1)
    radial = c - np.outer(c @ s.d, s.d)
    wide = np.abs(np.angle(turned * np.conj((c @ s.x + 1j * (c @ s.y)))[:, None])).max(1)
    # (a flat a Boolean cut down to a sliver still faces the way the whole flat did: the thread's own flats say how wide those are)
    wide = np.minimum(np.maximum(wide, step / 2), max(WIDEST / 2, step / 2))
    along = np.abs(np.einsum("ij,ij->i", mesh.tn, np.cross(s.d, radial))) / np.maximum(np.linalg.norm(radial, axis=1), 1e-300)
    # a flat face cut through a thread has every corner on it too, but faces round the axis, which the thread itself hardly does
    may = ~ends & (spans <= WIDEST) & (along <= SIDEWAYS)
    on &= may
    s.sag = high * (1 - math.cos(float(np.quantile(spans[on], NEARLY)) / 2))      # (the mesh's flats stand this far inside)
    # a flat of the thread that a cut chopped has corners on the flat's own edges, inside the thread by up to the flats' height; a chip of a
    # chamfer that lies as near counts with the thread and does no harm
    close_by = np.abs(thread.signed(V)) <= s.off + s.sag
    # (threads.scad builds a thread of slabs that miss each other by a hair: the steps between them face round the axis too, but they are slivers
    # that lie in the thread's surface from edge to edge, where the middle of a cut's face lies in the material)
    side_on = np.nonzero(~ends & (spans <= WIDEST) & (along > SIDEWAYS) & close_by[F].all(1))[0]
    mids = np.concatenate([V[F[side_on]].mean(1)] + [(V[F[side_on, i]] + V[F[side_on, i - 1]]) / 2 for i in range(3)])
    may[side_on] = (np.abs(thread.signed(mids)) <= s.off + s.sag).reshape(4, -1).all(0) if len(side_on) else False
    long = np.nonzero(close_by[F].all(1) & may & (np.ptp(tz, axis=1) > s.lead / 2))[0]        # (reaching from one turn to another: _all_on)
    may[long[~_all_on(mesh, thread, long)]] = False
    on &= may
    near = close_by[F].all(1) & may & (tz.min(1) >= span[0] - s.off) & (tz.max(1) <= span[1] + s.off)
    part = on | near
    pulled = _pulled_out(s, mesh, part, tz, tr, z, r, np.arctan2(v, u), step)
    # the cones round the axis that cut into the thread, grown over from its own triangles
    side = tr.max(1) <= high + s.off if s.outside else tr.min(1) >= low - s.sag - s.off
    if s.outside:
        # (a bolt's groove may run out over a cone that goes on past the crest, to a head or a thicker shank: it begins within the thread)
        side |= tr.min(1) < high - s.off - s.sag
    cone = ~part & ~pulled & ~ends & side & (np.abs(lean) > 0.05) & (along <= np.sin(wide) + SQUARE)
    from .features import _edges
    e = _edges(F)
    own = np.repeat(np.arange(len(F)), 3)
    k = np.lexsort((e[:, 1], e[:, 0]))
    e, own = e[k], own[k]
    j = np.nonzero((e[1:] == e[:-1]).all(1))[0]
    t1, t2 = own[j], own[j + 1]
    cones = np.zeros(len(F), bool)
    while True:
        have = part | cones
        new = np.unique(np.r_[t1[have[t2]], t2[have[t1]]])
        new = new[cone[new] & ~cones[new]]
        if not len(new):
            break
        cones[new] = True
    lines = _cones_at_its_ends(s, mesh, thread, part, cones, ends, tz, tr, z, r, lean, c, wide, spans, step, (low, high))
    zone = part | cones | pulled
    s.z = (float(tz[zone].min()), float(tz[zone].max()))
    if lines[2]:
        s.z = lines[2].get(False, s.z[0]), lines[2].get(True, s.z[1])
    # (a thread cut square on a shaft of its own root's size: that shaft was read with its root, and it is the plain part's)
    off_root = zone & (tr.max(1) > low + s.off + s.sag if s.outside else tr.min(1) < high - s.off - s.sag)
    if off_root.any() and not cones.any() and not s.pulls:
        for i, h in enumerate((float(tz[off_root].min()), float(tz[off_root].max()))):
            if abs(h - s.z[i]) > 4 * s.off and (ends & (np.abs(tz - h) <= 2 * s.off).all(1) & (np.ptp(tr, axis=1) > s.off + s.sag)).any():
                s.z = (h, s.z[1]) if i == 0 else (s.z[0], h)
                # (a triangle of the shaft may run on past the cut: it is parted there)
                shaft = (np.abs(tr - (low if s.outside else high)) <= s.off + s.sag).all(1) & (np.abs(lean) < 0.05)
                zone = (zone | shaft) & (tz.max(1) > s.z[0] + 2 * s.off) & (tz.min(1) < s.z[1] - 2 * s.off)
    s.cones, s.runouts = lines[:2]
    if s.runouts or s.pulls:
        # (a smooth shank as thick as the crest, or a bore as wide as a nut's: the mesh draws it and the crest as one round wall, whose triangles run
        # from one into the other. The cut where the run-out ends parts them. A triangle with its corners on a round wall leans by its own width at most)
        smooth = (np.abs(tr - (high if s.outside else low)) <= s.off + s.sag).all(1) & (np.abs(lean) < np.maximum(0.05, np.sin(wide)))
        for e in s.pulls:
            # (cut a little way into the shank, where it goes on: at the groove's last point itself the cut only touches the groove, and leaves scraps)
            end = s.z[e.up > 0]
            on_ = smooth & ((tz.max(1) > end + 2 * s.off) & (tz.min(1) <= end + 2 * s.off) if e.up > 0 else (tz.min(1) < end - 2 * s.off) & (tz.max(1) >= end - 2 * s.off))
            if on_.any():
                room = float((e.up * (tz[on_] - end)).max())
                # (a shank that short goes with the thread, up to the head: cut half way it left a stub, whose rim ran over the flats of the mesh and couldn't be sliced)
                more = PAST * s.lead if room > 2 * PAST * s.lead else room
                s.z = (s.z[0], end + more) if e.up > 0 else (end - more, s.z[1])
        zone |= smooth & (tz.max(1) > s.z[0] + 2 * s.off) & (tz.min(1) < s.z[1] - 2 * s.off)
    # (so for a shaft as thick as the root or as the crest, or a bore as wide, that goes on past the thread's end. A drawn groove may end at a flat ring, and the smooth shank
    # before it is as thick as the crest: its triangles ran up to 0.2 into the thread of the plainest bolt there is, and it was refused)
    plain = np.logical_or(*((np.abs(tr - q) <= s.off + s.sag).all(1) for q in (low, high))) & (np.abs(lean) < np.maximum(0.05, np.sin(wide)))
    zone |= plain & ((tz.max(1) > s.z[0] + 2 * s.off) & (tz.min(1) < s.z[0] - 2 * s.off) | (tz.min(1) < s.z[1] - 2 * s.off) & (tz.max(1) > s.z[1] + 2 * s.off))
    for z0, r0, z1, r1 in s.runouts:
        # (and for a run-out's own cone, which goes on past the crest to a head)
        same = (np.abs(tr - r0 - (r1 - r0) / (z1 - z0) * (tz - z0)) <= s.off + s.sag).all(1)
        zone |= same & (tz.min(1) < s.z[1] - 2 * s.off) & (tz.max(1) > s.z[0] + 2 * s.off)
    _on_a_wall(s, mesh, zone, z, r, np.arctan2(v, u))
    # what else stands at the thread's height: within it (a bolt's own hole) or round it
    other = ~zone & (tz.min(1) < s.z[1] - 2 * s.off) & (tz.max(1) > s.z[0] + 2 * s.off)
    # (a chip a Boolean left where a chamfer meets the thread: its normal says nothing, but it lies in what is taken out from edge to edge. One
    # such chip in 4,106 triangles turned away a whole bolt)
    floor = min([low] + [q for l in s.cones + s.runouts for q in l[1::2]])
    top = max([high] + [q for l in s.cones + s.runouts for q in l[1::2]])
    maybe = np.nonzero(other & (tr.min(1) >= floor - 2 * (s.off + s.sag)) & (tr.max(1) <= top + 2 * (s.off + s.sag)))[0]
    if len(maybe):
        T = V[F[maybe]]
        spots = np.concatenate([T, (T + T[:, [1, 2, 0]]) / 2, T.mean(1, keepdims=True)], axis=1).reshape(-1, 3)
        away = np.abs(thread.signed(spots))
        h, q = (spots - s.a) @ s.d, np.linalg.norm(np.cross(spots - s.a, s.d), axis=1)
        for z0, r0, z1, r1 in s.cones + s.runouts:
            on_cone = (h >= z0 - s.off) & (h <= z1 + s.off)
            away[on_cone] = np.minimum(away[on_cone], np.abs(q - np.interp(h, (z0, z1), (r0, r1)))[on_cone])
        if s.runouts or s.pulls:
            away = np.minimum(away, np.abs(q - (high if s.outside else low)))         # (or on the shank's wall, which the groove's way out leaves between its turns)
        chips = maybe[(away <= s.off + s.sag).reshape(-1, 7).all(1)]
        zone[chips], other[chips] = True, False
    far, close = tr[other].max(1), _triangle_reach(np.stack([u[F[other]], v[F[other]]], axis=2))
    inner = far < floor
    if (close[~inner] <= top + s.off).any():
        raise NotPlaced("something else of the part reaches into it")
    hollow = float(far[inner].max()) if inner.any() else 0.0
    room = float(close[~inner].min()) - top if (~inner).any() else math.inf
    s.reach = top + min(room / 2, high - low)
    s.tris, s.floor, s.top = zone, floor, top
    if s.outside:
        s.bore = hollow + (floor - hollow) / 3 if hollow else 0.0
        s.core = hollow + 2 * (floor - hollow) / 3
    elif hollow:
        raise NotPlaced("something stands inside its hole")
    else:
        s.bore, s.core = 0.0, low / 2
    return s


def _chords(a, b):
    """The place of a node (height, radius, bulge), and of those between it and the next where an arc joins the two."""
    out, (p, q) = [(a[0], a[1])], (np.array(x[:2], float) for x in (a, b))
    for h, r, w in _between(a, b):
        for t in np.arange(1, ARC_ROWS) / ARC_ROWS:
            part = np.array([(1 - t) ** 2, 2 * t * (1 - t) * w, t ** 2])
            out.append(tuple(float(x) for x in part @ np.array([p, (h, r), q]) / part.sum()))
    return out


def _grooves(s, nodes=None):
    """A bolt's grooves, one for each start: their outlines' nodes [(height, radius)] from the crest's last to the next crest's first, an arc as so many short chords.
    nodes: another outline of it, whose arcs come along as they are: [(height, radius, bulge)]."""
    arcs, nodes = nodes is not None, nodes or s.nodes
    n, tip = len(nodes), max(q for _, q, _ in nodes)
    crest = [q > tip - 2 * s.off for _, q, _ in nodes]
    out = []
    for i in range(n):
        if crest[i] and (not crest[(i + 1) % n] or n == 1):
            run = [i]
            while len(run) < 2 or not crest[run[-1] % n]:
                run.append(run[-1] + 1)
            line = [(nodes[j % n][0] + s.lead * (j // n), nodes[j % n][1], nodes[j % n][2]) for j in run]
            out.append(line if arcs else [q for a, b in zip(line, line[1:]) for q in _chords(a, b)] + [line[-1][:2]])
    return out


def _unwound(s, th, z, middle):
    """The angle along the thread, run on without end, and the height in its outline, of places at an angle and a height: the copy of the outline about middle."""
    U = np.mod(s.hand * th, TAU)
    U = U + TAU * np.round((z - s.lead * U / TAU - middle) / s.lead)
    return U, z - s.lead * U / TAU


def _follow(move, h, r, W, low, tip, near, step, still=None):
    """(first angle, last, the amounts between, the last one, how fast it goes on, what the corners leave over, whether that is little enough) of a groove that moves
    this way, or None where nothing moves. still: it begins to move where its corners were last within this of the thread; None: a little before they are well out of it."""
    from scipy.interpolate import PchipInterpolator
    deep = tip - low
    out = move.moved(h, r)
    inside = (r < tip - near) & (r > low - near)
    far = np.nonzero(inside & (out > 2 * near))[0]
    if len(far) < 6:
        return None
    first, last = float(W[far].min()) - 2 * step, float(W[far].max())
    if still is not None and (inside & (W < W[far].min()) & (out <= still)).any():
        first = float(W[inside & (W < W[far].min()) & (out <= still)].max())
    k = np.nonzero(inside & (W >= first) & (W <= last))[0]
    if out[far].max() < 0.75 * deep or out[k].min() < -2 * near or last - first < 3 * step:
        return None
    # (the amounts at even angles that suit the corners best, straight between them; then a smooth line through those)
    knots = np.linspace(first, last, max(3, math.ceil((last - first) / (1.5 * step))) + 1)
    hat = lambda w: np.stack([np.interp(w, knots, np.eye(len(knots))[i]) for i in range(1, len(knots))], 1)
    e = np.zeros(len(knots))
    for _ in range(4):
        left = out[k] - PchipInterpolator(knots, e)(W[k])
        e[1:] += np.linalg.lstsq(np.r_[hat(W[k]), 1e-3 * np.eye(len(knots) - 1)], np.r_[left, np.zeros(len(knots) - 1)], rcond=None)[0]
    curve = PchipInterpolator(knots, e)
    left = np.abs(out[k] - curve(W[k]))
    rate = max(float(curve.derivative()(last)), (e[-1] - e[-2]) / (knots[-1] - knots[-2]))
    # (a rounded floor is read as a few straight lines, and strays a little more as it is moved: what is built is judged by its own distances)
    return first, last, curve, float(e[-1]), rate, left, not (left.max() > 3 * near or (np.diff(e) < -near).any() or rate <= 0)


def _pulled_out(s, mesh, part, tz, tr, z, r, th, step):
    """The triangles of the ends where the tool was taken out of a bolt's groove (Pull); sets s.pulls. Each corner inside a groove says by how much the outline
    stands farther out there than in the thread. Only where all of them agree on one amount for each angle, growing from nothing to the groove's whole
    depth, is it such an end. The corners also say which way it moves: straight out, or grown about a point of the axis, whichever leaves less of them over."""
    F = mesh.tris
    mask, s.pulls = np.zeros(len(F), bool), []
    if not s.outside or s.k or s.wall:
        return mask
    from scipy.optimize import minimize_scalar
    near = s.off + s.sag
    lines = _grooves(s)
    arcs = [(a[0], b[0]) for line in _grooves(s, s.nodes) for a, b in zip(line, line[1:]) if a[2]]
    # (an arc's lowest place is no node of the outline)
    low, tip = min([q for _, q, _ in s.nodes] + [q for line in lines for _, q in line]), max(q for _, q, _ in s.nodes)
    deep = tip - low
    span = float(tz[part].min()), float(tz[part].max())
    for up, end in ((-1, span[0]), (1, span[1])):
        grooves, tris, at = [], np.zeros(len(F), bool), []
        for line in lines:
            H = np.array(line)[:, 0]
            U, h = _unwound(s, th, z, (H[0] + H[-1]) / 2)
            W = up * U                                       # (angles counted towards the end)
            k = np.nonzero((h >= H[0] - near) & (h <= H[-1] + near) & (np.abs(z - end) <= 2 * s.lead))[0]
            ask = lambda move, still=None: _follow(move, h[k], r[k], W[k], low, tip, near, step, still)
            rest = lambda got: 1e9 if got is None else float(np.sqrt(np.mean(got[5] ** 2)))

            def whole(move, got):
                """(the angle it is out at, the amount for each angle, its triangles) if the groove moves so between its corners too, or None."""
                if got is None or not got[6]:
                    return None
                first, last, curve, end_at, rate = got[:5]
                gone = last + max(1.05 * deep + near - end_at, 0.0) / rate          # (straight on till the outline is out of the shank)
                amount = lambda w: np.where(w <= first, 0.0, np.where(w >= last, end_at + rate * (w - last), curve(np.clip(w, first, last))))
                want = np.minimum(move.radius(h, amount(W)), tip)
                fits = (h >= H[0] - near) & (h <= H[-1] + near) & (np.abs(r - want) <= 3 * near) & (W >= first - step) & (W <= gone + step)
                mine = fits[F].all(1) & (tr.min(1) < tip - near)
                # (a groove whose floor alone rises has its corners there and on the rim, where they say the same: its flanks' middles don't)
                T = mesh.pts[F[mine]]
                M = ((T + T[:, [1, 2, 0]]) / 2).reshape(-1, 3) - s.a
                uM, hM = _unwound(s, np.arctan2(M @ s.y, M @ s.x), M @ s.d, (H[0] + H[-1]) / 2)
                much = amount(up * uM)
                stray = np.abs(np.hypot(M @ s.x, M @ s.y) - np.minimum(move.radius(hM, much), tip))
                # (on a rounding the middles stand off by the mesh's own chords across it, and say nothing)
                was = move.base(hM, much)
                for h0, h1 in arcs:
                    stray = stray[(was < h0) | (was > h1)]
                    was = was[(was < h0) | (was > h1)]
                if not len(stray) or np.quantile(stray, MOSTLY) > 3 * near:
                    return None
                return gone, amount, mine
            move = _Lifted(line)
            got = ask(move)
            made = whole(move, got)
            if made is None or rest(got) > s.off:
                # (a straight move leaves over more than the thread's own misfit, or isn't true between the corners: is it grown, and about which height?)
                over = lambda m: rest(ask(_Grown(line, float(m)), 3 * s.off))
                tries = np.linspace(H[0], H[-1], 25)[1:-1]
                m, wide = tries[int(np.argmin([over(m) for m in tries]))], tries[1] - tries[0]
                grown = _Grown(line, float(minimize_scalar(over, bounds=(m - wide, m + wide), method="bounded", options=dict(xatol=1e-4 * s.lead)).x))
                also = ask(grown, 3 * s.off)
                built = whole(grown, also) if (np.diff(grown.slope) > 0).all() else None
                if built is not None and (made is None or rest(also) < rest(got) / 2):
                    move, got, made = grown, also, built
            if made is None:
                break
            (gone, amount, mine), first = made, got[0]
            grooves.append((line, first, gone, move, amount))
            tris |= mine
            # (the two are joined a little before it moves: a spline ripples ahead of a bend, a quarter as much at each point farther from it. At the bend
            # itself that left a scrap 0.002 high)
            at.append((H[0] if up > 0 else H[-1]) + s.lead * up * (first - RIPPLE / TURN_POINTS * TAU) / TAU)
        else:
            if grooves:
                s.pulls.append(Pull(up, min(at) if up > 0 else max(at), grooves))
                mask |= tris
    return mask


def _cones_at_its_ends(s, mesh, thread, part, cones, ends, tz, tr, z, r, lean, c, wide, spans, step, radii):
    """The cones that end the thread: (chamfers, run-outs), each [(z, r, z, r)], and {whether it is the high end: the height the thread ends at} where that isn't
    where its cone ends. A chamfer takes the crest down to the root, a run-out brings the groove's
    floor up to the crest (a nut's its groove in to the bore): the first lies in the thread's own material, the second in its grooves, and that is asked of
    the mesh. Each must reach one of the thread's two ends with its far side. What doesn't is the part's, and taken out of cones (a mask, changed)."""
    F, (low, high) = mesh.tris, radii
    near = s.off + s.sag
    inside = np.sign(float(thread.signed((s.a + (low / 2 if s.outside else 2 * high) * s.x)[None])[0]))        # (the sign of a place in the material)
    middle = (float(tz[part].min()) + float(tz[part].max())) / 2
    rings = ends & (np.ptp(tr, axis=1) > near) & (tr.min(1) >= low - near) & (tr.max(1) <= high + near)
    # (what follows a chamfer past the thread's root, a rounded neck, is no more of it: only what leans as the cone itself does)
    past = tr.max(1) < low - near if s.outside else tr.min(1) > high + near
    # (the slivers a chamfer leaves of a rounded root are the thread's own: their corners stand on the rounding, whose outline is read as a few straight lines)
    sliver = (np.abs(thread.signed(mesh.pts)) <= 3 * near)[F].all(1)
    found = []
    for up in (1, -1):
        same = np.nonzero(cones & ~sliver & (np.sign(lean) == up))[0]
        ours = same[~past[same]]
        if not len(ours):
            cones[same] = False
            continue
        k = ours[np.argsort(lean[ours])]
        usual = lean[k][min(int(np.searchsorted(np.cumsum(mesh.tarea[k]), mesh.tarea[k].sum() / 2)), len(k) - 1)]
        cones[same[past[same] & (np.abs(lean[same] - usual) > SAME_LEAN)]] = False
        same = same[cones[same]]
        same = same[np.argsort(tz[same].min(1), kind="stable")]
        if not len(same):
            continue
        # (one at each end may face the same way: a bolt's chamfer and the run-out at its shank. There is a stretch between them that neither reaches)
        gap = tz[same].min(1)[1:] > np.maximum.accumulate(tz[same].max(1))[:-1] + 2 * s.off
        for got in np.split(same, np.nonzero(gap)[0] + 1):
            # (one or two chips beside a cut are the thread's own, not a cone, which goes on round the axis)
            if len(np.unique(np.floor(np.arctan2(c[got] @ s.y, c[got] @ s.x) / step))) <= 2:
                continue
            i = np.unique(F[got])
            line = _cone_line(z[i], r[i], s.off)
            worst = np.interp(z[i], line[::2], line[1::2]) - r[i]
            # (corners stand inside the cone by its own flats' height over their edges at most, and by the thread's where they are on both)
            if worst.max() > near + float(np.max(r[i])) * (1 - math.cos(float(wide[got].max()))):
                raise NotPlaced("what cuts its end is no single cone")
            cuts = float((mesh.tarea[got] * np.sign(thread.signed(mesh.pts[F[got]].mean(1)))).sum()) * inside > 0
            # (its far side: a bolt's chamfer ends at its small end, a run-out at its big one, a nut's the other way round)
            high_end = (line[3] > line[1]) != (cuts == s.outside)
            found.append((got, line, cuts, high_end))
    chamfers, runouts, gone, stops = [], [], np.zeros(len(F), bool), {}
    for got, line, cuts, high_end in found:
        # (a thread that ends square against a flat ring: the cone that begins at the ring's rim is the collar's behind it, not the thread's)
        near_side = line[0] if (line[0] + line[2]) / 2 > middle else line[2]
        ring = rings & (np.abs(tz - near_side) <= 2 * s.off).all(1)
        # (such a ring goes from the root to the crest: a library's slabs leave one a hair wide at a chamfer's rim)
        gone[got] = ring.any() and tr[ring].min() <= low + near and tr[ring].max() >= high - near
        # (nor is a countersink that begins at the wall the ridges stand on: it doesn't reach the thread at all)
        if cuts and (max(line[1::2]) <= low + near if s.outside else min(line[1::2]) >= high - near):
            gone[got] = True
    for got, line, cuts, high_end in found:
        if gone[got[0]]:
            continue
        all_ = part | (cones & ~gone)
        far, last = (line[2], float(tz[all_].max())) if high_end else (line[0], float(tz[all_].min()))
        if abs(far - last) > 2 * s.off:
            gone[got] = True
            continue
        # (a ledge from the thread's root out to the cone itself: the thread ends there, and the same cone goes on over a plain stub, which is the part's)
        if cuts and s.outside:
            on_cone = lambda h: float(np.interp(h, line[::2], line[1::2]))
            for h in np.unique(np.round(tz[ends & (tz.min(1) > line[0] + 4 * s.off) & (tz.max(1) < line[2] - 4 * s.off)].mean(1), 6)):
                ledge = ends & (np.abs(tz - h) <= 2 * s.off).all(1)
                if tr[ledge].min() <= low + near and abs(tr[ledge].max() - on_cone(h)) <= near and np.ptp(tr[ledge]) > near:
                    line = (line[0], line[1], float(h), on_cone(h)) if high_end else (float(h), on_cone(h), line[2], line[3])
                    stops[high_end] = float(h)
                    break
        if not cuts and s.outside and max(line[1::2]) > high + (high - low) / 2:
            # (a countersunk head, say: the cone is the thread's for a little way past the crest, and from there the part's)
            q = high + (high - low) / 2
            h = float(np.interp(q, line[1::2] if line[3] > line[1] else line[1::2][::-1], line[::2] if line[3] > line[1] else line[::2][::-1]))
            line = (line[0], line[1], h, q) if high_end else (h, q, line[2], line[3])
            stops[high_end] = h
        (chamfers if cuts else runouts).append(line)
        s.sag = max(s.sag, max(line[1], line[3]) * (1 - math.cos(min(float(np.quantile(spans[got], NEARLY)), WIDEST) / 2)))
    cones &= ~gone
    return chamfers, runouts, stops


def _on_a_wall(s, mesh, zone, z, r, th):
    """Whether the thread is one of ridges that begin and end at flat faces on a round wall. Sets s.ridges and s.wall, adds those end
    faces and the wall to zone, and widens s.z to the whole wall."""
    if s.cones or s.runouts or s.pulls or s.k or not s.nodes:
        return
    side = 1 if s.outside else -1
    at = [side * q for _, q, _ in s.nodes]
    wall = min(at)
    low = [q - wall <= 2 * s.off for q in at]
    n = len(at)
    if not any(low[i] and low[(i + 1) % n] for i in range(n)) or all(low):
        return                      # (no flat between two ridges: no wall)
    F, wall = mesh.tris, side * wall
    ring = (r - wall <= 2 * s.off) & (wall - r <= 2 * s.off + s.sag)      # (corners a ridge left on the wall's flats stand inside it)
    on_wall = ring[F].all(1) & (np.abs(mesh.tn @ s.d) < 0.05)        # (all corners on the wall, and no chip of a flat ring)
    # the ridges: each run of nodes above the wall, with the two on the wall beside it
    turned = [i for i in range(n) if low[i] and not low[(i + 1) % n]]
    ridges, ends = [], np.zeros(len(F), bool)
    used = np.zeros(len(z), bool)
    used[F[zone]] = True
    for i in turned:
        run = [i]
        while len(run) < 2 or not low[run[-1] % n]:
            run.append(run[-1] + 1)
        nodes = [(s.nodes[j % n][0] + s.lead * (j // n), s.nodes[j % n][1], s.nodes[j % n][2]) for j in run]
        if any(b for _, _, b in nodes[:-1]):
            return
        # (where its crest's corners lie, the angle run on without end; by its own crest, for beside a higher ridge a lower one can stand)
        crest = max(side * q for _, q, _ in nodes)
        top = [h for h, q, _ in nodes if side * q > crest - 2 * s.off]
        V = np.nonzero(used & (side * r > crest - 2 * s.off - s.sag))[0]
        U = np.mod(s.hand * th[V], TAU)
        U = U + TAU * np.round((z[V] - s.lead * U / TAU - (top[0] + top[-1]) / 2) / s.lead)
        mine = np.abs(z[V] - s.lead * U / TAU - (top[0] + top[-1]) / 2) <= (top[-1] - top[0]) / 2 + 2 * s.off
        if not mine.any():
            return
        u0, u1 = float(U[mine].min()), float(U[mine].max())
        ridges.append((nodes, u0, u1))
        for u in (u0, u1):          # (its end: a flat face the axis lies in)
            t = np.cross(s.d, math.cos(s.hand * u) * s.x + math.sin(s.hand * u) * s.y)
            near = np.abs((mesh.pts - s.a) @ t) <= 2 * s.off
            h = z - s.lead * u / TAU
            ends |= (near & (h > nodes[0][0] - 2 * s.off) & (h < nodes[-1][0] + 2 * s.off) & (side * (r - wall) > -2 * s.off - s.sag))[F].all(1) & (np.abs(mesh.tn @ t) > FLAT)
    if not ends.any():
        return                      # (it goes on to the wall's own ends, or it fades out)
    up = (zone & ~ring[F].all(1)) | ends          # (the thread's root on the wall was read with it, and may go on past the ridge)
    low, high = float(z[F[up]].min()), float(z[F[up]].max())
    # (the whole wall is taken out with them and made again as one cylinder: what the ridges leave of it is ragged)
    lo, hi = low, high
    while True:
        about = on_wall & (z[F].min(1) < hi + 2 * s.off) & (z[F].max(1) > lo - 2 * s.off)
        if not about.any():
            return
        now = min(lo, float(z[F[about]].min())), max(hi, float(z[F[about]].max()))
        if now == (lo, hi):
            break
        lo, hi = now
    if low - lo < 8 * s.off or hi - high < 8 * s.off:
        return
    zone |= ends | about
    s.ridges, s.wall, s.z = ridges, wall, (lo, hi)


def _ridge(s, nodes, u0, u1):
    """One ridge between two flat ends: its outline, run on a little into the wall, screwed from the angle u0 to u1."""
    deep = max(abs(q - s.wall) for _, q, _ in nodes) / 4            # (an edge that lies on the wall itself vanished in a join)
    line = [(h, q) for h, q, _ in nodes]
    into = s.wall - deep if s.outside else s.wall + deep
    run_on = lambda p, q: (p[0] + (q[0] - p[0]) * (into - p[1]) / (q[1] - p[1]), into)
    line[0], line[-1] = run_on(line[0], line[1]), run_on(line[-1], line[-2])
    if line[0][0] >= line[-1][0]:
        raise NotPlaced("its ridge is too thin at the wall")
    return _screwed(s, line, u0, u1)


def _between(a, b):
    """The curve's control points between two nodes (height, radius, bulge) of an outline, as (height, radius, weight): none for a line, one for an arc of less than half a
    circle (where the lines that touch it at its ends meet)."""
    if len(a) < 3 or not a[2]:
        return []
    p, q = np.array(a[:2], float), np.array(b[:2], float)
    half = 2 * math.atan(a[2])                                  # (half the arc's sweep)
    across = np.array([-(q - p)[1], (q - p)[0]]) / 2
    return [(*((p + q) / 2 + across * math.tan(half)), math.cos(half))]


def _wound(rows, weights):
    """The surface through curves of one make (their poles, knots and degree agree), straight between two of them or, with one more in the middle, an arc by its weight."""
    from OCP.collections import Array1_double, Array1_int, Array2_double, Array2_gp_Pnt
    from OCP.Geom import Geom_BSplineSurface
    c, n = rows[0], len(rows)
    P, w = Array2_gp_Pnt(1, c.NbPoles(), 1, n), Array2_double(1, c.NbPoles(), 1, n)
    for j, (curve, weight) in enumerate(zip(rows, weights)):
        for i in range(1, c.NbPoles() + 1):
            P.SetValue(i, j + 1, curve.Pole(i))
            w.SetValue(i, j + 1, weight)
    uk, um, vk, vm = Array1_double(1, c.NbKnots()), Array1_int(1, c.NbKnots()), Array1_double(1, 2), Array1_int(1, 2)
    for i in range(1, c.NbKnots() + 1):
        uk.SetValue(i, c.Knot(i))
        um.SetValue(i, c.Multiplicity(i))
    for i in (1, 2):
        vk.SetValue(i, i - 1.0)
        vm.SetValue(i, n)
    return Geom_BSplineSurface(P, w, uk, vk, um, vm, c.Degree(), n - 1)


def _screwed(s, line, u0, u1, place=None):
    """The solid a closed outline [(height, radius)], or with a third number the bulge of the arc to the next, sweeps when it is screwed from the angle u0 to u1;
    place(height, radius, angles): where a node of it stands there (moved, turned and scaled alone, or an arc would be none any more)."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeSolid, BRepBuilderAPI_MakeWire, BRepBuilderAPI_Sewing
    from OCP.BRepLib import BRepLib
    from OCP.GeomFill import GeomFill
    from OCP.gp import gp_Pnt
    from OCP.TopAbs import TopAbs_SHELL
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    place = place or (lambda h, q, u: (h + 0.0 * u, q + 0.0 * u))
    U = np.linspace(u0, u1, max(4, math.ceil((u1 - u0) / TAU * max(TURN_POINTS, math.ceil(TAU / (384 * HELIX_OFF) ** 0.25)))) + 1)
    curves = [_helix(s, *place(h, q, U), U) for h, q, *_ in line]
    sew, arcs = BRepBuilderAPI_Sewing(max(s.off, 1e-6)), {}
    for i, (a, b) in enumerate(zip(curves, curves[1:] + curves[:1])):
        between = _between(line[i], line[(i + 1) % len(line)])
        if between:
            (h, q, weight), = between
            arcs[i] = surface = _wound([a, _helix(s, *place(h, q, U), U), b], [1.0, weight, 1.0])
        else:
            surface = GeomFill.Surface_s(a, b)
        sew.Add(BRepBuilderAPI_MakeFace(surface, 1e-7).Face())
    for u in (u0, u1):
        at = [gp_Pnt(*(s.a + (h + s.lead * u / TAU) * s.d + q * (math.cos(s.hand * u) * s.x + math.sin(s.hand * u) * s.y)).tolist())
              for h, q in [map(float, place(h, q, np.float64(u))) for h, q, *_ in line]]
        if not arcs:
            poly = BRepBuilderAPI_MakePolygon()
            for p in at:
                poly.Add(p)
            poly.Close()
            wire = poly.Wire()
        else:
            made = BRepBuilderAPI_MakeWire()
            for i, (a, b) in enumerate(zip(at, at[1:] + at[:1])):
                made.Add((BRepBuilderAPI_MakeEdge(arcs[i].UIso(float(u))) if i in arcs else BRepBuilderAPI_MakeEdge(a, b)).Edge())
            if not made.IsDone():
                raise NotPlaced("its ridge's end has no closed outline")
            wire = made.Wire()
        sew.Add(BRepBuilderAPI_MakeFace(wire, True).Face())
    sew.Perform()
    ex = TopExp_Explorer(sew.SewedShape(), TopAbs_SHELL)
    if not ex.More() or sew.NbFreeEdges():
        raise NotPlaced("its ridge didn't close")
    solid = BRepBuilderAPI_MakeSolid(TopoDS.Shell(ex.Current())).Solid()
    BRepLib.OrientClosedSolid_s(solid)
    return solid


def _tube(s, r0, r1, z0, z1):
    """A plain rod (r0 = 0) or tube round a thread's axis, as a mesh."""
    import manifold3d as m3
    t = m3.Manifold.cylinder(z1 - z0, r1, r1, ROD_SIDES)
    if r0:
        t -= m3.Manifold.cylinder(3 * (z1 - z0), r0, r0, ROD_SIDES).translate((0, 0, z0 - z1))
    return t.transform(np.c_[s.x, s.y, s.d, s.a + z0 * s.d])


def _as_manifold(V, F):
    import manifold3d as m3
    m = m3.Manifold(m3.Mesh64(vert_properties=np.asarray(V, float), tri_verts=np.asarray(F, np.uint64)))
    if m.status() != m3.Error.NoError:
        raise NotPlaced("the mesh is not closed")
    return m


def _free(m, s, line):
    """Whether what cuts a nut's countersink may run on past its wide end: None as the cone goes on, else the radius of the rod it runs on as, 0 where nothing is
    free. A countersink can open into a bore as wide as itself or a hair wider, and a cone run on there cut a groove into the bore's wall that nobody drew, up
    to 1.5 deep in ten holes of ten. (Nor may it end at the countersink's rim, where a skin was left across the hole.)"""
    if s.outside:
        return None                 # (a bolt's chamfer is cut from its thread alone, before that is joined on)
    (z0, r0, z1, r1), more = line, PAST * s.lead
    wide, way, slope = (z1, 1, (r1 - r0) / (z1 - z0)) if r1 > r0 else (z0, -1, (r0 - r1) / (z1 - z0))
    big = max(r0, r1)
    near, far = sorted((wide + way * 2 * s.off, wide + way * more))
    there = _tube(s, 0.0, big + more * slope + 2 * s.off, near, far) ^ m
    if there.is_empty():
        return None
    q = there.to_mesh64()
    P = np.asarray(q.vert_properties)[:, :3] - s.a
    clear = float(_triangle_reach(np.stack([P @ s.x, P @ s.y], 1)[np.asarray(q.tri_verts).astype(np.int64)]).min())
    return min(big, clear - 2 * s.off) if clear > s.floor + 4 * s.off else 0.0


def _emptied(m, s):
    """The mesh m without the thread s. Sets s.open: at which of its two ends nothing stands in front of the thread."""
    past = PAST * s.lead
    first, last = s.z
    # (for a nut: room for its grooves alone. Its countersink is asked for itself, _free; where the two ended on one plane a skin was left across the hole)
    r0, r1 = (s.core, s.reach) if s.outside else (0.0, s.top if s.k else max(q for _, q, _ in s.nodes) + 2 * s.off)
    clear = lambda r: [(_tube(s, r, r1, first - past, first - 2 * s.off) ^ m).is_empty(), (_tube(s, r, r1, last + 2 * s.off, last + past) ^ m).is_empty()]
    s.open = clear(r0)
    s.free = [_free(m, s, l) for l in s.cones]
    if not s.outside:
        return m + _tube(s, s.core, s.reach, first, last)
    if not s.bore and any(clear(0.0)):
        s.core = 0.0            # (nothing runs through it and one end is free: no rod need stay)
    return m - _tube(s, s.core, s.reach, first - past * s.open[0], last + past * s.open[1])


def _helix(s, z, r, U):
    from OCP.collections import HArray1_double, HArray1_gp_Pnt
    from OCP.GeomAPI import GeomAPI_Interpolate
    from OCP.gp import gp_Pnt
    P = s.a + np.outer(z + s.lead * U / TAU, s.d) + np.broadcast_to(r, len(U))[:, None] * (np.outer(np.cos(s.hand * U), s.x) + np.outer(np.sin(s.hand * U), s.y))
    pts, par = HArray1_gp_Pnt(1, len(U)), HArray1_double(1, len(U))
    for i, p in enumerate(P.tolist()):
        pts.SetValue(i + 1, gp_Pnt(*p))
        par.SetValue(i + 1, float(U[i]))
    g = GeomAPI_Interpolate(pts, par, False, 1e-9)
    g.Perform()
    return g.Curve()


def _levelled(nodes, off):
    """The outline with the radii that are the same within the misfit made one: a crest whose two corners differ by less is a cylinder, and would be built as a freeform
    face that nobody can take a diameter from."""
    level = {}
    for r in sorted({q for _, q, _ in nodes}):
        first = next((f for f in level if r - f <= 2 * off), r)
        level.setdefault(first, []).append(r)
    one = {r: sum(rs) / len(rs) for rs in level.values() for r in rs}
    return [(z, one[q], b) for z, q, b in nodes]


def _rounded(nodes, lead, off, deep=math.inf):
    """The outline with a rounding between two flanks made one arc, where a coarse mesh gives it as two or three narrow strips. An arc that touches both flanks has only its
    radius left to say, and each corner between the flanks says one: where at least two say the same, to within the misfit, it is a rounding. Not where they lie alike on
    both sides of its middle: so do the corners of a flat with two chamfers, and any such pair suits some arc. (M10 x 1.5 with three corners in its root: 0.217 from each,
    the 0.2165 of the ISO profile.) deep: nor where the arc lies farther than this from the chords the mesh has for it, which the check would refuse."""
    if any(b for _, _, b in nodes):
        return nodes
    n, out = len(nodes), None
    at = lambda i: np.array([nodes[i % n][0] + lead * (i // n), nodes[i % n][1]])
    for i in range(n):
        for m in range(3, n - 1):                               # (the flanks' own ends and at least one corner between them)
            a0, a1, b0, b1 = at(i), at(i + 1), at(i + m), at(i + m + 1)
            da, db = (a1 - a0) / np.linalg.norm(a1 - a0), (b1 - b0) / np.linalg.norm(b1 - b0)
            cross = da[0] * db[1] - da[1] * db[0]
            inner = [at(j) for j in range(i + 1, i + m + 1)]
            if abs(cross) < SIDEWAYS or min(np.linalg.norm(a1 - a0), np.linalg.norm(b1 - b0)) < np.linalg.norm(b0 - a1):
                continue                                        # (two flanks, each longer than what lies between them, at an angle to one another)
            tip = a0 + da * ((b0 - a0)[0] * db[1] - (b0 - a0)[1] * db[0]) / cross
            mid = (db - da) / np.linalg.norm(db - da)           # (from where the flanks would meet towards the arc's centre)
            slant = abs(float(mid[0] * da[1] - mid[1] * da[0]))         # (the arc's radius for each unit its centre lies from there)
            says, side = [], []
            for q in inner:
                v = q - tip
                along, across = float(v @ mid), float(mid[0] * v[1] - mid[1] * v[0])
                # (|v - t mid| = slant t, the nearer of the two circles through q that touch both flanks)
                k = along ** 2 - (1 - slant ** 2) * (along ** 2 + across ** 2)
                if k < 0:
                    continue
                t = (along + math.sqrt(k)) / (1 - slant ** 2)
                foot = tip + da * (da @ (t * mid)), tip + db * (db @ (t * mid))
                if t > 0 and (q - foot[0]) @ da > off and (foot[1] - q) @ db > off:
                    says.append(t)
                    side.append(abs(across))
            if len(says) < 2 or np.ptp(side) <= max(4 * off, 0.1 * max(side)):
                continue
            t = float(np.mean(says))
            c, rad = tip + t * mid, slant * t
            ends = tip + da * (da @ (c - tip)), tip + db * (db @ (c - tip))
            stray = [abs(np.linalg.norm(q - c) - rad) if (q - ends[0]) @ da > 0 and (ends[1] - q) @ db > 0 else min(abs(da[0] * (q - tip)[1] - da[1] * (q - tip)[0]),
                     abs(db[0] * (q - tip)[1] - db[1] * (q - tip)[0])) for q in inner]
            if max(stray) > off or (ends[0] - a0) @ da <= off or (b1 - ends[1]) @ db <= off:
                continue
            on = [e for e in [ends[0]] + [q for q in inner if (q - ends[0]) @ da > 0 and (ends[1] - q) @ db > 0] + [ends[1]]]
            if max(rad - math.sqrt(max(rad ** 2 - (np.linalg.norm(q - p) / 2) ** 2, 0.0)) for p, q in zip(on, on[1:])) > deep:
                continue
            sweep = (math.atan2(*(ends[1] - c)[::-1]) - math.atan2(*(ends[0] - c)[::-1]) + math.pi) % TAU - math.pi
            if out is None:
                out = {}
            out[i] = m, ends, -math.tan(sweep / 4)
            break
    if not out:
        return nodes
    drop = {(i + j) % n for i, (m, _, _) in out.items() for j in range(1, m + 1)}
    new = [nodes[i] for i in range(n) if i not in drop]
    for i, (m, ends, b) in out.items():
        new += [(float(ends[0][0]), float(ends[0][1]), b), (float(ends[1][0]), float(ends[1][1]), 0.0)]
    first = min(z for z, _, _ in nodes)
    return sorted((z - lead * math.floor((z - first) / lead + 1e-12), q, b) for z, q, b in new)


def _outline(s):
    """The outline a thread is built from: its corners as they were read, one radius where they are the same within the misfit, and a rounding as an arc."""
    return _rounded(_levelled(s.nodes, s.off), s.lead, s.off, s.sag)


def _solid(s, z0, z1):
    """The threaded rod between two flats square to the axis (threadplace.py): each flank one face, crest and root true cylinders (cones on a taper) in pieces of less than
    a turn, as a face on a cylinder can't wind round it. Every border is made once and shared by its two faces."""
    if s.ridges:
        from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
        rod = _turned(s, [(z0, 0.0), (z0, s.wall), (z1, s.wall), (z1, 0.0)])
        return _boolean(BRepAlgoAPI_Fuse if s.outside else BRepAlgoAPI_Cut, rod, [_ridge(s, *g) for g in s.ridges], s.top)
    from . import threadplace
    outline = _outline(s)
    # (a rounding found here is kept in one face, and so is one that goes on into a pulled-out end; any other the reader found is built as it always was)
    whole = any(b for _, _, b in outline) and (bool(s.pulls) or not any(b for _, _, b in s.nodes))
    try:
        return threadplace.place(threadplace.Thread(lead=s.lead, profile=outline, z0=z0, z1=z1, hand=int(s.hand), taper=s.k, origin=tuple(s.a),
                                                    axis=tuple(s.d), xdir=tuple(s.x), whole=whole), check=False)[0]
    except threadplace.CantPlace as e:
        raise NotPlaced(str(e)) from e


def _turned(s, outline):
    """A closed outline [(z, r)] turned round the axis."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeRevol
    from OCP.gp import gp_Ax1, gp_Dir, gp_Pnt
    poly = BRepBuilderAPI_MakePolygon()
    for z, r in outline:
        poly.Add(gp_Pnt(*(s.a + z * s.d + r * s.x).tolist()))
    poly.Close()
    return BRepPrimAPI_MakeRevol(BRepBuilderAPI_MakeFace(poly.Wire(), True).Face(), gp_Ax1(gp_Pnt(*s.a), gp_Dir(*s.d))).Shape()


def _scaled(shape, by):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
    from OCP.gp import gp_Pnt, gp_Trsf
    if by == 1.0:
        return shape
    t = gp_Trsf()
    t.SetScale(gp_Pnt(0, 0, 0), by)
    return BRepBuilderAPI_Transform(shape, t, True).Shape()


def _boolean(op, a, tools, size, fuzz=0.0):
    """op on shape a and the tools; size: the radius of what is joined. OpenCascade works to a fixed length, 1e-7, whatever the unit: at a
    part in inches it took 30 s over a join of one, so a small one is joined enlarged (by a power of two: exact) and brought back."""
    from OCP.collections import List_TopoDS_Shape
    by = 2.0 ** max(0, math.ceil(math.log2(JOIN_SIZE / size)))
    a, tools, fuzz = _scaled(a, by), [_scaled(t, by) for t in tools], fuzz * by
    o, one, more = op(), List_TopoDS_Shape(), List_TopoDS_Shape()
    one.Append(a)
    for t in tools:
        more.Append(t)
    o.SetArguments(one)
    o.SetTools(more)
    if fuzz:
        o.SetFuzzyValue(fuzz)
    o.Build()
    if not o.IsDone() or o.Shape().IsNull():
        raise NotPlaced("OpenCascade couldn't join it")
    return _scaled(o.Shape(), 1 / by)


def _cone_shape(s, line, free=None):
    """What a chamfer cuts away: outside of a bolt's cone, inside of a nut's, run on past both ends of the cone, past a nut's wide end as far as it is free (_free)."""
    (z0, r0, z1, r1), far = line, s.reach + s.lead
    slope = (r1 - r0) / (z1 - z0)
    big = 1 if slope > 0 else -1
    zs, rs, zb, rb = (z0, r0, z1, r1) if slope > 0 else (z1, r1, z0, r0)        # (its small and its big end)
    more = PAST * s.lead
    if s.outside:
        d = min(more, rs / 2 / abs(slope))
        zs, rs, zb, rb = zs - big * d, rs - d * abs(slope), zb + big * more, rb + more * abs(slope)
        return _turned(s, [(zs, rs), (zb, rb), (zb, max(far, rb) + more), (zs, max(far, rb) + more)])
    d = min(more, (rs - s.floor / 2) / abs(slope))
    zs, rs = zs - big * d, rs - d * abs(slope)
    ends = [(zb + big * more, rb + more * abs(slope))] if free is None else [(zb, rb)] + ([(zb, free)] if 0 < free < rb else []) + ([(zb + big * more, free)] if free else [])
    return _turned(s, [(zs, 0.0), (zs, rs)] + ends + [(ends[-1][0], 0.0)])


def _pulled_end(s, pull, z0, z1):
    """The end of a bolt's thread the tool was pulled out of: a rod as thick as the crest between two heights, cut by the grooves on their way out."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    tip = max(q for _, q, _ in s.nodes)
    deep = tip - min([q for _, q, _ in s.nodes] + [q for line in _grooves(s) for _, q in line])
    run_on = lambda p, q: (p[0] + (q[0] - p[0]) * (tip + deep / 4 - p[1]) / (q[1] - p[1]), tip + deep / 4)
    tools, outline = [], _outline(s)
    lines = _grooves(s, outline) if any(b for _, _, b in outline) else [None] * len(pull.grooves)
    for (line, _, gone, move, amount), drawn in zip(pull.grooves, lines):
        line = [(h, tip if i in (0, len(line) - 1) else q, *b) for i, (h, q, *b) in enumerate(drawn or line)]
        line = [run_on(line[1], line[0])] + line[1:-1] + [run_on(line[-2], line[-1])]       # (past the crest, or its edge would lie on the rod)
        # (it begins where no part of the outline has come up to the rod yet)
        start = pull.up * (pull.at - (max(line)[0] if pull.up > 0 else min(line)[0])) * TAU / s.lead - 0.1
        u = sorted((pull.up * start, pull.up * gone))
        tools.append(_screwed(s, line, *u, lambda h, q, U, m=move, f=amount: m.node(h, q, f(pull.up * np.asarray(U)))))
    rod = _turned(s, [(z0, 0.0), (z0, tip), (z1, tip), (z1, 0.0)])
    return _boolean(BRepAlgoAPI_Cut, rod, tools, s.top)


def _runout_shape(s, line):
    """What a run-out adds to a bolt's thread, or keeps of the material round a nut's: a solid cone up to the thread's end, run on a little into the thread
    beyond where the cone meets the root (a nut's: the crest of what cuts it)."""
    (z0, r0, z1, r1) = line
    slope = (r1 - r0) / (z1 - z0)
    more = PAST * s.lead
    if s.outside:
        big_last = slope > 0
        zb, rb, zs, rs = (z1, r1, z0, r0) if big_last else (z0, r0, z1, r1)
        rb = s.top if abs(rb - s.top) <= 2 * s.off else rb              # (the shank's own radius, where the crest has been given it)
        # (right into the core: where the mesh shows its small end, the groove may have hidden the rest of it)
        d = max((rs - (min(q for _, q, _ in s.nodes) + s.core) / 2) / abs(slope), 0.0)
        zs, rs = (zs - d, rs - d * abs(slope)) if big_last else (zs + d, rs - d * abs(slope))
        return _turned(s, [(zs, 0.0), (zs, rs), (zb, rb), (zb, 0.0)])
    small_last = slope < 0
    zs, rs, zb, rb = (z1, r1, z0, r0) if small_last else (z0, r0, z1, r1)       # (its small end is the thread's end)
    rs = s.floor if abs(rs - s.floor) <= 2 * s.off else rs
    zb, rb = (zb - more, rb + more * abs(slope)) if small_last else (zb + more, rb + more * abs(slope))
    zo, far = zs + (more if small_last else -more), max(rb, s.reach) + s.lead
    return _turned(s, [(zo, rs), (zs, rs), (zb, rb), (zb, far), (zo, far)])


def _steadied(s, rest):
    """The axis and the radii of the plain part's own cylinders where the thread's are the same within its misfit: a shank and a crest
    drawn as one cylinder would otherwise pass each other by a hair, and a join cuts slivers there."""
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Cylinder
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    ex, best = TopExp_Explorer(rest, TopAbs_FACE), []
    while ex.More():
        f = BRepAdaptor_Surface(TopoDS.Face(ex.Current()))
        ex.Next()
        if f.GetType() != GeomAbs_Cylinder:
            continue
        c = f.Cylinder()
        ax = c.Axis()
        d = np.array([ax.Direction().X(), ax.Direction().Y(), ax.Direction().Z()])
        p = np.array([ax.Location().X(), ax.Location().Y(), ax.Location().Z()]) - s.a
        side = p - (p @ s.d) * s.d
        if np.linalg.norm(np.cross(d, s.d)) <= SQUARE and np.linalg.norm(side) <= 2 * s.off:
            best.append((abs(c.Radius() - s.top), c.Radius(), side))
    if best:
        s.a = s.a + min(best, key=lambda b: b[0])[2]
        for i, (z, r, b) in enumerate(s.nodes if not s.k else []):
            hit = min((q for _, q, _ in best), key=lambda q: abs(q - r))
            if abs(hit - r) <= 2 * s.off:
                s.nodes[i] = (z, hit, b)
                s.top, s.floor = (hit if abs(r - s.top) <= 2 * s.off else s.top), (hit if abs(r - s.floor) <= 2 * s.off else s.floor)
        # (and a cone that ends on such a wall ends on it exactly: a countersink read as 5.399997 beside a bore of 5.4 left a ring that wide between them)
        near = lambda r: min((q for _, q, _ in best), key=lambda q: abs(q - r))
        own = lambda r: near(r) if abs(near(r) - r) <= 2 * s.off else r
        s.cones, s.runouts = ([(z0, own(r0), z1, own(r1)) for z0, r0, z1, r1 in lines] for lines in (s.cones, s.runouts))
        if s.wall:
            hit = min((q for _, q, _ in best), key=lambda q: abs(q - s.wall))
            s.wall = hit if abs(hit - s.wall) <= 2 * s.off else s.wall
        if s.plain:
            hit = min((q for _, q, _ in best), key=lambda q: abs(q - s.plain))
            s.plain = hit if abs(hit - s.plain) <= 2 * s.off else s.plain


def _joined(rest, seats):
    """The plain part with its threads: a bolt's fused on, a nut's cut out."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
    shape = rest
    for s in seats:
        if rest is not None:
            _steadied(s, rest)
        past = PAST * s.lead
        z0, z1 = s.z
        cones = [_cone_shape(s, c, f) for c, f in zip(s.cones, s.free or [None] * len(s.cones))]
        if s.outside:
            more = []
            if s.pulls and not s.plain:
                whole = [z0, z1]                # (the thread is whole up to where the tool starts to leave it)
                for e in s.pulls:
                    more.append(_pulled_end(s, e, *((e.at, z1) if e.up > 0 else (z0, e.at))))
                    whole[e.up > 0] = e.at
                if whole[1] - whole[0] < s.lead / 2:
                    raise NotPlaced("its tool is pulled out over all of its length")
                t = _solid(s, *whole)
            else:
                t = _solid(s, z0, z1) if not s.plain else _turned(s, [(z0, 0.0), (z0, s.plain), (z1, s.plain), (z1, 0.0)])
            if s.runouts and not s.plain:
                t = _boolean(BRepAlgoAPI_Fuse, t, [_runout_shape(s, l) for l in s.runouts], s.top, s.off)
            if s.bore:
                cones.append(_turned(s, [(z0 - past, 0.0), (z0 - past, s.bore), (z1 + past, s.bore), (z1 + past, 0.0)]))
            if cones:
                t = _boolean(BRepAlgoAPI_Cut, t, cones, s.top)
                more = [_boolean(BRepAlgoAPI_Cut, m, cones, s.top) for m in more]
            if shape is None and more:
                t, more = _boolean(BRepAlgoAPI_Fuse, t, more, s.top, s.off), []
            shape = t if shape is None else _boolean(BRepAlgoAPI_Fuse, shape, [t] + more, s.top, s.off)
        else:
            z0, z1 = z0 - past * s.open[0], z1 + past * s.open[1]
            t = _solid(s, z0, z1) if not s.plain else _turned(s, [(z0, 0.0), (z0, s.plain), (z1, s.plain), (z1, 0.0)])
            if s.runouts and not s.plain:
                t = _boolean(BRepAlgoAPI_Cut, t, [_runout_shape(s, l) for l in s.runouts], s.top, s.off)
            # (at a closed end the cutter and what filled the hole end on one plane, but for the misfit: held to nothing, OpenCascade cut nothing at all in six turns of ten)
            shape = _boolean(BRepAlgoAPI_Cut, shape, [t] + cones, s.top, 0.0 if all(s.open) else s.off)
    return _tidied(shape, seats)


def _tidied(shape, seats):
    """The solid with the faces that a join left in two on one surface made one, so that no seam runs over a flat. The thread's own edges are kept, but for those between two
    flats: merged, a crest's pieces would become one face that winds round its cylinder."""
    from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface
    from OCP.collections import IndexedDataMap_TopoDS_Shape_List_TopoDS_Shape_TopTools_ShapeMapHasher as Map
    from OCP.GeomAbs import GeomAbs_Plane
    from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE
    from OCP.TopExp import TopExp
    from OCP.TopoDS import TopoDS
    if any(s.k for s in seats):
        # (a tapered thread that went through the merging can't be cut along its axis any more once it is saved and read back: the cut gives the whole part or nothing)
        return shape
    one, faces = ShapeUpgrade_UnifySameDomain(shape, True, True, False), Map()
    TopExp.MapShapesAndAncestors_s(shape, TopAbs_EDGE, TopAbs_FACE, faces)
    for i in range(1, faces.Extent() + 1):
        if all(BRepAdaptor_Surface(TopoDS.Face(f)).GetType() == GeomAbs_Plane for f in faces.FindFromIndex(i)):
            continue
        c = BRepAdaptor_Curve(TopoDS.Edge(faces.FindKey(i)))
        P = np.array([c.Value(c.FirstParameter() + f * (c.LastParameter() - c.FirstParameter())).Coord() for f in (0, 0.25, 0.5, 0.75, 1)])
        for s in seats:
            z, r = (P - s.a) @ s.d, np.linalg.norm(np.cross(P - s.a, s.d), axis=1)
            if ((z > s.z[0] - 2 * s.off) & (z < s.z[1] + 2 * s.off) & (r < s.top + 2 * s.off) & (r > s.floor - 2 * s.off)).all():
                one.KeepShape(faces.FindKey(i))
                break
    one.Build()
    return one.Shape()


def _loose(s, tol):
    """How far a thread's solid and its mesh may stand apart: _confirmed."""
    return max(s.sag + s.off, min(tol, SHALLOW * (max(q for _, q, _ in s.nodes) - min(q for _, q, _ in s.nodes))))


@contextlib.contextmanager
def _by_formula():
    """A placed thread's faces are measured by their own formula (mmm/screwlook.py), whatever the usual way does with a thread's: OpenCascade's triangles on them stood
    0.03 off a face that was right to 0.001, and a good bolt was refused."""
    from mmm import screwlook
    was = screwlook.ON
    screwlook.ON = True
    try:
        yield
    finally:
        screwlook.ON = was
        screwlook._KEPT[:] = None, None


@_by_formula()
def _sound_once_mended(shape, out, name, verify):
    """The check of the saved file (stepio.verify_step's dict), the solid mended first where only that is wrong which its curves' drawing decides: a whole bolt
    was thrown away over a curve 0.00000000007 off its edge. Mended on a copy, and only a sound file is taken."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
    from OCP.BRepLib import BRepLib

    from mmm import cad
    first = verify()
    if first.get("valid") and first.get("sound"):
        return shape, first

    def same(s):
        s = BRepBuilderAPI_Copy(s).Shape()
        BRepLib.SameParameter_s(s, 1e-7, True)
        return s
    for mend in (same, lambda s: cad.redraw_after(s, 1e-7, 1e-6)):
        try:
            other = mend(shape)
        except Exception as e:
            faults.caught(e)
            continue
        if stepio.is_valid(other) and abs(stepio.volume(other) - stepio.volume(shape)) <= 1e-6 * abs(stepio.volume(shape)):
            stepio.write_step(other, str(out), name)
            check = verify()
            if check.get("valid") and check.get("sound"):
                return other, check
    return shape, first


def _inside_cone(P, s, line):
    """How far places lie inside a chamfer's cone, square to it (less than nothing: outside), and how far they are from the axis."""
    z0, r0, z1, r1 = line
    z, r, slope = (P - s.a) @ s.d, np.linalg.norm(np.cross(P - s.a, s.d), axis=1), (r1 - r0) / (z1 - z0)
    return (r0 + slope * (z - z0) - r) / math.hypot(1, slope), r


def _flats(mesh, s):
    """The triangles of the mesh that are flats of the thread's chamfers, for each (the seat, the cone, which): all three corners on the cone within the thread's misfit, and
    not all at one height. (The end of a bolt is drawn with triangles from rim to rim: those have their corners on the cone too.)"""
    z, rows = ((mesh.pts - s.a) @ s.d)[mesh.tris], []
    for line in s.cones:
        near = np.abs(_inside_cone(mesh.pts, s, line)[0])[mesh.tris].max(1) <= s.off
        rows.append((s, line, near & (z.min(1) >= line[0] - s.off) & (z.max(1) <= line[2] + s.off) & (np.ptp(z, axis=1) > 2 * s.off)))
    return rows


def _chord(P, tri, solid, flats):
    """How far the places P of the mesh (tri: their triangles) lie inside the cone of the chamfer they are a flat of; 0 on any other triangle, and where the solid's place
    beside it isn't the farther of the two from the axis. A flat has its corners on the cone and its middle inside it, and that much is the mesh's doing: two flats 23
    degrees wide at a bolt's tip stood 0.044 inside a cone that held every corner to 0.0001, and the bolt was refused for them."""
    out = np.zeros(len(P))
    for s, line, mine in flats:
        k = np.nonzero(mine[tri])[0]
        gap, r = _inside_cone(P[k], s, line)
        out[k] = np.where(_inside_cone(solid[k], s, line)[1] >= r, np.maximum(gap, 0.0), 0.0)
    return out


def _on_cone(P, s, line):
    """The places P of a chamfer's flats carried out to its cone, square to it: those that land between its two rims, where a solid with that chamfer has it. (The solid's place
    nearest to a flat's middle needn't be on the chamfer. 24 flats round an M8's tip stand 0.02 inside their cone, and close to the end the end face is nearer: it stood 0.018
    off the cone where a chamfer 5% too steep stood 0.020, and the right bolt was refused.)"""
    z0, r0, z1, r1 = line
    slope, out = (r1 - r0) / (z1 - z0), P - s.a
    out = out - np.outer(out @ s.d, s.d)
    out /= np.maximum(np.linalg.norm(out, axis=1), 1e-300)[:, None]
    C = P + (_inside_cone(P, s, line)[0] / math.hypot(1, slope))[:, None] * (out - slope * s.d)
    z = (C - s.a) @ s.d
    return C[(z >= z0) & (z <= z1)]


def _spread(V, F, n, rng, which=False):
    """n points spread evenly over triangles, and the corners. which: and the triangle of each point, -1 for a corner."""
    T = V[F]
    area = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
    i = rng.choice(len(F), n, p=area / area.sum())
    P = np.vstack([np.einsum("ij,ijk->ik", rng.dirichlet((1, 1, 1), n), T[i]), V[np.unique(F)]])
    return P if not which else (P, np.r_[i, np.full(len(P) - n, -1)])


def _foot(P, V, T):
    """The place under each point P on the plane of its triangle T (corners in V)."""
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-300)[:, None]
    return P - np.einsum("ij,ij->i", P - V[T[:, 0]], n)[:, None] * n


def _unmoved(TV, TF, rest, seats, fine):
    """NotPlaced unless, away from the threads, the joined solid (its triangles TV, TF, within fine of it) is the plain part's own, both ways. That part was judged
    against the mesh already; whatever a join did to it besides has no business there, however well its corners fit."""
    from mmm import fidelity
    PV, PF, _ = fidelity.tessellate(rest, fine)
    PV, PF = np.asarray(PV), np.asarray(PF)
    rng = np.random.default_rng(0)
    size = float(np.linalg.norm(np.ptp(PV, axis=0)))
    for (A, B), (C, D), what in (((TV, TF), (PV, PF), "has something that the part without its threads hasn't"), ((PV, PF), (TV, TF), "lacks something of the part without its threads")):
        P = _spread(A, B, SPREAD, rng)
        away = np.ones(len(P), bool)
        # (a small stray cut is found by its own corners, which are among the points)
        for s in seats:
            z, r = (P - s.a) @ s.d, np.linalg.norm(np.cross(P - s.a, s.d), axis=1)
            away &= ~((z >= s.z[0] - 4 * fine - 2 * s.off) & (z <= s.z[1] + 4 * fine + 2 * s.off) & (r <= s.reach + 4 * fine))
        if not away.any():
            continue
        off = fidelity.Surface(C, D, max(size / 200, 16 * fine), rng).nearest(P[away])[0]
        if off.max() > 3 * fine:
            i = int(off.argmax())
            raise NotPlaced(f"the joined solid {what}, {off[i]:.3g} deep near " + "({:.4g}, {:.4g}, {:.4g})".format(*P[away][i]))


def _loosest(shape, s):
    """The widest gap any edge round a thread may have, by the tolerance it carries."""
    from OCP.BRep import BRep_Tool
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    ex, worst = TopExp_Explorer(shape, TopAbs_EDGE), 0.0
    while ex.More():
        e = TopoDS.Edge(ex.Current())
        ex.Next()
        t = BRep_Tool.Tolerance_s(e)
        if t <= worst or BRep_Tool.Degenerated_s(e):
            continue
        c = BRepAdaptor_Curve(e)
        P = np.array([c.Value(c.FirstParameter() + f * (c.LastParameter() - c.FirstParameter())).Coord() for f in (0, 0.25, 0.5, 0.75, 1)]) - s.a
        z, r = P @ s.d, np.linalg.norm(np.cross(P, s.d), axis=1)
        if ((z > s.z[0] - s.lead / 4) & (z < s.z[1] + s.lead / 4) & (r < s.reach)).any():
            worst = t
    return worst


@_by_formula()
def _cuts(path, mesh, seats, tol):
    """NotPlaced unless the saved file can be cut lengthwise through each thread: half of what lies round it, held against the same half of the mesh. A solid can
    be valid, closed and of the right volume and still give the whole part back, or nothing, when it is cut (both tapered pipe threads once)."""
    import manifold3d as m3
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    from OCP.gp import gp_Pnt, gp_Trsf
    shape, whole = stepio.read_step(str(path)), _as_manifold(mesh.pts, mesh.tris)
    for s in seats:
        # (an edge that may gap by more than the thread itself may be off is a hole waiting to open: a fillet that ends at a thread left one of 0.148, told as sound)
        gap = _loosest(shape, s)
        if gap > _loose(s, tol):
            raise NotPlaced(f"an edge at its thread may gap by {gap:.3g}")
        wide, (z0, z1) = 2 * s.reach, (s.z[0] - s.lead / 3, s.z[1] + s.lead / 3)
        corner, box = (-wide, 0.0, z0), (2 * wide, wide, z1 - z0)
        # (one plane may meet the solid unluckily, so two of three must come out right; the pipe threads failed at every angle)
        right = 0
        for turn in (0.3, 1.4, 2.5):                        # (radians from the thread's own x)
            x, y = math.cos(turn) * s.x + math.sin(turn) * s.y, -math.sin(turn) * s.x + math.cos(turn) * s.y
            M = np.c_[x, y, s.d, s.a]
            T = gp_Trsf()
            T.SetValues(*M.ravel().tolist())
            half = BRepBuilderAPI_Transform(BRepPrimAPI_MakeBox(gp_Pnt(*corner), *box).Shape(), T, True).Shape()
            got = stepio.volume(_boolean(BRepAlgoAPI_Common, shape, [half], s.top))
            want = (whole ^ m3.Manifold.cube(box).translate(corner).transform(M)).volume()
            room = HALF_ROOM * max(want, 1e-300) + 2 * float(mesh.tarea[s.tris].sum()) * (s.off + s.sag)
            right += abs(got - want) <= room
            if right == 2:
                break
            if abs(got - want) > room:
                wrong = got, want
        if right < 2:
            got, want = wrong
            raise NotPlaced(f"the saved file can't be cut through its thread: half of it holds {got:.4g} where the mesh's holds {want:.4g}")


@_by_formula()
def _confirmed(shape, mesh, seats, tol, rounder=0.0, file=None, rest_good=True, rest=None, figures=None):
    """The worst distances (mesh to solid, solid to mesh); NotPlaced where the solid doesn't follow the mesh to within tol. rounder: by how
    much more the plain part's solid holds than its mesh (a coarse mesh's flats cut its round walls short). file: the corners of the file
    itself, where the mesh is a mended one: nothing of it may be lost. rest_good: whether the plain part follows its mesh; where it doesn't, its own
    verdict says so, and only the threads are asked here."""
    from mmm import fidelity
    if not stepio.is_valid(shape):
        raise NotPlaced("the joined solid is not valid")
    V, F = mesh.pts, mesh.tris
    zone = np.logical_or.reduce([s.tris for s in seats])
    sag = max(s.sag for s in seats)
    T = V[F]
    inside = float(np.einsum("ij,ij->i", T[:, 0], np.cross(T[:, 1], T[:, 2])).sum() / 6)
    room = float(mesh.tarea.sum()) * tol / 10 + float(mesh.tarea[zone].sum()) * (max(s.off for s in seats) + sag)
    got = stepio.volume(shape)
    if abs(got - inside - rounder) > room:
        raise NotPlaced(f"the joined solid holds {got:.6g} where the mesh holds {inside:.6g}")
    # (on a thread both ways are allowed what the mesh itself stands off it: its flats' height, and the misfit of its corners. Or the part's own tolerance, but no
    # more of it than a small share of the thread's depth: that tolerance grows with the part, and on a plate 450 wide it hid a flat filed 0.2 deep into an M4)
    loose = max(_loose(s, tol) for s in seats)
    fine = min(tol, loose) / 4
    TV, TF, _ = fidelity.tessellate(shape, fine)
    TV, TF = np.asarray(TV), np.asarray(TF)
    rng = np.random.default_rng(0)
    made, was = (fidelity.Surface(p, t, 4 * tol, rng) for p, t in ((TV, TF), (V, F)))
    if rest is not None:
        _unmoved(TV, TF, rest, seats, fine)
    # (a flat cut square to the axis leaves the thread's own end by as far as one flat climbs: a square thread's flank is there or it isn't)
    rim = lambda P: np.max([np.where(np.min(np.abs((P - s.a) @ s.d - np.reshape(s.z, (2, 1))), axis=0) <= 2 * s.off, s.rise, 0.0)
                            * (np.linalg.norm(np.cross(P - s.a, s.d), axis=1) <= s.top + loose) for s in seats], axis=0)
    own = np.zeros(len(V), bool)
    own[F[zone]] = True
    # (points spread over the thread's own triangles too: a surface can pass through every corner and stand off between them)
    Q, tri = _spread(V, F[zone], SPREAD, rng, True)
    tri = np.r_[np.full(len(V), -1), np.where(tri < 0, -1, np.nonzero(zone)[0][tri])]
    V, own = np.vstack([V, Q]), np.r_[own, np.ones(len(Q), bool)]
    off, hit = made.nearest(V)
    flats = [f for s in seats for f in _flats(mesh, s)]
    between = tri >= 0
    chord = np.zeros(len(V))
    solid = _foot(V[between], TV, TF[hit[between]])
    chord[between] = _chord(V[between], tri[between], solid, flats)
    for s, line, mine in flats:
        # (where the mesh has a flat of a chamfer, it says where that cone is far closer than a coarse thread's limit does: a cone 5% too steep stood 0.023 off, for 0.028)
        C = _on_cone(V[between][mine[tri[between]]], s, line)
        if len(C) and np.quantile(made.nearest(C)[0], MISFIT) > s.off + fine:
            raise NotPlaced("a chamfer of the joined solid isn't where the mesh has it")
    if not rest_good:
        off = np.where(own, off, 0.0)
    at = lambda p: "({:.4g}, {:.4g}, {:.4g})".format(*p)
    # (the other way only at the threads: away from them the plain part's own conversion was judged, by rules that know a coarse mesh)
    if file is not None and rest_good:
        lost = made.nearest(file)[0]
        i = int((lost - rim(file)).argmax())
        if lost[i] - rim(file[i:i + 1])[0] > max(tol, loose) + tol / 4:
            raise NotPlaced(f"a corner of the file stands {lost[i]:.3g} off the joined solid near {at(file[i])}")
    TV = _spread(TV, TF, SPREAD, rng)
    rel = [(np.abs((TV - s.a) @ s.d - sum(s.z) / 2) <= (s.z[1] - s.z[0]) / 2 + loose) & (np.linalg.norm(np.cross(TV - s.a, s.d), axis=1) <= s.top + loose) for s in seats]
    TV = TV[np.logical_or.reduce(rel)]
    round_, hit = was.nearest(TV)
    chord_ = _chord(_foot(TV, mesh.pts, F[hit]), hit, TV, flats)
    there, back = float(off.max()), float(round_.max())
    past = off - np.where(own, loose + rim(V) + fine + chord, tol + tol / 4)
    if past.max() > 0:
        i = int(past.argmax())
        raise NotPlaced(f"the mesh stands {off[i]:.3g} off the joined solid near {at(V[i])}")
    past = round_ - loose - rim(TV) - fine - chord_
    if past.max() > 0:
        i = int(past.argmax())
        raise NotPlaced(f"the joined solid stands {round_[i]:.3g} off the mesh near {at(TV[i])}, where {loose + fine:.3g} is allowed")
    if figures is not None:         # (the verdict's own, mmm/fidelity.py: the shares of the mesh within tol and twice tol of the solid, and the 99%)
        figures.update(within=float(np.mean(off <= tol)), within2=float(np.mean(off <= 2 * tol)), p99=float(np.quantile(off, 0.99)), wrong_way=0.0)
    return there, back


class _Through:
    """A report that hands everything on, its stages squeezed into the share share[0] to share[1] of the whole progress: each conversion of a try counts from 0 to 1,
    and the bar stood still at the first one's end until the next one had come as far."""

    def __init__(self, report, share=(0.0, 1.0)):
        self._report, self._share = report, share

    def stage(self, name, lo, hi):
        a, b = self._share
        self._report.stage(name, a + (b - a) * lo, a + (b - a) * hi)

    def step(self, name, a, b):
        lo, hi = self._report._window
        self.stage(name, lo + a * (hi - lo), lo + b * (hi - lo))

    def __getattr__(self, name):
        return getattr(self._report, name)


class _Quiet(_Through):
    """The report, without the result of a conversion that is only a step of this one. What it warns of that names its record of faults is held (held): that record lies in
    a folder that is thrown away."""

    def __init__(self, report, share):
        super().__init__(report, share)
        self.held = []

    def result(self, res):
        pass

    def warn(self, m, *a):
        if ".faults.json" in str(m):
            self.held.append(str(m))
        else:
            self._report.warn(m, *a)


class _Counted(_Through):
    """The report of the usual way after a try that failed: its result's seconds count that try too. That way starts its own clock, and a part of 799 seconds
    was told as one of 389."""

    def __init__(self, report, spent):
        super().__init__(report, (_so_far(report), 1.0))
        self._spent = spent

    def result(self, res):
        if res.get("seconds") is not None:
            res["seconds"] = round(res["seconds"] + self._spent, 2)         # (in the result itself, which the usual way returns as well)
        self._report.result(res)


def _so_far(report):
    """How far the progress has come: what follows goes on from there."""
    return float(getattr(report, "_p", 0.0))


def _told(thread, tris, mesh, unit, seats=()):
    """The thread in words: by the reader's numbers and its seats' ends, or as the search gave it."""
    from . import threadnames
    got = getattr(thread, "read", None)
    if got is None or not seats:
        return threadnames.of_model(thread, mesh.pts[np.unique(mesh.tris[tris])], unit)
    t = threadnames.of_read(got, unit)
    # (from end to end, its chamfers too: a chamfered thread was told 5.73 long for 6.5)
    at = [float((s.a + z * s.d) @ got.d) for s in seats for z in s.z]
    t.ends = (min(at), max(at))
    t.length = t.ends[1] - t.ends[0]
    return threadnames.told(t)


def _plain(seats, rest, real, tol):
    """The part with a plain rod or hole for each thread: only once the threads themselves were confirmed (real), so what stands in their
    place is known to be all that differs."""
    for s in seats:
        s.plain = s.told.plain_diameter / 2 if not s.ridges else s.wall
        # (the size's own diameter must leave the wall round a hole, and cover what holds a bolt's part together)
        if not (s.core <= s.plain <= s.reach if s.outside else s.core < s.plain < s.reach):
            raise NotPlaced("no plain rod or hole of its size fits there")
    shape = _joined(rest, seats)
    ring = sum(math.pi * (max(s.top, s.plain) ** 2 - min(s.floor, s.plain) ** 2) * (s.z[1] - s.z[0] + 2 * s.lead) for s in seats)
    if not stepio.is_valid(shape) or abs(stepio.volume(shape) - stepio.volume(real)) > ring:
        raise NotPlaced("the plain rod or hole didn't join")
    return shape


def convert(path, out, quality, report, usual, base=None):
    """The file at path converted into the STEP file out: its result dict. usual(path, out, report, base): the engine as it is, which does
    all of it where no thread is found or a thread can't be placed. base: the settings it was given (pipeline.Options), or None."""
    _watch.update(on=True, known=None, front=None)
    t0 = time.time()
    try:
        return usual(path, out, report, base)
    except Found as e:
        found = e.args
    finally:
        _watch["on"] = False
    try:
        try:
            res = _placed(path, out, quality, report, usual, base, t0, *found)
        except Exception as e:      # (whatever goes wrong in here, the part still has today's way)
            faults.caught(e)
            report.log(f"The threads were not placed ({type(e).__name__}: {e}). The part is converted the usual way")
            res = None
        return res if res is not None else usual(path, out, _Counted(report, time.time() - t0), base)
    finally:
        _watch.update(known=None, front=None)


@contextlib.contextmanager
def _as_the_file(case):
    """The plain part is no file anybody wrote. While it is converted, the user's own file says how its numbers were written and by what program, as it does for each
    part of a split 3MF: a mesh of three decimals was read as one of 32-bit numbers, and the tools for its kind were left off. A split project's part has both held
    already."""
    from . import booking
    from mmm import precision
    if booking.handed() is not None:
        yield
        return
    was = list(precision._FILE)
    precision.set_file(precision.file_writer(), pin=True)
    booking.hand(None if case is None else {"file": case.as_dict(), "object": None})
    try:
        yield
    finally:
        booking.hand(None)
        precision._FILE[:] = was


def _placed(path, out, quality, report, usual, base, t0, mesh, tris, found):
    """convert, once the front has found threads on the file's one body (its mended mesh, all its triangles, threads.find's answer). None: not placed."""
    from . import features, merged, threadnames
    from mmm import meshio, pipeline, precision, threemf
    _, _, info, route = _watch["front"]
    base = copy.copy(base or pipeline.Options())
    name = base.product_name or os.path.splitext(os.path.basename(path))[0]
    asked = threadnames.wanted(base)
    inner = copy.copy(base)
    inner.preview, inner.product_name, inner.threads = None, name, "real"       # (the preview shows the whole part, made below)
    begun, figures = _so_far(report), {}
    plain_end = begun + PLAIN_PART * (1.0 - begun)
    writer, left, quiet, record = precision.file_writer(), None, _Quiet(report, (begun, plain_end)), None
    plate = str(path).lower().endswith(merged.PLATE_FORMATS)
    if plate:
        V, F, _ = merged._plate(path)
        left = merged._PLATE_LEFT[0]
        if base.unit != "mm":
            report.log("3MF files carry their own unit, so the STEP file is in millimeters")
        # (its numbers are mm by now; the plain part goes on as an STL, which would be taken for the setting's unit)
        base.unit, base.stated_unit, inner.unit, inner.stated_unit = "mm", True, "mm", True
    else:
        V, F = features.load_stl(path)
    # (a 32-bit file's corners go into an STL as they are; any other's are rounded there. The copy's corners are still to be joined, as any file's are: where the cut and a
    # face of the part lie on one height they leave steps of a millionth)
    exact = plate or meshio.is_exact(path) or writer is not None and not writer.values32
    write = (lambda *a: merged._write_exact(*a, head=meshio.COPY_HEAD)) if exact else merged._write_stl
    stepio.set_model_unit(base.unit)
    size = lambda V, F: (float(np.einsum("ij,ij->i", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum() / 6),
                         float(np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1).sum() / 2))
    if not all(abs(a - b) <= SAME * abs(b) for a, b in zip(size(mesh.pts, tris), size(V, F))):
        report.log("The threads were not placed: the mesh needed more mending than its corners joined. The part is converted the usual way")
        return None
    t_found = time.time() - t0
    inner.whole_size = max(base.whole_size, float(np.linalg.norm(np.ptp(mesh.pts, axis=0))))
    seats, told, res, placed = [], [], None, 0
    folder = tempfile.mkdtemp(prefix="placed_")
    try:
        for thread, facets in found:
            on, mine = np.concatenate([mesh.ftris[f] for f in facets]), []
            try:
                thread, on, bulges = _numbers(mesh, thread, facets)
                mine = _seats(mesh, thread, on, bulges)
                seats += mine
                placed += 1
            except NotPlaced as e:
                report.log(f"A thread (lead {thread.lead:.4g}) can't be placed from its numbers: {e}. It is converted the usual way")
            except Exception as e:  # (one thread's trouble is not the others')
                faults.caught(e)
                report.log(f"A thread (lead {thread.lead:.4g}) can't be placed ({type(e).__name__}: {e}). It is converted the usual way")
                mine = []
            if not (thread.swept or thread.curves):
                told.append(_told(thread, on, mesh, base.unit, mine))
                for seat in mine:
                    seat.told = told[-1]
        if not seats:
            return None
        m = _as_manifold(mesh.pts, tris)
        threadnames.say(told, report)
        report.log("Taking " + ("the thread" if placed == 1 else f"{placed} threads") + " out, to place " + ("it" if placed == 1 else "them")
                   + " from the numbers and convert the rest of the part without")
        for s in seats:
            for e in s.pulls:
                report.log(f"The groove ends in the shank at the thread's {'upper' if e.up > 0 else 'lower'} end: {e.grooves[0][3].words}")
            m = _emptied(m, s)
        t1 = time.time()
        rest, rest_good = None, True
        if not m.is_empty():
            q = m.to_mesh64()
            plain, made = os.path.join(folder, "plain.stl"), os.path.join(folder, "plain.step")
            write(plain, np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts).astype(np.int64))
            with _as_the_file(getattr(route, "file_case", None)):
                res = usual(plain, made, quiet, inner)
            if res.get("faults_file"):
                with open(res["faults_file"], encoding="utf-8") as fh:
                    record = json.load(fh)
            # (a part that is poor for something else is as poor with its threads placed, and the result says so. It must be sound)
            rest_good = merged.exit_code(res) == merged.EXIT_DONE
            if not rest_good and (merged.exit_code(res) != merged.EXIT_POOR or not (res.get("valid") and res.get("sound"))):
                raise NotPlaced("the part without its threads didn't convert well")
            rest = stepio.read_step(made)
        t2 = time.time()
        report.stage("Placing the thread" + ("s" if placed > 1 else ""), plain_end, 1.0)
        shape = _joined(rest, seats)
        report.progress(0.2)
        t3 = time.time()
        diag = float(np.linalg.norm(V.max(0) - V.min(0)))
        tol = base.tolerance or max(pipeline.auto_tolerance(diag, "cad", quality), merged.JUDGE_FLOOR)
        there, back = _confirmed(shape, mesh, seats, tol, stepio.volume(rest) - m.volume() if rest is not None else 0.0, V, rest_good, rest, figures)
        report.progress(0.5)
        if asked == "plain":
            shape = _plain(seats, rest, shape, tol)
            for s in seats:
                threadnames.gave(s.told, 2 * s.plain)
        stepio.write_step(shape, str(out), name)
        mesh_volume = size(mesh.pts, tris)[0]
        shape, check = _sound_once_mended(shape, out, name, lambda: stepio.verify_step(str(out), expected_solids=1,
                                                                                       mesh_volume=mesh_volume if asked != "plain" else stepio.volume(shape)))
        if asked != "plain":
            report.progress(0.7)
            _cuts(str(out), mesh, seats, tol)
        report.progress(0.9)
        if not (check.get("valid") and check.get("sound")):
            raise NotPlaced(" ".join(["the saved file is not sound."] + [i["message"] for i in check["issues"]][:2]).rstrip("."))
        if base.preview:
            stepio.export_preview(shape, base.preview, diag)
        t4 = time.time()
    except NotPlaced as e:
        report.log(f"The threads were not placed: {e}. The part is converted the usual way")
        return None
    except Exception as e:
        faults.caught(e)
        report.log(f"The threads were not placed ({type(e).__name__}: {e}). The part is converted the usual way")
        return None
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    st = stepio.shape_stats(shape)
    res = dict(res or {"preset": "cad", "presets": ["cad"], "repaired": []})
    # (the verdict's figures are the plain part's; the farthest any corner stands off is now the whole part's. A set screw has no plain part: then they are
    # the check's own. Without them one set screw ended a whole split project, whose verdict is put together from its parts': pipeline.fidelity_summary)
    res["fidelity"] = dict(res.get("fidelity") or dict(figures, ok=True), tolerance=tol, max=max((res.get("fidelity") or {}).get("max") or 0.0, there))
    # (and what is said of the mesh is said of the file's, not of the plain part's)
    mending = merged._mesh_check(info, base)
    merged._say_repairs(info, report)
    if left:
        threemf.tell_left_out(report, left)
    if record is not None:      # (what failed while the plain part was built, beside the saved file, where the user is told to look)
        res["faults_file"] = os.path.splitext(str(out))[0] + ".faults.json"
        record["input"] = dict(record.get("input") or {}, file=os.path.basename(str(path)), part="without its threads, which were placed from their numbers")
        with open(res["faults_file"], "w", encoding="utf-8", newline="\n") as fh:
            json.dump(record, fh)
        for m in quiet.held:
            report.warn(m.replace("plain.faults.json", os.path.basename(res["faults_file"])))
    if isinstance(res.get("input"), dict):
        res["input"] = dict(res["input"], triangles=len(F), input_triangles=len(F), vertices=len(V), bodies=1, shells=1, open_shells=0,
                            bbox=[V.min(0).tolist(), V.max(0).tolist()], diag=diag, mesh_check=mending)
    res.update(mesh_check=mending, tolerance=tol, output=str(out), valid=check["valid"], sound=check["sound"], solids=st["solids"], shells=st["shells"], faces=st["faces"],
               edges=st["edges"], volume=check["volume"], mesh_volume=mesh_volume,
               seconds=round(time.time() - t0, 2), checked=check["checked"], check_ok=check["ok"], checks=check["issues"],
               placed_threads=[w.words for w in {id(s.told): s.told for s in seats}.values()],
               placed_seconds={k: round(v, 2) for k, v in (("found", t_found), ("taken out", t1 - t0 - t_found), ("the plain part", t2 - t1),
                                                          ("joined", t3 - t2), ("checked and saved", t4 - t3))},
               placed_off={"mesh to solid": there, "solid to mesh": back, "allowed": tol})
    threadnames.finish(str(out), res, told, asked, report)
    merged._mark_repair_moved(res, report, base.unit)
    faults.attach(res, report)
    report.progress(1.0)
    report.log(f"{placed} thread{'s' if placed > 1 else ''} placed; the joined solid and the mesh stand at most {max(there, back):.3g} apart")
    report.result(res)
    return res
