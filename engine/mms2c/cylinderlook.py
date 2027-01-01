# Added 2026-12-30 (EFF_CYLINDER_STEPS and DESIGN_CYLINDER_LOOK, standing on): features.corner_surface's cylinder through the corners of an area, sooner.
"""Is an area one cylinder? The question features.corner_surface asks of every smooth blend, and of every pair of a found cylinder and a blend beside it.

It fits a cylinder to the corners by least squares twelve times, from two axes, three radii and both sides, each through scipy with a
numeric Jacobian: 0.45 s an area, 143 s on a large part (443 areas), and more than half the areas are no cylinder. Two things here.

nudged (EFF_CYLINDER_STEPS): the same twelve fits, bit for bit, with the five nudged distances a Jacobian takes worked out in one go. scipy
asks for them one at a time, and that was 0.58 of the time.

look (DESIGN_CYLINDER_LOOK): many starts at once, all in the same arrays, so that 48 cost what a sixth of one did. The unknowns are the
bend 1/r and the corners' distance from the surface along the normal, not the radius and the axis's place: over a short arc the
latter two run along a narrow valley that takes hundreds of steps, the former seldom do (Lukacs, Marshall and Martin, "Faithful least-squares fitting of spheres,
cylinders, cones and tori", ECCV 1998). The axes are the two guesses and the six of an icosahedron. An area no cylinder of the look holds is refused at once
(=1), and the others are fitted as before, so what is found is found by the same numbers; =2 takes the look's own cylinder, and the twelve fits are left out.

Can =1 refuse an area the twelve fits would hold? Measured, not proven: on 550 areas of three parts never. On some 9,500 made areas they held, 51 times while the look stopped after 40 steps, nearly all
gentle curves (radius 250 to 1,000 mm) with 7 to 13 corners, where it was still on its way; one of the 51 the engine would have kept as a cylinder. With 300 steps that one is found, and 2 of the 51
stay refused, both too coarse for the engine's next question (features.MAX_SAG). Asking the fits wherever a start is still on its way would find all 51, for 25 more processor seconds on a large
part, where the 300 steps take 8."""
import os

import numpy as np

STEPS = os.environ.get("EFF_CYLINDER_STEPS", "0") == "1"
LOOK = int(os.environ.get("DESIGN_CYLINDER_LOOK", "0") or 0)
RADII = (0.5, 2.0, 8.0)     # starting radii, in sizes of the area: the bend goes from one to any other in a few steps
MOST_STEPS = 300            # steps of the look: half of the starts have settled by the tenth, and the last ones on a gentle curve with few corners need hundreds
SETTLED = 1e-9              # a step that takes less than this share off the sum of squares is the last
ROOM = 1.05                 # the look refuses what misses by more than this many tolerances: the twelve fits stop a little before the bottom
STUCK = 1e7                 # damping past which a start gets no further
FREE = 1e-10                # ... and the least there is: on a ball any axis does, and without it nothing could be solved
STRAIGHT = 1e-9             # the least bend, by the area's size: a plane is a cylinder of any large radius
GOLD = (1 + 5 ** 0.5) / 2
AXES = np.array([(0, 1, GOLD), (0, 1, -GOLD), (1, GOLD, 0), (1, -GOLD, 0), (GOLD, 0, 1), (-GOLD, 0, 1)]) / np.hypot(1, GOLD)


def nudged(P, c0, d, e1, e2):
    """The Jacobian of corner_surface's distances as scipy's '2-point' gives it, to the last bit: jac(x)."""
    n = len(P)
    rstep = np.finfo(float).eps ** 0.5
    E1, E2, one = e1[None], e2[None], np.arange(5)

    def jac(x):
        h = rstep * ((x >= 0).astype(float) * 2 - 1) * np.maximum(1.0, np.abs(x))
        X = np.repeat(x[None], 6, axis=0)
        X[one + 1, one] = x + h
        dd = d + X[:, 0:1] * E1 + X[:, 1:2] * E2
        dd = dd / np.sqrt((dd[:, None] @ dd[:, :, None])[:, 0])     # (a product as numpy's norm asks the library for it: by hand it rounds otherwise on some)
        w = P[None] - (c0 + X[:, 2:3] * E1 + X[:, 3:4] * E2)[:, None]
        w -= (w @ dd[:, :, None]) * dd[:, None]
        f = np.linalg.norm(w.reshape(-1, 3), axis=1).reshape(6, n) - X[:, 4:5]
        return ((f[1:] - f[0]) / ((x + h) - x)[:, None]).T
    return jac


def look(P, c0, out_n, frames):
    """The best cylinder through points P from many starts at once: (its largest miss, the point on its axis nearest c0, its axis, its
    radius, each point's miss). frames: (axis, two directions square to it) of the guesses; out_n: which way the area faces."""
    d, e1, e2 = frames[0]
    own = [a[0] * e1 + a[1] * e2 + a[2] * d for a in AXES]
    frames = list(frames) + [_frame(a) for a in own]
    q, Y = [], []
    Q = P - c0
    size = max(float(np.linalg.norm(np.ptp(P, axis=0))), 1e-300)
    for d, e1, e2 in frames:
        side = np.arctan2(out_n @ e2, out_n @ e1)
        for r in RADII:
            for s in (1, -1):
                q.append((Q @ e1, Q @ e2, Q @ d))
                Y.append((0.0, 0.0, side, 0.0, s / (r * size)))
    q, Y = np.array(q), np.array(Y)         # (starts, 3, points); (starts, 5): the axis's two tilts, the way to it, how far off c0 the surface is, its bend
    with np.errstate(all="ignore"):     # (what can't be worked out is told by its value)
        return _settled(P, c0, frames, q, Y, size)


def _settled(P, c0, frames, q, Y, size):
    """look's starts taken down to where each gets no better (Levenberg and Marquardt's way, all at once), and the best of them."""
    f, at = _misses(Y, q)
    cost, damp, live = (f * f).sum(axis=1), np.full(len(Y), 1e-3), np.arange(len(Y))
    fl, ql = f, q
    for _ in range(MOST_STEPS):
        J = _slopes(at)
        A, g = J @ J.transpose(0, 2, 1), (J @ fl[..., None])[..., 0]
        scale = np.sqrt(np.maximum(np.einsum("mii->mi", A), 1e-300))
        A = A / scale[:, :, None] / scale[:, None, :]
        A[:, range(5), range(5)] += damp[live, None]
        lost = ~(np.isfinite(A).all(axis=(1, 2)) & np.isfinite(g).all(axis=1))
        A[lost], g[lost] = np.eye(5), 0.0       # (a start that has run off: it stays where it is, until its damping ends it)
        Y2 = Y[live] - np.linalg.solve(A, (g / scale)[..., None])[..., 0] / scale
        Y2[:, 4] = np.where(np.abs(Y2[:, 4]) < STRAIGHT / size, STRAIGHT / size, Y2[:, 4])
        f2, at2 = _misses(Y2, ql)
        cost2 = (f2 * f2).sum(axis=1)
        ok = cost2 < cost[live]             # (not where a start has run off to where nothing can be worked out)
        last = ok & (cost[live] - cost2 <= SETTLED * cost[live])
        Y[live[ok]], f[live[ok]], cost[live[ok]] = Y2[ok], f2[ok], cost2[ok]
        fl = np.where(ok[:, None], f2, fl)
        at = tuple(np.where(ok[:, None], new, old) for new, old in zip(at2, at))
        damp[live] = np.where(ok, np.maximum(damp[live] * 0.1, FREE), damp[live] * 10)
        keep = ~last & (damp[live] < STUCK)
        live, ql, fl, at = live[keep], ql[keep], fl[keep], tuple(x[keep] for x in at)
        if not len(live):
            break
    worst = np.abs(f).max(axis=1)
    k = int(np.argmin(np.where(np.isfinite(worst), worst, np.inf)))
    a, b, side, off, bend = Y[k]
    d, e1, e2 = frames[k // (2 * len(RADII))]
    axis = d + a * e1 + b * e2
    axis /= np.linalg.norm(axis)
    out = off + 1 / bend
    return float(worst[k]), c0 + out * np.cos(side) * e1 + out * np.sin(side) * e2, axis, abs(1 / float(bend)), f[k]


def _frame(d):
    from .features import _frame as frame
    return frame(d)


def _misses(Y, q):
    """How far each point lies off each start's cylinder (the same side positive all along, also as the bend goes through nothing),
    and what _slopes needs of it."""
    a, b, side, off, bend = (Y[:, k, None] for k in range(5))
    r = 1 / bend
    out, c, s, long, way = off + r, np.cos(side), np.sin(side), np.sqrt(1 + a * a + b * b), np.sign(bend)
    u, v = q[:, 0] - out * c, q[:, 1] - out * s
    t = (q[:, 2] + a * u + b * v) / long                # (along the axis)
    rho = np.sqrt(np.maximum(u * u + v * v + q[:, 2] ** 2 - t * t, 1e-300))
    return way * rho - r, (a, b, r, out, c, s, long, way, u, v, t, rho)


def _slopes(at):
    """The misses' derivatives by the five unknowns: (starts, 5, points)."""
    a, b, r, out, c, s, long, way, u, v, t, rho = at
    z = way / rho
    ju, jv = z * (t * a / long - u), z * (t * b / long - v)     # (by the axis's place)
    away = ju * c + jv * s
    return np.stack([-z * t * (u / long - a * t / long ** 2), -z * t * (v / long - b * t / long ** 2),
                     out * (jv * c - ju * s), away, -r * r * (away - 1)], axis=1)
