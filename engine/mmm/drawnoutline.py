"""A closed outline read as the curves it was drawn with (2026-12-30; DESIGN_DRAWN_OUTLINE, standing on; 0 is the way back).

A star socket, a logo or a letter's hole is often drawn as a chain of quadratic curves that run on into each other smoothly: what a
TrueType font is made of, and what many drawing programs make of any outline. Pulled straight it is one smooth wall. A mesh gives
each curve a few flat strips, and a smooth curve laid through all the corners at once then misses the drawing between them: where
two curves meet the bend changes at once, which a smoothing spline can't do (the socket this was made for: 0.014 off, for a
chord's sag of 0.016).

But a program walks a curve by a rule, so its corners say which curve it is. Read here:
- Curves of three chords and more (_curves), whose corners lie at equal steps of the curve's parameter, or at halves of it and halves of
  the halves. Three corners fix such a curve; every corner more has a place it must take, to the file's rounding, and is the
  witness. The same steps started one corner on must miss their places by far, else it is no more than a piece of some other smooth
  curve. (True arcs need no rule of their own: a curve of degree two follows an arc to the file's rounding over a few degrees only, and
  no outline is made of those alone.)
- Between two such curves one of two chords or of one (read, _one): the curve that leaves both of them tangentially. With two chords the corner
  between them is a witness still. With one there is none but the two directions, so it may turn no further, and stand no further off its
  curve, than a chord of the outline's other curves does: a flat side would stand off both directions, as none does in an outline that is
  smooth everywhere else.

An outline is read whole or not at all: every chord is one of these curves' and every joint is smooth to the rounding. Then it is
one curve of degree two whose bend may change at the joints only, exactly the drawing, and its wall is saved as two halves
(DrawnLoop.halves), because a face can't run all the way round one surface.

The rule of halves, its reading from the turning chords and the witness one corner on are taken from fontwalls.py (branch
duv/beat-letters), which reads letters curve by curve."""
import numpy as np

from .sweep import ProfileCurve

SIGMAS = 4.0                # standard deviations of the file's rounding within which two places or directions agree
FAR = 10.0                  # the same steps started one corner on miss their places by this many times what the rounding explains
HALVED = 16                 # a program that halves the parameter does so four times at most: steps of a sixteenth
STEPS = 64                  # chords of one curve walked in equal steps, at most (a finer one is a smooth curve to every other step)
BEND = np.pi                # a curve of degree two turns less than half a turn
PAST = 0.05                 # share of its length that each half's surface reaches past its ends
SAG = 0.05                  # of the fit's limit: how far the dense polyline that distances are read from may stand off the curve


def _wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def _dir(u):
    return np.arctan2(u[..., 1], u[..., 0])


def _halved(W, turned):
    """Corners W (rows of n + 1) as curves walked by halves of the parameter: the inner corners' parameters, and which rows' steps are halves of
    halves. A quadratic curve's direction at its half is that of the line between its ends, so the turning chords say themselves
    which corner is the half; that gives the control point, and the control point every corner's parameter."""
    r, n = np.arange(len(W)), W.shape[1] - 1
    A, B = W[:, 0], W[:, -1]
    first = _dir(W[:, 1] - A)
    half = (np.abs(turned) < np.abs(_wrap(_dir(B - A) - first))[:, None]).sum(1).clip(1, n - 1)
    C = 2 * W[r, half] - (A + B) / 2
    u, v, X = 2 * (C - A), A - 2 * C + B, W[:, 1:-1] - A[:, None]
    area = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    t = (X[:, :, 0] * v[:, None, 1] - X[:, :, 1] * v[:, None, 0]) / np.where(area == 0, 1e-300, area)[:, None]
    T = np.c_[np.zeros(len(W), int), np.round(np.clip(t, 0, 1) * HALVED).astype(int), np.full(len(W), HALVED)]
    gap = np.diff(T, axis=1)
    return T[:, 1:-1] / HALVED, ((gap > 0) & (gap & (gap - 1) == 0) & (T[:, :-1] % np.maximum(gap, 1) == 0)).all(1)


def _off(W, t):
    """The control points of the quadratic curves through the rows' first and last corners that come nearest to the inner ones at the parameters t (a
    row each), and how far the worst corner stands off."""
    A, B, t = W[:, :1], W[:, -1:], t[:, :, None]
    b = 2 * t * (1 - t)
    rest = W[:, 1:-1] - (1 - t) ** 2 * A - t * t * B
    C = (b * rest).sum(1) / (b * b).sum(1)
    return C, np.linalg.norm(rest - b * C[:, None], axis=2).max(1)


def _round(Q, fit):
    """Whether all points lie on one circle."""
    c = Q.mean(0)
    A = np.c_[2 * (Q - c), np.ones(len(Q))]
    x = np.linalg.lstsq(A, ((Q - c) ** 2).sum(1), rcond=None)[0]
    return bool(np.abs(np.linalg.norm(Q - c - x[:2], axis=1) - np.sqrt(max(x[2] + x[:2] @ x[:2], 0.0))).max() <= fit)


def _curves(P, s):
    """The curves of three chords and more of a closed outline: [(first corner, chords, control point)], none over another's chords."""
    m, fit, found = len(P), 2 * SIGMAS * s, []
    at = lambda k, n: P[(k[:, None] + n) % m]
    d = _dir(np.roll(P, -1, axis=0) - P)
    k = np.arange(m)
    turned, even = np.zeros((m, 1)), np.ones(m, bool)           # (how far each chord has turned from the row's first; whether equal steps held so far)
    for n in range(2, min(STEPS, m - 2) + 1):
        w = _wrap(d[(k + n - 1) % m] - d[(k + n - 2) % m])
        turned = np.c_[turned, turned[:, -1] + w]
        go = (w != 0) & (np.sign(w) == np.sign(turned[:, 1])) & (np.abs(turned[:, -1]) < BEND) & (even | (n <= HALVED))
        k, turned, even = k[go], turned[go], even[go]
        if n < 3 or not len(k):
            continue
        W, t_even = at(k, np.arange(n + 1)), np.tile(np.arange(1, n) / n, (len(k), 1))
        even = even & (_off(W, t_even)[1] <= fit)
        ways = [(even, t_even)]
        if n <= HALVED:
            t, good = _halved(W, turned)
            ways.append((good & ~even, t))
        for good, t in ways:
            good = np.flatnonzero(good)
            if not len(good):
                continue
            C, far = _off(W[good], t[good])
            on = np.minimum(*(_off(at(k[good] + j, np.arange(n + 1)), t[good])[1] for j in (-1, 1)))
            keep = (far <= fit) & (on > FAR * fit)
            found += [(-n, float(far[z]), int(k[good[z]]), C[z]) for z in np.flatnonzero(keep)]
    used, out = np.zeros(m, bool), []
    for n, _, k, C in sorted(found, key=lambda r: r[:3]):       # (the longest first: a part of a curve is a curve too)
        own = (k + np.arange(-n)) % m
        if not used[own].any():
            used[own] = True
            out.append((k, -n, C))
    return sorted(out, key=lambda r: r[0])


def _smooth(u, v, s):
    """Whether a curve that ends along u runs on smoothly into one that begins along v (each from a control point to the joint or on from it):
    the angle between them is no more than the rounding can turn them. A control point carries 6.5 times a corner's variance."""
    angle = abs(float(_wrap(_dir(u) - _dir(v))))
    return angle <= SIGMAS * s * np.sqrt(6.5 * (1 / max(u @ u, 1e-300) + 1 / max(v @ v, 1e-300)))


def _one(A, B, before, after, most, high):
    """The control point of the curve over one chord, from A to B, that leaves both neighbours tangentially, or None. most, high: the furthest any one
    chord of the outline's proven curves turns, and stands off its curve (a program that lays corners keeps both under limits of its own)."""
    u, v = A - before, after - B
    M = np.c_[u, v]
    if abs(np.linalg.det(M)) < 1e-9 * np.linalg.norm(u) * np.linalg.norm(v):
        return None
    a, b = np.linalg.solve(M, B - A)
    C = A + a * u
    return C if a > 0 and b > 0 and abs(_wrap(_dir(v) - _dir(u))) <= most and np.linalg.norm(A - 2 * C + B) / 4 <= high else None


def _chords(P, k, n, C):
    """How far the furthest-turning chord of a read curve turns, and how far the one that stands furthest off it does so."""
    A, B = P[k], P[(k + n) % len(P)]
    X = P[(k + np.arange(n + 1)) % len(P)] - A
    u, v = 2 * (C - A), A - 2 * C + B
    t = (X[:, 0] * v[1] - X[:, 1] * v[0]) / (u[0] * v[1] - u[1] * v[0])     # (X = u t + v t t)
    return float(np.abs(_wrap(np.diff(_dir(u + 2 * t[:, None] * v)))).max()), float(np.linalg.norm(v) * (np.diff(t) ** 2).max() / 4)


def read(P, s):
    """The curves of a closed outline of corners P (every coordinate off by s, a standard deviation), [(first corner, chords, control point)] all the
    way round, and how many of them stand on one chord; None where a chord is no drawn curve's or a joint isn't smooth."""
    P = np.asarray(P, float)
    m = len(P)
    known = _curves(P, s) if m >= 8 else []
    if len(known) < 2:
        return None
    single = 0
    for gap in (2, 1):
        most, high = np.max([_chords(P, *c) for c in known], axis=0) * (1 + 1e-3)
        out = []
        for (k, n, C), (k2, _, C2) in zip(known, known[1:] + known[:1]):
            out.append((k, n, C))
            e = (k + n) % m
            if (k2 - e) % m != gap:
                continue
            # (two chords: the corner between lies at the parameter's half, as equal steps and halves both say; whether it runs on smoothly is asked below)
            Cg = 2 * P[(e + 1) % m] - (P[e] + P[k2]) / 2 if gap == 2 else _one(P[e], P[k2], C, C2, most, high)
            if Cg is None:
                return None
            out.append((e, gap, Cg))
            single += gap == 1
        known = out
    if sum(n for _, n, _ in known) != m:
        return None
    joints = zip(known, known[1:] + known[:1])
    return (known, single) if all(_smooth(P[(k + n) % m] - C, C2 - P[(k + n) % m], s) for (k, n, C), (_, _, C2) in joints) else None


def _spline(X):
    """One curve of degree two through a chain of quadratic curves X (first corner, control point, last corner each) that run on smoothly: its joints'
    parameters and its control points. Each curve's step is as much longer than the one before it as makes the speed
    run on as well; then the joints need no control points of their own."""
    h = [1.0]
    for (_, C, J), (_, C2, _) in zip(X[:-1], X[1:]):
        h.append(h[-1] * np.linalg.norm(C2 - J) / np.linalg.norm(J - C))
    x = np.r_[0.0, np.cumsum(h)]
    return x, np.array([X[0][0]] + [C for _, C, _ in X] + [X[-1][2]])


class DrawnCurve(ProfileCurve):
    """An open stretch of a drawn outline, over 0..1, that goes on past both ends as the drawing does. joints: where its curves meet."""

    def __init__(self, ring, i, j, tol, fine):
        """The curves i to j (not j itself) of ring, a closed chain of (first corner, control point, last corner)."""
        from scipy.spatial import cKDTree
        from scipy.interpolate import BSpline
        for e in range(1, len(ring) + 1):       # (as many curves past the ends as the saved surface reaches there)
            x, c = _spline([ring[z % len(ring)] for z in range(i - e, j + e)])
            self.joints = (x - x[e]) / (x[-1 - e] - x[e])
            if self.joints[0] <= -PAST and self.joints[-1] >= 1 + PAST:
                break
        self.spl = BSpline(np.r_[[self.joints[0]] * 2, self.joints, [self.joints[-1]] * 2], c.T, 2, axis=1)
        self.tol, self.closed, self.dim, self.drawn = tol, False, 2, True
        self.ts = np.linspace(0.0, 1.0, samples([ring[z % len(ring)] for z in range(i, j)], fine))
        self.S = self.at(self.ts)
        self.tree = cKDTree(self.S)


def samples(X, fine):
    """How many even steps along these curves keep a polyline within fine of them: a chord of a quadratic curve over a step h of its parameter stands
    off it by |A - 2 C + B| h h / 4 at most."""
    steps = [np.sqrt(np.linalg.norm(A - 2 * C + B) / (4 * fine)) for A, C, B in X]
    L = np.array([np.linalg.norm(B - A) for A, _, B in X])
    return int(np.clip(2 * np.ceil(max(np.array(steps) / L) * L.sum()), 200, 40000))


class DrawnLoop(ProfileCurve):
    """A drawn outline all the way round, over 0..1: two stretches of half the way each (a, b), the cuts between them at joints of the drawing."""

    def __init__(self, P, curves, tol, limit):
        from scipy.spatial import cKDTree
        m, fine = len(P), SAG * limit
        X = [(P[k], C, P[(k + n) % m]) for k, n, C in curves]
        q = len(X)
        length = np.array([np.linalg.norm(C - A) + np.linalg.norm(B - C) + np.linalg.norm(B - A) for A, C, B in X]) / 2
        at = np.r_[0.0, np.cumsum(length)] / length.sum()                       # (how far round each joint lies, nearly)
        # (the bend where a curve A, C, B begins is that of its half triangle over the first leg cubed; its end is its beginning walked backwards)
        bend = lambda A, C, B: abs(np.linalg.det([C - A, B - C])) / np.linalg.norm(C - A) ** 3 / 2
        bent = np.array([max(bend(*X[z]), bend(*X[z - 1][::-1])) for z in range(q)])
        i, j = np.triu_indices(q, 1)
        uneven = np.abs(at[j] - at[i] - 0.5)
        best = np.lexsort((np.maximum(bent[i], bent[j]), np.round(uneven, 3)))[0]     # (halves as equal as can be, cut where the wall bends least)
        i, j = int(i[best]), int(j[best])
        self.a, self.b = DrawnCurve(X, i, j, tol, fine), DrawnCurve(X, j, i + q, tol, fine)
        self.tol, self.closed, self.dim, self.drawn = tol, True, 2, True
        self.ts = np.linspace(0.0, 1.0, 2 * max(len(self.a.ts), len(self.b.ts)), endpoint=False)
        self.S = self.at(self.ts)
        self.tree = cKDTree(self.S)

    def at(self, t):
        t = np.mod(np.asarray(t, float), 1.0).reshape(-1)
        return np.where((t < 0.5)[:, None], self.a.at(np.minimum(2 * t, 1.0)), self.b.at(np.maximum(2 * t - 1.0, 0.0)))


def loop(P, s, tol, limit, between=None):
    """The closed outline P as it was drawn (a DrawnLoop), how many curves it has and how many of them stand on one chord alone; None where
    it isn't read whole, or a corner stands further off the curve than limit. between: the wall's other corners, which the reading doesn't use. A
    mesher lays them where the wall is cut at a slant, between the outline's own, so they are a witness of their own: on a curved wall they
    lie on the curve, to the drawing program's tolerance, on one of flat strips on the chords."""
    got = read(P, s)
    if got is None:
        return None
    curve = DrawnLoop(np.asarray(P, float), got[0], tol, limit)
    if float(curve.nearest(P)[0].max()) > limit:
        return None
    if between is not None and len(between):
        from scipy.spatial import cKDTree
        from .sweep import _on_polyline
        S = (P[:, None] + (np.arange(16) / 16)[None, :, None] * (np.roll(P, -1, axis=0) - P)[:, None]).reshape(-1, 2)
        flat = _on_polyline(cKDTree(S), S, np.arange(len(S)) / len(S), between, True)[0]
        bent = curve.nearest(between)[0]
        if (flat ** 2).sum() < (bent ** 2).sum():
            return None
    return curve, len(got[0]), got[1]


def _ring(P, joined):
    """The outline points P in order round one closed outline, where every point is joined (pairs of rows) to exactly two others and all hang together; else None."""
    if len(P) < 8 or len(joined) != len(P) or (np.bincount(joined.ravel(), minlength=len(P)) != 2).any():
        return None
    beside = [[] for _ in P]
    for a, b in joined.tolist():
        beside[a].append(b)
        beside[b].append(a)
    way = [0, beside[0][0]]
    while way[-1] != 0:
        a, b = beside[way[-1]]
        way.append(b if a == way[-2] else a)
    return np.array(way[:-1]) if len(way) == len(P) + 1 else None


def _needs(V, F, wall, faces):
    """The tolerance the engine's last check needs to pass this wall (fidelity._face_off_d4): how far the curve stands off the flat strip over it, less
    what the check allows a freeform face there, the sag it reads from the turn between the mesh's own normals. It lets a cylinder off all of its
    chords' sag, but not a freeform face, however right."""
    from .fidelity import _mesh_sag
    around = np.flatnonzero(np.isin(F, np.unique(F[faces])).any(axis=1))         # (the wall and all that touches it: what the normals are read from)
    vid, f = np.unique(F[around], return_inverse=True)
    f, X = f.reshape(-1, 3), V[vid]
    N = np.cross(X[f[:, 1]] - X[f[:, 0]], X[f[:, 2]] - X[f[:, 0]])
    size = np.maximum(np.linalg.norm(N, axis=1), 1e-300)
    order = np.argsort(f.ravel(), kind="stable")
    many = np.bincount(f.ravel(), minlength=len(vid))
    at = np.full((len(vid), int(many.max())), -1)                                # (each corner's triangles, -1 where it has no more)
    at[np.arange(at.shape[1]) < many[:, None]] = order // 3
    allowed = _mesh_sag(X, f, at, N / size[:, None], size / 2)[np.searchsorted(around, faces)]
    s = np.sort(wall.foot(V[F[faces]].reshape(-1, 3))[0].reshape(-1, 3) % 1.0, axis=1)
    lo, hi = s[:, 0], s[:, 2]
    past = hi - lo > 0.5                        # (a strip over the place where the outline's parameter starts again)
    if past.any():
        t = np.sort(np.where(s[past] < 0.5, s[past] + 1.0, s[past]), axis=1)
        lo[past], hi[past] = t[:, 0], t[:, 2]
    X = wall.curve.at((lo[:, None] + (hi - lo)[:, None] * np.linspace(0, 1, 17)).ravel()).reshape(-1, 17, 2)
    E = X[:, -1] - X[:, 0]
    off = X - X[:, :1]
    high = np.abs(off[:, :, 0] * E[:, 1:] - off[:, :, 1] * E[:, :1]).max(axis=1) / np.maximum(np.linalg.norm(E, axis=1), 1e-300)
    return float((high - allowed).max())


def _closed_walls(F, nb, stands):
    """The connected pieces of the triangles marked in stands that can go round a closed outline, one array of triangles each. A piece without a hole
    has one corner and one triangle more than edges, a wall that closes on itself no such surplus: counted for all pieces at once."""
    from scipy import sparse
    from scipy.sparse.csgraph import connected_components
    f = np.flatnonzero(stands)
    if len(f) < 16:                             # (an outline of eight points, two triangles a chord)
        return []
    at = np.full(len(F) + 1, -1)
    at[f] = np.arange(len(f))
    beside = at[nb[f]]                          # (row -1, the last one, for no neighbour)
    r, c = np.nonzero(beside >= 0)
    n, part = connected_components(sparse.coo_matrix((np.ones(len(r), np.int8), (r, beside[r, c])), shape=(len(f),) * 2), directed=False)
    faces, inner = np.bincount(part, minlength=n), np.bincount(part[r], minlength=n)
    corners = np.bincount(np.unique(part[:, None] * (int(F.max()) + 1) + F[f]) // (int(F.max()) + 1), minlength=n)
    good = (faces >= 16) & (corners - (3 * faces - inner / 2) + faces <= 0)
    order = np.argsort(part, kind="stable")
    ends = np.cumsum(faces)
    return [f[order[ends[g] - faces[g]:ends[g]]] for g in np.flatnonzero(good)]


def _one_point(Q, near):
    """Which of the points Q (seen along the wall's direction) are one point of the outline, no further apart than near: how many there are, and each one's
    number. A finely meshed wall has a corner in every row of triangles over the same point, so comparing them all with each other grows with the square
    of the rows, in memory too (623 MB at 400 rows of 400). They are gathered in cells half as wide first, and only the cells compared."""
    from scipy import sparse
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    c = np.floor((Q - Q.min(axis=0)) / (0.5 * near)).astype(np.int64)
    _, first, cell = np.unique(c[:, 0] * (int(c[:, 1].max()) + 1) + c[:, 1], return_index=True, return_inverse=True)
    pairs = cKDTree(Q[first]).query_pairs(near, output_type="ndarray")
    n, node = connected_components(sparse.coo_matrix((np.ones(len(pairs), np.int8), pairs.T), shape=(len(first),) * 2), directed=False)
    return n, node[cell.ravel()]


def _read_walls(seg, dirs, bigflat, along, fit_tol, curve_tol):
    """The closed walls standing along one of the directions whose outline is read: [(their triangles, the drawn wall all the way round, how many curves, how
    many of them stand on one chord, corners of the outline, the tolerance the last check needs)]. It asks the mesh alone, no surface found so far.

    The outline is walked on the mesh: its points are the wall's corners seen along the direction, two of them neighbours where an edge of
    the mesh joins them. Only corners that state it to the file's rounding count: those over another corner of the wall with an edge between, and
    those on no other face than a large flat one. The rest lie where the wall is cut by a curved face, and only witness (loop)."""
    from .sweep import Motion, SweptSurface
    V, F, nb, s, out = seg.V, seg.F, seg.nb, seg.precision.floor() / 3, []
    others, taken = np.bincount(F[~bigflat].reshape(-1), minlength=len(V)), np.zeros(len(F), bool)
    for d in dirs:
        for faces in _closed_walls(F, nb, (np.abs(seg.fn @ d) < along) & ~taken & ~seg.tiny):
            mot, vid = Motion("extrusion", V[F[faces]].mean((0, 1)), d), np.unique(F[faces])
            Q = np.asarray(mot.to_profile(V[vid])[0], float)[:, :2]
            if _round(Q, 2 * SIGMAS * s):
                continue                        # (a round hole or pin, the commonest of all: no more need be asked)
            n, node = _one_point(Q, 8 * SIGMAS * s)
            own = np.searchsorted(vid, F[faces])
            E = np.vstack([own[:, [0, 1]], own[:, [1, 2]], own[:, [2, 0]]])
            same = node[E[:, 0]] == node[E[:, 1]]
            stated = others[vid] <= np.bincount(own[~bigflat[faces]].ravel(), minlength=len(vid))
            stated[E[same].ravel()] = True
            point = np.bincount(node[stated], minlength=n) > 0
            row = np.cumsum(point) - 1
            P = np.stack([np.bincount(node, weights=np.where(stated, q, 0.0)) for q in Q.T], axis=1)[point] / np.bincount(node[stated], minlength=n)[point][:, None]
            J = np.sort(node[E[~same]], axis=1)
            order = _ring(P, np.unique(row[J[point[J].all(axis=1)]], axis=0))
            got = None if order is None else loop(P[order], s, curve_tol, fit_tol, Q[~point[node]])
            if got is None:
                continue
            h = (V[vid] - mot.a) @ d
            wall = SweptSurface(mot, got[0], (0.0, 1.0), (float(h.min()), float(h.max())), curve_tol)
            T = V[F[faces]]
            if max(np.abs(wall.distance(X.reshape(-1, 3))).max() for X in (T, (T + np.roll(T, -1, axis=1)) / 2)) > seg.tol_mid:
                continue                        # (a chord further off the curve than a mesher leaves one)
            front = faces                       # (the thin triangles beside it whose corners lie on it are its own too)
            while len(front):
                front = np.setdiff1d(nb[front], np.r_[faces, -1])
                front = front[seg.tiny[front] & ~taken[front]]
                front = front[np.abs(wall.distance(V[F[front]].reshape(-1, 3))).reshape(-1, 3).max(axis=1) <= fit_tol] if len(front) else front
                faces = np.r_[faces, front]
            taken[faces] = True
            out.append((faces, wall, got[1], got[2], len(P), _needs(V, F, wall, faces)))
    return out


def lay(seg, dirs, bigflat, along, fit_tol, curve_tol, taken, kept=None):
    """Before the sketch step's own patches: each closed wall whose outline is read (_read_walls) becomes two locked surfaces, the halves of the drawn curve pulled
    straight. Its triangles are marked in taken; the number of walls is returned. Its strips may belong to any surface found so far, flats
    too: a flat strip here is a chord. kept: the sketch step's memory for this mesh and these settings (EFF_SKETCH_KEPT), which asks the same several times."""
    from mms2c import route as _route
    from . import keptcheck
    from .cad import Region
    if getattr(seg, "precision", None) is None:
        return 0
    walls = was = None if kept is None else kept.get("drawn outlines")
    if walls is None or keptcheck.ON:
        walls = _read_walls(seg, dirs, bigflat, along, fit_tol, curve_tol)
        if was is not None:
            keptcheck.same("drawn outlines", [(w[0], w[2:]) for w in was], [(w[0], w[2:]) for w in walls])
        if kept is not None:
            kept["drawn outlines"] = walls
    n_made = 0
    # (the last check's tolerance is the body's own, before the accuracy of its corners tightened it)
    usual = (_route.current().case.reading("chords").data or {}).get("plain", seg.tol) if walls else 0.0
    for faces, wall, n, single, points, needs in walls:
        if needs > usual:
            seg.report.log(f"DRAWN outline: a closed wall of {len(faces)} triangles was read as {n} curves of degree two, but left as it was: its "
                           f"strips are so coarse that the last check would call the right wall poor ({needs:.3g} for {usual:.3g})")
            continue
        sense, half = seg.sense_of(wall, faces), wall.half_of(seg.V[seg.F[faces]].mean(axis=1))
        for prim, mine in zip(wall.halves(), (faces[half], faces[~half])):
            # (designed: a chord stands off its curve by the sag, so the build's rounds don't ask the face about the mesh; the last check does)
            prim.locked = prim.stated = prim.designed = True
            seg.label[mine] = len(seg.regions)
            seg.regions.append(Region(prim, mine, sense))
        taken[faces] = True
        n_made += 1
        seg.report.log(f"DRAWN outline: a closed wall of {len(faces)} triangles is the {n} curves of degree two its {points} corners were laid on, each "
                       f"running on smoothly into the next ({single} of them stand on one chord and are known by their neighbours)")
    return n_made


def _implicit(q, X):
    """A number that is nought on the simple surface q, and along any straight line a polynomial of degree two at most; None for a surface that has none."""
    if q.kind == "plane":
        return (X - q.origin) @ q.n
    if q.kind == "sphere":
        return ((X - q.c) ** 2).sum(-1) - q.r ** 2
    if q.kind not in ("cylinder", "cone"):
        return None
    rel = X - (q.a if q.kind == "cylinder" else q.apex)
    h = rel @ q.d
    rho = (rel * rel).sum(-1) - h * h
    return rho - q.r ** 2 if q.kind == "cylinder" else rho * np.cos(q.alpha) ** 2 - h * h * np.sin(q.alpha) ** 2


def rim(wall, other, P, fine):
    """The border between a drawn wall (one half of it) and a simple surface along the points P, laid where the two meet: every straight line of the
    wall meets the surface in a point that can be worked out. Returns the curve (a Geom_BSplineCurve from P's first point to its last) and how far it may stand
    off the two, or None where the wall has no such border there. On a plane it is the drawn curve itself; elsewhere pieces of degree three through as
    many points as keep it within fine."""
    from OCP.collections import Array1_double, Array1_gp_Pnt, Array1_int
    from OCP.Geom import Geom_BSplineCurve
    from OCP.gp import gp_Pnt

    d, curve = wall.motion.d, wall.curve
    s, t = wall.foot(P)
    if not (np.diff(s) > 0).all() and not (np.diff(s) < 0).all() or _implicit(other, P[:1]) is None:
        return None
    order = np.argsort(s)
    size = max(float(np.ptp(t)), float(np.linalg.norm(np.ptp(P, axis=0))))

    def meet(x):
        """The points where the wall's lines at the parameters x meet the surface, nearest the border's own points, and the curve's direction there."""
        X = wall.motion.from_profile(curve.at(x), np.interp(x, s[order], t[order]))
        a, b, c = (_implicit(other, X + k * size * d) for k in (-1, 0, 1))
        p, q = (a + c) / 2 - b, (c - a) / 2          # (p t t + q t + b, t in sizes)
        root = q * q - 4 * p * b
        if (root < 0).any() or (np.abs(q) < 1e-6 * np.abs([a, b, c]).max()).any():
            return None                             # (never meets there, or only grazes)
        X = X - (2 * b / (q + np.copysign(np.sqrt(root), q)))[:, None] * size * d
        slope = np.asarray(curve.spl.derivative()(x)).T
        along = slope[:, :1] * wall.motion.u + slope[:, 1:] * wall.motion.v
        n = other.normal(X)
        return X, along - ((n * along).sum(1) / (n @ d))[:, None] * d

    lo, hi = float(s.min()), float(s.max())
    joints = curve.joints[(curve.joints > lo + 1e-9) & (curve.joints < hi - 1e-9)]
    x, off = np.r_[lo, joints, hi], 0.0
    for _ in range(8):
        got, half = meet(x), meet((x[1:] + x[:-1]) / 2)
        if got is None or half is None:
            return None
        X, T, h = got[0], got[1], np.diff(x)[:, None]
        far = np.linalg.norm((X[1:] + X[:-1]) / 2 + h * (T[:-1] - T[1:]) / 8 - half[0], axis=1)
        off = float(far.max())
        if off <= fine:
            break
        x = np.sort(np.r_[x, ((x[1:] + x[:-1]) / 2)[far > fine]])
    if off > fine:
        return None
    h = np.diff(x)[:, None]
    poles = np.empty((2 * len(x), 3))
    poles[0], poles[-1] = X[0], X[-1]
    poles[1:-1:2], poles[2:-1:2] = X[:-1] + h * T[:-1] / 3, X[1:] - h * T[1:] / 3
    if s[0] > s[-1]:
        poles, x = poles[::-1], (lo + hi - x)[::-1]
    ends = max(float(np.linalg.norm(poles[0] - P[0])), float(np.linalg.norm(poles[-1] - P[-1])))
    A, K, M = Array1_gp_Pnt(1, len(poles)), Array1_double(1, len(x)), Array1_int(1, len(x))
    for i, p in enumerate(poles):
        A.SetValue(i + 1, gp_Pnt(*map(float, p)))
    for i, k in enumerate(x):
        K.SetValue(i + 1, float(k))
        M.SetValue(i + 1, 2 if 0 < i < len(x) - 1 else 4)
    return Geom_BSplineCurve(A, K, M, 3), off, ends
