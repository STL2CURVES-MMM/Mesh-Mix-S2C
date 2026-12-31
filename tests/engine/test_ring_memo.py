"""The build judge's memory of which rounds have three rings (cad._simple_sag_let_off, 2026-12-26).

It knew a region and its surface by their addresses without holding them. A build round lets its regions go, the next
round's are made at the same addresses, and one with as many triangles got the old one's answer: chance decided it, so
one engine could write two different files. Where the address comes back is chance, so no test waits for it: what is
tested is what makes the wrong answer possible (the round let go, its address free; the triangles not in the key), and
that the switch takes both away. The shapes are made here; no mesh is stored."""
import os
import sys
import weakref

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from mmm import cad  # noqa: E402
from mmm.fitting import Cylinder  # noqa: E402


class _Seg:
    """What the let-off reads of a segmentation."""

    def __init__(self, V, F):
        self.V, self.F, self.tol, self.tol_mid = V, F, 1e-3, 2e-3


def _tube(rows, n, r=5.0, h=2.0):
    """A tube's corners on ``rows`` rings of n, and its triangles."""
    t = np.arange(n) * 2 * np.pi / n
    V = np.concatenate([np.c_[r * np.cos(t), r * np.sin(t), np.full(n, h * k)] for k in range(rows)])
    F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + i) for k in range(rows - 1) for i in range(n)]
    F += [(k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(rows - 1) for i in range(n)]
    return V, np.array(F)


def _two():
    """(mesh, a round's triangles on four rings, another's on two, as many of them)"""
    V4, F4 = _tube(4, 12)
    V2, F2 = _tube(2, 36)
    seg = _Seg(np.vstack([V4, V2 + [40.0, 0.0, 0.0]]), np.vstack([F4, F2 + len(V4)]))
    return seg, np.arange(len(F4)), np.arange(len(F4), len(F4) + len(F2))


def _round(x, tris):
    return cad.Region(Cylinder(np.array([x, 0.0, 0.0]), np.array([0.0, 0.0, 1.0]), 5.0), tris, 1.0)


def _let_off(seg, reg):
    """Whether a point a little off the round, well inside its triangle's own sag, is let off as the mesh's chord."""
    return bool(cad._simple_sag_let_off(seg, reg, np.asarray(reg.faces)[:1], np.array([1e-4]))[0])


@pytest.mark.parametrize("on", [True, False])
def test_a_round_asked_about_keeps_its_address(monkeypatch, on):
    """Off, the memory outlives the round, whose address is then free for another: the fault. On, it holds the round."""
    monkeypatch.setattr(cad, "_RING_HELD", on)
    seg, four, _ = _two()
    reg = _round(0.0, four)
    assert _let_off(seg, reg)
    prim = weakref.ref(reg.prim)
    del reg                                     # (the build round is over)
    assert len(seg._ring_memo) == 1
    assert (prim() is not None) is on


@pytest.mark.parametrize("on", [True, False])
def test_another_round_at_the_same_address_is_asked_about_afresh(monkeypatch, on):
    """The same two objects made another round, with as many triangles: what a new round at a freed address is. Off, it is
    given the answer of the old one, four rings for its two; if that no longer happens, the fault these tests are about is gone."""
    monkeypatch.setattr(cad, "_RING_HELD", on)
    seg, four, two = _two()
    reg = _round(0.0, four)
    assert _let_off(seg, reg)
    reg.faces, reg.prim.a = two, np.array([40.0, 0.0, 0.0])
    assert _let_off(seg, reg) is not on         # (two rings state nothing: never to be let off)


def test_the_same_question_is_answered_from_the_memory(monkeypatch):
    monkeypatch.setattr(cad.keptcheck, "ON", False)     # (the check mode asks again)
    monkeypatch.setattr(cad, "_RING_HELD", True)
    from mmm import stated
    asked, was = [], stated._rings
    monkeypatch.setattr(stated, "_rings", lambda *a: asked.append(1) or was(*a))
    seg, four, _ = _two()
    reg = _round(0.0, four)
    assert _let_off(seg, reg) and _let_off(seg, reg)
    assert len(asked) == 1
