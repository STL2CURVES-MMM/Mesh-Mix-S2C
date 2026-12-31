"""Exact lines and circles through a chain of points, judged at the file's own rounding.

One small pure function, shared by the work that reads a mesh's edges (the corner sheet) and the work that reads a thread's
profile (stage B of the thread solve): points in, a line or a circle and how far the farthest point lies from it out.

fit_chain(P, u, closed=False) -> dict
  P       the chain's points in order, n x 3 (or n x 2, taken as lying in z = 0), mm.
  u       the file's rounding, mm: a scalar the caller measures (float32's half step at the part's size is not always it: a
          part moved to the origin in float32 carries a coarser grid). Never guessed here.
  closed  the chain closes on itself (a whole circle): never read as a line.
Returns:
  kind          "line", "circle", or None (neither holds every point within EXACT roundings: an honest "not exact").
  n             the number of points.
  claim         whether the points TEST the kind: three or more for a line, four or more for a circle. Two points define a line
                and three a circle, so a line through two or a circle through three is an assumption, not a finding, and
                claim is False (the kind is still given; the caller decides what an assumption is worth).
  exact         residual <= EXACT (the rule: within two roundings).
  residual      the largest distance of any point from the curve, in u; residual_mm the same in mm.
  line:   point (on the line, the points' centroid), direction (unit), ends (the first and last points' feet on the line),
          point_unc (mm, across the line at the point) and direction_unc (radians).
  circle: centre, radius, normal (unit), ends (the first and last points' nearest points on the circle), span (radians, along
          the chain from its first point to its last; 2 pi when closed), radius_unc and centre_unc (mm, the centre within
          the circle's plane) and normal_unc (radians).
  unc_eps       (lines and circles) the most any point is taken to lie off the true curve, mm: the larger of sqrt(3) u (a
                point whose every coordinate is rounded by up to u) and the fit's own largest residual.
  When kind is None: line_residual and circle_residual (in u, None where not tried), to say how far each was.

Method:
  - The line is the total least-squares line (the points' centroid and their principal direction, by SVD), so a rounded end
    point is not held against it as a chord from the first point to the last would be. Tried first: where both a line and a
    circle hold, the line is the simpler reading.
  - The circle: its plane by SVD (the normal is the direction of least spread; exact for three points), then the circle in that
    plane by the algebraic fit of Kasa (1976) refined by Gauss-Newton on the radial distances, both on coordinates centred on
    the points and scaled by their spread, so the fit is the same at any size and position. A point's distance to the circle
    is the full distance in space, sqrt(off the plane ^ 2 + (in-plane distance from the centre - radius) ^ 2): a chain that
    leaves its plane is not read as exact.
  - Uncertainties: a worst case to first order, with no chosen confidence level. If every point lies within unc_eps of the
    true curve, each fitted number moves from the true one by at most unc_eps times the sum, over the points, of the size of
    that point's column in the fit's pseudo-inverse. The circle's radius and centre come from the radial fit in its plane,
    its normal from the plane fit, and the line's point and direction from the fit of the points' offsets across it. Each
    column's size is taken whole (the norm over the centre's two coordinates), so the bounds don't depend on any frame.
    A short arc's radius and centre move together along its bisector, and the bound grows as the arc's sagitta shrinks.
    Measured (2026-12-05, on 444 rims of 20 Onshape STL exports from ABC chunk 0000 against the designers'
    STEP circles): the radius, centre and normal were within their bounds on every rim. The radius error was at most 0.09
    of its bound (median 0.007), so the bound is loose, as a worst case is.
  - Decisions (kind, claim, exact) are the same for the chain as written, mirrored, reversed or with its points in another
    order, turned, and scaled (with u scaled alike); the ends and the span follow the order given.
Nothing specific to one use is here: cutting a profile or an outline into maximal runs, a thread profile's no-overhang rule,
and joining arcs that meet tangent are the callers'.
Written 2026-12-05, with the uncertainties added the same day.
"""
import math

import numpy as np

EXACT = 2.0          # roundings (of u): a curve holds a point when the point lies within this many roundings of it
_GN_ROUNDS = 50      # Gauss-Newton rounds at most for the circle's radial fit (it stops once a step is round-off)


def _as3(P):
    P = np.asarray(P, dtype=float)
    if P.ndim != 2 or P.shape[1] not in (2, 3):
        raise ValueError("fit_chain: P must be n x 2 or n x 3")
    if P.shape[1] == 2:
        P = np.c_[P, np.zeros(len(P))]
    return P


def fit_line(P):
    """(point, unit direction, distance of each point from the line): the total least-squares line through P (n x 3)."""
    c = P.mean(axis=0)
    Q = P - c
    _, _, vt = np.linalg.svd(Q, full_matrices=False)
    t = vt[0]
    off = Q - np.outer(Q @ t, t)
    return c, t, np.linalg.norm(off, axis=1)


def fit_circle(P):
    """(centre, radius, unit normal, distance of each point from the circle in space) for P (n x 3, n >= 3)."""
    c0 = P.mean(axis=0)
    Q = P - c0
    scale = float(np.sqrt((Q * Q).sum(axis=1).mean()))
    if scale <= 0.0:
        return c0, 0.0, np.array([0.0, 0.0, 1.0]), np.zeros(len(P))
    Q = Q / scale
    _, _, vt = np.linalg.svd(Q, full_matrices=False)
    e1, e2, nrm = vt[0], vt[1], vt[2]
    x, y = Q @ e1, Q @ e2
    # Kasa: x^2 + y^2 = 2 a x + 2 b y + c, linear in (a, b, c)
    A = np.c_[2.0 * x, 2.0 * y, np.ones(len(x))]
    sol, *_ = np.linalg.lstsq(A, x * x + y * y, rcond=None)
    a, b = float(sol[0]), float(sol[1])
    r = math.sqrt(max(float(sol[2]) + a * a + b * b, 0.0))
    for _ in range(_GN_ROUNDS):
        dx, dy = x - a, y - b
        d = np.hypot(dx, dy)
        if (d <= 0.0).any():
            break
        J = np.c_[-dx / d, -dy / d, -np.ones(len(d))]
        step, *_ = np.linalg.lstsq(J, -(d - r), rcond=None)
        a, b, r = a + float(step[0]), b + float(step[1]), r + float(step[2])
        if float(np.abs(step).max()) <= 4.0 * np.finfo(float).eps * max(1.0, abs(r)):
            break
    centre = c0 + scale * (a * e1 + b * e2)
    radius = scale * abs(r)
    W = P - centre
    h = W @ nrm
    rho = np.linalg.norm(W - np.outer(h, nrm), axis=1)
    return centre, radius, nrm, np.hypot(h, rho - radius)


def _on_circle(p, centre, radius, nrm):
    w = p - centre
    w = w - (w @ nrm) * nrm
    n = float(np.linalg.norm(w))
    return centre + (w / n) * radius if n > 0 else centre


def _span(P, centre, nrm):
    """The angle swept from the first point to the last along the chain (each step taken the short way round)."""
    e1 = P[0] - centre
    e1 = e1 - (e1 @ nrm) * nrm
    e1 = e1 / max(float(np.linalg.norm(e1)), 1e-300)
    e2 = np.cross(nrm, e1)
    W = P - centre
    th = np.arctan2(W @ e2, W @ e1)
    steps = np.diff(th)
    steps = (steps + math.pi) % (2.0 * math.pi) - math.pi
    return float(abs(steps.sum()))


def _perp_basis(nrm):
    """Two unit vectors square to nrm and to each other."""
    k = int(np.argmin(np.abs(nrm)))
    e1 = np.cross(nrm, np.eye(3)[k])
    e1 /= np.linalg.norm(e1)
    return e1, np.cross(nrm, e1)


def _circle_bounds(P, centre, nrm, eps):
    """(radius_unc, centre_unc, normal_unc): the worst-case first-order moves when every point may lie eps off the circle."""
    e1, e2 = _perp_basis(nrm)
    W = P - centre
    x, y = W @ e1, W @ e2
    d = np.maximum(np.hypot(x, y), 1e-300)
    Jp = np.linalg.pinv(np.c_[-x / d, -y / d, -np.ones(len(d))])          # radial fit: (centre a, b; radius)
    Ap = np.linalg.pinv(np.c_[x, y, np.ones(len(x))])                       # plane fit: (two tilts; height)
    return (eps * float(np.abs(Jp[2]).sum()), eps * float(np.linalg.norm(Jp[:2], axis=0).sum()),
            eps * float(np.linalg.norm(Ap[:2], axis=0).sum()))


def _line_bounds(P, c, t, eps):
    """(point_unc, direction_unc): the worst-case first-order moves when every point may lie eps off the line; each point's
    offset across the line is fitted as p + q s (s along the line), so p moves the point and q tilts the direction."""
    s = (P - c) @ t
    Ap = np.linalg.pinv(np.c_[np.ones(len(s)), s])
    return eps * float(np.abs(Ap[0]).sum()), eps * float(np.abs(Ap[1]).sum())


def fit_chain(P, u, closed=False):
    """A line or a circle through the chain P within EXACT roundings u, or kind None: see the module's docstring."""
    if not (u > 0.0):
        raise ValueError("fit_chain: u (the file's rounding) must be given and positive")
    P = _as3(P)
    n = len(P)
    out = {"kind": None, "n": n, "claim": False, "exact": False, "residual": None, "residual_mm": None,
           "line_residual": None, "circle_residual": None}
    if n < 2:
        return out
    if not closed:
        c, t, d = fit_line(P)
        worst = float(d.max())
        out["line_residual"] = worst / u
        if worst <= EXACT * u:
            ends = [c + ((P[0] - c) @ t) * t, c + ((P[-1] - c) @ t) * t]
            eps = max(math.sqrt(3.0) * u, worst)
            pu, du = _line_bounds(P, c, t, eps)
            out.update(kind="line", claim=n >= 3, exact=True, residual=worst / u, residual_mm=worst,
                       point=c, direction=t, ends=ends, point_unc=pu, direction_unc=du, unc_eps=eps)
            return out
    if n >= 3:
        centre, radius, nrm, d = fit_circle(P)
        worst = float(d.max())
        out["circle_residual"] = worst / u
        if worst <= EXACT * u and radius > 0.0:
            ends = [_on_circle(P[0], centre, radius, nrm), _on_circle(P[-1], centre, radius, nrm)]
            eps = max(math.sqrt(3.0) * u, worst)
            ru, cu, nu = _circle_bounds(P, centre, nrm, eps)
            out.update(kind="circle", claim=n >= 4, exact=True, residual=worst / u, residual_mm=worst,
                       centre=centre, radius=radius, normal=nrm, ends=ends,
                       span=2.0 * math.pi if closed else _span(P, centre, nrm),
                       radius_unc=ru, centre_unc=cu, normal_unc=nu, unc_eps=eps)
            return out
    return out
