"""A found thread's own surfaces, kept closed to the steps made for ordinary faces (DESIGN_THREAD_KEPT=1, off by default; 2026-12-29).

The thread pass reads one motion on all of a thread's triangles and hands over a few surfaces: the flanks, and a crest and a root band
as cylinders. Each of them rests on that whole reading, not on its own corners alone. The steps after it don't know that: the stated rule
opened a band whose corners stand a hundredth off the cylinder (threads.scad draws them so), the sketch step took strips out of it,
the border step moved its triangles about, and one bad spot replaced a whole flank. This module only says which surfaces are a
thread's own (own, own_regions); the steps ask it. Nothing else on a part is touched, and without a found thread nothing changes."""
import os

import numpy as np

KEPT = os.environ.get("DESIGN_THREAD_KEPT", "0") == "1"


def own(prim):
    """Whether a surface is one of a found thread's own: a crest or root band (merged._thread_flat marks it) or a flank."""
    model = getattr(prim, "model", None)
    # (a twisted bar passes for a thread too. Its surfaces, kept, stood 0.17 off, and the engine turned to smooth surfaces and crashed there:
    # placed.py marks what threadread.py doesn't confirm)
    if getattr(prim, "thread_unsure", False) or getattr(getattr(model, "thread", None), "unsure", False):
        return False
    return KEPT and (bool(getattr(prim, "thread_land", False)) or getattr(model, "kind", None) == "thread")


def own_regions(regions):
    """own() for each region, with one more False at the end, so that the label -1 (no region) reads as not a thread's."""
    return np.array([own(r.prim) for r in regions] + [False])


TIP_PASSES = 8        # times the borders are looked over: a tip of several triangles changes hands one row a time


def tidy_tips(seg):
    """The specks and crest triangles that a flank holds at the thread's cut ends, given to the surface they are part of. Returns their
    number.

    Where a thread is cut square, crest and end plane meet a flank at a few degrees. threads.scad overlaps its slabs, which leaves steps
    of a thousandth there, and the triangles of a step (specks shorter than the tolerance, and slivers that face as the crest does) passed
    for the flank's. The flank's outline then ran 0.03 past the corner where its three surfaces meet and had to turn back: it crossed
    itself, and for that one spot the whole flank became hundreds of patches (a made M10 x 1.5, both ends). A triangle changes hands only
    to a surface that holds all of it within the tolerance, and only where that surface faces its way better or it is a speck."""
    if not KEPT:
        return 0
    mine, lab, regs = own_regions(seg.regions), seg.label, seg.regions
    if not mine.any():
        return 0
    P = seg.V[seg.F]
    speck = np.linalg.norm(P - np.roll(P, 1, axis=1), axis=2).max(1) <= seg.tol
    middle = P.mean(1)

    def facing(r, f):
        return float(seg.fn[f] @ regs[r].prim.normal(middle[f][None])[0]) * regs[r].sense

    given = 0
    for _ in range(TIP_PASSES):
        beside = np.where(seg.nb >= 0, lab[np.maximum(seg.nb, 0)], -1)
        moves = []
        for f in np.nonzero(mine[lab] & ((beside >= 0) & (beside != lab[:, None]) & mine[beside]).any(1))[0]:
            for r in sorted({int(r) for r in beside[f] if r >= 0 and r != lab[f] and mine[r]}):
                if regs[r].prim.kind in ("cylinder", "cone") and regs[lab[f]].prim.kind == "freeform" \
                        and float(seg._gap(regs[r].prim, np.array([f]))[0]) <= seg.tol and (speck[f] or facing(r, f) > facing(int(lab[f]), f)):
                    moves.append((f, r))
                    break
        for f, r in moves:
            lab[f] = r
        given += len(moves)
        if not moves:
            break
    if given:
        seg._rebuild_regions()
        seg.report.log(f"{given} small triangle(s) at the edges of a thread's flanks went to the crest or root they are part of")
    return given


def off_as_read(seg, labels, regions, off, worst, allow):
    """Of the regions a check found straying from the mesh (`off`), those that are a found thread's own and stray no further than its
    reading does: the farthest point seen (`worst`, by region) lies within `allow` of how far its triangles, and those of
    the thread's faces beside it (a border lies on both), stand off the surfaces they were handed over with. The build is right there and a refit has nothing to mend: it replaced a flank by hundreds of
    patches, each with edges of its own to go wrong (a made M6 x 0.5 that goes three quarters round: 3 of 38 flanks strayed 0.0149 where 0.0129 was let through and the
    other 35 strayed as far, over a little less area; 79 faces became 738). A face that strays further went wrong in the build and is
    refitted as before."""
    if not KEPT:
        return set()
    mine, read, out = own_regions(regions), {}, set()

    def stands_off(r):
        if r not in read:
            read[r] = float(np.max(seg._gap(regions[r].prim, np.asarray(regions[r].faces, dtype=np.int64)), initial=0.0))
        return read[r]

    for r in off:
        if r < len(regions) and mine[r] and r in worst:
            beside = seg.nb[np.asarray(regions[r].faces, dtype=np.int64)]
            near = {r} | {int(q) for q in np.unique(labels[beside[beside >= 0]]) if mine[q]}
            if worst[r] <= max(map(stands_off, near)) + allow:
                out.add(r)
    return out
