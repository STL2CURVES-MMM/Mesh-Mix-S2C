"""Pieces of the segmentation asked ahead in the worker processes (2026-12-30, mmm/piecework.py; EFF_SHARE_JOINS, _JUDGE, _CELLS, _CLAIM, _LOOSE): the segmentation comes out the same,
surface for surface and mark for mark, with none, two, four or eight workers and as it does without the switches. The shapes are made here."""
import time

import mms2c  # noqa: F401  (first, before numpy: it pins the numbers library, or the workers are refused)
import numpy as np
import pytest

from mms2c import workers
from mmm import cad, faults, meshio, piecework
from mmm.fitting import Cylinder, Plane, Torus
from mmm.report import NULL
from oldway import old_way  # noqa: E402,F401  (each test turns its own switch on)

SWITCHES = ("JOINS", "JUDGE", "CELLS", "CLAIM", "LOOSE")
TOL = 0.05


def _wall(rows=8, steps=48, r=10.0, off=0.0, seed=3):
    """A closed tube's outer wall, its corners moved off it by up to `off`: V, F, and which quarter of the turn each triangle lies in."""
    rng = np.random.default_rng(seed)
    t, z = np.linspace(0, 2 * np.pi, steps, endpoint=False), np.linspace(0, 20, rows + 1)
    T, Z = np.meshgrid(t, z, indexing="ij")
    q = r + rng.uniform(-off, off, T.shape)
    V = np.stack([q * np.cos(T), q * np.sin(T), Z], axis=-1).reshape(-1, 3)
    at = np.arange(steps * (rows + 1)).reshape(steps, rows + 1)
    nx = np.roll(at, -1, axis=0)
    a, b, c, d = at[:, :-1].ravel(), nx[:, :-1].ravel(), nx[:, 1:].ravel(), at[:, 1:].ravel()
    part = np.repeat(np.arange(steps) * 4 // steps, rows)
    return V, np.vstack([np.c_[a, b, c], np.c_[a, c, d]]), np.r_[part, part]


def _tubes(n=6, off=0.0):
    """n tubes beside each other, of different radii, as one mesh; the triangles of each tube's quarters."""
    Vs, Fs, sets, nv, nf = [], [], [], 0, 0
    for k in range(n):
        V, F, part = _wall(r=6.0 + k, off=off, seed=k)
        Vs.append(V + [40.0 * k, 0, 0])
        Fs.append(F + nv)
        sets += [(k, np.nonzero(part == q)[0] + nf) for q in range(4)]
        nv += len(V)
        nf += len(F)
    return np.vstack(Vs), np.vstack(Fs), sets


def _seg(off=0.0, wrong=0.02, shared=False):
    """A segmenter whose regions are the tubes' quarters, each held by a cylinder of its own a little off (or the four of a tube by one between them)."""
    V, F, sets = _tubes(off=off)
    sh = meshio.Shell(V, F)
    seg = cad.Segmenter(sh.V, sh.F, sh.topo, TOL, NULL)
    seg.sf_lab = np.arange(len(F))
    seg.lone = np.ones(len(F), dtype=bool)
    seg.tiers, seg.exact_lim, seg.loose_v, seg.loose_cand = True, 2e-4, None, None
    seg.label = np.zeros(len(F), dtype=np.int64)
    of = {}
    for i, (k, f) in enumerate(sets):
        if not shared or k not in of:
            of[k] = Cylinder(np.array([40.0 * k, 0, 0]), np.array([0, 0, 1.0]), 6.0 + k + wrong * (0.2 + 0.1 * (i % 4)))
        seg.regions.append(cad.Region(of[k], f, 1.0))
        seg.label[f] = i
    return seg


def _held(seg):
    """Everything a step can leave on the regions, and which of them hold one surface between them."""
    names = {}
    return [(r.kind, np.asarray(r.faces).tolist(), r.sense, names.setdefault(id(r.prim), len(names)),
             {k: np.asarray(v).tobytes() for k, v in sorted(r.prim.__dict__.items()) if not k.startswith("_")}) for r in seg.regions], seg.label.tolist()


@pytest.fixture
def shared_out(monkeypatch):
    """A function that switches the sharing on with so many workers (0: none), whatever the size of the work."""
    monkeypatch.setattr(piecework, "LEAST", 0)
    for n in SWITCHES:
        monkeypatch.setattr(piecework, n, False)

    def on(n):
        workers.stop()
        monkeypatch.setattr(workers, "WORKERS", max(n, 1))
        monkeypatch.setattr(workers, "_free_memory", lambda: None)
        for s in SWITCHES:
            monkeypatch.setattr(piecework, s, True)
        if n:
            workers.start(100)
            assert workers.get() is not None
    yield on
    workers.stop()


def _claim(seg):
    return seg._claim_locked()


def _judge(seg):
    from mmm import stated
    return [stated._judged_ahead(seg, list(range(len(seg.regions))))[id(r)]() if piecework.JUDGE else stated.judge(seg, r) for r in seg.regions][:0]


STEPS = {"joins": (lambda s: s._pool_pieces(), dict(off=0.0005, wrong=0.0)),
         "claim": (_claim, dict(off=0.0, wrong=0.02)),
         "claim of shared surfaces": (_claim, dict(off=0.0, wrong=0.0, shared=True)),
         "judge": (_judge, dict(off=0.0, wrong=0.02))}


@pytest.mark.parametrize("name", list(STEPS))
def test_a_step_comes_out_the_same_on_any_number_of_processes(name, shared_out, monkeypatch):
    step, how = STEPS[name]
    for locked in (True, False):
        def made():
            seg = _seg(**how)
            for r in seg.regions:
                if locked and name.startswith("claim"):
                    r.prim.locked = True
            return seg
        for s in SWITCHES:
            monkeypatch.setattr(piecework, s, False)
        plain = made()
        said = step(plain)
        if name == "joins":
            assert said > 0
        for n in (0, 2, 7) if locked else (2,):
            shared_out(n)
            if n and not workers.same_numbers(workers.get()):
                pytest.skip("numpy was loaded before the engine here, so the workers' last digits differ")
            seg = made()
            assert step(seg) == said
            assert _held(seg) == _held(plain), n


def test_the_answers_come_from_the_workers_and_name_the_callers_own_surfaces(shared_out):
    shared_out(2)
    if not workers.same_numbers(workers.get()):
        pytest.skip("numpy was loaded before the engine here, so the workers' last digits differ")
    seg = _seg(wrong=0.0)
    here = piecework.Ahead._here
    try:
        def fails(self, k):
            time.sleep(0.1)
            raise ValueError("asked here")
        piecework.Ahead._here = fails
        ahead = piecework.run(seg, "judge", [(i,) for i in range(len(seg.regions))], seg.regions)
        got = {}
        for _ in range(40):        # (this process fails each question, so what is there came from a worker)
            got = ahead.got
            if len(got) >= 1:
                break
            time.sleep(0.05)
            ahead = piecework.run(seg, "judge", [(i,) for i in range(len(seg.regions))], seg.regions)
    finally:
        piecework.Ahead._here = here
    assert got
    for k, (stated_, keep, _, _) in got.items():
        assert stated_ and keep is seg.regions[k].prim      # (the surface held already: the very object, not a copy)


def test_a_new_surface_keeps_the_marks_and_what_the_old_one_held():
    p = Cylinder(np.zeros(3), np.array([0, 0, 1.0]), 2.0)
    p.locked, p.zr = True, np.array([1.0, 2.0])
    reg = cad.Region(p, np.arange(3), 1.0)
    q = Cylinder(np.ones(3), np.array([0, 0, 1.0]), 3.0)
    q.locked, q.zr = True, p.zr
    back = piecework._unpack(piecework._pack((True, q, p, 0.5), piecework._owned({4: reg})), {4: reg})
    assert back[2] is p and back[1] is not q and type(back[1]) is Cylinder
    assert back[1].zr is p.zr and list(back[1].__dict__) == list(q.__dict__) and np.array_equal(back[1].a, q.a)


def test_only_numbers_travel():
    p = Plane(np.zeros(3), np.array([0, 0, 1.0]))
    assert piecework.travels(p)
    p.model = object()
    assert not piecework.travels(p)
    assert piecework.travels(Torus(np.zeros(3), np.array([0, 0, 1.0]), 5.0, 1.0))


def test_a_question_that_asks_for_what_was_left_out_is_worked_out_here(shared_out, monkeypatch):
    """(the worker's copy has no labels: it says so instead of answering from nothing)"""
    seg = _seg()
    away = piecework._away
    big, small = piecework._share(seg, dict(enumerate(seg.regions)), None)
    copy_, regs, _, _ = away(big, small)
    with pytest.raises(piecework.LeftOut):
        copy_.label
    with pytest.raises(AttributeError):
        copy_.never_there
    assert np.array_equal(copy_.V, seg.V) and len(regs) == len(seg.regions)
    workers.memo.clear()
    workers.unshare(small)
    piecework.forget(seg)
    assert seg not in piecework._big


def test_what_a_question_remembers_of_strips_is_its_own():
    seg = _seg()
    seg._strip_memo = was = {"asked": 1}
    with piecework._alone(seg):
        assert "_strip_memo" not in seg.__dict__
        seg._strip_memo = {"other": 2}
    assert seg._strip_memo is was


def test_no_pair_that_agrees_is_left_out():
    """(EFF_CLAIM_NEAR) Pieces in groups and by themselves, some with no corners at all: every pair whose median lies within reach is among those that may."""
    rng = np.random.default_rng(2)
    prims, points = [], []
    for k in range(30):
        c = Cylinder(np.array([rng.integers(0, 4) * 0.4, 0, 0]), np.array([0, 0, 1.0]), 5.0 + 0.01 * rng.integers(0, 6))
        t, z = rng.uniform(0, 6, k % 7), rng.uniform(0, 9, k % 7)
        prims.append(c)
        points.append(c.a + np.c_[c.r * np.cos(t), c.r * np.sin(t), z] if k % 7 else np.zeros((0, 3)))
    near = cad._maybe_near(prims, points, 0.02)
    asked = np.array([[len(q) > 0 and float(np.median(p.distance(q))) <= 0.02 for q in points] for p in prims])
    assert (near | ~asked).all() and asked.any()
    assert near.sum() < 1.2 * asked.sum() + 5


def test_the_splits_run_out_at_the_same_cell(monkeypatch):
    """The cells of one call share a number of splits, counted in the order they were always worked in."""
    rng = np.random.default_rng(1)
    x = np.linspace(-10, 10, 25)
    X, Y = np.meshgrid(x, x, indexing="ij")
    V = np.stack([X, Y, 1.5 * np.sin(X) * np.cos(Y) + rng.uniform(-.01, .01, X.shape)], axis=-1).reshape(-1, 3)
    at = np.arange(len(V)).reshape(25, 25)
    a, b, c, d = at[:-1, :-1].ravel(), at[1:, :-1].ravel(), at[1:, 1:].ravel(), at[:-1, 1:].ravel()
    sh = meshio.Shell(V, np.vstack([np.c_[a, b, c], np.c_[a, c, d]]))
    seg = cad.Segmenter(sh.V, sh.F, sh.topo, 0.01, NULL)
    f = np.arange(len(sh.F))
    todo = [(f[(sh.V[sh.F].mean(1)[:, 0] > lo) & (sh.V[sh.F].mean(1)[:, 0] <= lo + 5)], np.array([0, 0, 1.0])) for lo in (-10, -5, 0, 5)]
    for splits in (0, 1, 3, 5, 9, 400):
        monkeypatch.setattr(cad, "CELL_SPLITS", splits)
        old, _ = cad._cells_from(seg, list(todo), splits)
        new = cad._cells_side_by_side(seg, list(todo))
        assert [r.faces.tolist() for r in old] == [r.faces.tolist() for r in new]
        assert all(np.array_equal(p.prim.ctrl, q.prim.ctrl) for p, q in zip(old, new))


def test_workers_refused_for_their_last_digits_are_said_once(monkeypatch, capsys):
    class Job:
        def exception(self):
            return None

        def result(self):
            return "other digits"

    class Pool:
        def submit(self, f):
            return Job()
    said = []
    monkeypatch.setattr(faults, "event", lambda what, detail="": said.append(what))
    monkeypatch.setattr(workers, "SAY_REFUSED", True)
    pool = Pool()
    assert not workers.same_numbers(pool) and not workers.same_numbers(pool)
    assert len(said) == 1 and "last digit" in said[0]
    assert "one core" in capsys.readouterr().err
    monkeypatch.setattr(workers, "SAY_REFUSED", False)
    assert not workers.same_numbers(Pool()) and len(said) == 1
