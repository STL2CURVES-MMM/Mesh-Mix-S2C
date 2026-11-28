"""Stated lines and arcs of a sketch outline (2026-11-13). Written by probes/patch_stated81.py from
probes/outline_fit.py: change that, not this file. A line or an arc is STATED where it fits the outline's points
within QUIET of the mesh's exact limit and is left by a jump of JUMP limits when the next point is added, or ends
with the outline. Measured on 57 designers' parts (probes/arc_jump.py): designers' arcs fit at 0.045 of the limit
and are left by 458 limits; arcs that only approximate a free curve fill 0.81 and are left by 1.2. Part of the
merged engine's design-intent prototype (AGPL-3.0).
Modified 2026-11-23 (efficiency group B): overlay is split into stated_pieces' two searches and lay, the same output.
Modified 2026-11-23 (profile surfaces; with DESIGN_SKETCH_GROW=1): stated_pieces finds a stretch's end by a search in growing
steps (grow_last), asking the same fit at each end it tries."""
import os

import numpy as np

QUIET = 0.25                        # a stated line or arc fits within this share of the tolerance
JUMP = 10.0                         # and is left by a misfit of this many tolerances with the next point added
GROW = os.environ.get("DESIGN_SKETCH_GROW", "0")   # "1": a stretch's end found in growing steps (grow_last); "check": both ways, today's kept, differences counted (cad.py)


def grow_last(ok, lo, hi_max):
    """The last end j in lo..hi_max of a stretch that still passes, ok(lo) being true, by steps doubling from lo and then
    halving back (third efficiency review, finding 1: the sketch's stretches grew one point at a time and fitted the
    whole stretch again at each, quadratic in its length). It asks the same fit at each end it tries, so its answer is
    the one-at-a-time loop's wherever a stretch that fails keeps failing as points are added: usual, not guaranteed,
    and counted in the check mode (DESIGN_SKETCH_GROW=check)."""
    step = 1
    while True:
        j = min(lo + step, hi_max)
        if j <= lo:
            return lo
        if ok(j):
            lo = j
            step *= 2
        else:
            hi = j
            break
    while hi - lo > 1:
        m = (lo + hi) // 2
        if ok(m):
            lo = m
        else:
            hi = m
    return lo


def line_fit(Q):
    c = Q - Q.mean(0)
    return float(np.abs(c @ np.linalg.svd(c, full_matrices=False)[2][1]).max())


def arc_fit(Q):
    """Worst misfit of one circle through Q, turning one way and less than a full turn (inf otherwise)."""
    A = np.c_[2 * Q, np.ones(len(Q))]
    sol = np.linalg.lstsq(A, (Q * Q).sum(1), rcond=None)[0]
    c = sol[:2]
    r2 = sol[2] + c @ c
    if r2 <= 0:
        return np.inf
    r = np.sqrt(r2)
    a = np.unwrap(np.arctan2(Q[:, 1] - c[1], Q[:, 0] - c[0]))
    da = np.diff(a)
    if abs(a[-1] - a[0]) >= 2 * np.pi or not ((da >= -1e-9).all() or (da <= 1e-9).all()):
        return np.inf
    return float(np.abs(np.linalg.norm(Q - c, axis=1) - r).max())


def stated_pieces(P, fit, least, tau, grow=None):
    """The longest stretches one line (or circle) passes within tau that are STATED: the fit is quiet (its worst
    misfit under QUIET * tau, the level of the mesh's noise) and each end is a jump (with the next point added the
    misfit is over JUMP * tau) or the outline's end. Measured on 58 parts (arc_jump.py): on designers' arcs the
    longest arc's own misfit is 0.05 of the limit at the median and the next point's 458; on designers' free curves
    0.81 and 1.24. A piece that fills its tolerance and is left gradually only approximates a curve."""
    n = len(P)
    out = []
    i = 0
    while i + least <= n:
        if fit(P[i:i + least]) > tau:
            i += 1
            continue
        j = i + least - 1
        if (GROW == "1") if grow is None else grow:
            j = grow_last(lambda q: fit(P[i:q + 1]) <= tau, j, n - 1)
        else:
            while j + 1 < n and fit(P[i:j + 2]) <= tau:
                j += 1
        quiet = fit(P[i:j + 1]) <= QUIET * tau
        right = j + 1 >= n or fit(P[i:j + 2]) >= JUMP * tau
        left = i == 0 or fit(P[i - 1:j + 1]) >= JUMP * tau
        if quiet and left and right:
            out.append((i, j))
        i = j
    return out


def overlay(P, kind, lim):
    """The chords' kinds (0 curve, 1 arc, 2 line) with every stated arc and line laid over them."""
    P = np.asarray(P, dtype=float)
    return lay(kind, stated_pieces(P, arc_fit, 5, lim), stated_pieces(P, line_fit, 3, lim))


def lay(kind, arcs, lines):
    """overlay's second half: the stated arcs, then the stated lines (stated_pieces' answers, which read only the
    outline's points and so can be worked out ahead in a worker process: cad.py _sketch_first, EFF_SKETCH_AHEAD)
    laid over the chords' kinds."""
    k = np.asarray(kind).copy()
    n_arc = n_line = 0
    for i0, j0 in arcs:
        n_arc += int((k[i0:j0] != 1).sum())
        k[i0:j0] = 1
    for i0, j0 in lines:
        n_line += int((k[i0:j0] != 2).sum())
        k[i0:j0] = 2
    return k, n_arc, n_line
