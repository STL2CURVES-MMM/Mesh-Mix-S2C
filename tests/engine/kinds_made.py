"""Small made meshes for the table of kinds (mms2c/kinds.py): for each kind with tools or a measurement, one mesh of the kind and one that looks
like it and isn't. Nothing is stored; tests/engine/test_kinds.py reads them. Each gives (corners, triangles, fit tolerance)."""
import numpy as np


def drum(sides, r=10.0, h=20.0):
    """A closed cylinder of so many sides."""
    a = 2 * np.pi * np.arange(sides) / sides
    ring = np.c_[r * np.cos(a), r * np.sin(a)]
    V = np.r_[np.c_[ring, np.zeros(sides)], np.c_[ring, np.full(sides, h)], [[0, 0, 0], [0, 0, h]]]
    i, j = np.arange(sides), (np.arange(sides) + 1) % sides
    F = np.r_[np.c_[i, j, j + sides], np.c_[i, j + sides, i + sides], np.c_[np.full(sides, 2 * sides), j, i],
              np.c_[np.full(sides, 2 * sides + 1), i + sides, j + sides]]
    return V, F


def dome(n=80, half=10.0, r=40.0, deep=8.0):
    """A closed block with a shallow dome on top: every corner of the top but its rim lies inside one curved surface."""
    g = np.linspace(-half, half, n)
    X, Y = np.meshgrid(g, g)
    top = np.c_[X.ravel(), Y.ravel(), np.sqrt(r ** 2 - X.ravel() ** 2 - Y.ravel() ** 2)]
    k = np.arange(n * n).reshape(n, n)
    F = np.r_[np.c_[k[:-1, :-1].ravel(), k[:-1, 1:].ravel(), k[1:, 1:].ravel()],
              np.c_[k[:-1, :-1].ravel(), k[1:, 1:].ravel(), k[1:, :-1].ravel()]]
    rim = np.r_[k[0, :-1], k[:-1, -1], k[-1, :0:-1], k[:0:-1, 0]]
    m, foot = len(rim), top[rim] * [1, 1, 0] + [0, 0, r - deep]
    V = np.r_[top, foot, [[0, 0, r - deep]]]
    i, j = np.arange(m), (np.arange(m) + 1) % m
    F = np.r_[F, np.c_[rim[i], n * n + i, n * n + j], np.c_[rim[i], n * n + j, rim[j]], np.c_[n * n + i, np.full(m, n * n + m), n * n + j]]
    return V, F


def blocks(full, h):
    """The skin of a solid of cubes of side h (full: which cells are filled), two triangles to a square."""
    full = np.pad(np.asarray(full, bool), 1)
    quads = []
    for axis in range(3):
        u, v = np.eye(3, dtype=int)[(axis + 1) % 3], np.eye(3, dtype=int)[(axis + 2) % 3]
        for way in (1, -1):
            c = np.argwhere(full & ~np.roll(full, -way, axis)) + (np.eye(3, dtype=int)[axis] if way == 1 else 0)
            q = np.stack([c, c + u, c + u + v, c + v], 1)
            quads.append(q if way == 1 else q[:, ::-1])
    q = np.concatenate(quads)
    V, k = np.unique(q.reshape(-1, 3), axis=0, return_inverse=True)
    k = k.reshape(-1, 4)
    return V * float(h), np.r_[k[:, [0, 1, 2]], k[:, [0, 2, 3]]]


def ball_of_blocks(n=16, h=0.5372):
    g = np.arange(n) - (n - 1) / 2
    return blocks(sum(np.meshgrid(g ** 2, g ** 2, g ** 2)) < (n / 2) ** 2, h)


def bracket_on_a_grid(n=12, h=0.5372):
    """An angle bracket whose flat sides were meshed on an even grid: the same squares, an inner corner, and no staircase."""
    full = np.ones((n, n, n), bool)
    full[n // 2:, :, n // 2:] = False
    return blocks(full, h)


def _f32(V):
    return np.asarray(V, float).astype(np.float32).astype(float)


def _six_digits(V):
    """The values as a "%.6g" text print gives them, then a float32 copy of that print (what a slicer makes of such a file)."""
    return _f32(np.array([float("%.6g" % x) for x in np.asarray(V).ravel()]).reshape(-1, 3))


SHIFT = np.array([123.4567, 45.6789, 7.891])      # (off the origin, so the values have digits before the point as real parts do)

MADE = {
    "digit-rounded file": (lambda: (_six_digits(dome()[0] + SHIFT), dome()[1], 0.05), lambda: (_f32(dome()[0] + SHIFT), dome()[1], 0.05)),
    # (the look-alike: a drum drawn on whole numbers, all of its flat corners on a grid of 1, which is the design's and not a rounding)
    "rounded to a decimal grid": (lambda: (_f32(np.round(dome()[0], 3)), dome()[1], 0.05), lambda: (_f32(dome()[0]), dome()[1], 0.05)),
    # (twelve sides: few enough that somebody could have meant them flat, so the user is told in either way (kinds.SIDES). The look-alike: the
    # same drum with eight times the sides, its chords within the tolerance)
    "chords past the fit tolerance": (lambda: (*drum(12), 0.01), lambda: (*drum(96), 0.01)),
    "made of blocks": (lambda: (_f32(ball_of_blocks()[0] + SHIFT), ball_of_blocks()[1], 0.05),
                       lambda: (_f32(bracket_on_a_grid()[0] + SHIFT), bracket_on_a_grid()[1], 0.05)),
}
