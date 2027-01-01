# identify/creases.py: new 2026-12-14
# . Report-only: it fills the "corners" field's ruled_out; nothing in the engine routes on it.
"""Were a body's crease corners moved? The curved-crease reading.

An exporter puts the corners of a curved sharp edge (a crease) on the designer's edge curve; a remesher that moves or adds
crease corners (Instant Meshes, midpoint subdivision on the chords, smoothing that drags corners off) leaves them off it.
For each corner inside a crease chain (it and two more corners either side along sharp edges), the four neighbours give
the curve: a circle through them, used when they lie on one within ON_R roundings and NOT on a line within ON_R (a straight
crease proves nothing: a remesher placing new corners on the source's chords leaves them exactly on a straight edge's line).
The corner is "off" when it misses that circle by more than ON_R roundings. When the off share's 95% Wilson interval lies
wholly below LOW over at least MIN_N such corners, "moved" is ruled out: the curved crease corners are the source's.
A decimation keeps the source's corners, so it is not ruled in or out by this: the arc rule (segment counts) is what a
decimation breaks, and it is read apart.

Measured on the library's 3,192 files of certain origin and 212 made remeshes (v10, 12-14):
 - primaries' crease corners on circle chains are off in 0.4-1.1% at every coarseness down to 8 corners per turn (7.6%
   below it, 555 corners); off-curve corners of primaries lie on chains no line or circle carries (junctions,
   intersection curves, splines: 60-100% off), which are not counted;
 - ruled out on 1,961 of 3,129 primaries (722 of the 1,394 the origin reading leaves undecided); wrongly on 5 of 63
   remeshes (50% decimations of one cone, which keep the source's corners) and on 2 of 176 made remeshes (5 passes of
   Taubin smoothing on one part: a smoothed circle stays a circle);
 - the crease angle is flat across 20-45 degrees and the collinear line across 2-4 r (8 r begins to lean); the off
   line is the reader's own ON_R (2 r and 8 r move the primaries ruled out by 2%); MIN_N is the origin reading's
   interval floor (50 changes nothing, 100 costs 4%)."""
import math

import numpy as np

from . import origin as O

CREASE_DEG = O.CREASE_DEG   # deg: an edge bending more than this is sharp (flat across 20-45 on the library)
ON_R = O.ON_R               # roundings: the four neighbours' line and circle tolerance, and the corner's off line
MIN_N = O.MIN_N             # circle-chain corners needed (the origin reading's interval floor)
LOW = 0.05                  # off share the interval must lie below (primaries' circle chains: 0.4-1.1% off)
MAXN = O.MAXN               # corners tried per body (random, fixed seed)


def _circle(Q):
    """The circle through four points by least squares in their plane: (distance function, the points' own worst miss)."""
    c0 = Q.mean(0)
    U = Q - c0
    vec = np.linalg.eigh(U.T @ U)[1]
    nrm, e2, e1 = vec[:, 0], vec[:, 1], vec[:, 2]
    x, y = U @ e1, U @ e2
    sol = np.linalg.lstsq(np.c_[2 * x, 2 * y, np.ones(len(x))], x * x + y * y, rcond=None)[0]
    cx, cy = sol[0], sol[1]
    R = math.sqrt(max(sol[2] + cx * cx + cy * cy, 0.0))

    def dist(p):
        v = p - c0
        return math.hypot(math.hypot(float(v @ e1) - cx, float(v @ e2) - cy) - R, float(v @ nrm))
    return dist, max(dist(q) for q in Q)


def _spread(Q):
    """The four points' worst distance off their own line."""
    U = Q - Q.mean(0)
    d = np.linalg.eigh(U.T @ U)[1][:, 2]
    return float(np.max(np.linalg.norm(U - np.outer(U @ d, d), axis=1)))


def read_mesh(V, F):
    """The curved-crease reading of one body: {n, off, ci95, lines, moved_ruled_out, format}. n: corners on circle chains
    measured; off: those over ON_R; lines: corners on straight chains (not counted)."""
    import trimesh
    V = np.asarray(V, float)
    F = np.asarray(F)
    out = {"n": 0, "off": 0, "ci95": (0.0, 1.0), "lines": 0, "moved_ruled_out": False, "format": None}
    if len(F):
        e = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        F = F[np.linalg.norm(e, axis=1) > 0]        # faces of no area have no normal
    if len(F) < 4:
        return out
    r, out["format"] = O.rounding(V)
    tm = trimesh.Trimesh(V, F, process=False)
    se = tm.face_adjacency_edges[np.degrees(tm.face_adjacency_angles) > CREASE_DEG]
    if not len(se):
        return out
    se = np.unique(np.sort(se, axis=1), axis=0)        # one sharp edge once, though faces repeat it
    nb = {}
    for a, b in se:
        nb.setdefault(int(a), []).append(int(b))
        nb.setdefault(int(b), []).append(int(a))
    two = np.array(sorted(v for v, ns in nb.items() if len(ns) == 2), dtype=np.int64)
    inner = set(two.tolist())
    n = off = lines = 0
    for v in np.random.default_rng(0).permutation(two):
        if n + lines >= MAXN:
            break
        v = int(v)
        a, b = nb[v]
        side = []
        for first in (a, b):
            if first not in inner:
                break
            nxt = [x for x in nb[first] if x != v]
            if len(nxt) != 1 or nxt[0] in (v, a, b):    # (a loop of three, or an edge given twice)
                break
            side.append((first, nxt[0]))
        if len(side) < 2:
            continue
        Q = V[[side[0][1], side[0][0], side[1][0], side[1][1]]]
        rv = r[v]
        if _spread(Q) <= ON_R * rv:
            lines += 1
            continue
        dist, own = _circle(Q)
        if own > ON_R * rv:
            continue                                     # no circle carries the chain here
        n += 1
        off += dist(V[v]) > ON_R * rv
    out.update(n=n, off=off, lines=lines, ci95=O.wilson(off, n))
    out["moved_ruled_out"] = bool(n >= MIN_N and out["ci95"][1] < LOW)
    return out
