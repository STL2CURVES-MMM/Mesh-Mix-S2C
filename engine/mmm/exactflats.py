# exactflats.py: new 2026-12-28. Used only with DESIGN_EXACT_FLATS=1, standing on:
# mmm/gridstep.py asks it, and nothing else does.
"""Whether any corner of a mesh could stand off a surface of its design.

A limit is loosened for a file's rounding because rounding moves corners off the surfaces they were worked out on. A part made of flats that
pass through their corners exactly has no such corner: a box with chamfers, a tray, a ruler. Whether its numbers were drawn or rounded can't
be told, and needn't be. The looseness has nothing to do there, and it does harm: a box of 200 x 100 x 0.2 written as text reads as "one
digit", a step of 100, and its corners may stand 693 units off (eight floors of 87).

The first form asked whether anything SHOWS a rounding, and took silence for "drawn". A critic made 63 rounded parts on which nothing shows
it: small holes of 12 to 24 sides, slots, ellipses, holes in a text of few decimals. Their corners do stand off, and the tight limit would have lost the
holes. So the question is asked the other way round (``could_stand_off``), and what can't be told apart keeps the limit it has. In whole steps of
the print every test is exact:

1. Every edge has two triangles, turned alike, or four and more where bodies touch along it, and then each is asked beside each. Elsewhere the
   mesh can't say.
2. Neighbours lie in one plane exactly, or are plainly bent. Nearly flat ones, within a few steps and under NEARLY_FLAT degrees, are one flat that
   a rounding bent apart, or a gentle curve's.
3. No facet could be a piece of a curve: none is bent by less than GENTLE degrees at two of its neighbours, whichever way (a twisted wall's are bent
   out at one edge and in at the next). A chamfer is, and it is let through where its direction and theirs are a designer's: square to an axis,
   or exactly even between two or three of them. A rounding leaves a curve's facet such a direction only by symmetry, and then its corners lie
   on the curve as exactly.
4. No two flats miss being one plane by a hair (``_one_plane``): a long wall cut by a slot, turned and then rounded.
5. No two flats miss being parallel by a hair, nor one a coordinate axis (``_nearly_parallel``). Each passes through its corners, but the limit is
   also the room in which ``regular.regularise`` makes such walls one direction again, and a tight one leaves it none: a stair turned by 17 degrees
   and rounded to hundredths would have kept 29 pairs of walls up to 0.055 degrees off (the second form's critic).

It is careful on purpose: a gusset, a hexagon and most random outlines stay as they were."""
import math

import numpy as np

TOUCHING = 8            # triangles on one edge, at most, where bodies touch along it
GENTLE = 75.0           # degrees: a hole of five sides bends by 72. Coarser ones are nobody's round
NEARLY_FLAT = 30.0      # degrees, and
NEAR = 5.0              # steps: how far off its larger neighbour's plane the far corner of a facet may stand and still be taken for one flat with it. A rounding moves a
#                         corner by up to 0.87 of a step, and the plane's own three as much. The corner of a small chamfer stands as near and is bent by 35 and more
HAIR = 2.0              # steps: how far rounding can put a corner off the plane of a flat it belongs to: 0.87 for itself, and as much for each of the plane's own
ROUNDED = 0.9           # steps:... off the plane both flats were worked out in, laid through all their corners: sqrt 3 / 2
SLANTED_MOST = 400      # flats not square to an axis that are asked for one plane with every other, at most: more of them aren't asked (a cost bound)
MOST = 40000            # triangles: a larger mesh isn't asked (a cost bound, about a second: the arithmetic is in whole numbers of any length)


def could_stand_off(V, F, form, times=1.0):
    """What on this mesh could stand off a surface, in words, or None where nothing could. V: corners, joined where they are equal, every value on the
    print ``form`` (roundings.step); F: triangles. times: how many of its steps the rounding asked about is, where the values lie on a finer one."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    from . import roundings
    F = np.asarray(F, dtype=np.int64)
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])]
    if not 4 <= len(F) <= MOST:
        return f"{len(F)} triangles: too many to ask, or too few to be a body"
    V = np.asarray(V, dtype=np.float64)
    a = np.unique(np.abs(V[np.unique(F)]))
    steps = roundings.step(form, a[a > np.spacing(np.float32(a[-1]))])
    step, reach = float(steps.min()), times * float(steps.max() / steps.min())       # (a print of digits steps coarser the larger the number)
    X = np.round(V / step).astype(np.int64).astype(object)
    A, u, w = X[F[:, 0]], X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]]
    n = np.stack([u[:, 1] * w[:, 2] - u[:, 2] * w[:, 1], u[:, 2] * w[:, 0] - u[:, 0] * w[:, 2], u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]], axis=1)
    if (n == 0).all(axis=1).any():
        return "triangles without an area"
    unit = n.astype(float)
    size = np.linalg.norm(unit, axis=1)
    unit /= size[:, None]
    # ---- the neighbours
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    owner, far = np.tile(np.arange(len(F)), 3), np.concatenate([F[:, 2], F[:, 0], F[:, 1]])
    forth, s = e[:, 0] < e[:, 1], np.sort(e, axis=1)
    key = s[:, 0] * (len(V) + 1) + s[:, 1]
    order = np.argsort(key, kind="stable")
    _, first, count = np.unique(key[order], return_index=True, return_counts=True)
    if (count % 2).any() or count.max() > TOUCHING:
        return "edges without two triangles"
    if (np.add.reduceat(np.where(forth[order], 1, -1), first) != 0).any():
        return "triangles turned against each other"
    i, j = order[first], order[first + 1]
    many = [(order[s + p], order[s + q]) for s, c in zip(first[count > 2].tolist(), count[count > 2].tolist()) for p in range(c) for q in range(p + 1, c)]
    if many:
        # (where bodies touch, each triangle beside each: the wrong pairs can only add to what might be a curve's)
        i, j = np.r_[i[count == 2], np.array(many)[:, 0]], np.r_[j[count == 2], np.array(many)[:, 1]]
    a, b = owner[i], owner[j]
    over_a = ((X[far[j]] - A[a]) * n[a]).sum(axis=1)          # (0: in one plane exactly)
    over_b = ((X[far[i]] - A[b]) * n[b]).sum(axis=1)
    cos = np.einsum("ij,ij->i", unit[a], unit[b])
    one = np.array(over_a == 0, dtype=bool) & (cos > 0)
    flat = connected_components(coo_matrix((np.ones(int(one.sum())), (a[one], b[one])), shape=(len(F), len(F))), directed=False)[1]
    other = flat[a] != flat[b]
    a, b, over_a, over_b, cos = a[other], b[other], over_a[other].astype(float), over_b[other].astype(float), cos[other]
    off = np.where(size[a] >= size[b], np.abs(over_a) / size[a], np.abs(over_b) / size[b])
    if ((off <= NEAR * reach) & (cos > math.cos(math.radians(NEARLY_FLAT)))).any():
        return "neighbours nearly flat to each other"
    # ---- the facets that could be a curve's
    m = np.abs(n)
    most = m.max(axis=1)[:, None]
    free, slanted = np.zeros((2, int(flat.max()) + 1), dtype=bool)
    free[flat[~np.array((m == 0) | (m == most), dtype=bool).all(axis=1)]] = True
    slanted[flat[np.array(m != 0, dtype=bool).sum(axis=1) > 1]] = True
    g = cos > math.cos(math.radians(GENTLE))
    pairs = np.unique(np.c_[np.r_[flat[a[g]], flat[b[g]]], np.r_[flat[b[g]], flat[a[g]]]], axis=0)       # (a facet, a neighbour it is bent gently to)
    k, at, times = np.unique(pairs[:, 0], return_inverse=True, return_counts=True)
    beside = np.zeros(len(k), dtype=bool)
    np.logical_or.at(beside, at.ravel(), free[pairs[:, 1]])
    curved = int(((times >= 2) & (free[k] | beside)).sum())
    if curved:
        return f"{curved} facets that could be a curve's"
    said = _nearly_parallel(n)
    return said if said is not None else _one_plane(X[F].astype(np.float64), flat, slanted, unit, size, reach)


def _nearly_parallel(n):
    """Whether two of these normals (whole numbers of any length), or one and a coordinate axis, are within what regular.regularise makes one direction, but aren't it, in words, or None."""
    from scipy.spatial import cKDTree

    from . import regular
    seen = {}
    for a, b, c in n.tolist():
        g = math.gcd(math.gcd(a, b), c)
        g = -g if (a, b, c) < (0, 0, 0) else g
        seen[a // g, b // g, c // g] = None
    u = np.array([[float(x) for x in d] for d in seen])
    u /= np.linalg.norm(u, axis=1)[:, None]
    if ((np.abs(u) < math.sin(math.radians(regular.AXIS_DEG))) & (u != 0)).any():
        return "a flat that misses standing along an axis by a hair"
    near = 2.0 * math.sin(math.radians(regular.SAME_DEG) / 2.0)
    if len(cKDTree(np.concatenate([u, -u])).query_pairs(near)):
        return "two flats that miss being parallel by a hair"
    return None


def _one_plane(T, flat, slanted, unit, size, reach):
    """Which two of these flats could be one plane that a rounding took apart, in words, or None: nearly parallel, and the one's corners nearly in the other's plane, both
    as far as rounding their own corners allows, but not exactly. Flats square to an axis keep one value and stay in one plane, so at least one of the two is slanted; a wall
    turned by exactly 45 degrees and cut in two comes out as two that are parallel to the last digit and a step apart. What passes is asked once more, by one plane laid
    through all corners of both. T: the triangles in steps; flat: the flat of each; slanted: which flats aren't square to an axis; unit, size: the triangles' normals."""
    k = np.flatnonzero(slanted)
    if len(k) > SLANTED_MOST:
        return f"{len(k)} slanted flats: too many to ask"
    order = np.lexsort((-size, flat))
    first = np.flatnonzero(np.r_[True, np.diff(flat[order]) != 0])
    big = order[first]            # (each flat's largest triangle, by the flat's number)
    edge = T[big] - np.roll(T[big], 1, axis=1)
    long = np.linalg.norm(edge, axis=2)
    width = size[big] / long.max(axis=1)
    P = T[order]
    ends = np.r_[first, len(order)]
    for f in k.tolist():
        n, at = unit[big[f]], T[big[f]].mean(axis=0)
        u = edge[f][np.argmax(long[f])]
        u = u / np.linalg.norm(u)
        Q = P - at
        along, across, over = np.abs(Q @ u), np.abs(Q @ np.cross(n, u)), np.abs(Q @ n)
        own = slice(ends[f], ends[f + 1])
        # (what the plane may be wrong by at a place: as far as rounding can tilt it over its own length and width, carried there)
        slack = HAIR * reach * (1 + along / along[own].max() + across / across[own].max())
        within = np.logical_and.reduceat((over <= slack).all(axis=1), first)
        exact = np.logical_and.reduceat((over <= 1e-6 * slack).all(axis=1), first)
        bend = np.arctan2(np.linalg.norm(np.cross(unit[big], n), axis=1), unit[big] @ n)
        same = within & ~exact & (bend <= HAIR * reach * (1 / width[f] + 1 / width))
        for g in np.flatnonzero(same).tolist():
            C = np.concatenate([P[own], P[ends[g]:ends[g + 1]]]).reshape(-1, 3)
            C = C - C.mean(axis=0)
            m = np.linalg.svd(C, full_matrices=False)[2][2]
            if np.abs(C @ m).max() <= ROUNDED * reach and (n @ m) * (unit[big[g]] @ m) > 0:
                return "two flats that miss being one plane by a hair"
    return None
