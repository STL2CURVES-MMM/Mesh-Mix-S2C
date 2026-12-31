# Changed 2026-12-23: _closest answers big calls over judge_pool's workers inside a judge()
# call, each point by this module's own _closest_raw, so the card is the same field for field; nothing else changes.
# Changed 2026-12-24: the chord rule's cause distances
# (inscribed_left) are worked out ahead over judge_pool's workers by one code (_Faces.distance), on faces each worker reads from
# the STEP as the judge read it (read_as), and its cause searches run
# after the chord loop in their original order, with the same charging and counts, so the card is the same field for field.
"""The benchmark's judge: one scorecard for a STEP made from a mesh, the same for every program. It recognises nothing in
the mesh. The card holds three things:

- Facts about the file (2026-12-11): whether it reads back; whether it is a valid, single, closed
  solid; its volume against the mesh's (OCC's integration and a tessellation's, with second looks where those go astray:
  what the mesh encloses by ray counting, Enclosure, after its winding is made to agree, agree_winding; true_rays and
  second_volume where a solid's faces don't close); its faces and edges; how long the judge took. Our faces by kind and
  the flat triangles left in the solid, shell count, file size, the mesh's triangles and facing, and the judge's
  times stay too.
- Rule 1, deviation from the mesh, one rule with no recognition (rule1): the mesh's corners are held to the strict limit
  (STRICT_FLOOR times the file's floor, precision.of_mesh: what its writing can state, and never below OpenCascade's
  resolution, Precision::Confusion in the frame; the card says which set it), edge corners (on a crease of
  the mesh) apart from interior ones, each reported as the share within the limit, and median, p99 and max in file
  units, in multiples of the limit and as shares of the part's size. Points between corners, and points on the solid,
  are shown the same way beside the depth the mesh's own triangles imply there (chordal_sag: the turn of the normals
  across each triangle's edges times its height over 8), with no share within. Mesh points that aren't surface a correct solid has (walls inside the part, hairline cracks' walls, tiny
  voids) are left out only where they are also inside the solid, and the card says how many. Only the corners decide
  'close'. The judge fits nothing between corners: points between them, and points on the solid, are
  shown with the depth their triangles imply beside them, as plain numbers, not judged. The solid is also swept face by
  face inside each trim (face_sweep, the card's face_sweep): the largest distance to the mesh over a stated grid, which
  sees what any tessellation misses (a B-spline of test part 8's bulges 0.118 off its own triangles meshed at 0.001), with
  the worst face and its kind, the distance past its triangles' depth and any face left unmeasured; shown, not judged,
  until it is decided how the verdict reads it.
- Rule 2, only when the designer's STEP is given (designer): the designer's faces against ours, matched by where they
  lie: each designer face's points go to our nearest face, each of ours to the nearest designer face; a pair that
  holds each other's points is one to one, and its kinds and parameters are compared. Nothing is read from the mesh.

Every length is measured in one frame: the part scaled by a power of two (exactly: the STEP's length units are rewritten,
every number of the file kept as written, and the mesh's coordinates are multiplied) so that its diagonal lies in FRAME,
and divided back for the card. OpenCascade's reader, mesher and extrema work at absolute precisions (1e-7 and 1e-9 in the
units they are given), and trimesh at its own (tol.zero 1e-12); in the frame they act alike at every power-of-two scale,
so the card is the same there by construction. Every fixed length of ours is a share
of the diagonal, so another band gives the same card up to OpenCascade's own precision.

verdict() gives sound (the file facts) and, for the readers that need one mark, close: rule 1's interior corners,
between-corner points and solid -> mesh points all within the strict limit at CLOSE_SHARE (picked).
(A copy of compare/bench/judge.py, the benchmark's own, plus verdict(): keep them the same.)

usage: python -m mms2c.judge MESH STEP OUT.json [--designer DESIGNER.step]      (trimesh + cadquery-ocp)"""
import json
import math
import os
import re
import sys
import tempfile
import time

import numpy as np
import trimesh
from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Surface, BRepAdaptor_Curve, BRepAdaptor_Curve2d
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex, BRepBuilderAPI_Transform
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepExtrema import BRepExtrema_DistShapeShape, BRepExtrema_IsInFace, BRepExtrema_SupportType
from OCP.BRepGProp import BRepGProp
from OCP.BRepTools import BRepTools, BRepTools_WireExplorer
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box
from OCP.GeomAbs import (GeomAbs_BezierSurface, GeomAbs_BSplineSurface, GeomAbs_Cone, GeomAbs_Cylinder,
                         GeomAbs_OffsetSurface, GeomAbs_Plane, GeomAbs_Sphere, GeomAbs_SurfaceOfExtrusion,
                         GeomAbs_SurfaceOfRevolution, GeomAbs_Torus)
from OCP.GeomAPI import GeomAPI_ProjectPointOnSurf
from OCP.GeomLProp import GeomLProp_SLProps
from OCP.collections import IndexedMap_TopoDS_Shape_TopTools_ShapeMapHasher
from OCP.GProp import GProp_GProps
from OCP.gp import gp_Pnt, gp_Pnt2d, gp_Trsf
from OCP.IFSelect import IFSelect_RetDone
from OCP.IntTools import IntTools_FClass2d
from OCP.Interface import Interface_Static
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_IN, TopAbs_ON, TopAbs_REVERSED, TopAbs_SHELL, TopAbs_SOLID, TopAbs_VERTEX, TopAbs_WIRE
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS

# Every length below is set from the part's diagonal in the frame (_set_lengths); the values written here are those of a
# part 100 across, for reading only.
DEFLECTION = 0.002   # tessellation for the distances and the tessellated volume (DEFLECTION_SHARE)
GOOD_VOLUME = 0.01   # share of the mesh's volume the solid may differ by (picked)
RAYS = 512           # rays a side across the part for the enclosed volume (Enclosure)
CELLS = 128          # cells a side of the xy grid the rays look up triangles in
VOID_SHARE = 1e-3    # share of its body's volume under which a cavity is a tiny void (picked: as small as
                     # the engines drop: mmm/brep.make_solid_checked max_void_fraction)
ENCLOSED_TOL = 0.003 # share of the volume by which the rays' figure may differ from the exact one
                     # (their method error) before the mesh counts as enclosing less than its triangles
CRACK = 0.05         # a mesh corner with the part this far off on both sides is on a crack's wall (CRACK_SHARE_OF_SIZE)
CRACK_SHARE = 0.02   # share of the corners from which those walls are left out of mesh -> solid (picked)
SAMPLES = 20000      # points each way (5,000 on meshes over BIG triangles)
BIG = 300_000
CORNER_INTO = 0.25   # share of the way from a mesh corner to its triangle's centre at which the corner's inside-wall test is made
JUDGE_VERSION = "2026-12-15a rules (the cause counts its own tests, apart from the chord budget; 12-14e: a cause is never more than its point's own distance, and its search is held to a budget per face; triangle and sample points at their face's own (u, v) inside the trim; edge_corners shown; 12-14d: a point the chord rule never tests keeps its whole distance as its cause; 12-14c: beside chord_left the size of its cause, chord_left_cause and chord_cause_max; 12-14b: vertex tolerances and open face outlines shown; 12-14: edge tolerances and the adaptive volume shown, with a flag where it parts from the triangles past their bound; 12-13f: the chord rule takes an approximate edge at the reach its tolerance gives, across the edge only, and shows the largest reach used and where; its element the smallest part of the nearest triangle as near as the triangle; 12-13e: the chord rule on the sweep: what the mesh's chords can't account for, beside the depth column, shown not judged; 12-13d: the sweep also at every face's own tessellation corners and triangle centres, and faces left bare named; 12-13c: a per-face sweep inside each trim on the card beside sampled_max, its trim test IntTools_FClass2d for every use, BRepClass having erred; 12-13b: the solid-to-mesh sample kept inside each face's trim, its largest value named sampled_max beside the sample's size; 12-12d: a fail the bound straddles is unsure too; 12-12 + the volume from the solid's own triangles with their bound, unmeasured where a face has none, an unsure one looked at again at finer angles to the budget or the part's floor; faces left bare named by BRepMesh's status; valid only with a solid): file facts, rule 1 (corners at the strict limit, never below the measuring resolution; points between shown beside their triangles' depth, not judged), rule 2 (designer STEP); one power-of-two frame"   # on every card: cards of different versions aren't comparable (compare.py)
STRICT_FLOOR = 8     # the strict limit, in multiples of the file's floor (picked: planes' corners group alike from 4 to 16 x
                     # floor at x1 and x1000)
CLOSE_SHARE = 0.99   # share of rule 1's points that must lie within their allowance for verdict()'s close (picked)
FRAME = (64.0, 128.0)  # the frame's band for the part's diagonal (picked: OpenCascade's 1e-7 is then about 1e-9 of the part, as
                     # for a part saved in millimetres; any band gives the same card up to OpenCascade's own precision)
MATCH_SHARE = 0.9    # rule 2: share of a face's points that must go to one face of the other file for the two to be a pair (picked)
FACE_POINTS = 12     # rule 2: the fewest points each designer face is measured by
OVERLAY_SHARE = 0.01   # rule 2: the designer's median gap to the mesh, a share of the part's size, past which it is not the
                       # mesh's shape and nothing is paired (picked: an aligned designer sits within its file's precision,
                       # about 1e-5 of the size; test part 16's differential STEP, which isn't its mesh, 0.37)
OVERLAY_POINTS = 64    # rule 2: designer points the overlay is measured by exactly, when the mesh's corners can't settle it
NO_OVERLAY = "the designer does not overlay the mesh"


def judge_version():
    """The card's judge_version (compare.py refuses to compare cards whose versions differ)."""
    return JUDGE_VERSION


RETRIES = ((0.01, 0.2), (0.05, 0.5), (0.2, 0.8))   # coarser tessellations for faces BRepMesh gave up on (RETRIES_SHARE)
COVERED = 0.98       # a face whose triangles cover less of its area than this gets exact checks
COVERED_SLACK = 1e-4 # area the triangles may fall short of COVERED by (COVERED_SLACK_SHARE)
BOUNDARY_EPS = 1e-4  # of the part's size, how far on_boundary nudges a corner either way
BOUNDARY_FLOOR = 1.0 # mm: on_boundary nudges at least as for a part this size. Kept for the engine, which calls
                     # Enclosure.on_boundary itself (mmm/fidelity.py buried_points): dropping it changes the engine's
                     # buried-wall test on parts under one unit across, an engine change of its own. The judge calls it
                     # in the frame, where a part is 37 to 128 across, so it never binds there
# The shares of the diagonal each length above is set from (picked: each equal to the old fixed value on a 100-unit part)
DEFLECTION_SHARE = 2e-5                    # DEFLECTION
RETRIES_SHARE = (1e-4, 5e-4, 2e-3)         # RETRIES' linear deflections
CRACK_SHARE_OF_SIZE = 5e-4                 # CRACK
TRUE_SEAM_SHARE = 2.5e-3                   # TRUE_SEAM
COVERED_SLACK_SHARE = 1e-8                 # x diagonal^2, COVERED_SLACK
READ_CEILING_SHARE = 1e-2  # of the diagonal: the most tolerance OCC's STEP reader may give a shape while healing it (its
                     # read.maxprecision.val, an absolute 1 by default)
UNIT_SCALED = ("DEFLECTION", "RETRIES", "CRACK", "TRUE_SEAM", "COVERED_SLACK", "CLOSEST_SCALE")
CLOSEST_SCALE = None    # 1 / the diagonal: _closest measures a copy of the part one unit across (trimesh's tol.zero)
TRUE_RAYS = 192      # rays a side across the part for the second volume (true_rays)
TRUE_RAYS_MOST = 3_000_000  # ray-face tests it may make; fewer rays above that (a count, not a clock: the
                     # judge must grade alike on every machine)
TRUE_SEAM = 0.25     # two crossings this close on a ray with an odd count are one crossing of a seam (TRUE_SEAM_SHARE)
TRUE_ODD_SHARE = 0.01  # share of the rays that hit something which may cross a solid an odd number of times
                     # (a gap or a graze) before the second volume says nothing
TRUE_REFERENCE = 0.01  # share by which the mesh's rays may differ from the mesh's volume before the rays
                     # are taken to be too few for this part
CLOSURE_SHARE = 0.0005 # share of the volume by which a solid's integral may move across the part (from
                     # Sum n dA) before its faces count as not closing: a closed solid moves it by nothing
ALLOWANCE_NOTE = ("shown, not judged: the judge fits nothing between corners (owner, 12-11); points between "
                  "corners and on the solid are given with the depth their triangles imply (turn x height / 8) "
                  "beside them, as plain numbers")
PICKED = {"strict_floor": STRICT_FLOOR, "crease_degrees": 40.0, "sag": "turn x height / 8 (a circle's sagitta)",
          "good_volume": GOOD_VOLUME, "void_share": VOID_SHARE, "crack_share": CRACK_SHARE,
          "crack_share_of_size": CRACK_SHARE_OF_SIZE, "deflection_share": DEFLECTION_SHARE, "close_share": CLOSE_SHARE,
          "overlay_share": OVERLAY_SHARE, "frame": list(FRAME)}

try:
    from mmm import faults, fidelity, meshguard
    from . import judge_pool
except ImportError:                 # (run as a script: compare/bench/judge.py)
    from mmm import faults, fidelity, meshguard
    from mms2c import judge_pool

TYPES = {GeomAbs_Plane: "plane", GeomAbs_Cylinder: "cylinder", GeomAbs_Cone: "cone", GeomAbs_Sphere: "sphere",
         GeomAbs_Torus: "torus", GeomAbs_BezierSurface: "bezier", GeomAbs_BSplineSurface: "bspline",
         GeomAbs_SurfaceOfRevolution: "revolution", GeomAbs_SurfaceOfExtrusion: "extrusion",
         GeomAbs_OffsetSurface: "offset"}


def quiet(fn, *a):
    """Run fn with OCC's console chatter (stdout at the file-descriptor level) muted."""
    saved, devnull = os.dup(1), os.open(os.devnull, os.O_WRONLY)
    os.dup2(devnull, 1)
    try:
        return fn(*a)
    finally:
        os.dup2(saved, 1)
        os.close(devnull)
        os.close(saved)


def read(path, ceiling=None):
    """The STEP file's shape. ceiling, if given, is the most tolerance the reader's healing may give (read.maxprecision.val;
    OCC's default is an absolute 1: on a part scaled by 1024 its gaps outgrew it and the reader split 14 edges of test part 25
    and 16 of test part 1 that it leaves whole at x1)."""
    r = STEPControl_Reader()
    if ceiling is not None:
        before = Interface_Static.RVal_s("read.maxprecision.val")
        Interface_Static.SetRVal_s("read.maxprecision.val", float(ceiling))
    try:
        if r.ReadFile(path) != IFSelect_RetDone:
            return None
        r.TransferRoots()
        return r.OneShape()
    finally:
        if ceiling is not None:
            Interface_Static.SetRVal_s("read.maxprecision.val", before)


def listed(shape, kind):
    out, ex = [], TopExp_Explorer(shape, kind)
    while ex.More():
        out.append(ex.Current())
        ex.Next()
    return out


def tessellate(shape, faces, deflection=DEFLECTION, notes=None, angle=None):
    """Triangles of every face (outward, by the face's orientation), the face each came
    from, and the faces the tessellation doesn't cover (none, or under COVERED of the face's
    area: the distances look past those, so they get exact checks of their own). OCC's mesher
    holds Python's lock, and on the drybox axle's 119-face solid 0.005 mm took 1.3 s and 0.002 mm
    was still going after 20 minutes, so it is called through meshguard: a face that doesn't
    finish is measured rougher, on its own. notes (a dict, if given) gets "coarse_faces" and
    "unmeshed_faces", how many such faces there were, "mesh_status" (the faces the mesher finished
    on and left bare, by BRepMesh's status for each alone), and "_tri_volume" (each face's signed volume
    term and vector area, for volume_from_triangles)."""
    meshed = quiet(meshguard.mesh, shape, deflection, False, MESH_ANGLE if angle is None else angle, True,
                   notes is not None)
    if notes is not None:
        notes["coarse_faces"] = len(meshed.coarse)
        notes["unmeshed_faces"] = len(meshed.unmeshed)
        notes["mesh_status"] = mesh_status(meshed.bare)
    signed = np.zeros(len(faces))       # (each face's signed volume term about the box's centre)
    vector = np.zeros((len(faces), 3))  # (and its vector area)
    centre = None
    V, F, owner, base, area = [], [], [], 0, np.zeros(len(faces))
    uvs = [] if notes is not None else None
    for k, face in enumerate(faces):
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face, loc)
        # BRepMesh gives up on some faces at a fine deflection; retry coarser
        for lin, ang in RETRIES:
            if tri is not None:
                break
            quiet(meshguard.mesh, face, lin, False, ang, False)
            tri = BRep_Tool.Triangulation_s(face, loc)
        if tri is None:
            continue
        trsf = loc.Transformation()
        n = tri.NbNodes()
        P = np.array([tri.Node(i).Transformed(trsf).Coord() for i in range(1, n + 1)])
        if uvs is not None:
            uvs.append(np.array([tri.UVNode(i).Coord() for i in range(1, n + 1)]) if tri.HasUVNodes()
                       else np.full((n, 2), np.nan))
        T = np.array([tri.Triangle(i).Get() for i in range(1, tri.NbTriangles() + 1)]).reshape(-1, 3) - 1
        if face.Orientation() == TopAbs_REVERSED:
            T = T[:, [0, 2, 1]]
        area[k] = 0.5 * np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1).sum()
        if centre is None:
            box = Bnd_Box()
            BRepBndLib.Add_s(shape, box)
            centre = 0.5 * (np.array(box.CornerMin().Coord()) + np.array(box.CornerMax().Coord()))
        Q = P - centre
        cross = np.cross(Q[T[:, 1]] - Q[T[:, 0]], Q[T[:, 2]] - Q[T[:, 0]])
        signed[k] = float(np.einsum("ij,ij->i", Q[T[:, 0]], np.cross(Q[T[:, 1]], Q[T[:, 2]])).sum()) / 6
        vector[k] = 0.5 * cross.sum(axis=0)
        V.append(P)
        F.append(T + base)
        owner.extend([k] * len(T))
        base += n
    mesh = trimesh.Trimesh(np.vstack(V) if V else np.zeros((0, 3)), np.vstack(F) if F else np.zeros((0, 3), int),
                           process=False)
    if notes is not None:
        # (each node's (u, v) on its face, for exact_max's bound on how far a triangle stands off its face; process=False
        # keeps the node order)
        notes["_uv"] = np.vstack(uvs) if uvs else np.zeros((0, 2))
    suspects = []
    for k, face in enumerate(faces):
        props = GProp_GProps()
        BRepGProp.SurfaceProperties_s(face, props)
        if area[k] < COVERED * props.Mass() - COVERED_SLACK:
            box = Bnd_Box()
            BRepBndLib.Add_s(face, box)
            suspects.append((k, np.array(box.CornerMin().Coord()), np.array(box.CornerMax().Coord())))
    if notes is not None:
        notes["_tri_volume"] = {"signed": signed, "vector": vector, "area": area}
    return mesh, np.array(owner, dtype=np.int64), suspects


def mesh_status(bare):
    """The card's account of the faces the mesher finished on and left with no triangles (meshguard's Result.bare, with
    each face's BRepMesh status alone): how many, and which, by flag. An outline crossing itself in (u, v) is a fault of
    the face as built (the funnel's B-spline faces), which BRepCheck passes."""
    out = {"bare": sorted(bare), "self_crossing": [], "open": [], "failure": []}
    for k, flags in sorted(bare.items()):
        flags = flags or 0
        if flags & meshguard.BARE_SELF_CROSSING:
            out["self_crossing"].append(k)
        if flags & meshguard.BARE_OPEN:
            out["open"].append(k)
        if flags & meshguard.BARE_FAILURE:
            out["failure"].append(k)
    return out


def volume_from_triangles(parts, mesh, sag):
    """The solid's volume from its own triangles, summed here (no integrator of OCC's: its fixed rule and its adaptive one
    both go astray on wavy B-spline faces, by up to 15% and 1.45% on prisms of known volume, where these triangles are
    within 1e-6), with the figure's own bound, or why there is none (a face with no triangles: the figure would leave it
    out). parts: tessellate's "_tri_volume"; sag: fidelity.triangle_sag per triangle of mesh (measured: OCC's recorded
    deflection is no bound, 0.48 on a face meshed at 0.001). The bound: each triangle's sag times its area (the volume
    between a triangle and its face), plus, for faces the triangles cover only in part, how far the sum can move with
    where it is taken from: the triangles' vector area (zero on a closed surface) times the box's half-diagonal, over 3."""
    signed, vector, area = parts["signed"], parts["vector"], parts["area"]
    if not len(signed):
        return {"volume": None, "why": "no faces"}
    bare = [int(k) for k in np.flatnonzero(area <= 0)]
    if bare:
        return {"volume": None, "why": "faces with no triangles", "faces": bare}
    if sag is None or not np.isfinite(sag).all():
        return {"volume": None, "why": "no bound on the triangles' distance from their faces (no (u, v) on the nodes)"}
    V, F = np.asarray(mesh.vertices), np.asarray(mesh.faces)
    tri_area = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
    reach = 0.5 * float(np.linalg.norm(np.ptp(V, axis=0))) if len(V) else 0.0
    between = float((sag * tri_area).sum())
    gap = float(np.linalg.norm(vector.sum(axis=0))) * reach / 3
    return {"volume": abs(float(signed.sum())), "bound": between + gap, "sag": between, "gap": gap}


SMOOTH_BEND = (0.0, 40.0)   # degrees: a bend between neighbouring triangles counted as curvature; past the second, a
                            # crease of the design (picked), whose corners are rule 1's edge corners


def chordal_sag(mesh):
    """How far a true curved surface may bulge past each flat triangle of the mesh: across
    an edge where neighbouring triangles bend by th (within SMOOTH_BEND), the sagitta of
    the arc is about h * th / 8, h the smaller of the two triangles' heights across that
    edge (MMM's fidelity.chord_deflection: where a long facet meets a tiny triangle, the
    long one says nothing about curvature); each triangle takes its largest. Sharper bends
    are edges of the design, not curvature."""
    out = np.zeros(len(mesh.faces))
    if len(mesh.faces) < 2:
        return out
    f, g = mesh.face_adjacency.T
    e = mesh.face_adjacency_edges
    th = mesh.face_adjacency_angles
    L = np.maximum(np.linalg.norm(mesh.vertices[e[:, 0]] - mesh.vertices[e[:, 1]], axis=1), 1e-30)
    A = mesh.area_faces
    sag = np.minimum(2 * A[f] / L, 2 * A[g] / L) * th / 8.0
    sag[(th < np.radians(SMOOTH_BEND[0])) | (th > np.radians(SMOOTH_BEND[1]))] = 0.0
    np.maximum.at(out, f, sag)
    np.maximum.at(out, g, sag)
    return out


def touches_itself(mesh):
    """Whether an edge of the mesh has more than two triangles."""
    e = np.sort(np.asarray(mesh.edges), axis=1)
    return bool(len(e)) and int(np.unique(e, axis=0, return_counts=True)[1].max()) > 2


def stats(d, sampled=False):
    """median, p99 and max of distances d. sampled: d is a sample of the solid's surface (SAMPLES points spread by
    tessellation area), whose largest value is no maximum of the solid (it missed a face's worst on test part 1: 0.0285
    against 0.0468 measured densely, by a sweep whose trim test errs: see on_surfaces): it is named "sampled_max", with the sample's size beside it
    (12-13). A true maximum needs a dense sweep inside each face's trim, a trace tool, not on the card."""
    d = np.asarray(d)
    if not len(d):
        return None
    if sampled:
        return {"sampled": int(len(d)), "median": float(np.median(d)), "p99": float(np.percentile(d, 99)),
                "sampled_max": float(d.max())}
    return {"median": float(np.median(d)), "p99": float(np.percentile(d, 99)), "max": float(d.max())}


def shown(d, depth, limit, size, sampled=False):
    """Points between corners (or on the solid), shown and not judged (the judge fits nothing between
    corners): their distance, beside the depth their triangles imply (chordal_sag), each as median, p99 and max in file
    units, in multiples of the strict limit and as shares of the part's size. No share within, no pass or fail."""
    d, depth = np.asarray(d, float), np.asarray(depth, float)
    if not len(d):
        return None
    out = {"points": int(len(d))}
    for name, x in (("distance", d), ("depth", depth)):
        q = stats(x, sampled)
        q.pop("sampled", None)                      # (the count is "points" here)
        out[name] = dict(q, **{k + "_x": (v / limit if limit > 0 else None) for k, v in q.items()},
                         **{k + "_of_size": (v / size if size > 0 else None) for k, v in q.items()})
    return out


def rule(d, limit, size):
    """Rule 1's report for one class of points (distances d, after their allowance) against the strict limit."""
    d = np.asarray(d, float)
    if not len(d):
        return None
    q = stats(d)
    out = {"points": int(len(d)), "within": float((d <= limit).mean())}
    out.update(q)
    out.update({k + "_x": (v / limit if limit > 0 else None) for k, v in q.items()})
    out.update({k + "_of_size": (v / size if size > 0 else None) for k, v in q.items()})
    return out


def exact_max(shape, points, value, tri, tess, owner, faces, uv, less=None, sag=None):
    """The distances `value` (points to the shape's tessellation, triangle tri of it) with the largest made exact to the
    faces: fidelity.exact_in_order measures them in descending order until no point left could beat the exact maximum,
    each point's true distance being at most its judged one plus fidelity.triangle_sag of its triangle (measured from the
    faces' own surfaces, not OpenCascade's stated deflection, which its triangles exceed). A tessellation distance can
    read high (big B-spline faces) or low, so
    the measured ones replace it. less: an amount taken off each point's distance afterwards (the mesh's own chordal
    sag), so the order and the stop are on what is reported. sag: fidelity.triangle_sag of the tessellation, if the
    caller has it already. Returns (distances, how many measured)."""
    less = np.zeros(len(points)) if less is None else np.asarray(less, float)
    if sag is None:
        sag = fidelity.triangle_sag(faces, tess.vertices, tess.faces, owner, uv)
    bound = sag[tri]
    seeds = (np.asarray(tess.vertices), np.asarray(tess.faces), owner, uv) if uv is not None else None

    def measure(idx):
        return fidelity.exact_distances(shape, points[idx], seeds=seeds, classify_once=True)[0] - less[idx]

    fx = fidelity._Faces(shape)
    prec = 1e-9 * float(np.ptp(np.asarray(tess.vertices), axis=0).max())    # (a share of the part: no length of ours)

    def second(idx):
        return fidelity.foot_distance(fx, owner[tri[idx]], points[idx], prec) - less[idx]

    # (every distance exact, not only the largest: the median and p99 read the tessellation otherwise, 2026-12-10)
    return exact_every(np.asarray(value, float) - less, bound, measure, second) + less, len(points)


BUDGET_K = 16        # the tessellation's triangles, at most, in multiples of max(the mesh's triangles, 1 / DEFLECTION_SHARE)
                     # (picked, ledger: the normal parts measured on 12-12 reach 4.7 of it (ABC 00003385; guards 3.0, known
                     # shapes 3.0), test part 11 1,572 x its mesh at 80.6 M triangles and 23 GB)
LADDER = 4.0         # each step of the budget's ladder is this many times coarser (a step's count grows by at most about
                     # this much going finer: a curved face's triangles go as 1 / deflection, the sagitta's square root squared)
LADDER_TOP = 5       # steps the ladder starts above the judge's deflection (4^5 x 2e-5: 2% of the diagonal)
MESH_ANGLE = 0.1     # radians: the angular deflection the judge's tessellation asks of BRepMesh (as before, now named)
ANGLE_STEP = 2.0     # the volume's second look (settle_volume): each step asks for this many times finer an angle. A chord
                     # over a turn th stands off its arc by r th^2 / 8, so a step cuts the triangles' sag, and the bound,
                     # by ANGLE_STEP^2 = 4, while a face curved one way gains ANGLE_STEP times its triangles and one curved
                     # both ways ANGLE_STEP^2 = 4: at most the deflection ladder's own LADDER growth per step, so the same
                     # foresight keeps a step within the budget


def fit_deflection(shape, deflection, budget):
    """The finest deflection on the ladder deflection x LADDER^k (k = LADDER_TOP.. 0) whose tessellation stays within
    budget triangles, and what was found on the way. OpenCascade's mesher can't be stopped at a count, and on a nut's
    3,272 B-spline faces the judge's deflection gave 80.6 M triangles in 8 minutes (curvature spikes of radius 4e-6 of
    the part, which it chases), so the ladder is climbed from the coarse end on a copy, each next step's count foreseen
    from the last step's growth, and it stops before a step foreseen over the budget. Every judged distance is measured
    on the faces themselves (exact_max), so a coarser tessellation moves no judged figure; it only seeds them. Returns
    (deflection, None) when the judge's own deflection fits: the part is then meshed exactly as before."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
    copy = BRepBuilderAPI_Copy(shape, True, False).Shape()
    # (steps on the card as multiples of the judge's deflection, with their counts: no length, nothing to divide back)
    steps, prev = [], None
    for k in range(LADDER_TOP, 0, -1):
        d = deflection * LADDER ** k
        BRepTools.Clean_s(copy)
        quiet(meshguard.mesh, copy, d, False, MESH_ANGLE, True)
        n = 0
        for face in listed(copy, TopAbs_FACE):
            tri = BRep_Tool.Triangulation_s(TopoDS.Face(face), TopLoc_Location())
            n += tri.NbTriangles() if tri is not None else 0
        steps.append([LADDER ** k, n])
        if n > budget:          # (already over at this step: the one before it, or this one if it is the coarsest)
            if prev is None:
                return d, {"budget": budget, "triangles": n, "times_deflection": LADDER ** k, "steps": steps}
            return prev[0], {"budget": budget, "triangles": prev[1], "times_deflection": prev[2], "steps": steps}
        growth = max(n / prev[1], 1.0) if prev and prev[1] else LADDER
        if n * growth > budget:   # (the next step is foreseen over: stop here)
            return d, {"budget": budget, "triangles": n, "times_deflection": LADDER ** k, "steps": steps}
        prev = (d, n, LADDER ** k)
    # (the judge's own deflection is foreseen within the budget: not meshed here, the original is, exactly as before)
    return deflection, None


def settle_volume(shape, deflection, budget, mesh_volume, first):
    """The volume's second look, on demand: only while the first look's verdict is unsure,
    |error| - bound <= GOOD_VOLUME < |error| + bound (a pass or a fail the bound straddles), the solid is tessellated again on a copy with an angle ANGLE_STEP times finer
    per step, and it stops as soon as the verdict is settled either way, or before a step foreseen over the budget (the
    tessellation's own, fit_deflection's), or when a step's mesh passes it. Why it is needed: BRepMesh meets the angle
    before the deflection on long faces, so a cone's triangles can stand 12 times the deflection off it (cone_tube_coarse:
    bound 1% of the volume at 0.1 rad, 0.03% at 0.0125), and a finer deflection doesn't change that. A face whose triangles
    can't come closer (a STEP that disagrees with itself: twelve_flats' cylinder face on straight edges) stays unsure to the
    budget, and the caller keeps the pessimistic figure. first: volume_from_triangles' result plus "triangles". Returns the
    figure kept (volume, bound, error), whether it is settled, the angle reached, and the steps taken, each [angle,
    triangles, error, bound as a share of the mesh's volume]; "stopped" says why the ladder ended.

    The ladder's floor, from the part: a chord inside the part is at most its box's diagonal D long, and over a turn th
    at any radius it stands off its arc by at most D th / 8; at th = 8 x deflection / D that is the deflection itself, so
    below it the angle sets no triangle and a finer one changes nothing. The ladder stops once it has reached the floor
    (twelve_flats' flats gain no triangles at any angle, so without it the budget never stops the ladder)."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy

    def sure(err, b):           # (a pass with the bound on top, or a fail with the bound taken off)
        return abs(err) - b > GOOD_VOLUME or abs(err) + b <= GOOD_VOLUME

    volume, bound, n = first["volume"], first["bound"], first["triangles"]
    err = (volume - mesh_volume) / mesh_volume
    out = {"volume": volume, "bound": bound, "error": err, "angle": MESH_ANGLE, "steps": [], "settled": True,
           "stopped": "settled"}
    if sure(err, bound / mesh_volume):
        return out
    copy = BRepBuilderAPI_Copy(shape, True, False).Shape()
    faces = [TopoDS.Face(f) for f in listed(copy, TopAbs_FACE)]
    box = Bnd_Box()
    BRepBndLib.Add_s(copy, box)
    diagonal = float(np.linalg.norm(np.array(box.CornerMax().Coord()) - np.array(box.CornerMin().Coord())))
    floor = 8.0 * deflection / diagonal if diagonal > 0 else MESH_ANGLE
    angle, growth = MESH_ANGLE, ANGLE_STEP ** 2
    while True:
        if angle <= floor:                          # (the angle sets no triangle any more: finer changes nothing)
            out.update(settled=False, stopped="floor")
            return out
        if n * growth > budget:                     # (the next step foreseen over the budget: not taken)
            out.update(settled=False, stopped="budget")
            return out
        angle /= ANGLE_STEP
        BRepTools.Clean_s(copy)
        notes = {}
        tess, owner, _ = tessellate(copy, faces, deflection, notes=notes, angle=angle)
        uv = notes.pop("_uv", None)
        uv = uv if uv is not None and len(uv) == len(tess.vertices) and np.isfinite(uv).all() else None
        sag = fidelity.triangle_sag(faces, tess.vertices, tess.faces, owner, uv) if len(tess.faces) else None
        res = volume_from_triangles(notes.pop("_tri_volume"), tess, sag)
        m = len(tess.faces)
        if res["volume"] is None:                   # (a face bare at this angle: the last figure stands)
            out.update(settled=False, stopped="unmeasured at " + repr(angle))
            return out
        e = (res["volume"] - mesh_volume) / mesh_volume
        out["steps"].append([angle, m, e, res["bound"] / mesh_volume])
        growth = max(m / n, 1.0) if n else ANGLE_STEP ** 2
        n = m
        if res["bound"] < bound:                    # (the tightest bound is kept, with its own figure)
            out.update(volume=res["volume"], bound=res["bound"], error=e, angle=angle)
        if sure(out["error"], out["bound"] / mesh_volume):
            out.update(settled=True, stopped="settled")
            return out
        if m > budget:
            out.update(settled=False, stopped="budget")
            return out


EVERY_BLOCK = 4096   # points measured in one call (memory only: each call's answers are each point's own)
SWEEP_BUDGET = 300_000   # face_sweep's grid points a part, at most (time: about 10 microseconds each in the trim test, plus the distances; picked)
SWEEP_LEAST = 3          # face_sweep's samples each way on a face, at least (its two sides and middle)
SWEEP_LENGTH_STEPS = 16  # steps of the polylines a face's lengths along u and v are measured by
SWEEP_TOP = 5            # faces named on the card, farthest first
CHORD_BUDGET = 100_000   # corner tests a part for the chord rule (inscribed_left), at most: about 0.1 ms each (picked); points past
                         # it are counted unjudged and left as they are, never excused
CAUSE_FACE_BUDGET = 2_000  # distances to a face or its neighbours the cause field (inscribed_left) spends for one face's points, at most
                         # (picked): a helical flank's box holds the whole screw, so its neighbours can't be pruned by box, and test part 4
                         # 's flanks spent some 1,000 s on causes at 20 ms a distance (12-14); points past it keep their whole
                         # distance as their cause, and the card counts them and names their faces. A guard, not a saving: test part 4
                         # 's causes took 27,684 distances, 1,011 s, over 76 faces, the most 862 on one (12-15), and a cut
                         # that saved time there would have left most of its faces without a cause
CAUSE_POOL_AHEAD = 2     # multiple of CAUSE_FACE_BUDGET: the candidate distances one face's cause searches send to the pool, at most
                         # (picked: a face's searches ask for at most CAUSE_FACE_BUDGET new ones, and on test part 1 the candidates
                         # were 1.22 x the distances asked, 12-24); one asked past it is worked out in the judge's own process
CHORD_SIMPLE =("plane", "cylinder", "cone", "sphere", "torus")   # surfaces the mesh can be inscribed in; freeform gets no allowance


def exact_every(d, bound, measure, second):
    """Every distance d made exact, with exact_in_order's rules for each point: an answer that comes
    back non-finite keeps the judged value, and one past judged + bound is measured a second way and the smaller stands."""
    d = np.asarray(d, float).copy()
    for s in range(0, len(d), EVERY_BLOCK):
        idx = np.arange(s, min(s + EVERY_BLOCK, len(d)))
        exact = np.asarray(measure(idx), float)
        exact = np.where(np.isfinite(exact), exact, d[idx])
        over = exact > d[idx] + bound[idx] * (1 + 1e-9)
        if over.any():
            k = idx[over]
            exact[over] = np.minimum(exact[over], np.asarray(second(k), float))
        d[idx] = exact
    return d


def buried(shape, P, wall):
    """Of the points on walls the mesh's own volume says aren't surface (wall: a mask), those also shown to be inside the
    finished solid (fidelity.inside_solid): only these are left out. A point on such a wall outside the solid still counts,
    so a feature the solid lacks does (2026-12-09; the engine's judge follows the same rule)."""
    out = np.zeros(len(wall), bool)
    if np.any(wall):
        idx = np.nonzero(wall)[0]
        out[idx] = fidelity.inside_solid(shape, np.asarray(P, float)[idx])
    return out


def trim_test(face):
    """(u, v) -> whether the point of the face's surface there lies inside the face's trim (or on its outline): IntTools_FClass2d,
    built once for the face, at the face's own tolerance taken into (u, v) by the surface's resolution. Not
    BRepClass_FaceClassifier, which at that tolerance calls large areas past the trim inside (see on_surfaces). The judge's one
    trim test, so a test's area check (a grid's inside area against BRepGProp's exact area, on the faces
    that fooled BRepClass) guards every use."""
    a = BRepAdaptor_Surface(face, True)
    t3 = BRep_Tool.Tolerance_s(face)
    c = IntTools_FClass2d(face, max(a.UResolution(t3), a.VResolution(t3)))
    return lambda u, v: c.Perform(gp_Pnt2d(u, v), False) in (TopAbs_IN, TopAbs_ON)


class _Faces:
    """Each face's surface, trim test, (u, v) box and adaptor, and its two projectors, made once when first asked for: the
    chord rule's and its cause's (inscribed_left), and the same in the pool's workers (judge_pool.causes), so a cause distance
    is worked out by one code wherever it runs."""

    def __init__(self, faces):
        self.faces = faces
        self.surfs, self.trims, self.boxes, self.adapts, self.projs, self.wholes = {}, {}, {}, {}, {}, {}

    def data(self, k):
        if k not in self.surfs:
            f = self.faces[k]
            self.surfs[k] = BRep_Tool.Surface_s(f); self.trims[k] = trim_test(f); self.boxes[k] = BRepTools.UVBounds_s(f)
            self.adapts[k] = BRepAdaptor_Surface(f, True)

    def whole(self, j):
        # (a projector on face j's whole surface, as GeomAPI_ProjectPointOnSurf(point, surface) makes afresh, set up once:
        # made for every test it rebuilt its search grid each time, and on test part 4's 1161-pole flanks that grid was
        # most of the chord rule's 1,445 s; 12-14)
        w = self.wholes.get(j)
        if w is None:
            w = self.wholes[j] = GeomAPI_ProjectPointOnSurf()
            w.Init(self.surfs[j], *self.surfs[j].Bounds())
        return w

    def distance(self, pt, j):
        """pt's distance to face j itself (its trim), and to j's surface; the larger stands"""
        # (one projector per face, set up once on the face's (u, v) box, and BRepExtrema only for a foot off the trim: a
        # foot inside the trim is the face's own nearest point. Built afresh for every test, with BRepExtrema always, a test
        # took about 24 ms on test part 4's 1161-pole flanks, and its chord rule 2,023 s for 85,738 tests; 12-14)
        self.data(j)
        pr = self.projs.get(j)
        if pr is None:
            pr = self.projs[j] = GeomAPI_ProjectPointOnSurf()
            pr.Init(self.surfs[j], *self.boxes[j])
        pr.Perform(pt)
        if pr.IsDone() and pr.NbPoints() > 0 and self.trims[j](*pr.LowerDistanceParameters()):
            return pr.LowerDistance()
        pw = self.whole(j); pw.Perform(pt)
        ds = pw.LowerDistance() if pw.IsDone() and pw.NbPoints() else float("inf")
        return max(ds, BRepExtrema_DistShapeShape(BRepBuilderAPI_MakeVertex(pt).Vertex(), self.faces[j]).Value())


def on_surfaces(points, face_ids, faces, outside=None, inside=None, uvs=None, reach=None, at_uv=None):
    """Points sampled on tessellation triangles moved onto their face's true surface, inside its trim.
    The projection runs on the surface within the face's (u, v) box, which a trimmed face doesn't fill: a triangle the
    tessellation lays past the trim (a B-spline face's, mostly) projects to a point on no face of the solid, read as solid
    far from the mesh (test part 8 0.5618 where the face holds the mesh within 0.048 inside its trim;
    2026-12-13). So each projected point is classified against the face's trim (IntTools_FClass2d, built once per face, at
    the face's own tolerance taken into (u, v) by the surface's resolution there), and one outside is moved to the nearest
    point of the face itself (BRepExtrema): the solid's surface nearest the sample, so the sample keeps its area weight. If
    that point too falls outside the trim, the sample stays where it was drawn, on its own triangle, which lies inside it.
    Not BRepClass_FaceClassifier: at that tolerance it calls large areas past the trim inside (test part 6's face
    233: a grid's inside area 4.31 against BRepGProp's exact 3.83, where FClass2d reads 3.84; a sliver of test part 38,
    exact area about 1e-4, read 0.31), and that read cylinders 0.69 off the mesh on faces that hold it within 0.02
    (2026-12-13). BRepExtrema classifies with BRepClass, so its answer is checked the same way.
    outside, if given a list, receives how many points were moved; inside, if given a list, receives a boolean array of the
    points that ended on the face itself: inside its trim, or moved onto it (the face sweep keeps only those: a triangulation
    can lie outside its own face's trim, so the fallback, the point left on
    its own triangle, is no point of the face).
    uvs, if given, holds each point's (u, v) on its face, taken from its tessellation triangle's corners (the tessellation's
    own nodes, by the point's barycentric weights): where the trim holds it and the surface's point there lies within reach
    (the triangle's longest side) of the drawn point, that is the point, with no projection. A projection onto a B-spline of
    a thousand poles costs about 10 ms: test part 4's 20,000-point sample spent 215 s here, and the face sweep's 475,456
    triangle points 2,300 s before face_sweep took the same path (from the judge's time on that part). The
    point so taken differs from the projected one by less than the triangle's sag, and lies on the face by construction.
    at_uv, if given a list, receives how many points took that path."""
    out = points.copy()
    ins = np.zeros(len(points), bool)
    projectors, classes, moved, surf, took = {}, {}, 0, {}, 0
    for i, k in enumerate(face_ids):
        if uvs is not None:
            if k not in classes:
                classes[k] = trim_test(faces[k])
            u, v = uvs[i]
            if classes[k](u, v):
                a = surf.get(k)
                if a is None:
                    a = surf[k] = BRepAdaptor_Surface(faces[k], True)
                q = np.asarray(a.Value(u, v).Coord())
                if reach is None or np.linalg.norm(q - points[i]) <= reach[i]:
                    out[i] = q; ins[i] = True; took += 1
                    continue
        pr = projectors.get(k)
        if pr is None:
            pr = projectors[k] = GeomAPI_ProjectPointOnSurf()
            u0, u1, v0, v1 = BRepTools.UVBounds_s(faces[k])
            pr.Init(BRep_Tool.Surface_s(faces[k]), u0, u1, v0, v1)
            if k not in classes:
                classes[k] = trim_test(faces[k])
        pr.Perform(gp_Pnt(*points[i]))
        if not (pr.IsDone() and pr.NbPoints() > 0):
            continue
        u, v = pr.LowerDistanceParameters()
        if classes[k](u, v):
            out[i] = pr.NearestPoint().Coord(); ins[i] = True
            continue
        ext = BRepExtrema_DistShapeShape(BRepBuilderAPI_MakeVertex(gp_Pnt(*points[i])).Vertex(), faces[k])
        if ext.IsDone() and ext.NbSolution() > 0:
            # (a nearest point on one of the face's edges or vertices is on its outline; one inside the face is checked)
            if ext.SupportTypeShape2(1) != BRepExtrema_IsInFace or classes[k](*ext.ParOnFaceS2(1)):
                out[i] = ext.PointOnShape2(1).Coord(); ins[i] = True
            moved += 1
    if outside is not None:
        outside.append(moved)
    if inside is not None:
        inside.append(ins)
    if at_uv is not None:
        at_uv.append(took)
    return out


def _face_lengths(a, u0, u1, v0, v1):
    """(the longest of the face's surface lines along u, along v): each measured as a polyline of SWEEP_LENGTH_STEPS steps
    at the (u, v) box's two sides and middle, in the shape's units. A face's own size, which sets its samples each way."""
    def run(pts):
        p = np.array([a.Value(u, v).Coord() for u, v in pts])
        return float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum())
    us, vs = np.linspace(u0, u1, SWEEP_LENGTH_STEPS + 1), np.linspace(v0, v1, SWEEP_LENGTH_STEPS + 1)
    lu = max(run([(u, v) for u in us]) for v in (v0, (v0 + v1) / 2, v1))
    lv = max(run([(u, v) for v in vs]) for u in (u0, (u0 + u1) / 2, u1))
    return lu, lv


def face_sweep(faces, original, tess, owner, limit, budget=None, uv=None, read_as=None):
    """The solid's distance to the mesh, face by face, from a grid over each face's (u, v) box with the samples outside its trim
    left out: no sample is drawn by tessellation area, so a face of a few triangles is looked at as closely as a big one, and
    the card's largest value is a maximum over a stated grid rather than over a sample of the area. It stands beside sampled_max (2026-12-13), after
     a dense sweep read cylinders 0.69 off the mesh that the sample never saw; those
    turned out to be its trim test's error (see on_surfaces), not faces off the mesh, which is why this one is built on
    IntTools_FClass2d and checked against BRepGProp's areas.

    The spacing comes from each face's own size against the strict limit (limit, in the shape's units): a face gets its lengths
    along u and v (_face_lengths) over the spacing, at least SWEEP_LEAST each way, and the spacing is the finest, never finer
    than the limit, at which the whole part's grid stays within the budget (SWEEP_BUDGET grid points a part; at the limit
    itself a part would ask for some (size / limit)^2, about 10^10 a face). Where the budget sets it, the card says "cut" and
    gives the spacing in multiples of the limit: what it didn't look between is plain. The trim test is IntTools_FClass2d,
    built once per face (10 microseconds a point against BRepClass_FaceClassifier's 75, which also errs: see on_surfaces),
    at the face's own tolerance taken into (u, v) as on_surfaces takes it. A face whose grid falls wholly outside its trim (a sliver between grid lines) is
    measured only at its own tessellation's points; every face is also measured at its tessellation's corners and triangle
    centres, moved onto it (on_surfaces: projected inside the trim, or else to the face's nearest point) and dropped where
    neither lands on the face (the card counts
    those moved and those dropped). Where the tessellation gives each node's (u, v) on its face (uv), a corner is the face's
    point at its node's (u, v) and a centre the face's point at the mean (u, v) of the triangle's nodes, kept where the trim
    test holds it: no projection, which on a long B-spline face cost about 2.6 ms a point (test part 4's 1161-pole flanks,
    475,456 points and 2,300 s of a 5,155 s judge, 12-14); only a point whose (u, v) falls past the trim takes on_surfaces's
    path, so a region narrower than the spacing is looked at wherever the area sample could
    land (the grid alone missed a strip 0.048 wide, 0.07 off the mesh, 12-13). A face the
    tessellation left bare is named (no_triangles); one with neither grid points nor triangles is named unmeasured:
    never a pass. Each sample's distance is shown with the depth its nearest triangle implies (chordal_sag): over_depth is the
    distance past that depth. That depth understates the chord on cones, tori and spheres (the bend between neighbours is
    curvature over their centres' distance, not over the triangle), so beside it stands the chord rule (inscribed_left):
    chord_left, the distance left where the nearest mesh element's corners don't sit on the face itself or its outline.
    Returns a dict in the shape's units (the caller divides by the frame) or None for no faces."""
    if not faces:
        return None
    t0 = time.time()
    budget = SWEEP_BUDGET if budget is None else budget
    lengths, boxes, adapt = [], [], []
    for f in faces:
        a = BRepAdaptor_Surface(f, True)
        box = BRepTools.UVBounds_s(f)
        adapt.append(a); boxes.append(box)
        lengths.append(_face_lengths(a, *box))
    L = np.array(lengths)
    edge = float(np.median(original.edges_unique_length)) if len(original.faces) else 0.0

    def counts(h):
        return np.maximum(SWEEP_LEAST, np.ceil(L / h).astype(np.int64) + 1)

    def total(h):
        return int(np.prod(counts(h), axis=1).sum())
    lo = max(limit, 1e-300)
    if total(lo) <= budget:
        spacing, cut = lo, False
    else:
        hi = max(float(L.max()), lo) * 2
        for _ in range(60):             # (the finest spacing within the budget, on a log scale)
            mid = math.sqrt(lo * hi)
            lo, hi = (lo, mid) if total(mid) <= budget else (mid, hi)
        spacing, cut = hi, True
    n = counts(spacing)
    P, who, from_tri, unmeasured, bare = [], [], [], [], []
    T, Tk, U, Uk = [], [], [], []
    for k, f in enumerate(faces):
        a, (u0, u1, v0, v1) = adapt[k], boxes[k]
        inside = trim_test(f)
        got = 0
        for u in np.linspace(u0, u1, n[k, 0]):
            for v in np.linspace(v0, v1, n[k, 1]):
                if inside(u, v):
                    P.append(a.Value(u, v).Coord()); who.append(k); got += 1
        # (every face also at its own triangulation's corners and triangle centres, moved onto it: a region narrower than
        # the grid's spacing is still looked at wherever the area sample could land; test part 6's face 232 held a strip
        # 0.048 wide, 0.07 off the mesh, between grid lines 0.084 apart; 12-13)
        mine = np.nonzero(owner == k)[0] if tess is not None and len(owner) else np.zeros(0, int)
        if len(mine):
            nodes = np.unique(tess.faces[mine])
            c = np.vstack([np.asarray(tess.triangles_center[mine], float), np.asarray(tess.vertices[nodes], float)])
            if uv is not None:
                # (the face's own points at its nodes' (u, v) and at its triangles' mean (u, v), where the trim holds them)
                w = np.vstack([uv[tess.faces[mine]].mean(axis=1), uv[nodes]])
                held = np.zeros(len(w), bool)
                for j, (uu, vv) in enumerate(w):
                    if inside(uu, vv):
                        c[j] = a.Value(uu, vv).Coord(); held[j] = True
                U.append(c[held]); Uk.append(np.full(int(held.sum()), k))
                c = c[~held]
            if len(c):
                T.append(c); Tk.append(np.full(len(c), k))
            if not got:
                from_tri.append(k)
        else:
            bare.append(k)
            if not got:
                unmeasured.append(k)
    on_tri, tri_out, tri_out_faces, tri_moved = 0, 0, [], 0
    on_uv = int(sum(len(x) for x in U))
    if U:
        P.extend(map(tuple, np.vstack(U))); who.extend(np.concatenate(Uk).tolist())
    if T:
        c, ck = np.vstack(T), np.concatenate(Tk)
        ins, mv = [], []
        c = on_surfaces(c, ck, faces, outside=mv, inside=ins)
        keep = ins[0]                   # (only points on the face: a face's triangulation can lie past its trim)
        tri_moved = int(mv[0])
        tri_out = int((~keep).sum()); c, ck = c[keep], ck[keep]
        P.extend(map(tuple, c)); who.extend(ck.tolist()); on_tri = len(c)
        tri_out_faces = sorted(set(np.concatenate(Tk)[~keep].tolist()))
        held = set(ck.tolist()) | (set(np.concatenate(Uk).tolist()) if U else set())   # (a face measured only at its triangles, all of them past its trim, is unmeasured)
        unmeasured += [k for k in from_tri if k not in held]
        from_tri = [k for k in from_tri if k in held]
    out = {"faces": len(faces), "spacing": spacing, "mesh_edge": edge, "budget": budget, "grid": int(np.prod(n, axis=1).sum()), "cut": cut,
           "triangle_points": on_tri + on_uv, "triangle_points_at_uv": on_uv, "triangle_points_moved_onto_face": tri_moved, "triangle_points_dropped": tri_out,
           "triangle_points_dropped_faces": len(tri_out_faces), "no_triangles": len(bare), "no_triangles_faces": bare[:20],
           "from_triangles": len(from_tri), "unmeasured": len(unmeasured), "unmeasured_faces": unmeasured[:20]}
    if not P:
        out.update(samples=0, seconds=round(time.time() - t0, 1))
        return out
    P, who = np.asarray(P, float), np.asarray(who)
    q, d, tri = _closest(original, P)
    over = np.maximum(0.0, d - chordal_sag(original)[tri])
    t1 = time.time()
    left, unjudged, tests, (reached, reached_at), cause, cause_cut = inscribed_left(faces, original, P, who, q, d, tri, limit,
                                                                                    read_as=read_as)
    chord_s = round(time.time() - t1, 1)
    worst = np.full(len(faces), -1.0)
    np.maximum.at(worst, who, d)
    wover = np.full(len(faces), -1.0)
    np.maximum.at(wover, who, over)

    def face(k, value):
        return {"face": int(k), "kind": TYPES.get(adapt[k].GetType(), "other"), "distance": float(value),
                "box_length": float(max(L[k])), "samples": int((who == k).sum())}
    i, j, h = int(np.argmax(d)), int(np.argmax(over)), int(np.argmax(left))
    out.update(samples=int(len(P)), max=float(d[i]), at=[float(x) for x in P[i]], worst=face(int(who[i]), d[i]),
               over_depth_max=float(over[j]), over_depth_worst=face(int(who[j]), over[j]),
               chord_left_max=float(left[h]), chord_left_worst=face(int(who[h]), left[h]),
               chord_left_cause=float(cause[h]) if left[h] > limit else 0.0,
               chord_cause_max=float(cause[left > limit].max()) if (left > limit).any() else 0.0,
               chord_cause_cut=int(cause_cut[0]), chord_cause_face_budget=CAUSE_FACE_BUDGET,
               chord_cause_cut_faces=[[k, TYPES.get(adapt[k].GetType(), "other")] for k in cause_cut[1]],
               chord_cause_distances=int(sum(r[1] for r in cause_cut[2])), chord_cause_tests=int(cause_cut[3]),
               chord_cause_distance_s=round(float(sum(r[2] for r in cause_cut[2])), 1),
               chord_cause_faces_top=[[k, TYPES.get(adapt[k].GetType(), "other"), n, t] for k, n, t in cause_cut[2][:8]],
               chord_left_points=int((left > limit).sum()), chord_unjudged=unjudged, chord_tests=tests,
               chord_budget=CHORD_BUDGET, chord_cut=bool(unjudged), chord_seconds=chord_s, chord_reach_max=float(reached),
               chord_reach_at=reached_at,
               top=[face(int(k), worst[k]) for k in np.argsort(-worst)[:SWEEP_TOP] if worst[k] >= 0],
               seconds=round(time.time() - t0, 1))
    return out


def inscribed_left(faces, original, P, who, q, d, tri, limit, budget=None, read_as=None):
    """What of each sweep point's distance the mesh's chords can't account for, by the inscribed rule (a mesh is
    inscribed in the design, so a far point whose triangle has its corners on a simple surface is the chord's error, not the
    face's), report-only. For a point p of face F, at distance d from the mesh, with nearest mesh element E (the corners
    weighted in the closest point; a zero-area triangle's longest edge stands for it), p is excused (left 0) when
      interior: every corner of E is on F itself (its surface within the limit, and inside its trim or on its outline), and
                every corner of every mesh triangle around E is on F's surface; or
      crease:   every corner of E is on F's outline (its edges, seams left out) or on a face touching F itself, and at least
                one on F's outline;
    and otherwise left its whole distance. An edge's position counts to its REACH: the limit, or for an approximate edge (the
    reader's tolerance t over the limit) between two simple surfaces, t * sqrt(2 + 2|cos phi|) / sin phi, phi the angle of the
    two normals at the corner - t bounds the edge's distance from each surface, and that is the farthest a point within t of
    both lies from their crossing (derived, not tuned). Past the limit a corner is on the outline only when it is on both
    surfaces at the limit and within the reach; it is inside the trim when on F's surface and within the reach of one of F's
    edges (where an approximate edge's pcurve calls it out). Without the reach, 45 faces of 16 close known shapes were left
    0.0085 to 0.137 (cone_tube_slit_coarse: corners on both surfaces 7.97e-4 from an edge of t 7.96e-4); with it, none.
    The reach runs across an edge only: the midpoint of a corner and the edge's nearest point must lie within t of both
    surfaces (along a tangent crease the first-order reach is unbounded: test part 10 took a corner 12.66 round a
    torus fillet's tangency circle, 44% of the part), and a nearest point at the edge's end allows only that vertex's
    tolerance. Neighbours come from shared edges (a face-to-face distance for every pair took 356 of that card's 358 s).
    What the reach can hide - an edge between two exact surfaces through the mesh's corners, wrong by less than the reach -
    is shown as chord_reach_max, with where (chord_reach_at: face, the face across, edge tolerance, angle of the normals). A wrong hole across a crease saved as a real approximation (t 2.3e-3 to 0.31) is left
    whole down to 0.0005 off: its surface misses the mesh's corners. Simple surfaces only (CHORD_SIMPLE): a freeform face excuses nothing.
    Why the outline and the trim, not the surface alone: a crease's corners lie on both faces' surfaces, so a face whose
    outline overreaches past the crease, a neighbour stretched over a gap, or a face shifted along its own surface all have
    them "on the surface". On coarse fixtures the surface-only rule excused
    all of those up to 0.86 of a 57-unit plate; this one leaves each at its full size and the right shapes at 0 (
    12-13). On the 190 known shapes it leaves 0 on every simple face of every close card but tee_equal_fine, whose mesh
    corners sit 1.04 x the strict limit off its face (the threshold: not loosened).
    Shown beside the depth column (chordal_sag), which it may replace once no verdict rests on that.
    Points are judged farthest first; past CHORD_BUDGET corner tests the rest are counted unjudged and left whole.
    read_as: (STEP path, frame factor, reader's ceiling) the faces were read with (read_framed), so the cause's distances can be
    worked out over the pool by workers reading the same faces; None keeps them all in this process.
    Returns (left, unjudged, tests, [the largest reach used past the limit, where], cause, cause_cut: the points whose cause
    a budget stopped, left at their whole distance, and the faces CAUSE_FACE_BUDGET stopped) in the shape's units."""
    budget = CHORD_BUDGET if budget is None else budget
    kinds = [TYPES.get(BRepAdaptor_Surface(f, True).GetType(), "other") for f in faces]
    left = np.array(d, float)
    simple = np.array([kinds[k] in CHORD_SIMPLE for k in who]) & (left > limit)
    if not simple.any():
        return left, 0, 0, [0.0, None], left.copy(), (0, [], [], 0)
    fd = _Faces(faces)                  # (each face's surface, trim, box, adaptor and projectors, made once when asked for)
    surfs, trims, boxes, adapts = fd.surfs, fd.trims, fd.boxes, fd.adapts
    face_data, whole = fd.data, fd.whole
    # Every face's outline (edges, seams left out), its box, and which faces share each edge, once: neighbours by shared
    # edges cost nothing, where a face-to-face distance for every pair took 356 of test part 10's 358 s (0.43 s a pair).
    emap = IndexedMap_TopoDS_Shape_TopTools_ShapeMapHasher()
    outl, eidx, bb, on_edge = [], [], [], {}
    for k, f in enumerate(faces):
        ex, es, ix = TopExp_Explorer(f, TopAbs_EDGE), [], []
        while ex.More():
            e = TopoDS.Edge(ex.Current())
            if not BRep_Tool.IsClosed_s(e, f):
                es.append(e); n = emap.Add(e); ix.append(n); on_edge.setdefault(n, set()).add(k)
            ex.Next()
        outl.append(es); eidx.append(ix)
        b = Bnd_Box(); BRepBndLib.Add_s(f, b); b.Enlarge(4 * limit); bb.append(b)
    shared = [set(j for n in eidx[k] for j in on_edge[n]) - {k} for k in range(len(faces))]
    touch = {}
    def touches(k, j):                  # sharing an edge, or (a compound of faces) within the limit of each other
        if j in shared[k]:
            return True
        key = (min(k, j), max(k, j))
        if key not in touch:
            touch[key] = (not bb[k].IsOut(bb[j])
                          and BRepExtrema_DistShapeShape(faces[k], faces[j]).Value() <= limit)
        return touch[key]
    def on_touching_face(v, k):         # v on a face touching F itself; the distance test only for a face v is on
        p = gp_Pnt(*original.vertices[v])
        return any(on_face(v, j) and touches(k, j) for j in range(len(faces)) if j != k and not bb[j].IsOut(p))
    def across_edge(k, i):              # the faces sharing F's edge i (none for a free edge)
        return [j for j in on_edge[eidx[k][i]] if j != k]
    tests = [0]
    reached = [0.0, None]              # the farthest a corner was taken at an edge's reach, and where
    rinfo = {}
    cs, co, cf, cr, cn, cuv = {}, {}, {}, {}, {}, {}
    def uv_on(v, k):
        if (v, k) not in cuv:
            face_data(k); pr = whole(k); pr.Perform(gp_Pnt(*original.vertices[v]))
            cuv[(v, k)] = pr.LowerDistanceParameters() if pr.IsDone() and pr.NbPoints() > 0 else None
        return cuv[(v, k)]
    def normal_at(v, k):
        if (v, k) not in cn:
            face_data(k); uv = uv_on(v, k); nn = None
            if uv is not None:
                pr = GeomLProp_SLProps(surfs[k], uv[0], uv[1], 1, 1e-12)
                nn = pr.Normal() if pr.IsNormalDefined() else None
            cn[(v, k)] = nn
        return cn[(v, k)]
    def within(pt, k, t):
        face_data(k)
        pr = whole(k); pr.Perform(pt)
        return pr.IsDone() and pr.NbPoints() > 0 and pr.LowerDistance() <= t
    def reach(v, k, i, ept):
        # ept: the edge's point nearest v. The first-order reach holds across a crossing; along a tangent crease it says
        # nothing (test part 10: a torus fillet tangent to a cone at 0.00016 degrees gave a reach of thousands, and a
        # corner on the tangency circle 12.66 round from the edge's end, 44% of the part, was taken). So the midpoint of
        # v and ept must lie within t of both surfaces too: across a real crossing the short segment does; round a
        # tangency circle, or between near-tangent surfaces drifting apart, it leaves them.
        t = BRep_Tool.Tolerance_s(outl[k][i])
        if t <= limit or kinds[k] not in CHORD_SIMPLE:
            return limit
        best = limit
        pv = original.vertices[v]
        mid = gp_Pnt(*((pv + np.array(ept.Coord())) / 2.0))
        if not within(mid, k, t):
            return limit
        for j in across_edge(k, i):
            if kinds[j] not in CHORD_SIMPLE or not within(mid, j, t):
                continue
            nk, nj = normal_at(v, k), normal_at(v, j)
            if nk is None or nj is None:
                continue
            c = abs(nk.Dot(nj)); sn = math.sqrt(max(0.0, 1.0 - c * c))
            if sn >= 1e-12 and t * math.sqrt(2.0 + 2.0 * c) / sn > best:   # (parallel normals: no crossing, no reach)
                best = t * math.sqrt(2.0 + 2.0 * c) / sn
                rinfo[(v, k, i)] = (j, t, math.degrees(math.asin(min(1.0, sn))))
        return best
    def took(v, k, i, dd):
        if dd > reached[0]:
            j, t, phi = rinfo.get((v, k, i), (None, None, None))
            reached[:] = [dd, {"face": int(k), "across": j, "edge_tolerance": t, "angle_deg": phi,
                               "at": [float(x) for x in original.vertices[v]]}]
    # ced: the outline distances asked for so far, by the chord rule and the cause (the cause counts those it is the first to
    # ask for: cause_tests); edv: the same values, worked out once by whoever asks first, the cause pool's candidates included
    # (outline_near), which ask ahead without counting as asked
    ced, edv = {}, {}
    def edge_dists(v, k):
        if (v, k) not in ced:
            if (v, k) not in edv:
                edv[(v, k)] = _edge_dists(v, k)
            ced[(v, k)] = edv[(v, k)]
        return ced[(v, k)]
    def outline_near(v, k):             # v's distance to k's nearest outline edge, not counted as asked
        if (v, k) not in edv:
            edv[(v, k)] = _edge_dists(v, k)
        return min((dd for dd, _ in edv[(v, k)]), default=float("inf"))
    def _edge_dists(v, k):
        # (distance, the edge's nearest point or None) for each of k's outline edges. The reach runs ACROSS an edge, so a
        # nearest point at the edge's end gives none: there the file's own uncertainty is that vertex's tolerance, taken as
        # the distance's allowance instead (test part 10: a corner 0.53 round a tangency circle past an arc's end).
        vx = BRepBuilderAPI_MakeVertex(gp_Pnt(*original.vertices[v])).Vertex()
        out = []
        for e in outl[k]:
            ex = BRepExtrema_DistShapeShape(vx, e)
            if not (ex.IsDone() and ex.NbSolution()):
                out.append((ex.Value(), None))
            elif ex.SupportTypeShape2(1) == BRepExtrema_SupportType.BRepExtrema_IsVertex:
                vt = BRep_Tool.Tolerance_s(TopoDS.Vertex(ex.SupportOnShape2(1)))
                out.append((max(0.0, ex.Value() - max(0.0, vt - limit)), None))
            else:
                out.append((ex.Value(), ex.PointOnShape2(1)))
        return out
    def on_surf(v, k):
        if (v, k) not in cs:
            face_data(k); tests[0] += 1
            pr = whole(k); pr.Perform(gp_Pnt(*original.vertices[v]))
            ok = pr.IsDone() and pr.NbPoints() > 0 and pr.LowerDistance() <= limit
            cs[(v, k)] = (ok, pr.LowerDistanceParameters() if ok else None)
        return cs[(v, k)][0]
    def on_outline(v, k):
        if (v, k) not in co:
            face_data(k); tests[0] += 1
            ok = False
            for i, (dd, ept) in enumerate(edge_dists(v, k)):
                if dd <= limit:
                    ok = True
                    break
                if ept is not None and on_surf(v, k) and any(on_surf(v, j) for j in across_edge(k, i)):
                    r = reach(v, k, i, ept)
                    if dd <= r:         # on both surfaces: on their true crossing, at the edge
                        took(v, k, i, dd); ok = True
                        break
            co[(v, k)] = ok
        return co[(v, k)]
    def in_reach(v, k):
        if (v, k) not in cr:
            ok = False
            if on_surf(v, k):
                tests[0] += 1
                for i, (dd, ept) in enumerate(edge_dists(v, k)):
                    if ept is not None and dd > limit and dd <= reach(v, k, i, ept):
                        took(v, k, i, dd); ok = True
                        break
            cr[(v, k)] = ok
        return cr[(v, k)]
    def in_trim(v, k):
        u, w = cs[(v, k)][1]
        u0, u1, w0, w1 = boxes[k]; a = adapts[k]
        if a.IsUPeriodic():             # (a projection's u can sit a period off the face's box)
            per = a.UPeriod()
            while u < u0 - 1e-9:
                u += per
            while u > u1 + 1e-9:
                u -= per
        if a.IsVPeriodic():
            per = a.VPeriod()
            while w < w0 - 1e-9:
                w += per
            while w > w1 + 1e-9:
                w -= per
        return trims[k](u, w)
    def on_face(v, k):
        if (v, k) not in cf:
            cf[(v, k)] = on_surf(v, k) and (in_trim(v, k) or on_outline(v, k) or in_reach(v, k))
        return cf[(v, k)]
    vf = original.vertex_faces
    idx = np.flatnonzero(simple)
    tv = original.faces[tri[idx]]
    with np.errstate(all="ignore"):
        bary = trimesh.triangles.points_to_barycentric(original.vertices[tv], np.asarray(q)[idx])
    # The element is the smallest part of the nearest triangle that is as near the point as the triangle, within the limit:
    # a corner goes when the opposite edge is (the one of least weight), then an edge's corner when the other corner alone
    # is. A sliver's far corner with a sliver of weight is not part of it (dome_on_cylinder_holes_coarse: a sweep point on a
    # plane's edge, 0.0092 off, its nearest triangle's third corner 23 units away on another face, 2e-7 of pull).
    mask = np.isfinite(bary) & (bary > 0)
    Vt = original.vertices[tv]; Pp = np.asarray(P, float)[idx]; dd = np.asarray(d, float)[idx]
    def seg(A, B):
        AB = B - A; L2 = np.maximum((AB * AB).sum(1), 1e-300)
        t = np.clip(((Pp - A) * AB).sum(1) / L2, 0.0, 1.0)
        return np.linalg.norm(Pp - (A + t[:, None] * AB), axis=1)
    full = mask.sum(1) == 3
    if full.any():
        drop = np.stack([seg(Vt[:, (c + 1) % 3], Vt[:, (c + 2) % 3]) - dd <= limit for c in range(3)], 1) & full[:, None]
        w = np.where(drop, bary, np.inf); c0 = np.argmin(w, 1); hit = np.isfinite(w.min(1))
        mask[hit, c0[hit]] = False
    two = mask.sum(1) == 2
    if two.any():
        dv = np.linalg.norm(Vt - Pp[:, None, :], axis=2) - dd[:, None]
        alone = (dv <= limit) & mask & two[:, None]
        keep = np.argmin(np.where(alone, dv, np.inf), 1); hit = alone.any(1)
        mask[hit] = False; mask[hit, keep[hit]] = True
    decided = {}                        # (face, triangle, support) -> excused: points on one triangle share it
    caused = {}                         # (same key) -> the cause's size, for a support not excused
    cause = left.copy()                 # a point the chord rule never tests (a face not in CHORD_SIMPLE, or past the budget) keeps its whole distance as its cause
    dv_ = {}
    CUT = object()                      # (a cause the budget stopped: the point keeps its whole distance, and the card counts it)
    bmin = np.array([b.CornerMin().Coord() for b in bb]); bmax = np.array([b.CornerMax().Coord() for b in bb])
    ahead = {}                          # (v, j) -> (distance, seconds) the pool worked out before the cause searches ran
    took_s = [0.0]                      # (the seconds the last distance worked out took, here or in a worker)
    def dist_face(v, j):                # v's distance to face j itself (its trim), and to j's surface (_Faces.distance)
        if (v, j) not in dv_:
            face_data(j); cause_tests[0] += 1
            got = ahead.get((v, j))
            if got is None:
                t0 = time.perf_counter()
                dv_[(v, j)] = fd.distance(gp_Pnt(*original.vertices[v]), j)
                took_s[0] = time.perf_counter() - t0
            else:
                dv_[(v, j)], took_s[0] = got
        return dv_[(v, j)]
    spent = {}                          # face -> distances its points' causes have taken (CAUSE_FACE_BUDGET)
    cause_tests = [0]                   # (the cause's own tests: its distances and outline distances, apart from the chord budget)
    spent_s = {}                        # face -> seconds those distances took (shown on the card)
    class Spent(Exception):
        pass
    def charged(v, j, k):               # dist_face(v, j), charged to face k's cause budget when it must be worked out
        if (v, j) not in dv_:
            if spent.get(k, 0) >= CAUSE_FACE_BUDGET:
                raise Spent
            spent[k] = spent.get(k, 0) + 1
            got = dist_face(v, j)
            spent_s[k] = spent_s.get(k, 0.0) + took_s[0]
            return got
        return dist_face(v, j)
    def cause_of(sup, k, bound):
        try:
            return cause_found(sup, k, bound)
        except Spent:
            cut_faces.add(int(k))
            return CUT
    def cause_found(sup, k, bound):
        # The size of what kept a support from being excused, the least either case missed by (12-14): the
        # interior case by its farthest corner from F itself; the crease case by its nearest corner to F's outline, or by a
        # corner off both F's outline and every face sharing an edge with F. A point is left its whole distance, which can
        # be far more than its cause (hole_through_cone_and_cyl_fine: 0.005 left for a rim edge 5e-5 off the true crossing).
        # bound: the largest distance a point of this support has (its first, as they come farthest first); a cause is
        # capped there, so a search past it is spent for nothing. The neighbours are taken nearest box first, and stop where
        # a box is farther than the nearest found (test part 4's flank shares edges with some 50 faces of 1161-pole
        # B-splines: unpruned, the cause took 1,615 s of its judge, 12-14). Its distances have their own count, held per face
        # (CAUSE_FACE_BUDGET), never the chord rule's budget: a shown field must not take tests from the rule that judges
        # points (counted there, test part 4's b4 card left 4,338 points unjudged; 12-15)
        inner = 0.0
        for v in sup:
            inner = max(inner, charged(v, k, k))
            if inner >= bound:
                break
        t = min(inner, bound)
        cause_tests[0] += sum(1 for v in sup if (v, k) not in ced)
        ol = [min((dd for dd, _ in edge_dists(v, k)), default=float("inf")) for v in sup]
        if min(ol) >= t:
            return float(t) if np.isfinite(t) else None
        worst = min(ol)
        for n, v in enumerate(sup):
            pv = original.vertices[v]
            near = ol[n]
            gap = {j: float(np.linalg.norm(np.maximum(np.maximum(bmin[j] - pv, pv - bmax[j]), 0.0))) for j in shared[k]}
            for j in sorted(shared[k], key=lambda j: gap[j]):
                if gap[j] >= near:
                    break
                near = min(near, charged(v, j, k))
            worst = max(worst, near)
            if worst >= t:
                break
        c = min(t, worst)
        return float(c) if np.isfinite(c) else None
    unjudged = 0
    cause_cut = [0]                     # (points whose cause a budget stopped)
    cut_faces = set()                   # (faces whose points' causes CAUSE_FACE_BUDGET stopped)
    searches, searched, waiting = [], set(), []   # (the cause searches in the order asked; the points left, in order)
    for n_ in np.argsort(-left[idx]):
        i = int(idx[n_]); k = int(who[i]); vs = tv[n_]; mk = mask[n_]
        key = (k, int(tri[i]), int(mk[0]) | int(mk[1]) << 1 | int(mk[2]) << 2)
        if key not in decided:
            if tests[0] >= budget:
                unjudged += 1
                continue
            sup = [int(x) for x in vs[mk]]
            bw = bary[n_]
            if not sup and np.isfinite(bw).all():   # (the closest point on a corner, within the limit: that corner)
                sup = [int(vs[int(np.argmax(bw))])]
            if not sup:                 # (a zero-area triangle: its longest edge stands for it)
                e3 = np.linalg.norm(original.vertices[vs] - original.vertices[vs[[1, 2, 0]]], axis=1); j3 = int(np.argmax(e3))
                sup = [int(vs[j3]), int(vs[(j3 + 1) % 3])]
            around = set.intersection(*[set(int(t) for t in vf[v] if t >= 0) for v in sup])
            decided[key] = bool(
                (all(on_face(v, k) for v in sup) and all(on_surf(int(c), k) for t in around for c in original.faces[t]))
                or (any(on_outline(v, k) for v in sup)
                    and all(on_outline(v, k) or on_touching_face(v, k) for v in sup)))
        if decided[key]:
            left[i] = 0.0
        else:
            if key not in searched:     # (the search this support's first point asks for, and the outline distances asked so far)
                searched.add(key)
                searches.append((key, sup, k, float(left[i]), len(ced)))
            waiting.append((i, key))
    # The cause searches run after the chord loop, in the order it asked for them, each as it would have run there: the
    # outline distances counted as asked before it are the chord loop's up to that moment and the earlier searches' own
    # (ced, rebuilt as they go), and its distances are charged to its face's budget as they are asked. Nothing the chord loop
    # decides reads the cause, so the order changes no number. Ahead of them, every distance a search could ask for (its
    # corners to its face, and to each face sharing an edge whose box is nearer than the corner's nearest outline edge: the
    # search stops at the first box farther than the nearest distance found, which starts there) is worked out over the pool
    # (judge_pool.causes) by the same _Faces.distance, on faces each worker reads from the file as the judge read it (read_as:
    # the STEP, the frame, the reader's ceiling; without it, as for faces made in memory, every distance is worked out here);
    # one the pool didn't work out is worked out here when asked. On test part 1 (12-24) the searches asked 13,334 distances,
    # all among 16,260 such candidates, and they were 116 s of its 235 s judge in one process.
    chord_asked = list(ced)             # (the outline distances the chord loop asked for, in its order)
    if searches and read_as is not None:
        pairs, seen, per = [], set(), {}
        room = CAUSE_POOL_AHEAD * CAUSE_FACE_BUDGET
        for key, sup, k, bound, upto in searches:
            if per.get(k, 0) >= room:
                continue
            js = sorted(shared[k])
            for v in sup:
                near = outline_near(v, k)
                pv = original.vertices[v]
                gaps = (np.linalg.norm(np.maximum(np.maximum(bmin[js] - pv, pv - bmax[js]), 0.0), axis=1) if js
                        else np.zeros(0))
                for j in [k] + [j for j, g in zip(js, gaps) if g < near]:
                    if (v, j) not in seen:
                        seen.add((v, j)); pairs.append((v, j)); per[k] = per.get(k, 0) + 1
        got = judge_pool.causes(read_as, len(faces), np.asarray(original.vertices, np.float64)[[v for v, _ in pairs]],
                                np.array([j for _, j in pairs], dtype=np.int64), len(original.faces) * judge_pool.HELD)
        if got is not None:
            ahead.update(zip(pairs, zip(got[0].tolist(), got[1].tolist())))
    ced.clear()
    applied = 0
    for key, sup, k, bound, upto in searches:
        for vk in chord_asked[applied:upto]:
            ced[vk] = edv[vk]
        applied = upto
        caused[key] = cause_of(sup, k, bound)
    if ahead:
        judge_pool._say(f"cause distances: {len(ahead)} worked out ahead, {len(dv_)} asked, "
                        f"{sum(1 for p in dv_ if p not in ahead)} of them worked out here")
    for i, key in waiting:
        # (no outline, no neighbour: the whole distance). A cause is never more than the point's own distance: a support
        # whose corners all lie off F, on its neighbours, measured how far the triangle is from F, not a gap of ours
        # (test part 2, 12-14: a plane's triangle 0.55 from a sphere's outline, beside a point 0.013 off).
        if caused[key] is CUT:
            cause[i] = left[i]; cause_cut[0] += 1
        else:
            cause[i] = min(caused[key], left[i]) if caused[key] is not None else left[i]
    spread = sorted(((int(k), int(n), round(float(spent_s.get(k, 0.0)), 2)) for k, n in spent.items()), key=lambda r: -r[2])
    return left, unjudged, tests[0], reached, cause, (cause_cut[0], sorted(cut_faces), spread, cause_tests[0])


PARTING_ROUNDING = 1e-12  # share of the volume: two sums closer than this agree (flat-only parts parted by 3e-16 to 2.5e-14)
VOLUME_EPS = 1e-5  # OCC's adaptive volume rule's relative accuracy (as stepio.volume)
EDGE_PAST = 64   # multiple of the strict limit: the second count of edges whose tolerance passes it (12-14)


def edge_tolerances(shape, faces, zoom, limit, size):
    """Shown, not judged (12-14): the reader's tolerance of every edge, which it measures from the written curves
    (a STEP file holds none), in file units: the largest, with _x and _of_size, the count past the strict limit and past
    EDGE_PAST times it, and the worst edge's place (its middle) and its faces' kinds. On the 203 identity cards (
    edgetol) 125 of the 190 known shapes carry only exact edges and the rest up to 1.6e-3 of size; a saved mount carried an
    edge 2.45 off its face (12-14) with every distance unmoved, which only this line shows."""
    emap = IndexedMap_TopoDS_Shape_TopTools_ShapeMapHasher()
    owners = {}
    for k, f in enumerate(faces):
        for e in listed(f, TopAbs_EDGE):
            owners.setdefault(emap.Add(e), set()).add(k)
    if not emap.Size():
        return None
    tol = np.array([BRep_Tool.Tolerance_s(TopoDS.Edge(emap.FindKey(i))) for i in range(1, emap.Size() + 1)]) / zoom
    w = int(np.argmax(tol))
    c = BRepAdaptor_Curve(TopoDS.Edge(emap.FindKey(w + 1)))
    m = c.Value(0.5 * (c.FirstParameter() + c.LastParameter()))
    t = float(tol[w])
    return {"edges": int(len(tol)), "max": t, "max_x": t / limit if limit > 0 else None,
            "max_of_size": t / size if size > 0 else None, "past_limit": int((tol > limit).sum()),
            f"past_{EDGE_PAST}x": int((tol > EDGE_PAST * limit).sum()),
            "worst_at": [m.X() / zoom, m.Y() / zoom, m.Z() / zoom],
            "worst_faces": sorted(TYPES.get(BRepAdaptor_Surface(faces[k], True).GetType(), "other") for k in owners.get(w + 1, ()))}


EDGE_CORNER_BUDGET = 100_000   # edge_corners's surface distances a part, at most (as CHORD_BUDGET; picked): past it the card says cut
EDGE_CORNER_BESIDE = 0.1       # share of a corner's distance to the middle of the mesh triangle that named a face: nearer the
                               # face's surface than this, the face is beside the corner (a share of the mesh's own triangle)


def edge_corners(original, pick, tess, owner, faces, zoom, limit, size, budget=None):
    """Shown, not judged (12-14): each of rule 1's corners that sits where faces meet, measured to the SURFACE of
    every face beside it, the larger standing. A corner where two designed faces meet lies on both; the rule's own distance
    takes the nearest face of the shape, so a face can stand off its own edge's corners unseen while a neighbour covers them
    (test part 4's base flank, a ruled helicoid whose mesh has corners only at root and crest: 9.9x off them, covered by
    the root and crest strips at 0.02x, 12-14). The faces beside a corner are those the tessellation's nearest triangle gives
    for the centres of the mesh triangles round it; two or more make it an edge corner. Each face's surface is taken over
    its (u, v) box, untrimmed. No chord allowance: a corner is on the design. A mesh triangle spanning a feature narrower
    than itself can name a face the corner is not on (test part 2: a corner 8.0 from a cylinder whose rim lay by a long plane
    triangle's middle, 12-14), so a face stands beside a corner only where the corner is nearer its surface than
    EDGE_CORNER_BESIDE of the way to the middle of the triangle that named it: a drift a few limits deep on a real edge passes,
    a face across a triangle doesn't (those are counted, set_aside). A face drifted further than that from its own edge's
    corners isn't seen here; the sweep sees a drift that size. The worst is given with its place and faces.
    Past EDGE_CORNER_BUDGET distances the rest are counted unjudged and the card says cut. In file units."""
    budget = EDGE_CORNER_BUDGET if budget is None else budget
    t0 = time.time()
    if not len(pick) or not len(tess.faces):
        return None
    vf = np.asarray(original.vertex_faces)[pick]
    tri_ids = np.unique(vf[vf >= 0])
    _, _, near = _closest(tess, np.asarray(original.triangles_center[tri_ids], float))
    face_of = dict(zip(tri_ids.tolist(), np.asarray(owner)[near].tolist()))
    proj, worst, count, unjudged, tests = {}, (0.0, None, ()), 0, 0, 0
    lost = [0]                          # (a corner's distance to a face with no foot on its surface: left out, counted)
    vals = []
    centre = np.asarray(original.triangles_center)
    aside = 0
    for c, row in zip(pick, vf):
        reach = {}
        for t in row:
            if t >= 0:
                k = face_of[t]
                reach[k] = max(reach.get(k, 0.0), float(np.linalg.norm(centre[t] - original.vertices[c])))
        ks = sorted(reach)
        if len(ks) < 2:
            continue
        if tests + len(ks) > budget:
            unjudged += 1
            continue
        count += 1
        pt = gp_Pnt(*map(float, original.vertices[c]))
        dmax, held = 0.0, []
        for k in ks:
            pr = proj.get(k)
            if pr is None:
                pr = proj[k] = GeomAPI_ProjectPointOnSurf()
                u0, u1, v0, v1 = BRepTools.UVBounds_s(faces[k])
                pr.Init(BRep_Tool.Surface_s(faces[k]), u0, u1, v0, v1)
            pr.Perform(pt); tests += 1
            if pr.IsDone() and pr.NbPoints() > 0:
                dk = pr.LowerDistance()
            else:                       # (no foot inside the face's (u, v) box: the whole surface; none there either, unprojected)
                whole = GeomAPI_ProjectPointOnSurf(pt, BRep_Tool.Surface_s(faces[k])); tests += 1
                dk = whole.LowerDistance() if whole.NbPoints() > 0 else float("nan")
            if np.isnan(dk):
                lost[0] += 1
            elif dk <= EDGE_CORNER_BESIDE * reach[k]:
                dmax = max(dmax, dk); held.append(k)
            else:
                aside += 1
        if len(held) < 2:
            count -= 1
            continue
        ks = held
        dmax /= zoom
        vals.append(dmax)
        if dmax > worst[0]:
            worst = (dmax, c, ks)
    v = np.array(vals) if vals else np.zeros(0)
    t = float(worst[0])
    finite = v[np.isfinite(v)]
    return {"corners": int(count), "max": t, "max_x": t / limit if limit > 0 else None,
            "max_of_size": t / size if size > 0 else None, "past_limit": int((v > limit).sum()),
            "median": float(np.median(finite)) if len(finite) else 0.0,
            "worst_at": [x / zoom for x in original.vertices[worst[1]]] if worst[1] is not None else None,
            "worst_faces": [[int(k), TYPES.get(BRepAdaptor_Surface(faces[k], True).GetType(), "other")] for k in worst[2]],
            "unprojected": int(lost[0]), "set_aside": int(aside), "budget": budget, "unjudged": int(unjudged), "cut": bool(unjudged),
            "seconds": round(time.time() - t0, 1)}


def vertex_tolerances(shape, zoom, limit, size):
    """Shown, not judged (12-14): the reader's tolerance of every vertex in file units: the largest, with _x, _of_size
    and its place, and the count past the strict limit. A vertex tolerance can hide what no edge's does: on
    stepped_shaft_chamfers_coarse a chamfer cone's seam runs 0.0169 past its rim to a vertex of that tolerance, with every edge
    at 1e-7. On the 203 identity cards 94 carry a vertex past the limit."""
    vm = IndexedMap_TopoDS_Shape_TopTools_ShapeMapHasher()
    for v in listed(shape, TopAbs_VERTEX):
        vm.Add(v)
    if not vm.Size():
        return None
    vs = [TopoDS.Vertex(vm.FindKey(i)) for i in range(1, vm.Size() + 1)]
    tol = np.array([BRep_Tool.Tolerance_s(v) for v in vs]) / zoom
    w = int(np.argmax(tol)); t = float(tol[w]); p = BRep_Tool.Pnt_s(vs[w])
    return {"vertices": int(len(tol)), "max": t, "max_x": t / limit if limit > 0 else None,
            "max_of_size": t / size if size > 0 else None, "past_limit": int((tol > limit).sum()),
            "worst_at": [p.X() / zoom, p.Y() / zoom, p.Z() / zoom]}


def _outline_gap(face):
    """The largest gap, in 3D on the face's surface (a periodic u's jump is no gap), between one edge's pcurve end and the next
    one's start along each of the face's wires, in order (BRepTools_WireExplorer)."""
    sa = BRepAdaptor_Surface(face, False)
    worst = 0.0
    for w in listed(face, TopAbs_WIRE):
        ex = BRepTools_WireExplorer(TopoDS.Wire(w), face)
        ends = []
        while ex.More():
            e = ex.Current()
            c2 = BRepAdaptor_Curve2d(e, face)
            a, b = c2.Value(c2.FirstParameter()), c2.Value(c2.LastParameter())
            if e.Orientation() == TopAbs_REVERSED:
                a, b = b, a
            ends.append((np.array(sa.Value(a.X(), a.Y()).Coord()), np.array(sa.Value(b.X(), b.Y()).Coord())))
            ex.Next()
        for i in range(len(ends)):
            worst = max(worst, float(np.linalg.norm(ends[i][1] - ends[(i + 1) % len(ends)][0])))
    return worst


def open_outlines(faces, zoom, limit, size):
    """Shown, not judged (12-14): faces whose outline does not close within the strict limit (_outline_gap), their count,
    kinds, and the largest gap with its face. OCC's volume integrates over the pcurves' domain while a trim test follows the
    outline, so an open outline parts the two (the chamfer cone above: 349.25 against 345.68). On the 203 identity cards 49
    carry one, 40 of them judged good."""
    gaps = []
    for k, f in enumerate(faces):
        try:
            gaps.append((_outline_gap(f) / zoom, k))
        except Exception as e:
            faults.caught(e)
            gaps.append((float("inf"), k))
    if not gaps:
        return None
    g, k = max(gaps)
    return {"faces": int(sum(1 for q, _ in gaps if q > limit)), "max": g, "max_x": g / limit if limit > 0 else None,
            "max_of_size": g / size if size > 0 else None, "worst_face": int(k),
            "kinds": sorted({TYPES.get(BRepAdaptor_Surface(faces[j], True).GetType(), "other") for q, j in gaps if q > limit})}


def _sweep_in_file_units(sw, zoom, limit, size):
    """face_sweep's figures taken out of the frame into file units, each distance also as a multiple of the strict limit and a
    share of the part's size (the terms for every distance)."""
    if not sw or "error" in sw:
        return sw
    out = dict(sw)
    for k in ("spacing", "mesh_edge", "max", "over_depth_max", "chord_left_max", "chord_reach_max", "chord_left_cause",
              "chord_cause_max"):
        if isinstance(out.get(k), float):
            out[k] = out[k] / zoom
            out[k + "_x"] = out[k] / limit if limit > 0 else None
            out[k + "_of_size"] = out[k] / size if size > 0 else None
    if out.get("at"):
        out["at"] = [x / zoom for x in out["at"]]
    for k in ("worst", "over_depth_worst", "chord_left_worst"):
        if out.get(k):
            out[k] = dict(out[k], distance=out[k]["distance"] / zoom, box_length=out[k]["box_length"] / zoom)
    if out.get("chord_reach_at"):
        ra = out["chord_reach_at"]
        out["chord_reach_at"] = dict(ra, at=[x / zoom for x in ra["at"]],
                                     edge_tolerance=ra["edge_tolerance"] / zoom if ra.get("edge_tolerance") else None)
    out["top"] = [dict(t, distance=t["distance"] / zoom, box_length=t["box_length"] / zoom) for t in out.get("top", [])]
    return out


def _rotation():
    """A fixed turn of the axes, so no ray runs along a CAD part's walls or edges."""
    a, b, c = 0.3172, 0.4511, 0.2733
    Rx = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    Ry = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    Rz = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def agree_winding(F, V=None):
    """Triangles turned so that neighbours agree which way they face: (F, how many turned).
    Two triangles meeting at an edge agree when they run along it in opposite directions; an
    edge of any other count says nothing. Each patch joined by such edges keeps the way most of
    its area faces, so a mesh that already agrees comes back unchanged and a body wholly inside
    out stays as it is. A patch that can't agree (a one-sided surface) is left as it was.

    Why turning is safe: on a closed surface only one winding gives a volume that doesn't
    depend on the origin, and it is the region's own, so what it hides is only the file's
    wrong triangles, not a wrong solid: the solid is still compared with that volume."""
    F = np.asarray(F, np.int64)
    m = len(F)
    if not m:
        return F, 0
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    # (each directed edge, its triangle, and which way it runs between the sorted ends)
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    owner = np.tile(np.arange(m), 3)
    forward = e[:, 0] < e[:, 1]
    lo, hi = e.min(axis=1), e.max(axis=1)
    _, inv, cnt = np.unique(lo * (int(F.max()) + 1) + hi, return_inverse=True, return_counts=True)
    inv = inv.ravel()
    two = np.nonzero(cnt[inv] == 2)[0]
    two = two[np.argsort(inv[two], kind="stable")]
    a, b = two[::2], two[1::2]
    if (forward[a] != forward[b]).all():      # (every neighbour agrees already: nearly every mesh)
        return F, 0
    # every triangle twice, as it is (t) and turned (t + m); neighbours that agree link like with
    # like, those that don't link it with turned. A patch that can agree makes two separate
    # copies of itself; one that can't joins them.
    ta, tb = owner[a], owner[b]
    same = forward[a] != forward[b]
    u = np.concatenate([ta[same], ta[same] + m, ta[~same], ta[~same] + m])
    v = np.concatenate([tb[same], tb[same] + m, tb[~same] + m, tb[~same]])
    _, label = connected_components(coo_matrix((np.ones(len(u)), (u, v)), shape=(2 * m, 2 * m)), directed=False)
    as_is, turned = label[:m], label[m:]
    can = as_is != turned
    first = np.minimum(as_is, turned)         # (the two copies' one name)
    flip = can & (as_is != first)             # (one way of agreeing, the copy with the smaller label)
    if V is not None:
        P = np.asarray(V, float)
        weight = 0.5 * np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1)
    else:
        weight = np.ones(m)
    _, patch = np.unique(first, return_inverse=True)
    patch = patch.ravel()
    turned_area = np.bincount(patch, weight * flip)
    whole_area = np.bincount(patch, weight)
    other = turned_area > 0.5 * whole_area    # (most of it would turn: turn the others instead)
    flip = can & (flip != other[patch])
    if not flip.any():
        return F, 0
    out = F.copy()
    out[flip] = out[flip][:, [0, 2, 1]]
    return out, int(flip.sum())


class Enclosure:
    """The region a mesh encloses, from plain ray counting on its own triangles (nothing of
    any converter's code). A closed piece is one whose every edge has an even number of
    triangles, however they face, so open sheets enclose nothing. Rays run straight up in
    turned axes (_rotation), each tested against the triangles over its own cell of an xy
    grid only.

    A point is inside where the winding number is not zero: each crossing counts +1 or -1
    by which way its triangle faces (each piece turned as its outermost piece must be to
    face out), so a piece overlapping itself counts twice there and stays inside, a wall of
    zero thickness (+1 then -1) changes nothing, a cavity (facing in) cancels the body
    round it and a solid sunk in a body adds to it. A piece whose triangles disagree about
    which way they face can't be counted with signs: its crossings count by parity (odd:
    inside) instead (Tuna's Claude's review on #2: parity alone missed a piece overlapping
    itself, -26% on two boxes sharing an edge).

    volume: the length inside along RAYS x RAYS parallel rays across the part, times their
    spacing squared; error: how far half as many rays a side differ from it (the method's
    own error, large where walls are thin against the part's size). None if no piece is
    closed. tiny_voids: corners of cavities holding under VOID_SHARE of their body.

    agree: for a mesh, whose triangles a program may have left facing the wrong way: on the
    shortcut for separate clean pieces, the winding is made to agree (agree_winding) and each
    piece counts by its size. The signed sum alone moved with the origin on a Pi case lid.
    Off for a solid's tessellation, where a face turned the wrong way is the solid's own fault.
    flipped: how many triangles that turned."""

    def __init__(self, V, F, agree=False):
        V = np.asarray(V, float)
        F = np.asarray(F, np.int64)
        F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])]
        self.volume = self.error = None
        self.simple = False
        self.tiny_voids = np.zeros(len(V), bool)
        self.tiny_void_count = 0
        self.flipped = 0
        self.rays_ready = False
        if not len(F):
            return
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        n = len(V)
        e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
        _, label = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)
        piece = label[F[:, 0]]
        es = np.sort(e, axis=1)
        key = es[:, 0] * n + es[:, 1]
        _, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
        odd = (cnt % 2 == 1)[inv.ravel()]                  # (edges of an odd count: an open piece)
        open_piece = np.unique(np.tile(piece, 3)[odd])
        keep = ~np.isin(piece, open_piece)
        if not keep.any():
            return
        # (open pieces holding real volume, a mesh with cracks say: the rays can't count
        # them, so the judge keeps the mesh's own figures)
        a, b, c = (V[F[:, k]] for k in range(3))
        tet = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6
        if abs(tet[~keep].sum()) > ENCLOSED_TOL * max(abs(tet.sum()), 1e-12):
            return
        self.piece = np.unique(piece[keep], return_inverse=True)[1].ravel()
        self.closed_pieces = int(self.piece.max()) + 1
        # (every edge of two triangles and no two pieces' boxes overlapping: nothing can lie
        # in or on anything else, so the region is the mesh's own; no rays needed. Most
        # meshes, among them a 1.1M-triangle scan the rays took 550 s on)
        if (cnt == 2).all():
            boxes = [(V[np.unique(F[keep][self.piece == k])].min(axis=0), V[np.unique(F[keep][self.piece == k])].max(axis=0))
                     for k in range(self.closed_pieces)]
            if not any(np.all(boxes[i][0] < boxes[j][1]) and np.all(boxes[j][0] < boxes[i][1])
                       for i in range(len(boxes)) for j in range(i + 1, len(boxes))):
                self.simple = True
                self.volume = abs(float(tet.sum()))
                if agree:
                    F, self.flipped = agree_winding(F, V)
                    a, b, c = (V[F[:, k]] for k in range(3))
                    tet = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6
                    # (no piece lies in another here, so none is a cavity: each counts by its size)
                    self.volume = float(np.abs(np.bincount(self.piece, tet)).sum())
                self._later = (V, F[keep], self.piece)
                return
        self._prepare(V, F[keep])
        if not self.ambiguous:
            hi = (V @ _rotation().T)[F[keep]][:, :, :2].max(axis=(0, 1))
            self.volume = self._volume(hi, RAYS)
            self.error = abs(self._volume(hi, RAYS // 2) - self.volume)

    def _prepare(self, V, Fk):
        """What the rays need: the triangles in turned axes over their grid, each piece's role."""
        Vr = V @ _rotation().T
        self.T = Vr[Fk]
        lo = self.T[:, :, :2].min(axis=(0, 1))
        hi = self.T[:, :, :2].max(axis=(0, 1))
        self.lo, self.size = lo, float((hi - lo).max()) / CELLS + 1e-12
        tlo = np.floor((self.T[:, :, :2].min(axis=1) - lo) / self.size).astype(int)
        thi = np.floor((self.T[:, :, :2].max(axis=1) - lo) / self.size).astype(int)
        self.grid = {}
        for t in range(len(self.T)):
            for i in range(tlo[t, 0], thi[t, 0] + 1):
                for j in range(tlo[t, 1], thi[t, 1] + 1):
                    self.grid.setdefault((i, j), []).append(t)
        # which way each triangle faces along the rays (+1: up), as the file has it
        nz = np.cross(self.T[:, 1] - self.T[:, 0], self.T[:, 2] - self.T[:, 0])[:, 2]
        self.up = np.sign(nz).astype(np.int64)
        self.ambiguous = False
        self._bodies(Vr, Fk)
        self.rays_ready = True

    def rays(self):
        """Whether ray_lengths can count this mesh: the shortcut for clean pieces builds the
        rays' tables only now, on demand. Not where a mesh's pieces can't be told apart."""
        if not self.rays_ready and getattr(self, "_later", None) is not None:
            self._prepare(*self._later[:2])
        return self.rays_ready and not self.ambiguous

    def _bodies(self, Vr, Fk):
        """Each piece's role. A piece wholly inside another (every sampled corner inside it,
        by its own crossings) is nested in the tightest such piece. Nested and facing the
        other way it is a cavity, or a solid in a cavity; facing the same way, a solid sunk
        in it (toolbox obj_3_top: six boxes inside its lid). Every piece is turned as its
        outermost piece must be to face out, so the signs add up (self.sign). A piece whose
        triangles disagree is counted by parity (self.parity); if such a piece is nested,
        cavity or solid can't be told: self.ambiguous, and the judge keeps the mesh's own
        figures. Cavities under VOID_SHARE of their body: self.tiny_voids (their corners)."""
        n = self.closed_pieces
        corners = [np.unique(Fk[self.piece == k]) for k in range(n)]
        sample = [Vr[c[:: max(1, len(c) // 64)]] for c in corners]
        lo = np.array([Vr[c].min(axis=0) for c in corners])
        hi = np.array([Vr[c].max(axis=0) for c in corners])
        sign, agree, vol = np.zeros(n), np.zeros(n, bool), np.zeros(n)
        for k in range(n):
            P = Fk[self.piece == k]
            a, b, c = (Vr[P[:, i]] for i in range(3))
            vol[k] = np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6
            sign[k] = np.sign(vol[k])
            d = np.concatenate([P[:, [0, 1]], P[:, [1, 2]], P[:, [2, 0]]])
            fwd = d[:, 0] * len(Vr) + d[:, 1]
            agree[k] = np.isin(d[:, 1] * len(Vr) + d[:, 0], fwd).all()
        self.parity = ~agree
        parent = np.full(n, -1)
        for k in range(n):
            best = None
            for j in range(n):
                if j == k or not (np.all(lo[j] <= lo[k]) and np.all(hi[k] <= hi[j])):
                    continue
                if self._inside_piece(sample[k], j, agree[j]).all():
                    size = float(np.prod(hi[j] - lo[j]))
                    if best is None or size < best[0]:
                        best = (size, j)
            if best:
                parent[k] = best[1]
        self.ambiguous = bool(((parent >= 0) & ~agree).any())
        root = np.arange(n)
        for k in range(n):
            while parent[root[k]] >= 0:
                root[k] = parent[root[k]]
        turn = np.where(sign[root] < 0, -1, 1)
        self.sign = self.up * turn[self.piece]
        void = (parent >= 0) & agree & (sign != sign[np.maximum(parent, 0)]) \
            & (np.abs(vol) < VOID_SHARE * np.abs(vol[root]))
        for k in np.nonzero(void)[0]:
            self.tiny_voids[corners[k]] = True
        self.tiny_void_count = int(void.sum())

    def _inside_piece(self, P, k, signed):
        """Which points (turned axes) are inside piece k by its own crossings only: winding
        number not zero, or parity where its triangles disagree."""
        result = np.zeros(len(P), bool)
        for who, ts in self._cells(P):
            ts = ts[self.piece[ts] == k]
            if not len(ts):
                continue
            hit, z = self._hits(P[who], ts)
            above = hit & (z > P[who][:, None, 2])
            if signed:
                result[who] = (above * self.up[ts]).sum(axis=1) != 0
            else:
                result[who] = (above.sum(axis=1) % 2) == 1
        return result

    def _hits(self, P, ts):
        """For rays straight up from the points P (m, 3) against triangles ts: (hit (m, k), z (m, k))."""
        A, B, C = self.T[ts, 0], self.T[ts, 1], self.T[ts, 2]
        p = P[:, None, :]
        d = (B[:, 1] - C[:, 1]) * (A[:, 0] - C[:, 0]) + (C[:, 0] - B[:, 0]) * (A[:, 1] - C[:, 1])
        # (an absolute floor, in the mesh's units squared: fine for millimetres or metres,
        # too high for a part saved in microns)
        ok = np.abs(d) > 1e-18
        d = np.where(ok, d, 1.0)
        l1 = ((B[:, 1] - C[:, 1]) * (p[..., 0] - C[:, 0]) + (C[:, 0] - B[:, 0]) * (p[..., 1] - C[:, 1])) / d
        l2 = ((C[:, 1] - A[:, 1]) * (p[..., 0] - C[:, 0]) + (A[:, 0] - C[:, 0]) * (p[..., 1] - C[:, 1])) / d
        l3 = 1 - l1 - l2
        z = l1 * A[:, 2] + l2 * B[:, 2] + l3 * C[:, 2]
        return ok & (l1 >= 0) & (l2 >= 0) & (l3 >= 0), z

    def _cells(self, P):
        cell = np.floor((P[:, :2] - self.lo) / self.size).astype(int)
        keys = cell[:, 0] * 100003 + cell[:, 1]
        for key in np.unique(keys):
            who = np.nonzero(keys == key)[0]
            ts = self.grid.get((int(cell[who[0], 0]), int(cell[who[0], 1])))
            if ts:
                yield who, np.array(ts)

    def inside(self, points):
        """Which points (in the mesh's own axes) lie inside the enclosed region."""
        P = np.asarray(points, float) @ _rotation().T
        result = np.zeros(len(P), bool)
        for who, ts in self._cells(P):
            hit, z = self._hits(P[who], ts)
            hit &= z > P[who][:, None, 2]
            par = self.parity[self.piece[ts]]
            wind = (hit & ~par) @ self.sign[ts]
            counts = np.zeros((len(who), self.closed_pieces), np.int64)
            rows, cols = np.nonzero(hit & par)
            np.add.at(counts, (rows, self.piece[ts][cols]), 1)
            result[who] = (wind != 0) | (counts % 2 == 1).any(axis=1)
        return result

    def _volume(self, hi, rays):
        lo = self.lo
        span = (hi - lo).max()
        h = span / rays
        g = (np.arange(rays) + 0.5) * h
        X, Y = np.meshgrid(lo[0] + g, lo[1] + g, indexing="ij")
        keep = (X.ravel() <= hi[0]) & (Y.ravel() <= hi[1])
        P = np.column_stack([X.ravel()[keep], Y.ravel()[keep], np.zeros(int(keep.sum()))])
        return float(self.ray_lengths(P).sum()) * h * h

    def ray_lengths(self, P):
        """The length inside along a ray straight up (turned axes) through each of the points P."""
        out = np.zeros(len(P))
        for who, ts in self._cells(P):
            hit, z = self._hits(P[who], ts)
            pc, sg = self.piece[ts], self.sign[ts]
            for r in range(len(who)):
                m = hit[r]
                if not m.any():
                    continue
                zs, ps, ss = z[r, m], pc[m], sg[m]
                use = np.ones(len(zs), bool)
                for q in np.unique(ps):
                    on = ps == q
                    # (grazing a piece's rim: its crossings don't add up, so it is left out)
                    if (on.sum() % 2) if self.parity[q] else ss[on].sum():
                        use[on] = False
                if not use.any():
                    continue
                order = np.argsort(zs[use], kind="stable")
                zs, ps, ss = zs[use][order], ps[use][order], ss[use][order]
                # up the ray: below every crossing the winding is 0; past each it drops by its sign
                wind, odd, start, inside = 0, set(), 0.0, False
                for zz, q, s in zip(zs, ps, ss):
                    if self.parity[q]:
                        odd ^= {q}
                    else:
                        wind -= s
                    now = wind != 0 or bool(odd)
                    if now and not inside:
                        start = zz
                    elif inside and not now:
                        out[who[r]] += zz - start
                    inside = now
        return out

    def on_boundary(self, corners, normals, scale):
        """Which mesh corners lie on the enclosed region's boundary: nudged a hair either way
        along the normal of a triangle at the corner, inside on exactly one side (a wall with
        the part on both sides, or a sheet with it on neither, isn't surface a solid has)."""
        # (a wall thinner than 2 x eps, 0.06 mm on a 300 mm part, reads as inside on both
        # sides and is left out of mesh -> solid: harmless at today's sizes)
        eps = BOUNDARY_EPS * max(scale, BOUNDARY_FLOOR)
        return self.inside(corners + eps * normals) != self.inside(corners - eps * normals)


def closure(solids):
    """Sum n dA over each solid's true faces, in mm^2 (the size of the largest solid's vector):
    0 on a closed solid. Read from how OCC's own volume integral moves with its origin, V(P) =
    V(0) - P.C/3, face by face, since the integral about a chosen origin is all it offers."""
    from OCP.BRepGProp import BRepGProp_Domain, BRepGProp_Face, BRepGProp_Vinert
    worst = 0.0
    step = 100.0

    def about(face, P):
        v = BRepGProp_Vinert()
        v.SetLocation(gp_Pnt(*P))
        v.Perform(BRepGProp_Face(face), BRepGProp_Domain(face))
        return v.Mass()

    for solid in solids:
        vec = np.zeros(3)
        for f in listed(solid, TopAbs_FACE):
            f = TopoDS.Face(f)
            base = about(f, (0, 0, 0))
            for k in range(3):
                vec[k] += -3 * (about(f, tuple(step * (i == k) for i in range(3))) - base) / step
        worst = max(worst, float(np.linalg.norm(vec)))
    return worst


def _crossings_inside(ts):
    """The spans inside along a ray from its crossings with one solid, by parity: None if odd.
    The same crossing found on two faces at their shared edge counts once. So does a pair within
    TRUE_SEAM of each other when the count is odd: where edges stray, the two faces of a seam
    overlap in plan by their gap, and a ray through the overlap crosses both (on a pinecil lid,
    planes 0.09 mm apart at one seam: most of its odd rays)."""
    ts = np.sort(np.asarray(ts, float))
    if len(ts) > 1:
        ts = ts[np.concatenate([[True], np.diff(ts) > 1e-6])]
    if len(ts) % 2 and len(ts) > 1:
        gaps = np.diff(ts)
        k = int(np.argmin(gaps))
        if gaps[k] <= TRUE_SEAM:
            ts = np.delete(ts, k + 1)
    if len(ts) % 2:
        return None
    return ts.reshape(-1, 2)


def true_rays(solids, lo, h, nx, ny, R, top, most=TRUE_RAYS_MOST):
    """The length inside the solids along parallel rays, straight up in the turned axes R,
    through the true trimmed faces (IntCurvesFace: no tessellation, no integral). Grid: nx by
    ny rays from lo (x, y) at spacing h, started below top - span: every crossing counted.
    Several solids: the union on each ray, overlaps once. Returns (lengths, odd: rays with an
    odd count on any solid, to be left out) or None if the faces would take more than most tests."""
    from OCP.gp import gp_Dir, gp_Lin
    from OCP.IntCurvesFace import IntCurvesFace_Intersector
    d = R[2]
    work = []
    tests = 0
    for s, solid in enumerate(solids):
        for f in listed(solid, TopAbs_FACE):
            f = TopoDS.Face(f)
            # (the loose box, shape tolerance and all: a stray face still falls within it)
            box = Bnd_Box()
            BRepBndLib.Add_s(f, box)
            c0, c1 = np.array(box.CornerMin().Coord()), np.array(box.CornerMax().Coord())
            c = np.array([[x, y, z] for x in (c0[0], c1[0]) for y in (c0[1], c1[1]) for z in (c0[2], c1[2])]) @ R.T
            i0, i1 = np.floor((c[:, :2].min(axis=0) - lo) / h - 0.5).astype(int), np.ceil((c[:, :2].max(axis=0) - lo) / h - 0.5).astype(int)
            i0 = np.maximum(i0, 0)
            i1 = np.minimum(i1, (nx - 1, ny - 1))
            if (i1 < i0).any():
                continue
            tests += int(np.prod(i1 - i0 + 1))
            work.append((s, f, i0, i1, float(c[:, 2].min())))
    if tests > most:
        return None
    bottom = min((w[4] for w in work), default=0.0) - 1.0
    far = float(top - bottom) + 2.0
    hits = [{} for _ in solids]
    pd = gp_Dir(*d)
    for s, f, i0, i1, _ in work:
        it = IntCurvesFace_Intersector(f, 1e-7)
        for i in range(i0[0], i1[0] + 1):
            x = lo[0] + (i + 0.5) * h
            for j in range(i0[1], i1[1] + 1):
                o = (x * R[0] + (lo[1] + (j + 0.5) * h) * R[1] + bottom * R[2])
                # (OCC throws on the odd ray and face: a crossing not counted, which the odd count sees)
                try:
                    it.Perform(gp_Lin(gp_Pnt(*o), pd), 0.0, far)
                except Exception as e:  # not engine work: a measuring tool, and a bug here must end it
                    if isinstance(e, faults.CODE_ERRORS):
                        raise
                    continue
                if it.IsDone() and it.NbPnt():
                    hits[s].setdefault((i, j), []).extend(it.WParameter(k) for k in range(1, it.NbPnt() + 1))
    out = np.zeros((nx, ny))
    odd = np.zeros((nx, ny), bool)
    for key in set().union(*hits) if hits else ():
        spans = []
        for h_s in hits:
            ts = h_s.get(key)
            if ts:
                pairs = _crossings_inside(ts)
                if pairs is None:
                    odd[key] = True
                else:
                    spans.extend(pairs.tolist())
        if odd[key] or not spans:
            continue
        spans.sort()
        total, cur0, cur1 = 0.0, spans[0][0], spans[0][1]
        for a, b in spans[1:]:
            if a > cur1:
                total += cur1 - cur0
                cur0, cur1 = a, b
            else:
                cur1 = max(cur1, b)
        out[key] = total + cur1 - cur0
    return out, odd


def second_volume(solids, region, reference, rays=TRUE_RAYS):
    """The solid's volume against the mesh's, along the same rays through the solid's true
    faces and through the mesh's triangles: what each ray gets wrong by its place in a thin wall
    it gets wrong on both. Returns a dictionary for the card: error (share of the mesh's volume),
    spread (half the difference between the rays of two chequerboard halves: how sure), odd
    (share of rays with an odd count, left out), and usable (whether it may be believed: few odd
    rays, and the mesh's rays find the mesh's own volume). None if the rays can't count the mesh."""
    if region.volume is None or not region.rays():
        return None
    R = _rotation()
    box = Bnd_Box()
    for s in solids:
        BRepBndLib.Add_s(s, box)
    c0, c1 = np.array(box.CornerMin().Coord()), np.array(box.CornerMax().Coord())
    c = np.array([[x, y, z] for x in (c0[0], c1[0]) for y in (c0[1], c1[1]) for z in (c0[2], c1[2])]) @ R.T
    # (both boxes: material outside the mesh's box must be seen)
    lo = np.minimum(region.lo, c[:, :2].min(axis=0))
    hi = np.maximum(region.T[:, :, :2].max(axis=(0, 1)), c[:, :2].max(axis=0))
    top = float(max(region.T[:, :, 2].max(), c[:, 2].max()))
    for n in (rays, rays // 2, rays // 4):
        h = float((hi - lo).max()) / n
        nx, ny = (int(np.ceil((hi[k] - lo[k]) / h)) for k in (0, 1))
        got = true_rays(solids, lo, h, nx, ny, R, top)
        if got is not None:
            break
    if got is None:
        return None
    step_len, odd = got
    X, Y = np.meshgrid(lo[0] + (np.arange(nx) + 0.5) * h, lo[1] + (np.arange(ny) + 0.5) * h, indexing="ij")
    P = np.column_stack([X.ravel(), Y.ravel(), np.zeros(X.size)])
    mesh_len = region.ray_lengths(P).reshape(nx, ny)
    hit = (step_len > 0) | (mesh_len > 0) | odd
    use = ~odd
    a = float(mesh_len[use].sum())
    if a <= 0:
        return None
    error = float((step_len - mesh_len)[use].sum()) / a
    I, J = np.meshgrid(np.arange(nx), np.arange(ny), indexing="ij")
    half = ((I + J) % 2 == 0)
    a0, a1 = float(mesh_len[use & half].sum()), float(mesh_len[use & ~half].sum())
    if a0 <= 0 or a1 <= 0:
        return None
    e0 = float((step_len - mesh_len)[use & half].sum()) / a0
    e1 = float((step_len - mesh_len)[use & ~half].sum()) / a1
    odd_share = float(odd.sum()) / max(int(hit.sum()), 1)
    found = float(mesh_len.sum()) * h * h
    usable = odd_share <= TRUE_ODD_SHARE and abs(found - reference) <= TRUE_REFERENCE * reference
    return {"error": error, "spread": abs(e0 - e1) / 2, "odd": odd_share, "rays": int(hit.sum()), "spacing": h,
            "mesh": found, "usable": bool(usable)}


CLOSEST_BATCH = 5000    # query points per trimesh closest-point call (memory: candidates per point x batch)
CLOSEST_PAIRS = 2_000_000   # candidate (point, triangle) pairs per trimesh closest-point call (memory only, roughly half a
                            # kilobyte a pair: answers are each point's own, so the batches change no number)


def _closest(mesh, points):
    """trimesh's closest point, a batch of points at a time. Its candidate triangles are
    every triangle whose box holds a point's search box, so a flat face with a long outline,
    tessellated into a few huge thin triangles, hands each point hundreds of them: the P1S
    chute's walls built as planes asked for 40 million pairs at once (932 MB per array) and the
    judge was killed."""
    points = np.asarray(points, dtype=np.float64)
    if CLOSEST_SCALE:
        # (trimesh decides which part of a triangle is nearest against an absolute tol.zero, 1e-12: on a part a
        # thousandth of a millimetre's size it picked the wrong part, and face 62 of test part 2 read 0.26 off the mesh
        # at x0.001 against 0.10 at x1 (a tolerance-free test reads 0.10 at both). Measured one unit across, every
        # scale reads alike; the copy is kept on the mesh for its later calls.)
        s = CLOSEST_SCALE
        held = getattr(mesh, "_unit_copy", None)
        if held is None or held[0] != s:
            held = (s, trimesh.Trimesh(np.asarray(mesh.vertices, np.float64) * s, np.asarray(mesh.faces), process=False))
            mesh._unit_copy = held
        # (over judge_pool's workers inside a judge() call, each point answered by this same _closest_raw: the same arrays)
        q, d, tri = judge_pool.closest(held[1], points * s, _closest_raw)
        return q / s, d / s, tri
    return judge_pool.closest(mesh, points, _closest_raw)


def _candidates(mesh, points):
    """How many triangles trimesh's closest point will weigh for each point (trimesh.proximity.nearby_faces' count, without
    its lists): every triangle whose box meets the box round the point out to the mesh's nearest corner. A point far from
    the mesh takes nearly all of them: a designer STEP that wasn't the mesh's shape put test part 16's 20,000 points at a
    median of 38,000 triangles each, and the judge reached 69 GB (2026-12-11)."""
    from scipy.spatial import cKDTree
    held = getattr(mesh, "_corner_tree", None)
    if held is None:
        held = cKDTree(np.asarray(mesh.vertices)[mesh.referenced_vertices])
        mesh._corner_tree = held
    r = held.query(points)[0] + trimesh.tol.merge
    tree = mesh.triangles_tree
    return np.array([tree.count(np.concatenate([p - d, p + d])) for p, d in zip(points, r)], dtype=np.int64)


def _closest_raw(mesh, points):
    """trimesh's closest point in batches of at most CLOSEST_BATCH points whose candidates add up to at most CLOSEST_PAIRS
    (a point that alone passes it goes alone), in the points' order."""
    points = np.asarray(points, dtype=np.float64)
    if len(points) == 0:
        return trimesh.proximity.closest_point(mesh, points)
    n = _candidates(mesh, points)
    if len(points) <= CLOSEST_BATCH and n.sum() <= CLOSEST_PAIRS:
        return trimesh.proximity.closest_point(mesh, points)
    parts, i = [], 0
    while i < len(points):
        j = i + 1
        total = n[i]
        while j < len(points) and j - i < CLOSEST_BATCH and total + n[j] <= CLOSEST_PAIRS:
            total += n[j]
            j += 1
        parts.append(trimesh.proximity.closest_point(mesh, points[i:j]))
        i = j
    return tuple(np.concatenate([p[k] for p in parts]) for k in range(3))


def judge(mesh_path, step_path, designer=None):
    """The card (_judge), every length measured in the frame and divided back; this module's lengths are set for the call
    and restored after it."""
    g = globals()
    saved = {k: g[k] for k in UNIT_SCALED}
    try:
        with judge_pool.session():      # (the closest-point pool lives for this call only)
            return _judge(mesh_path, step_path, designer)
    finally:
        g.update(saved)


def frame_exponent(d):
    """n such that the diagonal d times 2**n lies in FRAME (0 for an empty part)."""
    if not d > 0 or not math.isfinite(d):
        return 0
    n = int(math.floor(math.log2(FRAME[1] / d)))
    while d * 2.0 ** n >= FRAME[1]:
        n -= 1
    while d * 2.0 ** n < FRAME[0]:
        n += 1
    return n


_PREFIX_MM = {"$": 1000.0, ".KILO.": 1e6, ".HECTO.": 1e5, ".DECA.": 1e4, ".DECI.": 100.0, ".CENTI.": 10.0,
              ".MILLI.": 1.0, ".MICRO.": 1e-3, ".NANO.": 1e-6}
_ENTITY = re.compile(r"#(\d+)\s*=\s*\(([^;]*?)\)\s*;", re.S)
_SI_LENGTH = re.compile(r"SI_UNIT\(\s*([^,\s]+)\s*,\s*\.METRE\.\s*\)")
_CONVERSION = re.compile(r"CONVERSION_BASED_UNIT\(\s*'[^']*'\s*,\s*#(\d+)\s*\)")
_MEASURE = re.compile(r"#(\d+)\s*=\s*LENGTH_MEASURE_WITH_UNIT\(\s*LENGTH_MEASURE\(\s*([^)\s]+)\s*\)\s*,\s*#(\d+)\s*\)\s*;")


def _step_real(x):
    """x as a STEP real: a decimal point always (1.E-05, not 1e-05)."""
    t = repr(float(x)).upper()
    mant, _, exp = t.partition("E")
    if "." not in mant:
        mant += "."
    return mant + ("E" + exp if exp else "")


def framed_step(path, f):
    """A temporary copy of the STEP file read f times larger, every number of the file kept as written: each SI length
    unit becomes a conversion-based unit of its millimetres times f (as an inch is written), so the reader multiplies.
    A length unit that is already conversion-based (an inch, or a test copy's scaled millimetre) gets its factor
    multiplied by f instead, and the SI unit under it is left alone: OpenCascade's reader resolves one level of
    conversion only, and read a unit built on a second as no unit at all (the file's numbers as millimetres).
    Returns (the copy's path, units rewritten), or (None, 0) where no length unit is found."""
    text = open(path, encoding="latin-1", newline="").read()
    ids = re.findall(r"#(\d+)\s*=", text)
    nxt = max(map(int, ids)) + 1 if ids else 1
    factors = set()  # the factor entities of conversion-based length units
    for m in _ENTITY.finditer(text):
        c = _CONVERSION.search(m.group(2)) if "LENGTH_UNIT" in m.group(2) else None
        if c:
            factors.add(c.group(1))
    under, edits = set(), []  # the SI units under them; (start, end, new text)
    for m in _MEASURE.finditer(text):
        if m.group(1) in factors:
            under.add(m.group(3))
            edits.append((m.start(2), m.end(2), _step_real(float(m.group(2)) * f)))
    for m in _ENTITY.finditer(text):
        body = m.group(2)
        if "LENGTH_UNIT" not in body or m.group(1) in under:
            continue
        u = _SI_LENGTH.search(body)
        if not u or u.group(1) not in _PREFIX_MM:
            continue
        a, b, c = nxt, nxt + 1, nxt + 2
        nxt += 3
        edits.append((m.start(), m.end(),
                      f"#{m.group(1)} = ( CONVERSION_BASED_UNIT('FRAME',#{a}) LENGTH_UNIT() NAMED_UNIT(#{b}) );\n"
                      f"#{a} = LENGTH_MEASURE_WITH_UNIT(LENGTH_MEASURE({_step_real(_PREFIX_MM[u.group(1)] * f)}),#{c});\n"
                      f"#{b} = DIMENSIONAL_EXPONENTS(1.,0.,0.,0.,0.,0.,0.);\n"
                      f"#{c} = ( LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.,.METRE.) );"))
    if not edits:
        return None, 0
    out, last = [], 0
    for a, b, new in sorted(edits):
        out.append(text[last:a])
        out.append(new)
        last = b
    out.append(text[last:])
    fd, tmp = tempfile.mkstemp(suffix=".step")
    os.close(fd)
    with open(tmp, "w", encoding="latin-1", newline="") as fh:
        fh.write("".join(out))
    return tmp, len(edits)


def read_framed(path, f, ceiling):
    """The STEP file's shape in the frame, and how it got there ("units rewritten" or "scaled after reading", when the
    file names no SI length unit: then the reader healed at the file's own size)."""
    tmp, n = framed_step(path, f) if f != 1.0 else (None, 0)
    try:
        if tmp is not None:
            return quiet(read, tmp, ceiling), f"units rewritten ({n})"
        shape = quiet(read, path, ceiling / f)
        if shape is None or shape.IsNull() or f == 1.0:
            return shape, "as read"
        t = gp_Trsf()
        t.SetScale(gp_Pnt(0, 0, 0), f)
        return BRepBuilderAPI_Transform(shape, t, True).Shape(), "scaled after reading"
    finally:
        if tmp is not None:
            try:
                os.remove(tmp)
            except OSError:  # not engine work: a temporary file left behind
                pass


def _set_lengths(d):
    """This module's lengths as shares of the diagonal d (in the frame)."""
    globals().update(DEFLECTION=DEFLECTION_SHARE * d, CRACK=CRACK_SHARE_OF_SIZE * d, TRUE_SEAM=TRUE_SEAM_SHARE * d,
                     RETRIES=tuple((s * d, ang) for s, (_, ang) in zip(RETRIES_SHARE, RETRIES)),
                     COVERED_SLACK=COVERED_SLACK_SHARE * d * d, CLOSEST_SCALE=1.0 / d if d > 0 else None)


# the card's fields that carry lengths, by power (divided back by the frame's factor to that power)
_POWERS = {"volume_occ": 3, "volume_occ_tri": 3, "volume_tess": 3, "mesh_volume": 3, "mesh_volume_raw": 3,
           "mesh_volume_file": 3, "enclosed_volume": 3, "enclosed_error": 3, "volume_solids_enclosed": 3,
           "volume_tri": 3, "volume_adaptive": 3, "closure_mm2": 2, "deflection": 1}
_STATS = ("mesh_to_solid", "mesh_to_solid_area", "solid_to_mesh", "solid_to_mesh_sag", "mesh_to_solid_raw")


def _divide_back(card, f):
    for k, p in _POWERS.items():
        if isinstance(card.get(k), (int, float)) and not isinstance(card.get(k), bool):
            card[k] = card[k] / f ** p
    for k in _STATS:
        if isinstance(card.get(k), dict):
            card[k] = {q: (v / f if isinstance(v, float) else v) for q, v in card[k].items()}
    if isinstance(card.get("volume_tri_bound"), dict):
        card["volume_tri_bound"] = {q: v / f ** 3 for q, v in card["volume_tri_bound"].items()}
    sv = card.get("second_volume")
    if isinstance(sv, dict):
        if isinstance(sv.get("spacing"), (int, float)):
            sv["spacing"] = sv["spacing"] / f
        if isinstance(sv.get("mesh"), (int, float)):
            sv["mesh"] = sv["mesh"] / f ** 3


def _judge(mesh_path, step_path, designer=None):
    t0 = time.time()
    card = {"step": step_path, "exists": os.path.exists(step_path)}
    if not card["exists"]:
        return card
    card["file_mb"] = round(os.path.getsize(step_path) / 1e6, 3)
    # (the mesh first: its diagonal sets the frame; it is read without trimesh's processing, which welds corners within an
    # absolute 1e-8, and processed in the frame)
    raw = load_mesh(mesh_path, process=False)
    V0, F0 = np.asarray(raw.vertices, np.float64), np.asarray(raw.faces)
    diag = float(np.linalg.norm(np.ptp(V0, axis=0))) if len(V0) else 0.0
    n = frame_exponent(diag)
    zoom = 2.0 ** n          # (the frame's factor: f is taken by the loops over faces below)
    original = trimesh.Trimesh(V0 * zoom, F0, process=True)
    d = diag * zoom
    _set_lengths(d)
    read_as = (step_path, zoom, READ_CEILING_SHARE * d)   # (how the shape was read: the cause pool's workers read it the same way)
    shape, how = read_framed(*read_as)
    card["frame"] = {"factor": zoom, "exponent": n, "band": list(FRAME), "diagonal": diag, "step": how,
                     "note": "every length measured with the part scaled by the factor, and divided back"}
    card["read_ok"] = shape is not None and not shape.IsNull()
    if not card["read_ok"]:
        return card
    faces = [TopoDS.Face(f) for f in listed(shape, TopAbs_FACE)]
    shells = listed(shape, TopAbs_SHELL)
    solids = listed(shape, TopAbs_SOLID)
    card.update(faces=len(faces), shells=len(shells), solids=len(solids),
                open_shells=sum(not BRep_Tool.IsClosed_s(s) for s in shells))
    # (edges and vertices counted once each, however many faces share them)
    card["edges"] = _count_unique(shape, TopAbs_EDGE)
    card["vertices"] = _count_unique(shape, TopAbs_VERTEX)
    t = time.time()
    # (valid means a solid OCC's checker passes: a file of shells alone passes BRepCheck and is no solid, which the
    # engine says too, "This is not a solid"; the checker's own word stays on the card)
    card["brepcheck_valid"] = bool(BRepCheck_Analyzer(shape).IsValid())
    card["valid"] = card["brepcheck_valid"] and bool(solids)
    card["check_s"] = round(time.time() - t, 1)

    types, triangles = {}, 0
    for f in faces:
        kind = TYPES.get(BRepAdaptor_Surface(f, False).GetType(), "other")
        types[kind] = types.get(kind, 0) + 1
        if kind == "plane":
            wires = listed(f, TopAbs_WIRE)
            if len(wires) == 1 and len(listed(wires[0], TopAbs_EDGE)) == 3:
                triangles += 1
    card["types"] = types
    card["triangles"] = triangles

    # (each solid's own: VolumeProperties starts its props afresh, so one props across a loop
    # held only the last solid's: 4.09 mm^3 of two, 4,832 of 5,050 on a multi-solid part)
    card["volume_occ"] = 0.0
    for s in solids:
        props = GProp_GProps()
        BRepGProp.VolumeProperties_s(s, props)
        card["volume_occ"] += props.Mass()
    # (OCC's adaptive rule too, shown beside the triangles' sum with a flag where the two part past its bound; 12-14. They disagree
    # both ways: on stepped_shaft_chamfers_coarse the triangles match the design's analytic volume and both OCC rules are
    # 3.3e-4 high)
    card["volume_adaptive"] = 0.0
    for s in solids:
        props = GProp_GProps()
        try:
            BRepGProp.VolumeProperties_s(s, props, VOLUME_EPS)
        except Exception as e:
            faults.caught(e)
            card["volume_adaptive"] = None
            break
        card["volume_adaptive"] += props.Mass()

    card["mesh_triangles"] = len(original.faces)
    card["mesh_volume"] = card["mesh_volume_raw"] = abs(float(original.volume))
    t = time.time()
    region = Enclosure(original.vertices, original.faces, agree=True)
    card["enclosed_volume"] = region.volume
    # (the mesh's own volume with its winding agreed first: a patch facing the wrong way moves
    # the file's signed sum with the origin. The file's figure stays on the card)
    agreed, flipped = (None, region.flipped) if region.simple else agree_winding(original.faces, original.vertices)
    if region.simple:
        file_figure, fixed = card["mesh_volume"], region.volume
    elif flipped:
        P = np.asarray(original.vertices)
        file_figure = card["mesh_volume"]
        fixed = abs(float(np.einsum("ij,ij->i", P[agreed[:, 0]], np.cross(P[agreed[:, 1]], P[agreed[:, 2]])).sum()) / 6)
    else:
        file_figure = fixed = card["mesh_volume"]
    card["mesh_flipped"] = int(flipped)
    # (only if it moves: a mesh that agrees keeps trimesh's figure to the last digit)
    if abs(fixed - file_figure) > 1e-9 * max(file_figure, 1e-12):
        card["mesh_volume_file"] = file_figure
        card["mesh_volume"] = card["mesh_volume_raw"] = fixed
    # (the rays' own error: the same count with half as many rays a side; large where walls
    # are thin against the part's size)
    card["enclosed_error"] = region.error
    # (the rays' figure only where it differs from the exact one by more than their method
    # error: a mesh of separate clean pieces keeps its exact volume and every corner)
    tangled = bool(region.volume) and not region.simple and abs(region.volume - card["mesh_volume_raw"]) > ENCLOSED_TOL * card["mesh_volume_raw"]
    if tangled:
        card["mesh_volume"] = region.volume
    card["enclosed_s"] = round(time.time() - t, 1)
    card["deflection"] = DEFLECTION
    # (a triangle budget from the part: BUDGET_K x the mesh's triangles, or the diagonal's count of deflections if more;
    # over it, the tessellation is coarser and the card says so: fit_deflection)
    budget = BUDGET_K * max(len(original.faces), 1.0 / DEFLECTION_SHARE)
    card["deflection"], fitted = fit_deflection(shape, DEFLECTION, budget)
    if fitted:
        fitted["budget_k"] = BUDGET_K
        card["deflection_budget"] = fitted
    # (coarse_faces, unmeshed_faces: what these measurements stand on, when the mesher couldn't
    # finish a face at DEFLECTION)
    tess, owner, suspects = tessellate(shape, faces, card["deflection"], notes=card)
    card["uncovered_faces"] = len(suspects)
    # (each triangle's measured distance from its face, once: the volume's bound and exact_max's both stand on it)
    uv = card.pop("_uv", None)
    uv = uv if uv is not None and len(uv) == len(tess.vertices) and np.isfinite(uv).all() else None
    sag = fidelity.triangle_sag(faces, tess.vertices, tess.faces, owner, uv) if len(tess.faces) else None
    parts = card.pop("_tri_volume", None)
    tri_volume = volume_from_triangles(parts, tess, sag) if parts else {"volume": None, "why": "not measured"}
    # (a diagnostic only: BRepMesh can cover a face partly, and a sum over a surface
    # with a hole depends on the origin: Rak N 48,543 mm^3 here, OCC's own 49,215)
    card["volume_tess"] = abs(float(tess.volume)) if len(tess.faces) else 0.0
    # OCC's volume from the same triangulation, closed shells only: right where the exact
    # integration goes astray (solids sewn across gaps: a bracket 46,537 vs 62,669)
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props, True, False, True)
    card["volume_occ_tri"] = abs(props.Mass())
    # (the solid's figure: its triangles' own sum, with its bound; volume_occ (OCC's fixed rule) and volume_occ_tri are
    # shown only. A face with no triangles leaves the volume unmeasured)
    card["volume_tri"] = tri_volume["volume"]
    if tri_volume["volume"] is None:
        card["volume_unmeasured"] = {k: v for k, v in tri_volume.items() if k != "volume"}
    else:
        card["volume_tri_bound"] = {k: tri_volume[k] for k in ("bound", "sag", "gap")}
        va, vt = card.get("volume_adaptive"), tri_volume["volume"]
        if va is not None and vt:
            card["volume_parting"] = {"share": (abs(va) - vt) / vt, "past_bound": bool(abs(abs(va) - vt) > tri_volume["bound"] + PARTING_ROUNDING * vt)}
    mv = card["mesh_volume"]
    if mv and solids and card["volume_tri"] is not None:
        raw = card["mesh_volume_raw"]
        sums = (card["volume_tri"],)
        bound = tri_volume["bound"]
        card["volume_error_raw"] = min(((v - raw) / raw for v in sums), key=abs) if raw else None
        # (several solids: the volume they enclose together, overlaps once, against what the
        # mesh encloses; a sum would count solids pressed into each other twice)
        together = None
        measured = True
        if len(solids) > 1:
            welded = trimesh.Trimesh(tess.vertices, tess.faces, process=False)
            welded.merge_vertices(digits_vertex=7)
            together = Enclosure(welded.vertices, welded.faces).volume
            measured = together is not None
            # (as for the mesh: the rays' figure only where solids overlap by more than its error)
            if together and abs(together - card["volume_tri"]) <= ENCLOSED_TOL * card["volume_tri"]:
                together = None
        card["volume_solids_enclosed"] = together
        errors = [(v - mv) / mv for v in ((together,) if together else sums)]
        if tangled and not measured:
            # (the solids' tessellation leaves gaps, so the rays can't count their overlaps,
            # and their sum is right against the mesh's union only if they don't overlap:
            # against the triangles' sum too, like with like, and the nearer counts. The
            # companion enclosure's twelve solids, which copy the mesh's overlaps, read +13%
            # against its union alone; stl2curves' three on obj_1_Assembly, which don't,
            # -1.3% against the triangles' sum alone. OCC's Boolean fuse is no way round it:
            # on the companion 24,907, 0 or 15,031 mm^3 by its fuzzy value)
            errors += [(v - raw) / raw for v in sums]
        card["volume_errors"] = errors
        # the nearer of the two (the mesh's figure and its triangles' sum, where both are counted)
        card["volume_error"] = min(errors, key=abs)
        # (read against the triangles' own bound: an error within GOOD_VOLUME only with the bound on top, as for the
        # rays' second look; the bound as a share of the mesh's volume goes on the card)
        card["volume_error_bound"] = bound / mv
        if (together is None and len(errors) == 1
                and abs(card["volume_error"]) - card["volume_error_bound"] <= GOOD_VOLUME
                < abs(card["volume_error"]) + card["volume_error_bound"]):
            # (unsure: a second look at finer angles, on a copy, within the tessellation's budget; one solid's own
            # triangles only, as the figure is theirs alone)
            settled = settle_volume(shape, card["deflection"], budget, mv,
                                    dict(tri_volume, triangles=len(tess.faces)))
            card["volume_settle"] = {k: settled[k] for k in ("angle", "steps", "settled", "stopped")}
            card["volume_settle"]["first"] = {"error": card["volume_error"], "bound": card["volume_error_bound"]}
            card["volume_tri"], card["volume_tri_bound"]["bound"] = settled["volume"], settled["bound"]
            card["volume_error"] = card["volume_errors"][0] = settled["error"]
            card["volume_error_bound"] = settled["bound"] / mv
            if card["volume_error_raw"] is not None:
                card["volume_error_raw"] = (settled["volume"] - raw) / raw
        if GOOD_VOLUME < abs(card["volume_error"]) and abs(card["volume_error"]) - card["volume_error_bound"] <= GOOD_VOLUME:
            # (a fail the bound straddles: the figure stays, a fail, and says it is unsure)
            card["volume_error_unsure"] = card["volume_error"]
        if abs(card["volume_error"]) <= GOOD_VOLUME < abs(card["volume_error"]) + card["volume_error_bound"]:
            card["volume_error_unsure"] = card["volume_error"]
            card["volume_error"] = float(np.copysign(abs(card["volume_error"]) + card["volume_error_bound"],
                                                     card["volume_error"]))
        # a second look only if the first figures would fail a closed, valid solid and its faces
        # don't close: there both figures go astray (the integral moves with its origin, and the
        # tessellation's edges sit up to their tolerance off the surface)
        if abs(card["volume_error"]) > GOOD_VOLUME and card["valid"] and not card["open_shells"]:
            t = time.time()
            box = Bnd_Box()
            BRepBndLib.Add_s(shape, box)
            reach = 0.5 * float(np.linalg.norm(np.array(box.CornerMax().Coord()) - np.array(box.CornerMin().Coord())))
            shut = closure(solids)
            card["closure_mm2"] = shut
            card["closure_share"] = shut * reach / 3 / mv
            if card["closure_share"] > CLOSURE_SHARE:
                rays = second_volume(solids, region, mv)
                card["second_volume"] = rays
                # (if it can be believed it replaces the first figures, since they are what's
                # astray. It passes only if it is sure, its spread included: the rays measure the
                # true faces, so a solid truly off still fails on them)
                if rays and rays["usable"]:
                    card["volume_error_first"] = card["volume_error"]
                    sure = abs(rays["error"]) + rays["spread"]
                    card["volume_error"] = rays["error"] if sure <= GOOD_VOLUME else float(np.copysign(sure, rays["error"]))
            card["second_volume_s"] = round(time.time() - t, 1)
    else:
        card["volume_error"] = card["volume_error_raw"] = None

    if len(tess.faces):
        n = SAMPLES if len(original.faces) < BIG else SAMPLES // 4
        rng = np.random.default_rng(0)
        corners = original.vertices
        pick = rng.choice(len(corners), n, replace=False) if len(corners) > n else np.arange(len(corners))
        corners = corners[pick]
        _, d1, tri1 = _closest(tess, corners)
        d1, re1 = exact_max(shape, corners, d1, tri1, tess, owner, faces, uv, sag=sag)
        card["internal_share"] = 0.0
        # (tiny voids, cavities under VOID_SHARE of their body, are left out: a solid may drop
        # them, as both engines do where they touch other surfaces. 341board: twelve turns of
        # thread running on past six blind holes' floors, 0.02% of its volume but 6.8% of its
        # corners, failed the part though the rest lies within 0.12 mm)
        void = region.tiny_voids[pick]
        card["tiny_voids"] = region.tiny_void_count
        card["void_share"] = round(float(void.mean()), 4)
        # (each reading that leaves mesh points out of the distances is shown with its count, of how many measured: kept
        #  and shown on the card, so nothing is silently left out)
        card["corners_measured"] = int(len(pick))
        card["void_corners"] = int(void.sum())
        # (a simple mesh, every edge on two triangles and no pieces overlapping, can hold no wall inside the part or
        # crack: those readings don't run on it, and leave nothing out)
        card["mesh_simple"] = bool(region.simple)
        card.update(internal_corners=0, crack_corners=0, internal_area_points=0, crack_area_points=0)
        if tangled or void.any():
            card["mesh_to_solid_raw"] = stats(d1)
        if void.any() and not void.all():
            corners, d1, pick = corners[~void], d1[~void], pick[~void]
        if region.volume is not None and not region.simple:
            # (only corners on the enclosed region's boundary, on every mesh the rays counted, as
            # for the area points below, not only tangled ones: a wall inside the part isn't surface
            # a correct solid has, and it leaves the volume adding up when it has the part on both
            # sides. test part 2: a two-sided sheet 0.4 under a top face, 4% of the points, every
            # one inside the solid, read as the part's max (2026-12-09). A point is
            # left out only when it is also inside the solid, so a missing feature still counts)
            # (a triangle's normal at each corner, either way up: the boundary test tries both
            # sides; found only here, trimesh's corner-to-triangle table is slow on big meshes)
            F = np.asarray(original.faces)
            first = np.full(len(original.vertices), -1)
            first[F[::-1].ravel()] = np.repeat(np.arange(len(F))[::-1], 3)
            own = np.maximum(first[pick], 0)
            normals = original.face_normals[own]
            # (tested from a point a quarter of the way into the corner's triangle: a corner sits on
            # edges, where a step along one triangle's normal lands on the next wall's plane and the
            # rays' count can go either way. test part 2: 523 of the sheet's 11,314 corners read as
            # boundary from the corner, none from inside the triangle; 1,103 of the 1,104 corners
            # within 0.05 of the solid stay boundary)
            probe = corners + CORNER_INTO * (original.triangles_center[own] - corners)
            keep = region.on_boundary(probe, normals, float(np.ptp(original.vertices, axis=0).max()))
            gone = buried(shape, corners, ~keep)
            card["internal_outside_solid"] = int((~keep & ~gone).sum())
            card["internal_share"] = round(float(gone.mean()), 4)
            card["internal_corners"] = int(gone.sum())
            if gone.any() and not gone.all():
                card.setdefault("mesh_to_solid_raw", stats(d1))
                corners, d1, pick = corners[~gone], d1[~gone], pick[~gone]
        if not tangled and region.volume and not region.simple and touches_itself(original):
            # (a hairline crack's walls have the part on both sides, a little way off, and so
            # aren't surface a correct solid has either: on the drybox axle 6% of the corners,
            # where the thread and the tube it was pressed on lie 0.01 mm apart. Too few count
            # for nothing, which leaves ordinary thin slots alone. See cracks.py)
            F = np.asarray(original.faces)
            first = np.full(len(original.vertices), -1)
            first[F[::-1].ravel()] = np.repeat(np.arange(len(F))[::-1], 3)
            normals = original.face_normals[np.maximum(first[pick], 0)]
            walls = region.inside(corners + CRACK * normals) & region.inside(corners - CRACK * normals)
            walls = buried(shape, corners, walls)
            card["crack_share"] = round(float(walls.mean()), 4)
            card["crack_corners"] = int(walls.sum()) if CRACK_SHARE <= walls.mean() < 1 else 0
            if CRACK_SHARE <= walls.mean() < 1:
                card.setdefault("mesh_to_solid_raw", stats(d1))
                d1, pick = d1[~walls], pick[~walls]
                # mesh -> solid by area: points spread over the mesh's triangles by area, as solid ->
        # mesh is, with each triangle's chordal sag allowed for (a point inside a curved
        # facet lies off the true surface by up to that). Corners alone miss an error inside
        # a big triangle (mmm thinmix mix_b016: flat triangles 0.5-1.4 mm off the solid,
        # corners clean) and count a crumpled patch of tiny triangles many times over (Solar
        # Arm Mount: 360 triangles, 15% of its corners): found by Duvdivan's Claude, 10-31.
        sp, stri = trimesh.sample.sample_surface(original, n, seed=0)
        sp, stri = np.asarray(sp), np.asarray(stri)
        card["area_points_measured"] = int(len(sp))
        _, d3, tri3 = _closest(tess, sp)
        csag = chordal_sag(original)[stri]
        d3, re3 = exact_max(shape, sp, d3, tri3, tess, owner, faces, uv, less=csag, sag=sag)
        raw3, sag3, i3 = d3.copy(), csag.copy(), np.arange(len(d3))  # (rule 1 shows these, and i3 follows the cuts)
        d3 = np.maximum(0.0, d3 - csag)
        corners_of = np.asarray(original.faces)[stri]
        svoid = region.tiny_voids[corners_of].all(axis=1)
        card["void_area_points"] = int(svoid.sum()) if not svoid.all() else 0
        if svoid.any() and not svoid.all():
            sp, d3, stri, i3 = sp[~svoid], d3[~svoid], stri[~svoid], i3[~svoid]
        # (only points on the enclosed region's boundary, on every mesh the rays counted, not
        # only tangled ones: a big triangle of a wall inside the part has its corners on the solid's
        # surface but its middle in the material, so area points there read far off. P1S
        # riser bodies: 9-11% of the area points 3-8 mm off, 99.8% of them inside the solid,
        # corners clean; the mesh isn't "tangled" because its volume still adds up)
        # (a simple mesh, every edge on two triangles and no pieces overlapping, has no such
        # walls; one the rays couldn't count, with open pieces holding volume, can't be told)
        card["internal_area_share"] = 0.0
        if region.volume is not None and not region.simple:
            skeep = region.on_boundary(sp, original.face_normals[stri], float(np.ptp(original.vertices, axis=0).max()))
            sgone = buried(shape, sp, ~skeep)
            card["internal_area_outside_solid"] = int((~skeep & ~sgone).sum())
            skeep = ~sgone
            card["internal_area_share"] = round(1 - float(skeep.mean()), 4)
            card["internal_area_points"] = int(sgone.sum())
            if skeep.any():
                # (the points go with their distances, so the crack test below sees the same points: before 12-11
                # only d3 was cut, the crack mask no longer matched it, and a crack's walls by area were kept)
                sp, d3, stri, i3 = sp[skeep], d3[skeep], stri[skeep], i3[skeep]
        if region.volume and not region.simple and "crack_share" in card and CRACK_SHARE <= card["crack_share"] < 1:
            # (a crack's walls by area too: they are 41% of the drybox axle's mesh)
            sn = original.face_normals[stri]
            swall = region.inside(sp + CRACK * sn) & region.inside(sp - CRACK * sn)
            swall = buried(shape, sp, swall)
            if not swall.all():
                card["crack_area_points"] = int(swall.sum())
                d3, i3 = d3[~swall], i3[~swall]
        pts, tri2 = trimesh.sample.sample_surface(tess, n, seed=0)
        pts = np.asarray(pts, float)
        moved, took, puv, preach = [], [], None, None
        if uv is not None and len(pts):
            # (each point's (u, v) from its triangle's nodes, by its barycentric weights: see on_surfaces)
            tri3 = np.asarray(tess.triangles[tri2], float)
            bary = trimesh.triangles.points_to_barycentric(tri3, pts)
            puv = np.einsum("ij,ijk->ik", bary, uv[np.asarray(tess.faces)[tri2]])
            preach = np.linalg.norm(tri3 - np.roll(tri3, 1, axis=1), axis=2).max(axis=1)
        pts = on_surfaces(pts, owner[tri2], faces, moved, uvs=puv, reach=preach, at_uv=took)
        card["solid_to_mesh_outside_trim"] = moved[0]
        card["solid_to_mesh_at_uv"] = took[0] if took else 0
        _, d2, near2 = _closest(original, pts)
        card["mesh_to_solid"] = stats(d1)
        card["mesh_to_solid_area"] = stats(d3)
        card["solid_to_mesh"] = stats(d2, sampled=True)
        card["solid_to_mesh_sag"] = stats(np.maximum(0.0, d2 - chordal_sag(original)[near2]), sampled=True)
        card["rechecked"] = [int(re1), int(re3)]
        # rule 1, in file units
        floor = file_floor(mesh_path, V0, F0)
        # (the limit is never below what the measuring tool resolves: OpenCascade's Precision::Confusion in the frame, 12-11, on the first cards: the known shapes' STLs carry about 12
        # digits, so 8 x their floor was 6.93e-11, below it. The card says which set the limit, and shows both)
        from OCP.Precision import Precision
        resolution = Precision.Confusion_s() / zoom
        limit = max(STRICT_FLOOR * floor, resolution)
        limit_by = "file precision" if STRICT_FLOOR * floor >= resolution else "measuring resolution"
        size = diag
        crease = np.zeros(len(original.vertices), bool)
        if len(original.faces) > 1:
            sharp = original.face_adjacency_angles > np.radians(SMOOTH_BEND[1])
            crease[np.asarray(original.face_adjacency_edges)[sharp].ravel()] = True
        edge = crease[pick]
        sag2 = chordal_sag(original)[near2]
        card["rule1"] = {"strict_limit": limit, "strict_floor": STRICT_FLOOR, "floor": floor, "size": size,
                         "file_limit": STRICT_FLOOR * floor, "resolution": resolution, "limit_set_by": limit_by,
                         "allowance": ALLOWANCE_NOTE,
                         "corners_interior": rule(d1[~edge] / zoom, limit, size), "corners_edge": rule(d1[edge] / zoom, limit, size),
                         "between": shown(raw3[i3] / zoom, sag3[i3] / zoom, limit, size),
                         "solid_to_mesh": shown(d2 / zoom, sag2 / zoom, limit, size, sampled=True),
                         "picked": PICKED}
        try:
            card["edge_tolerance"] = edge_tolerances(shape, faces, zoom, limit, size)
        except Exception as e:
            faults.caught(e)
            card["edge_tolerance"] = {"error": f"{type(e).__name__}: {e}"}
        for key, fn in (("vertex_tolerance", lambda: vertex_tolerances(shape, zoom, limit, size)),
                        ("open_outlines", lambda: open_outlines(faces, zoom, limit, size)),
                        ("edge_corners", lambda: edge_corners(original, pick, tess, owner, faces, zoom, limit, size))):
            try:
                card[key] = fn()
            except Exception as e:
                faults.caught(e)
                card[key] = {"error": f"{type(e).__name__}: {e}"}
        try:
            sw = face_sweep(faces, original, tess, owner, limit * zoom, uv=uv, read_as=read_as)
        except Exception as e:
            faults.caught(e)
            sw = {"error": f"{type(e).__name__}: {e}"}
        card["face_sweep"] = _sweep_in_file_units(sw, zoom, limit, size)
        if designer:
            try:
                card["rule2"] = compare_designer(shape, faces, tess, owner, designer, zoom, limit, pts, owner[tri2], original)
            except Exception as e:
                faults.caught(e)
                card["rule2"] = {"error": f"{type(e).__name__}: {e}"}
    card.pop("_uv", None)
    _divide_back(card, zoom)
    card["judge_version"] = judge_version()
    card["judge_s"] = round(time.time() - t0, 1)
    return card


def _count_unique(shape, kind):
    """How many distinct sub-shapes of a kind (an edge shared by two faces once). OCP 8 offers no shape map here, so
    they are bucketed by OCC's own shape hash and told apart by IsSame."""
    from OCP.TopTools import TopTools_ShapeMapHasher
    h, buckets = TopTools_ShapeMapHasher(), {}
    for x in listed(shape, kind):
        b = buckets.setdefault(h(x), [])
        if not any(y.IsSame(x) for y in b):
            b.append(x)
    return sum(len(b) for b in buckets.values())


def _floor(V, F):
    """The file's floor (precision.of_mesh: the least its writing can state), in file units."""
    try:
        from mmm import precision
    except ImportError:
        from mmm import precision
    return float(precision.of_mesh(V, F, [], writer=precision.read_writer(V)).floor())


def file_floor(mesh_path, V, F):
    """The file's floor in file units, from how the file wrote its numbers. A 3MF object's corners are float64 numbers
    once placed, so their own format says nothing (test part 12: 2.8e-14 on a 127-unit part, the limit then the measuring
    resolution): there the floor is the engine's (merged._plate_reading, pipeline._declare), each object's
    values as written carried to where they are placed, the loosest of them. Any other file: _floor, from its values."""
    if not str(mesh_path).lower().endswith(".3mf"):
        return _floor(V, F)
    try:
        from mmm import precision
        from .read3mf import read_3mf
    except ImportError:
        from mmm import precision
        from mms2c.read3mf import read_3mf
    objects, raws = read_3mf(mesh_path, with_raw=True)
    named = []
    for (name, *_), elems in zip(objects, raws):
        for raw, unit, M in elems:
            r = raw[np.isfinite(raw).all(axis=1)]
            w = precision.read_writer(r) if len(r) else None
            if w is not None:
                named.append((name, precision.placed(w, unit, M, float(np.abs(r).max()))))
    w = precision.loosest(named)
    if w is None:
        return _floor(V, F)
    top = float(np.abs(V).max())
    return max(float(precision.of_mesh(V, np.zeros((0, 3), int), [], writer=w).floor()), float(w.floor_terms(top)))


def _face_params(face):
    """A face's kind and the numbers that fix its surface (none for B-splines and the rest)."""
    a = BRepAdaptor_Surface(face, True)
    t = a.GetType()
    kind = TYPES.get(t, "other")
    xyz = lambda q: np.array(q.Coord())
    if t == GeomAbs_Plane:
        g = a.Plane()
        return kind, {"axis": xyz(g.Axis().Direction()), "point": xyz(g.Location())}
    if t == GeomAbs_Cylinder:
        g = a.Cylinder()
        return kind, {"axis": xyz(g.Axis().Direction()), "point": xyz(g.Location()), "radius": g.Radius()}
    if t == GeomAbs_Cone:
        g = a.Cone()
        return kind, {"axis": xyz(g.Axis().Direction()), "point": xyz(g.Apex()), "angle": g.SemiAngle()}
    if t == GeomAbs_Sphere:
        g = a.Sphere()
        return kind, {"point": xyz(g.Location()), "radius": g.Radius()}
    if t == GeomAbs_Torus:
        g = a.Torus()
        return kind, {"axis": xyz(g.Axis().Direction()), "point": xyz(g.Location()), "major": g.MajorRadius(),
                      "minor": g.MinorRadius()}
    return kind, {}


def _param_diff(kind, a, b, f, limit):
    """How two faces of one kind differ: lengths in file units (and multiples of the strict limit), angles in degrees."""
    out = {}
    if "axis" in a and "axis" in b:
        c = abs(float(np.dot(a["axis"], b["axis"])))
        out["axis_degrees"] = float(np.degrees(np.arccos(min(1.0, c))))
    if kind == "plane":
        out["offset"] = abs(float(np.dot(a["axis"], b["point"] - a["point"]))) / f
    elif kind in ("cylinder", "torus"):
        w = b["point"] - a["point"]
        out["axis_apart"] = float(np.linalg.norm(w - np.dot(w, a["axis"]) * a["axis"])) / f
    elif kind in ("cone", "sphere"):
        out["point_apart"] = float(np.linalg.norm(b["point"] - a["point"])) / f
    for k in ("radius", "major", "minor"):
        if k in a and k in b:
            out[k] = abs(a[k] - b[k]) / f
    if "angle" in a and "angle" in b:
        out["angle_degrees"] = abs(float(np.degrees(a["angle"] - b["angle"])))
    for k in [k for k in out if not k.endswith("degrees")]:
        out[k + "_x"] = out[k] / limit if limit > 0 else None
    return out


def overlay_gap(mesh, pts):
    """The median gap from designer points to the mesh, a share of the mesh's size: from the mesh's nearest corners first
    (never less than the gap, so enough when it is small), else exactly on its triangles for OVERLAY_POINTS of them."""
    from scipy.spatial import cKDTree
    V = np.asarray(mesh.vertices)
    size = float(np.linalg.norm(np.ptp(V, axis=0))) or 1.0
    g = float(np.median(cKDTree(V).query(pts)[0])) / size
    if g <= OVERLAY_SHARE:
        return g
    sub = pts[np.random.default_rng(0).choice(len(pts), min(OVERLAY_POINTS, len(pts)), replace=False)]
    return float(np.median(_closest(mesh, sub)[1])) / size


def compare_designer(shape, faces, tess, owner, designer_path, f, limit, our_pts, our_face, mesh=None):
    """Rule 2: the designer's faces against ours, matched by where they lie, with nothing read from the mesh. Points
    spread by area over each designer face (at least FACE_POINTS each) go to our nearest face; points on ours go to the
    nearest designer face. A designer face and one of ours that each send MATCH_SHARE of their points to the other are a
    pair (one to one); a designer face whose points spread over several of ours is split; one sharing its face of ours
    with other designer faces is merged. Distances in file units. A designer that doesn't overlay the mesh (OVERLAY_SHARE)
    isn't its shape: nothing is paired, and the card says so (NO_OVERLAY) with how far off it lies."""
    dshape, how = read_framed(designer_path, f, READ_CEILING_SHARE * float(np.linalg.norm(np.ptp(np.asarray(tess.vertices), axis=0))))
    if dshape is None or dshape.IsNull():
        return {"error": "the designer's STEP doesn't read"}
    dfaces = [TopoDS.Face(x) for x in listed(dshape, TopAbs_FACE)]
    # (the same triangle budget as ours, from the same mesh: fit_deflection)
    dd, dfit = fit_deflection(dshape, DEFLECTION, BUDGET_K * max(len(mesh.faces) if mesh is not None else 0,
                                                                 1.0 / DEFLECTION_SHARE))
    dtess, downer, _ = tessellate(dshape, dfaces, dd)
    n = SAMPLES if len(dtess.faces) < BIG else SAMPLES // 4
    pts, tri = trimesh.sample.sample_surface(dtess, n, seed=0)
    pts, which = np.asarray(pts), downer[np.asarray(tri)]
    if mesh is not None:
        gap = overlay_gap(mesh, pts)
        if gap > OVERLAY_SHARE:
            size = float(np.linalg.norm(np.ptp(np.asarray(mesh.vertices), axis=0)))
            return {"designer": designer_path, "read": how, "refused": NO_OVERLAY, "designer_faces": len(dfaces),
                    "gap": gap * size / f, "gap_of_size": round(gap, 4), "overlay_share": OVERLAY_SHARE}
    # (every designer face measured: a small face the area sampling misses gets its triangles' centres)
    have = np.bincount(which, minlength=len(dfaces))
    extra_p, extra_w = [], []
    C = np.asarray(dtess.triangles_center)
    for k in np.nonzero(have < FACE_POINTS)[0]:
        idx = np.nonzero(downer == k)[0][:FACE_POINTS - int(have[k])]
        extra_p.append(C[idx])
        extra_w.extend([k] * len(idx))
    if extra_p:
        pts = np.vstack([pts] + extra_p)
        which = np.concatenate([which, np.array(extra_w, dtype=np.int64)])
    pts = on_surfaces(pts, which, dfaces)
    dist = fidelity.exact_distances(shape, pts)[0] / f
    ours = owner[_closest(tess, pts)[2]]
    back = downer[_closest(dtess, np.asarray(our_pts))[2]]
    our_face = np.asarray(our_face)
    D, O = len(dfaces), len(faces)
    top_o, share_o = np.full(D, -1), np.zeros(D)
    for k in range(D):
        m = which == k
        if m.any():
            c = np.bincount(ours[m], minlength=O)
            top_o[k], share_o[k] = int(c.argmax()), float(c.max() / m.sum())
    top_d, share_d = np.full(O, -1), np.zeros(O)
    for j in range(O):
        m = our_face == j
        if m.any():
            c = np.bincount(back[m], minlength=D)
            top_d[j], share_d[j] = int(c.argmax()), float(c.max() / m.sum())
    rows, counts = [], {}
    dkinds = [_face_params(x) for x in dfaces]
    okinds = {}
    for k in range(D):
        props = GProp_GProps()
        BRepGProp.SurfaceProperties_s(dfaces[k], props)
        j = int(top_o[k])
        kind, pa = dkinds[k]
        if j < 0:
            status = "unmeasured"
        elif share_o[k] < MATCH_SHARE:
            status = "split"
        elif top_d[j] == k and share_d[j] >= MATCH_SHARE:
            status = "one_to_one"
        else:
            status = "merged"
        row = {"face": k, "kind": kind, "area": props.Mass() / f ** 2, "status": status, "ours": j,
               "share": round(float(share_o[k]), 4)}
        m = which == k
        if m.any():
            row["distance"] = stats(dist[m])
        if j >= 0:
            if j not in okinds:
                okinds[j] = _face_params(faces[j])
            okind, pb = okinds[j]
            row["our_kind"] = okind
            if status == "one_to_one" and okind == kind and pa and pb:
                row["differs"] = _param_diff(kind, pa, pb, f, limit)
        key = status + ("_same_kind" if row.get("our_kind") == kind else "_other_kind") if status == "one_to_one" else status
        counts[key] = counts.get(key, 0) + 1
        rows.append(row)
    area = sum(r["area"] for r in rows) or 1.0
    by_area = {}
    for r in rows:
        key = r["status"] + ("_same_kind" if r.get("our_kind") == r["kind"] else "_other_kind") if r["status"] == "one_to_one" else r["status"]
        by_area[key] = by_area.get(key, 0.0) + r["area"] / area
    designer_kinds = {}
    for kind, _ in dkinds:
        designer_kinds[kind] = designer_kinds.get(kind, 0) + 1
    return {"designer": designer_path, "read": how, "designer_faces": D, "designer_kinds": designer_kinds, "our_faces": O,
            "counts": counts, "area_shares": {k: round(v, 4) for k, v in by_area.items()},
            "distance": stats(dist), "match_share": MATCH_SHARE, "faces": rows,
            **({"deflection_budget": dict(dfit, budget_k=BUDGET_K)} if dfit else {})}


def load_mesh(path, process=True):
    """The mesh as a trimesh. A 3MF project is read with the engine's own reader (every
    object its build prints, placed and scaled as printed): trimesh's 3MF reader needs
    networkx, which the pinned environment doesn't have, so every 3MF part got an error
    scorecard, graded bad (found by Duvdivan's Claude on Bravo, 2026-10-30)."""
    if str(path).lower().endswith(".3mf"):
        try:
            from .read3mf import read_3mf
        except ImportError:                 # (run as a script: compare/bench/judge.py)
            from mms2c.read3mf import read_3mf
        objects = read_3mf(path)
        if not objects:
            raise ValueError(f"{path}: no printed object in the 3MF file")
        pts, tris, start = [], [], 0
        for _, P, T, _ in objects:
            pts.append(P)
            tris.append(T + start)
            start += len(P)
        return trimesh.Trimesh(np.vstack(pts), np.vstack(tris), process=process)
    return trimesh.load(path, force="mesh", process=process)


def verdict(card):
    """(good, close, sound, score) for a scorecard. sound: it reads back as valid closed solids with no open shell, its
    volume within GOOD_VOLUME of the mesh's. close: rule 1's interior corners within the strict limit at CLOSE_SHARE
    (a part of flat faces only: its edge corners). Points between corners and on the solid are shown, not judged
. score: minus the corners' p99, in multiples of the strict limit."""
    vol = card.get("volume_error")
    sound = bool(card.get("read_ok") and card.get("valid") and card.get("solids") and not card.get("open_shells")
                 and vol is not None and abs(vol) <= GOOD_VOLUME)
    r = card.get("rule1") or {}
    # (a part of flat faces only has no corner off a crease: its edge corners stand in, all on exact edges there)
    ways = [w for w in (r.get("corners_interior") or r.get("corners_edge"),) if w]
    close = bool(ways) and all(w.get("within", 0.0) >= CLOSE_SHARE for w in ways)
    worst = max((w["p99_x"] for w in ways if w.get("p99_x") is not None), default=1e9)
    return sound and close, close, sound, -worst


def main(argv):
    mesh_path, step_path, out = argv[:3]
    rest = argv[3:]
    designer = rest[rest.index("--designer") + 1] if "--designer" in rest else None
    try:
        card = judge(mesh_path, step_path, designer)
    except Exception as e:  # not engine work: a scorecard that says why, rather than none
        card = {"step": step_path, "error": f"{type(e).__name__}: {e}"}
    with open(out, "w") as f:
        json.dump(card, f, indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])
