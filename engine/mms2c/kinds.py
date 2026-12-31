# Modified 2026-12-29 (words alone): the sentences on rounded numbers, a decimal grid,
# coarse rounds and blocks say what came with the file and what we did; a step is called decimal only where it is one (_said_grid).
# Modified 2026-12-27 (with DESIGN_COARSE_ASKS=1, standing on): the coarse kind's sentence says its curves were made round and asks about flat sides.
# Modified 2026-12-27, night (with DESIGN_COARSE_SIDES=1 and DESIGN_PRINT_COARSER=1, standing on): two sentences
# are told by what a user could act on: the coarse one by how many sides a round has, the one on rounded numbers only where the print is coarser than 32-bit numbers.
# kinds.py: new 2026-12-26: the kinds of file in one table. The three carts
# adopted before it are entered from it, and lay the same tools on the same bodies.
# Modified 2026-12-27: "made of blocks" has a reading of its own (_blocks); a kind may
# be measured without bringing a tool, and then only its sentence and its column come of it.
# Modified 2026-12-27 later (with DESIGN_CASE_SAG=1, standing on): the chords
# answer is read in both directions of a curve (casesag.py); the segmenter's own number is kept beside it.
# Modified 2026-12-27 last (with DESIGN_LIST_ORDER=1, off by default): told also says whose
# order the triangles are listed in. That is no kind of file and has no column.
# Modified 2026-12-28: the steps for adding a kind say what a fresh reader had to guess. Words alone.
"""The kinds of mesh file, one entry each: how the kind is told, when, and which tools it brings.

Until now a kind stood in twelve places written by hand. Now an entry here makes
the cart (carts.py), the list of answers its reading can give, the booking (booking.after_features), its line in the saved
record and its column on the engine map. a test runs one test over every entry.

To add a kind of file:
  1. Its tools, if it brings any: enter each in carts.py (R.instrument: its name, its stage, what it does, its switch), and have the
     engine ask route.has("its name") where the tool would be used. A kind that only tells the user something brings none: go to 2.
  2. The kind, an entry in KINDS below (every field is explained at the class Kind):
       name      also its cart's
       column    the engine map's column its files stand in. Where none fits, take the nearest and say so in a comment at the
                 entry. Don't add a column lightly, since the map is counted by it
       says      what it means for the user, and what they can do. The user reads the sentences of all the kinds a file is told
                 to be, one after the other (told). Read yours beside those of the kinds it overlaps; where two would contradict
                 each other, give the entry `said`, which sees the case and answers with another sentence or with None
       overlaps  the kinds a file can be at the same time. An overlap is stated on both entries
       needs     the reading, and which of its answers mean "this kind"
     Where a reader of the case tells the kind already, that is all. Where none does, measure it here, which takes five fields:
       measure   a function from what the engine holds at that moment (Body or Region) to a route.Reading
       reads     a new name for that reading
       answers   every answer the function can give (UNDECIDED is always allowed, and not listed)
       needs     {that name: (the answers that mean "this kind")}
       read      AFTER_FEATURES, or PER_REGION
     "made of blocks" is a complete example without tools: _treads, _blocks and the entry itself.
  3. In tests/engine/kinds_made.py, under the kind's name, a small made mesh of it and one that looks like it and isn't.
  (A kind that is only named needs no 3.)

  4. Run test_kinds.py and test_route.py: they say what is missing. Then try a new measurement once on a mesh of a real
     size, 100,000 triangles or more, and of another triangulation than the made one: every conversion waits for it, whatever its kind.
Two kinds told by one measurement: the first entry holds `measure` and all the answers; the second only names the reading in its
`needs`, as for a reader of the case (a reading is entered and measured once).

An entry without tools makes no cart. With a `measure` it is still read, and the user is told (told); a file the engine already
converts well needs no more than that. Without one it only names the kind: nothing is read for it, and its column is stated in the
record where the readings made anyway show it (columns)."""
import os
from dataclasses import dataclass, field
from typing import Callable, Mapping, Optional, Tuple

import numpy as np

from .identify import listorder
from .route import TOO_LITTLE, UNDECIDED, Reading, _indicated

COLUMNS = {       # the engine map's columns: its short name, its heading
    "fus": "Fusion or Onshape export", "occ": "OpenCascade or FreeCAD export", "scad": "OpenSCAD and coarse exports",
    "dig": "Digit-rounded file", "simple": "Few corners: origin not readable", "gmsh": "Meshed again from the design",
    "chord": "Remesh on the old triangles", "moved": "Remesh, corners moved", "block": "Blocks",
    "rebuilt": "Rebuilt surface", "scan": "3D scan"}

# when a kind is read
BY_A_READER = "by a reader of the case"        # booked with the file or the body, or read when a cart asks (booking.py, identify)
AFTER_FEATURES = "a body, after the features"  # measured here, on a Body (booking.after_features)
PER_REGION = "a region"                        # measured here, on a Region (booking.region)
MOMENTS = (BY_A_READER, AFTER_FEATURES, PER_REGION)


@dataclass(frozen=True)
class Body:
    """What a body's measurement gets. shells: the body's; tol: the tolerance its segmentation is given; plain: the same before
    the corners' accuracy tightened it; accuracy: that accuracy (None: not measured)."""
    shells: Tuple
    tol: float
    plain: float
    accuracy: Optional[float] = None


@dataclass(frozen=True)
class Region:
    """What a region's measurement gets: its own triangles (F, rows into V), and the surface found for it, if any."""
    V: np.ndarray
    F: np.ndarray
    model: object = None


@dataclass(frozen=True)
class Kind:
    """One kind of file. name: also its cart's. column: the map's. says: a sentence for the user. needs: the reading and the
    answers that mean "this kind" (route.Need). said: what the user reads in its place, from the case's readings (None: nothing). read: when (MOMENTS). tools: what its cart adds (none: it only has a name).
    reads, answers, measure: for a kind measured here, the reading it makes, every answer it can give, and the function.
    overlaps: kinds a file can be at the same time; a made mesh of any other kind must not read as this one."""
    name: str
    column: str
    says: str
    needs: Mapping[str, object] = field(default_factory=dict)
    read: str = BY_A_READER
    tools: Tuple[str, ...] = ()
    state: str = "planned"
    reads: str = ""
    answers: Tuple[str, ...] = ()
    measure: Optional[Callable] = None
    overlaps: Tuple[str, ...] = ()
    said: Optional[Callable] = None


def _digits(v):
    return isinstance(v, str) and ("significant digits" in v or "decimals" in v)


# ---- measurements

CHORDS_PAST = "sag past the fit tolerance"
CHORDS_WITHIN = "sag within the fit tolerance"
ROUNDED_WHOLE = "every corner on one decimal grid"
ROUNDED_NOT = "not on one decimal grid"
# (2026-12-27, off) What reads as a coarsely saved curve is made round, and the user is asked. A part
# with flat sides can leave the same triangles as a coarse curve (a prism of nine sides or more, a gem with two rows of sides), so the sentence says that they were made round and where to look.
COARSE_ASKS = os.environ.get("DESIGN_COARSE_ASKS") == "1"
# (with the standing switches nobody is told this one: _said_coarse answers in its place, with the number of sides or not at all. It is
# said only where DESIGN_COARSE_SIDES or DESIGN_CASE_SAG is turned off by hand)
_COARSE_SAYS = ("Some curves in this file arrived coarse: its triangles cut across them by more than the usual allowance. We read them as true "
                "rounds. If flat sides were meant, the file can't tell us, so please check them in the finished model."
                if COARSE_ASKS else "Any curve in this mesh is coarse: its triangles cut across it by more than the usual allowance.")
# (2026-12-27, night, off) The sag says how deep the triangles cut in, not whether somebody meant flat sides: on 180 fresh exports with
# curves it told 138. What a user can act on is a full round of so few sides that they could be meant: nine to SIDES[1] (eight and
# fewer stay flat anyway). On the same exports 13 are told, and the one prism of twelve sides among 54 designs without a curve
# .
COARSE_SIDES = os.environ.get("DESIGN_COARSE_SIDES") == "1"
SIDES = (9, 16)         # sides of a full round that people also draw as flat sides: 10, 12, 16 (nine bend by 40 degrees, the edge of what is read as a curve)
# (2026-12-27, night, off) A text of 13 digits holds more than any binary STL: its reader need not hear that its numbers were rounded.
PRINT_COARSER = os.environ.get("DESIGN_PRINT_COARSER") == "1"
SURER = os.environ.get("DESIGN_NAMES_SURER") == "1"     # (2026-12-28, standing on) a name or a sentence only on signs that nothing else leaves (identify/exporter.py)
CASE_SAG = os.environ.get("DESIGN_CASE_SAG") == "1"     # (2026-12-27, standing on) the case reads the chords in both directions


BLOCKS = "steps one block wide"
BLOCKS_NOT = "no steps one block wide"
BLOCK_SHARE = 0.9     # share of the triangles that are half a square of the commonest side. 1.00 on ten files Blender remeshed in
#                       blocks; no other of 586 files of known kind had more than 0.56 of its edges that long
BLOCK_TREADS = 0.01   # share of the squares that are a step's tread (below). A grid laid over a plain bracket has none
BLOCK_ROUND = 8       # float32 steps an edge may be off
BLOCK_LOOK = 4000     # triangles looked at first: nearly every other mesh is told by them, in a millisecond


def _chords(b):
    """The Segmenter's own measurement (cad.shell_chords: the typical chord sag) against the tolerance the
    pipeline gives the body's segmentation: the very line stated.applies() cuts at. Undecided (too little) where no shell has
    the few smooth bends a sag is read from.
    (DESIGN_CASE_SAG) The case reads its own, in both directions of a curve (casesag.sag), for the user and the map; the segmenter's
    stays in the data under "segmenter". The two can lie on different sides of the tolerance: stated.applies() goes on cutting at
    the segmenter's, and the cart's one tool has nothing else to decide, so no saved file changes."""
    from mmm.cad import shell_chords
    sags = [float(shell_chords(s.V, s.F, s.topo)[0]) for s in b.shells]
    segmenter = sags
    if CASE_SAG:
        from .casesag import sag as both_ways
        rounds = [] if COARSE_SIDES else None
        sags = [both_ways(s.V, s.F, rounds)[0] for s in b.shells]
    sag = max(sags) if sags else 0.0
    data = {"sag": sags, "tolerance": b.tol, "plain": b.plain, "accuracy": b.accuracy}
    if CASE_SAG:
        data["segmenter"] = segmenter
        if rounds is not None:
            data["rounds"] = sorted(set(rounds))
    if PRINT_COARSER:
        data["top"] = max((float(np.abs(s.V).max()) for s in b.shells if len(s.V)), default=0.0)      # (for _said_print)
    how = (f"fit tolerance {b.tol:.3g}" + (f", tightened from {b.plain:.3g} by the corners' accuracy {b.accuracy:.3g}"
                                           if b.accuracy is not None and b.tol < b.plain else ""))
    if sag <= 0.0:
        return Reading(UNDECIDED, "no curved chords to read a sag from", None, data, (), TOO_LITTLE)
    if sag > b.tol:
        return Reading(CHORDS_PAST, f"chord sag {sag:.3g} > {how}", None, data)
    return Reading(CHORDS_WITHIN, f"chord sag {sag:.3g} <= {how}", None, data)


def _rounding(b):
    """Every shell rounded through and through (precision.whole_grid: every corner on the step, confirmed by
    corners inside curved surfaces). A body's, not the file's: a project's bodies can come from different files."""
    from mmm.precision import whole_grid
    got = [whole_grid(s.V, s.F) for s in b.shells]
    no = [why for step, why in got if step is None]
    if not got or no:
        return Reading(ROUNDED_NOT, no[0] if no else "no shell")
    return Reading(ROUNDED_WHOLE, got[0][1], None, {"steps": [step for step, _ in got]})


def _treads(V, F):
    """(share of the triangles that are half a square of one side, share of the squares that are a tread, the side). A tread is a
    square whose surface turns up at one side and down at the opposite one: the step of a staircase, one block wide. The second share
    is only counted where the first is met."""
    V, F = np.asarray(V, float), np.asarray(F)
    ends = ((0, 1), (1, 2), (2, 0))
    def halves(F, h=None):
        L = np.stack([np.linalg.norm(V[F[:, i]] - V[F[:, j]], axis=1) for i, j in ends], 1)
        h = float(np.median(L.min(1))) if h is None else h
        diag = np.abs(L - h * 2 ** 0.5) <= tol
        return ((np.abs(L - h) <= tol).sum(1) == 2) & (diag.sum(1) == 1), diag, h
    tol = BLOCK_ROUND * float(np.spacing(np.float32(np.abs(V).max()))) if len(V) else 0.0
    if SURER and len(V):
        # (a text of six digits holds a side of a block only to its last digit: half of it at either end of the diagonal, along both its directions)
        from mmm.precision import file_writer
        w = file_writer()
        tol = max(tol, 2.0 * 2 ** 0.5 * float(w.u(float(np.abs(V).max())))) if w is not None else tol
    if not len(F):
        return 0.0, 0.0, 0.0
    half, diag, h = halves(F[::max(1, len(F) // BLOCK_LOOK)])
    if half.mean() < BLOCK_SHARE:
        return float(half.mean()), 0.0, h
    half, diag, h = halves(F, h)
    if half.mean() < BLOCK_SHARE:
        return float(half.mean()), 0.0, h
    T = V[F]
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-300)[:, None]
    mid = T.mean(1)
    E = np.sort(np.concatenate([F[:, e] for e in ends]), 1)
    tri, slot = np.tile(np.arange(len(F)), 3), np.repeat(np.arange(3), len(F))
    o = np.lexsort((E[:, 1], E[:, 0]))
    E, tri, slot = E[o], tri[o], slot[o]
    first = np.r_[True, (E[1:] != E[:-1]).any(1)]
    at = np.nonzero(first)[0]
    at = at[np.diff(np.r_[at, len(E)]) == 2]                 # (an edge where two blocks touch has four triangles: it says nothing)
    a, b, i, j = tri[at], tri[at + 1], slot[at], slot[at + 1]
    rise = ((mid[b] - mid[a]) * n[a]).sum(1)                  # above the first triangle's plane: the surface turns up there
    turn = np.zeros((len(F), 3), int)
    turn[a, i] = turn[b, j] = np.where(np.abs(rise) > 0.1 * h, np.sign(rise), 0)
    d = diag[a, i] & diag[b, j] & (turn[a, i] == 0)           # two halves of one square
    a, b, i, j = a[d], b[d], i[d], j[d]
    # (the sides after the diagonal lie opposite each other, taken in each triangle's own order)
    tread = [turn[a, (i + k) % 3] * turn[b, (j + k) % 3] < 0 for k in (1, 2)]
    return float(half.mean()), float((tread[0] | tread[1]).mean()) if len(a) else 0.0, h


def _blocks(b):
    """Every shell is a staircase of blocks: all its triangles are halves of squares of one size, and some squares are treads. (Read
    on the body as it is converted: a mesh thinned for its size has lost its squares, and isn't told.)"""
    got = [_treads(s.V, s.F) for s in b.shells]
    if not got:
        return Reading(BLOCKS_NOT, "no shell")
    half, tread, h = min(got, key=lambda g: (g[1], g[0]))
    how = f"{half:.0%} of the triangles are half a square of side {h:.4g}"
    if half < BLOCK_SHARE:
        return Reading(BLOCKS_NOT, how)
    how += f"; {tread:.1%} of the squares are steps one block wide"
    return Reading(BLOCKS if tread >= BLOCK_TREADS else BLOCKS_NOT, how, None, {"side": h, "treads": tread})


def _said_coarse(case, says):
    """(DESIGN_COARSE_SIDES) The coarse sentence, where a full round has SIDES sides, and how many."""
    r = case.reading("chords") if COARSE_SIDES else None
    if r is None or "rounds" not in (r.data or {}):
        return says
    few = [n for n in r.data["rounds"] if SIDES[0] <= n <= SIDES[1]]
    if not few:
        return None
    n = f"{few[0]}" if few[0] == few[-1] else f"{few[0]} to {few[-1]}"
    return (f"Some rounds in this file arrived with only {n} flat sides. We read them as true rounds. If flat sides were meant, "
            "the file can't tell us, so please check them in the finished model.")


def _said_print(case, says):
    """(DESIGN_PRINT_COARSER) The sentence on rounded numbers, unless the print's last digit (twice what it can put a value off) is no
    wider than the spacing of 32-bit numbers at the body's largest coordinate."""
    r = case.reading("precision")
    if SURER and r is not None and (str(r.value).startswith("undecided") or (r.data or {}).get("drawn")):
        # (a box drawn on tenths needs no more digits than it has: nothing was lost; and where the format itself is open, nothing is said)
        return None
    if not PRINT_COARSER:
        return says
    off, top = ((r.data or {}).get(k) if r is not None else None for r, k in ((case.reading("precision"), "off"), (case.reading("chords"), "top")))
    return None if off and top and 2 * off <= float(np.spacing(np.float32(top))) else says


def _said_grid(case, says):
    """(DESIGN_NAMES_SURER) The step is called decimal only where it is one: a power of ten in every shell. It may as well be binary
    (1/1024), or another (a part turned or scaled after its rounding); one is both, and is not called decimal either."""
    if not SURER:
        return says
    r = case.reading("rounding") if case is not None else None
    steps = (r.data or {}).get("steps") if r is not None else None
    if steps and all(s and s > 0 and s != 1 and abs(s / 10.0 ** round(np.log10(s)) - 1.0) < 1e-9 for s in steps):
        return says
    return says.replace("one decimal step", "one fixed step")


# ---- the kinds. The order is the order they are measured in, and their carts weighed in

_DIG, _GRID, _COARSE = "digit-rounded file", "rounded to a decimal grid", "chords past the fit tolerance"

# (2026-12-29, and
# with the preset Smooth no round is made and no flat step kept)
KINDS = (
    # (a text print rounds each value to its own last digit; where that is a fixed count of decimals the body is on a decimal
    # grid too. How coarse the chords are has nothing to do with either)
    Kind(_DIG, "dig", "This file arrived with rounded numbers: the program that saved it kept only a few digits, so each corner is known "
         "only to its last digit. That was done before we opened it.",
         needs={"precision": _digits}, tools=("print_reading",), state="adopted", overlaps=(_GRID, _COARSE), said=_said_print),
    # (the sag counts bends of up to 40 degrees, and at a chamfered corner the flats meet at 35: a box with plain chamfers, the known shape
    # chamfered_box_fine, reads as coarse too without DESIGN_CASE_SAG. The sentence is true of it)
    Kind(_COARSE, "scad", _COARSE_SAYS,
         needs={"chords": (CHORDS_PAST,)}, read=AFTER_FEATURES, tools=("stated_on_coarse",), state="adopted",
         reads="chords", answers=(CHORDS_PAST, CHORDS_WITHIN), measure=_chords, overlaps=(_DIG, _GRID), said=_said_coarse),
    Kind(_GRID, "dig", "This file arrived with every corner rounded to one decimal step by the program that saved it.",
         needs={"rounding": (ROUNDED_WHOLE,)}, read=AFTER_FEATURES, tools=("stated_floor",), state="adopted",
         reads="rounding", answers=(ROUNDED_WHOLE, ROUNDED_NOT), measure=_rounding, overlaps=(_DIG, _COARSE), said=_said_grid),
    # ---- read, and the user told: the engine converts it soundly as it is, flat face by flat face, so it brings no tool
    Kind("made of blocks", "block", "This file arrived built from small blocks, so its curves are staircases of small flat faces. If you "
         "have the model from before it was turned into blocks, that will give a better result, sooner.",
         needs={"blocks": (BLOCKS,)}, read=AFTER_FEATURES, reads="blocks", answers=(BLOCKS, BLOCKS_NOT), measure=_blocks),
    # ---- named only: no tools of their own yet, so no cart, and nothing is read for them
    Kind("Fusion or Onshape export", "fus", "Exported by Fusion or Onshape.", needs={"exporter": ("Fusion", "Onshape")}),
    Kind("OpenCascade or FreeCAD export", "occ", "Exported through OpenCascade, FreeCAD's kernel.",
         needs={"exporter": ("OpenCascade StlAPI", "FreeCAD Mesh.export")}),
    Kind("OpenSCAD export", "scad", "Exported by OpenSCAD.",
         needs={"exporter": lambda v: isinstance(v, str) and v.startswith("OpenSCAD")}),
    Kind("meshed again from the design", "gmsh", "Meshed from the design by Gmsh or Netgen.", needs={"exporter": ("Gmsh", "Netgen")}),
    Kind("remesh on the old triangles", "chord", "Meshed again from another mesh; the corners lie on its flat triangles.",
         needs={"remesh": ("2 on the input's chords (likely)",)}),
    Kind("remesh with moved corners", "moved", "Meshed again from another mesh, and the corners were moved.",
         needs={"remesh": ("3 moved freely (field-aligned quads)", "3 moved freely (likely), or a tool that kept the exporter's layout")}),
    Kind("3D scan", "scan", "Noisy points from a scanner.", needs={"mesh": ("scan",)}),
)
# (the map's "Few corners: origin not readable" has no entry: it is the origin's reader finding nothing to read, never a reading of its own.
# Nor has "Rebuilt surface", a surface laid anew through another mesh's corners: nothing reads it yet)
KIND = {k.name: k for k in KINDS}


def measured(moment, kinds=KINDS):
    return [k for k in kinds if k.read == moment]


def columns(case, kinds=KINDS):
    """The map's columns this case is known to belong to, in the map's order, from what has been read: nothing is read for it
    (a costly reading nobody asked for leaves its column out)."""
    seen = _Seen(case)
    got = {k.column for k in kinds if k.needs and _indicated(k.needs, seen)[0]}
    return [c for c in COLUMNS if c in got]


def told(case, kinds=KINDS):
    """What the user is told of this case: the sentence of each kind it is known to be, where the kind changes something or was
    measured here. (A kind that is only named is not told: the program that wrote a file is no news, and may be read wrongly.)
    Last, whose order the triangles are listed in, where that was read: in words that hold for a changed copy too (listorder.SAYS)."""
    seen = _Seen(case)
    order = listorder.SAYS.get(seen.reading("list_order").value)
    mine = [k for k in kinds if (k.tools or k.measure) and k.needs and _indicated(k.needs, seen)[0]]
    said = [k.said(seen, k.says) if k.said else k.says for k in mine] + [order]
    return [s for s in said if s]


def told_of_rounds(case, kinds=KINDS):
    """Of what the user is told, the sentence on coarse rounds alone: it asks about something only a conversion to CAD faces does."""
    return told(case, [k for k in kinds if k.said is _said_coarse])


class _Seen:
    """A case that never asks its readers for more."""
    def __init__(self, case):
        self.case = case

    def reading(self, key, ask=False):
        return self.case.reading(key)

