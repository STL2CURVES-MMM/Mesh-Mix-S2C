# test_fix_where_crossed.py: 2026-12-27, walls lying on each other. New 2026-12-26 (DESIGN_FIX_WHERE_CROSSED, off by default).
"""DESIGN_FIX_WHERE_CROSSED: MeshFix, asked to mend surfaces that cross, may rebuild a spot where nothing does. Such a patch passed the
check on the material it moves when it was thin enough on average. With the switch only the patches that hold a crossing triangle stay."""
import os

import numpy as np
import pytest

import mms2c
from mms2c import walls
from mmm import meshcheck as mc
from mmm.meshio import Shell


def plate(n=12, high=1.0):
    """A closed plate n x n with a corner at every whole number on its top; (points, triangles, the top's corner ids)."""
    P, at = [], {}
    def c(x, y, z):
        if (x, y, z) not in at:
            at[x, y, z] = len(P)
            P.append((x, y, z))
        return at[x, y, z]
    T = []
    def quad(a, b, d, e):
        T.extend([(a, b, d), (a, d, e)])
    for i in range(n):
        for j in range(n):
            quad(c(i, j, high), c(i + 1, j, high), c(i + 1, j + 1, high), c(i, j + 1, high))
            quad(c(i, j, 0), c(i, j + 1, 0), c(i + 1, j + 1, 0), c(i + 1, j, 0))
        quad(c(i, 0, 0), c(i + 1, 0, 0), c(i + 1, 0, high), c(i, 0, high))
        quad(c(i + 1, n, 0), c(i, n, 0), c(i, n, high), c(i + 1, n, high))
        quad(c(0, i + 1, 0), c(0, i, 0), c(0, i, high), c(0, i + 1, high))
        quad(c(n, i, 0), c(n, i + 1, 0), c(n, i + 1, high), c(n, i, high))
    return np.array(P, float), np.array(T), {k: v for k, v in at.items() if k[2] == high}


def moved(V, k, by):
    W = V.copy()
    W[k, 2] += by
    return W


def rows(shell):
    return {tuple(sorted(map(tuple, np.round(t, 9)))) for t in shell.V[shell.F]}


@pytest.fixture
def mended_in_two_places(monkeypatch):
    """A plate, the triangles that "cross" (round one corner of its top), and a MeshFix that moved that corner and one far off."""
    V, F, top = plate()
    V = V * 10
    here, there = top[3, 3, 1.0], top[9, 9, 1.0]
    monkeypatch.setattr(mc, "repair_shell_meshfix", lambda s, report=None: Shell(moved(moved(V, here, 1e-3), there, 1e-3), F))
    return Shell(V, F), np.nonzero((F == here).any(axis=1))[0], V, F, here, there


def test_a_patch_where_nothing_crosses_is_put_back(mended_in_two_places, monkeypatch):
    shell, faces, V, F, here, there = mended_in_two_places
    monkeypatch.setattr(mc, "FIX_WHERE_CROSSED", True)
    out = mc.fix_self_intersections(shell, faces=faces)
    assert out.closed and rows(out) == rows(Shell(moved(V, here, 1e-3), F))


def test_off_it_keeps_both(mended_in_two_places, monkeypatch):
    shell, faces, V, F, here, there = mended_in_two_places
    monkeypatch.setattr(mc, "FIX_WHERE_CROSSED", False)
    out = mc.fix_self_intersections(shell, faces=faces)
    assert rows(out) == rows(Shell(moved(moved(V, here, 1e-3), there, 1e-3), F))


def test_nothing_is_handed_back_when_no_patch_holds_a_crossing(mended_in_two_places, monkeypatch):
    shell, faces, V, F, here, there = mended_in_two_places
    monkeypatch.setattr(mc, "FIX_WHERE_CROSSED", True)
    assert mc.fix_self_intersections(shell, faces=np.zeros(0, int)) is None


def test_a_patch_where_walls_lie_on_each_other_is_kept(mended_in_two_places, monkeypatch):
    # (MeshFix takes such walls away, and they don't count as crossing: a split part had a hair of one put back)
    shell, faces, V, F, here, there = mended_in_two_places
    monkeypatch.setattr(mc, "FIX_WHERE_CROSSED", True)
    monkeypatch.setattr(walls, "doubled", lambda V_, F_: np.nonzero((F == there).any(axis=1))[0])
    out = mc.fix_self_intersections(shell, faces=faces)
    assert rows(out) == rows(Shell(moved(moved(V, here, 1e-3), there, 1e-3), F))


def test_a_patch_at_a_crossing_is_still_held_to_the_material_it_moves(mended_in_two_places, monkeypatch):
    shell, faces, V, F, here, there = mended_in_two_places
    monkeypatch.setattr(mc, "FIX_WHERE_CROSSED", True)
    monkeypatch.setattr(mc, "repair_shell_meshfix", lambda s, report=None: Shell(moved(V, here, 5.0), F))
    assert mc.fix_self_intersections(shell, faces=faces) is None


def test_it_follows_its_switch():      # (whether it stands on or not)
    assert mc.FIX_WHERE_CROSSED == (os.environ.get("DESIGN_FIX_WHERE_CROSSED") == "1")
