# Modified 2026-11-26 (Profile Surfaces; with DESIGN_VERDICT_FACE=1): compare names the face standing farthest off the mesh where no chord
# explains it (_face_off), and a Verdict past FACE_OFF_LIMIT is poor (face_poor) without changing ok.
# Modified 2026-11-26 (Profile Surfaces; with DESIGN_JUDGE_SURFACE=1): compare's shape points are drawn in each face
# triangulation's (u, v) and evaluated on the face's surface, not taken on its triangles (tessellate keeps the (u, v)).
# Modified 2026-11-24 (profile surfaces; with EFF_NEAREST_SMALL=1, the same output): Surface.nearest's small calls run their tree queries, the exact pass's too, on one thread.
# Modified 2026-11-24 (profile surfaces; with EFF_NEAREST_SPLIT=1, the same output): Surface.nearest shares a big call's points out among threads in the main process.
# Modified 2026-11-23 (efficiency review 3, finding 3, group D; with EFF_JUDGE_HAND=1): the first compare of a shape the
# last build round measured face for face takes that round's triangles, sample points and distances (cad.handed), and
# measures nothing again but its own extra tests: the reported numbers come from the round's draw of points.
# Modified 2026-11-23 (efficiency review 3, finding 3, speed only; with EFF_JUDGE_TESS=1): compare takes each face's
# triangles from the build rounds' measuring where the face is byte for byte the one they meshed (_tessellate_kept).
# Modified 2026-11-22 (efficiency review G4, speed only): tessellate can be given a shape already read back from its text
# form and which faces are blown up (as_read, blown), so a worker process meshes exactly what this process would.
# Modified 2026-11-05 (threads): a Surface can be told how many threads its nearest-point queries use (Surface.workers).
"""How closely a converted shape follows the mesh it came from.

Being a valid solid with the right volume isn't enough: a shape can pass
those checks and still be wrinkled, have dents, bumps or flaps, or be
missing small features. So every conversion is also compared with the mesh
itself, the way you would by laying one over the other:

1. The shape is cut into fine triangles again (finer than the fit tolerance).
2. Points are spread evenly over the mesh, and for each one the exact
   distance to the shape's surface is measured; then the other way round,
   from the shape to the mesh (that catches extra material and flaps that
   no mesh point is near).
3. At every mesh point the direction the surface faces is compared with the
   shape's direction at the nearest point. Wrinkles and dents keep close to
   the mesh but tilt the surface, so they show up here even when the
   distances look fine.

The result says how much of the surface is within the tolerance, the
largest gap, how much of the surface faces the wrong way, and where the
worst spot is, so a conversion can be rejected (and another method tried)
before it is saved.
"""
# Part of Manifold Mesh Mix (c) 2026 Tuna-The-First and Claude, AGPL-3.0, commit 4cf72ea.
# Modified 2026-11-04: a far point of the shape's triangles is measured from its own trimmed face, not from the untrimmed surface (_Faces.on_face).
# Modified 2026-11-04: the final check meshes every edge at the smallest tolerance, as the fit check does (compare).
# Modified 2026-11-04: designed_flats, how the mesh itself tells a designed plane from a facet of a curve.
# Modified 2026-11-03 (planes): the percentiles judge each point against the mesh's coarseness where it is.
# Modified 2026-10-25 for the stl2curves merged engine: tessellate() meshes each face from
# a copy of its own (no edges shared, copied in memory after one round trip), 166x quicker
# on one body where OpenCASCADE ground on. The KD-tree queries use every core (workers=-1;
# the same answers).
# Modified 2026-10-28: Verdict.summary names a failure by direction ("faces the wrong way",
# "inside out"): before, a shape that failed only that way was reported as "100.0% of the
# surface is within 0.077 mm ... which isn't close enough".
# Modified 2026-10-28 (b2): chord_deflection and local_deflection count a bend as
# curvature only where the curve goes on through the flat facets on both sides
# (_bend_continues): a lone crease (a 30-degree chamfer between two big flat faces) made a
# CAD part finely meshed elsewhere look tessellated to 0.24 mm (toolbox bottom and top),
# so the engine took a bulging freeform face across the crease for right.
# Modified 2026-11-02: tessellate meshes through meshguard, and says which faces came out rougher
# than asked or not at all (notes); judge and Verdict carry that, so the verdict says what it stands on.
# Broad handlers call faults.caught.
# Modified 2026-11-20 (candidate 120, behind DESIGN_CHORD_JUDGE): a far point whose mesh triangle has its corners on its face's own
# simple surface is the mesh's chord, not the face's error (_chords_let_off), as the fit check in cad.py already holds.
# Modified 2026-11-22 (efficiency review, speed only, the same numbers): tessellate reads a face's triangles in fewer
# calls where the face has no location, and its notes also say which faces were meshed from the shape itself and how many
# nodes each has (for cad._tessellated_cached).
import os

import numpy as np
from . import faults
from . import meshguard
from scipy.spatial import cKDTree
import threading as _threading

_NEAREST_SPLIT = os.environ.get("EFF_NEAREST_SPLIT", "1") == "1"   # (profile surfaces) Surface.nearest shares a big call's points out among threads: the same numbers
_NEAREST_SMALL = os.environ.get("EFF_NEAREST_SMALL", "1") == "1"   # (profile surfaces) Surface.nearest's small calls query on one thread (the same numbers)
NEAREST_SMALL_MAX = 5000    # points in a call below which its tree queries run on one thread
NEAREST_SPLIT_MIN = 20000   # points in one call from which they are shared out
NEAREST_THREADS = 8         # threads they are shared among (measured on 16 cores: 8 best, 3.1 times)
_PIECES_LOCK = _threading.Lock()


_NEAREST_LOG = os.environ.get("EFF_NEAREST_LOG", "0") == "1"   # (measurement) Surface.nearest's calls counted by caller, with repeats of the same points on the same surface
_NEAREST_SEEN = {}


def _nearest_count(surf, P):
    """(measurement, EFF_NEAREST_LOG) one call: its caller, its points, and whether this surface was asked these very points before"""
    import atexit
    import hashlib
    import sys as _sys
    f = _sys._getframe(2)
    who = f"{os.path.basename(f.f_code.co_filename)}:{f.f_code.co_name} < {os.path.basename(f.f_back.f_code.co_filename)}:{f.f_back.f_code.co_name}" if f.f_back else f.f_code.co_name
    h = (id(surf), hashlib.blake2b(np.ascontiguousarray(P).tobytes(), digest_size=12).digest())
    if not _NEAREST_SEEN:
        atexit.register(_nearest_report)
    st = _NEAREST_SEEN.setdefault("_stats", {})
    row = st.setdefault(who, [0, 0, 0, 0])
    row[0] += 1
    row[1] += len(P)
    if h in _NEAREST_SEEN:
        row[2] += 1
        row[3] += len(P)
    _NEAREST_SEEN[h] = True


def _nearest_report():
    for who, (n, pts, rep, rpts) in sorted(_NEAREST_SEEN.get("_stats", {}).items(), key=lambda kv: -kv[1][1]):
        print(f"NEARESTLOG {who}: calls {n}, points {pts}, repeated calls {rep}, repeated points {rpts}", flush=True)


def _main_process():
    """Whether this is the conversion's own process (a worker's threads would crowd the cores its siblings use)"""
    import multiprocessing
    return multiprocessing.parent_process() is None


def _read_triangulation(tri):
    """A triangulation's nodes and triangles (0-based) as arrays, in fewer calls than node by node: the same numbers."""
    P = np.array([tri.Node(i).Coord() for i in range(1, tri.NbNodes() + 1)], dtype=float).reshape(-1, 3)
    T = np.array([tri.Triangle(i).Get() for i in range(1, tri.NbTriangles() + 1)], dtype=np.int64).reshape(-1, 3) - 1
    return P, T

# a surface point "faces the wrong way" when its direction differs by more
# than this from the mesh (faceted meshes of round shapes differ by a few
# degrees; real wrinkles and dents by much more)
WRONG_WAY_DEG = 30.0
# (experimental, candidate 120) the final check lets the mesh's chords off simple faces (_chords_let_off)
CHORD_JUDGE = os.environ.get("DESIGN_CHORD_JUDGE", "0") == "1"
# the shape's sample points lie on its faces' own surfaces (drawn in each face triangulation's (u, v)), not on the
# triangles that stand in for them, which can stand far off a face (00000817: 0.62 mm off a B-spline face, which was
# judged 0.044 in memory and 0.427 read back): see compare
JUDGE_SURFACE = os.environ.get("DESIGN_JUDGE_SURFACE", "0") == "1"
# a file with any face standing farther than FACE_OFF_LIMIT off its mesh, where the mesh's chords don't explain it, is
# poor (the owner, 2026-11-26, "Rule 1 works": on the gate's 243 it marked 11 parts, all off the designer's own faces
# too; none of the 17 guards). It draws on the faces' own surfaces, so it implies JUDGE_SURFACE
VERDICT_FACE = os.environ.get("DESIGN_VERDICT_FACE", "0") == "1"
JUDGE_SURFACE = JUDGE_SURFACE or VERDICT_FACE
FACE_OFF_LIMIT = 0.25   # mm: the farthest a face may stand off its mesh, chords apart (VERDICT_FACE)
FACE_CHORD_ON = 0.002   # mm: a mesh corner this near a face's surface lies on it (the chord test's corners)
# with JUDGE_SURFACE: the fewest sample points a face gets, however small: spread by area alone, el-box-cover_r4's torus of
# 1.1 mm2 (in a part of 1.7e4 mm2) got a handful, and its judged max ran 0.11 to 0.25 mm by seed against a true 0.254
FACE_MIN_POINTS = 200
# triangles whose directions differ by less than this (degrees) belong to one flat facet
# when telling a lone crease from curvature (see _bend_continues)
FACET_DEG = 0.5
# degrees: a bend continues through a flat facet of two triangles or more when the facet
# also bends towards another one about an axis within this of the first bend's, the same
# way round (a curve keeps turning; a coarse cylinder's strips bend about parallel axes)
CONTINUE_DEG = 65.0


def _round_trip(shape):
    """A copy of a shape written out and read back in OpenCASCADE's own
    format: what a saved file holds. Meshed as it is in memory, faces whose
    edges stand a little off their surface (within their tolerance) came
    out in part (a printed mount's cylinder 85% covered, read as a gap 2.5
    tolerances wide); the copy read back, like the saved STEP file, is
    meshed whole."""
    import os
    import tempfile

    from OCP.BRep import BRep_Builder
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
    from OCP.BRepTools import BRepTools
    from OCP.TopoDS import TopoDS_Shape

    fd, path = tempfile.mkstemp(suffix=".brep")
    os.close(fd)
    try:
        BRepTools.Write_s(shape, path)
        out = TopoDS_Shape()
        if BRepTools.Read_s(out, path, BRep_Builder()) and not out.IsNull():
            return out
    except Exception as fault:
        faults.caught(fault)
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
    return BRepBuilderAPI_Copy(shape).Shape()


def face_blown_up(face, k=10.0):
    """A face whose surface is far bigger than its own outline allows (a
    freeform fit gone wild: one came out with an area of 10^40 mm^2 inside
    a few millimetres of edges). Such a face passes OpenCASCADE's validity
    check, but it is garbage, and meshing it finely never finishes."""
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopExp import TopExp_Explorer

    box = Bnd_Box()
    exp = TopExp_Explorer(face, TopAbs_EDGE)
    while exp.More():
        BRepBndLib.Add_s(exp.Current(), box)
        exp.Next()
    if box.IsVoid():
        return False
    lo, hi = box.CornerMin(), box.CornerMax()
    diag2 = (hi.X() - lo.X()) ** 2 + (hi.Y() - lo.Y()) ** 2 + (hi.Z() - lo.Z()) ** 2
    props = GProp_GProps()
    BRepGProp.SurfaceProperties_s(face, props)
    area = props.Mass()
    return not np.isfinite(area) or abs(area) > k * max(diag2, 1e-30)


def _loosen_far_edges(shape, limit, n=24):
    """Edges whose curve stands further than ``limit`` from a face they bound
    get that distance back as their tolerance. Left at 1e-7, an edge 0.27 mm
    off a fitted strip on a wheel rim kept OpenCASCADE's mesher refining for
    minutes without end (the conversion hung); the other edges keep the
    smallest tolerance, so correct faces are still meshed finely. Returns
    the places (in the shape's face order) of the faces such edges bound:
    their triangles may stand off the surface by as much, and tessellate
    puts them back on it."""
    from OCP.BRep import BRep_Builder, BRep_Tool
    from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Curve2d
    from OCP.BRepLib import BRepLib
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    B = BRep_Builder()
    loose_edges = []
    faces = TopExp_Explorer(shape, TopAbs_FACE)
    while faces.More():
        face = TopoDS.Face(faces.Current())
        faces.Next()
        surf = BRep_Tool.Surface_s(face)
        edges = TopExp_Explorer(face, TopAbs_EDGE)
        while edges.More():
            edge = TopoDS.Edge(edges.Current())
            edges.Next()
            if BRep_Tool.Degenerated_s(edge):
                continue
            try:
                c3 = BRepAdaptor_Curve(edge)
                c2 = BRepAdaptor_Curve2d(edge, face)
                ts = np.linspace(c3.FirstParameter(), c3.LastParameter(), n)
                gap = max(surf.Value(*c2.Value(t).Coord()).Distance(c3.Value(t)) for t in ts)
            except Exception as fault:
                faults.caught(fault)
                continue
            if gap > limit and gap > BRep_Tool.Tolerance_s(edge):
                B.UpdateEdge(edge, 1.1 * gap)
                loose_edges.append(edge)
    if loose_edges:
        # (their vertices must be at least as loose as the edges)
        BRepLib.UpdateTolerances_s(shape)
    # the faces such an edge bounds, by their place in the shape
    touched = set()
    if loose_edges:
        faces = TopExp_Explorer(shape, TopAbs_FACE)
        k = 0
        while faces.More():
            edges = TopExp_Explorer(faces.Current(), TopAbs_EDGE)
            while edges.More():
                if any(edges.Current().IsSame(e) for e in loose_edges):
                    touched.add(k)
                    break
                edges.Next()
            k += 1
            faces.Next()
    return touched


def _onto_surface(face, P):
    """Points moved onto the face's surface (to its nearest point)."""
    from OCP.BRep import BRep_Tool
    from OCP.ShapeAnalysis import ShapeAnalysis_Surface
    from OCP.gp import gp_Pnt

    surf = BRep_Tool.Surface_s(face)
    sas = ShapeAnalysis_Surface(surf)
    out = np.array(P, dtype=float)
    for i, p in enumerate(P):
        try:
            uv = sas.ValueOfUV(gp_Pnt(*p), 1e-7)
            out[i] = surf.Value(uv.X(), uv.Y()).Coord()
        except Exception as fault:
            faults.caught(fault)
    return out


def tessellate(shape, deflection, angle=0.25, loose=None, notes=None, as_read=False, blown=None):
    """The shape's faces as triangles: (V, F, face index of each triangle).
    notes (a dict, if given): "coarse" gets the faces the mesher only finishes coarser than
    asked (face index -> what they were meshed at), and "unmeshed" those it doesn't finish
    at all: see meshguard.

    OpenCASCADE never meshes a face finer than its tolerance, and converted
    faces carry the fit tolerance: a sphere asked for 0.005 mm came out
    0.03 mm inside its surface, so correct faces looked like they missed
    the mesh. A copy with the smallest tolerances is meshed instead (which
    also leaves no fine mesh on the shape itself for the 3D preview to
    reuse); faces that copy can't mesh are meshed from the shape.
    as_read: the shape is already the text round trip (_round_trip) of the faces asked about, none of them blown up, as
    a worker process gets them (cad._tessellated_in_workers): the round trip isn't made again (each one moves a
    surface's axes by a few ulps, and with them the triangles). blown: whether each face is blown up, if known."""
    from OCP.BRep import BRep_Tool
    from OCP.ShapeFix import ShapeFix_ShapeTolerance
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS
    from OCP.BRepTools import BRepTools

    from OCP.BRep import BRep_Builder
    from OCP.TopoDS import TopoDS_Compound

    deflection = max(float(deflection), 1e-7)
    faces = []
    exp = TopExp_Explorer(shape, TopAbs_FACE)
    while exp.More():
        faces.append(TopoDS.Face(exp.Current()))
        exp.Next()
    # a blown-up face is left out of the fine meshing (it would never end),
    # and meshed as it is: coarsely, and its distances from the mesh show
    # what it is
    blown = [face_blown_up(f) for f in faces] if blown is None else list(blown)
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy

    B = BRep_Builder()
    comp = TopoDS_Compound()
    B.MakeCompound(comp)
    for f, b in zip(faces, blown):
        if not b:
            B.Add(comp, f)
    # (read back once, then each face copied on its own, so no edge is shared: meshed with
    # their edges shared at 1e-7, 86 faces of the companion enclosure's merged CAD faces
    # took OpenCASCADE 665 s where one by one they took 10 s, and copied apart 4 s in one
    # call; the distances need no shared edges, see Surface and its _refine. A file round
    # trip per face cost test12 35 s; in memory the copies are the same, 14x quicker)
    copy = TopoDS_Compound()
    B.MakeCompound(copy)
    ex = TopExp_Explorer(comp if as_read else _round_trip(comp), TopAbs_FACE)
    while ex.More():
        B.Add(copy, BRepBuilderAPI_Copy(ex.Current(), True, False).Shape())
        ex.Next()
    ShapeFix_ShapeTolerance().SetTolerance(copy, 1e-7)
    # (edges further off than ``loose`` keep their real distance as
    # tolerance; None leaves every edge at 1e-7, as the build loop needs:
    # loosened there, a worm gear's correct faces looked off the mesh and
    # were rebuilt as patches, 141 -> 273 faces)
    touched = _loosen_far_edges(copy, loose) if loose is not None else set()
    # (the copy holds the faces that aren't blown up, in order)
    kept = [fi for fi, b in enumerate(blown) if not b]
    touched_orig = {kept[k] for k in touched if k < len(kept)}
    meshed = meshguard.mesh(copy, deflection, False, angle, True)
    coarse = {kept[k]: d for k, d in meshed.coarse.items()}
    unmeshed = {kept[k] for k in meshed.unmeshed}
    copied = TopExp_Explorer(copy, TopAbs_FACE)
    retry = []
    retried, nodes = set(), {}      # (faces meshed from the shape itself, and each face's node count: for notes)
    Vs, Fs, ids = [], [], []
    want_uv = notes is not None and notes.get("want_uv", False)
    UVs, meshed_from = [], {}
    base = 0
    for fi, (orig, gone) in enumerate(zip(faces, blown)):
        loc = TopLoc_Location()
        tri = None
        if not gone:
            face = TopoDS.Face(copied.Current())
            copied.Next()
            tri = BRep_Tool.Triangulation_s(face, loc)
        if tri is None or tri.NbTriangles() == 0:
            # mesh the face as it is (at its own tolerance) instead, coarser
            # each time if need be: a face read back from a STEP file has
            # almost no tolerance, and OpenCASCADE can fail to mesh it finely
            # (a missing face would count as a gap the size of the face)
            face = orig
            for k in range(6):
                BRepTools.Clean_s(face)
                again = meshguard.mesh(face, deflection * 4 ** k, False, angle, True)
                tri = BRep_Tool.Triangulation_s(face, loc)
                if tri is not None and tri.NbTriangles() > 0:
                    # (only what the guard had to stop counts: the ordinary retries here, of a
                    # face the mesher gives up on at once, measure as they always have)
                    if again:
                        coarse[fi] = again.coarse.get(0, deflection * 4 ** k)
                    unmeshed.discard(fi)
                    break
            retry.append(face)
            retried.add(fi)
        if tri is not None and tri.NbTriangles() > 0:
            trsf = loc.Transformation()
            n = tri.NbNodes()
            T = None
            if loc.IsIdentity():
                # (with no location, Transformed changes nothing: the same numbers in fewer calls)
                P, T = _read_triangulation(tri)
            else:
                P = np.empty((n, 3))
                for i in range(1, n + 1):
                    p = tri.Node(i).Transformed(trsf)
                    P[i - 1] = (p.X(), p.Y(), p.Z())
            if fi in touched_orig:
                # (meshed at a loose edge's tolerance: back onto the surface,
                # or a worm gear's correct faces looked off the mesh and were
                # rebuilt as patches, 141 -> 273 faces)
                P = _onto_surface(face, P)
            m = tri.NbTriangles()
            if T is None:
                T = np.empty((m, 3), dtype=np.int64)
                for i in range(1, m + 1):
                    a, b, c = tri.Triangle(i).Get()
                    T[i - 1] = (a - 1, b - 1, c - 1)
            if face.Orientation() == TopAbs_REVERSED:
                T = T[:, ::-1]
            if want_uv:
                # (each node's (u, v) on the face it was meshed from, and that face: compare draws its shape points
                # there and evaluates them on the surface. NaN where the triangulation holds none)
                if tri.HasUVNodes():
                    UVs.append(np.array([(tri.UVNode(i).X(), tri.UVNode(i).Y()) for i in range(1, n + 1)]))
                else:
                    UVs.append(np.full((n, 2), np.nan))
                meshed_from[fi] = face
            Vs.append(P)
            Fs.append(T + base)
            ids.append(np.full(m, fi, dtype=np.int64))
            nodes[fi] = n
            base += n
    # (a fine triangulation would stay on the shape, and the 3D preview, or
    # anything else that meshes it, would reuse it)
    for face in retry:
        BRepTools.Clean_s(face)
    if notes is not None:
        notes["coarse"] = coarse
        notes["unmeshed"] = sorted(unmeshed)
        notes["retried"], notes["nodes"], notes["touched"] = retried, nodes, touched_orig
        if want_uv:
            notes["uv"] = np.vstack(UVs) if UVs else np.zeros((0, 2))
            notes["meshed_from"] = meshed_from
    if not Vs:
        return np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int64), np.zeros(0, dtype=np.int64)
    return np.vstack(Vs), np.vstack(Fs), np.concatenate(ids)


def _tessellate_kept(shape, deflection, notes):
    """tessellate(shape, deflection, notes=notes), with each face whose exact key the build rounds' measuring meshed at
    this fineness (cad.JUDGE_TESS) taking those triangles. Each face is meshed as a copy of its own (see tessellate), so
    its triangles don't depend on the other faces of the call; the rest are meshed in one call, as before. The judge
    meshed the finished faces a second time (review 3, finding 3)."""
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    from . import cad

    kept = cad.JUDGE_TESS
    if not kept:
        return tessellate(shape, deflection, notes=notes)
    faces = []
    ex = TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        faces.append(TopoDS.Face(ex.Current()))
        ex.Next()
    keys = [(cad._face_key(f), float(deflection)) for f in faces]
    miss = [i for i, k in enumerate(keys) if k not in kept]
    if len(miss) == len(faces):
        return tessellate(shape, deflection, notes=notes)
    if os.environ.get("EFF_ROUND_LOG") == "1":
        import sys
        print(f"EFF judge: {len(faces) - len(miss)} of {len(faces)} faces' triangles taken from the build rounds",
              file=sys.stderr, flush=True)
    got = {}
    sub = {}
    if miss:
        Vm, Fm, im = tessellate_faces([faces[i] for i in miss], deflection, notes=sub)
        base = 0
        for m, i in enumerate(miss):
            n = sub.get("nodes", {}).get(m)
            if n is None:
                continue
            got[i] = (Vm[base:base + n], Fm[im == m] - base)
            base += n
    notes["coarse"] = {miss[m]: d for m, d in sub.get("coarse", {}).items()}
    notes["unmeshed"] = sorted(miss[m] for m in sub.get("unmeshed", []))
    notes["retried"] = {miss[m] for m in sub.get("retried", set())}
    notes["touched"] = {miss[m] for m in sub.get("touched", set())}
    notes["nodes"] = {}
    Vs, Fs, ids, base = [], [], [], 0
    for i, k in enumerate(keys):
        pt = kept.get(k) if i not in got else got[i]
        if pt is None:
            continue
        P, T = pt
        Vs.append(P)
        Fs.append(T + base)
        ids.append(np.full(len(T), i, dtype=np.int64))
        notes["nodes"][i] = len(P)
        base += len(P)
    if not Vs:
        return np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int64), np.zeros(0, dtype=np.int64)
    return np.vstack(Vs), np.vstack(Fs), np.concatenate(ids)


def tessellate_faces(faces, deflection, angle=0.25, loose=None, notes=None, **kw):
    """Like tessellate, for a list of faces: (V, F, index into ``faces`` of
    each triangle)."""
    from OCP.BRep import BRep_Builder
    from OCP.TopoDS import TopoDS_Compound

    B = BRep_Builder()
    comp = TopoDS_Compound()
    B.MakeCompound(comp)
    for f in faces:
        B.Add(comp, f)
    # a compound keeps its faces in the order they were added
    return tessellate(comp, deflection, angle, loose, notes, **kw)


def _tri_normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    area = np.linalg.norm(n, axis=1)
    return n / np.maximum(area, 1e-300)[:, None], 0.5 * area


def weighted_percentile(x, w, q):
    order = np.argsort(x)
    x, w = x[order], np.maximum(w[order], 0.0)
    cw = np.cumsum(w)
    if cw[-1] <= 0:
        return float(np.percentile(x, q))
    return float(x[min(len(x) - 1, int(np.searchsorted(cw, q / 100.0 * cw[-1])))])


def chord_deflection(N, A, f, g, L, tiny=None):
    """How far a mesh's flat triangles stand off the curved surfaces they
    approximate (the chordal deflection it was tessellated with), from the
    bends between neighbouring triangles ``f`` and ``g`` across edges of
    length ``L``: across a smoothly curved edge with dihedral angle theta
    between triangles of height h, the sagitta is about h * theta / 8.

    Shallow creases are not curvature: where the long facets of a groove
    meet the small triangles of its sloped end, the dihedral angle is large
    but the surface isn't coarsely curved. Counted like curvature, such
    creases made a part faceted to 0.006 mm look like a 0.3 mm
    tessellation. So each edge uses the smaller of its two triangle heights
    (on a curved surface they are alike; where a long facet meets a tiny
    triangle the long one says nothing about curvature), and the
    percentiles are weighted by edge length (a crease often has only a few
    tiny edges).

    Lone creases are not curvature either: a chamfer between two big flat
    faces bends by 30 degrees once, and with the faces' heights its sagitta
    was 0.24 mm on a part meshed to 0.03 mm everywhere else (a toolbox
    bottom), which made it "coarse" and let a freeform face bulge 0.4 mm
    across the chamfer. Curvature goes on: the flat facets on both sides of
    the edge bend again the same way round (_bend_continues).

    Returns (typical, high): the 95th and 99.5th percentiles."""
    return chord_stats(N, A, f, g, L, tiny)[:2]


def chord_stats(N, A, f, g, L, tiny=None):
    """chord_deflection's (typical, high) and the turn of an ordinary chord, in radians: how far the
    normal turns across an edge, at the same 95th percentile by length."""
    th = np.arccos(np.clip((N[f] * N[g]).sum(1), -1, 1))
    smooth = (th > np.radians(1.0)) & (th < np.radians(40.0))
    if tiny is not None:
        smooth &= ~tiny[f] & ~tiny[g]
    smooth &= _bend_continues(N, A, f, g, th, smooth)
    if smooth.sum() < 10:
        return 0.0, 0.0, 0.0
    Ls = np.maximum(L, 1e-30)
    sag = np.minimum(2 * A[f] / Ls, 2 * A[g] / Ls) * th / 8.0
    return (weighted_percentile(sag[smooth], L[smooth], 95),
            weighted_percentile(sag[smooth], L[smooth], 99.5),
            weighted_percentile(th[smooth], L[smooth], 95))


def designed_flats(V, F, N, A, group, n_groups):
    """For each group of triangles, each group flat: is it a designed plane, by the mesh's own showing? Yes unless it reads
    as one facet of something curved, most of its outline bending smoothly (FLAT_BEND) into a neighbour of like area
    (FLAT_LIKE). A coarse curve's strips bend into each other and are alike; a real flat is usually many times wider than
    the strips of the fillet beside it. A lone triangle says nothing, being flat whatever it lies on, and a very small
    group stays out (FLAT_LEAST). Triangles of no group have group -1.

    Checked against the designers' own STEP files. Of 4,052 flat facets on 110 parts that could join a freeform area (2,543
    planes, 1,509 curved), it calls 2,432 planes right, 93 wrong (227 mm2 against 41,394) and 111 planes curved. Of the 112
    big flat pieces MMM's clusters made into freeform cells on 33 parts, all planes, it calls 102 right and none wrong."""
    T = np.asarray(F)
    E = np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1)
    who = np.tile(group, 3)
    tri = np.tile(np.arange(len(T)), 3)
    order = np.lexsort((E[:, 1], E[:, 0]))
    E, who, tri = E[order], who[order], tri[order]
    at = np.nonzero((E[1:] == E[:-1]).all(axis=1) & (who[1:] != who[:-1]) & (who[1:] >= 0) & (who[:-1] >= 0))[0]
    a, b = who[at], who[at + 1]
    length = np.linalg.norm(V[E[at, 0]] - V[E[at, 1]], axis=1)
    bend = np.degrees(np.arccos(np.clip((N[tri[at]] * N[tri[at + 1]]).sum(axis=1), -1, 1)))
    bent = (bend >= FLAT_BEND[0]) & (bend <= FLAT_BEND[1])
    a, b = np.r_[a, b], np.r_[b, a]
    length, bent = np.r_[length, length], np.r_[bent, bent]
    has = group >= 0
    area = np.bincount(group[has], A[has], n_groups)
    count = np.bincount(group[has], minlength=n_groups)
    around = np.bincount(a, length, n_groups)
    smooth = np.bincount(a[bent], length[bent], n_groups)
    size = area[b] / np.maximum(area[a], 1e-30)
    alike = np.zeros(n_groups, dtype=bool)
    alike[a[bent & (size >= 1 / FLAT_LIKE) & (size <= FLAT_LIKE)]] = True
    curved = alike & (smooth >= FLAT_OUTLINE * around)
    return (count >= FLAT_TRIS) & (area >= max(FLAT_LEAST[0], FLAT_LEAST[1] * float(A.sum()))) & ~curved


def _bend_continues(N, A, f, g, th, bent):
    """For each edge between triangles ``f`` and ``g`` (dihedral angle
    ``th``), whether its bend is part of a curve: only where ``bent``, and
    only where the flat facets on both sides (triangles joined across edges
    under FACET_DEG) each bend again, towards another facet, about an axis
    within CONTINUE_DEG of this edge's and the same way round. A coarse
    cylinder's strips bend to the strip before and the strip after; a
    sphere's triangles about axes 60 degrees apart; but a chamfer between
    two flat faces turns once, and the faces beyond it don't go on turning
    (they may bend elsewhere, into a fillet at a corner, about another axis).

    Each bend's axis (n_f x n_g, the turn from f's side to g's) is listed at
    both facets as a turn into them; along a curve the facet before turns
    into f's facet about the same axis, and g's facet turns on into the next
    the same way, which is a turn into g's facet about the opposite axis.
    (An edge's own entries point the opposite way at each end, so they never
    count for themselves.)"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    out = np.zeros(len(f), dtype=bool)
    if not bent.any():
        return out
    nt = len(N)
    flat = th < np.radians(FACET_DEG)
    _, fac = connected_components(coo_matrix((np.ones(int(flat.sum()), dtype=np.int8), (f[flat], g[flat])),
                                             shape=(nt, nt)), directed=False)
    FN = np.zeros((fac.max() + 1, 3))
    np.add.at(FN, fac, N * np.asarray(A, float)[:, None])
    FN /= np.maximum(np.linalg.norm(FN, axis=1), 1e-30)[:, None]
    e = np.nonzero(bent & (fac[f] != fac[g]))[0]
    if not len(e):
        return out
    u = np.cross(N[f[e]], N[g[e]])
    u /= np.maximum(np.linalg.norm(u, axis=1), 1e-30)[:, None]
    p, q = fac[f[e]], fac[g[e]]
    # each facet's turns as angles in its own plane
    ref = np.where(np.abs(FN[:, :1]) < 0.9, [[1.0, 0.0, 0.0]], [[0.0, 1.0, 0.0]])
    e1 = np.cross(FN, ref)
    e1 /= np.maximum(np.linalg.norm(e1, axis=1), 1e-30)[:, None]
    e2 = np.cross(FN, e1)
    two_pi = 2 * np.pi

    def angle(at, axis):
        return np.mod(np.arctan2((axis * e2[at]).sum(1), (axis * e1[at]).sum(1)), two_pi)

    # turns into each facet: p -> q (axis u) into q, q -> p (axis -u) into p
    at = np.r_[q, p]
    key = np.sort(at * 8.0 + angle(at, np.r_[u, -u]))
    half = np.radians(CONTINUE_DEG)

    def any_within(fc, axis):
        phi = angle(fc, axis)
        base = fc * 8.0
        n = np.zeros(len(fc), dtype=np.int64)
        none = np.full(len(fc), 7.0)     # (an empty window: past every angle, short of the next facet)
        wrap_lo, wrap_hi = phi - half < 0, phi + half > two_pi
        for lo, hi in ((np.maximum(phi - half, 0.0), np.minimum(phi + half, two_pi)),
                       (np.where(wrap_lo, phi - half + two_pi, none), np.where(wrap_lo, two_pi, none)),
                       (np.where(wrap_hi, 0.0, none), np.where(wrap_hi, phi + half - two_pi, none))):
            n += np.searchsorted(key, base + hi, side="right") - np.searchsorted(key, base + lo, side="left")
        return n > 0

    # (a single triangle says nothing: on a triangulated sphere or blob its turns run
    # about its three edges, as far apart as its corners are sharp, 90 degrees at a
    # quad's split; only flat facets of two triangles or more, a quad or a flat face,
    # can show that the bend stops. cad_hollow_sphere's cavity lost 28% of its bends
    # and its deflection fell 0.042 -> 0.034, leaving six of its long triangles off it)
    single = np.bincount(fac)[:FN.shape[0]] < 2
    out[e] = (single[p] | any_within(p, u)) & (single[q] | any_within(q, -u))
    return out


def mesh_deflection(V, F):
    """chord_deflection of a triangle list (vertices at the same position
    are joined first)."""
    if len(F) < 2:
        return 0.0, 0.0
    W = _welded(V, F)
    e = np.stack([W[:, [0, 1]], W[:, [1, 2]], W[:, [2, 0]]], axis=1).reshape(-1, 2)
    e.sort(axis=1)
    key = e[:, 0].astype(np.int64) * (int(W.max()) + 1) + e[:, 1]
    order = np.argsort(key, kind="stable")
    ks = key[order]
    # edges with exactly two triangles
    same = ks[1:] == ks[:-1]
    lone = np.ones(len(same), dtype=bool)
    lone[1:] &= ~same[:-1]
    lone[:-1] &= ~same[1:]
    pair = same & lone
    a, b = order[:-1][pair], order[1:][pair]
    N, A = _tri_normals(V, F)
    L = np.linalg.norm(V[F.reshape(-1)[a]] - V[F[a // 3, (a % 3 + 1) % 3]], axis=1)
    ext = float(np.linalg.norm(V.max(0) - V.min(0)))
    return chord_deflection(N, A, a // 3, b // 3, L, tiny=A < 1e-10 * ext ** 2)


def local_deflection(V, F):
    """How far a true curved surface may stand off each of the mesh's flat
    triangles, from the bends across its edges to smoothly curved
    neighbours. A spot where the shape is further from
    the mesh than this (and than the tolerance) is a real miss, not the
    mesh's own coarseness: a coarse sphere's big pole triangles may stand
    0.2 mm off, a CAD export's fine fillet triangles only 0.01 mm."""
    out = np.zeros(len(F))
    if len(F) < 2:
        return out
    W = _welded(V, F)
    e = np.stack([W[:, [0, 1]], W[:, [1, 2]], W[:, [2, 0]]], axis=1).reshape(-1, 2)
    e.sort(axis=1)
    key = e[:, 0].astype(np.int64) * (int(W.max()) + 1) + e[:, 1]
    order = np.argsort(key, kind="stable")
    ks = key[order]
    same = ks[1:] == ks[:-1]
    lone = np.ones(len(same), dtype=bool)
    lone[1:] &= ~same[:-1]
    lone[:-1] &= ~same[1:]
    pair = same & lone
    a, b = order[:-1][pair], order[1:][pair]
    f, g = a // 3, b // 3
    N, A = _tri_normals(V, F)
    th = np.arccos(np.clip((N[f] * N[g]).sum(1), -1.0, 1.0))
    bent = (th > np.radians(1.0)) & (th < np.radians(40.0))
    # (a lone crease is no coarseness either: see chord_deflection)
    bent &= _bend_continues(N, A, f, g, th, bent)
    th = np.where(bent, th, 0.0)
    # a flat triangle's centre stands off a curve bending by th along it by
    # about its longest edge * th / 6 (more than an edge's sagitta)
    T = V[F]
    Lmax = np.linalg.norm(T - np.roll(T, -1, axis=1), axis=2).max(1)
    np.maximum.at(out, f, Lmax[f] * th / 6.0)
    np.maximum.at(out, g, Lmax[g] * th / 6.0)
    return out


def mesh_noise(V, F, n_v=5000, cap=40, sharp_deg=40.0, seed=0):
    """How far the mesh's vertices scatter around the smooth surface they
    lie on (the noise of a 3D scan). Each of up to ``n_v`` vertices is
    compared with a quadric fitted through its neighbours up to two edges
    away (the vertex itself left out), so curvature doesn't count; vertices
    within two edges of a sharp or open edge are skipped, so edges and small
    features (a groove, a rib) don't count either. Returns the median; 0
    when too few vertices qualify (a part made of flat faces and sharp edges
    has nothing to measure, and isn't a scan)."""
    import scipy.sparse as sp

    if len(F) < 2:
        return 0.0
    W = _welded(V, F)
    nv = int(W.max()) + 1
    P = np.zeros((nv, 3))
    P[W.reshape(-1)] = V[F.reshape(-1)]
    N, _ = _tri_normals(V, F)
    adj = _edge_neighbours(W)
    sharp = np.zeros(nv, dtype=bool)
    cos_s = np.cos(np.radians(sharp_deg))
    for j in range(3):
        g = adj[:, j]
        bad = (g < 0) | ((N * N[np.maximum(g, 0)]).sum(1) < cos_s)
        sharp[W[bad, j]] = True
        sharp[W[bad, (j + 1) % 3]] = True
    e = np.concatenate([W[:, [0, 1]], W[:, [1, 2]], W[:, [2, 0]]])
    A1 = sp.coo_matrix((np.ones(len(e), np.float32), (e[:, 0], e[:, 1])), shape=(nv, nv)).tocsr()
    A1 = ((A1 + A1.T) > 0).astype(np.float32)
    A2 = ((A1 + A1 @ A1) > 0).astype(np.float32).tocsr()
    near_sharp = (A2 @ sharp.astype(np.float32)) > 0
    cand = np.nonzero(~near_sharp)[0]
    if len(cand) < 50:
        return 0.0
    rng = np.random.default_rng(seed)
    pick = rng.choice(cand, min(n_v, len(cand)), replace=False)
    rows = A2[pick].tocoo()
    r, c = rows.row, rows.col
    keep = c != pick[r]
    r, c = r[keep], c[keep]
    # at most ``cap`` neighbours each, picked at random
    order = np.lexsort((rng.random(len(r)), r))
    r, c = r[order], c[order]
    start = np.searchsorted(r, np.arange(len(pick)))
    rank = np.arange(len(r)) - start[r]
    sel = rank < cap
    r, c, rank = r[sel], c[sel], rank[sel]
    m = len(pick)
    X = np.zeros((m, cap, 3))
    mask = np.zeros((m, cap))
    X[r, rank] = P[c]
    mask[r, rank] = 1.0
    cnt = mask.sum(1)
    ok = cnt >= 8
    X, mask, cnt, pv = X[ok], mask[ok], cnt[ok], P[pick[ok]]
    if not len(X):
        return 0.0
    cen = (X * mask[..., None]).sum(1) / cnt[:, None]
    D = (X - cen[:, None]) * mask[..., None]
    _, U = np.linalg.eigh(np.einsum("mki,mkj->mij", D, D))
    loc = np.einsum("mki,mij->mkj", D, U)  # (normal, tangent, tangent)
    z, x, y = loc[..., 0], loc[..., 1], loc[..., 2]
    sc = np.sqrt((mask * (x * x + y * y)).sum(1) / cnt)[:, None] + 1e-30
    x, y = x / sc, y / sc
    Mq = np.stack([x * x, x * y, y * y, x, y, np.ones_like(x)], axis=2) * mask[..., None]
    AtA = np.einsum("mki,mkj->mij", Mq, Mq) + 1e-9 * np.eye(6)
    coef = np.linalg.solve(AtA, np.einsum("mki,mk->mi", Mq, z)[..., None])[..., 0]
    q = np.einsum("mi,mij->mj", pv - cen, U)
    qx, qy = q[:, 1] / sc[:, 0], q[:, 2] / sc[:, 0]
    zq = (np.stack([qx * qx, qx * qy, qy * qy, qx, qy, np.ones_like(qx)], axis=1) * coef).sum(1)
    return float(np.median(np.abs(q[:, 0] - zq)))


def thin_share(V, F, noise, k=4.0):
    """The share of the surface made of triangles thinner than ``k`` times
    the noise: their directions are mostly noise (a scan re-meshed into
    slivers can have whole patches of them, some flipped over)."""
    if noise <= 0 or len(F) == 0:
        return 0.0
    _, A = _tri_normals(V, F)
    T = V[F]
    L = np.linalg.norm(T - np.roll(T, -1, axis=1), axis=2).max(1)
    h = 2 * A / np.maximum(L, 1e-30)
    return float(A[h < k * noise].sum() / max(A.sum(), 1e-30))


def sample(V, F, n, rng):
    """About n points spread evenly (by area) over the triangles: (points,
    triangle of each point)."""
    _, area = _tri_normals(V, F)
    tot = area.sum()
    if tot <= 0 or len(F) == 0:
        return np.zeros((0, 3)), np.zeros(0, dtype=np.int64)
    counts = rng.poisson(area / tot * n)
    tri = np.repeat(np.arange(len(F)), counts)
    r1 = np.sqrt(rng.random(len(tri)))
    r2 = rng.random(len(tri))
    A, B, C = V[F[tri, 0]], V[F[tri, 1]], V[F[tri, 2]]
    P = (1 - r1)[:, None] * A + (r1 * (1 - r2))[:, None] * B + (r1 * r2)[:, None] * C
    return P, tri


def sample_on_faces(V, F, n, rng, UV, owner, meshed_from, floor_out=None):
    """sample(V, F, n, rng), the same draw (the same calls on rng, so the same triangles and weights), with each point
    then put on its face's own surface: the triangle's corners' (u, v) mixed by the same weights and evaluated on the
    face the triangulation was made from (DESIGN_JUDGE_SURFACE). A triangle stands in for its face only to within the
    mesher's sag, which can be far rougher than asked: 00000817's B-spline face, meshed at 0.011 mm, had triangle
    middles 0.62 mm off it, and a judge sampling them read 0.044 where the face stood 0.427 mm off the mesh (the same
    face, read back from its STEP file, meshed differently and showed it). Points of a face whose triangulation holds
    no (u, v), or whose evaluation fails, keep their place on the triangle. Every face gets at least FACE_MIN_POINTS; those
    extra points weigh a small face far above its share of the surface, so they serve maxima (a face's worst point, the
    face rule) and not shares: ``floor_out``, a list if given, receives a mask of them, which compare leaves out of its
    percentiles and wrong-way shares (a 0.1 mm notch of 0.06 mm2 on a 10 mm box, at 200 points a face, moved the 99.9th
    percentile past its limit). Returns (points, triangle of each point,
    whether each point was put on its surface)."""
    from OCP.BRepAdaptor import BRepAdaptor_Surface

    _, area = _tri_normals(V, F)
    tot = area.sum()
    if tot <= 0 or len(F) == 0:
        return np.zeros((0, 3)), np.zeros(0, dtype=np.int64), np.zeros(0, dtype=bool)
    counts = rng.poisson(area / tot * n)
    base_counts = counts.copy()
    # (every face at least FACE_MIN_POINTS, the extra spread over its own triangles by area)
    have = np.bincount(owner, weights=counts, minlength=int(owner.max()) + 1)
    for fi in np.nonzero(have < FACE_MIN_POINTS)[0]:
        k = np.nonzero(owner == fi)[0]
        a = area[k]
        if not len(k) or a.sum() <= 0:
            continue
        extra = rng.choice(k, int(FACE_MIN_POINTS - have[fi]), p=a / a.sum())
        counts = counts + np.bincount(extra, minlength=len(F))
    tri = np.repeat(np.arange(len(F)), counts)
    if floor_out is not None:
        # (per triangle, its first base_counts points are the draw by area, the rest the floor's)
        start = np.repeat(np.cumsum(counts) - counts, counts)
        floor_out.append(np.arange(len(tri)) - start >= np.repeat(base_counts, counts))
    r1 = np.sqrt(rng.random(len(tri)))
    r2 = rng.random(len(tri))
    placed = np.zeros(len(tri), dtype=bool)
    wa, wb, wc = 1 - r1, r1 * (1 - r2), r1 * r2
    A, B, C = V[F[tri, 0]], V[F[tri, 1]], V[F[tri, 2]]
    P = wa[:, None] * A + wb[:, None] * B + wc[:, None] * C
    uv = wa[:, None] * UV[F[tri, 0]] + wb[:, None] * UV[F[tri, 1]] + wc[:, None] * UV[F[tri, 2]]
    fid = owner[tri]
    for fi in np.unique(fid):
        face = meshed_from.get(int(fi))
        k = np.nonzero((fid == fi) & np.isfinite(uv).all(axis=1))[0]
        if face is None or not len(k):
            continue
        try:
            s = BRepAdaptor_Surface(face)       # (with the face's location, as its triangulation's nodes)
            for i in k:
                P[i] = s.Value(float(uv[i, 0]), float(uv[i, 1])).Coord()
                placed[i] = True
        except Exception as fault:
            faults.caught(fault)
    return P, tri, placed


def point_triangle_distance(P, A, B, C):
    """Exact distance from each point to its triangle (all arrays (n, 3)),
    after Ericson, Real-Time Collision Detection 5.1.5. Returns (distance,
    closest point)."""
    ab, ac, ap = B - A, C - A, P - A
    d1 = np.einsum("ij,ij->i", ab, ap)
    d2 = np.einsum("ij,ij->i", ac, ap)
    bp = P - B
    d3 = np.einsum("ij,ij->i", ab, bp)
    d4 = np.einsum("ij,ij->i", ac, bp)
    cp = P - C
    d5 = np.einsum("ij,ij->i", ab, cp)
    d6 = np.einsum("ij,ij->i", ac, cp)
    va = d3 * d6 - d5 * d4
    vb = d5 * d2 - d1 * d6
    vc = d1 * d4 - d3 * d2
    denom = va + vb + vc
    with np.errstate(divide="ignore", invalid="ignore"):
        v = vb / denom
        w = vc / denom
    with np.errstate(invalid="ignore"):
        Q = A + v[:, None] * ab + w[:, None] * ac  # inside the face
    # the regions outside, in the order of the reference algorithm (later
    # ones are only used where the earlier ones didn't apply)
    done = np.zeros(len(P), dtype=bool)

    def put(mask, X):
        m = mask & ~done
        Q[m] = X[m]
        done[m] = True

    put((d1 <= 0) & (d2 <= 0), A)
    put((d3 >= 0) & (d4 <= d3), B)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = d1 / (d1 - d3)
    put((vc <= 0) & (d1 >= 0) & (d3 <= 0), A + t[:, None] * ab)
    put((d6 >= 0) & (d5 <= d6), C)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = d2 / (d2 - d6)
    put((vb <= 0) & (d2 >= 0) & (d6 <= 0), A + t[:, None] * ac)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (d4 - d3) / ((d4 - d3) + (d5 - d6))
    put((va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0), B + t[:, None] * (C - B))
    # squashed triangles (a line or a point): the nearest point on their edges
    cross = np.linalg.norm(np.cross(ab, ac), axis=1)
    scale = np.maximum(np.einsum("ij,ij->i", ab, ab), np.einsum("ij,ij->i", ac, ac))
    bad = ~np.isfinite(Q).all(axis=1) | (cross <= 1e-12 * np.maximum(scale, 1e-300))
    if bad.any():
        p, a, b, c = P[bad], A[bad], B[bad], C[bad]
        best_d = np.full(len(p), np.inf)
        best_q = np.zeros_like(p)
        for s, e in ((a, b), (b, c), (c, a)):
            q = _closest_on_segment(p, s, e)
            dd = np.linalg.norm(p - q, axis=1)
            m = dd < best_d
            best_d[m] = dd[m]
            best_q[m] = q[m]
        Q[bad] = best_q
    return np.linalg.norm(P - Q, axis=1), Q


def _closest_on_segment(P, S, E):
    d = E - S
    ll = np.einsum("ij,ij->i", d, d)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.einsum("ij,ij->i", P - S, d) / ll
    t = np.where(ll > 0, np.clip(t, 0.0, 1.0), 0.0)
    return S + t[:, None] * d


class Surface:
    """A triangle surface that answers "how far is this point from you, and
    which way do you face there"."""

    workers = -1    # threads a query uses: every core, unless a caller asking thousands of small questions knows better

    def __init__(self, V, F, spacing, rng, max_samples=3_000_000):
        self.V, self.F = V, F
        self.normals, area = _tri_normals(V, F)
        tot = float(area.sum())
        n = int(min(max_samples, max(len(F) * 2, tot / max(spacing, 1e-12) ** 2)))
        P, tri = sample(V, F, n, rng)
        # every triangle has at least its centre, so none is missed
        cen = V[F].mean(axis=1)
        self.points = np.vstack([cen, P])
        self.tri = np.concatenate([np.arange(len(F)), tri])
        self.tree = cKDTree(self.points)
        self.area = tot
        # faces of a tessellated shape each have their own copy of the
        # vertices on their edges: merge them so neighbours across an edge
        # of the shape are found too
        self.adj = _edge_neighbours(_welded(V, F))
        self.spacing = float(spacing)
        self._pc = None

    def nearest(self, P, k=8, chunk=100_000, exact_above=0.0):
        """Exact distance from each point to the surface, and the triangle
        it is nearest to.

        First a quick guess: the triangles of the nearest sample points and
        their neighbours (near a corner the nearest samples can all lie on
        other triangles than the thin wedge the point is on). The guess can
        miss: next to long, thin triangles (a cylinder meshed in strips) it
        made a point 0.016 mm from the shape look 0.18 mm away. So then
        every triangle that could be closer than the guess is measured too
        (see _refine), which makes the result exact. Only for points the
        guess puts further than ``exact_above`` away: closer ones are off
        by less than that at most."""
        if _NEAREST_LOG:
            _nearest_count(self, P)
        if _NEAREST_SPLIT and len(P) >= NEAREST_SPLIT_MIN and self.workers != 1 and _main_process():
            # (EFF_NEAREST_SPLIT: each point's answer depends on that point alone, so the points are shared out among
            # threads, each with its own slice and one thread of its own for the tree's query; the numbers are the
            # same. The tree's query was already on every core; the triangle distances and the choice of the nearest
            # were on one. Third efficiency review's owner question, idle cores: obj_2_REAR, 120,000 points 2.14 >
            # 0.69 s on 8 threads, distances and triangles identical)
            from concurrent.futures import ThreadPoolExecutor
            cuts = np.linspace(0, len(P), NEAREST_THREADS + 1).astype(np.int64)
            with ThreadPoolExecutor(NEAREST_THREADS) as ex:
                parts = list(ex.map(lambda ab: self._nearest_one(P[ab[0]:ab[1]], k, chunk, exact_above, 1),
                                    [(int(cuts[i]), int(cuts[i + 1])) for i in range(NEAREST_THREADS)]))
            return np.concatenate([q[0] for q in parts]), np.concatenate([q[1] for q in parts])
        if _NEAREST_SMALL and len(P) < NEAREST_SMALL_MAX:
            # (EFF_NEAREST_SMALL: a small call's tree queries on one thread. Started on every core, the threads cost more
            # than the work: the thread search asks 2,757 calls of about 690 points on obj_2_REAR, 138 ms a call against
            # 37 on one thread, the same answers)
            return self._nearest_one(P, k, chunk, exact_above, 1)
        return self._nearest_one(P, k, chunk, exact_above, self.workers)

    def _nearest_one(self, P, k, chunk, exact_above, query_workers):
        """nearest's work on these points, the tree's query on query_workers threads"""
        dist = np.empty(len(P))
        tri = np.empty(len(P), dtype=np.int64)
        V, F = self.V, self.F
        for s in range(0, len(P), chunk):
            Q = P[s:s + chunk]
            _, idx = self.tree.query(Q, k=min(k, len(self.points)), workers=query_workers)
            idx = np.atleast_2d(idx)
            if idx.shape[0] != len(Q):
                idx = idx.T
            near = self.tri[idx]  # (m, k)
            nb = self.adj[near[:, :3]].reshape(len(Q), -1)
            cand = np.concatenate([near, np.where(nb >= 0, nb, near[:, :1])], axis=1)
            # each (point, triangle) pair once: the nearest samples are
            # mostly on the same few triangles
            cand.sort(axis=1)
            keep = np.ones(cand.shape, dtype=bool)
            keep[:, 1:] = cand[:, 1:] != cand[:, :-1]
            pi = np.nonzero(keep)[0]
            c = cand[keep]
            d, _ = point_triangle_distance(Q[pi], V[F[c, 0]], V[F[c, 1]], V[F[c, 2]])
            # the smallest distance of each point (rows are in order)
            order = np.lexsort((d, pi))
            first = np.ones(len(order), dtype=bool)
            first[1:] = pi[order][1:] != pi[order][:-1]
            best = order[first]
            dist[s:s + chunk] = d[best]
            tri[s:s + chunk] = c[best]
        far = np.nonzero(dist > exact_above)[0]
        if len(far):
            d, t = dist[far], tri[far]
            self._refine(P[far], d, t, query_workers=query_workers if _NEAREST_SMALL else -1)
            dist[far], tri[far] = d, t
        return dist, tri

    def _pieces(self):
        """The triangles cut into small pieces (see _subdivide), for the
        exact search: (KD-tree of the pieces' centres, their corners, the
        triangle each came from, the largest centre-to-corner distance)."""
        if self._pc is None:
            with _PIECES_LOCK:      # (EFF_NEAREST_SPLIT: threads may ask at once; the pieces are made once)
                if self._pc is None:
                    self._pc = self._make_pieces()
        return self._pc

    def _make_pieces(self):
        """the pieces _pieces keeps (made once)"""
        area = float(self.area)
        # pieces about as big as the sample spacing, but not more than
        # about a million of them
        r_max = max(self.spacing, np.sqrt(area / 1e6), 1e-12)
        A, B, C, parent = _subdivide(self.V, self.F, r_max)
        cen = (A + B + C) / 3.0
        R = np.sqrt(np.max([((X - cen) ** 2).sum(1) for X in (A, B, C)], axis=0)) if len(cen) else np.zeros(0)
        return (cKDTree(cen), A, B, C, parent, float(R.max()) if len(R) else 0.0)

    def _refine(self, P, dist, tri, max_pairs=4_000_000, query_workers=-1):
        """Makes the distances exact. A triangle closer to a point than the
        distance found so far has a piece within that distance of the point,
        so that piece's centre is within the distance plus the piece's size:
        all those pieces are measured."""
        import itertools

        if not len(P) or not len(self.F):
            return
        tree, A, B, C, parent, rp = self._pieces()
        r = dist + rp * (1 + 1e-9) + 1e-12
        counts = tree.query_ball_point(P, r, return_length=True, workers=query_workers)
        cum = np.cumsum(counts)
        start = 0
        while start < len(P):
            # points in runs of at most max_pairs candidate pairs
            before = cum[start - 1] if start else 0
            end = min(len(P), max(start + 1, int(np.searchsorted(cum, before + max_pairs, side="right"))))
            if end - start == 1 and counts[start] > max_pairs:
                start = end  # (a point far from everything: the first answer stays)
                continue
            res = tree.query_ball_point(P[start:end], r[start:end], return_sorted=False, workers=query_workers)
            lens = np.fromiter((len(x) for x in res), dtype=np.int64, count=len(res))
            if lens.sum():
                k = np.fromiter(itertools.chain.from_iterable(res), dtype=np.int64, count=int(lens.sum()))
                pi = np.repeat(np.arange(start, end), lens)
                d, _ = point_triangle_distance(P[pi], A[k], B[k], C[k])
                closer = d < dist[pi]
                if closer.any():
                    pi, k, d = pi[closer], k[closer], d[closer]
                    order = np.lexsort((d, pi))
                    first = np.ones(len(order), dtype=bool)
                    first[1:] = pi[order][1:] != pi[order][:-1]
                    best = order[first]
                    dist[pi[best]] = d[best]
                    tri[pi[best]] = parent[k[best]]
            start = end


def _subdivide(V, F, r_max):
    """The triangles, each cut in two across its longest edge until no
    piece reaches further than r_max from its centre: (corners A, B, C of
    the pieces, the triangle each piece came from). The pieces cover
    exactly the triangles, so the nearest piece is the nearest triangle."""
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    parent = np.arange(len(F))
    out = []
    for _ in range(64):
        cen = (A + B + C) / 3.0
        R2 = np.max([((X - cen) ** 2).sum(1) for X in (A, B, C)], axis=0) if len(cen) else np.zeros(0)
        big = R2 > r_max * r_max
        out.append((A[~big], B[~big], C[~big], parent[~big]))
        if not big.any():
            break
        a, b, c, p = A[big], B[big], C[big], parent[big]
        e = np.argmax([((a - b) ** 2).sum(1), ((b - c) ** 2).sum(1), ((c - a) ** 2).sum(1)], axis=0)[:, None]
        # the longest edge as a2-b2
        a2 = np.where(e == 0, a, np.where(e == 1, b, c))
        b2 = np.where(e == 0, b, np.where(e == 1, c, a))
        c2 = np.where(e == 0, c, np.where(e == 1, a, b))
        m = 0.5 * (a2 + b2)
        A, B, C, parent = np.vstack([a2, m]), np.vstack([m, b2]), np.vstack([c2, c2]), np.concatenate([p, p])
    else:
        out.append((A, B, C, parent))
    return tuple(np.concatenate([o[i] for o in out]) for i in range(4))


class Verdict:
    """How a converted shape compares with its mesh, in a form the pipeline
    can rank and the app can show."""

    # a conversion follows the mesh when 99% of the surface (both ways) is
    # within P99_K tolerances, 99.9% within P999_K (so a small spot can't be
    # far off: a flap or a dent shows even when it is small), and almost none
    # of it faces the wrong way
    P99_K = 3.0
    P999_K = 8.0
    WRONG_WAY_MAX = 0.005
    # a spot further from the mesh than this many times what the mesh's own
    # coarseness there explains (see local_deflection) is too small to move
    # the percentiles but may be a real miss (a notch, a rounded-off tip):
    # the verdict is then uncertain, so the finer check and the other
    # method run. On the test models good results stay below 2.6; a 0.3 mm
    # notch measured 4.7.
    LOCAL_K = 3.5

    # within this share of a limit (either side), a verdict is uncertain
    MARGIN = 0.25
    # below this certainty, a second, finer check decides
    RECHECK_BELOW = 0.5

    def __init__(self, r, tol):
        self.r = r
        self.tol = tol
        self.rechecked = False
        self.certainty, self.doubt = 1.0, ""
        if r.get("unknown"):
            # the comparison itself failed: neither good nor bad
            self.ok, self.score = True, -3.0
            self.certainty, self.doubt = 0.0, "it couldn't be compared with the mesh"
            return
        if r.get("empty"):
            self.ok, self.score = False, -1e9
            return
        p99 = max(r["to_shape"]["p99"], r["to_mesh"]["p99"]) / tol
        p999 = max(r["to_shape"].get("p999", 0.0), r["to_mesh"].get("p999", 0.0)) / tol
        ww = max(r["wrong_way"], r["wrong_way_shape"])
        self.ok = p99 <= self.P99_K and p999 <= self.P999_K and ww <= self.WRONG_WAY_MAX
        # higher is better: tight fit, no far-off spots, few points facing
        # the wrong way
        self.local = float(r.get("local_max", 0.0))
        self.score = -p99 - 0.25 * p999 - 200.0 * ww - 0.25 * max(0.0, self.local - self.LOCAL_K)
        self.certainty, self.doubt = self._certainty(p99, p999, ww)
        # What the comparison stands on. A face measured coarser than asked may look further
        # off than it is; a face with no triangles at all was measured only from the mesh's
        # side, so what it adds that the mesh hasn't isn't seen, and a face the mesher can't
        # finish at any fineness is a defect a CAD program may trip on too.
        if r.get("unmeshed_faces"):
            self.ok = False
            self.certainty, self.doubt = 0.0, f"{r['unmeshed_faces']} face(s) couldn't be meshed to measure them"
        elif r.get("coarse_faces") and self.certainty > 0.4:
            self.certainty, self.doubt = 0.4, f"{r['coarse_faces']} face(s) could only be measured coarsely"
        # (DESIGN_VERDICT_FACE, mark only: a face standing off the mesh past FACE_OFF_LIMIT makes the saved result poor,
        # and the app is told which face. ok, which picks the method, stays as it was: answering one face by trying
        # whole-part methods is the fallback the owner ruled out; mending a face is the build's job)
        self.face_off = r.get("face_off") if VERDICT_FACE else None
        self.face_poor = bool(self.face_off and self.face_off["distance"] > FACE_OFF_LIMIT)

    def face_words(self, unit="mm"):
        """The face that makes the result poor, in words for the app's user, or ""."""
        if not getattr(self, "face_poor", False):
            return ""
        f = self.face_off
        at = ", ".join(f"{x:.1f}" for x in f["at"])
        kind = {"bsplinesurface": "freeform (B-spline)", "surfaceofrevolution": "revolved", "surfaceofextrusion": "extruded",
                "offsetsurface": "offset", "beziersurface": "freeform (Bezier)", "othersurface": "curved"}.get(f["kind"], f["kind"])
        return (f"a {kind} face of {f['area']:.2f} {unit}2 stands {f['distance']:.2f} {unit} off the mesh near "
                f"({at}), more than {FACE_OFF_LIMIT:g} {unit}")

    def _certainty(self, p99, p999, ww):
        """How sure the verdict is (0 to 1), and why not (in words)."""
        r = self.r
        # how far each measure is from its limit, as a share of the limit
        margin = min(abs(p99 - self.P99_K) / self.P99_K, abs(p999 - self.P999_K) / self.P999_K,
                     abs(ww - self.WRONG_WAY_MAX) / self.WRONG_WAY_MAX)
        c, doubt = min(1.0, margin / self.MARGIN), "it is close to the limit"
        # a scan's own surface is uncertain
        if r.get("mesh_kind") == "scan" and c > 0.7:
            c, doubt = 0.7, "the mesh is noisy"
        # the two ways of counting wrong-facing points disagree (on a scan
        # they always do: its noise-tilted triangles are lone points)
        elif r.get("wrong_way_points", 0.0) > self.WRONG_WAY_MAX >= ww and c > 0.4:
            c, doubt = 0.4, "some spots face another way than the mesh, but only scattered ones"
        if self.local > self.LOCAL_K and c > 0.4:
            c, doubt = 0.4, "one small spot is further from the mesh than the rest"
        return c, doubt

    def summary(self, unit="mm"):
        r = self.r
        if r.get("unknown"):
            return "it couldn't be compared with the mesh"
        if r.get("empty"):
            return "the shape has no surface to compare with the mesh"
        within = 100.0 * r["within2"]
        out = (f"{within:.1f}% of the surface is within {2 * self.tol:.2g} {unit} of the mesh; "
               f"largest gap {r['worst_distance']:.2g} {unit}")
        if getattr(self, "face_poor", False):
            out += "; " + self.face_words(unit)
        ww = max(r.get("wrong_way", 0.0), r.get("wrong_way_shape", 0.0))
        if ww > self.WRONG_WAY_MAX:
            # (a failure by direction, which the distances don't show)
            out += (f"; {100 * ww:.1f}% of it faces the wrong way, so the shape is inside out" if ww > 0.5 else
                    f"; {100 * ww:.1f}% of it faces another way than the mesh (dents, wrinkles or flipped faces)")
        return out

    def as_dict(self):
        r = self.r
        if r.get("empty") or r.get("unknown"):
            return {"ok": bool(self.ok), "empty": True}
        return {
            "ok": bool(self.ok),
            "tolerance": self.tol,
            "within": r["within"],
            "within2": r["within2"],
            "p99": max(r["to_shape"]["p99"], r["to_mesh"]["p99"]),
            "max": r["worst_distance"],
            "worst": r["worst"],
            "wrong_way": max(r["wrong_way"], r["wrong_way_shape"]),
            "mesh_kind": r.get("mesh_kind", "clean"),
            "certainty": round(float(self.certainty), 3),
            "local_max": round(self.local, 3),
            "rechecked": bool(self.rechecked),
        } if not VERDICT_FACE else self._with_face({
            "ok": bool(self.ok) and not self.face_poor,
            "tolerance": self.tol,
            "within": r["within"],
            "within2": r["within2"],
            "p99": max(r["to_shape"]["p99"], r["to_mesh"]["p99"]),
            "max": r["worst_distance"],
            "worst": r["worst"],
            "wrong_way": max(r["wrong_way"], r["wrong_way_shape"]),
            "mesh_kind": r.get("mesh_kind", "clean"),
            "certainty": round(float(self.certainty), 3),
            "local_max": round(self.local, 3),
            "rechecked": bool(self.rechecked),
        })

    def _with_face(self, out):
        """as_dict's fields with the face rule's (DESIGN_VERDICT_FACE): the worst face off the mesh, chords apart, and
        whether it makes the result poor."""
        f = self.face_off
        out["face_poor"] = bool(self.face_poor)
        out["face_off"] = None if f is None else {k: (round(v, 4) if isinstance(v, float) else v) for k, v in f.items()}
        if self.face_poor:
            out["face_words"] = self.face_words()
        return out


def judge(shape, shells, tol, n_points=None, recheck=True, on_recheck=None):
    """Verdict for a converted shape against the mesh shells (objects with
    V and F) it was made from.

    When the verdict is uncertain (see Verdict._certainty), a second check
    decides: three times as many points, other ones, and the shape cut into
    finer triangles. ``on_recheck(reason)`` is called first, so the user
    can be told why it takes longer."""
    meshes = [(s.V, s.F) for s in shells]
    r = compare(shape, meshes, tol, n_points=n_points)
    r.pop("points", None)
    v = Verdict(r, max(float(r.get("allow", tol)), 1e-9))
    if not recheck or r.get("empty") or v.certainty >= Verdict.RECHECK_BELOW:
        return v
    if on_recheck is not None:
        on_recheck(v.doubt)
    n = int(min(3 * r.get("n_points", 50_000), 450_000))
    r2 = compare(shape, meshes, tol, n_points=n, seed=1, fine=True)
    r2.pop("points", None)
    v2 = Verdict(r2, max(float(r2.get("allow", tol)), 1e-9))
    v2.rechecked = True
    return v2


def _welded(V, F):
    """F with vertices at the same position merged."""
    if len(V) == 0:
        return F
    scale = max(float(np.abs(V).max()), 1e-12)
    _, inv = np.unique(np.round(V / scale, 10), axis=0, return_inverse=True)
    return inv.reshape(-1)[F]


def _edge_neighbours(F):
    """For each triangle, the triangles across its three edges (-1: none;
    with more than two triangles on an edge, one of them)."""
    n = len(F)
    if n == 0:
        return np.zeros((0, 3), dtype=np.int64)
    e = np.stack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], axis=1).reshape(-1, 2)
    e.sort(axis=1)
    key = e[:, 0].astype(np.int64) * (int(F.max()) + 1) + e[:, 1]
    order = np.argsort(key, kind="stable")
    ks = key[order]
    out = np.full(3 * n, -1, dtype=np.int64)
    same = ks[1:] == ks[:-1]
    a, b = order[:-1][same], order[1:][same]
    out[a] = b // 3
    out[b] = a // 3
    return out.reshape(n, 3)


_MESH_CACHE = {}


def mesh_surface(V, F):
    """The mesh as a Surface, its smoothed normals and the sample spacing,
    kept for the next call with the same mesh (every candidate of a body
    is compared with the same mesh)."""
    import hashlib

    h = hashlib.blake2b(digest_size=16)
    h.update(np.ascontiguousarray(V).tobytes())
    h.update(np.ascontiguousarray(F).tobytes())
    key = h.hexdigest()
    hit = _MESH_CACHE.get(key)
    if hit is not None:
        return hit
    area = _tri_normals(V, F)[1]
    # reference points on each surface for the nearest-triangle search (the
    # distances themselves are exact); more for detailed meshes
    n_ref = np.clip(4 * len(F), 1e5, 5e5)
    spacing = float(np.sqrt(area.sum() / n_ref))
    M = Surface(V, F, spacing, np.random.default_rng(1))
    # the mesh's directions, smoothed over neighbouring triangles (not
    # across sharp edges): a scan's noisy triangles point every which way,
    # but a smooth surface through them is what a conversion should give
    MN = smoothed_normals(M.normals, area, M.adj)
    # what kind of mesh it is (see mesh_kind)
    M.deflection = mesh_deflection(V, F)[0]
    M.noise = mesh_noise(V, F)
    M.thin = thin_share(V, F, M.noise)
    T = V[F]
    M.edge = float(np.median(np.linalg.norm(T - np.roll(T, -1, axis=1), axis=2).max(1))) if len(F) else 0.0
    M.local_dev = local_deflection(V, F)
    _MESH_CACHE.clear()  # one mesh at a time (they can be big)
    _MESH_CACHE[key] = (M, MN, spacing)
    return M, MN, spacing


def smoothed_normals(N, A, adj, iters=3, keep_deg=30.0):
    """Triangle normals averaged with their neighbours' (by area), a few
    times over; neighbours across a sharp edge (more than ``keep_deg``
    apart) are left out, so edges stay sharp."""
    cos_keep = np.cos(np.radians(keep_deg))
    for _ in range(iters):
        acc = N * A[:, None]
        for j in range(3):
            nb = adj[:, j]
            nbs = np.maximum(nb, 0)
            use = (nb >= 0) & ((N[nbs] * N).sum(1) >= cos_keep)
            acc[use] += N[nbs[use]] * A[nbs[use], None]
        N = acc / np.maximum(np.linalg.norm(acc, axis=1), 1e-300)[:, None]
    return N


def _angle_deg(a, b):
    return np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", a, b), -1.0, 1.0)))


def mesh_kind(M, tol):
    """Which rules a mesh is judged by:

    clean   a CAD export or a sculpt: the checks as they are.
    coarse  a true curve stands off the mesh's flat triangles by up to its
            chordal deflection (an OpenSCAD 16-gon, a low-detail export),
            so the tolerance grows to that.
    scan    noisy: a smooth surface through the noise is right, so the
            tolerance grows to the noise; and where the mesh is made of
            triangles thinner than the noise, their directions are noise
            too, so only patches facing the wrong way count, not lone
            points (see _coherent)."""
    if M.noise > 0.5 * tol or M.thin > Verdict.WRONG_WAY_MAX:
        return "scan"
    if M.deflection > tol:
        return "coarse"
    return "clean"


def _coherent(P, flags, rho, k=48):
    """flags of points that most points within rho of them share: lone
    flagged points (noise) drop out, patches (a real wrinkle) stay."""
    if not flags.any():
        return flags
    tree = cKDTree(P)
    _, idx = tree.query(P[flags], k=min(k, len(P)), distance_upper_bound=rho, workers=-1)
    idx = np.atleast_2d(idx)
    valid = idx < len(P)
    hit = np.where(valid, flags[np.minimum(idx, len(P) - 1)], False)
    out = np.zeros_like(flags)
    out[np.nonzero(flags)[0]] = hit.sum(1) > 0.5 * valid.sum(1)
    return out


# at most this many points over the limit are measured again exactly
# (a few milliseconds each)
FLAT_BEND = (0.05, 30.0)  # degrees: a bend between flat groups that reads as curvature (designed_flats)
FLAT_LIKE = 3.0     # a neighbour within this factor of a group's area, either way, is of like size
FLAT_OUTLINE = 0.5  # share of a group's outline that must bend smoothly for it to read as a facet of a curve
FLAT_TRIS = 2       # triangles at least in a designed plane
FLAT_LEAST = (0.25, 2e-5)   # mm2, and share of the mesh's area: smaller flat groups aren't asked
EXACT_CAP = 2000


def exact_distances(shape, X):
    """Distances from points ``X`` to the shape's faces, worked out on the
    faces themselves rather than on triangles, and each point's nearest
    point on them: (d, nearest)."""
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    from OCP.gp import gp_Pnt

    faces, lo, hi = [], [], []
    exp = TopExp_Explorer(shape, TopAbs_FACE)
    while exp.More():
        f = TopoDS.Face(exp.Current())
        box = Bnd_Box()
        BRepBndLib.Add_s(f, box)
        if not box.IsVoid():
            faces.append(f)
            lo.append(box.CornerMin().Coord())
            hi.append(box.CornerMax().Coord())
        exp.Next()
    X = np.asarray(X, dtype=float)
    d = np.full(len(X), np.inf)
    near = X.copy()
    if not faces:
        return d, near
    lo, hi = np.array(lo), np.array(hi)
    for k, x in enumerate(X):
        # faces in order of their boxes' distance, until no box is nearer
        # than the best face so far
        gap = np.linalg.norm(np.maximum(0.0, np.maximum(lo - x, x - hi)), axis=1)
        v = BRepBuilderAPI_MakeVertex(gp_Pnt(*x)).Vertex()
        for i in np.argsort(gap):
            if gap[i] >= d[k]:
                break
            ext = BRepExtrema_DistShapeShape(v, faces[i])
            if ext.IsDone() and ext.NbSolution() and ext.Value() < d[k]:
                d[k] = ext.Value()
                near[k] = ext.PointOnShape2(1).Coord()
    return d, near


class _Faces:
    """The shape's faces, in the order tessellate numbers them, for laying
    points onto their own face's surface."""

    def __init__(self, shape):
        from OCP.TopAbs import TopAbs_FACE
        from OCP.TopExp import TopExp_Explorer
        from OCP.TopoDS import TopoDS

        self.faces = []
        exp = TopExp_Explorer(shape, TopAbs_FACE)
        while exp.More():
            self.faces.append(TopoDS.Face(exp.Current()))
            exp.Next()
        self._onto = {}

    def project(self, fids, X, prec):
        """Each point laid onto the surface of its face ``fids[i]``: the
        points there and the surface's outward directions."""
        from OCP.BRep import BRep_Tool
        from OCP.GeomLProp import GeomLProp_SLProps
        from OCP.ShapeAnalysis import ShapeAnalysis_Surface
        from OCP.TopAbs import TopAbs_REVERSED
        from OCP.gp import gp_Pnt

        on = np.array(X, dtype=float)
        N = np.zeros_like(on)
        for i, (fi, x) in enumerate(zip(fids, X)):
            if fi not in self._onto:
                f = self.faces[fi]
                self._onto[fi] = (ShapeAnalysis_Surface(BRep_Tool.Surface_s(f)),
                                  -1.0 if f.Orientation() == TopAbs_REVERSED else 1.0)
            onto, sign = self._onto[fi]
            uv = onto.ValueOfUV(gp_Pnt(*map(float, x)), prec)
            props = GeomLProp_SLProps(onto.Surface(), uv.X(), uv.Y(), 1, 1e-9)
            on[i] = props.Value().Coord()
            if props.IsNormalDefined():
                N[i] = np.array(props.Normal().Coord()) * sign
        return on, N


    def on_face(self, fids, X, prec):
        """Each point's nearest point on its own face ``fids[i]``, inside the face's outline, and the surface's outward
        direction there. OpenCascade's mesher can spill past a face's outline, and a point out there laid onto the
        untrimmed surface stays out there: Side 40x40's r 35 wall, whose triangles stray 6.4 mm while the face itself is
        0.016 mm from the mesh, sent the whole part to 3,430 flat faces. A face that really leaves the mesh is as far off here."""
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
        from OCP.BRepExtrema import BRepExtrema_DistShapeShape
        from OCP.gp import gp_Pnt

        on = np.array(X, dtype=float)
        for i, (fi, x) in enumerate(zip(fids, X)):
            ds = BRepExtrema_DistShapeShape(BRepBuilderAPI_MakeVertex(gp_Pnt(*map(float, x))).Vertex(), self.faces[fi])
            if ds.IsDone() and ds.NbSolution() > 0:
                on[i] = ds.PointOnShape2(1).Coord()
        return on, self.project(fids, on, prec)[1]


def _face_off(faces, owner, Q, qtri, d, MV, MF, SV, SF, limit=None):
    """The face standing farthest off the mesh where the mesh's chords don't explain it (DESIGN_VERDICT_FACE), or None
    when none stands farther than ``limit`` (FACE_OFF_LIMIT). ``Q`` are the shape's points on their faces' surfaces,
    ``d`` their distances to the mesh. A far point is the mesh's chord when it lies within half the longest side of its
    nearest chord triangle, a mesh triangle near the face with all three corners on the face's surface (within
    FACE_CHORD_ON): a true round on a coarse mesh stands off its flat triangles by their sag, and is right. The same
    test the dense column applies (profile/dense/gate_column.py), so the verdict and the gates' column agree.
    The chord triangles are looked for within the box of the face's samples and its tessellation's nodes together:
    either alone falls short of the face (00001051's pentagon hole: the samples stopped short of its ends, the coarse
    tessellation's nodes of its sides), losing the chords there, and the hole read 0.47 mm.
    Returns {face, kind, area, at, distance, points} for the worst face."""
    import trimesh
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    limit = FACE_OFF_LIMIT if limit is None else limit
    fid = owner[qtri]
    far = d > limit
    if not far.any():
        return None
    best = None
    for fi in np.unique(fid[far]):
        mine = np.nonzero(fid == fi)[0]
        fp = mine[far[mine]]
        own = np.vstack([SV[np.unique(SF[owner == fi])], Q[mine]])
        lo, hi = own.min(0) - 0.01, own.max(0) + 0.01
        cand = np.nonzero(((MV[MF] >= lo) & (MV[MF] <= hi)).all(axis=(1, 2)))[0]
        chord = np.zeros(len(fp), dtype=bool)
        if len(cand):
            vs = np.unique(MF[cand])
            laid, _ = faces.project([int(fi)] * len(vs), MV[vs], 0.01 * FACE_CHORD_ON)
            on = np.zeros(len(MV), dtype=bool)
            on[vs] = np.linalg.norm(laid - MV[vs], axis=1) <= FACE_CHORD_ON
            ct = cand[on[MF[cand]].all(axis=1)]
            if len(ct):
                sub = trimesh.Trimesh(MV, MF[ct], process=False)
                _, dc, nt = trimesh.proximity.closest_point(sub, Q[fp])
                T = MV[MF[ct[nt]]]
                chord = np.abs(dc) <= 0.5 * np.linalg.norm(T - np.roll(T, -1, axis=1), axis=2).max(axis=1)
        left = fp[~chord]
        if not len(left):
            continue
        k = left[int(np.argmax(d[left]))]
        if best is None or d[k] > best["distance"]:
            f = faces.faces[int(fi)]
            g = GProp_GProps()
            BRepGProp.SurfaceProperties_s(f, g)
            best = {"face": int(fi), "kind": str(BRepAdaptor_Surface(f).GetType()).split("_")[-1].lower(),
                    "area": float(g.Mass()), "at": [float(x) for x in Q[k]], "distance": float(d[k]),
                    "points": int(len(left))}
    return best


def _chords_let_off(faces, fids, tris, d, MV, MF, allow, tol):
    """A far point whose mesh triangle has all three corners on its face's own simple surface is the mesh's chord, not the
    face's error: a mesh is a polyhedron inscribed in the design, its corners on the true surfaces and its sides cutting across
    them. cad.py's fit check has held this since 2026-11-04; this check did not, and judged each point only against the bends
    of the mesh round it, which a lone strip doesn't count as coarseness (_bend_continues). ABC 00000293: four fillets of
    radius 0.254 mm, each meshed as one flat strip across 103 degrees. The CAD result held the designer's own tori (the same
    radii to 1e-6 mm), every mesh corner within 0.011 mm of it, and stood 0.1 mm off the strips' middles: 99% within 0.064
    against a limit of 0.06, and the whole part went to 155 smooth patches. Only planes, cylinders, cones, spheres and tori: a
    freeform face can really bulge between corners. Only up to half the triangle's longest side, the most a chord of that
    length stands off any curve it spans. ``fids[i]`` is point i's face, ``tris[i]`` its mesh triangle. Alters d in place;
    returns how many points were let off."""
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Cone, GeomAbs_Cylinder, GeomAbs_Plane, GeomAbs_Sphere, GeomAbs_Torus

    far = np.nonzero(d > allow)[0]
    if not len(far):
        return 0
    T = MV[MF[tris[far]]]
    longest = np.linalg.norm(T - np.roll(T, -1, axis=1), axis=2).max(axis=1)
    far = far[d[far] <= 0.5 * longest]
    simple = (GeomAbs_Plane, GeomAbs_Cylinder, GeomAbs_Cone, GeomAbs_Sphere, GeomAbs_Torus)
    kinds, let, on = {}, 0, {}
    for i in far:
        fi, t = int(fids[i]), int(tris[i])
        if fi not in kinds:
            kinds[fi] = BRepAdaptor_Surface(faces.faces[fi]).GetType() in simple
        if not kinds[fi]:
            continue
        if (fi, t) not in on:
            X = MV[MF[t]]
            laid, _ = faces.project([fi] * 3, X, 0.01 * tol)
            on[(fi, t)] = bool(np.linalg.norm(laid - X, axis=1).max() <= tol)
        if on[(fi, t)]:
            d[i] = 0.0
            let += 1
    return let


def compare(shape, meshes, tol, n_points=None, seed=0, fine=False):
    """Compares a converted shape with the mesh pieces it came from
    (``meshes``: list of (V, F) with outward-facing triangles).

    Returns a dict:
      to_shape: distances from mesh points to the shape (p50, p99, max)
      to_mesh: distances from shape points to the mesh (p99, max)
      within: share of the mesh surface within ``allow`` of the shape
      wrong_way: share of the mesh surface whose direction differs from
          the shape's by more than WRONG_WAY_DEG
      worst: a point where the shape is furthest from the mesh
      allow: the tolerance the shape is judged by: ``tol``, or more for a
          coarse mesh (a true curve stands off its flat triangles by up to
          the mesh's own chordal deflection) or a noisy one (see mesh_kind)
      mesh_kind: clean, coarse or scan

    ``fine`` cuts the shape into finer triangles (a second check, when a
    result is close to a limit).
    """
    rng = np.random.default_rng(seed)
    if n_points is None:
        # enough points for the 99.9th percentile to mean something, more
        # for detailed meshes
        n_points = int(np.clip(30 * sum(len(F) for _, F in meshes), 30_000, 150_000))
    MV = np.vstack([V for V, _ in meshes])
    off = np.cumsum([0] + [len(V) for V, _ in meshes[:-1]])
    MF = np.vstack([F + o for (_, F), o in zip(meshes, off)])
    diag = float(np.linalg.norm(MV.max(0) - MV.min(0))) if len(MV) else 1.0
    tol = max(float(tol), 1e-9)
    M, MN, spacing = mesh_surface(MV, MF)
    kind = mesh_kind(M, tol)
    allow = max(tol, M.deflection, M.noise)
    notes = {}
    # (every edge at the smallest tolerance, as in the fit check: OpenCASCADE meshes a face no finer than its edges' tolerance,
    # so one edge 4 tolerances off a big freeform face, given that as its tolerance, coarsened the whole face. On a turtle's shell
    # that was 24,836 triangles against 137,216, 92% of the mesh within twice the tolerance against a true 99.8%, and the
    # part went to 6,132 flat faces instead of 151. The endless meshing that loosening was for is meshguard's to stop now.)
    handed = None
    # (DESIGN_JUDGE_SURFACE: the shape is meshed here, keeping its (u, v); the build round's handed points and kept
    # triangles carry none, and were drawn on the triangles)
    if os.environ.get("EFF_JUDGE_HAND") == "1" and seed == 0 and not fine and not JUDGE_SURFACE:
        from . import cad
        handed = cad.handed(shape, MV, MF, tol)
    if handed is not None:
        # (the last round measured these very faces against this mesh: its triangles, points and distances stand)
        SV, SF, owner, S = handed["SV"], handed["SF"], handed["owner"], handed["S"]
        P, ptri, d_ms, stri = handed["P"], handed["pt"], handed["dp"].copy(), handed["dp_tri"]
        notes = {"coarse": {}, "unmeshed": []}
    else:
        if JUDGE_SURFACE:
            notes["want_uv"] = True
            SV, SF, owner = tessellate(shape, tol * (0.125 if fine else 0.25), notes=notes)
        elif os.environ.get("EFF_JUDGE_TESS") == "1":
            SV, SF, owner = _tessellate_kept(shape, tol * (0.125 if fine else 0.25), notes)
        else:
            SV, SF, owner = tessellate(shape, tol * (0.125 if fine else 0.25), notes=notes)
        if len(SF) == 0:
            return {"empty": True}
        S = Surface(SV, SF, spacing, rng)
        # mesh -> shape: distances and directions
        P, ptri = sample(MV, MF, n_points, rng)
        # (distances under half the tolerance needn't be exact: they count as
        # close either way)
        d_ms, stri = S.nearest(P, exact_above=0.5 * allow)
    # The shape's triangles stand in for its faces, and OpenCASCADE's can
    # leave part of a face uncovered (a printed mount's cylinder came out
    # a third covered): a mesh point there is far from the triangles but
    # on the face. Points over the limit are measured again to the faces
    # themselves, which decides.
    over = np.argsort(-d_ms)[:EXACT_CAP]
    over = over[d_ms[over] > allow]
    missed = np.zeros(len(P), dtype=bool)
    if len(over):
        exact, _ = exact_distances(shape, P[over])
        missed[over] = exact < d_ms[over] - 0.5 * allow
        d_ms[over] = np.minimum(d_ms[over], exact)
    ang = _angle_deg(MN[ptri], S.normals[stri])
    # (the direction of a triangle on the far side of a hole says nothing)
    ang[missed] = 0.0
    # OpenCASCADE's triangles can also cut straight across a curved face
    # while it reports no error (on a printed mount, triangles 4 mm long
    # stood 0.6 mm inside a cylinder), so their directions are off and so
    # is a sample of the shape taken on them. Points that would count
    # against the shape take their direction from the face's own surface.
    faces = _Faces(shape)
    prec = 0.01 * allow
    turn = np.where((ang > WRONG_WAY_DEG) & ~missed)[0][: 5 * EXACT_CAP]
    if len(turn):
        _, N = faces.project(owner[stri[turn]], P[turn], prec)
        ok = np.linalg.norm(N, axis=1) > 0.5
        ang[turn[ok]] = _angle_deg(MN[ptri[turn[ok]]], N[ok])
    # shape -> mesh
    if handed is not None:
        Q, qtri, d_sm, mtri = handed["Q"], handed["qt"], handed["dq"].copy(), handed["dq_tri"].copy()
        share = np.ones(len(Q), dtype=bool)
    elif JUDGE_SURFACE and "uv" in notes and len(notes["uv"]) == len(SV):
        fl = []
        Q, qtri, placed = sample_on_faces(SV, SF, n_points, rng, notes["uv"], owner, notes["meshed_from"], floor_out=fl)
        share = ~fl[0]         # (the floor's extra points count for maxima, not shares)
        d_sm, mtri = M.nearest(Q, exact_above=0.5 * allow)
    else:
        Q, qtri = sample(SV, SF, n_points, rng)
        d_sm, mtri = M.nearest(Q, exact_above=0.5 * allow)
        placed = None
        share = np.ones(len(Q), dtype=bool)
    SN = S.normals[qtri]
    # a sample over the limit that isn't on its face (it lies on such a
    # triangle, or past the face's outline) is laid onto it and measured from there
    over = np.argsort(-d_sm)[:EXACT_CAP]
    over = over[d_sm[over] > allow]
    if placed is not None:
        # (DESIGN_JUDGE_SURFACE: a point put on its face's surface inside the triangulation's (u, v) is on the face
        # already. Laying it on again by the nearest point on the face (BRepExtrema) can move it off: on 00000817's
        # in-memory B-spline face that search missed the point's own foot and moved 90 of 170 far points up to
        # 2.1 mm, onto the outline, close to the mesh; the same face read back moved 14)
        over = over[~placed[over]]
    if len(over):
        on, N = faces.on_face(owner[qtri[over]], Q[over], prec)
        off = (np.linalg.norm(on - Q[over], axis=1) > 0.5 * allow) & (np.linalg.norm(N, axis=1) > 0.5)
        if off.any():
            moved = over[off]
            Q = Q.copy()
            SN = SN.copy()
            Q[moved], SN[moved] = on[off], N[off]
            d_sm[moved], mtri[moved] = M.nearest(Q[moved], exact_above=0.0)
    ang_sm = _angle_deg(SN, MN[mtri])
    turn = np.where(ang_sm > WRONG_WAY_DEG)[0][: 5 * EXACT_CAP]
    if len(turn):
        _, N = faces.project(owner[qtri[turn]], Q[turn], prec)
        ok = np.linalg.norm(N, axis=1) > 0.5
        ang_sm[turn[ok]] = _angle_deg(N[ok], MN[mtri[turn[ok]]])
    # (DESIGN_VERDICT_FACE: the face standing farthest off the mesh where no chord explains it, from the shape's points
    # on its faces' own surfaces, before the let-off below changes their distances)
    face_off = (_face_off(faces, owner, Q, qtri, d_sm, MV, MF, SV, SF)
                if VERDICT_FACE and placed is not None else None)
    chords = 0
    if CHORD_JUDGE:
        chords = (_chords_let_off(faces, owner[qtri], mtri, d_sm, MV, MF, allow, tol)
                  + _chords_let_off(faces, owner[stri], ptri, d_ms, MV, MF, allow, tol))
    # a direction that is off only because the point lies right at a sharp
    # edge (its nearest point is on the neighbouring face) doesn't count
    near_edge = d_ms > 0.5 * allow
    wrong = (ang > WRONG_WAY_DEG) & ~(near_edge & (d_ms < 2 * allow))
    wrong_sm = (ang_sm > WRONG_WAY_DEG) & (d_sm < 2 * allow)
    # Two ways of counting, each blind to something: every point that
    # faces the wrong way (lone points sit at sharp edges, where the nearest
    # point of the shape is on the neighbouring face, or on noise-tilted
    # triangles), or only patches about a triangle across (a wrinkle, a
    # dent, a saw-tooth). Patches decide; when the two disagree the verdict
    # is uncertain (see Verdict._certainty).
    raw_ww = max(float(np.mean(wrong)), float(np.mean(wrong_sm[share]))) if len(P) else 0.0
    step = np.sqrt(M.area / max(len(P), 1))
    rho = float(np.clip(M.edge, 2.5 * step, 6.0 * step))
    wrong = _coherent(P, wrong, rho)
    wrong_sm = _coherent(Q, wrong_sm, rho)
    # each spot judged against the mesh's own coarseness there
    loc_ms = d_ms / np.maximum(allow, M.local_dev[ptri])
    loc_sm = d_sm / np.maximum(allow, M.local_dev[mtri])
    local_max = float(max(loc_ms.max() if len(loc_ms) else 0.0, loc_sm.max() if len(loc_sm) else 0.0))
    # The percentiles too judge each point against the coarseness of the mesh where it is, as the
    # tolerance grows to a whole coarse mesh's deflection (mesh_kind): a true curve stands off a
    # big flat triangle by that triangle's own sag. On Solar Panel Bracket Large a cylinder through
    # the corners of two 30 mm2 triangles, mesh corners on it to 0.01 mm, stood 0.12 mm off their
    # middles, 1.5% of the body beyond twice the tolerance, at the limit by chance: any small change
    # sent the whole body to flat facets (511 faces, or 1,520). 3.5 times the coarseness is still
    # a miss (local_max, LOCAL_K).
    eq_ms = loc_ms * allow
    eq_sm = loc_sm * allow
    k = int(np.argmax(d_ms)) if len(d_ms) else 0
    k2 = int(np.argmax(d_sm)) if len(d_sm) else 0
    worst, worst_d = (P[k], float(d_ms[k])) if d_ms[k] >= d_sm[k2] else (Q[k2], float(d_sm[k2]))
    return {
        "empty": False,
        "coarse_faces": len(notes["coarse"]),
        "unmeshed_faces": len(notes["unmeshed"]),
        "tol": tol,
        "allow": allow,
        "mesh_kind": kind,
        "noise": M.noise,
        "deflection": M.deflection,
        "n_points": int(len(P)),
        "diag": diag,
        "to_shape": {"p50": float(np.median(d_ms)), "p99": float(np.percentile(eq_ms, 99)),
                     "p999": float(np.percentile(eq_ms, 99.9)), "max": float(d_ms.max())},
        "to_mesh": {"p99": float(np.percentile(eq_sm[share], 99)), "p999": float(np.percentile(eq_sm[share], 99.9)),
                    "max": float(d_sm.max())},
        "within": float(np.mean(d_ms <= allow)),
        "within2": float(np.mean(np.maximum(d_ms, 0) <= 2 * allow)),
        "wrong_way": float(np.mean(wrong)),
        "wrong_way_shape": float(np.mean(wrong_sm[share])),
        "wrong_way_points": raw_ww,
        "local_max": local_max,
        "chords": int(chords),
        "face_off": face_off,
        "worst": [float(x) for x in worst],
        "worst_distance": worst_d,
        "points": {"mesh": P, "mesh_dist": d_ms, "mesh_angle": ang, "mesh_tri": ptri,
                   "shape": Q, "shape_dist": d_sm, "shape_mesh_tri": mtri},
    }
