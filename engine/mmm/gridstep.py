# Modified 2026-12-28 (with DESIGN_STEP_STANDS=1, standing on): a step that its values don't hold to within the number
# format's own noise is none (part 2 of the rule).
# Modified 2026-12-28 (with DESIGN_EXACT_FLATS=1, standing on): no step loosens the limit of a part no corner of which could
# stand off a surface (part 6 of the rule; exactflats.py).
# Modified 2026-12-26 (with MM_S2C_KEPT_CHECK set, off in use): a reading kept is
# worked out afresh on every hit and compared (keptcheck.py). Unset, nothing changes.
# gridstep.py: new 2026-12-25. Used only with
# DESIGN_GRID_STEP=1 (standing on): mmm/precision.py asks it, and nothing else does.
"""The step a file's corner values were rounded to, whatever the step is.

A CAD program or a slicer writes corners on a grid of its own: thousandths of a millimetre, thousandths of an inch,
0.002, or a float32 step from where the part once lay. Moving or scaling the part afterwards keeps the grid and only
shifts or stretches it, so a list of steps to try (powers of ten and of two) misses most of them, and the file then
reads as precise as its number format, hundreds of times too fine. So no step is named here. The rule (measured on
3,848 meshes and 640 files of known step):

1. The coarsest step that holds EVERY value of x, y and z to within NEAR of a step, each axis with a shift of its own.
   One step for the three axes: a writer rounds them alike, while a design's regular heights sit on one axis only.
2. It counts only if it holds well: within HOLDS of a step, on WRITER_MIN values or more, chance ruled out (TAIL).
   The coarsest near fit must itself hold: a regular design has a ladder of near fits, and its finer rungs are chance.
   (DESIGN_STEP_STANDS) And the values must hold it to within the number format's noise: once rounded, a value is off its multiple by
   that alone, and by more of it where the mesh was dragged about or lay far out before (up to 123 spacings, 20,000 units away). Two small parts far apart, or thin wires in
   rows, stand within a few hundredths of some large step, which is 6,000 spacings and more. Where the coarsest near fit fails so, a finer one that holds is taken.
3. It is the file's rounding if the part spans STEPS_MIN steps, or if its corners off the axis-aligned flats hold
   WRITER_MIN different values: a designer types a few, a rounded curve gives hundreds.
4. A part lying EXACTLY on a step (to its number format) that fails 3 was drawn on round numbers. It has no grid, and
   states its corners as closely as the format does.
5. Otherwise nothing is read here, and the engine's older reading stands; so it does where it is the coarser one.
6. (DESIGN_EXACT_FLATS) Whichever print would loosen the limit, one step or digits: where every value lies exactly on it and no corner
   of the part could stand off a surface (exactflats.py), the part states its corners as closely as the format does, as in 4.

Finding the step without a list: differences of values near each other are multiples of the step too, and only need a
short Fourier transform. Its peaks are sharpened on differences ever farther apart, then checked on all values."""
import hashlib
import math
import os

import numpy as np

from . import keptcheck

NEAR = 0.25            # of a step: the worst value of a near fit. Past it a fit says little: chance alone gives 0.25 to 0.5
HOLDS = 0.04           # of a step: the worst value of a fit that counts. PICKED in a gap: real files reach 0.025, and the first
#                        false fit that no other part of the rule refuses is at 0.11 ("What the 0.04 decides")
TAIL = -9.0            # log10 of the odds under which chance is ruled out (precision.TAIL)
STEPS_MIN = 1000       # steps across the part (precision.SHIFT_MIN_STEPS, the same gap)
FINEST = 4             # float32 spacings at the axis's largest value: no finer step is looked for (precision._grid's limit)
REACH = 4096           # finest steps: how far apart the values of the first look's differences are, at most
BAND = 64              # steps are looked for in bands this wide, so that at least REACH / BAND of them fit in a look
FITS = 8               # a step must fit this often into the axis: under it a "step" is a dimension of the part
PEAK = 0.35            # height of a Fourier peak worth sharpening (1: every difference a multiple of the step)
PEAKS_MOST = 12        # peaks sharpened in one band, at most (a cost bound)
PAIRS = 20000          # differences of the first look, about (a cost bound)
EXACT_FLATS = os.environ.get("DESIGN_EXACT_FLATS") == "1"      # (2026-12-28, standing on) see part 6
LOOSER = 4.0           # number format spacings: a limit within so many isn't worth asking about
STEP_STANDS = os.environ.get("DESIGN_STEP_STANDS") == "1"      # (2026-12-28, standing on) see part 2
FINER = (2, 4, 5, 10, 20, 40, 50, 100)      # how many times a step that holds every value may fit into the one that loosens the limit (_held)
NOISE = 500.0          # number format spacings, or half steps of a text's print: how far a value may stand off its multiple. PICKED in a gap: on 118 files whose step is true the
#                        worst is 1.0; on 184 made ones moved about since, 123; on false steps 6,000 and more
KEPT = 64              # readings kept by the digest of their mesh (each is a few numbers; one mesh is asked many times)

_kept = {}


def _worst(u, g):
    """(how far the worst of these values is off a grid of step g, at the shift that suits them best; that shift)."""
    r = np.sort(np.mod(u, g))
    d = np.r_[np.diff(r), r[0] + g - r[-1]]
    k = int(np.argmax(d))
    w = (g - d[k]) / 2
    return float(w), float(np.mod(r[(k + 1) % len(r)] + w, g))


def _pairs(u, reach, most=PAIRS):
    """Differences of the sorted values u at most reach apart, about `most` of them."""
    out, n, lag = [], 0, 1
    while lag < len(u) and n < most:
        d = u[lag:] - u[:-lag]
        d = d[d <= reach]
        if not len(d):
            break
        out.append(d)
        n += len(d)
        lag += 1
    return np.concatenate(out) if out else np.zeros(0)


def _look(u, span, lo):
    """(reach, differences, frequencies worth sharpening) for steps from lo to BAND x lo."""
    reach = min(REACH * lo, span)
    d = _pairs(u, reach)
    while len(d) < 60 and reach < span:         # (few values: look farther)
        reach = min(4 * reach, span)
        d = _pairs(u, reach)
    if len(d) < 8:
        return reach, d, []
    N = int(2 ** np.ceil(np.log2(16 * reach / lo)))
    if N > 2 ** 22:
        return reach, d, []
    h = 2 * reach / N
    R = np.abs(np.fft.rfft(np.bincount(np.round(d / h).astype(np.int64), minlength=N))) / len(d)
    k = np.arange(max(1, int(2 * reach / (lo * BAND)) - 1), min(len(R) - 1, int(2 * reach / lo) + 2))
    top = (R[k] >= max(PEAK, 3 / len(d) ** 0.5)) & (R[k] >= R[k - 1]) & (R[k] >= R[k + 1])
    return reach, d, k[top][:PEAKS_MOST] / (2 * reach)


def _sharpen(u, span, f, far, d):
    """The frequency f (one over the step) made exact: by the phase of the differences, ever farther apart, so that it
    never slips a whole turn, then of the values themselves."""
    n = len(u)
    while True:
        for _ in range(3):
            e = np.angle(np.exp(2j * np.pi * f * d))
            f -= float((e * d).sum() / (d * d).sum() / (2 * np.pi))
        if far >= span:
            break
        far = min(4 * far, span)
        if far < span:
            j = np.searchsorted(u, u + far, side="right") - 1
            d = np.r_[_pairs(u, far, 4000), (u[j] - u)[j > np.arange(n)]]
        else:
            d = np.r_[u - u[0], u[-1] - u]
        d = d[d > 0]
    c = u - u.mean()
    for _ in range(3):
        z = np.exp(2j * np.pi * f * u)
        f -= float((np.angle(z * np.conj(z.mean())) * c).sum() / (c * c).sum() / (2 * np.pi))
    return f


def axis_steps(x):
    """Every step found that holds all of one axis's values to within NEAR of a step."""
    u = np.unique(np.asarray(x, float))
    if len(u) < FITS or not np.isfinite(u).all():
        return []
    lo = FINEST * float(np.spacing(np.float32(np.abs(u).max())))
    u = u - u[0]
    span = float(u[-1])
    got = []
    while lo < span / 16:
        reach, d, freqs = _look(u, span, lo)
        for f in freqs:
            f = _sharpen(u, span, float(f), reach, d)
            if not (np.isfinite(f) and f * span >= FITS):       # (it drifted to a step the part doesn't hold)
                continue
            if _worst(u, 1 / f)[0] * f <= NEAR and not any(abs(f / g - 1) < 1e-6 for g in got):
                got.append(f)
        lo *= BAND
    return [1 / f for f in got]


def one_step(V, U=None, good=None):
    """The coarsest step holding every value of all three axes to within NEAR of a step (part 1 of the rule), as
    {step, scatter (of a step), n (values that tell), odds (log10), across (steps)}, or None. U: each axis's different values,
    where they are known already. good: (DESIGN_STEP_STANDS) the coarsest for which this is true."""
    U = U or [np.unique(V[:, k]) for k in range(3)]
    sp = max(float(np.spacing(np.float32(np.abs(u).max()))) for u in U)
    for g in sorted({s for u in U for s in axis_steps(u)}, reverse=True):
        w = max(_worst(u, g)[0] if len(u) > 1 else 0.0 for u in U) / g
        if w > NEAR:
            continue
        n = sum(len(u) - 1 for u in U)
        tried = math.log10(max(len(u) for u in U) * max(float(np.ptp(u)) for u in U) / sp)
        got = {"step": g, "scatter": w, "n": n, "odds": n * math.log10(max(2 * w, sp / g, 1e-12)) + tried,
               "across": max(float(np.ptp(u)) for u in U) / g}
        if good is None or good(got):
            return got
    return None


def _power_of_two(V):
    """The coarsest power of two that every value is an exact multiple of, or None."""
    a = np.unique(np.abs(V))
    a = a[a > 0]
    if not len(a):
        return None
    top = math.floor(math.log2(a.max()))
    for k in range(top, top - 26, -1):
        if (np.mod(a, 2.0 ** k) == 0).all():
            return 2.0 ** k
    return None


def off_the_flats(V, F):
    """How many different values the corners of triangles that aren't axis-aligned flats hold, over the three axes."""
    T = V[F]
    flat = ((T[:, 0] == T[:, 1]) & (T[:, 1] == T[:, 2])).any(axis=1)
    c = np.unique(F[~flat])
    return sum(len(np.unique(V[c, k])) for k in range(3)) if len(c) else 0


def _held(V, s, sp):
    """(DESIGN_EXACT_FLATS) The print that loosens a limit by the step s, where every value lies exactly on it (roundings: a print's ways of writing): one
    step, or digits that step by s at some size of number. A text of 1,019 and 12.5 reads as four digits, and was held to a whole unit. Or the finer step that holds them
    all, where some don't lie on s: the older reading takes a step that three quarters of the values hold. Returned with how many times it fits into s. None: neither."""
    from . import roundings as N
    if (np.abs(V - np.round(V / s) * s) <= sp).all():
        return ("s", s), 1.0
    a = np.unique(np.abs(V))
    a = a[a > sp]
    least = round(math.log10(s))
    fine = np.spacing(a.astype(np.float32)).astype(np.float64)
    for d in np.unique(N.decade(a)).tolist() if abs(10.0 ** least / s - 1) < 1e-6 else ():        # (the fewest digits first)
        at = N.step(("e", d - least), a)
        if d >= least and (np.abs(a - np.round(a / at) * at) <= fine).all():
            return ("e", d - least), 1.0
    for k in FINER:
        if s / k > LOOSER * sp and (np.abs(V - np.round(V / s * k) * s / k) <= sp).all():
            return ("s", s / k), float(k)
    return None


def read(V, F, writer=None):
    """The reading of one written object (a file, an object of a 3MF in its own numbers) or of one body, by the rule: a
    dict of plain data, or None where nothing is read (part 5). writer: how its values were written (precision.
    read_writer), for the engine's older reading, which it is weighed against. V: corners; F: triangles.
    {"step": the step, or None for a part drawn on round numbers; "drawn": whether it is one; "sp": the number format's
    spacing at its largest value; and the figures it rests on}"""
    from . import precision as P
    V, F = np.asarray(V, dtype=np.float64), np.asarray(F, dtype=np.int64)
    if not len(F):
        return None
    used, F = np.unique(F, return_inverse=True)     # (a body's own corners: a plate's other bodies stand in V too)
    V, F = np.ascontiguousarray(V[used]), F.reshape(-1, 3)
    if not np.isfinite(V).all():
        return None
    key = hashlib.sha1(V.tobytes() + F.tobytes()).digest() + repr(writer).encode()
    if key not in _kept:
        while len(_kept) >= KEPT:
            _kept.pop(next(iter(_kept)))
        _kept[key] = _read(V, F, writer, P)
    elif keptcheck.ON:
        keptcheck.same("grid step readings", _kept[key], _read(V, F, writer, P))
    got = _kept[key]
    return dict(got) if got else None


def _read(V, F, writer, P):
    top = float(np.abs(V).max())
    if top == 0.0:
        return None
    U = [np.unique(V[:, k]) for k in range(3)]
    size, sp, half = max(float(np.ptp(u)) for u in U), float(np.spacing(np.float32(top))), math.sqrt(3) / 2
    holds = lambda q: q["scatter"] <= HOLDS and q["odds"] <= TAIL and q["n"] >= P.WRITER_MIN
    g = one_step(V, U)
    if g and not holds(g):
        g = None
    if g and STEP_STANDS:
        writer = writer if writer is not None else P.read_writer(V)
        noise = NOISE * max(sp, writer.u(top))
        if g["scatter"] * g["step"] > noise:
            g = one_step(V, U, lambda q: holds(q) and q["scatter"] * q["step"] <= noise)
    # (parts 3 and 4 ask costlier questions, and most big meshes need neither: a part drawn on a step that fits under STEPS_MIN
    # times into it has at most that many places on an axis, each written as at most three neighbouring numbers. On a mesh of
    # 5 million triangles this leaves 3 seconds of 35)
    if g is None and max(len(u) for u in U) > 3 * (STEPS_MIN + 1):
        return None
    if writer is None:
        writer = P.read_writer(V)
    older = P.of_mesh(V, F, [], writer=writer)
    b = older.floor()
    told = off_the_flats(V, F)
    # (part 4) every value exactly on a step that fits under STEPS_MIN times into the part, and too few to show a writer:
    # the step just found, a power of two, or the one the older reading names (a text file's last decimal)
    said = older.grid or b / half
    exact = [s for s in (g["step"] if g and g["scatter"] * g["step"] <= sp else None, _power_of_two(V),
                         said if (np.abs(V - np.round(V / said) * said) <= sp).all() else None)
             if s and size / s < STEPS_MIN]
    if exact and told < P.WRITER_MIN:
        return {"step": None, "drawn": True, "sp": sp, "told": told,
                "why": f"drawn on round numbers ({max(exact):.6g}): no grid"}
    got = None
    if g is not None and (g["across"] >= STEPS_MIN or told >= P.WRITER_MIN) and b <= half * g["step"] * 1.0001:
        got = {"step": float(g["step"]), "drawn": False, "sp": sp, "told": told, "scatter": float(g["scatter"]),
               "across": float(g["across"]),
               "why": f"every value on one step of {g['step']:.6g}, to within {g['scatter']:.3f} of it, {g['across']:.0f} steps across"}
    if EXACT_FLATS:
        flats = _exact_flats(V, F, U, got["step"] if got else None, b / half, sp)
        if flats is not None:
            return {"step": None, "drawn": True, "sp": sp, "told": told, "why": flats}
    return got


def _exact_flats(V, F, U, step, older, sp):
    """(DESIGN_EXACT_FLATS) Why this part keeps its number format's limit, or None where it doesn't. step: the step read here that would loosen it, or None;
    older: the one the older reading names."""
    from . import exactflats
    if step is not None:
        # (the values as they were rounded, before the mesh was moved)
        X = V - np.array([_worst(u, step)[1] if len(u) > 1 else float(u[0]) for u in U])
        W = np.round(X / step) * step
        form = (("s", step), 1.0) if step > LOOSER * sp and (np.abs(X - W) <= sp).all() else None
    else:
        W, form = V, _held(V, older, sp) if older * math.sqrt(3) / 2 > LOOSER * sp else None
    if form is None:
        return None
    # (a file's triangles come with corners of their own: joined here, or no two would have an edge in common)
    W, i = np.unique(W, axis=0, return_inverse=True)
    if exactflats.could_stand_off(W, i.ravel()[F], *form) is not None:
        return None
    return f"flats only, each through its corners exactly: a rounding to {step or older:.6g} has nothing to loosen here"


def placed(r, unit, M):
    """The reading r of an object carried to where it is placed, as precision.placed carries a writer: times the unit and
    the largest stretch of the placement's 3 x 3 part."""
    if r is None:
        return None
    k = float(np.linalg.svd(np.asarray(M, dtype=float)[:3, :3] * float(unit), compute_uv=False)[0])
    return dict(r, step=r["step"] * k if r["step"] else None, sp=r["sp"] * k)


def same(rs):
    """The one reading that several objects share, or None where any has none or they differ."""
    rs = list(rs)
    if not rs or any(r is None for r in rs):
        return None
    a = rs[0]
    if any(r["drawn"] != a["drawn"] or (not a["drawn"] and abs(r["step"] / a["step"] - 1) > 1e-6) for r in rs[1:]):
        return None
    return dict(a, sp=max(r["sp"] for r in rs))
