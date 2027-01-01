# Engine copy (2026-12-23 22:14) of
# xwall.py, sha256 f96770bf114057546944c18bb6b42e4f65dbea050db2df71b0b56d04b881a7a5.
# Below this header that file with three import lines changed (lines 99, 260, 544: `from. import prism` made `from mms2c import prism`); replace with an import once xwall reaches the base.
# (its comments are shortened in this repository, so the sum no longer fits the text)
# (end of the engine copy's header)
# 2026-12-20/21: the extruded-wall reading, steps 1 and 2 (log only: DESIGN_XWALL_READ, and DESIGN_XWALL_PIECES with it; both off by default). New module.
# Modified 2026-12-23 (DESIGN_XWALL_LC, off by default): section_pieces (the one reader of a wall's section), Flat (the locked plane's model, with the surface contract), the chord rule read (read_rule, allowance) and lc_pieces, which keeps a piece only where every corner it takes is within J and every circle chord sags within the read rule.
"""Extruded walls read from their rows (step 1 of the extruded-wall reading: log only, DESIGN_XWALL_READ, off by default).

A clean CAD exporter draws an extruded wall of any outline as straight rows along the extrusion's direction d: every corner of
the wall stands on a line parallel to d through a point of the outline, and every triangle seen along d collapses to a
segment of the outline. This module reads such walls per wall, not per part (prism.py wants the whole part to be one prism,
walls running cap to cap; most parts have walls of several heights that end on other walls, fillets and chamfers).

The test is the file's own limit, no picked number:
- a triangle is a wall triangle along d when, seen along d, it lies within the limit of a straight segment (its least
  height in the plane square to d is within the limit);
- an edge is upright when, seen along d, its two ends lie within the limit of each other;
- a column is a set of wall triangles joined across edges that are not upright (a strip of the wall between two of its
  vertical edges, however many rows the exporter put in it);
- columns joined across an upright edge are one wall when both end rows agree within the limit (the same bottom and the
  same top): a wall of another height that meets it there is another wall.
Each wall is reported with its triangles, area, corners, rows (distinct heights along d, within the limit) and end rows.
Nothing is built: the next steps (the outline pieces, the free profile held to the limit, its save form, the test that
takes area from a locked simple surface) read these walls.

The direction is the part's main one (prism.direction, its own candidates and ranking): step 1 measures how much of the
part's area walls along it hold, before any other direction is looked for."""
import os

import numpy as np

ON = os.environ.get("DESIGN_XWALL_READ", "0") == "1"
NORMAL_DEG = 1.0      # degrees: how far a facet normal (and a direction averaged from them) can be off: "facet
                      # normals are good only to about 1 degree"; only the first pick of edges to refine d from (refine_direction)


def _components(n, a, b):
    """Connected components of n nodes joined by the pairs (a[k], b[k])."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    g = coo_matrix((np.ones(len(a)), (a, b)), shape=(n, n))
    return connected_components(g, directed=False)[1]


def _shared_edges(F, nv):
    """Each edge shared by two triangles: its two corners and the two triangles."""
    E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    E.sort(1)
    own = np.tile(np.arange(len(F)), 3)
    key = E[:, 0].astype(np.int64) * (nv + 1) + E[:, 1]
    o = np.argsort(key, kind="stable")
    ks = key[o]
    same = np.nonzero(ks[1:] == ks[:-1])[0]
    return E[o][same], own[o][same], own[o][same + 1]


def _rows(h, lim):
    """The number of distinct heights in h, heights within lim of the previous one counted as one row."""
    if not len(h):
        return 0
    hs = np.sort(h)
    return 1 + int((np.diff(hs) > lim).sum())


def refine_direction(V, F, d, lim, rounds=8):
    """d taken from the corners, not the normals: facet normals are good only to about a degree (NORMAL_DEG), and a direction
    that far off stands a 36 mm wall's top row 0.6 mm from its bottom one, past any file's limit (test part 3: prism.direction's
    cap average was 8e-6 off, 3e-4 over the wall's height, ten times its limit). The long edges that run along d state it:
    first those within NORMAL_DEG of d, then those whose two ends, seen along the refined d, lie within the limit of each other;
    d is their length-weighted mean direction (each turned to point along d), until the set no longer changes."""
    E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    E = np.unique(np.sort(E, 1), axis=0)
    v = V[E[:, 1]] - V[E[:, 0]]
    L = np.linalg.norm(v, axis=1)
    ok = L > 0
    v, L = v[ok], L[ok]
    u = v / L[:, None]
    d = np.asarray(d, float) / np.linalg.norm(d)
    # (the edges already within the limit along d first: on torque d was exactly the part's axis, 544 edges held it, and the
    # mean of every edge within NORMAL_DEG, long leaning ones among them, turned d 0.04 degrees away until none held. The
    # wider pick only when none hold: test part 3's short upright edges hold its slightly-off d and refine it for the tall ones)
    off0 = np.linalg.norm(v - np.outer(v @ d, d), axis=1)
    pick = (off0 <= lim) & (np.abs(v @ d) > lim)
    if not pick.any():
        pick = np.abs(u @ d) >= np.cos(np.radians(NORMAL_DEG))
    for _ in range(rounds):
        if not pick.any():
            break
        s = np.sign(u[pick] @ d)
        m = (v[pick] * s[:, None]).sum(0)
        d = m / np.linalg.norm(m)
        off = np.linalg.norm(v - np.outer(v @ d, d), axis=1)
        new = (off <= lim) & (np.abs(v @ d) > lim)
        if np.array_equal(new, pick):
            break
        pick = new
    return d, int(pick.sum())


def read(V, F, lim, d=None):
    """The walls along d (the part's main direction when None) on the mesh (V, F), read to the file's limit lim.
    Returns (d, walls, summary): walls a list of dicts, largest first; summary the totals and shares of the part's area."""
    from mms2c import prism
    V = np.asarray(V, float)
    F = np.asarray(F, np.int64)
    N, A = prism._normals(V, F)
    use = A > 1e-14
    if d is None:
        d = prism.direction(N, A, use)
    d, d_edges = refine_direction(V, F, d, lim)
    x, y = prism.basis(d)
    P2 = np.c_[V @ x, V @ y]
    hv = V @ d
    # a triangle seen along d: its least height in the plane square to d (twice its 2D area over its longest 2D side)
    T2 = P2[F]
    e0, e1, e2 = T2[:, 1] - T2[:, 0], T2[:, 2] - T2[:, 1], T2[:, 0] - T2[:, 2]
    area2 = np.abs(e0[:, 0] * (-e2[:, 1]) - e0[:, 1] * (-e2[:, 0]))
    longest = np.maximum(np.maximum(np.linalg.norm(e0, axis=1), np.linalg.norm(e1, axis=1)), np.linalg.norm(e2, axis=1))
    height2 = np.where(longest > 0, area2 / np.maximum(longest, 1e-300), 0.0)
    span = np.ptp(hv[F], axis=1)
    wall = use & (height2 <= lim) & (span > lim)
    # columns: wall triangles joined across edges that are not upright
    E, ta, tb = _shared_edges(F, len(V))
    upright = np.linalg.norm(P2[E[:, 0]] - P2[E[:, 1]], axis=1) <= lim
    both = wall[ta] & wall[tb]
    j = both & ~upright
    col = _components(len(F), ta[j], tb[j])
    wt = np.nonzero(wall)[0]
    cols = np.unique(col[wt])
    lo = np.full(len(F), np.inf)
    hi = np.full(len(F), -np.inf)
    cmin = {c: np.inf for c in cols.tolist()}
    cmax = {c: -np.inf for c in cols.tolist()}
    tmin, tmax = hv[F[wt]].min(1), hv[F[wt]].max(1)
    for t, c, a_, b_ in zip(wt.tolist(), col[wt].tolist(), tmin.tolist(), tmax.tolist()):
        if a_ < cmin[c]:
            cmin[c] = a_
        if b_ > cmax[c]:
            cmax[c] = b_
    for t, c in zip(wt.tolist(), col[wt].tolist()):
        lo[t], hi[t] = cmin[c], cmax[c]
    # walls: columns joined across upright edges whose two columns share both end rows
    k = both & upright
    k[k] = (np.abs(lo[ta[k]] - lo[tb[k]]) <= lim) & (np.abs(hi[ta[k]] - hi[tb[k]]) <= lim)
    jj = j | k
    lab = _components(len(F), ta[jj], tb[jj])
    # the end rows' disagreement across upright edges that part two walls, in limits (how far apart the exporter put the
    # same designed edge's corners, column to column)
    pa_ = both & upright & (lab[ta] != lab[tb])
    gap = np.maximum(np.abs(lo[ta[pa_]] - lo[tb[pa_]]), np.abs(hi[ta[pa_]] - hi[tb[pa_]])) / lim if pa_.any() else np.zeros(0)
    tot = float(A[use].sum())
    walls = []
    for w in np.unique(lab[wt]).tolist():
        t = wt[lab[wt] == w]
        vs = np.unique(F[t])
        walls.append({"tris": t, "column_of": col[t], "triangles": int(len(t)), "area": float(A[t].sum()), "corners": int(len(vs)), "rows": _rows(hv[vs], lim),
                      "columns": int(len(np.unique(col[t]))), "bottom": float(lo[t].min()), "top": float(hi[t].max()),
                      "height": float(hi[t].max() - lo[t].min())})
    walls.sort(key=lambda w: -w["area"])
    warea = float(A[wall].sum())
    # the triangles just past the wall test, by how far (their least height seen along d, in limits): an exporter whose corners
    # wander off their upright line shows here
    near_ = use & (span > lim) & ~wall
    hl_ = height2[near_] / lim
    an_ = A[near_]
    just_past = {f"{a}-{b}": round(float(an_[(hl_ > a) & (hl_ <= b)].sum()) / max(float(A[use].sum()), 1e-300), 4)
                 for a, b in ((1, 2), (2, 10), (10, 100))}
    summary = {"just_past_area_share_by_limits": just_past, "direction": [float(v) for v in d], "direction_edges": d_edges, "limit": float(lim), "walls": len(walls), "wall_triangles": int(wall.sum()),
               "wall_area_share": round(warea / max(tot, 1e-300), 4), "columns": int(len(cols)),
               "walls_of_one_column": sum(1 for w in walls if w["columns"] == 1),
               "upright_edges_inside_walls": int((both & upright & (lab[ta] == lab[tb])).sum()),
               "upright_edges_between_walls": int((both & upright & (lab[ta] != lab[tb])).sum()),
               "end_row_gap_between_walls_in_limits": {"median": round(float(np.median(gap)), 2) if len(gap) else None,
                                                       "within_10": round(float((gap <= 10).mean()), 4) if len(gap) else None,
                                                       "within_100": round(float((gap <= 100).mean()), 4) if len(gap) else None}}
    return d, walls, summary


def _feet(P2, lim):
    """Corners seen along d within the limit of each other are one foot (taken in a fixed order): the foot of each corner,
    and each foot's position (its corners' mean)."""
    from scipy.spatial import cKDTree
    order = np.lexsort((P2[:, 1], P2[:, 0]))
    foot = -np.ones(len(P2), np.int64)
    tree = cKDTree(P2)
    pos = []
    for i in order.tolist():
        if foot[i] >= 0:
            continue
        near = [j for j in tree.query_ball_point(P2[i], lim) if foot[j] < 0]
        foot[near] = len(pos)
        pos.append(P2[near].mean(0))
    return foot, np.asarray(pos)


def _order(Fw, foot):
    """The feet in the order the wall's triangles join them (an edge between two feet of one triangle): (sequence, closed),
    or (None, False) when the feet branch (not one outline)."""
    adj = {}
    for t in Fw:
        fs = sorted({int(foot[v]) for v in t})
        for a in fs:
            adj.setdefault(a, set()).update(b for b in fs if b != a)
    if not adj or any(len(v) > 2 for v in adj.values()):
        return None, False
    ends = sorted(k for k, v in adj.items() if len(v) == 1)
    start = ends[0] if ends else min(adj)
    seq, seen = [start], {start}
    while True:
        nxt = sorted(n for n in adj[seq[-1]] if n not in seen)
        if not nxt:
            break
        seq.append(nxt[0])
        seen.add(nxt[0])
    if len(seq) != len(adj):
        return None, False
    return seq, not ends


def _line_dev(Q):
    if len(Q) < 3:
        return 0.0
    c = Q.mean(0)
    _, _, vt = np.linalg.svd(Q - c)
    return float(np.abs((Q - c) @ vt[1]).max())


def _circle_dev(Q):
    # (three points always lie on a circle: only a fourth foot tests one, so a circle piece has four feet or more)
    if len(Q) < 4:
        return np.inf
    A = np.c_[2 * Q, np.ones(len(Q))]
    sol = np.linalg.lstsq(A, (Q ** 2).sum(1), rcond=None)[0]
    c = sol[:2]
    r = np.sqrt(max(sol[2] + c @ c, 0.0))
    return float(np.abs(np.linalg.norm(Q - c, axis=1) - r).max())


def split(Q, lim):
    """(step 2, DESIGN_XWALL_PIECES) An outline's feet in order, split with no picked turn or chord ratio: from the start, a
    run grows while a line, or a circle of four feet or more, holds every foot of it within the limit (least squares); where
    neither holds the run ends at its last foot, which starts the next. A run of two feet is one chord. Returns pieces
    (first foot, last foot, kind), kind "line" or "circle"."""
    pieces, i = [], 0
    while i < len(Q) - 1:
        j = i + 1
        while j + 1 < len(Q):
            R = Q[i:j + 2]
            if _line_dev(R) <= lim or _circle_dev(R) <= lim:
                j += 1
            elif len(R) == 3 and j + 2 < len(Q) and _circle_dev(Q[i:j + 3]) <= lim:
                j += 1      # (a third foot can't test a circle yet; a fourth that holds it keeps the run)
            else:
                break
        pieces.append((i, j, "line" if _line_dev(Q[i:j + 1]) <= lim else "circle"))
        i = j
    return pieces


def pieces(V, F, walls, d, lim):
    """(step 2) Each wall's outline pieces: its corners seen along d made feet, ordered, split by split(). A run of single
    chords that no line or circle holds is free: left to step 3's profile, held to the same limit. Returns a list per wall
    (None where the feet branch) and the totals."""
    from mms2c import prism
    x, y = prism.basis(d)
    out, tot = [], {"walls": 0, "branching": 0, "lines": 0, "circles": 0, "chords_free": 0, "circle_feet": []}
    for w in walls:
        if w["columns"] < 2:
            out.append(None)
            continue
        tot["walls"] += 1
        Fw = F[w["tris"]]
        vs = np.unique(Fw)
        loc = -np.ones(len(V), np.int64)
        loc[vs] = np.arange(len(vs))
        foot, pos = _feet(np.c_[V[vs] @ x, V[vs] @ y], lim)
        seq, closed = _order(loc[Fw], foot)
        if seq is None or len(seq) < 2:
            tot["branching"] += 1
            out.append(None)
            continue
        Q = pos[seq + seq[:1]] if closed else pos[seq]
        pc = split(Q, lim)
        # (a single chord can be a designer's straight wall; two or more single chords in a row, none of which a longer line
        # or a circle holds, are a free run)
        one = [k for k, (a, b, kind) in enumerate(pc) if kind == "line" and b - a == 1]
        free = set()
        for k in one:
            if (k - 1 in one) or (k + 1 in one):
                free.add(k)
        for k, (a, b, kind) in enumerate(pc):
            if kind == "circle":
                tot["circles"] += 1
                tot["circle_feet"].append(b - a + 1)
            elif k in free:
                tot["chords_free"] += 1
            else:
                tot["lines"] += 1
        out.append({"feet": Q, "closed": closed, "pieces": pc, "free": sorted(free)})
    cf = np.asarray(tot.pop("circle_feet"))
    tot["circle_feet_median"] = float(np.median(cf)) if len(cf) else None
    return out, tot


PIECES = os.environ.get("DESIGN_XWALL_PIECES", "0") == "1"


def report(V, F, lim, out=print, top=8):
    """Step 1's log lines: the totals, then the largest walls; with PIECES, step 2's outline pieces."""
    d, walls, s = read(V, F, lim)
    out(f"XWALL read along {[round(v, 9) for v in s['direction']]} (from {s['direction_edges']} edges along it) to the file's limit {lim:.4g}: {s['walls']} wall(s) of"
        f" {s['columns']} column(s), {s['wall_triangles']} triangles, {s['wall_area_share']} of the part's area"
        f" (triangles just past the test, area share by their height seen along d in limits: {s['just_past_area_share_by_limits']});"
        f" {s['walls_of_one_column']} walls of one column; upright edges inside walls {s['upright_edges_inside_walls']},"
        f" between walls {s['upright_edges_between_walls']} (their end rows apart, in limits: {s['end_row_gap_between_walls_in_limits']})")
    for w in walls[:top]:
        out(f"XWALL wall: {w['triangles']} triangles, area {w['area']:.4g}, {w['corners']} corners in {w['rows']} rows,"
            f" {w['columns']} columns, from {w['bottom']:.6g} to {w['top']:.6g} (height {w['height']:.4g})")
    if PIECES:
        _, t = pieces(V, F, walls, d, lim)
        out(f"XWALL pieces (step 2, split by the limit alone): walls of 2+ columns {t['walls']}, branching {t['branching']};"
            f" lines {t['lines']}, circles {t['circles']} (median {t['circle_feet_median']} feet), chords in free runs {t['chords_free']}")
    return d, walls, s


# ---- The lines-and-circles walls (12-23; DESIGN_XWALL_LC, a routed instrument in carts.py, off by default)
#
# The one reader of a wall's section (section_pieces):
# the corners grouped into feet within the limit (_feet), the feet ordered along the mesh's own section by the shortest tree
# over the mesh's edges between them (a triangle across three feet adds a long edge that skips a foot, and the tree leaves it
# out), split at the tree's branches into runs, and each run split into lines and circles held to the limit (split). Runs of
# single chords no line or circle holds are free, and left to the free-piece fit. The older ordering here (_order) refused
# any wall whose feet branch; the sketch path's own sorter (mmm/cad.py _sketch_first) orders an outline by a fitted curve,
# which loops between unevenly spaced feet (step 0). Folding that sorter into this reader is still to be done.
#
# lc_pieces makes, of every line and circle piece, the designer's plane or cylinder: the plane through the line along d, the
# cylinder about the circle's centre along d. A piece takes only the wall's triangles whose corners are all its feet (a plane
# a designer drew keeps to the triangles on it), and is made only where every one of those corners is within J of it, read
# from the corners themselves, not the feet. Free pieces stay as they were.
#
# A circle piece must also be an arc a mesher could have made: corners alone can't say so (a box's four corners lie on one
# circle, and the known-answer plate's outer walls came back a cylinder of radius 141 before this check). The mesher's rule is
# read from the file's own even arcs (read_rule: a mesher divides an arc evenly; the deflection and angle pair that explains
# the most arcs' chord counts), and every chord of a circle piece must sag within that rule's allowance for its length plus J.
# A file with no even arc gives no rule, and its circle pieces are declined: the check can refuse a good fit, never pass a bad
# one. (Step 0b found OCC dividing circles at half the stated deflection and angle: the rule is always the one read.)


def order_runs(E, foot, pos):
    """The feet in order along the mesh's section: [(sequence of feet, closed)]. E: the mesh's edges between corners (pairs of
    corner indices); foot: each corner's foot; pos: each foot's position. A run ends where the shortest tree over the edges
    between feet branches or ends; one run through every foot whose two ends an edge joins is closed."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import minimum_spanning_tree
    nf = len(pos)
    E = np.asarray(E, np.int64).reshape(-1, 2)
    fa, fb = foot[E[:, 0]], foot[E[:, 1]]
    k = fa != fb
    pairs = np.unique(np.sort(np.c_[fa[k], fb[k]], axis=1), axis=0)
    if not len(pairs):
        return []
    w = np.linalg.norm(pos[pairs[:, 0]] - pos[pairs[:, 1]], axis=1) + 1e-300
    T = minimum_spanning_tree(coo_matrix((w, (pairs[:, 0], pairs[:, 1])), shape=(nf, nf)).tocsr()).tocoo()
    adj = {i: set() for i in range(nf)}
    for a, b in zip(T.row.tolist(), T.col.tolist()):
        adj[a].add(b)
        adj[b].add(a)
    joined = {(int(a), int(b)) for a, b in pairs}
    deg = {i: len(v) for i, v in adj.items()}
    stops = {i for i, n in deg.items() if n != 2}
    if not stops:
        return []
    runs, used = [], set()
    for s in sorted(stops):
        if deg[s] == 0:
            continue
        for nb in sorted(adj[s]):
            if (min(s, nb), max(s, nb)) in used:
                continue
            seq = [s, nb]
            used.add((min(s, nb), max(s, nb)))
            while seq[-1] not in stops:
                nxt = [x for x in adj[seq[-1]] if x != seq[-2]]
                if not nxt:
                    break
                used.add((min(seq[-1], nxt[0]), max(seq[-1], nxt[0])))
                seq.append(nxt[0])
            runs.append((seq, False))
    if len(runs) == 1:
        seq = runs[0][0]
        a, b = sorted((seq[0], seq[-1]))
        if len(seq) == nf and (a, b) in joined and len(seq) > 3:
            runs = [(seq, True)]
    return runs


def split_run(Q, lim, angle_hi=None):
    """One ordered run's pieces: [(first, last, kind)], kind "line", "circle" or "free". split()'s pieces, with two or more
    single chords in a row that no longer line or circle holds made one free piece; with the file's angle bound, a free piece
    is cut where it turns past that bound plus the feet's own uncertainty (2·lim over each chord's length)."""
    pc = split(Q, lim)
    one = [k for k, (a, b, kind) in enumerate(pc) if kind == "line" and b - a == 1]
    free = {k for k in one if (k - 1 in one) or (k + 1 in one)}
    out, k = [], 0
    while k < len(pc):
        a, b, kind = pc[k]
        if k not in free:
            out.append((a, b, kind))
            k += 1
            continue
        j = k
        while j + 1 < len(pc) and (j + 1) in free:
            j += 1
        fa, fb = pc[k][0], pc[j][1]
        cuts = [fa]
        if angle_hi is not None:
            for i in range(fa + 1, fb):
                u, v = Q[i] - Q[i - 1], Q[i + 1] - Q[i]
                lu, lv = float(np.linalg.norm(u)), float(np.linalg.norm(v))
                if lu <= 0 or lv <= 0:
                    continue
                turn = float(np.arccos(np.clip(u @ v / (lu * lv), -1.0, 1.0)))
                if turn > angle_hi + 2 * lim / lu + 2 * lim / lv:
                    cuts.append(i)
        cuts.append(fb)
        out += [(x, y, "free") for x, y in zip(cuts[:-1], cuts[1:])]
        k = j + 1
    return out


def section_pieces(Q, E, lim, angle_hi=None):
    """The one reader of a section (see above). Q: the corners' positions in the profile plane (n x 2); E: the mesh's edges
    between them (pairs of indices into Q); lim: the file's limit. Returns (pieces, foot, pos): pieces a list of
    (sequence of feet, kind, closed), kind "line", "circle" or "free", each sequence in order along the section (a closed run's
    last piece ends on its first foot); foot: each corner's foot; pos: each foot's position."""
    foot, pos = _feet(np.asarray(Q, float), lim)
    out = []
    for seq, closed in order_runs(E, foot, pos):
        s = seq + seq[:1] if closed else seq
        for a, b, kind in split_run(pos[s], lim, angle_hi):
            out.append((s[a:b + 1], kind, closed))
    return out, foot, pos


class Flat:
    """A plane as a surface model of the front end (features.Revolved's contract): signed(p) the signed distance, positive on
    the side n points to (fixed when made: out of the solid); normal(p) the unit normal there, n everywhere (the gradient of
    signed); kind "plane". Code that assumes an axis or a radius already guards with isinstance(m, Revolved) or Sphere."""

    kind = "plane"

    def __init__(self, origin, n):
        self.o = np.asarray(origin, float)
        n = np.asarray(n, float)
        self.n = n / np.linalg.norm(n)
        self.scale = 1.0

    def signed(self, p):
        return (np.asarray(p, float) - self.o) @ self.n

    def normal(self, p):
        p = np.asarray(p, float)
        return np.tile(self.n, p.shape[:-1] + (1,)) if p.ndim > 1 else self.n.copy()


def allowance(L, dhi, ahi):
    """Each chord's sag allowance under the read rule: the sag a chord of length L may hide, whichever of the deflection and the
    angle binds (an arc turning by a over a chord L sags L tan(a/4) / 2); an unread rule gives no bound of its own."""
    L = np.asarray(L, float)
    a = np.full(L.shape, np.inf)
    if dhi is not None:
        a = np.minimum(a, dhi)
    if ahi is not None:
        a = np.minimum(a, L * np.tan(ahi / 4.0) / 2.0)
    return a


def _arc(Q, c, r):
    """An ordered run of feet on the circle (c, r): its chords' lengths, the turn each spans, their sag, and the span."""
    L = np.linalg.norm(np.diff(Q, axis=0), axis=1)
    th = 2 * np.arcsin(np.clip(L / (2 * r), 0.0, 1.0)) if r > 0 else np.full(len(L), np.pi)
    sag = r * (1 - np.cos(th / 2))
    return {"chords": int(len(L)), "L": L, "L_spread": float(np.ptp(L)) if len(L) else 0.0, "span": float(th.sum()), "r": float(r),
            "sag": sag, "turn": th, "sag_med": float(np.median(sag)) if len(sag) else 0.0,
            "angle_med": float(np.median(th)) if len(th) else 0.0, "sag_max": float(sag.max()) if len(sag) else 0.0,
            "angle_max": float(th.max()) if len(th) else 0.0}


def read_rule(arcs, lim):
    """The mesher's (deflection, angle) from the file's circle arcs (step 0b's reader, known-answer
    tested on OCC plates at stated rules). Only arcs of three chords or more, equal within four limits (two feet's precision at
    each end), are read: a mesher divides an arc evenly. A rule predicts each arc's chord count, the larger of ceil(span / angle)
    and ceil(span / the turn whose sag is the deflection at its radius). The candidates are the ends of the interval each arc
    allows for either rule alone; the pair that explains the most arcs' counts is the reading, its upper bounds the next
    candidates above it. A rule no arc binds is unread (None). Returns {"even": count, "explained", "deflection_hi",
    "angle_hi"}, or {"even": 0} when no arc is even."""
    even = [c for c in arcs if c["chords"] >= 3 and c["L_spread"] <= 4 * lim]
    out = {"even": len(even)}
    if not even:
        return out
    cand_d, cand_a = {None}, {None}
    for c in even:
        n, sp, r = c["chords"], c["span"], c["r"]
        for k in (n, n - 1):
            if k >= 1:
                cand_a.add(sp / k * (1 + 1e-9))
                cand_d.add(r * (1 - np.cos(sp / (2 * k))) * (1 + 1e-9))

    def count(c, dl, an):
        nd = 1 if dl is None else int(np.ceil(c["span"] / max(2.0 * np.arccos(np.clip(1.0 - dl / c["r"], -1.0, 1.0)), 1e-12) - 1e-6))
        na = 1 if an is None else int(np.ceil(c["span"] / an - 1e-6))
        return max(nd, na, 1)

    best, pairs = -1, []
    for dl in sorted(cand_d, key=lambda v: (v is None, v or 0.0)):
        for an in sorted(cand_a, key=lambda v: (v is None, v or 0.0)):
            k = sum(count(c, dl, an) == c["chords"] for c in even)
            if k > best:
                best, pairs = k, [(dl, an)]
            elif k == best:
                pairs.append((dl, an))
    ds = sorted({p[0] for p in pairs if p[0] is not None})
    as_ = sorted({p[1] for p in pairs if p[1] is not None})
    alld = sorted(x for x in cand_d if x is not None)
    alla = sorted(x for x in cand_a if x is not None)
    nxt = lambda xs, v: next((x for x in xs if x > v * (1 + 1e-6)), None)
    out["explained"] = int(best)
    out["deflection_hi"] = None if any(p[0] is None for p in pairs) or not ds else (nxt(alld, ds[-1]) or ds[-1])
    out["angle_hi"] = None if any(p[1] is None for p in pairs) or not as_ else (nxt(alla, as_[-1]) or as_[-1])
    return out


def _circle_fit(Q):
    A = np.c_[2 * Q, np.ones(len(Q))]
    sol = np.linalg.lstsq(A, (Q ** 2).sum(1), rcond=None)[0]
    c = sol[:2]
    return c, float(np.sqrt(max(sol[2] + c @ c, 0.0)))


def lc_pieces(V, F, lim, J, d=None):
    """The walls' line and circle pieces made the designer's planes and cylinders (see above). V, F: the mesh; lim: the file's
    limit (precision.limit()); J: how far a corner may stand off the piece's surface. Returns (d, made, notes): made a list of
    dicts {"kind": "plane" or "cylinder", "tris": the mesh triangles it takes, "wall": the wall's index, "worst": its corners'
    largest distance, and "origin", "normal" (a plane, the normal out of the solid) or "axis_point", "axis", "radius" (a
    cylinder)}; notes the counts of pieces read, made and declined (by why)."""
    from mms2c import prism
    V = np.asarray(V, float)
    F = np.asarray(F, np.int64)
    d, walls, _ = read(V, F, lim, d)
    x, y = prism.basis(d)
    N, A = prism._normals(V, F)
    made, notes = [], {"walls": 0, "lines": 0, "circles": 0, "free": 0, "made": 0, "declined": {}}
    cands = []      # (record, chords' arc for a circle piece)
    for wi, w in enumerate(walls):
        if w["columns"] < 2:
            continue
        notes["walls"] += 1
        t = w["tris"]
        Fw = F[t]
        vs = np.unique(Fw)
        loc = -np.ones(len(V), np.int64)
        loc[vs] = np.arange(len(vs))
        Fl = loc[Fw]
        Q = np.c_[V[vs] @ x, V[vs] @ y]
        E = np.vstack([Fl[:, [0, 1]], Fl[:, [1, 2]], Fl[:, [2, 0]]])
        pcs, foot, pos = section_pieces(Q, E, lim)
        tri_feet = foot[Fl]
        for seq, kind, _closed in pcs:
            if kind == "free":
                notes["free"] += 1
                continue
            notes["lines" if kind == "line" else "circles"] += 1
            if kind == "line" and len(seq) < 2:
                continue
            inside = np.all(np.isin(tri_feet, seq), axis=1)
            if not inside.any():
                notes["declined"]["no triangle"] = notes["declined"].get("no triangle", 0) + 1
                continue
            ct = np.unique(Fl[inside])          # the corners it takes, as local indices
            C = Q[ct]
            if kind == "line":
                c = C.mean(0)
                _, _, vt = np.linalg.svd(C - c)
                n2 = vt[1]
                dist = np.abs((C - c) @ n2)
            else:
                c, r = _circle_fit(C)
                dist = np.abs(np.linalg.norm(C - c, axis=1) - r)
                arc = _arc(pos[seq], c, r)
            worst = float(dist.max())
            if not np.isfinite(worst) or worst > J:
                notes["declined"]["a corner past J"] = notes["declined"].get("a corner past J", 0) + 1
                continue
            tris = t[inside]
            rec = {"tris": tris, "wall": wi, "worst": worst}
            if kind == "line":
                n3 = n2[0] * x + n2[1] * y
                if float((N[tris] * A[tris, None]).sum(0) @ n3) < 0:
                    n3 = -n3
                rec.update(kind="plane", origin=c[0] * x + c[1] * y, normal=n3)
            else:
                rec.update(kind="cylinder", axis_point=c[0] * x + c[1] * y, axis=np.asarray(d, float), radius=r)
                cands.append((rec, arc))
                continue
            made.append(rec)
            notes["made"] += 1
    rule = read_rule([a for _, a in cands], lim)
    notes["rule"] = {k: (round(v, 9) if isinstance(v, float) else v) for k, v in rule.items()}
    for rec, arc in cands:
        if rule.get("deflection_hi") is None and rule.get("angle_hi") is None:
            notes["declined"]["no rule read"] = notes["declined"].get("no rule read", 0) + 1
            continue
        if (arc["sag"] > allowance(arc["L"], rule.get("deflection_hi"), rule.get("angle_hi")) + J).any():
            notes["declined"]["a chord sags past the rule"] = notes["declined"].get("a chord sags past the rule", 0) + 1
            continue
        made.append(rec)
        notes["made"] += 1
    return d, made, notes
