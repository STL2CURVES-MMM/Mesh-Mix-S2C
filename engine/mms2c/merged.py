# Modified 2026-12-30 (only where the user asks for it): pieces to be merged are joined in the mesh before the conversion, which kept them apart (_convert_joined), and tiny loose
# pieces the user keeps are kept (_debris).
# Modified 2026-12-30 (EFF_SEEDS_KEPT, standing on): what the segmentations' seeds came to is let go of as a conversion ends (convert_file).
# Modified 2026-12-29 (events only): a part of a split project is told of as soon as it is finished, not when all are (_convert_parts).
# Modified 2026-12-29 (words only): the unit chosen for a file is the one its reasons for a poor result are given in (_said_unit).
# Modified 2026-12-29 (with DESIGN_THREAD_PLACED=1, standing on): a file whose front finds a thread goes to placed.py, which places it from its numbers; convert_file's last part is _convert_usual.
# Modified 2026-12-30 (with EFF_TURNED_ASK=1, standing on): the line on a second segmentation says its seconds (_seeded_segmenter).
# Modified 2026-12-29 (with DESIGN_THREAD_NAMES=1, which follows DESIGN_THREAD_PLACED): the front says each found thread's size and hands it on (opts.found_threads); --threads real|plain (threadnames.py).
# Modified 2026-12-28 (DESIGN_RADIUS_REFUTED, standing on): a cylinder is not brought to the radius its copies share,
# or to a round one, where its own corners refute that radius and state another (_motifs, _refuted).
# Modified 2026-12-28 (DESIGN_TURNED_NO_FOLD, standing on): a shell in which a turned face came
# out with a folded profile is segmented again without reading that face as turned (_seeded_stage).
# Modified 2026-12-28 (DESIGN_STRADDLE_FILE, standing on): a flat that our features kept back from
# the surface beside it is handed over as a face of its own (part_seeds, _flat_of).
# Modified 2026-12-28 (the same output): _mended takes the corners as prepare read them, and doesn't read the file a second time.
# Modified 2026-12-28 (with DESIGN_PLATE_FALLBACK=1, standing on): a 3MF that is converted without our front end is read
# as its whole plate too, not as one copy of each part (convert_file).
# Modified 2026-12-28 (with DESIGN_PARTS_MM=1, standing on): the parts of a split 3MF project are saved in mm, as the
# whole plate is, whatever the Units setting (_convert_parts), and nobody is told to change Units for a 3MF (convert_file).
# Modified 2026-12-28 (with DESIGN_SLICER_PARTS=1, standing on): the user is told what a slicer's project marks as no
# material and so isn't in the file, the holes above all, whole or split into parts (front, _convert_parts).
# Modified 2026-12-27 (with DESIGN_LOOSE_SAVED=1, standing on): an open surface lying loose beside a closed body, which
# repair set aside unclosed, is handed on as an open body of its own with a name, and the user is told (_loose_bodies, _front); the volume test of _mended leaves it out.
# Modified 2026-12-27 (with DESIGN_OTHER_EXACT=1, standing on): an OBJ, PLY or OFF file is handed on with its corners as
# written, in doubles, not as a 32-bit STL (_convert_other).
# Modified 2026-12-27 (with DESIGN_OPEN_CHOICE=1, standing on): on a file whose own surface doesn't close, the two mesh repairs are
# compared by how much of the file's surface each kept, not by the volume, and the second repair's own words are passed on (_mended).
# Modified 2026-12-27 (with DESIGN_PART_STEP=1, standing on): a split part takes the step reading of the written mesh it is made of,
# else one made from its corners before this engine mends them (_step_by_object).
# Modified 2026-12-26 (with DESIGN_LOOSE_FIRST=1, standing on): whether a freeform piece lies on the surface beside it is asked once our
# surfaces are marked, and a yes ends that pass there (_seeded_segmenter, _segment).
# Modified 2026-12-26 (with DESIGN_OFFRAMP=1): a part whose work won't be used is stopped at the finding and started again
# with it, its mesh and features kept (restart.py): in its own run (convert_file, later), or, with parts in processes of their own, by another part's
# finding (_parts_in_processes, RULES; each process has its own line). The parts' shared message queue is gone, with the switch on or off.
# Modified 2026-12-26 (with DESIGN_PARTS_FRONTS_FIRST=1): every part of a split 3MF project has its features read first, then is built once (_read_first).
# Modified 2026-12-26 (with DESIGN_PARTS_SMALL_FIRST=1): the parts of a split 3MF project are converted smallest first and reported in their own order (_work_order); each event of a part carries its number.
# Modified 2026-12-26: the second mesh repair is asked for with file_corners (acts with DESIGN_SECOND_WELD=1, standing on).
# Modified 2026-12-26 (with DESIGN_WALL_BODIES=1, standing on): edges of four triangles between closed bodies that touch
# don't send a mesh to the second repair, which makes the bodies one (_mended, bodies.closed_apart).
# Modified 2026-12-26 (with DESIGN_PART_EXACT=1, standing on): a part of a split project is handed on with its corners as
# they are, in doubles (_write_exact), not as a float32 copy; and each part's case takes its own object's stated unit (data only, no switch).
# Modified 2026-12-26 (data only): the unit a 3MF states goes with its objects to the case (_stated, _plate, _Route._book,
# the split project's file case).
# Modified 2026-12-25 (with DESIGN_GRID_STEP=1, standing on): each mesh element of a 3MF is read for its
# step in its own numbers and carried through its placement, and every body takes the reading of the element it was cut from (_plate, _Route._book, _part_step).
# Modified 2026-12-23 (the same conversion): run as `python -m mms2c.merged`, main() runs in the package's own
# module, not in the second copy of this file Python makes as __main__. Its import-time work only reads switches into constants,
# so the two copies agree; but the saved segment stage met __main__._seeded_stage, code it can't key as the package's, and never
# saved (cause 1).
# Modified 2026-12-22 (a development aid, nothing changes with MM_S2C_CACHE unset): with it set,
# seeded_segmenter takes up a segmentation saved by an earlier run of the same input with the same everything, or saves its
# own (stages.segment); its work moved unchanged to _seeded_stage.
# Modified 2026-12-18 (the constants programme): JUDGE_FLOOR removed; standing through mms2c.STANDING (DESIGN_NO_JUDGE_FLOOR "1"), "0" puts the 0.02 mm floor back.
# Modified 2026-12-15 (report-only): front books each part's "generator" reading after the fitted one (booking.generator:
# read only on OpenSCAD files whose thread pass found threads).
# Modified 2026-12-15 (report-only): front books each part's "fitted" reading after the features (booking.fitted,
# identify/fitted.py) before it logs the case and leaves the trays.
# Modified 2026-12-14 (report-only): _Route books the case of the file, of a 3MF plate's
# objects and of each body (booking.py) and makes each body's tray; front logs the case and leaves the trays for MMM's
# pipeline; a split project's parts are handed the file's and their object's cases. Nothing reads the trays yet.
# Modified 2026-12-12 (a fixed number replaced; no switch, wording only): the repairs entry of a fallback to the second mesh repair says why (_why_second): both volume moves, or what ours left unclosed with its count.
# Modified 2026-12-06 (with DESIGN_RIM_BRIDGED=1 and DESIGN_RIM_SIGFIG=1, off by default): a body analysed later takes the file's held witnesses (later); a split 3MF hands each part the parts' witnesses known so far and, at the end, converts again only a part whose picks the whole file's would change, saying why (_parts_in_turn, _part_process, _parts_in_processes, _bridged_again).
# Modified 2026-12-06 (the floor step's second half): a 3MF plate's reading is its objects' writers, each read on its values as written and carried to where it is placed, the loosest of them (_plate_reading); a split project's parts each hold the file's reading and their float32 copy's, pinned, also in a process of their own.
# Modified 2026-12-06 (the floor step): each file's writer reading (mmm/precision.set_file) is cleared at front's start and for a 3MF plate, read from an OBJ/PLY/OFF file's own values, and held through _convert_other's STL copy.
# Modified 2026-12-04: front first refuses to run in a worker re-importing an unguarded script (faults.refuse_unguarded).
# Modified 2026-12-03 (constants programme M1): the hand-over's flat test (_plane_if_flat, FLAT_MM and DESIGN_FLAT_PRECISION) is gone: with the front end's plane merge (DESIGN_FRONT_PRECISION, on) it turned no feature on the 251 gate and guard parts into a plane at the mesh's precision, and its fixed 2 microns only harmed features. _cylinder_if_straight's margin is the mesh's measured precision.
# Modified 2026-12-01 (for DESIGN_LAND_LETOFF): _thread_flat marks its cylinder or cone as a thread's land
# (thread_land), whose far points the build's fit check can let off as chords (cad._land_chords_let_off).
# Modified 2026-11-26 (Profile Surfaces; with DESIGN_VERDICT_FACE=1): a result whose mesh repair moved the surface past fidelity.FACE_OFF_LIMIT to patch a self-crossing spot is marked poor (_mark_repair_moved).
# Modified 2026-11-25 (design intent, Freeform Face agent; with DESIGN_CONE_CYLINDER=1): a straight-profiled feature whose cone a cylinder fits as well becomes that cylinder (_cylinder_if_straight).
# Modified 2026-11-24 (adopted by the owner): EFF_P9 and EFF_LATER_POOL are on unless set to 0.
# Modified 2026-11-23 (efficiency group B, with EFF_B_WHEN=1 or 2; CHANGES RESULTS, a gated step): the second segmentation is not tried for an area the first holds by exact surfaces on the design, and at level 2 its claim stops solving an area's seeds after EFF_B_DRY in a row found nothing (_seeded_segmenter, _segment). EFF_B_LOG=1 prints the data for that number.
# Modified 2026-11-23 (efficiency group B, with EFF_LATER_POOL=1; speed only, the same output): a body whose features are looked for late (routed to smooth surfaces, then tried as CAD) leaves the worker pool running for its segmentation (later).
# Modified 2026-11-22 (efficiency group A, P9; with EFF_P9=1): _mended tests the mended mesh before the features are looked for, and looks for them once, on the mesh it keeps.
# Modified 2026-11-22 (efficiency group B, with EFF_PARTS_AT_ONCE=1; speed only, the same files): the parts of a 3MF project split into parts are converted several at a time, each in a process of its own, and reported in their order (_convert_parts, _parts_in_processes).
# Modified 2026-11-22 (efficiency review, the same output): the worker pool is kept from the front end to the end of the conversion, for the segmenter's claim.
# Modified 2026-11-23 (efficiency, Freeform Face agent; with EFF_PROJECT_ONCE=1): _orientation's votes use one projector per surface.
# Modified 2026-11-21 (design-intent prototype; with DESIGN_SOURCE_CHECK=1): the run's quality is handed to the front end's mesh-kind measure (features.KIND_QUALITY).
# Modified 2026-11-21 (design intent, Freeform Face agent; with DESIGN_ROUND_ON_CORNERS=1): _round_radii solves a rounded surface on its stating corners only and keeps the rounding only where their median stays within the exact limit.
# Modified 2026-11-15 (design intent): a sphere found round an axis keeps it (prim.axis, for patch 102).
"""
The merged engine: stl2curves and Manifold Mesh Mix (MMM, mms2c/mmm, AGPL-3.0) as one
pipeline, meeting on one labelling of each shell's triangles.

stl2curves' front end reads and mends the mesh (repair, thinning, bodies split where they
touch) and finds what MMM can't: screw threads, rolling-ball fillets, radii snapped to
the design size, freeform patches, pipes along curved edges. Each feature becomes a
region of MMM's Segmenter whose surface is locked: MMM may move its border but never
refits it. MMM's own seeds then cover only the triangles we left, and its border
clean-up (teeth, min-cut straightening, slivers) runs over all of them, ours included.
From there MMM's pipeline carries on: the B-rep is assembled without sewing (each border
one fitted edge shared by both faces), faces that won't build or stray from the mesh fall
back face by face (freeform, then flat), every result is judged against the mesh, organic
bodies get smooth surfaces, and the STEP file is written, read back and repaired.

Surfaces cross over as MMM's own types where it has them (planes, cylinders, cones,
spheres, tori: our snapped values) and otherwise wrapped (OurSurface: a thread piece,
a freeform patch, a pipe, an extrusion, with the OCC surface our builder would cut).
Our N-sided blends are left to MMM, which fits its own freeform cells there.

Every file passes one entrance first (convert_file -> _entrance): the paths are checked
(pipeline.check_paths), the mesh is read by MMM's reader and given its refusals
(meshio.check_triangles), so a broken file ends in a message for the user, not a
traceback from deep inside a stage. OBJ, PLY and 3MF files go to MMM's pipeline alone,
as in the app; and if our front end fails on a file that passed, MMM's own reading and
mending take over (front), with a warning saying so.
"""
import collections
import contextlib
import copy
import math
from types import SimpleNamespace
from mmm import faults
from mmm import meshguard
import os
import shutil
import sys
import tempfile
import threading
import time

import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import connected_components

from . import bodies as bodies_mod
from . import booking, build, convert, cracks, placed, progress, restart, stages, threadnames, workers
from . import features as F
from mmm import cad as mcad
from mmm import fitting as mfit
from mmm import meshio as mio
from mmm import pipeline as mpipe
from mmm import precision, threemf
from mmm import seedkeep
from mmm.report import NULL, Reporter, tell_engine

# the app's Auto quality by triangle count (MMM desktop/mmm_app/settings.py)
AUTO_QUALITY_STEPS = ((50_000, 0.9), (300_000, 0.8), (1_000_000, 0.7), (3_000_000, 0.6))
CONE_CYLINDER = __import__("os").environ.get("DESIGN_CONE_CYLINDER") == "1"   # design-intent switch: a cone a cylinder fits as well is that cylinder (_cylinder_if_straight)
JUDGE_FLOOR = 0.02         # mm: MMM's fit check inside the pipeline never tighter than this
                           # (its own is 5e-4 x the body's diagonal: 0.009 mm on the 20 mm
                           # tensioner, tighter than a printer or stl2curves' own fits, which
                           # made it 1,706 flat faces)
# (the constants programme, a fixed-unit constant; DESIGN_NO_JUDGE_FLOOR=0 puts the 0.02 mm floor back)
if __import__("os").environ.get("DESIGN_NO_JUDGE_FLOOR", "0") == "1":
    JUDGE_FLOOR = 0.0
ON_CORNERS_BAND = 4.0      # exact limits: with DESIGN_ROUND_ON_CORNERS, the corners within this of a surface state it
# our smooth blends, freeform patches and pipes as seeds too (add_blends: on the cam and
# tube MMM test models most of the front end's time); MM_S2C_FRONT_BLENDS=0 seeds with
# the exact features only, and our own conversion alongside fits the blends itself.
# Measured 2026-10-25 (28-part sample, no rivals): without them 10,483 faces instead of
# 7,934 (+32%; test13 106 -> 407, the hook 154 -> 316) for 5% less time: keep them
FRONT_BLENDS = os.environ.get("MM_S2C_FRONT_BLENDS") != "0"
WALL_BODIES = os.environ.get("DESIGN_WALL_BODIES") == "1"     # (2026-12-26, standing on) bodies.closed_apart, asked by _mended
EFF_P9 = os.environ.get("EFF_P9", "1") == "1"   # (efficiency review P9) the repair tests before the feature analysis, which runs once
# formats MMM's reader takes on its own (everything else is read as an STL, as before):
# these go to MMM's pipeline without our front end
OTHER_FORMATS = (".obj", ".ply", ".off")
# 3MF projects go through our front end like an STL (owners' choice, 2026-10-30): before,
# they took MMM's path alone and lost every feature (Bravo's skittles nut, a thread, came
# out as 3,272 freeform faces). The plate is read with our 3MF reader, every object placed
# and scaled as printed, so the STEP is laid out as on the plate (also the owners' choice;
# MMM's reader gave each part in its own frame, and a 13-part plate came out in a pile)
PLATE_FORMATS = (".3mf",)
# (efficiency group B, the owner's order of 2026-11-23; CHANGES RESULTS, off by default) the second segmentation only
# where it is likely to matter. 1: an area the first segmentation holds by exact surfaces on the design is not
# compared. 2: also, inside the second segmentation's claim, a compared area's seeds are no longer solved after
# B_DRY of them in a row found no surface (mmm/cad.py Segmenter._claim_dry). EFF_B_LOG=1 prints what each area's
# seeds came to, in order, for choosing B_DRY.
B_WHEN = int(os.environ.get("EFF_B_WHEN", "0") or 0)
B_LOG = os.environ.get("EFF_B_LOG") == "1"
B_DRY = int(os.environ.get("EFF_B_DRY", "0") or 0)      # seeds in a row without a surface after which an area's claim stops (0: never)
LATER_POOL = os.environ.get("EFF_LATER_POOL", "1") == "1"    # efficiency group B: features looked for late leave the worker pool running
PARTS_AT_ONCE = os.environ.get("EFF_PARTS_AT_ONCE") == "1"   # efficiency group B: a split project's parts in processes of their own
PARTS_PER_CORES = 4     # one part at a time for every so many cores (each part's conversion starts workers of its own)
PARTS_MOST = 8          # parts converted at a time, at most
LOOSE_FIRST = os.environ.get("DESIGN_LOOSE_FIRST") == "1"   # a freeform piece lying on the surface beside it joins it before the segmentation, not after a whole one (_seeded_segmenter)
PARTS_FRONTS_FIRST = os.environ.get("DESIGN_PARTS_FRONTS_FIRST") == "1"   # every part's features read first, then each part finished once (_read_first)
READ_SHARE = 0.3        # share of the progress given to that first reading (29-30% of the seconds on a project of 34 parts, 10% on one of 3)
PARTS_SMALL_FIRST = os.environ.get("DESIGN_PARTS_SMALL_FIRST") == "1"   # a split project's parts converted smallest first (_work_order)
# (what a part's result gives the project's)
PART_KEYS = ("preset", "presets", "valid", "solids", "shells", "faces", "edges", "volume", "mesh_volume", "file_size",
             "fidelity", "checked", "check_ok", "checks", "repaired", "route") + (("threads",) if threadnames.ON else ())
# model units across (mm unless chosen otherwise) our front end works within: smaller,
# its 1e-4 mm weld crushes the shape (a 2 mm sphere came out in 16 faces); larger, its
# thread search's 0.02 mm bands run away (a 1e8 mm sphere asked for 303 GiB). A model
# outside goes to MMM's pipeline alone, which welds relative to the size
FRONT_SIZES = (0.1, 1e5)
# sizes that suggest the wrong unit: MMM's mesh check's note (meshcheck step 13), given
# here when our front end reads the file instead
UNIT_NOTE = (1.0, 3000.0)
FLAT = 1e-9         # a closed body enclosing less than this times the model's diagonal cubed: no volume
INSIDE_OWN = 0.99   # share of a feature's own corners that must pass its surface's domain test to use it
# our seeds against MMM's own segmentation where they are unsure (seeded_segmenter):
SURE_AREA = 0.98        # share of an area held by surfaces the corners state for the first segmentation to be sure there
PATCH_SEEDS = 3         # seeds of ours (threads aside) in one smooth area that call for the comparison
PATCH_CREASE_DEG = 30.0  # deg: a smooth area ends where triangles meet at more than this (as MMM's _find_sweeps)
SURE_SHARE = 0.99       # share of a seed's triangles MMM's own accept test must take for the seed to be sure
FALSE_SHARE = 0.5       # of a seed's area: taken by that test on less than this, the seed is compared however few are near it
EXACT_KINDS = ("plane", "cylinder", "cone", "sphere", "torus")     # the surfaces a designer draws
FREEFORM_SAVES = 0.75   # a way using freeform surfaces beats an all-exact one only with at most this share of its regions
ON_SURFACE = 0.25       # share of MMM's tolerance the mesh's corners may stand off its exact surfaces in an area for them to win there
MOTIF_GROUP = 0.05      # mm: cylinders whose radii lie this close are one recurrent motif's copies (_motifs)
MOTIF_ROUND = 0.05      # mm: round radii, on this grid, are tried first for a motif ...
MOTIF_ROUND_NEAR = 0.01 # mm: ... when the motif's own value lies this close to one
RADIUS_REFUTED = os.environ.get("DESIGN_RADIUS_REFUTED") == "1"  # (2026-12-28, standing on)... and not where the cylinder's own corners refute it (_refuted)
REFUTED_PLACES = 6      # the places round the axis a cylinder's corners must stand in before they can refute a radius: a circle rests on three
REFUTED_TWICE = 2.0     # a radius is refuted if it leaves the corners more than this many times as far off as their own does
LOOSE_WINS = 0.5        # a way whose area off the design is at most this share of the other's wins that cluster
ON_DESIGN = 0.002       # mm: a triangle whose corners are all this near its exact surface is on the design (see _off_design)
ON_DESIGN_SIZE = 2e-5   # ... or this share of the mesh's size, for a big part's float32 noise


class OurSurface:
    """One of our surface models as an MMM region surface ("freeform" to MMM: it builds
    the face on geom() and measures with distance()/normal()). normal() follows the OCC
    surface's own orientation, as MMM's freeform cells do, so a region's sense says which
    way the face is turned.

    distance() measures the surface the face is built on: our model's own distance where
    the point lies over geom()'s domain (inside, see _inside), and none at all (infinite)
    beyond it. The model alone is valid anywhere (a freeform height field extends its
    spline, a pipe measures to its end's ball), but geom() covers only the fitted patch and
    a margin: on the GPS case back a flat triangle of 119 mm2 lay within 0.1 mm of a
    freeform patch's model but 39 mm off its surface, MMM took it into that region, the
    face couldn't cover it, and the whole body (518 faces) was saved as 11,690 triangles."""

    kind = "freeform"
    rank = 5
    locked = True
    dev = 0.0

    def __init__(self, model, geom, flip, inside=None):
        self.model, self._geom, self.flip = model, geom, flip
        self.inside = inside

    def distance(self, P):
        P = np.atleast_2d(P)
        d = np.abs(self.model.signed(P))
        if self.inside is None:
            return d
        return np.where(self.inside(P), d, np.inf)

    def normal(self, P):
        return self.flip * self.model.normal(np.atleast_2d(P))

    def degenerate(self, ext):
        return False

    def same_as(self, o, tol, ext):
        return o is self

    def describe(self):
        return f"stl2curves {self.model.kind}"

    def geom(self):
        return self._geom


def quality(n):
    return next((q for top, q in AUTO_QUALITY_STEPS if n < top), 0.5)


def _cylinder_if_straight(a, d, c0, k, feature, mesh):
    """A cylinder, if it holds a straight-profiled feature's own points as well as its cone does, to the mesh's measured
    precision (precision.of_mesh(...).limit_e_or_scatter(), no fixed length); else None
    (DESIGN_CONE_CYLINDER=1). A cylinder fitted as a line of the radius along the axis keeps the noise of its fit in the
    slope: ABC 00003044's slot lips, r 0.762, reached the build as cones of slope 1e-11, their apexes 2e9 to 1.3e11 mm
    away, which the STEP would have carried as CONICAL_SURFACEs with those numbers. The simplest surface that fits is the
    right one."""
    facets = getattr(feature, "facets", None)
    if facets is None or not len(facets):
        return None
    P = mesh.pts[np.unique(mesh.tris[np.concatenate([mesh.ftris[f] for f in facets])])]
    if len(P) < 3:
        return None
    d = d / np.linalg.norm(d)
    h = (P - a) @ d
    rho = np.linalg.norm(P - a - np.outer(h, d), axis=1)
    r = 0.5 * float(rho.max() + rho.min())
    cone_off = float(np.abs(rho - (c0 + k * h)).max())
    # (the cylinder may miss the corners by the mesh's own measured precision more than the cone, not by a fixed length:
    # "as well as" read at what the file can state)
    slack = _flat_precision(mesh).limit_e_or_scatter()
    if r <= 0 or float(np.abs(rho - r).max()) > cone_off + slack:
        return None
    return mfit.Cylinder(a, d, r)


def _flat_precision(mesh):
    """The front end's mesh measured by precision.of_mesh on its own flat facets, kept on the mesh once worked out."""
    got = getattr(mesh, "_precision", None)
    if got is None:
        from mmm import precision
        got = precision.of_mesh(mesh.pts, mesh.tris, list(mesh.ftris), name="our mesh")
        try:
            mesh._precision = got
        except AttributeError:
            pass        # (a mesh that takes no attributes: measured again next time)
    return got


def mmm_surface(feature, mesh):
    """The MMM surface for one of our features, locked; None to leave its triangles to
    MMM (an N-sided blend, a surface that can't be made)."""
    m = feature.model
    if feature.kind == "blend" or m is None:
        return None
    flat = _thread_flat(m)
    if flat is not None:
        return flat
    prim = None
    if isinstance(m, F.Sphere):
        prim = mfit.Sphere(m.c, m.r)
    elif isinstance(m, F.Revolved):
        a, d = np.asarray(m.a, float), np.asarray(m.d, float)
        if m.line:
            c0, k = m.line
            if k == 0:
                prim = mfit.Cylinder(a, d, c0)
            else:
                prim = _cylinder_if_straight(a, d, c0, k, feature, mesh) if CONE_CYLINDER else None
                if prim is None:
                    z = -c0 / k              # the apex, where the profile meets the axis
                    # (MMM's cone opens along d from its apex: up the axis when the radius grows)
                    prim = mfit.Cone(a + z * d, d if k > 0 else -d, math.atan(abs(k)))
        else:
            rc, zc, r = m.circle
            centre = a + zc * d
            if rc == 0:
                prim = mfit.Sphere(centre, r)
                prim.axis = np.asarray(d, float)    # (the axis it was found round: cad._straight_where_two_rows, patch 102)
            else:
                # (a spindle, its centre circle inside its tube, stays ours: it can't be saved; a horn torus, R = r within what
                # the file states, is MMM's like any torus: fitting.ring_radius, shared with every other spindle test)
                ring = mfit.ring_radius(rc, r, _flat_precision(mesh).floor() if mfit.HORN_TORUS else 0.0)
                if ring is not None:
                    prim = mfit.Torus(centre, d, ring, r)
    if prim is not None:
        prim.locked = True
        return prim
    geom = _occ_surface(feature, mesh)
    if geom is None:
        return None
    return OurSurface(m, geom, _orientation(m, geom, mesh, feature), _inside(feature, mesh))


def _thread_flat(m):
    """A thread's crest or root flat as the designer's surface: a locked cylinder (a cone when the thread tapers), or None.

    A straight piece of a thread's profile whose two ends lie at one radius (threads._model_of makes a crest or root flat exactly
    flat when it is flat to the file's rounding) sweeps a helical band round a cylinder. Swept as a B-spline like the thread's other
    pieces (build._thread_surface), the designed cylinders the crests are (and a shank at the same radius) came out as B-splines:
    the judge counted them lost, 12-19% of the metric bolts' detail (m6x1x20, m8x125x25: about 0% as cylinders). MMM builds a locked
    cylinder through its own path, helical borders and all. The cost: a cylinder face can't wind past one turn, so a band of many
    turns becomes one face per turn (341board 273 -> 518 faces, mppt 206 -> 627, voltagefilter 335 -> 675, measured on the 399's
    50 threaded parts, 2026-11-09), which the owner accepted, with skittles-rotor's end face going freeform where its corner with the
    first band can't be met exactly (lost 1.9% -> 2.6%: a fitted face that can't reach the corner its exact neighbours define)."""
    from . import threads
    if getattr(m, "kind", None) != "thread" or type(m) is not threads.Flank or float(m.p[1]) != float(m.q[1]):
        return None
    th = m.thread
    a, d, rho = np.asarray(th.a, float), np.asarray(th.d, float), float(m.p[1])
    if not th.k:
        prim = mfit.Cylinder(a, d, rho)
    else:
        # (the profile's radii are reduced ones, at zref along the axis: the band's radius is rho + k (z - zref), nothing where it
        # reaches zero)
        prim = mfit.Cone(a + (th.zref - rho / th.k) * d, d if th.k > 0 else -d, math.atan(abs(th.k)))
    prim.locked = True
    prim.thread_land = True     # (cad._land_chords_let_off knows a land by it, under DESIGN_LAND_LETOFF)
    prim.thread_unsure = getattr(th, "unsure", False)       # (placed.py's word on it, for threadkept.own)
    return prim


def _inside(feature, mesh):
    """The test whether points lie over the domain of the OCC surface this feature's face
    is built on (_occ_surface), in the model's own parameters; None (no test) when the
    feature's own corners don't pass it (INSIDE_OWN): then the test, not the surface, is
    wrong, and the model's distance stands as before."""
    m = feature.model
    if m.kind == "thread":
        (u0, u1), (lo, hi) = build.thread_reach(feature)

        def test(P):
            s, _, U = m.place(P)
            return (s >= lo) & (s <= hi) & (U >= u0) & (U <= u1)
    elif hasattr(m, "inside"):
        test = m.inside
    else:
        return None
    tids = np.concatenate([mesh.ftris[f] for f in feature.facets])
    own = mesh.pts[np.unique(mesh.tris[tids])]
    try:
        if test(own).mean() < INSIDE_OWN:
            return None
    except Exception as fault:
        faults.caught(fault)
        return None
    return test


def _occ_surface(feature, mesh):
    """The OCC surface our builder cuts this feature's face from (None if it has none)."""
    from OCP.BRep import BRep_Tool
    m = feature.model
    try:
        if m.kind == "thread":
            return build._thread_surface(feature, m)
        if m.kind in ("freeform", "pipe", "extrusion"):
            face = m.face()
            return None if face is None else BRep_Tool.Surface_s(face)
    except Exception as fault:
        faults.caught(fault)
        return None
    return None


def _fit_surfaces(parts):
    """Fit the OCC surfaces of our freeform patches, pipes and extrusions in the worker
    processes, all at once, before the handover asks for them one by one (test12: 20 s
    of its 22.5 on one core). Each comes back in a BRep file (build._surface_to /
    _surface_from, as our builder hands them about); any that fails is fitted here."""
    models = [f.model for mesh, features, _ in parts for f in features
              if f.kind != "blend" and getattr(f.model, "kind", None) in ("freeform", "pipe", "extrusion")
              and getattr(f.model, "_surface", 0) is None]
    pool = workers.get() if len(models) > 1 else None
    if pool is None or not workers.same_numbers(pool):      # (2026-12-30: workers that round otherwise were taken without asking)
        return
    tmp = tempfile.mkdtemp(prefix="s2c_surfaces_")
    try:
        paths = [os.path.join(tmp, f"{i}.brep") for i in range(len(models))]
        futures = [pool.submit(build._surface_to, m, p) for m, p in zip(models, paths)]
        for m, p, future in zip(models, paths, futures):
            if faults.clean(future):
                build._surface_from(m, p)
    except Exception as fault:
        faults.caught(fault)
        workers.broken()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


PROJECT_ONCE = os.environ.get("EFF_PROJECT_ONCE") == "1"   # (third efficiency review finding 5) one projector a surface


def _orientation(model, geom, mesh, feature, n=24):
    """+1 when the model's normal() points the way the OCC surface's own normal does,
    else -1 (measured at a few of the feature's corners)."""
    from OCP.GeomAPI import GeomAPI_ProjectPointOnSurf
    from OCP.GeomLProp import GeomLProp_SLProps
    from OCP.gp import gp_Pnt
    tids = np.concatenate([mesh.ftris[f] for f in feature.facets])
    P = mesh.pts[np.unique(mesh.tris[tids])]
    P = P[np.linspace(0, len(P) - 1, min(n, len(P))).astype(int)]
    N = model.normal(P)
    votes = 0.0
    once = PROJECT_ONCE      # (EFF_PROJECT_ONCE: one projector for the votes, as freeform.approximate's checks)
    if once:
        u0, u1, v0, v1 = geom.Bounds()
        pr = GeomAPI_ProjectPointOnSurf()
        pr.Init(geom, u0, u1, v0, v1)
    for p, nm in zip(P, N):
        if once:
            pr.Perform(gp_Pnt(*map(float, p)))
        else:
            pr = GeomAPI_ProjectPointOnSurf(gp_Pnt(*map(float, p)), geom)
        if not pr.NbPoints():
            continue
        u, v = pr.LowerDistanceParameters()
        props = GeomLProp_SLProps(geom, u, v, 1, 1e-9)
        if props.IsNormalDefined():
            votes += float(np.dot(nm, props.Normal().Coord()))
    return 1.0 if votes >= 0 else -1.0


# ----------------------------------------------------------------------------
# Our bodies as MMM shells, our features as their regions
# ----------------------------------------------------------------------------


class _Body:
    """One body for MMM: its shells (outer first, then cavities), and for each shell
    the regions our features give it: [(surface, shell triangle numbers)]; part: which
    of our prepared parts it came from, alone: whether it is all of that part; pieces:
    which of the part's pieces (_shells_of) each shell is."""

    def __init__(self):
        self.shells, self.seeds, self.pieces = [], [], []
        self.part, self.alone = None, False


def _split_pinches(V, F):
    """Where more than two triangles share an edge (two parts of a body touching along
    it), each vertex gets one copy per fan of triangles joined through two-sided edges,
    so every edge is two-sided again and the shell closed, as MMM's own repair leaves it
    (ours keeps such edges: on a GPS case back, one edge 0.6 mm long shared by four
    triangles left MMM's shell open, and the merged result was saved as surfaces).
    Triangle rows stay as they are, so our features still map onto them."""
    topo = mio.EdgeTopology(V, F)
    if not topo.nonmanifold_he.any():
        return V, F
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    Fr = F.reshape(-1)
    h = np.nonzero(topo.twin >= 0)[0]
    t = topo.twin[h]
    h, t = h[h < t], t[h < t]

    def nxt(x):
        return 3 * (x // 3) + (x % 3 + 1) % 3

    # a shared edge's triangles pair up around it: each with its neighbour by angle across
    # a wedge of material (the side away from both their normals), the two parts touching
    # there kept apart. The pairs count as two-sided edges below, so the fans at both ends
    # of the edge agree (fans found at each end alone paired them crosswise on that case
    # back, which left the edge open)
    pairs = []
    nm = np.nonzero(topo.nonmanifold_he)[0]
    ends = np.stack([Fr[nm], Fr[nxt(nm)]], axis=1)
    _, group = np.unique(np.sort(ends, axis=1), axis=0, return_inverse=True)
    N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for g in range(group.max() + 1):
        hs = nm[group.reshape(-1) == g]
        if len(hs) % 2:
            continue
        p0 = V[Fr[hs[0]]]
        d = V[Fr[nxt(hs[0])]] - p0
        d = d / max(np.linalg.norm(d), 1e-30)
        u = np.cross(d, [1.0, 0.0, 0.0] if abs(d[0]) < 0.9 else [0.0, 1.0, 0.0])
        u /= np.linalg.norm(u)
        w = np.cross(d, u)
        opp = V[Fr[nxt(nxt(hs))]] - p0
        ang = np.arctan2(opp @ w, opp @ u)
        order = np.argsort(ang)
        hs, ang = hs[order], ang[order]
        best = None
        for shift in (0, 1):
            ks = [(k + shift) % len(hs) for k in range(0, len(hs), 2)]
            material = 0
            for k in ks:
                k2 = (k + 1) % len(hs)
                a0, a1 = ang[k], ang[k2] + (2 * np.pi if k2 <= k else 0.0)
                mid = 0.5 * (a0 + a1)
                m = np.cos(mid) * u + np.sin(mid) * w
                material += int(N[hs[k] // 3] @ m < 0) + int(N[hs[k2] // 3] @ m < 0)
            if best is None or material > best[0]:
                best = (material, ks)
        pairs += [(hs[k], hs[(k + 1) % len(hs)]) for k in best[1]]
    if pairs:
        pairs = np.array(pairs, dtype=np.int64)
        h, t = np.concatenate([h, pairs[:, 0]]), np.concatenate([t, pairs[:, 1]])
    # corner 3f+k is vertex F[f, k] in triangle f; a two-sided edge joins the corners
    # of its two vertices in its two triangles
    same = Fr[h] == Fr[t]
    i = np.concatenate([h, nxt(h)])
    j = np.concatenate([np.where(same, t, nxt(t)), np.where(same, nxt(t), t)])
    n = 3 * len(F)
    _, comp = connected_components(coo_matrix((np.ones(len(i), dtype=np.int8), (i, j)), shape=(n, n)),
                                   directed=False)
    key = Fr.astype(np.int64) * n + comp
    uk, inv = np.unique(key, return_inverse=True)
    return V[uk // n], inv.reshape(-1, 3)


def _shells_of(pts, tris):
    """The connected pieces of one of our bodies as MMM shells, each with the rows of
    tris it holds (in order, so triangle numbers map across)."""
    V, Fc = _split_pinches(*mio.compact(pts, tris))
    topo = mio.EdgeTopology(V, Fc)
    n, lab = mio.face_components(Fc, topo)
    out = []
    for c in range(n):
        rows = np.nonzero(lab == c)[0]
        Vs, Fs = mio.compact(V, Fc[rows])
        out.append((mio.Shell(Vs, Fs), rows))
    return out


def bodies_from(parts, groups, pts, pieces_of=None, tiny=False, left=None):
    """MMM bodies from our prepared parts, each with, for its shells, the locked regions
    our features give each (_Body.seeds). pieces_of: each part's pieces (_shells_of), if
    made already (route). tiny: the user keeps tiny loose pieces (_debris); left: a list given gets the pieces dropped."""
    bodies = []
    biggest = max(_area(pts, g) for g in groups)
    for gi, ((mesh, features, _), g) in enumerate(zip(parts, groups)):
        pieces = pieces_of[gi] if pieces_of is not None else _shells_of(pts, g)
        seeds = part_seeds(mesh, features, pts, g, pieces)
        made = _nest([p[0] for p in pieces], seeds)
        if left is not None:
            left += [b.shells[0] for b in made if _debris(b.shells[0], biggest, tiny)]
        made = [b for b in made if not _debris(b.shells[0], biggest, tiny)]
        for b in made:
            # (our own build of this part is a candidate for the body only when the
            # part is that one body)
            b.part, b.alone = gi, len(made) == 1
        bodies += made
    return bodies


def part_seeds(mesh, features, pts, g, pieces):
    """For each of a part's pieces (_shells_of), the locked regions our features give it:
    [(surface, piece triangle numbers)]."""
    # (our Mesh drops zero-area triangles: theirs map back through this)
    a, b, c = (pts[g[:, k]] for k in range(3))
    kept = np.nonzero(np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-12)[0]
    if len(kept) != len(mesh.tris) or not np.array_equal(g[kept], mesh.tris):
        raise RuntimeError("our mesh's triangles don't map onto the body's")
    where = np.empty((len(g), 2), dtype=np.int64)       # body row -> (piece, triangle)
    for i, (_, rows) in enumerate(pieces):
        where[rows, 0] = i
        where[rows, 1] = np.arange(len(rows))
    seeds = [[] for _ in pieces]
    for feature in features:
        surf = mmm_surface(feature, mesh)
        if surf is None:
            continue
        tids = kept[np.concatenate([mesh.ftris[f] for f in feature.facets])]
        for i in np.unique(where[tids, 0]):
            seeds[i].append((surf, where[tids[where[tids, 0] == i], 1]))
    held = {int(f) for feature in features for f in feature.facets}
    for f in mesh.__dict__.get("kept_flats", ()):
        # (DESIGN_STRADDLE_FILE, a flat facet beside a surface of ours whose corners the file states off it. Left open, it is grown over
        # by that surface at the loose tolerance before anything asks what it is)
        surf = None if f in held else _flat_of(mesh, f)
        if surf is not None:
            tids = kept[np.asarray(mesh.ftris[f])]
            i = int(where[tids[0], 0])
            seeds[i].append((surf, where[tids[where[tids, 0] == i], 1]))
    return seeds


def _flat_of(mesh, f):
    """One of our flat facets as a plane drawn as such, if the mesh states it (features._drawn_flat); or None."""
    got = F._drawn_flat(mesh, f)
    if got is None:
        return None
    surf = mfit.Plane(*got)
    surf.on_design = max(mcad.ON_PLANE, mcad.ON_PLANE_SIZE * float(np.linalg.norm(np.ptp(mesh.pts, axis=0))))
    return surf


def _loose_bodies(pts, loose, biggest, tiny=False, left=None):
    """(DESIGN_LOOSE_SAVED) The loose open surfaces repair set aside (repair.loose: their triangles on pts and
    the piece of each), each as an MMM body of one open shell, which the pipeline saves as a surface beside the solids. A bit
    MMM's reader would drop as debris is dropped here too (_debris; biggest: the largest body's area)."""
    out = []
    for q in np.unique(loose["piece"]):
        for shell, _ in _shells_of(pts, loose["tris"][loose["piece"] == q]):
            if _debris(shell, biggest, tiny):
                if left is not None:
                    left.append(shell)
            else:
                shell.loose = True      # (smooth.convert_body_smooth closes any other open shell before fitting it)
                out.append([shell])
    return out


def _area(pts, tris):
    a, b, c = (pts[tris[:, k]] for k in range(3))
    return float(np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() / 2)


def _debris(shell, biggest, tiny=False):
    """A loose piece MMM's reader drops (meshcheck.prepare_part): flat (no volume to
    speak of), or tiny beside the biggest piece. Rak N-USB has one of 12 triangles that
    no method could build, and its faceted copy cost faces (the biggest always stays).
    tiny: the user keeps tiny pieces ("Remove tiny floating pieces" is off): then size is no reason to drop one, and only what
    encloses nothing, so that no solid can be made of it, still goes."""
    a = _area(shell.V, shell.F)
    if a >= biggest:
        return False
    flat = shell.closed and abs(shell.volume) < 1e-9 * max(a, 1e-30) ** 1.5
    return (len(shell.F) < 4 and a < 0.01 * biggest) or flat or not tiny and a < 5e-5 * biggest


def _nest(shells, seeds):
    """Shells into bodies, as MMM's organise_bodies does: a shell inside no other is a
    body's outer shell (turned outward if it faces in); one inside another is a cavity
    of the smallest one around it if it faces the other way, else a body of its own.
    (Turning a shell round keeps its triangles' numbers, so the seeds still fit.)"""
    box = [(s.V.min(0), s.V.max(0)) for s in shells]

    def inside(j, i):
        return i != j and (box[i][0] <= box[j][0]).all() and (box[i][1] >= box[j][1]).all() \
            and abs(shells[i].volume) > abs(shells[j].volume)

    around = {j: [i for i in range(len(shells)) if inside(j, i)] for j in range(len(shells))}
    for j, s in enumerate(shells):
        if s.closed and not around[j] and s.volume < 0:
            shells[j] = mio.Shell(s.V, s.F[:, ::-1].copy())
    home = {}
    for j, s in enumerate(shells):
        if s.closed and around[j]:
            i = min(around[j], key=lambda i: abs(shells[i].volume))
            if (shells[i].volume > 0) != (s.volume > 0):
                home[j] = i
    bodies = {}
    for j in range(len(shells)):
        if j not in home:
            bodies[j] = _Body()
    for j in range(len(shells)):
        i = j
        while i in home:
            i = home[i]
        bodies[i].shells.append(shells[j])
        bodies[i].seeds.append(seeds[j])
        bodies[i].pieces.append(j)
    out = []
    for i, b in bodies.items():
        # (the outer shell first)
        k = b.shells.index(shells[i])
        b.shells.insert(0, b.shells.pop(k))
        b.seeds.insert(0, b.seeds.pop(k))
        b.pieces.insert(0, b.pieces.pop(k))
        out.append(b)
    return out


def seeded_segmenter(shell, seeds, tol, quality, report=NULL):
    """_seeded_segmenter, then each recurrent radius brought to one value (_motifs): _seeded_stage. With
    MM_S2C_CACHE set, a segmentation an earlier run of the same input saved is taken up when everything it depends
    on is the same, and this one is saved for the next (stages.segment): changes to the build alone are then tried
    without segmenting again."""
    if stages.FOLDER:
        return stages.segment(_seeded_stage, shell, seeds, tol, (quality,), report)
    return _seeded_stage(shell, seeds, tol, (quality,), report)


def _seeded_stage(shell, seeds, tol, more, report=NULL):
    """seeded_segmenter's work, in the form stages.segment calls (more: (quality))."""
    quality, = more
    seg = _seeded_segmenter(shell, seeds, tol, quality, report)
    if mcad._TURNED_NO_FOLD:
        # (a turned face whose profile folds. Asked of the finished segmentation, and made again whole with that face not read as
        # turned, so the file is what it would be without that one reading. One of 66 files has such a face; the others are not touched)
        folded = []
        for _ in range(UNFOLD_TRIES):
            found = seg.folded_turned()
            if not found:
                break
            folded += found
            report.log(f"{len(found)} turned face(s), {sum(len(f) for f in found)} triangles, had a profile that goes back on itself: the "
                       f"surfaces are looked for again without reading them as turned")
            seg = _seeded_segmenter(shell, seeds, tol, quality, report, no_turn=folded)
    _motifs(seg, report)
    if os.environ.get("DESIGN_TIERS") == "1" and os.environ.get("DESIGN_ROUND_RADII", "1") == "1":
        _round_radii(seg, report)
    return seg


def _round_radii(seg, report=NULL):
    """A radius within a hair of a round value becomes it (the design-intent prototype; measured in
    docs/design-intent/probes/patch_roundvalue86.py): the mesh's corners state a radius to about 1e-6 mm and
    cannot tell values closer than 1e-5, and designers' radii lie on a 0.001 mm grid three times in four. The
    surface keeps everything else it carries, and the change is kept only if it loses no triangle."""
    import copy
    grid = float(os.environ.get("DESIGN_ROUND_GRID", "0.001"))
    near = float(os.environ.get("DESIGN_ROUND_NEAR", "1e-5"))
    far = max(near, float(os.environ.get("DESIGN_ROUND_FAR", "1e-4")))
    moved = refused = 0
    # DESIGN_ROUND_ON_CORNERS=1 (2026-11-21): a radius brought to its round value must still sit on the corners that
    # stated it, axis included: the surface is solved on its stating corners only, and the rounding is kept only if
    # their median stays within the exact limit (the owner's rule on designed dimensions, from the corners' side)
    lim_ = float(getattr(seg, "exact_lim", 0.0) or 0.0)
    on_corners = os.environ.get("DESIGN_ROUND_ON_CORNERS") == "1" and lim_ > 0

    def round_of(v, reach):
        g = round(v / grid) * grid
        return g if 1e-12 < abs(g - v) <= reach and g > 0 else None

    def offered(r, reach):
        """The region's surface with its radii brought to the grid where they lie within `reach` of it (None: none
        does), and the corners it was measured on."""
        prim = r.prim
        new = copy.copy(prim)
        if r.kind == "torus":
            gR, gr = round_of(float(prim.R), reach), round_of(float(prim.r), reach)
            if gR is None and gr is None:
                return None, None
            new.R = float(prim.R) if gR is None else gR
            new.r = float(prim.r) if gr is None else gr
        else:
            g = round_of(float(prim.r), reach)
            if g is None:
                return None, None
            new.r = g
        P, _n, ok_, _w = seg.region_points(np.asarray(r.faces, dtype=np.int64), True)
        if on_corners:
            # (only the corners that state the surface: on it within ON_CORNERS_BAND exact limits. 00004627's r=9
            # cylinder held 79 of its 3,898 corners off it by up to 0.04 mm, from the freeform face beside it; the
            # axis solved on all of them at r = 9 moved 0.00025 mm off the designer's, its corners' median from
            # 3e-7 to 1.7e-4 mm (5.5 limits), and the torus beside it followed: two designer faces lost)
            P = P[ok_ & (np.abs(prim.distance(P)) <= ON_CORNERS_BAND * lim_)]
            if len(P) < 8:
                return None, None
        if r.kind == "cylinder":
            a_ = np.asarray(_axis_at_radius(P, prim.d, prim.a, new.r), float)
            new.a = a_ - (a_ @ prim.d) * prim.d
        return new, P

    def same(x, y):
        return all(abs(float(getattr(x, k)) - float(getattr(y, k))) <= 1e-12 for k in ("R", "r") if hasattr(x, k))

    for r in seg.regions:
        if r.kind not in ("cylinder", "sphere", "torus"):
            continue
        prim = r.prim
        new, P = offered(r, far)
        if new is None:
            continue
        close, _ = offered(r, near)
        if close is None or not same(new, close):
            # (a radius further off than the file's rounding: the corners must fit the round value no worse)
            m_new = float(np.median(np.abs(new.distance(P)))) if len(P) >= 8 else np.inf
            # (and the corners must state the round surface: on it within a quarter of the exact limit. A poorly
            # solved surface fits any value near it equally badly, and 14.9990 for a designer's 15 is worse than 14.99895)
            # (and they must TELL: twice as close to the round surface as to the solved one. On a short arc the axis
            # takes up any change of radius and the corners fit 14.999 and 15 alike: no statement, no rounding)
            tells_ = float(os.environ.get("DESIGN_ROUND_TELLS", "0.5"))
            if not (m_new <= tells_ * float(np.median(np.abs(prim.distance(P)))) and m_new <= 0.25 * float(getattr(seg, "exact_lim", 0.0) or 0.0)):
                new = close
        if new is None:
            continue
        if on_corners and float(np.median(np.abs(new.distance(P)))) > lim_:
            refused += 1
            continue
        faces = np.asarray(r.faces, dtype=np.int64)
        own_ok = seg.accept(prim, r.sense, faces)
        if bool((seg.accept(new, r.sense, faces) | ~own_ok).all()):
            r.prim = new
            moved += 1
    if moved:
        report.log(f"{moved} surface(s) a hair off a round radius brought to it")
    if refused:
        report.log(f"{refused} surface(s) a hair off a round radius kept their own: at the round value their corners "
                   f"would no longer lie on them")
    return moved


def _seeded_segmenter(shell, seeds, tol, quality, report=NULL, no_turn=()):
    """MMM's Segmenter for one shell, seeded with our features (_segment), checked where
    they are unsure against MMM's own segmentation (on demand).

    Our front end fits each piece within its own limit (0.1 mm by default) and commits
    greedily, with no step that merges pieces up; MMM fits to a tighter tolerance and
    merges the pieces of one fillet or sweep into one face, but shatters narrow bands we
    find whole. Locked, our pieces of a curving fillet kept MMM from its one face
    (cad_tube_fillet 30 faces where MMM alone makes 15, the cam 22 where it makes 8);
    offered unlocked they still steered it (36 and 77); dropped wholesale, MMM shattered
    the countersinks we had right (Front Lid 53 -> 134). So a smooth area (bounded by
    creases sharper than PATCH_CREASE_DEG) holding PATCH_SEEDS or more of our seeds,
    threads aside, one of them unsure (_sure), is segmented both ways, with our seeds and
    by MMM alone (those seeds left out), and the way _winner picks is kept there. Where
    nothing is unsure, it is as before. (On 17 parts: tube 30 -> 15, cam 22 -> 8, hook
    154 -> 109, liner 141 -> 93; Front Lid, the 608 bearing, test13 unchanged.)

    The choice is made cluster by cluster inside the compared areas (see _clusters, _winner):
    one smooth area can hold both a slot's plane only MMM finds and a blended corner only we
    have whole (a Raspberry Pi case's whole inside was one area, won whole by MMM, which
    shredded the corners)."""
    held, early = _Held(report), [None]

    def ask(seg):
        early[0] = _loose_onto_exact(seg, seeds)
        return early[0] is not None
    # (DESIGN_LOOSE_FIRST: which pieces lie on the surface beside them is asked as soon as the pass has marked our surfaces
    # that the corners state, and if any does, the pass ends there: it was finished before, 1,288 s on 26 parts, only to be
    # made again. On the parts tried the answer there is the one after the whole pass; where it is no, that one is still
    # asked, as before)
    A = _segment(shell, seeds, tol, quality, held, no_turn=no_turn, ask=ask if LOOSE_FIRST else None)
    joined = early[0] if early[0] is not None else _loose_onto_exact(A, seeds)
    if joined is not None:
        seeds, n = joined
        report.log(f"{n} freeform piece(s) found lie exactly on the surface beside them, so they join it")
        held = _Held(report)
        A = _segment(shell, seeds, tol, quality, held, no_turn=no_turn)
    comp = _smooth_areas(A)
    where = [int(np.bincount(comp[np.asarray(f, dtype=np.int64)]).argmax()) for _, f in seeds]
    count, unsure, loose, false = {}, set(), set(), set()
    for i, (surf, faces) in enumerate(seeds):
        if _thread(surf):
            continue
        a = where[i]
        count[a] = count.get(a, 0) + 1
        if a not in unsure and not _sure(A, surf, faces):
            unsure.add(a)
        if _freeform(surf):
            loose.add(a)
        if a not in false and _false_fit(A, surf, faces):
            false.add(a)
    # (an area holding a freeform piece of ours is compared too, however few pieces it
    # has: a Raspberry Pi case's port frame, chamfer planes and corner cones, was one
    # freeform piece, and never compared)
    areas = {a for a in unsure if count[a] >= PATCH_SEEDS or a in loose or a in false}
    if areas and os.environ.get("DESIGN_TIERS") == "1" and os.environ.get("DESIGN_SURE_A", "0") == "1":      # (tried: skipping costs quality; see below)
        # (design-intent prototype: second checks only on demand. Where the first segmentation holds an area by
        # surfaces the mesh's corners state, exact ones and the sketch step's, it is sure, and nothing is compared)
        stated = np.zeros(len(A.F), dtype=bool)
        for reg in A.regions:
            if getattr(reg.prim, "exact", None) is not None or getattr(reg.prim, "stated", False):
                stated[np.asarray(reg.faces, dtype=np.int64)] = True
        sure = set()
        for a in areas:
            t = comp == a
            if float(A.fa[t & stated].sum()) >= SURE_AREA * float(A.fa[t].sum()):
                sure.add(a)
        if sure:
            report.log(f"In {len(sure)} of {len(areas)} smooth area(s) our first surfaces looked unsure, but the segmentation there "
                       f"rests on surfaces the mesh's corners state, so no second one is tried")
            areas -= sure
    if areas and B_WHEN >= 1:
        # (EFF_B_WHEN) Where the first segmentation already holds an area by exact surfaces on the design, the second
        # has nothing to win but a tie: of 241 such areas in the whole easy set's log (compare/abc/dl_gate_areas),
        # the second "won" 16, on two parts (00001765, 00005833), each one exact torus of 10 to 31 triangles
        # exchanged for one exact torus.
        off_0 = _off_design(A)
        held_a = {a for a in areas if _census(A, np.nonzero(comp == a)[0], off_0)[1]}
        if held_a:
            report.log(f"In {len(held_a)} of {len(areas)} smooth area(s) our first surfaces looked unsure, but the first "
                       f"segmentation holds them by exact surfaces on the design, so no second one is tried there")
            areas -= held_a
    if not areas:
        held.replay()
        return A
    mine = {i for i, (surf, _) in enumerate(seeds) if where[i] in areas and not _thread(surf)}
    held_b = _Held(report)
    seeds_b = [s for i, s in enumerate(seeds) if i not in mine]
    if os.environ.get("DESIGN_TIERS") == "1" and os.environ.get("DESIGN_SEED_B", "1") == "1":
        # (design-intent prototype: what the first segmentation proved, surfaces the mesh's corners state, the second
        # starts from, and works only on the rest)
        own = {id(surf) for surf, _ in seeds_b}
        proved = [(reg.prim, np.asarray(reg.faces, dtype=np.int64)) for reg in A.regions
                  if len(reg.faces) and id(reg.prim) not in own
                  and (getattr(reg.prim, "exact", None) is not None or getattr(reg.prim, "stated", False))]
        seeds_b = proved + seeds_b
    claim = None
    if B_LOG or (B_WHEN >= 2 and B_DRY > 0):
        # (each triangle's compared area, or -1: the second segmentation's claim counts its seeds by area)
        claim = (np.where(np.isin(comp, sorted(areas)), comp, -1), B_DRY if B_WHEN >= 2 else 0, B_LOG)
    t_b = time.perf_counter()
    B = _segment(shell, seeds_b, tol, quality, held_b, no_turn=no_turn, claim=claim)
    t_b = time.perf_counter() - t_b
    cluster, compared = _clusters(A, B, comp, areas)
    off_a, off_b = _off_design(A), _off_design(B)
    theirs = np.zeros(int(cluster.max()) + 1, dtype=bool)
    for c in compared:
        t = np.nonzero(cluster == c)[0]
        theirs[c] = _winner(_census(A, t, off_a), _census(B, t, off_b), _on_surfaces(B, t)) == "mmm"
    won = int(theirs.sum())
    report.log(f"In {len(areas)} smooth area(s) the first surfaces found were unsure, so a second segmentation was "
               f"tried there as well: of {len(compared)} groups of surfaces, the second was kept in {won}, "
               f"the first in {len(compared) - won}"
               # (its own lines are dropped where it wins only some groups: 338 s of a nut's 416 went by with no line naming them)
               + (f"; it took {t_b:.1f} s" if os.environ.get("EFF_TURNED_ASK") == "1" else ""))
    if not won:
        held.replay()
        return A
    (held_b if won == len(compared) else held).replay()
    return _compose(A, B, cluster, theirs)


def _loose_onto_exact(A, seeds):
    """(seeds with each freeform piece of ours that lies on a neighbouring exact seed's surface
    given to that seed, how many) or None when there is none.

    A designed surface whose end our feature finding didn't reach leaves a band of its own
    triangles as a freeform piece, and one freeform piece makes its whole smooth area unsure
    and compared, where MMM's segmentation can shred what was right (the feeding tube: as STL,
    81 triangles at the tangent end of a bend, on its torus within 0.000001 mm and all taken by
    MMM's accept test, were left as a freeform piece, the area was compared and the bend came
    out as 26 cylinders, 37 faces; as 3MF, the same mesh rounded 0.000007 mm differently, the
    torus took them: 20 faces). A piece goes whole, to the neighbour whose surface MMM's own
    accept test takes at least SURE_SHARE of its triangles on, the one taking most."""
    owner = np.full(len(A.F), -1, dtype=np.int64)
    for j, (_, faces) in enumerate(seeds):
        owner[np.asarray(faces, dtype=np.int64)] = j
    into = {}
    for i, (surf, faces) in enumerate(seeds):
        if not _freeform(surf):
            continue
        faces = np.asarray(faces, dtype=np.int64)
        near = owner[A.nb[faces].reshape(-1)]
        best = None
        for j in np.unique(near[(near >= 0) & (near != i)]).tolist():
            sj, fj = seeds[j]
            if isinstance(sj, OurSurface) or _thread(sj) or j in into:
                continue
            fj = np.asarray(fj, dtype=np.int64)
            share = float(A.accept(sj, A.sense_of(sj, fj), faces).mean())
            if share >= SURE_SHARE and (best is None or share > best[0]):
                best = (share, j)
        if best is not None:
            into[i] = best[1]
    if not into:
        return None
    out = [[surf, np.asarray(faces, dtype=np.int64)] for surf, faces in seeds]
    for i, j in into.items():
        out[j][1] = np.concatenate([out[j][1], out[i][1]])
    return [(surf, faces) for k, (surf, faces) in enumerate(out) if k not in into], len(into)


def _motifs(seg, report=NULL):
    """Recurrent motifs: a designer draws many holes, bosses and fillets at one radius, and MMM fits
    each copy on its own, a few hundredths apart (x-end-idler: 11 cylinders drawn at 3.0 mm came out
    from 2.95 to 3.04). Each of MMM's cylinders (ours, locked, are already equalised by
    features.snap and never moved here) is offered its motif's value: the median radius of every
    cylinder in the part within MOTIF_GROUP of its own, ours included, or the round value on
    MOTIF_ROUND's grid when that median lies within MOTIF_ROUND_NEAR of one. The cylinder keeps its
    axis direction, its axis line is refitted at that radius, and the change is kept only if MMM's
    accept test still takes all its triangles. The group, not whichever side found a copy, is the
    reference: copying the values of our locked surfaces pulled the knob's exact 0.3 mm surfaces to
    0.298. On the designers' own parts, the share of our cylinders at a radius the designer used
    went 69 -> 77% (x-end-idler), 57 -> 64% (el-box cover), 49 -> 83% (knob), with faces and
    closeness to the mesh unchanged.

    (DESIGN_RADIUS_REFUTED) A radius the cylinder's own corners refute is not laid on it (_refuted). The lengths above
    are in the file's unit and accept's tolerance is a share of the part's size, so on ABC 00006562 nine cylinders
    drawn at 0.4 pi (1.256637), each with 26 corners within 0.57 of the file's limit, were saved at 1.25, 24 limits off."""
    regs = seg.regions
    cyl = [r for r in regs if r.kind == "cylinder"]
    if len(cyl) < 2:
        return 0
    radii = np.array([float(r.prim.r) for r in cyl])
    moved = kept = 0
    for r in cyl:
        if mcad._locked(r.prim):
            continue
        own = float(r.prim.r)
        group = radii[np.abs(radii - own) <= MOTIF_GROUP]
        if len(group) < 2:
            continue
        value = float(np.median(group))
        rounded = round(value / MOTIF_ROUND) * MOTIF_ROUND
        tries = ([rounded] if abs(rounded - value) <= MOTIF_ROUND_NEAR else []) + [value]
        exact = getattr(r.prim, "exact", None)
        if exact is not None and not (float(group.min()) <= rounded <= float(group.max())):
            tries = [value]         # (a round value the copies' own readings do not reach is a guess)
        own_ok = None
        faces = np.asarray(r.faces, dtype=np.int64)
        P = None
        refused = False
        for v in tries:
            if abs(v - own) < 1e-9:
                break
            if P is None:
                P = seg.region_points(faces, True)[0]
            new = mfit.Cylinder(_axis_at_radius(P, r.prim.d, r.prim.a, v), r.prim.d, v)
            if RADIUS_REFUTED and _refuted(r.prim, new, P, seg._turned_limit()):
                refused = True
                continue
            if exact is not None:
                new.exact = exact       # (so the test below asks its corners at the exact limit)
                if own_ok is None:
                    own_ok = seg.accept(r.prim, r.sense, faces)
                took = bool((seg.accept(new, r.sense, faces) | ~own_ok).all())      # (it loses no triangle)
            else:
                took = bool(seg.accept(new, r.sense, faces).all())
            if took:
                r.prim = new
                moved += 1
                break
        kept += refused
    if moved:
        report.log(f"{moved} cylinder(s) brought to the radius their copies share (a designer's recurring "
                   "hole, boss or fillet size)")
    if kept:
        report.log(f"{kept} cylinder(s) not brought to a round or shared radius near theirs: the mesh's own corners "
                   "say it is another")
    return moved


def _refuted(own, new, P, lim):
    """Whether the corners P of a cylinder refute the radius of `new` and state that of `own` (one axis direction): all
    lie within lim (the file's precision, 8 floors) of own, one lies past it from new, and more than REFUTED_TWICE times
    as far as the worst does from own. A right radius leaves its corners within about a floor, so neither rounding (0.5
    against 0.500011: 1.06 limits and 0.99) nor a short arc, on which the axis takes up a change of radius, refutes one.
    Corners in fewer than REFUTED_PLACES places round the axis (a hole's two rims are one) say nothing: any three
    places have a circle of their own."""
    at_own = float(own.distance(P).max())
    if at_own > lim or float(new.distance(P).max()) <= max(lim, REFUTED_TWICE * at_own):
        return False
    u, v = mfit.perp_basis(own.d)
    turn = np.sort(np.arctan2((P - own.a) @ v, (P - own.a) @ u)) * float(own.r)
    gaps = np.diff(np.append(turn, turn[0] + 2 * np.pi * float(own.r)))
    return int((gaps > 2 * lim).sum()) >= REFUTED_PLACES


def _axis_at_radius(P, d, a0, r, iters=8):
    """The axis line, in direction d, that puts the points P at distance r from it, near a0 (Gauss-Newton
    on the axis's offset across d)."""
    u, v = mfit.perp_basis(d)
    Q = np.c_[(P - a0) @ u, (P - a0) @ v]
    c = np.zeros(2)
    for _ in range(iters):
        D = Q - c
        rho = np.maximum(np.linalg.norm(D, axis=1), 1e-12)
        step = np.linalg.lstsq(-D / rho[:, None], -(rho - r), rcond=None)[0]
        c = c + step
        if np.linalg.norm(step) < 1e-10:
            break
    return a0 + c[0] * u + c[1] * v


def _clusters(A, B, comp, areas):
    """Which triangles belong together for choosing between the segmentations: (each triangle's
    cluster, or -1 where one way left it unlabelled; the clusters to compare).

    B is MMM's run over the whole shell with our seeds of the compared areas left out, and
    MMM's region growing is global, so B also differs from A in areas that were never
    compared, unchecked. Taken whole, it replaced our segmentation there too: on the P1S
    chute, B's version of the slide, two designed planes meeting at 20 deg that A had as two
    planes, was one freeform region 2.2 mm off the mesh (97.5% of the surface within 0.1 mm).
    Cutting each region at the area's border instead left pieces down to one triangle on
    both sides (Rak Uni: 76 regions cut, 43 failing at once, so the part fell back to flat
    facets; 2026-11-02). So regions of A and B sharing a triangle belong together, a cluster
    being a set of triangles that both ways divide into whole regions. A cluster is compared
    when most of its area lies in the compared areas, and those that aren't stay ours."""
    na, nb = len(A.regions), len(B.regions)
    both = (A.label >= 0) & (B.label >= 0)
    links = sparse.coo_matrix((np.ones(int(both.sum())), (A.label[both], B.label[both] + na)),
                              shape=(na + nb, na + nb))
    _, of_region = connected_components(links, directed=False)
    cluster = np.full(len(A.F), -1, dtype=np.int64)
    cluster[both] = of_region[A.label[both]]
    inside = np.isin(comp, np.fromiter(areas, dtype=np.int64))
    n = int(of_region.max()) + 1
    area = np.bincount(cluster[both], A.fa[both], minlength=n)
    area_in = np.bincount(cluster[both], A.fa[both] * inside[both], minlength=n)
    return cluster, np.nonzero(area_in > 0.5 * area)[0].tolist()


def _compose(A, B, cluster, theirs):
    """One segmentation: each cluster (see _clusters) all MMM's (B) where theirs, else all ours
    (A), without cutting a region of either."""
    na = len(A.regions)
    both = cluster >= 0
    of_region = np.full(na + len(B.regions), -1, dtype=np.int64)
    of_region[A.label[both]] = cluster[both]
    of_region[B.label[both] + na] = cluster[both]
    label = np.full(len(A.F), -1, dtype=np.int64)
    regions = []
    for src, base, side in ((A, 0, False), (B, na, True)):
        for k, reg in enumerate(src.regions):
            c = of_region[base + k]
            # (a region all of whose triangles the other way left unlabelled is in no cluster: ours)
            if bool(theirs[c]) == side if c >= 0 else not side:
                label[np.asarray(reg.faces, dtype=np.int64)] = len(regions)
                regions.append(reg)
    A.label, A.regions = label, regions
    return A


class _Held:
    """A report that holds a trial segmentation's messages (its progress goes through), to
    be passed on only if that segmentation is the one kept."""

    def __init__(self, report):
        self.report, self.calls = report, []

    def __getattr__(self, name):
        if name in ("progress", "stage", "step", "section"):
            return getattr(self.report, name)

        def hold(*a, **k):
            self.calls.append((name, a, k))
        return hold

    def replay(self):
        for name, a, k in self.calls:
            getattr(self.report, name)(*a, **k)


def _thread(surf):
    return getattr(getattr(surf, "model", None), "kind", None) == "thread"


def _freeform(surf):
    return isinstance(surf, OurSurface) and getattr(getattr(surf, "model", None), "kind", None) == "freeform"


def _exact(reg):
    """A surface a designer draws, of MMM's own types (not a wrapped approximation of ours), or (design-intent
    prototype, 2026-11-12) one the mesh's corners state, whatever its type: an extruded curve from the sketch step."""
    if getattr(reg.prim, "stated", False):
        return True
    return reg.kind in EXACT_KINDS and not isinstance(reg.prim, OurSurface)


def _stated_limit(seg):
    """Design-intent prototype. With the two tiers on, how near its surface a corner that states it lies: the
    mesh's own measured accuracy. None otherwise (the fixed limits as before)."""
    if os.environ.get("DESIGN_TIERS") != "1" or os.environ.get("DESIGN_CHOOSER_STATED", "1") != "1":
        return None
    lim = getattr(seg, "exact_lim", None)
    return float(lim) if lim else None


def _on_surfaces(seg, tris):
    """Whether every region among the triangles is an exact surface with the mesh's corners on
    it (within ON_SURFACE of the tolerance): a CAD export's vertices lie on the surfaces its
    designer drew, so there they are those surfaces, however many (a chamfered port frame:
    4 planes and 4 cones, 0.0000 and 0.0033 mm, against one freeform piece of ours)."""
    labels = seg.label[tris]
    found = False
    for r in np.unique(labels[labels >= 0]).tolist():
        reg = seg.regions[r]
        if not _exact(reg):
            return False
        corners = seg.V[np.unique(seg.F[tris[labels == r]])]
        stated = _stated_limit(seg)
        if stated is not None and not getattr(reg.prim, "stated", False):
            if float(np.max(seg._stated_d(reg.prim, tris[labels == r], stated))) > stated:
                return False
        elif float(reg.prim.distance(corners).max()) > ON_SURFACE * seg.tol:
            return False
        found = True
    return found


def _off_design(seg):
    """Each triangle: is it off the designer's surfaces? A CAD export puts every corner on the
    true surface, so a triangle with a corner off its surface by more than ON_DESIGN isn't on
    one, whatever the surface's type: that exact surface was forced onto it, inside MMM's
    tolerance. Freeform surfaces never count as on it. At a Raspberry Pi case's blended corner
    both ways are off the design there, MMM's 20 small planes and tilted cylinders (0.01 to
    0.04 mm) as much as our one freeform piece; its slots' flat floors are on it only in MMM's
    way, its frames' corner cones only in ours (0.0000 mm, against tilted cylinders). Nor is a
    triangle on a surface its middle strays from, by MMM's own test (Segmenter.face_error): a
    torus through head's three rings of corners holds every one of them."""
    off = np.ones(len(seg.F), dtype=bool)
    near = max(ON_DESIGN, ON_DESIGN_SIZE * float(np.linalg.norm(np.ptp(seg.V, axis=0))))
    stated = _stated_limit(seg)
    for reg in seg.regions:
        faces = np.asarray(reg.faces, dtype=np.int64)
        if len(faces) and _exact(reg):
            if stated is not None and not getattr(reg.prim, "stated", False):
                # (the mesh's own accuracy, measured: a simple surface its corners don't state isn't the design)
                far = np.asarray(seg._stated_d(reg.prim, faces, stated)) > stated
            else:
                d = np.asarray(reg.prim.distance(seg.V[seg.F[faces].ravel()])).reshape(-1, 3)
                far = d.max(axis=1) > near
            off[faces] = far | ~np.isfinite(seg.face_error(reg.prim, reg.sense, faces)[0])
    return off


def _sure(seg, surf, faces):
    """Whether one of our seeds is sure: an exact surface that MMM's own accept test, at
    its tolerance, takes at least SURE_SHARE of the triangles of (our approximating
    surfaces, freeform patches, pipes and extrusions, never are)."""
    if isinstance(surf, OurSurface):
        return False
    faces = np.asarray(faces, dtype=np.int64)
    if (os.environ.get("DESIGN_TIERS") == "1" and os.environ.get("DESIGN_SURE_STATED", "1") == "1"
            and getattr(seg, "exact_lim", None) and len(faces) >= 4
            and getattr(surf, "kind", None) in ("cylinder", "cone", "sphere", "torus") and not hasattr(surf, "geom")):
        # (design-intent prototype: on a mesh whose corners state its surfaces, a curved surface of ours that the
        # exact claim did not take is not stated by them. The surface now holding most of the seed's triangles is
        # asked, because the claim may have solved it again.)
        lab = seg.label[faces]
        lab = lab[lab >= 0]
        if not lab.size:
            return False
        now = seg.regions[int(np.bincount(lab).argmax())].prim
        if getattr(now, "kind", None) in ("cylinder", "cone", "sphere", "torus") and getattr(now, "exact", None) is None:
            return False
    return float(seg.accept(surf, seg.sense_of(surf, faces), faces).mean()) >= SURE_SHARE


def _false_fit(seg, surf, faces):
    """Whether one of our exact seeds holds its corners and little else: MMM's accept test takes under FALSE_SHARE of
    its area. A torus always passes through three rings of corners, so head's cylinder and cone, 9 and 7 mm long and
    0.21 mm from it between their corners, came in as one torus, and it went to B-splines when the fit check threw it
    out. Only a comparison can settle it, however few seeds are near: the Pi case's corner sphere fails the same
    test with its corners exactly on the surface, and nothing better is there to replace it."""
    if isinstance(surf, OurSurface):
        return False
    faces = np.asarray(faces, dtype=np.int64)
    area = seg.fa[faces]
    return float(area[seg.accept(surf, seg.sense_of(surf, faces), faces)].sum()) < FALSE_SHARE * float(area.sum())


def _smooth_areas(seg):
    """Each triangle's smooth area: connected across edges whose triangles meet at less
    than PATCH_CREASE_DEG (as MMM's _find_sweeps cuts its patches)."""
    from scipy import sparse
    from scipy.sparse.csgraph import connected_components
    nf = len(seg.F)
    rows = np.repeat(np.arange(nf), 3)
    cols = seg.nb.reshape(-1)
    m = cols >= 0
    smooth = m.copy()
    smooth[m] = (seg.fn[rows[m]] * seg.fn[cols[m]]).sum(1) >= math.cos(math.radians(PATCH_CREASE_DEG))
    G = sparse.coo_matrix((np.ones(int(smooth.sum()), np.int8), (rows[smooth], cols[smooth])), shape=(nf, nf))
    return connected_components(G, directed=False)[1]


def _census(seg, tris, off):
    """Among the triangles: (how many regions, whether all of those are exact surfaces with the
    mesh's corners on them, the area off the design, _off_design). Only surfaces on the design
    count as exact here: a way that forced exact pieces onto a blend gets no credit for their
    type (a Raspberry Pi case's end wall: its four corners differed by this alone, two torn,
    two clean, 8 regions of ours against 10 and 11 of MMM's)."""
    labels = seg.label[tris]
    regions = np.unique(labels[labels >= 0]).tolist()
    away = float(seg.fa[tris[off[tris]]].sum())
    return (len(regions), away == 0.0 and all(_exact(seg.regions[r]) for r in regions), away)


def _winner(ours, theirs, theirs_on_surfaces=False):
    """Which way a cluster keeps, "ours" or "mmm", from each way's census (regions, all exact
    and on the design, area off the design): the fewer regions, except that a way made only of
    exact surfaces on the design (what a designer draws, and what edits well) beats one that
    isn't unless that one has at most FREEFORM_SAVES of its regions. A tie keeps ours, as before. Before
    the counts, the way leaving at most LOOSE_WINS as much of the cluster off the design wins.
    MMM's way wins outright where its exact surfaces hold the mesh's corners
    (theirs_on_surfaces, see _on_surfaces) and ours uses freeform: the designer's surfaces,
    however many."""
    (na, ea, la), (nb, eb, lb) = ours, theirs
    if eb and not ea and theirs_on_surfaces:
        return "mmm"
    # the way that leaves less of the area off the design keeps closer to it, whatever its
    # count of regions (Tuna and Duvdivan, 2026-11-01: fewer faces isn't the aim; toolbox
    # Body474 kept 11 freeform pieces of ours over MMM's cylinders on a count). Measured on the
    # mesh's corners, not by surface type: exact pieces forced onto a blend are no more the
    # design than a freeform face over it, only more faces
    if lb <= LOOSE_WINS * la and la > 0:
        return "mmm"
    if la <= LOOSE_WINS * lb and lb > 0:
        return "ours"
    if ea and not eb:
        return "mmm" if nb <= FREEFORM_SAVES * na else "ours"
    if eb and not ea:
        return "ours" if na <= FREEFORM_SAVES * nb else "mmm"
    return "mmm" if nb < na else "ours"


def _accuracy(body):
    """How far a body's mesh corners stand off the curved surfaces our features found on it, in
    the model's unit: the worst corner of each, the most of the curved area lying within it
    (ACCURATE_SHARE). None with no such surfaces to tell. A CAD export's are a few microns off,
    whatever its triangles' size; a scan's are its noise. Measured, so it needs no guess at
    the kind of mesh."""
    off, area = [], []
    for shell, seeds in zip(body.shells, body.seeds):
        a, b, c = (shell.V[shell.F[:, k]] for k in range(3))
        fa = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
        for surf, faces in seeds:
            if isinstance(surf, OurSurface) or surf.kind not in ("cylinder", "cone", "sphere", "torus"):
                continue
            faces = np.asarray(faces, dtype=np.int64)
            off.append(float(surf.distance(shell.V[np.unique(shell.F[faces])]).max()))
            area.append(float(fa[faces].sum()))
    if not off:
        return None
    order = np.argsort(off)
    run = np.cumsum(np.array(area)[order])
    return float(np.array(off)[order][int(np.searchsorted(run, ACCURATE_SHARE * run[-1]))])


def _segment(shell, seeds, tol, quality, report=NULL, claim=None, ask=None, no_turn=()):
    """MMM's Segmenter for one shell, our regions in first (locked, grown into the
    neighbouring triangles that fit them by MMM's own test), then MMM's run over the rest.
    ask: a question put to the segmenter once it has marked our surfaces; a yes ends the pass there.
    no_turn: triangles of faces not to be read as turned (Segmenter._not_turned)."""
    seg = mcad.Segmenter(shell.V, shell.F, shell.topo, tol, report)
    seg.detail = quality
    seg.no_turn = list(no_turn)
    # (no seeds on known axes here: our features hold those surfaces already, and the extra
    # hypotheses cost Solar Panel Bracket Large its CAD faces; see mmm/cad.py, b13 note)
    seg.known_axes = False
    for surf, faces in seeds:
        faces = np.asarray(faces, dtype=np.int64)
        faces = faces[seg.label[faces] < 0]
        if not len(faces):
            continue
        sense = seg.sense_of(surf, faces)
        seg.label[faces] = len(seg.regions)
        seg.regions.append(mcad.Region(surf, faces, sense))
    for rid, reg in enumerate(list(seg.regions)):
        grown, _ = seg.grow(reg.prim, reg.sense, reg.faces, refit=False)
        new = grown[seg.label[grown] < 0]
        if len(new):
            seg.label[new] = rid
            reg.faces = np.concatenate([reg.faces, new])
    if claim is not None:
        seg.claim_dry = dict(area=claim[0], most=claim[1], log=claim[2], dry={}, seen={}, stopped=set(), left=0)
    seg.ask_first = ask
    seg.run()
    seg.ask_first = None
    return seg


# ----------------------------------------------------------------------------
# The front end handed to MMM's pipeline
# ----------------------------------------------------------------------------


ACCURATE_SHARE = 0.75   # of a body's curved area, in surfaces whose corners lie this close: the mesh's accuracy (_accuracy)
OPEN_CHOICE = os.environ.get("DESIGN_OPEN_CHOICE") == "1"   # _mended on a file that states no volume (_states_volume, _surface_off)
PLATE_FALLBACK = os.environ.get("DESIGN_PLATE_FALLBACK") == "1"   # (2026-12-28, standing on) convert_file
PARTS_MM = os.environ.get("DESIGN_PARTS_MM") == "1"   # (2026-12-28, standing on) _convert_parts
OTHER_EXACT = os.environ.get("DESIGN_OTHER_EXACT") == "1"   # _convert_other hands the file's own numbers on
UNFOLD_TRIES = 3    # times a shell is segmented again because a turned face came out folded (_seeded_stage)
WRECKED = 0.02      # our repair moving the enclosed volume more than this share: try MMM's


def _signed_volume(pts, tris):
    a, b, c = (pts[tris[:, k]] for k in range(3))
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)


class _Route:
    """The method for each of our bodies, chosen before any feature is looked for (called
    by convert.prepare with the bodies as split): which to look for features in.

    --preset cad: every body (a mechanical part: our features, then MMM's segmentation of
    the rest). --preset smooth: none (an artistic model: smooth surfaces only). Auto: MMM's own choice per body
    (pipeline.choose_preset_body: flat faces, one motion sweeping the curved surface, one
    surface a shell), as MMM alone makes it; a body routed to smooth surfaces is looked
    at only if they don't follow its mesh and CAD faces are tried (later). Before, any
    body we found anything in was forced to CAD: on organic_metaballs a patchwork of 342
    analytic pieces in 128 s, where MMM alone made 348 smooth surfaces in 17 s.
    pieces[k]: part k's pieces (_shells_of), made here and kept for bodies_from; want[k]:
    whether part k is looked at."""

    def __init__(self, opts, report, path=None):
        self.opts, self.report, self.path = opts, report, path
        self.pieces = self.want = None
        self.file_case = self.trays = None
        self.seconds = 0.0
        self.labels = None      # (each body's part label, set by convert.prepare before the call: a 3MF plate's object)

    def __call__(self, pts, groups):
        self.pieces = [_shells_of(pts, g) for g in groups]
        self.want = self._choose(pts, groups)
        self._book(pts, groups, self.labels)
        return self.want

    def _book(self, pts, groups, labels):
        """Report-only: the file's case, its objects' (a 3MF plate's, by each body's part label, or
        the one a split part was handed) and each body's, and each body's tray (booking.py). A booking that fails
        leaves the engine as adopted, and says so."""
        t0 = time.perf_counter()
        try:
            file = booking.file_case(self.path, precision.file_writer(),
                                     [w for o in _PLATE_OBJECTS[0] or [] for w in o[4]])
            obj = booking.handed_object()
            if obj is not None:
                parents = [obj] * len(groups)
            elif labels is not None and _PLATE_OBJECTS[0]:
                made, parents = {}, []
                for lab in labels:
                    o = next((o for o in _PLATE_OBJECTS[0] if lab is not None and o[1] <= lab < o[2]), None)
                    if o is None:
                        parents.append(file)
                        continue
                    if o[0] not in made:
                        made[o[0]] = booking.object_case(file, o[0], o[3], o[4])
                    parents.append(made[o[0]])
            else:
                parents = [file] * len(groups)
            cases = booking.body_cases(parents, pts, groups)
            if precision.GRID_STEP:
                cases = [booking.written_step(c, precision.part_reading(lab)) for c, lab in
                         zip(cases, labels if labels is not None else [None] * len(cases))]
            self.file_case, self.trays = booking.with_content(file, cases), booking.trays(cases)
            self.seconds = round(time.perf_counter() - t0, 3)
        except Exception as e:
            faults.caught(e)
            self.file_case = self.trays = None
            self.report.log(f"The file's case couldn't be booked ({type(e).__name__}): converted as adopted")

    def _choose(self, pts, groups):
        preset = self.opts.preset
        if preset == "cad":
            self.report.log("CAD faces, as chosen (a mechanical part): features are looked for in every body")
            return [True] * len(groups)
        if preset != "auto":
            self.report.log(f"{mpipe.PRESETS.get(preset, {}).get('label', preset)} surfaces, as chosen: feature finding isn't used")
            return [False] * len(groups)
        biggest = max(_area(pts, g) for g in groups)
        out = []
        for gi, pieces in enumerate(self.pieces):
            made = _nest([p[0] for p in pieces], [[] for _ in pieces])
            kinds = []
            for b in made:
                if _debris(b.shells[0], biggest, not self.opts.remove_debris):
                    continue
                P = np.vstack([s.V for s in b.shells])
                tol = self.opts.tolerance or mpipe.auto_tolerance(max(float(np.linalg.norm(P.max(0) - P.min(0))), self.opts.whole_size), "cad",
                                                                  self.opts.quality)
                kinds.append(mpipe.choose_preset_body(b.shells, tol, self.opts.quality, NULL)[0])
            cad = "cad" in kinds or not kinds
            out.append(cad)
            which = f"Body {gi + 1}" if len(groups) > 1 else "The part"
            self.report.log(f"{which}: " + ("CAD faces (flat faces, a sweep, or one simple surface): features "
                                            "are looked for in it" if cad else
                                            "smooth surfaces (an organic shape: no flat faces to speak of): "
                                            "feature finding is skipped, and used only if CAD faces "
                                            "are tried after all"))
        return out


def _plate(path):
    """A 3MF project as (points, triangles, part of each triangle): every object its build
    prints, placed and scaled as printed (read3mf), each object's parts numbered apart so
    prepare() mends and builds each on its own (a part's pieces can overlap)."""
    _PLATE_LEFT[0] = collections.Counter()
    objects, raws = convert.read_3mf(path, with_raw=True, left=_PLATE_LEFT[0])
    if not objects:
        raise mio.MeshError("This 3MF project has nothing to print in it, so there's no shape to convert.")
    # (how the file wrote its numbers: each object's values as written, carried to where they are placed; the plate takes
    # the loosest, one floor per file)
    per_object = []
    steps = []
    precision.set_file(_plate_reading(objects, raws, per_object, steps))
    of_part = {}
    pts, tris, part, start, label = [], [], [], 0, 0
    _PLATE_OBJECTS[0] = []
    told = _COPY_OF[0][1] if _COPY_OF[0] is not None and _COPY_OF[0][0] == str(path) else None
    for k, ((name, P, T, L), (_, w), elems, own) in enumerate(zip(objects, per_object, steps, raws)):
        of_part.update({label + i: r for i, (r, _) in enumerate(elems)})     # (read3mf numbers an object's parts by its elements)
        stated = _stated(own)
        if told is not None:
            w, stated = told[k]
            of_part.update({label + i: w.step if w is not None else None for i in range(len(elems))})
        pts.append(P)
        tris.append(T + start)
        part.append(np.asarray(L) + label)
        start += len(P)
        top = label + (int(np.max(L)) + 1 if len(L) else 1)
        _PLATE_OBJECTS[0].append((name, label, top, w, stated))    # (each object's part labels, its reading,
        #                                                                  the unit it states)
        label = top
    if precision.GRID_STEP:
        precision.set_parts(of_part)
    return np.vstack(pts), np.vstack(tris), np.concatenate(part)


_PLATE_LEFT = [None]        # what of it is no material (threemf.tell_left_out), for front to tell
_JOINED_MESH = [None]       # (_convert_joined) our copy of a file whose pieces were joined: (its path, its bodies as they were joined)
_COPY_OF = [None]           # (_convert_joined) our copy of the user's plate: (its path, [how the user's file wrote each object, the units it states])
_PLATE_OBJECTS = [None]     # the plate being converted: [(object name, first part label, past its last, its writer, its stated units)]


def _stated(elems):
    """The unit each mesh element of a 3MF object states, as written (read3mf.Written; None: none), for booking.stated_unit."""
    return [getattr(raw, "stated", None) for raw, _, _ in elems]


def _plate_reading(objects, raws, per_object=None, steps=None, own=None):
    """A 3MF plate's writer reading: each object's mesh elements read on their values as written (precision.read_writer)
    and carried to where they are placed (precision.placed: the unit and the composed transform), the loosest of them
    (precision.loosest), each named. None when no element has values to read. per_object: a list given is filled with
    each object's own (name, reading), in order. steps: likewise with (DESIGN_GRID_STEP) each of its elements' step reading as
    placed, and that element's placed corners (for a split part, which is known only by where its corners are). own: a dict given is
    filled with (DESIGN_PART_STEP) each written mesh's step reading in its own numbers, by where it is written (Written.at)."""
    named = []
    for (name, *_), elems in zip(objects, raws):
        mine = []
        each = []
        for raw, unit, M in elems:
            tris, at, raw = getattr(raw, "tris", None), getattr(raw, "at", None), np.asarray(raw)
            r = raw[np.isfinite(raw).all(axis=1)]
            # (its triangles only where every row is kept: they number the rows)
            w = (precision.read_file(r, "object", name, tris if len(r) == len(raw) else None)
                 if len(r) else None)    # (each object's tray: the print reading)
            if own is not None and at is not None:
                own[at] = w.step if w is not None else None
            if w is not None:
                w = precision.placed(w, unit, M, float(np.abs(r).max()))
                mine.append((name, w))
            each.append((w.step if w is not None else None, None if not precision.GRID_STEP else
                         (np.c_[raw * unit, np.ones(len(raw))] @ np.asarray(M, float))[:, :3]))
        if steps is not None:
            steps.append(each)
        named += mine
        if per_object is not None:
            per_object.append((name, precision.loosest(mine)))
    return precision.loosest(named)


PART_CORNERS = 200      # corners of a split part looked for among the objects' own, at most (a cost bound)


def _part_step(steps, V):
    """(DESIGN_GRID_STEP) The step reading of the 3MF elements a split part was cut from: those whose placed corners hold its
    own (an even seeded sample of them), each to a few float32 spacings. None where a corner is found in none (a part
    the app's layout moved, a mended corner: then the part is read by itself), or where its elements' readings differ."""
    from scipy.spatial import cKDTree
    from mmm import gridstep
    if len(V) > PART_CORNERS:
        V = V[np.sort(np.random.default_rng(0).choice(len(V), PART_CORNERS, replace=False))]
    near = 4.0 * float(np.spacing(np.float32(np.abs(V).max()))) if len(V) else 0.0
    left, mine = np.ones(len(V), bool), []
    for r, P in (e for elems in steps for e in elems):
        if not left.any() or not len(P):
            continue
        hit = np.zeros(len(V), bool)
        hit[left] = cKDTree(P).query(V[left])[0] <= near
        if hit.any():
            mine.append(r)
            left &= ~hit
    return None if left.any() else gridstep.same(mine)


PART_STEP = os.environ.get("DESIGN_PART_STEP") == "1"      # (2026-12-27, standing on) _step_by_object


def _step_by_object(V, F, made_of, own):
    """(DESIGN_PART_STEP) A split part's step reading: that of the written mesh it is made of, which the split
    reader names (threemf.Part.made_of), carried through the placement the part is made with. _part_step looks for the part's
    corners at the object's place on the plate, where the split layout has moved the part away from: it found none, the
    reading was dropped, and the part was read from its own mended corners, every one of which must lie on the step. Four
    corners that mending added to one part of 11,043 took its step of 0.0013 away, and its limit fell from 0.00225 to 1e-5.
    Where the part has no single reading of an object (none of them has one, or joined ones differ), the part's corners as
    they are cut, before this engine mends them, are read (own, as precision.step_of marks it). None: neither says anything."""
    from mmm import gridstep
    r = gridstep.same([gridstep.placed(own.get(m[0]), m[1], m[2]) if m is not None else None for m in made_of or []])
    if r is None:
        r = gridstep.read(V, F)
        r = dict(r, own=True) if r is not None else None
    return r


def _part_reading(file_reading, V, steps=None, exact=False, F=None, made_of=None, own=None):
    """A split part's reading: the file's (its 3MF's objects, _plate_reading) and its float32 copy's, written at its
    placed coordinates (_write_stl), whose spacing at its largest coordinate is a second rounding; the looser of each.
    exact: handed on as it is (_write_exact), so the file's reading alone; without one, the float32 copy's still stands in.
    F, made_of, own: (DESIGN_PART_STEP) its triangles, the written meshes it is made of, and their step readings."""
    top = float(np.abs(V[np.isfinite(V).all(axis=1)]).max()) if len(V) else 0.0
    copy = precision.Writer("a float32 copy at its placed coordinates", False, True, 0.0, 0.0, None,
                            float(np.spacing(np.float32(top))))
    if file_reading is None:
        return copy
    out = precision.loosest([("the file", file_reading)] + ([] if exact else [("its float32 copy", copy)]),
                            file_reading.kind if exact else None)     # (exact: a copy of the reading, since its step is set below)
    if precision.GRID_STEP:
        # (the reading of the object it was cut from, not of the whole project)
        out.step = _step_by_object(V, F, made_of, own) if PART_STEP and own is not None else _part_step(steps, V)
        if out.measured is not None:
            out.measured.step = out.step
    return out


def _states_volume(tris):
    """Whether these triangles enclose a volume at all: every edge is run as often one way as the other. With a hole, or a
    triangle turned round, the signed sum over them changes when the part is moved, so it is no volume of the part."""
    e = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]]).astype(np.int64)
    e = e[e[:, 0] != e[:, 1]]
    if not len(e):
        return False
    n = int(e.max()) + 1
    key = e.min(axis=1) * n + e.max(axis=1)
    _, k = np.unique(key, return_inverse=True)
    return not np.bincount(k.reshape(-1), weights=np.where(e[:, 0] < e[:, 1], 1.0, -1.0)).any()


def _surface_off(pts0, tris0, pts, tris, walls=()):
    """How far the file's surface stands from a mended mesh: (mean over the file's area, in file units; the share of that area
    farther off than the file can state). A triangle whose three corners are still a triangle of the mended mesh is not
    asked. The others are measured at four points inside, to the nearest triangle, exactly (fidelity.Surface).
    walls: triangles (k, 3, 3) our repair took out because two walls lie on each other: they are not lost, so they count as
    there. Distances only, so the answer is the same wherever the part lies and however it is turned."""
    from mmm import fidelity as _fid
    T0, T = pts0[tris0], pts[tris]
    if len(walls):
        T = np.concatenate([T, *walls])
    area = np.linalg.norm(np.cross(T0[:, 1] - T0[:, 0], T0[:, 2] - T0[:, 0]), axis=1) / 2
    total = float(area.sum())
    if not total or not len(T):
        return 0.0, 0.0
    _, c = np.unique(np.concatenate([T0, T]).reshape(-1, 3), axis=0, return_inverse=True)
    c = np.sort(c.reshape(-1, 3), axis=1).astype(np.int64)
    n = int(c.max()) + 1
    _, k = np.unique(c[:, 0] * n + c[:, 1], return_inverse=True)       # (two steps: three corner numbers don't fit one int64)
    key = k.reshape(-1).astype(np.int64) * n + c[:, 2]
    ask = np.nonzero(~np.isin(key[:len(T0)], key[len(T0):]) & (area > 0))[0]
    if not len(ask):
        return 0.0, 0.0
    inside = np.array([[1, 1, 1], [4, 1, 1], [1, 4, 1], [1, 1, 4]], float)
    inside /= inside.sum(axis=1, keepdims=True)
    P = np.einsum("pc,tcx->tpx", inside, T0[ask]).reshape(-1, 3)
    V, F_ = np.unique(T.reshape(-1, 3), axis=0, return_inverse=True)
    # (the search's own first guess needs a sample spacing: a mean triangle's side; the answer doesn't hang on it)
    d = _fid.Surface(V, F_.reshape(-1, 3), (total / len(T)) ** 0.5, np.random.default_rng(0)).nearest(P)[0].reshape(-1, len(inside))
    from mmm import precision as _prec
    step = _prec.of_mesh(pts0, tris0, [], name="the file's surface").floor()
    return float((d.mean(axis=1) * area[ask]).sum()) / total, float(((d > _prec.J_FLOORS * step).mean(axis=1) * area[ask]).sum()) / total


def _second_words(info):
    """What the second repair says it mended, in its own words (its mesh check's "fixed" lines), or ""."""
    return _mended_words((getattr(info, "mesh_check", None) or {}).get("issues", []))


def _mended_words(issues):
    said = [i for i in issues if i.get("status") == "fixed"]
    return "; ".join(f"{i['problem']}: {i['result'][:1].lower()}{i['result'][1:].rstrip('.')}" for i in said)


def _why_second(mine, theirs, raw, info, unclosed):
    """Why _mended took the second repair's mesh, in the words the card's repairs entry carries: the volume our repair
    moved and the second's, both as shares of the file's, or what our repair left unclosed, as its own count. (It said
    "the first moved the volume too far" for every fallback, 2026-12-12.)"""
    left = [s for s in info.get("mesh_left") or [] if "three or more" in s or "open edge" in s] if unclosed else []
    if abs(mine - raw) > WRECKED * raw:
        why = (f"the first moved the enclosed volume {100 * (mine - raw) / raw:+.1f}%, "
               f"the second {100 * (theirs - raw) / raw:+.1f}%")
        return why + ("; the first also left " + " and ".join(left) if left else "")
    return "the first left " + " and ".join(left) if left else "the first couldn't close the mesh"


def _mended(path, opts, report, route=None):
    """Our prepared parts, on our mended mesh, or on MMM's where ours moved the enclosed
    volume by more than WRECKED and MMM's moved it less (a cap of thin walls: ours split
    4,825 of its 5,196 triangles away as slivers, -19% volume; MMM's kept it whole).
    With DESIGN_OPEN_CHOICE, a file whose own surface doesn't close states no volume, so there the two are compared by how
    far each left the file's surface, on average over its area, against the file's own rounding step (_surface_off).
    Returns (parts, info, part)."""
    plate = str(path).lower().endswith(PLATE_FORMATS)
    source = _plate(path) if plate else path
    if EFF_P9:
        # (the tests below read only the mended mesh, so the features are looked for once, on the mesh kept: a mesh
        # read again with only its identical corners joined, or one the second repair replaces, was analysed whole
        # first and thrown away. Efficiency review P9: the same output)
        meshed = convert.prepare(source, 0.01, blends=FRONT_BLENDS, analyze=route, mesh_only=True)
        info = meshed.info
    else:
        parts, info, part = convert.prepare(source, 0.01, blends=FRONT_BLENDS, analyze=route)
    if plate:
        pts0, tris0 = source[0], source[1]
    else:
        pts0, tris0 = (meshed.read if EFF_P9 else None) or convert.load_stl(path)       # (read a moment ago, by prepare; where the mesh came from a cache, not)
        if EFF_P9:
            meshed.read = None
    if not plate and any("three or more" in s for s in info.get("mesh_left") or []):
        # (edges of three or more triangles our repair couldn't remove: no solid closes there.
        # On a mesh finer than the weld grid they can be the grid's doing; read with only its
        # identical corners joined, if that is clean: see features.exact_weld)
        exact = F.exact_weld(path)
        if exact is not None:
            report.log("The mesh is finer than the usual corner weld, which joined corners that should stay apart, "
                       "so it is read again with only its identical corners joined")
            if EFF_P9:
                meshed = convert.prepare(exact, 0.01, blends=FRONT_BLENDS, analyze=route, mesh_only=True)
                info2 = meshed.info
            else:
                parts, info2, part = convert.prepare(exact, 0.01, blends=FRONT_BLENDS, analyze=route)
            info2["triangles"] = info["triangles"]
            info = info2
            pts0, tris0 = exact
    # (DESIGN_LOOSE_SAVED: the loose open surfaces repair set aside are in none of our bodies; an open piece encloses
    # nothing, so its share of the file's sum, as the file faces it, is taken out before the two are compared)
    loose = info.get("loose")
    raw = abs(_signed_volume(pts0, tris0) - (loose["volume"] if loose else 0.0))
    by_surface = OPEN_CHOICE and not _states_volume(np.asarray(tris0))      # (the file states no volume to compare with)
    gone = info.pop("repair_walls", ())      # (the walls our repair took out on purpose, for _surface_off alone)
    if EFF_P9:
        # (the same sum as below: each body's Mesh holds these points and its triangles as split)
        mine = abs(sum(_signed_volume(meshed.pts, g) for g in meshed.groups))
        ours = lambda: convert.prepare(None, 0.01, blends=FRONT_BLENDS, analyze=route, meshed=meshed)
    else:
        mine = abs(sum(_signed_volume(p[0].pts, p[0].body_tris) for p in parts))
        ours = lambda: (parts, info, part)
    # (edges our repair left of three or more triangles, or open: no solid closes there, even
    # with the volume unmoved. A file touching itself along a seam, like the drybox axle's thread
    # joined at its root radius (2,209 such edges), keeps its volume through our repair and still
    # came out as open surfaces, where MMM's separates the touching corners and closes it)
    joined = _JOINED_MESH[0][1] if _JOINED_MESH[0] is not None and _JOINED_MESH[0][0] == str(path) else None
    unclosed = (not plate or joined is not None) and any("three or more" in s or "open edge" in s for s in info.get("mesh_left") or [])
    if unclosed and WALL_BODIES and EFF_P9 and not any("open edge" in s for s in info["mesh_left"]) \
            and bodies_mod.closed_apart(meshed.pts, meshed.groups):
        # (DESIGN_WALL_BODIES: those edges lie between closed bodies that touch, two triangles of each. The second repair would make
        # the bodies one. Nor are they told as something left unmended: _prepare_rest hands this same info on)
        report.log("Bodies in this file touch each other. Each is closed by itself, so they stay separate parts")
        info["mesh_left"] = [s for s in info["mesh_left"] if "three or more" not in s]
        unclosed = False
    if by_surface:
        # (ours is asked about only where it left the file's surface: farther off, on average over the whole file, than the
        # file's own rounding step. No share to choose: below that step nobody can tell the two apart)
        bodies_ = [(meshed.pts, g) for g in meshed.groups] if EFF_P9 else [(p[0].pts, p[0].body_tris) for p in parts]
        if loose and bodies_:
            # (DESIGN_LOOSE_SAVED: the loose open surfaces repair set aside are not lost either: they are saved as they are)
            gone = list(gone) + [bodies_[0][0][loose["tris"]]]
        our_off = _surface_off(pts0, tris0, bodies_[0][0], np.concatenate([g for _, g in bodies_]), gone) if bodies_ else (np.inf, 1.0)
        bar = precision.of_mesh(pts0, tris0, [], name="the file's surface").floor()
        if info.get("simplified"):
            bar += info["simplified"][2]        # (ours was thinned out after the repair, which may move its surface this far)
        if our_off[0] <= bar and not unclosed:
            return ours()
    elif not raw or (abs(mine - raw) <= WRECKED * raw and not unclosed):
        return ours()
    if loose:
        # (the second repair reads the file itself, loose surfaces and all, and would close them)
        report.log("The second mesh repair isn't tried on this file: it would close the loose open surfaces that were set aside")
        return ours()
    # (a joined copy is that repair's own mesh. Where it touches itself, corners of equal value are kept apart by their numbers alone, and a file has none:
    # read from it, a mount closed at 188 such corners had 189 edges of three triangles and more, and neither repair closed it again)
    theirs_bodies, theirs_info = (joined, None) if joined is not None else \
        mio.load_and_prepare(path, repair=opts.repair, remove_debris=opts.remove_debris, report=NULL,
                             file_corners=True, **({"layout": "plate"} if plate else {}))
    shells = [s for b in theirs_bodies for s in b]
    theirs = abs(sum(s.volume for s in shells))
    if by_surface:
        n_ = np.cumsum([0] + [len(s.V) for s in shells])
        their_off = _surface_off(pts0, tris0, np.vstack([s.V for s in shells]), np.vstack([s.F + o for s, o in zip(shells, n_)]), gone) \
            if shells else (np.inf, 1.0)
        # (it must close the mesh, and keep the file's surface better by more than the file can state; where ours didn't
        # close, it need only keep it as well)
        if not shells or not all(s.closed for s in shells) or their_off[0] > our_off[0] + (bar if unclosed else -bar):
            return ours()
        left = [s for s in info.get("mesh_left") or [] if "three or more" in s or "open edge" in s] if unclosed else []
        lost = f"the first lost {100 * our_off[1]:.1f}% of the file's surface, the second {100 * their_off[1]:.1f}%"
        if not left:
            why = lost
        elif their_off[0] < our_off[0] - bar:
            why = lost + "; the first also left " + " and ".join(left)
        else:
            why = "the first left " + " and ".join(left) + ", the second closed the mesh"
        report.log(f"This file's surface doesn't close by itself. Of the two mesh repairs, {why}: the second repair's mesh is used, "
                   "with features found on it")
    elif abs(mine - raw) > WRECKED * raw:
        if abs(theirs - raw) >= abs(mine - raw):
            return ours()
        report.log(f"The first mesh repair moved the enclosed volume {100 * (mine - raw) / raw:+.1f}%, the second "
                   f"{100 * (theirs - raw) / raw:+.1f}%: the second repair's mesh is used, with features found on it")
    else:
        if not all(s.closed for s in shells) or abs(theirs - raw) > WRECKED * raw:
            return ours()
        report.log("The joined mesh touches itself, and is used as it was joined" if joined is not None else
                   "The first mesh repair couldn't close this mesh (it touches itself), the second did: "
                   "the second repair's mesh is used, with features found on it")
    offsets = np.cumsum([0] + [len(s.V) for s in shells])
    pts = np.vstack([s.V for s in shells])
    tris = np.vstack([s.F + o for s, o in zip(shells, offsets)])
    repairs = [f"the second mesh repair ({why})"] if by_surface else \
        [f"the second mesh repair ({_why_second(mine, theirs, raw, info, unclosed)})"]
    if joined is not None:
        repairs = []        # (what was mended was mended before it was joined: opts.mended_before)
    if OPEN_CHOICE and _second_words(theirs_info):
        repairs.append(_second_words(theirs_info))      # (what it closed, removed or turned; its report was thrown away)
    # (closed, but the file's own shapes may still lie apart by a hairline crack, whose walls
    # would be built as faces inside the part: the axle's solid held 42% of its area so, took 18
    # minutes against 2, and Fusion refused half the cuts on it)
    sealed = cracks.seal(pts, tris) if unclosed else None
    if sealed is not None:
        pts, tris, note = sealed
        report.log(f"The mesh's shapes were pressed together with cracks left between them, so they were made one solid: {note}")
        repairs.append(note)
    parts, info2, part = convert.prepare((pts, tris), 0.01, mend=False, blends=FRONT_BLENDS, analyze=route)
    info2["triangles"] = info["triangles"]
    info2["repairs"] = repairs
    return parts, info2, part


def front(path, opts, report):
    """stl2curves' first stages for MMM's pipeline.convert: (bodies, info, seeded).
    seeded[k](tol) gives body k's ("cad", {id(shell): segmenter}); a body
    missing from it (an organic body with nothing of ours in it) gets MMM's own choice.
    If our stages fail on the file (which passed the entrance, so MMM's reader takes it),
    MMM's own reading, mending and segmentation convert it instead, and the user is told.
    A mesh our repair leaves nothing of is refused (_NothingLeft)."""
    faults.refuse_unguarded()        # (a worker re-importing a script without the __main__ guard stops here)
    # (no writer reading carried over from the last file: the loader reads this one's, precision.set_file)
    precision.set_file(None)
    _PLATE_OBJECTS[0] = _PLATE_LEFT[0] = None
    booking.taken()
    reading = stages.AHEAD[0] is not None and stages.AHEAD[0].reading     # (the first of two rounds: _read_first)
    try:
        got = _front(path, opts, report)
        if reading:
            raise stages.Halt       # (a front that found nothing to stop at: its part is converted in the second round)
        if _PLATE_LEFT[0]:
            threemf.tell_left_out(report, _PLATE_LEFT[0])       # (only now: where our stages fail, MMM's reader tells it)
        return got
    except (MemoryError, _NothingLeft, _NotClosed):
        raise
    except Exception as e:
        faults.caught(e)
        workers.stop()
        if reading:
            raise stages.Halt from e    # (it fails again in the second round, which tells the user and goes on without it)
        report.warn(f"Feature finding failed on this file ({type(e).__name__}: {e}), so it is converted without it, "
                    "with the other mesh repair and surface fitting.")
        bodies, info = mio.load_and_prepare(path, repair=opts.repair, remove_debris=opts.remove_debris, report=report,
                                            layout=opts.layout, merge=opts.merge_overlaps,
                                            touching=opts.touching_parts)
        return bodies, info, {}


class _NothingLeft(mio.MeshError):
    """Our repair left no body: every piece of the mesh was loose debris. 3,000 triangles
    lying apart (a triangle soup) crashed here; MMM alone takes each one for a body of
    its own and was still at it after 5 minutes, to save 3,000 loose flat faces."""


class _NotClosed(Exception):
    """The joined copy of a file (_convert_joined) was closed when it was written and isn't any more once our own repair has read it."""


def _mesh_check(info, opts):
    """The result's mesh_check, from what prepare() says of its mending (info), and what was mended before it (opts.mended_before)."""
    from mmm import fidelity as _fid
    check = {"status": "ok", "issues": [], "repairs": opts.mended_before + info.get("repairs", [])}
    if _fid.VERDICT_FACE and info.get("repair_moved"):
        # (DESIGN_VERDICT_FACE: how far repair's speck patches moved the surface, the worst and where; the judge measures
        # the mended mesh and can't see it, so the verdict is marked from this: _mark_repair_moved)
        d, at = max(info["repair_moved"], key=lambda x: x[0])
        check["repair_moved"] = {"distance": round(float(d), 4), "at": [round(x, 3) for x in at]}
    return check


def _say_repairs(info, report):
    report.log("Mesh repair: " + ("; ".join(info["repairs"]) if info.get("repairs") else "nothing to mend"))


def _soup_reading(T):
    """The writer reading of a file's triangles, three rows of T each (an OBJ's, a PLY's, an OFF's)."""
    ok = np.isfinite(T).all(axis=1)
    return precision.read_file(T[ok], tris=np.arange(len(T)).reshape(-1, 3) if ok.all() else None)


def _front(path, opts, report):
    if str(path).lower().endswith(OTHER_FORMATS):
        # (OBJ, PLY and OFF: MMM's own reader and segmentation, for now; how the file wrote its numbers is read from
        # them first, as features.load_stl does for an STL)
        T = mio.read_any(str(path)).reshape(-1, 3)
        precision.set_file(_soup_reading(T))
        bodies, info = mio.load_and_prepare(path, repair=opts.repair, remove_debris=opts.remove_debris,
                                            report=report, layout=opts.layout, merge=opts.merge_overlaps,
                                            touching=opts.touching_parts)
        return bodies, info, {}
    # (most of this stage is looking for features, not mending: a grid of 2,100 small walls, its mesh
    # needing no mending at all, stayed here 19 minutes with nothing to show, and looked stuck)
    report.stage("Reading the mesh and finding its features", 0.0, 0.3)
    route = _Route(opts, report, path)
    convert.features_mod.KIND_QUALITY = opts.quality      # (DESIGN_SOURCE_CHECK: the tolerance mesh_kind judges by)
    progress.listen(report.log)
    try:
        parts, info, part = _mended(path, opts, report, route)
    finally:
        progress.listen(None)
    groups = [p[0].__dict__.get("body_tris") for p in parts]
    if any(g is None for g in groups):
        raise RuntimeError("prepare() didn't keep each body's triangles")
    pts = parts[0][0].pts
    report.stage("Getting the surfaces ready", 0.3, 0.35)
    _fit_surfaces(parts)
    tiny, left = not opts.remove_debris, []
    ours = bodies_from(parts, groups, pts, route.pieces, tiny, left)
    bodies = [b.shells for b in ours]
    if not bodies:
        raise _NothingLeft(f"Nothing is left of this mesh once its loose bits are removed: its {info['triangles']:,} "
                           "triangles don't join up into a surface, so there's no shape to convert.")
    minfo = mio.MeshInfo()
    allP = np.vstack([s.V for b in bodies for s in b])
    minfo.diag = float(np.linalg.norm(allP.max(0) - allP.min(0)))
    minfo.bbox = (allP.min(0), allP.max(0))
    minfo.triangles = minfo.input_triangles = info["triangles"]
    minfo.vertices = len(allP)
    minfo.shells = sum(len(b) for b in bodies)
    minfo.open_shells = sum(not s.closed for b in bodies for s in b)
    minfo.bodies = len(bodies)
    minfo.body_names = [None] * len(bodies)
    minfo.part_names = ["part"]
    minfo.part_triangles = [info["triangles"]]
    minfo.body_part = [0] * len(bodies)
    minfo.mesh_check = _mesh_check(info, opts)
    n_open = sum(1 for b in bodies if not all(s.closed for s in b))
    if opts.open_before is not None and n_open > opts.open_before:
        raise _NotClosed("the joined mesh doesn't close up")
    if n_open:
        # (as MMM's mesh check says it: a sheet or a single triangle came back "valid" with
        # no word that the file holds a surface, not a solid)
        from mmm.meshcheck import _issue, _plural
        minfo.mesh_check["issues"].append(_issue(
            "open_surface", n_open, "not_fixed", f"{_plural(n_open, 'piece')} can't be closed into a solid (a "
            "surface with no thickness, or holes too big to fill)", "Converted as surfaces instead of a solid."))
        minfo.mesh_check["status"] = "problems"
        report.warn(f"{_plural(n_open, 'piece')} of this mesh can't be closed into a solid, so "
                    + ("it is" if n_open == 1 else "they are") + " converted as surfaces instead of a solid.")
    # (our repair can close a single triangle into two faces back to back: "a solid" of no
    # volume, which came back valid with no word)
    n_flat = sum(1 for b in bodies if all(s.closed for s in b)
                 and abs(sum(s.volume for s in b)) <= FLAT * minfo.diag ** 3)
    if n_flat:
        from mmm.meshcheck import _issue, _plural
        minfo.mesh_check["issues"].append(_issue(
            "no_volume", n_flat, "not_fixed", f"{_plural(n_flat, 'piece')} enclose{'s' if n_flat == 1 else ''} "
            "no volume (flat, or paper-thin)", "Converted, but not as a real solid."))
        minfo.mesh_check["status"] = "problems"
        report.warn(f"{_plural(n_flat, 'piece')} of this mesh enclose{'s' if n_flat == 1 else ''} no volume (flat, "
                    "or paper-thin), so the result is not a real solid.")
    extra = _loose_bodies(pts, info["loose"], max(_area(pts, g) for g in groups), tiny, left) if info.get("loose") else []
    if tiny and left:
        from mmm.meshcheck import _plural
        report.warn(f"{_plural(len(left), 'tiny loose piece')} of this mesh enclose{'s' if len(left) == 1 else ''} no volume, so no solid can be made of "
                    + ("it and it was" if len(left) == 1 else "them and they were") + " left out, although tiny pieces are kept.")
    if extra:
        # (DESIGN_LOOSE_SAVED; the user is told. Added after
        #  the model's size is taken, so the solids are converted as if the loose surfaces were not in the file)
        from mmm.meshcheck import _issue, _plural
        one = len(extra) == 1
        names = [f"Loose surface {i + 1}" for i in range(len(extra))]
        bodies = bodies + extra
        minfo.shells += len(extra)
        minfo.open_shells += len(extra)
        minfo.bodies = len(bodies)
        minfo.body_names = [None] * len(ours) + names
        minfo.body_part = [0] * len(bodies)
        minfo.loose_bodies = list(range(len(ours), len(bodies)))     # (for the check of the saved file: pipeline.convert)
        minfo.mesh_check["issues"].append(_issue(
            "loose_surface", len(extra), "note", f"{_plural(len(extra), 'open surface')} lie{'s' if one else ''} loose beside "
            "the solid and enclose" + ("s" if one else "") + " nothing", "Saved beside the solid as open surfaces, not closed."))
        report.warn(f"This file holds {_plural(len(extra), 'open surface')} beside its solid: "
                    + ("a surface that encloses" if one else "surfaces that enclose") + " nothing, such as a construction face. "
                    + ("It was" if one else "They were") + " not closed into " + ("a solid" if one else "solids") + " of "
                    + ("its" if one else "their") + " own, and " + ("is" if one else "are") + " saved next to the solid as "
                    + (f"the open surface '{names[0]}'." if one else f"the open surfaces '{names[0]}' to '{names[-1]}'."))
    if threadnames.ON:
        opts.found_threads = threadnames.of_features(parts, opts.unit)
        threadnames.say(opts.found_threads, report)
    _say_repairs(info, report)
    if route.trays is not None and len(route.trays) == len(groups):
        # (report-only: the case and the carts, one line for the file and one for each body that reads
        # differently; each MMM body is converted working from its part's tray. 2026-12-15: each part's "fitted" reading
        # is booked first, now that the features are made (booking.fitted, report-only: it only ever rules "remeshed" out))
        route.trays = [booking.fitted(t, mesh, features) for t, (mesh, features, _) in zip(route.trays, parts)]
        # (2026-12-15: and the "generator" reading, a costly one: only on OpenSCAD files where the thread pass found threads)
        route.trays = [booking.generator(t, mesh, features) for t, (mesh, features, _) in zip(route.trays, parts)]
        for line in booking.lines(route.file_case, route.trays):
            report.log(line)
        booking.left([route.trays[b.part] for b in ours], booking.record(route.file_case, route.trays, route.seconds))

    for b in ours:
        acc = _accuracy(b)
        if acc is not None:
            opts.mesh_accuracy[id(b.shells[0])] = acc

    def seeded(k):
        body = ours[k]
        if not any(body.seeds):
            return None

        def make(tol):
            segs = {}
            for shell, seeds in zip(body.shells, body.seeds):
                segs[id(shell)] = seeded_segmenter(shell, seeds, tol, opts.quality, report)
            return "cad", segs
        return make

    # Our worker processes are kept for the segmenter's tier-1 claim (cad.Segmenter._claim_pass), which would
    # otherwise start and stop a pool of its own for each segmentation; they are stopped when the conversion ends
    # (convert_file), not kept for a next part as stl2curves keeps them: each holds a copy of the mesh

    analysed = {}

    def later(k):
        """Body k's segmentation seeded with our features, looked for only now: for a body
        routed to smooth surfaces when CAD faces are tried after all (pipeline marks it by
        .later). ("cad", None) if we find nothing in it: MMM's own segmentation."""
        body = ours[k]
        gi = body.part

        def make(tol):
            if gi not in analysed:
                report.log("Features are looked for in this body now, as CAD faces are tried for it")
                g = groups[gi]
                if len(g) >= convert.WORKERS_FROM:
                    workers.start(len(g))
                try:
                    ahead = stages.AHEAD[0] if restart.ON else None
                    kept = ahead.load("features", pts, g, "late") if ahead is not None else None
                    if kept is not None:
                        (mesh, features, t), found = kept
                        faults.put_back(found)
                    else:
                        mesh, features, t = convert._analyze_body(pts, g, 0, 1)
                        if ahead is not None:
                            ahead.save("features", ((mesh, features, t), faults.collected()), pts, g, "late", meshes=[mesh])
                    held = info.get("rim_evidence")
                    if held and convert.features_mod._bridging(None) and not restart.ON:
                        # (DESIGN_RIM_BRIDGED: the other bodies are built by now, so this one's witnesses can't count
                        # for them; it takes theirs)
                        report.log("Exact rims: this body's radii are weighed with the other bodies' (bridged units); "
                                   "its own come too late to count for them")
                    convert.snap(mesh, features, None, evidence=held, label=f"body {gi + 1}")
                    if restart.ON:
                        # (DESIGN_OFFRAMP: what this body says may change radii the part's other bodies, or other parts,
                        # were already built with)
                        restart.tell("units", list(convert.features_mod._bridge_seen))
                        late = convert.features_mod.bridge_late()
                        if late is not None:
                            restart.leave(late[0], level="part", evidence=late[1])
                    if FRONT_BLENDS:
                        features = convert.add_blends(mesh, features)
                finally:
                    # (EFF_LATER_POOL: the conversion's one pool is kept here too, for the segmentation that follows;
                    # convert_file stops it at the end. Third efficiency review, finding 11)
                    if not LATER_POOL:
                        workers.stop()
                analysed[gi] = part_seeds(mesh, features, pts, g, route.pieces[gi])
            seeds = analysed[gi]
            body.seeds = [seeds[j] for j in body.pieces]
            if not any(body.seeds):
                return "cad", None
            return make_segs(body, tol)
        make.later = True
        return make

    def make_segs(body, tol):
        segs = {}
        for shell, seeds in zip(body.shells, body.seeds):
            segs[id(shell)] = seeded_segmenter(shell, seeds, tol, opts.quality, report)
        return "cad", segs

    made = {k: seeded(k) if route.want[b.part] else (later(k) if opts.preset == "auto" else None)
            for k, b in enumerate(ours)}
    return bodies, minfo, {k: m for k, m in made.items() if m is not None}


def _entrance(path, out):
    """The checks every file passes before any work: (whether it is read as an STL, its
    triangle count, its diagonal; 0 and None for other formats). Raises what mmm/cli.py's failure() turns into
    a message for the user: the paths (pipeline.check_paths: an output naming the input
    overwrote the user's mesh), then the mesh, read by MMM's reader and given its
    refusals (meshio.check_triangles: our own reader crashed on empty and malformed
    files, and a sphere 1e7 mm from the origin, all corners joined in MMM's weld, got
    past to a quad remesh that took 14 GB). Other formats are checked by MMM's reader
    in its own pipeline."""
    mpipe.check_paths(path, out)
    if str(path).lower().endswith(OTHER_FORMATS):
        return False, 0, None
    if str(path).lower().endswith(PLATE_FORMATS):
        try:
            pts, tris, _ = _plate(path)
        except (mio.MeshError, OSError, MemoryError):
            raise
        except Exception as e:
            faults.caught(e)
            raise mio.MeshError(f"This 3MF project seems to be damaged, so it couldn't be read ({type(e).__name__}). "
                                "Try saving it again.") from e
        mio.check_triangles(pts[tris].astype(np.float32))
        return True, len(tris), float(np.linalg.norm(pts.max(0) - pts.min(0)))
    try:
        tris = mio.read_stl(str(path))
    except (mio.MeshError, OSError, MemoryError):
        raise
    except Exception as e:
        faults.caught(e)
        raise mio.MeshError(f"This file seems to be damaged, so it couldn't be read ({type(e).__name__}). "
                            "Try exporting it again.") from e
    mio.check_triangles(tris)
    pts = tris.reshape(-1, 3)
    pts = pts[np.isfinite(pts).all(axis=1)]
    return True, len(tris), float(np.linalg.norm(pts.max(0) - pts.min(0)))


def _write_stl(path, V, F):
    """A binary STL of (vertices, triangles)."""
    T = V[F].astype(np.float32)
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    rec = np.zeros(len(F), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = n, T
    with open(path, "wb") as fh:
        fh.write(b"Mesh Mix-S2C".ljust(80, b" "))
        fh.write(np.uint32(len(F)).tobytes())
        fh.write(rec.tobytes())


def _write_exact(path, V, F, head=mio.EXACT_HEAD):
    """(DESIGN_PART_EXACT) A split part's own copy with its corners as they are (meshio.EXACT_HEAD, read by meshio.read_stl).
    An STL holds float32 numbers, whose spacing grows with the distance from the origin: a 30 mm part standing 480 mm out moved
    by 16 times its file's precision, which the whole plate's conversion does not do.
    head: mio.COPY_HEAD for an OBJ, PLY or OFF file's own triangles, whose corners are still to be joined (_convert_other)."""
    with open(path, "wb") as fh:
        fh.write(head)
        fh.write(np.uint32(len(F)).tobytes())
        fh.write(np.asarray(V[F], dtype="<f8").tobytes())


class _PartReporter(Reporter):
    """The reporter for one part of a 3MF project split into parts (_convert_parts): its
    stages and progress go to the parent's, squeezed into the part's share [lo, hi] and
    named after the part; its result is kept, not sent (the parent sends a "part" event)."""
    engine_told = True      # (by the project's)

    def __init__(self, parent, lo, hi, name, part=None, reading=None):
        """part: the part's number from 0, put on each of its events as "of_part" where the parts aren't converted in
        their own order (_work_order), or in two rounds (_read_first), since the progress then no longer tells whose event
        it is. reading: in the first of two rounds, which part this is and of how many, in words, for the stages' text; the
        warnings of that round are dropped, as the second, which reads the same mesh, gives them all."""
        super().__init__(parent.json_mode, parent.quiet, parent.stream)
        self.t0, self.parent, self.lo, self.hi, self.name, self.res = parent.t0, parent, lo, hi, name, None
        self.part, self.reading = part, reading

    def _emit(self, obj):
        if obj.get("event") == "result":
            self.res = obj
            return
        if self.reading and obj.get("event") == "warning":
            return
        if "progress" in obj:
            obj["progress"] = self.lo + (self.hi - self.lo) * obj["progress"]
        if obj.get("event") == "stage":
            obj["stage"] = f"{self.name}: " + (f"reading the features of every part first ({self.reading})" if self.reading
                                               else obj["stage"])
        if self.part is not None:
            obj["of_part"] = self.part
        Reporter._emit(self.parent, obj)


def _work_order(jobs):
    """DESIGN_PARTS_SMALL_FIRST (2026-12-26)
: the parts of a split project
    in the order they are converted in, fewest triangles first, equals in their own order. A part learns the file's units
    from the parts done before it (DESIGN_RIM_BRIDGED), and one that learns them too late is converted twice
    (_bridged_again): on a practice project two parts of 288 triangles knew after 8 s what the big part was told after 500.
    Only the order of the work changes: each part keeps its name, its number and its file, and is reported in its own
    place. The shares of the progress go by the order of the work, so that the bar never runs back, and each part's events
    then carry its number (_PartReporter). Off: the jobs as they came, untouched."""
    if not PARTS_SMALL_FIRST:
        return jobs
    work = sorted(jobs, key=lambda job: (job.triangles, job.p))
    shares = [(job.lo, job.hi) for job in jobs]
    for job, (lo, hi) in zip(work, shares):
        job.lo, job.hi, job.tell = lo, hi, job.p
    return work


def _units_said(known, report, every=False):
    """The line for the user, once, before the next part starts: the parts done so far show that the file was drawn in
    another unit (features.bridge_shown), and the parts to come are read with that in mind (every: every part has been
    read, and none is built yet). True if it was said."""
    got = convert.features_mod.bridge_shown(known)
    if got is None:
        return False
    unit, values = got
    report.log(f"This file has radii that come out round in {unit} ({values}), so every part is built with {unit} in mind"
               if every else
               f"The parts done so far have radii that come out round in {unit} ({values}), so the parts still to come "
               f"are read with {unit} in mind")
    return True


def _one_part(src, dest, quality_, rep, preset, sub, ahead):
    """convert_file for one part of a split project. ahead: None, or (the part's folder, reading), in one of two rounds
    (_read_first): in the first the answer is only {"_rims_read": the part's evidence of the file's units}, in the second
    what the first saved is taken up."""
    if ahead is None:
        return convert_file(src, dest, quality_, rep, preset=preset, base=sub) or rep.res or {}
    it = stages.AHEAD[0] = stages.Ahead(*ahead, keep=restart.ON)
    try:
        got = convert_file(src, dest, quality_, rep, preset=preset, base=sub) or rep.res or {}
        return {} if it.reading else got
    except stages.Halt:
        return {"_rims_read": it.rows}
    finally:
        stages.AHEAD[0] = None


def _read_first(jobs, at_once, quality_, preset, report, tmp):
    """DESIGN_PARTS_FRONTS_FIRST (2026-12-26): the first of two rounds
    over a split project's parts. A part whose radii read otherwise once the whole file is known was converted twice,
    whole, though all that decides it is read before any face is built: on a practice project 510 to 600 s thrown away.
    Here each part is mended, its features are found and its rims read, and what was found is kept on disk
    (stages.Ahead, in the project's temporary folder); then each part is handed every other part's evidence, and the second
    round, the caller's, takes up what was kept and builds each part once. A part whose first round fails, or finds
    nothing to read, is simply converted whole in the second, and any failure told there. _bridged_again still looks at
    the end: a body whose features are only looked for late (front's later) has not been read here.
    One part's state at a time is in memory, as before."""
    n = len(jobs)
    lo0 = min(job.lo for job in jobs)
    whole = [(job.lo, job.hi) for job in jobs]
    report.log(f"The features of all {n} parts are read first, so that each part is built once, knowing the units of the "
               "whole file")
    for k, job in enumerate(jobs):
        job.lo, job.hi = (lo0 + READ_SHARE * (x - lo0) for x in whole[k])
        job.tell, job.reading = job.p, f"{k + 1} of {n}"
        job.ahead = (os.path.join(tmp, f"ahead{job.p + 1}"), True)
        job.bridge = []
    outcomes = list(_parts_in_processes(jobs, at_once, quality_, preset, report, forward=False) if at_once > 1 else
                    _parts_in_turn(jobs, quality_, preset, report, forward=False))
    rows = {job.p: [(lab, r) for lab, r, _, _ in _part_labels(job, [(lab, r, None, None) for lab, r in
                                                                    (got or {}).get("_rims_read") or []])]
            for job, (got, _, _) in zip(jobs, outcomes)}
    first = lo0 + READ_SHARE * (1.0 - lo0)
    for k, job in enumerate(jobs):
        job.lo, job.hi = (first + (1.0 - READ_SHARE) * (x - lo0) for x in whole[k])
        job.reading, job.ahead, job.rims = None, (job.ahead[0], False), rows[job.p]
        job.bridge = [e for q in sorted(rows) if q != job.p for e in rows[q]]
    _units_said([e for q in sorted(rows) for e in rows[q]], report, every=True)


def _part_reporter(report, job):
    return _PartReporter(report, job.lo, job.hi, job.name, getattr(job, "tell", None), getattr(job, "reading", None))


def _parts_in_turn(jobs, quality_, preset, report, forward=True, known=None):
    """The parts of a split project converted one after another in this process: for each, in order, (result,
    seconds, None), or (None, 0, the exception) for a part that couldn't be converted.
    DESIGN_RIM_BRIDGED (the flag, 12-06): with forward, each part is handed the evidence of the parts converted
    before it (known: from parts converted elsewhere first), else its job.bridge as set (_bridged_again); what its
    bodies decided is kept on the job (job.seen) for the re-pick at the end."""
    bridging = convert.features_mod._bridging(None)
    known = list(known or [])
    said = not (bridging and forward and PARTS_SMALL_FIRST)
    for job in jobs:
        said = said or _units_said(known, report)
        rep = _part_reporter(report, job)
        t_part = time.time()
        precision.set_file(getattr(job, "writer", None), pin=True)    # (held through the copy's loading)
        booking.hand(getattr(job, "cases", None))
        if bridging:
            if forward:
                job.bridge = list(known)
            convert.features_mod.bridge_hand(getattr(job, "bridge", None) or [])
        seen = []
        try:
            got = _one_part(job.src, job.dest, quality_, rep, preset, job.sub, getattr(job, "ahead", None))
        except Exception as e:
            faults.caught(e)
            yield None, 0.0, e
            continue
        finally:
            precision.set_file(None, pin=False)
            booking.hand(None)
            if bridging:
                seen = convert.features_mod.bridge_take()
                convert.features_mod.bridge_hand(None)
                if restart.ON and seen:     # (they count should the part fail too, as in processes)
                    job.rims = [(lab, rows) for lab, rows, _, _ in _part_labels(job, seen)]
        if bridging:
            job.seen = _part_labels(job, seen)
            known.extend((lab, rows) for lab, rows, _, _ in job.seen)
        yield got, round(time.time() - t_part, 2), None


def _part_labels(job, seen):
    """A part's bodies' entries (features.bridge_take) labelled by the part, for the file's log lines."""
    return [(f"part {job.p + 1}" + (f" {lab}" if lab else ""), rows, own, final) for lab, rows, own, final in seen or []]


def _bridged_again(jobs, outcomes, quality_, preset, report):
    """DESIGN_RIM_BRIDGED, the end of the flag on a split 3MF: every part's picks weighed again with the whole
    file's evidence (every part's bodies), in the parent, as arithmetic (features.bridge_changes). A part handed only
    some of it (the parts before it, or those done first when parts run in processes) whose targets the rest would
    change is converted again with all of it, and the log says so and why. So every part ends with the picks the
    whole file's evidence gives, whatever order the parts were converted in: the same files in turn or in processes;
    only the number of parts converted again can differ. Returns the outcomes with the new ones in place."""
    fm = convert.features_mod
    # (a part that couldn't be built after its rims were read, _read_first, still says what they are: the others were
    # built with it, and leaving it out here would undo that: as in _rows_known)
    full = [(job.p, e[0], e[1]) for job in jobs for e in getattr(job, "seen", None) or getattr(job, "rims", None) or []]
    if not full:
        return outcomes
    redo = []
    for i, (job, (got, seconds, e)) in enumerate(zip(jobs, outcomes)):
        if e is not None or not getattr(job, "seen", None):
            continue
        changed, why = fm.bridge_changes(job.seen, [(lab, rows) for _, lab, rows in full])
        if not changed:
            continue
        job.bridge = [(lab, rows) for q, lab, rows in full if q != job.p]
        for name, labels in sorted(why.items()):
            parts = sorted({" ".join(lab.split(" ")[:2]) for lab in labels} - {f"part {job.p + 1}"},
                           key=lambda s: int(s.split(" ")[1]))
            unit = "inches" if name.startswith("inches") else "mm"
            report.log(f"Part {job.p + 1} (“{job.name}”) is converted again: "
                       f"{', '.join(parts[:-1]) + ' and ' + parts[-1] if len(parts) > 1 else parts[0] if parts else 'its other parts'} "
                       f"show this file's radii in {unit}")
        redo.append(i)
    if not redo:
        return outcomes
    again = list(_parts_in_turn([jobs[i] for i in redo], quality_, preset, report, forward=False))
    out = list(outcomes)
    for i, o in zip(redo, again):
        out[i] = o
    report.log(f"Bridged units: {len(redo)} of {len(jobs)} parts converted again with the whole file's evidence")
    return out


def _parts_at_once(jobs, share=1):
    """How many parts of a split project to convert at a time: one for every PARTS_PER_CORES cores, and no more
    than the free memory takes (each its own process with at least one worker, at workers.py's measures for the
    biggest part). share: how many engines are at work, this one among them (workers.others): each counts on its share alone."""
    n = max(1, min(len(jobs), PARTS_MOST, (os.cpu_count() or 2) // (PARTS_PER_CORES * share)))
    free = workers._free_memory()
    if free is not None and jobs:
        big = max(job.triangles for job in jobs)
        each = (workers.MAIN_KB + workers.WORKER_KB) * 2**10 * big + 2 * workers.WORKER_MB * 2**20
        n = max(1, min(n, int(workers.MEMORY_SHARE / share * free // each)))
    return n


class _Line:
    """A part's process's own line to the process that started it, for any of its threads."""

    def __init__(self, conn):
        self.conn, self.lock = conn, threading.Lock()

    def put(self, what):
        with self.lock:
            self.conn.send(what)


class _QueueReporter(Reporter):
    """The reporter of a part converted in a process of its own: its events go to the process that started it,
    which reports them as the part's (_PartReporter); its result is kept."""
    engine_told = True      # (by the project's)

    def __init__(self, queue, index, json_mode, quiet):
        super().__init__(json_mode, quiet)
        self.queue, self.index, self.res = queue, index, None

    def _emit(self, obj):
        if obj.get("event") == "result":
            self.res = obj
            return
        self.queue.put((self.index, "event", obj))


def _part_process(queue, index, src, dest, quality_, preset, sub, json_mode, quiet, at_once, numbers, writer=None,
                  bridge=None, cases=None, ahead=None):
    """In a process of its own: one part of a split project converted (_parts_in_processes). The last thing it
    sends is ("done", (result, seconds)) or ("failed", (the exception's type, its message, faults.kind of it));
    or ("other numbers", None), having done nothing, when this process's linear algebra doesn't give the bits the
    starting process's does (another BLAS kernel, workers.numbers): its file would differ in the last digits."""
    workers._watch_parent()
    queue = _Line(queue)
    restart.TOLD[0] = lambda kind, value: queue.put((index, "told", (kind, value)))
    if workers.numbers() != numbers:
        queue.put((index, "other numbers", None))
        return
    faults.own_run()
    workers.part_of_another = True
    # (its share of the cores and of the memory: the other parts' processes start workers too)
    workers.WORKERS = max(1, workers.WORKERS // at_once)
    workers.MEMORY_SHARE = workers.MEMORY_SHARE / at_once
    rep = _QueueReporter(queue, index, json_mode, quiet)
    t_part = time.time()
    last = None
    precision.set_file(writer, pin=True)    # (the part's reading, from the starting process: _part_reading)
    booking.hand(cases)                      # (its file's and object's cases)
    bridging = convert.features_mod._bridging(None)
    if bridging:
        convert.features_mod.bridge_hand(bridge or [])    # (DESIGN_RIM_BRIDGED: the parts done before it started)
    try:
        try:
            got = _one_part(src, dest, quality_, rep, preset, sub, ahead)
            kept = {k: got.get(k) for k in PART_KEYS + ("_rims_read",)}
            if bridging:
                kept["_rim_evidence"] = convert.features_mod.bridge_take()
            last = ("done", (kept, round(time.time() - t_part, 2)))
        except Exception as e:
            faults.caught(e)
            last = ("failed", (type(e).__name__, str(e), faults.kind(e)))
    finally:
        if last is None:
            # (in strict mode faults.caught raised a programming error again: the other process does the same)
            e = sys.exc_info()[1]
            last = ("failed", (type(e).__name__, str(e), faults.kind(e)) if e is not None
                    else ("RuntimeError", "its process ended early", None))
        queue.put((index,) + last)


def _as_raised(name, text, kind):
    """An exception standing for one raised in a part's own process: the same type name and message for the
    user, and the same kind for faults.caught (a programming error stays one)."""
    base = AssertionError if kind == "code" else MemoryError if kind == "memory" else Exception
    return type(name, (base,), {})(text)


def _parts_in_processes(jobs, at_once, quality_, preset, report, forward=True):
    """As _parts_in_turn, with the parts converted `at_once` at a time, each in a process of its own: a part's
    conversion reads nothing of another's. What a part reports is passed on in the parts' order (the earliest
    unfinished part's as it comes, a later part's once its turn comes), so the user is told the same things in
    the same order, and the results come in the same order too. forward: as in _parts_in_turn."""
    import multiprocessing
    from multiprocessing.connection import wait
    ctx = multiprocessing.get_context("spawn")
    procs = {}
    lines = {}          # (each part's own line to this process: ending a process that shares one can lock it for all the others)
    said = [collections.deque() for _ in jobs]
    ended = [False] * len(jobs)
    stops = [0] * len(jobs)
    warned = [set() for _ in jobs]      # (a part started again reads the same mesh: each of its warnings is given once)
    reps = [_part_reporter(report, job) for job in jobs]
    waiting = list(range(len(jobs)))
    numbers = workers.numbers()
    cur = 0
    bridging = convert.features_mod._bridging(None)
    known = []           # (DESIGN_RIM_BRIDGED: the evidence of the parts done so far, in the order they ended)
    units = not (bridging and forward and PARTS_SMALL_FIRST)      # (the units' line is said, or not wanted: _units_said)

    def start(i):
        job = jobs[i]
        if restart.ON and bridging:
            job.bridge = _rows_known(jobs, job) if forward or stops[i] else job.bridge
        elif forward:
            job.bridge = list(known) if bridging else None
        lines[i], theirs = ctx.Pipe(duplex=False)
        procs[i] = ctx.Process(target=_part_process, args=(theirs, i, job.src, job.dest, quality_, preset, job.sub,
                                                           report.json_mode, report.quiet, at_once * getattr(job, "share", 1), numbers,
                                                           getattr(job, "writer", None), job.bridge,
                                                           getattr(job, "cases", None), getattr(job, "ahead", None)))
        procs[i].start()
        theirs.close()
        workers._guard(SimpleNamespace(_processes={procs[i].pid: procs[i]}))    # (ends with this process)

    def heard(j, what, data):
        said[j].append((what, data))
        ended[j] = ended[j] or what != "event"
        if bridging and what == "done":
            jobs[j].seen = _part_labels(jobs[j], (data[0] or {}).pop("_rim_evidence", None))
            known.extend((lab, rows) for lab, rows, _, _ in jobs[j].seen)

    def told(j, kind, value):
        """(DESIGN_OFFRAMP, restart.tell) A part's finding: the parts in work that it makes useless are ended now and go
        back to the head of the line, to be made with it; what they had made that it doesn't touch is on disk
        (stages.Ahead). A part already done is looked at when all are (_bridged_again)."""
        for i, why in sorted(RULES[kind](jobs, j, value).items(), reverse=True):
            if i not in procs or ended[i] or stops[i] >= restart.MOST:
                continue
            stops[i] += 1
            _stop_part(procs.pop(i), lines.pop(i))
            if getattr(jobs[i], "seen", None):
                jobs[i].rims, jobs[i].seen = [(lab, rows) for lab, rows, _, _ in jobs[i].seen], None
            said[i].clear()
            waiting.insert(0, i)
            report.log(f"{why}. What is being made of it now would not be used, so it is stopped here and started again with "
                       "that known; its mended mesh and its features are kept")
    try:
        while cur < len(jobs):
            while waiting and sum(1 for i in procs if not ended[i]) < at_once:
                i = waiting.pop(0)
                units = units or _units_said(known, report)
                start(i)
            for conn in wait(list(lines.values()), timeout=0.2) if lines else ():
                i = next((k for k, c in lines.items() if c is conn), None)
                while i is not None and lines.get(i) is conn:
                    try:
                        _, what, data = conn.recv()
                    except (EOFError, OSError):
                        # (a part's process that ended; without a last word: stopped from outside, or out of memory)
                        lines.pop(i).close()
                        if not ended[i]:
                            procs[i].join()
                            heard(i, "failed", ("RuntimeError", f"its process ended early (exit code {procs[i].exitcode})", None))
                        break
                    if what == "told":
                        told(i, *data)
                    else:
                        heard(i, what, data)
                    if lines.get(i) is not conn or not _more_on(conn):
                        break
            while cur < len(jobs) and said[cur]:
                what, data = said[cur].popleft()
                if what == "event":
                    again = data.get("event") == "warning" and stops[cur] and data["message"] in warned[cur]
                    if data.get("event") == "warning":
                        warned[cur].add(data["message"])
                    if not again:
                        reps[cur]._emit(data)
                    continue
                if what == "other numbers":
                    # (every process of its own would say the same, and none has converted anything)
                    for proc in procs.values():
                        proc.terminate()
                    report.log("The parts are converted one after another after all: a process of its own doesn't "
                               "compute the same numbers as this one")
                    yield from _parts_in_turn(jobs[cur:], quality_, preset, report, forward=forward, known=known)
                    return
                cur += 1
                if what == "done":
                    yield data[0], data[1], None
                    continue
                try:
                    raise _as_raised(*data)
                except Exception as e:
                    faults.caught(e)
                    yield None, 0.0, e
    finally:
        for proc in procs.values():
            if proc.is_alive():
                proc.terminate()
        for proc in procs.values():
            proc.join()
        for conn in lines.values():
            conn.close()


def _more_on(line):
    """Whether a part's process has said more than was read. On Windows a line whose other end has closed can't be asked (poll
    raises BrokenPipeError): there is nothing on it, and the next wait hands it on as ended. Asked bare, a process that
    had ended by the time its last word was read took the whole project's conversion with it (2026-12-31)."""
    try:
        return line.poll()
    except OSError:
        return False


def _stop_part(proc, line):
    """End a part's process, and with it the worker processes it started (workers._guard and _watch_parent tie them to it)."""
    if proc.is_alive():
        proc.terminate()
    proc.join()
    line.close()


def _rows_known(jobs, job=None):
    """Every part's evidence of the file's units known by now, in the parts' order: [(label, rows)]. (A part that was
    read and then not built, or stopped, still says what its rims are.) job: the part it is for; its own is in it too, which
    changes nothing for a radius by itself (features._bridge_decide) and keeps what a body of it said late."""
    return [(e[0], e[1]) for q in sorted(jobs, key=lambda q: q.p) for e in getattr(q, "seen", None) or getattr(q, "rims", None) or []]


def _units_rule(jobs, j, entries):
    """(restart.tell's "units") Part j has read its rims (entries: features.bridge_take's). Which parts were made, up to
    now, with radii that the evidence known now reads otherwise: {part's place in jobs: the words for the user}. The sum is
    _bridged_again's; j itself is among them where another part spoke after j was started."""
    fm = convert.features_mod
    jobs[j].seen = _part_labels(jobs[j], entries)
    full, out = _rows_known(jobs), {}
    for i, job in enumerate(jobs):
        if not getattr(job, "seen", None):
            continue
        changed, why = fm.bridge_changes(job.seen, full)
        if changed:
            who = f"Part {jobs[j].p + 1} (“{jobs[j].name}”) shows" if i != j else "The other parts show"
            out[i] = (f"{who} this file's radii in {'inches' if any(n.startswith('inches') for n in why) else 'mm'}, which "
                      f"changes part {job.p + 1} (“{job.name}”)")
    return out


RULES = {"units": _units_rule}      # restart.tell's kinds: (jobs, the teller's place, the finding) -> {place of a part made useless: why}


def _convert_parts(path, out, quality_, report, preset, base):
    """A 3MF project split into parts: every part the app lists (MMM's reader, with the
    app's layout, overlap and touching-parts settings, so the parts and their numbers are the
    ones the app shows and names files by) converted on its own through the merged engine,
    one STEP each, as MMM's pipeline does for a split project (pipeline._convert_split).
    Each part goes in as MMM's mended mesh of it. None when the project has one part (the
    whole-plate path converts it)."""
    report = report or NULL
    t0 = time.time()
    report.stage("Reading the 3MF project", 0.0, 0.05)
    bodies, info = mio.load_and_prepare(path, repair=base.repair, remove_debris=base.remove_debris, report=NULL,
                                        layout=base.layout, merge=base.merge_overlaps, touching=base.touching_parts)
    if info.parts < 2:
        return None
    report.log(f"Split into {info.parts} parts: each is converted on its own with the merged engine")
    if PARTS_MM and base.unit != "mm":
        report.log("3MF files carry their own unit, so the STEP file is in millimeters")     # (as pipeline.convert says it)
    tmp = tempfile.mkdtemp(prefix="mms2c_parts_")
    used = set(o for o in base.part_outputs if o)
    steps, stated, own, left = [], [], {}, collections.Counter()
    try:
        objects, raws = convert.read_3mf(path, with_raw=True, left=left)
        stated = [w for elems in raws for w in _stated(elems)]
        file_reading = _plate_reading(objects, raws, steps=steps, own=own if PART_STEP else None)
        del objects, raws   # (the project's values aren't kept while its parts are converted)
    except Exception as e:  # (the reading only sets the floor; without it each part reads its own copy)
        faults.caught(e)
        file_reading = None
    threemf.tell_left_out(report, left, once=True)
    try:
        # (the file's case is made here, on the project's own header; each part's process gets it,
        # and its object's, since it reads a copy of the part whose header is ours)
        file_case = booking.file_case(path, file_reading, stated)
    except Exception as e:
        faults.caught(e)
        file_case = None
    results = []
    try:
        jobs = []
        for p, name in enumerate(info.part_names):
            shells = [sh for b, bp in zip(bodies, info.body_part) if bp == p for sh in b]
            if not shells:
                continue
            offsets = np.cumsum([0] + [len(sh.V) for sh in shells])
            V = np.vstack([sh.V for sh in shells])
            tris = np.vstack([sh.F + o for sh, o in zip(shells, offsets)])
            src = os.path.join(tmp, f"part{p + 1}.stl")
            (_write_exact if mio.PART_EXACT else _write_stl)(src, V, tris)
            dest = (base.part_outputs[p] if p < len(base.part_outputs) and base.part_outputs[p]
                    else mpipe._part_output_path(str(out), name, used))
            sub = mpipe.Options(**base.__dict__)
            sub.split, sub.part_outputs, sub.part_previews = False, [], []
            sub.merge_overlaps, sub.touching_parts = False, "ask"      # (joined by the reader just now: not asked for again of each part)
            if PARTS_MM:
                # (the reader made it mm; the part goes on as an STL, which would be taken for the setting's unit)
                sub.unit, sub.stated_unit = "mm", True
            sub.preview = base.part_previews[p] if p < len(base.part_previews) and base.part_previews[p] else None
            sub.product_name = name
            lo, hi = 0.05 + 0.95 * p / info.parts, 0.05 + 0.95 * (p + 1) / info.parts
            writer = _part_reading(file_reading, V, steps, exact=mio.PART_EXACT, F=tris,
                                   made_of=info.part_made_of[p], own=own if PART_STEP else None)
            jobs.append(SimpleNamespace(p=p, name=name, src=src, dest=dest, sub=sub, lo=lo, hi=hi, triangles=len(tris),
                                        writer=writer,
                                        cases=None if file_case is None else
                                        {"file": file_case.as_dict(),
                                         "object": booking.object_case(file_case, name, writer, info.part_stated[p]).as_dict()}))
        work = _work_order(jobs)
        share = 1 + workers.others() if PARTS_AT_ONCE else 1
        at_once = _parts_at_once(jobs, share) if PARTS_AT_ONCE else 1
        if at_once > 1:
            for job in jobs:
                job.share = share
            report.log(f"{at_once} parts are converted at a time, each in a process of its own (one for every {PARTS_PER_CORES} of {os.cpu_count()} processors, as far as the "
                       "memory goes" + (f"; shared with {share - 1} other conversion{'s' if share > 2 else ''}" if share > 1 else "") + ")")
        elif PARTS_AT_ONCE and len(jobs) > 1:
            report.log("The parts are converted one after another: there is room for one at a time")
        if restart.ON:
            for job in jobs:        # (a part stopped, or converted again at the end, takes up its mesh and features)
                job.ahead = (os.path.join(tmp, f"ahead{job.p + 1}"), False)
        two = PARTS_FRONTS_FIRST and len(work) > 1 and convert.features_mod._bridging(None)
        if two:
            _read_first(work, at_once, quality_, preset, report, tmp)
        told = {}       # the parts told of as they finished: place in the project -> the result told

        def tell(job, got, seconds):
            p, name = job.p, job.name
            r = {k: got.get(k) for k in PART_KEYS}
            r.update({"index": len(told), "part": p, "name": name, "output": job.dest, "preview": job.sub.preview,
                      "seconds": seconds,
                      "triangles": info.part_triangles[p] if p < len(info.part_triangles) else job.triangles})
            r["presets"] = r["presets"] or ([r["preset"]] if r["preset"] else [])
            report.part(r)
            told[p] = (got, r)
            return r

        def as_they_come(outcomes):
            # (told at once where nothing later can change a part: every part's rims were read before any was built, or they
            # aren't weighed at all. Stopped after 15 parts of 20, 15 are there. A part converted again after all is told again)
            for job, (got, seconds, e) in zip(work, outcomes):
                if e is None and (two or not convert.features_mod._bridging(None)):
                    tell(job, got, seconds)
                yield got, seconds, e

        if at_once > 1:
            outcomes = _parts_in_processes(work, at_once, quality_, preset, report, forward=not two)
        else:
            outcomes = _parts_in_turn(work, quality_, preset, report, forward=not two)
        outcomes = list(as_they_come(outcomes))
        if work is not jobs:
            # (back in the parts' own order: what is weighed, reported and named below goes by it)
            done = {job.p: outcome for job, outcome in zip(work, outcomes)}
            outcomes = [done[job.p] for job in jobs]
        if convert.features_mod._bridging(None):
            # (DESIGN_RIM_BRIDGED: every part converted before any is reported, then weighed with the whole file's
            # evidence: _bridged_again)
            outcomes = _bridged_again(jobs, list(outcomes), quality_, preset, report)
        for job, (got, seconds, e) in zip(jobs, outcomes):
            p, name = job.p, job.name
            if e is not None:
                report.warn(f"The part “{name}” couldn't be converted and was left out ({type(e).__name__}: {e}).")
                continue
            r = told[p][1] if p in told and told[p][0] is got else tell(job, got, seconds)
            r["index"] = len(results)
            results.append(r)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if not results:
        raise mpipe.ConversionError("None of the parts could be converted.")
    presets = [r["preset"] for r in results]
    res = {
        "output": results[0]["output"],
        "outputs": [r["output"] for r in results],
        "split": True,
        "parts": results,
        "preset": presets[0] if all(x == presets[0] for x in presets) else "mixed",
        "presets": sorted({x for r in results for x in r["presets"]}),
        "valid": all(r["valid"] is not False for r in results) if base.validate else None,
        "seconds": round(time.time() - t0, 2),
        "input": info.as_dict(),
        "mesh_check": info.mesh_check,
        # (as pipeline._convert_split sums them up: the apps show these for the whole project)
        "checked": all(r.get("checked") for r in results),
        "check_ok": all(r.get("check_ok") for r in results),
        "checks": [{**i, "message": f"{r['name']}: {i.get('message', '')}"} for r in results for i in r.get("checks") or []],
        "repaired": mpipe.repair_steps(results),
        "fidelity": mpipe.fidelity_summary([r["fidelity"] for r in results if r.get("fidelity")]),
        "route": {"file": file_case.line(booking.LINE_KEYS) if file_case is not None else None,
                  "parts": [r.get("route") for r in results]},
    }
    for k in ("solids", "shells", "faces", "edges", "volume", "mesh_volume", "file_size"):
        res[k] = sum(r[k] or 0 for r in results)
    report.result(res)
    return res


def _convert_other(path, out, quality_, report, preset, base=None):
    """An OBJ, PLY or OFF file through the merged engine for Auto and CAD (Tuna's choice,
    2026-10-31: the new engine for every mesh): its triangles, as MMM's reader reads them,
    are saved as an STL and converted as one. (The app does the same, and also sends a 3MF
    split into parts through it part by part: Mesh-Mix-S2C engine/mms2c/merged.py.)"""
    tmp = tempfile.mkdtemp(prefix="mms2c_mesh_")
    try:
        T = mio.read_any(str(path))
        # (the STL written below holds float32 casts of the file's numbers; how the file itself wrote them is read here
        # and held through the conversion, so a 6-decimal OBJ keeps its own floor: precision.set_file)
        V = T.reshape(-1, 3)
        precision.set_file(_soup_reading(V), pin=True)
        src = os.path.join(tmp, os.path.splitext(os.path.basename(str(path)))[0] + ".stl")
        if OTHER_EXACT:
            # (a 6-decimal OBJ's corners moved by up to 17 of its own steps in the STL)
            _write_exact(src, V, np.arange(len(V)).reshape(-1, 3), mio.COPY_HEAD)
        else:
            _write_stl(src, V, np.arange(len(V)).reshape(-1, 3))
        sub = mpipe.Options(**(base.__dict__ if base is not None else {}))
        sub.product_name = sub.product_name or os.path.splitext(os.path.basename(str(path)))[0]
        return convert_file(src, out, quality_, report, preset=preset, base=sub)
    finally:
        precision.set_file(None, pin=False)
        shutil.rmtree(tmp, ignore_errors=True)


JOINED = ("overlaps", "touching_parts")     # the mesh check's words on the pieces a user can have joined (meshcheck.prepare_part, touching_issue)


def _aside(tris, lone):
    """A part's triangles in two, for the mesh check to mend and join: those it may, and beside them those it would join although nobody asked (None: none).
    - The open surfaces lying loose in it: the check closes every open piece, and what it closed it would join: a lid over a construction face, and a solid
      nobody drew.
    - lone: where some bodies overlap, the closed ones that overlap nothing. One that only touches another along a wall was joined to it all the same: the check
      takes the wall for one left inside the part, before it looks for overlaps; two bodies that touch stay two."""
    from . import repair
    from mmm.meshcheck import _to_manifold, overlapping_bodies
    T = F.one_value(tris)
    rows = np.nonzero(np.isfinite(T).all(axis=(1, 2)))[0]
    pts, corner = np.unique(T[rows].reshape(-1, 3), axis=0, return_inverse=True)
    corner = corner.reshape(-1, 3)
    whole = (corner[:, 0] != corner[:, 1]) & (corner[:, 1] != corner[:, 2]) & (corner[:, 2] != corner[:, 0])
    rows, corner = rows[whole], corner[whole]
    out = np.zeros(len(tris), bool)
    if repair.LOOSE and len(repair._open_edges(corner)):
        mask, _ = repair._loose_pieces(pts, repair._orient(pts, corner)[0])
        if mask is not None:
            out[rows[mask]] = True
            rows, corner = rows[~mask], corner[~mask]
    if lone:
        body = bodies_mod.body_of(pts, corner)
        pieces = [(shell, np.nonzero(body == k)[0][on]) for k in range(int(body.max(initial=-1)) + 1) for shell, on in _shells_of(pts, corner[body == k])]
        made = _nest([p[0] for p in pieces], [[] for _ in pieces])
        overlap = {k for g in overlapping_bodies([b.shells for b in made]) for k in g}
        for k, b in enumerate(made):
            # (a body the test for overlaps can't read is left to the check, which mends it first: a mount's 11,848 triangles, one body with pinched corners,
            # passed for one that overlaps nothing, and stayed apart from the clips that stand in it)
            if overlap and k not in overlap and all(s.closed for s in b.shells) and _to_manifold(b.shells) is not None:
                out[rows[np.concatenate([pieces[p][1] for p in b.pieces])]] = True
    return (tris[~out], T[out]) if out.any() else (tris, None)      # (corners that are one written as one, so that these pieces are closed as they stand)


def _pieces(T):
    """Triangles (n, 3, 3) as shells, corners of equal value made one."""
    V, F_ = np.unique(T.reshape(-1, 3), axis=0, return_inverse=True)
    return mio.split_shells(V, F_.reshape(-1, 3))


def _convert_joined(path, out, quality_, report, preset, base):
    """An STL or a whole 3MF whose pieces the user asked to have as one solid: the pieces of a part that overlap (base.merge_overlaps), the parts of an
    object that touch (base.touching_parts "merge"). Our front end builds every body by itself and knows nothing of that wish, so the STEP file still held
    two solids. The pieces are joined in the mesh, by the mesh check that told the user of them, and the joined mesh is converted in the file's place, as
    each part of a split project goes in as its mended mesh (_convert_parts) and a part without its thread does (placed.py): how the file wrote its numbers
    and what program made it are still read from the file. None: the file goes on as it is, its pieces apart, because there was nothing to join or because no
    sound solid came of it. A wish that fails must not leave the user with less than no wish: a mount of 15 pieces, 15 solids without it, was saved as two
    open surfaces."""
    plate = str(path).lower().endswith(PLATE_FORMATS)
    writer = precision.file_writer() if plate or precision._FILE[1] else _soup_reading(mio.read_stl(str(path)).reshape(-1, 3))
    left, stated = _PLATE_LEFT[0] if plate else None, [w for o in (_PLATE_OBJECTS[0] or [] if plate else []) for w in o[4]]
    report.stage("Joining the pieces into one solid", 0.0, 0.01)
    try:
        # (a plate shown whole counts every two things that touch on it; else only the parts of one object: PLATE_FALLBACK)
        bodies, info = mio.load_and_prepare(path, repair=base.repair, remove_debris=base.remove_debris, report=NULL,
                                            layout="plate" if base.layout == "plate" else "objects", merge=base.merge_overlaps,
                                            touching=base.touching_parts, aside=lambda T: _aside(T, base.touching_parts != "merge"), verify=False)
    except MemoryError:
        raise
    except Exception as e:
        faults.caught(e)
        report.warn(f"The pieces of this file couldn't be joined ({type(e).__name__}: {e}), so they stay separate solids.")
        return None
    said = [i for i in info.mesh_check["issues"] if i["code"] in JOINED]
    if not info.joined:
        if said:
            report.warn("The pieces of this file couldn't be joined in its mesh, so they stay separate solids.")
        else:
            report.log("No pieces of this file overlap or touch each other, so there is nothing to join")
        return None
    parts = [(name, [b for b, p in zip(bodies, info.body_part) if p == k] + [[s] for T in info.loose[k] for s in _pieces(T)])
             for k, name in enumerate(info.part_names)]
    sub = copy.copy(base)
    sub.merge_overlaps, sub.touching_parts, sub.split, sub.part_outputs, sub.part_previews = False, "ask", False, [], []
    sub.open_before = sum(not all(s.closed for s in b) for b in bodies)
    sub.mended_before = [w for w in [_mended_words([i for i in info.mesh_check["issues"] if i["code"] not in JOINED])] if w]
    precision.set_file(writer)
    try:
        case = booking.file_case(path, writer, stated)
    except Exception as e:
        faults.caught(e)
        case = None
    tmp = tempfile.mkdtemp(prefix="mms2c_joined_")
    try:
        src = os.path.join(tmp, os.path.basename(str(path)))
        if plate:
            # (a plate again, not an STL: its objects are mended and built apart, and two that lie against each other stay two)
            held = [k for k, (_, bodies_) in enumerate(parts) if bodies_]
            _COPY_OF[0] = src, _object_readings(path, [mio._body_mesh(parts[k][1]) for k in held], [info.part_made_of[k] for k in held], [info.part_stated[k] for k in held])
            mio.write_3mf(src, [parts[k] for k in held])
        else:
            V, corners = mio._body_mesh(parts[0][1])
            # (its corners are still to be joined: joining two pieces leaves some a hair apart where two flats lie on one height)
            if mio.is_exact(path) or writer is not None and not writer.values32:
                _write_exact(src, V, corners, mio.COPY_HEAD)
            else:
                _write_stl(src, V, corners)
        _JOINED_MESH[0] = src, [b for _, bs in parts for b in bs]
        held, why = _Withheld(report), None
        try:
            with placed._as_the_file(case):
                res = convert_file(src, out, quality_, held, preset, sub)
            if not res.get("solids"):
                why = "it came out without a solid"
            elif res.get("valid") is False and not any(info.loose):     # (a loose surface saved beside the solid makes a file not valid by itself)
                why = "the solid came out with errors"
        except MemoryError:
            raise
        except _NotClosed as e:
            res, why = None, str(e) or type(e).__name__
        except Exception as e:
            faults.caught(e)
            res, why = None, str(e) or type(e).__name__
        if why is None:
            for i in said:
                (report.warn if i["status"] == "not_fixed" else report.log)(f"{i['problem']}: {i['result'][:1].lower()}{i['result'][1:]}")
            if left:
                threemf.tell_left_out(report, left)
            held.release()
            return res
        workers.stop()
        record = os.path.splitext(str(out))[0] + ".faults.json"
        if res is not None and res.get("faults_file") and os.path.exists(record):       # (kept, under a name of its own: the file saved now has its own record)
            os.replace(record, record[:-len(".faults.json")] + ".merging.faults.json")
        report.warn(f"The pieces were joined in the mesh, but no sound part could be made of it ({why}), so they stay separate solids.")
        return None
    finally:
        _COPY_OF[0] = _JOINED_MESH[0] = None
        shutil.rmtree(tmp, ignore_errors=True)


class _Withheld(placed._Through):
    """The report of a conversion that may yet be given up: its stages and its log are handed on, its warnings and its result only when it is kept (release)."""

    def __init__(self, report):
        super().__init__(report, (placed._so_far(report), 1.0))
        self.warned, self.res = [], []

    def warn(self, m, *a):
        self.warned.append((m, *a))

    def result(self, res):
        self.res.append(res)

    def release(self):
        for m in self.warned:
            self._report.warn(*m)
        for res in self.res[-1:]:
            self._report.result(res)


def _object_readings(path, meshes, made_of, stated):
    """For each object of the joined copy of the plate at path (meshes: their corners and triangles; made_of: the written meshes each is made of): how the
    user's file wrote it, as for a split project's parts (_part_reading), and the units it states. The copy's own numbers say nothing of that."""
    try:
        objects, raws = convert.read_3mf(path, with_raw=True)
        steps, own = [], {}
        whole = _plate_reading(objects, raws, steps=steps, own=own if PART_STEP else None)
        return [(_part_reading(whole, V, steps, exact=True, F=F_, made_of=m, own=own if PART_STEP else None), s) for (V, F_), m, s in zip(meshes, made_of, stated)]
    except Exception as e:      # (the reading only sets the floor: then each object has the whole file's)
        faults.caught(e)
        return [(precision.file_writer(), s) for s in stated]


@contextlib.contextmanager
def _keeping():
    """(DESIGN_OFFRAMP) Round one part's conversion: what its front makes is kept on disk, for a run started again
    (stages.Ahead), and what its bodies' radii were decided by is recorded. A split project's part has both already
    (_convert_parts). Gives restart.run's `kept`."""
    fm, folder = convert.features_mod, None
    if not restart.ON:
        yield None
        return
    recording = fm._bridge_recording
    if stages.AHEAD[0] is None:
        folder = tempfile.mkdtemp(prefix="mms2c_parts_")
        stages.AHEAD[0] = stages.Ahead(folder, False, keep=True)
    if not recording:
        fm.bridge_hand([])
    try:
        yield stages.AHEAD[0].words
    finally:
        if not recording:
            fm.bridge_hand(None)
        if folder is not None:
            stages.AHEAD[0] = None
            shutil.rmtree(folder, ignore_errors=True)


def _run_left():
    """What a run that was left leaves behind in this process, cleared before the next: its workers, still at its work, and
    what its bodies' radii were decided by."""
    workers.stop()
    convert.features_mod._bridge_seen.clear()


@workers.converting(PARTS_AT_ONCE)
def convert_file(path, out, quality_=None, report=None, preset="auto", base=None):
    """Convert one mesh file with the merged engine into the STEP file out: MMM's result
    dict (faces, validity, how closely it follows the mesh...). preset: "auto" (the
    method chosen per body, see _Route), "cad" (a mechanical part: our features and CAD
    faces for every body), "smooth" (an artistic model: smooth surfaces, no feature
    finding). The retired "precise" and "exact" get Auto, with a note (pipeline.RETIRED_PRESETS).
    base: the settings the engine's command line was given (mmm.pipeline.Options: unit, tolerance,
    repair, preview, a 3MF split into parts...), which the merged pipeline keeps."""
    report = report or Reporter()
    tell_engine(report)
    faults.reset()
    meshguard.start()
    if base is not None and base.split and str(path).lower().endswith(PLATE_FORMATS):
        res = _convert_parts(path, out, quality_, report, preset, base)
        if res is not None:
            return _mark_repair_moved(res, report, _said_unit(path, base))
    if quality_ is not None:
        mpipe.Options(quality=quality_)     # (refuses NaN and out of range: OptionError)
    if str(path).lower().endswith(OTHER_FORMATS) and preset in ("auto", "cad") + mpipe.RETIRED_PRESETS:
        return _convert_other(path, out, quality_, report, preset, base)
    stl, n, diag = _entrance(path, out)
    if stl and base is not None and (base.merge_overlaps or base.touching_parts == "merge"):
        t0 = time.time()
        res = _convert_joined(path, out, quality_, report, preset, base)
        if res is not None:
            return res
        base = copy.copy(base)
        base.merge_overlaps, base.touching_parts = False, "ask"     # (tried, and not asked for again on the way)
        report = placed._Counted(report, time.time() - t0)
    if stl and not FRONT_SIZES[0] <= diag <= FRONT_SIZES[1]:
        # (MMM's mesh check then gives its own note on the unit)
        report.warn(f"This model is {diag:.3g} units across, outside the sizes feature finding "
                    "works at, so it is converted without it")
        stl = False
    elif stl and not UNIT_NOTE[0] <= diag <= UNIT_NOTE[1]:
        if PARTS_MM and (str(path).lower().endswith(PLATE_FORMATS) or getattr(base, "stated_unit", False)):
            report.warn(f"The model is {diag:,.3g} mm across, by the unit the 3MF file states.")      # (the Units setting has no say there)
        else:
            report.warn(f"The model is {diag:,.3g} units across. If it was made in "
                        + ("inches or meters" if diag < UNIT_NOTE[0] else "a smaller unit than millimeters")
                        + ", change Units in the settings.")
    if not stl and stages.AHEAD[0] is not None and stages.AHEAD[0].reading:
        return None     # (no features are looked for in this part: nothing to read ahead)
    q = quality_ if quality_ is not None else quality(n)
    if placed.ON and stl and preset in ("auto", "cad"):
        return placed.convert(path, out, q, report, lambda p, o, r, b: _convert_usual(p, o, q, r, preset, b, True, _entrance(p, o)[1]), base)      # (q: the whole part's, for its plain part too)
    return _convert_usual(path, out, quality_, report, preset, base, stl, n)


def _convert_usual(path, out, quality_, report, preset, base, stl, n):
    """convert_file for one file that is no split project, past the entrance (stl: our front end reads it; n: its triangles)."""
    q = quality_ if quality_ is not None else quality(n)

    def go():
        opts = mpipe.Options(**(base.__dict__ if base is not None else {}))
        opts.preset, opts.quality, opts.judge_floor, opts.fewest_faces = preset, q, JUDGE_FLOOR, True
        if PLATE_FALLBACK and str(path).lower().endswith(PLATE_FORMATS):
            # (a 3MF that comes here is converted as its whole plate, in one file. Where our front end fails on it, or isn't asked,
            # MMM's reader takes over, and it gave one copy of each part, moved off its place. "objects": two objects that lie against
            # each other on the plate stay two, as with our front end, also where touching parts are to be merged)
            opts.layout, opts.split = "objects", False
        return mpipe.convert(str(path), str(out), opts, report, front=front if stl else None)
    try:
        with _keeping() as kept:
            return _mark_repair_moved(restart.run("part", go, report, kept, _run_left), report, _said_unit(path, base))
    finally:
        workers.finish()
        workers.stop()      # (the conversion's one pool: each worker holds a copy of the mesh)
        seedkeep.forget()   # (EFF_SEEDS_KEPT)


_job = None     # the job object of _end_with_me (its handle must live as long as the process)


def _end_with_me():
    """Put this process in a Windows job object that ends every process in it when its
    last handle closes, which is when this process ends, however it ends: ended from
    outside (the task manager, a test's time limit), the merged engine left its worker
    pools running (25 processes after a 10 GB conversion, with the rivals of the time).
    Children join the job as they start. Returns the handle, kept for the process's life
    (None if it couldn't be made, or off Windows). From Mesh-Mix-S2C's engine/mmm_engine.py
    (2026-10-26), where every engine process starts this way."""
    if os.name != "nt":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        class Basic(ctypes.Structure):
            _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong), ("PerJobUserTimeLimit", ctypes.c_longlong),
                        ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                        ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                        ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
                        ("SchedulingClass", wintypes.DWORD)]

        class Extended(ctypes.Structure):
            _fields_ = [("BasicLimitInformation", Basic), ("IoInfo", ctypes.c_ulonglong * 6),
                        ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                        ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]

        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateJobObjectW.restype = wintypes.HANDLE
        k32.CreateJobObjectW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p]
        k32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        k32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        job = k32.CreateJobObjectW(None, None)
        if not job:
            return None
        info = Extended()
        info.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        ok = k32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info))  # extended limits
        if not ok or not k32.AssignProcessToJobObject(job, k32.GetCurrentProcess()):
            return None
        return job
    except Exception as fault:
        faults.caught(fault)
        return None


EXIT_DONE = 0           # saved, sound, and it follows the mesh
EXIT_FAILED = 1         # no file: the message says why (mmm.cli.failure)
EXIT_POOR = 3           # saved, but not sound or valid, or it doesn't follow the mesh
EXIT_FAULT = 4          # saved, but a bug in the engine got in the way (the result's "code_errors")


def _said_unit(path, base):
    """The unit a result's numbers are in: a 3MF is saved in millimetres, any other file in the unit chosen for it."""
    return "mm" if str(path).lower().endswith(PLATE_FORMATS) else getattr(base, "unit", "mm")


def _mark_repair_moved(res, report, unit="mm"):
    """(DESIGN_VERDICT_FACE) A result whose mesh repair moved the surface farther than fidelity.FACE_OFF_LIMIT to patch a
    self-crossing knot is poor, as a face standing that far off would be: the faces follow the mended mesh, and the judge,
    measuring that, calls them close (00008697: a speck patch moved a true surface 0.255 mm, 00000492 0.25, tc-hotend
    0.83). The file is kept as it is; the result says so, and so does the exit code."""
    from mmm import fidelity as _fid
    if not _fid.VERDICT_FACE or not isinstance(res, dict):
        return res
    checks = [res.get("mesh_check") or {}, (res.get("input") or {}).get("mesh_check") or {}]
    moved = max((c.get("repair_moved") for c in checks if c.get("repair_moved")), key=lambda m: m["distance"], default=None)
    if moved is None or moved["distance"] <= _fid.FACE_OFF_LIMIT:
        return res
    words = (f"mending the mesh moved its surface {moved['distance']:.2f} {unit} near ("
             + ", ".join(f"{x:.1f}" for x in moved["at"]) + f") to patch a spot where it crosses itself, more than "
             f"{_fid.FACE_OFF_LIMIT:g} {unit}")
    fit = res.get("fidelity")
    if isinstance(fit, dict):
        fit["ok"] = False
        fit["face_poor"] = True
        fit["face_words"] = list(fit.get("face_words", [])) + [words]
    report.warn("The converted shape follows the mended mesh, but " + words + ". The file is saved as it is; check that "
                "spot before relying on it.")
    return res


def exit_code(res):
    """The exit code for a saved result: a script or a benchmark that reads only this must not
    take a file that isn't sound for a success. (2 is argparse's, for a wrong command line.)"""
    if res.get("code_errors"):
        return EXIT_FAULT
    fit = res.get("fidelity") or {}
    if res.get("valid") is False or res.get("sound") is False or fit.get("ok") is False:
        return EXIT_POOR
    return EXIT_DONE


def main(argv=None):
    import argparse
    import json
    import os
    import sys
    ap = argparse.ArgumentParser(prog="stl2curves (merged)", description=__doc__.strip().splitlines()[0])
    ap.add_argument("input")
    ap.add_argument("-o", "--output")
    ap.add_argument("--quality", type=float, help="MMM's quality, 0-1 (default: by triangle count)")
    ap.add_argument("--json", action="store_true", help="progress as JSON lines on stdout")
    ap.add_argument("--preset", choices=("auto", "cad", "smooth", "precise"), default="auto",
                    help="cad: a mechanical part; smooth: an artistic model; auto (default): chosen for each "
                         "body by its shape; precise: retired, converts with auto")
    ap.add_argument("--merge-overlaps", action="store_true", help="join overlapping pieces of a part into one solid")
    ap.add_argument("--touching-parts", choices=("ask", "split", "merge"), default="ask",
                    help="3MF: merge joins the parts of an object that touch into one solid; else they stay separate")
    ap.add_argument("--keep-debris", action="store_true", help="keep tiny loose pieces")
    if threadnames.ON:
        threadnames.option(ap)
    a = ap.parse_args(argv)
    out = a.output or os.path.splitext(a.input)[0] + ".step"
    report = Reporter(json_mode=a.json)
    global _job
    if argv is None:            # (the command line, not a script or a test calling main)
        _job = _end_with_me()
        convert.small_meshes_too()
    try:
        asked = {k: v for k, v, usual in (("threads", getattr(a, "threads", "real"), "real"), ("merge_overlaps", a.merge_overlaps, False),
                                          ("touching_parts", a.touching_parts, "ask"), ("remove_debris", not a.keep_debris, True)) if v != usual}
        base = mpipe.Options(**asked) if asked else None
        res = convert_file(a.input, out, a.quality, report, a.preset, base)
    except Exception as e:  # not engine work: the top, where a failure is reported
        # (the same messages as MMM's command line, and a JSON error event with --json)
        from mmm.cli import failure
        return failure(e, a.input, report)
    if not a.json:
        print(json.dumps({k: v for k, v in res.items() if k != "input"}, indent=1, default=str))
    return exit_code(res)


if __name__ == "__main__":
    # (the package's own module runs the conversion: functions and classes are then stl2curves.merged's, the name every other
    # module, the workers and a saved stage know them by, not __main__'s)
    from mms2c import merged as _merged
    raise SystemExit(_merged.main())
