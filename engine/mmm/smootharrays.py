# Part of Mesh-Mix-S2C (stl2curves-mmm), AGPL-3.0. New file 2026-12-29 (EFF_SMOOTH_ARRAYS, standing on since 2026-12-31, and EFF_SMOOTH_NEAR, off by default; speed only).
"""
Two loops of the freeform cells done over arrays.

The walk (Walk, for freeform._geodesic_split and seeded_partition; EFF_SMOOTH_ARRAYS). scipy's compiled Dijkstra gives each
triangle's distance to the nearest seed. That distance is the same number, bit for bit: both walks add the same lengths in the
same order and keep the least sum. Which seed a triangle belongs to where two are equally near is another matter: there the
old walk went by the order in which its heap gave the triangles back, which is by distance and then by place in the list. So
the owner is not taken from scipy; it is read from the distances by that same rule. Where a length is too small to add
anything (two triangles with one middle) the heap's order can't be read off the distances: then the old loop runs.

The foot of a point (feet, for FreeformSurface.distance; EFF_SMOOTH_NEAR). Newton's method, on all points at once, from each
point's own place in the cell's plane. It finds a foot, but perhaps not the nearest: the surface may fold back, or the
nearest place may be on its rim. So a foot is taken only where the control points prove that no place of the whole surface is
nearer (_only_one; a spline lies within the hull of its control points, and so do its derivatives). Every other point goes to
OpenCascade as before.
"""
import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import dijkstra

STEPS = 12          # Newton steps before a point is left to OpenCascade (from the point's own parameters three or four are usual)
SETTLED = 1e-9      # of the domain's size: after a step this short the point is where it belongs (the next would be its square)
WIDEST = 4          # pieces: a foot whose near pieces span more than this each way is left to OpenCascade (a matter of cost alone; the proof seldom holds so far)
PAIRS = 200_000     # points times pieces looked at in one go (5 MB)


class Walk:
    """The triangles ``faces`` as a graph, for several walks. ``ready`` False: the old loop has to be asked."""

    def __init__(self, faces, cen, nb):
        faces = np.asarray(faces, dtype=np.int64)
        n = self.n = len(faces)
        N = nb[faces]
        at = np.empty(len(nb), dtype=np.int64)      # (each triangle's place in the list; only the places read below are ever written)
        at[N] = -1
        at[faces] = np.arange(n)
        self.ready = np.array_equal(at[faces], np.arange(n))    # (no triangle twice)
        to = np.where(N >= 0, at[N], -1)
        inside = to >= 0
        self.row, self.to = np.nonzero(inside)[0], to[inside]
        step = cen[faces[self.to]] - cen[faces[self.row]]
        # (vecdot asks the same library for each product of three as np.linalg.norm does, so the last digit is the same)
        self.length = np.sqrt(np.vecdot(step, step))
        self.ready &= bool((np.isfinite(self.length) & (self.length > 0)).all())
        self.graph = sparse.csr_matrix((self.length, self.to, np.r_[0, np.cumsum(inside.sum(axis=1))]), shape=(n, n))

    def distances(self, seeds):
        """Each triangle's distance to the nearest of ``seeds`` (places in the list); infinity: none reaches it."""
        return dijkstra(self.graph, directed=True, indices=np.asarray(seeds, dtype=np.int64), min_only=True)

    def nearest(self, seeds):
        """Which seed each triangle belongs to as the old heap has it (-1: none reaches it), or None where the old loop has to
        be asked."""
        seeds = np.asarray(seeds, dtype=np.int64)
        if not self.ready or len(np.unique(seeds)) != len(seeds):
            return None
        dist = self.distances(seeds)
        start = dist[self.row]
        via = start + self.length
        if (np.isfinite(start) & (via <= start)).any():
            return None
        # who gave each triangle its distance: of the neighbours whose own distance and the step between add up to it, the one
        # the heap gave back first
        fits = np.isfinite(start) & (via == dist[self.to])
        row, to, start = self.row[fits], self.to[fits], start[fits]
        parent = np.arange(self.n)
        parent[to] = row
        tied = np.bincount(to, minlength=self.n)[to] > 1
        if tied.any():
            row, to, start = row[tied], to[tied], start[tied]
            last = np.lexsort((-row, -start, to))       # (the last written stays: the first the heap gave back)
            parent[to[last]] = row[last]
        parent[seeds] = seeds
        while True:     # (each round doubles how far back every triangle looks)
            back = parent[parent]
            if np.array_equal(back, parent):
                break
            parent = back
        owner = np.full(self.n, -1)
        owner[seeds] = np.arange(len(seeds))
        return owner[parent]


def _basis(t, x):
    """The four cubic basis functions over each x with their first and second derivatives: (index of the first, three (m, 4))."""
    k = np.clip(np.searchsorted(t, x, "right") - 1, 3, len(t) - 5)
    T = t[k[:, None] + np.arange(-2, 4)]

    def left(i):
        return x - T[:, 2 - i]

    def right(i):
        return T[:, 2 + i] - x

    lower = [np.ones_like(x)]
    kept = [lower]
    for p in (1, 2, 3):
        new, carry = [], 0.0
        for j in range(p):
            q = lower[j] / (right(j + 1) + left(p - 1 - j))
            new.append(carry + right(j + 1) * q)
            carry = left(p - 1 - j) * q
        new.append(carry)
        lower = new
        kept.append(lower)

    def derive(low, p):
        q = [low[j] * p / (T[:, 3 + j] - T[:, 3 + j - p]) for j in range(p)]
        return [(q[j - 1] if j else 0.0) - (q[j] if j < p else 0.0) for j in range(p + 1)]

    return k - 3, np.stack(lower, 1), np.stack(derive(kept[2], 3), 1), np.stack(derive(derive(kept[1], 2), 3), 1)


class _Spans:
    """The surface cut at its knots into bicubic Bezier pieces, and what each one's control points prove: a box that holds it
    (in the cell plane's own axes, where it is flattest), its first derivatives' nets, its greatest second derivative."""

    def __init__(self, s):
        self.axes = np.stack([s.e1, s.e2, s.n])
        X = (s.ctrl - s.origin) @ self.axes.T
        t = (np.arange(4) + 0.5) / 4
        from_values = np.linalg.inv(np.stack([(1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t ** 2 * (1 - t), t ** 3], axis=1))
        nets, wide = [], []
        for knots in (s.tu, s.tv):
            lo, hi = knots[3:-4], knots[4:-3]
            at = (lo[:, None] + (hi - lo)[:, None] * t).reshape(-1)
            first, N = _basis(knots, at)[:2]
            # (each piece's Bezier control points from the four spline control points that reach it)
            nets.append(np.einsum("ab,kbc->kac", from_values, N.reshape(len(lo), 4, 4)))
            wide.append(hi - lo)
            assert (first.reshape(len(lo), 4) == np.arange(len(lo))[:, None]).all()
        block = np.lib.stride_tricks.sliding_window_view(X, (4, 4), axis=(0, 1))       # (pieces u, pieces v, 3, 4, 4)
        Z = np.einsum("kab,lcd,klxbd->klacx", nets[0], nets[1], block)
        hu, hv = wide[0][:, None, None, None, None], wide[1][None, :, None, None, None]
        self.lo, self.hi = Z.min(axis=(2, 3)), Z.max(axis=(2, 3))
        self.du, self.dv = 3 * np.diff(Z, axis=2) / hu, 3 * np.diff(Z, axis=3) / hv
        uu, uv, vv = 2 * np.diff(self.du, axis=2) / hu, 3 * np.diff(self.du, axis=3) / hv, 2 * np.diff(self.dv, axis=3) / hv
        self.second = np.sqrt(_most(uu) + 2 * _most(uv) + _most(vv))


def _most(Z):
    """The greatest squared length in each piece's net."""
    return (Z ** 2).sum(axis=-1).max(axis=(-1, -2))


def _ends(line):
    """The first and the last True in each row."""
    return np.argmax(line, axis=1), line.shape[1] - 1 - np.argmax(line[:, ::-1], axis=1)


def _only_one(s, P, dist, Su, Sv, slack):
    """Is each foot the nearest place of the whole surface? (Su, Sv: the first derivatives there.)

    1. A piece whose box is farther from the point than the foot holds no nearer place. The others lie in a rectangle of pieces.
    2. In that rectangle the derivatives differ from those at the foot by at most r, so two places apart by q in (u, v) lie at least
       (least - r) q apart, least being the smallest stretch at the foot. A place as near to the point as the foot is within
       twice the distance of the foot: that bounds q.
    3. If on the way there the squared distance is convex, it only grows from the foot on, and there is no such place."""
    if getattr(s, "_spans", None) is None:
        s._spans = _Spans(s)
    b = s._spans
    Q = (P - s.origin) @ b.axes.T
    Su, Sv = Su @ b.axes.T, Sv @ b.axes.T
    m, rim = len(P), dist + slack

    def close(lo, hi, q, d):
        return (np.maximum(np.maximum(lo - q, q - hi), 0.0) ** 2).sum(axis=-1) <= d ** 2

    # (whole strips of pieces first, along u and along v: that is quick, and where it leaves few pieces it is enough)
    ends = [_ends(close(lo, hi, Q[:, None], rim[:, None])) for lo, hi in ((b.lo.min(axis=1), b.hi.max(axis=1)), (b.lo.min(axis=0), b.hi.max(axis=0)))]
    lows, highs = np.stack([ends[0][0], ends[1][0]], axis=1), np.stack([ends[0][1], ends[1][1]], axis=1)
    many = np.flatnonzero((highs > lows).any(axis=1))
    some = max(1, PAIRS // (b.lo.shape[0] * b.lo.shape[1]))
    for a in range(0, len(many), some):
        k = many[a:a + some]
        near = close(b.lo, b.hi, Q[k, None, None], rim[k, None, None])
        for x in (0, 1):
            lows[k, x], highs[k, x] = _ends(near.any(axis=2 - x))
    ru, rv, bend = np.zeros(m), np.zeros(m), np.zeros(m)
    ok = (highs - lows < WIDEST).all(axis=1)
    for i in range(WIDEST):
        for j in range(WIDEST):
            k = np.flatnonzero(ok & (lows[:, 0] + i <= highs[:, 0]) & (lows[:, 1] + j <= highs[:, 1]))
            if len(k):
                at = lows[k, 0] + i, lows[k, 1] + j
                ru[k] = np.maximum(ru[k], _most(b.du[at] - Su[k, None, None]))
                rv[k] = np.maximum(rv[k], _most(b.dv[at] - Sv[k, None, None]))
                bend[k] = np.maximum(bend[k], b.second[at])
    A, B, E = (Su * Su).sum(1), (Su * Sv).sum(1), (Sv * Sv).sum(1)
    least = np.sqrt(np.maximum((A + E) / 2 - np.hypot((A - E) / 2, B), 0.0))
    r = np.sqrt(ru + rv)
    ok &= least > r
    least = np.where(ok, least - r, 1.0)
    reach = (dist + slack) * (1 + 2 * (np.sqrt(A + E) + r) / least)       # (how far from the point any place on that way can be)
    return ok & (least ** 2 > reach * bend)


def feet(s, P):
    """(distances from P to the surface, which of them are proven)."""
    tu, tv, C = s.tu, s.tv, s.ctrl
    u, v = s.uv(P)
    u, v = np.clip(u, tu[0], tu[-1]), np.clip(v, tv[0], tv[-1])
    size = max(tu[-1] - tu[0], tv[-1] - tv[0])
    dist = np.full(len(P), np.inf)
    done = np.zeros(len(P), dtype=bool)
    last = np.zeros(len(P), dtype=bool)
    slope = np.zeros((2, len(P), 3))
    left = np.arange(len(P))
    four = np.arange(4)
    for _ in range(STEPS):
        a, N0, N1, N2 = _basis(tu, u[left])
        c, M0, M1, M2 = _basis(tv, v[left])
        net = C[a[:, None, None] + four[:, None], c[:, None, None] + four]

        def at(A, B):
            return np.einsum("pi,pj,pijk->pk", A, B, net)

        D = at(N0, M0) - P[left]
        Su, Sv = at(N1, M0), at(N0, M1)
        f, g = (D * Su).sum(1), (D * Sv).sum(1)
        A = (Su * Su).sum(1) + (D * at(N2, M0)).sum(1)
        B = (Su * Sv).sum(1) + (D * at(N1, M1)).sum(1)
        E = (Sv * Sv).sum(1) + (D * at(N0, M2)).sum(1)
        det = A * E - B * B
        good = (det > 0) & (A > 0)
        safe = np.where(good, det, 1.0)
        du, dv = -(E * f - B * g) / safe, -(A * g - B * f) / safe
        short = np.abs(du) + np.abs(dv) <= SETTLED * size
        dist[left] = np.linalg.norm(D, axis=1)
        slope[0, left], slope[1, left] = Su, Sv
        done[left[good & short & last[left]]] = True
        go = good & ~last[left]        # (where the squared distance isn't convex at the point itself Newton's step means nothing)
        left = left[go]
        if not len(left):
            break
        last[left] = short[go]      # (this step is taken too, and measured: a point nearly on the surface feels it in full)
        u[left] = np.clip(u[left] + du[go], tu[0], tu[-1])
        v[left] = np.clip(v[left] + dv[go], tv[0], tv[-1])
    k = np.flatnonzero(done)
    if len(k):
        done[k] = _only_one(s, P[k], dist[k], slope[0, k], slope[1, k], SETTLED * size)
    return dist, done
