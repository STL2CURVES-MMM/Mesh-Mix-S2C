"""Smooth preset with true surfaces: the net of patches ends where a plain surface of the mesh begins, and that surface is built as itself.

Written 2026-12-29 for the stl2curves merged engine (not part of Manifold Mesh Mix as published).
Switch: DESIGN_SMOOTH_BORDER, standing on (read in smooth.py; quicksweep.swept_shell calls net_shell here, and lays freeform cells where that fails).

Why: smooth.py covers a sculpture with one closed net of bicubic patches. The flat foot of a vase, or the round pedestal under a figure, becomes many slightly wavy
patches with a rounded rim: it can't be picked as a face in CAD, and the part doesn't stand flat. So the flat and
easily recognized surfaces become true CAD faces, and the rest stays freeform. Freeform cells for the rest meet with faint seams and get slow on large meshes; a net does neither.

How:
1. quicksweep.find says which triangles are planes, cylinders, cones, balls and rings. What is left falls apart into pieces that touch no other: each gets one net.
2. NetAssembler is the CAD way's own assembler (cad.CADAssembler) with each such piece as one more region. It finds the borders, puts each corner where its plain
   surfaces meet, plans the seams of the round walls, and draws the edges between two plain surfaces (a circle, a line).
3. The remesher gets the piece alone, told to line its quads up with the open borders.
4. OpenCage: the net's border curve has points of its own and follows the rule of a Catmull-Clark border, a uniform cubic B-spline. A cubic
   curve whose control points lie in a plane lies in it, so the border is in a flat's plane exactly, whatever the rest of the net does.
5. fit_border: the border points are fitted to the rim, lifted onto the plain surface behind it (least squares along it). Where the rim turns sharply, or passes from one
   plain surface to the next, a border point sits there and the curve may turn. Where a round wall's seam ends, the curve runs smoothly through that place.
   Then the rest of the net is fitted to the mesh as a closed one is, with the border points held (smooth.fit_cage, held).
6. The plain surfaces' faces take the border patches' own edges, so nothing is sewn and nothing can gape.

Anything that doesn't work raises NoBorder; the caller then goes on as without this module.
"""
import numpy as np
from scipy import sparse
from scipy.spatial import cKDTree

from . import cad, faults
from .report import NULL
from .smooth import QuadCage, SmoothError

CREASE_DEG = 30.0       # deg: a rim turning by more than this over one patch's length has a corner there (merged.PATCH_CREASE_DEG: where the engine ends a smooth area)
FAR = 0.012             # of the mesh's size: the farthest the net may lie from the mesh, either way (the share smooth.convert_body_smooth allows 99% of the mesh's points)
MIN_BORDER = 6          # border points a rim needs at least: the fewest that a closed cubic B-spline can bend round a loop with three points a half turn
FILLED = 8              # edges: the remesher closes a hole of so many of its own (it cuts each quad in four afterwards), so a rim needs more; ROOMY times that is asked
ROOMY = 1.3
COARSER = (1 / 16, 1 / 8, 1 / 4, 1 / 2)    # times the asked number, tried first: the faces a net merges into rise with its points (24, 53, 171 on one blob at 434, 1,378 and 5,304
                        # quads), so the coarsest net that holds the tolerance is the one with the fewest faces, and the quickest
DENSER = (1.6, 2.6)     # times the asked number of cage points, the last tries, as smooth.quad_remesh's
CLOSE = 0.35            # of a patch's length: two places of a rim nearer than this are one to the net
BENT = 2                # border points a bent stretch of a rim needs between its two ends: with none the curve between two corners is a straight line
HOLD = 1e6              # times: how much more a border curve's distance off a round wall counts than its distance along it (the wall's face is trimmed by this curve; along it the mesh is a polygon)
SIMPLER = (1.0, 3.0)    # times the asked number, for the layout made without the remesher: as smooth.convert_body_smooth asks for the closed net a second time
PAIRS = 200_000         # points times segments looked at in one go (5 MB an array)
CAP_RINGS = (0.75, 0.5, 0.25)     # of the way out from the middle of a border's cap (simple_open)
FREE, PIN, CORNER = 0, 1, 2     # what holds a border point: nothing; the curve passes smoothly through a given place beside it; the point itself, and the curve may turn


class NoBorder(SmoothError):
    """The open net can't be made here (the message says why)."""


class Strays(NoBorder):
    """The net was made and fitted, but it doesn't follow the mesh well enough: a denser one may."""


# ----------------------------------------------------------------------------
# The open net
# ----------------------------------------------------------------------------


class Folds(Strays):
    """The net holds the mesh but folds back on itself somewhere: net, what fit_net would have answered; area, how much of it is folded."""

    def __init__(self, net, area):
        super().__init__("the net folds back on itself")
        self.net, self.area = net, area


def border_loops(F):
    """The open borders of a consistently turned net (triangles or quads) as loops of its points, along its half-edges; None when a point has two
    borders through it (pinched)."""
    a = F.reshape(-1)
    b = np.roll(F, -1, axis=1).reshape(-1)
    n = int(F.max()) + 1
    out = ~np.isin(a * n + b, b * n + a)
    nxt = dict(zip(a[out].tolist(), b[out].tolist()))
    if len(nxt) != int(out.sum()):
        return None
    loops = []
    while nxt:
        x = min(nxt)
        lp = []
        while x in nxt:
            lp.append(x)
            x = nxt.pop(x)
        if x != lp[0]:
            return None
        loops.append(np.array(lp))
    return loops


def check_open(Vq, Q, n_loops):
    """(loops, "") of a quad net open at exactly n_loops borders, else (None, why)."""
    if len(Q) < 6 or Q.ndim != 2 or Q.shape[1] != 4:
        return None, "empty"
    if any((Q[:, i] == Q[:, j]).any() for i in range(4) for j in range(i)):
        return None, "degenerate quads"
    nv = len(Vq)
    d = Q.reshape(-1) * nv + np.roll(Q, -1, axis=1).reshape(-1)
    if len(np.unique(d)) != len(d):
        return None, "inconsistent orientation"
    if len(np.unique(Q)) != nv:
        return None, "unused vertices"
    loops = border_loops(Q)
    if loops is None:
        return None, "a pinched border"
    if len(loops) != n_loops:
        return None, f"{len(loops)} open borders for {n_loops}"
    if min(len(lp) for lp in loops) < MIN_BORDER:
        return None, "a border of too few points"
    n = _parts(Q)
    if n > 1:
        return None, f"in {n} pieces"
    if _fans(Q) != nv:
        return None, "it touches itself at a corner"
    return loops, ""


def _twins(Q):
    """Each edge between two quads as (its place in the one, its place in the other), a place being 4 x quad + the corner it leaves."""
    a, b = Q.reshape(-1).astype(np.int64), np.roll(Q, -1, axis=1).reshape(-1).astype(np.int64)
    n = int(Q.max()) + 1
    key = a * n + b
    order = np.argsort(key)
    at = np.minimum(np.searchsorted(key[order], b * n + a), len(key) - 1)
    has = key[order[at]] == b * n + a
    return np.flatnonzero(has), order[at[has]]


def _parts(Q):
    """How many pieces that share no edge a net falls into. (Where a body is nearly pinched off, as at a sharp bend of a pipe, the remesher cuts it in two: each half then
    has a border as asked for, every face is sound, and the solid is none.)"""
    from scipy.sparse.csgraph import connected_components

    p, q = _twins(Q)
    return connected_components(sparse.coo_matrix((np.ones(len(p)), (p // 4, q // 4)), shape=(len(Q), len(Q))), directed=False)[0]


def _fans(Q):
    """How many rounds of quads there are about the net's points: one for each, unless it touches itself at a point."""
    from scipy.sparse.csgraph import connected_components

    p, q = _twins(Q)
    after = q // 4 * 4 + (q + 1) % 4        # (the edge leaves its first corner in the one quad and reaches it in the other)
    return connected_components(sparse.coo_matrix((np.ones(len(p)), (p, after)), shape=(Q.size, Q.size)), directed=False)[0]


def remesh_open(V, F, target, n_loops, use, report=NULL, budget=None, denser=DENSER):
    """use(points, quads, border loops) of an open mesh, its quads lined up with its borders. use may raise NoBorder: the next net is tried."""
    from . import remesh_guard
    from .smooth import CENTRE_AT, orient_quads

    lo, hi = V.min(0), V.max(0)
    shift = (lo + hi) / 2 if np.abs(V).max() > CENTRE_AT * np.linalg.norm(hi - lo) else np.zeros(3)
    budget = budget if budget is not None else remesh_guard.Budget()
    why = ""
    # (now and then the remesher leaves a hole in the skin at a pole; one point more or less and it doesn't: the nudges come first, the denser nets last)
    for tv in remesh_guard.nudged_targets(target) + [int(target * k) for k in denser]:
        try:
            qv, qf, _ = remesh_guard.remesh(V - shift, F, tv, 0.0, report, budget, align=True)
        except remesh_guard.Stuck as e:
            raise NoBorder(str(e))
        Vq, Q = np.asarray(qv, dtype=np.float64) + shift, np.asarray(qf, dtype=np.int64)
        loops, why = check_open(Vq, Q, n_loops)
        if loops is None and why == "inconsistent orientation":
            Q2 = orient_quads(Q, len(Vq))
            if Q2 is not None:
                Q = Q2
                loops, why = check_open(Vq, Q, n_loops)
        if loops is not None:
            try:
                return use(Vq, Q, loops)
            except NoBorder as e:
                why = str(e)
        report.log(f"The open net of {len(Q)} quads is not usable ({why})")
    raise NoBorder(f"the open net is not usable ({why})")


def simple_open(V, F, target, n_loops, use, report=NULL):
    """What remesh_open answers, without the remesher: Smooth's own second way (smooth.tri_quad_cage), for the meshes the remesher can't lay, like a finely fluted vase.
    Each border is closed by a cap, the closed mesh thinned, and what is left of the caps taken out again; every triangle then becomes three quads."""
    from .meshio import compact, face_normals_areas
    from .smooth import robust_decimate, tri_quad_cage

    loops = border_loops(F)
    if loops is None:
        raise NoBorder("the area's own border is pinched")
    W, G = [V], [F]
    n = len(V)
    for lp in loops:
        c, m, was = V[lp].mean(0), len(lp), np.asarray(lp)
        for share in CAP_RINGS:         # (rings on the way to the middle, so that the cap's triangles are no longer than they need be)
            ring = n + np.arange(m)
            W.append(c + share * (V[lp] - c))
            a, b = np.roll(was, -1), np.roll(ring, -1)
            G += [np.stack([a, was, ring], 1), np.stack([a, ring, b], 1)]       # (against the way the border runs)
            was, n = ring, n + m
        W.append(c[None])
        G.append(np.stack([np.roll(was, -1), was, np.full(m, n)], 1))
        n += 1
    W, G = np.vstack(W), np.vstack(G)
    Vd, Fd = robust_decimate(W, G, max(8, 4 * target // 3), report)
    fn, _ = face_normals_areas(W, G)
    gn, _ = face_normals_areas(Vd, Fd)
    _, near = cKDTree(W[G].mean(1)).query(Vd[Fd].mean(1), k=8)
    same = np.einsum("ijk,ik->ij", fn[near], gn) > 0.5
    cap = near[np.arange(len(Fd)), np.where(same.any(1), same.argmax(1), 0)] >= len(F)
    Vd, Fd = compact(Vd, Fd[~cap])
    if len(Fd) < 8:
        raise NoBorder("the simpler layout has too few patches")
    Vq, Q = tri_quad_cage(Vd, Fd, 3 * len(Fd))
    got, why = check_open(Vq, Q, n_loops)
    if got is None:
        raise NoBorder(f"the simpler layout is not usable ({why})")
    return use(Vq, Q, got)


class OpenCage(QuadCage):
    """QuadCage of a net with open borders. The border curve is the cubic B-spline of rim points of its own, one beside each border point of the net:
    between rim points v and w the curve's inner points are (2v+w)/3 and (v+2w)/3, and it passes v at (u+4v+w)/6 (at v itself where v is a
    corner). They are the last points of V (held by the fit), and the net's own border points only shape the patches beside the rim. One set of points for
    both would do for the curve, but it leaves the surface no bend across the rim (the straight end of a spline), and a foot's small rounding, which
    starts bending right at the rim, was missed by twice what the closed net missed it by. With k quads a border point counts as one of valence 2k, as if the
    net went on in the mirror: with k = 2 the patches along the border meet as smoothly as inside."""

    def __init__(self, Vq, Q, loops, corners=()):
        rim = np.concatenate(loops)
        self.V, self.Q = np.vstack([Vq, Vq[rim]]), Q
        nq, nv = len(Q), len(Vq)
        nx = nv + len(rim)                              # (all points: the net's, then the rim's)
        own = np.full(nv, -1)
        own[rim] = np.arange(nv, nx)
        self.rim, self.own = rim, own
        self.held = np.arange(nx) >= nv
        self.nq, self.nv = nq, nv
        self.loops = loops
        self.border = np.zeros(nv, dtype=bool)
        self.border[np.concatenate(loops)] = True
        self.corner = np.zeros(nv, dtype=bool)
        self.corner[list(corners)] = True
        val = np.bincount(Q.reshape(-1), minlength=nv)
        self.valence = val
        a = Q.reshape(-1)
        b = np.roll(Q, -1, axis=1).reshape(-1)
        self.a, self.b = a, b
        key = a * nv + b
        order = np.argsort(key)
        keys = key[order]

        def across(p):
            """Position of each half-edge's twin, -1 at the border."""
            want = b[p] * nv + a[p]
            i = np.clip(np.searchsorted(keys, want), 0, len(keys) - 1)
            return np.where(keys[i] == want, order[i], -1)

        n = np.where(self.border, np.maximum(4, 2 * val), val)[Q].astype(np.float64)
        r = np.arange(4 * nq)
        i = r % 4
        f = r // 4
        ni = n.reshape(-1)
        rows = np.tile(r, 4)
        cols = np.concatenate([a, Q[f, (i + 1) % 4], Q[f, (i + 3) % 4], Q[f, (i + 2) % 4]])
        w = np.concatenate([ni, np.full(4 * nq, 2.0), np.full(4 * nq, 2.0), np.ones(4 * nq)]) / np.tile(ni + 5.0, 4)
        P11 = sparse.csr_matrix((w, (rows, cols)), shape=(4 * nq, nx))
        self.P11 = P11

        def edge_points(here, other, near, far):
            """Inner points of the edges near -> far, beside near: the mean of the two quads' points, or the border curve's."""
            inside = other >= 0
            k = np.nonzero(inside)[0]
            half = sparse.csr_matrix((np.full(len(k), 0.5), (k, other[k])), shape=(4 * nq, 4 * nq)) @ P11
            k = np.nonzero(~inside)[0]
            curve = sparse.csr_matrix((np.r_[np.full(len(k), 2 / 3), np.full(len(k), 1 / 3)], (np.r_[k, k], own[np.r_[near[k], far[k]]])), shape=(4 * nq, nx))
            return (sparse.diags(np.where(inside, 0.5, 0.0)) @ here + half + curve).tocsr()

        q = across(r)                                   # (edge i -> i+1; its twin starts at i+1, and i is the twin's next corner)
        self.Enext = edge_points(P11, np.where(q >= 0, (q // 4) * 4 + (q % 4 + 1) % 4, -1), a, b)
        prev = f * 4 + (i + 3) % 4                      # (edge i-1 -> i; its twin starts at i)
        self.Eprev = edge_points(P11, across(prev), b[prev], a[prev])
        inner = ~self.border[a]
        C = sparse.csr_matrix((1.0 / val[a[inner]], (a[inner], r[inner])), shape=(nv, 4 * nq)) @ P11
        rr, cc, ww = [], [], []
        for lp in loops:
            before, after = np.roll(lp, 1), np.roll(lp, -1)
            c = self.corner[lp]
            for col, wt in ((before, np.where(c, 0.0, 1 / 6)), (lp, np.where(c, 1.0, 4 / 6)), (after, np.where(c, 0.0, 1 / 6))):
                rr.append(lp)
                cc.append(own[col])
                ww.append(wt)
        self.Corner = (C + sparse.csr_matrix((np.concatenate(ww), (np.concatenate(rr), np.concatenate(cc))), shape=(nv, nx))).tocsr()
        self.bezier = self._bezier_matrix()

    def laplacian(self):
        """Inside as QuadCage's; a border point of the net has its rim point as its only neighbour; the rim points, which are held, have none."""
        L = sparse.diags(np.where(self.border, 0.0, 1.0)) @ super().laplacian()
        n = len(self.rim)
        k = np.arange(n)
        T = sparse.csr_matrix((np.r_[np.ones(n), -np.ones(n)], (np.r_[k, k], np.r_[self.rim, self.nv + k])), shape=(n, self.nv + n))
        return sparse.vstack([sparse.hstack([L, sparse.csr_matrix((self.nv, n))]), T]).tocsr()


# ----------------------------------------------------------------------------
# The border on the rim
# ----------------------------------------------------------------------------


class Rim:
    """A closed polyline of the mesh's corners round a flat, measured along its length."""

    def __init__(self, P):
        self.P = P
        self.seg = np.linalg.norm(np.roll(P, -1, axis=0) - P, axis=1)
        self.at = np.r_[0.0, np.cumsum(self.seg)]
        self.length = float(self.at[-1])
        self.closed = np.vstack([P, P[:1]])

    def point(self, s):
        s = np.mod(s, self.length)
        return np.stack([np.interp(s, self.at, self.closed[:, k]) for k in range(3)], axis=1)

    def nearest(self, X):
        """(distance, place along the rim) of the nearest rim point to each X."""
        A = self.P
        D = np.roll(A, -1, axis=0) - A
        L2 = np.maximum((D ** 2).sum(1), 1e-300)
        best, place = np.full(len(X), np.inf), np.zeros(len(X))
        some = max(1, PAIRS // len(A))
        for k in range(0, len(X), some):        # (points by segments: in slices, for the memory; a rim can have as many corners as the net has points)
            x = X[k:k + some]
            t = np.clip(((x[:, None] - A[None]) * D[None]).sum(2) / L2, 0, 1)
            d = np.linalg.norm(x[:, None] - A[None] - t[..., None] * D[None], axis=2)
            j = d.argmin(1)
            i = np.arange(len(x))
            best[k:k + some] = d[i, j]
            place[k:k + some] = self.at[j] + t[i, j] * self.seg[j]
        return best, place

    def corners(self, h):
        """Places of the rim's sharp corners: its own points where the way over the length h before and after turns by more than CREASE_DEG, the
        sharpest within each h. Over a length, not from segment to segment: a rim cut through a mesh has splinters that turn anyhow."""
        p = self.point(self.at[:-1])
        u = p - self.point(self.at[:-1] - h)
        w = self.point(self.at[:-1] + h) - p
        cos = (u * w).sum(1) / np.maximum(np.linalg.norm(u, axis=1) * np.linalg.norm(w, axis=1), 1e-300)
        turn = np.degrees(np.arccos(np.clip(cos, -1, 1)))
        out = []
        for i in np.argsort(-turn, kind="stable"):
            if turn[i] <= CREASE_DEG:
                break
            s = self.at[i]
            if all(min(abs(s - o), self.length - abs(s - o)) > h for o in out):
                out.append(s)
        return np.sort(np.array(out))


class HeldRim(Rim):
    """A Rim made of stretches, each with one plain surface behind it. stretches: [(points, lift, plane, pin, normal)] in the order of the walk, a stretch's last point
    being the next one's first and left out. lift(points): the same moved onto the surface; plane: (a point, unit normal) where the surface is a plane, else
    None; normal(points): the surface's normals where it is none; pin: whether the net needs a corner of its faces where the stretch begins (every stretch but a rim's only one that nothing else ends at). behind: a number for each stretch's surface."""

    def __init__(self, stretches, behind=(0,)):
        super().__init__(np.vstack([s[0] for s in stretches]))
        self.stretches = stretches
        self.changes = [k != behind[i - 1] for i, k in enumerate(behind)]
        self.first = np.cumsum([0] + [len(s[0]) for s in stretches])[:-1]
        self.starts = self.at[self.first]

    def stretch(self, s):
        """Which stretch each place lies in."""
        return np.searchsorted(self.starts, np.mod(s, self.length), side="right") - 1

    def lifted(self, s):
        """The rim's points at these places, moved onto the surface behind it."""
        P, k = self.point(s), self.stretch(s)
        for i, (_, lift, *_) in enumerate(self.stretches):
            m = k == i
            if m.any():
                P[m] = lift(P[m])
        return P

    def must(self, h):
        """[(place, kind)] of the places the net has to have a border point at, for patches of length h, in order: the stretches' ends and the sharp corners."""
        sharp = self.corners(h)
        out = []
        for i, (_, _, plane, pin, _) in enumerate(self.stretches):
            if pin:
                a = self.starts[i]
                turns = len(sharp) and np.abs(np.mod(sharp - a + self.length / 2, self.length) - self.length / 2).min() < CLOSE * h
                # (where the surface behind changes the curve lies in two of them, and only a point of its own there keeps it in both)
                out.append((float(a), CORNER if turns or self.changes[i] else PIN))
        for c in sharp:
            if all(abs(np.mod(c - a + self.length / 2, self.length) - self.length / 2) >= CLOSE * h for a, _ in out):
                out.append((float(c), CORNER))
        return sorted(out)

    def bent(self, a, b):
        """Whether the rim from place a on to place b (once round where b <= a) is anything but a straight line."""
        w = (b - a) % self.length or self.length
        Y = self.point(a + np.linspace(0, 1, 33) * w)
        chord = Y[0] + np.linspace(0, 1, 33)[:, None] * (Y[-1] - Y[0])
        return bool(np.linalg.norm(Y - chord, axis=1).max() > 1e-3 * w)


def goes_round(rim, X):
    """(+1 or -1: which way the net's border points X run along the rim, their places, the steps between them); NoBorder where they don't go round it once."""
    _, s = rim.nearest(X)
    step = np.mod(np.roll(s, -1) - s + rim.length / 2, rim.length) - rim.length / 2
    way = 1 if step.sum() > 0 else -1
    if abs(way * step.sum() - rim.length) > 0.5 * rim.length:
        raise NoBorder("the net's border doesn't go round the rim once")
    return way, s, step


def _given(e, d, need, n):
    """For places d of a rim (rising from 0) the border points they go to, those at places e (rising, the first nearest to 0): the nearest in sum with each at least
    need[k] points after the one before, and need[-1] left after the last. None where there are too few points."""
    K = len(d)
    at = np.zeros(K, dtype=int)
    if K == 1:
        return at if n >= need[0] else None
    best = np.full(n, np.inf)
    best[0] = 0.0
    came = np.zeros((K, n), dtype=int)
    for k in range(1, K):
        low = np.minimum.accumulate(best)
        arg = np.maximum.accumulate(np.where(best <= low, np.arange(n), 0))
        now = np.full(n, np.inf)
        i = np.arange(need[k - 1], n)
        now[i] = low[i - need[k - 1]] + (e[i] - d[k]) ** 2
        came[k, i] = arg[i - need[k - 1]]
        best = now
    best[n - need[-1] + 1:] = np.inf
    if not np.isfinite(best).any():
        return None
    at[-1] = int(np.argmin(best))
    for k in range(K - 1, 0, -1):
        at[k - 1] = came[k, at[k]]
    return at


def place_border(rim, X):
    """(places along the rim, what holds each: FREE, PIN or CORNER) of a net's border points X, in their order: each near its nearest rim point, kept in order, and
    the places the net must have (HeldRim.must) each given to a border point near it."""
    n = len(X)
    h = rim.length / n
    way, s, step = goes_round(rim, X)
    if way < 0:
        raise NoBorder("the net's border runs against the rim")
    s = s[0] + np.r_[0.0, np.cumsum(step[:-1])]
    kind = np.zeros(n, dtype=int)
    must = rim.must(h)
    if must:
        c = np.array([a for a, _ in must])
        off = np.mod(s - c[0] + rim.length / 2, rim.length) - rim.length / 2
        j0 = int(np.abs(off).argmin())
        e = off[j0] + np.r_[0.0, np.cumsum(np.roll(step, -j0)[:-1])]
        need = [1 + BENT * rim.bent(a, b) for a, b in zip(c, np.r_[c[1:], c[0]])]
        at = _given(e, c - c[0], need, n)
        if at is None:
            raise NoBorder("the net has too few border points for the rim's corners")
        # (the points between two held ones move along with them, or the steps beside a held one come out uneven and the curve wavy)
        ends = np.r_[at, n]
        e = np.r_[e, rim.length] + np.interp(np.arange(n + 1), ends, np.r_[c - c[0] - e[at], c[0] - c[0] - e[at[0]]])
        e[ends] = np.r_[c - c[0], rim.length]
        held = np.roll(np.arange(n), -j0)[at]
        kind[held] = [k for _, k in must]
        for a, b in zip(ends[:-1], ends[1:]):
            _spread(e, a, b)
        s = np.empty(n)
        s[np.roll(np.arange(n), -j0)] = c[0] + e[:-1]
        s[:j0] -= rim.length        # (rising from the first border point on)
    else:
        e = np.r_[s, s[0] + rim.length]
        _spread(e, 0, n)
        s = e[:-1]
    return s, kind


def _spread(e, a, b):
    """The places e[a..b], the two ends staying, moved toward even steps as far as it takes for each to be at least CLOSE of an even step."""
    m = b - a
    if m < 2:
        return
    even = np.linspace(e[a], e[b], m + 1)
    was = np.clip(e[a:b + 1], e[a], e[b])
    for k in np.linspace(0, 1, 11):
        now = (1 - k) * was + k * even
        if np.diff(now).min() >= CLOSE * (e[b] - e[a]) / m:
            break
    e[a:b + 1] = now


def _spline_rows(j, t, n, corner):
    """(rows of weights) of the closed border curve at local place t of its piece j (from border point j to j+1), by its n border points."""
    c0, c1 = corner[j], corner[(j + 1) % n]
    B = np.stack([(1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t ** 2 * (1 - t), t ** 3], axis=1)
    w0 = np.where(c0, 0.0, B[:, 0] / 6)
    w1 = np.where(c0, B[:, 0], B[:, 0] * 4 / 6) + B[:, 1] * 2 / 3 + B[:, 2] / 3 + np.where(c1, 0.0, B[:, 3] / 6)
    w2 = np.where(c0, 0.0, B[:, 0] / 6) + B[:, 1] / 3 + B[:, 2] * 2 / 3 + np.where(c1, B[:, 3], B[:, 3] * 4 / 6)
    w3 = np.where(c1, 0.0, B[:, 3] / 6)
    r = np.arange(len(j))
    return sparse.csr_matrix((np.concatenate([w0, w1, w2, w3]), (np.tile(r, 4), np.concatenate([(j - 1) % n, j, (j + 1) % n, (j + 2) % n]))),
                             shape=(len(j), n))


def _onto_walls(rim, P, W, target, at, on, A, free, fixed, C, through, owner, rounds=3):
    """fit_border's last rounds for stretches on round walls (on: which places lie on them; owner: each border point's stretch): the same least squares, the curve's distance off the wall counting HOLD
    times. The wall is taken as flat about the nearest place of the curve as it stands, anew each round."""
    n = len(P)
    behind = rim.stretch(at)
    A3 = sparse.kron(A, sparse.identity(3), format="csr")
    rhs = (W.T @ target).reshape(-1)
    f3 = (3 * free[:, None] + np.arange(3)).reshape(-1)
    x3 = (3 * fixed[:, None] + np.arange(3)).reshape(-1)
    C3 = sparse.kron(C, sparse.identity(3), format="csr") if len(through) else None
    Wc = W[on].tocoo()
    for _ in range(rounds):
        Y = W[on] @ P
        foot, N = np.empty_like(Y), np.empty_like(Y)
        for q in np.unique(behind[on]):
            m = behind[on] == q
            foot[m] = rim.stretches[q][1](Y[m])
            N[m] = rim.stretches[q][4](foot[m])
        R = sparse.csr_matrix(((Wc.data[:, None] * N[Wc.row]).reshape(-1), (np.repeat(Wc.row, 3), (3 * Wc.col[:, None] + np.arange(3)).reshape(-1))), shape=(len(Y), 3 * n))
        K = (A3 + HOLD * R.T @ R).tocsr()
        b = rhs + HOLD * (R.T @ (N * foot).sum(1))
        x = P.reshape(-1).copy()
        b = b[f3] - K[f3][:, x3] @ x[x3]
        M = K[f3][:, f3]
        if C3 is not None:
            M = sparse.bmat([[M, C3[:, f3].T], [C3[:, f3], None]])
            b = np.r_[b, through.reshape(-1) - C3[:, x3] @ x[x3]]
        x[f3] = sparse.linalg.splu(M.tocsc()).solve(b)[:len(f3)]
        P = x.reshape(-1, 3)
        for q, (_, _, plane, *_) in enumerate(rim.stretches):
            if plane is not None:
                f = free[owner[free] == q]
                P[f] -= ((P[f] - plane[0]) @ plane[1])[:, None] * plane[1]
    return P


def fit_border(rim, X, rounds=4):
    """(border points (n, 3) whose curve follows the rim on the surfaces behind it, what holds each, the farthest the curve and the rim lie apart, the farthest it lies
    off those surfaces).

    Least squares over places along the rim, each taken at its place between the border points' places; then the places are
    read again from the curve and the fit is made again. A little of the second differences keeps points that no rim corner pins evenly spread."""
    n = len(X)
    s, kind = place_border(rim, X)
    # (the rim read from the first border point on, so that places rise with the points)
    m = max(8 * n, 400)
    at = np.unique(np.concatenate([rim.at[:-1], np.arange(m) * rim.length / m]))
    target = rim.lifted(at)
    order0 = np.r_[s, s[0] + rim.length]
    u = np.mod(at - s[0], rim.length) + s[0]
    j = np.clip(np.searchsorted(order0, u, side="right") - 1, 0, n - 1)
    t = np.clip((u - order0[j]) / (order0[j + 1] - order0[j]), 0, 1)
    corner = kind == CORNER
    P = rim.lifted(s)
    for k in np.nonzero(kind != FREE)[0]:       # (a held place is one of the rim's own points: exactly that point, on both surfaces it may lie between)
        i = int(np.abs(np.mod(rim.at[:-1] - s[k] + rim.length / 2, rim.length) - rim.length / 2).argmin())
        P[k] = rim.P[i] if i in rim.first else P[k]
    i = np.arange(n)
    D = sparse.csr_matrix((np.r_[np.ones(n), np.full(n, -2.0), np.ones(n)], (np.r_[i, i, i], np.r_[(i - 1) % n, i, (i + 1) % n])), shape=(n, n))
    D = sparse.diags(np.where(corner, 0.0, 1.0)) @ D
    free, fixed = np.nonzero(~corner)[0], np.nonzero(corner)[0]
    pins = np.nonzero(kind == PIN)[0]
    through = P[pins].copy()
    C = _spline_rows(pins, np.zeros(len(pins)), n, corner)
    C.sum_duplicates()
    fine = np.linspace(0, 1, 17)[:-1]
    fj, ft = np.repeat(i, 16), np.tile(fine, n)
    dense = _spline_rows(fj, ft, n, corner)
    behind = rim.stretch(s)
    for k in range(rounds):
        W = _spline_rows(j, t, n, corner)
        A = (W.T @ W + 1e-3 * len(at) / n * D.T @ D).tocsr()
        rhs = W.T @ target - A[:, fixed] @ P[fixed]
        M = sparse.bmat([[A[free][:, free], C[:, free].T], [C[:, free], None]]).tocsc() if len(pins) else A[free][:, free].tocsc()
        P[free] = sparse.linalg.splu(M).solve(np.vstack([rhs[free], through - C[:, fixed] @ P[fixed]]))[:len(free)] if len(free) else P[free]
        for q, (_, _, plane, *_) in enumerate(rim.stretches):
            if plane is not None:
                f = free[behind[free] == q]
                P[f] -= ((P[f] - plane[0]) @ plane[1])[:, None] * plane[1]
        if k + 1 < rounds:
            Y = dense @ P
            tree = cKDTree(Y)
            # (each rim place taken at the nearest curve place not far along from where it was, so no place jumps over a corner)
            _, near = tree.query(target, k=3)
            now = (j + t)[:, None]
            cand = (fj + ft)[near]
            off = np.abs(np.mod(cand - now + n / 2, n) - n / 2)
            new = cand[np.arange(len(at)), off.argmin(1)]
            ok = off.min(1) < 0.5
            new = np.where(ok, new, now[:, 0])
            j = np.minimum(new.astype(int), n - 1)
            t = new - j
    round_ = np.isin(rim.stretch(at), [q for q, st in enumerate(rim.stretches) if st[2] is None])
    if round_.any() and len(free):
        P = _onto_walls(rim, P, W, target, at, round_, A, free, fixed, C, through, behind)
    if not np.isfinite(P).all():
        raise NoBorder("the border couldn't be fitted")
    if len(pins) and len(free):         # (the solid's corners are met to the last digit: the solves above leave a rounding of 1e-8)
        Cf = C[:, free].toarray()
        P[free] += Cf.T @ np.linalg.solve(Cf @ Cf.T, through - C @ P)
    Y = dense @ P
    d1, place = Rim(target).nearest(Y)
    d2, _ = Rim(Y).nearest(target)
    k = rim.stretch((s[fj] + ft * (order0[fj + 1] - s[fj])))
    off = 0.0
    for q, (_, lift, *_) in enumerate(rim.stretches):
        y = Y[k == q]
        if len(y):
            off = max(off, float(np.linalg.norm(lift(y) - y, axis=1).max()))
    return P, kind, float(max(d1.max(), d2.max())), off


def _filled(V, F, h):
    """The mesh with its triangles longer than two patches (h: a patch's width) cut in four until none is. The fit follows the mesh's points, and a stand's side wall drawn as a
    few long triangles has none between its edges: the net bulged 2 mm off such a wall 6 high (a made one), and no check saw it."""
    for _ in range(12):
        t = V[F]
        big = np.linalg.norm(t - np.roll(t, 1, axis=1), axis=2).max(1) > 2 * h
        if not big.any():
            break
        t = t[big]
        m = (t + np.roll(t, -1, axis=1)) / 2            # (middles of the sides 01, 12, 20)
        k = len(V) + np.arange(3 * len(t)).reshape(-1, 3)
        a, b, c = F[big].T
        V = np.vstack([V, m.reshape(-1, 3)])
        F = np.vstack([F[~big], np.stack([a, k[:, 0], k[:, 2]], 1), np.stack([b, k[:, 1], k[:, 0]], 1), np.stack([c, k[:, 2], k[:, 1]], 1), k])
    return V, F


def _folded(cage, X, V, F, plain=(), room=0.0):
    """How much of the net lies folded back, as an area: the places of it that face away from every one of the eight triangles nearest to them. (At a tip where two rims meet, a fold
    of a tenth of a millimetre lies as near to the mesh as the rest, and OpenCascade calls it valid.)
    plain: [(surface, 1 or -1: which way it faces)]; a place within room of one that faces as it does is not folded, whatever lies nearest (under a thin plate with few triangles
    below, those above are nearer; and a closed net can lie well inside a thin foot: all of it read as folded, which it isn't)."""
    from .meshio import face_normals_areas
    from .smooth import _patch_weights, _unit_rows

    Bz = (cage.bezier @ X).reshape(cage.nq, 16, 3)
    Y, U, W = (np.einsum("ab,fbk->fak", _patch_weights(5, True, d), Bz).reshape(-1, 3) for d in (None, "u", "v"))
    N = np.cross(U, W)
    fn, _ = face_normals_areas(V, F)
    _, near = cKDTree(V[F].mean(1)).query(Y, k=min(8, len(F)), workers=-1)
    unit = _unit_rows(N)
    bad = np.einsum("ijk,ik->ij", fn[near.reshape(len(Y), -1)], unit).max(1) < 0
    for s, way in plain:
        i = np.flatnonzero(bad)
        if len(i):
            bad[i[(np.abs(s.distance(Y[i])) <= room) & (way * np.einsum("ij,ij->i", s.normal(Y[i]), unit[i]) > 0.5)]] = False
    # (25 places a patch, each standing for a 25th of it; at least a trace, so that a fold where the net has shrunk to nothing counts)
    return float(np.maximum(np.linalg.norm(N[bad], axis=1) / 25, 1e-300).sum())


def _off_mesh(cage, X, V, F):
    """The farthest a place of the net lies from the mesh, by the planes of the four triangles nearest to it, of a mesh without long ones (_filled). Never more than the
    true distance, often a little less: it is there to see a bulge, not to give a figure."""
    from .meshio import face_normals_areas
    from .smooth import _patch_weights

    Bz = (cage.bezier @ X).reshape(cage.nq, 16, 3)
    Y = np.einsum("ab,fbk->fak", _patch_weights(5, True), Bz).reshape(-1, 3)
    fn, _ = face_normals_areas(V, F)
    C = V[F].mean(1)
    _, near = cKDTree(C).query(Y, k=min(4, len(C)), workers=-1)
    near = near.reshape(len(Y), -1)
    return float(np.abs(((Y[:, None] - C[near]) * fn[near]).sum(2)).min(1).max())


def _mesh_off(cage, X, V, F):
    """The farthest a corner of the mesh lies from the net, by the tangent plane of the net's nearest place that faces the same way (nearest places alone read
    a part of a patch where the net lies on the corner). The fewer the patches, the more places on each: the skin bends away from a plane with the square of their distance."""
    from .smooth import _patch_weights, _same_side_nearest, _unit_rows, _vertex_normals

    Bz = (cage.bezier @ X).reshape(cage.nq, 16, 3)
    n = int(np.clip(np.sqrt(200_000 / cage.nq), 7, 25))
    Y, U, W = (np.einsum("ab,fbk->fak", _patch_weights(n, False, d), Bz).reshape(-1, 3) for d in (None, "u", "v"))
    N = _unit_rows(np.cross(U, W))
    near = _same_side_nearest(cKDTree(Y), V, _vertex_normals(V, F), N)
    return float(np.nanmax(np.abs(((V - Y[near]) * N[near]).sum(1))))


def _crossings(poly, pts):
    """How many sides of a closed polygon a ray from each point meets (odd: the point is inside)."""
    a, b = poly, np.roll(poly, -1, axis=0)
    n = np.zeros(len(pts), dtype=int)
    for (ax, ay), (bx, by) in zip(a, b):
        if ay == by:
            continue
        side = (ay > pts[:, 1]) != (by > pts[:, 1])
        n += side & (pts[:, 0] < ax + (pts[:, 1] - ay) * (bx - ax) / (by - ay))
    return n


def _through(cage, X, flats, room):
    """Whether the net comes through a flat's face: somewhere it crosses the plane inside the rim, farther than room from it. flats: [(a point, outward unit normal,
    [the rims' points])]. (Being over the flat is no sign: a figure's belly hangs over the top of its stand, and a patch round the tip of a crescent is over it, too.)"""
    from .smooth import _patch_weights

    k = 7
    Bz = (cage.bezier @ X).reshape(cage.nq, 16, 3)
    Y = np.einsum("ab,fbk->fak", _patch_weights(k, False), Bz)
    g = np.arange(k * k).reshape(k, k)
    a, b = np.r_[g[:-1].ravel(), g[:, :-1].ravel()], np.r_[g[1:].ravel(), g[:, 1:].ravel()]     # (neighbouring places of a patch)
    for o, w, rims in flats:
        d = (Y - o) @ w
        f = np.nonzero((d.max(1) > 0) & (d.min(1) < 0))[0]
        if not len(f):
            continue
        da, db = d[f][:, a], d[f][:, b]
        i, e = np.nonzero(da * db < 0)
        t = (da[i, e] / (da[i, e] - db[i, e]))[:, None]
        Z = (1 - t) * Y[f[i], a[e]] + t * Y[f[i], b[e]]
        u = np.linalg.svd(w.reshape(1, 3))[2][1:]
        odd = np.zeros(len(Z), dtype=int)
        for rim in rims:
            odd += _crossings((rim - o) @ u.T, (Z - o) @ u.T)
        Z = Z[odd % 2 == 1]
        if len(Z) and _off_rims(rims, Z).max() > room:
            return True
    return False


def _off_rims(rims, Z):
    """How far each point is from the nearest of these closed polylines."""
    return np.min([Rim(r).nearest(Z)[0] for r in rims], axis=0)


# ----------------------------------------------------------------------------
# The solid
# ----------------------------------------------------------------------------


class _Net:
    """Stands for a net among the assembler's surfaces: it takes its borders and corners as they are."""
    kind = "net"

    def distance(self, P):
        return np.zeros(len(np.atleast_2d(P)))


class NetAssembler(cad.CADAssembler):
    """The CAD way's assembler with nets among its regions (kind "net"). lay(r, rims, vertices) makes one: rims, one HeldRim for each loop of the region; vertices, for each
    rim the corner of the solid at each stretch's begin (None where there is none). It answers (faces, for each rim the edges of each stretch in the walk's order)."""

    def __init__(self, V, rg, regions, tol, lay, report=NULL):
        super().__init__(V, rg, regions, tol, report)
        self.lay = lay
        self.net_faces = {}

    def _is_net(self, r):
        return r >= 0 and self.regions[r].kind == "net"

    def _chain_prims(self, chain):
        return [p for p in super()._chain_prims(chain) if p.kind != "net"]

    def compute_vertex_tolerances(self):
        super().compute_vertex_tolerances()
        # (now every corner is where it stays, the seams' own among them, and no edge is made yet)
        for r in range(len(self.regions)):
            if self._is_net(r):
                self._lay_net(r)

    def _lift(self, q):
        """points -> the same moved onto the surface of region q."""
        p = self.surfaces[q]
        if p.kind == "plane":
            return lambda P: P - np.outer((P - p.origin) @ p.normal, p.normal)
        return lambda P: np.array([self.snap_to_surface(q, x) for x in P])

    def _lay_net(self, r):
        rims, verts = [], []
        for loop in self.rg.region_loops[r]:
            st, vs, other = [], [], []
            for cid, fwd in loop:
                c = self.rg.chains[cid]
                q = c.right if c.left == r else c.left
                if q < 0 or q == r or self._is_net(q):
                    raise NoBorder("a net touches itself or another")
                p = self.surfaces[q]
                ids = c.verts if fwd else c.verts[::-1]
                pin = not c.closed or cid in self.fixed_closed or len(loop) > 1
                flat = p.kind == "plane"
                st.append((self.V[ids[:-1]], self._lift(q), (p.origin, p.normal) if flat else None, pin, None if flat else self.regions[q].prim.normal))
                vs.append(self.vertex(ids[0]) if pin else None)
                other.append(q)
            rims.append(HeldRim(st, other))
            verts.append(vs)
        faces, edges = self.lay(r, rims, verts)
        self.net_faces[r] = faces
        for loop, es in zip(self.rg.region_loops[r], edges):
            for (cid, fwd), run in zip(loop, es):
                self.rg.chains[cid].edges = run if fwd else [cad.TopoDS.Edge(e.Reversed()) for e in reversed(run)]

    def build_chain_edges(self, chain):
        if not (self._is_net(chain.left) or self._is_net(chain.right)):
            super().build_chain_edges(chain)

    def edges_made(self):
        """(The CAD way looks here for edges that cross near a corner and draws them again along the mesh: a net's edges can't be drawn again.)"""

    def build_face(self, r):
        return None if self._is_net(r) else super().build_face(r)

    def build(self, progress=None):
        faces = [f for f in super().build(progress) if f is not None]
        return faces + [f for r in sorted(self.net_faces) for f in self.net_faces[r]]


def _walks(sh, corner_of):
    """The open borders of a shell of patches: for each the list of (edge, the net's point where it begins), in the patches' own direction. corner_of: the net's
    point of each corner."""
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopExp import TopExp, TopExp_Explorer
    from OCP.TopoDS import TopoDS

    uses = {}
    ex = TopExp_Explorer(sh, TopAbs_EDGE)
    while ex.More():
        e = TopoDS.Edge(ex.Current())
        uses.setdefault(e.TShape(), []).append(e)
        ex.Next()
    if any(len(v) > 2 for v in uses.values()):
        raise NoBorder("an edge has more than two faces")
    # (an edge used by one patch only is a border edge)
    start = {}
    for v in uses.values():
        if len(v) == 1:
            a, b = TopExp.FirstVertex_s(v[0], True), TopExp.LastVertex_s(v[0], True)
            k = corner_of[a.TShape()]
            if k in start:
                raise NoBorder("a pinched border")
            start[k] = (v[0], corner_of[b.TShape()])
    out = []
    while start:
        first = x = next(iter(start))
        lp = []
        while x in start:
            e, y = start.pop(x)
            lp.append((e, x))
            x = y
        if x != first:
            raise NoBorder("a border that doesn't close")
        out.append(lp)
    return out


def _match(loops, Vq, rims):
    """For each border loop of the net the rim nearest to it: the net's loops in the rims' order."""
    out = [None] * len(rims)
    for lp in loops:
        d = [float(np.median(r.nearest(Vq[lp])[0])) for r in rims]
        k = int(np.argmin(d))
        if out[k] is not None:
            raise NoBorder("two borders of the net at one rim")
        out[k] = lp
    return out


def fit_net(V, F, rims, tol, target, far, report=NULL, denser=DENSER, simple=False):
    """(cage, its points X, the border loops in the rims' order, what holds each loop's points, figures) of one area of a mesh, its borders held on the rims.
    simple: laid without the remesher. far: the farthest it may lie from the mesh. Among the figures "off": how far it does lie from it, either way, close to true."""
    from .meshio import compact, face_normals_areas
    from .smooth import fit_cage

    Vo, Fo = compact(V, F)

    def use(Vq, Q, loops):
        loops = _match(loops, Vq, rims)
        ways = {goes_round(r, Vq[lp])[0] for r, lp in zip(rims, loops)}
        if len(ways) > 1:
            raise NoBorder("the net's borders run different ways")
        if ways == {-1}:
            Q = Q[:, ::-1].copy()
            loops = _match(border_loops(Q), Vq, rims)
        Vq = Vq.copy()
        kinds, dev, gap = [], 0.0, 0.0
        for r, lp in zip(rims, loops):
            P, kind, d, off = fit_border(r, Vq[lp])
            Vq[lp] = P
            kinds.append(kind)
            dev, gap = max(dev, d), max(gap, off)
        if max(dev, gap) > far:
            raise NoBorder(f"its border strays {max(dev, gap):.3g} from the rim")
        return Vq, Q, loops, kinds, dev, gap

    if simple:
        Vq, Q, loops, kinds, dev, gap = simple_open(Vo, Fo, target, len(rims), use, report)
    else:
        Vq, Q, loops, kinds, dev, gap = remesh_open(Vo, Fo, target, len(rims), use, report, denser=denser)
    corners = [int(v) for lp, k in zip(loops, kinds) for v in lp[k == CORNER]]
    cage = OpenCage(Vq, Q, loops, corners)
    report.log(f"Fitting {cage.nq} surface patches, {sum(map(len, loops))} of them held on the borders "
               f"({len(corners)} sharp corners; the borders are followed within {dev:.3g})")
    Vf, Ff = _filled(Vo, Fo, float(np.sqrt(face_normals_areas(Vo, Fo)[1].sum() / cage.nq)))
    X, d99, dmax, _ = fit_cage(cage, Vf, Ff, report=report, held=cage.held)
    back = _off_mesh(cage, X, Vf, Ff)
    dmax = max(dmax, dev, back)
    off = max(dev, back, _mesh_off(cage, X, Vf, Ff))
    report.log(f"Surface deviation: 99% within {d99:.3g}, max {off:.3g}")
    if dmax > far:
        raise Strays("the net strays from the mesh")
    net = cage, X, loops, kinds, {"dev99": d99, "devmax": dmax, "rim": dev, "gap": gap, "off": off}
    folded = _folded(cage, X, Vf, Ff)
    if folded > 0:
        raise Folds(net, folded)
    return net


def net_faces(cage, X, loops, kinds, verts, tol, report=NULL):
    """(faces, for each rim the edges of each of its stretches) of a fitted net. verts: for each rim the solid's corner at each stretch's begin, or None."""
    from OCP.BRep import BRep_Builder
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    from .patchmerge import build_merged_shell
    from .smooth import _shell_ok, build_bezier_shell

    given, ends = {}, []
    for lp, hold in zip(loops, cage.at_stretch):
        ends.append([None if k is None else int(lp[k]) for k in hold])
    B = BRep_Builder()
    for vs, es in zip(verts, ends):
        for v, k in zip(vs, es):
            if v is not None:
                B.UpdateVertex(v, tol)          # (the net's edges hold to the tolerance only, and so must the corner they share)
                given[k] = v
    sh = None
    try:
        made = dict(given)
        sh, nf = build_merged_shell(cage, X, tol, verts=made)
        if not _shell_ok(sh):
            report.log("The merged surfaces failed the check, so the individual patches were kept.")
            sh = None
        else:
            report.log(f"Merged {cage.nq} patches into {nf} surfaces")
    except Exception as e:
        faults.caught(e)
        report.log(f"Patch merging skipped ({e})")
        sh = None
    if sh is None:
        made = dict(given)
        sh, nf = build_bezier_shell(cage, X, tol, verts=made)
    corner_of = {v.TShape(): k for k, v in made.items()}
    of = np.full(cage.nv, -1)
    for i, lp in enumerate(loops):
        of[lp] = i
    out = [None] * len(loops)
    for walk in _walks(sh, corner_of):
        i = int(of[walk[0][1]])
        at = {k: n for n, (_, k) in enumerate(walk)}
        if ends[i] == [None]:
            out[i] = [[e for e, _ in walk]]
            continue
        cuts = [at[k] for k in ends[i]]
        walk = walk[cuts[0]:] + walk[:cuts[0]]
        cuts = [(c - cuts[0]) % len(walk) for c in cuts] + [len(walk)]
        if any(b <= a for a, b in zip(cuts, cuts[1:])):
            raise NoBorder("the border's stretches are out of order")
        out[i] = [[e for e, _ in walk[a:b]] for a, b in zip(cuts, cuts[1:])]
    if any(x is None for x in out):
        raise NoBorder("a border got lost")
    faces = []
    ex = TopExp_Explorer(sh, TopAbs_FACE)
    while ex.More():
        faces.append(TopoDS.Face(ex.Current()))
        ex.Next()
    return faces, out


def pieces(seg, free):
    """The free triangles as pieces that share no edge: [triangles]."""
    from scipy.sparse.csgraph import connected_components

    nb = np.asarray(seg.nb)
    f, k = np.nonzero((nb >= 0) & free[:, None])
    g = nb[f, k]
    m = free[g]
    lab = connected_components(sparse.coo_matrix((np.ones(int(m.sum())), (f[m], g[m])), shape=(len(free), len(free))), directed=False)[1]
    ids = np.flatnonzero(free)
    ids = ids[np.argsort(lab[ids], kind="stable")]
    return np.split(ids, np.flatnonzero(np.diff(lab[ids])) + 1) if len(ids) else []


def _points_for(area, rim):
    """Cage points a net over this area needs for the remesher to leave a rim of this length open."""
    return area * (ROOMY * FILLED / max(rim, 1e-300)) ** 2


def _worth_a_border(shell, seg, found, whole):
    """The found surfaces without the flats that are too small for the net and too soft to miss: the tip of a dome, one ring of facets round it, asked for a net four
    times as dense. One with no sharp edge at its rim is left to the net, which runs over it as the skin around it does; one with a sharp edge keeps its border."""
    from .quicksweep import SHARP_DEG

    nb, fn, fa = np.asarray(seg.nb), seg.fn, seg.fa
    free = np.ones(len(shell.F), dtype=bool)
    for _, tris in found:
        free[tris] = False
    area = float(fa[free].sum())
    out = []
    for s, tris in found:
        if s.kind == "plane":
            t, k = np.nonzero(~np.isin(nb[tris], tris))
            other = nb[tris[t], k]
            p = shell.V[shell.F[tris[t]]]
            rim = float(np.linalg.norm(p[np.arange(len(t)), (k + 1) % 3] - p[np.arange(len(t)), k], axis=1).sum())
            soft = (fn[tris[t]] * fn[other]).sum(1).min() > np.cos(np.radians(SHARP_DEG))
            if soft and free[other].all() and _points_for(area, rim) > whole * area / fa.sum():
                continue
        out.append((s, tris))
    return out


def net_shell(shell, seg, found, tol, budget, report=NULL):
    """The shell with the plain surfaces found on it as what they are and one net over each piece between them, or NoBorder.
    found: [(surface, triangles)] (quicksweep.find); budget: the cage points one closed net would have."""
    from OCP.BRep import BRep_Tool

    from .meshio import face_normals_areas
    from .smooth import _shell_ok
    from .topology import RegionGraph

    V, F = shell.V, shell.F
    # (as many patches to the area as one closed net has: the plain surfaces' share of them is not spent elsewhere)
    whole = max(24, min(budget, len(V) // 2 if len(V) > 200 else budget))
    n = len(found)
    found = _worth_a_border(shell, seg, found, whole)
    if len(found) < n:
        report.log(f"{n - len(found)} small flat{'s' if n - len(found) != 1 else ''} without a sharp edge {'are' if n - len(found) != 1 else 'is'} left to the smooth surfaces")
    if not found:
        raise NoBorder("no plain surface is large enough")
    regions, label = [], np.full(len(F), -1, np.int64)
    for s, tris in found:
        s.locked = True
        label[tris] = len(regions)
        regions.append(cad.Region(s, np.asarray(tris, np.int64), seg.sense_of(s, tris)))
    parts = pieces(seg, label < 0)
    for tris in parts:
        label[tris] = len(regions)
        regions.append(cad.Region(_Net(), tris, 1))
    fa = face_normals_areas(V, F)[1]
    ext = float(np.linalg.norm(np.ptp(V, axis=0)))
    figures = []
    folded = [0.0]      # (the area of the folded nets taken so far)
    closed = {}

    def no_worse_than_closed(area, times):
        """Would one closed net, which the file gets otherwise, fold back over more than this? (At the sharp inner corner of a bend every net folds, the closed one over the most: on a
        bent pipe over 7.6, against 1.5 to 2.6. To refuse the net there would give the user more folds, and no flats.) times: how much denser than asked: the closed one is taken as
        dense, as its second try is (on a fluted vase its first folds over 25 and its second over 350, the one that ends at the foot over 42)."""
        if times not in closed:
            from .smooth import closed_net
            try:
                cage, X = closed_net(shell, int(times * whole), report)[:2]
                closed[times] = (_folded(cage, X, *_filled(V, F, float(np.sqrt(fa.sum() / cage.nq))), [(r.prim, r.sense) for r in regions[:len(found)]], FAR * ext))
            except SmoothError:
                closed[times] = 0.0
        return area <= closed[times]

    def lay(r, rims, verts):
        tris = regions[r].faces
        area = float(fa[tris].sum())
        # (a narrow piece, as wide as twice its area through its rims' length, needs two patches across it)
        round_ = sum(rim.length for rim in rims)
        need = max(round_ ** 2 / area, _points_for(area, min(rim.length for rim in rims)))
        share, need = whole * area / fa.sum(), min(need, DENSER[-1] * whole)
        report.log(f"Quad remeshing {len(tris)} triangles between {len(rims)} border{'s' if len(rims) != 1 else ''}")
        flats = [(s.origin, s.normal, [asm.V[asm.rg.loop_vertices(lp)] for lp in asm.rg.region_loops[q]]) for q, s in enumerate(asm.surfaces) if s.kind == "plane"]
        was, unusable, bent, net, why = 0, 0, [], None, None

        def fit(target, denser, simple=False):
            got = fit_net(V, F[tris], rims, tol, target, FAR * ext, report, denser, simple)
            if _through(*got[:2], flats, max(tol, got[4]["rim"])):
                raise Strays("the net comes through a flat")
            return got

        def folded_one(times=1.0):
            """The net that folds least, if a closed one folds more; else None."""
            best = min(bent, key=lambda b: b.area, default=None)
            if best is None or not no_worse_than_closed(folded[0] + best.area, times):
                return None
            folded[0] += best.area
            report.log(f"Every net folds back on itself somewhere here, one without the plain surfaces over an area of {closed[times]:.3g}; the one that folds least is taken ({best.area:.3g})")
            return best.net

        def note(e):
            if isinstance(e, Folds) and not _through(*e.net[:2], flats, max(tol, e.net[4]["rim"])):
                bent.append(e)
        for k in COARSER + (1.0,) + DENSER:
            target = int(max(k * share, need * max(k, 1.0), 24))
            if target == was or unusable >= 2 and k < 1:       # (two coarse ones that the remesher couldn't lay: the asked number next, and the densest)
                continue
            was, last = target, k == DENSER[-1]
            try:
                net = fit(target, () if k < 1 else DENSER[-1:] if unusable >= 2 else DENSER)
                if net[4]["off"] <= tol or k >= 1:
                    break
                report.log(f"That is over the tolerance of {tol:.3g}; a denser one is tried")
            except NoBorder as e:
                net, why = None, e
                note(e)
                unusable += not isinstance(e, Strays)
                if last or k >= 1 and not isinstance(e, Strays):
                    break
                report.log(f"{str(e)[0].upper()}{str(e)[1:]}; a denser one is tried")
        if net is None:
            net = folded_one()
        if net is None and not isinstance(why, Strays):
            report.log(f"The quad remesher couldn't lay a net that ends here ({why}), so a simpler patch layout is tried")
            for k in SIMPLER:
                try:
                    net = fit(int(k * max(share, need, 24)), (), True)
                    break
                except Strays as e:
                    note(e)
                    net, why = folded_one(k), e
                    if net is not None:
                        break
                    report.log(f"{str(e)[0].upper()}{str(e)[1:]}" + ("; a denser one is tried" if k < SIMPLER[-1] else ""))
        if net is None:
            raise why
        cage, X, loops, kinds, info = net
        cage.at_stretch = []
        for rim, lp in zip(rims, loops):
            # (the held border points come in the order of the rim's places, the stretches' begins among them)
            pts = (cage.Corner @ X)[lp]
            hold = []
            for (P, _, _, pin, _) in rim.stretches:
                if not pin:
                    hold.append(None)
                    continue
                d = np.linalg.norm(pts - P[0], axis=1)
                k = int(d.argmin())
                if d[k] > 1e-6 * ext:
                    raise NoBorder("a corner of the rim got no border point")
                hold.append(k)
            cage.at_stretch.append(hold)
        figures.append(info)
        return net_faces(cage, X, loops, kinds, verts, tol, report)

    asm = NetAssembler(V, RegionGraph(V, F, label, shell.topo), regions, tol, lay, report)
    asm.touch = getattr(seg, "touch", None)
    asm.horn_floor = seg._horn_floor()
    faces = asm.build()
    if asm.failed_regions:
        raise NoBorder(f"{len(asm.failed_regions)} of the plain surfaces couldn't be built ({asm.failed_regions[0][1]})")
    sh = asm.shell_from_faces(faces)
    if not BRep_Tool.IsClosed_s(sh):        # (every face of a shell can be sound, and the solid's volume near, with one of them missing)
        raise NoBorder("a face is missing")
    sh.Closed(True)
    if not _shell_ok(sh):
        raise NoBorder("the result failed the check")
    info = {k: max(f[k] for f in figures) for k in ("dev99", "devmax", "rim", "gap")} if figures else {}
    report.log(f"Built {len(found)} plain surfaces and {len(faces) - len(found)} smooth ones over {len(parts)} piece{'s' if len(parts) != 1 else ''}")
    return sh, {"patches": len(faces), "plain": len(found), **info}
