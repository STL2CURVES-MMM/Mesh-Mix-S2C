# Modified 2026-12-27 last: the triangles' curvature stands on its own
# (_bent), and cut_off sums the volume flat triangles cut off a curved shape. sag's answers are the same.
# casesag.py: new 2026-12-27: the case's own reading of how
# coarse a mesh is, in both directions of a curve. Used by kinds._chords with DESIGN_CASE_SAG=1, off by default.
# Modified 2026-12-27 later: the fifth form, on the shape operator of a triangle, in place of the largest bend across.
# Modified 2026-12-27 later still: the sixth form, which asks how far a flat turns round the axis of its curve (_round_the_axis).
# Modified 2026-12-27, night: sag can hand on how many sides each full round has (rounds), for the sentence the user reads; the reading itself is unchanged.
"""How far a mesh's flat triangles stand off the curve they stand for (the sag), read for the case alone: for the map and for what the
user is told. No limit of the engine hangs on it; those keep fidelity.chord_stats, against which they were set.

chord_stats takes the sag across one edge: height x bend / 8. On a cylinder's strip that is the whole of it. A ball bends in two
directions at once, and one edge gives half of it on a square cell and 3/8 on an even triangle.

THE METHOD. A flat triangle whose corners lie on a smooth surface stands off it, at an edge's middle, by 1/8 II(e, e), and at its own
middle by 1/18 of the sum of II(e, e) over its three edges e; II is the surface's curvature there (its second fundamental form). II
on a triangle is built from the turns across its edges (the triangle's shape operator, Grinspun, Gingold, Reisman and Zorin,
"Computing discrete shape operators on general meshes", 2006): the sum over the edges of turn x length / (2 x area) x (n, e)^2, n
being the direction square to the edge in the triangle's plane, the turn counted with its sign. That is exact on a cylinder's strip,
a ball's square cell and an even triangle alike, and on a saddle the two directions don't add. The reading is the 95th percentile
by area of the larger of the two distances, over the triangles that curve at all.

Which turns count, each for a reason of geometry:
  - a bend must be part of a curve (fidelity._bend_continues);
  - a facet over LIKE times as wide as the one it meets across a bend is a flat beside the curve, not a piece of it;
  - between two triangles of a curve a turn under a degree counts too: a fine or uneven mesh has many;
  - a bend at the end of a long facet that no bend about nearly the same axis (SECOND_DEG) follows across it is where the surface
    ends (the mitre of two fillets), not a bend of the facet's own length;
  - a facet's width is taken over the triangles facing the same way only: a fillet's first ring hangs together as if it were flat;
  - a bend of at most 40 degrees can still be a turn of 90 round the curve's own axis: the sides of a low pyramid face nearly the same
    way. What counts is the turn round that axis, as on a prism, where the two are one number (_round_the_axis);
  - a lone triangle that meets all three neighbours at 35.264 degrees is the corner of a box cut off by three equal chamfers.

What no reading can do: a designed prism of nine sides or more and a round meshed with as many sides are the same triangles
. It is called coarse here, as before. Known to be left: small pieces of a ball or an ellipsoid read about a tenth low, since
their outer triangles have no neighbour across the rim to show the bend that way.

Scored against the designs, wrong side of the tolerance: 1 of the 204 known shapes, the
twelve-sided bar (chord_stats 16), and 2 of 440 made meshes it had not seen (chord_stats 79); nine in ten read within a tenth."""
import numpy as np

from mmm import fidelity

SECOND_DEG = 30.0       # degrees: half the 60 between the directions of an even triangle, so that a turn belongs to one direction only
LIKE = 3.0              # widths within this factor either way are alike (fidelity.FLAT_LIKE says the same of areas)
MANY = 200              # triangles of a facet looked at for its width: one of more is a flat, and what it has shown by then is enough
BEND = (1.0, 40.0)      # degrees: the bends that can be curvature, chord_stats' own
LEAST = 1e-7            # radians: the least turn told from none (the rounding of an arc cosine near 1 is 1.5e-8)
CORNER = float(np.degrees(np.arccos(np.sqrt(2 / 3))))      # degrees: a chamfer's flat to the corner's triangle, 35.264
CORNER_TOL = 0.05       # degrees
ROUND = 360 / 8.5       # degrees round the axis: over this a curve would have eight sides or fewer all round, as a prism's bend over BEND's 40
WHOLE = 300.0           # degrees: a row that closes on itself has turned a whole 360; less than this and it closed by something else
SIDES = 16              # neighbours of a facet looked at for that: one of more is a flat with other things round it


def _facet_widths(P, N, A, t, fac, size, at, along, length):
    """For each edge, how wide the flat facet on one side is: the farthest of its corners from the edge's line, over the triangles
    that face the way t does. t: that side's triangle; at, along, length: the edge's one end, direction and length."""
    order = np.argsort(fac, kind="stable")
    start = np.searchsorted(fac[order], np.arange(len(size)))
    w = 2 * A[t] / length
    inward = np.cross(N[t], along)
    inward *= np.sign(((P[t].mean(1) - at) * inward).sum(1))[:, None]
    level = np.cos(np.radians(fidelity.FACET_DEG))
    for q in range(min(int(size[fac[t]].max()), MANY + 1) if len(t) else 0):
        k = np.nonzero(size[fac[t]] > q)[0]
        z = order[start[fac[t[k]]] + q]
        same = (N[z] * N[t[k]]).sum(1) > level
        k, z = k[same], z[same]
        w[k] = np.maximum(w[k], ((P[z] - at[k][:, None]) * inward[k][:, None]).sum(2).max(1))
    return w


def _full_rounds(row, side, a, b, turn):
    """How many sides each full round has: a row of facets that closes on itself, one bend to each facet and nearly a whole turn in all
    (an arc of a few strips, a fillet, has a facet more than bends). row, side: a bend's row and which side it is; a, b: the two facets
    of each side; turn: each row's mean turn."""
    pair = np.unique(np.c_[row, side], axis=0)
    bends = np.bincount(pair[:, 0], minlength=len(turn))
    ends = np.unique(np.c_[np.tile(pair[:, 0], 2), np.r_[a[pair[:, 1]], b[pair[:, 1]]]], axis=0)
    facets = np.bincount(ends[:, 0], minlength=len(turn))
    return facets[(bends > 0) & (bends == facets) & (bends * turn > np.radians(WHOLE))].tolist()


def _round_the_axis(N, A, f, g, D, turn, bent, fac, C, M, E, rounds=None):
    """Which of the bent edges turn too far round the axis of their curve to be one (True: no curve), and which lone triangles are the
    whole side of a pointed cone (True).

    Three facets in a row face along a circle on the sphere of directions, and the curve's axis is the middle of it: the facings of a
    cylinder's strips lie on a great circle, a cone's or a pyramid's on a small one. The turn is measured round that circle. The three
    are the facet, its neighbour across the bend, and the neighbour across the side that runs nearest to the same way, if each of the
    two sides is the other's nearest. A side bent by more than BEND's 40 degrees is taken only where the facet has no other: the wall
    under a pyramid is no part of what turns. Nor is a side that bends the other way: the rim of a dimple is a ridge, its sides meet in
    valleys. And the facet has to lie between the two sides (C: the triangles' centres, M: the edges' middles): the flat round a dimple
    has rims that run the same way, but the hole lies between them. A bend that goes on at neither of its facets, into one of the same way
    and of 40 degrees at most, is no curve's. The sides that follow each other so are one row, and a row is judged by its mean turn:
    a pyramid with its top off the middle has narrow sides and wide ones, 360 degrees in all. Asked of strips only: where a lone
    triangle bends the same way on all three sides the surface curves two ways, its facings lie on no such circle, and nothing of that
    patch is taken out."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    out, cone = np.zeros(len(f), bool), np.zeros(len(N), bool)
    nf = int(fac.max()) + 1
    side = np.nonzero((turn > np.radians(BEND[0])) & (fac[f] != fac[g]))[0]
    a, b = np.minimum(fac[f[side]], fac[g[side]]), np.maximum(fac[f[side]], fac[g[side]])
    _, first, which = np.unique(a * nf + b, return_index=True, return_inverse=True)      # (one side for each two facets that meet)
    a, b, along = a[first], b[first], D[side[first]] / np.linalg.norm(D[side[first]], axis=1)[:, None]
    of = np.full(len(f), -1)
    of[side] = which
    on = np.zeros(len(a), bool)
    on[of[bent & (of >= 0)]] = True
    _, patch = connected_components(coo_matrix((np.ones(int(on.sum()), np.int8), (a[on], b[on])), shape=(nf, nf)), directed=False)
    bends = np.bincount(np.r_[a[on], b[on]], minlength=nf)
    valley = np.zeros(len(a), bool)
    valley[which] = (N[f[side]] * (C[g[side]] - C[f[side]])).sum(1) > 0
    v = np.bincount(np.r_[a[on], b[on]], np.tile(valley[on], 2), minlength=nf)
    both_ways = np.zeros(int(patch.max()) + 1, bool)
    both_ways[patch[(np.bincount(fac, minlength=nf) == 1) & (bends >= 3) & ((v == 0) | (v == bends))]] = True
    FN = np.zeros((nf, 3))
    np.add.at(FN, fac, N * A[:, None])
    FN /= np.maximum(np.linalg.norm(FN, axis=1), 1e-300)[:, None]
    # (where each side lies, and which way is out of the facet across it)
    n = np.bincount(which)[which][:, None]
    mid, out_a, out_b = (np.zeros((len(a), 3)) for _ in range(3))
    np.add.at(mid, which, M[side] / n)
    np.add.at(out_a, which, M[side] - C[np.where(fac[f[side]] == a[which], f[side], g[side])])
    np.add.at(out_b, which, M[side] - C[np.where(fac[f[side]] == a[which], g[side], f[side])])
    away = np.concatenate([out_a, out_b])
    away -= (away * np.tile(along, (2, 1))).sum(1)[:, None] * np.tile(along, (2, 1))
    # every facet's sides beside each other
    me, other, s = np.r_[a, b], np.r_[b, a], np.tile(np.arange(len(a)), 2)
    many = np.bincount(me, minlength=nf)
    k = (bends[me] > 0) & ~both_ways[patch[me]] & (many[me] <= SIDES)
    me, other, s, away = me[k], other[k], s[k], away[k]
    o = np.argsort(me, kind="stable")
    me, other, s, away = me[o], other[o], s[o], away[o]
    if not len(me):
        return out, cone
    sharp = np.zeros(len(a))
    np.maximum.at(sharp, which, turn[side])
    sharp = 2.0 * (sharp > np.radians(BEND[1]))
    near, mate = np.full(len(me), -9.0), np.full(len(me), -1)
    for q in range(1, SIDES):
        i = np.nonzero(me[q:] == me[:-q])[0]
        if not len(i):
            break
        c = np.abs((along[s[i]] * along[s[i + q]]).sum(1))
        for x, y in ((i, i + q), (i + q, i)):
            c1 = c - np.maximum(sharp[s[y]], 2.0 * (valley[s[x]] != valley[s[y]]))
            w = (c1 > near[x] + 1e-6) & (((mid[s[x]] - mid[s[y]]) * away[x]).sum(1) > 0) & (((mid[s[y]] - mid[s[x]]) * away[y]).sum(1) > 0)
            near[x[w]], mate[x[w]] = c1[w], y[w]
    spare = np.maximum(sharp[s[mate]], 2.0 * (valley[s] != valley[s[mate]]))
    near = np.where(mate >= 0, near + spare, near)
    i = np.nonzero((mate >= 0) & on[s])[0]
    i = i[near[mate[i]] <= near[i] + 1e-6]
    n0, n1, n2 = FN[other[i]], FN[me[i]], FN[other[mate[i]]]
    axis = np.cross(n1 - n0, n2 - n1)
    size = np.linalg.norm(axis, axis=1)
    ok = size > 1e-9
    axis = axis[ok] / size[ok][:, None]
    flat = [n - (n * axis).sum(1)[:, None] * axis for n in (n0[ok], n1[ok])]
    cos = (flat[0] * flat[1]).sum(1) / np.maximum(np.linalg.norm(flat[0], axis=1) * np.linalg.norm(flat[1], axis=1), 1e-300)
    lost = on & ~both_ways[patch[a]]
    lost[s[i[spare[i] == 0]]] = False
    i, round_ = i[ok], np.arccos(np.clip(cos, -1, 1))
    _, row = connected_components(coo_matrix((np.ones(len(i), np.int8), (s[i], s[mate[i]])), shape=(len(a), len(a))), directed=False)
    n = np.bincount(row[s[i]], minlength=int(row.max()) + 1)
    whole = np.bincount(row[s[i]], round_, minlength=len(n))
    if rounds is not None and len(i):
        rounds += _full_rounds(row[s[i]], s[i], a, b, whole / np.maximum(n, 1))
    bad = (whole > np.radians(ROUND) * n)[row] & (n > 0)[row]
    out[side] = (bad | lost)[which]
    # (a lone triangle with two such sides and no bend on the third runs to the cone's point, if its neighbours run to the same one: on a
    # tube between rings of unequal corners such triangles point up and down in turn)
    j = i[on[s[mate[i]]]]
    point = np.full(nf, -1)
    ends = E[side[first[s[j]]]]
    two = (np.bincount(me[j], minlength=nf) == 2) & (bends == 2) & (np.bincount(fac, minlength=nf) == 1)
    k = np.nonzero(two[me[j]])[0]
    if len(k):
        k = k[np.argsort(me[j[k]], kind="stable")].reshape(-1, 2)
        x, y = ends[k[:, 0]], ends[k[:, 1]]
        point[me[j[k[:, 0]]]] = np.where((x[:, 0] == y[:, 0]) | (x[:, 0] == y[:, 1]), x[:, 0], x[:, 1])
        p, q = point[me[j]], point[other[j]]
        alike = np.bincount(me[j], (p >= 0) & (p == q), minlength=nf)
        differ = np.bincount(me[j], (p >= 0) & (q >= 0) & (p != q), minlength=nf)
        cone[:] = ((alike > 0) & (differ == 0))[fac]
    return out, cone


def _ends_alike(f, g, D, L, ends, nt):
    """The triangles alone in their facet whose long way ends in a bend (ends: its direction, 0 where none) as a true surface's do:
    the neighbour across a side ends in such a bend about nearly the same axis. On a ball's slivers it does, at a mitre not."""
    near = np.cos(np.radians(SECOND_DEG))
    k = (np.abs((ends[f] * ends[g]).sum(1)) > near) & (np.abs((ends[f] * D).sum(1)) < near * L)      # (not across the end itself)
    ok = np.zeros(nt, bool)
    ok[f[k]] = ok[g[k]] = True
    return ok


def _bent(V, F, rounds=None):
    """The curvature of every triangle: (II(e, e) over its three edges e, signed: a hollow counts against a bulge; the areas; the number of
    bends it was read from), or None where nothing curves. rounds: a list that gets the number of sides of each full round."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    V, F = np.asarray(V, float), np.asarray(F, int)
    if not len(F):
        return None
    P = V[F]
    N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    A = np.linalg.norm(N, axis=1)
    N /= np.maximum(A, 1e-300)[:, None]
    A /= 2
    nt = len(F)
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
    tri = np.tile(np.arange(nt), 3)
    o = np.lexsort((E[:, 1], E[:, 0]))
    E, tri = E[o], tri[o]
    s = np.nonzero((E[1:] == E[:-1]).all(1))[0]
    f, g, E = tri[s], tri[s + 1], E[s]
    D = V[E[:, 1]] - V[E[:, 0]]
    L = np.linalg.norm(D, axis=1)
    k = L > 0
    f, g, E, D, L = f[k], g[k], E[k], D[k], L[k]
    if not len(f):
        return None
    tiny = A < 1e-10 * float((np.ptp(V[np.unique(F)], axis=0) ** 2).sum())
    turn = np.arccos(np.clip((N[f] * N[g]).sum(1), -1, 1))
    flat = turn < np.radians(fidelity.FACET_DEG)
    _, fac = connected_components(coo_matrix((np.ones(int(flat.sum()), np.int8), (f[flat], g[flat])), shape=(nt, nt)), directed=False)
    size = np.bincount(fac)
    at35 = np.abs(np.degrees(turn) - CORNER) < CORNER_TOL
    corner = (np.bincount(f[at35], minlength=nt) + np.bincount(g[at35], minlength=nt) == 3) & (size[fac] == 1)
    sound = ~tiny[f] & ~tiny[g] & ~corner[f] & ~corner[g]
    bent = (turn > np.radians(BEND[0])) & (turn < np.radians(BEND[1])) & sound
    bent &= fidelity._bend_continues(N, A, f, g, turn, bent)
    cone = np.zeros(nt, bool)
    if bent.any():
        flats, cone = _round_the_axis(N, A, f, g, D, turn, bent, fac, P.mean(1), (V[E[:, 0]] + V[E[:, 1]]) / 2, E, rounds)
        bent &= ~flats
    j = np.nonzero(bent)[0]
    if not len(j):
        return None

    def widths(j):
        return [_facet_widths(P, N, A, t[j], fac, size, V[E[j, 0]], D[j] / L[j][:, None], L[j]) for t in (f, g)]

    wf, wg = widths(j)
    # the curve's triangles, and the small turns between two of them
    part = np.zeros(nt, bool)
    part[f[j[wf <= LIKE * wg]]] = part[g[j[wg <= LIKE * wf]]] = True
    small = np.nonzero(part[f] & part[g] & (turn > LEAST) & (turn <= np.radians(BEND[0])) & sound)[0]
    on = np.r_[fidelity._bend_continues(N, A, f, g, turn, bent, within=SECOND_DEG)[j], np.ones(len(small), bool)]
    ws = widths(small)
    j, wf, wg = np.r_[j, small], np.r_[wf, ws[0]], np.r_[wg, ws[1]]
    # the bends at the ends of long facets
    least = np.full(len(size), np.inf)
    np.minimum.at(least, fac[f[j]], wf)
    np.minimum.at(least, fac[g[j]], wg)
    ends = np.zeros((nt, 3))
    for t, mine in ((f[j], wf), (g[j], wg)):
        k = mine > LIKE * least[fac[t]]
        ends[t[k]] = (D[j] / L[j][:, None])[k]
    alike = _ends_alike(f, g, D, L, ends, nt)
    f, g, L, turn, along = f[j], g[j], L[j], turn[j], D[j] / L[j][:, None]
    mid = P.mean(1)
    turn = np.where(((mid[g] - mid[f]) * N[f]).sum(1) > 0, -turn, turn)      # (a hollow bend counts against a round one)
    # II(e, e) for each triangle's three edges e, summed straight from the bends
    e = np.roll(P, -1, axis=1) - P
    II = np.zeros((nt, 3))
    for t, mine, other in ((f, wf, wg), (g, wg, wf)):
        k = part[t] & (mine <= LIKE * other) & ((on & (alike[t] | (size[fac[t]] > 1))) | (mine <= LIKE * least[fac[t]]))
        u = t[k]
        n = np.cross(N[u], along[k])
        np.add.at(II, u, (turn[k] * L[k] / (2 * A[u]))[:, None] * (e[u] * n[:, None]).sum(2) ** 2)
    # (II is the triangle's mean. On one that runs to a cone's point the curvature grows towards the point, as 1 over the distance to it, and
    # its mean by area is twice that at the foot, where the triangle stands off most)
    II[cone] /= 2
    return II, A, len(j)


def sag(V, F, rounds=None):
    """The typical sag of the mesh's curved places, in the mesh's units (the 95th percentile by area), and the number of bends it
    was read from: (0.0, 0) where nothing curves. rounds: a list that gets the number of sides of each full round."""
    got = _bent(V, F, rounds)
    if got is None:
        return 0.0, 0
    II, A, n = got
    off = np.maximum(np.abs(II).max(1) / 8, np.abs(II.sum(1)) / 18)
    curved = off > 0
    if not curved.any():
        return 0.0, 0
    return float(fidelity.weighted_percentile(off[curved], A[curved], 95)), n


def cut_off(V, F):
    """(more, less): the volume between a closed mesh, its triangles facing out, and the surface it stands for, where that lies outside the
    triangles (bulges) and where inside (hollows). Both 0 where nothing curves.

    Over a triangle with its corners on the surface the height is the sum over its corners' pairs of half the product of their weights
    times II along the edge between them, so its mean is 1/24 of the sum of II over the three edges. No limit hangs on it here:
    see stepio.verify_step."""
    got = _bent(V, F)
    if got is None:
        return 0.0, 0.0
    II, A, _ = got
    h = II.sum(1) / 24 * A
    return float(h[h > 0].sum()), float(-h[h < 0].sum())
