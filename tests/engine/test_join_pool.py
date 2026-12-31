"""EFF_JOIN_POOL (pipes._nothing_joins; 2026-12-28): the worker processes find out which
chains of fillet pieces join nothing, and the same pipes come out, to the last bit. The part is made here; no mesh is stored."""
import concurrent.futures
import math
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
m3 = pytest.importorskip("manifold3d")

import mms2c  # noqa: E402,F401
from mms2c import features, pipes, workers  # noqa: E402
from mmm import keptcheck  # noqa: E402
from test_seeds_ahead import _blas_core, _fresh_workers  # noqa: E402
from oldway import old_way  # noqa: E402,F401  (each test turns its own switch on)

_MADE, JOBS = [], []


def _made():
    """(mesh, features before the joining, how many chains are tried and how many join, what comes out), worked out once:
    an oval disc with both its rims rounded, which comes apart into many small rounds of one radius."""
    if not _MADE:
        ball = m3.Manifold.sphere(2.0, 24)
        rim = [(20 * math.cos(t), 12 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 40, endpoint=False)]
        mm = m3.Manifold.batch_hull([ball.translate([x, y, z]) for x, y in rim for z in (2.0, 6.0)]).to_mesh()
        mesh, found, _ = features.analyze(np.asarray(mm.vert_properties, float)[:, :3], np.asarray(mm.tri_verts, np.int64))
        tried, one = [], pipes._joined
        pipes._joined = lambda *a: (tried.append(one(*a)), tried[-1])[1]
        try:
            was = _run(mesh, found)
        finally:
            pipes._joined = one
        _MADE.append((mesh, found, (len(tried), sum(bool(p) for p, _ in tried)), was))
    return _MADE[0]


def _run(mesh, found):
    return pipes.add_pipes(mesh, found)


def _same(got, was, found):
    """The same features in the same order: those handed on are the very objects, the pipes made of the same pieces with the
    same numbers to the last bit (keptcheck.differs)."""
    old = {id(f) for f in found}
    assert len(got) == len(was)
    for g, w in zip(got, was):
        assert (g is w) if id(g) in old or id(w) in old else keptcheck.differs(g, w) is None, keptcheck.differs(g, w)
        assert id(g) in old or [id(p) in old for p in g.parts] == [id(p) in old for p in w.parts]
    return True


@pytest.fixture
def pool(monkeypatch):
    """Starts a pool of a given size on this process's arithmetic; the chains tried in this process are counted."""
    if "OPENBLAS_CORETYPE" not in os.environ:
        core = _blas_core()
        if core is None:
            pytest.skip("the workers can't be put on this process's BLAS kernel")
        monkeypatch.setenv("OPENBLAS_CORETYPE", core)
    here, jobs, one = [], JOBS, pipes._joined
    monkeypatch.setattr(pipes, "_joined", lambda *a: (here.append(a[3]), one(*a))[1])

    def start(n):
        _made()
        monkeypatch.setattr(pipes, "JOIN_POOL", True)
        _fresh_workers()
        workers._cancel = False         # (as workers.start does, which starts none for a pool of one)
        workers._start(n)
        p = workers.get()
        assert p is not None and workers.same_numbers(p)
        _made()[0].__dict__.pop("shared_as", None)      # (its file went with the workers of the test before)
        submit, jobs[:] = p.submit, []
        p.submit = lambda *a: (jobs.append(submit(*a)), jobs[-1])[1]
        here.clear()
        return here
    yield start
    workers.stop()


def test_the_part_has_chains_of_both_kinds():
    _, _, (tried, joined), _ = _made()
    assert tried >= 20 and 3 <= joined <= tried / 2


@pytest.mark.parametrize("n", [1, 2, 6])
def test_the_same_pipes(n, pool):
    here = pool(n)
    mesh, found, (tried, joined), was = _made()
    for _ in range(2):
        here.clear()
        assert _same(_run(mesh, found), was, found)
        assert joined <= len(here) < tried          # (what joins is made here, and most of the rest isn't tried here)


def test_a_chain_that_asked_about_a_piece_taken_since_is_tried_again(pool):
    """The workers know the pieces as they were at the start: an answer that rests on one an earlier chain took doesn't count."""
    pool(2)
    mesh, found, _, _ = _made()
    radius = {k: r for k, f in enumerate(found) for r in [pipes.tube_radius(f.model)] if r is not None and f.kind in ("revolve", "trimmed")}
    owner = np.full(len(mesh.farea), -1)
    for k, f in enumerate(found):
        owner[f.facets] = k
    seeds = sorted(radius)
    ask = lambda: pipes._nothing_joins(mesh, found, owner, radius, set(), {k: k for k in radius}, seeds)[0]    # noqa: E731
    free = ask()
    concurrent.futures.wait(JOBS)       # (a job no worker has taken up yet is called back, and the chain tried at its turn)
    none = [k for k in seeds if free(k, set())]
    again = ask()
    concurrent.futures.wait(JOBS)
    after = [k for k in seeds if again(k, set(seeds))]
    assert none and len(after) < len(none)


def test_nothing_shared_is_left(pool):
    """The chains' own input goes when the last chain is through, also where that one's first piece was taken before its turn."""
    pool(2)
    mesh, found, _, was = _made()
    assert _same(_run(mesh, found), was, found)
    assert not [f for f in workers._files if f != mesh.shared_as]


@pytest.mark.parametrize("n", [0, 1, 2, 6])
def test_what_joins_is_kept_too(n, pool, monkeypatch):
    """EFF_PIPES_KEPT: the pipes a worker joined are kept, made of this process's own pieces (_same looks at who they are): as a computer of
    one processor, of 4 (two workers) and of 8 (six) has it."""
    here = pool(max(n, 1))
    monkeypatch.setattr(pipes, "PIPES_KEPT", True)
    if not n:
        monkeypatch.setattr(workers, "_pool", None)
    mesh, found, (tried, _), was = _made()
    for _ in range(2):
        assert _same(_run(mesh, found), was, found)
    assert n or len(here) == 2 * tried      # (alone each chain is tried once, at its turn)


def test_the_workers_pipes_are_used(pool, monkeypatch):
    """With every chain waited for, only those that leaned on a piece taken since are joined here."""
    here = pool(2)
    monkeypatch.setattr(pipes, "PIPES_KEPT", True)
    mesh, found, (tried, _), was = _made()
    p = workers.get()
    submit = p.submit
    p.submit = lambda *a: (lambda job: (concurrent.futures.wait([job]), job)[1])(submit(*a))
    assert _same(_run(mesh, found), was, found)
    assert JOBS and len(here) < 0.5 * tried
    monkeypatch.setattr(keptcheck, "ON", True)
    assert _same(_run(mesh, found), was, found)
    asked, differed = keptcheck.counts()["chains of fillet pieces joined ahead"]
    assert asked and not differed
    keptcheck.reset()


def test_kept_pipes_and_a_worker_that_fails_or_dies(pool, monkeypatch):
    pool(2)
    monkeypatch.setattr(pipes, "PIPES_KEPT", True)
    mesh, found, _, was = _made()
    with monkeypatch.context() as m:
        m.setattr(pipes, "_chain_job", _fails)
        assert _same(_run(mesh, found), was, found)
    for p in list(workers.get()._processes.values()):
        p.terminate()
        p.join()
    assert _same(_run(mesh, found), was, found)


def test_a_spines_system_summed_directly(monkeypatch):
    """EFF_SPINE_SUMS: the control points of 300 made splines to the last bit, without a sparse product."""
    rng = np.random.default_rng(8)
    for _ in range(300):
        n, spans = int(rng.integers(4, 400)), int(rng.integers(1, 30))
        t = pipes._knots(-1.0, 40.0, spans)
        s, Q = rng.uniform(-2, 41, n), rng.normal(size=(n, 3)) * 50
        monkeypatch.setattr(pipes, "SPINE_SUMS", False)
        was = pipes._through(s, Q, t)
        monkeypatch.setattr(pipes, "SPINE_SUMS", True)
        assert pipes._through(s, Q, t).tobytes() == was.tobytes()


def test_a_pipe_made_of_a_pipe_points_home_too():
    """The torus or cylinder a pipe turned out to be keeps that pipe, and the pipe its pieces."""
    class M(pipes.Pipe):
        def __init__(self):
            pass
    make = lambda model, *parts: features.Feature(model, "", "", True, "trimmed", np.zeros(1, int), 0.0, 0.0, 0.0, parts=parts)     # noqa: E731
    pieces = [make("m") for _ in range(3)]
    pipe = make(M(), pieces[0], pieces[2])
    whole = make("m", pipe)
    number = {id(f): k for k, f in enumerate(pieces)}
    pipes._each_part([whole], lambda p: number.get(id(p), p))
    assert whole.parts == (pipe,) and pipe.parts == (0, 2)
    pipes._each_part([whole], lambda p: pieces[p] if isinstance(p, int) else p)
    assert whole.parts[0] is pipe and pipe.parts[0] is pieces[0] and pipe.parts[1] is pieces[2]


def _fails(*a):
    raise RuntimeError("made for the test")


def test_a_worker_that_fails_or_dies_costs_nothing(pool, monkeypatch):
    here = pool(2)
    mesh, found, (tried, _), was = _made()
    with monkeypatch.context() as m:
        m.setattr(pipes, "_join_job", _fails)
        assert _same(_run(mesh, found), was, found) and len(here) == tried
    for p in list(workers.get()._processes.values()):
        p.terminate()
        p.join()
    assert _same(_run(mesh, found), was, found)


def test_the_check_mode_finds_nothing(pool, monkeypatch):
    pool(2)
    mesh, found, _, was = _made()
    monkeypatch.setattr(keptcheck, "ON", True)
    assert _same(_run(mesh, found), was, found)
    asked, differed = keptcheck.counts()["chains of fillet pieces that join nothing"]
    assert asked and not differed
    keptcheck.reset()


@pytest.mark.parametrize("switch, name", [("EFF_JOIN_POOL", "JOIN_POOL"), ("EFF_PIPES_KEPT", "PIPES_KEPT"), ("EFF_SPINE_SUMS", "SPINE_SUMS")])
def test_the_switch(switch, name):
    """Read from the environment, and only "1" turns it on."""
    import subprocess
    code = f"import mms2c; from mms2c import pipes; print(pipes.{name})"
    say = lambda v: subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=dict(os.environ, **{switch: v}), capture_output=True, text=True, check=True).stdout.split()[-1]       # noqa: E731
    assert (say("0"), say("1")) == ("False", "True")
