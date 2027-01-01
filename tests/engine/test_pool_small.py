# New 2026-12-31: tests of EFF_POOL_SMALL.
"""A small mesh gets worker processes from the start, from the engine's command alone: as many as the free memory takes, and the
same file as without them."""
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pytest

import mms2c  # noqa: F401  (the engine's own BLAS kernel first)
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt

from mms2c import convert, merged, workers
from mmm import faults, fidelity
from mmm.report import Reporter
from test_seeds_ahead import _blas_core
from test_walls import box

ROOT = Path(__file__).resolve().parents[2]


def _stl(path, P, T):
    D = np.zeros(len(T), [("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    D["v"] = np.asarray(P, float)[np.asarray(T)]
    path.write_bytes(b"\0" * 80 + len(T).to_bytes(4, "little") + D.tobytes())
    return str(path)


WAYS = {"the engine's command": "sys.argv = ['merged', MESH]; merged.main()",
        "the apps' command": "sys.argv = ['mmm-engine', 'convert', MESH]; cli.main()",
        "the apps' command with a preset that isn't the merged engine's": "sys.argv = ['mmm-engine', 'convert', MESH, '--preset', 'smooth']; cli.main()",
        "a script calling main": "merged.main([MESH])",
        "a script calling the apps' main": "cli.main(['convert', MESH])",
        "a script calling the engine": "merged.convert_file(MESH, MESH + '.step', report=Reporter(False, True))",
        "the front end alone": "sys.argv = ['stl2curves', MESH]; convert.main()"}


@pytest.mark.parametrize("way, switch, free, limit", [(w, "1", "4 * 2**30", 1 if w.endswith("command") else 5000) for w in WAYS]
                         + [(w, *rest, 5000) for w in WAYS if w.endswith("command") for rest in (("0", "4 * 2**30"), ("1", "None"))])
def test_the_limit_falls_for_the_command_alone(tmp_path, way, switch, free, limit):
    """Not for a script, nor for the front end alone, nor where the free memory can't be read (a Mac). Asked where the mesh is mended, right after the workers'
    start (the apps' command: where the conversion begins)."""
    code = f"""import sys
from mms2c import convert, merged, workers
from mmm import cli, pipeline
from mmm.report import Reporter
MESH = {_stl(tmp_path / "a.stl", *box(0, 0, 0, 10, 20, 5))!r}
workers._free_memory = lambda: {free}
workers.start = lambda n=0: print("started", flush=True)
def told(*a, **k): print("limit", convert.WORKERS_FROM, flush=True); raise SystemExit(0)
convert.repair = told
if "cli" in {WAYS[way]!r}: pipeline.convert = merged.convert_file = told
{WAYS[way]}"""
    got = subprocess.run([sys.executable, "-s", "-c", code], cwd=ROOT, capture_output=True, text=True, env={**os.environ, "EFF_POOL_SMALL": switch})
    said = [x.split() for x in got.stdout.splitlines() if x.startswith(("limit", "started"))]
    assert said == ([["started"]] if limit == 1 and "apps" not in way else []) + [["limit", str(limit)]], got.stdout[-500:] + got.stderr[-1500:]


@pytest.mark.parametrize("at_once", [1, 3])
@pytest.mark.parametrize("free_mb", [64000, 8000, 6000, 4000, 3000, 2000, 1500, 1000, 500, 100])
def test_little_memory_gives_fewer_workers_and_then_none(monkeypatch, free_mb, at_once):
    """What they and this process take on a small mesh (384 MB each, and 950 MB more in 95 of 100) stays within what is free,
    with several files or parts of a project at once too (each then has its share)."""
    monkeypatch.setattr(workers, "_free_memory", lambda: free_mb * 2**20)
    monkeypatch.setattr(workers, "WORKERS", 16)
    monkeypatch.setattr(workers, "MEMORY_SHARE", 0.75 / at_once)
    n = workers._workers_for(4999)
    assert n == 1 or at_once * (n * 384 + 950) <= free_mb
    assert n == 16 if free_mb == 64000 else n < 16
    assert n > 1 if free_mb >= 2000 * at_once else n == 1
    began = []
    monkeypatch.setattr(workers, "_start", began.append)
    monkeypatch.setattr(workers, "_pool", None)
    monkeypatch.setattr(workers, "_starting", None)
    workers.start(300)
    if workers._starting is not None:
        workers._starting.join()
    assert began == ([n] if n > 1 else [])


def test_larger_meshes_and_unknown_ones_are_counted_as_before(monkeypatch):
    monkeypatch.setattr(workers, "_free_memory", lambda: 2000 * 2**20)
    monkeypatch.setattr(workers, "WORKERS", 16)
    monkeypatch.setattr(workers, "MEMORY_SHARE", 0.75)
    for triangles in (0, 5000, 50000):
        each = workers.WORKER_MB * 2**20 + workers.WORKER_KB * 2**10 * triangles
        assert workers._workers_for(triangles) == int((0.75 * 2000 * 2**20 - workers.MAIN_KB * 2**10 * triangles) // each)
    assert workers._workers_for(5000) > workers._workers_for(4999) == 2


def test_a_pool_that_breaks_down_while_it_is_being_filled_is_no_fault_of_the_program(monkeypatch):
    """broken() ends it in the conversion's thread while the other still launches: the next launch finds no list of processes."""
    monkeypatch.setenv("MM_S2C_STRICT", "0")
    spawned, noted = [], []

    class Pool:
        def __init__(self, n, initializer=None):
            self._processes = {}

        def _spawn_process(self):
            self._processes[len(spawned)] = object()        # (None once broken() was here, as after a pool's shutdown)
            spawned.append(1)
            if len(spawned) == 2:
                self._stopping_on_purpose, self._processes = True, None

        def submit(self, f, *a):
            class Done:
                result = staticmethod(lambda: 0)
            return Done
    monkeypatch.setattr(workers, "ProcessPoolExecutor", Pool)
    monkeypatch.setattr(workers, "_quiet_when_stopped", lambda p: None)
    monkeypatch.setattr(workers, "_guard", lambda p: None)
    for name, value in (("_pool", None), ("_launching", None), ("_cancel", False)):     # (and as they were afterwards)
        monkeypatch.setattr(workers, name, value)
    monkeypatch.setattr(faults, "caught", lambda e: noted.append(e))
    workers._start(4)
    assert len(spawned) == 2 and not noted


def _holed_plate():
    """A plate with five holes, as a mesh: threads are looked for on it, and its faces measured, in the workers."""
    plate = BRepPrimAPI_MakeBox(60, 40, 8).Shape()
    for x, y, r in ((10, 10, 3.2), (50, 10, 3.2), (10, 30, 3.2), (50, 30, 3.2), (30, 20, 8)):
        plate = BRepAlgoAPI_Cut(plate, BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x, y, -1), gp_Dir(0, 0, 1)), r, 10).Shape()).Shape()
    return fidelity.tessellate(plate, 0.05)[:2]


def test_the_same_file_with_workers_and_without_and_none_left(tmp_path, monkeypatch):
    if not os.environ.get("OPENBLAS_CORETYPE"):
        core = _blas_core()
        if core is None:
            pytest.skip("the workers can't be put on this process's BLAS kernel")
        monkeypatch.setenv("OPENBLAS_CORETYPE", core)
    monkeypatch.setattr(workers, "WORKERS", 3)
    monkeypatch.setattr(workers, "_free_memory", lambda: 8 * 2**30)
    P, T = _holed_plate()
    mesh, files, processes, jobs = _stl(tmp_path / "a.stl", P, T), [], [], []
    assert len(T) < 5000
    spawn, submit = ProcessPoolExecutor._spawn_process, ProcessPoolExecutor.submit
    monkeypatch.setattr(ProcessPoolExecutor, "_spawn_process", lambda self: (spawn(self), processes.extend(p for p in self._processes.values() if p not in processes))[0])
    monkeypatch.setattr(ProcessPoolExecutor, "submit", lambda self, f, *a, **k: (jobs.append((getattr(f, "__name__", ""), submit(self, f, *a, **k))), jobs[-1][1])[1])
    for limit in (5000, 1):
        monkeypatch.setattr(convert, "WORKERS_FROM", limit)
        out = tmp_path / f"{limit}.step"
        res = merged.convert_file(mesh, str(out), report=Reporter(False, True), preset="cad")
        assert res["valid"] and res["faces"] == 11 and not res.get("code_errors")
        files.append("\n".join(x for x in out.read_text().splitlines() if not x.startswith("FILE_NAME")))
        assert limit == 1 or not processes
    assert files[0] == files[1]
    answered = {f for f, j in jobs if j.done() and not j.cancelled() and j.exception() is None} - {"int", "numbers", "_warm_job", "getpid"}
    assert len(processes) > 1 and answered           # (some of the work was the workers')
    for p in processes:
        p.join(10)
    assert not any(p.is_alive() for p in processes)
