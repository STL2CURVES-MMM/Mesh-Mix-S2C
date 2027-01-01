"""EFF_THREAD_FIND (2026-12-29, off by default): the same thread search, quicker, and two misreadings cured.

What screws.py and threads.py ask of the mesh is right; they ask it of too many points, too often. Of the 11 to 19 seconds a full thread took, 8 to 15
went into _sharpened: 60,000 points, each moved nine times and measured against the mesh, and all of that again for every small correction of the
motion. Here:

- the leads the surface's ridges show about an axis are read all at once (ridges) and tried first; where there are none, nothing is scanned.
- landed_points draws a sixth of the points first, and the rest only where some of the lead's columns stay thin. A band's point needs no rotation, and a
  point that lands one way needn't try the other: the choice of points is the same as measuring everything.
- a point far from the surface is measured from a coarse sample of it (FarTree).
- a lead whose sharpest lies outside the one per cent searched is followed to it (lead_beyond).
- a flank is followed to its end where rotation can't tell it from the band it meets (_landed).
- the points are kept through the corrections: they lie on the mesh, and stay the thread's when its lead moves by a thousandth.
"""
import math
import os

import numpy as np
from scipy.spatial import cKDTree

ON = os.environ.get("EFF_THREAD_FIND", "0") == "1"      # (its own switch alone: on parts without a thread it takes two to three times as long as the search that stands)
FIRST_SHARE = 6         # one in this many of screws.PROFILE_POINTS is drawn first
FULL_COLUMN = 2         # times screws.MIN_IN_COLUMN: a column holding this many points is read as well as it needs to be
FULL_SHARE = 0.9        # share of the lead's columns that must be that full, or all the points are drawn
ANGLES = 64             # bins round the axis the ridges are counted in: up to 32 starts
HEIGHTS = 4096          # bins along it at most: ridges down to a thousandth of the stretch apart
FAINT = 0.06            # of the leaning points gathered on one helix: less, and there is no thread. One explaining the tenth of the surface a verdict asks for
                        # (screws.FLANKS_IF_TIGHT) gathers six tenths of that; whole threads gather 0.3 to 0.96
NOISE = 5.0             # times 1 / sqrt(points): and what points strewn at random reach somewhere in the table
LEAK = 0.2              # the same for a ridge going by fewer than two times along the stretch, which any surface with corners shows a little of
ORDER_POINTS = 10000    # surface points an axis's ridges are first looked at with, to order the axes
STRONG = 0.3            # gathered this well, a ridge's own lead is tried before what the facets' normals read
FAR_STEP = 4            # times the samples' spacing: the coarse tree's own (one sample in FAR_STEP squared), and that spacing as often again is far


class FarTree:
    """The surface's tree of samples, quick on points far from all of them too. A nearest neighbour is found quickly beside the surface and slowly far
    off it, where a great many samples are almost equally near: on 60 degrees of a thread, points turned off the end took 60 of 85 seconds. A point with
    no sample within FAR_STEP coarse spacings asks a coarse tree instead. The nearest coarse sample's triangle and its neighbours are then measured
    exactly (Surface._nearest_one), so what is lost is at most 1/32 of that point's distance; nearer points get the same answer as before."""

    def __init__(self, tree, spacing):
        self.tree, self.far = tree, spacing * FAR_STEP ** 2
        self.pick = np.random.default_rng(1).permutation(tree.n)[:max(tree.n // FAR_STEP ** 2, min(tree.n, 64))]
        self.coarse = cKDTree(tree.data[self.pick])

    def query(self, P, k=1, workers=1):
        d, at = self.tree.query(P, k=k, workers=workers, distance_upper_bound=self.far)
        d, at = d.reshape(len(P), -1), at.reshape(len(P), -1)
        off = at[:, 0] == self.tree.n
        if off.any():
            d2, a2 = self.coarse.query(P[off], k=at.shape[1], workers=workers)
            d[off], at[off] = d2.reshape(int(off.sum()), -1), self.pick[a2.reshape(int(off.sum()), -1)]
        return d, np.where(at == self.tree.n, at[:, :1], at)


def landed_points(S, V, F, thread, seed):
    """screws._landed_points, on as many points as the profile needs."""
    from . import screws
    for n in (screws.PROFILE_POINTS // FIRST_SHARE, screws.PROFILE_POINTS):
        X = _landed(S, V, F, thread, np.random.default_rng(seed), n)
        if X is not None and _columns_full(X, thread):
            break
    return X


def all_landed(S, V, F, thread, seed=7):
    """The same with every point drawn."""
    from . import screws
    return _landed(S, V, F, thread, np.random.default_rng(seed), screws.PROFILE_POINTS)


def _columns_full(X, r):
    from . import screws
    _, e1, e2 = screws.frame(r["c"])
    v = X - r["a"]
    phase = (v @ r["c"]) / r["lead"] - r["hand"] * np.arctan2(v @ e2, v @ e1) / (2 * math.pi)
    nb = screws.COLUMNS_PER_LEAD
    held = np.bincount(np.minimum((np.mod(phase, 1.0) * nb).astype(int), nb - 1), minlength=nb)
    # (of those that hold any: a stretch of the lead where nothing lands stays empty however many points are drawn)
    return (held >= FULL_COLUMN * screws.MIN_IN_COLUMN).sum() >= FULL_SHARE * (held > 0).sum()


def _landed(S, V, F, thread, rng, n):
    """The points of screws._landed_points for n drawn: the same rules, each point measured only as far as its answer needs."""
    from . import screws
    c, a, L, k = thread["c"], thread["a"], thread["lead"], thread["k"]
    lo, hi = thread["ring"] or thread["rho"]
    Fa, Fs = screws._in_ring(V, F, c, a, (lo, hi) if thread["ring"] else (lo - 0.25 * (hi - lo), hi + 0.25 * (hi - lo)), reaching=True)
    if len(Fa) < 30:
        return None
    X, N, _ = screws.points(V, Fa, rng, n)
    if len(Fs):
        wa, ws = (float(np.sqrt(0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)).sum()) for T in (V[Fa], V[Fs]))
        more = int(min(n, round(n * ws / max(wa, 1e-30))))
        if more > 0 and ws > 0:
            X2, N2, _ = screws.points(V, Fs, rng, more)
            X, N = np.vstack([X, X2]), np.vstack([N, N2])
    v = X - a
    z = v @ c
    rho = np.linalg.norm(v - np.outer(z, c), axis=1)
    lean = np.abs(N @ c) >= screws.LEAN
    s = screws._moves(thread, X)
    if np.ndim(s) or thread["scale"] != 1.0:
        D3, Dr, s = screws._land(S, X, thread)
        full = np.zeros(len(X))
        full[lean] = screws.rotated(S, X[lean], a, c)
        tested = np.asarray(s) != 0
        near = lambda limit: D3 <= limit
    else:
        Dr = np.zeros(len(X))
        Dr[lean] = screws.rotated(S, X[lean], a, c)
        full, tested = Dr, np.ones(len(X), bool)
        near = _Landing(S, X, thread)
    moves = (full > screws.TWIST_FLOOR * min(L, float(rho.max()))) & tested & lean
    sure = moves & near(np.where(moves, screws.TIGHT_LAND * Dr, -1.0))
    if sure.sum() < 50:
        return None
    z0, z1 = np.percentile(z[sure], [1, 99])
    flat = rho - k * z
    r0, r1 = np.percentile(flat[sure], [1, 99])
    m = 0.05 * (r1 - r0) + 1e-6
    limit = screws.TIGHT_LAND * max(float(np.median(Dr[sure])), 1e-9)
    # (a flank runs on past where rotation can tell it: within `reach` of the band it ends on, turned, a point stays as near the surface as a point of
    # the band does. Where the grooves are narrow beside the lead that hid the flank's end: an 8 mm rod with a groove at a lead of 4 had its crest read
    # at 3.899 for 4.000. So the leaning points just past either end count while they land and are as many as the flank's own, which gives its end)
    reach = screws.TWIST_FLOOR * min(L, float(rho.max()))
    on = lean & tested & (z >= z0) & (z <= z1) & (flat >= r0 - m - reach) & (flat <= r1 + m + reach)
    on &= near(np.where(on, limit, -1.0))
    thick = float(sure.sum()) / max(r1 - r0, 1e-12)
    ends = []
    for past, way in ((r0 - flat, -1.0), (flat - r1, 1.0)):
        p = past[on & (past > 0)]
        far = float(np.percentile(p, 99)) if len(p) else 0.0
        ends.append(way * far if len(p) >= max(0.5 * thick * far, screws.MIN_IN_COLUMN) and far > m else 0.0)
    r0, r1 = r0 + ends[0], r1 + ends[1]
    keep = (z >= z0) & (z <= z1) & (flat >= r0 - m) & (flat <= r1 + m) & tested
    return X[keep & near(np.where(keep, limit, -1.0))]


class _Landing:
    """Does each point land within its own limit, the better of the two ways (screws.landing)? Each move is measured only for the points it can still
    decide: a point past its limit on one move of a way has lost that way, and one within it on a whole way needs no other."""

    def __init__(self, S, X, r):
        self.S, self.X, self.r = S, X, r
        self.pitch = r["hand"] * r["lead"] / (2 * math.pi)
        self.known = {}                             # (way, move) -> distances, nan where never asked

    def __call__(self, limit):
        from . import screws
        yes = np.zeros(len(self.X), bool)
        for way in (1, -1):
            on = ~yes & (limit >= 0)
            for deg in screws.SCREW_DEG:
                d = self.known.setdefault((way, deg), np.full(len(self.X), np.nan))
                ask = np.nonzero(on & np.isnan(d))[0]
                if len(ask):
                    d[ask] = self.S.nearest(screws.screw(self.X[ask], self.r["a"], self.r["c"], way * math.radians(deg), self.pitch, self.r["k"]), exact_above=np.inf)[0]
                on &= ~(d > limit)
            yes |= on
        return yes


def thickness(rho, col, least):
    """threads._thickness's number for points of these radii in these columns: the mean, over the columns of `least` points or more, of the range their
    middle half spans. All columns at once instead of one by one (0.9 of a bolt's 4.7 seconds)."""
    order = np.lexsort((rho, col))
    q = rho[order]
    held = np.bincount(col)
    start = np.r_[0, np.cumsum(held)[:-1]]
    use = held >= least
    if not use.any():
        return math.inf

    def quantile(share):
        at = share * (held[use] - 1)
        low = np.floor(at).astype(np.int64)
        lo, hi = q[start[use] + low], q[start[use] + np.minimum(low + 1, held[use] - 1)]
        return lo + (at - low) * (hi - lo)
    return float(np.mean(quantile(0.75) - quantile(0.25)))


def ridges(rho, z, th, shortest, longest):
    """The leads a surface's own ridges show about an axis: ([(lead, hand)], how well its points gather on those going by twice or more, the shortest lead this could see), the
    leads [] where nothing gathers.

    A thread's points repeat along the axis and turn as they go, so in the plane of height and angle they are a wave: k starts of lead L give one of k/L
    waves along and k round. All such waves are read at once by the Fourier transform of the points counted in that plane, in a hundredth of a second
    where 1,400 leads took two seconds to try one by one. Asked twice, of how many points there are and of how far out they lie: a square thread shows
    in the first, a V in the second. Tapers and flats don't matter to it, and an axis a little off moves some of a wave to the next count round."""
    span = float(np.ptp(z))
    nz = int(min(HEIGHTS, 2 ** math.ceil(math.log2(max(4 * span / shortest, 64)))))
    finest = max(shortest, 4 * span / nz)
    height = (z - z.min()) / span
    cell = np.minimum((height * nz).astype(np.int64), nz - 1) * ANGLES + np.minimum(((th + math.pi) / (2 * math.pi) * ANGLES).astype(np.int64), ANGLES - 1)
    out = rho - rho.mean()
    out = out / max(float(np.abs(out).mean()), 1e-12)
    bell = 1 - np.cos(2 * math.pi * height)         # (the stretch's ends faded out, or every surface that ends would seem to ripple)
    waves, round_ = np.arange(nz)[:, None] / (2 * span), np.fft.fftfreq(ANGLES, 1 / ANGLES)[None]
    with np.errstate(divide="ignore", invalid="ignore"):
        leads = np.abs(round_) / waves
    seen = (round_ != 0) & (leads >= finest) & (leads <= longest)
    twice, once = seen & (waves * span >= 2), seen & (waves * span >= 1) & (waves * span < 2)
    found = []
    for w in (np.ones(len(z)), out):
        for ok, fade, least in ((twice, bell, max(FAINT, NOISE / math.sqrt(len(z)))), (once, 1.0, LEAK)):
            T = np.bincount(cell, weights=w * fade, minlength=nz * ANGLES).reshape(nz, ANGLES)
            P = np.where(ok, np.abs(np.fft.fft2(T, s=(2 * nz, ANGLES)))[:nz], 0.0) / len(z)
            i, j = np.unravel_index(int(P.argmax()), P.shape)
            if P[i, j] >= least:
                m = float(round_[0, j])
                # (between the table's steps, on the points themselves)
                near = np.linspace(-1, 1, 21) / (2 * span) + waves[i, 0]
                turned = w * fade * np.exp(-1j * m * th)
                high = [abs(np.dot(turned, np.exp(-2j * math.pi * q * z))) for q in near]
                found.append((ok is twice, float(P[i, j]), abs(m) / float(near[int(np.argmax(high))]), -1 if m > 0 else 1))
    found.sort(reverse=True)
    return [(L, h) for _, _, L, h in found], (found[0][1] if found and found[0][0] else 0.0), finest


def in_order(V, F, axes, weak=()):
    """The axes to try, those with strong ridges round them first, by how much of the part gathers there; the rest stay in their order,
    the weak ones among them left out (they come again once the rest are done).
    (By how well alone, a sliver of a thread's flank read as a thread of its own across the part came before the thread.)"""
    from . import screws
    kept = []
    for i, g in enumerate(axes):
        c, a = np.asarray(g["c"], float) / np.linalg.norm(g["c"]), g["a"]
        Fa = screws._in_ring(V, F, c, a, g["ring"]) if g["ring"] else F
        P, held = 0.0, 0.0
        if len(Fa) >= 30:
            X, N, _ = screws.points(V, Fa, np.random.default_rng(1), ORDER_POINTS)
            _, e1, e2 = screws.frame(c)
            v = (X - a)[np.abs(N @ c) >= screws.LEAN]
            w, u = v @ c, np.arctan2(v @ e2, v @ e1)
            q = np.linalg.norm(v - np.outer(w, c), axis=1)
            if len(q) >= screws.SCAN_MIN and np.ptp(w) > 0:
                P = ridges(q, w, u, 4 * float(np.ptp(w)) / HEIGHTS, min(6 * float(q.max()), float(np.ptp(w)) / screws.MIN_WINDING))[1]
            T = V[Fa]
            held = float(np.sqrt(np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)).sum())
        if P >= STRONG or not any(g is x for x in weak):
            kept.append((-P * held if P >= STRONG else 0.0, i, g))
    return [g for _, _, g in sorted(kept, key=lambda t: t[:2])]


def lead_beyond(thin, r, span, steps):
    """The lead of least thickness when it lies past the span threads._sharpened searches: followed downhill, span by span, for as long as the turns can't
    line up with their neighbours, which they do once the stretch has slid by half a lead. On part of a circle the moves are short and hardly feel the
    lead: 60 degrees of an M6x0.5 landed as well at 0.4903 as at 0.5003, while its twelve turns, laid on each other, were eight times thinner at 0.5002.
    None where there is no least."""
    L0 = float(r["lead"])
    most = 0.5 / max(float(r["turns"]), 1.0)
    here = L0
    while True:
        leads = here + L0 * np.linspace(-span, span, steps)
        i = int(np.argmin([thin(L) for L in leads]))
        if 0 < i < steps - 1:
            return float(leads[i])
        here = float(leads[i])
        if abs(here / L0 - 1) + span > most:
            return None
