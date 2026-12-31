# Modified 2026-12-30 (EFF_SEED_FEWER, EFF_SEED_FITS, EFF_SEED_TURNS; the last stands on and does without the other two, which are off; speed only): the surface passes (_seed_pass) are shared out from
# fewer facets on and only with workers of this process's arithmetic; the fits made in a worker come back; or the whole pass goes in small turns (seedturns.py).
# Modified 2026-12-30 (EFF_CYLINDER_STEPS and DESIGN_CYLINDER_LOOK, standing on): the cylinder through a blend's corners (corner_surface) is looked for in many places at once first, and its fits' Jacobians are worked out in one go (cylinderlook.py).
# Modified 2026-12-30 (EFF_MERGE_OUTLINE, standing on, speed only): two patches' joint outline is put together from their own (_Outlines), not counted again from all their triangles.
# Modified 2026-12-29 (with DESIGN_THREAD_PLACED=1, standing on): analyze hands the threads it found to placed.py, and stops there where they are to be placed.
# Modified 2026-12-28 (DESIGN_PROVED_PATCH, standing on): a patch that is a whole smooth area of the mesh and whose own
# corners state its surface at the file's precision is not refused for its small turn (_proves_itself, asked in _revolved_feature).
# Modified 2026-12-28 ("G near"; with DESIGN_INCH_NEAR=1, standing on): a radius that is round in the
# file's own numbers and in the other measuring system, which the file shows elsewhere, takes the one nearer the radius measured (_bridge_rows, _bridge_decide).
# Modified 2026-12-28 (EFF_FACET_KEEP, standing on, speed only): _merge_on_plane_kept, the merging of flat facets on their planes with each round asking only what the last one changed.
# Modified 2026-12-28 (DESIGN_STRADDLE_FILE, standing on): a flat that the mesh states
# joins a neighbouring patch only if the corners inside it lie on that surface within what the file states (_absorb_straddlers, _inner_corners, _file_limit).
# Modified 2026-12-26: one_value, the corners load_stl joins given one value, for the second mesh repair (DESIGN_SECOND_WELD, standing on).
# Modified 2026-12-26 (with MM_S2C_KEPT_CHECK set, off in use): the axes near a patch, where kept, are
# worked out afresh on every hit and compared (keptcheck.py). Unset, nothing changes.
# Modified 2026-12-27 (with DESIGN_KEPT_VALUES=1, standing on): the first half of DESIGN_ORDER_FREE by itself: a
# joined corner keeps the value the file wrote most often (_kept_values), not the one written last; the flat merge stays as it is.
# Modified 2026-12-26 (with DESIGN_SUM_PIECES=1, standing on): the long products of _cone, _tube_fit and corner_surface summed in pieces (longsum.product), so that
# neither the number of threads nor the library's block length changes a digit.
# Modified 2026-12-26 (with DESIGN_OFFRAMP=1): the evidence of a run started again counts (bridge_prior); bridge_late says whether a body read late changes radii already used.
# Modified 2026-12-26 (with DESIGN_PART_EXACT=1, standing on): exact_weld compares a split part's exact copy (mmm/meshio.EXACT_HEAD) by its doubles.
# Modified 2026-12-25 (with DESIGN_GRID_STEP=1, standing on): the mesh's grid, its
# noise and the half step (grid_noise, Mesh, _file_rounding) take the step of the object the body was cut from (mmm/precision.body_grid, step_of); the loader hands the triangles over to be read.
# Modified 2026-12-23: adopt_body puts back one body's own corner tolerance (_mesh_tol)
# and tools (mesh.tools) in the main process before its stages after the analysis (convert._prepare_rest: snap, the flat
# net, the blends), as the workers do; they read the last analysed body's. Every body's are equal today: no file changes.
# Modified 2026-12-17: FRONT_TOL, SOURCE_CHECK and PIPE_SIMPLE ask the body's tray at the start of
# its analysis (_ask_tools: the DESIGN_ switch when set, else whether a cart laid the instrument); the answer travels to the
# workers on the mesh (mesh.tools, _adopt_tools). Route off: the switch alone, as before.
# Modified 2026-12-15 (with DESIGN_SCAN_FLATS=1, standing on: mms2c/__init__.py STANDING): the front's mesh kind applies the never-a-scan
# rule (fidelity.kind_of).
# Modified 2026-12-14 (report-only): the thread pass's own answer goes
# into the body's content data in its tray's case (_thread_answer); nothing reads it.
# Modified 2026-12-14 (report-only): a Mesh keeps its body's tray as plain data (Mesh.tray), so
# the tray travels to the workers with the work; nothing reads it yet.
# Modified 2026-12-13 (with DESIGN_ORDER_FREE=1, off by default):
# results by geometry, not by the triangle order. The load weld keeps for a joined corner the value written most often (ties: the
# smallest coordinates) instead of the one written last (_kept_values); the flat merge (_merge_on_plane) measures an equal-corner
# pair both ways (the larger), breaks ties in its distance by the larger joined area and then by place, and fits planes to corners sorted by
# place (_by_place).
# Modified 2026-12-12 (a fixed number replaced; the grid rule): precision._grid is handed the triangles too, for
# DESIGN_GRID_CURVED (off; mmm/precision._rounded).
# Modified 2026-12-12 (a fixed number replaced; with DESIGN_WELD_DISTANCE=1, off by default): the load weld
# joins corners by distance (_distance_labels: a group joins only if every two of its corners lie within the step) instead of by
# the grid's bins, whose edges fall elsewhere on a copy at another scale (test part 2 x0.1, test part 21 x25.4).
# Modified 2026-12-09 (with DESIGN_SNAP_NO_WORSE=1, off by default): snap's corner test also takes a rim cluster's rounded value for a member whose corners it fits strictly better than the member's own surface does, where today's absolute 2 tol refuses it (a loose fillet band at 1.500268 refused 1.5).
# Merged 2026-12-09: the bridged-units rule moved onto the development version; the plate-rims hand-back now runs in _rim_finish, after any bridged pick, and a bridged cluster counts as rounded.
# Modified 2026-12-06 (the plate-rims entry): _half_step reads a placed writer's spacing_abs where the values read as doubles (a 3MF object's float32 values moved by its build item): half of it, rounded to nearest. Before, u was the text's last digit on the Bambu plates (7.6x to 95x too tight) and a double's last bit on a float32 object written as exact binary values (every rim refused). And _rim_groups hands a cluster back to the old rule when it takes no round value and its interval is wider than the old rule's own share.
# Modified 2026-12-15 (with DESIGN_GRID_ONE=1, standing on since 12-16): grid_noise reads the decimal grid from mmm.precision._grid, the one reading of it, in place of its own fixed steps, whose window 2.5e-7 |p| passed most unrounded float32 values past |p| ~ 150 and read a 0.0001 grid there that the file's numbers don't show.
# Modified 2026-12-06 (with DESIGN_RIM_BRIDGED=1 and DESIGN_RIM_SIGFIG=1, off by default): an exact-rim cluster may take its value in the other measuring system when another value of the file witnesses that system (fewer whole digits there than the file's own numbers need), weighed over EVERY body of the file (snap_read, file_evidence, snap_set; a split 3MF's parts through bridge_hand/bridge_take/bridge_changes), inch fractions tried at every decimal scale with their luck summed (_reading_pick), and the log names the witnesses (_bridge_rows, _bridge_witnesses, _bridge_decide, _bridge_apply).
# Modified 2026-12-06 (the rule; with DESIGN_RIM_SIGFIG=1, off by default): exact rims' round pick, with no unit known, steps through the cluster's own significant digits (leading zeros and the decimal point's place not counted) instead of the decimal ladder 1... DESIGN_ROUND_GRID in the file's unit, so a cm or x10 copy picks the same length (_sigfig_steps).
# Modified 2026-12-03 (with DESIGN_FLATNET=1, the net): a curved feature whose facets' corners one plane holds at the file's precision is refused where a stage's features are accepted, and noted (FLATNET lines; _flat_net, flat_net_filter, flatnet_report).
# Modified 2026-12-06 (with DESIGN_HORN_TORUS=1, off by default): _band_tori's tube() asks fitting.ring_radius for its spindle test, so a horn fillet assembled from tube pieces (R fitted a few millionths below r) is kept with R = r, as at the other five places.
# Modified 2026-12-05 (with DESIGN_EXACT_RIMS=1, off by default): snap groups and sets cylinder radii from their exact rims (exactfit.fit_chain at the file's rounding) by their worst-case bounds, in place of the fixed 2e-3 share (_exact_rim, _rim_groups); a cluster takes the roundest value inside its rims' interval on a level the interval resolves (RIM_ROUND_CHANCE), else its best-bounded rim.
# Modified 2026-12-04: DESIGN_FRONT_PRECISION split in two: the flat merge stays under it, the corner tolerance and grid noise move to DESIGN_FRONT_TOL (off).
# Modified 2026-12-03 (with DESIGN_FRONT_PRECISION=1): the front end's corner tolerance (_mesh_tol, from TOL), its grid noise (grid_noise's fixed steps) and the flat merge's tolerance read the mesh's measured precision (mmm/precision.py), so they scale with the file.
# Modified 2026-12-03 (DESIGN_REPAIR_SCALED, off by default): the load weld's grid is the file's own precision
# instead of WELD_GRID's 1e-4 mm (_weld_grid; fixed lengths). 2026-12-04: its number format's only, never a decimal grid.
# Modified 2026-12-03 (the same output): _measure_statement reads its measurement from the shared mmm/precision.of_mesh, kept as mesh.precision.
# Modified 2026-11-25 (Profile Surfaces; with DESIGN_PRISM=1): analyze reads the extrusion the part is built on (prism.py) before the surface passes (_prism_pass).
# Modified 2026-11-21 (design-intent prototype, NOT FOR MERGING; with DESIGN_SOURCE_CHECK=1): on a clean mesh whose corners state its surfaces to a measured precision, a cylinder or cone fitted to a blend's corners (corner_surface) is kept only if its median corner lies within 0.65 of that precision (_measure_statement).
"""
Find curved surfaces in a triangle mesh so they can be rebuilt as true curves.

The mesh is split into patches, each lying on one simple surface:

  cylinder  round holes, pins, straight rounded edges (fillets)
  cone      countersinks, chamfers around round edges, cone tips
  sphere    domes, dimples, balls, rounded corners where three edges meet
  torus     rounded edges that follow a curve (the corners of a rounded box lid,
            a fillet around the base of a pin, a rounded rim on a hole)

How a patch is found: take two or three neighbouring facets, work out the one
surface they could lie on, then grow outwards while the facets' corners stay on
that surface. Straight chamfers and flat faces need nothing: they are already
exact planes.

A patch is only accepted if its outline follows the surface's natural boundary
lines (for a cylinder: the two end circles and the two straight sides). This
rejects partial matches, holes crossed by other features, oblique cuts and so on;
those areas simply stay faceted.

Each accepted patch records its exact surface and its boundary lines; build.py
turns it into one true curved face and stitches it to the flat faces around it.
"""
import copy
import hashlib
from mmm import faults
from mmm import keptcheck
import math
import os
import pickle
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

from . import progress, restart
from .accuracy import scale
from .longsum import product
ACCURACY = scale("features")

import numpy as np

TOL = 0.001          # mm: CAD exports put mesh corners on the true surface to within this
FLOAT_TOL = 2e-7     # plus this fraction of the largest coordinate (STL stores 32-bit floats)
FRONT_PRECISION = __import__("os").environ.get("DESIGN_FRONT_PRECISION") == "1"   # constants programme M1: the flat merge joins facets by where their corners lie, at the file's precision (mmm/precision.py), with no angle
STRADDLE_FILE = __import__("os").environ.get("DESIGN_STRADDLE_FILE", "0") == "1"   # (2026-12-28, standing on) a flat the mesh states joins a patch beside it only if the corners inside it lie on that within what the file states (_absorb_straddlers)
GRID_ONE = __import__("os").environ.get("DESIGN_GRID_ONE") == "1"   # (standing on 12-16) grid_noise and the mesh's noise read the grid from mmm.precision._grid, as DESIGN_FRONT_TOL's noise does without its corner tolerance; off: grid_noise's fixed steps
FRONT_TOL = __import__("os").environ.get("DESIGN_FRONT_TOL") == "1"   # constants programme M1, split from FRONT_PRECISION 12-04: the corner tolerance (_mesh_tol) and grid noise read precision.limit / precision._grid. Off: measured on flats only, it asked 4 roundings of every curved corner on Onshape's 00000492 and lost every cylinder; to be rebuilt on corners against a least-squares refit
EXACT_RIMS = __import__("os").environ.get("DESIGN_EXACT_RIMS") == "1"   # constants programme, place 2: snap groups and sets a cylinder's radius from its exact rims (exactfit) where it has them, by their worst-case bounds in place of the fixed 2e-3 share; off: as before
RIM_BRIDGED = __import__("os").environ.get("DESIGN_RIM_BRIDGED") == "1"   # (DESIGN_RIM_SIGFIG) the "bridged units" rule, 12-06: a cluster may take its value in the other measuring system (inches for a mm file, mm for an inch file, or whole inch fractions) when that reads with no more digits than the file's own numbers need and at least one OTHER cluster of the file reads in that system with fewer; off: the file's own digits only
INCH_FRACTIONS = (1 / 2, 1 / 4, 1 / 8, 1 / 16, 1 / 32, 1 / 64)   # (DESIGN_RIM_BRIDGED) inch fractions counted as short values ("fractions as short"); 1/64 in is the finest fraction a drawing usually gives (LEDGER)
SNAP_NO_WORSE = __import__("os").environ.get("DESIGN_SNAP_NO_WORSE") == "1"   # snap takes a rim cluster's rounded value also where it fits the member's corners strictly better than the member's own surface (a loose band refused a round value that fits it better); group means and unrounded values keep the 2 tol test; off: as before
INCH_NEAR = __import__("os").environ.get("DESIGN_INCH_NEAR") == "1"   # (2026-12-28, standing on; beside DESIGN_RIM_BRIDGED) of two round values, one in each system, the one nearer the radius measured
RIM_SIGFIG = __import__("os").environ.get("DESIGN_RIM_SIGFIG") == "1"   # (DESIGN_EXACT_RIMS) the rule, 12-06: roundness by significant digits, not by millimetres (0.5, 0.05, 5 and 50 are one digit each), so the round pick is the same in any power-of-ten unit; off: the decimal ladder in the file's unit
RIM_ROUND_CHANCE = 0.1   # (DESIGN_EXACT_RIMS) the accepted chance, per decision, that a non-round radius's rim interval holds a round value of a level by luck: a level of step s is used only where the interval is no wider than this times s. Dimensionless (the same results anywhere from 0.05 to 0.2)
FLATNET = __import__("os").environ.get("DESIGN_FLATNET") == "1"   # the "is it simply flat" net: a curved surface about to take facets whose corners one plane holds at the file's precision is refused, and every refusal is noted (FLATNET lines; _flat_net)
FLATNET_FILE = "MM_S2C_FLATNET_FILE"   # the run's file of notes, shared with the workers (as mmm/faults.py's file is)
if FLATNET and not __import__("os").environ.get(FLATNET_FILE):
    import tempfile as _tf, time as _tm
    __import__("os").environ[FLATNET_FILE] = __import__("os").path.join(_tf.gettempdir(), f"stl2curves_flatnet_{__import__('os').getpid()}_{_tm.time_ns()}.jsonl")
WELD_DISTANCE = __import__("os").environ.get("DESIGN_WELD_DISTANCE") == "1"   # (2026-12-12, off) the load weld by distance: _distance_labels
ORDER_FREE = __import__("os").environ.get("DESIGN_ORDER_FREE") == "1"   # (2026-12-13, off) results by geometry, not by triangle order: the load weld's kept value and the flat merge (_merge_on_plane)
KEPT_VALUES = __import__("os").environ.get("DESIGN_KEPT_VALUES") == "1"   # (2026-12-27, standing on) the load weld's kept value alone, without the flat merge
WELD_GRID = 1e-4     # mm: corners on one cell of this grid are joined when the file is read (see load_stl; with
                     # DESIGN_REPAIR_SCALED the file's own precision instead: _weld_grid)
MIRROR = False          # search one side of a mirror-symmetric part, the other by mirroring (off: see CLAUDE.md)
MIRROR_SHARE = 0.5      # a mirrored surface takes the facets on it if they cover this share of its own area
NORMAL_DEG = 30      # a facet may tilt this far from the true surface normal (coarse meshes)
SMOOTH_DEG = 40      # facets meeting at a gentler bend than this can be one curved surface
COPLANAR_DEG = 0.05  # triangles closer to flat than this are merged into one facet
MAX_SAG = 0.25       # mm: the middle of a facet may sit this far inside the curve (coarse meshes)
BEND_SLACK_DEG = 8   # neighbouring facets must bend by what the surface predicts, within this
MIN_SPAN_DEG = 15    # a partial patch must curve through at least this much
EXACT_CARVE_MIN = 100       # facets: a cylinder, cone, torus or sphere patch this big blamed for trouble gives up only its facets near it
PINHOLE_FACETS = 4          # facets: a hole this small closed in by one patch, on its corners, is the patch's
SAME_FACETS = 30            # a cylinder, torus or sphere found over this many facets ...
SAME_TOL = 0.003 * ACCURACY   # mm: ... takes in a strip beside it whose corners lie this near it,
SAME_TILT_DEG = 10          # ... fitted as nearly the same surface: axes within this,
SAME_SHARE = 0.15           # ... radii (and sphere centres) within this share
JOINT_STRAY = 0.25          # two such pieces become one if a surface fitted to both holds all
                            # their facets to the mesh tolerance but this share of the smaller's
CORNER_FIT_FACETS = 8       # a smooth area of at least this many facets ...
CORNER_FIT_DEV = 0.005 * ACCURACY  # mm: ... every corner this near a cylinder fitted to them is
                            # one (at 0.02 the GPS case back's tapped thread failed: 1,502 -> 3,032)
CORNER_FIT_MAX_R = 1000.0   # mm: ... of at most this radius (more is a plane)
# DESIGN_SOURCE_CHECK (11-21, design-intent prototype, off by default): on a clean mesh whose corners state its
# surfaces to a measured precision (_measure_statement), a cylinder or cone fitted to a blend's corners
# (corner_surface) is kept only if its median corner lies within SOURCE_LIM of that precision, the limit the stated
# rule (mmm/stated.py, R1) holds every simple surface to later. On the 29 parts where R1 opened features of ours, 202
# of 214 came from the blends stage (at least 38 of the 61 sampled through corner_surface), held to CORNER_FIT_DEV
# (0.025 mm at the default accuracy: 1,250 times a 2e-5 mm mesh's precision). Coarse exports and scans keep it.
SOURCE_CHECK = __import__("os").environ.get("DESIGN_SOURCE_CHECK", "0") == "1"
SOURCE_LIM = 0.65       # precisions: the median corner of a corner-fitted surface on a clean mesh (stated.STATED_LIM)
KIND_QUALITY = None     # the run's quality, set by merged._front (the tolerance mesh_kind judges by)
# DESIGN_PIPE_SIMPLE (11-21, off by default): on such a mesh, a pipe (pipes.add_pipes) whose own corners a torus (a
# circular spine) or a cylinder (a straight one) holds within SOURCE_LIM of the precision becomes that surface
# (pipes.simple_pipes). 00006051: the designer's fillet ring, a torus R 3.048 r 0.381, came out as pipes of r 0.214.
PIPE_SIMPLE = __import__("os").environ.get("DESIGN_PIPE_SIMPLE", "0") == "1"
# FRONT_TOL, SOURCE_CHECK and PIPE_SIMPLE are instruments of the route (carts.py: corner_tolerance_at_floor, source_check,
# simple_pipe). Each body's analysis asks its tray (route.has: the DESIGN_ switch when the user set one, "1" or "0", else
# whether a cart laid it out), and the answer travels to the workers on the shared mesh (mesh.tools, _adopt_tools). The
# values above are what a tool run alone, with no analysis, works from: the switch, as before.
TOOL_FLAGS = {"corner_tolerance_at_floor": "FRONT_TOL", "source_check": "SOURCE_CHECK", "simple_pipe": "PIPE_SIMPLE"}


def _ask_tools():
    """The three tools for the body about to be analysed, from its tray; set here and returned for the mesh."""
    from . import carts, route  # noqa: F401  (the instruments are registered by carts)
    got = {flag: bool(route.has(name)) for name, flag in TOOL_FLAGS.items()}
    globals().update(got)
    return got


def _adopt_tools(mesh):
    """In a worker: the tools the shared mesh's body was analysed with."""
    t = getattr(mesh, "tools", None)
    if t:
        globals().update(t)


def adopt_body(mesh, tol):
    """In the main process, before one body's stages that run after every body is analysed (snap, the flat net, the
    blends): that body's own corner tolerance and tools, as a worker takes them (_adopt_tools). convert._prepare_rest
    analyses every body first, so without this those stages read the last analysed body's."""
    global _mesh_tol
    _mesh_tol = tol
    _adopt_tools(mesh)
LAND_TOL = 0.002     # mm: narrow strips round a known axis with corners this near one radius ...
LAND_MIN = 3         # ... at least this many of them (and MIN_SPAN_DEG between them) ...
LAND_MAX_FACETS = 12 # ... of at most this many facets each (bigger ones stand alone) ...
LAND_TILT_DEG = 3    # ... each facet facing this near straight out from the axis: cylinders
CREASE_DEG = 20      # a one-ring cone must meet a neighbour at a crease at least this sharp
MIN_CORNERS = {"cylinder": 8, "cone": 10, "sphere": 8, "torus": 12}
# A patch whose outline doesn't follow its own boundary lines (e.g. a hole running
# out through a sloped face, or a rounded knob cut by another feature) is accepted as
# a "trimmed" patch. Without the outline check to lean on, it needs more evidence:
WHOLE_ON_SURFACE = 0.6     # a region fitted whole: this share of its corners on the surface
WHOLE_STRAY = 0.02          # mm: how far the rest (outline corners on a seam) may stray
# A region taken whole although its corners stray from the surface (a mesh exported
# coarsely, or rounded off, keeps its cylinders only to a hundredth of a millimetre or
# so; cut into strips instead, every strip fits a cylinder of its own, wrong radius):
NOISY_MAX = 0.02 * ACCURACY  # mm: every corner this close to the surface ...
NOISY_TYPICAL = 0.01 * ACCURACY  # ... nearly all of them (95%) this close ...
NOISY_TURN_DEG = 60         # ... the region turning at least this far (a gently curved patch fits anything)
NOISY_MIN_FACETS = 12       # ... with at least this many facets
TRIMMED_MIN_CORNERS = 12
TRIMMED_MIN_FACETS = 6
TRIMMED_MIN_TURN_DEG = 15   # the facets must face in directions at least this far apart
PROVED_PATCH = __import__("os").environ.get("DESIGN_PROVED_PATCH") == "1"   # (2026-12-28, standing on)... unless the patch proves itself (_proves_itself):
PROVED_PLACES = 6       # its inner corners stand in at least this many places round the axis, and on twice as many circles as its profile has unknowns,
PROVED_SHARE = 0.01     # and state each radius it has to within this share: a change as big would leave them at the file's precision,
PROVED_OUTLINE = 2.0    # its outline's corners lie within this many times that precision (the least proven of these numbers: it rests on one part, ABC 00006562, whose 40 outlines stay within 1.42),
PROVED_ROOM = 4.0       # and the mesh's tolerance, by which its triangles were taken, is at least this many times that precision
# A round surface drawn coarsely is cut into even steps round its axis; one flat facet spanning
# far more than the others is a flat face the designer drew (a hexagonal vent's bevel: six
# straight runs of 42 deg between corner fans of 3 deg steps, taken as one cone 0.19 mm off the
# runs' middles; Raspberry Pi 5 air-vent case, Duvdivan's report on #9)
UNEVEN_MIN_DEG = 15         # deg: a facet spanning more than this round the axis ...
UNEVEN_RATIO = 4.0          # ... and this many times the typical facet's span is a straight run
UNEVEN_MIN_RUNS = 2         # runs that refuse a revolve patch of at least ...
UNEVEN_MIN_FACETS = 8       # ... this many facets (a small candidate of 3-5 facets, one 34 deg and two
                            # slivers, is a seed still growing: refused, a screw went 346 -> 998 faces)
# (cones only: a chamfer round a polygon. A screw's thread-crest cylinders have long strips winding
# round the axis that span 20-47 deg each though the surface is round; refused, 06_Screw 364 -> 540)

# Loose pass (run last, on leftovers only; the approach of the stlToSolid project):
# accept any patch the surface explains geometrically, without the outline and crease
# rules. Accuracy is still guaranteed by the corner, interior and normal checks; the
# strict passes run first so clean patches keep their exact natural boundaries.
LOOSE_NORMAL_DEG = 8        # facet normal vs surface normal (plus the facet's own spread)
LOOSE_MAX_GAP = 0.08        # mm: facet interiors (centres, edge midpoints) vs surface
LOOSE_MIN_TURN_DEG = {"cylinder": 6, "cone": 6, "sphere": 20, "torus": 20}
LOOSE_MIN_FACETS = {"cylinder": 3, "cone": 6, "sphere": 8, "torus": 8}
_loose = False
_anchored = False   # the surface is pinned by the faces around it (fillets.py): trust it
_axis_vouched = False   # on an axis another patch already has, in a rounded-off mesh: a cut-to-
                        # shape patch may hand over smoothly (to its own fillets) all round
TWO_PI = 2 * math.pi
_deadline = None            # time.time() by which the whole conversion should be done
_budget = None              # (seconds; both set by stl2curves.stl_to_solid)


def time_left():
    """Seconds left of the conversion's time limit (infinite without one). Only the
    optional refinements heed it (fitting blends, hunting down troublemakers): finding
    patches cut short leaves the rest to become hundreds of slow blends."""
    return math.inf if _deadline is None else _deadline - time.time()


# ---------------------------------------------------------------- mesh

def load_stl(path):
    """Return welded vertex array and triangle index array for a binary or ASCII STL (or
    an OBJ, PLY or OFF file, by its extension).

    The file is read by MMM's reader (mmm/meshio.py), which takes the same numbers from
    a well-formed file and refuses a broken one with a message for the user (MeshError):
    our own parse took only the exact binary layout and otherwise any line starting with
    "vertex", and crashed on empty files, wrong counts and stray tokens. Triangles with
    broken numbers are dropped, and a mesh with nothing left after welding is refused."""
    from mmm import meshio as mio
    ext = Path(path).suffix.lower()
    tris = mio.read_any(str(path)) if ext in (".obj", ".ply", ".off") else mio.read_stl(str(path))
    tris = tris[np.isfinite(tris).all(axis=(1, 2))]
    verts = tris.reshape(-1, 3)
    # how the file wrote its numbers, read once here from all of them, in the parent process before any worker starts:
    # every mesh measured from this file takes this one reading (precision.set_file: one floor per file)
    from mmm import precision
    precision.set_file(precision.read_file(verts, tris=np.arange(len(verts)).reshape(-1, 3)) if len(verts) else None)    # (the tray decides the print reading)
    if len(verts):
        diag = float(np.linalg.norm(verts.max(0) - verts.min(0)))
        if diag > 0:
            mio.check_size(diag, float(np.abs(verts).max()))
            # (the weld's integer keys below overflow int64 past 9e14 mm)
            if float(np.abs(verts).max()) > 9e13:
                raise mio.MeshError("This model's coordinates are too large for the reader. "
                                    "Scale it down in the program that made it (it may have been saved "
                                    "in the wrong unit), and export it again.")
    # corners joined on a WELD_GRID mm grid, which closes the hairline cracks of files that
    # write a shared corner twice slightly differently (see exact_weld for very fine meshes)
    pts, tris = _welded(verts, _corner_keys(verts), first=_file_order())
    if not len(tris):
        raise mio.MeshError("Every triangle in this mesh is squashed flat (or has broken numbers), so there is "
                            "no shape to convert.")
    return pts, tris


def _corner_keys(verts):
    """One row of integers per corner of verts: the corners the load joins into one have equal rows."""
    step = _weld_grid(verts)
    return _distance_labels(verts, step)[:, None] if WELD_DISTANCE else np.round(verts * (1.0 / step)).astype(np.int64)


def one_value(tris):
    """(DESIGN_SECOND_WELD) The triangles (n, 3, 3) with the corners that load_stl joins given one value, the value it
    keeps: one the file wrote, never a mean. For MMM's mesh repair, which then joins identical corners only: its own join reaches a
    fixed share of the part's size, up to 8 times the file's precision, and puts the joined corner at the mean. Triangles with
    broken numbers are left as they are, for that repair to count."""
    tris = np.array(tris, dtype=np.float64)
    ok = np.isfinite(tris).all(axis=(1, 2))
    verts = tris[ok].reshape(-1, 3)
    if not len(verts):
        return tris
    _, inv = np.unique(_corner_keys(verts), axis=0, return_inverse=True)
    inv = inv.ravel()
    n = int(inv.max()) + 1
    if KEPT_VALUES or ORDER_FREE:
        kept = _kept_values(verts, inv, n)      # (as _welded: the two repairs start from one set of corners)
    else:
        kept = np.zeros((n, 3))
        kept[inv] = verts        # (the value written last, as _welded keeps it)
    tris[ok] = kept[inv].reshape(-1, 3, 3)
    return tris


def _distance_labels(verts, step):
    """One label per corner of verts for the load weld by distance (DESIGN_WELD_DISTANCE): corners written identically share one;
    distinct corners linked by distances within step form a group, which is joined only if every two of its corners lie within
    step of each other. A chain whose ends lie further apart than step is detail finer than the step, not one corner the file
    wrote twice, so it is left as written (repair's crack step still joins open edges there). No bins: the same corners join
    wherever a grid's cell edges would fall, so a part and its copy at any scale weld alike."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree

    v = np.asarray(verts, dtype=np.float64)
    u, inv = np.unique(v, axis=0, return_inverse=True)
    inv = inv.ravel()
    lab = np.arange(len(u))
    pairs = cKDTree(u).query_pairs(step, output_type="ndarray") if len(u) > 1 and step > 0 else np.zeros((0, 2), int)
    if len(pairs):
        n, comp = connected_components(coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(u), len(u))),
                                       directed=False)
        order = np.argsort(comp, kind="stable")
        starts = np.r_[0, np.nonzero(np.diff(comp[order]))[0] + 1, len(order)]
        for a, b in zip(starts[:-1], starts[1:]):
            g = order[a:b]
            if len(g) < 2:
                continue
            q = u[g]
            if np.linalg.norm(q[:, None, :] - q[None, :, :], axis=2).max() <= step:
                lab[g] = g.min()
    return lab[inv]


def _weld_grid(verts):
    """The load weld's grid step. WELD_GRID (1e-4 mm) unless DESIGN_REPAIR_SCALED is on; then the file's own precision
    (four steps of its number format at the part's size: precision.FORMAT_STEPS x precision's rounding; the decimal grid a file may round
    to is no reason to join, see below). "A shared corner written twice slightly differently" is the exporter's rounding, which is a
    quantity of the file's own numbers: 1e-4 in file units joined corners that are distinct in an inch file (an M10x1.5 at
    /25.4 lost 27% of its triangles; ABC 00000492 grew walls of zero thickness) and joined nothing a ten-times file needed.
    A wider hairline crack is still closed by repair's crack step, which joins only open edges."""
    from . import repair
    if not repair.SCALED or not len(verts):
        return WELD_GRID
    from mmm import precision
    # (the number format's spacing only, never the decimal grid: rounding to a grid writes one point twice the same way and
    # keeps distinct corners at least a step apart, so the grid gives no reason to join anything. With the grid in, a box on
    # whole units read as a grid of 1 and welded to a point, 2026-12-04)
    m = precision.of_mesh(verts, np.arange(len(verts)).reshape(-1, 3), [], name="the file's corners")
    return precision.FORMAT_STEPS * m.rounding


def exact_weld(path):
    """(points, triangles) with only identical corners joined, or None unless that leaves a
    clean closed mesh (no open edge, no edge of three or more triangles). For a mesh finer
    than WELD_GRID, whose grid weld joins the ends of real edges: Bravo's motor shaft joint
    (469k triangles across 27 mm, 920 edges under 1e-4 mm) came out of the grid with 42
    edges of three triangles, 24 still there after repair, so no solid could be closed and
    the build fell back to 25,488 patches, though the file is watertight as written
    (2026-10-30). Used only where the repaired grid weld still has such edges (merged.py)."""
    from mmm import meshio as mio
    ext = Path(path).suffix.lower()
    tris = mio.read_any(str(path)) if ext in (".obj", ".ply", ".off") else mio.read_stl(str(path))
    tris = tris[np.isfinite(tris).all(axis=(1, 2))]
    verts = tris.reshape(-1, 3)
    # (identical as stored: the 32-bit floats' bits, a split part's exact copy's the doubles', with -0 and +0 made one)
    key = (np.ascontiguousarray(verts, dtype=np.float64) + 0.0).view(np.int64) if mio.is_exact(path) else (
        (verts.astype(np.float32) + np.float32(0)).view(np.int32).astype(np.int64))
    pts, tris = _welded(verts, key, first=_file_order())
    return (pts, tris) if len(tris) and not _defects(tris) else None


def _file_order():
    """DESIGN_FILE_ORDER (2026-12-03, off by default; on with DESIGN_REPAIR_SCALED too): the welded corners are numbered by
    first appearance in the file instead of by the sort of their weld keys. A key's sort depends on the grid, and so on the
    file's unit: a part and its inch twin came out with their corners in different orders, and a conversion moves by chance
    with the order. The file's own order needs no number, costs nothing, and is the same for a part and its twin wherever the
    corners group alike."""
    import os
    return os.environ.get("DESIGN_FILE_ORDER") == "1" or os.environ.get("DESIGN_REPAIR_SCALED", "0") in ("1", "2")


def _kept_values(verts, inv, n):
    """DESIGN_KEPT_VALUES, or DESIGN_ORDER_FREE: the value each joined corner keeps, chosen by the values themselves: the one the file wrote most often
    for that corner, a tie going to the smallest coordinates (x, then y, then z). A value the file wrote, never a mean (a number
    nobody wrote); and the same value whatever order the triangles come in (the value written last moved 15 of test part 8's
    99,204 triangles by up to 0.6 of its flat-merge limit between two orders of the file, 2026-12-13)."""
    rows, counts = np.unique(np.c_[inv.astype(float), verts], axis=0, return_counts=True)
    # (rows sorted by group, then x, y, z: within each group, the most frequent first, then the smallest)
    order = np.lexsort((rows[:, 3], rows[:, 2], rows[:, 1], -counts, rows[:, 0]))
    g = rows[order, 0].astype(np.int64)
    first = np.r_[True, g[1:] != g[:-1]]
    out = np.zeros((n, 3))
    out[g[first]] = rows[order][first, 1:]
    return out


def _welded(verts, key, first=False):
    """(points, triangles): the corners with equal keys joined into one, triangles left
    without area dropped. first: number the joined corners by their first appearance in verts
    (the file's order) instead of by the sort of their keys."""
    uniq, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    if first:
        pos = np.empty(len(uniq), dtype=np.int64)
        pos[np.argsort(idx, kind="stable")] = np.arange(len(uniq))
        inv = pos[inv]
    pts = np.zeros((len(uniq), 3))
    if KEPT_VALUES or ORDER_FREE:
        pts[:] = _kept_values(np.asarray(verts, float), inv, len(uniq))
    else:
        pts[inv.ravel()] = verts        # (the value written last: another triangle order keeps another value)
    tris = inv.reshape(-1, 3)
    return pts, tris[(tris[:, 0] != tris[:, 1]) & (tris[:, 1] != tris[:, 2]) & (tris[:, 2] != tris[:, 0])]


def _defects(tris):
    """How many edges are open (one triangle) or shared by three or more triangles."""
    e = np.sort(np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]]), axis=1)
    _, count = np.unique(e, axis=0, return_counts=True)
    return int((count == 1).sum() + (count > 2).sum())


def _labels(n, a, b):
    """Connected-component label for each of n items linked by pairs (a[i], b[i])."""
    parent = np.arange(n)

    def root(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i, j in zip(a, b):
        ri, rj = root(i), root(j)
        if ri != rj:
            parent[ri] = rj
    roots = np.array([root(i) for i in range(n)])
    return np.unique(roots, return_inverse=True)[1]


FACET_KEEP = os.environ.get("EFF_FACET_KEEP", "0") == "1"  # speed only (2026-12-28, standing on): each round of the merging of flat facets asks only what the last one changed, see _merge_on_plane_kept
FEW_CORNERS = 7         # corners: facets with no more are worked out many at once; numpy sums up to seven numbers one after another, eight and more in blocks


def _groups(labels):
    order = np.argsort(labels, kind="stable")
    return np.split(order, np.nonzero(np.diff(labels[order]))[0] + 1)


def _edges(tris):
    return np.sort(tris[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1)


def _edge_counts(tris, npts):
    """np.unique(_edges(tris), axis=0, return_counts=True), by one integer key per edge:
    the same rows in the same order (lowest corner, then highest), without sorting the
    rows as records (a good part of a big mesh's analysis)."""
    E = _edges(tris)
    m = np.int64(npts) + 1
    key, counts = np.unique(E[:, 0].astype(np.int64) * m + E[:, 1], return_counts=True)
    return np.stack([key // m, key % m], axis=1).astype(E.dtype), counts


def _uniq(a):
    """np.unique of a 1-d integer array (sorted, each value once), at a third of its
    cost on big arrays and half on the small ones analysis asks for by the million."""
    a = np.sort(a)
    if len(a) < 2:
        return a
    keep = np.empty(len(a), bool)
    keep[0] = True
    np.not_equal(a[1:], a[:-1], out=keep[1:])
    return a[keep]


MERGE_MAX_DEG = 1     # rounding noise never explains a bigger tilt than this
AXIS_NOISE = 10       # on a known axis, corners may sit this many rounding steps off
MIN_VOUCHED_CONE_DEG = 5    # ... but a cone found that way must taper at least this much
PAIR_BLOCK = 512      # rows: facet normals compared a block at a time (_least_pair_dot)
FLAT_SPARE = 4        # corners beyond a plane's three that make a flat facet one the mesh states (_drawn_flat; the claim's own number, mmm/cad.TIER_SPARE)
STRADDLE_STEPS = 5    # a leftover flat facet this many tolerances off a neighbouring patch's
                      # surface joins it (_absorb_straddlers)


def grid_noise(pts, tris=None):
    """How far corners may sit off the true surface because the file rounded their
    coordinates to a grid (many exports write 0.001 mm steps): half a step along each
    axis. 0 when the coordinates aren't rounded. DESIGN_GRID_ONE: the grid mmm.precision._grid
    reads from the file's own numbers (tris: only the corners triangles use, as the mesh reads it),
    each value tested within its own float32 spacing; else the fixed steps below, whose window
    2.5e-7 |p| passes most unrounded float32 values past |p| ~ 150."""
    if GRID_ONE:
        from mmm import precision as _P
        P = np.asarray(pts, float)
        if tris is not None and len(tris):
            g = _P.body_grid(P, np.asarray(tris))
        else:
            g = _P._grid(P)
        return g * math.sqrt(3) / 2 if g else 0.0
    for step in (0.01, 0.001, 0.0001):
        err = np.abs(pts - np.round(pts / step) * step)
        if (err <= 2.5e-7 * np.abs(pts) + 1e-7).mean() >= 0.75:
            return step * math.sqrt(3) / 2
    return 0.0


def _by_place(P):
    """DESIGN_ORDER_FREE: points sorted by their coordinates, so a plane fitted to them (mean, SVD) sums them in one order
    whatever the corners' numbers; else as given."""
    return P[np.lexsort((P[:, 2], P[:, 1], P[:, 0]))] if ORDER_FREE and len(P) > 1 else P


def _merge_on_plane(pts, tris, tn, tarea, labels, t1, t2, lim, anew=False):
    """DESIGN_FRONT_PRECISION: join neighbouring facets whose corners lie on one plane at the file's precision (lim), with no
    angle. A small or thin triangle's computed normal is numerical noise (test part 13's base: 76 needles, width down to 5e-6,
    their normals up to 39 degrees off a plane all 816 corners lie on within 1.2e-5; the worm's end face: triangles of
    4e-4 mm2 tilted 0.15 degrees off a plane their corners hold to 5e-7), so neither the angle between normals nor one
    triangle's plane can say whether two facets are one flat face; where their corners lie can. Each facet's plane is the
    least-squares plane of all its corners. A pair of neighbouring facets is a candidate when the corners of the one with
    fewer corners lie on the other's plane within lim; candidates join closest first, a join stands only while every corner
    of the joined facet still lies on one plane within lim (so a finely cut curve cannot creep into a plane strip by strip),
    and the rounds repeat with the joined facets' planes until nothing more joins. (anew: whatever EFF_FACET_KEEP says)"""
    if not len(t1):
        return labels
    if FACET_KEEP and not anew:
        got = _merge_on_plane_kept(pts, tris, tarea, labels, t1, t2, lim)
        if keptcheck.ON:
            keptcheck.same("flat facets merged by what changed", got, _merge_on_plane(pts, tris, tn, tarea, labels, t1, t2, lim, anew=True), f"{len(tris)} triangles")
        return got
    labels = np.asarray(labels).copy()
    while True:
        a, b = labels[t1], labels[t2]
        keep = a != b
        if not keep.any():
            return labels
        pairs = np.unique(np.sort(np.c_[a[keep], b[keep]], axis=1), axis=0)
        groups = _groups(labels)
        corners = [np.unique(tris[np.asarray(g)]) for g in groups]
        planes = []
        for c in corners:
            P = _by_place(pts[c])
            mid = P.mean(axis=0)
            planes.append((mid, np.linalg.svd(P - mid, full_matrices=False)[2][2]))
        d = np.empty(len(pairs))
        for k, (x, y) in enumerate(pairs):
            if ORDER_FREE and len(corners[x]) == len(corners[y]):
                # (neither facet has more corners to vouch for its plane, so no facet number may pick one: the rule "the
                # smaller's corners on the bigger's plane" with neither bigger is each one's corners on the other's plane, the
                # larger of the two. Stricter than today's arbitrary side: test part 8 945 first-round candidates against
                # 1,365, 52,524 facets against 52,180. The plane of both corners together (the acceptance quantity) passes a
                # fold about four times as deep between two triangles, a curve creeping into a plane: 3,713 candidates,
                # 50,631 facets; tried and dropped, 2026-12-13)
                d[k] = max(float(np.abs((pts[corners[y]] - planes[x][0]) @ planes[x][1]).max()),
                           float(np.abs((pts[corners[x]] - planes[y][0]) @ planes[y][1]).max()))
                continue
            big, small = (x, y) if len(corners[x]) >= len(corners[y]) else (y, x)
            mid, n = planes[big]
            d[k] = float(np.abs((pts[corners[small]] - mid) @ n).max())
        cand = np.nonzero(d <= lim)[0]
        if not len(cand):
            return labels
        if ORDER_FREE:
            # (equal distances: the larger joined area first, then the pair's place; pair numbers follow the triangle order)
            area = np.array([np.sort(tarea[np.asarray(g)]).sum() for g in groups]) if tarea is not None else np.zeros(len(groups))
            cen = np.array([p[0] for p in planes])
            ca, cb = cen[pairs[cand, 0]], cen[pairs[cand, 1]]
            swap = np.array([tuple(u) > tuple(v) for u, v in zip(ca, cb)], bool)[:, None]
            lo, hi = np.where(swap, cb, ca), np.where(swap, ca, cb)
            both_area = area[pairs[cand, 0]] + area[pairs[cand, 1]]
            walk = cand[np.lexsort((hi[:, 2], hi[:, 1], hi[:, 0], lo[:, 2], lo[:, 1], lo[:, 0], -both_area, d[cand]))]
        else:
            walk = cand[np.argsort(d[cand], kind="stable")]
        parent = list(range(len(groups)))
        verts = {i: set(c.tolist()) for i, c in enumerate(corners)}

        def root(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        joined = 0
        for k in walk:
            x, y = root(int(pairs[k, 0])), root(int(pairs[k, 1]))
            if x == y:
                continue
            both = verts[x] | verts[y]
            P = _by_place(pts[list(both)])
            mid = P.mean(axis=0)
            n = np.linalg.svd(P - mid, full_matrices=False)[2][2]
            if np.abs((P - mid) @ n).max() <= lim:
                parent[x] = y
                verts[y] = both
                del verts[x]
                joined += 1
        if not joined:
            return labels
        labels = np.unique([root(int(f)) for f in labels], return_inverse=True)[1]


def _planes_of(pts, corners):
    """[(middle, normal)] of the least-squares plane of each list of corners, as _merge_on_plane works them out one by one.

    Lists of the same short length are worked out together: up to FEW_CORNERS numbers are summed one after another however
    the arrays are stacked, and the decomposition and the product take each facet by itself, so no digit changes."""
    out, n = [None] * len(corners), np.array([len(c) for c in corners], dtype=int)
    for k in np.unique(n[n <= FEW_CORNERS]).tolist():
        at = np.nonzero(n == k)[0]
        P = pts[np.array([corners[i] for i in at.tolist()])]
        if ORDER_FREE and k > 1:
            P = np.take_along_axis(P, np.lexsort((P[..., 2], P[..., 1], P[..., 0]), axis=-1)[..., None], axis=1)
        mid = P.mean(axis=1)
        normal = np.linalg.svd(P - mid[:, None], full_matrices=False)[2][:, 2]
        for j, i in enumerate(at.tolist()):
            out[i] = (mid[j], normal[j])
    for i in np.nonzero(n > FEW_CORNERS)[0].tolist():
        P = _by_place(pts[corners[i]])
        mid = P.mean(axis=0)
        out[i] = (mid, np.linalg.svd(P - mid, full_matrices=False)[2][2])
    return out


def _off_planes(pts, corners, planes, these, those):
    """For each k: how far the corners of facet these[k] stand off the plane of facet those[k], at most (see _planes_of)."""
    d, n = np.empty(len(these)), np.array([len(corners[i]) for i in these.tolist()], dtype=int)
    for k in np.unique(n[n <= FEW_CORNERS]).tolist():
        at = np.nonzero(n == k)[0]
        P = pts[np.array([corners[i] for i in these[at].tolist()])]
        mid = np.array([planes[i][0] for i in those[at].tolist()])
        normal = np.array([planes[i][1] for i in those[at].tolist()])
        d[at] = np.abs(np.matmul(P - mid[:, None], normal[..., None])[..., 0]).max(axis=1)
    for j in np.nonzero(n > FEW_CORNERS)[0].tolist():
        mid, normal = planes[those[j]]
        d[j] = np.abs((pts[corners[these[j]]] - mid) @ normal).max()
    return d


def _merge_on_plane_kept(pts, tris, tarea, labels, t1, t2, lim):
    """(EFF_FACET_KEEP) _merge_on_plane, each round asking only what the round before changed; the same labels.

    A facet nothing was joined to is the facet it was: its corners, its plane and its area stand, and so does how far it and
    an unchanged neighbour lie off each other. Two such neighbours that were candidates were tried in the round before as
    they are now, and failed, so they are tried again only once one of them has grown in this round. The candidates and
    their order are the ones _merge_on_plane has. 2026-12-28, test part 24 (99,204 triangles, six rounds): 91,503
    pairs in the fourth round, of which 205 had changed; 8.1 > 1.1 s."""
    labels = np.asarray(labels).copy()
    corners = None
    while True:
        a, b = labels[t1], labels[t2]
        keep = a != b
        if not keep.any():
            return labels
        pairs = np.unique(np.sort(np.c_[a[keep], b[keep]], axis=1), axis=0)
        groups = _groups(labels)
        m, d = len(groups), np.full(len(pairs), np.nan)
        sized = (lambda g: np.sort(tarea[np.asarray(g)]).sum()) if tarea is not None else (lambda g: 0.0)
        if corners is None:
            corners = [np.unique(tris[np.asarray(g)]) for g in groups]
            planes = _planes_of(pts, corners)
            area = np.array([sized(g) for g in groups])
            same = np.zeros(m, dtype=bool)          # (which facets stand as they stood in the round before)
        else:
            same = ~grew[was]                       # (facet i was facet was[i] there)
            new = np.nonzero(~same)[0].tolist()
            corners, planes, area = [corners[i] for i in was.tolist()], [planes[i] for i in was.tolist()], area[was]
            for i in new:
                corners[i], area[i] = np.unique(tris[np.asarray(groups[i])]), sized(groups[i])
            for i, plane in zip(new, _planes_of(pts, [corners[i] for i in new])):
                planes[i] = plane
            both = same[pairs[:, 0]] & same[pairs[:, 1]]
            d[both] = d_was[np.searchsorted(key, was[pairs[both, 0]] * m_was + was[pairs[both, 1]])]
        # (a pair's place in d: the pairs are unique and in order, and unchanged facets keep their order)
        key, m_was = pairs[:, 0].astype(np.int64) * m + pairs[:, 1], m
        todo = np.nonzero(np.isnan(d))[0]
        x, y = pairs[todo, 0], pairs[todo, 1]
        nx, ny = (np.array([len(corners[i]) for i in v.tolist()], dtype=int) for v in (x, y))
        d[todo] = _off_planes(pts, corners, planes, np.where(nx >= ny, y, x), np.where(nx >= ny, x, y))
        if ORDER_FREE:                              # (neither facet of a pair has more corners: the larger of the two distances)
            even = nx == ny
            d[todo[even]] = np.maximum(d[todo[even]], _off_planes(pts, corners, planes, x[even], y[even]))
        d_was = d
        cand = np.nonzero(d <= lim)[0]
        if not len(cand):
            return labels
        if ORDER_FREE:
            cen = np.array([p[0] for p in planes])
            ca, cb = cen[pairs[cand, 0]], cen[pairs[cand, 1]]
            other = ca != cb                        # (the first coordinate that differs decides, as when tuples are compared)
            at, r = other.argmax(axis=1), np.arange(len(ca))
            swap = (other.any(axis=1) & (ca[r, at] > cb[r, at]))[:, None]
            lo, hi = np.where(swap, cb, ca), np.where(swap, ca, cb)
            both_area = area[pairs[cand, 0]] + area[pairs[cand, 1]]
            walk = cand[np.lexsort((hi[:, 2], hi[:, 1], hi[:, 0], lo[:, 2], lo[:, 1], lo[:, 0], -both_area, d[cand]))]
        else:
            walk = cand[np.argsort(d[cand], kind="stable")]
        failed = same[pairs[:, 0]] & same[pairs[:, 1]]
        parent, verts, grew = list(range(m)), {}, np.zeros(m, dtype=bool)

        def root(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for k in walk.tolist():
            p, q = int(pairs[k, 0]), int(pairs[k, 1])
            x, y = root(p), root(q)
            if x == y or (failed[k] and x == p and y == q and not grew[x] and not grew[y]):
                continue
            both = (verts.get(x) or set(corners[x].tolist())) | (verts.get(y) or set(corners[y].tolist()))
            P = _by_place(pts[list(both)])
            mid = P.mean(axis=0)
            n = np.linalg.svd(P - mid, full_matrices=False)[2][2]
            if np.abs((P - mid) @ n).max() <= lim:
                parent[x] = y
                verts[y] = both
                verts.pop(x, None)
                grew[y] = True
        if not grew.any():
            return labels
        was, labels = np.unique(np.array([root(i) for i in range(m)])[labels], return_inverse=True)


def _merge_flat(pts, tris, tn, tarea, labels, t1, t2, noise, tol):
    """Join neighbouring facets that differ only by rounding noise. Rounded corners tilt
    a long thin triangle by up to noise / its width, which splits one flat face into many
    facets. Two triangles are joined when their tilt is within what the noise explains,
    and only while all the corners of the joined facet still lie on one plane (so a
    finely cut curve can't creep into a plane one strip at a time)."""
    if noise <= 0 or not len(t1):
        return labels
    corners = pts[tris]
    longest = np.linalg.norm(corners - corners[:, [1, 2, 0]], axis=2).max(axis=1)
    width = 2 * tarea / np.maximum(longest, 1e-12)
    dot = np.clip(np.einsum("ij,ij->i", tn[t1], tn[t2]), -1, 1)
    allowed = np.minimum(noise / np.maximum(width[t1], 1e-12) + noise / np.maximum(width[t2], 1e-12),
                         math.radians(MERGE_MAX_DEG))    # (specks narrower than the noise: no)
    ok = (np.arccos(dot) <= allowed) & (labels[t1] != labels[t2])
    if not ok.any():
        return labels
    verts = {}
    for t, f in enumerate(labels):
        verts.setdefault(int(f), set()).update(tris[t].tolist())
    parent = list(range(labels.max() + 1))

    def root(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i in np.nonzero(ok)[0][np.argsort(-dot[ok])]:
        x, y = root(int(labels[t1[i]])), root(int(labels[t2[i]]))
        if x == y:
            continue
        both = verts[x] | verts[y]
        P = pts[list(both)]
        mid = P.mean(axis=0)
        n = np.linalg.svd(P - mid, full_matrices=False)[2][2]
        if np.abs((P - mid) @ n).max() <= tol + noise:
            parent[x] = y
            verts[y] = both
            del verts[x]
    return np.unique([root(int(f)) for f in labels], return_inverse=True)[1]


# what a conversion keeps on a Mesh for itself, left out when it is pickled
# (Mesh.__getstate__): the build's caches, and the file the mesh was shared with the
# workers in, which is this run's own (a saved stage taken up again sent the workers
# looking for a file long gone, and the pool was taken for broken)
BUILD_ONLY = ("face_cache", "face_cache_features", "corner_pool", "blend_cache", "fills", "fill_jobs",
              "bare_ahead", "file_dropped", "shared_as")


class _Packed:
    """A list of small arrays, of lists of numbers, or a dict of number pairs to such
    lists, held as a few flat arrays for pickling (see Mesh.__getstate__); unpack() gives
    back the same values, of the same types, in the same order."""

    def __init__(self, kind, *parts):
        self.kind, self.parts = kind, parts

    @staticmethod
    def _offsets(lengths):
        return np.cumsum(np.asarray(lengths, np.int64))

    @classmethod
    def arrays(cls, items):
        if not items:
            return items
        return cls("arrays", np.concatenate(items), cls._offsets([len(a) for a in items])[:-1])

    @classmethod
    def lists(cls, items, dtype):
        flat = np.fromiter((x for l in items for x in l), dtype, sum(len(l) for l in items))
        return cls("lists", flat, cls._offsets([len(l) for l in items]))

    @classmethod
    def table(cls, d):
        keys = np.array(list(d.keys())) if d else np.zeros((0, 2), np.int64)
        values = list(d.values())
        lengths = [len(v) for v in values]
        flat = [x for v in values for x in v]
        return cls("table", keys, cls._offsets(lengths), np.array(flat) if flat else np.zeros(0, np.int64))

    def unpack(self):
        if self.kind == "arrays":
            flat, cuts = self.parts
            return np.split(flat, cuts)
        if self.kind == "lists":
            flat, ends = self.parts
            starts = np.r_[0, ends[:-1]]
            return [list(flat[a:b]) for a, b in zip(starts.tolist(), ends.tolist())]
        keys, ends, flat = self.parts
        starts = np.r_[0, ends[:-1]]
        # (keys as pairs of numpy numbers and values as numpy numbers or rows, as built)
        return {(a, b): list(flat[lo:hi]) for (a, b), lo, hi in zip(keys, starts.tolist(), ends.tolist())}


class Mesh:
    """Triangles grouped into flat facets, with which facets meet at a gentle bend."""

    def __init__(self, pts, tris, facet_of=None, step="ask"):
        """step: (DESIGN_GRID_STEP) the step reading, where it is known already (Mesh.parted). facet_of: the facet of each triangle, if known already (Mesh.parted); tris are then this mesh's own, with no
        triangle of zero area."""
        from mmm import precision as _P
        from . import route as _R
        self.writer = _P.file_writer()      # (the file's writer reading, made in the parent; pickled to the workers)
        if _P.GRID_STEP:
            self.step = step if step != "ask" else _P.step_of(np.asarray(pts, float), np.asarray(tris))   # (likewise)
        self.tray = _R._NOW[0].state() if _R._NOW[0] is not None else None   # (the body's tray, plain data: report-only)
        a, b, c = (pts[tris[:, k]] for k in range(3))
        cross = np.cross(b - a, c - a)
        size = np.linalg.norm(cross, axis=1)
        keep = size > 1e-12
        self.pts, self.tris = pts, tris[keep]
        self.tn = cross[keep] / size[keep, None]
        self.tarea = size[keep] / 2

        edges = _edges(self.tris)
        owner = np.repeat(np.arange(len(self.tris)), 3)
        order = np.lexsort((edges[:, 1], edges[:, 0]))
        edges, owner = edges[order], owner[order]
        shared = np.nonzero(np.all(edges[1:] == edges[:-1], axis=1))[0]
        t1, t2 = owner[shared], owner[shared + 1]
        dot = np.einsum("ij,ij->i", self.tn[t1], self.tn[t2])
        flat = dot > math.cos(math.radians(COPLANAR_DEG))

        if FRONT_PRECISION or FRONT_TOL:
            # (the decimal grid the file rounds to, read from its own digits at any scale: precision._grid; half a step
            # along each axis combined, as grid_noise reads it, and the flat merge's tolerance K times the number
            # format's spacing, beside that noise)
            from mmm import precision as _P
            self.grid = _P.body_grid(np.asarray(pts, float), np.asarray(tris))
            top = float(np.abs(pts).max())
            # (with DESIGN_FRONT_TOL only: the noise every detection allows for; without it, grid_noise's as today)
            self.noise = (self.grid * math.sqrt(3) / 2 if self.grid else 0.0) if FRONT_TOL or GRID_ONE else grid_noise(pts)
            # (for the flat merge only: a corner written in 32 bits is off its true place by up to half the spacing along
            # each axis, which tilts a thin triangle as a grid does; mesh.noise elsewhere keeps its meaning)
            merge_noise = max(self.grid or 0.0, float(np.spacing(np.float32(top)))) * math.sqrt(3) / 2
            merge_tol = _P.FORMAT_STEPS * float(np.spacing(np.float32(top)))
            if not FRONT_PRECISION:     # (DESIGN_FRONT_TOL alone: the flat merge as today)
                merge_tol = TOL + FLOAT_TOL * float(np.abs(pts).max())
                merge_noise = self.noise
        else:
            self.noise = grid_noise(pts, tris)
            merge_tol = TOL + FLOAT_TOL * float(np.abs(pts).max())
            merge_noise = self.noise
        if facet_of is None:
            facet_of = _labels(len(self.tris), t1[flat], t2[flat])
            if FRONT_PRECISION:
                facet_of = _merge_on_plane(self.pts, self.tris, self.tn, self.tarea, facet_of,
                                           t1[~flat], t2[~flat], merge_tol + merge_noise)
            else:
                facet_of = _merge_flat(self.pts, self.tris, self.tn, self.tarea, facet_of,
                                       t1[~flat], t2[~flat], merge_noise, merge_tol)
        self.facet_of = facet_of
        nf = self.facet_of.max() + 1
        self.ftris = _groups(self.facet_of)
        self.farea = np.bincount(self.facet_of, self.tarea, nf)
        fn = np.zeros((nf, 3))
        np.add.at(fn, self.facet_of, self.tn * self.tarea[:, None])
        self.fn = fn / np.linalg.norm(fn, axis=1)[:, None]
        fc = np.zeros((nf, 3))
        np.add.at(fc, self.facet_of, self.pts[self.tris].mean(axis=1) * self.tarea[:, None])
        self.fcent = fc / self.farea[:, None]
        self.fverts = [_uniq(self.tris[t].ravel()) for t in self.ftris]

        f1, f2 = self.facet_of[t1[~flat]], self.facet_of[t2[~flat]]
        ends = edges[shared[~flat]]
        pairs = np.sort(np.c_[f1, f2], axis=1)
        bend = np.einsum("ij,ij->i", self.fn[pairs[:, 0]], self.fn[pairs[:, 1]])
        smooth = (pairs[:, 0] != pairs[:, 1]) & (bend > math.cos(math.radians(SMOOTH_DEG)))
        self.edge_facets = {}   # (vertex, vertex), sorted -> facets using that edge
        for (a, b), f in zip(edges, self.facet_of[owner]):
            self.edge_facets.setdefault((a, b), []).append(f)
        self.nbrs = [set() for _ in range(nf)]
        self.shared = {}   # (facet, facet) -> list of shared edges (vertex id pairs)
        for (x, y), e in zip(pairs[smooth], ends[smooth]):
            self.nbrs[x].add(y)
            self.nbrs[y].add(x)
            self.shared.setdefault((x, y), []).append(e)

    def __getstate__(self):
        # (the neighbour sets as lists in the order they have: a set pickle rebuilds can
        # come out in another order, and the order decides what is tried, so a worker or
        # a saved stage taken up again went its own way)
        state = dict(self.__dict__)
        state["nbrs"] = _Packed.lists([list(s) for s in self.nbrs], self.facet_of.dtype)
        # (nor what the build keeps on the mesh: OpenCascade faces and corners, which
        # don't pickle, and work under way. Shared with the workers mid-build, the mesh
        # failed to pickle, the pool was taken for broken, and the rest of the part was
        # built here, every fill and cut in turn and without time limits)
        for key in BUILD_ONLY:
            state.pop(key, None)
        # The per-facet lists and the edge tables go as a few flat arrays, the tables to
        # be rebuilt only where they are asked for. Pickled as they are, as millions of
        # small objects (a numpy scalar or array is a few hundred bytes read back), a
        # 920k-triangle mesh came back 3.2 GB in each worker, where it had taken 1.4 GB
        # here, and 16 workers ran the machine out of memory; most workers never look at
        # the edge tables at all. Read back, everything is as it was: the same values,
        # types and order (the lists' arrays are views of one array, as ftris's are here).
        for key in ("fverts", "ftris"):
            state[key] = _Packed.arrays(state[key])
        lazy = dict(state.pop("_lazy", {}))
        for key in ("edge_facets", "shared"):
            if key in state:
                lazy[key] = _Packed.table(state.pop(key))
        state["_lazy"] = lazy
        return state

    def __setstate__(self, state):
        self.__dict__.update(state)
        for key in ("fverts", "ftris", "nbrs"):
            if isinstance(self.__dict__.get(key), _Packed):
                self.__dict__[key] = self.__dict__[key].unpack()

    def __getattr__(self, name):
        # (an edge table read back from a pickle, rebuilt the first time it is asked for)
        lazy = self.__dict__.get("_lazy")
        if lazy and name in lazy:
            value = self.__dict__[name] = lazy.pop(name).unpack()
            return value
        raise AttributeError(name)

    def parted(self, apart):
        """(mesh, old): this mesh with some of its facets parted, and for each facet of the new mesh the facet it came from.
        apart: {facet: a label for each of its triangles, in the order of ftris}; a facet is cut between triangles sharing
        an edge whose labels differ. Each facet keeps its number for the part holding its first triangle, and the other parts
        are numbered after every facet, so no other facet's number changes."""
        facet_of = self.facet_of.copy()
        old = list(range(len(self.fn)))
        for f in sorted(apart):
            tris = np.asarray(self.ftris[f])
            lab = np.asarray(apart[f])
            e = _edges(self.tris[tris])
            own = np.repeat(np.arange(len(tris)), 3)
            order = np.lexsort((e[:, 1], e[:, 0]))
            e, own = e[order], own[order]
            sh = np.nonzero(np.all(e[1:] == e[:-1], axis=1))[0]
            i, j = own[sh], own[sh + 1]
            same = lab[i] == lab[j]
            comp = _labels(len(tris), i[same], j[same])
            for c in np.unique(comp):
                if c != comp[0]:
                    facet_of[tris[comp == c]] = len(old)
                    old.append(f)
        return Mesh(self.pts, self.tris, facet_of, getattr(self, "step", "ask")), np.array(old)

    def smooth_regions(self):
        nf = len(self.fn)
        a = [x for x in range(nf) for y in self.nbrs[x] if x < y]
        b = [y for x in range(nf) for y in self.nbrs[x] if x < y]
        return [g for g in _groups(_labels(nf, a, b)) if len(g) >= 3]

    def shared_direction(self, f, g):
        """Direction of the (longest) edge shared by two facets."""
        e = self.shared.get((min(f, g), max(f, g)))
        if not e:
            return None
        vec = [self.pts[j] - self.pts[i] for i, j in e]
        v = max(vec, key=np.linalg.norm)
        return v / np.linalg.norm(v)


# ---------------------------------------------------------------- surfaces

def _frame(d):
    """Unit axis d and two unit directions square to it (d, e1, e2 right-handed).
    Written out by hand: numpy's cross and norm cost more than the arithmetic on three
    numbers, and this runs millions of times."""
    x, y, z = float(d[0]), float(d[1]), float(d[2])
    n = math.sqrt(x * x + y * y + z * z)
    x, y, z = x / n, y / n, z / n
    a, b, c = (0.0, z, -y) if abs(x) < 0.9 else (-z, 0.0, x)    # d x (1,0,0), d x (0,1,0)
    m = math.sqrt(a * a + b * b + c * c)
    a, b, c = a / m, b / m, c / m
    return (np.array([x, y, z]), np.array([a, b, c]),
            np.array([y * c - z * b, z * a - x * c, x * b - y * a]))


class Revolved:
    """Surface of revolution: cylinder, cone, sphere or torus.

    Around the axis (point a, direction d), a point has radius rho and height z.
    The profile is a line rho = c0 + k*z (cylinder when k == 0, else cone) or a
    circle of radius r centred at (rc, zc) (sphere when rc == 0, else torus).
    """

    def __init__(self, a, d, line=None, circle=None):
        self.d, self.e1, self.e2 = _frame(d)
        a = np.asarray(a, float)
        self.a = a - (a @ self.d) * self.d
        self.line, self.circle = line, circle
        if line:
            self.scale = max(abs(line[0]), 1.0)
        else:
            self.scale = circle[2]

    @property
    def kind(self):
        if self.line:
            return "cylinder" if self.line[1] == 0 else "cone"
        return "sphere" if self.circle[0] == 0 else "torus"

    def local(self, p):
        v = np.atleast_2d(p) - self.a
        z = v @ self.d
        w = v - np.outer(z, self.d)
        return np.linalg.norm(w, axis=1), z, w

    def angle(self, w):
        return np.arctan2(w @ self.e2, w @ self.e1)

    def signed(self, p):
        """Distance to the surface; positive = away from the axis (line) / tube centre (circle)."""
        rho, z, _ = self.local(p)
        if self.line:
            c0, k = self.line
            return (rho - c0 - k * z) / math.hypot(1, k)
        rc, zc, r = self.circle
        return np.hypot(rho - rc, z - zc) - r

    def normal(self, p):
        return self._normal(*self.local(p))

    def signed_normal(self, p):
        """signed(p) and normal(p) at once, the points placed round the axis only once
        (the same numbers: Region._test asks for both, millions of times)."""
        rho, z, w = self.local(p)
        if self.line:
            c0, k = self.line
            signed = (rho - c0 - k * z) / math.hypot(1, k)
        else:
            rc, zc, r = self.circle
            signed = np.hypot(rho - rc, z - zc) - r
        return signed, self._normal(rho, z, w)

    def _normal(self, rho, z, w):
        radial = w / np.maximum(rho, 1e-12)[:, None]
        radial[rho < 1e-9] = 0
        if self.line:
            c0, k = self.line
            nr = np.full(len(rho), 1 / math.hypot(1, k))
            nz = np.full(len(rho), -k / math.hypot(1, k))
        else:
            rc, zc, r = self.circle
            nr, nz = rho - rc, z - zc
            size = np.maximum(np.hypot(nr, nz), 1e-12)
            nr, nz = nr / size, nz / size
        return radial * nr[:, None] + np.outer(nz, self.d)

    def point(self, rho, z, u):
        return self.a + z * self.d + rho * (math.cos(u) * self.e1 + math.sin(u) * self.e2)


class Sphere:
    def __init__(self, c, r):
        self.c, self.r, self.scale = np.asarray(c, float), float(r), float(r)

    kind = "sphere"

    def signed(self, p):
        return np.linalg.norm(np.atleast_2d(p) - self.c, axis=1) - self.r

    def normal(self, p):
        v = np.atleast_2d(p) - self.c
        return v / np.maximum(np.linalg.norm(v, axis=1), 1e-12)[:, None]

    def signed_normal(self, p):
        """signed(p) and normal(p) at once (as Revolved.signed_normal)."""
        v = np.atleast_2d(p) - self.c
        d = np.linalg.norm(v, axis=1)
        return d - self.r, v / np.maximum(d, 1e-12)[:, None]


_mesh_tol = TOL


def _front_tol(mesh):
    """DESIGN_FRONT_PRECISION: the front end's "this corner lies on this surface" tolerance, from the mesh itself. The
    stated precision (precision.of_mesh on this mesh's flat facets: K times the larger of their lower quartile and the file's
    floor, its number format or decimal grid). Where no flat facet can be measured, the mesh's own scatter about its smooth
    surface (fidelity.mesh_noise, M2) if larger, since nothing finer is stated there. Kept as mesh.precision."""
    from mmm import precision as _P
    p = _P.of_mesh(mesh.pts, mesh.tris, list(mesh.ftris), name="our mesh")
    mesh.precision = p
    tol = p.limit_e_or_scatter()
    if p.source != "flat groups":
        from mmm import fidelity
        tol = max(tol, float(fidelity.mesh_noise(np.asarray(mesh.pts, float), np.asarray(mesh.tris))))
    return tol


def _tol(model=None):
    return _mesh_tol


# ---------------------------------------------------------------- fitting

def _circle2d(x, y):
    if len(np.unique(np.round(np.c_[x, y], 5), axis=0)) < 3:
        return None
    sol = np.linalg.lstsq(np.c_[x, y, np.ones_like(x)], x * x + y * y, rcond=None)[0]
    cx, cy = sol[0] / 2, sol[1] / 2
    r2 = sol[2] + cx * cx + cy * cy
    return (cx, cy, math.sqrt(r2)) if r2 > 0 else None


def _fits(model, P):
    return model is not None and np.abs(model.signed(P)).max() <= _tol(model)


def _cylinder(d, P):
    d, e1, e2 = _frame(d)
    c = _circle2d(P @ e1, P @ e2)
    if c is None or c[2] > 1e4:
        return None
    return Revolved(c[0] * e1 + c[1] * e2, d, line=(c[2], 0))


def _cone(N, P):
    """Cone through facets whose normals N all make the same angle with the axis."""
    if len(np.unique(np.round(N, 4), axis=0)) < 3:
        return None
    Nc = N - N.mean(axis=0)
    d = np.linalg.eigh(product(Nc.T, Nc))[1][:, 0]
    return _line_on_direction(d, P)


def _line_on_direction(d, P):
    d, e1, e2 = _frame(d)
    x, y, z = P @ e1, P @ e2, P @ d
    sol = np.linalg.lstsq(np.c_[2 * x, 2 * y, np.ones_like(x), z, z * z], x * x + y * y, rcond=None)[0]
    cx, cy = sol[0], sol[1]
    rho = np.hypot(x - cx, y - cy)
    if np.ptp(z) < 1e-6:
        return None
    k, c0 = np.polyfit(z, rho, 1)
    if abs(k) > math.tan(math.radians(80)):
        return None                     # nearly flat: leave it as a plane
    if _straight(k, z):
        k, c0 = 0, rho.mean()
    return Revolved(cx * e1 + cy * e2, d, line=(c0, k))


def _straight(k, z):
    """Is a line profile's slope k (over heights z) no slope at all? (A rounded-off mesh
    tilts a cylinder's fit by a hair; straightened, it still fits within tolerance.)"""
    return abs(k) < 1e-4 or abs(k) * np.ptp(z) / 2 <= _tol()


def _rings_refit(model, P):
    """Refit a cylinder/cone from its circular vertex rings: much more precise than normals."""
    rho, z, _ = model.local(P)
    levels = np.round(z / 0.01)
    centers, radii, heights, normals = [], [], [], []
    for lv in np.unique(levels):
        ring = P[levels == lv]
        if len(ring) < 3:
            continue
        mid = ring.mean(axis=0)
        n = _right_vectors(ring - mid)[2]
        _, e1, e2 = _frame(n)
        c = _circle2d((ring - mid) @ e1, (ring - mid) @ e2)
        if c is None:
            continue
        centers.append(mid + c[0] * e1 + c[1] * e2)
        radii.append(c[2])
        heights.append(lv)
        normals.append(n if n @ model.d > 0 else -n)
    if len(centers) < 2:
        return None
    centers = np.array(centers)
    lo, hi = np.argmin(heights), np.argmax(heights)
    d = centers[hi] - centers[lo]
    if np.linalg.norm(d) < 1e-6:
        return None
    d /= np.linalg.norm(d)
    if model.line[1] == 0:
        return _cylinder(d, P)
    return _line_on_direction(d, P)


def _sphere(P):
    if len(P) < 4 or np.linalg.svd(P - P.mean(axis=0), compute_uv=False)[2] < 1e-6:
        return None
    sol = np.linalg.lstsq(np.c_[2 * P, np.ones(len(P))], (P * P).sum(axis=1), rcond=None)[0]
    r2 = sol[3] + sol[:3] @ sol[:3]
    return Sphere(sol[:3], math.sqrt(r2)) if 0 < r2 < 1e8 else None


def _on_axis(axis, P):
    """Cone/cylinder (line profile) or torus/sphere (circle profile) around a known axis."""
    base = Revolved(axis[0], axis[1], line=(1.0, 0))
    rho, z, _ = base.local(P)
    # (two distinct profile points are enough for a line: a CAD export's chamfer or
    # countersink is one ring of triangles between two circles, whose corners on the
    # true axis all fall on just two points; asking three of them missed every such
    # cone on a known axis, and the Pi 5 case's port corners went to tilted cylinders)
    profile = len(np.unique(np.round(np.c_[rho, z], 5), axis=0))
    if profile < 2:
        return None
    if np.ptp(z) > 1e-6:
        k, c0 = np.polyfit(z, rho, 1)
        if _straight(k, z):
            k, c0 = 0, rho.mean()
        line = Revolved(axis[0], axis[1], line=(c0, k))
        if abs(k) < math.tan(math.radians(80)) and _fits(line, P):
            return line
    if profile < 3:                                 # (a circle needs three)
        return None
    c = _circle2d(rho, z)
    if c is None or c[2] > 1e4:
        return None
    rc = 0.0 if abs(c[0]) < (_tol() if FRONT_TOL else TOL) else c[0]
    return Revolved(axis[0], axis[1], circle=(rc, c[1], c[2]))


# ---------------------------------------------------------------- growing patches

class Region:
    """A set of smoothly connected facets, with fast "which facets lie on this surface" tests."""

    def __init__(self, mesh, facets):
        self.mesh = mesh
        self.facets = np.asarray(facets)
        pos = {f: i for i, f in enumerate(self.facets)}
        lists = [mesh.fverts[f] for f in self.facets]
        lens = np.array([len(l) for l in lists])
        self.vids, self.vinv = np.unique(np.concatenate(lists), return_inverse=True)
        self.lens = lens
        self.starts = np.r_[0, np.cumsum(lens)[:-1]]
        self.fv = np.split(self.vinv, np.cumsum(lens)[:-1])
        self.P = mesh.pts[self.vids]
        self.n = mesh.fn[self.facets]
        self.c = mesh.fcent[self.facets]
        self.nbrs = [[pos[g] for g in mesh.nbrs[f] if g in pos] for f in self.facets]
        self.size = np.array([np.ptp(self.P[v], axis=0).max() for v in self.fv])
        # Needle-thin facets have unreliable plane normals even when their corners are exact.
        self.sliver = mesh.farea[self.facets] < 0.05 * self.size ** 2
        self.free = np.ones(len(self.facets), bool)
        self.explored = np.zeros(len(self.facets), bool)
        self.reads = self.marks = None  # (while trying pairs ahead in a worker: see _seed_slice)

    def points(self, idx):
        return self.P[_uniq(np.concatenate([self.fv[i] for i in idx]))]

    def _corners(self, idx):
        """The corners of facets idx (positions in self.P), facet after facet, where each
        facet's corners begin among them, and how many each has. Gathered in one go: a
        list of each facet's corner array, joined, cost more than the tests on them."""
        lens = self.lens[idx]
        ends = np.cumsum(lens)
        heads = ends - lens
        return self.vinv[np.repeat(self.starts[idx] - heads, lens) + np.arange(ends[-1])], heads, lens

    def _test(self, model, idx):
        """For facets idx: does each lie on the surface, which way does it face, surface normals."""
        idx = np.asarray(idx, dtype=np.intp)
        verts, heads, lens = self._corners(idx)
        # (distance and normal together where both are wanted: a few microseconds a
        # call, but grow asks millions of times)
        both = getattr(model, "signed_normal", None)
        if both is not None:
            centre_d, surface_n = both(self.c[idx])
        else:
            centre_d, surface_n = model.signed(self.c[idx]), model.normal(self.c[idx])
        if _loose and both is not None:
            corner_d, corner_n = both(self.P[verts])
        else:
            corner_d = model.signed(self.P[verts])
        worst = np.maximum.reduceat(np.abs(corner_d), heads)
        facing = np.einsum("ij,ij->i", self.n[idx], surface_n)
        if _loose:
            # the surface normal's own spread over the facet is allowed on top: the
            # widest angle between the surface normals at its corners, worked out for
            # all the facets at once (facets of each corner count together; one facet
            # at a time it was most of the loose pass on a 900k-triangle mesh)
            if both is None:
                corner_n = model.normal(self.P[verts])
            if (lens == lens[0]).all():
                S = corner_n.reshape(len(idx), int(lens[0]), 3)
                least = (S @ S.transpose(0, 2, 1)).min(axis=(1, 2))
            else:
                least = np.empty(len(idx))
                for count in np.unique(lens).tolist():
                    at = np.flatnonzero(lens == count)
                    S = corner_n[(heads[at, None] + np.arange(count)).ravel()].reshape(len(at), count, 3)
                    least[at] = (S @ S.transpose(0, 2, 1)).min(axis=(1, 2))
            spread = np.array([math.acos(max(-1.0, min(1.0, x))) for x in least.tolist()])
            aligned = np.abs(facing) >= np.cos(np.minimum(np.radians(LOOSE_NORMAL_DEG) + spread,
                                                          np.radians(60)))
            gap = LOOSE_MAX_GAP
        else:
            aligned = (np.abs(facing) >= math.cos(math.radians(NORMAL_DEG))) | self.sliver[idx]
            gap = MAX_SAG
        on = (worst <= _tol(model)) & (np.abs(centre_d) <= gap) & aligned
        if self.reads is not None:
            # (see _seed_slice: only the facets whose answer turned on whether they were
            # free. One off the surface is refused either way; counted, every facet
            # round a patch's edge, often a neighbouring patch's, made the replay redo
            # the try here once that neighbour was found: a 900k-triangle mesh redid
            # most of its loose pass in this process, the workers idle)
            self.reads.append(idx[on])
        ok = on & self.free[idx]
        return ok, facing > 0, surface_n

    def grow(self, model, seeds):
        """Facets connected to the seeds that lie on the model surface, and whether it's convex.

        A facet only joins if it bends away from its neighbour the way the surface
        does. (A flat wall beside a rounded edge can have its corners on some huge
        circle, but it meets the rounded edge without the bend that circle predicts.)
        """
        seeds = list(seeds)
        ok, out, sn = self._test(model, seeds)
        if not ok.all() or (out != out[0]).any():
            return None, None
        convex = bool(out[0])
        slack = math.radians(BEND_SLACK_DEG)
        small = 0.1 * model.scale
        normal = dict(zip(seeds, sn))

        def bends_right(i, j, nj):
            if (self.size[i] < small and self.size[j] < small) or self.sliver[i] or self.sliver[j]:
                return True             # tiny or needle-thin facets: the corner check is what counts
            actual = math.acos(min(1.0, self.n[i] @ self.n[j]))
            predicted = math.acos(min(1.0, normal[i] @ nj))
            return abs(actual - predicted) <= slack

        for a in seeds[1:]:
            if not bends_right(seeds[0], a, normal[a]):
                return None, None
        # A facet that fails only the bend test is looked at again each time another
        # of its neighbours joins, since the verdict depends on which neighbour it's
        # compared with.
        tested, frontier = {}, seeds
        while frontier:
            cand = sorted({j for i in frontier for j in self.nbrs[i]
                           if j not in normal and tested.get(j, (True,))[0]})
            new = [j for j in cand if j not in tested]
            if new:
                tested.update(zip(new, zip(*self._test(model, new))))
            frontier = []
            for j in cand:
                good, o, nj = tested[j]
                if good and o == convex and any(i in normal and bends_right(i, j, nj)
                                                 for i in self.nbrs[j]):
                    normal[j] = nj
                    frontier.append(j)
        return np.array(sorted(normal)), convex


def _refit(model, P, axis_fixed):
    if isinstance(model, Sphere):
        return _sphere(P)
    if axis_fixed:
        return _on_axis((model.a, model.d), P)
    if model.line:
        return _rings_refit(model, P)
    return None


def _grow_refit(region, model, seeds, axis_fixed):
    idx, convex = region.grow(model, seeds)
    if idx is None:
        return None
    for _ in range(8):  # each refit uses more of the surface, so it can reach a little further
        better = _refit(model, region.points(idx), axis_fixed)
        if better is None or (not axis_fixed and better.kind != model.kind):
            break
        idx2, convex2 = region.grow(better, seeds)
        if idx2 is None or len(idx2) < len(idx):
            break
        grew = len(idx2) > len(idx)
        model, idx, convex = better, idx2, convex2
        if not grew:
            break
    return model, idx, convex


def _profile_param(model, P):
    """Position of points along the profile: height for a line, angle round the tube for a circle."""
    rho, z, _ = model.local(P)
    if model.line:
        return z, 1.0
    rc, zc, r = model.circle
    return np.arctan2(z - zc, rho - rc), r


def _trim(region, model, idx):
    """Drop facets that leaked past a patch's true end circles.

    Where two surfaces meet tangentially, the first row of tiny facets on the
    neighbour can sit within tolerance of this surface too. A real end circle
    carries many mesh corners; a leaked sliver adds only a few stray ones, so the
    ends are taken as the outermost well-populated levels.
    """
    tol = _tol(model)
    for _ in range(3):
        verts = [region.fv[i] for i in idx]
        used = np.unique(np.concatenate(verts))
        # (only the patch's own corners placed: the whole region's took most of the
        # loose pass's time on a 900k-triangle mesh, a region being most of the part)
        t = np.empty(len(region.P))
        t[used], scale = _profile_param(model, region.P[used])
        levels, counts = np.unique(np.round(t[used] * scale / tol), return_counts=True)
        busy = levels[counts >= max(4, 0.2 * counts.max())] * tol / scale
        if len(busy) == 0:
            break
        lo, hi = busy.min() - 2 * tol / scale, busy.max() + 2 * tol / scale
        keep = np.array([((t[v] >= lo) & (t[v] <= hi)).all() for v in verts])
        if keep.all():
            break
        idx = idx[keep]
        if len(idx) < 3:
            break
    return idx


def _candidate(mesh, region, model, seeds, axis_fixed=False):
    """Grow a hypothesis into a patch; return (Feature, facet positions, area) or None.

    Facets of a patch that grew but was rejected go into region.explored, so the
    same surface isn't regrown (and rejected again) from each of its facets.
    """
    if model is None:
        return None
    grown = _grow_refit(region, model, seeds, axis_fixed)
    if grown is None:
        return None
    model, idx, convex = grown
    options = []
    if isinstance(model, Revolved) and not (model.circle and model.circle[0] == 0):
        cut = _trim(region, model, idx)
        if len(cut) >= 3 and len(cut) < len(idx):
            better = _refit(model, region.points(cut), axis_fixed)
            if (better is not None and (axis_fixed or better.kind == model.kind)
                    and region._test(better, cut)[0].all()):
                options.append((better, cut))
            else:
                options.append((model, cut))
    options.append((model, idx))
    result = None
    min_facets = 2 if _loose else 3
    for m, ids in options:
        if len(ids) < min_facets or _fewer_distinct(np.round(region.n[ids], 3), min_facets):
            continue
        feature = _feature(mesh, m, region.facets[ids], convex)
        if feature is None:
            continue
        found = (feature, ids, float(mesh.farea[region.facets[ids]].sum()))
        if feature.kind != "trimmed":
            return found                # a clean outline: take it
        result = result or found
    if result is None and len(idx) >= 6:
        region.explored[idx] = True
        if region.marks is not None:
            region.marks.append(idx)                # (see _seed_slice)
    return result


def _fewer_distinct(rows, k):
    """Whether rows has fewer than k distinct rows, as np.unique(rows, axis=0) counts
    them (which sorts them all as records: most of the loose pass's time on a big mesh)."""
    rest = rows
    for _ in range(k):
        if not len(rest):
            return True
        rest = rest[1:][(rest[1:] != rest[0]).any(axis=1)]
    return False


def _right_vectors(A):
    """np.linalg.svd(A)[2], the right singular vectors, bit for bit, without the left
    ones: for a tall A numpy's default works out all M by M of those only for them to be
    thrown away (an outline of 10,000 points: an 800 MB matrix and half a second, for
    every facet absorbed into a big patch). LAPACK takes both from the same QR factor."""
    A = np.asarray(A)
    return np.linalg.svd(A, full_matrices=A.shape[0] < A.shape[1])[2]


def _least_pair_dot(n, near):
    """The smallest dot product between any two rows of n (unit facet normals),
    (n @ n.T).min(), as the caller needs it: compared with `near`. A small n gets exactly
    that. A big one gets a value
    on the same side of `near` as it, without the rows-by-rows matrix (a 16,570-facet
    patch's was 2.2 GB, built for every facet absorbed into it: a 920k-triangle mesh
    spent the best part of an hour so in _absorb_straddlers): a pair of rows already
    below `near` (the row farthest from their mean, and the row farthest from that one),
    or a bound above it (every row within some angle of their mean, no two are more
    than twice that apart), or failing both the minimum a block of rows at a time;
    within a hair of `near` the whole matrix after all, so every decision is as before."""
    if len(n) <= PAIR_BLOCK:
        return (n @ n.T).min()
    mean = n.sum(axis=0)
    a = int(np.argmin(n @ mean))
    dots = n @ n[a]
    pair = float(dots.min())
    if pair < near - 1e-9:
        return pair
    size = float(np.linalg.norm(mean))
    if size > 0:
        closest = float((n @ (mean / size)).min())
        if closest > 0 and 2 * closest * closest - 1 > near + 1e-9:
            return 2 * closest * closest - 1
    least = min(float((n[i:i + PAIR_BLOCK] @ n.T).min()) for i in range(0, len(n), PAIR_BLOCK))
    if abs(least - near) <= 1e-9:
        return (n @ n.T).min()
    return least


def _best(candidates):
    """The candidate covering the most area; among those covering about as much, the one
    fitting its facets far more closely (two rings of points lie on a cone and on a
    sphere alike; only the true surface also runs close between them)."""
    found = [c for c in candidates if c]
    if not found:
        return None
    best = max(found, key=lambda c: c[2])
    close = [c for c in found if c[2] >= 0.99 * best[2]]
    tight = min(close, key=lambda c: c[0].worst)
    return tight if tight[0].worst < 0.5 * best[0].worst else best


def _seed_candidates(mesh, region, i, j):
    """Every surface the facet pair (i, j) could belong to, grown as far as it goes."""
    P = region.points([i, j])
    near = [i, j] + [k for k in region.nbrs[i] + region.nbrs[j] if region.free[k]]
    near_pts = region.points(near)
    found = []
    # The cylinder's axis: along the edge the two facets share (a strip cut straight
    # across), or square to both their normals (every facet of a cylinder faces straight
    # out from the axis, however the strip is cut into triangles).
    axes = [mesh.shared_direction(region.facets[i], region.facets[j])]
    cross = np.cross(region.n[i], region.n[j])
    if np.linalg.norm(cross) > math.sin(math.radians(1)):
        cross /= np.linalg.norm(cross)
        if axes[0] is None or abs(cross @ axes[0]) < math.cos(math.radians(0.5)):
            axes.append(cross)
    for d in axes:
        if d is None:
            continue
        cyl = _cylinder(d, P)
        if _fits(cyl, P):
            found.append(_candidate(mesh, region, cyl, [i, j]))
    for k in region.nbrs[j]:
        if k != i and region.free[k]:
            pts = region.points([i, j, k])
            cone = _cone(region.n[[i, j, k]], pts)
            if _fits(cone, pts):
                found.append(_candidate(mesh, region, cone, [i, j, k]))
            break
    sv = np.linalg.svd(region.n[near], compute_uv=False) if len(near) >= 3 else None
    if not any(found) and sv is not None and sv[2] <= 0.1 * sv[0]:
        # Irregular triangles (a round whose edges run at different heights) fool both
        # quick guesses: estimate the axis from the whole neighbourhood's normals and
        # let a least-squares fit through the corners settle it. (Only where the normals
        # all lie square to one direction, as on a cylinder; not on doubly curved areas.)
        # (the loose pass meets most of the same neighbourhoods again: fitted once)
        fits, name = region.__dict__.setdefault("tube_fits", {}), _fit_name(near)
        if name not in fits:
            fits[name] = pickle.dumps(_tube_through(region, near, near_pts), protocol=5)
        elif keptcheck.ON:
            keptcheck.same("tubes through a neighbourhood", pickle.loads(fits[name]), _tube_through(region, near, near_pts), f"facets {near[:2]}")
        cyl = pickle.loads(fits[name])      # (one of its own each time: a model may be changed later on)
        if cyl is not None:
            if _fits(cyl, near_pts) and cyl.line[0] < 1e3:
                found.append(_candidate(mesh, region, cyl, [i, j]))
    # The same axis may carry a torus or sphere that explains more than one ring of facets.
    for c in [c for c in found if c]:
        ring = _on_axis((c[0].model.a, c[0].model.d), near_pts)
        if _fits(ring, near_pts) and ring.circle:
            found.append(_candidate(mesh, region, ring, [i, j], axis_fixed=True))
    for pts in (near_pts, P):
        ball = _sphere(pts)
        if _fits(ball, pts):
            found.append(_candidate(mesh, region, ball, [i, j]))
            break
    return _best(found)


def _fit_name(near):
    """These facets, in their order, as the 16 bytes a fit through them is kept under. A neighbourhood has some 200 facets: written out they took 10 KB a fit, and with the fits of
    all workers handed to each (EFF_SEED_TURNS) 400 MB in every one of them on a part of 52,550 triangles: 50,000 fits. The fit itself is kept as bytes for the same reason."""
    return hashlib.blake2b(np.asarray(near, dtype=np.int64).tobytes(), digest_size=16).digest()


def _tube_through(region, near, near_pts):
    """The cylinder fitted to the corners of these facets, its axis first guessed from their normals. A function of the region's
    corners and normals alone: that is what lets it be kept, and be handed from process to process."""
    cyl = _cylinder(_right_vectors(region.n[near])[2], near_pts)
    return None if cyl is None else _tube_fit(near_pts, cyl)


def _whole_region(mesh, region):
    """The one cylinder, cone or sphere a whole smooth region lies on, if it is all one
    surface (a countersink, a plain hole or boss between two creases), or the torus a
    closed one does (a ring on its own: _ring). Fitted from every
    facet at once: a cone cut into long thin triangles fools any guess from a few facets
    (a thin strip of cone looks like a tilted cylinder)."""
    idx = np.arange(len(region.facets))
    P, N = region.points(idx), region.n
    if len(P) < MIN_CORNERS["cylinder"]:
        return None
    guesses = []
    sv, V = np.linalg.svd(N, full_matrices=False)[1:]
    if sv[2] <= 0.1 * sv[0]:
        guesses.append(_cylinder(V[2], P))      # every normal square to the axis
    guesses.append(_cone(N, P))                  # every normal at one angle to the axis
    found = []
    for model in guesses:
        if model is None:
            continue
        model = _tube_fit(P, model)
        if _fits(model, P):
            seed = [int(np.argmax(mesh.farea[region.facets]))]
            found.append(_candidate(mesh, region, model, seed))
        elif model is not None:
            found.append(_whole_despite_seams(mesh, region, model))
    ball = _sphere(P)
    if _fits(ball, P):
        found.append(_candidate(mesh, region, ball, [0]))
    elif not any(found):
        ring = _ring(mesh, region, P)
        if ring is not None:
            found.append(_candidate(mesh, region, ring, [0]))
    if not any(found):
        # (only cylinders and cones: their straight lines pin them down where a mesh
        # has strayed; a sphere would fit any gently rounded patch as well)
        found = [_whole_noisy(mesh, region, _tube_fit(P, m)) for m in guesses if m is not None]
    return _best(found)


def _ring(mesh, region, P):
    """The torus a whole closed smooth region (no outline: a ring on its own) lies on, or
    None. Its axis is the direction the corners spread least along, through their centre;
    the tube's centre circle and radius from their distances to it; then fitted to all of
    them (_tube_fit). Only for closed regions: a torus with an outline is found piece by
    piece round its axis, as before."""
    T = mesh.tris[np.concatenate([mesh.ftris[f] for f in region.facets])]
    _, counts = _edge_counts(T, len(mesh.pts))
    if len(P) < MIN_CORNERS["torus"] or (counts != 2).any():
        return None
    c = P.mean(axis=0)
    d = np.linalg.svd(P - c, full_matrices=False)[2][2]
    v = P - c
    z = v @ d
    rho = np.linalg.norm(v - np.outer(z, d), axis=1)
    rc = float(rho.mean())
    r = float(np.sqrt(np.mean((rho - rc) ** 2 + z ** 2)))
    if not r or rc <= r:
        return None
    model = _tube_fit(P, Revolved(c, d, circle=(rc, float(c @ _frame(d)[0]), r)))
    return model if model is not None and model.circle and _fits(model, P) else None


def _whole_noisy(mesh, region, model):
    """The whole region on this surface although its corners stray from it, by up to
    NOISY_MAX: a big region, curving far, every facet facing the surface's way."""
    if model is None or len(region.facets) < NOISY_MIN_FACETS:
        return None
    N = region.n
    mean = N.mean(axis=0)
    if np.linalg.norm(mean) > 0.5:
        turn = 2 * math.degrees(math.acos(max(-1.0, min(1.0, float((N @ (mean / np.linalg.norm(mean))).min())))))
        if turn < NOISY_TURN_DEG:
            return None
    off = np.abs(model.signed(region.P))
    if off.max() > NOISY_MAX or np.percentile(off, 95) > NOISY_TYPICAL:
        return None
    idx = np.arange(len(region.facets))
    ok, out, surface_n = region._test(model, idx)
    facing = np.abs(np.einsum("ij,ij->i", region.n, surface_n))
    if (out != out[0]).any() or (facing < math.cos(math.radians(NORMAL_DEG))).any():
        return None
    if (np.abs(model.signed(region.c)) > MAX_SAG).any():
        # a flat across the round (a D-shaped hole's: its corners on the circle, its
        # middle 1.15 mm inside it) is a face of its own, not a coarse facet of the round;
        # taken in, the cylinder couldn't be built round it and the hole was left faceted
        return None
    feature = _feature(mesh, model, region.facets, bool(out[0]))
    if feature is None:
        return None
    return feature, idx, float(mesh.farea[region.facets].sum())


def _whole_despite_seams(mesh, region, model):
    """The whole region on this surface although a few corners are off it: meshes where
    one face's triangulation put extra points on the straight chords of another face's
    outline (a few microns inside the curve). Accepted only if nearly every corner lies
    on the surface and the stray ones are all on the region's outline, close by."""
    idx = np.arange(len(region.facets))
    P = region.P
    for _ in range(4):
        off = np.abs(model.signed(P))
        keep = off <= max(_tol(model), 3 * np.median(off))
        if keep.mean() < 0.5 or keep.sum() < MIN_CORNERS[model.kind]:
            return None
        model = _tube_fit(P[keep], model)
        if model is None:
            return None
    off = np.abs(model.signed(P))
    on = off <= _tol(model)
    if on.mean() < WHOLE_ON_SURFACE or off.max() > WHOLE_STRAY:
        return None
    T = mesh.tris[np.concatenate([mesh.ftris[f] for f in region.facets])]
    uniq, counts = _edge_counts(T, len(mesh.pts))
    if not set(region.vids[~on].tolist()) <= set(uniq[counts == 1].ravel().tolist()):
        return None
    ok, out, surface_n = region._test(model, idx)
    facing = np.abs(np.einsum("ij,ij->i", region.n, surface_n))
    if (out != out[0]).any() or (facing < math.cos(math.radians(NORMAL_DEG))).any():
        return None
    feature = _feature(mesh, model, region.facets, bool(out[0]))
    if feature is None:
        return None
    return feature, idx, float(mesh.farea[region.facets].sum())


def find_features(pts, tris):
    """Return a Feature for every curved patch that can be rebuilt exactly."""
    return analyze(pts, tris)[1]


def _thread_answer(motions, found):
    """The thread pass's own answer, put into the content data of the body's case in the tray this process works from
    (report-only: nothing reads it). "no thread" when screws.motions returned no motion to read, which is sure by
    construction (find reads threads only from those motions); "threads: n" otherwise, n those found. A cheap "no" ahead
    of the pass was measured and none is sure (2026-12-14): this is the pass's answer, after
    it ran. Nothing is recorded when the pass didn't look (too few facets) or no tray is set."""
    from . import route as _R
    from dataclasses import replace
    tray = _R._NOW[0]
    if tray is None or motions is None:
        return
    content = tray.case.reading("content")
    data = dict(content.data) if isinstance(content.data, dict) else ({} if content.data is None else
                                                                       {"reading": content.data})
    data["threads"] = {"value": "no thread" if motions == 0 else f"threads: {found}", "motions": motions,
                       "found": found}
    tray.case = tray.case.amended("", content=replace(content, data=data))


def analyze(pts, tris):
    """Return (mesh, features, tolerance): the facet structure and every rebuildable patch."""
    global _mesh_tol
    tools = _ask_tools()          # (before the Mesh: its noise reads FRONT_TOL)
    progress.step("grouping triangles into flat facets")
    mesh = Mesh(pts, tris)
    mesh.tools = tools
    _mesh_tol = TOL + FLOAT_TOL * float(np.abs(pts).max())
    if FRONT_TOL:
        _mesh_tol = _front_tol(mesh)
    # (a part symmetric about a plane, wholly or in part, is searched on one side: what
    # is found there is tried mirrored on the other, see symmetry.py)
    mesh.mirror = mesh.mirror_skip = None
    if MIRROR:
        from . import symmetry
        progress.step("looking for mirror symmetry")
        found = symmetry.planes(mesh.pts, mesh.tris)
        if found:
            mesh.mirror = found[0][:2]
            mesh.mirror_skip = symmetry.mirrored(mesh, mesh.mirror)

    def regions_of(mesh):
        regions = [Region(mesh, g) for g in mesh.smooth_regions()]
        if mesh.mirror_skip is not None:
            # (only smooth areas lying wholly on the far side, each a twin of one on the near
            # side: one crossing the plane is searched as before, from every seed, or another
            # seed's guess wins there. Skipping the far half of a ring's dome let a cone that
            # fits it loosely be found first)
            for region in regions:
                if not mesh.mirror_skip[region.facets].all():
                    mesh.mirror_skip[region.facets] = False
            if not mesh.mirror_skip.any():
                mesh.mirror = mesh.mirror_skip = None
        return regions

    regions = regions_of(mesh)
    features = []

    # Screw threads first. A crest or root band alone lies on a cylinder, and a whole region
    # fitted as one has to be cut at every turn, since a cylinder's face can't wind past one:
    # a thread of 10 turns lost its two bands to 20 faces. Swept along the helix they are one
    # face each. Only regions no thread has touched are then fitted whole.
    from . import threads
    progress.step("looking for screw threads")
    # (every facet is offered, not only those of smooth regions: a thread is known by the motion
    # of its whole surface, and a facet is its by lying on one piece of it (threads.patches), not
    # by how it meets its neighbours. A thread made of pieces that don't quite meet, as OpenSCAD
    # makes them, has each flank facet fenced off by a step 0.02 mm wide with sharp edges: in no
    # smooth region, those flanks were never offered, and 2,200 of them on each of two such
    # threads were left to be built as flat faces, 4,008 planes on one of them)
    pool = np.arange(len(mesh.farea))
    if mesh.mirror_skip is not None:
        # (a facet mirroring onto the mesh is no thread's: mirrored, a thread turns the
        # other way and lands off the mesh)
        pool = pool[~mesh.mirror_skip[pool]]
    told = {}
    from . import placed
    found = threads.find(mesh, pool, told) if not placed.ON else placed.look(mesh, tris, pool, told)
    _thread_answer(told.get("motions"), len(found))
    apart = {}
    for thread, fids in found:
        apart.update(threads.parting(mesh, thread, fids))
    if apart:
        # (a flat facet lying on a thread across pieces of its profile is parted along them,
        # before anything else sees the facets: threads.parting)
        mirror, skip = mesh.mirror, mesh.mirror_skip
        mesh, old = mesh.parted(apart)
        mesh.mirror, mesh.mirror_skip = mirror, (None if skip is None else skip[old])
        regions = regions_of(mesh)
        found = [(thread, np.nonzero(np.isin(old, fids))[0]) for thread, fids in found]
    screws = []
    for thread, fids in found:
        screws += threads.patches(mesh, thread, fids)
    claimed = [int(f) for x in screws for f in x.facets]
    for region in regions:
        region.free &= ~np.isin(region.facets, claimed)

    if SOURCE_CHECK or PIPE_SIMPLE:
        _measure_statement(mesh)
        # (the workers' copy of the mesh must carry the measure: shared before it, by the thread search, it is
        # shared again; otherwise a pooled run and a sequential one would differ)
        mesh.__dict__.pop("shared_as", None)

    # The extrusion the part is built on (prism.py, DESIGN_PRISM), before any surface is looked for: its curved walls
    # are cylinders on its direction, with the radii its outline states. A thread's facets are already taken. (Its
    # axes then serve pass 0b, and its cylinders are walls for the fillets between flat faces.)
    from . import prism
    if prism.ON:
        progress.step("looking for the extrusion the part is built on")
        features += _prism_pass(mesh, regions, claimed)

    # Pass 0: smooth regions that are all one surface, fitted whole.
    progress.step("fitting whole smooth areas")
    for region in regions:
        if len(region.facets) >= 6 and region.free.all():
            best = _whole_region(mesh, region)
            if best:
                feature, idx, _ = best
                region.free[idx] = False
                features.append(feature)

    # a thread usually ends in a countersink or chamfer round its own axis, and runs on
    # into a plain bore: tried on that axis before pass 1 can cut them into strips that
    # each fit a cylinder of their own. Held to the thread's own tolerance: the CAD
    # program drew them together, both a hundredth or so off true.
    axes = [(t.a, t.d, 2 * t.outer + 3) for t in {id(p.model.thread): p.model.thread for p in screws}.values()]
    ends = _axis_pass(mesh, regions, axes, threads.ON_TOL + mesh.noise) if axes else []
    thread_axes = axes

    # Pass 0b: surfaces on the axes found so far (a lug round its screw hole), before
    # pairs of facets can propose surfaces of their own: on a coarse, rounded-off mesh a
    # strip of three or four facets fits a cylinder of almost any radius and tilt.
    features += _axis_pass(mesh, regions, _distinct_axes(features, mesh), AXIS_NOISE * mesh.noise)

    # Fillets between flat faces (fillets.py): a cylinder touching both faces, only its
    # radius to find, with radii found already (holes, pins, rounded corners) as the
    # likeliest. Before pass 1, which would cut a coarsely meshed fillet into strips
    # that each fit some cylinder of their own.
    from . import fillets
    progress.step("finding rounded edges between flat faces")
    taken = np.zeros(len(mesh.farea), bool)
    for f in features + screws + ends:
        taken[f.facets] = True
    known = [r for r in (_radius(f.model) for f in features) if r]
    rolled = fillets.find(mesh, regions, taken, known, walls=features)
    claimed = [int(f) for x in rolled for f in x.facets]
    for region in regions:
        region.free &= ~np.isin(region.facets, claimed)
    rolled += _mirror_pass(mesh, regions, rolled)
    for x in rolled:
        x.__dict__["rolled"] = True     # (pinned down by the faces it joins: see _merge_same_surface)
    features += rolled

    # Pass 1: from each pair of neighbouring facets, work out what surface they're on.
    progress.step("finding curved surfaces")
    features += _pairs_pass(mesh, regions)
    features += _mirror_pass(mesh, regions, features)

    # Pass 2: tori (and anything missed) around the axes of the patches found so far.
    # A curved rounded edge always shares its axis with a neighbouring hole, pin or
    # rounded corner, so each new patch can unlock its neighbours.
    progress.step("finding rounded edges round holes and pins")
    done = []
    while True:
        # each round only tries the axes found since the last one
        B, E = np.array([x[0] for x in done]).reshape(-1, 3), np.array([x[1] for x in done]).reshape(-1, 3)
        axes = [x for x in _distinct_axes(features, mesh) if _same_axis(x[0], x[1], B, E) is None]
        if not axes:
            break
        done += axes
        # (on a known axis only the radius is free, so a file that rounded its corners
        # can be allowed that much more: the CAD program's own export is often as loose)
        features += _axis_pass(mesh, regions, axes, AXIS_NOISE * mesh.noise)
    features += _lands(mesh, regions, _distinct_axes(features, mesh) + thread_axes)
    features += _mirror_pass(mesh, regions, features)
    if mesh.mirror_skip is not None:
        # (from here on everything left is searched, on both sides: whatever the mirror
        # didn't explain, an asymmetric detail or a surface grown differently)
        mesh.mirror_skip = None
        mesh.__dict__.pop("shared_as", None)
    progress.step("finding what is left")
    features += _loose_pass(mesh, regions, features)
    from . import seedturns
    seedturns.forget()
    features = _band_tori(mesh, regions, features)
    # (the thread's pieces ahead of what was found round its ends: if the solid won't
    # check out with everything, the search for culprits keeps what comes first)
    return mesh, _fill_pinholes(mesh, _merge_same_surface(mesh, features)) + screws + ends, _mesh_tol


def _tube_fit(P, model, steps=30):
    """Least-squares torus, cylinder or cone through points P, starting from `model`.

    Gauss-Newton on the fewest parameters: the axis tilted by two small angles, the
    centre moved across it (and along it for a torus), and the radii (for a cone, the
    radius where the axis point is and how fast it grows).
    """
    torus = not model.line
    cone = not torus and model.line[1] != 0
    d0, e1, e2 = _frame(model.d)
    if torus:
        rc, zc, r = model.circle
        c0, x = model.a + zc * d0, np.array([0, 0, 0, 0, 0, rc, r], float)
    elif cone:
        c0, x = model.a, np.array([0, 0, 0, 0, model.line[0], model.line[1]], float)
    else:
        c0, x = model.a, np.array([0, 0, 0, 0, model.line[0]], float)

    def residuals(X):
        """Residuals for each row of parameters X (m, n): (m, len(P)). All the nudged
        parameter sets of a Jacobian go through at once."""
        d = d0 + X[:, 0:1] * e1 + X[:, 1:2] * e2
        d /= np.sqrt((d * d).sum(axis=1))[:, None]
        c = c0 + X[:, 2:3] * e1 + X[:, 3:4] * e2 + (X[:, 4:5] * d0 if torus else 0)
        v = P[None] - c[:, None]
        z = np.einsum("mpk,mk->mp", v, d)
        w = v - z[..., None] * d[:, None]
        rho = np.sqrt((w * w).sum(axis=2))
        if torus:
            return np.hypot(rho - X[:, 5:6], z) - X[:, 6:7]
        if cone:
            return (rho - X[:, 4:5] - X[:, 5:6] * z) / np.hypot(1, X[:, 5:6])
        return rho - X[:, 4:5]

    def res(x):
        return residuals(x[None])[0]

    f = res(x)
    for _ in range(steps):
        h = 1e-7 * np.maximum(1.0, np.abs(x))
        J = ((residuals(x + np.diag(h)) - f) / h[:, None]).T
        step = np.linalg.lstsq(J, -f, rcond=None)[0]
        x2 = x + step
        f2 = res(x2)
        while product(f2, f2) > product(f, f) and np.abs(step).max() > 1e-14:
            step /= 2
            x2 = x + step
            f2 = res(x2)
        if product(f2, f2) > product(f, f):
            break
        x, f = x2, f2
        if np.abs(step).max() < 1e-12:
            break
    if not np.all(np.isfinite(x)):
        return None
    d = d0 + x[0] * e1 + x[1] * e2
    d /= np.linalg.norm(d)
    c = c0 + x[2] * e1 + x[3] * e2
    if torus:
        c = c + x[4] * d0
        return Revolved(c, d, circle=(abs(x[5]), float(c @ d), abs(x[6])))
    if cone:
        # the model measures heights from the axis point nearest the origin
        return Revolved(c, d, line=(float(x[4] - x[5] * (c @ d)), float(x[5])))
    return Revolved(c, d, line=(abs(x[4]), 0))


def _band_tori(mesh, regions, features):
    """Replace chains of small pieces by the torus (or cylinder) they approximate.

    A rounded edge that follows a curve, with no neighbouring hole or pin to supply its
    axis, is easily cut into many small pieces of the fillet radius: short cylinder
    strips (the idea of the stlToSolid project) or, on coarse meshes, little "spheres"
    (a short stretch of a torus fits a sphere of its tube radius too). The pieces' centres
    run along the torus's centre circle, so consecutive pieces are fitted as one torus,
    and the run is regrown as a single patch.
    """
    global _loose

    def piece(f):
        """(radius, point on the tube's centre line) for a small piece, else None."""
        m = f.model
        if isinstance(m, Sphere):
            P = mesh.pts[_uniq(np.concatenate([mesh.fverts[x] for x in f.facets]))]
            return (m.r, m.c) if np.ptp(P, axis=0).max() <= 2.5 * m.r else None
        if isinstance(m, Revolved) and m.line and m.line[1] == 0 and f.span < TWO_PI:
            if f.hi - f.lo <= 4 * m.line[0]:
                return m.line[0], m.a + (f.lo + f.hi) / 2 * m.d
        return None

    small = {k: piece(f) for k, f in enumerate(features)}
    small = {k: v for k, v in small.items() if v is not None}
    if len(small) < 3:
        return features
    keys = list(small)
    verts = {k: set(np.concatenate([mesh.fverts[x] for x in features[k].facets]).tolist()) for k in keys}
    link = {k: [] for k in keys}
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            ra, rb = small[a][0], small[b][0]
            if abs(ra - rb) <= max(0.05 * ra, 2 * _tol()) and verts[a] & verts[b]:
                link[a].append(b)
                link[b].append(a)
    region_of = {}
    for region in regions:
        for pos, f in enumerate(region.facets):
            region_of[int(f)] = (region, pos)

    def ordered(chain):
        """The chain's pieces in order along it (a walk from one end)."""
        members = set(chain)
        ends = [k for k in chain if len([j for j in link[k] if j in members]) <= 1]
        k = ends[0] if ends else chain[0]
        out, seen = [k], {k}
        while True:
            nxt = [j for j in link[k] if j in members and j not in seen]
            if not nxt:
                break
            # the nearest neighbour keeps the walk on the chain where it branches
            k = min(nxt, key=lambda j: np.linalg.norm(small[j][1] - small[out[-1]][1]))
            out.append(k)
            seen.add(k)
        return out

    def points(ks):
        return mesh.pts[_uniq(np.concatenate([mesh.fverts[x] for k in ks for x in features[k].facets]))]

    def tube(ks):
        """The torus or cylinder through these pieces, if their mesh corners lie on it."""
        C = np.array([small[k][1] for k in ks])
        r = float(np.mean([small[k][0] for k in ks]))
        mid = C.mean(axis=0)
        vt = _right_vectors(C - mid)
        guesses = [Revolved(mid, vt[0], line=(r, 0))]           # a straight fillet
        if len(ks) >= 3:
            _, e1, e2 = _frame(vt[2])
            c = _circle2d((C - mid) @ e1, (C - mid) @ e2)
            if c is not None and c[2] < 1e3 * r:
                centre = mid + c[0] * e1 + c[1] * e2
                guesses.append(Revolved(centre, vt[2], circle=(c[2], float(centre @ _frame(vt[2])[0]), r)))
        P = points(ks)
        fitted = [m for m in (_tube_fit(P, g) for g in guesses) if m is not None]
        fitted = [(np.abs(m.signed(P)).max(), k, m) for k, m in enumerate(fitted)]
        if not fitted:
            return None
        err, _, model = min(fitted)
        if model.circle:
            # not a tube round a hole in the middle: a spindle, refused by fitting.ring_radius, the test the hand-over,
            # the pipe fit and MMM's share; with DESIGN_HORN_TORUS=1 a horn torus (R = r within what the file states)
            # is kept with R = r
            from mmm.fitting import HORN_TORUS, ring_radius
            ring = ring_radius(model.circle[0], model.circle[2], _net_precision(mesh).floor() if HORN_TORUS else 0.0)
            if ring is None:
                return None
            if ring != model.circle[0]:
                model = Revolved(model.a, model.d, circle=(ring, model.circle[1], model.circle[2]))
                err = float(np.abs(model.signed(P)).max())
        if err > 2 * _tol():
            return None
        return model

    drop, added, seen = set(), [], set()
    for start in keys:
        if start in seen or len(link[start]) == 0:
            continue
        chain, stack = [], [start]
        seen.add(start)
        while stack:
            k = stack.pop()
            chain.append(k)
            for j in link[k]:
                if j not in seen:
                    seen.add(j)
                    stack.append(j)
        if len(chain) < 3:
            continue
        run_order = ordered(chain)
        i = 0
        while i + 3 <= len(run_order):
            # the longest run from i that one tube explains
            j, model = i + 3, tube(run_order[i:i + 3])
            if model is None:
                i += 1
                continue
            while j < len(run_order):
                better = tube(run_order[i:j + 1])
                if better is None:
                    break
                model, j = better, j + 1
            run = run_order[i:j]
            i = j
            facets = np.concatenate([features[k].facets for k in run])
            if int(facets[0]) not in region_of:
                continue
            region, seed = region_of[int(facets[0])]
            positions = [region_of[int(f)][1] for f in facets
                         if int(f) in region_of and region_of[int(f)][0] is region]
            region.free[positions] = True
            _loose = True
            try:
                got = _candidate(mesh, region, model, [seed], axis_fixed=True)
            finally:
                _loose = False
            area = float(mesh.farea[facets].sum())
            if got and got[0].model.kind == model.kind and got[2] >= 0.9 * area:
                feature, idx, _ = got
                region.free[idx] = False
                drop.update(run)
                # pieces the new patch swallowed whole go too
                taken = set(region.facets[idx].tolist())
                drop.update(k for k in keys if set(features[k].facets.tolist()) <= taken)
                added.append(feature)
            else:
                region.free[positions] = False
    if not added:
        return features
    return [f for k, f in enumerate(features) if k not in drop] + added


def _loose_pass(mesh, regions, features):
    """Pass 3: whatever curved facets are left, accept any surface that explains them."""
    return _pairs_pass(mesh, regions, _distinct_axes(features, mesh))


PARALLEL_FACETS = 3000  # unexplained facets needed before a pass is shared out among worker processes
SLICE_FACETS = 400      # a region bigger than this is shared out in slices of this many facets
SEED_FEWER = os.environ.get("EFF_SEED_FEWER", "0") == "1"   # share a pass out from FEWER_FACETS on, in slices of FEWER_SLICE below PARALLEL_FACETS
SEED_FITS = os.environ.get("EFF_SEED_FITS", "0") == "1"     # the fits a worker made for a slice (Region.tube_fits) come back with it
FEWER_FACETS = 100      # unexplained facets from which sharing a pass out wins (two workers and nothing shared before, two parts: 0.9 s alone against 0.6 to 0.8
                        # with 80 facets, even with 40)
FEWER_SLICE = 60        # facets: with 400, one slice of a middle part's pass took 8.7 of its 9.6 s


def _pairs_pass(mesh, regions, axes=None):
    """Pass 1 (axes None) or the loose pass (axes: the axes found so far): from each pair
    of neighbouring facets, work out what surface they're on (in the loose pass,
    accepting any surface that explains them, including ones round the axes found)."""
    return _seed_pass(mesh, regions, ("pairs", axes, _mesh_tol))


def _axis_patches(mesh, regions, axes, lines_only=False):
    """Patches on the given axes round each free facet (with lines_only, cylinders and
    cones only), held to the tolerance in force."""
    return _seed_pass(mesh, regions, ("axis", axes, _mesh_tol, lines_only, _axis_vouched))


# A seed pass goes through each region's facets in order, trying the surfaces each
# suggests (with a neighbour, for "pairs"; round known axes, for "axis") and claiming
# the facets of every patch found. `how` says which, with what it needs: ("pairs",
# axes or None, tolerance) or ("axis", axes, tolerance, lines only, axis vouched).

def _seed_pass(mesh, regions, how):
    """The features of a seed pass over every region, in region order.

    On a big mesh this is shared out among worker processes (workers.py), with exactly
    the result of going through it in order. Regions don't affect one another, so each
    mid-sized one is simply done whole in a worker. A big one is cut into slices of
    facets, each gone through in order by a worker from the region as it stood when the
    pass began, noting which facets each try looked at; here the slices are then gone
    through in order, taking a worker's answer wherever those facets still stand as the
    worker saw them, and trying again here where a patch from elsewhere changed them.
    """
    work = [k for k, r in enumerate(regions) if r.free.sum() >= 2]
    results, pool, jobs = {}, None, {}
    many = sum(int(regions[k].free.sum()) for k in work)
    from . import seedturns
    if seedturns.ON and many >= FEWER_FACETS:
        results = seedturns.seed_pass(mesh, regions, how, work)
        return [f for k in sorted(results) for f in results[k]]
    if many >= PARALLEL_FACETS or SEED_FEWER and many >= FEWER_FACETS:
        from . import workers
        pool = workers.get(wait=many >= PARALLEL_FACETS)
        if SEED_FEWER and pool is not None and not workers.same_numbers(pool):
            pool = None         # (its answers would differ from this process's in the last digits)
    step = SLICE_FACETS if many >= PARALLEL_FACETS else FEWER_SLICE
    if how[0] == "axis" or how[1] is not None:         # (passes that start with nothing explored)
        for region in regions:
            region.explored[:] = False
    start = {k: (regions[k].free.copy(), regions[k].explored.copy()) for k in work}
    if pool is not None:
        try:
            if "shared_as" not in mesh.__dict__:
                mesh.shared_as = workers.share(mesh)
            order = sorted(work, key=lambda k: -len(regions[k].facets))
            # (each region's neighbour lists as they are here: rebuilt from the mesh's
            # sets in another process they can come out in another order, and the order
            # decides what is tried)
            big = [k for k in order if len(regions[k].facets) >= 50]
            state = workers.share({k: (regions[k].facets, regions[k].nbrs, regions[k].free, regions[k].explored,
                                       regions[k].__dict__.get("tube_fits", {}))
                                   for k in big})
            for k in big:
                n = len(regions[k].facets)
                if n <= step:
                    jobs[k] = pool.submit(_seed_job, (mesh.shared_as, state, how, k))
                else:
                    jobs[k] = [pool.submit(_seed_slice, (mesh.shared_as, state, how, k, lo, min(lo + step, n)))
                               for lo in range(0, n, step)]
            for k in order:             # (the small ones meanwhile here)
                if k not in jobs:
                    results[k] = _seed_region(mesh, regions[k], how)
            for k in big:
                if isinstance(jobs[k], list):
                    results[k] = _seed_replay(mesh, regions[k], how, jobs[k], step)
                else:
                    found, free, explored, fits = jobs[k].result()
                    regions[k].free[:], regions[k].explored[:] = free, explored
                    regions[k].tube_fits = fits
                    results[k] = found
        except Exception as fault:
            faults.caught(fault)
            workers.broken()            # (then done here, from where they started)
            for k in jobs:
                regions[k].free[:], regions[k].explored[:] = start[k]
                results.pop(k, None)
    for k in work:
        if k not in results:
            results[k] = _seed_region(mesh, regions[k], how)
    return [f for k in sorted(results) for f in results[k]]


class _Settings:
    """The module settings a seed pass runs under, put in place for its duration."""

    def __init__(self, how):
        self.how = how

    def __enter__(self):
        global _mesh_tol, _loose, _axis_vouched
        self.saved = _mesh_tol, _loose, _axis_vouched
        if self.how[0] == "pairs":
            _mesh_tol, _loose = self.how[2], self.how[1] is not None
        else:
            _mesh_tol, _axis_vouched = self.how[2], self.how[4]
        return self

    def __exit__(self, *exc):
        global _mesh_tol, _loose, _axis_vouched
        _mesh_tol, _loose, _axis_vouched = self.saved


def _seeds(region, i, how):
    """What facet i is tried with: each of its first three neighbours ("pairs"), or on
    its own ("axis"); nothing if it mirrors a facet on the side searched."""
    skip = region.mesh.__dict__.get("mirror_skip")
    if skip is not None and skip[region.facets[i]]:
        return ()
    return region.nbrs[i][:3] if how[0] == "pairs" else (None,)


def _mirror_pass(mesh, regions, features):
    """The surfaces found on the side searched, mirrored onto the other (symmetry.py):
    for each, the free facets there lying on its mirror image (as closely as it lies on
    its own facets, and facing the same way) and within its mirrored outline, made a
    patch of that surface. Taken by footprint, not grown: a fillet found loosely
    (fillets.py) wouldn't regrow at the mesh tolerance."""
    skip = mesh.__dict__.get("mirror_skip")
    if skip is None or not features:
        return []
    from . import symmetry
    from scipy.spatial import cKDTree
    where = {}
    for region in regions:
        for i, f in enumerate(region.facets.tolist()):
            where[f] = (region, i)
    free = np.zeros(len(mesh.farea), bool)
    for f, (region, i) in where.items():
        free[f] = region.free[i]
    for f in features:
        free[f.facets] = False      # (whatever a patch has, as the regions may not say)
    found = []
    for f in features:
        m = symmetry.mirror_model(f.model, mesh.mirror)
        if m is None:
            continue
        V = np.unique(np.concatenate([mesh.fverts[a] for a in f.facets]))
        Pm = symmetry.mirror_point(mesh.pts[V], mesh.mirror)
        lo, hi = Pm.min(axis=0) - _tol(), Pm.max(axis=0) + _tol()
        cand = np.nonzero(free & skip & np.all((mesh.fcent >= lo) & (mesh.fcent <= hi), axis=1))[0]
        if not len(cand):
            continue
        # (inside its mirrored outline: each facet's mirrored middle within the size of
        # the nearest of its own facets; and as close to it as its own corners lie: a
        # cone held to its patch's worst gap took the far half of a dome beside it)
        size = np.array([float(np.ptp(mesh.pts[mesh.fverts[a]], axis=0).max()) for a in f.facets])
        near_d, near_i = cKDTree(mesh.fcent[f.facets]).query(symmetry.mirror_point(mesh.fcent[cand], mesh.mirror))
        cand = cand[near_d <= size[near_i] + _tol()]
        tol = max(_tol(m), 1.1 * float(np.abs(f.model.signed(mesh.pts[V])).max()))
        facing = np.sign(np.einsum("ij,ij->i", mesh.fn[f.facets], f.model.normal(mesh.fcent[f.facets])) @ mesh.farea[f.facets])
        keep = []
        for a in cand.tolist():
            C = mesh.pts[mesh.fverts[a]]
            if np.abs(m.signed(C)).max() <= tol and np.sign(mesh.fn[a] @ m.normal(mesh.fcent[a][None])[0]) == facing:
                keep.append(a)
        if len(keep) < 3 or mesh.farea[keep].sum() < MIRROR_SHARE * mesh.farea[f.facets].sum():
            continue
        got = _described(mesh, m, np.array(keep), f.convex)
        if got is None:
            continue
        free[keep] = False
        for a in keep:
            region, i = where[a]
            region.free[i] = False
        found.append(got)
    return found

def _open(region, i, j, how):
    """Is the seed (i, j) to be tried, the region standing as it does?"""
    if region.explored[i] or not region.free[i]:
        return False
    if how[0] == "pairs":
        return bool(region.free[j])
    return sum(1 for k in region.nbrs[i] if region.free[k]) >= 1


def _seed_try(mesh, region, i, j, how):
    """The best patch grown from seed (i, j), or None."""
    if region.reads is not None:        # (see _seed_slice)
        region.reads.append(np.array([i] + region.nbrs[i] + ([j] + region.nbrs[j] if j is not None else [])))
    if how[0] == "pairs":
        return _pair_seed(mesh, region, i, j, how[1])
    axes, lines_only = how[1], how[3]
    near = [i] + [k for k in region.nbrs[i] if region.free[k]]
    pts = region.points(near)
    found = []
    for axis in _near(axes, pts):
        model = _on_axis(axis, pts)
        if lines_only and model is not None and not model.line:
            continue
        if _fits(model, pts):
            found.append(_candidate(mesh, region, model, [i], axis_fixed=True))
    if _axis_vouched:
        # (the wider allowance lets a cone a degree off a cylinder fit a strip of
        # it; a real cone, a chamfer or countersink, tapers far more)
        found = [c for c in found if not c or not c[0].model.line
                 or c[0].model.line[1] == 0 or abs(c[0].model.line[1]) >= math.tan(math.radians(MIN_VOUCHED_CONE_DEG))]
    return _best(found)


def _seed_region(mesh, region, how):
    """A seed pass over one region, in order: its features."""
    found_all = []
    with _Settings(how):
        if how[0] == "axis" or how[1] is not None:
            region.explored[:] = False
        for i in range(len(region.facets)):
            for j in _seeds(region, i, how):
                if not _open(region, i, j, how):
                    continue
                best = _seed_try(mesh, region, i, j, how)
                if best:
                    feature, idx, _ = best
                    region.free[idx] = False
                    found_all.append(feature)
                    break
    return found_all


def _worker_region(mesh_key, state_key, k):
    """In a worker: region k of the shared mesh as it stood when the pass began."""
    from . import workers
    mesh = workers.load(mesh_key)
    _adopt_tools(mesh)
    facets, nbrs, free, explored, fits = workers.load(state_key)[k]
    if workers.memo.get("state") != state_key:
        workers.memo.clear()
        workers.memo["state"] = state_key
    region = workers.memo.get(k)
    if region is None:
        region = workers.memo[k] = Region(mesh, facets)
        region.nbrs = nbrs
        region.tube_fits = dict(fits)
    region.free[:], region.explored[:] = free, explored
    return mesh, region


def _seed_job(job):
    """In a worker: _seed_region over one whole region."""
    mesh_key, state_key, how, k = job
    mesh, region = _worker_region(mesh_key, state_key, k)
    found = _seed_region(mesh, region, how)
    return found, region.free, region.explored, region.tube_fits


def _seed_slice(job):
    """In a worker: the seeds of a slice of a region's facets gone through in order, as
    _seed_region would, but from the region as it stood when the pass began (nothing
    found in the slices before this one): [(i, j, what was found, facets whose
    availability the try looked at, facets it marked explored)] for every seed tried."""
    mesh_key, state_key, how, k, lo, hi = job
    mesh, region = _worker_region(mesh_key, state_key, k)
    out, had = [], len(region.__dict__.get("tube_fits", {}))
    with _Settings(how):
        try:
            for i in range(lo, hi):
                for j in _seeds(region, i, how):
                    if not _open(region, i, j, how):
                        continue
                    region.reads, region.marks = [], []
                    best = _seed_try(mesh, region, i, j, how)
                    out.append((i, j, best, _uniq(np.concatenate(region.reads)).astype(np.int32), region.marks))
                    if best:
                        region.free[best[1]] = False
                        break
        finally:
            region.reads = region.marks = None
    if SEED_FITS:
        # (what this slice added: a dict keeps the order. The loose pass meets most of the neighbourhoods of the first pass again)
        return out, dict(list(region.__dict__.get("tube_fits", {}).items())[had:])
    return out


def _seed_replay(mesh, region, how, slices, step=SLICE_FACETS):
    """Go through a region's seeds in order, taking the workers' answers (_seed_slice)
    wherever every facet a try looked at stands as it did for the worker: the same
    result as _seed_region. Only tries that something outside their own slice changed
    the ground for are made again here."""
    found_all = []
    start = region.free.copy()
    with _Settings(how):
        if how[0] == "axis" or how[1] is not None:
            region.explored[:] = False
        for c, job in enumerate(slices):
            tried = job.result()
            if SEED_FITS:
                tried, fits = tried
                region.__dict__.setdefault("tube_fits", {}).update(fits)
            seen = start.copy()             # availability as the worker saw it
            at = 0
            for i in range(c * step, min((c + 1) * step, len(region.facets))):
                done = False
                for j in _seeds(region, i, how):
                    got = None
                    if at < len(tried) and tried[at][0] == i and tried[at][1] == j:
                        got = tried[at]
                        at += 1
                    if not done and _open(region, i, j, how):
                        if got is not None and (seen[got[3]] == region.free[got[3]]).all():
                            best = got[2]
                            for idx in got[4]:
                                region.explored[idx] = True
                        else:
                            best = _seed_try(mesh, region, i, j, how)
                        if best:
                            feature, idx, _ = best
                            region.free[idx] = False
                            found_all.append(feature)
                            done = True
                    if got is not None and got[2]:
                        seen[got[2][1]] = False     # (the worker carried on from its own find)
    return found_all


def _pair_seed(mesh, region, i, j, axes=None):
    """The best patch grown from facets i and j (pass 1), or in the loose pass (axes:
    the axes found so far) from any surface that explains them, those axes included."""
    if axes is None:
        return _seed_candidates(mesh, region, i, j)
    found = [_seed_candidates(mesh, region, i, j)]
    near = [i, j] + [k for k in region.nbrs[i] + region.nbrs[j] if region.free[k]]
    pts = region.points(near)
    for axis in _near(axes, pts):
        m = _on_axis(axis, pts)
        if _fits(m, pts):
            found.append(_candidate(mesh, region, m, [i, j], axis_fixed=True))
    return _best(found)


def _simple_outline(mesh, fids, rim=None):
    """True if no vertex appears more than once on the patch's outline loops. rim: its outline edges, where they are known."""
    if rim is not None:
        return len(rim) == 0 or int(np.unique(rim, return_counts=True)[1].max()) <= 2
    T = np.concatenate([mesh.tris[mesh.ftris[f]] for f in fids])
    uniq, counts = _edge_counts(T, len(mesh.pts))
    rim = uniq[counts == 1].ravel()
    return len(rim) == 0 or np.bincount(rim).max() <= 2


# ---------------------------------------------------------------- snapping

def _circle_fixed_r(x, y, r, cx, cy):
    """Centre of the radius-r circle best fitting points (x, y), starting from (cx, cy)."""
    for _ in range(30):
        dx, dy = x - cx, y - cy
        d = np.maximum(np.hypot(dx, dy), 1e-12)
        step = np.linalg.lstsq(np.c_[-dx / d, -dy / d], -(d - r), rcond=None)[0]
        cx, cy = cx + step[0], cy + step[1]
        if np.abs(step).max() < 1e-13:
            break
    return cx, cy


def _with_radius(model, P, r):
    """The same kind of surface with radius r, repositioned to fit points P best."""
    if isinstance(model, Sphere):
        c = model.c
        for _ in range(30):
            v = P - c
            d = np.maximum(np.linalg.norm(v, axis=1), 1e-12)
            step = np.linalg.lstsq(-v / d[:, None], -(d - r), rcond=None)[0]
            c = c + step
            if np.abs(step).max() < 1e-13:
                break
        return Sphere(c, r)
    if model.line and model.line[1] == 0:           # cylinder: keep the direction
        x, y = P @ model.e1, P @ model.e2
        cx, cy = _circle_fixed_r(x, y, r, model.a @ model.e1, model.a @ model.e2)
        return Revolved(cx * model.e1 + cy * model.e2, model.d, line=(r, 0))
    if model.circle:                                # torus or cap: keep the axis
        rho, z, _ = model.local(P)
        rc, zc, _ = model.circle
        if rc == 0:                                 # sphere cap: slide the centre along the axis
            for _ in range(30):
                d = np.maximum(np.hypot(rho, z - zc), 1e-12)
                J = (-(z - zc) / d)[:, None]
                step = float(np.linalg.lstsq(J, -(d - r), rcond=None)[0][0])
                zc += step
                if abs(step) < 1e-13:
                    break
            return Revolved(model.a, model.d, circle=(0.0, zc, r))
        rc, zc = _circle_fixed_r(rho, z, r, rc, zc)
        return Revolved(model.a, model.d, circle=(rc, zc, r))
    return None


def _radius(model):
    if isinstance(model, Sphere):
        return model.r
    if not isinstance(model, Revolved):
        return None
    if model.line:
        return model.line[0] if model.line[1] == 0 else None
    return model.circle[2]


# ---------------------------------------------------------------- exact rims (DESIGN_EXACT_RIMS)

def _file_rounding(mesh):
    """How the file rounds its corners, for the exact reader: ("grid", half its decimal step) when the file rounds to a
    decimal grid (mmm/precision._grid), else ("f32", None) when every corner is a 32-bit value (the half step then
    depends on each chain's size), else ("f64", None). Kept on the mesh."""
    got = getattr(mesh, "_rounding", None)
    if got is None:
        from mmm import precision as _P
        P = np.asarray(mesh.pts, float)
        r = getattr(mesh, "step", None)
        g = r["step"] if r is not None else _P._grid(P, np.asarray(mesh.tris)) if _P.GRID_CURVED else _P._grid(P)
        if g:
            got = ("grid", g / 2)
        elif bool((P == P.astype(np.float32)).all()):
            got = ("f32", None)
        else:
            got = ("f64", None)
        mesh._rounding = got
    return got


def _half_step(mesh, P):
    """u for these points: half the step the file rounds them to (exactfit's rounding), or what the file's writer says
    where that is more (a sticky last bit: a whole step; a coarser grid: half of it; a text writer's last digit; the
    floor step, mmm/precision.read_writer, carried on the mesh for the workers)."""
    kind, half = _file_rounding(mesh)
    top = float(np.abs(P).max())
    if kind == "grid":
        u = max(half, float(np.spacing(np.float32(top))) / 2)
    elif kind == "f32":
        u = float(np.spacing(np.float32(top))) / 2
    else:
        u = float(np.spacing(top)) / 2
    w = getattr(mesh, "writer", None)
    r = getattr(mesh, "step", None)
    if r is not None and r["drawn"] and not r.get("own"):
        return max(u, r["sp"] / 2)      # (a file drawn on round numbers: its number format's rounding, no writer's)
    if w is None:
        return u
    if kind == "f64":
        # (values read as doubles with a placed writer: a 3MF object's float32 values moved by its build item. A double's
        # last bit is no rounding of the file's; the object's float32 spacing carried to where it is placed is
        # (precision.placed's spacing_abs), and a value rounded to nearest is off by half of it. Read to a double's last
        # bit, every rim of a placed plate was refused: no cluster on any of four bodies, the bounds were 7.6x to 95x too tight on the three real plates of the census; with half the
        # placed spacing, test part 15's radii after snap took the designer's value on 157 faces, the old rule's
        # 11 by at most 1.4e-6, of 169 that changed)
        u = max(u, 0.5 * w.spacing_abs)
    return max(u, w.u(top))


def _boundary_runs(mesh, feature, owner=None):
    """The feature's outline as runs of mesh vertices, each beside one neighbour, open or closed: [(vertex ids, closed)].
    A neighbour is the feature that owns the facet across the edge (owner: facet -> feature), else that facet: a rim
    beside a flat face is one run, and so is one beside another curved feature, whose facets are strips of a triangle
    or two each (measured on a real-world part's end cap: a fillet's quarter arc met 34 strip facets of one feature)."""
    owner = owner or {}
    tris = np.concatenate([mesh.ftris[f] for f in feature.facets])
    T = np.asarray(mesh.tris)[tris]
    E = np.sort(np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], axis=1)
    e, cnt = np.unique(E, axis=0, return_counts=True)
    own = {int(f) for f in feature.facets}
    by = {}
    for a, b in e[cnt == 1]:
        out = {(1, owner[f]) if f in owner else (0, f)
               for f in (int(f) for f in mesh.edge_facets.get((a, b), ()) if int(f) not in own)}
        if len(out) == 1:
            by.setdefault(out.pop(), []).append((int(a), int(b)))
    runs = []
    for nb in sorted(by):
        adj = {}
        for a, b in by[nb]:
            adj.setdefault(a, []).append(b)
            adj.setdefault(b, []).append(a)
        if any(len(v) > 2 for v in adj.values()):
            continue                        # (a run that branches is no single curve)
        seen = set()
        for start in sorted(adj, key=lambda v: (len(adj[v]) != 1, v)):
            if start in seen:
                continue
            path, prev, v = [start], None, start
            seen.add(start)
            while True:
                nxt = [w for w in adj[v] if w != prev and w not in seen]
                if not nxt:
                    break
                prev, v = v, nxt[0]
                path.append(v)
                seen.add(v)
            closed = len(adj[start]) == 2 and start in adj[path[-1]] and len(path) > 2
            runs.append((path, closed))
    return runs


def _exact_rim(mesh, feature, P, fits, owner=None):
    """The best-bounded exact rim of a cylinder feature: (radius, its worst-case bound), or None. A run of the outline is
    a rim when the exact reader (exactfit.fit_chain, at the file's rounding) reads it as a circle with a claim and the
    cylinder that circle defines (its axis through the centre along the normal, its radius) still holds every corner of
    the feature (fits: snap's own test). Measured: on 736 rims of 6 real parts, and 60 cylinders
    of one of them, every exact rim lay within its own bound of the designer's circle."""
    from .exactfit import fit_chain
    best = None
    for path, closed in _boundary_runs(mesh, feature, owner):
        if len(path) < 4:
            continue
        Q = np.asarray(mesh.pts, float)[path]
        f = fit_chain(Q, _half_step(mesh, Q), closed=closed)
        if f["kind"] != "circle" or not f["claim"]:
            continue
        if best is not None and f["radius_unc"] >= best[1]:
            continue
        if fits(Revolved(np.asarray(f["centre"], float), np.asarray(f["normal"], float), line=(float(f["radius"]), 0)), P):
            best = (float(f["radius"]), float(f["radius_unc"]))
    return best


def _sigfig_steps(lo, hi):
    """DESIGN_RIM_SIGFIG, the rule (2026-12-06)
: the steps a cluster's round value is looked for on are its own digit
    places, from the leading digit of the interval's top down, one place finer each, while the interval still resolves
    the step (width <= RIM_ROUND_CHANCE x step). So 0.5, 0.05, 5 and 50 are each found on their first step, and a copy of
    the file in cm or ten times too big asks the same questions at the same relative steps: the decimal ladder in the
    file's unit (1... DESIGN_ROUND_GRID) lost 3 of 55 guard clusters to a x0.1 or x10 rescale, this none, and picked the
    same target on all 55. No grid is needed: the gate ends the ladder. An inch
    file is not covered (no decimal count survives x 1/25.4)."""
    if not hi > 0:
        return []
    width = max(hi - lo, 0.0)
    steps, e = [], math.floor(math.log10(hi))
    while len(steps) < 17 and width <= RIM_ROUND_CHANCE * 10.0 ** e:      # (17: a double's digits)
        steps.append(10.0 ** e)
        e -= 1
    return steps


def _reading_pick(lo, hi, start, mul, div, fractions=False, alone=False):
    """The significant-digit pick of [lo, hi] read in another unit (the file's numbers x mul / div; one of the two is
    1, so each way is one correctly rounded operation). Returns (value back in the file's numbers, step in the reading's
    unit, value in the reading's unit), or None.
    Without fractions: the digit places, each gated alone (width <= RIM_ROUND_CHANCE x step), as the file's own pick.
    With fractions (the inch reading): whole inch fractions 2^-j x 10^m (j 1..6, INCH_FRACTIONS) at EVERY decimal
    scale m beside the digit places, so the reading asks the same questions of a copy of the file x10 or x0.01 (the fractions at
     the file's own scale alone took
    1.143 and 1.49225 for test part 1's radii in its x100 copy). More steps are more chances of a lucky hit, so the gate
    is the base's applied to the whole comb: steps are tried coarsest first and the luck width / step of every step tried
    is SUMMED; once the sum passes RIM_ROUND_CHANCE nothing finer is taken. No number of ours is added. Measured on the
    214 clusters (FR_FAMILY=1 FR_CUMULATIVE=1): no wrong pick, one refusal more than the
    fractions at one scale (00006568's 0.3967 in left at its start), and the same picks and witnesses at x0.01, x0.1, x10
    and x100; each step gated alone instead took three wrong values (worm 7.03716, test part 1 twice).
    alone (DESIGN_INCH_NEAR): each step gated alone, as the file's own digits are, for a value that is only weighed against
    the file's own (_bridge_decide): 0.187 in is out by the sum, 0.117, and in by its own step."""
    L, H, S = lo * mul / div, hi * mul / div, start * mul / div
    width = H - L
    if not fractions:
        steps = _sigfig_steps(L, H)
        for s in steps:
            nice = float(f"{round(S / s) * s:.12g}")
            if nice > 0 and L <= nice <= H:
                return nice * div / mul, s, nice
        return None
    if not H > 0:
        return None
    w = max(width, 1e-300)
    top, finest = math.floor(math.log10(H)) + 1, math.floor(math.log10(w / RIM_ROUND_CHANCE))
    decimal = [10.0 ** e for e in range(top, finest - 2, -1)]
    # (from one decade more: every 2^-j x 10^m up to the value, so 0.0625 in is 1/16 itself, one digit, and not ten
    # steps of 0.00625; the same results on the 214 clusters either way)
    family = [2.0 ** -j * 10.0 ** m for m in range(top + 1, finest - 2, -1) for j in range(1, len(INCH_FRACTIONS) + 1)]
    luck = 0.0
    for s in sorted(set(decimal) | set(family), reverse=True):
        luck = max(width, 0.0) / s + (0.0 if alone else luck)
        if luck > RIM_ROUND_CHANCE:
            return None
        nice = float(f"{round(S / s) * s:.12g}")
        if nice > 0 and L <= nice <= H:
            return nice * div / mul, s, nice
    return None


def _digits(step, value):
    """Whole significant digits of a value picked on a step (0.5 on 0.1: 1; 1.5875 on 0.0001: 5; 3/16 on 1/16: 1)."""
    return math.floor(math.log10(value / step) + 1e-9) + 1


def _bridge_readings(INCH):
    """The two other readings of a cluster: (name, mul, div, inch fractions, unit)."""
    return (("mm, the file being in inches", INCH, 1.0, False, "mm"),
            ("inches, the file being in mm", 1.0, INCH, True, "in"))


def _bridge_rows(clusters, INCH):
    """DESIGN_RIM_BRIDGED, the "bridged units" rule (2026-12-06).
    An STL carries no unit. Each cluster's certified interval is read three ways: the file's own digits (the sigfig pick
    already made), the file in inches of a mm design (x 25.4, digits), and the file in mm of an inch design (/ 25.4,
    digits and whole inch fractions at every decimal scale, _reading_pick). (Fractions of the file's own numbers were
    measured too and left out: they changed no result on the 214 clusters below, cost the per-file vote a false 6.125,
    and found spurious halves and quarters in a x10 copy.) A reading WITNESSES its system at a cluster when it reads there
    with fewer whole significant digits than the file's own numbers need (own's pick's digits, or with no own pick one
    more than its finest gate-admitted place gives). Whole digits, not a margin: the worm's two radii read 6 digits in an
    inch reading where their own numbers need 6 (at the edge of the gate); a decimal margin of 0 let them witness each
    other. This is a cluster's EVIDENCE, the same whichever body or file it is weighed with: per cluster (digits its own
    numbers need, [per reading (value in the file's numbers, digits, shortness in decades, step, value in the reading's
    unit) or None]). Plain numbers, so it pickles to another process (a split 3MF's parts, merged._convert_parts).
    DESIGN_INCH_NEAR: a cluster with a round value of its own has a third pick, the inch reading's with each step gated
    alone, and behind it its own value and the radius measured, for _bridge_decide. The third pick is no evidence: it
    witnesses nothing."""
    rows = []
    for c in clusters:
        lo, hi, start = c["lo"], c["hi"], c["start"]
        if c.get("own_step"):
            need = _digits(c["own_step"], c["target"])
        else:
            e = math.ceil(math.log10(max(hi - lo, 1e-300) / RIM_ROUND_CHANCE) - 1e-12)
            need = math.floor(math.log10(start)) - e + 2
        picks = []
        for _, mul, div, fr, _ in _bridge_readings(INCH):
            p = _reading_pick(lo, hi, start, mul, div, fr)
            picks.append(None if p is None else (p[0], _digits(p[1], p[2]), math.log10(p[1] / p[2]), p[1], p[2]))
        if INCH_NEAR and c.get("own_step"):
            p = _reading_pick(lo, hi, start, *_bridge_readings(INCH)[1][1:4], alone=True)
            picks.append(None if p is None else (p[0], _digits(p[1], p[2]), math.log10(p[1] / p[2]), p[1], p[2]))
            rows.append((need, picks, (c["target"], start)))
        else:
            rows.append((need, picks))
    return rows


SAME_VALUE = 1e-7       # of the value: two readings this close are one value, written in two systems (25.4 is 1 in)
READINGS = 2            # the other readings of a cluster (_bridge_readings); a pick behind them is the inch reading's, weighed and no witness


def _bridge_reading(r):
    """Which of _bridge_readings a pick belongs to: the third (DESIGN_INCH_NEAR) is the inch reading's too."""
    return min(r, READINGS - 1)


def _bridge_witnesses(evidence):
    """Per reading, the file's witnesses: {value in the reading's unit: (label, value in the file's numbers, step)}, over
    every entry of the evidence [(label, rows)] (the file's bodies, a split 3MF's other parts, in that order; the first
    entry naming a value keeps it). Keyed by value, so copies of one part (six of one screw) are one witness, not six."""
    wit = None
    for label, rows in evidence:
        for need, picks, *_ in rows:
            if wit is None:
                wit = [{} for _ in picks[:READINGS]]
            for r, p in enumerate(picks[:READINGS]):
                if p is not None and p[1] < need:
                    wit[r].setdefault(p[4], (label, p[0], p[3]))
    return wit or [{}, {}]


def _bridge_decide(rows, wit):
    """Per cluster, the reading it takes (an index into _bridge_readings) or None: a reading with no more digits than the
    file's own numbers need, witnessed by at least one value other than the cluster's own (another cluster of this body,
    or of another body or part of the file); among several, the shortest. So a mixed design (inch stock, metric holes)
    keeps both, and one bridged hit alone changes nothing. A pure function of the evidence: the same answer whatever
    order the bodies or parts were read in.
    DESIGN_INCH_NEAR: where the file's own numbers are round too, and the other reading's value (the inch reading's with
    each step gated alone) is another one, the two are weighed: the one nearer the radius measured. A radius measured on
    dozens of corners lies within a hundredth of its interval of the designer's: 00003044's four rounds of 0.187 in,
    4.7498, are measured 4.7497989 and were saved as 4.75."""
    def shortest(need, picks, asked):
        best = None
        for r in asked:
            p = picks[r]
            if p is None or p[1] > need or not (set(wit[_bridge_reading(r)]) - {p[4]}):
                continue
            if best is None or p[2] > picks[best][2]:
                best = r
        return best
    out = []
    for need, picks, *weighed in rows:
        best = shortest(need, picks, range(len(picks[:READINGS])))
        if weighed:
            own, start = weighed[0]
            r = shortest(need, picks, (0, READINGS))
            if r is not None and abs(picks[r][0] - own) > SAME_VALUE * own:
                best = r if abs(picks[r][0] - start) < abs(own - start) else None
        out.append(best)
    return out


def _bridge_apply(clusters, rows, evidence, label, INCH):
    """The rule applied to one body's clusters (rows: their _bridge_rows) with the file's evidence [(label, rows)], this
    body's own included under `label`. Measured offline on 214 clusters (69 from mm designs; 145 from 20 ABC inch and
    mixed designs, truth their designer STEPs; one body each): mm parts losing a value 0,
    inch exports of mm parts losing their mm value 0, inch designs as mm exports 3 (an isolated 1.35 in in a mm file
    and a lone 0.3967 in, refused; a false 4-digit pick the base makes today), as inch exports 0. The log names the
    witnesses (another body's or part's by its label) when the rule changes a value."""
    readings = _bridge_readings(INCH)
    wit = _bridge_witnesses(evidence)
    told = []
    for c, (need, picks, *_), r in zip(clusters, rows, _bridge_decide(rows, wit)):
        if r is None or picks[r][0] == c["target"]:
            continue
        p = picks[r]
        told.append((_bridge_reading(r), c["target"], p))
        c["target"], c["bridged"] = p[0], True
    if not told:
        return

    def show(value, step, unit):
        # (a whole number of the finest fraction, 1/64 in, as a drawing writes it, 1 5/8 in, whatever step found it;
        # else the digits; this only words the log)
        den = round(1 / INCH_FRACTIONS[-1])
        n = round(value * den)
        if unit == "in" and n and abs(value * den - n) <= 1e-9 * value * den:
            g = math.gcd(n, den)
            whole, rest = divmod(n // g, den // g)
            frac = f"{rest}/{den // g}" if rest else ""
            return (f"{whole} {frac}".strip() if whole else frac) + " in"
        return f"{value:g} {unit}"
    for r in sorted({t[0] for t in told}):
        name, _, _, _, unit = readings[r]
        seen = sorted(wit[r].items(), key=lambda kv: (kv[1][0] != label, kv[0]))[:4]
        wits = ", ".join((f"{lab}: " if lab != label else "") + f"{fv:g} = {show(v, step, unit)}"
                         for v, (lab, fv, step) in seen)
        took = "; ".join(f"{old:g} read as {show(p[4], p[3], unit)}" for rr, old, p in told if rr == r)
        print(f"  exact rims, bridged units: this file's radii also read short in {name} "
              f"({wits}); so {took}", flush=True)


def _rim_groups(radii, rims, round_unit, roundness, INCH, rounded_out=None):
    """DESIGN_EXACT_RIMS: snap's radius groups and their targets. radii: sorted [(fitted radius, feature)]; rims:
    feature -> (rim radius, bound). Members with an exact rim group by their bounds (a cluster grows while the next rim's
    interval meets every member's). A cluster takes the roundest value inside the common interval: the designers' grid
    (merged._round_radii's DESIGN_ROUND_GRID, 0.001 mm) by decimal levels, roundest first (with round_unit, snap's own
    steps in that unit), on a level of step s only where the interval is no wider than RIM_ROUND_CHANCE x s, so that a
    non-round radius's interval rarely holds one by luck. Else it takes the best-bounded rim's value (or the middle of the
    common interval when that lies outside it).
    Why the interval and not a point goes to the rounding (2026-12-05, the guard set): the best rim of a guard's r 0.5
    read 0.4999891 +- 1.7e-4, which lies 1.1e-5 off, just past _round_radii's fixed near tier, so 0.5 was lost there (and
    1.6 on another guard); the old area-weighted mean happened to fall inside it. Why the cap: without it, a
    real-world part's wide intervals (2.6e-3 to 1e-2 mm) took 33.34 for the designer's 33.3389457, a short arc's took
    0.374 for 0.3740446. Every right round measured had width / s <= 0.022, every invented one >= 0.24
. The file can't tell a value from a round one inside a narrow interval
    (0.997 for the designer's 0.997002, width 8e-6): the rounder is taken there, as the old rule did.
    Members without a rim keep the old rule among themselves (consecutive radii within 2e-3 of the radius: nothing
    measured replaces it for them), and one whose fitted radius lies within that same share of a rim cluster's value
    takes that value (equal radii across kinds stay equal). Returns [(target, [(radius, feature)])]; snap's corner test
    decides each change as before.
    A cluster that takes no round value and whose interval is wider than the old rule's own share (2e-3 of its value)
    goes back to the old rule, with its members as if rimless: its best rim is then a point anywhere in a band the old
    rule already calls one radius, and no better evidence than the members' fits. Measured (the
    plate-rims gate): test part 15's 50 bores of the designer's 26.0 are short arcs, each bound 0.13 mm with the honest
    u; their common interval was 0.21 wide, no level resolved it, and the best rim's 25.968 was the target, while their
    fits all read 25.999997822 (snap's corner test passed the change on 3-facet faces; only their rebuild refused it).
    The test uses no rounding level, so a ladder without a fixed end (significant figures) changes nothing here. Of the
    recorded clusters of 15 real-world parts it takes one, whose best rim is the old value.

    DESIGN_RIM_BRIDGED: with the file's evidence, snap_set calls the halves (_rim_clusters, _bridge_apply, _rim_finish)
    itself; this composite weighs one call's clusters alone (the tools and tests that call it)."""
    clusters = _rim_clusters(radii, rims, round_unit, roundness, INCH)
    if _bridging(round_unit) and clusters:
        rows = _bridge_rows(clusters, INCH)
        _bridge_apply(clusters, rows, [("", rows)], "", INCH)
    return _rim_finish(radii, rims, clusters, rounded_out)


def _bridging(round_unit):
    """Does the bridged-units rule run for a snap() with this round_unit? (both switches on, and no unit known)"""
    return RIM_BRIDGED and RIM_SIGFIG and not round_unit


def _rim_clusters(radii, rims, round_unit, roundness, INCH):
    """_rim_groups' first half: the clusters by their rims' bounds, each with the file's own pick made (c["target"],
    c["own_step"], c["start"], c["lo"], c["hi"], c["group"]); nothing bridged, no rimless member joined yet."""
    grid = float(__import__("os").environ.get("DESIGN_ROUND_GRID", "0.001"))
    decimal = [10.0 ** -k for k in range(0, 13) if 10.0 ** -k >= grid * (1 - 1e-9)]
    clusters, cur = [], None
    for k, (v, b) in sorted(rims.items(), key=lambda kv: kv[1][0]):
        if cur is not None and v - b <= cur["hi"] and v + b >= cur["lo"]:
            cur["lo"], cur["hi"] = max(cur["lo"], v - b), min(cur["hi"], v + b)
            cur["members"].append((v, b, k))
            continue
        cur = {"lo": v - b, "hi": v + b, "members": [(v, b, k)]}
        clusters.append(cur)
    fitted = dict((k, r) for r, k in radii)
    for c in clusters:
        v, b, _ = min(c["members"], key=lambda m: m[1])
        target = v if c["lo"] <= v <= c["hi"] else (c["lo"] + c["hi"]) / 2
        c["start"], c["own_step"] = target, None
        sigfig = RIM_SIGFIG and not round_unit
        if round_unit:
            scale = INCH if round_unit == "inch" else 1.0
            levels = [s * scale for s in ((1 / 16, 0.05, 1 / 64, 0.01) if round_unit == "inch" else (0.5, 0.1))]
        elif sigfig:
            levels = _sigfig_steps(c["lo"], c["hi"])
        else:
            levels = decimal
        rounded = False
        for step in levels:
            if c["hi"] - c["lo"] > RIM_ROUND_CHANCE * step:
                continue                     # (the interval doesn't resolve this level: a round value inside it says nothing)
            nice = float(f"{round(target / step) * step:.12g}") if sigfig else round(round(target / step) * step, 12)
            if nice > 0 and c["lo"] <= nice <= c["hi"] and (not round_unit or roundness(nice, round_unit)):
                target, c["own_step"] = nice, step
                break
        c["target"] = target
        c["group"] = [(fitted[k], k) for _, _, k in c["members"]]
    return clusters


def _rim_finish(radii, rims, clusters, rounded_out=None):
    """_rim_groups' second half: members without a rim join the cluster whose (final) target is nearest, within the
    old 2e-3 share, else group among themselves as before. Returns ([(target, [(radius, feature)])], groups)."""
    # (the plate-rims hand-back, after any bridged pick: a cluster with no round value of its own nor a bridged one,
    # whose interval is wider than the old rule's own share, goes back to the old rule with its members as if rimless)
    for c in clusters:
        rounded = c.get("own_step") is not None or c.get("bridged", False)
        c["rounded"] = rounded                     # (SNAP_NO_WORSE reads it: an own round pick or a bridged one)
        c["back"] = not rounded and c["hi"] - c["lo"] > 2e-3 * c["target"]
    back = {k for c in clusters if c["back"] for _, _, k in c["members"]}
    clusters = [c for c in clusters if not c["back"]]
    rimless = [(r, k) for r, k in radii if k not in rims or k in back]
    groups, current = [], []
    for r, k in rimless:
        near = [c for c in clusters if abs(r - c["target"]) <= 2e-3 * max(r, c["target"])]
        if near:
            min(near, key=lambda c: abs(r - c["target"]))["group"].append((r, k))
            continue
        if current and r - current[-1][0] > 2e-3 * r:
            groups.append(current)
            current = []
        current.append((r, k))
    if current:
        groups.append(current)
    out = [(c["target"], c["group"]) for c in clusters]
    if rounded_out is not None:
        rounded_out.extend(c["rounded"] for c in clusters)      # (SNAP_NO_WORSE: which targets are rounded values)
    return out, groups


def _rebuilt(mesh, feature, model):
    """The feature on a new surface, if that surface still explains its facets."""
    global _loose
    for loose in (False, True):
        _loose = loose
        try:
            f = _feature(mesh, model, feature.facets, feature.convex)
        finally:
            _loose = False
        if f is not None:
            return f
    return None


def half_rings(mesh, feature):
    """A patch that runs all the way round its axis but is cut to shape (its outline
    wraps the surface's seam) as two half rings on the same surface, or None."""
    model = feature.model
    if feature.kind != "trimmed" or not isinstance(model, Revolved) or feature.span < TWO_PI:
        return None
    centres = np.array([mesh.pts[np.unique(mesh.fverts[f])].mean(axis=0) for f in feature.facets])
    u = model.angle(model.local(centres)[2])
    global _loose, _anchored
    out = []
    for side in (np.cos(u) >= 0, np.cos(u) < 0):
        _loose, _anchored = True, True     # the whole ring has already passed the checks
        try:
            half = _feature(mesh, model, feature.facets[side], feature.convex) if side.any() else None
        finally:
            _loose, _anchored = False, False
        if half is None:
            return None
        out.append(half)
    return out


def _prism_pass(mesh, regions, claimed):
    """prism.read on this mesh, its stated arcs made features: a cylinder along the prism's direction through the arc's
    centre, on the facets wholly made of that arc's wall triangles and still free. Nothing when the part isn't one
    prism (the reading says why)."""
    from . import prism
    try:
        size = float(np.linalg.norm(mesh.pts.max(0) - mesh.pts.min(0)))
        taken = np.concatenate([mesh.ftris[f] for f in claimed]) if claimed else None
        # (tol: MMM's cad tolerance at the default quality, pipeline.auto_tolerance; it only caps tau)
        got = prism.read(mesh.pts, mesh.tris, 5e-4 * size * (1.4 - 0.6 * 0.7), _mesh_tol + mesh.noise,
                         groups=mesh.ftris, taken=taken)
    except Exception as e:
        faults.caught(e)
        print(f"  extrusion reading didn't work ({type(e).__name__}: {e}); surfaces are looked for as usual", flush=True)
        return []
    if got.refused:
        print(f"  no extrusion read: {got.refused}", flush=True)
        return []
    owner = {}
    for region in regions:
        for k, f in enumerate(region.facets):
            owner[int(f)] = (region, k)
    out = []
    for a in got.arcs:
        if not len(a.tris):
            continue
        mine = np.zeros(len(mesh.tris), bool)
        mine[a.tris] = True
        fids = [int(f) for f in np.unique(mesh.facet_of[a.tris])
                if mine[mesh.ftris[f]].all() and int(f) in owner and owner[int(f)][0].free[owner[int(f)][1]]]
        if not fids:
            continue
        feature = _feature(mesh, Revolved(a.axis, got.d, line=(a.radius, 0.0)), fids, a.convex)
        if feature is None:
            continue
        feature.__dict__["rolled"] = True       # (sure of its surface: see _merge_same_surface)
        feature.__dict__["prism"] = True
        for f in fids:
            region, k = owner[f]
            region.free[k] = False
        out.append(feature)
    print(f"  extrusion along ({got.d[0]:.4f}, {got.d[1]:.4f}, {got.d[2]:.4f}): {len(got.levels)} cap levels, "
          f"{sum(got.stated)} of {len(got.loops)} outline loops stated, {len(out)} curved walls taken as cylinders",
          flush=True)
    return out


_bridge_prior = []   # (DESIGN_RIM_BRIDGED) evidence handed in from outside this file's bodies: [(label, rows)] of a split 3MF's other parts (merged._convert_parts, bridge_hand)
_bridge_seen = []    # (DESIGN_RIM_BRIDGED) every body whose radii were set in this process since the last bridge_take: [(label, rows, its own targets, the targets set)]
_bridge_recording = False   # (DESIGN_RIM_BRIDGED) record into _bridge_seen: only while a split 3MF's part is converted (bridge_hand)


def bridge_hand(prior):
    """A split 3MF's part is converted with the evidence of the file's other parts known so far. Clears

    what this process has seen and records from now on; None: nothing handed, nothing recorded (after the part)."""
    global _bridge_prior, _bridge_recording
    _bridge_prior = list(prior or [])
    _bridge_recording = prior is not None
    _bridge_seen.clear()


def bridge_take():
    """What the bodies this process set since bridge_hand weighed and decided: [(label, rows, own targets, targets
    set)], for the part's result. The parent weighs every part's rows at the end and converts again a part whose
    targets the whole file's evidence would change (bridge_changes)."""
    out = list(_bridge_seen)
    _bridge_seen.clear()
    return out


def file_evidence(states, labels):
    """The file's evidence for the bridged-units rule, gathered from every body BEFORE any body's radii are set (one part drawn in inches makes it likely that others of its project are): the
     parts handed in (bridge_hand) and then
    each body's clusters, labelled. None when the rule is off. The rims are read in snap_read anyway, every body's
    front end has run by then, so gathering costs nothing more (a 6-body 3MF: 166 rims read in 0.49 s of a 996 s
    conversion)."""
    if not any(st.rows is not None for st in states):
        return None
    own = [(label, st.rows) for st, label in zip(states, labels) if st.rows is not None]
    return bridge_prior() + own


def bridge_prior():
    """The evidence from outside the bodies being weighed: the split 3MF's other parts (bridge_hand), and what an earlier
    go at this part found too late for its own use (restart.py, the need "evidence")."""
    return list(_bridge_prior) + list(restart.asked("evidence") or [])


def bridge_late():
    """After a body's radii were read later than others of its part (merged.later): would its evidence have changed what
    those were made with? The words for the user if so, and every body's evidence, for a run started again; else None."""
    if not _bridge_recording or len(_bridge_seen) < 2:
        return None
    rows = [(label, r) for label, r, _, _ in _bridge_seen]
    changed, why = bridge_changes(list(_bridge_seen), bridge_prior() + rows)
    if not changed:
        return None
    unit = "inches" if any(name.startswith("inches") for name in why) else "mm"
    names = [c for c in changed if c]
    return (f"The features found late in {_bridge_seen[-1][0] or 'one body'} show this file's radii in {unit}, which changes "
            f"radii already used in {' and '.join(names) if names else 'another body'}"), rows


def bridge_changes(entries, evidence):
    """For a split 3MF's part, from what its bodies decided (bridge_take's entries) and the whole file's evidence
    [(label, rows)]: (labels of its bodies whose targets that evidence would change, {reading's name: labels of the
    evidence's witnesses for it}). Empty when the part already decided as the whole file would."""
    from .sizing import INCH
    wit = _bridge_witnesses(evidence)
    changed, why = [], {}
    for label, rows, own, final in entries:
        dec = _bridge_decide(rows, wit)
        new = [rows[i][1][r][0] if r is not None else own[i] for i, r in enumerate(dec)]
        if new != list(final):
            changed.append(label)
            for i, r in enumerate(dec):
                if new[i] != final[i] and r is not None:
                    why.setdefault(_bridge_readings(INCH)[_bridge_reading(r)][0], set()).update(
                        lab for v, (lab, _, _) in wit[_bridge_reading(r)].items() if v != rows[i][1][r][4])    # (its own value apart)
    return changed, why


def bridge_shown(evidence):
    """What the evidence [(label, rows)] of a split 3MF's parts done so far already shows of the unit the file was drawn
    in, for a line to the user (merged._units_said): (the unit, up to two of the values that show it, in words), or None.
    Only where the rule itself takes that reading for at least one radius (_bridge_decide), so the line never says more
    than the rule acts on. Of two readings, the one taken for more radii."""
    from .sizing import INCH
    wit = _bridge_witnesses(evidence)
    taken = [_bridge_reading(r) for _, rows in evidence for r in _bridge_decide(rows, wit) if r is not None]
    if not taken:
        return None
    r = max(sorted(set(taken)), key=taken.count)
    name, _, _, _, unit = _bridge_readings(INCH)[r]
    seen = sorted(wit[r].items(), key=lambda kv: (_digits(kv[1][2], kv[0]), kv[0]))[:2]
    return name.split(",")[0], ", ".join(f"{fv:g} = {v:g} {unit}" for v, (_, fv, _) in seen)


def snap(mesh, features, round_unit=None, evidence=None, label=""):
    """Design intent: equal radii made exactly equal, near-axis-aligned axes made exact,
    and (with round_unit "mm" or "inch") radii set to round values. Each change is kept
    only if the patch's mesh corners still lie on the surface; otherwise it is undone.
    One body alone: snap_read then snap_set. evidence: the file's other bodies' (a body read later than the others,
    merged.later), this body's own added under label."""
    st = snap_read(mesh, features, round_unit)
    ev = None
    if st.rows is not None:
        ev = list(evidence or []) + (bridge_prior() if evidence is None else []) + [(label, st.rows)]
    return snap_set(st, ev, label)


def _snap_better(model, own, P):
    """(SNAP_NO_WORSE) The round value's surface lies strictly nearer the corners, worst point, than the member's
    own: a band whose fit is already looser than 2 tol is not refused a value that explains it better. Only for a
    rim cluster's rounded value (its rims' interval resolved that level); a tie keeps the unrounded surface."""
    return model is not None and np.abs(model.signed(P)).max() < np.abs(own.signed(P)).max()


def snap_read(mesh, features, round_unit=None):
    """snap's first half, for one body: axes made exact, then (DESIGN_EXACT_RIMS) each cylinder's exact rim read and
    the rims clustered with the file's own picks, and (DESIGN_RIM_BRIDGED) the clusters' evidence. Nothing is set from
    the radii yet, so the evidence of every body of the file can be weighed first (file_evidence)."""
    from .sizing import roundness, INCH
    tol = 2 * _tol()
    points = [mesh.pts[_uniq(np.concatenate([mesh.fverts[f] for f in x.facets]))] for x in features]
    changed = 0

    def fits(model, P):
        return model is not None and np.abs(model.signed(P)).max() <= tol

    # axes within a hair of X, Y or Z become exactly X, Y or Z
    for k, f in enumerate(features):
        m = f.model
        if not isinstance(m, Revolved):
            continue
        axis = np.eye(3)[np.argmax(np.abs(m.d))] * np.sign(m.d[np.argmax(np.abs(m.d))])
        if abs(m.d @ axis) >= 1 - 1e-12 or abs(m.d @ axis) < math.cos(math.radians(0.1)):
            continue
        if m.line and m.line[1] == 0:
            new = _cylinder(axis, points[k])
            new = _with_radius(new, points[k], m.line[0]) if new else None
        else:
            new = Revolved(m.a, axis, line=m.line, circle=m.circle)
        if fits(new, points[k]):
            g = _rebuilt(mesh, f, new)
            if g:
                features[k], changed = g, changed + 1

    # radii: group equal ones, then optionally round the group's value
    radii = [(k, _radius(f.model)) for k, f in enumerate(features)]
    radii = sorted([(r, k) for k, r in radii if r], key=lambda x: x[0])
    st = SimpleNamespace(mesh=mesh, features=features, round_unit=round_unit, points=points, fits=fits,
                         changed=changed, radii=radii, rims=None, clusters=None, rows=None)
    if EXACT_RIMS:
        rims, owner = {}, {int(x): i for i, f in enumerate(features) for x in f.facets}
        for r, k in radii:
            m = features[k].model
            if isinstance(m, Revolved) and m.line and m.line[1] == 0:
                got = _exact_rim(mesh, features[k], points[k], fits, owner)
                if got:
                    rims[k] = got
        st.rims = rims
        st.clusters = _rim_clusters(radii, rims, round_unit, roundness, INCH)
        if _bridging(round_unit) and st.clusters:
            st.rows = _bridge_rows(st.clusters, INCH)
    return st


def snap_set(st, evidence=None, label=""):
    """snap's second half, for one body read by snap_read: (DESIGN_RIM_BRIDGED) the bridged rule weighed with the
    file's evidence (None: this body's own alone), then the radii set and leftover facets absorbed. Returns the number
    of features changed, the axes' included."""
    from .sizing import roundness, INCH
    mesh, features, points, fits, round_unit = st.mesh, st.features, st.points, st.fits, st.round_unit
    changed = st.changed
    radii = st.radii
    if EXACT_RIMS:
        if st.rows is not None:
            own = [c["target"] for c in st.clusters]
            _bridge_apply(st.clusters, st.rows, evidence if evidence is not None else [(label, st.rows)], label, INCH)
            if _bridge_recording:
                _bridge_seen.append((label, st.rows, own, [c["target"] for c in st.clusters]))
        flags = []
        fixed, groups = _rim_finish(radii, st.rims, st.clusters, flags)
        for (target, group), rounded in zip(fixed, flags):
            for r, k in group:
                if r == target:
                    continue
                new = _with_radius(features[k].model, points[k], target)
                if fits(new, points[k]) or (SNAP_NO_WORSE and rounded and _snap_better(new, features[k].model, points[k])):
                    g = _rebuilt(mesh, features[k], new)
                    if g:
                        features[k], changed = g, changed + 1
    else:
        groups, current = [], []
        for r, k in radii:
            if current and r - current[-1][0] > 2e-3 * r:
                groups.append(current)
                current = []
            current.append((r, k))
        if current:
            groups.append(current)
    for group in groups:
        weights = np.array([mesh.farea[features[k].facets].sum() for _, k in group])
        target = float(np.average([r for r, _ in group], weights=weights))
        if round_unit:
            scale = INCH if round_unit == "inch" else 1.0
            for step in ((1 / 16, 0.05, 1 / 64, 0.01) if round_unit == "inch" else (0.5, 0.1)):
                nice = round(target / scale / step) * step * scale
                if nice > 0 and roundness(nice, round_unit) and abs(nice - target) <= 2e-3 * target:
                    target = nice
                    break
        for r, k in group:
            if r == target:
                continue
            new = _with_radius(features[k].model, points[k], target)
            if fits(new, points[k]):
                g = _rebuilt(mesh, features[k], new)
                if g:
                    features[k], changed = g, changed + 1
    # (now the surfaces are final, leftover facets lying on them can join them)
    _absorb_straddlers(mesh, features)
    return changed


def _strip_of(model, other):
    """Is `other` nearly the surface `model` is: both cylinders (or both tori) round axes
    within SAME_TILT_DEG of each other, their radii within SAME_SHARE; or both spheres,
    radii within SAME_SHARE and centres that near?"""
    if isinstance(model, Sphere) and isinstance(other, Sphere):
        return (abs(model.r - other.r) <= SAME_SHARE * model.r
                and np.linalg.norm(model.c - other.c) <= SAME_SHARE * model.r)
    if not (isinstance(model, Revolved) and isinstance(other, Revolved)):
        return False
    if abs(model.d @ other.d) < math.cos(math.radians(SAME_TILT_DEG)):
        return False
    if model.line and other.line and model.line[1] == 0 and other.line[1] == 0:
        return abs(model.line[0] - other.line[0]) <= SAME_SHARE * model.line[0]
    if model.circle and other.circle:
        return (abs(model.circle[2] - other.circle[2]) <= SAME_SHARE * model.circle[2]
                and abs(model.circle[0] - other.circle[0]) <= SAME_SHARE * max(model.circle[0], model.circle[2]))
    return False


def _holds(mesh, model, facets, tol, convex):
    """Do these facets' corners all lie within tol of the model's surface, each facet
    facing along it (within NORMAL_DEG) the way a patch of it that is convex (or not) does?"""
    P = mesh.pts[_uniq(np.concatenate([mesh.fverts[f] for f in facets]))]
    if np.abs(model.signed(P)).max() > tol:
        return False
    facing = np.einsum("ij,ij->i", mesh.fn[facets], model.normal(mesh.fcent[facets]))
    return bool(((facing if convex else -facing) >= math.cos(math.radians(NORMAL_DEG))).all())


def _described(mesh, model, fids, convex, rim=None):
    """_feature, else the same with its outline rules waived: for a patch whose surface
    is pinned down already (taking in its neighbours: see _merge_same_surface)."""
    global _loose, _anchored
    got = _feature(mesh, model, fids, convex, rim)
    if got is None:
        _loose, _anchored = True, True
        try:
            got = _feature(mesh, model, fids, convex, rim)
        finally:
            _loose, _anchored = False, False
    return got


def carve_exact(mesh, feature, points, reach):
    """A big cylinder, cone, torus or sphere patch blamed for trouble at these points less
    its facets within reach of them (left flat): [the patch], or None if it is small, or
    would lose half of itself. A bore cut across by another failed only where the slot's
    edge, both bores and the fillets between them met in a few small blends, and dropped
    whole its 232 facets went back to triangles."""
    if (points is None or not len(points) or len(feature.facets) < EXACT_CARVE_MIN
            or not isinstance(feature.model, (Revolved, Sphere))):
        return None
    from scipy.spatial import cKDTree
    facets = feature.facets
    size = np.array([np.linalg.norm(mesh.pts[mesh.fverts[a]] - mesh.fcent[a], axis=1).max() for a in facets])
    d, _ = cKDTree(np.asarray(points, float)).query(mesh.fcent[facets])
    keep = facets[d > reach + size]
    if len(keep) == len(facets) or len(keep) < len(facets) / 2:
        return None
    got = _described(mesh, feature.model, keep, feature.convex)
    return None if got is None else [got]


def _fill_pinholes(mesh, features):
    """Hand each small group of facets no patch has (PINHOLE_FACETS at most) that only one
    patch borders smoothly, every corner of it a corner of that patch and its middle as
    near the surface as the patch's own facets, to the patch. Triangles left out of a
    coarse fillet where it ends at a corner ball (a fan round one corner, alternately the
    fillet's and nobody's) pinched its outline into loops touching at that corner, and
    such a face wouldn't cut, nor would a blend over it fill (a comb's prong tips: four
    fillets of 97 facets went back to triangles, 1,064 -> 839 faces)."""
    owner = np.full(len(mesh.farea), -1)
    for k, f in enumerate(features):
        owner[f.facets] = k
    corners = [None] * len(features)
    grown = {}
    seen = set()
    for g0 in np.nonzero(owner < 0)[0].tolist():
        if g0 in seen:
            continue
        group, stack, around = [], [g0], set()
        seen.add(g0)
        while stack and len(group) <= PINHOLE_FACETS:
            g = stack.pop()
            group.append(g)
            for h in mesh.nbrs[g]:
                h = int(h)
                if owner[h] >= 0:
                    around.add(int(owner[h]))
                elif h not in seen:
                    seen.add(h)
                    stack.append(h)
        if stack or len(group) > PINHOLE_FACETS or len(around) != 1:
            continue
        k = around.pop()
        if corners[k] is None:
            corners[k] = set(np.concatenate([mesh.fverts[a] for a in features[k].facets]).tolist())
        f = features[k]
        if (all(set(mesh.fverts[g].tolist()) <= corners[k] for g in group)
                and np.abs(f.model.signed(mesh.fcent[group])).max() <= max(f.worst, _tol(f.model))):
            grown.setdefault(k, []).extend(group)
    for k, extra in grown.items():
        f = features[k]
        wider = _described(mesh, f.model, np.r_[f.facets, extra], f.convex)
        if wider is not None:
            features[k] = wider
    return features


def _sure(f):
    """Is the patch sure of its surface: found over SAME_FACETS facets, or a fillet rolled
    between two flat faces (fillets.py: the faces pin it down, however few its strips; a
    box's r 4 bottom fillet, 23 strips running its length, had the slivers along the
    bottom face fitted on their own as r 4.067)?"""
    return len(f.facets) >= SAME_FACETS or bool(f.__dict__.get("rolled"))


MERGE_OUTLINE = os.environ.get("EFF_MERGE_OUTLINE", "0") == "1"    # speed only (2026-12-30, standing on): see _Outlines
OUTLINE_FACETS = 500        # facets in the two patches together from which on that wins (on a housing of 245,000 triangles they are thousands; below, counting is as quick)


class _Outlines:
    """(EFF_MERGE_OUTLINE) The outline edges of the patches being joined, each patch's kept: a hole in eighty pieces was counted out from all its
    triangles at every joining, twice, and the time of _merge_same_surface went with the pieces times the triangles.

    Where every edge of the mesh has two triangles at most, an edge on the outline of the two patches together is on the outline of just one of
    them; elsewhere, or where the two share a facet, None is said, and the edges are counted as before. An edge goes by one number, as in _edge_counts, and in
    its order."""

    def __init__(self, mesh):
        self.mesh, self.kept = mesh, {}
        self.m = np.int64(len(mesh.pts)) + 1
        self.plain = None       # whether every edge of the mesh has two triangles at most, once asked

    def of(self, f):
        got = self.kept.get(id(f))
        if got is None:
            uniq, counts = _edge_counts(np.concatenate([self.mesh.tris[self.mesh.ftris[x]] for x in f.facets]), len(self.mesh.pts))
            rim = uniq[counts == 1].astype(np.int64)
            got = self.kept[id(f)] = f, rim[:, 0] * self.m + rim[:, 1]      # (the patch with it, so that its number stays its own)
        return got[1]

    def together(self, a, b):
        """The outline of patches a and b as one, as _edge_counts' rows; or None."""
        if self.plain is None:
            self.plain = bool(_edge_counts(self.mesh.tris, len(self.mesh.pts))[1].max(initial=0) <= 2)
        if not self.plain or np.intersect1d(a.facets, b.facets).size:
            return None
        keys = np.setxor1d(self.of(a), self.of(b), assume_unique=True)
        return np.stack([keys // self.m, keys % self.m], axis=1).astype(self.mesh.tris.dtype)

    def put(self, f, rim):
        """A joint patch's outline, known by now."""
        if rim is not None:
            self.kept[id(f)] = f, rim[:, 0].astype(np.int64) * self.m + rim[:, 1]


def _merge_same_surface(mesh, features):
    """Join neighbouring patches that lie on the same surface (a hole split in two by a
    seam in the mesh, say), so each becomes one face. Pairs are tried in order (each
    patch with those after it that share a corner, the first merge taking the first
    patch's place); pairs that touch are found through their corners, and a pair found
    not to merge is skipped from then on (its outcome depends only on the two features,
    the same objects until one merges): trying every pair again after every merge took
    the toolbox 214 s, now 7. After a merge the order goes on as if started over, which
    it once was: every pair before the merged patch has been refused already, so only
    the patches before it that touch it are tried with it (starting over and skipping
    the refused pairs took a 23,000-patch mesh 2 minutes of looking up corners)."""
    verts = [set(np.concatenate([mesh.fverts[f] for f in x.facets]).tolist()) for x in features]
    failed = set()      # (pairs refused a joint surface)
    refused = {}        # (id(a), id(b)) -> (a, b): pairs that didn't merge (kept alive, so ids stay theirs)
    users = {}          # corner -> ids of the features using it
    for x, vs in zip(features, verts):
        for v in vs:
            users.setdefault(v, set()).add(id(x))
    outlines = _Outlines(mesh) if MERGE_OUTLINE else None
    index = {id(x): k for k, x in enumerate(features)}     # (merged-away patches leave a None)
    features = list(features)

    def near(i, before):
        """Positions of the patches sharing a corner with patch i, after it or before it."""
        ids = set()
        for v in verts[i]:
            ids |= users[v]
        if before:
            return sorted(index[q] for q in ids if index.get(q, i) < i)
        return sorted(index[q] for q in ids if index.get(q, -1) > i)

    def merge(i, j):
        """Try patches i < j as one; if they merge, the joint patch takes i's place."""
        a, b = features[i], features[j]
        if (id(a), id(b)) in refused:
            return False
        # (one surface holding both is enough. And a cylinder found over
        # SAME_FACETS facets or more, sure of itself, takes in a strip beside it
        # fitted as nearly the same cylinder if its corners lie within SAME_TOL:
        # a bore cut across by another had the corners along the crossing up to
        # 12 um off, and held to the mesh tolerance came out as 44 strips, each a
        # cylinder 0.02-0.3 mm off over its narrow arc. Only such strips: taking
        # whatever lay that near cost the gutter mount 47 faces)
        holder = None
        for x, y in sorted(((a, b), (b, a)), key=lambda xy: -len(xy[0].facets)):
            if _sure(x) and _strip_of(x.model, y.model):
                ok = _holds(mesh, x.model, y.facets, max(SAME_TOL, _tol()), x.convex)
            else:
                ok = x.convex == y.convex and _holds(mesh, x.model, y.facets, _tol(), x.convex)
            if ok:
                holder = x
                break
        both = None
        if holder is not None:
            fids = np.concatenate([a.facets, b.facets])
            # (outline touching itself, e.g. equal holes crossing: no merge.) The
            # outline rules are waived for a sure holder, and for two pieces each
            # lying on the other's surface: each passed them alone. A box's 63 mm
            # r 2 bottom fillet came as 26 and 12 facets of one cylinder, their
            # long triangles interleaved, and together failed the outline rules;
            # the 12, touching one another only at corners, then couldn't be cut
            rim = outlines.together(a, b) if outlines is not None and len(fids) >= OUTLINE_FACETS else None
            if _simple_outline(mesh, fids, rim):
                other = b if holder is a else a
                sure = _sure(holder) or (
                    other.convex == holder.convex and _holds(mesh, other.model, holder.facets, _tol(), other.convex))
                both = (_described if sure else _feature)(mesh, holder.model, fids, holder.convex, rim)
                if both is not None and rim is not None:
                    outlines.put(both, rim)
            if both is not None:
                new_verts = verts[i] | verts[j]
        if both is None:
            # (neither holds the other, or one did but the pair failed the
            # outline rules on its surface: one surface fitted to both, if exact,
            # pins it down well enough to waive them)
            pair = (a.facets.tobytes(), b.facets.tobytes())
            if pair in failed:
                refused[id(a), id(b)] = (a, b)
                return False
            joint = _joint_surface(mesh, a, b)
            both = (_described(mesh, joint[0], joint[1], a.convex)
                    if joint is not None and _simple_outline(mesh, joint[1]) else None)
            if both is None:
                failed.add(pair)
                refused[id(a), id(b)] = (a, b)
                return False
            new_verts = set(np.concatenate([mesh.fverts[f] for f in both.facets]).tolist())
        # (both takes a's place, b goes)
        for v in verts[i]:
            users[v].discard(id(a))
        for v in verts[j]:
            users[v].discard(id(b))
        for v in new_verts:
            users.setdefault(v, set()).add(id(both))
        del index[id(a)], index[id(b)]
        index[id(both)] = i
        verts[i], verts[j] = new_verts, None
        features[i], features[j] = both, None
        return True

    i = 0
    while i < len(features):
        if features[i] is None:
            i += 1
            continue
        for j in near(i, False):
            if merge(i, j):
                # (started over, the order would come to this patch again only after
                # trying each patch before it that touches it with it, in order)
                k = 0
                while k is not None:
                    k = next((k for k in near(i, True) if merge(k, i)), None)
                    if k is not None:
                        i = k
                break
        else:
            i += 1
    return [x for x in features if x is not None]


def _joint_surface(mesh, a, b):
    """One cylinder or torus through every corner of two neighbouring pieces fitted
    as nearly the same surface (_strip_of), each corner within the mesh tolerance and each
    facet facing along it; else None. Pieces grown from narrow strips get their surface
    from those strips (a refit needs whole rings of corners round the axis), a few
    hundredths off over a short arc, and so don't lie on each other's: a 23 mm ramp
    whose sides flare (no two strip ends at one height) came out as five pieces, r 22.99
    to 23.07, where every corner lay within 0.0003 mm of the one true cylinder."""
    # (cylinders and tori only: over the small patches a sphere is found on, any radius
    # within a percent fits as well, and two such pieces of the solar bracket, r 9.09
    # and 9.19, joined as r 9.14 failed to build and took their neighbours with them)
    if (a.convex != b.convex or not isinstance(a.model, Revolved) or not isinstance(b.model, Revolved)
            or not _strip_of(a.model, b.model)):
        return None
    fids = np.concatenate([a.facets, b.facets])
    big = a if len(a.facets) >= len(b.facets) else b
    # (a piece fitted a little off can have taken in a facet or two of the round beside
    # it, which the true surface leaves out: those are left out and fitted afresh)
    stray = max(1, int(JOINT_STRAY * min(len(a.facets), len(b.facets))))

    def fit(facets):
        P = mesh.pts[_uniq(np.concatenate([mesh.fverts[f] for f in facets]))]
        model = _tube_fit(P, big.model)
        if model is None:
            return None, None
        off = np.array([np.abs(model.signed(mesh.pts[mesh.fverts[f]])).max() > _tol() for f in facets])
        return model, off

    model, off = fit(fids)
    if model is None or off.sum() > stray or not _strip_of(big.model, model):
        return None     # (over a short arc a far other radius fits too: 2.45 and 2.35 gave 1.52)
    keep = fids
    if off.any():
        keep = fids[~off]
        model, off = fit(keep)
        if model is None or off.any() or not _strip_of(big.model, model):
            return None
    if not _holds(mesh, model, keep, _tol(), a.convex):
        return None
    # (and it must reach at least a radius along or round its surface, or the corners
    # don't pin the radius down: specks of the latch's pocket corners, 0.13 mm of an
    # r 0.5 round, r 0.57 and 0.50, joined as r 0.49, and their faces left gaps)
    P = mesh.pts[_uniq(np.concatenate([mesh.fverts[f] for f in keep]))]
    rho, z, w = model.local(P)
    u = np.unwrap(np.sort(model.angle(w)))
    if model.line:
        reach, r = max(np.ptp(z), rho.mean() * min(np.ptp(u), TWO_PI)), model.line[0]
    else:
        rc, zc, r = model.circle
        tube = np.arctan2(z - zc, rho - rc)
        reach = max(rc * min(np.ptp(u), TWO_PI), r * np.ptp(np.unwrap(np.sort(tube))))
    if reach < r:
        return None
    return model, keep


def _file_limit(mesh):
    """How far a corner may stand off the surface it was drawn on by what the file states: eight of its floors, or the scatter of the mesh's own flat
    facets where that is more (precision.of_mesh). Kept with the mesh."""
    got = mesh.__dict__.get("file_limit")
    if got is None:
        from mmm import precision as _P
        p = _P.of_mesh(mesh.pts, mesh.tris, list(mesh.ftris), name="our mesh")
        got = mesh.__dict__["file_limit"] = max(p.limit_j(), p.limit_e_or_scatter())
    return got


def _inner_corners(mesh, f):
    """The corners inside a flat facet: on none of its border edges."""
    T = mesh.tris[mesh.ftris[f]]
    uniq, counts = _edge_counts(T, len(mesh.pts))
    return np.setdiff1d(np.unique(T), np.unique(uniq[counts == 1]))


def _drawn_flat(mesh, f):
    """The plane of a flat facet, (a point, its direction), if the mesh states it: it has FLAT_SPARE corners beyond the three a plane takes, and all of
    them lie on it within what the file states; or None."""
    P = mesh.pts[np.unique(mesh.fverts[f])]
    if len(P) < 3 + FLAT_SPARE:
        return None
    c = P.mean(axis=0)
    n = np.linalg.svd(P - c, full_matrices=False)[2][2]
    if float(np.abs((P - c) @ n).max()) > _file_limit(mesh):
        return None
    return c, (n if n @ mesh.fn[f] >= 0 else -n)


def _absorb_straddlers(mesh, features):
    """Hand each leftover facet that lies on a neighbouring patch's surface to it.

    Where a finely cut curve runs straight on into another (a bent pipe's crest where
    the straight run meets the bend) a long strip of one and a sliver of the other can
    be flat together to well under a micron, and are joined into one facet that neither
    patch can take. Left flat, such a facet is a hairline face between two curved ones
    that the sewing can't close; so is a needle-thin triangle whose normal kept it out
    of the patch. Their corners do lie on the surface beside them, within a
    few tolerances; the patch is described afresh with it and keeps it if that holds (the
    surface is already pinned down by the patch, so its outline rules are waived as for
    fillets). Runs once the surfaces are final (after snap)."""
    global _loose, _anchored
    owner = np.full(len(mesh.farea), -1)
    for k, f in enumerate(features):
        owner[f.facets] = k

    # (again while any join, but then only facets every corner of which is the patch's
    # already: a needle can have only leftovers beside it until they join their patch.
    # A 53 mm needle 0.006 mm wide between a wall and its r 1.5 fillet, whose two strips
    # beside it joined the fillet only after it was passed over, was left a face of its
    # own, and the fillet blamed for the gap at it. Needles at a fillet's end, where
    # another crosses it, joined on later passes too, ran it past its end and left a gap)
    # (a patch's corners as a set, kept for as long as the patch is the same: worked out
    # afresh for every leftover beside it, they made this quadratic on a fine mesh)
    corners = {}

    def corners_of(k):
        got = corners.get(k)
        if got is None or got[0] is not features[k]:
            got = corners[k] = (features[k], set(np.concatenate([mesh.fverts[a] for a in features[k].facets]).tolist()))
        return got[1]

    joined, again, kept = True, None, set()
    while joined:
        joined, again = False, again is not None
        for g in np.nonzero(owner < 0)[0]:
            V = mesh.pts[mesh.fverts[g]]
            # (a needle-thin facet's own normal means nothing, as in Region)
            needle = mesh.farea[g] < 0.05 * np.ptp(V, axis=0).max() ** 2
            if len(mesh.ftris[g]) < 2 and not needle:
                continue    # an ordinary curved facet the passes left: smooth blends see to those
            C = mesh.pts[mesh.tris[mesh.ftris[g]]]
            mids = np.r_[((C + C[:, [1, 2, 0]]) / 2).reshape(-1, 3), C.mean(axis=1)]
            for k in sorted({owner[h] for h in mesh.nbrs[g]} - {-1}):
                f = features[k]
                if not isinstance(f.model, (Revolved, Sphere)):
                    continue
                if np.abs(f.model.signed(V)).max() > STRADDLE_STEPS * _tol(f.model):
                    continue
                if STRADDLE_FILE:
                    # (a corner inside a flat facet is the facet's own: a chord of a curve has corners on its border only, and so has a facet that is a
                    # strip of one round and a sliver of the next. A flat 0.2 wide beside a cylinder of 5, its middle row of corners 0.001 off it, 16
                    # times what the file states, went to it and was taken for a row of its corners: 00001187)
                    own = _inner_corners(mesh, g)
                    if len(own) and np.abs(f.model.signed(mesh.pts[own])).max() > _file_limit(mesh) and _drawn_flat(mesh, g) is not None:
                        kept.add(int(g))
                        continue
                if again and not set(mesh.fverts[g].tolist()) <= corners_of(k):
                    continue
                if not needle and abs(mesh.fn[g] @ f.model.normal(mesh.fcent[g][None])[0]) < math.cos(math.radians(NORMAL_DEG)):
                    continue
                # it must bow off the surface no more than the patch's own facets do (a real
                # flat, a D-flat on a shaft, has its corners on the surface too, but cuts deeper)
                if np.abs(f.model.signed(mids)).max() > max(1.5 * f.worst, STRADDLE_STEPS * _tol(f.model)):
                    continue
                wider = _feature(mesh, f.model, np.r_[f.facets, g], f.convex)
                if wider is None:
                    _loose, _anchored = True, True
                    try:
                        wider = _feature(mesh, f.model, np.r_[f.facets, g], f.convex)
                    finally:
                        _loose, _anchored = False, False
                if wider is not None:
                    features[k] = wider
                    owner[g] = k
                    joined = True
                    break
    if STRADDLE_FILE:
        mesh.__dict__["kept_flats"] = sorted(g for g in kept if owner[g] < 0)      # (handed over as faces of their own: merged.part_seeds)
    return features


def _lands(mesh, regions, axes):
    """Narrow strips all on one cylinder round a known axis: the lands of a knurled
    or splined round between its grooves, exported a few flat facets each. Alone each
    is too narrow to trust (MIN_SPAN_DEG: a flat strip fits almost any big cylinder);
    together, every corner on one radius round an axis found already, they are what
    the round was drawn as (the gutter mount's knurled screw head: 30 lands of 3
    facets, 5 deg each, corners within 0.0004 mm of r 20, left to smooth blends)."""
    global _loose, _anchored
    tol = LAND_TOL + mesh.noise
    out = []
    for a, d, reach in axes:
        base = Revolved(a, d, line=(1.0, 0))
        strips = []
        for region in regions:
            idx = np.nonzero(region.free)[0]
            if not 2 <= len(idx) <= LAND_MAX_FACETS:
                continue
            rho, _, u = base.local(region.points(idx))
            if np.ptp(rho) > tol or rho.mean() > reach:
                continue
            # (each facet facing straight out from the axis, or straight in)
            c = mesh.fcent[region.facets[idx]] - a
            radial = c - np.outer(c @ d, d)
            radial /= np.linalg.norm(radial, axis=1)[:, None]
            facing = np.einsum("ij,ij->i", radial, region.n[idx])
            if np.abs(facing).min() < math.cos(math.radians(LAND_TILT_DEG)) or np.ptp(np.sign(facing)) > 0:
                continue
            u = np.unwrap(np.sort(np.mod(u, TWO_PI)))
            strips.append((region, idx, float(rho.mean()), bool(facing[0] > 0), float(np.ptp(u))))
        strips.sort(key=lambda x: x[2])
        while strips:
            group = [x for x in strips if abs(x[2] - strips[0][2]) <= tol and x[3] == strips[0][3]]
            strips = [x for x in strips if all(x is not g for g in group)]
            if len(group) < LAND_MIN or sum(x[4] for x in group) < math.radians(MIN_SPAN_DEG):
                continue
            model = Revolved(a, d, line=(float(np.mean([x[2] for x in group])), 0))
            for region, idx, _, convex, _ in group:
                _loose, _anchored = True, True
                try:
                    feature = _feature(mesh, model, region.facets[idx], convex)
                finally:
                    _loose, _anchored = False, False
                if feature is not None:
                    feature.vouched = True      # (by the others: not a stand-in, blends._scrap)
                    region.free[idx] = False
                    out.append(feature)
    return out


def _measure_statement(mesh):
    """DESIGN_SOURCE_CHECK: how exactly this mesh's corners state its surfaces, measured on the mesh alone, and
    whether it is a clean mesh. The precision is the stated rule's own measure (mmm/cad.py Segmenter._stated_accuracy,
    moved here, on this front end's flat facets): four times the lower quartile of how far the corners of its exactly
    flat facets of four or more triangles stand off their own best plane (thin strips left out), no less than the
    float32 rounding at the part's size or 2e-5 mm, at most a tenth of the tolerance. The kind is MMM's own
    (fidelity.mesh_kind: scan, coarse or clean), at the tolerance the pipeline gives the body
    (pipeline.auto_tolerance, "cad", the run's quality). Sets mesh.source_p on a clean mesh, else None."""
    from mmm import fidelity
    from mmm.pipeline import auto_tolerance
    idx = np.unique(mesh.tris)
    V = mesh.pts[idx]
    F = np.searchsorted(idx, mesh.tris)
    diag = float(np.linalg.norm(V.max(0) - V.min(0)))
    tol = auto_tolerance(diag, "cad", 0.7 if KIND_QUALITY is None else KIND_QUALITY)
    M = fidelity.mesh_surface(V, F)[0]
    kind = fidelity.kind_of(M, tol, V, F)
    # (the groups are MMM's own exactly flat groups: planar_regions at the Segmenter's fine tolerance, so this is
    # the same quantity the stated rule later reads, measured earlier; this front end's facets, joined within
    # 0.05 deg and by grid noise, read 3 to 15 times higher on 00000492, 00001334, 00001703 and 00004273)
    from mmm.meshio import EdgeTopology, face_normals_areas
    from mmm.planar import planar_regions
    topo = EdgeTopology(V, F)
    fn, fa = face_normals_areas(V, F)
    fine = min(tol * 0.05, 2e-6 * diag)
    lab, _ = planar_regions(V, F, topo, fn, fa, max(fine, 1e-9))
    def strip(gf):
        # (a chord's strip on a round: flat only to the grouping's limit; this front end's own test, kept exactly)
        T = F[gf]
        e = np.sort(np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], axis=1)
        u, c = np.unique(e, axis=0, return_counts=True)
        out = u[c == 1]
        if not len(out):
            return False
        lmax = float(np.linalg.norm(V[out[:, 0]] - V[out[:, 1]], axis=1).max())
        return lmax > 0 and lmax >= 3.0 * float(fa[gf].sum()) / lmax
    from mmm import precision
    mesh.precision = precision.of_mesh(V, F, lab, strip_like=strip, name="our mesh, MMM's flat groups")
    worst = list(mesh.precision.worst)
    # (32-bit rounding always, as before: of_mesh's format-aware rounding would change a 64-bit mesh's value)
    rounding = 4.0 * mesh.precision.spacing32
    seen = 4.0 * float(np.percentile(worst, 25)) if worst else 0.0
    p = float(min(max(seen, rounding, 2e-5), 0.1 * tol))
    mesh.source_info = dict(kind=kind, precision=p, seen=seen / 4.0, groups=len(worst), tol=tol,
                            noise=float(M.noise), deflection=float(M.deflection), thin=float(M.thin))
    # (no exactly flat group to measure: the mesh states nothing, whatever its kind. A synthetic scan, a known shape
    # with 0.005 to 0.02 mm of noise, has none, and its precision would read the 2e-5 mm floor; MMM's noise measure
    # read it clean twice, 0 on the noisy cam lobe)
    mesh.source_p = p if kind == "clean" and worst else None
    progress.step(f"the mesh is {kind} (noise {M.noise:.2g} mm, chordal deflection {M.deflection:.2g} mm, at a "
                  f"tolerance of {tol:.2g} mm; {len(worst)} exactly flat group(s) measured)" + (f"; its corners state its surfaces to {p:.2g} mm, so a cylinder "
                  f"fitted to a blend's corners must hold them that closely" if mesh.source_p else
                  ", so corner-fitted cylinders keep the usual limit and pipes stay pipes"))


def corner_surface(mesh, facets):
    """A cylinder feature through every corner of these facets, its axis fitted to the
    corners alone, or None (only a cylinder is fitted: no cone, torus or sphere). On a coarse export a gentle curve can be a few big
    triangles cutting across it at a slant: their normals aren't square to the axis, so
    the guesses from normals all go astray, and the area came out as fragments of
    cylinders with mismatched radii, then a smooth blend (the gutter mount's slope:
    14 facets turning 21 deg, every corner within 0.0036 mm of r 21.04)."""
    import scipy.optimize as so
    from . import cylinderlook
    fac = np.asarray(facets)
    if len(fac) < CORNER_FIT_FACETS:
        return None
    N = mesh.fn[fac]
    if math.degrees(math.acos(max(-1.0, min(1.0, float(_least_pair_dot(N, math.cos(math.radians(MIN_SPAN_DEG)))))))) < MIN_SPAN_DEG:
        return None
    P = mesh.pts[_uniq(np.concatenate([mesh.fverts[f] for f in fac]))]
    c0 = P.mean(axis=0)
    out_n = N.mean(axis=0)
    out_n /= max(np.linalg.norm(out_n), 1e-12)
    guesses = [np.linalg.eigh(product(N.T, N))[1][:, 0], _right_vectors(P - c0)[0]]
    tol = CORNER_FIT_DEV + mesh.noise
    if cylinderlook.LOOK:
        miss, centre, axis, r, off = cylinderlook.look(P, c0, out_n, [_frame(g) for g in guesses])
        if not miss <= tol * (cylinderlook.ROOM if cylinderlook.LOOK == 1 else 1.0):
            return None         # (no cylinder of many holds the corners: the twelve fits below come to the same, as far as measured (cylinderlook.py), a hundred times slower)
        if cylinderlook.LOOK == 2:
            return _corner_feature(mesh, fac, centre, axis, r, off)
    best = None
    for g in guesses:
        d, e1, e2 = _frame(g)

        def cylinder(x, d=d, e1=e1, e2=e2):
            dd = d + x[0] * e1 + x[1] * e2
            dd = dd / np.linalg.norm(dd)
            w = P - (c0 + x[2] * e1 + x[3] * e2)
            w -= np.outer(w @ dd, dd)
            return np.linalg.norm(w, axis=1) - x[4]
        slopes = cylinderlook.nudged(P, c0, d, e1, e2) if cylinderlook.STEPS else "2-point"
        for r0 in (5.0, 20.0, 80.0):
            for side in (1, -1):
                off = side * r0 * out_n
                fit = so.least_squares(cylinder, np.r_[0, 0, off @ e1, off @ e2, r0], jac=slopes)
                if best is None or np.abs(fit.fun).max() < np.abs(best[0].fun).max():
                    best = (fit, d, e1, e2)
    fit, d, e1, e2 = best
    if np.abs(fit.fun).max() > tol:
        return None
    axis = d + fit.x[0] * e1 + fit.x[1] * e2
    axis /= np.linalg.norm(axis)
    return _corner_feature(mesh, fac, c0 + fit.x[2] * e1 + fit.x[3] * e2, axis, float(fit.x[4]), fit.fun)


def _corner_feature(mesh, fac, centre, axis, r, off):
    """The feature of the cylinder corner_surface found (its corners' misses: off), or None where something else speaks against it."""
    global _loose, _anchored
    if not 0 < r < CORNER_FIT_MAX_R:
        return None
    p = mesh.__dict__.get("source_p") if SOURCE_CHECK else None
    if p and float(np.median(np.abs(off))) > SOURCE_LIM * p:
        return None     # (DESIGN_SOURCE_CHECK: a mesh that states its surfaces doesn't state this one)
    model = Revolved(centre, axis, line=(r, 0))
    if (np.abs(model.signed(mesh.fcent[fac])) > MAX_SAG).any():
        return None
    region = Region(mesh, fac)
    ok, outward, _ = region._test(model, np.arange(len(fac)))
    if (outward != outward[0]).any():
        return None
    _loose, _anchored = True, True      # (the fit is the evidence: every corner on it)
    try:
        return _feature(mesh, model, fac, bool(outward[0]))
    finally:
        _loose, _anchored = False, False


def _distinct_axes(features, mesh=None):
    """[(point, direction, reach)]: each distinct axis, and how far from it a neighbouring
    rounded edge could plausibly lie (a few times the largest radius on that axis).

    A dome or ball contributes an axis through its centre square to each flat face it
    borders: a rounded edge between the two is a torus on that axis."""
    found = []
    for f in features:
        m = f.model
        if isinstance(m, Revolved):
            size = m.line[0] + abs(m.line[1]) * 10 if m.line else m.circle[0] + m.circle[2]
            found.append((m.a, m.d, size))
        elif isinstance(m, Sphere) and mesh is not None:
            inside = set(f.facets.tolist())
            P = mesh.pts[_uniq(np.concatenate([mesh.fverts[x] for x in f.facets]))]
            if np.ptp(P, axis=0).max() < m.r:
                continue                      # a small piece of something else
            border = {g for x in f.facets for g in mesh.nbrs[x] if g not in inside}
            big = [g for g in border if mesh.farea[g] > 0.05 * m.r * m.r]
            for g in big:
                found.append((m.c, mesh.fn[g], m.r))
    axes = []
    B, E = np.empty((len(found), 3)), np.empty((len(found), 3))
    for a, d, size in found:
        a = a - (a @ d) * d
        k = _same_axis(a, d, B[:len(axes)], E[:len(axes)])
        if k is not None:
            b, e, reach = axes[k]
            axes[k] = (b, e, max(reach, 2 * size + 3))
        else:
            B[len(axes)], E[len(axes)] = a, d
            axes.append((a, d, 2 * size + 3))
    return axes


def _same_axis(a, d, B, E):
    """The first of the axes (points B, directions E) that a through a, along d, lies on, or None.
    (All at once: a grid with 2,100 small cylinders asked this of each about 4 million times, in 180 s.)"""
    if not len(B):
        return None
    k = np.flatnonzero((np.abs(E @ d) > math.cos(math.radians(0.5))) & (np.linalg.norm(np.cross(a - B, E), axis=1) < (_tol() if FRONT_TOL else TOL) * 4))
    return int(k[0]) if len(k) else None


def _axis_pass(mesh, regions, axes, tol=None):
    """Patches on the given axes (cylinders, cones, tori) among the free facets, held to
    `tol` if given (else the mesh's own tolerance)."""
    global _mesh_tol, _axis_vouched
    strict = _mesh_tol
    if not tol or tol <= strict:
        return _axis_patches(mesh, regions, axes)
    # the wider allowance only for straight profiles (cylinders, cones: only the
    # radius and slope free); a torus's three free numbers find false fits in it
    _mesh_tol, _axis_vouched = tol, True
    try:
        out = _axis_patches(mesh, regions, axes, lines_only=True)
    finally:
        _mesh_tol, _axis_vouched = strict, False
    return out + _axis_patches(mesh, regions, axes)


def _near(axes, pts, most=6):
    """Only the axes that pass close enough to these points to matter (the nearest few)."""
    if not axes:
        return []
    key = id(axes)
    if _near.cache.get("key") != key:
        _near.cache = {"key": key, "A": np.array([a for a, _, _ in axes]),
                       "D": np.array([d for _, d, _ in axes]), "R": np.array([r for _, _, r in axes]),
                       "axes": axes}
    elif keptcheck.ON:
        keptcheck.same("axes near a patch", [_near.cache[n] for n in "ADR"], [np.array([x[n] for x in axes]) for n in range(3)])
    c = _near.cache
    dist = np.linalg.norm(np.cross(pts.mean(axis=0) - c["A"], c["D"]), axis=1)
    ok = np.nonzero(dist <= c["R"])[0]
    ok = ok[np.argsort(dist[ok])][:most]
    return [(c["A"][k], c["D"][k]) for k in ok]


_near.cache = {}


# ---------------------------------------------------------------- features

def _arc(angles, min_points=6):
    """(start, span) of the arc covered by a set of angles; span 2*pi for a full ring."""
    a = np.sort(np.mod(angles, TWO_PI))
    if len(a) < 2:
        return None
    a = a[np.r_[True, np.diff(a) > 1e-6]]   # merge repeats (the same angle on several rings)
    if len(a) < 2:
        return None
    gaps = np.diff(np.r_[a, a[0] + TWO_PI])
    g = gaps.argmax()
    if len(a) >= min_points and gaps[g] <= math.radians(SMOOTH_DEG + 5):
        return 0.0, TWO_PI
    return a[(g + 1) % len(a)], TWO_PI - gaps[g]


def _angle_gap(a, b):
    return np.abs(np.mod(a - b + math.pi, TWO_PI) - math.pi)


@dataclass
class Feature:
    model: object
    label: str          # what it is, in plain words
    detail: str
    convex: bool
    kind: str           # "revolve" (cylinder/cone/torus/sphere cap), "wedge" (sphere corner),
                        # "closed" (a whole closed surface with no outline: a ball, a ring),
                        # "trimmed" (any of these surfaces, cut to an arbitrary outline)
                        # or "blend" (a smooth freeform face where no simple surface fits)
    facets: np.ndarray  # mesh facets this patch replaces
    change: float       # volume the exact surface adds compared with the facets (mm^3)
    tolerance: float    # how far the actual change may differ from that
    worst: float        # largest gap between a facet and the true surface (mm)
    u0: float = 0.0     # "revolve": angular range around the axis
    span: float = TWO_PI
    lo: float = 0.0     # "revolve": profile range (height for a line, tube angle for a circle)
    hi: float = 0.0
    planes: tuple = ()  # "wedge": planes through the centre bounding the corner
    parts: tuple = ()   # "blend": the pieces it replaced (put back if it can't be built)
    depth: int = 0      # "blend": how many times it has been cut in two to make it fit

    def describe(self):
        return f"{self.label:<22} {self.detail}"


def _uneven_steps(mesh, model, fids):
    """Whether the facets of a revolve patch go round its axis in uneven steps: at least
    UNEVEN_MIN_RUNS of its facets (of UNEVEN_MIN_FACETS or more) each spanning more than
    UNEVEN_MIN_DEG and UNEVEN_RATIO times the typical facet's span (see UNEVEN_MIN_DEG).
    A coarse round surface (an OpenSCAD 9-gon) has even steps."""
    d = model.d
    u = np.cross(d, [1.0, 0.0, 0.0] if abs(d[0]) < 0.9 else [0.0, 1.0, 0.0])
    u /= np.linalg.norm(u)
    v = np.cross(d, u)
    spans = []
    for f in fids:
        q = mesh.pts[_uniq(mesh.tris[mesh.ftris[f]].ravel())] - model.a
        ang = np.sort(np.arctan2(q @ v, q @ u))
        if len(ang) < 2:
            continue
        # the facet's extent round the axis: the circle less its largest empty arc
        gaps = np.diff(np.concatenate([ang, ang[:1] + TWO_PI]))
        spans.append(TWO_PI - gaps.max())
    if len(spans) < UNEVEN_MIN_FACETS:
        return False
    spans = np.asarray(spans)
    big = spans > max(math.radians(UNEVEN_MIN_DEG), UNEVEN_RATIO * float(np.median(spans)))
    return bool(big.sum() >= UNEVEN_MIN_RUNS)


def _net_precision(mesh):
    p = getattr(mesh, "precision", None)
    if p is None:
        from mmm import precision as _P
        p = _P.of_mesh(mesh.pts, mesh.tris, list(mesh.ftris), name="our mesh")
        try:
            mesh.precision = p
        except AttributeError:
            pass        # (measured again next time)
    return p


def _flat_net(mesh, model, fids, where, refuse=True, made=None):
    """DESIGN_FLATNET, the "is it simply flat" net (2026-12-03): does one plane hold every corner of the facets this
    curved surface is about to take, at the file's precision (precision.of_mesh's limit, the corners' least-squares plane:
    the same test as the facet merge)? If so the curve is refused (refuse=True) and the facets stay flat, and a note is
    written either way. It should never act once the facets are grouped right; each note names a hole upstream. It speaks
    only when the corners outnumber a plane's three freedoms. A curved surface over one facet (a facet is flat by
    construction) is noted as a fault of another kind."""
    kind = getattr(model, "kind", type(model).__name__)
    if kind == "plane":
        return False
    fids = np.asarray(fids, dtype=np.int64)
    if not len(fids):
        return False
    tids = np.concatenate([np.asarray(mesh.ftris[f], dtype=np.int64) for f in fids])
    P = mesh.pts[_uniq(mesh.tris[tids].ravel())]
    if len(P) <= 3:
        return False
    c = P.mean(axis=0)
    n = np.linalg.svd(P - c, full_matrices=False)[2][2]
    off = float(np.abs((P - c) @ n).max())
    lim = _net_precision(mesh).limit_e_or_scatter()
    if off > lim:
        return False
    try:
        held = float(np.abs(np.asarray(model.signed(P), float)).max())
    except Exception as e:
        faults.caught(e)
        held = float("nan")
    size = getattr(model, "r", None)
    if size is None and getattr(model, "line", None):
        size = model.line[0]
    if size is None and getattr(model, "circle", None):
        size = model.circle[2]
    import sys as _sys
    chain, f_ = [], _sys._getframe(1)
    while f_ is not None and len(chain) < 6:
        chain.append(f_.f_code.co_name)
        f_ = f_.f_back
    row = dict(where=where, made=made, callers=chain, kind=kind, size=(float(size) if size is not None else None),
               single_facet=bool(len(fids) == 1), refused=bool(refuse), facets=int(len(fids)), triangles=int(len(tids)),
               area=float(mesh.tarea[tids].sum()), plane_miss=off, curve_miss=held, precision=lim,
               point=[round(float(x), 6) for x in c], pid=__import__("os").getpid())
    path = __import__("os").environ.get(FLATNET_FILE)
    if path:
        try:
            with open(path, "a", encoding="utf-8") as fh:
                fh.write(__import__("json").dumps(row) + "\n")
        except OSError:
            pass        # (a note lost to the disk; the refusal itself stands)
    return bool(refuse)


def flat_net_filter(mesh, features, stage):
    """DESIGN_FLATNET at the point a stage's features are accepted (the end of the feature passes, the end of the blends):
    each curved feature whose facets' corners one plane holds at the file's precision is refused (left out: its facets stay
    flat) and noted. Not on the candidates a pass tries while it grows a seed: three small triangles of a real round lie on
    a plane within the precision, and refusing there kills the seed (test part 13: 12,742 candidates refused, 163 features left
    of 176). Blends (no fitted surface) are not asked."""
    kept = []
    for f in features:
        if f.kind == "blend" or not hasattr(f.model, "signed") or not _flat_net(mesh, f.model, f.facets, stage, made=f"{getattr(f, 'label', '')}: {getattr(f, 'detail', '')} ({f.kind})"):
            kept.append(f)
    return kept


def flatnet_report():
    """In the main process, at the end of the front end: every note the net wrote, here or in a worker, as one FLATNET line
    each in the progress report (the line after "FLATNET " is the note as JSON), then the file emptied for the next part."""
    import json as _json, os as _os
    path = _os.environ.get(FLATNET_FILE)
    if not FLATNET or not path or not _os.path.exists(path):
        return 0
    rows = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                rows.append(_json.loads(line))
            except ValueError:
                pass        # (a line being written)
    for r in rows:
        progress.step("FLATNET " + _json.dumps(r))
    try:
        open(path, "w").close()
    except OSError:
        pass
    return len(rows)


def _feature(mesh, model, fids, convex, rim_edges=None):
    """rim_edges: the outline's edges, where they are known already (_Outlines)."""
    tids = np.concatenate([mesh.ftris[f] for f in fids])
    T = mesh.tris[tids]
    P = mesh.pts[_uniq(T.ravel())]
    if rim_edges is None:
        uniq, counts = _edge_counts(T, len(mesh.pts))
        rim_edges = uniq[counts == 1]
    rim = mesh.pts[_uniq(rim_edges.ravel())]

    # How far each facet sits from the true surface, sampled at its edge midpoints
    # (exact for the near-parabolic gap between a flat facet and a curved surface).
    corners = mesh.pts[T]
    s = model.signed(((corners + corners[:, [1, 2, 0]]) / 2).reshape(-1, 3)).reshape(-1, 3)
    area = mesh.tarea[tids]
    change = (-1 if convex else 1) * float((area * s.mean(axis=1)).sum())
    gain = float((area * np.abs(s).mean(axis=1)).sum())
    worst = float(np.abs(s).max())
    if worst < 1e-5:
        return None
    if _loose and not _anchored and (worst > LOOSE_MAX_GAP or not _loose_support(mesh, fids, model.kind)):
        return None
    if isinstance(model, Revolved) and model.kind == "cone" and _uneven_steps(mesh, model, fids):
        return None
    base = dict(convex=convex, change=change, tolerance=0.5 * gain + 1e-3, facets=np.asarray(fids),
                worst=worst)

    if isinstance(model, Sphere):
        if len(rim) == 0:
            label = "ball" if convex else "spherical cavity"
            return Feature(model, label, f"dia {2 * model.r:.3f}", kind="closed", **base)
        mid = rim.mean(axis=0)
        n = _right_vectors(rim - mid)[2]
        if np.abs((rim - mid) @ n).max() <= _tol(model):
            # Flat circular edge: a dome, dimple or hemispherical tip, handled as a revolved cap.
            if ((P - mid) @ n).mean() < 0:
                n = -n
            cap = Revolved(model.c, n, circle=(0.0, float(model.c @ n), model.r))
            return _revolved_feature(mesh, cap, P, rim, rim_edges, base)
        directions = (P - model.c) / model.r
        spread = math.acos(max(-1.0, min(1.0, (directions @ directions.mean(axis=0)).min()
                                         / np.linalg.norm(directions.mean(axis=0)))))
        if not _loose and (len(P) < MIN_CORNERS["sphere"]
                           or 2 * spread < math.radians(MIN_SPAN_DEG)):
            return None
        planes = _great_circles(model, P, mesh.pts, rim_edges)
        if planes is None or len(planes) > 4:
            if not _loose and not _enough_for_trimmed(mesh, fids, P, rim_edges):
                return None
            label = "rounded area (sphere)" if convex else "spherical hollow"
            return Feature(model, label, f"sphere r {model.r:.3f}, cut to shape", kind="trimmed", **base)
        return Feature(model, "rounded corner", f"sphere r {model.r:.3f}", kind="wedge",
                       planes=tuple(planes), **base)
    return _revolved_feature(mesh, model, P, rim, rim_edges, base)


def _loose_support(mesh, fids, kind):
    """stlToSolid-style minimum evidence: enough facets, turning through enough angle."""
    n = mesh.fn[fids]
    if _fewer_distinct(np.round(n, 3), LOOSE_MIN_FACETS[kind]):
        return False
    return _least_pair_dot(n, math.cos(math.radians(LOOSE_MIN_TURN_DEG[kind]))) <= math.cos(math.radians(LOOSE_MIN_TURN_DEG[kind]))


def _enough_for_trimmed(mesh, fids, P, free_edges):
    """Is a patch with an outline off its natural edges believable?

    Where it leaves those edges it must meet something else at a real crease (a hole
    breaking out through a sloped face, a knob cut by another feature). A smooth
    hand-over there means it's more likely a slice of some larger curved surface
    (one ring of a torus, say, which lies exactly on a sphere).
    """
    if len(P) < TRIMMED_MIN_CORNERS or len(fids) < TRIMMED_MIN_FACETS:
        return False
    n = mesh.fn[fids]
    if _least_pair_dot(n, math.cos(math.radians(TRIMMED_MIN_TURN_DEG))) > math.cos(math.radians(TRIMMED_MIN_TURN_DEG)):
        return False
    # (Mostly, anyway: two equal holes crossing are tangent at a couple of points.)
    inside = set(np.asarray(fids).tolist())
    crease = math.cos(math.radians(CREASE_DEG))
    smooth = total = 0.0
    for a, b in free_edges:
        sides = mesh.edge_facets.get((min(a, b), max(a, b)), [])
        mine = [f for f in sides if f in inside]
        other = [f for f in sides if f not in inside]
        length = float(np.linalg.norm(mesh.pts[a] - mesh.pts[b]))
        total += length
        if mine and other and mesh.fn[mine[0]] @ mesh.fn[other[0]] > crease:
            smooth += length
    return smooth <= 0.25 * total


def _proves_itself(mesh, model, fids, rim):
    """(DESIGN_PROVED_PATCH) Whether a patch's own corners state its surface, whatever its outline looks like.

    The least turns (MIN_SPAN_DEG, TRIMMED_MIN_TURN_DEG) guess that a patch of a few degrees fits because there is
    little to fit. ABC 00006562: a ring round the part's axis, cut into 20 tiles of 7 degrees by grooves. The search
    found the designer's ring on every facet of a tile, 105 corners at the file's precision, and let it go for its
    turn; each tile was then fitted alone, and 24 of 40 came out as rings of their own, 9 to 40 times that precision off.

    A free surface is a ring too, over a short enough stretch, and a leftover beside a patch already taken, or a strip
    in the middle of a soft fillet, holds its corners as well as a designed ring does. What tells them apart is what
    lies beyond: only a patch with a crease all round, a whole smooth area of the mesh, can prove itself.

    Then its corners are asked: those inside by the file's loose limit; those of its outline, which lie on an edge the
    CAD program worked out to a tolerance of its own (00006562: up to 1.4 limits), by PROVED_OUTLINE times that, for a
    free face may curl at its edge alone. Those inside stand in PROVED_PLACES places
    round the axis, on twice as many circles as the profile has unknowns, and far enough apart to state its radii: a
    radius r seen over an angle t can change by a share q before a corner moves by more than about q r t^2 / 16. Where
    the mesh's tolerance is hardly wider than that limit (a file written to few decimals) nothing is proved, nor is a
    ring whose tube crosses its own axis, which no later stage can take (fitting.ring_radius)."""
    own = set(np.asarray(fids).tolist())
    if any(g not in own for f in own for g in mesh.nbrs[f]):
        return False
    P = mesh.pts[np.setdiff1d(_uniq(mesh.tris[np.concatenate([mesh.ftris[f] for f in fids])].ravel()), _uniq(rim.ravel()))]
    circles = 2 if model.kind == "cylinder" else 4 if model.kind != "torus" else 6
    if len(P) < 2 * PROVED_PLACES:
        return False
    lim = _net_precision(mesh).limit_j()
    if (PROVED_ROOM * lim > _tol(model) or float(np.abs(model.signed(P)).max()) > lim
            or len(rim) and float(np.abs(model.signed(mesh.pts[_uniq(rim.ravel())])).max()) > PROVED_OUTLINE * lim):
        return False
    if model.kind == "torus":
        from mmm.fitting import ring_radius
        if ring_radius(model.circle[0], model.circle[2], _net_precision(mesh).floor()) is None:
            return False
    rho, z, w = model.local(P)
    turn = _arc(model.angle(w))
    if turn is None:
        return False
    r = float(np.median(rho))

    def places(x):
        return 1 + int((np.diff(np.sort(x)) > 2 * lim).sum())

    def stated(radius, angle):
        return bool(PROVED_SHARE * radius * min(angle, math.pi) ** 2 / 16 > lim)

    if places(np.mod(model.angle(w) - turn[0], TWO_PI) * r) < PROVED_PLACES or not stated(r, turn[1]):
        return False
    if model.line:
        return places(z) >= circles
    rc, zc, tube = model.circle
    ring = _arc(np.arctan2(z - zc, rho - rc))
    return ring is not None and places(np.mod(np.arctan2(z - zc, rho - rc) - ring[0], TWO_PI) * tube) >= circles and stated(tube, ring[1])


def proved(mesh, feature):
    """(DESIGN_PROVED_PATCH) Whether a feature proves itself (_proves_itself), for the step after the search that takes small patches for scraps of a
    freeform surface by their turn and size (blends._scrap). Asked anew each time: a later step may give a feature more facets. A ball found as a ball (Sphere)
    is not asked and goes as before, on purpose: its own rules hold it; one found round an axis is a Revolved and is."""
    if not PROVED_PATCH or not isinstance(feature.model, Revolved):
        return False
    e, counts = _edge_counts(mesh.tris[np.concatenate([mesh.ftris[a] for a in feature.facets])], len(mesh.pts))
    return _proves_itself(mesh, feature.model, feature.facets, e[counts == 1])


def _great_circles(model, P, pts, rim_edges):
    """Planes through the sphere centre that together make up a patch's outline."""
    tol = _tol(model)
    normals = []
    for i, j in rim_edges:
        m = np.cross(pts[i] - model.c, pts[j] - model.c)
        if np.linalg.norm(m) < 1e-9:
            continue
        m /= np.linalg.norm(m)
        if not any(abs(m @ q) > math.cos(math.radians(1)) for q in normals):
            normals.append(m)
            if len(normals) > 8:
                # (no simple corner, as below: said at once, not after comparing every
                # outline edge with every plane so far, minutes on a big sphere patch)
                return None
    if not 1 <= len(normals) <= 8:
        return None
    # both ends of every outline edge must lie on the same plane
    on = np.abs((pts[rim_edges] - model.c) @ np.array(normals).T) <= tol
    if not (on[:, 0] & on[:, 1]).any(axis=1).all():
        return None
    planes = []
    for m in normals:
        side = (P - model.c) @ m
        if side.min() >= -tol:
            planes.append(m)
        elif side.max() <= tol:
            planes.append(-m)
        else:
            return None                 # patch is on both sides: not a simple corner
    return planes


def _revolved_feature(mesh, model, P, rim, rim_edges, base):
    tol = _tol(model)
    rho, z, w = model.local(P)
    off_axis = rho > tol
    around = _arc(model.angle(w[off_axis]))
    if around is None:
        return None
    u0, span = around
    r_rho, r_z, r_w = model.local(rim) if len(rim) else (np.zeros(0),) * 3
    r_u = model.angle(r_w) if len(rim) else np.zeros(0)

    if model.line:
        lo, hi = z.min(), z.max()
        at = lambda end: np.abs(r_z - end) <= tol
        c0, k = model.line
        if k != 0 and span >= TWO_PI:
            # A pointed cone tip can be closed off by one flat facet with no corner at
            # the tip itself; if the outline doesn't reach that end, run to the tip.
            apex = -c0 / k
            if abs(apex - lo) < abs(apex - hi) and not at(lo).any():
                lo = apex
            elif abs(apex - hi) < abs(apex - lo) and not at(hi).any():
                hi = apex
    else:
        rc, zc, r = model.circle
        ring = _arc(np.arctan2(z - zc, rho - rc))
        if ring is None:
            return None
        if ring[1] >= TWO_PI - 1e-9 and (span >= TWO_PI or rc - r <= tol):
            if span >= TWO_PI and rc - r > tol and not len(rim_edges):
                # a whole ring (an O-ring, a torus on its own): a closed surface, no outline
                # (refused, its pieces were left, and locked in the merged engine they kept
                # MMM from making the one face it is: cad_torus 392 faces, now 1)
                label = "ring" if base["convex"] else "ring-shaped cavity"
                return Feature(model, label, f"torus r {r:.3f} round a {2 * rc:.3f} circle", kind="closed",
                               u0=0.0, span=TWO_PI, lo=0.0, hi=TWO_PI, **base)
            return None                 # a ring cut to shape, or a tube crossing itself
        # (a tube all round but only part way round the axis is a bent pipe's bore)
        lo, hi = ring[0], ring[0] + ring[1]
        v = np.arctan2(r_z - zc, r_rho - rc)
        at = lambda end: _angle_gap(v, end) * r <= tol
        if rc == 0 and span >= TWO_PI:
            # Same for the pole of a dome or dimple closed off by one flat facet.
            lo, hi = math.remainder(lo, TWO_PI), math.remainder(lo, TWO_PI) + (hi - lo)
            if not at(hi).any() and hi > 0:
                hi = math.pi / 2
            if not at(lo).any() and lo < 0:
                lo = -math.pi / 2

    # Every outline edge must run along one of the patch's natural boundary lines
    # (both of its ends on the same line), so the outline traces the patch exactly.
    lines = [at(lo), at(hi)]
    proved = None                       # (whether the patch proves itself, asked once, where a rule below would refuse it)

    def proves():
        nonlocal proved
        if proved is None:
            proved = PROVED_PATCH and _proves_itself(mesh, model, base["facets"], rim_edges)
        return proved

    if span < TWO_PI:
        on_axis = r_rho <= tol
        lines += [(_angle_gap(r_u, u0) * r_rho <= tol) | on_axis,
                  (_angle_gap(r_u, u0 + span) * r_rho <= tol) | on_axis]
    trimmed = False
    if len(rim_edges):
        index = {v: i for i, v in enumerate(np.unique(rim_edges))}
        a = np.array([index[i] for i in rim_edges[:, 0]])
        b = np.array([index[j] for j in rim_edges[:, 1]])
        along = np.any([line[a] & line[b] for line in lines], axis=0)
        if not along.all():
            # the outline leaves the natural edges: only OK as a well-supported trimmed patch
            vouched = _axis_vouched and len(base["facets"]) >= TRIMMED_MIN_FACETS
            if (not _loose and not vouched and not _enough_for_trimmed(mesh, base["facets"], P, rim_edges[~along])
                    and not proves()):
                return None
            trimmed = True
    if not _loose:
        if len(P) < MIN_CORNERS[model.kind]:
            return None                 # too few points to be sure of the shape
        min_span = math.radians(MIN_SPAN_DEG)
        if (span < min_span or (not model.line and hi - lo < min_span)) and not proves():
            return None
        if model.kind == "cone" and not _creased(mesh, base["facets"], z, lo, hi, model, tol):
            return None

    if model.circle and any(model.circle[0] + model.circle[2] * math.cos(v) < -tol
                            for v in np.linspace(lo, hi, 9)):
        return None                     # profile would cross the axis
    label, detail = _describe(model, base["convex"], span, lo, hi)
    if trimmed:
        detail += ", cut to shape"
    return Feature(model, label, detail, kind="trimmed" if trimmed else "revolve",
                   u0=u0, span=span, lo=lo, hi=hi, **base)


def _creased(mesh, fids, z, lo, hi, model, tol):
    """Does a one-ring cone meet a neighbour at a real crease?

    A single ring of facets on any rounded surface is exactly a slice of a cone, so
    a one-ring cone is only trusted if at least one of its end circles is a crease
    (or an open edge) rather than a smooth continuation.
    """
    if ((np.abs(z - lo) > tol) & (np.abs(z - hi) > tol)).any():
        return True                     # several rings of facets: a genuine cone
    inside = set(fids.tolist())
    soft = set()
    for f in fids:
        for g in mesh.nbrs[f]:
            if g in inside:
                continue
            if math.degrees(math.acos(min(1.0, mesh.fn[f] @ mesh.fn[g]))) >= CREASE_DEG:
                continue
            for a, b in mesh.shared[(min(f, g), max(f, g))]:
                ez = model.local(mesh.pts[[a, b]])[1]
                for end in (lo, hi):
                    if (np.abs(ez - end) <= tol).all():
                        soft.add(end)
    c0, k = model.line
    ends = {end for end in (lo, hi) if c0 + k * end > tol}   # a pointed tip has no edge
    return not ends <= soft


def _describe(model, convex, span, lo, hi):
    full = span >= TWO_PI
    kind = model.kind
    if kind == "cylinder":
        r = model.line[0]
        if full:
            return ("pin" if convex else "hole"), f"dia {2 * r:.3f}, length {hi - lo:.2f}"
        return "rounded edge", f"r {r:.3f}, {math.degrees(span):.0f} deg, length {hi - lo:.2f}"
    if kind == "cone":
        c0, k = model.line
        angle = math.degrees(math.atan(abs(k)))
        dias = f"dia {2 * (c0 + k * lo):.3f} -> {2 * (c0 + k * hi):.3f}"
        if full:
            return ("cone / chamfered pin" if convex else "countersink / chamfer"), f"{dias}, {angle:.1f} deg"
        return "chamfer (cone)", f"{dias}, {angle:.1f} deg, {math.degrees(span):.0f} deg around"
    if kind == "torus":
        rc, zc, r = model.circle
        return "rounded edge (curved)", f"r {r:.3f} around a {2 * rc:.3f} circle, {math.degrees(span):.0f} deg"
    r = model.circle[2]
    height = r * (math.sin(hi) - math.sin(lo))
    return ("dome" if convex else "dimple"), f"sphere dia {2 * r:.3f}, height {height:.2f}"


def summarize(features):
    counts = Counter(f.label for f in features)
    return ", ".join(f"{label} x{n}" for label, n in counts.most_common())
