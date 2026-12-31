# Part of Mesh Mix-S2C, AGPL-3.0. New file 2026-12-29.
"""A thread read as a few numbers, and confirmed or refused by the mesh.

The finder (screws.py, threads.py) says which triangles are a thread and about how it moves. Here that becomes what a thread is
built from: axis, lead, starts, hand, taper, the profile of one start as straight lines and arcs, where it begins and ends, how far
round it goes and what stands at each end.

The corners do the work. A thread's mesh is a profile's corners carried along a helix, so unwound about the right motion all corners
of one helix fall on one spot of the plane (height along the axis within one lead, radius). So:
1. a rough motion, the finder's, or read from the normals alone: a surface that a motion carries along itself has every normal
   square to that motion, which is linear in the motion's six numbers (Pottmann and Wallner, Computational Line Geometry, 2001);
2. the lead at which the corners gather on the fewest spots; then axis, lead and taper by least squares, each spot free to lie
   where it likes (so nothing is assumed about the profile), the spots found again closer each round;
3. the spots joined in order are the profile. Spots on a line between their neighbours are dropped, runs on one circle become
   arcs, and a profile that repeats within the lead has that many starts;
4. the check: every corner against the thread as read, held to what the file can state plus the depth of the mesh's own chords.
   Then what a corner can't see: a surface that faces both to and from the axis is a wire wound round it (a spring), one that
   doesn't fill the lead or doesn't go round once has not shown that it repeats, and corners that gather better under plain
   turning are rings.

Heights are measured along `d` from `a`. The thread's point at turn angle U (radians) over the profile's point (s, r) is
    a + (s + lead U / 2 pi) d + (r + taper (height - zref)) (cos(hand U) x + sin(hand U) y).
"""
import math
from dataclasses import dataclass, field

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

TAU = 2 * math.pi
SPOTS = (0.04, 0.02, 0.01, 0.005)   # of the lead: corners this near each other are one spot; the smallest that still holds them together is used
ROUNDS_SPOTS = 5        # times the spots are found again, about the better motion
COMPACT = 2             # a spot is no wider than this many of its own nearness, else it is a chain of several
A_TURN = 6              # corners a helix has on each turn at least (of a thread that goes a third of the way round, cut in twenty steps)
THIN = 0.05             # of what a full place holds: a place with fewer corners joins no two spots (corners of a cut lie all along the profile)
LEADS = 6               # leads tried where only the normals say how it moves
ROUNDS = 6              # least-squares steps on one finding of the spots
MIN_SHARE = 0.2         # of the corners a usual spot holds: a spot with fewer is where something cuts the thread, not a helix of it
HARMONICS = 6           # of the phase: how sharply gathered corners are told from smeared ones
SCAN_CORNERS = 3000     # corners used to look for the lead (a cost bound)
SAMPLES = 40000         # points spread over the thread's triangles, for what corners can't say
MOST_STARTS = 12        # starts looked for
ARC_MIN = 5             # spots an arc needs: four spots of a crest with two equal chamfers always lie on one circle
ARC_SURE = 7            # spots on one circle are an arc however they are spaced (a mesh cut in even heights)
ARC_TURN = 65.0         # degrees: the most a rounding turns from one chord to the next
STEP_DEG = 5.0          # degrees: the steps in which a thread's way round is measured
CHORD_SHARE = 0.9       # of the mesh's chords are no longer than the chord the check allows for
ALONG = 10.0            # degrees: a triangle whose normal is this near square to the motion is carried along itself
CARRIED = 0.8           # of its area must be: corners on a regular grid gather under leads that aren't there, the surface between them doesn't
ON_SHARE = 0.97         # of the corners must lie on the thread as read
FILLS = 0.9             # of the lead must be covered by the surface
COMES_ROUND = 1.1       # turns one helix of it is followed for before any place is seen twice
ONCE = 0.5              # and at least, where the lead is less than the diameter: a flat helix held that long is no fillet, gear or twist
WIRE = 0.1              # of the area facing the wrong way: more is a wire, not a thread
WAVE_CORNERS = 8        # corners on each wave of a line of corners at least, or no wave can be told in them
WAVE_PARTS = 2          # and its parts: the wave itself and the one twice as fast, for one that isn't quite a sine
RIPPLED = 0.25          # of a ripple's swing: how well the middle of it is known, where the round is fitted through several such lines
WAVE_HOLDS = 0.9        # of a line's corners must lie on the wave
WAVE_LEFT = 0.1         # of the line's spread may be left when the wave is taken away
SLABS = range(25, 51)   # threads.scad's blocks a turn, its own range
WIDEN = 1.02            # and how much wider than its share each is


@dataclass
class Read:
    ok: bool = False            # the mesh confirms the thread as read
    why: str = ""               # one plain sentence, for a "no" and for a "yes" with a doubt
    a: np.ndarray = None        # a point of the axis, and
    d: np.ndarray = None        # its direction, x and y square to it: angle 0 is along x
    x: np.ndarray = None
    y: np.ndarray = None
    lead: float = 0.0           # rise in one turn
    hand: int = 1               # 1 right, -1 left
    starts: int = 1
    pitch: float = 0.0          # lead / starts
    taper: float = 0.0          # radius gained per unit of height (0: straight); radii below hold at zref
    zref: float = 0.0
    outside: bool = True        # material within (a bolt), else a nut
    nodes: list = field(default_factory=list)    # one start's profile, rising: (height s, radius r); the next start's first node, one pitch on, closes it
    pieces: list = field(default_factory=list)   # the same as pieces: ("line", p, q) or ("arc", p, q, centre, radius)
    crest: float = 0.0          # radius farthest from the material's side, and nearest
    root: float = 0.0
    z: tuple = (0.0, 0.0)       # heights where it begins and ends
    turns: float = 0.0
    round: list = field(default_factory=list)    # [] all the way round, else stretches of angle that are there (degrees from x towards y)
    ends: list = field(default_factory=list)     # for each end, [(what, numbers, share of the border)], the longest first
    tris: np.ndarray = None     # the triangles that are the thread's surface (end faces taken out)
    sure: dict = field(default_factory=dict)     # one standard error of axis (length), tilt (rad), lead, taper; the spots' own scatter
    off: dict = field(default_factory=dict)      # corners from the thread: median, p99, most; allowed; share of corners on it
    wrong: float = 0.0          # share of the surface that faces the other way
    by: str = "corners"         # what the profile was read from: the mesh's corners on their helices, or the finder's outline
    design: dict = field(default_factory=dict)   # a second opinion on the crest as designed, where the maker's rule shows (_designed)

    def as_place(self):
        """The dict and the node list of a straight thread, all its starts."""
        m = dict(a=self.a, d=self.d, x=self.x, y=self.y, lead=self.lead, hand=self.hand, starts=self.starts, z=self.z, crest=max(self.crest, self.root), root=min(self.crest, self.root))
        return m, [(s + j * self.pitch, r) for j in range(self.starts) for s, r in self.nodes]

    def as_thread(self, designed=False):
        """The keywords of threadplace.Thread(...): the profile with DXF bulges, radii held at height 0, square ends. designed: the
        crest's radius by the maker's rule where it shows (only the farthest nodes move, for only their size is known). An outside thread's
        end with a chamfer on it comes as threadplace's ("cone", radius, rise)."""
        out = []
        for p in self.pieces:
            (s, r), b = p[1], 0.0
            if p[0] == "arc":
                (s0, r0), (s1, r1), (cs, cr) = p[1], p[2], p[3]
                sweep = (math.atan2(r1 - cr, s1 - cs) - math.atan2(r0 - cr, s0 - cs) + math.pi) % TAU - math.pi
                b = -math.tan(sweep / 4)                                # (heights rising, an arc turning clockwise bulges outward)
            if designed and self.design and r > max(self.crest, self.root) - 1e-3 * self.pitch:
                r = self.design["crest"]
            out.append((s, r - self.taper * self.zref) + ((b,) if b else ()))
        z, cut = list(self.z), [None, None]
        for i, e in enumerate(self.ends):
            flat = [v["height"] for k, v, share in e if k == "flat"]
            cone = [v for k, v, share in e if k == "cone" and share > 0.3]
            if flat:
                z[i] = min(flat, default=z[i]) if i == 0 else max(flat, default=z[i])
            if cone and self.outside:
                t = math.tan(math.radians(cone[0]["half_angle"]))       # (radius gained per height going in from the end)
                cut[i] = ("cone", cone[0]["radius"] - abs(cone[0]["height"] - z[i]) * t, 1 / t)
        return dict(lead=self.lead, profile=out, z0=z[0], z1=z[1], end0=cut[0], end1=cut[1], starts=self.starts, hand=self.hand, taper=self.taper,
                    origin=tuple(map(float, self.a)), axis=tuple(map(float, self.d)), xdir=tuple(map(float, self.x)))

    def words(self):
        if self.a is None:
            return "no thread: " + self.why
        g = np.diff(np.array(self.nodes + [(self.nodes[0][0] + self.pitch, self.nodes[0][1])]), axis=0) if self.nodes else np.zeros((0, 2))
        return (f"{'thread' if self.ok else 'NO'}: lead {self.lead:.5f}, {self.starts} start(s), {'right' if self.hand > 0 else 'left'}, {'outside' if self.outside else 'inside'}, "
                f"d {2 * self.crest:.4f} / {2 * self.root:.4f}, taper {self.taper:.6f}, {len(self.nodes)} nodes, {sum(p[0] == 'arc' for p in self.pieces)} arcs, "
                f"flanks {[round(math.degrees(math.atan2(abs(h), abs(r))), 1) for h, r in g if abs(r) > 0.2 * abs(self.crest - self.root)]}, {self.turns:.2f} turns"
                + (f"; {self.why}" if self.why else ""))


def _square_to(d):
    x = np.cross(d, np.eye(3)[int(np.argmin(np.abs(d)))])
    x /= np.linalg.norm(x)
    return x, np.cross(d, x)


def _cyl(P, m):
    q = P - m["a"]
    u, v = q @ m["x"], q @ m["y"]
    return q @ m["d"], np.hypot(u, v), np.arctan2(v, u)


def _plane(P, m):
    """Points unwound: height within one lead, radius (at zref), height, angle."""
    z, r, th = _cyl(P, m)
    return np.mod(z - m["hand"] * m["lead"] * th / TAU, m["lead"]), r - m["k"] * (z - m["zref"]), z, th


def from_normals(C, N, A):
    """A rough motion from triangles' middles, normals and areas, or None: the motion every normal is square to, triangles that
    don't share it losing their weight round by round."""
    o = (C * A[:, None]).sum(0) / A.sum()
    X = C - o
    size = float(np.linalg.norm(X, axis=1).max())
    M = np.c_[np.cross(X / size, N), N]
    w = A.copy()
    m = None
    for _ in range(15):
        m = np.linalg.eigh((M * w[:, None]).T @ M)[1][:, 0]
        n = np.linalg.norm(m[:3])
        if n < 1e-6:
            return None                                                 # (a plain slide: an extrusion)
        m = m / n
        w = A / (1 + (np.abs(M @ m) / np.linalg.norm(np.cross(m[:3], X / size) + m[3:], axis=1) / 0.05) ** 2) ** 2
    d, b = m[:3], m[3:] * size
    x, y = _square_to(d)
    a, p = np.cross(d, b) + o, float(b @ d)
    # (the rise is the weakest of the six numbers, for crests and roots don't feel it: each flank triangle states one, the middle one by area)
    up = N @ d
    f = (np.abs(up) > 0.25) & (np.abs(up) < 0.97)
    if A[f].sum() > 0.05 * A.sum():
        each = -np.einsum("ij,ij->i", N[f], np.cross(d, C[f] - a)) / up[f]
        k = np.argsort(each)
        c = np.cumsum(A[f][k])
        p = float(each[k][np.searchsorted(c, c[-1] / 2)])
        # (the two halves of a bent quad err one each way: the mean of those near the middle one is nearer than any of them)
        w = A[f] * up[f] ** 2 * (np.abs(each - p) < 0.5 * abs(p))
        p = float((w * each).sum() / w.sum()) if w.sum() else p
    return dict(a=a, d=d, x=x, y=y, lead=abs(p) * TAU, hand=1 if p >= 0 else -1, k=0.0, zref=0.0)


def _sharpest(P, m, span, many, whole=False):
    """The `many` leads, within a share `span` of the motion's, at which the corners gather most sharply in phase (whole: the motion
    with the best of them)."""
    P = P[np.linspace(0, len(P) - 1, min(len(P), SCAN_CORNERS)).astype(int)]
    z, _, th = _cyl(P, m)
    z = z - z.mean()
    # (steps fine enough that a turn count's phase moves by a tenth of a turn's sixth harmonic between two of them)
    n = int(np.clip(2 * span * np.ptp(z) / m["lead"] * HARMONICS * 5, 41, 4001))
    L, s = m["lead"] * (1 + np.linspace(-span, span, n)), np.zeros(n)
    for i in range(0, n, 256):
        e = np.exp(1j * TAU * (z / L[i:i + 256, None] - m["hand"] * th / TAU))
        ek = np.ones_like(e)
        for _ in range(HARMONICS):
            ek = ek * e
            s[i:i + 256] += np.abs(ek.mean(1))
    peak = np.flatnonzero((s >= np.r_[-1, s[:-1]]) & (s >= np.r_[s[1:], -1]))
    best = L[peak[np.argsort(-s[peak])][:many]]
    return dict(m, lead=float(best[0])) if whole else [float(v) for v in best]


def _spots(s, r, lead, least, turns):
    """Which spot each corner is on, corners near each other sharing one, one lead wrapping onto the next: (each corner's spot, which
    spots are a helix of the thread, the share of the corners on those). A motion that is a little off smears the spots, and a small
    nearness then breaks them up; a large one joins two that are apart. So: the smallest that keeps nearly all corners on whole spots."""
    best = None
    for near in [max(q * lead, least) for q in SPOTS]:
        g = np.floor(np.c_[s, r - r.min()] / near).astype(np.int64)
        n = max(int(math.ceil(lead / near)), 1)
        g[:, 0] %= n
        cells, home, held = np.unique(g, axis=0, return_inverse=True, return_counts=True)
        home = home.ravel()
        full = np.flatnonzero(held >= THIN * np.sort(held)[::-1][:4].mean())
        both = np.r_[cells[full], cells[full] + [n, 0]]                 # (a second copy one lead on, to join across the seam)
        pairs = full[cKDTree(both).query_pairs(1.5, output_type="ndarray") % len(full)]
        k, lab = connected_components(coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(cells),) * 2), directed=False)
        spot = lab[home]
        first = np.zeros(k)
        first[spot] = s
        ds = np.mod(s - first[spot] + lead / 2, lead)                   # (widths, measured from one of its corners round the lead)
        tight = np.ones(k, bool)
        for v in (ds, r):
            lo, hi = np.full(k, np.inf), np.full(k, -np.inf)
            np.minimum.at(lo, spot, v)
            np.maximum.at(hi, spot, v)
            tight &= hi - lo <= COMPACT * near
        count = np.bincount(spot, minlength=k)
        big = count >= max(3, A_TURN * turns, MIN_SHARE * np.sort(count)[::-1][:4].mean())
        share = float((big & tight)[spot].mean())
        if best is None or share >= 0.95 * best[2]:
            best = (spot, big & tight if share > 0.5 else big, share)
    return best


def _solve(P, m, spot, taper):
    """One least-squares step of axis, lead and taper, each spot's place free: (motion, standard errors, scatter)."""
    s, rr, z, th = _plane(P, m)
    c = np.exp(1j * TAU * s / m["lead"])
    k = int(spot.max()) + 1
    mid = np.angle(np.bincount(spot, c.real, k) + 1j * np.bincount(spot, c.imag, k))[spot] / TAU * m["lead"]
    turn = np.round((s - mid) / m["lead"])                              # (which turn of its helix a corner is on)
    e = np.r_[s - turn * m["lead"], rr]
    h, L = m["hand"], m["lead"]
    _, r, _ = _cyl(P, m)
    ur, ut, zero, q = np.c_[np.cos(th), np.sin(th)], np.c_[-np.sin(th), np.cos(th)], np.zeros(len(P)), z - m["zref"]
    turned = (z - (s - turn * L)) / L                                   # (whole and part turns gone: what the lead is multiplied by)
    g = h * L / TAU / np.maximum(r, 1e-300)
    J = np.r_[np.c_[g * ut[:, 0], g * ut[:, 1], r * ur[:, 0] + g * q * ut[:, 0], r * ur[:, 1] + g * q * ut[:, 1], -turned, zero],
              np.c_[-ur[:, 0], -ur[:, 1], -q * ur[:, 0], -q * ur[:, 1], zero, -q]]
    idx = np.r_[spot, spot + k]
    w = np.ones(len(e))
    for _ in range(8):
        n = np.maximum(np.bincount(idx, w, 2 * k), 1e-300)
        Jc = J - np.stack([np.bincount(idx, w * J[:, i], 2 * k) / n for i in range(6)], 1)[idx]
        ec = e - (np.bincount(idx, w * e, 2 * k) / n)[idx]
        use = np.arange(6 if taper else 5)
        size = np.sqrt((w[:, None] * Jc[:, use] ** 2).sum(0)) + 1e-300
        x, *_ = np.linalg.lstsq(Jc[:, use] / size * np.sqrt(w)[:, None], -ec * np.sqrt(w), rcond=1e-10)
        x = x / size
        left = ec + Jc[:, use] @ x
        scale = 1.4826 * float(np.median(np.abs(left))) + 1e-15
        w = 1 / (1 + (left / (3 * scale)) ** 2) ** 2                    # (corners where something else cuts the thread lose their say)
    var = float((w * left ** 2).sum() / max(w.sum() - 2 * k - len(use), 1))
    se = np.sqrt(np.maximum(np.diag(np.linalg.pinv((Jc[:, use] * w[:, None]).T @ Jc[:, use])), 0) * var)
    x = np.r_[x, np.zeros(6 - len(x))]
    # (the axis turns about the thread's middle, zref, where its place is asked: tilt and place then hardly trade)
    d = m["d"] + x[2] * m["x"] + x[3] * m["y"]
    d /= np.linalg.norm(d)
    at = m["a"] + m["zref"] * m["d"] + x[0] * m["x"] + x[1] * m["y"]
    ex = m["x"] - (m["x"] @ d) * d
    ex /= np.linalg.norm(ex)
    new = dict(m, a=at - m["zref"] * d, d=d, x=ex, y=np.cross(d, ex), lead=m["lead"] + x[4], k=m["k"] + x[5])
    return new, dict(axis=float(np.hypot(*se[:2])), tilt=float(np.hypot(*se[2:4])), lead=float(se[4]), taper=float(se[5]) if taper else 0.0), scale


def _dist(s, r, pieces, period):
    """Distance in the profile's plane from points to a closed row of pieces, repeated every `period`."""
    best = np.full(len(s), np.inf)
    s = np.mod(s, period)
    reach = int(math.ceil(max(abs(v[0]) for p in pieces for v in p[1:3]) / period)) + 1
    for p in pieces:
        A, B = np.array(p[1]), np.array(p[2])
        D = B - A
        for c in range(-reach, reach + 1):
            Q = np.c_[s - c * period, r]
            t = np.clip((Q - A) @ D / max(D @ D, 1e-300), 0, 1)
            e = np.linalg.norm(Q - A - t[:, None] * D, axis=1)
            if p[0] == "arc":
                O = np.array(p[3])
                v = Q - O
                # (on the arc's side of its chord, seen from the centre, the arc itself is the nearest)
                mid = (A + B) / 2 - O
                half = math.atan2(np.linalg.norm(D) / 2, np.linalg.norm(mid))
                ang = np.abs(np.angle(np.exp(1j * (np.arctan2(v[:, 1], v[:, 0]) - math.atan2(mid[1], mid[0])))))
                ends = np.minimum(np.linalg.norm(Q - A, axis=1), np.linalg.norm(Q - B, axis=1))
                e = np.where(ang <= half, np.abs(np.linalg.norm(v, axis=1) - p[4]), ends)
            best = np.minimum(best, e)
    return best


def _in_order(N, tie):
    """Spots as one line round the lead: by height; where several share a height (a square thread's wall), the nearest first."""
    N = N[np.argsort(N[:, 0], kind="stable")]
    out, i = [], 0
    while i < len(N):
        j = i + 1
        while j < len(N) and N[j, 0] - N[j - 1, 0] <= tie:
            j += 1
        g = N[i:j]
        if j - i > 1:
            before = out[-1][1] if out else N[-1, 1]
            up = np.argsort(g[:, 1])
            g = g[up if abs(g[up[0], 1] - before) <= abs(g[up[-1], 1] - before) else up[::-1]]
        out += [tuple(v) for v in g]
        i = j
    return np.array(out)


def _circle(P):
    A = np.c_[2 * P, np.ones(len(P))]
    c = np.linalg.lstsq(A, (P * P).sum(1), rcond=None)[0]
    return c[:2], math.sqrt(max(c[2] + c[:2] @ c[:2], 0.0))


def _straightened(row, period, tol):
    """The profile's rows [spot, its arc or None] without the spots on the line between their neighbours, the least off first."""
    row = list(row)

    def off(i):
        if row[i][1] or row[i - 1][1]:
            return np.inf
        j = (i + 1) % len(row)
        (ax, ay), (bx, by), (qx, qy) = row[i - 1][0], row[j][0], row[i][0]
        ax, bx = ax - period * (i == 0), bx + period * (j == 0)
        dx, dy = bx - ax, by - ay
        t = min(max(((qx - ax) * dx + (qy - ay) * dy) / max(dx * dx + dy * dy, 1e-300), 0.0), 1.0)
        return math.hypot(qx - ax - t * dx, qy - ay - t * dy)

    while len(row) > 3:
        away = [off(i) for i in range(len(row))]
        i = int(np.argmin(away))
        if away[i] > tol:
            break
        row.pop(i)
    return row


def _pieces(N, period, tol, fine, sag):
    """The profile's spots (one period, in order) as few lines and arcs: (nodes, pieces). fine: how
    near one circle a rounding's spots lie; sag: the depth of the mesh's chords, for a rounding cut twice (a mesh laid in even heights
    over a polygon), whose spots stray from the circle by that much, and by no more than a hundredth of its own depth."""
    # (a mesh can cut the chords of a rounding once more: such spots stand exactly on them, and go first)
    N = np.array([q for q, _ in _straightened([[q, None] for q in N], period, fine)])
    n = len(N)
    at = lambda i: N[i % n] + [period * (i // n), 0.0]
    seg = np.array([at(i + 1) - at(i) for i in range(n)])
    ang = np.degrees(np.arctan2(seg[:, 1], seg[:, 0]))
    turn = np.array([(ang[i] - ang[i - 1] + 180) % 360 - 180 for i in range(n)])     # at spot i
    taken, arcs = np.zeros(n, bool), {}
    for size in range(n, ARC_MIN - 2, -1):                              # (size pieces, size + 1 spots; the longest run on one circle first)
        for i in range(n):
            idx = [(i + j) % n for j in range(size)]
            inner = turn[idx[1:]]
            if taken[idx].any() or not ((inner > 0).all() or (inner < 0).all()) or np.abs(inner).max() > ARC_TURN:
                continue
            P = np.array([at(i + j) for j in range(size + 1)])
            o, r = _circle(P)
            chord = np.linalg.norm(np.diff(P, axis=0), axis=1)
            # (a rounding is cut in even steps, only its first and last may be shorter; a chamfered crest isn't. And it must
            # bend: spots along a straight flank lie on a huge circle too)
            even = chord[1:-1] if size > 3 else chord
            many = size + 1 >= ARC_SURE and chord.max() <= 3 * np.median(chord)
            D, q = P[-1] - P[0], P - P[0]
            deep = np.abs(D[0] * q[:, 1] - D[1] * q[:, 0]).max() / max(np.linalg.norm(D), 1e-300)
            if deep > 4 * tol and np.abs(np.linalg.norm(P - o, axis=1) - r).max() <= (max(fine, min(sag, 0.01 * deep)) if many else fine) and (many or np.ptp(even) <= max(4 * fine, 0.1 * even.max()) and chord.max() <= even.max() + 4 * fine):
                taken[idx] = True
                arcs[i] = (size, tuple(map(float, o)), float(r))
    row, i = [], next(iter(arcs), 0)                                    # (the profile from the start of an arc, if it has one)
    end = i + n
    while i < end:
        size, o, r = arcs.get(i % n, (1, None, None))
        row.append([at(i), None if o is None else ((o[0] + period * (i // n), o[1]), r)])
        i += size
    row = _straightened(row, period, tol)
    nodes = [tuple(map(float, q)) for q, _ in row]
    ends = nodes[1:] + [(nodes[0][0] + period, nodes[0][1])]
    return nodes, [("line", A, B) if c is None else ("arc", A, B, c[0], c[1]) for (_, c), A, B in zip(row, nodes, ends)]


def _ripple(z, r, th, m):
    """How far a line of corners rises and falls about its middle radius where that is one regular wave along the helix, else 0; and that middle radius.
    A modeller lays a rounding round a helix as a spline, and it can swing about the true round between the points it was fitted through: two screws
    had crests that rose and fell so, each corner within 0.0002 of the wave. It is the surface's own shape,
    not the mesh's: the round it swings about is what was drawn. Scatter, a dent or a cut is no such wave."""
    if len(r) < 2 * WAVE_CORNERS:
        return 0.0, float(np.median(r))
    k = np.round(z / m["lead"] - m["hand"] * th / TAU)                   # (the angle run on along the helix)
    U = m["hand"] * th + TAU * k
    turns = float(np.ptp(U)) / TAU
    if turns < 1:
        return 0.0, float(np.median(r))
    # (waves a turn, from one in the whole stretch to one in WAVE_CORNERS corners, close enough together that none falls between two of them)
    w = np.arange(max(2 / turns, 0.5), len(r) / turns / WAVE_CORNERS, 1 / turns / 8)
    e = r - r.mean()
    if not len(w) or not e.any():
        return 0.0, float(np.median(r))
    power = np.array([np.abs((e * np.exp(-1j * f * U)).sum()) for f in w])
    f = float(w[int(power.argmax())])
    for step in (1 / turns / 16, 1 / turns / 64, 1 / turns / 256):
        near = f + step * np.arange(-4, 5)
        f = float(near[int(np.argmax([np.abs((e * np.exp(-1j * v * U)).sum()) for v in near]))])
    A = np.stack([np.ones(len(U))] + [g(h * f * U) for h in range(1, WAVE_PARTS + 1) for g in (np.cos, np.sin)], 1)
    on = np.ones(len(r), bool)
    for _ in range(4):                                                  # (a few corners where something cuts the end stand off it, and count as off)
        x = np.linalg.lstsq(A[on], r[on], rcond=None)[0]
        left = np.abs(r - A @ x)
        on = left <= max(4 * 1.4826 * float(np.median(left)), 1e-12)
    if on.mean() < WAVE_HOLDS or (r - A @ x)[on].std() > WAVE_LEFT * r[on].std():
        return 0.0, float(np.median(r))
    return float(np.ptp(A @ x)) / 2, float(x[0])


def _starts(N, lead, tol):
    """How many times the profile repeats within the lead, and one repeat of it (each spot the middle of its copies)."""
    for n in range(min(MOST_STARTS, len(N) // 2), 1, -1):
        if len(N) % n:
            continue
        p = lead / n
        gap = np.abs(N[:, None, :] - (N[None, :, :] + [p, 0]))
        gap[..., 0] = np.abs((gap[..., 0] + lead / 2) % lead - lead / 2)
        to = np.hypot(gap[..., 0], gap[..., 1])
        if (to.min(0) <= tol).all() and len(set(to.argmin(0))) == len(N):
            one = N[:len(N) // n]
            copies = np.stack([N[i * len(one):(i + 1) * len(one)] - [i * p, 0] for i in range(n)])
            if np.abs(copies - copies[0]).max() <= 2 * tol:
                return n, copies.mean(0)
    return 1, N


def _designed(P, m, crest, tol, limit):
    """A second opinion on the designed crest, where the mesh shows how its maker lays corners: {} or dict(by, steps, crest).
    threads.scad: the crest's corners stand in pairs, each block's end a fiftieth of a step past the next one's beginning, all of them
    outside the design by a known share. Others: corners in n even steps whose circle, taken in by one step's share (a circle drawn
    round, not in), has a diameter of three figures or fewer, which the corners' own circle has not."""
    _, r, z, th = _plane(P, m)
    top = np.abs(r - crest) <= tol
    t, far = th[top], float(np.quantile(r[top], 0.9)) if top.any() else crest
    for n in SLABS:
        if len(t) < 2 * n:
            break
        f = np.sort(np.mod(t * n / TAU, 1.0))
        gaps = np.diff(np.r_[f, f[0] + 1])
        i = int(np.argmax(gaps))
        f = np.mod(f - f[(i + 1) % len(f)], 1.0)                        # (cut open at the widest gap)
        lo, hi = np.percentile(f, [10, 90])
        if gaps[i] > 0.9 and abs((hi - lo) - (WIDEN - 1)) < 0.2 * (WIDEN - 1):
            return dict(by="threads.scad", steps=n, crest=float(far / math.sqrt(1 + (WIDEN * math.pi / n) ** 2)))
    round_ = lambda d: abs(d - float(f"{d:.3g}")) <= 2 * limit
    for n in range(12, 201) if len(t) >= 12 and not round_(2 * far) else ():
        if abs(np.exp(1j * n * t).mean()) > 0.999 and round_(2 * far * math.cos(math.pi / n)):
            return dict(by="a circle drawn round", steps=n, crest=float(far * math.cos(math.pi / n)))
    return {}


def _ends(V, F, tris, m, z, tol):
    """What meets the thread at each end: [(what, numbers, share of the border's length)] for the low and the high end."""
    inside = np.zeros(len(F), bool)
    inside[tris] = True
    e = np.sort(F[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1)
    key = e[:, 0].astype(np.int64) * (int(F.max()) + 1) + e[:, 1]
    own = np.repeat(np.arange(len(F)), 3)
    o = np.argsort(key, kind="stable")
    same = np.flatnonzero(key[o][1:] == key[o][:-1])
    i, j = own[o][same], own[o][same + 1]
    pick = inside[i] != inside[j]
    out = np.where(inside[i], j, i)[pick]
    E = V[e[o][same][pick]]
    long = np.linalg.norm(E[:, 1] - E[:, 0], axis=1)
    h = _cyl(E.mean(1), m)[0]
    T = V[F[out]]
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-300)[:, None]
    zc, rc, th = _cyl(T.mean(1), m)
    up = n @ m["d"]
    rad = np.einsum("ij,ij->i", n, np.outer(np.cos(th), m["x"]) + np.outer(np.sin(th), m["y"]))
    zv, rv, _ = (w.reshape(-1, 3) for w in _cyl(T.reshape(-1, 3), m))
    result = []
    for side in (0, 1):
        near = np.abs(h - z[side]) < np.abs(h - z[1 - side])
        got = {}
        for q in np.flatnonzero(near):
            if abs(up[q]) > math.cos(math.radians(0.5)):
                k = ("flat", round(float(zc[q]) / max(tol, 1e-12) / 4))
                v = dict(height=float(zc[q]))
            elif abs(rad[q]) > math.cos(math.radians(8)) and abs(up[q]) < math.sin(math.radians(0.5)):
                k = ("cylinder", round(float(rv[q].max()) / max(tol, 1e-12) / 4))
                v = dict(radius=float(rv[q].max()))
            elif math.hypot(up[q], rad[q]) > math.cos(math.radians(8)):
                k = ("cone", round(math.degrees(math.asin(np.clip(abs(up[q]), 0, 1))) / 5))
                c = int(np.argmax(rv[q]))                               # (a corner of it: its middle stands inside the cone)
                v = dict(half_angle=float(math.degrees(math.asin(np.clip(abs(up[q]), 0, 1)))), height=float(zv[q, c]), radius=float(rv[q, c]))
            else:
                k, v = ("other", 0), {}
            got.setdefault(k, [0.0, v])[0] += long[q]
        total = sum(g[0] for g in got.values()) or 1.0
        result.append([(k[0], v, round(float(g / total), 3)) for k, (g, v) in sorted(got.items(), key=lambda t: -t[1][0])[:4]])
    return result


class _Lost(Exception):
    pass


def _settle(Q, m, limit, rounds):
    """The motion fitted to its corners until it rests, a taper let in if it earns it: (motion, standard errors, scatter, share of
    the corners on whole spots)."""
    tapered, share = bool(m["k"]), 0.0
    for turn in range(rounds):
        for _ in range(ROUNDS):
            s, r, z, _ = _plane(Q, m)
            spot, big, share = _spots(s, r, m["lead"], 2 * limit, max(np.ptp(z) / m["lead"], 1.0))
            use = big[spot]
            if use.sum() < 12 or big.sum() < 2:
                raise _Lost("its corners gather on no helix")
            lab, before = np.cumsum(big) - 1, m["lead"]
            m, se, scatter = _solve(Q[use], m, lab[spot[use]], tapered)
            if not 0.2 < m["lead"] / before < 5:
                raise _Lost("no motion holds its corners")
            if abs(m["lead"] - before) < 1e-9 * before:
                break
        if not tapered and turn < 2:
            # (is there a taper? only if, let free, it moves the radius by more than the file can state and than its own doubt)
            t, st, _ = _solve(Q[use], m, lab[spot[use]], True)
            tapered = abs(t["k"]) * np.ptp(z) > 2 * max(limit, scatter) and abs(t["k"]) > 10 * st["taper"]
    return m, se, scatter, share


def _guesses(Q, m, limit):
    """Motions worth fitting, from the rough one of the normals: the leads at which the corners gather most, each straight and with
    the taper the outermost corners show."""
    z, r, _ = _cyl(Q, m)
    at = np.linspace(z.min(), z.max(), 11)
    top = np.array([[(a + b) / 2, r[(z >= a) & (z <= b)].max()] for a, b in zip(at[:-1], at[1:]) if ((z >= a) & (z <= b)).any()])
    k = float(np.polyfit(top[:, 0], top[:, 1], 1)[0]) if len(top) > 2 else 0.0
    leads = _sharpest(Q, m, 0.35, LEADS)
    return [_sharpest(Q, m, 0.05, 1, True)] + [_sharpest(Q, dict(m, lead=L), 0.01, 1, True) for L in leads] + [dict(m, lead=L, k=k) for L in leads[:3] if abs(k) * np.ptp(z) > 4 * limit]


def _rings(P, m, limit):
    """In words, if the corners stand on level circles: rings carried by no screw."""
    z, r, _ = _cyl(P, m)
    size = float(np.ptp(z)) * 2
    spot, big, share = _spots(z - z.min(), r, size, 2 * limit, 2.0)
    return "its corners stand on level circles: rings, not a thread" if big.sum() >= 4 and share > 0.9 else ""


def _frame(start):
    d = np.asarray(start["d"], float) / np.linalg.norm(start["d"])
    x, y = _square_to(d)
    return dict(a=np.asarray(start["a"], float), d=d, x=x, y=y, lead=float(start["lead"]), hand=1 if start["hand"] > 0 else -1, k=float(start.get("k", 0.0)), zref=0.0)


def read(V, F, tris=None, start=None, limit=None):
    """The thread among triangles `tris` (all, unless given) of the mesh V, F as numbers: a Read. start: a rough motion
    dict(a, d, lead, hand, k=0), else it is read from the normals; with `helical`, the finder's threads.Helical, its profile stands
    in where the mesh's corners lie on no helices (a remeshed file). limit: how near the file can state a corner (length), else four
    times its number format's spacing, as the engine's own limit is."""
    V, F = np.asarray(V, float), np.asarray(F, np.int64)
    tris = np.arange(len(F)) if tris is None else np.unique(np.asarray(tris, np.int64))
    if len(tris) < 12:
        return Read(why="too few triangles")
    if limit is None:
        limit = 4 * math.sqrt(3) * float(np.spacing(np.float32(np.abs(V[F[tris]]).max())))
    if start is None:
        starts = _found(V, F, tris, limit)
        if isinstance(starts, str):
            return Read(why=starts)
        got, m = _once(V, F, tris, starts[0], limit)
        for s in starts[1:]:
            if got.ok or got.wrong > WIRE:
                break
            g, t = _once(V, F, tris, s, limit)
            if g.ok or g.off.get("share", 0.0) > got.off.get("share", 0.0):
                got, m = g, t
    else:
        got, m = _once(V, F, tris, start, limit)
    if got.ok:
        return got
    tries = [got]
    if m is not None and got.wrong <= WIRE:
        # (the triangles in hand can be a part of the thread only, where the finder's motion was a little off: with the right one,
        # those beside them that the motion carries along themselves are taken in, then only those that lie on the thread as read)
        more = _grown(V, F, tris, m)
        for _ in range(2):
            if len(more) < 12 or np.array_equal(more, tris):
                break
            g, t = _once(V, F, more, dict(m), limit)
            tries.append(g)
            if g.ok or not g.nodes:
                break
            s, r, _, _ = _plane(V[F[more]].reshape(-1, 3), t)
            more = more[(_dist(s, r, g.pieces, g.pitch).reshape(-1, 3) <= g.off["allowed"]).all(1)]
    if start is not None and start.get("helical") is not None and got.wrong <= WIRE and not any(g.ok for g in tries):
        tries.append(_once(V, F, tris, start, limit, start["helical"])[0])
    return max(tries, key=lambda g: (g.ok, g.off.get("share", 0.0)))


def _found(V, F, tris, limit):
    """Rough motions of these triangles, from their normals and corners alone, the likeliest first; or in words why there is none."""
    T = V[F[tris]]
    N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    A = np.linalg.norm(N, axis=1)
    T, N, A = T[A > 0], N[A > 0] / A[A > 0, None], A[A > 0] / 2
    m = from_normals(T.mean(1), N, A)
    if m is None:
        return "it only slides along a line, it doesn't turn"
    P = V[np.unique(F[tris])]
    z = _cyl(P, m)[0]
    if not 1e-3 * np.ptp(z) < m["lead"] < 1e3 * np.ptp(z):
        return "it turns without rising: rings, not a thread"
    m["zref"] = float((z.min() + z.max()) / 2)
    inner = (z > z.min() + limit) & (z < z.max() - limit)
    Q = P[inner] if inner.sum() >= 24 else P
    tries = []
    for c in _guesses(Q, m, limit):
        try:
            t, _, _, share = _settle(Q, c, limit, 1)
        except _Lost:
            continue
        if not any(abs(t["lead"] - o["lead"]) < 1e-4 * o["lead"] and o["k"] == t["k"] for _, o in tries):
            tries.append((share * float(A[_carried(T.mean(1), N, t)].sum() / A.sum()), t))
    if not tries:
        return _rings(P, m, limit) or "its corners gather on no helix"
    return [t for _, t in sorted(tries, key=lambda t: -t[0])[:3]]


def read_found(mesh, thread, facets, limit=None):
    """read() for what threads.find gives: the features.Mesh, the threads.Helical and its facets."""
    tris = np.concatenate([mesh.ftris[f] for f in facets])
    return read(mesh.pts, mesh.tris, tris, dict(a=thread.a, d=thread.d, lead=thread.lead, hand=thread.pitch, k=thread.k, helical=thread), limit)


def _carried(C, n, m):
    """Which triangles (middles, normals of any length) the motion carries along themselves."""
    _, _, th = _cyl(C, m)
    p = m["lead"] / TAU
    v = m["hand"] * np.cross(m["d"], C - m["a"]) + p * m["d"] + m["k"] * p * (np.cos(th)[:, None] * m["x"] + np.sin(th)[:, None] * m["y"])
    return np.abs(np.einsum("ij,ij->i", n, v)) <= math.sin(math.radians(ALONG)) * np.linalg.norm(n, axis=1) * np.linalg.norm(v, axis=1)


def _grown(V, F, tris, m):
    """The triangles reached from `tris` across edges that the motion carries along themselves, within the thread's own depth."""
    T = V[F]
    C = T.mean(1)
    carried = _carried(C, np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), m)
    r = _plane(V[np.unique(F[tris])], m)[1]
    rc = _plane(C, m)[1]
    deep = max(float(np.ptp(r)), 0.1 * m["lead"])
    carried &= (rc > r.min() - deep) & (rc < r.max() + deep)
    carried[tris] = True
    e = np.sort(F[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1)
    key = e[:, 0] * (int(F.max()) + 1) + e[:, 1]
    own = np.repeat(np.arange(len(F)), 3)
    o = np.argsort(key, kind="stable")
    same = np.flatnonzero(key[o][1:] == key[o][:-1])
    i, j = own[o][same], own[o][same + 1]
    both = carried[i] & carried[j]
    lab = connected_components(coo_matrix((np.ones(int(both.sum())), (i[both], j[both])), shape=(len(F),) * 2), directed=False)[1]
    seeds = np.unique(lab[tris])
    return np.flatnonzero(carried & np.isin(lab, seeds))


def _from_outline(th, m, lead, tol):
    """The finder's own profile (threads.Helical) as (starts, nodes, pieces), its heights, angles and radii taken to this frame."""
    up = float((th.a - m["a"]) @ m["d"])
    turned = math.atan2(float(th.e1 @ m["y"]), float(th.e1 @ m["x"]))
    shift = np.array([up - m["hand"] * lead * turned / TAU, th.k * (m["zref"] - up - th.zref)])
    N = np.asarray(th.profile, float) + shift
    arcs = {i: (j, c, r) for i, j, c, r in th.arcs}
    row, i = [], 0
    while i < len(N) - 1:
        j, c, r = arcs.get(i, (i + 1, None, None))
        A, B = tuple(map(float, N[i])), tuple(map(float, N[j]))
        row.append(("line", A, B) if c is None else ("arc", A, B, tuple(map(float, np.asarray(c) + shift)), float(r)))
        i = j
    n, one = _starts(np.array([p[1] for p in row]), lead, tol)
    row = row[:len(row) // n]
    return n, [p[1] for p in row], row


def _once(V, F, tris, start, limit, helical=None):
    """read(), one time through: (the Read, the motion it settled on, or None)."""
    T = V[F[tris]]
    N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    A = np.linalg.norm(N, axis=1)
    tris, T, N, A = tris[A > 0], T[A > 0], N[A > 0] / A[A > 0, None], A[A > 0] / 2
    ids = np.unique(F[tris])
    P = V[ids]
    m = _frame(start)
    z = _cyl(P, m)[0]
    if not 1e-3 * np.ptp(z) < m["lead"] < 1e3 * np.ptp(z):
        return Read(why="it turns without rising: rings, not a thread"), None
    m["zref"] = zref = float((z.min() + z.max()) / 2)
    # (only corners off the two ends say where the thread runs: an end cuts every helix, and its own corners lie anywhere)
    inner = (z > z.min() + limit) & (z < z.max() - limit)
    Q = P[inner] if inner.sum() >= 24 else P
    if helical is None:
        try:
            m, se, scatter, _ = _settle(Q, m, limit, ROUNDS_SPOTS)
        except _Lost as no:
            return Read(why=_rings(P, m, limit) or str(no)), None
        s, r, zq, _th = _plane(Q, m)
        lead = m["lead"]
        spot, big, _ = _spots(s, r, lead, 2 * limit, max(np.ptp(zq) / lead, 1.0))
        S, again, strays = [], 0.0, np.zeros(int(spot.max()) + 1)
        for b in np.flatnonzero(big):
            on = spot == b
            again = max(again, float(np.ptp(zq[on])) / lead)            # (turns one helix of it is followed for)
            c = np.exp(1j * TAU * s[on] / lead)
            mid = np.angle(c.mean())
            radius = float(np.median(r[on]))
            if np.ptp(r[on]) > 2 * max(limit, 3 * scatter):
                strays[b], radius = _ripple(zq[on], r[on], _th[on], m)
            S.append(((mid + float(np.median(np.angle(c * np.exp(-1j * mid))))) / TAU * lead % lead, radius))
        tol = max(limit, 3 * scatter, 0.0005 * lead)
        out = Read(a=m["a"], d=m["d"], x=m["x"], y=m["y"], lead=lead, hand=m["hand"], taper=m["k"], zref=zref, sure=dict(se, spots=scatter))
        if len(S) < 3:
            out.why = "its corners show no profile"
            return out, m
        out.starts, S = _starts(_in_order(np.array(S), 0.01 * lead), lead, 2 * tol)
        out.pitch = lead / out.starts
        ripples = [(float(np.angle(np.exp(1j * TAU * s[spot == b] / lead).mean())) / TAU * lead % lead, float(r[spot == b].min()), float(r[spot == b].max()), float(strays[b])) for b in np.flatnonzero(strays)]
        out.nodes, out.pieces = _pieces(S, out.pitch, tol, max(2 * limit, 3 * scatter, RIPPLED * float(strays.max())), _chord(F[tris], ids, _cyl(P, m)))
    else:
        lead, tol, again, ripples = m["lead"], max(limit, 0.0005 * m["lead"]), float(np.ptp(z)) / m["lead"], []
        out = Read(a=m["a"], d=m["d"], x=m["x"], y=m["y"], lead=lead, hand=m["hand"], taper=m["k"], zref=zref, by="the finder's outline")
        out.starts, out.nodes, out.pieces = _from_outline(helical, m, lead, tol)
        out.pitch = lead / out.starts
    # which triangles are the surface itself: an end face, or a cut along the axis,
    # has all its corners on the thread, but its middle within the material
    rn = np.array([v[1] for v in out.nodes])
    s, r, zc, th = _plane(P, m)
    rows = np.searchsorted(ids, F[tris])
    chord = _chord(F[tris], ids, (zc, r, th))
    allowed = limit + chord
    sm, rm, _, _ = _plane(T.mean(1), m)
    on = _carried(T.mean(1), N, m) | (_dist(sm, rm, out.pieces, out.pitch) <= allowed)
    if on.sum() < 12:
        out.why = "none of its surface runs along the motion its corners gather under"
        return out, m
    out.tris = tris[on]
    use = np.unique(rows[on])
    off = _dist(s[use], r[use], out.pieces, out.pitch)
    room = np.full(len(use), allowed)
    for at, r0, r1, most in ripples:                                    # (a line of corners that swings about the profile may stand off it by its own swing)
        on_line = (np.abs((s[use] - at + lead / 2) % lead - lead / 2) <= max(limit, 0.0005 * lead)) & (r[use] >= r0 - limit) & (r[use] <= r1 + limit)
        room[on_line] = np.maximum(room[on_line], allowed + most)
    out.off = dict(median=float(np.median(off)), p99=float(np.quantile(off, .99)), most=float(off.max()), allowed=allowed, precision=limit, chord=chord, share=float((off <= room).mean()),
                   ripple=max([v[3] for v in ripples], default=0.0))
    held = np.zeros(len(ids), bool)
    held[use[off <= room]] = True
    kept = on & held[rows].all(1)
    if kept.sum() >= 12:                                                # (a run-out, a chamfer's edge: beside the thread, not on it)
        on = kept
        out.tris, use = tris[on], np.unique(rows[on])
    # what the corners can't say, from points spread over the surface
    rng = np.random.default_rng(1)
    T, N, A = T[on], N[on], A[on]
    i = rng.choice(len(A), SAMPLES, p=A / A.sum())
    u = rng.random((SAMPLES, 2))
    u[u.sum(1) > 1] = 1 - u[u.sum(1) > 1]
    sx, _, _, tx = _plane(T[i, 0] + u[:, :1] * (T[i, 1] - T[i, 0]) + u[:, 1:] * (T[i, 2] - T[i, 0]), m)
    face = np.einsum("ij,ij->i", N[i], np.outer(np.cos(tx), m["x"]) + np.outer(np.sin(tx), m["y"]))
    out.outside = bool(face.mean() > 0)
    lo, hi = float(rn.min()), float(rn.max())
    for p in out.pieces:                                                # (an arc reaches past its ends)
        if p[0] == "arc":
            t = np.array([p[3][1] - p[4], p[3][1] + p[4]])
            t = t[_dist(np.full(2, p[3][0]), t, [p], out.pitch) <= tol]
            lo, hi = min([lo, *map(float, t)]), max([hi, *map(float, t)])
    out.crest, out.root = (hi, lo) if out.outside else (lo, hi)
    out.wrong = float((face * (1 if out.outside else -1) < -math.sin(math.radians(15))).mean())
    out.z = (float(zc[use].min()), float(zc[use].max()))
    out.turns = (out.z[1] - out.z[0]) / lead
    out.round = _way_round(np.degrees(np.mod(tx, TAU)))
    along = float(A[_carried(T.mean(1), N, m)].sum() / A.sum())
    fills = float((np.bincount(np.minimum((np.mod(sx, out.pitch) / out.pitch * 50).astype(int), 49), minlength=50) > 0).mean())
    out.ends = _ends(V, F, out.tris, m, out.z, limit)
    out.design = _designed(P[use], m, hi, 4 * tol, limit)
    if out.wrong > WIRE:
        out.why = f"{100 * out.wrong:.0f}% of it faces the wrong way: a wire wound round the axis (a spring), not a thread"
    elif out.off["share"] < ON_SHARE:
        out.why = f"only {100 * out.off['share']:.1f}% of its corners lie within {allowed:.4g} of it"
    elif along < CARRIED:
        out.why = f"only {100 * along:.0f}% of its surface runs along the motion its corners gather under"
    elif fills < FILLS:
        out.why = f"it fills only {100 * fills:.0f}% of its lead"
    elif again < (ONCE if lead <= 2 * hi else COMES_ROUND):
        out.why = f"{again:.2f} turns: it never comes round to the same place, so nothing shows that it repeats"
    elif out.pitch > 2 * hi:
        out.why = "one tooth rises more than its diameter in a turn: a drill or a twisted bar, not a thread"
    elif hi - lo <= 4 * allowed:
        out.why = "no deeper than the mesh's own chords"
    else:
        out.ok = True
        if again < COMES_ROUND:
            out.why = f"followed for {again:.2f} turns only, so nothing shows that it repeats"
    return out, m


def _chord(F, ids, cyl):
    """How deep the triangles' chords cut inside their circle (nearly the longest of them)."""
    _, r, th = cyl
    rows = np.searchsorted(ids, F)
    turn = np.abs(np.angle(np.exp(1j * (th[rows] - th[np.roll(rows, 1, 1)])))).max(1)
    return float(np.quantile(r, 0.99) * (1 - math.cos(np.quantile(turn, CHORD_SHARE) / 2)))


def _way_round(deg):
    """The stretches of angle that points at these angles cover, [] where they go all the way round."""
    n = int(360 / STEP_DEG)
    there = np.bincount(np.minimum((deg / STEP_DEG).astype(int), n - 1), minlength=n) > 0.05 * len(deg) / n
    out = []
    for b in np.flatnonzero(there & ~np.roll(there, 1)):
        k = next(j for j in range(1, n + 1) if not there[(b + j) % n])
        f = np.mod(deg - b * STEP_DEG + 90, 360) - 90
        f = f[(f > -STEP_DEG) & (f < (k + 1) * STEP_DEG)]
        out.append((float(b * STEP_DEG + f.min()), float(b * STEP_DEG + f.max())))
    return out
