"""EFF_FREEFORM_SHARED, EFF_BLENDS_LARGE and EFF_ROLLED_ONCE (blends.py), and inturn.py that shares the work out (2026-12-30): the freeform
areas and the narrow patches beside them are fitted ahead of their turn, and come out the same to the last bit, with no worker and with
several. The surfaces are made here; no mesh is stored."""
import os
import random
import subprocess
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import mms2c  # noqa: E402,F401
from mms2c import blends, features, freeform, inturn, workers  # noqa: E402
from mmm import keptcheck  # noqa: E402
from test_seeds_ahead import _blas_core, _fresh_workers  # noqa: E402
from oldway import old_way  # noqa: E402,F401  (each test turns its own switch on)

N = 36


def _waves():
    """(mesh, features, owner, unit): a rolling surface of N x N squares; some features of a few facets each on it, in rows, as patches of
    simple surfaces left over in a freeform area."""
    x, y = (g.ravel() for g in np.meshgrid(np.linspace(0, 30, N + 1), np.linspace(0, 30, N + 1)))
    z = 6.0 * np.sin(x / 3) * np.cos(y / 4) + 0.02 * x * y
    k = np.arange((N + 1) ** 2).reshape(N + 1, N + 1)
    a, b, c, d = (v.ravel() for v in (k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]))
    mesh = features.Mesh(np.c_[x, y, z], np.stack([np.c_[a, b, c], np.c_[a, c, d]], axis=1).reshape(-1, 3), np.arange(2 * N * N))
    fs = []
    for row in range(8, N, 9):
        for col in range(0, N, 6):
            facets = np.concatenate([[2 * (row * N + q), 2 * (row * N + q) + 1] for q in range(col, col + 6)])
            model = features.Revolved(np.zeros(3), np.array([1.0, 0, 0]), line=(5.0, 0.0))
            fs.append(features.Feature(model, "", "", True, "trimmed", facets, 0.0, 0.0, 0.0))
    owner = np.full(len(mesh.farea), -1)
    for i, f in enumerate(fs):
        owner[f.facets] = i
    return mesh, fs, owner, lambda f: [int(q) for q in fs[owner[f]].facets] if owner[f] >= 0 else [int(f)]


def _areas_of(mesh):
    """Blocks of whole rows: too wavy for one surface, so that they are halved, each beginning with a row of pieces."""
    rows = np.arange(len(mesh.farea)) // (2 * N)
    return [np.flatnonzero((rows >= lo) & (rows < hi)) for lo, hi in ((0, 8), (8, 17), (17, 26), (26, N))]


def _fit_areas(shared, monkeypatch):
    mesh, fs, owner, unit = _waves()
    monkeypatch.setattr(blends, "FREEFORM_SHARED", shared)
    areas = _areas_of(mesh)
    if shared:
        return blends._areas_fitted(mesh, areas, fs, owner, unit)
    return [p for area in areas for p in blends._freeform_pieces(mesh, area, unit)]


def _absorbed(shared, monkeypatch):
    mesh, fs, owner, unit = _waves()
    rows = np.arange(len(mesh.farea)) // (2 * N)
    cols = np.arange(len(mesh.farea)) % (2 * N) // 24
    pieces = [(np.flatnonzero((rows >= lo) & (rows < lo + 8) & (cols == c)), "a surface", 0.0) for lo in range(0, N, 9) for c in range(3)]
    monkeypatch.setattr(blends, "FREEFORM_SHARED", shared)
    monkeypatch.setattr(blends, "STRIP_DEG", 200)
    return blends._absorb_strips(mesh, fs, owner, pieces)


@pytest.fixture
def pool(monkeypatch):
    if "OPENBLAS_CORETYPE" not in os.environ:
        core = _blas_core()
        if core is None:
            pytest.skip("the workers can't be put on this process's BLAS kernel")
        monkeypatch.setenv("OPENBLAS_CORETYPE", core)

    monkeypatch.setattr(blends, "SHARED_FITS", 1)

    def start(n):
        _fresh_workers()
        if n:
            workers._cancel = False
            workers._start(n)
            assert workers.same_numbers(workers.get())
    yield start
    workers.stop()


@pytest.mark.parametrize("n", [0, 1, 2, 6])
def test_the_same_surfaces(n, pool, monkeypatch):
    """As a computer of one processor, of 4 (two workers) and of 8 (six) has them."""
    was = _fit_areas(False, monkeypatch), _absorbed(False, monkeypatch)
    assert len(was[0]) > 6 and sum(p[1] != "a surface" for p in was[1]) >= 2      # (areas halved; patches taken in)
    pool(n)
    for _ in range(2):
        got = _fit_areas(True, monkeypatch), _absorbed(True, monkeypatch)
        assert keptcheck.differs(was, got) is None


def test_the_workers_answers_are_used_and_hold(pool, monkeypatch):
    """With every job waited for, the check mode finds what the workers gave the same as what is worked out here."""
    was = _fit_areas(False, monkeypatch), _absorbed(False, monkeypatch)
    pool(2)
    monkeypatch.setattr(keptcheck, "ON", True)
    one = blends._Fits.submit

    def submit(self, *a):
        job = one(self, *a)
        job.exception()
        return job
    monkeypatch.setattr(blends._Fits, "submit", submit)
    assert keptcheck.differs(was, (_fit_areas(True, monkeypatch), _absorbed(True, monkeypatch))) is None
    counts = keptcheck.counts()
    for name in ("freeform areas ahead", "narrow patches beside freeform areas"):
        assert counts[name][0] and not counts[name][1]
    keptcheck.reset()


def test_workers_that_die_cost_nothing(pool, monkeypatch):
    was = _fit_areas(False, monkeypatch)
    pool(2)
    for p in list(workers.get()._processes.values()):
        p.terminate()
        p.join()
    assert keptcheck.differs(was, _fit_areas(True, monkeypatch)) is None


class _Job:
    """A worker's job that is done after a few looks, or can still be called back, as a made pool has it."""

    def __init__(self, rng, answer):
        self.left, self.answer, self.rng = rng.randrange(4), answer, rng

    def done(self):
        self.left -= 1
        return self.left < 0

    def cancel(self):
        return self.left >= 0 and self.rng.random() < 0.3

    def exception(self):
        return ValueError("made for the test") if self.answer == "fails" else None

    def result(self):
        return self.answer


@pytest.mark.parametrize("seed", range(40))
def test_in_turn_is_one_after_another(seed, monkeypatch):
    """Whatever is handed out when, comes back or fails: the same as in order. Each item takes numbers, if they are free."""
    monkeypatch.setattr(inturn.faults, "clean", lambda job: job.exception() is None)
    rng = random.Random(seed)
    items = [tuple(rng.sample(range(25), 3)) for _ in range(40)]

    def work(item, taken):
        return [q for q in item if q not in taken]

    def in_order():
        taken, out = set(), []
        for item in items:
            if item[0] not in taken:
                out.append((item, work(item, taken)))
                taken.update(out[-1][1][:2])
        return out
    taken, out, up = set(), [], rng.randrange(4)

    def settle(item, answer):
        out.append((item, work(item, taken) if answer is None else answer))
        taken.update(out[-1][1][:2])

    def submit(item):
        return _Job(rng, "fails" if rng.random() < 0.1 else work(item, taken)) if rng.random() < 0.9 else None
    inturn.gone_through(items, lambda item: item[0] in taken, submit, lambda item: work(item, taken) if rng.random() < 0.8 else None,
                        taken.isdisjoint, settle, lambda: up)
    assert out == in_order()


def test_the_areas_for_blends_start_from_the_same_facets(monkeypatch):
    mesh, fs, owner, unit = _waves()
    free = set(np.random.default_rng(2).permutation(len(mesh.farea))[:1500].tolist())
    mesh.farea = np.round(mesh.farea, 1)        # (many of one size)
    was = blends._regions(mesh, free, lambda a: [a], lambda a: owner[a])
    monkeypatch.setattr(blends, "BLENDS_LARGE", True)
    assert len(was) > 5 and len(set(mesh.farea.tolist())) < 100
    assert keptcheck.differs(was, blends._regions(mesh, free, lambda a: [a], lambda a: owner[a])) is None


def test_a_ball_between_two_walls(monkeypatch):
    rng = np.random.default_rng(1)
    walls = [features.Revolved(np.zeros(3), np.array([0, 0, 1.0]), line=(5.0, 0.0)), features.Revolved(np.array([1.0, 0, 3]), np.array([1.0, 0, 0]), line=(2.0, 0.3))]
    P, asked, local = rng.normal(size=(200, 3)) * 5, [0], features.Revolved.local
    monkeypatch.setattr(features.Revolved, "local", lambda self, p: (asked.__setitem__(0, asked[0] + 1), local(self, p))[1])
    was = blends._onto_spine(P, walls, [0.5, np.linspace(0.1, 2, 200)])
    before, asked[0] = asked[0], 0
    monkeypatch.setattr(blends, "ROLLED_ONCE", True)
    got = blends._onto_spine(P, walls, [0.5, np.linspace(0.1, 2, 200)])
    assert got.tobytes() == was.tobytes() and 2 * asked[0] == before


def test_a_net_s_bending_is_worked_out_once(monkeypatch):
    """EFF_BENDING_KEPT: the same surfaces, each size of net built once."""
    was = _fit_areas(False, monkeypatch)
    monkeypatch.setattr(freeform, "BENDING_KEPT", True)
    freeform._bending_kept.cache_clear()
    built, one = [], freeform._bending
    monkeypatch.setattr(freeform, "_bending", lambda *size: (built.append(size), one(*size))[1])
    assert keptcheck.differs(was, _fit_areas(False, monkeypatch)) is None and keptcheck.differs(was, _fit_areas(False, monkeypatch)) is None
    kept = [size for size in built if size[0] * size[1] <= freeform.BENDING_LARGEST]
    assert kept and len(kept) == len(set(kept))
    freeform._bending_kept.cache_clear()


@pytest.mark.parametrize("switch, name", [("EFF_FREEFORM_SHARED", "FREEFORM_SHARED"), ("EFF_BLENDS_LARGE", "BLENDS_LARGE"), ("EFF_ROLLED_ONCE", "ROLLED_ONCE"),
                                          ("EFF_BENDING_KEPT", "freeform.BENDING_KEPT")])
def test_the_switches(switch, name):
    code = f"import mms2c; from mms2c import blends, freeform; print({name if '.' in name else 'blends.' + name})"
    say = lambda v: subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=dict(os.environ, **{switch: v}), capture_output=True, text=True, check=True).stdout.split()[-1]       # noqa: E731
    assert (say("0"), say("1")) == ("False", "True")
