# New file 2026-12-31 for Mesh-Mix-S2C's merged engine (AGPL-3.0).
"""Is there a round in the finished shape that the file may have meant as flat sides?

An octagon and a cylinder drawn in eight sides are the same triangles, and the engine makes them a cylinder (an octagon of r 6 on a round plate, 0.46 off its
sides). Nothing in the mesh tells the two apart for sure, so the user is
warned: where, how many sides, and how far they stand off.

**Which rounds.** A cylinder or cone face that goes the whole way round, with a level rim that the mesh draws in eight sides or fewer, all alike
(ownchord.WIDEST), which bow deeper than the fit check lets any face stray: 8 tolerances (fidelity.Verdict.P999_K). On 139 finished parts the small true holes
of few sides bow 2 to 4 tolerances, and the octagon 30; so the sentence is rare, and comes where a wrong round would show.

Rounds of nine to sixteen sides have a sentence of their own, from the mesh alone (kinds._said_coarse). This one reads; it changes no surface and no verdict."""
import math

import numpy as np

from .fidelity import Verdict

ROOM = Verdict.P999_K   # tolerances: as far as the fit check lets any face stray
LOOKS = 64              # places round a rim where the mesh's corners are looked for


def rounds(shapes, bodies):
    """[(sides, how far they stand off, the rim's centre, which body)], the deepest first: one for each such face. shapes: the finished shapes; bodies: (the
    mesh's corners, the tolerance it is judged by) of each body. A rim is looked for once, among all bodies' corners, and those found there say whose it is: a
    file saved as one shape of 200 bodies costs no more looks than it has rims."""
    from scipy.spatial import cKDTree

    V, whose = np.concatenate([v for v, _ in bodies]), np.repeat(np.arange(len(bodies)), [len(v) for v, _ in bodies])
    tols, tree, out = np.array([t for _, t in bodies]), None, []
    for rims in _whole_rounds(shapes):
        best = None
        for rim in rims:
            # (three sides bow by half the radius, and none can bow deeper: a smaller round has nothing to say)
            if rim[1] / 2 <= ROOM * tols.min():
                continue
            tree = tree or cKDTree(V)
            best = max((b for b in (best, _look(tree, V, whose, tols, *rim)) if b), key=lambda b: b[1], default=None)
        if best is not None:
            out.append(best)
    return sorted(out, key=lambda b: (-b[1], b[0], *np.round(b[2], 6)))


def _whole_rounds(shapes):
    """For each cylinder and cone face that goes the whole way round, its closed rims: [(centre, radius, how far from level, axis, two directions across it)]."""
    from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Cone, GeomAbs_Cylinder
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    def xyz(p):
        return np.array([p.X(), p.Y(), p.Z()])
    for shape in shapes:
        faces = TopExp_Explorer(shape, TopAbs_FACE)
        while faces.More():
            face = TopoDS.Face(faces.Current())
            faces.Next()
            s = BRepAdaptor_Surface(face)
            kind = s.GetType()
            if kind not in (GeomAbs_Cylinder, GeomAbs_Cone) or s.LastUParameter() - s.FirstUParameter() < 2 * math.pi - 1e-6:
                continue
            q = s.Cylinder() if kind == GeomAbs_Cylinder else s.Cone()
            at, d, rims = xyz(q.Location()), xyz(q.Axis().Direction()), []
            across = xyz(q.XAxis().Direction()), xyz(q.YAxis().Direction())
            edges = TopExp_Explorer(face, TopAbs_EDGE)
            while edges.More():
                c = BRepAdaptor_Curve(TopoDS.Edge(edges.Current()))
                edges.Next()
                if c.IsClosed():
                    h = np.array([(xyz(c.Value(float(t))) - at) @ d for t in np.linspace(c.FirstParameter(), c.LastParameter(), LOOKS // 4)])
                    z = float(h.mean())
                    # (the face says how wide the round is there: a rim laid through eight corners wavers, 0.07 on r 6)
                    R = q.Radius() if kind == GeomAbs_Cylinder else abs(q.RefRadius() + z * math.tan(q.SemiAngle()))
                    rims.append((at + z * d, R, float(np.abs(h - z).max()), d, across))
            yield rims


def _look(tree, V, whose, tols, at, R, slant, d, across):
    """What the mesh's corners on one rim say: (sides, how far they stand off, its centre, which body), or None."""
    from . import ownchord

    t = np.linspace(0, 2 * math.pi, LOOKS, endpoint=False)
    around = at + R * (np.outer(np.cos(t), across[0]) + np.outer(np.sin(t), across[1]))
    near = np.array(sorted({i for hit in tree.query_ball_point(around, math.pi * R / LOOKS + 2 * tols.max()) for i in hit}), dtype=int)
    best = None
    for k in np.unique(whose[near]):
        tol = float(tols[k])
        w = V[near[whose[near] == k]] - at
        z, w = w @ d, w - np.outer(w @ d, d)
        w = w[(np.abs(z) <= tol) & (np.abs(np.linalg.norm(w, axis=1) - R) <= tol)]
        if len(w) < 3 or slant > tol:
            continue
        a = np.unique(np.round(np.arctan2(w @ across[1], w @ across[0]), 9))
        whole = [g for g in ownchord.steps_of(np.c_[a, np.roll(a, -1)], R, tol) if g.n * g.turn >= 2 * math.pi - g.n * tol / R]
        if whole and whole[0].turn > ownchord.WIDEST and whole[0].sag > ROOM * tol and (best is None or whole[0].sag > best[1]):
            best = (whole[0].n, float(whole[0].sag), at, int(k))
    return best


def sentence(found, unit):
    """What the user is told of them, or None. found: what rounds gives, the deepest first, each with its body's tolerance and its name (or None) in the body's place."""
    if not found:
        return None
    n, off, at, tol, name = found[0]
    # (the place to within ten tolerances, in any unit: to a tenth of a millimeter on a part of 30, and as near in meters or inches)
    digits = max(0, -math.floor(math.log10(tol)) - 1)
    where = f"({', '.join(f'{v + 0.0:.{digits}f}' for v in np.round(at, digits))})" + (f" of “{name}”" if name else "")
    if len(found) == 1:
        return (f"A round near {where} has only {n} flat sides in this file. We made it a true round, and the sides stand up to {off:.2g} {unit} off it. "
                "If flat sides were meant, the file can't tell us, so please check it in the finished model.")
    few = sorted({f[0] for f in found})
    sides = f"{few[0]}" if len(few) == 1 else f"{few[0]} to {few[-1]}"
    return (f"{len(found)} rounds have only {sides} flat sides in this file. We made them true rounds, and the sides stand up to {off:.2g} {unit} off, the most near {where}. "
            "If flat sides were meant, the file can't tell us, so please check them in the finished model.")
