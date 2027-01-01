"""How far points lie from a thread's faces, for all points at once.

OpenCascade answers "how far is this point from this face" one point at a time, by a search over the whole surface: 10 ms on a
thread's flank, and the last comparison asks it thousands of times. A thread needs no search. Turned back along its own screw
motion, a point is two numbers, its radius and its phase, and the surface is one line in that plane, its profile: the nearest
place on the profile is a glance along a table. From there a few Gauss-Newton steps on the face's OWN surface (its B-spline, not
the ideal helix) give the foot to rounding, so the answer is the distance to the face as built, not to what it was meant to be.

What a face needs: its surface (a B-spline that repeats itself under a screw motion, or a plane, cylinder, cone, sphere or
torus, whose foot is a formula), and its outline. The outline is cut into upright strips in the face's own (u, v), in each of
which the inside is one or more trapezoids: that says whether a foot lies on the face. The face's other nearest points lie on
its outline: the edges' own 3D curves are asked, again for all points at once.

An answer is always the distance to a real point of the face, so it can only err on the far side, never hide a gap. A face this
can't describe is None, and the caller measures it as before.
"""
# Modified 2026-12-29 (with DESIGN_THREAD_LOOK=1, off by default): new; fidelity.py and cad.py ask it first.
import math
import os

import numpy as np
from scipy.interpolate import BSpline
from scipy.spatial import cKDTree

from . import faults

ON = os.environ.get("DESIGN_THREAD_LOOK", "0") == "1"
FINE = 1e-6             # share of the face's size: an outline is sampled until its samples, joined, stand no farther off it
LOOSE = 0.01            # ... or this share of the edge's own tolerance, where that is more
PIECE = 0.02            # share of the face's size: the longest piece of an outline (only for finding the nearest one quickly)
MOTION = 1e-3           # share of the face's size: a B-spline farther than this from repeating itself under one screw motion is no thread
SAMPLES = 1 << 14       # most samples of one edge; more is no thread's border
SPECK = 1e-9            # share of the largest triangle's area: a smaller one is rounding, not a piece of the face
GROUPS = 6              # most groups of an outline's pieces by size
BLOCK = 4096            # points measured at a time where the largest distance is looked for
STEPS = 20              # most Gauss-Newton steps; a near point needs three or four
ROWS = 4000             # most places along a surface at which its motion is read
CELLS = 4_000_000       # points x profile rows looked at in one go (memory)


def _xyz(p):
    return (p.X(), p.Y(), p.Z())


def _knots(b, way=""):
    """A B-spline's knots, each as often as it counts, as scipy wants them."""
    n = getattr(b, f"Nb{way}Knots")()
    return np.repeat([getattr(b, way + "Knot")(i + 1) for i in range(n)], [getattr(b, way + "Multiplicity")(i + 1) for i in range(n)])


def _sampler(curve, dims):
    """A function of many parameters at once: the curve's points and speeds there."""
    if str(curve.GetType()).endswith("BSplineCurve"):
        b = curve.BSpline()
        if not b.IsRational() and not b.IsPeriodic():
            f = BSpline(_knots(b), np.array([_xyz(q) if dims == 3 else (q.X(), q.Y())
                                             for q in (b.Pole(i + 1) for i in range(b.NbPoles()))]), b.Degree())
            g = f.derivative()
            return lambda t: (f(t), g(t))
    from OCP.gp import gp_Pnt, gp_Pnt2d, gp_Vec, gp_Vec2d
    p, w = (gp_Pnt(), gp_Vec()) if dims == 3 else (gp_Pnt2d(), gp_Vec2d())

    def one(t):
        curve.D1(t, p, w)
        return (_xyz(p), _xyz(w)) if dims == 3 else ((p.X(), p.Y()), (w.X(), w.Y()))
    return lambda t: tuple(np.array([one(x) for x in t.tolist()], float).reshape(-1, 2, dims).transpose(1, 0, 2))


def _breaks(curve):
    """The parameters between which an edge's curve bends smoothly, its ends among them."""
    from OCP.GeomAbs import GeomAbs_C1
    from OCP.collections import Array1_double
    a = Array1_double(1, curve.NbIntervals(GeomAbs_C1) + 1)
    curve.Intervals(a, GeomAbs_C1)
    return [a.Value(i) for i in range(1, a.Length() + 1)]


def _joins(segs):
    """The short pieces that close the gaps between one edge's end in (u, v) and the next one's start, nearest ends first."""
    P = np.vstack([q for s in segs for q in (s[0, :2], s[-1, 2:])])
    D, out = np.linalg.norm(P[:, None] - P[None], axis=2), []
    np.fill_diagonal(D, np.inf)
    for _ in range(len(segs)):
        i, j = np.unravel_index(np.argmin(D), D.shape)
        out.append(np.r_[P[i], P[j]])
        D[[i, j]] = D[:, [i, j]] = np.inf
    return np.array(out)


def _strips(E, more=()):
    """The inside of an outline (its straight pieces in (u, v), rows of u, v, u, v) as trapezoids standing between neighbouring u
    of its corners and of ``more``: (those u, the first trapezoid of each strip, each one's v low and high at its left, at its right)."""
    E = np.where((E[:, 0] <= E[:, 2])[:, None], E, E[:, [2, 3, 0, 1]])
    same = 1e-11 * float(E[:, 2].max() - E[:, 0].min())
    us = np.unique(np.r_[E[:, 0], E[:, 2], more])
    us = us[np.r_[True, np.diff(us) > same]]
    a, b = (np.searchsorted(us, E[:, i], side="right") - 1 for i in (0, 2))     # (one u, one place: a closed line crosses every strip an even number of times)
    n = b - a
    if not n.any() or n.sum() > 50 * SAMPLES:
        raise ValueError("no outline, or one too wild")
    row = np.repeat(np.arange(len(E)), n)
    strip = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n) + np.repeat(a, n)

    def height(u):
        f = np.clip((u - E[row, 0]) / np.maximum(E[row, 2] - E[row, 0], 1e-300), 0, 1)
        return E[row, 1] + f * (E[row, 3] - E[row, 1])
    L, R = height(us[strip]), height(us[strip + 1])
    o = np.lexsort((L + R, strip))
    strip, L, R = strip[o], L[o], R[o]
    if (np.bincount(strip, minlength=len(us) - 1) % 2).any():
        raise ValueError("an outline that doesn't close")
    return us, np.searchsorted(strip[::2], np.arange(len(us))), np.c_[L[::2], L[1::2]], np.c_[R[::2], R[1::2]]


def _dot(a, b):
    return np.einsum("ij,ij->i", a, b)


class _Simple:
    """A plane, cylinder, cone, sphere or torus: its points and its nearest points by formula, in OpenCascade's own (u, v)."""

    def __init__(self, ad, kind):
        g = getattr(ad, kind)()
        ax = g.Position()
        self.kind, self.o = kind, np.array(_xyz(ax.Location()))
        self.x, self.y, self.z = (np.array(_xyz(d)) for d in (ax.XDirection(), ax.YDirection(), ax.Direction()))
        self.turns = (kind != "Plane", kind == "Torus")
        self.R = g.Radius() if kind in ("Cylinder", "Sphere") else g.RefRadius() if kind == "Cone" else g.MajorRadius() if kind == "Torus" else 0.0
        self.m = g.SemiAngle() if kind == "Cone" else g.MinorRadius() if kind == "Torus" else 0.0

    def at(self, u, v, slopes=False):
        """The points at (u, v), and with ``slopes`` the surface's two rates of change there."""
        if self.kind == "Plane":
            S = self.o + u[:, None] * self.x + v[:, None] * self.y
            return (S, np.broadcast_to(self.x, S.shape), np.broadcast_to(self.y, S.shape)) if slopes else S
        c, s = np.cos(u)[:, None], np.sin(u)[:, None]
        e, t, one = c * self.x + s * self.y, c * self.y - s * self.x, np.ones_like(v)
        if self.kind == "Cylinder":
            r, h, dr, dh = self.R * one, v, 0 * v, one
        elif self.kind == "Cone":
            r, h, dr, dh = self.R + v * math.sin(self.m), v * math.cos(self.m), math.sin(self.m) * one, math.cos(self.m) * one
        else:       # (a sphere is a torus whose tube is the whole radius and whose ring is none)
            R, m = (0.0, self.R) if self.kind == "Sphere" else (self.R, self.m)
            r, h, dr, dh = R + m * np.cos(v), m * np.sin(v), -m * np.sin(v), m * np.cos(v)
        S = self.o + r[:, None] * e + h[:, None] * self.z
        return (S, r[:, None] * t, dr[:, None] * e + dh[:, None] * self.z) if slopes else S

    def feet(self, X):
        w = X - self.o
        a, b, h = w @ self.x, w @ self.y, w @ self.z
        if self.kind == "Plane":
            return [(a, b)]
        u, r = np.arctan2(b, a), np.hypot(a, b)
        if self.kind == "Cylinder":
            return [(u, h)]
        if self.kind == "Sphere":
            return [(u, np.arctan2(h, r))]
        if self.kind == "Torus":
            return [(u, np.arctan2(h, r - self.R)), (u + math.pi, np.arctan2(h, -r - self.R))]
        s, c = math.sin(self.m), math.cos(self.m)
        return [(u, (r - self.R) * s + h * c), (u + math.pi, (-r - self.R) * s + h * c)]


class _Screw:
    """A B-spline surface that a screw motion maps onto itself. The motion is read from the surface alone: the rigid motion that
    takes its points at u to its points at u + step, the same for every u, or there is none."""

    kind, turns = "Screw", (False, False)

    def __init__(self, ad, size):
        s = ad.BSpline()
        if s.IsURational() or s.IsVRational() or s.IsUPeriodic() or s.IsVPeriodic():
            raise ValueError("a rational or periodic B-spline")
        nu, nv = s.NbUPoles(), s.NbVPoles()
        C = np.array([[_xyz(s.Pole(i + 1, j + 1)) for j in range(nv)] for i in range(nu)])      # (the adaptor has placed them)
        ku, kv = _knots(s, "U"), _knots(s, "V")
        self.lo, self.hi = np.array([ku[0], kv[0]]), np.array([ku[-1], kv[-1]])
        self.bu, self.bv = BSpline(ku, C.reshape(nu, -1), s.UDegree()), BSpline(kv, np.eye(nv), s.VDegree())
        self.du, self.dv, self.nv = self.bu.derivative(), self.bv.derivative(), nv
        self._motion(size, min(4 * nu, ROWS), min(max(33, 8 * nv), 257))

    def at(self, u, v, slopes=False):
        u, v = np.clip(u, self.lo[0], self.hi[0]), np.clip(v, self.lo[1], self.hi[1])
        A, B = self.bu(u).reshape(-1, self.nv, 3), self.bv(v)
        S = np.einsum("nj,njk->nk", B, A)
        if not slopes:
            return S
        return S, np.einsum("nj,njk->nk", B, self.du(u).reshape(-1, self.nv, 3)), np.einsum("nj,njk->nk", self.dv(v), A)

    def _motion(self, size, n, m):
        U, W = np.linspace(self.lo[0], self.hi[0], n), np.linspace(self.lo[1], self.hi[1], m)
        G = np.einsum("mj,njk->nmk", self.bv(W), self.bu(U).reshape(n, self.nv, 3))

        def rigid(j):       # the rotation and shift taking row i to row i + j, for all i at once (Kabsch)
            A, B = G[:-j].reshape(-1, 3), G[j:].reshape(-1, 3)
            a, b = A.mean(0), B.mean(0)
            u, _, vt = np.linalg.svd((A - a).T @ (B - b))
            R = vt.T @ np.diag([1, 1, np.sign(np.linalg.det(vt.T @ u.T))]) @ u.T
            return R, b - R @ a

        def twist(R):       # twice the sine of its angle, along its axis
            return np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
        R, t = rigid(1)
        d = twist(R)
        if np.linalg.norm(d) < 1e-6 or np.linalg.norm(G[:-1] @ R.T + t - G[1:], axis=2).max() > MOTION * size:
            raise ValueError("no turn, or not the same one everywhere")
        d /= np.linalg.norm(d)
        rate = math.atan2(0.5 * d @ twist(R), 0.5 * (np.trace(R) - 1))
        # (the axis is what a motion leaves in place, and is sharpest where the turn is nearest a half one)
        for j in (max(1, min(n // 2, round(math.pi / 2 / rate))), max(1, min(n // 2, round(math.pi / rate)))):
            R, t = rigid(j)
            e = np.linalg.svd(R - np.eye(3))[2][-1]
            d = e * np.sign(e @ d)
        a = np.linalg.lstsq(np.eye(3) - R, t - (t @ d) * d, rcond=None)[0]
        self.a, self.d = a, d
        self.x = np.cross(d, np.eye(3)[np.argmin(np.abs(d))])
        self.x /= np.linalg.norm(self.x)
        self.y = np.cross(d, self.x)
        r, th, z = (q.reshape(n, m) for q in self._polar(G.reshape(-1, 3)))
        th = np.unwrap(th, axis=0)
        self.c = float(np.polyfit(U, (th - th[0]).mean(1), 1)[0])            # radians per u
        self.p = float(np.polyfit(U, z.mean(1), 1)[0]) / self.c              # rise per radian
        if abs(self.p) * 2 * math.pi < MOTION * size:
            raise ValueError("no rise")
        k = n // 2
        self.W, self.prof = W, np.c_[r[k], z[k] - self.p * th[k]]            # (radius, height at azimuth 0) at each row of the profile
        self.u0 = U[k] - th[k] / self.c                                      # (u of azimuth 0, at each row of the profile)
        ang = self.c * (U - U[k])[:, None] + th[k][None]
        ideal = (a + self.prof[:, 0][None, :, None] * (np.cos(ang)[..., None] * self.x + np.sin(ang)[..., None] * self.y)
                 + (self.prof[:, 1][None] + self.p * ang)[..., None] * d)
        self.off = float(np.linalg.norm(ideal - G, axis=2).max())            # how far the surface is from that motion of its own middle row
        if self.off > MOTION * size:
            raise ValueError("no screw motion")

    def _polar(self, X):
        w = X - self.a
        a, b = w @ self.x, w @ self.y
        return np.hypot(a, b), np.arctan2(b, a), w @ self.d

    def feet(self, X):
        """The foot on the nearest turn, on the one below and on the one above."""
        out = [(np.empty(len(X)), np.empty(len(X))) for _ in range(3)]
        step, lead = max(1, CELLS // len(self.W)), 2 * math.pi * self.p
        for i in range(0, len(X), step):
            Y = X[i:i + step]
            r, th, z = self._polar(Y)
            h = z - self.p * th
            lean = r / np.hypot(r, self.p)          # (square to a flank, not along the axis: the helix leans it)
            k0 = np.round((h - self.prof[:, 1].mean()) / lead)
            for o, (u, v) in zip((0, -1, 1), out):
                k = k0 + o
                j = ((self.prof[None, :, 0] - r[:, None]) ** 2
                     + ((self.prof[None, :, 1] + (k * lead - h)[:, None]) * lean[:, None]) ** 2).argmin(1)
                u[i:i + step], v[i:i + step] = self._settle(Y, self.u0[j] + (th + 2 * math.pi * k) / self.c, self.W[j])
        return out

    def _settle(self, X, u, v):
        """Gauss-Newton on the surface itself, every point until it stops moving."""
        u, v = np.clip(u, self.lo[0], self.hi[0]), np.clip(v, self.lo[1], self.hi[1])
        go, still = np.arange(len(X)), 1e-10 * (abs(self.p) + self.prof[:, 0].max())
        for _ in range(STEPS):
            S, A, B = self.at(u[go], v[go], True)
            w = X[go] - S
            aa, ab, bb, ga, gb = _dot(A, A), _dot(A, B), _dot(B, B), _dot(w, A), _dot(w, B)
            det = np.maximum(aa * bb - ab * ab, 1e-300)
            nu = np.clip(u[go] + (bb * ga - ab * gb) / det, self.lo[0], self.hi[0])
            nv = np.clip(v[go] + (aa * gb - ab * ga) / det, self.lo[1], self.hi[1])
            moved = np.abs(nu - u[go]) * np.sqrt(aa) + np.abs(nv - v[go]) * np.sqrt(bb)
            u[go], v[go] = nu, nv
            go = go[moved > still]
            if not len(go):
                break
        return u, v


class Face:
    """One face, ready to be asked about any number of points (see the module's text). Raises ValueError where it can't be."""

    def __init__(self, face):
        from OCP.BRepAdaptor import BRepAdaptor_Surface
        from OCP.BRepBndLib import BRepBndLib
        from OCP.Bnd import Bnd_Box
        from OCP.TopAbs import TopAbs_REVERSED
        box = Bnd_Box()
        BRepBndLib.Add_s(face, box)
        if box.IsVoid():
            raise ValueError("nothing there")
        self.lo, self.hi = np.array(_xyz(box.CornerMin())), np.array(_xyz(box.CornerMax()))
        self.size = float(np.linalg.norm(self.hi - self.lo))
        ad = BRepAdaptor_Surface(face)
        kind = str(ad.GetType()).split("_")[-1]
        if kind == "BSplineSurface":
            self.s = _Screw(ad, self.size)
        elif kind in ("Plane", "Cylinder", "Cone", "Sphere", "Torus"):
            self.s = _Simple(ad, kind)
        else:
            raise ValueError(kind)
        self.back = face.Orientation() == TopAbs_REVERSED
        self._outline(face)

    def _outline(self, face):
        from OCP.BRep import BRep_Tool
        from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Curve2d
        from OCP.TopAbs import TopAbs_EDGE
        from OCP.TopExp import TopExp_Explorer
        from OCP.TopoDS import TopoDS
        self.edges, segs, pieces, off, self.gap = [], [], [], 0.0, 0.0
        ex = TopExp_Explorer(face, TopAbs_EDGE)
        while ex.More():
            e = TopoDS.Edge(ex.Current())
            ex.Next()
            c2, c3 = BRepAdaptor_Curve2d(e, face), None if BRep_Tool.Degenerated_s(e) else BRepAdaptor_Curve(e)
            # (from break to break of either curve: across a corner of the curve no halving would ever do)
            t = np.unique(np.concatenate([_breaks(c) for c in (c2, c3) if c is not None]))
            t = np.unique(np.concatenate([np.linspace(p, q, 3) for p, q in zip(t[:-1], t[1:])]))
            self.edges.append((_sampler(c2, 2), None if c3 is None else _sampler(c3, 3), t))
            lim = max(FINE * self.size, LOOSE * BRep_Tool.Tolerance_s(e))       # (an edge says itself how far off it may lie)
            off, self.gap = max(off, lim), max(self.gap, BRep_Tool.Tolerance_s(e))
            t, A = self._sampled(*self.edges[-1], lim)
            segs.append(np.c_[A[:-1, :2], A[1:, :2]])
            if c3 is not None:
                h = np.diff(t)[:, None]
                pieces.append(np.stack([A[:-1, 2:5], A[1:, 2:5], h * A[:-1, 5:], h * A[1:, 5:]], axis=1))
        if not pieces:
            raise ValueError("no outline")
        self.us, self.first, self.L, self.R = _strips(np.vstack(segs + [_joins(segs)]))
        self.H = np.vstack(pieces)          # the outline in space as cubic pieces: both ends, and the speeds there
        mid = 0.5 * (self.H[:, 0] + self.H[:, 1]) + (self.H[:, 2] - self.H[:, 3]) / 8
        # (the pieces by size, four times longer from one group to the next: within a group, few lie as near as the nearest does)
        half = np.maximum(np.linalg.norm(self.H[:, 0] - mid, axis=1), np.linalg.norm(self.H[:, 1] - mid, axis=1)) + off
        g = np.minimum(np.floor(np.log(half.max() / half) / math.log(4) + 1e-9), GROUPS - 1)
        self.groups = [(cKDTree(mid[i]), i, float(half[i].max())) for i in (np.nonzero(g == k)[0] for k in np.unique(g))]

    def _sampled(self, flat, solid, t, lim):
        """(parameters, samples) of one edge, each piece between two samples halved until it follows the edge to ``lim``: straight in
        the face's (u, v), and, with ``solid``, cubic in space."""
        def look(ts):
            return np.c_[flat(ts)[0], np.zeros((len(ts), 6)) if solid is None else np.hstack(solid(ts))]
        A, new = look(t), np.ones(len(t) - 1, bool)
        while new.any():
            k = np.nonzero(new)[0]
            h, tm = (t[k + 1] - t[k])[:, None], 0.5 * (t[k + 1] + t[k])
            P, Q, M = A[k], A[k + 1], look(tm)
            far = np.maximum(np.linalg.norm(self.s.at(*(0.5 * (P[:, :2] + Q[:, :2])).T) - self.s.at(*M[:, :2].T), axis=1),
                             np.linalg.norm(0.5 * (P[:, 2:5] + Q[:, 2:5]) + h / 8 * (P[:, 5:] - Q[:, 5:]) - M[:, 2:5], axis=1))
            bad = (far > lim) | (np.linalg.norm(Q[:, 2:5] - P[:, 2:5], axis=1) > PIECE * self.size)
            t, A = np.insert(t, k + 1, tm), np.insert(A, k + 1, M, axis=0)
            new, at = np.zeros(len(t) - 1, bool), k + np.arange(len(k))
            new[at[bad]] = new[at[bad] + 1] = True
            if len(t) > SAMPLES:
                raise ValueError("an edge too wild")
        return t, A

    def triangles(self, deflection, angle=0.25):
        """(points, triangles, (u, v) of the points) of a thread's face, every corner on its surface (on its edges, along the outline)
        and no triangle farther off it than ``deflection`` inside: the outline's strips, cut again at even turns of the screw, each trapezoid in rows. Turned as the
        face's outside is. None where the asked fineness isn't reached."""
        segs = []
        for flat, _, t in self.edges:
            A = self._sampled(flat, None, t, 0.25 * deflection)[1]
            segs.append(np.c_[A[:-1, :2], A[1:, :2]])
        E = np.vstack(segs + [_joins(segs)])
        turn = min(angle, 2 * math.acos(max(0.0, 1 - 0.5 * deflection / self.s.prof[:, 0].max()))) / abs(self.s.c)
        lo, hi, rows = E[:, [0, 2]].min(), E[:, [0, 2]].max(), max(1, self.s.nv - 1)
        for _ in range(6):
            us, first, L, R = _strips(E, np.linspace(lo, hi, 2 + int((hi - lo) / turn)))
            k = np.repeat(np.arange(len(us) - 1), np.diff(first))
            f, n = np.linspace(0, 1, rows + 1), len(L)
            U = np.stack([np.repeat(us[k + i][:, None], rows + 1, 1) for i in (0, 1)], axis=1)         # trapezoid, side, row
            W = np.stack([q[:, :1] * (1 - f) + q[:, 1:] * f for q in (L, R)], axis=1)
            uv = np.c_[U.ravel(), W.ravel()]
            a = (np.arange(n)[:, None] * 2 * (rows + 1) + np.arange(rows)).ravel()
            b = a + rows + 1
            T = np.vstack([np.c_[a, b, b + 1], np.c_[a, b + 1, a + 1]])
            P = self.s.at(*uv.T)
            area = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1)
            T = T[area > SPECK * area.max()]
            sag = max(np.linalg.norm(self.s.at(*uv[T[:, q]].mean(1).T) - P[T[:, q]].mean(1), axis=1).max() for q in ([0, 1], [1, 2], [2, 0], [0, 1, 2]))
            if sag <= deflection:
                # (the outline's own corners go onto the edges in space, which stand off the surface by up to their tolerance, as
                # OpenCascade's do: beside a gap, more points near a sharp edge were taken for ones facing another way)
                rim = np.nonzero((np.arange(len(P)) % (rows + 1) == 0) | (np.arange(len(P)) % (rows + 1) == rows))[0]
                d, on = self.rim(P[rim], np.full(len(rim), self.gap))
                k = d <= self.gap
                P[rim[k]] = on[k]
                return P, T[:, ::-1] if self.back else T, uv
            turn, rows = turn / 2, rows * 2
        return None

    def inside(self, u, v):
        k = np.searchsorted(self.us, u, side="right") - 1
        ok = (k >= 0) & (u <= self.us[-1])
        k = np.clip(k, 0, len(self.us) - 2)
        f, out = (u - self.us[k]) / (self.us[k + 1] - self.us[k]), np.zeros(len(u), bool)
        n = np.where(ok, self.first[k + 1] - self.first[k], 0)
        for j in range(int(n.max()) if len(n) else 0):
            i = np.nonzero(n > j)[0]
            t, g = self.first[k[i]] + j, f[i, None]
            q = self.L[t] * (1 - g) + self.R[t] * g
            out[i] |= (v[i] >= q[:, 0]) & (v[i] <= q[:, 1])
        return out

    def turned(self, u, v):
        """(u, v) with the whole turns added that put it on the face, and whether any does."""
        good, u, v, T = self.inside(u, v), u.copy(), v.copy(), 2 * math.pi
        lo, hi = (self.us[0], min(self.L.min(), self.R.min())), (self.us[-1], max(self.L.max(), self.R.max()))
        ks = [range(math.floor((lo[i] - 2 * math.pi) / T), math.ceil((hi[i] + math.pi) / T) + 1) if self.s.turns[i] else (0,) for i in (0, 1)]
        for a in ks[0]:
            for b in ks[1]:
                i = np.nonzero(~good)[0]
                if (a or b) and len(i):
                    i = i[self.inside(u[i] + a * T, v[i] + b * T)]
                    u[i], v[i], good[i] = u[i] + a * T, v[i] + b * T, True
        return u, v, good

    def rim(self, X, most):
        """Distance to the outline and the nearest point of it; past ``most`` it needn't be exact."""
        d, near = np.full(len(X), np.inf), X.copy()
        for tree, H, half in self.groups:
            top = np.minimum(d, most) + half
            top = np.where(np.isfinite(top), top * (1 + 1e-9), np.inf)
            go, k, was = np.arange(len(X)), min(3, len(H)), 0
            while len(go):
                gap, j = tree.query(X[go], k=np.arange(was + 1, k + 1), distance_upper_bound=float(top[go].max()))
                # (a piece's middle is no nearer than the last one's that was looked at, and all of the piece within `half` of it)
                a, c = np.nonzero(gap < np.minimum(np.minimum(d[go], most[go]) + half, np.inf)[:, None])
                i = go[a]
                e, S = self._on_piece(X[i], self.H[H[j[a, c]]])
                o = np.lexsort((e, i))
                i, e, S = i[o], e[o], S[o]
                b = np.r_[True, i[1:] != i[:-1]][:len(i)]
                i, e, S = i[b], e[b], S[b]
                b = e < d[i]
                d[i[b]], near[i[b]] = e[b], S[b]
                if k == len(H):
                    break
                go = go[gap[:, -1] < np.minimum(d[go], most[go]) + half]
                was, k = k, min(3 * k, len(H))
        return d, near

    @staticmethod
    def _on_piece(X, H):
        P, Q, A, B = (H[:, i] for i in range(4))
        c2, c3 = 3 * (Q - P) - 2 * A - B, 2 * (P - Q) + A + B
        w = X - P
        t = np.clip(_dot(w, Q - P) / np.maximum(_dot(Q - P, Q - P), 1e-300), 0, 1)[:, None]
        for _ in range(6):
            S, D = ((c3 * t + c2) * t + A) * t, (3 * c3 * t + 2 * c2) * t + A
            t = np.clip(t + (_dot(w - S, D) / np.maximum(_dot(D, D), 1e-300))[:, None], 0, 1)
        S = P + ((c3 * t + c2) * t + A) * t
        return np.linalg.norm(X - S, axis=1), S

    def distance(self, X, most=None):
        """(distance, nearest point) of points X to the face. ``most``: what each point has already; nothing farther is of use."""
        X = np.asarray(X, float)
        d, near = np.full(len(X), np.inf), X.copy()
        most = np.full(len(X), np.inf) if most is None else most
        for u, v in self.s.feet(X):
            S = self.s.at(u, v)
            e = np.linalg.norm(X - S, axis=1)
            i = np.nonzero(e < np.minimum(d, most))[0]
            i = i[self.turned(u[i], v[i])[2]]
            d[i], near[i] = e[i], S[i]
        # (the outline even where a foot lies on the face: an edge stands off its surface by up to its tolerance, and today's search
        # counts the edge's own points as the face's)
        r, S = self.rim(X, np.minimum(d, most))
        b = r < d
        d[b], near[b] = r[b], S[b]
        return d, near


_KEPT = [None, None]


def of(shape):
    """{number of the face in the shape: Face} of the faces that could be described, if a thread's face is among them, else {}
    (the caller then does as it always did). Kept for the last shape asked about."""
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    if not ON:
        return {}
    if _KEPT[0] is not shape:
        faces, ex = [], TopExp_Explorer(shape, TopAbs_FACE)
        while ex.More():
            faces.append(TopoDS.Face(ex.Current()))
            ex.Next()
        looks = {i: made(f) for i, f in enumerate(faces) if _swept(f)}
        if any(looks.values()):
            looks.update((i, made(f)) for i, f in enumerate(faces) if i not in looks)
        _KEPT[:] = shape, {i: f for i, f in sorted(looks.items()) if f is not None}
    return _KEPT[1]


def thread(face):
    """The Face of a thread's flank (or a band built as one), None for any other face, or with the switch off."""
    f = made(face) if ON and _swept(face) else None
    return f if f is not None and f.s.kind == "Screw" else None


def triangles_of(shape, deflection, angle):
    """{number of the face: Face.triangles} for the shape's thread faces. OpenCascade took 41 s over the two flanks of a 6-turn
    thread, 215,000 triangles each, and still stood 0.02 off them."""
    out = {i: f.triangles(deflection, angle) for i, f in of(shape).items() if f.s.kind == "Screw"}
    return {i: t for i, t in out.items() if t is not None}


def _swept(face):
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_BSplineSurface
    return BRepAdaptor_Surface(face).GetType() == GeomAbs_BSplineSurface


def made(face):
    try:
        return Face(face)
    except ValueError:
        return None
    except Exception as e:
        faults.caught(e)
        return None


def nearest(looks, X):
    """(distance, nearest point) of points X to the nearest of the faces that could be described (inf where none)."""
    X = np.asarray(X, float)
    d, near, use = np.full(len(X), np.inf), X.copy(), list(looks)
    if not len(X) or not use:
        return d, near
    gap = np.array([np.linalg.norm(np.maximum(0.0, np.maximum(f.lo - X, X - f.hi)), axis=1) for f in use])
    for k in np.argsort(gap.sum(1)):
        i = np.nonzero(gap[k] < d)[0]
        if len(i):
            e, S = use[k].distance(X[i], d[i])
            b = e < d[i]
            d[i[b]], near[i[b]] = e[b], S[b]
    return d, near
