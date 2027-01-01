# Modified 2026-12-28 (the same answers): the tails of chance come from mmm/tails.py, which doesn't load scipy.stats.
# flatstep.py: new 2026-12-27. Used only with
# DESIGN_FLAT_STEP=1 (standing on): mmm/precision.whole_grid asks it. Modified 2026-12-28: told's reach, for a print of digits,
# whose larger numbers step coarser; asked with it by precision.shown_rounding alone.
"""Whether a flat part's own walls tell that its corners were rounded to a step.

A part whose corners all stand on a decimal step was either rounded by the program that wrote it, or drawn on round
numbers. Corners inside curved surfaces tell the two apart (precision.whole_grid), and a flat part has none. Its walls
tell it too. Designs are full of walls square or parallel to each other. A part drawn on the step meets those relations
exactly. A part that was turned and then rounded misses them by a hair: rounding moves each corner by up to half a step a
coordinate, so a wall of width w turns by up to about step / w.

The number format's own noise is taken out first: the caller has found that every corner lies on the step, so each is put back
exactly on it. A near miss is then two walls square or parallel to within what the step allows (2 steps over the widths), but
not exactly (EXACT). Unrelated walls fall that near by chance, 2 a / pi for a
window a (two directions in a plane). The independent near misses are counted (the walls, less the groups they hang
together in, so one crooked wall counts once), and the reading holds where that many by chance (Poisson) is under TAIL. A
flat face whose triangles the rounding has bent apart counts the same way: nearly parallel, not exactly.

Measured on parts made for it. A plain rectangle holds two relations at most and is told
less often. Silence says nothing either way."""
import math

import numpy as np

MANY = 400          # wall directions compared, the widest first (a cost bound: their pairs are held in memory)
WINDOW = 0.05       # radians: walls so narrow that a step may turn them further say nothing
TAIL = 1e-3         # the chance under which luck is ruled out: a tenth of the 1 wrong answer in 100 a reading may give
EXACT = 1e-3        # steps a wall may be off by over its width and still count as exact: on the step itself only the arithmetic's last digits are
#                     left, some 1e-9 of a step, and a true miss is a good part of a step


def _distinct(n, w):
    """The numbers of the triangles that speak for one wall direction each: the widest of those that agree exactly."""
    keep = []
    for i in np.argsort(-w, kind="stable"):
        if len(keep) >= MANY:
            break
        if keep:
            k = np.array(keep)
            c = np.linalg.norm(np.cross(n[k], n[i]), axis=1)
            if (c <= EXACT * (1 / w[k] + 1 / w[i])).any():
                continue
        keep.append(int(i))
    return np.array(keep, dtype=np.int64)


def told(T, step, reach=1.0):
    """Whether these triangles' walls tell that the step their corners stand on is the file's rounding: {"told": bool,
    "walls": distinct wall directions off the axes, "near": independent near misses, "chance": of that many by luck}.
    T: triangles (n, 3, 3), every corner on a multiple of the step to within the number format. reach: how many of these steps the print's
    largest one is (a print of digits steps coarser the larger the number)"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from . import tails
    T = np.round(np.asarray(T, dtype=float) / step)         # (in steps: whole numbers)
    e = np.roll(T, -1, axis=1) - T
    a = np.cross(e[:, 0], e[:, 1])
    area = np.linalg.norm(a, axis=1)
    k = area > 0
    n = a[k] / area[k][:, None]
    w = area[k] / np.linalg.norm(e[k], axis=2).max(axis=1)      # (a triangle's height over its longest edge)
    # (a wall square to an axis stays so under any rounding, so it tells nothing)
    k = np.sort(np.abs(n), axis=1)[:, 1] > EXACT / w
    n, w = n[k], w[k]
    none = {"told": False, "walls": 0, "near": 0, "chance": 1.0}
    if not len(n):
        return none
    k = _distinct(n, w)
    n, w = n[k], w[k]
    m = len(k)
    W = 1 / w[:, None] + 1 / w[None]
    win = 2 * reach * W
    ask = np.triu(np.ones((m, m), bool), 1) & (win < WINDOW)
    near = np.zeros((m, m), bool)
    for v in (np.abs(n @ n.T), np.linalg.norm(np.cross(n[:, None], n[None]), axis=2)):      # (off square, off parallel)
        near |= ask & (v < win) & (v > EXACT * W)
    i, j = np.nonzero(near)
    groups = connected_components(coo_matrix((np.ones(len(i)), (i, j)), shape=(m, m)), directed=False)[0]
    r = m - groups
    chance = tails.poisson_sf(r - 1, float((4 * win[ask] / math.pi).sum())) if r else 1.0
    return {"told": chance < TAIL, "walls": m, "near": int(r), "chance": chance}
