"""Shapes with known answers for the tests.
Written by numpy, every corner on the design to an STL's 32 bits; nothing here is a test."""
import numpy as np

from mmm import cad, meshio
from mmm.pipeline import auto_tolerance


def shell(V, F):
    """(corners as 32-bit numbers, joined where they are the same; triangles)"""
    V = np.asarray(V, np.float32).astype(float)
    _, first, inv = np.unique(V, axis=0, return_index=True, return_inverse=True)
    F = inv.reshape(-1)[np.asarray(F)]
    ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    return meshio.Shell(V[first], F[ok].astype(np.int64)), ok


def segmenter(sh, report=None):
    tol = auto_tolerance(float(np.linalg.norm(sh.V.max(0) - sh.V.min(0))), "cad", 0.7)
    return cad.Segmenter(sh.V, sh.F, sh.topo, tol, *([report] if report is not None else []))


class Said(type(cad.NULL)):
    """A reporter that keeps what it is told."""
    def __init__(self):
        super().__init__()
        self.lines = []

    def log(self, m, *a, **k):
        self.lines.append(str(m))


def quarter(prof, part, n=100, a=40.0, b=30.0):
    """A quarter of an oval body: the profile (offset inwards of the oval < 0, height) carried round a quarter of an ellipse a x b,
    in n steps, closed by flats below and above and by the two cuts. part names each stretch of the profile; the closing flats are 90 to 93.
    Returns (shell, part of each triangle, step round of each triangle)."""
    import manifold3d as m3
    t = np.linspace(0, np.pi / 2, n + 1)
    C = np.c_[a * np.cos(t), b * np.sin(t)]
    N = np.c_[b * np.cos(t), a * np.sin(t)]
    N /= np.linalg.norm(N, axis=1)[:, None]
    m = n + 1
    V = np.vstack([np.c_[C + o * N, np.full(m, z)] for o, z in prof] + [[[0, 0, prof[0][1]], [0, 0, prof[-1][1]]]])
    F, what, col = [], [], []
    for i in range(len(prof) - 1):
        for j in range(n):
            F += [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1), (i * m + j, (i + 1) * m + j + 1, (i + 1) * m + j)]
            what += [part[i]] * 2
            col += [j] * 2
    low, high, last = len(prof) * m, len(prof) * m + 1, (len(prof) - 1) * m

    def flat(ids, ax, up, name):
        ids = np.asarray(ids)
        uv = V[ids][:, ax]
        if (np.roll(uv[:, 0], 1) * uv[:, 1] - uv[:, 0] * np.roll(uv[:, 1], 1)).sum() < 0:
            ids, uv = ids[::-1], uv[::-1]
        q = np.asarray(m3.triangulate([uv])).reshape(-1, 3)
        T = V[ids[q]]
        q = q if np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]).sum(0) @ np.asarray(up, float) > 0 else q[:, ::-1]
        F.extend(ids[q].tolist())
        what.extend([name] * len(q))
        col.extend([0] * len(q))
    flat([*range(m), low], [0, 1], (0, 0, -1), 90)
    flat([*range(last, last + m), high], [0, 1], (0, 0, 1), 91)
    flat([*(i * m for i in range(len(prof))), high, low], [0, 2], (0, -1, 0), 92)
    flat([*(i * m + n for i in range(len(prof))), high, low], [1, 2], (-1, 0, 0), 93)
    sh, ok = shell(V, F)
    return sh, np.asarray(what)[ok], np.asarray(col)[ok]


def ball(r, z, o=0.0, up=True, k=8):
    """The profile of a rounded edge of radius r: of a wall at offset o into the flat at height z above it (or, up=False, below)."""
    t = np.linspace(0, np.pi / 2, k + 1)
    p = [(o - r + r * np.cos(q), z - r + r * np.sin(q)) for q in t]
    return p if up else [(x, 2 * z - y) for x, y in p[::-1]]


def by_hand(seg, key, kind, locked=()):
    """The regions as the segmenter leaves them before a step: one for each value of key, its surface of the class kind[key] fitted by the
    segmenter's own fit; those in locked as our front end hands them over."""
    seg.label[:] = -1
    seg.regions = []
    for q in np.unique(key):
        f = np.nonzero(key == q)[0]
        P, N, ok, W = seg.region_points(f, True)
        prim = seg._robust_fit(kind(q), P[ok], N[ok], W[ok])
        if q in locked:
            prim.locked = True
        seg.label[f] = len(seg.regions)
        seg.regions.append(cad.Region(prim, f, seg.sense_of(prim, f)))
    return seg


def turned(rows, n, z0, z1):
    """A closed body turned about Z: rows of (radius, height) from below upwards, a radius one number or one for each of n places round,
    closed by flats at z0 and z1. Returns the shell."""
    a = np.arange(n) * 2.0 * np.pi / n
    V, F = [], []
    for r, z in rows:
        r = np.broadcast_to(np.asarray(r, float), n)
        V += np.c_[r * np.cos(a), r * np.sin(a), np.full(n, z)].tolist()
    j = np.arange(n)
    k = (j + 1) % n
    for i in range(len(rows) - 1):
        F += np.c_[i * n + j, i * n + k, (i + 1) * n + k].tolist() + np.c_[i * n + j, (i + 1) * n + k, (i + 1) * n + j].tolist()
    low, high, last = len(V), len(V) + 1, (len(rows) - 1) * n
    V += [[0, 0, z0], [0, 0, z1]]
    F += np.c_[k, j, np.full(n, low)].tolist() + np.c_[last + j, last + k, np.full(n, high)].tolist()
    return shell(V, F)[0]


def sound():
    """A sound small body: a knob of radius 12 on a foot, its top edge rounded at 3 in five bands, corners exact."""
    t = np.linspace(0, np.pi / 2, 6)
    return turned([(16.0, 0.0), (16.0, 4.0), (12.0, 4.0), (12.0, 10.0)] + [(9 + 3 * np.cos(q), 10 + 3 * np.sin(q)) for q in t[1:]], 36, 0.0, 13.0)


def state(seg):
    """All that a segmentation says: which triangle lies on which region, in which order, and each surface's own numbers."""
    of = lambda p: {k: (v.tobytes() if isinstance(v, np.ndarray) else v) for k, v in vars(p).items() if isinstance(v, (int, float, str, np.ndarray))}
    return seg.V.tobytes(), seg.F.tobytes(), seg.label.tobytes(), [(type(r.prim).__name__, np.asarray(r.faces).tobytes(), r.sense, of(r.prim)) for r in seg.regions]


def run(sh):
    """The whole segmentation of a shell, as the merged engine's second one asks for it."""
    seg = segmenter(sh, Said())
    seg.run()
    return seg


def write_stl(sh, path):
    """A binary STL of the shell."""
    T = sh.V[sh.F].astype(np.float32)
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    rec = np.zeros(len(T), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = n / np.maximum(np.linalg.norm(n, axis=1), 1e-30)[:, None], T
    with open(path, "wb") as f:
        f.write(b" " * 80 + np.uint32(len(T)).tobytes() + rec.tobytes())
    return str(path)


def merged_segmentation(path):
    """[(Segmenter, tolerance)] of each shell, as pipeline.convert makes them up to the build: our front end, then the segmentation
    from its surfaces."""
    from mms2c import booking, merged, route
    from mmm import pipeline as mp
    said, opts = Said(), mp.Options()
    bodies, _info, seeded = merged.front(path, opts, said)
    trays, _ = booking.taken()
    out = []
    for bi, body in enumerate(bodies):
        A = np.vstack([s.V for s in body])
        d = float(np.linalg.norm(A.max(0) - A.min(0)))
        tol = plain = mp.auto_tolerance(d, "cad", opts.quality)
        acc = opts.mesh_accuracy.get(id(body[0]))
        if acc is not None:
            tol = min(plain, max(mp.auto_tolerance(d, "tight", opts.quality), mp.ACCURACY_ROOM * acc))
        tray = booking.after_features(trays[bi] if trays is not None and bi < len(trays) else None, body, tol, plain, acc, f"body {bi + 1}")
        with route.working_from(tray):
            segs = seeded[bi](tol)[1] if bi in seeded else {id(s): run(s) for s in body}
        out += [(segs[id(s)], tol) for s in body]
    return out, said.lines


def circle(r, n, cx=0.0, cy=0.0):
    a = np.arange(n) * 2.0 * np.pi / n
    return np.c_[cx + r * np.cos(a), cy + r * np.sin(a)]


def ellipse(a, b, chords, t0=0.0, t1=2.0 * np.pi, cy=0.0):
    """Points of an ellipse from t0 to t1, both ends in, spaced so that every chord stands about as far off the curve (a mesher that holds
    one chord height)."""
    t = np.linspace(t0, t1, 8001)
    d1, d2 = np.c_[-a * np.sin(t), b * np.cos(t)], np.c_[-a * np.cos(t), -b * np.sin(t)]
    sp = np.linalg.norm(d1, axis=1)
    k = np.sqrt(np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / sp ** 3) * sp
    s = np.r_[0.0, np.cumsum(0.5 * (k[1:] + k[:-1]))]
    q = np.interp(np.linspace(0.0, s[-1], chords + 1), s, t)
    return np.c_[a * np.cos(q), cy + b * np.sin(q)]


def prism(outline, high, *holes):
    """The outline (anticlockwise) pushed up by high, with holes through it."""
    import manifold3d as m3
    rings = [np.asarray(outline).tolist()] + [np.asarray(h)[::-1].tolist() for h in holes]
    m = m3.Manifold.extrude(m3.CrossSection(rings, m3.FillRule.EvenOdd), high).to_mesh()
    return shell(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts))[0]


def oval_backed_plate(high, chords=36):
    """A plate 60 wide with straight front and sides, its back outline half an ellipse, a round hole through it. Returns the shell and a
    function that marks the curved wall's triangles in a segmentation of it."""
    out = np.r_[[[-30.0, 0.0], [30.0, 0.0]], ellipse(30.0, 18.0, chords, 0.0, np.pi, 15.0)]

    def wall(V, F, fn):
        c = V[F].mean(1)
        return (np.abs(fn[:, 2]) < 1e-6) & (c[:, 1] > 15.0) & (np.hypot(c[:, 0], c[:, 1] - 15.0) > 7.0)
    return prism(out, high, circle(6.0, 24, 0.0, 15.0)), wall


def rounded_plate(w=24.0, d=18.0, r=4.0, high=5.0, chords=6):
    """A sound low plate: four designed flats between round corners, a round hole."""
    q = np.linspace(0, np.pi / 2, chords + 1)
    out = [np.c_[cx + r * np.cos(q + a), cy + r * np.sin(q + a)] for cx, cy, a in
           ((w / 2 - r, d / 2 - r, 0.0), (-w / 2 + r, d / 2 - r, np.pi / 2), (-w / 2 + r, -d / 2 + r, np.pi), (w / 2 - r, -d / 2 + r, 1.5 * np.pi))]
    return prism(np.vstack(out), high, circle(3.0, 24))
