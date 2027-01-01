# identify/fitted.py: new 2026-12-15
# . Report-only: it is booked after the features (booking.fitted, route.Tray.later) and only
# ever rules "remeshed" out; nothing in the engine routes on it.
"""Do a body's corners lie on the engine's own exact fits? The origin reading after the features.

An exporter puts every corner on the designer's surface, so on the engine's fit of that surface (a cylinder, cone, sphere
or torus the features found) to within the file's rounding, however coarse the mesh: a coarse primary has too few corners in
gently turning areas for the booking-time reader (origin.read_mesh) to say anything, but every one of them is on its fit.
A remesh that moves corners leaves most of them off. So when most of the body's fitted corners lie on their fits, the
corners are the designer's and "remeshed" is ruled out.

The other direction says nothing, and is never used: corners off a fit may be the fit's own looseness (a tolerance fit on
a fine part, not the designer's surface: on 4 primaries the booking reader reads right, every feature's corners stood
10^3 to 10^5 roundings off), so "off" never rules anything in or out. Nor does one feature on its fit: a remesher that
collapses along a cylinder's or cone's rulings keeps its corners on that surface (22 such features in corner-moving
remeshes), and a partial decimation keeps whole patches of the source's corners (a sphere half collapsed: 42% of its fitted
corners). Operations that keep the source's corners (round trips, merges, planar decimation, un-subdivision) are ruled out
too, rightly for routing: those corners are the designer's.

The figures, each derived or shown not to matter (166 files of known origin):
 - ON_R, the on-surface line, is the reader's own (origin.ON_R, 4 roundings): a designer corner is off its surface by its
   own rounding (at most 1 r) plus the fit's error, which over a feature's many corners is below that. Corners of coarse
   primaries stand 0.06 to 0.35 r off their fits (median); primaries' fits that hold 95% of their corners stand 1.66 r off at most. See SWEEP.
 - MIN_N, the corners a feature needs to count, is the reader's interval floor (origin.MIN_N): below it the off share's
   interval is too wide to hold.
 - MAJORITY: the share of the body's fitted corners (pooled over its fits of MIN_N corners) that are on their fits, its 95%
   Wilson interval wholly above MAJORITY. Set by the gap and the cost of the two errors (12-15): a remesh
   wrongly ruled out goes down the primary path with no allowance beyond the file's precision, while a primary not ruled
   out only stays undecided, so the line sits on the strict side of the highest corner-moving remesh (see SWEEP). (A fit is not judged alone: with no corner off, a fit's own interval clears even
   a 5% off line only from about 74 corners, more than a coarse export's fits hold.)
SWEEP (166 files, 225 bodies; each figure moved alone; bodies ruled out among
coarse primaries / other primaries / remeshes that move corners / remeshes that keep them):
 - at MAJORITY 0.5: 27 of 44 / 52 of 71 / 1 of 36 / 14 of 15. The one remesh is a QEC remesh of a filleted box (58% of
   its fitted corners on, interval 0.55-0.61): QEC slides corners along the fillets' rulings and keeps them on.
 - the on-share by truth (bodies with a fit of MIN_N corners): primaries cluster at 1 (coarse exports:
   10th percentile 0.96; others: median and upper quartile 1). Primaries short of 0.9 have most of their corners in
   loose fits (median 86%): the fit's looseness, not the mesh. Corner-moving remeshes: median 0.008, 90th percentile
   0.38, highest 0.58 and 0.52 (QEC on filleted boxes), then 0.41 (a sphere half collapsed).
 - bodies ruled out at 0.5 / 0.6 / 0.7 / 0.8 / 0.9: coarse primaries 27 / 27 / 27 / 26 / 26; other primaries 52 / 51 /
   50 / 47 / 44; corner-moving remeshes 1 / 0 / 0 / 0 / 0. Pooling only the tight fits (median within ON_R) would rule
   out 5 corner-moving remeshes (fits riding the rulings), so the pooled share is the statistic.
 - ON_R does not matter: 1 r to 8 r move at most 3 primaries and no remesh (16 r: one remesh more). Derived, shared.
 - MIN_N moves only how many bodies are read: 20 reads 4 more coarse primaries and 10 reads 5 more, with no remesh more;
   100 halves the coarse primaries read. The reader's floor is kept: derived, shared.
 - MAJORITY: 0.6 is the first line above every corner-moving remesh's interval. Above it each step loses primaries
   and gains no safety on this set (real-world guards sit at 0.69 to 0.94: 0.7 loses one, 0.9 most). 0.4 and 0.25 rule
   out 1 and 2 remeshes more."""
import numpy as np

from . import origin as O

ON_R = O.ON_R            # roundings: a corner within this of its fit is on it (the reader's own line)
MIN_N = O.MIN_N          # corners a feature needs to count (the reader's interval floor)
MAJORITY = 0.6           # share of the body's fitted corners on their fits the 95% interval must lie above (set by the gap; see SWEEP)
KINDS = ("cylinder", "cone", "sphere", "torus")     # the exact surfaces a corner can be measured against


def measure(V, groups):
    """Per feature: (kind, corners, corners on). V: the body's corners; groups: [(model, corner indices)] for the
    features with an exact surface (model.kind in KINDS)."""
    r, fmt = O.rounding(np.asarray(V, float))
    out = []
    for model, c in groups:
        c = np.asarray(c, dtype=np.int64)
        if not len(c):
            continue
        d = np.abs(np.asarray(model.signed(V[c]), float)) / np.maximum(r[c], 1e-300)
        out.append((str(model.kind), int(len(c)), int((d <= ON_R).sum()), float(np.median(d))))
    return out, fmt


def verdict(feats, min_n=MIN_N, majority=MAJORITY):
    """(ruled_out, because, counts) from measure()'s rows (kind, corners, corners on, median)."""
    from mms2c import route as R
    counted = [f for f in feats if f[1] >= min_n]
    if not counted:
        return (), R.TOO_LITTLE, {"features": len(feats), "counted": 0}
    total, on = sum(f[1] for f in counted), sum(f[2] for f in counted)
    lo, hi = O.wilson(on, total)
    counts = {"features": len(feats), "counted": len(counted), "corners": total, "on": on, "share": on / total,
              "ci95": [lo, hi]}
    return (("remeshed",) if lo > majority else ()), "", counts


def read(V, groups):
    """The reading for one body: an undecided route.Reading that rules "remeshed" out when most fitted corners lie on
    their fits, else says nothing (and why: too little when no feature has MIN_N corners)."""
    from mms2c import route as R
    feats, fmt = measure(V, groups)
    ruled, because, counts = verdict(feats)
    data = dict(counts, format=fmt, on_r=ON_R, min_n=MIN_N, majority=MAJORITY,
                rows=[list(f) for f in feats])
    if because:
        ev = f"no exact fit has {MIN_N} corners to read ({len(feats)} fits)"
    elif ruled:
        ev = (f"{counts['on']} of {counts['corners']} fitted corners lie on their fits to the file's rounding "
              f"({counts['counted']} fits): the designer's corners")
    else:
        ev = (f"{counts['on']} of {counts['corners']} fitted corners on their fits ({counts['counted']} fits): "
              f"says nothing (a fit may be loose)")
    return R.Reading(R.UNDECIDED, ev, None, data, ruled, because)


def groups_of(mesh, features):
    """[(model, corner indices)] for the features with an exact surface, from convert.prepare's mesh and features."""
    T = np.asarray(mesh.tris)
    out = []
    for f in features:
        m = f.model
        if getattr(m, "kind", None) not in KINDS or not hasattr(m, "signed"):
            continue
        fac = np.asarray(f.facets, dtype=np.int64)
        if not len(fac):
            continue
        tri = np.concatenate([np.asarray(mesh.ftris[fc], dtype=np.int64) for fc in fac])
        out.append((m, np.unique(T[tri].ravel())))
    return out
