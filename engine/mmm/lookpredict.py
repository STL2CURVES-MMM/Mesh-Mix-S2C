# Added 2026-12-28 ("way P"), used only with DESIGN_LOOK_PREDICTED=1, standing on.
"""Whether the second look may cut a freeform face: only where the pieces come nearer to the surface that the mesh's corners predict.

The second look (cad._second_look) fits a freeform face again in smaller cells and keeps them where they lie closer to the mesh. But a mesh is inscribed
in the design: over a long chord the design itself stands off the triangles, by up to 0.08 mm on test part 33's wall, a made part whose design is known. Its
two right faces were cut into 65 pieces that hug the chords; 99% of the part had stood within 0.05 of the design and then stood within 0.06.

What the design does between two corners shows in the mesh's normals there. A corner's normal is the mean of the face's triangles round it, by their area.
Where the normals at a side's two ends lean apart, a smooth surface stands off the side's middle by (n2 - n1). (p2 - p1) / 8, outward for a round and
inward for a hollow, as a circle's chord does. The three sides' depths give the surface over the whole triangle. So the same points of that predicted
surface are held against each form of a face, whole and cut, and the nearer one is right: by 99 of 100 points, and the farthest breaks a tie. A wall that
bulges where its corners say flat stands off the prediction too, and is still cut (test part 9, 0.13; test part 1, 0.06 and 0.10). So is a face that ends short of
its triangles: the distance counts in every direction, not only along the triangle's normal (test part 4, a face 0.25 off sideways and 0.02 along it).
Where a face has nothing to predict from, a lone triangle or flat ones, the prediction is the mesh itself, and it is decided as without this rule."""
import os

import numpy as np

ON = os.environ.get("DESIGN_LOOK_PREDICTED", "0") == "1"    # (2026-12-28, standing on) the second look keeps a trial only where it comes nearer to the predicted surface
POINTS = 600            # points at which a face's two forms are read, spread evenly over its triangles' area
SHARE = 99.0            # percent of the points by which the two forms are compared


def depths(V, F, normals, areas, T):
    """How far the surface that the corners predict stands off the middles of each triangle's sides 0-1, 1-2 and 2-0, outward positive: (len(T), 3)."""
    f = F[T]
    N = np.zeros((int(f.max()) + 1, 3))
    for c in range(3):
        np.add.at(N, f[:, c], normals[T] * areas[T, None])
    N /= np.maximum(np.linalg.norm(N, axis=1), 1e-300)[:, None]
    X, n = V[f], N[f]
    return np.stack([((n[:, j] - n[:, i]) * (X[:, j] - X[:, i])).sum(1) for i, j in ((0, 1), (1, 2), (2, 0))], 1) / 8.0


def points(V, F, normals, areas, T, seed):
    """Points of the predicted surface over the triangles T, even over their area."""
    g = np.random.default_rng(seed)
    a = areas[T]
    k = g.choice(len(T), POINTS, p=a / a.sum())
    w = g.dirichlet((1.0, 1.0, 1.0), POINTS)
    m = depths(V, F, normals, areas, T)[k]
    sag = 4.0 * (w[:, 0] * w[:, 1] * m[:, 0] + w[:, 1] * w[:, 2] * m[:, 1] + w[:, 2] * w[:, 0] * m[:, 2])
    return np.einsum("kj,kjd->kd", w, V[F[T[k]]]) + sag[:, None] * normals[T[k]]


def _boxes(faces):
    """Each face's box, no smaller than the face: (lows, highs)."""
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib

    lo, hi = [], []
    for f in faces:
        b = Bnd_Box()
        BRepBndLib.Add_s(f, b, False)       # (from its surface and edges, not from triangles, which may stand inside it)
        c, d = b.CornerMin(), b.CornerMax()
        lo.append((c.X(), c.Y(), c.Z()))
        hi.append((d.X(), d.Y(), d.Z()))
    return np.array(lo), np.array(hi)


def distances(faces, P):
    """How far each point lies from the faces. OpenCascade's distance to a face can miss the nearest point and give the border's instead,
    which only ever reads farther; so each face's own surface is asked too, and a nearer foot that lies on the face counts. The faces are asked from the
    nearest box outward, and none whose box lies farther than what is found already: the same answer, for the few faces near the point instead of all."""
    from OCP.BRep import BRep_Tool
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.GeomAPI import GeomAPI_ProjectPointOnSurf
    from OCP.gp import gp_Pnt, gp_Pnt2d
    from OCP.IntTools import IntTools_FClass2d
    from OCP.TopAbs import TopAbs_IN, TopAbs_ON

    lo, hi = _boxes(faces)
    own = [None] * len(faces)
    out = np.empty(len(P))
    for i, p in enumerate(P):
        q = gp_Pnt(*map(float, p))
        v = BRepBuilderAPI_MakeVertex(q).Vertex()
        least = np.linalg.norm(np.maximum(np.maximum(lo - p, p - hi), 0.0), axis=1)     # (no point of the face is nearer than its box)
        d = np.inf
        for j in np.argsort(least, kind="stable"):
            if least[j] >= d:
                break
            if own[j] is None:
                pr = GeomAPI_ProjectPointOnSurf()        # (one kept for the surface: it lays its grid of tries once, and finds the same feet)
                pr.Init(q, BRep_Tool.Surface_s(faces[j]))
                own[j] = (pr, IntTools_FClass2d(faces[j], 1e-7))
            pr, inside = own[j]
            pr.Perform(q)
            for k in range(1, pr.NbPoints() + 1):
                if pr.Distance(k) < d and inside.Perform(gp_Pnt2d(*pr.Parameters(k))) in (TopAbs_IN, TopAbs_ON):
                    d = pr.Distance(k)
            x = BRepExtrema_DistShapeShape(v, faces[j])
            if x.IsDone() and x.Value() < d:
                d = x.Value()
        out[i] = d
    return out


def stands_off(faces, P):
    """How far the faces stand off points P of the predicted surface: (99 of 100 points, the farthest)."""
    d = distances(faces, P)
    return float(np.percentile(d, SHARE)), float(d.max())


def nearer(seg, T, seed, whole, cut):
    """Whether the faces ``cut`` come nearer to the predicted surface over the triangles T than the faces ``whole``, and both readings. A form with a face
    missing (None) isn't nearer."""
    if any(f is None for f in cut):
        return False, None, None
    P = points(np.asarray(seg.V, float), np.asarray(seg.F, np.int64), np.asarray(seg.fn, float), np.asarray(seg.fa, float), T, seed)
    a, b = stands_off(whole, P), stands_off(cut, P)
    return b < a, a, b
