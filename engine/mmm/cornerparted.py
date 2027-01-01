# New file 2027-01-01 for Mesh-Mix-S2C's merged engine (AGPL-3.0) (DESIGN_CORNER_PARTED).
"""A face that is drawn as a hole, because two of its borders cross beside the corner they share.

Each border of a face is a curve of its own, fitted to its own stretch of the mesh. Two that meet at a corner can cross a little before they reach it: one runs past the other's end, or the two
make a thin loop. While the part is built the corner's tolerance covers the loop, and every check passes. A STEP file keeps no tolerances: read back, the outline crosses itself, and OpenCascade's
mesher gives the face no triangles at all. FreeCAD and our own preview draw a hole there, though the face is in the file and the solid is valid. All 17 such faces of 146 finished parts are of
this kind, and so are three of 7.7, 1.3 and 1.1 mm2 on a part made for printing.

**The cure.** The corner is parted in two. Both borders end where they cross, at a new corner. The stretch of border left over between the new corner and the old one becomes the line between the
two neighbours, which now meet there:

    before   F's borders e1 and e2 cross at x and go on to the corner V, where the neighbours G1 (across e1) and G2 (across e2) meet too
    after    F: e1 to X, e2 from X.   G1: e1 to X, then X to V.   G2: V to X, then e2 from X

Where that still leaves a hole, and the two close in on each other like scissors, they are cut a little before the crossing (_before_the_crossing()).

No surface changes, no curve is moved and no gap is opened: every edge lies where it lay, one of them cut in two, the other cut short. (Moving the corner instead fills the face too, but leaves
the corner's other borders ending up to 0.1 from it.)

**Where it looks.** At the saved file as it reads back, as the last step: only there is it seen which faces are bare, and where their borders cross. Only those faces and their neighbours across the
two borders are touched, one corner a round, the widest loop first; a loop that hides nothing stays. The new file takes the old one's place only if it checks as well (better(), _Was.same())
and fewer holes are left, counted over the faces and the settings (bare_faces()). A part without a bare face keeps its file byte for byte."""
import os

import numpy as np

from . import faults

ON = os.environ.get("DESIGN_CORNER_PARTED", "0") == "1"
ROUNDS = 4              # rounds at most: one corner of each bare face is parted in each; past as many as a face has loops, a round that fills none is the last
FREECAD_SHARE = 0.2 / 300   # of a part's length, width and height together: how far FreeCAD lets its chords stand off as it is installed (its display setting, 0.2 %, of a third of their sum)
FREECAD_ANGLE = 0.5         # radians: and how far it lets a round turn in one chord (28.65 degrees)
USERS = frozenset((0, 1))   # of bare_faces' settings, those people have without choosing one: our preview's and FreeCAD's
LOOKS = 240             # points along a border at which a crossing is looked for, half of them crowded towards the corner
CROWDED = 3.0           # how they are crowded: the k-th of n stands at (k / n) ** CROWDED of the border's length from the corner
CLOSER = 3              # times the two pieces that cross are looked at again, each time LOOKS times finer
PLACES = 89             # places along a cut edge at which its curve on a face is held against its curve in space (BRepCheck looks at 23: every fourth of these is one of them)
STEP = "the corner of a face drawn as a hole parted in two"      # as the mending is named in the result
SAME = 1e-7             # OpenCascade's own: two points this close are one


# ---------------------------------------------------------------------------------------------------------------------- the last step

def mended_file(items, path, check, write, verify, report):
    """(items, check, whether anything was mended) after the bare faces of the saved file at path were mended; the items and the check as they were where nothing was."""
    from . import stepio

    said, kept = dict(stepio.STATED), stepio._READ_BACK[0]
    saved = _read(path)
    bare = bare_faces(saved)
    if not bare:
        stepio._READ_BACK[0] = kept         # (the look meshes copies: the shape read back serves the next check too)
        return items, check, False
    report.note(f"Mending {len(bare)} face(s) that other programs would show as holes")
    start = _Turn(items, check, bare, None, said, 0)
    beside = _Beside(path)
    try:
        best = _rounds(start, saved, beside, write, verify, report)
        if best.file is not None:
            os.replace(best.file, path)
            said, items, check = best.said, best.items, best.check
            filled = len(bare) - len(best.bare)
            report.log(f"{filled} face(s) would have been drawn as a hole by other programs, because two of their borders crossed beside a corner. The corner was parted in two where they cross "
                       f"({best.parted} corner(s)), and the faces are filled." if filled else
                       f"{best.parted} corner(s) at which two borders of a face crossed were parted in two: the face is drawn as a hole at fewer settings now.")
        if best.bare:
            report.log(f"{len(best.bare)} face(s) are in the file, but another program may draw a hole there: at "
                       + "; ".join("({:.4g}, {:.4g}, {:.4g})".format(*_middle(f)) for f, _ in best.bare[:6]))
        return items, check, best.file is not None
    finally:
        # (what the writer says of the file that stands, whatever happened, and nothing left beside it)
        stepio.STATED.clear()
        stepio.STATED.update(said)
        beside.keep()


class _Beside:
    """The files tried, beside the one that stands. Each goes as soon as it has lost: a big part's file is tens of MB, and the folder is the user's."""

    def __init__(self, path):
        self.path, self.made, self.there = path, 0, []

    def new(self):
        self.there.append(f"{self.path}.corners{self.made}.step")
        self.made += 1
        return self.there[-1]

    def keep(self, *files):
        for f in [f for f in self.there if f not in files]:
            for g in (f, f + ".part"):              # (the writer's own half-written file, where the disk was full)
                if os.path.exists(g):
                    os.remove(g)
            self.there.remove(f)


class _Turn:
    """Where the mending stands: the shapes, their file's check, [(a bare face, the settings it is bare at)], the file (None: the one first saved), what it states, and the corners parted."""

    def __init__(self, items, check, bare, file, said, parted):
        self.items, self.check, self.bare, self.file, self.said, self.parted = items, check, bare, file, said, parted

    def holes(self, was):
        """What counts, in this order: the holes at the settings people have, all holes, and whether one is new at some setting."""
        return sum(len(at & USERS) for _, at in self.bare), sum(len(at) for _, at in self.bare), not was.no_worse(self.bare)


def _rounds(now, saved, beside, write, verify, report):
    """The turn that left the fewest holes (_Turn.holes) in a file that checks as well."""
    was = _Was(saved, now)
    best, loops = now, max(len(_crossings_of(f)) for f, _ in now.bare)      # (a face with two loops is filled by the second parting only)
    for turn in range(1, ROUNDS + 1):
        try:
            new = _round(now, was, beside, write, verify, best)
            if new is not None and _closed_up(now, new, was):
                # (cut before the crossing instead: kept for these, since the face's outline then closes across the corner and no longer in one point)
                again = _round(now, was, beside, write, verify, best, back=True, held=new.file)
                new = min((new, again or new), key=lambda x: x.holes(was))
        except Exception as fault:      # what the rounds before it have mended stands
            faults.caught(fault)
            report.log(f"Mending the faces that are drawn as holes stopped early ({fault}).")
            break
        if new is None:
            break
        now = new
        if now.holes(was) < best.holes(was):
            best = now
        elif turn >= loops:
            break
        beside.keep(best.file)          # (of a turn that isn't the best the next one needs the shapes, not the file)
        if not now.bare:
            break
    return best


def _closed_up(now, new, was):
    """Whether a face is still bare though its last loop was parted away just now."""
    return any(was.before(f) is not None and not _crossings_of(f) for f, _ in new.bare) and sum(len(_crossings_of(f)) for f, _ in new.bare) < sum(len(_crossings_of(f)) for f, _ in now.bare)


def _round(now, was, beside, write, verify, best, back=False, held=None):
    """The turn after one corner of each bare face was parted, or None. Where the file made with all of them checks worse, its halves are tried, then the halves of those that fail: one bad corner
    costs only itself. Halves of which none stands end it: trying on would write a file for every face, and nothing says that one of them would do.
    back: cut before the crossing (_before_the_crossing); held: a file to be kept meanwhile, beside the best one."""
    groups, got = [[f for f, _ in now.bare]], None
    while groups:
        failed = []
        for faces in groups:
            new = _tried(got or now, faces, was, beside, write, verify, back)
            if new is None:
                failed.append(faces)
            else:
                got = new
            beside.keep(best.file, held, got and got.file)
        if len(failed) == len(groups) > 1:
            break
        groups = [half for faces in failed if len(faces) > 1 for half in (faces[:len(faces) // 2], faces[len(faces) // 2:])]
    return got


def _tried(now, faces, was, beside, write, verify, back):
    """The turn after one corner of each of these bare faces was parted, or None where there is none to part or the file checks worse."""
    from . import stepio

    held = _Held(now.items)
    n = sum(_one_corner(held, f, back) for f in faces)
    if not n:
        return None
    file, items = beside.new(), held.as_items()
    write(items, file)
    said, seen = dict(stepio.STATED), verify(file)
    if not better(seen, now.check):
        return None
    saved = _read(file)
    bare = bare_faces(saved)
    return _Turn(items, seen, bare, file, said, now.parted + n) if was.same(saved, bare) else None


def _read(path):
    from . import stepio

    return stepio.read_again(path) if stepio.SAVED_ONCE else stepio.read_step(path)


def better(new, old):
    """Whether the new file checks no worse than the old: as many solids, shells and faces, as sound and valid, no more open edges, no issue that wasn't there."""
    codes = [{i["code"] for i in c.get("issues", ())} for c in (new, old)]
    return (all(new.get(k) == old.get(k) for k in ("solids", "shells", "faces")) and codes[0] <= codes[1] and new.get("bad_faces", 0) <= old.get("bad_faces", 0)
            and new.get("open_edges", 0) <= old.get("open_edges", 0) and new.get("open_shells", 0) <= old.get("open_shells", 0)
            and all(bool(new.get(k)) >= bool(old.get(k)) for k in ("ok", "valid", "sound")))


class _Was:
    """The file as first saved, for what the numbers of better() can't say of a new one."""

    def __init__(self, saved, turn):
        self.corners = np.array([c for f in _faces(saved) for c in _corners(f)])
        self.bare = [(_kind(f), np.array(_corners(f)), at) for f, at in turn.bare]

    def same(self, saved, bare):
        """Whether the part stands where it stood, and no face is bare that wasn't.

        Every corner of the first file is a corner still: parting one adds one. A face that was bare before is known by its kind and its corners: all of them but the new ones are corners of one
        that was."""
        from scipy.spatial import cKDTree

        now = np.array([c for f in _faces(saved) for c in _corners(f)])
        if cKDTree(now).query(self.corners, p=np.inf)[0].max() > 10 * SAME:
            return False
        return all(self.before(f) is not None for f, _ in bare)

    def no_worse(self, bare):
        """Whether each of these faces was bare already at every setting it is bare at."""
        return all(at <= self.before(f) for f, at in bare)

    def before(self, f):
        """The settings at which the face was bare in the file as first saved, None where it was bare at none."""
        old = [c for c in _corners(f) if _among(c, self.corners)]
        got = [at for kind, corners, at in self.bare if old and kind == _kind(f) and all(_among(c, corners) for c in old)]
        return frozenset().union(*got) if got else None


def _among(c, places):
    return bool((np.abs(places - c).max(axis=1) <= 10 * SAME).any())


def bare_faces(shape):
    """[(face, the settings, by their place in the row below)]: the faces without triangles at the settings other people's programs use, as far as we know them: our preview's, FreeCAD's as it is installed, and a finer one
    for small faces (what every saved face is held to, cad._unmeshable). FreeCAD meshes the part as a whole and takes what comes; at the two others a face is asked again by itself, as the preview does."""
    from OCP.BRepBndLib import BRepBndLib
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
    from OCP.Bnd import Bnd_Box
    from OCP.TopoDS import TopoDS

    from . import cad, meshguard

    box = Bnd_Box()
    BRepBndLib.Add_s(shape, box)
    if box.IsVoid():
        return []
    faces, lo, hi = _faces(shape), box.CornerMin(), box.CornerMax()
    diag, sides = lo.Distance(hi), sum(b - a for a, b in zip(lo.Coord(), hi.Coord()))
    small = {i for i, f in enumerate(faces) if _rough_area(f) < cad.SMALL_FACE * diag * diag}
    bare = {}
    for n, (d, angle, only, alone) in enumerate([(diag * cad.MESH_FINE[0], 0.35, None, True), (sides * FREECAD_SHARE, FREECAD_ANGLE, None, False), (diag * cad.MESH_FINE_SMALL, 0.35, small, True)]):
        if only is not None and not only:
            continue
        whole = BRepBuilderAPI_Copy(shape).Shape()
        meshguard.mesh(whole, max(d, 1e-6), False, angle, True)
        for i, f in enumerate(_faces(whole)):
            if (only is None or i in only) and not _laid(f):
                if alone:
                    f = TopoDS.Face(BRepBuilderAPI_Copy(faces[i]).Shape())
                    meshguard.mesh(f, max(d, 1e-6), False, angle, True)
                if not alone or not _laid(f):
                    bare.setdefault(i, set()).add(n)
    return [(faces[i], frozenset(at)) for i, at in sorted(bare.items())]


def _laid(f):
    from OCP.BRep import BRep_Tool
    from OCP.TopLoc import TopLoc_Location

    t = BRep_Tool.Triangulation_s(f, TopLoc_Location())
    return t is not None and t.NbTriangles() > 0


class _Held:
    """The faces of the shapes to be saved: which of them has an edge, and which has a corner at a place, looked up once for all corners of a round."""

    def __init__(self, items):
        self.items, self.first, self.item, self.changed, self.having, self.places, self.whose = items, [], [], {}, {}, [], []
        for n, (shape, _) in enumerate(items):
            for f in _faces(shape):
                self.item.append(n)
                self.first.append(f)
        self.faces = list(self.first)
        for k in range(len(self.faces)):
            self._note(k)

    def _note(self, k):
        for e in _edges(self.faces[k]):
            self.having.setdefault(hash(e), set()).add(k)
            self.places.append(_place(_first(e)))
            self.whose.append(k)

    def put(self, new):
        for k, f in new.items():
            self.faces[k] = self.changed[k] = f
            self._note(k)

    def across(self, i, e):
        """The index of the one other face that has the edge, or None."""
        got = [k for k in self.having.get(hash(e), ()) if k != i and any(x.IsSame(e) for x in _edges(self.faces[k]))]
        return got[0] if len(got) == 1 else None

    def at(self, corner):
        """The indices of the faces with a corner there."""
        near = np.abs(np.asarray(self.places) - corner).max(axis=1) <= 10 * SAME
        return sorted({self.whose[k] for k in np.flatnonzero(near)})

    def as_items(self):
        return [(_with(shape, [(self.first[k], f) for k, f in self.changed.items() if self.item[k] == n]), name) for n, (shape, name) in enumerate(self.items)]


def _one_corner(held, bare, back=False):
    """Whether the widest loop beside a corner of the bare face (as the file reads back) was parted in the shapes held."""
    for cross in _crossings_of(bare):
        at = _same_borders(held, cross)
        if at is None:
            continue
        try:
            new = _part(held, *at, back)
        except Exception as fault:      # one corner that can't be taken apart stays as it is
            faults.caught(fault)
            new = None
        if new is not None:
            held.put(new)
            return True
    return False


# ---------------------------------------------------------------------------------------------------------------------- where an outline crosses itself

def _crossings_of(f):
    """Where two neighbouring borders of a face cross beside the corner they share, the widest loop first: [{"corner", "middles": of the two borders, "points": of the crossing on each, "at": their parameters there}]."""
    from OCP.BRep import BRep_Tool
    from OCP.BRepTools import BRepTools_WireExplorer
    from OCP.TopAbs import TopAbs_WIRE
    from OCP.TopoDS import TopoDS

    found = []
    for w in _subs(f, TopAbs_WIRE):
        walk, edges = BRepTools_WireExplorer(TopoDS.Wire(w), f), []
        while walk.More():
            e = TopoDS.Edge(walk.Current())
            if not BRep_Tool.Degenerated_s(e):      # (where two borders miss each other in the face's plane, the reader puts an edge of no length between them)
                edges.append(e)
            walk.Next()
        for k in range(len(edges) if len(edges) > 1 else 0):
            e1, e2 = edges[k], edges[(k + 1) % len(edges)]
            if e1.IsSame(e2) or BRep_Tool.IsClosed_s(e1, f) or BRep_Tool.IsClosed_s(e2, f):
                continue
            cross = _crossing(e1, e2, f)
            if cross is None or not _loop_is_the_lesser(edges, k, cross, f):
                continue
            points = _point(e1, cross[0]), _point(e2, cross[1])
            corner = _point(e1, _ends(e1)[1])
            found.append({"corner": _place(_last(e1)), "middles": (_point(e1, np.mean(_ends(e1))), _point(e2, np.mean(_ends(e2)))), "points": points, "at": cross,
                          "wide": float(np.linalg.norm(points[0] - corner))})
    return sorted(found, key=lambda x: -x["wide"])


def _crossing(e1, e2, f):
    """(t1, t2): where e1, which ends at the corner, and e2, which starts there, cross in the face's own plane, the crossing farthest from the corner along e1; None where they don't."""
    far = np.arange(LOOKS // 2 + 1) / (LOOKS // 2)
    share = np.unique(np.r_[far, far ** CROWDED])           # (0 at the corner, 1 at the border's other end)
    (a1, v1), (v2, b2) = _ends(e1), _ends(e2)
    T1, T2 = v1 + share * (a1 - v1), v2 + share * (b2 - v2)
    hits = [h for h in _crossings(_flat(e1, f, T1), _flat(e2, f, T2)) if h[0] + h[1] > 0]       # (the two first pieces share the corner itself)
    if not hits:
        return None
    i, j, s, t = max(hits, key=lambda h: h[0] + h[2])
    lo1, hi1, lo2, hi2 = T1[i], T1[i + 1], T2[j], T2[j + 1]
    for _ in range(CLOSER):
        U1, U2 = np.linspace(lo1, hi1, LOOKS + 1), np.linspace(lo2, hi2, LOOKS + 1)
        near = _crossings(_flat(e1, f, U1), _flat(e2, f, U2))
        if not near:
            break
        i, j, s, t = near[0]
        lo1, hi1, lo2, hi2 = U1[i], U1[i + 1], U2[j], U2[j + 1]
    return float(lo1 + s * (hi1 - lo1)), float(lo2 + t * (hi2 - lo2))


def _crossings(P, Q):
    """[(i, j, s, t)]: piece i of the line of points P crosses piece j of Q, at the shares s and t of the two pieces."""
    D, E = np.diff(P, axis=0), np.diff(Q, axis=0)
    d = D[:, None, 0] * E[None, :, 1] - D[:, None, 1] * E[None, :, 0]
    W = Q[None, :-1] - P[:-1, None]
    with np.errstate(all="ignore"):
        s = (W[..., 0] * E[None, :, 1] - W[..., 1] * E[None, :, 0]) / d
        t = (W[..., 0] * D[:, None, 1] - W[..., 1] * D[:, None, 0]) / d
        ok = (s >= 0) & (s <= 1) & (t >= 0) & (t <= 1)
    return [(int(i), int(j), float(s[i, j]), float(t[i, j])) for i, j in np.argwhere(ok)]


def _loop_is_the_lesser(edges, k, cross, f):
    """Whether the loop through the corner encloses less than the rest of the outline does: the rest is then the face, and the loop is what must go."""
    m = len(edges)
    e1, e2 = edges[k], edges[(k + 1) % m]
    (a1, v1), (v2, b2) = _ends(e1), _ends(e2)
    loop = np.vstack([_flat(e1, f, np.linspace(cross[0], v1, LOOKS)), _flat(e2, f, np.linspace(v2, cross[1], LOOKS))])
    rest = [_flat(e2, f, np.linspace(cross[1], b2, LOOKS))]
    rest += [_flat(edges[(k + j) % m], f, np.linspace(*_ends(edges[(k + j) % m]), LOOKS)) for j in range(2, m)]
    rest.append(_flat(e1, f, np.linspace(a1, cross[0], LOOKS)))
    return abs(_signed(loop)) < abs(_signed(np.vstack(rest)))


def _signed(P):
    P = P - P[0]
    Q = np.roll(P, -1, axis=0)
    return float((P[:, 0] * Q[:, 1] - Q[:, 0] * P[:, 1]).sum() / 2)


# ---------------------------------------------------------------------------------------------------------------------- parting the corner

def _same_borders(held, cross):
    """(the face's index, its two borders as it walks them, their parameters at the crossing) in the shape that was saved, for a crossing seen in the file; None where it isn't there."""
    from OCP.BRep import BRep_Tool
    from OCP.TopAbs import TopAbs_WIRE

    def near(v):
        return float(np.abs(_place(v) - cross["corner"]).max()) <= 10 * SAME
    best = None
    ways = [(cross["middles"], cross["points"], cross["at"])]
    ways.append(tuple(x[::-1] for x in ways[0]))        # (the writer turns a solid that stands inside out: the file then walks the borders the other way)
    for i in held.at(cross["corner"]):
        for w in _subs(held.faces[i], TopAbs_WIRE):
            edges = [e for e in _edges(w) if not BRep_Tool.Degenerated_s(e)]
            for e1 in (e for e in edges if near(_last(e))):
                for e2 in (e for e in edges if near(_first(e)) and not e.IsSame(e1) and _first(e).IsSame(_last(e1))):
                    for middles, points, at in ways:
                        off = sum(float(np.linalg.norm(_point(e, np.mean(_ends(e))) - m)) for e, m in zip((e1, e2), middles))
                        if best is None or off < best[0]:
                            best = (off, i, e1, e2, points, at)
    if best is None:
        return None
    _, i, e1, e2, points, at = best
    ts = [_nearest(e, p, t) for e, p, t in zip((e1, e2), points, at)]
    return None if None in ts else (i, e1, e2, *ts)


def _nearest(e, p, t):
    """The edge's parameter at the point p, which lies on its curve: t, as the file has it, where the point is there; None where the curve doesn't pass p, or p stands at an end."""
    from OCP.BRep import BRep_Tool
    from OCP.GeomAPI import GeomAPI_ProjectPointOnCurve
    from OCP.gp import gp_Pnt

    a, b = sorted(_ends(e))
    if a < t < b and np.linalg.norm(_point(e, t) - p) <= 10 * SAME:
        return t
    pr = GeomAPI_ProjectPointOnCurve(gp_Pnt(*map(float, p)), BRep_Tool.Curve_s(e, 0.0, 1.0), a, b)
    if not pr.NbPoints() or pr.LowerDistance() > 10 * SAME:
        return None
    t = float(pr.LowerDistanceParameter())
    return t if a < t < b else None


def _part(held, i, e1, e2, t1, t2, back=False):
    """{index: new face}: the corner between the borders e1 and e2 of face i, as it walks them, parted where they cross (at t1 and t2), or None where that can't be done soundly."""
    from OCP.BRep import BRep_Tool

    faces, g1, g2 = held.faces, held.across(i, e1), held.across(i, e2)
    if g1 is None or g2 is None or g1 == g2:
        return None                     # (an open border, or one neighbour on both sides, where the stretch left over would only hang into it: not met)
    V = _last(e1)
    corner = _place(V)
    if back:
        t1, t2 = _before_the_crossing(e1, t1, e2, t2)

    # the stretch left over: the end of e1, or the start of e2, first the one that ends nearer the old corner and lies nearer the face it is new to
    def stands_off(e, t, v, g):
        S = BRep_Tool.Surface_s(faces[g])
        return max(float(np.linalg.norm(_point(e, v) - corner)), *(_off(S, _point(e, u)) for u in np.linspace(t, v, 9)))
    off1, off2 = stands_off(e1, t1, _ends(e1)[1], g2), stands_off(e2, t2, _ends(e2)[0], g1)
    # (no new edge may stand off more than the two borders do now: as far as they run apart in the loop or stand off their faces, measured, since a tolerance can be far wider than what it covers.
    # And the stretch may not stand off its new neighbour past the tolerance of the corner and its borders either)
    loop1, loop2 = (np.array([_point(e, u) for u in np.linspace(t, v, PLACES)]) for e, t, v in ((e1, t1, _ends(e1)[1]), (e2, t2, _ends(e2)[0])))
    apart = np.linalg.norm(loop1[:, None] - loop2[None], axis=2)
    room = max([float(apart.min(axis=1).max()), float(apart.min(axis=0).max())]
               + [_gap(e, faces[g], ts) for e, t, others in ((e1, t1, (i, g1)), (e2, t2, (i, g2))) for ts in _places(e, t) for g in others])
    most = min(room, max(BRep_Tool.Tolerance_s(V), BRep_Tool.Tolerance_s(e1), BRep_Tool.Tolerance_s(e2)))
    for off, first in sorted([(off1, True), (off2, False)], key=lambda x: x[0]):
        # (past it, the neighbours don't meet along that stretch)
        got = _built(faces, i, e1, e2, t1, t2, g1, g2, first, off, room, most) if off <= most else None
        if got is not None:
            return got
    return None


def _built(faces, i, e1, e2, t1, t2, g1, g2, first, off, room, most):
    """_part's new faces with the end of e1 (first) or the start of e2 as the line between the two neighbours, off so far from the one it is new to; None where it would stand off that one by
    more than most, or another edge off its face by more than room, or a face isn't sound."""
    from OCP.BRep import BRep_Builder, BRep_Tool
    from OCP.ShapeFix import ShapeFix_Edge
    from OCP.TopoDS import TopoDS_Vertex
    from OCP.gp import gp_Pnt

    from . import meshguard

    V = _last(e1)
    B, X = BRep_Builder(), TopoDS_Vertex()
    B.MakeVertex(X, gp_Pnt(*map(float, _new_corner(e1, t1, e2, t2))), SAME)
    start1, tail1, tail2, rest2 = _cut(e1, t1, X, True), _cut(e1, t1, X, False), _cut(e2, t2, X, True), _cut(e2, t2, X, False)
    if first:
        rows, tail, new_to = {g1: [(e1, [start1, tail1])], g2: [(e2, [_turned(tail1), rest2])]}, tail1, g2
    else:
        rows, tail, new_to = {g1: [(e1, [start1, _turned(tail2)])], g2: [(e2, [tail2, rest2])]}, tail2, g1
    # (an edge of no length that a reader put between the two at the old corner goes with the loop)
    none = [(e, []) for e in _edges(faces[i]) if BRep_Tool.Degenerated_s(e) and _first(e).IsSame(V) and _last(e).IsSame(V)]
    out = {i: _face(faces[i], [(e1, [start1]), (e2, [rest2]), *none]), **{g: _face(faces[g], r) for g, r in rows.items()}}
    ShapeFix_Edge().FixAddPCurve(tail, out[new_to], False, max(off, SAME))
    B.UpdateEdge(tail, max(BRep_Tool.Tolerance_s(tail), off * 1.01))
    # (a tolerance is measured at so many places along an edge: on a piece of it those are other places, and a curve can stand a hair farther from its face there. BRepCheck then refuses the face)
    cut = [start1, tail1, tail2, rest2]
    for g, f in out.items():
        for e in (e for e in _edges(f) if any(e.IsSame(c) for c in cut)):
            gap = _gap(e, f, np.linspace(*sorted(_ends(e)), PLACES))
            if gap > (most if g == new_to and e.IsSame(tail) else room) + SAME:
                return None             # (the leftover stretch as it was drawn on the neighbour: its curve there can swing wider than the stretch itself stands off)
            if gap * 1.01 > BRep_Tool.Tolerance_s(e):
                B.UpdateEdge(e, gap * 1.01)
    # the new corner covers its edges' ends, in space and as each face has them, from any one of them to any other: BRepCheck holds an outline closed by the distance between two ends, not by each
    # one's own from the corner
    ends = np.array([p for f in out.values() for e in _edges(f) for t, v in zip(_ends(e), (_first(e), _last(e))) if v.IsSame(X) for p in (_point(e, t), _on(f, e, t))])
    B.UpdateVertex(X, max(float(np.linalg.norm(ends[:, None] - ends[None], axis=2).max()) * 1.01, SAME))
    return out if all(meshguard.valid(f) for f in out.values()) else None


def _before_the_crossing(e1, t1, e2, t2):
    """Where two borders are cut that close in on each other like the blades of scissors: a little before their crossing, by as much as they are apart there at most.

    Such a pair still crosses once a mesher has made chords of it, at one fineness or another: a strip of 2.2 mm2, cut at the very crossing, was left bare at 8 of 28 settings, and at none cut
    0.0096 before it, which is how far apart its borders are there, across the face. Borders that meet square, or run on into each other, are cut at the crossing. Only asked for where the cut at the
    crossing left a hole: cut before it, the outline closes across the corner."""
    apart = float(np.linalg.norm(_point(e1, t1) - _point(e2, t2)))
    back = apart * max(0.0, -float(_way(e1, t1, True) @ _way(e2, t2, True)))
    return _along(e1, t1, _ends(e1)[0], back), _along(e2, t2, _ends(e2)[1], back)


def _along(e, t, end, way):
    """The edge's parameter so far along it from t towards its end; half the way there at most."""
    ts = t + (np.arange(LOOKS + 1) / LOOKS) ** CROWDED * (end - t)
    gone = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff([_point(e, u) for u in ts], axis=0), axis=1))]
    return float(np.interp(min(way, gone[-1] / 2), gone, ts))


def _new_corner(e1, t1, e2, t2):
    """Where the new corner stands: between the two borders' points at the crossing, there where each border's nearest point to it is its own point at the crossing.

    A file says of an edge only which curve it lies on and which corners it has; a reader ends it at the curve's nearest point to the corner. The two borders are up to a few hundredths apart where
    they cross in the face's plane, and from the point midway a reader ended one of them past the crossing again, by 0.01 of 0.02: the loop was back, smaller. Square to both borders there is no
    such slip. Where the two run so nearly side by side that this place lies farther from them than they are apart, midway is taken."""
    p1, p2 = _point(e1, t1), _point(e2, t2)
    mid, apart = (p1 + p2) / 2, float(np.linalg.norm(p1 - p2))
    d1, d2 = _way(e1, t1), _way(e2, t2)
    X = mid + np.linalg.lstsq(np.array([d1, d2]), np.array([(p1 - mid) @ d1, (p2 - mid) @ d2]), rcond=None)[0]
    return X if max(np.linalg.norm(X - p1), np.linalg.norm(X - p2)) <= apart else mid


def _way(e, t, walked=False):
    """The direction of the edge's curve at t, of length 1; with walked, as the edge is walked."""
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.gp import gp_Pnt, gp_Vec

    p, v = gp_Pnt(), gp_Vec()
    BRepAdaptor_Curve(e).D1(float(t), p, v)
    v = np.array([v.X(), v.Y(), v.Z()])
    a, b = _ends(e)
    return v / max(float(np.linalg.norm(v)), 1e-300) * (-1.0 if walked and b < a else 1.0)


def _places(e, t):
    """Where the two pieces of an edge cut at t are measured, each from its curve's lower end up."""
    a, b = sorted(_ends(e))
    return np.linspace(a, t, PLACES), np.linspace(t, b, PLACES)


def _gap(e, f, ts):
    """How far the edge's curve on the face stands from its curve in space, the farthest of the places ts."""
    return max(float(np.linalg.norm(_point(e, t) - _on(f, e, t))) for t in ts)


def _off(S, p):
    from OCP.GeomAPI import GeomAPI_ProjectPointOnSurf
    from OCP.gp import gp_Pnt

    pr = GeomAPI_ProjectPointOnSurf(gp_Pnt(*map(float, p)), S)
    return float(pr.LowerDistance()) if pr.NbPoints() else float("inf")


def _cut(e, t, X, start):
    """The edge cut at t, where the corner X stands: its stretch before t as it is walked (start), or the one after. A new edge on the same curve, in space and on its faces."""
    from OCP.BRep import BRep_Builder, BRep_Tool
    from OCP.Geom import Geom_BSplineCurve
    from OCP.TopAbs import TopAbs_FORWARD, TopAbs_REVERSED
    from OCP.TopExp import TopExp
    from OCP.TopoDS import TopoDS

    first = start == (e.Orientation() != TopAbs_REVERSED)       # (whether the stretch kept is the curve's own first part)
    f = TopoDS.Edge(e.Oriented(TopAbs_FORWARD))
    a, b = sorted(_ends(e))
    new, B = TopoDS.Edge(f.EmptyCopied()), BRep_Builder()
    B.Add(new, (TopExp.FirstVertex_s(f) if first else X).Oriented(TopAbs_FORWARD))
    B.Add(new, (X if first else TopExp.LastVertex_s(f)).Oriented(TopAbs_REVERSED))
    lo, hi = (a, t) if first else (t, b)
    c = BRep_Tool.Curve_s(f, 0.0, 1.0)
    if isinstance(c, Geom_BSplineCurve):
        # (the curve itself ends there: a file says only which corners an edge has, and a reader that looks for the corner's place on a longer curve can find it past the crossing again)
        c = c.Copy()
        c.Segment(lo, hi)
        B.UpdateEdge(new, c, BRep_Tool.Tolerance_s(f))
    B.Range(new, lo, hi)
    return TopoDS.Edge(new.Oriented(e.Orientation()))


def _face(f, rows):
    """The face with some of its edges replaced, rows = [(an edge, what stands in its place, both as they are walked the same way)]: turned round where this face walks the edge the other way."""
    from OCP.BRep import BRep_Builder
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_WIRE
    from OCP.TopoDS import TopoDS, TopoDS_Wire

    B, out = BRep_Builder(), TopoDS.Face(f.EmptyCopied())
    for w in _subs(f, TopAbs_WIRE):
        wire = TopoDS_Wire()
        B.MakeWire(wire)
        for e in _subs(w, TopAbs_EDGE):
            row = next((r for r in rows if r[0].IsSame(e)), None)
            for x in [e] if row is None else row[1] if row[0].Orientation() == e.Orientation() else [_turned(x) for x in reversed(row[1])]:
                B.Add(wire, x)
        wire.Closed(w.Closed())
        B.Add(out, wire)
    return out


def _with(shape, pairs):
    """The shape with some faces replaced: pairs = [(the face, the new one)]. All else is the very shape it was."""
    from OCP.BRep import BRep_Builder
    from OCP.TopAbs import TopAbs_FACE, TopAbs_FORWARD
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS_Iterator

    if shape.ShapeType() == TopAbs_FACE:
        # (by its content alone: a face taken out of a solid that stands elsewhere carries the solid's place, its entry in the shell doesn't)
        new = next((n for f, n in pairs if f.IsPartner(shape)), None)
        return shape if new is None else new.Located(shape.Location()).Oriented(shape.Orientation())
    kids, walk = [], TopoDS_Iterator(shape, False, False)
    while walk.More():
        kids.append(walk.Value())
        walk.Next()
    new = [_with(k, pairs) for k in kids]
    if all(a is b for a, b in zip(kids, new)):
        return shape
    out, B = shape.EmptyCopied(), BRep_Builder()
    # (added to it where it stands neither turned nor moved: Add takes a shape's own place and turn off what is added, and the children here are as the shape holds them)
    plain = out.Located(TopLoc_Location()).Oriented(TopAbs_FORWARD)
    for k in new:
        B.Add(plain, k)
    out.Closed(shape.Closed())
    return out


# ---------------------------------------------------------------------------------------------------------------------- small readings

def _subs(s, kind):
    from OCP.TopExp import TopExp_Explorer

    x, out = TopExp_Explorer(s, kind), []
    while x.More():
        out.append(x.Current())
        x.Next()
    return out


def _faces(s):
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopoDS import TopoDS

    return [TopoDS.Face(f) for f in _subs(s, TopAbs_FACE)]


def _edges(f):
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopoDS import TopoDS

    return [TopoDS.Edge(e) for e in _subs(f, TopAbs_EDGE)]


def _first(e):
    from OCP.TopExp import TopExp

    return TopExp.FirstVertex_s(e, True)


def _last(e):
    from OCP.TopExp import TopExp

    return TopExp.LastVertex_s(e, True)


def _turned(e):
    from OCP.TopoDS import TopoDS

    return TopoDS.Edge(e.Reversed())


def _ends(e):
    """(the edge's parameter where it is entered, and where it is left), as its orientation walks it."""
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.TopAbs import TopAbs_REVERSED

    c = BRepAdaptor_Curve(e)
    a, b = c.FirstParameter(), c.LastParameter()
    return (b, a) if e.Orientation() == TopAbs_REVERSED else (a, b)


def _point(e, t):
    from OCP.BRepAdaptor import BRepAdaptor_Curve

    return np.array(BRepAdaptor_Curve(e).Value(float(t)).Coord())


def _flat(e, f, ts):
    """The edge's curve in the face's own plane, at the parameters ts."""
    from OCP.BRepAdaptor import BRepAdaptor_Curve2d

    c = BRepAdaptor_Curve2d(e, f)
    return np.array([c.Value(float(t)).Coord() for t in ts])


def _on(f, e, t):
    """The point of the face at which the edge's curve on it stands."""
    from OCP.BRepAdaptor import BRepAdaptor_Surface

    return np.array(BRepAdaptor_Surface(f, False).Value(*map(float, _flat(e, f, [t])[0])).Coord())


def _place(v):
    from OCP.BRep import BRep_Tool

    return np.array(BRep_Tool.Pnt_s(v).Coord())


def _middle(f):
    return np.array(_sized(f).CentreOfMass().Coord())


def _rough_area(f):
    """By the fixed rule, a tenth of the time of the adaptive one (3 s of every look at 1,187 faces): it only says which faces are small enough to be asked at the finer setting too."""
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    g = GProp_GProps()
    BRepGProp.SurfaceProperties_s(f, g)
    return abs(g.Mass())


def _sized(f):
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    g = GProp_GProps()
    BRepGProp.SurfaceProperties_s(f, g, 1e-5)       # (adaptively, as stepio.area: the fixed rule gave a thin face three times its area)
    return g


def _corners(f):
    from OCP.TopAbs import TopAbs_VERTEX
    from OCP.TopoDS import TopoDS

    return [_place(TopoDS.Vertex(v)) for v in _subs(f, TopAbs_VERTEX)]


def _kind(f):
    from OCP.BRepAdaptor import BRepAdaptor_Surface

    return BRepAdaptor_Surface(f, False).GetType()
