# Modified 2026-12-30 (DESIGN_ROUND_FACES, off by default in the code, standing on): surfaces an earlier build round settled stand, and the others
# are settled against them until nothing moves by more than the file can state (held, regularise_to_rest).
# Modified 2026-12-28: a limit's name says how many of the file's floors it is
# (precision.E_FLOORS, J_FLOORS, limit_e_or_scatter, limit_j; the asm's file_limit, two floors, is edge_limit). No number changes.
# Modified 2026-12-25 (no code changed): whole_degree_cone's caller, DESIGN_TURNED_EXACT, stands on through
# stl2curves.STANDING.
# Modified 2026-12-24 (called only by cad._turned_straight, part of DESIGN_TURNED_EXACT, off by default):
# whole_degree_cone, a cone on the axis it has with the whole-degree half-angle its corners allow (_settle_cone may take a neighbour's axis).
# Modified 2026-12-23 (the same output for a single shell): a shell's touching distance travels with the
# shell (seg.touch, set by set_touch_floor; contact(), contact_rows() take it), not in the module, where it outlived its shell: a
# later shell, mesh or test in the same process used the floor of whichever Segmenter was made last.
# Modified 2026-12-12 (DESIGN_TOUCH_FILE, off by default; a fixed number replaced): two surfaces touch when within
# 2 of the file's floors, not 1e-7 mm (set_touch_floor, _touching): float32 writing misses designed tangents by up to 0.4 floors.
# Modified 2026-12-12 (DESIGN_NOISE_FILE, off by default; a fixed number replaced): the noise veto's floor is the
# file's own (_file_floor), not 2e-5 mm.
# Modified 2026-12-20: DESIGN_PLANE_LEVEL, standing through
# stl2curves.STANDING; off in the code, "0" is the way back.
# Modified 2026-12-19 (DESIGN_PLANE_LEVEL, off by default): a plane whose direction _directions snaps keeps
# its level on its own corners: the level its corners fit under the snapped normal, weighted by the area each corner stands for
# (as cad._rebuild_regions refits it), not their plain mean, which one stray corner among seven dragged 5.5 file limits off
# torque's plane; and the snap is refused for a plane any of whose corners it would put farther off than before by more than the
# file's limit, against the nearer of the plane as it stands and the plane its corners fit, so no creep over build rounds
# (_plane_mid, _plane_keeps).
"""Surfaces that agree with each other, as a designer's do. Written for the merged engine, 2026-11-02.

Each surface is fitted to its own triangles, so two walls drawn parallel differ by a few thousandths
of a degree, a fillet drawn tangent to a plane stands a few microns off it, and the face beside it
has no line where the two exactly meet. Reading such a file, a CAD program takes the difference as a
gap to be tolerated, and most edits then fail: on a designer's own file, planes tilted by 0.01 degrees
cost a quarter of the face moves and fillets Fusion could do (see CLAUDE_context.md, "edits").

So, once the regions are settled and before faces are built, directions that agree to within the
fit's own noise become one direction (the coordinate axes when they're that close), surfaces that
agree in place become one place, and a cylinder, torus or cone that nearly touches its neighbour
smoothly is moved to touch it exactly. (Constraint recovery after fitting, as in GlobFit, Li et al.
2011, here only for relations found between neighbours and only within small limits.) A surface whose
own triangles would no longer fit after the change keeps its fit."""
# Modified 2026-11-23 (efficiency review group C/D; with EFF_REG_STEADY=1): a surface regularise would move only by rounding
# (STEADY_REL) keeps its prim, so the build rounds see the same surface each time (_rounding_only).
# Modified 2026-11-14, night (design intent; only with DESIGN_TIERS=1): _touch_cylinder holds a radius that lies on the design grid and moves only the axis to touch the neighbours (patch 87; docs/design-intent/probes/patch_touchkeeps87.py).
# Modified 2026-11-15 (design intent; with DESIGN_DIR_CONSENSUS=1): a group's direction is the one the most member area still fits, not the area-weighted mean (_directions).
# Modified 2026-11-12 (design intent; with DESIGN_TIERS=1): a cone is settled in one move, its neighbour's axis, a whole-degree angle and its apex to suit, when its corners allow (_settle_cone).
import collections
import copy
import os

import numpy as np

SAME_DEG = 0.1          # degrees: directions this close are one direction
AXIS_DEG = 0.05         # degrees: a direction this close to a coordinate axis is that axis
SAME_PLACE = 0.05       # tolerances: planes, axes and radii this close are the same
TOUCH = 0.3             # tolerances: a surface this far from touching its neighbour smoothly touches it
TOUCH_DEG = 1.0         # degrees: a cone's angle may change this much to touch a plane smoothly
RADIUS_COST = 0.1       # how much a radius gives way against an axis's position, when both must change to touch
KEEP_FIT = 1.5          # tolerances: its own triangles' corners stay this close to a surface it changes
DIR_CANDIDATES = 8      # members (largest first) whose own direction is tried as their group's (DESIGN_DIR_CONSENSUS)
STEADY_REL = 1e-13      # share of a number (of 1, for numbers under 1 mm or unit vectors) a surface may move and still be where it was
_STEADY = os.environ.get("EFF_REG_STEADY", "0") in ("1", "2")     # group D trial (efficiency review): see _rounding_only
_STEADY_STILL = os.environ.get("EFF_REG_STEADY") == "2"           # ... and a move too small to tell (_moves_too_little)
STEADY_TOL = 1e-5       # tolerances: (EFF_REG_STEADY=2) a surface whose own corners are moved less than this keeps its place
STEADY = collections.Counter()      # (EFF_REG_STEADY) prims kept and moved, for the build's log
PLANE_LEVEL = os.environ.get("DESIGN_PLANE_LEVEL", "0") == "1"   # (adopted 12-20, standing through mms2c.STANDING; off in the code) a snapped plane keeps its level on its corners (_plane_mid, _plane_keeps)
PLANE_LEVEL_TALLY = collections.Counter()   # (DESIGN_PLANE_LEVEL) snaps levelled and refused, for the build's log
_STEADY_FIELDS = {"plane": ("origin", "n"), "cylinder": ("a", "d", "r"), "cone": ("apex", "d", "alpha"),
                  "sphere": ("c", "r"), "torus": ("c", "d", "R", "r")}


def _rounding_only(old, new):
    """Whether new is old moved by rounding alone: the same class, and every number of it (axes, places, radii, angles,
    and a known axis) within STEADY_REL of old's, relative to the number or 1, whichever is larger.

    regularise runs at every build round on the prims the round before left, and settling an already settled surface
    again (normalising a unit vector, projecting a point onto an axis it is on) moves it by a few ulps, so every face of
    the part came out different in its last digits each round, and nothing could be kept from one round to the next
    (efficiency/GROUP_C.md). A double holds 16 digits; one rounding is 1.1e-16 of the number, and a settle is a few dozen
    of them at most. 1e-13 is about a thousand times that, and still far under anything a surface is judged by: at
    1,000 mm it is 1e-10 mm, at 100,000 mm (the largest model the engine expects) 1e-8 mm, against a smallest tolerance
    of 1e-7 mm (brep.MIN_TOL) and fit limits of 1e-5 mm and up (NOISE_FLOOR); for a direction it is 1e-13 radians. A real
    settle (two walls made parallel, a fillet made to touch) moves a surface by far more: the smallest step regularise
    takes on purpose is a direction snapped within AXIS_DEG or SAME_DEG, an axis moved by up to SAME_PLACE tolerances, and
    those are 1e-4 and up."""
    if type(old) is not type(new) or old.kind != new.kind or old.kind not in _STEADY_FIELDS:
        return False
    names = _STEADY_FIELDS[old.kind] + tuple(n for n in ("ka", "kd") if hasattr(old, n) or hasattr(new, n))
    for name in names:
        if not (hasattr(old, name) and hasattr(new, name)):
            return False
        x = np.asarray(getattr(old, name), dtype=np.float64)
        y = np.asarray(getattr(new, name), dtype=np.float64)
        if x.shape != y.shape or not (np.isfinite(x).all() and np.isfinite(y).all()):
            return False
        if (np.abs(x - y) > STEADY_REL * np.maximum(1.0, np.maximum(np.abs(x), np.abs(y)))).any():
            return False
    return True


def _on_faces(seg, reg):
    return seg.V[np.unique(seg.F[np.asarray(reg.faces, dtype=np.int64)])]


def _plain(reg):
    return reg.kind in ("plane", "cylinder", "cone", "torus", "sphere") and hasattr(reg.prim, "distance") \
        and not hasattr(reg.prim, "geom") and len(reg.faces) > 0


def _direction(prim):
    return prim.n if prim.kind == "plane" else getattr(prim, "d", None)


def _still_fits(seg, reg, prim, lim):
    P = _on_faces(seg, reg)
    # measurement switch, exact-joins step (2026-11-11), not for merging: a surface moves only as far as its own
    # corners can't tell (NOISE_K times how far they stand off it now, NOISE_FLOOR at least), not up to the tolerance
    import os
    if os.environ.get("DESIGN_NOISE_VETO") == "1":
        own = float(np.abs(reg.prim.distance(P)).max())
        lim = min(lim, max(NOISE_K * own, _file_floor(seg) if NOISE_FILE else NOISE_FLOOR))
    return float(np.abs(prim.distance(P)).max()) <= lim


NOISE_K = 3.0           # times its corners' present worst distance a changed surface may stand off them
NOISE_FLOOR = 2e-5      # mm: ... and this much at least (a float32 file's rounding at 100 mm)
NOISE_FILE = os.environ.get("DESIGN_NOISE_FILE") == "1"   # (2026-12-12, off by default) the file's own floor in NOISE_FLOOR's place


def _file_floor(seg):
    """(DESIGN_NOISE_FILE) The least the file can state (mmm.precision's floor: its number format's spacing at the part's size,
    its writer's rounding, or its decimal grid), from the precision the shell measured for tier 1, else measured here on the
    shell's corners once. NOISE_FLOOR was that reading for a float32 file at 100 mm: 10 times too tight on a part ten times
    the size, 25 times too loose in an inch file."""
    p = getattr(seg, "precision", None)
    if p is not None:
        return p.floor()
    f = getattr(seg, "_noise_floor", None)
    if f is None:
        from . import precision as _prec
        f = seg._noise_floor = _prec.of_mesh(seg.V, seg.F, [], name="MMM's shell").floor()
    return f


def _with_axis(prim, d, pivot):
    """A copy of a curved surface turned to the direction d about the point of its axis level with pivot."""
    p = copy.copy(prim)
    d = d / np.linalg.norm(d)
    if float(d @ prim.d) < 0:
        d = -d
    if prim.kind == "cylinder":
        h = float((pivot - prim.a) @ prim.d)
        on = prim.a + h * prim.d
        p.a = on - float(on @ d) * d
        p.d = d
    elif prim.kind == "cone":
        h = float((pivot - prim.apex) @ prim.d)
        on = prim.apex + h * prim.d
        p.apex = on - h * d
        p.d = d
    elif prim.kind == "torus":
        p.d = d
    _note_axis(p)
    return p


def _note_axis(p):
    """A surface on a known axis refits on it: the axis it remembers moves with it."""
    if hasattr(p, "kd") and hasattr(p, "ka"):
        if p.kind == "cylinder":
            a = p.a
        elif p.kind == "cone":
            a = p.apex
        else:
            a = p.c
        p.ka, p.kd = a - float(a @ p.d) * p.d, p.d


def _moves_too_little(seg, reg, prim):
    """(EFF_REG_STEADY=2) Whether a settle moves a surface, over its own triangles' corners, by less than STEADY_TOL
    tolerances, the same kind of surface. Each round settles the surfaces anew from the round before's, and some
    settles don't stand still: a cylinder's axis, solved again against neighbours that moved by as little, comes back
    1e-9 to 1e-6 mm off where it was (test17, every round). STEADY_TOL is 1e-5 of the tolerance the faces are fitted
    and judged by: at the finest tolerance in use (1e-3 mm) 1e-8 mm, and at most a ten-thousandth of NOISE_FLOOR's
    share of any check; such a move is noise of the settle, not a decision."""
    if type(prim) is not type(reg.prim) or prim.kind != reg.prim.kind:
        return False
    P = _on_faces(seg, reg)
    if not len(P):
        return False
    a, b = np.abs(reg.prim.distance(P)), np.abs(prim.distance(P))
    if not (np.isfinite(a).all() and np.isfinite(b).all()):
        return False
    return float(np.abs(a - b).max()) < STEADY_TOL * seg.tol


def _set(seg, reg, prim, lim):
    if _STEADY and prim is not reg.prim:
        if _rounding_only(reg.prim, prim):
            STEADY["prims kept (moved by rounding only)"] += 1
            return True
        if _STEADY_STILL and _moves_too_little(seg, reg, prim):
            STEADY["prims kept (moved too little to tell)"] += 1
            return True
        STEADY["prims offered a real move"] += 1
    if _still_fits(seg, reg, prim, lim):
        if getattr(reg.prim, "exact", None) is not None and prim is not reg.prim:
            prim.exact = reg.prim.exact      # measurement switch, two tiers: tier 1 stays tier 1 when tidied
        reg.prim = prim
        return True
    return False


def _directions(seg, regs, lim, held=()):
    """Directions that agree become one, weighted by area, biggest first."""
    items = []
    for reg in regs:
        d = _direction(reg.prim)
        if d is not None:
            items.append((float(seg.fa[np.asarray(reg.faces, dtype=np.int64)].sum()), reg, np.asarray(d, float)))
    items.sort(key=lambda t: -t[0])
    cos_same = np.cos(np.radians(SAME_DEG))
    groups = []
    for area, reg, d in items:
        for g in groups:
            if abs(float(d @ g["d"])) >= cos_same:
                s = 1.0 if float(d @ g["d"]) > 0 else -1.0
                g["sum"] = g["sum"] + area * s * d
                g["members"].append(reg)
                break
        else:
            groups.append({"d": d, "sum": area * d, "members": [reg]})
    sin_axis = np.sin(np.radians(AXIS_DEG))

    def snapped(c):
        c = c / np.linalg.norm(c)
        # (a wall drawn square to the floor has nothing along the floor's normal, whichever way it faces)
        c = np.where(np.abs(c) < sin_axis, 0.0, c)
        return c / np.linalg.norm(c)

    def turned(reg, c, mid):
        if reg.kind == "plane":
            p = copy.copy(reg.prim)
            p.n = c if float(c @ reg.prim.n) > 0 else -c
            p.origin = mid
            return p
        return _with_axis(reg.prim, c, mid)

    import os as _os_dir
    consensus = _os_dir.environ.get("DESIGN_DIR_CONSENSUS") == "1"
    area_of = {id(reg): area for area, reg, _ in items}
    for g in groups:
        c = snapped(g["sum"])
        members = g["members"]
        mids = [_plane_mid(seg, reg) if PLANE_LEVEL and reg.kind == "plane" else _on_faces(seg, reg).mean(0)
                for reg in members]
        if consensus and len(members) > 1:
            # (the direction the members' corners agree on: the candidate the most area still fits; see
            # probes/patch_dirconsensus89.py for the trace on part 001)
            ref = g["d"]
            cands = [c]
            for reg in members[:DIR_CANDIDATES]:
                d = np.asarray(_direction(reg.prim), float)
                d = d if float(d @ ref) > 0 else -d
                cands.append(snapped(d))
            best = None
            for k, cand in enumerate(cands):
                if any(float(abs(cand @ o)) > 1.0 - 1e-15 for o in cands[:k]):
                    continue
                score = sum(area_of[id(reg)] for reg, mid in zip(members, mids)
                            if _still_fits(seg, reg, turned(reg, cand, mid), lim))
                if best is None or score > best[0]:
                    best = (score, cand)
            c = best[1]
        stand = [reg for reg in members if id(reg) in held]
        if stand:
            c = np.asarray(_direction(stand[0].prim), float)        # (the biggest that stands: the others take its direction)
        for reg, mid in zip(members, mids):
            if id(reg) in held:
                continue
            p = turned(reg, c, mid)
            if PLANE_LEVEL and reg.kind == "plane" and p is not reg.prim:
                if not _plane_keeps(seg, reg, p):
                    PLANE_LEVEL_TALLY["snaps refused (a corner farther off than before by more than the file's limit)"] += 1
                    continue
                PLANE_LEVEL_TALLY["snaps levelled on their corners"] += 1
            _set(seg, reg, p, lim)


def _plane_mid(seg, reg):
    """(DESIGN_PLANE_LEVEL) The point a plane turned to a snapped normal passes through: its corners' centre weighted by the mesh
    area each stands for (cad.region_points, the weights cad._rebuild_regions refits planes with), so the level that fits the corners
    under any normal through it. The plain mean let one corner of a sliver, 38 file limits off torque's plane, carry the plane 5.5
    file limits off the other six."""
    rp = getattr(seg, "region_points", None)
    if rp is None:
        return _on_faces(seg, reg).mean(0)
    P, _, _, W = rp(np.asarray(reg.faces, dtype=np.int64), True)
    return (P * W[:, None]).sum(0) / W.sum()


def _limit_e_or_scatter(seg):
    """4 floors or the flats' scatter (cad.Segmenter._limit_e_or_scatter, the shared precision), or None where the shell can't give it."""
    f = getattr(seg, "_limit_e_or_scatter", None)
    return float(f()) if f is not None else None


def _plane_keeps(seg, reg, p):
    """(DESIGN_PLANE_LEVEL) A plane may take a snapped direction only if none of its own corners stands farther off it than before
    by more than the file's limit: a designer's plane keeps to the triangles on it (no number of our own: the file's limit is what
    its corners can state). "Before" is the nearer, corner by corner, of the plane as it stands and the plane its corners fit
    (area-weighted, as cad._rebuild_regions refits it): regularise runs again in each build round and re-snaps from where the last
    round left the plane, and test part 1's plane 87 (four coplanar corners) crept 0.67 -> 0.87 -> 0.97 -> 1.12 file limits off them in
    three rounds, no round past one limit."""
    lim = _limit_e_or_scatter(seg)
    if lim is None:
        return True
    from .fitting import Plane
    rp = getattr(seg, "region_points", None)
    if rp is not None:
        P, _, _, W = rp(np.asarray(reg.faces, dtype=np.int64), True)
    else:
        P = _on_faces(seg, reg)
        W = np.ones(len(P))
    d0 = np.abs(reg.prim.distance(P))
    if len(P) >= 3:
        d0 = np.minimum(d0, np.abs(Plane.fit(P, None, W=W).distance(P)))
    d1 = np.abs(p.distance(P))
    return bool((d1 <= d0 + lim).all())


def _places(seg, regs, tol, lim, held=()):
    """Planes on one level and axes through one place become one level and one place; coaxial
    cylinders of one radius, one radius."""
    same = SAME_PLACE * tol
    planes = [r for r in regs if r.kind == "plane"]
    planes.sort(key=lambda r: (id(r) not in held, -float(seg.fa[np.asarray(r.faces, dtype=np.int64)].sum())))
    used = set()
    for i, a in enumerate(planes):
        if i in used:
            continue
        for j in range(i + 1, len(planes)):
            b = planes[j]
            if j in used or id(b) in held or abs(float(a.prim.n @ b.prim.n)) < 1.0 - 1e-12:
                continue
            if abs(float((b.prim.origin - a.prim.origin) @ a.prim.n)) <= same:
                p = copy.copy(b.prim)
                p.origin = b.prim.origin + float((a.prim.origin - b.prim.origin) @ a.prim.n) * a.prim.n
                if _set(seg, b, p, lim):
                    used.add(j)
    curved = [r for r in regs if r.kind in ("cylinder", "cone", "torus")]
    curved.sort(key=lambda r: (id(r) not in held, -float(seg.fa[np.asarray(r.faces, dtype=np.int64)].sum())))
    for i, a in enumerate(curved):
        pa = _axis_point(a.prim)
        for b in curved[i + 1:]:
            if id(b) in held or abs(float(a.prim.d @ b.prim.d)) < 1.0 - 1e-12:
                continue
            pb = _axis_point(b.prim)
            off = pa - pb
            off = off - float(off @ a.prim.d) * a.prim.d
            if float(np.linalg.norm(off)) > same:
                continue
            p = copy.copy(b.prim)
            _shift(p, off)
            if a.kind == "cylinder" and b.kind == "cylinder" and abs(a.prim.r - p.r) <= same:
                p.r = a.prim.r
            _set(seg, b, p, lim)


def _axis_point(p):
    return p.a if p.kind == "cylinder" else p.apex if p.kind == "cone" else p.c


def _shift(p, by):
    if p.kind == "cylinder":
        p.a = p.a + by
    elif p.kind == "cone":
        p.apex = p.apex + by
    else:
        p.c = p.c + by
    _note_axis(p)


def _next_to(seg, labels, regions, r):
    f = np.asarray(regions[r].faces, dtype=np.int64)
    nb = seg.nb[f].reshape(-1)
    nb = labels[nb[nb >= 0]]
    return [int(q) for q in np.unique(nb) if q != r and q >= 0]


def _touch_cylinder(seg, labels, regions, r, done, tol, lim):
    """A cylinder touching its neighbours smoothly: planes along its axis, and cylinders on axes
    parallel to it that have been settled already."""
    reg = regions[r]
    p = reg.prim
    near = TOUCH * tol
    # (the axis of a narrow fillet is the least sure thing about it: the planes it touches say where it runs)
    sin_turn = np.sin(np.radians(TOUCH_DEG))
    touched = []
    for q in _next_to(seg, labels, regions, r):
        o = regions[q]
        if o.kind == "plane" and abs(float(o.prim.n @ p.d)) <= sin_turn:
            if abs(abs(float((p.a - o.prim.origin) @ o.prim.n)) - p.r) <= near:
                touched.append(o.prim.n)
    if touched:
        d = p.d
        for i, a in enumerate(touched):
            for b in touched[i + 1:]:
                c = np.cross(a, b)
                L = float(np.linalg.norm(c))
                if L > np.sin(np.radians(10.0)):
                    d = c / L
                    break
            else:
                continue
            break
        else:
            d = p.d - float(p.d @ touched[0]) * touched[0]
        turned = _with_axis(p, d, _on_faces(seg, reg).mean(0))
        if _still_fits(seg, reg, turned, lim):
            p = turned
    rows, rhs = [], []
    for q in _next_to(seg, labels, regions, r):
        o = regions[q]
        if o.kind == "plane":
            if abs(float(o.prim.n @ p.d)) > 1e-9:
                continue
            s = float((p.a - o.prim.origin) @ o.prim.n)
            sg = 1.0 if s > 0 else -1.0
            if abs(abs(s) - p.r) <= near:
                # n . (a + x - o) = sg (r + dr)
                rows.append(np.r_[o.prim.n, -sg * RADIUS_COST])
                rhs.append(sg * p.r - s)
        elif o.kind == "cylinder" and q in done:
            if abs(float(o.prim.d @ p.d)) < 1.0 - 1e-12:
                continue
            c = p.a - o.prim.a
            c = c - float(c @ p.d) * p.d
            dist = float(np.linalg.norm(c))
            if dist <= 1e-9:
                continue
            u = c / dist
            for want, sg in ((o.prim.r + p.r, 1.0), (abs(o.prim.r - p.r), 1.0 if p.r > o.prim.r else -1.0)):
                if abs(dist - want) <= near:
                    if want == o.prim.r + p.r:
                        rows.append(np.r_[u, -RADIUS_COST])
                    else:
                        rows.append(np.r_[u, -sg * RADIUS_COST])
                    rhs.append(want - dist)
                    break
    if not rows:
        return _set(seg, reg, p, lim) if p is not reg.prim else False
    rows_ = np.array(rows)
    import os as _os
    grid_ = float(_os.environ.get("DESIGN_ROUND_GRID", "0.001"))
    held_ = (_os.environ.get("DESIGN_TIERS") == "1" and _os.environ.get("DESIGN_TOUCH_KEEPS", "1") == "1"
             and abs(p.r - round(p.r / grid_) * grid_) <= 1e-12)
    if held_:
        # (a radius on the design grid is the designer's: the cylinder is moved to touch, at that radius)
        rows_[:, 3] = 0.0
    x = np.linalg.lstsq(rows_, np.array(rhs), rcond=None)[0]
    n = copy.copy(p)
    n.a = p.a + x[:3] - float(x[:3] @ p.d) * p.d
    n.r = float(p.r) if held_ else float(p.r + x[3] * RADIUS_COST)
    if n.r <= 0:
        return False
    _note_axis(n)
    return _set(seg, reg, n, lim)


def _touch_torus(seg, labels, regions, r, tol, lim):
    """A torus round an axis: a fillet at the foot of a boss touches the floor at one height and the
    boss at one radius."""
    reg = regions[r]
    p = copy.copy(reg.prim)
    near = TOUCH * tol
    changed = False
    for q in _next_to(seg, labels, regions, r):
        o = regions[q]
        if o.kind == "plane" and abs(abs(float(o.prim.n @ p.d)) - 1.0) <= 1e-12:
            s = float((p.c - o.prim.origin) @ o.prim.n)
            if abs(abs(s) - p.r) <= near:
                p.c = p.c + (np.sign(s) * p.r - s) * o.prim.n
                changed = True
        elif o.kind == "cylinder" and abs(float(o.prim.d @ p.d)) >= 1.0 - 1e-12:
            off = p.c - o.prim.a
            off = off - float(off @ p.d) * p.d
            if float(np.linalg.norm(off)) > near:
                continue
            for want in (o.prim.r + p.r, o.prim.r - p.r):
                if abs(p.R - want) <= near:
                    p.c = p.c - off
                    p.R = float(want)
                    changed = True
                    break
    if changed:
        _note_axis(p)
        return _set(seg, reg, p, lim)
    return False


def _touch_cone(seg, labels, regions, r, tol, lim):
    """A cone beside a flat chamfer running on from it touches it along one line: its angle is the
    plane's angle to the axis, and its apex lies on the plane."""
    reg = regions[r]
    prim = reg.prim
    near = TOUCH * tol
    for q in _next_to(seg, labels, regions, r):
        o = regions[q]
        if o.kind != "plane":
            continue
        c = float(o.prim.n @ prim.d)
        alpha = float(np.arcsin(min(1.0, abs(c))))
        if abs(alpha - prim.alpha) > np.radians(TOUCH_DEG) or abs(c) < 1e-6:
            continue
        s = float((prim.apex - o.prim.origin) @ o.prim.n)
        if abs(s) > near:
            continue
        p = copy.copy(prim)
        p.alpha = alpha
        p.apex = prim.apex - (s / c) * prim.d
        _note_axis(p)
        if _set(seg, reg, p, lim):
            return True
    return False


def _settle_cone(seg, labels, regions, r, tol):
    """Design-intent prototype. A cone in one move: on its own axis, or on a neighbour's that runs beside it, with
    a whole-degree half-angle and its apex solved along the axis; the candidate its corners fit best is taken if
    every corner lies on it within the mesh's stated accuracy. A chamfer's two rings of corners fix neither its
    angle nor its axis to better than a few thousandths of a degree, and designers' cones are whole degrees on
    the hole's own axis (211 of 228 in the reference sample)."""
    import os
    lim = getattr(seg, "exact_lim", None)
    if lim is None or os.environ.get("DESIGN_TIERS") != "1" or os.environ.get("DESIGN_ROUND_CONE", "1") != "1":
        return False
    reg = regions[r]
    prim = reg.prim
    whole = float(np.radians(round(float(np.degrees(prim.alpha)))))
    if not (0.0 < whole < np.pi / 2):
        return False
    P = _on_faces(seg, reg)
    axes = [(prim.apex, prim.d)]
    cos_same = np.cos(np.radians(SAME_DEG))
    for q in _next_to(seg, labels, regions, r):
        o = regions[q]
        if not _plain(o) or o.kind not in ("cylinder", "cone", "torus"):
            continue
        od = np.asarray(o.prim.d, float)
        c = float(od @ prim.d)
        if abs(c) < cos_same:
            continue
        oa = np.asarray(_axis_point(o.prim), float)
        off = (prim.apex - oa) - float((prim.apex - oa) @ od) * od
        if float(np.linalg.norm(off)) <= SAME_PLACE * tol:
            axes.append((oa, od if c > 0 else -od))
    best = None
    for a0, d0 in axes:
        rel = P - a0
        h = rel @ d0
        rho = np.linalg.norm(rel - np.outer(h, d0), axis=1)
        p = copy.copy(prim)
        p.d = d0
        p.alpha = whole
        p.apex = a0 + float(np.mean(h - rho / np.tan(whole))) * d0
        worst = float(np.abs(p.distance(P)).max())
        if best is None or worst < best[0]:
            best = (worst, p)
    if best is None or best[0] > lim:
        return False
    p = best[1]
    if abs(p.alpha - prim.alpha) < 1e-12 and float(np.abs(p.d - prim.d).max()) < 1e-15 and float(np.abs(p.apex - prim.apex).max()) < 1e-12:
        return False
    if _STEADY:
        _note_axis(p)
        if _rounding_only(prim, p):
            STEADY["prims kept (moved by rounding only)"] += 1
            return False
    _note_axis(p)
    if getattr(prim, "exact", None) is not None:
        p.exact = prim.exact
    reg.prim = p
    return True


def whole_degree_cone(prim, P, lim):
    """The cone with the whole-degree half-angle nearest a cone's own, on the same axis, its apex put where its corners P say;
    None where a corner would stand off it by more than lim (_settle_cone's rule, without a neighbour's axis to choose)."""
    whole = float(np.radians(round(float(np.degrees(prim.alpha)))))
    if not 0.0 < whole < np.pi / 2:
        return None
    rel = P - prim.apex
    h = rel @ prim.d
    rho = np.linalg.norm(rel - np.outer(h, prim.d), axis=1)
    p = copy.copy(prim)
    p.alpha = whole
    p.apex = prim.apex + float(np.mean(h - rho / np.tan(whole))) * prim.d
    return p if float(np.abs(p.distance(P)).max()) <= lim else None


def regularise(seg, labels, regions, held=()):
    """Settles the regions' simple surfaces with each other (see above). Regions' prims are replaced,
    never altered in place, so a surface shared with another pass stays as it was.
    held (DESIGN_ROUND_FACES): ids of regions whose surface stands, settled in an earlier build: the others are settled against them."""
    tol = seg.tol
    lim = KEEP_FIT * tol
    regs = [r for r in regions if _plain(r) and not getattr(r, "facet", False)]
    if not regs or (held and all(id(r) in held for r in regs)):
        return
    _directions(seg, regs, lim, held)
    _places(seg, regs, tol, lim, held)
    area = np.array([float(seg.fa[np.asarray(r.faces, dtype=np.int64)].sum()) if len(r.faces) else 0.0 for r in regions])
    done = {r for r, reg in enumerate(regions) if held and reg.kind == "cylinder" and id(reg) in held}
    for r in np.argsort(-area, kind="stable"):
        r = int(r)
        reg = regions[r]
        if not _plain(reg) or getattr(reg, "facet", False) or id(reg) in held:
            continue
        if reg.kind == "cylinder":
            _touch_cylinder(seg, labels, regions, r, done, tol, lim)
            done.add(r)
    for r in np.argsort(-area, kind="stable"):
        r = int(r)
        reg = regions[r]
        if _plain(reg) and not getattr(reg, "facet", False) and id(reg) not in held:
            if reg.kind == "torus":
                _touch_torus(seg, labels, regions, r, tol, lim)
            elif reg.kind == "cone":
                _touch_cone(seg, labels, regions, r, tol, lim)
                _settle_cone(seg, labels, regions, r, tol)


def regularise_to_rest(seg, labels, regions, held, passes):
    """(DESIGN_ROUND_FACES) regularise again and again until no surface moves, at its own corners, by more than the file can
    state (_file_floor), at most ``passes`` times; how many it took. One pass isn't enough to stand on: on a part of 13 cylinders
    in one group the first left them 7e-5 (ten times what its file states) off the place where the second, a build round later, put
    them, and hundreds of its 31,328 corners were beyond the file's limit for it. Some surfaces never come to rest (one step turns a fillet
    to its group, the next back to its walls), so the number of passes is bounded: as many as there were build rounds to do it."""
    floor = _file_floor(seg)
    for k in range(1, passes + 1):
        before = [r.prim for r in regions]
        regularise(seg, labels, regions, held)
        for r, old in zip(regions, before):
            if r.prim is not old and _plain(r):
                P = _on_faces(seg, r)
                if not float(np.abs(np.asarray(r.prim.distance(P)) - np.asarray(old.distance(P))).max()) <= floor:
                    break
        else:
            break
    return k


def contact_rows(prims, x, touching=None):
    """For surfaces touching smoothly, which leave a point free to slide across their line of contact:
    rows (unit vector, amount) that hold it on that line. [] when none touch exactly. touching: the shell's touching
    distance (seg.touch), as contact() takes it."""
    out = []
    for i, a in enumerate(prims):
        for b in prims[i + 1:]:
            line = contact(a, b, touching)
            if line is None:
                continue
            if line[0] == "line":
                _, q, d = line
                rel = q - x
                perp = rel - float(rel @ d) * d
                L = float(np.linalg.norm(perp))
                # (across the contact, whichever way that is: towards the line, and the surfaces
                # themselves hold the other direction)
                n = line_normal(a, b)
                t = np.cross(d, n)
                t = t / np.linalg.norm(t)
                out.append((t, float(t @ rel)))
            else:
                _, c, d, r = line
                rel = x - c
                h = float(rel @ d)
                rad = rel - h * d
                rho = float(np.linalg.norm(rad))
                if rho > 1e-12:
                    out.append((rad / rho, r - rho))
                out.append((d, -h))
    return out


TOUCHING = 1e-7         # mm: surfaces this close to touching along a line are touching there
TOUCH_FILE = os.environ.get("DESIGN_TOUCH_FILE") == "1"   # (2026-12-12, off by default) 2 floors of the file in TOUCHING's place
TOUCH_UNSET = [0]       # (DESIGN_TOUCH_FILE) contact() calls given no shell's distance (they use TOUCHING): should stay 0 in a conversion


def touch_floor(seg):
    """(DESIGN_TOUCH_FILE) Two surfaces touch when within 2 of the file's floors (_file_floor) of it: each was fitted to corners
    written at most a floor off, so a designed tangent can miss by up to 2. On test part 26 and test part 2's obj_1 every pair
    within 1e-4 was a cylinder drawn tangent to a plane (3.3 and 0.495 exactly) that the float32 writing missed by 0.006 to 0.4
    floors; 1e-7 caught only those that missed by less than 1e-7, and it would catch none at 25.4 times the size. None without
    the switch."""
    return 2.0 * _file_floor(seg) if TOUCH_FILE else None


def set_touch_floor(seg):
    """(DESIGN_TOUCH_FILE) The shell's touching distance, kept on the shell (seg.touch) for whatever reads it for this shell:
    its own pooling (Segmenter._pool_pieces) and its assembler (build_cad_shell gives it to the CADAssembler). Until 12-23 it was
    a module value, and every later reader in the process took the floor of the Segmenter made last."""
    seg.touch = touch_floor(seg)


def _touching(touching=None):
    """The distance contact() uses: the shell's, when given; else TOUCHING (and, with the switch on, a count in TOUCH_UNSET:
    a caller that should have passed its shell's distance)."""
    if touching is not None:
        return touching
    if TOUCH_FILE:
        TOUCH_UNSET[0] += 1
    return TOUCHING


def line_normal(a, b):
    if a.kind == "plane":
        return a.n
    if b.kind == "plane":
        return b.n
    c = a.a - b.a
    c = c - float(c @ a.d) * a.d
    return c / np.linalg.norm(c)


def contact(a, b, touching=None):
    """Where two surfaces touch smoothly: ("line", point, direction), ("circle", centre, axis, radius),
    or None. touching: the shell's touching distance (seg.touch; None: TOUCHING)."""
    touching = _touching(touching)
    if a.kind != "plane" and b.kind == "plane":
        a, b = b, a
    if a.kind == "plane" and b.kind == "cylinder":
        if abs(float(a.n @ b.d)) > 1e-9:
            return None
        s = float((b.a - a.origin) @ a.n)
        if abs(abs(s) - b.r) > touching:
            return None
        return "line", b.a - s * a.n, b.d
    if a.kind == "plane" and b.kind == "cone":
        c = float(a.n @ b.d)
        if abs(abs(c) - np.sin(b.alpha)) > 1e-9 or abs(float((b.apex - a.origin) @ a.n)) > touching:
            return None
        g = np.cross(a.n, np.cross(b.d, a.n))
        L = float(np.linalg.norm(g))
        if L < 1e-9:
            return None
        return "line", b.apex, g / L
    if a.kind == "plane" and b.kind == "torus":
        if abs(abs(float(a.n @ b.d)) - 1.0) > 1e-12:
            return None
        s = float((b.c - a.origin) @ a.n)
        if abs(abs(s) - b.r) > touching:
            return None
        return "circle", b.c - s * a.n, b.d, b.R
    if a.kind == "cylinder" and b.kind == "cylinder":
        if abs(float(a.d @ b.d)) < 1.0 - 1e-12:
            return None
        c = b.a - a.a
        c = c - float(c @ a.d) * a.d
        dist = float(np.linalg.norm(c))
        if dist < 1e-9:
            return None
        u = c / dist
        if abs(dist - (a.r + b.r)) <= touching:
            return "line", a.a + a.r * u, a.d
        if abs(dist - abs(a.r - b.r)) <= touching:
            sg = 1.0 if a.r > b.r else -1.0
            return "line", a.a + sg * a.r * u, a.d
        return None
    if {a.kind, b.kind} == {"cylinder", "torus"}:
        cy, to = (a, b) if a.kind == "cylinder" else (b, a)
        if abs(float(cy.d @ to.d)) < 1.0 - 1e-12:
            return None
        off = to.c - cy.a
        off = off - float(off @ cy.d) * cy.d
        if float(np.linalg.norm(off)) > touching:
            return None
        if abs(to.R + to.r - cy.r) <= touching or abs(to.R - to.r - cy.r) <= touching:
            return "circle", to.c, to.d, cy.r
        return None
    return None
