# Modified 2026-12-31 (read only with DESIGN_TEXT_NUMBERS=1, standing on): how a text of 32-bit numbers prints them (Writer.prints), and such a text's
# numbers put back (given_back), for the reader (meshio._numbers_meant).
# Modified 2026-12-31: the corners a mesh uses are found by sorting (_used): the same answers, seconds less on a large mesh.
# Modified 2026-12-30 (DESIGN_READING_SHARED, standing on; review w17): the file's reading goes to the worker processes too (reading, read_as).
# Modified 2026-12-28: a limit's name says how many of the file's floors it is
# (precision.E_FLOORS, J_FLOORS, limit_e_or_scatter, limit_j; the asm's file_limit, two floors, is edge_limit). No number changes.
# Modified 2026-12-28 (the same answers): the tails of chance come from mmm/tails.py, which doesn't load scipy.stats.
# Modified 2026-12-28 (with DESIGN_EXACT_FLATS=1, standing on): whether a file holds 32-bit numbers is asked of the values
# that can say, not of whole numbers and halves, which are 32-bit numbers in every file (_votes). And, asked by others, changing nothing here: shown_rounding.
# Modified 2026-12-27 (with DESIGN_LONE_DECADE=1, standing on): where a print's sizes of number disagree on whether it
# keeps digits or decimals, one to three numbers that end in a 0 by chance no longer outvote all the others (_split_vote).
# Modified 2026-12-27 (with DESIGN_FLAT_STEP=1, standing on): whole_grid asks a flat part's own walls whether its
# step is the file's rounding (flatstep.py), where too few corners inside curved surfaces can say.
# Modified 2026-12-27 (with DESIGN_FEW_DIGITS=1, standing on): two gaps in the reading of the number format, both of
# which held a file to a finer step than it was written with. A binary copy of a text print with under WRITER_MIN values is read where the larger numbers stop at
# an earlier decimal place than the smaller ones (_few_digits); and a text of float32 values whose largest lie where float32's step is one to two of the print's
# is asked whether they are float32 numbers (_text_writer).
# Modified 2026-12-26 (with DESIGN_BODY_READING=1, standing on): body_writer never reads a body finer than the file
# being converted states (a 3MF's corners are placed in doubles, and their digits are not how the file wrote them).
# Modified 2026-12-25 (with DESIGN_GRID_STEP=1, standing on): a file is read at the step its values were
# rounded to, whatever the step is (gridstep.py), and a part drawn on round numbers has none. The reading belongs to what was written, a file or one
# object of a 3MF: every body cut from it takes it (written, step_of, body_writer, body_grid), and a body whose object has none is read by itself.
# Modified 2026-12-25: whole_grid, whether every corner of a mesh lies on one decimal grid that is the file's rounding and not
# the design's round numbers, for the case's "rounding" reading (booking.rounding). Nothing else here changed.
# Modified 2026-12-25 (with
# DESIGN_GRID_SHIFT=1): a binary file whose numbers were rounded to a step coarser than float32's BEFORE the
# mesh was moved is read as that (_moved_grid): per axis, one step (a power of two or of ten) and one shift that hold the
# file's values. Its floor combines the axes' own half steps (Writer.reach). Replaces the 12-20 form (
# powers of ten only, three quarters of the values, all three axes), which was never adopted.
# Modified 2026-12-17:
# holds_on_interior, the one test of whether a surface holds on its interior corners (every triangle round the corner in the
# region) to J (J_FLOORS times the floor, the judge's file_limit), on at least two corners per parameter.
# Modified 2026-12-14: the print reading is an instrument on the
# tray. read_writer always measures it (a reading, one per field); read_file decides, in the starting process, whether the
# engine uses it (route.Tray.has("print_reading"): the switch DESIGN_WRITER_PRINT has the last word, the route decides when it
# is unset or set only by STANDING), and the writer it returns carries the measured one (measured) and the tray's line
# (route_line), through placed and loosest, for the case. The import-time WRITER_PRINT constant is gone.
# Modified 2026-12-13 (a fixed number replaced; with DESIGN_WRITER_PRINT=1,
# off by default): a binary file whose float32 values are each the float32 nearest a text print (N significant digits or D
# decimals) is read as that print (_print_writer), not as float32 rounded to nearest: test part 8 were saved from
# 6-digit prints, their real floor 22.7 times float32's. The reader still gives one u, the print's step at the top decade.
# Modified 2026-12-12 (a fixed number replaced; with DESIGN_GRID_CURVED=1, off by
# default): a decimal grid counts as the file's rounding only when the corners on curved or slanted surfaces sit on it too
# (_rounded); a mesh whose only corners on it are axis-aligned flats' was drawn on round numbers, and its floor is the format's.
# Part of Mesh-Mix-S2C (stl2curves-mmm), AGPL-3.0. New file 2026-12-03
# : one measurement of how precisely a mesh's corners state its surfaces, shared by the tier 1 limit
# (cad._stated_accuracy), the front end's corner tolerance and plane merge (features, DESIGN_FRONT_PRECISION), the
# cone-or-cylinder margin (merged._cylinder_if_straight) and, later, the
# on-design test and the thread profile's arc test. No length is fixed here: every number is read from the mesh's own
# coordinates (its number format, its decimal grid, its flat faces).
# Modified 2026-12-06 (the floor step's first half): how the file wrote its coordinates is read once from
# its values when it is loaded (read_writer, set_file): the three text writers (fixed decimals, significant digits,
# float32 printed in full) and a binary file's last bits (a sticky last bit, a coarser grid); the floor and u follow
# from it. A binary file rounded to nearest reads as before.
# Modified 2026-12-06 (the floor step's second half): a writer carried into placed millimetres (placed: a
# 3MF object's unit and transform), the loosest of several (loosest: a plate's objects, a part's float32 copy), and a
# number format's spacing carried in absolute units (Writer.spacing_abs).
"""How precisely a mesh states its surfaces, measured from the mesh itself.

A CAD export puts every corner on the designer's surface, up to what the file can write: the spacing of its number
format (a binary STL holds 32-bit floats) or the decimal grid it rounds to, and whatever else moved the corners. That is
read three ways, all in the file's own units:

- ``spacing32`` / ``rounding``: the spacing of the file's number format at the part's largest coordinate. ``rounding`` is
  the 32-bit spacing when the corners are 32-bit values (``f32``), else the 64-bit one.
- ``grid``: the step of a decimal grid the coordinates are rounded to (the coarsest power of ten most corners sit on),
  None if they sit on none coarser than the number format.
- ``seen_*``: how far the corners of the mesh's flat groups of four or more triangles stand off their own best plane
  (each group's worst corner), as a distribution over the groups: lower quartile, median, 90th percentile, and how many
  groups and corners were measured. Thin strips (a round's chords, flat only to the grouping's limit) are left out
  when the caller says which they are. This is a corner measure, not a chord measure: on a coarse mesh with exact flats
  it is tiny while the chords between corners stand far off the design, so never use it on edge midpoints or centres.

``source`` says what was measured: "flat groups", "grid" (no flat group, a decimal grid), "format" (only the number
format), so a caller knows how sure it can be. ``limit(k)`` is k times the largest of what was measured; the default k
of 4 is cad._stated_accuracy's (2026-11-11), picked, not derived ("four times how
far the corners of the mesh's flat groups stand off their own planes, and at least four float32 steps"). The lower
quartile replaced the 90th percentile there on 30 reference parts (invented surfaces 1,635 to 1,454): the upper tail is
gently curved faces, not the mesh's accuracy.

**The writer** (2026-12-06): how the file wrote its numbers, read once from all of its corner values when it is loaded
(``read_writer``; ``set_file`` keeps it for the conversion, so every mesh measured from that file, each body and MMM's
shell alike, takes the same reading: one floor per file). It gives ``u``, the most a coordinate can be off its design
value from the writing alone:

- float32 values (a binary STL, or text that writes float32 numbers exactly), read from their last mantissa bits in the
  two top binades holding WRITER_MIN distinct values: a last bit set on WRITER_SHARE of them in each is a sticky bit
  (round to odd, or truncate and set it): u is a whole float32 step, not half. k trailing zero bits on WRITER_SHARE of
  them in each is a coarser grid, 2^k steps: u is half of it, in file units, the largest the binades give. Otherwise
  round to nearest, which the number format's spacing already covers: nothing changes.
- text, read from its digits (the fewest that print each value back): a fixed number of decimals D (u half a unit in
  the D-th decimal, the same everywhere), N significant digits (half a unit in the N-th digit at the largest decade that
  needs them all), or float32 values printed in full (Bambu Studio's 3MF: the float32 spacing). A file that mixes
  writers, or has too few values to tell, takes the looser of the two readings; 64-bit spacing only where a value needs
  16 or more digits (the double itself). The floor step's census is the
  prototype; floor() is then max(format spacing, sqrt 3 u, the grid's), as features.grid_noise combines a grid's half
  step along three axes.
"""
import contextlib
import copy
import math
import os

import numpy as np

GROUP_MIN = 4          # triangles: the flat groups measured have at least this many (cad._stated_accuracy's)
GROUPS_MAX = 400       # the largest flat groups measured, at most (cad._stated_accuracy's; a cost bound)
GRID_CURVED = os.environ.get("DESIGN_GRID_CURVED") == "1"   # (2026-12-12, off) a grid counts only if curved or slanted corners sit on it: _rounded
ON_SHARE = 0.75        # share of corners that must sit on a number format or decimal grid for the file to be read as
                       # written on it (features.grid_noise's share)
STRIP_ASPECT = 3.0     # a flat group whose longest outline edge is this many times its width is a strip (cad._strip_like)
# (The limits, in floors. Until 2026-12-28 both went by the name "the file's limit")
E_FLOORS = 4.0         # E, the tight limit: "this corner lies on it", "the corners state it" (limit_e_or_scatter; picked, see the module note)
J_FLOORS = 8           # J, the loose limit: what holds, what is split, the verdict (limit_j; the judge's STRICT_FLOOR: corners of a designed
#                        surface stand within it on primary exports); holds_on_interior's limit
FORMAT_STEPS = 4.0     # steps of the number format that two writings of one point may lie apart and still be joined. No limit on a surface
FILE_LIMIT_K = J_FLOORS     # (the old name, for scripts outside the engine; tests/engine/test_limit_names.py keeps the engine off it)
PARAMS = {"plane": 3, "sphere": 4, "cylinder": 5, "cone": 6, "torus": 7}   # a surface's parameters k: it holds on 2k corners
WHOLE_TAIL = 1e-9      # whole_grid: the chance under which "all these curved corners on the grid by luck" is ruled out (identify/grid.py's TAIL)
WRITER_MIN = 200       # distinct values: a binade's last bits are read only when it holds at least this many (the
                       # 2026-12-06 census: fewer can't show a writer's pattern)
WRITER_SHARE = 0.98    # share of a binade's distinct values that must carry a pattern (a set last bit, k trailing zero
                       # bits) for the writer to be read from it (the census's)
TEXT_SAMPLE = 200000   # written values whose digits are counted, at most (an even seeded sample of the rest; a cost bound)
F64_DIGITS = 16        # significant digits from which a written value is the 64-bit double itself (it needs 15 to 17)
FEW_DIGITS_ON = os.environ.get("DESIGN_FEW_DIGITS") == "1"     # (2026-12-27, standing on) _few_digits, and _text_writer's second question
LONE_DECADE = os.environ.get("DESIGN_LONE_DECADE") == "1"      # (2026-12-27, standing on) see _split_vote
ROUND_SILENT = os.environ.get("DESIGN_EXACT_FLATS") == "1"     # (2026-12-28, standing on) short decimals don't vote on whether a file holds 32-bit numbers: _votes.
#                        One switch with gridstep.EXACT_FLATS: both are about flat parts on round sizes
FIGURE_KINDS = 7       # kinds of last figure, of nine, under which a grid was drawn on (_drawn_by_figures). Picked: thirty rounded numbers show eight or nine
LEAST_DIGITS = 4       # digits: fewer on few numbers are a designer's sizes and no print (_text_writer). No program is known to write under five; four are kept, for made files have them
PATTERN = 0.5          # different gaps between neighbouring sizes over what as many scattered sizes would leave (_drawn_by_figures): under it they repeat a pattern. Combs, fins and pins
#                        stand at 0.02 to 0.3, worked-out sizes near 1
LONE_MOST = 3          # numbers that may all fall short of a print's last place by chance (1 in 10 each, so once in 1,000 files). Picked, not derived
FEW_DIGITS = 5         # significant digits: the fewest a print must have for few values to be read as one. Picked, not derived: people round sizes by
                       # hand to 3 (125, 12.5, 1.25). What would move it: a designer who writes 5 or more digits by hand on sizes of many
                       # magnitudes could pass for a print. None of 450 designs never rounded by a program did, inch sizes of 5 to 7 digits among
                       # them. Raise it if one is found; a higher one leaves more files undecided
PRINTED_FULL = "float32 values printed in full"     # the kind of a text that holds 32-bit numbers (meshio._numbers_meant asks for it)
TAIL = 1e-9            # binomial tail under which "that many float32 values printed back by chance" is ruled out
                       # (and, in _few_digits, that the larger of few values show no digit at the smaller ones' last places by chance)
PRINT_SAMPLE = 20000   # distinct values the print test reads, at most (an even seeded sample of the rest; a cost bound)
GRID_SHIFT = os.environ.get("DESIGN_GRID_SHIFT") == "1"   # (2026-12-25, standing on) _moved_grid in _read
SHIFT_MIN_STEPS = 1000 # a step is tried on an axis only when the values span this many of it: PICKED from the shifted-grid
                       # scan of 2026-12-20 (design structure
                       # 1 to 3; any value in that gap classes its 6,079 files alike), not derived
SHIFT_FINEST = 8       # float32 steps (at the axis's largest value): no finer step is tried. The values must land within one
                       # float32 step of the grid, so under this a value lands there by chance more often than not
GRID_STEP = os.environ.get("DESIGN_GRID_STEP") == "1"   # (2026-12-25, standing on) gridstep.read, for a written object and its bodies
BODY_READING = os.environ.get("DESIGN_BODY_READING") == "1"     # (2026-12-26, standing on) body_writer never reads finer than the file
FLAT_STEP = os.environ.get("DESIGN_FLAT_STEP") == "1"     # (2026-12-27, standing on) whole_grid asks a flat part's walls (flatstep.py)
PRINT_PRESCREEN = 2000 # of those, the first look: a file none of whose values prints shorter than 8 digits stops there


class Writer:
    """How a file wrote its coordinates (read_writer) and the u that follows. kind: what was read, for the log.
    values32: its values are float32 numbers (a binary file, or text writing them exactly), so the mesh's own reading of
    its format and decimal grid stands (of_mesh); text otherwise. f32: (text) the format's spacing is float32's (float32
    values printed in full). steps: u in float32 steps of a value's own size (a sticky last bit: 1; 0 where the format's
    own spacing already covers it). u_abs: u in the file's units, the same at every coordinate (a coarser binary grid, a
    fixed number of decimals, a significant-digit writer's largest decade). grid: (text) the decimal grid it writes on, a
    fixed-decimal file's step, for the readers of a grid; None: as of_mesh reads it. spacing_abs: a number format's
    spacing in the file's units, the same at every coordinate (a 3MF object's float32 values after placing, a split
    part's float32 copy): the mesh's rounding is at least this. length: how far a corner can be off its design point
    where the axes were rounded to different steps (_moved_grid: the axes' half steps combined), in the file's units;
    0: the axes are alike, sqrt(3) x u."""

    def __init__(self, kind, values32, f32, steps, u_abs, grid=None, spacing_abs=0.0, length=0.0):
        self.kind, self.values32, self.f32 = kind, bool(values32), bool(f32)
        self.steps, self.u_abs, self.grid = float(steps), float(u_abs), grid
        self.spacing_abs = float(spacing_abs)
        self.length = float(length)
        self.step = None            # (DESIGN_GRID_STEP) gridstep.read's reading of the object these values are, plain data; None: none
        self.measured = None        # (read_file) the reading as measured, where the engine uses another; None: this one
        self.prints = None          # (text of 32-bit numbers, PRINTED_FULL) how it prints them: ("decimals", D) or ("digits", N); see given_back
        self.route_line = ""        # (read_file) what the tray decided about the print reading, and why

    def as_measured(self):
        """The reading as measured, whatever the tools used."""
        return self.measured if self.measured is not None else self

    def u(self, top):
        """u at points whose largest coordinate is top: what the writing adds beyond the format's own spacing reading."""
        return max(self.steps * float(np.spacing(np.float32(top))), self.u_abs)

    def reach(self, top):
        """How far the writing alone can put a corner off its design point: u along the three axes combined, or the
        axes' own half steps combined where they differ (length)."""
        if not self.length:
            return math.sqrt(3) * self.u(top)
        return max(math.sqrt(3) * self.steps * float(np.spacing(np.float32(top))), self.length)

    def __repr__(self):
        return (f"Writer({self.kind!r}, steps {self.steps:g}, u_abs {self.u_abs:.3g}, grid {self.grid}, "
                f"spacing_abs {self.spacing_abs:.3g})")

    def floor_terms(self, top):
        """The floor this writer alone sets at points whose largest coordinate is top (MeshPrecision.floor's terms)."""
        return max(self.reach(top), (self.grid * math.sqrt(3) / 2) if self.grid else 0.0, self.spacing_abs)


def placed(w, unit, M, top):
    """The writer w of values whose largest is top, carried to where they are placed: times the unit, then by the 3 x 3
    linear part M (row vectors, as read3mf places them). A point's rounding error moves by at most M's largest singular
    value s. Placed values are no float32 numbers and lie on no grid after a turn or a scale, so the result is a text-
    like reading in absolute units: u and a float32 format's spacing times unit x s; the grid kept, times the unit, only
    for a pure translation by whole grid steps (M's linear part the identity; M 4 x 4 with the translation in its last
    row, or 3 x 3 for none)."""
    M = np.asarray(M, dtype=float)
    L = M[:3, :3]
    t = M[3, :3] if M.shape[0] > 3 else np.zeros(3)
    s = float(np.linalg.svd(L, compute_uv=False)[0])
    k = float(unit) * s
    sp = float(np.spacing(np.float32(top))) if w.f32 or w.values32 else 0.0
    grid = None
    if w.grid and np.allclose(L, np.eye(3), rtol=0.0, atol=1e-12):
        g = w.grid * float(unit)
        if np.all(np.abs(t / g - np.round(t / g)) <= 1e-6):
            grid = g
    out = Writer(f"{w.kind}, placed (unit x{float(unit):g}, stretch {s:.6g})", False, False, 0.0, w.u(top) * k, grid,
                 max(sp * k, w.spacing_abs * k), w.reach(top) * k if w.length else 0.0)
    out.route_line = w.route_line
    if w.step is not None:
        from . import gridstep
        out.step = gridstep.placed(w.step, unit, M)
    if w.measured is not None:
        out.measured = placed(w.measured, unit, M, top)
    return out


def loosest(named, kind=None):
    """One reading for several (a 3MF plate's objects, a split part and its float32 copy): [(name, Writer)]. The floor
    is the largest of its terms, so each term is the largest of theirs (u, spacing_abs); the grid only where all share
    it. None for no readings; the one itself for one."""
    named = [(n, w) for n, w in named if w is not None]
    if not named:
        return None
    if len(named) == 1 and kind is None:
        return named[0][1]
    ws = [w for _, w in named]
    grids = {w.grid for w in ws}
    what = kind or ("the loosest of: " + "; ".join(f"{n}: {w.kind}" for n, w in named))
    out = Writer(what, False, all(w.f32 for w in ws), max(w.steps for w in ws), max(w.u_abs for w in ws),
                 grids.pop() if len(grids) == 1 else None, max(w.spacing_abs for w in ws),
                 max(w.length or math.sqrt(3) * w.u_abs for w in ws) if any(w.length for w in ws) else 0.0)
    if any(w.step is not None for w in ws):
        from . import gridstep
        out.step = gridstep.same([w.step for w in ws])      # (they differ: each body is read by its own object, or by itself)
    out.route_line = "; ".join(dict.fromkeys(w.route_line for w in ws if w.route_line))
    if any(w.measured is not None for w in ws):
        out.measured = loosest([(n, w.as_measured()) for n, w in named], kind)
    return out


_FILE = [None, False]       # the file being converted: [its Writer or None, pinned]; set in the parent process, and handed to the workers with what they are given (reading, read_as)


def set_file(writer, pin=None):
    """Keep this writer for the file being converted (None: none, of_mesh reads each mesh's values as before). pin True:
    hold it until set again with pin False, whatever the loader reads meanwhile (an OBJ the merged engine writes out as a
    binary STL first keeps the reading of its own text); pin None: set it unless one is held."""
    if pin is None and _FILE[1]:
        return
    _FILE[0] = writer
    _FILE[1] = bool(pin)
    _PARTS[0] = None


_PARTS = [None]             # (DESIGN_GRID_STEP) a 3MF plate's readings: {part label: gridstep's reading of the object it was cut from, or None}
_PART = [None]              # (DESIGN_GRID_STEP) (the part being worked on) before its bodies have a tray (on_part)


def set_parts(readings):
    """(DESIGN_GRID_STEP) Keep each part label's reading for the 3MF plate being converted (None: no plate)."""
    _PARTS[0] = readings


@contextlib.contextmanager
def on_part(label):
    """(DESIGN_GRID_STEP) Until the block ends, the mesh at hand was cut from this part of the plate."""
    before, _PART[0] = _PART[0], (label,)
    try:
        yield
    finally:
        _PART[0] = before


def part_reading(label=None):
    """(DESIGN_GRID_STEP) The reading of the written object with this part label: a plate's object, else the file."""
    if _PARTS[0] is not None and label is not None:
        return _PARTS[0].get(int(label))
    return _FILE[0].step if _FILE[0] is not None else None


def written():
    """(DESIGN_GRID_STEP) The step reading of the object the body at hand was cut from, or None where it has none: from
    the body's tray (booking.written_step), else from the part being mended (on_part), else the file's."""
    from mms2c import route
    if route._NOW[0] is not None:
        r = route._NOW[0].case.reading("written_step")
        if r.value != route.NOT_READ:
            return r.data
    return part_reading(_PART[0][0] if _PART[0] is not None else None)


def reading():
    """(DESIGN_READING_SHARED) What a measurement here takes from the file and not from the mesh handed to it: how the file wrote its numbers, and the step reading of the object the
    body at hand was cut from. Plain data, for the worker processes (workers.share)."""
    return _FILE[0], written()


def read_as(said):
    """(DESIGN_READING_SHARED, in a worker process) From here on this process measures as the one that shared the body did (said: its reading()). Without it a worker took a text
    file's numbers for exact doubles: on a file of 5 decimals it held a small designed ring to 6e-14 where the main process allows 7e-5, and let it go."""
    from mms2c import route
    writer, step = said
    _FILE[:] = [writer, False]
    _PARTS[0], _PART[0] = {0: step}, (0,)       # (what written() gave there, whatever it came from)
    route._NOW[0] = None                        # (a tray copied with the process, where workers begin as copies, may be another body's)


def step_of(V, F):
    """(DESIGN_GRID_STEP) The step reading that holds for this body: its written object's (written), else its own corners'
    by the same rule (shells rounded first and moved apart afterwards), else None."""
    r = written()
    if r is not None:
        return r
    from . import gridstep
    r = gridstep.read(V, F)
    return dict(r, own=True) if r is not None else None


def _states(w, top):
    """The least a writer's file can state at points whose largest coordinate is top: its own terms and its number format's
    spacing there (MeshPrecision.floor's, without the mesh)."""
    return max(w.floor_terms(top), float(np.spacing(np.float32(top) if w.f32 or w.values32 else top)))


def body_writer(V, F):
    """The writer of one body's corners, read from the corners (read_writer), with the step reading that holds for the
    body where DESIGN_GRID_STEP is on. (DESIGN_BODY_READING) Never finer than what the file being converted states: a 3MF's
    corners are placed in doubles, whose 17 digits say nothing of how the file wrote them, and read by themselves they gave
    a turned face a limit of 2e-13 on a plate written in float32. Then the file's own reading is taken."""
    w = read_writer(V)
    f = _FILE[0]
    if BODY_READING and w is not None and f is not None and not w.values32:
        top = float(np.abs(V[np.isfinite(V).all(axis=1)]).max())
        if _states(w, top) < _states(f, top):
            w = copy.copy(f)        # (a copy: the body's step is set on it below)
    if GRID_STEP and w is not None:
        w.step = step_of(V, F)
    return w


def _shows(V, F, form, sp):
    """What on this mesh, whose every value lies on the print ``form`` (roundings.step), shows that it was rounded to it, in words, or None (shown_rounding). Strong evidence alone, for others
    act on it. Two witnesses of the engine's own readings aren't asked: corners inside gently bent surfaces and walls that nearly miss being square. A low hip roof typed on tenths has the
    one, pockets drafted by a step or three the other (a critic's drawn parts)."""
    from . import gridstep, roundings
    step_at = lambda x: roundings.step(form, x)
    a = np.unique(np.abs(V[np.unique(F)]))
    a = a[a > sp]
    if not len(a):
        return None
    told = gridstep.off_the_flats(V, F)
    if told >= WRITER_MIN:
        T = V[F]
        b = np.unique(np.abs(T[~((T[:, 0] == T[:, 1]) & (T[:, 1] == T[:, 2])).any(axis=1)]))
        b = b[b > sp]
        if not _drawn_by_figures(b, step_at(b)):
            return f"{told} different numbers off the square flats"
    if form[0] == "e" and form[1] + 1 >= FEW_DIGITS:
        # (the smallest size of number says how fine a step the others leave out: not on the word of a few. A ruler centred by a slicer has a height of five decimals beside 300 places of four)
        e = roundings.decade(a[np.round(a / step_at(a)) % 10 != 0])
        size, many = np.unique(e, return_counts=True)
        if _stops_early(e[np.isin(e, size[many > LONE_MOST])]):
            return "the larger the number, the earlier it stops"
    if roundings.shown(V, F, form, lambda x: np.spacing(np.asarray(x).astype(np.float32)).astype(np.float64)):
        return "corners stand off their rounds or flats by as much"
    return None


def shown_rounding(V, F, writer=None):
    """(step, why): the step these corners (a body's, a file's) were rounded to, in the file's unit, where it is coarser than 32-bit numbers lie apart AND something
    shows it; else (None, what is missing). For what may act on rounded files alone
. It asks every witness there is, whatever switch they stand behind, and changes nothing. writer: body_writer's, for its step reading.
    A print that holds every number is shown by WRITER_MIN numbers of all last figures that repeat no pattern (_drawn_by_figures); by five digits that stop earlier the larger the
    number; by corners that stand off their rounds and leaning flats as far as it leaves them (roundings.shown).
    A step is shown too where the mesh was moved after its rounding (_moved_grid: a power of two, which nobody draws on, or a decimal one with such numbers), and where WRITER_MIN
    such numbers hold it, though not every one does: a mesh cut or mended after its rounding has new corners off it (test part 22: 5 in 100)."""
    from . import gridstep, roundings
    V, F = np.asarray(V, dtype=np.float64), np.asarray(F, dtype=np.int64)
    if not len(F):
        return None, "no triangles"
    used, F = np.unique(F, return_inverse=True)
    V, F = V[used], F.reshape(-1, 3)
    a = np.unique(np.abs(V[np.isfinite(V).all(axis=1)]))
    if not len(a) or not a[-1]:
        return None, "no numbers"
    sp = float(np.spacing(np.float32(a[-1])))
    finest = lambda x: np.spacing(np.asarray(x).astype(np.float32)).astype(np.float64)
    r = writer.step if writer is not None and writer.step is not None else step_of(V, F)
    if r is not None and not r["drawn"] and r["step"] > gridstep.LOOSER * sp:
        # (a mesh moved after its rounding is put back on its step first. That every value lies on one step is no rounding yet: a ruler's do)
        s = r["step"]
        X = V - np.array([gridstep._worst(np.unique(V[:, k]), s)[1] for k in range(3)])
        W = np.round(X / s) * s
        # (the reading is the file's: a body placed or mended since no longer stands on it)
        why = _shows(W, F, ("s", s), sp) if (np.abs(X - W) <= gridstep.LOOSER * sp).all() else None
        if why is not None:
            return s, f"{r['why']}; {why}"
    axes = _moved_grid(V)
    if axes is not None:
        # (a rack drawn on tenths and centred by a slicer stands on a moved grid as well)
        sure = [x["step"] for k, x in enumerate(axes) if x is not None
                and (x["two"] or not _drawn_by_figures(np.unique(np.abs(np.round((V[:, k] - x["shift"]) / x["step"]))), np.ones(1)))]
        s = max(sure) if sure else 0.0
        if s > gridstep.LOOSER * sp:
            return s, f"rounded to {s:.6g} before the mesh was moved"
    a = a[a >= sp]
    bits32 = bool((a == a.astype(np.float32)).all())
    # (the prints that hold every number, decimals and digits, whatever the reading made of them)
    some = a if len(a) <= PRINT_SAMPLE else a[np.sort(np.random.default_rng(0).choice(len(a), PRINT_SAMPLE, replace=False))]
    sig = np.array([_f32_fewest(x, _SIG) + 1 if bits32 else _fewest_sig(x) for x in some.tolist()])
    dec = np.array([_f32_fewest(x, _DEC) if bits32 else _fewest_dec(x) for x in some.tolist()])
    e = roundings.decade(some)
    N, D = int(sig.max()), int(dec.max())
    said = none = "no step coarser than 32-bit numbers holds every number"
    for words, half, _, p in _prints(sig, e, N, D, _notation(some, sig, dec, e, N, D)) if N < 9 or D < len(_DEC) else []:
        if p[1] > 8 or 2 * half <= gridstep.LOOSER * sp:
            continue
        at = roundings.step(p, some)
        tell = at > 2 * finest(some)
        if int(tell.sum()) >= WRITER_MIN and not _drawn_by_figures(some, at):
            return 2 * half, f"{int(tell.sum())} different numbers on {words}"
        why = _shows(V, F, p, sp)
        if why is not None:
            return 2 * half, f"{words}: {why}"
        said = f"{words} hold every number, and nothing shows a rounding"
    s = _grid(V) if said == none else None
    if s and s > gridstep.LOOSER * sp:
        on = np.abs(a - np.round(a / s) * s) <= finest(a)
        ends = on & (np.round(a / s) % 10 != 0)
        if not on.all() and int(ends.sum()) >= WRITER_MIN and not _drawn_by_figures(a[on], np.full(int(on.sum()), s)):
            return s, f"{int(on.sum())} of {len(a)} different numbers on one step of {s:.6g}"
    return None, said


def body_grid(V, F, used=True):
    """The step a body's coordinates are rounded to: _grid's, or with DESIGN_GRID_STEP the step reading's (None for one drawn
    on round numbers), _grid's where there is none. used: read only the corners triangles use."""
    if GRID_STEP and F is not None and len(F):
        r = step_of(V, F)
        if r is not None:
            return r["step"]
    if GRID_CURVED and F is not None:
        return _grid(V, F)
    return _grid(V[np.unique(F)] if used and F is not None else V)


def file_writer():
    """The writer kept for the file being converted, or None."""
    return _FILE[0]


def _fewest_sig(v):
    """The fewest significant digits that print v back exactly (1..17)."""
    if v == 0.0:
        return 1
    for n in range(1, 18):
        if float(f"{v:.{n - 1}e}") == v:
            return n
    return 17


def _fewest_dec(v):
    """The fewest decimals (fixed notation) that print v back exactly (0..20), or 99 if none."""
    for d in range(0, 21):
        if float(f"{v:.{d}f}") == v:
            return d
    return 99


def _bits_writer(v):
    """The writer of float32 values (distinct, nonzero, as doubles), from their last mantissa bits."""
    e = np.floor(np.log2(np.abs(v))).astype(int)
    bits = v.astype(np.float32).view(np.uint32) & 0x7FFFFF
    rows = []
    for b in sorted(set(e.tolist()), reverse=True):
        m = e == b
        if int(m.sum()) >= WRITER_MIN:
            mb = bits[m]
            k = 0
            while k < 23 and float(((mb & ((1 << (k + 1)) - 1)) == 0).mean()) >= WRITER_SHARE:
                k += 1
            rows.append((b, float((mb & 1).mean()), k))
        if len(rows) == 2:
            break
    if rows and min(k for _, _, k in rows) >= 1:
        # a grid 2^k float32 steps wide in binade b (whose step is 2^(b-23)), rounded to nearest: u half of it
        u = max(2.0 ** (k - 1) * 2.0 ** (b - 23) for b, _, k in rows)
        return Writer("float32 on a coarser grid (" + ", ".join(f"{k} bits at 2^{b}" for b, _, k in rows) + ")",
                      True, True, 0.0, u)
    if rows and min(o for _, o, _ in rows) > WRITER_SHARE:
        return Writer("float32 with a sticky last bit (" + ", ".join(f"{o:.3f} odd at 2^{b}" for b, o, _ in rows) + ")",
                      True, True, 1.0, 0.0)
    return Writer("float32, rounded to nearest" if rows else "float32 (too few values to read the last bits)",
                  True, True, 0.0, 0.0)


def _f32_fewest(x, fmts):
    """The first format in fmts whose print of the float32 value x gives x back when read as float32; len(fmts) if none."""
    for i, f in enumerate(fmts):
        if float(np.float32(float(format(x, f)))) == x:
            return i
    return len(fmts)


_SIG = [f".{n - 1}e" for n in range(1, 10)]     # 1..9 significant digits (9 prints every float32 back)
_DEC = [f".{d}f" for d in range(0, 10)]         # 0..9 decimals


def _split_vote(v, rsig, rdec, e, N, D):
    """(DESIGN_LONE_DECADE) "digits" or "decimals" where the sizes of number (decades e) disagree on which a print kept, or None.
    A decade speaks where its longest number reaches the most digits N or the most decimals D; one that reaches only one of them speaks against the
    other. Each had one vote, however few numbers it held: 0.03718 alone among the hundredths of a 5-digit print, its fifth digit a 0, made 2,188 others
    count for nothing. A number falls short of its print's last place 1 time in 10, so what speaks against a print is how many fall short
    together: a side stands when at most LONE_MOST numbers speak against it, and the other side's many can't be chance (TAIL).
    A number counts once, whatever its sign and however often the file writes it: a text gives each corner once a triangle, so one lone number came 4
    to 44 times (OpenCascade's own exports), and a mirrored part writes both x and -x. Neither is a chance of its own."""
    once = np.unique(np.abs(v), return_index=True)[1]
    rsig, rdec, e = rsig[once], rdec[once], e[once]
    against_sig = against_fix = 0
    for d in np.unique(e):
        m = e == d
        full_sig, full_dec = int(rsig[m].max()) == N, int(rdec[m].max()) == D
        against_sig += int(m.sum()) if full_dec and not full_sig else 0
        against_fix += int(m.sum()) if full_sig and not full_dec else 0
    if against_sig <= LONE_MOST and 10.0 ** -min(against_fix, 300) < TAIL:
        return "digits"
    if against_fix <= LONE_MOST and 10.0 ** -min(against_sig, 300) < TAIL:
        return "decimals"
    return None


def _print_writer(v):
    """(the print reading) The writer of float32 values v (distinct, nonzero, as doubles) that are a float32 copy of a text print, or
    None. Each value's fewest significant digits and decimals that give it back through float32 are read, and the notation
    chosen as _text_writer chooses it (the decades that reach the most digits). It is kept only when the values that tell
    (the print's step coarser than two float32 steps of their own size, so a float32 value gives itself back only by chance,
    with probability spacing / step) all give themselves back and chance is ruled out (TAIL). Too few values (WRITER_MIN, as
    the last bits need) tell nothing: a box on round numbers is a design, not a writer."""
    from . import tails
    if len(v) < WRITER_MIN:
        return _few_digits(v) if FEW_DIGITS_ON else None
    if len(v) > PRINT_SAMPLE:
        v = v[np.sort(np.random.default_rng(0).choice(len(v), PRINT_SAMPLE, replace=False))]
    pre = v[np.sort(np.random.default_rng(1).choice(len(v), min(PRINT_PRESCREEN, len(v)), replace=False))]
    if max(_f32_fewest(float(x), _SIG) for x in pre) + 1 >= 8:
        return None                     # (8 digits: never coarser than two float32 steps; a plain float32 file stops here)
    rsig = np.array([_f32_fewest(float(x), _SIG) + 1 for x in v])
    rdec = np.array([_f32_fewest(float(x), _DEC) for x in v])          # (10: none of 0..9 decimals)
    N = int(rsig.max())
    D = int(rdec.max()) if int(rdec.max()) < len(_DEC) else 99
    e = np.floor(np.log10(np.abs(v))).astype(int)
    tell_fix, tell_sig = [], []
    for d in sorted(set(e.tolist()), reverse=True):
        m = e == d
        dm, sm = int(rdec[m].max()), int(rsig[m].max())
        if dm == D or sm == N:
            tell_fix.append(dm == D)
            tell_sig.append(sm == N)
    sig_decades = [d for d in sorted(set(e.tolist()), reverse=True) if int(rsig[e == d].max()) == N]
    e_sig = sig_decades[0] if sig_decades else int(e.max())
    side = _split_vote(v, rsig, rdec, e, N, D) if LONE_DECADE and D < 99 and not all(tell_fix) and not all(tell_sig) else None
    if D < 99 and all(tell_fix) and not all(tell_sig) or side == "decimals":
        kind, u, grid, step = f"fixed {D} decimals", 0.5 * 10.0 ** -D, 10.0 ** -D, np.full(len(v), 10.0 ** -D)
    elif all(tell_sig) or side == "digits":
        kind, u, grid, step = f"{N} significant digits", 0.5 * 10.0 ** (e_sig - (N - 1)), None, 10.0 ** (e - (N - 1)).astype(float)
    else:
        return None                     # (mixed: no one print gives every value back)
    sp = np.spacing(np.abs(v.astype(np.float32))).astype(np.float64)
    tell = step > 2 * sp
    n = int(tell.sum())
    if n < WRITER_MIN:
        return _few_digits(v) if FEW_DIGITS_ON else None
    p = float(np.clip(np.mean(sp[tell] / step[tell]), 1e-12, 1.0))
    if not tails.binom_sf(n - 1, n, p) < TAIL:
        return None
    return Writer(f"{kind} (a float32 copy of a text print)", True, True, 0.0, u, grid)


def _notation(v, rsig, rdec, e, N, D):
    """"decimals", "digits", "either" (one telling decade) or None: which print the sizes of number (decades e) speak for, one vote a decade, as
    _print_writer and _text_writer ask it. rsig, rdec: each number's fewest digits and decimals; N, D: the most of them."""
    fix, sig = [], []
    for d in np.unique(e):
        m = e == d
        a, b = int(rdec[m].max()) == D, int(rsig[m].max()) == N
        if a or b:              # (a decade of round design values reaches neither and tells nothing)
            fix.append(a)
            sig.append(b)
    if all(fix):
        return "either" if all(sig) else "decimals"
    if all(sig):
        return "digits"
    return _split_vote(v, rsig, rdec, e, N, D) if LONE_DECADE else None


def _prints(rsig, e, N, D, which):
    """The print that holds every number, D decimals or N digits, whichever the sizes of number speak for (_notation); where they don't, both, the finer
    first: [(words, half step at the largest number that uses it whole, grid, form)]."""
    dec = (f"fixed {D} decimals", 0.5 * 10.0 ** -D, 10.0 ** -D, ("f", D))
    if which == "decimals":
        return [dec]
    dig = (f"{N} significant digits", 0.5 * 10.0 ** (int(e[rsig == N].max()) - (N - 1)), None, ("e", N - 1))
    return [dig] if which == "digits" else sorted([dec, dig], key=lambda p: p[1])


def _drawn_by_figures(a, step):
    """Whether these sizes, all on the print of this step at each, may as well have been drawn on that grid as rounded to it, however many they are. A rounding leaves the nine last
    figures alike. Fractions of an inch and halves of a step all end in 5. Where the sizes have four figures at most, which people type and add up, few kinds of last figure are a
    design's pitch: a ruler's ticks stand at.2, a heat sink's fins at.5. And few different gaps between neighbours are a pattern repeated, a pin header's: its hundreds of sizes rest
    on a handful. (So do those of a plate of equal round holes, which were worked out: there the rounds must tell.)"""
    n = np.round(a / step)
    f = np.bincount((n % 10).astype(int), minlength=10)[1:]
    used = int(f.sum())
    if used and f[4] == used:
        return True
    n = np.unique(n)
    if len(n) > 2:
        # (sizes scattered as densely leave the gap k with the chance p (1 - p)^(k - 1): so many different gaps are to be expected)
        p = min(len(n) / float(n[-1] - n[0] + 1), 1.0)
        k = np.arange(1, 2 + int(min(40.0 / p, 1e6)))
        if len(np.unique(np.diff(n))) < PATTERN * float((1.0 - (1.0 - p * (1.0 - p) ** (k - 1)) ** len(n)).sum()):
            return True
    return n.max() < 1e4 and (int((f > 0).sum()) < FIGURE_KINDS or 3 * int(f.max()) > used)


def _few_digits(v):
    """The print of significant digits behind float32 values v (distinct, nonzero, as doubles) too few for _print_writer, or None.
    That few values give themselves back at N digits doesn't make a print: a small design on hundredths does so too. What a design doesn't do is stop at
    an earlier decimal place the larger the number is; a print of N digits does. So, over the values that use all N digits: had they all been drawn on
    the step of the smallest decade among them, each larger one would show a zero at every place it stops short by a chance of 1 in 10, and all of them
    together must be under TAIL. Fixed decimals, and values of one size, can't be told from a design this way and stay unread."""
    from . import tails
    if not len(v):
        return None
    rsig = np.array([_f32_fewest(float(x), _SIG) + 1 for x in v])
    N = int(rsig.max())
    if not FEW_DIGITS <= N < 9:
        return None                     # (9: a value that no print of up to 8 digits gives back)
    e = np.floor(np.log10(np.abs(v))).astype(int)
    step = 10.0 ** (e - (N - 1)).astype(float)
    sp = np.spacing(np.abs(v.astype(np.float32))).astype(np.float64)
    tell = step > 2 * sp
    n = int(tell.sum())
    if not n or not tails.binom_sf(n - 1, n, float(np.clip(np.mean(sp[tell] / step[tell]), 1e-12, 1.0))) < TAIL:
        return None
    full = e[tell & (rsig == N)]
    if not _stops_early(full):
        return None
    return Writer(f"{N} significant digits (a float32 copy of a text print)", True, True, 0.0, 0.5 * 10.0 ** (int(full.max()) - (N - 1)), None)


def _stops_early(e):
    """Whether numbers that all have the same count of digits, of these decades, stop at an earlier decimal place the larger they are beyond luck (_few_digits)."""
    return bool(len(e)) and 10.0 ** -float((e - e.min()).sum()) < TAIL


def _text_writer(v, top, sp_top, exact):
    """The writer of text values v (after the zero cut, a sample at most), from their digits."""
    from . import tails
    f32 = v.astype(np.float32)
    rsig = np.array([_fewest_sig(float(x)) for x in v])
    rdec = np.array([_fewest_dec(float(x)) for x in v])
    N = int(rsig.max())
    D = int(rdec[rdec < 99].max()) if (rdec < 99).any() else 99
    if N >= F64_DIGITS:
        return Writer(f"64-bit values written in full ({N} digits)", False, False, 0.0, 0.0)
    e = np.floor(np.log10(np.abs(v))).astype(int)
    tell_fix, tell_sig = [], []
    for d in sorted(set(e.tolist()), reverse=True):
        m = e == d
        dm, sm = int(rdec[m].max()), int(rsig[m].max())
        if dm == D or sm == N:          # (a decade of round design values reaches neither and tells nothing)
            tell_fix.append(dm == D)
            tell_sig.append(sm == N)
    sig_decades = [d for d in sorted(set(e.tolist()), reverse=True) if int(rsig[e == d].max()) == N]
    e_sig = sig_decades[0] if sig_decades else int(e.max())
    u_fix = 0.5 * 10.0 ** -D if D < 99 else math.inf
    u_sig = 0.5 * 10.0 ** (e_sig - (N - 1))
    side = _split_vote(v, rsig, rdec, e, N, D) if LONE_DECADE and D < 99 and not all(tell_fix) and not all(tell_sig) else None
    if ROUND_SILENT and N < LEAST_DIGITS and D < 99 and len(np.unique(np.abs(v))) < WRITER_MIN:
        # (DESIGN_EXACT_FLATS, no program prints so few digits. A plate of 200 x 100 x 0.2 reads as "1 digit", a step of 100 at its largest size; its decimals say 0.1)
        side = "decimals"
    if all(tell_fix) and not all(tell_sig) or side == "decimals":
        kind, u, grid = f"fixed {D} decimals", u_fix, 10.0 ** -D
    elif all(tell_sig) and not all(tell_fix) or side == "digits":
        kind, u, grid = f"{N} significant digits", u_sig, None
    elif all(tell_fix) and all(tell_sig):
        kind, u, grid = f"fixed {D} decimals or {N} significant digits (one telling decade)", min(u_fix, u_sig), None
    else:
        kind, u, grid = f"mixed: {D} decimals, {N} significant digits", max(u_sig, u_fix if D < 99 else 0.0), None
    # float32 values printed in full? Print each value's nearest float32 in the file's notation: where the written step is
    # finer than half the float32 spacing (a value that is no float32 number tells), a float32 source gives every value
    # back, a 64-bit one only by chance (step / spacing, value by value).
    if kind.startswith("fixed") and grid is not None:
        step = np.full(len(v), 10.0 ** -D)
        back = np.array([float(f"{float(x):.{D}f}") for x in f32])
    else:
        step = 10.0 ** (e - (N - 1)).astype(float)
        back = np.array([float(f"{float(x):.{N - 1}e}") for x in f32])
    sp = np.spacing(np.abs(f32)).astype(np.float64)
    tell = (~exact) & (sp > 2 * step)
    n = int(tell.sum())
    if n:
        k = int((back[tell] == v[tell]).sum())
        if k / n >= ON_SHARE:
            p = float(np.clip(np.mean(step[tell] / sp[tell]), 1e-12, 1.0))
            sure = tails.binom_sf(k - 1, n, p) < TAIL
            what = PRINTED_FULL if sure else f"undecided: {kind} or float32 printed ({k} of {n})"
            return _printing(Writer(what, False, True, 0.0, u), ("decimals", D) if kind.startswith("fixed") and grid is not None else ("digits", N))
    elif FEW_DIGITS_ON and kind.startswith("fixed") and grid is not None:
        #  no value tells at two steps: those between one and two are asked instead, and since each says less, all must give themselves back
        tell = (~exact) & (sp > step)
        if tell.any() and (back[tell] == v[tell]).all() and float(np.exp(np.log(step[tell] / sp[tell]).sum())) < TAIL:
            return _printing(Writer(PRINTED_FULL, False, True, 0.0, u), ("decimals", D))
    return Writer(kind, False, False, 0.0, u, grid)


def _printing(w, how):
    w.prints = how if w.kind == PRINTED_FULL else None
    return w


def given_back(v, prints):
    """(DESIGN_TEXT_NUMBERS, meshio._numbers_meant) These values of a text file (one row of doubles), each that is the print of a 32-bit number put back to that number. prints:
    how the file prints (Writer.prints). A value is one if its nearest 32-bit number, printed so, gives the value; any other, a number put in by hand or a double with more
    figures, stays as it is, so nothing hangs on who was asked first."""
    kind, n = prints
    near = v.astype(np.float32).astype(np.float64)
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        k = np.full(len(v), float(n)) if kind == "decimals" else (n - 1) - np.floor(np.log10(np.abs(v)))
        up, down = 10.0 ** np.maximum(k, 0.0), 10.0 ** np.maximum(-k, 0.0)      # (whole powers of ten, so that a quotient is the very double its decimals are read as)
        printed = np.rint(near * up / down) * down / up
    return np.where(printed == v, near, v)


def read_writer(values, use_print=True):
    """How the file wrote these values (all its corner coordinates, as read, before any placement): a Writer, or None for
    no values. Values under the float32 spacing at the largest coordinate are zero to the file (OCC writes cos(pi/2) as
    6e-17) and are left out. use_print: a float32 copy of a text print is read as that print (the reading as measured);
    False: as float32 bits (the engine without the print_reading instrument)."""
    return _read(values)[0 if use_print else 1]


def read_file(values, level="file", name="the file", tris=None):
    """The writer the engine uses for these values, decided here, in the starting process, by the tray of a case whose
    precision is the reading as measured (the indication reads a measurement made whatever the tool
    does; the decision reaches the workers as this Writer). The Writer returned carries the measured one when they differ
    (as_measured) and the tray's line (route_line). tris: the triangles, for the step reading (DESIGN_GRID_STEP): these
    values are one written object, and every body cut from it takes its step."""
    measured, plain = _read(values)
    if GRID_STEP and measured is not None and tris is not None:
        from . import gridstep
        measured.step = plain.step = gridstep.read(values, tris, plain)
    if measured is None or measured is plain:
        return measured
    from mms2c import carts  # noqa: F401  (registers the instruments)
    from mms2c import route as R
    case = R.Case(level, name, {"precision": R.Reading(measured.kind, "the engine's own reading (measured)")})
    tray = R.REGISTRY.pull(case)
    used = tray.has("print_reading")
    ins = R.REGISTRY.instruments["print_reading"]
    forced = tray.forced(ins)
    why = (f"{ins.switch}={forced}" if forced is not None else
           (tray.laid.get("print_reading") or "not on the tray (route off: the engine as adopted)"))
    out = measured if used else plain
    out.measured = None if used else measured
    if used and ROUND_SILENT and GRID_STEP and tris is not None:
        # (DESIGN_EXACT_FLATS: the step above was read beside the reading without the print. Where the print is what loosens the limit, it is asked)
        r = gridstep.read(values, tris, measured)
        if r is not None and r["drawn"]:
            out.step = r
    out.route_line = f"print_reading {'used' if used else 'not used'} on {name}: {why}"
    return out


def _axis_step(x):
    """The coarsest step (a power of two or of ten) that one axis's values were rounded to before the mesh was moved, as
    {"step", "shift", "n", "odds", "two"}, or None. One step and one shift must hold every value: each within one
    float32 step (at the axis's largest value) of a grid point, which is all that storing a moved value again can add.
    (First asked of 98% of them, a number no file needed: test part 12 files hold every value, and in a mesh cut or
    mended after its rounding the new corners were never rounded, so its floor isn't the step.) Told from chance: the
    odds of all of them landing there by accident, over every shift and step tried, must be under TAIL (odds, as a
    power of ten). Told from a design on round numbers: rounding spreads the values over the next coarser step too, so
    where ON_SHARE of them already share one place on it, the few others make no grid (_grid's rule). Not a test of
    evenness: a part's halves mirror each other, so its values aren't independent (test part 12's x: 645 of 1,002 on one
    of the two places)."""
    u = np.unique(x)
    n = len(u)
    if n < WRITER_MIN:
        return None
    sp = float(np.spacing(np.float32(np.abs(u).max())))
    span = float(u[-1] - u[0])
    steps = [(2.0 ** e, 2) for e in range(math.ceil(math.log2(SHIFT_FINEST * sp)), math.floor(math.log2(span)) + 1)]
    steps += [(10.0 ** e, 10) for e in range(math.ceil(math.log10(SHIFT_FINEST * sp)), math.floor(math.log10(span)) + 1)]
    steps = sorted((g for g in steps if span / g[0] >= SHIFT_MIN_STEPS), reverse=True)
    for g, base in steps:
        r = np.mod(u, g)
        # (the fullest window two float32 steps wide, round the circle: its middle is the shift)
        o = np.sort(r)
        w = np.r_[o, o + g]
        k = np.searchsorted(w, o + 2.0 * sp * (1.0 + 1e-9), side="right") - np.arange(n)
        i = int(np.argmax(k))
        if k[i] < n:
            continue
        shift = float((w[i] + w[i + int(k[i]) - 1]) / 2.0)
        p = min(1.0, 3.0 * sp / g)       # (values stored on multiples of sp: three of them lie within one of the shift)
        odds = (math.log(len(steps) * g / sp) + n * math.log(p)) / math.log(10.0)
        if odds > math.log10(TAIL):
            return None
        q = np.round((u - shift) / g).astype(np.int64)
        q = q[np.abs(u - shift - q * g) <= sp * (1.0 + 1e-9)]
        most = int(np.bincount(np.mod(q, base), minlength=base).max())
        if most >= ON_SHARE * len(q):
            return None
        return {"step": g, "shift": shift if shift <= g / 2 else shift - g, "n": n,
                "odds": odds, "spacing": sp, "two": base == 2}
    return None


def _moved_grid(V):
    """The axes of a float32 file whose values were rounded to a coarser step before the mesh was moved: a list of three
    (_axis_step's reading or None), or None where no axis carries one or none is shifted off zero (_grid and _bits_writer
    read a grid anchored at zero). test part 1: x and y on 2^-13, float32's step between 1,024 and 2,048, stored where
    float32's step is 2^-16; z not. The last bits alone read "sticky" there, a floor 3.3 times too fine."""
    V = np.asarray(V, dtype=np.float64)
    if V.ndim != 2 or V.shape[1] != 3:
        return None
    V = V[np.isfinite(V).all(axis=1)]
    if not len(V):
        return None
    axes = [_axis_step(V[:, k]) for k in range(3)]
    if not any(a is not None and abs(a["shift"]) > a["spacing"] for a in axes):
        return None
    return axes


def _moved_writer(w, axes, V):
    """The writer w of a file whose axes carry these steps (_moved_grid): u is the coarsest axis's half step, length the
    axes' half steps combined, an axis without a step counting half of float32's at its largest value."""
    V = np.asarray(V, dtype=np.float64)
    half = [a["step"] / 2 if a is not None else float(np.spacing(np.float32(np.abs(V[np.isfinite(V[:, k]), k]).max()))) / 2
            for k, a in enumerate(axes)]
    say = ", ".join(f"{n} {a['step']:.4g} shifted by {a['shift']:.3g}" for n, a in zip("xyz", axes) if a is not None)
    odds = max(a["odds"] for a in axes if a is not None)
    out = Writer(f"float32, rounded to a coarser step before the mesh was moved ({say}; by chance 1 in 10^{-odds:.0f})",
                 w.values32, w.f32, 0.0, max(half), w.grid, w.spacing_abs, float(np.linalg.norm(half)))
    return out


def _votes(v, exact):
    """(DESIGN_EXACT_FLATS) Whether these values of a file, three quarters of them 32-bit numbers (exact), still say that they are none. A whole number, a half or a quarter is a
    short decimal and a 32-bit number at once, in every file, and says nothing. A text of mostly whole sizes with a few true holes was read as a 32-bit file for them, and its holes were
    held to 32 bits or, since the corners are asked as well (MeshPrecision), to a double's step. The others must say it plainly, three quarters of them, or a 32-bit mesh cut again in doubles
    is taken for one. And one of them must have FEW_DIGITS digits: 1.6 among whole numbers says that no 32-bit number is meant, but what is left to read then is "2 digits", and
    a plate 85 long was held to whole units."""
    u, first = np.unique(np.abs(v), return_index=True)
    e = exact[first]
    if len(u) > PRINT_SAMPLE:
        k = np.sort(np.random.default_rng(0).choice(len(u), PRINT_SAMPLE, replace=False))
        u, e = u[k], e[k]
    digits = np.array([_fewest_sig(float(x)) for x in u])
    says = ~(e & (10.0 ** (np.floor(np.log10(u)) - digits + 1) >= np.spacing(u.astype(np.float32))))
    return bool(says.any()) and float(e[says].mean()) <= 1.0 - ON_SHARE and int(digits[says & ~e].max(initial=0)) >= FEW_DIGITS


def _read(values):
    """(the reading as measured, the reading without the print) of these values; the same Writer twice where no print
    was read."""
    v = np.asarray(values, dtype=np.float64).ravel()
    v = v[np.isfinite(v)]
    top = float(np.abs(v).max()) if len(v) else 0.0
    if top == 0.0:
        return None, None
    sp_top = float(np.spacing(np.float32(top)))
    v = v[np.abs(v) >= sp_top]
    if len(v) > TEXT_SAMPLE:
        w = v[np.sort(np.random.default_rng(0).choice(len(v), TEXT_SAMPLE, replace=False))]
    else:
        w = v
    exact = w == w.astype(np.float32).astype(np.float64)
    if float(exact.mean()) >= ON_SHARE and not (ROUND_SILENT and not exact.all() and _votes(w, exact)):
        u32 = np.unique(v[v == v.astype(np.float32).astype(np.float64)])
        w32 = _print_writer(u32)
        bits = _bits_writer(u32)
        if GRID_SHIFT and w32 is None:
            axes = _moved_grid(values)
            if axes is not None:
                bits = _moved_writer(bits, axes, values)
        return (w32 if w32 is not None else bits), bits
    t = _text_writer(w, top, sp_top, exact)
    return t, t


class MeshPrecision:
    """One mesh's measured precision (see the module note). ``mesh`` names what was measured, for the caller's log."""

    def __init__(self, mesh, spacing32, rounding, f32, grid, worst, corners, writer=None, top=0.0, step=None):
        self.mesh = mesh
        self.step = step            # (DESIGN_GRID_STEP) the step reading this measurement took, or None
        self.spacing32 = spacing32
        self.rounding = rounding
        self.f32 = f32
        self.grid = grid
        self.writer = writer
        self.top = float(top)
        self.worst = np.asarray(worst, dtype=float)
        self.n_groups = len(self.worst)
        self.n_corners = int(corners)
        q = (lambda p: float(np.percentile(self.worst, p)) if self.n_groups else None)
        self.seen_q25, self.seen_med, self.seen_p90 = q(25), q(50), q(90)
        self.source = "flat groups" if self.n_groups else ("grid" if grid else "format")

    def seen(self, pct=25.0):
        """The pct-th percentile of the flat groups' worst corners; None if none was measured."""
        return float(np.percentile(self.worst, pct)) if self.n_groups else None

    def u(self):
        """What the writer adds beyond the format's spacing reading, at this mesh's largest coordinate (0: nothing)."""
        return self.writer.u(self.top) if self.writer is not None else 0.0

    def reach(self):
        """How far the writing alone can put a corner of this mesh off its design point (Writer.reach); 0 without a writer."""
        return self.writer.reach(self.top) if self.writer is not None else 0.0

    def floor(self):
        """The least the file can state: its number format's spacing, its writer's u along each axis combined, or its
        decimal grid's half step along each axis combined (as features.grid_noise reads it), the largest."""
        f = max(self.rounding, self.reach(), (self.grid * math.sqrt(3) / 2) if self.grid else 0.0)
        if self.step is not None and self.step["drawn"] and not self.step.get("own"):
            # (a file drawn on round numbers: its digits show no writer's rounding, only the number format's. Read from one
            # body of a file whose other bodies may show a writer, it only takes the body's grid away, and the writer stays)
            f = min(f, max(self.spacing32, self.step["sp"]))
        return f

    def limit_e_or_scatter(self):
        """E, 4 floors, or 4 times the scatter of the mesh's own flats (their lower quartile) where that is more: a remesh whose corners
        were moved states its surfaces no closer than that. It is E only where the flats hold to the file's floor."""
        return E_FLOORS * max(self.seen_q25 or 0.0, self.floor())

    def limit_j(self):
        """J, 8 floors."""
        return J_FLOORS * self.floor()

    def limit(self):
        """(The old name of limit_e_or_scatter, for scripts outside the engine; tests/engine/test_limit_names.py keeps the engine off it.)"""
        return self.limit_e_or_scatter()

    def describe(self):
        g = f", grid {self.grid:g}" if self.grid else ""
        s = (f"flat groups q25 {self.seen_q25:.2e} median {self.seen_med:.2e} p90 {self.seen_p90:.2e} over {self.n_groups} "
             f"groups, {self.n_corners} corners" if self.n_groups else "no flat group measured")
        wr = f"; writer {self.writer.kind}, u {self.u():.2e}" if self.writer is not None else ""
        return f"{self.mesh}: {s}; number format {'32' if self.f32 else '64'}-bit, spacing {self.rounding:.2e}{g}{wr}"


def _rounded(V, F, step):
    """Whether a decimal grid of this step is the file's rounding (DESIGN_GRID_CURVED, the rule of 2026-12-12), read from
    the corners a designer could not have put on round numbers by drawing: those on curved or slanted surfaces. A triangle is an
    axis-aligned flat when its three corners carry the same written value of one coordinate (exactly: no tolerance, as a file
    writes one plane's coordinate as one number); a corner with at least one triangle that is not one is on a curved or slanted
    surface. The grid counts when at least ON_SHARE of those corners have all three coordinates on it (ON_SHARE: picked, the
    share _grid itself asks of the coordinates; a corner off the grid lands on it by chance only with odds of about
    (spacing / step) cubed). With no such corner (a box of axis-aligned flats) nothing shows rounding: no grid."""
    V = np.asarray(V, dtype=float)
    F = np.asarray(F, dtype=np.int64)
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    if not len(F):
        return False
    T = V[F]
    axis = ((T[:, 0, :] == T[:, 1, :]) & (T[:, 1, :] == T[:, 2, :])).any(axis=1)
    c = np.unique(F[~axis])
    if not len(c):
        return False
    P = V[c]
    tol = np.spacing(np.abs(P).astype(np.float32)).astype(float)
    on = (np.abs(P - np.round(P / step) * step) <= tol).all(axis=1)
    return float(on.mean()) >= ON_SHARE


def _used(F):
    """The corners the triangles use, in order. Asked with counts, np.unique sorts; without, it fills a hash table, which
    for the 4M corners of a mesh of 1.3M triangles took 1.2 s instead of 0.05 (numpy 2.5)."""
    return np.unique(F, return_counts=True)[0]


def _grid(V, F=None):
    """The step of a decimal grid the file rounds its coordinates to (a power of ten, in the file's units), None if none
    is coarser than the number format's own spacing there. A file that rounds puts every coordinate on its step, those of
    curved faces too; a design drawn on round numbers puts only some there. So a step counts only when at least ON_SHARE
    of the coordinates that are not already on the next coarser step sit on it: a box drawn on whole millimetres with its
    holes' corners off any grid reads as no grid. F: the triangles (V then all the mesh's points): with DESIGN_GRID_CURVED a step
    found so counts only if _rounded confirms it."""
    if F is not None:
        Vall, F = np.asarray(V, dtype=float), np.asarray(F, dtype=np.int64)
        V = Vall[_used(F)]
    a = np.abs(V[np.isfinite(V)]).ravel()
    a = a[a > 0]
    if not len(a):
        return None
    top = int(math.floor(math.log10(float(a.max()))))
    fmt = float(np.spacing(np.float32(a.max())))
    tol = np.spacing(a.astype(np.float32)).astype(float)    # (a decimal written as a 32-bit float is off by up to this)
    on = lambda step: np.abs(a - np.round(a / step) * step) <= tol
    coarser = on(10.0 ** (top + 1))
    for e in range(top, top - 12, -1):
        step = 10.0 ** e
        if step <= 4 * fmt:
            return None
        here = on(step)
        rest = ~coarser
        if rest.sum() and float(here[rest].mean()) >= ON_SHARE:
            if GRID_CURVED and F is not None and not _rounded(Vall, F, step):
                return None
            return step
        coarser = here
    return None


def whole_grid(V, F):
    """Whether a mesh is rounded to one decimal grid through and through: (the grid's step, why) or (None, why). For the
    case's "rounding" reading (mms2c/booking.py rounding). _grid names a step when three quarters
    of the coordinates sit on it, which two other kinds of file pass too: one whose corners were only partly rounded (a
    rounded mesh cut again afterwards: test part 22, 7% of its corners between the steps), and a design drawn on round numbers (a
    chamfered box on whole millimetres). So here
      1. EVERY corner lies on the step, within one float32 spacing at the mesh's largest coordinate (a mesh moved through
         float32 after its rounding carries that much: test part 9, at most 0.013 of a step);
      2. corners inside curved surfaces confirm it: their coordinates are where no designer put a round number. Only values
         that aren't on the next coarser step tell, and all of them landing on the grid by chance, (2 x spacing / step) to
         their count, must be under WHOLE_TAIL. A box has no such corner and is never read as rounded;
      3. (DESIGN_FLAT_STEP) where too few such corners can say, the part's walls may: walls that miss being square or
         parallel by a hair were turned and then rounded (flatstep.told)."""
    V = np.asarray(V, dtype=float)
    F = np.asarray(F, dtype=np.int64)
    if not len(F):
        return None, "no triangles"
    if GRID_STEP:
        r = step_of(V, F)
        if r is not None and r["drawn"]:
            return None, r["why"]
        if r is not None:
            # (every value of the object held its step, and it was told from a design's round numbers, when it was read. The
            # corners mending adds are not asked for the step again: they lie on the object's own triangles, so they are no
            # further off than its rounding. On one real part 3 of 11,138 were added, and asking them refused the whole body)
            return r["step"], f"every corner written on a {r['step']:.6g} grid, " + (
                "read from this body" if r.get("own") else "read from the object it was cut from")
    step = _grid(V, F)
    if not step:
        return None, "no decimal grid"
    used = _used(F)
    P = V[used]
    tol = float(np.spacing(np.float32(np.abs(P).max())))
    off = np.abs(P - np.round(P / step) * step).max(axis=1)
    if float(off.max()) > tol:
        return None, f"{float((off > tol).mean()):.1%} of the corners are off the {step:g} grid, by up to {float(off.max()) / step:.2f} of a step"
    from mms2c.identify.grid import curved_corners
    again = np.full(len(V), -1, dtype=np.int64)
    again[used] = np.arange(len(used))
    C = np.unique(np.abs(P[curved_corners(P, again[F], step)[0]]))
    C = C[np.abs(C - np.round(C / (10.0 * step)) * 10.0 * step) > tol]
    chance = min(1.0, 2.0 * tol / step)
    if not len(C) or len(C) * math.log(max(chance, 1e-300)) > math.log(WHOLE_TAIL):
        if FLAT_STEP:
            from . import flatstep
            w = flatstep.told(V[F], step)
            if w["told"]:
                return step, (f"every corner on a {step:g} grid (at most {float(off.max()) / step:.3f} of a step off), and {w['near']} "
                              f"of its {w['walls']} walls miss being square or parallel by what that step explains")
        return None, f"every corner on a {step:g} grid, but only {len(C)} coordinate(s) inside curved surfaces to tell a file's rounding from a design's round numbers"
    return step, f"every corner on a {step:g} grid (at most {float(off.max()) / step:.3f} of a step off), {len(C)} coordinates inside curved surfaces among them"


def _strip(V, F, faces):
    """Whether the flat group of these triangles is a thin strip: its longest outline edge at least STRIP_ASPECT times its
    width (area over that length), cad._strip_like's test on the group's own triangles."""
    T = F[faces]
    e = np.sort(np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], axis=1)
    u, c = np.unique(e, axis=0, return_counts=True)
    out = u[c == 1]
    if not len(out):
        return False
    lmax = float(np.linalg.norm(V[out[:, 0]] - V[out[:, 1]], axis=1).max())
    a, b, cc = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    area = 0.5 * float(np.linalg.norm(np.cross(b - a, cc - a), axis=1).sum())
    return lmax > 0 and lmax >= STRIP_ASPECT * area / lmax


def of_mesh(V, F, groups, strip_like=None, name="mesh", flat_ok=None, groups_max=GROUPS_MAX, writer=None):
    """Measure a mesh. groups: the flat groups, a list of triangle-number arrays (or one label per triangle).
    strip_like(faces): the caller's own thin-strip test, else _strip. flat_ok(faces): optional extra test a group must pass
    to be measured. groups_max: how many of the largest groups are looked at. The caller keeps the result (each says which mesh it measured: the front end's and MMM's shells are
    different arrays for the same file). writer: how the file wrote its numbers (read_writer); None takes the one kept
    for the file being converted (set_file), if any."""
    V = np.asarray(V, dtype=float)
    F = np.asarray(F, dtype=np.int64)
    if not isinstance(groups, (list, tuple)):
        lab = np.asarray(groups)
        order = np.argsort(lab, kind="stable")
        counts = np.bincount(lab)
        starts = np.r_[0, np.cumsum(counts)]
        groups = [order[starts[g]:starts[g + 1]] for g in range(len(counts))]
    big = [np.asarray(g, dtype=np.int64) for g in groups if len(g) >= GROUP_MIN]
    big.sort(key=lambda g: -len(g))     # (stable: equal sizes keep their order, as cad's argsort did)
    worst, corners = [], 0
    test = strip_like if strip_like is not None else (lambda f: _strip(V, F, f))
    for g in big[:groups_max]:
        if test(g) or (flat_ok is not None and not flat_ok(g)):
            continue
        P = V[np.unique(F[g])]
        c = P - P.mean(0)
        n = np.linalg.svd(c, full_matrices=False)[2][2]
        worst.append(float(np.abs(c @ n).max()))
        corners += len(P)
    top = float(np.abs(V).max()) if V.size else 0.0
    spacing32 = float(np.spacing(np.float32(top)))
    used = _used(F)
    w = writer if writer is not None else _FILE[0]
    if w is None or w.values32:
        # (float32 values, or no reading: the mesh's own values say its format and decimal grid, as before; some
        # programs write 3-decimal numbers as float32, read here as a 0.001 grid)
        f32 = bool(len(used)) and float((V[used] == V[used].astype(np.float32)).all(1).mean()) >= ON_SHARE
        if ROUND_SILENT and w is not None and len(used):
            f32 = True      # (its values were read as 32-bit numbers: a corner with one other number in three doesn't make the file a double's, whose step is 1e-14)
        grid = _grid(V, F) if len(used) else None
    else:
        # (text: its digits were read from the whole file; a fixed-decimal writer's grid is its last decimal, which _grid
        # never tries below four float32 steps)
        f32, grid = w.f32, w.grid
    # (DESIGN_GRID_STEP: the step reading takes the grid's place; a writer handed in brings its own, or none: the judge's)
    step = None if not GRID_STEP or not len(used) else step_of(V, F) if writer is None else writer.step
    if step is not None:
        grid = step["step"]
    rounding = spacing32 if f32 else float(np.spacing(top))
    if w is not None:
        rounding = max(rounding, w.spacing_abs)     # (a placed float32 writer's own spacing, in absolute units)
    return MeshPrecision(name, spacing32, rounding, f32, grid, worst, corners, writer=w, top=top, step=step)


def corner_regions(F, label):
    """(least, greatest) region label over the triangles round each corner: a corner is interior to region r where both
    are r (an unlabelled triangle, -1, makes every corner it touches interior to nothing). One pass, shared by every
    region's test."""
    F = np.asarray(F, dtype=np.int64)
    lab = np.repeat(np.asarray(label, dtype=np.int64), 3)
    n = int(F.max()) + 1 if F.size else 0
    lo = np.full(n, np.iinfo(np.int64).max, dtype=np.int64)
    hi = np.full(n, np.iinfo(np.int64).min, dtype=np.int64)
    np.minimum.at(lo, F.ravel(), lab)
    np.maximum.at(hi, F.ravel(), lab)
    return lo, hi


def holds_on_interior(distance, kind, V, F, faces, region, around, limit):
    """(holds, interior corners, their worst distance or None): whether a surface holds on the region's interior corners.

    A designed surface's own corners lie on it to what the file can state, but its border corners are shared with the
    neighbours and pull a fit of the region toward them, so only interior corners are judged, and by their worst, not a
    percentile: one corner off the surface is a corner that isn't its. A surface of k parameters is shown to hold only on
    at least 2k interior corners, so that what is left after the fit (n - k) is no less than what was fitted; with fewer
    it is not shown to hold (holds False), which fails safe for the caller that keeps what holds.

    distance(P): each point's distance to the surface (sign ignored); kind: the surface's kind, for its parameters (a
    kind not in PARAMS never holds); faces: the region's triangles; region: its label; around: corner_regions(F, label);
    limit: J (J_FLOORS times the floor) in the mesh's units."""
    k = PARAMS.get(kind)
    if k is None or not len(faces):
        return False, 0, None
    lo, hi = around
    vid = np.unique(np.asarray(F, dtype=np.int64)[np.asarray(faces, dtype=np.int64)].ravel())
    inner = vid[(lo[vid] == region) & (hi[vid] == region)]
    if not len(inner):
        return False, 0, None
    worst = float(np.abs(np.asarray(distance(np.asarray(V)[inner]), dtype=float)).max())
    return len(inner) >= 2 * k and worst <= limit, int(len(inner)), worst
