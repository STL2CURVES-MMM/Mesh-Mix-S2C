# New 2026-12-23 (DESIGN_TURNED_PROFILE, off by default):
# the turned reading's profile read through the frozen tools (mmm/profile/) and made one cubic B-spline.
# 2026-12-28 (DESIGN_TURNED_NO_FOLD, standing on): how far a profile turns, over any stretch of it, beyond what the mesh bends there (turns_more).
# 2026-12-30 (EFF_TURNED_ASK, standing on, speed only): an outline of several runs is refused before it is split (read).
# 2026-12-24: neighbouring segments are joined while the curve stays within JOIN_SHARE of J of the read one (joined).
"""A turned face's profile read along the mesh's own section and made one cubic B-spline (sweep._fit_turned_about, under
DESIGN_TURNED_PROFILE).

The turned reading held its profile to the corners alone: the corners were averaged into cells one limit wide, and a smoothing
spline was lowered until every corner lay within the limit. On one FreeCAD part that passed a face 211 J wrong between its
corners (section 1). A fit held only at the corners may do anything
between them. Here the profile follows the section the mesher placed:

1. The face's corners, in the profile plane, are grouped into feet and ordered, and the single run of feet is split into lines,
   circles and free pieces (profile.section_v1.section_pieces, with the turned limit J and, where the mesher's rule is read, the
   face chords' turn bound).
2. Each chord between consecutive feet becomes a cubic Hermite segment whose tangent length is the chord's length (fit_v1's
   convention). On a line piece the tangent runs along the fitted line, so a straight design span stays straight. On a circle
   piece it is the fitted circle's tangent. On a free piece it is fit_v1.fit_piece's, which holds each chord's sag within its
   allowance plus J.
3. Where two pieces meet, their own tangents at the shared foot decide. If they differ by more than the two chords' cones
   (fit_piece's cone, 2 atan(2 (A(L) + J) / L)), the profile creases there. Otherwise the pieces share one tangent: the
   line's, else the circle's, else their mean. Two lines, or two free pieces cut apart by the angle bound, always meet at a
   crease. Where the mesher's rule isn't read, a free piece keeps the circle tangents fit_piece starts from, held at its feet
   only, and the cones are J's alone.
4. Neighbouring segments between two creases are joined into one, as many as one cubic holds within JOIN_SHARE of J of the
   segments it replaces (joined()). A line becomes one segment and an arc a few, where the mesh's own rings had given one each: a
   user's profile of 17 lines and arcs carried 479 segments, and the walks of its edges over that surface took 741 of
   the conversion's 1,697 s (12-24).
5. The segments make one cubic B-spline (parameter 0 to 1, each segment's share its tangent length). Joints get double knots:
   there each segment's derivative is the profile's length times the unit tangent on both sides, so the curve is C1. Creases
   get triple knots.

The pass mark (between(), read by sweep._fit_turned_about) has two parts. Every corner lies within J of the curve. Every mesh
edge's gap from the curve (profile.between_chords_v3) lies within its face-chord allowance (profile.allowance_v2, kind "face")
plus J. Where the mesher's rule isn't read, the gaps would only be reported, not judged (requirement
3), so they are read only under the log switch DESIGN_TURNED_GAPS_LOG: they cost 15 to 29 s on a face of 10,000 triangles.
"""
import os

import numpy as np

ASK_RUNS = os.environ.get("EFF_TURNED_ASK", "0") == "1"   # speed only: see read
SAMPLE_STEP = 1.0                       # the profile's dense polyline: one point per this many limits along it (as before 12-23)
SAMPLES_MIN, SAMPLES_MAX = 2000, 400000  # bounds on that polyline's points (16 bytes each: at most 6.4 MB)
SAME_TANGENT = 1e-12                    # radians: two tangents at a foot closer than this are one; anything more is a crease
JOIN_SHARE = 0.25                       # share of J (so 2 of the file's floors) a joined segment may stray from the segments it replaces:
#                                         with a corner's own rounding, at most sqrt 3 floors, a foot stays within E's 4 floors
JOIN_POINTS = 8                         # points of each replaced segment held against the joined one
JOIN_TURN = np.pi / 3                   # radians: a joined segment's end tangents leave its chord by at most this (one cubic is
#                                         an arc's to 1e-3 of the radius there, far past any J: a bound on the search, not a fit)
FOLD_POINTS = 12                        # (turns_more) places of the profile looked at between two of its knots
JOIN_NEWTON = 4                         # Newton steps of each held point's foot on the joined cubic

# the last reading's info (sweep._profile_about sets it, cad's turned log reads and clears it): a declined reading carries no
# curve to hang it on. Candidates are read one at a time in one process, so one slot is enough.
LAST = {}


def _ang(v):
    return float(np.arctan2(v[1], v[0]))


def _wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def _unit(a):
    return np.array([np.cos(a), np.sin(a)])


def no_rule(rule):
    return rule is None or rule.get("verdict") in (None, "no rule")


def face_allowance(L, rule):
    """each face chord's sag allowance, without J, under the read rule (allowance_v2, kind "face"; for the verdict "either" the
    loosest of its readings at each length), or None where no rule was read"""
    from .profile.allowance_v2 import allowance

    if no_rule(rule):
        return None
    if rule["verdict"] == "either":
        return np.max([allowance(L, e["deflection_hi"], e["angle_hi"], "face") for e in rule["either"]], axis=0)
    return allowance(L, rule["deflection_hi"], rule["angle_hi"], "face")


def angle_bound(rule):
    """the turn bound that cuts a free piece (section_v1.split_run): twice the mesher's angle, 4 angle_hi (the read angle_hi is
    half the stated angle, and a face chord's normals turn up to twice the stated angle: allowance_v2's note). None where no
    angle is read, or where one of the "either" readings has none (no cut is then safe)."""
    if no_rule(rule):
        return None
    if rule["verdict"] == "either":
        a = [e["angle_hi"] for e in rule["either"]]
        return None if not a or any(x is None for x in a) else 4.0 * max(a)
    return None if rule["angle_hi"] is None else 4.0 * rule["angle_hi"]


def _segment(P0, P1, t0, t1, h):
    """the power-form coefficients (c3, c2, c1, c0) over 0 to 1 of the cubic from P0 to P1 with tangents of length h at the
    angles t0 and t1"""
    a, b = h * _unit(t0), h * _unit(t1)
    return 2 * P0 - 2 * P1 + a + b, -3 * P0 + 3 * P1 - 2 * a - b, a, P0


def _on_segment(c, u):
    u = np.asarray(u, float)[:, None]
    return ((c[0] * u + c[1]) * u + c[2]) * u + c[3]


def joined(P, a0, a1, crease, bound):
    """The fewest segments a forward search finds that hold the read profile within bound: [(first foot, last foot, tangent
    angles at both ends, tangent length)] in order, and the largest stray. P (m, 2): the feet; a0, a1, crease: tangents()'s.
    From each joint the segment is grown (doubling, then halving the step) while one cubic, with the read tangents at its two feet,
    passes within bound of JOIN_POINTS points of every segment it replaces. Both its tangents are L / cos(turn / 4)^2 long, L its
    chord and turn the angle between its end tangents taken as one arc: exact to the sixth order on a circle, and L on a line.
    A joined segment never crosses a crease. A chord left alone keeps the read segment, tangents one chord long."""
    P = np.asarray(P, float)
    m = len(P)
    L = np.linalg.norm(np.diff(P, axis=0), axis=1)
    v = np.linspace(0.0, 1.0, JOIN_POINTS + 1)[:-1]
    R = np.vstack([_on_segment(_segment(P[k], P[k + 1], a0[k], a1[k], L[k]), v) for k in range(m - 1)] + [P[-1:]])
    run = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=1))]

    def stray(i, j):
        C = P[j] - P[i]
        chord = float(np.linalg.norm(C))
        if chord <= 0:
            return np.inf, 0.0
        c = _ang(C)
        d0, d1 = abs(_wrap(a0[i] - c)), abs(_wrap(a1[j - 1] - c))
        if max(d0, d1) > JOIN_TURN:
            return np.inf, 0.0
        h = chord / float(np.cos((d0 + d1) / 4.0)) ** 2
        seg = _segment(P[i], P[j], a0[i], a1[j - 1], h)
        lo, hi = i * JOIN_POINTS, j * JOIN_POINTS
        X = R[lo:hi + 1]
        u = (run[lo:hi + 1] - run[lo]) / (run[hi] - run[lo])
        for _ in range(JOIN_NEWTON):
            off = _on_segment(seg, u) - X
            d = (3 * seg[0] * u[:, None] + 2 * seg[1]) * u[:, None] + seg[2]
            u = np.clip(u - (off * d).sum(1) / np.maximum((d * d).sum(1), 1e-300), 0.0, 1.0)
        if (np.diff(u) < 0).any():      # (the held points' feet run back along it: not the same course)
            return np.inf, h
        return float(np.linalg.norm(_on_segment(seg, u) - X, axis=1).max()), h

    out, i, worst = [], 0, 0.0
    while i < m - 1:
        end = next((k for k in range(i + 1, m - 1) if crease[k]), m - 1)
        good, bad, step, best = i + 1, None, 1, (0.0, float(L[i]))
        while good < end and (bad is None or bad - good > 1):
            j = min(good + step, end) if bad is None else (good + bad) // 2
            got = stray(i, j)
            if got[0] <= bound:
                good, best, step = j, got, 2 * step
            else:
                bad = j
        out.append((i, good, float(a0[i]), float(a1[good - 1]), best[1]))
        worst = max(worst, best[0])
        i = good
    return out, worst


def spline_of_segments(P, segs, crease):
    """One cubic B-spline (scipy BSpline over 0 to 1) of joined()'s segments, each taking its tangent length's share of the
    parameter: double knots at the joints (C1), triple at the creases (C0)."""
    from scipy.interpolate import BSpline

    P = np.asarray(P, float)
    H = np.array([s[4] for s in segs])
    u = np.r_[0.0, np.cumsum(H)] / H.sum()
    u[-1] = 1.0
    poles, knots = [P[0]], [0.0] * 4
    for n, (i, j, t0, t1, h) in enumerate(segs):
        poles += [P[i] + h / 3.0 * _unit(t0), P[j] - h / 3.0 * _unit(t1)]
        if n < len(segs) - 1:
            if crease[j]:
                poles.append(P[j])
            knots += [u[n + 1]] * (3 if crease[j] else 2)
    poles.append(P[-1])
    return BSpline(np.asarray(knots + [1.0] * 4), np.asarray(poles).T, 3, axis=1)


def _circle_tangents(R, cd):
    """fit_piece's starting tangents: at each foot the circle through it and its two neighbours (at the ends, the first or
    last three feet); a part of two feet runs along its chord"""
    from .profile.fit_v1 import circle_tangent

    n = len(R)
    if n < 3:
        return np.full(n, cd[0])
    return np.array([circle_tangent(R[0], R[1], R[2], 0) if i == 0 else
                     circle_tangent(R[-3], R[-2], R[-1], 2) if i == n - 1 else
                     circle_tangent(R[i - 1], R[i], R[i + 1], 1) for i in range(n)])


def tangents(P, pieces, A_of, lim):
    """The tangent angles at both ends of every chord (a0, a1) and the creases, for the feet P (m, 2) split into pieces
    [(first foot, last foot, kind)] in order (consecutive pieces share a foot); see the module's note, steps 2 and 3.
    A_of(L): each chord's sag allowance without J, or None where the mesher's rule isn't read: a free piece then takes the
    circle tangents fit_piece starts from, held at its feet only ("corners only"), and the cones that
    tell a crease at a junction are J's alone. lim: J."""
    from .profile import fit_v1, section_v1

    P = np.asarray(P, float)
    m = len(P)
    Cd = np.diff(P, axis=0)
    L = np.linalg.norm(Cd, axis=1)
    cd = np.arctan2(Cd[:, 1], Cd[:, 0])
    Phi = 2.0 * np.arctan(2.0 * ((0.0 if A_of is None else A_of(L)) + lim) / np.maximum(L, 1e-300))
    a0, a1 = np.full(m - 1, np.nan), np.full(m - 1, np.nan)
    crease = np.zeros(m, bool)
    for a, b, kind in pieces:
        R = P[a:b + 1]
        n = len(R)
        if kind == "line":
            v = R[-1] - R[0]
            if n > 2:
                _, _, vt = np.linalg.svd(R - R.mean(0), full_matrices=False)
                v = vt[0] if vt[0] @ v >= 0 else -vt[0]
            parts = [(0, n - 1, np.full(n, _ang(v)))]
        elif kind == "circle":
            c, _ = section_v1._circle_fit(R)
            rel = R - c
            dR = np.diff(R, axis=0)
            s = 1.0 if float((rel[:-1, 0] * dR[:, 1] - rel[:-1, 1] * dR[:, 0]).sum()) >= 0 else -1.0
            # (s (-y, x): the circle's tangent at each foot, turning the way the piece runs)
            parts = [(0, n - 1, np.arctan2(s * rel[:, 0], -s * rel[:, 1]))]
        elif A_of is None:
            parts = [(0, n - 1, _circle_tangents(R, cd[a:b]))]
        else:
            parts = fit_v1.fit_piece(R, A_of, lim)
        for fa, fb, th in parts:
            th = np.full(fb - fa + 1, cd[a + fa]) if th is None else np.asarray(th, float)
            a0[a + fa:a + fb] = th[:-1]
            a1[a + fa:a + fb] = th[1:]
            if fa > 0:
                crease[a + fa] = True
    for (_, j, kl), (_, _, kr) in zip(pieces, pieces[1:]):
        # (each piece's own tangent at the foot they share: past the two chords' cones apart, no one tangent holds both)
        tl, tr = a1[j - 1], a0[j]
        if (kl == kr and kl in ("line", "free")) or abs(_wrap(tl - tr)) > Phi[j - 1] + Phi[j]:
            crease[j] = True
            continue
        if kl == "line" or (kl == "circle" and kr == "free"):
            t = tl
        elif kr == "line" or (kr == "circle" and kl == "free"):
            t = tr
        else:
            t = _ang(_unit(tl) + _unit(tr))
        a1[j - 1] = a0[j] = t
    for j in range(1, m - 1):
        if not crease[j] and abs(_wrap(a1[j - 1] - a0[j])) > SAME_TANGENT:
            crease[j] = True
    return a0, a1, crease


def closes(seq, foot, pos, tris):
    """Whether the mesh closes the section between the run's two ends: some mesh edge's shorter way between its two feet goes
    through the gap between the ends, not along the run. section_v1 calls a run closed only where an edge joins its two end feet
    themselves, and on a freely meshed face the edges there may all skip past them: the known-answer ring's profile (12-24, 867 feet,
    closed in the design) was read as open with a gap of 1.27 file units, 41,664 J, while 202 triangles stood across the gap, off
    any surface. No taken face of ring_cut or of test part 5 has such an edge (14 faces)."""
    from .profile import section_v1

    P = np.asarray(pos, float)[np.asarray(seq)]
    if len(P) < 3:
        return False
    at = np.full(len(pos), np.nan)
    at[np.asarray(seq)] = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    E, _ = section_v1._edges(np.asarray(tris, np.int64))
    along = np.abs(at[foot[E[:, 0]]] - at[foot[E[:, 1]]])
    return bool((at[seq[-1]] - along + np.linalg.norm(P[0] - P[-1]) < along).any())


def read(Q, tris, lim, rule=None):
    """(spline, info) for a turned face, or (None, info) with info["why"] saying why not. Q: its corners in the profile plane
    (n, 2), as (radius, height); tris: its triangles as indices into Q; lim: J; rule: the mesher's rule (profile.rule), or None.
    info: order, feet (and where they lie, points), segments (after joining, with their largest stray in J), pieces by kind (count, share of the
    profile's length, share of the face's area about the axis), creases,
    length, and fit_v1's counts for this face."""
    from .profile import fit_v1, section_v1

    Q = np.asarray(Q, float)
    info = {"why": None}
    if ASK_RUNS:
        # (only an outline of one run is read on, and splitting the runs into lines and arcs takes the square of their feet: on a nut's thread, where
        # nearly every corner is a foot of its own, 62 s went into outlines of 3, 7 and 11 runs that were refused right after. The feet of an outline
        # of one run are put in order twice; section_v1 is a frozen copy)
        runs, _, _, how = section_v1.order_feet(Q, np.asarray(tris), lim)
        if len(runs) != 1:
            info.update(order=how["order"], runs=len(runs), three=int(how["three"]), why="not one curve")
            return None, info
    sec = section_v1.section_pieces(Q, np.asarray(tris), lim, angle_hi=angle_bound(rule))
    info.update(order=sec["order"], runs=len(sec["runs"]), three=int(sec["three"]))
    if len(sec["runs"]) != 1:
        info["why"] = "not one curve"
        return None, info
    seq, closed = sec["runs"][0]
    if closed or closes(seq, sec["foot"], sec["pos"], tris):
        # (a closed profile that is not all the way round: the open spline can't hold it yet; counted, so it can be weighed)
        info["why"] = "closed profile"
        return None, info
    seq = list(seq)
    pieces = [(list(x), kind) for x, kind, _ in sec["pieces"]]
    if pieces and pieces[0][0][0] != seq[0]:
        pieces = [(x[::-1], kind) for x, kind in pieces[::-1]]
    through = pieces[0][0] + [f for x, _ in pieces[1:] for f in x[1:]] if pieces else []
    if through != seq or len(seq) < 2:
        info["why"] = "pieces out of order"
        return None, info
    P = np.asarray(sec["pos"], float)[np.asarray(seq)]
    L = np.linalg.norm(np.diff(P, axis=0), axis=1)
    if not (L > 0).all():
        info["why"] = "repeated foot"
        return None, info
    spans, o = [], 0
    for x, kind in pieces:
        spans.append((o, o + len(x) - 1, kind))
        o += len(x) - 1
    A_of = None if face_allowance(L, rule) is None else (lambda x: face_allowance(x, rule))
    before = dict(fit_v1.STATS)
    a0, a1, crease = tangents(P, spans, A_of, lim)
    segs, stray = joined(P, a0, a1, crease, JOIN_SHARE * lim)
    spl = spline_of_segments(P, segs, crease)
    w = L * np.abs(P[:-1, 0] + P[1:, 0]) / 2.0   # each chord's share of the face's area about the axis (length times radius)
    kinds = {}
    for a, b, kind in spans:
        k = kinds.setdefault(kind, {"pieces": 0, "length": 0.0, "area": 0.0})
        k["pieces"] += 1
        k["length"] += float(L[a:b].sum())
        k["area"] += float(w[a:b].sum())
    for k in kinds.values():
        k["length"] = round(k["length"] / float(L.sum()), 4)
        k["area"] = round(k["area"] / max(float(w.sum()), 1e-300), 4)
    info.update(why="read", feet=len(P), points=P, segments=len(segs), join_stray=round(stray / lim, 4), pieces=kinds,
                creases=int(crease.sum()), length=float(L.sum()),
                fit={key: fit_v1.STATS[key] - before.get(key, 0) for key in fit_v1.STATS})
    return spl, info


def ironed(P, eps):
    """The numbers of the points of the polyline P that are left when everything smaller than eps is ironed out (Douglas and Peucker 1973): between
    two points kept, the line stays within eps of their chord, and never runs back along it by more than eps. The second is asked because a line
    that runs on, back over itself and on again lies on its chord."""
    keep, todo = {0, len(P) - 1}, [(0, len(P) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        w, d = P[a:b + 1] - P[a], P[b] - P[a]
        L = float(np.linalg.norm(d))
        run = w @ d / L if L > 0 else np.zeros(len(w))
        off = np.linalg.norm(w - np.clip(run / L if L > 0 else run, 0.0, 1.0)[:, None] * d, axis=1)
        k = int(off.argmax())
        if off[k] <= eps:
            most = np.maximum.accumulate(run)
            back = int((most - run).argmax())
            if most[back] - run[back] <= eps:
                continue
            k = int(run[:back + 1].argmax())
        if 0 < k < b - a:
            keep.add(a + k)
            todo += [(a, a + k), (a + k, b)]
    return np.array(sorted(keep))


def turns_more(spl, s, Q, area, tris, lim):
    """The most, in radians, that the profile turns over any stretch of it beyond twice what the mesh bends there, with everything smaller than lim
    ironed out. A profile that goes back on itself, or steps out and back, turns away and turns again: half a turn at least. The corners can't
    tell, for the curve is drawn through them. A true profile turns between two rows of corners by no more than the mesh bends at the one and at the
    other, so each bend is counted for the stretch before it and the one after; and because every stretch is asked by itself, neither a few
    degrees more at each of many waves nor a fold among them is lost in the whole. The mesh's direction at a place of the profile is that of
    the triangles over it, by area. spl: the profile (0 to 1); s, Q: each corner's place on it and in its plane; area: the triangles'.
    (2026-12-28.)"""
    first, last = max(float(np.min(s)), 0.0), min(float(np.max(s)), 1.0)      # (the stretch of it that this face has)
    if not first < last:
        return 0.0
    knots = np.unique(spl.t)
    br = np.r_[first, knots[(knots > first) & (knots < last)], last]
    u = np.r_[(br[:-1, None] + np.diff(br)[:, None] * np.arange(FOLD_POINTS) / FOLD_POINTS).ravel(), last]
    P = np.asarray(spl(u)).T                # (a profile's spline gives radii and heights as two rows, ProfileCurve.at)
    long = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    at = np.interp(s, u, long)[tris]        # (each triangle's corners by their length along the profile)
    r, lo, hi = np.arange(len(tris)), at.argmin(1), at.argmax(1)
    a, b = at[r, lo], at[r, hi]
    ok = b - a > lim
    way = (Q[tris[r, hi]] - Q[tris[r, lo]])[ok]
    way = way * (area[ok] / np.maximum(np.linalg.norm(way, axis=1), 1e-300) / (b - a)[ok])[:, None]
    cut = np.unique(np.r_[a[ok], b[ok]])
    D = np.zeros((len(cut), 2))
    np.add.at(D, np.searchsorted(cut, a[ok]), way)
    np.add.at(D, np.searchsorted(cut, b[ok]), -way)
    # (read over stretches: a gap between two places wider than lim is one, narrower ones are gathered until they make lim. A finely meshed face with
    # its corners in no rows has hardly a gap wider than lim; with those alone the mesh seemed not to bend at all, and a sound knob was folded)
    gap = np.diff(cut)
    at, run = np.zeros(len(gap), dtype=np.int64), 0.0
    for i in range(1, len(gap)):
        run += gap[i - 1]
        new = gap[i] > lim or gap[i - 1] > lim or run >= lim
        at[i] = at[i - 1] + new
        run = 0.0 if new else run
    M = np.zeros((int(at[-1]) + 1 if len(gap) else 0, 2))
    np.add.at(M, at, np.cumsum(D, axis=0)[:-1] * gap[:, None])
    held = np.bincount(at, gap) > 0.5 * lim if len(gap) else np.zeros(0, dtype=bool)
    M, start = M[held], cut[:-1][np.r_[True, np.diff(at) > 0]][held] if len(gap) else cut[:0]
    k = ironed(P, lim)
    # (each bend counts for the stretch before it and for the one after: half just before the profile's own turn there, half just after)
    near, bend = 1e-9 * long[-1], -_turns(M)
    where = np.r_[start[1:] - near, long[k][1:-1], start[1:] + near]
    turn = np.r_[bend, _turns(np.diff(P[k], axis=0)), bend]
    run = np.r_[0.0, np.cumsum(turn[np.argsort(where, kind="stable")])]
    return float((run - np.minimum.accumulate(run)).max())


def _turns(d):
    """the turn, in radians, from each of these directions to the next"""
    return np.abs(np.arctan2(d[:-1, 0] * d[1:, 1] - d[:-1, 1] * d[1:, 0], (d[:-1] * d[1:]).sum(1)))


def samples(length, lim):
    """the dense polyline's points for a profile this long (ProfileCurve.from_spline)"""
    return int(np.clip(length / max(SAMPLE_STEP * lim, 1e-12), SAMPLES_MIN, SAMPLES_MAX))


def between(mot, curve, X, tris, lim, rule=None):
    """(held, info): every mesh edge's gap from the fitted profile (profile.between_chords_v3, in file units) against its
    face-chord allowance plus J. held is False only where a rule is read and an edge's gap passes it; with no rule the worst
    gap is reported and held stays True. X: the face's corners; tris: its triangles as indices into X."""
    from .profile import between_chords_v3

    tris = np.asarray(tris)
    got = between_chords_v3.read(mot, curve, X, tris, np.arange(len(tris)), lim, floor=None, keep=True)
    info = {"edges": int(got.get("edges_read", 0)), "worst_gap": got.get("worst"), "median_gap": got.get("median"),
            "p95_gap": got.get("p95"), "worst_edge": got.get("worst_edge")}
    if "gap" not in got or not len(got["gap"]):
        return True, info
    allowed = face_allowance(got["plen"], rule)
    if allowed is None:
        info["judged"] = False
        return True, info
    ratio = got["gap"] / (allowed + lim)
    info.update(judged=True, worst_ratio=float(ratio.max()), over=int((ratio > 1.0).sum()))
    return info["over"] == 0, info
