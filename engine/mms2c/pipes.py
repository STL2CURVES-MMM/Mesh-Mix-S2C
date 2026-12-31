# Modified 2026-12-30 (EFF_PIPES_KEPT, standing on, speed only): the pipes a worker process joined ahead of their turn are kept, made of this process's own pieces (_kept_in_turn).
# (EFF_SPINE_SUMS, standing on, speed only): a spine's small system is summed directly, not through two sparse products (_through).
# Modified 2026-12-28 (EFF_JOIN_POOL, standing on, speed only): add_pipes learns from the worker processes which chains join nothing (_nothing_joins).
# Modified 2026-12-23 (DESIGN_FIT_EDGE, off by default): the fit's own tests read the limit
# fitedge.limit gives (in pipes.fit: the acceptance test and the hug test), today's FIT_DEV without the switch.
# 2026-12-23 16:44: DESIGN_FIT_EDGE=2 also puts MIN_SPAN, MARGIN_MM and the hug test's BULGE_MM on the region's edge.
# Modified 2026-11-21 (design-intent prototype, NOT FOR MERGING; with DESIGN_PIPE_SIMPLE=1): on a mesh that states its surfaces, a pipe whose corners a torus or cylinder holds at the measured precision becomes that surface (simple_pipes).
"""
Fillets along curved edges, as pipes.

A constant-radius fillet is the surface a ball sweeps as it rolls along an edge touching
both faces: a tube round the path of the ball's centre (its spine). Along a straight edge
that is a cylinder, along a circular one a torus. Along any other edge (a flat face
meeting a tilted cylinder, whose spine is then an ellipse, or a spline-shaped outline) no
simple surface fits, and detection covers the fillet with narrow pieces of tori,
cylinders and spheres of the fillet's radius, each fitting a short stretch and each
centred somewhere else, with freeform pieces and blends between them. Here such a chain
becomes one tube round a fitted spine: a cubic B-spline through the ball centres (read
off the pieces' own surfaces), refined until the tube passes within FIT_DEV of every mesh
corner (minimising the corners' distances to the tube, each corner's parameter corrected
to its foot point on the spine between steps: Hoschek, "Intrinsic parametrization for
approximation", CAGD 1988). The face is a B-spline surface sampled from the tube, its
cross-sections laid out in a rotation-minimising frame (Wang, Juettler, Zheng and Liu,
"Computation of rotation minimizing frames", ACM TOG 2008).
"""
import functools
import math
import os

import numpy as np
from mmm import faults
from mmm import keptcheck
import scipy.sparse as sp
from scipy.interpolate import BSpline
from scipy.sparse.csgraph import connected_components, minimum_spanning_tree, shortest_path
from scipy.spatial import cKDTree

from . import freeform
from . import fitedge
from . import progress
from .accuracy import scale
from .features import Feature, Revolved, Sphere, _right_vectors

FIT_DEV = 0.002 * scale("pipes")  # mm: the tube passes this close to every mesh corner of its area
MAX_RADIUS = 10.0               # mm: fillets up to this radius
CHAIN_PIECES = 5                # a pipe is at most this many cylinders and tori in a row ...
CHAIN_REACH = 1.0               # ... each reaching this many radii along its spine
LONG_STRAIGHT = 5.0             # radii: a cylinder piece this long is a straight fillet, never a pipe's
REAL_SIDE_SHARE = 0.25          # a face beside a piece counts as its side if it shares this share of the main side's edges
SAME_RADIUS = 0.02              # pieces whose radii differ by less than this share are one fillet's
SAME_SPINE = 0.01               # mm: pieces whose spines lie this close are one surface's
MIN_SPAN = 0.5                  # mm: spine knots no closer than this
MARGIN = 0.05                   # share of the spine's length (plus MARGIN_MM) the tube reaches past its corners
MARGIN_MM = 0.5
ANGLE_MARGIN = math.radians(10)     # ...and how much further round it reaches
ENDS = 0.01                     # radii: a point further than this past a spine end isn't over the tube
SMOOTHING = 1e-6                # penalty weight on the spine's bending: only settles it where corners are sparse
EVEN_SPEED = 0.01               # ...and (relative to that) on its speed changing
MIN_FACETS = 100                # a pipe joining no two pieces must take in at least this many facets
ORDER_LINKS = 6                 # ball centres are ordered along the spine through their nearest this many
JOIN_POOL = os.environ.get("EFF_JOIN_POOL", "0") == "1"   # speed only (2026-12-28, standing on): the chains that join nothing are found out in the workers, see _nothing_joins
JOIN_POOL_SEEDS = 8             # chains: with fewer than this to try, they are tried in this process (one takes 0.1 to 0.3 s)
PIPES_KEPT = os.environ.get("EFF_PIPES_KEPT", "0") == "1"   # speed only (2026-12-30, standing on): and what the others join is kept from there too, see _kept_in_turn
SPINE_SUMS = os.environ.get("EFF_SPINE_SUMS", "0") == "1"   # speed only (2026-12-30, standing on): see _through
SEED_HELPERS = 3                # a piece too small to fit a tube alone tries this many neighbours with it
NEAR = 0.3                      # radii: a piece this far off a chain's tube so far isn't tried with it
GROW_COS = math.cos(math.radians(10))   # a facet a pipe takes in faces within 10 deg of it


class Pipe:
    """A tube of radius r round the spine c(s), a cubic B-spline (knots t, control points
    C, s roughly arc length). signed(p): the distance from the spine less r (positive away
    from it), normal(p) with it."""
    kind = "pipe"
    line = circle = None

    def __init__(self, t, C, r):
        self.t, self.C, self.r = np.asarray(t, float), np.asarray(C, float), float(r)
        self.rim_dev = 0.0      # how far the outline's corners are off the surface (mm)
        self.dev = 0.0          # ...and the farthest corner
        self.n0 = None          # the frame's first normal: the corners' angles centre on 0
        self.angles = (-math.pi, math.pi)   # how far round the spine the corners reach
        self.reach = (self.lo, self.hi)     # ...and how far along it
        self._cache = self._surface = None

    def __getstate__(self):
        state = dict(self.__dict__)
        state["_cache"] = state["_surface"] = None      # (kd-tree and OpenCascade objects)
        return state

    @property
    def lo(self):
        return float(self.t[3])

    @property
    def hi(self):
        return float(self.t[-4])

    def _spline(self):
        if self._cache is None:
            c = BSpline(self.t, self.C, 3)
            n = int(min(20000, max(200, math.ceil((self.hi - self.lo) / (self.r / 8)))))
            s = np.linspace(self.lo, self.hi, n)
            self._cache = {"c": c, "c1": c.derivative(), "c2": c.derivative(2), "s": s, "tree": cKDTree(c(s))}
        return self._cache

    def spine(self, s, der=0):
        return self._spline()[("c", "c1", "c2")[der]](np.asarray(s, float))

    def foot(self, P, s=None):
        """Each point's foot-point parameter on the spine (Newton steps from the nearest
        of a dense row of spine points, or from s)."""
        cache = self._spline()
        P = np.atleast_2d(np.asarray(P, float))
        if s is None:
            s = cache["s"][cache["tree"].query(P)[1]]
        return _foot(cache["c"], cache["c1"], cache["c2"], P, s, self.lo, self.hi)

    def _offset(self, P):
        P = np.atleast_2d(np.asarray(P, float))
        V = P - self.spine(self.foot(P))
        return V, np.linalg.norm(V, axis=1)

    def signed(self, P):
        return self._offset(P)[1] - self.r

    def inside(self, P):
        """Whether each point lies across the tube from its spine within the spine's domain
        (not past either end, where signed() measures to the end's ball) and within the
        angles surface() covers: the surface a face is built on (merged engine: see
        merged.OurSurface)."""
        P = np.atleast_2d(np.asarray(P, float))
        s = self.foot(P)
        T = self.spine(s, 1)
        T = T / np.maximum(np.linalg.norm(T, axis=1), 1e-12)[:, None]
        along = np.einsum("ij,ij->i", P - self.spine(s), T)
        a = self.angle(P, s)
        return ((np.abs(along) <= ENDS * self.r) & (a >= self.angles[0] - ANGLE_MARGIN)
                & (a <= self.angles[1] + ANGLE_MARGIN))

    def normal(self, P):
        V, d = self._offset(P)
        return V / np.maximum(d, 1e-12)[:, None]

    def frames(self, s):
        """Unit tangent, normal and binormal at the parameters s: a rotation-minimising
        frame along the spine from n0 (double reflection over a dense row of spine
        points, interpolated between them)."""
        cache = self._spline()
        if "N" not in cache:
            S = cache["s"]
            X, T = cache["c"](S), cache["c1"](S)
            T = T / np.linalg.norm(T, axis=1)[:, None]
            N = np.zeros_like(X)
            n = self.n0 if self.n0 is not None else _square(T[0])
            N[0] = _unit(n - (n @ T[0]) * T[0])
            for i in range(len(S) - 1):
                v1 = X[i + 1] - X[i]
                c1 = v1 @ v1
                if c1 < 1e-24:
                    N[i + 1] = N[i]
                    continue
                rl = N[i] - (2 / c1) * (v1 @ N[i]) * v1
                tl = T[i] - (2 / c1) * (v1 @ T[i]) * v1
                v2 = T[i + 1] - tl
                c2 = v2 @ v2
                N[i + 1] = rl - (2 / c2) * (v2 @ rl) * v2 if c2 > 1e-24 else rl
            cache["N"] = N
        S, N = cache["s"], cache["N"]
        s = np.clip(np.asarray(s, float), S[0], S[-1])
        i = np.clip(np.searchsorted(S, s) - 1, 0, len(S) - 2)
        w = ((s - S[i]) / (S[i + 1] - S[i]))[:, None]
        T = cache["c1"](s)
        T = T / np.linalg.norm(T, axis=1)[:, None]
        n = (1 - w) * N[i] + w * N[i + 1]
        n = n - np.einsum("ij,ij->i", n, T)[:, None] * T
        n = n / np.linalg.norm(n, axis=1)[:, None]
        return T, n, np.cross(T, n)

    def angle(self, P, s=None):
        """How far round the spine each point is from the frame's normal (radians)."""
        P = np.atleast_2d(np.asarray(P, float))
        s = self.foot(P) if s is None else s
        V = P - self.spine(s)
        _, N, B = self.frames(s)
        return np.arctan2(np.einsum("ij,ij->i", V, B), np.einsum("ij,ij->i", V, N))

    def point(self, s, a):
        s, a = np.asarray(s, float), np.asarray(a, float)
        _, N, B = self.frames(s)
        return self.spine(s) + self.r * (np.cos(a)[:, None] * N + np.sin(a)[:, None] * B)

    def surface(self):
        """The tube over the spine's whole domain and the corners' angles (plus a margin)
        as an OpenCascade B-spline surface, approximated within 1e-5 mm."""
        if self._surface is None:
            self._surface = _sampled_surface(self)
        return self._surface

    def face(self):
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
        surface = self.surface()
        if surface is None:
            return None
        u0, u1, v0, v1 = surface.Bounds()
        maker = BRepBuilderAPI_MakeFace(surface, u0, u1, v0, v1, 1e-7)
        return maker.Face() if maker.IsDone() else None


def _unit(v):
    return v / np.linalg.norm(v)


def _square(t):
    """Some unit vector square to t."""
    e = np.eye(3)[int(np.argmin(np.abs(t)))]
    return _unit(e - (e @ t) * t)


def _foot(c, c1, c2, P, s, lo, hi, steps=5):
    for _ in range(steps):
        V = c(s) - P
        d1, d2 = c1(s), c2(s)
        f = np.einsum("ij,ij->i", V, d1)
        g = np.einsum("ij,ij->i", d1, d1)
        fp = np.maximum(g + np.einsum("ij,ij->i", V, d2), 0.1 * g)
        s = np.clip(s - f / np.maximum(fp, 1e-300), lo, hi)
    return s


def _knots(lo, hi, n, k=3):
    return np.r_[[lo] * k, np.linspace(lo, hi, n + 1), [hi] * k]


@functools.lru_cache(maxsize=256)
def _penalty(m):
    """Third differences of the control points (the bending changing: where corners are
    sparse, and past the last corners, the spine keeps curving as it did), and weakly
    second differences (the control points' spacing changing: past the last corners
    nothing else keeps the spine's speed even). One coordinate's: they don't mix."""
    out = np.zeros((m, m))
    D = np.eye(m)
    for order in range(1, min(3, m - 1) + 1):
        D = D[1:] - D[:-1]
        if order >= 2:
            out += (1.0 if order == 3 else EVEN_SPEED) * (D.T @ D)
    out.flags.writeable = False
    return out


def _through(s, Q, t):
    """Control points of the spline (knots t) passing closest to the points Q at s
    (each coordinate on its own: a small dense system, solved for all three at once)."""
    m = len(t) - 4
    B = BSpline.design_matrix(np.clip(s, t[3], t[-4]), t, 3).tocsr()
    if SPINE_SUMS:
        # (a pipe is refined in some forty steps, and each step's two sparse products of a few hundred rows took longer to set up than to sum. The
        # same products added point after point, so the same to the last bit)
        at, b = B.indices.reshape(-1, 4).astype(np.int64), B.data.reshape(-1, 4)
        BB = np.bincount((at[:, :, None] * m + at[:, None, :]).ravel(), (b[:, :, None] * b[:, None, :]).ravel(), m * m).reshape(m, m)
        BQ = np.stack([np.bincount(at.ravel(), (b * Q[:, k, None]).ravel(), m) for k in range(Q.shape[1])], axis=1)
    else:
        BB, BQ = (B.T @ B).toarray(), B.T @ Q
    A = BB + SMOOTHING * max(len(s) / m, 1.0) * _penalty(m) + 1e-12 * np.eye(m)
    return np.linalg.solve(A, BQ)


def _refine(P, s, t, C, r, steps=40):
    """The control points moved so the tube of radius r passes closest to the points P:
    each step finds every point's foot on the spine and the ball centre a radius in from
    it towards the spine, and fits the spline through those centres at those feet (point
    distance minimisation: steady, each step lowering the summed squared distances; a
    Newton step on the distances alone let the spine slide along itself and run away).
    (C, s, each point's distance off the tube)."""
    lo, hi = t[3], t[-4]
    for _ in range(steps):
        c = BSpline(t, C, 3)
        s = _foot(c, c.derivative(), c.derivative(2), P, s, lo, hi)
        V = P - c(s)
        d = np.maximum(np.linalg.norm(V, axis=1), 1e-12)
        new = _through(s, P - (r / d)[:, None] * V, t)
        moved = float(np.abs(new - C).max())
        C = new
        if moved < 1e-5:
            break
    c = BSpline(t, C, 3)
    s = _foot(c, c.derivative(), c.derivative(2), P, s, lo, hi)
    return C, s, np.linalg.norm(P - c(s), axis=1) - r


def _order(Q, h):
    """A parameter for each of the points Q, which lie along one open curve: arc length
    along the longest path through a spanning tree of them (smoothed); None if they
    don't form one open curve (a branch, a closed loop). The tree links each point to
    its nearest few whatever the distance: on a coarse mesh the corners lie far apart
    along a fillet compared with its radius."""
    keys = np.floor(Q / h).astype(np.int64)
    _, inv = np.unique(keys, axis=0, return_inverse=True)
    inv = inv.ravel()
    n = int(inv.max()) + 1
    R = np.zeros((n, 3))
    np.add.at(R, inv, Q)
    R /= np.bincount(inv, minlength=n)[:, None]
    if n < 2:
        return None
    k = min(ORDER_LINKS, n - 1)
    dist, idx = cKDTree(R).query(R, k + 1)
    rows = np.repeat(np.arange(n), k)
    w = dist[:, 1:].ravel() + 1e-9
    tree = minimum_spanning_tree(sp.csr_matrix((w, (rows, idx[:, 1:].ravel())), shape=(n, n)))
    if connected_components(tree, directed=False)[0] > 1:
        return None
    a = int(np.argmax(shortest_path(tree, directed=False, indices=0)))
    dist, pred = shortest_path(tree, directed=False, indices=a, return_predecessors=True)
    path = [int(np.argmax(dist))]
    while path[-1] != a:
        path.append(int(pred[path[-1]]))
    X = R[path]
    for _ in range(3):
        X[1:-1] = (X[:-2] + 2 * X[1:-1] + X[2:]) / 4
    step = np.linalg.norm(np.diff(X, axis=0), axis=1)
    length = float(step.sum())
    if length < 4 * h or np.linalg.norm(X[-1] - X[0]) < 0.2 * length:
        return None         # (too short, or curling round into a loop)
    cum = np.r_[0.0, np.cumsum(step)]
    # each point's place along the path: its foot on the nearest of the segments
    near = cKDTree(X).query(Q)[1]
    best_d = np.full(len(Q), np.inf)
    best_s = np.zeros(len(Q))
    for j in (near - 1, near):
        j = np.clip(j, 0, len(X) - 2)
        A, AB = X[j], X[j + 1] - X[j]
        f = np.clip(np.einsum("ij,ij->i", Q - A, AB) / np.maximum(np.einsum("ij,ij->i", AB, AB), 1e-24), 0, 1)
        dd = np.linalg.norm(Q - A - f[:, None] * AB, axis=1)
        better = dd < best_d
        best_d[better], best_s[better] = dd[better], (cum[j] + f * step[j])[better]
    if best_d.max() > max(4 * h, float(np.median(step))):
        return None         # (a branch off the path: not one curve)
    return best_s


def fit(mesh, facets, r, guess):
    """A Pipe of radius r through the facets' corners, or (None, None). guess(V): a first
    guess at the ball centre for each corner (mesh vertex ids V). Also returns how far it
    strays at most from the corners."""
    facets = np.asarray(facets)
    tids = np.concatenate([mesh.ftris[f] for f in facets])
    T = mesh.tris[tids]
    lim = fitedge.limit(mesh, T, FIT_DEV)    # (DESIGN_FIT_EDGE: in proportion to these facets' edge; else FIT_DEV)
    k = fitedge.lengths(mesh, T)             # (DESIGN_FIT_EDGE=2: the lengths below on the same yardstick; else 1)
    V, local = np.unique(T, return_inverse=True)
    local = local.reshape(-1, 3)
    P = mesh.pts[V]
    Q = guess(V)
    s = _order(Q, max(r / 4, 0.05))
    if s is None:
        return None, None
    edges = np.sort(np.concatenate([local[:, [0, 1]], local[:, [1, 2]], local[:, [2, 0]]]), axis=1)
    uniq, counts = np.unique(edges, axis=0, return_counts=True)
    rim = np.zeros(len(V), bool)
    rim[uniq[counts == 1].ravel()] = True
    length = float(np.ptp(s))
    margin = MARGIN * length + MARGIN_MM * k
    lo, hi = float(s.min()) - margin, float(s.max()) + margin
    # (no more knots than one for every four corners, nor closer than MIN_SPAN)
    cap = max(1, min(math.ceil((hi - lo) / (MIN_SPAN * k)), len(V) // 4))
    span = (hi - lo) / 4
    while True:
        n = int(min(cap, max(1, math.ceil((hi - lo) / span))))
        for _ in range(3):
            t = _knots(lo, hi, n)
            C = _through(s, Q, t)
            C, s_fit, gap = _refine(P, s, t, C, r)
            # (the spine can slide along itself as it settles, the corners' feet with
            # it: the domain is laid round where they end up, the tube reaching past
            # them at both ends)
            if s_fit.min() - lo >= margin / 2 and hi - s_fit.max() >= margin / 2:
                break
            s = s_fit
            lo, hi = float(s.min()) - margin, float(s.max()) + margin
        dev = float(np.abs(gap).max())
        model = Pipe(t, C, r)
        room = s_fit.min() - t[3] >= margin / 4 and t[-4] - s_fit.max() >= margin / 4
        if dev <= lim and room and _settle_frame(model, P, s_fit) \
                and freeform._hugs(model, mesh, tids, T, local, P, lim, freeform.BULGE_MM * k):
            model.reach = (float(s_fit.min()), float(s_fit.max()))
            model.dev = dev
            model.rim_dev = float(np.abs(gap[rim]).max()) if rim.any() else dev
            return model, dev
        if n >= cap:
            return None, None
        span /= 2


def _settle_frame(model, P, s):
    """Turn the frame so the corners' angles centre on 0, and note how far round they
    reach; False if they go most of the way round (not a fillet)."""
    T0 = _unit(model.spine(np.array([model.lo]), 1)[0])
    model.n0 = _square(T0)
    model._cache = None
    a = model.angle(P, s)
    mid = math.atan2(float(np.sin(a).mean()), float(np.cos(a).mean()))
    _, N, B = model.frames(np.array([model.lo]))
    model.n0 = math.cos(mid) * N[0] + math.sin(mid) * B[0]
    model._cache = None
    a = model.angle(P, s)
    if np.ptp(a) > math.radians(300):
        return False
    model.angles = (float(a.min()), float(a.max()))
    return True


def _sampled_surface(model):
    r = model.r
    a0, a1 = model.angles[0] - ANGLE_MARGIN, model.angles[1] + ANGLE_MARGIN
    # (cross-sections evenly spaced along the spine, not in its parameter)
    fine = np.linspace(model.lo, model.hi, 4001)
    run = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(model.spine(fine), axis=0), axis=1))]
    S = np.interp(np.linspace(0, run[-1], max(9, math.ceil(run[-1] / min(r / 3, 0.5)) + 1)), run, fine)
    A = np.linspace(a0, a1, max(9, math.ceil((a1 - a0) / math.radians(7.5)) + 1))
    return freeform.approximate(model.point, S, A)


def tube_radius(model):
    """The radius of the tube a piece's surface is (a cylinder's, a torus's tube's, a
    sphere's), or None."""
    if isinstance(model, Sphere):
        return model.r
    if isinstance(model, Revolved):
        if model.line:
            return model.line[0] if model.line[1] == 0 else None
        return model.circle[2]
    return None


def _same_spine(m1, m2):
    """Are the two pieces' surfaces one (same centre, axis, ring)?"""
    if isinstance(m1, Sphere) or isinstance(m2, Sphere):
        return isinstance(m1, Sphere) and isinstance(m2, Sphere) and np.linalg.norm(m1.c - m2.c) <= SAME_SPINE
    if bool(m1.line) != bool(m2.line) or np.linalg.norm(np.cross(m1.d, m2.d)) > 1e-3:
        return False
    if m1.line:
        gap = m2.a - m1.a
        return np.linalg.norm(gap - (gap @ m1.d) * m1.d) <= SAME_SPINE
    (rc1, zc1, _), (rc2, zc2, _) = m1.circle, m2.circle
    return abs(rc1 - rc2) <= SAME_SPINE and np.linalg.norm(m1.a + zc1 * m1.d - m2.a - zc2 * m2.d) <= SAME_SPINE


def _real(mesh, features, owner, k, mates):
    """Is piece k a real cylinder or torus fillet rather than one standing in for a
    stretch of a fillet along a curve? A real one lies between faces that agree with it:
    a cylinder's (the two it is widest against) run along its axis (planes along it,
    cylinders beside it), a torus's turn round its axis (planes square to it, cylinders,
    cones and tori round it). One standing in sits against a face tilted to it, or
    against facets nothing explains. (mates: the same-radius pieces, not counted.)"""
    m = features[k].model
    if isinstance(m, Sphere):
        return False
    count = {}
    for a in features[k].facets.tolist():
        for b in mesh.nbrs[a]:
            o = int(owner[b])
            if o == k or o in mates:
                continue
            key = o if o >= 0 else (-1 if len(mesh.ftris[b]) == 1 else -2 - b)
            count[key] = count.get(key, 0) + len(mesh.shared.get((min(a, b), max(a, b)), ()))
    sides = sorted(count, key=lambda x: -count[x])[:2]
    if not sides:
        return False
    # (a side is what runs along it, not a speck at its end: a box's 63 mm edge fillet
    # touched a few loose facets of the corner ball at one end, 3 edges against 24, and
    # went into a pipe with the corner's pieces)
    sides = [x for x in sides if count[x] >= REAL_SIDE_SHARE * count[sides[0]]]
    for key in sides:
        if key == -1:
            return False        # (loose curved facets: a surface nothing explained)
        if key <= -2:
            n = mesh.fn[-2 - key]
            if (abs(n @ m.d) < 0.9998) if m.circle else (abs(n @ m.d) > 0.02):
                return False
            continue
        m2 = features[key].model
        if not isinstance(m2, Revolved) or np.linalg.norm(np.cross(m.d, m2.d)) > 0.02:
            return False
        if m.circle:
            gap = m2.a - m.a
            if np.linalg.norm(gap - (gap @ m.d) * m.d) > 0.01 * max(m.circle[0], 1.0):
                return False
    return True


def _long_straight(mesh, f):
    """Is f a cylinder running LONG_STRAIGHT radii along its axis? A straight fillet: a
    cylinder fits a fillet along a curve only over a short stretch (bowing off it by
    L^2/8R, a micron over 0.6 mm round a 50 mm bend), so a long one is real whatever lies
    at its ends (a box's 62 mm bottom fillet, its sides judged by the many short edges
    to the corner pieces at its end, went into a pipe with them)."""
    m = f.model
    if not (isinstance(m, Revolved) and m.line and m.line[1] == 0):
        return False
    P = mesh.pts[np.unique(np.concatenate([mesh.fverts[g] for g in f.facets]))]
    return float(np.ptp((P - m.a) @ m.d)) >= LONG_STRAIGHT * m.line[0]


def simple_pipes(mesh, features):
    """DESIGN_PIPE_SIMPLE, on a mesh that states its surfaces (mesh.source_p): each pipe whose own corners a torus (its
    spine's control points on a circle) or a cylinder (on a line) holds, its median corner within
    features.SOURCE_LIM of the precision and its facets' middles within MAX_SAG, becomes that surface. A rolling-ball
    fillet along a circle is a torus; along any other path no simple surface holds it and it stays a pipe."""
    from . import features as F
    p = mesh.source_p
    out, n = [], 0
    for f in features:
        if not isinstance(f.model, Pipe):
            out.append(f)
            continue
        fac = np.asarray(f.facets)
        P = mesh.pts[np.unique(np.concatenate([mesh.fverts[a] for a in fac]))]
        C = np.asarray(f.model.C, float)
        guesses = []
        if len(C) >= 3:
            c0 = C.mean(0)
            _, sv, vt = np.linalg.svd(C - c0, full_matrices=False)
            guesses.append(F.Revolved(c0, vt[0], line=(f.model.r, 0)))       # a straight spine: a cylinder
            uv = (C - c0) @ vt[:2].T
            M = np.c_[2 * uv, np.ones(len(uv))]
            sol = np.linalg.lstsq(M, (uv ** 2).sum(1), rcond=None)[0]
            R = float(np.sqrt(max(sol[2] + sol[0] ** 2 + sol[1] ** 2, 0.0)))
            if R > f.model.r:
                cen = c0 + sol[0] * vt[0] + sol[1] * vt[1]
                guesses.append(F.Revolved(cen, vt[2], circle=(R, float(cen @ vt[2]), f.model.r)))  # a circular one: a torus
        best = None
        for g in guesses:
            try:
                m = F._tube_fit(P, g)
                med = float(np.median(np.abs(m.signed(P))))
            except Exception as fault:
                faults.caught(fault)
                continue
            if med <= F.SOURCE_LIM * p and (best is None or med < best[0])                     and not (np.abs(m.signed(mesh.fcent[fac])) > F.MAX_SAG).any():
                best = (med, m)
        if best is None:
            out.append(f)
            continue
        ok, outward, _ = F.Region(mesh, fac)._test(best[1], np.arange(len(fac)))
        if (outward != outward[0]).any():
            out.append(f)
            continue
        F._loose, F._anchored = True, True      # (the corners are the evidence)
        try:
            g = F._feature(mesh, best[1], fac, bool(outward[0]))
        finally:
            F._loose, F._anchored = False, False
        g.parts = tuple(getattr(f, "parts", ()) or ())
        out.append(g)
        n += 1
    if n:
        progress.step(f"{n} pipe(s) replaced by the torus or cylinder their corners lie on, as exactly as the mesh "
                      f"states its surfaces")
    mesh.__dict__["pipes_simple"] = mesh.__dict__.get("pipes_simple", 0) + n
    return out


def add_pipes(mesh, features):
    """The features with each chain of fillet pieces that one tube fits replaced by a
    pipe, which remembers the pieces (put back if its face can't be built)."""
    nf = len(mesh.farea)
    owner = np.full(nf, -1)
    for k, f in enumerate(features):
        owner[f.facets] = k
    radius = {}
    for k, f in enumerate(features):
        r = tube_radius(f.model)
        if r is not None and r <= MAX_RADIUS and f.kind in ("revolve", "trimmed"):
            radius[k] = r
    verts = {k: set(np.concatenate([mesh.fverts[g] for g in features[k].facets]).tolist()) for k in radius}
    touch = {k: set() for k in radius}
    by_vertex = {}
    for k in radius:
        for v in verts[k]:
            by_vertex.setdefault(v, []).append(k)
    for ks in by_vertex.values():
        for a in ks:
            for b in ks:
                if a != b and abs(radius[a] - radius[b]) <= SAME_RADIUS * radius[a]:
                    touch[a].add(b)
    # pieces of one surface together; a real cylinder or torus fillet stays
    surface = {k: k for k in radius}
    for a in sorted(radius):
        for b in touch[a]:
            if surface[b] == b and b > a and _same_spine(features[a].model, features[b].model):
                surface[b] = surface[a]
    stays = {k for k in radius if _real(mesh, features, owner, k, touch[k]) or _long_straight(mesh, features[k])}
    # chains grow from the pieces reaching furthest along their spines
    extent = {}
    for k in radius:
        if k not in stays:
            P = mesh.pts[sorted(verts[k])]
            Q = P - radius[k] * features[k].model.normal(P)
            extent[k] = float(np.linalg.norm(np.ptp(Q, axis=0)))
    out, used = [], set(stays)
    order = sorted(extent, key=lambda k: -extent[k])

    def join(seed):
        # (a chain that fails keeps its pieces as they were, and the other chains are still joined)
        return progress.alone("joining one fillet's pieces into a pipe",
                              lambda: _joined(mesh, features, owner, seed, radius, used, surface),
                              lambda: ((), ()))
    seeds = [k for k in order if extent[k] >= radius[k]]
    if PIPES_KEPT:
        _kept_in_turn(mesh, features, owner, radius, used, surface, seeds, join, out)
        seeds, order = [], []
    nothing_joins, done = _nothing_joins(mesh, features, owner, radius, used, surface, seeds)
    for seed in order:
        if seed in used or extent[seed] < radius[seed]:
            continue
        if nothing_joins(seed, used):
            continue
        parts, joined = join(seed)
        used.update(parts)
        out += joined
    mesh.__dict__.pop("_vn", None)      # (the mesh goes to every worker: no extra baggage)
    done()
    return [f for k, f in enumerate(features) if k not in used or k in stays] + out


class _Asked(set):
    """The pieces taken by earlier chains, which notes the pieces it was asked about."""

    def __init__(self, items):
        super().__init__(items)
        self.asked = set()

    def __contains__(self, k):
        self.asked.add(k)
        return super().__contains__(k)


def _corner_tol():
    """This body's corner tolerance, which features._feature reads."""
    from . import features as F
    return F._mesh_tol


def _join_job(mesh_key, key, seed):
    """In a worker process: whether the chain from this seed piece joins nothing, and the pieces whose being taken or free it
    asked about on the way (_joined, on the features as add_pipes was given them)."""
    from . import workers
    from . import features as F

    mesh = workers.load(mesh_key)
    F._adopt_tools(mesh)
    features, owner, radius, used, surface, F._mesh_tol = workers.load(key)     # (the body's corner tolerance: each job says it, so nothing is put back)
    asked = _Asked(used)
    parts, _ = _joined(mesh, features, owner, seed, radius, asked, surface)
    return not parts, asked.asked


def _nothing_joins(mesh, features, owner, radius, used, surface, seeds):
    """(EFF_JOIN_POOL) A question to ask at each chain's turn: is it known that the chain from this seed joins nothing? And
    what to call after the last one.

    Each chain is tried ahead in a worker process, with the pieces taken as they are at the start. It reads nothing else that
    an earlier chain changes, so where it joined nothing there and none of the pieces it asked about has been taken since, it
    joins nothing at its turn either. Any other chain, one that does join above all, is worked out in this process at its
    turn as before, so what is joined is made here from these very features. 2026-12-28, ABC 00006562: 133 chains, 0.1 to
    0.3 s each, none of which joined anything, took 13 s one after another."""
    from . import workers

    start = frozenset(used)
    pool = workers.get(wait=False) if JOIN_POOL and len(seeds) >= JOIN_POOL_SEEDS else None
    if pool is None or not workers.same_numbers(pool):
        return lambda seed, used: False, lambda: None
    jobs, key = {}, None
    try:
        if "shared_as" not in mesh.__dict__:
            mesh.shared_as = workers.share(mesh)
        key = workers.share((features, owner, radius, set(start), surface, _corner_tol()))
        for seed in seeds:
            jobs[seed] = pool.submit(_join_job, mesh.shared_as, key, seed)
    except Exception as fault:      # (the workers broke down: the chains they haven't got are tried here)
        faults.caught(fault)
        workers.broken()

    def known(seed, used):
        job = jobs.pop(seed, None)
        if job is None or job.cancel() or not faults.clean(job):
            return False
        nothing, asked = job.result()
        nothing = nothing and not (asked & (used - start))
        if nothing and keptcheck.ON:
            keptcheck.same("chains of fillet pieces that join nothing", ((), ()),
                           _joined(mesh, features, owner, seed, radius, used, surface), f"the chain from piece {seed}")
        return nothing

    def done():
        for job in jobs.values():       # (chains whose first piece an earlier one took)
            job.cancel()
        if key is not None:
            workers.unshare(key)
    return known, done


def _chain_job(mesh_key, key, seed, used):
    """In a worker process (EFF_PIPES_KEPT): _chain_answer for this seed piece, on the features as add_pipes was given them, with these taken."""
    from . import workers
    from . import features as F

    mesh = workers.load(mesh_key)
    F._adopt_tools(mesh)
    features, owner, radius, surface, F._mesh_tol = workers.load(key)       # (the body's corner tolerance: without it a pipe's facets were judged by what the worker last had)
    return _chain_answer(mesh, features, owner, radius, surface, seed, used)


def _chain_answer(mesh, features, owner, radius, surface, seed, used):
    """What the chain from this seed piece joins with these pieces taken (_joined): the pieces; what they become, each piece in it given by its number; the
    pieces found free on the way, that is what the answer leans on: one that was taken stays so."""
    asked = _Asked(used)
    parts, joined = _joined(mesh, features, owner, seed, radius, asked, surface)
    number = {id(f): k for k, f in enumerate(features)}
    _each_part(joined, lambda p: number.get(id(p), p))
    return tuple(parts), list(joined), asked.asked.difference(used)


def _each_part(made, change):
    """change(part) put in the place of each part of these features; and of the pipe a torus or cylinder was read from, which it keeps as a part."""
    for f in made:
        f.parts = tuple(change(p) for p in f.parts)
        _each_part([p for p in f.parts if isinstance(p, Feature) and isinstance(p.model, Pipe)], change)


def _kept_in_turn(mesh, features, owner, radius, used, surface, seeds, join, out):
    """(EFF_PIPES_KEPT) add_pipes' loop over the seed pieces, its chains tried ahead of their turn (inturn.py): the pieces joined are added to
    used, the pipes to out.

    EFF_JOIN_POOL learns from the workers which chains join nothing, and joins the others a second time here: on a large part 95 of 425 chains, 25 s
    in all. Here what a worker joined is kept. It names the pieces by their numbers, and the pipe that comes back points at this process's own (they
    are put back where its face can't be built, and are told apart by who they are)."""
    from . import inturn, workers

    kept = {}

    def pool():
        """The workers, with what the chains read shared with them, once there are any."""
        if "pool" not in kept:
            pool = workers.get(wait=False) if len(seeds) >= JOIN_POOL_SEEDS else None
            if pool is None:
                return None
            kept["pool"] = None
            if workers.same_numbers(pool):
                try:
                    if "shared_as" not in mesh.__dict__:
                        mesh.shared_as = workers.share(mesh)
                    kept["key"] = workers.share((features, owner, radius, surface, _corner_tol()))
                    kept["pool"] = pool
                except Exception as fault:
                    faults.caught(fault)
        return kept["pool"]

    def submit(seed):
        try:
            return pool().submit(_chain_job, mesh.shared_as, kept["key"], seed, set(used))
        except Exception as fault:      # (the workers broke down: the rest is done here)
            faults.caught(fault)
            workers.broken()
            kept["pool"] = None
            return None

    def ahead(seed):
        try:
            return _chain_answer(mesh, features, owner, radius, surface, seed, used)
        except MemoryError:
            raise
        except Exception as fault:      # (made again at its turn, and said there if it fails again)
            faults.caught(fault)
            return None

    def settle(seed, answer):
        if answer is None:
            parts, joined = join(seed)
        else:
            parts, joined, _ = answer
            _each_part(joined, lambda p: features[p] if isinstance(p, int) else p)
            if keptcheck.ON:
                keptcheck.same("chains of fillet pieces joined ahead", (parts, joined), _joined(mesh, features, owner, seed, radius, used, surface),
                               f"the chain from piece {seed}")
        used.update(parts)
        out.extend(joined)
    try:
        inturn.gone_through(seeds, lambda seed: seed in used, submit, ahead, lambda answer: used.isdisjoint(answer[2]), settle,
                            lambda: len(getattr(pool(), "_processes", None) or ()))
    finally:
        if "key" in kept:
            workers.unshare(kept["key"])


def _joined(mesh, features, owner, seed, radius, used, surface):
    """(the pieces of the seed's chain, what they become: a pipe, or the cylinders and tori it is made of); both empty
    where nothing is joined. Changes nothing it is given."""
    got = _chain(mesh, features, owner, seed, radius, used)
    if got is None:
        return (), ()
    facets, model, dev, parts = got
    pieces = [k for k in parts if k in radius]
    if len({surface[k] for k in pieces}) < 2 and len(facets) < max(MIN_FACETS, 1.5 * len(features[seed].facets)):
        return (), ()       # (one surface's pieces and little else: nothing to join)
    # (nor if one of its pieces' own surfaces fits it all: a cylinder or torus with
    # stray pieces of itself, which is no fillet along a curve)
    P = mesh.pts[np.unique(np.concatenate([mesh.fverts[g] for g in facets]))]
    if any(np.abs(features[k].model.signed(P)).max() <= FIT_DEV
           for k in sorted(pieces, key=lambda k: -len(features[k].facets))[:3]):
        return (), ()
    piped = feature(mesh, model, facets, tuple(features[k] for k in parts), dev)
    return parts, _exact_tube(mesh, piped) or [piped]


def _exact_tube(mesh, piped):
    """The pipe as the cylinders and tori its tube is made of, if each holds every corner
    of its stretch within FIT_DEV, else None: [one feature] if one surface takes it all,
    else the pieces of a chain of straight runs and circular arcs.

    A fillet run along an edge loop is a chain of such pieces wherever the loop is
    lines and arcs (CAD rounds the edges in turn: a latch's r 0.495 fillet round a face
    whose corner an r 0.99 fillet had rounded is a cylinder, a torus whose centre circle
    is hardly bigger than its tube, and a cylinder). Detection cuts such a torus into
    narrow slices that each fit a small sphere, and the chain of them is joined here as
    a pipe; its spine then runs straight, round a circle and straight again. Only a few
    pieces, each a fair stretch of the spine: a spline-shaped edge also fits many short
    arcs, and stays one pipe."""
    m = piped.model
    facets = np.asarray(piped.facets)
    s = m.foot(mesh.fcent[facets])
    lo, hi = float(s.min()), float(s.max())
    n = int(min(400, max(24, math.ceil((hi - lo) / (m.r / 4)))))
    S = np.linspace(lo, hi, n)
    Q = m.spine(S)
    whole = _exact_fit(mesh, facets, m.r, Q, piped.convex)
    if whole is not None:
        whole.parts = (piped,)     # (if its face can't be built: the pipe again, then its pieces)
        return [whole]
    runs, i = [], 0
    while i < n - 1:
        j = i + 2
        while j < n and _spine_shape(Q[i:j + 1], m.r) is not None:
            j += 1
        j = max(i + 1, j - 1)
        runs.append((i, j))
        i = j
    if not 2 <= len(runs) <= CHAIN_PIECES or any(S[j] - S[i] < CHAIN_REACH * m.r for i, j in runs):
        return None
    # (each run its stretch's facets, by where their middles' feet fall; a run no surface
    # fits joins its neighbours that don't either, and that stretch stays a pipe, refitted
    # on its own from this one's spine: a straight run into a corner whose ball path bends
    # off a circle is a cylinder and a shorter pipe)
    out, rest = [], []
    for i, j in runs:
        mine = facets[(s >= S[i] - 1e-9) & (s <= S[j] + 1e-9) & ~np.isin(facets, [x for g in out for x in g.facets])]
        got = _exact_fit(mesh, mine, m.r, Q[i:j + 1], piped.convex) if len(mine) >= 3 else None
        if got is None:
            rest.append(mine)
        else:
            out.append(got)
    if not out:
        return None
    taken = np.concatenate([g.facets for g in out])
    left = facets[~np.isin(facets, taken)]
    if len(left):
        def guess(V):
            return m.spine(m.foot(mesh.pts[V]))
        for group in _connected(mesh, left):
            model, dev = fit(mesh, group, m.r, guess)
            if model is None:
                return None
            inside = set(group.tolist())
            out.append(feature(mesh, model, group, tuple(p for p in piped.parts if set(p.facets.tolist()) <= inside), dev))
    return out


def _connected(mesh, facets):
    """The facets in groups joined by shared edges."""
    left, groups = set(int(a) for a in facets), []
    while left:
        stack = [left.pop()]
        group = list(stack)
        while stack:
            a = stack.pop()
            for b in mesh.nbrs[a]:
                if b in left:
                    left.remove(b)
                    stack.append(b)
                    group.append(b)
        groups.append(np.array(sorted(group)))
    return groups


def _spine_shape(Q, r):
    """Whether spine points Q lie on a line ("line") or a circle ("circle") within
    FIT_DEV, else None."""
    c = Q.mean(axis=0)
    Vt = _right_vectors(Q - c)
    X = Q - c
    if np.linalg.norm(X - np.outer(X @ Vt[0], Vt[0]), axis=1).max() <= FIT_DEV:
        return "line"
    if np.abs(X @ Vt[2]).max() > FIT_DEV:
        return None
    x, y = X @ Vt[0], X @ Vt[1]
    (p, q, k), *_ = np.linalg.lstsq(np.c_[x, y, np.ones_like(x)], x * x + y * y, rcond=None)
    R = math.sqrt(max(k + p * p / 4 + q * q / 4, 0.0))
    if not 0 < R < 100 * r:
        return None
    return "circle" if np.abs(np.hypot(x - p / 2, y - q / 2) - R).max() <= FIT_DEV else None


def _exact_fit(mesh, facets, r, Q, convex):
    """The cylinder or torus (round the line or circle of spine points Q) holding every
    corner of the facets within FIT_DEV, refitted by least squares: a feature, or None."""
    from .features import _described
    from scipy.optimize import least_squares
    P = mesh.pts[np.unique(np.concatenate([mesh.fverts[a] for a in facets]))]
    c = Q.mean(axis=0)
    Vt = _right_vectors(Q - c)

    def direction(x):
        return np.array([math.sin(x[0]) * math.cos(x[1]), math.sin(x[0]) * math.sin(x[1]), math.cos(x[0])])

    def angles(d):
        return [math.acos(float(np.clip(d[2], -1, 1))), math.atan2(d[1], d[0])]

    tries = []
    # (a straight spine: a cylinder round it)
    def cylinder(x):
        return Revolved(x[:3], direction(x[3:5]), line=(float(x[5]), 0.0))
    tries.append((cylinder, np.r_[c, angles(Vt[0]), r]))
    # (a spine in a plane, on a circle: a torus round the plane's normal)
    x, y = (Q - c) @ Vt[0], (Q - c) @ Vt[1]
    (p, q, k), *_ = np.linalg.lstsq(np.c_[x, y, np.ones_like(x)], x * x + y * y, rcond=None)
    R = math.sqrt(max(k + p * p / 4 + q * q / 4, 0.0))
    # (a nearly straight spine is the cylinder's; and a fillet's ball can't roll round an
    # arc tighter than itself: a spindle torus, its centre circle smaller than its tube,
    # fitted a box corner's spline patch within 0.01 mm at the mesh corners and built 0.17
    # off the part between them)
    from mmm.fitting import HORN_TORUS, ring_radius
    if HORN_TORUS:
        from .merged import _flat_precision
        floor = _flat_precision(mesh).floor()
    else:
        floor = 0.0
    # (the spindle test is fitting.ring_radius, shared with the hand-over and MMM's: a horn torus, R = r within what the
    # file states, is tried and kept with DESIGN_HORN_TORUS=1)
    if ring_radius(R, r, floor) is not None and R < 100 * r:
        centre = c + p / 2 * Vt[0] + q / 2 * Vt[1]

        def torus(x):
            d = direction(x[3:5])
            return Revolved(x[:3], d, circle=(float(x[5]), float(x[:3] @ d), float(x[6])))
        tries.append((torus, np.r_[centre, angles(Vt[2]), R, r]))
    for make, x0 in tries:
        try:
            x = least_squares(lambda x: make(x).signed(P), x0, x_scale="jac", max_nfev=200).x
        except (ValueError, np.linalg.LinAlgError):
            continue
        model = make(x)
        if model.circle:
            ring = ring_radius(model.circle[0], model.circle[2], floor)
            if ring is None:
                continue
            if ring != model.circle[0]:
                model = Revolved(model.a, model.d, circle=(ring, model.circle[1], model.circle[2]))
        if np.abs(model.signed(P)).max() > FIT_DEV:
            continue
        got = _described(mesh, model, np.asarray(facets), convex)
        if got is not None:
            return got
    return None


def _chain(mesh, features, owner, seed, radius, used):
    """(facets, pipe, deviation, pieces) grown from a seed piece: the loose facets and
    pieces beside it whose corners lie on its tube taken in, and the same-radius pieces
    near it each kept if one tube still fits them all (refitted, so the tube reaches on
    along the fillet), until nothing more joins; None if no tube fits the seed."""
    r = radius[seed]
    parts = [seed]
    members = set(features[seed].facets.tolist())
    model, dev = _fit_members(mesh, features, members, parts, r)
    if model is None:
        # (a piece too small to fit a tube alone, a few facets of a coarsely meshed
        # fillet: with its biggest same-radius neighbours, one by one)
        helpers = {int(owner[b]) for a in members for b in mesh.nbrs[a]}
        helpers = sorted((k for k in helpers if k >= 0 and k != seed and k in radius and k not in used
                          and abs(radius[k] - r) <= SAME_RADIUS * r), key=lambda k: -len(features[k].facets))
        for k in helpers[:SEED_HELPERS]:
            parts.append(k)
            members.update(features[k].facets.tolist())
            model, dev = _fit_members(mesh, features, members, parts, r)
            if model is not None:
                break
        if model is None:
            return None
    rejected = set()
    while True:
        near = {}
        for a in members:
            for b in mesh.nbrs[a]:
                if b in members:
                    continue
                k = int(owner[b])
                if k < 0:
                    if ("facet", b) not in rejected:
                        near[("facet", b)] = [b]
                elif k not in used and k not in rejected and k not in parts:
                    near[k] = features[k].facets.tolist()
        on, tries = [], []
        for key, unit in near.items():
            P = mesh.pts[np.unique(np.concatenate([mesh.fverts[x] for x in unit]))]
            off = np.abs(model.signed(P))
            facing = (np.einsum("ij,ij->i", mesh.fn[unit], model.normal(mesh.fcent[unit])) ** 2).min() >= GROW_COS ** 2
            if off.max() <= FIT_DEV and facing:
                on.append(key)
            elif not isinstance(key, tuple) and key in radius and abs(radius[key] - r) <= SAME_RADIUS * r \
                    and np.median(off) <= NEAR * r:
                # (its median corner: one reaching on past the tube's end strays from
                # where the tube would go, more the further it reaches)
                tries.append(key)
            # (anything else may lie on the tube once it reaches further: looked at again)
        if on:
            # (those reaching past the corners the tube was fitted to join only if it
            # refits with them, reaching on: the face is cut from the tube, which must
            # run on past its outline; each end on its own)
            ends = {0: [], 1: [], None: []}
            for key in on:
                s = model.foot(mesh.pts[np.unique(np.concatenate([mesh.fverts[x] for x in near[key]]))])
                ends[0 if s.min() < model.reach[0] else 1 if s.max() > model.reach[1] else None].append(key)
            for end in (None, 0, 1):
                keys = ends[end]
                if not keys:
                    continue
                pieces = [key for key in keys if not isinstance(key, tuple)]
                facets = {x for key in keys for x in near[key]}
                if end is not None:
                    refit, refit_dev = _fit_members(mesh, features, members | facets, parts + pieces, r)
                    if refit is None:
                        rejected.update(keys)
                        continue
                    model, dev = refit, refit_dev
                members.update(facets)
                parts += pieces
            continue
        if not tries:
            break
        k = max(tries, key=lambda x: len(near[x]))
        refit, refit_dev = _fit_members(mesh, features, members | set(near[k]), parts + [k], r)
        if refit is None:
            rejected.add(k)
            continue
        members.update(near[k])
        parts.append(k)
        model, dev = refit, refit_dev
    return np.array(sorted(members)), model, dev, sorted(parts)


def _fit_members(mesh, features, members, parts, r):
    return fit(mesh, np.array(sorted(members)), r, _guesser(mesh, features, parts, r))


def _guesser(mesh, features, chain, r):
    """Ball centres for mesh vertices: on a piece of the chain of the fillet's radius,
    from its own surface; on any other facet, a radius in from the vertex along its
    normal (in or out as the chain's pieces have it)."""
    centre = {}
    side = 0.0
    for k in chain:
        f = features[k]
        if abs((tube_radius(f.model) or 0.0) - r) > SAME_RADIUS * r:
            continue
        V = np.unique(np.concatenate([mesh.fverts[g] for g in f.facets]))
        P = mesh.pts[V]
        n = f.model.normal(P)
        for v, q in zip(V.tolist(), P - tube_radius(f.model) * n):
            centre.setdefault(v, q)
        side += float(np.einsum("ij,ij->i", mesh.fn[f.facets], f.model.normal(mesh.fcent[f.facets])) @ mesh.farea[f.facets])
    sign = 1.0 if side >= 0 else -1.0

    def guess(V):
        out = np.empty((len(V), 3))
        missing = []
        for i, v in enumerate(V.tolist()):
            q = centre.get(v)
            if q is None:
                missing.append(i)
            else:
                out[i] = q
        if missing:
            idx = np.array(missing)
            out[idx] = mesh.pts[V[idx]] - sign * r * _vertex_normals(mesh, V[idx])
        return out
    return guess


def _vertex_normals(mesh, V):
    """Area-weighted mean normal of the triangles round each vertex."""
    if not hasattr(mesh, "_vn"):
        vn = np.zeros_like(mesh.pts)
        for j in range(3):
            np.add.at(vn, mesh.tris[:, j], mesh.tn * mesh.tarea[:, None])
        mesh._vn = vn / np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]
    return mesh._vn[V]


def feature(mesh, model, facets, parts, dev):
    """The patch for a pipe (parts: the pieces it replaces, given back if its face can't
    be built). Its volume change is measured as for any exact surface, from how far each
    facet's edge midpoints sit off it."""
    tids = np.concatenate([mesh.ftris[f] for f in facets])
    corners = mesh.pts[mesh.tris[tids]]
    s = model.signed(((corners + corners[:, [1, 2, 0]]) / 2).reshape(-1, 3)).reshape(-1, 3)
    area = mesh.tarea[tids]
    outward = np.einsum("ij,ij->i", mesh.fn[facets], model.normal(mesh.fcent[facets])) @ mesh.farea[facets]
    convex = bool(outward > 0)
    change = (-1 if convex else 1) * float((area * s.mean(axis=1)).sum())
    gain = float((area * np.abs(s).mean(axis=1)).sum())
    return Feature(model, "rounded edge (swept)",
                   f"radius {model.r:.3f}, {len(facets)} facets, {len(model.t) - 7} spans, within {dev:.4f} mm of the mesh",
                   convex=convex, kind="trimmed", facets=np.asarray(facets), change=change,
                   tolerance=0.5 * gain + 1e-3, worst=max(float(np.abs(s).max()), dev), parts=tuple(parts))
