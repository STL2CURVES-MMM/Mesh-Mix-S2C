"""What kind of surface each face of a solid is, for the app's "color by surface type" view.

The kind is read from the saved shape alone, so it works on any STEP file:

- the surface's own type gives plane, cylinder, cone, sphere, torus and freeform (a B-spline);
- an **extruded** face is a freeform face that one straight move slides along itself: one direction lies in it at every
  point (a wall under a drawn outline, the side of a letter). The engine saves such a wall straight to the last digit, so
  only an exact one counts;
- a **turned** face is a freeform face that a plain turn about one axis slides along itself, found as a thread's screw is
  (below): a profile turned round an axis, saved as one face;
- a **fillet** is a round face (cylinder, torus or sphere) that runs smoothly into at least two of its
  neighbours and turns through less than FILLET_SPAN: a hole's wall meets its neighbours at a sharp
  edge, and the round end of a slot turns through a half circle;
- a **thread** is a freeform face that a single screw motion slides along itself, found by slippage
  analysis of points and normals on the face (Gelfand and Guibas, "Shape segmentation using local
  slippage analysis", 2004): a motion (c, w) slides the face when n . (c + w x p) = 0 at every point,
  and it is a screw when it turns and advances at once. A small patch can fit some screw by chance, so a
  face counts only if it winds well round its axis or shares its screw with other faces (screws()). A
  thread's crest or root is a strip of a cylinder, which any screw about its axis slides, so it is called
  thread only next to a thread face; so is a wall extruded along the thread's own axis there (a root saved so).

What a sweep along a bent path or a blend was made as, its surface doesn't tell: these stay freeform.

These are readings of the geometry, not what the engine meant when it built the face.
"""
# New 2026-12-02 for Mesh Mix-S2C (the "color by surface type" view).
# Modified 2026-12-29: turned and extruded faces have kinds of their own (slippage's "turn" and "straight").
import numpy as np

from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import (GeomAbs_BezierSurface, GeomAbs_BSplineSurface, GeomAbs_Cone, GeomAbs_Cylinder, GeomAbs_Plane,
                         GeomAbs_Sphere, GeomAbs_Torus)

from . import faults

# The codes saved in a preview file: the app's own table (desktop viewport.KINDS) has the same kinds in the same order, and
# shows a code it doesn't know as its last one, "other".
KINDS = ("plane", "cylinder", "cone", "sphere", "torus", "fillet", "thread", "turned", "extruded", "freeform", "other")
PLANE, CYLINDER, CONE, SPHERE, TORUS, FILLET, THREAD, TURNED, EXTRUDED, FREEFORM, OTHER = range(len(KINDS))

SMOOTH_DEG = 20.0     # degrees: two faces whose normals differ by less along an edge join smoothly (as the edge lines)
FILLET_SPAN = 150.0   # degrees: a round face turning through less than this, between smooth joins, is a fillet
SLIP_RMS = 0.006      # the rms of n . (motion) below which a motion slides a face along itself (unit motion, unit
#                       size): thread faces measured 0.0000 to 0.0001, a thread built of freeform patches 0.002 to 0.005
SLIP_LONE = 0.002     # and below which a face may count as a screw on its own (chance fits on small patches: 0.0008 up)
SLIP_SECOND = 4.0     # the next motion must miss by this many times more, or the face slides more than one way
LEAD_MIN = 0.004      # advance per radian over the face's radius below which a screw is a plain turn (M3x0.35: 0.037)
TURN_SHALLOW = 1e-5   # and below which a shallow face, which other motions slide nearly as well, is taken as turned: the
#                       engine's own turned faces measured 1e-7 to 2e-6 there, a chance fit on a wide wall 1e-4
STRAIGHT_RMS = 1e-6   # the rms of n . c below which the direction c lies in the face: walls the engine extrudes measured
#                       1e-8 and less (189 on 30 parts), and no other freeform face under 1e-3
SLIP_POINTS = 400     # points a face's slippage is measured on
SCREW_WINDS = 90.0    # degrees round its axis a lone screw face must wind to count (whole thread turns: about 353)
SCREW_FAMILY = 2      # or this many other faces on the same screw motion (a helical gear's teeth, a cut-up thread)
SAME_AXIS_COS = 0.9998   # two screws' axes within about 1 degree
SAME_AXIS_OFF = 0.05     # and no farther apart than this share of the larger radius
SAME_LEAD = 0.05         # and their advance per turn within this share


def base_kind(face):
    """The kind the surface's own type gives, and the adaptor it was read with."""
    ad = BRepAdaptor_Surface(face)
    t = ad.GetType()
    if t == GeomAbs_Plane:
        return PLANE, ad
    if t == GeomAbs_Cylinder:
        return CYLINDER, ad
    if t == GeomAbs_Cone:
        return CONE, ad
    if t == GeomAbs_Sphere:
        return SPHERE, ad
    if t == GeomAbs_Torus:
        return TORUS, ad
    if t in (GeomAbs_BSplineSurface, GeomAbs_BezierSurface):
        return FREEFORM, ad
    return OTHER, ad


def turn_of(kind, ad):
    """Degrees a round face turns through across itself: a cylinder's sweep about its axis, a torus's sweep about
    its tube (a pipe bend goes all the way round its tube, a fillet along a round edge doesn't), a sphere's smaller
    sweep."""
    du = abs(ad.LastUParameter() - ad.FirstUParameter())
    dv = abs(ad.LastVParameter() - ad.FirstVParameter())
    if kind == CYLINDER:
        return float(np.degrees(du))
    if kind == TORUS:
        return float(np.degrees(dv))
    return float(np.degrees(min(du, dv)))


def same_surface(kind, a, b):
    """True if two round faces of one kind lie on the same cylinder, torus or sphere: pieces of one surface, which
    join smoothly without either being a fillet."""
    if kind == CYLINDER:
        ga, gb = a.Cylinder(), b.Cylinder()
        size = (ga.Radius(),)
        other = (gb.Radius(),)
    elif kind == TORUS:
        ga, gb = a.Torus(), b.Torus()
        size = (ga.MajorRadius(), ga.MinorRadius())
        other = (gb.MajorRadius(), gb.MinorRadius())
    else:
        ga, gb = a.Sphere(), b.Sphere()
        size = (ga.Radius(),)
        other = (gb.Radius(),)
    scale = max(size)
    if any(abs(x - y) > 1e-3 * scale for x, y in zip(size, other)):
        return False
    pa, pb = ga.Location(), gb.Location()
    d = np.array([pb.X() - pa.X(), pb.Y() - pa.Y(), pb.Z() - pa.Z()])
    if kind == SPHERE:
        return float(np.linalg.norm(d)) < 1e-3 * scale
    za, zb = ga.Axis().Direction(), gb.Axis().Direction()
    za = np.array([za.X(), za.Y(), za.Z()])
    zb = np.array([zb.X(), zb.Y(), zb.Z()])
    if abs(float(za @ zb)) < 1 - 1e-6:
        return False
    if kind == CYLINDER:
        d = d - (d @ za) * za   # anywhere along the axis is the same cylinder
    return float(np.linalg.norm(d)) < 1e-3 * scale


class Slide:
    """How a face slides along itself (slippage): kind is "screw" (one motion, turning and advancing), "turn" (one
    motion, turning only), "straight" (extruded: one direction, its axis, lies in it everywhere), "many" (more than one
    motion slides it: a plane, cylinder or sphere in disguise) or None.
    For a screw or a turn: the axis (a point on it and its direction), the advance per radian (lead), the face's
    radius about the axis and the degrees it winds through round it."""

    def __init__(self, kind=None, point=None, axis=None, lead=0.0, radius=0.0, winds=0.0, rms=0.0, alone=True):
        self.kind, self.point, self.axis, self.lead, self.radius, self.winds = kind, point, axis, lead, radius, winds
        self.rms = rms   # how far the motion misses sliding the face (see SLIP_RMS)
        self.alone = alone   # False: another motion slides it nearly as well (a shallow dish turned about its axis)


def slippage(P, N):
    """The Slide of a face, from points P and unit normals N on it."""
    if len(P) < 12:
        return Slide()
    if len(P) > SLIP_POINTS:
        pick = np.linspace(0, len(P) - 1, SLIP_POINTS).astype(int)
        P, N = P[pick], N[pick]
    ln = np.linalg.norm(N, axis=1)
    keep = ln > 0.5
    P, N = P[keep], N[keep] / ln[keep, None]
    if len(P) < 12:
        return Slide()
    centre = P.mean(0)
    Q = P - centre
    size = float(np.sqrt((Q * Q).sum(1).mean())) or 1.0
    Q = Q / size
    A = np.hstack([N, np.cross(Q, N)])   # n . c + (q x n) . w for the motion (c, w)
    lam, vec = np.linalg.eigh(A.T @ A / len(A))
    rms = np.sqrt(np.maximum(lam, 0.0))
    if rms[0] > SLIP_RMS:
        return Slide()
    flat, ways = np.linalg.eigh(N.T @ N / len(N))   # a direction lying in the face everywhere: n . c = 0
    flat = np.sqrt(np.maximum(flat, 0.0))
    if flat[0] <= STRAIGHT_RMS < min(flat[1], rms[1]):      # (a plane has two such directions, a cylinder a turn beside it)
        return Slide("straight", axis=ways[:, 0], rms=float(flat[0]))
    if rms[1] < SLIP_SECOND * max(rms[0], STRAIGHT_RMS):     # (both nothing: a plane or a sphere saved as a spline)
        return Slide("many")
    alone = rms[1] >= SLIP_SECOND * SLIP_RMS / 10
    c, w = vec[:3, 0], vec[3:, 0]
    wn = float(np.linalg.norm(w))
    if wn < 1e-3:
        return Slide("many")   # a slide with no turn, but not a straight one to the last digit
    axis = w / wn
    lead = float(c @ w) / (wn * wn)   # advance per radian, in units of size
    on_axis = np.cross(w, c) / (wn * wn)   # a point on the axis: where the motion is along the axis only
    R = Q - on_axis
    R = R - np.outer(R @ axis, axis)
    rad = np.linalg.norm(R, axis=1)
    radius = float(np.median(rad))
    if radius < 1e-9:
        return Slide("many")
    # how far round the axis the face goes: all the way round, less the widest gap between its points
    far = int(np.argmax(rad))
    e1 = R[far] / rad[far]
    ang = np.sort(np.arctan2(R @ np.cross(axis, e1), R @ e1))
    gaps = np.diff(np.concatenate([ang, [ang[0] + 2 * np.pi]]))
    winds = 360.0 - float(np.degrees(gaps.max()))
    kind = "screw" if abs(lead) / radius > LEAD_MIN else "turn"
    if kind == "screw" and not alone:
        return Slide("many")
    return Slide(kind, centre + on_axis * size, axis, lead * size, radius * size, winds, float(rms[0]), bool(alone))


def same_screw(a, b):
    """True if two screw slides are one screw motion: the same axis and the same advance per turn (two teeth of a
    helical gear, two pieces of one thread)."""
    if abs(float(a.axis @ b.axis)) < SAME_AXIS_COS:
        return False
    # (the advance per radian has the screw's hand as its sign, whichever way the axis was found pointing)
    if abs(a.lead - b.lead) > SAME_LEAD * max(abs(a.lead), abs(b.lead)):
        return False
    d = b.point - a.point
    off = float(np.linalg.norm(d - (d @ a.axis) * a.axis))
    return off < SAME_AXIS_OFF * max(a.radius, b.radius)


def screws(slides):
    """Which of the faces' slides are screw surfaces a user would call a thread, a worm or a helical tooth. A small
    freeform patch often fits some screw motion by chance (pockets on a dome did, each on an axis of its own), so a
    face counts only if it slides closely and winds well round its axis, or shares its screw motion with SCREW_FAMILY
    other faces (those may slide less closely: a thread the engine built of freeform patches)."""
    cand = [i for i, s in enumerate(slides) if s is not None and s.kind == "screw"]
    out = {i for i in cand if slides[i].winds >= SCREW_WINDS and slides[i].rms <= SLIP_LONE}
    for i in cand:
        if i in out:
            continue
        like = sum(1 for j in cand if j != i and same_screw(slides[i], slides[j]))
        if like >= SCREW_FAMILY:
            out.add(i)
    return out


def turned(s):
    """True if a face's slide is a plain turn: one it makes closely, or less closely but well round its axis (a turned
    face the engine fitted to samples). A chance fit is nearly always a screw: its advance would have to be nothing."""
    if s is None or s.kind != "turn":
        return False
    return s.winds >= SCREW_WINDS or s.rms <= (SLIP_LONE if s.alone else TURN_SHALLOW)


def kinds(faces, samples, joins):
    """The kind code of every face.

    faces: the TopoDS faces, in order; samples: for each face (P, N) on it or None; joins: for each face the list of
    (other face's index, True if they join smoothly) over its edges."""
    out, ads, slips = [], [], []
    for face, s in zip(faces, samples):
        try:
            k, ad = base_kind(face)
        except Exception as fault:
            faults.caught(fault)
            k, ad = OTHER, None
        slip = None
        if k == FREEFORM and s is not None:
            try:
                slip = slippage(np.asarray(s[0], float), np.asarray(s[1], float))
            except Exception as fault:
                faults.caught(fault)
        out.append(k)
        ads.append(ad)
        slips.append(slip)
    flanks = screws(slips)
    for i in flanks:
        out[i] = THREAD
    # a root or crest saved as a wall extruded along the thread's own axis
    for i, s in enumerate(slips):
        if out[i] == FREEFORM and s is not None and s.kind == "straight" and \
                any(j in flanks and abs(float(slips[j].axis @ s.axis)) >= SAME_AXIS_COS for j, _ in joins[i]):
            out[i] = THREAD
    # a thread's crest and root: a freeform strip of a cylinder beside a thread face
    grew = True
    while grew:
        grew = False
        for i, k in enumerate(out):
            if k == FREEFORM and slips[i] is not None and \
                    (slips[i].kind == "many" or (slips[i].kind == "turn" and not slips[i].alone)) and \
                    any(out[j] == THREAD for j, _ in joins[i]):
                out[i] = THREAD
                grew = True
    for i, s in enumerate(slips):
        if out[i] == FREEFORM and s is not None:
            if s.kind == "straight":
                out[i] = EXTRUDED
            elif turned(s):
                out[i] = TURNED
    # fillets: round, smooth into two neighbours or more, turning less than a slot's end does
    first = list(out)
    for i, k in enumerate(first):
        if k not in (CYLINDER, TORUS, SPHERE) or ads[i] is None:
            continue
        smooth = set()
        for j, s in joins[i]:
            if not s or j == i:
                continue
            try:
                if first[j] == k and ads[j] is not None and same_surface(k, ads[i], ads[j]):
                    continue
            except Exception as fault:
                faults.caught(fault)
            smooth.add(j)
        if len(smooth) < (3 if k == SPHERE else 2):
            continue
        try:
            if turn_of(k, ads[i]) < FILLET_SPAN:
                out[i] = FILLET
        except Exception as fault:
            faults.caught(fault)
    return out
