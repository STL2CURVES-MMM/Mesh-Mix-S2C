"""The seed loops made cheaper (2026-12-30): answers kept from one segmentation to the next (EFF_SEEDS_KEPT, mmm/seedkeep.py), the known axes gathered on
(EFF_AXES_GROW), and no fit made twice for one seed (EFF_FIT_ONCE). Each must give the segmentation the plain loops give, whatever the number of workers."""
import os

import numpy as np
import pytest

from mms2c import workers
from mmm import cad, fitting, keptcheck, seedkeep
from mmm.pipeline import auto_tolerance
from mmm.report import NULL
from test_seeds_ahead import _blas_core, _fresh_workers, _hold_patches, _part, _wave, _wave_holed
from oldway import old_way  # noqa: E402,F401  (each test turns its own switch on)

SHAPES = [(_part, "1", False), (_wave, "1", True), (_wave_holed, "0", False)]


def segmented(sh, monkeypatch, ahead=False, held=False):
    """(the segmenter after run, the fingerprints after each loop)"""
    hashes = []
    with monkeypatch.context() as mp:
        mp.setattr(cad, "_SEEDS_AHEAD", ahead)
        mp.setattr(cad, "_CLAIM_POOL", False)
        mp.setattr(cad, "_CLAIM_OPEN", held)
        mp.setattr(cad, "SEEDS_AHEAD_MIN", 8)
        mp.setattr(cad, "CLAIM_POOL_SEEDS", 8)
        mp.setattr(cad.Segmenter, "_seeds_note", lambda self, name, how, since: hashes.append((name, how, self._seg_hash())))
        seg = cad.Segmenter(sh.V, sh.F, sh.topo, auto_tolerance(float(np.linalg.norm(sh.V.max(0) - sh.V.min(0))), "cad", 0.9), NULL)
        if held:
            _hold_patches(seg)
        seg.run()
    return seg, hashes


def same(a, b):
    assert [(n, h) for n, _, h in a[1]] == [(n, h) for n, _, h in b[1]]
    assert np.array_equal(a[0].label, b[0].label) and a[0]._seg_hash() == b[0]._seg_hash()


@pytest.fixture
def pool(monkeypatch):
    """start(n): n workers whose numbers are this process's"""
    if "OPENBLAS_CORETYPE" not in os.environ:
        core = _blas_core()
        if core is None:
            pytest.skip("the workers can't be put on this process's BLAS kernel")
        monkeypatch.setenv("OPENBLAS_CORETYPE", core)

    def start(n):
        _fresh_workers()
        monkeypatch.setattr(workers, "WORKERS", n)
        if n > 1:
            workers.start(1000)
            if workers.get() is None:
                pytest.skip("no worker processes here (too little free memory)")
    yield start
    workers.stop()


@pytest.fixture(autouse=True)
def nothing_kept():
    seedkeep.forget()
    seedkeep.counted.of.clear()
    yield
    seedkeep.forget()


@pytest.mark.parametrize("shape,tiers,held", SHAPES)
def test_a_second_segmentation_solves_no_seed_again(shape, tiers, held, monkeypatch):
    monkeypatch.setenv("DESIGN_TIERS", tiers)
    sh = shape()
    plain = segmented(sh, monkeypatch, held=held)
    monkeypatch.setattr(seedkeep, "ON", True)
    same(segmented(sh, monkeypatch, held=held), plain)
    solved = []
    real = cad.Segmenter._decide_seed
    monkeypatch.setattr(cad.Segmenter, "_decide_seed", lambda self, *a, **k: solved.append(1) or real(self, *a, **k))
    second = segmented(sh, monkeypatch, held=held)
    same(second, plain)
    # (the sweeps' own seeds aren't kept)
    assert seedkeep.counted.of["found"] > 20 and len(solved) < 0.1 * seedkeep.counted.of["put"]


def test_marks_on_a_surface_do_not_reach_the_next(monkeypatch):
    monkeypatch.setenv("DESIGN_TIERS", "0")
    monkeypatch.setattr(seedkeep, "ON", True)
    sh = _part()
    a, _ = segmented(sh, monkeypatch)
    for r in a.regions:
        r.prim.exact = "marked"
        r.faces[:] = 0
    b = segmented(sh, monkeypatch)
    seedkeep.forget()
    same(b, segmented(sh, monkeypatch))
    assert not any(getattr(r.prim, "exact", None) == "marked" for r in b[0].regions)


def test_other_limits_are_another_question(monkeypatch):
    """an accuracy set anew, a limit changed, a mesh moved by a hair: nothing kept is used"""
    monkeypatch.setenv("DESIGN_TIERS", "0")
    sh = _part()
    seg = segmented(sh, monkeypatch)[0]
    was = seedkeep.fingerprint(seg, cad._SEEDS_NOT_SHARED)
    assert was == seedkeep.fingerprint(seg, cad._SEEDS_NOT_SHARED)
    with monkeypatch.context() as mp:
        mp.setattr(cad, "SEED_ON_CURVE", cad.SEED_ON_CURVE * 2)
        assert seedkeep.fingerprint(seg, cad._SEEDS_NOT_SHARED) != was
    seg.no_turn = [np.arange(3)]
    assert seedkeep.fingerprint(seg, cad._SEEDS_NOT_SHARED) == was
    seg.V = seg.V.copy()
    seg.V[0, 0] = np.nextafter(seg.V[0, 0], np.inf)
    assert seedkeep.fingerprint(seg, cad._SEEDS_NOT_SHARED) != was


def test_what_the_fingerprint_leaves_out_is_not_read(monkeypatch):
    """the marks named in NOT_ASKED are never touched while a seed is solved"""
    monkeypatch.setenv("DESIGN_TIERS", "1")

    class Refuses:
        def _no(self, *a, **k):
            raise AssertionError("a seed read a field that its fingerprint leaves out")
        __iter__ = __len__ = __getitem__ = __bool__ = __call__ = __eq__ = __array__ = __or__ = __and__ = __invert__ = _no
        __hash__ = None
    marks = {"ask_first", "no_turn", "tier1", "_stated_opened", "patch_evidence", "patch_seed_src", "_turned_answers", "_t1_held"}
    assert marks <= seedkeep.NOT_ASKED
    real = cad.Segmenter._decide_seed

    def watched(self, *a, **k):
        was = {n: self.__dict__[n] for n in marks if n in self.__dict__}
        self.__dict__.update({n: Refuses() for n in marks})
        try:
            return real(self, *a, **k)
        finally:
            for n in marks:
                del self.__dict__[n]
            self.__dict__.update(was)
    for shape in (_part, lambda: _wave(8, 6)):
        plain = segmented(shape(), monkeypatch)
        with monkeypatch.context() as mp:
            mp.setattr(cad.Segmenter, "_decide_seed", watched)
            same(segmented(shape(), monkeypatch), plain)


def test_the_known_axes_are_gathered_on(monkeypatch):
    """the same axes after every seed, and the regions read once each and not once for every seed after them"""
    monkeypatch.setenv("DESIGN_TIERS", "0")
    sh = _wave_holed()
    read = [0]
    real = cad.Segmenter._axes_from

    def counted(self, out, regions):
        read[0] += len(regions)
        return real(self, out, regions)
    monkeypatch.setattr(cad.Segmenter, "_axes_from", counted)
    monkeypatch.setattr(cad, "_AXES_GROW", False)
    old, many = segmented(sh, monkeypatch), read[0]
    read[0] = 0
    monkeypatch.setattr(cad, "_AXES_GROW", True)
    same(segmented(sh, monkeypatch), old)
    assert read[0] < many / 5
    monkeypatch.setattr(keptcheck, "ON", True)
    keptcheck.reset()
    segmented(sh, monkeypatch)
    asked, differed = keptcheck.counts()["known axes"]
    keptcheck.reset()
    assert asked > 20 and differed == 0


def fit_once(monkeypatch):
    monkeypatch.setattr(fitting, "FIT_ONCE", True)
    for cls in fitting.CURVED:
        monkeypatch.setattr(cls, "fit", fitting._fit_once(cls))


def test_no_fit_is_made_twice_for_one_seed(monkeypatch):
    monkeypatch.setenv("DESIGN_TIERS", "1")
    sh = _part()
    made = [0]
    for cls in (fitting.Cylinder, fitting.Cone):
        def counted(*a, _real=cls.fit, **k):
            made[0] += 1
            return _real(*a, **k)
        monkeypatch.setattr(cls, "fit", staticmethod(counted))
    old, many = segmented(sh, monkeypatch), made[0]
    made[0] = 0
    fit_once(monkeypatch)
    same(segmented(sh, monkeypatch), old)
    assert made[0] < 0.85 * many


def test_a_fit_handed_out_twice_is_two_surfaces(monkeypatch):
    fit_once(monkeypatch)
    a = np.linspace(0, 5, 40)
    N = np.c_[np.cos(a), np.sin(a), 0 * a]
    P = 3 * N + np.c_[0 * a, 0 * a, np.tile([0.0, 1, 2, 3], 10)]
    with fitting.once():
        x, y = fitting.Cylinder.fit(P, N), fitting.Cylinder.fit(P, N)
        x.designed = True
        x.a[:] = 7
        z = fitting.Cylinder.fit(P, N)
        assert x is not y and y.r == z.r and np.array_equal(y.a, z.a) and not hasattr(z, "designed")
        assert fitting.Cylinder.fit(P[:4], N[:4]) is None and fitting.Cylinder.fit(P[:4], N[:4]) is None
    assert fitting._made is None


@pytest.mark.parametrize("shape,tiers,held", SHAPES)
def test_one_four_and_eight_processes_give_the_same(shape, tiers, held, monkeypatch, pool):
    """all of it on, with this process alone, with 3 workers and with 7: twice each, so that the second time answers are kept"""
    monkeypatch.setenv("DESIGN_TIERS", tiers)
    sh = shape()
    plain = segmented(sh, monkeypatch, held=held)
    monkeypatch.setattr(cad, "_AXES_GROW", True)
    monkeypatch.setattr(seedkeep, "ON", True)
    fit_once(monkeypatch)
    for n in (1, 3, 7):
        pool(n)
        seedkeep.forget()
        for _ in range(2):
            got = segmented(sh, monkeypatch, ahead=n > 1, held=held)
            same(got, plain)
        assert n == 1 or "ahead" in {how for _, how, _ in got[1]}


def test_two_files_at_once_share_the_memory(monkeypatch):
    """each told of the other, two engines that start together take no more than one would"""
    monkeypatch.setattr(workers, "WORKERS", 14)
    monkeypatch.setattr(workers, "_free_memory", lambda: 6 * 2**30)

    def took(share):
        monkeypatch.setattr(workers, "MEMORY_SHARE", share)
        n = workers._workers_for(50000)
        return n, n * (workers.WORKER_MB * 2**20 + workers.WORKER_KB * 2**10 * 50000) + workers.MAIN_KB * 2**10 * 50000
    for said, files in (("", 1), ("2", 2), ("3", 3), ("0", 1), ("many", 1)):
        monkeypatch.setenv("MM_S2C_FILES_AT_ONCE", said)
        assert workers._files_at_once() == files
        n, b = took(0.75 / files)
        assert files * b <= 0.75 * 6 * 2**30
        assert n >= 1


def test_two_functions_are_never_taken_for_one():
    """They show nothing of what they do: a field that held one would let a kept answer pass for another segmenter's."""
    import hashlib

    def told(v):
        h = hashlib.blake2b()
        seedkeep._feed(h, v)
        return h.digest()
    two, three = ((lambda k: lambda x: x * k)(k) for k in (2, 3))
    assert told([two]) != told([three])
    assert told([2, "a"]) == told([2, "a"])
