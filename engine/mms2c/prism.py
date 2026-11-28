"""The extrusion a part is built on: an outline pushed straight along one direction (Profile Surfaces, 2026-11-25;
the owner's order: "That is how a human would recreate a design. We immediately would look for the original extrusion
that the model is built upon." Behind DESIGN_PRISM, called from features.analyze before the surface passes).

A unit of its own: it takes one body's mended mesh (corners, triangles, optionally its exactly flat groups and the
triangles already claimed) and returns what it reads, with no dependence on any other pass. The method, step by step:

1. Direction. Candidates are the normals of the largest flat groups (a prism's caps are flat and square to it), their
   pairwise cross products (walls whose normals all lie square to it) and the file's axes; each is ranked by the area
   of its caps plus what stands more than RANK_DEG from it (ranking only), and the best is refined as the area-weighted
   mean of its cap normals.
2. Caps and walls. A cap is a triangle within CAP_DEG of square to d. A wall is a triangle whose corners and edge
   midpoints, seen along d, lie on the caps' outline by the chord rule: a corner of the true curve stands off the
   cap's chord by at most that chord's sag on the circle through it and its neighbour (R - sqrt(R^2 - L^2/4)), plus
   the mesh's tolerance; a wall chord's midpoint stands further in by its own sag on that circle. A chamfer or a
   rounded cap edge, whose corners lie on two levels' outlines, fails at the midpoint of its edge across. Not by the
   triangle's normal: a coarse curved wall meshed between rings whose corners don't line up tilts its triangles by up
   to 30 degrees (00003044's lips) and its corners still lie on the outline.
3. The reading is taken only when the part is one prism: at least WHOLE of its free area cap or wall, two or more cap
   levels, and the lowest and highest levels' outlines agree (the draft test: a drafted body's differ by the draft
   times its height). (Sections, steps on higher levels and spline pieces come later.)
4. Outline. Each boundary loop of the lowest cap level, with the wall corners that fall on it put in order by where
   they fall, started at its sharpest turn.
5. Pieces. Lines and arcs that the outline STATES (outline.arc_fit / line_fit within tau, the mesh's own accuracy:
   quiet inside, a jump at each end), read over every maximal window, not by outline.stated_pieces' greedy scan (which
   restarts mid-arc after a tangent corner and never states that arc: faults/pieces_greedy_00008955). Overlapping
   windows are resolved longest first; an "arc" one line also fits within tau is a line. Fillets too short to state
   themselves (3 or 4 corners) between two stated lines are read as the circle tangent to both at their end corners,
   the corners between checked on it.
6. A loop is claimed only when it is wholly stated (its pieces meet end to end). A stretch no line or arc states is a
   curve the designer drew as a spline (measured on 32 prisms: of the pieces such stretches border, 6,454 matched no
   designer surface against 21 that did); its loop is left whole to the later passes, never forced into short pieces.
7. Walls. Each stated arc claims the wall triangles whose corners lie on its circle within tau and on its stretch of
   the outline: a cylinder along d through the arc's centre with its radius, convex (a boss) when the triangles face
   away from the axis. Straight walls and caps are exact flat groups already and need no claim.

Measured (compare/design/freeform/profile/extrude, cap_fit.py CAPFIT_SCAN=windows): on the 7 release parts that are
one prism, 66/66 of the designer's cylinders along d and 52/52 planes with none invented (the engine today: 46 and 52);
on the 25 such parts of the gate, 126/126 and 85/86.
"""
# Part of Mesh-Mix-S2C (stl2curves-mmm), AGPL-3.0. New file 2026-11-25 (Profile Surfaces; behind DESIGN_PRISM).
import math
import os
from dataclasses import dataclass, field

import numpy as np
from scipy.spatial import cKDTree

from mmm import outline

ON = os.environ.get("DESIGN_PRISM", "0") == "1"

CAP_DEG = 1.0           # degrees: a cap triangle lies within this of square to d
RANK_DEG = 60.0         # degrees: candidates are ranked by caps plus what stands this far from them (ranking only)
FLAT_GROUP_DEG = 0.5    # degrees: triangles this close in normal are one flat group (for the candidates)
CANDIDATES = 12         # candidate directions from each source
WHOLE = 0.995           # share of the free area: one prism
LEVEL_EPS = 1e-5        # share of the part's size: cap heights this close are one level
AGREE = 0.99            # share of each end level's outline corners that must lie on the other's (the draft test)
SHARP_DEG = 75.0        # degrees: a turn of the outline sharper than this is a corner, not a curve (a hexagon's 60 can
                        # be a coarse hole, 00003044; a square's 90 is a corner)
OUTLINE_STEPS = 9       # samples per outline edge for the nearest-edge lookup
NEAR = 16               # outline samples looked at for each point's nearest edge
ARC_LEAST = 5           # corners: the fewest that state an arc (outline.overlay's)
LINE_LEAST = 3          # corners: the fewest that state a line
TANGENT_GAP = 4         # chords: the longest gap between two stated lines read as one tangent fillet
SPAN_RATIO = 2.0        # a wall triangle an arc takes spans at most this many times the cap's widest chord on it
                        # (cad.STRIP_SPAN_RATIO's split: designed flats 7 to 18 times, chords 1.0 to 1.6)
CORNER_DEG = 30.0       # degrees: an unstated chord meeting its neighbours at this turn or more is a flat wall
                        # (the sketch step's sharp_deg); one turning less is part of a curve
ACC_GROUPS = 400        # flat groups looked at for the mesh's accuracy (the largest; as cad._stated_accuracy)
ACC_PCT = 25.0          # percentile of the groups' worst corner off their plane (the lower quartile: the upper part is
                        # gently curved faces, flat only to the grouping's limit)
ACC_FLOOR = 2e-5        # mm: tau is never below this
STRIP_ASPECT = 3.0      # a flat group whose longest outline edge is this many times its width is a strip (cad's)


@dataclass
class Arc:
    centre: np.ndarray      # 2D, in the (x, y) frame square to d
    radius: float
    axis: np.ndarray        # 3D point on the cylinder's axis (at height 0 along d)
    loop: int
    span: tuple             # (first, last) outline indices of the stretch it states
    tangent: bool = False   # read by tangency between two stated lines
    tris: np.ndarray = field(default_factory=lambda: np.zeros(0, np.int64))   # wall triangles on it
    convex: bool = True     # the triangles face away from the axis (a boss), else a hole


@dataclass
class Reading:
    d: np.ndarray
    x: np.ndarray
    y: np.ndarray
    tau: float
    levels: list
    cover: float
    caps: np.ndarray            # cap triangles
    walls: np.ndarray           # wall triangles
    loops: list                 # 2D outline points per loop (closed: the first point repeated last)
    stated: list                # per loop, whether it is wholly stated (and so claimed)
    lines: list                 # per loop, stated lines as (first, last) indices
    arcs: list                  # stated arcs (Arc) of claimed loops
    refused: str = ""           # why no reading was taken, if none was


def _normals(V, F):
    T = V[F]
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    A = 0.5 * np.linalg.norm(n, axis=1)
    N = np.zeros_like(n)
    ok = A > 1e-14
    N[ok] = n[ok] / (2.0 * A[ok])[:, None]
    return N, A


def basis(d):
    a = np.array([1.0, 0, 0]) if abs(d[0]) < 0.9 else np.array([0, 1.0, 0])
    x = np.cross(d, a)
    x /= np.linalg.norm(x)
    return x, np.cross(d, x)


def _groups(N, A, deg, most):
    order = np.argsort(-A, kind="stable")
    left = np.ones(len(N), dtype=bool)
    out = []
    c = math.cos(math.radians(deg))
    for i in order:
        if not left[i]:
            continue
        same = left & (N @ N[i] >= c)
        out.append(N[same].T @ A[same] / max(A[same].sum(), 1e-30))
        left &= ~same
        if len(out) >= most:
            break
    return out


def direction(N, A, use):
    """The prism's direction (step 1)."""
    tot = float(A[use].sum())
    big = _groups(N[use], A[use], FLAT_GROUP_DEG, 4 * CANDIDATES)[:CANDIDATES]
    cands = [g / np.linalg.norm(g) for g in big if np.linalg.norm(g) > 0.5]
    for i in range(len(big)):
        for j in range(i + 1, len(big)):
            xx = np.cross(big[i], big[j])
            if np.linalg.norm(xx) > 0.2:
                cands.append(xx / np.linalg.norm(xx))
    cands += [np.eye(3)[k] for k in range(3)]
    best = None
    cap_c, rank_c = math.cos(math.radians(CAP_DEG)), math.cos(math.radians(RANK_DEG))
    for d in cands:
        c = np.abs(N @ d)
        quick = float(A[use & ((c >= cap_c) | (c <= rank_c))].sum()) / max(tot, 1e-30)
        if best is None or quick > best[0]:
            best = (quick, d)
    d = best[1]
    cap = use & (np.abs(N @ d) >= cap_c)
    if cap.any():
        sg = np.sign(N[cap] @ d)
        dd = (N[cap] * (sg * A[cap])[:, None]).sum(0)
        if np.linalg.norm(dd) > 0:
            d = dd / np.linalg.norm(dd)
    return d / np.linalg.norm(d)


def _boundary(F, sel):
    f = F[sel]
    e = np.sort(np.stack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 1).reshape(-1, 2), 1)
    u, cnt = np.unique(e, axis=0, return_counts=True)
    return u[cnt == 1]


def _allow(P2, b, tol):
    """Each outline edge's allowance (the chord rule, step 2) and the radius of the circle it was taken on (inf for a
    straight run or a corner)."""
    L = np.linalg.norm(P2[b[:, 1]] - P2[b[:, 0]], axis=1)
    u = (P2[b[:, 1]] - P2[b[:, 0]]) / np.maximum(L, 1e-30)[:, None]
    ends = np.r_[b[:, 0], b[:, 1]]
    edge = np.r_[np.arange(len(b)), np.arange(len(b))]
    o = np.argsort(ends, kind="stable")
    ends, edge = ends[o], edge[o]
    starts = np.r_[0, np.nonzero(np.diff(ends))[0] + 1, len(ends)]
    sag = np.zeros(len(b))
    rad = np.full(len(b), np.inf)
    lim = math.radians(SHARP_DEG)
    for s, t in zip(starts[:-1], starts[1:]):
        ks = edge[s:t]
        for a in ks:
            for c in ks:
                if c == a:
                    continue
                turn = math.acos(min(1.0, abs(float(u[a] @ u[c]))))
                if 1e-9 < turn <= lim:
                    R = (L[a] + L[c]) / (4.0 * math.sin(turn / 2.0))
                    sag[a] = max(sag[a], R - math.sqrt(max(R * R - L[a] ** 2 / 4.0, 0.0)))
                    rad[a] = min(rad[a], R)
    return tol + sag, rad


def _on_outline(Q, P2, b, allow, rad=None, span=None):
    """Whether each point of Q lies within a nearby outline edge's allowance (exact distance to the segment; a chord's
    midpoint of length span on the same circle may stand span^2 / 8R further in)."""
    if not len(Q):
        return np.zeros(0, bool)
    t = np.linspace(0.0, 1.0, OUTLINE_STEPS)
    S = np.vstack([P2[b[:, 0]] * (1 - s) + P2[b[:, 1]] * s for s in t])
    eid = np.tile(np.arange(len(b)), len(t))
    _, idx = cKDTree(S).query(Q, k=min(NEAR, len(S)))
    E = eid[np.atleast_2d(idx).reshape(len(Q), -1)]
    A0, A1 = P2[b[E, 0]], P2[b[E, 1]]
    v = A1 - A0
    w = Q[:, None, :] - A0
    s_ = np.clip((w * v).sum(-1) / np.maximum((v * v).sum(-1), 1e-30), 0, 1)
    dist = np.linalg.norm(w - s_[..., None] * v, axis=-1)
    lim = allow[E]
    if rad is not None:
        R = rad[E]
        fin = np.isfinite(R)
        lim = lim + np.where(fin, span[:, None] ** 2 / (8.0 * np.where(fin, R, 1.0)), 0.0)
    return (dist <= lim + 1e-12).any(1)


def classify(V, F, N, use, d, tol):
    """Cap and wall triangles for direction d (step 2)."""
    c = np.abs(N @ d)
    cap = use & (c >= math.cos(math.radians(CAP_DEG)))
    wall = np.zeros(len(F), bool)
    if not cap.any():
        return cap, wall
    b = _boundary(F, cap)
    if not len(b):
        return cap, wall
    x, y = basis(d)
    P2 = np.c_[V @ x, V @ y]
    allow, rad = _allow(P2, b, tol)
    fi = np.nonzero(use & ~cap)[0]
    if not len(fi):
        return cap, wall
    vs = np.unique(F[fi])
    okv = np.zeros(len(V), bool)
    okv[vs] = _on_outline(P2[vs], P2, b, allow)
    fi = fi[okv[F[fi]].all(1)]
    Ff = F[fi]
    M = np.vstack([0.5 * (P2[Ff[:, 0]] + P2[Ff[:, 1]]), 0.5 * (P2[Ff[:, 1]] + P2[Ff[:, 2]]),
                   0.5 * (P2[Ff[:, 2]] + P2[Ff[:, 0]])])
    span = np.concatenate([np.linalg.norm(P2[Ff[:, 0]] - P2[Ff[:, 1]], axis=1),
                           np.linalg.norm(P2[Ff[:, 1]] - P2[Ff[:, 2]], axis=1),
                           np.linalg.norm(P2[Ff[:, 2]] - P2[Ff[:, 0]], axis=1)])
    okm = _on_outline(M, P2, b, allow, rad, span).reshape(3, -1).all(0)
    wall[fi[okm]] = True
    return cap, wall


def _levels(V, F, cap, d, size):
    h = np.round((V[F[cap]].mean(1) @ d) / (LEVEL_EPS * size))
    return h, np.unique(h)


def outlines_agree(V, F, cap, d, size, h, lv):
    """The draft test: the share of the lowest level's boundary corners on the highest's outline (within half its
    nearest edge) and the other way, the smaller."""
    x, y = basis(d)
    P2 = np.c_[V @ x, V @ y]
    capi = np.nonzero(cap)[0]
    lo = _boundary(F, capi[h == lv[0]])
    hi = _boundary(F, capi[h == lv[-1]])
    if not len(lo) or not len(hi):
        return 0.0
    share = 1.0
    for a, b in ((lo, hi), (hi, lo)):
        t = np.linspace(0.0, 1.0, OUTLINE_STEPS)
        S = np.vstack([P2[b[:, 0]] * (1 - s) + P2[b[:, 1]] * s for s in t])
        half = np.tile(0.5 * np.linalg.norm(P2[b[:, 1]] - P2[b[:, 0]], axis=1), len(t))
        q = np.unique(a)
        dist, idx = cKDTree(S).query(P2[q])
        share = min(share, float((dist <= half[idx] + 1e-12).mean()))
    return share


def _loops(edges):
    """Boundary edges into closed loops of vertex indices."""
    nxt = {}
    for a, b in edges:
        nxt.setdefault(int(a), []).append(int(b))
        nxt.setdefault(int(b), []).append(int(a))
    seen, out = set(), []
    for s in sorted(nxt):
        if s in seen:
            continue
        loop, prev, cur = [s], None, s
        seen.add(s)
        while True:
            nb = [v for v in nxt[cur] if v != prev]
            if not nb:
                break
            prev, cur = cur, nb[0]
            if cur == s or cur in seen:
                break
            seen.add(cur)
            loop.append(cur)
        if len(loop) >= 3:
            out.append(loop)
    return out


def _outline(P2, loop, wall_v, allow_of, size):
    """One loop's outline (step 4): its corners, with the wall corners that fall on it (within the chord allowance of
    the nearest of its edges) put in order by where they fall, started at the sharpest turn, closed."""
    Q = P2[loop]
    A0, A1 = Q, np.roll(Q, -1, axis=0)
    if len(wall_v):
        W = P2[wall_v]
        mids = 0.5 * (A0 + A1)
        _, near = cKDTree(np.vstack([A0, mids])).query(W, k=min(6, 2 * len(Q)))
        near = np.atleast_2d(near).reshape(len(W), -1) % len(Q)
        cand = np.c_[near, (near - 1) % len(Q)]         # (the edges at each nearby corner or edge midpoint)
        v = A1[cand] - A0[cand]
        w = W[:, None, :] - A0[cand]
        t = np.clip((w * v).sum(-1) / np.maximum((v * v).sum(-1), 1e-30), 0, 1)
        dist = np.linalg.norm(w - t[..., None] * v, axis=-1)
        k = np.argmin(dist, axis=1)
        r = np.arange(len(W))
        best, edge, tt = dist[r, k], cand[r, k], t[r, k]
        on = best <= allow_of[edge] + 1e-12
        pts = np.vstack([Q, W[on]])
        key = np.r_[np.arange(len(Q), dtype=float), edge[on] + tt[on]]
        o = np.argsort(key, kind="stable")
        pts = pts[o]
        keep = np.r_[True, np.linalg.norm(np.diff(pts, axis=0), axis=1) > 1e-9 * size]
        pts = pts[keep]
    else:
        pts = Q
    a = np.roll(pts, 1, 0) - pts
    b = np.roll(pts, -1, 0) - pts
    cosang = (a * b).sum(1) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-30)
    s = int(np.argmax(cosang))
    pts = np.roll(pts, -s, axis=0)
    return np.vstack([pts, pts[:1]])


def stated_windows(P, fit, least, tau):
    """Every maximal window (for each end the earliest start that still fits within tau, kept where the next point
    breaks it) that is stated: quiet inside, a jump at each end (outline.QUIET, outline.JUMP).

    The windows' ends are found by doubling and halving, not a point at a time (as outline.grow_last): refitting the
    whole window at each point is quadratic in its length, and a hole meshed with 3,000 points round its cap cost 17 s
    (00008423). Each fit is asked once. The answer is stated_windows_slow's wherever a window that fails keeps failing
    as points are added at either end: usual, not guaranteed, and checked on the short set (cost_probe.py)."""
    n = len(P)
    memo = {}

    def f(a, b):            # (the misfit of P[a..b])
        k = (a, b)
        if k not in memo:
            memo[k] = fit(P[a:b + 1])
        return memo[k]

    out = []
    i = j = 0
    while j < n:
        if j - i + 1 >= least and f(i, j) > tau:
            # (the earliest start that fits again: between i + 1 and the last start a window of least can have)
            lo, hi = i + 1, j - least + 1
            if hi < lo or f(hi, j) > tau:
                i = j - least + 2
            else:
                while lo < hi:
                    mid = (lo + hi) // 2
                    if f(mid, j) <= tau:
                        hi = mid
                    else:
                        lo = mid + 1
                i = lo
        if j - i + 1 < least:
            j += 1
            continue
        if j + 1 < n and f(i, j + 1) <= tau:
            # (the last end that still fits, by steps doubling from j + 1, then halving back)
            good, step = j + 1, 1
            while True:
                k = min(good + step, n - 1)
                if k <= good or f(i, k) > tau:
                    break
                good, step = k, step * 2
            bad = min(good + step, n - 1)
            if bad > good and f(i, bad) > tau:
                while bad - good > 1:
                    mid = (good + bad) // 2
                    if f(i, mid) <= tau:
                        good = mid
                    else:
                        bad = mid
            j = good
        quiet = f(i, j) <= outline.QUIET * tau
        right = j + 1 >= n or f(i, j + 1) >= outline.JUMP * tau
        left = i == 0 or f(i - 1, j) >= outline.JUMP * tau
        if quiet and left and right:
            out.append((i, j))
        j += 1
    return out


def stated_windows_slow(P, fit, least, tau):
    """stated_windows a point at a time, as first written: the reference the fast scan is checked against."""
    n = len(P)
    out = []
    i = 0
    for j in range(n):
        while j - i + 1 >= least and fit(P[i:j + 1]) > tau:
            i += 1
        if j - i + 1 < least:
            continue
        if j + 1 < n and fit(P[i:j + 2]) <= tau:
            continue
        quiet = fit(P[i:j + 1]) <= outline.QUIET * tau
        right = j + 1 >= n or fit(P[i:j + 2]) >= outline.JUMP * tau
        left = i == 0 or fit(P[i - 1:j + 1]) >= outline.JUMP * tau
        if quiet and left and right:
            out.append((i, j))
    return out


def resolve(P, arcs, lines, tau):
    """The outline states each stretch once: longest first, lines before arcs of one length; a piece is kept when what
    is left of it, less its two end corners (which a neighbour shares), is one run of at least its least (at a tangent
    corner the points near the tangent point lie on both, and both windows hold them). An arc one line also fits
    within tau is a line, and one whose every inner point is a corner (a turn of CORNER_DEG or more: a regular
    polygon's corners lie on a circle too) is flats, as a designer's hexagon is."""
    turn = _turns(P)
    cand = [(j - i, 1, i, j) for i, j in lines] + \
           [(j - i, 0, i, j) for i, j in arcs if outline.line_fit(P[i:j + 1]) > tau
            and (turn[i + 1:j] < CORNER_DEG).any()]
    cand.sort(key=lambda t: (-t[0], -t[1], t[2]))
    used = np.zeros(len(P), bool)
    ka, kl = [], []
    for _, is_line, i, j in cand:
        k = np.nonzero(~used[i:j + 1])[0]
        if len(k) < (LINE_LEAST if is_line else ARC_LEAST) - 2 or len(k) != k[-1] - k[0] + 1:
            continue
        used[i:j + 1] = True
        (kl if is_line else ka).append((i, j))
    return sorted(ka), sorted(kl)


def circle(Q):
    A = np.c_[2 * Q, np.ones(len(Q))]
    sol = np.linalg.lstsq(A, (Q * Q).sum(1), rcond=None)[0]
    c = sol[:2]
    return c, float(np.sqrt(max(sol[2] + c @ c, 0.0)))


def tangent_fillets(P, lines, arcs, tau):
    """Fillets of 3 or 4 corners between two stated lines with nothing stated between: the circle tangent to the first
    line at its last corner and to the second at its first (where a CAD mesher puts the tangent points), the corners
    between on it within tau. Over-determined, so a check, not a guess. As (centre, radius, (first, last))."""
    taken = sorted(list(arcs) + list(lines))
    lin = sorted(lines)
    out = []
    for (i1, j1), (i2, j2) in zip(lin, lin[1:]):
        if not (1 <= i2 - j1 <= TANGENT_GAP):
            continue
        if any(a0 < i2 and b0 > j1 for a0, b0 in taken if (a0, b0) not in ((i1, j1), (i2, j2))):
            continue
        u1, u2 = P[j1] - P[i1], P[j2] - P[i2]
        if np.linalg.norm(u1) < 1e-30 or np.linalg.norm(u2) < 1e-30:
            continue
        u1, u2 = u1 / np.linalg.norm(u1), u2 / np.linalg.norm(u2)
        n1, n2 = np.array([-u1[1], u1[0]]), np.array([-u2[1], u2[0]])
        M = np.c_[n1, -n2]
        if abs(np.linalg.det(M)) < 1e-9:
            continue
        a_, _ = np.linalg.solve(M, P[i2] - P[j1])
        c = P[j1] + a_ * n1
        r1, r2 = np.linalg.norm(c - P[j1]), np.linalg.norm(c - P[i2])
        mid = P[j1:i2 + 1]
        if abs(r1 - r2) <= tau and np.abs(np.linalg.norm(mid - c, axis=1) - 0.5 * (r1 + r2)).max() <= tau:
            out.append((c, float(0.5 * (r1 + r2)), (j1, i2)))
    return out


def _turns(P):
    """The turn (degrees) at each point of a closed outline (the last point repeats the first)."""
    Q = P[:-1]
    a = Q - np.roll(Q, 1, 0)
    b = np.roll(Q, -1, 0) - Q
    c = (a * b).sum(1) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-30)
    t = np.degrees(np.arccos(np.clip(c, -1, 1)))
    return np.r_[t, t[:1]]


def wholly_stated(P, spans):
    """Whether pieces over these (first, last) spans state the whole closed outline P (its last point repeats the
    first). A chord no piece holds is straight, so one alone between pieces is a flat wall; a run of them is flat walls
    only where they meet each other at a corner (a turn of CORNER_DEG or more at every point inside the run), and
    otherwise a curve no piece states."""
    n = len(P)
    if n < 4:
        return False
    turn = _turns(P)[:-1]
    m = n - 1                               # (chords, chord k from point k to point k + 1, round the loop)
    cover = np.zeros(m, bool)
    for i, j in spans:
        cover[i:j] = True
    if cover.all():
        return True
    if not cover.any():
        return bool((turn >= CORNER_DEG).all())     # (flats all round, as a hexagon)
    s = int(np.nonzero(cover)[0][0])
    order = np.roll(np.arange(m), -s)       # (from a held chord, so no run of free ones straddles the start)
    run = []
    for k in list(order) + [order[0]]:
        if not cover[k]:
            run.append(k)
            continue
        inside = [(c + 1) % m for c in run[:-1]]
        if any(turn[q] < CORNER_DEG for q in inside):
            return False
        run = []
    return True


def _fit_loop(P, tau):
    ka, kl = resolve(P, stated_windows(P, outline.arc_fit, ARC_LEAST, tau),
                     stated_windows(P, outline.line_fit, LINE_LEAST, tau), tau)
    return ka, kl, tangent_fillets(P, kl, ka, tau)


def fit_loop(P, tau):
    """The pieces of a closed outline (step 5): (outline, arcs, lines, tangent fillets). An outline is started at its
    sharpest turn so no piece straddles the start; one with no corner there (all its joints tangent) is started again
    at the end of its first piece, a joint, and fitted again."""
    ka, kl, tf = _fit_loop(P, tau)
    if _turns(P)[0] < CORNER_DEG:
        ends = sorted(j for _, j in ka + kl + [t[2] for t in tf] if 0 < j < len(P) - 2)
        if ends:
            Q = P[:-1]
            Q = np.roll(Q, -ends[0], axis=0)
            P = np.vstack([Q, Q[:1]])
            ka, kl, tf = _fit_loop(P, tau)
    return P, ka, kl, tf


def accuracy(V, F, groups, tol):
    """How closely this mesh's corners state its surfaces (mm), as cad._stated_accuracy: four times the lower quartile
    of how far the corners of its exactly flat groups of four or more triangles stand off their own best plane, no
    less than a float32 file's rounding at the part's size or ACC_FLOOR, no more than 0.1 tol."""
    worst = []
    for g in sorted((g for g in groups if len(g) >= 4), key=len, reverse=True)[:ACC_GROUPS]:
        g = np.asarray(g, np.int64)
        b = _boundary(F, g)
        if len(b):
            # (a thin strip, its longest outline edge STRIP_ASPECT times its width or more, is a chord's strip on a
            # round, flat only to the grouping's limit: cad._strip_like)
            T = V[F[g]]
            area = 0.5 * float(np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1).sum())
            lmax = float(np.linalg.norm(V[b[:, 1]] - V[b[:, 0]], axis=1).max())
            if lmax > 0 and lmax >= STRIP_ASPECT * area / lmax:
                continue
        P = V[np.unique(F[g])]
        c = P - P.mean(0)
        n = np.linalg.svd(c, full_matrices=False)[2][2]
        worst.append(float(np.abs(c @ n).max()))
    rounding = 4.0 * float(np.spacing(np.float32(np.abs(V).max())))
    seen = 4.0 * float(np.percentile(worst, ACC_PCT)) if worst else 0.0
    return float(min(max(seen, rounding, ACC_FLOOR), 0.1 * tol))


def read(V, F, tol, near_tol, groups=None, taken=None):
    """The prism this body is, or why not (Reading.refused).

    tol: the fitting tolerance (mm; MMM's cad tolerance, which caps tau); near_tol: how far a mesh corner may stand off
    the true surface (mm; the front end's per-mesh tolerance, for the chord rule); groups: the mesh's exactly flat
    groups as arrays of triangle indices (for tau; the caps' own groups if not given); taken: triangles already
    claimed (a thread's), which are neither cap nor wall and don't count against the prism."""
    V = np.asarray(V, float)
    F = np.asarray(F, np.int64)
    N, A = _normals(V, F)
    use = A > 1e-14
    if taken is not None and len(taken):
        use[np.asarray(taken, np.int64)] = False
    size = float(np.linalg.norm(V.max(0) - V.min(0)))
    tot = float(A[use].sum())
    d = direction(N, A, use)
    x, y = basis(d)
    cap, wall = classify(V, F, N, use, d, near_tol)
    cover = float(A[cap | wall].sum()) / max(tot, 1e-30)
    empty = np.zeros(0, np.int64)

    def no(why, levels=()):
        return Reading(d, x, y, 0.0, list(levels), cover, np.nonzero(cap)[0], np.nonzero(wall)[0], [], [], [], [],
                       refused=why)

    if cover < WHOLE:
        return no(f"not one prism: {cover:.3f} of the area is cap or wall")
    h, lv = _levels(V, F, cap, d, size)
    levels = [float(v * LEVEL_EPS * size) for v in lv]
    if len(lv) < 2:
        return no("one cap level", levels)
    agree = outlines_agree(V, F, cap, d, size, h, lv)
    if agree < AGREE:
        return no(f"the end caps' outlines differ ({agree:.3f} agree): steps, draft or taper", levels)
    if groups is None:
        groups = [np.nonzero(cap)[0]]
    tau = accuracy(V, F, groups, tol)
    P2 = np.c_[V @ x, V @ y]
    capi = np.nonzero(cap)[0]
    lo = _boundary(F, capi[h == lv[0]])
    allow_lo, _ = _allow(P2, lo, near_tol)
    edge_allow = {}
    for k, (a, b) in enumerate(lo):
        edge_allow[(int(a), int(b))] = edge_allow[(int(b), int(a))] = float(allow_lo[k])
    wall_v = np.unique(F[wall]) if wall.any() else empty
    loops, stated, lines_of, arcs, cap_pts = [], [], [], [], []
    for li, lp in enumerate(_loops(lo)):
        cap_pts.append(P2[lp])
        al = np.array([edge_allow.get((lp[k], lp[(k + 1) % len(lp)]), near_tol) for k in range(len(lp))])
        P, ka, kl, tf = fit_loop(_outline(P2, lp, wall_v, al, size), tau)
        ok = wholly_stated(P, ka + kl + [t[2] for t in tf])
        loops.append(P)
        stated.append(ok)
        lines_of.append(kl)
        if not ok:
            continue
        for i, j in ka:
            c, r = circle(P[i:j + 1])
            arcs.append(Arc(c, r, c[0] * x + c[1] * y, li, (i, j)))
        for c, r, sp in tf:
            arcs.append(Arc(np.asarray(c), r, c[0] * x + c[1] * y, li, sp, tangent=True))
    _wall_tris(V, F, N, P2, x, y, wall, loops, cap_pts, arcs, tau)
    return Reading(d, x, y, tau, levels, cover, capi, np.nonzero(wall)[0], loops, stated, lines_of, arcs)


def _angles(Q, c):
    return np.arctan2(Q[..., 1] - c[1], Q[..., 0] - c[0])


def _widest_cap_chord(a, P, cap, tree, tau):
    """The widest angle (radians) round the arc's centre between neighbouring cap corners on its stretch: the mesh's
    own chords there (the cap's, not the outline's, whose added wall corners split them). None when fewer than two cap
    corners lie on it."""
    i, j = a.span
    on = np.abs(np.linalg.norm(cap - a.centre, axis=1) - a.radius) <= tau
    if on.sum() < 2:
        return None
    _, k = tree.query(cap[on])
    q = cap[on][(k >= i) & (k <= j)]
    if len(q) < 2:
        return None
    t0 = _angles(P[i], a.centre)
    full = abs(float(np.unwrap(_angles(P[i:j + 1], a.centre))[-1] - t0)) >= 2 * math.pi - 1e-6
    t = np.sort(np.mod(_angles(q, a.centre) - t0, 2 * math.pi))
    gaps = np.diff(t)
    if full:
        gaps = np.r_[gaps, 2 * math.pi - t[-1] + t[0]]
    return float(gaps.max()) if len(gaps) else None


def _wall_tris(V, F, N, P2, x, y, wall, loops, cap_pts, arcs, tau):
    """Each stated arc's wall triangles (step 7): those whose three corners, seen along d, lie on its circle within
    tau and fall on its stretch of the outline (their nearest outline point is one of its own), and that span round
    its centre no more than SPAN_RATIO times the widest of the cap's own chords there. A designed flat whose corners
    happen to lie on the round, a window cut through a tube's wall or a flat on a shaft, is a far wider chord than
    the mesh's: known shape tube_flat_cut, coarse, a 63.6 degree flat between 8 degree chords, was taken into the
    tube's cylinder and the cylinder lost. A coarse round meshed with wide chords between rings is not: 00003044's
    95 degree wall chords against its caps' 60 (1.6). Freeform Face measured the same split (cad._chord_strip,
    STRIP_SPAN_RATIO): designed flats 7 to 18 times the round's facets beside them, chords 1.0 to 1.6."""
    if not arcs or not wall.any():
        return
    wi = np.nonzero(wall)[0]
    trees = {}
    for li in {a.loop for a in arcs}:
        trees[li] = cKDTree(loops[li])
    for a in arcs:
        C = P2[F[wi]]                                       # (n, 3, 2)
        on = (np.abs(np.linalg.norm(C - a.centre, axis=2) - a.radius) <= tau).all(1)
        if not on.any():
            continue
        cand = wi[on]
        _, k = trees[a.loop].query(P2[F[cand]].reshape(-1, 2))
        k = k.reshape(-1, 3)
        i, j = a.span
        inside = ((k >= i) & (k <= j)).all(1)
        step = _widest_cap_chord(a, loops[a.loop], cap_pts[a.loop], trees[a.loop], tau)
        if step is not None:
            t = _angles(P2[F[cand]], a.centre)                         # (n, 3)
            rel = np.angle(np.exp(1j * (t - t[:, :1])))
            inside &= np.ptp(rel, axis=1) <= SPAN_RATIO * step + 1e-9
        a.tris = cand[inside]
        if len(a.tris):
            radial = P2[F[a.tris]].mean(1) - a.centre
            n2 = np.c_[N[a.tris] @ x, N[a.tris] @ y]       # (the normals seen along d)
            a.convex = bool(np.median(np.einsum("ij,ij->i", radial, n2)) > 0)
