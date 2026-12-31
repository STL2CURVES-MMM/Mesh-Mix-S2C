# Modified 2026-12-30 (EFF_BENDING_KEPT, standing on, speed only): the bending energy's matrix is kept for each size of net (_bending_kept).
# Modified 2026-12-26 (with DESIGN_SUM_PIECES=1, standing on): the long product of _bases summed in pieces (longsum.product), so that
# neither the number of threads nor the library's block length changes a digit.
# Modified 2026-12-23 (DESIGN_FIT_EDGE, off by default): the fit's own tests read the limit
# fitedge.limit gives (in freeform.fit: the acceptance test, the outline samples' weights, the hug test), today's FIT_DEV without the switch.
# 2026-12-23 16:44: DESIGN_FIT_EDGE=2 also puts MIN_SPAN, MARGIN_MM and BULGE_MM on the region's edge (fitedge.lengths).
# Modified 2026-12-12 (with DESIGN_FF_RIM=1): points along the outline's long edges hold the surface
# .
# Modified 2026-11-23 (efficiency, Freeform Face agent; with EFF_PROJECT_ONCE=1): approximate measures each try with one projector.
"""
Freeform surfaces: big smooth areas that no cylinder, cone, sphere or torus explains (a
crown that fades out round a bend, the walls of a slot milled along a curve), each as
one B-spline surface cut to the area's outline like any other trimmed patch.

Smooth blends (blends.py) span small areas, each an N-sided patch through its outline.
A big area cut into such patches meets itself along zigzag outlines (runs of mesh
edges), and most of those patches won't fit. Here the whole area gets one surface: a
height field over a simple base (a plane square to the area's mean direction, or for an
area curling further round than that, a cylinder round the axis its normals turn
about), fitted to the mesh corners by penalised least squares (P-splines: Eilers and
Marx, "Flexible smoothing with B-splines and penalties", Statistical Science 1996). The
knots are spaced evenly and refined only until the surface passes within FIT_DEV of
every corner, so a gently curved area gets a light surface (few control points), which
is easier to edit. A CAD export's corners lie on the true surface, so a smooth area fits
to a few ten-thousandths of a millimetre, and an area with a crease in it doesn't fit.
"""
import functools
import math
import os

import numpy as np
import scipy.sparse as sp
from scipy.interpolate import BSpline
from scipy.sparse.linalg import spsolve

from .accuracy import scale
from . import fitedge
from .longsum import product
ACCURACY = scale("freeform")

FIT_DEV = 0.002 * ACCURACY  # mm: the surface passes this close to every mesh corner of its area
GRAPH_DEG = 75          # no facet turned further than this from the base's direction there
CYLINDER_DEG = 30       # a cylinder base: every facet within this of square to the axis
MAX_INTERVALS = 128     # knot intervals along each direction at most
MIN_SPAN = 0.25         # mm: knots no closer than this
SMOOTHING = 1e-7        # penalty weight: only settles the surface where corners are sparse
SAMPLE_WEIGHT = 0.01    # weight of points on the facets between their corners (corners: 1)
LATTICE_MAX = 16        # intervals along a triangle's edge in the even lattice of those points; longer ones go in rows
RIM_WEIGHT = 10.0       # weight of the corners on the area's outline
FF_RIM = __import__("os").environ.get("DESIGN_FF_RIM") == "1"   # points along the outline's long edges too
BENDING_KEPT = os.environ.get("EFF_BENDING_KEPT", "0") == "1"   # speed only (2026-12-30, standing on): see _bending_kept
BENDING_LARGEST = 300   # coefficients: a larger net's matrix is made anew each time (some 0.4 KB a coefficient, 512 nets kept: 60 MB at most)
MARGIN = 0.05           # share of the area's extent (plus MARGIN_MM) the surface reaches past it
MARGIN_MM = 0.5
BULGE_MM = 0.005 * ACCURACY  # between the corners the surface may bow off a facet by L*theta/4 + this


class Freeform:
    """A height field H(u, v) over a base: a plane (u, v along e1, e2, height along d) or
    a cylinder round the axis (o, d) of radius R (u = R x angle from e1, v along d,
    height away from the axis). signed(p) grows along the height, normal(p) with it."""
    kind = "freeform"
    line = circle = None

    def __init__(self, base, o, d, e1, R, tu, tv, C):
        self.base, self.o, self.d, self.e1, self.R = base, o, d, e1, R
        self.e2 = np.cross(d, e1)
        self.tu, self.tv, self.C = tu, tv, C
        self.rim_dev = 0.0      # how far the outline's corners are off the surface (mm)
        self.dev = 0.0          # ...and the farthest corner
        self._surface = None

    def __getstate__(self):
        state = dict(self.__dict__)
        state["_surface"] = None        # (OpenCascade objects don't pickle)
        return state

    def uvh(self, P):
        X = np.atleast_2d(np.asarray(P, float)) - self.o
        if self.base == "plane":
            return X @ self.e1, X @ self.e2, X @ self.d
        z = X @ self.d
        Q = X - np.outer(z, self.d)
        rho = np.linalg.norm(Q, axis=1)
        return self.R * np.arctan2(Q @ self.e2, Q @ self.e1), z, rho - self.R

    def height(self, u, v, du=0, dv=0):
        """H (or its du-th / dv-th derivative) at the parameters."""
        C, tu, tv = self.C, self.tu, self.tv
        for _ in range(du):
            C, tu = _derivative(C, tu)
        for _ in range(dv):
            Ct, tv = _derivative(C.T, tv)
            C = Ct.T
        Bu = _design(np.asarray(u, float), tu, len(tu) - C.shape[0] - 1)
        Bv = _design(np.asarray(v, float), tv, len(tv) - C.shape[1] - 1)
        return np.asarray(Bv.multiply(Bu @ C).sum(axis=1)).ravel()

    def _gradient(self, P):
        """(value of the implicit function, its gradient) at the points."""
        u, v, h = self.uvh(P)
        H, Hu, Hv = self.height(u, v), self.height(u, v, 1), self.height(u, v, 0, 1)
        if self.base == "plane":
            g = self.d[None] - Hu[:, None] * self.e1 - Hv[:, None] * self.e2
            return h - H, g
        X = np.atleast_2d(P) - self.o
        Q = X - np.outer(X @ self.d, self.d)
        rho = np.maximum(np.linalg.norm(Q, axis=1), 1e-12)
        out = Q / rho[:, None]
        around = np.cross(self.d, out)
        # (u is arc length at the base radius: at radius rho it moves R / rho as fast)
        g = out - (Hu * self.R / rho)[:, None] * around - Hv[:, None] * self.d
        return h - H, g

    def signed(self, P):
        f, g = self._gradient(P)
        return f / np.linalg.norm(g, axis=1)

    def normal(self, P):
        _, g = self._gradient(P)
        return g / np.linalg.norm(g, axis=1)[:, None]

    def inside(self, P):
        """Whether each point lies over the surface's own domain (the knots' span, which
        surface() covers): beyond it signed() only extends the spline, and no face built
        on the surface reaches there (merged engine: see merged.OurSurface)."""
        u, v, _ = self.uvh(P)
        return (u >= self.tu[0]) & (u <= self.tu[-1]) & (v >= self.tv[0]) & (v <= self.tv[-1])

    def point(self, u, v):
        u, v = np.asarray(u, float), np.asarray(v, float)
        H = self.height(u, v)
        if self.base == "plane":
            return self.o + np.outer(u, self.e1) + np.outer(v, self.e2) + np.outer(H, self.d)
        a = u / self.R
        out = np.outer(np.cos(a), self.e1) + np.outer(np.sin(a), self.e2)
        return self.o + np.outer(v, self.d) + (self.R + H)[:, None] * out

    def surface(self):
        """The surface as an OpenCascade B-spline surface over the whole fitted domain:
        exact over a plane (the control points of a height field, at the knots' Greville
        abscissae), approximated over a cylinder (see approximate)."""
        if self._surface is None:
            self._surface = _plane_surface(self) if self.base == "plane" else _sampled_surface(self)
        return self._surface

    def face(self):
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
        surface = self.surface()
        if surface is None:
            return None
        u0, u1, v0, v1 = surface.Bounds()
        maker = BRepBuilderAPI_MakeFace(surface, u0, u1, v0, v1, 1e-7)
        return maker.Face() if maker.IsDone() else None


def _derivative(C, t):
    """Coefficients and knots of a spline's derivative along its first index."""
    k = len(t) - len(C) - 1
    scale = k / np.maximum(t[k + 1:len(C) + k] - t[1:len(C)], 1e-300)
    return (C[1:] - C[:-1]) * scale.reshape((-1,) + (1,) * (C.ndim - 1)), t[1:-1]


def _design(x, t, k):
    """B-spline basis values at x (sparse, one row per point); x clamped into the domain."""
    x = np.clip(x, t[k], t[-k - 1])
    return BSpline.design_matrix(x, t, k).tocsr()


def _knots(lo, hi, n, k=3):
    return np.r_[[lo] * k, np.linspace(lo, hi, n + 1), [hi] * k]


def _tensor(Bu, Bv):
    """Row by row Kronecker product of two design matrices (k+1 entries a row each)."""
    n, mv = Bu.shape[0], Bv.shape[1]
    ku, kv = np.diff(Bu.indptr), np.diff(Bv.indptr)
    if not ((ku == ku[0]).all() and (kv == kv[0]).all()):
        Bu, Bv = Bu.toarray(), Bv.toarray()
        return sp.csr_matrix(np.einsum("ij,ik->ijk", Bu, Bv).reshape(n, -1))
    iu, bu = Bu.indices.reshape(n, -1), Bu.data.reshape(n, -1)
    iv, bv = Bv.indices.reshape(n, -1), Bv.data.reshape(n, -1)
    cols = (iu[:, :, None] * mv + iv[:, None, :]).reshape(n, -1)
    vals = (bu[:, :, None] * bv[:, None, :]).reshape(n, -1)
    rows = np.repeat(np.arange(n), cols.shape[1])
    return sp.csr_matrix((vals.ravel(), (rows, cols.ravel())), shape=(n, Bu.shape[1] * mv))


def _difference(n, order):
    D = sp.eye(n, format="csr")
    for _ in range(order):
        D = D[1:] - D[:-1]
    return D


def _bending(mu, mv):
    """Bending energy in coefficient terms: both second differences and the twist."""
    Iu, Iv = sp.eye(mu), sp.eye(mv)
    D2u, D2v, D1u, D1v = _difference(mu, 2), _difference(mv, 2), _difference(mu, 1), _difference(mv, 1)
    return sp.kron(D2u.T @ D2u, Iv) + sp.kron(Iu, D2v.T @ D2v) + 2 * sp.kron(D1u.T @ D1u, D1v.T @ D1v)


@functools.lru_cache(maxsize=512)
def _bending_kept(mu, mv):
    """(EFF_BENDING_KEPT) _bending, once for each size: it hangs on nothing else, and building it from nine sparse products and sums was more than
    half of every fit (1,300 fits of a large part's narrow patches came in a few dozen sizes). Read by _solve, never written."""
    return _bending(mu, mv)


def _solve(u, v, h, tu, tv, w):
    """Penalised least-squares coefficients (mu, mv) of the height field (w: each
    point's weight)."""
    A = _tensor(_design(u, tu, 3), _design(v, tv, 3))
    mu, mv = len(tu) - 4, len(tv) - 4
    P = _bending_kept(mu, mv) if BENDING_KEPT and mu * mv <= BENDING_LARGEST else _bending(mu, mv)
    weight = SMOOTHING * max(len(u) / (mu * mv), 1.0)
    W = sp.diags(w)
    M = (A.T @ W @ A + weight * P + 1e-12 * sp.eye(mu * mv)).tocsc()
    c = spsolve(M, A.T @ (w * h))
    return c.reshape(mu, mv), A


def _long_samples(tri, step):
    """Points on one long triangle, in rows along its longest edge, about half a knot apart both
    ways. Their number goes with its area, not the square of its length: a 120 mm sliver 0.05 mm
    wide gets one row of a few hundred points, where a lattice over it would hold many thousands."""
    edges = np.linalg.norm(tri - tri[[1, 2, 0]], axis=1)
    i = int(np.argmax(edges))
    o, end, apex = tri[i], tri[(i + 1) % 3], tri[(i + 2) % 3]
    along = (end - o) / edges[i]
    height = np.linalg.norm((apex - o) - ((apex - o) @ along) * along)
    rows = max(1, math.ceil(2 * height / step))
    out = []
    for r in range(rows):       # (the last row would be the apex alone, a corner)
        s = r / rows
        left, right = o + s * (apex - o), end + s * (apex - end)
        n = max(2, math.ceil(2 * np.linalg.norm(right - left) / step))
        w = np.linspace(0, 1, n + 1)[1:-1] if r == 0 else np.linspace(0, 1, n + 1)      # (not the corners)
        out.append(left + w[:, None] * (right - left))
    return np.vstack(out)


def _inner_samples(corners, step):
    """Points on the triangles (corners (n, 3, 3)) no further apart than about half the
    knot spacing (at least each one's middle and edge midpoints): a long sliver of a
    triangle leaves the surface free to bow between its far-apart corners otherwise.
    A knot span with neither corners nor points in it is held by nothing: Solar Panel Bracket's
    120 mm strip, all its corners at its two ends and 51 spans along it, dipped 0.69 mm where
    points on the facets stood 7.5 mm apart and the knots 2.4 mm."""
    size = np.linalg.norm(corners - corners[:, [1, 2, 0]], axis=2).max(axis=1)
    count = np.ceil(2 * size / step).astype(int)
    out = [_long_samples(tri, step) for tri in corners[count > LATTICE_MAX]]
    count = np.maximum(count, 2)
    for n in np.unique(count[count <= LATTICE_MAX]):
        a, b = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing="ij")
        keep = (a + b <= n) & (a < n) & (b < n) & (a + b > 0)      # (not the corners)
        bary = np.c_[a[keep], b[keep], n - a[keep] - b[keep]] / n
        out.append(np.einsum("kj,tjd->tkd", bary, corners[count == n]).reshape(-1, 3))
    return np.vstack(out)


def _vertex_normals(mesh, tids, local, P):
    """The corners' normals, from the area's own triangles, by their areas."""
    tn, tarea = mesh.tn[tids], mesh.tarea[tids]
    vn = np.zeros_like(P)
    for j in range(3):
        np.add.at(vn, local[:, j], tn * tarea[:, None])
    return vn / np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]


def _rim_samples(P, vn, rim, step, fit_dev=FIT_DEV):
    """Points along the outline's edges longer than half a knot spacing, and their weights. The face
    is cut along these edges, so the surface has to reach them, not only their corners, or the edge's
    tolerance has to cover the gap (test part 27's 120 mm edges stood 0.72 mm off their
    surface). A straight run of outline is as true as its corners unless the surface curves along
    it: then it is off by its sag, L * turn / 8, the turn being how far the normal turns along the
    edge, and it counts for less the further that is past FIT_DEV (inverse variance)."""
    a, b = P[rim[:, 0]], P[rim[:, 1]]
    L = np.linalg.norm(b - a, axis=1)
    long_ = L > step / 2
    if not long_.any():
        return np.zeros((0, 3)), np.zeros(0)
    a, b, L = a[long_], b[long_], L[long_]
    turn = np.abs(np.einsum("ij,ij->i", vn[rim[long_, 1]] - vn[rim[long_, 0]], (b - a) / L[:, None]))
    weight = np.clip((fit_dev / np.maximum(L * turn / 8, 1e-12)) ** 2, SAMPLE_WEIGHT, 1.0)
    pts, ws = [], []
    for i in range(len(L)):
        w = np.linspace(0, 1, max(2, math.ceil(2 * L[i] / step)) + 1)[1:-1]
        pts.append(a[i] + w[:, None] * (b[i] - a[i]))
        ws.append(np.full(len(w), weight[i]))
    return np.vstack(pts), np.concatenate(ws)


def _bases(P, N, area, cent):
    """Candidate bases for a height field over the area: (base, o, d, e1, R)."""
    out = []
    d = N.T @ area
    d = d / np.linalg.norm(d)
    if (N @ d).min() > math.cos(math.radians(GRAPH_DEG)):
        o = P.mean(axis=0)
        X = P - o
        X = X - np.outer(X @ d, d)
        e1 = np.linalg.svd(X, full_matrices=False)[2][0]
        e1 = e1 - (e1 @ d) * d
        out.append(("plane", o, d, e1 / np.linalg.norm(e1), 0.0))
    # a cylinder: the axis the normals all stand square to
    w, V = np.linalg.eigh(product((N * area[:, None]).T, N))
    axis = V[:, 0]
    if np.abs(N @ axis).max() <= math.sin(math.radians(CYLINDER_DEG)):
        # the axis line: closest to every facet's normal line (centroid along normal)
        Np = N - np.outer(N @ axis, axis)
        Np /= np.maximum(np.linalg.norm(Np, axis=1), 1e-12)[:, None]
        Q = np.eye(3)[None] - Np[:, :, None] * Np[:, None, :] - np.outer(axis, axis)[None]
        Q = Q * area[:, None, None]
        M = Q.sum(axis=0) + np.outer(axis, axis) * area.sum()
        b = np.einsum("ijk,ik->j", Q, cent)
        o = np.linalg.solve(M, b)
        X = P - o
        X = X - np.outer(X @ axis, axis)
        rho = np.linalg.norm(X, axis=1)
        R = float(np.median(rho))
        mid = (X / np.maximum(rho, 1e-12)[:, None]).mean(axis=0)
        if R > 1e-3 and np.linalg.norm(mid) > 0.1:
            e1 = mid / np.linalg.norm(mid)
            out.append(("cylinder", o, axis, e1, R))
    return out


def fit(mesh, facets):
    """A Freeform surface through the facets' corners, or None if none fits (too far
    round for a height field over any base, a crease inside, or a surface that waves
    between the corners). Also returns how far it strays at most from the corners."""
    facets = np.asarray(facets)
    tids = np.concatenate([mesh.ftris[f] for f in facets])
    T = mesh.tris[tids]
    lim = fitedge.limit(mesh, T, FIT_DEV)    # (DESIGN_FIT_EDGE: in proportion to these facets' edge; else FIT_DEV)
    k = fitedge.lengths(mesh, T)             # (DESIGN_FIT_EDGE=2: the lengths below on the same yardstick; else 1)
    V, local = np.unique(T, return_inverse=True)
    local = local.reshape(-1, 3)
    # the corners on the area's outline: the edges shared with the faces beside it run
    # through them, and the face is cut along those edges, so they weigh more
    edges = np.sort(np.concatenate([local[:, [0, 1]], local[:, [1, 2]], local[:, [2, 0]]]), axis=1)
    uniq, counts = np.unique(edges, axis=0, return_counts=True)
    rim = np.zeros(len(V), bool)
    rim[uniq[counts == 1].ravel()] = True
    P = mesh.pts[V]
    vn = _vertex_normals(mesh, tids, local, P) if FF_RIM else None
    N, area, cent = mesh.fn[facets], mesh.farea[facets], mesh.fcent[facets]
    for base, o, d, e1, R in _bases(P, N, area, cent):
        model = Freeform(base, o, d, e1, R, None, None, None)
        u, v, h = model.uvh(P)
        if base == "cylinder":
            # (no seam inside: the area spans less than a whole turn)
            if np.ptp(u) / R > 2 * math.pi - 0.3:
                continue
            # a height field over the cylinder: every facet facing away from the axis,
            # or every one towards it
            X = cent - o
            X = X - np.outer(X @ d, d)
            X /= np.maximum(np.linalg.norm(X, axis=1), 1e-12)[:, None]
            facing = np.einsum("ij,ij->i", N, X)
            if not ((facing > math.cos(math.radians(GRAPH_DEG))).all()
                    or (facing < -math.cos(math.radians(GRAPH_DEG))).all()):
                continue
        span_u, span_v = np.ptp(u), np.ptp(v)
        mu_, mv_ = MARGIN * span_u + MARGIN_MM * k, MARGIN * span_v + MARGIN_MM * k
        lo_u, hi_u, lo_v, hi_v = u.min() - mu_, u.max() + mu_, v.min() - mv_, v.max() + mv_
        step = max(hi_u - lo_u, hi_v - lo_v) / 4
        corners = mesh.pts[T]
        # (no more knots along a direction than the corners are spaced on average, nor
        # closer than MIN_SPAN: a long narrow strip gets one span across, and no area
        # more spans than corners; one that only fits more finely than that has a
        # crease or a tight round inside)
        spacing = max(MIN_SPAN * k, math.sqrt((hi_u - lo_u) * (hi_v - lo_v) / len(V)))
        cap_u = min(MAX_INTERVALS, max(1, math.ceil((hi_u - lo_u) / spacing)))
        cap_v = min(MAX_INTERVALS, max(1, math.ceil((hi_v - lo_v) / spacing)))
        while True:
            nu = int(min(cap_u, max(1, math.ceil((hi_u - lo_u) / step))))
            nv = int(min(cap_v, max(1, math.ceil((hi_v - lo_v) / step))))
            tu, tv = _knots(lo_u, hi_u, nu), _knots(lo_v, hi_v, nv)
            # the corners, and (weakly: a facet is off the surface by up to its sag)
            # points on the facets between them
            su, sv, sh = model.uvh(_inner_samples(corners, step))
            w = np.r_[np.where(rim, RIM_WEIGHT, 1.0), np.full(len(su), SAMPLE_WEIGHT)]
            if FF_RIM:      # (and more surely, the outline between its corners)
                rp, rw = _rim_samples(P, vn, uniq[counts == 1], step, lim)
                if len(rp):
                    ru, rv, rh = model.uvh(rp)
                    su, sv, sh = np.r_[su, ru], np.r_[sv, rv], np.r_[sh, rh]
                    w = np.r_[w, rw]
            C, A = _solve(np.r_[u, su], np.r_[v, sv], np.r_[h, sh], tu, tv, w)
            gap = np.abs(A[:len(u)] @ C.ravel() - h)
            dev = float(gap.max())
            model.tu, model.tv, model.C = tu, tv, C
            model.rim_dev = float(gap[rim].max()) if rim.any() else dev
            if dev <= lim and _hugs(model, mesh, tids, T, local, P, lim, BULGE_MM * k):
                model.dev = dev
                return model, dev
            if nu >= cap_u and nv >= cap_v:
                break
            step /= 2
    return None, None


def feature(mesh, model, facets, parts, dev):
    """The patch for a fitted area (parts: the pieces it replaces, given back if its
    face can't be built). Its volume change is measured as for any exact surface, from
    how far each facet's edge midpoints sit off it."""
    from .features import Feature
    tids = np.concatenate([mesh.ftris[f] for f in facets])
    corners = mesh.pts[mesh.tris[tids]]
    s = model.signed(((corners + corners[:, [1, 2, 0]]) / 2).reshape(-1, 3)).reshape(-1, 3)
    area = mesh.tarea[tids]
    # (material on the far side of the height direction, or on the near side)
    outward = np.einsum("ij,ij->i", mesh.fn[facets], model.normal(mesh.fcent[facets])) @ mesh.farea[facets]
    convex = bool(outward > 0)
    change = (-1 if convex else 1) * float((area * s.mean(axis=1)).sum())
    gain = float((area * np.abs(s).mean(axis=1)).sum())
    spans = f"{len(model.tu) - 7}x{len(model.tv) - 7} spans"
    return Feature(model, "freeform surface", f"{len(facets)} facets, {spans}, within {dev:.4f} mm of the mesh",
                   convex=convex, kind="trimmed", facets=np.asarray(facets), change=change,
                   tolerance=0.5 * gain + 1e-3, worst=max(float(np.abs(s).max()), dev), parts=tuple(parts))


def _hugs(model, mesh, tids, T, local, P, fit_dev=FIT_DEV, bulge=BULGE_MM):
    """Does the surface stay as close to each triangle as a smooth surface through its
    corners can (blends._hugs_mesh's rule: L*theta/4, theta how far the surface turns
    across it, read from the corners' normals)? A surface that waves between sparse
    corners bows much further."""
    tn, tarea = mesh.tn[tids], mesh.tarea[tids]
    vn = np.zeros_like(P)
    for j in range(3):
        np.add.at(vn, local[:, j], tn * tarea[:, None])
    vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]
    theta = np.arccos(np.clip(np.einsum("tkj,tj->tk", vn[local], tn), -1, 1)).max(axis=1)
    corners = mesh.pts[T]
    size = np.linalg.norm(corners - corners[:, [1, 2, 0]], axis=2).max(axis=1)
    allowed = size * theta / 4 + bulge
    samples = np.concatenate([(corners + corners[:, [1, 2, 0]]) / 2, corners.mean(axis=1)[:, None]], axis=1)
    gap = np.abs(model.signed(samples.reshape(-1, 3))).reshape(len(T), -1).max(axis=1)
    return bool((gap <= allowed + fit_dev).all())


def _plane_surface(model):
    from OCP.Geom import Geom_BSplineSurface
    from OCP.collections import Array1_double, Array1_int, Array2_gp_Pnt
    from OCP.gp import gp_Pnt
    tu, tv, C = model.tu, model.tv, model.C
    gu = (tu[1:-3] + tu[2:-2] + tu[3:-1]) / 3       # Greville abscissae
    gv = (tv[1:-3] + tv[2:-2] + tv[3:-1]) / 3
    poles = Array2_gp_Pnt(1, len(gu), 1, len(gv))
    for i, a in enumerate(gu):
        for j, b in enumerate(gv):
            p = model.o + a * model.e1 + b * model.e2 + C[i, j] * model.d
            poles.SetValue(i + 1, j + 1, gp_Pnt(*map(float, p)))

    def knots(t):
        values, counts = np.unique(t, return_counts=True)
        k, m = Array1_double(1, len(values)), Array1_int(1, len(values))
        for i, (x, c) in enumerate(zip(values, counts)):
            k.SetValue(i + 1, float(x))
            m.SetValue(i + 1, int(c))
        return k, m
    uk, um = knots(tu)
    vk, vm = knots(tv)
    return Geom_BSplineSurface(poles, uk, vk, um, vm, 3, 3)


def _sampled_surface(model):
    tu, tv = model.tu, model.tv
    U = np.linspace(tu[0], tu[-1], 4 * (len(tu) - 7) + 1)
    V = np.linspace(tv[0], tv[-1], 4 * (len(tv) - 7) + 1)
    return approximate(model.point, U, V)


APPROX_TRIES = 4        # ways of laying a B-spline surface through a grid of points, tried in turn
APPROX_GOOD = 0.0004    # mm: the first passing this close to the surface between the points is taken
APPROX_CHECKS = 80      # points between the grid points it is measured at
# (EFF_PROJECT_ONCE, third efficiency review finding 5: a projection made anew samples the whole surface again, 0.36 s a
# point on 00006231's 243 x 251 poles, 73 of the hand-over's 133 s there. One projector per surface, Init once and Perform
# per point, measures the same distances to round-off (1e-13 mm; on a try 1.8 mm off, one point found another minimum
# 0.005 mm away, its gap unchanged): checks 92 s -> 13.5 s. The try kept can change only where two tries' gaps tie to
# round-off.)
PROJECT_ONCE = __import__("os").environ.get("EFF_PROJECT_ONCE") == "1"


def approximate(point, U, V):
    """An OpenCascade B-spline surface through the points point(U x V) (a grid, U and V
    each in step with the surface's own parameters), as close as one of a few ways of
    laying it can get between them. None of them is close everywhere:
    GeomAPI_PointsToBSplineSurface allowed degrees up to 8 reports success while missing
    its own points by millimetres on some grids, and kept cubic it waves between them by
    a tenth of a millimetre on others. Each is measured at points midway between the
    grid's, and the first within APPROX_GOOD (or else the closest) is taken."""
    from OCP.Approx import Approx_ChordLength, Approx_IsoParametric
    from OCP.GeomAPI import GeomAPI_PointsToBSplineSurface, GeomAPI_ProjectPointOnSurf
    from OCP.GeomAbs import GeomAbs_C2
    from OCP.collections import Array2_gp_Pnt
    from OCP.gp import gp_Pnt
    uu, vv = np.meshgrid(U, V, indexing="ij")
    X = point(uu.ravel(), vv.ravel()).reshape(len(U), len(V), 3)
    grid = Array2_gp_Pnt(1, len(U), 1, len(V))
    for i in range(len(U)):
        for j in range(len(V)):
            grid.SetValue(i + 1, j + 1, gp_Pnt(*map(float, X[i, j])))
    rng = np.random.default_rng(0)
    i = rng.integers(0, len(U) - 1, APPROX_CHECKS)
    j = rng.integers(0, len(V) - 1, APPROX_CHECKS)
    checks = point((U[i] + U[i + 1]) / 2, (V[j] + V[j + 1]) / 2)
    best, best_gap = None, math.inf
    for kind, degree in ((Approx_ChordLength, 8), (Approx_IsoParametric, 3),
                         (Approx_ChordLength, 3), (Approx_IsoParametric, 8))[:APPROX_TRIES]:
        approx = GeomAPI_PointsToBSplineSurface(grid, kind, 3, degree, GeomAbs_C2, 1e-5)
        if not approx.IsDone():
            continue
        surface = approx.Surface()
        gap = 0.0
        if PROJECT_ONCE:
            u0, u1, v0, v1 = surface.Bounds()
            project = GeomAPI_ProjectPointOnSurf()
            project.Init(surface, u0, u1, v0, v1)
        for p in checks:
            if PROJECT_ONCE:
                project.Perform(gp_Pnt(*map(float, p)))
            else:
                project = GeomAPI_ProjectPointOnSurf(gp_Pnt(*map(float, p)), surface)
            gap = max(gap, project.LowerDistance() if project.NbPoints() else math.inf)
            if gap >= best_gap:
                break
        if gap < best_gap:
            best, best_gap = surface, gap
        if best_gap <= APPROX_GOOD:
            break
    return best
