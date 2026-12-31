"""DESIGN_READING_SHARED (2026-12-30, workers.share and load, mmm/precision.py reading and read_as): a worker measures a mesh by how the file wrote its numbers, as the main process does.
Without it the workers took a text file's numbers for exact doubles, let small designed patches go that the main process keeps, and the features hung on who tried which seed. The shapes
are made here. And beside it, what the same two reviews found: the body's corner tolerance goes with the fillet chains, and workers that round otherwise are used by no step."""
import os

import mms2c  # noqa: F401  (first, before numpy: it pins the numbers library)
import numpy as np
import pytest

from mms2c import blends, features as F, merged, pipes, seedturns, workers
from mmm import precision
from oldway import old_way  # noqa: F401  (each test turns its own switch on)
from test_proved_patch import AXIS, RING, TUBE, _tile
from test_seeds_kept import pool  # noqa: F401


@pytest.fixture(autouse=True)
def no_file():
    was = list(precision._FILE), precision._PARTS[0], precision._PART[0]
    yield
    precision._FILE[:], precision._PARTS[0], precision._PART[0] = was


def _text_tile(decimals=6):
    """A tile of a designed ring (test_proved_patch) as a text file of so many decimals has it, that file's reading in place."""
    mesh, _ = _tile()
    V, T = np.round(mesh.pts, decimals), mesh.tris
    precision.set_file(precision.read_file(V[T].reshape(-1, 3), tris=np.arange(3 * len(T)).reshape(-1, 3)))
    return F.Mesh(V, T)


def _measured(*keys):
    """In a worker: what it reads of the mesh shared last."""
    for key in keys:
        mesh = workers.load(key)
    w = precision.body_writer(mesh.pts, mesh.tris)
    return F._net_precision(mesh).limit_j(), F._file_limit(mesh), w.describe() if hasattr(w, "describe") else repr(sorted(vars(w).items(), key=str)), precision.written()


def _rings(got):
    return [r for answers, _, _ in got for (best, *_) in answers.values() if best for r in [best[0].model] if r.kind == "torus"]


def _turn(mesh, regions):
    """A whole surface pass on the ring's axis, as a worker is given it."""
    how = "axis", [AXIS], F.TOL, False, False
    keys = workers.share(mesh), workers.share([(r.facets, r.nbrs) for r in regions]), workers.share((how, {}))
    return (*keys, [(k, np.packbits(r.free).tobytes(), np.packbits(r.explored).tobytes(), range(len(r.facets)), []) for k, r in enumerate(regions)])


@pytest.mark.parametrize("on", [True, False])
def test_a_worker_keeps_the_designed_ring_of_a_text_file(on, pool, monkeypatch):  # noqa: F811
    monkeypatch.setattr(workers, "READING_SHARED", on)
    monkeypatch.setattr(F, "PROVED_PATCH", True)
    monkeypatch.setattr(F, "_mesh_tol", F.TOL)
    mesh = _text_tile()
    regions = [F.Region(mesh, g) for g in mesh.smooth_regions()]
    here = [g.model for g in F._axis_pass(mesh, regions, [AXIS]) if g.model.kind == "torus"]
    assert len(here) == 1 and np.allclose([here[0].circle[0], here[0].circle[2]], [RING, TUBE], atol=1e-3)
    mesh = _text_tile()         # (one that hasn't been measured yet: a measurement goes along with it)
    regions = [F.Region(mesh, g) for g in mesh.smooth_regions()]
    pool(2)
    there = _rings(workers.get().submit(seedturns._turn_job, *_turn(mesh, regions)).result())
    if on:
        assert len(there) == 1 and there[0].circle == here[0].circle
    else:
        assert there == []      # (the fault itself: should it go by some other way, this switch is needed no more)


@pytest.mark.parametrize("n", [2, 6])
def test_the_same_features_from_a_text_file_whatever_the_processes(n, pool, monkeypatch):  # noqa: F811
    """The whole pass, main process and workers trying seeds side by side, three times over."""
    from mmm import keptcheck
    for m, name, v in ((workers, "READING_SHARED", True), (F, "PROVED_PATCH", True), (F, "_mesh_tol", F.TOL), (F, "FEWER_FACETS", 1), (seedturns, "ALONE_S", 0.0), (seedturns, "FIRST_S", 0.0)):
        monkeypatch.setattr(m, name, v)

    def found():
        mesh = _text_tile()     # (one that hasn't been measured yet: a measurement goes along with it)
        return F._axis_pass(mesh, [F.Region(mesh, g) for g in mesh.smooth_regions()], [AXIS])
    alone = found()
    assert [g.model.kind for g in alone] == ["torus"]
    monkeypatch.setattr(seedturns, "ON", True)
    pool(n)
    for _ in range(3):
        seedturns.forget()
        assert keptcheck.differs(alone, found()) is None


def test_a_worker_measures_as_this_process_file_after_file(pool, monkeypatch):  # noqa: F811
    """A text file, a plate whose object states a step, then a file with no reading: nothing of the one before is left."""
    monkeypatch.setattr(workers, "READING_SHARED", True)
    pool(2)
    p = workers.get()
    for decimals in (6, 3):
        mesh = _text_tile(decimals)
        key = workers.share(mesh)
        there = p.submit(_measured, key).result()
        assert there == _measured_here(mesh) and there[0] > 10.0 ** -decimals
        stated = precision.written()
    monkeypatch.setattr(precision, "GRID_STEP", True)
    precision.set_parts({4: {"step": 0.25}})
    with precision.on_part(4):
        first, key = key, workers.share(mesh)
    assert p.submit(_step, key).result() == {"step": 0.25}
    assert p.submit(_step, first).result() == stated != {"step": 0.25}          # (each shared thing says its own)
    precision.set_file(None)
    assert p.submit(_step, workers.share(_tile()[0])).result() is None


def _step(key):
    workers.load(key)
    return precision.written()


def _measured_here(mesh):
    w = precision.body_writer(mesh.pts, mesh.tris)
    return F._net_precision(mesh).limit_j(), F._file_limit(mesh), w.describe() if hasattr(w, "describe") else repr(sorted(vars(w).items(), key=str)), precision.written()


def test_the_main_process_keeps_its_own_reading(monkeypatch):
    """It reads shares too where it works beside the workers; a reading held for a part of a project stays held."""
    monkeypatch.setattr(workers, "READING_SHARED", True)
    mesh = _text_tile()
    precision.set_file(precision.file_writer(), pin=True)
    key, was = workers.share(mesh), list(precision._FILE)
    try:
        workers.load(key)
        assert precision._FILE[0] is was[0] and precision._FILE[1] is True
    finally:
        workers.unshare(key)


def test_a_job_may_put_its_own_in_a_shared_things_place(monkeypatch):
    """The building rounds keep what they made of a shared assembler under its key (mmm/roundcores.py _bench): it comes back, with the same reading."""
    monkeypatch.setattr(workers, "READING_SHARED", True)
    monkeypatch.setattr(workers, "_a_worker", True)
    _text_tile()
    writer = precision.file_writer()
    key = workers.share({"a": 1})
    try:
        assert workers.load(key) == {"a": 1}
        workers._loaded[key] = made = object()
        precision._FILE[:] = [None, False]
        assert workers.load(key) is made and vars(precision.file_writer()).keys() == vars(writer).keys()
    finally:
        workers.unshare(key)
    assert key not in workers._loaded and key not in workers._read_as


class _Pool:
    """A pool whose jobs are worked out here, in a process that has another body's tolerance."""
    _processes = {1: None, 2: None}

    def submit(self, job, *args):
        import concurrent.futures
        out, was = concurrent.futures.Future(), F._mesh_tol
        F._mesh_tol = 99.0
        try:
            out.set_result(job(*args))
        finally:
            F._mesh_tol = was
        return out


@pytest.mark.parametrize("kept", [True, False])
def test_a_fillet_chain_is_joined_under_its_bodys_tolerance(kept, monkeypatch):
    pytest.importorskip("manifold3d")
    from test_join_pool import _made
    mesh, found, _, _ = _made()
    seen, one = [], pipes._joined
    monkeypatch.setattr(F, "_mesh_tol", 0.0123)
    monkeypatch.setattr(pipes, "_joined", lambda *a: (seen.append(F._mesh_tol), one(*a))[1])
    monkeypatch.setattr(pipes, "PIPES_KEPT", kept)
    monkeypatch.setattr(pipes, "JOIN_POOL", True)
    monkeypatch.setattr(workers, "get", lambda wait=True: _Pool())
    monkeypatch.setattr(workers, "same_numbers", lambda p: True)
    mesh.__dict__.pop("shared_as", None)
    try:
        pipes.add_pipes(mesh, found)
    finally:
        mesh.__dict__.pop("shared_as", None)
    assert len(seen) > 20 and set(seen) == {0.0123}


def test_workers_that_round_otherwise_are_used_by_no_step(monkeypatch):
    """Three older steps never asked, while the engine says that such workers aren't used."""
    from types import SimpleNamespace as NS
    used = []
    monkeypatch.setattr(workers, "get", lambda wait=True: NS(submit=lambda *a: used.append(a[0]) or 1 / 0))
    monkeypatch.setattr(workers, "same_numbers", lambda p: False)
    monkeypatch.setattr(workers, "broken", lambda: None)
    monkeypatch.setenv("MM_S2C_STRICT", "0")
    monkeypatch.setattr(blends, "_exact", lambda mesh, f: "here")
    mesh = _tile()[0]
    some = [NS(facets=np.array([0, 1]), parts=())] * (blends.PARALLEL_EXACT + 1)
    assert blends._exact_all(mesh, some) == ["here"] * len(some)
    assert blends._rolled_ahead(mesh, {}, [((k, k + 1), ()) for k in range(blends.PARALLEL_ROLLED + 1)]) == {}
    free = NS(model=NS(kind="freeform", _surface=None), kind="trimmed")
    merged._fit_surfaces([(mesh, [free, free, free], 0.0)])
    assert not used


def test_the_switch():
    import subprocess
    import sys
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    code = "import mms2c; from mms2c import workers; print(workers.READING_SHARED)"
    say = lambda v: subprocess.run([sys.executable, "-c", code], cwd=root, env=dict(os.environ, DESIGN_READING_SHARED=v), capture_output=True, text=True, check=True).stdout.split()[-1]    # noqa: E731
    assert (say("0"), say("1")) == ("False", "True")
