# Modified 2026-12-30 (EFF_CALM_TRIALS, standing on): the trial turns of calm_field are reckoned first, and only those that may be taken are solved (calmtrial.py). The same net.
"""A calm net: a net of quads over a closed mesh with few irregular points (DESIGN_CALM_NET, standing on; "0" turns it off; only
with the preset Smooth).

Written 2026-12-29 for the stl2curves merged engine (not part of Manifold Mesh Mix as published).

Why: every point where not four quads meet costs the preset Smooth about one face, and the remesher's net has 10 to 25 times as many
as the shape needs. Most stand in pairs, one of five sides beside one of three. Such a pair is a row of quads that ends: the remesher
wants all quads of one size, and ends a row wherever the surface narrows. Here the quads may grow and shrink instead.

How:
1. A cross on every triangle of a thinned copy, turning as little as possible from one to the next (Knoeppel, Crane, Pinkall and
   Schroeder 2013, "Globally optimal direction fields"). Where the crosses can't agree stands an irregular point.
2. Cancelling (calm_field). A five and a three are joined by a path of edges, and a quarter turn along the path undoes both. The crosses are
   then found again by one linear solve. The pair stays undone if the whole field turns less than before.
3. Two numbers (u, v) at every point whose lines follow the crosses, whole numbers at the irregular points and in every step across
   a cut (Bommes, Zimmer and Kobbelt 2009, "Mixed-integer quadrangulation"). The rounding (_solver) needs one factoring only.
4. Sharp edges that part the surface into areas (_sharp) are lines of the net: the crosses follow them, one of the two numbers is whole
   along them, and the cage has a crease there (CreasedCage), so that no face runs over one.
5. The quads are read off cell by cell, from middle to middle (_read_quads). A middle never falls on an irregular point, so there are no
   special cases. A net that isn't closed and clean is refused, and the caller keeps the remesher's.
"""
import os

import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import breadth_first_order, connected_components, dijkstra
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree

from . import calmtrial
from .meshio import face_normals_areas
from .report import NULL

ON = os.environ.get("DESIGN_CALM_NET") == "1"

THIN_TO = 6000          # triangles of the copy the crosses are found on
SMALLEST = 1500         # quads of the first net tried: 600 held a calm blob too, but its seams showed a kink of 1.2 degrees, not 0.1
MOST = 4                # a calm net may have so many times the quads of the remesher's: its faces hardly grow with them (a flower at 2: 0.25 off with 23 faces; at 4: 0.13 with 28)
TRIES = 5               # nets fitted at most
BARREN = 2              # sizes without any net, each with its NUDGES, after which none is asked for (on 4 made shapes that failed twice, 4 more sizes gave none either)
NUDGES = (1.0, 1.03, 0.97, 1.07, 0.93)     # sizes tried beside one that gives no clean net (a middle that falls on an edge, a fold)
SHARP = 40.0            # degrees: an edge that turns more is sharp (as in the quick sweep)
CHIP = 8                # triangles: an area parted off by sharp edges that has no more is roughness of the mesh
HOLD = 100.0            # weight of a sharp edge's direction against one edge between two triangles
FLAT = 0.9998           # cosine (about 1 degree): two triangles so near one plane may be paired the other way round
SHAKE = 1e-3            # share of a middling edge the copy's points are shaken by
STIFFER = 8             # tries to turn back triangles that turned over
CLOSE = 1.5             # quads: a five and a three closer than this are cancelled
LOOPS = 12              # closed paths round holes looked at, at most (two a hole; each costs a solve a pair)
GRAINS = (8, 4, 2, 1)   # how many times coarser the whole numbers are found, first the coarsest
COARSEST = 20           # quads: no coarser net is asked for (a box has 6 sides)
FADES = 5               # sides of a quad of the first net: a sharp line that ends inside an area may be so long; a longer one is refused (measured: 2.7 and less where nothing is lost,
                        # 7.9 to 36 on ridges and hollows that fade out)
MANY = 100              # irregular points of the first field: with more no calm net is asked for. It saves time and nothing else: the three shapes with more (144, 149, 300) are told
                        # by their map too (Folded), but only after the pairs were cancelled, up to two minutes. Shapes that got a net had 4 to 87, the busiest of soft bumps 10
SWEEP = 41              # sizes tried, half a percent apart, where the sides don't add up
EPS = 1e-9              # softness of the ties across cuts against the surface's own stiffness (keeps repeated ties solvable)
TURN = np.pi / 2


class CalmError(Exception):
    pass


class Uneven(CalmError):
    """Sides that don't add up in whole quads: an area of three sides round one irregular point needs an even sum. The rounding takes
    one number at a time and can't see that; at another size it falls out otherwise."""


class Folded(CalmError):
    """the surface can't be laid out flat without folds, whatever the size of the quads"""


class Tri:
    """A closed triangle mesh with its half-edges: h = 3 f + k runs from F[f, k] to F[f, k + 1]."""

    def __init__(self, V, F):
        self.V, self.F = V, F
        n, nv = len(F), len(V)
        a = F.reshape(-1)
        b = np.roll(F, -1, axis=1).reshape(-1)
        key = a.astype(np.int64) * nv + b
        o = np.argsort(key)
        back = b.astype(np.int64) * nv + a
        i = np.clip(np.searchsorted(key[o], back), 0, len(o) - 1)
        if len(np.unique(key)) != len(key) or not (key[o][i] == back).all():
            raise CalmError("the thinned mesh isn't closed")
        self.a, self.b, self.twin = a, b, o[i]
        self.n, self.nv = n, nv
        P = V[F]
        E = np.roll(P, -1, axis=1) - P                      # edge vectors
        nr = np.cross(E[:, 0], E[:, 1])
        self.area = np.linalg.norm(nr, axis=1) / 2
        if not (self.area > 0).all():
            raise CalmError("the thinned mesh has a triangle without area")
        nr = nr / (2 * self.area)[:, None]
        x = E[:, 0] / np.linalg.norm(E[:, 0], axis=1)[:, None]
        y = np.cross(nr, x)
        self.e2 = np.stack([(E * x[:, None]).sum(2), (E * y[:, None]).sum(2)], 2)       # in each triangle's own plane
        self.len = np.linalg.norm(E, axis=2).reshape(-1)
        ang = np.arctan2(self.e2[..., 1], self.e2[..., 0]).reshape(-1)
        self.kappa = ang[self.twin] + np.pi - ang            # a direction's angle here plus this is its angle across the edge
        # the angle at the start of each half-edge, and the cotangent of the angle opposite it
        nxt = np.roll(E, -1, axis=1)
        prv = np.roll(E, 1, axis=1)
        self.corner = np.arctan2(np.linalg.norm(np.cross(E, -prv), axis=2), (E * -prv).sum(2)).reshape(-1)
        self.cot = ((-nxt * prv).sum(2) / np.linalg.norm(np.cross(nxt, prv), axis=2)).reshape(-1)
        self.defect = 2 * np.pi - np.bincount(a, self.corner, nv)
        self.one = np.nonzero(np.arange(3 * n) < self.twin)[0]       # one half-edge an edge
        # weight of an edge between two triangles: its length by the distance of their middles
        c = P.mean(1)
        g = self.twin // 3
        f = np.arange(3 * n) // 3
        d = np.linalg.norm(c[f] - c[g], axis=1)
        self.w = self.len / np.maximum(d, 1e-3 * self.len)
        self.along = ang                                    # each edge's direction in its triangle's plane
        self.sharp = _sharp(self, nr)


def _sharp(m, nr):
    """the half-edges of sharp edges that part areas; an edge that ends inside an area parts nothing and is left out"""
    f = np.arange(3 * m.n) // 3
    cos = (nr[f] * nr[m.twin // 3]).sum(1)
    strong = cos < np.cos(np.radians(SHARP))
    # thinning slips at a few edges of a sharp rim: weaker ones may close it, where most of a border's length is truly sharp
    sharp = cos < np.cos(np.radians(SHARP / 3)) if strong.any() else strong
    if not sharp.any():
        return sharp
    # The areas only ever grow together. So the triangles are joined once, and after that whole areas: a rough mesh has thousands of chips, and each was a walk over every
    # triangle (21 of the 28 s before the crosses stood)
    ok, s = np.nonzero(~sharp)[0], np.nonzero(sharp)[0]
    parts, part = connected_components(sparse.coo_matrix((np.ones(len(ok)), (f[ok], m.twin[ok] // 3)), shape=(m.n, m.n)), directed=False)
    count, here, there, long, strong = np.bincount(part), part[f[s]], part[m.twin[s] // 3], m.len[s], strong[s]
    on = np.ones(len(s), bool)
    while on.any():
        off = np.nonzero(~on)[0]
        _, area = connected_components(sparse.coo_matrix((np.ones(len(off)), (here[off], there[off])), shape=(parts, parts)), directed=False)
        size = np.bincount(area, count)
        a, b = area[here], area[there]
        pair = np.minimum(a, b).astype(np.int64) * len(size) + np.maximum(a, b)
        _, i = np.unique(pair, return_inverse=True)
        share = np.bincount(i, long * (on & strong)) / np.maximum(np.bincount(i, long * on), 1e-300)
        drop = on & ((a == b) | (share[i] < .5))
        if not drop.any():
            # a chip joins the one neighbour it has the longest border with; joining all would open the border it sits on
            small = np.nonzero(size <= CHIP)[0]
            if len(small):
                c = small[np.argmin(size[small])]
                mine = np.nonzero(on & (a == c))[0]
                to = np.bincount(b[mine], long[mine]).argmax()
                drop = on & (((a == c) & (b == to)) | ((a == to) & (b == c)))
        if not drop.any():
            break
        on &= ~drop
    sharp[s[~on]] = False
    return sharp


def _edges(F):
    """each edge once: its half-edge h = 3 f + k and the one on its other side"""
    a, b = F.reshape(-1), np.roll(F, -1, axis=1).reshape(-1)
    o = np.lexsort((a > b, np.maximum(a, b), np.minimum(a, b)))
    if len(o) % 2 or (np.sort(np.c_[a, b][o[::2]], 1) != np.sort(np.c_[a, b][o[1::2]], 1)).any() or (a[o[::2]] != b[o[1::2]]).any():
        raise CalmError("the thinned mesh isn't closed")
    return o[::2], o[1::2]


def _inner_edges(F):
    """_edges of a mesh that may have open borders: the edges between two triangles alone"""
    a, b = F.reshape(-1).astype(np.int64), np.roll(F, -1, axis=1).reshape(-1).astype(np.int64)
    n = int(F.max()) + 1
    key = a * n + b
    o = np.argsort(key, kind="stable")
    i = np.clip(np.searchsorted(key[o], b * n + a), 0, len(o) - 1)
    has = np.nonzero((key[o][i] == b * n + a) & (a < b))[0]
    return has, o[i[has]]


def evened(V, F, side):
    """The same surface in triangles of middling shape, no edge much longer than ``side``: long edges are halved, and edges between
    triangles that lie as good as in one plane are turned to the better pair (Delaunay). A flat foot comes as a fan without a single
    point inside; the irregular points it needs would have no place to stand."""
    rng = np.random.default_rng(0)
    for k in range(60):
        h, g = _edges(F)
        a, b = F.reshape(-1), np.roll(F, -1, axis=1).reshape(-1)
        L = np.linalg.norm(V[a] - V[b], axis=1)
        longest = L.reshape(-1, 3).max(1)
        cut = (L[h] > 1.4 * side) & (L[h] >= longest[h // 3]) & (L[h] >= longest[g // 3])
        # ties (an even mesh): one edge a triangle, by chance
        cut = np.nonzero(cut)[0]
        cut = cut[_apart(h[cut] // 3, g[cut] // 3, rng.permutation(len(cut)), len(F))]
        if len(cut):
            x = len(V) + np.arange(len(cut))
            V = np.vstack([V, (V[a[h[cut]]] + V[b[h[cut]]]) / 2])
            new = []
            for e in (h[cut], g[cut]):
                f, i = e // 3, e % 3
                p, q, r = F[f, i], F[f, (i + 1) % 3], F[f, (i + 2) % 3]
                new.append(np.c_[x, q, r])
                F = F.copy()
                F[f] = np.c_[p, x, r]
            F = np.vstack([F] + new)
        turned = 0
        for _ in range(6):
            h, g = _edges(F)
            f, i, f2, j = h // 3, h % 3, g // 3, g % 3
            p, q, r, s = F[f, i], F[f, (i + 1) % 3], F[f, (i + 2) % 3], F[f2, (j + 2) % 3]
            P, Q, R, S = V[p], V[q], V[r], V[s]
            n0, n1 = np.cross(Q - P, R - P), np.cross(P - Q, S - Q)
            m0, m1 = np.cross(S - R, Q - R), np.cross(R - S, P - S)
            ln = [np.maximum(np.linalg.norm(n, axis=1), 1e-300) for n in (n0, n1, m0, m1)]
            flat = np.minimum((n0 * n1).sum(1) / ln[0] / ln[1], 1) > FLAT
            flat &= np.minimum((m0 * n0).sum(1) / ln[2] / ln[0], (m1 * n0).sum(1) / ln[3] / ln[0]) > FLAT
            angle = lambda u, v: np.arctan2(np.linalg.norm(np.cross(u, v), axis=1), (u * v).sum(1))     # noqa: E731
            do = np.nonzero(flat & (angle(P - R, Q - R) + angle(P - S, Q - S) > np.pi + 1e-6))[0]
            # the new edge must not be there yet
            nv = len(V)
            key = np.minimum(a := F.reshape(-1), c := np.roll(F, -1, axis=1).reshape(-1)) * nv + np.maximum(a, c)
            do = do[~np.isin(np.minimum(r[do], s[do]) * nv + np.maximum(r[do], s[do]), key)]
            do = do[_apart(f[do], f2[do], rng.permutation(len(do)), len(F))]
            do = do[np.unique(np.minimum(r[do], s[do]) * nv + np.maximum(r[do], s[do]), return_index=True)[1]]
            if not len(do):
                break
            F = F.copy()
            F[f[do]] = np.c_[r[do], s[do], q[do]]
            F[f2[do]] = np.c_[s[do], r[do], p[do]]
            turned += len(do)
        if not len(cut) and not turned:
            break
    return V, F


def _apart(f, g, rank, n):
    """of pairs of triangles a set that shares none: those first in rank at both"""
    low = np.full(n, len(rank))
    np.minimum.at(low, f, rank)
    np.minimum.at(low, g, rank)
    return np.nonzero((low[f] == rank) & (low[g] == rank))[0]


def first_field(m):
    """The least turning crosses, as whole quarter turns p over each half-edge (p[twin] = -p)."""
    h = m.one
    f, g = h // 3, m.twin[h] // 3
    w = m.w[h]
    r = np.exp(4j * m.kappa[h])
    A = sparse.coo_matrix((np.r_[-w * np.conj(r), -w * r], (np.r_[f, g], np.r_[g, f])), shape=(m.n, m.n))
    A = A + sparse.diags(np.bincount(f, w, m.n) + np.bincount(g, w, m.n) + 1e-6 * w.mean())
    s = np.nonzero(m.sharp)[0]
    if len(s):
        # with directions given there is no free turn of the whole field: one solve
        hold = HOLD * w.mean()
        b = np.zeros(m.n, complex)
        np.add.at(b, s // 3, hold * np.exp(4j * m.along[s]))
        z = splu((A + sparse.diags(np.bincount(s // 3, np.full(len(s), hold), m.n))).tocsc()).solve(b)
        return _quarter_turns(m, z)
    lu = splu(A.tocsc())
    z = np.exp(1j * np.random.default_rng(0).uniform(0, 2 * np.pi, m.n))
    for _ in range(30):
        z = lu.solve(m.area * z)
        z /= np.sqrt((m.area * abs(z) ** 2).sum())
    return _quarter_turns(m, z)


def _quarter_turns(m, z):
    h = m.one
    f, g = h // 3, m.twin[h] // 3
    t = np.angle(z) / 4
    p = np.zeros(3 * m.n, np.int64)
    p[h] = np.round((t[g] - t[f] - m.kappa[h]) / TURN)
    p[m.twin[h]] = -p[h]
    return p, t


class Field:
    """Crosses with given quarter turns: angles by one linear solve, the matrix factored once."""

    def __init__(self, m, t0):
        self.m = m
        h = m.one
        f, g = h // 3, m.twin[h] // 3
        w = m.w[h]
        k = np.arange(len(h))
        one = np.ones(len(h))
        self.D = sparse.csr_matrix((np.r_[one, -one], (np.r_[k, k], np.r_[g, f])), shape=(len(h), m.n))
        self.w = w
        L = self.D.T @ sparse.diags(w) @ self.D
        # a triangle at a sharp edge keeps the quarter turn nearest its first direction, and is held there
        s = np.nonzero(m.sharp)[0]
        hold = HOLD * self.w.mean()
        to = m.along[s] + np.round((t0[s // 3] - m.along[s]) / TURN) * TURN
        L = L + sparse.diags(np.bincount(s // 3, np.full(len(s), hold), m.n).astype(float))
        self.pull = np.bincount(s // 3, hold * to, m.n).astype(float)
        self.held = s, hold, to
        self.lu = splu((L + sparse.diags(np.full(m.n, 1e-9 * w.mean()))).tocsc())

    def solve(self, p):
        """angles, the turn left on every half-edge, and the whole field's turning"""
        m, h = self.m, self.m.one
        want = m.kappa[h] + p[h] * TURN
        t = self.lu.solve(self.D.T @ (self.w * want) + self.pull)
        s, hold, to = self.held
        left = np.zeros(3 * m.n)
        left[h] = self.D @ t - want
        left[m.twin[h]] = -left[h]
        return t, left, float((self.w * left[h] ** 2).sum() + hold * ((t[s // 3] - to) ** 2).sum())

    def index(self, left):
        """quarter turns at each point: 1 is a point of three quads, -1 one of five"""
        m = self.m
        x = (m.defect + np.bincount(m.a, left, m.nv)) / TURN
        k = np.round(x)
        if abs(x - k).max() > 1e-3:
            x = (m.defect - np.bincount(m.a, left, m.nv)) / TURN
            k = np.round(x)
            if abs(x - k).max() > 1e-3:
                raise CalmError("the crosses don't add up")
        return k.astype(np.int64)


def _loops(m):
    """closed paths of edges round the surface's holes, two for each (none on a ball): the edges left by a tree over the points and a
    tree over the triangles that crosses none of the first (Eppstein 2003), each closed along the first tree"""
    if m.nv - m.n // 2 == 2:
        return []
    G = sparse.csr_matrix((m.len, (m.a, m.b)), shape=(m.nv, m.nv))
    _, up = dijkstra(G, indices=0, return_predecessors=True)
    tree = (up[m.a] == m.b) | (up[m.b] == m.a)
    f = np.arange(3 * m.n) // 3
    ok = ~tree
    D = sparse.csr_matrix((np.ones(ok.sum()), (f[ok], m.twin[ok] // 3)), shape=(m.n, m.n))
    _, over = breadth_first_order(D, 0, directed=False)
    used = (over[f] == m.twin // 3) | (over[m.twin // 3] == f)
    out = []
    for h in m.one[~tree[m.one] & ~used[m.one]]:
        roads = []
        for v in (int(m.a[h]), int(m.b[h])):
            r = [v]
            while r[-1] != 0:
                r.append(int(up[r[-1]]))
            roads.append(r)
        out.append(roads[0][::-1] + roads[1])              # from the root to one end, over the edge, and back
    return out


def calm_field(m, fl, p, near=0.0):
    """Cancels fives against threes while the whole field turns less for it, then lets each point left step to where it turns least.
    A pair closer than ``near`` is cancelled in any case: a net whose quads are larger than that can't hold it."""
    t, left, E = fl.solve(p)
    k = fl.index(left)
    on = np.zeros(m.nv, bool)
    on[m.a[m.sharp]] = True
    ok = ~(on[m.a] & on[m.b])                               # a path may start on a sharp edge, but not run along or over it
    G = sparse.csr_matrix((m.len[ok], (m.a[ok], m.b[ok])), shape=(m.nv, m.nv))
    he = {(int(a), int(b)): i for i, (a, b) in enumerate(zip(m.a, m.b))}
    tried = set()

    def turned(path, s, q=None):
        q = (p if q is None else q).copy()
        for a, b in zip(path[:-1], path[1:]):
            h = he[a, b]
            q[h] += s
            q[m.twin[h]] -= s
        return q

    # which way a quarter turn along a path moves the count at its start: read off once
    a, b = int(m.a[0]), int(m.b[0])
    way = int(fl.index(fl.solve(turned([a, b], 1))[1])[a] - k[a])
    gone = 0
    loops = [(r, s) for r in _loops(m)[:LOOPS] for s in (1, -1)]
    trials = None
    if calmtrial.ON:
        # (EFF_CALM_TRIALS: every trial's turning is reckoned, and only what is taken, or too close to tell, is solved)
        trials = calmtrial.Trials(fl)
        trials.now(t, left, E)
        ways = []
        for r, _ in loops[::2]:
            w = trials.way([he[a, b] for a, b in zip(r[:-1], r[1:])], 1)
            ways += [w, w.back()]
    while True:
        # a turn round a hole leaves every point as it is, and may be what the field lacks
        better = None
        if trials is not None and loops:
            try:
                i, e = trials.least(ways)
                better = (e if trials.below(e, E * (1 - 1e-6)) else np.inf), i
            except calmtrial.Unsure:
                pass
        if better is None:
            better = min(((fl.solve(turned(r, s))[2], i) for i, (r, s) in enumerate(loops)), default=(np.inf, 0))
        if better[0] >= E * (1 - 1e-6):
            break
        p = turned(*loops[better[1]])
        t, left, E = fl.solve(p)
        if trials is not None:
            trials.now(t, left, E)
    while True:
        five, three = np.nonzero(k < 0)[0], np.nonzero(k > 0)[0]
        if not len(five) or not len(three):
            break
        d, pre = dijkstra(G, indices=five, return_predecessors=True)
        c = d[:, three]
        done = False
        for x in np.argsort(c, axis=None)[:6 * len(five)]:       # the nearest partners first
            i, j = divmod(int(x), len(three))
            u, v = int(five[i]), int(three[j])
            if (u, v) in tried or not np.isfinite(c[i, j]):
                continue
            tried.add((u, v))
            path = [v]
            while path[-1] != u:
                path.append(int(pre[i, path[-1]]))
            took = loops
            if trials is not None:
                try:
                    took, e = trials.with_loops(trials.way([he[a, b] for a, b in zip(path[:0:-1], path[-2::-1])], way), ways)
                    if not (c[i, j] < near or trials.below(e, E)):
                        continue
                    took = [loops[x] for x in took]
                except calmtrial.Unsure:
                    took = loops
            q = turned(path[::-1], way)                           # one up at the five, one down at the three
            t2, l2, E2 = fl.solve(q)
            for r, s in took:                              # round a hole there is more than one way from the one to the other
                q3 = turned(r, s, q)
                t3, l3, E3 = fl.solve(q3)
                if E3 < E2:
                    q, t2, l2, E2 = q3, t3, l3, E3
            if E2 < E or c[i, j] < near:
                p, t, left, E, k = q, t2, l2, E2, fl.index(l2)
                if trials is not None:
                    trials.now(t, left, E)
                gone += 1
                done = True
                break
        if not done:
            break
    for _ in range(20):
        moved = False
        for v in np.nonzero(k)[0]:
            if on[v]:
                continue
            for u in m.b[m.a == v]:
                if k[u] or on[u]:
                    continue
                if trials is not None:
                    try:
                        if not trials.helps(trials.edge(he[int(v), int(u)], -way * int(np.sign(k[v]))), E * (1 - 1e-6)):
                            continue
                    except calmtrial.Unsure:
                        pass
                q = turned([int(v), int(u)], -way * int(np.sign(k[v])))
                t2, l2, E2 = fl.solve(q)
                if E2 < E * (1 - 1e-6):
                    p, t, left, E, k = q, t2, l2, E2, fl.index(l2)
                    if trials is not None:
                        trials.now(t, left, E)
                    moved = True
                    break
        if not moved:
            break
    return p, t, left, E, k, gone


_ROT = np.array([[[1, 0], [0, 1]], [[0, 1], [-1, 0]], [[-1, 0], [0, -1]], [[0, -1], [1, 0]]])     # (u, v) over p quarter turns


class Chart:
    """The mesh cut open into one sheet along lines through every irregular point, and the ties across the cuts."""

    def __init__(self, m, p, t, k):
        self.m, self.k = m, k
        n3 = 3 * m.n
        q = np.zeros(n3, np.int64)                         # quarter turns, both ways round
        q[m.one] = p[m.one]
        q[m.twin[m.one]] = -p[m.one]
        f = np.arange(n3) // 3
        A = sparse.csr_matrix((np.ones(n3), (f, m.twin // 3)), shape=(m.n, m.n))
        order, pre = breadth_first_order(A, int(np.argmax(m.area)), directed=False)
        if len(order) != m.n:
            raise CalmError("the mesh is in more than one piece")
        over = {(int(a), int(b)): h for h, (a, b) in enumerate(zip(f, m.twin // 3))}
        turn = np.zeros(m.n, np.int64)
        cut = np.ones(n3, bool)
        for g in order[1:]:
            h = over[int(pre[g]), int(g)]
            turn[g] = turn[pre[g]] - q[h]
            cut[h] = cut[m.twin[h]] = False
        q = q + turn[m.twin // 3] - turn[f]
        self.t = t + turn * TURN
        # cuts that end at an ordinary point close again
        deg = np.bincount(m.a[cut], minlength=m.nv)
        out = [[] for _ in range(m.nv)]
        for h in np.nonzero(cut)[0]:
            out[m.a[h]].append(int(h))
        todo = [int(v) for v in np.nonzero((deg == 1) & (k == 0))[0]]
        while todo:
            v = todo.pop()
            hs = [h for h in out[v] if cut[h]]
            if len(hs) != 1:
                continue
            h = hs[0]
            if q[h] % 4:
                raise CalmError("a cut can't be closed")
            cut[h] = cut[m.twin[h]] = False
            w = int(m.b[h])
            deg[v] -= 1
            deg[w] -= 1
            if deg[w] == 1 and k[w] == 0:
                todo.append(w)
        self.cut, self.q = cut, q % 4
        # corners that are one place of the sheet
        h = np.nonzero(~cut)[0]
        o = m.twin[h]
        nx = o - o % 3 + (o % 3 + 1) % 3                    # the corner over there with the same point as h's start
        self.nc, self.place = connected_components(sparse.coo_matrix((np.ones(len(h)), (h, nx)), shape=(n3, n3)), directed=False)
        # runs of cut edges with one step each
        node = (deg != 2) | (k != 0)
        self.step = np.full(n3, -1)                        # number of the run; the half-edges of its other side have -1
        self.runs = 0
        for h0 in np.nonzero(cut)[0]:
            if self.step[h0] >= 0 or self.step[m.twin[h0]] >= 0 or not node[m.a[h0]]:
                continue
            h = int(h0)
            while True:
                self.step[h] = self.runs
                w = int(m.b[h])
                if node[w]:
                    break
                h = next(x for x in out[w] if cut[x] and x != m.twin[h])
            self.runs += 1
        if ((self.step < 0) & (self.step[m.twin] < 0) & cut).any():
            raise CalmError("a cut without an end")


class _Whole:
    """(u, v) as a function of the scale (quads a unit of length), without triangles turned over where that can be had: such a
    triangle, and those round it, hold their shape harder in the next try."""

    def __init__(self, ch):
        self.ch = ch
        h3 = np.arange(3 * ch.m.n)
        self.where = ch.place, ch.place[h3 - h3 % 3 + (h3 % 3 + 1) % 3], h3
        self.hard = np.ones(ch.m.n)
        for _ in range(STIFFER):
            ready, free = _solver(ch, self.hard, *self.where)
            if not self._harder(free):
                break
        else:
            # Nothing is rounded yet, so the size of the quads plays no part: what is turned over here is turned over in every net. (Of 29 shapes the 25 that got a net had
            # nothing turned over; deep folds, wrinkles and two real sculptures had 0.06 to 45% of their area, and none got one)
            raise Folded(f"{100 * ch.m.area[flipped(free)].sum() / ch.m.area.sum():.2g}% of its map is turned over before anything is rounded")
        self.first = self.hard, ready()

    def _harder(self, uv):
        m = self.ch.m
        turned = flipped(uv)
        if turned.any():
            ring = np.zeros(m.nv, bool)
            ring[m.F[turned]] = True
            self.hard = self.hard * np.where(turned, 4.0, np.where(ring[m.F].any(1), 2.0, 1.0))
        return bool(turned.any())

    def at(self, scale, harder=True):
        self.hard, rounded = self.first
        best = None
        for k in range(STIFFER):
            uv, steps = rounded(scale)
            n = int(flipped(uv).sum())
            if best is None or n < best[0]:
                best = n, uv, steps
            if not n or k == STIFFER - 1 or not harder:
                break
            self._harder(uv)
            rounded = _solver(self.ch, self.hard, *self.where)[0]()
        return best[1:]


def _solver(ch, hard, c0, c1, h3):
    """Everything that must be whole is a linear function of the free numbers, so its best values and how stiffly they are held come
    from one factoring; each is then set to the whole number that costs least, the others following (a small dense update)."""
    m, nc = ch.m, ch.nc
    w = m.cot / 2 * hard[h3 // 3]
    L = sparse.coo_matrix((np.r_[w, w, -w, -w], (np.r_[c0, c1, c0, c1], np.r_[c0, c1, c1, c0])), shape=(nc, nc)).tocsr()
    ct, st = np.cos(ch.t)[h3 // 3], np.sin(ch.t)[h3 // 3]
    e = m.e2.reshape(-1, 2)
    du, dv = ct * e[:, 0] + st * e[:, 1], -st * e[:, 0] + ct * e[:, 1]
    bu = np.bincount(c1, w * du, nc) - np.bincount(c0, w * du, nc)
    bv = np.bincount(c1, w * dv, nc) - np.bincount(c0, w * dv, nc)
    N = 2 * nc + 2 * ch.runs
    # ties: over there = turned (here) + step, at both ends of every cut edge
    hs = np.nonzero(ch.step >= 0)[0]
    tw = m.twin[hs]
    here = np.r_[c0[hs], c1[hs]]
    there = np.r_[c1[tw], c0[tw]]
    s = np.r_[ch.step[hs], ch.step[hs]]
    R = _ROT[np.r_[ch.q[hs], ch.q[hs]]]
    _, uq = np.unique(np.stack([here, there, s], 1), axis=0, return_index=True)
    here, there, s, R = here[uq], there[uq], s[uq], R[uq]
    nt = len(here)
    r = np.arange(nt)
    # along a sharp edge one of the two numbers stays the same (and is whole, below)
    sh = np.nonzero(m.sharp)[0]
    even = np.round((m.along[sh] - ch.t[sh // 3]) / TURN).astype(int) % 2 == 0       # it runs along u: v stays
    line = np.unique(np.stack([c0[sh] + even * nc, c1[sh] + even * nc], 1), axis=0)
    line = np.unique(np.sort(line, axis=1), axis=0)
    rows, cols, vals = [], [], []
    for i in range(2):
        rows += [2 * r + i, 2 * r + i]
        cols += [there + i * nc, 2 * nc + 2 * s + i]
        vals += [np.ones(nt), -np.ones(nt)]
        for j in range(2):
            rows.append(2 * r + i)
            cols.append(here + j * nc)
            vals.append(-R[:, i, j].astype(float))
    k = 2 * nt + np.arange(len(line))
    rows += [k, k]
    cols += [line[:, 0], line[:, 1]]
    vals += [np.ones(len(k)), -np.ones(len(k))]
    ties = 2 * nt + len(line)
    C = sparse.coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(ties, N)).tocsr()
    stiff = float(abs(L.diagonal()).mean())
    irr = np.nonzero(ch.k)[0]
    first = np.full(m.nv, -1)
    first[m.a] = ch.place
    pts = first[irr] if len(irr) else np.zeros(1, np.int64)
    # the whole sheet may be shifted freely: its first irregular point is put at (0, 0), or the shift drowns all other numbers
    pin = np.zeros(N)
    pin[[pts[0], pts[0] + nc]] = stiff
    A = sparse.block_diag([L, L, sparse.csr_matrix((2 * ch.runs, 2 * ch.runs))]) + sparse.diags(1e-9 * stiff + pin)
    lu = splu(sparse.bmat([[A, C.T], [C, -EPS / stiff * sparse.eye(ties)]]).tocsc())
    b = np.r_[bu, bv, np.zeros(2 * ch.runs + ties)]
    # what must be whole: one copy of each irregular point (first), then every step
    # (of each line one number: the others along it are tied to it)
    _, lab = connected_components(sparse.coo_matrix((np.ones(len(line)), (line[:, 0], line[:, 1])), shape=(2 * nc, 2 * nc)), directed=False)
    own = np.setdiff1d(np.unique(line), np.r_[pts, pts + nc])
    own = own[np.unique(lab[own], return_index=True)[1]]
    want = np.r_[pts, pts + nc, own, 2 * nc + np.arange(2 * ch.runs)]
    x0 = lu.solve(b)
    np1 = 2 * len(pts) + len(own)

    def corners(x):
        return np.stack([x[:nc], x[nc:2 * nc]], 1)[ch.place].reshape(-1, 3, 2)          # each triangle's own corners

    def ready():
        S = np.zeros((N + ties, len(want)))
        S[want, np.arange(len(want))] = 1
        Z = lu.solve(S)                                    # how everything follows each of them
        K0 = Z[want]
        return lambda scale: rounded(scale, Z, (K0 + K0.T) / 2)

    def rounded(scale, Z, K0):
        K, mu = K0.copy(), x0[want] * scale
        size = K0.diagonal().max()
        lam = []
        points = np.arange(len(want)) < np1                # points first; the steps after them are mostly settled then
        goal = np.zeros(len(want))
        for stage in (points, ~points):
            left = stage.copy()
            while left.any():
                dg = K.diagonal()
                settled = left & (dg <= 1e-7 * size)
                if settled.any():
                    goal[settled] = np.round(mu[settled])
                    if abs(mu[settled] - goal[settled]).max() > 1e-2:
                        raise Uneven("a step came out between two whole numbers")
                    left &= ~settled
                    continue
                i = np.nonzero(left)[0]
                o = np.round(mu[i])
                j = int(np.argmin((o - mu[i]) ** 2 / dg[i]))
                a = i[j]
                goal[a] = o[j]
                col = K[:, a].copy()
                mu = mu + col * ((goal[a] - mu[a]) / col[a])
                K -= np.outer(col, col / col[a])
                left[a] = False
                lam.append(a)
        lam = np.array(lam)
        y = np.linalg.solve(K0[np.ix_(lam, lam)], goal[lam] - x0[want[lam]] * scale)
        x = x0 * scale + Z[:, lam] @ y
        return corners(x), goal[np1:].reshape(-1, 2).astype(np.int64)

    return ready, corners(x0)


def flipped(uv):
    a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    return a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0] <= 0


_SIDE = np.array([[0, -1], [1, 0], [0, 1], [-1, 0]])       # side s of a cell, between its corners s and s + 1
_CORNER = np.array([[-.5, -.5], [.5, -.5], [.5, .5], [-.5, .5]])


def _read_quads(ch, uv, steps):
    """The net of the whole-number lines: (points, quads, half-edges on a sharp edge). One quad for each cell's middle (half numbers), walked from to its
    neighbours."""
    m = ch.m
    # ties for both directions of every cut edge: there = R here + j
    R = _ROT[ch.q]
    j = np.zeros((3 * m.n, 2), np.int64)
    on = np.nonzero(ch.step >= 0)[0]
    j[on] = steps[ch.step[on]]
    j[m.twin[on]] = -np.einsum("nij,nj->ni", R[m.twin[on]], j[on])
    lo, hi = np.ceil(uv.min(1) - .5).astype(int), np.floor(uv.max(1) - .5).astype(int)
    e = np.roll(uv, -1, axis=1) - uv
    cells = {}
    where, mid = [], []
    for f in np.nonzero((hi >= lo).all(1))[0]:
        gx, gy = np.meshgrid(np.arange(lo[f, 0], hi[f, 0] + 1), np.arange(lo[f, 1], hi[f, 1] + 1), indexing="ij")
        q = np.stack([gx.ravel(), gy.ravel()], 1)
        r = q[:, None] + .5 - uv[f]
        ins = (e[f, :, 0] * r[:, :, 1] - e[f, :, 1] * r[:, :, 0] > 0).all(1)
        for x, y in q[ins]:
            cells[int(f), int(x), int(y)] = len(where)
            where.append(int(f))
            mid.append((x + .5, y + .5))
    nq = len(where)
    if nq < 6:
        raise CalmError("too few cells")
    uvl, el, tw, cut = uv.tolist(), e.tolist(), m.twin.tolist(), ch.cut.tolist()
    sharp = m.sharp.tolist()
    Rl, jl = R.tolist(), j.tolist()

    def walk(f, P, d):
        """from P in triangle f along d: the triangle, the place and the direction at the end, and whether a sharp edge was crossed"""
        px, py = P
        dx, dy = d
        came = -1
        over_sharp = False
        for _ in range(400):
            best, bh = 1.0, -1
            for s in range(3):
                if s == came:
                    continue
                ex, ey = el[f][s]
                den = ex * dy - ey * dx                    # below nothing: leaving over this edge
                if den >= 0:
                    continue
                qx, qy = uvl[f][s]
                t = -(ex * (py - qy) - ey * (px - qx)) / den
                if t < best:
                    best, bh = t, s
            if bh < 0:
                return f, (px + dx, py + dy), (dx, dy), over_sharp
            h = 3 * f + bh
            over_sharp |= sharp[h]
            if cut[h]:
                (a, b), (c, g) = Rl[h]
                jx, jy = jl[h]
                px, py = a * px + b * py + jx, c * px + g * py + jy
                dx, dy = a * dx + b * dy, c * dx + g * dy
            f, came = divmod(tw[h], 3)
        raise CalmError("a walk without an end")

    over = np.full(4 * nq, -1)                              # the half-edge of the net on the other side of each
    crease = np.zeros(4 * nq, bool)
    for i in range(nq):
        f, c = where[i], mid[i]
        for s in range(4):
            if over[4 * i + s] >= 0:
                continue
            g, q, d, x = walk(f, c, _SIDE[s].tolist())
            o = cells.get((g, int(np.floor(q[0])), int(np.floor(q[1]))))
            if o is None:
                raise CalmError("the net has a fold")
            back = 4 * o + int(np.argmin(((_SIDE + np.round(d)) ** 2).sum(1)))
            if over[back] >= 0:
                raise CalmError("the net has a fold")
            over[4 * i + s], over[back] = back, 4 * i + s
            crease[[4 * i + s, back]] = x
    h = np.arange(4 * nq)
    nx = h - h % 4 + (h % 4 + 1) % 4
    nv, c = connected_components(sparse.coo_matrix((np.ones(4 * nq), (h, nx[over])), shape=(4 * nq, 4 * nq)), directed=False)
    X = np.zeros((nv, 3))
    for v, i in zip(*np.unique(c, return_index=True)):     # each point from one of its cells
        g, q, _, _ = walk(where[i // 4], mid[i // 4], (.98 * _CORNER[i % 4]).tolist())
        w = np.clip(np.linalg.solve(np.c_[uv[g], np.ones(3)].T, np.array([q[0], q[1], 1.0])), 0, 1)
        X[v] = w @ m.V[m.F[g]] / w.sum()
    return X, c.reshape(-1, 4).astype(np.int64), crease


def split_points(V, F, side):
    """The mesh's points with normals, and points ``side`` apart inside triangles larger than that (a flat wall has points only at its
    rim, and the surface's samples in its middle would take a neighbour's for theirs). A point on a sharp edge once for each side: an averaged normal there belongs to neither side and
    pulls the fitted surface off both."""
    from .smooth import _scatter_add

    h, g = _inner_edges(F)
    n, a = face_normals_areas(V, F)
    ok = (n[h // 3] * n[g // 3]).sum(1) >= np.cos(np.radians(SHARP))
    h, g = h[ok], g[ok]
    nx = lambda i: i - i % 3 + (i % 3 + 1) % 3             # noqa: E731
    _, c = connected_components(sparse.coo_matrix((np.ones(2 * len(h)), (np.r_[h, nx(h)], np.r_[nx(g), g])), shape=(F.size, F.size)), directed=False)
    N = _scatter_add(c.reshape(-1, 3), n * a[:, None], c.max() + 1)
    P = np.empty_like(N)
    P[c] = V[F.reshape(-1)]
    N = N / np.maximum(np.linalg.norm(N, axis=1), 1e-300)[:, None]
    many = np.floor(a / side ** 2).astype(np.int64)
    f = np.repeat(np.arange(len(F)), many)
    k = np.arange(len(f)) + 1.0
    u, v = (k * 0.7548776662466927) % 1, (k * 0.5698402909980532) % 1          # an even spread (Roberts' sequence), folded into the triangle
    u, v = np.where(u + v > 1, 1 - u, u), np.where(u + v > 1, 1 - v, v)
    A, B, C = V[F[f, 0]], V[F[f, 1]], V[F[f, 2]]
    return np.vstack([P, A + u[:, None] * (B - A) + v[:, None] * (C - A)]), np.vstack([N, n[f]])


class CreasedCage:
    """smooth.QuadCage with creases: on both sides of a sharp edge the same curve, a cubic spline of the edge's own points alone, and no
    common slope. ``crease`` marks the net's half-edges on such an edge (4 f + k)."""

    def __new__(cls, V, Q, crease):
        from .smooth import QuadCage

        cage = QuadCage(V, Q)
        cage.calm = True
        cage.crease = crease if crease.any() else None
        if cage.crease is None:
            return cage
        nv, n4 = cage.nv, 4 * cage.nq
        one = sparse.identity(nv, format="csr")
        prev = np.arange(n4) // 4 * 4 + (np.arange(n4) % 4 + 3) % 4
        along = lambda a, b: (2 * one[a] + one[b]) / 3     # noqa: E731
        cage.Enext = _swap(cage.Enext, crease, along(cage.a, cage.b))
        cage.Eprev = _swap(cage.Eprev, crease[prev], along(cage.b[prev], cage.a[prev]))
        a, b = cage.a[crease], cage.b[crease]
        both = sparse.csr_matrix((np.ones(len(a)), (a, b)), shape=(nv, nv))
        deg = np.bincount(a, minlength=nv)
        # a point on the line follows the spline, a corner where lines meet is itself
        cage.Corner = _swap(cage.Corner, deg == 2, (4 * one + both) / 6)
        cage.Corner = _swap(cage.Corner, deg > 2, one)
        cage.bezier = cage._bezier_matrix()
        return cage


def _swap(M, rows, other):
    """M with the marked rows taken from the other matrix"""
    return (sparse.diags((~rows).astype(float)) @ M + sparse.diags(rows.astype(float)) @ other).tocsr()


class CalmNet:
    """The field of one closed mesh, found once; net(quads) gives the net of about that many quads."""

    def __init__(self, V, F, report=NULL):
        from .smooth import robust_decimate

        if len(F) > THIN_TO:
            V, F = robust_decimate(V, F, THIN_TO, report)
        V, F = np.asarray(V, float), np.asarray(F, np.int64)
        side = np.sqrt(2.3 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1).sum() / 2 / (THIN_TO / 2))
        V, F = evened(V, F, side)
        # on an even mesh whole rows of cell middles fall exactly on its edges, where no side can be told: this copy is only a guide
        # for the net, so its points are shaken by a hair (always the same way)
        hair = SHAKE * np.median(np.linalg.norm(V[F[:, 0]] - V[F[:, 1]], axis=1))
        self.m = m = Tri(V + np.random.default_rng(0).uniform(-hair, hair, V.shape), F)
        p, t0 = first_field(m)
        self.field = Field(m, t0)
        self.before = int((self.field.index(self.field.solve(p)[1]) != 0).sum())
        if self.before > MANY:
            raise CalmError(f"its surface asks for {self.before} irregular points")
        self.p, self.t, _, _, self.k, self.gone = calm_field(m, self.field, p)
        five, three = np.nonzero(self.k < 0)[0], np.nonzero(self.k > 0)[0]
        self.closest = np.inf                              # along the edges, between a five and a three
        if len(five) and len(three):
            G = sparse.csr_matrix((m.len, (m.a, m.b)), shape=(m.nv, m.nv))
            self.closest = float(dijkstra(G, indices=five)[:, three].min())
        self._sheets = {}

    def _sheet(self, near):
        """the cut sheet and its rounding, once for each set of irregular points"""
        p, t, k, gone = self.p, self.t, self.k, self.gone
        if self.closest < near:
            p, t, _, _, k, n = calm_field(self.m, self.field, p, near)
            gone += n
        key = k.tobytes()
        if key not in self._sheets:
            ch = Chart(self.m, p, t, k)
            try:
                self._sheets[key] = ch, _Whole(ch).at, gone
            except Folded as e:
                self._sheets[key] = e
        if isinstance(self._sheets[key], Folded):
            raise self._sheets[key]
        return self._sheets[key]

    def net(self, quads):
        """The net of about ``quads`` quads: (points, quads, half-edges on a sharp edge). The whole numbers are found on a net GRAINS times
        coarser and each of its cells is then divided: lines from two irregular points that would pass each other by a quad or two,
        with a strip of a face between them, fall on one line."""
        for grain in GRAINS:
            if quads / grain ** 2 < COARSEST and grain > 1:
                continue
            try:
                return self._net(quads, grain)
            except Folded:                          # (one map for every grain)
                raise
            except CalmError:
                if grain == 1:
                    raise

    def _net(self, quads, grain):
        from .smooth import check_quad_mesh

        side = np.sqrt(self.m.area.sum() / quads) * grain
        self.chart, at, self.gone_here = self._sheet(CLOSE * side / grain)
        for k in range(SWEEP):                             # (cheap: nothing is factored again)
            try:
                uv, steps = at((1 + (k + 1) // 2 * (-1) ** k * 0.005) / side, grain == 1)
                break
            except Uneven:
                if k == SWEEP - 1:
                    raise
        self.flips, self.grain = int(flipped(uv).sum()), grain
        if self.flips and grain > 1:
            raise CalmError("too coarse for this surface")
        X, Q, crease = _read_quads(self.chart, uv * grain, steps * grain)
        ok, why = check_quad_mesh(X, Q)
        if not ok:
            raise CalmError(why)
        # an irregular point rounded onto a sharp edge leaves a quad with a corner bent flat there: a vase's foot came 0.35 out of its
        # plane beside each. Only those the crosses have there (a box's corners) belong on it.
        val = np.bincount(Q.reshape(-1))
        on = np.zeros(self.m.nv, bool)
        on[self.m.a[self.m.sharp]] = True
        if (val[np.unique(Q.reshape(-1)[crease])] != 4).sum() > (self.chart.k[on] != 0).sum():
            raise CalmError("an irregular point fell on a sharp edge")
        # corners - edges + faces is corners - faces in a net of quads: the same as the mesh's
        if len(X) - len(Q) != self.m.nv - self.m.n // 2:
            raise CalmError("the net has another number of holes than the mesh")
        return X, Q, crease


def _side(V, F, cage):
    """half a middling quad's side"""
    return float(np.sqrt(face_normals_areas(V, F)[1].sum() / cage.nq)) / 2


def off_mesh(cage, X, V, F, n=9, most=60000):
    """How far the mesh's own points stand off the fitted surface and the surface off the mesh: (99%, worst). Each is measured to the tangent plane of the nearest
    of n x n samples a quad, as the distance to the sample itself reads the samples' spacing and not the fit."""
    from .smooth import _patch_weights

    Bz = (cage.bezier @ X).reshape(cage.nq, 16, 3)
    Y, U, W = (np.ascontiguousarray(np.tensordot(_patch_weights(n, False, d), Bz, axes=([1], [1])).transpose(1, 0, 2)).reshape(-1, 3)
               for d in (None, "u", "v"))
    N = np.cross(U, W)
    N /= np.maximum(np.linalg.norm(N, axis=1), 1e-300)[:, None]
    P, M = split_points(V, F, _side(V, F, cage))
    k = int(np.ceil(len(P) / most))
    P, M = P[::k], M[::k]
    d, i = cKDTree(Y).query(P, k=8)
    # (a sample that faces another way belongs to another side of a sharp edge or a thin wall)
    same = np.cos(np.radians(SHARP))
    d = np.where(abs((N[i] * M[:, None]).sum(2)) > same, d, d + d[:, -1:])
    o = np.argsort(d, axis=1)[:, :4]
    d, i = np.take_along_axis(d, o, 1), np.take_along_axis(i, o, 1)
    h = abs(((P[:, None] - Y[i]) * N[i]).sum(2))
    # and back: how far the surface's samples stand off the mesh, in the same way
    s = np.sign(np.median((N[i[:, 0]] * M).sum(1))) or 1.0
    k = int(np.ceil(len(Y) / (4 * most)))
    d, i = cKDTree(P).query(Y[::k], k=8)
    back = np.where((s * (M[i] * N[::k][:, None]).sum(2) > same) & (d <= 1.5 * d[:, :1] + 1e-300), abs(((Y[::k][:, None] - P[i]) * M[i]).sum(2)), np.inf).min(1)
    back = back[np.isfinite(back)]                         # (none on its side among the nearest: it says nothing)
    # (its worst is left out: where the mesh bends within a triangle, that reads the bend, 0.19 on a vase that is 0.05 off)
    d99 = float(max(np.quantile(h, .99), np.quantile(back, .99)))
    return d99, max(d99, float(h.max()))


def fading(V, F):
    """The length of the longest sharp line of a mesh that ends inside an area: it parts nothing, so the net has no line there and its faces round the edge off (a ridge that fades
    out was 0.40 off, for a tolerance of 0.038). Lines that part areas, and the outlines of chips, don't count."""
    h, g = _inner_edges(F)
    n, _ = face_normals_areas(V, F)
    sharp = (n[h // 3] * n[g // 3]).sum(1) < np.cos(np.radians(SHARP))
    if not sharp.any():
        return 0.0
    _, area = connected_components(sparse.coo_matrix((np.ones((~sharp).sum()), (h[~sharp] // 3, g[~sharp] // 3)), shape=(len(F), len(F))), directed=False)
    on = np.nonzero(sharp & (area[h // 3] == area[g // 3]))[0]
    if not len(on):
        return 0.0
    a, b = F.reshape(-1)[h[on]], np.roll(F, -1, axis=1).reshape(-1)[h[on]]
    _, line = connected_components(sparse.coo_matrix((np.ones(len(on)), (a, b)), shape=(len(V), len(V))), directed=False)
    return float(np.bincount(line[a], np.linalg.norm(V[a] - V[b], axis=1)).max())


def refuse_fading(V, F, area=None):
    """CalmError where a sharp line longer than FADES sides of a quad of the first net ends inside an area."""
    area = float(face_normals_areas(V, F)[1].sum()) if area is None else area
    long, side = fading(V, F), float(np.sqrt(area / SMALLEST))
    if long > FADES * side:
        raise CalmError(f"a sharp edge {long:.3g} long ends inside an area")


def search(net, fit, tol, first, most, report=NULL):
    """The coarsest calm net whose surface follows the mesh: (what fit made of it, 99% within, the worst, does it hold), or None. net(size): the net of about so many quads, or
    CalmError; fit(net): (anything, 99%, worst), or CalmError where its surface is no use.

    No size is asked for twice and no net fitted twice. The next size comes from how fast the distance has fallen so far; before two are known, as for a spline of the third degree
    (h^3). Where a size gives nothing, the next lies between it and the last that did: a net just above the last good one is often to be had where a much denser one isn't."""
    asked, seen, folds = set(), set(), np.inf
    best = last = bad = why = None          # (last: the last size that gave a net, and its worst; bad: the smallest that gave none after it)
    size, fits, barren = float(first), 0, 0
    for _ in range(3 * TRIES):
        found = None
        for nudge in NUDGES:
            s = int(round(size * nudge))
            if s in asked:
                continue
            asked.add(s)
            try:
                found = net(s)
                break
            except (Uneven, Folded) as e:       # (the sizes beside this one were gone through already: SWEEP; or they play no part)
                why = e
                break
            except CalmError as e:
                why = e
        got = None
        if found is not None and len(found[1]) not in seen:
            seen.add(len(found[1]))
            fits += 1
            try:
                got = fit(found)
            except CalmError as e:
                why = e
                report.log(f"The calm net of {len(found[1])} quads is not usable ({e})")
                area = getattr(e, "area", None)         # (how much of the surface folds back on itself)
                if area is not None and last is None and area >= folds:
                    report.log("A finer calm net folds no less, so no more are tried")
                    break
                folds = np.inf if area is None else area
        elif found is None:
            report.log(f"No calm net of {size:.0f} quads ({why})")
        if got is not None:
            _, d99, worst = got
            if best is None or d99 < best[1]:
                best = (*got, d99 <= tol)
            if worst <= tol or size >= most:
                break
            fall = 1.5 if last is None or worst >= last[1] else np.log(last[1] / worst) / np.log(size / last[0])
            last = size, worst
            size = min(most, size * max(1.5, 1.2 * (worst / tol) ** (1 / max(fall, .5))))
            if bad is not None and size >= bad:
                size = np.sqrt(last[0] * bad)
        elif last is None:
            barren += found is None
            if size >= most or barren >= BARREN:
                break
            size = min(most, size * 1.5)
        else:
            bad = size
            size = np.sqrt(last[0] * bad)
        if fits >= TRIES or last is not None and size < 1.1 * last[0]:
            break
    return best


def calm_cage(shell, tol, quads, report=NULL):
    """The coarsest calm net whose fitted surface follows the mesh: (cage, points, 99%, worst, does it hold), or None. ``quads`` is the
    size of the net the remesher would make."""
    from .smooth import SmoothError, fit_cage

    try:
        refuse_fading(shell.V, shell.F)
        calm = CalmNet(shell.V, shell.F, report)
    except (CalmError, SmoothError) as e:
        report.log(f"No calm net for this piece ({e})")
        return None
    report.log(f"Calm net: {calm.before} irregular points, {int((calm.k != 0).sum())} after {calm.gone} pairs were cancelled")

    def fit(net):
        cage = CreasedCage(*net)
        X = fit_cage(cage, shell.V, shell.F, report=report)[0]
        d99, worst = off_mesh(cage, X, shell.V, shell.F)
        report.log(f"Calm net of {cage.nq} quads, {int((cage.valence != 4).sum())} irregular points: 99% of the mesh within {d99:.3g}, "
                   f"worst {worst:.3g} (tolerance {tol:.3g})")
        return (cage, X), d99, worst
    got = search(calm.net, fit, tol, SMALLEST, MOST * quads, report)
    return None if got is None else (*got[0], *got[1:])
