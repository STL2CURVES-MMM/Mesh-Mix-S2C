# second.py: new 2026-12-27.
# Used by pipeline.py with DESIGN_COMPARE_SECOND=1, standing on.
"""A second version of a part replaces a first one made of CAD faces only if it follows the mesh at least as well.

When a check refuses a part, the pipeline makes it again another way. Being within the tolerance was enough for that second version to be
taken: a gear housing's 282 CAD faces, whose only fault was a false alarm in OpenCascade's check, were replaced by 1,509 smooth patches
(29.2% of the mesh's corners held against 0.46%), and nobody had compared the two.

The measure is the share of the mesh's own corners that lie on the shape's faces to the file's own limit (8 steps of its precision), on the
same randomly picked corners for both. A corner where the mesh bends sharply must lie on an edge of the shape as well: it belongs to two
faces, and either would do otherwise (on a rod all corners are on the rims, and the ends of one too thick cover them all). Where that doesn't tell them apart (a scan, whose corners no surface holds), the 99th percentile of
the same distances decides. What can't be measured is no pass: the first version stays.

Corners look one way, from the mesh to the shape: a face that sticks out of the part isn't seen. So the pipeline asks only about a first
version that follows the mesh by its own check, which looks both ways."""
import math
import os

import numpy as np

from . import faults

ON = os.environ.get("DESIGN_COMPARE_SECOND") == "1"
CORNERS = 3000      # corners measured at most, picked with a fixed seed: a share is then known to 1.8 points or better, in some 10 s on a big part
SURE = 2.0          # times its own uncertainty a difference must pass to count
SHARP = 40.0        # degrees: a bend over this is an edge of the design, not a step of a curve (casesag.BEND, fidelity.chord_stats)
EDGE_POINTS = 20000 # points the shape's edges are laid out in, to find the edges nearest a corner before measuring to the curves themselves
FLOORS = 8          # steps of the file's precision a corner may stand off a face it lies on (as pipeline.LOOSE_FLOORS)

told = []           # what was compared in this conversion, for the result (cleared by the pipeline at its start)


def corners(body):
    """The corners both versions are measured at, whether they are all there are, and which lie where the mesh bends sharply:
    all of a small body's, else CORNERS of them."""
    P, on = [], []
    for s in body:
        V, F = np.asarray(s.V, float), np.asarray(s.F)
        N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        size = np.linalg.norm(N, axis=1)
        N /= np.maximum(size, 1e-300)[:, None]
        E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
        tri = np.tile(np.arange(len(F)), 3)
        o = np.lexsort((E[:, 1], E[:, 0]))
        E, tri = E[o], tri[o]
        k = np.nonzero((E[1:] == E[:-1]).all(axis=1))[0]
        a, b = tri[k], tri[k + 1]
        bent = ((N[a] * N[b]).sum(axis=1) < math.cos(math.radians(SHARP))) & (size[a] > 0) & (size[b] > 0)
        sharp = np.zeros(len(V), bool)
        sharp[E[k[bent]].ravel()] = True
        used = np.unique(F)
        P.append(V[used])
        on.append(sharp[used])
    P, on = np.vstack(P), np.concatenate(on)
    if len(P) <= CORNERS:
        return P, True, on
    k = np.sort(np.random.default_rng(0).choice(len(P), CORNERS, replace=False))
    return P[k], False, on[k]


def _to_edges(shape, X):
    """Each point's distance to the nearest edge between two faces of the shape, to the edge's own curve. (A round face's seam, where it
    closes on itself, is no edge of the design: a corner on it would be held by chance.)"""
    from OCP.BRep import BRep_Tool
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    from OCP.gp import gp_Pnt
    from scipy.spatial import cKDTree
    edges, laid, seen, y = [], [], set(), TopExp_Explorer(shape, TopAbs_FACE)
    while y.More():
        face = TopoDS.Face(y.Current())
        y.Next()
        x = TopExp_Explorer(face, TopAbs_EDGE)
        while x.More():
            e = TopoDS.Edge(x.Current())
            x.Next()
            if BRep_Tool.Degenerated_s(e) or BRep_Tool.IsClosed_s(e, face):
                continue
            c = BRepAdaptor_Curve(e)
            q = np.array([c.Value(u).Coord() for u in np.linspace(c.FirstParameter(), c.LastParameter(), 9)])
            key = tuple(np.round(np.sort(q[[0, 4, 8]], axis=0), 9).ravel())     # (an edge is met once from each of its faces)
            if key not in seen:
                seen.add(key)
                edges.append((e, c))
                laid.append(float(np.linalg.norm(np.diff(q, axis=0), axis=1).sum()))
    if not edges:
        return np.full(len(X), np.inf)
    n = np.clip(np.ceil(np.array(laid) / max(sum(laid), 1e-300) * EDGE_POINTS), 5, EDGE_POINTS).astype(int)
    pts = np.array([c.Value(u).Coord() for (_, c), m in zip(edges, n) for u in np.linspace(c.FirstParameter(), c.LastParameter(), int(m))])
    own = np.repeat(np.arange(len(edges)), n)
    near = cKDTree(pts).query(X, k=min(8, len(pts)))[1].reshape(len(X), -1)
    out = np.empty(len(X))
    for i, p in enumerate(X):
        v = BRepBuilderAPI_MakeVertex(gp_Pnt(*map(float, p))).Vertex()
        out[i] = min(BRepExtrema_DistShapeShape(v, edges[k][0]).Value() for k in set(own[near[i]].tolist()))
    return out


def distances(shape, X, sharp=None):
    """Each corner's distance to the shape's nearest face, on the face itself, and where the mesh is sharp to its nearest edge if that is
    farther; None where that can't be worked out."""
    from .fidelity import exact_distances
    try:
        d = np.array(exact_distances(shape, X)[0], float)
        if sharp is not None and np.any(sharp):
            d[sharp] = np.maximum(d[sharp], _to_edges(shape, X[sharp]))
    except Exception as e:  # (a measure that fails is no pass, and never ends the conversion)
        faults.caught(e)
        return None
    d[~np.isfinite(d)] = np.inf
    return d if len(d) == len(X) and np.isfinite(d).any() else None


def compare(first, second, X, limit, whole=False, sharp=None, second_cad=False):
    """Whether the second shape follows the mesh at least as well as the first, and what was read:
    {"second_as_well", "by", "first": {"held", "p99"}, "second":...}. whole: X is every corner there is, so a share has no
    uncertainty. A tie (the percentiles within the limit of each other) keeps the first, for its CAD faces; if the second has CAD faces too
    (second_cad), it goes to the second, which has no fault."""
    out = {"second_as_well": False, "by": "not measured", "corners": int(len(X)), "limit": float(limit) if limit else None}
    if not len(X) or not limit or not math.isfinite(limit):
        return out
    d1, d2 = distances(first, X, sharp), distances(second, X, sharp)
    for name, d in (("first", d1), ("second", d2)):
        if d is not None:
            out[name] = {"held": float((d <= limit).mean()), "p99": float(np.percentile(d, 99, method="higher"))}
    if d1 is None or d2 is None:
        return out
    gain = (d2 <= limit).astype(float) - (d1 <= limit).astype(float)
    unsure = 0.0 if whole else float(gain.std() / math.sqrt(len(X)))
    if abs(gain.mean()) > SURE * unsure:
        out.update(second_as_well=bool(gain.mean() > 0), by="corners held")
    else:
        a, b = out["first"]["p99"], out["second"]["p99"]
        if a == b or abs(a - b) <= limit:
            out.update(second_as_well=bool(second_cad), by="tie")
        else:
            out.update(second_as_well=b < a, by="99th percentile")
    return out


def _as_saved(shape):
    """The shape written to a STEP file and read back, or None."""
    import tempfile

    from . import stepio
    fd, p = tempfile.mkstemp(suffix=".step", prefix="mmm-spot-")
    os.close(fd)
    try:
        stepio.write_step(shape, p)
        return stepio.read_step(p)
    except Exception as e:
        faults.caught(e)
        return None
    finally:
        try:
            os.remove(p)
        except OSError:
            pass


def spot(shape, check=None):
    """Where the first version was refused, in words, "" if no place can be named: faces broken in the saved file by the
    check's own words, else a face two of whose lines seem to cross, in memory or as saved and read back (a solid sound in
    memory can be refused only there)."""
    from OCP.BRep import BRep_Tool
    from OCP.TopAbs import TopAbs_FACE, TopAbs_VERTEX
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    from . import meshguard, stepio
    named = (check or {}).get("bad_face_list") or []
    if named:
        return "; ".join(stepio._say_bad_face(d) for d in named[:stepio.NAME_FACES])

    def ends(e):
        x, out = TopExp_Explorer(e, TopAbs_VERTEX), []
        while x.More():
            p = BRep_Tool.Pnt_s(TopoDS.Vertex(x.Current()))
            out.append((p.X(), p.Y(), p.Z()))
            x.Next()
        return out

    def crossing(shape):
        faces, x = [], TopExp_Explorer(shape, TopAbs_FACE)
        while x.More():
            faces.append(TopoDS.Face(x.Current()))
            x.Next()
        for hits in meshguard.self_crossings(faces):
            for h in hits:
                if h.e1 is None or h.e2 is None:
                    continue
                a, b = ends(h.e1), ends(h.e2)
                p = min(((math.dist(p, q), p) for p in a for q in b), default=None)
                if p is not None:
                    return "two lines of one face seem to cross near (%.3f, %.3f, %.3f)" % p[1]
        return ""
    try:
        at = crossing(shape)
        if not at:
            saved = _as_saved(shape)
            at = crossing(saved) if saved is not None else ""
        return at
    except Exception as e:  # (no place named: the words go without one)
        faults.caught(e)
    return ""


def words(got, kind, why, where, bulge=""):
    """What the user reads when the first version stays."""
    s = f"the CAD faces were kept although a check refused them: {why}"
    if where:
        s += f" ({where})"
    if got["by"] == "not measured":
        s += f". Another version was made with {kind}, but the two couldn't be compared, so the first one stays."
    elif got["by"] == "tie":
        s += f". Another version, made with {kind}, follows the mesh no better, and it has no CAD faces."
    else:
        a, b = got["first"], got["second"]
        s += (f". Another version, made with {kind}, follows the mesh less well: of the mesh's corners {b['held']:.1%} lie on it to the "
              f"file's precision, against {a['held']:.1%}" if got["by"] == "corners held" else
              f". Another version, made with {kind}, follows the mesh less well: 99% of the mesh's corners lie within {b['p99']:.3g} of it, "
              f"against {a['p99']:.3g}") + "."
    if bulge:
        s += f" One thing more: {bulge}."
    return s + " Check that place in your CAD program before relying on it."
