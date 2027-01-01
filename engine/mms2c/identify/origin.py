# Modified 2026-12-27 (with DESIGN_ORIGIN_KERNEL=1, standing on): the CAD kernel's own
# precision in metres (KERNEL_M) counts as a step of the file, as the engine's step does, where a mesh would else not read as an export.
# Modified 2026-12-27 (with DESIGN_ORIGIN_INTERVAL=1, off by default): "primary" is said
# of a body with fewer than MIN_N corners where the interval alone lies below SPLIT.
# Modified 2026-12-26 (fault 2; with DESIGN_ORIGIN_STEP=1, off by default): read_mesh
# takes the step the engine read the file at (mmm/gridstep.py) and measures in it where it is coarser than its own reading.
# Modified 2026-12-15:
# rounding gives each coordinate the coarser of the reading's step and its store's own spacing (float32 in a binary file), so a
# decimal print held in float32 does not claim a finer r than the floats hold at large values.
# identify/origin.py: a reader taken into the engine as
# a report-only reader on 2026-12-13. Changes from the probe: it reads one
# body (corners and triangles) instead of a file, exactly welded; corners whose fit gets worse with the degree are counted
# as evidence (DIVERGE), and can be left out of the stall count, which is off: re-scored, every cap cost remeshes. Nothing in
# the engine routes on it.
# Modified 2026-12-14 (report-only, verdicts unchanged):
# the reading counts the improving-off corners ("improving_off").
# Modified 2026-12-14 (the reader-speed order): neighbours come from one sorted edge table instead of trimesh's
# per-corner Python lists (16.7 of 26 s on 4.9 M triangles); the rings, and so the reading, are the same.
# Modified 2026-12-14: rounding() no longer needs 20 distinct values for a
# decimal or significant-digit reading (a 64-sided OpenSCAD cylinder has 17 and read float32, 10x too fine): a reading holds
# when its values sit on the step beyond the chance ACCIDENT, values also on the next coarser step deciding nothing, and of
# the readings that hold the coarsest is kept (measured).
# Modified 2026-12-14: values parsed from text (not all float32-exact)
# are known to their printed digits, so the test's tolerance is their float64 spacing, not float32's (ABC OBJs printed to 6
# decimals with values over 1.6 read float32, 4-10x coarse; measured).
"""Origin of a mesh body: do its corners lie on the designer's surface to the file's rounding ("primary"), or were new
corners placed off it ("remeshed")?

The test (fit convergence). For each corner inside a curved area (no edge bending over CREASE_DEG within its 4-ring), fit
z = polynomial of degree 4, 5 and 6 over the 4-ring in the corner's tangent frame, without the corner, and read the fit's
value at the corner. A corner on one smooth surface is approached as the degree rises; a corner placed off the surface is
not: the fit STALLS (over STALL_R roundings at every degree, and d6 / d4 over STALL_RATIO). Only corners whose 4-ring turns
less than TURN_DEG count. One corner's call is not reliable; the share over the body is.

A fit that gets clearly WORSE as the degree rises (d6 / d4 over DIVERGE) may not be a stall: the 4-ring may not lie on
one smooth surface (a tangent seam between two faces, as on a fine freeform export). On one test file (an OCC export of a
freeform STEP) 65% of corners stalled by the old rule, all with d6 / d4 over 2.2 (median 3.05). Their share is reported
("diverged"). Leaving them out of the count (read_mesh(..., diverge=cap)) was re-scored on the 3,196 files of certain origin
(2026-12-13): the 63 remeshes read right / wrong 24 / 8 with no cap, 18 / 15 at 1.5,
20 / 13 at 2.0, 23 / 12 at 4.0 and 6.0; primaries wrong 22, 14, 18, 19. Only 1.5 turns 178 primary. No cap separates the
two, so the count keeps every corner (CAP = None).

Improving-off corners: a fit that stays over STALL_R at every degree but still improves (d6 / d4 at most STALL_RATIO) never
reaches the corner, so it says nothing about it; such a corner counts as not stalled. Their number is reported
("improving_off"): the "too little evidence" case made measurable. Re-scored on the 3,194 files of certain origin
(2026-12-14) their share is no remesh sign (primaries' median 0.13, 75% 0.53; remeshes' 0.35,
0.61), and deciding "primary" only when the corners the fit reaches are a sure share removed 4 of 8 remeshes read primary
and 321 of 1,715 primaries read right at every level from 0.2 to 0.5: not adopted.

The step (read_mesh(..., step=), DESIGN_ORIGIN_STEP). rounding() knows short decimal prints and float32. A part rounded to
a step and then moved lies on neither, so its corners read as precise as float32, and the rounding itself then stalls
the fits: a true export reads "remeshed". The engine finds such a step whatever it is and wherever the part was moved to
(mmm/gridstep.py), so the coarser of the two is used. A coarse step also hides what the test looks for: a remesh's corners
lie off the surface by a small part of the bend between neighbours, and under the rounding nothing of that is left. So at
the engine's step "primary" rests only on the corners that could show a remesh (SHOWS), and with fewer than MIN_N of them the
body is undecided. Without this, 131 of 194 remeshes rounded to 1/50000 of their size read primary; with it 3, where 27 do
as written, unrounded (2026-12-26).

Verdict: remeshed when the share's 95% Wilson interval lies wholly above SPLIT, primary when wholly below, undecided
otherwise or when fewer than MIN_N corners qualify (a mesh too coarse for the test). With DESIGN_ORIGIN_INTERVAL the interval
alone decides "primary": it is wide where corners are few, so it already holds back an answer they can't carry (9 corners are the
least, and none of them may stall). "remeshed", the answer that costs an export its tools, keeps MIN_N. At the engine's step
MIN_N corners that could show a remesh are still asked for.

Measured (whole library, 2026-12-13, before DIVERGE): 1,605 of 2,851 primaries of certain origin read primary, 22 wrong (all
ABC's Gmsh OBJ), 1,180 undecided; 23 of 63 remeshes right, 8 wrong, 32 undecided."""
import math
import os

import numpy as np

STEP = os.environ.get("DESIGN_ORIGIN_STEP") == "1"    # (2026-12-26, off) verdict.Reader hands read_mesh the engine's step
INTERVAL = os.environ.get("DESIGN_ORIGIN_INTERVAL") == "1"    # (2026-12-27, off) under MIN_N corners the interval alone may say "primary"

KERNEL = os.environ.get("DESIGN_ORIGIN_KERNEL") == "1"    # (2026-12-27, standing on) a file in metres near zero holds its numbers finer than the kernel holds its points

CREASE_DEG = 30.0    # deg: an edge bending more than this is sharp; a 4-ring holding one is not inside a curved area
RINGS = 4            # rings of neighbours fitted
DEGS = (4, 5, 6)     # polynomial degrees tried
ON_R = 4.0           # roundings: a corner the 4-ring already holds within this is flat (skipped)
STALL_R = ON_R       # roundings: a stalled corner stays over the file's own 4 r line at every degree
STALL_RATIO = 0.8    # d6 / d4 over this: the fit stopped improving
DIVERGE = 1.5        # d6 / d4 over this (and over STALL_R): a diverging corner, reported (a choice)
CAP = None           # diverging corners left out of the stall count: off (every cap re-scored cost remeshes)
TURN_DEG = 45.0      # deg: only 4-rings whose normals turn less than this count
MIN_N = 30           # qualifying corners needed for a verdict (INTERVAL: for "remeshed" only)
SPLIT = 0.3          # share of stalled corners between primaries (<= 0.18) and remeshes (>= 0.44) at 4 r / 0.8 (a choice in that gap)
SHOWS = 0.02         # of the height between a corner and its neighbours: at the engine's step a corner could show a remesh where STALL_R
#                      roundings are at most this (a choice: 0.03 leaves 13 of the 194 remeshes wrong at 1/50000, 0.01 costs more exports)
KERNEL_M = 1e-8      # in the file's own numbers: Parasolid (Onshape, SolidWorks) takes points nearer than this for one, in metres. Two of Onshape's
#                      parts, written in metres, have their corners up to 1.7e-8 off their surfaces, 9 of their file's half steps. In a
#                      file in millimetres 1e-8 lies below any rounding and changes nothing, so the unit need not be known
MAXN = 3000          # corners tried per body (random, fixed seed)
ACCIDENT = 1e-6      # probability: the chance, at most, that float values not written to a step all sit on it by accident
#                      (each with odds 2 x its float32 spacing / the step: checked by brute force, v11/odds.py); the
#                      no reading moves from right to wrong at any level from 1e-4 to 1e-9 on the library's text files
#                      (wrong 30 / 32 / 39 of 49 at 1e-4 / 1e-6 / 1e-9)
TEXT_ODDS = 0.1      # probability: a value parsed from text, printed one digit finer than a step, sits on it by accident
#                      with odds 1 in 10 (its last digit 0): the least odds per value for text, where float64 can't bound them


def terms(x, y, deg):
    return np.stack([x ** i * y ** (k - i) for k in range(deg + 1) for i in range(k + 1)], 1)


def _beyond_chance(v, f32, step, coarser, least=0.0):
    """The values that decide one candidate reading (a mask over v), or None if it doesn't hold. It holds when every value
    the store can test (spacing f32, float32's or, for values parsed from text, float64's, under a tenth of the step) sits
    on the step, and the values that decide it (not also on the next coarser step: round designed values sit on every
    grid) would all sit there by accident with a chance under ACCIDENT. least: the odds per value at the least (TEXT_ODDS
    for printed digits: a value printed one digit finer sits on the coarser step one time in ten)."""
    step = np.broadcast_to(np.asarray(step, float), v.shape)
    coarser = np.broadcast_to(np.asarray(coarser, float), v.shape)
    fine = f32 < 0.1 * step
    if not fine.any():
        return None
    st, cs, vf, ff = step[fine], coarser[fine], v[fine], f32[fine]
    if not np.all(np.abs(np.round(vf / st) * st - vf) <= ff):
        return None
    dec = np.abs(np.round(vf / cs) * cs - vf) > ff
    if not dec.any():
        return None
    if float(np.sum(np.log10(np.minimum(1.0, np.maximum(least, 2.0 * ff[dec] / st[dec]))))) >= math.log10(ACCIDENT):
        return None
    out = np.zeros(len(v), bool)
    out[np.flatnonzero(fine)[dec]] = True
    return out


def rounding(V):
    """Half the file's number step per corner (vector length): a short decimal print, a significant-digit print (a text file
    re-saved as binary), or float32. Every decimal and significant-digit reading that holds beyond chance is a
    candidate; the coarsest is kept, judged by its step on the values that decide any candidate (round values sit on
    every grid and can't tell the readings apart), since the values neither contradicts can't tell them apart."""
    v = np.unique(np.abs(V.ravel()))
    v = v[v > 0]
    if not len(v):
        return np.zeros(len(V)), "float32"
    f32 = np.spacing(v.astype(np.float32)).astype(float)
    least = 0.0
    if not np.all(v.astype(np.float32).astype(float) == v):
        f32 = np.spacing(v)              # (parsed from text: each value is known to its printed digits, float64 holds them)
        least = TEXT_ODDS
    cands = []                           # (label, family, digits, step per value, deciding mask)
    for dec in range(3, 8):
        m = _beyond_chance(v, f32, 10.0 ** -dec, 10.0 ** -(dec - 1), least)
        if m is not None:
            cands.append((f"{dec} decimals", "dec", dec, np.full(len(v), 10.0 ** -dec), m))
    for sig in range(5, 9):
        step = 10.0 ** (np.floor(np.log10(v)) - sig + 1)
        m = _beyond_chance(v, f32, step, step * 10, least)
        if m is not None:
            cands.append((f"{sig} significant digits", "sig", sig, step, m))
    if not cands:
        return np.linalg.norm(np.spacing(np.abs(V).astype(np.float32)).astype(float) / 2, axis=1), "float32"
    U = np.logical_or.reduce([c[4] for c in cands])
    best = cands[0]                      # (equal steps, to the last digits: the earlier reading, decimals first)
    for c in cands[1:]:
        if float(np.median(c[3][U])) > float(np.median(best[3][U])) * (1 + 1e-9):
            best = c
    # (each coordinate is known to the reading's step or to its store's own spacing, whichever is coarser: a binary file's
    # values written to 6 decimals and stored as float32 hold 1e-6 only below about 0.5; at 162 float32's step is 1.5e-5,
    # and a corner there is rounded to that. The decision above already counts only values the store can test; this is
    # the r it gives every corner, the tested and the untested alike. Text: float64's spacing, nothing in practice)
    store = (np.spacing(np.abs(V).astype(np.float32)).astype(float) if least == 0.0
             else np.spacing(np.abs(V).astype(float)))
    if best[1] == "dec":
        st = np.full(V.shape, 10.0 ** -best[2])
    else:
        st = 10.0 ** (np.floor(np.log10(np.maximum(np.abs(V), 1e-30))) - best[2] + 1)
    return np.linalg.norm(0.5 * np.maximum(st, store), axis=1), best[0]


def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 1.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def read_mesh(V, F, diverge=CAP, step=None):
    """The origin reading of one body: {verdict, n, stall, ci95, diverged, improving_off, format}. improving_off: corners whose
    fit improves but never comes within STALL_R (counted as not stalled). diverged: corners over DIVERGE among
    those read. diverge: a cap above which a corner is left out of the count (None: the probe's rule). step: the step
    the file's values were read to lie on, in V's own numbers (None: not known); half of it on each axis is a corner's
    rounding wherever that is coarser than rounding()'s, and "primary" then needs corners that could show a remesh ("could_show":
    how many could; only there)."""
    import trimesh
    V = np.asarray(V, float)
    F = np.asarray(F)
    if len(F):
        e = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        F = F[np.linalg.norm(e, axis=1) > 0]        # faces of no area have no normal
    if len(F) < 4:
        return {"verdict": "undecided: under 4 triangles", "n": 0, "stall": None, "ci95": (0.0, 1.0), "diverged": 0, "improving_off": 0,
                "format": None}
    r, fmt = rounding(V)
    at_step = bool(step) and math.sqrt(3) / 2 * step > float(np.median(r)) * 1.0001
    if at_step:
        r, fmt = np.maximum(r, math.sqrt(3) / 2 * step), f"a step of {step:.6g}"
    tm = trimesh.Trimesh(V, F, process=False)
    N, vn = tm.face_normals, tm.vertex_normals
    sharp = np.zeros(len(V), bool)
    sharp[tm.face_adjacency_edges[np.degrees(tm.face_adjacency_angles) > CREASE_DEG].ravel()] = True
    E = tm.edges_unique                                   # neighbours as one sorted table, not 2 M Python lists
    E = np.r_[E, E[:, ::-1]]
    E = E[np.lexsort((E[:, 1], E[:, 0]))]
    ptr = np.searchsorted(E[:, 0], np.arange(len(V) + 1))
    vf = tm.vertex_faces
    need = 2 * len(terms(np.zeros(1), np.zeros(1), max(DEGS))[0])
    tried = stall = diverged = improving = shows = shown = 0
    for i in np.random.default_rng(0).permutation(len(V)):
        if tried >= MAXN:
            break
        if sharp[i]:
            continue
        ring = {i}
        for _ in range(RINGS):
            ring |= {int(k) for j in ring for k in E[ptr[j]:ptr[j + 1], 1]}
        ring.discard(i)
        ring = np.array(sorted(ring), dtype=np.int64)     # (empty for a corner left alone by the dropped faces)
        if sharp[ring].any() or len(ring) < need:
            continue
        fs = vf[i][vf[i] >= 0]
        n = N[fs].mean(0)
        n /= np.linalg.norm(n)
        if not np.isfinite(n).all() or not np.isfinite(vn[ring]).all():
            continue
        if np.degrees(np.arccos(np.clip(vn[ring] @ n, -1, 1))).max() >= TURN_DEG:
            continue
        P = V[ring] - V[i]
        if np.abs(P @ n).max() <= ON_R * r[ring].max():
            continue
        a = np.cross(n, [1.0, 0, 0] if abs(n[0]) < 0.9 else [0, 1.0, 0])
        a /= np.linalg.norm(a)
        b = np.cross(n, a)
        x, y, z = P @ a, P @ b, P @ n
        s = np.abs(np.r_[x, y]).max()
        d = [abs(np.linalg.lstsq(terms(x / s, y / s, k), z, rcond=None)[0][0]) / r[i] for k in DEGS]
        ratio = d[-1] / d[0] if d[0] > 0 else math.inf
        if diverge is not None and min(d) > STALL_R and ratio > diverge:
            continue               # left out of the count (a cap given)
        diverged += min(d) > STALL_R and ratio > DIVERGE
        tried += 1
        stall += min(d) > STALL_R and ratio > STALL_RATIO
        if at_step and STALL_R * r[i] <= SHOWS * np.median(np.abs((V[E[ptr[i]:ptr[i + 1], 1]] - V[i]) @ n)):
            shows += 1
            shown += min(d) > STALL_R and ratio > STALL_RATIO
        improving += min(d) > STALL_R and ratio <= STALL_RATIO
    lo, hi = wilson(stall, tried)
    if KERNEL and tried >= MIN_N and hi >= SPLIT and math.sqrt(3) / 2 * KERNEL_M > float(np.median(r)) * 1.0001:
        # (too many corners stand off by more than the file's numbers explain: does the kernel's own precision explain it? Asked only
        # here: a mesh that passes at the finer limit is an export already, and a coarser one could only make it undecided)
        return read_mesh(V, F, diverge, KERNEL_M)
    if tried < MIN_N and not (INTERVAL and hi < SPLIT):
        verdict = "undecided: too few corners in gently turning curved areas (coarse or mostly flat)"
    elif lo > SPLIT:
        verdict = "remeshed"
    elif hi < SPLIT and at_step and (shows < MIN_N or wilson(shown, shows)[1] >= SPLIT):
        verdict = f"undecided: the file's own step hides what a remesh would leave ({shows} of {tried} corners could show it)"
    elif hi < SPLIT:
        verdict = "primary"
    else:
        verdict = "undecided: the interval straddles the split"
    return {"verdict": verdict, "n": tried, "stall": stall / tried if tried else None, "ci95": (lo, hi),
            "diverged": diverged, "improving_off": improving, "format": fmt,
            **({"could_show": shows} if at_step else {})}
