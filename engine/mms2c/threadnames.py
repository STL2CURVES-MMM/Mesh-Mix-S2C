"""A found screw thread said in words: "M8 x 1.25, right-hand, outside, 16 mm long".

A STEP file has no word for a thread, and a thread drawn on a cylinder is lost on the way out of a CAD program, so the size must
be said beside the shape: in the log, in the result the app reads ("threads"), and as the name of the thread's faces and of the
body that carries them.

The size comes from the thread's few numbers and the standard tables (ISO 261 metric, UNC and UNF of ASME B1.1, the pipe threads
ISO 228-1, ISO 7-1 and ASME B1.20.1, trapezoid ISO 2904, Acme B1.5). A standard size is told only where the numbers allow ONE
answer: pitch, flank angle and taper must be a table's own, and only one of its diameters may be near enough. Where two remain,
or none, the plain numbers are told, and what it could be.

Also here: the user's choice "Threads: real / plain, ready for your own" (wanted, plain_diameter, gave), and what the user is
told about it. Making the plain rod or hole is not done here.
"""

import math
import os
import re
from dataclasses import asdict, dataclass, field

import numpy as np

ON = os.environ.get("DESIGN_THREAD_NAMES", os.environ.get("DESIGN_THREAD_PLACED", "0")) == "1"      # (2026-12-29) off: nothing here runs

CHOICE = os.environ.get("DESIGN_THREAD_CHOICE", "0") == "1"     # (2026-12-30, off) whether the command line offers --threads: "plain" can make a rod of an auger, so it isn't offered yet

INCH = 25.4                 # mm
CHOICES = ("real", "plain")
PITCH_SHARE = 0.001         # of the pitch: a lead read over many turns is this good (13 made threads: 0.05% at worst)...
PITCH_SHARE_TURN = 0.015    # ... and this over the number of turns where they are few (2.973 for 3 at under two turns)
ANGLE_ROOM = 2.5            # degrees: half of what parts 60 from 55, the closest two flank angles in the tables (30 and 29 aside)
TAPER_ROOM = 0.15           # share of the pipe threads' 1:16
CLASS_SHARE = 0.2           # of the pitch: how far a thread of the usual class (6g, 2A) stands under its size, in diameter (M8: 0.24 of 1.25)
MESH_SHARE = 0.01           # of the diameter: how far a mesh's corners stand outside the drawn size at most (threads.scad: 0.2 to 0.8%, an M3 0.81%)
LOOSE_SHARE = 0.6           # of the pitch: a diameter changed for a looser fit by up to this, half the tooth, is still that size
MIN_DEPTH = 0.35            # of the pitch: a shallower groove isn't one of these threads (theirs are 0.5 to 0.65)
PERIOD_SHARE = 0.03         # of the depth: a profile moved by one start lies on itself to within this
MIN_LAND = 0.2              # of the pitch: a trapezoid or Acme thread is flat this far at least at crest and root (theirs: 0.36); a round thread
                            # and a bottle's neck have the same 30 degrees between their flanks
MOST_STARTS = 12
NEAR = 0.03                 # of the pitch: a thread's face in the saved file has its corners in the thread's ring to within this

# ISO 261: diameter: pitches, the coarse one first
METRIC = {1: (.25, .2), 1.2: (.25, .2), 1.4: (.3, .2), 1.6: (.35, .2), 1.8: (.35, .2), 2: (.4, .25), 2.2: (.45, .25), 2.5: (.45, .35),
          3: (.5, .35), 3.5: (.6, .35), 4: (.7, .5), 4.5: (.75, .5), 5: (.8, .5), 5.5: (0, .5), 6: (1, .75), 7: (1, .75),
          8: (1.25, 1, .75), 9: (1.25, 1, .75), 10: (1.5, 1.25, 1, .75), 11: (1.5, 1, .75), 12: (1.75, 1.5, 1.25, 1),
          14: (2, 1.5, 1.25, 1), 15: (0, 1.5, 1), 16: (2, 1.5, 1), 17: (0, 1.5, 1), 18: (2.5, 2, 1.5, 1), 20: (2.5, 2, 1.5, 1),
          22: (2.5, 2, 1.5, 1), 24: (3, 2, 1.5, 1), 25: (0, 2, 1.5, 1), 26: (0, 1.5), 27: (3, 2, 1.5, 1), 28: (0, 2, 1.5, 1),
          30: (3.5, 3, 2, 1.5, 1), 32: (0, 2, 1.5), 33: (3.5, 3, 2, 1.5), 35: (0, 1.5), 36: (4, 3, 2, 1.5), 38: (0, 1.5),
          39: (4, 3, 2, 1.5), 40: (0, 3, 2, 1.5), 42: (4.5, 4, 3, 2, 1.5), 45: (4.5, 4, 3, 2, 1.5), 48: (5, 4, 3, 2, 1.5),
          50: (0, 3, 2, 1.5), 52: (5, 4, 3, 2, 1.5), 55: (0, 4, 3, 2, 1.5), 56: (5.5, 4, 3, 2, 1.5), 58: (0, 4, 3, 2, 1.5),
          60: (5.5, 4, 3, 2, 1.5), 62: (0, 4, 3, 2, 1.5), 64: (6, 4, 3, 2, 1.5), 65: (0, 4, 3, 2, 1.5), 68: (6, 4, 3, 2, 1.5),
          **{d: (0, 6, 4, 3, 2, 1.5) for d in (70, 72, 75, 76, 80)}, **{d: (0, 6, 4, 3, 2) for d in range(85, 155, 5)}}
# ASME B1.1: name: (inches, threads an inch)
UNC = {**{f"#{n}-{t}": (.06 + .013 * n, t) for n, t in ((1, 64), (2, 56), (3, 48), (4, 40), (5, 40), (6, 32), (8, 32), (10, 24), (12, 24))},
       "1/4-20": (.25, 20), "5/16-18": (.3125, 18), "3/8-16": (.375, 16), "7/16-14": (.4375, 14), "1/2-13": (.5, 13),
       "9/16-12": (.5625, 12), "5/8-11": (.625, 11), "3/4-10": (.75, 10), "7/8-9": (.875, 9), "1-8": (1, 8), "1 1/8-7": (1.125, 7),
       "1 1/4-7": (1.25, 7), "1 3/8-6": (1.375, 6), "1 1/2-6": (1.5, 6), "1 3/4-5": (1.75, 5), "2-4.5": (2, 4.5)}
UNF = {**{f"#{n}-{t}": (.06 + .013 * n, t) for n, t in ((0, 80), (1, 72), (2, 64), (3, 56), (4, 48), (5, 44), (6, 40), (8, 36), (10, 32), (12, 28))},
       "1/4-28": (.25, 28), "5/16-24": (.3125, 24), "3/8-24": (.375, 24), "7/16-20": (.4375, 20), "1/2-20": (.5, 20),
       "9/16-18": (.5625, 18), "5/8-18": (.625, 18), "3/4-16": (.75, 16), "7/8-14": (.875, 14), "1-12": (1, 12),
       "1 1/8-12": (1.125, 12), "1 1/4-12": (1.25, 12), "1 3/8-12": (1.375, 12), "1 1/2-12": (1.5, 12)}
# ISO 228-1 (G, straight) and ISO 7-1 (R, tapered 1:16): mm, threads an inch
BSP = {"1/16": (7.723, 28), "1/8": (9.728, 28), "1/4": (13.157, 19), "3/8": (16.662, 19), "1/2": (20.955, 14), "5/8": (22.911, 14),
       "3/4": (26.441, 14), "7/8": (30.201, 14), "1": (33.249, 11), "1 1/8": (37.897, 11), "1 1/4": (41.910, 11), "1 1/2": (47.803, 11),
       "1 3/4": (53.746, 11), "2": (59.614, 11), "2 1/2": (75.184, 11), "3": (87.884, 11), "4": (113.030, 11)}
# ASME B1.20.1: the pipe's outside diameter in inches, threads an inch
NPT = {"1/16-27": (.3125, 27), "1/8-27": (.405, 27), "1/4-18": (.54, 18), "3/8-18": (.675, 18), "1/2-14": (.84, 14), "3/4-14": (1.05, 14),
       "1-11.5": (1.315, 11.5), "1 1/4-11.5": (1.66, 11.5), "1 1/2-11.5": (1.9, 11.5), "2-11.5": (2.375, 11.5), "2 1/2-8": (2.875, 8),
       "3-8": (3.5, 8), "4-8": (4.5, 8)}
# ISO 2904: diameter: pitches
TRAPEZOID = {8: (1.5, 2), 9: (2, 1.5), 10: (2, 1.5), 11: (3, 2), 12: (3, 2), 14: (3, 2), 16: (4, 2), 18: (4, 2), 20: (4, 2), 22: (5, 3, 8),
             24: (5, 3, 8), 26: (5, 3, 8), 28: (5, 3, 8), 30: (6, 3, 10), 32: (6, 3, 10), 34: (6, 3, 10), 36: (6, 3, 10), 38: (7, 3, 10),
             40: (7, 3, 10), 42: (7, 3, 10), 44: (7, 3, 12), 46: (8, 3, 12), 48: (8, 3, 12), 50: (8, 3, 12), 52: (8, 3, 12), 55: (9, 3, 14),
             60: (9, 3, 14), 65: (10, 4, 16), 70: (10, 4, 16), 75: (10, 4, 16), 80: (10, 4, 16), 90: (12, 4, 18), 100: (12, 4, 20)}
ACME = {"1/4-16": (.25, 16), "5/16-14": (.3125, 14), "3/8-12": (.375, 12), "7/16-12": (.4375, 12), "1/2-10": (.5, 10), "5/8-8": (.625, 8),
        "3/4-6": (.75, 6), "7/8-6": (.875, 6), "1-5": (1, 5), "1 1/8-5": (1.125, 5), "1 1/4-5": (1.25, 5), "1 3/8-4": (1.375, 4),
        "1 1/2-4": (1.5, 4), "1 3/4-4": (1.75, 4), "2-4": (2, 4), "2 1/4-3": (2.25, 3), "2 1/2-3": (2.5, 3), "3-2": (3, 2)}


def _sizes():
    """Every standard size: (name, table, diameter mm, pitch mm, flanks' angle, tapered, depth of a hole's thread in pitches: what
    is left standing in a hole gives its plain diameter, the table's own D1)."""
    out = [(f"M{d:g} x {p:g}", "metric coarse" if i == 0 else "metric fine", float(d), p, 60, False, 1.0825)
           for d, ps in METRIC.items() for i, p in enumerate(ps) if p]
    for table, title in ((UNC, "UNC"), (UNF, "UNF")):
        out += [(f"{n} {title}", title, d * INCH, INCH / t, 60, False, 1.0825) for n, (d, t) in table.items()]
    out += [(f"G {n}", "pipe, straight (BSP)", d, INCH / t, 55, False, 1.2807) for n, (d, t) in BSP.items()]
    out += [(f"R {n}", "pipe, tapered (BSPT)", d, INCH / t, 55, True, 1.2807) for n, (d, t) in BSP.items()]
    out += [(f"{n} NPT", "pipe, tapered (NPT)", d * INCH, INCH / t, 60, True, 1.6) for n, (d, t) in NPT.items()]
    out += [(f"Tr{d:g} x {p:g}", "trapezoid", float(d), p, 30, False, 1.0) for d, ps in TRAPEZOID.items() for p in ps]
    out += [(f"{n} Acme", "Acme", d * INCH, INCH / t, 29, False, 1.0) for n, (d, t) in ACME.items()]
    return out


SIZES = _sizes()


@dataclass
class Thread:
    """One thread. Lengths in the file's own unit; major and minor are the largest and the smallest diameter of its material's
    profile (of the big end, on a taper). words: the whole sentence; size: its first part; standard: the table, or None."""
    major: float
    minor: float
    lead: float
    starts: int = 1
    right: bool = True
    outside: bool = True
    length: float = None
    angle: float = None         # between the two flanks, degrees; None: not known, or the two flanks lean differently
    land: float = None          # the flat at crest or root, the shorter one, as a share of the pitch; None: not known
    taper: float = 0.0          # change of diameter for each unit along the axis
    unit: str = "mm"
    axis: tuple = None          # (a point, the direction)
    ends: tuple = None          # from, to: heights along the direction, from the origin
    size: str = None
    standard: str = None
    off_size: float = 0.0       # mm: how far the diameter is off the standard's, told where it is more than its class allows
    could_be: list = field(default_factory=list)
    plain_diameter: float = None
    words: str = None
    faces: int = 0              # of the saved file that were given its name
    given: str = "real"         # what the file holds: CHOICES

    @property
    def pitch(self):
        return self.lead / self.starts

    def as_dict(self):
        d = asdict(self)
        d.update(pitch=self.pitch, hand="right" if self.right else "left", where="outside" if self.outside else "inside")
        return {k: _plain(v) for k, v in d.items() if k not in ("right", "outside")}


def _plain(v):
    if isinstance(v, (tuple, list, np.ndarray)):
        return [_plain(x) for x in v]
    return round(float(v), 6) if isinstance(v, (float, np.floating)) else int(v) if isinstance(v, np.integer) else v


def _candidates(t, mm):
    """[(rank, how far the diameter is off, the size's row)]: rank 0 on the size as standards and meshes have it, 1 changed for
    a looser fit (thinner outside, wider in a hole). mm: one unit of the file in mm."""
    d, small, pitch = t.major * mm, t.major * mm, t.pitch * mm
    turns = t.length / t.lead if t.length else 1.0
    room = pitch * max(PITCH_SHARE, PITCH_SHARE_TURN / max(turns, 1.0) if turns < 6 else 0.0)
    if (t.major - t.minor) / 2 * mm < MIN_DEPTH * pitch or t.angle is None:
        return []
    tapered = abs(abs(t.taper) - 1 / 16) <= TAPER_ROOM / 16
    if tapered:
        small = d - abs(t.taper) * (t.length or 0.0) * mm
    out = []
    for row in SIZES:
        _, _, size, p, angle, tap, _ = row
        if tap != tapered or (t.taper and not tapered) or abs(p - pitch) > room or abs(angle - t.angle) > ANGLE_ROOM:
            continue
        off = size - d if size > d else min(0.0, size - small)      # (above 0: drawn thinner than the size. A taper passes through it)
        if angle <= 30 and t.land is not None and t.land < MIN_LAND:
            continue
        looser = off if t.outside else -off
        if -MESH_SHARE * size <= off <= CLASS_SHARE * p if t.outside else -CLASS_SHARE * p <= off <= MESH_SHARE * size:
            out.append((0, off, row))
        elif 0 < looser <= LOOSE_SHARE * p:
            out.append((1, off, row))
    return sorted(out, key=lambda c: (c[0], abs(c[1])))


def _num(x):
    return f"{x:.3f}".rstrip("0").rstrip(".")


STARTS = {1: "", 2: "two starts", 3: "three starts", 4: "four starts"}


def _with_article(size):
    """The size behind its article, by how it is said: an M8, an R 1/2, an 8, an 11/16; a G 1/2, a Tr8, a 1/4-20, a #8-32."""
    return ("an " if re.match(r"[AEFHILMNORSX](?![A-Za-z])|8|1[18](?!\d)", size) else "a ") + size


def told(t):
    """The thread t with its size, its plain diameter and its words filled in."""
    from mmm.stepio import METRES_PER_UNIT
    mm = METRES_PER_UNIT.get(t.unit, 0.001) * 1000.0
    t.taper = 0.0 if abs(t.taper) < 1e-9 else t.taper
    got = _candidates(t, mm)
    best = [c for c in got if c[0] == got[0][0]]
    t.could_be = []
    t.plain_diameter = t.major if t.outside else t.minor        # (a hole wants its thread's material still to be there)
    note = ""
    if len(best) == 1:
        rank, off, (t.size, t.standard, size, p, _, tapered, depth) = best[0]
        if rank:
            t.off_size = off
            note = f"drawn {_num(abs(off))} mm {'thinner' if off > 0 else 'wider'} than that size"
        elif not tapered:
            # (on its size: the table's own diameter, which a mesh only comes near; a CAD program's thread tool looks for it)
            t.plain_diameter = (size if t.outside else size - depth * p) / mm
    else:
        t.size = f"diameter {_num(t.major * mm)} mm x pitch {_num(t.pitch * mm)} mm"
        t.could_be = [c[2][0] for c in best]
        if t.angle is not None:
            note = "square flanks" if t.angle < ANGLE_ROOM else f"flanks {_num(round(t.angle, 1))} degrees apart"
        if t.could_be:
            note += ", could be " + " or ".join(t.could_be)
        elif t.unit == "mm":
            # (an STL says no unit: a small part drawn in inches is read as mm, and its thread then has no size)
            inch = [c for c in _candidates(t, INCH) if c[0] == 0]
            if len(inch) == 1:
                t.could_be = [inch[0][2][0]]
                note += f", {_with_article(t.could_be[0])} if the file was drawn in inches"
    several = f"{STARTS.get(t.starts) or f'{t.starts} starts'} (lead {_num(t.lead * mm)} mm)" if t.starts > 1 else ""
    taper = f"tapered 1:{1 / abs(t.taper):.0f}" if t.taper else ""
    long = f"{_num(round(t.length, 2 if t.length >= 1 else 4))} {t.unit} long" if t.length else ""
    t.words = ", ".join(w for w in (t.size, note, several, taper, "right-hand" if t.right else "left-hand",
                                    "outside" if t.outside else "inside", long) if w)
    return t


# ---- from the engine's own model ----

def starts_of(profile, lead):
    """How many times a profile (z, radius over one lead) repeats itself within the lead."""
    z, r = np.asarray(profile, float).T
    if len(z) < 5:
        return 1
    at = np.arange(1440) / 1440 * lead              # (1440 is divided whole by most counts of starts)
    zz, rr = np.r_[z - lead, z, z + lead], np.r_[r, r, r]
    keep = np.r_[True, np.diff(zz) >= 0]
    line = lambda x: np.interp(x, zz[keep], rr[keep])   # noqa: E731
    base, depth = line(at), float(np.ptp(r))
    # (a square flank is a jump: a moved profile may miss there by a hair of height, so nearly all of the lead must agree, not all)
    for k in range(MOST_STARTS, 1, -1):
        if np.mean(np.abs(line(np.mod(at + lead / k, lead)) - base) <= PERIOD_SHARE * depth) > 0.97:
            return k
    return 1


def angle_of(profile):
    """The angle between the two flanks of a profile, in degrees: of its longest rising and longest falling straight pieces.
    None where the two lean differently (a buttress), or there is no such pair."""
    d = np.diff(np.asarray(profile, float), axis=0)
    lean = np.degrees(np.arctan2(np.abs(d[:, 0]), np.abs(d[:, 1])))
    size = np.hypot(d[:, 0], d[:, 1])
    pair = []
    for side in (d[:, 1] > 0, d[:, 1] < 0):
        side &= lean < 80                           # (a land is no flank)
        if not side.any():
            return None
        pair.append(float(lean[np.nonzero(side)[0][np.argmax(size[side])]]))
    return None if abs(pair[0] - pair[1]) > ANGLE_ROOM else pair[0] + pair[1]


def land_of(lines, pitch):
    """The shorter of the flats at crest and root, as a share of the pitch: lines are the profile's straight pieces, (from, to)."""
    L = np.array(lines, float).reshape(-1, 2, 2)
    if not len(L):
        return 0.0
    r, wide = L[:, :, 1], np.abs(L[:, 1, 0] - L[:, 0, 0])
    level = np.abs(r[:, 0] - r[:, 1]) < 0.05 * max(np.ptp(r), 1e-12)
    top = r.mean(1) > (r.min() + r.max()) / 2
    return float(min(wide[level & top].max(initial=0.0), wide[level & ~top].max(initial=0.0)) / pitch)


def of_model(model, P=None, unit="mm"):
    """The Thread of a threads.Helical (or anything with its a, d, lead, pitch, profile, arcs, curves, inside, k, zref). P: the mesh's corners on it."""
    prof = np.asarray(model.profile, float)
    major, minor, ends, grow = float(prof[:, 1].max()), float(prof[:, 1].min()), None, 0.0
    if P is not None and len(P):
        z = np.asarray(P, float) @ model.d
        ends = (float(z.min()), float(z.max()))
        grow = max(model.k * (e - model.zref) for e in ends)      # (the profile's radii are those at zref; told are the big end's)
    starts, bent = starts_of(prof, model.lead), {i for a in list(model.arcs) + list(model.curves) for i in range(a[0], a[1])}
    land = land_of([(prof[i], prof[i + 1]) for i in range(len(prof) - 1) if i not in bent], model.lead / starts)
    return told(Thread(2 * (major + grow), 2 * (minor + grow), float(model.lead), starts, model.pitch > 0,
                       bool(model.inside), ends and ends[1] - ends[0], angle_of(prof), land, 2 * float(model.k), unit,
                       ([float(x) for x in model.a], [float(x) for x in model.d]), ends))


def of_read(r, unit="mm"):
    """The Thread of a threadread.Read, the numbers as the mesh confirmed them (nodes: one start's profile)."""
    prof = np.array(list(r.nodes) + [(r.nodes[0][0] + r.pitch, r.nodes[0][1])], float)
    zs = np.asarray(r.z, float)
    grow = max(r.taper * (z - r.zref) for z in zs)
    at = float(np.dot(r.a, r.d))                    # (its heights are from its own point, ours from the origin)
    return told(Thread(2 * (prof[:, 1].max() + grow), 2 * (prof[:, 1].min() + grow), float(r.lead), int(r.starts), r.hand > 0, bool(r.outside),
                       float(np.ptp(zs)), angle_of(prof), land_of([p[1:3] for p in r.pieces if p[0] == "line"], r.pitch), 2 * float(r.taper), unit,
                       ([float(x) for x in r.a], [float(x) for x in r.d]), (float(zs.min()) + at, float(zs.max()) + at)))


def _same(a, b):
    """Whether two found threads are stretches of one: the same screw, one going on where the other stops."""
    (p, d), (q, e) = a.axis, b.axis
    d, e = np.array(d), np.array(e)
    if a.right != b.right or a.outside != b.outside or abs(d @ e) < 1 - 1e-6 or abs(a.lead - b.lead) > PITCH_SHARE * a.lead:
        return False
    w = np.array(p) - np.array(q)
    at = a.ends if d @ e > 0 else (-a.ends[1], -a.ends[0])
    return bool(np.linalg.norm(w - (w @ d) * d) < 0.05 * a.pitch and abs(a.major - b.major) < 0.05 * a.pitch
                and max(at[0], b.ends[0]) - min(at[1], b.ends[1]) < a.lead)


def of_features(parts, unit="mm"):
    """Every thread of the engine's front, [(mesh, features,...)] of a file's bodies, largest first. A helical gear's teeth or a
    twisted extrusion (swept) are no threads."""
    out = []
    for mesh, features, *_ in parts:
        mine, by = [], {}
        for f in features:
            th = getattr(f.model, "thread", None)
            if th is not None and not getattr(th, "swept", False):
                by.setdefault(id(th), (th, []))[1].append(np.asarray(f.facets))
        for th, facets in by.values():
            tris = np.concatenate([mesh.ftris[i] for i in np.concatenate(facets)])
            mine.append(of_model(th, mesh.pts[np.unique(mesh.tris[tris])], unit))
        for t in mine:
            old = next((o for o in out if _same(t, o)), None)
            if old is None:
                out.append(t)
                continue
            at = t.ends if np.dot(t.axis[1], old.axis[1]) > 0 else (-t.ends[1], -t.ends[0])
            old.ends = (min(old.ends[0], at[0]), max(old.ends[1], at[1]))
            old.length = old.ends[1] - old.ends[0]
            told(old)
    return sorted(out, key=lambda t: -t.major)


# ---- the choice, and what the user is told ----

def wanted(opts):
    """"real" or "plain": what the user chose (--threads)."""
    return getattr(opts, "threads", "real") if ON else "real"


def option(parser):
    """The choice, on a command line, where it is offered."""
    if not CHOICE:
        return
    parser.add_argument("--threads", choices=CHOICES, default="real",
                        help="real: a found thread's grooves are built (default); plain: a smooth rod or hole of the right "
                             "diameter instead, ready for your own thread")


def gave(t, diameter):
    """To be called by whoever has put a plain rod or hole of this diameter in the place of thread t."""
    t.given, t.plain_diameter = "plain", float(diameter)


def say(found, report):
    """The log's lines for the threads found, called once the front has them."""
    alike = {}
    for t in found:
        alike.setdefault(t.words, []).append(t)
    for words, ts in alike.items():
        report.log(f"{'One thread' if len(ts) == 1 else f'{len(ts)} threads alike'}: {words}")


def result(found, asked, report):
    """The result's "threads", and the open word on the choice: a plain rod is never handed over without saying so, nor a real
    thread to a user who asked for a plain one."""
    from mmm.stepio import METRES_PER_UNIT
    for t in found:
        mm = METRES_PER_UNIT.get(t.unit, 0.001) * 1000.0
        what = "rod" if t.outside else "hole"
        if t.given == "plain":
            report.warn(f"The thread {t.size} is not in this file{', as chosen' if asked == 'plain' else ''}: a plain {what} of "
                        f"{_num(t.plain_diameter * mm)} mm stands in its place, ready for your own thread. It leaves the mesh by up to "
                        f"{_num((t.major - t.minor) / 2 * mm)} mm there, the thread's depth.")
        elif asked == "plain":
            report.warn(f"A plain {what} was asked for in place of the thread {t.size}, but it could not be made here, so the real "
                        f"thread is in the file. For your own thread, make the {what} {_num(t.plain_diameter * mm)} mm.")
    given = {t.given for t in found}
    return {"asked": asked, "given": given.pop() if len(given) == 1 else "mixed" if given else None, "found": [t.as_dict() for t in found]}


# ---- the names in the STEP file ----
#
# Names are put into the saved file's text and nothing else is touched, so no check of the geometry has to be made again. Which face
# is a thread's is read from the file itself, by where its corners lie: whatever way it was built (placed, or face by face).

_ENTITY = re.compile(rb"#(\d+)\s*=\s*([A-Z_0-9]+)\s*\((.*?)\)\s*;", re.S)
_REF = re.compile(rb"#(\d+)")
_NAMED = re.compile(rb"\s*'(?:[^']|'')*'")


class _Step:
    """The few records of a STEP file that say where each face is."""

    KINDS = {b"ADVANCED_FACE", b"FACE_BOUND", b"FACE_OUTER_BOUND", b"EDGE_LOOP", b"ORIENTED_EDGE", b"EDGE_CURVE", b"VERTEX_POINT",
             b"CARTESIAN_POINT", b"DIRECTION", b"AXIS2_PLACEMENT_3D", b"CYLINDRICAL_SURFACE", b"CONICAL_SURFACE",
             b"B_SPLINE_SURFACE_WITH_KNOTS", b"CLOSED_SHELL", b"OPEN_SHELL", b"MANIFOLD_SOLID_BREP", b"BREP_WITH_VOIDS", b"PLANE",
             b"SURFACE_OF_LINEAR_EXTRUSION"}

    def __init__(self, data):
        self.of, self.refs = {}, {}
        for m in _ENTITY.finditer(data):
            if m[2] in self.KINDS:
                self.of[int(m[1])] = (m[2], m)

    def links(self, i):
        got = self.refs.get(i)
        if got is None:
            got = self.refs[i] = [int(x) for x in _REF.findall(self.of[i][1][3])] if i in self.of else []
        return got

    def numbers(self, i):
        """A point's or a direction's three numbers."""
        text = self.of[i][1][3]
        return [float(x) for x in text[text.rindex(b"(") + 1:].strip(b") \r\n").split(b",")]

    def corners(self, face):
        """The points at the ends of a face's edges."""
        pts, seen, todo = [], set(), [r for r in self.links(face) if r in self.of and self.of[r][0].startswith(b"FACE")]
        while todo:
            i = todo.pop()
            if i in seen or i not in self.of:
                continue
            seen.add(i)
            kind = self.of[i][0]
            if kind == b"VERTEX_POINT":
                pts.append(self.numbers(self.links(i)[0]))
            elif kind == b"EDGE_CURVE":
                todo += self.links(i)[:2]           # (its two ends; the third is its curve)
            elif kind != b"CARTESIAN_POINT":
                todo += self.links(i)
        return np.array(pts, float).reshape(-1, 3)

    def surface(self, face):
        """(kind, points of it, axis direction or None)"""
        s = self.links(face)[-1]
        if s not in self.of:
            return None, None, None
        kind = self.of[s][0]
        if kind == b"B_SPLINE_SURFACE_WITH_KNOTS":
            return kind, np.array([self.numbers(i) for i in self.links(s)], float), None
        if kind in (b"CYLINDRICAL_SURFACE", b"CONICAL_SURFACE"):
            at = self.links(self.links(s)[0])
            return kind, np.array([self.numbers(at[0])]), np.array(self.numbers(at[1]))
        return kind, None, None


def _belongs(step, face, t, near):
    """Whether a face of the file is a piece of thread t: all its corners in the thread's ring and between its ends, on a spline
    whose own points stay in the ring too, or on a cylinder or cone about the thread's axis. Returns its part's name or None."""
    kind, S, d = step.surface(face)
    if S is None or kind == (b"CYLINDRICAL_SURFACE" if t.taper else b"CONICAL_SURFACE"):
        return None             # (a cone on a straight thread is the end's chamfer)
    a, axis = np.array(t.axis[0]), np.array(t.axis[1])
    big, small = t.major / 2 + near, t.minor / 2 - near
    at_big = t.ends[1 if t.taper > 0 else 0]

    def ring(P):
        """Distance from the axis (on a taper: what it would be at the big end) and height."""
        w, z = P - a, P @ axis
        return np.linalg.norm(w - np.outer(w @ axis, axis), axis=1) - t.taper / 2 * (z - at_big), z
    P = step.corners(face)
    if not len(P):
        return None
    rho, z = ring(P)
    if rho.min() < small or rho.max() > big or z.min() < t.ends[0] - near or z.max() > t.ends[1] + near:
        return None
    middle = (t.major + t.minor) / 4
    if d is not None:
        w = S[0] - a
        if abs(d @ axis) < 1 - 1e-6 or np.linalg.norm(w - (w @ axis) * axis) > near:
            return None
        return "crest" if (rho.mean() > middle) == t.outside else "root"
    rs = ring(S)[0]
    past = 0.3 * (big - small)      # (the engine's own flanks reach a fifth past their outline: build.thread_reach)
    if rs.min() < small - past or rs.max() > big + past:
        return None
    if np.ptp(rho) < 0.1 * (big - small):
        return "crest" if (rho.mean() > middle) == t.outside else "root"
    return "flank"


def into_step(path, found, near=None):
    """Write each thread's size into the saved file as the name of its faces ("M8 x 1.25 flank") and, behind the body's own name,
    of the solid that carries it ("part with thread M8 x 1.25"). near: how far a face's corners may stand off the thread's ring (by default NEAR).
    Sets each thread's `faces`; returns how many faces were named."""
    found = [t for t in found if t.given == "real" and t.axis and t.ends]
    if not found:
        return 0
    with open(path, "rb") as fh:
        data = fh.read()
    step, names, owner = _Step(data), {}, {}
    for i, (kind, _) in step.of.items():
        if kind in (b"MANIFOLD_SOLID_BREP", b"BREP_WITH_VOIDS"):
            for shell in step.links(i):
                for face in step.links(shell):
                    owner[face] = i
    on = {}
    for i in [i for i, (kind, _) in step.of.items() if kind == b"ADVANCED_FACE"]:
        for t in found:
            part = _belongs(step, i, t, near or NEAR * t.pitch)
            if part:
                names[i] = f"{t.size} {part}"
                t.faces += 1
                sizes = on.setdefault(owner.get(i), [])
                if t.size not in sizes:
                    sizes.append(t.size)
                break
    for solid, sizes in on.items():
        if solid is not None:
            had = _NAMED.match(step.of[solid][1][3])[0].strip()[1:-1].decode("latin-1")
            # (the body is the whole part, not its thread: half of an adapter was called "thread M14 x 1")
            names[solid] = (had or "part") + " with thread " + ", ".join(sizes)
    out, last = [], 0
    for i, name in sorted(names.items(), key=lambda x: step.of[x[0]][1].start()):
        m = step.of[i][1]
        q = _NAMED.match(m[3])
        if q is None:
            continue
        out += [data[last:m.start(3)], b"'" + name.replace("'", "''").encode("ascii", "replace") + b"'"]
        last = m.start(3) + q.end()
    if out:
        tmp = path + ".part"
        with open(tmp, "wb") as fh:
            fh.write(b"".join(out + [data[last:]]))
        os.replace(tmp, path)
    return sum(t.faces for t in found)


def finish(path, res, found, asked, report):
    """After the file is saved and checked: the names into it, and res["threads"]. Also for whoever saves a file past the pipeline."""
    from mmm import faults
    try:
        into_step(path, found)
    except Exception as e:
        faults.caught(e)
        report.log(f"The threads' names couldn't be written into the STEP file ({type(e).__name__}: {e}); the file is as it was.")
    res["threads"] = result(found, asked, report)
    res["file_size"] = os.path.getsize(path)
