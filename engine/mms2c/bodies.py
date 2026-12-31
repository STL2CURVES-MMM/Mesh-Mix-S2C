# Modified 2026-12-30 (EFF_BODIES_AT_ONCE, standing on, speed only): a mesh of one piece is told in one go (_one_piece), and that no triangle is written twice by packed numbers (touching).
# Modified 2026-12-26 (with DESIGN_WALL_BODIES=1, standing on): closed_apart() tells whether the edges of
# four triangles a mesh was left with lie between closed bodies that touch, which is no fault (merged._mended asks it).
# Modified 2026-12-26 (with DESIGN_SIDE_FLOOR=1, off by default): a triangle at an edge of three or
# more has a side only where it is wider than twice the file's floor (_flat_width), not than 1e-9 in the file's unit.
# Modified 2026-12-16 (with DESIGN_TOUCH_BODIES=1, off by default): touching() tells closed bodies
# touching along a wall written once each way (they are kept as separate parts), for convert.prepare to
# mend and build apart; body_of labels each triangle by itself, not by its sorted corners (_body_of_by_index).
# Modified 2026-12-12 (a fixed number replaced; with DESIGN_BODIES_THIN=1, off by default): the filter that
# drops closed pieces of no thickness runs also where no edge has 3+ triangles (it was skipped there, so test part 2's zero-thickness
# pillows were built as void shells once walls had sealed its strips), and no thickness is read from the file's floor
# (_no_thickness) instead of 1e-6 of the biggest piece's volume. Also at the mesh stage (thin_pieces, called by repair):
# such pieces leave the mesh before walls and the closing test, so their edges don't keep 3+ triangles.
"""Separate bodies that touch along an edge.

Some STLs are several closed bodies that meet exactly along edges (a model exported as
separate pieces). Where they meet, four triangles share one edge. Sewing welds such
bodies into one tangled shell, so they are split apart here and converted one group at
a time, then fused.
"""

import os

import numpy as np

THIN_FILE = os.environ.get("DESIGN_BODIES_THIN") == "1"   # (2026-12-12, off) _no_thickness on every path
SIDE_FLOOR = os.environ.get("DESIGN_SIDE_FLOOR") == "1"    # (2026-12-26, off) how thin a triangle may be and still have a side: _flat_width
AT_ONCE = os.environ.get("EFF_BODIES_AT_ONCE", "0") == "1"  # speed only (2026-12-30, standing on): see _one_piece
PACKED_POINTS = 2_000_000   # points: with no more, three of their numbers fit one 64-bit number
TOUCH = os.environ.get("DESIGN_TOUCH_BODIES") == "1"      # (2026-12-16; standing on 12-17) closed bodies touching along a wall stay apart: touching


def _union_find(n):
    parent = np.arange(n)

    def find(a):
        root = a
        while parent[root] != root:
            root = parent[root]
        while parent[a] != root:
            parent[a], a = root, parent[a]
        return root

    return parent, find


def _one_piece(n, a, b):
    """(EFF_BODIES_AT_ONCE) Whether n things joined by the pairs (a, b) are all one piece: scipy's count, where the searches below go from pair to
    pair in Python (1.5 s for 245,000 triangles). Where they are not, the searches go on as before: the order of the pieces comes from them."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    return connected_components(coo_matrix((np.ones(len(a), np.int8), (a, b)), shape=(n, n)), directed=False)[0] == 1


def _flat_width(pts, tris, floor=None):
    """(DESIGN_SIDE_FLOOR) The width, from an edge to the third corner, up to which a triangle has no side of its own: two floors. Each of
    the two may stand a floor off where the designer put it, so on a triangle no wider the third corner is on either side of the edge
    by chance: one 2.9e-8 mm wide, in a file that states 3.8e-6, joined a small inlay to the case around it, and in inches it did not.
    None with the switch off: the fixed widths of _partners."""
    if not SIDE_FLOOR:
        return None
    return 2.0 * (_floor(pts, tris) if floor is None else floor)


def _partners(pts, tris, t_list, u, v, flat=None):
    """Pair up the triangles around edge (u, v): each with the first triangle reached by
    turning about the edge into its own material (against its normal). flat: _flat_width's width, up to which a triangle is
    a sliver with no side, whose partner is not looked for (its doubled area is that width times the edge's length, so it needs
    no limit of its own)."""
    d = pts[v] - pts[u]
    d /= np.linalg.norm(d)
    ang, turn, ok = [], [], []
    for t in t_list:
        a, b, c = pts[tris[t]]
        n = np.cross(b - a, c - a)
        third = pts[[w for w in tris[t] if w != u and w != v][0]] - pts[u]
        w = third - (third @ d) * d                 # direction from the edge into the triangle
        if (np.linalg.norm(n) < 1e-12 or np.linalg.norm(w) < 1e-9) if flat is None else (np.linalg.norm(w) <= flat or not n.any()):
            n, w = np.array([1.0, 0, 0]), np.cross(d, [1.0, 0, 0]) + 1e-3   # flat sliver: any side
            ok.append(False)
        else:
            ok.append(True)
        n /= np.linalg.norm(n)
        w /= np.linalg.norm(w)
        e2 = np.cross(d, w)
        ang.append(w)
        turn.append(1.0 if (-n) @ e2 > 0 else -1.0)   # which way is "into the material"
    ref = ang[0]
    ref2 = np.cross(d, ref)
    theta = [np.arctan2(w @ ref2, w @ ref) for w in ang]
    # which way each triangle runs along the edge: a body's two faces run opposite ways
    forward = []
    for t in t_list:
        k = list(tris[t]).index(u)
        forward.append(tris[t][(k + 1) % 3] == v)
    options = []
    for i in range(len(t_list)):
        for j in range(len(t_list)):
            if i != j and ok[i] and ok[j] and forward[i] != forward[j]:
                g = (turn[i] * (theta[j] - theta[i])) % (2 * np.pi)
                if 1e-4 < g < 2 * np.pi - 1e-4:
                    options.append((g, i, j))
    pairs, used = [], set()
    for g, i, j in sorted(options):          # tightest turns first, each triangle once
        if i not in used and j not in used:
            used |= {i, j}
            pairs.append((t_list[i], t_list[j]))
    return pairs


def _partners_many(pts, tris, edges, flat=None):
    """_partners for many edges at once (DESIGN_TOUCH_BODIES): edges [(triangles round it, u, v)] -> one list of pairs per edge,
    the same rule, its geometry worked out for all of them together (one numpy call per quantity, not one per triangle:
    test part 2's 56,649 edges of 3+ triangles took 28 s one by one). The pairing itself is _partners' own."""
    if not edges:
        return []
    k = np.array([len(ts) for ts, _, _ in edges])
    t = np.concatenate([np.asarray(ts, dtype=np.int64) for ts, _, _ in edges])
    u = np.repeat([int(x[1]) for x in edges], k)
    v = np.repeat([int(x[2]) for x in edges], k)
    d = pts[v] - pts[u]
    d /= np.linalg.norm(d, axis=1)[:, None]
    T = tris[t]
    a, b, c = pts[T[:, 0]], pts[T[:, 1]], pts[T[:, 2]]
    n = np.cross(b - a, c - a)
    third = pts[T.sum(axis=1) - u - v] - pts[u]
    w = third - np.einsum("ij,ij->i", third, d)[:, None] * d
    ok = ((np.linalg.norm(n, axis=1) >= 1e-12) & (np.linalg.norm(w, axis=1) >= 1e-9) if flat is None else
          (np.linalg.norm(w, axis=1) > flat) & n.any(axis=1))
    if (~ok).any():
        # (a flat sliver: any side, as _partners takes it)
        n[~ok] = [1.0, 0, 0]
        w[~ok] = np.cross(d[~ok], [1.0, 0, 0]) + 1e-3
    n /= np.linalg.norm(n, axis=1)[:, None]
    w /= np.linalg.norm(w, axis=1)[:, None]
    turn = np.where(np.einsum("ij,ij->i", -n, np.cross(d, w)) > 0, 1.0, -1.0)
    first = np.repeat(np.r_[0, np.cumsum(k)[:-1]], k)
    ref = w[first]
    ref2 = np.cross(d, ref)
    theta = np.arctan2(np.einsum("ij,ij->i", w, ref2), np.einsum("ij,ij->i", w, ref))
    pos = np.argmax(T == u[:, None], axis=1)
    forward = T[np.arange(len(T)), (pos + 1) % 3] == v
    out, s = [], 0
    for (ts, _, _), m in zip(edges, k.tolist()):
        th, tu, fw, okk = theta[s:s + m].tolist(), turn[s:s + m].tolist(), forward[s:s + m].tolist(), ok[s:s + m].tolist()
        options = []
        for i in range(m):
            for j in range(m):
                if i != j and okk[i] and okk[j] and fw[i] != fw[j]:
                    g = (tu[i] * (th[j] - th[i])) % (2 * np.pi)
                    if 1e-4 < g < 2 * np.pi - 1e-4:
                        options.append((g, i, j))
        pairs, used = [], set()
        for g, i, j in sorted(options):
            if i not in used and j not in used:
                used |= {i, j}
                pairs.append((ts[i], ts[j]))
        out.append(pairs)
        s += m
    return out


def split_bodies(pts, tris):
    """Groups of triangles to convert separately: separate pieces that merely touch or
    lie apart (stacked blocks, say: sewing would stitch their touching faces together),
    and within each, bodies that meet along an edge. Stray slivers (open or flat pieces
    of a few triangles) are dropped."""
    # (zero-area slivers are kept: along a T-junction they are what closes the gap)
    tris = tris[(tris[:, 0] != tris[:, 1]) & (tris[:, 1] != tris[:, 2]) & (tris[:, 2] != tris[:, 0])]
    groups = []
    for part in _apart(pts, tris):
        groups += _touching_at_edges(pts, part)
    return groups


def body_of(pts, tris):
    """Which of split_bodies' groups each triangle is built in, -1 for one it drops as a stray."""
    if TOUCH:
        return _body_of_by_index(pts, tris)
    label = {}
    for g, group in enumerate(split_bodies(pts, tris)):
        for t in np.sort(group, axis=1).tolist():
            label[tuple(t)] = g
    return np.array([label.get(tuple(t), -1) for t in np.sort(tris, axis=1).tolist()])


def _rolled(tris):
    """Each triangle's corners rolled so the smallest comes first, its facing kept: the two copies of a wall written once each
    way stay apart, as sorted corners would not."""
    tris = np.asarray(tris, dtype=np.int64)
    r = np.argmin(tris, axis=1)
    return np.take_along_axis(tris, (np.arange(3)[None] + r[:, None]) % 3, axis=1)


def _body_of_by_index(pts, tris):
    """body_of by each triangle itself (DESIGN_TOUCH_BODIES): by its corners in their order, so a wall written once each way gives
    each copy its own body (sorted corners gave both copies the body labelled last: test part 23's 216 and 204 came out
    159 and 261). Copies alike in corners and facing are one triangle written twice; they take the bodies in turn."""
    from collections import defaultdict, deque
    tris = np.asarray(tris, dtype=np.int64)
    where = defaultdict(deque)
    for g, group in enumerate(split_bodies(pts, tris)):
        for t in map(tuple, _rolled(group).tolist()):
            where[t].append(g)
    out = np.full(len(tris), -1)
    for i, t in enumerate(map(tuple, _rolled(tris).tolist())):
        q = where.get(t)
        if q:
            out[i] = q.popleft()
    return out


def touching(pts, tris, floor=None):
    """(DESIGN_TOUCH_BODIES) The body of each
    triangle (0, 1,...) when the mesh is closed bodies of their own touching along a wall, else None.

    Two bodies drawn against each other share a wall, which the file writes twice, once each way: two triangles on the same three
    corners, facing opposite ways. Repair drops such pairs as walls of no thickness (repair._duplicates), and the two bodies
    become one solid. Here they are kept apart, when every triangle (squashed ones aside) lies in a body that is
    - closed: each directed edge of it has as many reverses in it as uses (a pair inside one body, as FreeCAD writes, cancels);
    - of a thickness: not a sheet by _no_thickness, read on the file's own floor, and all facing the same way (one sense);
    and at least one such pair lies between two different bodies. The bodies are told apart as split_bodies tells them: joined
    across edges of two triangles, paired by _partners at edges of three or more. Anything else is left to today's repair: an
    inner wall of one body (every pair inside one body), a side that isn't a closed body, bodies that overlap (their faces
    coincide facing the same way, so the pairing at their shared edges is a tie: test part 19)."""
    T = np.asarray(tris, dtype=np.int64)
    if not len(T):
        return None
    good = np.nonzero((T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 2] != T[:, 0]))[0]
    t = T[good]
    # (the pairs first: without one there is nothing to keep apart, and the rest isn't worked out)
    if AT_ONCE and len(pts) < PACKED_POINTS:
        a, b, c = np.sort(t, axis=1).T
        key = np.sort((a * len(pts) + b) * len(pts) + c)
        if not (key[1:] == key[:-1]).any():
            return None
    _, inv, cnt = np.unique(np.sort(t, axis=1), axis=0, return_inverse=True, return_counts=True)
    inv = inv.ravel()
    if cnt.max(initial=1) == 1:
        return None
    # (closed bodies make a mesh in which each directed edge is used as often as its reverse: tested on the whole mesh first, as
    # it costs little, before the bodies are told apart: test part 2, open, took 15 s to refuse without it)
    d = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    uf, cf = np.unique(d, axis=0, return_counts=True)
    ur, cr = np.unique(d[:, ::-1], axis=0, return_counts=True)
    if len(uf) != len(ur) or not (uf == ur).all() or not (cf == cr).all():
        return None
    e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1)
    owner = np.tile(np.arange(len(t)), 3)
    key = e[:, 0] * (len(pts) + 1) + e[:, 1]
    order = np.argsort(key, kind="stable")
    _, start, ecnt = np.unique(key[order], return_index=True, return_counts=True)
    two = ecnt == 2
    pairs = [owner[order[start[two]]], owner[order[start[two] + 1]]]
    many = [(list(owner[order[s0:s0 + c]]), *e[order[s0]]) for s0, c in zip(start[ecnt > 2], ecnt[ecnt > 2])]
    more = [p for got in _partners_many(pts, t, many, _flat_width(pts, t, floor) if many else None) for p in got]
    if more:
        pairs = [np.r_[pairs[0], [p[0] for p in more]], np.r_[pairs[1], [p[1] for p in more]]]
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    nb, body = connected_components(coo_matrix((np.ones(len(pairs[0])), (pairs[0], pairs[1])), shape=(len(t), len(t))),
                                    directed=False)
    ids = np.arange(nb)
    if len(ids) < 2:
        return None
    # closed: per body, each directed edge as often as its reverse
    b3 = np.tile(body, 3)
    fwd = np.stack([b3, d[:, 0], d[:, 1]], 1)
    rev = np.stack([b3, d[:, 1], d[:, 0]], 1)
    uf, cf = np.unique(fwd, axis=0, return_counts=True)
    ur, cr = np.unique(rev, axis=0, return_counts=True)
    if len(uf) != len(ur) or not (uf == ur).all() or not (cf == cr).all():
        return None
    # of a thickness, all one way
    a, b, c = (pts[t[:, k]] for k in range(3))
    vol = np.bincount(body, weights=np.einsum("ij,ij->i", a, np.cross(b, c)) / 6, minlength=len(ids))
    if not ((vol > 0).all() or (vol < 0).all()):
        return None
    small = _floor(pts, t) if floor is None else floor
    for k in range(len(ids)):
        if _no_thickness(pts, t[body == k], abs(float(vol[k])), small):
            return None
    # a pair between two bodies
    o = _rolled(t)
    up = o[:, 1] < o[:, 2]
    srt = np.argsort(inv, kind="stable")
    cuts = np.r_[0, np.cumsum(np.bincount(inv, minlength=len(cnt)))]
    across = False
    for g in np.nonzero(cnt > 1)[0]:
        m = srt[cuts[g]:cuts[g + 1]]
        if up[m].any() and (~up[m]).any() and len(set(body[m].tolist())) > 1:     # (both facings, in two bodies)
            across = True
            break
    if not across:
        return None
    out = np.full(len(T), -1)
    out[good] = body
    # (a squashed triangle, which repair drops first, goes with a body holding one of its corners)
    if len(good) < len(T):
        at = np.full(len(pts), -1)
        at[t.ravel()] = np.repeat(body, 3)
        for i in np.nonzero(out < 0)[0]:
            hit = at[T[i]]
            out[i] = int(hit[hit >= 0][0]) if (hit >= 0).any() else 0
    return out


def closed_apart(pts, groups, floor=None):
    """(DESIGN_WALL_BODIES) Whether bodies that touch along
    whole edges, split into groups by split_bodies, are each closed by themselves.

    Where two bodies touch along a wall that each cuts into triangles its own way, no triangle of one is a triangle of the other, so
    touching() has no pair to go by; but the edges round the wall carry four triangles, two of each body. Counted on the whole mesh they
    look like edges no solid can close at, and the mesh was handed to the second repair, which welds the two into one. Here they are
    counted a body at a time. True only when
    - in every group each edge has two triangles, which run it opposite ways (a body folded onto itself along an edge has four of its
      own there, and is left to the second repair as before);
    - at least one edge is shared by two groups (otherwise nothing touches, and the count comes from something else);
    - every body at such an edge faces the way the largest does (a cavity that reaches the outside along an edge faces the other way:
      it is no body) and has a thickness (_no_thickness)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    if len(groups) < 2:
        return False
    keys, comps = [], []
    for T in (np.asarray(g, dtype=np.int64) for g in groups):
        d = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
        key = d.min(axis=1) * (len(pts) + 1) + d.max(axis=1)
        order = np.argsort(key, kind="stable")
        k = key[order]
        if len(k) % 2 or (k[::2] != k[1::2]).any() or (k[1:-1:2] == k[2::2]).any():
            return False
        up = (d[:, 0] < d[:, 1])[order]
        if (up[::2] == up[1::2]).any():
            return False
        own = np.tile(np.arange(len(T)), 3)[order]
        _, lab = connected_components(coo_matrix((np.ones(len(own) // 2), (own[::2], own[1::2])), shape=(len(T), len(T))), directed=False)
        keys.append((k[::2], lab[own[::2]]))
        comps.append((T, lab))
    u, n = np.unique(np.concatenate([k for k, _ in keys]), return_counts=True)
    met = u[n > 1]
    if not len(met):
        return False
    vols = []
    for T, lab in comps:
        a, b, c = (pts[T[:, i]] - pts[T[0, 0]] for i in range(3))
        vols.append(np.bincount(lab, weights=np.einsum("ij,ij->i", a, np.cross(b, c)) / 6))
    way = np.sign(max((float(v) for vs in vols for v in vs), key=abs))
    small = _floor(pts, np.vstack([T for T, _ in comps])) if floor is None else floor
    for (k, at), (T, lab), vs in zip(keys, comps, vols):
        for q in np.unique(at[np.isin(k, met)]):
            if vs[q] * way <= 0 or _no_thickness(pts, T[lab == q], abs(float(vs[q])), small):
                return False
    return True


def _apart(pts, tris):
    """The mesh's pieces (no shared corners) in clusters whose bounding boxes overlap: a
    cavity or a body sunk into another stays with it, the rest are converted apart."""
    if AT_ONCE and len(tris):
        used = np.zeros(len(pts), bool)
        used[tris] = True
        place = np.cumsum(used) - 1         # (corners of no triangle are no pieces)
        if _one_piece(int(place[-1]) + 1, place[np.r_[tris[:, 0], tris[:, 1]]], place[np.r_[tris[:, 1], tris[:, 2]]]):
            return [tris]
    parent, find = _union_find(len(pts))
    for a, b in np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]]]):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    piece = np.array([find(v) for v in tris[:, 0]])
    ids = np.unique(piece)
    if len(ids) == 1:
        return [tris]
    lo = np.array([pts[np.unique(tris[piece == i])].min(axis=0) for i in ids])
    hi = np.array([pts[np.unique(tris[piece == i])].max(axis=0) for i in ids])
    size = float((hi - lo).max())
    cluster, find2 = _union_find(len(ids))
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            overlap = np.minimum(hi[i], hi[j]) - np.maximum(lo[i], lo[j])
            if overlap.min() > 1e-4 * size:
                ri, rj = find2(i), find2(j)
                if ri != rj:
                    cluster[ri] = rj
    root = np.array([find2(i) for i in range(len(ids))])
    where = {v: k for k, v in enumerate(ids)}
    of = root[[where[v] for v in piece]]
    return [tris[of == r] for r in np.unique(of)]


def _floor(pts, tris):
    """The least distance the file can state (mmm.precision's floor), read from the triangles at hand."""
    from mmm import precision
    return precision.of_mesh(pts, tris, [], name="the bodies being split").floor()


def _no_thickness(pts, T, volume, floor):
    """Whether a closed piece (triangles T, enclosed volume) is of no thickness: a sheet written once each way. Each facing
    stands at most one floor off where the designer put it, so two facings of one sheet lie at most 2 floors apart, and a
    piece that thin encloses at most half its area times 2 floors: volume <= area x floor. A real piece, however small,
    encloses more (a cube 6 floors wide just so)."""
    a, b, c = (pts[T[:, k]] for k in range(3))
    area = 0.5 * float(np.linalg.norm(np.cross(b - a, c - a), axis=1).sum())
    return volume <= area * floor


def thin_pieces(pts, tris, floor=None):
    """(DESIGN_BODIES_THIN, at the mesh stage) A mask of the triangles in closed pieces of no thickness: pieces as
    _touching_at_edges finds them (joined across edges of two triangles, paired by _partners across edges of more), closed
    (each of a piece's edges used by an even number of its triangles: test part 2's two needles at x -32.196 are 8 triangles
    written both ways that meet four to an edge within themselves), and of no thickness by _no_thickness. A sheet written
    once each way encloses nothing, so taking it out of the mesh is what sealing it would come to; left in, its edges keep
    3+ triangles, walls skips it (body_of gives it no body), and repair can't close the mesh (test part 2, 2026-12-12)."""
    tris = np.asarray(tris, dtype=np.int64)
    out = np.zeros(len(tris), bool)
    if not len(tris):
        return out
    e = np.sort(np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]]), axis=1)
    owner = np.tile(np.arange(len(tris)), 3)
    key = e[:, 0].astype(np.int64) * (len(pts) + 1) + e[:, 1]
    order = np.argsort(key, kind="stable")
    _, start, cnt = np.unique(key[order], return_index=True, return_counts=True)
    flat = _flat_width(pts, tris, floor) if cnt.max(initial=0) > 2 else None
    parent, find = _union_find(len(tris))
    for s0, c in zip(start, cnt):
        ts = owner[order[s0:s0 + c]]
        if c == 2:
            a, b = find(ts[0]), find(ts[1])
            if a != b:
                parent[a] = b
        elif c > 2:
            u, v = e[order[s0]]
            for a, b in _partners(pts, tris, list(ts), u, v, flat):
                a, b = find(a), find(b)
                if a != b:
                    parent[a] = b
    roots = np.array([find(i) for i in range(len(tris))])
    a, b, c = (pts[tris[:, k]] for k in range(3))
    tet = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6
    small = None
    for r in np.unique(roots):
        idx = np.nonzero(roots == r)[0]
        if len(idx) > len(tris) // 2:
            continue                    # (the body itself)
        T = tris[idx]
        k, n = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1), axis=0, return_counts=True)
        if (n % 2).any():
            continue                    # (not closed: an edge used an odd number of times within the piece)
        if small is None:
            small = _floor(pts, tris) if floor is None else floor
        if _no_thickness(pts, T, abs(float(tet[idx].sum())), small):
            out[idx] = True
    return out


def _touching_at_edges(pts, tris):
    e = np.sort(np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]]), axis=1)
    owner = np.tile(np.arange(len(tris)), 3)
    key = e[:, 0].astype(np.int64) * (len(pts) + 1) + e[:, 1]
    order = np.argsort(key, kind="stable")
    _, start, cnt = np.unique(key[order], return_index=True, return_counts=True)
    if cnt.max(initial=0) <= 2 and not THIN_FILE:
        return [tris]

    flat = _flat_width(pts, tris) if cnt.max(initial=0) > 2 else None
    parent, find = _union_find(len(tris))

    def join(a, b):
        a, b = find(a), find(b)
        if a != b:
            parent[a] = b

    touching = []
    two = start[cnt == 2]
    if AT_ONCE and cnt.max(initial=0) <= 2 and _one_piece(len(tris), owner[order[two]], owner[order[two + 1]]):
        roots = np.zeros(len(tris), int)
    else:
        for s, c in zip(start, cnt):
            ts = owner[order[s:s + c]]
            if c == 2:
                join(ts[0], ts[1])
            elif c > 2:
                u, v = e[order[s]]
                for a, b in _partners(pts, tris, list(ts), u, v, flat):
                    join(a, b)
                touching.append(ts)
        roots = np.array([find(i) for i in range(len(tris))])

    # keep closed pieces with real volume
    a, b, c = (pts[tris[:, k]] for k in range(3))
    tet = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6
    comps = {}
    for r in np.unique(roots):
        idx = np.nonzero(roots == r)[0]
        comps[r] = (idx, abs(tet[idx].sum()))
    biggest = max(v for _, v in comps.values())
    if THIN_FILE:
        floor = _floor(pts, tris)
        kept = {r: idx for r, (idx, v) in comps.items() if len(idx) >= 4 and not _no_thickness(pts, tris[idx], v, floor)}
        if not touching:
            # (no edge of 3+ triangles: one body, its triangles in the file's order, less the pieces of no thickness)
            if len(kept) == len(comps):
                return [tris]
            keep = np.zeros(len(tris), bool)
            for idx in kept.values():
                keep[idx] = True
            return [tris[keep]] if keep.any() else []
        comps = kept
    else:
        comps = {r: idx for r, (idx, v) in comps.items() if len(idx) >= 4 and v > 1e-6 * biggest}

    # bodies that meet at an edge must not be sewn together: colour them apart
    clash = {r: set() for r in comps}
    for ts in touching:
        rs = {roots[t] for t in ts} & comps.keys()
        for r in rs:
            clash[r] |= rs - {r}
    colour = {}
    for r in sorted(comps, key=lambda r: -len(comps[r])):
        used = {colour[q] for q in clash[r] if q in colour}
        colour[r] = next(k for k in range(len(comps)) if k not in used)
    groups = [np.concatenate([comps[r] for r in comps if colour[r] == k])
              for k in sorted(set(colour.values()))]
    return [tris[g] for g in groups]
