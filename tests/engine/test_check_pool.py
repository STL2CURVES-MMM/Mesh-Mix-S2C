"""EFF_CHECK_NEAR and EFF_CHECK_POOL, speed only: a corner's distance to the whole shape asked of the near faces alone is the whole shape's own, and the fit
check gives the same numbers whether its faces are meshed and measured here or in workers, whatever a worker does wrong."""
import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor

import numpy as np
import pytest

import mms2c  # noqa: F401  (before numpy's threads are set)
from OCP.BRep import BRep_Builder
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakeSphere
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from OCP.TopoDS import TopoDS_Compound
from mms2c import workers
from mmm import faults, fidelity, meshguard


@pytest.fixture(scope="module")
def part():
    """A plate with four slanting holes and a round hollow: 11 faces and more."""
    s = BRepPrimAPI_MakeBox(gp_Pnt(0, 0, 0), 40.0, 14.0, 9.0).Shape()
    for x in (6, 14, 22, 30):
        s = BRepAlgoAPI_Cut(s, BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x, 7, -5), gp_Dir(0.1, 0.05 * (x % 4), 1)), 2.0 + x / 40, 30.0).Shape()).Shape()
    return BRepAlgoAPI_Cut(s, BRepPrimAPI_MakeSphere(gp_Pnt(37, 7, 10), 3.0).Shape()).Shape()


@pytest.fixture(scope="module")
def mesh(part):
    V, F = fidelity.tessellate(part, 0.05)[:2]
    V = np.asarray(V, float)
    V = V + 0.02 * np.sin(7 * V[:, [1, 2, 0]])
    V[np.linalg.norm(V - [40, 0, 0], axis=1) < 1e-6] += 0.5         # (a corner the shape doesn't follow)
    return V, np.asarray(F)


class Here:
    """A pool whose jobs run at once in this process; spoil(answer, number) may change what comes back."""

    def __init__(self, spoil=None):
        self.spoil, self.jobs = spoil, 0

    def submit(self, f, job):
        self.jobs += 1
        out = Future()
        try:
            got = f(job)
            got = self.spoil(got, self.jobs) if self.spoil else got
            if got is not None:
                out.set_result(got)
        except Exception as e:
            out.set_exception(e)
        return out                          # (no answer: a worker still at it)


def with_pool(monkeypatch, pool, n=3):
    monkeypatch.setattr(workers, "get", lambda wait=True: pool)
    monkeypatch.setattr(workers, "same_numbers", lambda p: True)
    monkeypatch.setattr(workers, "WORKERS", n)
    monkeypatch.setattr(meshguard, "_learned", {})


def pieces(part, n):
    """How many pieces the check's faces are sent in to n workers."""
    k = len(fidelity._Faces(part).faces)
    return min(max(n, -(-k // fidelity.POOL_PIECE)), k // 2)


def check(monkeypatch, part, mesh, near=False, pool=False, **how):
    monkeypatch.setattr(fidelity, "CHECK_NEAR", near)
    monkeypatch.setattr(fidelity, "CHECK_POOL", pool)
    fidelity._SEEDED[0] = (None, None, None, {})
    fidelity._FACE_DIST[0], fidelity._FACE_DIST[1] = None, {}
    return bits(fidelity.compare(part, [mesh], 0.02, **how))


def bits(x):
    if isinstance(x, dict):
        return {k: bits(v) for k, v in x.items() if "second" not in str(k)}
    if isinstance(x, (list, tuple)):
        return [bits(v) for v in x]
    return x.tobytes() if isinstance(x, np.ndarray) else repr(x)


def test_the_near_faces_give_the_whole_shapes_distance(part):
    faces = fidelity._Faces(part).faces
    whole, B = TopoDS_Compound(), BRep_Builder()
    B.MakeCompound(whole)
    for f in faces:
        B.Add(whole, f)
    near = fidelity._NearFaces(faces, 0.02)
    rng = np.random.default_rng(1)
    for p in rng.uniform([-4, -4, -4], [44, 18, 13], (150, 3)):
        true = fidelity._point_to(p, whole)
        for reach in (true, true * 1.5, 100.0):
            assert near.distance(p, reach) == true
        assert near.distance(p, 0.5 * true) >= true or true < 0.05        # (past the reach: never told nearer than it is)


@pytest.mark.parametrize("how", [{}, {"n_points": 90000, "seed": 1, "fine": True}], ids=["first look", "second look"])
def test_every_way_gives_the_same_numbers(part, mesh, monkeypatch, how):
    was = check(monkeypatch, part, mesh, **how)
    assert was["face_off"] != "None"                                       # (the corner that is off is seen...)
    assert check(monkeypatch, part, mesh, near=True, **how) == was          # (... by the near faces alone too)
    monkeypatch.setattr(workers, "get", lambda wait=True: None)
    alone = check(monkeypatch, part, mesh, near=True, pool=True, **how)
    assert alone == was
    for n in (1, 3, 5):
        pool = Here()
        with_pool(monkeypatch, pool, n)
        assert check(monkeypatch, part, mesh, near=True, pool=True, **how) == alone and pool.jobs == pieces(part, n)


def lost(got, job):
    return got[:-1] + [None] if job == 1 else got


def broken(got, job):
    if job == 2:
        raise RuntimeError("the worker died")
    return got


def late(got, job):
    return None if job == 3 else got


@pytest.mark.parametrize("spoil", [lost, broken, late])
def test_what_a_worker_doesnt_give_is_done_here(part, mesh, monkeypatch, spoil):
    monkeypatch.setattr(workers, "get", lambda wait=True: None)
    alone = check(monkeypatch, part, mesh, near=True, pool=True)
    monkeypatch.setattr(fidelity, "POOL_SECONDS", 0.05)
    monkeypatch.setattr(faults, "clean", lambda f: f.exception() is None)
    given_up = []
    monkeypatch.setattr(workers, "abandoned", lambda: given_up.append(1))
    with_pool(monkeypatch, Here(spoil))
    assert check(monkeypatch, part, mesh, near=True, pool=True) == alone
    assert not given_up                     # (a job that could still be taken back wasn't at work)


def test_a_share_that_reads_back_short_is_not_used(part):
    from mmm.cad import _brep_text
    faces = fidelity._Faces(part).faces
    B, comp = BRep_Builder(), TopoDS_Compound()
    B.MakeCompound(comp)
    for f in faces[:4]:
        B.Add(comp, f)
    text = _brep_text(comp)
    assert [g is not None for g in fidelity._check_job((text, 0.05, 4))] == [True] * 4
    assert fidelity._check_job((text, 0.05, 5)) == [None] * 5 and fidelity._check_job((b"nothing", 0.05, 2)) == [None] * 2


def test_few_faces_or_a_pool_with_other_numbers_stay_here(part, monkeypatch):
    faces = fidelity._Faces(part).faces
    pool, n = Here(), pieces(part, 3)
    with_pool(monkeypatch, pool)
    assert n == 3 and len(fidelity._faces_in_workers(faces, 0.05)) == len(faces) and pool.jobs == n
    assert fidelity._faces_in_workers(faces[:5], 0.05) == {} and pool.jobs == n
    monkeypatch.setattr(workers, "same_numbers", lambda p: False)
    assert fidelity._faces_in_workers(faces, 0.05) == {} and pool.jobs == n
    monkeypatch.setattr(workers, "same_numbers", lambda p: True)
    monkeypatch.setattr(meshguard, "_learned", {"a face": 1})               # (what the guard here has learned the workers don't know)
    assert fidelity._faces_in_workers(faces, 0.05) == {} and pool.jobs == n


def test_the_face_rule_asks_as_far_out_as_the_face_it_doubts(part, mesh, monkeypatch):
    """A corner off its own face is that face's fault only if no other face is nearer: so the others are asked as far out as its own face lies."""
    asked, real, own = [], fidelity._NearFaces.distance, fidelity._point_to
    faces = fidelity._Faces(part).faces
    monkeypatch.setattr(fidelity._NearFaces, "distance", lambda s, p, reach: asked.append((p, reach)) or real(s, p, reach))
    check(monkeypatch, part, mesh, near=True)
    assert asked
    for p, reach in asked:
        assert reach >= 0.02 and (reach == 0.02 or reach >= min(own(p, f) for f in faces) * (1 - 1e-9))


def test_a_face_the_worker_could_only_mesh_coarsely_comes_back(part, monkeypatch):
    from mmm.cad import _brep_text
    faces, real = fidelity._Faces(part).faces[:4], fidelity.tessellate_faces
    B, comp = BRep_Builder(), TopoDS_Compound()
    B.MakeCompound(comp)
    for f in faces:
        B.Add(comp, f)
    whole = fidelity._check_job((_brep_text(comp), 0.05, 4))
    for k, (note, what) in enumerate((("coarse", {0: 0.2}), ("unmeshed", [1]), ("retried", {2}), ("touched", {3}))):
        def spoiled(*a, notes=None, **kw):
            got = real(*a, notes=notes, **kw)
            notes[note] = what
            return got
        monkeypatch.setattr(fidelity, "tessellate_faces", spoiled)
        got = fidelity._check_job((_brep_text(comp), 0.05, 4))
        assert [g is None for g in got] == [i == k for i in range(4)]
        assert all(bits(list(g)) == bits(list(w)) for g, w in zip(got, whole) if g is not None)


class OneByOne:
    """A pool of one worker whose pieces come back one after the other, each after ``seconds``; from piece ``stuck`` on, none does until ``free`` is set."""

    def __init__(self, seconds, stuck=None):
        self.seconds, self.stuck, self.jobs, self.free, self.one = seconds, stuck, 0, threading.Event(), ThreadPoolExecutor(1)

    def submit(self, f, job):
        self.jobs += 1
        got, stays = f(job), self.stuck is not None and self.jobs >= self.stuck
        return self.one.submit(lambda: (self.free.wait(60) if stays else time.sleep(self.seconds), got)[1])


def test_a_slow_worker_is_waited_for_as_long_as_pieces_come_back(part, monkeypatch):
    """The limit runs from the last piece that came back: a large part's pieces may take longer than it together."""
    pool, given_up, faces = OneByOne(0.5), [], fidelity._Faces(part).faces
    monkeypatch.setattr(fidelity, "POOL_SECONDS", 1.0)
    monkeypatch.setattr(fidelity, "POOL_PIECE", 3)          # (a large part: more pieces than workers, each small enough to come back in time)
    monkeypatch.setattr(workers, "abandoned", lambda: given_up.append(1))
    with_pool(monkeypatch, pool)
    t = time.perf_counter()
    got = fidelity._faces_in_workers(faces, 0.05)
    assert time.perf_counter() - t > 1.3 and pool.jobs == -(-len(faces) // 3) > 3 and sorted(got) == list(range(len(faces))) and not given_up


def test_a_stuck_worker_is_given_up_and_its_faces_done_here(part, mesh, monkeypatch):
    monkeypatch.setattr(workers, "get", lambda wait=True: None)
    alone = check(monkeypatch, part, mesh, near=True, pool=True)
    pool, given_up, came, real = OneByOne(0.0, stuck=3), [], [], fidelity._faces_in_workers
    monkeypatch.setattr(fidelity, "POOL_SECONDS", 0.5)
    monkeypatch.setattr(workers, "abandoned", lambda: given_up.append(1))
    monkeypatch.setattr(fidelity, "_faces_in_workers", lambda *a: (lambda g: came.append(len(g)) or g)(real(*a)))
    with_pool(monkeypatch, pool)
    try:
        t = time.perf_counter()
        assert check(monkeypatch, part, mesh, near=True, pool=True) == alone
        assert time.perf_counter() - t < 30 and given_up == [1]         # (the workers are restarted after this part)
        assert 0 < came[0] < len(fidelity._Faces(part).faces)           # (what did come back is used)
    finally:
        pool.free.set()


def test_nothing_is_asked_or_written_twice(part, monkeypatch):
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from mmm import cad
    asked, wrote, again = [], [], []
    blown, text, trip = fidelity.face_blown_up, cad._brep_text, fidelity._round_trip
    monkeypatch.setattr(fidelity, "face_blown_up", lambda f, *a: asked.append(1) or blown(f, *a))
    monkeypatch.setattr(cad, "_brep_text", lambda s: wrote.append(1) or text(s))
    monkeypatch.setattr(fidelity, "_round_trip", lambda s: again.append(TopExp_Explorer(s, TopAbs_FACE).More()) or trip(s))
    pool = Here()
    with_pool(monkeypatch, pool)
    fidelity.tessellate(part, 0.05, notes={"want_uv": True, "in_workers": True})
    assert len(asked) == len(fidelity._Faces(part).faces) and len(wrote) == pool.jobs == pieces(part, 3) and not any(again)


def a_face_short(shape):
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    B, comp, ex = BRep_Builder(), TopoDS_Compound(), TopExp_Explorer(shape, TopAbs_FACE)
    B.MakeCompound(comp)
    ex.Next()
    while ex.More():
        B.Add(comp, ex.Current())
        ex.Next()
    return comp


@pytest.mark.parametrize("spoil", [lambda shape: None, a_face_short], ids=["not at all", "a face short"])
def test_a_text_this_process_cant_read_back_leaves_its_faces_here(part, monkeypatch, spoil):
    from mmm import cad
    faces, real, n, calls = fidelity._Faces(part).faces, cad._brep_from_text, pieces(part, 3), []
    with_pool(monkeypatch, Here())
    monkeypatch.setattr(cad, "_brep_from_text", lambda d: calls.append(1) or (spoil(real(d)) if len(calls) == n + 2 else real(d)))       # (n readings are the workers', the second after them is spoilt)
    got = fidelity._faces_in_workers(faces, 0.05)
    assert len(calls) == 2 * n and sorted(got) == [i for i in range(len(faces)) if i % n != 1]
    for i, (answer, face) in got.items():
        assert max(fidelity._point_to(p, f) for p in answer[0][::5] for f in (face, faces[i])) < 1e-5       # (and each face comes with its own answer)
