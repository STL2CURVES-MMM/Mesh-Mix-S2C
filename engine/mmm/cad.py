# Modified 2026-11-26 (design intent, Freeform Face agent; with DESIGN_SIMPLE_SAG=1): the build's judge lets a simple surface off a mesh chord past tol_mid where the triangle's corners lie on it, the point stands off no more than the surface's own sag over that flat triangle, on a surface its own corners determine (three rings or more) (_simple_sag_let_off).
# Modified 2026-11-26 (design intent, Freeform Face agent; with DESIGN_BUILD_SURFACE=1): the build's fit check (_inaccurate_regions) draws its face points on the faces' own surfaces, in each triangulation's (u, v) (fidelity.sample_on_faces, Profile Surfaces' DESIGN_JUDGE_SURFACE helper), and doesn't lay those points onto the face again (_face_points_on_true_face), which moved them off their own foot (_tessellated_uv). The floor of points a small face gets from the sampler counts for its far points, not its shares (_point_counts).
# Modified 2026-11-26 (design intent, Freeform Face agent; with DESIGN_PIPE_HOLD=1): a group of same-radius tori and cylinders that one member's own surface already holds (corners within tol, midpoints within tol_mid, no worse) goes to that member, and no pipe is fitted (_find_fillets).
# Modified 2026-11-25 (profile surfaces; with EFF_REACH_JOBS=1, the same output): the seeds-ahead loop's reach counts the jobs sent ahead, not the places.
# Modified 2026-11-25 (profile surfaces; with EFF_FOOT_KEEP=1, the same output): _foot keeps a freeform surface's answers and gives them again for the same point.
# Modified 2026-11-25 (design intent, Freeform Face agent; with DESIGN_CHORD_STRIP=1): a flat strip beside which the mesh has corners on the same cylinder or cone inside its span is that round's chord, let off like a lone triangle (_chord_strip, face_error, _chords_let_off). Same day: and only if it is at most twice as wide as the round's own facets beside it (a flat cut into a longer shaft is not), and a point let off so stands off no further than the strip's own sag plus tol (with Profile Surfaces).
# Modified 2026-11-30 (Freeform Face agent; the same output): _chord_strip's memo lives for one seed decision, as _corner_memo does, keeps no flat group of one triangle (there is no strip to test), and is not copied into the workers' snapshots. It had no bound: on a sculpted part every refit is a new round, and the memo grew to millions of entries in the main process and in every worker (faults/ka4_forced_cad_memory).
# Modified 2026-11-25 (profile surfaces; with DESIGN_SWEEP_SAG=1): the build's judge lets a swept surface off the mesh's chord where the triangle's corners lie on it and the point stands off no more than the sag the surface's curvature at those corners predicts (_swept_sag_let_off).
# Modified 2026-11-25 (profile surfaces; with DESIGN_SKETCH_GROW_ALONG=1): a sketch extrusion's growth in rows mode takes a triangle with a corner off it only if it stands along the direction.
# Modified 2026-11-25 (design intent, Freeform Face agent; with DESIGN_PROFILE_STATED=1): a turned surface is over-determined in tier 1 only if its corners state its profile, or the middles of the edges joining its rings lie on it (_profile_stated). 2026-11-25: only the ring-joining edges that are rulings (one angle round the axis) are tested; diagonals sag off a true cylinder; a profile sampled densely counts the grid steps it spans, on a grid taken from the profile's own extent; a torus not stated so stands if it is a fillet, tangent to what it rounds; a cone or cylinder with no ruling edge stands.
# Modified 2026-11-23 (profile surfaces; with DESIGN_SWEEP_CHORD=1): a swept surface's take test and its _no_worse gap judge edge midpoints and centres past the chord's own sag on that surface, where the corners lie on it (_swept_chord_gap).
# Modified 2026-11-23 (profile surfaces; with DESIGN_SWEEP_CLAMP=1): _find_sweeps logs how many of fit_swept's second fits with held ends ran and passed (SWEEPCLAMP).
# Modified 2026-11-23 (profile surfaces; with DESIGN_SKETCH_EXACT_SKIP=1): the sketch step skips a patch standing wholly on locked exact cylinders (_sketch_first).
# Modified 2026-11-23 (profile surfaces; measurement only, DESIGN_SKETCH_GATE_LOG=1): _sketch_first logs each patch's makeup and time and each surface made from it (SKETCHGATE lines), for an evidence gate (third efficiency review, finding 1).
# Modified 2026-11-23 (profile surfaces; with DESIGN_SWEEP_POLE_ANY=1): a revolution short of a full turn whose profile reaches the axis (a corner within tol_mid of it) leaves the triangles at the pole to their surfaces and is tried again without them, as a full turn does (_find_sweeps); that ring is taken whole or the candidate goes back whole without the pole step (code 28).
# Modified 2026-11-22 (profile surfaces; with DESIGN_SWEEP_TAKES_SKETCH=1): the sweep pass may take a sketch's locked extrusion of the candidate's own motion, if it holds that extrusion's corners as closely as the sketch did (_find_sweeps, sketch_worse).
# Modified 2026-11-22 (profile surfaces; efficiency review N12, no switch, identical results): _no_worse measures each region's gap once per candidate (DESIGN_SWEEP_OVER_FF asked twice).
# Modified 2026-11-22 (profile surfaces; with DESIGN_SLIVERS_FIRST=1): build_cad_shell's build() absorbs slivers and fragments before the first pinch split as well as after it (a one-triangle sliver can make the pinch); measurement switches DESIGN_TRACE_BUILD (tiny regions after each step) and DESIGN_PINCH_CENSUS (the pinches the first split sees).
# Modified 2026-11-23 (profile surfaces; with EFF_SKETCH_TRIOS=1 and EFF_SKETCH_LEAN=1, the same output): the sketch's tangent chords find every point's three points beyond at once (first_trios).
# Modified 2026-11-23 (profile surfaces; with EFF_SKETCH_EMPTY=1, the same output): a sketch direction with nothing standing along it ends before its 'stands' test. With DESIGN_SKETCH_EXACT_SKIP=1: a patch wholly on locked exact cylinders is skipped. DESIGN_SKETCH_GATE_LOG=1 logs each patch's makeup and time (measurement).
# Modified 2026-11-23 (profile surfaces; with EFF_SKETCH_ONCE=1, the same output): the sketch's arcs loop works out its chords' median once; with DESIGN_SKETCH_GROW the bound ahead of each arc start is looked up, not searched.
# Modified 2026-11-23 (profile surfaces; with DESIGN_SKETCH_GROW=1 or =check): the sketch's lines and arcs find their stretch's end in growing steps (outline.grow_last), asking the same fit at each end; check mode runs both and counts the differences.
# Modified 2026-11-24 (profile surfaces; EFF_SKETCH_AHEAD_WAIT, on by default): the sketch's stated pieces wait for a pool still starting instead of falling back here; EFF_SKETCH_AHEAD_FORCE, EFF_SKETCH_PIECES_DUMP and EFF_NOWAIT_LOCAL are measurement only.
# Modified 2026-11-24 (adopted by the owner after the 243-part gate): the identical-output speed fixes of the three efficiency reviews (EFF_P9, EFF_COL, EFF_PCURVE_KEEP, EFF_CHECK_KEEP, EFF_CORNER_KEEP, EFF_TESS_POOL, EFF_SEEDS_AHEAD, EFF_TOL_PROJECT, EFF_SKETCH_KEPT, EFF_SKETCH_LEAN, EFF_SKETCH_AHEAD, EFF_SOLVE_ONCE, EFF_SEED_LIGHT) and DESIGN_CLAIM_SEES_OPEN are on unless set to 0; with seeds ahead the tier-1 claim pool is not used.
# Modified 2026-11-23 (design intent, Freeform Face agent; with DESIGN_CLAIM_SEES_OPEN=1; changes results): a seed's neighbourhood takes the triangles of our freeform patches open to a surface, as its growth does (Segmenter.neighbourhood).
# Modified 2026-11-23 (with DESIGN_SAVED_TINY=1; CHANGES RESULTS, a gated step): a region too small for a face of its own that breaks only once saved goes to a neighbouring face before being rebuilt as itself.
# Modified 2026-11-23 (efficiency group B, with EFF_B_WHEN=2; CHANGES RESULTS, a gated step): a second segmentation's claim stops solving a compared area's seeds after a number in a row found no surface (_claim_dry; set up by merged._segment).
# Modified 2026-11-23 (efficiency group B, with EFF_SEED_LIGHT=1; speed only, the same output): a seed job in a worker holds the labels as one byte a triangle (_seed_job).
# Modified 2026-11-23 (efficiency group B, with EFF_SOLVE_ONCE=1; speed only, the same output): while one seed is solved, the corners of a set of triangles are worked out once (_corners) and face_error hands its corner distances to _stated_d.
# Modified 2026-11-23 (efficiency group B, with EFF_SKETCH_AHEAD=1; speed only, the same output): a long outline's stated arcs and lines are searched in two worker processes while the sketch sorts its lines, tangents and arcs (_sketch_first; outline.lay).
# Modified 2026-11-23 (efficiency group B, with EFF_SKETCH_LEAN=1; speed only, the same output): the sketch's tangent test searches in batches and confirms each step that may pass exactly as before, and the outline points' means are taken by slices (_sketch_first).
# Modified 2026-11-23 (efficiency group B, with EFF_SKETCH_KEPT=1; speed only, the same output): a sketch patch that comes to nothing is kept by the mesh, the direction and its triangles, and not analysed again in the same mesh's later segmentations (_sketch_first, _sketch_key). EFF_SKETCH_LOG=1 prints the step's seconds and counts.
# Modified 2026-11-22 (efficiency group A, G-l; with EFF_COL=1): corners_on_line makes its patch-wide lookup once a patch.
# Modified 2026-11-22 (efficiency review group C, speed only, the same output; with EFF_TESS_POOL=1 the faces _inaccurate_regions meshes anew are meshed in the worker processes, a share not back in time meshed here; with EFF_CORNER_KEEP=1 a corner's solved place and its crossing looks are kept by their exact inputs; with EFF_PCURVE_KEEP=1): a swept face's edge curves (_swept_pcurve) and a face found with no stray edge curve (_redraw_strays) are kept by their exact inputs from one build round to the next; with EFF_CHECK_KEEP=1 a face's validity and crossing-wire checks are kept by its exact key, and each face's key is worked out once a round. EFF_ROUND_LOG=1 logs the rounds' work counts (log only).
# Modified 2026-11-22 (efficiency group B, with EFF_SEEDS_AHEAD=1; speed only, the same output): every seed loop of Segmenter.run (the tier-1 claim, the main loop, the seeds put off) has its seeds ahead worked out in the worker processes on a guess of which triangles will be taken by each seed's turn, and an answer is used only where everything it read is as guessed (_seeds_ahead, _seed_job; _process_seed is split into _decide_seed and _apply_seed for it, and the three strip hypotheses record the labels they read). EFF_SEEDS_LOG=1 logs each loop's seconds and counts, EFF_SEG_HASH=1 a fingerprint of the segmentation after each loop.
# Modified 2026-11-22 (efficiency review, speed only, the same output): the tier-1 claim's worker processes are on unless DESIGN_CLAIM_POOL=0 and the claim leaves the pool running for the rest of the conversion; the corner-crossing look works out all pairs at a corner at once and reuses its lines when no corner moved (_pair_crossings); a face's tessellation in _inaccurate_regions and its box in _read_back_pieces are kept by the face's exact key from round to round (_face_key).
# Modified 2026-11-22 (design-intent prototype, NOT FOR MERGING; with DESIGN_SEAM_NEAR_TOL=1 beside DESIGN_SEAM_NEAR=1): ensure_seam_vertex reuses a border's end corner when the seam crosses the loop within SEAM_NEAR_K times the edge tolerance of it, not only 1e-9 times the extent (00007772: a second seam corner 6.7e-5 mm from the first made a line edge of that length on the cylinder's rim, and the cylinder broke once saved).
# Modified 2026-11-21 (design-intent prototype, NOT FOR MERGING; with DESIGN_BAND_FRAME=1): a sphere band's axis is taken from its rims (circles round its centre that agree) instead of its outline's spread, which a face crossing the band from rim to rim tips (CADAssembler._rim_axis, _sphere_frame).
# Modified 2026-11-21 (design-intent prototype, NOT FOR MERGING; with DESIGN_STATED_GIVE_BACK=1 or 2): R1 opens a locked feature of ours only if exact surfaces then hold most of its triangles, else gives it back as it was; "2" also keeps an unstated Segmenter surface out of freeform (stated._give_back, final_pass).
# Modified 2026-11-21 (design-intent prototype, NOT FOR MERGING; with DESIGN_PATCH_SEEDS=1; 11-22: per-patch evidence in seg.patch_evidence, read by nothing yet): in the tier claim, seeds inside our locked freeform patches whose own corners a simple surface holds at the exact limit are claimed (stated.patch_seeds; Segmenter.run).
# Modified 2026-11-21 (design-intent prototype, NOT FOR MERGING; with DESIGN_STATED_ONLY=1): on a clean mesh, a simple surface whose corners lie only within the ordinary tolerance is solved again on its corners and, if still off the exact limit, opened (ours) or sent to the freeform area (the Segmenter's); small pieces join the surface holding their corners (stated.py; Segmenter.run).
# Modified 2026-11-21 (design-intent prototype, NOT FOR MERGING; with DESIGN_QUADFACE=1): after _make_freeform, a four-sided smooth area covered by freeform pieces (MMM's cells, stl2curves' locked freeform patches) becomes one face when it passes rule B (quadface.py; Segmenter.run).
# Modified 2026-11-21 (profile surfaces; with DESIGN_SWEPT_PCURVE=1): _bounded_face measures a swept face's edge-curve gap at 157 points, between the curve's own points too (see sweep.SweptSurface._pcurve_fine).
# Modified 2026-11-21 (profile surfaces; with DESIGN_PCURVE_GATE=1): _redraw_pcurve decides whether an edge's curve on a face strays at the same density its redraw is judged at (4 (n - 1) + 1 points), not only at the n points: swept faces with curves 0.09 at 101 points and 0.12 between, under tolerances of 0.11 to 0.14, were never redrawn and failed BRepCheck.
# Modified 2026-11-21 (profile surfaces; with DESIGN_PCURVE_GAP_COVER=1): _redraw_through redraws an edge's curve on a face even where its 3D curve stands off the surface by up to PCURVE_GAP_COVER times the edge's tolerance, and the edge's tolerance then covers 1.5 times that gap (swept faces failed with their 3D curves 0.0045-0.0064 mm off against 0.0043).
# Modified 2026-11-21 (profile surfaces, package B; with DESIGN_SKETCH_ROWS_STATE=1): in _sketch_first a run whose extrusion direction no mesh edge runs along is admitted when the curve fitted on the lower half of its heights holds the upper half within the sketch's curve limit, a refit on all its corners holds them too, and no one cone, cylinder, sphere or torus holds its triangles.
# Modified 2026-11-21 (profile surfaces, package A; with DESIGN_SWEEP_GIVE_BACK=1): a sweep keeps the regions it replaced (cut to its own triangles) as its pieces, so a swept face that doesn't build goes back to them instead of freeform cells (_find_sweeps, through the pooled-surface path).
# Modified 2026-11-21 (profile surfaces, package A; with DESIGN_SWEEP_CUT_PAYS=1): a piece cut at a profile corner or stretch that fits one simple surface becomes a region only if another part of the same cut is taken as a sweep, or it follows its triangles no worse than the regions it replaces (_find_sweeps).
# Modified 2026-11-21 (profile surfaces, package A; with DESIGN_SWEEP_STATED=1): where stated.py's rule is on (DESIGN_STATED_ONLY), a sweep piece that fits one simple surface is taken as that surface only if it holds its corners as the final pass will demand; otherwise it stays a sweep candidate (_find_sweeps, _stated_refuses).
# Modified 2026-11-20 (profile surfaces, package A; with DESIGN_SWEEP_OVER_FF=1): a sweep within the tolerance replaces freeform regions without having to follow their triangles more closely (_no_worse, over_ff).
# Modified 2026-11-20 (profile surfaces, package A; with DESIGN_SWEEP_STRETCH=1): a swept piece whose off corners lie in one short stretch of its profile is cut at both ends of it (_find_sweeps, cut_at_kink).
# Modified 2026-11-20 (profile surfaces, package A; with DESIGN_SWEEP_LOCKED_FF=1): a sweep may take stl2curves' locked freeform patches where every triangle lies on it, whole regions only (_find_sweeps, takeable).
# Modified 2026-11-20 (profile surfaces, package A; with DESIGN_SWEEP_KEEP_EXACT=1, or 2 for revolutions only): a plane, cylinder, cone, sphere or torus whose triangles' corners lie on it, where a sweep's don't, stays; the sweep is tried again on the rest (_find_sweeps, keep_exact). 2026-11-21: "3", as "2" beside revolutions and, beside other sweeps, only regions the mesh states to its measured precision (KEEP_STATED); "4", as "3" with only planes beside such sweeps.
# Modified 2026-11-21 (profile surfaces; with DESIGN_SWEEP_SIMPLE=1): a taken sweep whose corners one torus, cone or cylinder holds at the measured precision becomes that surface (_sweep_simple: the pipe test applied to sweeps, started from the sweep's own motion).
# Modified 2026-11-20 (profile surfaces, package A; with DESIGN_SWEEP_KINK=1): a swept piece whose off corners all sit at one point of its profile (a corner between two designer faces) is cut there and each side tried alone (_find_sweeps).
# Modified 2026-11-20 (profile surfaces, package A; with DESIGN_SKETCH_LINE_PLANE=1): in _sketch_first a fading line tangent to the curve beside it is a line only if every corner of the triangles reaching it lies on its line at the exact limit (a plane on the part); otherwise it stays in the curve (corners_on_line).
# Modified 2026-11-20 (profile surfaces, package A; with DESIGN_SWEEP_AXIS=1): a revolution whose swept fit is off is fitted again about its axis refined on the corners (sweep.refine_revolution), kept only where its corners lie closer.
# Modified 2026-11-20 (profile surfaces, package A; with DESIGN_SWEEP_TURN=1, later): a full turn whose profile reaches its axis leaves the triangles at the pole to the surfaces they had (_find_sweeps).
# Modified 2026-11-20 (profile surfaces, package A; with DESIGN_SWEEP_UNLOCKED=1): _find_sweeps leaves locked triangles out of its smooth patches instead of skipping the whole patch, and takes nothing of a locked neighbour (_take_in_pieces). With DESIGN_SWEEP_TURN=1: a revolution all the way round is two half turns (sweep.SweptSurface.turn_halves).
# Modified 2026-11-20 (profile surfaces, measurement only; with DESIGN_TRACE_SWEEP=DIR): _find_sweeps writes what it did with each smooth patch, and run() the final labels, to DIR (_sweep_trace); 2026-11-21: also each taken sweep's ordered profile corners (t_prof_meta, t_prof_q), for the census of line-and-arc profiles.
# Modified 2026-11-15 (design-intent prototype, NOT FOR MERGING; with DESIGN_PCURVE_CHECK=1): after SameParameter, an edge's curve on a face that strays from its 3D curve is redrawn point by point (_redraw_strays).
"""CAD preset: recognise analytic surfaces and build an editable B-rep."""
# Part of Manifold Mesh Mix (c) 2026 Tuna-The-First and Claude, AGPL-3.0, commit 4cf72ea.
# Modified 2026-11-16 (design-intent prototype, NOT FOR MERGING; with DESIGN_CORNER_JOIN=1 and DESIGN_CORNER_NOFOLD=1): a corner moved past the next point of a border mends the border (drops the points it passed, or joins two corners a short border holds apart) instead of giving up its move (patch 111).
# Modified 2026-11-16 (design-intent prototype, NOT FOR MERGING; with DESIGN_CORNER_NOFOLD=1): a corner moves to where its surfaces meet only if every border at it keeps its direction (solve_corners, patch 110).
# Modified 2026-11-15 (design-intent prototype, NOT FOR MERGING; with DESIGN_NO_SAME_RETRY=1): a broken freeform cell failing again from the same triangles among the same neighbours is made flat faces at once, as after the last round, not fitted again (patch 107).
# Modified 2026-11-18 (design-intent prototype, NOT FOR MERGING; with DESIGN_CLAIM_OPEN=1, patch 119): while tier 1 is claimed only stated surfaces hold triangles. stl2curves' freeform patches are opened to the claim and get back what no stated surface took, and a lone flat facet with no surface is left open instead of standing in the way as a one-facet plane (Segmenter.run, _process_seed).
# Modified 2026-11-18 (design-intent prototype, NOT FOR MERGING; with DESIGN_SPAN_SINGLE=1, patch 118): while tier 1 is claimed and on its exact surfaces, a triangle that is flat with no neighbour and whose corners lie on the surface is taken whatever part of the surface it spans (face_error, _gather_then_solve).
# Modified 2026-11-15 (design-intent prototype, NOT FOR MERGING; with DESIGN_CLAIM_POOL=1): the tier-1 claim's solves of the seeds ahead are worked out in the worker processes on the labels as they were, and used only where none of the labels they read has changed (_claim_pass, patch 106; speed only).
# Modified 2026-11-15 (design-intent prototype, NOT FOR MERGING; with DESIGN_TWO_RINGS=1): a locked sphere or torus on two rows of corners becomes the cylinder or cone through them when its triangles say so (_straight_where_two_rows, patch 102).
# Modified 2026-11-15 (design-intent prototype, NOT FOR MERGING; with DESIGN_PCURVE_MORE=1): a refused redraw of an edge's curve is drawn again through more points (_redraw_through, patch 98).
# Modified 2026-11-15 (design-intent prototype, NOT FOR MERGING): the fault file, NAME.faults.json, records every face that fails, why, and what was done (faultlog.py; the build rounds and the off-mesh check).
# Modified 2026-11-15 (threads): split_turns' cut prefers a meridian that leaves no piece holding under TURN_AREA_SHARE of a
# full turn's area (_turn_pieces), after the angle sliver test and before the fewest triangles crossed: a thread's crest or root
# band narrows to nothing at its runout, so a 23-degree end piece held 4% of a turn (mppt's M3 holes, a 0.017 mm2 face each).
# Modified 2026-11-08: _cusp_crossing looks only at a border holding two circular arcs, all it looks for (_circular_edges),
# and a crossing elsewhere no longer stops it (helical thread borders read back from a file cross themselves, f_long_d8_l12).
# Modified 2026-11-07 (loose edges, step 2): a pooled surface merged with another by _merge_equal keeps its lineage (pooled, the union of the members' pieces), so a face that doesn't build goes back to the pieces instead of freeform cells.
# Modified 2026-11-06 (loose edges, step 2, tc's tori): a pooling join lands only on a kind a member has or a generalisation every member shares, never on a spindle torus (POOL_SPINDLE), cylinders whose axes are within POOL_BEND degrees never on a torus, and a torus or cone of cylinder tiles keeps each tile's radius within its own uncertainty (POOL_SIGMA, _radius_sigma).
# Modified 2026-11-06 (loose edges, step 2): in the pooling's freeform stage, a cell takes a member only when it holds the member's own vertices as closely as the member's surface did (POOL_LEAVE), and never a piece holding a drawn flat; a drawn flat inside a piece is designed_flats' verdict with no floor of the pool's own (_drawn_flats_in).
# Modified 2026-11-05 (loose edges, step 2a): neighbouring pieces that fit one simple surface together are pooled into it
# (_pool_pieces, from _merge_equal): the tiles a smooth area was broken into met along borders with no exact curve.
# Modified 2026-11-08: OCC's wire check (SelfIntersect) runs in meshguard's watched child (self_crossings), so a crash in it
# fails only that face, not the conversion (_self_crossing_regions, _small_neighbours_crossing, _cusp_crossing).
# Modified 2026-11-07: a face read back bigger than written is that face's, and broken, not a stop that leaves every later face
# without its piece (_read_back_pieces grown): allen-key's one bad torus made 33 sound faces count as broken.
# Modified 2026-11-05 (threads): the helix between two pieces takes its radius from the piece's own point (piece.at), so it holds for a rounded piece (threads.ArcFlank) too.
# Modified 2026-11-05 (threads): the helix between two pieces knows a thread's taper (_helix_between, _thread_corners).
# Modified 2026-11-04 (threads): the edge between two pieces of one thread's profile is the helix they meet in (_helix_between).
# Modified 2026-11-04 (threads): a long border's curve takes more of the chain's points wherever it strays, with no limit on how many, and is measured
# both ways at a cost that grows with the chain, not its square (_fit_long_chain, _ChainRuler); what's left goes through every point (_through_every_point).
# Modified 2026-11-04: a flat piece the mesh shows to be a designed plane stays one (fidelity.designed_flats, _make_freeform), and the flat faces of the last resort may take in a neighbour they break (LAST_ROUNDS).
# Modified 2026-11-04: a big stray freeform surface is cut up and fitted again, not made flat (FLAT_FEW); a void read-back doesn't end the attempt.
# Modified 2026-11-04: a chord's error isn't its face's, and surfaces left out of the fit check are left out on both sides (_chords_let_off).
# Modified 2026-11-04: a seam keeps clear of the loops it joins, along its whole length (_seam_score), and so does one to a pole.
# Modified 2026-11-20 (candidate 120, each behind a DESIGN_* switch, off by default): a cone takes in the triangles at its tip whatever they face (_apex_cap); the fit check lets off the neighbouring simple surface's chord (_neighbours_chords_let_off); a seam reuses the border end corner its new point would land on (ensure_seam_vertex).
# Modified 2026-11-04: a corner where two exact edges really cross goes to the crossing (_corners_where_edges_cross).
# Modified 2026-11-04: a chord both too far off a round and turning too far along it isn't on that round (face_error, CHORD_TURN_K).
# Modified 2026-11-04: the fit check measures every far point on the true face, both ways (_far_on_own_face).
# Modified 2026-11-03 (planes): a sliver that is a chord cap of a round goes to the round whatever its direction (_chord_cap).
# Modified 2026-11-03 (planes): edges_made takes only crossings the edges really make, and an edge follows the mesh only as far as the crossing.
# Modified 2026-11-03 (planes): _join_level_planes takes the step between its levels.
# Modified 2026-11-03 (planes): an arc must turn ARC_MIN_TURN to be one; a settled tolerance stated far beyond what's measured is measured (_overstated_tolerances).
# Modified 2026-11-03 (planes): an edge on a plane takes its measured distance from it as its tolerance (_plane_edges_measured).
# Modified 2026-11-02 (planes): a
# fold of the mesh inside a plane's region joins it (_absorb_folded_islands).
# Modified 2026-11-02 (planes): _broken_when_saved lines the faces read back up with those written
# when the reader has cut some in pieces (_read_back_pieces), instead of giving up the whole check.
# Modified 2026-11-02 (planes): a plane a designer drew keeps to the triangles on it (Plane.on_design,
# Segmenter._process_seed, face_error), and a mesh mostly of exactly flat facets is not taken for a
# scan (Segmenter.__init__, SCAN_COPLANAR).
# Modified 2026-11-02 (edits): a triangle at a border whose corners lie on the surface next door, and not on its own, goes
# there (Segmenter._triangles_to_their_surfaces), so a border runs where the surfaces really meet.
# Modified 2026-11-02 (edits): before the faces are built, surfaces are settled with each other (regular.py), and borders
# between surfaces touching smoothly are the exact line or circle of contact (_exact_chain_edge, _meet).
# Modified 2026-11-02 (edits): flat strips whose corners lie on a curved surface beside them are that surface
# (Segmenter._chords_to_surfaces), and a chamfer's narrow band takes the axis of the round it runs beside
# (Segmenter._bands_on_axes): strips and tilted cylinders there meet their neighbours nearly tangent, and Fusion can't edit that.
# Modified 2026-11-02 (edits): corners and edges come from the surfaces, not the mesh (solve_corners, _exact_chain_edge):
# each corner is where its surfaces meet and each edge lies on both its faces, as in a designer's file. Fusion can only
# edit a face when its corners and edges really lie on it.
# Modified 2026-11-02: regions pinched only once the slivers have moved are split too (build() in build_cad_shell);
# the cut between two pieces of a plane is a line only when it passes clear of the rest (_plane_cut_edges),
# and a pinched plane is cut the shortest way from one outline to the other (_shortest_cut).
# Modified 2026-11-02: freeform cells too thin for their surface to reach their outline join a neighbour (_slivers_to_neighbours).
# Modified 2026-10-25 for the stl2curves merged engine (mms2c/merged.py): surfaces
# stl2curves found come in "locked" (_locked): borders move, the surface is never refitted,
# simplified, swallowed by a sweep or a fillet chain, and survives merges; faces still
# broken after build_cad_shell's rounds become flat faces of their own triangles.
# Modified 2026-10-26: after its rounds build_cad_shell checks the faces once more written
# as one shell, as the file holds them, and faces broken that way become flat faces of their
# own triangles (the rounds' check writes a loose compound, which read back clean while the
# saved file broke two faces: Rak Uni-USB); a triangle whose direction isn't trusted
# (Segmenter.unsure) must still face within the tilt noise can give it (Segmenter.cos_ok).
# Modified 2026-10-28: convert_body_cad keeps the healed shape only when it is better
# (pipeline.fix_acceptable: valid, volume of the mesh's sign and size), and turns a body
# that comes out inside out the right way round (pipeline.orient_like_mesh).
# Modified 2026-10-28 (b2): a freeform cell _make_freeform fits over weak flat faces that
# can't follow its own triangles (further off than the tolerance, or the mesh's own
# coarseness where that is larger) goes back to those flat faces, which are exact; each
# cell keeps the flat faces it was made from (Region.parts). Toolbox bottom: a wall and its
# 30-degree chamfer became one B-spline bulging 0.42 mm.
# Modified 2026-10-28 (group C): a cone face round its apex is built as a cap with a
# degenerate edge at the apex, as a sphere's cap round its pole was (plan_seams,
# _pole_cap_wire, _generator).
# Modified 2026-10-28 (group C): a cylinder, cone or torus region winding more than one
# turn round its axis is cut into one face a turn at a meridian (split_turns), with its
# seam and the corners of the cut on that meridian (Region.cut, snap_turn_cuts).
# Modified 2026-10-28 (group C): a torus face round its tube but only part way round its
# axis (a bent rod or bore) gets a seam along one of the torus's parallels
# (_plan_tube_seam, _tube_seam_wire), as a face round the axis gets one along a meridian.
# Modified 2026-10-28 (group E): _straighten_borders settles a tie between equally short
# borders by the triangles' shape (_tied_side: normal agreement, curved over flat, larger
# region, position), not by which region came first, which made the choice depend on
# region order. (The mirrored side brace's -1.15% volume has another cause, still open: the
# cut weighs border length only, not how well each surface fits the rows it moves.)
# Modified 2026-10-28 (b13): _process_seed also fits each seed on the known axes near it
# (_axis_hypotheses): the axes of stl2curves' locked surfaces and threads, and of the
# segmenter's own cylinders, cones and tori once they reach AXIS_AROUND_DEG round; only
# the profile is fitted, to the seed's own corners, so a narrow band (a chamfer, a
# countersink) no longer loses to a plane because its neighbourhood took in the faces
# beside it (Rak Front Lid through MMM alone: 204 -> 102 faces; worm_608bearing 358 -> 32).
# Off where the merged engine seeds the segmenter with stl2curves' features (Segmenter.
# known_axes): they hold those axes' surfaces already, and there it cost Solar Panel Bracket
# Large its CAD faces (one smooth area 22 -> 24 regions tipped compete the wrong way).
# Modified 2026-11-03 (demote): a tiny failed region's triangles join a neighbour only when its
# surface holds them within the tolerance (_demote), not the nearest neighbour at any distance.
# Modified 2026-10-29 (slivers): a triangle with no area to speak of goes to the region across
# its longest edge before each build (Segmenter._flat_slivers_to_long_edge): held by a short
# edge it made a zero-width spike in its face's outline, which OpenCASCADE finds crossing.
# Modified 2026-10-29 (brace-fit): _straighten_borders' minimum cut also weighs how well each
# surface fits the triangles it may move (FIT_WEIGHT), not border length only: of equally
# short borders, the one keeping triangles on the surface they fit better wins.
# Modified 2026-10-31 (Tuna's side): a flat face made from a region's own triangles that is
# still broken is built once more from truly coplanar triangles only (FACET_FLAT): grouped
# within FACET_GROUP of its plane, its corners stood as far off that plane as its edges'
# tolerance, and the check failed on the tie (Solar Arm Mount was saved faceted for two).
# Modified 2026-10-31 (Tuna's side): _heal_faces no longer keeps a repair that turns a
# neighbouring face inside out (HEAL_GROWTH): the edge it hands on can leave a periodic
# neighbour with everything but its patch (a whole torus round Bravo's motor shaft joint).
# Modified 2026-11-01 (Tuna's side): _fan_hypothesis gathers a coarse cone's fan of thin flat
# strips and fits one cone (chamfers round rounded corners); an exactly flat seed that isn't a strip
# keeps out of a curved surface its corners miss (SEED_ON_CURVE); a near tie goes to the simpler
# surface only among those the mesh's corners lie about as close to (TIE_FIT); the saved-file check
# also counts a face OpenCascade can't mesh at the preview's fineness, or a small one finer (_unmeshable,
# MESH_FINE) and is rebuilt like one (never as flat facets: Tuna, 2026-11-01).
# Modified 2026-11-01 (Tuna's side, later): _designed_run_hypothesis snaps a coarse export's strips
# to the cylinder or cone their corners lie on, even where a strip's middle stands off it; where
# such a designer's surface is found, surfaces that miss the corners don't compete, and
# _inaccurate_regions leaves it alone (design intent over the triangles: Tuna and Duvdivan).
# Modified 2026-11-01 (Tuna's side, chute): the border between two flat faces is one straight
# edge only while it bends less than LINE_BEND of its length, not just within 5 tolerances: a
# 0.83 mm L-shaped border 0.28 mm off its chord became a line, its corners took 0.62 mm
# tolerances reaching past the wall's other edge 0.2 mm away, and neither side wall could be
# meshed (both were refitted as freeform, 0.37 mm off: the P1S chute's failure).
# Modified 2026-11-01 (Tuna's side, toolbox top): _make_freeform makes a freeform cell of loose flat
# pieces only when they turn through FACET_TURNS directions; a wall and the pieces of its 30 deg
# chamfer (two planes, one crease) had become one B-spline strip 0.35 mm off the mesh.
# Modified 2026-11-02: broad handlers call faults.caught; _unmeshable meshes through meshguard, a face
# the mesher can't finish at the fineness asked for counting as unmeshable.
import collections
import concurrent.futures as _futures
import copy
import time as _time
from types import SimpleNamespace

import numpy as np
from . import faults
from . import meshguard

from OCP.BRep import BRep_Tool
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
from OCP.BRepLib import BRepLib
from OCP.Geom import (
    Geom_ConicalSurface,
    Geom_CylindricalSurface,
    Geom_SphericalSurface,
    Geom_ToroidalSurface,
)
from OCP.GeomAbs import GeomAbs_C2
from OCP.GeomAPI import GeomAPI_PointsToBSpline
from OCP.ShapeFix import ShapeFix_Edge, ShapeFix_Wire
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopExp import TopExp, TopExp_Explorer
from OCP.TopoDS import TopoDS, TopoDS_Edge, TopoDS_Face, TopoDS_Vertex, TopoDS_Wire
from OCP.collections import IndexedMap_TopoDS_Shape_TopTools_ShapeMapHasher as _ShapeMap
from OCP.Geom2d import Geom2d_Line
from OCP.gp import gp_Ax2, gp_Ax3, gp_Circ, gp_Dir, gp_Dir2d, gp_Pnt2d
from OCP.collections import Array1_gp_Pnt

from .brep import MIN_TOL, BRepAssembler, _pnt, make_compound
from .fitting import CURVED, fit_circle_2d, Cone, Cylinder, Plane, Sphere, Torus, _OnAxis, on_axis, perp_basis, unit
from .meshio import face_normals_areas
from .planar import planar_regions
from .regular import contact, contact_rows, regularise
from .report import NULL
from .topology import RegionGraph

# Surfaces on known axes (Segmenter._axis_hypotheses)
BORDER_SURE = 0.75      # share of a plane's corners that must lie on it for it to give up triangles at its border
SMALL_BESIDE = 0.1      # share of a surface's area: a neighbour this small gives way when their borders cross
FACET_DWARFS = 4.0      # a flat piece this many times the typical one of its cluster isn't a coarse curve's facet
STRAIGHT_DEG = (0.01, 10.0)     # degrees: a cylinder this far from square to a flat face beside it may be tilted by mistake
STRAIGHT_BETTER = 3.0   # times closer a straight piece's corners must lie than the tilted cylinder's
STRAIGHT_SHARE = 0.7    # share of a straight piece's corners that must lie on its circle, the rest within the tolerance
LEVEL_STEP = 0.1        # tolerances: neighbouring parallel planes this close in level are one
FOLD_DEG = 1.0          # degrees: a border turning back on itself within this has folded
TIER_STRIPS = int(__import__("os").environ.get("DESIGN_TIER_STRIPS", "4"))        # measurement switch: flat strips a curved tier 1 surface needs
TIER_CORNERS = int(__import__("os").environ.get("DESIGN_TIER_CORNERS", "10"))     # ... and corners
TIER_ZONE = float(__import__("os").environ.get("DESIGN_TIER_ZONE", "10"))     # ... times the limit: neighbours this close are "only just off"
TIER_FADE = float(__import__("os").environ.get("DESIGN_TIER_FADE", "0.3"))     # ... and at most this share of its neighbours may be
CHORD_KINDS = ("plane", "cylinder", "cone", "sphere", "torus")     # surfaces that can't bulge between a triangle's corners
_SWEEP_SAG = __import__("os").environ.get("DESIGN_SWEEP_SAG") == "1"   # (profile surfaces 11-25) the build's judge lets a swept surface off the mesh's chords its corners' curvature predicts (_swept_sag_let_off)
_BUILD_SURFACE = __import__("os").environ.get("DESIGN_BUILD_SURFACE") == "1"   # (11-26) the build's fit check measures from points on the faces' own surfaces and doesn't lay them on again (_inaccurate_regions)
SWEEP_SAG_STEP = 0.1    # share of an edge's parameter span used for the second difference at its corners
SWEEP_SAG_CURVED = 0.1  # share of a triangle's largest predicted sag past which an edge's bend must agree with the mesh's
_SIMPLE_SAG = __import__("os").environ.get("DESIGN_SIMPLE_SAG") == "1"   # (11-26) the build's judge lets a simple surface off the chord its own sag over the triangle predicts (_simple_sag_let_off)
SIMPLE_SAG_MARGIN = 1.0  # a far point may stand off up to this many times the surface's own sag over its triangle (plus tol): measured 2026-11-26 on the two-ring short set, 383 points on 10 designer tori, d/sag median 0.90, max 1.000
_FREEDOMS = {"cylinder": 5, "cone": 6, "sphere": 4, "torus": 7}     # numbers that fix each simple curved surface
TIER_SPARE = int(__import__("os").environ.get("DESIGN_TIER_SPARE", "4"))     # corners beyond those, at least, for the mesh to state one (patch 118, _over_determined)
# (DESIGN_PROFILE_STATED, Freeform Face 11-25: corners on a few rings round an axis don't state a turned surface. Two
# coaxial rings lie on a cone (a cylinder if their radii are equal), three on a torus, whatever the designer drew; the
# unit test's cylinder and cone, one ring of triangles each, passed tier 1 as one locked torus through their three rings
# (r 48.2, R 57.0), the build found it strays from its triangles and made 102 faces for 4. When the corners don't state
# the profile (stated._profile_told), the edges that join one ring to the next decide: on a cone or cylinder they are its
# rulings and their middles lie on it; on a torus or sphere they sag off it by the profile's curvature.)
_PROFILE_STATED = __import__("os").environ.get("DESIGN_PROFILE_STATED") == "1"
_PS_LOG = __import__("os").environ.get("MM_S2C_PS_LOG") == "1"   # print each refusal of _profile_stated (diagnostic only)
LAST_ROUNDS = 2         # times the last resort's flat faces may take in a neighbour they broke
SAVED_TINY = __import__("os").environ.get("DESIGN_SAVED_TINY") == "1"   # a sliver broken only once saved goes to a neighbour (gated)
FLAT_FEW = 24           # triangles: a stray freeform surface of more than this is cut up and fitted again before any flat faces
EVEN_STEPS = 0.5        # the narrowest of a round's strips, past the mesh's ordinary sag, at least this share of the widest
CHORD_TURN_K = 2.0      # a chord past the mesh's ordinary sag must turn no more than this many times its ordinary chord
TRUE_FACE_POINTS = 4000 # far points of a region measured against its true face in the fit check; past this, an even random share stands for the rest
SEAM_SHALLOW = 0.03     # a loop near a seam must stand off it at least this share of how far along the seam it is (about 1.7 degrees)
SEAM_LOOKS = 720        # meridians tried for a seam when no corner will do
SEAM_END = 0.02         # share of a seam's length at each end where the loops it joins don't count against it
CROSS_NEAR = 1e-3       # share of an edge's length from a corner where the look for a crossing starts
CROSS_POINTS = 32       # points along each edge in that look, packed towards the corner
CORNER_ROUNDS = 2       # times the corners are looked at again after some moved to where their edges cross
TIP_HEIGHT = 0.5        # tolerances: a needle this low at the tip of a flat face beside a freeform one goes to it
_CHORD_NEIGHBOUR = __import__("os").environ.get("DESIGN_CHORD_NEIGHBOUR", "0") == "1"   # (experimental, candidate 120) see _neighbours_chords_let_off
_SEAM_NEAR = __import__("os").environ.get("DESIGN_SEAM_NEAR", "0") == "1"   # (experimental, candidate 120) see ensure_seam_vertex
_SEAM_NEAR_TOL = __import__("os").environ.get("DESIGN_SEAM_NEAR_TOL", "0") == "1"   # (experimental, Freeform Face 11-22) SEAM_NEAR's reach is SEAM_NEAR_K x the edge tolerance
SEAM_NEAR_K = 0.1       # edge tolerances: with DESIGN_SEAM_NEAR_TOL, a seam crossing this close to a border's end corner takes that corner
_APEX_CAP = __import__("os").environ.get("DESIGN_APEX_CAP", "0") == "1"   # (experimental, candidate 120) a cone takes in the triangles at its tip whatever they face (_apex_cap)
_SWEEP_UNLOCKED = __import__("os").environ.get("DESIGN_SWEEP_UNLOCKED", "0") == "1"   # (profile surfaces, B2) _find_sweeps leaves locked triangles out of its patches instead of skipping the patch
_SKETCH_LINE_PLANE = __import__("os").environ.get("DESIGN_SKETCH_LINE_PLANE", "0") == "1"   # (profile surfaces, B1) see _sketch_first, corners_on_line
_SEED_LIGHT = __import__("os").environ.get("EFF_SEED_LIGHT", "1") == "1"   # (efficiency group B, review 3 finding 12) a seed job's labels as one byte a triangle
_SOLVE_ONCE = __import__("os").environ.get("EFF_SOLVE_ONCE", "1") == "1"   # (efficiency group B, review 3 finding 7) a seed's solve works out a set's corners once and its corners' distances once
# (DESIGN_CLAIM_SEES_OPEN, Freeform Face 11-23: a seed's neighbourhood, the triangles each surface kind is first fitted to,
# takes what the seed's growth may take: the unlabelled ones and those of our freeform patches open to a surface (patch 119,
# _open_too), as grow does. Without it the neighbourhood stops at an open patch that grow then goes through. The claim pool's
# workers saw open patches this way by accident (faults/claim_pool_open_patches), and on 12 gate parts that read was the
# better one: faces 586 > 530, B-spline surfaces 104 > 66 against the plain loop.)
_CLAIM_SEES_OPEN = __import__("os").environ.get("DESIGN_CLAIM_SEES_OPEN", "1") == "1"
_SKETCH_AHEAD = __import__("os").environ.get("EFF_SKETCH_AHEAD", "1") == "1"   # (efficiency group B) a long outline's stated arcs and lines searched in the worker processes meanwhile, see _sketch_first
_SKETCH_AHEAD_WAIT = __import__("os").environ.get("EFF_SKETCH_AHEAD_WAIT", "1") == "1"   # (profile surfaces) the sketch's stated pieces wait for a pool still starting: never a timing-dependent path
SKETCH_AHEAD_POINTS = 150   # outline points from which the stated pieces' search goes to the workers
_SKETCH_LEAN = __import__("os").environ.get("EFF_SKETCH_LEAN", "1") == "1"   # (efficiency group B) the sketch's tangent search in batches and its point means by slices: the same numbers
_SKETCH_KEPT = __import__("os").environ.get("EFF_SKETCH_KEPT", "1") == "1"   # (efficiency group B) a sketch patch's analysis kept for the mesh's later segmentations, see _sketch_first
_SKETCH_GROW = __import__("os").environ.get("DESIGN_SKETCH_GROW", "0")   # (profile surfaces) "1": the sketch's stretches grow in growing steps (outline.grow_last); "check": both ways, today's kept, the differences counted (SKLIN)
_SKETCH_GROW_ALONG = __import__("os").environ.get("DESIGN_SKETCH_GROW_ALONG", "0") == "1"   # (profile surfaces 11-25) in rows mode a grown triangle has every corner on the extrusion or stands along the direction (cam: the fillet's first row was taken)
_SKETCH_EMPTY = __import__("os").environ.get("EFF_SKETCH_EMPTY") == "1"   # (profile surfaces) a sketch direction with nothing standing along it ends at once: the same output
_SKETCH_EXACT_SKIP = __import__("os").environ.get("DESIGN_SKETCH_EXACT_SKIP", "0") == "1"   # (profile surfaces) the sketch step skips a patch wholly on locked exact cylinders (_sketch_first)
_SKETCH_TRIOS = __import__("os").environ.get("EFF_SKETCH_TRIOS", "0")   # (profile surfaces) "1": the tangent chords' trios found for every point at once (first_trios), the same output; "check": both, the lean search's used, agreements counted (SKTRIO)
_SKETCH_ONCE = __import__("os").environ.get("EFF_SKETCH_ONCE") == "1"   # (profile surfaces) the arcs loop's chord median worked out once, not twice: the same numbers
_SKETCH_LOG = __import__("os").environ.get("EFF_SKETCH_LOG") == "1"     # print the sketch step's seconds and counts
_SKETCH_KEEP = {}       # the mesh's key (_sketch_key) -> {(direction, patch triangles): what its analysis came to}; the last two meshes
_EFF_COL = __import__("os").environ.get("EFF_COL", "1") == "1"   # (efficiency review G-l) corners_on_line's patch lookup made once a patch
_SWEEP_AXIS = __import__("os").environ.get("DESIGN_SWEEP_AXIS", "0") == "1"   # (profile surfaces, C2) a revolution's axis refined on its corners when its swept fit is off (_find_sweeps)
_SWEEP_TURN = __import__("os").environ.get("DESIGN_SWEEP_TURN", "0") == "1"   # (profile surfaces, C1) a revolution all the way round is built as two half turns (_find_sweeps)
_SWEEP_KINK = __import__("os").environ.get("DESIGN_SWEEP_KINK", "0") == "1"   # (profile surfaces, C2) a swept piece whose off corners sit at one profile point is cut there (_find_sweeps)
KINK_SPREAD = 0.02      # share of the profile: off corners within this span of it are one corner of the profile
_SWEEP_STRETCH = __import__("os").environ.get("DESIGN_SWEEP_STRETCH", "0") == "1"   # (profile surfaces) far corners in one short stretch of the profile: cut at both its ends (cut_at_kink)
_SWEEP_OVER_FF = __import__("os").environ.get("DESIGN_SWEEP_OVER_FF", "0") == "1"   # (profile surfaces) a sweep within the tolerance beats freeform regions (_no_worse)
_SKETCH_ROWS_STATE = __import__("os").environ.get("DESIGN_SKETCH_ROWS_STATE", "0") == "1"   # (profile surfaces) a run's direction stated by its corners' heights (_sketch_first)
_SWEEP_GIVE_BACK = __import__("os").environ.get("DESIGN_SWEEP_GIVE_BACK", "0") == "1"   # (profile surfaces) a swept face that doesn't build goes back to the regions it replaced
_SWEEP_CUT_PAYS = __import__("os").environ.get("DESIGN_SWEEP_CUT_PAYS", "0") == "1"   # (profile surfaces) a cut piece's simple surface stands only if the cut took a sweep or it is no worse
_SWEEP_STATED = __import__("os").environ.get("DESIGN_SWEEP_STATED", "0") == "1"   # (profile surfaces) a sweep piece's simple surface is judged as the final pass will judge it (stated.py, when present and on)
STRETCH_SPAN = 0.1      # share of the profile: the longest stretch of far corners cut out (their outer 2% left aside)
KINK_MIN_TRIS = 30      # triangles: each side of a profile corner holds at least this many to be tried alone
_SWEEP_POLE_ANY = __import__("os").environ.get("DESIGN_SWEEP_POLE_ANY", "0") == "1"   # (profile surfaces) a partial turn reaching the axis leaves its pole out too, as a full turn does (_find_sweeps)
_SWEEP_CLAMP = __import__("os").environ.get("DESIGN_SWEEP_CLAMP", "0") == "1"   # (profile surfaces) the count of fit_swept's second fits with held ends, in the log (sweep.SWEEP_CLAMP)
_SWEEP_CHORD = __import__("os").environ.get("DESIGN_SWEEP_CHORD", "0") == "1"   # (profile surfaces) a swept surface's edge midpoints and centres are judged past the chord's own sag on it (_swept_chord_gap)
_SKETCH_EXACT_SKIP = __import__("os").environ.get("DESIGN_SKETCH_EXACT_SKIP", "0") == "1"   # (profile surfaces) the sketch step skips a patch wholly on locked exact cylinders (_sketch_first)
_SWEEP_TAKES_SKETCH = __import__("os").environ.get("DESIGN_SWEEP_TAKES_SKETCH", "0") == "1"   # (profile surfaces) the sweep pass may take a sketch's locked extrusion of its own motion (_find_sweeps, sketch_worse)
SKETCH_DIR_DEG = 1.0    # deg: a sketch's extrusion and the candidate's motion this far apart are two extrusions (DESIGN_SWEEP_TAKES_SKETCH)
SKETCH_HOLD = float(__import__("os").environ.get("DESIGN_SKETCH_FIT", "12"))   # of the measured precision: the sketch's own fit limit, which its corners must keep
_SLIVERS_FIRST = __import__("os").environ.get("DESIGN_SLIVERS_FIRST", "0") == "1"   # (profile surfaces) build(): slivers and fragments absorbed before the first pinch split too
_SWEEP_SIMPLE = __import__("os").environ.get("DESIGN_SWEEP_SIMPLE", "0") == "1"   # (profile surfaces) a taken sweep a simple surface holds at the measured precision becomes it (_sweep_simple)
_SWEEP_KEEP_EXACT = __import__("os").environ.get("DESIGN_SWEEP_KEEP_EXACT", "0")   # (profile surfaces) "1": a simple surface holding its corners stays beside a sweep; "2": beside a revolution only
KEEP_CORNER = 0.06      # tolerances: a simple surface's corners all within this lie on it (designer faces: 0.052 at most)
KEEP_SWEEP_CORNER = 0.1 # tolerances: ... and it stays only if the sweep's largest corner distance there exceeds this (and twice its own)
_SWEEP_LOCKED_FF = __import__("os").environ.get("DESIGN_SWEEP_LOCKED_FF", "0") == "1"   # (profile surfaces) a sweep may take locked freeform patches (_find_sweeps)
SIMPLE_LIM = 0.65       # of the measured precision (exact_lim): DESIGN_SWEEP_SIMPLE makes a taken sweep the simple surface holding its corners' median this closely (the pipe test's features.SOURCE_LIM on duv/easy-src)
KEEP_STATED = 0.65      # of the measured precision (exact_lim): DESIGN_SWEEP_KEEP_EXACT=3 keeps beside an extrusion only a region the mesh states this closely (the pipe test's share)
KEEP_MIN_TRIS = 30      # triangles: a smaller region proves nothing (one triangle's corners lie on any plane through them)
ON_DESIGN = 0.1         # tolerances: a mesh's corners this close to a surface lie on it (a CAD export's vertices sit on what was drawn)
BAND_TRIS = 400         # triangles: most a narrow band of a chamfer can hold to be looked at for an axis
EXACT_EDGES = True      # corners and edges are worked out from the surfaces (see solve_corners); False: from the mesh's points
CORNER_REACH = 4.0      # tolerances: how far a corner or border point may move to reach its surfaces' meeting point
MEET_RCOND = (0.02, 0.1, 0.35)  # directions the surfaces pin down less than this share of the best are left alone, tried in turn (about 1, 6, 20 degrees)
MEET_CLEAR = np.cos(np.radians(10.0)) ** 2   # two surfaces whose normals' cosine squared is under this meet clearly
EDGE_FIT = 1e-4         # mm: an edge's curve lies this close to both its surfaces, or is refined until it does
POOL_DEG = 15.0         # degrees: two pieces of one surface meet under this at their border, and so do their facets; a drawn crossing
                        # is steeper (71-88% of our edges at 0.5-15 degrees read back loose; the designers' files keep 0.3% there)
POOL_EXACT = 0.001      # mm: a piece whose vertices all lie this close to its surface (or within POOL_NOISE times the mesh's own
                        # scatter) is a drawn face, or one facet, and is never refitted into a neighbour (Tuna's side's rule, at the
                        # judge's own measure of a drawn plane in a mesh; as a share of the tolerance, 1%, it missed allen's flats,
                        # whose mesh is rounded to about 0.001, and 6 went to cylinders)
POOL_NOISE = 4.0        # times the mesh's scatter (fidelity.mesh_noise): a drawn face's vertices lie on it to within that
POOL_EXACT_SHARE = 90   # percentile of a piece's interior vertices that must lie that close: a drawn face's piece carries a ring
                        # of its neighbours' triangles at its border (test13: a drawn cylinder's median 0.0003 mm, one in eight over 0.005)
POOL_INTERIOR = 4       # interior vertices a piece needs for its exactness to be judged on them alone
POOL_LEAVE = 3          # rounds in which the members a cell doesn't hold leave the cluster and the rest are fitted again
POOL_SPINDLE = 1.0      # a joined torus with r at R or more is refused: a spindle can't be saved (stepio._readable_everywhere);
                        # fat ones below that are the limit rule's to judge (designers draw blends up to r/R 0.92, the hopper's
                        # funnel; at 0.9 the bound refused 366 joins on it and 212 on tc that the limit rule refuses anyway:
                        # both files identical at 0.9 and 1.0, 2026-11-07)
                        # and a true spindle can't be saved (stepio._readable_everywhere); tc: cylinder tiles with a few plane
                        # triangles fitted as tori with r 2 to 11 times R
POOL_BEND = 2.0         # degrees: cylinders whose axes are within this are one cylinder or a draft cone, never a bend (torus)
POOL_SIGMA = 3.0        # a torus or cone joined from cylinder tiles keeps each tile's radius (as its tube, or its radius where the
                        # tile is) within this many times the tile's own radius uncertainty (sigma_r of its least-squares fit: a
                        # tile spanning a small arc knows its radius poorly, a wide one well), or within the tolerance
POOL_LIMIT_HOLDS = True     # that rule refuses the join (measured on tc 2026-11-06: of seven cone and torus joins over cylinder
                            # tiles that the other rules passed, every one missed a tile's radius by 3 to 40 times sigma_r, 0.03
                            # to 3 mm, while a 1 mm fillet's bend and a draft's tiles keep theirs within sigma_r)
POOL_FEWER = 3          # a cluster of tiles becomes freeform cells only as this many times fewer faces: two tiles as one cell
                        # (fan-case: two cylinder tiles of 20 and 8 triangles) changed which segmentation won an unsure area
POOL_WORSE = 1.5        # a joined surface may stand off a piece's vertices this many times further than the piece's own did, no
                        # more: a join within the tolerance that is seven times worse than the pieces loses closeness (fan-case)
POOL_PASSES = 4         # most rounds of pairwise joins in one rebuild: each joins what it can, then looks again
POOL_SAMPLE = 7         # border points at which two surfaces' angle is measured
POOL_CREASE = (1.5, 1.0)    # a border whose facets bend more than this share of the pieces' own facets' bending, plus this many
                        # degrees, is a crease between two drawn faces, not a seam of tiles (the freeform union only; Tuna's side's
                        # guard, as a relative test: facets of a coarse curve bend by 10 degrees inside a piece and at its borders alike)
EDGE_TANGENT_DEG = 5.0  # degrees: two faces meeting closer to flat than this have no sharp meeting line to compute
EDGE_LINE_AT = (0.5, 0.25, 0.75)    # shares along a chord where a border is tested for being that straight line
EDGE_START = 12         # points of the mesh's a curved edge starts from; more are added where it needs them
EDGE_POINTS = 200       # most points an edge's curve is laid through
CHAIN_START = 400       # points of a longer border its curve starts from, more being added where it strays: this sets how long the fit takes, not whether it works
FACET_TURNS = 3        # distinct directions a cluster of loose flat pieces must turn through to be a coarse curve's facets
FACET_SAME_DEG = 1.0   # degrees: two flat pieces this close in direction are one plane's (for FACET_TURNS)
LINE_BEND = 0.05       # share of its length a border between two flat faces may stand off its chord to become one line
AXIS_AROUND_DEG = 90.0  # degrees: a fitted cylinder, cone or torus lends its axis once it reaches this far round
AXIS_REACH = 0.05       # share of the model's diagonal, past twice the surface's radius, an axis reaches
AXIS_NEAREST = 4        # the nearest so many axes in reach are tried for each seed
AXIS_TIE = 0.9          # a surface on a known axis wins over a free fit covering up to 1 / this as much
AXIS_SAME_DEG = 0.5     # degrees (and 4 tolerances apart at most): two axes are one

# Flat faces made from a region's own triangles (_flat_facets)
FACET_GROUP = 0.1       # tolerances: triangles share one flat face when this close to its plane ...
FACET_FLAT = 1e-3       # ... and only this close when that face broke (a second try, see build_cad_shell)

# Repairing the last broken faces (_heal_faces)
HEAL_GROWTH = 3.0       # a face this many times the area of its own triangles after a neighbour's repair ...
HEAL_GROWTH_MM2 = 1.0   # ... and this much more (mm^2) was turned inside out by it
HEAL_TRIES = 3          # times the repair is run again without the broken faces next to such a face
MESH_FINE = (0.0015,)   # share of the part's diagonal every saved face must mesh at: the app's preview; see _unmeshable
MESH_FINE_SMALL = 0.0003  # ... and a small face this finer one too: on a face of about 1 mm a failure there is
                          # edges off its surface, shown crumpled (toolbox Body474); held to it, sound big faces
                          # failed too (a P1S drawer's 987 mm2 cylinder: 56 -> 102 faces)
SMALL_FACE = 0.001        # share of the part's diagonal squared below which a face is small
SEED_ON_CURVE = 0.25    # share of the tolerance an exactly flat seed's corners may stand off a curved surface taking it
CUSP_ROUNDS = 6         # cusps on a shell whose exact arcs may be fitted instead, by rebuilding
CUSP_NEAR = 1e-3        # mm: an edge read back and a border are the same when their ends are this close
ARC_MIN_TURN = 0.01     # radians: an arc must turn this far to be built as one
OVERSTATED = 20.0       # tolerances: an edge stated beyond this after settling is measured again
PLANE_EDGE_SAMPLES = 32 # points along an edge at which its distance from a plane it bounds is measured
THIN_FACE = 1.0         # tolerances: a region narrower than this all along is a sliver, not a face
FOLD_TRIS = 64          # triangles at most in a fold of the mesh taken back into the plane round it
ON_PLANE = 0.002        # mm: a triangle whose corners are all this near a designed plane lies on it ...
ON_PLANE_SIZE = 2e-5    # ... or this share of the mesh's size, for a big part's float32 noise
PLANE_SEED_SHARE = 0.75 # an exactly flat seed holding this share of what its plane would grow over at the tolerance is that plane
SCAN_COPLANAR = 0.25    # share of a mesh's area in exactly coplanar groups of triangles from which it can't be a scan
TIE_FIT = 0.1           # share of the tolerance the mesh's corners may stand further off a simpler surface (on top of twice) for it to win a near tie


# ----------------------------------------------------------------------------
# Segmentation
# ----------------------------------------------------------------------------


def _sweep_trace(seg, stage, **arrays):
    """Measurement switch DESIGN_TRACE_SWEEP=DIR (profile surfaces, package A step 1): one .npz per Segmenter stage with
    the triangle centres (to match against a designer's faces), the labels and the region kinds, plus what is given."""
    d = _os.environ.get("DESIGN_TRACE_SWEEP")
    if not d:
        return
    try:
        _os.makedirs(d, exist_ok=True)
        lab = np.asarray(seg.label)
        kinds = np.array([("sweep-" + r.prim.motion.kind) if getattr(r.prim, "motion", None) is not None else str(r.kind) for r in seg.regions] + ["none"])
        locked = np.array([bool(_locked(r.prim)) for r in seg.regions] + [False])
        weak = np.array([bool(r.weak) for r in seg.regions] + [False])
        n = getattr(seg, "_trace_n", 0)
        seg._trace_n = n + 1
        np.savez_compressed(_os.path.join(d, f"{_os.getpid()}_{id(seg) % 100000}_{n}_{stage}.npz"),
                            cen=seg.V[seg.F].mean(1), label=lab, kinds=kinds, locked=locked, weak=weak, tol=seg.tol,
                            tol_mid=getattr(seg, "tol_mid", -1.0), **arrays)
    except Exception as e:
        faults.caught(e)


def _locked(prim):
    """A surface stl2curves found (merged engine): kept exactly as it came."""
    return getattr(prim, "locked", False)


def _is_swept(prim):
    """(DESIGN_SWEEP_CHORD) a profile surface of sweep.py: a profile curve moved along a line, round or along an axis"""
    from .sweep import SweptSurface
    return isinstance(prim, SweptSurface)


class Region:
    __slots__ = ("prim", "faces", "sense", "weak", "facet", "parts", "cut", "pooled")

    def __init__(self, prim, faces, sense, weak=False):
        self.prim = prim
        self.faces = faces
        self.sense = sense
        self.weak = weak
        self.facet = False
        # a freeform cell made from weak flat faces: those regions (see _make_freeform); a pooled surface: the
        # pieces it was made from, which it goes back to if its face doesn't build (_pool_pieces, _unpool)
        self.parts = None
        self.pooled = False
        # one turn of a surface winding several (split_turns): the direction from
        # its axis of the meridian it was cut at, where its seam goes
        self.cut = None

    @property
    def kind(self):
        return self.prim.kind


def _round_radius(prim, p):
    """The tightest circle of a round through p: its turn about the axis or, on a torus, its own."""
    if prim.kind in ("cylinder", "sphere"):
        return float(prim.r)
    if prim.kind == "cone":
        rel = p - prim.apex
    elif prim.kind == "torus":
        rel = p - prim.c
    else:
        return None
    rho = float(np.linalg.norm(rel - (rel @ prim.d) * prim.d))
    return min(rho, float(prim.r)) if prim.kind == "torus" else rho


class Segmenter:
    def __init__(self, V, F, topo, tol, report=NULL, normal_deg=25.0, smooth_deg=50.0, extent_deg=50.0):
        self.V = V
        self.F = F
        self.topo = topo
        self.tol = tol
        self.report = report
        self.fn, self.fa = face_normals_areas(V, F)
        nf = len(F)
        t = topo.twin.reshape(nf, 3)
        self.nb = np.where(t >= 0, t // 3, -1)
        self.ext = float(np.linalg.norm(V.max(0) - V.min(0)))
        self.cos_n = np.cos(np.radians(normal_deg))
        self.cos_smooth = np.cos(np.radians(smooth_deg))
        self.cos_extent = np.cos(np.radians(extent_deg))
        self.tiny = self.fa < 1e-10 * self.ext ** 2
        # needle triangles: thinner than the tolerance, so their normal says
        # little about the surface they belong to
        T = V[F]
        lmax = np.linalg.norm(T - np.roll(T, -1, axis=1), axis=2).max(1)
        self.needle = 2.0 * self.fa < 0.5 * tol * np.maximum(lmax, 1e-30)
        self.deflection, defl_hi, turn = self._estimate_deflection()
        # surfaces must also follow the mesh between its vertices, within the
        # mesh's own tessellation coarseness
        self.tol_mid = max(3.0 * tol, 5.0 * self.deflection, 2.0 * defl_hi)
        # An exporter limits each chord by its sag, by how far the normal turns along it, or both, so a chord of a
        # real round keeps one of them ordinary for the mesh: a big radius has a big sag and an ordinary turn, a tiny
        # fillet a big turn and an ordinary sag. Past the ordinary sag, a chord must have an ordinary turn. The high
        # sag above comes from very few edges where it stands far above the typical one (on 30 of 449 meshes, over 10
        # times; often 8 to 16 chords turning 31 degrees on meshes whose chords turn 5 to 10), and on xlcd-cover it let
        # a designed octagon pass for a cylinder, 0.45 mm off its sides, at 115 times the typical sag.
        self.tol_sag = max(3.0 * tol, 5.0 * self.deflection)
        self.cos_chord = np.cos(min(CHORD_TURN_K * turn, np.pi)) if turn > 0 else -1.0
        # A scan's noise tilts thin triangles: one 0.03 mm high on a mesh with
        # 0.01 mm of noise points anywhere within about 40 degrees, so judged
        # by its direction it fits no surface, and a scanned flat face fell
        # apart into thousands of pieces (a plate with five holes: 38,830
        # faces). Measured, noise tilts a triangle of height h by about
        # atan(3.4 noise / h); where that exceeds the angle surfaces are
        # matched by, only the triangle's position counts. On such a mesh
        # flat faces are also fitted again as they grow (a small seed's own
        # plane is tilted by the noise). Clean meshes have no noise: none of
        # this applies to them.
        from .fidelity import mesh_noise

        self.noise = mesh_noise(V, F)
        h = 2.0 * self.fa / np.maximum(lmax, 1e-30)
        noisy = h < 3.4 * self.noise / np.tan(np.radians(normal_deg))
        self.scan = self.noise > 0.5 * tol or self.fa[noisy].sum() > 0.005 * max(self.fa.sum(), 1e-30)
        # A scanner's noise leaves no two triangles exactly in one plane (4 scans: at most 7% of
        # their area), and a CAD export's flat faces are nearly all of it (129 parts: at least 46%,
        # most over 80%). Its thin triangles aren't noise: taken for a scan by its needles, Rak
        # N-USB let a 2-triangle V-groove along a wall's foot, facing away from it, into the wall,
        # and the wall's outline folded over itself along 32 mm (2026-11-02). Measured here, on the
        # mesh, as CLAUDE.md asks of a mesh's kind.
        if self.scan:
            grp, _ = planar_regions(V, F, topo, self.fn, self.fa, max(min(tol * 0.05, 2e-6 * self.ext), 1e-9))
            self.scan = float(self.fa[np.bincount(grp)[grp] >= 2].sum()) < SCAN_COPLANAR * float(self.fa.sum())
        # triangles whose direction says nothing: tiny ones, and on a scan
        # the ones thin enough for the noise to tilt
        self.unsure = self.tiny | noisy if self.scan else self.tiny
        # the direction each triangle must agree with a surface's within: a thin
        # one on a scan can be tilted by noise as measured above, so it may
        # disagree by that much more, but not by more (tiny ones by anything).
        # Taken as no limit at all, the thin triangles of a blind hole's floor,
        # every corner on the hole's rim, joined its wall on a CAD mesh taken for
        # a scan by its slivers (Rak Uni-USB: 34 of them, at 90 degrees to it),
        # and the wall's border cut 51 degrees of the rim straight across, 0.17
        # mm inside it
        tilt = np.arctan(3.4 * self.noise / np.maximum(h, 1e-30))
        self.cos_ok = np.where(self.tiny, -1.0, np.where(
            self.unsure, np.cos(np.minimum(np.pi, np.radians(normal_deg) + tilt)), self.cos_n))
        self.refit_planes = self.scan
        self.label = -np.ones(nf, dtype=np.int64)
        self._stamp = np.zeros(nf, dtype=np.int64)
        self._stamp_id = 0
        self.regions = []
        self._axes, self._axes_n = [], -1

    # --- helpers --------------------------------------------------------
    def _estimate_deflection(self):
        """The chordal deflection the mesh was tessellated with (see
        fidelity.chord_stats): (typical, high, the turn of an ordinary chord)."""
        from .fidelity import chord_stats

        twin = self.topo.twin
        h = np.nonzero(twin >= 0)[0]
        t = twin[h]
        m = h < t
        h, t = h[m], t[m]
        L = np.linalg.norm(self.V[self.topo.he_to[h]] - self.V[self.topo.he_from[h]], axis=1)
        return chord_stats(self.fn, self.fa, h // 3, t // 3, L, tiny=self.tiny)

    def _new_stamp(self):
        self._stamp_id += 1
        return self._stamp_id

    def face_error(self, prim, sense, faces):
        """(max vertex distance, cosine to primitive normal) for faces.

        A triangle whose corners lie on the surface can still be a poor match
        if it spans a large piece of it (e.g. a chamfer whose corners happen
        to lie on a sphere). Such triangles get cosine -1 (rejected): the
        surface normals at its corners must agree within ``extent_deg``.
        """
        P = self.V[self.F[faces]]
        flat = P.reshape(-1, 3)
        d3 = prim.distance(flat).reshape(-1, 3)
        d = d3.max(1)
        # (a designed plane takes only what lies on it: see _process_seed)
        near = getattr(prim, "on_design", None)
        if near is not None:
            d = np.where(d <= near, d, np.inf)
        nrm = prim.normal(P.mean(1)) * sense
        cs = (self.fn[faces] * nrm).sum(1)
        lim = self._corner_limit(prim)       # measurement switch, see _corner_limit
        if prim.kind == "plane" and near is None and lim is not None:
            d = np.where(d <= lim, d, np.inf)
        if prim.kind != "plane":
            M = np.concatenate([(P[:, 0] + P[:, 1]) / 2, (P[:, 1] + P[:, 2]) / 2, (P[:, 2] + P[:, 0]) / 2])
            dm = prim.distance(M).reshape(3, -1)
            nv = prim.normal(flat).reshape(-1, 3, 3)
            c01 = (nv[:, 0] * nv[:, 1]).sum(1)
            c12 = (nv[:, 1] * nv[:, 2]).sum(1)
            c20 = (nv[:, 2] * nv[:, 0]).sum(1)
            # a mid-edge miss beyond the tessellation coarseness disqualifies, and so does one
            # past the ordinary sag on a chord that also turns further than an ordinary one
            odd = (dm > self.tol_sag) & (np.stack([c01, c12, c20]) < self.cos_chord)
            # Patch 118 (DESIGN_SPAN_SINGLE=1). Onshape meshes a small hole or rounded edge with five or six corners
            # a turn, at scattered angles and heights: every corner lies on the designer's surface (to 1e-5 mm, ABC
            # 00004113's 4 mm holes), each triangle is a plane of its own, and most span 50 to 90 degrees of the
            # surface, so the span and middle tests below turned them all away and the hole became flat pieces. A
            # chord's middle stands off a round by what its turn makes it, so on a surface the corners state the two
            # tests ask one thing: is this a flat face of the design whose corners happen to lie on the round (a hex
            # socket's sides, a flat on a shaft, a chamfer on a ball)? Such a face is flat with a neighbour. A triangle
            # flat with none is the mesher's chord, and is taken when its corners lie on the surface.
            lone = None
            if (_SPAN_SINGLE and prim.kind in CHORD_KINDS and (lim is not None or getattr(self, "_gathering", False))
                    and getattr(self, "lone", None) is not None):
                lone = self.lone[faces]
                if _CHORD_STRIP:
                    strip, cap = _chord_strip(self, prim, faces, bound=True)
                    # (a strip's chord stands off the round by no more than its sag across the strip, plus tol)
                    strip &= dm.max(0) <= cap + self.tol
                    lone = lone | strip
            mid_ok = (dm.max(0) <= self.tol_mid) & ~odd.any(0)
            d = np.where(mid_ok if lone is None else mid_ok | lone, d, np.inf)
            # measurement switch, exact-joins step (2026-11-11), not for merging: on a mesh whose corners state its
            # surfaces, a simple curved surface takes only triangles whose corners lie on it, as a drawn plane does
            if lim is not None and prim.kind in CHORD_KINDS:
                # (EFF_SOLVE_ONCE: the exact test reads the corners' distances measured above, not the same again)
                d = np.where(self._stated_d(prim, faces, lim, d3 if _SOLVE_ONCE else None) <= lim, d, np.inf)
            span_ok = np.minimum(np.minimum(c01, c12), c20) >= self.cos_extent
            if lone is not None:
                span_ok |= lone
            cs = np.where(span_ok, cs, -1.0)
        return d, cs

    def _why_not(self, prim, sense, faces):
        """Trace only: how many of the faces each of face_error's tests turns away, and the limits."""
        P = self.V[self.F[faces]]
        flat = P.reshape(-1, 3)
        d = prim.distance(flat).reshape(-1, 3).max(1)
        cs = (self.fn[faces] * prim.normal(P.mean(1)) * sense).sum(1)
        out = [f"{len(faces)} tris, {int(self.lone[faces].sum()) if getattr(self, 'lone', None) is not None else -1} lone; corners over tol {int((d > self.tol).sum())}; facing past the limit {int((cs < self.cos_ok[faces]).sum())} (worst {np.degrees(np.arccos(np.clip(cs.min(), -1, 1))):.0f} deg, limit {np.degrees(np.arccos(np.clip(self.cos_ok[faces].min(), -1, 1))):.0f})"]
        if prim.kind != "plane":
            M = np.concatenate([(P[:, 0] + P[:, 1]) / 2, (P[:, 1] + P[:, 2]) / 2, (P[:, 2] + P[:, 0]) / 2])
            dm = prim.distance(M).reshape(3, -1)
            nv = prim.normal(flat).reshape(-1, 3, 3)
            c = np.stack([(nv[:, 0] * nv[:, 1]).sum(1), (nv[:, 1] * nv[:, 2]).sum(1), (nv[:, 2] * nv[:, 0]).sum(1)])
            odd = (dm > self.tol_sag) & (c < self.cos_chord)
            out.append(f"middles over tol_mid {self.tol_mid:.3f}: {int((dm.max(0) > self.tol_mid).sum())} (worst {dm.max():.3f}); over tol_sag {self.tol_sag:.3f} with a turn past {np.degrees(np.arccos(np.clip(self.cos_chord, -1, 1))):.0f} deg: {int(odd.any(0).sum())}; "
                       f"spanning past {np.degrees(np.arccos(self.cos_extent)):.0f} deg: {int((c.min(0) < self.cos_extent).sum())} (widest {np.degrees(np.arccos(np.clip(c.min(), -1, 1))):.0f} deg); deflection {self.deflection:.4f}, tol {self.tol:.4f}")
        return "; ".join(out)

    def midpoint_dev(self, prim, faces):
        """Area weighted mean distance of triangle edge midpoints and
        centroids: how well the surface matches the mesh *between* its
        vertices (a torus can hit both ends of a long straight strip)."""
        T = self.V[self.F[faces]]
        M = np.concatenate([(T[:, 0] + T[:, 1]) / 2, (T[:, 1] + T[:, 2]) / 2, (T[:, 2] + T[:, 0]) / 2, T.mean(1)])
        d = prim.distance(M).reshape(4, -1).max(0)
        w = self.fa[faces]
        return float((d * w).sum() / max(w.sum(), 1e-30))

    def _loose_corners(self, sf_lab):
        """Design-intent prototype. Per vertex: is it loosely stated? A corner where two different curved surfaces
        meet at a crease lies on a cut curve that has no formula, and a CAD program places it only to its own curve
        tolerance. Curved here: a triangle not in a flat face (an exactly flat group of two or more triangles that
        isn't a thin strip). Two curved triangles are of one surface when joined through edges turning less than
        10 degrees (a threshold, not a principle; 25 missed half the roller's flank-to-groove cut, 5 cost x-end-idler: two surfaces crossing more shallowly are missed, and a surface
        meshed more coarsely than a 14-sided round reads as loose everywhere)."""
        from scipy import sparse
        from scipy.sparse.csgraph import connected_components
        nf = len(self.F)
        rows = np.repeat(np.arange(nf), 3)
        cols = self.nb.reshape(-1)
        m = cols >= 0
        m[m] = (self.fn[rows[m]] * self.fn[cols[m]]).sum(1) >= np.cos(np.radians(float(_os.environ.get("DESIGN_LOOSE_CREASE", "10"))))
        _, comp = connected_components(sparse.coo_matrix((np.ones(int(m.sum()), np.int8), (rows[m], cols[m])), shape=(nf, nf)), directed=False)
        # (a smooth patch that is a single exactly flat group is a flat face; every other patch is curved)
        pg = np.unique(np.c_[comp, sf_lab], axis=0)
        curved_patch = np.bincount(pg[:, 0], minlength=int(comp.max()) + 1) >= 2
        flat = ~curved_patch[comp]
        cf = np.nonzero(~flat)[0]
        vv = self.F[cf].reshape(-1)
        cc = np.repeat(comp[cf], 3)
        pairs = np.unique(np.c_[vv, cc], axis=0)
        loose = np.bincount(pairs[:, 0], minlength=len(self.V)) >= 2
        self._dbg_flat, self._dbg_comp = flat, comp
        return loose

    def _loose_measured(self):
        """Design-intent prototype. Does this mesh state the corners where two curved surfaces cross less exactly
        than the rest? Each curved surface of ours with enough of both kinds is solved on all its corners. If one
        surface holds them all to the exact limit, none of them is loose. If not, and its other corners lie on it,
        the crossing corners that don't are counted. Returns (crossing corners measured, of them off)."""
        lim = self.exact_lim
        lv = self.loose_v
        seen = off = 0
        for reg in self.regions:
            prim = reg.prim
            if (not _locked(prim) or hasattr(prim, "geom") or prim.kind not in CHORD_KINDS or prim.kind == "plane"
                    or not hasattr(type(prim), "fit") or len(reg.faces) < 8):
                continue
            faces = np.asarray(reg.faces, dtype=np.int64)
            vid = np.unique(self.F[faces])
            cand = lv[vid]
            if int(cand.sum()) < 4 or int((~cand).sum()) < 8:
                continue
            p2 = prim
            if float(np.abs(prim.distance(self.V[vid])).max()) > lim:
                P, N, ok, W = self.region_points(faces, True)
                if int(ok.sum()) < 8:
                    continue
                p2 = self._solve_tight(prim, P[ok], N[ok], W[ok])
            if float(np.mean(np.abs(p2.distance(self.V[vid[~cand]])) <= lim)) < 0.9:
                continue        # (the surface isn't solved, so it can't say anything about its crossing corners)
            dc = np.abs(p2.distance(self.V[vid[cand]]))
            if _os.environ.get("DESIGN_AUDIT_TRACE"):
                print(f"LOOSETRACE {prim.kind} {len(faces)} tris: crossing corners {len(dc)}, off {int((dc > lim).sum())}; "
                      f"p50 {float(np.median(dc)):.1e} p90 {float(np.percentile(dc, 90)):.1e} max {float(dc.max()):.1e}; "
                      f"limit {lim:.1e}, mesh tolerance {self.tol_mid:.1e}", flush=True)
            seen += len(dc)
            off += int((dc > lim).sum())
        return seen, off

    def _loose_for(self, prim=None):
        """The corners that count as loosely stated: the mesh's crossing corners when the mesh as a whole places
        them loosely, or when this surface's own corners showed it does (prim.loose_x, _crossings_loose). With no
        surface given: only the mesh-wide answer."""
        lv = getattr(self, "loose_v", None)
        if lv is None and prim is not None and getattr(prim, "loose_x", False):
            lv = getattr(self, "loose_cand", None)
        return lv

    def _crossings_loose(self, prim, faces):
        """Whether this surface's crossing corners are placed loosely, by its own corners: the ordinary ones reach
        far enough to fix it, nine in ten of them lie on it within the exact limit, and a crossing corner doesn't.
        Returns False, or how far (mm) such a corner may stand off it."""
        lc = getattr(self, "loose_cand", None)
        if lc is None or getattr(self, "loose_v", None) is not None or prim.kind == "plane":
            return False
        vid = self._corners(faces)
        c = lc[vid]
        if not c.any() or int((~c).sum()) < 8:
            return False
        dv = np.abs(prim.distance(self.V[vid]))
        lim = self.exact_lim
        if not (dv[c] > lim).any() or float(np.mean(dv[~c] <= lim)) < 0.9:
            return False
        if not self._reach(self.V[vid[~c]], self.V[vid]):
            return False
        # (how loosely: twice the worst crossing corner of the triangles an ordinary corner anchors on the surface)
        tc = lc[self.F[faces]]
        dt = np.abs(prim.distance(self.V[self.F[faces]].reshape(-1, 3))).reshape(-1, 3)
        anchored = (~tc).any(1) & (np.where(tc, 0.0, dt).max(1) <= lim)
        if not anchored.any():
            return False
        worst = float(np.where(tc, dt, 0.0)[anchored].max())
        return min(2.0 * worst, self.tol_mid) if worst > lim else False

    def _corners(self, faces):
        """The mesh corners of these triangles, in order (np.unique(self.F[faces])). With EFF_SOLVE_ONCE the answer is
        kept for the same array of triangles while one seed is solved (_decide_seed, _claim_solves): the claim's solve
        asked for the corners of one gathered set up to five times, a sort each (third efficiency review, finding 7)."""
        memo = self.__dict__.get("_corner_memo")
        if memo is not None:
            hit = memo.get(id(faces))
            if hit is not None and hit[0] is faces:
                return hit[1]
        vid = np.unique(self.F[faces])
        if memo is not None:
            self._corners_keep(faces, vid)
        return vid

    def _corners_keep(self, faces, vid):
        memo = self._corner_memo
        if len(memo) >= 32:
            memo.pop(next(iter(memo)))
        memo[id(faces)] = (faces, vid)      # (the array is held, so its id stays its own)

    def _stated_d(self, prim, faces, lim, d3=None):
        """Design-intent prototype. Per triangle, how far its corners stand off the surface as the exact test reads
        them: a loosely stated corner (_loose_corners) counts scaled, so that the mesh's own tolerance for it
        (tol_mid) reads as the exact limit."""
        dc = np.abs(d3) if d3 is not None else np.abs(prim.distance(self.V[self.F[faces]].reshape(-1, 3))).reshape(-1, 3)
        lv = self._loose_for(prim)
        if lv is None:
            return dc.max(1)
        lx = getattr(prim, "loose_x", False)
        if getattr(self, "loose_v", None) is None and lx:
            # (this surface's own crossings: loose by what its own corners showed)
            return np.where(lv[self.F[faces]], dc * (lim / max(float(lx), lim)), dc).max(1)
        return np.where(lv[self.F[faces]], dc * (lim / max(self.tol_mid, lim)), dc).max(1)

    def _corner_limit(self, prim):
        """Measurement switches, not for merging. How close (mm) a triangle's corners must lie to a simple surface for
        it to take the triangle, or None for the tolerance as before. DESIGN_TIERS=1: a tier 1 surface (prim.exact)
        always, and every simple surface while tier 1 is being claimed (_strict). Without it, DESIGN_CORNER_LIMIT
        holds every simple surface to that limit (the first prototype)."""
        if hasattr(prim, "geom") or prim.kind not in CHORD_KINDS:
            return None
        ex = getattr(prim, "exact", None)
        if ex is not None:
            return ex
        if getattr(self, "_strict", False):
            return self.exact_lim
        if getattr(self, "tiers", False):
            return None
        lim = _os.environ.get("DESIGN_CORNER_LIMIT")
        return float(lim) if lim else None

    def _stated_accuracy(self, sf_lab):
        """How closely this mesh's corners state its surfaces (mm): four times how far the corners of its exactly
        flat groups of four or more triangles stand off their own best plane (the 90th percentile of the groups'
        worst), and no less than a float32 file's rounding at the part's size."""
        counts = np.bincount(sf_lab)
        big = np.nonzero(counts >= 4)[0]
        order = np.argsort(sf_lab, kind="stable")
        starts = np.r_[0, np.cumsum(counts)]
        worst = []
        for g in big[np.argsort(-counts[big], kind="stable")][:400]:
            gf = order[starts[g]:starts[g + 1]]
            if self._strip_like(gf):
                continue        # (a chord's strip on a round: flat only to the grouping's limit)
            P = self.V[np.unique(self.F[gf])]
            c = P - P.mean(0)
            n = np.linalg.svd(c, full_matrices=False)[2][2]
            worst.append(float(np.abs(c @ n).max()))
        rounding = 4.0 * float(np.spacing(np.float32(np.abs(self.V).max())))
        # (the lower quartile: the upper part of the groups is gently curved faces, flat only to the grouping's limit)
        pct_ = float(_os.environ.get("DESIGN_ACC_PCT", "25"))
        seen = 4.0 * float(np.percentile(worst, pct_)) if worst else 0.0
        self.accuracy_seen = (float(np.percentile(worst, pct_)) if worst else None, rounding / 4.0)
        return float(min(max(seen, rounding, 2e-5), 0.1 * self.tol))

    def _claim_locked(self):
        """Tier 1 among the surfaces stl2curves found: one whose corners state it keeps only the triangles on it."""
        lim = self.exact_lim
        n = 0
        if _os.environ.get("DESIGN_LOCK_POOL", "1") == "1":
            pooled = self._pool_locked(lim)
            if pooled:
                self.report.log(f"TIER1 {pooled[0]} of our surfaces, pieces of {pooled[1]} surface(s), solved together on all their corners")
        for reg in self.regions:
            prim = reg.prim
            if not _locked(prim) or hasattr(prim, "geom") or prim.kind not in CHORD_KINDS or len(reg.faces) < 4:
                continue
            faces = np.asarray(reg.faces, dtype=np.int64)
            if not getattr(prim, "loose_x", False):
                lx_ = self._crossings_loose(prim, faces)
                if lx_:
                    prim.loose_x = lx_
            d = self._stated_d(prim, faces, lim)
            keep = d <= lim
            # (asked of the corners as they are: an allowance for loose crossings must not hide the misfit that
            # calls for the solve)
            raw_n = int((np.abs(prim.distance(self.V[self.F[faces]].reshape(-1, 3))).reshape(-1, 3).max(1) <= lim).sum())
            if raw_n < len(faces) and hasattr(type(prim), "fit") and _os.environ.get("DESIGN_LOCK_SOLVE", "1") == "1":
                P_, N_, ok_, W_ = self.region_points(faces, True)
                st_ = ok_ & ~self.loose_v[np.unique(self.F[faces])] if getattr(self, "loose_v", None) is not None else ok_
                if self._reach(P_[st_], P_[ok_]):
                    ok_ = st_
                P_, N_, W_ = P_[ok_], N_[ok_], W_[ok_]
                p2 = prim
                thr = 2.0 * self.tol
                while thr > lim:
                    thr = max(0.25 * thr, lim)
                    inl = p2.distance(P_) <= thr
                    if inl.sum() < 8:
                        break
                    try:
                        p3 = type(prim).fit(P_[inl], N_[inl], ext=self.ext, W=W_[inl])
                    except Exception as fault:
                        faults.caught(fault)
                        break
                    if p3 is None or p3.degenerate(self.ext):
                        break
                    p2 = p3
                if p2 is not prim:
                    p2.loose_x = self._crossings_loose(p2, faces)
                d2 = self._stated_d(p2, faces, lim)
                raw2_n = int((np.abs(p2.distance(self.V[self.F[faces]].reshape(-1, 3))).reshape(-1, 3).max(1) <= lim).sum())
                if p2 is not prim and (int((d2 <= lim).sum()) > int(keep.sum())
                                       or (int((d2 <= lim).sum()) == int(keep.sum()) and raw2_n > raw_n)):
                    for k_, v_ in prim.__dict__.items():
                        if k_ not in p2.__dict__:
                            setattr(p2, k_, v_)
                    p2.locked = True
                    if self._trace_hit(faces):
                        print(f"SEEDTRACE locked {prim.kind} solved on its corners: within the limit {int(keep.sum())} -> {int((d2 <= lim).sum())} of {len(faces)}; worst {float(d.max()):.1e} -> {float(d2.max()):.1e}", flush=True)
                    # (adopted only if the feature is then claimed: a surface moved to where more of its corners agree,
                    # on a feature that stays ours as it came, changed xlcd-cover's faces for nothing)
                    if (int((d2 <= lim).sum()) >= max(4, float(_os.environ.get("DESIGN_LOCK_SHARE", "0.9")) * len(faces))
                            and self._over_determined(p2, faces[d2 <= lim])):
                        reg.prim = prim = p2
                        d, keep = d2, d2 <= lim
            if self._trace_hit(faces) and getattr(self, "loose_v", None) is not None:
                vid_ = np.unique(self.F[faces])
                dv_ = np.abs(prim.distance(self.V[vid_]))
                inreg_ = np.zeros(len(self.F), dtype=bool)
                inreg_[faces] = True
                offv = vid_[dv_ > lim]
                info = {}
                for v_ in offv[:400].tolist():
                    ot = np.nonzero((self.F == v_).any(1) & ~inreg_)[0]
                    key = (bool(self.loose_v[v_]), len(ot), int(self._dbg_flat[ot].sum()), len(np.unique(self._dbg_comp[ot][~self._dbg_flat[ot]])),
                           len(np.unique(self._dbg_comp[np.nonzero((self.F == v_).any(1) & inreg_)[0]])))
                    info[key] = info.get(key, 0) + 1
                print(f"SEEDTRACE    corners {len(vid_)}, loose {int(self.loose_v[vid_].sum())}, off the surface {len(offv)}; of those (loose, outside tris, of them flat, curved surfaces outside, curved surfaces inside): {info}", flush=True)
            if self._trace_hit(faces):
                print(f"SEEDTRACE locked {prim.kind} ({type(prim).__name__}, {prim.describe() if hasattr(prim, 'describe') else ''}): {len(faces)} tris, {int(self._trace_on[faces].sum())} traced; "
                      f"corners off: median {float(np.median(d)):.1e} p90 {float(np.percentile(d, 90)):.1e} max {float(d.max()):.1e}; within the limit {lim:.1e}: {int(keep.sum())}", flush=True)
            if _os.environ.get("DESIGN_AUDIT_TRACE") and len(faces) >= 30:
                dr_ = np.abs(prim.distance(self.V[self.F[faces]].reshape(-1, 3))).reshape(-1, 3)
                lv_ = self.loose_v[self.F[faces]] if getattr(self, "loose_v", None) is not None else np.zeros_like(dr_, dtype=bool)
                print(f"LOCKTRACE {prim.kind}: {len(faces)} tris, within the limit {int(keep.sum())}; strong corners off: p50 {float(np.median(dr_[~lv_])) if (~lv_).any() else -1:.1e} "
                      f"p90 {float(np.percentile(dr_[~lv_], 90)) if (~lv_).any() else -1:.1e} max {float(dr_[~lv_].max()) if (~lv_).any() else -1:.1e}; loose corners {int(lv_.sum())} of {lv_.size}, max {float(dr_[lv_].max()) if lv_.any() else -1:.1e}; "
                      f"limit {lim:.1e}; over-determined {self._over_determined(prim, faces[keep]) if keep.sum() >= 4 else None}, fades {self._fades_out(prim, faces[keep]) if keep.sum() >= 4 and prim.kind != 'plane' else None}", flush=True)
            if int(keep.sum()) < max(4, float(_os.environ.get("DESIGN_LOCK_SHARE", "0.9")) * len(faces)) or not self._over_determined(prim, faces[keep]):
                continue
            prim.exact = lim
            self.label[faces[~keep]] = -1
            reg.faces = faces[keep]
            n += 1
        return n

    def _reach(self, S, A):
        """Whether the points S reach far enough over the extent of all the points A to fix a surface through them.
        Points placed to the mesh's accuracy e, reaching a share s of the extent, fix the surface at the far border
        to about e / s; that must stay within the mesh's tolerance, which is what a loosely stated corner is allowed.
        One ring of a cylinder reaches nothing along the axis, and any cylinder, cone or sphere passes through it."""
        if len(S) < 8:
            return False
        c0 = A.mean(0)
        ax = np.linalg.svd(A - c0, full_matrices=False)[2]
        ea = np.ptp((A - c0) @ ax.T, axis=0)
        es = np.ptp((S - c0) @ ax.T, axis=0)
        real = ea > max(self.exact_lim, 1e-6 * float(ea.max()))
        return bool((es[real] >= ea[real] * min(1.0, self.exact_lim / max(self.tol_mid, self.exact_lim))).all())

    def _strong_points(self, faces):
        """(points, normals, weights) of the faces' corners, the loosely stated ones left out when the others reach
        far enough to fix the surface (_reach)."""
        P, N, ok, W = self.region_points(faces, True)
        lv = getattr(self, "loose_v", None)
        if lv is not None:
            st = ok & ~lv[np.unique(self.F[faces])]
            if self._reach(P[st], P[ok]):
                ok = st
        return P[ok], N[ok], W[ok]

    def _solve_tight(self, prim, P, N, W):
        """The surface fitted again to the points that agree with it, at a limit tightened by four each round from
        twice the tolerance down to the exact limit. With fewer than eight left the last good fit stands."""
        lim = self.exact_lim
        thr = 2.0 * self.tol
        while thr > lim:
            thr = max(0.25 * thr, lim)
            inl = prim.distance(P) <= thr
            if inl.sum() < 8:
                break
            try:
                p2 = type(prim).fit(P[inl], N[inl], ext=self.ext, W=W[inl])
            except Exception as fault:
                faults.caught(fault)
                break
            if p2 is None or p2.degenerate(self.ext):
                break
            prim = p2
        return prim

    def _pool_locked(self, lim):
        """Design-intent prototype. Features of ours of one curved kind that roughly agree (each within the mesh's
        tolerance of the other's corners, by the median) are solved together; the joint surface replaces the separate
        ones when it holds more of their triangles exactly. Returns (features joined, surfaces) or None."""
        trace = _os.environ.get("DESIGN_AUDIT_TRACE")
        groups = {}
        for reg in self.regions:
            prim = reg.prim
            if (_locked(prim) and not hasattr(prim, "geom") and prim.kind in CHORD_KINDS and prim.kind != "plane"
                    and len(reg.faces) >= 4 and hasattr(type(prim), "fit")):
                groups.setdefault(prim.kind, []).append(reg)
        joined = surfaces = 0
        for kind, regs in groups.items():
            regs = sorted(regs, key=lambda r: -len(r.faces))
            pts = {id(r): self._strong_points(np.asarray(r.faces, dtype=np.int64)) for r in regs}
            used = set()
            for i, ri in enumerate(regs):
                if id(ri) in used:
                    continue
                members = [ri]
                for rj in regs[i + 1:]:
                    if id(rj) in used or rj.prim is ri.prim:
                        continue
                    if (float(np.median(ri.prim.distance(pts[id(rj)][0]))) <= self.tol_mid
                            and float(np.median(rj.prim.distance(pts[id(ri)][0]))) <= self.tol_mid):
                        members.append(rj)
                if len(members) < 2:
                    continue
                P = np.concatenate([pts[id(m)][0] for m in members])
                N = np.concatenate([pts[id(m)][1] for m in members])
                W = np.concatenate([pts[id(m)][2] for m in members])
                p2 = self._solve_tight(ri.prim, P, N, W)
                if p2 is ri.prim:
                    continue
                fm = [np.asarray(m.faces, dtype=np.int64) for m in members]
                p2.loose_x = self._crossings_loose(p2, np.concatenate(fm))
                new = [int((self._stated_d(p2, f, lim) <= lim).sum()) for f in fm]
                old = [int((self._stated_d(m.prim, f, lim) <= lim).sum()) for m, f in zip(members, fm)]
                take = [k for k in range(len(members)) if new[k] >= old[k] and new[k] >= 0.5 * len(fm[k])]
                if trace:
                    print(f"POOLTRACE {kind}: {len(members)} pieces, {sum(len(f) for f in fm)} tris; exact triangles separately {sum(old)}, together {sum(new)}; "
                          f"{len(take)} pieces take the joint surface ({p2.describe()})", flush=True)
                if len(take) < 2:
                    continue
                for k_, v_ in ri.prim.__dict__.items():
                    if k_ not in p2.__dict__:
                        setattr(p2, k_, v_)
                p2.locked = True
                for k in take:
                    members[k].prim = p2
                    used.add(id(members[k]))
                joined += len(take)
                surfaces += 1
        return (joined, surfaces) if joined else None

    def _over_determined(self, prim, faces):
        """Whether the mesh gives more than enough to fix this surface: a curved one at least TIER_STRIPS flat strips
        and TIER_CORNERS corners; a plane a flat group that isn't a chord's thin strip (or one found as drawn)."""
        faces = np.asarray(faces, dtype=np.int64)
        if prim.kind == "plane":
            if getattr(prim, "on_design", None) is not None:
                return True
            return len(faces) >= 2 and not self._strip_like(faces)
        corners = len(np.unique(self.F[faces]))
        if _SPAN_SINGLE and corners < _FREEDOMS.get(prim.kind, 7) + TIER_SPARE:
            # (patch 118: a surface is stated only when corners it didn't need also lie on it. The strips test above
            # meant that, but a triangle flat with no neighbour is a strip of its own, so with such triangles taken
            # four of them in one band passed as four strips: a cone through six corners, which any six corners have.
            # Measured on the 213 easy ABC parts (abc/score/easy118h/truth.txt, 14,492 surfaces judged, each joined to
            # the designer's file): of the surfaces kept, all 338 with fewer than four corners to spare were not the
            # designer's (among them pieces of real cylinders solved 0.06 mm off from seven corners), and none of the
            # 85 that were his had fewer than four.)
            return False
        if _PROFILE_STATED and not self._profile_stated(prim, faces):
            return False
        return (len(np.unique(self.sf_lab[faces])) >= TIER_STRIPS
                and corners >= TIER_CORNERS and self._fades_out(prim, faces) <= TIER_FADE)

    def _profile_stated(self, prim, faces):
        """Whether a turned surface's corners state its profile, or else the middles of the edges joining one ring of
        corners to the next lie on it (DESIGN_PROFILE_STATED, see its note)."""
        from . import stated
        if prim.kind not in ("cylinder", "cone", "torus", "sphere"):
            return True
        vid = np.unique(self.F[faces])
        P = self.V[vid]
        if stated._profile_told(prim, P):
            return True
        if prim.kind == "sphere":
            d = getattr(prim, "axis", None)
            if d is None:
                return True
            c = prim.c
        else:
            d, c = prim.d, getattr(prim, "a", getattr(prim, "apex", getattr(prim, "c", None)))
        d = np.asarray(d, float) / np.linalg.norm(d)
        rel = P - np.asarray(c, float)
        h = rel @ d
        Q = np.c_[h, np.linalg.norm(rel - np.outer(h, d), axis=1)]
        # (the grid is a share of the profile's own extent, not of the surface's: a fillet torus round a big ring,
        # 1.1 x 2 mm of profile on a 118 mm surface, fell inside one step of a grid taken from the surface, 00001765)
        g = stated.PROFILE_GRID * float(np.linalg.norm(Q.max(0) - Q.min(0)))
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        from scipy.spatial import cKDTree
        pairs = cKDTree(Q).query_pairs(g, output_type="ndarray")
        n, ring = connected_components(coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(Q),) * 2),
                                       directed=False)
        # A profile sampled densely (corners all along it, not on a few rings) chains into one cluster, which counted
        # as one ring: on 00001765 all ten designer cones and tori, 856 to 11,013 corners, were refused (bundle5 gate,
        # 17 > 313 faces). A cluster spanning k grid steps of the profile states k + 1 points of it.
        lo = np.full((n, 2), np.inf)
        hi = np.full((n, 2), -np.inf)
        np.minimum.at(lo, ring, Q)
        np.maximum.at(hi, ring, Q)
        told = int(n + np.floor(np.hypot(*(hi - lo).T) / g).sum()) if g > 0 else n
        if told >= stated.PROFILE_NEED.get(prim.kind, 3):
            return True
        at = np.full(len(self.V), -1, dtype=np.int64)
        at[vid] = ring
        E = self.F[faces][:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2)
        E = E[at[E[:, 0]] != at[E[:, 1]]]
        # Only the rulings: an edge whose ends stand at nearly one angle round the axis. A diagonal across a quad sags
        # off even a true cylinder by about r*dtheta^2/8 (0.019 mm at r 5 mm and 10 degrees, against a limit near
        # 3e-4), so testing it would refuse every two-ring cylinder and cone. The angle allowed follows from the mesh's
        # own limit: an edge whose angular sag stays under half of exact_lim. Without a ruling, a cone or cylinder
        # stands, and a torus only as a fillet (below). MM_S2C_PS_LOG=1 prints each refusal and its reason.
        if len(E):
            R = self.V[E] - np.asarray(c, float)
            R = R - (R @ d)[..., None] * d
            rho = np.linalg.norm(R, axis=2)
            ok = (rho > 0).all(1)
            E, R, rho = E[ok], R[ok], rho[ok]
            cos = np.clip((R[:, 0] * R[:, 1]).sum(1) / (rho[:, 0] * rho[:, 1]), -1.0, 1.0)
            E = E[rho.max(1) * np.arccos(cos) ** 2 / 8.0 <= 0.5 * self.exact_lim]
        if len(E):
            M = self.V[E].mean(1)
            off = float(np.abs(prim.distance(M)).max())
            if off <= self.exact_lim:
                return True
            why = f"rulings off {off:.2e}"
        elif prim.kind in ("cylinder", "cone"):
            # (an edge at one angle round the axis lies on a cone or cylinder whenever its ends do, so having one only
            # says how the mesher split the band; with none, nothing tells against it: on 00007603 refusing a
            # 17-triangle cone so let a torus beside it fail to build, 27 > 66 faces)
            return True
        else:
            why = "no ruling"
        # A torus its rings only just determine is still the designer's when it is a fillet: tangent to what it
        # rounds. On test_false_fits' cylinder and cone the torus through their three rings met the flat ends at a
        # median 80 degrees; the three-ring fillets of ABC 00002800, 00003424 and 00005836 (r 0.381 = 0.015 in, r 1)
        # met theirs at 0.4 to 3.3. The allowance is the profile's own step between rings, so it follows the mesh.
        if prim.kind == "torus" and self._fillet_tangent(prim, faces, Q, ring, n):
            return True
        if _PS_LOG:
            print(f"PSREFUSE {prim.kind} {len(faces)} {why} (profile points {told})", flush=True)
        return False

    def _fillet_tangent(self, prim, faces, Q, ring, n):
        """Whether a torus region meets the triangles beside it tangentially, as a fillet does: the median angle between
        the torus's normal at each border edge's middle and the outside triangle's normal is within the largest step
        of the profile between two rings of corners (DESIGN_PROFILE_STATED)."""
        f = np.asarray(faces, dtype=np.int64)
        inside = np.zeros(len(self.F), dtype=bool)
        inside[f] = True
        t = np.repeat(f, 3)
        o = self.nb[f].reshape(-1)
        k = o >= 0
        t, o = t[k], o[k]
        k = ~inside[o]
        t, o = t[k], o[k]
        if not len(t):
            return False
        share = (self.F[t][:, :, None] == self.F[o][:, None, :]).any(2)
        mid = (self.V[self.F[t]] * share[..., None]).sum(1) / np.maximum(share.sum(1), 1)[:, None]
        nt = np.asarray(prim.normal(mid), float)
        no = self.fn[o] / np.maximum(np.linalg.norm(self.fn[o], axis=1), 1e-30)[:, None]
        cos = np.abs((nt * no).sum(1)) / np.maximum(np.linalg.norm(nt, axis=1), 1e-30)
        border = float(np.median(np.degrees(np.arccos(np.clip(cos, 0.0, 1.0)))))
        hq = np.bincount(ring, weights=Q[:, 0], minlength=n) / np.maximum(np.bincount(ring, minlength=n), 1)
        rq = np.bincount(ring, weights=Q[:, 1], minlength=n) / np.maximum(np.bincount(ring, minlength=n), 1)
        if n < 2:
            return False
        phi = np.sort(np.arctan2(hq, rq - prim.R))
        gaps = np.append(np.diff(phi), 2 * np.pi - (phi[-1] - phi[0]))
        step = float(np.degrees(np.sort(gaps)[-2]))   # (the largest gap is the arc the region doesn't cover)
        return border <= step

    def _fades_out(self, prim, faces):
        """The share of a curved region's outside neighbours that leave its surface only gradually: corners off it
        by more than the limit but no more than TIER_ZONE times it (or a quarter of the mesh's chord sag). A surface a
        designer drew ends at an edge, where the next triangles stand well off it; a torus or cylinder that merely
        fits a patch of a freeform surface ends where the fit runs out, and its neighbours are only just off it."""
        inside = np.zeros(len(self.F), dtype=bool)
        inside[faces] = True
        nb = self.nb[faces].reshape(-1)
        out = np.unique(nb[(nb >= 0) & ~inside[np.maximum(nb, 0)]])
        if not out.size:
            return 0.0
        e = np.abs(prim.distance(self.V[self.F[out]].reshape(-1, 3))).reshape(-1, 3).max(1)
        zone = max(TIER_ZONE * self.exact_lim, 0.25 * self.deflection)
        return float(((e > self.exact_lim) & (e <= zone)).mean())

    def _keep_tier_one(self):
        """After the claim pass: surfaces the mesh states and over-determines stay, exact from here on (they take only
        triangles whose corners lie on them, and are never fitted again); every other region is let go, to be
        segmented as before. Returns (surfaces kept, triangles kept)."""
        lim = self.exact_lim
        kept = tris = 0
        for reg in self.regions:
            prim = reg.prim
            if _locked(prim):
                continue
            faces = np.asarray(reg.faces, dtype=np.int64)
            ok = ((prim.kind == "plane" or not reg.weak) and not reg.facet and not hasattr(prim, "geom") and prim.kind in CHORD_KINDS
                  and len(faces) and self._over_determined(prim, faces)
                  and float(self._stated_d(prim, faces, lim).max()) <= lim)
            if not ok and _os.environ.get("DESIGN_TRACE_PTS") and len(faces) >= 20:
                print(f"SEEDTRACE let go at the end of the claim: {prim.kind} of {len(faces)} tris ({prim.describe() if hasattr(prim, 'describe') else ''}); weak {reg.weak}, facet {reg.facet}; "
                      f"strips {len(np.unique(self.sf_lab[faces]))}, corners {len(np.unique(self.F[faces]))}, "
                      f"fades {self._fades_out(prim, faces) if prim.kind != 'plane' else -1:.2f} (limit {TIER_FADE}); "
                      f"stated worst {float(self._stated_d(prim, faces, lim).max()):.1e} (limit {lim:.1e})", flush=True)
            if _os.environ.get("DESIGN_TIER_TRACE") and prim.kind != "plane" and len(faces):
                ln_ = getattr(self, "lone", None)
                print(f"TIERTRACE {'kept' if ok else 'let go'}: {prim.kind} {prim.describe() if hasattr(prim, 'describe') else ''}; {len(faces)} tris "
                      f"({int(ln_[faces].sum()) if ln_ is not None else -1} lone), {len(np.unique(self.F[faces]))} corners, area {float(self.fa[faces].sum()):.2f}, "
                      f"fades {self._fades_out(prim, faces):.2f}, worst corner {float(self._stated_d(prim, faces, lim).max()):.1e} (limit {lim:.1e})", flush=True)
            if _os.environ.get("DESIGN_TIER_DUMP") and prim.kind != "plane" and len(faces) and prim.kind in CHORD_KINDS and not hasattr(prim, "geom"):
                # (trace only: one line of JSON per curved surface the claim judged, for probes/tier_truth.py)
                import json as _json
                ln_ = getattr(self, "lone", None)
                cen_ = self.V[self.F[faces]].mean(1)
                with open(_os.environ["DESIGN_TIER_DUMP"], "a") as fh_:
                    fh_.write(_json.dumps({
                        "kept": bool(ok), "kind": prim.kind, "tris": int(len(faces)), "corners": int(len(np.unique(self.F[faces]))),
                        "lone": int(ln_[faces].sum()) if ln_ is not None else -1, "strips": int(len(np.unique(self.sf_lab[faces]))),
                        "area": float(self.fa[faces].sum()), "fades": float(self._fades_out(prim, faces)),
                        "worst": float(self._stated_d(prim, faces, lim).max()), "raw_worst": float(np.abs(prim.distance(self.V[np.unique(self.F[faces])])).max()),
                        "lim": float(lim), "weak": bool(reg.weak), "facet": bool(reg.facet),
                        "params": {k_: (np.asarray(v_, float).tolist() if not np.isscalar(v_) else float(v_)) for k_, v_ in prim.__dict__.items()
                                   if k_ in ("c", "a", "d", "r", "R", "apex", "alpha")},
                        "cen": cen_[:: max(1, len(cen_) // 9)][:9].tolist()}) + "\n")
            if ok:
                prim.exact = lim
                kept += 1
                tris += len(faces)
            else:
                self.label[faces] = -1
                reg.faces = faces[:0]
        self._drop_empty()
        self.tier1 = np.zeros(len(self.F), dtype=bool)
        for reg in self.regions:
            if getattr(reg.prim, "exact", None) is not None:
                self.tier1[np.asarray(reg.faces, dtype=np.int64)] = True
        return kept, tris

    def _sketch_first(self, sf_lab, along=0.05, sharp_deg=30.0, min_tris=6, zone=10.0, release=False):
        """Measurement prototype (2026-11-11), not for merging. The sketch before any curved surface is fitted. For
        each design direction (the file's axes, the normals of the biggest flat faces), the triangles standing nearly
        along it that aren't part of a flat face are gathered into smooth patches. A patch whose corners, seen along
        the direction, all fall on one curve is a piece of the designer's outline. The outline's points are put in
        order and sorted: four or more in a row on one circle are an arc only if the arc ends at the patch's end or
        the next point stands well off the circle (a fit that merely fades out is part of the curve); three or more
        in a row on a line are a line. Arcs and lines are left alone, to be found as cylinders and planes. Each run
        between them becomes one extruded surface, kept as it is from here on (locked). Triangles may be taken from
        cylinders and freeform patches stl2curves found, not from its other surfaces.
        Returns (surfaces made, triangles in them, arcs and lines left)."""
        from scipy import sparse
        from scipy.sparse.csgraph import connected_components

        from .sweep import Motion, fit_swept

        V, F, fn, fa, nb = self.V, self.F, self.fn, self.fa, self.nb
        nf = len(F)
        lim = self.exact_lim
        t_sketch = _time.perf_counter()
        n_patches = n_kept = n_ahead = 0
        ahead_ = []
        # (EFF_SKETCH_KEPT) A patch that comes to nothing (no surface, no run set aside) is looked at with nothing
        # read but the mesh, the direction and its own triangles: which triangles are taken is read only once a
        # surface is about to be made (`rec["read"]` below). The first segmentation, its rerun and the second one
        # gather mostly the same patches on the same mesh, and each analysed every one from scratch (00006231: 24 s,
        # then 12 s again). So what such a patch came to (its notes, the arcs and lines counted, the pieces it was
        # taken apart into) is kept by the mesh, the direction and the patch's triangles, and said again. Not with
        # the traces and dumps on, which print from inside the analysis.
        kept = None
        if _SKETCH_KEPT and not any(_os.environ.get(k_) for k_ in ("DESIGN_AUDIT_TRACE", "DESIGN_PROFILE_NOTES",
                                                                   "DESIGN_SKETCH_DUMP", "DESIGN_PROFILE_DUMP")):
            mk_ = self._sketch_key(sf_lab, (along, sharp_deg, min_tris, zone))
            kept = _SKETCH_KEEP.get(mk_)
            if kept is None:
                while len(_SKETCH_KEEP) >= 2:
                    _SKETCH_KEEP.pop(next(iter(_SKETCH_KEEP)))
                kept = _SKETCH_KEEP[mk_] = {}
        rec = {"key": None}
        curve_tol = 4.0 * lim       # the curve is fitted this tightly
        fit_tol = float(_os.environ.get("DESIGN_SKETCH_FIT", "12")) * lim      # (the curve is a smoothing spline: its own error, beside the corners')
        trace = _os.environ.get("DESIGN_AUDIT_TRACE")
        counts = np.bincount(sf_lab)
        order_sf = np.argsort(sf_lab, kind="stable")
        starts = np.r_[0, np.cumsum(counts)]
        garea = np.bincount(sf_lab, weights=fa)
        total = float(fa.sum())
        bigflat = np.zeros(nf, dtype=bool)
        dirs = [np.eye(3)[k] for k in range(3)]
        for g in np.argsort(-garea, kind="stable"):
            if counts[g] < 2:
                continue
            gf = order_sf[starts[g]:starts[g + 1]]
            if self._strip_like(gf):
                continue
            if garea[g] > 0.002 * total:
                bigflat[gf] = True
            if len(dirs) < 11 and garea[g] > 0.002 * total:
                d = fn[gf[int(np.argmax(fa[gf]))]]
                if all(abs(float(d @ e)) < 1.0 - 1e-9 for e in dirs):
                    dirs.append(d)
        if release:
            # (exact cylinders along a sketch direction go back into the pool: an arc of the outline is judged there)
            let_go = 0
            for r in self.regions:
                if _locked(r.prim) or r.prim.kind == "plane" or not len(r.faces):
                    continue
                rf_ = np.asarray(r.faces, dtype=np.int64)
                # (kept: a curved surface most of which stands across every sketch direction, a groove's torus or
                # a chamfer's cone; anything mostly along one of them is a piece of an outline until the sketch says)
                across = min(float(fa[rf_][np.abs(fn[rf_] @ e) < along].sum()) for e in dirs) / max(float(fa[rf_].sum()), 1e-30)
                if any(float(fa[rf_][np.abs(fn[rf_] @ e) < along].sum()) > 0.5 * float(fa[rf_].sum()) for e in dirs) or across < 0:
                    rf_ = np.asarray(r.faces, dtype=np.int64)
                    self.label[rf_] = -1
                    r.faces = rf_[:0]
                    let_go += 1
            if let_go:
                self._drop_empty()
        takeable = np.array([bool(_locked(r.prim)) and r.prim.kind in ("cylinder", "freeform") for r in self.regions] + [True])
        cen = V[F].mean(1)
        rows = np.repeat(np.arange(nf), 3)
        cols = nb.reshape(-1)
        ok_edge = cols >= 0
        ok_edge[ok_edge] = (fn[rows[ok_edge]] * fn[cols[ok_edge]]).sum(1) >= np.cos(np.radians(sharp_deg))
        taken = np.zeros(nf, dtype=bool)
        made = tris = left = 0
        why = {}
        from . import outline as _outline_mod
        grow_stats = {"arcs": [0, 0], "lines": [0, 0], "stated": [0, 0], "patch_kinds": [0, 0]}   # (DESIGN_SKETCH_GROW=check)
        trio_stats = [0, 0]     # (EFF_SKETCH_TRIOS=check: trios asked, and the same both ways)
        curved_at = np.bincount(F[~bigflat].reshape(-1), minlength=len(V))      # per corner: triangles not in a big flat face

        cur_run = {"run": None}   # (trace only, DESIGN_PROFILE_NOTES: the run a note is about)

        def note(k):
            if rec["key"] is not None:
                rec["notes"].append(k)
            why[k] = why.get(k, 0) + 1
            if cur_run["run"] is not None and _os.environ.get("DESIGN_PROFILE_NOTES"):
                print(f"SKETCH1 note: {k} (run {cur_run['run']})", flush=True)

        # (EFF_SKETCH_LEAN: the length of one short vector as np.linalg.norm itself works it out, the square root of
        # the vector's dot product with itself, without that function's checks: called by the hundred thousand)
        norm1 = (lambda v_: np.sqrt(v_.dot(v_))) if _SKETCH_LEAN else np.linalg.norm

        def circle(P):
            if _SKETCH_LEAN:
                # (the same numbers with fewer calls: checked bit for bit on 60,000 point sets. The arcs' loop below
                # fits a circle again for every point it adds)
                A = np.empty((len(P), 3))
                A[:, :2] = 2 * P
                A[:, 2] = 1.0
                sol = np.linalg.lstsq(A, P[:, 0] * P[:, 0] + P[:, 1] * P[:, 1], rcond=None)[0]
                c = sol[:2]
                r = float(np.sqrt(max(sol[2] + c @ c, 0.0)))
                w = P - c
                return c, r, float(np.abs(np.sqrt(w[:, 0] * w[:, 0] + w[:, 1] * w[:, 1]) - r).max())
            A = np.c_[2 * P, np.ones(len(P))]
            sol = np.linalg.lstsq(A, (P * P).sum(1), rcond=None)[0]
            c = sol[:2]
            r = float(np.sqrt(max(sol[2] + c @ c, 0.0)))
            return c, r, float(np.abs(np.linalg.norm(P - c, axis=1) - r).max())

        def turn_signs(P):
            e = P[1:] - P[:-1]
            return e[:-1, 0] * e[1:, 1] - e[:-1, 1] * e[1:, 0]

        def straight(P, i, j):
            e = P[j] - P[i]
            L = float(norm1(e))
            w = P[i:j + 1] - P[i]
            return L > 0 and float(np.abs(w[:, 0] * e[1] - w[:, 1] * e[0]).max()) / L <= lim

        def fit(mot, d, faces, Xr, use_level=True):
            """The extruded surface through corners Xr, or None. Each point of the outline is taken once (a mesh laid
            in rows has it at many heights). A first curve goes through a rough ordering of the points (the longest
            path of their spanning tree, which leaves out any point beside it); every point is then put in order
            along that curve and the curve fitted again through all of them."""
            from scipy.sparse import coo_matrix
            from scipy.sparse.csgraph import connected_components, dijkstra, minimum_spanning_tree
            from scipy.spatial import cKDTree

            from .sweep import ProfileCurve, SweptSurface, _is_loop, copy_motion, set_phi0

            h = Xr @ d
            base = Xr - np.outer(h, d)
            _, idx = np.unique(np.round(base / (0.5 * lim)).astype(np.int64), axis=0, return_index=True)
            m_ = set_phi0(copy_motion(mot), cen[faces])
            Q, _t0 = m_.to_profile(base[idx] + d * float(h.mean()))
            Q = np.asarray(Q, float)
            if len(Q) < 4 or not np.isfinite(Q).all():
                return None
            # The fullest row: the corners at one height. A mesher lays such a row at each end of an extruded wall, and
            # it is one section of one wall, so the curve is first drawn through it alone.
            Q_all = Q
            level = False
            if use_level and _os.environ.get("DESIGN_SKETCH_LEVEL", "1") == "1":
                oh_ = np.argsort(h, kind="stable")
                gh_ = np.empty(len(h), dtype=np.int64)
                gh_[oh_] = np.r_[0, np.cumsum(np.diff(h[oh_]) > 2.0 * lim)]
                ch_ = np.bincount(gh_)
                if int(ch_.max()) >= 8:
                    Lm_ = gh_ == int(np.argmax(ch_))
                    _, li_ = np.unique(np.round(base[Lm_] / (0.5 * lim)).astype(np.int64), axis=0, return_index=True)
                    QL_, _tl = m_.to_profile(base[Lm_][li_] + d * float(h.mean()))
                    QL_ = np.asarray(QL_, float)
                    if len(QL_) >= 8 and np.isfinite(QL_).all():
                        Q = QL_
                        level = True
            n = len(Q)
            k = min(8, n - 1)
            dd, jj = cKDTree(Q).query(Q, k + 1)
            G = coo_matrix((dd[:, 1:].reshape(-1) + 1e-12, (np.repeat(np.arange(n), k), jj[:, 1:].reshape(-1))), shape=(n, n))
            T = minimum_spanning_tree(G)
            T = T + T.T
            parts_ = connected_components(T, directed=False)[0]
            if parts_ > 1:
                # (points bunched more than eight to a group see only each other: the triangulation's edges join
                # every point to its real neighbours, however they are spaced)
                try:
                    from scipy.spatial import Delaunay
                    tri = Delaunay(Q[:, :2]).simplices
                    ee = np.unique(np.sort(np.r_[tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]], axis=1), axis=0)
                    G = coo_matrix((np.linalg.norm(Q[ee[:, 0]] - Q[ee[:, 1]], axis=1) + 1e-12, (ee[:, 0], ee[:, 1])), shape=(n, n))
                    T = minimum_spanning_tree(G)
                    T = T + T.T
                except Exception as fault:
                    faults.caught(fault)
                    return None
                if trace and n > 200:
                    print(f"SKETCH1 fit: {n} points, nearest-neighbour graph in {parts_} parts, triangulation gives {connected_components(T, directed=False)[0]}", flush=True)
                if connected_components(T, directed=False)[0] > 1:
                    return None
            a_ = int(np.argmax(dijkstra(T, indices=0)))
            da, pred = dijkstra(T, indices=a_, return_predecessors=True)
            path = [int(np.argmax(da))]
            while path[-1] != a_:
                path.append(int(pred[path[-1]]))
            if trace and n > 200 and len(path) < 0.5 * n:
                print(f"SKETCH1 fit: {n} points, longest path through {len(path)}", flush=True)
            if len(path) < 4:
                return None
            try:
                first = ProfileCurve(Q[path], curve_tol, closed=_is_loop(Q[path], Q, curve_tol), spots=False)
                if level and (first.closed or len(path) < 0.9 * n or getattr(first, "spl", None) is None or first.spl.k != 3):
                    return fit(mot, d, faces, Xr, False)        # (a loop, or a row that isn't one run of curve: as before)
                if level:
                    Lp_ = Q[path]
                    # (what the row leaves open between its points: how far its chords stand off the curve through it)
                    sag_ = float(first.nearest(0.5 * (Lp_[1:] + Lp_[:-1]))[0].max())
                    band_ = max(curve_tol, sag_)
                    _d0, s0 = first.nearest(Q_all)
                    inl = _d0 <= band_
                    # Corners off the row's curve: past its ends they are more of this outline, which the row didn't
                    # reach (the whole outline is then fitted as before); beside it they are another outline, another
                    # wall at other heights, and stay out.
                    past_ = ~inl & ((s0 <= 1e-9) | (s0 >= 1.0 - 1e-9))
                    beside_ = ~inl & ~past_
                    if trace and len(Q_all) > 50:
                        print(f"SKETCH1 row: {len(faces)} tris, {len(Q_all)} outline points, the fullest row has {n}; within {band_:.1e} of its curve "
                              f"{int(inl.sum())}, past its ends {int(past_.sum())}, beside it {int(beside_.sum())}", flush=True)
                    if past_.any() and int(beside_.sum()) <= 0.02 * len(Q_all):
                        return fit(mot, d, faces, Xr, False)
                    if beside_.any():
                        fit.peel = (first, band_, m_, float(h.mean()))
                    if int(inl.sum()) < 4:
                        return None
                    O = Q_all[inl][np.argsort(s0[inl], kind="stable")]
                    keep = np.r_[True, np.linalg.norm(O[1:] - O[:-1], axis=1) > 0.5 * lim]
                    O = O[keep]
                    if len(O) < 4:
                        return None
                    closed = False
                    # (the final curve as before, through the corners of this outline only. Solving it by least squares
                    # on the row's knots, with knots added where corners stood off, was tried and threw out the mid and
                    # Fusion rollers' flanks: placing 1,000 corners by their foot on a 32-point curve is too rough)
                    curve = ProfileCurve(O, curve_tol, closed=False, spots=False)
                else:
                    _d0, s0 = first.nearest(Q)
                    inl = _d0 <= self.tol_mid       # (what stands well off the first curve isn't part of this outline)
                    if int(inl.sum()) < 4:
                        return None
                    O = Q[inl][np.argsort(s0[inl], kind="stable")]
                    keep = np.r_[True, np.linalg.norm(O[1:] - O[:-1], axis=1) > 0.5 * lim]
                    O = O[keep]
                    if len(O) < 4:
                        return None
                    closed = bool(first.closed)
                    curve = ProfileCurve(O, curve_tol, closed=closed, spots=False)
            except Exception as fault:
                faults.caught(fault)
                return None
            Qr, tt = m_.to_profile(Xr)
            _d1, sr = curve.nearest(np.asarray(Qr, float))
            dt = max(float(tt.max() - tt.min()), 1e-9)
            t_range = (float(tt.min()) - 0.05 * dt, float(tt.max()) + 0.05 * dt)
            if closed:
                return SweptSurface(m_, curve, (0.0, 1.0), (float(tt.min()), float(tt.max())), curve_tol)
            ds = max(float(sr.max() - sr.min()), 1e-6)
            return SweptSurface(m_, curve, (float(sr.min()) - 0.05 * ds, float(sr.max()) + 0.05 * ds), t_range, curve_tol)

        from .fitting import Cylinder, perp_basis
        pooled_n = pooled_t = 0
        gate_log = _os.environ.get("DESIGN_SKETCH_GATE_LOG") == "1"

        def gate_comp(fs):
            """(measurement, DESIGN_SKETCH_GATE_LOG) a patch's makeup: triangles free, on locked cylinders (and the
            largest share one locked exact cylinder holds), on locked freeform patches"""
            ls = self.label[fs]
            free_ = int((ls < 0).sum())
            cyl, ff, one = 0, 0, 0
            for l_, c_ in zip(*np.unique(ls[ls >= 0], return_counts=True)):
                p_ = self.regions[int(l_)].prim
                if p_.kind == "cylinder":
                    cyl += int(c_)
                    if getattr(p_, "exact", None) is not None:
                        one = max(one, int(c_))
                else:
                    ff += int(c_)
            return f"{len(fs)} tris: free {free_}, cylinder {cyl} (one exact cylinder {one}), freeform {ff}"

        if gate_log:
            print(f"SKETCHGATE start {_time.perf_counter():.4f}", flush=True)

        def keep_last():
            """(EFF_SKETCH_KEPT) The patch just looked at is kept if it came to nothing and read nothing that changes."""
            if rec["key"] is not None and not rec["read"] and made == rec["made"] and len(pending) == rec["pend"]:
                kept[rec["key"]] = (tuple(rec["notes"]), left - rec["left"], rec["front"], rec["back"])
            rec["key"] = None

        gate_log = _os.environ.get("DESIGN_SKETCH_GATE_LOG") == "1"

        def gate_comp(fs):
            """(measurement, DESIGN_SKETCH_GATE_LOG) a patch's makeup: triangles free, on locked cylinders (and the
            largest share one locked exact cylinder holds), on locked freeform patches"""
            ls = self.label[fs]
            free_ = int((ls < 0).sum())
            cyl, ff, one = 0, 0, 0
            for l_, c_ in zip(*np.unique(ls[ls >= 0], return_counts=True)):
                p_ = self.regions[int(l_)].prim
                if p_.kind == "cylinder":
                    cyl += int(c_)
                    if getattr(p_, "exact", None) is not None:
                        one = max(one, int(c_))
                else:
                    ff += int(c_)
            return f"{len(fs)} tris: free {free_}, cylinder {cyl} (one exact cylinder {one}), freeform {ff}"

        if gate_log:
            print(f"SKETCHGATE start {_time.perf_counter():.4f}", flush=True)
        for d in dirs:
            if gate_log:
                print(f"SKETCHGATE dir {_time.perf_counter():.4f}", flush=True)
            pending = []
            free = takeable[self.label] & ~taken & ~bigflat & (np.abs(fn @ d) < along) & ~self.tiny
            if _SKETCH_EMPTY and not free.any():
                continue    # (EFF_SKETCH_EMPTY: nothing stands along this direction; the patches below would be none)
            if gate_log:
                print(f"SKETCHGATE dir {_time.perf_counter():.4f}", flush=True)
            if _os.environ.get("DESIGN_SKETCH_STANDS", "1") == "1":
                # Seen edge-on, any round surface shows a thin band of triangles standing nearly along the direction
                # (its silhouette), and that band's corners can fall on one curve. It is no outline. What tells a
                # wall from such a band is how the surface's area is spread over the angle to the direction: evenly
                # for a round surface (as much between one and two times the gathering angle as under it), piled up
                # at square for a wall. Judged per surface: each feature already found, and each smooth stretch of
                # free triangles (measured: the axle, 22 bands cut out of a true cylinder and of pieces on cones).
                ad = np.abs(fn @ d)
                wide = ad < 2.0 * along
                pool = takeable[self.label] & ~taken & ~bigflat & ~self.tiny
                grp = self.label.copy()
                fr = pool & (self.label < 0) & wide
                mfr = ok_edge & fr[rows] & fr[np.maximum(cols, 0)]
                _, cfr = connected_components(sparse.coo_matrix((np.ones(int(mfr.sum()), np.int8), (rows[mfr], cols[mfr])), shape=(nf, nf)), directed=False)
                grp = np.where(self.label < 0, len(self.regions) + cfr, self.label)
                a1 = np.bincount(grp[pool & (ad < along)], weights=fa[pool & (ad < along)], minlength=int(grp.max()) + 1)
                a2 = np.bincount(grp[pool & wide], weights=fa[pool & wide], minlength=int(grp.max()) + 1)
                stands = a1 >= float(_os.environ.get("DESIGN_SKETCH_STANDS_SHARE", "0.8")) * a2
                if trace:
                    print(f"SKETCH1 along {np.round(d, 3).tolist()}: {int(free.sum())} triangles gathered, {int((free & ~stands[grp]).sum())} of them in surfaces only seen edge-on (left alone)", flush=True)
                free &= stands[grp]
            m = ok_edge & free[rows] & free[np.maximum(cols, 0)]
            G = sparse.coo_matrix((np.ones(int(m.sum()), np.int8), (rows[m], cols[m])), shape=(nf, nf))
            _, comp = connected_components(G, directed=False)
            comp = np.where(free, comp, -1)
            order = np.argsort(comp, kind="stable")
            order = order[comp[order] >= 0]
            if not order.size:
                continue
            cs = np.r_[0, np.nonzero(np.diff(comp[order]))[0] + 1, order.size]
            todo = [order[cs[k]:cs[k + 1]] for k in range(len(cs) - 1)]
            while todo:
                faces = todo.pop(0)
                n_patches += 1
                if kept is not None:
                    keep_last()
                    key_ = (d.tobytes(), faces.tobytes())
                    hit_ = kept.get(key_)
                    if hit_ is not None:
                        n_kept += 1
                        for k_ in hit_[0]:
                            note(k_)
                        left += hit_[1]
                        if hit_[2] is not None:
                            todo.insert(0, hit_[2])
                            todo.append(hit_[3])
                        continue
                    rec.update(key=key_, notes=[], left=left, made=made, pend=len(pending), read=False, front=None, back=None)
                if len(faces) < min_tris:
                    note("small")
                    continue
                if gate_log:
                    print(f"SKETCHGATE patch {_time.perf_counter():.4f} {gate_comp(faces)}", flush=True)
                if _SKETCH_EXACT_SKIP:
                    # (DESIGN_SKETCH_EXACT_SKIP, third efficiency review finding 1) a patch standing wholly on locked exact
                    # cylinders, whose corners are stated at the exact limit, has arcs for its outline by construction:
                    # its analysis proves only that. On the 26 easy parts where the sketch makes a surface and 14 random
                    # ones (sg1) such patches took 17% of the step's time and gave 1 surface of 90 (00007572, in one of
                    # its three segmentations; freeform/profile/REVIEW3_ITEMS.md). Locked cylinders that are not exact
                    # stay: 00005532's two surfaces come from one.
                    ls_ = np.unique(self.label[faces])
                    if ls_.min() >= 0 and all(self.regions[l_].prim.kind == "cylinder" and _locked(self.regions[l_].prim)
                                              and getattr(self.regions[l_].prim, "exact", None) is not None for l_ in ls_):
                        note("on exact cylinders")
                        continue
                vid = np.unique(F[faces])
                X = V[vid]
                c0 = X - X.mean(0)
                if float(np.linalg.svd(c0, compute_uv=False)[-1]) <= lim * np.sqrt(len(X)):
                    note("flat")
                    continue
                mot = Motion("extrusion", cen[faces].mean(0), d)
                # How each corner is stated. Inside a face, and on an edge that has a formula (a line, a circle), a
                # mesh's corners are exact to the file's rounding. Along a cut curve with no formula, where two
                # curved faces cross, a CAD program places them only to its own curve tolerance (measured: Fusion
                # export, 5e-6 mm inside faces, up to 9e-3 on cut curves; OpenCascade meshes exact everywhere). So a
                # corner on a border with another curved surface is loosely stated, unless the same outline point
                # is seen at another height (a straight edge along the direction). Loose corners don't draw the
                # curve: they only have to be near it.
                hX = X @ d
                bX = X - np.outer(hX, d)
                _, ginv = np.unique(np.round(bX / (4.0 * lim)).astype(np.int64), axis=0, return_inverse=True)
                ginv = ginv.ravel()
                gmin = np.full(int(ginv.max()) + 1, np.inf)
                gmax = np.full(int(ginv.max()) + 1, -np.inf)
                np.minimum.at(gmin, ginv, hX)
                np.maximum.at(gmax, ginv, hX)
                on_cut = curved_at[vid] > np.bincount(F[faces].reshape(-1), minlength=len(V))[vid]
                ruled_span = (gmax - gmin)[ginv] > max(100.0 * lim, 1e-3 * float(hX.max() - hX.min()))
                # (seen at another height: a mesh edge joins it to a corner over the same outline point. Two corners
                # over one point with no edge between them prove nothing: a groove's two cut curves mirror each other)
                fi0 = np.searchsorted(vid, F[faces])
                ruled = np.zeros(len(X), dtype=bool)
                for e0, e1 in ((0, 1), (1, 2), (2, 0)):
                    same = ginv[fi0[:, e0]] == ginv[fi0[:, e1]]
                    ruled[fi0[same, e0]] = True
                    ruled[fi0[same, e1]] = True
                if trace and len(faces) > 200:
                    print(f"SKETCH1 stated: {len(faces)} tris, {len(X)} corners, on a cut {int(on_cut.sum())}, of those joined by an edge along the direction "
                          f"{int((on_cut & ruled).sum())}, over another corner without an edge {int((on_cut & ruled_span & ~ruled).sum())}", flush=True)
                if _os.environ.get("DESIGN_SKETCH_RULED") == "span":
                    ruled = ruled_span
                strong = ~on_cut | ruled
                # (the well stated corners must span the patch's outline, or there is nothing better than all of them)
                span_all = float(np.linalg.norm(bX.max(0) - bX.min(0)))
                span_s = float(np.linalg.norm(bX[strong].max(0) - bX[strong].min(0))) if int(strong.sum()) >= 4 else 0.0
                rows_mode = _os.environ.get("DESIGN_SKETCH_ROWS", "1") == "1" and span_s >= 0.9 * span_all
                strong0 = strong
                if not rows_mode:
                    strong = np.ones(len(X), dtype=bool)
                Xall, X = X, X[strong]
                try:
                    fit.peel = None
                    surf = fit(mot, d, faces, X)
                except Exception as fault:
                    faults.caught(fault)
                    continue
                if fit.peel is not None and _os.environ.get("DESIGN_SKETCH_PEEL", "1") == "1":
                    # (well stated corners beside the row's curve are another wall's: the triangles that have one are
                    # split off, to be looked at as a patch of their own, and the rest is fitted again as one outline)
                    first_, band_, mm_, hm_ = fit.peel
                    Qv_, _tv = mm_.to_profile(Xall - np.outer(Xall @ d, d) + d * hm_)
                    dv_, sv_ = first_.nearest(np.asarray(Qv_, float))
                    v_off = strong & (dv_ > band_) & (sv_ > 1e-9) & (sv_ < 1.0 - 1e-9)
                    t_off = v_off[fi0].any(1)
                    if 0 < int(t_off.sum()) < len(faces):
                        note("two outlines: taken apart")
                        if trace and len(faces) > 200:
                            print(f"SKETCH1 taken apart: {len(faces)} tris, {int(t_off.sum())} with a corner beside the row's curve", flush=True)
                        todo.insert(0, faces[~t_off])
                        todo.append(faces[t_off])
                        if rec["key"] is not None:
                            rec["front"], rec["back"] = todo[0], todo[-1]
                        continue
                if surf is None:
                    note("no curve")
                    if trace:
                        hh = X @ d
                        print(f"SKETCH1 no curve: {len(faces)} tris, {len(X)} corners, height {float(hh.max() - hh.min()):.2f}, exact share {float(fa[faces][np.abs(fn[faces] @ d) < 1e-6].sum() / fa[faces].sum()):.2f}", flush=True)
                    continue
                whole_loop = bool(surf.curve.closed)
                dX = np.abs(surf.distance(X))
                # (a corner well off the curve is part of something else caught up in the patch, a groove's floor: it
                # is set aside, and the triangles it belongs to with it; if many are, this isn't one outline)
                stray = dX > self.tol_mid
                if stray.any():
                    if float(stray.mean()) > 0.1:
                        note("corners off")
                        continue
                    strong[np.nonzero(strong)[0][stray]] = False
                    rows_mode = True
                    X, dX = X[~stray], dX[~stray]
                off = float(dX.max())
                if float(np.percentile(dX, 99)) > fit_tol or off > 4.0 * fit_tol:
                    # (one smooth curve can't turn where a line meets a curve: this curve only puts the outline's
                    # points in order, and each run between lines, arcs and corners is fitted and judged on its own)
                    note("corners off the whole outline's curve: sorted into runs all the same")
                    if trace:
                        print(f"SKETCH1 off: {len(faces)} tris, {len(X)} corners, worst {off:.2e}, limit {fit_tol:.2e}", flush=True)
                    if _os.environ.get("DESIGN_SKETCH_WHOLE", "0") != "0":
                        continue
                # the outline's points, in order along the curve, the same point at several heights taken once
                Q, _t = surf.motion.to_profile(X)
                Q = np.asarray(Q, float)[:, :2]
                _d, sp = surf.curve.nearest(Q)
                o = np.argsort(sp, kind="stable")
                Qo = Q[o]
                new = np.r_[True, np.linalg.norm(Qo[1:] - Qo[:-1], axis=1) > 2.0 * lim]
                pid_sorted = np.cumsum(new) - 1
                if _SKETCH_LEAN:
                    # (the points of one group lie in a row, pid_sorted only steps up: the same rows as a mask over all
                    # the points picks for each group, which made this points x groups)
                    cut_ = np.r_[np.nonzero(new)[0], len(Qo)]
                    P = np.array([Qo[cut_[i]:cut_[i + 1]].mean(0) for i in range(len(cut_) - 1)])
                else:
                    P = np.array([Qo[pid_sorted == i].mean(0) for i in range(int(pid_sorted[-1]) + 1)])
                pid_s = np.empty(len(X), dtype=np.int64)
                pid_s[o] = pid_sorted
                pid = np.empty(len(Xall), dtype=np.int64)
                pid[strong] = pid_s
                far = np.zeros(len(Xall), dtype=bool)
                if rows_mode and not strong.all():
                    # (a loosely stated corner goes with the row point nearest along the curve; one that stands off
                    # the surface by more than the mesh's tolerance belongs to something else, a groove's floor)
                    Ql, _tl = surf.motion.to_profile(Xall[~strong])
                    _dl, spl = surf.curve.nearest(np.asarray(Ql, float)[:, :2])
                    so = sp[o]
                    kk = np.clip(np.searchsorted(so, spl), 1, len(so) - 1)
                    kk = np.where(np.abs(so[kk - 1] - spl) <= np.abs(so[kk] - spl), kk - 1, kk)
                    pid[~strong] = pid_sorted[kk]
                    far[~strong] = np.abs(surf.distance(Xall[~strong])) > self.tol_mid
                # The outline is judged at a spacing where a bend can be told. Two points this close say nothing about
                # direction: each may sit fit_tol to the side, so the chord between them points anywhere. A chord of
                # fit_tol / TELL has its direction known to about TELL radians (2 degrees). The curve itself was fitted
                # through every point; only the sorting into corners, lines and arcs uses the thinned ones.
                cmin = fit_tol / np.radians(float(_os.environ.get("DESIGN_SKETCH_TELL", "2")))
                if len(P) > 4 and _os.environ.get("DESIGN_SKETCH_THIN") == "1":      # (tried: can drop the corner point itself)
                    keep_i = [0]
                    for i_ in range(1, len(P) - 1):
                        if float(np.linalg.norm(P[i_] - P[keep_i[-1]])) >= cmin:
                            keep_i.append(i_)
                    if len(keep_i) > 1 and float(np.linalg.norm(P[-1] - P[keep_i[-1]])) < cmin:
                        keep_i[-1] = len(P) - 1
                    else:
                        keep_i.append(len(P) - 1)
                    keep_i = np.array(keep_i)
                    if len(keep_i) >= 4 and len(keep_i) < len(P):
                        # (each point left out goes with the kept one nearest to it)
                        allp = np.arange(len(P))
                        kk = np.clip(np.searchsorted(keep_i, allp), 1, len(keep_i) - 1)
                        dl = np.linalg.norm(P[allp] - P[keep_i[kk - 1]], axis=1)
                        dr = np.linalg.norm(P[allp] - P[keep_i[kk]], axis=1)
                        remap = np.where(dl <= dr, kk - 1, kk)
                        pid = remap[pid]
                        P = P[keep_i]
                mp = len(P)
                # (EFF_SKETCH_AHEAD) The stated arcs and lines (outline.stated_pieces, laid over the chords' kinds
                # further down) read only the outline's points, and on a long outline their search is two fifths of
                # this step (00001718: 11 of 28 s). So it starts now in two worker processes, while the lines, the
                # tangents and the arcs are sorted here; their answers are the ones worked out here.
                for job_ in ahead_:
                    job_.cancel()
                ahead_ = []
                if (_SKETCH_AHEAD and mp >= SKETCH_AHEAD_POINTS and _os.environ.get("DESIGN_OUTLINE_STATED", "1") == "1"):
                    from mms2c import workers as _workers
                    from . import outline as _outline
                    force_ = _os.environ.get("EFF_SKETCH_AHEAD_FORCE", "")   # (measurement: "local" never asks the pool, "pool" waits for it)
                    # (EFF_SKETCH_AHEAD_WAIT: a pool still starting is waited for, so whether the pieces are worked out here
                    # or there never depends on how fast it starts: faults/sketch_ahead_fallback)
                    pool_ = None if force_ == "local" else _workers.get(wait=(force_ == "pool" or _SKETCH_AHEAD_WAIT))
                    if pool_ is not None and _workers.same_numbers(pool_):
                        try:
                            Pc_ = np.array(P, dtype=float)
                            ahead_ = [pool_.submit(_outline.stated_pieces, Pc_, _outline.arc_fit, 5, lim),
                                      pool_.submit(_outline.stated_pieces, Pc_, _outline.line_fit, 3, lim)]
                            n_ahead += 1
                        except Exception as fault:
                            faults.caught(fault)
                            ahead_ = []
                kind = np.zeros(max(mp - 1, 0), dtype=np.int8)       # per chord: 0 curve, 1 arc, 2 line
                if _os.environ.get("DESIGN_SKETCH_DUMP") and mp > 20:
                    np.save(_os.path.join(_os.environ["DESIGN_SKETCH_DUMP"], f"P_{len(faces)}_{mp}_{int(abs(d[2]) > 0.5)}.npy"), P)
                    np.save(_os.path.join(_os.environ["DESIGN_SKETCH_DUMP"], f"X_{len(faces)}_{mp}_{int(abs(d[2]) > 0.5)}.npy"), np.c_[Q, X @ d, dX])
                # (a few points close together lie on a line or a circle whatever curve they are from: a line or an
                # arc counts only over a stretch long enough for the outline's own bending to show against it)
                chord = np.linalg.norm(P[1:] - P[:-1], axis=1) if mp > 1 else np.zeros(0)
                e_ = (P[1:] - P[:-1]) / np.maximum(chord, 1e-30)[:, None] if mp > 1 else np.zeros((0, 2))
                bend = np.abs(np.arctan2(e_[:-1, 0] * e_[1:, 1] - e_[:-1, 1] * e_[1:, 0], (e_[:-1] * e_[1:]).sum(1))) if mp > 2 else np.zeros(0)
                kref = float(bend.sum()) / max(float(chord.sum()), 1e-30)
                il = np.maximum(np.arange(mp) - 1, 0)
                ir = np.minimum(np.arange(mp) + 1, mp - 1)
                if mp > 4 and _os.environ.get("DESIGN_SKETCH_TELL", "2") != "0":
                    # (a bend is measured over chords of at least cmin: the direction from the point a span behind,
                    # and to the point a span ahead. Between points closer than that, direction is noise.)
                    arc_s = np.r_[0.0, np.cumsum(chord)]
                    il = np.clip(np.minimum(np.searchsorted(arc_s, arc_s - cmin, side="right") - 1, np.arange(mp) - 1), 0, mp - 1)
                    ir = np.clip(np.maximum(np.searchsorted(arc_s, arc_s + cmin, side="left"), np.arange(mp) + 1), 0, mp - 1)
                    a_v, b_v = P - P[il], P[ir] - P
                    bfull = np.abs(np.arctan2(a_v[:, 0] * b_v[:, 1] - a_v[:, 1] * b_v[:, 0], (a_v * b_v).sum(1)))
                    bfull[0] = bfull[-1] = 0.0
                    bend = bfull[1:-1]
                    sub = np.unique(np.r_[np.searchsorted(arc_s, np.arange(0.0, float(arc_s[-1]), cmin)), mp - 1])
                    if len(sub) > 2:
                        es = P[sub[1:]] - P[sub[:-1]]
                        turn = np.abs(np.arctan2(es[:-1, 0] * es[1:, 1] - es[:-1, 1] * es[1:, 0], (es[:-1] * es[1:]).sum(1)))
                        kref = float(turn.sum()) / max(float(arc_s[-1]), 1e-30)
                lmin = 2.0 * np.sqrt(8.0 * zone * lim / max(kref, 1e-9))
                tangent_on = _os.environ.get("DESIGN_SKETCH_TANGENT", "1") == "1"

                def seg_tangent(i_, j_, side):
                    """Whether the straight stretch from point i_ to point j_ is tangent to the curve beyond its end
                    on that side: a chord of a curve is not (the circle through the points beyond stands off its
                    line by the chord's own sag), a line that runs into the curve is."""
                    c0_ = float(norm1(P[j_] - P[i_]))
                    # (three points beyond the end, spread until they show their circle: the middle one off the
                    # others' chord by `zone` times the accuracy. Close together they show nothing.)
                    at = j_ if side > 0 else i_
                    trio = None
                    if trio_cache_[0] is not None and _SKETCH_TRIOS == "1":
                        # (EFF_SKETCH_TRIOS: worked out for every point at once while the chords' kinds stand still)
                        m_ = int(trio_cache_[0 if side > 0 else 1][at])
                        if m_ > 0:
                            trio = (at, at + side * m_, at + 2 * side * m_)
                    elif _SKETCH_LEAN:
                        # The same search, many steps at a time. How far it may go is known beforehand: to the
                        # outline's end, or to the first chord already sorted (kind). Each batch of steps is tested
                        # with a little room (the batch's chord lengths aren't worked out by np.linalg.norm, so
                        # they may differ in the last digit), and a step that may pass is then tested exactly as
                        # the loop below tests it: the first step that passes is the same one. One call was a
                        # Python loop of up to half the outline's points, twice for every chord.
                        if side > 0:
                            nz_ = np.flatnonzero(kind[at:])
                            most_ = min((mp - 1 - at) // 2, (int(nz_[0]) // 2) if nz_.size else mp)
                        else:
                            nz_ = np.flatnonzero(kind[:at])
                            most_ = min(at // 2, ((at - int(nz_[-1]) - 1) // 2) if nz_.size else mp)
                        m0_, step_ = 1, 8
                        while m0_ <= most_ and trio is None:
                            ms_ = np.arange(m0_, min(m0_ + step_, most_ + 1))
                            chs_ = P[at + 2 * side * ms_] - P[at]
                            wms_ = P[at + side * ms_] - P[at]
                            lhs_ = np.abs(wms_[:, 0] * chs_[:, 1] - wms_[:, 1] * chs_[:, 0])
                            rhs_ = zone * lim * np.maximum(np.sqrt(chs_[:, 0] * chs_[:, 0] + chs_[:, 1] * chs_[:, 1]), 1e-30)
                            for q_ in np.flatnonzero(lhs_ >= rhs_ * (1.0 - 1e-9)):
                                m_ = int(ms_[q_])
                                ch_ = P[at + 2 * side * m_] - P[at]
                                wm_ = P[at + side * m_] - P[at]
                                if abs(float(wm_[0] * ch_[1] - wm_[1] * ch_[0])) >= zone * lim * max(float(norm1(ch_)), 1e-30):
                                    trio = (at, at + side * m_, at + 2 * side * m_)
                                    break
                            m0_, step_ = m0_ + step_, 2 * step_
                    for m_ in range(1, mp if not _SKETCH_LEAN else 0):
                        t_ = (at, at + side * m_, at + 2 * side * m_)
                        if t_[2] < 0 or t_[2] >= mp or kind[min(at, t_[2]):max(at, t_[2])].any():
                            break
                        ch_ = P[t_[2]] - P[t_[0]]
                        wm_ = P[t_[1]] - P[t_[0]]
                        if abs(float(wm_[0] * ch_[1] - wm_[1] * ch_[0])) >= zone * lim * max(float(norm1(ch_)), 1e-30):
                            trio = t_
                            break
                    if trio_cache_[0] is not None and _SKETCH_TRIOS == "check":
                        m_ = int(trio_cache_[0 if side > 0 else 1][at])
                        trio_stats[0] += 1
                        trio_stats[1] += int(trio == ((at, at + side * m_, at + 2 * side * m_) if m_ > 0 else None))
                    if c0_ <= 0.0 or trio is None:
                        return False
                    cc_, rr_, _res = circle(P[list(trio)])
                    if not np.isfinite(rr_) or rr_ <= 0.0 or rr_ > 1e4 * c0_:
                        return False
                    e_t = (P[j_] - P[i_]) / c0_
                    w_t = cc_ - P[at]
                    off_ = abs(abs(float(w_t[0] * e_t[1] - w_t[1] * e_t[0])) - rr_)
                    sag_ = rr_ * (1.0 - np.cos(min(float(np.arcsin(min(1.0, 0.5 * c0_ / rr_))), 1.5)))
                    return off_ <= lim and sag_ >= zone * lim

                trio_cache_ = [None, None]

                def first_trios(side):
                    """(EFF_SKETCH_TRIOS) seg_tangent's trio for every point at once on that side: per point, the
                    smallest step m (1 up to how far it may go: the outline's end or the first chord already sorted)
                    whose middle point stands off the others' chord by zone times the accuracy, exactly as the lean
                    search finds it: each batch of steps screened with the same little room, and each step that may
                    pass tested exactly as the loop tests it, in order. 0 where none passes. The chords' kinds must
                    stand still while it is used (the tangent chords' loop sorts them only after it)."""
                    n_ = mp
                    res_ = np.zeros(n_, dtype=np.int64)
                    nz_ = np.flatnonzero(kind)
                    at_ = np.arange(n_)
                    if side > 0:
                        pos_ = np.searchsorted(nz_, at_)          # first sorted chord at or after the point
                        lim_ = np.where(pos_ < nz_.size, (nz_[np.minimum(pos_, max(nz_.size - 1, 0))] - at_) // 2, n_) if nz_.size else np.full(n_, n_)
                        most_ = np.minimum((n_ - 1 - at_) // 2, lim_)
                    else:
                        pos_ = np.searchsorted(nz_, at_) - 1      # last sorted chord before the point
                        lim_ = np.where(pos_ >= 0, (at_ - nz_[np.maximum(pos_, 0)] - 1) // 2, n_) if nz_.size else np.full(n_, n_)
                        most_ = np.minimum(at_ // 2, lim_)
                    todo_ = at_[most_ >= 1]
                    m0_, step_ = 1, 8
                    while todo_.size:
                        ms_ = np.arange(m0_, m0_ + step_)
                        A_ = todo_[:, None]
                        ok_m = ms_[None, :] <= most_[todo_][:, None]
                        i2_ = np.clip(A_ + 2 * side * ms_[None, :], 0, n_ - 1)
                        i1_ = np.clip(A_ + side * ms_[None, :], 0, n_ - 1)
                        chs_ = P[i2_] - P[A_]
                        wms_ = P[i1_] - P[A_]
                        lhs_ = np.abs(wms_[..., 0] * chs_[..., 1] - wms_[..., 1] * chs_[..., 0])
                        rhs_ = zone * lim * np.maximum(np.sqrt(chs_[..., 0] * chs_[..., 0] + chs_[..., 1] * chs_[..., 1]), 1e-30)
                        cand_ = ok_m & (lhs_ >= rhs_ * (1.0 - 1e-9))
                        done_ = np.zeros(len(todo_), dtype=bool)
                        for r_ in np.flatnonzero(cand_.any(1)):
                            a0_ = int(todo_[r_])
                            for q_ in np.flatnonzero(cand_[r_]):
                                m_ = int(ms_[q_])
                                ch_ = P[a0_ + 2 * side * m_] - P[a0_]
                                wm_ = P[a0_ + side * m_] - P[a0_]
                                if abs(float(wm_[0] * ch_[1] - wm_[1] * ch_[0])) >= zone * lim * max(float(norm1(ch_)), 1e-30):
                                    res_[a0_] = m_
                                    done_[r_] = True
                                    break
                        m0_, step_ = m0_ + step_, 2 * step_
                        todo_ = todo_[~done_ & (most_[todo_] >= m0_)]
                    return res_

                thin = _os.environ.get("DESIGN_SKETCH_THIN") == "1"

                col_ = []

                def corners_on_line(i_, j_):
                    """(profile surfaces, B1) Whether every corner of the triangles reaching the run from outline point
                    i_ to j_ lies on its line at the exact limit: a line in an extruded outline is a plane on the part. Measured on 00007107, 00005801 and
                    00009780 (freeform/profile/A1_TABLE.md): runs read as lines here cut a designer's one free-curve
                    extrusion into two or three, and the strips cut out stood 12 to 27 times the limit off any plane,
                    so they were left as freeform strips between the extrusions."""
                    # (every corner of every triangle that reaches the run: the run's own corners do lie on a line
                    # there, 00007107's to the limit, but the triangles across it reach into the curve on either side,
                    # no plane could hold them, and they were left a freeform strip)
                    # (EFF_COL: the patch-wide lookup is the same for every run of this patch, so it is made once.
                    # Efficiency review G-l: the same output)
                    if _EFF_COL and col_:
                        fx_, fp_ = col_
                    else:
                        fx_ = np.searchsorted(vid, F[faces])
                        fp_ = pid[fx_]
                        if _EFF_COL:
                            col_[:] = [fx_, fp_]
                    touch_ = ((fp_ >= i_) & (fp_ <= j_)).any(1)
                    if not touch_.any():
                        return True
                    Qa_ = np.asarray(surf.motion.to_profile(Xall[np.unique(fx_[touch_])])[0], float)[:, :2]
                    e_ = P[j_] - P[i_]
                    L_ = float(norm1(e_))
                    if L_ <= 0.0:
                        return True
                    w_ = Qa_ - P[i_]
                    return float(np.abs(w_[:, 0] * e_[1] - w_[:, 1] * e_[0]).max()) / L_ <= lim

                i = 0
                while i + 2 < mp:           # lines: three or more points in a row
                    j = i + 2
                    if not straight(P, i, j):
                        i += 1
                        continue
                    if _SKETCH_GROW == "1":
                        j = _outline_mod.grow_last(lambda q_: straight(P, i, q_), j, mp - 1)
                    else:
                        j0_ = j
                        while j + 1 < mp and straight(P, i, j + 1):
                            j += 1
                        if _SKETCH_GROW == "check":
                            grow_stats["lines"][0] += 1
                            grow_stats["lines"][1] += int(_outline_mod.grow_last(lambda q_: straight(P, i, q_), j0_, mp - 1) == j)
                    if float(norm1(P[j] - P[i])) < lmin or (j - i + 1 < 4 and (i > 0 or j < mp - 1)):
                        i += 1
                        continue
                    if _os.environ.get("DESIGN_SKETCH_LINE_FADE", "1") == "1":
                        # (a spline is straight to within the accuracy around its inflection: a line whose neighbours
                        # leave it only gradually is part of the curve, as an arc that fades is)
                        e_l = (P[j] - P[i]) / max(float(norm1(P[j] - P[i])), 1e-30)
                        fades_l = False
                        for q in (i - 1, j + 1):
                            if 0 <= q < mp:
                                w_ = P[q] - P[i]
                                fades_l = fades_l or abs(float(w_[0] * e_l[1] - w_[1] * e_l[0])) <= zone * lim
                        if fades_l and tangent_on and (seg_tangent(i, j, 1) or seg_tangent(i, j, -1)):
                            if _SKETCH_LINE_PLANE and not corners_on_line(i, j):
                                note("a fading line tangent to the curve whose corners are off one line: the curve")
                            else:
                                fades_l = False     # (tangent to a curve it would stand well off: a line, no inflection)
                                note("a fading line tangent to the curve beside it: a line")
                        if fades_l:
                            note("line fades")
                            i += 1
                            continue
                    kind[i:j] = 2
                    left += 1
                    i = j
                if mp >= 4 and tangent_on:
                    def ends_there(k_, side):
                        # (the chord's other end, if this is a line: the outline's end, or more of the same straight
                        # line. A bend into the next chord is a vertex of a coarse curve, or two outlines mixed.)
                        nbc = k_ + 1 if side > 0 else k_ - 1
                        if nbc < 0 or nbc >= mp - 1:
                            return True
                        return kind[nbc] == 2 and straight(P, min(k_, nbc), max(k_, nbc) + 1)

                    tang = []
                    if _SKETCH_TRIOS in ("1", "check") and _SKETCH_LEAN:
                        trio_cache_[:] = [first_trios(1), first_trios(-1)]
                    for k_ in range(mp - 1):
                        if kind[k_]:
                            continue
                        tr_, tl_ = seg_tangent(k_, k_ + 1, 1), seg_tangent(k_, k_ + 1, -1)
                        if (tr_ and (tl_ or ends_there(k_, -1))) or (tl_ and ends_there(k_, 1)):
                            tang.append(k_)
                    trio_cache_[:] = [None, None]
                    for k_ in tang:
                        kind[k_] = 2
                        left += 1
                        note("a chord tangent to the curve beside it: a line")
                if _SKETCH_GROW != "0":
                    # (each chord's next chord already sorted, from here on: the arcs below sort only chords behind
                    # the start they have reached, so the bound ahead of a start is the same at any time)
                    nz_all_ = np.flatnonzero(kind)
                    next_sorted_ = np.full(len(kind) + 1, -1, dtype=np.int64)
                    if nz_all_.size:
                        pos_ = np.searchsorted(nz_all_, np.arange(len(kind) + 1))
                        ok_ = pos_ < nz_all_.size
                        next_sorted_[ok_] = nz_all_[pos_[ok_]]
                i = 0
                while i + 3 < mp:           # arcs: four or more points on a circle, ending at an edge
                    if kind[i]:
                        i += 1
                        continue
                    j = i + 3
                    best = None

                    def arc_ok(j_):
                        c_, r_, res_ = circle(P[i:j_ + 1])
                        ts_ = turn_signs(P[i:j_ + 1])
                        return not (res_ > lim or (ts_ > 0).any() == (ts_ < 0).any() or r_ > 1e4 * float(norm1(P[j_] - P[i])))

                    if _SKETCH_GROW != "0":
                        # (the last end the one-at-a-time loop could reach: up to the first chord already sorted)
                        ns_ = int(next_sorted_[min(i + 2, len(kind))])
                        jlim_ = min(mp - 1, ns_) if ns_ >= 0 else mp - 1
                        jg_ = None
                        if j <= jlim_ and arc_ok(j):
                            jg_ = _outline_mod.grow_last(arc_ok, j, jlim_)
                    if _SKETCH_GROW == "1":
                        if jg_ is not None:
                            c, r, _res = circle(P[i:jg_ + 1])
                            best = (jg_, c, r)
                    else:
                        while j < mp and not kind[j - 1]:
                            c, r, res = circle(P[i:j + 1])
                            ts = turn_signs(P[i:j + 1])
                            if res > lim or (ts > 0).any() == (ts < 0).any() or r > 1e4 * float(norm1(P[j] - P[i])):
                                break
                            best = (j, c, r)
                            j += 1
                        if _SKETCH_GROW == "check":
                            grow_stats["arcs"][0] += 1
                            grow_stats["arcs"][1] += int((best[0] if best is not None else None) == jg_)
                    if best is None:
                        i += 1
                        continue
                    j, c, r = best
                    swept = 2.0 * float(np.arcsin(min(1.0, float(norm1(P[j] - P[i])) / max(2.0 * r, 1e-30))))
                    if float(norm1(P[j] - P[i])) < lmin or swept < np.radians(15.0):
                        note("arc too short to tell")
                        i += 1
                        continue
                    # (an arc with more of the curve going on beside it needs more to show for itself than one that
                    # is all there is between two walls: any short stretch of a smooth curve is nearly a circle)
                    inside = (i > 0 and not kind[i - 1]) or (j < mp - 1 and not kind[j])
                    # (five points whose chords' sag is many times their accuracy fix a circle and check it twice)
                    seg_a = float(np.median(np.linalg.norm(P[i + 1:j + 1] - P[i:j], axis=1)))
                    told = (j - i + 1 >= 5 and r * (1.0 - np.cos(min(0.5 * seg_a / r, 1.5))) >= zone * lim
                            and _os.environ.get("DESIGN_SKETCH_ARC_TOLD", "1") == "1")
                    if inside and not told and (j - i + 1 < 6 or swept < np.radians(30.0)):
                        note("arc inside a curve, too little to tell")
                        i += 1
                        continue
                    # (EFF_SKETCH_ONCE: the very median just worked out above, of the same chords)
                    seg = seg_a if _SKETCH_ONCE else float(np.median(np.linalg.norm(P[i + 1:j + 1] - P[i:j], axis=1)))
                    zn = max(zone * lim, 0.25 * r * (1.0 - np.cos(min(0.5 * seg / r, 1.5))))
                    fades = False
                    for q, ch in ((i - 1, i - 1), (j + 1, j)):
                        if 0 <= q < mp and 0 <= ch < mp - 1 and not kind[ch]:
                            fades = fades or abs(float(norm1(P[q] - c)) - r) <= zn
                    if fades and _os.environ.get("DESIGN_SKETCH_FADE", "1") == "1":
                        note("arc fades")
                        i += 1
                        continue
                    kind[i:j] = 1
                    left += 1
                    i = j
                # a corner of the sketch inside the patch (the outline turns there far more than on either side) ends a
                # run: one smooth curve carried through a corner swings off the outline beside it
                corner = np.zeros(mp, dtype=bool)
                if mp > 4:
                    bf_ = np.r_[0.0, bend, 0.0]
                    prev_ = bf_[il][1:-1]
                    next_ = bf_[ir][1:-1]
                    corner[1:-1] = (bend > np.radians(10.0)) & (bend > 2.5 * np.maximum(prev_, next_))
                    for c_ in np.nonzero(corner)[0]:        # (one corner per span: the sharpest point in it)
                        if bf_[c_] < bf_[il[c_]:ir[c_] + 1].max() or (corner[il[c_]:c_].any() and bf_[c_] <= bf_[il[c_]:c_].max()):
                            corner[c_] = False
                if mp > 4 and corner.any() and _os.environ.get("DESIGN_SKETCH_CORNER_POINT", "1") == "1":
                    # (a corner is a point: the outline must turn there, or at the point either side, by the
                    # rule's own least bend; a bend that is only small turns summed over a span is a curve bending)
                    ev_ = P[1:] - P[:-1]
                    tv_ = np.zeros(mp)
                    tv_[1:-1] = np.abs(np.arctan2(ev_[:-1, 0] * ev_[1:, 1] - ev_[:-1, 1] * ev_[1:, 0], (ev_[:-1] * ev_[1:]).sum(1)))
                    for c_ in np.nonzero(corner)[0]:
                        if float(tv_[max(c_ - 1, 0):c_ + 2].max()) < np.radians(10.0):
                            corner[c_] = False
                            note("a bend no single point shows: no corner")
                if mp > 4 and _os.environ.get("DESIGN_SKETCH_TWO_CORNERS", "1") == "1":
                    # (a longer chord on a smooth curve turns less than its neighbours, never more: a chord three
                    # times as long as those beside it that turns sharply at both ends is a line between two corners)
                    for c_ in range(1, mp - 2):
                        if corner[c_] and corner[c_ + 1]:
                            continue
                        if (chord[c_] >= 3.0 * max(chord[c_ - 1], chord[c_ + 1])
                                and min(bf_[c_], bf_[c_ + 1]) > np.radians(10.0)
                                and bf_[c_] > 2.5 * bf_[c_ - 1] and bf_[c_ + 1] > 2.5 * bf_[c_ + 2]):
                            corner[c_] = corner[c_ + 1] = True
                            note("a long chord turning sharply at both ends: a line between two corners")
                if _os.environ.get("DESIGN_OUTLINE_STATED", "1") == "1" and mp >= 3:
                    # (a line or an arc that the outline's points state, quietly and up to a jump, is a line or an
                    # arc whatever the rules above made of its chords: see mmm/outline.py)
                    from . import outline as _outline
                    kind0_ = kind.copy()
                    got_ = None
                    if ahead_:
                        try:
                            if all(faults.clean(job_) for job_ in ahead_):
                                got_ = [job_.result() for job_ in ahead_]
                        except Exception as fault:
                            faults.caught(fault)
                            got_ = None
                        ahead_ = []
                    if got_ is not None:
                        kind, n_arc_, n_line_ = _outline.lay(kind, got_[0], got_[1])
                    else:
                        kind, n_arc_, n_line_ = _outline.overlay(P, kind, lim)
                    if _SKETCH_GROW == "check":
                        # (both ways: today's one-at-a-time stretches and the growing steps', and the patch's chord kinds)
                        Pf_ = np.asarray(P, dtype=float)
                        for fit_, least_ in ((_outline.arc_fit, 5), (_outline.line_fit, 3)):
                            grow_stats["stated"][0] += 1
                            grow_stats["stated"][1] += int(_outline.stated_pieces(Pf_, fit_, least_, lim, grow=False)
                                                           == _outline.stated_pieces(Pf_, fit_, least_, lim, grow=True))
                        kg_, _a, _l = _outline.lay(kind0_, _outline.stated_pieces(Pf_, _outline.arc_fit, 5, lim, grow=True),
                                                   _outline.stated_pieces(Pf_, _outline.line_fit, 3, lim, grow=True))
                        grow_stats["patch_kinds"][0] += 1
                        grow_stats["patch_kinds"][1] += int(np.array_equal(kg_, kind))
                    if _os.environ.get("EFF_SKETCH_PIECES_DUMP"):
                        # (measurement: this patch's stated pieces as used, and worked out here, with the points' hash)
                        import hashlib as _hl
                        import json as _js
                        Pd_ = np.ascontiguousarray(np.asarray(P, dtype=float))
                        here_ = [_outline.stated_pieces(Pd_, _outline.arc_fit, 5, lim), _outline.stated_pieces(Pd_, _outline.line_fit, 3, lim)]
                        with open(_os.environ["EFF_SKETCH_PIECES_DUMP"], "a") as fh_:
                            fh_.write(_js.dumps(dict(mp=int(mp), faces=int(len(faces)), P=_hl.sha1(Pd_.tobytes()).hexdigest(),
                                                     dtype=str(np.asarray(P).dtype), path="pool" if got_ is not None else "here",
                                                     used=[list(map(list, x)) for x in (got_ if got_ is not None else here_)],
                                                     here=[list(map(list, x)) for x in here_],
                                                     kind=_hl.sha1(np.ascontiguousarray(kind).tobytes()).hexdigest())) + "\n")
                    if _os.environ.get("DESIGN_PROFILE_DUMP") and len(faces) > int(_os.environ.get("DESIGN_PROFILE_DUMP_MIN", "2000")):
                        # (trace only, profile surfaces 2026-11-21: the outline's points and each chord's kind before
                        # and after the stated lines and arcs are laid over, for why a sketch profile stops short)
                        try:
                            _os.makedirs(_os.environ["DESIGN_PROFILE_DUMP"], exist_ok=True)
                            np.savez(_os.path.join(_os.environ["DESIGN_PROFILE_DUMP"], f"{_os.getpid()}_{len(faces)}_{int(np.argmax(np.abs(d)))}.npz"),
                                     P=P, kind0=kind0_, kind=kind, corner=corner, d=d, lim=lim, X=X, Q=Q, tri=V[F[faces]])
                        except Exception as e:
                            faults.caught(e)
                    for _ in range(n_arc_):
                        note("a chord of a stated arc: an arc")
                    for _ in range(n_line_):
                        note("a chord of a stated line: a line")
                # each run of curve chords: one extruded surface over the triangles wholly inside it
                fidx = np.searchsorted(vid, F[faces])
                fp = pid[fidx]
                lo, hi = fp.min(1), fp.max(1)
                near_all = ~far[fidx].any(1)
                if trace and len(faces) > 200:
                    made0, tris0 = made, tris
                    print(f"SKETCH1 patch: {len(faces)} tris, {mp} outline points, corners at {np.nonzero(corner)[0].tolist()} "
                          f"(bends {np.round(np.degrees(np.r_[0.0, bend, 0.0][corner]), 0).tolist()}), arc chords {int((kind == 1).sum())}, line chords {int((kind == 2).sum())}, "
                          f"triangles with a far corner {int((~near_all).sum())}, spanning more than 3 points {int((hi - lo > 3).sum())}", flush=True)
                a = 0
                while a < mp - 1:
                    if kind[a]:
                        a += 1
                        continue
                    b = a
                    while b < mp - 1 and not kind[b] and not (b > a and corner[b]):
                        b += 1
                    rf = faces[(lo >= a) & (hi <= b) & near_all]
                    a0, a = a, b
                    cur_run["run"] = (a0, b, mp, len(faces)) if len(faces) > 2000 else None
                    if len(rf) < min_tris or b - a0 < 2:
                        note("short run")
                        continue
                    if straight(P, a0, b):
                        note("a straight run: a flat face, not a curve")
                        continue
                    rv = np.unique(F[rf])
                    rv_loose = None
                    if not rows_mode and _os.environ.get("DESIGN_SKETCH_RUN_ROWS", "1") == "1":
                        # (whether the well stated corners span the outline is a question for each run: a patch that
                        # holds flat walls too has ends that aren't, and its curve's loose corners then drew the curve)
                        pos_r = np.searchsorted(vid, rv)
                        st_r = strong0[pos_r] & strong[pos_r]
                        if int(st_r.sum()) >= 4 and not st_r.all():
                            bR_ = bX[pos_r]
                            if float(np.linalg.norm(bR_[st_r].max(0) - bR_[st_r].min(0))) >= 0.9 * float(np.linalg.norm(bR_.max(0) - bR_.min(0))):
                                rv_loose = rv[~st_r]
                                rv = rv[st_r]
                                note("a run's loosely stated corners left out of its curve")
                    if rv_loose is None:
                        rv = rv[strong[np.searchsorted(vid, rv)]]
                    if len(rv) < 4:
                        note("short run")
                        continue
                    if b - a0 >= 3 and _os.environ.get("DESIGN_SKETCH_POOL", "1") == "1":
                        c_, r_, res_ = circle(P[a0:b + 1])
                        ts_ = turn_signs(P[a0:b + 1])
                        if res_ <= lim and (ts_ > 0).any() != (ts_ < 0).any():
                            note("a run all on one circle: set aside to be pooled")
                            pending.append((rf, rv))
                            continue
                    if b - a0 >= 3 and len(rv) >= 5 and _os.environ.get("DESIGN_SKETCH_RUN_CIRCLE", "1") == "1":
                        # (the same corners and the same tolerance the spline below would get; the simpler curve
                        # wins the tie)
                        uc_, vc_ = perp_basis(d)
                        Qc_ = np.c_[V[rv] @ uc_, V[rv] @ vc_]
                        cc2_, rc2_, res2_ = circle(Qc_)
                        tsc_ = turn_signs(P[a0:b + 1])
                        near_c = True
                        if rv_loose is not None and len(rv_loose):
                            Ql_ = np.c_[V[rv_loose] @ uc_, V[rv_loose] @ vc_]
                            near_c = float(np.abs(np.linalg.norm(Ql_ - cc2_, axis=1) - rc2_).max()) <= self.tol_mid
                        if res2_ <= fit_tol and near_c and 0.0 < rc2_ <= 1e4 * float(np.linalg.norm(Qc_.max(0) - Qc_.min(0))):
                            if res2_ <= lim and _os.environ.get("DESIGN_SKETCH_POOL", "1") == "1":
                                note("a run on one circle by the corners its curve would use: set aside to be pooled")
                                pending.append((rf, rv))
                            else:
                                note("a run one circle fits as well as a spline would: not told apart, left as it was")
                            continue
                    if _os.environ.get("DESIGN_SKETCH_TWO_PIECES", "1") == "1":
                        def simple_(Pp):
                            """Whether one line or one circle passes these outline points within the exact limit."""
                            if len(Pp) <= 2:
                                return True
                            c0_ = Pp - Pp.mean(0)
                            if float(np.abs(c0_ @ np.linalg.svd(c0_, full_matrices=False)[2][1]).max()) <= lim:
                                return True
                            cc_, rr_, _res = circle(Pp)
                            return bool(np.isfinite(rr_) and float(np.abs(np.linalg.norm(Pp - cc_, axis=1) - rr_).max()) <= lim)

                        def two_(Pp):
                            k_ = 2
                            while k_ < len(Pp) and simple_(Pp[:k_ + 1]):
                                k_ += 1
                            return simple_(Pp[k_ - 1:])

                        Pr_ = np.asarray(P[a0:b + 1], dtype=float)
                        if two_(Pr_) or two_(Pr_[::-1]):
                            note("a run two lines or circles pass through: not told apart, left as it was")
                            continue
                    if b - a0 == mp - 1 and whole_loop:
                        note("a whole loop with no arc or line in it")
                        continue
                    if b - a0 == mp - 1:
                        s2 = surf
                    else:
                        try:
                            s2 = fit(mot, d, rf, V[rv])
                        except Exception as fault:
                            faults.caught(fault)
                            continue
                    if s2 is not None and not s2.curve.closed and _os.environ.get("DESIGN_SKETCH_CHORDS", "1") == "1":
                        # A chord the curve stands off: the mesh says the wall is flat between these two outline
                        # points (a mesher leaves no chord further from its surface than its tolerance), and the curve
                        # drawn through the run's points bulges away from it. So the chord is not part of this curve:
                        # it is a line of the sketch stated by its two ends only, which the three-point test above
                        # can't see. It is marked a line, and the runs either side of it are fitted on their own.
                        # (each outline point where it stands, at the run's middle height; a chord's middle between)
                        bA_ = Xall - np.outer(Xall @ d, d)
                        rep_ = np.zeros((mp, 3))
                        cnt_ = np.bincount(pid, minlength=mp).astype(float)
                        for k_ in range(3):
                            rep_[:, k_] = np.bincount(pid, weights=bA_[:, k_], minlength=mp) / np.maximum(cnt_, 1.0)
                        mid_ = 0.5 * (rep_[a0:b] + rep_[a0 + 1:b + 1]) + d * float((V[rv] @ d).mean())
                        dm_ = np.abs(s2.distance(mid_))
                        tb_ = np.nonzero((dm_ > self.tol_mid) & (cnt_[a0:b] > 0) & (cnt_[a0 + 1:b + 1] > 0))[0]
                        if tb_.size:
                            # (only a chord the mesh has as an edge says the wall is flat there: two outline points
                            # next to each other with no edge between them are a gap in what was gathered)
                            in_ = np.zeros(len(V) + 1, dtype=np.int64) - 1
                            in_[vid] = pid
                            pe_ = in_[F[(in_[F] >= 0).sum(1) >= 2]]
                            is_edge = np.zeros(mp, dtype=bool)
                            for e0_, e1_ in ((0, 1), (1, 2), (2, 0)):
                                u_, w_ = pe_[:, e0_], pe_[:, e1_]
                                ok_e = (u_ >= 0) & (w_ >= 0) & (np.abs(u_ - w_) == 1)
                                is_edge[np.minimum(u_, w_)[ok_e]] = True
                            tb_ = tb_[is_edge[a0 + tb_]]
                        if tb_.size and bool((kind[a0 + tb_] != 2).any()):
                            kind[a0 + tb_] = 2
                            note("a chord the curve stands off: a line stated by its two ends")
                            if trace:
                                print(f"SKETCH1 chords: {len(rf)} tris, run {a0}-{b} of {mp} points; {tb_.size} chord(s) with a middle off (worst {float(dm_.max()):.2e}), line chords now {np.nonzero(kind == 2)[0].tolist()}", flush=True)
                            left += 1
                            a = a0
                            continue
                    d2 = np.abs(s2.distance(V[rv])) if s2 is not None and not s2.curve.closed else None
                    if d2 is None or float(np.percentile(d2, 99)) > fit_tol or float(d2.max()) > 4.0 * fit_tol:
                        note("run off")
                        if trace:
                            if d2 is not None and len(rv) > 20:
                                wi = np.argsort(-d2)[:4]
                                for w_ in wi:
                                    pos = int(np.searchsorted(vid, rv[w_]))
                                    nbt = np.nonzero((F == rv[w_]).any(1))[0]
                                    print(f"SKETCH1    worst corner {rv[w_]} off {d2[w_]:.2e} height {float(V[rv[w_]] @ d):.3f} on_cut {bool(on_cut[pos])} ruled {bool(ruled[pos])} "
                                          f"group size {int((ginv == ginv[pos]).sum())} span {float((gmax - gmin)[ginv[pos]]):.3f}; its triangles: {len(nbt)}, in patch {int(np.isin(nbt, faces).sum())}, "
                                          f"in run {int(np.isin(nbt, rf).sum())}, big flat {int(bigflat[nbt].sum())}, tiny {int(self.tiny[nbt].sum())}, |n.d| {np.round(np.abs(fn[nbt] @ d), 3).tolist()}", flush=True)
                            print(f"SKETCH1 run off: {len(rf)} tris, {b - a0 + 1} outline points of {mp}, none {s2 is None}, closed {s2 is not None and s2.curve.closed}, "
                                  f"p99 {float(np.percentile(d2, 99)) if d2 is not None else -1:.2e} max {float(d2.max()) if d2 is not None else -1:.2e} limit {fit_tol:.2e}", flush=True)
                        continue
                    if rv_loose is not None and len(rv_loose) and float(np.abs(s2.distance(V[rv_loose])).max()) > self.tol_mid:
                        note("run off")     # (a loosely stated corner only has to be near, and this one isn't)
                        continue
                    T = V[F[rf]]
                    M = ((T + np.roll(T, -1, axis=1)) / 2).reshape(-1, 3)
                    if float(np.abs(s2.distance(M)).max()) > self.tol_mid:
                        note("middles off")
                        if trace:
                            dm_ = np.abs(s2.distance(M))
                            ch_ = np.linalg.norm(P[a0 + 1:b + 1] - P[a0:b], axis=1)
                            print(f"SKETCH1 middles off: {len(rf)} tris, {b - a0 + 1} outline points, worst middle {float(dm_.max()):.2e} p90 {float(np.percentile(dm_, 90)):.2e} "
                                  f"limit {self.tol_mid:.2e} tol {self.tol:.2e}; chords {float(ch_.min()):.3f}-{float(ch_.max()):.3f}, bend max {float(np.degrees(bend[a0:max(b - 1, a0 + 1)].max())):.1f} deg", flush=True)
                        continue
                    need_ = int(_os.environ.get("DESIGN_SKETCH_RULED_MIN", str(TIER_CORNERS)))
                    if need_ and _os.environ.get("DESIGN_SKETCH_TWO_ROWS", "1") == "1":
                        # (a wall between two cuts square to the direction states it by its two end loops: both lie
                        # on the one curve, though no edge of the mesh runs from one to the other along it)
                        hc_ = V[np.unique(F[rf])] @ d
                        if (len(np.unique(np.round(hc_ / max(lim, 1e-12)))) == 2
                                and float(np.abs(s2.distance(V[np.unique(F[rf])])).max()) <= fit_tol):
                            need_ = 0
                            note("stated by its two end rows")
                    if need_ and int(ruled[np.searchsorted(vid, np.unique(F[rf]))].sum()) < need_:
                        # (the direction is stated by edges along it: a cone's sliver or a leaning cylinder has none)
                        rows_ok, s2_rows = False, None
                        if _SKETCH_ROWS_STATE or _os.environ.get("DESIGN_PROFILE_NOTES"):
                            # (DESIGN_SKETCH_ROWS_STATE) or by its corners' heights, where the mesh runs no edge along it
                            # (a staggered triangulation, every corner at its own height: 00004391 has 2,007 heights for
                            # 2,008 corners): the curve fitted on the lower half of the heights holds the upper half
                            # within the sketch's curve limit, as a cone's or a leaning cylinder's drifting silhouette
                            # doesn't, a refit on all its corners holds them all, and no one simpler surface holds the
                            # run (the simpler wins the tie, as for a circle). Census of 57 parts (freeform/profile/
                            # SKETCH_STOP.md): 131 refused runs, 55 on designer extrusions.
                            uv_r = np.unique(F[rf])
                            h_r = V[uv_r] @ d
                            hm_r = float(np.median(h_r))
                            up_r = uv_r[h_r > hm_r]
                            rf_lo = rf[(V[F[rf]] @ d <= hm_r).all(1)]
                            up_o = all_o = np.inf
                            simple_r = None
                            try:
                                if len(rf_lo) >= min_tris and int((h_r <= hm_r).sum()) >= 5 and len(up_r):
                                    s_lo_ = fit(mot, d, rf_lo, V[uv_r[h_r <= hm_r]])
                                    if s_lo_ is not None:
                                        up_o = float(np.abs(s_lo_.distance(V[up_r])).max())
                                if up_o <= fit_tol:
                                    s2_rows = fit(mot, d, rf, V[uv_r])
                                    if s2_rows is not None:
                                        all_o = float(np.abs(s2_rows.distance(V[uv_r])).max())
                                if up_o <= fit_tol and all_o <= fit_tol:
                                    simple_r = self._revolved_analytic(rf)
                                    rows_ok = simple_r is None
                            except Exception as e:
                                faults.caught(e)
                            if _os.environ.get("DESIGN_PROFILE_NOTES"):
                                print(f"SKETCH1 rows test: run {a0}-{b}, {len(rf)} tris: upper half off {up_o / lim:.2f}, all corners off {all_o / lim:.2f} "
                                      f"limits (curve limit {fit_tol / lim:.1f}); one simple surface {getattr(simple_r, 'kind', None)}; admitted {rows_ok}", flush=True)
                    if need_ and int(ruled[np.searchsorted(vid, np.unique(F[rf]))].sum()) < need_ and _SKETCH_ROWS_STATE and rows_ok:
                        note("the direction stated by its corners' heights")
                        s2 = s2_rows
                    elif need_ and int(ruled[np.searchsorted(vid, np.unique(F[rf]))].sum()) < need_:
                        note("the direction isn't stated: too few edges along it")
                        if _os.environ.get("DESIGN_PROFILE_NOTES"):
                            # (trace only: what the refused run has: ruled corners, heights, rows, and how far its
                            # corners lie from the extruded curve)
                            uv_ = np.unique(F[rf])
                            h_ = V[uv_] @ d
                            print(f"SKETCH1 unstated: run {a0}-{b} of {mp}, {len(rf)} tris, {len(uv_)} corners, ruled "
                                  f"{int(ruled[np.searchsorted(vid, uv_)].sum())} (need {need_}), height span {float(np.ptp(h_)):.3f} of the patch's "
                                  f"{float(np.ptp(V[np.unique(F[faces])] @ d)):.3f}, rows {len(np.unique(np.round(h_ / max(lim, 1e-12))))}, "
                                  f"corners off the curve max {float(np.abs(s2.distance(V[uv_])).max()) / lim:.2f} limits", flush=True)
                            # the half-height test: the curve fitted on the corners of the lower half of the heights,
                            # and the upper half's corners measured to it; and a refit on all the run's corners
                            hm_ = float(np.median(h_))
                            low_ = uv_[h_ <= hm_]
                            up_ = uv_[h_ > hm_]
                            rf_low = rf[(V[F[rf]] @ d <= hm_).all(1)]
                            up_off = all_off = np.nan
                            try:
                                if len(rf_low) >= min_tris and len(low_) >= 5 and len(up_):
                                    s_lo = fit(mot, d, rf_low, V[low_])
                                    if s_lo is not None:
                                        up_off = float(np.abs(s_lo.distance(V[up_])).max()) / lim
                                s_all = fit(mot, d, rf, V[uv_])
                                if s_all is not None:
                                    all_off = float(np.abs(s_all.distance(V[uv_])).max()) / lim
                            except Exception as e:
                                faults.caught(e)
                            print(f"SKETCH1 unstated half test: upper half off the lower half's curve max {up_off:.2f} limits; refit on all corners max {all_off:.2f} limits; fit_tol {fit_tol / lim:.1f} limits", flush=True)
                            if _os.environ.get("DESIGN_PROFILE_DUMP"):
                                try:
                                    _os.makedirs(_os.environ["DESIGN_PROFILE_DUMP"], exist_ok=True)
                                    np.savez(_os.path.join(_os.environ["DESIGN_PROFILE_DUMP"], f"unstated_{_os.getpid()}_{a0}_{b}_{len(rf)}.npz"),
                                             cen=cen[rf], d=d, up_off=up_off, all_off=all_off, lim=lim, fit_tol=fit_tol,
                                             ruled=int(ruled[np.searchsorted(vid, uv_)].sum()), span=float(np.ptp(h_)))
                                except Exception as e:
                                    faults.caught(e)
                        continue
                    s2.locked = True
                    s2.stated = True        # (drawn through corners that lie on it: the design, whatever its type)
                    sense2 = self.sense_of(s2, rf)
                    # The surface then takes in the free triangles beside it whose corners lie on it, whichever way
                    # they were cut: beside a curved cut a mesher lays no rows along the direction, and such triangles
                    # stand too far off it to have been gathered above. A band of a torus's waist stays out: its
                    # corners at other heights lie off the outline.
                    grown = [rf]
                    rec["read"] = True      # (from here the labels and what earlier surfaces took are read)
                    seen = np.zeros(nf, dtype=bool)
                    seen[rf] = True
                    front = rf
                    while front.size:
                        cand = np.unique(nb[front].reshape(-1))
                        cand = cand[cand >= 0]
                        cand = cand[~seen[cand] & takeable[self.label[cand]] & ~taken[cand] & ~bigflat[cand] & ~self.tiny[cand]]
                        if not cand.size:
                            break
                        seen[cand] = True
                        dc = np.abs(s2.distance(V[F[cand]].reshape(-1, 3))).reshape(-1, 3).max(1)
                        cs_ = (s2.normal(cen[cand]) * fn[cand]).sum(1) * sense2
                        Tm = V[F[cand]]
                        dm = np.abs(s2.distance(((Tm + np.roll(Tm, -1, axis=1)) / 2).reshape(-1, 3))).reshape(-1, 3).max(1)
                        if rows_mode:
                            d3 = np.abs(s2.distance(V[F[cand]].reshape(-1, 3))).reshape(-1, 3)
                            okc = (d3.min(1) <= fit_tol) & (dc <= self.tol_mid) & (cs_ >= self.cos_ok[cand]) & (dm <= self.tol_mid)
                            if _SKETCH_GROW_ALONG:
                                # (a loosely stated triangle is one of the outline's own only if it stands along the
                                # direction as the gathered ones do; one tilted further with a corner off the surface
                                # is the next surface's first row: on a cam's spline side, the fillet's first row was
                                # taken, 0.02 mm off at its far corners, and the fillet left could no longer be swept)
                                okc &= (d3.max(1) <= fit_tol) | (np.abs(fn[cand] @ d) < along)
                        else:
                            okc = (dc <= fit_tol) & (cs_ >= self.cos_ok[cand]) & (dm <= self.tol_mid)
                        front = cand[okc]
                        if front.size:
                            grown.append(front)
                    rf = np.concatenate(grown)
                    if trace:
                        was = {}
                        for l_ in self.label[rf].tolist():
                            k_ = "free" if l_ < 0 else f"{self.regions[l_].prim.kind}{' locked' if _locked(self.regions[l_].prim) else ''}{' exact' if getattr(self.regions[l_].prim, 'exact', None) is not None else ''}"
                            was[k_] = was.get(k_, 0) + 1
                        nbl = np.unique(self.label[nb[rf].reshape(-1)[nb[rf].reshape(-1) >= 0]])
                        near_ = []
                        cv_ = V[np.unique(F[rf])]
                        for l_ in nbl.tolist():
                            if l_ >= 0 and l_ < len(self.regions) and getattr(self.regions[l_].prim, "exact", None) is not None:
                                dd_ = np.abs(self.regions[l_].prim.distance(cv_))
                                near_.append(f"{self.regions[l_].prim.kind}({len(self.regions[l_].faces)} tris): corners median {float(np.median(dd_)):.1e} max {float(dd_.max()):.1e}")
                        print(f"SKETCH1 made: {len(rf)} tris along {np.round(d, 3).tolist()}, were {was}; exact neighbours: {near_}; limit {lim:.1e}; |n.d| max {float(np.abs(fn[rf] @ d).max()):.4f}", flush=True)
                    if gate_log:
                        print(f"SKETCHGATE made {_time.perf_counter():.4f} {len(rf)} tris, from the patch of {gate_comp(faces)}", flush=True)
                    self.label[rf] = len(self.regions)
                    self.regions.append(Region(s2, rf, sense2))
                    takeable = np.r_[takeable[:-1], False, True]
                    taken[rf] = True
                    made += 1
                    tris += len(rf)
                    if _os.environ.get("DESIGN_SKETCH_DUMP"):
                        np.save(_os.path.join(_os.environ["DESIGN_SKETCH_DUMP"], f"R_{made:03d}_{len(rf)}.npy"), np.r_[d[None], cen[rf]])
                    if trace and len(faces) > 200:
                        print(f"SKETCH1    run {a0}-{b}: {len(rf)} triangles after growing", flush=True)
            if kept is not None:
                keep_last()
            # The runs set aside along this direction: those whose corners together lie on one circle to the stated
            # accuracy are one cylinder. One short arc gives its radius only roughly; several, apart from each other,
            # that agree to the last digit are no accident. A run that agrees with no other is left free.
            if pending:
                u_, v_ = perp_basis(d)
                pts_ = [np.c_[V[rv_] @ u_, V[rv_] @ v_] for _rf, rv_ in pending[:500]]
                left_ = sorted(range(len(pts_)), key=lambda i_: -len(pts_[i_]))
                while left_:
                    S_ = [left_.pop(0)]
                    Qs = pts_[S_[0]]
                    grew = True
                    while grew:
                        grew = False
                        for j_ in list(left_):
                            Qj = np.r_[Qs, pts_[j_]]
                            if circle(Qj)[2] <= lim:
                                S_.append(j_)
                                left_.remove(j_)
                                Qs = Qj
                                grew = True
                    c_, r_, res_ = circle(Qs)
                    ang_ = np.degrees(np.arctan2(Qs[:, 1] - c_[1], Qs[:, 0] - c_[0]))
                    spread = 2.0 * len(np.unique(np.floor(ang_ / 2.0)))        # degrees of the circle with corners on it
                    if len(S_) < 2 or spread < 15.0:
                        note("a lone short arc: left free")
                        continue
                    prim = Cylinder(u_ * c_[0] + v_ * c_[1], d, r_)
                    prim.exact = lim
                    prim.locked = True
                    rf = np.concatenate([pending[i_][0] for i_ in S_])
                    sense2 = self.sense_of(prim, rf)
                    grown = [rf]
                    rec["read"] = True      # (from here the labels and what earlier surfaces took are read)
                    seen = np.zeros(nf, dtype=bool)
                    seen[rf] = True
                    front = rf
                    while front.size:
                        cand = np.unique(nb[front].reshape(-1))
                        cand = cand[cand >= 0]
                        cand = cand[~seen[cand] & takeable[self.label[cand]] & ~taken[cand] & ~bigflat[cand] & ~self.tiny[cand]]
                        if not cand.size:
                            break
                        seen[cand] = True
                        dc = np.abs(prim.distance(V[F[cand]].reshape(-1, 3))).reshape(-1, 3).max(1)
                        cs_ = (prim.normal(cen[cand]) * fn[cand]).sum(1) * sense2
                        front = cand[(dc <= fit_tol) & (cs_ >= self.cos_ok[cand])]
                        if front.size:
                            grown.append(front)
                    rf = np.concatenate(grown)
                    if trace:
                        print(f"SKETCH1 pooled cylinder: {len(S_)} short arcs, {len(Qs)} corners, radius {r_:.5f}, worst corner {res_:.1e} (limit {lim:.1e}), "
                              f"{spread:.0f} degrees of the circle seen, {len(rf)} triangles", flush=True)
                    self.label[rf] = len(self.regions)
                    self.regions.append(Region(prim, rf, sense2))
                    takeable = np.r_[takeable[:-1], False, True]
                    taken[rf] = True
                    pooled_n += 1
                    pooled_t += len(rf)
        if gate_log:
            print(f"SKETCHGATE end {_time.perf_counter():.4f} made {made} pooled {pooled_n} dirs {len(dirs)}", flush=True)
        if _SKETCH_TRIOS == "check":
            print(f"SKTRIO check: the same trio both ways {trio_stats[1]} of {trio_stats[0]}", flush=True)
        if _SKETCH_GROW == "check":
            print(f"SKLIN check (the same answer both ways / starts): arcs {grow_stats['arcs'][1]}/{grow_stats['arcs'][0]}, "
                  f"lines {grow_stats['lines'][1]}/{grow_stats['lines'][0]}, stated {grow_stats['stated'][1]}/{grow_stats['stated'][0]}, "
                  f"patches' stated kinds {grow_stats['patch_kinds'][1]}/{grow_stats['patch_kinds'][0]}", flush=True)
        if pooled_n:
            self.report.log(f"SKETCH pooled: {pooled_n} cylinder(s) from short arcs that agree, {pooled_t} triangles") if hasattr(self, "report") else None
        if trace:
            print("SKETCH1 dirs", len(dirs), "triangles", nf, "made", made, "holding", tris, "arcs/lines left", left, "why not:", why, flush=True)
        if made or pooled_n:
            self._faces_from_labels()
        if _SKETCH_LOG:
            print(f"EFF sketch: {_time.perf_counter() - t_sketch:.1f} s, {len(dirs)} directions, {n_patches} patches, "
                  f"{n_kept} of them kept from an earlier segmentation, {n_ahead} with their stated pieces searched in the "
                  f"workers; {made} made, {left} arcs and lines left", flush=True)
        return made, tris, left

    def _sketch_key(self, sf_lab, settings):
        """(EFF_SKETCH_KEPT) What a sketch patch's analysis reads besides the patch and the direction, as one key:
        the mesh, its flat groups, the tolerances, the limits and marks worked out before the sketch, the settings."""
        import hashlib
        h = hashlib.blake2b(digest_size=20)
        for a_ in (self.V, self.F, sf_lab, self.tiny, getattr(self, "lone", None), getattr(self, "loose_v", None),
                   getattr(self, "loose_cand", None)):
            h.update(b"-" if a_ is None else np.ascontiguousarray(a_).tobytes())
            h.update(b"|")
        h.update(repr((float(self.tol), float(self.exact_lim), float(self.tol_mid), float(self.tol_sag),
                       float(self.cos_chord), float(self.cos_extent), bool(self.scan), bool(getattr(self, "_strict", False)),
                       bool(getattr(self, "tiers", False)), settings,
                       sorted((k_, v_) for k_, v_ in _os.environ.items() if k_.startswith(("DESIGN_", "EFF_"))))).encode())
        return h.hexdigest()

    def _stated_extrusions(self, along=0.05, sharp_deg=30.0, min_tris=6):
        """Measurement prototype (2026-11-11), not for merging. A profile pushed along a design direction, found by
        its corners. For each direction (the file's axes, the biggest exact planes' normals), the triangles no exact
        or locked surface holds and that stand nearly along it are gathered into smooth patches. A patch is an
        extrusion when, seen along the direction, every one of its corners falls on one curve (within four times the
        mesh's stated accuracy): the curve through them, pushed along the direction, is then its one surface, in
        place of the pieces fitted there. A band at a torus's waist fails: its corners at other heights lie off the
        curve. Returns (surfaces made, triangles in them)."""
        from scipy import sparse
        from scipy.sparse.csgraph import connected_components

        from .sweep import Motion, fit_swept

        V, F, fn, fa, nb = self.V, self.F, self.fn, self.fa, self.nb
        lim = self.exact_lim
        fit_tol = 4.0 * lim
        dirs = [np.eye(3)[k] for k in range(3)]
        planes = [r for r in self.regions if r.kind == "plane" and getattr(r.prim, "exact", None) is not None and len(r.faces)]
        for r in sorted(planes, key=lambda r: -float(fa[np.asarray(r.faces, dtype=np.int64)].sum()))[:8]:
            d = fn[int(np.asarray(r.faces)[0])]
            if all(abs(float(d @ e)) < 1.0 - 1e-9 for e in dirs):
                dirs.append(d)
        held = np.array([getattr(r.prim, "exact", None) is not None or bool(_locked(r.prim)) for r in self.regions] + [False])
        cen = V[F].mean(1)
        nf = len(F)
        rows = np.repeat(np.arange(nf), 3)
        cols = nb.reshape(-1)
        ok_edge = cols >= 0
        ok_edge[ok_edge] = (fn[rows[ok_edge]] * fn[cols[ok_edge]]).sum(1) >= np.cos(np.radians(sharp_deg))
        made = tris = 0
        why = {}
        taken = np.zeros(nf, dtype=bool)
        for d in dirs:
            free = ~held[self.label] & ~taken & (np.abs(fn @ d) < along) & ~self.tiny
            m = ok_edge & free[rows] & free[np.maximum(cols, 0)]
            G = sparse.coo_matrix((np.ones(int(m.sum()), np.int8), (rows[m], cols[m])), shape=(nf, nf))
            _, comp = connected_components(G, directed=False)
            comp = np.where(free, comp, -1)
            order = np.argsort(comp, kind="stable")
            order = order[comp[order] >= 0]
            if not order.size:
                continue
            starts = np.r_[0, np.nonzero(np.diff(comp[order]))[0] + 1, order.size]
            for k in range(len(starts) - 1):
                faces = order[starts[k]:starts[k + 1]]
                if len(faces) < min_tris:
                    why['small'] = why.get('small', 0) + 1
                    continue
                vid = np.unique(F[faces])
                X = V[vid]
                # (a flat wall is a plane, not a curve)
                c = X - X.mean(0)
                if float(np.linalg.svd(c, compute_uv=False)[-1]) <= lim * np.sqrt(len(X)):
                    why['flat'] = why.get('flat', 0) + 1
                    continue
                mot = Motion("extrusion", cen[faces].mean(0), d)
                try:
                    surf, dev = fit_swept(cen[faces], fn[faces], fa[faces], fit_tol, X=X, motion=mot)
                except Exception as fault:
                    faults.caught(fault)
                    continue
                if surf is None or surf.curve.closed:
                    why['no curve' if surf is None else 'closed'] = why.get('no curve' if surf is None else 'closed', 0) + 1
                    continue
                if float(np.abs(surf.distance(X)).max()) > fit_tol:
                    why['corners off'] = why.get('corners off', 0) + 1
                    if _os.environ.get('DESIGN_AUDIT_TRACE'):
                        print(f'SKETCH off: {len(faces)} tris, corners {len(X)}, worst {float(np.abs(surf.distance(X)).max()):.2e}, p99 {dev:.2e}, limit {fit_tol:.2e}', flush=True)
                    continue
                T = V[F[faces]]
                M = ((T + np.roll(T, -1, axis=1)) / 2).reshape(-1, 3)
                if float(np.abs(surf.distance(M)).max()) > self.tol_mid:
                    why['middles off'] = why.get('middles off', 0) + 1
                    continue
                self.label[faces] = len(self.regions)
                self.regions.append(Region(surf, faces, self.sense_of(surf, faces)))
                held = np.r_[held[:-1], True, False]      # (the new surface holds its triangles; the last entry stays for label -1)
                taken[faces] = True
                made += 1
                tris += len(faces)
        if _os.environ.get('DESIGN_AUDIT_TRACE'):
            print('SKETCH dirs', len(dirs), 'triangles', nf, 'why not:', why, 'made', made, 'holding', tris, flush=True)
        if made:
            self._faces_from_labels()
            self._rebuild_regions(refit=False, merge=False)
        return made, tris

    def _tier_restore(self):
        """Before the leftovers are made freeform: a tier 1 triangle a later step gave to another surface goes back
        to a neighbouring tier 1 surface its corners lie on. Returns how many went back."""
        back = 0
        for _pass in range(200):
            exact = np.array([getattr(r.prim, "exact", None) is not None for r in self.regions] + [False])
            stray = np.nonzero(self.tier1 & ~exact[self.label])[0]
            if not stray.size:
                break
            nbl = np.where(self.nb[stray] >= 0, self.label[np.maximum(self.nb[stray], 0)], -1)
            took = 0
            for q in np.unique(nbl[nbl >= 0]):
                if not exact[q]:
                    continue
                o = self.regions[int(q)]
                cand = stray[(nbl == q).any(1)]
                cand = cand[~exact[self.label[cand]]]
                if not cand.size:
                    continue
                ok = self.accept(o.prim, o.sense, cand)
                self.label[cand[ok]] = int(q)
                took += int(ok.sum())
            if not took:
                break
            back += took
        if back:
            self._faces_from_labels()
            self._rebuild_regions(refit=False)
        return back

    def accept(self, prim, sense, faces, tol=None):
        tol = self.tol if tol is None else tol
        d, cs = self.face_error(prim, sense, faces)
        return (d <= tol) & (cs >= self.cos_ok[faces])

    def region_points(self, faces, with_weights=False):
        """Vertices of faces with normals averaged over these faces only.

        With ``with_weights`` also returns per-vertex weights: the mesh area
        each vertex represents (a third of its incident face areas)."""
        Fs = self.F[faces]
        vid, inv = np.unique(Fs.reshape(-1), return_inverse=True)
        if self.__dict__.get("_corner_memo") is not None:
            self._corners_keep(faces, vid)      # (EFF_SOLVE_ONCE: the same corners as _corners(faces) gives)
        inv = inv.reshape(-1, 3)
        N = np.zeros((len(vid), 3))
        w = (self.fn[faces] * self.fa[faces, None])
        for k in range(3):
            np.add.at(N, inv[:, k], w)
        ln = np.linalg.norm(N, axis=1)
        ok = ln > 0
        N[ok] /= ln[ok, None]
        if not with_weights:
            return self.V[vid], N, ok
        W = np.zeros(len(vid))
        a3 = self.fa[faces] / 3.0
        for k in range(3):
            np.add.at(W, inv[:, k], a3)
        W = np.maximum(W, 1e-12 * max(W.max(), 1e-30))
        return self.V[vid], N, ok, W

    def sense_of(self, prim, faces):
        # (the triangles' centres, worked out once per mesh: the same numbers as V[F[faces]].mean(1))
        cen = getattr(self, "_cen_all", None)
        if cen is None or len(cen) != len(self.F) or self._cen_of is not self.V:
            cen = self._cen_all = self.V[self.F].mean(1)
            self._cen_of = self.V
        P = cen[faces]
        s = (prim.normal(P) * self.fn[faces]).sum(1) @ self.fa[faces]
        return 1.0 if s >= 0 else -1.0

    def grow(self, prim, sense, seed, refit=True):
        stamp = self._new_stamp()
        st = self._stamp
        st[seed] = stamp
        region = [seed]
        frontier = seed
        total = len(seed)
        refit_at = max(2 * total, 24)
        label = self.label
        reads = self.__dict__.get("_reads")
        while frontier.size:
            cand = self.nb[frontier].reshape(-1)
            cand = cand[cand >= 0]
            if not cand.size:
                break
            cand = np.unique(cand)
            if reads is not None:
                reads.append(cand)
            opn = self.__dict__.get("_open_too")
            cand = cand[((label[cand] < 0) | opn[cand] if opn is not None else label[cand] < 0) & (st[cand] != stamp)]
            if not cand.size:
                break
            ok = self.accept(prim, sense, cand)
            new = cand[ok]
            st[new] = stamp
            if new.size:
                region.append(new)
            frontier = new
            total += new.size
            if (refit and (prim.kind != "plane" or self.refit_planes) and total >= refit_at
                    and getattr(prim, "exact", None) is None):
                allf = np.concatenate(region)
                P, N, _, W = self.region_points(allf, True)
                p2 = prim.refit(P, N, W)
                if p2 is not None and not getattr(p2, "degenerate", lambda e: False)(self.ext):
                    okall = self.accept(p2, sense, allf)
                    if okall.mean() > 0.995:
                        prim = p2
                refit_at = 2 * total
        return np.concatenate(region), prim

    def neighbourhood(self, seed, min_verts=30, max_faces=1200, max_layers=8, min_layers=2, min_spread_deg=12.0):
        """Smoothly connected unassigned faces around a seed.

        Grows ring by ring until the patch is big enough to pin down a curved
        surface: at least ``min_layers`` rings, ``min_verts`` vertices and a
        normal spread of ``min_spread_deg`` (two rings of a torus or three
        strips of a cylinder are not enough to tell surface types apart).
        """
        stamp = self._new_stamp()
        st = self._stamp
        st[seed] = stamp
        out = [seed]
        frontier = seed
        total = len(seed)
        layers = 0
        nref = self.fn[seed[np.argmax(self.fa[seed])]]
        min_cos = 1.0
        cos_spread = np.cos(np.radians(min_spread_deg))
        reads = self.__dict__.get("_reads")
        opn = self.__dict__.get("_open_too") if _CLAIM_SEES_OPEN else None
        while frontier.size and layers < max_layers and total < max_faces:
            layers += 1
            src = np.repeat(frontier, 3)
            cand = self.nb[frontier].reshape(-1)
            m = cand >= 0
            src, cand = src[m], cand[m]
            if reads is not None:
                reads.append(cand)
            m = ((self.label[cand] < 0) | opn[cand] if opn is not None else self.label[cand] < 0) & (st[cand] != stamp)
            src, cand = src[m], cand[m]
            if not cand.size:
                break
            cs = (self.fn[src] * self.fn[cand]).sum(1)
            m = (cs >= self.cos_smooth) | self.unsure[cand] | self.unsure[src]
            cand = np.unique(cand[m])
            if not cand.size:
                break
            st[cand] = stamp
            out.append(cand)
            frontier = cand
            total += cand.size
            ok = ~self.unsure[cand]
            if ok.any():
                min_cos = min(min_cos, float((self.fn[cand[ok]] @ nref).min()))
            if layers >= min_layers and min_cos <= cos_spread:
                if len(np.unique(self.F[np.concatenate(out)])) >= min_verts:
                    break
        return np.concatenate(out)

    # --- main -----------------------------------------------------------
    def run(self):
        t_run = _time.perf_counter()
        V, F, fn, fa = self.V, self.F, self.fn, self.fa
        tol = self.tol
        fine = min(tol * 0.05, 2e-6 * self.ext)
        sf_lab, sf_planes = planar_regions(V, F, self.topo, fn, fa, max(fine, 1e-9))
        self.sf_lab = sf_lab
        order_sf = np.argsort(sf_lab, kind="stable")
        counts = np.bincount(sf_lab)
        self.lone = counts[sf_lab] == 1        # (patch 118: triangles flat with no neighbour, see face_error)
        if _SPAN_SINGLE:
            # ... and a pair flat together with only such triangles round it: on a round meshed with scattered corners
            # two neighbours now and then share a plane (corners mirrored on two circles; 20 of 2,172 triangles on
            # 00008354's rim). A designed flat (a hex socket's side, a flat on a shaft) borders other flats or
            # regular strips. Left out, the pair was a hole in the torus, and its edge spoilt the face.
            pair = np.nonzero(counts[sf_lab] == 2)[0]
            if pair.size:
                nbp = self.nb[pair]
                okn = (nbp < 0) | self.lone[np.maximum(nbp, 0)] | (sf_lab[np.maximum(nbp, 0)] == sf_lab[pair][:, None])
                bad_group = np.zeros(len(counts), dtype=bool)
                bad_group[sf_lab[pair[~okn.all(1)]]] = True
                self.lone = self.lone.copy()
                self.lone[pair[~bad_group[sf_lab[pair]]]] = True
        starts = np.r_[0, np.cumsum(counts)]
        sf_area = np.bincount(sf_lab, weights=fa)
        seeds = np.argsort(-sf_area, kind="stable")
        n_sf = len(seeds)
        rep = self.report
        self.tiers = _os.environ.get("DESIGN_TIERS") == "1"      # measurement switch, two tiers (2026-11-11), not for merging
        if self.tiers:
            self.exact_lim = float(_os.environ.get("DESIGN_CORNER_LIMIT") or self._stated_accuracy(sf_lab))
            self.loose_v = self._loose_corners(sf_lab) if _os.environ.get("DESIGN_LOOSE", "1") == "1" else None
            self.loose_cand = self.loose_v if _os.environ.get("DESIGN_LOOSE_SURFACE", "1") == "1" else None
            if self.loose_v is not None and _os.environ.get("DESIGN_LOOSE_MEASURE", "1") == "1":
                n_cross = int(self.loose_v.sum())
                seen_l, off_l = self._loose_measured()
                # (a tenth of them off the solved surfaces, on twenty or more measured: this mesh places them loosely)
                if seen_l >= 20 and off_l > 0.1 * seen_l:
                    rep.log(f"TIER1 {n_cross} of {len(V)} corners lie where two curved surfaces cross; {off_l} of {seen_l} "
                            f"measured stand off their surfaces: loosely stated")
                else:
                    self.loose_v = None
                    rep.log(f"TIER1 {n_cross} of {len(V)} corners lie where two curved surfaces cross; {off_l} of {seen_l} "
                            f"measured stand off their surfaces: stated like the rest")
            elif self.loose_v is not None:
                rep.log(f"TIER1 {int(self.loose_v.sum())} of {len(V)} corners lie where two curved surfaces cross: loosely stated")
            if _os.environ.get("DESIGN_SKETCH") == "1":
                n_sk, t_sk, n_arc = self._sketch_first(sf_lab)
                rep.log(f"SKETCH first: {n_sk} extruded curve(s) hold {t_sk} triangles; {n_arc} arc(s) and line(s) in "
                        f"their outlines left to be cylinders and planes")
            n_locked = self._claim_locked()
            # Patch 119 (DESIGN_CLAIM_OPEN=1). A freeform patch is stl2curves' guess where it found no simple surface;
            # a surface the corners state outranks it. Held as they came, the patches stood in the claim's way: on ABC
            # 00008354 dozens of them (6 to 60 triangles each) covered a 1 mm rounded rim, the torus could gather
            # only the pockets between them (6 to 25 triangles, too few to solve it), and the rim came out in 400
            # pieces. So their triangles are open to the claim, and each patch gets back what no stated surface took.
            held = []
            if _CLAIM_OPEN:
                for reg in self.regions:
                    if (_locked(reg.prim) and getattr(getattr(reg.prim, "model", None), "kind", None) == "freeform"
                            and len(reg.faces) and _os.environ.get("DESIGN_OPEN_GROW", "1") == "1"):
                        rf_ = np.asarray(reg.faces, dtype=np.int64)
                        held.append((reg, rf_))
                        # (not seeds of their own: opened outright, every triangle of a patch on a real freeform
                        # surface was a seed solved for nothing, 121 -> 361 s on ABC 00009780, with 60 false little
                        # surfaces. A surface found from an open seed grows through them, see grow.)
                        if self.__dict__.get("_open_too") is None:
                            self._open_too = np.zeros(len(F), dtype=bool)
                        self._open_too[rf_] = True
            self._strict = True
            t_loop = _time.perf_counter()
            how = "ahead"
            if not (_SEEDS_AHEAD and self._seeds_ahead(seeds, order_sf, starts, False, True, name="claim") is not None):
                how = "claim pool"
                # (with seeds ahead asked for, the older claim pool isn't used where they can't be: it doesn't tell
                # its workers which taken triangles are open, nor ask whether their numbers are this process's)
                if (_SEEDS_AHEAD or self.__dict__.get("claim_dry") is not None
                        or not (_CLAIM_POOL and self._claim_pass(seeds, order_sf, starts))):
                    how = "one by one"
                    for k, s in enumerate(seeds):
                        faces = order_sf[starts[s]:starts[s + 1]]
                        faces = faces[self.label[faces] < 0]
                        if faces.size and not self._claim_dry(faces):
                            got = self._decide_seed(faces, False)
                            self._apply_seed(*got)
                            self._claim_dry(faces, got)
            if held and _PATCH_SEEDS:
                # (seeds inside our freeform patches, each first asked at the exact limit on its own corners: stated.py
                # patch_seeds. A seed that passes is opened and claimed like any other; what no surface takes goes back
                # to its patch below, with the rest of the patch)
                from . import stated as _st
                if _st.applies(self):
                    rings, n_try = _st.patch_seeds(self, held)
                    n_new, grown = 0, []
                    for k_seed, (ring, q) in enumerate(rings):
                        # (the surface found on the seed's corners is grown as the claim grows its own, over triangles
                        # whose corners lie on it: offered as a seed instead, the claim solved again from facet normals
                        # and missed 00005599's torus as it had before)
                        free = ring[(self.label[ring] < 0) | self._open_too[ring]]
                        if 2 * len(free) < len(ring):
                            continue
                        sense = self.sense_of(q, free)
                        reg, q = self.grow(q, sense, free, refit=False)
                        for _ in range(3):
                            # (polished again on the corners it has grown over, and grown again, as Tuna's stated
                            # share refits each time a region doubles: polished on a seed's few corners only, 00005599's
                            # torus stopped at 526 of 854 triangles with its worst corner at the limit, and was let go)
                            q2 = _st._polish(q, self.V[np.unique(self.F[reg])])
                            if q2 is None or q2.degenerate(self.ext):
                                break
                            reg2, q2 = self.grow(q2, self.sense_of(q2, free), free, refit=False)
                            if reg2.size <= reg.size:
                                break
                            reg, q, sense = reg2, q2, self.sense_of(q2, free)
                        # (and solved once more as the claim solves its own, on the region found: the corners of a short
                        # arc can't tell a radius from its neighbours, and the claim's solve came out on 00007321's
                        # designer value (14.684375, 37/64 in) where the polish stopped 1e-4 off; the closer one stays)
                        q3 = _st.refit(self, q, reg)
                        Pc = self.V[np.unique(self.F[reg])]
                        if q3 is not q and float(np.median(np.abs(q3.distance(Pc)))) < float(np.median(np.abs(q.distance(Pc)))):
                            reg3, q3 = self.grow(q3, self.sense_of(q3, reg), reg, refit=False)
                            if reg3.size >= reg.size:
                                reg, q, sense = reg3, q3, self.sense_of(q3, reg3)
                        rid = len(self.regions)
                        self.regions.append(Region(q, reg, sense, False))
                        self.label[reg] = rid
                        self._open_too[reg] = False
                        n_new += 1
                        ev_ = self.__dict__.get("patch_evidence", {}).get(self.__dict__.get("patch_seed_src", [None] * (k_seed + 1))[k_seed])
                        if ev_ is not None:
                            ev_[2] += 1         # (grown as a claim: see stated.patch_seeds' patch_evidence)
                        grown.append(f"{q.describe() if hasattr(q, 'describe') else q.kind} {len(ring)}>{reg.size}")
                    rep.log(f"STATED {n_try} seed(s) tried inside {len(held)} freeform patch(es) of ours, {len(rings)} held "
                            f"by a simple surface on their corners, {n_new} grown as claims" + (f" ({'; '.join(grown)})" if grown else ""))
            self._strict = False
            self._claim_dry_said()
            self._seeds_note("claim", how, t_loop)
            kept, tris = self._keep_tier_one()
            if _CLAIM_OPEN and _os.environ.get("DESIGN_CLAIM_SWEEP", "1") == "1":
                # (a seed no surface was found for stands as a one-facet plane while the claim runs, which keeps each
                # later seed's gathering short: left open instead, every seed of a spline surface gathered the whole
                # of it again and three ABC parts passed 1,800 s. Those facets are let go above; here each stated
                # curved surface takes the open triangles that lie on it, so none is left as a hole in it.)
                more = 0
                for k, reg in enumerate(self.regions):
                    if getattr(reg.prim, "exact", None) is None or reg.prim.kind == "plane" or hasattr(reg.prim, "geom") or not len(reg.faces):
                        continue
                    f0 = np.asarray(reg.faces, dtype=np.int64)
                    f1, _ = self.grow(reg.prim, reg.sense, f0, refit=False)
                    if f1.size > f0.size:
                        self.label[f1] = k
                        reg.faces = f1
                        self.tier1[f1] = True
                        more += f1.size - f0.size
                tris += more
            for k_ in ("_open_too", "_open_of", "_open_fail"):
                self.__dict__.pop(k_, None)
            if held:
                at = {id(reg): k for k, reg in enumerate(self.regions)}
                lost = gone = 0
                for reg, rf_ in held:
                    back = rf_[(self.label[rf_] < 0) | (self.label[rf_] == at[id(reg)])]
                    lost += len(rf_) - len(back)
                    gone += not len(back)
                    self.label[back] = at[id(reg)]
                    reg.faces = back
                if lost:
                    self._drop_empty()
                    rep.log(f"TIER1 {lost} triangle(s) of {len(held)} freeform patch(es) of ours lie on surfaces the mesh states "
                            f"and went to them; {gone} patch(es) went whole")
            if _os.environ.get("DESIGN_SKETCH") == "2":
                # (after the first claim: tori, cones, spheres and planes are known, so a band at a torus's waist can't
                # pass for a wall; the cylinders along a sketch direction are let go and judged in the sketch, then
                # whatever the sketch leaves is claimed again)
                n_sk, t_sk, n_arc = self._sketch_first(sf_lab, release=True)
                rep.log(f"SKETCH after the first claim: {n_sk} extruded curve(s) hold {t_sk} triangles; {n_arc} arc(s) and "
                        f"line(s) in their outlines left to be cylinders and planes")
                self._strict = True
                for k, s in enumerate(seeds):
                    faces = order_sf[starts[s]:starts[s + 1]]
                    faces = faces[self.label[faces] < 0]
                    if faces.size:
                        self._process_seed(faces, allow_defer=False)
                self._strict = False
                kept, tris = self._keep_tier_one()
            rep.log(f"TIER1 limit {self.exact_lim:.2e} mm (seen {getattr(self, 'accuracy_seen', None)}); {kept} surface(s) stated and "
                    f"over-determined hold {tris} of {len(F)} triangles; {n_locked} of ours exact")
        if _STATED_ONLY and self.tiers:
            from . import stated
            n_o, n_c = stated.open_locked(self)
            if n_o or n_c:
                rep.log(f"STATED {n_o} feature(s) of ours hold their corners only to the ordinary tolerance on a mesh "
                        f"that states its surfaces exactly, so they are segmented again; {n_c} corrected on their corners")
        t_loop = _time.perf_counter()
        deferred = (self._seeds_ahead(seeds, order_sf, starts, True, False, name="main",
                                      progress=lambda k: rep.progress(0.5 * k / max(1, n_sf))) if _SEEDS_AHEAD else None)
        how = "ahead"
        if deferred is None:
            how = "one by one"
            deferred = []
            for k, s in enumerate(seeds):
                if k % 200 == 0:
                    rep.progress(0.5 * k / max(1, n_sf))
                faces = order_sf[starts[s]:starts[s + 1]]
                faces = faces[self.label[faces] < 0]
                if not faces.size:
                    continue
                if not self._process_seed(faces, allow_defer=True):
                    deferred.append(s)
        self._seeds_note("main", how, t_loop)
        # Seeds whose neighbourhood was ambiguous get a second chance once the
        # confident surfaces exist; whatever is left becomes small planes.
        t_loop = _time.perf_counter()
        how = "ahead"
        if not (_SEEDS_AHEAD and self._seeds_ahead(
                deferred, order_sf, starts, False, False, name="put off", same_key=True,
                progress=lambda k: rep.progress(0.5 + 0.1 * k / max(1, len(deferred)))) is not None):
            how = "one by one"
            for k, s in enumerate(deferred):
                if k % 200 == 0:
                    rep.progress(0.5 + 0.1 * k / max(1, len(deferred)))
                faces = order_sf[starts[s]:starts[s + 1]]
                faces = faces[self.label[faces] < 0]
                if faces.size:
                    self._process_seed(faces, allow_defer=False)
        self._seeds_note("put off", how, t_loop)
        self._seeds_forget()
        self._refine()
        self._absorb_slivers()
        self._straight_pieces()
        self._flats_not_curves()
        self._chords_to_surfaces()
        self._bands_on_axes()
        self._smooth_borders()
        if FIND_SWEEPS and self._find_sweeps() + (self._find_sweeps(ff_pass=True) if _SWEEP_LOCKED_FF else 0)                 + self._find_fillets():
            # the pieces they leave between them and their neighbours (one
            # or two triangles each) join a surface they fit, and their
            # borders are cleaned like the others' (a tooth left in one made
            # its edge fold back, and the face was invalid)
            self._absorb_slivers()
            self._smooth_borders()
        if STRAIGHTEN and self._straighten_borders():
            # (a border moved past a small region squeezes it to a sliver
            # of a few triangles; they join a surface they fit, like the
            # pieces sweeps and fillets leave)
            self._absorb_slivers()
            self._smooth_borders()
        self._triangles_to_their_surfaces()
        if POOLING and self._pool_pieces():
            # (the joined surfaces settled with their neighbours, and equal ones merged, as after any change)
            self._rebuild_regions()
        if self.tiers:
            back = self._tier_restore()
            if back:
                rep.log(f"TIER1 {back} triangle(s) went back to the exact surface they lie on")
            if _os.environ.get("DESIGN_EXTRUDE") == "1":
                n_ex, t_ex = self._stated_extrusions()
                rep.log(f"SKETCH {n_ex} extruded curve(s) hold {t_ex} triangles: their corners, seen along a design "
                        f"direction, fall on one curve")
        elif _os.environ.get("DESIGN_CORNER_LIMIT"):     # measurement switch, see _exact_audit
            if self._exact_audit(float(_os.environ["DESIGN_CORNER_LIMIT"])):
                rep.log(f"{getattr(self, 'audited', 0)} triangle(s) left surfaces their corners don't lie on")
        if _STATED_ONLY and self.tiers:
            from . import stated
            n_f, n_j, n_c = stated.final_pass(self)
            if n_f or n_j or n_c:
                rep.log(f"STATED {n_f} simple surface(s) that hold their corners only to the ordinary tolerance went to "
                        f"the freeform area, {n_j} small piece(s) joined the surface beside them that holds their corners, "
                        f"{n_c} corrected on their corners")
        self._make_freeform()
        if _QUADFACE:
            from . import quadface
            n_q = quadface.run(self)
            if n_q:
                rep.log(f"{n_q} smooth four-sided area(s) made one face each, in place of the freeform pieces that "
                        f"covered them (each passed the mesh-only check)")
        self._fix_apex_cones()
        if getattr(self, "pooled", 0):
            rep.log(f"{self.pooled} neighbouring piece(s) were found to lie on one surface and joined to it")
        if self.scan:
            # on a scan the later steps leave pieces that fit a neighbour
            # (a piece next to another piece had no big neighbour yet)
            for _ in range(3):
                if not self._absorb_slivers():
                    break
        _sweep_trace(self, "final")
        if _SEEDS_LOG:
            print(f"EFF seeds, the whole run: {len(F)} triangles, {_time.perf_counter() - t_run:.1f} s", flush=True)
        if _SEG_HASH:
            print(f"EFF seg hash, the end: {self._seg_hash()}", flush=True)
        return self.regions

    def _fix_apex_cones(self):
        """A cone whose region runs up to its apex without surrounding it
        (typically a long thin strip fitted by a nearly flat cone) is a
        misfit, and its boundary crosses the apex in parameter space, which
        breaks the face. Such regions become freeform cells instead."""
        regs = self.regions
        bad = []
        for ri, r in enumerate(regs):
            if r.kind != "cone":
                continue
            prim = r.prim
            P = self.V[np.unique(self.F[r.faces])]
            _, h, rad, rho = prim._parts(P)
            along = rho * np.sin(prim.alpha) + h * np.cos(prim.alpha)
            if along.min() > max(3.0 * self.tol, 0.05 * along.max()):
                continue
            # a real cone tip surrounds the apex at every distance from it
            # (near the apex any few points look like they do)
            outer = along > 0.5 * along.max()
            u, v = perp_basis(prim.d)
            ang = np.sort(np.arctan2(rad[outer] @ v, rad[outer] @ u))
            gaps = np.diff(np.r_[ang, ang[0] + 2 * np.pi])
            if len(ang) >= 3 and gaps.max() < np.radians(45.0):
                continue
            bad.append(ri)
        if not bad:
            return
        bad = set(bad)
        keep = [i for i in range(len(regs)) if i not in bad]
        new_regs = [regs[i] for i in keep]
        new_lab = self.label.copy()
        for k, i in enumerate(keep):
            new_lab[regs[i].faces] = k
        for i in sorted(bad):
            for cell in fit_freeform_cells(self, regs[i].faces):
                new_lab[cell.faces] = len(new_regs)
                new_regs.append(cell)
        self.regions = new_regs
        self.label = new_lab

    def _gather_then_solve(self, cls, faces, nbh, Pn, Nn, Wn, tr_=False):
        """Design-intent prototype. One hypothesis while tier 1 is claimed: (area, rank, surface, sense, triangles)
        or None. The surface is grown at the ordinary tolerance from the seed, solved on every corner gathered (the
        corners that agree, at a limit tightened by four each round down to the exact one), then grown again from
        the seed taking only triangles whose corners lie on it. A few triangles can't fix a cone or a torus: solved
        from a seed's own surroundings it passes through them exactly and is wrong."""
        fa = self.fa
        lim = self.exact_lim
        self._strict = False
        self._gathering = True      # (patch 118: lone triangles are gathered whatever they span, see face_error)
        try:
            prim = self._robust_fit(cls, Pn, Nn, Wn)
            if prim is None:
                return None
            sense = self.sense_of(prim, nbh)
            ok = self.accept(prim, sense, nbh)
            if tr_ and not ok.all():
                print(f"SEEDTRACE    {cls.kind}: {prim.describe()}; accepted {ok.mean():.2f}, seed all {bool(ok[: faces.size].all())}; why not: " + self._why_not(prim, sense, nbh), flush=True)
            if ok.mean() < 0.3 or not ok[: faces.size].all():
                return None
            wide, prim = self.grow(prim, sense, faces)
            if tr_:
                ins_ = np.zeros(len(self.F), dtype=bool)
                ins_[wide] = True
                nb_ = np.unique(self.nb[wide].reshape(-1))
                nb_ = nb_[(nb_ >= 0)]
                nb_ = nb_[~ins_[nb_]]
                open_ = nb_[self.label[nb_] < 0]
                taken_ = nb_[self.label[nb_] >= 0]
                print(f"SEEDTRACE    {cls.kind}: gathered {wide.size}; around it {len(open_)} open triangles it refused and {len(taken_)} taken already "
                      f"(by {[(self.regions[r].kind, len(self.regions[r].faces), bool(self.regions[r].weak)) for r in np.unique(self.label[taken_])][:8]})"
                      + ("; why not: " + self._why_not(prim, sense, open_) if len(open_) else ""), flush=True)
        finally:
            self._strict = True
            self._gathering = False
        if wide.size <= faces.size:
            return None
        P0, N0, okp, W0 = self.region_points(wide, True)
        stp = okp & ~self.loose_v[self._corners(wide)] if getattr(self, "loose_v", None) is not None else okp
        if self._reach(P0[stp], P0[okp]):
            okp = stp
        prim0 = prim

        def solved(pick):
            prim = prim0
            P, N, W = P0[pick], N0[pick], W0[pick]
            thr = 2.0 * self.tol
            while thr > lim:
                thr = max(0.25 * thr, lim)
                inl = prim.distance(P) <= thr
                if inl.sum() < 8:
                    break
                try:
                    p2 = cls.fit(P[inl], N[inl], ext=self.ext, W=W[inl])
                except Exception as fault:
                    faults.caught(fault)
                    break
                if p2 is None or p2.degenerate(self.ext):
                    break
                prim = p2
            prim.loose_x = self._crossings_loose(prim, wide)
            sense = self.sense_of(prim, wide)
            if not self.accept(prim, sense, faces).all():
                if tr_:
                    print(f"SEEDTRACE    {cls.kind}: gathered {wide.size} tris, solved {prim.describe()}, but the seed's corners are off it by {float(np.abs(prim.distance(self.V[np.unique(self.F[faces])])).max()):.1e} (limit {lim:.1e})", flush=True)
                return None
            reg, prim = self.grow(prim, sense, faces, refit=False)
            if tr_:
                print(f"SEEDTRACE    {cls.kind}: gathered {wide.size} tris, solved {prim.describe()}, exact region {reg.size} tris, {fa[reg].sum() / max(fa[wide].sum(), 1e-30):.0%} of the gathered area", flush=True)
            if reg.size <= faces.size or fa[reg].sum() < 0.5 * fa[wide].sum():
                return None
            return (fa[reg].sum(), prim.rank, prim, sense, reg)
        out = solved(okp)
        lc = getattr(self, "loose_cand", None)
        if (out is None and lc is not None and getattr(self, "loose_v", None) is None
                and _os.environ.get("DESIGN_ORD_SOLVE", "1") == "1"):
            # (the crossings pulled the surface off its ordinary corners: solved once more without them)
            ordp = okp & ~lc[self._corners(wide)]
            if 8 <= int(ordp.sum()) < int(okp.sum()) and self._reach(P0[ordp], P0[okp]):
                out = solved(ordp)
                if tr_ and out is not None:
                    print(f"SEEDTRACE    {cls.kind}: solved again on its {int(ordp.sum())} ordinary corners of {int(okp.sum())}: {out[2].describe()}, exact region {out[4].size} tris", flush=True)
        return out

    def _claim_solves(self, faces):
        """The strict claim's solves for one seed's open triangles: (neighbourhood, hypotheses), as _process_seed
        works them out (in a worker, see _claim_pass)."""
        fa = self.fa
        if _SOLVE_ONCE:
            self._corner_memo = {}
        # (_chord_strip's answers are asked again only while one seed is solved: the same round over more of its
        # triangles. A later seed's rounds are new ones, so kept answers only grow: millions on a sculpted part)
        self.__dict__.pop("_strip_memo", None)
        seed_area = fa[faces].sum()
        nbh = self.neighbourhood(faces)
        hyps = []
        if nbh.size > faces.size and seed_area < 0.5 * fa[nbh].sum():
            Pn, Nn, okn, Wn = self.region_points(nbh, True)
            Pn_ok, Nn_ok, Wn_ok = Pn[okn], Nn[okn], Wn[okn]
            for cls in CURVED:
                got = self._gather_then_solve(cls, faces, nbh, Pn_ok, Nn_ok, Wn_ok, False)
                if got is not None:
                    hyps.append(got)
        return nbh, hyps

    def _claim_pass(self, seeds, order_sf, starts):
        """The strict claim over the seeds in order, as the plain loop does it, with the solves of the seeds ahead
        worked out meanwhile in the worker processes (see patch 106's notes in this file's header). False, having done
        nothing, when the claim is small or there are no workers: the plain loop runs."""
        if (_os.environ.get("DESIGN_CLAIM_GATHER", "1") != "1" or _os.environ.get("DESIGN_TRACE_PTS")
                or _os.environ.get("DESIGN_AUDIT_TRACE")):
            return False
        label = self.label
        open_ = [s for s in seeds if (label[order_sf[starts[s]:starts[s + 1]]] < 0).any()]
        if len(open_) < CLAIM_POOL_SEEDS:
            return False
        from mms2c import workers
        # (one pool for the whole conversion: the front end's, kept running by merged.py, or started here and left
        # running for the next claim; merged.convert_file stops it when the conversion ends)
        workers.start(len(self.F))
        pool = workers.get()
        if pool is None:
            return False
        ctx = copy.copy(self)
        ctx.__dict__ = {k: v for k, v in self.__dict__.items() if k not in _CLAIM_NOT_SHARED}
        ctx.regions = []
        ctx.label = None
        ctx._strict = True
        key = workers.share(ctx)
        sent = {}               # position in open_ -> (job, which triangles were labelled when it was sent)
        nxt = 1                 # next position to send (the first seed is solved here at once)
        used = again = 0
        # How far ahead: a seed solved further ahead is likelier to have read a label that has changed by its turn
        # (knob, 949 seeds solved: 304 good 192 seeds ahead, 716 at 32, 887 at 8), and nearer, fewer workers have work.
        # So it follows the share of good answers lately. Which seeds go ahead never changes an answer, only the time.
        fixed = int(_os.environ.get("DESIGN_CLAIM_AHEAD", "0"))
        reach = fixed or workers.WORKERS
        recent = collections.deque(maxlen=CLAIM_WINDOW)
        for i, s in enumerate(open_):
            # (keep the workers busy: jobs for the seeds ahead, on the labels as they are now; the workers only ask
            # whether a triangle is labelled, so that is all they are sent)
            while pool is not None and nxt < len(open_) and nxt - i <= reach:
                done = label >= 0
                if self.__dict__.get("_open_too") is not None:
                    done = done & ~self._open_too       # (patch 119: a freeform patch's triangles are open to a surface)
                try:
                    job = pool.submit(_claim_job, key, np.packbits(done), len(done),
                                      order_sf[starts[open_[nxt]]:starts[open_[nxt] + 1]])
                except Exception as fault:
                    faults.caught(fault)
                    workers.broken()
                    pool = None
                    break
                sent[nxt] = (job, done)
                nxt += 1
            faces = order_sf[starts[s]:starts[s + 1]]
            faces = faces[label[faces] < 0]
            got = sent.pop(i, None)
            if got is not None and not faces.size:
                got[0].cancel()         # (taken by a surface meanwhile: nothing to solve; if not started, not started)
            elif got is not None:
                job, done = got
                out = None
                try:
                    if faults.clean(job):
                        out = job.result()
                except Exception as fault:
                    faults.caught(fault)
                    workers.broken()
                    pool = None
                if out is not None and out[1] is not None:
                    f_, res, fp = out
                    now_ = label[fp] >= 0
                    if self.__dict__.get("_open_too") is not None:
                        now_ = now_ & ~self._open_too[fp]
                    ok = bool(np.array_equal(f_, faces) and np.array_equal(now_, done[fp]))
                    if ok:
                        self._spec = (faces, res[0], res[1])
                        used += 1
                    else:
                        again += 1
                    recent.append(ok)
                    if not fixed and len(recent) == CLAIM_WINDOW:
                        share = sum(recent) / CLAIM_WINDOW
                        if share >= CLAIM_GOOD and reach < CLAIM_REACH_MAX * workers.WORKERS:
                            reach += max(1, workers.WORKERS // 4)
                        elif share < CLAIM_POOR and reach > max(2, workers.WORKERS // 2):
                            reach -= max(1, workers.WORKERS // 4)
            if faces.size:
                self._process_seed(faces, allow_defer=False)
            self.__dict__.pop("_spec", None)
        for job, _ in sent.values():
            job.cancel()
        if _os.environ.get("DESIGN_CLAIM_POOL_LOG"):
            self.report.log(f"TIER1 claim on the worker processes: {len(open_)} seeds, {used} solved ahead, "
                            f"{again} solved again here (their labels changed); reach at the end {reach}")
        return True

    def _claim_dry(self, faces, found=None):
        """(EFF_B_WHEN 2 and EFF_B_LOG, set up by merged._segment for a second segmentation; CHANGES RESULTS) The
        claim's count of a compared area's seeds. Asked before a seed is solved (found None): whether its area's
        claim has stopped, after `most` seeds in a row that found no surface the claim keeps; the seed is then left
        open for the main loop, as every seed of the area would be without the claim. Told after (found: the seed's
        decision): what the seed came to, judged as _keep_tier_one will judge its region at the claim's end (a
        surface that is more than a facet, over-determined, its corners on it at the exact limit). A region bigger
        than its seed is not enough: on 00005601's second segmentation 921 of one area's 9,854 seeds grew past
        their facet, up to the last, and 3 surfaces were kept in the whole part. In the second segmentation our seeds are gone from the
        compared areas, so every facet of a freeform area is a seed solved for four kinds of surface in vain
        (23,861 on 00005601)."""
        st = self.__dict__.get("claim_dry")
        if st is None:
            return False
        a = int(st["area"][faces[0]])
        if a < 0:
            return False
        if found is None:
            if a in st["stopped"]:
                st["left"] += 1
                return True
            return False
        prim, _sense, reg, weak = found
        found = bool((prim.kind == "plane" or not weak) and not hasattr(prim, "geom") and prim.kind in CHORD_KINDS and len(reg)
                     and self._over_determined(prim, reg) and float(self._stated_d(prim, reg, self.exact_lim).max()) <= self.exact_lim)
        n, last, gap, finds = st["seen"].get(a, (0, 0, 0, 0))
        dry = 0 if found else st["dry"].get(a, 0) + 1
        if found:
            gap = max(gap, st["dry"].get(a, 0))       # (the longest run without a surface that a surface followed)
            last, finds = n + 1, finds + 1
        st["dry"][a] = dry
        st["seen"][a] = (n + 1, last, gap, finds)
        if st["most"] and dry >= st["most"]:
            st["stopped"].add(a)
        return False

    def _claim_dry_said(self):
        """The log lines of _claim_dry: with EFF_B_LOG each area's count, and a note when a claim was stopped."""
        st = self.__dict__.get("claim_dry")
        if st is None:
            return
        if st["log"]:
            for a, (n, last, gap, finds) in sorted(st["seen"].items()):
                print(f"EFF B area {a}: {int((st['area'] == a).sum())} tris, {n} seeds solved in the claim, {finds} found a "
                      f"surface the claim keeps, the last of them seed {last}, the longest run without one that one followed {gap}, "
                      f"at the end {st['dry'].get(a, 0)} in a row without", flush=True)
        if st["stopped"]:
            self.report.log(f"TIER1 the claim stopped in {len(st['stopped'])} area(s) after {st['most']} seeds in a row found "
                            f"no surface; {st['left']} seed(s) were left for the main loop")

    def _seeds_forget(self):
        """The segmenter shared with the workers for the main loop and the seeds put off isn't needed any more."""
        key = self.__dict__.pop("_seeds_key", None)
        if key is not None:
            from mms2c import workers
            workers.unshare(key)

    def _seeds_note(self, name, how, since):
        """Log lines for the efficiency work (EFF_SEEDS_LOG, EFF_SEG_HASH): a seed loop's seconds, and a fingerprint
        of the segmentation after it."""
        # (printed, as the traces are: the segmentations whose report goes nowhere are wanted too)
        if _SEEDS_LOG:
            print(f"EFF seeds, {name}: {how}, {_time.perf_counter() - since:.1f} s", flush=True)
        if _SEG_HASH:
            print(f"EFF seg hash, {name}: {self._seg_hash()}", flush=True)

    def _seg_hash(self):
        """A fingerprint of the segmentation as it stands: every triangle's label, and each region's surface (its
        kind and numbers), sense and triangles."""
        import hashlib
        h = hashlib.md5(self.label.tobytes())
        for r in self.regions:
            h.update(str(r.prim.kind).encode())
            h.update(np.asarray(r.faces, dtype=np.int64).tobytes())
            h.update(np.float64(r.sense).tobytes())
            h.update(b"w" if r.weak else b"-")
            for k_, v_ in sorted(getattr(r.prim, "__dict__", {}).items()):
                if isinstance(v_, (bool, float, int, np.floating, np.integer)):
                    h.update(k_.encode() + np.float64(v_).tobytes())
                elif isinstance(v_, np.ndarray) and v_.dtype.kind in "fiub":
                    h.update(k_.encode() + np.asarray(v_, dtype=float).tobytes())
        return h.hexdigest()[:12]

    def _seeds_ahead(self, todo, order_sf, starts, allow_defer, strict, progress=None, name="", same_key=False):
        """A seed loop over `todo` in order, as the plain loops of run do it (each seed's open triangles to
        _process_seed), with the seeds ahead worked out meanwhile in the worker processes. Returns the seeds put off
        (allow_defer; else an empty list), or None, having done nothing, when the loop is small or there are no
        workers: the plain loop runs then.

        An answer worked out ahead is _decide_seed's on a guess of how the triangles will stand at the seed's turn:
        those taken now, plus what each seed before it is expected to take (the answer already in for it, or else its
        own triangles: a seed with no surface stands as a facet of its own, which on a freeform area is nearly every
        seed, and each of them then reads the facets of the ones before it). The answer is used only if, at the
        seed's turn, every triangle it asked about is taken or open exactly as guessed (and open to a surface or not,
        patch 119), the seed's open triangles are the ones it solved, and the known axes near the seed are the ones it
        tried. _decide_seed reads nothing else that a seed changes, so the answer is then the one it gives here.
        Otherwise the seed is solved here. An answer seen to rest on a wrong guess before its turn is sent out again
        on a better one. Which seeds go ahead, when, and on what guess changes the time only, never an answer."""
        if (_os.environ.get("DESIGN_TRACE_PTS") or _os.environ.get("DESIGN_AUDIT_TRACE")
                or _os.environ.get("DESIGN_PLANE_TRACE")):
            return None
        label = self.label
        n = len(label)

        def seed_tris(k):
            return order_sf[starts[todo[k]]:starts[todo[k] + 1]]

        open_ = [k for k in range(len(todo)) if (label[seed_tris(k)] < 0).any()]
        from mms2c import workers
        up_ = workers.get(wait=False) is not None and "seeds" not in _os.environ.get("EFF_NOWAIT_LOCAL", "")   # (measurement: as if the pool weren't up yet)
        if len(open_) < (SEEDS_AHEAD_MIN if up_ else CLAIM_POOL_SEEDS):
            return None
        workers.start(n)
        pool = workers.get()
        if pool is None or not workers.same_numbers(pool):
            if _SEEDS_LOG:
                print(f"EFF seeds ahead, {name}: not used with {len(open_)} open seeds, "
                      + ("there are no worker processes (too little free memory for two, or they couldn't be started)"
                         if pool is None else "the workers' numbers aren't this process's"), flush=True)
            return None
        key = self.__dict__.get("_seeds_key") if same_key else None
        if key is None:
            ctx = copy.copy(self)
            ctx.__dict__ = {k: v for k, v in self.__dict__.items() if k not in _SEEDS_NOT_SHARED}
            ctx.regions = []
            ctx.label = None
            try:
                key = workers.share(ctx)
            except Exception as fault:
                faults.caught(fault)
                return None
            if not strict:
                self._seeds_key = key       # (nothing the solves read changes between the main loop and the seeds put off)
        t_start = _time.perf_counter()
        done = label >= 0                       # which triangles are taken, kept as the seeds are written down
        opn = self.__dict__.get("_open_too")    # (patch 119: taken, but open to a surface; _apply_seed keeps it)
        with_axes = getattr(self, "known_axes", True)
        empty = order_sf[:0]
        mark = np.zeros(n, dtype=bool)
        pend = {}       # place in open_ -> [job, guess of taken (packed), guess of open (packed) or None, times sent, answer or None]
        pred = {}       # place in open_ -> the triangles it is expected to take at its turn
        deferred = []
        count = collections.Counter()
        secs = collections.Counter()
        recent = collections.deque(maxlen=CLAIM_WINDOW)      # answers at their turn: good?
        put_off = collections.deque(maxlen=CLAIM_WINDOW)     # seeds lately: put off?
        nw = max(1, len(getattr(pool, "_processes", None) or ()))
        reach = max(2, nw)
        nxt = 1
        here = [0]      # the place being worked

        def guess(j):
            """How the triangles are expected to stand at place j's turn: (taken, open or None)."""
            a = done.copy()
            o = None if opn is None else opn.copy()
            for q in range(here[0], j):
                r = pred.get(q)
                if r is not None and r.size:
                    a[r] = True
                    if o is not None:
                        o[r] = False
            return a, o

        def send(j, times):
            """Place j's seed to a worker, on the guess for its turn; with no answer in, it is expected to take its
            own triangles (or, where seeds may be put off and most lately were, nothing)."""
            nonlocal pool
            a, o = guess(j)
            tris = seed_tris(open_[j])
            f = tris[~a[tris]]
            pend.pop(j, None)
            pred[j] = empty if (not f.size or (allow_defer and 2 * sum(put_off) > len(put_off))) else f
            if not f.size or pool is None or times > SEEDS_AHEAD_TRIES or j <= here[0]:
                count["dropped"] += times > 0
                return          # (nothing of it expected to be left by its turn)
            pa, po = np.packbits(a), None if o is None else np.packbits(o)
            try:
                job = pool.submit(_seed_job, key, n, pa, po, self._known_axes() if with_axes else None, tris,
                                  allow_defer, strict)
            except Exception as fault:
                faults.caught(fault)
                workers.broken()
                pool = None
                return
            pend[j] = [job, pa, po, times, None]
            count["sent"] += 1
            count["sent again"] += times > 0

        def collect(j):
            """The answer of place j's job, waited for if need be, or None (and the job forgotten) if it failed."""
            nonlocal pool
            ent = pend[j]
            out = None
            try:
                if faults.clean(ent[0]):
                    out = ent[0].result()
            except Exception as fault:
                faults.caught(fault)
                workers.broken()
                pool = None
            if out is None:
                del pend[j]
                return None
            ent[4] = out
            secs["jobs"] += out[4]
            count["answers"] += 1
            return out

        def off_guess(ent, a, o):
            """Whether the answer read a triangle that (a, o) has otherwise than its own guess."""
            fp = ent[4][2]
            if not np.array_equal(_bits(ent[1], fp), a[fp]):
                return True
            return o is not None and not np.array_equal(_bits(ent[2], fp), o[fp])

        def again(j):
            """Place j's answer rests on a wrong guess: sent out again, a few times at most."""
            send(j, pend[j][3] + 1)

        def recheck(after, tris):
            """The expectation for these triangles changed: the answers in for later places that read them are
            looked at again."""
            if not tris.size:
                return
            mark[tris] = True
            hit = sorted(q for q, ent in pend.items() if q > after and ent[4] is not None and mark[ent[4][2]].any())
            mark[tris] = False
            for q in hit:
                if off_guess(pend[q], *guess(q)):
                    again(q)

        def arrived(j):
            """Place j's job has ended: its answer is kept if it still fits the guess for its turn."""
            out = collect(j)
            if out is None:
                return
            if off_guess(pend[j], *guess(j)):
                again(j)
                return
            res = out[1]
            takes = empty if res is None else res[2]
            was = pred.get(j, empty)
            pred[j] = takes
            recheck(j, np.setxor1d(takes, was))

        def serve(i):
            """Before place i's seed is worked, and again and again while its own answer is waited for: the answers
            that have come in are looked at, and the seeds ahead sent out, so the workers aren't left idle."""
            nonlocal nw, nxt
            # (earliest place first: each answer changes what the later ones should expect)
            for j in sorted(q for q, ent in pend.items() if q > i and ent[4] is None and ent[0].done()):
                if j in pend and pend[j][4] is None:
                    arrived(j)
            # (the seeds ahead, as far as the answers lately have held)
            if pool is not None:
                nw = max(1, len(getattr(pool, "_processes", None) or ()))
                flying = sum(1 for ent in pend.values() if ent[4] is None)
                nxt = max(nxt, i + 1)
                while (pool is not None and nxt < len(open_) and flying < nw + max(2, nw // 4)
                       and ((nxt - i <= reach) if not _REACH_JOBS else
                            (sum(1 for q in pend if q > i) < reach and nxt - i <= REACH_POSITIONS * reach))):
                    send(nxt, 0)
                    flying += nxt in pend
                    nxt += 1

        last_k = -1
        for i, k in enumerate(open_):
            here[0] = i
            if progress is not None:
                for kk in range(200 * (last_k // 200 + 1), k + 1, 200):
                    progress(kk)
                last_k = k
            serve(i)
            tris = seed_tris(k)
            faces = tris[label[tris] < 0]
            ent = pend.pop(i, None)
            if ent is not None and ent[4] is None and pool is None:
                ent = None      # (the workers broke down: its job is gone)
            was = pred.get(i)
            takes = empty
            if not faces.size:
                count["taken"] += 1
                if ent is not None:
                    ent[0].cancel()     # (taken by a surface meanwhile: nothing to solve)
            elif strict and self._claim_dry(faces):
                count["left dry"] += 1
                if ent is not None:
                    ent[0].cancel()     # (EFF_B_WHEN 2: its area's claim has stopped; it stays open for the main loop)
            else:
                good = False
                if ent is not None:
                    out = ent[4]
                    if out is None and not count["answers"] and not ent[0].done():
                        # (no answer has come back yet: the workers may still be loading the engine and this
                        # segmenter, seconds each, so nothing is waited for; the seed is solved here)
                        count["not waited for"] += 1
                    elif out is None and not ent[0].cancel():
                        # (running or ended: waited for; if not started, it is solved here instead)
                        t0 = _time.perf_counter()
                        while not ent[0].done():
                            _futures.wait([ent[0]], timeout=SEEDS_AHEAD_SERVE)
                            serve(i)
                        pend[i] = ent
                        out = collect(i)
                        pend.pop(i, None)
                        secs["waited"] += _time.perf_counter() - t0
                    if out is not None:
                        f_, res, fp, near = out[0], out[1], out[2], out[3]
                        good = bool(np.array_equal(f_, faces) and np.array_equal(_bits(ent[1], fp), done[fp])
                                    and (opn is None or np.array_equal(_bits(ent[2], fp), opn[fp]))
                                    and _same_axes(near, self._axes_near(faces) if with_axes else None))
                        recent.append(good)
                        count["good" if good else "stale"] += 1
                        if len(recent) == CLAIM_WINDOW:
                            share = sum(recent) / CLAIM_WINDOW
                            if share >= CLAIM_GOOD and reach < CLAIM_REACH_MAX * nw:
                                reach += max(1, nw // 4)
                            elif share < CLAIM_POOR and reach > max(2, nw // 2):
                                reach -= max(1, nw // 4)
                if good:
                    got = res
                else:
                    t0 = _time.perf_counter()
                    got = self._decide_seed(faces, allow_defer)
                    secs["here"] += _time.perf_counter() - t0
                    count["here"] += 1
                put_off.append(got is None)
                if strict and got is not None:
                    self._claim_dry(faces, got)
                if got is None:
                    deferred.append(todo[k])
                else:
                    self._apply_seed(*got)
                    takes = got[2]
                    done[takes] = True
            # (what the later answers were told to expect of this seed, against what it did)
            pred.pop(i, None)
            here[0] = i + 1
            recheck(i, np.setxor1d(takes, was if was is not None else empty))
        if progress is not None:
            for kk in range(200 * (last_k // 200 + 1), len(todo), 200):
                progress(kk)
        for ent in pend.values():
            ent[0].cancel()
        if strict:
            workers.unshare(key)        # (the main loop's is kept for the seeds put off, see _seeds_forget)
        if _SEEDS_LOG:
            wall = _time.perf_counter() - t_start
            print(
                f"EFF seeds ahead, {name}: {len(open_)} open seeds of {len(todo)}, {count['taken']} taken by earlier "
                f"ones; answers ahead used {count['good']}, solved here {count['here']} (answer stale {count['stale']}, "
                f"not waited for {count['not waited for']}); jobs {count['sent']} ({count['sent again']} sent again, "
                f"{count['dropped']} dropped), {count['answers']} answered; {wall:.1f} s, of them solving here "
                f"{secs['here']:.1f} and waiting {secs['waited']:.1f}; {nw} workers worked {secs['jobs']:.1f} s, "
                f"busy {secs['jobs'] / max(wall * nw, 1e-9):.0%}; reach at the end {reach}", flush=True)
        return deferred

    def _trace_hit(self, faces):
        pts = _os.environ.get("DESIGN_TRACE_PTS")
        if not pts:
            return False
        if not hasattr(self, "_trace_tree"):
            from scipy.spatial import cKDTree
            self._trace_tree = cKDTree(np.load(pts))
            self._trace_on = self._trace_tree.query(self.V[self.F].mean(1))[0] < 1e-6
        return bool(self._trace_on[faces].any())

    def _process_seed(self, faces, allow_defer=False):
        got = self._decide_seed(faces, allow_defer)
        if got is None:
            return False
        self._apply_seed(*got)
        return True

    def _apply_seed(self, prim, sense, reg, weak):
        """A seed's surface and triangles written down: all that a seed changes."""
        rid = len(self.regions)
        self.regions.append(Region(prim, reg, sense, weak))
        self.label[reg] = rid
        if self.__dict__.get("_open_too") is not None:
            self._open_too[reg] = False

    def _decide_seed(self, faces, allow_defer=False):
        """What a seed's open triangles become: (surface, sense, triangles, weak), or None when it is put off
        (allow_defer). Changes nothing: of what the earlier seeds left it reads only which triangles are taken
        (label < 0, _open_too) and the known axes near the seed (_axes_near), so the worker processes can work it out
        ahead (_seeds_ahead)."""
        fa = self.fa
        if _SOLVE_ONCE:
            self._corner_memo = {}
        # (_chord_strip's answers are asked again only while one seed is solved: the same round over more of its
        # triangles. A later seed's rounds are new ones, so kept answers only grow: millions on a sculpted part)
        self.__dict__.pop("_strip_memo", None)
        seed_area = fa[faces].sum()
        tr_ = self._trace_hit(faces)
        if tr_:
            print(f"SEEDTRACE seed of {len(faces)} tris (strict {getattr(self, '_strict', False)}), area {seed_area:.3f}, {int(self._trace_on[faces].sum())} on the traced surface", flush=True)
        P, N, _, W = self.region_points(faces, True)
        pl = Plane.fit(P, (self.fn[faces] * fa[faces, None]), W=W)
        best = None
        reg_p, pl = self.grow(pl, 1.0, faces, refit=self.refit_planes)
        # An exactly flat seed that is most of what its plane would grow over is a plane the
        # designer drew: its triangles lie on it to the file's rounding, and the rest are others'
        # that happen to lie within the tolerance. Those stay out. A wall on Rak Uni, 1,560 mm2,
        # took in 14 mm2 of a 5 degree slope beside it, 0.025 mm off (fans of triangles 50 mm long,
        # up to a fold-back on the slope's far side): the wall's outline then wound round the fold
        # the wrong way, the face was invalid, and the wall became B-spline patches. SMA-USB's
        # 2,221 mm2 wall took a shallow lune beside a hole and a corner triangle whose vertex
        # doubled its outline back along a line. A seed of a curve's facets is a small share of
        # what it grows over, and a scan's seeds a single triangle, so neither is affected.
        grown_past = reg_p.size > faces.size
        if (grown_past and not self.scan and len(faces) >= 2 and seed_area >= PLANE_SEED_SHARE * fa[reg_p].sum()
                and float(pl.distance(self.V[self._corners(faces)]).max()) <= max(ON_PLANE, ON_PLANE_SIZE * self.ext)):
            pl.on_design = max(ON_PLANE, ON_PLANE_SIZE * self.ext)
            reg_p, pl = self.grow(pl, 1.0, faces, refit=False)
        area_p = fa[reg_p].sum()
        best = (area_p, 0, pl, 1.0, reg_p)

        spec = self.__dict__.pop("_spec", None)
        ahead = spec is not None and np.array_equal(spec[0], faces)
        if ahead:
            # (the strict claim's solves for this seed, worked out in a worker on labels that are still the same
            # wherever they were read: the answer solving here gives, see _claim_pass)
            nbh, hyps = spec[1], list(spec[2])
        else:
            nbh = self.neighbourhood(faces)
            hyps = []
        nbh_area = fa[nbh].sum()
        if not ahead and nbh.size > faces.size and seed_area < 0.5 * nbh_area:
            Pn, Nn, okn, Wn = self.region_points(nbh, True)
            Pn_ok, Nn_ok, Wn_ok = Pn[okn], Nn[okn], Wn[okn]
            for cls in CURVED:
                if getattr(self, "_strict", False) and _os.environ.get("DESIGN_CLAIM_GATHER", "1") == "1":
                    got = self._gather_then_solve(cls, faces, nbh, Pn_ok, Nn_ok, Wn_ok, tr_)
                    if got is not None:
                        hyps.append(got)
                    continue
                prim = self._robust_fit(cls, Pn_ok, Nn_ok, Wn_ok)
                if prim is None:
                    if tr_:
                        print(f"SEEDTRACE    {cls.kind}: no fit from {len(Pn_ok)} points of {nbh.size} neighbourhood tris", flush=True)
                    continue
                sense = self.sense_of(prim, nbh)
                ok = self.accept(prim, sense, nbh)
                if tr_:
                    dn_ = np.abs(prim.distance(self.V[self.F[nbh]].reshape(-1, 3))).reshape(-1, 3).max(1)
                    print(f"SEEDTRACE    {cls.kind}: {prim.describe()}; neighbourhood {nbh.size} tris ({int(self._trace_on[nbh].sum())} on the traced surface), accepted {ok.mean():.2f}, seed all {bool(ok[: faces.size].all())}; "
                          f"corner distance seed max {dn_[: faces.size].max():.1e}, traced tris max {dn_[self._trace_on[nbh]].max() if self._trace_on[nbh].any() else -1:.1e}, limit {self._corner_limit(prim)}", flush=True)
                if tr_ and not ok.all():
                    print("SEEDTRACE       why not: " + self._why_not(prim, sense, nbh), flush=True)
                if ok.mean() < 0.3 or not ok[: faces.size].all():
                    continue
                explains_all = False
                if ok.all():
                    dn, _ = self.face_error(prim, sense, nbh)
                    explains_all = bool(dn.max() <= 0.1 * self.tol)
                reg, prim = self.grow(prim, sense, faces)
                # must have grown beyond the seed to be credible
                if reg.size <= faces.size:
                    continue
                p2, s2 = self.simplify(prim, sense, reg)
                if p2 is not prim:
                    if p2.kind == "plane":
                        continue  # the plane hypothesis already covers this
                    prim, sense = p2, s2
                    reg, prim = self.grow(prim, sense, faces)
                    if reg.size <= faces.size:
                        continue
                hyps.append((fa[reg].sum(), prim.rank, prim, sense, reg))
                if explains_all and nbh.size >= 3 * faces.size:
                    break  # a simpler surface already explains everything
        ext_h = self._extrusion_hypothesis(faces)
        if ext_h is not None:
            hyps.append(ext_h)
        fan_h = self._fan_hypothesis(faces)
        if fan_h is not None:
            hyps.append(fan_h)
        run_h = self._designed_run_hypothesis(faces)
        if run_h is not None:
            hyps.append(run_h)
        hyps += self._axis_hypotheses(faces)
        if tr_:
            print(f"SEEDTRACE    plane grew to {reg_p.size} tris; hypotheses: {[(h[2].kind, int(h[4].size), round(float(h[0]), 3)) for h in hyps]}", flush=True)
        if hyps and len(faces) >= 2 and not self._strip_like(faces):
            # an exactly flat facet of two or more triangles, not a thin strip,
            # is a plane the designer drew unless its own corners lie on the
            # curved surface: a short flat run of a chamfer between two rounded
            # corners was taken into a tilted cylinder (r 13.7 mm, 0.06 mm off)
            # that ate both corners' cone fans (Raspberry Pi case). Thin strips
            # are left alone: they can be chords of a coarse round (a toolbox
            # part's rounded edges, 0.04 mm off their best cylinder, went
            # freeform when this applied to them), and a coarse cylinder's
            # wider facets have their corners on it and pass.
            corners = self.V[self._corners(faces)]
            hyps = [h for h in hyps if float(h[2].distance(corners).max()) <= SEED_ON_CURVE * self.tol]
        if hyps:
            # Hypotheses that match the mesh much worse between vertices than
            # a competitor of similar size are dropped; then the largest area
            # wins, with simpler surface types preferred within 10%.
            amax = max(h[0] for h in hyps)
            q = [self.midpoint_dev(h[2], h[4]) for h in hyps]
            big = [i for i, h in enumerate(hyps) if h[0] >= 0.6 * amax]
            qmin = min(q[i] for i in big)
            keep = [i for i, h in enumerate(hyps) if getattr(h[2], "designed", False)
                    or not (i in big and q[i] > max(2.5 * qmin, 0.5 * self.tol))]
            hyps = [hyps[i] for i in keep]
            # where a designer's surface was found (the mesh's corners on it), surfaces that
            # miss the corners don't compete with it, however much more they cover: the
            # part is what was designed (Tuna and Duvdivan, 2026-11-01)
            if any(getattr(h[2], "designed", False) for h in hyps):
                hyps = [h for h in hyps if getattr(h[2], "designed", False)
                        or float(h[2].distance(self.V[self._corners(h[4])]).max()) <= SEED_ON_CURVE * self.tol]
            hyps.sort(key=lambda h: -h[0])

            # the largest wins, with simpler surface types preferred within 10%
            # of its area; but only among those the mesh's corners lie about as
            # close to as the closest: a CAD export's vertices sit on the
            # surface its designer drew, and a tilted cylinder (corners up to
            # 0.02 mm off) beat the exact cone (0.0000 mm) of a chamfer's
            # rounded corner on the same triangles (Raspberry Pi case's end-wall
            # port frames). On coarse or noisy meshes they stand off alike, and
            # the simpler one still wins.
            tied = [h for h in hyps if h[0] >= 0.9 * hyps[0][0]]
            off = [float(h[2].distance(self.V[self._corners(h[4])]).max()) for h in tied]
            close = [h for h, d in zip(tied, off) if d <= 2.0 * min(off) + TIE_FIT * self.tol]
            cur = min(close, key=lambda h: (h[1], -h[0]))
            # a surface on a known axis wins a near tie: its axis is another
            # surface's, found on more of the mesh than a seed's neighbourhood
            known = [h for h in hyps if isinstance(h[2], _OnAxis)]
            if known and not isinstance(cur[2], _OnAxis):
                h = max(known, key=lambda h: h[0])
                if h[0] >= AXIS_TIE * cur[0]:
                    cur = h
            if cur[0] > 1.10 * best[0]:
                best = cur
        _, _, prim, sense, reg = best
        # (a designed plane that kept to its seed isn't a lone facet)
        weak = prim.kind == "plane" and reg.size == faces.size and getattr(prim, "on_design", None) is None
        if weak and allow_defer and nbh.size > faces.size:
            return None
        if _os.environ.get("DESIGN_PLANE_TRACE") and getattr(self, "_strict", False) and prim.kind == "plane" and reg.size >= 20:
            w_ = float(np.abs(prim.distance(self.V[np.unique(self.F[reg])])).max())
            if w_ > self.exact_lim:
                o_ = self.__dict__.get("_open_too")
                print(f"PLANETRACE seed {len(faces)} tris -> {reg.size}; worst corner {w_:.1e}, seed's own {float(np.abs(prim.distance(self.V[np.unique(self.F[faces])])).max()):.1e}; "
                      f"on_design {getattr(prim, 'on_design', None)}; first grow {reg_p.size}; is the plane hypothesis {best[2] is pl}; class {type(prim).__name__}; "
                      f"labelled already {int((self.label[reg] >= 0).sum())}, open patch {int(o_[reg].sum()) if o_ is not None else -1}; "
                      f"corner limit {self._corner_limit(prim)}; scan {self.scan}", flush=True)
        return prim, sense, reg, weak

    def _known_axes(self):
        """[(point, direction, radius)]: the axes surfaces on them have shown so
        far: stl2curves' locked cylinders, cones, tori and threads, and the
        segmenter's own once they reach AXIS_AROUND_DEG round (over a narrow
        arc a fitted axis can be far off). Gathered again only when the
        regions change."""
        if self._axes_n == len(self.regions):
            return self._axes
        out = []
        for r in self.regions:
            p = r.prim
            if p.kind == "cylinder":
                a, d, size = p.a, p.d, p.r
            elif p.kind == "cone":
                a, d, size = p.apex, p.d, None
            elif p.kind == "torus":
                a, d, size = p.c, p.d, p.R + p.r
            elif _locked(p) and getattr(getattr(p, "model", None), "kind", None) == "thread":
                a, d, size = p.model.a, p.model.d, None
            else:
                continue
            a, d = np.asarray(a, float), unit(np.asarray(d, float))
            rel = self.V[np.unique(self.F[r.faces])] - a
            rad = rel - np.outer(rel @ d, d)
            if size is None:
                size = float(np.linalg.norm(rad, axis=1).max())
            if not _locked(p):
                u, v = perp_basis(d)
                ang = np.sort(np.arctan2(rad @ v, rad @ u))
                gap = np.diff(np.r_[ang, ang[0] + 2 * np.pi]).max() if len(ang) > 1 else 2 * np.pi
                if 360.0 - np.degrees(gap) < AXIS_AROUND_DEG:
                    continue
            a = a - (a @ d) * d
            for k, (b, e, s) in enumerate(out):
                if abs(d @ e) > np.cos(np.radians(AXIS_SAME_DEG)) and np.linalg.norm(np.cross(a - b, e)) < 4 * self.tol:
                    out[k] = (b, e, max(s, size))
                    break
            else:
                out.append((a, d, size))
        self._axes, self._axes_n = out, len(self.regions)
        return out

    def _axes_near(self, faces):
        """[(distance, point, direction)]: the nearest few known axes in reach of a seed, nearest first: all that
        _axis_hypotheses reads of the surfaces found so far."""
        if not getattr(self, "known_axes", True):
            return []
        axes = self._known_axes()
        if not axes:
            return []
        c = self.V[self.F[faces]].mean((0, 1))
        near = []
        for a, d, size in axes:
            dist = float(np.linalg.norm(np.cross(c - a, d)))
            if dist <= 2 * size + AXIS_REACH * self.ext:
                near.append((dist, a, d))
        near.sort(key=lambda x: x[0])
        return near[:AXIS_NEAREST]

    def _axis_hypotheses(self, faces):
        """Hypotheses like _process_seed's for surfaces about the known axes
        near the seed: a cylinder, cone, torus or sphere with only its profile
        fitted, to the seed's own corners (a chamfer's band: the free fit to
        its neighbourhood took in the faces beside it, and a plane won; and a
        band fitted with its neighbours on the axis took in a flat ring round
        it), accepted on the whole seed, and grown by the usual test with
        refits that keep the axis."""
        near = self._axes_near(faces)
        if self.__dict__.get("_reads") is not None:
            self._near_read = near      # (solved ahead in a worker: which axes this answer rests on, see _seeds_ahead)
        if not near:
            return []
        P, _, _, W = self.region_points(faces, True)
        out = []
        for _, a, d in near:
            for kind in ("cylinder", "cone", "torus", "sphere"):
                p = on_axis(kind, a, d, P, W)
                if p is None or p.degenerate(self.ext):
                    continue
                s = self.sense_of(p, faces)
                if not self.accept(p, s, faces).all():
                    continue
                reg, p = self.grow(p, s, faces)
                if reg.size <= faces.size:
                    continue
                out.append((self.fa[reg].sum(), p.rank, p, s, reg))
        return out

    def _extrusion_hypothesis(self, faces, min_aspect=3.0, min_facets=3):
        """A cylinder for coarse prism-like facets (OpenSCAD cylinders and
        grooves): long, thin flat strips side by side along one direction.
        Their few vertices sit only at the strips' ends, so the usual
        neighbourhood has to grow far (into a groove's sloped ends, say)
        before it holds enough points, and the fit gets spoiled. Here the
        strips are gathered across the edges that run along their length,
        and a cylinder along that direction is fitted to them alone.
        Returns a hypothesis tuple like _process_seed's, or None."""
        V, F, fa, fn = self.V, self.F, self.fa, self.fn
        topo = self.topo
        # the direction of the seed's longest outline edge (the edges inside
        # it, like a quad's diagonal, don't count)
        he = (3 * faces[:, None] + np.arange(3)[None]).reshape(-1)
        tw = topo.twin[he]
        inside = np.zeros(len(F), dtype=bool)
        inside[faces] = True
        outline = he[(tw < 0) | ~inside[np.maximum(tw, 0) // 3]]
        if not outline.size:
            return None
        E = V[topo.he_to[outline]] - V[topo.he_from[outline]]
        L = np.linalg.norm(E, axis=1)
        k = int(np.argmax(L))
        lmax = float(L[k])
        if lmax <= 0:
            return None
        d = E[k] / lmax
        width = float(fa[faces].sum()) / lmax
        if lmax < min_aspect * max(width, 1e-12):
            return None
        sin_par = np.sin(np.radians(1.0))
        sin_perp = np.sin(np.radians(2.0))
        if np.abs(fn[faces] @ d).max() > sin_perp:
            return None
        stamp = self._new_stamp()
        st = self._stamp
        st[faces] = stamp
        strip = [faces]
        frontier = faces
        total = len(faces)
        while frontier.size and total < 4000:
            he = (3 * frontier[:, None] + np.arange(3)[None]).reshape(-1)
            tw = topo.twin[he]
            ok = tw >= 0
            he, tw = he[ok], tw[ok]
            g = tw // 3
            a, b = V[topo.he_from[he]], V[topo.he_to[he]]
            e = b - a
            el = np.maximum(np.linalg.norm(e, axis=1), 1e-30)
            if self.__dict__.get("_reads") is not None:
                self._reads.append(g)
            parallel = np.linalg.norm(np.cross(e / el[:, None], d), axis=1) <= sin_par
            coplanar = (fn[he // 3] * fn[g]).sum(1) >= np.cos(np.radians(0.5))
            m = (parallel | coplanar) & (self.label[g] < 0) & (st[g] != stamp) & (np.abs(fn[g] @ d) <= sin_perp)
            new = np.unique(g[m])
            if not new.size:
                break
            st[new] = stamp
            strip.append(new)
            frontier = new
            total += len(new)
        strip = np.concatenate(strip)
        # at least a few distinct facets around the axis
        ang = np.round(np.degrees(np.arctan2(*(fn[strip] @ np.stack(perp_basis(d), 1)).T[::-1])), 0)
        if len(np.unique(ang)) < min_facets:
            return None
        P, N, okn, W = self.region_points(strip, True)
        try:
            prim = Cylinder.fit(P[okn], N[okn], ext=self.ext, W=W[okn], d=d)
        except Exception as fault:
            faults.caught(fault)
            return None
        if prim is None or prim.degenerate(self.ext):
            return None
        sense = self.sense_of(prim, strip)
        if not self.accept(prim, sense, strip).all():
            return None
        reg, prim = self.grow(prim, sense, faces)
        if reg.size <= faces.size:
            return None
        return (fa[reg].sum(), prim.rank, prim, sense, reg)

    def _strip_like(self, faces, min_aspect=3.0):
        """Whether a flat seed is a thin strip: its longest outline edge at least
        min_aspect times its width (area over that length), as the strips of
        _extrusion_hypothesis and _fan_hypothesis are."""
        V, F, fa, topo = self.V, self.F, self.fa, self.topo
        he = (3 * faces[:, None] + np.arange(3)[None]).reshape(-1)
        tw = topo.twin[he]
        inside = np.zeros(len(F), dtype=bool)
        inside[faces] = True
        outline = he[(tw < 0) | ~inside[np.maximum(tw, 0) // 3]]
        if not outline.size:
            return False
        lmax = float(np.linalg.norm(V[topo.he_to[outline]] - V[topo.he_from[outline]], axis=1).max())
        return lmax > 0 and lmax >= min_aspect * float(fa[faces].sum()) / lmax

    def _designed_run_hypothesis(self, faces, max_turn=30.0, max_groups=64):
        """The cylinder or cone a designer drew where a coarse export cut it into flat
        strips: the strips are chained across their long edges both ways from the seed,
        and a window of them grows one strip at a time for as long as every corner of
        the window lies on one surface (within SEED_ON_CURVE of the tolerance). The
        chain stops at a strip of another surface even when it's as thin (toolbox
        Body474: two rounded edges of r 0.495 mm, corners on them within 0.00001 mm,
        with a 0.29 mm flat between them, were gathered together, fitted nothing, and
        went freeform; the freeform edge then crumpled the corner where three rounds
        meet). The surface is kept although a coarse strip's middle stands off it by
        more than the tolerance (a 45-degree facet on a 3 mm chamfer corner: 0.23 mm):
        the designer's surface, not the triangles, is what the part is (Tuna and
        Duvdivan, 2026-11-01). Returns a hypothesis tuple like _process_seed's, or None."""
        sf = getattr(self, "sf_lab", None)
        if sf is None:
            return None
        V, F, fa, fn, topo = self.V, self.F, self.fa, self.fn, self.topo
        coplanar_cos = np.cos(np.radians(0.5))
        turn_cos = np.cos(np.radians(max_turn))
        thr = SEED_ON_CURVE * self.tol

        # (an index of the groups' triangles, made once per label array: np.nonzero(sf == g) passed over the whole
        # mesh for every group asked, 56 s on a 13,000-triangle screw)
        idx_ = getattr(self, "_sf_index", None)
        if idx_ is None or idx_[0] is not sf:
            order_ = np.argsort(sf, kind="stable")
            vals_, start_ = np.unique(sf[order_], return_index=True)
            idx_ = self._sf_index = (sf, order_, vals_, np.r_[start_, len(order_)])
        _, order_, vals_, start_ = idx_

        def group_faces(g):
            k_ = int(np.searchsorted(vals_, g))
            if k_ >= len(vals_) or vals_[k_] != g:
                return np.zeros(0, dtype=order_.dtype)
            return order_[start_[k_]:start_[k_ + 1]]

        def long_neighbours(g):
            # groups across this group's longest outline edges (its rulings)
            fs = group_faces(g)
            if len(fs) > 200:
                return []
            he = (3 * fs[:, None] + np.arange(3)[None]).reshape(-1)
            tw = topo.twin[he]
            ok = tw >= 0
            he, tw = he[ok], tw[ok]
            other = sf[tw // 3] != g
            he, tw = he[other], tw[other]
            if not he.size:
                return []
            L = np.linalg.norm(V[topo.he_to[he]] - V[topo.he_from[he]], axis=1)
            cs = (fn[he // 3] * fn[tw // 3]).sum(1)
            if self.__dict__.get("_reads") is not None:
                self._reads.append(tw // 3)
            keep = (L >= 0.8 * L.max()) & (cs >= turn_cos) & (cs < coplanar_cos) & (self.label[tw // 3] < 0)
            return list(dict.fromkeys(int(x) for x in sf[tw[keep] // 3]))

        g0 = int(sf[faces[0]])
        nb0 = long_neighbours(g0)
        if not 1 <= len(nb0) <= 2:
            return None
        # the chain both ways from the seed
        chain = [g0]
        for start in nb0:
            prev, cur, side = g0, start, []
            while cur is not None and cur not in chain and cur not in side and len(side) < max_groups:
                side.append(cur)
                nxt = [h for h in long_neighbours(cur) if h != prev and h not in chain and h not in side]
                prev, cur = cur, (nxt[0] if len(nxt) == 1 else None)
            chain = (side[::-1] + chain) if start == nb0[0] else (chain + side)
        k = chain.index(g0)
        if len(chain) < 3:
            return None

        def corners(gs):
            fs = np.concatenate([group_faces(g) for g in gs])
            return fs, V[np.unique(F[fs])]

        def fit(gs):
            if _SOLVE_ONCE:
                # (the window's corners are the points region_points gives: one sort, not two)
                fs = np.concatenate([group_faces(g) for g in gs])
                P, N, okn, W = self.region_points(fs, True)
                Q = P
            else:
                fs, Q = corners(gs)
                P, N, okn, W = self.region_points(fs, True)
            best = None
            for cls in (Cylinder, Cone):
                try:
                    prim = cls.fit(P[okn], N[okn], ext=self.ext, W=W[okn])
                except Exception as fault:
                    faults.caught(fault)
                    continue
                if prim is None or prim.degenerate(self.ext):
                    continue
                d = float(prim.distance(Q).max())
                if d <= thr and (best is None or prim.rank < best[0].rank):
                    best = (prim, fs)
            return best

        lo, hi = k, k
        best = None
        # the smallest window of three strips round the seed that fits, then wider
        for a, b in ((k - 1, k + 1), (k, k + 2), (k - 2, k)):
            if a >= 0 and b < len(chain):
                got = fit(chain[a:b + 1])
                if got is not None:
                    lo, hi, best = a, b, got
                    break
        if best is None:
            return None
        grew = True
        while grew:
            grew = False
            for a, b in ((lo - 1, hi), (lo, hi + 1)):
                if a >= 0 and b < len(chain):
                    got = fit(chain[a:b + 1])
                    if got is not None:
                        lo, hi, best, grew = a, b, got, True
                        break
        prim, reg = best
        if len(np.unique(sf[reg])) < 3:
            return None
        if not self._even_strips(prim, [group_faces(g) for g in chain[lo:hi + 1]]):
            return None
        prim.designed = True
        sense = self.sense_of(prim, reg)
        return (fa[reg].sum(), prim.rank, prim, sense, reg)

    def _even_strips(self, prim, strips):
        """Whether flat strips side by side could be a tessellated round. An exporter steps round a surface evenly,
        so strips well past the mesh's ordinary sag have to be about one width: obj_2_02's wall, flats 6.4 mm wide with
        chamfers of 1.2 between them and every corner on one cylinder, is flats and chamfers as drawn, and as a
        cylinder it stood 0.47 mm off them with the volume 2.7% over. (Its two end strips may be cut short by what they run
        into.) A strip's width is its own, across its long direction: angles about the fitted axis say nothing, as a fit with
        its axis in the wrong place can still pass through every corner. Below the ordinary sag it can't matter, and there
        the strips aren't asked."""
        at = prim.a if prim.kind == "cylinder" else prim.apex
        width, sag = [], 0.0
        for fs in strips:
            P = self.V[np.unique(self.F[fs])]
            C = P - P.mean(axis=0)
            across = np.linalg.svd(C, full_matrices=False)[2][1]
            width.append(float(np.ptp(C @ across)))
            Q = P - at
            Q = Q - np.outer(Q @ prim.d, prim.d)
            rho = float(np.linalg.norm(Q, axis=1).max())
            sag = max(sag, width[-1] ** 2 / (8.0 * max(rho, 1e-9)))
        if sag <= self.tol_sag:
            return True
        inner = width[1:-1] if len(width) > 3 else width
        return min(inner) >= EVEN_STEPS * max(inner)

    def _fan_hypothesis(self, faces, min_aspect=3.0, min_facets=3, max_turn=30.0):
        """A cone for coarse fan-like facets (a chamfer round a rounded corner,
        a countersink): long, thin flat strips side by side, each meeting the
        next along its long edge, the edges converging on the cone's apex. As
        with _extrusion_hypothesis, the strips' few vertices sit only at their
        ends, so each strip is exactly flat and wins as a plane of its own, and
        the run of them became one freeform patch (a Raspberry Pi case's port
        frames: 38-degree chamfers, their straight runs planes and their
        rounded corners cone fans, all left as B-splines). Here the strips are
        gathered across the edges that are the longest outline edge of both,
        where the surface turns only a little, and only strips that are thin as
        a whole flat facet (at least min_aspect times longer than wide) join: a
        short flat run of the chamfer between two corners meets both fans along
        its longest side, and let in, it spoiled the cone (0.13 mm off, 42% of
        the triangles accepted; without it each corner fits exactly). A cone is
        then fitted to the strips alone. Returns a hypothesis tuple like
        _process_seed's, or None."""
        sf = getattr(self, "sf_lab", None)
        if sf is None:
            return None
        V, F, fa, fn = self.V, self.F, self.fa, self.fn
        topo = self.topo
        coplanar_cos = np.cos(np.radians(0.5))
        turn_cos = np.cos(np.radians(max_turn))
        garea = self._sf_area if getattr(self, "_sf_area", None) is not None else np.bincount(sf, weights=fa)
        self._sf_area = garea

        def ruling_len(tris):
            # each triangle's longest edge to a neighbour that isn't coplanar
            # with it (a quad's diagonal doesn't count)
            he = (3 * tris[:, None] + np.arange(3)[None])
            tw = topo.twin[he]
            g = np.maximum(tw, 0) // 3
            L = np.linalg.norm(V[topo.he_to[he]] - V[topo.he_from[he]], axis=2)
            flat = (tw >= 0) & ((fn[tris][:, None, :] * fn[g]).sum(2) >= coplanar_cos)
            return np.where(flat, 0.0, L).max(1)

        def thin(tris):
            # the triangle's whole flat facet is a strip along its ruling
            r = ruling_len(tris)
            return r * r >= min_aspect * garea[sf[tris]]

        if not thin(faces[:1])[0]:
            return None
        stamp = self._new_stamp()
        st = self._stamp
        st[faces] = stamp
        strip = [faces]
        frontier = faces
        total = len(faces)
        while frontier.size and total < 4000:
            he = (3 * frontier[:, None] + np.arange(3)[None]).reshape(-1)
            tw = topo.twin[he]
            ok = tw >= 0
            he, tw = he[ok], tw[ok]
            t, g = he // 3, tw // 3
            if self.__dict__.get("_reads") is not None:
                self._reads.append(g)
            free = (self.label[g] < 0) & (st[g] != stamp)
            he, t, g = he[free], t[free], g[free]
            if not he.size:
                break
            cs = (fn[t] * fn[g]).sum(1)
            L = np.linalg.norm(V[topo.he_to[he]] - V[topo.he_from[he]], axis=1)
            same = sf[t] == sf[g]
            ruling = (cs >= turn_cos) & (L >= 0.8 * ruling_len(t)) & (L >= 0.8 * ruling_len(g)) & thin(g)
            new = np.unique(g[same | ruling])
            if not new.size:
                break
            st[new] = stamp
            strip.append(new)
            frontier = new
            total += len(new)
        strip = np.concatenate(strip)
        # at least a few distinct facets
        if len(np.unique(sf[strip])) < min_facets:
            return None
        P, N, okn, W = self.region_points(strip, True)
        try:
            prim = Cone.fit(P[okn], N[okn], ext=self.ext, W=W[okn])
        except Exception as fault:
            faults.caught(fault)
            return None
        if prim is None or prim.degenerate(self.ext):
            return None
        sense = self.sense_of(prim, strip)
        if not self.accept(prim, sense, strip).all():
            return None
        reg, prim = self.grow(prim, sense, faces)
        if reg.size <= faces.size:
            return None
        return (fa[reg].sum(), prim.rank, prim, sense, reg)

    SIMPLER = {
        "torus": ("plane", "cylinder", "sphere", "cone"),
        "cone": ("plane", "cylinder"),
        "sphere": ("plane",),
        "cylinder": ("plane",),
    }

    def simplify(self, prim, sense, faces):
        """Replace a surface by a simpler kind when that fits the same faces
        (a torus with a huge ring radius is really a cylinder, etc.)."""
        kinds = self.SIMPLER.get(prim.kind, ())
        if not kinds or _locked(prim) or getattr(prim, "exact", None) is not None:
            return prim, sense
        P, N, ok, W = self.region_points(faces, True)
        if isinstance(prim, _OnAxis):
            # (simpler on the same axis, or flat: a free fit would let the axis go)
            for k in kinds:
                if k == "plane":
                    p2, s2 = Plane.fit(P, (self.fn[faces] * self.fa[faces, None]), W=W), 1.0
                else:
                    p2 = on_axis(k, prim.ka, prim.kd, P, W)
                    if p2 is None or p2.degenerate(self.ext):
                        continue
                    s2 = self.sense_of(p2, faces)
                if self.accept(p2, s2, faces).all():
                    return p2, s2
            return prim, sense
        classes = {"plane": Plane, "cylinder": Cylinder, "sphere": Sphere, "cone": Cone}
        for k in kinds:
            cls = classes[k]
            if cls is Plane:
                p2 = Plane.fit(P, (self.fn[faces] * self.fa[faces, None]), W=W)
            else:
                p2 = self._robust_fit(cls, P[ok], N[ok], W[ok])
            if p2 is None:
                continue
            s2 = 1.0 if cls is Plane else self.sense_of(p2, faces)
            if self.accept(p2, s2, faces).all():
                return p2, s2
        return prim, sense

    def _robust_fit(self, cls, P, N, W=None, iters=2):
        """Weighted fit, then refit on inliers (trimmed least squares) so
        faces of a tangent neighbour (e.g. a fillet next to a hole) don't
        skew the result."""
        try:
            prim = cls.fit(P, N, ext=self.ext, W=W)
        except Exception as fault:
            faults.caught(fault)
            return None
        if prim is None or prim.degenerate(self.ext):
            return None
        for _ in range(iters):
            d = prim.distance(P)
            inl = d <= 2.0 * self.tol
            wsum = W.sum() if W is not None else len(P)
            winl = W[inl].sum() if W is not None else inl.sum()
            if inl.all() or inl.sum() < 8 or winl < 0.3 * wsum:
                break
            try:
                p2 = cls.fit(P[inl], N[inl], ext=self.ext, W=None if W is None else W[inl])
            except Exception as fault:
                faults.caught(fault)
                break
            if p2 is None or p2.degenerate(self.ext):
                break
            prim = p2
        if getattr(self, "_strict", False) and cls.kind in CHORD_KINDS and _os.environ.get("DESIGN_CLAIM_POLISH", "1") == "1":
            # (design-intent prototype: the surface is solved from the corners that state it. The points that agree
            # with the fit at a limit, tightened by four each round down to the exact one, are fitted again; with too
            # few left the last good fit stands, and the exact test that follows decides)
            lim = self.exact_lim
            thr = 2.0 * self.tol
            while thr > lim:
                thr = max(0.25 * thr, lim)
                inl = prim.distance(P) <= thr
                if inl.sum() < 8:
                    break
                try:
                    p2 = cls.fit(P[inl], N[inl], ext=self.ext, W=None if W is None else W[inl])
                except Exception as fault:
                    faults.caught(fault)
                    break
                if p2 is None or p2.degenerate(self.ext):
                    break
                prim = p2
        return prim

    # --- refinement -----------------------------------------------------
    def _refine(self, iters=3):
        regs = self.regions
        F = self.F
        for it in range(iters):
            moved = 0
            lab = self.label
            # boundary faces: any neighbour with another label
            nbl = np.where(self.nb >= 0, lab[np.maximum(self.nb, 0)], -1)
            bmask = ((nbl != lab[:, None]) & (nbl >= 0)).any(1)
            bfaces = np.nonzero(bmask)[0]
            if not bfaces.size:
                break
            # error to own primitive
            own = np.full(len(bfaces), np.inf)
            best_lab = lab[bfaces].copy()
            for r in np.unique(lab[bfaces]):
                m = lab[bfaces] == r
                if regs[r].weak:
                    continue  # weak (single facet) regions dissolve readily
                d, cs = self.face_error(regs[r].prim, regs[r].sense, bfaces[m])
                own[m] = np.where(cs >= self.cos_ok[bfaces[m]], d, np.inf)
            best_err = own.copy()
            for j in range(3):
                cl = nbl[bfaces, j]
                for r in np.unique(cl[cl >= 0]):
                    m = (cl == r) & (cl != lab[bfaces])
                    if not m.any():
                        continue
                    reg = regs[r]
                    if reg.weak:
                        continue
                    d, cs = self.face_error(reg.prim, reg.sense, bfaces[m])
                    e = np.where(cs >= self.cos_ok[bfaces[m]], d, np.inf)
                    e = np.where(e <= self.tol, e, np.inf)
                    idx = np.nonzero(m)[0]
                    better = e < best_err[idx] - 0.05 * self.tol
                    best_err[idx[better]] = e[better]
                    best_lab[idx[better]] = r
            ch = best_lab != lab[bfaces]
            # weak regions dissolve readily into neighbours that accept them
            if ch.any():
                self.label[bfaces[ch]] = best_lab[ch]
                moved = int(ch.sum())
            if moved == 0:
                break
        self._rebuild_regions()

    def _chord_cap(self, f, prim):
        """Whether a triangle is what a chord leaves on a round: its corners lie on the surface and it
        stands no further from its longest edge than that edge's own sag on that surface. Such a
        triangle says nothing about direction (it faces along the axis, its three corners on one rim
        circle), and how far its middle is off the surface comes from the mesh's chords, not from any
        surface of its own. A real small face stands further from its long edge than a chord can."""
        P = self.V[self.F[f]]
        if float(prim.distance(P).max()) > ON_DESIGN * self.tol:
            return False
        edges = np.linalg.norm(P - np.roll(P, 1, axis=0), axis=1)
        k = int(np.argmax(edges))
        L = float(edges[k])
        if L <= 0.0:
            return False
        r = _round_radius(prim, (P[k] + P[k - 1]) / 2.0)
        if r is None or r <= 0.5 * L:
            return False
        return 2.0 * float(self.fa[f]) / L <= r - np.sqrt(r * r - 0.25 * L * L)

    def _apex_cap(self, f, prim):
        """Whether a triangle is what the mesh makes of a cone's tip: every corner on the cone, one of them at its apex.
        Such a triangle says nothing about direction. A tip is closed by a few triangles round the apex, and one of four can
        span half the turn and cut straight through the axis, facing square to the cone's own direction there. ABC 00009375:
        a sharp cone, 7,012 triangles, corners on it to 1e-6 mm; the triangle from the apex to ring corners 180 degrees apart
        faces 92 degrees off, it and its neighbour (68 degrees) were refused, a sphere was fitted through their four corners,
        the cone's outline ran round that wedge, and the face, unmeshable once saved, became 99 freeform patches.
        (candidate 120, 2026-11-20, behind DESIGN_APEX_CAP)"""
        if not _APEX_CAP or getattr(prim, "kind", None) != "cone":
            return False
        P = self.V[self.F[f]]
        lim = ON_DESIGN * self.tol
        if float(prim.distance(P).max()) > lim:
            return False
        return bool(np.linalg.norm(P - np.asarray(prim.apex, float), axis=1).min() <= lim)

    def _absorb_slivers(self, max_tris=3, tol_factor=3.0):
        """Tiny regions (slivers where three surfaces meet) join the
        neighbouring surface that fits them best. Genuine tiny faces, such
        as the corner triangle of a chamfered box, fit no neighbour and stay."""
        regs = self.regions
        lab = self.label
        changed = False
        cos_relaxed = np.cos(np.radians(60.0))
        if self.scan:
            # (noise splits a scan into pieces of many small triangles)
            max_tris = max(max_tris, 50)
        areas = np.array([self.fa[r.faces].sum() for r in regs])
        big = areas[np.array([len(r.faces) > max_tris for r in regs], dtype=bool)]
        small_area = 0.02 * (np.median(big) if len(big) else areas.max())
        if self.scan:
            # on a scan most regions are small pieces, so their median says
            # nothing about what is small: hundreds of 1-3 triangle pieces
            # stayed, each punching a hole in the face around it (a scanned
            # plate's top face got 334 holes and was invalid)
            small_area = max(small_area, 1e-4 * float(self.fa.sum()))
        # regions smaller than a face can be (see _too_small_for_face) are
        # slivers too, however many triangles they have: a strip of 18
        # needle triangles (0.01 mm2) on a printed mount stuck into the
        # cylinder beside it, whose outline then ran in and straight back
        # out, crossed itself, and the face was invalid
        tiny = areas <= 25.0 * self.tol ** 2
        # (and any narrower than the tolerance all along: Rak N-USB's ring round a hole, 0.25 mm2,
        # 26 mm round and 0.02 mm wide, exactly flat, was taken in only while the mesh passed for a
        # scan. As a face of its own its two sides fit one curve, the file read back with 0.01 mm2,
        # and Fusion failed every cut through it)
        tiny |= np.array([len(r.faces) > 0 and _too_small_for_face(self, lab, r.faces, width_k=THIN_FACE) for r in regs], dtype=bool)
        few = np.array([len(r.faces) <= max_tris and (r.weak or areas[ri] <= small_area)
                        for ri, r in enumerate(regs)], dtype=bool)
        sliver = [ri for ri, r in enumerate(regs) if len(r.faces) and (few[ri] or tiny[ri])]
        # (those that are only small in area join a surface they lie on
        # within the tolerance: a finely meshed worm gear's small true faces
        # sit a few tolerances off their neighbours, and taking them in cost
        # it accuracy)
        reach = np.where(few, tol_factor, 1.0) * self.tol
        # (a few passes: a triangle inside a strip joins once its neighbour has)
        for _ in range(4):
            moved = False
            for ri in sliver:
                for f in regs[ri].faces:
                    if lab[f] != ri:
                        continue
                    best, best_e = None, np.inf
                    for g in self.nb[f]:
                        if g < 0:
                            continue
                        rj = lab[g]
                        if rj == ri or regs[rj].weak or len(regs[rj].faces) <= max_tris or tiny[rj]:
                            continue
                        d, cs = self.face_error(regs[rj].prim, regs[rj].sense, np.array([f]))
                        # (on a scan a piece this small that sits on a surface
                        # is noise, whichever way its triangles point)
                        if cs[0] < cos_relaxed and not (self.unsure[f] or self.needle[f] or self.scan or (few[ri] and (self._chord_cap(f, regs[rj].prim) or self._apex_cap(f, regs[rj].prim)))):
                            continue
                        if d[0] <= reach[ri] and d[0] < best_e:
                            best, best_e = rj, d[0]
                    if best is not None:
                        lab[f] = best
                        moved = changed = True
            if not moved:
                break
        if changed:
            self._rebuild_regions()
        return changed

    def _neighbours(self, r):
        """The regions next to region r, from the current labels."""
        f = np.asarray(self.regions[r].faces, dtype=np.int64)
        nb = self.nb[f].reshape(-1)
        nb = self.label[nb[nb >= 0]]
        return [int(q) for q in np.unique(nb) if q != r and q >= 0]

    def _on_design(self, prim, faces):
        """Whether triangles lie on a surface as a CAD export's do: every corner on it, the
        triangles no further off than the tolerance between corners, and facing its way."""
        faces = np.asarray(faces, dtype=np.int64)
        lim = ON_DESIGN * self.tol
        if float(prim.distance(self.V[np.unique(self.F[faces])]).max()) > lim:
            return False
        if float(self._gap(prim, faces).max()) > self.tol:
            return False
        s = self.sense_of(prim, faces)
        return bool(self.accept(prim, s, faces).all())

    def _triangles_to_their_surfaces(self, passes=8):
        """A border belongs where its two surfaces meet. A plane running on into a chamfer's cone
        also takes the cone's first strip, whose far corners stand off the plane by less than
        the tolerance (main plate: 0.005 mm, the border 0.2 mm past the line of contact), and
        the two then meet at 2 degrees at a place where they don't really meet, which no
        program can work out again. So a triangle whose corners lie on the surface next door,
        as a CAD export's lie on what was drawn, and don't on its own, goes next door."""
        lim = ON_DESIGN * self.tol
        changed = False
        for _ in range(passes):
            lab = self.label
            nbl = np.where(self.nb >= 0, lab[np.maximum(self.nb, 0)], lab[:, None])
            edge = np.nonzero((nbl != lab[:, None]).any(1) & (lab >= 0))[0]
            moved = 0
            sure = {}
            for f in edge:
                own = self.regions[lab[f]]
                if own.kind != "plane" or own.facet:
                    continue
                P = self.V[self.F[f]]
                if float(own.prim.distance(P).max()) <= lim:
                    continue
                # (only a plane most of whose own corners are on it knows what isn't its own:
                # strips of a band each fitted loosely would be shredded, main plate's chamfer into
                # 56 new pieces of 0.01 mm2)
                r = int(lab[f])
                if r not in sure:
                    C = self.V[np.unique(self.F[np.asarray(own.faces, dtype=np.int64)])]
                    sure[r] = float((own.prim.distance(C) <= lim).mean()) >= BORDER_SURE
                if not sure[r]:
                    continue
                for q in np.unique(nbl[f]):
                    if q == lab[f] or q < 0:
                        continue
                    o = self.regions[q]
                    if o.kind not in CURVED_KINDS or o.facet:
                        continue
                    if float(o.prim.distance(P).max()) <= lim and self._on_design(o.prim, np.array([f])):
                        lab[f] = q
                        moved += 1
                        break
            if not moved:
                break
            changed = True
            self._faces_from_labels()
        if changed:
            self._rebuild_regions()
        return changed

    def _faces_from_labels(self):
        """Each region's triangles again, from the labels."""
        order = np.argsort(self.label, kind="stable")
        sl = self.label[order]
        for r, reg in enumerate(self.regions):
            a, b = np.searchsorted(sl, [r, r + 1])
            reg.faces = order[a:b]
        self._drop_empty()

    def _straight_pieces(self):
        """A cylinder a little tilted from the flat face beside it, with corners off it, is straight
        cylinders standing on that face's levels: Rak Uni's standoffs, two of r 3 mm 0.07 mm apart with a
        crescent step between, passed as one of r 3.005 mm, tilted, and the crescent came out
        a face of no shape that OpenCascade's mesher drops. Taken only if each piece's corners lie on
        its own straight cylinder STRAIGHT_BETTER times closer."""
        lim = ON_DESIGN * self.tol
        changed = False
        for r in range(len(self.regions)):
            reg = self.regions[r]
            if reg.kind != "cylinder" or not len(reg.faces) or isinstance(reg.prim, _OnAxis):
                continue
            faces = np.asarray(reg.faces, dtype=np.int64)
            off = float(reg.prim.distance(self.V[np.unique(self.F[faces])]).max())
            if off <= lim:
                continue
            planes = [self.regions[q].prim for q in self._neighbours(r) if self.regions[q].kind == "plane"]
            near = [p for p in planes if STRAIGHT_DEG[0] < np.degrees(np.arccos(min(1.0, abs(float(p.n @ reg.prim.d))))) <= STRAIGHT_DEG[1]]
            if not near:
                continue
            d = near[0].n if float(near[0].n @ reg.prim.d) > 0 else -near[0].n
            levels = sorted({round(float(p.origin @ d), 6) for p in near if abs(float(p.n @ d)) > 1.0 - 1e-6})
            h = self.V[self.F[faces]].mean(1) @ d
            side = np.searchsorted(np.array(levels), h)
            pieces = []
            for s in np.unique(side):
                g = faces[side == s]
                # (a circle through the corners seen along the axis: these corners are the accurate thing)
                P = self.V[np.unique(self.F[g])]
                u, v = perp_basis(d)
                # (the rim where two such cylinders cross holds corners of the other's circle: left out)
                Q = np.c_[P @ u, P @ v]
                fc = None
                for _ in range(4):
                    if len(Q) < 5:
                        fc = None
                        break
                    fc = fit_circle_2d(Q)
                    if fc is None:
                        break
                    e = np.abs(np.linalg.norm(Q - fc[0], axis=1) - fc[1])
                    keep = e <= max(3.0 * float(np.median(e)), lim)
                    if keep.all():
                        break
                    Q = Q[keep]
                cy = None if fc is None else Cylinder(fc[0][0] * u + fc[0][1] * v, d, fc[1])
                if cy is None or cy.degenerate(self.ext) or len(Q) < STRAIGHT_SHARE * len(P) or float(cy.distance(P).max()) > self.tol:
                    pieces = None
                    break
                if _locked(reg.prim):
                    cy.locked = True
                pieces.append((cy, g))
            if not pieces:
                continue
            for cy, g in pieces:
                rid = len(self.regions)
                self.regions.append(Region(cy, g, self.sense_of(cy, g)))
                self.label[g] = rid
            reg.faces = np.zeros(0, dtype=np.int64)
            changed = True
        if changed:
            self._drop_empty()
            self._rebuild_regions()
        return changed

    def _flats_not_curves(self):
        """A curved surface that took in a few exactly flat pieces, with corners off it, is those
        flat pieces: filament guide's r 2.85 mm cylinders held most of a slanted wall and the plane
        beside it, within a loose tolerance of 0.07 mm, 0.2 mm off at their edges. A round has to
        turn through several directions (FACET_TURNS) to be one, so a coarse round's chords stay."""
        changed = False
        for r in range(len(self.regions)):
            reg = self.regions[r]
            if reg.kind not in CURVED_KINDS or _locked(reg.prim) or not len(reg.faces) or isinstance(reg.prim, _OnAxis):
                continue
            faces = np.asarray(reg.faces, dtype=np.int64)
            if float(reg.prim.distance(self.V[np.unique(self.F[faces])]).max()) <= ON_DESIGN * self.tol:
                continue
            groups = {}
            for f in faces:
                groups.setdefault(int(self.sf_lab[f]), []).append(f)
            if len(groups) >= BAND_TRIS:
                continue
            dirs = []
            for g in groups.values():
                n = (self.fn[g] * self.fa[g, None]).sum(0)
                n /= max(float(np.linalg.norm(n)), 1e-30)
                if not any(float(n @ m) >= np.cos(np.radians(FACET_SAME_DEG)) for m in dirs):
                    dirs.append(n)
            if len(dirs) >= FACET_TURNS:
                continue
            for g in groups.values():
                g = np.asarray(g, dtype=np.int64)
                P, _, _, W = self.region_points(g, True)
                n = (self.fn[g] * self.fa[g, None]).sum(0)
                pl = Plane.fit(P, n[None], W=W)
                rid = len(self.regions)
                self.regions.append(Region(pl, g, self.sense_of(pl, g)))
                self.label[g] = rid
            reg.faces = np.zeros(0, dtype=np.int64)
            changed = True
        if changed:
            self._drop_empty()
            self._rebuild_regions()
        return changed

    def _chords_to_surfaces(self):
        """A flat region all of whose corners lie on a curved surface beside it is a chord of
        that surface. Main plate's 12.6 mm wall had three strips, up to 17 mm2, left flat between
        two cylinders: flat seeds are taken biggest first, before the wall is there to claim them,
        and being more than slivers they were never asked again. Those strips met the wall at
        2 to 6 degrees, where neither corners nor edges can be worked out exactly. A scan's
        corners never lie this close, so it isn't touched."""
        changed = False
        for _ in range(16):
            moved = False
            for r, reg in enumerate(self.regions):
                if reg.kind != "plane" or _locked(reg.prim) or reg.facet or not len(reg.faces):
                    continue
                for q in self._neighbours(r):
                    o = self.regions[q]
                    if o.kind not in CURVED_KINDS or not len(o.faces):
                        continue
                    if self._on_design(o.prim, reg.faces):
                        self.label[np.asarray(reg.faces, dtype=np.int64)] = q
                        o.faces = np.r_[np.asarray(o.faces, dtype=np.int64), np.asarray(reg.faces, dtype=np.int64)]
                        reg.faces = np.zeros(0, dtype=np.int64)
                        moved = changed = True
                        break
            if not moved:
                break
        if changed:
            self._drop_empty()
            self._rebuild_regions()
        return changed

    def _drop_empty(self):
        """Removes regions left with no triangles, renumbering the labels."""
        keep = [r for r, reg in enumerate(self.regions) if len(reg.faces)]
        new = -np.ones(len(self.regions), dtype=np.int64)
        new[keep] = np.arange(len(keep))
        m = self.label >= 0
        self.label[m] = new[self.label[m]]
        self.regions = [self.regions[r] for r in keep]

    def _exact_audit(self, lim, rounds=3):
        """Measurement prototype, exact-joins step (2026-11-11), not for merging. On a mesh whose corners state its
        surfaces, a plane, cylinder, cone, sphere or torus holds only triangles whose corners lie on it within lim (mm).
        A surface re-fitted while it grew drifts and creeps over its neighbours' triangles (the axle: one loose cone
        of 44.996 degrees over two drawn cones and a chamfer plane, corners 0.004 to 0.03 mm off). Each such region is
        shrunk to the core its corners do lie on, re-fitted on that core alone; the triangles it lets go join a
        neighbour they lie on exactly, and what is left is seeded again."""
        changed = False
        if _os.environ.get("DESIGN_AUDIT_TRACE"):
            import collections as _c
            print("AUDIT start", len(self.regions), dict(_c.Counter((r.kind, bool(_locked(r.prim)), bool(r.weak), bool(r.facet)) for r in self.regions)), flush=True)
        for _ in range(rounds):
            moved = 0
            for reg in self.regions:
                prim = reg.prim
                if (reg.facet or reg.weak or prim.kind not in CHORD_KINDS or hasattr(prim, "geom")
                        or len(reg.faces) < 4):
                    continue
                faces = np.asarray(reg.faces, dtype=np.int64)
                T = self.V[self.F[faces]].reshape(-1, 3)
                if _locked(prim):
                    # (a locked surface keeps its numbers, and lets go of triangles that aren't on it)
                    dl = np.abs(prim.distance(T)).reshape(-1, 3).max(1)
                    keep = dl <= lim
                    if not keep.all() and int(keep.sum()) >= max(4, 0.25 * len(faces)):
                        self.label[faces[~keep]] = -1
                        reg.faces = faces[keep]
                        moved += int((~keep).sum())
                        changed = True
                    continue

                def off(q):
                    return np.abs(q.distance(T)).reshape(-1, 3).max(1)

                d = off(prim)
                if _os.environ.get("DESIGN_AUDIT_TRACE") and prim.kind != "plane":
                    print(f"AUDIT {prim.kind} {type(prim).__name__} tris {len(faces)} worst {float(d.max()):.2e} p60 {float(np.percentile(d, 60)):.2e}", flush=True)
                if float(d.max()) <= lim:
                    continue
                p = prim
                for _it in range(8):
                    cut = max(lim, float(np.percentile(d, 60)))
                    core = faces[d <= cut]
                    if len(core) < 4:
                        break
                    P, N, ok, W = self.region_points(core, True)
                    try:
                        p2 = p.refit(P, None, W) if p.kind == "plane" else p.refit(P[ok], N[ok], W[ok])
                    except Exception as fault:
                        faults.caught(fault)
                        p2 = None
                    if p2 is None or getattr(p2, "degenerate", lambda e: False)(self.ext):
                        break
                    d2 = off(p2)
                    if cut <= lim and int((d2 <= lim).sum()) < int((d <= lim).sum()):
                        break
                    done = cut <= lim
                    p, d = p2, d2
                    if done:
                        break
                keep = d <= lim
                if int(keep.sum()) < max(4, 0.25 * len(faces)):
                    continue        # (no exact core: a surface that only fits, left as it was)
                if getattr(prim, "on_design", None) is not None and p is not prim:
                    p.on_design = prim.on_design
                reg.prim = p
                changed = True
                if keep.all():
                    continue
                self.label[faces[~keep]] = -1
                reg.faces = faces[keep]
                moved += int((~keep).sum())
            if not moved:
                break
            self.audited = getattr(self, "audited", 0) + moved
            for _pass in range(200):
                free = np.nonzero(self.label < 0)[0]
                if not free.size:
                    break
                nbl = np.where(self.nb[free] >= 0, self.label[np.maximum(self.nb[free], 0)], -1)
                took = 0
                for q in np.unique(nbl[nbl >= 0]):
                    o = self.regions[int(q)]
                    if o.facet or o.weak or o.prim.kind not in CHORD_KINDS or hasattr(o.prim, "geom"):
                        continue
                    cand = free[(nbl == q).any(1)]
                    cand = cand[self.label[cand] < 0]
                    if not cand.size:
                        continue
                    dd = np.abs(o.prim.distance(self.V[self.F[cand]].reshape(-1, 3))).reshape(-1, 3).max(1)
                    ok = (dd <= lim) & self.accept(o.prim, o.sense, cand)
                    self.label[cand[ok]] = int(q)
                    took += int(ok.sum())
                if not took:
                    break
            self._faces_from_labels()
            free = np.nonzero(self.label < 0)[0]
            if free.size:
                groups = {}
                for f in free:
                    groups.setdefault(int(self.sf_lab[f]), []).append(int(f))
                for g in sorted(groups, key=lambda g: -float(self.fa[groups[g]].sum())):
                    faces = np.asarray(groups[g], dtype=np.int64)
                    faces = faces[self.label[faces] < 0]
                    if faces.size:
                        self._process_seed(faces, allow_defer=False)
            self._rebuild_regions(refit=False)
        return changed

    def _bands_on_axes(self):
        """A chamfer's narrow band round a rounded corner is a cone on the corner's axis, but
        its few triangles fit other things as well: a tilted cylinder (filament guide: r 2.18 and
        2.51 mm, axes 30 degrees off, where the designer has cones of 30 degrees on the fillets'
        axes) or flat strips (main plate). Each small region beside a cylinder, cone or torus is
        tried on that surface's axis, and taken when its corners lie on that surface and don't lie
        on its own as well. Flat strips must turn through several directions to count, as one
        strip can be a flat land."""
        changed = False
        for r in range(len(self.regions)):
            reg = self.regions[r]
            if _locked(reg.prim) or reg.facet or reg.kind not in ("plane", "cylinder", "cone") or not len(reg.faces):
                continue
            if len(reg.faces) > BAND_TRIS or isinstance(reg.prim, _OnAxis):
                continue
            for q in self._neighbours(r):
                o = self.regions[q]
                if o.kind not in ("cylinder", "cone", "torus") or not len(o.faces):
                    continue
                a, d = _axis_of(o.prim)
                if reg.kind != "plane":
                    e = _axis_of(reg.prim)[1]
                    if abs(float(e @ d)) > np.cos(np.radians(AXIS_SAME_DEG)):
                        continue        # (on that axis already)
                if self._take_band(r, a, d):
                    changed = True
                    break
        if changed:
            self._drop_empty()
            self._rebuild_regions()
        return changed

    def _take_band(self, r, a, d):
        """Region r, with the flat strips running on from it, as a cylinder or cone on the axis
        (a, d), if they lie on it. Returns whether it was taken."""
        reg = self.regions[r]
        faces = np.asarray(reg.faces, dtype=np.int64)
        for kind in ("cone", "cylinder"):
            members = [r]
            cur = faces
            p = None
            grew = True
            while grew:
                grew = False
                P, _, _, W = self.region_points(cur, True)
                p = on_axis(kind, a, d, P, W)
                if p is None or p.degenerate(self.ext) or not self._on_design(p, cur):
                    p = None
                    break
                for m in list(members):
                    for q in self._neighbours(m):
                        if q in members:
                            continue
                        o = self.regions[q]
                        if o.kind != "plane" or _locked(o.prim) or o.facet or len(o.faces) > BAND_TRIS or not len(o.faces):
                            continue
                        f2 = np.asarray(o.faces, dtype=np.int64)
                        if self._on_design(p, f2):
                            members.append(q)
                            cur = np.r_[cur, f2]
                            grew = True
            if p is None:
                continue
            if kind == "cone" and abs(np.pi / 2 - p.alpha) < np.radians(1.0):
                continue        # (a flat ring, nearly: a plane's)
            if reg.kind == "plane":
                dirs = np.round(np.degrees(np.arctan2(*(self.fn[cur] @ np.stack(perp_basis(d), 1)).T[::-1])) / FACET_SAME_DEG)
                if len(np.unique(dirs)) < FACET_TURNS:
                    continue
            elif float(reg.prim.distance(self.V[np.unique(self.F[faces])]).max()) <= ON_DESIGN * self.tol and reg.prim.kind == p.kind:
                continue        # (its own surface has them too: nothing says it's wrong)
            for m in members[1:]:
                self.regions[m].faces = np.zeros(0, dtype=np.int64)
            self.label[cur] = r
            reg.prim, reg.faces, reg.sense, reg.weak = p, cur, self.sense_of(p, cur), False
            return True
        return False

    def _gap(self, prim, faces):
        """How far triangles stray from a surface: the largest distance of
        their corners, edge midpoints and centre."""
        if len(faces) == 0:
            return np.zeros(0)
        T = self.V[self.F[faces]]
        P = np.concatenate([T, (T + np.roll(T, -1, axis=1)) / 2, T.mean(1, keepdims=True)], axis=1)
        return prim.distance(P.reshape(-1, 3)).reshape(len(faces), -1).max(1)

    def _swept_chord_gap(self, surf, faces, corners_only_mid=False):
        """(profile surfaces, DESIGN_SWEEP_CHORD) _gap for a swept surface, with the engine's chord rule: a mesh is
        inscribed in the design, so an edge whose two corners lie on the surface (within tol) has its midpoint off it
        by that chord's own sag, not by the surface's error. The sag is measured on this surface: the surface point at
        the middle of the two corners' parameters against the middle of their feet. A midpoint counts by how far it
        stands past that sag; a centre likewise when all three corners are on. Corners count as they stand.
        00001578 f1 and 00002055 f0 were refused on midpoints the designer's own face misses as much (0.99 to 1.14
        times ours; freeform/profile/CENSUS_C93.md, group B). Never for a freeform patch: its surface is fitted to
        these very triangles and has no sag of its own to tell.
        corners_only_mid: corners and edge midpoints only (the take's between-corners test), else with the centres."""
        if len(faces) == 0:
            return np.zeros(0)
        T = self.V[self.F[faces]]
        n = len(faces)
        C = T.reshape(-1, 3)
        dc = np.asarray(surf.distance(C), float).reshape(n, 3)
        sc, tc = surf.foot(C)
        sc, tc = np.asarray(sc, float).reshape(n, 3), np.asarray(tc, float).reshape(n, 3)
        Xc = surf.X(sc.reshape(-1), tc.reshape(-1)).reshape(n, 3, 3)
        on = dc <= self.tol
        turn = surf.motion.kind in ("revolution", "helix")

        def mid_t(a, b):
            # (an angle round the axis: the middle the short way round)
            return a + 0.5 * (((b - a + np.pi) % (2.0 * np.pi)) - np.pi) if turn else 0.5 * (a + b)

        out = dc.max(1)
        for e0, e1 in ((0, 1), (1, 2), (2, 0)):
            Mp = 0.5 * (T[:, e0] + T[:, e1])
            dm = np.asarray(surf.distance(Mp), float)
            sag = np.linalg.norm(surf.X(0.5 * (sc[:, e0] + sc[:, e1]), mid_t(tc[:, e0], tc[:, e1])) - 0.5 * (Xc[:, e0] + Xc[:, e1]), axis=1)
            sag = np.where(np.isfinite(sag), sag, 0.0)
            out = np.maximum(out, np.where(on[:, e0] & on[:, e1], dm - sag, dm))
        if not corners_only_mid:
            G = T.mean(1)
            dg = np.asarray(surf.distance(G), float)
            # (the three angles' mean taken from the first, the short way round)
            tm = tc[:, 0] +(((tc - tc[:, :1] + np.pi) % (2.0 * np.pi)) - np.pi).mean(1) if turn else tc.mean(1)
            sag = np.linalg.norm(surf.X(sc.mean(1), tm) - Xc.mean(1), axis=1)
            sag = np.where(np.isfinite(sag), sag, 0.0)
            out = np.maximum(out, np.where(on.all(1), dg - sag, dg))
        return out

    def _smooth_borders(self, passes=6):
        """Triangles that stick out of their surface into a neighbour's (a
        "tooth": two or all three of its neighbours belong to one other
        surface) join that surface when they fit it. A CAD export's long thin
        triangles otherwise leave borders that run out and straight back,
        and the edge curves drawn along them fold over themselves, which
        makes the faces invalid. Returns whether anything changed."""
        regs, lab, nb = self.regions, self.label, self.nb
        # (swept surfaces and fillets too, which have a motion attribute:
        # they are exact, like these)
        analytic = np.array([not r.weak and (r.kind in ("plane", "cylinder", "cone", "sphere", "torus")
                                             or hasattr(r.prim, "motion"))
                             for r in regs], dtype=bool)
        changed = False
        for _ in range(passes):
            nl = np.where(nb >= 0, lab[np.maximum(nb, 0)], -1)
            other = (nl >= 0) & (nl != lab[:, None])
            cand = np.nonzero(other.sum(1) >= 2)[0]
            if not len(cand):
                break
            # the label that two or three of the neighbours share
            a, b_, c = nl[cand, 0], nl[cand, 1], nl[cand, 2]
            maj = np.where((a == b_) | (a == c), a, np.where(b_ == c, b_, -1))
            ok = (maj >= 0) & (maj != lab[cand])
            cand, maj = cand[ok], maj[ok]
            ok = analytic[maj]
            cand, maj = cand[ok], maj[ok]
            # a thin triangle along a border can fit both surfaces (it lies
            # on the line where a fillet meets a wall): it goes to the one it
            # follows more closely, so moving it can't be undone next pass
            gap_new = np.full(len(cand), np.inf)
            gap_own = np.full(len(cand), np.inf)
            for rj in np.unique(maj):
                k = np.nonzero(maj == rj)[0]
                fit = self.accept(regs[rj].prim, regs[rj].sense, cand[k])
                gap_new[k[fit]] = self._gap(regs[rj].prim, cand[k[fit]])
            for ri in np.unique(lab[cand]):
                k = np.nonzero(lab[cand] == ri)[0]
                gap_own[k] = self._gap(regs[ri].prim, cand[k])
            move = gap_new < gap_own
            if not move.any():
                break
            lab[cand[move]] = maj[move]
            changed = True
        if changed:
            self._rebuild_regions()
        return changed

    def _straighten_borders(self, rings=8):
        """Where two exact surfaces meet smoothly (a fillet running into a
        wall), the triangles along their border fit both, and which one
        each joined was close to chance: the border zigzagged along the
        mesh, and the faces came out with saw-tooth edges (on a printed
        mount, 82 of 479 edges). Triangles within ``rings`` of such a
        border that fit both surfaces may change sides, and they take the
        sides that make the border shortest (a minimum cut). Triangles that
        fit only one surface stay where they are, so no face moves further
        from the mesh. Returns whether anything changed."""
        from scipy import sparse
        from scipy.sparse.csgraph import maximum_flow

        regs, lab, nb = self.regions, self.label, self.nb
        topo = self.topo
        analytic = np.array([not r.weak and (r.kind in ("plane", "cylinder", "cone", "sphere", "torus")
                                             or hasattr(r.prim, "motion"))
                             for r in regs], dtype=bool)
        L = np.linalg.norm(self.V[topo.he_to] - self.V[topo.he_from], axis=1).reshape(-1, 3)
        unit = max(float(np.median(L)), 1e-12)
        nl = np.where(nb >= 0, lab[np.maximum(nb, 0)], -1)
        cross = (nl >= 0) & (nl != lab[:, None])
        f_, k_ = np.nonzero(cross)
        a_, b_ = lab[f_], nl[f_, k_]
        keep = (a_ < b_) & analytic[a_] & analytic[b_]
        pairs = np.unique(np.stack([a_[keep], b_[keep]], 1), axis=0) if keep.any() else np.zeros((0, 2), int)
        changed = False
        self._pieces_before = {}
        for r in np.unique(pairs):
            self._pieces_before[int(r)] = self._pieces(lab == r)
        for a, b in pairs:
            # the triangles of either surface near their border
            on = (lab == a) | (lab == b)
            front = np.unique(np.r_[f_[(a_ == a) & (b_ == b)], f_[(a_ == b) & (b_ == a)]])
            front = front[on[front]]
            seen = np.zeros(len(lab), dtype=bool)
            seen[front] = True
            for _ in range(rings):
                n = nb[front].reshape(-1)
                n = np.unique(n[n >= 0])
                n = n[on[n] & ~seen[n]]
                if not len(n):
                    break
                seen[n] = True
                front = n
            near = np.nonzero(seen)[0]
            free = near[self.accept(regs[a].prim, regs[a].sense, near)
                        & self.accept(regs[b].prim, regs[b].sense, near)]
            if len(free) < 2:
                continue
            # graph: the free triangles, plus a source (side a) and a sink
            # (side b) standing for the triangles that stay
            idx = np.full(len(lab), -1)
            idx[free] = np.arange(len(free))
            src, snk = len(free), len(free) + 1
            rows, cols, caps = [], [], []
            # how well each surface fits each free triangle: moving one to the surface it
            # fits worse costs FIT_WEIGHT x (distance / tolerance)^2 (a typical edge of
            # border weighs 100), so the border keeps triangles on their better surface
            # (both P1S braces: rows went to the surface they fit worse, -1.2% and -1.8%
            # volume, while the mirror image came out right)
            da = self.face_error(regs[a].prim, regs[a].sense, free)[0] / max(self.tol, 1e-12)
            db = self.face_error(regs[b].prim, regs[b].sense, free)[0] / max(self.tol, 1e-12)
            on_a = np.round(FIT_WEIGHT * np.square(np.clip(db, 0, 1))).astype(np.int64)   # (cut if it goes to b)
            on_b = np.round(FIT_WEIGHT * np.square(np.clip(da, 0, 1))).astype(np.int64)   # (cut if it goes to a)
            ia = np.nonzero(on_a > 0)[0]
            ib = np.nonzero(on_b > 0)[0]
            rows += [np.full(len(ia), src), ib]
            cols += [ia, np.full(len(ib), snk)]
            caps += [on_a[ia], on_b[ib]]
            for k in range(3):
                o = nb[free, k]
                w = np.maximum(1, np.round(100 * L[free, k] / unit)).astype(np.int64)
                ok = o >= 0
                inner = ok & (idx[np.maximum(o, 0)] >= 0)
                rows.append(idx[free[inner]])
                cols.append(idx[o[inner]])
                caps.append(w[inner])
                for side, node in ((a, src), (b, snk)):
                    fixed = ok & ~inner & (lab[np.maximum(o, 0)] == side)
                    i = idx[free[fixed]]
                    if node == src:
                        rows.append(np.full(len(i), src))
                        cols.append(i)
                    else:
                        rows.append(i)
                        cols.append(np.full(len(i), snk))
                    caps.append(w[fixed])
            rows, cols, caps = np.concatenate(rows), np.concatenate(cols), np.concatenate(caps)
            if not ((rows == src).any() and (cols == snk).any()):
                continue  # one surface is all band: nothing holds it in place
            n = len(free) + 2
            G = sparse.coo_matrix((caps.astype(np.int32), (rows, cols)), shape=(n, n)).tocsr()
            G.sum_duplicates()
            flow = maximum_flow(G, src, snk).flow
            # what the source still reaches through unsaturated links is
            # side a; the rest is side b
            R = (G - flow).tocsr()
            R.data[R.data < 0] = 0
            R.eliminate_zeros()
            # (a reverse link carries back what flowed forward)
            back = flow.T.tocsr()
            back.data[back.data < 0] = 0
            R = (R + back).tocsr()
            R.eliminate_zeros()
            reach = np.zeros(n, dtype=bool)
            reach[src] = True
            front_ = np.array([src])
            while len(front_):
                nxt = np.unique(R[front_].indices)
                nxt = nxt[~reach[nxt]]
                reach[nxt] = True
                front_ = nxt
            # Several borders can be equally short (two parallel rows along a
            # fillet): what the source reaches is the shortest border nearest
            # side a, which side is a only by region number, so the same part
            # mirrored got another border. Every node that can't reach the sink
            # is the one nearest side b; the triangles between the two (tied)
            # go together to the side _tied_side picks from their shape.
            RT = R.T.tocsr()
            to_snk = np.zeros(n, dtype=bool)
            to_snk[snk] = True
            front_ = np.array([snk])
            while len(front_):
                nxt = np.unique(RT[front_].indices)
                nxt = nxt[~to_snk[nxt]]
                to_snk[nxt] = True
                front_ = nxt
            tied = np.nonzero(~reach[:len(free)] & ~to_snk[:len(free)])[0]
            if len(tied) and self._tied_side(free[tied], a, b) == a:
                reach[tied] = True
            new = np.where(reach[:len(free)], a, b)
            if not (new != lab[free]).any():
                continue
            old = lab[free].copy()
            lab[free] = new
            # a cut that leaves either surface in pieces (a thin one cut
            # through) is undone: the pieces made faces that failed
            if any(self._pieces(lab == r) > self._pieces_before.get(r, 1) for r in (a, b)):
                lab[free] = old
                continue
            # a cut that squeezes either surface into a strip is undone too:
            # on a wheel rim one 3.7 tolerances wide became 1.3, and the
            # strip's face got triangles at the origin in a slicer's mesher
            after = {r: self._width(lab == r) for r in (a, b)}
            lab[free] = old
            before = {r: self._width(lab == r) for r in (a, b)}
            if any(after[r] < 2 * self.tol and after[r] < before[r] for r in (a, b)):
                continue
            lab[free] = new
            changed = True
        if changed:
            # (no refits or merges: the surfaces haven't changed)
            self._rebuild_regions(refit=False, merge=False)
        return changed

    # cosine: tied triangles' mean agreement with two surfaces' normals closer than this
    # is a tie (a fillet row 11 degrees off a wall differs by 0.02)
    TIE_COS = 1e-4
    # share of the larger region's area: regions closer in area than this are a tie
    TIE_AREA = 1e-6

    def _tied_side(self, faces, a, b):
        """Which of regions a and b takes triangles that fit both, when giving
        them to either leaves an equally short border; from the shape alone, so
        the answer doesn't depend on the order of triangles or regions: the
        surface their directions agree with better (area weighted); then a curved
        surface over a flat one (the border then runs along the tangent line,
        which lies on both); then the larger region; then the region whose
        area-weighted centre comes first by x, then y, then z."""
        regs = self.regions
        w = self.fa[faces]
        cen = self.V[self.F[faces]].mean(1)
        agree = []
        for r in (a, b):
            nrm = regs[r].prim.normal(cen) * regs[r].sense
            agree.append(float(((self.fn[faces] * nrm).sum(1) * w).sum() / max(w.sum(), 1e-300)))
        if abs(agree[0] - agree[1]) > self.TIE_COS:
            return a if agree[0] > agree[1] else b
        flat = [regs[r].kind == "plane" for r in (a, b)]
        if flat[0] != flat[1]:
            return b if flat[0] else a
        area = [float(self.fa[regs[r].faces].sum()) for r in (a, b)]
        if abs(area[0] - area[1]) > self.TIE_AREA * max(area):
            return a if area[0] > area[1] else b
        c = []
        for r in (a, b):
            fr = regs[r].faces
            wr = self.fa[fr]
            c.append(tuple(np.round((self.V[self.F[fr]].mean(1) * wr[:, None]).sum(0) / max(wr.sum(), 1e-300), 9)))
        return a if c[0] <= c[1] else b

    def _width(self, mask):
        """Mean width of a set of triangles: twice their area over the
        length of their outline."""
        faces = np.nonzero(mask)[0]
        if not len(faces):
            return np.inf
        he = (3 * faces[:, None] + np.arange(3)[None]).reshape(-1)
        twin = self.topo.twin[he]
        outer = (twin < 0) | ~mask[np.maximum(twin, 0) // 3]
        a = self.V[self.topo.he_from[he[outer]]]
        b = self.V[self.topo.he_to[he[outer]]]
        perim = float(np.linalg.norm(b - a, axis=1).sum())
        return 2.0 * float(self.fa[faces].sum()) / perim if perim > 0 else np.inf

    def _pieces(self, mask):
        """How many separate pieces the triangles in ``mask`` make."""
        from scipy import sparse
        from scipy.sparse.csgraph import connected_components

        f = np.nonzero(mask)[0]
        if not len(f):
            return 0
        idx = np.full(len(mask), -1)
        idx[f] = np.arange(len(f))
        n = self.nb[f]
        ok = (n >= 0) & mask[np.maximum(n, 0)]
        r = np.repeat(np.arange(len(f)), 3)[ok.reshape(-1)]
        c = idx[n[ok]]
        G = sparse.coo_matrix((np.ones(len(r)), (r, c)), shape=(len(f), len(f)))
        return connected_components(G, directed=False)[0]

    def _flat_slivers_to_long_edge(self):
        """Give each triangle with no area to speak of (its corners in a line) to the
        region across its longest edge: it has no surface of its own, and held by a
        short edge it makes a spike of zero width in its face's outline, whose two
        sides OpenCASCADE finds crossing (Solar Panel Bracket Large: two such spikes
        broke a plane and a freeform face, and the whole body was saved faceted).
        Returns True if anything changed."""
        lab, nb, topo = self.label, self.nb, self.topo
        L = np.linalg.norm(self.V[topo.he_to] - self.V[topo.he_from], axis=1).reshape(-1, 3)
        k = L.argmax(1)
        rows = np.arange(len(lab))
        h = 2.0 * self.fa / np.maximum(L[rows, k], 1e-300)
        o = nb[rows, k]
        changed = False
        # (a fan of them along one long edge passes the region on one by one)
        for _ in range(3):
            low = h < SLIVER_HEIGHT * self.tol
            # (a needle at the very tip of a flat face beside a freeform one goes at a greater height: it
            # carries the flat face's corner past where its surfaces meet. Rak N: one 0.01 mm high and
            # 0.96 long put a corner 0.5 mm along a cone's arc, the edges beside it crossed there, and
            # the mesher dropped the face, leaving 815 of the part's 846 open edges)
            nbl = np.where(nb >= 0, lab[np.maximum(nb, 0)], lab[:, None])
            tip = (nbl != lab[:, None]).sum(1) == 2
            for f in np.nonzero(tip & ~low & (h < TIP_HEIGHT * self.tol) & (o >= 0))[0]:
                q = lab[o[f]]
                if q != lab[f] and q >= 0 and self.regions[lab[f]].kind == "plane" and self.regions[q].kind == "freeform":
                    low[f] = True
            move = np.nonzero(low & (o >= 0) & (lab[np.maximum(o, 0)] != lab))[0]
            if not len(move):
                break
            lab[move] = lab[o[move]]
            changed = True
        if changed:
            # (the surfaces stay as they are and no regions merge)
            self._rebuild_regions(refit=False, merge=False)
        return changed

    def _absorb_isolated_fragments(self):
        """Absorb triangles that are completely surrounded by other regions.

        A triangle with no same-region neighbour creates a disconnected face
        component that OpenCASCADE cannot represent as a single valid face.
        This arises when split_pinched_regions re-labels some triangles and
        leaves tiny fragments behind.  Each such triangle is merged into
        whichever neighbour has the lowest gap to its surface; ties are broken
        by region size (larger region = more stable boundary).

        Does not run the majority pass or touch any other region boundaries.
        Returns True if anything changed.
        """
        regs, lab, nb = self.regions, self.label, self.nb
        nl = np.where(nb >= 0, lab[np.maximum(nb, 0)], -1)
        other = (nl >= 0) & (nl != lab[:, None])
        isolated = np.nonzero(other.all(1) & (nl >= 0).any(1))[0]
        # (the one triangle a pinched plane's cut took off: see _shortest_cut)
        cusps = getattr(self, "cusps", None)
        if cusps:
            isolated = isolated[~np.isin(isolated, list(cusps))]
        if not len(isolated):
            return False
        best_dst = np.full(len(isolated), -1, dtype=np.int64)
        gap_best = np.full(len(isolated), np.inf)
        sizes = np.array([len(r.faces) for r in regs])
        for edge in range(3):
            dst = nl[isolated, edge]
            valid = dst >= 0
            for rj in np.unique(dst[valid]):
                k = np.nonzero(valid & (dst == rj))[0]
                g = self._gap(regs[rj].prim, isolated[k])
                # (a designed plane takes only what lies on it: on SMA-USB a lone triangle
                # 2 mm2, with a corner 0.013 mm off, joined a wall and doubled its outline back)
                near = getattr(regs[rj].prim, "on_design", None)
                if near is not None:
                    g = np.where(g <= near, g, 1e30)
                for ki, idx in enumerate(k):
                    better = g[ki] < gap_best[idx] - 1e-10
                    same_gap = abs(g[ki] - gap_best[idx]) < 1e-10
                    bigger = best_dst[idx] < 0 or sizes[rj] > sizes[best_dst[idx]]
                    if better or (same_gap and bigger):
                        gap_best[idx] = g[ki]
                        best_dst[idx] = rj
        # Only absorb if the destination surface actually fits the fragment
        # within tolerance.  A fragment with gap > tol to all neighbours is
        # genuinely ambiguous — leave it for the invalid-face demotion path
        # rather than forcing it into a region whose surface it doesn't match.
        move = (best_dst >= 0) & (gap_best <= self.tol)
        if not move.any():
            return False
        lab[isolated[move]] = best_dst[move]
        # (the surfaces stay as they are and no regions merge: two
        # neighbouring cylinders of a worm gear merged into one that
        # followed neither closely, between the build's rounds)
        self._rebuild_regions(refit=False, merge=False)
        return True

    def _absorb_folded_islands(self):
        """A small region wholly inside a plane's region, within the tolerance of that plane and
        facing away from it, joins it. Such a fold of the mesh can't be a hole in a flat face:
        seen along the plane the triangles round it lie over it, so the hole's outline winds the
        wrong way, and the whole face is invalid for it (test14: one triangle of 0.5 mm2 cost
        a 1,726 mm2 wall; before designed planes Rak's walls lost out to a 0.1 mm2 fold the same
        way). Returns whether anything changed."""
        regs, lab, nb = self.regions, self.label, self.nb
        nl = np.where(nb >= 0, lab[np.maximum(nb, 0)], -1)
        changed = False
        for ri, reg in enumerate(regs):
            faces = np.asarray(reg.faces)
            if not len(faces) or len(faces) > FOLD_TRIS:
                continue
            round_it = nl[faces]
            out = np.unique(round_it[(round_it != ri)])
            if len(out) != 1 or out[0] < 0:
                continue
            host = regs[int(out[0])]
            if host.kind != "plane" or host.facet or getattr(host.prim, "on_design", None) is not None:
                continue
            facing = host.prim.normal(np.zeros((1, 3)))[0] * host.sense
            if float((self.fn[faces] * self.fa[faces, None] @ facing).sum()) > 0:
                continue
            if self._gap(host.prim, faces).max() <= self.tol:
                lab[faces] = int(out[0])
                changed = True
        if changed:
            self._rebuild_regions(refit=False, merge=False)
        return changed

    def _absorb_self_crossing_strips(self, sources, passes=4):
        """Try to remove border triangles from faces whose *built* wire crosses.

        This is deliberately not part of normal segmentation.  It is a
        second, topology-checked attempt after OpenCASCADE has proved that a
        face's wire crosses itself.  A candidate triangle must share one edge
        with a neighbouring analytic surface (so at least one of that edge's
        two vertices already participates in a face of the neighbour), and the
        whole triangle must fit the neighbour within tolerance and better than
        its current surface.  The caller builds the result again and keeps it
        only if the reported self-crossing actually decreases without adding
        invalid faces.  The purely geometric criterion (shared-edge anchor +
        gap improvement) is model-agnostic: it fires wherever a region boundary
        produces a crossing wire, regardless of the model.
        """
        regs, lab, nb, F = self.regions, self.label, self.nb, self.F
        sources = set(sources)
        if not sources:
            return False
        nr = len(regs)
        target = np.array([not r.weak and (r.kind in ("plane", "cylinder", "cone", "sphere", "torus")
                                           or hasattr(r.prim, "motion")) for r in regs], dtype=bool)
        changed = False
        for _ in range(passes):
            nl = np.where(nb >= 0, lab[np.maximum(nb, 0)], -1)
            touch = np.unique(F.reshape(-1).astype(np.int64) * nr + np.repeat(lab, 3))
            cand = np.nonzero(np.isin(lab, tuple(sources)) & (nl != lab[:, None]).any(1))[0]
            best = np.full(len(cand), -1)
            for edge in range(3):
                dst = nl[cand, edge]
                ok = (dst >= 0) & (dst != lab[cand]) & target[np.maximum(dst, 0)] & (best < 0)
                # A candidate triangle is anchored at the boundary when at
                # least one vertex of the shared edge (the edge that touches
                # the neighbour) already participates in a face of that
                # neighbour.  Half-edge convention: nb[fi, e] is the
                # neighbour across the edge from F[fi, e] to F[fi, (e+1)%3].
                dmax = np.maximum(dst, 0)
                v0 = F[cand, edge].astype(np.int64) * nr + dmax
                v1 = F[cand, (edge + 1) % 3].astype(np.int64) * nr + dmax
                ok &= np.isin(v0, touch) | np.isin(v1, touch)
                best[ok] = dst[ok]
            keep = best >= 0
            cand, best = cand[keep], best[keep]
            if not len(cand):
                break
            gap_new = np.full(len(cand), np.inf)
            gap_own = np.full(len(cand), np.inf)
            for rj in np.unique(best):
                k = np.nonzero(best == rj)[0]
                fit = self.accept(regs[rj].prim, regs[rj].sense, cand[k])
                gap_new[k[fit]] = self._gap(regs[rj].prim, cand[k[fit]])
            for ri in np.unique(lab[cand]):
                k = np.nonzero(lab[cand] == ri)[0]
                gap_own[k] = self._gap(regs[ri].prim, cand[k])
            move = (gap_new <= self.tol) & (gap_new < gap_own)
            if not move.any():
                break
            lab[cand[move]] = best[move]
            changed = True
        if changed:
            self._rebuild_regions()
        return changed

    def _find_sweeps(self, sharp_deg=30.0, min_regions=3, ff_pass=False):
        """Smooth patches (bounded by sharp edges) that one swept surface
        explains (see sweep.py: a helical gear's tooth flank, a thread, a
        straight gear's tooth side) become one face, instead of the many
        small planes, cylinders and freeform pieces that each follow a bit
        of it. Patches already one good analytic surface are left alone.
        Returns the number of patches replaced."""
        from scipy import sparse
        from scipy.sparse.csgraph import connected_components

        from .sweep import MAX_RMS_DEG, fit_motion, fit_swept, motion_rms

        F, fn, fa, nb, lab = self.F, self.fn, self.fa, self.nb, self.label
        nf = len(F)
        rows = np.repeat(np.arange(nf), 3)
        cols = nb.reshape(-1)
        m = cols >= 0
        smooth = m.copy()
        smooth[m] = (fn[rows[m]] * fn[cols[m]]).sum(1) >= np.cos(np.radians(sharp_deg))
        def takeable(reg):
            """(profile surfaces, DESIGN_SWEEP_LOCKED_FF) a locked freeform patch of stl2curves may go to a sweep that
            holds every triangle of it (the Redesign Consultant's rule b, 2026-11-20): 10 designer extrusions and
            revolutions on 7 easy ABC parts were held by locked freeform pieces after package A's gate
            (freeform/profile/LOSS2_TABLE.md, row L). Locked planes, cylinders, cones, spheres, tori, threads and
            sweeps are never taken."""
            # (a second pass of its own, ff_pass: let in from the start, a locked freeform patch changed the patches
            # every other sweep was found on, and 00009594 and 00001910 came out worse, 15 > 18 and 56 > 59)
            if (_SWEEP_TAKES_SKETCH and not ff_pass and bool(_locked(reg.prim))
                    and getattr(getattr(reg.prim, "motion", None), "kind", None) == "extrusion"):
                return True   # (DESIGN_SWEEP_TAKES_SKETCH: a sketch's locked extrusion, judged at the take below)
            return (ff_pass and _SWEEP_LOCKED_FF and _SWEEP_UNLOCKED and bool(_locked(reg.prim)) and reg.kind == "freeform"
                    and not hasattr(reg.prim, "motion"))

        if _SWEEP_UNLOCKED:
            # (profile surfaces, B2) a locked surface's triangles are left out of the smooth patches instead of
            # vetoing the whole patch: one locked torus or sphere elsewhere in a patch kept 18 designer extrusions and
            # revolutions on 14 easy ABC parts from ever being proposed (freeform/profile/A1_TABLE.md). The locked
            # surfaces themselves are untouched; only the free triangles beside them are tried.
            lk = np.array([(bool(_locked(r.prim)) and not takeable(r)) or (ff_pass and hasattr(r.prim, "motion"))
                           for r in self.regions] + [False])
            tlk = lk[lab]
            smooth &= ~tlk[rows]
            smooth[m] &= ~tlk[cols[m]]
        G = sparse.coo_matrix((np.ones(smooth.sum(), np.int8), (rows[smooth], cols[smooth])), shape=(nf, nf))
        ncomp, comp = connected_components(G, directed=False)
        total = float(fa.sum())
        order = np.argsort(comp, kind="stable")
        starts = np.r_[0, np.nonzero(np.diff(comp[order]))[0] + 1, nf]
        cen = self.V[F].mean(1)
        found = 0
        kinds, sure = {}, 1.0
        cands = []
        tr = bool(_os.environ.get("DESIGN_TRACE_SWEEP"))
        # (trace: per triangle, what became of its smooth patch: 1 small, 2 few regions, 3 locked, 4 one good surface,
        # 5 a candidate; and of its candidate piece: see the codes further on)
        t_comp = np.zeros(nf, np.int8)
        t_cand = np.zeros(nf, np.int8)
        t_lab0 = lab.copy() if tr else None
        for k in range(len(starts) - 1):
            faces = order[starts[k]:starts[k + 1]]
            # (no limit on area: a ring gear's flanks are each a tiny share
            # of the part)
            if len(faces) < 12 or fa[faces].sum() < 1e-5 * total:
                t_comp[faces] = 1
                continue
            regs = np.unique(lab[faces])
            if ff_pass and not any(takeable(self.regions[r]) for r in regs if r >= 0):
                continue  # (the second pass tries only patches holding a locked freeform patch)
            if len(regs) < min_regions:
                t_comp[faces] = 2
                continue  # already one or two faces: nothing to gain
            if any(_locked(self.regions[r].prim) and not takeable(self.regions[r]) for r in regs):
                t_comp[faces] = 3
                continue  # (stl2curves' surfaces stay: see _locked)
            # one good analytic surface covering nearly all of it stays
            areas = np.bincount(np.searchsorted(regs, lab[faces]), weights=fa[faces])
            top = self.regions[regs[int(np.argmax(areas))]]
            if areas.max() > 0.95 * areas.sum() and not top.weak and top.kind != "freeform":
                t_comp[faces] = 4
                continue
            t_comp[faces] = 5
            cands.append(faces)
        # The patches of one part often share one motion (all flanks of a
        # gear screw about its axis): fitted on all of them at once it is
        # far better determined than on one thin flank (whose normals barely
        # vary), and the flanks come out exactly alike. Groups of patches
        # that agree on a motion get it; the rest use their own.
        own = [fit_motion(cen[f], fn[f], fa[f]) for f in cands]
        # a patch no one motion explains may hold parts that one does (a
        # filleted extrusion: side, fillet and top are one smooth patch)
        split = []
        for f, m in zip(cands, own):
            subs = self._sub_patches(f, min_regions) if m is None else []
            split += subs if subs else [(f, m)]
        cands = [f for f, _ in split]
        own = [m for _, m in split]
        motion = list(own)
        left = set(range(len(cands)))
        area = [float(fa[f].sum()) for f in cands]

        def agree(mot):
            return [i for i in left if motion_rms(mot, cen[cands[i]], fn[cands[i]], fa[cands[i]]) <= MAX_RMS_DEG]

        def fit_on(idx):
            u = np.concatenate([cands[i] for i in idx])
            return fit_motion(cen[u], fn[u], fa[u])

        while len(left) >= 2:
            hyps = []
            swept_like = [i for i in left if own[i] is not None and own[i].kind != "revolution"]
            if len(swept_like) >= 2:
                hyps.append(fit_on(swept_like))
            big = sorted((i for i in left if own[i] is not None), key=lambda i: -area[i])[:20]
            hyps += [own[i] for i in big]
            # a thin flank alone can't tell its motion for sure (its normals
            # barely vary), but it can propose one: kept only when other
            # patches agree, and then refitted on all of them
            unsure = sorted((i for i in left if own[i] is None), key=lambda i: -area[i])[:20]
            hyps += [fit_motion(cen[cands[i]], fn[cands[i]], fa[cands[i]], min_gap=1.2) for i in unsure]
            best, best_area = None, 0.0
            for h in hyps:
                if h is None:
                    continue
                g = agree(h)
                ga = sum(area[i] for i in g)
                if len(g) >= 2 and ga > best_area:
                    best, best_area, group = h, ga, g
            if best is None:
                break
            ref = fit_on(group)
            if ref is None:
                # the group together must be sure of it (a proposal from a
                # thin patch alone is not enough)
                for i in group:
                    left.discard(i)
                continue
            group = agree(ref) or group
            for i in group:
                motion[i] = ref
            left -= set(group)
        # candidate codes: 10 no motion, 11 one simple surface, 12 no swept fit, 13 swept fit off, 14 comes back over itself,
        # 15 between corners off, 16 no better than now, 17 closed and not halved, 18 cut at a profile corner, 19 pole left out,
        # 20 taken, 21 exact surfaces kept, 22 only part of a locked freeform patch, 23 regions followed worse left out;
        # t_mot the motion's kind
        t_mot = np.zeros(nf, np.int8)
        t_dev = np.full(nf, np.nan, np.float32)
        t_piece = np.full(nf, -1, np.int32)
        MK = {"extrusion": 1, "revolution": 2, "helix": 3, "taper": 4}
        kink_depth = {}     # (C2: how often a candidate's piece was cut at a profile corner)
        if _SWEEP_CLAMP:
            from . import sweep as _sw
            clamp0 = list(_sw.CLAMP_COUNT)
        pole_parent = {}    # (DESIGN_SWEEP_POLE_ANY: a ring tried without its pole -> the candidate it came from)
        no_pole = set()     # (candidates sent back whole after their ring failed: no pole step again)
        t_gaps = []         # (trace only: piece, region, triangles, region's gap, sweep's gap, turn angle)
        t_prof = []         # (trace only: each taken sweep's piece, motion code, closed, kink depth, ordered profile corners)
        self._sweep_keep = set()   # (keep_exact: regions a sweep must not take in)
        def lineage(hf):
            """(DESIGN_SWEEP_GIVE_BACK) the regions a sweep replaces, each cut to the sweep's own triangles hf: what it
            goes back to if its face doesn't build (the pooled-surface path, _unpool), instead of freeform cells. The
            Redesign Consultant's item 2, 2026-11-20: 00001910, 00003385 and 00005019 had swept faces fail at the
            build and their triangles fitted again as cells (freeform/profile/LOSS4_TABLE.md, row D)."""
            if not _SWEEP_GIVE_BACK:
                return None
            parts = []
            for r_ in np.unique(lab[hf]):
                if r_ < 0:
                    return None   # (triangles of no region: nothing whole to go back to)
                old = self.regions[r_]
                piece = Region(old.prim, hf[lab[hf] == r_], old.sense, old.weak)
                piece.facet, piece.cut = old.facet, old.cut
                parts.append(piece)
            return parts

        def give(reg, parts):
            if parts:
                reg.parts, reg.pooled = parts, True
            return reg

        cut_parent = {}     # (CUT_PAYS: a piece cut at a profile corner -> the faces of the piece it was cut from)
        pending = []        # (CUT_PAYS: cut pieces that fit one simple surface, decided once every piece is)

        def keep_exact(i, faces, surf, mot):
            """(profile surfaces, DESIGN_SWEEP_KEEP_EXACT) A plane, cylinder, cone, sphere or torus whose triangles'
            corners all lie on it, where the sweep's don't, is the designer's face: the mesh is inscribed in the design,
            so its corners are on the designed surface. Full-turn revolutions took such faces on 7 of the 243 gate parts
            (00001019's cone of 13,308 triangles, corners 0.000 tolerances off it, 1.1 off the sweep; every lost
            designer face's corners within 0.052, the sweep's 0.24 to 1.2: freeform/profile/r2_join.txt). Those regions
            stay, and each connected piece of the rest is tried again on its own.
            Returns whether the piece was cut."""
            if _SWEEP_KEEP_EXACT not in ("1", "2", "3", "4") or (_SWEEP_KEEP_EXACT == "2" and mot.kind != "revolution"):
                return False
            # ("3": as "2" beside a revolution; beside any other sweep only a region the mesh states: its corners'
            # median within KEEP_STATED of the measured precision (the stated rule's own, exact_lim, as the pipe test
            # reads it), not just within KEEP_CORNER tolerances. 00005532: an extrusion took 900 triangles of a found
            # plane (KEEP_EXACT=1 keeps it, 31 faces as candidate 120); "1" for every sweep also kept arcs invented on an
            # extrusion's chords, whose corners lie on circles within 0.06 tolerances: 6 faces more on the short set)
            stated_only = _SWEEP_KEEP_EXACT in ("3", "4") and mot.kind != "revolution"
            # ("4": as "3", and beside such a sweep only planes: a designer's single extruded face can hold an arc its
            # mesh states exactly, which "3" kept as a cylinder, splitting that face: 00006958, 00009427, js1)
            planes_only = _SWEEP_KEEP_EXACT == "4" and mot.kind != "revolution"
            if stated_only and getattr(self, "exact_lim", None) is None:
                return False
            if kink_depth.get(i, 0) >= 3:
                return False
            keep = []
            for r_ in np.unique(lab[faces]):
                if r_ < 0:
                    continue
                reg = self.regions[r_]
                if reg.kind not in ("plane", "cylinder", "cone", "sphere", "torus") or hasattr(reg.prim, "motion"):
                    continue
                if planes_only and reg.kind != "plane":
                    continue
                g_ = faces[lab[faces] == r_]
                if len(g_) < KEEP_MIN_TRIS:
                    continue
                C_ = self.V[np.unique(F[g_])]
                own_ = float(reg.prim.distance(C_).max())
                if own_ > KEEP_CORNER * self.tol:
                    continue
                if stated_only and float(np.median(reg.prim.distance(C_))) > KEEP_STATED * self.exact_lim:
                    continue
                sw_ = float(surf.distance(C_).max())
                if sw_ > max(KEEP_SWEEP_CORNER * self.tol, 2 * own_):
                    keep.append(int(r_))
            if not keep:
                return False
            self._sweep_keep.update(keep)
            rest = faces[~np.isin(lab[faces], keep)]
            for piece in _cluster_components(rest, self.nb) if len(rest) else []:
                piece = np.asarray(piece)
                if len(piece) >= KINK_MIN_TRIS:
                    kink_depth[len(cands)] = kink_depth.get(i, 0) + 1
                    cands.append(piece)
                    motion.append(motion[i])
            return True

        def sketch_worse(faces, surf, mot):
            """(profile surfaces, DESIGN_SWEEP_TAKES_SKETCH) Whether a candidate that holds a sketch's locked extrusion
            would do worse by it: the sketch's motion not the candidate's (directions SKETCH_DIR_DEG apart: two real
            extrusions side by side, a step or a boss on a wall), or the candidate's surface holding the sketch's own
            corners farther than the sketch held them (SKETCH_HOLD of the measured precision, the sketch's fit limit,
            or 1.1 times the sketch's own distance). The sketch locks part of a designer extrusion and the rest stays
            freeform; its locked triangles were left out of the patch, so the face was never offered whole (11 of the
            93 parts' designer extrusions, freeform/profile/CENSUS_C93.md). Then the lock stays."""
            lim_ = getattr(self, "exact_lim", None)
            for r_ in np.unique(lab[faces]):
                if r_ < 0:
                    continue
                p_ = self.regions[r_].prim
                if not (_locked(p_) and getattr(getattr(p_, "motion", None), "kind", None) == "extrusion"):
                    continue
                if lim_ is None or abs(float(np.dot(p_.motion.d, mot.d))) < np.cos(np.radians(SKETCH_DIR_DEG)):
                    return True
                C_ = self.V[np.unique(F[faces[lab[faces] == r_]])]
                if float(surf.distance(C_).max()) > max(SKETCH_HOLD * lim_, 1.1 * float(np.abs(p_.distance(C_)).max())):
                    return True
            return False

        def cut_at_kink(i, faces, surf, Pts, lim):
            """(profile surfaces, C2, DESIGN_SWEEP_KINK) The points that stand off a swept fit (Pts farther than lim)
            are often one ring: one point of the profile where it has a corner the smooth curve rounds off, between
            two faces the designer drew (00001910: 218 of 10,310 corners, all at r 9.263, z 0, where two designer
            revolutions meet, 5.4 tolerances off; 00005019: 37 corners at one profile point beside a cylinder; the
            axis was right). The piece is cut there and each side tried as its own candidate.
            Returns whether the piece was cut."""
            if not _SWEEP_KINK or kink_depth.get(i, 0) >= 2 or surf.curve.closed:
                return False
            far = surf.distance(Pts) > lim
            if not far.any():
                return False
            _, sv = surf.curve.nearest(surf.motion.to_profile(Pts[far])[0])
            _, sc = surf.curve.nearest(surf.motion.to_profile(cen[faces])[0])
            lo_s, hi_s = float(sv.min()), float(sv.max())
            # (only inside the profile. Tried and taken out, 2026-11-20: leaving out a piece's end where its far points
            # lie. On 00009471, where the profile closes onto the axis, the far points moved outward with each cut and
            # no result changed; the curve's fit near the axis is the open question, profile/STEP2.md)
            if float(np.ptp(sv)) > KINK_SPREAD or lo_s <= float(sc.min()) + KINK_SPREAD or hi_s >= float(sc.max()) - KINK_SPREAD:
                # (DESIGN_SWEEP_STRETCH) not one point but one short stretch: 00008230's blade, two designer
                # revolutions joined by a rounded tip, had its far corners all at the tip (s 0.49 to 0.54); cut out,
                # the sides fit at 0.66 and 0.77 tolerances (freeform/profile, probe_stage.py). The stretch is tried
                # on its own too: there it is often one torus.
                if not _SWEEP_STRETCH or len(sv) < 10:
                    return False
                lo_s, hi_s = (float(x) for x in np.quantile(sv, [0.02, 0.98]))
                if hi_s - lo_s > STRETCH_SPAN * float(np.ptp(sc)) or lo_s <= float(sc.min()) + KINK_SPREAD                         or hi_s >= float(sc.max()) - KINK_SPREAD:
                    return False
                parts = [faces[sc < lo_s], faces[(sc >= lo_s) & (sc < hi_s)], faces[sc >= hi_s]]
                if min(len(parts[0]), len(parts[2])) < KINK_MIN_TRIS:
                    return False
                parts = [q for q in parts if len(q) >= KINK_MIN_TRIS]
            else:
                s_k = float(np.median(sv))
                parts = [faces[sc < s_k], faces[sc >= s_k]]
                if min(len(q) for q in parts) < KINK_MIN_TRIS:
                    return False
            for q in parts:
                kink_depth[len(cands)] = kink_depth.get(i, 0) + 1
                cut_parent[len(cands)] = faces
                cands.append(q)
                motion.append(motion[i])
            return True
        for i, faces in enumerate(cands):
            vid = np.unique(F[faces])
            mot = motion[i]
            t_piece[faces] = i
            if mot is None:
                t_cand[faces] = 10
                continue
            t_mot[faces] = MK.get(mot.kind, 9)
            if True:
                # one cone, cylinder, sphere or torus, when it fits, is
                # better than a sweep: a turned straight line or arc is one
                # (a faceted chamfer has corners only at its two ends, too
                # few for a profile curve), so are lines through one point
                # along a circle, and pieces of one cylinder that a patch
                # holds (extruded, they followed a printed liner 2.5 times
                # less closely than the cylinder)
                prim = self._revolved_analytic(faces)
                if prim is not None:
                    refused, prim_kept = self._stated_refuses(prim, faces)
                    if refused:
                        # (DESIGN_SWEEP_STATED) the final pass would send this surface to freeform: the piece stays a
                        # sweep candidate. 00005599: once the designer's torus was claimed exactly, the turned piece
                        # beside it became a cone of 85.5 degrees at the ordinary tolerance (median corner 71 exact
                        # limits), which R1 then sent to two freeform cells: 11 faces against the designer's 5.
                        t_cand[faces] = 25
                        prim = None
                    else:
                        prim = prim_kept
                if prim is not None:
                    t_cand[faces] = 11
                    if _SWEEP_CUT_PAYS and i in cut_parent:
                        # (DESIGN_SWEEP_CUT_PAYS) the cut is a trial: its simple piece is decided once every piece is
                        # (after the loop). 00007878: a stretch cut's middle became a torus of 35 triangles, both
                        # sides were refused, and the part had one invented face more.
                        pending.append((i, faces, prim))
                        continue
                    lab[faces] = len(self.regions)
                    self.regions.append(Region(prim, faces, self.sense_of(prim, faces)))
                    found += 1
                    continue
            surf, dev = fit_swept(cen[faces], fn[faces], fa[faces], self.tol, X=self.V[vid], motion=mot)
            if _SWEEP_AXIS and mot.kind == "revolution" and (surf is None or dev > self.tol):
                # (profile surfaces, C2) the axis read from normals is too rough for a gently curved or partial turn:
                # 00001910, 00005019 and 00002959's designer revolutions were fitted 5 to 8 tolerances off
                # (freeform/profile/A1_TABLE.md). Refined on the corners, and kept only if they then lie closer.
                from .sweep import refine_revolution
                better = refine_revolution(mot, self.V[vid])
                if better is not mot:
                    s2, d2 = fit_swept(cen[faces], fn[faces], fa[faces], self.tol, X=self.V[vid], motion=better)
                    if s2 is not None and d2 < dev:
                        surf, dev = s2, d2
            if surf is None:
                t_cand[faces] = 12
                continue
            t_dev[faces] = dev / self.tol
            if dev > self.tol and cut_at_kink(i, faces, surf, self.V[vid], self.tol):
                t_cand[faces] = 18
                continue
            if dev > self.tol:
                t_cand[faces] = 13
                continue
            mot = surf.motion
            # all the way round (a thread): not yet. A turned face short of
            # a full turn is one face (the rounded rim round a hole, broken
            # only where an arm leaves it), as long as its range, margins
            # included, doesn't come back over itself
            most = 1.95 * np.pi if mot.kind == "revolution" else 1.6 * np.pi
            full_turn = False
            if mot.kind != "extrusion" and mot.turns(surf.t_range[1] - surf.t_range[0]) > most:
                # (profile surfaces, C1) a revolution all the way round, of an open profile, is two half turns: 5
                # designer revolutions on 4 easy ABC parts were refused here, 00009471's 60% of its part
                # (freeform/profile/A1_TABLE.md). A closed profile all the way round (a torus-like ring) is not.
                full_turn = _SWEEP_TURN and mot.kind == "revolution" and not surf.curve.closed
                if not full_turn:
                    t_cand[faces] = 14
                    continue
                # a full turn whose profile reaches the axis meets it in a pole, where the angle round it is undefined
                # and a half turn's edges can't be placed: 00005032's two halves, pole to pole, came out inside out
                # (-8% of their triangles' area). The triangles at the pole are left to the surfaces they had, and the
                # ring without them is tried again.
                Xv = self.V[vid]
                rel = Xv - mot.a
                rad = np.linalg.norm(rel - np.outer(rel @ mot.d, mot.d), axis=1)
                on_axis = rad < self.tol_mid
                if on_axis.any() and kink_depth.get(i, 0) < 2:
                    pole_v = vid[on_axis]
                    at_pole = np.isin(F[faces], pole_v).any(1)
                    rest = faces[~at_pole]
                    if len(rest) >= KINK_MIN_TRIS and at_pole.any():
                        kink_depth[len(cands)] = kink_depth.get(i, 0) + 1
                        cands.append(rest)
                        motion.append(motion[i])
                        t_cand[faces] = 19
                        continue
            if _SWEEP_POLE_ANY and mot.kind == "revolution" and not full_turn and kink_depth.get(i, 0) < 2 and i not in no_pole:
                # (profile surfaces, DESIGN_SWEEP_POLE_ANY) a partial turn whose profile reaches the axis meets it in a
                # pole too: 00003385 f0, 299 degrees, its profile 0.04 mm from the axis (tol_mid 0.14), held the mesh
                # (0.085 mm at the worst point) but its face's outline left out part of it at the pole, 1.88 mm off, and it
                # became 343 freeform faces. As for a full turn: the triangles at the pole stay with their surfaces, and
                # the ring without them is tried again.
                Xv = self.V[vid]
                rel = Xv - mot.a
                rad = np.linalg.norm(rel - np.outer(rel @ mot.d, mot.d), axis=1)
                on_axis = rad < self.tol_mid
                if on_axis.any():
                    at_pole = np.isin(F[faces], vid[on_axis]).any(1)
                    rest = faces[~at_pole]
                    if len(rest) >= KINK_MIN_TRIS and at_pole.any():
                        pole_parent[len(cands)] = i
                        kink_depth[len(cands)] = kink_depth.get(i, 0) + 1
                        cands.append(rest)
                        motion.append(motion[i])
                        t_cand[faces] = 19
                        continue
            # every triangle of it on the surface, between its corners too
            T = self.V[F[faces]]
            M = np.concatenate([T, (T + np.roll(T, -1, axis=1)) / 2], axis=1).reshape(-1, 3)
            if (self._swept_chord_gap(surf, faces, corners_only_mid=True).max() if _SWEEP_CHORD
                    else surf.distance(M).max()) > self.tol_mid:
                if cut_at_kink(i, faces, surf, M, self.tol_mid):
                    t_cand[faces] = 18
                    continue
                t_cand[faces] = 15
                continue
            if tr:
                # (trace only: each region the piece would replace, its own largest gap and the sweep's on its triangles)
                for r_ in np.unique(lab[faces]):
                    if r_ < 0:
                        continue
                    g_ = faces[lab[faces] == r_]
                    C_ = self.V[np.unique(F[g_])]
                    cr_ = self.regions[r_].prim.distance(C_)
                    cs_ = surf.distance(C_)
                    t_gaps.append((i, int(r_), len(g_), float(self._gap(self.regions[r_].prim, g_).max()),
                                   float(self._gap(surf, g_).max()), float(mot.turns(surf.t_range[1] - surf.t_range[0])),
                                   float(cr_.max()), float(np.percentile(cr_, 95)), float(cs_.max()),
                                   float(np.percentile(cs_, 95))))
            if keep_exact(i, faces, surf, mot):
                t_cand[faces] = 21
                continue
            if not self._no_worse(surf, faces, over_ff=_SWEEP_OVER_FF):
                if i in pole_parent:
                    # (DESIGN_SWEEP_POLE_ANY) the ring without its pole is taken whole or not at all: retried in pieces
                    # it left 00003385 83 more invented faces (pa1, 112 > 195), small planes spread over the ring. The
                    # candidate it came from goes back whole, as it was before the pole step.
                    j = pole_parent[i]
                    no_pole.add(len(cands))
                    kink_depth[len(cands)] = kink_depth.get(j, 0)
                    cands.append(cands[j])
                    motion.append(motion[j])
                    t_cand[faces] = 28
                    continue
                if _SWEEP_OVER_FF and kink_depth.get(i, 0) < 3:
                    # the regions other than freeform that the sweep follows worse stay, and the rest is tried again
                    # (00008230: a blade side of 10,405 triangles, 0.79 tolerances, vetoed by a plane strip of 153 it
                    # missed by 2.9)
                    worse = []
                    for r_ in np.unique(lab[faces]):
                        reg = self.regions[r_] if r_ >= 0 else None
                        if reg is None or (reg.kind == "freeform" and not hasattr(reg.prim, "motion")):
                            continue
                        g_ = faces[lab[faces] == r_]
                        if float(self._gap(surf, g_).max()) > 1.1 * float(self._gap(reg.prim, g_).max()):
                            worse.append(int(r_))
                    rest = faces[~np.isin(lab[faces], worse)] if worse else faces[:0]
                    if worse and len(rest) >= KINK_MIN_TRIS:
                        for piece in _cluster_components(rest, self.nb):
                            piece = np.asarray(piece)
                            if len(piece) >= KINK_MIN_TRIS:
                                kink_depth[len(cands)] = kink_depth.get(i, 0) + 1
                                cands.append(piece)
                                motion.append(motion[i])
                        t_cand[faces] = 23
                        continue
                t_cand[faces] = 16
                continue
            if _SWEEP_TAKES_SKETCH and sketch_worse(faces, surf, mot):
                t_cand[faces] = 27
                continue
            if _SWEEP_LOCKED_FF:
                # a locked freeform patch goes whole or not at all: what would be left of it is no region
                part_ = [r_ for r_ in np.unique(lab[faces]) if r_ >= 0 and takeable(self.regions[r_])
                         and not np.isin(np.asarray(self.regions[r_].faces), faces).all()]
                if part_:
                    faces = faces[~np.isin(lab[faces], part_)]
                    if len(faces) < KINK_MIN_TRIS:
                        t_cand[cands[i]] = 22
                        continue
            sense = self.sense_of(surf, faces)
            t_cand[faces] = 20
            if tr:
                # (measurement, DESIGN_TRACE_SWEEP) the taken sweep's profile: its corners in the profile plane, in
                # order along the fitted curve, for the census of profiles made of lines and arcs (simple before profile)
                Qp, _ = surf.motion.to_profile(self.V[np.unique(F[faces])])
                _, sq = surf.curve.nearest(Qp)
                t_prof.append((i, MK.get(surf.motion.kind, 9), int(bool(surf.curve.closed)), kink_depth.get(i, 0), Qp[np.argsort(sq)]))
            if _SWEEP_SIMPLE:
                prim_s = self._sweep_simple(surf, faces)
                if prim_s is not None:
                    t_cand[faces] = 26
                    lab[faces] = len(self.regions)
                    self.regions.append(Region(prim_s, faces, self.sense_of(prim_s, faces)))
                    found += 1
                    continue
            faces = self._take_in_pieces(surf, faces)
            if full_turn:
                half = surf.turn_half_of(cen[faces])
                if half.all() or not half.any():
                    t_cand[faces] = 17
                    continue
                halves = surf.turn_halves(corners=[self.V[np.unique(F[faces[half]])], self.V[np.unique(F[faces[~half]])]])
                for hs, hf in zip(halves, (faces[half], faces[~half])):
                    parts = lineage(hf)
                    lab[hf] = len(self.regions)
                    self.regions.append(give(Region(hs, hf, self.sense_of(hs, hf)), parts))
            elif surf.curve.closed:
                # all the way round: two faces of half the profile each
                half = surf.half_of(cen[faces])
                if half.all() or not half.any():
                    t_cand[faces] = 17
                    continue
                for hs, hf in zip(surf.halves(), (faces[half], faces[~half])):
                    parts = lineage(hf)
                    lab[hf] = len(self.regions)
                    self.regions.append(give(Region(hs, hf, self.sense_of(hs, hf)), parts))
            else:
                parts = lineage(faces)
                lab[faces] = len(self.regions)
                self.regions.append(give(Region(surf, faces, sense), parts))
            found += 1
            kinds[mot.kind] = kinds.get(mot.kind, 0) + 1
            sure = min(sure, mot.sureness)
        for i, faces, prim in pending:
            others = np.setdiff1d(cut_parent[i], faces)
            # it stands if the cut took a sweep beside it, or if it follows its triangles no worse than the regions
            # it replaces (00000862: a cone of 92 triangles over two freeform pieces, both sides refused, one face
            # fewer; 00007878: a torus of 35 over a plane of 29, worse than the plane)
            refused, prim = self._stated_refuses(prim, faces)
            if refused:
                t_cand[faces] = 25
            elif (t_cand[others] == 20).any() or self._no_worse(prim, faces):
                lab[faces] = len(self.regions)
                self.regions.append(Region(prim, faces, self.sense_of(prim, faces)))
                found += 1
            else:
                t_cand[faces] = 24
        if kinds:
            words = {"helix": "helical", "extrusion": "extruded", "revolution": "turned", "taper": "tapered"}
            self.report.log("Found " + ", ".join(f"{n} {words[k]}" for k, n in kinds.items())
                            + f" surface(s) swept along one motion (sureness {sure:.0%})")
        t_ls = {}
        if tr and ff_pass:
            # (trace only: for each triangle, the locked sweep whose surface its corners lie nearest, and how far, in
            # tolerances: can a locked sketch extrusion grow over the triangles beside it unchanged?)
            ls_reg = np.full(nf, -1, np.int32)
            ls_dist = np.full(nf, np.inf, np.float32)
            for r_, reg in enumerate(self.regions):
                if not (_locked(reg.prim) and hasattr(reg.prim, "motion")):
                    continue
                try:
                    dv = np.abs(np.asarray(reg.prim.distance(self.V), float))
                except Exception as e:
                    faults.caught(e)
                    continue
                dt = dv[F].max(1) / self.tol
                better = dt < ls_dist
                ls_reg[better], ls_dist[better] = r_, dt[better]
            t_ls = dict(t_ls_reg=ls_reg, t_ls_dist=ls_dist)
        if tr:
            prof = dict(t_prof_meta=np.array([(a, b, c, d, len(q)) for a, b, c, d, q in t_prof], int).reshape(-1, 5),
                        t_prof_q=np.concatenate([q for *_, q in t_prof]) if t_prof else np.zeros((0, 2)))
            _sweep_trace(self, "sweep2" if ff_pass else "sweep", lab0=t_lab0, **t_ls, comp=comp, t_comp=t_comp, t_cand=t_cand, t_mot=t_mot, t_dev=t_dev,
                         t_piece=t_piece, t_gaps=np.array(t_gaps, float).reshape(-1, 10), **prof)
        if _SWEEP_CLAMP:
            from . import sweep as _sw
            print(f"SWEEPCLAMP {'sweep2' if ff_pass else 'sweep'}: second fits with held ends {_sw.CLAMP_COUNT[0] - clamp0[0]}, "
                  f"passed {_sw.CLAMP_COUNT[1] - clamp0[1]}, not asked {_sw.CLAMP_COUNT[2] - clamp0[2]}", flush=True)
        if found:
            self._rebuild_regions()
        return found

    def _find_fillets(self, min_regions=3):
        """Fillets along curved edges (see fillet.py): neighbouring tori and
        cylinders of one radius, which the segmenter cut a rounded edge
        into, become one pipe face when every triangle lies on it. Pieces
        that are all one torus or cylinder already are left alone. Returns
        the number of fillets found."""
        from scipy import sparse
        from scipy.sparse.csgraph import connected_components

        from .fillet import fit_pipe

        regs, lab, nb, F, fa = self.regions, self.label, self.nb, self.F, self.fa
        nr, nf = len(regs), len(F)
        rad = np.full(nr, np.nan)
        for i, reg in enumerate(regs):
            if reg.weak or not len(reg.faces) or _locked(reg.prim):
                continue
            if reg.kind in ("torus", "cylinder") and not hasattr(reg.prim, "motion"):
                rad[i] = reg.prim.r
        rows = np.repeat(np.arange(nf), 3)
        cols = nb.reshape(-1)
        m = cols >= 0
        a, b = lab[rows[m]], lab[cols[m]]
        k = (a != b) & (a >= 0) & (b >= 0)
        a, b = a[k], b[k]
        k = np.isfinite(rad[a]) & np.isfinite(rad[b])
        a, b = a[k], b[k]
        same = np.abs(rad[a] - rad[b]) <= np.maximum(0.03 * np.minimum(rad[a], rad[b]), 0.5 * self.tol)
        G = sparse.coo_matrix((np.ones(same.sum(), np.int8), (a[same], b[same])), shape=(nr, nr))
        ncomp, comp = connected_components(G, directed=False)
        cen = self.V[F].mean(1)
        found = held = 0
        for c in range(ncomp):
            members = np.nonzero(comp == c)[0]
            if len(members) < min_regions:
                continue
            p0 = regs[members[0]].prim
            if all(regs[i].prim.kind == p0.kind and regs[i].prim.same_as(p0, self.tol, self.ext) for i in members[1:]):
                continue
            faces = np.concatenate([np.asarray(regs[i].faces) for i in members])
            if _PIPE_HOLD and self._pipe_held(members, faces):
                held += 1
                continue
            # spine samples: each triangle's centre moved onto its piece's
            # spine (a torus's centre circle, a cylinder's axis)
            C = []
            for i in members:
                p, P = regs[i].prim, cen[regs[i].faces]
                C.append(p._spine(P) if p.kind == "torus" else p.a + np.outer((P - p.a) @ p.d, p.d))
            w = np.array([fa[regs[i].faces].sum() for i in members])
            r = float(rad[members][np.argsort(rad[members])][np.searchsorted(np.cumsum(w[np.argsort(rad[members])]), 0.5 * w.sum())])
            C = np.vstack(C)
            surf, dev = fit_pipe(C, self.V[np.unique(F[faces])], r, self.tol)
            # the fillet's other pieces (the segmenter fits some as cones or
            # freeform cells): small neighbours near the pipe join, and it is
            # fitted again on all of them
            for _ in range(2):
                if surf is None:
                    break
                inside = np.zeros(nf, dtype=bool)
                inside[faces] = True
                near = nb[faces]
                near = np.unique(lab[near[near >= 0]])
                more = []
                for l in near:
                    if l < 0 or hasattr(regs[l].prim, "motion"):
                        continue
                    g = np.asarray(regs[l].faces)
                    g = g[(lab[g] == l) & ~inside[g]]
                    if len(g) and len(g) <= 0.2 * len(faces) and self._gap(surf, g).max() <= 3 * self.tol:
                        more.append(g)
                if not more:
                    break
                g = np.concatenate(more)
                faces = np.concatenate([faces, g])
                C = np.vstack([C, surf.curve.at(surf.foot(cen[g])[0])])
                surf, dev = fit_pipe(C, self.V[np.unique(F[faces])], r, self.tol)
            if surf is None or dev > self.tol:
                continue
            T = self.V[F[faces]]
            M = np.concatenate([T, (T + np.roll(T, -1, axis=1)) / 2], axis=1).reshape(-1, 3)
            if surf.distance(M).max() > self.tol_mid or not self._no_worse(surf, faces):
                continue
            faces = self._take_in_pieces(surf, faces)
            if surf.curve.closed:
                halves = surf.halves()
                half = surf.half_of(cen[faces])
                if halves is None or half.all() or not half.any():
                    continue
                for hs, hf in zip(halves, (faces[half], faces[~half])):
                    lab[hf] = len(self.regions)
                    self.regions.append(Region(hs, hf, self.sense_of(hs, hf)))
            else:
                lab[faces] = len(self.regions)
                self.regions.append(Region(surf, faces, self.sense_of(surf, faces)))
            found += 1
        if found:
            self.report.log(f"Found {found} fillet(s) along curved edges (a ball rolled along the edge)")
        if held:
            self.report.log(f"{held} group(s) of same-radius pieces taken whole by one of their own tori or cylinders, "
                            "which holds them all (no fillet surface needed)")
        if found or held:
            self._rebuild_regions()
        return found

    def _pipe_held(self, members, faces):
        """DESIGN_PIPE_HOLD: whether one member of a fillet group already holds the whole group. A pipe along a circle is
        a torus and along a line a cylinder (fillet.py), so when the group's largest member that holds every corner within
        tol and every edge midpoint within tol_mid (and leaves no triangle worse, _no_worse) is found, the group is its
        surface, cut into pieces by the segmenter or by features opened round it, and that member takes it; no pipe is
        fitted. Seen on 00007575 (11-26): opened false r 5 cylinders joined the designed R 30.48 r 5.08 torus's group, and a
        pipe replaced the torus with two BSplines. Members are tried largest first."""
        regs, F, lab = self.regions, self.F, self.label
        X = self.V[np.unique(F[faces])]
        T = self.V[F[faces]]
        M = ((T + np.roll(T, -1, axis=1)) / 2).reshape(-1, 3)
        for i in sorted(members, key=lambda i: -float(self.fa[np.asarray(regs[i].faces)].sum())):
            p = regs[i].prim
            if p.kind not in ("torus", "cylinder") or hasattr(p, "motion"):
                continue
            if np.abs(p.distance(X)).max() > self.tol or np.abs(p.distance(M)).max() > self.tol_mid:
                continue
            if not self._no_worse(p, faces):
                continue
            lab[faces] = i
            return True
        return False

    def _sub_patches(self, faces, min_regions=3, max_deg=3.0, min_tris=30):
        """Parts of a smooth patch that one motion explains, as [(faces,
        motion)]: the side of an extrusion whose top edge is rounded (the
        fillet joins side and top smoothly, so the three are one patch). The
        patch's own analytic regions propose the motions: a cylinder its
        axis to slide along or turn about, a cone its axis to turn about. The triangles square to a motion (within max_deg), in
        connected pieces over at least min_regions regions, are confirmed by
        fitting the motion on them alone: it must come out the motion
        proposed."""
        from .sweep import Motion, fit_motion

        F, fn, fa, nb, lab = self.F, self.fn, self.fa, self.nb, self.label
        regs = np.unique(lab[faces])
        props = []
        for r in regs:
            p = self.regions[r].prim
            w = float(fa[self.regions[r].faces].sum())
            if p.kind == "cylinder":
                props += [(w, Motion("extrusion", p.a, p.d)), (w, Motion("revolution", p.a, p.d))]
            elif p.kind == "cone":
                props.append((w, Motion("revolution", p.apex, p.d)))
            # (not a torus: inside a patch no one motion explains, those are
            # nearly always pieces of a fillet, which _find_fillets joins; a
            # motion proposed by one turned a fillet into a helix)
        # (extrusions along one direction are one motion, whatever cylinder
        # proposed them)
        seen, hyps = [], []
        for w, m in sorted(props, key=lambda x: -x[0]):
            key = (m.kind, m.d, m.a)
            if any(k == m.kind and abs(d @ m.d) > np.cos(np.radians(1.0))
                   and (k == "extrusion" or np.linalg.norm(np.cross(a - m.a, m.d)) < self.tol)
                   for k, d, a in seen):
                continue
            seen.append(key)
            hyps.append(m)
        # (curved triangles only: a flat face has its surface already, and
        # every plane containing a motion's direction agrees with it, which
        # on a printed mount made patches of 20,000 triangles that only cost
        # time, and a stray small one that changed the faces around it)
        flat = np.array([r.kind == "plane" and not r.weak for r in self.regions], dtype=bool)
        faces = faces[~flat[lab[faces]]]
        cen = self.V[F[faces]].mean(1)
        used = np.zeros(len(F), dtype=bool)
        lim = np.sin(np.radians(max_deg))
        out = []
        for mot in hyps[:60]:
            v = mot.velocity(cen)
            sp = np.linalg.norm(v, axis=1)
            ok = (sp > 1e-12) & (np.abs((fn[faces] * v).sum(1)) <= lim * np.maximum(sp, 1e-300)) & ~used[faces]
            if ok.sum() < min_tris:
                continue
            for comp in _cluster_components(faces[ok], nb):
                comp = np.asarray(comp)
                if len(comp) < min_tris or len(np.unique(lab[comp])) < min_regions:
                    continue
                m = fit_motion(self.V[F[comp]].mean(1), fn[comp], fa[comp])
                # confirmed only as the motion proposed (fitted on the
                # agreeing triangles alone, a fillet's came out a helix)
                if m is None or m.kind != mot.kind or abs(m.d @ mot.d) < np.cos(np.radians(2.0)):
                    continue
                used[comp] = True
                out.append((comp, m))
        return out

    def _stated_refuses(self, prim, faces):
        """(DESIGN_SWEEP_STATED) Whether the final pass's stated rule (stated.py, DESIGN_STATED_ONLY) would refuse a
        sweep piece's simple surface, and the surface to keep (its corrected one when stated). The sweep pass
        decides with the same test the final pass will apply, so a piece isn't taken as a simple surface here only
        to be sent to freeform later, after its chance as a sweep has passed. A no-op without stated.py, with its
        rule off, or for a piece with too few corners to judge (the final pass's R2 takes those)."""
        if not _SWEEP_STATED:
            return False, prim
        try:
            from . import stated
        except ImportError:   # not in this engine copy: the rule doesn't exist here
            return False, prim
        if not stated.ON or not stated.applies(self):
            return False, prim
        reg = Region(prim, faces, self.sense_of(prim, faces))
        if not stated._simple(reg) or not stated._over_determined(self, reg):
            return False, prim
        ok, keep, _m0, _m1 = stated.judge(self, reg)
        return (not ok), (keep if ok else prim)

    def _no_worse(self, surf, faces, slack=1.1, many=5, over_ff=False):
        """Whether a swept surface or fillet is worth the regions it would
        replace: it follows their triangles clearly more closely (largest
        gap of corners, edge midpoints and centres), or about as closely
        and stands for many of them. On a printed liner, extrusions 1.4
        tolerances off replaced cylinders 0.9 off and the largest gap grew
        threefold; others, as close as the three cylinders they replaced
        by that measure, still stood off the mesh between those points,
        where the cylinders hadn't."""
        new = float((self._swept_chord_gap(surf, faces) if _SWEEP_CHORD and _is_swept(surf) else self._gap(surf, faces)).max())
        lab = self.label
        regs = [r for r in np.unique(lab[faces]) if r >= 0]
        gaps = {}   # (each region's own gap measured once: the OVER_FF path asked twice; efficiency review N12)

        def verdict(regs):
            old = 0.0
            for r in regs:
                if r not in gaps:
                    gaps[r] = float(self._gap(self.regions[r].prim, faces[lab[faces] == r]).max())
                old = max(old, gaps[r])
            if new <= old / slack:
                return True
            return len(regs) >= many and new <= slack * old + 0.05 * self.tol
        if over_ff and verdict(regs):
            return True   # (only ever easier than without the switch: 00009594 lost an extrusion to the region count)
        if over_ff:
            # (profile surfaces, DESIGN_SWEEP_OVER_FF) a freeform patch fitted to these very triangles nearly always
            # follows them a little more closely than any profile surface, so a sweep never replaced one: 00008230's
            # two designer revolutions, fitted at 0.66 tolerances, stayed freeform ("no better than now";
            # freeform/profile/LOSS2_TABLE.md). Freeform is the last resort: within the tolerance (checked before
            # this, corners and edge midpoints), the profile surface replaces it, and only other regions are compared.
            regs = [r for r in regs if not (self.regions[r].kind == "freeform" and not hasattr(self.regions[r].prim, "motion"))]
            if not regs:
                return True
        return verdict(regs)

    def _take_in_pieces(self, surf, faces, share=0.1):
        """faces of a swept surface, plus the small neighbouring regions
        that lie on it (every corner, edge midpoint and centre within the
        tolerance). At the fan of long thin triangles where a tooth flank
        meets a top or bottom face, a region reaching across the flank's
        border leaves single triangles of the flank outside it (their
        normals are too noisy to count as smooth), which would become tiny
        planes of their own; left out, they make the flank touch itself at
        the fan's vertex, and the cut that separates it leaves necks
        narrower than the tolerance, so the faces come out invalid (a bevel
        gear). Each connected piece of a neighbour outside the surface is
        judged on its own."""
        lab, nb = self.label, self.nb
        inside = np.zeros(len(self.F), dtype=bool)
        inside[faces] = True
        near = nb[faces]
        near = near[near >= 0]
        near = near[~inside[near]]
        out = [faces]
        for l in np.unique(lab[near]):
            if l < 0 or hasattr(self.regions[l].prim, "motion"):
                continue
            if _SWEEP_UNLOCKED and _locked(self.regions[l].prim):
                continue  # (B2: a sweep beside a locked surface takes nothing of it)
            if l in getattr(self, "_sweep_keep", ()):
                continue  # (keep_exact: a simple surface holding its corners stays)
            g = np.asarray(self.regions[l].faces)
            g = g[(lab[g] == l) & ~inside[g]]
            if not len(g):
                continue
            for piece in _cluster_components(g, nb):
                piece = np.asarray(piece)
                if len(piece) > share * len(faces) or not inside[nb[piece][nb[piece] >= 0]].any():
                    continue
                if self._gap(surf, piece).max() <= self.tol:
                    out.append(piece)
                    inside[piece] = True
        return np.concatenate(out) if len(out) > 1 else faces

    def _sweep_simple(self, surf, faces):
        """(profile surfaces, DESIGN_SWEEP_SIMPLE) Simple before profile: on a mesh that states its surfaces (the tiers'
        measured precision, exact_lim), a taken sweep whose own corners one simple surface holds becomes that surface:
        the pipe test (Freeform Face's DESIGN_PIPE_SIMPLE, pipes.simple_pipes on duv/easy-src) applied to a sweep, its
        median corner within SIMPLE_LIM of the precision and no triangle's middle beyond features.MAX_SAG.
        The start is the sweep's own motion: a revolution's profile (radius, height) fitted with one circle (a torus)
        and one line (a cone or cylinder), an extrusion's with one circle (a cylinder), each refined freely by
        features._tube_fit. (Fitted in the profile plane alone, on the sweep's axis, 2 of the 53 gate sweeps passed,
        both on simple designer faces: 00001765's torus, 00006586's cone; a free fit from MMM's own torus fit ended
        worse than that start, freeform/profile/CENSUS_LINEARC.md.) Returns an MMM Torus, Cone or Cylinder, or None."""
        lim = getattr(self, "exact_lim", None)
        mot = getattr(surf, "motion", None)
        dbg = _os.environ.get("DESIGN_SIMPLE_DEBUG") == "1"   # (measurement: why a sweep stays a sweep)
        if lim is None or mot is None or mot.kind not in ("revolution", "extrusion"):
            if dbg:
                print(f"SIMPLEDBG {len(faces)} tris: no limit or motion ({lim}, {getattr(mot, 'kind', None)})", flush=True)
            return None
        from mms2c import features as FT
        X = self.V[np.unique(self.F[faces])]
        Q, _ = mot.to_profile(X)
        if not np.isfinite(Q).all() or len(Q) < 8:
            return None
        A = np.c_[2 * Q, np.ones(len(Q))]
        sol = np.linalg.lstsq(A, (Q ** 2).sum(1), rcond=None)[0]
        qc = sol[:2]
        rq = float(np.sqrt(max(sol[2] + qc @ qc, 0.0)))
        starts = []
        if mot.kind == "revolution":
            zd = float(mot.a @ mot.d)
            if rq > 0 and qc[0] > rq * 1e-6:
                starts.append(FT.Revolved(mot.a, mot.d, circle=(float(qc[0]), float(qc[1]) + zd, rq)))
            if np.ptp(Q[:, 1]) > 1e-9:
                k, c0 = np.polyfit(Q[:, 1], Q[:, 0], 1)
                starts.append(FT.Revolved(mot.a, mot.d, line=(float(c0 - k * zd), float(k))))
        elif rq > 0:
            centre = mot.a + qc[0] * mot.u + qc[1] * mot.v
            starts.append(FT.Revolved(centre, mot.d, line=(rq, 0.0)))
        best = None
        cen = self.V[self.F[faces]].mean(1)
        for g in starts:
            try:
                m = FT._tube_fit(X, g)
                med = float(np.median(np.abs(m.signed(X))))
            except Exception as fault:
                faults.caught(fault)
                if dbg:
                    print(f"SIMPLEDBG {len(faces)} tris: {g.kind} start failed: {fault!r}", flush=True)
                continue
            if dbg:
                print(f"SIMPLEDBG {len(faces)} tris: {g.kind} median {med:.2e} against {SIMPLE_LIM * lim:.2e}; largest middle "
                      f"{float(np.abs(m.signed(cen)).max()):.2e}", flush=True)
            if med <= SIMPLE_LIM * lim and not (np.abs(m.signed(cen)) > FT.MAX_SAG).any() and (best is None or med < best[0]):
                best = (med, m)
        if best is None:
            return None
        m = best[1]
        try:
            if m.circle:
                rc, zc, r = m.circle
                if rc <= r:
                    if dbg:
                        print(f"SIMPLEDBG {len(faces)} tris: a spindle torus (R {rc:.4f}, r {r:.4f}): left to the sweep", flush=True)
                    return None     # (a spindle torus or a sphere: left to the sweep; a spindle torus is never saved)
                prim = Torus(m.a + zc * m.d, m.d, rc, r)
            else:
                c0, k = m.line
                if abs(k) < 1e-9:
                    prim = Cylinder(m.a, m.d, c0)
                else:
                    d = m.d if k > 0 else -m.d
                    prim = Cone(m.a + (-c0 / k) * m.d, d, float(np.arctan(abs(k))))
        except Exception as fault:
            faults.caught(fault)
            return None
        if prim.degenerate(self.ext) or not self.accept(prim, self.sense_of(prim, faces), faces).all():
            if dbg:
                acc = self.accept(prim, self.sense_of(prim, faces), faces)
                print(f"SIMPLEDBG {len(faces)} tris: {type(prim).__name__} degenerate {prim.degenerate(self.ext)}, accepted "
                      f"{int(acc.sum())} of {len(acc)}; corner distance max {float(prim.distance(X).max()):.2e}, ext {self.ext}, "
                      f"{getattr(prim, 'alpha', None)}", flush=True)
            return None
        return prim

    def _revolved_analytic(self, faces):
        """A cone, cylinder, sphere or torus that every triangle of faces
        lies on, or None."""
        P, N, ok, W = self.region_points(faces, True)
        for cls in (Cone, Cylinder, Sphere, Torus):
            prim = self._robust_fit(cls, P[ok], N[ok], W[ok])
            if prim is None or prim.degenerate(self.ext):
                continue
            if self.accept(prim, self.sense_of(prim, faces), faces).all():
                return prim
        return None

    def _make_freeform(self, smooth_deg=35.0):
        """Clusters of facet-like leftovers become freeform B-spline cells.

        A weak region (one flat facet that no surface claimed) is facet-like
        when it meets another weak region across a smooth edge; isolated weak
        regions bounded by sharp edges are genuine small planar faces."""
        from scipy import sparse
        from scipy.sparse.csgraph import connected_components

        regs = self.regions
        lab = self.label
        weak = np.array([r.weak for r in regs], dtype=bool)
        if not weak.any():
            return
        nf = len(self.F)
        rows = np.repeat(np.arange(nf), 3)
        cols = self.nb.reshape(-1)
        m = cols >= 0
        rows, cols = rows[m], cols[m]
        cs = (self.fn[rows] * self.fn[cols]).sum(1)
        smooth = (cs >= np.cos(np.radians(smooth_deg))) | self.unsure[rows] | self.unsure[cols]
        lr, lc = lab[rows], lab[cols]
        m = smooth & (lr != lc) & weak[lr] & weak[lc]
        nr = len(regs)
        G = sparse.coo_matrix((np.ones(m.sum(), dtype=np.int8), (lr[m], lc[m])), shape=(nr, nr))
        ncomp, comp = connected_components(G, directed=False)
        sizes = np.bincount(comp, minlength=ncomp)
        from .fidelity import designed_flats

        ff = weak & (sizes[comp] >= 2)
        # (a piece the mesh itself shows to be a designed plane stays one: of the 112 big pieces made into cells on 33 parts
        # with the designer's STEP, all 112 were planes; obj_2_02's flats and chamfers, 20% of the part, went this way)
        ff &= ~designed_flats(self.V, self.F, self.fn, self.fa, lab, nr)
        # a coarse curve's facets turn through three or more directions; flat pieces in only
        # one or two (a wall and its chamfer, the chamfer cut into pieces) are a designed
        # crease, which no smooth surface follows (see FACET_TURNS)
        # (and a flat piece that dwarfs the rest, not a thin strip, is a face that was drawn: filament
        # guide's top and bottom, 797 and 992 mm2, went to B-spline cells beside their small chamfer
        # pieces, and with them nearly every edit of those faces)
        area = np.array([float(self.fa[np.asarray(r.faces, dtype=np.int64)].sum()) for r in regs])
        for c in np.unique(comp[ff]):
            while True:
                members = np.nonzero(ff & (comp == c))[0]
                if len(members) < 2:
                    break
                typical = float(np.median(area[members]))
                drawn = [i for i in members if area[i] >= FACET_DWARFS * typical
                         and not self._strip_like(np.asarray(regs[i].faces, dtype=np.int64))]
                if not drawn:
                    break
                ff[drawn] = False
        for c in np.unique(comp[ff]):
            members = np.nonzero(ff & (comp == c))[0]
            dirs = []
            for i in members:
                nrm = np.asarray(regs[i].prim.n, dtype=float)
                if not any(abs(float(nrm @ d)) >= np.cos(np.radians(FACET_SAME_DEG)) for d in dirs):
                    dirs.append(nrm)
            if len(dirs) < FACET_TURNS:
                ff[members] = False
        if not ff.any():
            return
        ffaces = np.nonzero(ff[lab])[0]
        keep = [i for i in range(nr) if not ff[i]]
        new_regs = [regs[i] for i in keep]
        new_lab = -np.ones(nf, dtype=np.int64)
        for k, i in enumerate(keep):
            new_lab[regs[i].faces] = k
        cells = []
        for cfaces in _cluster_components(ffaces, self.nb):
            cells.extend(fit_freeform_cells(self, cfaces))
        # A cell that can't follow its own triangles (fit_freeform_cells keeps
        # its best try once a cell is too small to split) gives them back to the
        # flat faces it was made from, which follow them exactly: a crease
        # between two big flat faces (a wall and its chamfer) fits no smooth
        # surface, and the B-spline bulged 0.4 mm off it; the facets of a coarse
        # curved surface it can't follow either are better flat than off the
        # mesh. Within the mesh's own coarseness a cell is right (a true curve
        # stands off coarse facets by that much). A flat face goes back whole, so
        # a cell sharing one with a cell that missed goes back too.
        miss = max(self.tol, self.deflection)
        back = np.zeros(nr, dtype=bool)
        bad = [c.prim.dev > miss for c in cells]
        while True:
            for c, b in zip(cells, bad):
                if b:
                    back[np.unique(lab[c.faces])] = True
            more = [not b and back[lab[c.faces]].any() for c, b in zip(cells, bad)]
            if not any(more):
                break
            bad = [b or m for b, m in zip(bad, more)]
        for i in np.nonzero(back)[0]:
            new_lab[regs[i].faces] = len(new_regs)
            new_regs.append(regs[i])
        kept = [c for c, b in zip(cells, bad) if not b]
        for cell in kept:
            cell.parts = [regs[i] for i in np.unique(lab[cell.faces])]
            new_lab[cell.faces] = len(new_regs)
            new_regs.append(cell)
        if back.any():
            self.report.log(f"{int(back.sum())} flat face(s) kept flat: no smooth surface follows them "
                            "(a crease, or a coarse curve too far off its facets)")
        self.freeform_faces = np.concatenate([c.faces for c in kept]) if kept else np.zeros(0, dtype=np.int64)
        self.regions = new_regs
        self.label = new_lab

    def _rebuild_regions(self, refit=True, merge=True):
        """Split disconnected labels, refit primitives and merge equal
        ones (each unless turned off)."""
        from scipy import sparse
        from scipy.sparse.csgraph import connected_components

        nf = len(self.F)
        lab = self.label
        rows = np.repeat(np.arange(nf), 3)
        cols = self.nb.reshape(-1)
        m = (cols >= 0) & (lab[rows] == lab[np.maximum(cols, 0)])
        G = sparse.coo_matrix((np.ones(m.sum(), dtype=np.int8), (rows[m], cols[m])), shape=(nf, nf))
        ncomp, comp = connected_components(G, directed=False)
        old = self.regions
        new_regions = []
        new_label = np.empty(nf, dtype=np.int64)
        order = np.argsort(comp, kind="stable")
        sc = comp[order]
        starts = np.r_[0, np.nonzero(np.diff(sc))[0] + 1, nf]
        for k in range(len(starts) - 1):
            faces = order[starts[k]:starts[k + 1]]
            r = old[lab[faces[0]]]
            prim, sense = r.prim, r.sense
            if not refit or _locked(prim) or getattr(prim, "exact", None) is not None:
                pass
            elif prim.kind not in ("plane", "freeform") and faces.size >= 3:
                P, N, ok, W = self.region_points(faces, True)
                p2 = prim.refit(P[ok], N[ok], W[ok])
                if p2 is not None and not p2.degenerate(self.ext) and self.accept(p2, sense, faces, 1.5 * self.tol).all():
                    prim = p2
                prim, sense = self.simplify(prim, sense, faces)
            elif prim.kind == "plane":
                P, N, ok, W = self.region_points(faces, True)
                p2 = prim.refit(P, None, W)
                if p2.distance(P).max() <= self.tol:
                    if getattr(prim, "on_design", None) is not None:
                        p2.on_design = prim.on_design
                    prim = p2
            weak = r.weak and prim.kind == "plane"
            new_label[faces] = len(new_regions)
            reg = Region(prim, faces, sense, weak)
            if faces.size == len(r.faces):
                # (whole, it keeps what it was made of: a pooled surface goes back to its pieces if its face fails)
                reg.parts, reg.pooled = r.parts, r.pooled
            new_regions.append(reg)
        self.regions = new_regions
        self.label = new_label
        if merge:
            self._merge_equal()

    def _merge_equal(self):
        regs = self.regions
        lab = self.label
        nb = self.nb
        nbl = np.where(nb >= 0, lab[np.maximum(nb, 0)], -1)
        pairs = set()
        for j in range(3):
            a = lab
            b = nbl[:, j]
            m = (b >= 0) & (a != b)
            for x, y in zip(a[m], b[m]):
                pairs.add((min(x, y), max(x, y)))
        parent = list(range(len(regs)))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for x, y in sorted(pairs):
            rx, ry = regs[x], regs[y]
            if rx.kind != ry.kind or rx.kind == "plane" and (rx.weak or ry.weak):
                continue
            if rx.sense != ry.sense:
                continue
            # (a designed plane doesn't merge with a piece that isn't on it)
            near = getattr(rx.prim, "on_design", None) or getattr(ry.prim, "on_design", None)
            if near is not None and rx.kind == "plane" and (
                    float(rx.prim.distance(self.V[np.unique(self.F[ry.faces])]).max()) > near
                    or float(ry.prim.distance(self.V[np.unique(self.F[rx.faces])]).max()) > near):
                continue
            if rx.prim.same_as(ry.prim, self.tol, self.ext):
                fx, fy = find(x), find(y)
                if fx != fy:
                    parent[fy] = fx
        roots = {}
        out = []
        members = collections.defaultdict(list)
        for i, r in enumerate(regs):
            f = find(i)
            if f not in roots:
                roots[f] = len(out)
                out.append(Region(regs[f].prim, [], regs[f].sense, regs[f].weak))
            elif ((_locked(r.prim) and not _locked(out[roots[f]].prim))
                  or (getattr(r.prim, "exact", None) is not None and not _locked(out[roots[f]].prim)
                      and getattr(out[roots[f]].prim, "exact", None) is None)):
                # (a surface stl2curves found, locked, outlives an equal fitted one)
                out[roots[f]].prim, out[roots[f]].sense = r.prim, r.sense
            out[roots[f]].faces.append(r.faces)
            members[roots[f]].append(r)
        newlab = np.empty_like(lab)
        for f, k in roots.items():
            r = out[k]
            if len(r.faces) == 1:
                # (unmerged, it keeps what it was made of: a pooled surface goes back to its pieces if its face fails)
                r.parts, r.pooled = regs[f].parts, regs[f].pooled
            elif any(m.pooled for m in members[k]):
                # (merged with a pooled surface, the whole keeps its lineage: every pooled member's pieces and every other
                # member as it was, so a face that doesn't build still goes back to them; without this test13's rim, two
                # pooled tori the rebuild merged, had nothing to go back to and became freeform cells, and the drawn
                # cylinder tiles between the torus pieces went with it, 2026-11-07)
                r.pooled = True
                r.parts = [p for m in members[k] for p in (m.parts if m.pooled and m.parts else [m])]
        for r in out:
            r.faces = np.concatenate(r.faces)
        for i, r in enumerate(out):
            newlab[r.faces] = i
        self.regions = out
        self.label = newlab

    def _pool_pieces(self):
        """Neighbouring pieces that are one surface join it (loose edges and tiny faces, 2026-11-05).
        A smooth area the fits broke into tiles (allen's grip: two drawn B-spline faces became about
        80 planes, cylinders and tori; knob's 8 drawn blends 28 tori and 11 planes) meets itself along
        borders at 0.1-15 degrees where no exact curve exists, and every corner on them reads back
        loose. _merge_equal joins pieces of one fit; this joins pieces that are one surface once
        fitted together, in two stages. First by a simple surface of the members' own kinds or what
        those generalise to (a draft cone broken into cylinder tiles, a bend into them; five kinds
        per try cost knob 12 s on one core, and a simpler kind that fits is simplify()'s to find in
        the rebuild after): a whole cluster of such neighbours, then pairs, smallest first, to a
        fixpoint. Then, what no simple surface holds, as one freeform cell per cluster, when
        that leaves fewer faces and follows the mesh (POOL_FREEFORM; the drawn blends and grips are
        B-splines, and the first stage can only tidy their tiles). A piece whose vertices lie on its
        own surface (POOL_EXACT_SHARE of them: a drawn face, or a piece of one) is joined only by a
        surface that holds its vertices as closely (a cylinder holds a drawn flat within the tolerance, never that closely;
        two pieces of one drawn cylinder it holds exactly), its own surface tried first; a cell takes
        it, like any member, only when it holds it as closely as its own surface did (measured
        2026-11-06: no drawn face the judge listed as lost had gone into a cell, while the exactness
        rule kept 183 tiles of tc_greaser's blend out of cells that would have held 49 of 66 of
        them), except a piece holding a drawn flat, which never goes into a cell: a plane the
        designer drew must come out a plane face, whatever a cell would hold; a surface stl2curves
        found is never refitted, though a neighbour that lies on it joins it; a border whose facets bend as a crease does (POOL_DEG,
        and POOL_CREASE for the freeform stage); pieces in exact contact (a fillet on its cylinder)
        are never made one cell, nor is a piece that dwarfs the tiles beside it (FACET_DWARFS: a drawn
        face a blend runs into, like allen's shaft, which 30 cells took in with the grip's tiles), and
        a cluster becomes cells only as POOL_FEWER times fewer faces. A join never holds a
        piece much worse than its own surface did (POOL_WORSE): within the tolerance isn't enough. A pair or cluster that failed is
        remembered by its faces. Runs once, when the surfaces have grown as far as they will (run):
        during growth it swallowed a fillet's first pieces into the cylinder beside them, and cost
        17 passes. Returns how many pieces fewer there are."""
        classes = [Plane, Cylinder, Cone, Sphere, Torus]
        kinds = {c.kind: c for c in classes}
        # (a kind and what it generalises to: a draft cone broken into cylinder tiles is a cone only as a whole, a bend a
        # torus; a plane generalises to nothing, since a cylinder member covers the plane-and-cylinder case)
        wider = {"cylinder": (Cone, Torus), "sphere": (Torus,)}
        tol = self.tol
        failed = self.__dict__.setdefault("_pool_failed", set())
        stats = self.__dict__.setdefault("pool_stats", collections.Counter())    # (what was tried and why not, for tracing)
        V, F, nb = self.V, self.F, self.nb
        before = getattr(self, "pooled", 0)
        self.pooled = before

        # (the drawn flats, by the mesh's own showing: the exact facet groups fidelity.designed_flats calls planes)
        sf = getattr(self, "sf_lab", None)
        drawn_flat = None
        if sf is not None:
            from .fidelity import designed_flats

            n_groups = int(sf.max()) + 1
            drawn_flat = (sf, designed_flats(V, F, self.fn, self.fa, sf, n_groups), np.bincount(sf, minlength=n_groups))

        def borders(freeform):
            """The candidate borders (x, y) between pieces that may be tiles of one surface, with
            each piece's name, whether its surface is fixed, how far its own surface stands off it
            and the vertices a join must hold; None when there are none."""
            regs, lab = self.regions, self.label
            nr = len(regs)
            if nr < 2:
                return None
            nf = len(F)
            rows = np.repeat(np.arange(nf), 3)
            cols = nb.reshape(-1)
            m = (cols >= 0) & (rows < cols)
            rows, cols = rows[m], cols[m]
            lr, lc = lab[rows], lab[cols]
            bend = np.degrees(np.arccos(np.clip((self.fn[rows] * self.fn[cols]).sum(1), -1.0, 1.0)))
            # (how much each piece's own facets bend, for the crease test)
            inner = np.zeros(nr)
            same = lr == lc
            np.maximum.at(inner, lr[same], bend[same])
            across = ~same
            rows, cols, lr, lc, bend = rows[across], cols[across], lr[across], lc[across], bend[across]
            if not len(rows):
                return None
            key = np.minimum(lr, lc) * nr + np.maximum(lr, lc)
            order = np.argsort(key, kind="stable")
            key, rows, cols, bend = key[order], rows[order], cols[order], bend[order]
            starts = np.r_[0, np.nonzero(np.diff(key))[0] + 1, len(key)]
            plain = np.array([r.kind in kinds and not r.weak and not getattr(r, "facet", False) for r in regs])
            exact_at = max(POOL_EXACT, POOL_NOISE * float(getattr(self, "noise", 0.0)))
            names, fixed, own, held, flat = [], [], [], [], []
            for i, r in enumerate(regs):
                names.append(hash(np.sort(np.asarray(r.faces, dtype=np.int64)).tobytes()))
                if not plain[i]:
                    fixed.append(2)
                    own.append(np.inf)
                    held.append(None)
                    flat.append(False)
                    continue
                fc = np.asarray(r.faces, dtype=np.int64)
                # (the vertices a join must hold exactly: those of a drawn flat inside the piece, else the piece's interior
                # vertices, whose every triangle is the piece's: a ring of a neighbour's triangles at the border doesn't count)
                vid = _held_vertices(self, fc, drawn_flat)
                # (a piece holding a drawn flat never goes into a cell, however closely the cell would hold it: a plane the
                # designer drew must come out a plane face, which can be picked, offset and sketched on; a B-spline can't)
                flat.append(len(_drawn_flats_in(fc, drawn_flat)) > 0)
                # (2: locked, its surface is the only one; 1: exact, a surface must hold it as closely; 0: a tile)
                fixed.append(2 if _locked(r.prim) else int(_lies_on(r.prim, V[vid], exact_at)))
                held.append(vid)
                # (how far its own surface stands off it: a join may be little worse)
                own.append(max(float(self.face_error(r.prim, r.sense, fc)[0].max()), exact_at))
            cen = None
            pairs = []
            for k in range(len(starts) - 1):
                a, b = starts[k], starts[k + 1]
                x, y = int(key[a] // nr), int(key[a] % nr)
                rx, ry = regs[x], regs[y]
                stats["borders"] += 1
                if not (plain[x] and plain[y]):
                    stats["not plain"] += 1
                    continue
                if fixed[x] == 2 and fixed[y] == 2 or freeform and (fixed[x] == 2 or fixed[y] == 2):
                    stats["fixed"] += 1
                    continue
                if freeform and (flat[x] or flat[y]):
                    stats["drawn flat"] += 1
                    continue
                worst = float(bend[a:b].max())
                if worst > POOL_DEG or freeform and worst > POOL_CREASE[0] * max(inner[x], inner[y]) + POOL_CREASE[1]:
                    stats["facets bend more"] += 1
                    continue
                if freeform and contact(rx.prim, ry.prim) is not None:
                    stats["in contact"] += 1
                    continue
                if cen is None:
                    cen = V[F].mean(1)
                pick = np.linspace(a, b - 1, min(b - a, POOL_SAMPLE)).astype(int)
                P = 0.5 * (cen[rows[pick]] + cen[cols[pick]])
                cs = np.abs((rx.prim.normal(P) * ry.prim.normal(P)).sum(1))
                if float(np.degrees(np.arccos(np.clip(np.median(cs), -1.0, 1.0)))) > POOL_DEG:
                    stats["surfaces meet steeply"] += 1
                    continue
                pairs.append((x, y))
            return (pairs, names, fixed, own, held, exact_at) if pairs else None

        def fit_union(regs, members, fixed, own, held, exact_at, try_kinds):
            """The lowest-rank surface of try_kinds that holds every member within tolerance and
            little worse than its own surface did (POOL_WORSE), and an exact member's held
            vertices within exact_at, with its sense, or None. A locked member's own surface is
            the only candidate; an exact member's is tried first."""
            faces = np.concatenate([np.asarray(regs[i].faces, dtype=np.int64) for i in members])
            locked = [i for i in members if fixed[i] == 2]
            if len(locked) > 1:
                return None
            exact = [(i, held[i]) for i in members if fixed[i] == 1]

            def holds(p2, s2):
                if not self.accept(p2, s2, faces).all() or not all(_lies_on(p2, V[vid], exact_at) for _, vid in exact):
                    return False
                return all(float(self.face_error(p2, s2, np.asarray(regs[i].faces, dtype=np.int64))[0].max()) <= POOL_WORSE * own[i]
                           for i in members)

            for i in locked + [i for i, _ in exact]:
                r = regs[i]
                if holds(r.prim, r.sense):
                    return r.prim, r.sense
            if locked:
                return None
            P, N, ok, W = self.region_points(faces, True)
            axes = [regs[i].prim for i in members if isinstance(regs[i].prim, _OnAxis)]
            # (cylinders whose axes lie within POOL_BEND degrees of each other don't bend round a centre: no torus of
            # them. A cone of them stays possible whatever their radii: a draft's tiles side by side round it are
            # parallel cylinders of one radius, and the cone is what the designer drew)
            cyl = [regs[i].prim for i in members if regs[i].kind == "cylinder"]
            straight = len(cyl) == len(members) and len(cyl) > 1 and all(
                abs(float(np.dot(a.d, b.d))) >= np.cos(np.radians(POOL_BEND)) for k, a in enumerate(cyl) for b in cyl[k + 1:])
            for cls in sorted(try_kinds, key=lambda c: c.rank):
                if straight and cls is Torus:
                    stats["kind held back"] += 1
                    continue
                if cls is Plane:
                    p2 = Plane.fit(P, (self.fn[faces] * self.fa[faces, None]), W=W)
                    s2 = 1.0
                elif axes:
                    p2 = on_axis(cls.kind, axes[0].ka, axes[0].kd, P, W)
                    if p2 is None or p2.degenerate(self.ext):
                        continue
                    s2 = self.sense_of(p2, faces)
                else:
                    p2 = self._robust_fit(cls, P[ok], N[ok], W[ok])
                    if p2 is None:
                        continue
                    s2 = self.sense_of(p2, faces)
                if p2.kind == "torus" and p2.r >= POOL_SPINDLE * p2.R:
                    stats["spindle refused"] += 1
                    continue
                # (a generalisation holds its members' own surfaces as its limit: a torus of cylinder tiles has their
                # radius as its tube, a cone of them their radius where they are; a fit that lands elsewhere found
                # another surface through the cloud. Counted only, until measured (POOL_LIMIT_HOLDS))
                if cyl and p2.kind in ("torus", "cone") and _off_its_limit(p2, cyl, [regs[i] for i in members if regs[i].kind == "cylinder"], V, F, tol):
                    stats["generalisation off its limit"] += 1
                    if POOL_LIMIT_HOLDS:
                        continue
                if holds(p2, s2):
                    return p2, s2
            return None

        def try_for(members):
            """The kinds a union of these pieces is tried as: their own, and what every member's kind generalises
            to (two or three fits instead of five: a simpler kind that fits is simplify()'s to find in the rebuild
            after). A generalisation one member doesn't share is out: a plane member keeps a cluster off Cone and
            Torus (tc: a cylinder tile and a few plane triangles, exact by their size, fitted as spindle tori with
            r 2 to 11 times R, and the drawn planes ended under tori)."""
            own = {kinds[self.regions[i].kind] for i in members}
            shared = None
            for i in members:
                k = self.regions[i].kind
                reach = {kinds[k]} | set(wider.get(k, ()))
                shared = reach if shared is None else shared & reach
            return own | (shared or set())

        def clusters_of(pairs, nr):
            parent = list(range(nr))

            def find(i):
                while parent[i] != i:
                    parent[i] = parent[parent[i]]
                    i = parent[i]
                return i

            for x, y in pairs:
                parent[find(y)] = find(x)
            out = {}
            for x, y in pairs:
                out.setdefault(find(x), set()).update((x, y))
            return [sorted(c) for c in out.values()]

        def apply(groups):
            """groups: (members, replacement regions): the members go, the replacements come and remember them."""
            regs, lab = self.regions, self.label
            gone = {i for members, _ in groups for i in members}
            out = [r for i, r in enumerate(regs) if i not in gone]
            for members, new in groups:
                for r in new:
                    r.parts, r.pooled = [regs[i] for i in members], True
                out.extend(new)
            newlab = np.empty_like(lab)
            for i, r in enumerate(out):
                r.faces = np.asarray(r.faces, dtype=np.int64)
                newlab[r.faces] = i
            self.pooled += len(regs) - len(out)
            self.regions, self.label = out, newlab

        # --- one simple surface, to a fixpoint ---
        for _ in range(POOL_PASSES):
            got = borders(freeform=False)
            if got is None:
                break
            pairs, names, fixed, own, held, exact_at = got
            regs = self.regions
            taken = set()
            groups = []
            # (whole clusters first: tiles of one bend are a torus only together)
            for members in clusters_of(pairs, len(regs)):
                if len(members) < 3:
                    continue
                name = tuple(names[i] for i in members)
                if name in failed:
                    stats["clusters remembered"] += 1
                    continue
                stats["clusters tried"] += 1
                fit = fit_union(regs, members, fixed, own, held, exact_at, try_for(members))
                if fit is None:
                    failed.add(name)
                    continue
                stats["clusters joined"] += 1
                if fit[0].kind not in {regs[i].kind for i in members}:
                    stats["joined as another kind"] += 1      # (a sphere tile and a plane piece as a cone, say)
                faces = np.concatenate([np.asarray(regs[i].faces, dtype=np.int64) for i in members])
                groups.append((members, [Region(fit[0], faces, fit[1], False)]))
                taken.update(members)
            # (then pairs, the smallest first: a small piece is likeliest a tile)
            size = [len(r.faces) for r in regs]
            for x, y in sorted(pairs, key=lambda q: size[q[0]] + size[q[1]]):
                if x in taken or y in taken:
                    continue
                name = (min(names[x], names[y]), max(names[x], names[y]))
                if name in failed:
                    stats["pairs remembered"] += 1
                    continue
                stats["pairs tried"] += 1
                fit = fit_union(regs, [x, y], fixed, own, held, exact_at, try_for((x, y)))
                if fit is None:
                    failed.add(name)
                    continue
                stats["pairs joined"] += 1
                if fit[0].kind not in (regs[x].kind, regs[y].kind):
                    stats["joined as another kind"] += 1
                faces = np.concatenate([np.asarray(regs[i].faces, dtype=np.int64) for i in (x, y)])
                groups.append(([x, y], [Region(fit[0], faces, fit[1], False)]))
                taken.update((x, y))
            if not groups:
                break
            apply(groups)
        # --- what no simple surface holds: one freeform cell per cluster, when that is far fewer faces ---
        if POOL_FREEFORM:
            got = borders(freeform=True)
            if got is not None:
                pairs, names, fixed, own, held, exact_at = got
                regs = self.regions
                miss = max(tol, self.deflection)

                def held_by(cells, i):
                    """Whether the cells hold member i at its held vertices (its drawn flat's, its interior ones) within
                    POOL_WORSE times what its own surface held them to, or exact_at: a corner of each of its triangles
                    against the cell that triangle went to."""
                    fc = np.asarray(regs[i].faces, dtype=np.int64)
                    hv = held[i]
                    bound = max(POOL_WORSE * float(np.percentile(regs[i].prim.distance(V[hv]), POOL_EXACT_SHARE)), exact_at)
                    corners = F[fc]
                    sel = np.isin(corners, hv)
                    if not sel.any():
                        return True
                    cell_of = np.full(len(F), -1, dtype=np.int64)
                    for k, c in enumerate(cells):
                        cell_of[np.asarray(c.faces, dtype=np.int64)] = k
                    k_tri = np.repeat(cell_of[fc], 3).reshape(-1, 3)[sel]
                    P = V[corners[sel]]
                    d = np.empty(len(P))
                    for k in np.unique(k_tri):
                        at = k_tri == k
                        d[at] = cells[k].prim.distance(P[at]) if k >= 0 else np.inf
                    return float(np.percentile(d, POOL_EXACT_SHARE)) <= bound
                area = np.array([float(self.fa[np.asarray(r.faces, dtype=np.int64)].sum()) for r in regs])
                # (a piece that dwarfs the tiles beside it is a drawn face they run into, not one of them: it stays out,
                # and the tiles cluster without it)
                drawn = set()
                for members in clusters_of(pairs, len(regs)):
                    typical = float(np.median(area[members]))
                    drawn.update(i for i in members if area[i] >= FACET_DWARFS * typical
                                 and not self._strip_like(np.asarray(regs[i].faces, dtype=np.int64)))
                stats["dwarfs"] += len(drawn)
                pairs = [(x, y) for x, y in pairs if x not in drawn and y not in drawn]
                groups = []
                for members in clusters_of(pairs, len(regs)):
                    name = ("freeform",) + tuple(names[i] for i in members)
                    if name in failed:
                        stats["cells remembered"] += 1
                        continue
                    stats["cells tried"] += 1
                    members = list(members)
                    cells = None
                    for _ in range(POOL_LEAVE):
                        faces = np.concatenate([np.asarray(regs[i].faces, dtype=np.int64) for i in members])
                        cells = fit_freeform_cells(self, faces)
                        # (the cells follow the mesh at least as well as the tiles did, give or take)
                        close = min(miss, POOL_WORSE * max(own[i] for i in members))
                        if not cells or len(cells) > len(members) // POOL_FEWER or any(c.prim.dev > close for c in cells) \
                                or sum(len(c.faces) for c in cells) != len(faces):
                            cells = None
                            break
                        # (and every member as closely as its own surface held it, give or take, at the vertices its
                        # exactness is judged on: a cell that follows a cluster on the whole can still stand 1.5 mm off
                        # one tile (test13, tc_greaser: 17 of 66 tiles measured), and a drawn face among the tiles is
                        # held exactly or stays out; the members a cell doesn't hold leave, and the rest are tried again)
                        loose = {i for i in members if not held_by(cells, i)}
                        if not loose:
                            break
                        stats["members left out"] += len(loose)
                        members = [i for i in members if i not in loose]
                        cells = None
                        if len(members) < POOL_FEWER:
                            break
                    if cells is None:
                        failed.add(name)
                        continue
                    stats["cells joined"] += 1
                    groups.append((members, cells))
                if groups:
                    apply(groups)
        return self.pooled - before


def _radius_sigma(cyl, P):
    """The uncertainty of a cylinder's radius from the points it was fitted to: sigma^2 (J^T J)^-1 for the five parameters
    (two of the axis point across the axis, two of its direction, the radius), the Jacobian taken numerically on the
    signed radial residual, sigma from the residual itself. A tile spanning a small arc of a big cylinder has a radius
    that the points barely pin; a wide tile a well-known one. inf when the system is singular."""
    P = np.asarray(P, float)
    if len(P) < 7:
        return np.inf
    d = cyl.d / np.linalg.norm(cyl.d)
    e1 = np.cross(d, [1.0, 0.0, 0.0])
    if np.linalg.norm(e1) < 0.1:
        e1 = np.cross(d, [0.0, 1.0, 0.0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(d, e1)

    def residual(x):
        a = cyl.a + x[0] * e1 + x[1] * e2
        dd = d + x[2] * e1 + x[3] * e2
        dd = dd / np.linalg.norm(dd)
        v = P - a
        radial = np.linalg.norm(v - np.outer(v @ dd, dd), axis=1)
        return radial - (cyl.r + x[4])

    scale = max(float(cyl.r), 1e-3)
    h = np.array([1e-4 * scale, 1e-4 * scale, 1e-4, 1e-4, 1e-4 * scale])
    r0 = residual(np.zeros(5))
    J = np.empty((len(P), 5))
    for k in range(5):
        x = np.zeros(5)
        x[k] = h[k]
        J[:, k] = (residual(x) - r0) / h[k]
    dof = max(len(P) - 5, 1)
    sigma2 = float(r0 @ r0) / dof
    try:
        cov = np.linalg.inv(J.T @ J)
    except np.linalg.LinAlgError:
        return np.inf
    var = sigma2 * cov[4, 4]
    return float(np.sqrt(var)) if var > 0 else 0.0


def _off_its_limit(prim, cyls, regs, V, F, tol, detail=None):
    """Whether a torus or cone fitted over cylinder tiles stands off their geometry: the torus's tube radius, or the cone's
    radius at each tile, differs from the tile's own radius by more than POOL_SIGMA times that radius's own uncertainty
    (_radius_sigma), or the tolerance. detail, a list if given, gets (member r, radius there, sigma_r) per member."""
    off = False
    for c, r in zip(cyls, regs):
        fc = np.asarray(r.faces, dtype=np.int64)
        if prim.kind == "torus":
            rho = float(prim.r)
        else:
            p = V[F[fc]].mean((0, 1))
            rho = abs(float((p - prim.apex) @ prim.d)) * np.tan(prim.alpha)
        sig = _radius_sigma(c, V[np.unique(F[fc])])
        if detail is not None:
            detail.append((round(float(c.r), 3), round(rho, 3), round(sig, 4)))
        if abs(rho - c.r) > max(POOL_SIGMA * sig, tol):
            off = True
    return off


def _drawn_flats_in(faces, drawn_flat):
    """The drawn flats inside a piece: the exact facet groups fidelity.designed_flats calls planes (by its own floors in
    triangles and area, none of ours on top) that lie mostly in the piece. drawn_flat: (group of each triangle, which
    groups are planes, each group's size), the size optional."""
    if drawn_flat is None:
        return np.zeros(0, dtype=np.int64)
    sf, flat = drawn_flat[0], drawn_flat[1]
    total = drawn_flat[2] if len(drawn_flat) > 2 else np.bincount(sf, minlength=len(flat))
    here = np.bincount(sf[faces], minlength=len(flat))
    return np.nonzero(flat & (here > 0) & (2 * here >= total))[0]


def _held_vertices(seg, faces, drawn_flat):
    """The vertices of a piece that a surface must hold for the piece to be exact: those of a drawn flat inside it (an
    exact facet group fidelity.designed_flats calls a plane, by its own floors in triangles and area and none of ours on
    top, most of it in the piece), else its interior vertices (every triangle at the vertex is the piece's), else, when
    there are fewer than POOL_INTERIOR of those, all of them. drawn_flat: (group of each triangle, which groups are
    planes, each group's size), the size optional."""
    F = seg.F
    if drawn_flat is not None:
        drawn = _drawn_flats_in(faces, drawn_flat)
        if len(drawn):
            return np.unique(F[faces[np.isin(drawn_flat[0][faces], drawn)]])
    vid, counts = np.unique(F[faces], return_counts=True)
    deg = seg.__dict__.get("_vertex_degree")
    if deg is None:
        deg = seg._vertex_degree = np.bincount(F.ravel(), minlength=len(seg.V))
    inside = vid[counts == deg[vid]]
    return inside if len(inside) >= POOL_INTERIOR else vid


def _lies_on(prim, P, within):
    """Whether the points P lie on the surface to within `within`, POOL_EXACT_SHARE of them: a drawn face's piece
    carries a few stray vertices of its neighbours along its border."""
    return float(np.percentile(prim.distance(P), POOL_EXACT_SHARE)) <= within


def _cluster_components(faces, nb):
    from .freeform import _components

    return _components(faces, nb)


def fit_freeform_cells(seg, faces, max_rounds=6):
    """Split a face set into height-field disk cells and fit each with a
    B-spline; cells whose fit misses the tolerance are split again."""
    from .freeform import fit_cell, split_cells, _geodesic_split

    V, F = seg.V, seg.F
    out = []
    todo = split_cells(V, F, faces, seg.fn, seg.fa, seg.nb)
    rounds = 0
    cen = None
    while todo:
        cfaces, n = todo.pop()
        q = float(getattr(seg, "detail", 0.7))
        surf = fit_cell(V, F, cfaces, n, seg.tol, detail=q, max_ctrl=int(16 + 30 * q))
        if surf is None:
            continue
        if surf.dev > seg.tol and len(cfaces) > 8 and rounds < 400:
            rounds += 1
            if cen is None:
                cen = V[F].mean(1)
            parts = _geodesic_split(cfaces, cen, seg.nb, 2)
            if len(parts) >= 2:
                for p in parts:
                    todo.extend(split_cells(V, F, p, seg.fn, seg.fa, seg.nb))
                continue
        reg = Region(surf, cfaces, 1.0, False)
        out.append(reg)
    return out


# ----------------------------------------------------------------------------
# B-rep construction with analytic surfaces
# ----------------------------------------------------------------------------


def _dir(v):
    return gp_Dir(float(v[0]), float(v[1]), float(v[2]))


class CADAssembler(BRepAssembler):
    def __init__(self, V, rg, regions, tol, report=NULL):
        surfaces = [_SurfAdapter(r) for r in regions]
        super().__init__(np.array(V, dtype=np.float64, copy=True), rg, surfaces, tol, report)
        self.regions = regions
        self.sfe = ShapeFix_Edge()
        self.frames = {}
        self.seams = {}
        self.surf_params = {}
        self.fixed_closed = set()
        self.unseamed = set()
        self.sphere_mode = {}
        self.band_said = set()          # (DESIGN_BAND_FRAME: sphere bands whose axis choice was logged)
        self.pole_caps = {}
        self.tube_seams = {}
        self.ext = float(np.linalg.norm(V.max(0) - V.min(0)))
        self.worked_out = {}
        self.fit_instead = set()
        self.curve_instead = set()      # borders drawn through their own points: fitted circles still crossed at a cusp

    # --- edges ----------------------------------------------------------
    def build_chain_edges(self, chain):
        if len(chain.verts) < 2:
            chain.edges = []        # (a border joined away: patch 111)
            return
        L = self.regions[chain.left]
        R = self.regions[chain.right] if chain.right >= 0 else None
        both_planar = L.kind == "plane" and (R is None or R.kind == "plane")
        if EXACT_EDGES and not both_planar and self._exact_chain_edge(chain):
            return
        if len(chain.verts) == 2:
            return super().build_chain_edges(chain)
        if R is not None and (L.prim is R.prim or getattr(L.prim, "twin", None) is R.prim) and not chain.closed:
            # one surface cut in two (see split_pinched_regions, and the
            # two halves of a swept surface that goes all the way round,
            # SweptSurface.halves): the cut
            # can be any curve on it, so it runs smoothly from corner to
            # corner instead of zigzagging along the mesh's triangles (a
            # zigzag edge folds over itself and makes both faces invalid)
            if L.kind == "plane":
                if self._plane_cut_edges(chain, L.prim):
                    return
            e = self._on_surface_edge(chain, L.prim)
            if e is not None:
                chain.edges = [e]
                return
        if both_planar:
            if not chain.closed:
                P = self.V[chain.verts]
                a, b = P[0], P[-1]
                d = b - a
                L = np.linalg.norm(d)
                if L > MIN_TOL:
                    d = d / L
                    Q = P - a
                    off = np.linalg.norm(Q - np.outer(Q @ d, d), axis=1).max()
                    # (mesh noise along a long straight border, not a corner in a short one:
                    # a straight edge's corner tolerances grow with off, see LINE_BEND)
                    if off <= 5 * self.tol and off <= LINE_BEND * L:
                        e = self._line_edge(chain.verts[0], chain.verts[-1])
                        self._set_edge_tol(e, chain, off)
                        chain.edges = [e]
                        return
            return super().build_chain_edges(chain)
        if self.chain_is_straight(chain):
            return super().build_chain_edges(chain)
        P = self.V[chain.verts]
        # circle?
        circ = _fit_circle_3d(P[:-1] if chain.closed else P)
        if (chain.verts[0], chain.verts[-1]) in self.curve_instead:
            circ = None         # (as a fitted circle it still crossed its neighbour at a cusp)
        if circ is not None and circ[3] <= self.tol:
            c, n, r, _ = circ
            c, n, r = self._snap_circle(chain, c, n, r)
            e = self._circle_edge(chain, c, n, r)
            if e is not None:
                chain.edges = [e]
                return
        e = self._bspline_edge(chain, P)
        if e is not None:
            chain.edges = [e]
            return
        chain.edges = self._polyline_edges(chain.verts)

    def _chain_prims(self, chain):
        """The distinct surfaces either side of a border (one, when one surface was cut in two)."""
        out = []
        for rid in (chain.left, chain.right):
            if rid >= 0:
                prim = self.regions[rid].prim
                if not any(prim is q or getattr(q, "twin", None) is prim for q in out):
                    out.append(prim)
        return out

    def solve_corners(self):
        """Puts each corner where its surfaces meet, before any edge is made from it (the points
        between corners are looked for only when an edge is laid: _exact_chain_edge). The mesh's
        points only come near the surfaces, and a file whose corners stand off their faces by hundredths of a millimetre
        reads as valid but can't be edited: Fusion finds its faces' meeting points anew for any
        change. A designer's file has them within a millionth of a millimetre."""
        rg = self.rg
        at = {}
        for c in rg.chains:
            for vi in (c.verts[0], c.verts[-1]):
                at.setdefault(vi, []).extend(self._chain_prims(c))
        reach = CORNER_REACH * self.tol
        moved = {}
        for vi, prims in at.items():
            seen = []
            for q in prims:
                if not any(q is s or getattr(s, "twin", None) is q for s in seen):
                    seen.append(q)
            x = _meet_kept(self.V[vi], seen, reach)
            if x is not None:
                moved[vi] = x
        for c in rg.chains:
            # (a corner pair that would come together makes no edge: both stay as they were)
            if c.closed:
                continue
            a, b = c.verts[0], c.verts[-1]
            pa, pb = moved.get(a, self.V[a]), moved.get(b, self.V[b])
            if np.linalg.norm(pa - pb) <= 10 * MIN_TOL:
                moved.pop(a, None)
                moved.pop(b, None)
        if _CORNER_NOFOLD and _CORNER_JOIN and moved:
            self._mend_folding_borders(moved, at, reach)
        if _CORNER_NOFOLD and moved:
            # (patch 110: a move that turns a border at the corner back folds the face's outline across itself: the
            # corner stays on its mesh corner instead)
            firsts = []
            for c in rg.chains:
                if len(c.verts) >= 2:
                    firsts.append((c.verts[0], c.verts[1]))
                    firsts.append((c.verts[-1], c.verts[-2]))
            for _ in range(4):
                back = set()
                for vi, nx in firsts:
                    if vi not in moved and nx not in moved:
                        continue
                    d0 = self.V[nx] - self.V[vi]
                    d1 = moved.get(nx, self.V[nx]) - moved.get(vi, self.V[vi])
                    if float(d0 @ d1) <= 0.0:
                        back.update(v for v in (vi, nx) if v in moved)
                if not back:
                    break
                for vi in back:
                    moved.pop(vi, None)
                self.corners_kept = getattr(self, "corners_kept", 0) + len(back)
        for vi, x in moved.items():
            self.V[vi] = x

    def _mend_folding_borders(self, moved, at, reach):
        """Patch 111: where a corner's move turns the first piece of a border at it back, mend the border (see the
        patch's notes): drop the points inside the border that the corner passed, or join two corners a short border
        holds apart. Changes the region graph's chains and loops and the moves in place; what it can't mend is left to
        patch 110's refusal."""
        rg = self.rg
        ends = collections.Counter()
        for c in rg.chains:
            if not c.closed and len(c.verts) >= 2:
                ends[c.verts[0]] += 1
                ends[c.verts[-1]] += 1

        def pos(v):
            return moved.get(v, self.V[v])

        def back(v0, v1):
            return float((self.V[v1] - self.V[v0]) @ (pos(v1) - pos(v0))) <= 0.0

        joined = dropped = 0
        for c in list(rg.chains):
            if c.closed or len(c.verts) < 2:
                continue
            for first in (True, False):
                vs = c.verts if first else c.verts[::-1]
                vi = vs[0]
                if vi not in moved:
                    continue
                # (points inside the border that the corner passed: dropped while the piece still turns back)
                k = 1
                while k < len(vs) - 1 and back(vi, vs[k]):
                    k += 1
                if k > 1:
                    keep = [vi] + vs[k:]
                    c.verts = keep if first else keep[::-1]
                    dropped += k - 1
            vs = c.verts
            if len(vs) != 2 or not back(vs[0], vs[1]):
                continue
            a, b = vs
            if a == b or ends[a] < 1 or ends[b] < 1:
                continue
            # (another border joining the same two corners: joining them would close it on itself)
            if any(o is not c and not o.closed and {o.verts[0], o.verts[-1]} == {a, b} for o in rg.chains):
                continue
            seen = []
            for q in list(at.get(a, [])) + list(at.get(b, [])):
                if not any(q is s_ or getattr(s_, "twin", None) is q for s_ in seen):
                    seen.append(q)
            x = _meet(0.5 * (pos(a) + pos(b)), seen, reach)
            if x is None or float(np.linalg.norm(x - self.V[a])) > reach or float(np.linalg.norm(x - self.V[b])) > reach:
                continue
            # join b into a: every border ending at b now ends at a; this border goes from both regions' loops
            for o in rg.chains:
                if o is c:
                    continue
                if o.verts[0] == b:
                    o.verts[0] = a
                if o.verts[-1] == b:
                    o.verts[-1] = a
                o.closed = o.verts[0] == o.verts[-1] and len(o.verts) > 2
            for r in (c.left, c.right):
                if r < 0:
                    continue
                for loop in rg.region_loops[r]:
                    loop[:] = [(cc, fw) for cc, fw in loop if cc != c.id]
            c.verts = [a]
            c.closed = False
            c.left = c.right = -1       # (no face holds it any more; build_chain_edges makes it no edge)
            moved[a] = x
            moved.pop(b, None)
            joined += 1
        if joined or dropped:
            self.corners_joined = getattr(self, "corners_joined", 0) + joined
            self.border_points_dropped = getattr(self, "border_points_dropped", 0) + dropped

    def _exact_chain_edge(self, chain):
        """The edge between two surfaces as the line, circle or smooth curve where they meet,
        worked out from the surfaces between the solved corners (points are added where the mesh
        has too few to show the curve). False when there is no such sharp meeting line: faces
        joining smoothly, one surface cut in two, or an open border; those are left to the rest
        of build_chain_edges."""
        prims = self._chain_prims(chain)
        if chain.left < 0 or chain.right < 0 or len(prims) != 2:
            return False
        # (exact, it crossed its neighbour at a cusp: see _cusp_crossing)
        if (chain.verts[0], chain.verts[-1]) in self.fit_instead:
            return False
        # (a freeform surface is only fitted to within the tolerance, and a designer's own edges stand
        # off theirs too: working these out gains nothing, cost 300 of test14's 520 s in this pass, and a
        # narrow band laid this way broke on read-back and went to 44 flat pieces on main plate)
        if any(hasattr(q, "geom") for q in prims) and not _thread_corners(prims):
            return False
        P = self.V[chain.verts]
        P = P[np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > MIN_TOL]]
        if chain.closed and len(P) < 4:
            return False
        if not chain.closed and len(P) < 2:
            return False
        # (the rounds build most borders again unchanged: each round took as long as the last)
        key = (tuple(chain.verts[:1]), tuple(chain.verts[-1:]), len(chain.verts), P[0].tobytes(), P[-1].tobytes(),
               _prim_key(prims[0]), _prim_key(prims[1]))
        was = self.worked_out.get(key)
        if was is not None:
            if was[0] == "none":
                return False
            if was[0] == "line":
                e = self._line_edge(chain.verts[0], chain.verts[-1])
                self._set_edge_tol(e, chain, EDGE_FIT)
                chain.edges = [e]
                return True
            if was[0] == "circle":
                e = self._circle_edge(chain, was[1], was[2], was[3], exact=True)
                if e is not None:
                    chain.edges = [e]
                    return True
            if was[0] == "curve":
                e = self._curve_edge(chain, was[1])
                if e is not None:
                    chain.edges = [e]
                    return True
            if was[0] == "ellipse":
                e = self._ellipse_edge(chain, was)
                if e is not None:
                    chain.edges = [e]
                    return True
        got = self._work_out_chain(chain, P, prims)
        self.worked_out[key] = got
        if got[0] == "none":
            return False
        if got[0] == "line":
            e = self._line_edge(chain.verts[0], chain.verts[-1])
            self._set_edge_tol(e, chain, EDGE_FIT)
        elif got[0] == "circle":
            e = self._circle_edge(chain, got[1], got[2], got[3], exact=True)
        elif got[0] == "ellipse":
            e = self._ellipse_edge(chain, got)
        else:
            e = self._curve_edge(chain, got[1])
        if e is None:
            self.worked_out[key] = ("none",)
            return False
        chain.edges = [e]
        return True

    def _ellipse_edge(self, chain, known):
        """The arc of a plane's ellipse across a cylinder, between the chain's corners."""
        from OCP.Geom import Geom_Ellipse
        from OCP.gp import gp_Elips

        _, c, n, x, major, minor = known
        P = self.V[chain.verts]
        y = np.cross(n, x)
        ang = np.unwrap(np.arctan2((P - c) @ y / minor, (P - c) @ x / major))
        if ang[-1] < ang[0]:
            n, y, ang = -n, -y, -ang
        gc = Geom_Ellipse(gp_Elips(gp_Ax2(_pnt(c), _dir(n), _dir(x)), float(major), float(minor)))
        v0, v1 = self.vertex(chain.verts[0]), self.vertex(chain.verts[-1])
        if chain.closed:
            mk = BRepBuilderAPI_MakeEdge(gc, v0, v0, 0.0, 2 * np.pi)
        else:
            if ang[-1] - ang[0] >= 2 * np.pi - 1e-6:
                return None
            mk = BRepBuilderAPI_MakeEdge(gc, v0, v1, float(ang[0]), float(ang[-1]))
        if not mk.IsDone():
            return None
        e = mk.Edge()
        self._set_edge_tol(e, chain, EDGE_FIT)
        return e

    def _curve_edge(self, chain, curve):
        v0, v1 = self.vertex(chain.verts[0]), self.vertex(chain.verts[-1])
        mk = BRepBuilderAPI_MakeEdge(curve, v0, v1, curve.FirstParameter(), curve.LastParameter())
        if not mk.IsDone():
            return None
        e = mk.Edge()
        self._set_edge_tol(e, chain, EDGE_FIT)
        return e

    def _work_out_chain(self, chain, P, prims):
        """What the border between two surfaces is: ("line",), ("circle", c, n, r), ("curve", curve)
        or ("none",) when it isn't a sharp meeting line (see _exact_chain_edge)."""
        reach = CORNER_REACH * self.tol
        if _thread_corners(prims):
            curve = _helix_between(prims, P, reach)
            return ("none",) if curve is None else ("curve", curve)
        touch = contact(prims[0], prims[1])
        if touch is not None:
            if touch[0] == "line" and not chain.closed:
                return ("line",)
            if touch[0] == "circle":
                return ("circle", touch[1], touch[2], touch[3])
            return ("none",)
        if _meeting_angle(P, prims) < EDGE_TANGENT_DEG:
            return ("none",)
        # (a plane through a cylinder, cone or sphere, or two surfaces on one axis, meet in a known
        # curve: a fitted one misses the corners by enough to read back as crossing its neighbour)
        known = _known_curve(prims, P)
        if known is not None and float(_curve_gap(known, P)) <= reach:
            return known
        if not chain.closed:
            # (most are straight: the middle of the chord settles that, at no cost)
            a, b = P[0], P[-1]
            if np.linalg.norm(b - a) <= MIN_TOL:
                return ("none",)
            ok = True
            for s in EDGE_LINE_AT:
                m = a + s * (b - a)
                x = _meet(m, prims, reach)
                if x is None or float(np.linalg.norm(x - m)) > EDGE_FIT:
                    ok = False
                    break
            if ok:
                return ("line",)
        # (the corners stay as solved; the points between them are searched for afresh)
        if len(P) > EDGE_START:
            P = P[np.unique(np.r_[np.linspace(0, len(P) - 1, EDGE_START).astype(int), len(P) - 1])]
        Q = _densify(P, prims, reach)
        if Q is None:
            return ("none",)
        circ = _fit_circle_3d(Q[:-1] if chain.closed else Q)
        if circ is not None and circ[3] <= EDGE_FIT:
            return ("circle", circ[0], circ[1], circ[2])
        curve = self._meeting_curve(chain, Q, prims, reach)
        return ("none",) if curve is None else ("curve", curve)

    def _meeting_curve(self, chain, Q, prims, reach):
        """A smooth curve through points on both surfaces, with more points where it strays
        between them. None when it can't be laid (the points double back)."""
        from OCP.GeomAPI import GeomAPI_Interpolate
        from OCP.collections import HArray1_gp_Pnt

        curve = None
        for _ in range(5):
            if len(Q) > EDGE_POINTS:
                break
            turn = np.diff(Q, axis=0)
            turn = turn / np.maximum(np.linalg.norm(turn, axis=1), 1e-30)[:, None]
            if len(turn) > 1 and float((turn[:-1] * turn[1:]).sum(axis=1).min()) < 0.3:
                return None     # (doubles back: no smooth curve goes through these)
            pts = Q[:-1] if chain.closed else Q
            h = HArray1_gp_Pnt(1, len(pts))
            for i, p in enumerate(pts):
                h.SetValue(i + 1, _pnt(p))
            try:
                it = GeomAPI_Interpolate(h, bool(chain.closed), 1e-9)
                it.Perform()
            except Exception as fault:
                faults.caught(fault)
                return None
            if not it.IsDone():
                return None
            curve = it.Curve()
            n = len(Q) - 1
            t0, t1 = curve.FirstParameter(), curve.LastParameter()
            # (between points the curve's parameter runs by chord length, near enough)
            chord = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
            ts = t0 + (t1 - t0) * (chord[:-1] + chord[1:]) / (2 * chord[-1])
            M = np.array([[curve.Value(float(t)).X(), curve.Value(float(t)).Y(), curve.Value(float(t)).Z()] for t in ts])
            Mx = [_meet(m, prims, reach) for m in M]
            off = np.array([np.linalg.norm(m - x) if x is not None else 0.0 for m, x in zip(M, Mx)])
            if off.max() <= EDGE_FIT:
                break
            out = [Q[0]]
            for i in range(n):
                if off[i] > EDGE_FIT:
                    out.append(Mx[i])
                out.append(Q[i + 1])
            Q = np.array(out)
        return curve

    def _plane_cut_edges(self, chain, plane):
        """The cut between two pieces of one plane: a straight line from corner to corner when
        that passes clear of everything else on the two pieces, or else the mesh's own path,
        which can't cross anything. The line, taken blindly, ran through a standoff on Rak Uni's
        floor and past others, leaving them on the wrong piece: the pieces were invalid and
        became freeform patches. Returns False when neither will do (the path folds over itself)."""
        n = plane.n
        u = np.cross(n, [1.0, 0.0, 0.0] if abs(n[0]) < 0.9 else [0.0, 1.0, 0.0])
        u /= np.linalg.norm(u)
        v = np.cross(n, u)

        def flat(P):
            return np.c_[P @ u, P @ v]

        path = flat(self.V[chain.verts])
        a, b = path[0], path[-1]
        d = b - a
        length = float(np.linalg.norm(d))
        if length <= MIN_TOL:
            return False
        ends = {chain.verts[0], chain.verts[-1]}
        others = []
        for r in {chain.left, chain.right}:
            for loop in self.rg.region_loops[r]:
                for cid, _ in loop:
                    if cid != chain.id:
                        others.append(self.rg.chains[cid].verts)
        clear = True
        margin = CUT_CLEARANCE * self.tol
        for verts in others:
            Q = flat(self.V[verts])
            # (a corner of something else within reach of the line)
            t = np.clip((Q - a) @ d / (length * length), 0.0, 1.0)
            near = np.linalg.norm(Q - (a + t[:, None] * d), axis=1) <= margin
            if any(k and verts[i] not in ends for i, k in enumerate(near)):
                clear = False
                break
            # (an edge of it across the line)
            s1 = (Q[:-1] - a) @ np.array([-d[1], d[0]])
            s2 = (Q[1:] - a) @ np.array([-d[1], d[0]])
            cross = np.nonzero(s1 * s2 < 0)[0]
            if len(cross):
                at = Q[cross] + (Q[cross + 1] - Q[cross]) * (s1[cross] / (s1[cross] - s2[cross]))[:, None]
                t = (at - a) @ d / (length * length)
                if ((t > 1e-9) & (t < 1.0 - 1e-9)).any():
                    clear = False
                    break
            # (something else between the line and the path: it would change pieces)
            if len(path) > 2 and _inside_polygon(Q, path).any():
                clear = False
                break
        if clear:
            e = self._line_edge(chain.verts[0], chain.verts[-1])
            Q = path - a
            off = float(np.abs(Q @ np.array([-d[1], d[0]])).max()) / length
            # (the chord only has to lie on the plane; how far it strays from the mesh's path
            # doesn't matter, both pieces being one surface)
            self._set_edge_tol(e, chain, min(off, self.tol))
            chain.edges = [e]
            return True
        if _polyline_folds(path):
            return False
        chain.edges = self._polyline_edges(chain.verts)
        return True

    def _on_surface_edge(self, chain, prim, n=24):
        """The straight line between a chain's end corners, laid onto the
        surface, as one smooth edge (None when that doesn't work: the line
        would pass through the surface's axis, say)."""
        a, b = self.V[chain.verts[0]], self.V[chain.verts[-1]]
        if np.linalg.norm(b - a) <= MIN_TOL:
            return None
        t = np.linspace(0.0, 1.0, n)[:, None]
        P = _project(prim, a + t * (b - a))
        if P is None or not np.isfinite(P).all():
            return None
        # a smooth curve: neighbouring samples stay evenly spaced (no jump
        # across the surface where the line ran through its axis)
        seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
        if seg.max() > 3.0 * max(seg.mean(), MIN_TOL):
            return None
        P[0], P[-1] = a, b
        curve, dev = fit_chain_curve(P, self.tol)
        if curve is None:
            return None
        S = _sample_curve(curve, 4 * n)
        off = float(prim.distance(S).max())
        if off > self.tol:
            return None
        v0, v1 = self.vertex(chain.verts[0]), self.vertex(chain.verts[-1])
        mk = BRepBuilderAPI_MakeEdge(curve, v0, v1, curve.FirstParameter(), curve.LastParameter())
        if not mk.IsDone():
            return None
        e = mk.Edge()
        self._set_edge_tol(e, chain, max(dev, off))
        return e

    def _set_edge_tol(self, e, chain, curve_dev):
        t = max(MIN_TOL, curve_dev * 1.5 + 1e-9)
        for vi in (chain.verts[0], chain.verts[-1]):
            self.vtol[vi] = max(self.vtol[vi], t)
        self.B.UpdateEdge(e, t)
        for vi in (chain.verts[0], chain.verts[-1]):
            self.B.UpdateVertex(self.vertex(vi), max(MIN_TOL, 1.5 * self.vtol[vi] + 1e-9))

    def _snap_circle(self, chain, c, n, r):
        """A circle around the axis of an adjacent cylinder or cone is one of
        that surface's own circles: take its exact axis and radius, so the
        edge lies exactly on the surface and its start lines up exactly with
        the face's seam (tiny holes and pins otherwise come out slightly
        crossed when other programs read the file)."""
        if not chain.closed:
            return c, n, r  # a short arc's fitted axis is too uncertain
        for rid in (chain.left, chain.right):
            if rid < 0:
                continue
            prim = self.regions[rid].prim
            if prim.kind not in ("cylinder", "cone"):
                continue
            d = prim.d
            if abs(float(n @ d)) < np.cos(np.radians(2.0)):
                continue
            if prim.kind == "cylinder":
                h = float((c - prim.a) @ d)
                c2, r2 = prim.a + h * d, prim.r
            else:
                h = float((c - prim.apex) @ d)
                if h <= 0:
                    continue
                c2, r2 = prim.apex + h * d, h * np.tan(prim.alpha)
            if np.linalg.norm(c2 - c) > self.tol or abs(r2 - r) > self.tol:
                continue
            return c2, (d if float(n @ d) > 0 else -d), float(r2)
        return c, n, r

    def _circle_edge(self, chain, c, n, r, exact=False):
        P = self.V[chain.verts]
        # orient circle normal so that the chain runs counter-clockwise
        u = unit(P[0] - c - ((P[0] - c) @ n) * n)
        vv = np.cross(n, u)
        ang = np.unwrap(np.arctan2((P - c) @ vv, (P - c) @ u))
        if ang[-1] < ang[0]:
            n = -n
            vv = -vv
            ang = -ang
        ax = gp_Ax2(_pnt(c), _dir(n), _dir(u))
        circ = gp_Circ(ax, float(r))
        from OCP.Geom import Geom_Circle

        gc = Geom_Circle(circ)
        dev = float(np.abs(np.linalg.norm((P - c) - np.outer((P - c) @ n, n), axis=1) - r).max())
        dev = max(dev, float(np.abs((P - c) @ n).max()))
        v0 = self.vertex(chain.verts[0])
        if chain.closed:
            span = ang[-1] - ang[0]
            if abs(span - 2 * np.pi) > 0.3:
                return None
            # vertex position may not be exactly on the circle
            self.vtol[chain.verts[0]] = max(self.vtol[chain.verts[0]], dev)
            self.B.UpdateVertex(v0, max(MIN_TOL, 1.5 * self.vtol[chain.verts[0]] + 1e-9))
            mk = BRepBuilderAPI_MakeEdge(gc, v0, v0, 0.0, 2 * np.pi)
        else:
            v1 = self.vertex(chain.verts[-1])
            a0, a1 = float(ang[0]), float(ang[-1])
            if a1 - a0 > 2 * np.pi - 1e-6:
                return None
            # (an arc turning next to nothing is a line taken for a circle: three points of a plane's
            # meeting with a cylinder, 5 mm long, gave radius 43 m on Rak N. Its parameter range is too
            # small for OpenCascade to place on the cylinder, and settling then measured 5.6 m of
            # tolerance, which wrecked the floor it bounds. What can't be an arc falls to a line or a curve)
            if a1 - a0 < ARC_MIN_TURN:
                return None
            for vi in (chain.verts[0], chain.verts[-1]):
                self.vtol[vi] = max(self.vtol[vi], dev)
                self.B.UpdateVertex(self.vertex(vi), max(MIN_TOL, 1.5 * self.vtol[vi] + 1e-9))
            mk = BRepBuilderAPI_MakeEdge(gc, v0, v1, a0, a1)
        if not mk.IsDone():
            return None
        # an arc through the points can still bulge away between them
        span = (2 * np.pi) if chain.closed else (ang[-1] - ang[0])
        a0 = 0.0 if chain.closed else float(ang[0])
        ts = np.linspace(a0, a0 + span, max(24, 3 * len(P)))
        S = c + r * (np.outer(np.cos(ts), u) + np.outer(np.sin(ts), vv))
        # (an arc worked out from the surfaces may stand off the mesh's coarse chords, but not as far as
        # the fit check calls a face stray: xLCD cover's octagonal pocket passed for a cylinder, whose
        # arc stood 0.45 mm off a flat side; the flat base it bounds then went to B-spline cells)
        from .fidelity import Verdict

        room = (Verdict.P999_K if exact else 1.0) * self.tol
        if _polyline_distance(S, P) > room:
            return None
        e = mk.Edge()
        self._set_edge_tol(e, chain, dev)
        return e

    def _bspline_edge(self, chain, P):
        """Smooth curve through the chain points. Candidates are checked
        against the actual polyline (curve samples -> nearest segment) so an
        approximation that overshoots between points is never used."""
        curve, dev = fit_chain_curve(P, self.tol)
        if curve is None:
            return None
        v0 = self.vertex(chain.verts[0])
        v1 = self.vertex(chain.verts[-1])
        ends = [curve.Value(curve.FirstParameter()), curve.Value(curve.LastParameter())]
        for vi, pe in zip((chain.verts[0], chain.verts[-1]), ends):
            d = pe.Distance(_pnt(self.V[vi]))
            self.vtol[vi] = max(self.vtol[vi], d, dev)
            self.B.UpdateVertex(self.vertex(vi), max(MIN_TOL, 1.5 * self.vtol[vi] + 1e-9))
        mk = BRepBuilderAPI_MakeEdge(curve, v0, v1, curve.FirstParameter(), curve.LastParameter())
        if not mk.IsDone():
            return None
        e = mk.Edge()
        self._set_edge_tol(e, chain, dev)
        return e

    # --- seams on periodic surfaces --------------------------------------
    #
    # A face that wraps all the way around a cylinder, cone or torus needs a
    # seam edge: one wire made of [bottom loop, seam, top loop, seam
    # reversed]. Seams are planned before any edge is built so that the seam
    # end points can become real vertices on the (shared) boundary chains.

    def compute_vertex_tolerances(self):
        super().compute_vertex_tolerances()
        # (EFF_FACE_REUSE: now every border's inputs are known, and no edge is made yet)
        self._seeded = {}
        store = getattr(self, "reuse", None)
        if store is not None:
            store.seed(self)

    def chain_edges_or_fail(self, chain):
        # (a border seeded from the last build keeps those edges in the first pass; a corner moved later remakes it)
        if getattr(self, "_seeding", False) and id(chain) in self._seeded:
            return
        super().chain_edges_or_fail(chain)

    def build_face(self, r):
        store = getattr(self, "reuse", None)
        if store is not None:
            f = store.face_for(self, r)
            if f is not None:
                return f
        return self._build_face(r)

    def edges_made(self):
        self._seeding = False
        self._edges_made()

    def _edges_made(self):
        """Fitted curves leaving a corner at a shallow angle can cross their neighbour before any face is
        made: such a curve follows the mesh, whose own edges cross nothing, as far as the crossing.
        Done here, the faces are built once, from edges that don't cross. (Rak Uni's 3.8 mm2 flat
        face: a spline 0.02 mm off the mesh crossed the arc beside it 0.49 mm along, and
        OpenCascade's mesher dropped the face, though it reads valid.)
        The look is in the surface's tangent plane at the corner, which is true only near it: far
        round a curved surface two edges cross there that never meet. So a crossing counts when the
        two are within the tolerance of each other at it (on 341board 338 of 349 looked crossed
        from 0.33 mm or more away, none between, and 334 of its 1,012 borders became 24,361 lines:
        each build took 11 minutes in place of one). The rest of the edge stays a fitted curve."""
        self._looks = None
        for _ in range(CORNER_ROUNDS):
            if not self._corners_where_edges_cross():
                break
        done = {}
        if _CORNER_KEEP:
            self._edges_made_kept(done, self._looks)
        else:
            # (the lines as the last look made them, when no corner moved since: the same borders and edges)
            looks = self._looks if self._looks is not None else self._edges_at_corners()
            self._looks = None
            for vi, rid, lines in looks:
                for i, k, reach in self._fitted_reaches(lines):
                    line = lines[i]
                    done.setdefault(id(line[0]), [line[0], 0.0, 0.0])
                    done[id(line[0])][k] = max(done[id(line[0])][k], reach)
        self._looks = None
        for c, from_start, from_end in done.values():
            c.edges = self._follows_mesh_near_ends(c, from_start, from_end)

    def _edges_at_corners(self):
        """Each corner of each region, with the edges of that region leaving it, as lines of points packed towards the corner
        in the surface's tangent plane there: (corner, region, [(border, its end, points in the plane, fitted curve?,
        points from the corner, length along them)])."""
        for vi, rid, here in self._corners_here():
            lines = self._lines_at(vi, rid, here)
            if lines is not None:
                yield vi, rid, lines

    def _corners_here(self):
        """Each corner of each region with at least two of the region's edges leaving it: (corner, region, [(border,
        its end)]), in the look's order."""
        at = {}
        for c in self.rg.chains:
            if c.closed or not c.edges:
                continue
            for end in (0, -1):
                for rid in (c.left, c.right):
                    if rid >= 0:
                        at.setdefault((c.verts[end], rid), []).append((c, end))
        for (vi, rid), here in at.items():
            if len(here) >= 2:
                yield vi, rid, here

    def _lines_at(self, vi, rid, here):
        """The look's lines at one corner of one region (see _edges_at_corners), or None when the surface can't tell its
        normal there."""
        from OCP.BRepAdaptor import BRepAdaptor_Curve
        from OCP.GeomAbs import GeomAbs_BSplineCurve

        f = _foot(self.regions[rid].prim, self.V[vi])
        if f is None:
            return None
        s = np.geomspace(CROSS_NEAR, 1.0, CROSS_POINTS)
        u, v = perp_basis(f[1])
        lines = []
        for c, end in here:
            ca = BRepAdaptor_Curve(c.edges[end])
            a, b = ca.FirstParameter(), ca.LastParameter()
            ts = a + (b - a) * s if end == 0 else b - (b - a) * s
            Q = np.array([[p.X(), p.Y(), p.Z()] for p in (ca.Value(float(w)) for w in ts)]) - self.V[vi]
            along = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
            lines.append((c, end, np.c_[Q @ u, Q @ v], ca.GetType() == GeomAbs_BSplineCurve, Q, along))
        return lines

    def _look_key(self, vi, rid, here):
        """EFF_CORNER_KEEP: what one corner's look is a function of, exactly: the corner, the region's surface (simple
        surfaces only, whose foot is plain arithmetic on their numbers: _pure_prim_key), each edge's 3D curve near it
        (_curve_key), which end, and which lines are one border; and the tolerance. None when it can't be keyed."""
        pk = _pure_prim_key(self.regions[rid].prim)
        if pk is None:
            return None
        ck = getattr(self, "_ckeys", None)
        if ck is None:
            ck = self._ckeys = {}
        first = {}
        parts = []
        for c, end in here:
            e = c.edges[end]
            got = ck.get(id(e))
            if got is None or got[0] is not e:
                try:
                    k = _curve_key(e)
                except Exception as fault:
                    faults.caught(fault)
                    k = None
                got = ck[id(e)] = (e, k)
            if got[1] is None:
                return None
            parts.append((got[1], end, first.setdefault(id(c), len(first))))
        return (self.V[vi].tobytes(), pk, self.tol, tuple(parts))

    def _cross_offsets(self, lines):
        """The look for crossings beside one corner (_corners_where_edges_cross): each crossing's offset from the
        corner, in the order found."""
        offs = []
        hits = _pair_crossings(lines, lambda A, B: not (A[0] is B[0] or A[3] or B[3]))
        for i in range(len(lines)):
            for j in range(i + 1, len(lines)):
                A, B = lines[i], lines[j]
                if A[0] is B[0] or A[3] or B[3]:
                    continue
                offs.extend(_crossings_beside(A[2], A[4], B[2], B[4], self.tol, hits[i, j]))
        return offs

    def _fitted_reaches(self, lines):
        """edges_made's look at one corner: for each fitted curve that crosses another edge there, (its line, 1 from its
        start or 2 from its end, how far from the corner), in the order found."""
        out = []
        hits = _pair_crossings(lines, lambda A, B: not (A[0] is B[0] or not (A[3] or B[3])))
        for i in range(len(lines)):
            for j in range(i + 1, len(lines)):
                A, B = lines[i], lines[j]
                if A[0] is B[0] or not (A[3] or B[3]):
                    continue
                for i_a, i_b, t, w in hits[i, j]:
                    pa = A[4][i_a] + t * (A[4][i_a + 1] - A[4][i_a])
                    pb = B[4][i_b] + w * (B[4][i_b + 1] - B[4][i_b])
                    if np.linalg.norm(pa - pb) > self.tol:
                        continue
                    for x, line, i_x, f_x in ((i, A, i_a, t), (j, B, i_b, w)):
                        if line[3]:
                            reach = line[5][i_x] + f_x * (line[5][i_x + 1] - line[5][i_x])
                            out.append((x, 1 if line[1] == 0 else 2, float(reach)))
        return out

    def _edges_made_kept(self, done, last):
        """edges_made's look with EFF_CORNER_KEEP: a corner whose look was keyed before (_look_key) gives what it gave
        then, the others are looked at as always; in the same order, into ``done`` as edges_made does. ``last``: the
        lines the last crossing look made, by corner, when no corner moved since (edges_made then reads those, not new
        ones: a freeform surface's foot is found by a point finder kept between calls, so it is asked no more often
        than without the switch)."""
        kept = _cache["corner"]
        made = last[1] if isinstance(last, tuple) and last[0] == "kept" else None
        for vi, rid, here in self._corners_here():
            key = self._look_key(vi, rid, here)
            got = kept.get(("made", key)) if key is not None else None
            if got is None:
                lines = made.get((vi, rid)) if made is not None else None
                if lines is None:
                    lines = self._lines_at(vi, rid, here)
                got = self._fitted_reaches(lines) if lines is not None else []
                if key is not None:
                    kept[("made", key)] = got
                _cache["n"]["corner looks made (fitted curves)"] += 1
            else:
                _cache["n"]["corner looks kept (fitted curves)"] += 1
            for i, k, reach in got:
                c = here[i][0]
                done.setdefault(id(c), [c, 0.0, 0.0])
                done[id(c)][k] = max(done[id(c)][k], reach)

    def _corners_where_edges_cross(self):
        """Two exact edges leaving a corner nearly tangent can really cross just beside it: the corner is
        solved only along the directions its surfaces pin down (_meet), which leaves it short of where its
        edges meet, and a surface fitted a hair into its neighbour cuts it twice, either side of the tangent point.
        xlcd-cover's floor: a straight edge and an ellipse crossed 0.088 mm from their corner, 0.0004 mm apart. The
        crossing is where the corner is: it goes there when the two run within the tolerance of each other all
        the way to it, so nothing moves across them, and it is on all the corner's surfaces within the
        tolerance. Every edge at the corner is laid again from it. A large tolerance hides such a crossing
        in memory, but a STEP file keeps no tolerances, so it comes back when the file is read. (A corner
        between two such meetings, one on each side of a pinch, can't go to both: it stays, as it would
        only put one of them further off. Returns whether any corner moved.)"""
        moves = {}
        torn = set()
        looks = [] if not _CORNER_KEEP else None
        if _CORNER_KEEP:
            kept = _cache["corner"]
            found = []
            made = {}       # (the lines this look made, by corner: see _edges_made_kept)
            for vi, rid, here in self._corners_here():
                key = self._look_key(vi, rid, here)
                offs = kept.get(("cross", key)) if key is not None else None
                if offs is None:
                    lines = self._lines_at(vi, rid, here)
                    if lines is not None:
                        made[(vi, rid)] = lines
                    offs = self._cross_offsets(lines) if lines is not None else []
                    if key is not None:
                        kept[("cross", key)] = [o.copy() for o in offs]
                    _cache["n"]["corner looks made (crossings)"] += 1
                else:
                    _cache["n"]["corner looks kept (crossings)"] += 1
                found.append((vi, offs))
        else:
            looks = list(self._edges_at_corners())
            found = [(vi, self._cross_offsets(lines)) for vi, rid, lines in looks]
        for vi, offs in found:
            for off in offs:
                x = self.V[vi] + off
                reach = float(np.linalg.norm(off))
                if vi in moves and float(off @ (moves[vi][1] - self.V[vi])) < 0.0:
                    torn.add(vi)
                if vi not in moves or reach < moves[vi][0]:
                    moves[vi] = (reach, x)
        moved = {}
        for vi, (reach, x) in moves.items():
            if vi in torn:
                continue
            prims = []
            for c in self.rg.chains:
                if vi in (c.verts[0], c.verts[-1]):
                    prims += self._chain_prims(c)
            feet = [_foot(q, x) for q in prims]
            if all(f is None or np.linalg.norm(f[0] - x) <= self.tol for f in feet):
                moved[vi] = x
        if not moved:
            self._looks = looks if not _CORNER_KEEP else ("kept", made)     # (nothing moved: edges_made's look reads the same lines)
            return False
        for vi, x in moved.items():
            self.V[vi] = x
            self._verts.pop(vi, None)
        for c in self.rg.chains:
            if c.verts[0] in moved or c.verts[-1] in moved:
                self.chain_edges_or_fail(c)
        return True

    def _follows_mesh_near_ends(self, chain, from_start, from_end):
        """A border's edges following the mesh for these lengths from its two ends (up to the first of
        its points past them), and a fitted curve between."""
        P = self.V[chain.verts]
        run = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        i = int(np.searchsorted(run, from_start)) if from_start > 0.0 else 0
        j = int(np.searchsorted(run, run[-1] - from_end, side="right")) - 1 if from_end > 0.0 else len(P) - 1
        if j - i < 2:
            return self._polyline_edges(chain.verts)
        middle = SimpleNamespace(verts=chain.verts[i:j + 1])
        e = self._bspline_edge(middle, P[i:j + 1])
        if e is None:
            return self._polyline_edges(chain.verts)
        edges = self._polyline_edges(chain.verts[:i + 1]) if i > 0 else []
        edges.append(e)
        if j < len(P) - 1:
            edges += self._polyline_edges(chain.verts[j:])
        return edges

    def _unfold_chains(self):
        """A border that runs out and straight back along itself, round an arm of a region with no
        width, encloses nothing, and leaves it out. Left in, OpenCascade's mesher leaves out whatever
        lies behind the fold and says nothing: on Rak Uni a 3.6 mm fold in the floor's outline cost
        183 mm2 of its triangles, though the face reads valid and no crossing shows."""
        cos_fold = np.cos(np.radians(180.0 - FOLD_DEG))
        for c in self.rg.chains:
            v = list(c.verts)
            k = 1
            while 0 < k < len(v) - 1:
                a, b = self.V[v[k]] - self.V[v[k - 1]], self.V[v[k + 1]] - self.V[v[k]]
                la, lb = np.linalg.norm(a), np.linalg.norm(b)
                if la > MIN_TOL and lb > MIN_TOL and float(a @ b) <= cos_fold * la * lb:
                    del v[k]
                    k = max(1, k - 1)
                else:
                    k += 1
            c.verts = v

    def build(self, progress=None):
        self._seeding = True
        self._unfold_chains()
        self.split_thin_loops()
        if EXACT_EDGES:
            self.solve_corners()
        self.plan_seams()
        if TURN_SNAP:
            self.snap_turn_cuts()
        return super().build(progress)

    def snap_turn_cuts(self):
        """The corners of a cut between two turns of one surface (split_turns)
        are put exactly on the meridian it was cut at, so the edge between them
        is that meridian's line (_on_surface_edge) and lies on the seam of both
        faces: a face a whole turn wide has no room for its seam anywhere else."""
        for c in self.rg.chains:
            if c.closed or c.left < 0 or c.right < 0:
                continue
            L, R = self.regions[c.left], self.regions[c.right]
            if L.cut is None or L.cut is not R.cut or L.prim is not R.prim:
                continue
            fr = self.region_frame(c.left)
            for vi in (c.verts[0], c.verts[-1]):
                self.V[vi] = fr.at_angle(self.snap_to_surface(c.left, self.V[vi]), 0.0)

    def add_point(self, p):
        self.V = np.vstack([self.V, np.asarray(p, dtype=np.float64)[None]])
        self.vtol = np.r_[self.vtol, 0.0]
        return len(self.V) - 1

    def region_frame(self, r):
        fr = self.frames.get(r)
        if fr is not None:
            return fr
        reg = self.regions[r]
        prim = reg.prim
        P = self.V[np.unique(self.rg.F[reg.faces])]
        if prim.kind == "cylinder":
            o, d = prim.a, prim.d
        elif prim.kind == "cone":
            o, d = prim.apex, prim.d
        elif prim.kind == "torus":
            o, d = prim.c, prim.d
        elif prim.kind == "sphere":
            return self._sphere_frame(r, P)
        else:
            return None
        # (one turn of several: its seam on the meridian it was cut at)
        fr = _Frame(o, d, reg.cut if reg.cut is not None else self._seam_dir(P, o, d))
        self.frames[r] = fr
        return fr

    def _rim_axis(self, r, loops, c, n_old):
        """DESIGN_BAND_FRAME: a sphere band's axis from its rims, the chains of its loops that are circles round the
        sphere's centre (planar and round to the tolerance, their axis through the centre, at least BAND_RIM_SHARE of
        their loop's length): their common normal when all agree within BAND_AGREE_DEG, else None (the old way, said in
        the log: a corner ball's rims have several axes)."""
        tol = max(self.tol, MIN_TOL)
        rims = []
        for loop in loops:
            vs = self.rg.loop_vertices(loop)
            Lp = self.V[vs + vs[:1]]
            total = float(np.linalg.norm(np.diff(Lp, axis=0), axis=1).sum())
            for cid, _fwd in loop:
                Q = self.V[self.rg.chains[cid].verts]
                if len(Q) < 5:
                    continue
                length = float(np.linalg.norm(np.diff(Q, axis=0), axis=1).sum())
                if length < BAND_RIM_SHARE * total:
                    continue
                q0 = Q.mean(0)
                _, _, vt = np.linalg.svd(Q - q0, full_matrices=False)
                nq = vt[2]
                if float(np.abs((Q - q0) @ nq).max()) > tol:
                    continue
                uv = (Q - q0) @ vt[:2].T
                M = np.c_[2 * uv, np.ones(len(uv))]
                sol = np.linalg.lstsq(M, (uv ** 2).sum(1), rcond=None)[0]
                rad = float(np.sqrt(max(sol[2] + sol[0] ** 2 + sol[1] ** 2, 0.0)))
                if rad <= 0 or float(np.abs(np.linalg.norm(uv - sol[:2], axis=1) - rad).max()) > tol:
                    continue
                cen = q0 + sol[0] * vt[0] + sol[1] * vt[1]
                off = (c - cen) - float((c - cen) @ nq) * nq       # the centre's distance from the circle's axis
                if float(np.linalg.norm(off)) > 4 * tol:
                    continue
                rims.append((nq, length))
        if not rims:
            return None
        ref = max(rims, key=lambda x: x[1])[0]
        ang = [float(np.degrees(np.arccos(min(1.0, abs(float(d @ ref)))))) for d, _ in rims]
        if max(ang) > BAND_AGREE_DEG:
            if r not in self.band_said:
                self.band_said.add(r)
                self.report.log(f"A sphere band's rims disagree on its axis (by {max(ang):.1f} deg), so its axis is "
                                f"taken from its outline's spread, as before")
            return None
        n = sum((d if float(d @ ref) >= 0 else -d) * l for d, l in rims)
        n = n / np.linalg.norm(n)
        if r not in self.band_said:
            self.band_said.add(r)
            turn = float(np.degrees(np.arccos(min(1.0, abs(float(n_old @ n))))))
            if turn > BAND_AGREE_DEG:
                self.report.log(f"A sphere band's axis taken from its {len(rims)} rim(s), {turn:.0f} deg from its "
                                f"outline's spread" + (" (a face crossing it from rim to rim)" if len(rims) > 1 else ""))
        return n

    def _sphere_frame(self, r, P):
        """Small sphere patches get their poles pushed out of the way; big
        caps and bands get the axis of their largest boundary loop so the
        boundary wraps around it (handled with a seam / pole edge)."""
        prim = self.regions[r].prim
        c = prim.c
        dirs = P - c
        dirs /= np.maximum(np.linalg.norm(dirs, axis=1), 1e-30)[:, None]
        m = unit(dirs.mean(0)) if np.any(dirs.mean(0)) else np.array([0, 0, 1.0])
        spread = float(np.degrees(np.arccos(np.clip(dirs @ m, -1, 1)).max())) if len(dirs) else 0.0
        loops = self.rg.region_loops[r]
        if loops and (spread > 70.0 or np.linalg.norm(dirs.mean(0)) < 0.3):
            big = max(loops, key=lambda l: len(self.rg.loop_vertices(l)))
            L = self.V[self.rg.loop_vertices(big)]
            if len(L) >= 3:
                Lc = L.mean(0)
                _, _, vt = np.linalg.svd(L - Lc, full_matrices=False)
                n = vt[2]
                if _BAND_FRAME:
                    # (the loop's flattest direction is the axis only when the loop is one circle. A band a narrow face
                    # crosses from rim to rim is one loop of two circles and that face's two sides, which spread most
                    # along the axis: 00003326's sphere got -y for x, its face took the caps (90.9 mm2 for 224.1) and
                    # was broken into 16 freeform faces. Its rims, circles round the sphere's centre, state the axis.)
                    n_r = self._rim_axis(r, loops, c, n)
                    if n_r is not None:
                        n = n_r
                if np.dot(n, m) < 0:
                    n = -n
                fr = _Frame(c, n, self._seam_dir(P, c, n))
                self.sphere_mode[r] = "axial"
                self.frames[r] = fr
                return fr
        u, v = perp_basis(m)
        fr = _Frame(c, u, -m)
        self.sphere_mode[r] = "patch"
        self.frames[r] = fr
        return fr

    def loop_anchors(self, loop):
        out = []
        for cid, fwd in loop:
            c = self.rg.chains[cid]
            if c.closed and cid not in self.fixed_closed:
                continue
            out.append(c.verts[0])
            out.append(c.verts[-1])
        return list(dict.fromkeys(out))

    def plan_seams(self):
        rg = self.rg
        for r, reg in enumerate(self.regions):
            if reg.kind not in PERIODIC and reg.kind != "sphere":
                continue
            loops = rg.region_loops[r]
            if not loops:
                continue
            fr = self.region_frame(r)
            if reg.kind == "sphere" and self.sphere_mode.get(r) != "axial":
                continue
            info = []
            for li, loop in enumerate(loops):
                vs = rg.loop_vertices(loop)
                ang = np.unwrap(fr.angle(self.V[vs + vs[:1]]))
                w = int(np.round((ang[-1] - ang[0]) / (2 * np.pi)))
                info.append((li, w, ang))
            wrap = [x for x in info if x[1] != 0]
            if not wrap:
                if reg.kind == "torus":
                    self._plan_tube_seam(r, loops, fr)
                continue
            # one loop round the axis: a cap round the sphere's pole or the
            # cone's apex (a face with no seam there is invalid)
            if reg.kind in ("sphere", "cone") and len(wrap) == 1:
                self._plan_pole_cap(r, loops, info, wrap[0][0], fr)
                continue
            if len(wrap) != 2:
                self.unseamed.add(r)
                continue
            forb = [(a.min() - 0.03, a.max() + 0.03) for (_, w, a) in info if w == 0]

            def allowed(a):
                for lo, hi in forb:
                    k = np.floor((a - lo) / (2 * np.pi))
                    aa = a - k * 2 * np.pi
                    if lo <= aa <= hi:
                        return False
                return True

            def clearance(a):
                if not forb:
                    return np.pi
                best = np.pi
                for lo, hi in forb:
                    for edge in (lo, hi):
                        dd = abs(_wrap(a - edge))
                        best = min(best, dd)
                return best

            A, Bl = wrap[0][0], wrap[1][0]
            anchors = {A: self.loop_anchors(loops[A]), Bl: self.loop_anchors(loops[Bl])}
            lines = self._seam_lines(r, [rg.loop_vertices(loops[A]), rg.loop_vertices(loops[Bl])], [wrap[0][2], wrap[1][2]])
            cand = []
            for L in (A, Bl):
                other = Bl if L == A else A
                oang = [fr.angle(self.V[v][None])[0] for v in anchors[other]]
                for v in anchors[L]:
                    a = fr.angle(self.V[v][None])[0]
                    if not allowed(a):
                        continue
                    comp = (not anchors[other]) or any(abs(_wrap(b - a)) < 1e-9 for b in oang)
                    cand.append((comp, clearance(a), a, _seam_score(lines, a)))
            if cand:
                cand.sort(key=lambda t: (t[3] < SEAM_SHALLOW, not t[0], -t[1]))
                u0 = cand[0][2]
            else:
                vs = rg.loop_vertices(loops[A])
                a = fr.angle(self.V[vs[:1]])[0]
                u0 = a if allowed(a) else _best_gap(forb)
            if _seam_score(lines, u0) < SEAM_SHALLOW:
                # (no corner will do: a clear meridian takes a new corner on each loop)
                scored = [(_seam_score(lines, a), a) for a in np.linspace(-np.pi, np.pi, SEAM_LOOKS, endpoint=False) if allowed(a)]
                if scored and max(scored)[0] >= SEAM_SHALLOW:
                    u0 = float(max(scored)[1])
            sv = []
            for L, other in ((A, Bl), (Bl, A)):
                v = self.ensure_seam_vertex(r, loops[L], u0, fr, self.V[rg.loop_vertices(loops[other])].mean(axis=0))
                if v is None:
                    break
                sv.append(v)
            if len(sv) != 2 or sv[0] == sv[1]:
                self.unseamed.add(r)
                continue
            self.frames[r] = fr.rotated(u0)
            self.seams[r] = (A, Bl, sv[0], sv[1])

    def _seam_lines(self, r, loops, angles):
        """For _seam_score, each loop round the axis as (angle round the axis, height along it, and radius from it, at each
        of its points, in the loop's order and closed), the height in millimetres."""
        prim = self.regions[r].prim
        d = self.region_frame(r).d
        at = {"cylinder": "a", "cone": "apex", "torus": "c", "sphere": "c"}[prim.kind]
        out = []
        for vs, ang in zip(loops, angles):
            P = self.V[vs + vs[:1]]
            rel = P - getattr(prim, at)
            h = rel @ d
            rho = np.linalg.norm(rel - np.outer(h, d), axis=1)
            if prim.kind == "torus":
                h = prim.r * np.unwrap(np.arctan2(h, rho - prim.R))
            out.append((ang, h, rho))
        if prim.kind == "torus":
            # (the two loops on one branch of the tube's angle)
            turn = 2 * np.pi * prim.r
            a, b = out
            out[1] = (b[0], b[1] - turn * np.round((b[1].mean() - a[1].mean()) / turn), b[2])
        return out

    def _seam_lines_to_pole(self, r, vs, ang, fr):
        """For _seam_score, a loop round a cone's apex or a sphere's pole, and the pole as the seam's other end: a line
        with no radius that every meridian crosses once. Also returns the pole's position."""
        prim = self.regions[r].prim
        d = fr.d
        at = prim.apex if prim.kind == "cone" else prim.c
        pole = at if prim.kind == "cone" else prim.c + prim.r * d
        P = self.V[vs + vs[:1]]
        rel = P - at
        h = rel @ d
        rho = np.linalg.norm(rel - np.outer(h, d), axis=1)
        # (the pole on the side of the loop the face covers: a cone's apex is at height 0, a sphere's at its radius)
        high = float((pole - at) @ d)
        start = float(ang[0])
        return [(ang, h, rho), (np.array([start, start + 2 * np.pi]), np.array([high, high]), np.zeros(2))], pole

    def _plan_pole_cap(self, r, loops, info, A, fr):
        forb = [(a.min() - 0.03, a.max() + 0.03) for (_, w, a) in info if w == 0]
        anchors = self.loop_anchors(loops[A])
        vs = self.rg.loop_vertices(loops[A])
        lines, pole = self._seam_lines_to_pole(r, vs, np.unwrap(fr.angle(self.V[vs + vs[:1]])), fr)

        def allowed(a):
            for lo, hi in forb:
                k = np.floor((a - lo) / (2 * np.pi))
                if lo <= a - k * 2 * np.pi <= hi:
                    return False
            return True

        u0 = None
        fits = [fr.angle(self.V[v][None])[0] for v in anchors]
        fits = [a for a in fits if allowed(a)]
        clear = [a for a in fits if _seam_score(lines, a) >= SEAM_SHALLOW]
        if clear or fits:
            u0 = (clear or fits)[0]
        if u0 is None:
            if anchors and forb:
                self.unseamed.add(r)
                return
            u0 = fr.angle(self.V[vs[:1]])[0] if not forb else _best_gap(forb)
        if _seam_score(lines, u0) < SEAM_SHALLOW:
            scored = [(_seam_score(lines, a), a) for a in np.linspace(-np.pi, np.pi, SEAM_LOOKS, endpoint=False) if allowed(a)]
            if scored and max(scored)[0] >= SEAM_SHALLOW:
                u0 = float(max(scored)[1])
        sv = self.ensure_seam_vertex(r, loops[A], u0, fr, pole)
        if sv is None:
            self.unseamed.add(r)
            return
        self.frames[r] = fr.rotated(u0)
        self.pole_caps[r] = (A, sv)

    # --- a seam round a torus's tube ----------------------------------
    #
    # A torus face that goes all the way round its tube but only part way
    # round its axis (a bent rod, a bent pipe's bore: stl2curves hands these
    # over) is bounded by two loops round the tube. Like a face round the axis,
    # it needs a seam: here along one of the torus's parallels (a circle round
    # the axis at one tube angle v0), giving one wire [seam, loop, seam
    # reversed, loop]. Without it the face was invalid and became a few dozen
    # freeform cells (a quarter ring: 24 faces instead of 3).

    def _tube_angle(self, r, P):
        """The angle round the tube (the torus's v) of points P."""
        prim = self.regions[r].prim
        rel = np.atleast_2d(P) - prim.c
        h = rel @ prim.d
        rho = np.linalg.norm(rel - np.outer(h, prim.d), axis=1)
        return np.arctan2(h, rho - prim.R)

    def _tube_turns(self, r, loop):
        vs = self.rg.loop_vertices(loop)
        a = np.unwrap(self._tube_angle(r, self.V[vs + vs[:1]]))
        return int(np.round((a[-1] - a[0]) / (2 * np.pi)))

    def _on_parallel(self, r, p, v0):
        """Point p moved round the tube onto the parallel at tube angle v0."""
        prim = self.regions[r].prim
        fr = self.frames[r]
        u = fr.angle(np.asarray(p, dtype=np.float64)[None])[0]
        radial = np.cos(u) * fr.x + np.sin(u) * fr.y
        return prim.c + (prim.R + prim.r * np.cos(v0)) * radial + prim.r * np.sin(v0) * prim.d

    def _plan_tube_seam(self, r, loops, fr):
        turns = [self._tube_turns(r, loop) for loop in loops]
        wrap = [i for i, w in enumerate(turns) if w != 0]
        if not wrap:
            return
        if len(wrap) != 2:
            self.unseamed.add(r)
            return
        A, Bl = wrap
        # the parallel: through a corner of loop A clear of every other loop
        forb = []
        for i, loop in enumerate(loops):
            if i not in wrap:
                a = np.unwrap(self._tube_angle(r, self.V[self.rg.loop_vertices(loop)]))
                forb.append((a.min() - 0.03, a.max() + 0.03))

        def allowed(a):
            return all(not (lo <= lo + np.mod(a - lo, 2 * np.pi) <= hi) for lo, hi in forb)

        lines = self._tube_seam_lines(r, fr, [loops[A], loops[Bl]])
        cand = [float(self._tube_angle(r, self.V[v])[0]) for v in self.loop_anchors(loops[A])]
        cand = [a for a in cand if allowed(a)]
        clear = [a for a in cand if _seam_score(lines, a) >= SEAM_SHALLOW]
        if clear or cand:
            v0 = (clear or cand)[0]
        elif forb:
            v0 = float(_best_gap(forb))
        else:
            v0 = float(self._tube_angle(r, self.V[self.rg.loop_vertices(loops[A])[:1]])[0])
        if _seam_score(lines, v0) < SEAM_SHALLOW:
            # (no corner will do: a clear parallel takes a new corner on each loop)
            scored = [(_seam_score(lines, a), a) for a in np.linspace(-np.pi, np.pi, SEAM_LOOKS, endpoint=False) if allowed(a)]
            if scored and max(scored)[0] >= SEAM_SHALLOW:
                v0 = float(max(scored)[1])
        mid = [self.V[self.rg.loop_vertices(loops[i])].mean(axis=0) for i in (Bl, A)]
        sA = self._ensure_tube_seam_vertex(r, loops[A], v0, mid[0])
        sB = self._ensure_tube_seam_vertex(r, loops[Bl], v0, mid[1]) if sA is not None else None
        if sA is None or sB is None or sA == sB:
            self.unseamed.add(r)
            return
        self.tube_seams[r] = (A, Bl, sA, sB, v0)

    def _tube_seam_lines(self, r, fr, loops):
        """For _seam_score, each loop round the tube as (angle round the tube, length along the axis's turn, and the tube's
        radius, at each of its points, in the loop's order and closed)."""
        prim = self.regions[r].prim
        out = []
        for loop in loops:
            vs = self.rg.loop_vertices(loop)
            P = self.V[vs + vs[:1]]
            out.append((np.unwrap(self._tube_angle(r, P)), prim.R * np.unwrap(fr.angle(P)), np.full(len(P), prim.r)))
        # (the two loops on one branch of the turn round the axis)
        turn = 2 * np.pi * prim.R
        a, b = out
        out[1] = (b[0], b[1] - turn * np.round((b[1].mean() - a[1].mean()) / turn), b[2])
        return out

    def _ensure_tube_seam_vertex(self, r, loop, v0, toward):
        """A corner on the loop at tube angle v0: an existing one, the nearest of them to ``toward`` (see ensure_seam_vertex), or
        a new one where the loop crosses that angle (as ensure_seam_vertex round the axis)."""
        rg = self.rg
        on = []
        for cid, fwd in loop:
            c = rg.chains[cid]
            if c.closed and cid not in self.fixed_closed:
                continue
            for v in (c.verts[0], c.verts[-1]):
                if abs(_wrap(self._tube_angle(r, self.V[v])[0] - v0)) < 1e-9:
                    on.append(v)
        if on:
            return min(on, key=lambda v: float(np.linalg.norm(self.V[v] - toward)))
        for cid, fwd in loop:
            c = rg.chains[cid]
            P = self.V[c.verts]
            rel = _wrap(self._tube_angle(r, P) - v0)
            for i in range(len(P) - 1):
                a0, a1 = rel[i], rel[i + 1]
                if abs(a1 - a0) > np.pi or not ((a0 <= 0.0 < a1) or (a1 <= 0.0 < a0)):
                    continue
                t = a0 / (a0 - a1) if a0 != a1 else 0.0
                q = self.add_point(self._on_parallel(r, P[i] + t * (P[i + 1] - P[i]), v0))
                rg.insert_vertex(cid, i + 1, q)
                if c.closed and cid in self.fixed_closed:
                    # (the circle's corner belongs to the face on its other side: see ensure_seam_vertex)
                    rg.split_chain(cid, i + 1)
                    self.fixed_closed.discard(cid)
                elif c.closed:
                    rg.rotate_closed_chain(cid, i + 1)
                    self.fixed_closed.add(cid)
                else:
                    rg.split_chain(cid, i + 1)
                return q
        return None

    def _tube_seam_wire(self, r, face, nat, A, Bl, sA, sB, v0):
        """[seam, loop round the tube at the larger u, seam reversed, the other
        loop]: the face spans u from one loop to the other and v from v0 to
        v0 + 2 pi; the seam is used at v0 one way and at v0 + 2 pi the other."""
        from OCP.Geom import Geom_Circle

        prim = self.regions[r].prim
        fr = self.frames[r]
        tol = max(self.tol, MIN_TOL)
        two_pi = 2 * np.pi
        wA, wB = self._tube_turns(r, nat[A]), self._tube_turns(r, nat[Bl])
        if wA < 0 < wB:
            left, right, sl, sr = A, Bl, sA, sB
        elif wB < 0 < wA:
            left, right, sl, sr = Bl, A, sB, sA
        else:
            raise RuntimeError("inconsistent loops round the tube")
        ul = float(fr.angle(self.V[sl][None])[0])
        ur = ul + float(np.mod(fr.angle(self.V[sr][None])[0] - ul, two_pi))
        for vi in (sl, sr):
            d = float(np.linalg.norm(self.V[vi] - self._on_parallel(r, self.V[vi], v0)))
            self.vtol[vi] = max(self.vtol[vi], d)
            self.B.UpdateVertex(self.vertex(vi), max(MIN_TOL, 1.5 * self.vtol[vi] + 1e-9))
        centre = prim.c + prim.r * np.sin(v0) * prim.d
        geom = Geom_Circle(gp_Ax2(_pnt(centre), _dir(prim.d), _dir(fr.x)), float(prim.R + prim.r * np.cos(v0)))
        e = TopoDS_Edge()
        self.B.MakeEdge(e, geom, tol)
        self.B.Add(e, self.vertex(sl))
        self.B.Add(e, self.vertex(sr).Reversed())
        self.B.Range(e, ul, ur)
        pc1 = Geom2d_Line(gp_Pnt2d(0.0, v0), gp_Dir2d(1.0, 0.0))
        pc2 = Geom2d_Line(gp_Pnt2d(0.0, v0 + two_pi), gp_Dir2d(1.0, 0.0))
        self.B.UpdateEdge(e, pc1, pc2, face, tol)
        self.B.Range(e, face, ul, ur)
        self.B.SameParameter(e, True)
        self.B.SameRange(e, True)
        w = TopoDS_Wire()
        self.B.MakeWire(w)
        self.B.Add(w, e)
        for x in self._loop_edges_from(nat[right], sr):
            self.B.Add(w, x)
        self.B.Add(w, e.Reversed())
        for x in self._loop_edges_from(nat[left], sl):
            self.B.Add(w, x)
        w.Closed(True)
        return w

    def ensure_seam_vertex(self, r, loop, u0, fr, toward=None):
        """The corner of a loop the seam at angle u0 starts from, made if there is none. (toward: a point
        on the other side, the other loop's middle. An edge can lie on the seam's meridian, with a corner on it at each end:
        the seam starts from the nearer, or it runs along that edge the whole way, which crosses it.)"""
        rg = self.rg
        on = []
        for cid, fwd in loop:
            c = rg.chains[cid]
            if c.closed and cid not in self.fixed_closed:
                continue
            for v in (c.verts[0], c.verts[-1]):
                if abs(_wrap(fr.angle(self.V[v][None])[0] - u0)) < 1e-9:
                    on.append(v)
        if on:
            if toward is None:
                return on[0]
            return min(on, key=lambda v: float(np.linalg.norm(self.V[v] - toward)))
        ext = self.ext
        for cid, fwd in loop:
            c = rg.chains[cid]
            P = self.V[c.verts]
            rel = _wrap(fr.angle(P) - u0)
            for i in range(len(P) - 1):
                a0, a1 = rel[i], rel[i + 1]
                if abs(a1 - a0) > np.pi:
                    continue  # jump across the opposite side
                if not ((a0 <= 0.0 < a1) or (a1 <= 0.0 < a0) or (a0 < 0.0 <= a1) or (a1 < 0.0 <= a0)):
                    continue
                if abs(a0) < 1e-12 and 0 < i:
                    k = i  # existing interior vertex exactly on the seam
                    q = c.verts[k]
                else:
                    t = a0 / (a0 - a1) if a0 != a1 else 0.0
                    p = P[i] + t * (P[i + 1] - P[i])
                    # a straight-line blend misses the seam angle slightly;
                    # put the point exactly on it (on tiny holes and pins
                    # the miss is enough to make the boundary cross the seam)
                    p = fr.at_angle(self.snap_to_surface(r, p), u0)
                    near = max(1e-9 * ext, SEAM_NEAR_K * self.tol) if _SEAM_NEAR_TOL else 1e-9 * ext
                    if _SEAM_NEAR and (min(float(np.linalg.norm(p - P[0])), float(np.linalg.norm(p - P[-1]))) < near):
                        # (DESIGN_SEAM_NEAR_TOL, 11-22: ABC 00007772, with a given-back feature joined to the fillet torus,
                        # the cylinder's seam crossed its rim 6.7e-5 mm from the corner already there, 1.3e-5 rad off, so
                        # a second corner was made, the rim kept a line edge 6.7e-5 mm long, and the cylinder broke once
                        # saved and went to 17 freeform cells. A corner that close is the same point to the build: its edges
                        # carry the tolerance. Still only at the crossing, so 00007017's meridian edge isn't reached.)
                        # (candidate 120, 2026-11-20: where the seam crosses the loop within the weld distance of a border's
                        # own END corner, that corner is the seam's, as an interior corner this close already is below. A new
                        # point there coincides with it. ABC 00008343: the circle of radius 32.7 between a cylinder and a cone
                        # held the cylinder's seam corner; the cone's seam, 1.05e-9 rad off it, missed the 1e-9 rad test
                        # above, a second corner was made 3.4e-8 mm from the first, the circle was split there, no edge
                        # could join the two, and both faces were lost to 11 freeform patches. Only at the crossing: a first
                        # version took any end corner this close to the meridian and on 00007017's sphere chose one along
                        # an edge lying on the meridian, 3.7 mm from the crossing, and the outline crossed itself.)
                        q = c.verts[0] if np.linalg.norm(p - P[0]) <= np.linalg.norm(p - P[-1]) else c.verts[-1]
                        if c.closed:
                            self.fixed_closed.add(cid)
                        return q
                    if np.linalg.norm(p - P[i]) < 1e-9 * ext and i > 0:
                        k, q = i, c.verts[i]
                    elif np.linalg.norm(p - P[i + 1]) < 1e-9 * ext and i + 1 < len(P) - 1:
                        k, q = i + 1, c.verts[i + 1]
                    else:
                        q = self.add_point(p)
                        rg.insert_vertex(cid, i + 1, q)
                        k = i + 1
                if c.closed and cid in self.fixed_closed:
                    # (the circle holds a seam's corner already, its first point, for the face on its other side:
                    # turned to start here, that face's corner would be lost, and the face with it (test2's 30 mm2
                    # cylinder: "seam vertex not on loop"). Split, each face keeps a corner of its own.)
                    rg.split_chain(cid, k)
                    self.fixed_closed.discard(cid)
                elif c.closed:
                    rg.rotate_closed_chain(cid, k)
                    self.fixed_closed.add(cid)
                elif 0 < k < len(c.verts) - 1:
                    rg.split_chain(cid, k)
                return q
        return None

    def snap_to_surface(self, r, p):
        prim = self.regions[r].prim
        p = np.asarray(p, dtype=np.float64)
        if prim.kind in ("cylinder", "cone", "torus", "sphere"):
            d = prim.distance(p[None])[0]
            n = prim.normal(p[None])[0]
            if prim.kind == "cone":
                s = prim.signed(p[None])[0]
                return p - s * n
            # move along the surface normal by the signed offset
            if prim.kind == "cylinder":
                rel = p - prim.a
                h = rel @ prim.d
                rad = rel - h * prim.d
                return prim.a + h * prim.d + prim.r * unit(rad)
            if prim.kind == "sphere":
                return prim.c + prim.r * unit(p - prim.c)
            if prim.kind == "torus":
                q = prim._spine(p[None])[0]
                return q + prim.r * unit(p - q)
        return p

    # --- faces ----------------------------------------------------------
    def closed_region_ok(self, r):
        return self.regions[r].kind in ("sphere", "torus")

    def _build_face(self, r):
        reg = self.regions[r]
        if reg.kind == "plane":
            return self._planar_face(r, self.surfaces[r], self.rg.region_loops[r])
        if reg.kind == "freeform":
            surf = reg.prim.geom()
        else:
            surf = self._make_surface(reg, r)
        loops = self.rg.region_loops[r]
        if not loops:
            # a closed surface on its own (full sphere or torus)
            from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace

            mf = BRepBuilderAPI_MakeFace(surf, 1e-7)
            if not mf.IsDone():
                raise RuntimeError("closed surface face failed")
            face = mf.Face()
            if reg.sense < 0:
                face.Reverse()
            return face
        tol = max(self.tol, MIN_TOL)
        nat = loops if reg.sense > 0 else [_reverse_loop(l) for l in loops]
        face = self._bounded_face(r, surf, nat, reg.sense < 0, tol)
        if (reg.kind in PERIODIC + ("sphere",) and r not in self.seams and r not in self.pole_caps
                and r not in self.tube_seams):
            # On a closed surface a boundary running the wrong way round
            # trims the complementary part of it: valid, but wrong. The
            # mesh area of the region tells which way is right.
            want = self.region_area(r)
            _area = _face_area_signed if __import__("os").environ.get("DESIGN_SIGNED_ALT") == "1" else _face_area
            got = _area(face)
            if abs(got - want) > 0.15 * want:
                alt = self._bounded_face(r, surf, [_reverse_loop(l) for l in nat], reg.sense > 0, tol)
                if abs(_area(alt) - want) < abs(got - want):
                    face = alt
        return face

    def region_area(self, r):
        if getattr(self, "_fa", None) is None:
            T = self.V[self.rg.F]
            self._fa = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
        return float(self._fa[self.regions[r].faces].sum())

    def _bounded_face(self, r, surf, nat, reverse, tol):
        swept = self.regions[r].prim if hasattr(self.regions[r].prim, "pcurve") else None
        face = TopoDS_Face()
        self.B.MakeFace(face, surf, tol)
        wires = []
        seam = self.seams.get(r)
        used = set()
        if seam is not None:
            A, Bl, sA, sB = seam
            wires.append(self._seam_wire(r, face, nat, A, Bl, sA, sB))
            used = {A, Bl}
        elif r in self.pole_caps:
            A, sA = self.pole_caps[r]
            wires.append(self._pole_cap_wire(r, face, nat, A, sA))
            used = {A}
        elif r in self.tube_seams:
            A, Bl, sA, sB, v0 = self.tube_seams[r]
            wires.append(self._tube_seam_wire(r, face, nat, A, Bl, sA, sB, v0))
            used = {A, Bl}
        for i, loop in enumerate(nat):
            if i not in used:
                wires.append(self.wire_for_loop(loop))
        for w in wires:
            exp = TopExp_Explorer(w, TopAbs_EDGE)
            while exp.More():
                e = TopoDS.Edge(exp.Current())
                exp.Next()
                if BRep_Tool.IsClosed_s(e, face):
                    continue  # seam: explicit pcurves already
                if swept is not None:
                    # placed exactly from the sweep (projection onto a
                    # twisted flank went astray: the faces were invalid);
                    # the edge's own curve, fitted along the mesh's border,
                    # can stand off this surface by more than its tolerance,
                    # which then has to cover the gap
                    pc = _swept_pcurve(swept, e)
                    if pc is not None:
                        # (DESIGN_SWEPT_PCURVE: measured between the curve's points too, where an interpolant can swing)
                        gap = _pcurve_gap(e, pc, swept, n=157 if _os.environ.get("DESIGN_SWEPT_PCURVE") == "1" else 40)
                        self.B.UpdateEdge(e, pc, face, max(BRep_Tool.Tolerance_s(e), 1.5 * gap))
                        continue
                self.sfe.FixAddPCurve(e, face, False, tol)
            sfw = ShapeFix_Wire(w, face, tol)
            sfw.FixShifted()
            self.B.Add(face, sfw.Wire())
        if reverse:
            face.Reverse()
        return face

    def _loop_edges_from(self, loop, start):
        k = None
        for i, (cid, fwd) in enumerate(loop):
            c = self.rg.chains[cid]
            sv = c.verts[0] if fwd else c.verts[-1]
            if sv == start:
                k = i
                break
        if k is None:
            raise RuntimeError("seam vertex not on loop")
        loop = loop[k:] + loop[:k]
        out = []
        for cid, fwd in loop:
            edges = self.rg.chains[cid].edges
            if fwd:
                out.extend(edges)
            else:
                out.extend(e.Reversed() for e in reversed(edges))
        return out

    def _winding(self, r, loop):
        fr = self.frames[r]
        vs = self.rg.loop_vertices(loop)
        ang = np.unwrap(fr.angle(self.V[vs + vs[:1]]))
        return int(np.round((ang[-1] - ang[0]) / (2 * np.pi)))

    def _vparam(self, r, P):
        reg = self.regions[r]
        prim = reg.prim
        sp = self.surf_params[r]
        if prim.kind == "cylinder":
            return float((P - prim.a) @ prim.d)
        if prim.kind == "cone":
            return float(((P - sp["loc"]) @ prim.d) / np.cos(prim.alpha))
        if prim.kind == "torus":
            rel = P - prim.c
            h = rel @ prim.d
            rho = np.linalg.norm(rel - h * prim.d)
            v = np.arctan2(h, rho - prim.R)
            # express in the region's v branch
            v0 = sp["vcut"]
            return float(v0 + np.mod(v - v0, 2 * np.pi))
        if prim.kind == "sphere":
            fr = self.frames[r]
            return float(np.arcsin(np.clip(((P - prim.c) @ fr.d) / prim.r, -1.0, 1.0)))
        raise ValueError(prim.kind)

    def _meridian(self, r, v0, v1):
        from OCP.Geom import Geom_Circle

        prim = self.regions[r].prim
        fr = self.frames[r]
        n = np.cross(fr.x, fr.d)
        geom = Geom_Circle(gp_Ax2(_pnt(prim.c), _dir(n), _dir(fr.x)), prim.r)
        p = lambda v: prim.c + prim.r * (np.cos(v) * fr.x + np.sin(v) * fr.d)
        return geom, p(v0), p(v1)

    def _generator(self, r, v0, v1):
        """A cone's straight line at u=0, parametrised by the surface's own v
        (as _meridian is for a sphere), and its points at v0 and v1."""
        from OCP.Geom import Geom_Line

        prim = self.regions[r].prim
        fr = self.frames[r]
        sp = self.surf_params[r]
        sa, ca = np.sin(prim.alpha), np.cos(prim.alpha)
        g = sa * fr.x + ca * prim.d
        base = sp["loc"] + sp["R0"] * fr.x          # v = 0 on the seam
        return Geom_Line(_pnt(base), _dir(g)), base + v0 * g, base + v1 * g

    def _pole_cap_wire(self, r, face, nat, A, s):
        """Wire of a cap containing a pole: [loop, seam, degenerate pole edge,
        seam reversed]. The pole is a sphere's pole or a cone's apex (a pin's
        point, a drill point, a countersink run to its tip: without the
        degenerate edge such a cone face is invalid, and the InfinityCubeFidget's
        32 cone tips each became a few dozen flat triangles)."""
        prim = self.regions[r].prim
        fr = self.frames[r]
        tol = max(self.tol, MIN_TOL)
        two_pi = 2 * np.pi
        w_a = self._winding(r, nat[A])
        v0 = self._vparam(r, self.V[s])
        north = w_a > 0
        if w_a == 0:
            raise RuntimeError("cap loop does not wrap")
        if prim.kind == "cone":
            # the apex is where the cone's v is lowest (it opens along d), so
            # the face lies below its loop, which runs clockwise in (u, v)
            vp = self._vparam(r, prim.apex)
            if north or not vp < v0:
                raise RuntimeError("cone cap does not hold its apex")
            pole_pt = np.asarray(prim.apex, dtype=np.float64)
        else:
            vp = np.pi / 2 if north else -np.pi / 2
            pole_pt = prim.c + prim.r * np.sign(vp) * fr.d
        pole = TopoDS_Vertex()
        self.B.MakeVertex(pole, _pnt(pole_pt), tol)
        # seam: meridian at u=0 between the loop and the pole, oriented by
        # increasing v
        lo, hi = (v0, vp) if north else (vp, v0)
        if prim.kind == "cone":
            geom, p_lo, p_hi = self._generator(r, lo, hi)
        else:
            geom, p_lo, p_hi = self._meridian(r, lo, hi)
        d = float(np.linalg.norm(self.V[s] - (p_lo if north else p_hi)))
        self.vtol[s] = max(self.vtol[s], d)
        self.B.UpdateVertex(self.vertex(s), max(MIN_TOL, 1.5 * self.vtol[s] + 1e-9))
        seam = TopoDS_Edge()
        self.B.MakeEdge(seam, geom, tol)
        if north:
            self.B.Add(seam, self.vertex(s))
            self.B.Add(seam, pole.Reversed())
        else:
            self.B.Add(seam, pole)
            self.B.Add(seam, self.vertex(s).Reversed())
        self.B.Range(seam, lo, hi)
        pc1 = Geom2d_Line(gp_Pnt2d(two_pi, 0.0), gp_Dir2d(0.0, 1.0))
        pc2 = Geom2d_Line(gp_Pnt2d(0.0, 0.0), gp_Dir2d(0.0, 1.0))
        self.B.UpdateEdge(seam, pc1, pc2, face, tol)
        self.B.Range(seam, face, lo, hi)
        # degenerate edge at the pole
        deg = TopoDS_Edge()
        self.B.MakeEdge(deg)
        self.B.Add(deg, pole)
        self.B.Add(deg, pole.Reversed())
        self.B.Degenerated(deg, True)
        if north:
            pcd = Geom2d_Line(gp_Pnt2d(two_pi, vp), gp_Dir2d(-1.0, 0.0))
        else:
            pcd = Geom2d_Line(gp_Pnt2d(0.0, vp), gp_Dir2d(1.0, 0.0))
        self.B.UpdateEdge(deg, pcd, face, tol)
        self.B.Range(deg, face, 0.0, two_pi)
        self.B.Range(deg, 0.0, two_pi)
        w = TopoDS_Wire()
        self.B.MakeWire(w)
        for x in self._loop_edges_from(nat[A], s):
            self.B.Add(w, x)
        if north:
            self.B.Add(w, seam)
            self.B.Add(w, deg)
            self.B.Add(w, seam.Reversed())
        else:
            self.B.Add(w, seam.Reversed())
            self.B.Add(w, deg)
            self.B.Add(w, seam)
        w.Closed(True)
        return w

    def _seam_wire(self, r, face, nat, A, Bl, sA, sB):
        wA = self._winding(r, nat[A])
        wB = self._winding(r, nat[Bl])
        if wA > 0 > wB:
            bot, top, sbot, stop = A, Bl, sA, sB
        elif wB > 0 > wA:
            bot, top, sbot, stop = Bl, A, sB, sA
        else:
            raise RuntimeError("inconsistent wrapping loops")
        vb = self._vparam(r, self.V[sbot])
        vt = self._vparam(r, self.V[stop])
        if not vt > vb:
            raise RuntimeError("seam loops in unexpected order")
        e = self._seam_edge(r, face, sbot, stop, vb, vt)
        w = TopoDS_Wire()
        self.B.MakeWire(w)
        for x in self._loop_edges_from(nat[bot], sbot):
            self.B.Add(w, x)
        self.B.Add(w, e)
        for x in self._loop_edges_from(nat[top], stop):
            self.B.Add(w, x)
        self.B.Add(w, e.Reversed())
        w.Closed(True)
        return w

    def _seam_edge(self, r, face, sbot, stop, vb, vt):
        from OCP.Geom import Geom_Circle, Geom_Line

        prim = self.regions[r].prim
        fr = self.frames[r]
        sp = self.surf_params[r]
        tol = max(self.tol, MIN_TOL)
        two_pi = 2 * np.pi
        if prim.kind == "cylinder":
            p0 = prim.a + prim.r * fr.x + vb * prim.d
            p1 = prim.a + prim.r * fr.x + vt * prim.d
            geom = Geom_Line(_pnt(p0), _dir(prim.d))
            t0, t1 = 0.0, vt - vb
            pc1 = Geom2d_Line(gp_Pnt2d(two_pi, vb), gp_Dir2d(0.0, 1.0))
            pc2 = Geom2d_Line(gp_Pnt2d(0.0, vb), gp_Dir2d(0.0, 1.0))
        elif prim.kind == "cone":
            loc, R0 = sp["loc"], sp["R0"]
            sa, ca = np.sin(prim.alpha), np.cos(prim.alpha)
            g = sa * fr.x + ca * prim.d
            p0 = loc + (R0 + vb * sa) * fr.x + vb * ca * prim.d
            p1 = loc + (R0 + vt * sa) * fr.x + vt * ca * prim.d
            geom = Geom_Line(_pnt(p0), _dir(g))
            t0, t1 = 0.0, vt - vb
            pc1 = Geom2d_Line(gp_Pnt2d(two_pi, vb), gp_Dir2d(0.0, 1.0))
            pc2 = Geom2d_Line(gp_Pnt2d(0.0, vb), gp_Dir2d(0.0, 1.0))
        elif prim.kind == "sphere":
            geom, p0, p1 = self._meridian(r, vb, vt)
            t0, t1 = vb, vt
            pc1 = Geom2d_Line(gp_Pnt2d(two_pi, 0.0), gp_Dir2d(0.0, 1.0))
            pc2 = Geom2d_Line(gp_Pnt2d(0.0, 0.0), gp_Dir2d(0.0, 1.0))
        elif prim.kind == "torus":
            center = prim.c + prim.R * fr.x
            n = np.cross(fr.x, prim.d)
            geom = Geom_Circle(gp_Ax2(_pnt(center), _dir(n), _dir(fr.x)), prim.r)
            p0 = center + prim.r * (np.cos(vb) * fr.x + np.sin(vb) * prim.d)
            p1 = center + prim.r * (np.cos(vt) * fr.x + np.sin(vt) * prim.d)
            t0, t1 = vb, vt
            pc1 = Geom2d_Line(gp_Pnt2d(two_pi, 0.0), gp_Dir2d(0.0, 1.0))
            pc2 = Geom2d_Line(gp_Pnt2d(0.0, 0.0), gp_Dir2d(0.0, 1.0))
        else:
            raise ValueError(prim.kind)
        for vi, pe in ((sbot, p0), (stop, p1)):
            d = float(np.linalg.norm(self.V[vi] - pe))
            self.vtol[vi] = max(self.vtol[vi], d)
            self.B.UpdateVertex(self.vertex(vi), max(MIN_TOL, 1.5 * self.vtol[vi] + 1e-9))
        e = TopoDS_Edge()
        self.B.MakeEdge(e, geom, tol)
        self.B.Add(e, self.vertex(sbot))
        self.B.Add(e, self.vertex(stop).Reversed())
        self.B.Range(e, t0, t1)
        self.B.UpdateEdge(e, pc1, pc2, face, tol)
        self.B.Range(e, face, t0, t1)
        self.B.SameParameter(e, True)
        self.B.SameRange(e, True)
        return e

    def _make_surface(self, reg, r=None):
        prim = reg.prim
        P = self.V[np.unique(self.F_of(reg))]
        fr = self.region_frame(r) if r is not None else None
        sp = {}
        if prim.kind == "cylinder":
            x = fr.x if fr is not None else self._seam_dir(P, prim.a, prim.d)
            ax3 = gp_Ax3(_pnt(prim.a), _dir(prim.d), _dir(x))
            surf = Geom_CylindricalSurface(ax3, prim.r)
        elif prim.kind == "cone":
            h = (P - prim.apex) @ prim.d
            h0 = float(np.clip(h.mean(), 1e-6, None))
            loc = prim.apex + h0 * prim.d
            x = fr.x if fr is not None else self._seam_dir(P, loc, prim.d)
            ax3 = gp_Ax3(_pnt(loc), _dir(prim.d), _dir(x))
            R0 = h0 * np.tan(prim.alpha)
            surf = Geom_ConicalSurface(ax3, prim.alpha, R0)
            sp = {"loc": loc, "R0": R0}
        elif prim.kind == "sphere":
            if fr is not None:
                ax3 = gp_Ax3(_pnt(prim.c), _dir(fr.d), _dir(fr.x))
            else:
                m = unit((P - prim.c).mean(0)) if len(P) else np.array([0, 0, 1.0])
                if not np.any(m):
                    m = np.array([0, 0, 1.0])
                u, v = perp_basis(m)
                ax3 = gp_Ax3(_pnt(prim.c), _dir(u), _dir(-m))
            surf = Geom_SphericalSurface(ax3, prim.r)
        elif prim.kind == "torus":
            x = fr.x if fr is not None else self._seam_dir(P, prim.c, prim.d)
            ax3 = gp_Ax3(_pnt(prim.c), _dir(prim.d), _dir(x))
            surf = Geom_ToroidalSurface(ax3, prim.R, prim.r)
            # branch cut for the minor angle: middle of the largest gap
            rel = P - prim.c
            hh = rel @ prim.d
            rho = np.linalg.norm(rel - np.outer(hh, prim.d), axis=1)
            vv = np.sort(np.arctan2(hh, rho - prim.R))
            gaps = np.diff(np.r_[vv, vv[0] + 2 * np.pi])
            k = int(np.argmax(gaps))
            sp = {"vcut": float(vv[k] + gaps[k] / 2 - 2 * np.pi)}
        else:
            raise ValueError(prim.kind)
        if r is not None:
            self.surf_params[r] = sp
        return surf

    def F_of(self, reg):
        return self.rg.F[reg.faces]

    @staticmethod
    def _seam_dir(P, origin, d):
        rel = P - origin
        rad = rel - np.outer(rel @ d, d)
        u, v = perp_basis(d)
        ang = np.arctan2(rad @ v, rad @ u)
        # place the seam in the middle of the largest angular gap
        a = np.sort(ang)
        gaps = np.diff(np.r_[a, a[0] + 2 * np.pi])
        k = int(np.argmax(gaps))
        mid = a[k] + gaps[k] / 2
        return np.cos(mid) * u + np.sin(mid) * v


PERIODIC = ("cylinder", "cone", "torus")
_BAND_FRAME = __import__("os").environ.get("DESIGN_BAND_FRAME", "0") == "1"   # a sphere band's axis from its rims (CADAssembler._rim_axis)
BAND_AGREE_DEG = 2.0    # deg: a band's rims share one axis when their planes' normals agree within this
BAND_RIM_SHARE = 0.1    # a chain is a rim only if at least this share of its loop's length
# Swept surfaces, tapers and fillets (Segmenter._find_sweeps and
# _find_fillets); MMM_SWEEPS=0 turns them off
import os as _os

FIND_SWEEPS = _os.environ.get("MMM_SWEEPS") != "0"
POOLING = _os.environ.get("MMM_POOL") != "0"     # pieces of one surface are pooled (_pool_pieces)
POOL_FREEFORM = _os.environ.get("MMM_POOL_FREEFORM") != "0"   # tiles no simple surface holds become one freeform cell
# Saw-tooth borders straightened (Segmenter._straighten_borders); on by
# default, MMM_STRAIGHTEN=0 turns it off. Owner's rim, mount and tire:
# 154 -> 48, 164 -> 66 and 200 -> 24 saw-tooth edges. The small pieces a cut
# leaves are absorbed again, and a cut that squeezes a surface into a strip
# is undone: one 0.05 mm wide got triangles at the origin in a slicer's
# mesher (OpenCASCADE at 0.003 mm, angle 0.5)
STRAIGHTEN = _os.environ.get("MMM_STRAIGHTEN") != "0"
_PLURAL = {"plane": "planes", "cylinder": "cylinders", "cone": "cones", "sphere": "spheres", "torus": "tori", "freeform": "freeform patches"}


def _pcurve_gap(edge, pc, swept, n=40):
    """How far an edge's 3D curve is from the swept surface's points along
    the edge's curve on it (pc, sharing the edge's parameters)."""
    from OCP.BRepAdaptor import BRepAdaptor_Curve

    c = BRepAdaptor_Curve(edge)
    ts = np.linspace(c.FirstParameter(), c.LastParameter(), n)
    P = np.array([[*c.Value(float(t)).Coord()] for t in ts])
    g = swept.geom()
    Q = np.array([[*g.Value(pc.Value(float(t)).X(), pc.Value(float(t)).Y()).Coord()] for t in ts])
    return float(np.linalg.norm(P - Q, axis=1).max())


def _project(prim, P):
    """Points moved onto a surface (along its normal)."""
    k = prim.kind
    if k == "plane":
        return P - np.outer((P - prim.origin) @ prim.n, prim.n)
    if k == "cylinder":
        rad, h = prim._radial(P)
        rho = np.linalg.norm(rad, axis=1)
        if rho.min() < 1e-6 * max(prim.r, 1.0):
            return None
        return prim.a + np.outer(h, prim.d) + rad / rho[:, None] * prim.r
    if k == "sphere":
        v = P - prim.c
        rho = np.linalg.norm(v, axis=1)
        if rho.min() < 1e-6 * max(prim.r, 1.0):
            return None
        return prim.c + v / rho[:, None] * prim.r
    if k == "torus":
        q = prim._spine(P)
        v = P - q
        rho = np.linalg.norm(v, axis=1)
        if rho.min() < 1e-6 * max(prim.r, 1.0):
            return None
        return q + v / rho[:, None] * prim.r
    if k == "cone":
        Q = P.copy()
        for _ in range(3):
            Q = Q - prim.signed(Q)[:, None] * prim.normal(Q)
        return Q
    if hasattr(prim, "foot"):  # a swept surface
        return prim.X(*prim.foot(P))
    return None


_FOOTERS = {}           # a freeform surface's point finder, by the surface, see _foot
FOOTERS_KEPT = 500      # surfaces whose finders are kept
_FEET = {}              # EFF_FOOT_KEEP: a freeform surface's answers, by the surface and the point asked about
FEET_KEPT = 200000      # answers kept before they are all let go (about 40 MB)
_FOOT_KEEP = _os.environ.get("EFF_FOOT_KEEP", "1") == "1"   # (profile surfaces 11-25) speed only: _foot answers a repeated question on a freeform surface from what it answered before


def _thread_corners(prims):
    """The helices two pieces of one thread's profile can meet in, as (piece, s along it): one corner of the profile, or
    two when a profile has only two pieces. Empty for any other two surfaces. A profile closes over a lead, so the last
    piece meets the first a lead along."""
    if len(prims) != 2:
        return []
    a, b = (getattr(q, "model", None) for q in prims)
    if not hasattr(a, "thread") or not hasattr(b, "thread"):
        return []
    ha, hb = a.thread, b.thread
    if not (ha is hb or (ha.pitch == hb.pitch and ha.k == hb.k and ha.zref == hb.zref and np.array_equal(ha.a, hb.a) and np.array_equal(ha.d, hb.d))):
        return []
    # (two stretches of one piece, parted by something else, have no corner between them)
    if np.array_equal(a.p, b.p) and np.array_equal(a.q, b.q):
        return []
    out = []
    for s, x in ((0.0, a.p), (a.length, a.q)):
        for y in (b.p, b.q):
            dz = float(x[0] - y[0])
            if abs(float(x[1] - y[1])) < 1e-9 and abs(dz - round(dz / ha.lead) * ha.lead) < 1e-9:
                out.append((a, s))
                break
    return out


def _helix_between(prims, P, reach):
    """The helix two pieces of one thread's profile meet in, as a curve from the chain P's first corner to its last: the
    thread knows this line exactly, and a curve fitted to the mesh's corners can only come near it. A long thread's border
    has thousands of them, and the fit stood 0.02 mm off a tolerance of 0.016 on clamp-screw, so it was refused.

    The chain has to be that helix, though: every corner within reach of the line, and going one way round. Where something
    else took a bite out of a piece, its border leaves the line and the helix would cut across it. The corners decide, not the
    chords between them, which on a coarse mesh stand far off a helix they follow correctly. None for anything else."""
    shared = _thread_corners(prims)
    P = np.asarray(P, dtype=np.float64)
    if not shared or len(P) < 2:
        return None
    from OCP.GeomAPI import GeomAPI_Interpolate
    from OCP.collections import HArray1_gp_Pnt
    from OCP.gp import gp_Vec

    piece = shared[0][0]
    along, off, U = piece.place(P)
    gap, s = min(((float(np.hypot(along - c, off).max()), c) for _, c in shared), key=lambda x: x[0])
    if gap > reach:
        return None
    span = float(U[-1] - U[0])
    rho = float(piece.at(s)[1])
    if span == 0.0 or rho <= 0.0 or float((np.diff(U) * np.sign(span)).min()) < -reach / rho:
        return None
    # (the largest radius it reaches: a taper's grows along it)
    n = max(8, int(np.ceil(abs(span) / (2 * np.pi) * piece.thread.samples_per_turn(max(rho, float(np.linalg.norm(P - piece.thread.a - np.outer((P - piece.thread.a) @ piece.thread.d, piece.thread.d), axis=1).max()))))) + 1)
    Q = piece.point(np.full(n, float(s)), np.linspace(U[0], U[-1], n))
    Q[0], Q[-1] = P[0], P[-1]
    if float(np.linalg.norm(np.diff(Q, axis=0), axis=1).min()) <= MIN_TOL:
        return None
    h = HArray1_gp_Pnt(1, n)
    for i, p in enumerate(Q):
        h.SetValue(i + 1, _pnt(p))
    # (its own direction at each end: left free, the last span stood 8e-5 off the helix, against 5e-6 elsewhere. Unit
    # length, unscaled: the curve's parameter runs by chord length, which on so many points is arc length)
    def tangent(u):
        rate = piece.along_helix(float(s), float(u)) * np.sign(span)
        return gp_Vec(*(rate / np.linalg.norm(rate)).tolist())
    try:
        it = GeomAPI_Interpolate(h, False, 1e-9)
        it.Load(tangent(float(U[0])), tangent(float(U[-1])), False)
        it.Perform()
        return it.Curve() if it.IsDone() else None
    except Exception as fault:
        faults.caught(fault)
        return None


def _known_curve(prims, P):
    """The curve two surfaces meet in where that is a circle or an ellipse with known axes:
    ("circle", centre, normal, radius) or ("ellipse", centre, normal, major direction, major, minor);
    None for any other pair. P: points of the border, for choosing between a torus's two circles."""
    a, b = prims
    if a.kind != "plane" and b.kind == "plane":
        a, b = b, a
    square = 1.0 - 1e-12
    if a.kind == "plane":
        n = a.n
        if b.kind == "cylinder":
            c = float(n @ b.d)
            if abs(c) < 1e-3:
                return None     # (lines, which a chord tests for)
            h = float((a.origin - b.a) @ n) / c
            centre = b.a + h * b.d
            if abs(c) >= square:
                return "circle", centre, b.d, float(b.r)
            x = b.d - c * n
            x = x / np.linalg.norm(x)
            return "ellipse", centre, n, x, float(b.r) / abs(c), float(b.r)
        if b.kind == "cone" and abs(float(n @ b.d)) >= square:
            h = float((a.origin - b.apex) @ n) / float(n @ b.d)
            if h <= 0:
                return None
            return "circle", b.apex + h * b.d, b.d, float(h * np.tan(b.alpha))
        if b.kind == "sphere":
            s = float((a.origin - b.c) @ n)
            if abs(s) >= b.r:
                return None
            return "circle", b.c + s * n, n, float(np.sqrt(b.r * b.r - s * s))
        if b.kind == "torus" and abs(float(n @ b.d)) >= square:
            s = float((a.origin - b.c) @ b.d)
            if abs(s) >= b.r:
                return None
            rel = P[0] - b.c
            rho = float(np.linalg.norm(rel - (rel @ b.d) * b.d))
            w = float(np.sqrt(b.r * b.r - s * s))
            return "circle", b.c + s * b.d, b.d, float(min((b.R + w, b.R - w), key=lambda v: abs(v - rho)))
        return None
    if {a.kind, b.kind} == {"cylinder", "cone"}:
        cy, co = (a, b) if a.kind == "cylinder" else (b, a)
        if abs(float(cy.d @ co.d)) < square:
            return None
        off = co.apex - cy.a
        off = off - float(off @ cy.d) * cy.d
        if float(np.linalg.norm(off)) > 1e-9:
            return None
        h = cy.r / np.tan(co.alpha)
        return "circle", co.apex + h * co.d, cy.d, float(cy.r)
    return None


def _curve_gap(known, P):
    """How far the points of a border are from a known curve, at most."""
    if known[0] == "circle":
        _, c, n, r = known
        rel = P - c
        h = rel @ n
        rho = np.linalg.norm(rel - np.outer(h, n), axis=1)
        return float(np.hypot(rho - r, h).max())
    _, c, n, x, major, minor = known
    rel = P - c
    y = np.cross(n, x)
    u, v, h = rel @ x, rel @ y, rel @ n
    ang = np.arctan2(v / minor, u / major)
    return float(np.sqrt((u - major * np.cos(ang)) ** 2 + (v - minor * np.sin(ang)) ** 2 + h * h).max())


def _crossings_beside(A, QA, B, QB, tol, hits=None):
    """Where two edges leaving a corner cross having run within tol of each other all the way there, from the corner:
    A, B their points in the surface's tangent plane, QA, QB the same points in space from the corner. hits: their
    _line_crossings, if worked out already (_pair_crossings)."""
    out = []
    for i_a, i_b, t, w in (_line_crossings(A, B) if hits is None else hits):
        pa = QA[i_a] + t * (QA[i_a + 1] - QA[i_a])
        pb = QB[i_b] + w * (QB[i_b + 1] - QB[i_b])
        if np.linalg.norm(pa - pb) > tol:
            continue
        before = np.vstack([QA[:i_a + 1], pa[None]])
        beside = np.vstack([QB[:i_b + 1], pb[None]])
        if np.linalg.norm(before[:, None] - beside[None], axis=2).min(axis=1).max() <= tol:
            out.append(0.5 * (pa + pb))
    return out


def _pair_crossings(lines, keep):
    """_line_crossings of each pair (i, j), i < j, of a corner's lines that keep(A, B) passes: {(i, j): crossings}.
    Every such pair of equally long lines is worked out at once, with the same arithmetic element by element, so the
    same numbers in one call instead of one per pair (obj_2_REAR: the look was 28 s of its build, two looks a build);
    lines of other lengths pair by pair, looked up as asked."""
    pairs = [(i, j) for i in range(len(lines)) for j in range(i + 1, len(lines)) if keep(lines[i], lines[j])]
    if len(pairs) < 2 or len({lines[k][2].shape for p in pairs for k in p}) != 1:
        return _LazyCrossings(lines)
    A = np.stack([lines[i][2] for i, _ in pairs])
    Bq = np.stack([lines[j][2] for _, j in pairs])
    a, r = A[:, :-1], np.diff(A, axis=1)
    b, s = Bq[:, :-1], np.diff(Bq, axis=1)
    d = r[:, :, None, 0] * s[:, None, :, 1] - r[:, :, None, 1] * s[:, None, :, 0]
    gap = b[:, None] - a[:, :, None]
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (gap[..., 0] * s[:, None, :, 1] - gap[..., 1] * s[:, None, :, 0]) / d
        w = (gap[..., 0] * r[:, :, None, 1] - gap[..., 1] * r[:, :, None, 0]) / d
    hit = (d != 0) & (t > 1e-9) & (t < 1 - 1e-9) & (w > 1e-9) & (w < 1 - 1e-9)
    out = {p: [] for p in pairs}
    for k, i, j in np.argwhere(hit):
        out[pairs[k]].append((int(i), int(j), float(t[k, i, j]), float(w[k, i, j])))
    return out


class _LazyCrossings:
    """_line_crossings of a pair of lines, worked out when asked for."""

    def __init__(self, lines):
        self.lines = lines

    def __getitem__(self, ij):
        i, j = ij
        return _line_crossings(self.lines[i][2], self.lines[j][2])


def _line_crossings(A, B):
    """Where two lines of points in a plane cross: (segment of A, segment of B, share along each). Each starts
    near a shared corner: touching at their ends doesn't count."""
    a, r = A[:-1], np.diff(A, axis=0)
    b, s = B[:-1], np.diff(B, axis=0)
    d = r[:, None, 0] * s[None, :, 1] - r[:, None, 1] * s[None, :, 0]
    gap = b[None] - a[:, None]
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (gap[..., 0] * s[None, :, 1] - gap[..., 1] * s[None, :, 0]) / d
        w = (gap[..., 0] * r[:, None, 1] - gap[..., 1] * r[:, None, 0]) / d
    hit = (d != 0) & (t > 1e-9) & (t < 1 - 1e-9) & (w > 1e-9) & (w < 1 - 1e-9)
    return [(int(i), int(j), float(t[i, j]), float(w[i, j])) for i, j in np.argwhere(hit)]


def _prim_key(p):
    """What says two surfaces are the same, for keeping what was worked out from them."""
    if p.kind == "plane":
        return ("plane", p.origin.tobytes(), p.n.tobytes())
    if p.kind == "cylinder":
        return ("cylinder", p.a.tobytes(), p.d.tobytes(), p.r)
    if p.kind == "cone":
        return ("cone", p.apex.tobytes(), p.d.tobytes(), p.alpha)
    if p.kind == "sphere":
        return ("sphere", p.c.tobytes(), p.r)
    if p.kind == "torus":
        return ("torus", p.c.tobytes(), p.d.tobytes(), p.R, p.r)
    return ("other", id(p))


def _foot(prim, x):
    """The point of a surface nearest x and its unit normal there, or None when the surface can't
    tell: the point on its axis, say."""
    k = prim.kind
    if k in ("plane", "cylinder", "sphere", "torus", "cone"):
        Q = _project(prim, x[None])
        if Q is None:
            return None
        n = prim.normal(Q)[0]
        return Q[0], n
    if not hasattr(prim, "geom"):
        return None
    g = prim.geom()
    if _FOOT_KEEP and isinstance(x, np.ndarray):
        # (EFF_FOOT_KEEP: the same surface asked about the same point again gets the answer it got: on obj_2_REAR 27,825 of
        # 34,535 freeform questions were repeats, 9.1 s of 10.6, every one answered bit for bit the same, as ValueOfUV
        # starts afresh each time; copies, so no caller can change what is kept)
        key = (id(g), x.dtype.str, x.shape, x.tobytes())
        got = _FEET.get(key)
        if got is not None and got[0] is g:
            return None if got[1] is None else (got[1].copy(), got[2].copy())
        r = _foot_free(g, x)
        if len(_FEET) > FEET_KEPT:
            _FEET.clear()
        _FEET[key] = (g, None, None) if r is None else (g, r[0].copy(), r[1].copy())
        return r
    return _foot_free(g, x)


def _foot_free(g, x):
    """_foot on a surface that isn't a simple one, through its kept point finder."""
    from OCP.ShapeAnalysis import ShapeAnalysis_Surface
    from OCP.gp import gp_Pnt, gp_Vec

    # (one finder kept per surface: making a projector for each point took nearly all of
    # this pass's time, 113 of 199 s on main plate)
    sa = _FOOTERS.get(id(g))
    if sa is None or sa[1] is not g:
        if len(_FOOTERS) > FOOTERS_KEPT:
            _FOOTERS.clear()
        sa = _FOOTERS[id(g)] = (ShapeAnalysis_Surface(g), g)
    uv = sa[0].ValueOfUV(_pnt(x), 1e-7)
    u, v = uv.X(), uv.Y()
    P, A, B = gp_Pnt(), gp_Vec(), gp_Vec()
    g.D1(u, v, P, A, B)
    n = np.cross([A.X(), A.Y(), A.Z()], [B.X(), B.Y(), B.Z()])
    L = float(np.linalg.norm(n))
    if L < 1e-12:
        return None
    return np.array([P.X(), P.Y(), P.Z()]), n / L


def _meet(x0, prims, reach, iters=6):
    """The point nearest x0 that lies on all the surfaces, by least-norm Gauss-Newton steps: only
    the directions the surfaces pin down are moved along, so nearly tangent surfaces don't throw
    the point far along their meeting line. None when it's more than reach away, however little
    is asked of it, or a surface can't tell."""
    x0 = np.asarray(x0, dtype=np.float64)
    for rcond in MEET_RCOND:
        x = x0.copy()
        for _ in range(iters):
            A, b = [], []
            for q in prims:
                f = _foot(q, x)
                if f is None:
                    return None
                A.append(f[1])
                b.append(float(f[1] @ (f[0] - x)))
            # (two surfaces meeting clearly, nearly every point asked for, need no more than this)
            if len(A) == 2:
                c = float(A[0] @ A[1])
                if c * c < MEET_CLEAR:
                    # the least step onto both: along the two normals
                    k = 1.0 / (1.0 - c * c)
                    u0, u1 = k * (b[0] - c * b[1]), k * (b[1] - c * b[0])
                    dx = u0 * A[0] + u1 * A[1]
                    x = x + dx
                    if float(dx @ dx) < 1e-20:
                        break
                    continue
            # (surfaces touching smoothly say nothing across their line of contact: the line does)
            for t, s in contact_rows(prims, x):
                A.append(t)
                b.append(s)
            A, b = np.array(A), np.array(b)
            U, W, Vt = np.linalg.svd(A, full_matrices=False)
            keep = W > rcond * W[0]
            dx = Vt[keep].T @ ((U[:, keep].T @ b) / W[keep])
            x = x + dx
            if float(np.linalg.norm(dx)) < 1e-10:
                break
        if np.isfinite(x).all() and float(np.linalg.norm(x - x0)) <= reach:
            return x
    return None


def _densify(P, prims, reach):
    """The points of a border, with one more on both surfaces between each two, so a border the
    mesh crosses in one or two steps still shows whether it's straight. Ends stay."""
    out = [P[0]]
    for a, b in zip(P[:-1], P[1:]):
        m = _meet((a + b) / 2, prims, reach)
        if m is not None:
            out.append(m)
        out.append(b)
    return np.array(out)


def _meeting_angle(Q, prims):
    """Degrees between two surfaces along a border, at its most nearly tangent (0 to 90), from
    a few of its points."""
    worst = 90.0
    for p in Q[np.unique(np.linspace(0, len(Q) - 1, 5).astype(int))]:
        a, b = _foot(prims[0], p), _foot(prims[1], p)
        if a is None or b is None:
            return 0.0
        c = min(1.0, abs(float(a[1] @ b[1])))
        worst = min(worst, float(np.degrees(np.arccos(c))))
    return worst


def _face_area_signed(face):
    # (patch 117: with its sign, so that a face and its inside-out twin are told apart)
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    try:
        g = GProp_GProps()
        BRepGProp.SurfaceProperties_s(face, g, 1e-4)
        return float(g.Mass())
    except Exception as fault:
        faults.caught(fault)
        return 0.0


def _face_area(face):
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    try:
        g = GProp_GProps()
        BRepGProp.SurfaceProperties_s(face, g, 1e-4)
        return abs(float(g.Mass()))
    except Exception as fault:
        faults.caught(fault)
        return 0.0


def _wrap(a):
    """Wrap angle(s) to (-pi, pi]."""
    return (np.asarray(a) + np.pi) % (2 * np.pi) - np.pi


def _seam_score(lines, a):
    """How well a seam along the meridian at angle a keeps clear of the two loops it joins (see _seam_lines): the
    least, over the loops' points within its span, of how far the point stands off it for how far along it the point
    is from where it meets a loop. A loop that merely crosses it scores by its slope. A stretch running beside it scores
    next to nothing, and -1 means a loop crosses that meridian more than once, as where a border runs backward.
    motorfeste: a 4,206 mm2 wall with a 58.8 mm slit in it, and its seam 0.01 mm from the slit's edge: their pcurves
    crossed and the wall, 8% of the part, went to B-spline cells. test13: a seam at the tip of a backward run (helper
    planes, 2026-11-03)."""
    met = []
    for ang, h, _ in lines:
        here = []
        # (either side of the meridian: an edge lying on it has a corner on it at each end)
        for side in (-1e-9, 1e-9):
            k = np.floor((ang - a - side) / (2 * np.pi))
            if int((k[1:] != k[:-1]).sum()) != 1:
                return -1.0
            i = int(np.nonzero(k[1:] != k[:-1])[0][0])
            step = ang[i + 1] - ang[i]
            target = a + side + 2 * np.pi * max(k[i], k[i + 1])
            here.append(h[i] + (target - ang[i]) / step * (h[i + 1] - h[i]) if step != 0.0 else h[i])
        met.append(here)
    mid = [float(np.mean(x[1])) for x in lines]
    # (the seam starts from whichever is nearer the other loop: see ensure_seam_vertex)
    first = min(met[0], key=lambda x: abs(x - mid[1]))
    second = min(met[1], key=lambda x: abs(x - mid[0]))
    lo, hi = min(first, second), max(first, second)
    if hi - lo <= 0.0:
        return float(np.pi)
    best = float(np.pi)
    # (a loop's own points where the seam meets it, a hair inside the span, say nothing)
    margin = max(SEAM_END * (hi - lo), 1e-6)
    for ang, h, rho in lines:
        inside = (h > lo + margin) & (h < hi - margin)
        if inside.any():
            off = np.abs(_wrap(ang[inside] - a)) * rho[inside]
            along = np.minimum(h[inside] - lo, hi - h[inside])
            best = min(best, float((off / along).min()))
    return best


def _best_gap(forb):
    if not forb:
        return 0.0
    edges = sorted((lo % (2 * np.pi), (lo % (2 * np.pi)) + (hi - lo)) for lo, hi in forb)
    best, best_mid = -1.0, 0.0
    for i, (lo, hi) in enumerate(edges):
        nlo = edges[(i + 1) % len(edges)][0] + (2 * np.pi if i + 1 == len(edges) else 0.0)
        gap = nlo - hi
        if gap > best:
            best, best_mid = gap, hi + gap / 2
    return float(_wrap(best_mid))


def _reverse_loop(loop):
    return [(cid, not fwd) for cid, fwd in reversed(loop)]


class _Frame:
    def __init__(self, o, d, x):
        self.o = np.asarray(o, dtype=np.float64)
        self.d = unit(np.asarray(d, dtype=np.float64))
        x = np.asarray(x, dtype=np.float64)
        self.x = unit(x - (x @ self.d) * self.d)
        self.y = np.cross(self.d, self.x)

    def angle(self, P):
        rel = np.atleast_2d(P) - self.o
        return np.arctan2(rel @ self.y, rel @ self.x)

    def rotated(self, a):
        return _Frame(self.o, self.d, np.cos(a) * self.x + np.sin(a) * self.y)

    def at_angle(self, p, a):
        """Rotate point p about the axis so that its angle is exactly a
        (it stays on any surface of revolution about this axis)."""
        rel = np.asarray(p, dtype=np.float64) - self.o
        h = rel @ self.d
        rad = rel - h * self.d
        rho = float(np.linalg.norm(rad))
        return self.o + h * self.d + rho * (np.cos(a) * self.x + np.sin(a) * self.y)


class _SurfAdapter:
    """Gives the base assembler a distance() / normal for any region."""

    def __init__(self, reg):
        self.reg = reg
        self.kind = reg.kind
        if reg.kind == "plane":
            self.origin = reg.prim.origin
            self.normal = reg.prim.n * reg.sense

    def distance(self, P):
        return self.reg.prim.distance(np.asarray(P))


def _polyline_distance(S, P):
    """Max distance from sample points S to the polyline P."""
    A = P[:-1]
    B = P[1:]
    AB = B - A
    L2 = np.maximum((AB * AB).sum(1), 1e-30)
    best = np.full(len(S), np.inf)
    for i0 in range(0, len(A), 256):
        a = A[i0:i0 + 256]
        ab = AB[i0:i0 + 256]
        l2 = L2[i0:i0 + 256]
        t = np.clip(((S[:, None, :] - a[None]) * ab[None]).sum(2) / l2[None], 0, 1)
        proj = a[None] + t[..., None] * ab[None]
        d = np.linalg.norm(S[:, None, :] - proj, axis=2).min(1)
        best = np.minimum(best, d)
    return float(best.max())


def _polyline_arc_positions(S, P):
    """Arc-length position along polyline P of each sample's nearest point."""
    A = P[:-1]
    AB = P[1:] - A
    L2 = np.maximum((AB * AB).sum(1), 1e-30)
    seg_len = np.sqrt(L2)
    cum = np.r_[0.0, np.cumsum(seg_len)]
    t = np.clip(((S[:, None, :] - A[None]) * AB[None]).sum(2) / L2[None], 0, 1)
    proj = A[None] + t[..., None] * AB[None]
    d = np.linalg.norm(S[:, None, :] - proj, axis=2)
    i = np.argmin(d, axis=1)
    return cum[i] + t[np.arange(len(S)), i] * seg_len[i], cum[-1]


def _monotonic_along(S, P, slack):
    """True if samples S advance along polyline P without going backwards
    (an overshoot that doubles back along the polyline is invisible to a
    plain distance check but breaks faces on periodic surfaces)."""
    if len(P) < 3 or len(S) < 4:
        return True
    pos, total = _polyline_arc_positions(S[1:-1], P)
    return bool((np.diff(pos) >= -slack).all())


def _sample_curve(curve, n):
    a, b = curve.FirstParameter(), curve.LastParameter()
    out = np.empty((n, 3))
    for i, t in enumerate(np.linspace(a, b, n)):
        p = curve.Value(t)
        out[i] = (p.X(), p.Y(), p.Z())
    return out


def _inside_polygon(Q, poly):
    """Which of the 2D points Q lie inside the closed polygon poly (crossing number)."""
    A, B = poly, np.roll(poly, -1, axis=0)
    y = Q[:, 1][:, None]
    between = (A[:, 1] > y) != (B[:, 1] > y)
    dy = B[:, 1] - A[:, 1]
    dy = np.where(np.abs(dy) < 1e-300, 1e-300, dy)
    at = A[:, 0] + (y - A[:, 1]) / dy * (B[:, 0] - A[:, 0])
    return ((Q[:, 0][:, None] < at) & between).sum(1) % 2 == 1


def _polyline_folds(P):
    """Whether a 2D path crosses or doubles back over itself (all pairs: such paths are short)."""
    def side(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    n = len(P) - 1
    for i in range(n):
        a, b = P[i], P[i + 1]
        # (back along the segment before)
        if i and np.dot(a - P[i - 1], b - a) < 0 and abs(side(P[i - 1], a, b)) <= 1e-9 * max(np.dot(b - a, b - a), 1e-30):
            return True
        for j in range(i + 2, n):
            c, d = P[j], P[j + 1]
            if side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0:
                return True
    return False


class _ChainRuler:
    """How far points are from a long chain, and how far along it, at a cost that grows with the chain and not with its
    square: the nearest of a set of markers along the chain, then the segments round that marker. A long segment gets more
    markers, as many as its length needs at the chain's own average spacing, so a point near it finds it and not a closer corner
    of the next turn of a helix."""

    def __init__(self, P):
        from scipy.spatial import cKDTree

        self.P = P
        self.AB = np.diff(P, axis=0)
        length = np.linalg.norm(self.AB, axis=1)
        self.L2 = np.maximum(length * length, 1e-30)
        self.cum = np.r_[0.0, np.cumsum(length)]
        step = self.cum[-1] / (4.0 * len(length))
        per = np.maximum(1, np.ceil(length / max(step, 1e-30)).astype(np.int64))
        self.owner = np.repeat(np.arange(len(length)), per)
        at = (np.arange(len(self.owner)) - np.repeat(np.r_[0, np.cumsum(per)[:-1]], per) + 0.5) / np.repeat(per, per)
        self.tree = cKDTree(P[self.owner] + at[:, None] * self.AB[self.owner])

    def place(self, Q):
        """(distance to the chain, position along it) of each point."""
        _, near = self.tree.query(Q, workers=-1)
        near = self.owner[near]
        best, where = None, None
        for shift in (-1, 0, 1):
            i = np.clip(near + shift, 0, len(self.AB) - 1)
            t = np.clip(((Q - self.P[i]) * self.AB[i]).sum(axis=1) / self.L2[i], 0.0, 1.0)
            d = np.linalg.norm(Q - (self.P[i] + t[:, None] * self.AB[i]), axis=1)
            pos = self.cum[i] + t * (self.cum[i + 1] - self.cum[i])
            if best is None:
                best, where = d, pos
            else:
                closer = d < best
                best, where = np.where(closer, d, best), np.where(closer, pos, where)
        return best, where


def _interpolated(Q, closed):
    """A cubic through these points (periodic for a closed chain), or None."""
    from OCP.GeomAPI import GeomAPI_Interpolate
    from OCP.collections import HArray1_gp_Pnt

    pts = Q[:-1] if closed else Q
    h = HArray1_gp_Pnt(1, len(pts))
    for i, p in enumerate(pts):
        h.SetValue(i + 1, _pnt(p))
    try:
        it = GeomAPI_Interpolate(h, bool(closed), 1e-9)
        it.Perform()
        return it.Curve() if it.IsDone() else None
    except Exception as fault:
        faults.caught(fault)
        return None


def _fit_long_chain(P, tol, closed):
    """A smooth curve for a chain too long to start from every point: the points it starts from, and more of the chain's own
    wherever the curve strays from the chain by more than ``tol``, either way (a curve near the chain can still skip a notch of
    it), or doubles back along it. So its length never decides: only how far the curve is from the mesh's path does, and a border
    takes as many points as its shape needs. Returns (curve, deviation), or (None, 0.0) if even every point won't do."""
    from OCP.Approx import Approx_ChordLength

    idx = np.unique(np.r_[np.linspace(0, len(P) - 1, CHAIN_START).astype(int), len(P) - 1])
    ruler = _ChainRuler(P)
    slack = 0.25 * tol

    def measure(curve, points):
        S = _sample_curve(curve, max(4 * points, 3 * len(P)))
        ds, pos = ruler.place(S)
        dp, _ = _ChainRuler(S).place(P)
        back = np.nonzero(np.diff(pos[1:-1]) < -slack)[0] + 1
        return ds, pos, dp, back

    if not closed:
        # (the approximation, which takes the fewest poles, while the first points will do)
        Q = P[idx]
        arr = Array1_gp_Pnt(1, len(Q))
        for i, p in enumerate(Q):
            arr.SetValue(i + 1, _pnt(p))
        try:
            ap = GeomAPI_PointsToBSpline(arr, Approx_ChordLength, 3, 3, GeomAbs_C2, max(tol * 0.25, 1e-7))
            if ap.IsDone():
                curve = ap.Curve()
                ds, _, dp, back = measure(curve, len(Q))
                if max(ds.max(), dp.max()) <= tol and not len(back):
                    return curve, float(max(ds.max(), dp.max()))
        except Exception as fault:
            faults.caught(fault)
    # (each round halves the spans that stray, so the rounds grow with the log of the chain's length)
    for _ in range(int(np.ceil(np.log2(len(P)))) + 2):
        curve = _interpolated(P[idx], closed)
        if curve is None:
            return None, 0.0
        ds, pos, dp, back = measure(curve, len(idx))
        gap = float(max(ds.max(), dp.max()))
        if gap <= tol and not len(back):
            return curve, gap
        corners = ruler.cum[idx]
        spans = np.r_[np.searchsorted(corners, pos[ds > tol]) - 1, np.searchsorted(corners, pos[back]) - 1,
                      np.searchsorted(idx, np.nonzero(dp > tol)[0]) - 1]
        spans = np.unique(np.clip(spans, 0, len(idx) - 2))
        wide = spans[idx[spans + 1] - idx[spans] >= 2]
        if not len(wide):
            return None, 0.0
        idx = np.union1d(idx, (idx[wide] + idx[wide + 1]) // 2)
    return None, 0.0


def _through_every_point(P):
    """One edge of straight pieces along the chain, every point of it. It can't stray: it is the mesh's path."""
    from OCP.Geom import Geom_BSplineCurve
    from OCP.collections import Array1_double, Array1_int

    n = len(P)
    poles = Array1_gp_Pnt(1, n)
    knots = Array1_double(1, n)
    mults = Array1_int(1, n)
    tpar = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    for i in range(n):
        poles.SetValue(i + 1, _pnt(P[i]))
        knots.SetValue(i + 1, float(tpar[i]))
        mults.SetValue(i + 1, 2 if i in (0, n - 1) else 1)
    try:
        return Geom_BSplineCurve(poles, knots, mults, 1), 0.0
    except Exception as fault:
        faults.caught(fault)
        return None, 0.0


def fit_chain_curve(P, tol):
    """Best smooth curve through a chain of points: chord-length cubic
    approximation, then cubic interpolation (periodic for closed chains),
    then an exact linear B-spline. Candidates must stay within ``tol`` of
    the polyline and advance monotonically along it.
    Returns (curve, deviation)."""
    from OCP.Approx import Approx_ChordLength

    P = np.asarray(P, dtype=np.float64)
    keep = np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-9]
    P = P[keep]
    if len(P) < 2:
        return None, 0.0
    closed = len(P) > 3 and np.linalg.norm(P[0] - P[-1]) < 1e-9
    if len(P) > CHAIN_START:
        curve, dev = _fit_long_chain(P, tol, closed)
        return (curve, dev) if curve is not None else _through_every_point(P)
    Q = P
    nsamp = max(40, 4 * len(Q))
    slack = 0.25 * tol
    cands = []
    arr = Array1_gp_Pnt(1, len(Q))
    for i, p in enumerate(Q):
        arr.SetValue(i + 1, _pnt(p))
    if closed and len(Q) >= 4:
        curve = _interpolated(Q, True)
        if curve is not None:
            cands.append(curve)
    if len(Q) >= 3 and not closed:
        try:
            ap = GeomAPI_PointsToBSpline(arr, Approx_ChordLength, 3, 3, GeomAbs_C2, max(tol * 0.25, 1e-7))
            if ap.IsDone():
                cands.append(ap.Curve())
        except Exception as fault:
            faults.caught(fault)
        curve = _interpolated(Q, False)
        if curve is not None:
            cands.append(curve)
    for c in cands:
        S = _sample_curve(c, nsamp)
        dev = _polyline_distance(S, P)
        if dev <= tol and _monotonic_along(S, P, slack):
            return c, dev
    return _through_every_point(P)


def _fit_circle_3d(P):
    if len(P) < 3:
        return None
    c = P.mean(0)
    _, s, vt = np.linalg.svd(P - c, full_matrices=False)
    n = vt[2]
    u, v = vt[0], vt[1]
    Q = np.stack([(P - c) @ u, (P - c) @ v], axis=1)
    from .fitting import fit_circle_2d

    fc = fit_circle_2d(Q)
    if fc is None:
        return None
    c2, r = fc
    center = c + c2[0] * u + c2[1] * v
    rel = P - center
    radial = np.linalg.norm(rel - np.outer(rel @ n, n), axis=1)
    err = max(float(np.abs(radial - r).max()), float(np.abs(rel @ n).max()))
    return center, n, r, err


# ----------------------------------------------------------------------------
# Driver
# ----------------------------------------------------------------------------


def segment_shell(shell, tol, report=NULL):
    seg = Segmenter(shell.V, shell.F, shell.topo, tol, report)
    regions = seg.run()
    return seg, regions


def _self_crossing_regions(asm):
    """Region numbers whose constructed face contains a crossing wire (or whose check crashed:
    meshguard.self_crossings, so that a crash fails only that face). With EFF_CHECK_KEEP, a face whose very bytes were
    checked before keeps that answer (each face is checked on its own; one the check died on is always checked again)."""
    from . import meshguard

    rs = list(asm.region_faces)
    if not _CHECK_KEEP:
        found = meshguard.self_crossings([asm.region_faces[r] for r in rs])
        return {r for r, hits in zip(rs, found) if hits}
    keys = _round_keys(asm)
    known = _cache["cross"]
    ask = [r for r in rs if keys[r] not in known]
    _cache["n"]["faces kept as checked for crossing wires"] += len(rs) - len(ask)
    _cache["n"]["faces checked for crossing wires"] += len(ask)
    found = meshguard.self_crossings([asm.region_faces[r] for r in ask])
    out = set()
    for r, hits in zip(ask, found):
        if hits:
            out.add(r)
        if not any(h.died for h in hits):
            known[keys[r]] = bool(hits)
    return out | {r for r in rs if known.get(keys[r])}


def _round_keys(asm):
    """Each face's key (_face_key), as the round's checks found them, or worked out now."""
    keys = getattr(asm, "face_keys", None)
    if keys is None or len(keys) != len(asm.region_faces):
        keys = {r: _face_key(f) for r, f in asm.region_faces.items()}
        if _KEYS_ONCE:
            # (the checks after the validity loop change no face, so the keys made here hold for the rest of the round;
            # efficiency review 3, finding 10)
            asm.face_keys = keys
    return keys


def _join_level_planes(seg, labels, regions):
    """Neighbouring planes facing one way and a hair apart in level are one plane, drawn once: Rak Uni's
    floor came as planes at 4.398 and 4.400 mm. Two parallel planes have no line to meet in, so the
    border between them was a path along the mesh, which crossed the outline, and the crossing
    turned the 1,746 mm2 floor into B-spline cells. (Regions built as flat faces of their own
    triangles stay as they are.)"""
    parent = list(range(len(regions)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    nb = seg.nb.reshape(-1)
    a = np.repeat(labels, 3)
    b = np.where(nb >= 0, labels[np.maximum(nb, 0)], -1)
    m = (a != b) & (a >= 0) & (b >= 0)
    pairs = np.unique(np.sort(np.stack([a[m], b[m]], 1), axis=1), axis=0)
    step = LEVEL_STEP * seg.tol
    joined = False
    for x, y in pairs:
        x, y = int(x), int(y)
        rx, ry = regions[x], regions[y]
        if rx.kind != "plane" or ry.kind != "plane" or rx.facet or ry.facet or rx.cut is not None or ry.cut is not None:
            continue
        c = float(rx.prim.n @ ry.prim.n)
        if abs(c) < 1.0 - 1e-9 or c * rx.sense * ry.sense < 0:
            continue
        if abs(float((ry.prim.origin - rx.prim.origin) @ rx.prim.n)) <= step:
            fx, fy = find(x), find(y)
            if fx != fy:
                parent[fy] = fx
                joined = True
    if not joined:
        return labels, regions
    # (on copies: build_cad_shell keeps the labels and regions it passed in, to go back to when a
    # later try is refused. Altered in place, they no longer agreed, and the next demotion left 185
    # triangles of a Raspberry Pi case with no region, which ended CAD faces for the whole part)
    labels = labels.copy()
    regions = [copy.copy(r) for r in regions]
    area = [float(seg.fa[np.asarray(r.faces, dtype=np.int64)].sum()) if len(r.faces) else 0.0 for r in regions]
    groups = {}
    for r in range(len(regions)):
        groups.setdefault(find(r), []).append(r)
    for members in groups.values():
        if len(members) < 2:
            continue
        # (the biggest keeps its plane: the most of the mesh lies on it)
        keep = max(members, key=lambda r: area[r])
        for r in members:
            if r != keep and len(regions[r].faces):
                faces = np.asarray(regions[r].faces, dtype=np.int64)
                labels[faces] = keep
                regions[keep].faces = np.r_[np.asarray(regions[keep].faces, dtype=np.int64), faces]
                regions[r].faces = np.zeros(0, dtype=np.int64)
        # (the step between the levels is its own row of slivers, walls 0.002 mm high, facing sideways:
        # they are the plane too, or it has its own border along both sides of them)
        # (between the levels themselves, as well as near the plane kept: on Rak N the floor kept 4.400,
        # a step down to 4.395 stood past the limit from it, stayed out, and with the floor on both its
        # sides, the outline ran 2.6 mm out along it and straight back, which crosses itself)
        prim = regions[keep].prim
        levels = [float((regions[r].prim.origin - prim.origin) @ prim.n) for r in members]
        low, high = min(levels) - step, max(levels) + step
        for _ in range(4):
            own = np.asarray(regions[keep].faces, dtype=np.int64)
            cand = seg.nb[own].reshape(-1)
            cand = np.unique(cand[cand >= 0])
            cand = cand[labels[cand] != keep]
            if not len(cand):
                break
            T = seg.V[seg.F[cand]].reshape(-1, 3)
            level = ((T - prim.origin) @ prim.n).reshape(-1, 3)
            on = (level.min(1) >= low) & (level.max(1) <= high)
            take = cand[on]
            if not len(take):
                break
            for f in take:
                q = labels[f]
                regions[q].faces = np.asarray(regions[q].faces, dtype=np.int64)
                regions[q].faces = regions[q].faces[regions[q].faces != f]
            labels[take] = keep
            regions[keep].faces = np.r_[np.asarray(regions[keep].faces, dtype=np.int64), take]
    seg.label, seg.regions = labels, regions
    seg._drop_empty()
    # (taking a row of slivers can leave a neighbour in two pieces)
    seg._rebuild_regions(refit=False, merge=False)
    return seg.label, seg.regions


def _small_neighbours_crossing(seg, asm, r):
    """The small regions beside a border of region r that crosses another, which go to freeform in
    its place. Main plate's whole wall of 358 mm2 (the designer's one cylinder) was cut into
    B-spline cells, which no CAD program edits as a wall, for a crossing at one corner beside a
    face of 1.6 mm2 fitted a little wrong; those cells' edges were the worst of the file."""
    from . import meshguard

    face = asm.region_faces[r]
    area = float(seg.fa[np.asarray(asm.regions[r].faces, dtype=np.int64)].sum())
    out = set()
    for hit in meshguard.self_crossings([face])[0]:
        # (a check that died names no edges: nothing to hand on)
        named = [e for e in (hit.e1, hit.e2) if e is not None]
        for c in asm.rg.chains:
            if not c.edges or r not in (c.left, c.right):
                continue
            if any(x.IsSame(e) for x in c.edges for e in named):
                q = c.right if c.left == r else c.left
                if q < 0 or q == r:
                    continue
                o = asm.regions[q]
                if o.kind != "freeform" and float(seg.fa[np.asarray(o.faces, dtype=np.int64)].sum()) <= SMALL_BESIDE * area:
                    out.add(q)
    return out


_TWO_RINGS = _os.environ.get("DESIGN_TWO_RINGS") == "1"     # design-intent switch (patch 102)
RING_MM = 0.002         # mm: corners this near one height along the axis are one row
CIRCLE_MM = 2e-4        # mm: and this near one circle are on it: a designer's circle, exported, holds its corners to the
                        # export's precision (heatsink's, 063's, the Pi case's: 0.0000); allen's 0.0023 is a spline wall
TWO_RINGS_OFF = 0.01    # mm: the round surface must stand at least this far (RMS) from its triangles' middles
TWO_RINGS_WINS = 0.5    # and the straight one at most this share as far (measured 0.00-0.18 where straight, 0.95-1.27 round)


def _straight_where_two_rows(seg, regions, report=NULL):
    """Each region of a locked torus or sphere whose corners lie on two rows only: the cylinder or cone through them,
    when its triangles lie on that (see patch 102). Changes the regions' surfaces in place."""
    n = 0
    for reg in regions:
        prim = reg.prim
        if not getattr(prim, "locked", False) or prim.kind not in ("torus", "sphere") or len(reg.faces) < 2:
            continue
        faces = np.asarray(reg.faces, dtype=np.int64)
        d = prim.d if prim.kind == "torus" else getattr(prim, "axis", None)
        if d is None:
            # (a sphere found without an axis: the plane of its fullest row of corners is square to it; the rows' test
            # below checks it. Not the direction they vary least: the Pi case's countersinks are half rings, and that
            # leans 14 degrees off)
            d = _row_axis(seg.V[np.unique(seg.F[faces])])
            if d is None:
                continue
        new = _straight_through_rows(prim, np.asarray(d, float), seg.V[seg.F[faces]])
        if new is None:
            continue
        new.locked = True
        reg.prim = new
        reg.sense = seg.sense_of(new, faces)
        n += 1
    if n:
        report.log(f"{n} sphere(s) or torus(es) whose corners lie on two rows only are the cylinder or cone through "
                   "them, which their triangles lie on")


ROW_TRIES = 200         # planes through three corners tried for a row's plane (_row_axis)


def _row_axis(P):
    """The normal of the plane holding the most of the corners P (to RING_MM), from planes through three of them; None if
    no plane holds more than three. Seeded, so the same corners give the same axis."""
    if len(P) < 4:
        return None
    rng = np.random.default_rng(0)
    best, axis = 3, None
    for _ in range(ROW_TRIES):
        i = rng.choice(len(P), 3, replace=False)
        n = np.cross(P[i[1]] - P[i[0]], P[i[2]] - P[i[0]])
        L = float(np.linalg.norm(n))
        if L < 1e-12:
            continue
        n = n / L
        k = int((np.abs((P - P[i[0]]) @ n) <= RING_MM).sum())
        if k > best:
            best, axis = k, n
    return axis


def _straight_through_rows(prim, d, T):
    """The cylinder or cone through the two rows of corners of the triangles T (n, 3, xyz) of a sphere or torus, or None
    (more rows, rows that aren't circles round the axis nor one circle along it, or triangles that don't say so)."""
    d = d / float(np.linalg.norm(d))
    c = prim.c
    P = T.reshape(-1, 3) - c
    h = P @ d
    lo, hi = float(h.min()), float(h.max())
    if hi - lo <= RING_MM:
        return None
    low, high = np.abs(h - lo) <= RING_MM, np.abs(h - hi) <= RING_MM
    if not (low | high).all():
        return None
    rad = P - np.outer(h, d)
    rho = np.linalg.norm(rad, axis=1)
    if float(np.ptp(rho[low])) <= CIRCLE_MM and float(np.ptp(rho[high])) <= CIRCLE_MM:
        r0, r1 = float(rho[low].mean()), float(rho[high].mean())
        if abs(r1 - r0) <= CIRCLE_MM:
            straight = Cylinder(c, d, 0.5 * (r0 + r1))
        else:
            k = (r1 - r0) / (hi - lo)
            z = lo - r0 / k                         # the apex, where the profile reaches the axis
            straight = Cone(c + z * d, d if k > 0 else -d, float(np.arctan(abs(k))))
    else:
        e1, e2 = perp_basis(d)
        got = fit_circle_2d(np.column_stack([P @ e1, P @ e2]), refine=True)
        if got is None:
            return None
        (cx, cy), rr = got
        if float(np.abs(np.hypot(P @ e1 - cx, P @ e2 - cy) - rr).max()) > CIRCLE_MM:
            return None
        straight = Cylinder(c + cx * e1 + cy * e2, d, rr)
    if straight.kind == "cylinder":
        # (third form: on the designers' grid as merged._round_radii's near tier does, which these surfaces, made after
        # it, miss: heatsink's came out 3.75000004 and 4.49999996 from its corners, and the designer drew 3.75 and 4.5)
        grid = float(_os.environ.get("DESIGN_ROUND_GRID", "0.001"))
        g = round(straight.r / grid) * grid
        if g > 0 and abs(g - straight.r) <= float(_os.environ.get("DESIGN_ROUND_NEAR", "1e-5")):
            straight.r = g
    C = T.mean(axis=1)
    on_round = float(np.sqrt(np.mean(np.asarray(prim.distance(C)) ** 2)))
    on_straight = float(np.sqrt(np.mean(np.asarray(straight.distance(C)) ** 2)))
    if on_round < TWO_RINGS_OFF or on_straight > TWO_RINGS_WINS * on_round:
        return None
    return straight


_CLAIM_OPEN = _os.environ.get("DESIGN_CLAIM_OPEN") == "1"     # design-intent switch (patch 119), see Segmenter.run
_SPAN_SINGLE = _os.environ.get("DESIGN_SPAN_SINGLE") == "1"   # design-intent switch (patch 118), see Segmenter.face_error
_PIPE_HOLD = _os.environ.get("DESIGN_PIPE_HOLD") == "1"       # design-intent switch: a fillet group one member's surface holds goes to it, no pipe (_find_fillets)
_CHORD_STRIP = _os.environ.get("DESIGN_CHORD_STRIP") == "1"   # design-intent switch: a flat strip across which the mesh states the round is its chord (_chord_strip)
# STRIP_RINGS is reach only: whether a strip is a chord rests on the flank-width test (STRIP_SPAN_RATIO), not on how far
# the search goes. Measured 2026-11-25 (bundle6 gate): 2 rings cover every pass that changed a result (00003044 at rings
# 1-2, 00002958 at ring 1); ring 3 found more strips (6,814 passes) but changed no gate result. Kept at 3 as gated.
STRIP_RINGS = 3         # rings of triangles round a flat strip searched for corners that state the round across it
STRIP_SPAN_RATIO = 2.0  # a chord strip spans at most this many times the widest of the round's facets beside it
STRIP_FLANK_COS = 0.866 # cosine: a facet beside the strip counts as the round's if it faces as the round does within 30 degrees
_STRIP_LOG = _os.environ.get("MM_S2C_STRIP_LOG") == "1"   # print each strip _chord_strip passes, with the ring and reach (diagnostic only)
_QUADFACE = _os.environ.get("DESIGN_QUADFACE") == "1"   # design-intent switch: a four-sided smooth area as one face (quadface.py)
_PATCH_SEEDS = _os.environ.get("DESIGN_PATCH_SEEDS") == "1"   # design-intent switch: seeds inside our freeform patches, asked at the exact limit first (stated.patch_seeds)
_STATED_ONLY = _os.environ.get("DESIGN_STATED_ONLY") == "1"   # design-intent switch: simple surfaces must hold their corners to the mesh's exact limit (stated.py)
_CLAIM_POOL = _os.environ.get("DESIGN_CLAIM_POOL", "1") == "1"     # (patch 106, speed only, the same output) on unless set to 0
CLAIM_POOL_SEEDS = 300  # open seeds at the claim's start from which its solves go to the worker processes too
CLAIM_WINDOW = 32       # seeds solved ahead over which the share of good answers is judged
CLAIM_GOOD = 0.9        # at least this share good: solve further ahead (by a quarter of the workers)
CLAIM_POOR = 0.7        # under this share: less far
CLAIM_REACH_MAX = 4     # seeds ahead at most, per worker
_REACH_JOBS = _os.environ.get("EFF_REACH_JOBS", "1") == "1"   # (profile surfaces 11-25) the seeds-ahead reach counts jobs sent, not places: on obj_2_REAR's second claim 3,406 of 4,779 places were taken by earlier seeds, so 64 places held about 18 jobs and the workers idled at 46%
REACH_POSITIONS = 8     # with EFF_REACH_JOBS: places ahead at most, per seed of reach (how old a guess may be)
# (what a worker's copy of the segmenter goes without: the regions, report and topology aren't read by the solves, and
# the trace's and debug's leftovers aren't needed)
_CLAIM_NOT_SHARED = ("report", "regions", "topo", "label", "_spec", "_reads", "_trace_tree", "_trace_on", "_open_too",
                     "_dbg_flat", "_dbg_comp", "_gs_cover", "_gs_wide", "_strip_memo")


def _claim_job(key, done, n, faces):
    """In a worker: the strict claim's solves for one seed (Segmenter._claim_pass), with the triangles labelled as
    `done` says (packed bits of n). Returns (its open triangles, (neighbourhood, hypotheses) or None, the triangles
    whose labels the solves read)."""
    from mms2c import workers
    seg = workers.load(key)
    seg.report = NULL         # (the real one, with its stream, stays in the main process)
    # (the solves only ask whether a triangle is labelled: label < 0)
    seg.label = np.where(np.unpackbits(done, count=n).astype(bool), 0, -1).astype(np.int64)
    seg._strict = True
    seg._reads = reads = [faces]
    f = faces[seg.label[faces] < 0]
    try:
        res = seg._claim_solves(f) if f.size else None
    finally:
        seg._reads = None
    return f, res, np.unique(np.concatenate(reads))


_SEEDS_AHEAD = _os.environ.get("EFF_SEEDS_AHEAD", "1") == "1"    # efficiency group B (speed only, the same output), see Segmenter._seeds_ahead
_SEEDS_LOG = _os.environ.get("EFF_SEEDS_LOG") == "1"        # log each seed loop's seconds and what the answers ahead came to
_SEG_HASH = _os.environ.get("EFF_SEG_HASH") == "1"          # log a fingerprint of the segmentation after each seed loop
SEEDS_AHEAD_MIN = 64    # open seeds from which a loop's seeds are solved ahead when the workers are up (CLAIM_POOL_SEEDS when not)
SEEDS_AHEAD_TRIES = 3   # times a seed is sent out again after its answer was seen to rest on a wrong guess
SEEDS_AHEAD_SERVE = 0.02    # s: while a turn's own answer is waited for, the workers are looked after this often
# (what a worker's copy of the segmenter goes without; the strip hypotheses need the topology)
_SEEDS_NOT_SHARED = ("report", "regions", "label", "_spec", "_reads", "_trace_tree", "_trace_on", "_open_too", "_dbg_flat", "_corner_memo", "claim_dry",
                     "_dbg_comp", "_gs_cover", "_gs_wide", "_axes", "_axes_n", "_seeds_key", "_near_read", "_strip_memo")


def _bits(packed, at):
    """The bits of np.packbits' output at these places, as booleans."""
    return ((packed[at >> 3] >> (7 - (at & 7))) & 1).astype(bool)


def _same_axes(x, y):
    """Whether two lists of Segmenter._axes_near are the same axes at the same distances."""
    x, y = x or [], y or []
    return len(x) == len(y) and all(p[0] == q[0] and np.array_equal(p[1], q[1]) and np.array_equal(p[2], q[2])
                                    for p, q in zip(x, y))


def _seed_job(key, n, done, opn, axes, tris, allow_defer, strict):
    """In a worker: Segmenter._decide_seed for one seed (see _seeds_ahead), with the triangles taken as `done` says
    and open to a surface as `opn` says (packed bits of n; opn None without patch 119's open patches), and these known
    axes. Returns (the seed's open triangles, the decision or None, the triangles whose labels it read, the axes near
    the seed it tried, seconds). With no open triangles the decision is None and nothing was read but the seed."""
    from mms2c import workers
    t0 = _time.perf_counter()
    seg = workers.load(key)
    seg.report = NULL         # (the real one, with its stream, stays in the main process)
    # (the solves only ask whether a triangle is taken: label < 0)
    if _SEED_LIGHT:
        # (one byte a triangle, 0 taken and -1 open, made in one pass: the solves ask only label < 0. It was eight
        # bytes a triangle through three passes, for every job: third efficiency review, finding 12)
        seg.label = np.unpackbits(done, count=n).view(np.int8) - np.int8(1)
    else:
        seg.label = np.where(np.unpackbits(done, count=n).astype(bool), 0, -1).astype(np.int64)
    if opn is None:
        seg.__dict__.pop("_open_too", None)
    else:
        seg._open_too = np.unpackbits(opn, count=n).view(bool) if _SEED_LIGHT else np.unpackbits(opn, count=n).astype(bool)
    seg._strict = strict
    seg._gathering = False
    seg.__dict__.pop("_spec", None)
    seg._axes, seg._axes_n = (axes or []), len(seg.regions)
    seg._near_read = None
    seg._reads = reads = [tris]
    f = tris[seg.label[tris] < 0]
    try:
        res = seg._decide_seed(f, allow_defer) if f.size else None
    finally:
        seg._reads = None
    return f, res, np.unique(np.concatenate(reads)), seg._near_read, _time.perf_counter() - t0


_NO_SAME_RETRY = _os.environ.get("DESIGN_NO_SAME_RETRY") == "1"     # design-intent switch (patch 107)


def _cell_key(seg, labels, regions, r):
    """What a region's face is built from, as far as a rebuild can tell: its triangles, and its neighbours' triangles
    and kinds (patch 107)."""
    f = np.asarray(regions[r].faces, dtype=np.int64)
    nb = seg.nb[f].reshape(-1)
    nb = np.unique(labels[nb[nb >= 0]])
    nb = [int(n) for n in nb if 0 <= n < len(regions) and n != r]
    return (frozenset(f.tolist()),
            frozenset((frozenset(np.asarray(regions[n].faces, dtype=np.int64).tolist()), regions[n].kind) for n in nb))


_CORNER_JOIN = _os.environ.get("DESIGN_CORNER_JOIN") == "1"     # design-intent switch (patch 111)
_CORNER_NOFOLD = _os.environ.get("DESIGN_CORNER_NOFOLD") == "1"     # design-intent switch (patch 110)


def build_cad_shell(shell, tol, report=NULL, max_rounds=6, fit_rounds=3, detail=0.6, seg=None, tidy=True, tidied=None):
    """Segment + build. Analytic faces that cannot be built validly, or that
    don't follow the mesh (checked in the first ``fit_rounds`` rounds), are
    replaced by fitted freeform (B-spline) faces and the shell is rebuilt;
    freeform faces that fail are split into smaller cells. The later rounds
    only clean up faces that are still invalid (often tiny slivers left by
    the splitting, which go to a neighbouring face)."""
    from OCP.BRepCheck import BRepCheck_Analyzer

    from .fidelity import face_blown_up

    if seg is None or abs(seg.tol - tol) > 1e-12 * max(1.0, tol):
        seg = Segmenter(shell.V, shell.F, shell.topo, tol, report)
        seg.detail = detail
        regions = seg.run()
    else:
        regions = seg.regions
    if _TWO_RINGS:
        _straight_where_two_rows(seg, regions, report)
    labels = seg.label.copy()
    replaced = 0
    inaccurate = 0
    crossed_this_round = False
    fit_instead = set()  # borders (first and last vertex) fitted to the mesh, as exact arcs they crossed at a cusp
    curve_instead = set()  # of those, the ones that still crossed as fitted circles: drawn through their own points
    worked_out = {}     # what each border between two surfaces came to, for the later rounds (_exact_chain_edge)
    kept_faces = _FaceStore() if _FACE_REUSE else None      # (EFF_FACE_REUSE: the last build's faces, as built)
    from . import faultlog as _fl
    _fl.build_begin(0, len(shell.F), tol)
    _cache_clear()      # (what the rounds keep from one build to the next: _face_key)

    def _trace_tiny(stage, labels, regions):
        # (measurement, DESIGN_TRACE_BUILD: the regions of one or two triangles after each step before the assembly)
        if _os.environ.get("DESIGN_TRACE_BUILD") != "1":
            return
        small = [(i, type(r.prim).__name__, len(r.faces), np.round(seg.V[seg.F[np.asarray(r.faces)]].mean((0, 1)), 3).tolist())
                 for i, r in enumerate(regions) if len(r.faces) <= 2]
        print(f"BUILDTRACE {stage}: {len(regions)} regions; {len(small)} of 1-2 triangles: {small}", flush=True)

    def build(labels, regions):
        _trace_tiny("start", labels, regions)
        # (first, so a plane joined here is cut where it pinches, and the pieces of one cut keep one surface)
        if EXACT_EDGES:
            # (tidied, if given, is told when this changed a surface; tidy=False: see pipeline, _attempt_untidied)
            if tidy and _os.environ.get("DESIGN_NO_TIDY") != "1":     # measurement switch, experiment E1 (2026-11-11), not for merging
                before = [r.prim for r in regions]
                regularise(seg, labels, regions)
                if tidied is not None and any(a is not r.prim for a, r in zip(before, regions)):
                    tidied.append(True)
            labels, regions = _join_level_planes(seg, labels, regions)
            _trace_tiny("after regularise and level planes", labels, regions)
        if _os.environ.get("DESIGN_PINCH_CENSUS") == "1":
            _pinch_census(seg, labels, regions)
        if _SLIVERS_FIRST:
            # (profile surfaces, DESIGN_SLIVERS_FIRST) slivers and fragments go to their neighbours before the first pinch
            # split as well as after it: a one-triangle sliver can be all that makes a region pinch, and the split then
            # cuts a single triangle off that nothing holds (00002341: a rim plane of one triangle pinched a half-turn
            # revolution, the split cut one swept triangle off, the plane was absorbed after, and the triangle's face
            # failed as a sliver; faults/00002341_sweep_rim_scrap)
            seg.label, seg.regions = labels, regions
            seg._flat_slivers_to_long_edge()
            seg._absorb_isolated_fragments()
            seg._absorb_folded_islands()
            labels, regions = seg.label, seg.regions
            _trace_tiny("after the slivers first", labels, regions)
        labels, regions = split_pinched_regions(seg, labels, regions)
        _trace_tiny("after the pinch split", labels, regions)
        if TURN_SPLIT:
            labels, regions = split_turns(seg, labels, regions)
            _trace_tiny("after the turn split", labels, regions)
        # single triangles cut off from their region (every neighbour in
        # another) make a face OpenCASCADE can't build: they join a
        # neighbour (the ring of a printed mount came out as slivers
        # without this)
        seg.label, seg.regions = labels, regions
        seg._flat_slivers_to_long_edge()
        seg._absorb_isolated_fragments()
        seg._absorb_folded_islands()
        labels, regions = seg.label, seg.regions
        _trace_tiny("after slivers and fragments", labels, regions)
        # those slivers can have been all that joined a region's two fans round a vertex, so
        # the pinch only shows now (Rak Uni: a hole tangent to the wall, whose 0.002 mm step
        # of slivers belonged to the floor; given to the wall, they left the floor's outline
        # and the hole's meeting at one vertex, and the file read back with crossing wires)
        for _ in range(PINCH_AGAIN):
            labels2, regions2 = split_pinched_regions(seg, labels, regions)
            if len(regions2) == len(regions):
                break
            seg.label, seg.regions = labels2, regions2
            seg._flat_slivers_to_long_edge()
            seg._absorb_isolated_fragments()
            seg._absorb_folded_islands()
            labels, regions = seg.label, seg.regions
        _trace_tiny("to the assembly", labels, regions)
        rg = RegionGraph(shell.V, shell.F, labels, shell.topo)
        asm = CADAssembler(shell.V, rg, regions, tol, report)
        asm.worked_out = worked_out
        asm.reuse = kept_faces
        asm.fit_instead = fit_instead
        asm.curve_instead = curve_instead
        _t = _tick()
        faces = asm.build(lambda f: report.progress(0.6 + 0.35 * f))
        _t = _tick("s build", _t, len(faces))
        if kept_faces is not None:
            kept_faces.capture(asm, faces)
            _t = _tick("s faces kept for the next build", _t)
        _settle_tolerances(asm.shell_from_faces(faces), tol)
        _t = _tick("s settle", _t)
        bad = set(r for r, _ in asm.failed_regions)
        keys, settled = {}, False
        for r, f in asm.region_faces.items():
            # (EFF_CHECK_KEEP: a face with these very bytes was found valid and sound before: both checks are pure
            # functions of the face, and the rounds bring most faces back unchanged)
            if _CHECK_KEEP:
                keys[r] = key = _face_key(f)
                if key in _cache["sound"]:
                    _cache["n"]["faces kept as checked valid"] += 1
                    continue
                _cache["n"]["faces checked for validity"] += 1
            valid = BRepCheck_Analyzer(f).IsValid()
            if not valid:
                # an edge can be left with no tolerance at all (a scanned
                # plate's counterbore circle: both its faces were invalid
                # only because of it); settling the face's own tolerances
                # once more fixes that, instead of replacing the face
                _settle_tolerances(f, tol)
                settled = True
            # (a face whose surface blew up passes the validity check)
            if not BRepCheck_Analyzer(f).IsValid() or face_blown_up(f):
                bad.add(r)
            elif _CHECK_KEEP and valid:
                _cache["sound"].add(keys[r])
        # (the faces' keys for the checks that follow in this round, which change no face; a face settled above can
        # have changed its neighbours through their shared edges, so then none is kept)
        asm.face_keys = keys if _CHECK_KEEP and not settled else None
        # a face can be valid here and broken in the saved STEP file read
        # back (a STEP file keeps no edge tolerances: an edge saved with 0.1
        # reads back with 1e-7): such faces are built again like broken ones
        # (a straightened border left one on the owner's mount, and the
        # whole mount fell back to smooth surfaces)
        _t = _tick("s face checks", _t)
        broken = _broken_when_saved(asm) - bad
        _t = _tick("s read-back", _t)
        # (once for each such cusp, up to CUSP_ROUNDS, before the face is given up)
        cusps = {c for r in broken for c in _cusp_crossing(asm, r)}
        fresh = cusps - fit_instead
        again = (cusps & fit_instead) - curve_instead
        if not fresh and again and len(curve_instead) < 2 * CUSP_ROUNDS and _os.environ.get("DESIGN_CUSP_CURVE", "1") == "1":
            curve_instead.update(again)
            report.log(f"{len(again)} border(s) still crossing at a cusp are drawn through their own points")
            return build(labels, regions)
        if fresh and len(fit_instead) < 2 * CUSP_ROUNDS:
            fit_instead.update(fresh)
            report.log(f"{len(fresh)} exact edges crossing at a cusp are fitted to the mesh instead")
            return build(labels, regions)
        if broken:
            report.log(f"{len(broken)} face(s) that would be broken in the saved file are built again")
            bad |= broken
        _failed = {r for r, _ in asm.failed_regions}
        _fl.failures("failed", asm, regions, _failed, seg, tol, reasons=dict(asm.failed_regions))
        _fl.failures("invalid", asm, regions, bad - _failed - broken, seg, tol)
        _fl.failures("broken_saved", asm, regions, broken, seg, tol)
        return labels, regions, asm, faces, bad

    failed_before = set()   # (patch 107) the broken freeform cells fitted again last round, as (triangles, neighbours)
    for rnd in range(max_rounds):
        _fl.phase(f"round {rnd}")
        labels, regions, asm, faces, bad = build(labels, regions)
        # A wire crossing is proof that a face boundary is not representable;
        # before turning that whole face into freeform cells, try a local
        # re-labelling of only the crossing face's border strips.  The trial
        # is retained only when rebuilding proves it removed a crossing and
        # did not add invalid faces.
        crossing = _self_crossing_regions(asm)
        _fl.failures("crossing", asm, regions, crossing, seg, tol)
        if crossing and not crossed_this_round:
            crossed_this_round = True
            old_label, old_regions = seg.label, seg.regions
            seg.label, seg.regions = labels.copy(), list(regions)
            if seg._absorb_self_crossing_strips(crossing):
                _fl.phase(f"trial in round {rnd}: the border strips that made outlines cross given to their neighbours")
                trial_labels, trial_regions, trial_asm, trial_faces, trial_bad = build(seg.label.copy(), seg.regions)
                _fl.phase(f"round {rnd}")
                # Accept if crossings decreased and no *new* faces went invalid.
                # Faces already in bad are going to be replaced anyway, so only
                # newly-invalid faces count against the trial.
                new_bad = trial_bad - bad
                if (len(_self_crossing_regions(trial_asm)) < len(crossing)
                        and not new_bad):
                    labels, regions, asm, faces, bad = trial_labels, trial_regions, trial_asm, trial_faces, trial_bad
                    report.log("Removed border strips that caused a self-crossing CAD wire")
                    _fl.action("its border strips that made its outline cross were given to its neighbours (the trial "
                               "kept: fewer crossings, no new invalid faces)", crossing)
                else:
                    seg.label, seg.regions = old_label, old_regions
            else:
                seg.label, seg.regions = old_label, old_regions
        crossed_this_round = False  # reset for next round
        # (a big surface isn't to pay for a small neighbour's corner: see _small_neighbours_crossing)
        spared = set()
        for r in _self_crossing_regions(asm) & bad:
            small = _small_neighbours_crossing(seg, asm, r)
            if small:
                bad.discard(r)
                bad |= small
                spared.add(r)
        _fl.action("spared: its small neighbours that cross it are rebuilt instead", spared, regions)
        if rnd < min(fit_rounds, max_rounds - 1):
            # valid faces that still don't follow their part of the mesh (a
            # surface that bulges between the mesh's vertices, a face whose
            # edges tear it away from the mesh) are replaced the same way
            # (a face that crosses itself can't be meshed to compare: it gets its chance next round)
            _t = _tick()
            off = _inaccurate_regions(seg, labels, asm, tol, skip=bad | spared) - bad - spared
            _tick("s measured against the mesh", _t)
            _fl.failures("off", asm, regions, off, seg, tol)
            if off:
                report.log(f"{len(off)} surface(s) don't follow the mesh closely enough and are fitted again")
                inaccurate += len(off)
                bad |= off
        else:
            off = set()
        if not bad or rnd == max_rounds - 1:
            break
        replaced += len(bad)
        # a freeform face that still strays from the mesh becomes flat faces
        # (when its triangles are few, and big enough to be faces of their own)
        # (a swept surface that strays becomes freeform patches like any
        # other surface, not flat facets)
        # (a bigger one is cut up and fitted again: flat faces are the last resort, and mount_PETG got 1,159 of them from one surface)
        flat = {r for r in off if r < len(regions) and regions[r].kind == "freeform"
                and not hasattr(regions[r].prim, "motion") and len(regions[r].faces) <= FLAT_FEW
                and _facets_ok(seg, regions[r].faces)}
        # (a pooled surface whose face didn't build, or strayed from the mesh, goes back to the pieces it was made
        # of, which get their own chance: the join was wrong there, however well the surface held the triangles.
        # (2026-11-06: test12's 29 mm torus was a fillet strip of the segmentation's own, not a pooled surface; this rule
        # stands on its own: a join that doesn't build was wrong, and the pieces get their chance)
        back = {r for r in bad - flat if r < len(regions) and regions[r].pooled and _parts_cover(regions[r])}
        if _NO_SAME_RETRY:
            # (a broken freeform cell that is the same triangles among the same neighbours as one broken and split
            # further last round would be fitted into that same cell again and fail again: it gets now what it would
            # get after the last round)
            cells = {r for r in bad - off - flat - back if r < len(regions) and regions[r].kind == "freeform"
                     and not hasattr(regions[r].prim, "motion")}
            keys = {r: _cell_key(seg, labels, regions, r) for r in cells}
            same = {r for r in cells if rnd >= 2 and keys[r] in failed_before}
            failed_before = {k for r, k in keys.items() if r not in same}
            if same:
                report.log(f"{len(same)} face(s) failed again exactly as in the round before (the same triangles among "
                           "the same neighbours), so they are made flat faces of their own triangles now, as they would "
                           "be after the last round, instead of being fitted again")
                _fl.action("failed again unchanged (same triangles, same neighbours): made flat faces of its own "
                           "triangles now, not fitted again", same, regions)
                flat = flat | same
        if back:
            report.log(f"{len(back)} pooled surface(s) didn't build and went back to their pieces")
            _fl.action("sent back to the pieces it was pooled from", back, regions)
            labels, regions = _unpool(labels, regions, back)
            bad, flat = _renumbered(bad, back), _renumbered(flat, back)
        _fl.action("fitted again as freeform cells" + (" (split further)" if rnd > 0 else ""), bad - flat, regions)
        _fl.action("made flat faces of its own triangles", flat, regions)
        labels, regions = _demote(seg, labels, regions, bad - flat, split_more=rnd > 0, facet=flat)
    # Splitting freeform faces can leave slivers too small to be valid faces;
    # those still broken at the end go to a neighbouring face (no new faces
    # are made, so this can't leave new slivers) and the shell is built once more.
    _fl.phase("end: slivers given to their neighbours")
    tiny = {r for r in bad if r < len(regions) and _too_small_for_face(seg, labels, regions[r].faces)}
    if tiny:
        _fl.action("given to neighbouring surfaces (too small for a face of its own)", tiny, regions)
        labels2, regions2 = _demote(seg, labels, regions, tiny)
        labels2, regions2, asm2, faces2, bad2 = build(labels2, regions2)
        if len(bad2) < len(bad):
            labels, regions, asm, faces, bad = labels2, regions2, asm2, faces2, bad2
    # Faces still broken after every round become flat faces made of their own
    # triangles, as stl2curves leaves a patch it can't build faceted (merged engine):
    # one 5-triangle freeform cell, the only invalid face of 356, failed Rak N-USB's
    # whole body, which then went to another method (775 faces instead of 356).
    _fl.phase("end: faces that still fail made flat faces")
    last = {r for r in bad if r < len(regions) and _facets_ok(seg, regions[r].faces)}
    if last:
        _fl.action("made flat faces of its own triangles (it still failed after every round)", last, regions)
        labels2, regions2 = _demote(seg, labels, regions, set(), facet=last)
        labels2, regions2, asm2, faces2, bad2 = build(labels2, regions2)
        # (the new flat faces can break the neighbour they now meet at a corner: on mount_PETG a strip's flat faces left its 9-triangle
        # cylinder invalid instead, one for one, and the whole part stayed invalid)
        for _ in range(LAST_ROUNDS):
            more = {r for r in bad2 if r < len(regions2) and not getattr(regions2[r].prim, "facet", False)
                    and _facets_ok(seg, regions2[r].faces)}
            if not bad2 or len(bad2) < len(bad) or not more:
                break
            labels2, regions2 = _demote(seg, labels2, regions2, set(), facet=more)
            labels2, regions2, asm2, faces2, bad2 = build(labels2, regions2)
        if len(bad2) < len(bad):
            report.log(f"{len(last)} face(s) that still wouldn't build became flat faces of their own triangles")
            labels, regions, asm, faces, bad = labels2, regions2, asm2, faces2, bad2
    # The rounds check each face written out with the others as a loose compound; the
    # saved file holds them as one shell, whose neighbours share each edge's single curve,
    # and that can break faces the compound check passes (and pass ones it flags: on
    # stl2step's test17 the two disagreed both ways). Checked the shell's way during the
    # rounds, faces that later rounds would have mended anyway were rebuilt (test17: 200
    # faces became 225), so it is done once, here: faces still broken that way become
    # flat faces of their own triangles, which follow the mesh exactly (Rak Uni-USB: two
    # freeform faces broke on read-back and the whole merged result was lost).
    only_unmeshable = set()
    _fl.phase("end: checked as one shell, the way it is saved")
    saved = {r for r in _broken_when_saved(asm, shell=True, unmeshable=only_unmeshable) if r < len(regions)}
    _fl.failures("broken_saved", asm, regions, saved, seg, tol)
    # (DESIGN_SAVED_TINY, 2026-11-23) A region too small for a face of its own that breaks only once saved goes to a
    # neighbouring face first, as the in-round slivers above do: rebuilt as itself, a 2-triangle plane of 0.0018 mm2 on
    # pod_body_top-mount came out as a face of no area, and the file's repair then opened the shell
    # (faults/repair_opens_shell).
    if SAVED_TINY:
        # (BRepCheck passes a face of no area, in memory and read back: pod_body_top-mount's 3-triangle plane had an area
        # of -1e-19 mm2 and was called valid by every check of the build; only the saved file's report saw it)
        saved |= _no_area(asm, seg, regions)
    tiny_saved = {r for r in saved if _too_small_for_face(seg, labels, regions[r].faces)} if SAVED_TINY else set()
    if tiny_saved:
        _fl.action("given to neighbouring surfaces (too small for a face of its own, broken once saved)", tiny_saved, regions)
        labels2, regions2 = _demote(seg, labels, regions, tiny_saved)
        labels2, regions2, asm2, faces2, bad2 = build(labels2, regions2)
        only2 = set()
        saved2 = {r for r in _broken_when_saved(asm2, shell=True, unmeshable=only2) if r < len(regions2)}
        saved2 |= _no_area(asm2, seg, regions2)
        if len(saved2) < len(saved) and len(bad2) <= len(bad):
            report.log(f"{len(tiny_saved)} face(s) too small to save on their own went to their neighbours")
            labels, regions, asm, faces, bad = labels2, regions2, asm2, faces2, bad2
            saved, only_unmeshable = saved2, only2
    if saved:
        _fl.action("built again (flat faces of its own triangles where they allow, else a surface)", saved, regions)
        # (a face that is valid but can't be meshed is rebuilt as a surface, never as flat facets:
        # Tuna, 2026-11-01, "no facets, ever"; only invalid faces keep that older last resort)
        flat = {r for r in saved - only_unmeshable if _facets_ok(seg, regions[r].faces)}
        labels2, regions2 = _demote(seg, labels, regions, saved - flat, facet=flat)
        labels2, regions2, asm2, faces2, bad2 = build(labels2, regions2)
        left2 = len(_broken_when_saved(asm2, shell=True)) + (len(_no_area(asm2, seg, regions2)) if SAVED_TINY else 0)
        if left2 < len(saved) and len(bad2) <= len(bad):
            report.log(f"{len(saved)} face(s) that would be broken in the saved file were built again")
            labels, regions, asm, faces, bad = labels2, regions2, asm2, faces2, bad2
    # (DESIGN_SAVED_TINY) The last word: no face of no area is saved. One still left goes to its neighbours, whatever its
    # size, a few times over; each try is kept only if it leaves fewer such faces and no more broken ones.
    for _ in range(3 if SAVED_TINY else 0):
        zero = _no_area(asm, seg, regions)
        if not zero:
            break
        _fl.action("given to neighbouring surfaces (its face has no area)", zero, regions)
        labels2, regions2 = _demote(seg, labels, regions, zero)
        labels2, regions2, asm2, faces2, bad2 = build(labels2, regions2)
        if len(_no_area(asm2, seg, regions2)) < len(zero) and len(bad2) <= len(bad):
            report.log(f"{len(zero)} face(s) with no area went to their neighbours")
            labels, regions, asm, faces, bad = labels2, regions2, asm2, faces2, bad2
        else:
            break
    # A flat face of a region's own triangles can still be broken: its triangles were grouped
    # within FACET_GROUP of its plane, so its corners stand off that plane by up to as much as
    # its edges' tolerance, and the check fails on the tie (Solar Arm Mount: 0.0054 mm against
    # 0.0054, and the whole part was saved faceted). Those regions are built once more with
    # only truly coplanar triangles sharing a face (FACET_FLAT): a lone triangle is exactly flat.
    _fl.phase("end: flat faces split into truly flat pieces")
    strict = {r for r, f in asm.region_faces.items()
              if r < len(regions) and getattr(regions[r].prim, "facet", False)
              and not BRepCheck_Analyzer(f).IsValid()}
    if strict:
        labels2, regions2 = _demote(seg, labels, regions, set(), facet=strict, strict=strict)
        labels2, regions2, asm2, faces2, bad2 = build(labels2, regions2)
        if len(bad2) < len(bad):
            report.log(f"{len(strict)} flat face(s) that still wouldn't build were split into truly flat pieces")
            labels, regions, asm, faces, bad = labels2, regions2, asm2, faces2, bad2
    if replaced:
        report.log(f"{replaced} surface(s) rebuilt as freeform (B-spline) faces")
    bad_faces = [f for f in faces if not BRepCheck_Analyzer(f).IsValid()]
    if bad_faces:
        _fl.phase("end: still invalid, given to the face healer")
        _fl.failures("invalid", asm, regions, {r for r, f in asm.region_faces.items() if not BRepCheck_Analyzer(f).IsValid()},
                     seg, tol)
        # (the area of each face's own triangles, in the order of faces: the repair must
        # not turn a face inside out, see _heal_faces)
        mesh_area = [float(seg.fa[np.asarray(regions[r].faces)].sum()) if r < len(regions) else float("inf")
                     for r in asm.region_faces]
        faces = _heal_faces(asm, faces, bad_faces, tol, report, mesh_area)
    _fl.build_end(labels, regions, asm)
    if _JUDGE_TESS:
        # (the faces' triangles as the rounds' measuring made them, for the judge of this body: fidelity.compare)
        JUDGE_TESS.update(_cache["tess"])
    if _ROUND_LOG:
        from . import regular as _rg
        _cache["n"].update(_rg.STEADY)
        _rg.STEADY.clear()
        report.log("EFF rounds " + ", ".join(f"{k}: {v}" for k, v in sorted(_cache["n"].items())))
    _cache_clear()
    return asm, faces, regions


def _far_on_own_face(faces, reg_of, d, near, rng):
    """Each region's face with the points past ``near`` and those of them to measure: all of them, or past
    TRUE_FACE_POINTS an even random share, so a count of far points stays a fair count. (A point takes under a
    millisecond. Measuring a few of them and letting their worst stand for the rest hid a real dent among the
    mesher's far points: 3 far points among 1,000, in 5 of 5 synthetic trials.)"""
    far = np.nonzero(d > near)[0]
    for r in np.unique(reg_of[far]):
        face = faces.get(int(r))
        if r < 0 or face is None:
            continue
        mine = far[reg_of[far] == r]
        yield face, mine, mine if len(mine) <= TRUE_FACE_POINTS else rng.choice(mine, TRUE_FACE_POINTS, replace=False)


def _stand_for_rest(d, mine, asked, rng):
    if len(asked) < len(mine):
        rest = np.setdiff1d(mine, asked, assume_unique=True)
        d[rest] = rng.choice(d[asked], len(rest))


def _measure_on_own_face(faces, reg_of, P, d, near, rng):
    """Points of a region's triangles found far from the tessellated shape are measured again against
    the region's own true face: OpenCascade's mesher can leave out part of a face that holds them, and the
    gap then is the mesher's, not the face's. Alters d in place."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape

    for face, mine, asked in _far_on_own_face(faces, reg_of, d, near, rng):
        foot = _FootOnFace(face) if _SPAN_SINGLE else None
        for i in asked:
            ds = BRepExtrema_DistShapeShape(BRepBuilderAPI_MakeVertex(_pnt(P[i])).Vertex(), face)
            if ds.IsDone():
                d[i] = float(ds.Value())
            if foot is not None and d[i] > near:
                own = foot.distance(P[i])
                if own is not None and own < d[i]:
                    d[i] = own
        _stand_for_rest(d, mine, asked, rng)


class _FootOnFace:
    """A second opinion on OpenCascade's distance from a point to a face on a plane, cylinder, cone, sphere or torus
    (patch 118): the point's foot on the surface, by the surface's own formula, and the distance to it when the foot
    lies inside the face. BRepExtrema gave 1.59 mm for points 0.12 mm from ABC 00008354's rim torus (R 37, r 1, a full
    turn): one small hole's badly drawn edge had spread the face's parameter bounds over three turns of the tube,
    the surface's own foot points were lost, and the distance to the face's border came back instead. Measured
    against the surface sampled on a grid, the foot point's distance is the right one."""

    def __init__(self, face):
        from OCP.BRep import BRep_Tool
        from OCP.GeomAdaptor import GeomAdaptor_Surface
        from OCP.ShapeAnalysis import ShapeAnalysis_Surface

        self.face = face
        self.surf = BRep_Tool.Surface_s(face)
        self.sas = None
        try:
            if int(GeomAdaptor_Surface(self.surf).GetType()) <= 4:      # plane, cylinder, cone, sphere, torus
                self.sas = ShapeAnalysis_Surface(self.surf)
                self.pu = self.surf.UPeriod() if self.surf.IsUPeriodic() else 0.0
                self.pv = self.surf.VPeriod() if self.surf.IsVPeriodic() else 0.0
        except Exception as fault:
            faults.caught(fault)
            self.sas = None

    def distance(self, p):
        if self.sas is None:
            return None
        from OCP.BRepClass import BRepClass_FaceClassifier
        from OCP.gp import gp_Pnt2d
        from OCP.TopAbs import TopAbs_IN, TopAbs_ON

        try:
            pnt = _pnt(p)
            uv = self.sas.ValueOfUV(pnt, 1e-7)
            for ku in ((0, -1, 1) if self.pu else (0,)):
                for kv in ((0, -1, 1) if self.pv else (0,)):
                    u, v = uv.X() + ku * self.pu, uv.Y() + kv * self.pv
                    if BRepClass_FaceClassifier(self.face, gp_Pnt2d(u, v), 1e-7).State() in (TopAbs_IN, TopAbs_ON):
                        return float(self.surf.Value(u, v).Distance(pnt))
        except Exception as fault:
            faults.caught(fault)
        return None


def _chord_strip(seg, prim, tris, bound=False):
    """Which of these triangles lie in a flat strip that is a chord of the cylinder or cone, not a flat of the design
    (DESIGN_CHORD_STRIP=1). Patch 118 lets a wide chord off only for a triangle flat with no neighbour, as a designed
    flat whose corners lie on a round (a hex socket's side, a flat on a shaft) is flat with neighbours. But along an
    extrusion a coarse round is meshed as whole flat strips: ABC 00003044's slot lips, r 0.762 over 189 degrees, are two
    strips of 90 degree chords whose middles stand 0.223 mm inside the designer's cylinder, which was found and then
    thrown out by the fit check, and each lip became 64 to 112 freeform pieces. What tells such a strip from a designed
    flat is the mesh beside it: where the strip ends, other triangles carry corners on the same round at angles inside
    the strip's span, off its plane (there the round past the strip's end, meshed finer). That alone also passes a flat
    cut into a longer round (known shape shaft_flat_part: a flat over 31 of a shaft's 50 mm, the shaft going on past
    it), so the strip must also be about as wide as the round's own facets beside it (at most STRIP_SPAN_RATIO times
    the widest): a mesher keeps one chord deflection over a face, while a designed flat is many times wider than the
    round's facets (71 degrees between 4 to 9 degree facets on that shaft; 00003044's chords 1.0 to 1.6 times their
    neighbours'). A strip with no facet of the round beside it is no chord. Searched over
    STRIP_RINGS rings of triangles round the strip; a corner counts if it lies on the surface within the mesh's
    tolerance and off the strip's plane by more than it, strictly inside the span (5% of it kept from each edge). The
    strip must face as the round does at its middle (its normal within a quarter of its span of the round's)."""
    tris = np.asarray(tris, dtype=np.int64)
    out = np.zeros(len(tris), dtype=bool)
    sag = np.zeros(len(tris))
    if prim.kind not in ("cylinder", "cone"):
        return (out, sag) if bound else out
    sf = seg.sf_lab
    memo = seg.__dict__.setdefault("_strip_memo", {})
    if "_sf_order" not in seg.__dict__:
        order = np.argsort(sf, kind="stable")
        seg._sf_order = (order, np.r_[0, np.cumsum(np.bincount(sf, minlength=int(sf.max()) + 1))])
    order, starts = seg._sf_order
    d = np.asarray(prim.d, float)
    d = d / np.linalg.norm(d)
    a = np.asarray(getattr(prim, "a", getattr(prim, "apex", None)), float)
    key0 = (prim.kind,) + tuple(np.round(np.r_[d, a, getattr(prim, "r", 0.0), getattr(prim, "alpha", 0.0)], 6))
    u = np.cross(d, [1.0, 0.0, 0.0] if abs(d[0]) < 0.9 else [0.0, 1.0, 0.0])
    u /= np.linalg.norm(u)
    v = np.cross(d, u)
    for g in np.unique(sf[tris]):
        if starts[g + 1] - starts[g] <= 1:
            continue                # (one triangle is no strip: its answer is no chord, nothing to keep)
        key = key0 + (int(g),)
        if key not in memo:
            f = order[starts[g]:starts[g + 1]]
            hit, cap = False, 0.0
            if len(f) > 1:
                own = np.unique(seg.F[f])
                th = lambda P: np.arctan2((P - a) @ v, (P - a) @ u)
                t0 = np.angle(np.exp(1j * th(seg.V[own])).mean())
                rel = lambda P: np.angle(np.exp(1j * (th(P) - t0)))
                ro = rel(seg.V[own])
                lo, hi = float(ro.min()), float(ro.max())
                m = 0.05 * (hi - lo)
                n = seg.fn[f[0]] / np.linalg.norm(seg.fn[f[0]])
                # (a chord faces the way the round does at the middle of its span: a cap or a flat across the axis,
                # whose outline also lies on the round, is no chord of it)
                pn = np.asarray(prim.normal(seg.V[own].mean(0)[None]), float).reshape(-1)
                faces_out = abs(float(n @ pn)) / max(float(np.linalg.norm(pn)), 1e-30) >= np.cos(0.25 * (hi - lo))
                T, seen = f, own
                flank = None
                for ring in range(1, STRIP_RINGS + 1 if faces_out else 1):
                    nb = seg.nb[T].reshape(-1)
                    T = np.union1d(T, nb[nb >= 0])
                    c = np.setdiff1d(np.unique(seg.F[T]), seen)
                    seen = np.union1d(seen, c)
                    if not len(c):
                        break
                    rc = rel(seg.V[c])
                    off = np.abs((seg.V[c] - seg.V[own[0]]) @ n)
                    on = np.abs(prim.distance(seg.V[c])) <= seg.tol
                    k = on & (off > seg.tol) & (rc > lo + m) & (rc < hi - m)
                    if k.any() and flank is None:
                        # (a mesher keeps one chord deflection over a face, so a chord of a coarse round is about as wide
                        # as the round's own facets beside it; a flat cut into a round is many times wider than them:
                        # shaft_flat_part's 71 degree flat between 4 to 9 degree facets, ABC 00003044's chords 1.0 to 1.6
                        # times their neighbours'. The facets across the strip's edges that lie on the round and face as
                        # it does, by their flat groups; their widest span.)
                        nb1 = seg.nb[f].reshape(-1)
                        nb1 = np.setdiff1d(nb1[nb1 >= 0], f)
                        pc = np.asarray(prim.normal(seg.V[seg.F[nb1]].mean(1)), float).reshape(-1, 3)
                        fn1 = seg.fn[nb1] / np.maximum(np.linalg.norm(seg.fn[nb1], axis=1), 1e-30)[:, None]
                        onr = (np.abs(prim.distance(seg.V[seg.F[nb1]].reshape(-1, 3))).reshape(-1, 3) <= seg.tol).all(1)
                        onr &= np.abs((fn1 * pc).sum(1)) / np.maximum(np.linalg.norm(pc, axis=1), 1e-30) >= STRIP_FLANK_COS
                        flank = 0.0
                        for g2 in np.unique(sf[nb1[onr]]):
                            t2 = th(seg.V[np.unique(seg.F[order[starts[g2]:starts[g2 + 1]]])])
                            flank = max(flank, float(np.ptp(np.angle(np.exp(1j * (t2 - np.angle(np.exp(1j * t2).mean())))))))
                        if _STRIP_LOG:
                            print(f"STRIPFLANK {prim.kind} span {np.degrees(hi - lo):.1f} widest flank {np.degrees(flank):.1f}", flush=True)
                    if k.any() and hi - lo > STRIP_SPAN_RATIO * flank:
                        k[:] = False
                    if k.any():
                        hit = True
                        # (with Profile Surfaces, 11-25: how far the round can stand off this chord, its sag across the
                        # strip's span on the smallest radius among its corners, along the round's normal; a let-off
                        # point stands off no further than that plus tol. Not the triangle's own sides: one with two
                        # corners on one edge of the strip is narrower than the chord a point above it lies under.)
                        rel3 = seg.V[own] - a
                        rho = float(np.min(np.linalg.norm(rel3 - np.outer(rel3 @ d, d), axis=1)))
                        kk = float(np.cos(getattr(prim, "alpha", 0.0))) if prim.kind == "cone" else 1.0
                        cap = kk * rho * (1.0 - np.cos(0.5 * (hi - lo)))
                        if _STRIP_LOG:
                            from scipy.spatial import cKDTree
                            reach = float(cKDTree(seg.V[own]).query(seg.V[c[k]])[0].min())
                            print(f"CHORDSTRIP {prim.kind} {len(f)} tris, span {np.degrees(hi - lo):.0f} deg, ring {ring}, "
                                  f"reach {reach:.3g} mm, strip width {float(np.ptp(seg.V[own] @ np.cross(n, d))):.3g} mm", flush=True)
                        break
            memo[key] = (hit, cap)
        if memo[key][0]:
            out[sf[tris] == g] = True
            sag[sf[tris] == g] = memo[key][1]
    return (out, sag) if bound else out


def _chords_let_off(seg, regions, reg_of, tris, d, near, labels=None):
    """A far point whose mesh triangle has its corners on the region's own surface is the mesh's chord, not the face's error: a
    mesh is a polyhedron inscribed in the design, its corners on the true surfaces and its sides cutting across them. A
    cylinder stands off its chords, and a plane's face ends at the true curve where its triangles end at a chord
    (obj_2_02: 0.6 mm on a mesh whose typical sag is 0.09, and ten surfaces rebuilt). Only for simple surfaces: a freeform
    one can really bulge between corners, and that's what this check is for. Only up to tol_mid, the most the mesh's chords
    stand off anything: past that it isn't a chord. Alters d in place."""
    # (patch 118, DESIGN_SPAN_SINGLE=1: on a surface the corners state, a triangle flat with no neighbour is a chord
    # however far its middle stands off: a 1 mm rounded rim meshed with 80 degree chords stands 0.23 mm off them, on a
    # mesh whose tol_mid is 0.11, and the rim's torus, every corner on it to 1e-6 mm, was rebuilt as 366 freeform
    # pieces (ABC 00008354). See Segmenter.face_error.)
    lone = getattr(seg, "lone", None) if _SPAN_SINGLE else None
    wide = (d > seg.tol_mid) & lone[tris] if lone is not None and len(lone) == len(seg.F) else np.zeros(len(d), dtype=bool)
    if _CHORD_STRIP and lone is not None and len(lone) == len(seg.F):
        # (a flat strip the mesh shows to be the round's chord counts as one: see _chord_strip)
        cand = np.nonzero((d > near) & (d > seg.tol_mid) & ~wide)[0]
        for r in np.unique(reg_of[cand]):
            if 0 <= r < len(regions) and regions[r].kind in CHORD_KINDS and not hasattr(regions[r].prim, "geom"):
                mine = cand[reg_of[cand] == r]
                strip, cap = _chord_strip(seg, regions[r].prim, tris[mine], bound=True)
                wide[mine[strip & (d[mine] <= cap + seg.tol)]] = True
    if _SIMPLE_SAG:
        # (a coarse band of a round, its chords far longer than the mesh's ordinary ones: let off by the round's own sag)
        cand = np.nonzero((d > near) & (d > seg.tol_mid) & ~wide)[0]
        for r in np.unique(reg_of[cand]):
            if 0 <= r < len(regions) and regions[r].kind in CHORD_KINDS and regions[r].kind != "plane" and not hasattr(regions[r].prim, "geom"):
                mine = cand[reg_of[cand] == r]
                wide[mine[_simple_sag_let_off(seg, regions[r], tris[mine], d[mine])]] = True
    far = np.nonzero((d > near) & ((d <= seg.tol_mid) | wide))[0]
    for r in np.unique(reg_of[far]):
        if r < 0 or r >= len(regions):
            continue
        prim = regions[r].prim
        if _SWEEP_SAG and _is_swept(prim) and getattr(prim, "motion", None) is not None:
            mine = far[reg_of[far] == r]
            mine = mine[d[mine] <= seg.tol_mid]
            if len(mine):
                d[mine[_swept_sag_let_off(seg, prim, tris[mine], d[mine], labels)]] = 0.0
            continue
        if regions[r].kind not in CHORD_KINDS or hasattr(prim, "geom"):
            continue
        mine = far[reg_of[far] == r]
        off = prim.distance(seg.V[seg.F[tris[mine]]].reshape(-1, 3)).reshape(-1, 3).max(axis=1)
        ex = getattr(prim, "exact", None)
        if ex is None and getattr(seg, "tiers", False):
            ex = seg.exact_lim      # (a surface replaced since the claim, its radius brought to a round value, has lost the mark)
        lim = np.where(wide[mine], ex if ex is not None else -1.0, seg.tol)
        d[mine[off <= lim]] = 0.0


def _simple_sag_let_off(seg, reg, tris, d):
    """(DESIGN_SIMPLE_SAG) Which far points of a round simple surface (cylinder, cone, sphere, torus) are the mesh's chord
    past tol_mid: the region's own corners determine its surface (three rings round its axis or more, stated._rings: a
    band on two rings fits any cone, sphere or torus through them, el-box-cover_r4's torus through a step wall's two
    rims among them), and the point stands off no more than SIMPLE_SAG_MARGIN times the surface's own distance from
    its flat triangle (sampled at the centre, the edge midpoints and halfway to the corners), plus tol. Whether the
    triangle's corners lie on the surface is _chords_let_off's own test, after this. ABC 00008748: a tube R 28.35
    r 0.77, its +x half meshed in 150 rings and its -x half in three, chords 0.187 mm off the designer's torus, whose
    face failed there. (A fan test on the corner normals was tried first, 11-26: at a corner on a crease, the groove's
    rim on 00008748, a chord's surface normal lies half the chord's turn outside the mesh's fan, so it refused every
    true coarse chord there.) Returns a mask over the points."""
    from .stated import _axis_of, _rings
    prim = reg.prim
    faces = getattr(reg, "faces", None)
    if faces is None:
        return np.zeros(len(d), dtype=bool)     # (a region given without its triangles: nothing to determine it by)
    key = (id(reg), id(prim), len(faces))
    memo = getattr(seg, "_ring_memo", None)
    if memo is None:
        memo = seg._ring_memo = {}
    if key not in memo:
        try:
            P = seg.V[np.unique(seg.F[np.asarray(reg.faces, dtype=np.int64)])]
            ax = _axis_of(prim, P)
            memo[key] = ax is not None and _rings(ax[0], ax[1], P, prim.r if prim.kind == "torus" else None) >= 3
        except Exception as e:  # a surface whose axis can't be read gets no let-off
            faults.caught(e)
            memo[key] = False
    if not memo[key]:
        return np.zeros(len(d), dtype=bool)
    ut, inv = np.unique(tris, return_inverse=True)
    T = seg.V[seg.F[ut]]
    c = T.mean(1)
    S = [c] + [0.5 * (T[:, a] + T[:, b]) for a, b in ((0, 1), (1, 2), (2, 0))] + [0.5 * (c + T[:, a]) for a in range(3)]
    sag = np.max(np.abs(np.stack([np.asarray(prim.distance(x), float) for x in S])), axis=0)
    bound = SIMPLE_SAG_MARGIN * sag + seg.tol
    trace = __import__("os").environ.get("DESIGN_SIMPLE_SAG_TRACE")
    if trace:
        # (measurement only: each point past tol_mid this let-off judges, with its triangle's sag, to set the margin from)
        import json as _json
        with open(trace, "a") as fh:
            for k in range(len(d)):
                t = int(inv[k])
                fh.write(_json.dumps(dict(kind=prim.kind, desc=prim.describe() if hasattr(prim, "describe") else prim.kind,
                                          tri=int(ut[t]), centre=np.round(c[t], 5).tolist(), d=float(d[k]),
                                          sag=float(sag[t]), tol=float(seg.tol), tol_mid=float(seg.tol_mid),
                                          let=bool(d[k] <= bound[t]))) + chr(10))
    return d <= bound[inv]


def _swept_sag_let_off(seg, surf, tris, d, labels=None):
    """(DESIGN_SWEEP_SAG) Which far points of a swept surface (a profile moved along a line, round an axis or along a
    helix) are the mesh's chord: the point's triangle has its three corners on the surface (within tol), and the point
    stands off no more than the sag the surface's own curvature at those corners predicts for the triangle's edges
    (c^2 kappa / 8, the larger of the two corners' normal curvatures along each edge), and the surface bends at both
    corners of each curved edge the way the mesh bends there (its neighbours' far corners below or above the
    triangle's plane; only its neighbours on the same surface, by ``labels``: a flank's triangles run its whole width
    and border the end faces, which turn the other way, ABC 00006562). A mesh is inscribed in the design, its sides cutting across the curved profile. A surface that
    bulges between corners must bend back the other way at them (a scallop), so it fails the bend test, and one that
    bends the mesh's way but more stands off further than its corners' curvature says: either way it stays caught
    (the reason _chords_let_off leaves fitted surfaces out). A bump of 0.005 to 0.02 mm made on purpose between the
    corners of an arc swept 6 mm was let off by the size test alone; the bend test refuses it (bulge_test.py in
    faults/sweep_flank_00006562). ABC 00006562:
    30 gear flanks, the designer's extrusions, refused on 0.016 to 0.019 mm against a limit of 0.0127 where the mesh's own
    midpoints sag 0.024 off the designer's surface; ours stood off by 0.85 times its corners' sag, never more.
    ``tris``: each point's mesh triangle; ``d``: its distance. Returns a mask over the points."""
    ut, inv = np.unique(tris, return_inverse=True)
    T = seg.V[seg.F[ut]]
    n = len(ut)
    C = T.reshape(-1, 3)
    on = (np.asarray(surf.distance(C), float).reshape(n, 3) <= seg.tol).all(1)
    bound = np.zeros(n)
    if on.any():
        sc, tc = surf.foot(C)
        sc, tc = np.asarray(sc, float).reshape(n, 3), np.asarray(tc, float).reshape(n, 3)
        turn = surf.motion.kind in ("revolution", "helix")
        nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-30)[:, None]
        # (which way the mesh bends at each triangle: the neighbour on the same surface that turns furthest, its far
        # corner below the plane (-1) or above (+1); 0 when there is none. Not all of them: a flank's quads are a hair
        # twisted, the corners at its two ends not at the same places along the profile, so the neighbour across a
        # diagonal stands +0.005 where the one across the long side stands -0.02, 288 of 323 triangles on 00006562)
        bend = np.zeros(n)
        most = np.zeros(n)
        nb = getattr(seg, "nb", None)
        if nb is not None:
            for j in range(nb.shape[1]):
                u = nb[ut, j]
                ok = u >= 0
                if labels is not None and len(labels) == len(seg.F):
                    ok &= labels[np.maximum(u, 0)] == labels[ut]
                Tn = seg.V[seg.F[np.maximum(u, 0)]]                                     # (the neighbour's corners)
                hgt = ((Tn - T[:, None, 0]) * nrm[:, None]).sum(2)                       # (their heights over the plane)
                h = hgt[np.arange(n), np.abs(hgt).argmax(1)]
                take = ok & (np.abs(h) > most)
                bend = np.where(take, np.sign(h), bend)
                most = np.where(take, np.abs(h), most)

        def kappa(s0, t0, ds, dt):
            # signed curvature along the step (ds, dt) at (s0, t0), towards the triangle's normal, by the second
            # difference of the surface itself
            X0, Xp, Xm = surf.X(s0, t0), surf.X(s0 + ds, t0 + dt), surf.X(s0 - ds, t0 - dt)
            h2 = np.maximum(0.25 * (np.linalg.norm(Xp - X0, axis=1) + np.linalg.norm(X0 - Xm, axis=1)) ** 2, 1e-30)
            return ((Xp - 2.0 * X0 + Xm) * nrm).sum(1) / h2

        edges = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            ds = sc[:, b] - sc[:, a]
            dt = ((tc[:, b] - tc[:, a] + np.pi) % (2.0 * np.pi)) - np.pi if turn else tc[:, b] - tc[:, a]
            step = SWEEP_SAG_STEP
            ka = kappa(sc[:, a], tc[:, a], step * ds, step * dt)
            kb = kappa(sc[:, b], tc[:, b], step * ds, step * dt)
            c = np.linalg.norm(T[:, b] - T[:, a], axis=1)
            fin = np.isfinite(ka) & np.isfinite(kb)
            sag = np.where(fin, c * c * np.maximum(np.abs(ka), np.abs(kb)) / 8.0, np.inf)
            edges.append((sag, ka, kb))
            bound = np.maximum(bound, sag)
        # (the bend test, on each edge that carries the triangle's curvature, a share of its largest predicted sag: a
        # flat direction's rounding noise has no say)
        agree = bend != 0
        for sag, ka, kb in edges:
            curved = sag >= SWEEP_SAG_CURVED * bound
            agree &= ~curved | ((np.sign(ka) == bend) & (np.sign(kb) == bend))
        on &= agree
    bound = np.where(on & np.isfinite(bound), bound, -1.0)
    return d <= bound[inv]


def _neighbours_chords_let_off(seg, regions, labels, reg_of, tris, d, near, Q):
    """A far point of a simple face whose nearest mesh triangle belongs to the NEIGHBOURING simple surface, its corners on that
    surface, is that neighbour's chord: the face ends at the true curve where the two surfaces meet, and the mesh ends at
    the neighbour's chords inside it. _chords_let_off sees only triangles on the point's own surface. ABC 00008369: a flat
    disc of radius 1 (23 triangles) beside a cone meshed in a few strips; 16 points at the disc's rim stood 0.076-0.094 mm
    from the cone's triangles, whose corners are on the cone to 1e-6 mm, and the disc was rebuilt as two freeform patches.
    Held to what a chord can do: the point is no further from the neighbour's surface than the triangle's own edges and
    middle are (plus the tolerance), and no further from the triangle than half its longest side. Alters d in place.
    (candidate 120, 2026-11-20, behind DESIGN_CHORD_NEIGHBOUR)"""
    far = np.nonzero(d > near)[0]
    for i in far:
        r, t = int(reg_of[i]), int(tris[i])
        b = int(labels[t])
        if b == r or min(r, b) < 0 or max(r, b) >= len(regions):
            continue
        if any(regions[k].kind not in CHORD_KINDS or hasattr(regions[k].prim, "geom") for k in (r, b)):
            continue
        prim = regions[b].prim
        T = seg.V[seg.F[t]]
        if float(prim.distance(T).max()) > seg.tol:
            continue
        if d[i] > 0.5 * float(np.linalg.norm(T - np.roll(T, 1, axis=0), axis=1).max()):
            continue
        inner = np.vstack([(T + np.roll(T, 1, axis=0)) / 2.0, T.mean(axis=0)[None]])
        if float(prim.distance(Q[i][None])[0]) <= float(prim.distance(inner).max()) + seg.tol:
            d[i] = 0.0


def _face_points_on_true_face(faces, reg_of, Q, d, near, mesh, exact, rng, tris=None):
    """Points sampled on a face's triangles and found far from the mesh are moved onto the true face and measured
    again: those triangles are only what OpenCascade's mesher made of the face. Its chords cross a curved
    face, and it leaves a face's outline where the edge stands off the surface by its tolerance. x-end-clip's
    wall of 579 mm2, r 9.7, has every mesh corner on its surface within 1e-6 mm, yet meshed at 0.002 mm it held a
    triangle 34 mm long whose middle stands 0.47 mm inside it, and the check rebuilt that wall as B-spline cells.
    A face that really leaves the mesh is as far off on the true face. (Idea and first version: helper regr,
    2026-11-03.) Alters d, and tris (each point's nearest mesh triangle) if given, in place."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape

    for face, mine, asked in _far_on_own_face(faces, reg_of, d, near, rng):
        at, on = [], []
        for i in asked:
            ds = BRepExtrema_DistShapeShape(BRepBuilderAPI_MakeVertex(_pnt(Q[i])).Vertex(), face)
            if ds.IsDone() and ds.NbSolution() > 0:
                p = ds.PointOnShape2(1)
                at.append(i)
                on.append((p.X(), p.Y(), p.Z()))
        if on:
            got, tri = mesh.nearest(np.array(on), exact_above=exact)
            d[at] = got
            if tris is not None:
                tris[at] = tri
        _stand_for_rest(d, mine, asked, rng)


def _inaccurate_regions(seg, labels, asm, tol, share=0.05, count=3, far_count=None, skip=()):
    """Regions whose built face strays from the mesh triangles it stands
    for, found by measuring both ways (see fidelity.py): points of the face
    far from the mesh (bulges, flaps, torn edges) and points of the region's
    triangles far from the shape (dents, missing material).

    Distances are in units of the tolerance the result is judged by
    (fidelity.Verdict): ``tol``, or the mesh's own chordal deflection when
    it is coarser (a true cylinder stands off the flat sides of a coarse
    mesh's 16-gon, and that is right). A region is inaccurate when at least
    ``count`` of its points are beyond Verdict.P999_K tolerances (a bulge
    or a flap), or more than ``share`` of them beyond Verdict.P99_K. When the
    shell as a whole would still fail the final check (too many far points
    spread thinly over many faces), the faces holding most of them count
    too, until it would pass: fixing those beats losing the whole CAD
    result, and the rest stay as they are."""
    from .fidelity import Surface, Verdict, mesh_surface, sample

    # (faces already known to be broken are replaced anyway; meshing them
    # can fail)
    # (a designer's surface snapped over a coarse export stands off its chords by design)
    items = [(r, f) for r, f in asm.region_faces.items() if r not in skip
             and not (r < len(asm.regions) and getattr(asm.regions[r].prim, "designed", False))]
    if not items:
        return set()
    rng = np.random.default_rng(0)
    V, F = seg.V, seg.F
    keys = _round_keys(asm) if _CHECK_KEEP else None
    UV = meshed_from = None
    if _BUILD_SURFACE:
        # (DESIGN_BUILD_SURFACE: the triangulation's (u, v) kept, so the face points can be drawn on the surface. 00000817:
        # our pipe stood 0.435 mm off the mesh on its surface, 123 far points on the tessellation, and laying those onto
        # the face again by BRepExtrema moved every one onto the outline, near the mesh: the check passed the face)
        SV, SF, owner, UV, meshed_from = _tessellated_uv([f for _, f in items], tol * 0.25,
                                                         [keys[r] for r, _ in items] if keys else None)
    else:
        SV, SF, owner = _tessellated_cached([f for _, f in items], tol * 0.25, [keys[r] for r, _ in items] if keys else None)
    if len(SF) == 0:
        return set()
    own_region = np.array([r for r, _ in items], dtype=np.int64)[owner]
    mesh, _, spacing = mesh_surface(V, F)
    # (the tolerance the result is judged by: see fidelity.mesh_kind)
    allow = max(tol, mesh.deflection, mesh.noise)
    shape = Surface(SV, SF, max(spacing, tol * 0.5), rng)
    n = int(np.clip(20 * len(F), 20_000, 150_000))
    # face -> mesh
    placed = floor = None
    if UV is not None and len(UV) == len(SV):
        from .fidelity import sample_on_faces
        fl = []
        Q, qt, placed = sample_on_faces(SV, SF, n, rng, UV, owner, meshed_from, floor_out=fl)
        floor = fl[0] if fl else None     # (the extra points a small face gets to reach its floor: see below)
    else:
        Q, qt = sample(SV, SF, n, rng)
    dq, dq_tri = mesh.nearest(Q, exact_above=0.5 * allow)
    # mesh -> shape (by the region the triangle belongs to)
    P, pt = sample(V, F, n, rng)
    dp, dp_tri = shape.nearest(P, exact_above=0.5 * allow)
    if _JUDGE_HAND:
        # (the measurement as it stands now, before the let-offs below change it: for the judge, fidelity.compare)
        _HANDED.clear()
        if len(items) == len(asm.region_faces):
            _HANDED.update(keys=[_face_key(f) for _, f in items], tol=float(tol), V=V, F=F, SV=SV, SF=SF, owner=owner,
                           S=shape, P=P.copy(), pt=pt, dp=dp.copy(), dp_tri=dp_tri, Q=Q.copy(), qt=qt, dq=dq.copy(), dq_tri=dq_tri.copy())
    near, far = Verdict.P99_K * allow, Verdict.P999_K * allow
    _measure_on_own_face(dict(items), labels[pt], P, dp, near, rng)
    if placed is None:
        _face_points_on_true_face(dict(items), own_region[qt], Q, dq, near, mesh, 0.5 * allow, rng, dq_tri)
    elif not placed.all():
        # (only the points the surface draw couldn't place are laid on: a placed point is on its face already)
        u = np.nonzero(~placed)[0]
        dq_u, tri_u = dq[u], dq_tri[u]
        _face_points_on_true_face(dict(items), own_region[qt[u]], Q[u], dq_u, near, mesh, 0.5 * allow, rng, tri_u)
        dq[u], dq_tri[u] = dq_u, tri_u
    _chords_let_off(seg, asm.regions, own_region[qt], dq_tri, dq, near, labels)
    if _CHORD_NEIGHBOUR:
        _neighbours_chords_let_off(seg, asm.regions, labels, own_region[qt], dq_tri, dq, near, Q)
    _chords_let_off(seg, asm.regions, labels[pt], pt, dp, near, labels)
    out = set()
    from . import faultlog as _fl
    for reg_of, d, _pts, _dirn, extra in ((own_region[qt], dq, Q, "points on the face, measured to the mesh", floor),
                                          (labels[pt], dp, P, "points on the mesh, measured to the face", None)):
        # (a surface left out of the shape above has nothing to be measured against: its triangles aren't far from it)
        ok = np.isin(reg_of, own_region)
        reg_of, d = reg_of[ok], d[ok]
        _pts = _pts[ok] if _fl.active() else None
        if not len(d):
            continue
        # (DESIGN_BUILD_SURFACE: the points a small face gets past its share of the area, to reach the sampler's floor,
        # count for its far points, the rule that catches a small bad face (el-box-cover_r4's torus: 119 of 200 far),
        # and not in shares, the face's own or the shell's, which the floor would weigh by face count, not by area;
        # as fidelity.compare does with them)
        w, cnt, n_near, n_far, n_far_w = _point_counts(reg_of, d, near, far, extra[ok] if extra is not None and len(extra) == len(ok) else None)
        _own = (n_far >= (far_count or count)) | (n_near > np.maximum(share * cnt, count))
        out |= {int(r) for r in np.nonzero(_own)[0]}
        if _fl.active():
            for _r in np.nonzero(_own)[0]:
                _fl.off_region(_r, _dirn, reg_of, d, _pts, cnt, n_far, n_near, far, near,
                               "its own far points" if n_far[_r] >= (far_count or count) else "its own near points")
        # the whole shell: at most 1% of the points beyond P99_K, 0.1%
        # beyond P999_K (with a little margin)
        for nk, limit in ((n_near, 0.008 * float(w.sum())), (n_far_w, 0.0008 * float(w.sum()))):
            left = nk.sum() - sum(nk[r] for r in out if r < len(nk))
            for r in np.argsort(-nk):
                if left <= limit or nk[r] <= 0:
                    break
                if int(r) not in out:
                    out.add(int(r))
                    left -= nk[r]
                    if _fl.active():
                        _fl.off_region(r, _dirn, reg_of, d, _pts, cnt, n_far, n_near, far, near, "the whole shell's share")
    return out


def _point_counts(reg_of, d, near, far, extra=None):
    """Per region (index): (weights, points, points past near, points past far, points past far by weight) for the build's
    fit check. ``extra`` marks the points a small face got past its share of the area to reach the sampler's floor
    (fidelity.sample_on_faces' floor_out): they count for the far points, the rule that catches a small bad face, and
    not in shares or the shell's totals, which the floor would weigh by face count, not by area."""
    w = (~np.asarray(extra, dtype=bool)).astype(float) if extra is not None else np.ones(len(d))
    cnt = np.bincount(reg_of, weights=w)
    n_near = np.bincount(reg_of, weights=(d > near) * w, minlength=len(cnt))
    n_far = np.bincount(reg_of, weights=(d > far).astype(float), minlength=len(cnt))
    n_far_w = np.bincount(reg_of, weights=(d > far) * w, minlength=len(cnt))
    return w, cnt, n_near, n_far, n_far_w


_cache = {"tess": {}, "tess_uv": {}, "box": {}, "pcurve": {}, "clean": set(), "sound": set(), "cross": {}, "corner": {}, "meet": {},
          "n": collections.Counter()}   # face key -> what a pure function of the face gave, kept across build rounds
_PCURVE_KEEP = _os.environ.get("EFF_PCURVE_KEEP", "1") == "1"    # speed only (efficiency review group C): pcurve work kept across rounds
_CHECK_KEEP = _os.environ.get("EFF_CHECK_KEEP", "1") == "1"      # speed only (efficiency review group C): face checks kept across rounds
_CORNER_KEEP = _os.environ.get("EFF_CORNER_KEEP", "1") == "1"    # speed only (efficiency review group C): corner work kept across rounds
_KEYS_ONCE = _os.environ.get("EFF_KEYS_ONCE") == "1"        # speed only (review 3, finding 10): keys made after a resettle kept
_TOL_PROJECT = _os.environ.get("EFF_TOL_PROJECT", "1") == "1"    # speed only (review 3, finding 4): one projector per face
_JUDGE_TESS = _os.environ.get("EFF_JUDGE_TESS") == "1"      # speed only (review 3, finding 3): the judge reuses the rounds' triangles
JUDGE_TESS = {}     # (EFF_JUDGE_TESS) (face key, deflection) -> (points, triangles), as _cache["tess"] holds them
_JUDGE_HAND = _os.environ.get("EFF_JUDGE_HAND") == "1"      # group D (review 3, finding 3): the judge takes the round's measurement
_HANDED = {}        # (EFF_JUDGE_HAND) the last round's measurement of its faces against the mesh


def handed(shape, MV, MF, tol):
    """EFF_JUDGE_HAND: the last build round's measurement, for fidelity.compare, when the shape is exactly the faces it
    measured, in the same order, against the same mesh, at the judge's tolerance or a finer one (the rounds measure at
    the fit tolerance, the judge at the body's, 3.125 times it on test2 and Plate_rack_left: the round's triangles are
    finer and more of its distances exact); else None. The shape is then measured
    against the mesh once (the owner's order, review 3 finding 3)."""
    import sys
    from OCP.TopAbs import TopAbs_FACE

    h = _HANDED
    why = ("no round measured every face" if not h else f"tolerance {float(tol)!r} against the round's {h['tol']!r}"
           if float(tol) < h["tol"] else "another mesh" if MV.shape != h["V"].shape or MF.shape != h["F"].shape
           or not (np.array_equal(MV, h["V"]) and np.array_equal(MF, h["F"])) else None)
    if why is not None:
        if _ROUND_LOG:
            print(f"EFF judge: not handed the last round's measurement ({why})", file=sys.stderr, flush=True)
        return None
    keys = []
    ex = TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        keys.append(_face_key(TopoDS.Face(ex.Current())))
        ex.Next()
    ok = keys == h["keys"]
    if _ROUND_LOG:
        print(f"EFF judge: {'handed' if ok else 'not handed'} the last round's measurement ({len(keys)} faces)",
              file=sys.stderr, flush=True)
    return h if ok else None
_ROUND_LOG = _os.environ.get("EFF_ROUND_LOG") == "1"        # log only: the build rounds' work counts


def _tick(what=None, since=None, faces=None):
    """EFF_ROUND_LOG: the seconds since ``since`` counted under ``what`` (and faces built); returns the time now."""
    import time
    now = time.perf_counter()
    if _ROUND_LOG and what is not None:
        _cache["n"][what] = round(_cache["n"][what] + now - since, 2)
        if faces is not None:
            _cache["n"]["faces built"] += faces
            _cache["n"]["builds"] += 1
    return now


_FACE_REUSE = _os.environ.get("EFF_FACE_REUSE") == "1"    # group D trial (efficiency review P4 Tier 2): unchanged faces kept


class _FaceStore:
    """EFF_FACE_REUSE (efficiency review P4, Tier 2 as designed): the last build's borders and faces, as they were made
    and before anything settled them (a copy of the shell taken then, which keeps the sharing of edges and corners
    within it), for the next build to take where its inputs are the same.

    A border is taken when everything its edges are made from is the same: its points (after the corners are solved),
    their tolerances, the surfaces either side (their exact numbers, or the same object), and whether it is fitted to
    the mesh or drawn through its points. Its edges, and its end corners, are put in before any edge of the new build
    is made, so the borders made anew at those corners share the corners. A corner the build moves later remakes its
    borders as always. A face is taken when its surface and triangles are the same and every border of its outline was
    taken and left alone, in the same order; faces with a seam, a pole cap or a seam round a tube are always built.

    With the surfaces kept steady between rounds (EFF_REG_STEADY) this keeps most faces; it changes files only where a
    face kept differs from the one a build would make (the curves on a kept border's faces were drawn on the faces
    of the build before)."""

    def __init__(self):
        self.chains = {}
        self.faces = {}
        self.refs = []          # (prims named by id in the keys, kept alive)
        self.n = collections.Counter()

    def _pk(self, p):
        k = _pure_prim_key(p)
        if k is None:
            self.refs.append(p)
            k = ("object", id(p))
        return k

    def chain_key(self, asm, c):
        if len(c.verts) < 2 or c.left < 0:
            return None
        L = asm.regions[c.left]
        R = asm.regions[c.right] if c.right >= 0 else None
        P = asm.V[c.verts]
        ends = (c.verts[0], c.verts[-1])
        return (P.tobytes(), asm.vtol[c.verts].tobytes(), bool(c.closed), self._pk(L.prim), L.kind,
                self._pk(R.prim) if R is not None else None, R.kind if R is not None else None,
                bool(R is not None and (L.prim is R.prim or getattr(L.prim, "twin", None) is R.prim)),
                ends in asm.fit_instead, ends in asm.curve_instead)

    def region_key(self, asm, r, keys):
        if r in asm.seams or r in asm.pole_caps or r in asm.tube_seams:
            return None
        reg = asm.regions[r]
        loops = asm.rg.region_loops[r]
        if not loops:
            return None
        out = []
        for loop in loops:
            for cid, fwd in loop:
                k = keys.get(cid)
                if k is None:
                    return None
                out.append((k, bool(fwd)))
            out.append(None)
        return (self._pk(reg.prim), reg.kind, reg.sense, np.sort(np.asarray(reg.faces, dtype=np.int64)).tobytes(),
                tuple(out))

    def capture(self, asm, faces):
        """The build's borders and faces, copied as they are now (before settling), for the next build."""
        from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy

        self.chains, self.faces = {}, {}
        try:
            cp = BRepBuilderAPI_Copy(asm.shell_from_faces(faces), True, False)
        except Exception as fault:
            faults.caught(fault)
            return
        keys = getattr(asm, "_chain_keys", {})
        for c in asm.rg.chains:
            k = keys.get(c.id)
            if k is None or not c.edges or c.verts[0] not in asm._verts or c.verts[-1] not in asm._verts:
                continue
            try:
                edges = [TopoDS.Edge(cp.ModifiedShape(e).Oriented(e.Orientation())) for e in c.edges]
                v0 = TopoDS.Vertex(cp.ModifiedShape(asm._verts[c.verts[0]]))
                v1 = TopoDS.Vertex(cp.ModifiedShape(asm._verts[c.verts[-1]]))
            except Exception as fault:
                faults.caught(fault)
                continue
            self.chains[k] = (edges, v0, v1)
        for r, f in asm.region_faces.items():
            rk = self.region_key(asm, r, keys)
            if rk is None:
                continue
            try:
                self.faces[rk] = TopoDS.Face(cp.ModifiedShape(f).Oriented(f.Orientation()))
            except Exception as fault:
                faults.caught(fault)

    def seed(self, asm):
        """Before the build's edges are made: each border whose key the last build had gets that build's edges and end
        corners."""
        asm._chain_keys = keys = {}
        for c in asm.rg.chains:
            k = self.chain_key(asm, c)
            if k is None:
                continue
            keys[c.id] = k
        for c in asm.rg.chains:
            got = self.chains.get(keys.get(c.id))
            if got is None:
                continue
            edges, v0, v1 = got
            a, b = c.verts[0], c.verts[-1]
            # (a corner already given another build's vertex can't take this one: the border is made anew)
            if (a in asm._verts and not asm._verts[a].IsSame(v0)) or (b in asm._verts and not asm._verts[b].IsSame(v1)):
                continue
            asm._verts[a], asm._verts[b] = v0, v1
            c.edges = list(edges)
            asm._seeded[id(c)] = c.edges
            _cache["n"]["borders taken from the last build"] += 1
        _cache["n"]["borders"] += len(asm.rg.chains)

    def face_for(self, asm, r):
        """The last build's face for region r when its inputs are all the same and its borders were taken and kept."""
        keys = getattr(asm, "_chain_keys", None)
        if not keys or not self.faces:
            return None
        for loop in asm.rg.region_loops[r]:
            for cid, _ in loop:
                c = asm.rg.chains[cid]
                if asm._seeded.get(id(c)) is not c.edges:
                    return None
        f = self.faces.get(self.region_key(asm, r, keys))
        if f is not None:
            _cache["n"]["faces taken from the last build"] += 1
        return f


def _pure_prims():
    from .fitting import AxisCone, AxisCylinder, AxisSphere, AxisTorus
    return frozenset((Plane, Sphere, Cylinder, Cone, Torus, AxisCone, AxisCylinder, AxisSphere, AxisTorus))


_PURE_PRIMS = _pure_prims()     # (the simple surfaces whose numbers say all they do: _pure_prim_key)


def _pure_prim_key(p):
    """A simple surface's exact numbers, with its class, when what the corners ask of it (_foot, _project, contact) is
    plain arithmetic on those numbers; None for any other surface (a freeform surface's foot goes through a point finder
    kept between calls, _FOOTERS)."""
    if type(p) not in _PURE_PRIMS:
        return None
    return (type(p).__name__,) + _prim_key(p)


def _meet_kept(x0, prims, reach):
    """_meet, kept from one build round to the next by its exact inputs (EFF_CORNER_KEEP): the point, its surfaces'
    numbers (simple surfaces only: _pure_prim_key) and the reach."""
    if not _CORNER_KEEP:
        return _meet(x0, prims, reach)
    pk = [_pure_prim_key(q) for q in prims]
    if any(k is None for k in pk):
        return _meet(x0, prims, reach)
    key = (np.asarray(x0, dtype=np.float64).tobytes(), tuple(pk), reach)
    got = _cache["meet"].get(key)
    if got is None:
        x = _meet(x0, prims, reach)
        got = _cache["meet"][key] = (None if x is None else x.copy(),)
        _cache["n"]["corners solved"] += 1
    else:
        _cache["n"]["corners kept as solved"] += 1
    return None if got[0] is None else got[0].copy()


def _cache_clear():
    """What the rounds keep, dropped at the start and the end of a shell's build."""
    for v in _cache.values():
        v.clear()


def _curve_key(edge):
    """What an edge's 3D curve is, exactly, for the work done on it alone: the curve's binary form over the edge's
    range (in a bare edge of its own, so the curves on faces the edge carries are left out), and the edge's placement.
    None when it has no 3D curve of its own."""
    import hashlib
    import io
    from OCP.BinTools import BinTools, BinTools_FormatVersion
    from OCP.BRepAdaptor import BRepAdaptor_Curve

    c = BRepAdaptor_Curve(edge)
    if not c.Is3DCurve():
        return None
    a, b = c.FirstParameter(), c.LastParameter()
    mk = BRepBuilderAPI_MakeEdge(c.Curve().Curve(), a, b)
    if not mk.IsDone():
        return None
    s = io.BytesIO()
    BinTools.Write_s(mk.Edge(), s, False, False, BinTools_FormatVersion.BinTools_FormatVersion_CURRENT)
    t = c.Trsf()
    return (hashlib.blake2b(s.getvalue(), digest_size=20).digest(), a, b,
            tuple(t.Value(i, j) for i in (1, 2, 3) for j in (1, 2, 3, 4)))


def _swept_pcurve(swept, e):
    """swept.pcurve(e), kept from one build round to the next by what it is a function of: the swept surface (the same
    object, with the same tolerance and ranges) and the edge's 3D curve over its range (_curve_key). The rounds build most
    swept faces again from the same curves (obj_2_REAR: 950 of 1,294 asked again, 16 of 21 s). A copy is handed out, so
    no edge shares a curve with another round's."""
    if not _PCURVE_KEEP:
        return swept.pcurve(e)
    try:
        ck = _curve_key(e)
    except Exception as fault:
        faults.caught(fault)
        ck = None
    if ck is None:
        return swept.pcurve(e)
    key = (id(swept), swept.tol, tuple(swept.s_range), tuple(swept.t_range)) + ck
    got = _cache["pcurve"].get(key)
    if got is not None and got[0] is swept:
        _cache["n"]["swept face edge curves kept"] += 1
    else:
        got = _cache["pcurve"][key] = (swept, swept.pcurve(e))
        _cache["n"]["swept face edge curves drawn"] += 1
    return None if got[1] is None else got[1].Copy()


def _face_key(face):
    """What a face is, exactly: a digest of its binary form (geometry, tolerances, orientation and location; triangles
    left out). Two faces with one key give the same results in a pure function of the face, so its result is kept from
    one build round to the next, where faces are built anew (obj_2_REAR: 4,680 of 8,331 boxes and 518 of 1,514 face
    meshings kept)."""
    import hashlib
    import io
    from OCP.BinTools import BinTools, BinTools_FormatVersion

    s = io.BytesIO()
    BinTools.Write_s(face, s, False, False, BinTools_FormatVersion.BinTools_FormatVersion_CURRENT)
    return hashlib.blake2b(s.getvalue(), digest_size=20).digest(), int(face.Orientation())


_TESS_POOL = _os.environ.get("EFF_TESS_POOL", "1") == "1"      # speed only (efficiency review G4): faces meshed in the workers
TESS_POOL_FACES = 8         # faces: fewer to mesh than this are meshed here
TESS_POOL_SECONDS = 20.0    # s: a worker's share not back in this time is meshed here (meshguard's limit for one face)


def _tessellated_in_workers(faces, deflection):
    """Each face's triangles as _tessellated_cached keeps them, (points, triangles), or None for a face to be meshed here
    instead; None for all when no workers are to be had. The faces go to the worker processes in shares (in a binary
    file form, exact); each worker meshes its share as tessellate_faces does here, natively. Each face is meshed as a
    copy of its own (fidelity.tessellate), so its triangles don't depend on the share it is in. A worker doesn't watch
    its mesher the way meshguard does here, so a face the guard would have stopped must not come back from one: a share
    not back within TESS_POOL_SECONDS (the guard's limit for one face) is meshed here, under the guard, and a face the
    worker found it had to mesh another way (no triangles on its copy) is meshed here too."""
    import time
    from concurrent.futures import wait as _wait

    from OCP.BRep import BRep_Builder
    from OCP.TopoDS import TopoDS_Compound

    from mms2c import workers

    from . import meshguard

    # (faces the guard has already found it can't mesh go to what they do finish at, which only the guard here knows)
    if len(faces) < TESS_POOL_FACES or meshguard._learned:
        return None
    pool = None if "tess" in _os.environ.get("EFF_NOWAIT_LOCAL", "") else workers.get(wait=False)   # (measurement: as if the pool weren't up yet)
    if pool is None:
        return None
    from .fidelity import face_blown_up

    # (a blown-up face is meshed here, as it is: see fidelity.tessellate)
    ok = [i for i, f in enumerate(faces) if not face_blown_up(f)]
    n = max(1, min(workers.WORKERS, len(ok) // 2))
    shares = [ok[i::n] for i in range(n)]
    jobs = []
    try:
        for idx in shares:
            B = BRep_Builder()
            comp = TopoDS_Compound()
            B.MakeCompound(comp)
            for i in idx:
                B.Add(comp, faces[i])
            # (written as fidelity._round_trip writes it, and read back there as it reads it: the faces the worker meshes
            # are the very ones meshed here)
            jobs.append(pool.submit(_tess_job, (_brep_text(comp), float(deflection), len(idx))))
    except Exception as fault:
        faults.caught(fault)
        workers.broken()
        return None
    end = time.perf_counter() + TESS_POOL_SECONDS
    done, late = _wait(jobs, timeout=max(0.0, end - time.perf_counter()))
    out = [None] * len(faces)
    for idx, job in zip(shares, jobs):
        if job not in done:
            job.cancel()
            continue
        if not faults.clean(job):
            continue
        for i, pt in zip(idx, job.result()):
            out[i] = pt
    if late:
        _cache["n"]["worker shares late, meshed here"] += len(late)
        if any(not j.cancelled() for j in late):
            workers.abandoned()     # (a worker still meshing is restarted after this part)
    return out


def _brep_text(shape):
    """A shape in OpenCASCADE's own text form, written as fidelity._round_trip writes it before it meshes. (Reading a
    shape back builds each plane's, cylinder's... axes anew, a few ulps from where they were, binary or text alike, and
    the triangles move with them by up to 3e-14 mm: so the worker meshes what it reads, without a second trip.)"""
    import os
    import tempfile
    from OCP.BRepTools import BRepTools

    fd, path = tempfile.mkstemp(suffix=".brep")
    os.close(fd)
    try:
        BRepTools.Write_s(shape, path)
        with open(path, "rb") as fh:
            return fh.read()
    finally:
        os.remove(path)


def _brep_from_text(data):
    """The shape _brep_text wrote."""
    import os
    import tempfile
    from OCP.BRep import BRep_Builder
    from OCP.BRepTools import BRepTools
    from OCP.TopoDS import TopoDS_Shape

    fd, path = tempfile.mkstemp(suffix=".brep")
    with os.fdopen(fd, "wb") as fh:
        fh.write(data)
    try:
        out = TopoDS_Shape()
        if BRepTools.Read_s(out, path, BRep_Builder()) and not out.IsNull():
            return out
        return None     # (fidelity._round_trip would have copied the faces instead: they are meshed there)
    finally:
        os.remove(path)


def _tess_job(job):
    """In a worker: tessellate_faces on a share of faces read from their binary form; for each face (points, triangles),
    or None when it is to be meshed in the main process (see _tessellated_in_workers)."""
    from OCP.TopAbs import TopAbs_FACE

    from .fidelity import tessellate_faces

    data, deflection, n = job
    comp = _brep_from_text(data)
    if comp is None:
        return [None] * n
    faces = []
    ex = TopExp_Explorer(comp, TopAbs_FACE)
    while ex.More():
        faces.append(TopoDS.Face(ex.Current()))
        ex.Next()
    if len(faces) != n:
        return [None] * n
    notes = {}
    Vm, Fm, im = tessellate_faces(faces, deflection, notes=notes, as_read=True, blown=[False] * n)
    bad = set(notes.get("coarse", {})) | set(notes.get("unmeshed", [])) | notes.get("retried", set()) | notes.get("touched", set())
    out, base = [], 0
    for m in range(len(faces)):
        n = notes.get("nodes", {}).get(m)
        if n is None:
            out.append(None)
            continue
        if m in bad:
            out.append(None)
        else:
            out.append((Vm[base:base + n].copy(), Fm[im == m] - base))
        base += n
    return out


def _face_box_cached(face, key=None):
    """_face_box, kept by the face's key (a pure function of the face)."""
    key = key or _face_key(face)
    got = _cache["box"].get(key)
    if got is None:
        got = _cache["box"][key] = _face_box(face)
    return got


def _tessellated_cached(faces, deflection, fkeys=None):
    """tessellate_faces(faces, deflection), with each face's triangles kept by its key (_face_key) from earlier calls.
    Each face is meshed as a copy of its own (fidelity.tessellate), so its triangles don't depend on the other faces of
    the call. Faces meshed from the shape itself, rougher than asked, unmeshed or moved onto their surface aren't kept."""
    from .fidelity import tessellate_faces

    keys = [(k or _face_key(f), float(deflection)) for f, k in zip(faces, fkeys or [None] * len(faces))]
    tess = _cache["tess"]
    miss = [k for k, key in enumerate(keys) if key not in tess]
    got = {}
    if miss and _TESS_POOL:
        # (G4: the faces to mesh shared among the worker processes; what they don't bring back as the call here would
        # keep it is meshed here, as before)
        there = _tessellated_in_workers([faces[k] for k in miss], deflection)
        if there is not None:
            left = []
            for k, pt in zip(miss, there):
                if pt is None:
                    left.append(k)
                else:
                    got[k] = tess[keys[k]] = pt
            _cache["n"]["faces meshed in workers"] += len(miss) - len(left)
            miss = left
    if miss:
        notes = {}
        Vm, Fm, im = tessellate_faces([faces[k] for k in miss], deflection, notes=notes)
        bad = set(notes.get("coarse", {})) | set(notes.get("unmeshed", [])) | notes.get("retried", set()) | notes.get("touched", set())
        base = 0
        for m, k in enumerate(miss):
            n = notes.get("nodes", {}).get(m)
            if n is None:
                got[k] = None           # (no triangles)
                continue
            P = Vm[base:base + n]
            T = Fm[im == m] - base
            got[k] = (P, T)
            base += n
            if m not in bad:
                tess[keys[k]] = (P, T)
    Vs, Fs, ids, base = [], [], [], 0
    for k, key in enumerate(keys):
        pt = tess[key] if k not in got else got[k]
        if pt is None:
            continue
        P, T = pt
        Vs.append(P)
        Fs.append(T + base)
        ids.append(np.full(len(T), k, dtype=np.int64))
        base += len(P)
    if not Vs:
        return np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int64), np.zeros(0, dtype=np.int64)
    return np.vstack(Vs), np.vstack(Fs), np.concatenate(ids)


def _tessellated_uv(faces, deflection, fkeys=None):
    """(DESIGN_BUILD_SURFACE) _tessellated_cached's triangles, each face meshed as a copy of its own, with each node's
    (u, v) on the face it was meshed from and that face: (points, triangles, index into ``faces`` of each triangle,
    (u, v) of each point, {index: face}). Kept by face key across build rounds as _cache["tess"] is, apart from it
    (those carry no (u, v)); meshed here, not in the workers. Faces meshed from the shape itself, rougher than asked or
    unmeshed aren't kept."""
    from .fidelity import tessellate_faces

    keys = [(k or _face_key(f), float(deflection)) for f, k in zip(faces, fkeys or [None] * len(faces))]
    tess = _cache["tess_uv"]
    miss = [k for k, key in enumerate(keys) if key not in tess]
    got = {}
    if miss:
        notes = {"want_uv": True}
        Vm, Fm, im = tessellate_faces([faces[k] for k in miss], deflection, notes=notes)
        bad = set(notes.get("coarse", {})) | set(notes.get("unmeshed", [])) | notes.get("retried", set()) | notes.get("touched", set())
        UVm = notes.get("uv")
        base = 0
        for m, k in enumerate(miss):
            n = notes.get("nodes", {}).get(m)
            if n is None:
                got[k] = None
                continue
            P = Vm[base:base + n]
            T = Fm[im == m] - base
            uv = UVm[base:base + n] if UVm is not None and len(UVm) == len(Vm) else np.full((n, 2), np.nan)
            got[k] = (P, T, uv, notes.get("meshed_from", {}).get(m))
            base += n
            if m not in bad:
                tess[keys[k]] = got[k]
    Vs, Fs, UVs, ids, frm, base = [], [], [], [], {}, 0
    for k, key in enumerate(keys):
        pt = tess[key] if k not in got else got[k]
        if pt is None:
            continue
        P, T, uv, face = pt
        Vs.append(P)
        Fs.append(T + base)
        UVs.append(uv)
        ids.append(np.full(len(T), k, dtype=np.int64))
        if face is not None:
            frm[k] = face
        base += len(P)
    if not Vs:
        return np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int64), np.zeros(0, dtype=np.int64), np.zeros((0, 2)), {}
    return np.vstack(Vs), np.vstack(Fs), np.concatenate(ids), np.vstack(UVs), frm


def _heal_faces(asm, faces, bad_faces, tol, report, mesh_area=None):
    """Repair the few faces that are still invalid with OpenCASCADE's face
    healer. A shared ReShape context propagates any edge it replaces to the
    neighbouring faces, so the shell stays watertight.

    That propagation can turn a valid neighbour inside out: on a periodic
    surface, an edge given back the other way round leaves the neighbour
    with everything but its patch (Bravo's motor shaft joint: a fillet strip
    beside a repaired sliver became the whole torus, 696 mm2, 8.3 mm outside
    the part, and the solid read back inside out). With ``mesh_area`` (the
    area of each face's own triangles, in the order of ``faces``), a face
    that comes out more than HEAL_GROWTH times that area, and HEAL_GROWTH_MM2
    more, is taken as such: the broken faces sharing an edge with it are
    left unrepaired and the rest are repaired again."""
    try:
        from OCP.BRepCheck import BRepCheck_Analyzer
        from OCP.ShapeBuild import ShapeBuild_ReShape
        from OCP.ShapeFix import ShapeFix_Face
        from OCP.TopAbs import TopAbs_FACE

        def repaired(heal):
            sh = asm.shell_from_faces(faces)
            ctx = ShapeBuild_ReShape()
            for f in heal:
                sff = ShapeFix_Face(f)
                sff.SetContext(ctx)
                sff.SetPrecision(max(tol * 0.1, 1e-7))
                sff.SetMaxTolerance(max(tol * 5, 1e-4))
                sff.Perform()
                fixed = sff.Face()
                if not fixed.IsSame(f):
                    ctx.Replace(f, fixed)
            healed = ctx.Apply(sh)
            out = []
            exp = TopExp_Explorer(healed, TopAbs_FACE)
            while exp.More():
                out.append(TopoDS.Face(exp.Current()))
                exp.Next()
            return out

        heal = list(bad_faces)
        for _ in range(HEAL_TRIES):
            out = repaired(heal)
            grown = _grown_faces(faces, out, mesh_area)
            if not grown:
                break
            left = [f for f in heal if not any(_share_edge(f, faces[i]) for i in grown)]
            report.log(f"Repairing {len(heal) - len(left)} face(s) turned {len(grown)} neighbour(s) inside out, "
                       "so those are left as they were")
            if len(left) == len(heal):
                return faces
            heal = left
        else:
            return faces
        still = sum(1 for f in out if not BRepCheck_Analyzer(f).IsValid())
        if len(out) >= len(faces) - len(bad_faces) and still < len(bad_faces):
            report.log(f"Repaired {len(bad_faces) - still} of {len(bad_faces)} remaining face(s)")
            return out
    except Exception as e:
        faults.caught(e)
        report.log(f"Automatic face repair was skipped ({e})")
    return faces


def _grown_faces(faces, out, mesh_area):
    """Indices of the faces whose repaired version (same position in ``out``:
    ShapeBuild_ReShape.Apply keeps the shell's order) is far bigger than their
    own triangles (_heal_faces). Nothing is found when the counts differ."""
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    if mesh_area is None or not (len(faces) == len(out) == len(mesh_area)):
        return []
    grown = []
    for i, (f, g) in enumerate(zip(faces, out)):
        if g.IsSame(f):
            continue
        props = GProp_GProps()
        BRepGProp.SurfaceProperties_s(g, props)
        area, own = abs(props.Mass()), mesh_area[i]
        if area > HEAL_GROWTH * own and area > own + HEAL_GROWTH_MM2:
            grown.append(i)
    return grown


def _share_edge(a, b):
    """Whether faces a and b share an edge."""
    edges = _ShapeMap()
    TopExp.MapShapes_s(a, TopAbs_EDGE, edges)
    exp = TopExp_Explorer(b, TopAbs_EDGE)
    while exp.More():
        if edges.Contains(exp.Current()):
            return True
        exp.Next()
    return False


def _pinch_census(seg, labels, regions, small=3):
    """(measurement, DESIGN_PINCH_CENSUS) the pinches the first split will see, found as split_pinched_regions finds
    them (a vertex where one region's triangles make two or more fans), each with its region's kind and size and the
    regions of at most `small` triangles that touch the vertex."""
    F = seg.F
    nf = len(F)
    twin = seg.topo.twin
    k = np.arange(3 * nf)
    f = k // 3
    v = F.reshape(-1)
    t = twin[3 * f + (k % 3 + 2) % 3]
    g = np.where(t >= 0, t // 3, 0)
    lf = labels[f]
    start = (t < 0) | (labels[g] != lf)
    nr = len(regions) + 1
    ks, counts = np.unique(v[start].astype(np.int64) * nr + lf[start], return_counts=True)
    rows = []
    sizes = np.bincount(labels[labels >= 0], minlength=len(regions))
    for pk in ks[counts >= 2]:
        vv, ll = int(pk // nr), int(pk % nr)
        if ll < 0 or ll >= len(regions):
            continue
        at = np.unique(labels[f[v == vv]])
        tiny_ = [(int(r), regions[r].kind, int(sizes[r])) for r in at if r >= 0 and r != ll and sizes[r] <= small]
        rows.append((ll, regions[ll].kind, int(sizes[ll]), tiny_))
    print(f"PINCHCENSUS {len(rows)} pinch(es); {sum(1 for r in rows if r[3])} with a region of <= {small} triangles at the "
          f"vertex: {rows[:20]}", flush=True)


def split_pinched_regions(seg, labels, regions, max_passes=4):
    """A region whose triangles meet at a vertex in two separate fans (a
    hole touching the outer boundary at one point, two holes touching) is
    cut in two, so that no face's boundary touches itself. Such faces are
    valid in memory but STEP readers tend to mangle them."""
    from .freeform import seeded_partition

    F = seg.F
    nf = len(F)
    twin = seg.topo.twin
    k = np.arange(3 * nf)
    f = k // 3
    v = F.reshape(-1)
    h_in = 3 * f + (k % 3 + 2) % 3
    t = twin[h_in]
    g = np.where(t >= 0, t // 3, 0)
    cen = None
    labels = labels.copy()
    regions = list(regions)
    for _ in range(max_passes):
        lf = labels[f]
        # first triangle of each fan around a vertex (rotation order)
        start = (t < 0) | (labels[g] != lf)
        # (decoded with the count at this point: regions are added below)
        nr = len(regions) + 1
        key = v[start].astype(np.int64) * nr + lf[start]
        ks, counts = np.unique(key, return_counts=True)
        pinch = ks[counts >= 2]
        if not len(pinch):
            break
        if cen is None:
            cen = seg.V[F].mean(1)
        changed = False
        done = set()
        for pk in pinch:
            vv, ll = int(pk // nr), int(pk % nr)
            if ll in done:
                continue
            seeds = np.unique(f[start & (v == vv) & (lf == ll)])
            if len(seeds) < 2:
                continue
            done.add(ll)
            r = regions[ll]
            # The shortest cut from one outline to the other, on any surface: a plane or a strip of
            # cylinder keeps nearly all of itself as one face. Halving a fillet's cylinder at a
            # pinch (Rak N-USB, 104 mm2 cut into 81 and 22 along 33 mm) made one surface two faces
            # with a long shallow border between them: Fusion marked one bad, and all 14 slices
            # along the fillet failed. (Solar Panel Bracket Large went to 1,511 faces when this was
            # first tried at every look; the cut wasn't why, its body sits at the fit check's limit.)
            parts = _shortest_cut(seg, labels, ll, r, vv, seeds[:2])
            if parts is None and r.kind in PERIODIC:
                parts = _half_turns(r, seg.V[vv], cen)
            if parts is None:
                parts = seeded_partition(r.faces, seeds[:2], cen, seg.nb)
            if len(parts) < 2 or not len(parts[0]) or not len(parts[1]):
                continue
            a = Region(r.prim, parts[0], r.sense, r.weak)
            b = Region(r.prim, parts[1], r.sense, r.weak)
            a.facet = b.facet = r.facet
            regions[ll] = a
            labels[parts[1]] = len(regions)
            regions.append(b)
            changed = True
        if not changed:
            break
    return labels, regions


def _shortest_cut(seg, labels, ll, r, vv, seeds):
    """A region whose outlines touch at vertex vv only has to be cut once, from one outline to the
    other, for each piece to have a simple outline: the shortest way along the mesh's edges, not
    through any other outline. The floor keeps nearly all of itself as one face; the cut usually
    takes off a small wedge in the cusp beside the touch (Rak Uni: 3 mm beside a standoff tangent
    to the wall, where cutting half way between the fans took the floor apart in three, along
    53 mm of its triangles' edges). Returns the two parts, or None when no such cut exists."""
    import heapq
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    faces = np.asarray(r.faces)
    topo, nb, V = seg.topo, seg.nb, seg.V
    he = (3 * faces[:, None] + np.arange(3)).ravel()
    a, b = topo.he_from[he], topo.he_to[he]
    other = nb[np.repeat(faces, 3), np.tile(np.arange(3), len(faces))]
    inner = (other >= 0) & (labels[np.maximum(other, 0)] == ll)
    # the outlines, with the touching vertex taken out: the two it joined fall apart
    keep = ~inner & (a != vv) & (b != vv)
    ids, inv = np.unique(np.r_[a[~inner], b[~inner]], return_inverse=True)
    m = int((~inner).sum())
    A, B = inv[:m], inv[m:]
    kept = keep[~inner]
    n, comp = connected_components(coo_matrix((np.ones(int(kept.sum())), (A[kept], B[kept])), shape=(len(ids), len(ids))), directed=False)
    where = {int(v): i for i, v in enumerate(ids)}
    if int(vv) not in where:
        return None
    me = where[int(vv)]
    at = {int(comp[x]) for x, y in zip(A, B) if y == me} | {int(comp[y]) for x, y in zip(A, B) if x == me}
    at.discard(int(comp[me]))
    if len(at) != 2:
        return None
    src, dst = sorted(at)
    bound = {int(v): int(comp[i]) for v, i in where.items() if v != int(vv)}
    # shortest path over the region's inner edges
    adj = {}
    for x, y in zip(a[inner], b[inner]):
        x, y = int(x), int(y)
        if x < y:
            L = float(np.linalg.norm(V[x] - V[y]))
            adj.setdefault(x, []).append((y, L))
            adj.setdefault(y, []).append((x, L))
    dist = {v: 0.0 for v, c in bound.items() if c == src}
    back = {}
    heap = [(0.0, v) for v in dist]
    heapq.heapify(heap)
    end = None
    while heap:
        d, x = heapq.heappop(heap)
        if d > dist[x]:
            continue
        if bound.get(x) == dst:
            end = x
            break
        for y, L in adj.get(x, ()):
            # (not along the outline it starts from, and not through any other outline or the touch)
            if y == int(vv) or bound.get(y, dst) != dst:
                continue
            if d + L < dist.get(y, np.inf):
                dist[y] = d + L
                back[y] = x
                heapq.heappush(heap, (d + L, y))
    if end is None:
        return None
    cut = set()
    x = end
    while x in back:
        cut.add((min(x, back[x]), max(x, back[x])))
        x = back[x]
    # the pieces either side of it
    member = set(map(int, faces))
    seen = {int(seeds[0])}
    stack = [int(seeds[0])]
    while stack:
        f = stack.pop()
        for k in range(3):
            g = int(nb[f, k])
            if g < 0 or g not in member or g in seen:
                continue
            e = (int(topo.he_from[3 * f + k]), int(topo.he_to[3 * f + k]))
            if (min(e), max(e)) in cut:
                continue
            seen.add(g)
            stack.append(g)
    if int(seeds[1]) in seen:
        return None
    first = np.fromiter(seen, dtype=np.int64)
    rest = np.setdiff1d(faces, first)
    # (a piece with no size to speak of can't be a face: cutting half way between the fans is
    # then better; Solar Panel Bracket Large had a wedge of one zero-area triangle)
    for part in (first, rest):
        if _too_small_for_face(seg, labels, part, width_k=1.0):
            return None
    # (a piece of one triangle is a real face here: it must not be absorbed back, or the pinch returns)
    for part in (first, rest):
        if len(part) == 1:
            seg.cusps = getattr(seg, "cusps", set()) | {int(part[0])}
    return [first, rest]


def _half_turns(r, p, cen):
    """A cylinder, cone or torus face that wraps around its axis and touches
    itself at point p is cut into two halves by the angle around the axis,
    starting at p: each half spans about half a turn, which leaves room for
    the surface's seam (a face that wraps almost all the way round gets its
    seam right at the point where it touches itself, and comes out
    invalid). None when the halves wouldn't each be one piece."""
    prim = r.prim
    o = {"cylinder": "a", "cone": "apex", "torus": "c"}[prim.kind]
    o, d = getattr(prim, o), prim.d
    u, v = perp_basis(d)

    def ang(X):
        rel = X - o
        return np.arctan2(rel @ v, rel @ u)

    t = np.mod(ang(cen[r.faces]) - ang(p[None])[0], 2 * np.pi)
    half = t < np.pi
    parts = [r.faces[half], r.faces[~half]]
    if min(len(parts[0]), len(parts[1])) == 0:
        return None
    return parts


FIT_WEIGHT = 30         # border-straightening cut: a triangle moved to the surface it fits a tolerance worse costs this (an edge: ~100; 100 sent test13 faceted)
SLIVER_HEIGHT = 0.05    # tolerances: a triangle this low over its longest edge has no surface of its own (0.01 missed Solar Panel Bracket's)
TURN_SPLIT = True       # cut surfaces winding over a turn into one face a turn
TURN_SNAP = False       # move a cut's corners onto its meridian (off: on the owner's n-mount it made the cut cone pieces stray from the mesh, 231 faces against 193 without it)
TURN_GAP_DEG = 15.0     # degrees: a region whose triangles leave a gap this wide round its axis is under one turn
TURN_SLACK = 0.3        # radians: a boundary loop running further than a turn plus this winds more than once
TURN_CUTS = 72          # meridians tried for the cut, evenly round the axis
MIN_TURN_DEG = 20.0     # degrees: a piece spanning less is a sliver, joined to the piece beside it
TURN_AREA_SHARE = 0.25  # of a full turn's area: the cut avoids leaving a piece holding less (a band thinned to its runout)


CURVED_KINDS = ("cylinder", "cone", "sphere", "torus")


def _axis_of(prim):
    o = {"cylinder": "a", "cone": "apex", "torus": "c"}[prim.kind]
    return np.asarray(getattr(prim, o), dtype=np.float64), np.asarray(prim.d, dtype=np.float64)


def split_turns(seg, labels, regions):
    """A cylinder, cone or torus region that winds more than one turn round its
    axis (the strip of cone between a screw's thread at its tapered tip: 2.5
    turns on the owner's n-mount) has a boundary that overlaps itself in the
    surface's parameters, so its face is invalid. CAD makes one face per turn
    (the n-mount's designer: 360 + 360 + 90 degrees), and so is it cut here:
    at the meridian that crosses the fewest of its triangles, by the turn each
    triangle is on, counted along the region's own triangles (the angle
    unwrapped from one to the next: the n-mount's strip also touches itself
    one turn on, which a cut along the meridian alone leaves joined). Each
    piece keeps the surface; the edge between two pieces is laid on it
    (CADAssembler._on_surface_edge). A sliver of a last turn joins the piece
    beside it. Only regions whose boundary runs more than a turn are cut: a
    band round the axis gets its seam (plan_seams)."""
    cen = None
    cands = []
    for ri, r in enumerate(regions):
        if r.kind not in PERIODIC or len(r.faces) < 3:
            continue
        if cen is None:
            cen = seg.V[seg.F].mean(1)
        o, d = _axis_of(r.prim)
        u, v = perp_basis(d)
        rel = cen[r.faces] - o
        ang = np.arctan2(rel @ v, rel @ u)
        a = np.sort(ang)
        if np.diff(np.r_[a, a[0] + 2 * np.pi]).max() > np.radians(TURN_GAP_DEG):
            continue
        cands.append((ri, o, u, v, ang))
    if not cands:
        return labels, regions
    rg = RegionGraph(seg.V, seg.F, labels, seg.topo)
    labels = labels.copy()
    regions = list(regions)
    for ri, o, u, v, ang in cands:
        multi = False
        for loop in rg.region_loops[ri]:
            vs = rg.loop_vertices(loop)
            P = seg.V[vs + vs[:1]] - o
            w = np.unwrap(np.arctan2(P @ v, P @ u))
            # (how far the loop travels round beyond its net winding: a full ring winds once
            # and travels about once, more only by the width of a notch in its border,
            # which counted as a second turn cut two of test17's plain cylinders in four;
            # a helical strip travels 2.5 turns and comes back to a net 0)
            if np.ptp(w) - abs(w[-1] - w[0]) > 2 * np.pi + TURN_SLACK:
                multi = True
                break
        if not multi:
            continue
        r = regions[ri]
        cut = _turn_pieces(seg, r.faces, o, u, v, ang)
        if cut is None:
            continue
        parts, uc = cut
        x = np.cos(uc) * u + np.sin(uc) * v
        a = Region(r.prim, parts[0], r.sense, r.weak)
        a.facet, a.cut = r.facet, x
        regions[ri] = a
        for p in parts[1:]:
            b = Region(r.prim, p, r.sense, r.weak)
            b.facet, b.cut = r.facet, x
            labels[p] = len(regions)
            regions.append(b)
    return labels, regions


def _turn_pieces(seg, faces, o, u, v, ang):
    """(pieces, cut angle) of a region winding more than a turn, one piece a
    turn (see split_turns), or None when it doesn't come apart."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    n = len(faces)
    idx = -np.ones(len(seg.F), dtype=np.int64)
    idx[faces] = np.arange(n)
    nb = seg.nb[faces]
    I = np.repeat(np.arange(n), 3)
    J = np.where(nb.reshape(-1) >= 0, idx[np.maximum(nb.reshape(-1), 0)], -1)
    keep = J > I
    I, J = I[keep], J[keep]
    # the angle unwrapped along a spanning tree of the region's triangles
    adj = [[] for _ in range(n)]
    for i, j in zip(I.tolist(), J.tolist()):
        adj[i].append(j)
        adj[j].append(i)
    th = np.full(n, np.nan)
    for s in range(n):
        if not np.isnan(th[s]):
            continue
        th[s] = ang[s]
        stack = [s]
        while stack:
            i = stack.pop()
            for j in adj[i]:
                if np.isnan(th[j]):
                    th[j] = th[i] + _wrap(ang[j] - ang[i])
                    stack.append(j)
    # the cut: the meridian crossing the fewest triangles, preferring one that
    # leaves no sliver of a turn, and then one that leaves no thin piece. A
    # band of many turns has two end pieces whose angles add up to its
    # fractional turn (or that and a turn) wherever it is cut; a thread's crest
    # or root band narrows to nothing at its runout, so an end piece there can
    # span past MIN_TURN_DEG and still hold a few percent of a turn's area
    # (mppt's M3 holes: 23 degrees, 8 triangles, 4%: a 0.017 mm2 face on every
    # hole). Measured on five threaded boards and nuts (183 bands cut): the
    # chosen cut left such pieces of 0.016-0.199 of a turn on 62, while on
    # every band some meridian leaves none under 0.445, and the end pieces
    # that aren't a thinned runout hold 0.29 or more. TURN_AREA_SHARE sits in
    # that gap. It only moves the cut among the meridians already tried, so
    # it never joins or drops anything and no piece passes a turn; where every
    # meridian leaves a thin piece the choice is as before.
    T = seg.V[seg.F[faces]] - o
    ta = np.arctan2(T @ v, T @ u)
    tri_area = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
    span = np.radians(MIN_TURN_DEG)
    best = None
    for uc in np.arange(TURN_CUTS) * (2 * np.pi / TURN_CUTS):
        rel = _wrap(ta - uc)
        cross = int(((rel.min(1) < 0) & (rel.max(1) > 0) & (np.ptp(rel, 1) < np.pi)).sum())
        turn = np.floor((th - uc) / (2 * np.pi)).astype(np.int64)
        ks = np.unique(turn)
        spans = np.array([np.ptp(th[turn == k]) for k in ks])
        areas = np.array([tri_area[turn == k].sum() for k in ks])
        sliver = bool((spans < span).any())
        full = areas[spans > 2 * np.pi - span]
        ref = float(np.median(full)) if len(full) else float(areas.max())
        thin = bool((areas < TURN_AREA_SHARE * ref).any())
        key = (sliver, thin, cross)
        if best is None or key < best[0]:
            best = (key, turn, uc)
    _, turn, uc = best
    same = turn[I] == turn[J]
    k, comp = connected_components(coo_matrix((np.ones(int(same.sum())), (I[same], J[same])), shape=(n, n)),
                                   directed=False)
    if k < 2:
        return None
    # a sliver joins the piece it shares most edges with
    alone = set()
    for _ in range(k):
        spans = [np.ptp(th[comp == c]) if (comp == c).any() and c not in alone else np.inf for c in range(k)]
        c = int(np.argmin(spans))
        if spans[c] >= span:
            break
        across = (comp[I] != comp[J]) & ((comp[I] == c) | (comp[J] == c))
        other = np.where(comp[I[across]] == c, comp[J[across]], comp[I[across]])
        if not len(other):
            alone.add(c)        # (a piece of the region touching no other)
            continue
        comp[comp == c] = int(np.bincount(other).argmax())
    pieces = [faces[comp == c] for c in np.unique(comp)]
    return (pieces, float(uc)) if len(pieces) > 1 else None


def _plane_edges_measured(shape):
    """An edge on a plane has no curve on that face for SameParameter to measure, so nothing covers how
    far it stands off the plane, and the check then fails the face: on Rak Uni one 10 mm line, tolerance
    1e-4, stood 0.00016 mm off a 3,054 mm2 floor, which became B-spline patches for it. Its tolerance
    becomes that distance, measured, and no more: a padded tolerance hides real crossings from
    the check. An edge whose tolerance already covers the distance keeps it."""
    from OCP.BRep import BRep_Builder
    from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Plane
    from OCP.TopAbs import TopAbs_FACE

    builder = BRep_Builder()
    faces = TopExp_Explorer(shape, TopAbs_FACE)
    while faces.More():
        face = TopoDS.Face(faces.Current())
        faces.Next()
        surface = BRepAdaptor_Surface(face)
        if surface.GetType() != GeomAbs_Plane:
            continue
        plane = surface.Plane()
        edges = TopExp_Explorer(face, TopAbs_EDGE)
        while edges.More():
            edge = TopoDS.Edge(edges.Current())
            edges.Next()
            if BRep_Tool.Degenerated_s(edge):
                continue
            curve = BRepAdaptor_Curve(edge)
            a, b = curve.FirstParameter(), curve.LastParameter()
            off = max(plane.Distance(curve.Value(a + (b - a) * i / PLANE_EDGE_SAMPLES)) for i in range(PLANE_EDGE_SAMPLES + 1))
            if off > BRep_Tool.Tolerance_s(edge):
                builder.UpdateEdge(edge, off)


def _overstated_tolerances(shape, tol):
    """SameParameter can state a short arc's tolerance at about its radius, though it lies on its faces
    (Rak N: an arc 2.3 mm long, radius 75 mm, stated 73 mm, measured under 0.05). Spread to its corners,
    that hides or makes crossings on every face those corners touch. An edge stated beyond OVERSTATED
    tolerances takes what is measured against each face it bounds, and its corners what their edges need."""
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.GeomAPI import GeomAPI_ProjectPointOnSurf
    from OCP.ShapeFix import ShapeFix_ShapeTolerance
    from OCP.TopAbs import TopAbs_FACE, TopAbs_VERTEX

    limit = OVERSTATED * tol
    # (BRep_Builder can only raise a tolerance)
    setter = ShapeFix_ShapeTolerance()
    worst = {}
    found = []
    found_at = _ShapeMap()      # (EFF_TOL_PROJECT: the same edges, found by IsSame through a map)
    faces = TopExp_Explorer(shape, TopAbs_FACE)
    while faces.More():
        face = TopoDS.Face(faces.Current())
        faces.Next()
        surface = None
        edges = TopExp_Explorer(face, TopAbs_EDGE)
        while edges.More():
            edge = TopoDS.Edge(edges.Current())
            edges.Next()
            if BRep_Tool.Tolerance_s(edge) <= limit or BRep_Tool.Degenerated_s(edge):
                continue
            if surface is None:
                surface = BRep_Tool.Surface_s(face)
                proj = None
            curve = BRepAdaptor_Curve(edge)
            a, b = curve.FirstParameter(), curve.LastParameter()
            off = 0.0
            for i in range(PLANE_EDGE_SAMPLES + 1):
                q = curve.Value(a + (b - a) * i / PLANE_EDGE_SAMPLES)
                if _TOL_PROJECT:
                    # (EFF_TOL_PROJECT: one projector a face, set up once on the surface's own bounds as the
                    # one-point constructor does, then asked point by point: the same search without setting it up
                    # anew for every point; 57 s of 00006231's 610 s, review 3 finding 4)
                    if proj is None:
                        u0, u1, v0, v1 = surface.Bounds()
                        proj = GeomAPI_ProjectPointOnSurf()
                        proj.Init(surface, u0, u1, v0, v1)
                    proj.Perform(q)
                    pr = proj
                else:
                    pr = GeomAPI_ProjectPointOnSurf(q, surface)
                if pr.NbPoints():
                    off = max(off, pr.LowerDistance())
            if _TOL_PROJECT:
                k = found_at.FindIndex(edge) - 1 if found_at.Contains(edge) else None
                if k is None:
                    found_at.Add(edge)
            else:
                k = next((j for j, e in enumerate(found) if e.IsSame(edge)), None)
            if k is None:
                found.append(edge)
                k = len(found) - 1
            worst[k] = max(worst.get(k, 0.0), off)
    for k, off in worst.items():
        setter.SetTolerance(found[k], max(off, 1e-7), TopAbs_EDGE)
    if not found:
        return
    # the corners of those edges: as far as any edge's end there, plus that edge's tolerance
    corners = []
    corner_at = _ShapeMap()
    for edge in found:
        vs = TopExp_Explorer(edge, TopAbs_VERTEX)
        while vs.More():
            v = TopoDS.Vertex(vs.Current())
            vs.Next()
            if _TOL_PROJECT:
                if not corner_at.Contains(v):
                    corner_at.Add(v)
                    corners.append(v)
            elif not any(c.IsSame(v) for c in corners):
                corners.append(v)
    need = [0.0] * len(corners)
    edges = TopExp_Explorer(shape, TopAbs_EDGE)
    while edges.More():
        edge = TopoDS.Edge(edges.Current())
        edges.Next()
        if BRep_Tool.Degenerated_s(edge):
            continue
        curve = BRepAdaptor_Curve(edge)
        ends = (curve.Value(curve.FirstParameter()), curve.Value(curve.LastParameter()))
        vs = TopExp_Explorer(edge, TopAbs_VERTEX)
        while vs.More():
            v = TopoDS.Vertex(vs.Current())
            vs.Next()
            if _TOL_PROJECT:
                k = corner_at.FindIndex(v) - 1 if corner_at.Contains(v) else None
            else:
                k = next((j for j, c in enumerate(corners) if c.IsSame(v)), None)
            if k is not None:
                p = BRep_Tool.Pnt_s(v)
                need[k] = max(need[k], min(p.Distance(ends[0]), p.Distance(ends[1])) + BRep_Tool.Tolerance_s(edge))
    for v, t in zip(corners, need):
        setter.SetTolerance(v, max(t, 1e-7), TopAbs_VERTEX)


_PCURVE_CHECK = _os.environ.get("DESIGN_PCURVE_CHECK") == "1"
PCURVE_CHECK_POINTS = 101   # points along an edge at which its curve on a face is checked against its 3D curve


def _pcurve_stray(e, face, n=PCURVE_CHECK_POINTS):
    """The largest distance between an edge's 3D curve and the surface at its curve on ``face``, at n points (each
    curve's own range mapped onto the other's)."""
    from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Curve2d, BRepAdaptor_Surface

    c3, c2 = BRepAdaptor_Curve(e), BRepAdaptor_Curve2d(e, face)
    S = BRepAdaptor_Surface(face, False)
    a, b = c3.FirstParameter(), c3.LastParameter()
    a2, b2 = c2.FirstParameter(), c2.LastParameter()
    worst = 0.0
    for k in range(n):
        t = k / (n - 1)
        q = c2.Value(a2 + t * (b2 - a2))
        worst = max(worst, c3.Value(a + t * (b - a)).Distance(S.Value(q.X(), q.Y())))
    return worst


def _redraw_pcurve(B, e, face, n=PCURVE_CHECK_POINTS, strayed=None):
    """Draws an edge's curve on ``face`` again where it strays from the 3D curve beyond the edge's tolerance: the 3D
    curve's points projected onto the surface one after another, then interpolated on the edge's own parameters (see
    probes/patch_pcurvecheck90.py). True if the new curve was kept."""
    lim = BRep_Tool.Tolerance_s(e)
    # (DESIGN_PCURVE_GATE: judged between the points too, as the redraw itself is. 00005019's swept halves: their long
    # edges' curves strayed 0.0925 and 0.0911 mm at 101 points, under tolerances of 0.111 and 0.137 that the face's
    # builder had raised to cover them, and 0.116 and 0.120 between, over them: never redrawn, and the faces failed
    # BRepCheck; freeform/profile/EDGE_STRAYS.md)
    st0 = _pcurve_stray(e, face, 4 * (n - 1) + 1 if _PCURVE_GATE else n)
    if st0 <= lim:
        return False
    if strayed is not None:
        strayed.append(e)       # (a redraw was tried: the face can have changed)
    m = n
    dbg = _os.environ.get("DESIGN_PCURVE_DEBUG") and st0 > 0.02
    tries = []
    for _ in range(PCURVE_MORE_ROUNDS + 1 if _PCURVE_MORE else 1):
        kept = _redraw_through(B, e, face, m, lim)
        tries.append((m, kept))
        if kept is not None:
            if dbg:
                print(f"PCURVEDBG stray {st0:.4f} tol {lim:.5f}: {tries}; now stray {_pcurve_stray(e, face, 401):.4f} tol {BRep_Tool.Tolerance_s(e):.5f}", flush=True)
            return kept
        m = 4 * (m - 1) + 1
    if dbg:
        print(f"PCURVEDBG stray {st0:.4f} tol {lim:.5f}: {tries}", flush=True)
    return False


_PCURVE_MORE = _os.environ.get("DESIGN_PCURVE_MORE") == "1"     # design-intent switch (patch 98)
_PCURVE_GAP_COVER = _os.environ.get("DESIGN_PCURVE_GAP_COVER") == "1"   # (profile surfaces) a small stand-off of the 3D curve is covered, not a refusal
_PCURVE_GATE = _os.environ.get("DESIGN_PCURVE_GATE") == "1"   # (profile surfaces) the redraw's gate judged between its points too
PCURVE_GAP_COVER = 2.0      # edge tolerances: a 3D curve this far off the surface still gets a curve on it, its tolerance raised to cover the gap
PCURVE_MORE_ROUNDS = 2      # times a refused redraw is drawn again through four times as many points (101 -> 401 -> 1601)


def _redraw_through(B, e, face, n, lim):
    """One redraw of an edge's curve on ``face`` through n points of the edge (see _redraw_pcurve): True if kept,
    False if refused for good, None if refused only because it strays between its points."""
    from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Curve2d, BRepAdaptor_Surface
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.collections import HArray1_double, HArray1_gp_Pnt2d
    from OCP.gp import gp_Pnt, gp_Vec
    from OCP.Geom2dAPI import Geom2dAPI_Interpolate
    from OCP.ShapeAnalysis import ShapeAnalysis_Surface

    # (judged between the drawing points too: a curve drawn through n points checked at the same n points passes by
    # construction, and an interpolant can swing between them; third form, ref 140: with the check at the drawing
    # points a 260 mm2 freeform face no longer followed the mesh and was split, 24 -> 34 freeform patches)
    check = 4 * (n - 1) + 1
    before = _pcurve_stray(e, face, check)
    c3, c2 = BRepAdaptor_Curve(e), BRepAdaptor_Curve2d(e, face)
    a, b = c3.FirstParameter(), c3.LastParameter()
    a2, b2 = c2.FirstParameter(), c2.LastParameter()
    old = BRep_Tool.CurveOnSurface_s(e, face, 0.0, 0.0)
    if old is None or b - a <= 0:
        return False
    sas = ShapeAnalysis_Surface(BRep_Tool.Surface_s(face))
    prev = c2.Value(a2)
    pts, par = HArray1_gp_Pnt2d(1, n), HArray1_double(1, n)
    gmax = 0.0
    lim0 = lim
    for k in range(n):
        t = a + (b - a) * k / (n - 1)
        uv = sas.NextValueOfUV(prev, c3.Value(t), 1e-9)
        gmax = max(gmax, sas.Gap())
        if sas.Gap() > (PCURVE_GAP_COVER * lim if _PCURVE_GAP_COVER else lim):
            return False        # (the 3D curve itself is off the surface here: no curve on it can hold it)
        pts.SetValue(k + 1, uv)
        par.SetValue(k + 1, t)
        prev = uv
    if _PCURVE_GAP_COVER and gmax > lim:
        # (DESIGN_PCURVE_GAP_COVER) the 3D curve stands a little off this surface (it was fitted along the mesh's
        # border and is shared with the neighbour): the curve on the face is drawn at the nearest points, and the edge's
        # tolerance covers the gap, as _bounded_face intends for a swept face. 00005019 and 00001910: swept faces failed
        # with their 3D curves 0.0045-0.0064 mm off against a tolerance of 0.0043, every redraw refused here
        # (freeform/profile/EDGE_STRAYS.md).
        lim = 1.5 * gmax
    it = Geom2dAPI_Interpolate(pts, par, False, 1e-9)
    it.Perform()
    if not it.IsDone():
        return False
    new = it.Curve()
    # (the new curve must end where the old one did in (u, v): on a periodic surface a curve drawn on from the start
    # can come round the other way and no longer meet the next edge of the outline; ref 133's tori, second form's
    # first trial: six tori invalid that were not before)
    S = BRepAdaptor_Surface(face, False)
    for t_new, t_old in ((a, a2), (b, b2)):
        q_old, q_new = c2.Value(t_old), new.Value(t_new)
        p_, du, dv = gp_Pnt(), gp_Vec(), gp_Vec()
        S.D1(q_old.X(), q_old.Y(), p_, du, dv)
        uvtol = 10.0 * lim / max(min(du.Magnitude(), dv.Magnitude()), 1e-12)
        if abs(q_new.X() - q_old.X()) > uvtol or abs(q_new.Y() - q_old.Y()) > uvtol:
            return False
    valid_before = BRepCheck_Analyzer(face).IsValid()
    B.UpdateEdge(e, new, face, lim)
    B.Range(e, face, a, b)
    after = _pcurve_stray(e, face, check)
    # (and the face must be no worse for it)
    if after <= lim and after < before and (BRepCheck_Analyzer(face).IsValid() or not valid_before):
        return True
    B.UpdateEdge(e, old, face, lim0)
    B.Range(e, face, a2, b2)
    # (refused because it strays between its points: more points can help, patch 98)
    return None if after > lim else False




def _redraw_strays(shape):
    """Every edge of a face that is not a plane whose curve on that face strays from its 3D curve beyond its
    tolerance, drawn again (_redraw_pcurve). Returns how many were redrawn."""
    from OCP.BRep import BRep_Builder
    from OCP.Geom import Geom_Plane
    from OCP.TopAbs import TopAbs_FACE

    B = BRep_Builder()
    done = 0
    exf = TopExp_Explorer(shape, TopAbs_FACE)
    while exf.More():
        f = TopoDS.Face(exf.Current())
        exf.Next()
        if isinstance(BRep_Tool.Surface_s(f), Geom_Plane):
            continue
        # (EFF_PCURVE_KEEP: a face with these very bytes was found with no edge curve straying past its tolerance, so
        # looking again would change nothing; the rounds bring most faces back unchanged)
        key = None
        if _PCURVE_KEEP:
            key = _face_key(f)
            if key in _cache["clean"]:
                _cache["n"]["faces kept with no stray edge curve"] += 1
                continue
            _cache["n"]["faces looked at for stray edge curves"] += 1
        strayed = []
        exe = TopExp_Explorer(f, TopAbs_EDGE)
        while exe.More():
            e = TopoDS.Edge(exe.Current())
            exe.Next()
            if BRep_Tool.Degenerated_s(e) or BRep_Tool.IsClosed_s(e, f):
                continue
            if _os.environ.get("DESIGN_PCURVE_DEBUG"):
                s401 = _pcurve_stray(e, f, 401)
                if s401 > 0.05:
                    print(f"PCURVEDBG2 edge: stray at 401 points {s401:.4f}, at 101 {_pcurve_stray(e, f, 101):.4f}, tolerance {BRep_Tool.Tolerance_s(e):.5f}", flush=True)
            try:
                done += _redraw_pcurve(B, e, f, strayed=strayed)
            except Exception as fault:
                faults.caught(fault)
                strayed.append(None)
        if key is not None and not strayed:
            _cache["clean"].add(key)
    return done


def _settle_tolerances(shape, tol):
    """Let OpenCASCADE measure how far each edge really is from its faces
    and raise tolerances to match (standard healing step). On some short
    arcs this over-estimates in memory; STEP files carry no tolerances, so
    the written geometry is unaffected (every result is re-read in tests)."""
    try:
        BRepLib.SameParameter_s(shape, max(tol * 0.01, 1e-7), True)
        # an edge it gives up on keeps its flag unset, which alone makes
        # its faces invalid (a printed mount: 3 of its 13 broken faces);
        # ShapeFix settles those, without raising their tolerance
        ex = TopExp_Explorer(shape, TopAbs_EDGE)
        while ex.More():
            e = TopoDS.Edge(ex.Current())
            if not BRep_Tool.SameParameter_s(e):
                ShapeFix_Edge().FixSameParameter(e)
            ex.Next()
        if _PCURVE_CHECK:
            _redraw_strays(shape)
    except Exception as fault:
        faults.caught(fault)
    # (apart: one edge OpenCASCADE can't settle, gp_Dir2d of zero length on Rak Uni, stops the above,
    # and the rest must still hold)
    try:
        _plane_edges_measured(shape)
        BRepLib.UpdateTolerances_s(shape, False)
        _overstated_tolerances(shape, tol)
    except Exception as fault:
        faults.caught(fault)


CUT_CLEARANCE = 2.0     # tolerances: a straight cut across a plane stays this far from everything else on it
READ_BOX_MARGIN = 0.05  # mm: how far a face's box may grow through a STEP file and still be that face's
PINCH_AGAIN = 3         # times build() looks for pinched regions again after the slivers have moved
CELL_SLIVER = 2.0       # tolerances: a freeform cell's mean width (2 x area / outline) at most this is a sliver
CELL_SLIVER_TRIS = 16   # triangles: only small cells count (a long narrow strip of many is a fillet)


def _handed_distance(prim, d):
    """How far a triangle stands off a surface it is being handed to (d), infinite for a
    designed plane it doesn't lie on: on Rak N-USB a sliver 0.157 mm off a clean 605 mm2 wall was
    handed to it for lack of anything nearer, the wall's hole bulged that far, and the wall read
    back valid but couldn't be meshed. Left over, such a triangle stays a freeform piece."""
    near = getattr(prim, "on_design", None)
    return np.inf if near is not None and d > near else d


def _demote(seg, labels, regions, bad, split_more=False, facet=(), strict=()):
    """Replace regions in ``bad`` by freeform B-spline cells. Tiny ones
    (about the size of the tolerance, too small for a valid face of their
    own) hand their triangles to the neighbouring surface that fits them
    best instead. Regions in ``facet`` (freeform cells that still don't
    follow the mesh) become flat faces made from their own triangles, which
    follow it exactly."""
    bad = set(bad) | set(facet)
    facet = set(facet)
    tiny = {r for r in bad if _too_small_for_face(seg, labels, regions[r].faces)}
    keep = [r for r in range(len(regions)) if r not in bad]
    new_regions = [regions[r] for r in keep]
    new_labels = np.full_like(labels, -1)
    for i, r in enumerate(keep):
        new_labels[regions[r].faces] = i
    pending = [int(f) for r in tiny for f in regions[r].faces]
    added = {}
    for _ in range(8):
        left = []
        for f in pending:
            # only a neighbour whose surface holds the triangle within the tolerance
            # (corners, edge midpoints and centre, like _absorb_isolated_fragments): the
            # nearest neighbour at any distance took a tiny plane region 0.52 mm off and
            # then a tiny freeform region 11 mm off into Rak N's spindle torus (R 0.55, r
            # 1.88), whose face then wrapped the whole tube and stood 3.4 mm off the
            # mesh, and the part was saved as flat facets. What fits no neighbour goes
            # the way of the rest below (freeform cells, and flat facets at the end).
            best, bd = -1, seg.tol
            for g in seg.nb[f]:
                rr = new_labels[g] if g >= 0 else -1
                if rr < 0 or rr == best:
                    continue
                d = _handed_distance(new_regions[rr].prim, float(seg._gap(new_regions[rr].prim, np.array([f])).max()))
                if d <= bd:
                    best, bd = rr, d
            if best >= 0:
                new_labels[f] = best
                added.setdefault(best, []).append(f)
            else:
                left.append(f)
        if len(left) == len(pending):
            break
        pending = left
    for rr, fs in added.items():
        old = new_regions[rr]
        reg = Region(old.prim, np.concatenate([old.faces, np.asarray(fs, dtype=np.int64)]), old.sense, old.weak)
        reg.facet = old.facet
        reg.cut = old.cut
        new_regions[rr] = reg
    rest = [r for r in bad if r not in tiny]
    if pending:
        rest.append(None)
    for r in rest:
        faces = regions[r].faces if r is not None else np.asarray(pending, dtype=np.int64)
        if r in facet:
            for cell in _flat_facets(seg, faces, flat=FACET_FLAT if r in strict else FACET_GROUP):
                new_labels[cell.faces] = len(new_regions)
                new_regions.append(cell)
            continue
        cells = fit_freeform_cells(seg, faces)
        if split_more and len(cells) == 1 and len(faces) > 2:
            from .freeform import _geodesic_split

            cen = seg.V[seg.F].mean(1)
            cells = []
            for p in _geodesic_split(faces, cen, seg.nb, 2):
                cells.extend(fit_freeform_cells(seg, p))
        for cell in cells:
            new_labels[cell.faces] = len(new_regions)
            new_regions.append(cell)
    return _slivers_to_neighbours(seg, new_labels, new_regions)


def _parts_cover(reg):
    """Whether a pooled region's pieces still make up exactly its faces (else nothing to go back to)."""
    if not reg.parts:
        return False
    own = np.sort(np.asarray(reg.faces, dtype=np.int64))
    theirs = np.sort(np.concatenate([np.asarray(p.faces, dtype=np.int64) for p in reg.parts]))
    return own.size == theirs.size and bool((own == theirs).all())


def _unpool(labels, regions, back):
    """The regions in `back` (pooled surfaces) replaced by the pieces they were made of, at the end of the list,
    with the labels to match. The regions before them keep their order; those after move down."""
    keep = [r for r in range(len(regions)) if r not in back]
    out = [regions[r] for r in keep]
    for r in sorted(back):
        for part in regions[r].parts:
            piece = Region(part.prim, np.asarray(part.faces, dtype=np.int64), part.sense, part.weak)
            piece.facet, piece.parts, piece.cut, piece.pooled = part.facet, part.parts, part.cut, part.pooled
            out.append(piece)
    new_labels = np.full_like(labels, -1)
    for i, reg in enumerate(out):
        new_labels[np.asarray(reg.faces, dtype=np.int64)] = i
    return new_labels, out


def _renumbered(rs, back):
    """Region numbers in `rs` after _unpool removed those in `back`: each falls by the number removed before it."""
    gone = sorted(back)
    return {r - sum(1 for g in gone if g < r) for r in rs if r not in back}


def _slivers_to_neighbours(seg, labels, regions):
    """A freeform cell thinner than CELL_SLIVER tolerances gives its triangles to the neighbours
    that fit them best. Its surface spans only those few long, narrow triangles and can't reach
    the outline it shares: on Rak N four of them made a face 0.25 x 1.3 mm with an edge wandering
    8 mm off it; OpenCASCADE raised the tolerances to 8 and 31 mm to cover that, they spread to
    the corners around, and the file read back as two faces or crashed the reader (2026-11-02)."""
    drop = [r for r, reg in enumerate(regions) if reg.kind == "freeform" and len(reg.faces) <= CELL_SLIVER_TRIS
            and _too_small_for_face(seg, labels, reg.faces, area_k=0.0, width_k=CELL_SLIVER)]
    if not drop:
        return labels, regions
    gone = set(drop)
    pending = [int(f) for r in drop for f in regions[r].faces]
    labels = labels.copy()
    labels[pending] = -1
    added = {}
    for _ in range(8):
        left = []
        for f in pending:
            best, bd = -1, np.inf
            for g in seg.nb[f]:
                rr = labels[g] if g >= 0 else -1
                if rr < 0 or rr in gone or rr == best:
                    continue
                d = _handed_distance(regions[rr].prim, float(regions[rr].prim.distance(seg.V[seg.F[f]]).max()))
                if d < bd:
                    best, bd = rr, d
            if best >= 0:
                labels[f] = best
                added.setdefault(best, []).append(f)
            else:
                left.append(f)
        if len(left) == len(pending):
            break
        pending = left
    if pending:     # (nothing around to take them: as they were)
        return labels_restored(labels, regions, drop, pending, added)
    out = []
    index = {}
    for r, reg in enumerate(regions):
        if r in gone:
            continue
        if r in added:
            new = Region(reg.prim, np.concatenate([reg.faces, np.asarray(added[r], dtype=np.int64)]), reg.sense, reg.weak)
            new.facet, new.parts, new.cut = reg.facet, reg.parts, reg.cut
            reg = new
        index[r] = len(out)
        out.append(reg)
    new_labels = np.full_like(labels, -1)
    for i, reg in enumerate(out):
        new_labels[reg.faces] = i
    return new_labels, out


def labels_restored(labels, regions, drop, pending, added):
    """_slivers_to_neighbours when some triangles had nowhere to go: every region as it came in."""
    for r in drop:
        labels[regions[r].faces] = r
    return labels, regions


def _facets_ok(seg, faces, max_tris=2000, area_k=25.0):
    """Whether a region can become flat faces from its own triangles: not
    too many of them, and on average big enough that a face of one or two
    triangles isn't a sliver (see _too_small_for_face)."""
    faces = np.asarray(faces)
    return 0 < len(faces) <= max_tris and float(seg.fa[faces].mean()) >= area_k * seg.tol ** 2


def _flat_facets(seg, faces, max_deg=0.5, flat=FACET_GROUP):
    """The triangles of ``faces`` as flat faces: neighbouring triangles that
    lie in one plane (within ``max_deg`` and a tenth of the tolerance)
    share a face. Exactly the mesh, so always a faithful last resort."""
    from .fitting import Plane

    faces = np.asarray(faces, dtype=np.int64)
    member = np.zeros(len(seg.F), dtype=bool)
    member[faces] = True
    group = np.full(len(seg.F), -1, dtype=np.int64)
    cos_max = np.cos(np.radians(max_deg))
    out = []
    for f0 in faces:
        if group[f0] >= 0:
            continue
        gid = len(out)
        group[f0] = gid
        stack, comp = [int(f0)], [int(f0)]
        n0 = seg.fn[f0]
        c0 = seg.V[seg.F[f0]].mean(0)
        while stack:
            f = stack.pop()
            for g in seg.nb[f]:
                if g < 0 or not member[g] or group[g] >= 0:
                    continue
                if seg.fn[g] @ n0 < cos_max:
                    continue
                if np.abs((seg.V[seg.F[g]] - c0) @ n0).max() > flat * seg.tol:
                    continue
                group[g] = gid
                stack.append(int(g))
                comp.append(int(g))
        comp = np.array(comp, dtype=np.int64)
        P = seg.V[np.unique(seg.F[comp])]
        n = (seg.fn[comp] * seg.fa[comp, None]).sum(0)
        cell = Region(Plane(P.mean(0), n if np.linalg.norm(n) > 0 else n0), comp, 1.0, False)
        cell.facet = True
        cell.prim.facet = True   # (made from its own triangles; the surface outlives region copies:
                                 # see build_cad_shell's second try)
        out.append(cell)
    return out


NO_AREA = 1e-4          # mm2: a face this small has no area to speak of (stepio.SLIVER_AREA calls it a sliver)


def _no_area(asm, seg, regions):
    """Regions whose face has (almost) no area: BRepCheck calls such a face valid
    (pod_body_top-mount, a 3-triangle plane of -1e-19 mm2), but the saved file's read-back reports it broken."""
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    out = set()
    for r, f in asm.region_faces.items():
        if r >= len(regions) or not len(regions[r].faces):
            continue
        g = GProp_GProps()
        BRepGProp.SurfaceProperties_s(f, g)
        a = float(g.Mass())
        if abs(a) < NO_AREA:
            out.add(r)
    return out


def _broken_when_saved(asm, shell=False, unmeshable=None):
    """Regions whose face is invalid once the faces are written to a STEP
    file and read back: as a loose compound, or with ``shell`` as one
    shell, as the saved file holds them (neighbours then share each edge's
    single 3D curve; a solid made of the shell reads back the same)."""
    import os
    import tempfile

    from OCP.BRep import BRep_Builder
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopoDS import TopoDS_Compound, TopoDS_Shell

    from . import stepio

    rs = sorted(asm.region_faces)
    B = BRep_Builder()
    comp = TopoDS_Shell() if shell else TopoDS_Compound()
    if shell:
        B.MakeShell(comp)
    else:
        B.MakeCompound(comp)
    for r in rs:
        B.Add(comp, asm.region_faces[r])
    fd, path = tempfile.mkstemp(suffix=".step")
    os.close(fd)
    try:
        stepio.write_step(comp, path)
        back = stepio.read_step(path)
    except Exception as fault:
        faults.caught(fault)
        return set()
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
    out = set()
    exp = TopExp_Explorer(back, TopAbs_FACE)
    got = []
    while exp.More():
        got.append(TopoDS.Face(exp.Current()))
        exp.Next()
    # The reader mends a face whose wire crosses itself by cutting it in pieces, so one broken
    # face used to change the count, and with the count the whole check was given up: Rak N's
    # 0.26 mm2 cone, read back as 4 faces, hid every other broken face in the file (on Rak N,
    # N-USB, SMA-USB and Solar, most builds; 2026-11-02). The pieces come where the face was, so
    # the faces are lined up in order, and a face that didn't come back as one is broken.
    grown = set()
    keys = _round_keys(asm) if _CHECK_KEEP and not shell else None
    pieces = _read_back_pieces([asm.region_faces[r] for r in rs], got, grown=grown,
                               keys=[keys[r] for r in rs] if keys is not None else None)
    if pieces is None:
        return set()
    owner = {}
    for k, (r, idx) in enumerate(zip(rs, pieces)):
        owner.update((j, r) for j in idx)
        if k in grown or len(idx) != 1 or not BRepCheck_Analyzer(got[idx[0]]).IsValid():
            out.add(r)
    if shell:
        from OCP.Bnd import Bnd_Box
        from OCP.BRepBndLib import BRepBndLib

        box = Bnd_Box()
        BRepBndLib.Add_s(back, box)
        if box.IsVoid():
            # (nothing came back to mesh, and so nothing to say about meshing it: an exception here ended the whole CAD attempt,
            # and tc-hotend-fan-shield went to 2,001 B-splines. The file's own read-back at the end still decides.)
            return out
        diag = box.CornerMin().Distance(box.CornerMax())
        um = {owner[i] for i in _unmeshable(back, got, diag)}
        if unmeshable is not None:
            unmeshable |= um - out
        out |= um
    return out


def _cusp_crossing(asm, r):
    """The two borders of region r (each as first and last vertex) whose exact arcs cross where they meet
    tangent, read back from a file: [] if none. Two r 3.2 chamfers on a Raspberry Pi case meet at a cusp on a
    wall; each arc, worked out from its own cone, passes the corner by 1e-7 mm to the far side, so they
    truly cross 0.0006 mm from it, a 1,773 mm2 plane reads back invalid and becomes B-spline. Fitted to
    the mesh instead, as they used to be, they don't, and only these two lose exactness."""
    import os
    import tempfile

    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.GeomAbs import GeomAbs_Circle
    from OCP.TopAbs import TopAbs_FACE

    from . import meshguard, stepio

    face = asm.region_faces.get(r)
    if face is None:
        return []
    fd, path = tempfile.mkstemp(suffix=".step")
    os.close(fd)
    try:
        stepio.write_step(face, path)
        back = stepio.read_step(path)
    except Exception as fault:
        faults.caught(fault)
        return []
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
    faces = TopExp_Explorer(back, TopAbs_FACE)
    if not faces.More():
        return []
    read = TopoDS.Face(faces.Current())
    for hit in meshguard.self_crossings([read], flag=True)[0]:
        # (the check died on this face: no cusp to fit)
        if hit.died:
            return []
        # (only a border with two circular arcs can hold the crossing looked for, so a crossing of other edges in
        # one border, or one that names no two edges, no longer stops the look at the face's other borders: a
        # thread's helical borders cross themselves read back from a file, f_long_d8_l12, 2026-11-08)
        if hit.e1 is None or hit.e2 is None or _circular_edges(hit.wire) < 2:
            continue
        e1, e2 = hit.e1, hit.e2
        c1, c2 = BRepAdaptor_Curve(e1), BRepAdaptor_Curve(e2)
        if c1.GetType() != GeomAbs_Circle or c2.GetType() != GeomAbs_Circle:
            return []
        ends = [[np.array([p.X(), p.Y(), p.Z()]) for p in (c.Value(c.FirstParameter()), c.Value(c.LastParameter()))] for c in (c1, c2)]
        if min(float(np.linalg.norm(a - b)) for a in ends[0] for b in ends[1]) > CUSP_NEAR:
            return []
        out = []
        for pair in ends:
            for loop in asm.rg.region_loops[r]:
                for cid, _ in loop:
                    c = asm.rg.chains[cid]
                    a, b = asm.V[c.verts[0]], asm.V[c.verts[-1]]
                    if (min(np.linalg.norm(a - pair[0]), np.linalg.norm(a - pair[1])) <= CUSP_NEAR
                            and min(np.linalg.norm(b - pair[0]), np.linalg.norm(b - pair[1])) <= CUSP_NEAR):
                        out.append((c.verts[0], c.verts[-1]))
        return out
    return []


def _circular_edges(wire):
    """How many of a wire's edges are circular arcs."""
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.GeomAbs import GeomAbs_Circle
    from OCP.TopAbs import TopAbs_EDGE

    n = 0
    edges = TopExp_Explorer(wire, TopAbs_EDGE)
    while edges.More():
        if BRepAdaptor_Curve(TopoDS.Edge(edges.Current())).GetType() == GeomAbs_Circle:
            n += 1
        edges.Next()
    return n


def _face_box(face):
    """(min corner, max corner) of a face's geometry, its tolerances left out."""
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib

    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(face, box, False, False)
    a, b = box.CornerMin(), box.CornerMax()
    return np.array([a.X(), a.Y(), a.Z()]), np.array([b.X(), b.Y(), b.Z()])


def _read_back_pieces(written, read, margin=READ_BOX_MARGIN, grown=None, keys=None):
    """Which faces read back from a file came from which written face, given that the reader keeps
    the order and may cut a face in pieces or leave it out: for each written face, the indices of
    its pieces in ``read``. None when the two can't be lined up that way.

    A broken face can also come back bigger than it went in (allen-key's inside-out torus, 0.6 mm
    wide written, 2 mm read back). Lined up by boxes alone, its piece then fits no face, every
    later face is left without its own, and they all count as broken until one big enough takes
    them all (33 sound faces on allen-key). So a piece that fits neither this face nor the next,
    where it covers this face's place and the piece after it fits the next face (or it is the
    last of both), is this face's, read back grown; that face's index is added to ``grown``."""
    boxes = [_face_box_cached(f, k) for f, k in zip(written, keys or [None] * len(written))]
    rd = [_face_box_cached(f) for f in read]

    def inside(j, i):
        return (rd[j][0] >= boxes[i][0] - margin).all() and (rd[j][1] <= boxes[i][1] + margin).all()

    def covers(j, i):
        return (rd[j][0] <= boxes[i][0] + margin).all() and (rd[j][1] >= boxes[i][1] - margin).all()

    out = []
    j = 0
    for i in range(len(written)):
        take = []
        while j < len(read) and inside(j, i):
            # (a piece that fits this face and the next, once this one has a piece, is the next's)
            if take and i + 1 < len(written) and inside(j, i + 1):
                break
            take.append(j)
            j += 1
        if not take and j < len(read) and covers(j, i) and not (i + 1 < len(written) and inside(j, i + 1)):
            last = i + 1 == len(written) and j + 1 == len(read)
            if last or (j + 1 < len(read) and i + 1 < len(written) and inside(j + 1, i + 1)):
                take.append(j)
                j += 1
                if grown is not None:
                    grown.add(i)
        out.append(take)
    return out if j == len(read) else None


def _unmeshable(shape, faces, diag):
    """Indices into ``faces`` (the faces of ``shape``, read back from a STEP
    file) of the faces OpenCascade can't triangulate at the fineness the app's
    preview uses, even meshed on their own. Such a
    face reads back valid, so nothing else flags it, and the preview and the
    shape check mesh it more coarsely instead; a viewer or slicer that doesn't
    retry shows a hole or a lumpy patch there (toolbox Body474: a 0.54 mm2
    torus where three rounds meet, its edges 0.012 mm off its surface,
    unmeshable up to 0.055 mm at the app's quality and shown as a crumpled pink patch). The face's
    correct neighbours, a 32 mm2 sphere that meshes down to 0.002 mm, pass."""
    from OCP.BRep import BRep_Tool
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopLoc import TopLoc_Location

    def meshed(face):
        tri = BRep_Tool.Triangulation_s(face, TopLoc_Location())
        return tri is not None and tri.NbTriangles() > 0

    from OCP.GProp import GProp_GProps
    from OCP.BRepGProp import BRepGProp

    def area(face):
        g = GProp_GProps()
        BRepGProp.SurfaceProperties_s(face, g)
        return abs(g.Mass())

    small = {i for i, f in enumerate(faces) if area(f) < SMALL_FACE * diag * diag}
    bad = set()
    for k, only in [(k, None) for k in MESH_FINE] + ([(MESH_FINE_SMALL, small)] if small else []):
        d = max(diag * k, 1e-6)
        whole = BRepBuilderAPI_Copy(shape).Shape()
        # (a face the mesher doesn't finish counts as unmeshable, at the fineness asked for; so
        # the result's coarser figure is no use here: it is the fineness asked that matters)
        stopped = meshguard.mesh(whole, d, False, 0.35, True)
        ex = TopExp_Explorer(whole, TopAbs_FACE)
        i = 0
        while ex.More() and i < len(faces):
            if i in stopped.coarse or i in stopped.unmeshed:
                if only is None or i in only:
                    bad.add(i)
            elif i not in bad and (only is None or i in only) and not meshed(TopoDS.Face(ex.Current())):
                alone = TopoDS.Face(BRepBuilderAPI_Copy(faces[i]).Shape())
                if meshguard.mesh(alone, d, False, 0.35, True) or not meshed(alone):
                    bad.add(i)
            i += 1
            ex.Next()
    return bad


def _too_small_for_face(seg, labels, faces, area_k=25.0, width_k=6.0):
    """Whether a region is too small or too thin to become a valid face of
    its own: about the size of the tolerance, or a sliver whose sides run
    within a few tolerances of each other (their tolerance zones overlap
    and the boundary counts as self-intersecting)."""
    faces = np.asarray(faces)
    area = float(seg.fa[faces].sum())
    tol = seg.tol
    if area <= area_k * tol ** 2:
        return True
    if len(faces) > 64:
        return False
    he = (3 * faces[:, None] + np.arange(3)[None]).reshape(-1)
    twin = seg.topo.twin[he]
    lab = labels[faces[0]]
    outer = (twin < 0) | (labels[np.maximum(twin, 0) // 3] != lab)
    a = seg.V[seg.topo.he_from[he[outer]]]
    b = seg.V[seg.topo.he_to[he[outer]]]
    perim = float(np.linalg.norm(b - a, axis=1).sum())
    return perim > 0 and 2.0 * area / perim <= width_k * tol


def _components(faces, nb):
    faces = list(map(int, faces))
    member = set(faces)
    seen = set()
    out = []
    for f in faces:
        if f in seen:
            continue
        comp = [f]
        seen.add(f)
        stack = [f]
        while stack:
            x = stack.pop()
            for y in nb[x]:
                y = int(y)
                if y >= 0 and y in member and y not in seen:
                    seen.add(y)
                    comp.append(y)
                    stack.append(y)
        out.append(np.array(comp, dtype=np.int64))
    return out


def build_freeform_shell(shell, tol, report=NULL):
    """Every face a fitted B-spline cell (no analytic recognition)."""
    seg = Segmenter(shell.V, shell.F, shell.topo, tol, report)
    regions = fit_freeform_cells(seg, np.arange(len(shell.F)))
    labels = np.empty(len(shell.F), dtype=np.int64)
    for i, r in enumerate(regions):
        labels[r.faces] = i
    rg = RegionGraph(shell.V, shell.F, labels, shell.topo)
    asm = CADAssembler(shell.V, rg, regions, tol, report)
    faces = asm.build()
    sh = asm.shell_from_faces(faces)
    _settle_tolerances(sh, tol)
    return sh


def summarize(regions):
    kinds = {}
    for r in regions:
        kinds[r.kind] = kinds.get(r.kind, 0) + 1
    return kinds


def convert_body_cad(B, body, tol, opts, report=NULL, segs=None, tidy=True, tidied=None):
    JUDGE_TESS.clear()      # (EFF_JUDGE_TESS: this body's shells only)
    _HANDED.clear()         # (EFF_JUDGE_HAND: likewise)
    from .pipeline import _closed_volume, fix_shape, orient_like_mesh, sew_faces, shells_to_solid
    from . import stepio

    built, flags, all_faces = [], [], []
    failed = False
    kinds = {}
    for shell in body:
        seg = segs.get(id(shell)) if segs else None
        asm, faces, regions = build_cad_shell(shell, tol, report, detail=opts.quality, seg=seg, tidy=tidy, tidied=tidied)
        for k, v in summarize(regions).items():
            kinds[k] = kinds.get(k, 0) + v
        if asm.failed_regions:
            failed = True
            report.warn(f"{len(asm.failed_regions)} surface(s) couldn't be built and were left out, so the result may have gaps.")
        all_faces.extend(faces)
        built.append(asm.shell_from_faces(faces))
        flags.append(shell.closed)
    report.log("Found " + ", ".join(f"{v} {_PLURAL.get(k, k) if v != 1 else k}" for k, v in sorted(kinds.items())))
    if failed:
        sewn = sew_faces(all_faces, tol * 2)
        parts = shells_to_solid(sewn)
        shape = parts[0] if len(parts) == 1 else make_compound(parts)
    elif all(flags):
        from .brep import make_solid_checked

        shape = make_solid_checked(B, built, report)
    else:
        shape = make_compound(built)
    mesh_vol = _closed_volume(body)
    shape = orient_like_mesh(shape, mesh_vol)
    if not stepio.is_valid(shape):
        # (the healed shape only when it is valid and keeps the mesh's volume: healing
        # turned the repeater mount's invalid body inside out)
        shape2 = fix_shape(shape, tol, mesh_vol)
        if stepio.is_valid(shape2):
            return shape2
        report.warn("The CAD model still has small errors after automatic repair.")
        return shape
    return shape
