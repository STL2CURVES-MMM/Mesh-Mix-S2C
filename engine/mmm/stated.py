# Modified 2026-12-30 (EFF_SHARE_JUDGE and EFF_SHARE_CELLS, standing on, speed only): verdicts and freeform cells are asked ahead in the worker processes (piecework.py).
# EFF_PROFILE_CELLS, standing on, speed only: which corners are one point of a surface's profile is found cell by cell, not from every pair of corners (_profile_points).
# Modified 2026-12-28 (EFF_PATCH_POOL, standing on, speed only): a freeform patch's seeds are tried by a function of their own (_seeds_of_patch),
# which the worker processes can run, a patch each (_patches_shared).
# Modified 2026-12-28 (with DESIGN_ROUNDED_TESTS, off): on a file shown to be rounded the limit is two of its floors
# (_tests), a solve picks its corners at that limit, a cylinder whose corners lean is its cone (_leaning), and nine in ten corners must lie within it (_nine_in_ten).
# Modified 2026-12-29 (with DESIGN_THREAD_KEPT=1, off by default): open_locked and final_pass leave a found thread's own surfaces alone (_simple; threadkept.py).
# Modified 2026-12-28 (with DESIGN_REFUTED_TO_FLATS=1, standing on): what final_pass refutes and is one or two exact flats, parted by creases no curve of
# this mesh makes and with nothing bending gently round them, goes back to those flats, not under a freeform patch (_as_flats).
# Modified 2026-12-26 (with MM_S2C_KEPT_CHECK set, off in use): a verdict kept (EFF_REJUDGE) is
# worked out afresh on every hit and compared (keptcheck.py). Unset, nothing changes.
# Modified 2026-12-15: applies() asks the body's tray (Segmenter.stated_past) in place of the
# import-time COARSE constant, which is gone; with the route off the switch decides as before.
# Modified 2026-11-26 (design intent, Freeform Face agent; with DESIGN_TWO_RING_RULE=1 or 2): a revolved surface whose corners lie on two rings round its axis is not determined by them; it joins a determined coaxial neighbour that holds them (1), or, with none, a sphere or torus claim becomes the cone or cylinder through its rings (2) (_two_ring_pass, final_pass).
# Modified 2026-11-26 (design intent, Freeform Face agent; with DESIGN_STATED_REGROW=1): open_locked offers the triangles it frees to the neighbouring tier 1 surfaces first, each taking only those whose corners lie on it within its own exact limit (_regrow).
# Modified 2026-11-26 (design intent, Freeform Face agent; with DESIGN_GIVE_REFUTED=1): the give-back's "stays open as freeform" test counts as freeform the neighbours R1 itself refutes, so a false feature taken by a surface the same test refuted is not given back (_give_back, _join_or_free).
# Modified 2026-11-25 (design intent, Freeform Face agent; with DESIGN_STATED_COARSE=1): applies() holds on a coarse mesh too (no deflection <= tol cutoff).
# Modified 2026-11-22 (efficiency group A; with EFF_SEED_STOP=1): patch_seeds stops at the first plane, cylinder or cone that holds a seed and states its profile, and sums the corner normals with numpy.
# Modified 2026-11-22 (efficiency group A; with EFF_REJUDGE=1): final_pass's second judge_all reuses the verdicts of regions whose surface and triangles didn't change.
"""Stated surfaces only (Freeform Face agent, design-intent work, 2026-11-21; DESIGN_STATED_ONLY=1).

On a clean CAD export the designer's own simple surfaces hold the mesh's corners to within the mesh's exact limit
(the TIER1 limit, the precision the file's coordinates were written to). A plane, cylinder, cone, sphere or torus
that holds its corners only to the ordinary tolerance is a fit to something else, most often a piece of a freeform
or profile face. Measured on 30 easy ABC parts against the designer's files (compare/design/freeform/NOTES.md,
"What tells a designer's simple face from an invented one"): of 1,171 simple faces of candidate 120, the median
corner of every over-determined true face lies within 0.374 limits (99%) once its surface is solved again on its own
corners, and of the wrong or invented ones 95% lie beyond 1.15 limits.

R1  a simple surface with at least SPARE corners over its freedoms is solved again on its own corners (as the tier
    claim solves: refitted on the corners within a threshold shrinking from twice the tolerance to the limit); if
    its median corner then lies within STATED_LIM limits it stays (with the corrected surface where that is closer:
    four of five true faces came back to the designer's value), else it is not stated: a locked feature of our
    front end is opened to the segmentation, a surface of the Segmenter's goes to the freeform area.
R2  a simple piece with fewer corners than that can't be told by the mesh; it joins a neighbour whose surface holds
    all its corners within JOIN_LIM limits and its triangle centres as closely as its own triangles' centres lie
    (corners on the shared border lie on both surfaces by construction), never across a crease; else goes to the freeform area where freeform area borders it across a
    smooth edge, else stays exactly as it is (a corner facet of a chamfered box is a face the designer drew).
Only on clean meshes (not a scan, its chordal deflection within the tolerance: fidelity.mesh_kind's rule) and only
while the tier claim runs (DESIGN_TIERS), since the limit is that claim's.
"""
# Part of Mesh-Mix-S2C (stl2curves-mmm), AGPL-3.0. New file 2026-11-21 (Freeform Face agent; behind DESIGN_STATED_ONLY). 11-22: DESIGN_GIVE_BACK_JOIN (_join_or_free). 11-23: DESIGN_RING_DETERMINED (_two_rows; final_pass); DESIGN_R1_TRIM (_trim; judge).
import copy
import functools
import json
import os

import numpy as np

from . import faults
from . import threadkept
from . import keptcheck
from . import piecework

ON = os.environ.get("DESIGN_STATED_ONLY", "0") == "1"
TRACE = os.environ.get("DESIGN_STATED_TRACE")    # a .jsonl file: one row per surface judged (a measurement switch)

STATED_LIM = 0.65    # TIER1 limits: the median corner's distance after the refit. Claims study (11-21, 30 parts):
                     # true faces' 99% 0.374, max 1.57 (00005835 plane; 00005390's 11.5 is a spline the designer drew
                     # near a cylinder); wrong or invented faces' 5% 1.15 (22 exact pieces of profile faces left out);
                     # the geometric middle of the gap 0.655
HOLD_SHARE = float(os.environ.get("DESIGN_HOLD_SHARE", "0.9"))      # share of a surface's corners within the limit for it to count as stated on a rounded file (0: not asked)
REFUTED_TO_FLATS = os.environ.get("DESIGN_REFUTED_TO_FLATS", "0") == "1"     # (12-28, standing on) see _as_flats
SPARE = 4            # corners over the freedoms for a surface to be judged by R1 (patch 118's measure)
FREEDOMS = dict(plane=3, sphere=4, cylinder=5, cone=6, torus=7)
JOIN_LIM = 3.0       # TIER1 limits: an under-determined piece joins a neighbour holding every corner within this
SMOOTH_DEG = 30.0    # deg: a border edge turning less than this is smooth (not a crease)
CENTRE_GROW = 1.5    # an under-determined piece's triangle centres may lie off the neighbour it joins up to this many
                     # times the neighbour's own triangle centres' worst chord sag (plus JOIN_LIM limits)
SEED_TRIS = 60       # one seed per this many triangles of a patch (its area in mean triangles), at least one
SEED_CAP = 12        # seeds per patch, at most
FAIL_RUN = 4         # a patch is no longer seeded after this many seeds in a row that hold no simple surface
SEED_RINGS = 4       # rings of triangles round a seed, at most
SEED_CORNERS = 24    # corners a seed grows to (past two rings), for a torus's 7 freedoms with room to tell
FACING = 0.9         # cosine: a seed's triangles face the way of the surface found on its corners
# DESIGN_STATED_GIVE_BACK (11-21, the Consultant's narrower R1): "1": a locked feature of ours that R1 opened is
# given back exactly as it was unless something exact (a tier-1 claim, a seed, a stated simple surface, a sweep or a
# sketch profile) took at least GIVE_SHARE of its triangles; "2": also a Segmenter surface R1 finds unstated stays as
# it is instead of going to the freeform area (freeform is not exact). The bundle's four worst parts (00007772,
# 00006051, 00003326, 00003005) all lost by an unstated simple feature going to freeform with nothing exact taking it.
EFF_SEED_STOP = os.environ.get("EFF_SEED_STOP") == "1"   # (efficiency review G-h) a seed's kinds tried until one is chosen
EFF_PATCH_POOL = os.environ.get("EFF_PATCH_POOL", "0") == "1"   # speed only (2026-12-28, standing on): the patches' seeds tried in the worker processes, see _patches_shared
PATCH_POOL_SEEDS = 8    # seeds: with fewer than this to try at most, in all patches together, they are tried in this process (one takes 0.1 to 0.3 s)
PATCH_POOL_TRIS = 300000    # triangles: on a larger mesh they are tried in this process: a job lays out some 94 bytes a triangle of the whole mesh (28 MB here; sixteen at once on a million triangles would ask for 1.5 GB)
EFF_REJUDGE = os.environ.get("EFF_REJUDGE") == "1"   # (efficiency review N11) a region judged again only if it changed
GIVE_BACK = os.environ.get("DESIGN_STATED_GIVE_BACK", "0")
GIVE_SHARE = float(os.environ.get("DESIGN_GIVE_SHARE", "0.75"))   # share of an opened feature's triangles that
                     # exact surfaces must hold for it to stay open (DESIGN_GIVE_SHARE: a measurement switch)
# DESIGN_GIVE_BACK_JOIN (11-22, the give-back design measured on 00001703, 00006051, 00007772, 00008482): a feature about to
# be given back is first asked one question, R2's join test: does a neighbouring exact simple surface hold its corners
# (median within STATED_LIM, worst within JOIN_LIM limits, triangle centres within CENTRE_GROW x that surface's own
# centres' sag plus JOIN_LIM limits, no crease between them)? Then its triangles join that surface (00006051's and
# 00007772's cylinders: pieces of the designer's torus, held at 0.01-0.09 limits). Otherwise, if exact surfaces took
# none of it and at least JOIN_FREEFORM of its outline borders freeform, it stays open as freeform (00001703: 19
# features on designer freeform faces, held by nothing within 74 limits, walls to quadface when given back). Otherwise
# it is given back as before.
GIVE_JOIN = os.environ.get("DESIGN_GIVE_BACK_JOIN", "0") == "1"
# DESIGN_GIVE_REFUTED (11-26, 00000411): the "free" test above counts as freeform the neighbours R1 itself is sending to
# freeform (simple surfaces whose corners it refuted against exact_lim), not only those already freeform. Before, a false
# feature whose triangles a Segmenter surface took, refuted by the same test, was given back: 00000411's three false tori
# (designer freeform there) came back as 3 faces where the as-is engine had 1, with its false cone gone to freeform.
GIVE_REFUTED = os.environ.get("DESIGN_GIVE_REFUTED", "0") == "1"
# DESIGN_STATED_REGROW (11-26, 00008748): the tier claim and its patch seeds grow before open_locked frees our refuted
# features, so a true surface beside them (8748: the designer's R 28.35 r 0.78 torus, found by four seeds that grew only
# 22>76 triangles) never reaches the freed band, which then went to freeform in 92 pieces. With this, the freed triangles
# are first offered to each neighbouring tier 1 surface, grown from its own triangles at its own exact limit
# (_corner_limit: prim.exact, never widened); what none takes is segmented as before.
REGROW = os.environ.get("DESIGN_STATED_REGROW", "0") == "1"
JOIN_FREEFORM = 0.5     # share of a feature's outline edges bordering freeform for it to stay open as freeform
# DESIGN_RING_DETERMINED (11-23): a cone or cylinder is a line turned round its axis, so its corners on two rows (two circles
# round the axis) fix it whatever lies between: a cone through any two circles holds every corner exactly, and on two
# rows of flat triangles their middles lie on it too. Counted by corners such a band is over-determined; counted by rows
# (a line needs two, so three to tell) it is not. Census on the 177 (11-22, c1/r_off_rings.jsonl): 66 two-row cone or
# cylinder bands, 65 on designer tori or surfaces of revolution, 1 on a designer cylinder; R2's join (a neighbour
# holding the corners and middles, no crease between) takes 23, all on designer tori, and no designer cone or cylinder.
# So such a band first asks R2's join; if no neighbour takes it, R1 judges it as before (it never goes to freeform by
# this rule). 00006051: two such cones 46 and 49 triangles wide beside the designer's torus strayed at build.
RING_DETERMINED = os.environ.get("DESIGN_RING_DETERMINED", "0") == "1"
# DESIGN_TWO_RING_RULE (11-26, the Consultant's one rule): a cone, cylinder or sphere goes through any two circles round
# one axis, and a torus through many, so a band whose corners lie on two such rings is not determined by them, however
# many corners it has (by count it is over-determined, so the tier claim makes it exact). Seen: 00008748's tube R 28.35,
# meshed on its -x half in three rings, came out as two false cones (40.6 deg) beside the designer's torus, whose
# quarter face then met them 0.187 mm off (the strip's chord sag) and failed; 00001019's seed sphere r 102.3 on two rings
# of a torus band; el-box-cover_r4's torus through a step wall's two rims, 0.254 mm proud of the wall. 1: such a band
# joins a neighbour on a coaxial revolved surface that is determined (three rings or more) and holds every corner within
# JOIN_LIM limits, the band's triangle middles lying within their own chord sag on it. 2: as 1, and with no such
# neighbour a sphere or torus claim becomes the cone or cylinder through its two rings (the band is one triangle across,
# so the mesh shows no bend along its generator). Census on the gate (compare/design/freeform/c1/r2c_map.jsonl).
TWO_RING_RULE = os.environ.get("DESIGN_TWO_RING_RULE", "0")
REVOLVED = ("cone", "cylinder", "sphere", "torus")
AXIS_DEG = 0.1          # deg: two axes this near parallel are one direction (_coaxial)
AXIS_MM = 0.01          # mm: and this near one line are one axis
RING_TUBE_SHARE = 0.2   # share of a torus's tube radius: corners at one height this far apart in radius are two rings (_rings)
# R1's refit fits by facet normals (good to about a degree) on inliers: on a small cap whose few crossing corners lie
# off it, it stops short of the designer's surface. 00000862's sphere (25 corners): the refit r 30.044, 2.23 limits,
# refused; the designer's r 29.9683, on which the corners' median is 0.006 limits. 00006051's (26 corners): 5.6159, 1.25
# limits; the designer's 5.6083 (0.020). Polished on iterated inliers of its own corners (_trim): 29.96822 (0.004
# limits) and 5.60744 (0.079); the false pieces offered on those parts stayed refused (cylinders r 0.373 at 159 limits,
# a cone at 12.8). (c1/refit_robust_probe.py, 11-23)
R1_TRIM = os.environ.get("DESIGN_R1_TRIM", "0") == "1"
TRIM_START = 4.0     # x the corners' median distance off the refit: the first inlier threshold
TRIM_ROUNDS = 12     # halvings of the threshold at most (it stops at the limit)
# A trim may only polish: on the 177 it also swapped small tori (10-33 triangles) for others through the same corners
# (00000585 R 15.2 > 34.7, 00007828 3.59 > 7.50, 00007756 12.4 > 9.8), scored "off". Measured how far the trimmed surface
# lies from the refit over the region and one ring beyond it, against the corners' spread about the refit (their largest
# distance off it): the 15 designer spheres it brought back 0.96-1.06 x, the tori 1.56-2.23 x. One more torus
# (00005325) had a refit 28,000 limits off its corners, beyond the tolerance: no surface of those triangles to polish.
# (c1/trim_probe.py, out/t10_probe; faults/r1_trim_small_tori.md)
TRIM_MOVE = 1.25     # x the corners' spread about the refit: the farthest a trim may move the surface

def applies(seg):
    """Whether the stated rules hold for this mesh: tiers on, an exact limit measured (the corners state their
    surfaces), not a scan. Without the stated_on_coarse instrument (routed: the body's tray, the switch
    DESIGN_STATED_COARSE having the last word), also only on a mesh whose chord deflection is within tol. That
    cutoff left them off on 95 of the 234 gate parts that reach a Segmenter (11-25 census, freeform/c1/coarse), and no
    band of deflection / tol tells true surfaces from invented ones there. On 94 of them, as is against the rules forced
    on, invented went 997 > 708, matched 999 > 1,004 and freeform 786 > 1,079 at equal faces (3 small losses). A coarse
    mesh's corners still lie on the design: only its chords sag further."""
    return (getattr(seg, "tiers", False) and getattr(seg, "exact_lim", None) and not seg.scan
            and (_past(seg) or seg.deflection <= seg.tol))


def _past(seg):
    """Whether the stated rules hold though the chords sag past the tolerance: the Segmenter asked its body's tray when
    it was made (stated_past: the "chords" reading's cart, DESIGN_STATED_COARSE having the last word); anything else
    that stands for a Segmenter asks the tray of the body being converted now."""
    v = getattr(seg, "stated_past", None)
    if v is None:
        from mms2c import route
        v = route.has("stated_on_coarse")
    return v


def _simple_kind(reg):
    return reg.prim.kind in FREEDOMS and not hasattr(reg.prim, "geom") and not hasattr(reg.prim, "motion")


def _simple(reg):
    p = reg.prim
    if threadkept.own(p):
        return False        # (a thread's band rests on the whole thread's reading, not on its own corners alone)
    return p.kind in FREEDOMS and not hasattr(p, "geom") and getattr(p, "exact", None) is None


def _tests(seg):
    """The limit a surface is stated by and may take triangles at: Segmenter._tests (exact_lim but on a file shown to be rounded)."""
    return getattr(seg, "test_lim", None) or seg.exact_lim


def _corners(seg, faces):
    return np.unique(seg.F[faces])


def _median_off(seg, prim, faces):
    return float(np.median(np.abs(prim.distance(seg.V[_corners(seg, faces)])))) / _tests(seg)


def refit(seg, prim, faces):
    """the surface solved again on its own corners, as the tier claim solves (its weights and normals)."""
    P, N, ok, W = seg.region_points(faces, True)
    P, N, W = P[ok], N[ok], W[ok]
    p, thr, lim = prim, 2.0 * seg.tol, _tests(seg)      # (as the tier claim solves: on a rounded file a lower limit picks its corners by chance)
    while thr > lim:
        thr = max(0.25 * thr, lim)
        inl = np.abs(p.distance(P)) <= thr
        if inl.sum() < 8:
            break
        try:
            q = type(prim).fit(P[inl], N[inl], ext=seg.ext, W=W[inl])
        except Exception as e:  # a solve that fails keeps the last good one
            faults.caught(e)
            break
        if q is None or q.degenerate(seg.ext):
            break
        p = q
    if p is not prim:
        for k, v in prim.__dict__.items():
            if k not in p.__dict__:
                setattr(p, k, v)
    return p


def judge(seg, reg):
    """(stated, surface to keep, median before, median after) for an over-determined simple region."""
    faces = np.asarray(reg.faces, dtype=np.int64)
    m0 = _median_off(seg, reg.prim, faces)
    if _strip_ball(seg, reg):
        s = _straight_instead(seg, reg.prim, faces)
        return s is not None, reg.prim if s is None else s, m0, m0 if s is None else _median_off(seg, s, faces)
    if _rounded(seg) and reg.prim.kind == "cylinder":
        q = _leaning(seg, reg.prim, faces)
        if q is not None:
            return True, q, m0, _median_off(seg, q, faces)
    if m0 <= STATED_LIM and _nine_in_ten(seg, reg.prim, faces):
        return True, reg.prim, m0, m0
    q = refit(seg, reg.prim, faces)
    m1 = _median_off(seg, q, faces) if q is not reg.prim else m0
    if R1_TRIM and m1 > STATED_LIM:
        t = _trim(seg, q, faces)
        if t is not None:
            mt = _median_off(seg, t, faces)
            if mt < m1:
                q, m1 = t, mt
    keep = q if m1 < m0 else reg.prim
    return m1 <= STATED_LIM and _nine_in_ten(seg, keep, faces), keep, m0, m1


def _rounded(seg):
    """Whether this body's file was shown to be rounded, with DESIGN_ROUNDED_TESTS on. Not whether its number was raised: where today's is over two floors already, the
    rules about rows and shares hold all the same."""
    from . import cad
    return bool(getattr(seg, "rounded", False)) and cad._ROUNDED_TESTS


def _strip_ball(seg, reg):
    """(a rounded file) A ball or torus on a strip one triangle wide: no corner lies inside the region, so all of them stand on two rows, and two rows are no evidence for it
    (rule 4). _rings counts rows round one axis; two circles next to each other round a tube aren't parallel, and a ball passes through both: on sixty known shapes
    in five written forms all 45 balls on such strips were false, 20 to 30 floors off between the rows, and no true ball or torus was ever such a strip."""
    if not _rounded(seg) or reg.prim.kind not in ("sphere", "torus") or not len(reg.faces):
        return False
    whole = np.bincount(seg.F.reshape(-1), minlength=len(seg.V))
    here = np.bincount(seg.F[np.asarray(reg.faces, dtype=np.int64)].reshape(-1), minlength=len(seg.V))
    return not ((here > 0) & (here == whole)).any()


def _straight_instead(seg, p, faces):
    """The cone or cylinder through the two rows of a ball's or torus's corners, where they are rows round its axis; else None."""
    from .cad import _straight_through_rows
    try:
        ax = _axis_of(p, seg.V[_corners(seg, faces)])
        return None if ax is None else _straight_through_rows(p, ax[1], seg.V[seg.F[faces]], *seg._row_lengths())
    except Exception as e:  # rings that aren't circles round the axis: none
        faults.caught(e)
        return None


def _nine_in_ten(seg, prim, faces):
    """On a rounded file: whether nine in ten of the corners lie within the limit (HOLD_SHARE), as the tier claim asks of our own surfaces. The median says nothing
    about the other half: a cylinder through 24 triangles of a gentle bump had it within a floor and its worst corner 11 floors off. Elsewhere always yes."""
    if not HOLD_SHARE or not _rounded(seg):
        return True
    return float((np.abs(prim.distance(seg.V[_corners(seg, faces)])) <= _tests(seg)).mean()) >= HOLD_SHARE


def _leaning(seg, p, faces):
    """(a rounded file) The cone a cylinder's corners lie on, where the cylinder doesn't hold them and the cone holds every one; else None. Our front end
    hands over a cylinder where the lean is only a few of the file's steps (in 32 bits it finds the cone). Such a neck, widening by three floors over 6 mm, was opened
    and came back as three cylinders, eight freeform pieces, or a cylinder through one of its two rows, 126 floors off the other."""
    from .fitting import Cone
    P, lim = seg.V[_corners(seg, faces)], _tests(seg)
    if len(P) < FREEDOMS["cone"] + SPARE or float(np.abs(p.distance(P)).max()) <= lim:
        return None
    d = np.asarray(p.d, float) / float(np.linalg.norm(p.d))
    v = P - p.a
    h = v @ d
    if float(np.ptp(h)) <= lim:
        return None
    k, r0 = np.polyfit(h, np.linalg.norm(v - np.outer(h, d), axis=1), 1)
    if abs(k) * float(np.ptp(h)) <= lim:
        return None      # (no lean the file could state)
    q = _polish(Cone(p.a - (r0 / k) * d, d if k > 0 else -d, float(np.arctan(abs(k)))), P)
    if q is None or float(np.abs(q.distance(P)).max()) > lim:
        return None
    for key, val in p.__dict__.items():
        if key not in q.__dict__ and key not in ("a", "r"):
            setattr(q, key, val)
    return q


def _trim(seg, p, faces):
    """R1's second try (DESIGN_R1_TRIM): the surface brought onto its own corners by least squares on their distances
    (_polish), over the corners within a threshold halving from TRIM_START x their median off down to the limit, so the
    few crossing corners a small cap shares with its neighbours stop pulling it. None if too few stay or a polish fails."""
    P = seg.V[_corners(seg, faces)]
    lim = _tests(seg)
    p0 = p
    spread = float(np.abs(np.asarray(p0.distance(P))).max())
    if spread > seg.tol:
        return None         # (not a surface of these triangles at all: nothing to polish)
    thr = max(TRIM_START * float(np.median(np.abs(p.distance(P)))), lim)
    q = None
    for _ in range(TRIM_ROUNDS):
        inl = np.abs(p.distance(P)) <= thr
        if inl.sum() < FREEDOMS[p.kind] + SPARE:
            break
        r = _polish(p, P[inl])
        if r is None:
            break
        p = q = r
        if thr <= lim:
            break
        thr = max(0.5 * thr, lim)
    if q is not None and _moved(seg, p0, q, faces) > TRIM_MOVE * spread:
        return None         # (another surface found on these corners, not this one polished)
    return q


def _moved(seg, p0, q, faces):
    """How far surface q lies from p0 over a region and one ring of triangles beyond it: the largest distance off p0
    of q's points under those triangles' centres (each centre brought onto q along q's normal, on the nearer side)."""
    inside = np.zeros(len(seg.F), bool)
    inside[faces] = True
    ring = np.unique(seg.nb[faces].reshape(-1))
    ring = ring[ring >= 0]
    ring = ring[~inside[ring]]
    X = seg.V[seg.F[np.concatenate([faces, ring])]].mean(1)
    d, n = np.asarray(q.distance(X)), np.asarray(q.normal(X))
    a, b = X - d[:, None] * n, X + d[:, None] * n
    on_q = np.where((np.asarray(q.distance(a)) <= np.asarray(q.distance(b)))[:, None], a, b)
    return float(np.abs(np.asarray(p0.distance(on_q))).max())


def _over_determined(seg, reg):
    return len(_corners(seg, np.asarray(reg.faces, dtype=np.int64))) >= FREEDOMS[reg.prim.kind] + SPARE


def _two_rows(seg, reg):
    """DESIGN_RING_DETERMINED: a cone or cylinder whose corners lie on two rows along its axis at most (cad.RING_MM, as
    DESIGN_TWO_RINGS counts them)."""
    from .cad import RING_MM
    p = reg.prim
    if p.kind not in ("cone", "cylinder") or not hasattr(p, "d"):
        return False
    d = np.asarray(p.d, dtype=float)
    d = d / float(np.linalg.norm(d))
    h = np.sort((seg.V[_corners(seg, np.asarray(reg.faces, dtype=np.int64))] - (p.a if p.kind == "cylinder" else p.apex)) @ d)
    ring = seg._row_lengths()[0] if hasattr(seg, "_row_lengths") else RING_MM
    return len(h) > 0 and int((np.diff(h) > ring).sum()) <= 1


def _trace(rows):
    if TRACE and rows:
        with open(TRACE, "a") as fh:
            for r in rows:
                fh.write(json.dumps(r, default=float) + "\n")


def _row(seg, reg, step, outcome, m0=None, m1=None):
    f = np.asarray(reg.faces, dtype=np.int64)
    return dict(step=step, kind=reg.prim.kind, triangles=int(len(f)), corners=int(len(_corners(seg, f))),
                locked=bool(getattr(reg.prim, "locked", False)), outcome=outcome, median_before=m0, median_after=m1,
                limit=seg.exact_lim, describe=reg.prim.describe() if hasattr(reg.prim, "describe") else None,
                centre=np.round(seg.V[seg.F[f]].reshape(-1, 3).mean(0), 3).tolist())


def open_locked(seg):
    """R1 for our front end's locked simple features the tier claim didn't state: corrected, or opened (their
    triangles left to the segmentation that follows). Returns (opened, corrected)."""
    if not applies(seg):
        return 0, 0
    from .cad import _locked
    opened = corrected = 0
    rows = []
    asked = lambda reg: len(reg.faces) and _locked(reg.prim) and _simple(reg) and _over_determined(seg, reg)
    if piecework.JUDGE:
        # (EFF_SHARE_JUDGE: all asked ahead. A verdict reads its own region and the mesh, and the loop changes only the region whose turn it is)
        verdict = _judged_ahead(seg, [i for i, reg in enumerate(seg.regions) if asked(reg)])
        asked = lambda reg: id(reg) in verdict
    for reg in seg.regions:
        if not asked(reg):
            continue
        ok, q, m0, m1 = judge(seg, reg) if not piecework.JUDGE else verdict[id(reg)]()
        if ok:
            if q is not reg.prim:
                reg.prim = q
                corrected += 1
            rows.append(_row(seg, reg, "locked", "corrected" if q is reg.prim and m1 < m0 else "stated", m0, m1))
            continue
        rows.append(_row(seg, reg, "locked", "opened", m0, m1))
        f = np.asarray(reg.faces, dtype=np.int64)
        if GIVE_BACK in ("1", "2"):
            # (kept as it was, to be given back in final_pass if nothing exact takes its triangles)
            seg._stated_opened = getattr(seg, "_stated_opened", []) + [(reg, f.copy())]
        seg.label[f] = -1
        reg.faces = f[:0]
        opened += 1
    if opened:
        seg._drop_empty()
        if REGROW:
            _regrow(seg)
    _trace(rows)
    return opened, corrected


def _judged_ahead(seg, which):
    """(EFF_SHARE_JUDGE) {id of a region: a function that gives judge's answer about it} for these regions, asked ahead (piecework.py)."""
    ahead = piecework.run(seg, "judge", [(i,) for i in which], seg.regions)
    return {id(seg.regions[i]): functools.partial(ahead.take, k) for k, i in enumerate(which)}


def _regrow(seg):
    """DESIGN_STATED_REGROW: the triangles open_locked freed, offered to the tier 1 surfaces beside them. Each such
    surface grows from its own triangles that border free ones, through free triangles only, taking those its exact
    corner test accepts (Segmenter.grow with the surface unchanged: face_error holds a tier 1 surface to prim.exact).
    Larger surfaces are asked first. Returns the number of triangles taken."""
    lab, nb = seg.label, seg.nb
    taken = 0
    order = sorted(range(len(seg.regions)), key=lambda i: -len(seg.regions[i].faces))
    for i in order:
        reg = seg.regions[i]
        p = reg.prim
        if not len(reg.faces) or getattr(p, "exact", None) is None or p.kind not in FREEDOMS or hasattr(p, "geom"):
            continue
        f = np.asarray(reg.faces, dtype=np.int64)
        n = nb[f]
        touch = ((n >= 0) & (lab[np.maximum(n, 0)] < 0)).any(1)
        if not touch.any():
            continue
        grown, _ = seg.grow(reg.prim, reg.sense, f[touch], refit=False)
        new = grown[lab[grown] < 0]
        if not len(new):
            continue
        lab[new] = i
        reg.faces = np.concatenate([f, new])
        reg.parts, reg.pooled = None, False
        taken += len(new)
    if taken:
        seg.report.log(f"STATED {taken} freed triangle(s) went to the exact surface beside them that holds their corners")
    return taken


def _give_back(seg, res, given, rows):
    """DESIGN_STATED_GIVE_BACK: each locked feature R1 opened stays open only if exact surfaces now hold GIVE_SHARE
    of its triangles; otherwise it is given back exactly as it was (its surface and triangles), taking them from the
    regions the segmentation made there. `res` is R1's verdict per region. Returns the number given back."""
    regs, lab = seg.regions, seg.label
    ex = np.zeros(len(regs) + 1, bool)
    for i, r in enumerate(regs):
        p = r.prim
        ex[i] = (getattr(p, "exact", None) is not None or getattr(p, "motion", None) is not None
                 or (i in res and res[i][0]))
    back, joins, freed = [], [], []
    refuted = np.zeros(len(regs) + 1, bool)
    if GIVE_REFUTED:
        for i, v in res.items():
            refuted[i] = not v[0]
    for reg, f in seg._stated_opened:
        l = lab[f]
        share = float(ex[np.where(l >= 0, l, len(regs))].mean())
        if share < GIVE_SHARE and GIVE_JOIN:
            how = _join_or_free(seg, reg, f, share, ex, refuted)
            if how is not None and how[0] == "join":
                joins.append((reg, f, share, how[1]))
                row = _row(seg, Region_like(reg.prim, f), "locked", f"joined {regs[how[1]].prim.kind}", None, share)
                if TRACE:
                    row.update(faces=np.asarray(f).tolist(), held_median=how[2], held_worst=how[3])
                rows.append(row)
                continue
            if how is not None and how[0] == "free":
                freed.append((reg, f, share))
                row = _row(seg, Region_like(reg.prim, f), "locked", "stays open as freeform", None, share)
                if TRACE:
                    row.update(faces=np.asarray(f).tolist(), freeform_outline=how[1])
                rows.append(row)
                continue
        if share >= GIVE_SHARE:
            row = _row(seg, Region_like(reg.prim, f), "locked", "stays open", None, share)
            if TRACE:
                row.update(accept_share=float(np.mean(seg.accept(reg.prim, reg.sense, f))),
                           worst_corner_mm=float(np.abs(reg.prim.distance(seg.V[_corners(seg, f)])).max()),
                           area_mm2=float(seg.fa[f].sum()))
            rows.append(row)
        else:
            back.append((reg, f, share))
    msg = [f"{len(seg._stated_opened) - len(back) - len(joins) - len(freed)} stay open"]
    if GIVE_JOIN:
        msg.append(f"{len(joins)} joined the exact surface beside them that holds their corners, {len(freed)} stay open "
                   f"as freeform (nothing exact holds them and freeform surrounds them)")
    if back or joins:
        take = np.zeros(len(seg.F), bool)
        for _, f, _ in back:
            take[f] = True
        for _, f, _, _ in joins:
            take[f] = True
        into = {}
        for _, f, _, j in joins:
            into.setdefault(id(regs[j]), (regs[j], []))[1].append(np.asarray(f, dtype=np.int64))
        for r in regs:
            fr = np.asarray(r.faces, dtype=np.int64)
            if len(fr) and take[fr].any():
                r.faces = fr[~take[fr]]
                r.parts, r.pooled = None, False     # (its pieces would bring the given-back triangles with them)
        for r_j, fs in into.values():
            r_j.faces = np.concatenate([np.asarray(r_j.faces, dtype=np.int64)] + fs)
            r_j.parts, r_j.pooled = None, False
        for reg, f, share in back:
            reg.faces = f
            regs.append(reg)
            given.add(id(reg))
            row = _row(seg, reg, "locked", "given back", None, share)
            if TRACE:
                # (measurement: whether the feature holds its own triangles at the ordinary tolerance, and its worst corner)
                row.update(accept_share=float(np.mean(seg.accept(reg.prim, reg.sense, f))),
                           worst_corner_mm=float(np.abs(reg.prim.distance(seg.V[_corners(seg, f)])).max()),
                           area_mm2=float(seg.fa[f].sum()))
            rows.append(row)
        keep = [r for r in regs if len(r.faces)]
        new_lab = np.full(len(seg.F), -1, dtype=np.int64)
        for k, r in enumerate(keep):
            new_lab[np.asarray(r.faces, dtype=np.int64)] = k
        seg.regions, seg.label = keep, new_lab
    shares = ", ".join(f"{s:.2f}" for _, _, s in back)
    if GIVE_JOIN:
        seg.report.log("STATED " + "; ".join(msg[1:]))
    seg.report.log(f"STATED {len(back)} opened feature(s) of ours given back as they were: exact surfaces took too little of "
             f"them (shares {shares or '-'}, need {GIVE_SHARE}); " + msg[0])
    return len(back) + len(joins)     # (joins change regions too: final_pass judges them all again)


def _join_or_free(seg, reg, f, share, ex, refuted=None):
    """DESIGN_GIVE_BACK_JOIN: ("join", region, median, worst) when a neighbouring exact simple surface holds the
    feature (R2's join test); ("free", freeform share of its outline) when nothing exact took any of it and freeform
    borders at least JOIN_FREEFORM of its outline; else None (given back)."""
    regs, lab, lim = seg.regions, seg.label, _tests(seg)
    f = np.asarray(f, dtype=np.int64)
    inside = np.zeros(len(seg.F), bool)
    inside[f] = True
    nb = seg.nb[f]
    out = (nb >= 0) & ~inside[np.maximum(nb, 0)]
    ro, co = np.nonzero(out)
    g = nb[ro, co]
    if not len(g):
        return None
    crease = (seg.fn[f[ro]] * seg.fn[g]).sum(1) < np.cos(np.radians(SMOOTH_DEG))
    nl = lab[g]
    P = seg.V[_corners(seg, f)]
    C = seg.V[seg.F[f]].mean(1)
    best = None
    for j in sorted(set(int(x) for x in nl if x >= 0)):
        rj = regs[j]
        if not ex[j] or rj.prim.kind not in FREEDOMS or hasattr(rj.prim, "geom") or crease[nl == j].any():
            continue
        try:
            d = np.abs(rj.prim.distance(P))
        except Exception as e:  # a surface that can't measure holds nothing
            faults.caught(e)
            continue
        med, worst = float(np.median(d)) / lim, float(d.max()) / lim
        if med > STATED_LIM or worst > JOIN_LIM or (best is not None and med >= best[2]):
            continue
        fj = np.asarray(rj.faces, dtype=np.int64)
        own = float(np.abs(rj.prim.distance(seg.V[seg.F[fj]].mean(1))).max()) if len(fj) else 0.0
        if float(np.abs(rj.prim.distance(C)).max()) > CENTRE_GROW * own + JOIN_LIM * lim:
            continue
        best = ("join", j, med, worst)
    if best is not None:
        return best
    if share <= 0.0:
        ff = np.array([j >= 0 and (regs[j].prim.kind == "freeform" or (refuted is not None and bool(refuted[j])))
                       for j in nl.tolist()])
        if float(ff.mean()) >= JOIN_FREEFORM:
            return ("free", float(ff.mean()))
    return None


class Region_like:
    """Enough of a region for a trace row."""
    def __init__(self, prim, faces):
        self.prim, self.faces = prim, faces


def _axis_of(p, P):
    """(point on the axis, unit direction) of a revolved surface p; a sphere's from its fullest row of corners P."""
    from .cad import _row_axis
    if p.kind == "sphere":
        d = getattr(p, "axis", None)
        if d is None:
            d = _row_axis(P)
        if d is None:
            return None
        return np.asarray(p.c, float), np.asarray(d, float) / float(np.linalg.norm(d))
    d = np.asarray(p.d, float)
    d = d / float(np.linalg.norm(d))
    o = p.a if p.kind == "cylinder" else (p.apex if p.kind == "cone" else p.c)
    return np.asarray(o, float), d


def _rings(o, d, P, tube=None, ring=None):
    """the number of circles round the axis (o, d) the corners P lie on: cad.RING_MM apart in height, and at one height
    apart in radius by RING_MM, or on a torus (``tube``, its tube radius) by RING_TUBE_SHARE of the tube: where a tube
    is flat along its axis (its top and bottom, h = +-r) corners well off its circle there still lie on it within
    microns, so their radii spread (el-box-cover_r4's torus through a step wall's two rims: 0.626-0.660 mm at each
    rim, 8 "rings" by RING_MM, 2 by the tube's share), while rows at mirrored tube angles at one height stand about r
    apart."""
    from .cad import RING_MM
    ring = RING_MM if ring is None else ring      # (wider on a rounded file: Segmenter._row_lengths)
    gap = max(ring, RING_TUBE_SHARE * float(tube)) if tube else ring
    h = (P - o) @ d
    rho = np.linalg.norm((P - o) - np.outer(h, d), axis=1)
    k = np.argsort(h)
    h, rho = h[k], rho[k]
    n, start = 0, 0
    for i in range(1, len(h) + 1):
        if i == len(h) or h[i] - h[i - 1] > ring:
            r = np.sort(rho[start:i])
            n += 1 + int((np.diff(r) > gap).sum())
            start = i
    return n


def _coaxial(a, b):
    (o1, d1), (o2, d2) = a, b
    if abs(float(d1 @ d2)) < np.cos(np.radians(AXIS_DEG)):
        return False
    w = o2 - o1
    return float(np.linalg.norm(w - (w @ d1) * d1)) <= AXIS_MM


def _bend_radius(q, X):
    """the revolved surface q's smallest bend radius at the points X: the chord sag a flat triangle may show on it."""
    if q.kind in ("cylinder", "sphere"):
        return np.full(len(X), float(q.r))
    if q.kind == "torus":
        return np.full(len(X), float(min(q.r, abs(q.R - q.r))) if q.R > q.r else float(q.r))
    d = np.asarray(q.d, float)
    d = d / float(np.linalg.norm(d))
    v = X - q.apex
    h = v @ d
    rho = np.linalg.norm(v - np.outer(h, d), axis=1)
    return np.maximum(rho, 1e-9) / max(np.cos(float(q.alpha)), 1e-9)


def _two_ring_pass(seg):
    """DESIGN_TWO_RING_RULE: each region on a revolved surface whose corners lie on two rings round its axis joins a
    determined coaxial neighbour that holds them (see the switch's note); with level 2, a sphere or torus band with no
    such neighbour becomes the cone or cylinder through its rings. Returns (joined, straightened)."""
    from .cad import _straight_through_rows
    regs, lab, lim = seg.regions, seg.label, _tests(seg)
    rows_at = seg._row_lengths() if hasattr(seg, "_row_lengths") else (None, None)
    rounded = _rounded(seg)
    info = {}
    for i, reg in enumerate(regs):
        p = reg.prim
        if getattr(p, "kind", None) not in REVOLVED or len(reg.faces) < 2 or hasattr(p, "motion") or hasattr(p, "geom"):
            continue
        f = np.asarray(reg.faces, dtype=np.int64)
        P = seg.V[np.unique(seg.F[f])]
        try:
            ax = _axis_of(p, P)
            nr = _rings(ax[0], ax[1], P, p.r if p.kind == "torus" else None, rows_at[0]) if ax is not None else 0
        except Exception as e:  # a surface whose axis can't be read is left as it is
            faults.caught(e)
            continue
        if ax is not None:
            info[i] = (ax, nr, P)
    bands = sorted((i for i, v in info.items() if v[1] <= 2), key=lambda i: (-len(regs[i].faces), i))
    joined = straight = 0
    moved = set()
    for i in bands:
        ax, _, P = info[i]
        f = np.asarray(regs[i].faces, dtype=np.int64)
        T = seg.V[seg.F[f]]
        Cm = T.mean(1)
        L = np.max(np.linalg.norm(T - np.roll(T, -1, axis=1), axis=2), axis=1)
        nb = seg.nb[f]
        out = (nb >= 0) & (lab[np.maximum(nb, 0)] != i)
        best, bestd = None, np.inf
        for j in sorted({int(x) for x in lab[nb[out]] if x >= 0}):
            if j not in info or info[j][1] < 3 or j in moved:
                continue
            q = regs[j].prim
            if not _coaxial(ax, info[j][0]):
                continue
            d = float(np.abs(np.asarray(q.distance(P))).max())
            if d > JOIN_LIM * lim or d >= bestd:
                continue
            sag = L ** 2 / (8.0 * _bend_radius(q, Cm))
            if (np.abs(np.asarray(q.distance(Cm))) > sag + JOIN_LIM * lim).any():
                continue
            best, bestd = j, d
        if best is not None:
            # (the joined region's whole corner set must lie on the surface within the exact limit the build's corner
            # test holds it to (cad._chords_let_off: a chord let off only where its corners lie within the surface's
            # exact mark), solved again on all of them if need be; else the band stays as it was. 00004475: a band
            # whose two rings lie near a tube's top and bottom, where moving R hardly moves the surface, joined a torus
            # R 43.750661558 whose own triangles stood 1e-3 mm off it; the corner test then refused all 299 of its
            # chord points and the face was rebuilt as 28 freeform pieces, where the designer has R 43.75)
            fb = np.concatenate([np.asarray(regs[best].faces, dtype=np.int64), f])
            Pall = seg.V[np.unique(seg.F[fb])]
            q = regs[best].prim
            hold = getattr(q, "exact", None) or lim
            if float(np.abs(np.asarray(q.distance(Pall))).max()) > hold:
                q2 = _polish(q, Pall)
                if q2 is None or float(np.abs(np.asarray(q2.distance(Pall))).max()) > hold:
                    continue
                regs[best].prim = q2
                regs[best].sense = seg.sense_of(q2, fb)
                info[best] = (_axis_of(q2, Pall), info[best][1], info[best][2])
            regs[best].faces = fb
            regs[i].faces = f[:0]
            lab[f] = best
            moved.add(i)
            joined += 1
            continue
        p = regs[i].prim
        if (TWO_RING_RULE == "2" or rounded) and p.kind in ("sphere", "torus"):
            # (two rows of corners are no evidence for a ball or a torus: a cone goes through any two circles round one axis as well. On a rounded
            # file always, 5 digits, came out as a ball 0.48 mm off between its rows)
            try:
                s = _straight_through_rows(p, ax[1], T, *rows_at)
            except Exception as e:  # rings that aren't circles round the axis: left as it is
                faults.caught(e)
                s = None
            if s is not None:
                for key in ("locked", "exact"):
                    if hasattr(p, key):
                        setattr(s, key, getattr(p, key))
                regs[i].prim = s
                regs[i].sense = seg.sense_of(s, f)
                straight += 1
    for reg in regs if rounded else ():
        if getattr(reg.prim, "exact", None) is not None and _simple_kind(reg) and _strip_ball(seg, reg):
            # (the tier claim's mark goes, so that it is judged like any other: a neighbour that holds its corners takes it first, final_pass)
            reg.prim = copy.copy(reg.prim)
            del reg.prim.exact
    if joined:
        keep = [r for r in regs if len(r.faces)]
        new_lab = np.full(len(seg.F), -1, dtype=np.int64)
        for k, r in enumerate(keep):
            new_lab[np.asarray(r.faces, dtype=np.int64)] = k
        seg.regions, seg.label = keep, new_lab
    return joined, straight


def _as_flats(seg, faces):
    """(DESIGN_REFUTED_TO_FLATS) The exact flats these triangles are, as the loose pieces they were, or None. faces:
    one connected set of what R1 and R2 send to the freeform area.
    The Segmenter's tolerance is a share of the part's size and its normals may lean 25 degrees, so on a part 978 long a loose
    cone or plane took in two flats of a small peg that meet at 24 degrees. R1 refuted it, rightly, and both flats went
    under a freeform patch, 104 of them on that part, though the mesh states them exactly (seg.sf_lab). They stay flats where
    - there are two of them or more: one alone may be the last strip at the tip of a coarse oval, sharp on both sides;
    - they face fewer than three ways, as the freeform step itself asks (cad.FACET_TURNS): a coarse curve's facets face more;
    - every crease between them turns more than an ordinary chord of this mesh (Segmenter._apart_by_creases); and
    - nothing round them bends by less than that step's 35 degrees: a curve goes on past any two of its strips.
    _make_freeform runs next, and still joins them to other loose flats if they belong to a coarse curve."""
    from .cad import FACET_SAME_DEG, FACET_SMOOTH_DEG, FACET_TURNS, Region
    from .fitting import Plane
    faces = np.asarray(faces, dtype=np.int64)
    inside = np.zeros(len(seg.F), bool)
    inside[faces] = True
    f = np.repeat(faces, 3)
    g = seg.nb[faces].reshape(-1)
    m = (g >= 0) & ~inside[np.maximum(g, 0)]
    if ((seg.fn[f[m]] * seg.fn[g[m]]).sum(1) >= np.cos(np.radians(FACET_SMOOTH_DEG))).any():
        return None
    own = seg.sf_lab[faces]
    if len(np.unique(own)) < 2:
        return None
    out, ways = [], []
    for k in np.unique(own):
        h = faces[own == k]
        P, _, _, W = seg.region_points(h, True)
        p = Plane.fit(P, seg.fn[h] * seg.fa[h, None], W=W)
        out.append(Region(p, h, seg.sense_of(p, h), True))
        if not any(abs(float(p.n @ n)) >= np.cos(np.radians(FACET_SAME_DEG)) for n in ways):
            ways.append(p.n)
    return out if len(ways) < FACET_TURNS and seg._apart_by_creases(faces, seg.sf_lab) else None


def final_pass(seg):
    """R1 and R2 for the segmentation's simple surfaces, before the freeform pass. Returns (to freeform, joined,
    corrected)."""
    if not applies(seg):
        return 0, 0, 0
    if TWO_RING_RULE in ("1", "2"):
        n_j, n_s = _two_ring_pass(seg)
        if n_j or n_s:
            seg.report.log(f"STATED {n_j} band(s) on two rings of corners, which don't determine their surface, joined the "
                           f"determined surface beside them on the same axis that holds their corners"
                           + (f"; {n_s} sphere(s) or torus(es) on two rings became the cone or cylinder through them" if n_s else ""))
    from .cad import cells_ahead, fit_freeform_cells
    from .freeform import FreeformSurface
    regs, lab = seg.regions, seg.label
    rows, to_ff, joins, corrected = [], set(), {}, 0
    given = set()
    # (EFF_REJUDGE: after a give-back every region was judged again, though most kept their surface and triangles;
    # judge reads only those (and the mesh), so a verdict is reused when both are the same objects and the same
    # triangles in the same order. The region and surface are held in the memo, so their ids stay theirs.
    # Second efficiency review N11: the same output)
    memo = {}

    def judge_all():
        over, res = {}, {}
        for i, reg in enumerate(seg.regions):
            if len(reg.faces) and _simple(reg) and id(reg) not in given:
                over[i] = _over_determined(seg, reg)
        name = lambda reg: (id(reg), id(reg.prim), np.asarray(reg.faces, dtype=np.int64).tobytes())
        verdict = (_judged_ahead(seg, [i for i, od in over.items() if od and not (EFF_REJUDGE and name(seg.regions[i]) in memo)])
                   if piecework.JUDGE else {})
        for i, od in over.items():
            if od:
                reg = seg.regions[i]
                if EFF_REJUDGE:
                    key = name(reg)
                    if key not in memo:
                        memo[key] = (reg, reg.prim, verdict[id(reg)]() if verdict else judge(seg, reg))
                    elif keptcheck.ON:
                        keptcheck.same("stated surfaces judged", memo[key][2], judge(seg, reg), f"{reg.kind}, {len(reg.faces)} triangles")
                    res[i] = memo[key][2]
                else:
                    res[i] = verdict[id(reg)]() if verdict else judge(seg, reg)
        return over, res

    over, res = judge_all()
    if GIVE_BACK in ("1", "2") and getattr(seg, "_stated_opened", None):
        if _give_back(seg, res, given, rows):
            regs, lab = seg.regions, seg.label
            over, res = judge_all()
        seg._stated_opened = []
    # (DESIGN_RING_DETERMINED: two-row bands ask R2's join first, and R1 judges them after only if nothing takes them)
    rows2 = {i for i, od in over.items() if od and (RING_DETERMINED and _two_rows(seg, regs[i]) or _strip_ball(seg, regs[i]))}

    def r1(i):
        ok, q, m0, m1 = res[i]
        if ok:
            if q is not regs[i].prim:
                regs[i].prim = q
                rows.append(_row(seg, regs[i], "segmenter", "corrected", m0, m1))
                return 1
        elif GIVE_BACK == "2":
            rows.append(_row(seg, regs[i], "segmenter", "kept: freeform is not exact", m0, m1))
        else:
            to_ff.add(i)
            rows.append(_row(seg, regs[i], "segmenter", "freeform", m0, m1))
        return 0
    # R1
    for i, od in over.items():
        if not od or i in rows2:
            continue
        corrected += r1(i)
    # R2
    ff_kind = np.array([r.kind == "freeform" and not hasattr(r.prim, "motion") for r in regs] + [False], dtype=bool)
    for i, od in over.items():
        if od and i not in rows2:
            continue
        f = np.asarray(regs[i].faces, dtype=np.int64)
        nb = seg.nb[f]
        out = (nb >= 0) & (lab[np.maximum(nb, 0)] != i)
        cand = sorted({int(x) for x in lab[nb[out]] if x >= 0})
        P = seg.V[_corners(seg, f)]
        C = seg.V[seg.F[f]].mean(1)
        rows_o, cols_o = np.nonzero(out)
        g_o = nb[rows_o, cols_o]
        crease_o = (seg.fn[f[rows_o]] * seg.fn[g_o]).sum(1) < np.cos(np.radians(SMOOTH_DEG))
        best, bestd = None, np.inf
        for j in cand:
            rj = regs[j]
            if j in to_ff or rj.prim.kind not in FREEDOMS or hasattr(rj.prim, "geom") or not over.get(j, getattr(rj.prim, "exact", None) is not None):
                continue      # (only into a surface that is itself judged stated, or a tier-1 one)
            if j in rows2:
                continue      # (nor into another two-row band: it may move itself)
            if crease_o[lab[g_o] == j].any():
                continue      # never across a crease
            d = float(np.abs(rj.prim.distance(P)).max())
            if d > JOIN_LIM * _tests(seg) or d >= bestd:
                continue
            # corners on the shared border lie on both surfaces by construction (a shaft's flat, one strip of
            # triangles wide, has every corner on the cylinder): the piece's triangle centres must also lie on j as
            # closely as j's own triangles' centres do (their chord sag), plus the limit
            fj = np.asarray(rj.faces, dtype=np.int64)
            own = float(np.abs(rj.prim.distance(seg.V[seg.F[fj]].mean(1))).max()) if len(fj) else 0.0
            if float(np.abs(rj.prim.distance(C)).max()) > CENTRE_GROW * own + JOIN_LIM * _tests(seg):
                continue
            best, bestd = j, d
        if best is not None:
            joins[i] = best
            rows.append(_row(seg, regs[i], "two rows" if i in rows2 else "piece", "joined", None, bestd / _tests(seg)))
            continue
        if i in rows2:
            corrected += r1(i)      # (nothing takes the band: R1's verdict, as without the rule)
            continue
        # smooth into freeform area?
        rows_f, cols = np.nonzero(out)
        g = nb[rows_f, cols]
        smooth = (seg.fn[f[rows_f]] * seg.fn[g]).sum(1) >= np.cos(np.radians(SMOOTH_DEG))
        into = lab[g]
        if (smooth & (ff_kind[np.where(into >= 0, into, len(regs))] | np.isin(into, list(to_ff)))).any():
            to_ff.add(i)
            rows.append(_row(seg, regs[i], "piece", "freeform"))
        else:
            rows.append(_row(seg, regs[i], "piece", "left"))
    _trace(rows)
    if not to_ff and not joins:
        return 0, 0, corrected
    # joins first (their target stays), then the freeform cells: each connected set of triangles going to freeform,
    # with MMM's own freeform cells (not our locked patches, whose surface is fixed) it touches across smooth edges
    for i, j in joins.items():
        f = np.asarray(regs[i].faces, dtype=np.int64)
        regs[j].faces = np.concatenate([np.asarray(regs[j].faces, dtype=np.int64), f])
        regs[i].faces = f[:0]
    if REGROW and to_ff:
        # (DESIGN_STATED_REGROW: a refuted surface's triangles are offered to the tier 1 surfaces beside them first, as
        # open_locked's are; 00008748's exact torus, R 28.348 r 0.7715 with its corners within 2e-6 mm, ended where the
        # Segmenter's refuted pieces of the same tube went to freeform cells, and its face strayed 0.18 mm there)
        f_ff = np.concatenate([np.asarray(regs[i].faces, dtype=np.int64) for i in to_ff])
        was = lab[f_ff].copy()
        lab[f_ff] = -1
        _regrow(seg)
        back_ = lab[f_ff] < 0
        lab[f_ff[back_]] = was[back_]
        for i in to_ff:
            fi = np.asarray(regs[i].faces, dtype=np.int64)
            regs[i].faces = fi[lab[fi] == i]
    gone = set(joins) | set(to_ff)
    take = np.zeros(len(seg.F), bool)
    for i in to_ff:
        take[np.asarray(regs[i].faces, dtype=np.int64)] = True
    cells_of = {i for i, r in enumerate(regs) if isinstance(r.prim, FreeformSurface) and not getattr(r.prim, "locked", False)}
    tri_new = []
    flats = 0
    if take.any():
        # grow over adjacent unlocked cells across smooth edges, then fit
        lab_now = lab.copy()
        rows_ = np.repeat(np.arange(len(seg.F)), 3)
        cols_ = seg.nb.reshape(-1)
        m = cols_ >= 0
        rows_, cols_ = rows_[m], cols_[m]
        sm = (seg.fn[rows_] * seg.fn[cols_]).sum(1) >= np.cos(np.radians(SMOOTH_DEG))
        hit = sm & take[rows_] & np.isin(lab_now[cols_], sorted(cells_of))
        touch = {int(x) for x in np.unique(lab_now[cols_[hit]])}
        for c in touch:
            take[np.asarray(regs[c].faces, dtype=np.int64)] = True
            gone.add(c)
        from scipy import sparse
        from scipy.sparse.csgraph import connected_components
        e = take[rows_] & take[cols_] & sm      # (across smooth edges only: a cell over a crease spans two faces)
        G = sparse.coo_matrix((np.ones(int(e.sum()), dtype=np.int8), (rows_[e], cols_[e])), shape=(len(seg.F),) * 2)
        _, comp = connected_components(G, directed=False)
        flats_of = lambda faces: _as_flats(seg, faces) if REFUTED_TO_FLATS and getattr(seg, "sf_lab", None) is not None else None
        sets = [np.nonzero((comp == c) & take)[0] for c in np.unique(comp[take])]
        cells_of = lambda k: fit_freeform_cells(seg, sets[k])
        if piecework.CELLS:
            # (EFF_SHARE_CELLS: every set that isn't a few flats asked ahead; neither question reads what the other sets came to)
            known = [flats_of(f) for f in sets]
            flats_of = lambda faces, known=iter(known): next(known)
            cells_of = cells_ahead(seg, [np.zeros(0, dtype=np.int64) if b else f for f, b in zip(sets, known)])
        for k_set, faces in enumerate(sets):
            back = flats_of(faces)
            if back:
                tri_new.extend(back)
                flats += len(back)
                continue
            try:
                tri_new.extend(cells_of(k_set))
            except Exception as e:  # a set that won't fit stays as it was: its regions are kept
                faults.caught(e)
                for i in [i for i in gone if i not in joins and np.isin(np.asarray(regs[i].faces), faces).any()]:
                    gone.discard(i)
    keep = [r for i, r in enumerate(regs) if i not in gone and len(r.faces)]
    out = keep + tri_new
    new_lab = np.full(len(seg.F), -1, dtype=np.int64)
    for k, r in enumerate(out):
        new_lab[np.asarray(r.faces, dtype=np.int64)] = k
    seg.regions, seg.label = out, new_lab
    if flats:
        seg.report.log(f"STATED {flats} exact flat(s) that a loose surface had covered stay flats of their own")
    return len(to_ff), len(joins), corrected


def _polish(p, P):
    """The surface p brought onto the corners P by least squares on their own distances (its axis turned in its
    tangent plane). The kinds' fits work from facet normals, good to about a degree: on a seed's few corners they stop
    some 1e-2 mm off (00005599's torus seeds: 6e-3 to 9e-3 mm), far above an exact limit of 2e-5. None if it fails."""
    from scipy.optimize import least_squares
    from .fitting import Cone, Cylinder, Sphere, Torus

    def basis(d):
        d = np.asarray(d, float) / np.linalg.norm(d)
        e = np.eye(3)[int(np.argmin(np.abs(d)))]
        u = np.cross(d, e); u /= np.linalg.norm(u)
        return d, u, np.cross(d, u)

    k = p.kind
    if k == "plane":
        c = P.mean(0)
        n = np.linalg.svd(P - c, full_matrices=False)[2][-1]
        q = type(p)(c, n)
        return q
    if k == "sphere":
        x0, mk = np.r_[p.c, p.r], lambda x: Sphere(x[:3], x[3])
    else:
        d0, u, v = basis(p.d)
        dir_ = lambda x: (d0 + x[0] * u + x[1] * v) / np.linalg.norm(d0 + x[0] * u + x[1] * v)
        if k == "cylinder":
            x0, mk = np.r_[0.0, 0.0, p.a, p.r], lambda x: Cylinder(x[2:5], dir_(x), x[5])
        elif k == "cone":
            x0, mk = np.r_[0.0, 0.0, p.apex, p.alpha], lambda x: Cone(x[2:5], dir_(x), x[5])
        elif k == "torus":
            x0, mk = np.r_[0.0, 0.0, p.c, p.R, p.r], lambda x: Torus(x[2:5], dir_(x), x[5], x[6])
        else:
            return None
    try:
        x = least_squares(lambda x: mk(x).distance(P), x0, method="trf", x_scale="jac", ftol=1e-15, xtol=1e-15,
                          gtol=1e-15, max_nfev=400).x     # (the default tolerances are relative: with residuals of
        # 1e-6 they stopped 1e-4 off on 00007321's cylinder)
        q = mk(x)
    except Exception as e:  # a polish that fails is a seed that holds nothing
        faults.caught(e)
        return None
    for key, val in p.__dict__.items():
        if key not in q.__dict__:
            setattr(q, key, val)
    return q


PROFILE_NEED = dict(cylinder=3, cone=3, sphere=3, torus=4)   # distinct profile points a seed on a turned surface
                     # must show: one more than its profile curve's freedoms (a line 2, a circle 3, a sphere's circle on
                     # its axis 2), so that the corners state the profile and don't only meet it
PROFILE_GRID = 0.02  # share of the seed's size: corners closer than this in (height, radius) are one profile point


def _profile_told(q, P, axis=None):
    """Whether the seed's corners state q's profile. A band of a turned surface one triangle wide has its corners on
    two circles round the axis, and a cone passes through any two circles exactly: on 00005674 two such seeds on the
    designer's fillet torus (r 0.127) passed as cones at the exact limit and cut 37 triangles each out of it."""
    if q.kind == "plane":
        return True
    if q.kind == "sphere":
        d = axis if axis is not None else getattr(q, "axis", None)
        if d is None:
            return True       # (no axis to measure a profile round: the four corners over its freedoms stand)
        c = q.c
    else:
        d = q.d
        c = getattr(q, "a", getattr(q, "apex", getattr(q, "c", None)))
    d = np.asarray(d, float) / np.linalg.norm(d)
    rel = P - np.asarray(c, float)
    h = rel @ d
    rho = np.linalg.norm(rel - np.outer(h, d), axis=1)
    g = PROFILE_GRID * float(np.linalg.norm(P.max(0) - P.min(0)))
    if g <= 0:
        return False
    return _profile_points(np.c_[h, rho], g)[0] >= PROFILE_NEED.get(q.kind, 3)


PROFILE_CELLS = os.environ.get("EFF_PROFILE_CELLS", "0") == "1"
PROFILE_CELLS_FROM = 800        # corners from which it is asked whether the cells are quicker; below, the pairs take less than some 8 ms whatever the corners do
PROFILE_CROWD = 160             # ... and they are where the squares of the cells' corners come to more than this many for each cell: rows and arcs give 1,000 and more, corners that fill
                                # the profile 1 to 160 (measured on 90 made sets of 50 to 30,000 corners: 0.28 s in all this way, 0.26 at best, at most 16 ms lost on one)


def _profile_points(Q, g):
    """(how many, which one each corner belongs to) of the points a surface's corners make on its profile: corners Q (height, radius) no farther than g apart are one
    point, and so are those joined by a chain of such corners.

    Asked of every pair of corners it grows by the square: a cylinder's corners stand on a few rows, all of a row at one place of the profile. On a made housing of
    244,569 triangles the pairs took 35 s for each claim, three claims a conversion, and some 3 GB; a million triangles would ask for sixteen times that. With
    EFF_PROFILE_CELLS the corners are put into square cells so small that any two in one cell are one point. g is a share of the profile's size, so there are
    some thousands of cells at most whatever the mesh. Two cells near each other are then joined if their nearest corners lie within g, asked only while they aren't joined
    already. The same points come out, numbered the same way: by their first corner. Where the corners fill the profile there are nearly as many cells as corners and few pairs, and the
    pairs are asked as before (30,000 such corners took 0.36 s by cells and 0.02 by pairs)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree

    def by_pairs():
        pairs = cKDTree(Q).query_pairs(g, output_type="ndarray")
        return connected_components(coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(Q),) * 2), directed=False)
    if not (PROFILE_CELLS and g > 0 and len(Q) >= PROFILE_CELLS_FROM):
        return by_pairs()
    at = np.floor((Q - Q.min(0)) / (g / 1.5)).astype(np.int64)      # (two corners of one cell are at most 0.95 g apart; two within g at most two cells)
    wide = int(at[:, 1].max()) + 5
    key, cell, many_in = np.unique(at[:, 0] * wide + at[:, 1], return_inverse=True, return_counts=True)
    if float((many_in.astype(float) ** 2).sum()) <= PROFILE_CROWD * len(key):
        return by_pairs()
    order = np.argsort(cell, kind="stable")
    ends = np.r_[0, np.cumsum(np.bincount(cell))]
    place = {int(k): i for i, k in enumerate(key)}
    up = list(range(len(key)))

    def top(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i
    trees = {}
    # (nearest cells first: most of the farther ones are joined by then)
    for dx, dy in ((0, 1), (1, 0), (1, 1), (1, -1), (0, 2), (2, 0), (1, 2), (1, -2), (2, 1), (2, -1), (2, 2), (2, -2)):
        for i, k in enumerate(key.tolist()):
            j = place.get(k + dx * wide + dy)
            if j is None or top(i) == top(j):
                continue
            if ends[j + 1] - ends[j] < ends[i + 1] - ends[i]:
                few, many = j, i
            else:
                few, many = i, j
            A, B = Q[order[ends[few]:ends[few + 1]]], order[ends[many]:ends[many + 1]]
            if many not in trees:
                trees[many] = cKDTree(Q[B])
            D = A - Q[B[trees[many].query(A)[1]]]
            if ((D * D).sum(1) <= g * g).any():
                up[top(i)] = top(j)
    root = np.array([top(i) for i in range(len(key))])[cell]
    _, first, ring = np.unique(root, return_index=True, return_inverse=True)
    number = np.empty(len(first), dtype=np.int32)
    number[np.argsort(first)] = np.arange(len(first), dtype=np.int32)
    return len(first), number[ring]


def _seeds_of_patch(rf_, cap, used, F, V, fn, fa, nb, ext, tol, lim):
    """The seeds of one freeform patch (rf_: its triangles, all of them taken) for patch_seeds: ([(the seed's triangles, the
    surface on its corners) for each that passed], seeds tried). It reads the patch's own triangles and corners and nothing
    else of the mesh, and marks in ``used`` (a flag a triangle) those its seeds took; a worker process runs it on those
    rows alone (_patch_job)."""
    from .fitting import Cone, Cylinder, Plane, Sphere, Torus
    cos_s = np.cos(np.radians(SMOOTH_DEG))
    out, fails, n = [], 0, 0
    own = np.zeros(len(F), bool)
    own[rf_] = True
    # (seeds spread over the patch's triangles by size, not the largest first: on 00005599 the designer's torus
    # has smaller triangles than the freeform faces beside it in the same patches, and the largest-first seeds
    # all fell on those)
    order = rf_[np.argsort(-fa[rf_], kind="stable")]
    order = order[np.unique(np.linspace(0, len(order) - 1, min(len(order), 3 * cap)).round().astype(np.int64))]
    for s in order:
        if n >= cap or fails >= FAIL_RUN:
            break
        if used[s]:
            continue
        ring, patch, rings = [int(s)], {int(s)}, 0
        while rings < SEED_RINGS and ring and (rings < 2 or len(np.unique(F[list(patch)])) < SEED_CORNERS):
            nxt = []
            for t in ring:
                for u in nb[t]:
                    if u >= 0 and own[u] and u not in patch and fn[u] @ fn[t] >= cos_s:
                        patch.add(int(u)); nxt.append(int(u))
            ring = nxt
            rings += 1
        tris = np.fromiter(patch, np.int64)
        used[tris] = True
        n += 1
        vi = np.unique(F[tris])
        P = V[vi]
        N = np.zeros_like(P)
        if EFF_SEED_STOP:
            # (the same sums in the same order as the loop below: triangle by triangle, its corners in turn)
            np.add.at(N, np.searchsorted(vi, F[tris]).ravel(), np.repeat(fn[tris] * fa[tris, None], 3, axis=0))
        else:
            pos = {v: i for i, v in enumerate(vi)}
            for t in tris:
                for v in F[t]:
                    N[pos[v]] += fn[t] * fa[t]
        N /= np.maximum(np.linalg.norm(N, axis=1), 1e-30)[:, None]
        C = V[F[tris]].mean(1)
        held_by = []      # every kind that holds the seed's corners at the exact limit, facing its way
        pick = None
        for cls in (Plane, Cylinder, Cone, Sphere, Torus):
            if len(vi) < FREEDOMS[cls.kind] + SPARE:
                continue
            try:
                p = cls.fit(P, N, ext=ext)
            except Exception as e:  # a solve that fails is a seed that holds nothing
                faults.caught(e)
                continue
            if p is None or p.degenerate(ext):
                continue
            if float(np.abs(p.distance(P)).max()) > 2.0 * tol:
                continue      # (nowhere near: not worth polishing)
            q = _polish(p, P)
            if q is None or q.degenerate(ext):
                continue
            if (float(np.abs(q.distance(P)).max()) <= lim
                    and float(np.min(np.abs((q.normal(C) * fn[tris]).sum(1)))) >= FACING):
                held_by.append(q)
                # (EFF_SEED_STOP: the first kind held whose profile the corners state is the one chosen below, and
                # a plane's, cylinder's or cone's verdict needs no later kind; a sphere's needs the torus's axis,
                # so from the sphere on all are fitted as before. Second efficiency review G-h: the same output)
                if EFF_SEED_STOP and q.kind in ("plane", "cylinder", "cone") and _profile_told(q, P):
                    pick = q
                    break
        # (the simplest kind whose profile the corners state; a sphere's profile is counted round the axis of a
        # turned surface that holds the same corners, as a band of a torus has its corners on two circles, which a
        # sphere passes through exactly too: on 00005674 two such seeds became spheres in the designer's torus)
        axes = [(h.d) for h in held_by if h.kind in ("cylinder", "cone", "torus")]
        ok = False
        if pick is not None:
            ok, q = True, pick
        for q in ([] if pick is not None else held_by):
            told = all(_profile_told(q, P, d) for d in axes) if q.kind == "sphere" else _profile_told(q, P)
            if told:
                ok = True
                break
        if ok:
            fails = 0
            out.append((tris, q))
        else:
            fails += 1
    return out, n


def _patch_job(n, m, rf_, vi, cap, F, V, fn, fa, nb, ext, tol, lim):
    """In a worker process: _seeds_of_patch on one patch of a mesh of n triangles and m corners, sent as its own rows alone
    (rf_: its triangles, vi: their corners). The rows are laid out at their own numbers in empty arrays of the mesh's size,
    since the order in which a seed's triangles are gathered, and with it the last digit of a sum, follows from the numbers."""
    def laid(size, at, rows):
        a = np.zeros((size,) + rows.shape[1:], rows.dtype)
        a[at] = rows
        return a
    return _seeds_of_patch(rf_, cap, np.zeros(n, bool), laid(n, rf_, F), laid(m, vi, V), laid(n, rf_, fn), laid(n, rf_, fa),
                           laid(n, rf_, nb), ext, tol, lim)


def _patches_shared(todo, here, seg, lim):
    """(EFF_PATCH_POOL) What _seeds_of_patch gives for each patch of ``todo`` [(its triangles, its most seeds)], in todo's
    order, worked out in the worker processes; None where they are not to be had or not worth it, and the caller goes one
    by one as before.

    A patch's seeds read their own patch alone, and no triangle is in two patches, so the patches can be worked out in any
    order and at once, each by the same function on the same numbers. This process takes its share: at a patch's turn, if no
    worker has begun it, it is worked out here (``here``), and so is one whose worker failed. 2026-12-28, ABC 00006562: 326
    seeds in 81 patches took 42 s of the 56 before its segmentation, and all that time the workers had nothing to do."""
    from mms2c import workers
    if len(todo) < 2 or sum(cap for _, cap in todo) < PATCH_POOL_SEEDS or len(seg.F) > PATCH_POOL_TRIS:
        return None
    every = np.concatenate([rf_ for rf_, _ in todo])
    if len(np.unique(every)) != len(every):
        return None             # (a triangle in two patches: then the first patch's seeds bind the second's)
    pool = workers.get(wait=False)
    if pool is None or not workers.same_numbers(pool):
        return None
    F, V, fn, fa, nb = seg.F, seg.V, seg.fn, seg.fa, seg.nb
    # (those with the most seeds first, so that none of them is left running alone at the end)
    order = sorted(range(len(todo)), key=lambda k: -todo[k][1])
    jobs, got = {}, {}
    try:
        for k in order:
            rf_, cap = todo[k]
            vi = np.unique(F[rf_])
            jobs[k] = pool.submit(_patch_job, len(F), len(V), rf_, vi, cap, F[rf_], V[vi], fn[rf_], fa[rf_], nb[rf_],
                                  seg.ext, seg.tol, lim)
    except Exception as fault:  # (the workers broke down: what they haven't got is worked out here)
        faults.caught(fault)
        workers.broken()
    for k in order:
        job = jobs.get(k)
        if job is None or job.cancel() or not faults.clean(job):
            got[k] = here(*todo[k])
            continue
        got[k] = job.result()
        if keptcheck.ON:
            keptcheck.same("seeds of freeform patches", got[k], here(*todo[k]), f"a patch of {len(todo[k][0])} triangles")
    return [got[k] for k in range(len(todo))]


def patch_seeds(seg, held):
    """Seeds inside our locked freeform patches for the exact claim (DESIGN_PATCH_SEEDS=1), asked the cheap question
    first. The claim lets these patches be grown through but never seeds in them, as every seed of a patch on a true
    freeform surface was solved and grown at the ordinary tolerance for nothing (121 -> 361 s on ABC 00009780). But a
    simple surface the mesh states can lie entirely under them: on 00005599 nine patches covered the designer's torus
    (R 11.4277, r 2, the corners on it to 2e-7 mm), nothing solved it, and a sweep took it in with its neighbours.
    So each seed is a few rings of triangles (not across edges sharper than SMOOTH_DEG, only triangles of its
    own patch, as a ring run into the next patch crossed onto another designer face; two rings, more up to SEED_RINGS until it has SEED_CORNERS corners), the five kinds are fitted to its own
    corners and polished on their distances, and it is offered to the claim only if one of them holds every corner at
    the exact limit and the triangles face its way (after Tuna's Claude's stated share, bench/stated_share.py on
    tuna/stated-share: 0% on organic meshes and scans, 99.9-100% on parts drawn from simple surfaces). A freeform
    patch's corners lie on nothing simple past a few triangles, so nearly every seed there dies at that test. Seeds
    per patch: one per SEED_TRIS triangles' area, at most SEED_CAP, none after FAIL_RUN failures in a row. Returns
    ([(the seed's triangles, the surface on its corners) for each that passed], seeds tried)."""
    lim, F, fa, lab = _tests(seg), seg.F, seg.fa, seg.label
    mean_a = float(fa.mean())
    out, tried_n = [], 0
    used = np.zeros(len(F), bool)
    # (seg.patch_evidence[id(patch surface)] = [seeds tried, passed, grown as claims]: for merged's choice of the
    # areas to compare (the Efficiency worker's one-way rule: a patch none of whose seeds passed, of enough tried, is
    # no reason to compare its area). seg.patch_seed_src: each passing seed's patch, beside the list returned. The
    # patch surfaces are our features' own objects, the same in the first segmentation and its rerun.)
    ev = seg.__dict__.setdefault("patch_evidence", {})
    src = seg.__dict__["patch_seed_src"] = []
    whose, todo = [], []
    for reg, rf_ in held:
        rf_ = rf_[lab[rf_] >= 0]
        if len(rf_):
            whose.append(id(reg.prim))
            todo.append((rf_, int(min(SEED_CAP, max(1, round(float(fa[rf_].sum()) / mean_a / SEED_TRIS))))))

    def here(rf_, cap, used=None):
        return _seeds_of_patch(rf_, cap, np.zeros(len(F), bool) if used is None else used, F, seg.V, seg.fn, fa, seg.nb,
                               seg.ext, seg.tol, lim)

    found = _patches_shared(todo, here, seg, lim) if EFF_PATCH_POOL else None
    for k, (rf_, cap) in enumerate(todo):
        passed, n = here(rf_, cap, used) if found is None else found[k]
        e_ = ev.setdefault(whose[k], [0, 0, 0])
        e_[0] += n
        e_[1] += len(passed)
        out.extend(passed)
        src.extend([whose[k]] * len(passed))
        tried_n += n
    return out, tried_n
