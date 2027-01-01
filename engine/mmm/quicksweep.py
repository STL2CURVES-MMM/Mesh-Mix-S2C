# Part of Mesh Mix-S2C, AGPL-3.0. New file 2026-12-29 (DESIGN_SMOOTH_SWEEP and DESIGN_SMOOTH_BORDER, both standing on;
# "0" turns the first and the nets off). smooth.convert_body_smooth calls swept_shell() for each closed shell.
"""
A quick look for plain surfaces on a sculpted model, before Smooth lays its net.

Smooth covers the whole mesh with one net of patches that has no sharp edges, so the flat foot of a vase, or the round
pedestal under a figure, comes out as ragged freeform pieces although the mesh states it exactly. Here those surfaces are
found first and built as what they are; the search the CAD way makes, which can take hours on a sculpture, isn't made.

1. Flats (_flats): the mesh's triangles that lie on one plane to the file's precision, where they are more than a facet of
   the mesh: they stand out from its facets, and do so all the way round (_Mesh.stands). Every quad of a coarse sphere lies
   on a plane too, and on a fine smooth skin many a pair of triangles does by chance.
2. The mesh parted at its sharp edges (_areas): is a part, as a whole, one flat (_flat_areas), or one cylinder, cone, ball or
   ring (_whole) that every corner of it lies on? One that runs smoothly on into the sculpture isn't found.
   The corners alone don't settle it: a flat disc's lie on one circle, and so on countless balls and rings. So the mesh must
   also bend from triangle to triangle about as much as the surface does (BENT).
   A program that thins a mesh moves its corners: a base comes to lie a thousand steps of the file off one plane, and is still
   a base. So an area with a sharp edge all round is a flat too where it stands out far more than its corners stray, and they
   stray by less than NEAR of the tolerance the sculpture is fitted to; but only if its triangles bend both ways (_flat_areas).
   The same holds for a round wall that a mesh program cut: the new corners lie on its flat sides, a little inside the round.
   A round of 16 sides or fewer is left alone: the sides may have been drawn (_few_sides).
3. Nothing found, or less than one freeform cell would cover: the shell is Smooth's, exactly as without this module.
4. Each piece that is left gets a net like Smooth's own that ends at what was found (smoothborder.py; DESIGN_SMOOTH_BORDER).
5. Where no such net can be laid, or it folds back on itself, what was found is locked, and what is left is covered with freeform cells
   (cad.fit_freeform_cells), part by part, so that no cell runs across a sharp edge. The CAD way's own builder makes one shell
   of it (cad.build_cad_shell): the faces meet on shared edges.
6. Where the cells are too many or fail, the net that folds least will do, if one closed net would fold more.

The cells touch along their borders without being tangent there, where Smooth's net runs on smoothly. On calm sculptures
the kink is a tenth of a degree to one degree. The result has to pass the checks Smooth's own has to pass, or the shell is
Smooth's.
"""
import copy
import math
import os

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from . import faults
from .report import NULL

ON = os.environ.get("DESIGN_SMOOTH_SWEEP") == "1"   # (2026-12-29, standing on)
STANDS_OUT = 10.0       # times: a flat that, were it one facet of a round surface, would stand off it this much farther than the mesh's facets stand off theirs; and anything found stands out this much farther than its corners are held (tinier than that, holding them says nothing). (On 7 real and 20 made meshes, 2026-12-29, a drawn flat came to 10.3 at the least, on a coarse foot with a rounded edge, and to 56 with a sharp one; pairs of triangles in line by chance to 0.1)
LOOSE_OUT = 30.0        # times: the same for a surface whose corners were moved, against the facets and against how far its corners stray. (What chance and thinning make came to 22 and 18 at most, bases of thinned sculptures to 116 and 200 and more)
SLIVER = 0.05           # of a rim's length: this much of it may stand out less, where a sliver of a triangle lies along it
SHARP_DEG = 40.0        # an edge this sharp parts the sculpture
FEW = 8                 # triangles: an area smaller than this joins the neighbour it bends least to (a cell's own least: freeform.merge_small_cells)
NEAR = 0.1              # of the tolerance: how far a thinned mesh's corners may stand off the plane of an area with a sharp edge all round. (Made sculptures thinned to a third: 0.07 at most. Smooth's own net stands off by the whole tolerance and more)
ONE_WAY = 0.5           # share: a flat's triangles bend both ways; where this share of their bending and more goes one way, the area is domed. (All of it on a dome; by chance a fifth on 20 edges)
MOST_CORNERS = 2000     # corners of an area the first guess at a cylinder, cone, ball or ring is made on; every corner is asked afterwards
MOST_CELLS = 80         # freeform cells that may be built whatever the mesh's size, and...
CELLS_PER_1000 = 3.5    # ... for each thousand triangles, where that is more. A cell takes 0.3 to 0.5 s to build and a thousand triangles 0.3 s: so the sweep takes a minute at most, or twice what Smooth's net takes on the calmest sculptures (1.2 s a thousand; 2 to 15 s on real ones). A count and not a clock, so that a file comes out the same on every machine. (Measured 2026-12-29)
BENT = 0.5              # share of the turning a round surface asks for from triangle to triangle that the mesh must show. (Three quarters and more on cylinders, cones, balls and rings however they are cut into triangles; none on a flat)
FREE = {"plane": 3, "cylinder": 5, "cone": 6, "sphere": 4, "torus": 7}      # numbers each surface is fixed by; it must hold twice as many corners


class _Mesh:
    """What every step reads: triangles' normals and areas, and each edge with the triangle on either side."""

    def __init__(self, V, F):
        from .meshio import face_normals_areas
        self.V, self.F = V, F
        self.ext = float(np.linalg.norm(np.ptp(V, axis=0)))
        self.fn, self.fa = face_normals_areas(V, F)
        a = F.reshape(-1)
        b = np.roll(F, -1, axis=1).reshape(-1)
        t = np.repeat(np.arange(len(F)), 3)
        lo, hi = np.minimum(a, b), np.maximum(a, b)
        order = np.lexsort((hi, lo))
        self.e, self.t = np.c_[lo, hi][order[::2]], np.c_[t[order[::2]], t[order[1::2]]]    # (a closed mesh: two each)
        self.length = np.linalg.norm(V[self.e[:, 1]] - V[self.e[:, 0]], axis=1)
        self.bend = np.arccos(np.clip(np.einsum("ij,ij->i", self.fn[self.t[:, 0]], self.fn[self.t[:, 1]]), -1, 1))
        # (how far a round surface through both triangles' corners would stand off them: a quarter of their width across
        # the edge, times half the angle between them)
        self.bulge = self.fa[self.t].sum(axis=1) / np.maximum(self.length, 1e-300) * self.bend / 8
        self.soft = self.bend < math.radians(SHARP_DEG)

    def usual(self, apart):
        """How far the mesh's facets usually stand off, over the edges between two of them. (A sharp edge is one of the
        design, or of a break in the sculpture: on a box and a plain round base nearly every edge is one.)"""
        apart = apart & self.soft
        return float(np.median(self.bulge[apart])) if apart.any() else 0.0

    def stands(self, lab):
        """(the area of each piece (lab: each triangle's, 0 to n - 1); how far it stands out: were it one facet of a round
        surface, how far that surface would stand off it, by the bend at the part of its rim that bends least; infinite
        where it has no rim). A quarter of its width times half the angle, the width being four areas by the rim's length: a
        disc's own, and twice a strip's."""
        n = int(lab.max()) + 1
        a, b = lab[self.t[:, 0]], lab[self.t[:, 1]]
        apart = np.flatnonzero(a != b)
        area = np.bincount(lab, weights=self.fa, minlength=n)
        piece, edge = np.r_[a[apart], b[apart]], np.r_[apart, apart]
        order = np.lexsort((self.bend[edge], piece))
        piece, edge = piece[order], edge[order]
        around = np.bincount(piece, weights=self.length[edge], minlength=n)
        upto = np.cumsum(self.length[edge])
        before = np.r_[0.0, np.cumsum(around)[:-1]]
        past = upto - before[piece] >= SLIVER * around[piece]
        least = np.full(n, np.inf)
        k = np.flatnonzero(past)
        k = k[np.r_[True, piece[k][1:] != piece[k][:-1]]] if len(k) else k
        least[piece[k]] = (area[piece[k]] / np.maximum(around[piece[k]], 1e-300)) * self.bend[edge[k]] / 2
        return area, least


def _groups(key, ids):
    """ids parted by key: {key: ids}, in order."""
    order = np.argsort(key, kind="stable")
    k, ids = key[order], ids[order]
    cut = np.flatnonzero(np.diff(k)) + 1
    return dict(zip(k[np.r_[0, cut]].tolist(), np.split(ids, cut))) if len(k) else {}


def _plane(P, up):
    """(unit normal on up's side, the middle, the farthest corner's distance) of the plane nearest to P."""
    c = P.mean(axis=0)
    w = np.linalg.svd(P - c, full_matrices=False)[2][2]
    w = w if w @ up > 0 else -w
    return w, c, float(np.abs((P - c) @ w).max())


def _limit(V, F):
    """How near a surface corners must lie to be stated on it: the file's own limit."""
    from . import precision
    return float(precision.of_mesh(V, F, [], name="a quick sweep").limit_j())


def _flats(m, topo, lim, tol):
    """[(unit normal, a point, triangles)] of the flats that are more than facets, the largest first.

    Is a flat more than a facet of the mesh? Were it a facet of a round surface, that surface would bulge over it by a
    quarter of its width times half the angle at its rim. That must come to STANDS_OUT times what is usual on this mesh, all
    the way round. Where a part of its rim is no sharp edge, the flat may go on there in the bend of the facets beside it, as
    the cap of a dome does, a strip of a round wall, or any triangle of the sculpture that touches a sharp edge: it must
    stand out from those facets too. The foot of a vase with a rounded edge does, by its width."""
    from .planar import planar_regions
    lab, _ = planar_regions(m.V, m.F, topo, m.fn, m.fa, max(min(0.05 * tol, 2e-6 * m.ext), 1e-9))
    lab = np.asarray(lab)
    n = int(lab.max()) + 1
    A, B = lab[m.t[:, 0]], lab[m.t[:, 1]]
    apart = A != B                          # (an edge between two facets, not one inside a flat)
    if not apart.any():
        return []
    usual = m.usual(apart)
    area, stands = m.stands(lab)
    soft = np.zeros(n, bool)
    soft[A[apart & m.soft]] = soft[B[apart & m.soft]] = True
    many = np.bincount(lab, minlength=n) > 1        # (one triangle holds three corners, as any plane does)
    order = np.argsort(lab, kind="stable")
    start = np.r_[0, np.cumsum(np.bincount(lab, minlength=n))]
    beside = np.flatnonzero(apart & m.soft)
    by_facet = {}
    out = []
    for k in np.flatnonzero(many & (stands > STANDS_OUT * max(lim, usual))):
        if soft[k]:
            if not by_facet:
                for i in beside.tolist():
                    by_facet.setdefault(int(A[i]), []).append(i)
                    by_facet.setdefault(int(B[i]), []).append(i)
            rim = by_facet.get(int(k), ())
            next_ = {int(B[i] if A[i] == k else A[i]) for i in rim}
            theirs = [m.bulge[j] for q in next_ for j in by_facet.get(q, ()) if A[j] != k and B[j] != k]
            if theirs and stands[k] <= STANDS_OUT * float(np.median(theirs)):
                continue
        tris = order[start[k]:start[k + 1]]
        w, c, off = _plane(m.V[np.unique(m.F[tris])], m.fn[tris[0]])
        if off <= lim:
            out.append((w, c, tris))
    return sorted(out, key=lambda x: -float(area[lab[x[2][0]]]))


def _flat_areas(m, lim, near):
    """[(unit normal, a point, triangles)] of the areas with a sharp edge all round that are flat. Every corner lies on one
    plane to the file's precision, and there are twice as many as fix a plane, or it stands out from the mesh's facets; or
    every corner lies within `near` of one, the area stands out far more (LOOSE_OUT) than a facet and than its corners stray,
    and nothing says that it is domed on purpose."""
    areas = _areas(m, np.ones(len(m.F), bool), few=0)
    lab = np.empty(len(m.F), np.int64)
    for i, tris in enumerate(areas):
        lab[tris] = i
    n = len(areas)
    size, stands = m.stands(lab)
    usual = m.usual(m.bend > 1e-6)
    up = np.stack([np.bincount(lab, weights=m.fn[:, k] * m.fa, minlength=n) for k in range(3)], axis=1)
    # (which way it bends inside: outward where the next triangle lies below the plane of the first)
    t = m.t[lab[m.t[:, 0]] == lab[m.t[:, 1]]]
    much = (m.bend * m.length)[lab[m.t[:, 0]] == lab[m.t[:, 1]]]
    mid = m.V[m.F].mean(axis=1)
    out = np.einsum("ij,ij->i", mid[t[:, 1]] - mid[t[:, 0]], m.fn[t[:, 0]]) < 0
    one_way = np.abs(np.bincount(lab[t[:, 0]], weights=np.where(out, much, -much), minlength=n))
    many = np.array([len(x) for x in areas])
    loose = (stands > LOOSE_OUT * usual) & (one_way <= ONE_WAY * np.bincount(lab[t[:, 0]], weights=much, minlength=n))
    flats = []
    for i in np.flatnonzero((np.linalg.norm(up, axis=1) > 0.99 * size) & (many > 1) & (stands > STANDS_OUT * lim)):
        ids = np.unique(m.F[areas[i]])
        w, c, off = _plane(m.V[ids], up[i])
        if off <= lim:
            if len(ids) >= 2 * FREE["plane"] or stands[i] > STANDS_OUT * usual:
                flats.append((w, c, areas[i]))
        elif loose[i] and off <= near and stands[i] > LOOSE_OUT * off:
            flats.append((w, c, areas[i]))
    return flats


def _areas(m, free, few=FEW):
    """The free triangles parted at the sharp edges: [triangles], none smaller than `few` where it has a neighbour to join."""
    both = free[m.t[:, 0]] & free[m.t[:, 1]]
    soft = both & m.soft
    t = m.t[soft]
    n = len(m.F)
    lab = connected_components(coo_matrix((np.ones(len(t)), (t[:, 0], t[:, 1])), shape=(n, n)), directed=False)[1]
    count = np.bincount(lab, weights=free).tolist()
    into = list(range(len(count)))

    def end(a):
        while into[a] != a:
            into[a] = into[into[a]]
            a = into[a]
        return a
    hard = np.flatnonzero(both & ~soft) if few else ()
    for i in hard[np.argsort(m.bend[hard], kind="stable")] if len(hard) else ():
        a, b = end(lab[m.t[i, 0]]), end(lab[m.t[i, 1]])
        if a != b and min(count[a], count[b]) < few:
            if count[a] < count[b]:
                a, b = b, a
            into[b] = a
            count[a] += count[b]
    lab = np.array([end(a) for a in range(len(into))])[lab]
    ids = np.flatnonzero(free)
    order = ids[np.argsort(lab[ids], kind="stable")]
    return np.split(order, np.flatnonzero(np.diff(lab[order])) + 1) if len(order) else []


def _whole(m, tris, inside, held):
    """The one cylinder, cone, ball or ring that every corner of these triangles lies on; or None. inside: the edges between
    two of them. held(how far the farthest corner strays): is that near enough here?"""
    from .fitting import Cone, Cylinder, Sphere, Torus
    ids = np.unique(m.F[tris])
    P = m.V[ids]
    if len(P) < 2 * FREE["sphere"] or not m.soft[inside].all():      # (a sharp edge inside: scraps joined to it, or a box)
        return None
    ext = m.ext
    pick = tris if len(tris) <= MOST_CORNERS else tris[np.linspace(0, len(tris) - 1, MOST_CORNERS).astype(int)]
    Q, N = m.V[m.F[pick]].mean(axis=1), m.fn[pick]
    C = m.V[m.F[pick]].reshape(-1, 3)
    for cls in (Cylinder, Cone, Sphere, Torus):
        if len(P) < FREE[cls.kind]:
            continue
        try:
            s = cls.fit(C, np.repeat(N, 3, axis=0), ext=ext)
            if s is None or s.degenerate(ext) or np.abs(s.distance(C)).max() > 1e-3 * ext:
                continue
            off = np.abs(s.distance(P)).max()
            if hasattr(s, "refit"):       # (the first guess came from a share of the corners)
                again = s.refit(P)
                if again is not None and np.abs(again.distance(P)).max() < off:
                    s, off = again, np.abs(again.distance(P)).max()
            if held(off) and (np.abs(np.einsum("ij,ij->i", s.normal(Q), N)) > 0.5).all() and _bends_as(m, inside, s):
                # (too few corners to be sure of this one: then none of the later ones either. A tip of eight sides is a cone
                # by nine corners, and those lie on a ball as well)
                return s if len(P) >= 2 * FREE[cls.kind] else None
        except (ValueError, np.linalg.LinAlgError, FloatingPointError):
            continue
    return None


def _bends_as(m, inside, s):
    """Does the mesh turn, from triangle to triangle, about as much as the surface does between their middles?"""
    if not len(inside):
        return False
    t = m.t[inside]
    a, b = (s.normal(m.V[m.F[t[:, k]]].mean(axis=1)) for k in (0, 1))
    asked = np.arccos(np.clip(np.einsum("ij,ij->i", a, b), -1, 1))
    return float(m.bend[inside].sum()) >= BENT * float(asked.sum())


def _few_sides(m, inside, s):
    """Is this round one of so few flat sides that they may have been drawn? (kinds.SIDES, where the CAD way tells the user that it made such a round true. A mesh can't say
    which it was. Here nothing is lost by leaving it to the smooth surfaces: they follow the sides as they are.) By how far the mesh turns from one side to the next."""
    from mms2c.kinds import SIDES
    turn = m.bend[inside]
    if s.kind in ("cylinder", "cone"):      # (about the axis: a cone's sides lean, and bend by less than they turn)
        n = m.fn[m.t[inside]]
        n = n - (n @ s.d)[..., None] * s.d
        n /= np.maximum(np.linalg.norm(n, axis=2), 1e-300)[..., None]
        turn = np.arccos(np.clip(np.einsum("ij,ij->i", n[:, 0], n[:, 1]), -1, 1))
    turn = turn[turn > 1e-3]
    return len(turn) > 0 and float(np.median(turn)) > 2 * math.pi / (SIDES[1] + 0.5)


def find(V, F, topo, tol, most=math.inf):
    """(what is found: [(surface, triangles)], what is left: [triangles of each area]) of a closed mesh. It stops asking as
    soon as more than `most` areas are left: each of them needs a freeform surface at least. Finds that cover less than one
    of `most` equal shares of the mesh are dropped."""
    from .fitting import Plane
    m = _Mesh(V, F)
    lim = _limit(V, F)
    found = []
    free = np.ones(len(F), bool)
    # (first the flats with a sharp edge all round, whole: a thinned one holds exact flats of a few triangles each)
    for n, c, tris in _flat_areas(m, lim, NEAR * tol):
        found.append((Plane(c, n), tris))
        free[tris] = False
    for n, c, tris in _flats(m, topo, lim, tol):
        if not free[tris].all():
            continue
        found.append((Plane(c, n), tris))
        free[tris] = False
    rest = []
    areas = _areas(m, free)
    lab = np.full(len(F), len(areas), np.int64)
    for i, tris in enumerate(areas):
        lab[tris] = i
    same = np.flatnonzero(lab[m.t[:, 0]] == lab[m.t[:, 1]])
    inside = _groups(lab[m.t[same, 0]], same)
    stands, usual, near = m.stands(lab)[1], m.usual(m.bend > 1e-6), NEAR * tol
    for i, tris in enumerate(areas):
        # (loosely too, by the rule of the thinned flats: a mesh program that cuts a round wall puts the new corners on its
        # sides, a little inside the round)
        far = stands[i]
        s = _whole(m, tris, inside.get(i, ()), lambda off: off <= lim or off <= near and far > LOOSE_OUT * max(usual, off)) if far > STANDS_OUT * lim else None
        if s is not None and not _few_sides(m, inside.get(i, ()), s):
            found.append((s, tris))
        else:
            rest.append(tris)
            if len(rest) > most:
                break
    if found and sum(float(m.fa[t].sum()) for _, t in found) * most < float(m.fa.sum()):
        return [], [np.arange(len(F))]      # (less than one cell would cover, were there as many as are allowed: not worth another way for the whole piece)
    return found, rest


def cover(seg, tris, most=math.inf):
    """The filler: one area of the sculpture (its triangles) in, its freeform regions out, every triangle in one of them; or
    None as soon as it is sure to take more than `most`. The area's border is held by the build, which lays each border
    between two regions once for both. Whatever covers an area better takes the place of this one call."""
    from . import cad
    from .freeform import split_cells
    tris = np.asarray(tris, np.int64)
    # (the mesh's normal at each corner, from this area alone: across a sharp edge it is another surface's)
    N = np.zeros_like(seg.V)
    for k in range(3):
        np.add.at(N, seg.F[tris, k], seg.fn[tris] * seg.fa[tris, None])
    N /= np.maximum(np.linalg.norm(N, axis=1), 1e-300)[:, None]
    cells = _straightened(seg, [c for c, _ in split_cells(seg.V, seg.F, tris, seg.fn, seg.fa, seg.nb)])
    out = []
    for i, c in enumerate(cells):
        got = cad.fit_freeform_cells(seg, c, bow=N, most=most - len(out) - (len(cells) - i - 1))
        if got is None:
            return None
        out += got
    return out


def _straightened(seg, cells):
    """The cells with shorter borders between them: a triangle that shows more of its outline to a neighbouring cell than to
    its own goes over to it, until none does. (The cells are parted triangle by triangle, and their borders came out in
    teeth; a CAD program draws every one of them.) A cell keeps its last triangle, and stays one piece as fit_freeform_cells
    parts it again where it doesn't."""
    lab = np.full(len(seg.F), -1, np.int64)
    for i, c in enumerate(cells):
        lab[c] = i
    count = np.bincount(lab[lab >= 0], minlength=len(cells))
    p = seg.V[seg.F]
    nb = np.asarray(seg.nb)
    # (nb[f, k] lies across the edge from corner k to k + 1)
    length = np.linalg.norm(p - np.roll(p, -1, axis=1), axis=2)
    todo = [int(f) for c in cells for f in c if any(g >= 0 and lab[g] >= 0 and lab[g] != lab[f] for g in nb[f])]
    for _ in range(20 * len(todo) + 1):
        if not todo:
            break
        f = todo.pop()
        own, there = 0.0, {}
        for g, w in zip(nb[f].tolist(), length[f].tolist()):
            if g >= 0 and lab[g] == lab[f]:
                own += w
            elif g >= 0 and lab[g] >= 0:
                there[int(lab[g])] = there.get(int(lab[g]), 0.0) + w
        if there and count[lab[f]] > 1:
            to = max(there, key=there.get)
            if there[to] > own * (1 + 1e-9):
                count[lab[f]] -= 1
                count[to] += 1
                lab[f] = to
                todo += [int(g) for g in nb[f] if g >= 0 and lab[g] >= 0]
    ids = np.flatnonzero(lab >= 0)
    order = ids[np.argsort(lab[ids], kind="stable")]
    return np.split(order, np.flatnonzero(np.diff(lab[order])) + 1)


def _with_cells(shell, seg, found, rest, tol, detail, most, max_faces, report):
    """The shell with freeform cells over what is left between the finds; or None, and the log says why."""
    from OCP.BRep import BRep_Tool
    from . import cad
    if max_faces:
        most = max(min(most, max_faces - len(found)), 0)
    regions = []
    for s, tris in found:
        s.locked = True
        regions.append(cad.Region(s, np.asarray(tris, np.int64), seg.sense_of(s, tris)))
    for i, tris in enumerate(rest):
        cells = cover(seg, tris, most - (len(regions) - len(found)) - (len(rest) - i - 1)) if len(rest) <= most else None
        if cells is None:
            report.log(f"The rest of it would take more than {most} freeform surfaces, and "
                       + (f"no more than {max_faces} faces are asked for" if max_faces else "building them would take too long"))
            return None
        regions += cells
    label = np.full(len(shell.F), -1, np.int64)
    for i, r in enumerate(regions):
        label[r.faces] = i
    if (label < 0).any():
        return None
    seg.regions, seg.label = regions, label
    asm, faces, regions = cad.build_cad_shell(shell, tol, report, detail=detail, seg=seg)
    if asm.failed_regions:
        report.log(f"{len(asm.failed_regions)} of its surfaces couldn't be built")
        return None
    sh = asm.shell_from_faces(faces)
    if not BRep_Tool.IsClosed_s(sh):
        report.log("A face of it is missing")
        return None
    return sh


def swept_shell(shell, tol, detail, report=NULL, max_faces=0, budget=0, good=None, far=None):
    """The shell with its plain surfaces as what they are, or None: none is found, or it can't be made. What is left between
    them is covered, in this order:
    1. with nets of patches that end at them (smoothborder.py, DESIGN_SMOOTH_BORDER; budget: the points one closed net would
       have);
    2. with freeform cells (DESIGN_SMOOTH_SWEEP), where a net can't be laid or folds back on itself;
    3. with the net that folds least, where the cells are too many or fail, and one closed net would fold more.
    good(shell): is it sound, and its volume right? (what the caller asks of any result, so that the next way is tried here.)
    max_faces: the most faces the user asked for, 0 for no limit (the cells keep to it; a net's budget has it in).
    far: a list that gets the mesh's corners the nets leave far (smoothborder.far_corners)."""
    if not shell.closed:
        return None
    from . import cad, smooth, smoothborder
    laid = smoothborder.Laid()

    def one_way(make, what):
        """make()'s shell if it is good, else None; a bug in it ends this way alone."""
        try:
            sh = make()
            if sh is None or good is None or good(sh):
                return sh
            report.log(f"{what} failed the checks")
        except smooth.SmoothError as why:
            report.log(f"{what} didn't work here ({why})")
        except Exception as fault:
            faults.caught(fault)
            report.log(f"{what} didn't work here ({type(fault).__name__}: {fault})")
        return None
    try:
        most = max(MOST_CELLS, int(CELLS_PER_1000 * len(shell.F) / 1000))
        found, rest = find(shell.V, shell.F, shell.topo, tol, most)
        if not found:
            return None
        own = [(copy.deepcopy(s), tris) for s, tris in found]       # (the cells' own: the nets may be asked for again after them)
        kinds = {}
        for s, _ in found:
            kinds[s.kind] = kinds.get(s.kind, 0) + 1
        report.log("Plain surfaces found on this piece: " + ", ".join(f"{n} {k}" for k, n in sorted(kinds.items()))
                   + "; they are built as what they are, and " + ("smooth" if smooth.BORDER else "freeform") + " surfaces between them")
        seg = cad.Segmenter(shell.V, shell.F, shell.topo, tol, report)
        seg.detail = detail
    except Exception as fault:
        faults.caught(fault)
        report.log(f"Building the plain surfaces apart didn't work ({type(fault).__name__}: {fault}), so this piece gets "
                   "smooth surfaces throughout")
        return None
    def with_nets(*folded_too):
        sh, info = smoothborder.net_shell(shell, seg, found, tol, budget, report, laid, *folded_too)
        if far is not None:
            far.append(info["far"])
        return sh
    sh, nets = None, "Smooth surfaces that end at the plain ones"
    if smooth.BORDER:
        sh = one_way(lambda: with_nets(False), nets)
    if sh is None and ON:
        if smooth.BORDER:
            report.log("Freeform surfaces between the plain ones are tried instead")
        sh = one_way(lambda: _with_cells(shell, seg, own, rest, tol, detail, most, max_faces, report), "Freeform surfaces between the plain ones")
    if sh is None and laid.folding:
        sh = one_way(with_nets, nets)
    if sh is None:
        report.log("So this piece gets smooth surfaces throughout, its flats too")
    return sh
