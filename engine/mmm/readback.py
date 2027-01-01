# Part of Mesh-Mix-S2C (stl2curves-mmm), AGPL-3.0. New file 2026-12-18 (DESIGN_TRUE_UNCERTAINTY, standing since 12-18; "0" turns it off). 12-18 later: counts faces inside out on reading back (sign from the read-back only).
"""The saved file's stated precision, and what the file loses on reading back (a report).

A STEP file states its precision once, in UNCERTAINTY_MEASURE_WITH_UNIT. OpenCascade's writer states the AVERAGE
tolerance of the shape's sub-shapes, rounded to a 1-2-5 step (write.precision.mode 0), and a reader at its default
(read.precision.mode 0, "File": OCCT's STEP guide) takes that value as its precision: any edge whose curve on a face
(its pcurve) stands off its 3D curve by more than it is drawn again by projection, and the projection can be wrong.

Measured on 21 parts: at the stated average, 727 edge-face
pairs were redrawn and 344 faces came back with another area (f126 of one part lost 0.24 of 274 mm2, and the
read solid stood 0.6 off its own checked shape there). With the file stating the largest written gap instead, 6 pairs
and 2 faces (one generator part, another reader effect), and no other change: same faces, vertices and validity on all
21. Fusion's edit test read the same whatever was stated (166, 170, 166 of 290).

So, with the switch on:
  * state_true(path, shapes): the file states max(what the writer stated, the largest gap between a pcurve and its 3D
    curve in the shapes written). The gap is sampled at GAP_SAMPLES points per edge and face, in the shapes' own unit,
    which is the file's (the writer is given the model's unit and writes lengths unscaled).
  * faces_as_read(shapes, path, read, tol): the file read back once; each face handed to the save is matched to the
    read face of the same surface kind (a spindle torus may come back a B-spline) whose corners include its own (each
    within MATCH_TOL of the part), not by nearness. Reported: faces not found, and the read faces whose 2D loop is OPEN, i.e. consecutive
    pcurve ends that miss each other on the surface (the largest gap in the file's unit, and how many pass the stated
    precision).
    Why loops and not areas: on test part 3 every face whose area "changed" between memory and the file had a loop open by
    0.007 to 0.04; an independent area (|Su x Sv| over a fine (u, v) grid, kept where IntTools_FClass2d says IN) gave
    the same area on both sides where GProp did not (face 64: 62.22 and 62.21 by brute force, 60.58 by GProp in memory).
    GProp integrates along the boundary, so on an open loop its area depends on how the gap is closed, and a changed
    GProp area measures the open loop, not a loss.
    It also counts the read faces whose signed area is negative: a face whose outer loop runs against its flag (inside
    out). That sign is taken from the read-back only: in memory BRepGProp read test part 3's inside-out cone sliver as
    +4.35e-4 (FORWARD with a clockwise loop) and BRepCheck passed it; the writer saved it REVERSED and the file read
    -4.35e-4. A report: it changes nothing.
"""
import os
import re

import numpy as np

from . import faults

ON = os.environ.get("DESIGN_TRUE_UNCERTAINTY") == "1"

GAP_SAMPLES = 41      # points along each edge where its pcurve on a face is compared with its 3D curve
AREA_EPS = 1e-7       # relative accuracy of the adaptive area integration (GProp; OCC's default rule is >1% off)
MATCH_TOL = 1e-6      # outline vertices match within this share of the part's box diagonal (they are read back exactly)
OPEN_TOL = 1e-6       # a loop is open where consecutive pcurve ends miss by more than this share of the box diagonal
_UNC = re.compile(r"(UNCERTAINTY_MEASURE_WITH_UNIT\s*\(\s*LENGTH_MEASURE\s*\(\s*)([-+0-9.Ee]+)(\s*\))")


def _faces(shape):
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopoDS import TopoDS
    out, ex = [], TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        out.append(TopoDS.Face(ex.Current()))
        ex.Next()
    return out


def written_gap(shapes):
    """The largest distance between an edge's 3D curve and its curve on one of its faces, over the shapes."""
    from OCP.BRep import BRep_Tool
    from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Curve2d
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopoDS import TopoDS
    worst = 0.0
    for shape in shapes:
        for f in _faces(shape):
            S = BRep_Tool.Surface_s(f)
            ex = TopExp_Explorer(f, TopAbs_EDGE)
            while ex.More():
                e = TopoDS.Edge(ex.Current())
                ex.Next()
                if BRep_Tool.Degenerated_s(e):
                    continue
                try:
                    c3, c2 = BRepAdaptor_Curve(e), BRepAdaptor_Curve2d(e, f)
                except Exception as fault:
                    faults.caught(fault)     # (an edge with no curve on this face: nothing to compare)
                    continue
                a, b = c3.FirstParameter(), c3.LastParameter()
                for t in np.linspace(a, b, GAP_SAMPLES):
                    uv = c2.Value(t)
                    worst = max(worst, c3.Value(t).Distance(S.Value(uv.X(), uv.Y())))
    return worst


def state_true(path, shapes):
    """Rewrite the stated uncertainty of the STEP file at path as max(stated, the largest written gap).
    Returns (stated before, stated after), or None when the file states none."""
    with open(path, "r", encoding="latin-1", newline="") as fh:
        txt = fh.read()
    found = [float(m.group(2)) for m in _UNC.finditer(txt)]
    if not found:
        return None
    gap = written_gap(shapes)
    before = max(found)
    after = max(before, gap * 1.001)          # (a hair over the gap, so the reader's own comparison keeps it)
    if after > before:
        txt = _UNC.sub(lambda m: m.group(1) + f"{after:.6E}" + m.group(3), txt)
        tmp = path + ".unc"
        with open(tmp, "w", encoding="latin-1", newline="") as fh:
            fh.write(txt)
        os.replace(tmp, path)
    return before, after


def _area(f):
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    g = GProp_GProps()
    BRepGProp.SurfaceProperties_s(f, g, AREA_EPS)
    c = g.CentreOfMass()
    return g.Mass(), np.array([c.X(), c.Y(), c.Z()])     # (signed: negative on a face whose loop runs against its flag)


_TORUS, _BSPLINE = 4, 6      # (GeomAbs_SurfaceType: Torus 4, BSplineSurface 6)


def _kind(f):
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    return int(BRepAdaptor_Surface(f).GetType())


def _vertices(f):
    from OCP.BRep import BRep_Tool
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_VERTEX
    from OCP.TopoDS import TopoDS
    ex, pts = TopExp_Explorer(f, TopAbs_VERTEX), []
    while ex.More():
        p = BRep_Tool.Pnt_s(TopoDS.Vertex(ex.Current()))
        pts.append((p.X(), p.Y(), p.Z()))
        ex.Next()
    return np.unique(np.array(pts), axis=0) if pts else np.zeros((0, 3))


def loop_gap(f):
    """The largest distance on the surface between one pcurve's end and the next one's start, around every wire of f."""
    from OCP.BRep import BRep_Tool
    from OCP.BRepAdaptor import BRepAdaptor_Curve2d
    from OCP.BRepTools import BRepTools_WireExplorer
    from OCP.TopAbs import TopAbs_REVERSED, TopAbs_WIRE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    S = BRep_Tool.Surface_s(f)
    worst, ex = 0.0, TopExp_Explorer(f, TopAbs_WIRE)
    while ex.More():
        w = TopoDS.Wire(ex.Current())
        ex.Next()
        ends, we = [], BRepTools_WireExplorer(w, f)
        while we.More():
            e = we.Current()
            we.Next()
            try:
                c = BRepAdaptor_Curve2d(e, f)
            except Exception as fault:
                faults.caught(fault)     # (an edge with no curve on this face: no end to compare)
                continue
            p, q = c.Value(c.FirstParameter()), c.Value(c.LastParameter())
            ends.append((q, p) if e.Orientation() == TopAbs_REVERSED else (p, q))
        for k in range(len(ends)):
            q, p = ends[k][1], ends[(k + 1) % len(ends)][0]
            worst = max(worst, S.Value(q.X(), q.Y()).Distance(S.Value(p.X(), p.Y())))
    return worst


def faces_as_read(shapes, path, read, tol=None):
    """{faces, read, unmatched, ambiguous, open, open_past, worst_gap, worst_at, turned, turned_at} for the file at path
    read by read(path), against the faces of shapes; tol is the file's stated precision."""
    from scipy.spatial import cKDTree
    A = [f for s in shapes for f in _faces(s)]
    R = _faces(read(path))
    RV = [_vertices(f) for f in R]
    allv = np.concatenate([v for v in RV if len(v)]) if any(len(v) for v in RV) else np.zeros((0, 3))
    owner = np.concatenate([[j] * len(v) for j, v in enumerate(RV) if len(v)]).astype(int) if len(allv) else np.zeros(0, int)
    diag = float(np.linalg.norm(allv.max(0) - allv.min(0))) if len(allv) else 1.0
    stated = tol or 0.0
    tol = MATCH_TOL * diag          # (vertices are written as points and read back exactly: outline off 0 on test part 12 and test part 3)
    tree = cKDTree(allv) if len(allv) else None
    RK = [_kind(f) for f in R]
    unmatched = ambiguous = 0
    for f in A:
        v, k = _vertices(f), _kind(f)
        if len(v) and tree is not None:
            cands = {int(owner[i]) for i in tree.query_ball_point(v[0], tol)}
        else:
            cands = {j for j, w in enumerate(RV) if not len(w)}      # (a face with no vertex: a closed one, by kind)
        hits = []
        for j in cands:
            w = RV[j]
            if RK[j] != k and not (k == _TORUS and RK[j] == _BSPLINE):
                continue        # (a spindle torus is saved as a B-spline on purpose: stepio._readable_everywhere)
            if len(w) < len(v) or (len(v) and cKDTree(w).query(v)[0].max() > tol):
                continue        # (every corner of the face saved is a corner of the face read; the reader may add some
                                # where it splits an edge, as on test part 12's cylinder 676)
            hits.append((len(w) - len(v), j))
        if not hits:
            unmatched += 1
        elif sum(1 for h in hits if h[0] == min(hits)[0]) > 1:
            ambiguous += 1
    gaps, turned = [], []
    for f in R:
        g = loop_gap(f)
        a, c = _area(f)
        gaps.append((g, [round(float(x), 4) for x in c]))
        if a < 0:
            turned.append([round(float(x), 4) for x in c])
    open_ = [g for g in gaps if g[0] > OPEN_TOL * diag]
    worst = max(gaps, default=(0.0, None))
    return {"faces": len(A), "read": len(R), "unmatched": unmatched, "ambiguous": ambiguous,
            "open": len(open_), "open_past": sum(1 for g in open_ if g[0] > stated), "worst_gap": worst[0],
            "worst_at": worst[1], "turned": len(turned), "turned_at": turned[:10]}
