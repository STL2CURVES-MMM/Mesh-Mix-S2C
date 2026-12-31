"""The spot where a freeform face stands farthest off the mesh, found from the points drawn on it by climbing
(DESIGN_NEAR_CLIMB, off by default, 2026-12-30).

A building round measures a face at points drawn at random on its triangles. A freeform face with one of them past the near limit (three
tolerances) is fitted again in the second look (cad._second_look); one without stays as it is. Where only a small spot lies
past that limit, the draw decides: a wall of 45 mm2 on one part stood 0.133 off with a limit of 0.124, over
0.03 mm2, and 63 of 200 draws of its 616 points hit it. The base mended it, the next engine, whose points fell otherwise,
left it, and the file was called poor for it.

The distance to the mesh changes slowly over a face, so a spot no point hits still has points on its flanks. Each drawn point
past the tolerance itself that is the highest among those round it is a start; so are the corners of the face's own triangles, which lie on its outline too, where a
loose edge lets a face stray most (in the thin end of another face of that part 7 of 200 draws had no point at all). From there the search goes up on the
face's own surface, inside its outline: eight neighbours a step away, the highest of them taken while it is higher, else half
the step (Hooke and Jeeves' pattern search, 1961, J. ACM 8, 212-229), from the spacing of the drawn points down to a
fraction of the tolerance. A point on a
triangle that spills over the face's outline is no start: it isn't on the face. Not found: a spot narrower than the points' spacing whose flanks hold no point past
the tolerance. It is a better witness than a draw, not a proof that there is none.

The question is only whether a face stands past a limit. One with a start that does already is not climbed any further: that is most of the work where freeform faces fit badly
(on a loft of 11 faces 4.2 of 6.6 s), and changes no more than the height that is told. The starts of the others are climbed each for itself, in the worker processes where there
are many (roundcores.climbs), with the same answers to the last bit."""
import numpy as np
from scipy.spatial import cKDTree

from . import faults

ROUND = 1.0         # spacings of the drawn points: a start is the highest drawn point within this reach of it
FINEST = 0.25       # tolerances: the climb ends when its step is shorter than this
STEPS_MOST = 200    # a bound on the climb's steps (the longest seen was under 40)
_WAYS = np.array([(1, 0), (-1, 0), (0, 1), (0, -1), (.7071, .7071), (.7071, -.7071), (-.7071, .7071), (-.7071, -.7071)])


class _Skin:
    """A face's surface at (u, v), and whether that lies inside its outline."""

    def __init__(self, face, hair):
        from OCP.BRepAdaptor import BRepAdaptor_Surface
        from OCP.IntTools import IntTools_FClass2d
        self.s = s = BRepAdaptor_Surface(face)
        self.c = IntTools_FClass2d(face, 1e-7)
        self.wide = IntTools_FClass2d(face, max(s.UResolution(hair), s.VResolution(hair)))

    def at(self, u, v):
        return self.s.Value(u, v).Coord()

    def scale(self, u, v):
        """how far (u, v) moves for a unit of length along either of the surface's directions, 0 where it has none"""
        from OCP.gp import gp_Pnt, gp_Vec
        p, a, b = gp_Pnt(), gp_Vec(), gp_Vec()
        self.s.D1(u, v, p, a, b)
        return tuple(1.0 / m if m > 1e-12 else 0.0 for m in (a.Magnitude(), b.Magnitude()))

    def inside(self, u, v, wide=False):
        """wide: or no more than the hair outside it (the triangles' corners on the outline lie to either side of it by their rounding)"""
        from OCP.TopAbs import TopAbs_IN, TopAbs_ON
        from OCP.gp import gp_Pnt2d
        return (self.wide if wide else self.c).Perform(gp_Pnt2d(u, v), False) in (TopAbs_IN, TopAbs_ON)


def starts(P, d, spacing, allow):
    """The drawn points past ``allow`` with none higher within ROUND spacings of them."""
    k = np.nonzero(d > allow)[0]
    if not len(k):
        return k
    pairs = cKDTree(P[k]).query_pairs(ROUND * spacing, output_type="ndarray")
    h, stays = d[k], np.ones(len(k), bool)
    # (of two near each other the lower is none; of two equally high the first counts, so that one of them is kept)
    i, j = pairs[:, 0], pairs[:, 1]
    stays[np.where(h[i] < h[j], i, j)] = False
    return k[stays]


def climb(faces, V, F, UV, owner, area, P, tri, d, distance, allow, settled=None, share=None):
    """The highest spot reached from each start: (face of each, points, distances, nearest mesh triangles).
    settled: (face of each start, points, distances, triangles) -> which starts answer for their face as they stand: all of that face's stay where they are.
    share: up(), done elsewhere: (faces, and the starts to be climbed: face of each, (u, v), step, points, distances, triangles) -> the last three where they end.
    faces: {owner's number: the face as it was meshed}, those to be asked about alone. V, F, UV, owner: their triangles, with (u, v). area: each triangle's.
    P, tri, d: the drawn points, the triangle each was drawn on, its distance to the mesh. distance: points -> (distances, triangles)."""
    of, uv, step, asked = [], [], [], []
    skins = {}
    tris, points = _groups(owner), _groups(owner[tri])
    for fi, face in faces.items():
        mine, own = points(fi), tris(fi)
        if not len(mine):
            continue
        # (a point's (u, v): its place on the triangle it was drawn on, from which it was laid on the surface)
        T = F[tri[mine]]
        nodes = np.unique(F[own])
        q = np.vstack([np.einsum("ij,ijk->ik", _weights(P[mine], *(V[T[:, j]] for j in range(3))), UV[T]), UV[nodes]])
        asked.append((fi, face, mine, nodes, q, float(np.sqrt(area[own].sum() / len(mine)))))
    if not asked:
        return np.zeros(0, np.int64), np.zeros((0, 3)), np.zeros(0), np.zeros(0, np.int64)
    dn = distance(V[np.concatenate([a[3] for a in asked])])[0]
    at = 0
    for fi, face, mine, nodes, q, spacing in asked:
        X, h = np.vstack([P[mine], V[nodes]]), np.r_[d[mine], dn[at:at + len(nodes)]]
        at += len(nodes)
        k = starts(X, h, spacing, allow)
        k = k[np.isfinite(q[k]).all(axis=1)]
        if not len(k):
            continue
        try:
            skins[fi] = skin = _Skin(face, FINEST * allow)
        except Exception as fault:
            faults.caught(fault)
            continue
        # (a face's triangles can spill over its outline, and a point drawn there is no point of the face)
        k = k[[skin.inside(*x, wide=True) for x in q[k].tolist()]]
        of += [fi] * len(k)
        uv += q[k].tolist()
        step += [spacing] * len(k)
    if not of:
        return np.zeros(0, np.int64), np.zeros((0, 3)), np.zeros(0), np.zeros(0, np.int64)
    of, uv, step = np.array(of, np.int64), np.array(uv, float), np.array(step, float)
    here = np.array([skins[f].at(*q) for f, q in zip(of.tolist(), uv.tolist())])
    top, on = distance(here)
    top, on = np.array(top, float), np.array(on, np.int64)
    go = np.ones(len(of), bool)
    if settled is not None:
        go = ~np.isin(of, of[np.asarray(settled(of, here, top, on), bool)])
    if go.any():
        rest = of[go], uv[go], step[go], here[go], top[go], on[go]
        here[go], top[go], on[go] = up(skins, *rest, distance, allow) if share is None else share({f: faces[f] for f in np.unique(of[go]).tolist()}, *rest)
    return of, here, top, on


def up(skins, of, uv, step, here, top, on, distance, allow):
    """Each start climbed: (points, distances, triangles) where it ends. skins: {face: its _Skin}. No start's way depends on another's."""
    uv, step, here, top, on = (np.array(x) for x in (uv, step, here, top, on))
    going = np.ones(len(of), bool)
    for _ in range(STEPS_MOST):
        g = np.nonzero(going)[0]
        if not len(g):
            break
        who, to, where = [], [], []
        for i in g.tolist():
            s, (u, v) = skins[int(of[i])], uv[i].tolist()
            a, b = s.scale(u, v)
            for x, y in _WAYS.tolist():
                p = u + x * step[i] * a, v + y * step[i] * b
                if p != (u, v):
                    who.append(i)
                    to.append(p)
                    where.append(s.at(*p))
        rose = np.zeros(len(of), bool)
        if who:
            who, dn = np.array(who), distance(np.array(where))
            for j in np.argsort(-np.asarray(dn[0]), kind="stable").tolist():
                i = who[j]
                # (whether it lies on the face is asked last, of the highest alone: a classifier takes six times as long as a distance)
                if not rose[i] and dn[0][j] > top[i] and skins[int(of[i])].inside(*to[j]):
                    rose[i], top[i], on[i], uv[i], here[i] = True, dn[0][j], dn[1][j], to[j], where[j]
        step[g[~rose[g]]] *= 0.5
        going &= step >= FINEST * allow
    return here, top, on


def _groups(owner):
    """key -> the places of owner that hold it, in order"""
    order = np.argsort(owner, kind="stable")
    sorted_ = owner[order]
    return lambda k: order[np.searchsorted(sorted_, k):np.searchsorted(sorted_, k, side="right")]


def _weights(P, A, B, C):
    """The corners' shares of the foot of each point on its triangle's plane, brought into the triangle."""
    e, f, g = B - A, C - A, P - A
    ee, ef, ff, ge, gf = ((x * y).sum(1) for x, y in ((e, e), (e, f), (f, f), (g, e), (g, f)))
    den = np.maximum(ee * ff - ef * ef, 1e-300)
    v, w = (ff * ge - ef * gf) / den, (ee * gf - ef * ge) / den
    W = np.clip(np.stack([1 - v - w, v, w], 1), 0.0, None)
    return W / np.maximum(W.sum(1, keepdims=True), 1e-300)
