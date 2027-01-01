# Modified 2026-12-31: the search for crossing triangles is made once for one and the same mesh (_Crossings; three times
# before), and a large mesh's is shared among threads (_all_crossings). The same pairs.
# Modified 2026-12-28 (with DESIGN_HOLES_APART=1, standing on): holes that meet at a corner are
# walked and closed one by one, and a hole that touches itself at a corner by one patch (_ways_on, _loops, _fill_holes, one line in
# _rims_together); with DESIGN_RIM_AREA=1, off by default, a rim of more than 60 corners that isn't flat is closed by the smallest
# area, as a shorter one is, folded back over its neighbours as little as can be (_triangulate, _smallest).
# Modified 2026-12-27 (DESIGN_RIMS_TOGETHER, standing on): the rims of one lost flat face that had
# holes in it are closed by one face with holes, not by a lid each, which shut the holes (_rims_together).
# Modified 2026-12-27 (DESIGN_LOOSE_SAVED, off by default): an open surface lying loose beside
# a closed body gets no lids: it is set aside once the mesh is oriented, the rest is mended as if it were not in the file, and it
# is handed on unclosed in repair.loose (_loose_pieces).
# Modified 2026-12-27 (DESIGN_FILL_SCRAPS, standing on): a loose patch lying in a hole, which the
# filling closed into a body of no thickness, leaves the mesh (_flat_scraps).
# Modified 2026-12-27 (with DESIGN_OPEN_CHOICE=1, standing on): the walls taken out because two lie on each other are
# remembered (repair.walls), so that merged._mended doesn't count them as surface lost. The mended mesh is the same.
# Modified 2026-12-26 (DESIGN_FLAP_CHECK, standing on): a stray flap is dropped only where that
# leaves fewer wrong edges and no more open ones (_worth_dropping).
# Modified 2026-12-26 (DESIGN_SLIVER_ENDS, off by default): remove_slivers makes an edge
# it once took away again only where that leaves the thinnest triangle less thin, so its rounds end, and the triangles keep the file's order.
# Modified 2026-12-26 (DESIGN_CROSS_CELLS, off by default): crossing_triangles splits a cell
# that holds many triangles instead of testing each against the next 199 only, so it finds every crossing, in any order of the triangles.
# Modified 2026-12-23: DESIGN_SCALE_CROSS stands on (mms2c.STANDING); "0"
#  gives the old fixed guard.
# Modified 2026-12-22 (DESIGN_SCALE_CROSS, off by default): the crossing test's parallel guard
# reads a share of its three vectors' lengths, as mmm/meshcheck.py's own Moller-Trumbore does, instead of 1e-14 in units
# cubed, so a copy scaled down by 1000 finds the crossing its full-size file finds.
# Modified 2026-12-15 (finder fault b; always on, identical output): crossing_triangles writes its
# cell pairs a run of whole cells at a time (CROSS_CHUNK) and tests the sorted pairs in runs, so a 5-million-triangle mesh of
# uneven density no longer asks for 1e9 pairs at once (test part 11 failed with MemoryError). Same array returned.
# Modified 2026-12-15 (DESIGN_GRID_ONE, off by default): the crossing zone's sliver pass hands grid_noise the triangles, so it
# reads the grid as the mesh does.
# Modified 2026-12-12 (a fixed number replaced; with DESIGN_BODIES_THIN=1, off by default): closed pieces of
# no thickness leave the mesh before walls.seal (bodies.thin_pieces).
# Modified 2026-12-12 (DESIGN_WALLS_FLOOR): walls.seal is handed the file's floor when repair has measured it.
# Modified 2026-12-04 (DESIGN_SLIVER_ZONES_ONLY, off by default, standing on the development version): repair's
# whole-mesh sliver pass is skipped; the zone pass beside crossing triangles stays (slivers split only where triangles cross).
# Modified 2026-12-04 (DESIGN_REPAIR_SCALED): a cross weld joins no further than the mesh's typical chord
# deflection (_weld_crossings).
# Modified 2026-12-03 (DESIGN_SPECK_NONE, off by default; fixed lengths): no speck is
# cut: crossing triangles are left as the file has them, for the build to handle; holes and open edges are still closed.
# Modified 2026-12-03 (DESIGN_REPAIR_SCALED, off by default; fixed lengths): repair's lengths in file units
# are read from the mesh instead: the sliver test's 1e-4 cap and CRACK's 1e-3 floor from the file's own precision (mmm.precision);
# CROSS_WELD and WELD_FLAT from the triangles' own edges and the floor; SPECK_SHIFT, SPECK_WORST, PATCH_SHOWS from the mesh's own
# chord deflection and noise, SPECK_SHIFT_MOST becomes a choice: the cut with the least worst stray (_speck_limits); KNOT the
# typical deflection (_untie_knots).
# Modified 2026-12-03 (with DESIGN_OWN_PATCH=1): a speck patch's recorded move counts only the patch over its own
# hole (_own_patch): the hole filling closes every open loop at once, and test part 25's other holes, filled 190 mm away, recorded 200 mm.
"""Mend the defects downloaded STLs often have, before anything else looks at them.

Each step changes the mesh only where something is wrong, and says what it did:

- triangles with a repeated corner, identical copies of a triangle, and pairs of the
  same triangle facing opposite ways (a wall of zero thickness) are dropped;
- sliver triangles (three corners in a line) are split away;
- stray flaps: at an edge used three times, of two triangles in one plane running
  along it the same way, the smaller goes;
- cracks: corners along open edges that nearly meet are joined;
- knots: where an edge has three or four triangles because a few corners a micron or
  so apart are joined by tiny triangles of all facings, those corners become one;
- orientation: triangles are turned to agree with their neighbours across every edge,
  and each closed piece faces outward (or, if it lies inside another piece, as a
  cavity, inward);
- holes: each loop of open edges that remains is filled (never running an edge the
  mesh already has a second time);
- specks that cross themselves (small knots of triangles passing through each other)
  are cut out with a margin and the hole filled, as in MeshFix (Attene, "A lightweight
  approach to repairing digitized polygon meshes", 2010), the margin narrowed where the
  patch would otherwise move the surface.

What can't be mended is left in repair.left, to be reported.
"""

import math
import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from . import walls
from .features import grid_noise, _right_vectors

OWN_PATCH = __import__("os").environ.get("DESIGN_OWN_PATCH") == "1"   # a speck patch's recorded move counts only the patch over its own hole (_own_patch); a measurement fix, the repair itself unchanged

CRACK = 1e-3            # mm (and a small share of the part's size): open edges this close are joined (with
                        # DESIGN_REPAIR_SCALED, the floor is the file's own precision instead of this)
SCALED = __import__("os").environ.get("DESIGN_REPAIR_SCALED", "0") in ("1", "2")   # (2026-12-03, off by default) see _floor
LEAVE_FAR = __import__("os").environ.get("DESIGN_REPAIR_SCALED") == "2"   # (the variant) a speck whose gentlest cut strays further
                        # than the mesh's high deflection is left in, as today's 0.5 left them; with "1" it is cut at the least damage
SLIVER_ZONES_ONLY = __import__("os").environ.get("DESIGN_SLIVER_ZONES_ONLY") == "1"   # (2026-12-04, off by default) split
                        # slivers only in crossing zones: the whole-mesh pass is skipped, the zone pass beside crossing triangles stays
SLIVER_ENDS = __import__("os").environ.get("DESIGN_SLIVER_ENDS") == "1"   # (2026-12-26, off by default) see remove_slivers
SLIVER_ROUNDS = 1000    # rounds of splitting after which remove_slivers gives up and says so (SLIVER_ENDS: they end by themselves, in
                        # 32 at most on the 11 files it changes; this only guards against a mistake in that reasoning. Without
                        # the switch 20, which 8 of the 11 reached)
CROSS_CELLS = __import__("os").environ.get("DESIGN_CROSS_CELLS") == "1"   # (2026-12-26, off by default) see _all_crossings
CROSS_LEAF = 32         # triangles in a cell of the crossing search up to which every pair is simply tried, and round one corner
                        # from which on they are a fan, whose own pairs are not tried (CROSS_CELLS)
CROSS_LEVELS = 40       # times a cell of it may be halved: to 1e-12 of the first's side (CROSS_CELLS)
SCALE_CROSS = __import__("os").environ.get("DESIGN_SCALE_CROSS") == "1"   # (standing on since 2026-12-23)
                        # the crossing test's parallel guard in shares of its vectors' lengths, not in units cubed
CROSS_PARALLEL = 1e-14  # share of |d| |e1| |e2| below which a segment counts as parallel to a triangle (SCALE_CROSS;
                        # the sine of the angle between them, roughly: mmm/meshcheck.py's figure, of any size)
SPECK_NONE = __import__("os").environ.get("DESIGN_SPECK_NONE") == "1"   # (2026-12-03, off by default) cut no speck at all: on
                        # clean exports every corner a cut deleted lay on the designer's surface
CROSS_WELD = 0.03       # mm: corners of triangles crossing each other this close are one point, tried before any cut
WELD_FLAT = 1e-6        # mm^2: twice a triangle's area below which joining corners may turn it over
SPECK = 0.1             # a self-crossing cluster smaller than this share of the part is cut out
MARGIN_RINGS = 2        # ... together with this many rings of triangles around it
SPECK_SHIFT = 0.05      # mm: ... if patching the hole moves the surface no more than this on average
SPECK_SHIFT_MOST = 0.5  # mm: ... or, failing that, the gentler of two cuts if it moves it no more than this
SPECK_WORST = 0.5       # mm: ... and its patch strays nowhere farther than this from what it replaces
                        # (else fewer rings of margin are tried, down to none)
NARROW_GAIN = 0.5       # ... one ring of margin instead of two only if that moves it less than this share as far
SPECK_RIM = 500         # ... and leaves a hole with no more corners round it than this
SPECK_TRIALS = 30       # ... each tried alone (when all together fail) if there are no more of them than this
PATCH_SHOWS = 0.1       # mm: a patch where only separate pieces cross shows if it stands this far off the
                        # triangles it replaced, outside every other piece (then that cut is put back)
FLAP_CHECK = __import__("os").environ.get("DESIGN_FLAP_CHECK") == "1"   # (2026-12-26, standing on) _worth_dropping
FLAP_COS = 0.9999       # triangles at an overused edge this near one plane (either way up) are in one plane
KNOT = 0.005            # mm: corners joined by edges this short round an edge of 3+ triangles are one corner
KNOT_REACH = 4          # ... gathered no further than this many KNOTs from the edge's own corner
CROSS_CHUNK = 20_000_000   # pairs crossing_triangles writes at once (int64: 160 MB an array): memory, not geometry; any value gives the same array
CROSS_RUN = 500_000        # ... and _all_crossings, a thread at a time: a mesh with more of them to try is shared out. Any value gives the same array
CROSS_THREADS = max(1, min(4, (os.cpu_count() or 2) - 2))   # threads it is shared among. Any number gives the same array
LOOSE = __import__("os").environ.get("DESIGN_LOOSE_SAVED") == "1"   # (2026-12-27, standing on) see _loose_pieces
LOOSE_SHARP = 40.0      # degrees: a bend over this between two triangles is a sharp edge, in a piece or between a piece and a lid
                        # (an angle, so it holds at any size)
LOOSE_FLAT_RING = 1e-6  # share of a ring's length squared: a ring of open edges enclosing less area has no lid to speak of
RIMS_TOGETHER = __import__("os").environ.get("DESIGN_RIMS_TOGETHER") == "1"   # (2026-12-27, standing on) see _rims_together
FILL_SCRAPS = __import__("os").environ.get("DESIGN_FILL_SCRAPS") == "1"   # (2026-12-27, standing on) see _flat_scraps
HOLES_APART = __import__("os").environ.get("DESIGN_HOLES_APART") == "1"   # (2026-12-28, standing on) see _ways_on
RIM_AREA = __import__("os").environ.get("DESIGN_RIM_AREA") == "1"   # (2026-12-28, off by default) see _smallest
RIM_MOST = 400          # corners of a rim up to which it is tried: the time grows with their cube (measured on one PC: 0.01 s at
                        # 60, 0.06 at 200, 0.6 at 400, 3 at 600), and one repair may close the same rim some dozens of times
RIM_FOLD = 0.9          # cosine: a triangle of such a patch turned back over its neighbour at a rim edge by more than some 154 degrees lies
                        # folded on it (a lid on a sound end face: 180); a designer's own edge is seldom as sharp as the 26 left
KNOT_REST = 0.25        # ... kept only if no more than this share of such edges is left after


def _measure(pts, tris):
    """DESIGN_REPAIR_SCALED: (floor, grid noise) of this file from mmm.precision: _floor's least step, and the decimal grid's
    half step along each axis combined (features.grid_noise's meaning, read from the file's own numbers instead of a fixed
    list of millimetre grids; 0 for a file that rounds to none)."""
    from mmm import precision
    p = precision.of_mesh(pts, tris, [], name="the mesh being mended")
    return p.floor(), (p.grid * math.sqrt(3) / 2 if p.grid else 0.0)


OPEN_CHOICE = __import__("os").environ.get("DESIGN_OPEN_CHOICE") == "1"     # the walls taken out are remembered for merged._mended


def _gone_corners(T0, T):
    """The triangles (k, 3, 3) of T0 that are not in T, by their corners' places."""
    if not len(T0):
        return T0
    _, c = np.unique(np.concatenate([T0, T]).reshape(-1, 3), axis=0, return_inverse=True)
    c = np.sort(c.reshape(-1, 3), axis=1)
    _, k = np.unique(c, axis=0, return_inverse=True)
    k = k.reshape(-1)
    return T0[~np.isin(k[:len(T0)], k[len(T0):])]


def _gone(pts, before, after):
    return _gone_corners(pts[before], pts[after]) if OPEN_CHOICE else np.zeros((0, 3, 3))


def _floor(pts, tris):
    """DESIGN_REPAIR_SCALED: the least distance this file can state, from its own numbers (mmm.precision: its number format's
    spacing at the part's size, or the decimal grid it rounds to): what "the same, give or take the file's rounding" means for
    this mesh, in its own units. The fixed lengths it replaces (1e-4, 1e-3) were millimetres: 25 times too loose in an inch
    file, 10 times too tight in one drawn ten times too big."""
    from mmm import precision
    return precision.of_mesh(pts, tris, [], name="the mesh being mended").floor()


def repair(pts, tris):
    """(pts, tris, notes): the mended mesh and a list of what was done."""
    notes = []
    size = float(np.ptp(pts, axis=0).max()) if len(pts) else 1.0
    tris = np.asarray(tris, dtype=np.int64)
    floor, gnoise = _measure(pts, tris) if SCALED and len(tris) else (None, None)

    k = len(tris)
    tris = tris[(tris[:, 0] != tris[:, 1]) & (tris[:, 1] != tris[:, 2]) & (tris[:, 2] != tris[:, 0])]
    before = tris
    walls_ = []     # (triangles taken out because two walls lie on each other, as corners: read by merged._surface_off)
    tris, same, opposite = _duplicates(tris)
    if same:
        notes.append(f"{same} duplicate triangles removed")
    if opposite:
        notes.append(f"{opposite} zero-thickness wall triangles removed")
        walls_.append(_gone(pts, before, tris))
    # (DESIGN_SLIVER_ZONES_ONLY: none split outside crossing zones; trace b)
    tris, slivers = (tris, 0) if SLIVER_ZONES_ONLY else remove_slivers(pts, tris, floor=floor)
    stopped = not SLIVER_ZONES_ONLY and remove_slivers.stopped      # (at its guard on the rounds, in either call)
    # where triangles cross each other, also the slivers the file's rounding has made
    # not quite flat (only there: elsewhere they do no harm)
    crossings = _Crossings()
    crossing = crossings(pts, tris)
    if len(crossing):
        zone = np.zeros(len(pts), bool)
        zone[np.unique(tris[np.unique(crossing)])] = True
        for _ in range(MARGIN_RINGS):
            zone[np.unique(tris[zone[tris].any(axis=1)])] = True
        tris, more = remove_slivers(pts, tris, grid_noise(pts, tris) if gnoise is None else gnoise, zone, floor=floor)
        slivers += more
        stopped |= remove_slivers.stopped
    if slivers:
        notes.append(f"{slivers} sliver triangles split away" + (f" (stopped after {SLIVER_ROUNDS} rounds, some left)" if stopped else ""))

    if len(_open_edges(tris)):
        pts, tris, joined = _close_cracks(pts, tris, max(CRACK if floor is None else 2 * floor, 1e-5 * size))
        if joined:
            notes.append(f"{joined} corners along cracks joined")
    if len(_open_edges(tris)):
        # (only on a mesh still open: closed ones have such flaps too, crossing
        # themselves say, and convert as they are)
        tris, flaps = _folded_flaps(pts, tris)
        if flaps:
            notes.append(f"{flaps} stray flap triangle{'s' if flaps > 1 else ''} removed")

    _speck_limits(pts, tris, floor)      # (DESIGN_REPAIR_SCALED: the mesh's own limits, read once before any cut: knots and specks)
    tris, knots = _untie_knots(pts, tris)
    if knots:
        notes.append(f"{knots} knot{'s' if knots > 1 else ''} of tiny triangles pulled to a point")

    filed = tris        # (as the file faces them: _orient works on a copy)
    tris, flipped = _orient(pts, tris)
    if flipped:
        notes.append(f"{flipped} triangles turned to face the right way")

    aside = None
    if LOOSE:
        # (DESIGN_LOOSE_SAVED: only now, with every piece facing one way and the cracks joined: a body whose faces the file
        # wrote apart is one piece by now, with its sharp edges. From here on the mesh is mended as if the loose surfaces
        # were not in it: no wall of theirs is sealed, no speck cut where they cross the body, none of their rings filled)
        mask, piece = _loose_pieces(pts, tris, floor)
        if mask is not None:
            count = len(np.unique(piece))
            aside = {"tris": tris[mask], "piece": np.unique(piece, return_inverse=True)[1].ravel(),
                     "volume": _signed_volume(pts, filed[mask])}
            tris = tris[~mask]
            notes.append(f"{count} loose open surface{'s' if count > 1 else ''} set aside, not closed")

    # (the same as _duplicates' opposite pairs, with their triangles laid out differently: see walls.py. Only now, as it goes
    # by which way triangles face: the repeater mount's file has 5,145 facing the wrong way)
    from . import bodies
    if bodies.THIN_FILE:
        # (DESIGN_BODIES_THIN: closed pieces of no thickness leave the mesh first, the file's order kept: a sheet written once
        # each way encloses nothing, and left in, its edges keep 3+ triangles and the mesh can't close; see bodies.thin_pieces)
        thin = bodies.thin_pieces(pts, tris, floor)
        if thin.any():
            tris = tris[~thin]
            notes.append(f"{int(thin.sum())} triangles of closed pieces of no thickness removed")
    before = pts[tris] if OPEN_CHOICE else None
    pts, tris, area, planes = walls.seal(pts, tris, floor=floor)     # (DESIGN_WALLS_FLOOR reads its lengths from the floor)
    if planes:
        notes.append(f"{area / 2:.1f} mm2 of flat walls lying on each other removed, in {planes} plane{'s' if planes > 1 else ''}")
        if before is not None:
            walls_.append(_gone_corners(before, pts[tris]))

    tris, welded = _weld_crossings(pts, tris, crossings)
    if welded:
        notes.append(f"{welded} corners of triangles crossing each other joined")

    open_before = _open_edges(tris) if FILL_SCRAPS else None      # (before any filling: the speck loop's closes every open ring too)
    specks = 0
    moved = []      # (each kept speck patch: how far it strays from what it replaced, mm, and where; recorded only)
    if SPECK_NONE:      # (no cut: the crossings stay, and are reported as left)
        _self_crossing_specks.pairs = len(crossings(pts, tris))
    for _ in range(0 if SPECK_NONE else 3):
        cut = _self_crossing_specks(pts, tris, SPECK * size)
        if cut is None:
            break
        holes, over = len(_open_edges(tris)), len(_overused(tris))
        patched_pts, patched, filled = _fill_holes(pts, tris[~cut])
        # a cut where only separate pieces cross isn't checked for how far its patch moves
        # the surface (taken to lie inside the other piece, fused away later). Where a
        # patch shows instead, outside every other piece and off the surface it replaced
        # (on the companion enclosure, planes 2 mm off its walls), that cut is narrowed to
        # one ring of margin, then none, for a patch across a smaller hole. If even that
        # shows, the cut stays as it was: left uncut, such pieces were lost later instead
        # (the companion cap's thin walls, obj_1_01 5% of its mesh)
        shows = _visible_patches(patched_pts, tris, cut, patched)
        if shows.any():
            core = _self_crossing_specks.core
            for rings in (1, 0):
                narrow = core & shows
                for _ in range(rings):
                    narrow |= np.isin(tris, np.unique(tris[narrow])).any(axis=1) & shows
                trial = (cut & ~shows) | narrow
                t_pts, t_tris, t_filled = _fill_holes(pts, tris[~trial])
                if not (_visible_patches(t_pts, tris, trial, t_tris) & narrow).any():
                    cut, patched_pts, patched, filled = trial, t_pts, t_tris, t_filled
                    break
        # (the hole it leaves must patch: on a fine mesh a knot a few millimetres across
        # is thousands of triangles. Better a mesh crossing itself there, which still
        # converts, than one with a hole, which makes no solid at all. Nor may it add
        # edges of three or more triangles, unless only separate pieces cross there:
        # such a cut lies inside the other body, fused away later, as it always was)
        if len(_open_edges(patched)) > holes or (
                not _self_crossing_specks.between and len(_overused(patched)) > over):
            break
        # (recorded, nothing changed by it: the farthest the kept patch strays from the triangles it replaced, both
        # ways, and where. A patch moved 00008697's true surface 0.255 mm, tc-hotend's 0.83, and the faces followed it,
        # unseen by a judge that measures the mended mesh; the verdict reads this, see repair.moved)
        new = patched[int((~cut).sum()):]
        if OWN_PATCH:
            new = _own_patch(new, tris[cut])
        if len(new):
            T = pts[tris[cut]]
            moved.append((_strays(patched_pts[new], T), [float(x) for x in T.reshape(-1, 3).mean(axis=0)]))
        pts, tris = patched_pts, patched
        specks += 1
    if specks:
        notes.append(f"{specks} self-crossing speck{'s' if specks > 1 else ''} cut out and patched")

    pts, tris, filled = _fill_holes(pts, tris)
    if filled:
        notes.append(f"{filled} hole{'s' if filled > 1 else ''} filled")
    if RIMS_TOGETHER and _fill_holes.faces:
        notes.append(_rims_words(_fill_holes.faces))
    if flipped or filled or specks:
        tris, _ = _orient(pts, tris)
    if FILL_SCRAPS and len(open_before):
        scrap, many = _flat_scraps(pts, tris, open_before, floor)
        if many:
            walls_.append(pts[tris[scrap]])     # (taken out on purpose: no surface lost, for merged._surface_off)
            tris = tris[~scrap]
            notes.append(f"{many} flat scrap{'s' if many > 1 else ''} left in holes removed")
    # what is still wrong, said up front: a part built from such a mesh can't come out
    # a clean solid there, however long the build tries
    left = [(len(_overused(tris)), "edge{} shared by three or more triangles"),
            (_self_crossing_specks.__dict__.get("pairs", 0), "pair{} of triangles crossing each other"),
            (len(_open_edges(tris)), "open edge{}")]
    repair.left = [f"{n} {text.format('s' if n > 1 else '')}" for n, text in left if n]
    repair.moved = moved
    repair.loose = aside    # (DESIGN_LOOSE_SAVED: the loose open surfaces, on these points, not among these triangles)
    repair.walls = walls_
    return pts, tris, notes


def leftovers():
    """What the last repair() couldn't mend, in plain words (for the report)."""
    return list(getattr(repair, "left", []))


# ---------------------------------------------------------------- simple clean-ups

def _duplicates(tris):
    """Drop repeated triangles (keeping one) and opposite pairs (dropping both)."""
    key = np.sort(tris, axis=1)
    _, first, inv, count = np.unique(key, axis=0, return_index=True, return_inverse=True, return_counts=True)
    inv = inv.ravel()
    if count.max(initial=1) == 1:
        return tris, 0, 0
    # orientation of each triangle relative to its sorted corners: even or odd permutation
    rot = np.argmin(tris, axis=1)
    rolled = np.take_along_axis(tris, (np.arange(3)[None] + rot[:, None]) % 3, axis=1)
    parity = rolled[:, 1] < rolled[:, 2]        # same winding as the sorted order?
    keep = np.ones(len(tris), bool)
    same = opposite = 0
    for g in np.nonzero(count > 1)[0]:
        members = np.nonzero(inv == g)[0]
        up = members[parity[members]]
        down = members[~parity[members]]
        pairs = min(len(up), len(down))
        # opposite pairs cancel; of what's left, one copy stays
        keep[members] = False
        opposite += 2 * pairs
        rest = up[pairs:] if len(up) > len(down) else down[pairs:]
        if len(rest):
            keep[rest[0]] = True
            same += len(rest) - 1
    return tris[keep], same, opposite


def _folded_flaps(pts, tris):
    """Drop stray flaps: at an edge used three times or more, of two triangles in one
    plane that both run along it the same way (which no two neighbours across an edge
    do), the smaller. One export (189k triangles) had one at its only overused
    edge, lying flat beside a big triangle and facing the other way; it hid one end of a
    hole, whose open edges then never closed into a loop to fill, and the part made no
    solid at all."""
    if not len(tris):
        return tris, 0
    pairs = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
    e = np.sort(pairs, axis=1)
    forward = pairs[:, 0] < pairs[:, 1]
    owner = np.tile(np.arange(len(tris)), 3)
    _, inv, count = np.unique(e, axis=0, return_inverse=True, return_counts=True)
    inv = inv.ravel()
    over = np.nonzero(count[inv] >= 3)[0]
    if not len(over):
        return tris, 0
    a, b, c = (pts[tris[:, i]] for i in range(3))
    n = np.cross(b - a, c - a)
    area = np.linalg.norm(n, axis=1)
    unit = n / np.maximum(area, 1e-300)[:, None]
    groups = {}
    for k in over:
        groups.setdefault(int(inv[k]), []).append((int(owner[k]), bool(forward[k])))
    drop = set()
    for members in groups.values():
        for i in range(len(members)):
            for j in range(i + 1, len(members)):
                (s, fs), (t, ft) = members[i], members[j]
                if fs == ft and s not in drop and t not in drop and abs(unit[s] @ unit[t]) > FLAP_COS:
                    drop.add(s if area[s] < area[t] else t)
    if drop and FLAP_CHECK:
        drop = _worth_dropping(pts, tris, sorted(drop))
    if not drop:
        return tris, 0
    keep = np.ones(len(tris), bool)
    keep[list(drop)] = False
    return tris[keep], len(drop)


def _worth_dropping(pts, tris, flaps):
    """(DESIGN_FLAP_CHECK) Those of the flaps whose dropping mends the mesh. A flap is told by one edge alone, the
    overused one; its other two may join it to its neighbours, and dropping it then opens them: on test part 34
    six flaps took the open edges from 47 to 58, where on another file ten of them were all that kept the mesh from
    closing. So flaps that touch are tried together: dropped only if, once holes are filled, fewer edges are wrong
    (open, or of three triangles or more) than with them, and no more are open; and never where that leaves a hole all
    of whose edges they closed. Such a hole is the triangles' own place in the surface: two boxes that touch along an
    edge have two sides there that look like flaps, and with one of each gone the patches sewed the two bodies into one.
    Only the triangles round the open edges and the flaps are looked at: every triangle at an edge between two of those
    corners is among them, so the counts there are the whole mesh's."""
    zone = np.zeros(len(pts), bool)
    zone[_open_edges(tris)] = True
    zone[tris[flaps]] = True
    near = np.nonzero(zone[tris].any(axis=1))[0]
    here = np.ones(len(near), bool)
    at = np.searchsorted(near, flaps)

    key = lambda e: set(map(tuple, np.sort(e, axis=1).tolist()))
    was_open = key(_open_edges(tris))

    def own_place(keep):
        e = _open_edges(tris[near[keep]])
        return any(not key(np.c_[loop, np.roll(loop, -1)]) & was_open for loop in _loops(e[zone[e].all(axis=1)]))

    def wrong(keep):
        e = np.sort(_edges(_fill_holes(pts, tris[near[keep]], zone)[1]), axis=1)
        e = e[zone[e].all(axis=1)]
        count = np.unique(e, axis=0, return_counts=True)[1]
        return int((count != 2).sum()), int((count == 1).sum())

    # (flaps that share a corner are one group)
    group = {}
    for k, t in zip(at.tolist(), flaps):
        joined = {id(group[c]): group[c] for c in tris[t].tolist() if c in group}
        members = [k] + [m for g in joined.values() for m in g]
        for m in members:
            for c in tris[near[m]].tolist():
                group[c] = members
    good, now = [], wrong(here)
    for members in {id(g): g for g in group.values()}.values():
        here[members] = False
        then = wrong(here)
        if then[0] < now[0] and then[1] <= now[1] and not own_place(here):
            now = then
            good += near[members].tolist()
        else:
            here[members] = True
    return good


def remove_slivers(pts, tris, noise=0.0, zone=None, floor=None):
    """Remove slivers: triangles with one corner lying on the opposite side (all three
    corners in a line, give or take the file's rounding noise). Their outline doubles
    back on itself, which spoils the face they belong to, and a chain of them folds
    over itself. The triangle across that side is split at the corner instead, which
    keeps the surface as it was (to within the noise) and the mesh closed. The noise
    allowance applies only to corners in zone (all if None). Returns (tris, count).

    With DESIGN_SLIVER_ENDS a split may make an edge that an earlier split took away only where the lower
    of the two new triangles is higher than the lower of the two it replaces (_heights). Without that rule a split can make
    a sliver that the next round splits back: a needle between two corners 0.00012 apart did so for all 20 rounds
    (test part 29), and what was left was chance. With it the rounds must end. A split adds no corner, so there are only
    so many edges; and an edge can be new only once, since to be made again it must have been taken away. Between two such
    splits, every split takes away its
    lowest triangle and puts back only higher ones, so the heights read from the lowest up only grow, no triangulation
    comes back, and there are only so many of them. (Two slivers folded onto each other both go: fewer triangles, never
    more.) Heights alone would end too, as edge flips by angles do in Lawson, "Software for C1 surface interpolation",
    1977, but would refuse the first of two splits that only together cure slivers lying back to back
; edges alone would leave a circle at whichever state it had reached, not at the better one.
    The new triangles take the rows of the two they replace, so all others stay where the file has them: later stages
    take the triangles in order. remove_slivers.stopped says whether the guard on the rounds was reached."""
    tris = tris.copy()
    total = 0
    remove_slivers.stopped = False
    gone = []       # the edges taken away so far, each as low corner * corners + high corner (SLIVER_ENDS)
    # (each triangle's test depends on its own corners only: worked out once, then for the
    # triangles each round makes. A 1.25M-triangle hub with 38,000 slivers spent 20 s
    # testing every triangle again round after round)
    flags = _sliver_flags(pts, tris, noise, zone, floor)
    for turn in range(SLIVER_ROUNDS + 1 if SLIVER_ENDS else 20):
        T = tris
        ks, ii = np.nonzero(flags)          # (by corner, then by triangle)
        if not len(ii):
            break
        if SLIVER_ENDS and turn == SLIVER_ROUNDS:
            remove_slivers.stopped = True
            break
        # the triangle running each directed edge (the last one, if several do), looked
        # up in a sorted table, for every sliver at once
        n = np.int64(len(pts))
        code = np.concatenate([T[:, 0] * n + T[:, 1], T[:, 1] * n + T[:, 2], T[:, 2] * n + T[:, 0]])
        owner = np.tile(np.arange(len(T)), 3)
        order = np.lexsort((owner, code))
        code, owner = code[order], owner[order]

        def across(a, b):
            c = a * n + b
            at = np.searchsorted(code, c, side="right") - 1
            hit = (at >= 0) & (code[np.maximum(at, 0)] == c)
            return np.where(hit, owner[np.maximum(at, 0)], -1)

        V, U, W = T[ii, ks], T[ii, (ks + 1) % 3], T[ii, (ks + 2) % 3]
        J = across(W, U)
        X = np.where(J >= 0, T[np.maximum(J, 0)].sum(axis=1) - U - W, -1)
        taken = (across(V, X) >= 0) | (across(X, V) >= 0)
        if SLIVER_ENDS:
            # (those with no triangle across, or folded onto it, make no edge)
            may = (J < 0) | (X == V) | ~np.isin(np.minimum(V, X) * n + np.maximum(V, X), np.array(gone, np.int64))
            ask = np.nonzero(~may)[0]
            old = np.minimum(_heights(pts, T[ii[ask]]), _heights(pts, T[J[ask]]))
            new = np.minimum(_heights(pts, np.c_[W, V, X][ask]), _heights(pts, np.c_[V, U, X][ask]))
            may[ask] = new > old
            ii, V, U, W, J, X, taken = (a[may] for a in (ii, V, U, W, J, X, taken))
        drop, add, rows, touched, made = set(), [], [], set(), set()
        for i, v, u, w, j, x, t in zip(ii.tolist(), V.tolist(), U.tolist(), W.tolist(), J.tolist(),
                                       X.tolist(), taken.tolist()):
            if j < 0 or i in touched or j in touched:
                continue
            if x != v and (t or (min(v, x), max(v, x)) in made):
                continue        # (splitting would add an edge that's already there: a fold)
            made.add((min(v, x), max(v, x)))
            touched |= {i, j}
            drop |= {i, j}
            total += 1
            if x != v:          # (x == v: two slivers folded onto each other; both go)
                add += [(w, v, x), (v, u, x)]
                rows += [j, i]
                gone.append(min(u, w) * int(n) + max(u, w))
        if SLIVER_ENDS:
            if not drop:
                break
            new = np.array(add, dtype=T.dtype).reshape(-1, 3)
            both = np.array(sorted(drop - set(rows)), np.int64)      # (folded onto each other)
            tris[rows] = new
            flags[:, rows] = _sliver_flags(pts, new, noise, zone, floor)
            tris, flags = np.delete(tris, both, axis=0), np.delete(flags, both, axis=1)
            continue
        keep = np.ones(len(T), bool)
        keep[list(drop)] = False
        new = np.array(add, dtype=T.dtype).reshape(-1, 3)
        tris = np.vstack([T[keep], new])
        flags = np.hstack([flags[:, keep], _sliver_flags(pts, new, noise, zone, floor)])
    return tris, total


def _heights(pts, T):
    """Each triangle's height over its longest side: what makes it a sliver. Worked out from its corners in the order of
    their numbers, so that one triangle has one height however it is written (remove_slivers' reasoning rests on that)."""
    c = pts[np.sort(T, axis=1)]
    e = np.roll(c, -1, axis=1) - c
    longest = np.sqrt(np.einsum("ijk,ijk->ij", e, e).max(axis=1))
    return np.linalg.norm(np.cross(e[:, 0], e[:, 1]), axis=1) / np.maximum(longest, 1e-300)


def _sliver_flags(pts, T, noise, zone, floor=None):
    """(3, triangles): is corner k of each triangle on its opposite side, within it? A corner is on the line when it stands off
    it by no more than 1e-5 of the side's length (or the rounding noise) and, as an absolute cap, no more than 1e-4 (mm) or
    twice the noise. With DESIGN_REPAIR_SCALED the cap is twice the file's own floor instead (repair._floor): two of its
    smallest steps, the most rounding the corners can put between a point and a line it lies on. In file units 1e-4 split
    long, nearly flat triangles of an inch file that the millimetre file keeps (24 of 73 meshes, the 3.1 thread set and speck
    parts at /25.4)."""
    out = np.zeros((3, len(T)), bool)
    for k in range(3):
        v, u, w = pts[T[:, k]], pts[T[:, (k + 1) % 3]], pts[T[:, (k + 2) % 3]]
        e = w - u
        length = np.linalg.norm(e, axis=1)
        s = np.einsum("ij,ij->i", v - u, e) / np.maximum(length, 1e-12) ** 2
        h = np.linalg.norm(np.cross(v - u, e), axis=1) / np.maximum(length, 1e-12)
        allow = noise if zone is None else noise * zone[T[:, k]]
        thin = (h <= np.maximum(1e-5 * length, 1.5 * allow)) & (h < np.maximum(1e-4 if floor is None else 2 * floor, 2 * allow))
        out[k] = thin & (s > 0) & (s < 1)
    return out


def _edges(tris):
    return np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])


def _overused(tris):
    """Edges (low, high) of three or more triangles."""
    if not len(tris):
        return np.zeros((0, 2), np.int64)
    d = _edges(tris)
    n = np.int64(tris.max()) + 1
    und = np.minimum(d[:, 0], d[:, 1]) * n + np.maximum(d[:, 0], d[:, 1])
    u, count = np.unique(und, return_counts=True)
    u = u[count > 2]
    return np.c_[u // n, u % n]


# ---------------------------------------------------------------- knots

def _untie_knots(pts, tris):
    """Pull knots of tiny triangles to a point. An export can leave, where several
    surfaces meet, a few corners a micron or so apart joined by triangles of all
    facings, so that edges there have three or four triangles (the ratchet: 29 such
    edges, after which every try at building it fell short of a valid solid, 99 tries).
    Corners linked by edges under KNOT around such an edge become the one corner the
    biggest triangles use; kept only where that leaves fewer such edges, opens nothing
    and turns no triangle wider than a knot over; all of it only if few such edges
    are left (else they are where bodies touch). With DESIGN_REPAIR_SCALED, KNOT is the mesh's own typical chord deflection
    (_speck_limits): corners joined by edges shorter than the mesh's own coarseness can't be told apart from its tessellation,
    and 0.005 was a CAD export's typical deflection written in millimetres. Returns (tris, knots pulled)."""
    over = _overused(tris)
    if not len(over):
        return tris, 0
    d = _edges(tris)
    length = np.linalg.norm(pts[d[:, 0]] - pts[d[:, 1]], axis=1)
    adj = {}
    for a, b in d[length <= _lim("shift", KNOT)].tolist():
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)
    knots, seen = [], set()
    for s in np.unique(over).tolist():
        if s in seen or s not in adj:
            continue
        knot, stack = [], [s]
        seen.add(s)
        while stack:
            v = stack.pop()
            knot.append(v)
            for w in sorted(adj.get(v, ())):
                if w not in seen and np.linalg.norm(pts[w] - pts[s]) <= KNOT_REACH * _lim("shift", KNOT):
                    seen.add(w)
                    stack.append(w)
        if len(knot) > 1:
            knots.append(knot)
    if not knots:
        return tris, 0
    original, tris = tris, tris.copy()
    a, b, c = (pts[tris[:, i]] for i in range(3))
    normal = np.cross(b - a, c - a)
    area = 0.5 * np.linalg.norm(normal, axis=1)
    weight = np.bincount(tris.ravel(), weights=np.repeat(area, 3), minlength=len(pts))
    # (a needle a micron wide turns over when a corner moves a micron: that's no harm)
    width = 2 * area / np.maximum(np.linalg.norm(np.stack([b - a, c - b, a - c]), axis=2).max(axis=0), 1e-300)
    alive = np.ones(len(tris), bool)
    pulled = 0
    for knot in knots:
        keep = max(knot, key=lambda v: weight[v])
        mine = np.zeros(len(pts), bool)
        mine[knot] = True
        near = np.nonzero(alive & mine[tris].any(axis=1))[0]
        before = tris[near]
        after = before.copy()
        after[mine[after]] = keep
        ok = (after[:, 0] != after[:, 1]) & (after[:, 1] != after[:, 2]) & (after[:, 2] != after[:, 0])
        rest, _, _ = _duplicates(after[ok])
        # (only edges at the knot's corners can change, and all their triangles are here)
        def counts(t, at):
            e = _edges(t)
            e = e[at[e].any(axis=1)]
            key = np.minimum(e[:, 0], e[:, 1]) * np.int64(len(pts)) + np.maximum(e[:, 0], e[:, 1])
            _, k = np.unique(key, return_counts=True)
            return (k > 2).sum(), (k == 1).sum()
        at = np.zeros(len(pts), bool)
        at[keep] = True
        over0, open0 = counts(before, mine)
        over1, open1 = counts(rest, at)
        if over1 >= over0 or open1 > open0:
            continue
        # no triangle (bar the knot's own specks) turned over by the move
        moved = ok & (after != before).any(axis=1)
        q = pts[after[moved]]
        n1 = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
        if np.any((np.einsum("ij,ij->i", n1, normal[near[moved]]) <= 0) & (width[near[moved]] > _lim("shift", KNOT))):
            continue
        # in place, the mesh's order kept (seeds are tried in it): the knot's triangles
        # that remain take their new corners, the rest go
        survivors = set(map(tuple, rest.tolist()))
        for i, t in zip(near.tolist(), after.tolist()):
            if tuple(t) in survivors:
                tris[i] = t
                survivors.discard(tuple(t))
            else:
                alive[i] = False
        pulled += 1
    tris = tris[alive]
    if len(_overused(tris)) > KNOT_REST * len(over):
        # (knots that explain few of the edges of three or more triangles are part of
        # where bodies really touch: pulling them only reshaped the contact. Toolbox,
        # 636 -> 630 such edges: 4,334 faces -> 8,253; repeater mount 70 -> 57: worse.
        # Ratchet 44 -> 0, solar bracket 13 -> 2: both far better)
        return original, 0
    return tris, pulled


def _open_edges(tris):
    """Directed edges with no partner running the other way (the edges of holes)."""
    d = _edges(tris)
    n = int(tris.max()) + 1 if len(tris) else 1
    fwd = d[:, 0] * n + d[:, 1]
    back = d[:, 1] * n + d[:, 0]
    und = np.minimum(fwd, back)
    _, inv, count = np.unique(und, return_inverse=True, return_counts=True)
    return d[count[inv.ravel()] == 1]


# ---------------------------------------------------------------- cracks

def _close_cracks(pts, tris, tol):
    """Join corners on open edges that lie within tol of each other (a crack where two
    patches of triangles were never welded)."""
    open_ = _open_edges(tris)
    ends = np.unique(open_.ravel())
    if len(ends) < 2:
        return pts, tris, 0
    P = pts[ends]
    key = np.floor(P / tol).astype(np.int64)
    # cluster corners within tol: grid neighbours
    order = np.lexsort(key.T[::-1])
    parent = np.arange(len(ends))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    cells = {}
    for i in order:
        cells.setdefault(tuple(key[i]), []).append(i)
    for (x, y, z), members in cells.items():
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for j in cells.get((x + dx, y + dy, z + dz), ()):
                        for i in members:
                            if i < j and np.linalg.norm(P[i] - P[j]) <= tol:
                                ri, rj = root(i), root(j)
                                if ri != rj:
                                    parent[ri] = rj
    roots = np.array([root(i) for i in range(len(ends))])
    joined = int((roots != np.arange(len(ends))).sum())
    if not joined:
        return pts, tris, 0
    remap = np.arange(len(pts))
    remap[ends] = ends[roots]
    tris = remap[tris]
    tris = tris[(tris[:, 0] != tris[:, 1]) & (tris[:, 1] != tris[:, 2]) & (tris[:, 2] != tris[:, 0])]
    tris, _, _ = _duplicates(tris)
    return pts, tris, joined


# ---------------------------------------------------------------- orientation

def _orient(pts, tris):
    """Make neighbouring triangles agree (each edge run opposite ways by the two
    triangles on it), then make each closed piece face outward, or inward if it lies
    inside an odd number of other pieces (a cavity). Returns (tris, how many flipped)."""
    tris = tris.copy()
    m = len(tris)
    if not m:
        return tris, 0
    d = _edges(tris)
    owner = np.tile(np.arange(m), 3)
    n = int(tris.max()) + 1
    und = np.minimum(d[:, 0], d[:, 1]) * n + np.maximum(d[:, 0], d[:, 1])
    order = np.argsort(und, kind="stable")
    und_s, own_s, d_s = und[order], owner[order], d[order]
    # pairs of triangles sharing an edge used exactly twice
    _, first, count = np.unique(und_s, return_index=True, return_counts=True)
    same = first[count == 2]
    ta, tb = own_s[same], own_s[same + 1]
    agree = d_s[same, 0] != d_s[same + 1, 0]            # opposite directions: consistent
    # over the pairs, flipping to agree with the first triangle reached, by the fewest
    # disagreeing links: a triangle reached both ways keeps the file's own facing. Walked
    # consistent links first (a 0-1 breadth-first search), so a triangle's flips are the
    # parity of the fewest disagreeing links on any path to it. A plain walk flipped the
    # repeater mount's front strip (5,143 triangles, 1,315 mm^3) inside out: a zero-thickness
    # wall between strip and block meets the bottom face along edges of three triangles,
    # which the walk skips, except where the two sheets' triangulations part by 0.001 mm and
    # leave edges of two, the bottom and one sheet, disagreeing by geometry, not by error;
    # the walk reached the strip through one of them first.
    from collections import deque

    adj = [[] for _ in range(m)]
    for a, b, ok in zip(ta.tolist(), tb.tolist(), agree.tolist()):
        adj[a].append((b, ok))
        adj[b].append((a, ok))
    # (plain lists: element access on numpy arrays is slow in a loop like this)
    inf = m + 1
    dist = [inf] * m
    comp = [-1] * m
    c = 0
    for start in range(m):
        if comp[start] >= 0:
            continue
        dist[start] = 0
        queue = deque([start])
        while queue:
            t = queue.popleft()
            if comp[t] >= 0:
                continue        # (settled already, by a shorter way)
            comp[t] = c
            dt = dist[t]
            for u, ok in adj[t]:
                if comp[u] >= 0:
                    continue
                nd = dt if ok else dt + 1
                if nd < dist[u]:
                    dist[u] = nd
                    if ok:
                        queue.appendleft(u)
                    else:
                        queue.append(u)
        c += 1
    flip = np.array(dist, np.int64) % 2 == 1
    comp = np.array(comp)
    # each piece: flip it wholesale if it has more triangles flipped than not
    wholesale = np.bincount(comp, weights=flip, minlength=c) * 2 > np.bincount(comp, minlength=c)
    flip ^= wholesale[comp]
    tris[flip] = tris[flip][:, ::-1]
    count = int(flip.sum())
    # facing: outward for pieces at even depth, inward inside an odd number of others
    a, b, cc = pts[tris[:, 0]], pts[tris[:, 1]], pts[tris[:, 2]]
    vol6 = np.einsum("ij,ij->i", a, np.cross(b, cc))
    by_piece = np.argsort(comp, kind="stable")
    pieces = np.split(by_piece, np.cumsum(np.bincount(comp, minlength=c))[:-1])
    closed = [p for p in pieces if len(p) >= 4 and not len(_open_edges(tris[p]))]
    if not closed:
        return tris, count
    lo = np.array([pts[tris[q]].min(axis=(0, 1)) for q in closed])
    hi = np.array([pts[tris[q]].max(axis=(0, 1)) for q in closed])
    rays = {}       # (each piece's triangles made ready for _inside, once: a part of 500
    # pieces asked 300,000 times; dropped when the piece is turned, so it's made again)
    for k, p in enumerate(closed):
        if vol6[p].sum() > 0:
            continue
        # inside out, unless it lies wholly inside another piece: then it may be a cavity
        # (or a body buried in another: either way the file's own facing is the best clue)
        corners = np.unique(tris[p])
        sample = pts[corners[:: max(1, len(corners) // 12)]]
        # (a piece whose box doesn't hold every sample point can't hold them all)
        holds = np.nonzero(np.all(sample.min(axis=0) >= lo, axis=1) & np.all(sample.max(axis=0) <= hi, axis=1))[0]
        if not any(all(_inside(rays.get(j) or rays.setdefault(j, _ray_ready(pts, tris[closed[j]])), x) for x in sample)
                   for j in holds.tolist() if j != k):
            tris[p] = tris[p][:, ::-1]
            count += len(p)
            rays.pop(k, None)
    return tris, count


_RAY = np.array([0.5773, 0.5774, 0.5775]) / np.linalg.norm([0.5773, 0.5774, 0.5775])


def _ray_ready(pts, tris):
    """What _inside needs of a closed mesh's triangles, worked out once."""
    a, b, c = pts[tris[:, 0]], pts[tris[:, 1]], pts[tris[:, 2]]
    e1, e2 = b - a, c - a
    p = np.cross(_RAY, e2)
    det = np.einsum("ij,ij->i", e1, p)
    ok = np.abs(det) > 1e-15
    inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    top = np.maximum(np.maximum(a, b), c)
    return a, e1, e2, p, ok, inv, top, top.max(axis=0)


def _inside(ready, point):
    """Is the point inside the closed mesh (ray parity along a skewed direction)?
    ready: _ray_ready of its triangles."""
    a, e1, e2, p, ok, inv, top, high = ready
    if np.any(point > high):
        return False
    # (the ray climbs in x, y and z alike: a triangle wholly below the point in any of
    # them can't be hit, give or take a margin far beyond rounding)
    near = np.nonzero(np.all(top >= point - 1e-6, axis=1))[0]
    a, e1, e2, p, ok, inv = a[near], e1[near], e2[near], p[near], ok[near], inv[near]
    s = point - a
    u = np.einsum("ij,ij->i", s, p) * inv
    q = np.cross(s, e1)
    v = (q @ _RAY) * inv
    t = np.einsum("ij,ij->i", e2, q) * inv
    hits = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-9)
    return bool(hits.sum() % 2)


# ---------------------------------------------------------------- loose open surfaces

def _signed_volume(pts, tris):
    """The sum of the triangles' tetrahedra with the origin: the enclosed volume of a closed piece, signed by its facing."""
    a, b, c = (pts[tris[:, k]] for k in range(3))
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)


def _loose_pieces(pts, tris, floor=None):
    """(DESIGN_LOOSE_SAVED)
    Which triangles lie in a loose open surface: (a flag a triangle, the piece of each flagged one), or (None, None).

    A CAD file sometimes carries an open surface beside its solid: a construction face, a thread's marker tube. _fill_holes
    closed every ring of open edges by itself, so such a surface got lids nobody drew and became a second solid, or, lying
    inside the body, a cavity. A piece (triangles joined across edges of exactly two triangles) is a loose surface when
    - the mesh holds a body: a closed piece that encloses something (not a sheet by bodies._no_thickness, on the file's floor);
    - the piece has a ring of open edges and no sharp edge of its own: no bend over LOOSE_SHARP between two of its triangles
      (a piece whose faces meet at a sharp edge is taken for a body that lacks a face, and closed as before);
    - closing it would do more than mend a face: a lid across one of its rings would stand at more than LOOSE_SHARP to the
      piece along that ring, or the lids together would be larger than the piece itself (more made up than the file holds).
      A smooth body with a small hole (a ball lacking a triangle) fails this and is mended as before.
    A lid is read without laying a triangle: the ring's own area vector gives the way it would face (as the piece's triangles
    do) and its area; a ring's angle is the middle one between that and the piece's triangles along the ring.
    The mesh must be oriented (_orient): each piece's triangles face one way. What it can't tell: a round-edged body that
    lost its faces is the same triangles as a loose surface, and gets no lids either."""
    m = len(tris)
    if m < 2:
        return None, None
    d = _edges(tris)
    owner = np.tile(np.arange(m), 3)
    n = int(tris.max()) + 1
    und = np.minimum(d[:, 0], d[:, 1]) * n + np.maximum(d[:, 0], d[:, 1])
    order = np.argsort(und, kind="stable")
    _, first, count = np.unique(und[order], return_index=True, return_counts=True)
    if not (count == 1).any():
        return None, None
    two = first[count == 2]
    ta, tb = owner[order[two]], owner[order[two + 1]]
    k, piece = connected_components(coo_matrix((np.ones(len(ta)), (ta, tb)), shape=(m, m)), directed=False)
    # open: an edge with an odd number of the piece's own triangles on it
    edge = np.repeat(np.arange(len(count)), count)
    uses = np.unique(piece[owner[order]].astype(np.int64) * len(count) + edge, return_counts=True)
    open_ = np.zeros(k, bool)
    open_[uses[0][uses[1] % 2 == 1] // len(count)] = True
    if not open_.any() or open_.all():
        return None, None
    a, b, c = (pts[tris[:, j]] for j in range(3))
    normal = np.cross(b - a, c - a)
    twice = np.linalg.norm(normal, axis=1)
    normal = normal / np.maximum(twice, 1e-300)[:, None]
    area = np.bincount(piece, twice, minlength=k) / 2
    # the mesh holds a body
    volume = np.abs(np.bincount(piece, np.einsum("ij,ij->i", a, np.cross(b, c)), minlength=k)) / 6
    solid = ~open_ & (np.bincount(piece, minlength=k) >= 4)
    if not solid.any():
        return None, None
    if floor is None:
        from . import bodies
        floor = bodies._floor(pts, tris)
    if not (solid & (volume > area * floor)).any():
        return None, None
    # no sharp edge of its own
    real = twice > 1e-9 * twice.max()
    pair = real[ta] & real[tb]
    sharp = np.einsum("ij,ij->i", normal[ta[pair]], normal[tb[pair]]) < math.cos(math.radians(LOOSE_SHARP))
    edged = np.zeros(k, bool)
    edged[piece[ta[pair][sharp]]] = True
    wanted = np.nonzero(open_ & ~edged)[0]
    if not len(wanted):
        return None, None
    by_piece = np.argsort(piece, kind="stable")
    start = np.r_[0, np.cumsum(np.bincount(piece, minlength=k))]
    loose = []
    for q in wanted.tolist():
        rows = by_piece[start[q]:start[q + 1]]
        T = tris[rows]
        e = _edges(T)
        key = np.minimum(e[:, 0], e[:, 1]) * n + np.maximum(e[:, 0], e[:, 1])
        _, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
        rim = cnt[inv.ravel()] == 1
        on = dict(zip(map(tuple, e[rim].tolist()), np.tile(rows, 3)[rim].tolist()))
        lids, stands = 0.0, False
        for loop in _loops(e[rim]):
            Q = pts[loop] - pts[loop].mean(axis=0)
            step = np.roll(Q, -1, axis=0)
            N = -np.cross(Q, step).sum(axis=0) / 2      # (the lid runs the other way round the ring)
            size = float(np.linalg.norm(N))
            if size <= LOOSE_FLAT_RING * float(np.linalg.norm(step - Q, axis=1).sum()) ** 2:
                continue
            lids += size
            along = [on[x] for x in zip(loop, loop[1:] + loop[:1]) if x in on]
            along = [t for t in along if real[t]]
            if along:
                turn = np.degrees(np.arccos(np.clip(normal[along] @ (N / size), -1.0, 1.0)))
                stands |= float(np.median(turn)) > LOOSE_SHARP
        if stands or lids > area[q]:
            loose.append(q)
    if not loose:
        return None, None
    mask = np.isin(piece, loose)
    return mask, piece[mask]


# ---------------------------------------------------------------- holes

def _ways_on(pts, tris, open_):
    """(DESIGN_HOLES_APART) For each open edge (a, v) into a corner v where several open edges begin: the corner the
    rim of the same hole goes on to, as {(a, v): that corner}.

    Where holes meet at v, its triangles stand in several fans with a hole between each two, so the rim of a hole comes in along one
    fan and goes out along the next one round v. Walked on along its own fan, the rim of one hole ran on into the next hole's, and the
    two got one patch, folded over the sound triangles between them. Only where the other fans are another body's does a rim go out
    along its own: two bodies that touch at v each stand before the other's face there, and share no edge."""
    many = np.bincount(open_[:, 0], minlength=int(tris.max()) + 1) > 1
    third = {(t[k - 2], t[k - 1]): (t[k], q) for q in np.nonzero(many[tris].any(axis=1))[0].tolist()
             for t in [tris[q].tolist()] for k in range(3)}
    unit = lambda x: x / max(float(np.linalg.norm(x)), 1e-300)
    fans, piece = {}, None
    for a, v in open_[many[open_[:, 1]]].tolist():
        x, q, facing, lies = a, 0, np.zeros(3), unit(pts[a] - pts[v])
        while (x, v) in third:          # (each triangle at v is passed once, so this ends on any mesh)
            y, q = third.pop((x, v))
            to = unit(pts[y] - pts[v])
            facing, lies, x = facing + np.cross(to, unit(pts[x] - pts[v])), lies + to, y
        fans.setdefault(v, []).append((a, x, facing, q, lies))
    ways = {}
    for v, at in fans.items():
        for a, own, facing, q, lies in at:
            on = [f for f in at if f[1] != own]
            apart = [f for f in on if f[2] @ facing < 0 and f[4] @ facing > 0 and lies @ f[2] > 0]
            if apart:
                piece = _joined(tris) if piece is None else piece
                on = [f for f in on if f not in apart or piece[f[3]] == piece[q]]
            if len(on) > 1:             # (the first one met, turning about the way they face from the edge the rim came by)
                up = unit(facing + sum(f[2] for f in on))
                side = np.cross(up, pts[a] - pts[v])
                ahead = np.cross(side, up)
                turn = [np.arctan2((pts[f[1]] - pts[v]) @ side, (pts[f[1]] - pts[v]) @ ahead) % (2 * np.pi) for f in on]
                on = [on[int(np.argmin(turn))]]
            ways[a, v] = on[0][1] if on else own
    return ways


def _joined(tris):
    """Which piece each triangle is in, pieces joined across edges (_pieces joins them through corners too)."""
    m, d = len(tris), np.sort(_edges(tris), axis=1)
    side = np.unique(d[:, 0].astype(np.int64) * (int(tris.max()) + 1) + d[:, 1], return_inverse=True)[1].ravel()
    n = m + int(side.max()) + 1
    return connected_components(coo_matrix((np.ones(3 * m), (np.tile(np.arange(m), 3), m + side)), shape=(n, n)), directed=False)[1][:m]


def _loops(open_, ways={}):
    """Chains of open edges into closed loops of corners (in the edges' direction). ways: (DESIGN_HOLES_APART) where to go on at a
    corner where several begin (_ways_on); a loop may then pass a corner twice, where one hole touches itself."""
    nxt = {}
    for a, b in open_.tolist():
        nxt.setdefault(a, []).append(b)
    loops, used = [], set()
    for a, b in open_.tolist():
        if (a, b) in used:
            continue
        loop, cur, prev = [a], b, a
        used.add((a, b))
        while len(loop) < 100000:
            options = [x for x in nxt.get(cur, []) if (cur, x) not in used]
            way = ways.get((prev, cur))
            if cur == a and way not in options:
                break
            loop.append(cur)
            if not options:
                loop = None
                break
            prev, cur = cur, way if way in options else options[0]
            used.add((prev, cur))
        if loop:
            loops.append(loop)
    return loops


def _fill_holes(pts, tris, zone=None):
    """Fill each loop of open edges with triangles. Returns (pts, tris, holes filled). zone: (a flag a corner) only the open edges
    between two of these corners, for triangles cut out of a mesh, whose own rim is no hole."""
    _fill_holes.faces = []      # (DESIGN_RIMS_TOGETHER: what was closed as one flat face, for the note to the user: _rims_together's told)
    open_ = _open_edges(tris)
    if zone is not None:
        open_ = open_[zone[open_].all(axis=1)]
    if not len(open_):
        return pts, tris, 0
    new, filled = [], 0
    # (zone: whether a flap may go is asked as before, here and with DESIGN_RIM_AREA. A flap at an edge where two bores touch passed
    # once their rims closed one by one, and a bore's mouth was shut: _worth_dropping is a question of its own)
    apart = HOLES_APART and zone is None
    loops = _loops(open_, _ways_on(pts, tris, open_) if apart else {})
    # edges the mesh already has between corners of the loops: a patch running one of
    # them again would make an edge of three or four triangles (a patch across a hole
    # left by cutting out a speck, test14's holes)
    rim = np.zeros(int(tris.max()) + 1, bool)
    rim[[v for loop in loops for v in loop]] = True
    twice = apart and any(len(set(loop)) < len(loop) for loop in loops)
    bent = zone is None and RIM_AREA and any(60 < len(loop) for loop in loops)
    if twice or bent:
        from . import bodies
        floor = bodies._floor(pts, tris)
    if twice:
        # (one hole that touches itself at a corner: a scrap hanging in it by that corner, or a pocket's mouth touching the outline of a
        # lost face. It gets one patch; a lid on each part shut the pocket and made the scrap a body of its own. In a flat face
        # it is cut there, for _rims_together)
        flat = lambda loop: len(set(loop)) < len(loop) and _flat_through(pts[loop])[2] <= floor
        loops = [part for loop in loops for part in (walls._simple(loop) if flat(loop) else [loop])]
    e = _edges(tris)
    e = e[rim[e].all(axis=1)]
    taken = set(zip(np.minimum(e[:, 0], e[:, 1]).tolist(), np.maximum(e[:, 0], e[:, 1]).tolist()))
    if RIMS_TOGETHER and zone is None and len(loops) > 1:
        faces, loops, told = _rims_together(pts, tris, loops, taken)
        for patch in faces:
            new.append(patch)
            filled += 1
            taken |= {(min(a, b), max(a, b)) for a, b in _edges(patch).tolist()}
        _fill_holes.faces = told
    facing = _rim_facing(pts, tris, open_) if bent else {}
    while loops:
        loop = loops.pop(0)[::-1]       # the patch runs the other way round the loop from the triangles around it
        beside = None
        if bent and 60 < len(loop) <= RIM_MOST and _flat_through(pts[loop])[2] > floor:
            beside = np.array([facing[b, a] for a, b in zip(loop, loop[1:] + loop[:1])])
        patch = _triangulate(pts, loop, taken, beside)
        if apart and len(set(loop)) < len(loop):
            # (a chord to each of a corner's two places in the loop would be one edge of four triangles)
            if patch is None or len(np.unique(np.sort(_edges(patch), axis=1), axis=0)) < (3 * len(patch) + len(loop)) // 2:
                loops = walls._simple(loop[::-1]) + loops
                continue
        if patch is None:
            # (no way round them: better an edge of three triangles than a hole, which
            # makes no solid at all; the companion cap built so before, not at all after)
            patch = _triangulate(pts, loop, beside=beside)
        if patch is not None:
            new.append(patch)
            filled += 1
            taken |= {(min(a, b), max(a, b)) for a, b in _edges(patch).tolist()}
    if new:
        tris = np.vstack([tris] + new)
    return pts, tris, filled


def _flat_through(X):
    """(middle, unit normal, how far the points stand off it at most) of the plane nearest to the points."""
    mid = X.mean(axis=0)
    n = _right_vectors(X - mid)[2]
    return mid, n, float(np.abs((X - mid) @ n).max())


def _rims_together(pts, tris, loops, taken):
    """(DESIGN_RIMS_TOGETHER) The rims that bound one lost flat face between them: (the triangles of each such face,
    the loops left over, to be closed by a lid each, what to tell the user of each face: how many of its holes stay open, how far each loose piece
    joined to it reaches off its plane, the file's step).

    Where a face that had holes in it is missing, it leaves a rim round its outline and one round each hole. A lid on each shut
    the holes by a skin lying on the outline's lid: a part's through-holes were gone, and the volume did not move. Rims belong to one
    face when they lie in one plane, every corner within one step of the file of it (what rounding can move a corner; of 311 flat
    faces with holes on 117 parts the farthest stood 0.65 of a step off), and nest by the directions they run: round the outline one
    way, round a hole the other (walls._regions reads it, islands in holes too). Two lost faces beside or inside each other run the
    same way and are never joined. No distance between rims is asked. The face is laid only if its triangles use each rim edge
    once, double no edge the mesh has, and cover the outline less the holes; else its rims get a lid each, as before.

    A rim of the outline's own piece is a hole (a bore through the plate) and stays open. A rim of another piece is where a piece of the
    mesh lay loose in the lost face (a patch a remesher left, a boss, a pocket): the face joins it, however far it reaches, since it is
    the file's own surface; the user is told how far (2026-12-27)."""
    from manifold3d import triangulate
    from . import bodies

    rims = [loop[::-1] for loop in loops]       # (a filling runs the other way round from the triangles beside it)
    sound = [len(set(r)) == len(r) for r in rims]
    sizes = [len(r) for r in rims]
    at = np.repeat(np.arange(len(rims)), sizes)
    X = pts[np.concatenate(rims)]
    first = np.r_[0, np.cumsum(sizes)]
    vector = [np.cross(X[a:b] - X[a:b].mean(axis=0), np.roll(X[a:b] - X[a:b].mean(axis=0), -1, axis=0)).sum(axis=0) / 2
              for a, b in zip(first[:-1], first[1:])]
    floor = bodies._floor(pts, tris)
    done, faces, told, piece = set(), [], [], None
    for i in np.argsort([-float(np.linalg.norm(v)) for v in vector], kind="stable").tolist():
        if i in done or not sound[i]:
            continue
        mid, n, off = _flat_through(X[first[i]:first[i + 1]])
        if off > floor:
            continue
        # (within two steps of this rim's own plane, as both may be one off; then all of them within one of their common plane)
        far = np.zeros(len(rims))
        np.maximum.at(far, at, np.abs((X - mid) @ n))
        group = [j for j in range(len(rims)) if j not in done and sound[j] and (j == i or far[j] <= 2 * floor)]
        if len({float(vector[j] @ n) > 0 for j in group}) < 2:
            continue                    # (all run the same way: separate faces)
        mid, n, off = _flat_through(np.concatenate([X[first[j]:first[j + 1]] for j in group]))
        if off > floor:
            continue
        u, v = walls._frame(n)
        P = np.c_[(X - mid) @ u, (X - mid) @ v]
        flat = np.concatenate(rims)
        named = {frozenset(range(first[j], first[j + 1])): j for j in group}
        for outer, holes, up in walls._regions([list(range(first[j], first[j + 1])) for j in group], P):
            if not holes:
                continue
            face = [list(outer)] + [list(q) for q in holes]
            order = np.concatenate(face)
            t = order[np.asarray(triangulate([P[q] for q in face]), dtype=np.int64)]
            if not _covers(t, face, P, floor):
                continue
            t = flat[t if up else t[:, ::-1]]
            if HOLES_APART:     # (a hole that touches the outline at a corner: the triangulator lays triangles without area between its two copies)
                t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])]
            rim = {(min(a, b), max(a, b)) for q in face for a, b in zip(flat[q].tolist(), np.roll(flat[q], -1).tolist())}
            if any((min(a, b), max(a, b)) in taken and (min(a, b), max(a, b)) not in rim for a, b in _edges(t).tolist()):
                continue
            faces.append(t)
            done |= {named[frozenset(q)] for q in face}
            if piece is None:
                piece = _pieces(tris)
                at_corner = np.full(len(pts), -1, dtype=np.int64)
                at_corner[tris] = piece[:, None]
            home, rims_of = at_corner[flat[outer[0]]], [at_corner[flat[q[0]]] for q in holes]
            told.append((sum(k == home for k in rims_of),
                         [float(np.abs((pts[tris[piece == k]] - mid) @ n).max()) for k in sorted(set(rims_of) - {home})], floor))
    return faces, [loop for j, loop in enumerate(loops) if j not in done], told


def _rims_words(told):
    """The user's sentence for the flat faces _rims_together closed, after "N holes filled"."""
    many = len(told) > 1
    holes, off = sum(h for h, _, _ in told), [d for _, reach, _ in told for d in reach]
    words = f"{len(told)} of them {'missing flat faces, closed as one face each' if many else 'a missing flat face, closed as one face'}"
    if holes:
        words += f", {holes} hole{'s' if holes > 1 else ''} in {'them' if many else 'it'} left open"
    if off:
        some = len(off) > 1
        words += (f"; {len(off)} loose piece{'s' if some else ''} of the mesh lying there {'were' if some else 'was'} joined to {'them' if many else 'it'}, "
                  + (f"standing off by up to {max(off):.3g} mm" if max(off) > max(f for _, _, f in told) else "flat in the face"))
    return words


def _covers(t, face, P, floor):
    """Whether the triangles t fill the flat face (its outline, then its holes, as rows of P) and nothing else: each rim edge run once,
    every other edge once each way, and the areas agree to a step's width along the rims."""
    if not len(t):
        return False
    runs = {}
    for a, b in _edges(t).tolist():
        runs[(a, b)] = runs.get((a, b), 0) + 1
    rim = {(a, b) for q in face for a, b in zip(q, q[1:] + q[:1])}
    if any(k != 1 for k in runs.values()) or not rim <= set(runs):
        return False
    if any((b, a) not in runs for a, b in runs if (a, b) not in rim) or any((b, a) in runs for a, b in rim):
        return False
    a, b, c = P[t[:, 0]], P[t[:, 1]], P[t[:, 2]]
    laid = 0.5 * float(np.abs((b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0]).sum())
    round_ = sum(float(np.linalg.norm(P[q] - P[np.roll(q, -1)], axis=1).sum()) for q in face)
    return abs(laid - sum(walls._loop_area(q, P) for q in face)) <= floor * round_


def _flat_scraps(pts, tris, open_before, floor=None):
    """(DESIGN_FILL_SCRAPS) The pieces the hole filling closed into nothing: (a flag a triangle, how many pieces).

    A remesher can leave loose patches lying in its own hole (Instant Meshes, on a cylinder's end). _fill_holes closes every ring
    of open edges by itself, so each patch got a lid and became a body of its own beside the right one, paper-thin: 26 such on three
    files. A piece (triangles joined across edges of exactly two) is one of them when it had an open edge before any hole was
    filled (open_before), is closed now, and encloses no more than two facings of one sheet can, each a step of the file off
    (bodies._no_thickness: the question asked before the filling of pieces the file wrote closed). A piece that was closed in the
    file is never asked. They go only if a closed piece that does enclose something stays: a file that is all flat is left as it is."""
    from . import bodies
    none = np.zeros(len(tris), bool), 0
    if not len(tris) or not len(open_before):
        return none
    m = len(tris)
    d = _edges(tris)
    owner = np.tile(np.arange(m), 3)
    n = max(int(tris.max()), int(open_before.max())) + 1
    key = lambda e: np.minimum(e[:, 0], e[:, 1]).astype(np.int64) * n + np.maximum(e[:, 0], e[:, 1])
    und = key(d)
    order = np.argsort(und, kind="stable")
    _, first, count = np.unique(und[order], return_index=True, return_counts=True)
    two = first[count == 2]
    k, piece = connected_components(coo_matrix((np.ones(len(two)), (owner[order[two]], owner[order[two + 1]])), shape=(m, m)),
                                    directed=False)
    if k < 2:
        return none
    # closed: each edge of it has an even number of its own triangles
    edge = np.repeat(np.arange(len(count)), count)
    uses, times = np.unique(piece[owner[order]].astype(np.int64) * len(count) + edge, return_counts=True)
    closed = np.ones(k, bool)
    closed[uses[times % 2 == 1] // len(count)] = False
    was_open = np.zeros(k, bool)
    was_open[piece[owner[np.isin(und, key(open_before))]]] = True
    a, b, c = (pts[tris[:, j]] for j in range(3))
    volume = np.abs(np.bincount(piece, np.einsum("ij,ij->i", a, np.cross(b, c)), minlength=k)) / 6
    floor = bodies._floor(pts, tris) if floor is None else floor
    rows = np.split(np.argsort(piece, kind="stable"), np.cumsum(np.bincount(piece, minlength=k))[:-1])
    flat = np.array([bool(closed[q]) and bodies._no_thickness(pts, tris[rows[q]], float(volume[q]), floor) for q in range(k)])
    if not (closed & ~flat).any():
        return none
    scraps = flat & was_open
    return scraps[piece], int(scraps.sum())


def _rim_facing(pts, tris, open_):
    """(DESIGN_RIM_AREA) The unit normal of the triangle on each open edge, as {(a, b): normal}; zero for one without area."""
    many = int(tris.max()) + 1
    e = _edges(tris)
    at = np.nonzero(np.isin(e[:, 0] * many + e[:, 1], open_[:, 0] * many + open_[:, 1]))[0]
    a, b, c = (pts[tris[at % len(tris), k]] for k in range(3))
    normal = np.cross(b - a, c - a)
    normal /= np.maximum(np.linalg.norm(normal, axis=1), 1e-300)[:, None]
    return dict(zip(map(tuple, e[at].tolist()), normal))


def _smallest(P, barred, beside):
    """(DESIGN_RIM_AREA) _triangulate's rule of the smallest area for a longer rim: (the costs, the corner each chord's
    triangle goes to), worked out for all chords of one length at once. barred: (a flag a pair of corners) no chord runs there.
    beside: the unit normal of the sound triangle across each rim edge, from its corner to the next.

    Past 60 corners the rim was flattened into its best-fit plane, which says nothing about how it bends: a lost round wall came
    back round from a coarse file and as a flat lid across the part from a finer one.

    The smallest area alone gives a round wall back only while it is short. The face of a long rounded edge (longer than about 3.6
    radii) is larger than a flat chord and two lids lying on the sound end faces, folded back over them. So as few triangles
    as can be fold back over their neighbour at a rim edge (RIM_FOLD), and the area decides among those patches. A long rounded INNER
    corner still comes back as a flat chord: there the two lids go on flat from the end faces, as the patch of a torn flat face does."""
    k = len(P)
    best, split = np.zeros((k, k)), np.zeros((k, k), int)
    fold = k * float(((P.max(axis=0) - P.min(axis=0)) ** 2).sum())      # (more than the area of any patch of k - 2 triangles)
    for gap in range(2, k):
        i = np.arange(k - gap)[:, None]
        j, m = i + gap, i + np.arange(1, gap)
        N = np.cross(P[m] - P[i], P[j] - P[i])
        twice = np.linalg.norm(N, axis=2)
        cost = best[i, m] + best[m, j] + 0.5 * twice
        back = lambda q, rim: np.einsum("...k,...k->...", N[:, q], beside[rim]) < -RIM_FOLD * twice[:, q]
        cost[:, 0] += fold * back(0, i[:, 0])
        cost[:, -1] += fold * back(-1, j[:, 0] - 1)
        if gap == k - 1:
            cost[0] += fold * back(slice(None), k - 1)[0]
        least = np.argmin(cost, axis=1)[:, None]
        split[i, j] = m[i, least]
        # (the last chord is the rim's own closing edge, which the mesh has: no chord to bar)
        best[i, j] = np.where(barred[i, j] & (gap < k - 1), np.inf, np.take_along_axis(cost, least, axis=1))
    return best, split


def _triangulate(pts, loop, taken=frozenset(), beside=None):
    """Triangles covering a loop of corners: the smallest total area over all ways of
    cutting it into triangles (dynamic programming, as in Liepa's hole filling) for
    loops of up to 60 corners, otherwise ears cut off in the loop's best-fit plane
    (beside, with DESIGN_RIM_AREA: a longer loop gets the smallest area too, see _smallest).
    No new edge runs between corners joined already (taken: (low, high) pairs); None
    if there is no way round them."""
    def free(i, j):
        return (min(loop[i], loop[j]), max(loop[i], loop[j])) not in taken
    k = len(loop)
    if k < 3:
        return None
    if k == 3:
        return np.array([loop])
    P = pts[loop]
    if beside is not None:
        best, split = _smallest(P, np.array([[not free(i, j) for j in range(k)] for i in range(k)]), beside)
    elif k <= 60:
        area = lambda i, j, m: 0.5 * np.linalg.norm(np.cross(P[j] - P[i], P[m] - P[i]))
        best = np.zeros((k, k))
        split = np.zeros((k, k), int)
        for gap in range(2, k):
            for i in range(k - gap):
                j = i + gap
                options = [best[i, m] + best[m, j] + area(i, m, j)
                           if (m == i + 1 or free(i, m)) and (m == j - 1 or free(m, j)) else np.inf
                           for m in range(i + 1, j)]
                m = int(np.argmin(options))
                best[i, j], split[i, j] = options[m], i + 1 + m
    if beside is not None or k <= 60:
        out, stack = [], [(0, k - 1)]
        while stack:
            i, j = stack.pop()
            if j - i < 2:
                continue
            m = split[i, j]
            out.append((loop[i], loop[m], loop[j]))
            stack += [(i, m), (m, j)]
        return np.array(out) if np.isfinite(best[0, k - 1]) else None
    # large loop: ear clipping in the best-fit plane
    mid = P.mean(axis=0)
    V = _right_vectors(P - mid)
    xy = (P - mid) @ V[:2].T
    signed = 0.5 * np.sum(xy[:, 0] * np.roll(xy[:, 1], -1) - np.roll(xy[:, 0], -1) * xy[:, 1])
    idx = list(range(k)) if signed > 0 else list(range(k))[::-1]
    out = []
    guard = 0
    while len(idx) > 3 and guard < 10 * k:
        guard += 1
        for t in range(len(idx)):
            i0, i1, i2 = idx[t - 1], idx[t], idx[(t + 1) % len(idx)]
            a, b, c = xy[i0], xy[i1], xy[i2]
            if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) <= 0:
                continue                    # reflex corner
            if len(idx) > 3 and not free(i0, i2):
                continue
            others = [xy[x] for x in idx if x not in (i0, i1, i2)]
            if any(_in_triangle(p, a, b, c) for p in others):
                continue
            out.append((loop[i0], loop[i1], loop[i2]) if signed > 0 else (loop[i2], loop[i1], loop[i0]))
            idx.pop(t)
            break
        else:
            break
    if len(idx) == 3:
        i0, i1, i2 = idx
        out.append((loop[i0], loop[i1], loop[i2]) if signed > 0 else (loop[i2], loop[i1], loop[i0]))
    elif len(idx) > 3:
        # couldn't clip (a twisted loop): a fan from a new corner in the middle
        return None
    return np.array(out)


def _in_triangle(p, a, b, c):
    def side(p1, p2, p3):
        return (p1[0] - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (p1[1] - p3[1])
    d1, d2, d3 = side(p, a, b), side(p, b, c), side(p, c, a)
    return not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0))


# ---------------------------------------------------------------- self-crossing specks

class _Crossings:
    """crossing_triangles for one mending, which asks before and after each of its steps: where none of them changed the mesh, as
    with most files, the answer is the one given before (on 1.33M triangles each search took 9 s of mending's 43). Told
    by the mesh's own numbers; the last two meshes are kept, as a weld that is refused goes back to the one before."""

    def __init__(self):
        self.known = []

    def __call__(self, pts, tris):
        for p, t, pairs in self.known:
            if np.array_equal(p, pts) and np.array_equal(t, tris):
                return pairs
        pairs = crossing_triangles(pts, tris)
        self.known = [*self.known[-1:], (np.array(pts), np.array(tris), pairs)]
        return pairs


def crossing_triangles(pts, tris):
    """Pairs of triangles (sharing no corner) that pass through each other."""
    if len(tris) < 2:
        return np.zeros((0, 2), int)
    T = pts[tris]
    lo, hi = T.min(axis=1), T.max(axis=1)
    ext = (hi - lo).max(axis=1)
    # (only triangles up to twice the usual size are compared: specks are made of small
    # triangles, and a big triangle crossing another is a body sunk into another)
    h = max(float(np.percentile(ext, 95)) * 2, 1e-6)
    small = ext <= h
    cells_lo = np.floor(lo / h).astype(np.int64)
    cells_hi = np.floor(hi / h).astype(np.int64)
    # small triangles: into every grid cell their box touches (at most 3 x 3 x 3)
    entries_t, entries_c = [], []
    idx = np.nonzero(small)[0]
    for dx in range(3):
        for dy in range(3):
            for dz in range(3):
                c = cells_lo[idx] + [dx, dy, dz]
                ok = np.all(c <= cells_hi[idx], axis=1)
                entries_t.append(idx[ok])
                entries_c.append(c[ok])
    et = np.concatenate(entries_t)
    ec = np.concatenate(entries_c)
    key = (ec[:, 0] * 73856093) ^ (ec[:, 1] * 19349663) ^ (ec[:, 2] * 83492791)
    if CROSS_CELLS:
        return _all_crossings(tris, T, lo, hi, cells_lo, et, ec, h)
    order = np.argsort(key, kind="stable")
    key, et = key[order], et[order]
    starts = np.r_[0, np.nonzero(key[1:] != key[:-1])[0] + 1]
    ends = np.r_[starts[1:], len(key)]
    # every entry with each one after it in its cell (up to 199 on: an overfull cell is
    # a pile of slivers, not a speck), written out directly rather than offset by offset
    pos = np.arange(len(key))
    end = np.repeat(ends, ends - starts)
    count = np.minimum(end - pos - 1, 199)
    if not count.sum():
        return np.zeros((0, 2), int)
    # (written a run of whole cells at a time, at most CROSS_CHUNK pairs: test part 11, 4.9 and 5.0 million
    # triangles whose density varies tenfold, asked for 894 million and 1,059 million pairs at once, 6.7 and 7.9 GiB an array,
    # and failed. A run holds whole cells, so each cell's pairs and its 199 cap are as before, and np.unique sorts: the same array)
    n = np.int64(len(tris))
    L = [np.ascontiguousarray(lo[:, k]) for k in range(3)]
    U = [np.ascontiguousarray(hi[:, k]) for k in range(3)]
    cum = np.cumsum(np.add.reduceat(count, starts))
    codes, held, sorted_len = [], 0, 0
    c0 = 0
    while c0 < len(starts):
        done = cum[c0 - 1] if c0 else 0
        c1 = max(int(np.searchsorted(cum, done + CROSS_CHUNK, side="right")), c0 + 1)
        cnt, p = count[starts[c0]:ends[c1 - 1]], pos[starts[c0]:ends[c1 - 1]]
        c0 = c1
        first = np.repeat(p, cnt)
        second = first + 1 + np.arange(len(first)) - np.repeat(np.cumsum(cnt) - cnt, cnt)
        a, b = et[first], et[second]
        # boxes apart: not a crossing (checked before the duplicates are sorted out, as it
        # leaves far fewer to sort)
        # (one axis at a time, each on the pairs left by the one before: tens of millions of
        # pairs come from crowded cells, and most part on the first axis)
        for k in range(3):
            ov = (L[k][a] <= U[k][b]) & (U[k][a] >= L[k][b])
            a, b = a[ov], b[ov]
        a, b = np.minimum(a, b), np.maximum(a, b)
        codes.append(a.astype(np.int64) * n + b)
        held += len(codes[-1])
        if held > max(CROSS_CHUNK, 2 * sorted_len) and len(codes) > 1:
            # (sorted out only when what is kept passes a run's size and has doubled since the last time: one sort at the end, as
            # before, wherever it fits, and on the crowded meshes a few sorts in all; sorting at every run once past the size made
            # the pinion housing's 53 runs re-sort up to 100 million codes each time, 6 times slower)
            codes = [np.unique(np.concatenate(codes))]
            held = sorted_len = len(codes[0])
    code = np.unique(np.concatenate(codes)) if len(codes) > 1 else np.unique(codes[0])
    del codes
    # (the tests below are per pair, so they run on runs of the sorted codes in order: the same array. The pinion housing
    # leaves 99.8 million pairs whose boxes overlap, and their corners at once took 30 GB)
    out = []
    step = max(CROSS_CHUNK // 4, 1)
    for s in range(0, len(code), step):
        c = code[s:s + step]
        pairs = np.c_[c // n, c % n]
        pairs = pairs[pairs[:, 0] != pairs[:, 1]]
        # sharing a corner: not a crossing (neighbours meet along an edge or at a point)
        share = (tris[pairs[:, 0]][:, :, None] == tris[pairs[:, 1]][:, None, :]).any(axis=(1, 2))
        pairs = pairs[~share]
        if not len(pairs):
            continue
        hit = np.zeros(len(pairs), bool)
        A, B = T[pairs[:, 0]], T[pairs[:, 1]]
        for X, Y in ((A, B), (B, A)):
            for k in range(3):
                hit |= _segment_hits_triangle(X[:, k], X[:, (k + 1) % 3], Y)
        out.append(pairs[hit])
    return np.concatenate(out) if out else np.zeros((0, 2), np.int64)


def _all_crossings(tris, T, lo, hi, cells_lo, et, ec, h):
    """crossing_triangles' pairs, all of them, whatever the order of the triangles (CROSS_CELLS).

    T: the triangles' corners; lo, hi: their boxes; cells_lo: the cell of each box's low corner; et, ec: the triangle and the
    cell of every entry; h: the cells' size. On 233 of 260 files some cell holds over 200 triangles, and testing each against
    the next 199 of its cell found 97 of 18,726 crossings on one, others in another order of the same triangles.

    A cell with more than CROSS_LEAF triangles is halved along the three axes, and so on, as an octree is (Meagher,
    "Geometric modeling using octree encoding", 1982), as long as its eight parts together hold no more pairs than it does:
    so the pairs tried are never more than those of the first cells, however the triangles lie.

    A fan of triangles round one corner can't be parted so, as the part with the corner holds them all: a disc of 20,000 took
    40 s. But two triangles that share a corner are never a crossing here, so each triangle is given
    to the fan of its busiest corner, and a fan's own pairs are neither tried nor counted. What stays slow is what truly has
    to be tried, many triangles through one spot that share no corner: 4,000 needles through one point are 8 million
    crossings, and take 12 s.

    A pair can share several cells. It is counted only in the one where the overlap of its two boxes has its low corner:
    that corner lies in both boxes, and in one cell of each size, so every pair is tried once and none is missed."""
    low = ec.min(axis=0)
    span = [int(x) for x in ec.max(axis=0) - low + 1]
    if span[0] * span[1] * span[2] < 2 ** 62:
        first = ec - low
        order = np.argsort((first[:, 0] * span[1] + first[:, 1]) * span[2] + first[:, 2], kind="stable")
    else:       # (a cell's number would not fit 64 bits: two cells far apart would become one)
        order = np.lexsort(ec.T)
    member, ec = et[order], ec[order]
    starts = np.r_[0, np.nonzero((ec[1:] != ec[:-1]).any(axis=1))[0] + 1]
    held = np.diff(np.r_[starts, len(ec)])      # triangles in each cell; member lists them, cell after cell
    top = ec[starts]                            # each cell's first cell, by number
    # each triangle's fan: its busiest corner (of equals the lowest), -1 where that has few triangles
    busy = np.bincount(tris.ravel())
    corners = np.sort(tris, axis=1)
    fan = np.take_along_axis(corners, busy[corners].argmax(axis=1)[:, None], axis=1)[:, 0]
    fan = np.where(busy[fan] > CROSS_LEAF, fan, -1)
    below, above = top * h, (top + 1) * h       # its box
    # the part of the first cell a halved cell stands for (unbounded until halved: the first cells go by their number)
    since, until = np.full(top.shape, -np.inf), np.full(top.shape, np.inf)
    n = np.int64(len(tris))
    codes = [np.zeros(0, np.int64)]
    _all_crossings.tried = 0        # pairs written out, for the tests

    def own_pairs(cell, member, cells):
        """Twice the pairs within one fan, for each cell."""
        f = fan[member]
        c, f = cell[f >= 0], f[f >= 0]
        if not len(c):
            return np.zeros(cells, np.int64)
        k, m = np.unique(c.astype(np.int64) * len(busy) + f, return_counts=True)
        return np.bincount(k // len(busy), weights=m * (m - 1.0), minlength=cells).astype(np.int64)

    def try_pairs(member, held, since, until, top):
        if not len(member):
            return
        cell = np.repeat(np.arange(len(held)), held)
        pos = np.arange(len(member))
        after = pos + 1                         # the first entry each one is tried against, up to its cell's end
        if (fan[member] >= 0).any():
            # (a cell's fans side by side: each of a fan's triangles is tried from the fan's end on)
            order = np.lexsort((fan[member], cell))
            member = member[order]
            f = fan[member]
            ends = np.r_[np.nonzero((f[1:] != f[:-1]) | (cell[1:] != cell[:-1]))[0] + 1, len(f)]
            after = np.where(f >= 0, ends[np.searchsorted(ends, pos, side="right")], after)
        count = np.repeat(np.cumsum(held), held) - after
        cum = np.r_[0, np.cumsum(count)]
        _all_crossings.tried += int(cum[-1])
        runs = [0]
        while runs[-1] < len(member):
            runs.append(max(int(np.searchsorted(cum, cum[runs[-1]] + CROSS_RUN, side="right")) - 1, runs[-1] + 1))

        def one_run(p0, p1):
            found = []
            cnt, p = count[p0:p1], pos[p0:p1]
            one = np.repeat(p, cnt)
            two = np.repeat(after[p], cnt) + np.arange(len(one)) - np.repeat(np.cumsum(cnt) - cnt, cnt)
            a, b, c = member[one], member[two], cell[one]
            for k in range(3):      # (one axis at a time, each on the pairs left by the one before)
                corner = np.maximum(lo[a, k], lo[b, k])
                ok = ((corner <= np.minimum(hi[a, k], hi[b, k])) & (corner >= since[c, k]) & (corner < until[c, k])
                      & (np.maximum(cells_lo[a, k], cells_lo[b, k]) == top[c, k]))
                a, b, c = a[ok], b[ok], c[ok]
            a, b = np.minimum(a, b), np.maximum(a, b)
            for s in range(0, len(a), max(CROSS_CHUNK // 4, 1)):
                x, y = a[s:s + max(CROSS_CHUNK // 4, 1)], b[s:s + max(CROSS_CHUNK // 4, 1)]
                # sharing a corner: not a crossing (neighbours meet along an edge or at a point)
                own = ~(tris[x][:, :, None] == tris[y][:, None, :]).any(axis=(1, 2))
                x, y = x[own], y[own]
                hit = np.zeros(len(x), bool)
                for X, Y in ((T[x], T[y]), (T[y], T[x])):
                    for k in range(3):
                        hit |= _segment_hits_triangle(X[:, k], X[:, (k + 1) % 3], Y)
                found.append(x[hit].astype(np.int64) * n + y[hit])
            return found
        if len(runs) > 2 and CROSS_THREADS > 1:
            with ThreadPoolExecutor(CROSS_THREADS) as pool:
                every = list(pool.map(one_run, runs[:-1], runs[1:]))
        else:
            every = map(one_run, runs[:-1], runs[1:])
        for found in every:
            codes.extend(found)

    for level in range(CROSS_LEVELS + 1):
        mid = (below + above) / 2
        cell = np.repeat(np.arange(len(held)), held)
        full = held[cell] > CROSS_LEAF
        m, c = member[full], cell[full]
        under, over = lo[m] < mid[c], hi[m] >= mid[c]
        into, part = [], []
        for k in range(8):
            ok = np.ones(len(m), bool)
            for axis in range(3):
                ok &= (over if k >> axis & 1 else under)[:, axis]
            into.append(m[ok])
            part.append(c[ok] * 8 + k)
        into, part = np.concatenate(into), np.concatenate(part)
        parts = np.bincount(part, minlength=len(held) * 8).reshape(-1, 8).astype(np.int64)
        now = held * (held - 1) - own_pairs(cell, member, len(held))
        then = (parts * (parts - 1)).sum(axis=1) - own_pairs(part, into, len(held) * 8).reshape(-1, 8).sum(axis=1)
        halve = (held > CROSS_LEAF) & (now > 0) & (then <= now) & (level < CROSS_LEVELS)
        rest = ~halve
        try_pairs(member[rest[cell]], held[rest], since[rest], until[rest], top[rest])
        ok = halve[part // 8]
        into, part = into[ok], part[ok]
        if not len(into):
            break
        order = np.argsort(part, kind="stable")
        member = into[order]
        part, held = np.unique(part[order], return_counts=True)
        up = (part[:, None] >> np.arange(3) & 1).astype(bool)
        p = part // 8
        below, above = np.where(up, mid[p], below[p]), np.where(up, above[p], mid[p])
        since, until, top = np.where(up, mid[p], since[p]), np.where(up, until[p], mid[p]), top[p]
    code = np.sort(np.concatenate(codes))
    return np.c_[code // n, code % n]


def _segment_hits_triangle(p, q, T):
    """Does segment p-q (strictly) cross triangle T (Moller-Trumbore)?"""
    d = q - p
    e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    h = np.cross(d, e2)
    a = np.einsum("ij,ij->i", e1, h)
    if SCALE_CROSS:
        #  a is a volume, length cubed: 1e-14 of the model's units missed test part 9's one crossing pair
        # (a = -1.04e-7 at full size, ~1e-16 in its copy at 1/1000), whose 2 slivers the full-size file splits. As a share
        # of the three lengths' product it is the same at any size (mmm/meshcheck.py tests its rays so)
        ok = np.abs(a) > CROSS_PARALLEL * (np.linalg.norm(d, axis=1) * np.linalg.norm(e1, axis=1) * np.linalg.norm(e2, axis=1))
    else:
        ok = np.abs(a) > 1e-14
    f = np.where(ok, 1 / np.where(ok, a, 1), 0)
    s = p - T[:, 0]
    u = f * np.einsum("ij,ij->i", s, h)
    qv = np.cross(s, e1)
    v = f * np.einsum("ij,ij->i", d, qv)
    t = f * np.einsum("ij,ij->i", e2, qv)
    eps = 1e-9
    return ok & (u > eps) & (v > eps) & (u + v < 1 - eps) & (t > eps) & (t < 1 - eps)


def _weld_crossings(pts, tris, crossings=None):
    """Join the corners of crossing triangles that lie within CROSS_WELD of each other, in one piece.
    An export can leave a corner in two or three places a few microns apart, and the triangles
    round them then pass through each other by that much. Cut out and patched with two rings of
    margin, as a speck, that costs what's around it: on Solar Panel Bracket Large, 5 crossing pairs
    among corners 0.003 to 0.02 mm apart took 55 triangles, 6 mm across, and flattened a ratchet tooth
    0.56 mm, the worst spot on the part. Joined,
    the crossings and the edges of three triangles go, and nothing moves by more than 0.002 mm.
    Kept only if there are fewer crossings, no new open edge or edge of three, and no triangle of any
    size turned over. Returns (tris, corners joined). crossings: the mending's own _Crossings, which may know the answer."""
    from scipy.spatial import cKDTree

    crossings = crossings or crossing_triangles
    pairs = crossings(pts, tris)
    if not len(pairs):
        return tris, 0
    corners = np.unique(tris[np.unique(pairs)])
    if SCALED:
        # (DESIGN_REPAIR_SCALED: no length. A corner the export wrote twice lies nearer its twin than any real neighbour, so
        # two corners of crossing triangles are joined when they are closer than the shortest edge at either of them; the
        # checks below (fewer crossings, no new open edge or edge of three, nothing turned over) keep a wrong join out, as
        # they kept CROSS_WELD's)
        e = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
        ln = np.linalg.norm(pts[e[:, 0]] - pts[e[:, 1]], axis=1)
        shortest = np.full(len(pts), np.inf)
        np.minimum.at(shortest, e[:, 0], ln)
        np.minimum.at(shortest, e[:, 1], ln)
        reach = float(shortest[corners].max()) if len(corners) else 0.0
        near = cKDTree(pts[corners]).query_pairs(reach, output_type="ndarray") if reach > 0 else np.zeros((0, 2), np.int64)
        if len(near):
            d = np.linalg.norm(pts[corners[near[:, 0]]] - pts[corners[near[:, 1]]], axis=1)
            # (and no further apart than the mesh's typical chord deflection: joining moves the surface by that much, and
            # a move beyond what the mesh itself shows is a change of shape, not a corner written twice. Corners 0.5 apart
            # beside edges of 1.5 were joined without it, 2026-12-04)
            near = near[d < np.minimum(np.minimum(shortest[corners[near[:, 0]]], shortest[corners[near[:, 1]]]),
                                       _lim("shift", CROSS_WELD))]
    else:
        near = cKDTree(pts[corners]).query_pairs(CROSS_WELD, output_type="ndarray")
    if not len(near):
        return tris, 0
    a, b = corners[near[:, 0]], corners[near[:, 1]]
    piece = _pieces(tris)
    of = np.full(len(pts), -1, dtype=np.int64)
    of[tris.ravel()] = np.repeat(piece, 3)
    same = of[a] == of[b]
    a, b = a[same], b[same]
    if not len(a):
        return tris, 0
    n, comp = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(len(pts), len(pts))), directed=False)
    uses = np.bincount(tris.ravel(), minlength=len(pts))
    to = np.arange(len(pts))
    touched = np.unique(np.r_[a, b])
    joined = 0
    for c in np.unique(comp[touched]).tolist():
        group = touched[comp[touched] == c]
        to[group] = group[np.argmax(uses[group])]
        joined += len(group) - 1
    moved = to[tris]
    keep = (moved[:, 0] != moved[:, 1]) & (moved[:, 1] != moved[:, 2]) & (moved[:, 2] != moved[:, 0])
    before = np.cross(pts[tris[:, 1]] - pts[tris[:, 0]], pts[tris[:, 2]] - pts[tris[:, 0]])
    after = np.cross(pts[moved[:, 1]] - pts[moved[:, 0]], pts[moved[:, 2]] - pts[moved[:, 0]])
    changed = (moved != tris).any(axis=1) & keep
    # (a triangle with next to no area has no direction to keep)
    if SCALED:
        # (DESIGN_REPAIR_SCALED: a triangle has no direction to keep when its height over its longest side is under what the
        # file can state; |cross| is twice the area, so that height is |cross| / longest side)
        longest = np.max(np.stack([np.linalg.norm(pts[tris[:, i]] - pts[tris[:, (i + 1) % 3]], axis=1) for i in range(3)]), axis=0)
        big = np.linalg.norm(before, axis=1) > _floor(pts, tris) * longest
    else:
        big = np.linalg.norm(before, axis=1) > WELD_FLAT
    if ((before * after).sum(axis=1)[changed & big] < 0).any():
        return tris, 0
    new = moved[keep]
    if (len(_open_edges(new)) > len(_open_edges(tris)) or len(_overused(new)) > len(_overused(tris))
            or len(crossings(pts, new)) >= len(pairs)):
        return tris, 0
    return new, joined


_LIMITS = {}      # (DESIGN_REPAIR_SCALED: the speck limits for the mesh being mended, set by _speck_limits)


def _speck_limits(pts, tris, floor):
    """DESIGN_REPAIR_SCALED: how far a speck's patch may move the surface, from the mesh itself, measured on the mesh before
    anything is cut, with the same call the judge makes later (mmm.fidelity.mesh_deflection, mesh_noise), so repair and judge
    agree on what "too far" means. A repair may move the surface no further than the mesh itself stands off its design: below
    that a patch can't be told from the tessellation, above it the mesh says something else. The two old limits drew a typical
    move against a worst one (SPECK_SHIFT 0.05 on average, SPECK_WORST 0.5 anywhere), which is what the deflection's own two
    statistics are: its 95th percentile (typical) and its 99.5th (high). Each is at least the scan noise, and at least the
    file's floor (an all-flat mesh has deflection 0: then only a patch that moves the surface by no more than the file can
    state passes, and the speck is left for the next try and, failing all, in repair.left, reported). PATCH_SHOWS (0.1) is the
    high deflection too: a patch shows when it stands off further than the mesh's own coarseness. SPECK_SHIFT_MOST (0.5) was a
    trade-off, not a limit: still cut when moving that far, as a crossing left in the mesh costs the build far more (test part 12
: 7,836 faces -> 29,458, not valid). It becomes a choice: when no candidate cut is within the mesh's own limits, the one
    with the least worst stray is cut (_self_crossing_specks). The two statistics are the judge's own: fidelity.chord_deflection
    returns the 95th and 99.5th percentiles, so repair adds no number of its own. No length is fixed here."""
    _LIMITS.clear()
    if not SCALED or not len(tris):
        return
    from mmm import fidelity
    typical, high = fidelity.mesh_deflection(np.asarray(pts, float), np.asarray(tris))
    noise = float(fidelity.mesh_noise(np.asarray(pts, float), np.asarray(tris)))
    lo = float(floor or 0.0)
    _LIMITS.update(shift=max(float(typical), noise, lo), worst=max(float(high), noise, lo), shows=max(float(high), noise, lo))


def _patches(pts, tris, members):
    """Whether cutting these triangles out leaves a hole that patches without a new open edge or a new edge of three or more
    triangles (the test repair() applies to the patched mesh), and with fewer crossing pairs than before."""
    mask = np.zeros(len(tris), bool)
    mask[members] = True
    holes, over = len(_open_edges(tris)), len(_overused(tris))
    p_pts, patched, _ = _fill_holes(pts, tris[~mask])
    if len(_open_edges(patched)) > holes or len(_overused(patched)) > over:
        return False
    # (and it must leave fewer crossings than it found: a narrow cut's patch runs right beside the crossing and can pass through
    # the mesh again; ABC 00000492 and test part 25 kept 31 and 30 crossing pairs that way)
    return len(crossing_triangles(p_pts, patched)) < len(crossing_triangles(pts, tris))


def _choose_cuts(pts, tris, pieces, pairs, core, own, around, stray):
    """DESIGN_REPAIR_SCALED: which triangles to cut, chosen over groups of specks, not speck by speck. Specks are linked when
    triangles of one pass through triangles of another (crossing pairs): one speck's cut can then clear the other's crossings,
    as today's two-ring cut for ABC 00004562's first speck clears its second's. Choosing each speck's cut alone took a narrow
    cut for the first that left the second's crossings, cut it at 0.69 where today's single cut strays 0.16.

    For each group, every set of candidate cuts is weighed: per speck, two rings of margin, one ring, none, and no cut at all
    when the group has more than one speck (so today's choice is always among the sets). A set counts only if it clears every
    crossing pair of the group, its hole patches without a new open edge or edge of three or more triangles, and the patch
    leaves fewer crossings than it found (_patches; without that last condition the least-damage choice left 175 crossing
    pairs on 00000492, when the repair loop gave up on a hole that would not close). Of the sets that count, the one with the
    least worst stray is cut; with DESIGN_REPAIR_SCALED=2 a group whose best set strays further than the mesh's high deflection
    is left in, reported in repair.left. If no set counts, every speck of the group takes its two-ring cut, as before. No
    number: the sets are bounded by the group's own specks (a group whose sets outnumber the mesh's triangles takes the two-ring
    cuts, so the work stays within the mesh's own size)."""
    import itertools
    keep = np.zeros(len(tris), bool)
    piece_of = np.full(len(tris), -1, dtype=np.int64)
    for k, members in enumerate(pieces):
        piece_of[members] = k
    parent = list(range(len(pieces)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    P = np.asarray(pairs, dtype=np.int64).reshape(-1, 2)
    for t1, t2 in P.tolist():
        p1, p2 = piece_of[t1], piece_of[t2]
        if p1 >= 0 and p2 >= 0 and find(p1) != find(p2):
            parent[find(p1)] = find(p2)
    groups = {}
    for k in range(len(pieces)):
        groups.setdefault(find(k), []).append(k)
    for ks in groups.values():
        members_all = np.concatenate([pieces[k] for k in ks])
        if not own[members_all].any():
            keep[members_all] = True        # (only separate pieces cross: patched with the rest, as before)
            continue
        inside = np.zeros(len(tris), bool)
        inside[members_all] = True
        gp = P[inside[P[:, 0]] | inside[P[:, 1]]]          # (the group's crossing pairs)
        options = []
        for k in ks:
            members = pieces[k]
            inner = members[core[members]]
            c = [x for x in (members, around(inner) if len(inner) else inner, inner) if len(x)]
            if len(ks) > 1:
                c.append(np.zeros(0, dtype=np.int64))
            options.append(c)
        if int(np.prod([len(o) for o in options])) > len(tris):
            keep[members_all] = True
            continue
        best = None
        scored = []
        for combo in itertools.product(*options):
            union = np.unique(np.concatenate([np.asarray(x, dtype=np.int64) for x in combo]))
            if not len(union):
                continue
            mask = np.zeros(len(tris), bool)
            mask[union] = True
            if not (mask[gp[:, 0]] | mask[gp[:, 1]]).all():
                continue                    # (a crossing pair of the group left standing)
            m, w = stray(union)
            scored.append((w, m, len(scored), union))
        for w, m, _, union in sorted(scored, key=lambda x: (x[0], x[1], x[2])):
            if _patches(pts, tris, union):
                best = (w, union)
                break
        if best is None:
            keep[members_all] = True        # (no set counts: the two-ring cuts, as before)
        elif not LEAVE_FAR or best[0] <= _LIMITS["worst"]:
            keep[best[1]] = True
        # (DESIGN_REPAIR_SCALED=2 and the best set strays further than the mesh shows: the group is left in, reported)
    return keep


def _lim(name, old):
    """The speck limit by name: the mesh's own (_speck_limits) with DESIGN_REPAIR_SCALED, else the old constant."""
    return _LIMITS.get(name, old)


def _self_crossing_specks(pts, tris, max_size):
    """Triangles to cut out: the small clusters of self-crossing triangles, with a
    margin of rings around each. None if there are none (or only large crossings,
    which are left alone: a body sunk into another is fused later, not cut). Sets
    _self_crossing_specks.between: whether only separate pieces cross where it cuts."""
    pairs = crossing_triangles(pts, tris)
    _self_crossing_specks.pairs = len(pairs)     # (for repair.left)
    if len(pairs):
        piece = _pieces(tris)
        own = np.zeros(len(tris), bool)          # (crossing its own piece)
        own[pairs[piece[pairs[:, 0]] == piece[pairs[:, 1]]].ravel()] = True
        _self_crossing_specks.own = own              # (for _visible_patches)
        _self_crossing_specks.core = np.zeros(len(tris), bool)
        _self_crossing_specks.core[np.unique(pairs)] = True   # (the crossing triangles themselves)
    if not len(pairs):
        return None
    bad = np.zeros(len(tris), bool)
    bad[np.unique(pairs)] = True
    # clusters of crossing triangles (linked through shared corners); the small ones go,
    # with a margin of rings of triangles around them
    cut = np.zeros(len(tris), bool)
    for members in _components(tris, bad):
        if np.ptp(pts[np.unique(tris[members])], axis=0).max() <= max_size:
            cut[members] = True
    if not cut.any():
        return None
    core = cut.copy()
    for _ in range(MARGIN_RINGS):
        cut |= np.isin(tris, np.unique(tris[cut])).any(axis=1)
    # each cut (with its margin) only if the patch across it stays near the surface it
    # replaces: on a coarse mesh the margin's rings are big triangles, and a crossing of
    # two pairs had 240 mm^2 cut away and patched flat, 213 mm^3 off (a mount); test14
    # lost 1,874 mm^3 to a "speck" 122 mm across. True specks move it 0.04 mm at most
    # (all together first: the pieces of one knot can each move the surface a little
    # and together hardly at all, Solar Arm Mount's four 0.05-0.07 mm, together 0.016)
    # (worked out on the triangles round the cut only: each corner's triangles listed once)
    corner_of = np.argsort(tris.ravel(), kind="stable")
    first = np.searchsorted(tris.ravel()[corner_of], np.arange(len(pts) + 1))

    def around(members):
        """The triangles with a corner on these."""
        v = np.unique(tris[members])
        return np.unique(np.concatenate([corner_of[first[x]:first[x + 1]] for x in v.tolist()]) // 3)

    def shift(members):
        at = around(members)
        return _patch_shift(pts, tris[at], np.isin(at, members))

    def close(members):
        """Whether the patch across these moves the surface little on average (SPECK_SHIFT)
        and nowhere far (SPECK_WORST). The average is a net volume: a patch standing off
        one way here and the other way there scores near nothing (bevel_small: 0.02 mm,
        a flat triangle 15 mm tall across a gear tooth 1.7 mm off it)."""
        at = around(members)
        moved, worst = _patch_shift(pts, tris[at], np.isin(at, members), worst=True)
        return moved <= _lim("shift", SPECK_SHIFT) and worst <= _lim("worst", SPECK_WORST)

    _self_crossing_specks.between = not own[cut].any()
    if _self_crossing_specks.between or close(np.nonzero(cut)[0]):
        return cut
    pieces = _components(tris, cut)
    if len(pieces) > SPECK_TRIALS:
        return None     # (a mesh crossing itself all over: no speck to cut)
    keep = np.zeros(len(tris), bool)
    def stray(members):
        """(moved on average, worst): what the patch across these does, as close() measures it."""
        at = around(members)
        return _patch_shift(pts, tris[at], np.isin(at, members), worst=True)

    if _LIMITS:
        keep = _choose_cuts(pts, tris, pieces, pairs, core, own, around, stray)
        _self_crossing_specks.between = not own[keep].any()
        return keep if keep.any() else None
    for members in pieces:
        moved = shift(members)
        if moved <= _lim("shift", SPECK_SHIFT):
            # (on average close, but far somewhere: fewer rings of margin make a smaller
            # hole, patched closer to the surface; bevel_small's two-ring cut strayed 1.7 mm,
            # its one-ring cut 0.004. If none is close everywhere, the cut stays as it was:
            # a crossing left in the mesh costs the build far more, see below)
            inner = members[core[members]]
            for trial in (members, around(inner), inner):
                if len(trial) and close(trial):
                    keep[trial] = True
                    break
            else:
                keep[members] = True
            continue
        # else the cut with one ring of margin, if it moves the surface clearly less: a wall
        # poking 0.004 mm through a big flat triangle had 97 triangles cut round it with
        # two rings (0.89 mm off), 31 with one (0.02 mm). Still cut if it moves it up to
        # SPECK_SHIFT_MOST: a crossing left in the mesh costs the build far more (the GPS
        # body's, 0.22 mm off, left alone: 7,836 faces -> 29,458, not valid). Where only
        # pieces cross each other the cut lies inside the other body, fused away later:
        # it need only patch (Assembly 378 faces so, 423 left alone)
        if not own[members].any():
            keep[members] = True        # (patched with the rest, as before)
            continue
        # (the narrow cut only if clearly gentler: its patch runs right beside the
        # crossing, and on the GPS body, 0.22 mm against 0.26, curves round it then left
        # gaps every try: 7,836 faces -> 27,571)
        best = members
        inner = members[core[members]]
        if len(inner) and (narrow_moved := shift(narrow := around(inner))) < NARROW_GAIN * moved:
            moved, best = narrow_moved, narrow
        if moved <= SPECK_SHIFT_MOST:
            keep[best] = True
    _self_crossing_specks.between = not own[keep].any()
    return keep if keep.any() else None


def _closest_on_triangles(p, A, B, C):
    """Distance from each point p (n, 3) to the nearest of the triangles ABC (m, 3 each)."""
    p = p[:, None, :]
    ab, ac, ap = B - A, C - A, p - A
    d1, d2 = np.einsum("ijk,jk->ij", ap, ab), np.einsum("ijk,jk->ij", ap, ac)
    bp, cp = p - B, p - C
    d3, d4 = np.einsum("ijk,jk->ij", bp, ab), np.einsum("ijk,jk->ij", bp, ac)
    d5, d6 = np.einsum("ijk,jk->ij", cp, ab), np.einsum("ijk,jk->ij", cp, ac)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
    den = np.where(np.abs(va + vb + vc) > 1e-30, va + vb + vc, 1e-30)
    v, w = vb / den, vc / den
    # (inside the triangle: the projection; else the nearest point of its three edges)
    q = A + v[..., None] * ab + w[..., None] * ac
    inside = (va >= 0) & (vb >= 0) & (vc >= 0)

    def seg(P0, P1):
        d = P1 - P0
        t = np.clip(np.einsum("ijk,jk->ij", p - P0, d) / np.maximum(np.einsum("jk,jk->j", d, d), 1e-30), 0, 1)
        return P0 + t[..., None] * d

    best = np.where(inside[..., None], q, seg(A, B))
    dist = np.linalg.norm(p - best, axis=2)
    for P0, P1 in ((B, C), (C, A)):
        dist = np.minimum(dist, np.where(inside, dist, np.linalg.norm(p - seg(P0, P1), axis=2)))
    return dist.min(axis=1)


def _own_patch(new, cut_tris):
    """(DESIGN_OWN_PATCH) Of the triangles a hole filling added, those of the patch over the cut's own hole: joined, through
    corners they share, to a corner of the cut triangles. _fill_holes closes every open loop of the mesh at once, so the new
    triangles also hold the file's other holes: test part 25 (54 open edges in the file) recorded its speck patch as moving the
    surface 200 mm, measured from a fill near (-262, 438, -53) to the cut near (-190, 431, -244); the patch itself moves it
    about 0.26 mm. Topology only: no number."""
    if not len(new):
        return new
    k = len(new)
    rows = np.repeat(np.arange(k), 3)
    n = int(max(new.max(), cut_tris.max())) + 1
    g = coo_matrix((np.ones(len(rows)), (rows, k + new.ravel())), shape=(k + n, k + n))
    _, comp = connected_components(g + g.T, directed=False)
    seeds = set(comp[k + np.unique(cut_tris)].tolist())
    return new[np.isin(comp[:k], list(seeds))]


def _visible_patches(pts, tris, cut, patched):
    """The triangles of each cut (where only separate pieces cross) whose patch shows:
    points of its new triangles outside every other piece and further than PATCH_SHOWS
    from the triangles it replaced."""
    shows = np.zeros(len(tris), bool)
    own = getattr(_self_crossing_specks, "own", None)
    new = patched[len(tris) - int(cut.sum()):]
    if not len(new) or own is None or len(own) != len(tris):
        return shows
    piece = _pieces(patched)
    new_piece = piece[len(patched) - len(new):]
    corner = {}
    comps = _components(tris, cut)
    for k, members in enumerate(comps):
        for v in np.unique(tris[members]).tolist():
            corner.setdefault(v, k)
    ready = {}
    W = np.array([(1 / 3, 1 / 3, 1 / 3), (0.6, 0.2, 0.2), (0.2, 0.6, 0.2), (0.2, 0.2, 0.6)])
    nudge = 1e-4 * max(1.0, float(np.ptp(pts, axis=0).max()))
    for k, members in enumerate(comps):
        if own[members].any():
            continue            # (crossing its own piece: checked by _self_crossing_specks)
        mine = np.array([corner.get(int(t[0]), -1) == k for t in new])
        if not mine.any():
            continue
        T = pts[new[mine]]
        P = np.einsum("wj,ijk->iwk", W, T).reshape(-1, 3)
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        n = np.repeat(n / np.maximum(np.linalg.norm(n, axis=1), 1e-30)[:, None], len(W), axis=0)
        R = pts[tris[members]]
        off = _closest_on_triangles(P, R[:, 0], R[:, 1], R[:, 2]) > _lim("shows", PATCH_SHOWS)
        if not off.any():
            continue
        pc = int(np.bincount(new_piece[mine]).argmax())
        if pc not in ready:
            others = piece != pc
            ready[pc] = _ray_ready(pts, patched[others]) if others.any() else None
        if ready[pc] is None:
            shows[members] = True
            continue
        hidden = [_inside(ready[pc], q + nudge * m) or _inside(ready[pc], q - nudge * m)
                  for q, m in zip(P[off], n[off])]
        if not all(hidden):
            shows[members] = True
    return shows


def _pieces(tris):
    """Which connected piece (through shared corners) each triangle is in."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n = int(tris.max()) + 1
    e = _edges(tris)
    _, label = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)
    return label[tris[:, 0]]


def _patch_shift(pts, tris, cut, worst=False):
    """How far, on average, patching the hole left by cutting these triangles out moves
    the surface (mm: the volume between them over the area cut); inf if it won't patch.
    With ``worst``, (that, the farthest the patch and the triangles cut stray from each
    other: _strays)."""
    rim = np.zeros(int(tris.max()) + 1, bool)
    rim[np.intersect1d(tris[cut], tris[~cut])] = True
    e = _edges(tris)
    rest = np.tile(~cut, 3) & rim[e].all(axis=1)
    e = e[rest]
    n = np.int64(len(rim))
    fwd, back = e[:, 0] * n + e[:, 1], e[:, 1] * n + e[:, 0]
    open_ = e[~np.isin(fwd, back)]
    if len(open_) > SPECK_RIM:
        return (np.inf, np.inf) if worst else np.inf   # (no speck: and patching a loop of thousands took minutes)
    loops = _loops(open_)
    if not loops or sum(len(l) for l in loops) != len(open_):
        return (np.inf, np.inf) if worst else np.inf
    taken = set(zip(np.minimum(e[:, 0], e[:, 1]).tolist(), np.maximum(e[:, 0], e[:, 1]).tolist()))
    patch = []
    for loop in loops:
        p = _triangulate(pts, loop[::-1], taken)
        if p is None:
            return (np.inf, np.inf) if worst else np.inf
        patch.append(p)
        taken |= {(min(a, b), max(a, b)) for a, b in _edges(p).tolist()}
    T = pts[tris[cut]]
    P = pts[np.vstack(patch)]
    six = lambda X: np.einsum("ij,ij->i", X[:, 0], np.cross(X[:, 1], X[:, 2])).sum()
    area = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1).sum()
    moved = abs(six(P) - six(T)) / 6 / max(area, 1e-12)
    return (moved, _strays(P, T)) if worst else moved


def _strays(P, T, block=512):
    """The farthest any of the triangles P (k, 3, 3) and T stand from the other set (mm),
    sampled at their corners, edge midpoints and centres."""
    def samples(X):
        mid = (X + np.roll(X, -1, axis=1)) / 2
        return np.concatenate([X.reshape(-1, 3), mid.reshape(-1, 3), X.mean(axis=1)])

    far = 0.0
    for a, b in ((P, T), (T, P)):
        q = samples(a)
        for i in range(0, len(q), block):
            far = max(far, float(_closest_on_triangles(q[i:i + block], b[:, 0], b[:, 1], b[:, 2]).max()))
    return far


def _components(tris, mask):
    """Groups of the masked triangles connected through shared corners."""
    idx = np.nonzero(mask)[0]
    parent = {int(i): int(i) for i in idx}

    def root(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    by_corner = {}
    for i in idx.tolist():
        for v in tris[i].tolist():
            by_corner.setdefault(v, []).append(i)
    for members in by_corner.values():
        r0 = root(members[0])
        for m in members[1:]:
            r = root(m)
            if r != r0:
                parent[r] = r0
    groups = {}
    for i in idx.tolist():
        groups.setdefault(root(i), []).append(i)
    return [np.array(g) for g in groups.values()]
