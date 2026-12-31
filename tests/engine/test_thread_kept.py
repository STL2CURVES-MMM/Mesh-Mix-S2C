"""A found thread's own surfaces are closed to the steps made for ordinary faces (DESIGN_THREAD_KEPT, mmm/threadkept.py)."""
from types import SimpleNamespace

import numpy as np
import pytest

import mms2c  # noqa: F401  (pins OpenBLAS before numpy is used)
from mmm import cad, stated, threadkept
from mmm import fitting as mfit
from mmm import meshio


@pytest.fixture
def kept(monkeypatch):
    monkeypatch.setattr(threadkept, "KEPT", True)


def band(r=5.0, own=True):
    p = mfit.Cylinder(np.zeros(3), np.array([0.0, 0.0, 1.0]), r)
    p.locked = True
    if own:
        p.thread_land = True
    return p


def flank():
    return SimpleNamespace(kind="freeform", locked=True, model=SimpleNamespace(kind="thread"))


def test_only_a_threads_surfaces_are_its_own(kept):
    other = SimpleNamespace(kind="freeform", locked=True, model=SimpleNamespace(kind="pipe"))
    regions = [SimpleNamespace(prim=p) for p in (band(), flank(), band(own=False), other)]
    assert threadkept.own_regions(regions).tolist() == [True, True, False, False, False]


def test_off_nothing_is_its_own(monkeypatch):
    monkeypatch.setattr(threadkept, "KEPT", False)
    assert not threadkept.own(band()) and not threadkept.own(flank())


def test_the_stated_rule_never_judges_a_threads_band(kept):
    assert not stated._simple(SimpleNamespace(prim=band()))
    assert stated._simple(SimpleNamespace(prim=band(own=False)))


def test_the_stated_rule_judges_it_with_the_switch_off(monkeypatch):
    monkeypatch.setattr(threadkept, "KEPT", False)
    assert stated._simple(SimpleNamespace(prim=band()))


def tube(r0, r1, n=48):
    """Two rows of triangles round z: the lower at radius r0, the upper's top ring at r1 (the ring between them is r0's)."""
    a = np.arange(n) * 2 * np.pi / n
    ring = lambda r, z: np.c_[r * np.cos(a), r * np.sin(a), np.full(n, z)]
    V = np.vstack([ring(r0, 0.0), ring(r0, 1.0), ring(r1, 2.0)])
    F = []
    for k in (0, 1):
        for i in range(n):
            j = (i + 1) % n
            F += [[k * n + i, k * n + j, (k + 1) * n + j], [k * n + i, (k + 1) * n + j, (k + 1) * n + i]]
    return V, np.array(F), n


@pytest.mark.parametrize("on", [True, False])
def test_the_border_step_moves_no_triangle_out_of_a_threads_band(monkeypatch, on):
    """The upper row stands nearer to the lower band's radius than to its own: taken with the switch off, kept with it on."""
    monkeypatch.setattr(threadkept, "KEPT", on)
    V, F, n = tube(5.0, 5.0)
    sh = meshio.Shell(V, F.astype(np.int64))
    seg = cad.Segmenter(sh.V, sh.F, sh.topo, 0.05)
    lab = np.repeat([0, 1], 2 * n)
    seg.label = lab.copy()
    seg.regions = [cad.Region(band(5.0), np.nonzero(lab == 0)[0], 1), cad.Region(band(5.04), np.nonzero(lab == 1)[0], 1)]
    seg._rebuild_regions = lambda *a, **k: None     # (only the moves are looked at)
    seg._refine()
    assert bool((seg.label == lab).all()) is on


class Flank:
    """A flank's surface as the steps see it: it stands `off` everything and faces up."""
    kind, rank, locked, dev = "freeform", 5, True, 0.0
    model = SimpleNamespace(kind="thread")

    def __init__(self, off=0.0):
        self.off = off

    def distance(self, P):
        return np.full(len(P), self.off)

    def normal(self, P):
        return np.tile([0.0, 0.0, 1.0], (len(P), 1))


def crest_and_flank(top, off=0.0):
    V, F, n = tube(5.0, top)
    sh = meshio.Shell(V, F.astype(np.int64))
    seg = cad.Segmenter(sh.V, sh.F, sh.topo, 0.05)
    seg.label = np.repeat([0, 1], 2 * n)
    seg.regions = [cad.Region(band(5.0), np.arange(2 * n), 1), cad.Region(Flank(off), np.arange(2 * n, 4 * n), 1)]
    return seg, n


def test_crest_triangles_in_a_flank_go_to_the_crest(kept):
    seg, n = crest_and_flank(5.0)
    assert threadkept.tidy_tips(seg) == 2 * n
    assert len({int(l) for l in seg.label}) == 1


def test_a_flanks_own_triangles_stay(kept):
    seg, _ = crest_and_flank(6.0)
    was = seg.label.copy()
    assert threadkept.tidy_tips(seg) == 0 and (seg.label == was).all()


def test_off_no_triangle_changes_hands(monkeypatch):
    monkeypatch.setattr(threadkept, "KEPT", False)
    seg, _ = crest_and_flank(5.0)
    assert threadkept.tidy_tips(seg) == 0


def test_a_face_that_strays_as_its_reading_does_is_not_refitted(kept):
    seg, _ = crest_and_flank(6.0, off=0.01)
    ask = lambda worst: threadkept.off_as_read(seg, seg.label, seg.regions, {1}, {1: worst}, 0.005)
    assert ask(0.014) == {1}        # (as far as the reading, and what the check allows)
    assert ask(0.1) == set()        # (further: the build went wrong, and it is refitted as before)
