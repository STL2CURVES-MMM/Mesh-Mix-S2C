"""stl2curves: convert STL meshes and 3MF projects into solid STEP files with true
curved surfaces (see README.md). The command line is `stl2curves` (convert.main)."""

__version__ = "5.0.0-test.3"

import os as _os
import platform as _platform
import sys as _sys

BLAS_CORE = "Sandybridge"   # OpenBLAS kernel family every x86-64 PC with AVX runs alike (see _pin_blas)


def _has_avx():
    """Whether this processor runs AVX code, found without loading numpy (Windows and Linux;
    elsewhere unknown, so False)."""
    try:
        if _sys.platform == "win32":
            import ctypes
            return bool(ctypes.windll.kernel32.IsProcessorFeaturePresent(39))     # (PF_AVX_INSTRUCTIONS_AVAILABLE)
        if _sys.platform.startswith("linux"):
            with open("/proc/cpuinfo") as f:
                for line in f:
                    if line.startswith("flags"):
                        return "avx" in line.split()
    except Exception:  # not engine work: finding out about the processor, False when unsure
        pass
    return False


def _pin_blas():
    """Run numpy's and scipy's OpenBLAS on one kernel family on every PC.

    OpenBLAS picks a kernel built for the processor it finds (AVX-512 on a new laptop, AVX2 on
    an older desktop), and the kernels round the last digit differently. A last-digit
    difference is harmless, except where a decision sits right on its threshold: then the
    two machines decide it differently and the difference grows from there (stl2step's test13
    gave 106 faces on one machine and 94 on the other from the same code). The AVX kernels
    run on every x86-64 processor with AVX, alike, so all of them give the same result.

    Not the Haswell (AVX2) kernels, which this pin used until 2.0.2: on a Ryzen 9 9955HX3D (Zen 5)
    they end the process with an access violation in numpy's solve, with nothing else loaded,
    from about size 200 when called repeatedly (OpenBLAS 0.3.34; not on an Intel Xeon with
    AVX-512). A pipe's spline fit of size 186 ended whole conversions that way. tests/mmm/test_blas_pin.py
    runs these calls in a child process. Set
    before numpy loads (it reads the setting once), and inherited by the worker processes.
    Not set over the user's own choice, nor when numpy is already loaded in this process: its
    workers must then run the kernel it runs. That case is said on the error output: a script
    of ours that imports numpy first gets other last digits than a conversion, and so at times
    other faces, which four times passed for a fault of the engine (11-06, 12-01, 12-19 and
    12-27 of 2026; a written rule didn't hold). Macs use Apple's own library and can't be
    pinned this way."""
    if "OPENBLAS_CORETYPE" in _os.environ:
        return
    if _platform.machine().lower() in ("amd64", "x86_64") and _has_avx():
        if "numpy" not in _sys.modules:
            _os.environ["OPENBLAS_CORETYPE"] = BLAS_CORE
        elif _sys.stderr is not None:       # (None in an app without a console)
            print("stl2curves: numpy was loaded before stl2curves, so this process rounds the last digit in its own way and can "
                  "give other faces than a conversion does. Import stl2curves first.", file=_sys.stderr)


_pin_blas()


# The standing engine settings (2026-11-24): what the owners adopted and the benchmark measures, as the engine's own
# defaults, so that the app and a plain `python -m mms2c.merged` convert the way the benchmark does. Until now only
# bench/run_set.py set them (from bench/standing.env, which tests/mmm/test_standing.py holds equal to this table), and a
# user's conversion ran with none of them. A setting already in the environment is left alone; MM_S2C_NO_STANDING=1
# leaves them all out (the engine as its code defaults have it). Set before any engine module is imported, because many
# are read at import, and inherited by the worker processes.
STANDING = {
    "DESIGN_TIERS": "1",
    "DESIGN_NOISE_VETO": "1",
    "DESIGN_TIER_STRIPS": "2",
    "DESIGN_TIER_CORNERS": "6",
    "DESIGN_SKETCH": "1",
    "DESIGN_DIR_CONSENSUS": "1",
    "DESIGN_PCURVE_CHECK": "1",
    "DESIGN_PCURVE_MORE": "1",
    "DESIGN_TWO_RINGS": "1",
    "DESIGN_CLAIM_POOL": "1",
    "DESIGN_NO_SAME_RETRY": "1",
    "DESIGN_CORNER_NOFOLD": "1",
    "DESIGN_CORNER_JOIN": "1",
    "DESIGN_FIX_AREA": "1",
    "DESIGN_SIGNED_ALT": "1",
    "DESIGN_SPAN_SINGLE": "1",
    "DESIGN_CLAIM_OPEN": "1",
    "DESIGN_CHORD_JUDGE": "1",
    "DESIGN_APEX_CAP": "1",
    "DESIGN_CHORD_NEIGHBOUR": "1",
    "DESIGN_SEAM_NEAR": "1",
    "DESIGN_SWEEP_UNLOCKED": "1",
    "DESIGN_SWEEP_TURN": "1",
    "DESIGN_SWEEP_AXIS": "0",
    "DESIGN_SWEEP_KEEP_EXACT": "4",
    "DESIGN_SWEEP_LOCKED_FF": "1",
    "DESIGN_SWEEP_ORDER": "1",
    "DESIGN_SWEEP_STRETCH": "1",
    "DESIGN_SWEEP_OVER_FF": "1",
    "DESIGN_SWEEP_CUT_PAYS": "1",
    "DESIGN_SWEPT_PCURVE": "1",
    "DESIGN_SWEEP_KINK": "1",
    "DESIGN_SKETCH_LINE_PLANE": "1",
    # (bundle4, 2026-11-25: the freeform bundle, the profile bundle and its sketch-lin steps)
    "DESIGN_BAND_FRAME": "1",
    "DESIGN_PATCH_SEEDS": "1",
    "DESIGN_QUADFACE": "1",
    "DESIGN_ROUND_ON_CORNERS": "1",
    "DESIGN_STATED_GIVE_BACK": "1",
    "DESIGN_STATED_ONLY": "1",
    "DESIGN_SWEEP_STATED": "1",
    "DESIGN_GIVE_BACK_JOIN": "1",
    "DESIGN_SEAM_NEAR_TOL": "1",
    "DESIGN_RING_DETERMINED": "1",
    "DESIGN_R1_TRIM": "1",
    "DESIGN_QF_SPARSE": "1",
    "DESIGN_QF_LEAN": "1",
    "DESIGN_QF_CACHE": "1",
    "EFF_SPLU": "1",
    "EFF_BASIS": "1",
    "EFF_EXCESS": "1",
    "EFF_REJUDGE": "1",
    "EFF_SEED_STOP": "1",
    "EFF_PROJECT_ONCE": "1",
    "DESIGN_SWEEP_CLAMP": "1",
    "DESIGN_SWEEP_CLAMP_ENDS": "1",
    "DESIGN_SKETCH_EXACT_SKIP": "1",
    "EFF_SKETCH_ONCE": "1",
    "EFF_SKETCH_TRIOS": "1",
    "EFF_SKETCH_EMPTY": "1",
    "DESIGN_SKETCH_GROW": "1",
    # (bundle5, 2026-11-25)
    "DESIGN_PROFILE_STATED": "1",
    "DESIGN_SAVED_TINY": "1",
    "DESIGN_REPAIR_SOUND": "1",
    "DESIGN_SKETCH_GROW_ALONG": "1",
    # (chord strips, 2026-11-25)
    "DESIGN_CHORD_STRIP": "1",
    "DESIGN_CONE_CYLINDER": "1",
    # (bundle6, 2026-11-25: the extrusion reading and the swept surfaces' sag, Profile Surfaces)
    "DESIGN_PRISM": "1",
    "DESIGN_SWEEP_SAG": "1",
    # (stated-coarse, 2026-11-26: the stated rules on clean-cornered coarse meshes, Freeform Face)
    "DESIGN_STATED_COARSE": "1",
    "DESIGN_PIPE_HOLD": "1",
    "DESIGN_STATED_REGROW": "1",
    # (two rings, 2026-11-26: a band on two rings of corners joins the determined coaxial surface; a determined round let off its coarse chords, Freeform Face)
    "DESIGN_TWO_RING_RULE": "1",
    "DESIGN_SIMPLE_SAG": "1",
    # (3.0.0 judge and build, 2026-11-27: the judge and the build check measure on the faces' own surfaces; a face over
    # FACE_OFF_LIMIT off the mesh marks the result poor, Profile Surfaces and Freeform Face)
    "DESIGN_JUDGE_SURFACE": "1",
    "DESIGN_BUILD_SURFACE": "1",
    "DESIGN_VERDICT_FACE": "1",
    # (2026-12-03: the front end's plane merge and corner tolerance read the mesh's measured
    # precision; the hand-over's flat test it made redundant is deleted)
    "DESIGN_FRONT_PRECISION": "1",
    # (development version, 2026-12-04: the load weld at the file's own precision, no speck cut (the crossings left for the
    # build: as close as cutting against the raw file everywhere, with no picked number), the repair's own patch)
    "DESIGN_REPAIR_SCALED": "1",
    "DESIGN_SPECK_NONE": "1",
    "DESIGN_OWN_PATCH": "1",
    # (development version, 2026-12-04: slivers split only where triangles cross; the whole-mesh pass split an OpenSCAD library
    # thread's genuine T-junctions and lost its thread; evidence on seven parts)
    "DESIGN_SLIVER_ZONES_ONLY": "1",
    # (development version, 2026-12-04: the thread scan's shortest lead read from the mesh, not 0.15 mm)
    "DESIGN_LEAD_FROM_MESH": "1",
    # (development version, 2026-12-06: a horn torus, R = r within what the file states, is kept with R = r at every place that
    # refuses spindles)
    "DESIGN_HORN_TORUS": "1",
    # (development version, 2026-12-06: snap sets a cylinder's radius from its exact rims at the file's own rounding, in place of
    # the fixed 2e-3 share)
    "DESIGN_EXACT_RIMS": "1",
    # (development version, 2026-12-08: exact rims' round pick counted in the cluster's own significant figures, not a ladder in mm; the rule)
    "DESIGN_RIM_SIGFIG": "1",
    # (development version, 2026-12-09: an exact rim may take a value in the other measuring system when the file's other values
    # witness it, the bridged-units rule of 12-06)
    "DESIGN_RIM_BRIDGED": "1",
    # (development version, 2026-12-10: snap takes a rim cluster's rounded radius also where it fits a member's corners better
    # than the member's own surface)
    "DESIGN_SNAP_NO_WORSE": "1",
    # (development version, 2026-12-12: two borders meeting at their other shared corner are not read as crossing there; a border
    # between two simple surfaces that the exact route gave up is drawn through its own points when the fallback stands off
    # both; the result names the saved file's edges looser than the tolerance (a report))
    "DESIGN_FAR_CORNER": "1",
    "DESIGN_EDGE_ON_BOTH": "1",
    "DESIGN_EDGE_REPORT": "1",
    # (DESIGN_FF_RIM, ff-rim's rim half, is NOT standing: on this base it raised test part 1's dense solid-to-mesh max
    # 0.0360 -> 0.0553 through two B-spline faces)
    # (fixed lengths, stage 1, 2026-12-12; these three stand on. DESIGN_WALLS_FLOOR and
    # DESIGN_BODIES_THIN stay off. A decimal grid counts as the file's rounding only when corners
    # on curved or slanted surfaces sit on it; regularise's noise floor and the touching distance read from the file's floor)
    "DESIGN_GRID_CURVED": "1",
    "DESIGN_NOISE_FILE": "1",
    "DESIGN_TOUCH_FILE": "1",
    # (the load weld by distance, stage 1; the differences it made were each traced to their root cause)
    "DESIGN_WELD_DISTANCE": "1",
    # (stage 1, 2026-12-13; stands on. A float32 copy of a text print rounded to digits is read as
    # that print (mmm/precision.py _print_writer). DESIGN_ORDER_FREE stays off: it is judged with the seed-pass fixes)
    "DESIGN_WRITER_PRINT": "1",
    # (route-case, 2026-12-15: the front's, the pipeline judge's and screws' mesh kind apply the never-a-scan rule (one rule with the
    # reader and the Segmenter))
    "DESIGN_SCAN_FLATS": "1",
    # (route-case, 2026-12-16: features.grid_noise and the mesh's noise read the decimal grid from mmm.precision._grid, the one
    # reading of it, so no grid is read that the file's numbers don't show; 44 of 44 STEPs identical on and off)
    "DESIGN_GRID_ONE": "1",
    # (development version, 2026-12-17) the fit check judges each region on its own points
    # and a face past far by its measured area; a non-simple face with a point past near gets one second look
    # after the rounds, kept only when rule A finds it closer. "0" is the way back for each
    "DESIGN_FAR_OWN": "1",
    "DESIGN_NEAR_LOOK": "1",
    # (development version, 2026-12-17) closed bodies touching along a wall
    # written once each way are mended and built apart. "0" is the way back
    "DESIGN_TOUCH_BODIES": "1",
    # (development version, 2026-12-17) speed only, the same results: the
    # fit check keeps each face's surface areas across rounds, the second look measures face by face, and the check's
    # nearest-point passes answer points asked before of the same surface from a memo (at most fidelity.NEAR_MEMO_POINTS).
    # "0" is the way back for each
    "EFF_SAREA_KEEP": "1",
    "EFF_LOOK_SEEDED": "1",
    "EFF_NEAR_MEMO": "1",
    # (2026-12-30) speed only: the last check asks for its points 64 at a time, and keeps the setup of a shape's large faces
    # from one time to the next (mmm/fidelity.py _SEEDED). "0" is the way back
    "EFF_SEEDED_KEPT": "1",
    # (development version, 2026-12-17) a locked surface that
    # failed tier 1 is refitted on its interior corners alone and kept if they hold it at the file's limit. "0" is the
    # way back
    "DESIGN_SEED_INTERIOR_REFIT": "1",
    # (development version, 2026-12-17) an edge between two
    # right simple surfaces is their true meeting curve, with the corner rule for pairs nearly on one axis; a crossing
    # stands only where its border's own mesh corners hold it (cad.CROSS_HELD), and a touch point only beside a mesh
    # corner. EDGE_GAP and the extrusion reach stay off. "0" is the way back
    "DESIGN_EDGE_CROSS": "1",
    # (2026-12-18; the constants programme) the judge's fixed 0.02 mm floor
    # is removed: the judge's tol is the part's own size tolerance (merged.JUDGE_FLOOR). "0" puts the floor back
    "DESIGN_NO_JUDGE_FLOOR": "1",
    # (2026-12-18) the final check holds each face's triangles to the face
    # before measuring (fidelity._true_to_face): meshed finer, or trimmed, where the mesher's triangles stray off their face.
    # "0" turns it off
    "DESIGN_TESS_TRUE": "1",
    # (development version, 2026-12-18) the saved file states its true
    # precision, max(the writer's average, the largest gap between a pcurve and its edge), so a reader redraws no edge
    # the file wrote within it; the file read back once is compared face by face with the shape saved (a report only).
    # "0" is the way back
    "DESIGN_TRUE_UNCERTAINTY": "1",
    # (2026-12-18) the face rule: each face judged against the
    # part's own tolerance at the mesh corners nearest it (D4), a simple face's far point let off as a chord only over a
    # mesh triangle on its surface or bridging it to a neighbour (D4a). Both "0" is the way back
    "DESIGN_FACE_D4": "1",
    "DESIGN_FACE_D4A": "1",
    # (2026-12-18) the check says "under" when its largest distance
    # is only a bound (the quick guess below half the allowance), and places the worst point on the side measured exactly.
    # "0" turns it off
    "DESIGN_MAX_BOUND": "1",
    # (2026-12-18) a face whose outer
    # loop runs against its flag (inside out) counts as a face of negative area in that refusal and the end check
    # (cad._signed_area, cad._no_area). "0" is the way back
    "DESIGN_LOOP_SIGN": "1",
    # (2026-12-19) once the faces that stand are decided, their curves on faces are drawn again to each body's own file limit where
    # the 3D curve lies within it, on a copy, kept only where the gap comes down and the face stays valid
    # (cad.redraw_after). "0" is the way back
    "DESIGN_PCURVE_AFTER": "1",
    # (2026-12-20) a plane whose direction
    # regular._directions snaps keeps its level on its own corners (area-weighted), and keeps its direction instead where
    # the snap would put a corner farther off than before by more than the file's limit. "0" is the way back
    "DESIGN_PLANE_LEVEL": "1",
    # (2026-12-23) the
    # crossing test's parallel guard reads a share of its three vectors' lengths, not 1e-14 in units cubed, so a copy
    # scaled down finds the crossing its full-size file finds (repair._segment_hits_triangle). "0" is the way back
    "DESIGN_SCALE_CROSS": "1",
    # (2026-12-23)
    # an edge's curve on a swept face, walked point by point, is put back on the surface by a global projection wherever the
    # walk stuck on a crease of the profile and left the edge (mmm/sweep.py _walk_uv). "0" is the way back
    "DESIGN_SWEPT_PCURVE_RESEAT": "1",
    # (2026-12-23) the freeform and pipe fits' limit, and their own lengths (level 2), follow the
    # fitted region's own facet edge, at a share of 0.025 of it (DESIGN_FIT_EDGE_SHARE's default), the file's limit E the
    # floor (fitedge.py). Off again since 2026-12-24 (off until the capped level, "3", is measured)
    # : at level 2 a part with coarse facets lost five designed planes to freeform. "2" and "3" can be set
    "DESIGN_FIT_EDGE": "0",
    # (2026-12-24) a simple
    # surface the fit check sends back keeps the connected triangles its corners hold at the file's limit; only the rest is fitted
    # again, and a refit leaving fewer corners is put back (mmm/cad.py _split_by_corners). It runs on a
    # remesh too: it was built not to, but nothing read where a file came from, so that never held on any file, and the test is
    # gone. What it does to a real remesh has not been measured. "0" is the way back
    "DESIGN_ASM_SPLIT": "1",
    # (2026-12-24)
    #  a border fitted as a circle that misses its corner and crosses the border beside it in the saved
    # file is drawn through its own points, so the face is not broken once saved (mmm/cad.py _fitted_crossing). "0" is the way back
    "DESIGN_WALL_CROSS": "1",
    # (2026-12-25)
    #  a face the designer turned
    # about an axis is saved as one turned face held to the file's own limit, read along the mesh's own section (sweep.py, turned_profile.py,
    # mmm/cad.py; the table: nine switches, each with a part that loses without it). They act only on a face read as turned. "0" on LIMIT is the way back
    "DESIGN_TURNED_LIMIT": "1",
    "DESIGN_TURNED_PROFILE": "1",
    "DESIGN_TURNED_EXACT": "1",
    "DESIGN_TURNED_FOOT": "1",
    "DESIGN_TURNED_PIECES": "1",
    "DESIGN_TURNED_PIECES_FREE": "1",
    "DESIGN_TURNED_GUARD": "1",
    "DESIGN_TURNED_FREEFORM": "1",
    "DESIGN_TURNED_LOOK": "1",
    # (speed only) the second look measures a trial only as far as its rule compares it: the same decision, sooner
    "EFF_LOOK_STOP": "1",
    # (2026-12-25)
    #  on a body whose every corner lies on one decimal grid, tier 1 holds surfaces to
    # the file's own rounding, not to how exactly its axis-aligned flats happen to be written (mmm/cad.py _stated_accuracy). "0" is the way back
    "DESIGN_STATED_FLOOR": "1",
    # (2026-12-25) a file rounded before its part was moved is read at that rounding (mmm/precision.py _moved_grid). "0" is the way back
    "DESIGN_GRID_SHIFT": "1",
    # (2026-12-25)
    #  a file is read at the step its corner values were rounded to, whatever the
    # step is (mmm/gridstep.py, asked by mmm/precision.py). "0" is the way back
    "DESIGN_GRID_STEP": "1",
    # (2026-12-26) each body gets the tools its case calls for (route.py, carts.py), and a second pass on the general cart is made only where that
    # cart would use other tools. "off" is the way back: the general cart alone
    "MM_S2C_ROUTE": "on",
    # (2026-12-26, the standing rule: every file the base's own) the case's flat share tells a wall of two
    # triangles from a strip of a curve (identify/cues.py flats). It is read for the route alone. "0" is the way back
    "DESIGN_FLAT_FACETS": "1",
    # (2026-12-26, the standing rule: the line runs only where the base ended in an error) a file over 20,000 or
    # under 0.001 units across gets no size claimed, not an error that throws away its features (sizing.py guess_size). "0" is the way back
    "DESIGN_NO_SIZE": "1",
    # (2026-12-26, the standing rule, one listed file changes, no corner leaves and two come) the corners of a 3MF are joined as an STL's are, by distance at the precision of the numbers written (read3mf.py _same_corners), not on
    # cells of 0.0001 mm. "0" is the way back
    "DESIGN_WELD_3MF": "1",
    # (2026-12-26) the offset of a 3MF
    # placement is read in the unit of the model file that states it, as its corners are (read3mf.py _matrix). "0" is the way back
    "DESIGN_PLACE_UNIT": "1",
    # (2026-12-26) near crossing triangles the splitting of slivers ends by itself, not at a cap of 20 rounds, and the triangles keep the file's order
    # (repair.py remove_slivers). A few files change; the corners that move are mostly the order's doing. "0" is the way back
    "DESIGN_SLIVER_ENDS": "1",
    # (2026-12-26) the search for crossing triangles splits its full cells and finds every pair,
    # in any order of the triangles, instead of trying each against the next 199 (repair.py crossing_triangles). "0" is the way back
    "DESIGN_CROSS_CELLS": "1",
    # (2026-12-26) where bodies meet at an edge, a triangle thinner than twice the file's floor has no side of its own (bodies.py). "0" is the way back
    "DESIGN_SIDE_FLOOR": "1",
    # (2026-12-26) closed bodies that touch along a
    # wall stay separate parts also where each cuts the wall into triangles its own way (bodies.py closed_apart, asked by merged.py). "0" is the way back
    "DESIGN_WALL_BODIES": "1",
    # (2026-12-26) where a file came from is read at the step its corners were rounded to, where
    # that is the coarser (identify/origin.py, identify/verdict.py). No cart and no conversion reads the origin. "0" is the way back
    "DESIGN_ORIGIN_STEP": "1",
    # (2026-12-26) a 3MF body's reading is never
    # finer than what its file states, so its turned faces are held to the file's precision, not to a double's (mmm/precision.py body_writer). "0" is the way back
    "DESIGN_BODY_READING": "1",
    # (2026-12-26, the standing rule: no exit and no saved file of 373 changes) the report's loose-edge sentence
    # counts the step the file's corners were rounded to (mmm/pipeline.py _loose_limit). "0" is the way back
    "DESIGN_LOOSE_STEP": "1",
    # (2026-12-26) a part of a
    # 3MF project converted alone starts from the same corners as on its whole plate (read3mf.py). "0" is the way back
    "DESIGN_PART_EXACT": "1",
    # (2026-12-26) long matrix
    # products are summed in fixed pieces, so one mesh gives one file whatever the library's threads and block length (longsum.py). "0" is the way back
    "DESIGN_SUM_PIECES": "1",
    # (2026-12-26)
    # a split 3MF project's parts are converted smallest first, so a small part that shows the file's units is known before the big one is built (merged._work_order). "0" is the way back
    "DESIGN_PARTS_SMALL_FIRST": "1",
    # (2026-12-26)
    # every part of a split project has its features read first, then each is built once, knowing the units of the whole file (merged._read_first). "0" is the way back
    "DESIGN_PARTS_FRONTS_FIRST": "1",
    # (2026-12-26)
    # a run whose work won't be used is left at the finding and started again with it, keeping its mesh and features (restart.py). "0" is the way back
    "DESIGN_OFFRAMP": "1",
    # (2026-12-26)
    # the sketch's memory no longer keeps an answer that hangs on the surfaces found so far, which lost surfaces (mmm/cad.py _sketch_first). "0" is the way back
    "DESIGN_SKETCH_KEPT_OWN": "1",
    # (2026-12-26)
    # the build judge's memory of which rounds have three rings knows a round by its triangles, not by an address used again (mmm/cad.py _simple_sag_let_off). "0" is the way back
    "DESIGN_RING_HELD": "1",
    # (2026-12-27)
    # the second mesh repair joins an STL's corners by the loader's rule, at the file's precision, not by a share of the part's size (mmm/meshio.py). Use it with the next one. "0" is the way back
    "DESIGN_SECOND_WELD": "1",
    # (2026-12-27)
    # of what MeshFix rebuilds, only the patches that hold a crossing, or walls lying on each other, are kept (mmm/meshcheck.py). "0" is the way back
    "DESIGN_FIX_WHERE_CROSSED": "1",
    # (2026-12-27)
    # how much material such a patch moves is drawn until the answer is clear of its limit, each patch by itself (mmm/meshcheck.py _material_changed). "0" is the way back
    "DESIGN_PATCH_SURE": "1",
    # (2026-12-27)
    # a stray flap is dropped only where that mends the mesh (repair.py _worth_dropping). "0" is the way back
    "DESIGN_FLAP_CHECK": "1",
    # (2026-12-27)
    # asks whether a freeform piece of ours lies on the surface beside it once our surfaces are marked, not after a whole segmentation (merged.py _seeded_segmenter). "0" is the way back
    "DESIGN_LOOSE_FIRST": "1",
    # (2026-12-27)
    # a part of a split 3MF project takes the step its own written object states (merged.py _step_by_object). "0" is the way back
    "DESIGN_PART_STEP": "1",
    # (2026-12-27)
    # the case reads how coarse a curve is drawn in both its directions (casesag.py), for the user's sentence and the record. "0" is the way back
    "DESIGN_CASE_SAG": "1",
    # (2026-12-27)
    # on a file whose own surface doesn't close, the choice between the two mesh repairs goes by the surface each kept, not by the volume (merged.py _mended). "0" is the way back
    "DESIGN_OPEN_CHOICE": "1",
    # (2026-12-27)
    # an OBJ, PLY or OFF file is converted from its corners as written, not from a 32-bit STL of them (merged.py _convert_other). "0" is the way back
    "DESIGN_OTHER_EXACT": "1",
    # (2026-12-27)
    # a file with few numbers, and FreeCAD's text, are read at the step they were written with (mmm/precision.py). "0" is the way back
    "DESIGN_FEW_DIGITS": "1",
    # (2026-12-27)
    # a joined corner keeps the value the file wrote most often, not the one written last (features.py _kept_values). "0" is the way back
    "DESIGN_KEPT_VALUES": "1",
    # (2026-12-27)
    # a flat part turned and then rounded tells its step by its own walls (mmm/flatstep.py). "0" is the way back
    "DESIGN_FLAT_STEP": "1",
    # (2026-12-27)
    # a file in metres near zero, finer than the CAD kernel holds its points, isn't called remeshed for the kernel's own error (identify/origin.py). "0" is the way back
    "DESIGN_ORIGIN_KERNEL": "1",
    # (2026-12-27)
    # OpenCascade's running number goes out of a long product name too (mmm/stepio.py). "0" is the way back
    "DESIGN_NAME_UNCOUNTED": "1",
    # (2026-12-27)
    # the sentence on coarse curves says they were made round and asks about flat sides (kinds.py). "0" is the way back
    "DESIGN_COARSE_ASKS": "1",
    # (2026-12-27)
    # an open surface lying loose beside a closed body is saved open, under its own name, and named to the user (repair.py _loose_pieces, merged.py). "0" is the way back
    "DESIGN_LOOSE_SAVED": "1",
    # (2026-12-27)
    # a loose patch that the hole filling closed into a body thinner than one step of the file is dropped, and the user is told (repair.py _flat_scraps). "0" is the way back
    "DESIGN_FILL_SCRAPS": "1",
    # (2026-12-27)
    # a lost flat face that had holes is closed by one face with its holes, not by a lid on each rim (repair.py _rims_together). "0" is the way back
    "DESIGN_RIMS_TOGETHER": "1",
    # (2026-12-27)
    # when a solid is refused and the check names a spot, the one badly stored line there is drawn again before any general repair (mmm/redraw.py). "0" is the way back
    "DESIGN_REDRAW_NAMED": "1",
    # (2026-12-27)
    # the headers of Autodesk's older kernel and of three mesh editors are read (identify/exporter.py). "0" is the way back
    "DESIGN_HEADER_NAMES": "1",
    # (2026-12-28)
    # a saved solid may stand off its mesh's volume by what the mesh's flat triangles cut off its curves, a quarter more, where that is over 5% (mmm/stepio.py volume_near, casesag.cut_off). "0" is the way back
    "DESIGN_VOLUME_ROOM": "1",
    # (2026-12-28)
    # a second version of a part replaces a first one made of CAD faces only if it follows the mesh at least as well (mmm/second.py); never without DESIGN_VOLUME_ROOM. "0" is the way back
    "DESIGN_COMPARE_SECOND": "1",
    # (2026-12-28)
    # one to three numbers that end in a 0 by chance no longer outvote all the others when the file's rounding is read (mmm/precision.py _split_vote). "0" is the way back
    "DESIGN_LONE_DECADE": "1",
    # (2026-12-28)
    # the user is told of coarse rounds only where a full round has 9 to 16 flat sides, and how many (kinds.py _said_coarse); words alone. "0" is the way back
    "DESIGN_COARSE_SIDES": "1",
    # (2026-12-28)
    # the user is told that a file's numbers were rounded only where the print is coarser than 32-bit numbers (kinds.py _said_print); words alone. "0" is the way back
    "DESIGN_PRINT_COARSER": "1",
    # (2026-12-28)
    # a part of flats that pass through their corners keeps its number format's limit, and whole numbers don't make a text a 32-bit file (mmm/exactflats.py, gridstep.py, precision.py). "0" is the way back
    "DESIGN_EXACT_FLATS": "1",
    # (2026-12-28)
    # a file's step counts only where its values hold it to the number format's noise (mmm/gridstep.py). "0" is the way back
    "DESIGN_STEP_STANDS": "1",
    # (2026-12-28)
    # on a file shown to be rounded a plane is solved on the corners it holds (mmm/cad.py). "0" is the way back
    "DESIGN_PLANES_SOLVED": "1",
    # (2026-12-28)
    # a program is named only on signs that others don't leave too; words alone (identify/exporter.py, verdict.py, kinds.py). "0" is the way back
    "DESIGN_NAMES_SURER": "1",
    # (2026-12-28)
    # a loose surface that the last pass refutes and that lies over exact flats goes back to those flats, not under a freeform patch (mmm/stated.py _as_flats). "0" is the way back
    "DESIGN_REFUTED_TO_FLATS": "1",
    # (2026-12-28)
    # the freeform step cuts its clusters again once the designed flats are out of them (mmm/cad.py _make_freeform). "0" is the way back
    "DESIGN_FLATS_AGAIN": "1",
    # (2026-12-28)
    # an outline starts at no corner that rounding made and inside no round, so an extrusion reads the same however the part lies (prism.py). "0" is the way back
    "DESIGN_PRISM_START": "1",
    # (2026-12-28)
    # a flat on a shaft or in a D-shaped hole is held against the round's own chords, never against itself (prism.py). "0" is the way back
    "DESIGN_PRISM_FLATS": "1",
    # (2026-12-28)
    # speed only: an edge that stands off its swept surface is searched for on it once a point, not again at every refinement (mmm/sweep.py). "0" is the way back
    "EFF_WALK_ONCE": "1",
    # (2026-12-28)
    # the parts of a split 3MF project keep the places they have on the plate: one shift an object, not one a part (mmm/threemf.py _object_shift). "0" is the way back
    "DESIGN_ONE_SHIFT": "1",
    # (2026-12-28)
    # what a slicer's project marks as no material, modifiers and negative volumes, isn't made solid, and the user is told what was left out (mmm/threemf.py, read3mf.py). "0" is the way back
    "DESIGN_SLICER_PARTS": "1",
    # (2026-12-28)
    # a 3MF part placed by a mirroring keeps its outside outside (mmm/threemf.py faced). "0" is the way back
    "DESIGN_TURN_MIRRORED": "1",
    # (2026-12-28)
    # the parts of a split 3MF project are saved in mm, whatever the Units setting (merged._convert_parts). "0" is the way back
    "DESIGN_PARTS_MM": "1",
    # (2026-12-28)
    # two parts whose names differ only in capitals get files of their own (mmm/pipeline.py _part_output_path). "0" is the way back
    "DESIGN_PART_NAMES": "1",
    # (2026-12-28)
    # a build item's object is looked up in the model file it names (mmm/threemf.py). "0" is the way back
    "DESIGN_ITEM_PATH": "1",
    # (2026-12-28)
    # a 3MF converted without our front end is read as its whole plate too (merged.convert_file). "0" is the way back
    "DESIGN_PLATE_FALLBACK": "1",
    # (2026-12-28)
    # holes of the mesh that meet at a corner are closed one by one, each with its own patch (repair.py _ways_on). "0" is the way back
    "DESIGN_HOLES_APART": "1",
    # (2026-12-28)
    # a radius that is round in the file's own numbers and in the other measuring system takes the value nearer the one measured, where the file shows the other system elsewhere (features.py _bridge_rows). "0" is the way back
    "DESIGN_INCH_NEAR": "1",
    # (2026-12-28)
    # the build's judge lets an extruded or turned surface off a mesh's chord by the bend round the triangle's corners and by the surface's turn at them, so that right faces aren't asked again (mmm/cad.py _swept_sag_let_off). "0" is the way back
    "DESIGN_SWEEP_TANGENT": "1",
    # (2026-12-28)
    # speed only: the seeds inside our freeform patches are tried in the worker processes, a patch each (mmm/stated.py _patches_shared). "0" is the way back
    "EFF_PATCH_POOL": "1",
    # (2026-12-28)
    # speed only: the curves of swept faces' edges are drawn in the worker processes before a round's faces are built (mmm/cad.py _pcurves_in_workers). "0" is the way back
    "EFF_PCURVE_POOL": "1",
    # (2026-12-28)
    # a turned face that comes out with a folded profile isn't read as turned: its shell is segmented again without that one reading (merged.py _seeded_stage, mmm/cad.py folded_turned). "0" is the way back
    "DESIGN_TURNED_NO_FOLD": "1",
    # (2026-12-28)
    # speed only: each round of the merging of flat facets asks only what the last one changed (features.py _merge_on_plane_kept). "0" is the way back
    "EFF_FACET_KEEP": "1",
    # (2026-12-28)
    # speed only: a facet list's corners are kept while the fillets are looked for (fillets.py _Corners). "0" is the way back
    "EFF_FILLET_KEEP": "1",
    # (2026-12-28)
    # speed only: the trials by which a cylinder found in blends grows are begun in the worker processes (blends.py _Trials). "0" is the way back
    "EFF_GROW_POOL": "1",
    # (2026-12-28)
    # speed only: the chains of fillet pieces that join nothing are found out in the worker processes (pipes.py _nothing_joins). "0" is the way back
    "EFF_JOIN_POOL": "1",
    # (2026-12-28)
    # a cylinder isn't brought to a round or shared radius that its own corners refute (merged.py _refuted). "0" is the way back
    "DESIGN_RADIUS_REFUTED": "1",
    # (2026-12-28)
    # a patch that is a whole smooth area of the mesh and whose own corners state its surface isn't refused for its small turn, nor taken for a scrap of a freeform area (features.py _proves_itself). "0" is the way back
    "DESIGN_PROVED_PATCH": "1",
    # (2026-12-28)
    # the second look cuts a freeform face only where the pieces come nearer to the surface that the mesh's corners predict (mmm/lookpredict.py, mmm/cad.py _second_look). "0" is the way back
    "DESIGN_LOOK_PREDICTED": "1",
    # (2026-12-28)
    # a flat that the mesh states joins a patch beside it only if the corners inside it lie on that patch within what the file states (features.py _absorb_straddlers). "0" is the way back
    "DESIGN_STRADDLE_FILE": "1",
    # (2026-12-29) with the preset Smooth a result that passes, even only just, is kept and the user is told
    # how close it is; no other method is tried after it (mmm/pipeline.py). "0" is the way back
    "DESIGN_SMOOTH_STOPS": "1",
    # (2026-12-29, for release 5.0.0) the last check measures a mesh corner by its own foot on a face too, so
    # that the reason for a poor result names the right face and distance (mmm/fidelity.py _face_off_d4); no solid changes. "0" is the way back
    "DESIGN_CORNER_FOOT": "1",
    # (2026-12-29, for release 5.0.0) on Smooth's way the exact flats and the whole cylinders, cones, balls and rings of a mesh are found first
    # and built as such (mmm/quicksweep.py). "0" is the way back
    "DESIGN_SMOOTH_SWEEP": "1",
    # and nets of smooth patches that end at them cover the rest (mmm/smoothborder.py). "0": freeform cells between them instead
    "DESIGN_SMOOTH_BORDER": "1",
    # (2026-12-30, for release 5.0.0) with the preset Smooth a net with few irregular points is tried first, so that a sculpture comes out in a few large
    # faces (mmm/calmnet.py); where none can be laid, the remesher's as before. "0" is the way back
    "DESIGN_CALM_NET": "1",
    # (2026-12-30, for release 5.0.0) and the mesh's corners that a net of Smooth's leaves far by its own reading are measured on the finished
    # shape by the last check (mmm/fidelity.py _net_corners): a detail too small for the net was flattened and the file called good. "0" is the way back
    "DESIGN_NET_CORNERS": "1",
    # (2026-12-30, for release 5.0.0) a screw thread is read as a few numbers, taken out of the mesh, and put back into the
    # finished solid from them (placed.py); with it comes the thread's name in the log and in the file (threadnames.py). A thread that can't be placed, and a file of more than one
    # body, are converted the usual way, to the same file. "0" is the way back
    "DESIGN_THREAD_PLACED": "1",
    # (2026-12-30, for release 5.0.0) speed only: a turned face asks a few corners before a whole piece, and how many runs an outline
    # has before splitting it (mmm/cad.py _some_far, mmm/turned_profile.py). "0" is the way back
    "EFF_TURNED_ASK": "1",
    # (2026-12-30, for release 5.0.0) a closed outline drawn as a chain of quadratic curves, a star socket's or a round letter's, is read from the few corners
    # a mesh gives it: its wall is the drawn curve pulled straight, and its borders lie where it meets its neighbours (mmm/drawnoutline.py). "0" is the way back
    "DESIGN_DRAWN_OUTLINE": "1",
    # (2026-12-30) the last check reads the sag it allows a freeform face from the mesh triangle that faces as the surface does,
    # not from the first one in the file, which beside a flat could be the flat and called a right wall poor (mmm/fidelity.py). "0" is the way back
    "DESIGN_SAG_FACING": "1",
    # (2026-12-30, for release 5.0.0; review w16 package 3) speed only, the same files; "0" is the way back for each:
    # the thread search counts filled cells in a table instead of sorting them (screws._occupied);
    "EFF_CELLS_MARKED": "1",
    # the few big distance questions that sharpen a thread are shared out among threads (screws.surface_of, mmm/fidelity.py Surface.nearest);
    "EFF_SHARPEN_SHARED": "1",
    # a split project's parts are converted side by side, as many as processors and memory allow, and with a thought for other engines at work (merged._parts_at_once)
    "EFF_PARTS_AT_ONCE": "1",
    # (2026-12-30, for release 5.0.0; review w16 package 1) speed only, the same files: what the rebuilds of the segmentation ask of the
    # same triangles again is asked once (mmm/cad.py _Once, _each). "0" is the way back
    "EFF_ASK_ONCE": "1",
    # (2026-12-30, for release 5.0.0) a solid isn't saved inside out and called sound: closed pieces that enclose nothing are left out,
    # a repair that turns a solid the right way counts, and a file still inside out is not sound (mmm/stepio.py without_flakes, verify_step, final_word). "0" is the way back
    "DESIGN_INSIDE_OUT": "1",
    # (2026-12-30, for release 5.0.0) speed only, the same numbers to the last bit; "0" is the way back for each: the last check's loops
    # in plain numbers (mmm/fidelity.py, stepio.py's preview);
    "EFF_CHECK_LOOPS": "1",
    # the saved file is read once for its two checks, and which way round a shape is isn't measured twice in a row (mmm/stepio.py read_again, mmm/pipeline.py orient_like_mesh)
    "EFF_SAVED_ONCE": "1",
    #  the last check's faces are meshed and measured in the workers, with the same numbers on any number of processes (mmm/fidelity.py _faces_in_workers);
    "EFF_CHECK_POOL": "1",
    # a corner's distance to the shape is asked of the faces near enough to matter (mmm/fidelity.py _NearFaces)
    "EFF_CHECK_NEAR": "1",
    # (2026-12-30, for release 5.0.0) a coarse round's end is the circle its two surfaces meet in: each chord may bow as deep as that
    # circle asks of it, not only 8 build tolerances; eight sides or fewer are left as they were (mmm/cad.py _circle_edge). "0" is the way back
    "DESIGN_ROUND_ENDS": "1",
    # (2026-12-30, for release 5.0.0) the building rounds:
    # a round takes over the faces the round before didn't change, with their verdicts, and builds the others alone (mmm/roundfaces.py). It changes files. "0" is the way back
    "DESIGN_ROUND_FACES": "1",
    # speed only: a round's borders, face checks, triangles and swept curves are worked out in the worker processes (mmm/roundcores.py). "0" is the way back
    "EFF_ROUND_CORES": "1",
    # with it, the faces are read back in files of 32, side by side, not in one file of them all. It can change a file. "0" is the way back
    "DESIGN_READ_SPLIT": "1",
    # (2026-12-30, for release 5.0.0) the second look at faces that stand off the mesh; "0" is the way back for each:
    # a freeform face's worst spot is climbed to from its highest drawn points, so that its repair doesn't hang on a draw (mmm/worstspot.py);
    "DESIGN_NEAR_CLIMB": "1",
    # one face that a repair spoils costs only the repairs beside it, not all of them (mmm/cad.py _second_look)
    "DESIGN_LOOK_BESIDE": "1",
    # (2026-12-30, for release 5.0.0; review w17, the single-core steps shared out) speed only, the same features; "0" is the way back for each. The front:
    # a surface pass goes to the workers in small turns, and this process works too (seedturns.py)
    "EFF_SEED_TURNS": "1",
    # the thread search's coming axes are tested ahead of their turn (axesahead.py)
    "EFF_AXES_AHEAD": "1",
    "EFF_POOL_SMALL": "1",
    # the search for rounded edges between flat faces judges a long border before it searches the mesh, so it no longer grows by the square (fillets.py)
    "EFF_FILLETS_LARGE": "1",
    # its tries are made ahead in the workers, and the second round asks only what changed (fillettries.py)
    "EFF_FILLETS_SHARED": "1",
    # the fits of one cylinder through a blend's corners work out their slopes in one go (cylinderlook.py)
    "EFF_CYLINDER_STEPS": "1",
    # the chains of fillet pieces a worker joined are kept, not joined again (pipes.py _kept_in_turn)
    "EFF_PIPES_KEPT": "1",
    # a pipe's small system is summed directly (pipes.py _through)
    "EFF_SPINE_SUMS": "1",
    # freeform areas and the narrow strips beside them are fitted ahead of their turn (blends.py _areas_fitted, _strips_shared)
    "EFF_FREEFORM_SHARED": "1",
    # a net's bending matrix is kept by its size (freeform.py)
    "EFF_BENDING_KEPT": "1",
    # the joint outline of two patches of one surface comes from their own (features.py _Outlines)
    "EFF_MERGE_OUTLINE": "1",
    # bodies are told apart in one go (bodies.py _one_piece)
    "EFF_BODIES_AT_ONCE": "1",
    # a rolled ball places its points once a step (blends.py _onto_spine)
    "EFF_ROLLED_ONCE": "1",
    # the next area for a blend is taken from a sorted list (blends.py _regions)
    "EFF_BLENDS_LARGE": "1",
    # (the same) where a blend's corners lie on no cylinder, 48 starts at once say so before the twelve fits are made. The fits still decide what is taken; that the look misses no
    # cylinder they would find is measured, not proven, hence its name: none on 550 areas of three parts, 2 of some 9,500 made ones (cylinderlook.py)
    "DESIGN_CYLINDER_LOOK": "1",
    # (the same) speed only, the same segmentation; "0" is the way back for each. The segmentation:
    # neighbours tried as one surface are asked ahead in the workers (mmm/piecework.py, with the next five);
    "EFF_SHARE_JOINS": "1",
    # whether a surface of ours holds its corners;
    "EFF_SHARE_JUDGE": "1",
    # freeform cells;
    "EFF_SHARE_CELLS": "1",
    # our own surfaces solved on their corners;
    "EFF_SHARE_CLAIM": "1",
    # crossing corners measured;
    "EFF_SHARE_LOOSE": "1",
    # candidates read as turned faces
    "EFF_SHARE_TURNED": "1",
    # a turned face read once is not read again when the body is segmented again (mmm/cad.py _turned_read)
    "EFF_TURNED_KEPT": "1",
    # our surfaces are compared by pairs only where they can agree (mmm/cad.py _maybe_near)
    "EFF_CLAIM_NEAR": "1",
    # a surface fit works out once what it worked out over and over (mmm/fitting.py; rests on scipy as pinned, tests/engine/test_fit_lean.py)
    "EFF_FIT_LEAN": "1",
    # no fit is made twice for one seed (mmm/fitting.py once)
    "EFF_FIT_ONCE": "1",
    # which corners are one point of a profile is found by cells, not from every pair (mmm/stated.py)
    "EFF_PROFILE_CELLS": "1",
    # a part's first segmentation solves its seeds in the workers again (mmm/cad.py _seeds_ahead)
    "EFF_SEEDS_ASKED": "1",
    # with one or two workers this process solves seeds too while it waits (mmm/cad.py lend_a_hand)
    "EFF_SEEDS_HELP": "1",
    # what a seed came to is kept for the next segmentation of the same mesh (mmm/seedkeep.py)
    "EFF_SEEDS_KEPT": "1",
    # the known axes are gathered on, not from the start for each seed (mmm/cad.py _known_axes)
    "EFF_AXES_GROW": "1",
    # a mesh's flat groups are kept (mmm/planar.py)
    "EFF_FLATS_KEPT": "1",
    # a flat group's outline is found without an array of the whole mesh (mmm/cad.py _strip_like)
    "EFF_STRIP_SCRATCH": "1",
    # and it is said, once, when the workers go unused because they round the last digit otherwise (workers.py same_numbers)
    "EFF_SAY_REFUSED": "1",
    # (the same) speed only, the same net: Smooth's calm net reckons a trial turn first and solves only what it takes or can't tell (mmm/calmtrial.py). "0" is the way back
    "EFF_CALM_TRIALS": "1",
    # (the same) not speed: what is shared with the workers carries how the file wrote its numbers, so that they measure a mesh as this process does. Without
    # it a file written as text gave other features with workers than without, and since EFF_SEED_TURNS other ones from run to run (workers.py share, mmm/precision.py read_as)
    "DESIGN_READING_SHARED": "1",
    # (2026-12-31, for release 5.0.0) not speed: a text file's 32-bit numbers are read as those numbers, so that a mesh gives the same file whether it was saved as text or as a
    # binary STL (mmm/meshio.py _numbers_meant). "0" reads the decimals as they stand
    "DESIGN_TEXT_NUMBERS": "1",
    # (2026-12-30, for release 5.0.0) speed only, the same file: a building round doesn't mesh a face again whose stated tolerance alone changed
    # (mmm/cad.py _kept_by_shape). "0" is the way back
    "EFF_TESS_SHAPE": "1",
    # (2026-12-31, for release 5.0.0) speed only, the same file: the second look measures its corners and points in the workers
    # (mmm/cad.py _corners_from, mmm/roundcores.py corners, nearest_max). "0" is the way back
    "EFF_LOOK_CORES": "1",
    # (2026-12-31, for release 5.0.0) speed only, the same file: freeform cells are cut and fitted over arrays, and a face's soundness is
    # carried while its edge curves are drawn again (mmm/smootharrays.py, mmm/freeform.py, mmm/cad.py _redraw_through). "0" is the way back
    "EFF_SMOOTH_ARRAYS": "1",
    # (2026-12-31, for release 5.0.0) a ball or ring on two rows of corners becomes the cylinder or cone through them unless something in the mesh speaks for
    # a round: walls were saved as balls bulging up to 0.4 mm, and called right (mmm/tworows.py, mmm/cad.py _two_rows_asked). "0" is the way back
    "DESIGN_TWO_ROWS": "1",
    # (2027-01-01, for release 5.0.0) a face that viewers draw as a hole, because two of its borders cross beside a corner, gets that corner parted in two at the crossing,
    # as the last step on the saved file (mmm/cornerparted.py). "0" is the way back
    "DESIGN_CORNER_PARTED": "1",
}


STANDING_MARK = "MM_S2C_STANDING_SET"   # (route.STANDING_MARK) the switches _standing set itself, comma-separated


def _standing():
    # (2026-12-14, the names this table set, not the user, are kept in STANDING_MARK,
    # which worker processes inherit with the rest of the environment; so with MM_S2C_ROUTE=on a routed instrument's
    # standing "1" is told from a user's, in every process, whenever the route was switched on)
    if _os.environ.get("MM_S2C_NO_STANDING") == "1":
        return
    mine = {n for n in _os.environ.get(STANDING_MARK, "").split(",") if n}
    for name, value in STANDING.items():
        if name not in _os.environ:
            _os.environ[name] = value
            mine.add(name)
    if mine:
        _os.environ[STANDING_MARK] = ",".join(sorted(mine))


_standing()


def __getattr__(name):
    # stl_to_solid and friends live in convert, which loads OpenCascade: import it only
    # when asked, so `import mms2c` (a worker process, --version) stays light.
    if name in ("stl_to_solid", "write_step", "count", "volume", "main"):
        from . import convert
        return getattr(convert, name)
    raise AttributeError(f"module 'mms2c' has no attribute {name!r}")
