"""EFF_PARTS_AT_ONCE and EFF_SHARPEN_SHARED (2026-12-30): speed only. The app starts an engine for each file, and each counted the whole machine as its own: now an engine
that converts can be seen by the others (workers.converting, others), and a split project takes its share of processors and memory alone. And a thread's few big distance
questions are shared out among threads with the same answers."""
import os
import subprocess
import sys
from types import SimpleNamespace

import numpy as np
import pytest

from mms2c import merged, screws, workers
from mmm import fidelity


@pytest.fixture(autouse=True)
def _own_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(workers.tempfile, "gettempdir", lambda: str(tmp_path))
    monkeypatch.setattr(workers, "_converting", 0)


def _files(tmp_path):
    return sorted(p.name for p in tmp_path.iterdir() if p.name.startswith(workers.RUNNING))


def test_an_engine_is_seen_while_it_converts_and_no_longer(tmp_path):
    mine = workers.RUNNING + str(os.getpid())
    with workers.converting():
        assert _files(tmp_path) == [mine] and workers.others() == 0             # (itself it doesn't count)
        with workers.converting():                                              # (a project's part, converted inside it)
            pass
        assert _files(tmp_path) == [mine]
        with pytest.raises(ValueError), workers.converting():
            raise ValueError
        assert _files(tmp_path) == [mine]
    assert _files(tmp_path) == [] and workers._converting == 0
    with workers.converting(False):
        assert _files(tmp_path) == []


def test_a_parts_own_process_is_not_an_engine_of_its_own(tmp_path, monkeypatch):
    monkeypatch.setattr(workers, "part_of_another", True)
    with workers.converting():
        assert _files(tmp_path) == []


def test_only_living_engines_count_and_what_killed_ones_left_goes(tmp_path):
    other = subprocess.Popen([sys.executable, "-c", "import sys; print('up', flush=True); sys.stdin.read()"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        other.stdout.readline()
        (tmp_path / (workers.RUNNING + str(other.pid))).write_text("")
        (tmp_path / (workers.RUNNING + "not a number")).write_text("")
        assert workers.others() == 1
    finally:
        other.communicate(b"")
    assert workers.others() == 0 and _files(tmp_path) == [workers.RUNNING + "not a number"]


def test_a_folder_that_takes_no_file_stops_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(workers.tempfile, "gettempdir", lambda: str(tmp_path / "nowhere"))
    with workers.converting():
        assert workers.others() == 0


@pytest.mark.parametrize("cores, share, free_gb, at_once", [(16, 1, 64, 4), (16, 2, 64, 2), (16, 4, 64, 1), (8, 1, 64, 2), (8, 2, 64, 1), (4, 1, 64, 1), (16, 1, 2.0, 1), (16, 1, 4.0, 3), (16, 2, 4.0, 1)])
def test_parts_go_side_by_side_as_far_as_processors_memory_and_other_engines_allow(monkeypatch, cores, share, free_gb, at_once):
    monkeypatch.setattr(os, "cpu_count", lambda: cores)
    monkeypatch.setattr(workers, "_free_memory", lambda: free_gb * 2**30)
    jobs = [SimpleNamespace(triangles=30000) for _ in range(6)]
    assert merged._parts_at_once(jobs, share) == at_once


def test_big_questions_are_shared_out_with_the_same_answers(monkeypatch):
    rng = np.random.default_rng(3)
    V = np.r_[rng.normal(size=(400, 3)), [[0, 0, 0]]]
    F = np.c_[np.arange(0, 398), np.arange(1, 399), np.arange(2, 400)]
    monkeypatch.setattr(screws, "SHARPEN_SHARED", True)
    S = screws.surface_of(V, F)
    P = rng.normal(size=(fidelity.NEAREST_SPLIT_MIN + 7, 3)) * 1.3
    sizes, real = [], fidelity.Surface._nearest_one
    monkeypatch.setattr(fidelity.Surface, "_nearest_one", lambda self, Q, *a: sizes.append(len(Q)) or real(self, Q, *a))
    shared = S.nearest(P, exact_above=np.inf), S.nearest(P[:300], exact_above=np.inf)
    assert S.workers == 1 and sorted(sizes)[0] == 300 and len(sizes) == fidelity.NEAREST_THREADS + 1
    monkeypatch.setattr(S, "big_shared", False)
    sizes.clear()
    alone = S.nearest(P, exact_above=np.inf), S.nearest(P[:300], exact_above=np.inf)
    assert len(sizes) == 2
    for a, b in zip(shared, alone):
        assert all(np.array_equal(x, y) for x, y in zip(a, b))
