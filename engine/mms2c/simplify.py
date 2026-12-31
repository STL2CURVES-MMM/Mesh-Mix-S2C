# Modified 2026-12-31: the same triangles in about an eighth of the time (a housing of 1.33M triangles: 157 to 20 s).
# A collapse is measured only as far as its yes or no needs, distances go coordinate by coordinate, and the measuring is shared among threads.
# Modified 2026-12-26 (for computers with less memory): the distances of a
# check are measured PAIRS at a time (_runs, _check). The triangles are the same.
"""Thin out an over-dense mesh without moving any corner off the true surface.

A CAD export at very fine resolution (a million triangles for a part a few centimetres
across) is slow to convert and gains nothing from the extra triangles: the curves are
found from the corners, which already lie on the true surfaces. This removes corners by
collapsing each onto a neighbour (a "half-edge collapse": no corner is ever moved or
created, as in meshoptimizer), for as long as the surface stays within a set distance of
the original:

- each corner carries the planes of the original triangles around it (a quadric, as in
  Garland and Heckbert's simplification), which ranks the collapses: flat areas and
  sharp edges cost nothing to thin along and everything to cross, so walls lose their
  extra corners, straight edges keep their ends and creases stay;
- every corner removed so far stays attached to the triangle nearest to it, and a
  collapse that changes that triangle must find it another within the distance (so no
  original corner ever ends up further than that from the simplified surface);
- no triangle may flip, turn sharply or go needle-thin, and the mesh must stay a closed
  surface (the two ends of an edge share exactly the two corners across it).

Collapses are chosen in passes of non-interfering edges, cheapest first, which suits
numpy far better than one collapse at a time.

A collapse refused in one pass is refused again in the next unless something round its
moving corner changed, since the check reads only that corner's triangles and the removed
corners attached to them. Such refusals are remembered, not measured again: the late
passes refuse 98% of what they check, and each check there measures hundreds of attached
corners (on a 1.25M-triangle part, 14.5M checks for 555,000 collapses taken). The
triangles returned are the same as without the memory.

A check only has to say yes or no, so it stops at the first thing that settles it: a triangle
that turns too far, then the moving corner, then the attached corners, each of which needs
one triangle near enough and is first held against the one it already lies on. How far each
really is, and from which triangle, is worked out only for the collapses that are taken.
"""

import math
import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np

MAX_TURN_DEG = 20      # a triangle's normal may turn at most this much in one collapse
MIN_SHAPE = 0.02       # nor may it end up thinner than this (area / longest side squared)
CHUNK = 4096           # collapses checked at a time: small, because a collapse taken shuts out those round it, and
#                        the ones shut out by the time their turn comes need no check (the result is the same at
#                        any size; at 50,000 a 1.25M-triangle part checked 1,021,381 collapses in its first pass
#                        and took 65,436)
PAIRS = 2 ** 15        # pairs of a corner and a triangle a thread measures at a time (417 bytes of workspace each while
#                        the distances are worked out, so 14 MB a thread): thousands of removed corners can hang on one
#                        flat triangle, and 4,096 collapses measured in one go took over 8 GB on a part of 1.07M
#                        triangles. The result is the same at any size
GATHER = 1024          # collapses (still free) gathered before they are checked together, so that the threads get enough to
#                        do: most of a chunk's are shut out by those taken before it. The result is the same at any size
PIECE = 512            # a thread gets at least this many of them (with 64 the threads waited for one another: 96 s of their time for
#                        8 s of work). The result is the same at any size
THREADS = max(1, min(4, (os.cpu_count() or 2) - 2))      # threads the measuring is shared among (numpy lets the others run while it
#                        works; on 16 cores 4 took as long as 8, for less of the processor). The result is the same for any number


def simplify(pts, tris, max_error, target=0, log=None):
    """Triangles (indices into pts, which are left unchanged) of the simplified mesh:
    every original corner lies within max_error of it."""
    with ThreadPoolExecutor(THREADS) as pool:
        return _simplify(pts, tris, max_error, target, log, pool.map if THREADS > 1 else map)


def _simplify(pts, tris, max_error, target, log, each):
    """simplify; each(function, items) gives the answers in the items' order, worked out side by side or not."""
    tris = np.asarray(tris, dtype=np.int64).copy()
    n = len(pts)
    Q, W = _quadrics(pts, tris, n)
    gone = np.zeros(0, np.int64)       # removed corners
    near = np.zeros(0, np.int64)       # the triangle each lies nearest to
    refused = np.zeros(0, np.int64)    # collapses (src * n + dst) refused and unchanged since
    for _ in range(200):
        if target and len(tris) <= target:
            break
        done = _pass(pts, tris, Q, W, max_error, gone, near, refused, each)
        if done is None:
            break
        tris, gone, near, removed, refused = done
        if log:
            log(f"    simplify pass: {removed} corners removed, {len(tris)} triangles")
        if removed < 0.002 * len(tris):
            break
    return tris


def _quadrics(pts, tris, n):
    """Per corner: sum over its triangles of area * (distance to the triangle's plane)^2,
    as the 10 coefficients of a symmetric 4x4 matrix, and the summed area."""
    a, b, c = (pts[tris[:, k]] for k in range(3))
    cross = np.cross(b - a, c - a)
    area = np.linalg.norm(cross, axis=1) / 2
    nrm = cross / np.maximum(2 * area, 1e-300)[:, None]
    d = -np.einsum("ij,ij->i", nrm, a)
    x, y, z = nrm.T
    coeff = np.c_[x * x, x * y, x * z, x * d, y * y, y * z, y * d, z * z, z * d, d * d] * area[:, None]
    Q = np.zeros((n, 10))
    W = np.zeros(n)
    for k in range(3):
        np.add.at(Q, tris[:, k], coeff)
        np.add.at(W, tris[:, k], area)
    return Q, W


def _evaluate(Q, p):
    """Quadric Q (m, 10) at points p (m, 3)."""
    x, y, z = p.T
    return (Q[:, 0] * x * x + 2 * Q[:, 1] * x * y + 2 * Q[:, 2] * x * z + 2 * Q[:, 3] * x
            + Q[:, 4] * y * y + 2 * Q[:, 5] * y * z + 2 * Q[:, 6] * y
            + Q[:, 7] * z * z + 2 * Q[:, 8] * z + Q[:, 9])


def _cost(pts, Q, W, src, dst):
    """What moving each src onto its dst costs: the mean squared distance of dst to the planes of both."""
    return np.maximum(_evaluate(Q[src] + Q[dst], pts[dst]) / np.maximum(W[src] + W[dst], 1e-300), 0)


def _in_order(values, each):
    """np.argsort(values, kind="stable"): pieces sorted side by side, then merged (a stable sort finds the sorted runs)."""
    size = max(PAIRS, -(-len(values) // THREADS))
    order = np.concatenate([np.zeros(0, np.int64), *each(lambda i: i + np.argsort(values[i:i + size], kind="stable"), range(0, len(values), size))])
    return order[np.argsort(values[order], kind="stable")]


def _csr(keys, n):
    """Order of the entries by key (equal keys as they stood), and where each key's run starts (n + 1 entries)."""
    m = max(len(keys), 1)
    order = np.sort(keys * m + np.arange(len(keys))) % m      # (as a stable argsort gives, in a quarter of the time)
    return order, _starts(keys, n)


def _starts(keys, n):
    """Where each key's run starts once the entries are in order (n + 1 entries)."""
    return np.r_[0, np.cumsum(np.bincount(keys, minlength=n))]


def _among(keys, those):
    """Which keys are among those (sorted)."""
    if not len(those):
        return np.zeros(len(keys), bool)
    return those[np.minimum(np.searchsorted(those, keys), len(those) - 1)] == keys


def _expand(ptr, rows):
    """For each r in rows, the positions ptr[r] .. ptr[r + 1] - 1, all concatenated, and
    for each position which entry of rows it came from."""
    size = ptr[rows + 1] - ptr[rows]
    owner = np.repeat(np.arange(len(rows)), size)
    pos = np.repeat(ptr[rows] - (np.cumsum(size) - size), size) + np.arange(size.sum())
    return pos, owner


def _runs(size, most):
    """Ranges (i, j) that cut entries of these sizes into runs of at most `most` in all (an entry over it stands alone)."""
    end = np.cumsum(size)
    i = 0
    while i < len(size):
        j = max(i + 1, int(np.searchsorted(end, (end[i - 1] if i else 0) + most, side="right")))
        yield i, j
        i = j


def _pass(pts, tris, Q, W, max_error, gone, near, refused=None, each=map):
    """One pass. refused: the collapses (src * n + dst, sorted) a former pass's check refused and
    whose moving corner's surroundings haven't changed since; they are not checked again. Returns
    the new triangles, removed corners, their triangles, how many were removed, and the refusals
    that still hold after this pass."""
    n = len(pts)
    if refused is None:
        refused = np.zeros(0, np.int64)
    e = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
    keys, count = np.unique(np.minimum(e[:, 0], e[:, 1]) * n + np.maximum(e[:, 0], e[:, 1]), return_counts=True)
    edges = np.c_[keys // n, keys % n]
    # corners on an open or shared-by-more-than-two edge stay put
    locked = np.zeros(n, bool)
    locked[edges[count != 2].ravel()] = True
    edges = edges[count == 2]
    edges = edges[~locked[edges[:, 0]] & ~locked[edges[:, 1]]]
    if not len(edges):
        return None
    # every edge both ways (src moves onto dst), cheapest first; without those refused before, nothing round
    # their src having changed (in the late passes nearly all: their cost needn't be known)
    src = np.r_[edges[:, 0], edges[:, 1]]
    dst = np.r_[edges[:, 1], edges[:, 0]]
    new = ~_among(src * n + dst, refused)
    src, dst = src[new], dst[new]
    cost = np.concatenate([np.zeros(0), *each(lambda i: _cost(pts, Q, W, src[i:i + PAIRS], dst[i:i + PAIRS]), range(0, len(src), PAIRS))])
    ok = cost <= max_error ** 2
    order = _in_order(cost[ok], each)
    src, dst = src[ok][order], dst[ok][order]
    if not len(src):
        return None

    # (each edge stands in `keys` once, so both ways it is there once too: a sort is enough. np.unique without
    # counts goes through a hash table, 48 times slower than a sort on 4M different numbers in numpy 2.5)
    both_ways = np.sort(np.r_[keys, keys % n * n + keys // n])
    nb = both_ways % n
    nb_ptr = _starts(both_ways // n, n)
    tri_order, tri_ptr = _csr(tris.ravel(), n)
    tri_of = tri_order // 3
    gone_order, gone_ptr = _csr(near, len(tris))      # removed corners by triangle

    # non-interfering collapses, cheapest first: no triangle may hold two corners that
    # move, and no corner that moves or is moved onto may neighbour another that moves
    # (so each collapse sees the neighbourhood it was checked against); the two ends
    # must share exactly the two corners across their edge, or the surface would pinch.
    # Each is checked (in batches) before it is taken.
    touched = np.zeros(n, bool)
    chosen = []
    now_refused = [refused]
    waiting, many = [], 0
    for start in range(0, len(src), CHUNK):
        s_, d_ = src[start:start + CHUNK], dst[start:start + CHUNK]
        free = ~touched[s_] & ~touched[d_]
        s_, d_ = s_[free], d_[free]
        # before the costly check, the two tests that need none: a neighbour of the moving corner already
        # shut out (it only ever becomes more so), and the two ends not sharing exactly two corners
        pos, owner = _expand(nb_ptr, s_)
        free = np.bincount(owner, weights=touched[nb[pos]], minlength=len(s_)) == 0
        s_, d_ = s_[free], d_[free]
        pos, owner = _expand(nb_ptr, s_)
        free = np.bincount(owner, weights=_among(nb[pos] * n + d_[owner], both_ways), minlength=len(s_)) == 2
        waiting.append((s_[free], d_[free]))
        many += len(waiting[-1][0])
        if not many or (many < GATHER and start + CHUNK < len(src)):
            continue
        s_, d_ = (np.concatenate(x) for x in zip(*waiting))
        waiting, many = [], 0
        size = max(PIECE, -(-len(s_) // THREADS))
        good = np.concatenate(list(each(lambda i: _check(pts, tris, tri_ptr, tri_of, gone, gone_order, gone_ptr, s_[i:i + size],
                                                         d_[i:i + size], max_error)[0], range(0, len(s_), size))))
        now_refused.append(s_[~good] * n + d_[~good])
        for s, d in zip(s_[good].tolist(), d_[good].tolist()):
            if touched[s] or touched[d]:
                continue
            ns = nb[nb_ptr[s]:nb_ptr[s + 1]]
            if touched[ns].any():
                continue
            touched[s] = True
            touched[ns] = True
            chosen.append((s, d))
    if not chosen:
        return None
    cs, cd = np.array(chosen, dtype=np.int64).T

    # apply: the triangles round each moved corner now use its new corner; the removed
    # corners attached to them (and the moved corner itself) go to the nearest of those
    _, fan, fan_owner, pts_idx, pts_tri = _check(pts, tris, tri_ptr, tri_of, gone, gone_order,
                                                 gone_ptr, cs, cd, max_error, attach=True, each=each)
    new_tris = tris.copy()
    for k in range(3):
        col = new_tris[fan, k]
        new_tris[fan, k] = np.where(col == cs[fan_owner], cd[fan_owner], col)
    alive = ((new_tris[:, 0] != new_tris[:, 1]) & (new_tris[:, 1] != new_tris[:, 2])
             & (new_tris[:, 2] != new_tris[:, 0]))
    renumber = np.cumsum(alive) - 1
    reattached = np.zeros(len(gone), bool)
    reattached[gone_order[_expand(gone_ptr, fan)[0]]] = True
    gone = np.r_[gone[~reattached], pts_idx]
    near = np.r_[renumber[near[~reattached]], renumber[pts_tri]]
    Q[cd] += Q[cs]
    W[cd] += W[cs]
    # a refusal holds while its moving corner's triangles, and the removed corners attached to
    # them, are as they were: both change only in the triangles round a corner that moved, so
    # for that corner and its neighbours (the corner it moved onto is one of them)
    changed = np.zeros(n, bool)
    changed[cs] = True
    changed[nb[_expand(nb_ptr, cs)[0]]] = True
    refused = np.concatenate(now_refused)
    refused = np.sort(refused[~changed[refused // n]])
    return new_tris[alive], gone, near, len(cs), refused


def _check(pts, tris, tri_ptr, tri_of, gone, gone_order, gone_ptr, cs, cd, max_error, attach=False, each=map):
    """Which collapses (cs[i] onto cd[i]) keep every changed triangle from flipping,
    turning sharply or going needle-thin, and keep the moved corner and the removed
    corners attached to the changed triangles within the error of the triangles now
    there. With attach, also: the changed triangles, the collapse each belongs to, and
    each checked corner with the (surviving) triangle now nearest to it."""
    pos, which = _expand(tri_ptr, cs)
    fan = tri_of[pos]
    T = tris[fan]
    keep_tri = ~(T == cd[which][:, None]).any(axis=1)       # the two across the edge vanish
    moved = np.where(T == cs[which][:, None], cd[which][:, None], T)
    before, after = pts[T], pts[moved]
    n0 = np.cross(before[:, 1] - before[:, 0], before[:, 2] - before[:, 0])
    n1 = np.cross(after[:, 1] - after[:, 0], after[:, 2] - after[:, 0])
    a0, a1 = np.linalg.norm(n0, axis=1), np.linalg.norm(n1, axis=1)
    turn = np.einsum("ij,ij->i", n0, n1) / np.maximum(a0 * a1, 1e-300)
    side = np.linalg.norm(after - after[:, [1, 2, 0]], axis=2).max(axis=1)
    shape = a1 / 2 / np.maximum(side ** 2, 1e-300)
    bad = keep_tri & ((turn < math.cos(math.radians(MAX_TURN_DEG))) | (shape < MIN_SHAPE))
    reject = np.zeros(len(cs), bool)
    np.logical_or.at(reject, which, bad)

    # corners to check per collapse: the moving one, and the removed ones attached to
    # any of its triangles; each against every surviving new triangle of its collapse
    kept = np.nonzero(keep_tri)[0]
    kept_ptr = np.searchsorted(which[kept], np.arange(len(cs) + 1))
    if not attach:
        # only yes or no is asked, so nothing is measured that can't change it. A collapse already refused:
        # nothing. Then the moving corner, one point; if it ends up too far, not those attached either. Then each
        # attached corner against the new form of the triangle it lies on: near enough there, it needs no other
        good = ~reject
        at = np.nonzero(good)[0]
        good[at] = _nearest(pts[cs[at]], at, after, kept, kept_ptr)[0] <= max_error
        rows = np.nonzero(good[which])[0]
        gpos, gowner = _expand(gone_ptr, fan[rows])
        hung, row = gone[gone_order[gpos]], rows[gowner]
        far = np.ones(len(hung), bool)
        own = np.nonzero(keep_tri[row])[0]
        for i in range(0, len(own), PAIRS):
            o = own[i:i + PAIRS]
            far[o] = ~(_point_triangle_pairs(pts[hung[o]], after[row[o]]) <= max_error)
        hung, of = hung[far], which[row[far]]
        good[of[~(_nearest(pts[hung], of, after, kept, kept_ptr)[0] <= max_error)]] = False
        return good, None
    gpos, gowner = _expand(gone_ptr, fan)
    pts_idx = np.r_[cs, gone[gone_order[gpos]]]
    pts_of = np.r_[np.arange(len(cs)), which[gowner]]
    nearest, best = _nearest(pts[pts_idx], pts_of, after, kept, kept_ptr, which_one=True, each=each)
    worst = np.zeros(len(cs))
    np.maximum.at(worst, pts_of, nearest)
    return ~reject & (worst <= max_error), fan, which, pts_idx, np.where(best < 0, -1, fan[best])


def _nearest(P, of, after, kept, kept_ptr, which_one=False, each=map):
    """For each point P[i], how far the nearest of the triangles that collapse of[i] keeps is (inf where it keeps
    none), and with which_one also which row of `after` that is (the first of equals, -1 for none). PAIRS at a time."""
    size = np.diff(kept_ptr)[of]
    nearest = np.full(len(P), np.inf)
    best = np.full(len(P), -1)

    def run(ij):        # (each writes its own points' places only)
        i, j = ij
        ppos, powner = _expand(kept_ptr, of[i:j])
        if not len(ppos):
            return
        d = _point_triangle_pairs(P[i:j][powner], after[kept[ppos]])
        some = i + np.nonzero(size[i:j])[0]                    # (a point's pairs stand together, in the triangles' order)
        start = np.cumsum(size[some]) - size[some]
        nearest[some] = np.minimum.reduceat(d, start)
        if which_one:
            hit = np.nonzero(d == nearest[i:j][powner])[0]
            hit = hit[np.r_[True, powner[hit][1:] != powner[hit][:-1]]]
            best[i + powner[hit]] = kept[ppos[hit]]
    list(each(run, _runs(size, PAIRS)))
    return nearest, best


def _point_triangle_pairs(P, T):
    """Distance from each point P[i] to the triangle T[i] (i-th with i-th). Coordinate by coordinate, which numpy
    does several times faster than rows of three; the sums are taken in the order it adds a row in, so the
    numbers are the same to the last digit."""
    p = [P[:, k] for k in range(3)]
    a, b, c = ([T[:, i, k] for k in range(3)] for i in range(3))
    ab, ac, ap, bp, cp = _minus(b, a), _minus(c, a), _minus(p, a), _minus(p, b), _minus(p, c)
    d1, d2 = _dot(ab, ap), _dot(ac, ap)
    d3, d4 = _dot(ab, bp), _dot(ac, bp)
    d5, d6 = _dot(ab, cp), _dot(ac, cp)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
    denom = va + vb + vc
    denom = np.where(np.abs(denom) > 1e-300, denom, 1e-300)
    v, w = vb / denom, vc / denom
    off = [p[k] - (a[k] + ab[k] * v + ac[k] * w) for k in range(3)]
    least = np.where((v >= 0) & (w >= 0) & (v + w <= 1), _dot(off, off), np.inf)       # (squares, to the end)
    bc = _minus(c, b)
    for start, e, along in ((a, ab, d1), (b, bc, _dot(bp, bc)), (c, _minus(a, c), -d6)):
        t = np.minimum(np.maximum(along / np.maximum(_dot(e, e), 1e-300), 0), 1)
        off = [p[k] - (start[k] + e[k] * t) for k in range(3)]
        least = np.minimum(least, _dot(off, off))
    return np.sqrt(least)


def _minus(u, v):
    return [u[k] - v[k] for k in range(3)]


def _dot(u, v):
    return u[0] * v[0] + u[1] * v[1] + u[2] * v[2]
