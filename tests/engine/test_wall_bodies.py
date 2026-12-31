# test_wall_bodies.py: new 2026-12-26.
"""DESIGN_WALL_BODIES: closed bodies that touch along a wall stay separate parts also where each cuts the wall into triangles its own way (
"Yes, they should be kept as separate parts"). What is no pair of bodies is refused: a body folded onto itself along an
edge, a cavity that reaches the outside along one, an open side, a sheet."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from mms2c import bodies, merged  # noqa: E402

F_BOX = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]])


def box(lo, hi):
    (a, b, c), (d, e, f) = lo, hi
    return np.array([[a, b, c], [d, b, c], [d, e, c], [a, e, c], [a, b, f], [d, b, f], [d, e, f], [a, e, f]], float)[F_BOX]


def turned_cut(T):
    """The box's face at its least x cut along its other diagonal: then it is the neighbour's face, triangle for triangle."""
    T = T.copy()
    a, b, c, d = (x.copy() for x in (T[10][1], T[10][0], T[11][2], T[10][2]))
    T[10], T[11] = [b, a, c], [c, a, d]
    return T


A = box((0, 0, 0), (30, 20, 10))
WALL = box((30, 0, 0), (40, 20, 10))


def folded():
    """One body, a bar bent into a C whose two ends meet along one edge: that edge has four triangles, all of the one body."""
    # (the outline, once round: it passes (0, 0) twice)
    out = [(0, 0), (20, 0), (20, 20), (-20, 20), (-20, -5), (0, 0), (-10, 5), (-10, 10), (10, 10), (10, 5)]
    n = len(out)
    lo, hi = ([np.array([x, y, z], float) for x, y in out] for z in (0, 10))
    T = [[lo[i], lo[(i + 1) % n], hi[(i + 1) % n]] for i in range(n)] + [[lo[i], hi[(i + 1) % n], hi[i]] for i in range(n)]
    for a, b, c in ears(out):
        T += [[lo[a], lo[c], lo[b]], [hi[a], hi[b], hi[c]]]
    return np.array(T)


def ears(p):
    """The outline cut into triangles by ears (it touches itself at a corner, so a corner on the ear's own corner does not stop it)."""
    cross = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    left, got = list(range(len(p))), []
    while len(left) > 3:
        for k in range(len(left)):
            i, j, m = left[k - 1], left[k], left[(k + 1) % len(left)]
            if cross(p[i], p[j], p[m]) > 0 and not any(
                    p[q] not in (p[i], p[j], p[m]) and min(cross(p[i], p[j], p[q]), cross(p[j], p[m], p[q]), cross(p[m], p[i], p[q])) >= 0 for q in left):
                got.append((i, j, m))
                left.pop(k)
                break
        else:
            raise AssertionError("no ear")
    return got + [tuple(left)]


def groups(T):
    u, inv = np.unique(np.asarray(T, float).reshape(-1, 3), axis=0, return_inverse=True)
    return u, bodies.split_bodies(u, inv.ravel().reshape(-1, 3))


def most(T):
    """The most triangles at one edge."""
    u, inv = np.unique(np.asarray(T, float).reshape(-1, 3), axis=0, return_inverse=True)
    t = inv.ravel().reshape(-1, 3)
    return np.unique(np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1), axis=0, return_counts=True)[1].max()


@pytest.mark.parametrize("k", [0.01, 1.0, 25.4])
@pytest.mark.parametrize("second", [WALL, turned_cut(WALL), box((30, 20, 0), (40, 30, 10))], ids=["cut two ways", "cut alike", "on an edge"])
def test_bodies_that_touch_along_edges_are_closed_apart(second, k):
    T = np.concatenate([A, second]) * k
    assert most(T) == 4
    pts, g = groups(T)
    assert len(g) == 2 and bodies.closed_apart(pts, g)
    assert bodies.closed_apart(pts, [x[:, ::-1] for x in g])        # (a file written inside out all through)


def test_bodies_that_share_no_edge_are_left_to_today():
    for second in (box((30, 20, 10), (40, 30, 20)), box((50, 0, 0), (60, 20, 10))):      # (at a corner; apart)
        T = np.concatenate([A, second])
        pts, g = groups(T)
        assert most(T) == 2 and not bodies.closed_apart(pts, g)
        assert not bodies.closed_apart(pts, [np.vstack(g)])


def test_a_body_folded_onto_itself_is_still_caught():
    T = folded()
    assert most(T) == 4
    v = np.einsum("ij,ij->i", T[:, 0], np.cross(T[:, 1], T[:, 2])).sum() / 6
    assert v > 0
    pts, g = groups(T)
    assert not bodies.closed_apart(pts, g)
    pts, g = groups(np.concatenate([T, box((20, 0, 0), (30, 20, 10))]))      # (and beside a body it does touch along a wall)
    assert not bodies.closed_apart(pts, g)


def test_what_is_no_body_is_refused():
    u, inv = np.unique(np.concatenate([A, WALL]).reshape(-1, 3), axis=0, return_inverse=True)
    t = inv.ravel().reshape(-1, 3)
    a, b = t[:12], t[12:]
    assert bodies.closed_apart(u, [a, b])
    assert not bodies.closed_apart(u, [a, b[:-1]])                  # an open side
    assert not bodies.closed_apart(u, [a, b[:, ::-1]])              # facing the other way: a cavity that reaches the outside
    assert not bodies.closed_apart(u, [a, np.vstack([b[:-1], b[-1:, ::-1]])])      # one triangle turned round
    sheet = np.vstack([a[-2:], a[-2:, ::-1]])
    assert not bodies.closed_apart(u, [a, sheet])                   # a sheet written once each way


def _stl(path, T):
    r = np.zeros(len(T), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    r["v"] = T
    path.write_bytes(b"made".ljust(80) + np.uint32(len(T)).tobytes() + r.tobytes())
    return str(path)


@pytest.mark.parametrize("on", [True, False], ids=["on", "off"])
def test_two_boxes_that_cut_their_wall_two_ways_are_saved_as_two_solids(tmp_path, monkeypatch, on):
    monkeypatch.setattr(merged, "WALL_BODIES", on)
    res = merged.convert_file(_stl(tmp_path / "p.stl", np.concatenate([A, WALL])), str(tmp_path / "p.step"))
    assert res["solids"] == (2 if on else 1)
    assert res["valid"] and res["volume"] == pytest.approx(8000, rel=1e-6)
