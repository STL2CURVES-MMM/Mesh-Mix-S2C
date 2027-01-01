# Modified 2026-12-26 (with MM_S2C_KEPT_CHECK set, off in use): a fit kept (DESIGN_QF_CACHE) is
# worked out afresh on every hit and compared (keptcheck.py). Unset, nothing changes.
# Modified 2026-12-26 (with DESIGN_SUM_PIECES=1, standing on): the two long products of curve_fit summed in pieces (longsum.product), so that
# neither the number of threads nor the library's block length changes a digit.
# Modified 2026-11-22 (efficiency group A; with EFF_EXCESS=1): the second layout's surface excess is kept for rule B, and a cluster's proximity mesh is built once (_proximity).
# Modified 2026-11-22 (efficiency group A; with EFF_BASIS=1): _correct builds each point basis once per Newton step (_evaluate3).
# Modified 2026-11-22 (efficiency group A; with EFF_SPLU=1): one LU factorisation for the solves that share a matrix (_point_fit, square_map).
# Modified 2026-11-22 (design-intent prototype; with DESIGN_QF_SPARSE=1): evaluate gathers each point's 4 x 4 poles instead of contracting dense bases with all of them (_rows4, _dbasis_sparse). A hook for the ruled test (RULED_HOOK, inert while None). rule_b's excess="inside" option and stop_early; with DESIGN_QF_LEAN=1 quadface stops rule B at its first failing test and skips _before outside the trace; with DESIGN_QF_CACHE=1 a cluster's fit is reused when the same inputs come again (_cache_key).
"""One face for a four-sided smooth area (Freeform Face agent, design-intent work, 2026-11-21; DESIGN_QUADFACE=1).

Where our front end's freeform patches and MMM's freeform cells cover one smooth disk with four corners, the
designer most often drew one face. The area is fitted as one tensor-product B-spline over the four sides, and that
face replaces the pieces only when it passes a mesh-only rule (rule B, below); otherwise nothing changes.

Method (prototyped and audited offline against 75 designer freeform faces and a 221-face reference set,
compare/design/freeform/NOTES.md):
  * corners: the four places the neighbour across the outline changes, else the four sharpest turns, kept apart;
  * parameters: the triangles mapped onto the unit square, the sides by arc length, the inside by mean-value
    (Floater 2003) weights;
  * sides: each side a clamped cubic curve between its corners, through the side's own points (resampled chords), or
    projected onto the exact neighbour's surface where one neighbour holds the whole side (fixed rows of poles);
  * inside: tangent distance minimisation (Wang, Pottmann and Liu 2006: squared distance to each data point's
    tangent plane, a little of the plain point distance, W_PD) with parameter correction (Hoschek 1988), smoothed by
    second differences (P-spline smoothing, Eilers and Marx 1996); the data are the corners and each triangle's
    centre lifted by its estimated sag onto the true surface;
  * layout: uniform spans, the better direction doubled each round until the corners and lifted centres fit;
    a refinement that leaves a span with no corners in it is refused; if the uniform layout misses, a second
    layout with knots at the corners' quantiles on the map-crowded directions is tried, and the one the rule's
    surface-side samples prefer is kept; a side's sharp turn gives a triple knot (C0 there, as designers draw).
Rule B (all true distances to the built surface): every corner within CORNER_MAX; the lifted centres' 99th
percentile within max(LIFT_MIN, half the sag estimate's 99th percentile), and their largest within LIFT_SPREAD
times that; the surface sampled from its own side (SAMPLES per knot span each way) within max(SURF_MIN, 2 x the
largest sag estimate) of the mesh's triangles, less each triangle's own sag.
"""
# Part of Mesh-Mix-S2C (stl2curves-mmm), AGPL-3.0. New file 2026-11-21 (Freeform Face agent; behind DESIGN_QUADFACE).
import json
import os
import os as _os

import numpy as np
import scipy.sparse as sp
from scipy.interpolate import BSpline
from scipy.sparse.linalg import splu, spsolve

from . import faults
from . import keptcheck
from mms2c.longsum import product

ON = os.environ.get("DESIGN_QUADFACE", "0") == "1"
TRACE = os.environ.get("DESIGN_QUADFACE_TRACE")     # a .jsonl file: one row per cluster tried (a measurement switch)
# (simple, then ruled, then freeform: Profile Surfaces' ruled.py sets this to its claim(seg, info) when DESIGN_RULED
# is on. Called for each cluster that reaches the fit; a cad.Region it returns, covering exactly info["faces"],
# replaces the cluster's pieces in place of this module's face; None lets this module go on. Inert while None.)
RULED_HOOK = None

K = 3                # cubic
KINK_DEG = 30.0      # deg: a side turning more than this ...
KINK_WIN = 0.02      # ... over this share of its length either side of a point gets a triple knot there
W_PD = 0.05          # weight of the plain point distance beside the tangent distance
SMOOTH = 1e-6        # second-difference smoothing per data point per pole
ROUNDS = 10          # fit / parameter-correction rounds per layout
DEV = 0.01           # mm: the corners' fit target while the layout grows
LIFT_DEV = 0.01      # mm: the lifted centres' 99% fit target while the layout grows
UNEVEN = 2.0         # a direction is map-crowded when, at uniform knots, its fullest span holds more than this many
                     # times its emptiest: quantile knots are the second layout there
SMOOTH_DEG = 30.0    # deg: triangles across a border meeting more steeply than this are not one smooth area
CORNER_WIN = 0.03    # an outline's turn at a point is read over this share of its perimeter either side
CORNER_APART = 0.02  # corners at least this share of the perimeter apart
FOLD_SHARE = 0.005   # a map may fold at most this share of the triangles
MIN_CORNERS = 30    # a cluster with fewer mesh corners is left alone (too few to judge a face by)
SIDE_SAMPLES = 200   # a side's chords resampled to this many points
CORNER_MAX = 0.05    # mm: rule B, every corner
LIFT_MIN = 0.01      # mm: rule B, the lifted centres' 99% limit at least this
LIFT_SPREAD = 5.0    # rule B: the lifted centres' largest distance within this many times their 99% limit
SURF_MIN = 0.02      # mm: rule B, the surface-side samples' excess limit at least this
SAMPLES = 6          # rule B: surface samples per knot span each way ...
SAMPLES_MAX = 300    # ... at most this many a side
EXTEND = 0.02        # the surface carried on beyond its sides by this share of its size (trims never fall off it)
SIMPLE = ("plane", "cylinder", "cone", "sphere", "torus")
# (DESIGN_QF_CACHE: a fit's result reused when the same cluster comes again in one conversion: the first segmentation,
# its rerun after loose pieces join, and the second segmentation each fit every cluster from scratch; 8 of 73 fits on
# the 93 freeform parts were exact repeats. Kept for the last CACHE_KEEP clusters.)
_CACHE = {}
_AGAIN = [False]     # (MM_S2C_KEPT_CHECK) a cluster whose fit was kept is being fitted afresh
CACHE_KEEP = 256
# (efficiency group A, second efficiency review: the same output, each behind its switch)
EFF_SPLU = os.environ.get("EFF_SPLU") == "1"      # G-e: one LU factorisation for the solves that share a matrix
EFF_BASIS = os.environ.get("EFF_BASIS") == "1"    # G-f: _correct builds each point basis once per Newton step
EFF_EXCESS = os.environ.get("EFF_EXCESS") == "1"  # N9: the kept layout's surface excess reused by rule B; one
                                                  # proximity mesh per cluster


def _prim_key(p):
    """the parameters of an exact neighbour's surface, for the cache key (its type and its numeric fields)"""
    parts = [type(p).__name__]
    for k in sorted(vars(p)):
        v = vars(p)[k]
        if isinstance(v, (int, float, np.floating, np.integer)):
            parts.append(f"{k}={float(v)!r}")
        elif isinstance(v, np.ndarray) and v.dtype.kind in "fi" and v.size <= 64:
            parts.append(f"{k}={v.tobytes().hex()}")
    return "|".join(parts)


def _remember(key, qs, row):
    if len(_CACHE) >= CACHE_KEEP:
        _CACHE.pop(next(iter(_CACHE)))
    _CACHE[key] = (qs, {k: v for k, v in row.items() if k not in ("cached",)})


def _cache_key(seg, faces, across, sides_exact):
    """the cluster's inputs to the fit: the mesh (its vertices and triangles, hashed once per segmentation), the
    cluster's triangles, the pattern of regions across its outline (numbered in order of appearance: regions are
    numbered differently in each segmentation) and the exact neighbours' surfaces that hold a side."""
    import hashlib
    mk = getattr(seg, "_qf_mesh_key", None)
    if mk is None:
        hm = hashlib.blake2b(digest_size=20)
        hm.update(np.ascontiguousarray(seg.V).tobytes())
        hm.update(np.ascontiguousarray(seg.F).tobytes())
        mk = seg._qf_mesh_key = hm.hexdigest()
    h = hashlib.blake2b(digest_size=20)
    h.update(mk.encode())
    h.update(np.ascontiguousarray(np.sort(np.asarray(faces, dtype=np.int64))).tobytes())
    order = {}
    h.update(np.array([order.setdefault(a, len(order)) if a >= 0 else -1 for a in across], dtype=np.int64).tobytes())
    for k in sides_exact:
        h.update(k.encode())
    return h.hexdigest()


# ----------------------------------------------------------------------------------------------------------------
# the fit
# ----------------------------------------------------------------------------------------------------------------

def knots(m, kinks, q=None):
    """clamped cubic knot vector: m uniform spans (or spans holding equal shares of the parameters q), plus a triple
    knot at each kink (base knots within half a span of a kink dropped; tied quantiles kept 1e-4 apart)."""
    base = np.linspace(0, 1, m + 1)[1:-1] if q is None else np.quantile(q, np.linspace(0, 1, m + 1)[1:-1])
    if q is not None:
        keep_, last = [], 1e-4
        for b in base:
            if b - last >= 1e-4 and b <= 1 - 1e-4:
                keep_.append(b)
                last = b
        base = np.array(keep_)
    h = 0.5 / m
    keep = [b for b in base if all(abs(b - k) > h for k in kinks)]
    inner = sorted(keep + [k for k in kinks for _ in range(K)])
    return np.r_[[0.0] * (K + 1), inner, [1.0] * (K + 1)]


def side_kinks(P, t):
    """parameters along a side (arc-length share t) where its polyline turns more than KINK_DEG; one per cluster."""
    if len(P) < 5:
        return []
    out = []
    for i in range(1, len(P) - 1):
        lo = np.searchsorted(t, t[i] - KINK_WIN)
        hi = np.searchsorted(t, t[i] + KINK_WIN)
        lo, hi = max(0, min(lo, i - 1)), min(len(P) - 1, max(hi, i + 1))
        a, b = P[i] - P[lo], P[hi] - P[i]
        na, nb = np.linalg.norm(a), np.linalg.norm(b)
        if na < 1e-12 or nb < 1e-12:
            continue
        ang = np.degrees(np.arccos(np.clip(a @ b / (na * nb), -1, 1)))
        if ang > KINK_DEG and 0.05 < t[i] < 0.95:
            out.append((t[i], ang))
    res = []
    for ti, ang in sorted(out):
        if res and ti - res[-1][0] < 2 * KINK_WIN:
            if ang > res[-1][1]:
                res[-1] = (ti, ang)
        else:
            res.append((ti, ang))
    return [r[0] for r in res]


def _pooled(ks, tol=0.02):
    out = []
    for k in sorted(ks):
        if not out or k - out[-1] > tol:
            out.append(k)
    return out


def _basis(x, t):
    return BSpline.design_matrix(np.clip(x, 0, 1 - 1e-12), t, K).tocsr()


def _dbasis(x, t):
    n = len(t) - K - 1
    return BSpline(t, np.eye(n), K).derivative(1)(np.clip(x, 0, 1 - 1e-12))


def _design(uv, tu, tv):
    Bu, Bv = _basis(uv[:, 0], tu), _basis(uv[:, 1], tv)
    nu, nv = Bu.shape[1], Bv.shape[1]
    n = len(uv)
    ju, du = Bu.indices.reshape(n, 4), Bu.data.reshape(n, 4)
    jv, dv = Bv.indices.reshape(n, 4), Bv.data.reshape(n, 4)
    cols = (ju[:, :, None] * nv + jv[:, None, :]).reshape(n, 16)
    vals = (du[:, :, None] * dv[:, None, :]).reshape(n, 16)
    return sp.csr_matrix((vals.ravel(), (np.repeat(np.arange(n), 16), cols.ravel())), shape=(n, nu * nv))


def _rows4(B):
    """a sparse basis (n rows, at most K + 1 = 4 nonzeros a row) as (columns, values), each n x 4, padded with
    zeros"""
    B = B.tocsr()
    n = B.shape[0]
    cols = np.zeros((n, K + 1), dtype=np.int64)
    vals = np.zeros((n, K + 1))
    cnt = np.diff(B.indptr)
    if cnt.max(initial=0) > K + 1:
        raise ValueError("a basis row with more than K + 1 nonzeros")
    pos = np.arange(B.nnz) - np.repeat(B.indptr[:-1], cnt)
    rows = np.repeat(np.arange(n), cnt)
    cols[rows, pos] = B.indices
    vals[rows, pos] = B.data
    return cols, vals


def _dbasis_sparse(x, t):
    """the basis's first derivative at x, sparse: the derivative's own basis (degree K - 1 on the inner knots) times
    its coefficients for each of the n original functions (banded: two entries a row)"""
    n = len(t) - K - 1
    d = BSpline(t, np.eye(n), K).derivative(1)
    xs = np.clip(x, 0, 1 - 1e-12)
    m = len(d.t) - d.k - 1                    # (scipy keeps the coefficients padded to the original length)
    D = BSpline.design_matrix(xs, d.t, d.k)
    C = sp.csr_matrix(d.c[:m])
    return (D @ C).tocsr()


def evaluate(G, tu, tv, u, v, du=0, dv=0):
    if _os.environ.get("DESIGN_QF_SPARSE") == "1":
        # (each point touches its 4 x 4 poles only: the dense bases made every point touch every pole, 84% of a
        # 4,158-triangle face's 19.6 s fit, 00003619 face 0)
        cu, wu = _rows4(_dbasis_sparse(u, tu) if du else _basis(u, tu))
        cv, wv = _rows4(_dbasis_sparse(v, tv) if dv else _basis(v, tv))
        P = G[cu[:, :, None], cv[:, None, :]]           # n x 4 x 4 x 3
        return np.einsum("na,nb,nabk->nk", wu, wv, P)
    Bu = _dbasis(u, tu) if du else _basis(u, tu).toarray()
    Bv = _dbasis(v, tv) if dv else _basis(v, tv).toarray()
    return np.einsum("ni,ijk,nj->nk", Bu, G, Bv)


def curve_fit(t, P, kn, a, b, lam=None):
    """a side: clamped cubic from a to b through the points P at parameters t, smoothed by second differences that
    take in the two fixed end poles (left out, the penalty pulls the curve toward the origin: a straight line 100 mm
    out was 63 mm off at 128 spans; with them, within 0.002 mm)."""
    B = BSpline.design_matrix(np.clip(t, 0, 1 - 1e-12), kn, K).toarray()
    n = B.shape[1]
    inner = B[:, 1:-1]
    rhs = P - np.outer(B[:, 0], a) - np.outer(B[:, -1], b)
    Dfull = np.diff(np.eye(n), 2, axis=0)
    D = Dfull[:, 1:-1]
    if lam is None:
        # (fewer than two points per coefficient: more smoothing keeps the curve determined between them)
        lam = 1e-6 * len(t) if len(t) >= 2 * n else 1e-5 * len(t)
    dend = np.outer(Dfull[:, 0], a) + np.outer(Dfull[:, -1], b)
    c = np.linalg.solve(product(inner.T, inner) + lam * D.T @ D + 1e-12 * np.eye(n - 2), product(inner.T, rhs) - lam * D.T @ dend)
    C = np.vstack([a, c, b])
    return C, np.linalg.norm(B @ C - P, axis=1)


def _border_grid(sides, cor, tu, tv):
    nu, nv = len(tu) - K - 1, len(tv) - K - 1
    grid = np.full((nu, nv, 3), np.nan)
    res = []
    for s in range(4):
        sd = sides[s]
        kn = tu if s in (0, 2) else tv
        knm = kn if s in (0, 1) else (1 - kn[::-1])     # sides 2 and 3 run backwards in u / v
        C, r = curve_fit(sd["t"], sd["P"], knm, cor[s], cor[(s + 1) % 4], lam=1e-12 if sd["exact"] else None)
        res.append(float(r.max()))
        if s == 0:
            grid[:, 0] = C
        elif s == 1:
            grid[-1, :] = C
        elif s == 2:
            grid[:, -1] = C[::-1]
        else:
            grid[0, :] = C[::-1]
    return grid, res


def _smooth_op(nu, nv):
    return sp.vstack([sp.kron(sp.diags([1.0, -2.0, 1.0], [0, 1, 2], shape=(nu - 2, nu)), sp.eye(nv)),
                      sp.kron(sp.eye(nu), sp.diags([1.0, -2.0, 1.0], [0, 1, 2], shape=(nv - 2, nv)))]).tocsr()


def _point_fit(uv, X, grid, tu, tv):
    nu, nv = grid.shape[:2]
    B = _design(uv, tu, tv)
    flat = grid.reshape(-1, 3).copy()
    fixed = ~np.isnan(flat[:, 0])
    f0 = np.where(fixed[:, None], flat, 0.0)
    Bi, Bf = B[:, ~fixed], B[:, fixed]
    D = _smooth_op(nu, nv)
    Di, rd = D[:, ~fixed], -(D[:, fixed] @ f0[fixed])
    lam = SMOOTH * len(X) / (nu * nv)
    M = (Bi.T @ Bi + lam * Di.T @ Di).tocsc()
    rhs = X - Bf @ f0[fixed]
    if EFF_SPLU:
        # (one factorisation, three solves: SuperLU's, as spsolve's own, so the same numbers)
        lu = splu(M)
        flat[~fixed] = np.c_[[lu.solve(Bi.T @ rhs[:, q] + lam * Di.T @ rd[:, q]) for q in range(3)]].T
    else:
        flat[~fixed] = np.c_[[spsolve(M, Bi.T @ rhs[:, q] + lam * Di.T @ rd[:, q]) for q in range(3)]].T
    return flat.reshape(nu, nv, 3)


def _tangent_fit(uv, X, G, grid, tu, tv):
    nu, nv = grid.shape[:2]
    Su, Sv = evaluate(G, tu, tv, uv[:, 0], uv[:, 1], du=1), evaluate(G, tu, tv, uv[:, 0], uv[:, 1], dv=1)
    nrm = np.cross(Su, Sv)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-30)[:, None]
    B = _design(uv, tu, tv)
    flat = grid.reshape(-1, 3)
    fixed = ~np.isnan(flat[:, 0])
    f0 = np.where(fixed[:, None], flat, 0.0)
    Bi, Bf = B[:, ~fixed].tocsr(), B[:, fixed]
    p = Bi.shape[1]
    A_t = sp.hstack([sp.diags(nrm[:, q]) @ Bi for q in range(3)]).tocsr()
    known = Bf @ f0[fixed]
    b_t = np.einsum("ij,ij->i", nrm, X - known)
    A_p = sp.block_diag([Bi, Bi, Bi]).tocsr()
    b_p = np.r_[[(X - known)[:, q] for q in range(3)]].ravel()
    D = _smooth_op(nu, nv)
    Di, rd = D[:, ~fixed], -(D[:, fixed] @ f0[fixed])
    D3 = sp.block_diag([Di, Di, Di]).tocsr()
    lam = SMOOTH * len(X) / (nu * nv)
    M = (A_t.T @ A_t + W_PD * A_p.T @ A_p + lam * D3.T @ D3).tocsc()
    c = spsolve(M, A_t.T @ b_t + W_PD * A_p.T @ b_p + lam * D3.T @ np.r_[rd[:, 0], rd[:, 1], rd[:, 2]])
    out = flat.copy()
    out[~fixed] = np.c_[c[:p], c[p:2 * p], c[2 * p:]]
    return out.reshape(nu, nv, 3)


def _evaluate3(G, tu, tv, u, v):
    """(EFF_BASIS) evaluate's S, Su and Sv at the same points, each point basis built once: S and Sv share u's value
    basis, S and Su v's. The same arithmetic as three evaluate calls."""
    if _os.environ.get("DESIGN_QF_SPARSE") == "1":
        cu0, wu0 = _rows4(_basis(u, tu))
        cu1, wu1 = _rows4(_dbasis_sparse(u, tu))
        cv0, wv0 = _rows4(_basis(v, tv))
        cv1, wv1 = _rows4(_dbasis_sparse(v, tv))
        at = lambda cu, wu, cv, wv: np.einsum("na,nb,nabk->nk", wu, wv, G[cu[:, :, None], cv[:, None, :]])
        return at(cu0, wu0, cv0, wv0), at(cu1, wu1, cv0, wv0), at(cu0, wu0, cv1, wv1)
    Bu0, Bu1 = _basis(u, tu).toarray(), _dbasis(u, tu)
    Bv0, Bv1 = _basis(v, tv).toarray(), _dbasis(v, tv)
    at = lambda Bu, Bv: np.einsum("ni,ijk,nj->nk", Bu, G, Bv)
    return at(Bu0, Bv0), at(Bu1, Bv0), at(Bu0, Bv1)


def _correct(uv, X, G, tu, tv, steps=4):
    """parameter correction: each point's (u, v) moved to its foot on the surface (Newton steps, clipped)."""
    u, v = uv[:, 0].copy(), uv[:, 1].copy()
    for _ in range(steps):
        if EFF_BASIS:
            S, Su, Sv = _evaluate3(G, tu, tv, u, v)
        else:
            S = evaluate(G, tu, tv, u, v)
            Su = evaluate(G, tu, tv, u, v, du=1)
            Sv = evaluate(G, tu, tv, u, v, dv=1)
        r = X - S
        a, b, c = (Su * Su).sum(1), (Su * Sv).sum(1), (Sv * Sv).sum(1)
        e, f = (Su * r).sum(1), (Sv * r).sum(1)
        det = a * c - b * b
        dU = np.where(det > 1e-30, (c * e - b * f) / np.maximum(det, 1e-30), 0)
        dV = np.where(det > 1e-30, (a * f - b * e) / np.maximum(det, 1e-30), 0)
        u = np.clip(u + np.clip(dU, -0.05, 0.05), 0, 1)
        v = np.clip(v + np.clip(dV, -0.05, 0.05), 0, 1)
    return np.c_[u, v]


def _fit_grid(uv0, X, sides, cor, mu, mv, ku, kv, q):
    tu, tv = knots(mu, ku, q[0]), knots(mv, kv, q[1])
    grid, res = _border_grid(sides, cor, tu, tv)
    G = _point_fit(uv0, X, grid, tu, tv)
    uv = uv0.copy()
    for _ in range(ROUNDS):
        uv = _correct(uv, X, G, tu, tv)
        G = _tangent_fit(uv, X, G, grid, tu, tv)
    uv = _correct(uv, X, G, tu, tv, steps=6)
    r = np.linalg.norm(X - evaluate(G, tu, tv, uv[:, 0], uv[:, 1]), axis=1)
    return dict(mu=mu, mv=mv, tu=tu, tv=tv, G=G, uv=uv, r=r, side_fit=res)


def _empty_cols(q, t):
    """span columns (distinct knots) holding none of the parameters q"""
    ks = np.unique(t)
    c = np.bincount(np.clip(np.searchsorted(ks, q, side="right") - 1, 0, len(ks) - 2), minlength=len(ks) - 1)
    return int((c == 0).sum())


def _len(P):
    return float(np.linalg.norm(np.diff(np.asarray(P), axis=0), axis=1).sum())


def _row_caps(uv, X, T, Lu, Lv):
    """spans a direction can hold: its length over the median length of the mesh edges running that way."""
    E = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    d = uv[E[:, 1]] - uv[E[:, 0]]
    alu = np.abs(d[:, 0]) * Lu >= np.abs(d[:, 1]) * Lv
    su = np.median(np.abs(d[alu, 0]) * Lu) if alu.any() else Lu
    sv = np.median(np.abs(d[~alu, 1]) * Lv) if (~alu).any() else Lv
    return max(1, int(np.ceil(Lu / max(su, 1e-9)))), max(1, int(np.ceil(Lv / max(sv, 1e-9))))


def _crowded(C, XN, T, sides):
    """per direction, the corners' parameters where the map crowds them (at uniform knots with as many spans as the
    direction's rows allow, at most 16, the fullest span holds more than UNEVEN times the emptiest), else None."""
    Lu = 0.5 * (_len(sides[0]["P"]) + _len(sides[2]["P"]))
    Lv = 0.5 * (_len(sides[1]["P"]) + _len(sides[3]["P"]))
    caps = _row_caps(C, XN, T, Lu, Lv)
    out = []
    for k in (0, 1):
        m = int(max(2, min(16, caps[k])))
        c = np.bincount(np.minimum((C[:, k] * m).astype(int), m - 1), minlength=m)
        out.append(C[:, k].copy() if c.max() / max(c.min(), 1) > UNEVEN else None)
    return out


def _surface_samples(c):
    def g(t):
        ks = np.unique(t)
        s = np.concatenate([np.linspace(a, b, SAMPLES, endpoint=False) for a, b in zip(ks[:-1], ks[1:])] + [[ks[-1]]])
        return np.interp(np.linspace(0, len(s) - 1, SAMPLES_MAX), np.arange(len(s)), s) if len(s) > SAMPLES_MAX else s
    gu, gv = g(c["tu"]), g(c["tv"])
    UV = np.array([(u, v) for u in gu for v in gv])
    return evaluate(c["G"], c["tu"], c["tv"], UV[:, 0], UV[:, 1])


_PROX = [None, None, None]     # (EFF_EXCESS) the last cluster's corners, triangles and their trimesh


def _proximity(Xm, Tm):
    """the trimesh (and the proximity index it builds) over a cluster's own triangles, built once for the cluster's
    surface-excess measures: a new one for each measure gave the same answers (efficiency review N9, G-c)"""
    import trimesh
    if not EFF_EXCESS:
        return trimesh.Trimesh(Xm, Tm, process=False)
    if _PROX[0] is not Xm or _PROX[1] is not Tm:
        _PROX[:] = [Xm, Tm, trimesh.Trimesh(Xm, Tm, process=False)]
    return _PROX[2]


def surface_excess(c, mesh):
    """the largest surface-side excess: each surface sample's distance to the nearest mesh triangle less that
    triangle's estimated sag."""
    import trimesh
    Xm, Tm, est = mesh
    _, d, tri = trimesh.proximity.closest_point(_proximity(Xm, Tm), _surface_samples(c))
    return float((d - est[tri]).max())


def _greedy(uv0, X, sides, cor, ku, kv, N, ok, score, q):
    cur = _fit_grid(uv0, X, sides, cor, 2, 2, ku, kv, q)
    while not ok(cur):
        tries = [(cur["mu"] * 2, cur["mv"]), (cur["mu"], cur["mv"] * 2)]
        tries = [(a, b) for a, b in tries if (len(knots(a, ku)) - 4) * (len(knots(b, kv)) - 4) <= N / 3]
        tries = [_fit_grid(uv0, X, sides, cor, a, b, ku, kv, q) for a, b in tries]
        # (a refinement leaving a span column with no corners is refused: 00004741's hull went 19 x 131 and 36 mm off)
        tries = [c for c in tries if all(_empty_cols(c["uv"][:N, d], c["tu" if d == 0 else "tv"]) == 0 for d in (0, 1))]
        if not tries:
            break
        cur = min(tries, key=score)
    return cur


def fit(uv0, X, sides, cor, N, T, mesh):
    """the face over the data X (N corners, then the lifted centres) at first parameters uv0."""
    ku = _pooled(side_kinks(sides[0]["P"], sides[0]["t"]) + [1 - k for k in side_kinks(sides[2]["P"], sides[2]["t"])])
    kv = _pooled(side_kinks(sides[1]["P"], sides[1]["t"]) + [1 - k for k in side_kinks(sides[3]["P"], sides[3]["t"])])
    ok = lambda c: c["r"][:N].max() <= DEV and (N == len(X) or np.percentile(c["r"][N:], 99) <= LIFT_DEV)
    score = lambda c: max(c["r"][:N].max() / DEV, (np.percentile(c["r"][N:], 99) / LIFT_DEV) if N < len(X) else 0)
    cur = _greedy(uv0, X, sides, cor, ku, kv, N, ok, score, (None, None))
    cur["knots_at"] = "uniform"
    if not ok(cur):
        qu, qv = _crowded(uv0[:N], X[:N], T, sides)
        if qu is not None or qv is not None:
            # a second layout on demand, chosen by the surface-side samples (the corner residual kept the worse fit)
            alt = _greedy(uv0, X, sides, cor, ku, kv, N, ok, score, (qu, qv))
            alt["knots_at"] = "quantile " + "u" * (qu is not None) + "v" * (qv is not None)
            sx_alt, sx_cur = surface_excess(alt, mesh), surface_excess(cur, mesh)
            if sx_alt < sx_cur:
                cur = alt
            if EFF_EXCESS:
                # (the kept layout's own excess, for rule B to read instead of measuring it again; dropped if the
                # surface is turned over, whose samples then fall elsewhere by a last bit)
                cur["_sx"] = sx_alt if cur is alt else sx_cur
    return cur


# ----------------------------------------------------------------------------------------------------------------
# the region: corners, map, sides, lifted centres
# ----------------------------------------------------------------------------------------------------------------

def corner_normals(X, T):
    fn = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]])   # (length twice the area: area weighting)
    n = np.zeros_like(X)
    for k in range(3):
        np.add.at(n, T[:, k], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-30)[:, None]


def lifted_centres(X, T):
    """each triangle's centre moved by its estimated sag onto the true surface, and that sag: for an edge i-j,
    q = (p_j - p_i).(n_i - n_j) is about the curvature times its length squared, and the centre of a triangle on
    z = (k/2)(x^2 + y^2) lies k/18 x the sum of its squared edges off the surface."""
    n = corner_normals(X, T)
    q = 0.0
    for k in range(3):
        i, j = T[:, k], T[:, (k + 1) % 3]
        q = q + np.einsum("ij,ij->i", X[j] - X[i], n[i] - n[j])
    c = X[T].mean(1)
    nc = n[T].sum(1)
    nc /= np.maximum(np.linalg.norm(nc, axis=1), 1e-30)[:, None]
    return c - (q / 18.0)[:, None] * nc, np.abs(q) / 18.0


def corners_of(loop, X, outside):
    """four corners of the outline loop: where the neighbour across it changes, when it changes four times, else
    the sharpest turns kept apart along the loop."""
    n = len(loop)
    change = [i for i in range(n) if outside[i] != outside[i - 1]]
    if len(change) == 4:
        return sorted(change)
    P = X[loop]
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([P, P[:1]]), axis=0), axis=1))]
    per = L[-1]

    def at(x):
        x = x % per
        return np.array([np.interp(x, L, np.r_[P[:, q], P[0, q]]) for q in range(3)])

    def turn(i):
        # over CORNER_WIN of the perimeter either side, not a few mesh vertices: on a dense outline those are noise
        # (00001703 f8: the true corners turn 73-116 deg over 3%, the false neighbour changes 1-30)
        a, b = P[i] - at(L[i] - CORNER_WIN * per), at(L[i] + CORNER_WIN * per) - P[i]
        return np.arccos(np.clip(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-30), -1, 1))
    cand = sorted(change if len(change) >= 4 else list(range(n)), key=lambda i: -turn(i))
    chosen = []
    for i in cand:
        if all(min(abs(L[i] - L[j]), per - abs(L[i] - L[j])) > CORNER_APART * per for j in chosen):
            chosen.append(i)
        if len(chosen) == 4:
            break
    return sorted(chosen)


def _mean_value_laplacian(X, T):
    n = len(X)
    I, J, W = [], [], []
    for k in range(3):
        i, j, l = T[:, k], T[:, (k + 1) % 3], T[:, (k + 2) % 3]
        eij, eil = X[j] - X[i], X[l] - X[i]
        lij, lil = np.linalg.norm(eij, axis=1), np.linalg.norm(eil, axis=1)
        cosa = np.clip(np.einsum("ij,ij->i", eij, eil) / np.maximum(lij * lil, 1e-30), -1, 1)
        t = np.tan(np.arccos(cosa) / 2)
        I += [i, i]
        J += [j, l]
        W += [t / np.maximum(lij, 1e-30), t / np.maximum(lil, 1e-30)]
    A = sp.coo_matrix((np.concatenate(W), (np.concatenate(I), np.concatenate(J))), shape=(n, n)).tocsr()
    return sp.diags(np.asarray(A.sum(1)).ravel()) - A


def square_map(X, T, loop, cs):
    n = len(loop)
    uv = np.zeros((len(X), 2))
    fixed = np.zeros(len(X), bool)
    sq = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float)
    for s in range(4):
        a, b = cs[s], cs[(s + 1) % 4]
        idx = [loop[(a + k) % n] for k in range(((b - a) % n) + 1)]
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X[idx], axis=0), axis=1))]
        uv[idx] = sq[s] + np.outer(L / L[-1], sq[(s + 1) % 4] - sq[s])
        fixed[idx] = True
    Lp = _mean_value_laplacian(X, T)
    free = ~fixed
    rhs = -(Lp[free][:, fixed] @ uv[fixed])
    Lf = Lp[free][:, free].tocsc()
    if EFF_SPLU:
        lu = splu(Lf)
        uv[free] = np.c_[lu.solve(rhs[:, 0]), lu.solve(rhs[:, 1])]
    else:
        uv[free] = np.c_[spsolve(Lf, rhs[:, 0]), spsolve(Lf, rhs[:, 1])]
    return uv


def _onto(prim, P):
    """points moved onto a simple surface along its normal (its distance is unsigned: the nearer way each step)."""
    P = np.asarray(P, float).copy()
    for _ in range(3):
        d = prim.distance(P)
        n = prim.normal(P)
        a, b = P - d[:, None] * n, P + d[:, None] * n
        P = np.where((prim.distance(a) <= prim.distance(b))[:, None], a, b)
    return P


def _loop(T):
    """the outline of a disk's triangles as one ordered vertex loop with the triangle on each edge, or None."""
    E = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    tri = np.tile(np.arange(len(T)), 3)
    key = np.sort(E, axis=1)
    _, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    inv = inv.ravel()
    border = cnt[inv] == 1
    if not border.any():
        return None
    nxt = {int(a): (int(b), int(t)) for (a, b), t in zip(E[border], tri[border])}
    if len(nxt) != int(border.sum()):
        return None          # (a vertex on the outline twice: not a disk)
    start = next(iter(nxt))
    loop, own, v = [], [], start
    while True:
        loop.append(v)
        b, t = nxt[v]
        own.append(t)
        v = b
        if v == start:
            break
        if len(loop) > len(nxt):
            return None
    if len(loop) != len(nxt):
        return None          # (more than one loop: a hole)
    return loop, own


# ----------------------------------------------------------------------------------------------------------------
# the surface the engine sees
# ----------------------------------------------------------------------------------------------------------------

class QuadSurface:
    """One face's B-spline (to the engine a freeform surface like MMM's cells: geom, distance, normal)."""
    kind = "freeform"
    rank = 5

    def __init__(self, G, tu, tv, dev):
        self.G, self.tu, self.tv, self.dev = G, tu, tv, dev
        self._geom = None
        self._bare = None

    def bare(self):
        """the fitted surface itself, over [0, 1] x [0, 1]"""
        if self._bare is None:
            from OCP.Geom import Geom_BSplineSurface
            from OCP.gp import gp_Pnt
            from OCP.collections import Array1_double, Array1_int, Array2_gp_Pnt
            nu, nv, _ = self.G.shape
            poles = Array2_gp_Pnt(1, nu, 1, nv)
            for i in range(nu):
                for j in range(nv):
                    poles.SetValue(i + 1, j + 1, gp_Pnt(*map(float, self.G[i, j])))

            def kv(t):
                ks, ms = np.unique(np.round(t, 12), return_counts=True)
                a, b = Array1_double(1, len(ks)), Array1_int(1, len(ks))
                for i, (k, m) in enumerate(zip(ks, ms)):
                    a.SetValue(i + 1, float(k))
                    b.SetValue(i + 1, int(m))
                return a, b
            ku, mu = kv(self.tu)
            kvv, mv = kv(self.tv)
            self._bare = Geom_BSplineSurface(poles, ku, kvv, mu, mv, K, K)
        return self._bare

    def geom(self):
        """the surface carried on a little beyond its four sides, so the face's trims and their projections never
        fall off it"""
        if self._geom is None:
            from OCP.GeomLib import GeomLib
            S = self.bare().Copy()
            from OCP.Geom import Geom_BSplineSurface
            S = Geom_BSplineSurface.DownCast(S) if hasattr(Geom_BSplineSurface, "DownCast") else S
            size = float(np.linalg.norm(self.G.reshape(-1, 3).max(0) - self.G.reshape(-1, 3).min(0)))
            for inU in (True, False):
                for after in (True, False):
                    try:
                        GeomLib.ExtendSurfByLength_s(S, EXTEND * size, 2, inU, after)
                    except Exception as e:  # an edge that won't extend stays as it is
                        faults.caught(e)
            self._geom = S
        return self._geom

    def distance(self, P):
        from OCP.GeomAPI import GeomAPI_ProjectPointOnSurf
        from OCP.gp import gp_Pnt
        P = np.atleast_2d(P)
        g = self.geom()
        out = np.zeros(len(P))
        pr = GeomAPI_ProjectPointOnSurf()
        for i, p in enumerate(P):
            pr.Init(gp_Pnt(*map(float, p)), g)
            out[i] = pr.LowerDistance() if pr.NbPoints() else np.inf
        return out

    def normal(self, P):
        from OCP.GeomAPI import GeomAPI_ProjectPointOnSurf
        from OCP.GeomLProp import GeomLProp_SLProps
        from OCP.gp import gp_Pnt
        P = np.atleast_2d(P)
        g = self.geom()
        out = np.zeros((len(P), 3))
        pr = GeomAPI_ProjectPointOnSurf()
        for i, p in enumerate(P):
            pr.Init(gp_Pnt(*map(float, p)), g)
            if pr.NbPoints():
                u, v = pr.LowerDistanceParameters()
                lp = GeomLProp_SLProps(g, u, v, 1, 1e-9)
                if lp.IsNormalDefined():
                    d = lp.Normal()
                    out[i] = (d.X(), d.Y(), d.Z())
        return out

    def degenerate(self, ext):
        return False

    def same_as(self, o, tol, ext):
        return False

    def describe(self):
        return f"quad face {self.G.shape[0]}x{self.G.shape[1]}"


# ----------------------------------------------------------------------------------------------------------------
# rule B on the built surface
# ----------------------------------------------------------------------------------------------------------------

def _true_distances(S, P, uv, far):
    """each point's distance to the surface S: from its own parameters (local), again globally where farther than
    far (a local projection can land on the wrong spot)."""
    from OCP.GeomAdaptor import GeomAdaptor_Surface
    from OCP.ShapeAnalysis import ShapeAnalysis_Surface
    from OCP.gp import gp_Pnt, gp_Pnt2d
    sas = ShapeAnalysis_Surface(S)
    d = np.empty(len(P))
    for i, (p, q) in enumerate(zip(P, uv)):
        pt = gp_Pnt(*map(float, p))
        sas.NextValueOfUV(gp_Pnt2d(float(q[0]), float(q[1])), pt, 1e-9, -1.0)
        d[i] = sas.Gap()
        if d[i] > far[i]:
            sas.ValueOfUV(pt, 1e-7)
            d[i] = min(d[i], sas.Gap())
    return d


INSIDE_W = np.array([[1 / 3, 1 / 3, 1 / 3], [2 / 3, 1 / 6, 1 / 6], [1 / 6, 2 / 3, 1 / 6], [1 / 6, 1 / 6, 2 / 3]])
# (excess="inside": each triangle sampled at its centre and two thirds of the way toward each corner, through its
# corners' fitted parameters: for a surface spanning more than the face, Profile Surfaces' ruled.py wide fit)


def inside_excess(cur, mesh, X, N, T):
    """the largest excess of the surface over the face's own triangles: INSIDE_W's points of each triangle of T (over
    X), mapped through its corners' fitted (u, v), each one's distance to the nearest mesh triangle less that
    triangle's sag."""
    import trimesh
    Xm, Tm, est = mesh
    uv = np.asarray(cur["uv"][:N])[np.asarray(T)]                  # triangles x 3 corners x 2
    UV = np.einsum("wc,tcd->twd", INSIDE_W, uv).reshape(-1, 2)
    P = evaluate(cur["G"], cur["tu"], cur["tv"], UV[:, 0], UV[:, 1])
    _, d, tri = trimesh.proximity.closest_point(_proximity(Xm, Tm), P)
    return float((d - est[tri]).max())


def rule_b(qs, cur, X, N, Lc, est, mesh, excess="surface", T=None, stop_early=False):
    """the mesh-only pass rule on the built surface, with its measures. excess: "surface" (the surface sampled from
    its own side, as built) or "inside" (only over the face's own triangles T, for a surface spanning more than the
    face). stop_early: the tests in order of cost (corners, lifted centres, excess), returning at the first that fails,
    the measures not taken set to None; the verdict is the same."""
    S = qs.bare()
    lim = max(LIFT_MIN, 0.5 * float(np.percentile(est, 99)))
    slim = max(SURF_MIN, 2 * float(est.max()))
    out = dict(corner_max=None, lift_99=None, lift_max=None, lift_limit=lim, surf_excess=None, surf_limit=slim)
    dc = _true_distances(S, X[:N], cur["uv"][:N], np.full(N, CORNER_MAX))
    out["corner_max"] = float(dc.max())
    if stop_early and not dc.max() <= CORNER_MAX:
        out["passed"] = False
        return out
    dl = _true_distances(S, Lc, cur["uv"][N:], est + 0.01)
    out.update(lift_99=float(np.percentile(dl, 99)), lift_max=float(dl.max()))
    if stop_early and not (out["lift_99"] <= lim and out["lift_max"] <= LIFT_SPREAD * lim):
        out["passed"] = False
        return out
    if excess == "inside":
        sx = inside_excess(cur, mesh, X, N, T)
    elif EFF_EXCESS and cur.get("_sx") is not None:
        sx = cur["_sx"]
    else:
        sx = surface_excess(cur, mesh)
    out["surf_excess"] = sx
    out["passed"] = bool(dc.max() <= CORNER_MAX and out["lift_99"] <= lim and out["lift_max"] <= LIFT_SPREAD * lim
                         and sx <= slim)
    return out


def _before(regs, members, X, gv, Lc, lab_local):
    """how close the pieces were (corners and lifted centres, by each piece's own surface's distance)."""
    dc, dl = [], []
    for k, ri in enumerate(members):
        prim = regs[ri].prim
        try:
            sel = lab_local == k
            dl.append(prim.distance(Lc[sel]))
            dc.append(prim.distance(X[np.unique(gv[sel])]))
        except Exception as e:  # a surface that can't measure here: left out of the comparison, said so
            faults.caught(e)
            return None
    dc, dl = np.concatenate(dc), np.concatenate(dl)
    return dict(corner_max=float(dc.max()), lift_99=float(np.percentile(dl, 99)), lift_max=float(dl.max()))


# ----------------------------------------------------------------------------------------------------------------
# the pass in the Segmenter
# ----------------------------------------------------------------------------------------------------------------

def _takeable(prim):
    """a freeform piece that may be replaced: MMM's freeform cells and our front end's locked freeform patches (a
    fallback fit, not an exact face); never a sweep (its profile is designed), a pipe or an extrusion of ours."""
    if getattr(prim, "kind", None) != "freeform" or hasattr(prim, "motion") or isinstance(prim, QuadSurface):
        return False
    if getattr(prim, "locked", False):
        return getattr(getattr(prim, "model", None), "kind", None) == "freeform"
    from .freeform import FreeformSurface
    return isinstance(prim, FreeformSurface)


def _clusters(seg, take):
    """connected sets of takeable triangles, joined only across smooth edges (at most SMOOTH_DEG)."""
    from scipy import sparse
    from scipy.sparse.csgraph import connected_components
    nf = len(seg.F)
    rows = np.repeat(np.arange(nf), 3)
    cols = seg.nb.reshape(-1)
    m = cols >= 0
    rows, cols = rows[m], cols[m]
    m = take[rows] & take[cols] & ((seg.fn[rows] * seg.fn[cols]).sum(1) >= np.cos(np.radians(SMOOTH_DEG)))
    G = sparse.coo_matrix((np.ones(int(m.sum()), dtype=np.int8), (rows[m], cols[m])), shape=(nf, nf))
    _, comp = connected_components(G, directed=False)
    return [np.nonzero((comp == c) & take)[0] for c in np.unique(comp[take])]


def _try(seg, faces, regs, lab):
    """(new region, trace row) for one cluster, or (None, trace row) when it is left as it is."""
    from .cad import Region
    row = dict(triangles=int(len(faces)))
    members = sorted(set(int(x) for x in lab[faces]))
    row["pieces"] = len(members)
    if len(members) < 2:
        row["left"] = "one piece already"
        return None, row
    if any(len(regs[r].faces) != int(np.isin(regs[r].faces, faces).sum()) for r in members):
        row["left"] = "a piece reaches outside the smooth area"
        return None, row
    gv = seg.F[faces]
    verts, inv = np.unique(gv, return_inverse=True)
    T = inv.reshape(-1, 3)
    X = np.asarray(seg.V[verts], float)
    N = len(X)
    row["corners"] = N
    if N < MIN_CORNERS:
        row["left"] = "too few corners"
        return None, row
    lp = _loop(T)
    if lp is None:
        if TRACE:
            row["centres"] = np.round(seg.V[seg.F[faces]].mean(1), 4).tolist()
        row["left"] = "not a disk"
        return None, row
    loop, own = lp
    # the region across each outline edge (-1: the mesh's own open border)
    inside = np.zeros(len(seg.F), bool)
    inside[faces] = True
    across = []
    for i, (v, t) in enumerate(zip(loop, own)):
        f = faces[t]
        a, w = int(verts[v]), int(verts[loop[(i + 1) % len(loop)]])
        nbr = -1
        for k in range(3):
            g = int(seg.nb[f, k])
            if g >= 0 and not inside[g] and a in seg.F[g] and w in seg.F[g]:
                nbr = int(lab[g])
        across.append(nbr)
    cs = corners_of(loop, X, across)
    if TRACE:
        row.update(centres=np.round(seg.V[seg.F[faces]].mean(1), 4).tolist(), corner_at=np.round(X[[loop[c] for c in cs]], 4).tolist(),
                   changes=sum(1 for i in range(len(across)) if across[i] != across[i - 1]))
    if len(cs) < 4:
        row["left"] = "no four corners"
        return None, row
    uv = square_map(X, T, loop, cs)
    e1, e2 = uv[T[:, 1]] - uv[T[:, 0]], uv[T[:, 2]] - uv[T[:, 0]]
    a2 = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
    folds = int((np.sign(a2) != np.sign(np.median(a2))).sum())
    row["folds"] = folds
    # (a few folded triangles at the outline are mended by the parameter correction, and rule B judges the result:
    # offline, faces with 2 folds of 4,904 passed the known-answer audit; a map folding more is a wrong corner choice)
    if folds > FOLD_SHARE * len(T):
        row["left"] = "the map folds"
        return None, row
    n = len(loop)
    sides, cor, kinds = [], [], []
    exact_keys = []
    for s in range(4):
        idx = [loop[(cs[s] + i) % n] for i in range((cs[(s + 1) % 4] - cs[s]) % n + 1)]
        nb_ = set(across[(cs[s] + i) % n] for i in range(len(idx) - 1))
        P = X[idx]
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        t = L / max(L[-1], 1e-30)
        tq = np.linspace(0, 1, SIDE_SAMPLES)
        Pq = np.c_[[np.interp(tq, t, P[:, q]) for q in range(3)]].T
        exact = False
        if len(nb_) == 1:
            j = next(iter(nb_))
            if j >= 0 and regs[j].kind in SIMPLE:
                exact_keys.append(f"{s}:{_prim_key(regs[j].prim)}")
                # one exact neighbour holds the whole side: the side lies on its surface (the chords between corners
                # don't), so the resampled chords go onto it; its two end corners stay where they are
                Pq = _onto(regs[j].prim, Pq)
                Pq[0], Pq[-1] = P[0], P[-1]
                exact = True
        sides.append(dict(P=Pq, t=tq, exact=exact))
        cor.append(X[idx[0]])
        kinds.append("exact" if exact else ("outline" if nb_ == {-1} else "neighbour"))
    row["sides"] = kinds
    Lc, est = lifted_centres(X, T)
    Xa, uva = np.vstack([X, Lc]), np.vstack([uv, uv[T].mean(1)])
    mesh = (X, T, est)
    if RULED_HOOK is not None and not _AGAIN[0]:
        info = dict(seg=seg, faces=faces, members=members, X=X, T=T, N=N, loop=loop, own=own, across=across, cs=cs,
                    uv=uv, sides=sides, cor=cor, kinds=kinds, Lc=Lc, est=est, mesh=mesh, Xa=Xa, uva=uva)
        # (an exception here is the cluster's failure, caught by run: it is left as it was, not handed to the fit)
        claimed = RULED_HOOK(seg, info)
        if claimed is not None:
            row["left"] = "claimed by the ruled test"
            return claimed, row
    use_cache = _os.environ.get("DESIGN_QF_CACHE") == "1" and not _AGAIN[0]
    if use_cache:
        key = _cache_key(seg, faces, across, exact_keys)
        hit = _CACHE.get(key)
        if hit is not None:
            qs_c, row_c = hit
            if keptcheck.ON:
                _AGAIN[0] = True
                try:
                    reg_f = _try(seg, faces, regs, lab)[0]
                finally:
                    _AGAIN[0] = False
                keptcheck.same("quad faces", *(None if q is None else (q.G, q.tu, q.tv, q.dev)
                                               for q in (qs_c, None if reg_f is None else reg_f.prim)), f"{len(faces)} triangles")
            row.update({k: v for k, v in row_c.items() if k not in row})
            row["cached"] = True
            if qs_c is None:
                return None, row
            # (a fresh surface, not the one the other segmentation's region holds: nothing is shared between them)
            qs_n = QuadSurface(qs_c.G.copy(), qs_c.tu.copy(), qs_c.tv.copy(), qs_c.dev)
            reg = Region(qs_n, np.asarray(faces, dtype=np.int64), 1.0, False)
            reg.parts = [regs[r] for r in members]
            reg.pooled = True
            return reg, row
    cur = fit(uva, Xa, sides, cor, N, T, mesh)
    G, tu, tv, uvf = cur["G"], cur["tu"], cur["tv"], cur["uv"]
    # orientation: the surface's normal (Su x Sv) along the triangles' own (a region's sense stays +1)
    cu = uvf[N:]
    nr = np.cross(evaluate(G, tu, tv, cu[:, 0], cu[:, 1], du=1), evaluate(G, tu, tv, cu[:, 0], cu[:, 1], dv=1))
    if float((nr * seg.fn[faces]).sum()) < 0:
        G, tv = G[:, ::-1].copy(), 1 - tv[::-1]
        uvf = np.c_[uvf[:, 0], 1 - uvf[:, 1]]
        cur.update(G=G, tv=tv, uv=uvf)
        cur.pop("_sx", None)
    qs = QuadSurface(G, tu, tv, float(cur["r"][:N].max()))
    row.update(poles=list(G.shape[:2]), knots_at=cur["knots_at"], side_fit=cur["side_fit"])
    # (DESIGN_QF_LEAN: stop at rule B's first failing test, and measure the old pieces (_before) only for the trace,
    # which alone reads them; the verdicts are the same. Second efficiency review, N7 and N8)
    lean = _os.environ.get("DESIGN_QF_LEAN") == "1" and not TRACE
    rb = rule_b(qs, cur, X, N, Lc, est, mesh, stop_early=lean)
    row["after"] = rb
    if not lean:
        lab_local = np.searchsorted(np.array(members), lab[faces])
        row["before"] = _before(regs, members, X, inv.reshape(-1, 3), Lc, lab_local)
    if not rb["passed"]:
        row["left"] = "rule B failed"
        if use_cache:
            _remember(key, None, row)
        return None, row
    if use_cache:
        _remember(key, qs, dict(row, replaced=True))
    reg = Region(qs, np.asarray(faces, dtype=np.int64), 1.0, False)
    # (the pieces it replaces, to go back to if its face doesn't build: the build rounds' pooled-surface path)
    reg.parts = [regs[r] for r in members]
    reg.pooled = True
    row["replaced"] = True
    return reg, row


def run(seg):
    """the pass: every takeable smooth disk with four corners tried as one face; returns how many were replaced."""
    regs, lab = seg.regions, seg.label
    take_r = np.array([_takeable(r.prim) for r in regs] + [False], dtype=bool)
    take = take_r[np.where(lab >= 0, lab, len(regs))]
    if not take.any():
        return 0
    new, gone, rows = [], set(), []
    for faces in _clusters(seg, take):
        try:
            reg, row = _try(seg, faces, regs, lab)
        except Exception as e:  # one cluster's failure leaves it as it was
            faults.caught(e)
            reg, row = None, dict(triangles=int(len(faces)), left=f"failed: {type(e).__name__}: {e}")
        rows.append(row)
        if reg is not None:
            new.append(reg)
            gone |= {int(x) for x in np.unique(lab[faces])}
    if TRACE:
        with open(TRACE, "a") as fh:
            for row in rows:
                fh.write(json.dumps(row, default=float) + "\n")
    if not new:
        return 0
    keep = [i for i in range(len(regs)) if i not in gone]
    out = [regs[i] for i in keep] + new
    new_lab = np.full(len(seg.F), -1, dtype=np.int64)
    for k, r in enumerate(out):
        new_lab[np.asarray(r.faces, dtype=np.int64)] = k
    seg.regions, seg.label = out, new_lab
    seg.quad_rows = rows
    return len(new)
