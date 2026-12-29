"""Pieces of no thickness (DESIGN_BODIES_THIN): a quad written once each way (test part 2's
pillow) is dropped also where no edge has three or more triangles, and a real small closed piece stays, at x0.1, x1 and x25.4."""
import numpy as np
import pytest

import mms2c  # noqa: F401
from mms2c import bodies

SCALES = (0.1, 1.0, 25.4)
OFF = np.array([3.1415926, -2.7182818, 1.4142136])   # (off round numbers, as an export's corners are: see the last test)


def cube(x0, y0, z0, s, start):
    V = np.array([[x0, y0, z0], [x0 + s, y0, z0], [x0 + s, y0 + s, z0], [x0, y0 + s, z0],
                  [x0, y0, z0 + s], [x0 + s, y0, z0 + s], [x0 + s, y0 + s, z0 + s], [x0, y0 + s, z0 + s]], float)
    F = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4],
                  [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]]) + start
    return V, F


def part(k):
    """A body (a 40 cube), test part 2's pillow (a slanted 0.55 x 0.4 quad written both ways, its two diagonals crossed) pinched
    onto the body at one corner, and a small real cube (0.3 wide) touching the body at another corner; 32-bit values."""
    Vb, Fb = cube(0, 0, 0, 40, 0)
    q = np.array([[40, 40, 40], [40.55, 40, 40.21], [40.55, 40.4, 40.21], [40, 40.4, 40]], float)
    q[0] = Vb[6]                                           # (the pillow shares the body's corner (40, 40, 40))
    Fp = np.array([[0, 1, 2], [0, 2, 3], [1, 0, 3], [1, 3, 2]]) + 8
    Vs, Fs = cube(-0.3, -0.3, -0.3, 0.3, 12)
    Vs[6] = Vb[0]                                          # (the small cube shares the body's corner (0, 0, 0))
    V = ((np.r_[Vb, q, Vs] + OFF) * k).astype(np.float32).astype(float)
    F = np.r_[Fb, Fp, Fs]
    return V, F


@pytest.mark.parametrize("k", SCALES)
def test_the_pillow_goes_and_the_small_cube_stays(k, monkeypatch):
    V, F = part(k)
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
    assert np.unique(e, axis=0, return_counts=True)[1].max() == 2       # (the early-return path: no edge of 3+ triangles)
    monkeypatch.setattr(bodies, "THIN_FILE", False)
    assert sum(len(g) for g in bodies._touching_at_edges(V, F)) == 28    # (today: the pillow is kept)
    monkeypatch.setattr(bodies, "THIN_FILE", True)
    out = bodies._touching_at_edges(V, F)
    kept = {tuple(t) for g in out for t in np.asarray(g).tolist()}
    assert len(out) == 1 and len(kept) == 24
    assert not any(tuple(t) in kept for t in F[12:16].tolist())         # the pillow is gone
    assert all(tuple(t) in kept for t in F[16:].tolist())               # the small cube stays
    assert [tuple(t) for t in np.asarray(out[0]).tolist()] == [tuple(t) for t in F[np.r_[0:12, 16:28]].tolist()]   # order kept


@pytest.mark.parametrize("k", SCALES)
def test_nothing_dropped_returns_the_triangles_as_they_were(k, monkeypatch):
    V, F = cube(*(OFF * k), 40 * k, 0)
    monkeypatch.setattr(bodies, "THIN_FILE", True)
    out = bodies._touching_at_edges(V.astype(np.float32).astype(float), F)
    assert len(out) == 1 and out[0] is F


@pytest.mark.parametrize("k", SCALES)
def test_a_box_on_whole_numbers_stays_with_the_grid_rule(k, monkeypatch):
    # (on whole numbers the precision module reads a decimal grid, and a floor of the grid's size made the box itself "of no
    # thickness"; the owner's grid rule, DESIGN_GRID_CURVED, reads no grid from axis-aligned flats alone: this switch goes with it)
    from mmm import precision
    V, F = cube(0, 0, 0, 40 * k, 0)
    monkeypatch.setattr(bodies, "THIN_FILE", True)
    monkeypatch.setattr(precision, "GRID_CURVED", True)
    out = bodies._touching_at_edges(V.astype(np.float32).astype(float), F)
    assert len(out) == 1 and out[0] is F


# --- at the mesh stage (bodies.thin_pieces, called by repair before walls.seal; 2026-12-12) ---

def uses(F):
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
    k, n = np.unique(e, axis=0, return_counts=True)
    return {tuple(a): int(b) for a, b in zip(k.tolist(), n)}


def attached(k):
    """A 40 cube and a pillow (a 40 x 0.5 quad written both ways, its diagonals crossed) along the cube's edge (40,40,40)-(0,40,40),
    leaning out between +y and +z: that edge carries 4 triangles, the cube's 2 and the pillow's 2."""
    Vb, Fb = cube(0, 0, 0, 40, 0)
    q = np.array([[0, 40.4, 40.3], [40, 40.4, 40.3]], float)
    Fp = np.array([[6, 7, 8], [6, 8, 9], [7, 6, 9], [7, 9, 8]])
    V = ((np.r_[Vb, q] + OFF) * k).astype(np.float32).astype(float)
    return V, np.r_[Fb, Fp]


@pytest.mark.parametrize("k", SCALES)
def test_a_pillow_along_an_edge_leaves_that_edge_with_two(k):
    V, F = attached(k)
    assert uses(F)[(6, 7)] == 4
    m = bodies.thin_pieces(V, F)
    assert m.tolist() == [False] * 12 + [True] * 4
    left = uses(F[~m])
    assert left[(6, 7)] == 2 and set(left.values()) == {2}


@pytest.mark.parametrize("k", SCALES)
def test_two_pillows_meeting_four_to_an_edge_go(k):
    # (test part 2's needles at x -32.196: closed pieces whose own triangles meet four to an edge; "closed" is every edge used an
    # even number of times within the piece)
    Vb, Fb = cube(0, 0, 0, 40, 0)
    q = np.array([[50, 0, 0], [50, 1, 0], [51, 0.5, 0.2], [49, 0.5, 0.3]], float)     # (two quads sharing the edge 8-9)
    Fp = np.array([[8, 9, 10], [9, 8, 10], [8, 9, 11], [9, 8, 11]])
    V = ((np.r_[Vb, q] + OFF) * k).astype(np.float32).astype(float)
    F = np.r_[Fb, Fp]
    assert uses(F)[(8, 9)] == 4
    assert bodies.thin_pieces(V, F).tolist() == [False] * 12 + [True] * 4


@pytest.mark.parametrize("k", SCALES)
def test_a_thin_real_plate_stays(k):
    # (a 10 x 10 plate 0.001 thick beside the cube, written on 32 bits: thousands of floors thick, so it encloses something)
    Vb, Fb = cube(0, 0, 0, 40, 0)
    Vp, Fp = cube(50, 0, 0, 10, 8)
    Vp[4:, 2] = 0.001
    V = ((np.r_[Vb, Vp] + OFF) * k).astype(np.float32).astype(float)
    assert not bodies.thin_pieces(V, np.r_[Fb, Fp]).any()


@pytest.mark.parametrize("k", SCALES)
def test_repair_closes_with_the_switch_and_not_without(k, monkeypatch):
    from mms2c import repair
    V, F = attached(k)
    monkeypatch.setattr(bodies, "THIN_FILE", False)
    _, t0, _ = repair.repair(V.copy(), F.copy())
    monkeypatch.setattr(bodies, "THIN_FILE", True)
    _, t1, notes = repair.repair(V.copy(), F.copy())
    assert max(uses(np.asarray(t1)).values()) == 2 and len(t1) == 12
    assert any("closed pieces of no thickness" in s for s in notes)
    assert len(t0) == 16 and uses(np.asarray(t0))[(6, 7)] == 4     # (today: the pillow stays, its edge at 4)
