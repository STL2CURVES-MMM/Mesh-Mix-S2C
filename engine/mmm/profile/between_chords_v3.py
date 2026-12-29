# Engine copy (2026-12-23 23:57) of
# between_chords_v3.py, sha256 8786f1b205b70814520aea4a542e10f9996a16c3c0c09e45bbc289d570268da4.
# Every line below this header is that file, unchanged (it imports nothing of the engine).
# (its comments are shortened in this repository, so the sum no longer fits the text)
# (end of the engine copy's header)
"""not engine work (2026-12-23, version 3 = version 2 with fewer distance evaluations and the same output to the
bit).

Why: on the turned reading's faces (~10,000 triangles a face) version 2 took 15 to 38 s a face.
Measured on ring_cut's first face: 83% of it is the distances themselves, every curve sample picked between an
edge's two feet against every one of the edge's 16 path segments (6,677 edges, 400,000 curve samples, a median of 2,945 samples
picked per edge: 5.4e8 sample-segment distances); 16% is the masks over the whole curve's parameters; the Python loop is
negligible. A first try that only moved the work into arrays gave the same output and took
twice as long (22 faces: 569 s against 292 s), so the work itself is what this version cuts.

What changed, and only this, per edge:
  - the curve samples between the two feet are found by binary search on the curve's parameters (ts ascending, as ProfileCurve
    keeps them; checked once per call, and a curve whose ts are not ascending is read by version 2's own code) and taken as
    slices, not by a mask over the whole curve;
  - the gap is the most, over those samples, of the least distance to the path's segments (version 2's definition). Each sample's
    distance to three segments (the one its projection on the edge's chord falls in, and its two neighbours) is an upper bound on
    its least distance, computed with the same arithmetic, so the least distance can never exceed it. The sample with the largest
    bound is measured against all 16 segments first; then only samples whose bound reaches that exact value are measured against
    all 16. The sample that holds the true most always passes (its bound is at least its least distance, which is at least any
    measured value), and every value taken is the same computation version 2 makes, so the gap is version 2's to the bit.
  - each edge's bow, length and length in the profile are computed for all edges at once.
The arithmetic is version 2's _seg_dist written out per coordinate (x0*y0 + x1*y1, which is what numpy's 2-vector products and
norms compute here: checked bit for bit). Everything else (the cells, the pairs, the ranks,
which edges are read, the output's fields) is version 2's code unchanged.

Method (version 2's, unchanged). The face's corners are carried into profile coordinates by the motion (mot.to_profile) and grouped
into cells one lim wide, as the fitter groups them. Every mesh edge of the face that joins two different cells is a chord of the
mesh's own section. Each such edge is sampled along its 3D length (EDGE_SAMPLES points) and those points are carried into profile
coordinates too: for an extrusion that is the straight segment between its ends, for a revolution or a helix it bows inward as the
true chord does, so the gap read here is the 3D gap between the face and the mesh, seen in the profile plane. Per edge: the curve's
samples between the feet of its two ends (the shorter way round on a closed curve), and the farthest of them from the edge's
carried path. Edges that join the same two cells with the same bow (to a quarter of lim) are read once.

Also reported: whether the curve visits the cells in the mesh's order (the share of joined cell pairs that are neighbours along the
curve, and the farthest rank gap) and the worst edge's place in 3D, so the spot can be looked at.

This reports distances only. Whether a distance is too far needs each chord's sag allowance under the file's mesher (its
deflection), which this version does not estimate.

Use (in a script that already imported stl2curves before numpy):
    import between
    _chords_v3 as BC
    got = BC.read(mot, surf.curve, V, F, tris, lim, floor=floor)
mot: the face's Motion (to_profile); curve: its ProfileCurve (nearest, S, ts, closed); V, F: the mesh; tris: the face's triangle
indices; lim: the fitter's cell width (the limit the fit was held to); floor: the file's floor, or None for file units.
Returns a dict: cells, pairs, edges_read, consecutive_along_curve, farthest_rank_gap, worst, median, p95, over_lim (share of the
edges read whose gap passes lim), worst_edge (two vertex indices and the 3D midpoint), unit ("floors" or "file units"); with
keep=True also the per-edge arrays gap, length (3D), plen (between its ends in the profile) and bow (the carried path's farthest point from its straight chord).
STATS (a module dict) counts, over the calls, the samples picked and those measured against all segments (the work saved)."""
import numpy as np

EDGE_SAMPLES = 17     # points along each mesh edge carried into profile coordinates (the bow of a revolved chord is read on them)
BOW_CLASS = 0.25      # of lim: edges joining the same two cells whose bows differ by less than this are read once
STATS = {"picked": 0, "measured_full": 0}


def _seg_dist(P, A, B):
    """distance of each point of P (n, 2) to the segment A-B: version 2's _seg_dist written out per coordinate (A, B one segment
    or one per row)"""
    ABx, ABy = B[..., 0] - A[..., 0], B[..., 1] - A[..., 1]
    L2 = np.maximum(ABx * ABx + ABy * ABy, 1e-300)
    Dx, Dy = P[:, 0] - A[..., 0], P[:, 1] - A[..., 1]
    u = np.clip((Dx * ABx + Dy * ABy) / L2, 0.0, 1.0)
    Rx = P[:, 0] - (A[..., 0] + u * ABx)
    Ry = P[:, 1] - (A[..., 1] + u * ABy)
    return np.sqrt(Rx * Rx + Ry * Ry)


def _poly_dist(P, Y):
    """distance of each point of P (n, 2) to the polyline Y (k, 2), segment by segment in order (version 2's)"""
    d = np.full(len(P), np.inf)
    for i in range(len(Y) - 1):
        d = np.minimum(d, _seg_dist(P, Y[i], Y[i + 1]))
    return d


def _bows(Pp):
    """each edge's carried path's farthest point from its own straight chord, for every edge at once"""
    m, k, _ = Pp.shape
    A = np.repeat(Pp[:, 0], k, axis=0)
    B = np.repeat(Pp[:, -1], k, axis=0)
    return _seg_dist(Pp.reshape(-1, 2), A, B).reshape(m, k).max(axis=1)


def _most(P, Y):
    """version 2's _poly_dist(P, Y).max(), with fewer evaluations (see the module note)"""
    n, k = len(P), len(Y) - 1
    STATS["picked"] += n
    if n <= 4 * k:                                   # (few samples: measure them all)
        STATS["measured_full"] += n
        return float(_poly_dist(P, Y).max())
    A0, B0 = Y[0], Y[-1]
    cx, cy = B0[0] - A0[0], B0[1] - A0[1]
    c2 = max(cx * cx + cy * cy, 1e-300)
    tau = np.clip(((P[:, 0] - A0[0]) * cx + (P[:, 1] - A0[1]) * cy) / c2, 0.0, 1.0)
    g = np.minimum((tau * k).astype(np.int64), k - 1)
    up = np.full(n, np.inf)
    for off in (-1, 0, 1):
        s = np.clip(g + off, 0, k - 1)
        up = np.minimum(up, _seg_dist(P, Y[s], Y[s + 1]))
    j = int(np.argmax(up))
    M = float(_poly_dist(P[j:j + 1], Y)[0])
    keep = np.nonzero(up >= M)[0]
    STATS["measured_full"] += len(keep) + 1
    return max(M, float(_poly_dist(P[keep], Y).max()))


def read(mot, curve, V, F, tris, lim, floor=None, keep=False):
    V = np.asarray(V, float)
    F = np.asarray(F)
    T = F[np.asarray(tris)]
    vs = np.unique(T)
    loc = np.full(len(V), -1)
    loc[vs] = np.arange(len(vs))
    Q, _ = mot.to_profile(V[vs])
    cell = np.floor(Q / lim).astype(np.int64)
    _, lab = np.unique(cell, axis=0, return_inverse=True)
    lab = lab.ravel()
    cnt = np.bincount(lab)
    R = np.zeros((len(cnt), 2)); np.add.at(R, lab, Q); R /= cnt[:, None]
    _, sR = curve.nearest(R)
    rank = np.empty(len(R), int)
    rank[np.argsort(sR, kind="stable")] = np.arange(len(R))
    unit = floor if floor else 1.0
    out = {"cells": int(len(R)), "unit": "floors" if floor else "file units"}

    E = np.unique(np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1), axis=0)
    ca, cb = lab[loc[E[:, 0]]], lab[loc[E[:, 1]]]
    keep_e = ca != cb
    E, ca, cb = E[keep_e], ca[keep_e], cb[keep_e]
    if not len(E):
        out.update({"pairs": 0, "edges_read": 0})
        return out
    pairs = np.unique(np.sort(np.c_[ca, cb], axis=1), axis=0)
    gap_rank = np.abs(rank[pairs[:, 0]] - rank[pairs[:, 1]])
    out["pairs"] = int(len(pairs))
    out["consecutive_along_curve"] = float((gap_rank == 1).mean())
    out["farthest_rank_gap"] = int(gap_rank.max())

    # each edge carried into the profile, and its bow off its own straight chord there
    t = np.linspace(0.0, 1.0, EDGE_SAMPLES)
    A3, B3 = V[E[:, 0]], V[E[:, 1]]
    P3 = A3[:, None, :] + t[None, :, None] * (B3 - A3)[:, None, :]
    Pp, _ = mot.to_profile(P3.reshape(-1, 3))
    Pp = Pp.reshape(len(E), EDGE_SAMPLES, 2)
    bow = _bows(Pp)
    key = np.c_[np.minimum(ca, cb), np.maximum(ca, cb), np.floor(bow / (BOW_CLASS * lim)).astype(np.int64)]
    _, first = np.unique(key, axis=0, return_index=True)
    first = np.sort(first)

    S, ts = np.asarray(curve.S), np.asarray(curve.ts)
    closed = bool(getattr(curve, "closed", False))
    _, sA = curve.nearest(Pp[first, 0])
    _, sB = curve.nearest(Pp[first, -1])
    ascending = len(ts) < 2 or bool(np.all(ts[1:] >= ts[:-1]))
    gaps = np.zeros(len(first))
    for n, i in enumerate(first):
        lo, hi = sorted((float(sA[n]), float(sB[n])))
        wrap = closed and hi - lo > 0.5
        if ascending:
            if wrap:                                   # (ts <= lo) | (ts >= hi): the shorter way round
                a, b = int(np.searchsorted(ts, lo, side="right")), int(np.searchsorted(ts, hi, side="left"))
                Sp = np.concatenate([S[:a], S[b:]]) if a or b < len(ts) else S[:0]
            else:                                      # (ts >= lo) & (ts <= hi)
                a, b = int(np.searchsorted(ts, lo, side="left")), int(np.searchsorted(ts, hi, side="right"))
                Sp = S[a:max(a, b)]
        else:                                          # (version 2's masks)
            pick = ((ts <= lo) | (ts >= hi)) if wrap else ((ts >= lo) & (ts <= hi))
            Sp = S[pick]
        gaps[n] = _most(Sp, Pp[i]) if len(Sp) else 0.0
    d3 = B3[first] - A3[first]
    lens = np.sqrt(d3[:, 0] * d3[:, 0] + d3[:, 1] * d3[:, 1] + d3[:, 2] * d3[:, 2])
    dp = Pp[first, -1] - Pp[first, 0]
    plens = np.sqrt(dp[:, 0] * dp[:, 0] + dp[:, 1] * dp[:, 1])
    bows = bow[first]
    w = int(np.argmax(gaps))
    ew = E[first[w]]
    out.update({"edges_read": int(len(first)),
                "worst": float(gaps.max() / unit), "median": float(np.median(gaps) / unit),
                "p95": float(np.percentile(gaps, 95) / unit), "over_lim": float((gaps > lim).mean()),
                "worst_edge": {"vertices": [int(ew[0]), int(ew[1])], "mid": [float(c) for c in (V[ew[0]] + V[ew[1]]) / 2],
                               "length": float(lens[w]), "bow": float(bows[w] / unit)}})
    if keep:
        out.update({"gap": gaps / unit, "length": lens, "plen": plens, "bow": bows / unit})
    return out
