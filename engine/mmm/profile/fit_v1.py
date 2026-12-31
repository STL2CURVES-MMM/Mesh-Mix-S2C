# Engine copy (2026-12-23 22:14) of
# fit_v1.py, sha256 e7f2805770e1f958af927b61c3bcb59b27a83dd303f676177c7a8035647326ad.
# Every line below this header is that file, unchanged (it imports nothing of the engine).
# (its comments are shortened in this repository, so the sum no longer fits the text)
# (end of the engine copy's header)
"""not engine work (section 18:42): the free
piece's fit, version 1 = step 0c's fit_piece_v6, copied with its helpers so it stands
alone. Shared: never edited in place; a change is a new version beside it.

fit_piece(P, A_of, J) -> [(first, last, tangent angles or None)]
  P: a free piece's feet in order (m, 2); A_of(L): each chord's sag allowance under the file's read rule (section_v1.allowance);
  J: the corners' own allowance (8 floors). Each chord's bound is A_of(L) + J.
  - A crease where a foot turns by more than twice its two chords' cones (cone 2 atan(2 (A(L) + J) / L)).
  - Per part, a G1 cubic Hermite through the feet, tangent length = chord length. Its tangents are the ones nearest the circles
    through each foot and its neighbours that hold every chord's sag within its bound: a linear programme (scipy HiGHS) on the
    offset L (h10(u) sin d0 + h11(u) sin d1), linear in sin d; the sag is then checked exactly (the cubic's extremes) and the
    programme tightened where over, up to LP_TRIES solves.
  - Where the programme is infeasible, a crease at the foot a relaxed slack programme blames, then the parts fitted again; where
    nothing more can be cut, round-by-round easing (_ease_part) is the last resort.
  A part of fewer than three feet gets None (a line: the chord itself).
Checked on 75 planar true design edges (knownff): never worse than the chords, no false crease, at most 0.525 of the chords'
error. HermiteCurve(P, th) samples a part for between_chords (S, ts, nearest).
STATS counts parts, programmes held, infeasible, still over, creases added.
"""
import numpy as np
from scipy.spatial import cKDTree

VERSION = 1
SAMPLES_PER_CHORD = 256   # samples per chord of HermiteCurve (between_chords measures against them)
ROUNDS = 40               # rounds of easing tangents toward over-sagging chords in the last resort
LP_U = 31                 # interior samples per chord at which the linear programme holds the sag (checked exactly after)
LP_TRIES = 6              # solves per part: each later one tightens the chords the exact check found over, by their excess
STATS = {"parts": 0, "lp_held": 0, "lp_infeasible": 0, "lp_still_over": 0, "creases_infeasible": 0}


def ang(v):
    return float(np.arctan2(v[1], v[0]))


def wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def circle_tangent(P0, P1, P2, at):
    """the tangent direction (angle) at point `at` (0, 1 or 2) of the circle through three points; the chord's own when they line up"""
    a, b = P1 - P0, P2 - P1
    cross = a[0] * b[1] - a[1] * b[0]
    # (the one change from step 0c: three feet in a line to rounding gave a tiny cross product and a singular solve there, which
    # raised; a cross product under 1e-12 of the chords' product, or a solve that fails, is the chord's own direction)
    if abs(cross) <= 1e-12 * float(np.linalg.norm(a) * np.linalg.norm(b)):
        return ang(P2 - P0)
    A = np.array([[2 * (P1 - P0)[0], 2 * (P1 - P0)[1]], [2 * (P2 - P0)[0], 2 * (P2 - P0)[1]]])
    rhs = np.array([P1 @ P1 - P0 @ P0, P2 @ P2 - P0 @ P0])
    try:
        c = np.linalg.solve(A, rhs)
    except np.linalg.LinAlgError:
        return ang(P2 - P0)
    p = (P0, P1, P2)[at]
    r = p - c
    t = np.array([-r[1], r[0]]) if cross > 0 else np.array([r[1], -r[0]])
    return ang(t)


class HermiteCurve:
    """G1 cubic Hermite through feet P with tangent angles th, sampled densely (S, ts) with a nearest-point query"""

    def __init__(self, P, th):
        segs = []
        for k in range(len(P) - 1):
            L = float(np.linalg.norm(P[k + 1] - P[k]))
            m0 = L * np.array([np.cos(th[k]), np.sin(th[k])])
            m1 = L * np.array([np.cos(th[k + 1]), np.sin(th[k + 1])])
            u = np.linspace(0.0, 1.0, SAMPLES_PER_CHORD, endpoint=(k == len(P) - 2))[:, None]
            h00, h10, h01, h11 = 2 * u**3 - 3 * u**2 + 1, u**3 - 2 * u**2 + u, -2 * u**3 + 3 * u**2, u**3 - u**2
            segs.append(h00 * P[k] + h10 * m0 + h01 * P[k + 1] + h11 * m1)
        self.S = np.vstack(segs)
        self.ts = np.linspace(0.0, 1.0, len(self.S))
        self.closed = False
        self._tree = cKDTree(self.S)

    def nearest(self, Q):
        """(distance, parameter) of the nearest curve point: the nearest sample, then onto its two segments"""
        Q = np.asarray(Q, float)
        _, i = self._tree.query(Q)
        best_d = np.full(len(Q), np.inf)
        best_t = self.ts[i].copy()
        for lo in (i - 1, i):
            lo = np.clip(lo, 0, len(self.S) - 2)
            A, B = self.S[lo], self.S[lo + 1]
            AB = B - A
            u = np.clip(((Q - A) * AB).sum(1) / np.maximum((AB * AB).sum(1), 1e-300), 0.0, 1.0)
            dd = np.linalg.norm(Q - (A + u[:, None] * AB), axis=1)
            take = dd < best_d
            best_d[take] = dd[take]
            best_t[take] = self.ts[lo][take] + u[take] * (self.ts[lo + 1][take] - self.ts[lo][take])
        return best_d, best_t


def hermite_sag(P0, P1, t0, t1, n=65):
    """the Hermite's largest distance from its chord's line, sampled (the last resort's easing uses it); step 0c's, as written"""
    C = P1 - P0
    L = float(np.linalg.norm(C))
    if L <= 0:
        return 0.0
    m0 = L * np.array([np.cos(t0), np.sin(t0)])
    m1 = L * np.array([np.cos(t1), np.sin(t1)])
    u = np.linspace(0, 1, n)[:, None]
    H = (2 * u**3 - 3 * u**2 + 1) * P0 + (u**3 - 2 * u**2 + u) * m0 + (-2 * u**3 + 3 * u**2) * P1 + (u**3 - u**2) * m1
    nrm = np.array([-C[1], C[0]]) / L
    return float(np.abs((H - P0) @ nrm).max())


def hermite_sag_exact(P0, P1, t0, t1):
    """the Hermite's largest distance from the line of its chord, exactly: the offset is L (h10(u) sin d0 + h11(u) sin d1), a cubic
    in u whose extremes are the roots of a quadratic"""
    C = P1 - P0
    L = float(np.linalg.norm(C))
    if L <= 0:
        return 0.0
    c = ang(C)
    s0, s1 = np.sin(wrap(t0 - c)), np.sin(wrap(t1 - c))
    a3, a2, a1 = s0 + s1, -(2 * s0 + s1), s0
    us = [0.0, 1.0]
    qa, qb, qc = 3 * a3, 2 * a2, a1
    if abs(qa) > 1e-300:
        disc = qb * qb - 4 * qa * qc
        if disc >= 0:
            r = np.sqrt(disc)
            us += [(-qb - r) / (2 * qa), (-qb + r) / (2 * qa)]
    elif abs(qb) > 1e-300:
        us.append(-qc / qb)
    us = [u for u in us if 0.0 <= u <= 1.0]
    return float(L * max(abs(a3 * u**3 + a2 * u**2 + a1 * u) for u in us))


def _ease_part(P, a, b, cd, Al, Phi):
    """the last resort: tangents from the circles through each foot and its neighbours, eased round by round toward the direction
    that splits the foot's turn in proportion to its two chords' cones (at the ends, the chord). Returns (tangents, a crease foot
    or None)."""
    m = b - a + 1
    Q = P[a:b + 1]
    th = np.empty(m)
    for i in range(m):
        if i == 0:
            th[i] = circle_tangent(Q[0], Q[1], Q[2], 0)
        elif i == m - 1:
            th[i] = circle_tangent(Q[-3], Q[-2], Q[-1], 2)
        else:
            th[i] = circle_tangent(Q[i - 1], Q[i], Q[i + 1], 1)
    base = np.empty(m)
    base[0], base[-1] = cd[a], cd[b - 1]
    for i in range(1, m - 1):
        k = a + i
        base[i] = cd[k - 1] + wrap(cd[k] - cd[k - 1]) * Phi[k - 1] / (Phi[k - 1] + Phi[k])
    ratios = None
    for _ in range(ROUNDS + 1):
        ratios = np.array([hermite_sag(Q[j], Q[j + 1], th[j], th[j + 1]) / Al[a + j] for j in range(m - 1)])
        if ratios.max() <= 1.0:
            return th, None
        scale = np.ones(m)
        for j in np.nonzero(ratios > 1.0)[0]:
            f = 1.0 / ratios[j]
            scale[j] = min(scale[j], f)
            scale[j + 1] = min(scale[j + 1], f)
        th = base + scale * np.array([wrap(t - c) for t, c in zip(th, base)])
    j = int(np.argmax(ratios))
    cand = [i for i in (j, j + 1) if 0 < i < m - 1]
    if not cand:
        return th, None

    def load(i):
        k = a + i
        return abs(wrap(cd[k] - cd[k - 1])) / (Phi[k - 1] + Phi[k])
    return th, a + max(cand, key=load)


def _lp_part(P, a, b, cd, L, Al, th0):
    """the tangents nearest (least total turn) to th0 that hold every chord's Hermite sag within its allowance; None when
    infeasible (see the module's note)"""
    from scipy.optimize import linprog
    from scipy.sparse import coo_matrix
    m = b - a + 1
    Q = P[a:b + 1]
    U = np.linspace(0, 1, LP_U + 2)[1:-1]
    h10 = U**3 - 2 * U**2 + U
    h11 = U**3 - U**2
    T = Al[a:b].copy()
    th = None
    for _ in range(LP_TRIES):
        r_, c_, v_, rhs = [], [], [], []
        row = 0
        for j in range(m - 1):
            k = a + j
            e0 = wrap(th0[j] - cd[k])
            e1 = wrap(th0[j + 1] - cd[k])
            base = L[k] * (h10 * e0 + h11 * e1)
            for sgn in (1.0, -1.0):
                for q in range(len(U)):
                    r_ += [row, row]
                    c_ += [j, j + 1]
                    v_ += [sgn * L[k] * h10[q], sgn * L[k] * h11[q]]
                    rhs.append(T[j] - sgn * base[q])
                    row += 1
        for i in range(m):      # t_i >= |x_i|
            r_ += [row, row, row + 1, row + 1]
            c_ += [i, m + i, i, m + i]
            v_ += [1.0, -1.0, -1.0, -1.0]
            rhs += [0.0, 0.0]
            row += 2
        A = coo_matrix((v_, (r_, c_)), shape=(row, 2 * m)).tocsr()
        c = np.concatenate([np.zeros(m), np.ones(m)])
        bounds = [(None, None)] * m + [(0, None)] * m
        res = linprog(c, A_ub=A, b_ub=np.asarray(rhs), bounds=bounds, method="highs")
        if res.status != 0:
            return None
        th = th0 + res.x[:m]
        ratios = np.array([hermite_sag_exact(Q[j], Q[j + 1], th[j], th[j + 1]) / Al[a + j] for j in range(m - 1)])
        if ratios.max() <= 1.0:
            return th
        over = ratios > 1.0
        T[over] = T[over] / ratios[over] * (1 - 1e-6)
    return th


def _crease_foot(P, a, b, cd, L, Al, Phi):
    """for a part whose programme is infeasible: relax each chord's allowance by a slack and minimise the slacks' sum; the chord
    that needs the most slack, at its interior foot with the larger turn against its cones, is where no tangent holds"""
    from scipy.optimize import linprog
    from scipy.sparse import coo_matrix
    m = b - a + 1
    U = np.linspace(0, 1, LP_U + 2)[1:-1]
    h10 = U**3 - 2 * U**2 + U
    h11 = U**3 - U**2
    r_, c_, v_ = [], [], []
    row = 0
    for j in range(m - 1):
        for sgn in (1.0, -1.0):
            for q in range(len(U)):
                k = a + j
                r_ += [row, row, row]
                c_ += [j, j + 1, m + j]
                v_ += [sgn * L[k] * h10[q], sgn * L[k] * h11[q], -Al[k]]
                row += 1
    A = coo_matrix((v_, (r_, c_)), shape=(row, m + (m - 1))).tocsr()
    c = np.concatenate([np.zeros(m), np.ones(m - 1)])
    cdu = np.unwrap(cd[a:b])
    rhs = np.empty(row)
    rows_per = 2 * len(U)
    sg = np.concatenate([np.ones(len(U)), -np.ones(len(U))])
    hh = np.concatenate([h10 + h11, h10 + h11])
    for j in range(m - 1):
        k = a + j
        rhs[j * rows_per:(j + 1) * rows_per] = Al[k] + sg * L[k] * hh * cdu[j]
    bounds = [(None, None)] * m + [(0, None)] * (m - 1)
    res = linprog(c, A_ub=A, b_ub=rhs, bounds=bounds, method="highs")
    j = int(np.argmax(L[a:b])) if res.status != 0 else int(np.argmax(res.x[m:]))
    cand = [i for i in (j, j + 1) if 0 < i < m - 1]
    if not cand:
        return None

    def load(i):
        k = a + i
        return abs(wrap(cd[k] - cd[k - 1])) / (Phi[k - 1] + Phi[k])
    return a + max(cand, key=load)


def fit_piece(P, A_of, J):
    """the free piece's fit (step 0c's v6; see the module's note): [(first, last, tangents or None)]"""
    P = np.asarray(P, float)
    n = len(P)
    Cd = np.diff(P, axis=0)
    L = np.linalg.norm(Cd, axis=1)
    cd = np.array([ang(c) for c in Cd])
    Al = A_of(L) + J
    Phi = 2 * np.arctan(2 * Al / np.maximum(L, 1e-300))
    cuts = {0, n - 1} | {k for k in range(1, n - 1) if abs(wrap(cd[k] - cd[k - 1])) > 2 * (Phi[k - 1] + Phi[k])}
    while True:
        cs = sorted(cuts)
        parts, added = [], False
        for a, b in zip(cs[:-1], cs[1:]):
            m = b - a + 1
            if m < 3:
                parts.append((a, b, None))
                continue
            Q = P[a:b + 1]
            th0 = np.array([circle_tangent(Q[0], Q[1], Q[2], 0) if i == 0 else
                            circle_tangent(Q[-3], Q[-2], Q[-1], 2) if i == m - 1 else
                            circle_tangent(Q[i - 1], Q[i], Q[i + 1], 1) for i in range(m)])
            STATS["parts"] += 1
            th = _lp_part(P, a, b, cd, L, Al, th0)
            if th is None:
                STATS["lp_infeasible"] += 1
                foot = _crease_foot(P, a, b, cd, L, Al, Phi)
                if foot is not None and foot not in cuts:
                    cuts.add(foot)
                    STATS["creases_infeasible"] += 1
                    added = True
                    break
                th, _ = _ease_part(P, a, b, cd, Al, Phi)
            else:
                r = max(hermite_sag_exact(Q[j], Q[j + 1], th[j], th[j + 1]) / Al[a + j] for j in range(m - 1))
                STATS["lp_held" if r <= 1.0 else "lp_still_over"] += 1
            parts.append((a, b, th))
        if not added:
            return parts
