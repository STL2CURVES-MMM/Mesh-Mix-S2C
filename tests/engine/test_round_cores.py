"""EFF_ROUND_CORES (mmm/roundcores.py; 2026-12-30, the building rounds of 5.0.0): a round's borders, face checks, stray-curve looks, triangles and swept
curves worked out in the worker processes. The part that comes out is the same one, to the last bit, with one worker, with four and with none,
and a border put together from a worker's numbers is the border made here. The shape is made here; no mesh is stored."""
import os
import sys
import time

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import mms2c  # noqa: E402,F401
from mms2c import workers  # noqa: E402
from mmm import cad, keptcheck, roundcores  # noqa: E402
from test_seeds_ahead import _blas_core, _fresh_workers  # noqa: E402


def _block():
    """A block with straight, slanted and round cuts through it, some across each other: its borders are lines, circles, ellipses and curves."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCone, BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakeSphere
    from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt

    s = BRepPrimAPI_MakeBox(gp_Pnt(0, 0, 0), 60.0, 40.0, 14.0).Shape()
    cuts = [BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(8 + 11 * i, 9, -5), gp_Dir(0, 0, 1)), 2.0 + 0.4 * i, 30).Shape() for i in range(4)]
    cuts += [BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(10 + 14 * i, 27, -8), gp_Dir(0.25 * (i - 1), 0.1, 1)), 2.6, 40).Shape() for i in range(3)]
    cuts += [BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(-5, 27, 7), gp_Dir(1, 0, 0)), 1.7, 80).Shape(),
             BRepPrimAPI_MakeSphere(gp_Pnt(30, 40, 14), 7.0).Shape(), BRepPrimAPI_MakeCone(gp_Ax2(gp_Pnt(52, 30, 4), gp_Dir(0, 0, 1)), 2.0, 5.0, 10.0).Shape()]
    for c in cuts:
        s = BRepAlgoAPI_Cut(s, c).Shape()
    return s


@pytest.fixture(scope="module")
def body(tmp_path_factory):
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.StlAPI import StlAPI_Writer

    from mmm.meshio import load_and_prepare
    from mmm.pipeline import auto_tolerance
    from mmm.report import NULL

    path, s = str(tmp_path_factory.mktemp("block") / "block.stl"), _block()
    BRepMesh_IncrementalMesh(s, 0.02, False, 0.2, True)
    StlAPI_Writer().Write(s, path)
    got = load_and_prepare(path, report=NULL)[0][0]
    P = np.vstack([x.V for x in got])
    return got, auto_tolerance(float(np.linalg.norm(P.max(0) - P.min(0))), "cad", 0.9)


@pytest.fixture
def build(monkeypatch, body):
    """Builds the block with a pool of n workers (0: none), with the switch or without: the finished shape's exact bytes."""
    from OCP.BRep import BRep_Builder

    from mmm.pipeline import Options
    from mmm.report import NULL

    if "OPENBLAS_CORETYPE" not in os.environ:
        core = _blas_core()
        if core is None:
            pytest.skip("the workers can't be put on this process's BLAS kernel")
        monkeypatch.setenv("OPENBLAS_CORETYPE", core)
    monkeypatch.setenv("EFF_ROUND_CORES", "1")      # (read by a worker as it starts)
    monkeypatch.setattr(roundcores, "BORDERS_LEAST", 1)
    monkeypatch.setattr(roundcores, "READ_FACES", 6)

    def go(n, what=roundcores.ALL):
        import copy

        monkeypatch.setattr(roundcores, "WHAT", frozenset(what))
        roundcores._count.clear()
        _fresh_workers()
        workers._cancel = False
        if n:
            workers._start(n)
            workers.get()
            end = time.time() + 60
            while what and roundcores.pool() is None and time.time() < end:
                time.sleep(0.1)
            assert not what or roundcores.pool() is not None
        else:
            monkeypatch.setattr(workers, "start", lambda *a: None)
        shape = cad.convert_body_cad(BRep_Builder(), copy.deepcopy(body[0]), body[1], Options(quality=0.9), NULL)
        shape = shape[0] if isinstance(shape, tuple) else shape
        return cad._binary(shape), dict(roundcores._count)
    yield go
    cad._cache_clear()
    workers.stop()


def test_one_worker_four_and_none_make_the_same_part(build):
    old, _ = build(0, ())
    none, by_none = build(0)
    one, by_one = build(1)
    four, by_four = build(4)
    print(by_none, by_one, by_four)
    assert by_four["borders worked out in the workers"] >= 20 and by_four["jobs in the workers"] >= 5
    assert "jobs in the workers" not in by_none and by_none["jobs here"] >= 3
    assert none == one == four
    assert four == old


def test_a_border_from_a_workers_numbers_is_the_border_made_here(build, monkeypatch):
    monkeypatch.setenv("MM_S2C_KEPT_CHECK", "1")        # (read by a worker as it starts)
    monkeypatch.setattr(keptcheck, "ON", True)
    before = keptcheck.counts().get("borders made in the workers", (0, 0))
    build(2, ("borders",))
    asked, differed = keptcheck.counts()["borders made in the workers"]
    assert asked - before[0] >= 20 and differed == before[1]


def test_a_known_verdict_can_be_asked_again_and_stays_known_to_the_others():
    """(found by a part of five rounds with MM_S2C_KEPT_CHECK: a verdict of an earlier round couldn't be taken out, and its border failed)"""
    known = {"a": "today"}
    d = roundcores._Decided(known)
    assert d.pop("a") == "today" and d.get("a") is None and d.get("a", 1) == 1
    assert d.setdefault("a", "new") == "new" and d.get("a") == "new"
    assert known == {"a": "today"} and roundcores._Decided(known).get("a") == "today" and d.new == {"a": "new"}
    with pytest.raises(KeyError):
        d.pop("b")
    assert d.pop("b", None) is None


def test_the_check_sees_a_border_that_is_not_the_same(build, monkeypatch):
    """(the check itself: a corner's tolerance a millionth wider in a worker's answer is told)"""
    was = roundcores.hand_out

    def moved(fn, jobs, p):
        got = was(fn, jobs, p)
        for g in (x for part in got for x in part if x and x["vtol"]) if fn is roundcores._borders_job else ():
            g["vtol"] = {k: t * (1 + 1e-6) for k, t in g["vtol"].items()}
        return got
    monkeypatch.setattr(roundcores, "hand_out", moved)
    monkeypatch.setattr(keptcheck, "ON", True)
    monkeypatch.setattr(keptcheck, "_differed", dict(keptcheck._differed))
    before = keptcheck.counts().get("borders made in the workers", (0, 0))
    build(2, ("borders",))
    assert keptcheck.counts()["borders made in the workers"][1] > before[1]


def test_an_edge_by_its_points_draws_the_same_curve(monkeypatch):
    """A circle doesn't come through to a worker to the last bit; its points do, and the drawing asks for nothing else."""
    from mmm import sweep
    from test_walk_once import CASES, _curve, _edge, _surface

    for name in ("SWEPT_PCURVE", "SWEPT_PCURVE_RESEAT", "WALK_ONCE"):
        monkeypatch.setattr(sweep, name, True)
    same = 0
    for kind, closed, off, way in CASES:
        sw = _surface(kind, closed)
        assert roundcores.by_points(sw)
        e = _edge(sw, off, way)
        try:
            here = _curve(sw.pcurve(e))
        except Exception:
            continue
        try:
            there = _curve(roundcores.drawn_from(sw, roundcores.sampled(e)))
        except roundcores.MorePoints:
            continue
        assert there == here
        same += 1
    assert same >= len(CASES) // 2


def test_lines_called_apart_do_not_cross():
    rng = np.random.default_rng(5)
    told = crossed = 0
    for _ in range(4000):
        r = np.geomspace(1e-3, 1.0, 24)[:, None]
        lines = []
        for _ in range(2):
            a = rng.uniform(0, 2 * np.pi) + np.cumsum(rng.normal(0, rng.choice([0.0, 0.05, 0.4]), 24))
            lines.append(r * np.c_[np.cos(a), np.sin(a)] + rng.choice([0.0, 1e-4]) * rng.normal(size=2))
        hits = cad._line_crossings(*lines)
        if roundcores.apart(*lines):
            told += 1
            assert not hits
        crossed += bool(hits)
    assert told > 1000 and crossed > 100


def test_the_points_of_each_owner_in_order():
    rng = np.random.default_rng(6)
    owner, ok = rng.integers(0, 40, 3000), rng.random(3000) < 0.8
    f = roundcores.by_owner(owner, ok)
    for o in range(41):
        assert np.array_equal(f(o), np.nonzero((owner == o) & ok)[0])


def test_the_switch_names_what_it_turns_on():
    """"1" keeps the file the same one: the read-back in several files, which can change it, has to be asked for."""
    import subprocess
    code = "import mms2c; from mmm import roundcores as r; print(' '.join(sorted(r.WHAT)))"
    got = {(v, split): subprocess.run([sys.executable, "-B", "-s", "-c", code], cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                      env={**os.environ, "EFF_ROUND_CORES": v, "DESIGN_READ_SPLIT": split}).stdout.split()
           for v, split in (("0", "1"), ("1", "0"), ("1", "1"), ("all", "0"), ("looks,borders", "1"))}
    assert got == {("0", "1"): [], ("1", "0"): sorted(set(roundcores.ALL) - {"readback"}), ("1", "1"): sorted(roundcores.ALL),
                   ("all", "0"): sorted(roundcores.ALL), ("looks,borders", "1"): ["borders", "looks"]}


def test_hand_out_does_here_what_a_dead_pool_leaves(monkeypatch):
    class Dead:
        def submit(self, *a):
            raise RuntimeError("made for the test")
    monkeypatch.setattr(workers, "broken", lambda: None)
    assert roundcores.hand_out(divmod, [(7, 2), (9, 4), (5, 5)], Dead()) == [(3, 1), (2, 1), (1, 0)]


def test_nothing_waits_for_workers_held_by_other_jobs(monkeypatch):
    """(every worker held by a job given up elsewhere: 12 jobs of 0.01 s took as long as the holders, and for ever had those never ended)"""
    if "OPENBLAS_CORETYPE" not in os.environ:
        core = _blas_core()
        if core is None:
            pytest.skip("the workers can't be put on this process's BLAS kernel")
        monkeypatch.setenv("OPENBLAS_CORETYPE", core)
    monkeypatch.setattr(roundcores, "WHAT", frozenset(roundcores.ALL))
    monkeypatch.setattr(roundcores, "LATE_SECONDS", 1.0)
    monkeypatch.setattr(workers, "_leftovers", False)
    _fresh_workers()
    workers._cancel = False
    try:
        workers._start(2)
        p, end = workers.get(), time.time() + 60
        while roundcores.pool() is None and time.time() < end:
            time.sleep(0.1)
        assert p is not None and roundcores.pool() is p
        roundcores._count.clear()
        held = [p.submit(time.sleep, 12.0) for _ in range(2)]
        time.sleep(0.5)
        began = time.time()
        assert len(roundcores.hand_out(time.sleep, [(0.02,)] * 12, p)) == 12
        # (and what is asked next isn't sent, nor waited for, while they are held)
        assert roundcores.pool() is None and not roundcores._back(held[0])
        assert time.time() - began < 6.0 and not any(j.done() for j in held)
        assert roundcores._count["jobs late, done here"] >= 1 and workers._leftovers
        for j in held:
            j.result()
        end = time.time() + 20
        while roundcores.pool() is None and time.time() < end:
            time.sleep(0.1)
        assert p is not None and roundcores.pool() is p
    finally:
        workers._leftovers = False
        roundcores._probe.clear()
        workers.stop()


def test_triangles_a_worker_took_too_long_for_are_made_under_the_guard(monkeypatch):
    """(a worker has no guard: the answer would hang on whether there are workers)"""
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox

    from mmm import meshguard

    text = cad._brep_text(BRepPrimAPI_MakeBox(1.0, 2.0, 3.0).Shape())
    monkeypatch.setattr(meshguard, "_in_worker", lambda: True)
    assert all(x is not None for x in roundcores._triangles_job(text, 0.1, 6))
    monkeypatch.setattr(meshguard, "FACE_SECONDS", -1.0)
    assert roundcores._triangles_job(text, 0.1, 6) == [None] * 6
