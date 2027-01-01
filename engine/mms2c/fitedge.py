"""DESIGN_FIT_EDGE (off in the code; it stood at level 2 in the base from
12-23 to 12-24 03:10, when it was switched off until level 3 is measured): the freeform and pipe fits' limit (freeform.FIT_DEV, pipes.FIT_DEV, 0.01 mm at the default accuracy) in proportion to
the fitted region's own facet edge.

A freeform fit refines its knots down to the spacing of the corners and stops at the first level within FIT_DEV, so what a
fit can follow is capped by the corners' spacing. What it reaches scales exactly with the mesh: ring_cut, a generated ring,
and its exact copy at half size reach 0.016 and 0.018 of their median facet edge, while a fixed 0.01 is 0.021 edges at
full size and 0.043 at half size, so the copy's fits pass with twice the room (read-only measurements on the known shapes, ring_cut and the guards). With the switch the limit is today's
FIT_DEV times the region's median facet edge over EDGE0, the edge at which it is today's (the guards' typical median edge),
so a copy at any scale makes the same fit decisions and a typical part makes today's.

The edge is the fitted region's own (its triangles' median edge), not the part's: a fine fillet and coarse walls on one part
are each judged by their own facets. The file's own limit (precision.limit on our flats, E) is a floor, for a file coarser
than its facets (a print rounded to a grid wider than the edges); on the parts measured it never binds (fits reach 50 E on
CAD files and far more on generated ones).

Only the fits' own tests take it (the acceptance test of freeform.fit and pipes.fit, and in freeform the outline samples'
weights and the hug test, which read FIT_DEV as the same scale); FIT_DEV's other readers check finished features and are
unchanged. The share stays today's: whether a tighter share would tell a true freeform surface from a forced one is a
separate question, judged by corners.

A fit region's own edge is often far finer than the part's: on test part 2 (part median 0.373) 59 of its 70 fit
regions, the fillets the pipes follow, have region edges of 0.10 to 0.20, so level 1 holds them 2.0 to 3.9 times tighter than
today (median 2.9).

Three levels (12-23 16:27, so one can be taken without the other; the third 12-24 01:25):
  DESIGN_FIT_EDGE=1  the fits' limits alone, as above;
  DESIGN_FIT_EDGE=2  also the fits' own lengths in model units on the same yardstick (the region's edge over EDGE0, without
                     the floor): freeform MIN_SPAN, MARGIN_MM, BULGE_MM and pipes MIN_SPAN, MARGIN_MM. Replayed on ring_cut's
                     979 fit regions scaled by 1/2 and 2, level 1 decides 911 and 913 of them as at full size, and the limits
                     with these five scaled with the size decide all 979 alike, each deviation exactly in proportion
. Pipes' literal 0.05 in its _order call
                     stays: it made no difference there.
  DESIGN_FIT_EDGE=3  as 2, but it may only tighten: no limit and no length goes past today's. On a part with coarse facets levels 1
                     and 2 loosen: on one part whose freeform patches have edges of 0.54 to 6.2, every one was judged 1.3 to 15.5
                     times looser than today, freeform faces went from 64 to 83 and five designed planes were lost to freeform.
                     The price: a copy scaled up past EDGE0 no longer makes the same decisions; below EDGE0 it does.

DESIGN_FIT_EDGE_SHARE (12-23 17:41; read only with the switch on): the limit's share of the region's edge at the
default accuracy, in place of today's 0.025 (FIT_DEV's 0.01 mm at EDGE0). The measured reach is 2e-5 to 1e-4 edges on true
smooth areas and 0.01 to 0.02 on forced ones, so a tighter share may tell the two apart; the
arms at 0.005 and 0.001 ask whether it does without shredding. Anything not a number between 0 and 1 leaves today's share."""
import os

import numpy as np

LEVEL = {"1": 1, "2": 2, "3": 3}.get(os.environ.get("DESIGN_FIT_EDGE", ""), 0)   # (off by default)
SWITCH = LEVEL >= 1     # level 1: the fits' limits follow the region's edge
LENGTHS = LEVEL >= 2    # level 2: their own lengths too
TIGHTEN_ONLY = LEVEL >= 3    # level 3: neither goes past today's
EDGE0 = 0.4   # mm: the facet edge at which the fits' limits are today's (the guards' typical median edge, 12-23)
SHARE0 = 0.01 / EDGE0   # facet edges: today's share, FIT_DEV at the default accuracy (0.01 mm) over EDGE0


def _share():
    """DESIGN_FIT_EDGE_SHARE as a share of an edge, or SHARE0 when unset or not a number between 0 and 1."""
    try:
        s = float(os.environ.get("DESIGN_FIT_EDGE_SHARE", ""))
    except ValueError:
        return SHARE0
    return s if 0.0 < s < 1.0 else SHARE0


SHARE = _share()   # facet edges: the limit's share of the region's edge at the default accuracy (with the switch only)


def limit_e_or_scatter(mesh):
    """E, 4 floors, or the flats' scatter (precision.limit_e_or_scatter on our flats), read once per mesh."""
    E = mesh.__dict__.get("_fit_edge_E")
    if E is None:
        p = mesh.__dict__.get("precision")
        if p is None:
            from mmm import precision
            p = precision.of_mesh(mesh.pts, mesh.tris, list(mesh.ftris), name="our mesh")
        E = float(p.limit_e_or_scatter())
        mesh.__dict__["_fit_edge_E"] = E
    return E


def region_edge(mesh, T):
    """The median edge of the triangles T (vertex ids): each triangle's three edges, a shared edge counted once per
    triangle."""
    T = np.asarray(T)
    e = np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]
    P = np.asarray(mesh.pts)
    return float(np.median(np.linalg.norm(P[e[:, 0]] - P[e[:, 1]], axis=1)))


def limit(mesh, T, today):
    """The fit's limit for the triangles T (vertex ids) of the region being fitted: today's without the switch; with it,
    today's times the region's median edge over EDGE0, no less than the file's own limit. SHARE other than SHARE0 scales it
    (today's FIT_DEV carries the accuracy, so the share holds at the default accuracy and scales with it). At level 3 never past
    today's, the file's own limit included."""
    if not SWITCH:
        return today
    lim = max(today * (SHARE / SHARE0) * region_edge(mesh, T) / EDGE0, limit_e_or_scatter(mesh))
    return min(lim, today) if TIGHTEN_ONLY else lim


def lengths(mesh, T):
    """The factor on the fits' own lengths in model units for the region T: 1 below level 2; at level 2 the region's median
    edge over EDGE0 (no floor: a length has none of the file's precision in it), at level 3 no more than 1."""
    if not LENGTHS:
        return 1.0
    k = region_edge(mesh, T) / EDGE0
    return min(k, 1.0) if TIGHTEN_ONLY else k
