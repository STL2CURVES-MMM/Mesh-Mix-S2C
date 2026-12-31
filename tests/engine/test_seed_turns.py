"""The surface passes shared out in small turns (EFF_SEED_TURNS, seedturns.py), or as before from fewer facets on (EFF_SEED_FEWER) and with the fits handed
back (EFF_SEED_FITS); and the thread search's axes tested ahead of their turn (EFF_AXES_AHEAD, axesahead.py). 2026-12-30. Speed only: whatever was handed out
when, and to however many processes, the same comes out to the last bit. The parts are made here; no mesh is stored."""
import concurrent.futures
import math
import os
import random
import subprocess
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
m3 = pytest.importorskip("manifold3d")

import mms2c  # noqa: E402,F401
from mms2c import axesahead, features, screws, seedturns, workers  # noqa: E402
from mmm import keptcheck  # noqa: E402
from test_seeds_ahead import _blas_core, _fresh_workers  # noqa: E402
from oldway import old_way  # noqa: E402,F401  (each test turns its own switch on)

OFF = {(features, "SEED_FEWER"): False, (features, "SEED_FITS"): False, (seedturns, "ON"): False, (axesahead, "ON"): False}
WAYS = {"fewer": {(features, "SEED_FEWER"): True}, "fits": {(features, "SEED_FEWER"): True, (features, "SEED_FITS"): True}, "turns": {(seedturns, "ON"): True}}
_KEPT = {}


def _way(monkeypatch, *names, fewest=8):
    for (m, k), v in {**OFF, **{x: v for n in names for x, v in WAYS[n].items()}}.items():
        monkeypatch.setattr(m, k, v)
    monkeypatch.setenv("EFF_SEED_FITS", str(int("fits" in names)))      # (read by the workers as they start)
    monkeypatch.setattr(features, "FEWER_FACETS", fewest)
    monkeypatch.setattr(features, "FEWER_SLICE", 25)
    monkeypatch.setattr(seedturns, "ALONE_S", 0.0)
    monkeypatch.setattr(seedturns, "FIRST_S", 0.0)


def _part():
    """A plate with round corners, its rims rounded by a coarse ball: many small rounds side by side, tried again and again from other seeds."""
    if "part" not in _KEPT:
        ball = m3.Manifold.sphere(2.0, 20)
        rim = [(x * 16 + 5 * math.cos(t), y * 10 + 5 * math.sin(t)) for x, y, at in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3))
               for t in (at + np.linspace(0, 1, 7)) * math.pi / 2]
        mm = m3.Manifold.batch_hull([ball.translate([x, y, z]) for x, y in rim for z in (0.0, 4.0)]).to_mesh()
        _KEPT["part"] = np.asarray(mm.vert_properties, float)[:, :3], np.asarray(mm.tri_verts, np.int64)
    return _KEPT["part"]


def _passes(monkeypatch):
    """What every pass of an analysis was given and gave, one after another in this process: the plain way."""
    if "passes" not in _KEPT:
        with monkeypatch.context() as m:
            _way(m)
            given, one = [], features._seed_pass

            def noted(mesh, regions, how):
                was = [(r.free.copy(), r.explored.copy(), dict(r.__dict__.get("tube_fits", {}))) for r in regions]
                found = one(mesh, regions, how)
                given.append((mesh, regions, how, was, found, [(r.free.copy(), r.explored.copy()) for r in regions]))
                return found
            m.setattr(features, "_seed_pass", noted)
            features.analyze(*_part())
        _KEPT["passes"] = [g for g in given if sum(int(w[0].sum()) for w in g[3]) >= 8]
    return _KEPT["passes"]


def _again(given):
    """The same pass once more, in the way switched on: does the same come out?"""
    mesh, regions, how, was, found, left = given
    for r, (free, explored, fits) in zip(regions, was):
        r.free[:], r.explored[:], r.tube_fits = free, explored, dict(fits)
    got = features._seed_pass(mesh, regions, how)
    assert keptcheck.differs(got, found) is None, keptcheck.differs(got, found)
    for r, (free, explored) in zip(regions, left):
        assert (r.free == free).all() and (r.explored == explored).all()


class _Late(concurrent.futures.Future):
    """A job of the made pool: worked out in this process, and there after it was asked for a random number of times."""

    def __init__(self, dice, f, a):
        super().__init__()
        self.wait, self.f, self.a = dice.randrange(0, 12), f, a

    def done(self):
        if not super().done():
            self.wait -= 1
            if self.wait < 0:
                self.now()
        return super().done()

    def now(self):
        if not super().done():
            try:
                self.set_result(self.f(*self.a))
            except Exception as e:      # not engine work
                self.set_exception(e)

    def result(self, timeout=None):
        self.now()
        return super().result()

    def exception(self, timeout=None):
        self.now()
        return super().exception()

    def cancel(self):
        return False


class _Made:
    """A pool of `n` whose answers come in any order."""
    _same_numbers = True

    def __init__(self, seed, n):
        self.dice, self._processes, self.jobs = random.Random(seed), dict.fromkeys(range(n)), []

    def submit(self, f, *a):
        self.jobs.append(_Late(self.dice, f, a))
        return self.jobs[-1]


def _unshared():
    """The files shared in the test before went with its workers."""
    seedturns.forget()
    for g in _KEPT.get("passes", ()):
        g[0].__dict__.pop("shared_as", None)


@pytest.fixture
def made(monkeypatch):
    def start(seed, n):
        _unshared()
        pool = _Made(seed, n)
        monkeypatch.setattr(workers, "get", lambda wait=True: pool)
        monkeypatch.setattr(seedturns.concurrent.futures, "wait", lambda jobs, return_when=None: pool.dice.choice(sorted(jobs, key=id)).now())
        return pool
    yield start
    seedturns.forget()


@pytest.fixture
def pool(monkeypatch):
    if "OPENBLAS_CORETYPE" not in os.environ:
        core = _blas_core()
        if core is None:
            pytest.skip("the workers can't be put on this process's BLAS kernel")
        monkeypatch.setenv("OPENBLAS_CORETYPE", core)

    def start(n):
        _fresh_workers()
        _unshared()
        workers._cancel = False
        workers._start(n)
        p = workers.get()
        assert p is not None and workers.same_numbers(p)
        jobs, submit = [], p.submit
        p.submit = lambda *a: (jobs.append(submit(*a)), jobs[-1])[1]
        return jobs
    yield start
    seedturns.forget()
    workers.stop()


def test_the_part_gives_the_passes_something_to_do(monkeypatch):
    given = _passes(monkeypatch)
    assert {g[2][0] for g in given} == {"pairs", "axis"} and any(g[2][0] == "pairs" and g[2][1] is not None for g in given)
    assert sum(len(g[4]) for g in given) >= 10


@pytest.mark.parametrize("seed", range(6))
def test_whatever_comes_when_the_same_comes_out(seed, monkeypatch, made):
    dice = random.Random(1000 + seed)
    given = _passes(monkeypatch)
    _way(monkeypatch, "turns")
    monkeypatch.setattr(seedturns, "TURN_S", dice.choice([0.001, 0.01, 0.05, 0.5]))
    monkeypatch.setattr(seedturns, "HERE_S", dice.choice([0.0, 0.002, 0.03]))
    monkeypatch.setattr(seedturns, "FIRST_FACETS", dice.choice([1, 5, 40]))
    pool = made(seed, dice.choice([1, 2, 6, 14]))
    for g in given:
        _again(g)
    assert len(pool.jobs) > len(given)


@pytest.mark.parametrize("n", [1, 2, 6])
@pytest.mark.parametrize("way", list(WAYS))
def test_the_same_with_one_worker_two_and_six(n, way, monkeypatch, pool):
    given = _passes(monkeypatch)
    _way(monkeypatch, way)
    jobs = pool(n)
    for g in given:
        _again(g)
    assert len(jobs) >= len(given)


@pytest.mark.parametrize("way", list(WAYS))
def test_without_workers_or_with_others_numbers_all_is_done_here(way, monkeypatch, made):
    given = _passes(monkeypatch)
    _way(monkeypatch, way)
    pool = made(1, 4)
    pool._same_numbers = False
    for g in given:
        _again(g)
    assert not pool.jobs
    monkeypatch.setattr(workers, "get", lambda wait=True: None)
    for g in given:
        _again(g)


def test_few_facets_are_not_shared(monkeypatch, made):
    given = _passes(monkeypatch)
    _way(monkeypatch, "turns", "fewer", fewest=10**6)
    pool = made(1, 4)
    for g in given:
        _again(g)
    assert not pool.jobs


@pytest.mark.parametrize("way", ["fits", "turns"])
def test_the_fits_come_back_and_are_not_made_again(way, monkeypatch, made):
    given = _passes(monkeypatch)
    first = next(g for g in given if g[2][0] == "pairs")
    _way(monkeypatch, way)
    if way == "fits":           # (the older way shares out no small region)
        monkeypatch.setattr(features, "FEWER_SLICE", 10)
    made(3, 4)
    _again(first)
    mine = sum(len(r.tube_fits) for r in first[1])
    assert mine
    fitted, one = [], features._tube_through
    monkeypatch.setattr(features, "_tube_through", lambda *a: (fitted.append(a), one(*a))[1])
    mesh, regions, how, was, _, _ = first
    for r, (free, explored, _) in zip(regions, was):
        r.free[:], r.explored[:] = free, explored
    features._seed_pass(mesh, regions, how)
    assert len(fitted) < mine / 5         # (a seed tried from another state than the last time may ask for another neighbourhood)


def test_a_pass_too_short_to_share_stays_here(monkeypatch, made):
    """What sharing costs the first time grows with the mesh: a pass that wouldn't save as much is gone through here, with the same result."""
    first = next(g for g in _passes(monkeypatch) if g[2][0] == "pairs")
    _way(monkeypatch, "turns")
    pool, out = made(3, 4), []
    one = pool.submit
    monkeypatch.setattr(pool, "submit", lambda *a: (out.append(1), one(*a))[1], raising=False)
    monkeypatch.setattr(seedturns, "FIRST_S", 1e3)
    _again(first)
    assert not out
    seedturns.forget()
    monkeypatch.setattr(seedturns, "FIRST_S", 0.0)
    _again(first)
    assert out


def _fails(*a):
    raise RuntimeError("made for the test")


def test_a_worker_that_fails_or_dies_costs_nothing(monkeypatch, pool):
    given = _passes(monkeypatch)
    pool(2)
    _way(monkeypatch, "turns")
    with monkeypatch.context() as m:
        m.setattr(seedturns, "_turn_job", _fails)
        for g in given:
            _again(g)
    for p in list(workers.get()._processes.values()):
        p.terminate()
        p.join()
    for g in given:
        _again(g)


def test_the_check_mode_finds_nothing_and_sees_a_wrong_answer(monkeypatch, made):
    given = _passes(monkeypatch)
    _way(monkeypatch, "turns")
    monkeypatch.setattr(seedturns, "HERE_S", 0.0)
    monkeypatch.setattr(seedturns, "TURN_S", 0.01)          # (or the main process gets through it all by itself)
    monkeypatch.setattr(keptcheck, "ON", True)
    keptcheck.reset()
    made(5, 3)
    for g in given:
        _again(g)
    asked, differed = keptcheck.counts()["surface seeds ahead"]
    assert asked and not differed and not keptcheck.counts().get("tubes through a neighbourhood", (0, 0))[1]
    keptcheck.reset()
    one = seedturns._turn_job
    def wrong(*a):
        return [({ij: (None, reads, stood, []) for ij, (_, reads, stood, _) in got.items()}, fits, s) for got, fits, s in one(*a)]
    monkeypatch.setattr(seedturns, "_turn_job", wrong)
    for g in given:
        try:
            _again(g)
        except AssertionError:
            pass
    assert keptcheck.counts()["surface seeds ahead"][1]
    keptcheck.reset()


def test_nothing_shared_is_left(monkeypatch, pool):
    given = _passes(monkeypatch)
    pool(2)
    _way(monkeypatch, "turns")
    for g in given:
        _again(g)
    seedturns.forget()
    assert not [f for f in workers._files if f not in {g[0].__dict__.get("shared_as") for g in given}]


# --- the thread search ------------------------------------------------------

def _threaded():
    """Two threaded rods and three ringed ones, each leaning its own way: axes with a thread and without."""
    if "rod" not in _KEPT:
        from test_screws import threaded

        def ringed(r):
            mm = m3.Manifold()
            for i in range(4):
                mm += m3.Manifold.cylinder(1.0, r, r + 0.7, 64).translate([0, 0, 2 * i]) + m3.Manifold.cylinder(1.0, r + 0.7, r, 64).translate([0, 0, 2 * i + 1])
            mm = mm.to_mesh()
            return np.asarray(mm.vert_properties, float)[:, :3], np.asarray(mm.tri_verts, np.int64)
        parts, at = [], 0
        for V, F in [threaded(lead=2.0, turns=6.0)] + [ringed(r) for r in (3.0, 4.0, 5.0)] + [threaded(lead=1.5, turns=5.0, core=5.2, major=6.0)]:
            V = np.asarray(V, float).copy()
            t = 0.2 * at
            V = V @ np.array([[1, 0, 0], [0, math.cos(t), math.sin(t)], [0, -math.sin(t), math.cos(t)]]) + [30.0 * at, 0, 0]
            parts.append((V, np.asarray(F)))
            at += 1
        n = np.cumsum([0] + [len(V) for V, _ in parts])
        _KEPT["rod"] = np.vstack([V for V, _ in parts]), np.vstack([F + k for (_, F), k in zip(parts, n)])
    return _KEPT["rod"]


def _rows(monkeypatch):
    if "rows" not in _KEPT:
        with monkeypatch.context() as m:
            _way(m)
            axes, one = [], screws._axis_read
            m.setattr(screws, "_axis_read", lambda *a: (axes.append(one(*a)), axes[-1])[1])
            _KEPT["rows"] = screws.motions(*_threaded())[1], axes
    return _KEPT["rows"]


def test_the_rods_have_axes_with_a_thread_and_without(monkeypatch):
    rows, axes = _rows(monkeypatch)
    assert len(rows) >= 2 and sum(bool(r) for r, _ in axes) >= 2 and sum(not r for r, _ in axes) >= 2


def test_an_axis_that_draws_takes_the_stream_on_by_what_is_reckoned():
    """gone_through moves the stream without drawing: three numbers a point, as screws.points draws them."""
    V, F = _threaded()
    a, b = np.random.default_rng(5), np.random.default_rng(5)
    for n in (screws.TEST_POINTS, screws.SCAN_POINTS):
        screws.points(V, F, a, n)
    b.bit_generator.advance(3 * (screws.TEST_POINTS + screws.SCAN_POINTS))
    assert a.bit_generator.state["state"] == b.bit_generator.state["state"]


@pytest.mark.parametrize("seed", range(4))
def test_axes_ahead_give_the_same_threads(seed, monkeypatch, made):
    rows, axes = _rows(monkeypatch)
    _way(monkeypatch)
    monkeypatch.setattr(axesahead, "ON", True)
    pool = made(seed, (1, 2, 6, 14)[seed])
    monkeypatch.setattr(screws, "_THREAD_POOL", False)
    got = screws.motions(*_threaded())[1]
    assert keptcheck.differs(got, rows) is None, keptcheck.differs(got, rows)
    assert pool.jobs


@pytest.mark.parametrize("n", [1, 2, 6])
def test_axes_ahead_with_one_worker_two_and_six(n, monkeypatch, pool):
    rows, _ = _rows(monkeypatch)
    jobs = pool(n)
    _way(monkeypatch)
    monkeypatch.setattr(axesahead, "ON", True)
    got = screws.motions(*_threaded())[1]
    assert keptcheck.differs(got, rows) is None, keptcheck.differs(got, rows)
    assert jobs


def test_axes_without_workers_and_with_a_failing_one(monkeypatch, made):
    rows, _ = _rows(monkeypatch)
    _way(monkeypatch)
    monkeypatch.setattr(axesahead, "ON", True)
    made(1, 3)
    monkeypatch.setattr(axesahead, "_axis_job", _fails)
    assert keptcheck.differs(screws.motions(*_threaded())[1], rows) is None
    monkeypatch.setattr(workers, "get", lambda wait=True: None)
    assert keptcheck.differs(screws.motions(*_threaded())[1], rows) is None


def test_the_switches():
    """Read from the environment, and only "1" turns them on."""
    code = ("import mms2c; from mms2c import features as f, seedturns as s, axesahead as a; print(f.SEED_FEWER, f.SEED_FITS, s.ON, a.ON)")
    names = "EFF_SEED_FEWER", "EFF_SEED_FITS", "EFF_SEED_TURNS", "EFF_AXES_AHEAD"
    clean = dict(os.environ, **dict.fromkeys(names, "0"))
    say = lambda e: subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=e, capture_output=True, text=True, check=True).stdout.split()[-4:]       # noqa: E731
    assert say(clean) == ["False"] * 4 and say(dict(clean, **dict.fromkeys(names, "1"))) == ["True"] * 4
