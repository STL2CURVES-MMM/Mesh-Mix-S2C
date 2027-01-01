# Modified 2026-12-30 (with EFF_TESS_SHAPE=1 beside it in cad.py, speed only): _true_to_face hands on what it judged a face's first triangles by, and
# same_triangles says from it whether the same face with another stated tolerance gets the very same ones.
# Modified 2026-12-30 (speed only): with EFF_CHECK_NEAR=1 the face rule asks only the faces near enough how far a corner is from the
# shape (_NearFaces); with EFF_CHECK_POOL=1 the check's faces are meshed and held against their surfaces in the worker processes (_faces_in_workers), and
# the triangles' sag is measured against the faces as read back from their text in every mode, which moves its last digits (_sag_as_meshed). Later the same day: no face asked or written twice, the texts read here while the workers are at it, no piece over POOL_PIECE faces, a time limit from the last piece back.
# Modified 2026-12-30 (with EFF_CHECK_LOOPS=1, speed only): four loops over triangles and points written cheaper, the same numbers to the last bit
# (_true_to_face, sample_on_faces, _SeededFace.distance, triangle_sag). Since the same evening a fifth:
# which mesh triangle a far point of a freeform face lies over is worked out for all of them together (_nearest_under, _under).
# Modified 2026-12-30 (with DESIGN_SAG_FACING=1): the sag the face rule allows a freeform face is read from the mesh triangle that
# faces as the surface does there, not from the first one in the file that the point lies over (_face_off_d4).
# Modified 2026-12-30 (EFF_ROUND_CORES, off by default in the code, standing on; the same numbers): the points drawn on the faces are sorted by
# face once, not looked through once for each face (sample_owned).
# Modified 2026-12-30 (DESIGN_NET_CORNERS, standing on): with the preset Smooth the mesh's corners a net leaves far by its own reading are measured on the finished shape too (_net_corners).
# Modified 2026-12-30 (EFF_SEEDED_KEPT, standing on, speed only): exact_distances keeps the setup of a shape's large faces between two calls (_SEEDED).
# Modified 2026-12-29 (DESIGN_CORNER_FOOT, off by default): the face rule measures a mesh corner to a face by its own foot on
# the face too (_foot): OpenCascade's distance alone called two sound faces 0.15 and 0.46 mm off the mesh.
# Modified 2026-12-29: where a face's finer meshing
# gives nothing, and meshing it again as before gives nothing either, _true_to_face keeps the triangles it already holds (it
# asked None for its triangles, and the whole CAD attempt was lost). No switch: elsewhere nothing changes.
# Modified 2026-12-26 (with MM_S2C_KEPT_CHECK set, off in use): nearest points (EFF_NEAR_MEMO) and the mesh as a surface, where kept, are
# worked out afresh on every hit and compared (keptcheck.py). Unset, nothing changes.
# Modified 2026-12-25: designed_flats takes its size floor as an argument (least); without it nothing changes.
# Modified 2026-12-24 later: EFF_NEAREST_VTK stands ON
# by default (EFF_NEAREST_VTK=0 turns it off); the fallback to the pieces where vtk can't be imported is kept.
# Modified 2026-12-24 (EFF_NEAREST_VTK, OFF by default)
# : Surface.nearest's points the guess leaves far are answered by vtk's compiled cell locator (_nearest_vtk:
# vtkStaticCellLocator names the triangle, the engine's point_triangle_distance gives the distance on the whole triangle, ties go
# to the lowest index within one unit of rounding) instead of the pieces (_refine). Not the same bits as the pieces' answers.
# Where vtk can't be imported (the public app is bundled from its own engine/) it falls back to the pieces, said once (_vtk_usable).
# Modified 2026-12-24 (identical arrays; no switch)
# : the exact refine's pieces are cut by _cut, which makes the same pieces as _subdivide did, corner for
# corner and in the same order (so the same KD-tree and the same answers), about a fifth faster: squared distances without the
# stacked lists, and each piece's centre and radius kept from the level it was finished at instead of computed again.
# Modified 2026-12-18: the check (TESS_TRUE), standing through mms2c.STANDING (DESIGN_TESS_TRUE "1"); "0" turns it off.
# Modified 2026-12-18 later (D4a): the far point is let off when any mesh triangle touching its closest point
# has its corners on the face, not only the one the search names (a tie on an edge marked right coarse known shapes); and a triangle
# bridging this face and a neighbour (a corner on this face, the rest on the shape) is a chord too.
# Modified 2026-12-18 (D4a, DESIGN_FACE_D4A, off by default): a simple face's far point is let off as a chord only when its nearest mesh triangle's corners lie on the face's surface; D4's corner test missed a plane moved along its normal.
# Modified 2026-12-18 (DESIGN_MAX_BOUND, off by default): compare says when its largest distance is only a bound (from the side measured by the quick guess below half the allowance): r["max_bound"], as_dict "max_under", "largest gap under X" in the summary, and the worst point placed on the exactly measured side.
# Modified 2026-12-17 (EFF_NEAR_MEMO=1, off in the code, standing on from the development version of 2026-12-17): Surface.nearest(memo=True) takes a point's answer from a
# memo when a surface of the same content (triangles, samples, spacing) was asked that very point before, with the same k and
# exact_above; the rest are measured as before, each once. The same bits: a point's answer depends on it and the surface alone.
# Modified 2026-12-15 (base item, DESIGN_FAR_OWN=1, off by default): the build's fit check (cad._inaccurate_regions)
# judges each face and region on points of its own (fidelity.sample_owned, own_seed): its mesh corners, and area points from a
# stream keyed to the region's facets or the face's key, at least count / share of them; no stream over the whole shell.
# Modified 2026-12-16 (the same switch): surface_areas, each tessellation triangle's area on its own surface
# (corners and edge midpoints by (u, v)), which sample_owned deals by; place_on_faces.
# Modified 2026-12-15 (with DESIGN_SCAN_FLATS=1, standing on: mms2c/__init__.py STANDING): kind_of applies the never-a-scan rule to the
# engine's other mesh kinds (the judge's here in compare, the front's, screws'), as the Segmenter and the reader do.
# Modified 2026-12-15 (one measurement per field): the rule that a mesh mostly of exactly
# flat facets is never a scan (flats_rule_out_scan, SCAN_COPLANAR, moved here from cad.Segmenter) is one function, which the
# Segmenter and identify's reader call; mesh_kind applies it when the caller measured it (M.flats_rule_out_scan).
# Modified 2026-12-12 (judge fix (b)): exact_distances(classify_once=True), the bench judge's only, classifies
# each distinct foot of a point's seeds once (feet within Precision::Confusion are one), and picks its seeds with one array
# step instead of a loop: on an M6 thread flank (53 outline edges) ~45 seeds a point settle on 3 feet, and the classifier
# was 85-90% of 0.9 s a point. The default (the engine's calls) is unchanged.
# Modified 2026-12-10 (EFF_EXACT_FACE, EFF_EXACT_FACE=0 turns it off): exact_distances' present path
# answers as BRepExtrema_DistShapeShape does, point to face, but sets each face's surface and edge extrema up once per shape and
# classifies the surface's extrema nearest first, only those nearer than the face's outline: the same numbers (0 of 1,200 point-face
# pairs differ on test part 40's bands, 0 on every face of its two builds), where DistShapeShape classified every extremum (17 a point
# on a certified thread band, against 125 edges: 20 ms a point, and 1,300 s for one compare that must measure 28,000 points). As DistanceSS, an edge extremum at a vertex's parameter, within that vertex's tolerance, is left to the vertex
# (isOnBoundary; an edge's end point can lie off its vertex): with that, 0 of about 90,000 mesh corners differ over the 4 test part 2 parts and 13 guards.
# Modified 2026-12-09 (DESIGN_JUDGE_EXACT): compare's mesh -> shape
# maximum is exact to the faces, and the over-limit points' exact answers are held to the triangles' bound too.
# Modified 2026-12-09 (DESIGN_JUDGE_BURIED): compare leaves out mesh
# points on walls buried in the part (inside the mesh's volume on both sides, and inside the finished solid), and says how many.
# Each triangle of the shape's tessellation gets an upper bound on how far it stands off its face (triangle_sag, from the
# face's own surface at the triangulation's (u, v)), and points are measured exactly in descending order until none left
# could beat the exact maximum by its judged distance plus that bound (exact_in_order). No fixed count, no fixed length.
# The bench judge (mms2c/judge.py) uses the same two functions.
# Modified 2026-12-01: EFF_RECHECK_CLEAR_FAIL and EFF_REFINE_SHARE on by default from 5.0.0; =0 for the old way.
# Modified 2026-12-01 (with EFF_REFINE_SHARE=1): Surface.nearest's threads (EFF_NEAREST_SPLIT) each
# refine in runs of REFINE_PAIRS / NEAREST_THREADS pairs: the same numbers, without eight full runs in memory at once.
# Modified 2026-12-01 (with EFF_RECHECK_CLEAR_FAIL=1): judge gives no second look to a fail one
# measure decides by MARGIN past its limit (Verdict.clear_fail).
# Modified 2026-12-01 (EFF_EXACT_SEEDED; =0 for the old pass): exact_distances finds each point's foot on a
# face by a local search from the corners of that face's judge triangles (their (u, v) kept by tessellate), and takes the present global
# search only where the local one can't be sure (EXACT_STATS counts which). On test part 37's five-turn swept faces the global one took
# 2 s a point, 70 minutes for a compare's 2,000. The witnessed seeded answer stands alone on the faces in scope (the present path
#  over-reports there, and seeded alone was never farther, 0 of 838 checked points and 0 of 27,921 re-judged). EFF_EXACT_BOTH=1, for
# measuring only, runs both and keeps the smaller. The verdict says "exact": "seeded" (or "seeded+present"), so results judged so aren't
# set beside results judged the old way.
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
# Modified 2026-12-27: _bend_continues can be asked with a narrower angle (casesag.py).
# Modified 2026-11-03 (planes): the percentiles judge each point against the mesh's coarseness where it is.
# Modified 2026-12-29 (with DESIGN_THREAD_LOOK=1, off by default): on a shape with a thread's faces, exact_distances and
# triangle_sag ask screwlook.py first, which answers for all points at once; compare then measures its farthest points in big blocks;
# tessellate takes a thread face's triangles from it, and the face rule (_face_off_d4) its corners' distances.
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
# Modified 2026-12-18 (behind DESIGN_TESS_TRUE, off): the check's triangles of each face are
# held to the face before they are measured: their flat area may exceed the face's own (adaptive) area by no more than they can
# spill past its outline, and a thin face's triangle centres must lie on it (IntTools_FClass2d); else the face is meshed finer,
# then trimmed to the triangles on it (_true_to_face); the allowance adds each face's largest stated edge tolerance (later
# the same day: the copy's forced 1e-7 edges spill its triangles past the outline by up to that). OpenCascade's mesher filled a 0.01-wide ring's hole (an enclosure)
# , and the check read the ring 22.35 off the mesh.
# Modified 2026-11-22 (efficiency review, speed only, the same numbers): tessellate reads a face's triangles in fewer
# calls where the face has no location, and its notes also say which faces were meshed from the shape itself and how many
# nodes each has (for cad._tessellated_cached).
# Modified 2026-12-18 (behind DESIGN_FACE_D4, off): the face
# rule judges a simple face only at the mesh corners nearest it, and a freeform face by the sag of the mesh triangle under the
# point, both against the part's own tolerance instead of the fixed FACE_OFF_LIMIT (_face_off_d4).
import math
import os
import time

import numpy as np
from . import faults
from . import keptcheck
from . import meshguard
from . import screwlook
from scipy.spatial import cKDTree
import threading as _threading

_NEAREST_SPLIT = os.environ.get("EFF_NEAREST_SPLIT", "1") == "1"   # (profile surfaces) Surface.nearest shares a big call's points out among threads: the same numbers
_NEAREST_SMALL = os.environ.get("EFF_NEAREST_SMALL", "1") == "1"   # (profile surfaces) Surface.nearest's small calls query on one thread (the same numbers)
NEAREST_SMALL_MAX = 5000    # points in a call below which its tree queries run on one thread
NEAREST_SPLIT_MIN = 20000   # points in one call from which they are shared out
NEAREST_THREADS = 8         # threads they are shared among (measured on 16 cores: 8 best, 3.1 times)
_REFINE_SHARE = os.environ.get("EFF_REFINE_SHARE", "1") == "1"   # (on from 5.0.0) each of those threads refines in runs 1/NEAREST_THREADS the size: the same numbers, an eighth of the memory
REFINE_PAIRS = 4_000_000    # (point, piece) pairs one run of _refine measures at once
_PIECES_LOCK = _threading.Lock()
# (EFF_NEAREST_VTK, ON by default since 2026-12-24, on files identical with it on
# and off; "0" turns it off) the points the guess leaves far are answered by vtk's compiled cell
# locator (Surface._nearest_vtk) instead of the pieces (_refine); where vtk can't be imported, the pieces (_vtk_usable)
_NEAREST_VTK = os.environ.get("EFF_NEAREST_VTK", "1") == "1"
_VTK_STATE = []                # (EFF_NEAREST_VTK) [True] once vtk's modules imported, [False] once they could not (said once)
_NEAR_MEMO = os.environ.get("EFF_NEAR_MEMO", "0") == "1"   # speed only: nearest(memo=True) answers points asked before from a memo
NEAR_MEMO_POINTS = 12_000_000   # points all memos hold together (about 48 bytes each); the least recently used surface goes first
_MEMOS = {}                     # (surface content digest, k, exact_above) -> [round last used, hashes (sorted), rows, dist, tri]
_MEMO_ROUND = [0]
_MEMO_K = (np.uint64(0x9E3779B97F4A7C15), np.uint64(0xC2B2AE3D27D4EB4F), np.uint64(0x165667B19E3779F9))


def memo_round():
    """A new round of the fit check: memos used in neither this round nor the last are dropped (a face that changed
    leaves a surface no one asks again)"""
    _MEMO_ROUND[0] += 1
    for key in [key for key, e in _MEMOS.items() if e[0] < _MEMO_ROUND[0] - 1]:
        del _MEMOS[key]


def _row_hash(U):
    """a uint64 mix of each row's three float bits (U: their uint64 view); rows are compared in full after"""
    with np.errstate(over="ignore"):
        h = U[:, 0] * _MEMO_K[0]
        h ^= (U[:, 1] * _MEMO_K[1]) + (h >> np.uint64(29))
        h ^= (U[:, 2] * _MEMO_K[2]) + (h >> np.uint64(31))
    return h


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
# ("D4", off until tested) the face rule against the part's own tolerance, not the fixed
# FACE_OFF_LIMIT. A mesh is inscribed in the design, so a simple face (plane, cylinder, cone, sphere, torus) is judged only at
# the mesh's corners: a corner nearest the face standing past tol off its surface, confirmed by the exact distance to the
# trimmed face and by that face being the shape's nearest there. Points between corners never mark a simple face (they are
# the chords' sag). A freeform face can really bulge between corners, so its sampled points are judged, each allowed tol plus
# the sag of the mesh triangle it lies over (_mesh_sag). The part is poor if any face is marked. Implies VERDICT_FACE
FACE_D4 = os.environ.get("DESIGN_FACE_D4", "0") == "1"
# (D4a, 2026-12-18, off by default; implies D4) a simple face's far point is let off as the chord's sag only when its
# nearest mesh triangle has all three corners on the face's own surface; otherwise the face is marked (_face_off_d4)
D4A = os.environ.get("DESIGN_FACE_D4A", "0") == "1"
FACE_D4 = FACE_D4 or D4A
VERDICT_FACE = VERDICT_FACE or FACE_D4
JUDGE_SURFACE = JUDGE_SURFACE or FACE_D4
# (2026-12-29, off until proven) a mesh corner's distance to the shape is the nearer of
# OpenCascade's and the one to its own foot (_foot), on the face judged and on the face the shape's own triangles say it lies
# nearest. BRepExtrema can miss the foot and give the way to another face: on a torus with its tube wider than its ring the box it
# sorts faces by is wrong. A corner lying on one face was then "nearest" its neighbour, which was called 0.46 mm off the mesh
CORNER_FOOT = os.environ.get("DESIGN_CORNER_FOOT", "0") == "1"
# (2026-12-30) with the preset Smooth, the mesh's corners that a net leaves farther than the tolerance by its own reading are measured
# on the finished shape beside the random points (_net_corners). A pimple 0.4 wide and 0.3 high on a blob 60 across was flattened, 0.26 off for a tolerance of 0.045; the net's
# own log said so, no random point fell on it, and the file was called good. The limits are the face rule's; without FACE_D4 it does nothing
NET_CORNERS = os.environ.get("DESIGN_NET_CORNERS") == "1"
# (2026-12-30, off by default) the sag a freeform face's far point is allowed is read from the mesh triangle it lies over
# that faces as its surface does there, not from the first one in the file: at a rim that can be the flat beside the wall, which allows nothing
SAG_FACING = os.environ.get("DESIGN_SAG_FACING", "0") == "1"
UNDER_PAIRS = 200_000     # pairs of a point and a triangle worked out together (_under): some 5 MB an array
CHECK_LOOPS = os.environ.get("EFF_CHECK_LOOPS", "0") == "1"     # (2026-12-30) speed only: the check's loops over triangles and points in their cheaper form
CHECK_NEAR = os.environ.get("EFF_CHECK_NEAR", "0") == "1"       # (2026-12-30) speed only: a corner's distance to the whole shape is asked of the faces near enough to matter
CHECK_POOL = os.environ.get("EFF_CHECK_POOL", "0") == "1"       # (2026-12-30) speed only: the check's faces are meshed and measured in the worker processes
D4_CHECK = 50           # the farthest corners past a simple face's surface whose exact distance is measured, at most, per face
D4_BEND = (1.0, 40.0)   # degrees: a turn between neighbouring triangles read as curvature for the sag (chord_stats' own)
D4_BLOCK = 20000        # triangles per block in _mesh_sag, which bounds its memory to about D4_BLOCK x a corner's triangles
# compare's largest mesh -> shape distance is exact to the faces (exact_in_order); on by default since 2026-12-09 (DESIGN
# _JUDGE_EXACT=0
# turns it off)
JUDGE_EXACT = os.environ.get("DESIGN_JUDGE_EXACT", "1") == "1"
# (2026-12-18; off by default) the largest distance is said to be a bound ("under X")
# when it comes from a side measured only by the quick guess below half the allowance, and the worst point is then placed on
# the side measured exactly
MAX_BOUND = os.environ.get("DESIGN_MAX_BOUND", "0") == "1"
# compare leaves out mesh points buried in the part: on a wall of the mesh with the mesh's own volume on both sides of it (or
# on neither), and inside the finished solid. Such a wall isn't surface a correct solid has (test part 2: a two-sided sheet
# 0.4 under a face, 4.2% of the points, read as missed detail). A point far off but not shown to be inside the solid still
# counts, so a missing feature does. The share left out is in the result
# ("buried"). DESIGN_JUDGE_BURIED=0 turns it off
JUDGE_BURIED = os.environ.get("DESIGN_JUDGE_BURIED", "1") == "1"
# (standing through mms2c.STANDING; "0" turns it off) the check's triangles of each face held to the face (_true_to_face): OpenCascade's mesher can fill
# a face's hole at some deflections and say it meshed as asked (an enclosure: a plane ring 0.01 wide, area
# 2.04, meshed as the whole disk, 3,314, and read 22.35 off the mesh; at 0.1, 0.02 and 0.01 it came out right)
TESS_TRUE = os.environ.get("DESIGN_TESS_TRUE", "0") == "1"
TESS_TRIES = 3          # finer meshings tried, each a quarter of the last deflection, before a face's triangles are trimmed
TESS_THIN = 4.0         # deflections: a face narrower than this (twice its area over its perimeter) has its triangles classified
TESS_MAX_TRIS = 200000  # triangles: a finer try that gives more stops the tries (a bound on time and memory)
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


POOL_SECONDS = 60.0     # s: when no piece of the check has come back for this long, the pieces still out are done here, under the guard (three times meshguard's limit for one face: a piece holds many)
POOL_PIECE = 200        # faces in a piece, at most: so many of a large part (1,185 faces, 6 workers) came back in 6 to 12 s at the finer look, a fifth of POOL_SECONDS at most. Below that one piece per
                        # worker: four each were slower on 490 faces (2.6 s for 2.2, 3.6 for 3.1) and hardly quicker on 1,185, as each is a file more to write and read


def _check_job(job):
    """In a worker: a share of the check's faces, read from their text, meshed as tessellate does it here and held against their surfaces. For each face (points, triangles,
    (u, v), how it was held to the face and its area, the triangles' sag), or None where the main process has to do it, under its guard."""
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    from .cad import _brep_from_text
    data, deflection, n = job
    comp, faces = _brep_from_text(data), []
    if comp is not None:
        ex = TopExp_Explorer(comp, TopAbs_FACE)
        while ex.More():
            faces.append(TopoDS.Face(ex.Current()))
            ex.Next()
    if len(faces) != n:
        return [None] * n
    notes = {"want_uv": True}
    V, F, own = tessellate_faces(faces, deflection, notes=notes, as_read=True, blown=[False] * n)
    sag = triangle_sag(notes["meshed_from"], V, F, own, notes["uv"])
    bad = set(notes["coarse"]) | set(notes["unmeshed"]) | notes["retried"] | notes["touched"]
    out, base = [], 0
    for k in range(n):
        m = notes["nodes"].get(k)
        if m is None or k in bad:
            out.append(None)
        else:
            mine = own == k
            out.append((V[base:base + m].copy(), F[mine] - base, notes["uv"][base:base + m].copy(), notes.get("tess_true", {}).get(k), notes.get("face_area", {}).get(k), sag[mine]))
        base += m or 0
    return out


def _faces_in_workers(faces, deflection):
    """(EFF_CHECK_POOL) What _check_job says of each of these faces, none of them blown up: {index: (its answer, the face as its text reads back)}; what is missing in
    it is done here, the same way. Each face is meshed as a copy of its own, so its triangles don't depend on the piece it is in, nor on how many workers there are; the
    text is the one _round_trip writes and reads here. While the workers are at it, this process reads the same texts: the points are drawn on what the worker meshed."""
    from OCP.BRep import BRep_Builder
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS, TopoDS_Compound

    from mms2c import workers
    from .cad import TESS_POOL_FACES, _brep_from_text, _brep_text
    if len(faces) < TESS_POOL_FACES or meshguard._learned:
        return {}
    pool = workers.get(wait=False)
    if pool is None or not workers.same_numbers(pool):
        return {}
    n = max(1, min(max(workers.WORKERS, -(-len(faces) // POOL_PIECE)), len(faces) // 2))
    pieces, texts, jobs, out = [range(i, len(faces), n) for i in range(n)], [], [], {}
    try:
        for idx in pieces:
            B, comp = BRep_Builder(), TopoDS_Compound()
            B.MakeCompound(comp)
            for i in idx:
                B.Add(comp, faces[i])
            texts.append(_brep_text(comp))
            jobs.append(pool.submit(_check_job, (texts[-1], deflection, len(idx))))
    except Exception as fault:
        faults.caught(fault)
        workers.broken()
        return {}
    read = []
    for text in texts:
        comp, here = _brep_from_text(text), []
        ex = TopExp_Explorer(comp, TopAbs_FACE) if comp is not None else None
        while ex is not None and ex.More():
            here.append(TopoDS.Face(ex.Current()))
            ex.Next()
        read.append(here)
    for idx, here, answer in zip(pieces, read, workers.answers(jobs, POOL_SECONDS)):
        if answer is not None and len(here) == len(idx):
            out.update((i, (got, face)) for i, got, face in zip(idx, answer, here) if got is not None)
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

    # (a thread's faces make their own triangles, on the surface by how they are made, and stay out of the mesher)
    mine = screwlook.triangles_of(shape, deflection, angle)
    given, read = {}, {}
    if notes is not None and notes.get("in_workers"):
        rest = [i for i, b in enumerate(blown) if not b and i not in mine]
        for k, (got, face) in _faces_in_workers([faces[i] for i in rest], deflection).items():
            given[rest[k]], read[rest[k]] = got, face
    blown = [b or i in mine or i in given for i, b in enumerate(blown)]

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
    # (each face's largest stated edge tolerance, read before it is forced to 1e-7 below: the copy's triangles then
    # follow its 3D edges, which may stand off its own outline by up to that much, and spill past it)
    gaps = _edge_gaps(copy) if TESS_TRUE else None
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
    gap_of = None       # (each face's stated edge gap, by its number here)
    for fi, (orig, gone) in enumerate(zip(faces, blown)):
        if fi in given:
            P, T, uv, how, area, sag = given[fi]
            Vs.append(P)
            Fs.append(T + base)
            ids.append(np.full(len(T), fi, dtype=np.int64))
            UVs.append(uv)
            nodes[fi], meshed_from[fi] = len(P), read[fi]
            notes.setdefault("sag", {})[fi] = sag
            if area is not None:
                notes.setdefault("face_area", {})[fi] = area
            if how is not None:
                notes.setdefault("tess_true", {})[fi] = how
            base += len(P)
            continue
        if fi in mine:
            P, T, uv = mine[fi]
            Vs.append(P)
            Fs.append(T + base)
            ids.append(np.full(len(T), fi, dtype=np.int64))
            UVs.append(uv)
            nodes[fi], meshed_from[fi] = len(P), orig
            if notes is not None and TESS_TRUE:
                notes.setdefault("face_area", {})[fi] = float(_tri_normals(P, T)[1].sum())
            base += len(P)
            continue
        loc = TopLoc_Location()
        tri = None
        if not gone:
            face = TopoDS.Face(copied.Current())
            copied.Next()
            tri = BRep_Tool.Triangulation_s(face, loc)
        keep = None
        if TESS_TRUE and not gone and tri is not None and tri.NbTriangles() > 0:
            if gap_of is None:
                gap_of = {f: (gaps[k] if gaps is not None and k < len(gaps) else 0.0) for k, f in enumerate(kept)}
            gap = gap_of.get(fi, 0.0)
            seen = {}
            tri, keep, how, measures = _true_to_face(face, tri, loc, deflection, angle, gap, seen)
            if notes is not None:
                notes.setdefault("held", {})[fi] = {**seen, "how": how}      # (what the answer hung on: same_triangles)
                notes.setdefault("face_area", {})[fi] = measures[0]
                if how != "true":
                    notes.setdefault("tess_true", {})[fi] = how
                if how == "unsure":
                    coarse[fi] = deflection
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
            if keep is not None:
                # (the triangles off the face, kept out; the nodes stay, unused)
                T = T[keep]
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
            ids.append(np.full(len(T), fi, dtype=np.int64))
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


def _sag_as_meshed(V, F, owner, notes, looks):
    """(EFF_CHECK_POOL) triangle_sag against the very faces that were meshed, as read back from their text: the workers' answers where they gave one, the same
    question asked here for the rest. So the numbers are the same with any number of processes, and with none."""
    given = notes.get("sag", {})
    out, rest = np.zeros(len(F)), np.ones(len(F), bool)
    if given:
        rest = ~np.isin(owner, list(given))
        at = np.nonzero(~rest)[0]           # (a face's triangles lie in a row, the faces in rising order)
        out[at] = np.concatenate([given[k] for k in sorted(given)]) if len(at) else out[at]
    if rest.any():
        out[rest] = triangle_sag(notes["meshed_from"], V, F[rest], owner[rest], notes["uv"], looks)
    return out


def _count_how(how):
    """How many faces each way of _true_to_face's: {"finer": n, "trimmed": n, "unsure": n}."""
    out = {}
    for v in how.values():
        k = v.split(" ")[0]
        out[k] = out.get(k, 0) + 1
    return out


def _tri_nodes(tri, loc):
    """A triangulation's nodes (placed by loc), its triangles (0-based) and its nodes' (u, v), or None for those."""
    n, m = tri.NbNodes(), tri.NbTriangles()
    trsf = loc.Transformation()
    if CHECK_LOOPS and n and loc.IsIdentity():
        P = np.array([tri.Node(i).Coord() for i in range(1, n + 1)])
    else:
        P = np.empty((n, 3))
        for i in range(1, n + 1):
            p = tri.Node(i).Transformed(trsf)
            P[i - 1] = (p.X(), p.Y(), p.Z())
    T = np.empty((m, 3), dtype=np.int64)
    for i in range(1, m + 1):
        a, b, c = tri.Triangle(i).Get()
        T[i - 1] = (a - 1, b - 1, c - 1)
    UV = (np.array([tri.UVNode(i).Coord() if CHECK_LOOPS else (tri.UVNode(i).X(), tri.UVNode(i).Y()) for i in range(1, n + 1)]) if tri.HasUVNodes() else None)
    return P, T, UV


def _edge_gaps(comp):
    """Each face's largest stated edge tolerance in a compound of faces, in order: how far its 3D edges may stand off
    its own outline (its pcurves), which the file states and the reader keeps."""
    from OCP.BRep import BRep_Tool
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    out = []
    ex = TopExp_Explorer(comp, TopAbs_FACE)
    while ex.More():
        e = TopExp_Explorer(ex.Current(), TopAbs_EDGE)
        g = 0.0
        while e.More():
            g = max(g, float(BRep_Tool.Tolerance_s(TopoDS.Edge(e.Current()))))
            e.Next()
        out.append(g)
        ex.Next()
    return out


def _areas(P, T):
    """Each triangle's area: np.cross's and np.linalg.norm's own arithmetic, written out by coordinate."""
    x, y, z = P.T
    a, b, c = T.T
    ux, uy, uz, vx, vy, vz = x[b] - x[a], y[b] - y[a], z[b] - z[a], x[c] - x[a], y[c] - y[a], z[c] - z[a]
    i, j, k = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    return 0.5 * np.sqrt(i * i + j * j + k * k)


def same_triangles(held, gap):
    """(EFF_TESS_SHAPE) Whether a face that differs from one meshed before in its stated tolerances alone gets the very same triangles. The mesher never sees those
    tolerances (tessellate forces them all to 1e-7), so its first triangles are the same, and the largest edge tolerance, ``gap``, only decides in _true_to_face whether
    they are taken. ``held``: what that asked the first time (notes["held"]). Triangles taken as first meshed are taken here if they pass with this gap too; others
    (made finer, trimmed) hang on the gap itself, so only the same gap gives them."""
    if gap == held.get("gap"):
        return True
    if held["how"] != "true" or "over" not in held:
        return False
    allow = (held["deflection"] + gap) * held["outline"]
    return held["over"] <= allow and (not held["thin"] or (held.get("off") is not None and held["off"] <= allow))


def _true_to_face(face, tri, loc, deflection, angle, gap=0.0, seen=None):
    """(DESIGN_TESS_TRUE) The face's triangulation held to the face before the check measures it.
    A mesh of a face may stand off it across the outline by its deflection plus ``gap`` at most, the face's largest stated
    edge tolerance: the check's copy has its edges forced to 1e-7, so its triangles follow the 3D edges, which may stand that
    far off the face's own outline (test part 17's B-spline faces: spills of 0.008-0.012 per unit of outline under stated
    tolerances of 0.026-0.030; with the deflection alone they were trimmed, and the check cost 15 -> 168 s). So its flat area
    may exceed the face's own area (adaptive, BRepGProp) by (deflection + gap) times the perimeter at most. Past
    that, or for a thin face (twice its area over its perimeter under TESS_THIN deflections, where a filled hole hardly shows
    in the area), the triangles' centres are classified on the face (IntTools_FClass2d, in their (u, v)), and those off it
    must hold no more than that allowance. A face that fails is meshed again finer, a quarter of the deflection each time, up
    to TESS_TRIES times; still failing, its triangles are trimmed to those on it ("trimmed"), or, with none on it or no
    (u, v) to tell, measured as they are and counted as coarse ("unsure").
    Returns (tri, keep, how, (area, perimeter)): keep is None or a mask of the triangles to keep; how is "true",
    "finer k", "trimmed" or "unsure". ``seen``, a dict if given, receives what the first triangles were judged by (same_triangles)."""
    from OCP.BRep import BRep_Tool
    from OCP.BRepGProp import BRepGProp
    from OCP.BRepTools import BRepTools
    from OCP.GProp import GProp_GProps
    from OCP.IntTools import IntTools_FClass2d
    from OCP.TopAbs import TopAbs_OUT
    from OCP.gp import gp_Pnt2d

    g = GProp_GProps()
    BRepGProp.SurfaceProperties_s(face, g, 1e-5)
    area = abs(float(g.Mass()))
    g = GProp_GProps()
    BRepGProp.LinearProperties_s(face, g)
    per = float(g.Mass())
    thin = per > 0 and 2.0 * area / per < TESS_THIN * deflection
    cls = None
    off = None
    for k in range(TESS_TRIES + 1):
        d = deflection / 4 ** k
        if k:
            BRepTools.Clean_s(face)
            meshguard.mesh(face, d, False, angle, True)
            again = BRep_Tool.Triangulation_s(face, loc)
            if again is None or again.NbTriangles() == 0 or again.NbTriangles() > TESS_MAX_TRIS:
                # (no finer triangles to be had: the last ones stand, to be trimmed below)
                BRepTools.Clean_s(face)
                meshguard.mesh(face, deflection / 4 ** (k - 1), False, angle, True)
                again = BRep_Tool.Triangulation_s(face, loc)
                if again is not None:
                    tri = again
                # (else the mesher gives none now, though it did before: the triangles in hand stand, and ``off`` is theirs)
                break
            tri = again
        P, T, UV = _tri_nodes(tri, loc)
        a = _areas(P, T) if CHECK_LOOPS else 0.5 * np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1)
        allow = (d + gap) * per
        over = float(a.sum()) - area
        if k == 0 and seen is not None:
            seen.update(gap=gap, deflection=d, outline=per, over=over, thin=thin)
        if not thin and over <= allow:
            return tri, None, ("true" if k == 0 else f"finer {k}"), (area, per)
        if UV is None:
            off = None
            continue
        if cls is None:
            cls = IntTools_FClass2d(face, 1e-7)
        c = UV[T].mean(axis=1)
        # (EFF_CHECK_LOOPS: plain numbers from the start, instead of two taken out of the array a triangle)
        off = np.array([cls.Perform(gp_Pnt2d(u, v)) == TopAbs_OUT for u, v in c.tolist()] if CHECK_LOOPS else
                       [cls.Perform(gp_Pnt2d(float(u), float(v))) == TopAbs_OUT for u, v in c])
        if k == 0 and seen is not None:
            seen["off"] = float(a[off].sum())
        if float(a[off].sum()) <= allow and over <= allow:
            return tri, None, ("true" if k == 0 else f"finer {k}"), (area, per)
    if off is not None and len(off) == tri.NbTriangles() and (~off).any():
        return tri, ~off, "trimmed", (area, per)
    return tri, None, "unsure", (area, per)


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


def designed_flats(V, F, N, A, group, n_groups, least=None):
    """For each group of triangles, each group flat: is it a designed plane, by the mesh's own showing? Yes unless it reads
    as one facet of something curved, most of its outline bending smoothly (FLAT_BEND) into a neighbour of like area
    (FLAT_LIKE). A coarse curve's strips bend into each other and are alike; a real flat is usually many times wider than
    the strips of the fillet beside it. A lone triangle says nothing, being flat whatever it lies on, and a very small
    group stays out (least: mm2 and share of the area, FLAT_LEAST when not given; the case's flat reading gives none, so
    that it reads a part the same at any size). Triangles of no group have group -1.

    Checked against the designers' own STEP files. Of 4,052 flat facets on 110 parts that could join a freeform area (2,543
    planes, 1,509 curved), it calls 2,432 planes right, 93 wrong (227 mm2 against 41,394) and 111 planes curved. Of the 112
    big flat pieces MMM's clusters made into freeform cells on 33 parts, all planes, it calls 102 right and none wrong."""
    least = FLAT_LEAST if least is None else least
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
    return (count >= FLAT_TRIS) & (area >= max(least[0], least[1] * float(A.sum()))) & ~curved


def _bend_continues(N, A, f, g, th, bent, within=None):
    """For each edge between triangles ``f`` and ``g`` (dihedral angle
    ``th``), whether its bend is part of a curve: only where ``bent``, and
    only where the flat facets on both sides (triangles joined across edges
    under FACET_DEG) each bend again, towards another facet, about an axis
    within CONTINUE_DEG (or ``within``) of this edge's and the same way round. A coarse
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
    half = np.radians(CONTINUE_DEG if within is None else within)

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


def _by_face(fid, good):
    """(face, the indices of its points that are good), face by face in rising order."""
    if not CHECK_LOOPS:
        for fi in np.unique(fid):
            yield fi, np.nonzero((fid == fi) & good)[0]
        return
    # (sorted once, instead of all points asked again for every face)
    k = np.nonzero(good)[0]
    k = k[np.argsort(fid[k], kind="stable")]
    faces, start = np.unique(fid[k], return_index=True)
    yield from zip(faces, np.split(k, start[1:]))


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
    few = np.nonzero(have < FACE_MIN_POINTS)[0]
    rows = dict(_by_face(owner, np.isin(owner, few))) if CHECK_LOOPS else {}
    for fi in few:
        k = rows.get(fi, few[:0]) if CHECK_LOOPS else np.nonzero(owner == fi)[0]
        a = area[k]
        if not len(k) or a.sum() <= 0:
            continue
        extra = rng.choice(k, int(FACE_MIN_POINTS - have[fi]), p=a / a.sum())
        if CHECK_LOOPS:
            np.add.at(counts, extra, 1)         # (counted into the one array, not into a new one as long as the mesh for every small face)
        else:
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
    for fi, k in _by_face(fid, np.isfinite(uv).all(axis=1)):
        face = meshed_from.get(int(fi))
        if face is None or not len(k):
            continue
        try:
            s = BRepAdaptor_Surface(face)       # (with the face's location, as its triangulation's nodes)
            if CHECK_LOOPS:
                try:
                    P[k] = [s.Value(a, b).Coord() for a, b in uv[k].tolist()]
                    placed[k] = True
                    continue
                except Exception as fault:
                    faults.caught(fault)        # (one point the surface can't give: the others are placed one by one, as before)
            for i in k:
                P[i] = s.Value(float(uv[i, 0]), float(uv[i, 1])).Coord()
                placed[i] = True
        except Exception as fault:
            faults.caught(fault)
    return P, tri, placed


def own_seed(*parts):
    """A seed made from what a thing is (its facet indices, its face key), so its draw is its own: the same thing gives the
    same points whatever else is drawn beside it, and in whatever order or process (DESIGN_FAR_OWN)."""
    import hashlib

    h = hashlib.blake2b(digest_size=8)
    for p in parts:
        h.update(p if isinstance(p, (bytes, bytearray)) else np.ascontiguousarray(p).tobytes())
    return int.from_bytes(h.digest(), "little")


def surface_areas(V, F, UV, owner, meshed_from, nodes_out=None, sag_out=None):
    """Each triangle's area on its face's own surface: the triangle's corners and its edges' midpoints, by their (u, v),
    evaluated on the face's surface, and the four triangles they make summed, where the triangulation holds (u, v) and
    its face is known; else its flat area. A triangulation's node can stand off the surface it came from where its edge
    does (a node on an edge takes the edge's 3D point, its (u, v) the curve on the face), so a flat triangle can be far
    larger than the surface it stands for: test part 6's thread face, at its run-out, held triangles of 2.6e-3 whose (u, v)
    triangles cover 1.1e-6 of surface, 2,300 times less, and a draw by flat area put every point dealt to them on one
    spot of the surface (DESIGN_FAR_OWN). Checked against the surface's own area element integrated over each (u, v)
    triangle: the share of a draw dealt to the wrong triangles is, on a sphere, a cone to
    its apex, a torus and that thread face, 0.50, 2.4, 0.13 and 0.61% by flat area, 0.50, 2.4, 0.13 and 0.29% by the
    corners alone, 0.13, 0.62, 0.03 and 0.07% with the midpoints; the thread face's worst triangle 5,403, 357 and 179
    times its share. ``nodes_out``, a list if given, receives each node on its surface; ``sag_out`` each triangle's sag,
    how far the surface stands off the triangle of its nodes at its edges' midpoints (0 where it has no (u, v))."""
    from OCP.BRepAdaptor import BRepAdaptor_Surface

    _, area = _tri_normals(V, F)
    if UV is None or meshed_from is None or len(UV) != len(V):
        if nodes_out is not None:
            nodes_out.append(V.astype(float))
        if sag_out is not None:
            sag_out.append(np.zeros(len(F)))
        return area
    owner = np.asarray(owner, dtype=np.int64)
    F = np.asarray(F, dtype=np.int64)
    S = V.astype(float).copy()
    ok = np.isfinite(UV).all(axis=1)
    node_face = np.full(len(V), -1, dtype=np.int64)
    node_face[F.reshape(-1)] = np.repeat(owner, 3)
    # (each edge once: its midpoint's (u, v), on the face its triangle belongs to)
    E = np.sort(np.c_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]].reshape(-1, 2), axis=1)
    ue, einv = np.unique(E, axis=0, return_inverse=True)
    einv = np.asarray(einv).reshape(-1)
    M = 0.5 * (V[ue[:, 0]] + V[ue[:, 1]])
    muv = 0.5 * (UV[ue[:, 0]] + UV[ue[:, 1]])
    e_face = node_face[ue[:, 0]]
    mok = ok[ue].all(axis=1)
    for fi in np.unique(owner):
        face = meshed_from.get(int(fi))
        k = np.nonzero((node_face == fi) & ok)[0]
        ke = np.nonzero((e_face == fi) & mok)[0]
        if face is None or not (len(k) or len(ke)):
            continue
        try:
            sa = BRepAdaptor_Surface(face)
            for i in k:
                S[i] = sa.Value(float(UV[i, 0]), float(UV[i, 1])).Coord()
            for i in ke:
                M[i] = sa.Value(float(muv[i, 0]), float(muv[i, 1])).Coord()
        except Exception as fault:
            faults.caught(fault)
            S[k] = V[k]
            M[ke] = 0.5 * (V[ue[ke, 0]] + V[ue[ke, 1]])
    use = ok[F].all(axis=1) & np.isin(owner, [int(f) for f in meshed_from])
    m = einv.reshape(-1, 3)          # (per triangle: the midpoints of its edges 01, 12, 20)
    A, B, C = S[F[:, 0]], S[F[:, 1]], S[F[:, 2]]
    ab, bc, ca = M[m[:, 0]], M[m[:, 1]], M[m[:, 2]]
    tri = lambda X, Y, Z: 0.5 * np.linalg.norm(np.cross(Y - X, Z - X), axis=1)
    on = tri(A, ab, ca) + tri(ab, B, bc) + tri(ca, bc, C) + tri(ab, bc, ca)
    if nodes_out is not None:
        nodes_out.append(S)
    if sag_out is not None:
        dev = np.linalg.norm(M - 0.5 * (S[ue[:, 0]] + S[ue[:, 1]]), axis=1)
        sag_out.append(np.where(use, dev[m].max(axis=1), 0.0))
    return np.where(use, on, area)


def place_on_faces(P, uv, fid, meshed_from):
    """Each point with a finite (u, v) put on its face's surface there (P altered in place), as the surface draw puts its
    points; returns which were put (DESIGN_FAR_OWN's lattice)."""
    from OCP.BRepAdaptor import BRepAdaptor_Surface

    placed = np.zeros(len(P), dtype=bool)
    fid = np.asarray(fid, dtype=np.int64)
    for fi in np.unique(fid):
        face = meshed_from.get(int(fi)) if meshed_from is not None else None
        k = np.nonzero((fid == fi) & np.isfinite(uv).all(axis=1))[0]
        if face is None or not len(k):
            continue
        try:
            s = BRepAdaptor_Surface(face)
            for i in k:
                P[i] = s.Value(float(uv[i, 0]), float(uv[i, 1])).Coord()
                placed[i] = True
        except Exception as fault:
            faults.caught(fault)
    return placed


def sample_owned(V, F, density, owner, seeds, floor, UV=None, meshed_from=None, area=None):
    """Points on the triangles, drawn per owner (a region, a face) from that owner's own stream (``seeds``: owner -> seed,
    own_seed), so an owner's points don't change when another owner changes (DESIGN_FAR_OWN: the build's fit check drew
    every point from one stream over the whole shell, so a face changed anywhere re-dealt every region's points, and
    regions with a handful of points flipped their verdict on the deal: test part 11's region 1, 10 mesh points, off at 3
    of 11 seeds). Each owner gets about ``density`` points per unit area (Poisson by triangle area), and at least
    ``floor``, the extra spread over its own triangles by area. Owners missing from ``seeds`` get none. With UV and
    meshed_from (as sample_on_faces), each point is put on its face's own surface. ``area``, if given, is each triangle's area to deal by
    (surface_areas: the surface's own, for points put on it). Returns (points, triangle of each, placed, extra): extra
    marks the floor's points, which count for far points and not in shares (as sample_on_faces' floor_out)."""
    from OCP.BRepAdaptor import BRepAdaptor_Surface

    if area is None:
        _, area = _tri_normals(V, F)
    owner = np.asarray(owner, dtype=np.int64)
    order = np.argsort(owner, kind="stable")
    so = owner[order]
    Ps, Ts, Xs = [], [], []
    for o in sorted(seeds):
        lo, hi = np.searchsorted(so, o), np.searchsorted(so, o, side="right")
        k = order[lo:hi]
        a = area[k]
        if not len(k) or a.sum() <= 0:
            continue
        rng = np.random.default_rng(seeds[o])
        counts = rng.poisson(a * density)
        base = counts.copy()
        short = int(floor - counts.sum())
        if short > 0:
            counts = counts + np.bincount(rng.choice(len(k), short, p=a / a.sum()), minlength=len(k))
        t = np.repeat(np.arange(len(k)), counts)
        start = np.repeat(np.cumsum(counts) - counts, counts)
        Xs.append(np.arange(len(t)) - start >= np.repeat(base, counts))
        r1 = np.sqrt(rng.random(len(t)))
        r2 = rng.random(len(t))
        Ps.append(np.c_[1 - r1, r1 * (1 - r2), r1 * r2])
        Ts.append(k[t])
    if not Ts:
        return np.zeros((0, 3)), np.zeros(0, dtype=np.int64), np.zeros(0, dtype=bool), np.zeros(0, dtype=bool)
    W, tri, extra = np.vstack(Ps), np.concatenate(Ts), np.concatenate(Xs)
    P = W[:, :1] * V[F[tri, 0]] + W[:, 1:2] * V[F[tri, 1]] + W[:, 2:] * V[F[tri, 2]]
    placed = np.zeros(len(tri), dtype=bool)
    if UV is not None and meshed_from is not None:
        uv = W[:, :1] * UV[F[tri, 0]] + W[:, 1:2] * UV[F[tri, 1]] + W[:, 2:] * UV[F[tri, 2]]
        fid = owner[tri]
        from . import roundcores
        by = roundcores.by_owner(fid, np.isfinite(uv).all(axis=1)) if roundcores.on("looks") else None
        for fi in np.unique(fid):
            face = meshed_from.get(int(fi))
            k = by(fi) if by is not None else np.nonzero((fid == fi) & np.isfinite(uv).all(axis=1))[0]
            if face is None or not len(k):
                continue
            try:
                s = BRepAdaptor_Surface(face)
                for i in k:
                    P[i] = s.Value(float(uv[i, 0]), float(uv[i, 1])).Coord()
                    placed[i] = True
            except Exception as fault:
                faults.caught(fault)
    return P, tri, placed, extra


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


def _vtk_usable():
    """(EFF_NEAREST_VTK) Whether vtk's modules import here. The public app is bundled from its own engine/ and may leave
    vtkmodules out (this checkout has them through cadquery-ocp): then the switch falls back to the pieces, the same answers
    as with it off, and says so once a process on the error stream. Never a failure."""
    if not _VTK_STATE:
        with _PIECES_LOCK:
            if not _VTK_STATE:
                try:
                    import importlib
                    for name in ("vtkmodules.vtkCommonCore", "vtkmodules.vtkCommonDataModel", "vtkmodules.util.numpy_support"):
                        importlib.import_module(name)
                    _VTK_STATE.append(True)
                except ImportError as e:
                    import sys
                    print(f"EFF_NEAREST_VTK is on, but vtk can't be imported here ({type(e).__name__}: {e}); the exact search "
                          "measures the far points on the pieces instead, as with the switch off", file=sys.stderr, flush=True)
                    _VTK_STATE.append(False)
    return _VTK_STATE[0]


class Surface:
    """A triangle surface that answers "how far is this point from you, and
    which way do you face there"."""

    workers = -1    # threads a query uses: every core, unless a caller asking thousands of small questions knows better
    big_shared = False      # with workers = 1: a call of NEAREST_SPLIT_MIN points or more is shared out among threads all the same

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

    def nearest(self, P, k=8, chunk=100_000, exact_above=0.0, memo=False):
        """Exact distance from each point to the surface, and the triangle
        it is nearest to. (memo: see EFF_NEAR_MEMO)

        First a quick guess: the triangles of the nearest sample points and
        their neighbours (near a corner the nearest samples can all lie on
        other triangles than the thin wedge the point is on). The guess can
        miss: next to long, thin triangles (a cylinder meshed in strips) it
        made a point 0.016 mm from the shape look 0.18 mm away. So then
        every triangle that could be closer than the guess is measured too
        (see _refine), which makes the result exact. Only for points the
        guess puts further than ``exact_above`` away: closer ones are off
        by less than that at most."""
        if memo and _NEAR_MEMO and len(P):
            return self._nearest_memo(P, k, chunk, exact_above)
        if _NEAREST_LOG:
            _nearest_count(self, P)
        if _NEAREST_SPLIT and len(P) >= NEAREST_SPLIT_MIN and (self.workers != 1 or self.big_shared) and _main_process():
            # (EFF_NEAREST_SPLIT: each point's answer depends on that point alone, so the points are shared out among
            # threads, each with its own slice and one thread of its own for the tree's query; the numbers are the
            # same. The tree's query was already on every core; the triangle distances and the choice of the nearest
            # were on one. Third efficiency review's owner question, idle cores: obj_2_REAR, 120,000 points 2.14 >
            # 0.69 s on 8 threads, distances and triangles identical)
            from concurrent.futures import ThreadPoolExecutor
            cuts = np.linspace(0, len(P), NEAREST_THREADS + 1).astype(np.int64)
            with ThreadPoolExecutor(NEAREST_THREADS) as ex:
                # (EFF_REFINE_SHARE: eight threads each refining runs of REFINE_PAIRS at once held 15 GB more than one did:
                # 00003619's recheck peaked at 17.8 GB private, 6.6 GB with the split off (2026-12-01). Each takes an eighth;
                # a point's answer doesn't depend on which run it is measured in)
                pairs = REFINE_PAIRS // NEAREST_THREADS if _REFINE_SHARE else REFINE_PAIRS
                parts = list(ex.map(lambda ab: self._nearest_one(P[ab[0]:ab[1]], k, chunk, exact_above, 1, pairs),
                                    [(int(cuts[i]), int(cuts[i + 1])) for i in range(NEAREST_THREADS)]))
            return np.concatenate([q[0] for q in parts]), np.concatenate([q[1] for q in parts])
        if _NEAREST_SMALL and len(P) < NEAREST_SMALL_MAX:
            # (EFF_NEAREST_SMALL: a small call's tree queries on one thread. Started on every core, the threads cost more
            # than the work: the thread search asks 2,757 calls of about 690 points on obj_2_REAR, 138 ms a call against
            # 37 on one thread, the same answers)
            return self._nearest_one(P, k, chunk, exact_above, 1)
        return self._nearest_one(P, k, chunk, exact_above, self.workers)

    def _memo_key(self, k, exact_above):
        """this surface's content (triangles, the samples its guess starts from, spacing) and the call's settings"""
        if getattr(self, "_digest", None) is None:
            import hashlib
            h = hashlib.blake2b(digest_size=16)
            for a in (self.V, self.F, self.points, self.tri):
                h.update(np.ascontiguousarray(a).tobytes())
            h.update(np.float64(self.spacing).tobytes())
            self._digest = h.digest()
        return (self._digest, int(k), float(exact_above))

    def _nearest_memo(self, P, k, chunk, exact_above):
        """nearest with the memo (EFF_NEAR_MEMO): points asked before come from it, the rest are measured, each once"""
        P = np.ascontiguousarray(P, dtype=np.float64).reshape(-1, 3)
        U = P.view(np.uint64)
        h = _row_hash(U)
        key = self._memo_key(k, exact_above)
        dist = np.empty(len(P))
        tri = np.empty(len(P), dtype=np.int64)
        hit = np.zeros(len(P), dtype=bool)
        e = _MEMOS.get(key)
        if e is not None:
            e[0] = _MEMO_ROUND[0]
            H, R, D, T = e[1], e[2], e[3], e[4]
            i = np.minimum(np.searchsorted(H, h), len(H) - 1)
            hit = (H[i] == h) & (R[i] == U).all(axis=1)
            dist[hit], tri[hit] = D[i[hit]], T[i[hit]]
            if keptcheck.ON and hit.any():
                keptcheck.same("nearest points of the mesh", (dist[hit], tri[hit]), self.nearest(P[hit], k, chunk, exact_above), f"{int(hit.sum())} points")
        m = np.nonzero(~hit)[0]
        if len(m):
            Um = U[m]
            _, first, inv = np.unique(Um, axis=0, return_index=True, return_inverse=True)
            inv = np.asarray(inv).reshape(-1)
            d1, t1 = self.nearest(P[m[first]], k, chunk, exact_above)
            dist[m], tri[m] = d1[inv], t1[inv]
            held = sum(len(x[1]) for x in _MEMOS.values())
            while held + len(first) > NEAR_MEMO_POINTS and _MEMOS:
                old = min(_MEMOS, key=lambda q: _MEMOS[q][0])
                held -= len(_MEMOS.pop(old)[1])
                e = _MEMOS.get(key)
            if held + len(first) <= NEAR_MEMO_POINTS:
                hn, Rn = h[m[first]], Um[first]
                if e is not None:
                    hn, Rn = np.r_[e[1], hn], np.concatenate([e[2], Rn])
                    d1, t1 = np.r_[e[3], d1], np.r_[e[4], t1]
                o = np.argsort(hn, kind="stable")
                _MEMOS[key] = [_MEMO_ROUND[0], hn[o], Rn[o], d1[o], t1[o]]
        return dist, tri

    def _nearest_one(self, P, k, chunk, exact_above, query_workers, pairs=REFINE_PAIRS):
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
            if _NEAREST_VTK and _vtk_usable():
                d, t = self._nearest_vtk(P[far], t)
            else:
                self._refine(P[far], d, t, max_pairs=pairs, query_workers=query_workers if _NEAREST_SMALL else -1)
            dist[far], tri[far] = d, t
        return dist, tri

    def _vtk_setup(self):
        """(EFF_NEAREST_VTK) made once per surface, under the pieces' lock: the triangles as vtk polydata with a
        vtkStaticCellLocator built on them, the triangles by welded corner (start offsets and the list), and the unit of
        rounding of this surface's coordinates (np.spacing of the largest magnitude). Memory: on test part 2's mesh (3,908
        triangles) the locator held 0.24 MB and the polydata 0.4; on test part 1's (17,274) 1.0 and 1.6-1.9 MB
."""
        if getattr(self, "_vtk", None) is None:
            with _PIECES_LOCK:
                if getattr(self, "_vtk", None) is None:
                    from vtkmodules.vtkCommonCore import vtkPoints
                    from vtkmodules.vtkCommonDataModel import vtkCellArray, vtkPolyData, vtkStaticCellLocator
                    from vtkmodules.util import numpy_support as ns
                    pd = vtkPolyData()
                    pts = vtkPoints()
                    pts.SetData(ns.numpy_to_vtk(np.ascontiguousarray(self.V, dtype=np.float64), deep=True))
                    pd.SetPoints(pts)
                    cells = vtkCellArray()
                    cells.SetData(ns.numpy_to_vtkIdTypeArray(np.arange(0, 3 * len(self.F) + 1, 3, dtype=np.int64), deep=True),
                                  ns.numpy_to_vtkIdTypeArray(np.ascontiguousarray(self.F, dtype=np.int64).ravel(), deep=True))
                    pd.SetPolys(cells)
                    loc = vtkStaticCellLocator()
                    loc.SetDataSet(pd)
                    loc.BuildLocator()
                    W = _welded(self.V, self.F)
                    flat = W.ravel()
                    order = np.argsort(flat, kind="stable")
                    start = np.zeros(int(flat.max()) + 2 if len(flat) else 1, dtype=np.int64)
                    np.add.at(start, flat + 1, 1)
                    start = np.cumsum(start)
                    unit = float(np.spacing(np.abs(self.V).max())) if len(self.V) else 0.0
                    self._vtk = (pd, loc, W, start, order // 3, unit)
        return self._vtk

    def _nearest_vtk(self, P, guess):
        """(EFF_NEAREST_VTK) The exact distance from each point to the surface and its triangle, by vtk's compiled cell locator
        (vtkStaticCellLocator.FindClosestPoint, one call a point: vtk 9.6.2 has no batch call that names the closest cell
        exactly; vtkProbeFilter's snap names the cell of the closest VERTEX and was 0.205 off on 47 of the tube's 60,414 points).
        The locator names a triangle; the distance is then the engine's own point_triangle_distance on whole triangles, the
        arithmetic of the guess, so a point's answer does not depend on the pieces' sizes. Against every (point, triangle) pair
        it gave the same distances to the last bit, and a nearest triangle for every point, on the tube's mesh (60,414 points)
        and on a cylinder in 64 full-length strips (20,000).
        TIES, the stated rule: of the triangles within ONE UNIT OF ROUNDING of the least distance (the spacing of the largest
        coordinate magnitude: what a coordinate itself cannot resolve), the LOWEST index. The candidates are the locator's
        triangle, the guess's (``guess``), the triangles across the locator's triangle's edges and, where its closest point is one
        of its corners, every triangle at that corner: a tie between triangles that share no edge or corner (two sheets at the
        same distance) is left to the locator's own choice.
        PYTHON'S LOCK: vtk's calls hold it (one 4.1 s call let a counting thread run 0% of the time), so
        the threads that share a big call (EFF_NEAREST_SPLIT) take their turns through this loop; it is short (2.7 to 5 us a
        point on test part 2 and test part 1 meshes) and starts no threads of its own (vtk's SMP backend here is Sequential)."""
        from vtkmodules.vtkCommonCore import reference
        from vtkmodules.vtkCommonDataModel import vtkGenericCell
        n = len(P)
        if not n:
            return np.empty(0), np.asarray(guess, dtype=np.int64)
        pd, loc, W, start, by_corner, unit = self._vtk_setup()
        t0 = np.empty(n, dtype=np.int64)
        cell = vtkGenericCell()    # this call's own: the locator is shared by the threads
        cp, cid, sid, d2 = [0.0, 0.0, 0.0], reference(0), reference(0), reference(0.0)
        for i, p in enumerate(np.asarray(P, dtype=np.float64).tolist()):
            loc.FindClosestPoint(p, cp, cell, cid, sid, d2)
            t0[i] = cid.get()
        V, F = self.V, self.F
        A, B, C = V[F[t0, 0]], V[F[t0, 1]], V[F[t0, 2]]
        _d0, Q0 = point_triangle_distance(P, A, B, C)
        at = np.full(n, -1, dtype=np.int64)          # the corner (welded vertex) the closest point sits on, if any
        for j, X in enumerate((A, B, C)):
            on = (at < 0) & (Q0 == X).all(axis=1)
            at[on] = W[t0[on], j]
        nb = self.adj[t0]
        rows = [np.arange(n), np.arange(n)]
        cols = [t0, np.asarray(guess, dtype=np.int64)]
        for j in range(3):
            ok = nb[:, j] >= 0
            rows.append(np.nonzero(ok)[0])
            cols.append(nb[ok, j])
        c = np.nonzero(at >= 0)[0]
        if len(c):
            cnt = start[at[c] + 1] - start[at[c]]
            rows.append(np.repeat(c, cnt))
            first = np.repeat(start[at[c]], cnt)
            cols.append(by_corner[first + (np.arange(int(cnt.sum())) - np.repeat(np.cumsum(cnt) - cnt, cnt))])
        pi, tc = np.concatenate(rows), np.concatenate(cols)
        d, _ = point_triangle_distance(P[pi], V[F[tc, 0]], V[F[tc, 1]], V[F[tc, 2]])
        least = np.full(n, np.inf)
        np.minimum.at(least, pi, d)
        tied = d <= least[pi] + unit
        best = np.full(n, np.iinfo(np.int64).max, dtype=np.int64)
        np.minimum.at(best, pi[tied], tc[tied])
        dist, _ = point_triangle_distance(P, V[F[best, 0]], V[F[best, 1]], V[F[best, 2]])
        return dist, best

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
        # (2026-12-24: the centres and radii come from the cut itself, the same values as computed again here before)
        A, B, C, parent, cen, R2 = _cut(self.V, self.F, r_max)
        R = np.sqrt(R2)
        return (cKDTree(cen), A, B, C, parent, float(R.max()) if len(R) else 0.0)

    def _refine(self, P, dist, tri, max_pairs=REFINE_PAIRS, query_workers=-1):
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
            if end - start == 1 and counts[start] > max(max_pairs, REFINE_PAIRS):
                # (a point far from everything: the first answer stays. Judged against REFINE_PAIRS whatever the run size:
                # EFF_REFINE_SHARE's smaller runs must not leave out a point the full run measured)
                start = end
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
    exactly the triangles, so the nearest piece is the nearest triangle.
    (2026-12-24: made by _cut, the same arrays as before.)"""
    return _cut(V, F, r_max)[:4]


def _sq(X, c):
    """squared distance of each row of X from the same row of c (the same bits as ((X - c) ** 2).sum(1))"""
    d = X - c
    d *= d
    return d.sum(1)


def _cut(V, F, r_max):
    """_subdivide's pieces with each piece's centre and radius squared: (A, B, C, parent, centre, radius squared). Level by
    level, the pieces finished at a level first (in the order they stand), then the rest cut across their longest edge, all first
    halves before all second halves; at most 64 levels, the pieces left after them kept as they are. The same corners in the same
    order as the cut has always made (the order sets the KD-tree's, which breaks the refine's exact ties: keep it), with the
    centre as (A + B + C) / 3 and the radius squared as the largest squared corner distance, the values the build computed again."""
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    parent = np.arange(len(F))
    out = []
    r2 = r_max * r_max
    for _ in range(64):
        cen = (A + B + C) / 3.0
        R2 = np.maximum(np.maximum(_sq(A, cen), _sq(B, cen)), _sq(C, cen)) if len(cen) else np.zeros(0)
        big = R2 > r2
        if not big.any():
            out.append((A, B, C, parent, cen, R2))
            break
        small = ~big
        out.append((A[small], B[small], C[small], parent[small], cen[small], R2[small]))
        a, b, c, p = A[big], B[big], C[big], parent[big]
        e = np.argmax([_sq(a, b), _sq(b, c), _sq(c, a)], axis=0)[:, None]
        # the longest edge as a2-b2
        a2 = np.where(e == 0, a, np.where(e == 1, b, c))
        b2 = np.where(e == 0, b, np.where(e == 1, c, a))
        c2 = np.where(e == 0, c, np.where(e == 1, a, b))
        m = 0.5 * (a2 + b2)
        A, B, C, parent = np.vstack([a2, m]), np.vstack([m, b2]), np.vstack([c2, c2]), np.concatenate([p, p])
    else:
        cen = (A + B + C) / 3.0
        R2 = np.maximum(np.maximum(_sq(A, cen), _sq(B, cen)), _sq(C, cen)) if len(cen) else np.zeros(0)
        out.append((A, B, C, parent, cen, R2))
    return tuple(np.concatenate([o[i] for o in out]) for i in range(6))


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
        # (D4's face_off is returned only for a marked face, and carries the limit it was judged by)
        self.face_poor = bool(self.face_off and self.face_off["distance"] > self.face_off.get("limit", FACE_OFF_LIMIT))

    def face_words(self, unit="mm"):
        """The face that makes the result poor, in words for the app's user, or ""."""
        if not getattr(self, "face_poor", False):
            return ""
        f = self.face_off
        at = ", ".join(f"{x:.1f}" for x in f["at"])
        kind = {"bsplinesurface": "freeform (B-spline)", "surfaceofrevolution": "revolved", "surfaceofextrusion": "extruded",
                "offsetsurface": "offset", "beziersurface": "freeform (Bezier)", "othersurface": "curved"}.get(f["kind"], f["kind"])
        return (f"a {kind} face of {f['area']:.2f} {unit}2 stands {f['distance']:.2f} {unit} off the mesh near "
                f"({at}), more than {f.get('limit', FACE_OFF_LIMIT):.3g} {unit}")

    def clear_fail(self):
        """(EFF_RECHECK_CLEAR_FAIL) A fail decided by one measure alone: it stands at least MARGIN past its limit, as a share of
        the limit, so more points can't bring it back under."""
        r = self.r
        if r.get("empty") or r.get("unknown") or "to_shape" not in r:
            return False
        p99 = max(r["to_shape"]["p99"], r["to_mesh"]["p99"]) / self.tol
        p999 = max(r["to_shape"].get("p999", 0.0), r["to_mesh"].get("p999", 0.0)) / self.tol
        ww = max(r["wrong_way"], r["wrong_way_shape"])
        k = 1.0 + self.MARGIN
        return p99 >= k * self.P99_K or p999 >= k * self.P999_K or ww >= k * self.WRONG_WAY_MAX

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
               f"largest gap {'under ' if r.get('max_bound') else ''}{r['worst_distance']:.2g} {unit}")
        gone = (r.get("buried") or {}).get("share", 0.0)
        if gone:
            out += f"; {100 * gone:.2g}% of the mesh lies inside the part (walls inside it) and was left out"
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
        out = {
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
        if r.get("max_bound"):
            # (DESIGN_MAX_BOUND: "max" is then an upper bound, not a measured largest distance; the app says "under")
            out["max_under"] = True
        if (r.get("buried") or {}).get("points"):
            # (the share of the mesh left out as buried in the part, so a part with much of it is seen)
            out["buried"] = round(r["buried"]["share"], 5)
        if EXACT_SEEDED:
            # (which exact pass judged it, on either branch: results judged so aren't set beside results judged the old way)
            out["exact"] = "seeded+present" if EXACT_BOTH else "seeded"
        return out

    def _with_face(self, out):
        """as_dict's fields with the face rule's (DESIGN_VERDICT_FACE): the worst face off the mesh, chords apart, and
        whether it makes the result poor."""
        f = self.face_off
        out["face_poor"] = bool(self.face_poor)
        out["face_off"] = None if f is None else {k: (round(v, 4) if isinstance(v, float) else v) for k, v in f.items()}
        if self.face_poor:
            out["face_words"] = self.face_words()
        return out


def judge(shape, shells, tol, n_points=None, recheck=True, on_recheck=None, corners=None):
    """Verdict for a converted shape against the mesh shells (objects with
    V and F) it was made from.

    When the verdict is uncertain (see Verdict._certainty), a second check
    decides: three times as many points, other ones, and the shape cut into
    finer triangles. ``on_recheck(reason)`` is called first, so the user
    can be told why it takes longer.

    ``corners`` (DESIGN_NET_CORNERS): corners of the mesh to measure beside
    the random points (_net_corners)."""
    meshes = [(s.V, s.F) for s in shells]
    r = compare(shape, meshes, tol, n_points=n_points, corners=corners)
    r.pop("points", None)
    v = Verdict(r, max(float(r.get("allow", tol)), 1e-9))
    if not recheck or r.get("empty") or v.certainty >= Verdict.RECHECK_BELOW:
        return v
    if RECHECK_CLEAR_FAIL and not v.ok and v.clear_fail():
        # (EFF_RECHECK_CLEAR_FAIL: _certainty takes the smallest margin over the three measures, right for a pass, which all three
        # must pass clearly, and wrong for a fail, which one clear failure decides: 00003619's first smooth fit, 99% within 1.64
        # mm against a bar of 0.42, was checked again for 69 s and 19 GB over a doubt about directions. A
        # second look moves p99 by under 5% of the tolerance (28 gate rechecks, 2026-12-01), never the MARGIN past the limit)
        return v
    if on_recheck is not None:
        on_recheck(v.doubt)
    n = int(min(3 * r.get("n_points", 50_000), 450_000))
    r2 = compare(shape, meshes, tol, n_points=n, seed=1, fine=True, corners=corners)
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
        if keptcheck.ON:
            keptcheck.same("the mesh as a surface", *(_surface_said(*x) for x in (hit, _made_surface(V, F))))
        return hit
    got = _made_surface(V, F)
    _MESH_CACHE.clear()  # one mesh at a time (they can be big)
    _MESH_CACHE[key] = got
    return got


def _surface_said(M, MN, spacing):
    """(MM_S2C_KEPT_CHECK) what mesh_surface's callers read of it"""
    return [M.V, M.F, M.points, M.tri, M.normals, M.deflection, M.noise, M.thin, M.edge, M.local_dev, MN, spacing]


def _made_surface(V, F):
    """mesh_surface's work: (the mesh as a Surface, its smoothed normals, the sample spacing)"""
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


SCAN_COPLANAR = 0.25    # share of a mesh's area in exactly coplanar groups of triangles from which it can't be a scan


def scan_signs(M, tol):
    """Whether a mesh shows a scanner's signs: noise past half the tolerance, or more thin triangles than a CAD export
    has (WRONG_WAY_MAX). Not yet a verdict: flats_rule_out_scan can still rule it out."""
    return M.noise > 0.5 * tol or M.thin > Verdict.WRONG_WAY_MAX


def flats_rule_out_scan(V, F, topo, fn, fa, tol, ext):
    """The rule, as cad.Segmenter has measured it since 2026-11-02: a mesh mostly of exactly flat facets is never a
    scan. A scanner's noise leaves no two triangles exactly in one plane (4 scans: at most 7% of their area), and a CAD
    export's flat faces are nearly all of it (129 parts: at least 46%, most over 80%). Returns (ruled out, the share of
    the area in planes holding two or more triangles), the planes found at the Segmenter's fine tolerance."""
    from .planar import planar_regions
    grp, _ = planar_regions(V, F, topo, fn, fa, max(min(tol * 0.05, 2e-6 * ext), 1e-9))
    covered, total = float(fa[np.bincount(grp)[grp] >= 2].sum()), float(fa.sum())
    return not covered < SCAN_COPLANAR * total, covered / max(total, 1e-30)


SCAN_FLATS = os.environ.get("DESIGN_SCAN_FLATS") == "1"   # design-intent switch: the engine's other mesh kinds (the front's, the judge's, screws') apply flats_rule_out_scan too
# (Standing on since 2026-12-15, "0" the way back. The evidence is thin: on its gate (55 conversions)
# every STEP was identical and only the judge's certainty moved (0.7 to 1.0, on 38 generated meshes); no real-world file has
# changed kind yet. The first real-world mesh this rule moves off "scan" is to be looked at.)


def kind_of(M, tol, V, F, topo=None, fn=None, fa=None):
    """mesh_kind for the engine's callers that read the mesh's kind without a Segmenter (the front's, features.py; the
    judge's, compare; screws'). With DESIGN_SCAN_FLATS the never-a-scan rule is applied where the scan signs fire, as
    the Segmenter and identify's reader apply it; without it, mesh_kind as it was. M is not changed (it is cached)."""
    if not (SCAN_FLATS and scan_signs(M, tol)):
        return mesh_kind(M, tol)
    from types import SimpleNamespace
    if topo is None:
        from .meshio import EdgeTopology
        topo = EdgeTopology(V, F)
    if fn is None or fa is None:
        from .meshio import face_normals_areas
        fn, fa = face_normals_areas(V, F)
    ext = float(np.linalg.norm(V.max(0) - V.min(0))) if len(V) else 0.0
    ruled = flats_rule_out_scan(V, F, topo, fn, fa, tol, ext)[0]
    return mesh_kind(SimpleNamespace(noise=M.noise, thin=M.thin, deflection=M.deflection, flats_rule_out_scan=ruled), tol)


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
    if scan_signs(M, tol) and not getattr(M, "flats_rule_out_scan", False):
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
EXACT_SEEDED = os.environ.get("EFF_EXACT_SEEDED", "1") == "1"   # (profile surfaces; on from 5.0.0) exact_distances refines from the face's own triangle corners on big B-spline faces; the present path where it can't be sure
EXACT_BOTH = os.environ.get("EFF_EXACT_BOTH", "0") == "1"   # (measurement only) where the seeded path answers, the present one runs too and the smaller stands; not the default
EXACT_SPACING = 0.5        # seeds stand at least this share of the longest triangle edge apart
EXACT_SEEDS_MOST = 64      # distinct seeds per point and face; more and the present path decides that pair
EXACT_COVER = 0.995        # share of a face's area its triangles must cover for their corners to stand for it
EXACT_BASIN = 1e-9         # mm: a seeded answer farther than the nearest corner (which lies on the face) is in the wrong basin
EXACT_CLASSIFY = 1e-7      # (u, v): the classifier's tolerance; a foot on the outline (ON) goes to the present path
EXACT_STATS = {"pairs": 0, "seeded": 0, "bound": 0, "no_seeds": 0, "uncovered": 0, "rim": 0, "seeded_nearer": 0, "present_nearer": 0, "many_seeds": 0, "refine": 0, "outside": 0, "edge": 0, "basin": 0}
RECHECK_CLEAR_FAIL = os.environ.get("EFF_RECHECK_CLEAR_FAIL", "1") == "1"   # (on from 5.0.0) no second look at a fail one measure decides clearly


def _farther(q, P, seeds, gap):
    """Whether q stands farther than gap from every one of P[seeds], as np.linalg.norm says it: settled in plain numbers where it is well past or
    well short of it, and by that function itself within a hair of it."""
    if not seeds:
        return True
    x, y, z = q.tolist()
    g2 = gap * gap
    for a, b, c in P[seeds].tolist():
        d2 = (x - a) * (x - a) + (y - b) * (y - b) + (z - c) * (z - c)
        if d2 > g2 * (1 + 1e-9):
            continue
        if d2 < g2 * (1 - 1e-9) or not np.linalg.norm(q - np.array((a, b, c))) > gap:
            return False
    return True


class _SeededFace:
    """One face's corners of its judge triangles, with their (u, v), for starting a local foot-point search near the
    answer instead of a global one on the whole surface (on a five-turn swept face the global one took 2 s a point)."""

    def __init__(self, face, P, UV, T, classify_once=False):
        from OCP.BRepAdaptor import BRepAdaptor_Surface
        from OCP.BRepTools import BRepTools
        from OCP.Extrema import Extrema_GenLocateExtPS

        self.face = face
        self.once = classify_once
        self.P, self.UV = P, UV
        self.tree = cKDTree(P)
        # (the longest triangle edge: every point of the face is within it of a corner)
        E = np.r_[np.linalg.norm(P[T[:, 0]] - P[T[:, 1]], axis=1), np.linalg.norm(P[T[:, 1]] - P[T[:, 2]], axis=1),
                  np.linalg.norm(P[T[:, 2]] - P[T[:, 0]], axis=1)]
        self.step = float(E.max()) if len(E) else 0.0
        from OCP.BRepGProp import BRepGProp
        from OCP.GProp import GProp_GProps
        g = GProp_GProps()
        BRepGProp.SurfaceProperties_s(face, g)
        tri_area = 0.5 * float(np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1).sum())
        # (OpenCASCADE can leave part of a face uncovered: then its corners say nothing about the rest of it)
        self.covered = tri_area >= EXACT_COVER * float(g.Mass())
        # (the corners on the triangulation's own outline: every point of the face's edges is within a triangle edge of one)
        es = np.sort(np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], axis=1)
        u_, c_ = np.unique(es, axis=0, return_counts=True)
        rim_nodes = np.unique(u_[c_ == 1])
        self.rim_tree = cKDTree(P[rim_nodes]) if len(rim_nodes) else None
        from OCP.TopAbs import TopAbs_EDGE
        from OCP.TopExp import TopExp_Explorer
        from OCP.TopoDS import TopoDS
        self.edges = []
        ex = TopExp_Explorer(face, TopAbs_EDGE)
        while ex.More():
            self.edges.append(TopoDS.Edge(ex.Current()))
            ex.Next()
        self.surf = BRepAdaptor_Surface(face)
        self.loc = Extrema_GenLocateExtPS(self.surf)
        self.u0, self.u1, self.v0, self.v1 = BRepTools.UVBounds_s(face)
        self.uper = self.surf.UPeriod() if self.surf.IsUPeriodic() else None
        self.vper = self.surf.VPeriod() if self.surf.IsVPeriodic() else None

    @staticmethod
    def _near(t, seed, per):
        # (a periodic parameter brought into the period of the seed it was found from: a face can wind past one period, a thread's
        # land over 7 turns of a cylinder, and its (u, v) then run on past it; wrapped into the first period, a point inside such a
        # face classifies outside it, as BRepExtrema's own projection does (thread_runout_land_on_flank, 2026-12-01))
        return t if per is None else seed + ((t - seed + 0.5 * per) % per) - 0.5 * per

    def lower_bound(self, x):
        """A distance the face is surely no nearer than: every point of it is within a triangle edge of a corner, and within
        another of its triangles (the chord), so nearer than (nearest corner - 2 edges) it can't be."""
        d0, _ = self.tree.query(x)
        return float(d0) - 2.0 * self.step

    def distance(self, x):
        """(distance, foot) from point x to this face, or a reason it can't be trusted here (the caller then takes the present
        path). Seeds are the corners within the nearest corner's distance plus two triangle edges: the true foot lies within one
        edge of a corner, and that corner within one more of a seed. Every seed must settle inside the face (not on its outline,
        not off it), or a nearer foot on the outline can't be ruled out."""
        from OCP.BRepClass import BRepClass_FaceClassifier
        from OCP.TopAbs import TopAbs_IN
        from OCP.gp import gp_Pnt, gp_Pnt2d

        d0, _ = self.tree.query(x)
        ball = self.tree.query_ball_point(x, d0 + 2.0 * self.step)
        ball = sorted(ball, key=lambda j: float(np.sum((self.P[j] - x) ** 2)))
        seeds = []
        if self.once:
            # (the same seeds, in the same order: each corner taken if farther than the spacing from every one taken before it)
            gap = EXACT_SPACING * self.step
            S = np.empty((EXACT_SEEDS_MOST + 2, 3))
            for j in ball:
                q = self.P[j]
                if not seeds or bool((np.linalg.norm(S[:len(seeds)] - q, axis=1) > gap).all()):
                    S[len(seeds)] = q
                    seeds.append(j)
                    if len(seeds) > EXACT_SEEDS_MOST:
                        return "many_seeds"
        else:
            for j in ball:
                if (_farther(self.P[j], self.P, seeds, EXACT_SPACING * self.step) if CHECK_LOOPS else
                        all(np.linalg.norm(self.P[j] - self.P[s]) > EXACT_SPACING * self.step for s in seeds)):
                    seeds.append(j)
                    if len(seeds) > EXACT_SEEDS_MOST:
                        return "many_seeds"
        p = gp_Pnt(float(x[0]), float(x[1]), float(x[2]))
        best, foot = np.inf, None
        rim = False
        known = []      # (classify_once) [(foot, inside)] of the feet classified so far
        for j in seeds:
            self.loc.Perform(p, float(self.UV[j, 0]), float(self.UV[j, 1]))
            if not self.loc.IsDone():
                return "refine"
            on = self.loc.Point()
            u, v = on.Parameter()
            u, v = self._near(u, float(self.UV[j, 0]), self.uper), self._near(v, float(self.UV[j, 1]), self.vper)
            inside = self.u0 <= u <= self.u1 and self.v0 <= v <= self.v1
            if inside and self.once:
                # (a foot within OpenCascade's Precision::Confusion of one classified already is that foot: its answer stands)
                q = np.array(on.Value().Coord())
                same = next((s for f, s in known if float(np.linalg.norm(f - q)) <= _CONFUSION), None)
                if same is None:
                    same = BRepClass_FaceClassifier(self.face, gp_Pnt2d(u, v), EXACT_CLASSIFY).State() == TopAbs_IN
                    known.append((q, same))
                inside = same
            elif inside:
                inside = BRepClass_FaceClassifier(self.face, gp_Pnt2d(u, v), EXACT_CLASSIFY).State() == TopAbs_IN
            if not inside:
                # (this basin's foot is off the face or on its outline: the face's nearest point there is on an edge)
                rim = True
                continue
            d = float(np.sqrt(self.loc.SquareDistance()))
            if d < best:
                best, foot = d, on.Value().Coord()
        if not rim and self.edges:
            # (every seed settled inside, but a nearer point can still lie on the outline (test part 39: three points on the edge a
            # B-spline face shares with a cylinder): unless the outline's corners show it can't be nearer, it is measured)
            rim = self.rim_tree is None or float(self.rim_tree.query(x)[0]) - 2.0 * self.step < best
        if rim:
            # (a face's nearest point is inside it, where a seed settles, or on its outline: the edges, measured as the
            # present path measures them)
            from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
            from OCP.BRepExtrema import BRepExtrema_DistShapeShape
            vx = BRepBuilderAPI_MakeVertex(p).Vertex()
            for e in self.edges:
                ext = BRepExtrema_DistShapeShape(vx, e)
                if not (ext.IsDone() and ext.NbSolution()):
                    return "edge"
                if ext.Value() < best:
                    best, foot = ext.Value(), ext.PointOnShape2(1).Coord()
            EXACT_STATS["rim"] += 1
        if best > d0 + EXACT_BASIN:
            return "basin"
        return best, foot


EXACT_FACE = os.environ.get("EFF_EXACT_FACE", "1") != "0"   # (profile surfaces, 2026-12-10) the present path by _FaceDist, set up once per face: the same numbers; on unless EFF_EXACT_FACE=0


class _FaceDist:
    """A point's distance to one face, and its foot, as BRepExtrema_DistShapeShape(vertex, face) gives them, with the face's
    extrema set up once instead of at every call.

    DistShapeShape takes the smallest of: the nearest of the surface's extrema that BRepExtrema_ExtPF keeps (classified IN or ON
    with the face's tolerance), counted only if it is IN (BRepExtrema_DistanceSS); each edge's extrema (BRepExtrema_ExtPC); each
    vertex. ExtPF classifies every extremum, and on a many-turn face there is one per turn and side. Here they are classified
    nearest first, up to the first IN or ON (which is ExtPF's nearest kept one), and only while nearer than the edges and
    vertices already measured, since no extremum farther than those can be the answer. Same extrema, same classifier, same
    tolerances (ExtPF::Initialize's), so the same numbers (0 of 1,200 point-face pairs differ on
    test part 40's two certified bands, 0 on every face of its 224- and 610-face builds)."""

    def __init__(self, face):
        from OCP.BRep import BRep_Tool
        from OCP.BRepAdaptor import BRepAdaptor_Surface
        from OCP.BRepExtrema import BRepExtrema_ExtPC
        from OCP.BRepTools import BRepTools
        from OCP.Extrema import Extrema_ExtPS
        from OCP.GeomAbs import GeomAbs_OtherSurface
        from OCP.Precision import Precision
        from OCP.TopAbs import TopAbs_EDGE, TopAbs_VERTEX
        from OCP.TopExp import TopExp_Explorer
        from OCP.TopoDS import TopoDS, TopoDS_Iterator

        self.face = face
        self.surf = BRepAdaptor_Surface(face, False)
        self.ps = None
        if self.surf.GetType() != GeomAbs_OtherSurface:
            # (as BRepExtrema_ExtPF::Initialize)
            tol = min(BRep_Tool.Tolerance_s(face), Precision.Confusion_s())
            tu = max(self.surf.UResolution(tol), Precision.PConfusion_s())
            tv = max(self.surf.VResolution(tol), Precision.PConfusion_s())
            u1, u2, v1, v2 = BRepTools.UVBounds_s(face)
            self.ps = Extrema_ExtPS()
            self.ps.Initialize(self.surf, u1, u2, v1, v2, tu, tv)
        self.ftol = BRep_Tool.Tolerance_s(face)
        # (as BRepExtrema_DistanceSS::Perform(vertex, edge), OCCT 8.0.1) a degenerated edge is skipped; only the edge's nearest
        # extrema count (within the Confusion of its minimum, at the minimum's value), and one is left to the vertex if that vertex's
        # parameter on the edge is within PConfusion of it and its point within the vertex's tolerance (isOnBoundary): an edge's
        # own end point can lie off the vertex, and off the face, by up to that tolerance (6e-6 on test part 2's rims, where
        # taking it gave 47 of 2,580 corners a foot off the face)
        self.pcs = []
        self.eps_p, self.eps = Precision.PConfusion_s(), Precision.Confusion_s()
        ex = TopExp_Explorer(face, TopAbs_EDGE)
        while ex.More():
            e = TopoDS.Edge(ex.Current())
            ex.Next()
            if BRep_Tool.Degenerated_s(e):
                continue
            c = BRepExtrema_ExtPC()
            c.Initialize(e)
            ends, it = [], TopoDS_Iterator(e)
            while it.More():
                w = TopoDS.Vertex(it.Value())
                ends.append((BRep_Tool.Parameter_s(w, e), np.array(BRep_Tool.Pnt_s(w).Coord()), BRep_Tool.Tolerance_s(w)))
                it.Next()
            self.pcs.append((c, ends))
        vs = []
        ex = TopExp_Explorer(face, TopAbs_VERTEX)
        while ex.More():
            vs.append(BRep_Tool.Pnt_s(TopoDS.Vertex(ex.Current())).Coord())
            ex.Next()
        self.V = np.array(vs, float) if vs else np.zeros((0, 3))

    def distance(self, x, vertex):
        """(distance, foot) from point x (vertex: the same point as a TopoDS vertex); (inf, None) where nothing answers."""
        from OCP.BRepClass import BRepClass_FaceClassifier
        from OCP.TopAbs import TopAbs_IN, TopAbs_ON
        from OCP.gp import gp_Pnt, gp_Pnt2d

        best, foot = np.inf, None
        for c, ends in self.pcs:
            c.Perform(vertex)
            if c.IsDone() and c.NbExt():
                ds = np.sqrt([c.SquareDistance(i) for i in range(1, c.NbExt() + 1)])
                dmin = float(ds.min())
                if dmin < best:
                    for i in range(len(ds)):
                        if abs(dmin - ds[i]) < self.eps:
                            t, q = c.Parameter(i + 1), np.array(c.Point(i + 1).Coord())
                            if not any(abs(tw - t) < self.eps_p and np.linalg.norm(pw - q) < tolw for tw, pw, tolw in ends):
                                best, foot = dmin, tuple(q)
                                break
        if len(self.V):
            dv = np.linalg.norm(self.V - x, axis=1)
            k = int(np.argmin(dv))
            if dv[k] < best:
                best, foot = float(dv[k]), tuple(self.V[k])
        if self.ps is not None:
            self.ps.Perform(gp_Pnt(float(x[0]), float(x[1]), float(x[2])))
            if self.ps.IsDone() and self.ps.NbExt():
                sq = np.array([self.ps.SquareDistance(i) for i in range(1, self.ps.NbExt() + 1)])
                cl = BRepClass_FaceClassifier()
                for i in np.argsort(sq, kind="stable"):
                    if not np.sqrt(sq[i]) < best:
                        break
                    u, v = self.ps.Point(int(i) + 1).Parameter()
                    cl.Perform(self.face, gp_Pnt2d(u, v), self.ftol)
                    st = cl.State()
                    if st == TopAbs_IN or st == TopAbs_ON:
                        if st == TopAbs_IN:
                            best, foot = float(np.sqrt(sq[i])), self.ps.Point(int(i) + 1).Value().Coord()
                        break
        return best, foot


_FACE_DIST = [None, {}]   # (the shape whose faces are set up, {face index: _FaceDist}): one shape at a time, held so its id can't be reused


SEEDED_KEPT = os.environ.get("EFF_SEEDED_KEPT") == "1"     # (2026-12-30, standing on) speed only, the same numbers
_SEEDED = [(None, None, None, {})]  # [(the shape, its judge triangles, classify_once, {face index: _SeededFace})]: one at a time, as _FACE_DIST, and always read and set whole. exact_in_order asks for 64 points a
                                    # time, and a face's area and trees were worked out anew for each: 130 of the 162 s of a vase of four faces


EXACT_POLES = 2000         # control points: a B-spline or Bezier face with fewer is quick on the present path, and keeps it


_CONFUSION = 1e-7          # OpenCascade's Precision::Confusion: two feet this close are one foot (classify_once)


def _seeded_faces(seeds, faces_by_index, classify_once=False):
    """{face index: _SeededFace} from the judge's triangles (V, F, owner, (u, v) per corner, NaN where none). Only B-spline and
    Bezier faces of EXACT_POLES control points or more: the present global search grows with them (test part 37's faces of 61,500
    and 922,000 took 2 s a point), and is quick on the rest (test part 22's planes, cylinders and small patches: 3.5 s against 22 s seeded)."""
    from OCP.BRepAdaptor import BRepAdaptor_Surface

    V, F, owner, UV = seeds
    out = {}
    for fi, face in faces_by_index.items():
        a = BRepAdaptor_Surface(face)
        kind = str(a.GetType()).split(".")[-1]
        if kind == "GeomAbs_BSplineSurface":
            b = a.BSpline()
        elif kind == "GeomAbs_BezierSurface":
            b = a.Bezier()
        else:
            continue
        if b.NbUPoles() * b.NbVPoles() < EXACT_POLES:
            continue
        T = F[owner == fi]
        if not len(T):
            continue
        idx, inv = np.unique(T, return_inverse=True)
        uv = UV[idx]
        if not np.isfinite(uv).all():
            continue
        out[fi] = _SeededFace(face, V[idx], uv, inv.reshape(T.shape), classify_once)
    return out


def exact_distances(shape, X, seeds=None, classify_once=False):
    """Distances from points ``X`` to the shape's faces, worked out on the
    faces themselves rather than on triangles, and each point's nearest
    point on them: (d, nearest).
    seeds (EFF_EXACT_SEEDED): the judge's triangles of this shape with their (u, v), (V, F, face index per triangle,
    (u, v) per corner). Each point's foot on a face is then found by a local search from those corners, the present
    global one only where that can't be sure (counted in EXACT_STATS): the same numbers, far fewer seconds."""
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    from OCP.gp import gp_Pnt

    faces, lo, hi, index = [], [], [], []
    exp = TopExp_Explorer(shape, TopAbs_FACE)
    fi = 0
    while exp.More():
        f = TopoDS.Face(exp.Current())
        box = Bnd_Box()
        BRepBndLib.Add_s(f, box)
        if not box.IsVoid():
            faces.append(f)
            index.append(fi)
            lo.append(box.CornerMin().Coord())
            hi.append(box.CornerMax().Coord())
        exp.Next()
        fi += 1
    seeded = {}
    if seeds is not None:
        kept = _SEEDED[0]
        if SEEDED_KEPT and kept[0] is shape and kept[1] is seeds and kept[2] == classify_once:
            seeded = kept[3]
        else:
            try:
                seeded = _seeded_faces(seeds, dict(zip(index, faces)), classify_once)
            except Exception as e:
                faults.caught(e)
                seeded = {}
            if SEEDED_KEPT:
                _SEEDED[0] = shape, seeds, classify_once, seeded
    X = np.asarray(X, dtype=float)
    d = np.full(len(X), np.inf)
    near = X.copy()
    if not faces:
        return d, near
    lo, hi = np.array(lo), np.array(hi)
    # (a judge that asks with classify_once keeps to the search it was proved with)
    looks = {} if classify_once else screwlook.of(shape)
    told = np.array([i in looks for i in index])
    if looks:
        d, near = screwlook.nearest(looks.values(), X)
    fdist = None
    if EXACT_FACE:
        # (the faces' extrema are set up once per shape: exact_in_order calls this a block of points at a time)
        if _FACE_DIST[0] is not shape:
            _FACE_DIST[0], _FACE_DIST[1] = shape, {}
        fdist = _FACE_DIST[1]
    for k, x in enumerate(X):
        # faces in order of their boxes' distance, until no box is nearer
        # than the best face so far
        gap = np.linalg.norm(np.maximum(0.0, np.maximum(lo - x, x - hi)), axis=1)
        if looks:
            gap[told] = np.inf      # (answered already)
            if not gap.min() < d[k]:
                continue
        v = BRepBuilderAPI_MakeVertex(gp_Pnt(*x)).Vertex()
        for i in np.argsort(gap):
            if gap[i] >= d[k]:
                break
            if seeds is not None:
                EXACT_STATS["pairs"] += 1
                sf = seeded.get(index[i])
                if sf is not None and not sf.covered:
                    EXACT_STATS["uncovered"] += 1
                    sf = None
                elif sf is not None and sf.lower_bound(x) >= d[k]:
                    # (the present path would measure this face and keep d[k]: it can't be strictly nearer)
                    EXACT_STATS["bound"] += 1
                    continue
                try:
                    got = sf.distance(x) if sf is not None else "no_seeds"
                except Exception as e:
                    faults.caught(e)
                    got = "refine"
                if isinstance(got, tuple):
                    EXACT_STATS["seeded"] += 1
                    # (a seeded answer is witnessed by how it is made: its foot is the face's surface at a (u, v) the face's
                    # classifier puts inside, or a point of one of the face's own edges, at the distance given)
                    best, foot = got[0], got[1]
                    if EXACT_BOTH:
                        # (measuring only: the present path too, and the smaller answer stands. The seeded one could miss the
                        # nearest basin and report too far (test part 37, 3 points at seeds a whole triangle edge apart, none at
                        # half); the present one over-reports on many-turn B-spline faces (test part 37, 21 points, up to 0.026 mm))
                        ext = BRepExtrema_DistShapeShape(v, faces[i])
                        if ext.IsDone() and ext.NbSolution():
                            if ext.Value() < best - 1e-9:
                                EXACT_STATS["present_nearer"] += 1
                            elif best < ext.Value() - 1e-9:
                                EXACT_STATS["seeded_nearer"] += 1
                            if ext.Value() < best:
                                best, foot = ext.Value(), ext.PointOnShape2(1).Coord()
                    if best < d[k]:
                        d[k], near[k] = best, foot
                    continue
                EXACT_STATS[got] += 1
            if fdist is not None:
                fd = fdist.get(index[i])
                if fd is None:
                    fd = fdist[index[i]] = _FaceDist(faces[i])
                got_d, got_foot = fd.distance(x, v)
                if got_d < d[k]:
                    d[k], near[k] = got_d, got_foot
                continue
            ext = BRepExtrema_DistShapeShape(v, faces[i])
            if ext.IsDone() and ext.NbSolution() and ext.Value() < d[k]:
                d[k] = ext.Value()
                near[k] = ext.PointOnShape2(1).Coord()
    return d, near


def triangle_sag(faces, V, F, owner, uv, looks={}):
    """An upper bound, per triangle of a face's tessellation, on how far any point of the triangle stands off the face's
    surface: the bound the judge needs to know which judged distances could hide a larger true one.

    Measured, not asked: OpenCascade's own figure (Poly_Triangulation.Deflection) was below what its triangles really
    stand off on 62 of test part 7's 149 faces, by up to 1.59 times.

    How: the triangle's centroid and edge midpoints are compared with the surface evaluated at the matching mean of the
    corners' (u, v). That surface point lies on the surface, so each distance is an upper bound on the sample's own
    distance; no search, so it is cheap. Over the triangle the deviation is taken as a quadratic that vanishes at the
    corners: sum a_ij l_i l_j in barycentric l, a_ij four times the midpoint value; since l_i l_j <= 1/4 and their sum is
    at most 1/3, it is at most 4/3 of the largest midpoint value. The bound is the larger of that and the centroid's.
    Planes stand off nothing. faces: TopoDS faces in owner's numbering; uv: (u, v) per row of V (or None: no bound can
    be had, and every triangle is given inf, so the caller measures every point it would otherwise stop at)."""
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Plane

    F = np.asarray(F, np.int64)
    s = np.zeros(len(F))
    if uv is None or len(uv) != len(V):
        s[:] = np.inf
        return s
    V, uv, owner = np.asarray(V, float), np.asarray(uv, float), np.asarray(owner, np.int64)
    T, U = V[F], uv[F]
    pairs = ((0, 1), (1, 2), (2, 0))
    for k, rows in _by_face(owner, np.ones(len(owner), bool)):
        ad = BRepAdaptor_Surface(faces[int(k)])
        if ad.GetType() == GeomAbs_Plane:
            continue
        if int(k) in looks:
            at, T_, U_ = looks[int(k)].s.at, T[rows], U[rows]
            cen = np.linalg.norm(at(*U_.mean(1).T) - T_.mean(1), axis=1)
            mid = [np.linalg.norm(at(*(0.5 * (U_[:, a] + U_[:, b])).T) - 0.5 * (T_[:, a] + T_[:, b]), axis=1) for a, b in pairs]
            s[rows] = np.maximum(cen, 4.0 / 3.0 * np.max(mid, axis=0))
            continue
        if CHECK_LOOPS:
            # (the four points of all its triangles worked out together; only the surface is asked point by point)
            T_, U_ = T[rows], U[rows]
            D = np.empty((4, len(rows)))
            for j, (X, W) in enumerate([(T_.mean(1), U_.mean(1))] + [(0.5 * (T_[:, a] + T_[:, b]), 0.5 * (U_[:, a] + U_[:, b])) for a, b in pairs]):
                D[j] = [math.sqrt(x.dot(x)) for x in np.array([ad.Value(a, b).Coord() for a, b in W.tolist()]) - X]     # (as np.linalg.norm takes one vector's length)
            s[rows] = np.maximum(D[0], 4.0 / 3.0 * D[1:].max(0))
            continue
        mid = np.zeros((len(rows), 3))
        cen = np.zeros(len(rows))
        for r, t in enumerate(rows):
            c = T[t].mean(0)
            cu = U[t].mean(0)
            cen[r] = np.linalg.norm(np.array(ad.Value(float(cu[0]), float(cu[1])).Coord()) - c)
            for j, (a, b) in enumerate(pairs):
                m = 0.5 * (T[t, a] + T[t, b])
                mu = 0.5 * (U[t, a] + U[t, b])
                mid[r, j] = np.linalg.norm(np.array(ad.Value(float(mu[0]), float(mu[1])).Coord()) - m)
        s[rows] = np.maximum(cen, 4.0 / 3.0 * mid.max(1))
    return s


def exact_in_order(d, bound, measure, block=64, done=None, fallback=None):
    """The largest of the distances d made exact: points are measured (measure(idx) -> exact distances) in descending
    order of d, and the pass stops once no point left could beat the exact maximum found, its true distance being at
    most its judged distance plus bound (the stand-off of the triangle it was judged against: triangle_sag). Points
    whose d + bound can't reach the maximum are passed over unmeasured. So the maximum returned is the exact one, with no
    fixed count of points and no fixed length; the other distances keep their judged values unless measured.
    fallback (optional, idx -> distances): a second measure for points whose answer lies past judged + bound.
    done (optional mask): points whose d is exact already (measured by an earlier pass): they count toward the maximum
    and are not measured again. A measurement that comes back non-finite (no face answered) keeps the judged value.
    Returns (d with the measured ones exact, how many were measured, how many measured above d + bound: the bound broke
    there, and is raised to what was measured for the rest of the pass)."""
    d = np.asarray(d, float).copy()
    bound = np.asarray(bound, float).copy()
    if not len(d):
        return d, 0, 0
    best = -np.inf
    if done is not None and np.any(done):
        done = np.asarray(done, bool)
        bound[done] = 0.0
        best = float(d[done].max())
    else:
        done = np.zeros(len(d), bool)
    order = np.argsort(-d, kind="stable")
    reach = d[order] + bound[order]
    tail = np.maximum.accumulate(reach[::-1])[::-1]        # (the most any point from here on could be)
    measured, broke, pos = 0, 0, 0
    while pos < len(order) and tail[pos] > best:
        idx = order[pos:pos + block]
        need = idx[(d[idx] + bound[idx] > best) & ~done[idx]]
        if len(need):
            exact = np.asarray(measure(need), float)
            exact = np.where(np.isfinite(exact), exact, d[need])
            over = exact > d[need] + bound[need] * (1 + 1e-9)
            if over.any() and fallback is not None:
                # (an answer past judged + bound contradicts the bound: either the search missed the nearest point,
                # as BRepExtrema does on B-spline trims (drafted boss in memory: 0.858 where the face lies 0.01 off),
                # or the bound is wrong. A second measure decides, and the smaller answer stands)
                k = need[over]
                exact[over] = np.minimum(exact[over], np.asarray(fallback(k), float))
                over = exact > d[need] + bound[need] * (1 + 1e-9)
            if over.any():
                broke += int(over.sum())
                # (still past it: the bound itself broke here, and may on its neighbours too. From here on every point
                # left is allowed the largest break seen, and the tail is worked out again)
                extra = float((exact[over] - d[need][over] - bound[need][over]).max())
                rest = order[pos:]
                bound[rest] += extra
                reach[pos:] = d[rest] + bound[rest]
                tail[pos:] = np.maximum.accumulate(reach[pos:][::-1])[::-1]
            d[need] = exact
            measured += len(need)
            best = max(best, float(exact.max()))
        pos += block
    return d, measured, broke


def inside_solid(shape, X):
    """Which points lie strictly inside one of the shape's solids (BRepClass3d; a point on a face, or a shape with no
    solid, is not shown to be inside). Its tolerance is a ten-millionth of each solid's box: a precision for the test,
    not a distance anything is judged by (the points asked about lie further inside than the judge's allowance)."""
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    from OCP.BRepClass3d import BRepClass3d_SolidClassifier
    from OCP.TopAbs import TopAbs_IN, TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer
    from OCP.gp import gp_Pnt

    X = np.asarray(X, float)
    out = np.zeros(len(X), bool)
    exp = TopExp_Explorer(shape, TopAbs_SOLID)
    while exp.More():
        sol = exp.Current()
        exp.Next()
        box = Bnd_Box()
        BRepBndLib.Add_s(sol, box)
        if box.IsVoid():
            continue
        lo, hi = np.array(box.CornerMin().Coord()), np.array(box.CornerMax().Coord())
        cand = np.nonzero(~out & np.all((X >= lo) & (X <= hi), axis=1))[0]
        if not len(cand):
            continue
        tol = 1e-7 * float(np.linalg.norm(hi - lo))
        c = BRepClass3d_SolidClassifier(sol)
        for k in cand:
            c.Perform(gp_Pnt(*X[k]), tol)
            out[k] = c.State() == TopAbs_IN
    return out


def buried_points(shape, MV, MF, P, N, region=None):
    """Which mesh points (P, on triangles of normal N) lie on a wall buried in the part: not on the boundary of the mesh's
    own enclosed volume (inside it on both sides of the wall, or on neither: judge.Enclosure.on_boundary, the bench judge's
    own test), and inside the finished solid (inside_solid). Only a mesh whose pieces aren't simple can have such walls (the
    bench judge's rule too). Returns (mask, whether the mesh could be judged so)."""
    from mms2c.judge import Enclosure

    P = np.asarray(P, float)
    if region is None:
        region = Enclosure(MV, MF, agree=True)
    if region.volume is None or region.simple or not len(P):
        return np.zeros(len(P), bool), region.volume is not None
    size = float(np.ptp(np.asarray(MV, float), axis=0).max())
    wall = ~region.on_boundary(P, np.asarray(N, float), size)
    mask = np.zeros(len(P), bool)
    if wall.any():
        idx = np.nonzero(wall)[0]
        mask[idx] = inside_solid(shape, P[idx])
    return mask, True


def foot_distance(fx, fids, X, prec):
    """Each point's distance to its foot on the surface of face fids[i] (fx: _Faces), found by a local search on that
    surface alone (ShapeAnalysis_Surface.ValueOfUV), not BRepExtrema's search over the face. The second measure of
    exact_in_order, used only where the first answer contradicts the bound; a foot past the face's outline would read
    low, so it is never the first measure."""
    on, _ = fx.project(fids, X, prec)
    return np.linalg.norm(np.asarray(X, float) - on, axis=1)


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


def _surface_distance(a):
    """Unsigned distance to a simple face's whole (untrimmed) surface, closed form, from its BRepAdaptor_Surface; None for a
    freeform kind."""
    from OCP.GeomAbs import GeomAbs_Cone, GeomAbs_Cylinder, GeomAbs_Plane, GeomAbs_Sphere, GeomAbs_Torus
    t = a.GetType()

    def frame(ax):
        return np.array(ax.Location().Coord()), np.array(ax.Direction().Coord())
    if t == GeomAbs_Plane:
        o, n = frame(a.Plane().Axis())
        return lambda X: np.abs((X - o) @ n)
    if t == GeomAbs_Cylinder:
        c = a.Cylinder()
        o, d = frame(c.Axis())
        r = c.Radius()
        return lambda X: np.abs(np.linalg.norm((X - o) - np.outer((X - o) @ d, d), axis=1) - r)
    if t == GeomAbs_Cone:
        c = a.Cone()
        _, d = frame(c.Axis())
        apex, al = np.array(c.Apex().Coord()), c.SemiAngle()

        def cone(X):
            # (in the plane through the axis: h along it from the apex, rho off it; the cone's line rho = h tan(al), radius
            # growing along d for al > 0, as OCC orders it; the distance to that whole line)
            v = X - apex
            h = v @ d
            rho = np.linalg.norm(v - np.outer(h, d), axis=1)
            return np.abs(rho * np.cos(al) - h * np.sin(al))
        return cone
    if t == GeomAbs_Sphere:
        s = a.Sphere()
        c, r = np.array(s.Location().Coord()), s.Radius()
        return lambda X: np.abs(np.linalg.norm(X - c, axis=1) - r)
    if t == GeomAbs_Torus:
        s = a.Torus()
        o, d = frame(s.Axis())
        R, r = s.MajorRadius(), s.MinorRadius()

        def torus(X):
            v = X - o
            h = v @ d
            return np.abs(np.hypot(np.linalg.norm(v - np.outer(h, d), axis=1) - R, h) - r)
        return torus
    return None


def _point_to(p, shape):
    """The exact distance from point p to a shape (a face, or all of them)."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.gp import gp_Pnt
    e = BRepExtrema_DistShapeShape(BRepBuilderAPI_MakeVertex(gp_Pnt(*[float(x) for x in p])).Vertex(), shape)
    return float(e.Value()) if e.IsDone() else float("inf")


class _NearFaces:
    """(EFF_CHECK_NEAR) How far a point is from a whole shape, asked of the faces that can matter alone. reach: the question is only settled up to there. A face
    whose box lies further off can't be nearer, so the answer is the whole shape's own wherever that is within reach, and past it wherever it isn't. The face
    rule asks this of a few hundred corners a part, each time of all faces: 14 s of one part, 5 so (664 answers on two parts, none different in any bit)."""

    def __init__(self, faces, slack):
        from OCP.BRepBndLib import BRepBndLib
        from OCP.Bnd import Bnd_Box
        self.faces, box = faces, []
        for f in faces:
            b = Bnd_Box()
            BRepBndLib.Add_s(f, b)
            box.append(b.CornerMin().Coord() + b.CornerMax().Coord() if not b.IsVoid() else (-np.inf,) * 3 + (np.inf,) * 3)      # (no box: always asked)
        self.box, self.slack = np.array(box).reshape(-1, 6), slack

    def distance(self, p, reach):
        from OCP.BRep import BRep_Builder
        from OCP.TopoDS import TopoDS_Compound
        gap = np.maximum(0.0, np.maximum(self.box[:, :3] - p, p - self.box[:, 3:]))
        near = np.nonzero((gap * gap).sum(1) <= (reach * (1 + 1e-6) + self.slack) ** 2)[0]
        if not len(near):
            return float("inf")
        some, bb = TopoDS_Compound(), BRep_Builder()
        bb.MakeCompound(some)
        for i in near:
            bb.Add(some, self.faces[i])
        return _point_to(p, some)


def _foot(p, face, feet, key):
    """The distance from p to its own foot on the face's surface, where that lies inside the face, else infinity
    (cad._FootOnFace). ``feet`` keeps each face's finder."""
    from . import cad

    if key not in feet:
        feet[key] = cad._FootOnFace(face, True)
    d = feet[key].distance(p)
    return float("inf") if d is None else d


def _lies_over(p, T):
    """Whether p's foot on triangle T's plane falls inside T."""
    A, B, C = T
    n = np.cross(B - A, C - A)
    nn = float(n @ n)
    if nn <= 0:
        return False
    q = p - ((p - A) @ n) / nn * n
    v0, v1, v2 = B - A, C - A, q - A
    d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
    den = d00 * d11 - d01 * d01
    if den == 0:
        return False
    b1 = (d11 * d20 - d01 * d21) / den
    b2 = (d00 * d21 - d01 * d20) / den
    return b1 >= -1e-9 and b2 >= -1e-9 and b1 + b2 <= 1 + 1e-9


def _under(P, tri, own, MV, MF, VF, N, facing):
    """_nearest_under for all the points at once: _lies_over's arithmetic, operation by operation in its order, so the answers are the same to the last bit. A pair is a point and a triangle of its ring."""
    dot = lambda a, b: a[:, 0] * b[:, 0] + a[:, 1] * b[:, 1] + a[:, 2] * b[:, 2]      # (the order of numpy's product of two short vectors)
    out, own = tri.astype(np.int64), np.array(sorted(own), np.int64)
    asked, which = np.unique(tri, return_inverse=True)
    by = np.argsort(which, kind="stable")
    upto = np.r_[0, np.cumsum(np.bincount(which, minlength=len(asked)))]
    some = max(1, UNDER_PAIRS // (3 * VF.shape[1]))
    for a in range(0, len(asked), some):
        R = np.sort(VF[MF[asked[a:a + some]]].reshape(-1, 3 * VF.shape[1]), axis=1)
        keep = np.isin(R, own)
        keep[:, 1:] &= R[:, 1:] != R[:, :-1]
        size = keep.sum(1)                          # (each triangle's ring, its own face's alone, in rising order)
        ring, begins = R[keep], np.r_[0, np.cumsum(size)]
        T = MV[MF[ring]]
        A, v0, v1 = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
        n = np.stack([v0[:, 1] * v1[:, 2] - v0[:, 2] * v1[:, 1], v0[:, 2] * v1[:, 0] - v0[:, 0] * v1[:, 2], v0[:, 0] * v1[:, 1] - v0[:, 1] * v1[:, 0]], 1)
        nn, d00, d01, d11 = dot(n, n), dot(v0, v0), dot(v0, v1), dot(v1, v1)
        den = d00 * d11 - d01 * d01
        points = by[upto[a]:upto[min(a + some, len(asked))]]
        points = points[size[which[points] - a] > 0]
        pairs = np.cumsum(size[which[points] - a])
        cuts = np.unique(np.r_[0, np.searchsorted(pairs, np.arange(UNDER_PAIRS, pairs[-1] if len(pairs) else 0, UNDER_PAIRS)), len(points)])
        for lo, hi in zip(cuts[:-1], cuts[1:]):
            js = points[lo:hi]
            m, first = size[which[js] - a], begins[which[js] - a]
            at = np.r_[0, np.cumsum(m)[:-1]]                                              # where each point's pairs begin
            k, x = np.repeat(np.arange(len(js)), m), np.arange(m.sum()) - np.repeat(at - first, m)      # the pair's point, and its triangle's place in ring
            with np.errstate(all="ignore"):
                p = P[js][k]
                v2 = p - (dot(p - A[x], n[x]) / nn[x])[:, None] * n[x] - A[x]
                d20, d21 = dot(v2, v0[x]), dot(v2, v1[x])
                b1, b2 = (d11[x] * d20 - d01[x] * d21) / den[x], (d00[x] * d21 - d01[x] * d20) / den[x]
                over = (nn[x] > 0) & (den[x] != 0) & (b1 >= -1e-9) & (b2 >= -1e-9) & (b1 + b2 <= 1 + 1e-9)
            if facing is not None:
                rank = np.nan_to_num(np.where(over, dot(N[ring[x]], facing[js][k]), -np.inf), nan=-np.inf, neginf=-np.inf)      # (no direction there: the first it lies over)
                over &= rank == np.maximum.reduceat(rank, at)[k]
            place = np.minimum.reduceat(np.where(over, x, len(ring)), at)
            out[js] = ring[np.where(place < len(ring), place, first)]
    return out


def _nearest_under(P, tri, own, MV, MF, VF, N, facing=None):
    """The mesh triangle each of a face's points P lies over: among the face's own triangles (own) in the ring of its nearest one (tri), the first it lies over, or with ``facing`` (the surface's direction at
    each point) of several the one whose normal (N) goes that way; the ring's first when it lies over none."""
    if CHECK_LOOPS and len(P):
        return _under(P, tri, own, MV, MF, VF, N, facing)       # (thousands of far points can be nearest a few triangles)
    out = []
    for k, t in enumerate(tri.tolist()):
        ring = [int(x) for x in np.unique(VF[MF[t]].ravel()) if x >= 0 and int(x) in own]
        under = t
        if ring:
            over = [x for x in ring if _lies_over(P[k], MV[MF[x]])]
            if facing is not None and len(over) > 1:
                # (its foot can fall inside a triangle of another face as well: a flat top's, for a point on the wall far below)
                over.sort(key=lambda x: -float(N[x] @ facing[k]))
            under = over[0] if over else ring[0]
        out.append(under)
    return np.array(out, np.int64)


def _mesh_sag(MV, MF, VF, N, A):
    """How far the true surface may stand off each mesh triangle, read from the mesh alone: for each pair
    of the triangle's corners, their distance across the turn between the mesh's normals there, times that turn, over 8; the
    triangle takes the largest. A corner's normal is the area-weighted mean of the triangles round it that bend less than
    D4_BEND[1] from this one, so a crease is never curvature; turns under D4_BEND[0] count as none. Only the chord's part
    across the turn counts: along the turn's own axis the surface doesn't bend, as along a cylinder's generator.
    (Across an edge alone the bend reads a twisted fan short: tee_filleted_coarse's triangle spans 12.2 degrees of an r 8
    cylinder, sagitta 0.0453, while its edges' h th / 8 gave 0.0044.) ``VF`` is the corners' triangles, -1 padded."""
    out = np.zeros(len(MF))
    hi, lo = np.cos(np.radians(D4_BEND[1])), np.radians(D4_BEND[0])
    for s in range(0, len(MF), D4_BLOCK):
        T = np.arange(s, min(s + D4_BLOCK, len(MF)))
        cn = np.zeros((len(T), 3, 3))
        for c in range(3):
            inc = VF[MF[T, c]]
            ok = inc >= 0
            nb = N[np.where(ok, inc, 0)]
            w = np.where(ok & ((nb * N[T][:, None, :]).sum(-1) >= hi), A[np.where(ok, inc, 0)], 0.0)
            v = (nb * w[..., None]).sum(1)
            cn[:, c] = v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-300)
        P = MV[MF[T]]
        best = np.zeros(len(T))
        for i, j in ((0, 1), (1, 2), (2, 0)):
            turn = np.arccos(np.clip((cn[:, i] * cn[:, j]).sum(1), -1.0, 1.0))
            turn[turn < lo] = 0.0
            ax = np.cross(cn[:, i], cn[:, j])
            ax /= np.maximum(np.linalg.norm(ax, axis=1, keepdims=True), 1e-300)
            ch = P[:, i] - P[:, j]
            across = np.linalg.norm(ch - (ch * ax).sum(1, keepdims=True) * ax, axis=1)
            best = np.maximum(best, across * turn / 8.0)
        out[T] = best
    return out


def _face_off_d4(faces, owner, Q, qtri, d, mtri, MV, MF, tol, near=None, shape=None, facing=None):
    """The face rule ("D4", DESIGN_FACE_D4): the face standing farthest off the mesh, judged against the part's own
    ``tol``, or None when no face is marked. Only faces with a sampled point past tol are looked at. ``Q`` are the shape's
    points on their faces' surfaces, ``d`` their distances to the mesh, ``mtri`` their nearest mesh triangles.
    A simple face: the corners of the mesh triangles nearest its points, past tol off its untrimmed surface, farthest first
    (at most D4_CHECK), each measured exactly to the trimmed face and to the whole shape; the first past tol whose nearest
    face this is marks it. A freeform face: a point is past when d exceeds tol plus the sag of the mesh triangle it lies
    over, among the face's own triangles in its nearest triangle's ring (that one itself when none lies under it).
    ``near`` (DESIGN_CORNER_FOOT) gives the face a point lies nearest by the shape's own triangles. ``facing`` (DESIGN_SAG_FACING): the
    surface's direction at each point of Q; of several triangles a point lies over, the one that faces that way gives the sag.
    Returns {face, kind, area, at, distance, points, limit, rule} for the worst marked face."""
    import trimesh
    from OCP.BRep import BRep_Builder
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.TopoDS import TopoDS_Compound

    fid = owner[qtri]
    far = d > tol
    if not far.any():
        return None
    tm = trimesh.Trimesh(MV, MF, process=False)
    sag, whole, best, feet = None, None, None, {}

    nearby = []

    def to_shape(p, reach):
        """p's distance to the whole shape; exact up to reach, the most the question asked needs"""
        if CHECK_NEAR:
            if not nearby:
                nearby.append(_NearFaces(faces.faces, tol))
            d = nearby[0].distance(p, reach)
        else:
            d = _point_to(p, whole)
        if CORNER_FOOT and near is not None and d > tol:
            i = near(p)
            d = min(d, _foot(p, faces.faces[i], feet, i))
        return d
    for fi in np.unique(fid[far]):
        mine = np.nonzero(fid == fi)[0]
        fp = mine[far[mine]]
        f = faces.faces[int(fi)]
        own_t = np.unique(mtri[mine])
        dist_s = _surface_distance(BRepAdaptor_Surface(f))
        hit = None
        if dist_s is not None:
            cv = np.unique(MF[own_t])
            dc = dist_s(MV[cv])
            past = cv[dc > tol]
            if len(past) and whole is None:
                whole = TopoDS_Compound()
                bb = BRep_Builder()
                bb.MakeCompound(whole)
                for ff in faces.faces:
                    bb.Add(whole, ff)
            order = past[np.argsort(-dc[dc > tol])][:D4_CHECK]
            look = screwlook.of(shape).get(int(fi)) if shape is not None else None
            if look is not None and len(order):
                # (the same two distances, for all the corners at once)
                ef = look.distance(MV[order])[0]
                q = np.nonzero(ef > tol)[0]
                q = q[ef[q] <= exact_distances(shape, MV[order[q]])[0] + 1e-9]
                q = next(([j] for j in q if not CORNER_FOOT or ef[j] <= to_shape(MV[order[j]], ef[j]) + 1e-9), [])
                hit = (MV[order[q[0]]], float(ef[q[0]]), int(len(past))) if len(q) else None
                order = ()
            for vi in order:
                ef = _point_to(MV[vi], f)
                if CORNER_FOOT and ef > tol:
                    ef = min(ef, _foot(MV[vi], f, feet, int(fi)))
                if ef > tol and ef <= to_shape(MV[vi], ef) + 1e-9:
                    hit = (MV[vi], ef, int(len(past)))
                    break
            if hit is None and D4A:
                # (D4a, a face's far point is the chord's sag only when the mesh triangle nearest it has its three
                # corners on the face's own surface; otherwise the face stands off the mesh there. The corner test above
                # misses a plane moved along its normal whose mesh corners all lie on its outline, each on a neighbouring
                # face at distance 0: a box's top 0.3 too high, 15 tolerances, went unmarked)
                # A point whose closest mesh point lies on an edge or a corner is nearest every triangle meeting there, and
                # which one the search names is a tie: the plane's own triangle or the wall's beside it. The point is a chord
                # when any triangle touching its closest point has its three corners on the face (on coarse meshes the tie
                # went to the wall and marked 16 right known shapes)
                tc = dist_s(MV[MF[mtri[fp]]].reshape(-1, 3)).reshape(-1, 3)
                off = (tc > tol).any(axis=1)
                if off.any():
                    VF = tm.vertex_faces
                    ko = fp[off][np.argsort(-d[fp[off]])]
                    C, _, _ = trimesh.proximity.closest_point(tm, Q[ko])
                    for j, k in enumerate(ko):
                        ring = np.array([x for x in np.unique(VF[MF[int(mtri[k])]].ravel()) if x >= 0])
                        cp = trimesh.triangles.closest_point(MV[MF[ring]], np.repeat(C[[j]], len(ring), 0))
                        touch = ring[np.linalg.norm(cp - C[j], axis=1) <= 1e-9 * (1.0 + np.abs(C[j]).max())]
                        if not len(touch):
                            hit = (Q[k], float(d[k]), int(len(ko) - j))
                            break
                        on = dist_s(MV[MF[touch]].reshape(-1, 3)).reshape(-1, 3) <= tol
                        if on.all(axis=1).any():
                            continue
                        # (a triangle bridging this face and a neighbour, at a tangent join or a slit on a coarse mesh, is a
                        # chord of the design too: a corner on this face and the rest on the shape. A face moved off its mesh
                        # has none of its nearest triangles' corners on it: the box top 0.3 high stays marked)
                        if whole is None:
                            whole = TopoDS_Compound()
                            bb = BRep_Builder()
                            bb.MakeCompound(whole)
                            for ff in faces.faces:
                                bb.Add(whole, ff)
                        if not any(on[i].any() and all(to_shape(MV[v], tol) <= tol for v, o in zip(MF[t], on[i]) if not o)
                                   for i, t in enumerate(touch)):
                            hit = (Q[k], float(d[k]), int(len(ko) - j))
                            break
        else:
            if sag is None:
                VF = tm.vertex_faces
                sag = _mesh_sag(MV, MF, VF, tm.face_normals, tm.area_faces)
            allow = sag[_nearest_under(Q[fp], mtri[fp], set(own_t.tolist()), MV, MF, VF, tm.face_normals, None if facing is None else facing[fp])]
            excess = d[fp] - tol - allow
            if (excess > 0).any():
                k = fp[int(np.argmax(excess))]
                hit = (Q[k], float(d[k]), int((excess > 0).sum()))
        if hit is None or (best is not None and hit[1] <= best["distance"]):
            continue
        g = GProp_GProps()
        BRepGProp.SurfaceProperties_s(f, g)
        best = {"face": int(fi), "kind": str(BRepAdaptor_Surface(f).GetType()).split("_")[-1].lower(),
                "area": float(g.Mass()), "at": [float(x) for x in hit[0]], "distance": float(hit[1]),
                "points": hit[2], "limit": float(tol), "rule": "d4"}
    return best


def _net_corners(shape, faces, S, owner, uv, X, MV, MF, MN, tol, stand=None, known=0.0):
    """(DESIGN_NET_CORNERS) The corners X of the mesh, which the shape's own nets read as far off, measured to the finished shape:
    {n, distance, at, face_off, seconds}, the distance and place of the farthest. The limits are the face rule's (_face_off_d4): ``tol`` on a simple face,
    ``tol`` and the mesh's sag on a freeform one, here the largest sag of the triangles that meet in the corner. face_off is what _face_off_d4 returns for a
    marked face, for the corner farthest past them, or None. A corner on a wall buried in the part is left out, as a random point is. ``stand``: triangle_sag's answer for the shape's
    triangles, where it is known already. ``known``: the worst distance so far of a shape that is poor already: a corner that can't be farther changes nothing and is passed over."""
    import trimesh
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    t0 = time.time()
    X = np.unique(np.asarray(X, float), axis=0)
    n = len(X)
    d, tri = S.nearest(X, exact_above=0.0)
    # (a shape's triangle stands off its face, by as much as triangle_sag says: only what is within tol for certain is passed over)
    bound = (triangle_sag(faces.faces, S.V, S.F, owner, uv, screwlook.of(shape)) if stand is None else stand)[tri]
    tm = trimesh.Trimesh(MV, MF, process=False)
    ring = tm.vertex_faces[cKDTree(MV).query(X)[1]]
    past = d + bound > max(tol, known)
    if JUDGE_BURIED and past.any():
        i = np.nonzero(past)[0]
        past[i[buried_points(shape, MV, MF, X[i], MN[ring[i, 0]])[0]]] = False
    X, d, tri, bound, ring = X[past], d[past], tri[past], bound[past], ring[past]
    if not len(X):
        return None
    fid = owner[tri]
    simple = {int(f): _surface_distance(BRepAdaptor_Surface(faces.faces[int(f)])) is not None for f in np.unique(fid)}
    sag = np.append(_mesh_sag(MV, MF, tm.vertex_faces, tm.face_normals, tm.area_faces), 0.0)         # (the last for the padding, -1)
    room = np.where([simple[int(f)] for f in fid], 0.0, sag[ring].max(1))
    seeds = (S.V, S.F, owner, uv) if EXACT_SEEDED and uv is not None else None
    done = np.zeros(len(X), bool)

    def exact(i):
        done[i] = True
        return exact_distances(shape, X[i], seeds=seeds)[0]

    def foot(i):
        return np.asarray(foot_distance(faces, fid[i], X[i], 0.01 * tol), float)
    # (the farthest, then the one farthest past its allowance: each stops once no corner left could be it)
    d, _, _ = exact_in_order(d, bound, exact, fallback=foot)
    far = int(np.argmax(np.where(done, d, 0.0)))
    out = {"n": n, "distance": float(d[far]), "at": [float(x) for x in X[far]], "face_off": None}
    over, _, _ = exact_in_order(d - room, bound, lambda i: exact(i) - room[i], done=done.copy(), fallback=lambda i: foot(i) - room[i])
    k = int(np.argmax(np.where(done, over, -np.inf)))
    if over[k] > tol:
        f = faces.faces[int(fid[k])]
        g = GProp_GProps()
        BRepGProp.SurfaceProperties_s(f, g)
        out["face_off"] = {"face": int(fid[k]), "kind": str(BRepAdaptor_Surface(f).GetType()).split("_")[-1].lower(), "area": float(g.Mass()), "at": [float(x) for x in X[k]],
                           "distance": float(over[k] + room[k]), "points": int((over > tol).sum()), "limit": float(tol), "rule": "d4"}
    out["seconds"] = time.time() - t0
    return out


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


def compare(shape, meshes, tol, n_points=None, seed=0, fine=False, corners=None):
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

    ``corners`` (DESIGN_NET_CORNERS): corners of the mesh that are measured
    beside the random points: they count for the largest distance and for the
    face rule, not for the shares.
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
    kind = kind_of(M, tol, MV, MF)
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
            notes["in_workers"] = CHECK_POOL
            SV, SF, owner = tessellate(shape, tol * (0.125 if fine else 0.25), notes=notes)
        elif os.environ.get("EFF_JUDGE_TESS") == "1":
            SV, SF, owner = _tessellate_kept(shape, tol * (0.125 if fine else 0.25), notes)
        else:
            if EXACT_SEEDED:
                # (the triangles' (u, v) are kept as seeds for the exact pass; the triangles themselves are the same)
                notes["want_uv"] = True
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
    buried = None
    if JUDGE_BURIED and len(P):
        # (only points the triangles put beyond the allowance are asked about: nearer ones change neither the share within
        # nor the verdict. Before the exact passes, which would otherwise measure them for nothing: test part 2, 20 s)
        far = np.nonzero(d_ms > allow)[0]
        if len(far):
            t_b = time.time()
            mask, judged = buried_points(shape, MV, MF, P[far], MN[ptri[far]])
            gone = far[mask]
            buried = {"share": float(len(gone) / len(P)), "points": int(len(gone)), "far": int(len(far)),
                      "judged": bool(judged), "seconds": round(time.time() - t_b, 2)}
            if len(gone):
                keep = np.ones(len(P), bool)
                keep[gone] = False
                P, ptri, d_ms, stri = P[keep], ptri[keep], d_ms[keep], stri[keep]
    over = np.argsort(-d_ms)[:EXACT_CAP]
    over = over[d_ms[over] > allow]
    missed = np.zeros(len(P), dtype=bool)
    x_judge = JUDGE_EXACT and handed is None and len(P)
    if x_judge:
        t_x = time.time()
        uv = notes.get("uv")
        uv = uv if uv is not None and len(uv) == len(SV) else None
        fx = _Faces(shape)
        looks = screwlook.of(shape)
        stand = (_sag_as_meshed(SV, SF, owner, notes, looks) if CHECK_POOL and uv is not None and "meshed_from" in notes else
                 triangle_sag(fx.faces, SV, SF, owner, uv, looks))
        bound = stand[stri]
        foot = lambda idx: foot_distance(fx, owner[stri[idx]], P[idx], 0.01 * allow)  # noqa: E731
    over_broke = 0
    if len(over):
        d_tri = d_ms[over].copy()
        seeds = None
        if EXACT_SEEDED and handed is None and "uv" in notes and len(notes["uv"]) == len(SV):
            seeds = (SV, SF, owner, notes["uv"])
        exact, _ = exact_distances(shape, P[over], seeds=seeds)
        missed[over] = exact < d_ms[over] - 0.5 * allow
        d_ms[over] = np.minimum(d_ms[over], exact)
        if x_judge:
            # (exact to the faces; so an answer
            # past the triangle's reading plus its sag is measured again by the local projection, and the smaller stands)
            e = np.where(np.isfinite(exact), exact, d_tri)
            bad = e > d_tri + bound[over] * (1 + 1e-9)
            if bad.any():
                e[bad] = np.minimum(e[bad], np.asarray(foot(over[bad]), float))
                over_broke = int((e > d_tri + bound[over] * (1 + 1e-9)).sum())
            d_ms[over] = e
    max_exact = None
    if x_judge:
        # The largest distance exact to the faces, wherever it falls below the limit too: a judged distance is to the
        # shape's triangles, which stand off their faces by up to their own sag (test part 7: judged 0.056-0.088,
        # truly 0.027-0.030, the seed moving the max), so points are measured exactly in descending order until no
        # point left could beat the exact maximum (exact_in_order).
        done = np.zeros(len(P), dtype=bool)
        done[over] = True
        seeds = (SV, SF, owner, uv) if EXACT_SEEDED and uv is not None else None
        d_ms, n_x, broke_x = exact_in_order(d_ms, bound, lambda idx: exact_distances(shape, P[idx], seeds=seeds)[0],
                                            done=done, fallback=foot, block=screwlook.BLOCK if looks else 64)
        max_exact = {"measured": int(n_x), "bound_broke": int(broke_x), "over": int(len(over)), "over_broke": over_broke,
                     "uv": uv is not None,
                     "bound_max": float(bound.max()) if len(bound) else 0.0, "seconds": round(time.time() - t_x, 2)}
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
    if not (VERDICT_FACE and placed is not None):
        face_off = None
    elif FACE_D4:
        face_off = _face_off_d4(faces, owner, Q, qtri, d_sm, mtri, MV, MF, tol,
                                lambda p: int(owner[S.nearest(np.asarray(p, float)[None], exact_above=0.0)[1][0]]), shape, *((SN,) if SAG_FACING else ()))
    else:
        face_off = _face_off(faces, owner, Q, qtri, d_sm, MV, MF, SV, SF)
    net = None
    if corners is not None and len(corners) and FACE_D4 and VERDICT_FACE and placed is not None:
        net = _net_corners(shape, faces, S, owner, notes["uv"], corners, MV, MF, MN, tol, stand if x_judge else None,
                          max(float(d_ms.max()), float(d_sm.max())) if face_off else 0.0)
        if net and net["face_off"] and (face_off is None or net["distance"] > face_off["distance"]):
            face_off = net["face_off"]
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
    max_bound = False
    if MAX_BOUND and (len(d_ms) or len(d_sm)):
        # (12-18: Surface.nearest refines a point to its exact nearest triangle only past half the
        # allowance; below it the quick guess stays, and a guess reads high. Mesh -> shape is measured exactly in order
        # when x_judge; shape -> mesh never is. So a largest figure under half the allowance from a guessed side is an
        # upper bound, not a max: test part 18 read 0.0088 where brute force gives 0.0006. It is said so, and the
        # worst point is placed on the exact side, never on a guess)
        half = 0.5 * allow
        ms_exact = bool(x_judge)
        sm_bound = len(d_sm) and d_sm[k2] < half
        ms_bound = len(d_ms) and not ms_exact and d_ms[k] < half
        max_bound = bool(sm_bound or ms_bound)
        if max_bound and ms_exact and len(d_ms):
            worst = P[k]
    if net and net["distance"] > worst_d:
        # (measured, not a bound)
        worst, worst_d, max_bound = net["at"], net["distance"], False
    return {
        "max_bound": max_bound,
        "empty": False,
        "coarse_faces": len(notes["coarse"]),
        # (DESIGN_TESS_TRUE: faces whose triangles had to be meshed finer, trimmed, or stay unsure, by how)
        **({"tess_true": _count_how(notes["tess_true"])} if notes.get("tess_true") else {}),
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
        "buried": buried,
        "chords": int(chords),
        "face_off": face_off,
        "corners": net,
        "max_exact": max_exact,
        "worst": [float(x) for x in worst],
        "worst_distance": worst_d,
        "points": {"mesh": P, "mesh_dist": d_ms, "mesh_angle": ang, "mesh_tri": ptri,
                   "shape": Q, "shape_dist": d_sm, "shape_mesh_tri": mtri},
    }
