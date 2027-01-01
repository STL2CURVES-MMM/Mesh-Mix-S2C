# redraw.py: new 2026-12-27
# . Used by pipeline.py with DESIGN_REDRAW_NAMED=1, standing on.
"""One badly stored line of a refused solid is drawn again, and nothing else.

Where a flat meets a cone almost parallel to the cone's side, the cut is all but a parabola, and it is stored as an ellipse thousands of
times longer than its piece (316,931 x 844 for an arc of 1.18). OpenCascade's check has no digits left there: where another line meets such
an arc it finds a crossing that isn't one, or finds none, by the last digit, and the whole solid is called invalid though all its faces are
sound. The engine then healed the whole file, and in the end made the part another way.

meshguard.self_crossings names the spot: the face and its two lines. Of these the badly stored one is drawn again on a copy, as a B-spline
through points of itself with its own parameter, in space and on the flat it bounds. No surface, end or tolerance changes. The check is
asked again, a few times if it names another such spot, and the copy is kept only if the solid passes and no line moved by more than the
file's precision. If the check names nothing, or two lines neither of which is badly stored, nothing is done here."""
import os

import numpy as np

from . import faults

ON = os.environ.get("DESIGN_REDRAW_NAMED") == "1"
LONG = 1000.0       # a conic whose long radius is this many times its piece's length is badly stored: three digits and more are lost
POINTS = 41         # points of the line the B-spline goes through
BETWEEN = 397       # points it is held against its old self at
ROUNDS = 5          # times the check is asked again: a mirrored part has such spots in pairs
STEP = "one badly stored line drawn again"      # as the repair is named in the result


def _faces(shape):
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    out, x = [], TopExp_Explorer(shape, TopAbs_FACE)
    while x.More():
        out.append(TopoDS.Face(x.Current()))
        x.Next()
    return out


def badly_stored(edge):
    """Whether an edge's curve is a conic LONG times longer than the piece of it in use."""
    from OCP.BRep import BRep_Tool
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.GCPnts import GCPnts_AbscissaPoint
    from OCP.GeomAbs import GeomAbs_Circle, GeomAbs_Ellipse, GeomAbs_Hyperbola
    if BRep_Tool.Degenerated_s(edge):
        return False
    c = BRepAdaptor_Curve(edge)
    kind = c.GetType()
    if kind == GeomAbs_Ellipse:
        r = c.Ellipse().MajorRadius()
    elif kind == GeomAbs_Hyperbola:
        r = c.Hyperbola().MajorRadius()
    elif kind == GeomAbs_Circle:
        r = c.Circle().Radius()
    else:
        return False
    return r > LONG * GCPnts_AbscissaPoint.Length_s(c)


def named(shape):
    """The badly stored lines at the spots for which the check refuses the shape's faces, each once."""
    from . import meshguard
    out = []
    for hits in meshguard.self_crossings(_faces(shape)):
        for h in hits:
            for e in (h.e1, h.e2):
                if e is not None and badly_stored(e) and not any(e.IsSame(k) for k in out):
                    out.append(e)
    return out


def _spline(P, t):
    """The cubic B-spline through the points P at the parameters t, as OpenCascade's curve, and as a function."""
    from OCP.Geom import Geom_BSplineCurve
    from OCP.Geom2d import Geom2d_BSplineCurve
    from OCP.collections import Array1_double, Array1_gp_Pnt, Array1_gp_Pnt2d, Array1_int
    from OCP.gp import gp_Pnt, gp_Pnt2d
    from scipy.interpolate import make_interp_spline
    b = make_interp_spline(t, P, k=3)
    knots, times = np.unique(b.t, return_counts=True)
    flat = P.shape[1] == 2
    A = (Array1_gp_Pnt2d if flat else Array1_gp_Pnt)(1, len(b.c))
    for i, c in enumerate(b.c, 1):
        A.SetValue(i, (gp_Pnt2d if flat else gp_Pnt)(*map(float, c)))
    K, M = Array1_double(1, len(knots)), Array1_int(1, len(knots))
    for i, (k, m) in enumerate(zip(knots, times), 1):
        K.SetValue(i, float(k))
        M.SetValue(i, int(m))
    return (Geom2d_BSplineCurve if flat else Geom_BSplineCurve)(A, K, M, 3), b


def draw_again(shape, edge):
    """The edge's line in shape (changed in place: hand in a copy) as a B-spline through points of itself, in space and on every flat
    face it bounds; how far it moved, at most. None if it can't be done."""
    from OCP.BRep import BRep_Builder, BRep_Tool
    from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Curve2d, BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Plane
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    if not edge.Location().IsIdentity():
        return None         # (a line placed by its part: not met, and not guessed at)
    c = BRepAdaptor_Curve(edge)
    a, b = c.FirstParameter(), c.LastParameter()
    t, m = np.linspace(a, b, POINTS), np.linspace(a, b, BETWEEN)
    new, moved = [], 0.0

    def again(at):
        nonlocal moved
        s, f = _spline(at(t), t)
        moved = max(moved, float(np.linalg.norm(f(m) - at(m), axis=1).max()))
        return s
    space = again(lambda q: np.array([c.Value(float(u)).Coord() for u in q]))
    for face in _faces(shape):
        x, mine = TopExp_Explorer(face, TopAbs_EDGE), False
        while x.More() and not mine:
            mine = x.Current().IsSame(edge)
            x.Next()
        if mine and BRepAdaptor_Surface(face, False).GetType() == GeomAbs_Plane:
            on = BRepAdaptor_Curve2d(edge, face)
            new.append((face, again(lambda q: np.array([on.Value(float(u)).Coord() for u in q]))))
    B, tol = BRep_Builder(), BRep_Tool.Tolerance_s(edge)
    B.UpdateEdge(edge, space, TopLoc_Location(), tol)
    for face, s in new:
        B.UpdateEdge(edge, s, face, tol)
    return moved


def precision_of(shape):
    """One step of a 32-bit number at the shape's largest coordinate: finer than any mesh file it came from."""
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    box = Bnd_Box()
    BRepBndLib.Add_s(shape, box)
    if box.IsVoid():
        return 0.0
    top = max(abs(v) for p in (box.CornerMin(), box.CornerMax()) for v in p.Coord())
    return float(np.spacing(np.float32(top)))


def _copy(shape):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
    return BRepBuilderAPI_Copy(shape).Shape()


def mended(shape):
    """(a copy of a refused shape that passes the check, lines drawn again, how far they moved), or None."""
    from . import meshguard
    try:
        cp, most, n, worst = _copy(shape), precision_of(shape), 0, 0.0
        for _ in range(ROUNDS):
            lines = named(cp)
            if not lines:
                return None
            for e in lines:
                moved = draw_again(cp, e)
                if moved is None or moved > most:
                    return None
                n, worst = n + 1, max(worst, moved)
            if meshguard.valid(cp):
                return cp, n, worst
    except Exception as e:  # (a small repair that fails leaves the shape to the general ones)
        faults.caught(e)
    return None


def _same_line(shape, edge, near):
    """The badly stored edge of shape that lies where edge does (the shape in memory, and as read back from its file), or None."""
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    def marks(e):
        c = BRepAdaptor_Curve(e)
        return np.array([c.Value(u).Coord() for u in np.linspace(c.FirstParameter(), c.LastParameter(), 5)])
    want, best, x = marks(edge), None, TopExp_Explorer(shape, TopAbs_EDGE)
    while x.More():
        e = TopoDS.Edge(x.Current())
        x.Next()
        if badly_stored(e):
            q = marks(e)
            d = min(np.abs(q - want).max(), np.abs(q[::-1] - want).max())
            if d <= near and (best is None or d < best[0]):
                best = (d, e)
    return best[1] if best else None


def mended_file(items, path, write, verify, reread, passes):
    """The same for a file refused when read back: (items, check, lines drawn again, how far they moved) of a saved file that passes, or
    None, and then the caller writes the first items again. The spot is named in the shapes as read; the line is drawn again in the
    shapes in memory. reread(items) gives the file's shapes, passes(check) says whether the file is good."""
    from . import meshguard
    try:
        items, touched, n, worst = [(sh, name) for sh, name in items], set(), 0, 0.0
        for _ in range(ROUNDS):
            read, found = reread(items), 0
            if len(read) != len(items):
                return None
            for i, ((sh, name), (r, _)) in enumerate(zip(items, read)):
                if meshguard.valid(r):
                    continue
                lines, most = named(r), precision_of(sh)
                if lines and i not in touched:
                    sh = _copy(sh)
                    items[i] = (sh, name)
                    touched.add(i)
                for e in lines:
                    mine = _same_line(sh, e, 8 * most)
                    if mine is None:
                        continue
                    moved = draw_again(sh, mine)
                    if moved is None or moved > most:
                        return None
                    n, worst, found = n + 1, max(worst, moved), found + 1
                if lines and not meshguard.valid(sh):
                    return None
            if not found:
                return None
            write(items, path)
            check = verify(path)
            if passes(check):
                return items, check, n, worst
    except Exception as e:
        faults.caught(e)
    return None
