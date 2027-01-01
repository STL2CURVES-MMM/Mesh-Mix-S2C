# Modified 2026-12-30 (EFF_SHARE_TURNED, standing on, speed only): fit_turned's two readings, from the axis it is given and from the coarse stage's, can be asked for
# one by one (half), so that two processes make them side by side (cad._turned_ahead, piecework.py).
# Modified 2026-12-30 (with DESIGN_DRAWN_OUTLINE=1): a drawn outline brings its own two halves (halves, seam), each saved as its curve of degree two (_exact_extrusion).
# Modified 2026-12-28 (EFF_WALK_ONCE, standing on, speed only): where an edge stands off its swept
# surface, a point's search over the whole surface is made once while the edge's curve is refined, not again at every refinement (_projected_once).
# Modified 2026-12-26 (with DESIGN_SUM_PIECES=1, standing on): the long products of fit_motion and fit_taper summed in pieces (longsum.product), so that
# neither the number of threads nor the library's block length changes a digit.
# Modified 2026-12-25 (no code changed): DESIGN_TURNED_LIMIT, PROFILE, EXACT and LOOK stand on through
# stl2curves.STANDING; off in the code, DESIGN_TURNED_LIMIT=0 is the way
# back. Where a note below says "off by default" of one of them, this line stands.
# Modified 2026-12-24 (DESIGN_TURNED_LOOK, off by default): before the axis is polished in full, fit_turned reads the face's section about the axis it is given and, where that is not
# one curve, about a briefly polished one; a face that is not one curve there either is refused at once (_one_curve).
# Modified 2026-12-24 (only with DESIGN_TURNED_PROFILE): an edge that stands off an exactly written
# turned surface is laid on it at the surface's own foot (uv(), a nearest point on the profile and the angle) instead of by
# OpenCascade's global projection, and its curve is drawn no finer once it follows the edge as closely as the edge's own distance
# from the surface lets it (_pcurve_fine, _walk_uv).
# Modified 2026-12-24: _exact_revolution keeps the profile's double and triple knots (a DESIGN_TURNED_PROFILE
# curve failed its check and was sampled) and writes a face that turns by under 32 degrees; only behind DESIGN_TURNED_EXACT.
# Modified 2026-12-23 (DESIGN_TURNED_PROFILE, off by default): fit_turned
# reads a turned profile along the mesh's own section through the frozen tools (turned_profile.py) in place of the
# smoothing ladder, and takes it only if the mesh's edges also lie within their allowance of it between the corners. fit_turned
# and _fit_turned_about take the face's triangles (tris) and the mesher's rule (rule) for it; without the switch both are unused.
# Modified 2026-12-23: DESIGN_SWEPT_PCURVE_RESEAT stands on (mms2c.STANDING); "0"
#  gives the walk as it was.
# Modified 2026-12-23 (the turned reading's time; always on inside the switched-off reading, identical
# results): the profile fit of _fit_turned_about stops adding knots one past MAX_POLES poles (TURNED_NEST). A fit with more poles
# was thrown away only after it had run to the end: on a FreeCAD part a piece of 8,970 corners offered to a 20-triangle
# profile (_turned_takes_pieces) grew 7,019 knots of 8,863 in 77 minutes, in the third of seven smoothing steps, and the
# conversion never left segmentation (5,218 s against 1,096 s for the whole part without the reading).
# Modified 2026-12-21 (DESIGN_SWEPT_PCURVE_RESEAT, off by default): an edge's curve on a swept face walked point by point is put back on the surface by a global projection wherever the walk
# stuck on a crease of the profile and left the edge (_walk_uv).
# Modified 2026-12-20 (DESIGN_TURNED_HULL, off by default): between two consecutive
# corner rows a turned profile stays in the triangle of their chord and its tangents there, within the limit (_hull_held).
# Modified 2026-12-20 (DESIGN_TURNED_SPANS, off by default):
# a turned profile is determined by its rows only when every knot span holds a corner row (Schoenberg-Whitney); a profile
# with empty spans is re-knotted (the knots of empty spans dropped, least squares on the rest) or declined (_spans_held).
# Modified 2026-12-19 (DESIGN_TURNED_EXACT, off by default): a turned surface is
# saved from its profile's own poles and knots (SweptSurface._exact_revolution); a turned profile goes on past its ends
# along its end tangents (ProfileCurve.from_spline, at), not its end cubics.
# Modified 2026-12-19: turned_closed_round tells a closed profile all the way round
# before it is read (the sweep pass refuses it, code 14).
"""Swept surfaces: a profile curve moved along a straight line (extrusion:
straight gear teeth, a sketch pulled up), turned about an axis (revolution)
or screwed along one (helix: helical gear teeth, threads, treads).

Such a surface is unchanged by its motion, so each normal n at a point p
is square to the velocity v(p) = cbar + c x p of that motion. That is one
linear equation per point in the six numbers (c, cbar); the motion that
best satisfies all of them is the eigenvector of the smallest eigenvalue
of a 6x6 matrix (Pottmann & Randrup, 1998). How much smaller that
eigenvalue is than the next tells how sure the fit is.

Points are then moved back along the motion into one plane (the
profile's), where they lie on a curve; a smooth curve is fitted to them,
and swept again to give the surface."""
import struct

import collections
import hashlib
import threading

import numpy as np
# Modified 2026-12-31 (the same files): a long profile's dense points are no longer held by its curve and its surface, nor sent with them: they are
# laid out again when asked for and the last few kept (_Laid). A turned face held 50 MB of them, 60 such faces 19 GB with the workers' copies.
# Modified 2026-12-19 (the turned-face reading step 1, DESIGN_TURNED_LIMIT, off by default): fit_turned,
# a revolution's profile held to the file's limit (DESIGN_TURNED_FLOORS times the body's floor, 8 = the judge's J) about the axis
# refined on the corners, every corner within it or the reading declined; ProfileCurve.from_spline; geom() approximates such a
# surface to a tenth of that limit.
# Modified 2026-11-23 (profile surfaces; with DESIGN_SWEEP_CLAMP_ENDS=1): the second fit with held ends only when the corners off the first curve lie past its ends; DESIGN_SWEEP_CLAMP_LOG logs each.
# Modified 2026-11-23 (profile surfaces; with DESIGN_SWEEP_CLAMP=1): fit_swept fits a profile off the mesh once more with its ends held to the ordered profile's end points (ProfileCurve end_weight), and keeps it if it holds.
# Modified 2026-11-21 (profile surfaces; with DESIGN_SWEPT_PCURVE=1): SweptSurface.pcurve projects an edge onto the face's own surface point by point and checks it halfway between its points, with more points until it holds (_pcurve_fine).
# Modified 2026-11-20 (profile surfaces, package A; with DESIGN_SWEEP_ORDER=1): fit_swept judges its profile "a curve, not a blob" on all its points (order_curve, all_points).
# Modified 2026-11-20 (profile surfaces, package A; used with DESIGN_SWEEP_AXIS=1): refine_revolution, a revolution's axis refined on its corners.
# Modified 2026-11-20 (profile surfaces, package A; used with DESIGN_SWEEP_TURN=1): SweptSurface.turn_halves, a revolution all the way round as two half turns.
# Modified 2026-11-13, later (design intent): ProfileCurve takes spots=False, so the sketch step's runs are not reduced to cluster centres (docs/design-intent/probes/patch_spots61.py).
# Modified 2026-11-12 (design intent; behind DESIGN_TIERS): an extruded surface is built from its curve's own poles, straight along the direction (SweptSurface._exact_extrusion).
# Modified 2026-11-13 (design intent; behind DESIGN_TIERS): an open outline's curve may have at most MAX_POLES poles (ProfileCurve).
# Modified 2026-11-04: a closed curve answers no points with no points, as an open one does (ProfileCurve.at).
# Modified 2026-11-02: broad handlers call faults.caught.
from . import faults, keptcheck
from mms2c.longsum import product

from .fitting import perp_basis, unit

# a patch only counts as swept when its normals are this square to the
# motion (rms, degrees) ...
MAX_POLES = 512         # poles an outline's curve may have (design-intent prototype): no designer's sketch curve in the reference set has more than 421
MAX_RMS_DEG = 2.0
# ... and the best motion fits this many times better than the next one
# (a cylinder or a plane fits two or three motions equally well: those are
# left to the analytic surfaces)
MIN_GAP = 4.0


class Motion:
    """kind: "extrusion" (along d), "helix" (about the axis through a along
    d, moving pitch along it per radian), "revolution" (pitch 0) or "taper"
    (growing about the point a, and turning twist radians about the axis
    through a along d while it grows by a factor e: lines through one
    point when twist is 0, as on a bevel gear or a drafted side)."""

    def __init__(self, kind, a, d, pitch=0.0, sureness=1.0, rms_deg=0.0, twist=0.0):
        self.kind = kind
        self.a = np.asarray(a, float)
        self.d = unit(np.asarray(d, float))
        self.pitch = float(pitch)
        self.twist = float(twist)
        self.u, self.v = perp_basis(self.d)
        self.sureness = float(sureness)
        self.rms_deg = float(rms_deg)
        self.phi0 = 0.0
        self.z0 = 0.0

    def describe(self):
        if self.kind == "extrusion":
            return f"extrusion along {np.round(self.d, 3).tolist()}"
        if self.kind == "revolution":
            return f"revolution about {np.round(self.d, 3).tolist()}"
        if self.kind == "taper":
            return f"taper towards {np.round(self.a, 3).tolist()}, twist {self.twist:.3g}"
        return f"helix about {np.round(self.d, 3).tolist()}, lead {abs(self.pitch) * 2 * np.pi:.4g}"

    def velocity(self, P):
        rel = np.asarray(P) - self.a
        if self.kind == "extrusion":
            return np.tile(self.d, (len(rel), 1))
        if self.kind == "taper":
            return rel + self.twist * np.cross(self.d, rel)
        return np.cross(self.d, rel) + self.pitch * self.d

    def _turn(self, W, ang):
        """Vectors W turned by angles ang about d."""
        c, s = np.cos(ang)[:, None], np.sin(ang)[:, None]
        return W * c + np.cross(self.d, W) * s + np.outer(W @ self.d, self.d) * (1 - c)

    def turns(self, t):
        """How far round the axis a sweep parameter range goes (radians)."""
        return abs(self.twist) * t if self.kind == "taper" else t

    def to_profile(self, P):
        """(profile coordinates (n, 2), sweep parameter (n,)) of points.

        An extrusion's profile is its cross-section; a revolution's lies in
        a plane through the axis, (radius, height); a helix's is its
        cross-section across the axis at height z0 (the way a helical gear
        or a twisted extrusion is drawn: a flank with corners only at its
        ends is then a straight line, as drawn, and meets the end faces in
        the straight edge they have), and the sweep parameter is the turn
        that brings a point there."""
        rel = np.asarray(P, float) - self.a
        if self.kind == "extrusion":
            return np.c_[rel @ self.u, rel @ self.v], rel @ self.d
        if self.kind == "taper":
            # the profile is the section at height z0 along d (from the
            # centre); a point gets there by shrinking by z0 / its height,
            # and turning back (a point at or behind the centre has none)
            h = rel @ self.d
            with np.errstate(divide="ignore", invalid="ignore"):
                t = np.log(h / self.z0)
            back = self._turn(rel, -self.twist * np.nan_to_num(t)) * np.exp(-np.nan_to_num(t))[:, None]
            Q = np.c_[back @ self.u, back @ self.v]
            Q[~np.isfinite(t)] = np.nan
            return Q, t
        z = rel @ self.d
        x, y = rel @ self.u, rel @ self.v
        if self.kind == "helix":
            t = (z - self.z0) / self.pitch
            c, s = np.cos(t), np.sin(t)
            return np.c_[c * x + s * y, -s * x + c * y], t
        phi = np.mod(np.arctan2(y, x) - self.phi0 + np.pi, 2 * np.pi) - np.pi
        return np.c_[np.hypot(x, y), z], phi

    def from_profile(self, Q, t):
        """Points of profile coordinates Q moved by sweep parameter t."""
        Q = np.atleast_2d(Q)
        t = np.broadcast_to(np.asarray(t, float), (len(Q),))
        if self.kind == "extrusion":
            return self.a + np.outer(Q[:, 0], self.u) + np.outer(Q[:, 1], self.v) + np.outer(t, self.d)
        if self.kind == "taper":
            W = np.outer(Q[:, 0], self.u) + np.outer(Q[:, 1], self.v) + self.z0 * self.d
            return self.a + self._turn(W, self.twist * t) * np.exp(t)[:, None]
        if self.kind == "helix":
            c, s = np.cos(t), np.sin(t)
            x, y = c * Q[:, 0] - s * Q[:, 1], s * Q[:, 0] + c * Q[:, 1]
            return (self.a + np.outer(self.z0 + self.pitch * t, self.d)
                    + np.outer(x, self.u) + np.outer(y, self.v))
        phi = t + self.phi0
        r, z = Q[:, 0], Q[:, 1]
        return (self.a + np.outer(z, self.d)
                + np.outer(r * np.cos(phi), self.u) + np.outer(r * np.sin(phi), self.v))


def motion_rms(mot, P, N, W=None):
    """How square normals N at points P are to a motion (degrees, rms)."""
    V = mot.velocity(np.asarray(P, float))
    sp = np.linalg.norm(V, axis=1)
    ok = sp > 1e-12
    if not ok.any():
        return 90.0
    w = np.ones(len(P)) if W is None else np.asarray(W, float)
    sin = np.abs((np.asarray(N)[ok] * V[ok]).sum(1)) / sp[ok]
    return float(np.degrees(np.arcsin(np.clip(np.sqrt((w[ok] * sin ** 2).sum() / max(w[ok].sum(), 1e-300)), 0, 1))))


def set_phi0(mot, P):
    """Angles measured from the middle of these points (no wrap inside); a
    helix's profile taken at their middle height."""
    if mot.kind in ("helix", "taper"):
        mot.z0 = float(((np.asarray(P) - mot.a) @ mot.d).mean())
    if mot.kind not in ("extrusion", "taper"):
        rel = np.asarray(P) - mot.a
        ang = np.arctan2(rel @ mot.v, rel @ mot.u)
        mot.phi0 = float(np.arctan2(np.sin(ang).mean(), np.cos(ang).mean()))
    return mot


def copy_motion(mot):
    m = Motion(mot.kind, mot.a, mot.d, mot.pitch, mot.sureness, mot.rms_deg, mot.twist)
    m.phi0, m.z0 = mot.phi0, mot.z0
    return m


def fit_motion(P, N, W=None, min_gap=MIN_GAP, max_rms=None, taper=True):
    """The rigid motion that leaves the surface through points P with unit
    normals N unchanged (or, when there is none, a growing one: see
    fit_taper), or None when there is no single clear one (a lower
    ``min_gap`` lets a thin patch propose one for a group to confirm)."""
    P = np.asarray(P, float)
    N = np.asarray(N, float)
    if len(P) < 12:
        return None
    o = P.mean(0)
    s = max(float(np.linalg.norm(P - o, axis=1).max()), 1e-12)
    X = (P - o) / s
    A = np.hstack([np.cross(X, N), N])
    w = np.ones(len(P)) if W is None else np.asarray(W, float)
    M = product((A * w[:, None]).T, A) / w.sum()
    lam, U = np.linalg.eigh(M)
    lam = np.maximum(lam, 0.0)
    if lam[1] <= 1e-9 * max(lam.sum(), 1e-300):
        # two motions fit exactly (a cylinder slides and turns): no single
        # clear one (their ratio is two zeros, which varies by platform)
        return None
    c, cbar = U[:3, 0], U[3:, 0]
    nc, nb = float(np.linalg.norm(c)), float(np.linalg.norm(cbar))
    if nc < 0.02 * max(nb, 1e-12):
        mot = Motion("extrusion", o, cbar)
    else:
        d = c / nc
        # in the scaled frame: axis point, and translation per radian
        p0 = np.cross(c, cbar) / nc ** 2
        pitch = float(d @ cbar) / nc
        kind = "revolution" if abs(pitch) < 1e-3 else "helix"
        mot = Motion(kind, o + s * p0, d, pitch * s if kind == "helix" else 0.0)
    # how square the normals really are to the motion (degrees, rms)
    V = mot.velocity(P)
    sp = np.linalg.norm(V, axis=1)
    ok = sp > 1e-9 * s
    if not ok.any():
        return None
    sin = np.abs((N[ok] * V[ok]).sum(1)) / sp[ok]
    rms = float(np.degrees(np.arcsin(np.clip(np.sqrt((w[ok] * sin ** 2).sum() / w[ok].sum()), 0, 1))))
    gap = float(np.sqrt(lam[1] / max(lam[0], 1e-30)))
    mot.rms_deg = rms
    # sure when the normals are square to it and nothing else fits nearly as well
    mot.sureness = float(np.clip(min(1.0 - rms / MAX_RMS_DEG, (gap - MIN_GAP) / MIN_GAP), 0.0, 1.0))
    if rms > (MAX_RMS_DEG if max_rms is None else max_rms) or gap < min_gap:
        # no rigid motion: perhaps one that also grows (a bevel gear, a
        # drafted side)
        return fit_taper(P, N, W, min_gap, max_rms) if taper else None
    return set_phi0(mot, P)


def fit_taper(P, N, W=None, min_gap=MIN_GAP, max_rms=None):
    """The motion that grows about a point (and perhaps turns about an
    axis through it) leaving the surface through points P with normals N
    unchanged, or None. Its velocity is cbar + c x p + g p: one more number
    than a rigid motion's, found the same way (7x7)."""
    o = P.mean(0)
    s = max(float(np.linalg.norm(P - o, axis=1).max()), 1e-12)
    X = (P - o) / s
    A = np.hstack([np.cross(X, N), N, (X * N).sum(1)[:, None]])
    w = np.ones(len(P)) if W is None else np.asarray(W, float)
    M = product((A * w[:, None]).T, A) / w.sum()
    lam, U = np.linalg.eigh(M)
    lam = np.maximum(lam, 0.0)
    if lam[1] <= 1e-9 * max(lam.sum(), 1e-300):
        # two motions fit exactly (a cylinder slides and turns): the
        # smallest one is any mix of them, and their ratio is noise
        return None
    e = U[:, 0] * np.sign(U[6, 0] or 1.0)  # growing as the parameter rises
    c, cbar, g = e[:3], e[3:6], e[6]
    if g < 0.05 * max(np.linalg.norm(c), np.linalg.norm(cbar)):
        return None  # hardly growing: a rigid motion that didn't fit
    # the point that stays put: cbar + c x z + g z = 0
    Cx = np.array([[0, -c[2], c[1]], [c[2], 0, -c[0]], [-c[1], c[0], 0]])
    try:
        z = np.linalg.solve(g * np.eye(3) + Cx, -cbar)
    except np.linalg.LinAlgError:
        return None
    if np.linalg.norm(z) > 50:
        return None  # centre far off: as good as a rigid motion
    nc = float(np.linalg.norm(c))
    centre = o + s * z
    if nc > 0.01 * g:  # (less is noise: under a degree over a doubling)
        d, twist = c / nc, nc / g
    else:
        d, twist = unit((P - centre).mean(0)), 0.0
    if ((P - centre) @ d).mean() < 0:
        d, twist = -d, -twist
    mot = Motion("taper", centre, d, twist=twist)
    if ((P - centre) @ d).min() <= 0:
        return None  # the profile's section wouldn't cross every line
    V = mot.velocity(P)
    sp = np.linalg.norm(V, axis=1)
    ok = sp > 1e-9 * s
    if not ok.any():
        return None
    sin = np.abs((N[ok] * V[ok]).sum(1)) / sp[ok]
    rms = float(np.degrees(np.arcsin(np.clip(np.sqrt((w[ok] * sin ** 2).sum() / w[ok].sum()), 0, 1))))
    gap = float(np.sqrt(lam[1] / max(lam[0], 1e-30)))
    mot.rms_deg = rms
    mot.sureness = float(np.clip(min(1.0 - rms / MAX_RMS_DEG, (gap - MIN_GAP) / MIN_GAP), 0.0, 1.0))
    if rms > (MAX_RMS_DEG if max_rms is None else max_rms) or gap < min_gap:
        return None
    return set_phi0(mot, P)


def _thickness(Q, k=10):
    """How far 2D points stray from a curve through them: the rms of each
    point's distance from the line through its k nearest neighbours."""
    from scipy.spatial import cKDTree

    if len(Q) <= k or not np.isfinite(Q).all():
        return np.inf
    _, j = cKDTree(Q).query(Q, k)
    G = Q[j] - Q[j].mean(1, keepdims=True)
    C = np.einsum("nki,nkj->nij", G, G) / k
    # smallest eigenvalue of each 2x2 covariance
    tr, det = C[:, 0, 0] + C[:, 1, 1], C[:, 0, 0] * C[:, 1, 1] - C[:, 0, 1] ** 2
    return float(np.sqrt(np.maximum(0.5 * tr - np.sqrt(np.maximum(0.25 * tr ** 2 - det, 0)), 0).mean()))


def refine_taper(mot, X):
    """A taper's centre (and twist) moved so that the points X, which lie
    on the surface, map to the thinnest curve in the profile's plane. The
    normals of a mesh's flat triangles, which cut across the curved
    surface, place the centre only roughly (0.1 mm off over 40 mm on a
    drafted boss: its top and bottom outlines then map to two curves twice
    the tolerance apart); the corners lie on the surface exactly."""
    from scipy.optimize import minimize

    X = np.asarray(X, float)
    span = max(float(np.linalg.norm(X - X.mean(0), axis=1).max()), 1e-9)
    twisted = abs(mot.twist) > 0

    def make(p):
        m = copy_motion(mot)
        m.a = mot.a + span * p[:3]
        if twisted:
            m.twist = mot.twist + p[3]
        return m

    def cost(p):
        m = make(p)
        if ((X - m.a) @ m.d).min() <= 0:
            return np.inf
        m.z0 = float(((X - m.a) @ m.d).mean())
        return _thickness(m.to_profile(X)[0])

    p0 = np.zeros(4 if twisted else 3)
    res = minimize(cost, p0, method="Nelder-Mead",
                   options={"xatol": 1e-6, "fatol": 1e-12, "maxiter": 400,
                            "initial_simplex": np.vstack([p0, p0 + 0.01 * np.eye(len(p0))])})
    if not np.isfinite(res.fun) or res.fun >= cost(p0):
        return mot
    return set_phi0(make(res.x), X)


SWEPT_PCURVE = __import__("os").environ.get("DESIGN_SWEPT_PCURVE", "0") == "1"   # (profile surfaces) an edge's curve on a swept face projected onto its own surface, checked between its points
SWEPT_PCURVE_HOLD = 0.05    # tolerances: the curve on the face holds the edge within this halfway between its points
SWEPT_PCURVE_MAX = 625      # points at most along an edge (40 doubled four times, less one each time)
SWEPT_PCURVE_RESEAT = __import__("os").environ.get("DESIGN_SWEPT_PCURVE_RESEAT", "0") == "1"   # (12-21; standing on since 12-23) a walked point that left the edge is projected onto the surface afresh (_walk_uv)
ORDER_ALL = __import__("os").environ.get("DESIGN_SWEEP_ORDER", "0") == "1"   # (profile surfaces) fit_swept judges "a curve, not a blob" on all its points (order_curve)
CIRCLE_DEGREE = 5      # (turned faces, (b)) degree of the circle round the axis in _exact_revolution: at 3 the known-answer ring_cut needed 401 poles round
TURNED_EXACT = __import__("os").environ.get("DESIGN_TURNED_EXACT", "0") == "1"   # (turned faces, step 1 (b)) a turned surface saved from its profile's poles (SweptSurface._exact_revolution)
TURNED_LIMIT = __import__("os").environ.get("DESIGN_TURNED_LIMIT", "0") == "1"   # (turned faces, step 1) fit_turned: a revolution's profile held to the file's limit
TURNED_FLOORS = float(__import__("os").environ.get("DESIGN_TURNED_FLOORS") or 8.0)   # the limit, in floors of the body (8: the judge's J)
TURNED_SMOOTH = (1.0, 0.5, 0.25, 0.1, 0.05, 0.02, 0.0)   # smoothing tried in turn, as n (F limit)^2 (Dierckx), until every corner holds
TURNED_NEST = MAX_POLES + 5   # knots: a turned profile's fit stops here, one pole past MAX_POLES, where it is refused anyway (a cubic has 4 more knots than poles); None = no stop, as before 12-23
TURNED_SPANS = __import__("os").environ.get("DESIGN_TURNED_SPANS", "0") == "1"   # (turned faces, 12-20, off) every knot span of a turned profile holds a corner row, or it is re-knotted (_spans_held)
TURNED_HULL = __import__("os").environ.get("DESIGN_TURNED_HULL", "0") == "1"   # (turned faces, 12-20, off) between two consecutive rows the profile stays between their chord and its tangents there (_hull_held)
TURNED_SPANS_LOG = __import__("os").environ.get("DESIGN_TURNED_SPANS_LOG", "0") == "1"   # (measurement switch) a line for each profile with empty knot spans
TURNED_PROFILE = __import__("os").environ.get("DESIGN_TURNED_PROFILE", "0") == "1"   # (turned faces, 12-23, off) the profile read along the mesh's section and held between its corners too (turned_profile.py)
BRIEF_POINTS, BRIEF_STEPS = 400, 200   # corners and steps of the brief polish that _one_curve asks for (0.1 to 0.4 s a face)
TURNED_LOOK = __import__("os").environ.get("DESIGN_TURNED_LOOK", "0") == "1"   # (turned faces, 12-24, off) with TURNED_PROFILE, a face whose section is not one curve at a width that allows for its axis's error is refused before the axis is polished in full (_one_curve)
TURNED_GAPS_LOG = __import__("os").environ.get("DESIGN_TURNED_GAPS_LOG", "0") == "1"   # (measurement switch) with TURNED_PROFILE, the between-chords gaps read and logged where no rule is read too (they decide nothing there)
REFINE_POINTS = 2000    # corners a revolution's axis is refined on at most (refine_revolution)
SWEEP_CLAMP = __import__("os").environ.get("DESIGN_SWEEP_CLAMP", "0") == "1"   # (profile surfaces) a profile off the mesh is fitted once more with its ends held to the ordered profile's end points (fit_swept)
CLAMP_END_WEIGHT = 100.0    # weight of the ordered profile's two end points in that second fit (1 for the others)
CLAMP_COUNT = [0, 0, 0]     # (counts, this process: second fits tried, passed, and not asked under DESIGN_SWEEP_CLAMP_ENDS)
CLAMP_ENDS = __import__("os").environ.get("DESIGN_SWEEP_CLAMP_ENDS", "0") == "1"   # (profile surfaces) the second fit asked only when the off corners lie past the first curve's ends
CLAMP_ENDS_SHARE = 0.5      # of the corners off the first curve: this share or more past its ends asks the second fit
CLAMP_END_EPS = 1e-3        # of the curve's parameter: a nearest point this near 0 or 1 is at an end
CLAMP_LOG = __import__("os").environ.get("DESIGN_SWEEP_CLAMP_LOG", "0") == "1"   # (measurement) one log line per second fit (SWEEPCLAMP1)


def refine_revolution(mot, X):
    """A revolution's axis (its direction and where it passes) moved so that the points X, which lie on the surface,
    map to the thinnest curve in the profile's plane (radius, height): precision from corners, not normals. Read from
    the normals of a mesh's flat triangles the axis of a partial or gently curved turn can be degrees off (the
    profile-surface prototype, freeform/NOTES.md: up to 17 degrees on a partial arc; refined on the corners, its pieces
    landed 0.9 chord sags instead of 4.6 to 61). Returns the motion unchanged when no better axis is found."""
    from scipy.optimize import minimize

    X = np.asarray(X, float)
    if len(X) > REFINE_POINTS:
        X = X[:: int(np.ceil(len(X) / REFINE_POINTS))]
    span = max(float(np.linalg.norm(X - X.mean(0), axis=1).max()), 1e-9)
    u, v = perp_basis(mot.d)
    # (the axis passes nearest the points' middle: moving its point along the axis changes nothing)
    c = X.mean(0)
    a0 = mot.a + ((c - mot.a) @ mot.d) * mot.d

    def make(p):
        m = copy_motion(mot)
        m.d = unit(mot.d + p[0] * u + p[1] * v)
        m.u, m.v = perp_basis(m.d)
        m.a = a0 + span * (p[2] * u + p[3] * v)
        return m

    def cost(p):
        return _thickness(make(p).to_profile(X)[0])

    p0 = np.zeros(4)
    f0 = cost(p0)
    res = minimize(cost, p0, method="Nelder-Mead",
                   options={"xatol": 1e-7, "fatol": 1e-14, "maxiter": 600,
                            "initial_simplex": np.vstack([p0, p0 + 0.01 * np.eye(4)])})
    if not np.isfinite(res.fun) or res.fun >= f0:
        return mot
    return set_phi0(make(res.x), X)


def _thickness_fine(Q, k=16):
    """(turned faces) _thickness without its curvature floor: the rms of each point's distance from the parabola through
    its k nearest neighbours (in their own principal frame). On the known-answer ring the line version reads 3.15 limits
    about the design's own axis, so it cannot place an axis to within a limit; this one reads 0.017 limits there and
    1.19 about the axis refine_revolution finds (4.6 limits off the design's)."""
    from scipy.spatial import cKDTree

    if len(Q) <= k or not np.isfinite(Q).all():
        return np.inf
    _, j = cKDTree(Q).query(Q, k)
    G = Q[j] - Q[j].mean(1, keepdims=True)
    _, E = np.linalg.eigh(np.einsum("nki,nkj->nij", G, G))
    x = np.einsum("nki,ni->nk", G, E[:, :, 1])
    y = np.einsum("nki,ni->nk", G, E[:, :, 0])
    A = np.stack([x * x, x, np.ones_like(x)], -1)
    AtA = np.einsum("nki,nkj->nij", A, A)
    ok = np.linalg.det(AtA) > 0
    if not ok.any():
        return np.inf
    c = np.linalg.solve(AtA[ok], np.einsum("nki,nk->ni", A[ok], y[ok])[..., None])[..., 0]
    r = y[ok] - np.einsum("nki,ni->nk", A[ok], c)
    return float(np.sqrt((r ** 2).mean()))


def refine_revolution_fine(mot, X, points=None, brief=False):
    """(turned faces) refine_revolution's axis moved once more, on _thickness_fine, so that a profile can hold the corners
    to the file's limit: on the known-answer ring from 4.6 limits off the design's axis to 0.07. Returns the motion
    unchanged when no better axis is found. brief: stopped early, for a first look only (_one_curve)."""
    from scipy.optimize import minimize

    X = np.asarray(X, float)
    points = points or REFINE_POINTS
    Xs = X[:: int(np.ceil(len(X) / points))] if len(X) > points else X
    span = max(float(np.linalg.norm(Xs - Xs.mean(0), axis=1).max()), 1e-9)
    u, v = perp_basis(mot.d)
    a0 = mot.a + ((Xs.mean(0) - mot.a) @ mot.d) * mot.d

    def make(p):
        m = copy_motion(mot)
        m.d = unit(mot.d + p[0] * u + p[1] * v)
        m.u, m.v = perp_basis(m.d)
        m.a = a0 + span * (p[2] * u + p[3] * v)
        return m

    def cost(p):
        return _thickness_fine(make(p).to_profile(Xs)[0])

    p0 = np.zeros(4)
    f0 = cost(p0)
    # (the first stage leaves the axis a few limits off: a simplex a hundred thousandth of the span across starts there)
    res = minimize(cost, p0, method="Nelder-Mead",
                   options={**({"xatol": 1e-7, "fatol": np.inf, "maxiter": BRIEF_STEPS} if brief else {"xatol": 1e-9, "fatol": 1e-16, "maxiter": 800}),
                            "initial_simplex": np.vstack([p0, p0 + 1e-5 * np.eye(4)])})
    if not np.isfinite(res.fun) or res.fun >= f0:
        return mot
    return set_phi0(make(res.x), X)


def _is_loop(O, Q, tol):
    """Whether ordered points O (of all points Q) go all the way round: the
    path through them ends near where it starts, and points fill the gap
    between its ends (a C-shaped outline's ends are near, but nothing lies
    between them)."""
    from scipy.spatial import cKDTree

    if len(O) < 12:
        return False
    step = np.linalg.norm(np.diff(O, axis=0), axis=1)
    gap = float(np.linalg.norm(O[-1] - O[0]))
    if gap > 0.1 * step.sum():
        return False
    S = O[-1] + np.linspace(0.0, 1.0, 9)[:, None] * (O[0] - O[-1])
    d, _ = cKDTree(Q).query(S)
    # (no farther from the points than the path's own longest step)
    return bool(d.max() <= step.max() + tol)


def order_curve(Q, tol, all_points=False):
    """Points scattered along one open curve, in order along it (the
    longest path through a minimum spanning tree of near neighbours), with
    points closer than tol merged. None when they don't form one curve."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components, dijkstra, minimum_spanning_tree
    from scipy.spatial import cKDTree

    Q = np.asarray(Q, float)
    # merge near-duplicates (a profile point is the image of many vertices)
    key = np.round(Q / max(tol, 1e-12)).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    cnt = np.bincount(inv)
    R = np.zeros((len(first), Q.shape[1]))
    np.add.at(R, inv, Q)
    R /= cnt[:, None]
    n = len(R)
    if n < 4:
        return None
    k = min(8, n - 1)
    d, j = cKDTree(R).query(R, k + 1)
    rows = np.repeat(np.arange(n), k)
    G = coo_matrix((d[:, 1:].reshape(-1) + 1e-12, (rows, j[:, 1:].reshape(-1))), shape=(n, n))
    T = minimum_spanning_tree(G)
    T = T + T.T
    ncomp, comp = connected_components(T, directed=False)
    if ncomp > 1:
        # dense clumps (a mesh's vertices bunch where its edges are short)
        # have all their near neighbours inside the clump: join the pieces
        # through their nearest points
        if ncomp > 50:
            return None
        while ncomp > 1:
            # (each piece to its nearest other piece, until one is left)
            rows2, cols2, w2 = [], [], []
            for c in range(ncomp):
                a_, b_ = np.nonzero(comp == c)[0], np.nonzero(comp != c)[0]
                dd, jj = cKDTree(R[b_]).query(R[a_])
                i = int(np.argmin(dd))
                rows2.append(a_[i])
                cols2.append(b_[jj[i]])
                w2.append(dd[i] + 1e-12)
            G = (G + coo_matrix((w2, (rows2, cols2)), shape=(n, n))).tocoo()
            T = minimum_spanning_tree(G)
            T = T + T.T
            ncomp, comp = connected_components(T, directed=False)
    # the tree's longest path: farthest from any point, then farthest from that
    d0 = dijkstra(T, indices=0)
    a = int(np.argmax(d0))
    da, pred = dijkstra(T, indices=a, return_predecessors=True)
    b = int(np.argmax(da))
    path = [b]
    while path[-1] != a:
        path.append(int(pred[path[-1]]))
    # a curve, not a blob: most points lie near the path
    on = np.zeros(n, bool)
    on[path] = True
    P = R[path]
    if len(P) < 4:
        return None
    dd, _ = cKDTree(P).query(R[~on]) if (~on).any() else (np.zeros(0), None)
    if all_points:
        # (profile surfaces, DESIGN_SWEEP_ORDER) over all the points, the path's own at nothing: when the path holds
        # nearly all of them, the few left off it are by choice the farthest, and their 95th percentile refused clean
        # open profiles (00008230's blade, 00006231's U: 2-5% off the path, 1.2 and 2.1 tolerances;
        # freeform/profile, probe_stage.py). A blob still fails: most of its points are off any path.
        dd = np.r_[np.zeros(int(on.sum())), dd]
    if len(dd) and np.percentile(dd, 95) > 4 * tol:
        return None
    return P


def _on_polyline(tree, S, ts, Q, closed):
    """(distance, parameter) of the nearest point of the dense polyline S
    (parameters ts) to each point Q: on the segments either side of the
    nearest sample, not just the sample (its spacing alone made a cam's
    side look 1.3 tolerances off its outline when it was 0.86)."""
    Q = np.asarray(Q, float)
    _, k = tree.query(Q)
    n = len(S)
    best_d = np.full(len(Q), np.inf)
    best_t = ts[k].astype(float)
    for j0 in (k - 1, k):
        j1 = j0 + 1
        if closed:
            j0, j1 = j0 % n, j1 % n
            ok = np.ones(len(Q), dtype=bool)
        else:
            ok = (j0 >= 0) & (j1 < n)
            j0, j1 = np.clip(j0, 0, n - 1), np.clip(j1, 0, n - 1)
        A, B = S[j0], S[j1]
        AB = B - A
        L2 = np.maximum((AB * AB).sum(1), 1e-300)
        u = np.clip(((Q - A) * AB).sum(1) / L2, 0.0, 1.0)
        d = np.linalg.norm(Q - (A + u[:, None] * AB), axis=1)
        t1 = ts[j1] + (1.0 if closed else 0.0) * (j1 < j0)  # (across the loop's start)
        tt = ts[j0] + u * (t1 - ts[j0])
        better = ok & (d < best_d)
        best_d[better], best_t[better] = d[better], tt[better]
    return best_d, best_t


LAID_HELD = 2048            # points: a polyline of at most this many is held by its curve or surface (84 KB with its search tree)
LAID_KEPT = 24_000_000      # points of longer ones that the engine's own process keeps laid out, 41 bytes each with the search tree: 1 GB. The passes over the borders ask all
                            # faces in turn: ABC 00009439's 60 turned faces have 21.6 million, and with 4 million kept 204 million were laid out, 29 s (12-31)
LAID_KEPT_WORKER = 4_000_000    # and a worker, of which there are many, each asked about a few faces: 164 MB. The longest profile and its surface have 1.2 million together
_laid = collections.OrderedDict()       # what a polyline is laid out from (its name) -> (points, parameters, search tree), the last asked for at the end
_laid_lock = threading.Lock()


class _Laid:
    """Holds a dense polyline for nearest points: the points of ``_line()`` at even steps, their parameters and the search
    tree over them, under the three names of ``LAID``.

    A long one is not held but laid out again when asked for, from the same numbers by the same steps, so to the last bit
    the same; the process keeps the last few (_laid). A turned face's profile has a point per limit of the file, up to
    400,000, and its surface twice as many: 50 MB a face. All were held as long as the face, kept once more as bytes for
    the next segmentation (68 MB) and sent to every worker: ABC 00009439, 30,422 triangles and 60 such faces, took
    19.2 GB (12-31)."""

    LAID = ("S", "ts", "tree")

    def _lay(self, a, b, n, endpoint=True):
        """The polyline from parameter a to b in n points. Laid out at once, held or not: a curve that can't be is refused here."""
        numbers = self._numbers() if n > LAID_HELD else None
        if numbers is None:
            self.__dict__.update(zip(self.LAID, self._laid_from(a, b, n, endpoint)))
            return
        self.laid = np.array([a, b, n, endpoint], float)
        self.laid_name = np.frombuffer(hashlib.blake2b(numbers + self.laid.tobytes(), digest_size=16).digest(), np.uint8)
        self._points()

    def _laid_from(self, a, b, n, endpoint):
        from scipy.spatial import cKDTree

        ts = np.linspace(a, b, n, endpoint=endpoint)
        S = self._line().at(ts)
        return S, ts, cKDTree(S)

    def _points(self):
        """(points, parameters, search tree)"""
        if "laid" not in self.__dict__:
            return tuple(getattr(self, k) for k in self.LAID)
        name = self.laid_name.tobytes()
        with _laid_lock:
            got = _laid.get(name)
            if got is not None:
                _laid.move_to_end(name)
                return got
        a, b, n, endpoint = self.laid
        got = self._laid_from(a, b, int(n), bool(endpoint))
        from mms2c import workers

        most = LAID_KEPT_WORKER if workers._a_worker else LAID_KEPT
        with _laid_lock:
            _laid[name] = got
            _laid.move_to_end(name)
            held = sum(len(x[1]) for x in _laid.values())
            while held > most and len(_laid) > 1:
                held -= len(_laid.popitem(last=False)[1][1])
        return got

    def __getattr__(self, k):       # (asked only for what the object doesn't hold)
        if k in type(self).LAID and "laid" in self.__dict__:
            return self._points()[type(self).LAID.index(k)]
        raise AttributeError(f"{type(self).__name__!r} object has no attribute {k!r}")


class ProfileCurve(_Laid):
    """A smooth curve (cubic B-spline by chord length; 2D for a profile, 3D
    for a fillet's spine) through ordered points, with a dense polyline for
    distances. A closed one (the outline
    of a part pulled up or tapered all the way round) is periodic: its
    parameter goes round once over 0..1 and on past it."""

    def __init__(self, P, tol, closed=False, spots=True, end_weight=None):
        from scipy.interpolate import make_splprep

        P = np.asarray(P, float)
        self.tol = tol
        self.closed = closed
        self.dim = P.shape[1]
        if closed:
            from scipy.interpolate import splprep

            seg = np.linalg.norm(np.diff(np.vstack([P, P[:1]]), axis=0), axis=1)
            t = np.r_[0.0, np.cumsum(seg[:-1])] / seg.sum()
            self.tck, _ = splprep(np.vstack([P, P[:1]]).T, u=np.r_[t, 1.0], k=3, per=1,
                                  s=len(P) * (0.25 * tol) ** 2)
            self._finish(len(P))
            return
        seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
        # A profile known only at a few spots (a flank whose mesh has
        # corners only at its ends: two tight clusters of points) says
        # nothing about a curve between them, and a cubic through the
        # clusters swings far off: straight lines between their centres.
        gap = seg > 0.2 * seg.sum()
        if spots and gap.any() and gap.sum() <= 2:
            parts = np.split(P, np.nonzero(gap)[0] + 1)
            P = np.array([q.mean(0) for q in parts])
            seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
        t = np.r_[0.0, np.cumsum(seg)]
        t /= t[-1]
        # smooth within the tolerance, never wiggling between points
        k = min(3, len(P) - 1)
        s_ = 0.0 if k < 3 else len(P) * (0.25 * tol) ** 2
        import os
        capped = (k == 3 and len(P) > 2 * MAX_POLES and os.environ.get("DESIGN_TIERS") == "1"
                  and os.environ.get("DESIGN_CURVE_CAP", "1") == "1")
        # (DESIGN_SWEEP_CLAMP) the ends held to the ordered profile's end points: a smoothing spline free at its ends
        # drifts off there, where its last span has the fewest points to hold it (group A of CENSUS_C93.md). On the
        # capped curve too: group A's three largest profiles (1,652 to 4,054 points) take that path.
        w = None
        if end_weight is not None and k == 3:
            w = np.ones(len(P))
            w[0] = w[-1] = end_weight
        if capped:
            import warnings
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")      # (scipy says the condition wasn't met: that is tested just below)
                self.spl, _ = make_splprep(P.T, u=t, k=k, s=s_, nest=MAX_POLES + k + 1, w=w)
            if float(((np.asarray(self.spl(t)).T - P) ** 2).sum()) > 1.5 * s_:
                raise ValueError("these points are not one curve: more than MAX_POLES poles would be needed")
        elif w is not None:
            self.spl, _ = make_splprep(P.T, u=t, k=k, s=s_, w=w)
        else:
            self.spl, _ = make_splprep(P.T, u=t, k=k, s=s_)
        self._finish(len(P))

    @classmethod
    def from_spline(cls, P, tol, closed, spline, samples):
        """(turned faces, fit_turned) a profile already fitted: spline is a make_splprep spline (open) or a splprep tck
        (closed, periodic); samples: the dense polyline's points (fine enough that its chords stay well inside the limit)."""
        c = cls.__new__(cls)
        c.tol, c.closed, c.dim = tol, closed, np.asarray(P).shape[1]
        if closed:
            c.tck = spline
        else:
            c.spl = spline
            # (past its ends the profile goes on along its end tangents: its end cubics, continued, flew off. 12-19, the
            # known-answer ring's top band: 5% past the start the continued cubic stood at rho 1,113 mm, z 5,997 mm, on
            # a ring 47 mm across, and the saved surface fitted to samples of it strayed 270 limits at the corners)
            c.tangent_ends = True
        c._lay(0.0, 1.0, int(samples), endpoint=not closed)
        return c

    def _finish(self, n):
        self._lay(0.0, 1.0, max(200, 8 * n), endpoint=not self.closed)

    def _line(self):
        return self

    def _numbers(self):
        """Every number ``at`` works from, as bytes; None for a curve of another kind, whose polyline is held whatever its length."""
        if type(self) is not ProfileCurve:
            return None
        if self.closed:
            t, c, k = self.tck
            c, more = np.asarray(c), b"closed"
        else:
            t, c, k = self.spl.t, self.spl.c, self.spl.k
            more = b"tangent ends" if getattr(self, "tangent_ends", False) else b"open"
        t = np.asarray(t)
        return b"|".join([more, repr((t.dtype.str, t.shape, c.dtype.str, c.shape, int(k))).encode(), t.tobytes(), c.tobytes()])

    def at(self, t):
        if self.closed:
            from scipy.interpolate import splev

            t = np.asarray(t, float)
            if not t.size:      # (FITPACK refuses no points at all, as "Invalid input data": open curves don't)
                return np.zeros((0, self.dim))
            return np.array(splev(np.mod(t, 1.0), self.tck)).T.reshape(-1, self.dim)
        if getattr(self, "tangent_ends", False):
            t = np.asarray(t, float)
            tc = np.clip(t, 0.0, 1.0)
            out = np.asarray(self.spl(tc)).T.reshape(-1, self.dim)
            off = (t - tc).reshape(-1)
            if np.any(off != 0.0):
                dv = np.asarray(self.spl.derivative()(tc)).T.reshape(-1, self.dim)
                out = out + off[:, None] * dv
            return out
        # (beyond 0..1 the end spans are continued)
        return np.asarray(self.spl(np.asarray(t, float), extrapolate=True)).T.reshape(-1, self.dim)

    def nearest(self, Q):
        """(distance, curve parameter) of the nearest curve point."""
        S, ts, tree = self._points()
        return _on_polyline(tree, S, ts, Q, self.closed)


def samples_for(curve, s_range, deg=4.0, most=600):
    """How many evenly spaced samples along a curve's parameter range keep
    the turn between neighbours under deg degrees where it bends most (a
    cam's fillet spine bends round a 0.5 mm radius at its tip: sampled by
    its total turn, 34 degrees fell between two samples there and the face
    stood 3.4 tolerances off the mesh). At most ``most``: fitting the
    B-spline takes 40 s at 1500 and 4 s at 600, and 600 still leaves under
    8 degrees at that tip, where the face then follows the mesh to half a
    tolerance."""
    ss = np.linspace(*s_range, 4001)
    d = np.diff(curve.at(ss), axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1), 1e-300)[:, None]
    turn = np.arccos(np.clip((d[1:] * d[:-1]).sum(1), -1.0, 1.0))
    # (the sharpest bend, over a few steps so one odd step doesn't decide)
    k = 5
    rate = np.convolve(turn, np.ones(k) / k, mode="valid").max() * 4000
    return int(np.clip(np.degrees(rate) / deg + 24, 24, most))


WALK_ONCE = __import__("os").environ.get("EFF_WALK_ONCE", "0") == "1"   # speed only (2026-12-28, standing on): see _projected_once


def _projected_once(sas, p, asked):
    """(u, v) of the edge point p's projection by a search over the whole surface (ShapeAnalysis_Surface.ValueOfUV at 1e-9).

    ``asked`` (EFF_WALK_ONCE; None: searched every time) keeps the answers of one edge on one surface by the point's very
    bits. _pcurve_fine draws an edge's curve through 40 points and, until it holds halfway between them, through 79, 157,
    313 and 625: every other point of a finer set is a point of the coarser one, the same parameter to the last bit. An
    edge that stands off the surface goes through all five, and is searched for at each point of each: 1,214 searches for
    625 points. The search reads the surface and the point, nothing of the walk, so its first answer stands. 12-28, ABC
    00001187: these searches took 26 of the 69 s in which its faces were built, 3.0.0 made none."""
    if asked is None:
        q = sas.ValueOfUV(p, 1e-9)
        return q.X(), q.Y()
    key = struct.pack("3d", p.X(), p.Y(), p.Z())
    got = asked.get(key)
    if got is None or keptcheck.ON:
        q = sas.ValueOfUV(p, 1e-9)
        if got is not None:
            keptcheck.same("edge points searched on a swept surface", got, (q.X(), q.Y()))
        else:
            got = asked[key] = (q.X(), q.Y())
    return got


def _walk_uv(g, sas, prev, p, target, seat=None, asked=None):
    """(DESIGN_SWEPT_PCURVE_RESEAT) The (u, v) of the edge point p on surface g, walked from the previous point's (u, v) (prev)
    as _pcurve_fine walks, or, where the walked point stands off p by more than target, p's global projection
    (ShapeAnalysis_Surface.ValueOfUV) if that stands nearer, moved by whole periods to lie nearest prev on a periodic
    surface. The walk follows the surface from the last point; at a crease of the profile it can stay on the crease while
    the edge goes on over the far side, and a finer walk only stays longer. 12-21, test part 30: the
    joined profile's edge 9 (14.3 mm, from the top rim at z 4.159 down to 3.221) walked at 40 to 313 points stayed on
    the rim's iso-line u 0.0455 and ended 2.74 mm off its own end, where the next edge starts at u 0.2382; at 21 points
    it crossed. The face failed its check as an outline with a 2D gap. ``seat`` is p's foot on the
    surface where the caller has worked it out (_pcurve_fine): it, or the walk's step from it, stands in for the global
    projection, which costs a search over the whole surface for every point of an edge that stands off it. ``asked``: the
    global projections this edge has had already (_projected_once)."""
    q = sas.NextValueOfUV(prev, p, 1e-9)
    off = p.Distance(g.Value(q.X(), q.Y()))
    if off <= target:
        return q
    if seat is None:
        u2, v2 = _projected_once(sas, p, asked)
    else:
        from OCP.gp import gp_Pnt2d

        q2 = sas.NextValueOfUV(gp_Pnt2d(*seat), p, 1e-9)
        u2, v2 = min(((q2.X(), q2.Y()), seat), key=lambda w: p.Distance(g.Value(*w)))
    if g.IsUPeriodic():
        T = g.UPeriod()
        u2 += T * round((prev.X() - u2) / T)
    if g.IsVPeriodic():
        T = g.VPeriod()
        v2 += T * round((prev.Y() - v2) / T)
    if p.Distance(g.Value(u2, v2)) < off:
        q.SetCoord(u2, v2)
    return q


class SweptSurface(_Laid):
    """A profile curve swept by a motion over a parameter range. Looks like
    a freeform face to the rest of the converter (geom, distance, normal)."""

    kind = "freeform"
    rank = 4
    LAID = ("SS", "ss", "tree")

    def __init__(self, motion, curve, s_range, t_range, tol):
        self.motion = motion
        self.curve = curve
        self.s_range = s_range
        self.t_range = t_range
        self.tol = tol
        self.dev = 0.0
        self._geom = None
        self.twin = None
        # the profile over the surface's whole range (a little past the
        # patch's ends), densely, for nearest points
        self._lay(s_range[0], s_range[1], max(400, 2 * (int(curve.laid[2]) if "laid" in curve.__dict__ else len(curve.ts))))

    def _line(self):
        return self.curve

    def _numbers(self):
        numbers = getattr(self.curve, "_numbers", None)
        return numbers() if numbers is not None else None

    def _nearest(self, Q):
        SS, ss, tree = self._points()
        return _on_polyline(tree, SS, ss, Q, False)

    def X(self, s, t):
        return self.motion.from_profile(self.curve.at(s), t)

    def foot(self, P, iters=6):
        """(s, t) of the surface point nearest each point: the profile point
        nearest in the profile's plane to start, then Gauss-Newton on the
        3D distance (for a helix the plane cuts a flank facing round the
        axis at a slant, so the start can be well off)."""
        P = np.atleast_2d(np.asarray(P, float))
        Q, t = self.motion.to_profile(P)
        _, s = self._nearest(np.nan_to_num(Q))
        if self.motion.kind not in ("helix", "taper"):
            return s, t
        t = np.nan_to_num(t)
        S_, T_ = self.s_range[1] - self.s_range[0], self.t_range[1] - self.t_range[0]
        hs, ht = 1e-5 * max(S_, 1e-9), 1e-5 * max(T_, 1e-9)
        X = self.X(s, t)
        err = np.linalg.norm(P - X, axis=1)
        for _ in range(iters):
            Js = (self.X(s + hs, t) - X) / hs
            Jt = (self.X(s, t + ht) - X) / ht
            r = P - X
            a, b, c = (Js * Js).sum(1), (Js * Jt).sum(1), (Jt * Jt).sum(1)
            gs, gt = (Js * r).sum(1), (Jt * r).sum(1)
            det = a * c - b * b
            ok = np.abs(det) > 1e-30
            # small steps only, kept only where they bring the point nearer
            # (on a wavy profile, such as a gear's teeth, a full step can
            # jump to another tooth and run away)
            ds = np.clip(np.where(ok, (c * gs - b * gt) / np.where(ok, det, 1), 0.0), -0.05 * S_, 0.05 * S_)
            dt = np.clip(np.where(ok, (a * gt - b * gs) / np.where(ok, det, 1), 0.0), -0.2 * T_, 0.2 * T_)
            s2, t2 = s + ds, t + dt
            X2 = self.X(s2, t2)
            e2 = np.linalg.norm(P - X2, axis=1)
            better = np.isfinite(e2) & (e2 < err)
            if not better.any():
                break
            s, t = np.where(better, s2, s), np.where(better, t2, t)
            X[better], err[better] = X2[better], e2[better]
            if np.abs(ds[better]).max() < 1e-9 and np.abs(dt[better]).max() < 1e-12:
                break
        return s, t

    def uv(self, P):
        """Surface parameters (0..1 along the profile and the sweep, see
        geom) of points on or near the surface."""
        s, t = self.foot(P)
        (s0, s1), (t0, t1) = self.s_range, self.t_range
        return (s - s0) / (s1 - s0), (t - t0) / (t1 - t0)

    def describe(self):
        return f"swept ({self.motion.describe()})"

    def distance(self, P):
        P = np.atleast_2d(np.asarray(P, float))
        if getattr(self, "turn_limited", False):
            # a half turn (turn_halves) holds nothing outside its own angles: measured by the profile alone it fitted
            # points all the way round, the steps after _find_sweeps gave it its twin's triangles at the top of
            # 00005599's turn, and its face held a whole circle it couldn't (edges 3.3 mm off it). As OurSurface
            # (merged.py) answers beyond its domain: no distance at all.
            Q, t = self.motion.to_profile(P)
            d = self._nearest(Q)[0]
            return np.where((t >= self.t_range[0]) & (t <= self.t_range[1]), d, np.inf)
        if self.motion.kind not in ("helix", "taper"):
            return self._nearest(self.motion.to_profile(P)[0])[0]  # exact
        s, t = self.foot(P)
        return np.linalg.norm(P - self.X(s, t), axis=1)

    def normal(self, P):
        P = np.atleast_2d(P)
        s, t = self.foot(P)
        return self._normal_at(s, t)

    def _normal_at(self, s, t):
        h = 1e-4
        lo, hi = (-np.inf, np.inf) if self.curve.closed else (0, 1)
        a = self.motion.from_profile(self.curve.at(np.clip(s - h, lo, hi)), t)
        b = self.motion.from_profile(self.curve.at(np.clip(s + h, lo, hi)), t)
        dt = 1e-4 * (1.0 if self.motion.kind != "extrusion" else max(self.tol, 1e-3) * 100)
        c = self.motion.from_profile(self.curve.at(s), t + dt)
        e = self.motion.from_profile(self.curve.at(s), t - dt)
        n = np.cross(b - a, c - e)
        return n / np.maximum(np.linalg.norm(n, axis=1), 1e-30)[:, None]

    def halves(self, margin=0.05):
        """A surface whose profile goes all the way round, as two surfaces
        of half the profile each (the same curve and motion, a little past
        their ends): a face can't run all the way round one of them, and
        cut in two each half fits one. The cuts between them lie on both
        exactly (see twin)."""
        (t0, t1) = self.t_range
        dt = max(t1 - t0, 1e-9)
        t_range = (t0 - margin * dt, t1 + margin * dt)
        if getattr(self.curve, "drawn", False):     # (DESIGN_DRAWN_OUTLINE: a drawn outline brings its two halves, each a curve of its own)
            a, b = (SweptSurface(self.motion, c, (-margin, 1.0 + margin), t_range, self.tol) for c in (self.curve.a, self.curve.b))
        else:
            o = self.seam()
            a = SweptSurface(self.motion, self.curve, (o - margin, o + 0.5 + margin), t_range, self.tol)
            b = SweptSurface(self.motion, self.curve, (o + 0.5 - margin, o + 1.0 + margin), t_range, self.tol)
        a.dev = b.dev = self.dev
        a.lim = b.lim = getattr(self, "lim", None)
        a.twin, b.twin = b, a
        return a, b

    def turn_halves(self, margin=0.05, corners=None):
        """A revolution that goes all the way round, as two half turns (profile surfaces, C1, DESIGN_SWEEP_TURN): a
        face can't run all the way round one surface. Each half gets its own copy of the motion with its angle origin
        in its middle, so its angles never wrap inside its range (to_profile reads angles from phi0 within half a turn
        either way). Each half is built by geom() as a B-spline through samples, never as OCC's surface of revolution
        (CLAUDE.md: Fusion misreads it). The cut meridians lie on both halves exactly (see twin)."""
        out = []
        for k, side in enumerate((-0.5, 0.5)):
            mot = copy_motion(self.motion)
            mot.phi0 = float(self.motion.phi0 + side * np.pi)
            # the half's angles from its own corners, a little past them: near the axis the triangles along the cut
            # reach far round in angle (00005599: an edge at radius 1.6 mm strayed 3.34 mm off a half held to a fixed
            # quarter turn either way), so a fixed range left the edge off the surface. Kept under a full turn.
            lo, hi = -(0.5 + margin) * np.pi, (0.5 + margin) * np.pi
            if corners is not None and len(corners[k]):
                t = mot.to_profile(corners[k])[1]
                span = max(float(t.max() - t.min()), 1e-9)
                lo, hi = min(lo, float(t.min()) - margin * span), max(hi, float(t.max()) + margin * span)
                lo, hi = max(lo, -0.95 * np.pi), min(hi, 0.95 * np.pi)
            h = SweptSurface(mot, self.curve, self.s_range, (lo, hi), self.tol)
            h.dev = self.dev
            h.lim = getattr(self, "lim", None)
            h.turn_limited = True
            out.append(h)
        out[0].twin, out[1].twin = out[1], out[0]
        return out

    def turn_half_of(self, P):
        """For turn_halves: whether points fall in the first half (the half turn below phi0)."""
        P = np.atleast_2d(np.asarray(P, float))
        _, t = self.motion.to_profile(P)
        return t < 0.0

    def seam(self):
        """Where to cut a closed profile in two (at o and o + 1/2): where
        it bends least, so neither cut lands on a sharp bend (at a cam's
        tip, a fillet's spine bends so tightly that the nearest point on it
        is in doubt, and a cut there made both halves invalid)."""
        if getattr(self, "_seam", None) is None and getattr(self.curve, "drawn", False):
            self._seam = 0.0                        # (DESIGN_DRAWN_OUTLINE: its halves meet at 0 and 1/2)
        if getattr(self, "_seam", None) is None:
            ss = np.linspace(0.0, 1.0, 801)
            d = np.diff(self.curve.at(ss), axis=0)
            d /= np.maximum(np.linalg.norm(d, axis=1), 1e-300)[:, None]
            turn = np.arccos(np.clip((np.roll(d, -1, axis=0) * d).sum(1), -1.0, 1.0))
            # (both cuts count: the worse of the two bends)
            both = np.maximum(turn, np.roll(turn, -400))
            self._seam = float(ss[int(np.argmin(both[:400]))])
        return self._seam

    def half_of(self, P):
        """For a closed surface: whether points fall in the first half."""
        return np.mod(self.foot(P)[0] - self.seam(), 1.0) < 0.5

    def degenerate(self, ext):
        return False

    def same_as(self, o, tol, ext):
        return False

    def refit(self, P, N=None, W=None):
        return None  # kept as fitted

    def pcurve(self, edge, n=40):
        """The edge's curve in this surface's parameters (Geom2d), sharing
        the edge's own parameters, or None."""
        from OCP.BRepAdaptor import BRepAdaptor_Curve
        from OCP.Geom2dAPI import Geom2dAPI_Interpolate
        from OCP.gp import gp_Pnt2d
        from OCP.collections import HArray1_double as TColStd_HArray1OfReal
        from OCP.collections import HArray1_gp_Pnt2d as TColgp_HArray1OfPnt2d

        c = BRepAdaptor_Curve(edge)
        a, b = c.FirstParameter(), c.LastParameter()
        if SWEPT_PCURVE:
            return self._pcurve_fine(c, a, b, n)
        ts = np.linspace(a, b, n)
        P = np.array([[*c.Value(float(t)).Coord()] for t in ts])
        u, v = self.uv(P)
        if not (np.isfinite(u).all() and np.isfinite(v).all()):
            return None
        pts = TColgp_HArray1OfPnt2d(1, n)
        prm = TColStd_HArray1OfReal(1, n)
        for i in range(n):
            pts.SetValue(i + 1, gp_Pnt2d(float(u[i]), float(v[i])))
            prm.SetValue(i + 1, float(ts[i]))
        it = Geom2dAPI_Interpolate(pts, prm, False, 1e-9)
        it.Perform()
        return it.Curve() if it.IsDone() else None

    def _pcurve_fine(self, c, a, b, n):
        """(DESIGN_SWEPT_PCURVE) the edge's curve on the face's own surface (geom(), which only approximates the sweep:
        its parameters aren't uv()'s exactly): each point of the edge projected onto it in turn, starting from uv()'s
        guess, then interpolated, and checked halfway between the points; more points until it holds there. 00005019
        and 00001910's swept faces failed with curves exact at the 40 points and 0.11 to 0.23 mm off between them, or
        0.02 to 0.13 mm off at the points themselves (freeform/profile/EDGE_STRAYS.md)."""
        from OCP.Geom2dAPI import Geom2dAPI_Interpolate
        from OCP.gp import gp_Pnt2d
        from OCP.collections import HArray1_double as TColStd_HArray1OfReal
        from OCP.collections import HArray1_gp_Pnt2d as TColgp_HArray1OfPnt2d
        from OCP.ShapeAnalysis import ShapeAnalysis_Surface

        g = self.geom()
        sas = ShapeAnalysis_Surface(g)
        P0 = np.array([[*c.Value(float(a)).Coord()]])
        u0, v0 = self.uv(P0)
        if not (np.isfinite(u0).all() and np.isfinite(v0).all()):
            return None
        target = SWEPT_PCURVE_HOLD * self.tol
        feet = TURNED_PROFILE and SWEPT_PCURVE_RESEAT and getattr(self, "exact", False)
        best, best_gap = None, np.inf
        asked = {} if WALK_ONCE else None     # (this edge's global projections, kept from one refinement to the next)
        m = n
        while m <= SWEPT_PCURVE_MAX:
            ts = np.linspace(a, b, m)
            seats = [None] * m
            if feet:
                P = np.array([[*c.Value(float(t)).Coord()] for t in ts])
                us, vs = self.uv(P)
                seats = [(float(x), float(y)) if np.isfinite(x) and np.isfinite(y) else None for x, y in zip(us, vs)]
            prev = gp_Pnt2d(float(u0[0]), float(v0[0]))
            pts, prm = TColgp_HArray1OfPnt2d(1, m), TColStd_HArray1OfReal(1, m)
            for i, t in enumerate(ts):
                q = (_walk_uv(g, sas, prev, c.Value(float(t)), target, seats[i], asked) if SWEPT_PCURVE_RESEAT
                     else sas.NextValueOfUV(prev, c.Value(float(t)), 1e-9))
                pts.SetValue(i + 1, q)
                prm.SetValue(i + 1, float(t))
                prev = q
            it = Geom2dAPI_Interpolate(pts, prm, False, 1e-9)
            it.Perform()
            if not it.IsDone():
                break
            pc = it.Curve()
            mids = (ts[1:] + ts[:-1]) / 2
            gap = 0.0
            for t in mids:
                q = pc.Value(float(t))
                gap = max(gap, c.Value(float(t)).Distance(g.Value(q.X(), q.Y())))
            if gap < best_gap:
                best, best_gap = pc, gap
            if gap <= target:
                break
            if feet:
                # (no curve on the surface comes nearer the edge than the surface does: past that, more points gain nothing)
                M = np.array([[*c.Value(float(t)).Coord()] for t in mids])
                own = float(np.linalg.norm(M - self.X(*self.foot(M)), axis=1).max())
                if target < own and gap <= own + target:
                    break
            m = 2 * (m - 1) + 1
        return best

    def grid(self, nu=40, nv=24):
        s = np.linspace(*self.s_range, nu)
        t = np.linspace(*self.t_range, nv)
        C = self.curve.at(s)
        return np.stack([self.motion.from_profile(C, tj) for tj in t], axis=1)  # (nu, nv, 3)

    def _exact_revolution(self):
        """(turned faces, step 1 (b), DESIGN_TURNED_EXACT) A turned surface (a revolution held to the file's limit, lim set)
        as its profile's own poles and knots across, and round the axis a cubic B-spline of the unit circle through
        evenly spaced angles, its spans doubled until the circle's error times the largest radius fits in what the limit leaves after the
        profile's worst corner and the profile's own rewrite (derived, below). The surface is the profile times that circle exactly (the circle's
        weights sum to one, so the height and the axis point carry through), so the only error is the circle's. u and v
        run 0..1 over the ranges, as uv() expects. None when the profile's piece can't be written so, or the result
        strays: geom() then fits samples as before. 12-19, the known-answer ring: the sampled fit made 376 x 53 poles in
        2.5 s and let 36 corners stand 1.0 to 1.65 limits off the saved face that the profile held within 0.98."""
        from scipy.interpolate import make_interp_spline, make_lsq_spline

        from OCP.collections import Array1_double, Array1_int, Array2_gp_Pnt
        from OCP.Geom import Geom_BSplineSurface
        from OCP.gp import gp_Pnt

        c, mot = self.curve, self.motion
        lim = getattr(self, "lim", None)
        if c.dim != 2 or mot.kind != "revolution" or not lim:
            return None
        s0, s1 = map(float, self.s_range)
        t0, t1 = map(float, self.t_range)
        if not (s1 > s0 and t1 > t0):
            return None
        if c.closed:
            kn, k = np.asarray(c.tck[0], float), int(c.tck[2])
            base = np.unique(np.mod(kn[k:len(kn) - k], 1.0))
            kn = np.concatenate([base + m for m in range(int(np.floor(s0)) - 1, int(np.ceil(s1)) + 2)])
        else:
            kn, k = np.asarray(c.spl.t, float), int(c.spl.k)
        if k != 3:
            return None
        gap = 1e-9 * (s1 - s0)
        # (each knot as often as the profile has it: a smoothing spline's inner knots are simple; a profile read along the
        # mesh's section (turned_profile.py) has double knots at its joints and triple ones at its creases. Written as simple
        # knots it failed the check below, so every such face was a sampled fit of up to 600 rows, 12-24)
        br, mult = np.unique(kn[(kn > s0 + gap) & (kn < s1 - gap)], return_counts=True)
        mult = np.minimum(mult, 3)
        if getattr(c, "tangent_ends", False):
            # (each join of the curve with its tangent line is C1: a double knot there)
            for e in (0.0, 1.0):
                if s0 + gap < e < s1 - gap:
                    hit = np.abs(br - e) <= gap
                    if hit.any():
                        mult[hit] = 2
                    else:
                        br, mult = np.r_[br, e], np.r_[mult, 2]
            o = np.argsort(br)
            br, mult = br[o], mult[o]
        tk = np.r_[[s0] * 4, np.repeat(br, mult), [s1] * 4]
        edges = np.r_[s0, br, s1]
        u = np.unique(np.concatenate([np.linspace(a, b, 5) for a, b in zip(edges[:-1], edges[1:])]))
        Y = c.at(u)
        spl = make_lsq_spline(u, Y, tk, k=3)
        chk = 0.5 * (u[1:] + u[:-1])
        size = max(float(np.ptp(Y, axis=0).max()), 1e-12)
        if not np.isfinite(spl.c).all() or float(np.abs(spl(chk) - c.at(chk)).max()) > 1e-9 * size:
            return None
        C = np.asarray(spl.c, float)                       # (rho, z) poles
        rewrite = float(np.abs(spl(chk) - c.at(chk)).max())
        rmax = max(float(np.abs(C[:, 0]).max()), 1e-12)
        # (the budget, derived: a corner within dev of the profile stays within the limit on the saved surface when the
        # saved surface strays from the swept one by no more than lim - dev. That stray is the profile's rewrite above
        # (measured) plus the circle's error times the radius, so the circle gets what is left of lim - dev after the
        # rewrite. No share is picked; the floor 1e-3 lim only keeps a profile at the limit buildable)
        budget = max(lim - (getattr(self, "dev", 0.0) or 0.0) - rewrite, 1e-3 * lim)
        turn = t1 - t0
        n = int(max(CIRCLE_DEGREE, np.ceil(np.degrees(turn) / 8.0)))     # (one more point than the degree at least: with 4
        #                                                  spans a face turning by under 32 degrees raised, and was sampled, 12-24)
        circ = None
        while n <= 4096:
            v = np.linspace(0.0, 1.0, n + 1)
            phi = mot.phi0 + t0 + v * turn
            circ = make_interp_spline(v, np.c_[np.cos(phi), np.sin(phi)], k=CIRCLE_DEGREE)
            vm = np.linspace(0.0, 1.0, 32 * n + 1)
            pm = mot.phi0 + t0 + vm * turn
            err = float(np.abs(np.linalg.norm(circ(vm) - np.c_[np.cos(pm), np.sin(pm)], axis=1)).max())
            if err * rmax <= budget:
                break
            n *= 2
        else:
            return None
        D = np.asarray(circ.c, float)                      # circle poles
        vk_all = np.asarray(circ.t, float)
        nu, nv = len(C), len(D)
        poles = Array2_gp_Pnt(1, nu, 1, nv)
        for j in range(nv):
            X = (mot.a + np.outer(C[:, 1], mot.d) + np.outer(C[:, 0] * D[j, 0], mot.u) + np.outer(C[:, 0] * D[j, 1], mot.v))
            for i in range(nu):
                poles.SetValue(i + 1, j + 1, gp_Pnt(*map(float, X[i])))
        uk = np.r_[s0, br, s1]
        um = np.r_[4, mult, 4]
        UK, UM = Array1_double(1, len(uk)), Array1_int(1, len(uk))
        for i in range(len(uk)):
            UK.SetValue(i + 1, float((uk[i] - s0) / (s1 - s0)))
            UM.SetValue(i + 1, int(um[i]))
        vk, vm_ = np.unique(vk_all, return_counts=True)
        VK, VM = Array1_double(1, len(vk)), Array1_int(1, len(vk))
        for i in range(len(vk)):
            VK.SetValue(i + 1, float(vk[i]))
            VM.SetValue(i + 1, int(vm_[i]))
        g = Geom_BSplineSurface(poles, UK, VK, UM, VM, 3, CIRCLE_DEGREE)
        # (checked against the swept surface itself, between the knots too)
        rs = np.random.default_rng(0)
        su, sv = rs.random(400), rs.random(400)
        X = self.X(s0 + su * (s1 - s0), t0 + sv * turn)
        worst = max(g.Value(float(a), float(b)).Distance(gp_Pnt(*map(float, x))) for a, b, x in zip(su, sv, X))
        if not np.isfinite(worst) or worst > budget:
            return None
        return g

    def _exact_extrusion(self):
        """Design-intent prototype. The extruded surface as the curve's own poles and knots, straight along the
        direction, or None when the curve's piece over the range can't be written that way exactly."""
        from scipy.interpolate import make_lsq_spline

        from OCP.collections import Array1_double, Array1_int
        from OCP.collections import Array2_gp_Pnt
        from OCP.Geom import Geom_BSplineSurface
        from OCP.gp import gp_Pnt

        c = self.curve
        if c.dim != 2:
            return None
        s0, s1 = map(float, self.s_range)
        t0, t1 = map(float, self.t_range)
        if not (s1 > s0 and t1 > t0):
            return None
        if c.closed:
            kn = np.asarray(c.tck[0], float)
            k = int(c.tck[2])
        else:
            kn = np.asarray(c.spl.t, float)
            k = int(c.spl.k)
        drawn = getattr(c, "drawn", False) and not c.closed     # (DESIGN_DRAWN_OUTLINE: of degree two, as it was drawn)
        if k != (2 if drawn else 3):
            return None
        gap = 1e-9 * (s1 - s0)
        br = np.unique(kn[(kn > s0 + gap) & (kn < s1 - gap)])
        t = np.r_[[s0] * (k + 1), br, [s1] * (k + 1)]
        # (four points in every span, ends included: the spline space with these breaks holds the curve's piece
        # exactly when its inner knots are simple, and least squares then returns it)
        edges = np.r_[s0, br, s1]
        u = np.unique(np.concatenate([np.linspace(a, b, 5) for a, b in zip(edges[:-1], edges[1:])]))
        Y = c.at(u)
        spl = make_lsq_spline(u, Y, t, k=k)
        chk = 0.5 * (u[1:] + u[:-1])
        size = max(float(np.ptp(Y, axis=0).max()), 1e-12)
        if not np.isfinite(spl.c).all() or float(np.abs(spl(chk) - c.at(chk)).max()) > 1e-9 * size:
            return None
        C = np.asarray(spl.c, float)
        n = len(C)
        poles = Array2_gp_Pnt(1, n, 1, 2)
        for j, tj in enumerate((t0, t1)):
            X = self.motion.from_profile(C, tj)
            for i in range(n):
                poles.SetValue(i + 1, j + 1, gp_Pnt(*map(float, X[i])))
        uk = np.r_[s0, br, s1]
        um = np.r_[k + 1, np.ones(len(br), dtype=int), k + 1]
        UK, UM = Array1_double(1, len(uk)), Array1_int(1, len(uk))
        for i in range(len(uk)):
            # (u and v run 0..1 over the ranges, as uv() and the edges placed by it expect)
            UK.SetValue(i + 1, float((uk[i] - s0) / (s1 - s0)))
            UM.SetValue(i + 1, int(um[i]))
        VK, VM = Array1_double(1, 2), Array1_int(1, 2)
        VK.SetValue(1, 0.0)
        VK.SetValue(2, 1.0)
        VM.SetValue(1, 2)
        VM.SetValue(2, 2)
        return Geom_BSplineSurface(poles, UK, VK, UM, VM, k, 1)

    def geom(self):
        if self._geom is None and self.motion.kind == "extrusion":
            import os

            if os.environ.get("DESIGN_TIERS") == "1" and os.environ.get("DESIGN_EXTRUDE_EXACT", "1") == "1":
                try:
                    self._geom = self._exact_extrusion()
                except Exception as fault:
                    faults.caught(fault)
                    self._geom = None
        if self._geom is None and TURNED_EXACT and self.motion.kind == "revolution" and getattr(self, "lim", None):
            try:
                self._geom = self._exact_revolution()
                self.exact = self._geom is not None
            except Exception as fault:
                faults.caught(fault)
                self._geom = None
        if self._geom is None:
            from OCP.Approx import Approx_IsoParametric
            from OCP.GeomAbs import GeomAbs_C2
            from OCP.GeomAPI import GeomAPI_PointsToBSplineSurface
            from OCP.collections import Array2_gp_Pnt as TColgp_Array2OfPnt
            from OCP.gp import gp_Pnt

            # along the sweep: by the turn round the axis, 4 degrees between
            # samples (24 samples fixed left 12 degrees on a mount's turned
            # face, which sagged 0.1 mm between them); an extrusion is
            # straight, a taper without twist straight along its lines (but
            # growing exponentially along them)
            turn = np.degrees(self.motion.turns(self.t_range[1] - self.t_range[0]))
            nv = int(np.clip(turn / 4.0 + 4, 8, 200))
            if self.motion.kind == "extrusion":
                nv = 4
            elif self.motion.kind == "taper" and abs(self.motion.twist) < 1e-3:
                nv = 8
            # samples along the profile by how sharply it bends (see
            # samples_for), and cubic pieces only: a gear's teeth sampled 80
            # times and fitted with up to degree 8 swung kilometres off its
            # 60 mm
            G = self.grid(nu=samples_for(self.curve, self.s_range), nv=nv)
            arr = TColgp_Array2OfPnt(1, G.shape[0], 1, G.shape[1])
            for i in range(G.shape[0]):
                for j in range(G.shape[1]):
                    arr.SetValue(i + 1, j + 1, gp_Pnt(*map(float, G[i, j])))
            # evenly spaced parameters: u and v are the profile position and
            # the sweep, scaled to 0..1 (see uv), so edges can be placed on
            # the face exactly instead of by projection (which went astray
            # on twisted flanks, and left the faces invalid)
            fit_tol = max(0.05 * self.tol, 1e-7)
            if getattr(self, "lim", None):
                # (turned faces) the saved surface may stray from the profile by what the limit leaves after the
                # profile's own worst corner, so a corner within the limit on the profile stays within it once saved
                fit_tol = max(min(fit_tol, self.lim - (getattr(self, "dev", 0.0) or 0.0)), 1e-3 * self.lim)
            ap = GeomAPI_PointsToBSplineSurface(arr, Approx_IsoParametric, 3, 3, GeomAbs_C2, fit_tol)
            self._geom = ap.Surface()
        return self._geom


def fit_swept(P, N, W, tol, X=None, margin=0.05, motion=None):
    """A swept surface through a patch (triangle centres P with unit normals
    N and areas W, for the motion; its corners X, which lie on the true
    surface, for the profile), or None when the patch isn't one. Returns
    (surface, deviation of the corners from it)."""
    mot = fit_motion(P, N, W) if motion is None else set_phi0(copy_motion(motion), P)
    if mot is None:
        return None, np.inf
    if mot.kind == "taper" and X is not None:
        mot = refine_taper(mot, X)
    Q, t = mot.to_profile(P if X is None else X)
    if not (np.isfinite(Q).all() and np.isfinite(t).all()):
        return None, np.inf
    O = order_curve(Q, 0.25 * tol, all_points=ORDER_ALL)
    if O is None:
        return None, np.inf
    closed = _is_loop(O, Q, tol)
    try:
        curve = ProfileCurve(O, tol, closed=closed)
    except Exception as fault:
        faults.caught(fault)
        return None, np.inf
    d, s = curve.nearest(Q)
    dev = float(np.percentile(d, 99)) if len(d) else np.inf
    if SWEEP_CLAMP and not closed and dev > tol and len(O) >= 4:
        # (profile surfaces, DESIGN_SWEEP_CLAMP) a second method on demand: only when the profile is off the mesh, once
        # more with its ends held to the ordered profile's end points, kept only if it then holds the corners. On five
        # designer faces of the easy ABC parts (00001910, 00004273, 00005019, 00008251) the free ends were 1.1 to 2.5
        # tolerances off and the held ends 0.28 to 0.95 (freeform/profile/CENSUS_C93.md, group A).
        # (DESIGN_SWEEP_CLAMP_ENDS) asked only on that cause's evidence: the corners off the first curve lie past its
        # ends (their nearest curve point is an end point), as all of group A's do.
        off = d > tol
        past = int((off & ((s <= CLAMP_END_EPS) | (s >= 1.0 - CLAMP_END_EPS))).sum())
        share = past / max(int(off.sum()), 1)
        if CLAMP_ENDS and share < CLAMP_ENDS_SHARE:
            CLAMP_COUNT[2] += 1
            if CLAMP_LOG:
                print(f"SWEEPCLAMP1 off {int(off.sum())} past the ends {past}: not asked", flush=True)
        else:
            CLAMP_COUNT[0] += 1
            try:
                c2 = ProfileCurve(O, tol, end_weight=CLAMP_END_WEIGHT)
                d2, s2 = c2.nearest(Q)
                dev2 = float(np.percentile(d2, 99)) if len(d2) else np.inf
            except Exception as fault:
                faults.caught(fault)
                dev2 = np.inf
            if CLAMP_LOG:
                print(f"SWEEPCLAMP1 off {int(off.sum())} past the ends {past}: dev {dev / tol:.3f} > {dev2 / tol:.3f} tol, "
                      f"{'passed' if dev2 <= tol else 'failed'}", flush=True)
            if dev2 <= tol:
                CLAMP_COUNT[1] += 1
                curve, d, s, dev = c2, d2, s2, dev2
    if closed:
        # all the way round: see SweptSurface.halves
        surf = SweptSurface(mot, curve, (0.0, 1.0), (t.min(), t.max()), tol)
        surf.dev = dev
        return surf, dev
    ds = max(s.max() - s.min(), 1e-6)
    dt = max(t.max() - t.min(), 1e-9)
    # a little beyond the patch on every side (the curve is extended past
    # its ends): the face's edges must lie inside the surface, not on its
    # border, or they fall a hair outside it and the face is invalid
    s_range = (s.min() - margin * ds, s.max() + margin * ds)
    t_range = (t.min() - margin * dt, t.max() + margin * dt)
    surf = SweptSurface(mot, curve, s_range, t_range, tol)
    surf.dev = dev
    return surf, dev


def _one_curve(mot, X, tris, tol, lim):
    """(turned faces, DESIGN_TURNED_LOOK) Whether the face's section can be one curve, asked before its axis is polished. First
    about the given axis, corners within tol of each other counted as one foot (tol: the segmenter's tolerance): one curve goes on
    to the reading. The given axis comes from facet normals and can stand farther off than tol, so more than one curve there is no
    answer yet: the axis is polished briefly (at most BRIEF_POINTS corners), and the face is refused only if its section is still
    not one curve about that axis at a width of J plus twice what the brief polish moved the corners in the profile plane (two
    corners of one foot can each be off by that much), and of tol at least. Polishing in full is what a refusal cost: 12-24, a
    tube's five candidates (326 to 1,341 corners, 17 to 219 curves) took 75 s to be refused, this look 1.5 s. Measured, not proved,
    on the 36 candidates of ring_cut, that tube and two other parts: 8 refused here, none of which the reading took. The brief
    polish is needed: about the given axis alone two of ring_cut's six right faces (125 and 665 triangles, their axes 5,500 J off)
    read as 3 and 11 curves."""
    from .profile import section_v1

    def one(m, h):
        return len(section_v1.order_feet(m.to_profile(X)[0], np.asarray(tris), h)[0]) == 1

    if not np.isfinite(mot.to_profile(X)[0]).all() or one(mot, tol):
        return True
    m = refine_revolution_fine(mot, X, BRIEF_POINTS, brief=True)

    def at(k):   # every corner's radius and height about an axis, heights from the first corner
        w = X - k.a
        h = w @ k.d
        return np.stack([np.linalg.norm(w - h[:, None] * k.d, axis=1), h - h[0]], 1)

    moved = float(np.linalg.norm(at(m) - at(mot), axis=1).max())
    return one(m, max(tol, lim + 2.0 * moved))


def fit_turned(P, N, W, tol, X, lim, motion=None, margin=0.05, tris=None, rule=None, half=None):
    """(turned faces, step 1, DESIGN_TURNED_LIMIT) A revolution through a patch, its profile held to the file's limit lim:
    (surface, its corners' worst distance, why). The swept fit above holds a profile to the segmenter's tolerance (0.0193 mm
    on the known-answer ring, 633 times its limit), and its axis comes from facet normals (8 to 94 limits off the design's on
    the ring and test part 5's face 4); here the axis is refined on the corners (refine_revolution, then refine_revolution_fine), the corners about it are
    ordered along the profile by their feet on the swept fit's coarse profile and averaged in cells one limit wide, and a cubic smoothing spline (Dierckx, chord length) is lowered until EVERY corner lies within
    lim of it. If none does, the reading is declined (surface None) and the patch goes on as before. why: "taken",
    "not a revolution", "no rows", "not one curve", "past the limit" (with the best worst distance). With DESIGN_TURNED_PROFILE
    the profile is read along the mesh's section instead (turned_profile.py), from tris (the face's triangles as indices into
    X) and rule (the mesher's rule, profile.rule), and the further reasons are "closed profile", "pieces out of order",
    "repeated foot", "no triangles" and "between chords".
    half: "first" or "second" gives that reading alone (the second hangs on nothing the first finds); better_half says which of the two is the answer."""
    mot = fit_motion(P, N, W) if motion is None else set_phi0(copy_motion(motion), P)
    if mot is None or mot.kind != "revolution" or not lim or lim <= 0:
        return None, np.inf, "not a revolution"
    X = np.asarray(X, float)
    if TURNED_LOOK and TURNED_PROFILE and tris is not None and not _one_curve(mot, X, tris, tol, lim):
        return None, np.inf, "not one curve at the first look"
    # (12-19: refine_revolution's line-fit thickness reads 3 limits even about the design's own axis; the fine stage alone,
    # from the normals' axis, lands the known-answer ring's 0.07 limits off in 4.7 s, and the two stages together cost 2.2 s
    # more for the same. The coarse stage is asked only on demand: when the first reading is declined, once more from it.)
    if half == "second":
        return _fit_turned_about(refine_revolution_fine(refine_revolution(mot, X), X), X, tol, lim, margin, tris, rule)
    m = refine_revolution_fine(mot, X)
    first = _fit_turned_about(m, X, tol, lim, margin, tris, rule)
    if first[2] == "taken":
        return first
    # (on demand, when declined past the limit: the axis polished on twice the corners, and twice again, while a polish
    # still moves it by a floor of the file or more (a smaller move is below what the file can tell). The known-answer ring
    # at 0.3 scale: on 2,000 corners the axis stays 0.56 limits off and the profile would need 1,187 poles; on 4,000 it is
    # 0.09 off, on 8,000 0.003 off and 115 poles hold every corner within 0.36 limits. The worst corner is no guide: it
    # rose from 1.8 to 2.4 limits on the way.)
    floor = lim / TURNED_FLOORS
    span = max(float(np.linalg.norm(X - X.mean(0), axis=1).max()), 1e-9)
    points = 2 * REFINE_POINTS
    while first[2] == "past the limit" and points < 2 * len(X):
        m2 = refine_revolution_fine(m, X, points)
        c = X.mean(0)
        moved = (np.linalg.norm(np.cross(m2.d, m.d)) * span
                 + np.linalg.norm(np.cross((m2.a + ((c - m2.a) @ m2.d) * m2.d) - (m.a + ((c - m.a) @ m.d) * m.d), m.d)))
        m = m2
        more = _fit_turned_about(m, X, tol, lim, margin, tris, rule)
        if more[2] == "taken":
            return more
        if more[1] < first[1]:
            first = more
        if moved < floor:
            break
        points *= 2
    if half == "first":
        return first
    return better_half(first, _fit_turned_about(refine_revolution_fine(refine_revolution(mot, X), X), X, tol, lim, margin, tris, rule))


def better_half(first, second):
    """fit_turned's answer from its two readings, where the first was declined."""
    return second if second[2] == "taken" or second[1] < first[1] else first


def turned_closed_round(P, X, tol, motion):
    """(turned faces) Whether a revolution candidate's profile is closed and goes all the way round, read about the
    normals' axis: the sweep pass refuses such a candidate whatever the reading finds (code 14: a closed profile all the
    way round is step 2's), so it is not read. (12-19, the known-answer ring at 0.3 scale: both candidates were read,
    43.8 s, held within 0.30 and 0.49 limits, and then refused; the output was the switch-off one.) The test is the
    swept fit's: a closed profile's sweep spans its corners' angles without margin (fit_swept), and the pass refuses past
    1.95 half turns. At the segmenter's tolerance the normals' axis is close enough to tell closed from open."""
    mot = set_phi0(copy_motion(motion), P)
    Q, t = mot.to_profile(np.asarray(X, float))
    if not (np.isfinite(Q).all() and np.isfinite(t).all()) or len(Q) < 12:
        return False
    if mot.turns(float(t.max() - t.min())) <= 1.95 * np.pi:
        return False
    O0 = order_curve(Q, 0.25 * tol, all_points=ORDER_ALL)
    return O0 is not None and len(O0) >= 4 and _is_loop(O0, Q, tol)


def _spans_held(spline, u, O, closed, curve, f=None):
    """(turned faces, DESIGN_TURNED_SPANS) A profile is determined by its rows only where every knot span holds one: a
    span with no row leaves the cubic free there (Schoenberg-Whitney). 12-20, the known-answer ring: every turned region's
    corners as one closed profile held each corner within 0.87 limits on 475 poles, but 73 of its knot spans held no row
    and between the rows the surface stood up to 1,494 limits off the designer's; a counted rule (rows at least 2p + 4)
    let it through. The spline is returned as it is when every span holds a row; otherwise the knots that bound empty
    spans are dropped (walking along the profile, a knot is kept only once a row has fallen since the last kept one) and
    the curve is fitted again by least squares on the knots left (None when that fit can't be made). The rows are placed
    by their feet on the fitted curve, where it passes them: by their own parameters (u, chord length) every span holds
    one, since FITPACK puts its knots at the data's parameters, and a curve that runs out and back between two rows still
    passes the test there. u: the rows' parameters (0..1; a closed profile's without its repeated start), used for the
    refit; O: the rows; curve: the fitted ProfileCurve."""
    from scipy.interpolate import make_lsq_spline, splprep

    k = 3
    t = np.asarray(spline[0] if closed else spline.t, float)
    br = np.unique(t[k:len(t) - k])
    br = br[(br >= 0.0) & (br <= 1.0)]
    uu = np.r_[u, 1.0] if closed else np.asarray(u, float)
    _, feet = curve.nearest(np.asarray(O, float))
    feet = np.mod(feet, 1.0) if closed else np.clip(feet, 0.0, 1.0)
    cnt = np.histogram(feet, bins=br)[0]
    empty = int((cnt == 0).sum())
    if not empty:
        return spline
    keep = [br[0]]
    for q in br[1:-1]:
        if ((feet >= keep[-1]) & (feet < q)).any():
            keep.append(q)
    if len(keep) > 1 and not ((feet >= keep[-1]) & (feet <= br[-1])).any():
        keep.pop()
    ti = np.array(keep[1:], float)
    out = None
    try:
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            if closed:
                if len(ti) >= k:
                    full = np.r_[ti[-k:] - 1.0, 0.0, ti, 1.0, ti[:k] + 1.0]
                    out, _ = splprep(np.vstack([O, O[:1]]).T, u=uu, k=k, per=1, task=-1, t=full)
            else:
                out = make_lsq_spline(uu, np.asarray(O, float).T, np.r_[[0.0] * (k + 1), ti, [1.0] * (k + 1)], k=k, axis=1)
    except Exception as fault:
        faults.caught(fault)
        out = None
    if TURNED_SPANS_LOG:
        print(f"TURNED spans: smoothing {f}, {'closed' if closed else 'open'} profile, {len(O)} rows, {len(br) - 1} knot spans, "
              f"{empty} without a row: {'re-knotted to ' + str(len(ti) + 1) + ' spans' if out is not None else 'declined'}", flush=True)
    return out


def _hull_held(spline, u, O, closed, curve, lim, f=None):
    """(turned faces, DESIGN_TURNED_HULL) Between two consecutive corner rows the mesh says only that its triangles bridge
    them as flat chords, and a curve there that bends one way and then the other has nothing behind it. The profile is
    held, between each pair of rows taken in order along it, to the triangle of their chord and its own tangents at them
    (no inflection where the mesh shows none), within the limit: a point farther outside it than that is a turn the rows
    don't carry. Where one is, the knots bounding the knot span that holds the gap are dropped and the curve fitted again
    (as _spans_held does, up to three times); still outside, the spline is refused (None). 12-20, the known-answer ring:
    the held-axis profile of 877 triangles ran 0.89 mm from the row at radius 37.61 to its end row at 38.50 with no row
    between, and sagged past the end's tangent 86 limits below the designer's surface (the flat bottom's level, z = -5).
    Returns the spline (re-knotted or as it was) or None."""
    from scipy.interpolate import make_lsq_spline, splprep

    k = 3
    O = np.asarray(O, float)
    uu = np.r_[u, 1.0] if closed else np.asarray(u, float)
    for _round in range(4):
        _, feet = curve.nearest(O)
        feet = np.sort(np.mod(feet, 1.0) if closed else np.clip(feet, 0.0, 1.0))
        pairs = list(zip(feet[:-1], feet[1:])) + ([(feet[-1], feet[0] + 1.0)] if closed else [])
        h = 1e-6
        worst, gap = 0.0, None
        for a, b in pairs:
            if b - a <= 4 * h:
                continue
            P0, P1 = curve.at(np.array([a]))[0], curve.at(np.array([b]))[0]
            T0 = curve.at(np.array([a + h]))[0] - curve.at(np.array([a - h]))[0]
            T1 = curve.at(np.array([b + h]))[0] - curve.at(np.array([b - h]))[0]
            S = curve.at(np.linspace(a, b, 18)[1:-1])
            ch = P1 - P0
            L = float(np.linalg.norm(ch))
            if L <= 0:
                continue
            def side(o, dvec, pts):
                n = np.array([-dvec[1], dvec[0]]) / max(float(np.linalg.norm(dvec)), 1e-300)
                return (pts - o) @ n
            # outside the chord: on the other side from the tangents' meeting (the bulge's side is the tangent at P0's side)
            sc = side(P0, ch, S)
            s0 = side(P0, ch, (P0 + T0)[None])[0]
            bulge = np.sign(s0) if abs(s0) > 0 else (np.sign(np.median(sc)) or 1.0)
            out_c = np.maximum(-bulge * sc, 0.0)
            # past either tangent line, away from the chord
            st0 = side(P0, T0, S); ref0 = side(P0, T0, P1[None])[0]
            st1 = side(P1, T1, S); ref1 = side(P1, T1, P0[None])[0]
            out_0 = np.maximum(-np.sign(ref0) * st0, 0.0) if ref0 != 0 else np.zeros(len(S))
            out_1 = np.maximum(-np.sign(ref1) * st1, 0.0) if ref1 != 0 else np.zeros(len(S))
            e = float(max(out_c.max(), out_0.max(), out_1.max()))
            if e > worst:
                worst, gap = e, (a, b)
        if worst <= lim:
            if TURNED_SPANS_LOG and _round:
                print(f"TURNED hull: smoothing {f}, {'closed' if closed else 'open'} profile, {len(O)} rows: held after {_round} refit(s)", flush=True)
            return spline
        if _round == 3:
            break
        t = np.asarray(spline[0] if closed else spline.t, float)
        br = np.unique(t[k:len(t) - k])
        inner = br[(br > 0.0) & (br < 1.0)]
        if not len(inner):
            break
        mid = 0.5 * (gap[0] + gap[1]) % 1.0 if closed else 0.5 * (gap[0] + gap[1])
        lo = inner[inner <= mid]; hi = inner[inner > mid]
        drop = set()
        if len(lo):
            drop.add(float(lo.max()))
        if len(hi):
            drop.add(float(hi.min()))
        ti = np.array([q for q in inner if float(q) not in drop], float)
        out = None
        try:
            import warnings
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                if closed:
                    if len(ti) >= k:
                        full = np.r_[ti[-k:] - 1.0, 0.0, ti, 1.0, ti[:k] + 1.0]
                        out, _ = splprep(np.vstack([O, O[:1]]).T, u=uu, k=k, per=1, task=-1, t=full)
                else:
                    out = make_lsq_spline(uu, O.T, np.r_[[0.0] * (k + 1), ti, [1.0] * (k + 1)], k=k, axis=1)
        except Exception as fault:
            faults.caught(fault)
            out = None
        if out is None:
            break
        spline = out
        samples = len(curve.S) if hasattr(curve, "S") else 2000
        curve = ProfileCurve.from_spline(O, curve.tol if hasattr(curve, "tol") else 0.0, closed, out, samples)
    if TURNED_SPANS_LOG:
        print(f"TURNED hull: smoothing {f}, {'closed' if closed else 'open'} profile, {len(O)} rows: outside by {worst / lim:.2f} limits, declined", flush=True)
    return None


def _profile_about(mot, Q, t, X, tol, lim, margin, tris, rule):
    """(turned faces, DESIGN_TURNED_PROFILE) _fit_turned_about's profile read along the mesh's own section (turned_profile.py):
    taken only if every corner lies within lim of it and every mesh edge within its allowance (turned_profile.between). The
    reading's pieces, creases and gaps ride on the curve as profile_info, for the log."""
    from . import turned_profile as TP

    if tris is None:
        return None, np.inf, "no triangles"
    spl, info = TP.read(Q, tris, lim, rule)
    TP.LAST["info"] = info
    if spl is None:
        return None, np.inf, info["why"]
    curve = ProfileCurve.from_spline(Q, tol, False, spl, TP.samples(info["length"], lim))
    curve.profile_info = info
    d, s = curve.nearest(Q)
    worst = float(d.max())
    if worst > lim:
        return None, worst, "past the limit"
    # (the gaps decide only where the mesher's rule is read; elsewhere they would only be reported, at 15 to 29 s a face of
    # 10,000 triangles on ring_cut, so they are read then only under the log switch)
    if not TP.no_rule(rule) or TURNED_GAPS_LOG:
        held, gaps = TP.between(mot, curve, X, tris, lim, rule)
        info.update(gaps)
        if not held:
            return None, worst, "between chords"
    ds = max(s.max() - s.min(), 1e-6)
    dt = max(t.max() - t.min(), 1e-9)
    surf = SweptSurface(mot, curve, (s.min() - margin * ds, s.max() + margin * ds), (t.min() - margin * dt, t.max() + margin * dt), tol)
    surf.dev = worst
    surf.lim = lim
    return surf, worst, "taken"


def _fit_turned_about(mot, X, tol, lim, margin, tris=None, rule=None):
    """(turned faces) fit_turned about one axis: (surface, worst corner distance, why)."""
    from scipy.interpolate import make_splprep, splprep

    Q, t = mot.to_profile(X)
    if not (np.isfinite(Q).all() and np.isfinite(t).all()) or len(Q) < 12:
        return None, np.inf, "no rows"
    if TURNED_PROFILE:
        return _profile_about(mot, Q, t, X, tol, lim, margin, tris, rule)
    # (12-19: corners grouped into rows by chaining neighbours within a few limits failed on the known-answer ring, whose
    # FreeCAD mesh lies along the designer's iso-lines, not along circles: 1,295 groups, median 2 corners, spread up to 17
    # limits, and their means did not order into one curve.) Ordered instead by each corner's foot on the profile the
    # swept fit reads at the segmenter's tolerance, averaged in cells one limit wide, then reordered by their feet on the
    # fine curve once it exists.
    O0 = order_curve(Q, 0.25 * tol, all_points=ORDER_ALL)
    if O0 is None or len(O0) < 4:
        return None, np.inf, "not one curve"
    closed = _is_loop(O0, Q, tol)
    try:
        coarse = ProfileCurve(O0, tol, closed=closed)
    except Exception as fault:
        faults.caught(fault)
        return None, np.inf, "not one curve"
    _, s0 = coarse.nearest(Q)
    cell = np.floor(Q / lim).astype(np.int64)
    _, lab = np.unique(cell, axis=0, return_inverse=True)
    lab = lab.ravel()
    cnt = np.bincount(lab)
    R = np.zeros((len(cnt), 2)); np.add.at(R, lab, Q); R /= cnt[:, None]
    sR = np.bincount(lab, weights=s0) / cnt
    if len(R) < 8:
        return None, np.inf, "no rows"
    O = R[np.argsort(sR, kind="stable")]

    def scan(O):
        seg = np.linalg.norm(np.diff(np.vstack([O, O[:1]]) if closed else O, axis=0), axis=1)
        length = float(seg.sum())
        # dense polyline: its chords' sag stays well under the limit (a sample every limit-sized step, bounded)
        samples = int(np.clip(length / max(lim, 1e-12), 2000, 400000))
        best = (np.inf, None)
        for f in TURNED_SMOOTH:
            sm = len(O) * (f * lim) ** 2
            try:
                import warnings
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    if closed:
                        u = np.r_[0.0, np.cumsum(seg[:-1])] / length
                        # (TURNED_NEST: the knots stop one pole past MAX_POLES, which the next line refuses as it did the
                        # fit run to its end; the knots chosen before that don't depend on where they stop. Not at
                        # s = 0: interpolation needs room for a knot at every point, or FITPACK calls the input wrong)
                        tck, _ = splprep(np.vstack([O, O[:1]]).T, u=np.r_[u, 1.0], k=3, per=1, s=sm,
                                         nest=min(len(O) + 8, TURNED_NEST) if TURNED_NEST and sm > 0 else len(O) + 8)
                        if len(tck[0]) - 4 > MAX_POLES:
                            continue
                        curve = ProfileCurve.from_spline(O, tol, True, tck, samples)
                        if TURNED_SPANS:
                            held = _spans_held(tck, u, O, True, curve, f)
                            if held is None:
                                continue
                            if held is not tck:
                                curve = ProfileCurve.from_spline(O, tol, True, held, samples)
                                curve.reknotted = True
                                tck = held
                        if TURNED_HULL:
                            h2 = _hull_held(tck, u, O, True, curve, lim, f)
                            if h2 is None:
                                continue
                            if h2 is not tck:
                                curve = ProfileCurve.from_spline(O, tol, True, h2, samples)
                                curve.reknotted = True
                    else:
                        u = np.r_[0.0, np.cumsum(seg)] / length
                        # (TURNED_NEST, 12-23: scipy adds knots one at a time, each with a fit of its own, up to one per
                        # point when the points are no curve: 8,859 rows of a piece that isn't on the profile cost 77
                        # minutes without ending. Stopped one pole past MAX_POLES the fit is refused just below, as
                        # before. Not at s = 0: that is interpolation, which takes no knot limit and is quick)
                        spl, _ = (make_splprep(O.T, u=u, k=3, s=sm, nest=TURNED_NEST) if TURNED_NEST and sm > 0
                                  else make_splprep(O.T, u=u, k=3, s=sm))
                        if len(spl.t) - 4 > MAX_POLES:
                            continue
                        curve = ProfileCurve.from_spline(O, tol, False, spl, samples)
                        if TURNED_SPANS:
                            held = _spans_held(spl, u, O, False, curve, f)
                            if held is None:
                                continue
                            if held is not spl:
                                curve = ProfileCurve.from_spline(O, tol, False, held, samples)
                                curve.reknotted = True
                                spl = held
                        if TURNED_HULL:
                            h2 = _hull_held(spl, u, O, False, curve, lim, f)
                            if h2 is None:
                                continue
                            if h2 is not spl:
                                curve = ProfileCurve.from_spline(O, tol, False, h2, samples)
                                curve.reknotted = True
            except Exception as fault:
                faults.caught(fault)
                continue
            d, s = curve.nearest(Q)
            worst = float(d.max())
            if worst < best[0]:
                best = (worst, (curve, d, s))
            if worst <= lim:
                break
        return best

    best = scan(O)
    if best[1] is not None and best[0] > lim:
        # reordered by the feet on the best fine curve, and fitted once more
        _, sf = best[1][0].nearest(R)
        b2 = scan(R[np.argsort(sf, kind="stable")])
        if b2[0] < best[0]:
            best = b2
    worst, got = best
    if got is None or worst > lim:
        return None, worst, "past the limit"
    curve, d, s = got
    if closed:
        surf = SweptSurface(mot, curve, (0.0, 1.0), (t.min(), t.max()), tol)
    else:
        ds = max(s.max() - s.min(), 1e-6)
        dt = max(t.max() - t.min(), 1e-9)
        surf = SweptSurface(mot, curve, (s.min() - margin * ds, s.max() + margin * ds), (t.min() - margin * dt, t.max() + margin * dt), tol)
    surf.dev = worst
    surf.lim = lim
    return surf, worst, "taken"
