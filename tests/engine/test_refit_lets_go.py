"""DESIGN_REFIT_HOLDS, its first half (2026-12-28): a surface of ours solved again lets go of no triangle it held at the
file's limit. ABC 00001187: a cylinder of 5 that turns 12 degrees, a flat 0.2 wide running on from it. Its middle row of corners is there at the two ends only.
Our front end counts the flat in, and the refit on the corners inside the two together, among them the flat's middle row, made it a cylinder of 5.96."""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from mmm import cad  # noqa: E402
import draft_b_shapes as S  # noqa: E402

R, WIDE, LONG = 5.0, 0.2016, 205.0


def _bar(n=84, foot=-14.0, top=-2.0, wide=WIDE):
    """The strip and the flat as that file's mesh has them, on a bar along X, every other side flat. Convex, so each triangle is turned outwards."""
    at = lambda q, r=R: np.array([r * np.cos(np.radians(q)), r * np.sin(np.radians(q))])
    a, b, c = at(foot), at((foot + top) / 2), at(top)
    way = np.array([-np.sin(np.radians(top)), np.cos(np.radians(top))])
    m, e = c + way * wide / 2, c + way * wide
    p, q = np.array([-5.0, e[1]]), np.array([-5.0, a[1]])
    x = np.linspace(0.0, LONG, n + 1)
    V, F = [], []

    def row(xs, yz):
        V.extend([[u, *yz] for u in np.atleast_1d(xs)])
        return list(range(len(V) - len(np.atleast_1d(xs)), len(V)))
    A, C, E = row(x, a), row(x, c), row(x, e)
    M = row((x[1:] + x[:-1]) / 2, m)
    inner = 0.4 * (x[1] - x[0])
    B = row([0.0, inner, LONG - inner, LONG], b)
    Pp, Q = row([0.0, LONG], p), row([0.0, LONG], q)
    for i, j, u, v in ((0, 1, B[0], B[1]), (n, n - 1, B[3], B[2])):         # (the ends of the strip, where the middle row is)
        F += [(A[i], A[j], v), (A[i], v, u), (u, v, C[i]), (C[i], v, C[j]), (v, A[j], C[j])]
    for i in range(1, n - 1):
        F += [(A[i], A[i + 1], C[i + 1]), (A[i], C[i + 1], C[i])]
    for side in (C, E):                                                    # (the flat, with a row of corners along its middle)
        F += [(side[i], side[i + 1], M[i]) for i in range(n)] + [(side[i + 1], M[i + 1], M[i]) for i in range(n - 1)]
    F += [(C[0], M[0], E[0]), (C[n], M[n - 1], E[n])]
    for side, far in ((E, Pp), (A, Q)):
        F += [(side[i], side[i + 1], far[0]) for i in range(n)] + [(side[n], far[0], far[1])]
    F += [(Pp[0], Pp[1], Q[1]), (Pp[0], Q[1], Q[0])]
    for k, i, u in ((0, 0, B[0]), (1, n, B[3])):
        F += [(Q[k], A[i], u), (Q[k], u, C[i]), (Q[k], C[i], E[i]), (Q[k], E[i], Pp[k])]
    V, F = np.array(V), np.array(F)
    T = V[F]
    out = (np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]) * (T.mean(1) - [LONG / 2, 0.0, -0.5])).sum(1) > 0
    F[~out] = F[~out][:, ::-1]
    return S.shell(V, F)[0]


def _claimed(sh, on, monkeypatch):
    """The claim of our surfaces, the strip and the flat handed in as one cylinder locked at the designer's 5, as our front end
    hands them over; every other side a flat. (segmenter, what became of the cylinder, the strip's triangles, the flat's)"""
    monkeypatch.setattr(cad, "_REFIT_HOLDS", on)
    seg, c = S.segmenter(sh, S.Said()), sh.V[sh.F].mean(1)
    ang = np.degrees(np.arctan2(c[:, 2], c[:, 1]))
    round_, inside = np.abs(np.hypot(sh.V[sh.F][:, :, 1], sh.V[sh.F][:, :, 2]) - R).max(1) < 1e-5, np.abs(seg.fn[:, 0]) < 0.5
    strip = round_ & inside
    flat = ~strip & inside & (seg.fn[:, 1] > 0.9)
    key = np.where(strip | flat, 0, 1 + np.unique(np.round(seg.fn, 3), axis=0, return_inverse=True)[1].reshape(-1))
    S.by_hand(seg, key, lambda q: cad.Cylinder if q == 0 else cad.Plane, set(np.unique(key).tolist()))
    f = np.nonzero(strip)[0]
    prim = cad.Cylinder([0.0, 0.0, 0.0], [1.0, 0.0, 0.0], R)
    assert strip.sum() == 174 and flat.sum() == 336 and ang[f].min() < -10
    prim.locked = True
    seg.regions[0].prim = prim
    seg.ask_first = lambda s: True          # (the pass ends once our surfaces are claimed)
    seg.run()
    (cyl,) = [q.prim for q in seg.regions if q.prim.kind == "cylinder"]
    return seg, cyl, f, np.nonzero(flat)[0]


@pytest.mark.parametrize("on", [False, True], ids=["off", "on"])
def test_a_flat_counted_in_does_not_change_the_radius(on, monkeypatch):
    seg, cyl, strip, _ = _claimed(_bar(), on, monkeypatch)
    far = np.abs(cyl.distance(seg.V[np.unique(seg.F[strip])])).max()
    if on:
        assert abs(cyl.r - R) < 1e-5 and far < 1e-5
    else:
        assert abs(cyl.r - 5.9615) < 0.01 and far > 0.005              # (the fault, by the radius that file came out with)


if __name__ == "__main__":
    pytest.main([__file__, "-q"])
