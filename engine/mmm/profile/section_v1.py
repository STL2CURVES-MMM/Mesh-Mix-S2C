# Engine copy (2026-12-23 22:14) of
# section_v1.py, sha256 a0e059d0cafdce9f0ef6a1fa2eaaf9beb454b66aac0a9ce66beb397743646936.
# Every line below this header is that file, unchanged (it imports nothing of the engine).
# (its comments are shortened in this repository, so the sum no longer fits the text)
# (end of the engine copy's header)
"""not engine work (sections 18:42 and 19:16):
the one reader of a swept face's section, version 1. Shared: never edited in place; a change is a new version beside it.

A swept face (an extrusion's wall, a turned face) is seen in its profile plane: each corner's profile coordinates Q (the motion's
to_profile). Corners within the file's limit of each other are one FOOT (_feet).

SECTION FEET. A foot is a section of the face when its corners, joined by the mesh's own edges between two corners of that foot,
form one cycle (a ring round a whole turn) or one chain from the face's border to its border (a column up a wall, a ring round a
part turn). That is the mesher's evidence that it placed a line of corners along the design's section; nothing in it is a length
or an angle, so it reads the same in any unit. Every other foot is LONE: corners the mesher placed between sections (one or two
corners at a profile point). On an extruded wall, or a turned face meshed on rings, every foot is a section foot.

ORDER, the default (how="auto"), chosen by the mesh itself:
 "mesh": where every triangle touches at most two feet (an extruded wall, a turned face meshed on rings), the shortest tree over
     the mesh's edges between feet (step 0b's order_runs): it follows the mesh, so it never jumps across a narrow neck of the
     section. Runs end where the tree branches.
 "plane": where some triangle touches three feet (a turned face meshed freely), the mesh's edges join feet that are not
     neighbours along the section and miss ones that are, and that tree branches (test part 5 region 4: 65 runs from 184 feet).
     Every corner of a swept face lies on its profile to the file's precision, so every foot is a profile point: the feet are
     ordered by the shortest tree over their positions in the profile plane (within the Delaunay graph), runs ending where it
     branches. On test part 5 region 4: one run through all 184 feet, 7 circles and a line (the 0.611 span between feet 182 and 183 a
     line, as the design's plane). It can jump a neck narrower than the chords beside it; the mesh order can't, which is why it
     is used only where the mesh order fails.
 The rings order (how="rings") is kept as an option, not the default: on test part 5 region 4 only 7 of 184
     feet pass the ring test (the big rings, 315, 282 and 201 corners within 7.5e-6 of one profile point across the half turn,
     are joined by the mesh's edges in 49, 51 and 31 pieces; a 32-corner foot has no edge inside at all), and the fit through 7
     feet is not the face. (b) "rings": the section feet ordered by the tree over their adjacencies (a mesh edge, or a path
     through lone feet only), the lone feet SAMPLES of the span they project onto; taken when that tree doesn't branch and
     every lone foot projects inside a span. (a) "curve": else every foot ordered by where it projects on the polyline through
     the section feet (the longest path of their tree). With fewer than two section feet, the mesh order.
Each ordered run is split into line, circle and free pieces (split_run: lines and circles of four feet or more held within the
limit, two or more single chords in a row a free piece).

The mesher's rule (read_rule, allowance) is read from the file's even circle arcs (step 0b's reader, known-answer tested).

Usage: from section_v1 import section_pieces;  out = section_pieces(Q, F, lim[, angle_hi][, how="auto" | "rings"])
  Q: (n, 2) the face's corners in the profile plane; F: (m, 3) its triangles as indices into Q; lim: the file's limit.
  Returns a dict: pieces [(feet sequence, kind, closed)], foot (each corner's foot), pos (each foot's position), order
  ("mesh", "plane", "rings" or "curve"), section (the feet passing the ring test), lone (the others), samples [(lone foot, run
  index, chord index k, distance from that chord)] (order "rings" only), runs [(feet sequence, closed)], three (triangles
  touching three feet), why (a line saying why that order).
"""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import minimum_spanning_tree
from scipy.spatial import cKDTree

VERSION = 1


def _feet(P2, lim):
    """Corners within the limit of each other are one foot (taken in a fixed order): each corner's foot and each foot's position
    (its corners' mean). The engine's xwall._feet."""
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


def _edges(F):
    """the triangles' edges (unique, sorted pairs) and how many triangles use each"""
    E = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
    E, cnt = np.unique(E, axis=0, return_counts=True)
    return E, cnt


def section_feet(F, foot, nf):
    """Which feet are sections: their corners, joined by the edges inside the foot, form one cycle, or one chain whose two ends lie
    on the face's border (an edge of one triangle). Returns a boolean per foot."""
    E, cnt = _edges(F)
    border = np.zeros(int(F.max()) + 1, bool)
    border[E[cnt == 1].ravel()] = True
    corners = [[] for _ in range(nf)]
    for c, f in enumerate(foot.tolist()):
        if f >= 0:
            corners[f].append(c)
    inside = foot[E[:, 0]] == foot[E[:, 1]]
    intra = {}
    for a, b in E[inside].tolist():
        intra.setdefault(int(foot[a]), []).append((a, b))
    out = np.zeros(nf, bool)
    for f in range(nf):
        cs = corners[f]
        es = intra.get(f, [])
        if len(cs) < 2 or not es:
            continue
        deg = {c: 0 for c in cs}
        adj = {c: [] for c in cs}
        for a, b in es:
            deg[a] += 1
            deg[b] += 1
            adj[a].append(b)
            adj[b].append(a)
        seen, stack = {cs[0]}, [cs[0]]
        while stack:
            x = stack.pop()
            for y in adj[x]:
                if y not in seen:
                    seen.add(y)
                    stack.append(y)
        if len(seen) != len(cs):
            continue
        d = list(deg.values())
        if all(x == 2 for x in d) and len(es) == len(cs):
            out[f] = True                     # a ring round a whole turn
        elif max(d) <= 2 and len(es) == len(cs) - 1:
            ends = [c for c in cs if deg[c] == 1]
            out[f] = len(ends) == 2 and all(border[c] for c in ends)   # a chain from border to border
    return out


def _runs_of_tree(nf, pairs, w, nodes=None, closing=None):
    """The runs of the shortest tree over the given pairs: [(sequence, closed)], each ending where the tree branches or ends; one
    run through every node whose two ends a pair joins is closed. Also returns the tree's degree per node."""
    T = minimum_spanning_tree(coo_matrix((w, (pairs[:, 0], pairs[:, 1])), shape=(nf, nf)).tocsr()).tocoo()
    nodes = range(nf) if nodes is None else nodes
    adj = {i: set() for i in nodes}
    for a, b in zip(T.row.tolist(), T.col.tolist()):
        adj[a].add(b)
        adj[b].add(a)
    joined = {(int(a), int(b)) for a, b in (pairs if closing is None else closing)}   # pairs whose joining closes a run
    deg = {i: len(v) for i, v in adj.items()}
    stops = {i for i, n in deg.items() if n != 2}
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
    live = [i for i in adj if deg[i] > 0]
    if not stops and live:
        # every node of degree two can't happen in a tree; kept for safety
        return [], deg, adj
    if len(runs) == 1:
        seq = runs[0][0]
        a, b = sorted((seq[0], seq[-1]))
        if len(seq) == len(live) and (a, b) in joined and len(seq) > 3:
            runs = [(seq, True)]
    return runs, deg, adj


def order_runs(E, foot, pos):
    """(order "mesh") the feet in order along the section by the shortest tree over the mesh's edges between feet (step 0b)"""
    fa, fb = foot[E[:, 0]], foot[E[:, 1]]
    k = fa != fb
    pairs = np.unique(np.sort(np.c_[fa[k], fb[k]], axis=1), axis=0)
    if not len(pairs):
        return []
    w = np.linalg.norm(pos[pairs[:, 0]] - pos[pairs[:, 1]], axis=1) + 1e-300
    return _runs_of_tree(len(pos), pairs, w)[0]


def _section_pairs(E, foot, is_sec):
    """pairs of section feet joined by a mesh edge, or through lone feet only"""
    fa, fb = foot[E[:, 0]], foot[E[:, 1]]
    k = fa != fb
    fp = np.unique(np.sort(np.c_[fa[k], fb[k]], axis=1), axis=0)
    nb = {}
    for a, b in fp.tolist():
        nb.setdefault(a, set()).add(b)
        nb.setdefault(b, set()).add(a)
    out = set()
    for s in np.nonzero(is_sec)[0].tolist():
        seen, stack = {s}, [s]
        while stack:
            x = stack.pop()
            for y in nb.get(x, ()):
                if y in seen:
                    continue
                seen.add(y)
                if is_sec[y]:
                    out.add((min(s, y), max(s, y)))
                else:
                    stack.append(y)
    return np.array(sorted(out), np.int64).reshape(-1, 2)


PROJECT_CELLS = 2_000_000   # points x segments per block of the projection (bounds its memory to some tens of MB)


def _project(P, line):
    """each point's nearest place on the polyline: (segment index, parameter u before clipping, distance after clipping)"""
    A, B = line[:-1], line[1:]
    AB = B - A
    L2 = np.maximum((AB * AB).sum(1), 1e-300)
    n = len(P)
    k_all, u_all, d_all = np.empty(n, np.int64), np.empty(n), np.empty(n)
    step = max(1, PROJECT_CELLS // max(len(A), 1))
    for s in range(0, n, step):
        Pc = P[s:s + step]
        u = ((Pc[:, None, :] - A[None]) * AB[None]).sum(2) / L2[None]
        uc = np.clip(u, 0.0, 1.0)
        D = np.linalg.norm(Pc[:, None, :] - (A[None] + uc[..., None] * AB[None]), axis=2)
        k = np.argmin(D, axis=1)
        r = np.arange(len(Pc))
        k_all[s:s + step], u_all[s:s + step], d_all[s:s + step] = k, u[r, k], D[r, k]
    return k_all, u_all, d_all


def _longest_path(adj, nodes):
    """the longest path (in nodes) of a tree, by two sweeps"""
    def far(s):
        dist, prev, stack = {s: 0}, {s: None}, [s]
        while stack:
            x = stack.pop()
            for y in adj[x]:
                if y not in dist:
                    dist[y], prev[y] = dist[x] + 1, x
                    stack.append(y)
        t = max(dist, key=dist.get)
        return t, prev
    a, _ = far(nodes[0])
    b, prev = far(a)
    path = [b]
    while prev[path[-1]] is not None:
        path.append(prev[path[-1]])
    return path


def _line_dev(Q):
    if len(Q) <= 2:
        return 0.0
    c = Q.mean(0)
    _, _, vt = np.linalg.svd(Q - c, full_matrices=False)
    return float(np.abs((Q - c) @ vt[1]).max())


def _circle_dev(Q):
    if len(Q) < 4:
        return np.inf
    c, r = _circle_fit(Q)
    return float(np.abs(np.linalg.norm(Q - c, axis=1) - r).max())


def _circle_fit(Q):
    A = np.c_[2 * Q, np.ones(len(Q))]
    sol = np.linalg.lstsq(A, (Q ** 2).sum(1), rcond=None)[0]
    c = sol[:2]
    return c, float(np.sqrt(max(sol[2] + c @ c, 0.0)))


def split(Q, lim):
    """An ordered run split with no picked turn or chord ratio (the engine's xwall.split): from the start, a run grows while a
    line, or a circle of four feet or more, holds every foot of it within the limit; where neither holds it ends at its last
    foot, which starts the next. Returns (first, last, kind), kind "line" or "circle"."""
    pieces, i = [], 0
    while i < len(Q) - 1:
        j = i + 1
        while j + 1 < len(Q):
            R = Q[i:j + 2]
            if _line_dev(R) <= lim or _circle_dev(R) <= lim:
                j += 1
            elif len(R) == 3 and j + 2 < len(Q) and _circle_dev(Q[i:j + 3]) <= lim:
                j += 1
            else:
                break
        pieces.append((i, j, "line" if _line_dev(Q[i:j + 1]) <= lim else "circle"))
        i = j
    return pieces


def split_run(Q, lim, angle_hi=None):
    """split()'s pieces with two or more single chords in a row made one free piece; with the file's angle bound, a free piece is
    cut where it turns past that bound plus the feet's own uncertainty (2 lim over each chord's length). The engine's
    xwall.split_run."""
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


def _foot_pairs(E, foot):
    """the pairs of distinct feet the mesh's edges join"""
    fa, fb = foot[E[:, 0]], foot[E[:, 1]]
    k = fa != fb
    return np.unique(np.sort(np.c_[fa[k], fb[k]], axis=1), axis=0)


def plane_runs(pos, closing=None):
    """(order "plane") the shortest tree over the feet's positions in the profile plane (it lies within their Delaunay graph):
    [(sequence, closed)], runs ending where it branches. A run through every foot is closed only where `closing` (the pairs of
    feet the mesh joins) joins its two ends: the Delaunay graph joins an open profile's ends along its hull. Feet all on one line
    (no Delaunay graph): in order along it."""
    nf = len(pos)
    if nf < 2:
        return []
    if nf == 2:
        return [([0, 1], False)]
    try:
        from scipy.spatial import Delaunay, QhullError
        tri = Delaunay(pos)
        E = np.unique(np.sort(np.vstack([tri.simplices[:, [0, 1]], tri.simplices[:, [1, 2]], tri.simplices[:, [2, 0]]]),
                              axis=1), axis=0)
    except QhullError:     # qhull refuses feet all on one line; they are then ordered along it
        c = pos.mean(0)
        _, _, vt = np.linalg.svd(pos - c, full_matrices=False)
        return [([int(x) for x in np.argsort((pos - c) @ vt[0], kind="stable")], False)]
    w = np.linalg.norm(pos[E[:, 0]] - pos[E[:, 1]], axis=1) + 1e-300
    return _runs_of_tree(nf, E, w, closing=np.zeros((0, 2), np.int64) if closing is None else closing)[0]


def order_feet(Q, F, lim, how="auto"):
    """(runs, foot, pos, info): the section's feet in order (see the module's note): how="auto" the mesh's tree where every
    triangle touches at most two feet, else the profile plane's; how="rings" the rings order, (b) then (a)"""
    Q = np.asarray(Q, float)
    F = np.asarray(F, np.int64)
    foot, pos = _feet(Q, lim)
    nf = len(pos)
    E, _ = _edges(F)
    ft = foot[F]
    three = int(((ft[:, 0] != ft[:, 1]) & (ft[:, 1] != ft[:, 2]) & (ft[:, 0] != ft[:, 2])).sum())
    is_sec = section_feet(F, foot, nf)
    sec = np.nonzero(is_sec)[0]
    lone = np.nonzero(~is_sec)[0]
    info = {"section": sec.tolist(), "lone": lone.tolist(), "samples": [], "three": three}
    if how == "auto":
        if three == 0:
            runs = order_runs(E, foot, pos)
            info.update(order="mesh", why=f"every triangle touches at most two feet: the mesh's tree over {nf} feet, "
                                          f"{len(runs)} run(s)")
        else:
            runs = plane_runs(pos, _foot_pairs(E, foot))
            info.update(order="plane", why=f"{three} of {len(F)} triangles touch three feet: the profile plane's tree over "
                                           f"{nf} feet, {len(runs)} run(s)")
        return runs, foot, pos, info
    if how != "rings":
        raise ValueError(f"how: 'auto' or 'rings', not {how!r}")
    if len(sec) >= 2:
        pairs = _section_pairs(E, foot, is_sec)
        if len(pairs):
            w = np.linalg.norm(pos[pairs[:, 0]] - pos[pairs[:, 1]], axis=1) + 1e-300
            runs, deg, adj = _runs_of_tree(nf, pairs, w, nodes=sec.tolist())
            branched = any(v >= 3 for v in deg.values())
            unjoined = [s for s in sec.tolist() if deg.get(s, 0) == 0]
            samples, outside = [], 0
            if not branched and runs and not unjoined:
                for ri, (seq, closed) in enumerate(runs):
                    line = pos[seq + seq[:1]] if closed else pos[seq]
                    if len(lone):
                        k, u, dist = _project(pos[lone], line)
                        for f, kk, uu, dd in zip(lone.tolist(), k.tolist(), u.tolist(), dist.tolist()):
                            L = float(np.linalg.norm(line[kk + 1] - line[kk]))
                            if -lim / max(L, 1e-300) <= uu <= 1 + lim / max(L, 1e-300):
                                samples.append((f, ri, int(kk), float(dd)))
                # a lone foot near no run's span (beyond its ends): the rings don't span the profile
                seenf = {}
                for f, ri, kk, dd in samples:
                    if f not in seenf or dd < seenf[f][3]:
                        seenf[f] = (f, ri, kk, dd)
                outside = len(lone) - len(seenf)
                if outside == 0:
                    info.update(order="rings", samples=sorted(seenf.values()),
                                why=f"{len(sec)} section feet in {len(runs)} run(s), unbranched; {len(lone)} lone feet each "
                                    f"inside a span")
                    return runs, foot, pos, info
            # (a): a first curve through the section feet (the longest path of their tree), every foot ordered by where it
            # projects on it
            live = [s for s in sec.tolist() if deg.get(s, 0) > 0]
            if len(live) >= 2:
                path = _longest_path(adj, live)
                line = pos[path]
                k, u, _ = _project(pos, line)
                L = np.linalg.norm(np.diff(line, axis=0), axis=1)
                cum = np.r_[0.0, np.cumsum(L)]
                s = cum[k] + u * L[k]
                seq = [int(x) for x in np.argsort(s, kind="stable")]
                closed = bool(len(runs) == 1 and runs[0][1])
                why = ("the section feet's tree branches" if branched else
                       f"{len(unjoined)} section feet joined to no other" if unjoined else
                       f"{outside} lone feet beyond every span")
                info.update(order="curve", why=f"{why}: all {nf} feet ordered along a first curve through {len(path)} "
                                               f"section feet")
                return [(seq, closed)], foot, pos, info
    runs = order_runs(E, foot, pos)
    info.update(order="mesh", why=f"{len(sec)} section feet: no curve to order by; the mesh's tree over all {nf} feet")
    return runs, foot, pos, info


def section_pieces(Q, F, lim, angle_hi=None, how="auto"):
    """the face's section read and split (see the module's note); returns the dict described there"""
    runs, foot, pos, info = order_feet(Q, F, lim, how)
    pieces = []
    for seq, closed in runs:
        s = seq + seq[:1] if closed else seq
        # split() grows each piece greedily from the run's start, so the two directions can read a run differently (test part 5 region
        # 4's last three feet: one way a line then a lone chord, the other a free piece over both). Both are split; the reading
        # with fewer free chords, then fewer pieces, is kept (the forward one on a tie)
        best = None
        for r in (s, s[::-1]):
            pc = [(r[a:b + 1], kind) for a, b, kind in split_run(pos[r], lim, angle_hi)]
            score = (sum(len(x) - 1 for x, kind in pc if kind == "free"), len(pc))
            if best is None or score < best[0]:
                best = (score, pc)
        pieces += [(x, kind, closed) for x, kind in best[1]]
    return {"pieces": pieces, "foot": foot, "pos": pos, "order": info["order"], "section": info["section"],
            "lone": info["lone"], "samples": info["samples"], "runs": runs, "three": info["three"], "why": info["why"],
            "version": VERSION}


def allowance(L, dhi, ahi):
    """each chord's sag allowance under the read rule: whichever of the deflection and the angle binds (an arc turning by a over a
    chord L sags L tan(a/4) / 2); an unread rule gives no bound of its own"""
    L = np.asarray(L, float)
    a = np.full(L.shape, np.inf)
    if dhi is not None:
        a = np.minimum(a, dhi)
    if ahi is not None:
        a = np.minimum(a, L * np.tan(ahi / 4.0) / 2.0)
    return a


def arc(Q, c, r):
    """an ordered run of feet on the circle (c, r): its chords, the turn each spans, their sag and the span (read_rule's input)"""
    L = np.linalg.norm(np.diff(Q, axis=0), axis=1)
    th = 2 * np.arcsin(np.clip(L / (2 * r), 0.0, 1.0)) if r > 0 else np.full(len(L), np.pi)
    sag = r * (1 - np.cos(th / 2))
    return {"chords": int(len(L)), "L": L, "L_spread": float(np.ptp(L)) if len(L) else 0.0, "span": float(th.sum()), "r": float(r),
            "sag": sag, "turn": th}


def read_rule(arcs, lim):
    """the mesher's (deflection, angle) from the file's circle arcs (the engine's xwall.read_rule; step 0b's reader): only arcs of
    three chords or more, equal within four limits, are read; the pair that explains the most arcs' chord counts is the reading,
    its upper bounds the next candidates above it; a rule no arc binds is None. Returns {"even", "explained", "deflection_hi",
    "angle_hi"}, or {"even": 0}."""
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
