"""EFF_FILLETS_LARGE and EFF_FILLETS_SHARED (fillets.py, fillettries.py; 2026-12-30): the search for rounded edges between flat faces judges a
long border before it goes through the mesh, and makes its tries in the worker processes; the fillets are the same to the last bit, with no
worker and with several. The parts are made here; no mesh is stored."""
import copy
import math
import os
import subprocess
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
m3 = pytest.importorskip("manifold3d")

import mms2c  # noqa: E402,F401
from mms2c import features, fillets, fillettries, workers  # noqa: E402
from mmm import keptcheck  # noqa: E402
from test_fillet_keep import _bits, _part  # noqa: E402
from test_seeds_ahead import _blas_core, _fresh_workers  # noqa: E402
from oldway import old_way  # noqa: E402,F401  (each test turns its own switch on)

_ASKED = {}


def _turned(steps):
    """A disc and a post standing on a plate, both finely cut: the walls are tall strips that each count as a face, and the plate's top
    has a border of as many facets. No edge is rounded, and the post's top is domed, so that there is much small stuff to go through."""
    post = m3.Manifold.cylinder(30.0, 12.0, circular_segments=steps) + (m3.Manifold.sphere(12.0, steps // 2).translate([0.0, 0.0, 30.0]))
    p = m3.Manifold.cube([44.0, 44.0, 3.0]).translate([-22.0, -22.0, -3.0]) + (post - m3.Manifold.cube([60.0, 60.0, 30.0], True).translate([0.0, 0.0, -15.0]))
    mm = p.to_mesh()
    return np.asarray(mm.vert_properties, dtype=float)[:, :3], np.asarray(mm.tri_verts, dtype=np.int64)


def _asked(name):
    """What analyze asks of fillets.find on this part, and what comes out with both switches off, worked out once."""
    if name == "turned" and name not in _ASKED:
        # (asked directly: analyze takes the walls whole before it comes to this)
        mesh = features.Mesh(*_turned(220))
        features._mesh_tol = 2e-4
        got = fillets.find(mesh, [])
        _ASKED[name] = mesh, [], ((), {}), _bits(got), len(got), features._mesh_tol
    if name not in _ASKED:
        real, seen = fillets.find, []

        def find(mesh, regions, *a, **k):
            asked = copy.deepcopy(a), copy.deepcopy(k)
            got = real(mesh, regions, *a, **k)
            seen.append((mesh, regions, asked, _bits(got), len(got), features._mesh_tol))
            return got
        fillets.find = find
        try:
            features.analyze(*_part(name))
        finally:
            fillets.find = real
        _ASKED[name] = seen[0]
    return _ASKED[name]


def _run(name):
    mesh, regions, (a, k), _, _, tol = _asked(name)
    features._mesh_tol = tol
    return _bits(fillets.find(mesh, regions, *copy.deepcopy(a), **copy.deepcopy(k)))


@pytest.fixture(autouse=True)
def _keep(monkeypatch):
    monkeypatch.setattr(fillets, "KEEP", True)


@pytest.mark.parametrize("shared", [False, True])
@pytest.mark.parametrize("name", [2, 11, "turned"])
def test_the_same_fillets_on_one_core(name, shared, monkeypatch):
    was = _asked(name)
    monkeypatch.setattr(workers, "_pool", None)
    monkeypatch.setattr(fillets, "LARGE", True)
    monkeypatch.setattr(fillets, "SHARED", shared)
    assert _run(name) == was[3]
    assert was[4] >= 1 or name == "turned"


def _looked_at(name, monkeypatch, large):
    """Facets whose corners are gathered in the search."""
    n, one = [0], fillets._Corners._of
    with monkeypatch.context() as m:
        m.setattr(fillets._Corners, "_of", lambda self, gs: (n.__setitem__(0, n[0] + len(gs)), one(self, gs))[1])
        m.setattr(fillets, "LARGE", large)
        _run(name)
    return n[0]


def test_a_long_border_is_judged_first(monkeypatch):
    """On the finely cut wall far fewer facets are looked at."""
    assert _looked_at("turned", monkeypatch, True) < 0.5 * _looked_at("turned", monkeypatch, False)


def test_reached_in_one_go(monkeypatch):
    """What can be reached over the whole mesh in one go is what a search ring by ring reaches."""
    mesh = _asked(11)[0]
    nbrs = fillets._adjacency(mesh)
    corners, rng = fillets._Corners(mesh), np.random.default_rng(3)
    for share in (0.3, 0.6, 0.9):
        ok = rng.random(len(nbrs)) < share
        start = np.flatnonzero(ok)[:3]
        reached, stack = set(start.tolist()), start.tolist()
        while stack:
            for h in nbrs[stack.pop()]:
                if ok[h] and h not in reached:
                    reached.add(int(h))
                    stack.append(h)
        assert set(np.flatnonzero(corners.joined(nbrs, ok, start)).tolist()) == reached


def test_the_second_round_asks_only_what_changed(monkeypatch):
    """Without a worker too, a pair that came to nothing is not tried again when nothing it leaned on has changed."""
    monkeypatch.setattr(workers, "_pool", None)
    n, one = [0], fillets._fillet
    monkeypatch.setattr(fillets, "_fillet", lambda *a: (n.__setitem__(0, n[0] + 1), one(*a))[1])
    _run(11)
    before, n[0] = n[0], 0
    monkeypatch.setattr(fillets, "SHARED", True)
    assert _run(11) == _asked(11)[3]
    assert n[0] < 0.75 * before


@pytest.fixture
def pool(monkeypatch):
    """Starts a pool of a given size on this process's arithmetic, everything shared out however small; the tries made here are counted."""
    if "OPENBLAS_CORETYPE" not in os.environ:
        core = _blas_core()
        if core is None:
            pytest.skip("the workers can't be put on this process's BLAS kernel")
        monkeypatch.setenv("OPENBLAS_CORETYPE", core)
    monkeypatch.setenv("EFF_FILLETS_LARGE", "1")
    monkeypatch.setenv("EFF_FILLET_KEEP", "1")
    here, one = [], fillettries.Search.tried
    monkeypatch.setattr(fillettries.Search, "tried", lambda self, *a: (here.append(a[:2]), one(self, *a))[1])

    def start(name, n):
        _asked(name)
        for key, value in dict(LARGE=True, SHARED=True).items():
            monkeypatch.setattr(fillets, key, value)
        monkeypatch.setattr(fillettries, "SHARE_PAIRS", 1)
        monkeypatch.setattr(fillettries, "SHARE_FACES", 1)
        monkeypatch.setattr(fillettries, "ALONE_S", 0.0)
        _fresh_workers()
        workers._cancel = False
        workers._start(n)
        p = workers.get()
        assert p is not None and workers.same_numbers(p)
        _asked(name)[0].__dict__.pop("shared_as", None)
        here.clear()
        return here
    yield start
    workers.stop()


@pytest.mark.parametrize("name, n", [(11, 1), (11, 2), (11, 6), ("turned", 2), ("turned", 6)])
def test_the_same_fillets_with_workers(name, n, pool):
    """As a computer of 4 (two workers) and of 8 processors (six) has it."""
    pool(name, n)
    for _ in range(2):
        assert _run(name) == _asked(name)[3]
    left = [f for f in workers._files if f != _asked(name)[0].shared_as]
    assert len(left) <= 1       # (what is shared goes at the end, but for a file a worker is reading at that moment: workers.unshare)


def test_the_workers_answers_are_used(pool, monkeypatch):
    """With every turn waited for, hardly a try is left to make here."""
    here = pool(11, 2)
    with monkeypatch.context() as m:
        m.setattr(workers, "_pool", None)
        _run(11)
    alone, here[:] = len(here), []
    one, jobs = fillettries._Pool.submit, []

    def submit(self, job, *a):
        jobs.append(one(self, job, *a))
        jobs[-1].result()
        return jobs[-1]
    monkeypatch.setattr(fillettries._Pool, "submit", submit)
    assert _run(11) == _asked(11)[3]
    assert jobs and len(here) < 0.5 * alone


def test_an_answer_stands_only_while_what_it_leaned_on_does():
    mesh = _asked(2)[0]
    search = fillettries.Search(mesh, fillets._adjacency(mesh), np.zeros(len(mesh.farea), bool), [2.0, 5.0])
    note = fillettries.Note()
    note.leans(np.array([4, 7]))
    note.radius(5.1)
    answer = fillettries.Answer(True, None, 1.0, note)
    assert search.stands(answer, [2.0, 5.0])
    search.used[5] = True
    search.vouched = [2.0, 3.0, 5.0]            # (a radius far from the one asked about)
    assert search.stands(answer, [2.0, 5.0])
    search.vouched = [2.0, 5.0, 5.12]
    assert not search.stands(answer, [2.0, 5.0])
    search.vouched = [2.0, 5.0]
    search.used[7] = True
    assert not search.stands(answer, [2.0, 5.0])


def _fails(*a):
    raise RuntimeError("made for the test")


def test_a_worker_that_fails_or_dies_costs_nothing(pool, monkeypatch):
    pool(11, 2)
    with monkeypatch.context() as m:
        m.setattr(fillettries, "_pairs_job", _fails)
        m.setattr(fillettries, "_links_job", _fails)
        assert _run(11) == _asked(11)[3]
    for p in list(workers.get()._processes.values()):
        p.terminate()
        p.join()
    assert _run(11) == _asked(11)[3]


def test_the_check_mode_finds_nothing(pool, monkeypatch):
    pool(11, 2)
    monkeypatch.setattr(keptcheck, "ON", True)
    assert _run(11) == _asked(11)[3]
    counts = keptcheck.counts()
    assert counts["rounded edges tried once"][0] and counts["rounded edges tried ahead"][0]
    assert not any(differed for _, differed in counts.values())
    keptcheck.reset()


@pytest.mark.parametrize("switch, name", [("EFF_FILLETS_LARGE", "LARGE"), ("EFF_FILLETS_SHARED", "SHARED")])
def test_the_switches(switch, name):
    """Read from the environment, and only "1" turns them on."""
    code = f"import mms2c; from mms2c import fillets; print(fillets.{name})"
    say = lambda v: subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=dict(os.environ, **{switch: v}), capture_output=True, text=True, check=True).stdout.split()[-1]       # noqa: E731
    assert (say("0"), say("1")) == ("False", "True")
