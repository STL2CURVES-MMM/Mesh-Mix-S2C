# Modified 2026-12-28: the instruments rounded_tests, planes_solved and drawn_at_half, built and off.
# Modified 2026-12-27 (with DESIGN_LIST_ORDER=1, off by default): the field list_order, which no
# tool or cart may ask for as things stand (Field.beside).
# Modified 2026-12-26 last: the kinds of file, their answers and their carts are entered from kinds.py.
# Modified 2026-12-26 later still: what each reading of the case can say is listed (R.field), so
# an indication that names no real field or answer is refused.
# Modified 2026-12-26 later: the last line closes the register, which loads this module by
# itself at its first reading (route.Registry).
# Modified 2026-12-26: print_reading, stated_on_coarse and stated_floor say why a second pass on the
# general cart can't feel them (acts; route.other_tools).
# Modified 2026-12-25 later: assembly_split and bridged_units judge by themselves, so they carry no
# indication and are not routed: on by their switch on every case, with the route on as with it off.
# Modified 2026-12-25: the instrument stated_floor (DESIGN_STATED_FLOOR) and the cart "rounded to a decimal grid", both adopted the same day, standing.
# Modified 2026-12-20: the instrument plane_level (DESIGN_PLANE_LEVEL),
# standing, on the general cart.
# Modified 2026-12-19: the instrument pcurve_after (DESIGN_PCURVE_AFTER),
# standing, on the general cart.
# Modified 2026-12-18 later: face_d4 and face_d4a, standing.
# Modified 2026-12-18: the instrument tess_true (DESIGN_TESS_TRUE), standing, on the
# general cart.
# Modified 2026-12-18: the instrument true_uncertainty (DESIGN_TRUE_UNCERTAINTY), adopted on
# the general cart, on by default in the development version.
# Modified 2026-12-24: the instrument wall_cross (DESIGN_WALL_CROSS), standing.
# Modified 2026-12-18: the instrument face_d4a (DESIGN_FACE_D4A), built and off, on the
# general cart: D4's cure for a misplaced face whose mesh corners all lie on its outline.
# Modified 2026-12-18: the instrument face_d4 (DESIGN_FACE_D4), built and off, on the
# Modified 2026-12-18 later: max_bound, standing.
# Modified 2026-12-18: the instrument max_bound (DESIGN_MAX_BOUND), built and off, on the
# Modified 2026-12-18: the instrument loop_sign (DESIGN_LOOP_SIGN), built and off, on the
# general cart.
# Modified 2026-12-18: the instrument loop_sign (DESIGN_LOOP_SIGN),
# standing, on the general cart.
# Modified 2026-12-17 night: the instrument edge_cross (DESIGN_EDGE_CROSS), adopted on the
# general cart, on by default in the development version.
# Modified 2026-12-17: corner_tolerance_at_floor, source_check and simple_pipe are routed (they ask the tray);
# when their answers come is noted at their entries.
# Modified 2026-12-23: the instrument assembly_split (DESIGN_ASM_SPLIT), standing.
# Modified 2026-12-17: claim_interior is marked routed (cad._sketch_first asks the tray); its by-case reason noted.
# Modified 2026-12-17: the instrument claim_interior (DESIGN_CLAIM_INTERIOR, trial, off).
# Modified 2026-12-17: the instrument seed_interior_refit (DESIGN_SEED_INTERIOR_REFIT),
# adopted on the general cart in the development version of 2026-12-17.
# Modified 2026-12-17: the instrument tier1_interior (DESIGN_TIER1_INTERIOR, trial, off).
# Modified 2026-12-15: a test-only cart "test: fails the check" (state built, laid only when
# asked for by name) whose instrument fails the final check, so the redo on the general cart can be shown on real parts.
"""The carts and instruments that exist today, entered in the registry.

Nothing in the engine asks the tray yet, so this table changes no conversion. It is the list the wiring works through,
one instrument at a time: when a tool is moved to ask `route.has(name)`, its entry here is already the agreed name,
indication and standing. An entry is made only for a tool whose switch exists in the engine's source
(a test checks that), and only with an indication that was measured; where the indication is still a
proposal the standing says "trial" or "planned" and the note says what is open.

How it agrees with today's behaviour: a switch that is standing (mms2c/__init__.py STANDING) is "1" in every
conversion's environment, and a switch has the last word, so `has()` answers yes for it on every case, as now. An
instrument starts to depend on the case only when its switch leaves STANDING."""
# Modified 2026-12-15: stated_on_coarse is routed; its indication and its cart's are the
# "chords" reading booked after the features (the line the tool was adopted on), not the reader's "mesh" field.
from .identify import listorder
from .identify.exporter import ASM
from .kinds import CHORDS_PAST, CHORDS_WITHIN, KIND, KINDS, ROUNDED_NOT, ROUNDED_WHOLE      # noqa: F401  (named here since 12-15)
from .route import REGISTRY as R, TEST_FAIL_SWITCH, WHERE_INDICATED, WITH_THE_FILE, Not

# ---- the case's fields: what each reader can say (route.Field). An indication that names anything else is refused as it is
# entered: until 2026-12-26 a misspelt one was never met, on any file, and nothing said so. A reader that gets a new answer
# gets it here too; a strict run stops at an answer that isn't listed (route.Registry._listed)
R.field("precision", ("float32, rounded to nearest", "6 significant digits (a float32 copy of a text print)", "6 significant digits",
                      "fixed 3 decimals (a float32 copy of a text print)", "fixed 6 decimals"), whole=False)
R.field("exporter", ("OpenSCAD", "OpenSCAD 2021.01", "OpenSCAD 2026 snapshot", "OpenSCAD 2021.01 or 2026",
                     "OpenSCAD 2021.01 or 2026 (CGAL backend)", "OpenCascade StlAPI", "FreeCAD Mesh.export", "Gmsh", "Netgen", "Fusion",
                     "Onshape", ASM), whole=False)      # (a header can name a program the reader has no rule for)
R.field("content", ("mostly flat", "mixed", "mostly curved"))
R.field("origin", ("primary", "remeshed"))
R.field("mesh", ("clean", "coarse", "scan"))
R.field("layout", ("regular remesh grid", "quads", "uniform triangles", "exporter layout"), whole=False)
R.field("remesh", ("1 primary-like", "2 on the input's chords (likely)", "3 moved freely (field-aligned quads)",
                   "3 moved freely (likely), or a tool that kept the exporter's layout", "4 not a smooth surface (blocks)"))
R.field("corners", rules_out=("moved",))
R.field("units", ("the file's own", "inch values written in mm", "mm values written in inches", "bridged"), whole=False)
for _k in KINDS:                # (a kind measured in kinds.py lists its own answers)
    if _k.measure is not None:
        R.field(_k.reads, _k.answers)
R.field("fitted", rules_out=("remeshed",))
# (whose order the triangles are listed in outlives an edit of the mesh, so nothing may be chosen on it unless another reading says the file
# is untouched. None of ours does: "primary" and "1 primary-like" say the corners lie where an export's do, and a program that
# only takes corners away leaves the rest there. So `beside` is empty, and every use is refused until a reading is named here)
R.field("list_order", listorder.ANSWERS, beside={})
R.field("generator", ("threads.scad",), whole=False)
# (not listed, so no tool can ask for them yet: "grid" is three readings in one value; "stated_unit" and "written_step" are data)

# ---- instruments: name, stage (the engine map's row), what it does, indication, switch, standing
R.instrument("print_reading", "Precision and number format",
             "reads a float32 copy of a text print as that print, with its per-value floor",
             needs=KIND["digit-rounded file"].needs, switch="DESIGN_WRITER_PRINT", state="adopted", routed=True,
             acts=WITH_THE_FILE)
#            (acts: asked in precision.read_file alone)
R.instrument("stated_on_coarse", "Cylinders, cones, spheres, tori",
             "holds simple surfaces to the stated rules where the chords sag past the fit tolerance too",
             needs=KIND["chords past the fit tolerance"].needs, switch="DESIGN_STATED_COARSE", state="adopted", routed=True,
             acts=WHERE_INDICATED)
#            (acts: within the tolerance stated.applies holds without it; past it, each Segmenter's own chord reading lays it)
#            (its indication is the line it was adopted on, 11-25: the Segmenter's chord sag against
#            the body's fit tolerance, booked after the features (booking.chords). The reader's "mesh" field drew
#            another line, at the plain tolerance, and would have taken the tool off 19 of 118 bodies, 14 of them on
#            6 guard parts.)
R.instrument("bridged_units", "Designed sizes",
             "lets a rim take its value in the other measuring system when the file shows both",
             switch="DESIGN_RIM_BRIDGED", state="adopted")
#            (General cart, every case: the rule weighs each rim against the file's other rims, so it needs no reading of the
#            file. It asked for the "units" reading until 12-25: nothing used the answer, the route read it for every
#            file (17 s on a big one), and that reading was right on 95 of 187 files with known units.)
R.instrument("order_free", "Same result whatever the triangle order",
             "welds, merges and seeds by place, not by the file's triangle order",
             switch="DESIGN_ORDER_FREE", state="trial")          # (every case; 70)
R.instrument("corner_tolerance_at_floor", "How far the corners sit from the design",
             "tests corners against the file's own precision",
             needs={"origin": ("primary",), "content": ("mostly flat",)}, switch="DESIGN_FRONT_TOL", state="trial",
             routed=True)
#            (it won on flats and lost every cylinder on a curved Onshape export; the indication is a
#            proposal to be re-run on the "mostly flat" files only)
#            When the answers come (12-17): these three ask the tray at the start of each body's analysis
#            (features._ask_tools), so they see what the booking read (origin and mesh, read on demand; content per body)
#            but not what is read after the features: the fitted corners' "remeshed ruled out", the chords. An
#            indication on those can't reach them; source_check and simple_pipe both work inside the analysis (front,
#            blends), corner_tolerance_at_floor from its first step.
R.instrument("source_check", "Cylinders, cones, spheres, tori",
             "keeps a corner-fitted cylinder or cone only if its corners hold it at the file's precision",
             needs={"origin": ("primary",), "mesh": ("clean",)}, switch="DESIGN_SOURCE_CHECK", state="trial",
             routed=True)
R.instrument("seed_interior_refit", "Cylinders, cones, spheres, tori",
             "refits a locked surface that failed tier 1 on its interior corners alone, kept if they then hold it",
             switch="DESIGN_SEED_INTERIOR_REFIT", state="adopted")
#            (a seed whose fit its border corners displaced. General cart, every case: the tool
#            decides per feature against the file's own precision (the shared interior test, precision.J_FLOORS times
#            the file's floor), the 14 guards, test part 6, the known-answer shapes and the suite: nothing worse.)
R.instrument("edge_cross", "Edges between simple surfaces",
             "lays the true meeting curve of two simple surfaces, kept only where the border's own mesh corners hold it",
             switch="DESIGN_EDGE_CROSS", state="adopted")
#            (with the corner rule, the per-edge condition and the touch check. General cart, every
#            case: the condition reads only the file's own corners against 4 floors or the flats' scatter (precision.limit_e_or_scatter()), so
#            where a crossing would leave a corner the edge is built as before, and no reading of the file is needed to keep
#            it off where it would be wrong. Measured on the 13 guards (no corner lost, no area passing from simple faces
#            to freeform))
R.instrument("tess_true", "The final check",
             "holds the check's triangles of each face to the face (area and classifier), meshing finer or trimming where they stray",
             switch="DESIGN_TESS_TRUE", state="adopted")
#            (standing; DESIGN_TESS_TRUE=0 turns it off. General cart, every case: it reads only the face's own area, outline and
#            (u, v), so it changes nothing where the mesher's triangles are true to their face, on any kind of file.)
R.instrument("face_d4", "The final check",
             "judges a simple face at the mesh corners nearest it, a freeform face by its mesh triangles' sag, against the part's own tolerance",
             switch="DESIGN_FACE_D4", state="adopted")
#            ("D4", adopted with D4a 2026-12-18 ("1-3: yes"), standing;
#            DESIGN_FACE_D4=0 with DESIGN_FACE_D4A=0 is the way back. General cart, every case: it reads only
#            the part's own tolerance, the mesh's own corners and the sag of the mesh's own triangles, so a coarse or a fine
#            mesh is judged by what its own triangles can hold, with no reading of the file to keep it off where it is wrong.)
R.instrument("face_d4a", "The final check",
             "lets a simple face's far point off as a chord only when a mesh triangle touching its closest mesh point has its "
             "three corners on the face's surface, or bridges the face and a neighbour (a corner on the face, the rest on the shape)",
             switch="DESIGN_FACE_D4A", state="adopted")
#            (standing. General cart, every case: it reads only the part's own
#            tolerance and the mesh's own triangles. Turns D4 on with it.)
R.instrument("max_bound", "The final check",
             "says when the largest distance is only a bound (the quick guess below half the allowance), and places the worst "
             "point on the side measured exactly",
             switch="DESIGN_MAX_BOUND", state="adopted")
#            (standing; DESIGN_MAX_BOUND=0 turns it off. General cart, every case: it changes no distance and no verdict, only
#            the words and the worst point, and the guess's bound holds on any kind of file.)
R.instrument("loop_sign", "Building: the last stages",
             "counts a face whose outer loop runs against its flag (inside out) as a face of negative area, in the NEARAXIS "
             "refusal and the end check",
             switch="DESIGN_LOOP_SIGN", state="adopted")
#            (standing; DESIGN_LOOP_SIGN=0 turns it off. General cart, every case: it reads only the face's own loop and flag, and
#            every sound face keeps the rule on any kind of file.)
R.instrument("wall_cross", "Building: the last stages",
             "draws a border fitted as a circle through its own points where the circle misses its corner and crosses the border beside it in the saved file",
             switch="DESIGN_WALL_CROSS", state="adopted")
#            (12-24: general, it reads only the face as a file gives it back, the edges' own tolerances and the body's own file limit)
R.instrument("pcurve_after", "Building: the last stages",
             "draws the curves on the faces that stand again, before the save, to each body's own file limit where the 3D "
             "curve lies within it, kept only where the gap comes down and the face stays valid",
             switch="DESIGN_PCURVE_AFTER", state="adopted")
#            (standing; DESIGN_PCURVE_AFTER=0 turns it off.
#            General cart, every case: it reads only the body's own file limit and each edge's own two curves, changes no
#            face that stands and no 3D curve, and puts back any curve it can't bring closer, so it holds on any kind of file.)
R.instrument("plane_level", "Building: surfaces settled with each other",
             "a plane whose direction is snapped keeps its level on its own corners (area-weighted), and keeps its direction "
             "instead where the snap would put any of its corners farther off than before by more than the file's limit",
             switch="DESIGN_PLANE_LEVEL", state="adopted")
#            (standing; DESIGN_PLANE_LEVEL=0 turns it off. General cart,
#            every case: it reads only the plane's own corners and the body's own file limit, and refuses any move that takes a
#            corner farther off than the plane it has or the plane its corners fit, so it holds on any kind of file.)
R.instrument("tier1_interior", "Cylinders, cones, spheres, tori",
             "claims for tier 1 a locked surface its interior corners hold to the file's limit, its border triangles free",
             needs={"origin": Not("remeshed")}, switch="DESIGN_TIER1_INTERIOR", state="trial")
#            (a seed whose border corners are shared with neighbours failed tier 1 on them; the guards and the known-answer shapes; no cart lays it)
R.instrument("simple_pipe", "Fillets along curved edges",
             "makes a fillet pipe a torus or cylinder where its own corners hold one",
             needs={"origin": ("primary",), "mesh": ("clean",)}, switch="DESIGN_PIPE_SIMPLE", state="trial",
             routed=True)
R.instrument("claim_interior", "Extrusions and sweeps",
             "leaves the extrusion look's hands off a cylinder whose interior corners hold it to the file's limit",
             needs={"origin": Not("remeshed")}, switch="DESIGN_CLAIM_INTERIOR", state="trial",
             routed=True)
#            (17 parts and 3 guards, 12-17, no verdict changed; on by its switch only until adopted, no
#            cart lays it; cad._sketch_first also keeps it off a mesh read as remeshed when the switch is set)
#            General cart, by case (12-17): the hold rests on what the region's own corners prove at the file's limit,
#            whoever wrote the file. Read by case, its help and harm followed the cluster's content, not the file kind:
#            test part 31 and test part 32 have the same case line, and test part 2 (another exporter) was hurt like test part 32.
#            Entering held cylinders into the second segmentation stays out.
R.instrument("assembly_split", "Building: the last stages",
             "splits a simple surface the fit check sends back by its corners, and refits only what stands off it",
             switch="DESIGN_ASM_SPLIT", state="adopted")
#            (found on test part 1, 12-23; standing. What a region keeps rests on what
#            its own corners prove at the file's limit, as claim_interior's hold does, whoever wrote the file. General cart, every
#            case. It asked that a remesh be ruled out until 12-25, which nothing read with the route off; with the
#            route on it took the adopted tool off every file whose origin is undecided, 9 of the 25 parts in use. No
#            indication and routed would be worse: the route lays a routed tool only by an indication or a cart
#            (a test refuses that).)
R.instrument("stated_floor", "Precision and number format",
             "holds stated surfaces to the grid the file is rounded to, not to float32 rounding",
             needs=KIND["rounded to a decimal grid"].needs, switch="DESIGN_STATED_FLOOR", state="adopted", routed=True,
             acts=WHERE_INDICATED)
#            (standing. cad._stated_accuracy asks the tray AND the reading, so its
#            switch alone never moves another kind of file. Measured on test part 9: tier 1 read 6.1e-5 from exactly
#            written flats on a 0.001 grid. Not test part 22, cut after its rounding; not a box drawn on round numbers)
R.instrument("rounded_tests", "Precision and number format",
             "on a file shown to be rounded: asks what the corners state, and what a surface may take, at two of the file's floors",
             switch="DESIGN_ROUNDED_TESTS", state="trial")
R.instrument("planes_solved", "Precision and number format",
             "on a file shown to be rounded: solves a plane on the corners it holds, as it grows and where pieces are merged",
             switch="DESIGN_PLANES_SOLVED", state="trial")
R.instrument("drawn_at_half", "Precision and number format",
             "on a file shown to be rounded: draws a curve at half a floor, where a closer one follows the rounding and a looser one loses corners",
             switch="DESIGN_DRAW_HALF", state="trial")
#            (12-28, all off. They carry no indication: cad._stated_accuracy asks the body's own
#            reading, precision.shown_rounding, so a file in 32 bits or finer, or one only drawn on round sizes, is never touched)
R.instrument("freeform_rim_hold", "Freeform faces",
             "holds a freeform face to points along its outline's long edges",
             switch="DESIGN_FF_RIM", on_demand=True, state="trial")
#            (decided per face, not per file; called for on a face, with the interior check)

# ---- carts: name, the readings that call it, what it adds
# (test-only, a cart whose instrument fails the final check, so the redo on the general cart can be
# shown on real parts; laid only when asked for by name, MM_S2C_CARTS="test: fails the check")
R.instrument("true_uncertainty", "The final check",
             "states the saved file's true precision (its largest pcurve gap, when over the writer's average) and reports "
             "the faces that read back otherwise", switch="DESIGN_TRUE_UNCERTAINTY", state="adopted")
#            (12-18. General cart, every case: the value is the file's own largest
#            written gap, so no reading of the file is needed. Measured on 21 parts: 727 pairs redrawn and 344 faces
#            changed at the writer's average, 6 and 2 with the true value (one generator part, another reader effect);
#            same faces, vertices and validity; 1.07% of the time.)
R.instrument("test_fail_check", "The final check", "fails the body's final check (a test of the redo on the general cart)",
             switch=TEST_FAIL_SWITCH, state="built")
R.cart("test: fails the check", adds=("test_fail_check",), state="built")
for _k in KINDS:                # (each kind of file with tools of its own: kinds.py)
    if _k.tools:
        R.cart(_k.name, needs=_k.needs, adds=_k.tools, state=_k.state)
# (no kinds of file: an origin together with a clean mesh, on trial, and a way of working)
R.cart("primary CAD export", needs={"origin": ("primary",), "mesh": ("clean",)},
       adds=("source_check", "simple_pipe"), state="trial")
R.cart("order-free", adds=("order_free",), state="trial")

R.close()
