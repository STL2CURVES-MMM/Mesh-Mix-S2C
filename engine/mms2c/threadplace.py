"""A thread built from its numbers alone: a rod with a thread on it, or the body that cuts an inside thread. placed.py builds with it.

A thread is simple in the right coordinates. Take the angle u run on without end (a turn is 2 pi), the height z along the axis and the
radius r. There every straight line of the profile, screwed along, is a flat strip; so is the crest, a square end, a chamfer's cone, and
a groove that fades by lifting out at an even rate. So every border between two of them is a STRAIGHT LINE in (u, z, r), known beforehand,
and nothing has to be intersected: no booleans, no sewing. Where the profile has an arc, a border is still u as a plain function of
the place on the arc. Each border is made once and shared by its two faces.

Surfaces: crest and root are true cylinders (cones with a taper), in pieces of less than a turn, because a face on a cylinder can't wind
round it; every other piece of the profile is ONE spline face over all turns; ends are planes and cones. The winding splines have degree 5 on
even knots, their poles in closed form: at 24 poles a turn they stand about 2e-8 of the radius off the true helix.

    solid, report = place(Thread(lead=1.25, profile=iso(8, 1.25), z0=0, z1=16, end1=("cone", 3.2, 1.0)))"""
from dataclasses import dataclass
from typing import Any
import math

import numpy as np

from OCP.BRep import BRep_Builder
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.collections import Array1_double, Array1_gp_Pnt, Array1_int, Array2_double, Array2_gp_Pnt, HArray1_double, HArray1_gp_Pnt, HArray1_gp_Pnt2d, Array1_gp_Pnt2d
from OCP.Geom import Geom_BSplineCurve, Geom_BSplineSurface, Geom_Circle, Geom_ConicalSurface, Geom_CylindricalSurface, Geom_Line, Geom_Plane
from OCP.Geom2d import Geom2d_BSplineCurve
from OCP.Geom2dAPI import Geom2dAPI_Interpolate
from OCP.GeomAPI import GeomAPI, GeomAPI_Interpolate
from OCP.gp import gp_Ax2, gp_Ax3, gp_Dir, gp_Pln, gp_Pnt, gp_Pnt2d, gp_Trsf, gp_Vec, gp_Vec2d
from OCP.TopAbs import TopAbs_FORWARD, TopAbs_REVERSED
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS_Edge, TopoDS_Face, TopoDS_Shell, TopoDS_Solid, TopoDS_Vertex, TopoDS_Wire

TAU = 2 * math.pi
A_TURN = 24             # poles a turn of a winding spline (a count); its error falls with the sixth power
ON_ARC = 33             # points through which a border across an arc of the profile is laid (a count), and as many again for every
AROUND = 0.2            # turns that it runs round the axis (a cubic's error falls with the fourth power)
SAME = 1e-9             # two numbers of a thread are one, as a share of the lead
LEVEL = 1e-5            # two nodes whose radii differ by less, as a share of the lead, stand on one cylinder: numbers read from a mesh carry noise
OCC = 1e-7              # OpenCascade's own smallest tolerance
WHOLE_ARC = math.radians(150)       # a rounding of less than this is one piece between square ends (one curve of degree 2 carries less than half a circle, and evenly only well below)
VOLUME = 1e-3           # the solid's volume may differ from the exact sum's by this share: both are integrals, the sum is on a grid


class CantPlace(ValueError):
    """The numbers don't make a thread this module can build; the text says why."""


@dataclass
class Thread:
    """A thread as numbers. Lengths in the file's units, heights along `axis` from `origin`, angles from `xdir`.
    profile: one start's nodes (height, radius) or (height, radius, bulge), heights rising over less than lead / starts; the last node joins
      the next start's first. bulge = tan(a quarter of the arc's angle) of the arc to the next node, positive bulging away from the axis.
      At the angle 0 the first start's nodes stand at these heights.
    taper: growth of the radius per height; the profile's radii hold at height 0.
    end0, end1: None, cut square at z0 or z1;
      ("cone", r, m), square inside the radius r, then a cone rising m into the part per unit of radius: m > 0 is an outside chamfer,
      m < 0, with r at or above the crest, a countersink (for the body that cuts an inside thread);
      ("out", turn, turns, "crest" or "root"): from that turn of the first start on, the groove lifts out to the crest's cylinder within
      so many turns (or the ridge sinks into the root's), and the plain cylinder goes on to z0 or z1. 0 turns: it stops there with a flat wall.
      The other starts end at the same height. Turns are counted as the profile's heights are: at `turn` the groove (ridge) that follows the
      profile's first flat crest (root) stands turn x lead above the heights given in the profile."""
    lead: float
    profile: Any
    z0: float
    z1: float
    starts: int = 1
    hand: int = 1
    taper: float = 0.0
    end0: Any = None
    end1: Any = None
    origin: Any = (0.0, 0.0, 0.0)
    axis: Any = (0.0, 0.0, 1.0)
    xdir: Any = None
    whole: bool = False         # an arc of the profile is one face where both ends are square (_arc), else cut in two where it is nearest to the axis or farthest from it


# --- profiles -------------------------------------------------------------------------------------------------------------------------

def flanks(pitch, crest, root, lower, upper, crest_flat, at=0.0):
    """One start's nodes: the crest's flat centred on height `at`, flank angles in degrees from the plane square to the axis."""
    d, c = crest - root, crest_flat / 2
    a, b = d * math.tan(math.radians(lower)), d * math.tan(math.radians(upper))
    if a + b + crest_flat >= pitch * (1 + SAME):
        raise CantPlace("the flanks meet above the root")
    out = [(at - c - a, root), (at - c, crest), (at + c, crest), (at + c + b, root)]
    if a + b + crest_flat > pitch * (1 - SAME):
        out.pop()                                                               # (a sharp root)
    return out if crest_flat > pitch * SAME else out[:1] + out[2:]


def iso(d, pitch, play=0.0):
    """The metric and the unified form: 60 degrees, crest flat an eighth, root flat a quarter; play > 0 moves the whole surface inward."""
    c = pitch / 8 - 2 * play * (1 / math.cos(math.radians(30)) - math.tan(math.radians(30)))
    return flanks(pitch, d / 2 - play, d / 2 - play - 0.625 * math.sqrt(0.75) * pitch, 30, 30, c)


def pipe(d, pitch):
    """The 55-degree pipe form, crests and roots rounded (ISO 228)."""
    depth, r = 0.640327 * pitch, 0.137329 * pitch
    a = math.radians(27.5)
    b = math.tan((math.pi / 2 - a) / 2)                    # the arc turns through 180 - 55 degrees
    half = r * math.cos(a)
    c, o = d / 2 - r * (1 - math.sin(a)), d / 2 - depth + r * (1 - math.sin(a))
    return [(-half, c, b), (half, c), (pitch / 2 - half, o, -b), (pitch / 2 + half, o)]


# --- the profile's pieces ---------------------------------------------------------------------------------------------------------------

class _Piece:
    """A straight line or an arc of up to a quarter circle, as a rational curve over 0..1: poles (height, radius), weights."""
    def __init__(self, poles, w):
        self.p, self.w = np.array(poles, float), np.array(w, float)
        self.straight = len(self.p) == 2
        self.flat = self.straight and self.p[0, 1] == self.p[1, 1]              # part of a cylinder (a cone with a taper)

    def at(self, v):
        v = np.asarray(v, float)
        b = np.stack([1 - v, v]) if self.straight else np.stack([(1 - v) ** 2, 2 * v * (1 - v), v ** 2])
        b = b * self.w.reshape((-1,) + (1,) * v.ndim)
        return np.tensordot(self.p[:, 0], b, 1) / b.sum(0), np.tensordot(self.p[:, 1], b, 1) / b.sum(0)


def _arc(p, q, bulge, whole=False):
    """The pieces of an arc, cut where its radius is largest or smallest: from there on a border across it runs one way. whole: not cut, where both ends of the thread are
    square: a border there goes by the height alone, which grows all along the arc, and a rounded root is the one face it was drawn as."""
    p, q = np.array(p, float), np.array(q, float)
    c = np.linalg.norm(q - p)
    n = np.array([-(q - p)[1], (q - p)[0]]) / c
    half = 2 * math.atan(bulge)
    rad = c / 2 / math.sin(abs(half))
    mid = (p + q) / 2 + n * (c / 2 * bulge - math.copysign(rad, bulge))
    a = math.atan2(*(p - mid)[::-1])
    turn = -2 * half
    top = math.copysign(math.pi / 2, bulge)
    cut = (top - a + math.pi) % TAU - math.pi
    t = [0.0, turn] if whole and abs(turn) < WHOLE_ARC or not 1e-6 < cut / turn < 1 - 1e-6 else [0.0, cut, turn]
    pts = [p] + [mid + rad * np.array([math.cos(a + x), math.sin(a + x)]) for x in t[1:-1]] + [q]
    out = []
    for i in range(len(t) - 1):
        h = (t[i + 1] - t[i]) / 2
        m = a + (t[i] + t[i + 1]) / 2
        out.append(_Piece([pts[i], mid + rad / math.cos(h) * np.array([math.cos(m), math.sin(m)]), pts[i + 1]], [1, math.cos(h), 1]))
    return out


def pieces(t):
    """The profile's pieces over one whole lead, every start's, heights rising."""
    pitch, eps = t.lead / t.starts, SAME * t.lead
    one = [tuple(map(float, n)) + (0.0,) * (3 - len(n)) for n in t.profile]
    for i, (z, r, b) in enumerate(one):
        one[i] = z, next(q for _, q, _ in one if abs(q - r) <= LEVEL * t.lead), b
    if not eps < one[-1][0] - one[0][0] <= pitch + eps:
        raise CantPlace("one start's profile doesn't fit in lead / starts")
    if one[-1][0] - one[0][0] > pitch - eps:                                     # (the last node is the next start's first: said twice)
        one.pop()
    k = 0
    while k < len(one) and len(one) > 2:                                         # a node in the middle of a straight line is none
        (z0, r0, b0), (z1, r1, b1), (z2, r2, _) = one[k - 1], one[k], one[(k + 1) % len(one)]
        z0, z2 = z0 - pitch * (k == 0), z2 + pitch * (k + 1 == len(one))
        if not b0 and not b1 and abs((z1 - z0) * (r2 - r0) - (r1 - r0) * (z2 - z0)) <= eps * math.hypot(z2 - z0, r2 - r0) and z0 < z1 < z2:
            del one[k]
        else:
            k += 1
    out = []
    for s in range(t.starts):
        ns = [(z + s * pitch, r, b) for z, r, b in one] + [(one[0][0] + (s + 1) * pitch, one[0][1], 0.0)]
        for (z, r, b), (z2, r2, _) in zip(ns, ns[1:]):
            if z2 < z - eps:
                raise CantPlace("the profile runs backward: an undercut thread can't be placed")
            if abs(z2 - z) <= eps and abs(r2 - r) <= eps:
                raise CantPlace("two nodes of the profile are one")
            out += _arc((z, r), (z2, r2), b, t.whole and t.end0 is None and t.end1 is None) if b else [_Piece([(z, r), (z2, r if abs(r2 - r) <= eps else r2)], [1, 1])]
    return out


# --- the exact shape, for checks --------------------------------------------------------------------------------------------------------

def radius(t, theta, z):
    """The exact radius of the thread at an angle and a height (arrays), its ends left out except where it runs out."""
    ps = pieces(t)
    line = [p.at(np.array([0.0, 1.0]) if p.straight else np.linspace(0, 1, 257)) for p in ps]
    zs, rs = np.concatenate([a for a, _ in line]), np.concatenate([b for _, b in line])
    u = t.hand * np.asarray(theta, float)
    raw = z - t.lead * u / TAU - zs[0]
    turn = np.floor(raw / t.lead)
    raw, u = raw - turn * t.lead, u + turn * TAU
    r = np.interp(raw + zs[0], zs, rs)
    for e, end in enumerate((t.end0, t.end1)):
        if end and end[0] == "out":
            base, far = (rs.max(), rs.min()) if end[3] == "crest" else (rs.min(), rs.max())
            start = _start_of(t, ps, base, raw + zs[0])
            u1 = TAU * end[1] - start * TAU / t.starts
            lift = np.clip((u - u1) * (1 if e else -1) / max(TAU * end[2], 1e-12), 0, 1) * (base - far)
            r = np.minimum(r + lift, base) if base > far else np.maximum(r + lift, base)
    return r + t.taper * z


def _start_of(t, ps, base, zeta):
    """Which start's groove (or ridge) a height of the profile belongs to, counted from the first flat on the base upward."""
    flat = [p.p[0, 0] for p in ps if p.flat and abs(p.p[0, 1] - base) <= SAME * t.lead]
    if len(flat) != t.starts:
        raise CantPlace("a thread runs out only into a flat crest or root, one for each start")
    return np.floor((np.asarray(zeta) - flat[0]) / (t.lead / t.starts) + SAME)


def exact_volume(t, across=1440, along=4000):
    """The volume the numbers state: half the square of the radius over angle and height, on a grid."""
    z = t.z0 + (np.arange(along) + 0.5) / along * (t.z1 - t.z0)
    th = (np.arange(across) + 0.5) / across * TAU
    total = 0.0
    for part in np.array_split(z, 16):
        r = radius(t, th[None, :], part[:, None])
        for e, end in enumerate((t.end0, t.end1)):
            if end and end[0] == "cone":
                into = (part - t.z0 if not e else t.z1 - part)[:, None]
                cone = end[1] + into / end[2]
                r = np.minimum(r, np.maximum(cone, 0)) if end[2] > 0 else np.maximum(r, cone)
        total += float((r ** 2).sum())
    return total / 2 * TAU / across * (t.z1 - t.z0) / along


# --- winding splines --------------------------------------------------------------------------------------------------------------------

def _poles(line, hand, j, step):
    """Poles of the degree-5 spline on knots `step` apart that follows r = a + b u, z = c + d u, for the poles centred on j x step. Even poles
    on a helix make a helix, only a little smaller by a known factor; the part growing with u follows from its derivative."""
    a, b, c, d = line
    u = j * step
    f = 120 / (66 + 52 * math.cos(step) + 2 * math.cos(2 * step))
    df = f * f * step * (52 * math.sin(step) + 4 * math.sin(2 * step)) / 120
    w = (a * f + b * (u * f - 1j * df)) * np.exp(1j * u)
    return np.c_[w.real, hand * w.imag, c + d * u]


def _span(lo, hi, step):
    j0, j1 = math.floor(lo / step + SAME), math.ceil(hi / step - SAME)
    return np.arange(j0 - 2, j1 + 3), np.arange(j0 - 5, j1 + 6) * step           # the poles' places, the knots


def _directions(f, a, b):
    """The derivatives of f at both ends of a..b, taken from inside: without them the spline through its points is loose in its end spans."""
    h = (b - a) * 1e-4
    x = lambda v: np.array([float(y) for y in f(v)])
    return (4 * x(a + h) - 3 * x(a) - x(a + 2 * h)) / (2 * h), (3 * x(b) - 4 * x(b - h) + x(b - 2 * h)) / (2 * h)


def _array(kind, values, *more):
    a = kind(1, len(values), *more)
    for i, v in enumerate(values):
        a.SetValue(i + 1, v)
    return a


def _winding(line, hand, lo, hi, step):
    j, k = _span(lo, hi, step)
    g = Geom_BSplineCurve(_array(Array1_gp_Pnt, [gp_Pnt(*p) for p in _poles(line, hand, j, step).tolist()]), _array(Array1_double, k.tolist()),
                          _array(Array1_int, [1] * len(k)), 5)
    g.Segment(lo, hi)
    return g


def _screwed(lines, w, hand, lo, hi, step):
    """The face a piece of the profile sweeps: each of its poles winds, the weights stay."""
    j, k = _span(lo, hi, step)
    po, we = Array2_gp_Pnt(1, len(j), 1, len(lines)), Array2_double(1, len(j), 1, len(lines))
    for c, line in enumerate(lines):
        for i, p in enumerate(_poles(line, hand, j, step).tolist()):
            po.SetValue(i + 1, c + 1, gp_Pnt(*p))
            we.SetValue(i + 1, c + 1, float(w[c]))
    n = len(lines)
    s = Geom_BSplineSurface(po, we, _array(Array1_double, k.tolist()), _array(Array1_double, [0.0, 1.0]), _array(Array1_int, [1] * len(k)),
                            _array(Array1_int, [n, n]), 5, n - 1)
    s.Segment(lo, hi, 0.0, 1.0)
    return s


# --- borders and faces ----------------------------------------------------------------------------------------------------------------------

class _Edge:
    """A border: its curve over a..b, its two corners, and (u, z, r) along it; `even` where those three run evenly with the parameter."""
    def __init__(self, curve, a, b, start, end, uzr, even=True):
        self.curve, self.a, self.b, self.start, self.end, self.uzr, self.even = curve, a, b, start, end, uzr, even
        self.shape, self.off = TopoDS_Edge(), 0.0


def _back(loop):
    """The same way, walked the other way."""
    return [(e, -s, f) for e, s, f in loop[::-1]]


class _Build:
    def __init__(self, t):
        self.t, self.h = t, 1 if t.hand > 0 else -1
        self.ps, self.k, self.per = pieces(t), t.taper, t.lead / TAU
        self.n, self.step = len(self.ps), TAU / A_TURN
        self.b, self.named, self.corners, self.same, self.faces, self.edges = BRep_Builder(), {}, {}, {}, [], []
        self.ends = [(t.z0, t.end0), (t.z1, t.end1)]
        self.eps = SAME * t.lead
        r = [p.p[[0, -1], 1] for p in self.ps]
        self.low, self.high = float(np.min(r)), float(np.max(r))

    # places
    def xyz(self, u, z, r):
        return gp_Pnt(float(r * math.cos(u)), float(self.h * r * math.sin(u)), float(z))

    def node(self, i, u):
        """The corner on node i at the angle u: (its name, (u, z, r)). The node a lead higher is the same border a turn earlier."""
        turn = i // self.n
        z, r = self.ps[i % self.n].p[0]
        z = z + turn * self.t.lead + self.per * u
        return ("node", i % self.n, self.known(i % self.n, u + TAU * turn)), (u, z, r + self.k * z)

    def known(self, i, u):
        """The angle by which a corner on node i goes: the first one named within rounding of u."""
        mine = self.named.setdefault(i, [])
        near = [x for x in mine if abs(x - u) < SAME]
        if not near:
            mine.append(u)
        return near[0] if near else u

    def line_of(self, z, r, lift=0.0, u1=0.0):
        """(a, b, c, d) of the winding line r = a + b u, z = c + d u through a pole of the profile; lift: the radius gained per angle from u1 on"""
        return (r + self.k * z - lift * u1, self.k * self.per + lift, z, self.per)

    # edges
    def edge(self, *a, **k):
        e = _Edge(*a, **k)
        self.b.MakeEdge(e.shape, e.curve, OCC)
        self.b.Range(e.shape, e.a, e.b)
        for name, way in ((e.start, TopAbs_FORWARD), (e.end, TopAbs_REVERSED)):
            name = self.same.get(name, name)
            if name not in self.corners:
                self.corners[name] = v = TopoDS_Vertex()
                self.b.MakeVertex(v, e.curve.Value(e.a if way == TopAbs_FORWARD else e.b), OCC)
            self.b.Add(e.shape, self.corners[name].Oriented(way))
        self.edges.append(e)
        return e

    def between(self, p, q, line=None):
        """The border between two corners (name, (u, z, r)), straight in (u, z, r): a line, an arc of a circle, or a winding spline."""
        (p, A), (q, B) = p, q
        A, B = np.array(A), np.array(B)
        if abs(A[0] - B[0]) * self.high <= self.eps:
            a, b = self.xyz(*A), self.xyz(*B)
            n = a.Distance(b)
            g = Geom_Line(a, gp_Dir(gp_Vec(a, b)))
            return self.edge(g, 0.0, n, p, q, lambda s: tuple(A[j] + (B - A)[j] * np.asarray(s) / n for j in range(3))), 1
        if A[0] > B[0]:
            return self.between((q, B), (p, A), line)[0], -1
        if abs(A[1] - B[1]) + abs(A[2] - B[2]) <= self.eps:
            u, z, r = A
            g = Geom_Circle(gp_Ax2(gp_Pnt(0, 0, z), gp_Dir(0, 0, self.h), gp_Dir(math.cos(u), self.h * math.sin(u), 0)), r)
            return self.edge(g, 0.0, B[0] - u, p, q, lambda s: (u + np.asarray(s), np.full(np.shape(s), z), np.full(np.shape(s), r))), 1
        s = (B - A)[1:] / (B[0] - A[0])
        line = line or (A[2] - s[1] * A[0], s[1], A[1] - s[0] * A[0], s[0])
        g = _winding(line, self.h, A[0], B[0], self.step)
        return self.edge(g, A[0], B[0], p, q, lambda x: (np.asarray(x), line[2] + line[3] * np.asarray(x), line[0] + line[1] * np.asarray(x))), 1

    def across(self, i, va, vb, place, p, q):
        """The border across piece i of the profile from va to vb, where place(v) gives (u, z, r). Returns [edge, sense, v along the edge]."""
        if self.ps[i].straight:
            e, s = self.between(p, q)
            lo, hi = (va, vb) if s > 0 else (vb, va)
            return [e, s, lambda x, e=e: lo + (hi - lo) * (np.asarray(x) - e.a) / (e.b - e.a)]
        v = np.linspace(va, vb, self.many(place(va)[0], place(vb)[0]))
        g = GeomAPI_Interpolate(_array(HArray1_gp_Pnt, [self.xyz(*x) for x in zip(*place(v))]), _array(HArray1_double, v.tolist()), False, 1e-12)
        g.Load(*(gp_Vec(*d.tolist()) for d in _directions(lambda x: self.xyz(*place(x)).Coord(), va, vb)), False)
        g.Perform()
        return [self.edge(g.Curve(), va, vb, p[0], q[0], place, even=False), 1, lambda x: np.asarray(x)]

    def many(self, ua, ub):
        return ON_ARC * (1 + math.ceil(abs(float(ub) - float(ua)) / TAU / AROUND))

    # the ends: where a piece meets them
    def cap(self, e, i, v):
        """(u, z, r) where piece i meets the end e, and whether that is on its cone. On the cone where that stands further in than the square end."""
        ze, end = self.ends[e]
        zeta, rho = self.ps[i % self.n].at(v)
        z, cone = np.full(np.shape(rho), float(ze)), np.zeros(np.shape(rho), bool)
        if end and end[0] == "cone":
            s, m = (1 if e == 0 else -1), end[2]
            cone = m * (rho + self.k * ze - end[1]) > 0
            z = np.where(cone, (ze + s * m * (rho - end[1])) / (1 - s * m * self.k), z)
        return ((z - zeta) / self.per, z, rho + self.k * z), cone

    def capped(self, e, i):
        """The end border of piece i as its parts [edge, sense, v along it, on the cone], v rising."""
        v = np.linspace(0, 1, 65)
        c = self.cap(e, i, v)[1]
        cuts = [0.0]
        for a in np.nonzero(c[:-1] != c[1:])[0]:
            lo, hi = v[a], v[a + 1]
            for _ in range(60):
                m = (lo + hi) / 2
                lo, hi = (m, hi) if self.cap(e, i, m)[1] == c[a] else (lo, m)
            m, where = (lo + hi) / 2, self.ps[i].at(np.array([0.0, (lo + hi) / 2, 1.0]))
            if min(math.hypot(*(x[1] - x[k] for x in where)) for k in (0, 2)) > 1e3 * self.eps:    # (nearer than a millionth of the lead it is the corner)
                cuts.append(m)
        cuts.append(1.0)
        at = [tuple(float(y) for y in self.cap(e, i, x)[0]) for x in cuts]
        names = [self.node(i, at[0][0])] + [(("cut", e, i, x), a) for x, a in zip(cuts[1:-1], at[1:-1])] + [self.node(i + 1, at[-1][0])]
        return [self.across(i, a, b, lambda x: self.cap(e, i, x)[0], p, q) + [bool(self.cap(e, i, (a + b) / 2)[1])]
                for a, b, p, q in zip(cuts, cuts[1:], names, names[1:])]

    # borders along a node
    def borders(self):
        """Every node's border, cut at all the corners that were named on it."""
        self.along = {}
        for i in range(self.n):
            us, line = sorted(self.named[i]), self.line_of(*self.ps[i].p[0])
            for a, b in zip(us, us[1:]):
                self.along[i, a] = self.between(self.node(i, a), self.node(i, b), line)[0], b

    def chain(self, i, ua, ub, v=None):
        """The borders along node i from ua to ub (either way), as loop items on a piece where the node has the place v."""
        if ua > ub:
            return _back(self.chain(i, ub, ua, v))
        turn, out = TAU * (i // self.n), []
        at, end = self.known(i % self.n, ua + turn), self.known(i % self.n, ub + turn)
        while at < end:
            e, at = self.along[i % self.n, at]
            out.append((e, 1, lambda x, e=e: (np.asarray(x) - turn, np.full(np.shape(x), v if v is not None else e.uzr(x)[1]))))
        return out

    # faces
    def face(self, surface, loop, out, plane=None):
        """A face from its loop of (edge, sense, (x, y) of the surface along the edge); out: the outward direction (radial, axial, round the axis)."""
        way = []
        for e, s, f in loop:
            x = np.linspace(e.a, e.b, 9)[::s]
            way.append(np.stack(np.broadcast_arrays(*f(x)), 1))
        p = np.concatenate(way)
        area = float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1)))
        if area < 0:
            loop = [(e, -s, f) for e, s, f in loop[::-1]]
        f, w = TopoDS_Face(), TopoDS_Wire()
        self.b.MakeFace(f, surface, OCC)
        self.b.MakeWire(w)
        mine = {}
        for e, s, on in loop:
            mine.setdefault(id(e), (e, {}))[1][s] = self.flat(e, on, plane)
        for e, two in mine.values():
            c = [two[s] for s in (1, -1) if s in two]
            self.b.UpdateEdge(e.shape, *c, surface, TopLoc_Location(), OCC)
            self.b.Range(e.shape, surface, TopLoc_Location(), e.a, e.b)
            for x in np.linspace(e.a, e.b, 41 if e.even else 97):                                  # how far the border stands from this face: its stated tolerance
                q = c[0].Value(float(x))
                e.off = max(e.off, e.curve.Value(float(x)).Distance(surface.Value(q.X(), q.Y())))
        for e, s, _ in loop:
            self.b.Add(w, e.shape.Oriented(TopAbs_FORWARD if s > 0 else TopAbs_REVERSED))
        w.Closed(True)
        self.b.Add(f, w)
        e, s, on = loop[0]
        x = (e.a + e.b) / 2
        u, z, r = (float(y) for y in e.uzr(x))
        pt, du, dv = gp_Pnt(), gp_Vec(), gp_Vec()
        q = mine[id(e)][1][s].Value(x)
        surface.D1(q.X(), q.Y(), pt, du, dv)
        n = du.Crossed(dv)
        ok = (n.X() * math.cos(u) + n.Y() * self.h * math.sin(u)) * out[0] + n.Z() * out[1] + (n.Y() * math.cos(u) - n.X() * self.h * math.sin(u)) * sum(out[2:]) > 0
        self.faces.append(f if ok else f.Reversed())

    def flat(self, e, on, plane):
        """The border as a curve of the face's own two coordinates, with the same parameter."""
        if plane is not None:
            return GeomAPI.To2d_s(e.curve, plane)
        if e.even:
            x, y = on(np.array([e.a, e.b]))
            return Geom2d_BSplineCurve(_array(Array1_gp_Pnt2d, [gp_Pnt2d(float(a), float(b)) for a, b in zip(x, y)]), _array(Array1_double, [e.a, e.b]),
                                       _array(Array1_int, [2, 2]), 1)
        v = np.linspace(e.a, e.b, self.many(e.uzr(e.a)[0], e.uzr(e.b)[0]))
        g = Geom2dAPI_Interpolate(_array(HArray1_gp_Pnt2d, [gp_Pnt2d(float(a), float(b)) for a, b in zip(*on(v))]), _array(HArray1_double, v.tolist()), False, 1e-14)
        g.Load(*(gp_Vec2d(*d.tolist()) for d in _directions(on, e.a, e.b)), False)
        g.Perform()
        return g.Curve()

    def round_face(self, rho, loop):
        """A face on the crest's or root's cylinder (cone); loop: items whose third entry gives (u, anything)."""
        us = np.concatenate([np.atleast_1d(f(np.array([e.a, e.b]))[0]) for e, _, f in loop]) * self.h
        shift = -TAU * math.floor(us.min() / TAU + 1e-9)
        a = math.atan(self.k)
        ax = gp_Ax3()
        s = Geom_ConicalSurface(ax, a, rho) if self.k else Geom_CylindricalSurface(ax, rho)
        self.face(s, [(e, w, lambda x, e=e, f=f: (self.h * f(x)[0] + shift, e.uzr(x)[1] / math.cos(a))) for e, w, f in loop], (1.0, -self.k))

    # running out
    def fade(self, e):
        """The end e where the groove lifts out to the crest (or the ridge sinks into the root). Each piece of the lifted profile ends where its
        radius reaches the plain cylinder's: u again a plain function of the place on the piece. From a fade's last corner a straight cut goes
        on to the part's end, and one back to the next fade, so that every face on the cylinder stays under a turn."""
        t, n, sg, share = self.t, self.n, (1 if e else -1), TAU / self.t.starts
        ze, (_, turn, turns, base) = self.ends[e]
        rb, rf, run = *((self.high, self.low) if base == "crest" else (self.low, self.high)), TAU * turns
        on = [i for i, p in enumerate(self.ps) if p.flat and abs(p.p[0, 1] - rb) <= self.eps]
        if len(on) != t.starts:
            raise CantPlace("a thread runs out only into a flat crest or root, and this profile has none there")
        if not 0 <= run <= 0.95 * share:
            raise CantPlace("a thread has to run out within %.2f of a turn" % (0.95 / t.starts))
        lift, begin, fades = sg * (rb - rf) / run if run else math.inf, [TAU * turn - j * share for j in range(t.starts)] + [TAU * turn + share], []
        moved = lambda items, by: [(g, w, lambda x, f=f: (f(x)[0] + by, 0)) for g, w, f in items]
        for j, (a, b) in enumerate(zip(on, on[1:] + [on[0] + n])):
            parts, wall = [], []
            for i in range(a + 1, b):
                p, li, by = self.ps[i % n], i % n, -TAU * (i // n)              # (counted within one lead the piece stands `by` earlier)
                at = begin[j] - by

                def held(v, p=p, at=at):
                    zeta, rho = p.at(v)
                    z = zeta + self.per * at
                    return np.full(np.shape(rho), at), z, rho + self.k * z

                def gone(v, p=p, at=at):
                    zeta, rho = p.at(v)
                    u = at + (rb - rho) / lift
                    z = zeta + self.per * u
                    return u, z, rb + self.k * z

                c0, c1 = ((self.node(li + v, at)[0] if abs(p.at(v)[1] - rb) <= self.eps else ("out", e, (i + v) % n), tuple(map(float, gone(v)))) for v in (0, 1))
                self.stop[e][li] = [self.across(li, 0.0, 1.0, held, self.node(li, at), self.node(li + 1, at)) + [False]]
                if not run:
                    wall.append(self.stop[e][li][0][:2])
                    continue
                g = self.across(li, 0.0, 1.0, gone, c0, c1)
                self.lifted.append((e, li, at, run * sg, lift, g, c0, c1))
                parts.append((moved([(g[0], g[1], lambda x, g=g[0]: g.uzr(x))], by)[0], abs(p.at(0)[1] - rf) <= self.eps, abs(p.at(1)[1] - rf) <= self.eps, c0, c1, by))
            u = begin[j] + run * sg
            if not run:
                low, high = self.node(a + 1, u), self.node(b, u)
                foot = self.between(low, high)
                fades.append(dict(to=[], far=[(*foot, lambda x, g=foot[0]: g.uzr(x))], back=[], low=low, high=high))
                self.walls.append((wall + [(foot[0], -foot[1])], u, sg * (-1 if base == "crest" else 1)))
                fades[-1]["side"] = self.aside(e, j, high if e else low, ze, rb)
                continue
            first, last = min(k for k, x in enumerate(parts) if x[2]) + 1, max(k for k, x in enumerate(parts) if x[1])
            low, high = ((c[0], (c[1][0] + by,) + c[1][1:]) for c, by in (parts[first - 1][4:6], parts[last][3:6:2]))
            of = [x[0] for x in parts]
            fades.append(dict(to=of[:first], far=of[first:last], back=of[last:], low=low, high=high, side=self.aside(e, j, high if e else low, ze, rb)))
        for j, i in enumerate(on):
            # the crest between two grooves ends at the one that fades first; beyond, up to the plain end, lies one face for every start
            ends, other = (j, j - 1) if e else (j - 1, j)
            by, by2 = (TAU if x < 0 else 0.0 for x in (ends, other))
            lim, oth = ({k: moved(v, y) if type(v) is list else (v[0], (v[1][0] + y,) + v[1][1:]) for k, v in fades[x].items()} for x, y in ((ends, by), (other, by2)))
            u0, u1 = begin[ends], begin[other]
            cut_at = u0 + run * sg
            c, w = self.between(self.node(i if e else i + 1, cut_at), lim["low" if e else "high"])
            cut = [(c, w, lambda x, g=c: g.uzr(x))]
            self.path[e, i] = (cut + _back(lim["to"]), cut_at, u0) if e else (_back(lim["back"]) + _back(cut), u0, cut_at)
            r, last = rb + self.k * ze, ("plain", e, other % t.starts)
            if t.starts == 1:
                self.same["again", e], last = last, ("again", e)
            arc = self.between((("plain", e, ends % t.starts), (cut_at, ze, r)), (last, (u1 + run * sg, ze, r)))
            self.stop[e][i] = [[*arc, None, False]]
            self.beyond.append((rb, i if e else i + 1, cut_at, u1, (_back(oth["back"]) if e else oth["to"]) + oth["side"] + _back([(*arc, lambda x, g=arc[0]: g.uzr(x))])
                                + _back(lim["side"]) + (_back(lim["far"]) if e else lim["far"]) + _back(cut)))

    def aside(self, e, j, corner, ze, rb):
        """The cut along the plain cylinder from a fade's last corner to the part's end."""
        g, w = self.between(corner, (("plain", e, j), (corner[1][0], ze, rb + self.k * ze)))
        return [(g, w, lambda x: g.uzr(x))]

    def cuts(self, i, lo, hi):
        """Angles at which a crest or root is cut along the axis into pieces of less than a turn; lo, hi: (least, greatest) angle of its two ends."""
        all_ = hi[1] - lo[0]
        n = math.ceil(all_ / TAU * (1 + 1e-9))
        room = 0.02 * TAU
        if lo[1] + room >= hi[0] - room:
            if n > 1:
                raise CantPlace("too short: the two ends meet in one turn of the crest or root")
            return []
        return [min(max(lo[0] + all_ * j / n, lo[1] + room), hi[0] - room) for j in range(1, n)]

    # everything
    def run(self):
        t, n = self.t, self.n
        self.stop, self.path, self.lifted, self.beyond, self.walls, self.fading = [[None] * n, [None] * n], {}, [], [], [], {}
        rows = {}
        for e in (0, 1):
            if self.fades(e):
                self.fade(e)
            else:
                self.stop[e] = [self.capped(e, i) for i in range(n)]
            for i in range(n):
                rows[e, i] = self.path.get((e, i)) or self.row(self.stop[e][i])
        far = {k: [float(u) for g, _, f in r[0] for u in f(np.array([g.a, g.b]))[0]] for k, r in rows.items()}
        cut = {}
        for i, p in enumerate(self.ps):
            if p.flat:
                cut[i] = self.cuts(i, *((min(far[e, i]), max(far[e, i])) for e in (0, 1)))
                for u in cut[i]:
                    self.node(i, u), self.node(i + 1, u)
            elif max(far[0, i]) >= min(far[1, i]):
                raise CantPlace("too short: a flank's two ends cross")
        self.borders()
        for i, p in enumerate(self.ps):
            first, last = rows[0, i], rows[1, i]
            if p.flat:
                every = [first] + [([(*self.between(self.node(i, c), self.node(i + 1, c)), lambda x, c=c: (np.full(np.shape(x), c), 0))], c, c) for c in cut[i]] + [last]
                for (a, a0, a1), (b, b0, b1) in zip(every, every[1:]):
                    self.round_face(p.p[0, 1], self.chain(i, a0, b0) + b + self.chain(i + 1, b1, a1) + _back(a))
            else:
                s = _screwed([self.line_of(*q) for q in p.p], p.w, self.h, min(far[0, i]), max(far[1, i]), self.step)
                self.face(s, self.chain(i, first[1], last[1], 0.0) + last[0] + self.chain(i + 1, last[2], first[2], 1.0) + _back(first[0]), self.outward(p))
        for e, i, at, run, lift, g, c0, c1 in self.lifted:
            p, loop = self.ps[i], []
            s = _screwed([self.line_of(*q, lift, at) for q in p.p], p.w, self.h, min(at, at + run), max(at, at + run), self.step)
            for v, c in ((0, c0), (1, c1)):
                if abs(c[1][0] - at) * self.high > self.eps:
                    if c[0] not in self.fading:
                        self.fading[c[0]] = self.between(self.node(i + v, at), c)
                    b, w = self.fading[c[0]]
                    turned = c[1][0] - float(b.uzr(b.b if w > 0 else b.a)[0])   # (made by the neighbour piece, maybe a turn away)
                    loop.append([(b, w, lambda x, b=b, v=v, turned=turned: (b.uzr(x)[0] + turned, np.full(np.shape(x), float(v))))])
                else:
                    loop.append([])
            self.face(s, _back(rows[e, i][0]) + loop[0] + [(g[0], g[1], lambda x, g=g: (g[0].uzr(x)[0], g[2](x)))] + _back(loop[1]), self.outward(p))
        for rho, i, ua, ub, way in self.beyond:
            self.round_face(rho, self.chain(i, ua, ub) + way)
        for loop, u, way in self.walls:                                          # (a plane through the axis)
            x, y = math.cos(u), self.h * math.sin(u)
            plane = Geom_Plane(gp_Pln(gp_Ax3(gp_Pnt(0, 0, 0), gp_Dir(-y, x, 0), gp_Dir(x, y, 0))))
            self.face(plane, [(g, w, lambda s, g=g: (g.uzr(s)[2], -g.uzr(s)[1])) for g, w in loop], (0.0, 0.0, way * self.h), plane.Pln())
        for e in (0, 1):
            self.close(e, [x for i in range(n) if not self.fades(e) or (e, i) in self.path for x in self.stop[e][i]])
        return self.solid()

    def fades(self, e):
        return self.ends[e][1] and self.ends[e][1][0] == "out"

    def row(self, stop):
        """A piece's end border as a loop item with (angle, place on the piece), and the angles where it starts and ends."""
        items = [(e, s, lambda x, e=e, f=f: (e.uzr(x)[0], f(x))) for e, s, f, _ in stop]
        (a, s, _), (b, w, _) = items[0], items[-1]
        return items, float(a.uzr(a.a if s > 0 else a.b)[0]), float(b.uzr(b.b if w > 0 else b.a)[0])

    def outward(self, p):
        d = p.p[1] - p.p[0]
        return (d[0], -(d[1] + self.k * d[0]))

    def close(self, e, outline):
        """The end's plane and cone, from the outline that the thread leaves on them (once round, the angle falling)."""
        ze, end = self.ends[e]
        plane = Geom_Plane(gp_Pln(gp_Pnt(0, 0, ze), gp_Dir(0, 0, 1)))
        away = -1.0 if e == 0 else 1.0
        item = lambda x: (x[0], x[1], lambda s, g=x[0]: self.planar(g, s))
        on = [x[3] for x in outline]

        def corner(x, last, by=0.0):
            """The first or last corner of a part of the outline"""
            first = (x[1] > 0) != bool(last)
            u, z, rad = x[0].uzr(x[0].a if first else x[0].b)
            return x[0].start if first else x[0].end, (float(u) + by, float(z), float(rad))
        if any(on):
            r, m = end[1], end[2]
            a = -away * math.atan(1 / m)
            cone = Geom_ConicalSurface(gp_Ax3(gp_Pnt(0, 0, ze), gp_Dir(0, 0, 1)), a, r)
            turns = TAU * math.floor(float(outline[0][0].uzr(outline[0][0].a)[0]) / TAU)
            tilted = lambda x, by=0.0: (x[0], x[1], lambda s, g=x[0]: (self.h * (g.uzr(s)[0] + by - turns), (g.uzr(s)[1] - ze) / math.cos(a)))
            out = (1.0, away / m)
        if all(on):                                                             # the cone reaches below the thread: a whole circle and a seam
            k = min(range(len(on)), key=lambda j: abs(corner(outline[j], 0)[1][1] - ze))      # (from the corner nearest the rim the seam crosses nothing)
            outline = [x + [0.0] for x in outline[k:]] + [x + [-TAU] for x in outline[:k]]
            p = corner(outline[0], 0)
            name, name2 = (("rim", e), (p[1][0], ze, r)), (("rim again", e), (p[1][0] + TAU, ze, r))
            self.same[name2[0]] = name[0]
            circle, _ = self.between(name, name2)
            seam, s = self.between(p, name)
            self.face(cone, [tilted(x, x[4]) for x in outline] + [tilted((seam, s), -TAU), tilted((circle, 1), -TAU), tilted((seam, -s))], out)
            return self.face(plane, [item((circle, 1))], (0.0, away), plane.Pln())
        if any(on):                                                             # the cone cuts only what stands above r: a face for every ridge
            k = next(j for j in range(len(on)) if on[j] and not on[j - 1])
            outline, flat, run = [x + [0.0] for x in outline[k:]] + [x + [-TAU] for x in outline[:k]], [], []
            for x, after in zip(outline, outline[1:] + outline[:1]):
                if not x[3]:
                    flat.append(x)
                    continue
                run.append(x)
                if not after[3] or x is outline[-1]:
                    arc, s = self.between(corner(run[0], 0, run[0][4]), corner(x, 1, x[4]))
                    self.face(cone, [tilted(y, y[4]) for y in run] + [tilted((arc, -s))], out)
                    flat.append((arc, s))
                    run = []
            outline = flat
        self.face(plane, [item(x) for x in outline], (0.0, away), plane.Pln())

    def planar(self, e, s):
        u, _, r = e.uzr(s)
        return r * np.cos(u), self.h * r * np.sin(u)

    def solid(self):
        b = self.b
        for e in self.edges:                                                    # each border states how far it stands from its faces, no more
            b.UpdateEdge(e.shape, max(OCC, 2 * e.off))
            for name in (e.start, e.end):
                b.UpdateVertex(self.corners[self.same.get(name, name)], max(OCC, 4 * e.off))
        shell, solid = TopoDS_Shell(), TopoDS_Solid()
        b.MakeShell(shell)
        for f in self.faces:
            b.Add(shell, f)
        shell.Closed(True)
        b.MakeSolid(solid)
        b.Add(solid, shell)
        return solid


# --- the calls ----------------------------------------------------------------------------------------------------------------------------

def _to_part(t, shape):
    """From the thread's own axes to the part's."""
    d = np.array(t.axis, float)
    x = np.array(t.xdir, float) if t.xdir is not None else np.cross(d, np.eye(3)[np.argmin(np.abs(d))])
    move = gp_Trsf()
    move.SetTransformation(gp_Ax3(gp_Pnt(*map(float, t.origin)), gp_Dir(*d.tolist()), gp_Dir(*x.tolist())), gp_Ax3())
    return BRepBuilderAPI_Transform(shape, move, True).Shape()


def place(t, check=True):
    """(solid, report) of a Thread. The report holds faces, edges, off (the farthest a border stands from its own face), volume, exact (the
    volume the numbers state) and valid. Raises CantPlace where the numbers make no thread, or the solid isn't the one they state."""
    from mmm import stepio
    b = _Build(t)
    solid = _to_part(t, b.run())
    said = dict(faces=len(b.faces), edges=len(b.edges), off=max(e.off for e in b.edges))
    if check:
        said.update(valid=bool(BRepCheck_Analyzer(solid).IsValid()), volume=stepio.volume(solid), exact=exact_volume(t))
        if not said["valid"] or abs(said["volume"] / said["exact"] - 1) > VOLUME:
            raise CantPlace("the solid isn't the one the numbers state: %s" % said)
    return solid, said
