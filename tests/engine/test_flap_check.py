# test_flap_check.py: new 2026-12-26 (DESIGN_FLAP_CHECK, off by default).
"""DESIGN_FLAP_CHECK: a triangle taken for a stray flap at an overused edge is dropped only where that mends the mesh. Its other two
edges may join it to its neighbours, and dropping it then opens them."""
import os

import numpy as np
import pytest

import mms2c
from mms2c import repair as R

QUADS = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]      # (a box's sides, facing out; corner = 4x + 2y + z)


def mesh(*boxes, extra=(), without=()):
    """(corners, triangles) of boxes given as (lowest corner, size), equal corners joined; extra: triangles by their corners;
    without: numbers of triangles left out"""
    P, T = [], []
    for at, size in boxes:
        C = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)], float) * size + at
        for a, b, c, d in QUADS:
            P += [C[a], C[b], C[c], C[a], C[c], C[d]]
    P += [np.asarray(p, float) for t in extra for p in t]
    u, inv = np.unique(np.array(P), axis=0, return_inverse=True)
    T = inv.reshape(-1, 3)
    return u, np.delete(T, list(without), axis=0)


def counts(T):
    return len(R._open_edges(T)), len(R._overused(T))


def closed(P, T):
    return counts(T) == (0, 0)


FAR = ((50.0, 0.0, 0.0), 10.0)           # (a box of its own; with a triangle left out the mesh is open, so flaps are looked for)
TWO = (((0.0, 0.0, 0.0), 10.0), ((10.0, 10.0, 0.0), 10.0))      # (two boxes that touch along the edge x = 10, y = 10)
FLAP = ((0.0, 0.0, 10.0), (10.0, 0.0, 10.0), (5.0, 1.0, 10.0))  # (a loose triangle lying on the box's top, on one of its edges)


@pytest.fixture(params=[False, True], ids=["today", "checked"])
def on(request, monkeypatch):
    monkeypatch.setattr(R, "FLAP_CHECK", request.param)
    return request.param


def flapped(flap):
    """The flap turned the way the top's own triangle runs along that edge, as the step asks."""
    P, T = mesh(TWO[0], extra=[flap])
    if R._folded_flaps(P, T)[1]:
        return flap
    return flap[1], flap[0], flap[2]


def test_a_loose_flap_goes(on):
    P, T = mesh(TWO[0], extra=[flapped(FLAP)])
    assert counts(T) == (2, 1)
    T, n = R._folded_flaps(P, T)
    assert n == 1 and closed(P, T)


def test_boxes_touching_along_an_edge_lose_nothing(on):
    P, T = mesh(*TWO, FAR, without=[24])
    assert counts(T) == (3, 1)
    after, n = R._folded_flaps(P, T)
    if on:
        assert n == 0 and np.array_equal(after, T)
    else:
        assert n > 0 and counts(after)[0] > 3        # (the fault: sides of sound boxes go)


def test_a_loose_flap_goes_and_the_touching_boxes_stay(monkeypatch):
    monkeypatch.setattr(R, "FLAP_CHECK", True)
    flap = tuple((x + 50.0, y, z) for x, y, z in flapped(FLAP))
    P, T = mesh(*TWO, FAR, extra=[flap])
    after, n = R._folded_flaps(P, T)
    assert n == 1 and counts(after) == (0, 1)


def test_a_flap_that_hides_a_hole_goes(on):
    """The case the step was made for: the flap lies on the rim of a hole, so the hole's edges form no loop and it can't be filled."""
    P, T = mesh(TWO[0], extra=[flapped(FLAP)], without=[4])
    before = counts(T)
    after, n = R._folded_flaps(P, T)
    filled = R._fill_holes(P, after)[1]
    if n:
        assert closed(P, filled)
    else:
        assert counts(R._fill_holes(P, T)[1]) <= before


def test_the_counts_of_the_cut_out_are_the_whole_meshs(monkeypatch):
    """Flaps on a mesh of many boxes: what the check keeps is right when the whole mesh is counted."""
    monkeypatch.setattr(R, "FLAP_CHECK", True)
    boxes = [((30.0 * k, 40.0, 0.0), 10.0) for k in range(20)]
    flaps = [tuple((x + 30.0 * k, y + 40.0, z) for x, y, z in flapped(FLAP)) for k in (0, 7, 19)]
    P, T = mesh(*boxes, *TWO, FAR, extra=flaps, without=[len(boxes) * 12 + 24])
    a = counts(T)
    after, n = R._folded_flaps(P, T)
    assert n == 3 and counts(after) == (a[0] - 6, a[1] - 3)
    assert counts(R._fill_holes(P, after)[1]) == (0, 1)


@pytest.mark.parametrize("scale", [1 / 1024, 1024])
def test_the_size_does_not_matter(monkeypatch, scale):
    monkeypatch.setattr(R, "FLAP_CHECK", True)
    P, T = mesh(*TWO, FAR, extra=[flapped(FLAP)], without=[24])
    assert np.array_equal(R._folded_flaps(P, T)[0], R._folded_flaps(P * scale, T)[0])


def test_it_follows_its_switch():      # (whether it stands on or not)
    assert R.FLAP_CHECK == (os.environ.get("DESIGN_FLAP_CHECK") == "1")
