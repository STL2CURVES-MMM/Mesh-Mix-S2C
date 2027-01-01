"""The faces a building round takes over (DESIGN_ROUND_FACES, roundfaces.py) and the rounds' work in the worker
processes (EFF_ROUND_CORES, DESIGN_READ_SPLIT, roundcores.py) in one engine, with and without strip trials (DESIGN_NO_STRIP_TRIAL). Each has tests of
its own; these ask what they do to each other: two memories of one thing, a key carried by a copy, a border made in a worker for a corner taken over."""
import os
import subprocess
import sys
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import mms2c  # noqa: E402,F401
import test_round_faces as shaft  # noqa: E402
from mmm import cad, fitting, keptcheck, regular, roundcores  # noqa: E402

ALL = frozenset(roundcores.ALL)


@pytest.fixture
def faces():
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox

    cad._cache_clear()
    yield roundcores._faces_in(BRepPrimAPI_MakeBox(2.0, 3.0, 4.0).Shape())
    cad._cache_clear()


def _asm(faces):
    return SimpleNamespace(region_faces=dict(enumerate(faces)), face_keys=None)


def test_a_job_asks_nothing_of_the_memory_the_rounds_keep(faces, monkeypatch):
    """A worker lives through many rounds and parts: an answer it kept there would hang on which jobs it was given before."""
    from mmm import stepio

    monkeypatch.setattr(cad, "_ROUND_FACES", True)
    monkeypatch.setattr(roundcores, "WHAT", ALL)
    cad._cache["saved"].update({cad._face_key(f): True for f in faces})     # (planted: every one of them said to be broken)
    kept = dict(cad._cache["saved"])
    assert roundcores._saved_job(roundcores._bundle(faces), len(faces), stepio._model_unit, 0.0) == frozenset()
    assert cad._cache["saved"] == kept


def test_a_face_read_back_before_is_not_written_again(faces, monkeypatch):
    monkeypatch.setattr(cad, "_ROUND_FACES", True)
    monkeypatch.setattr(keptcheck, "ON", False)
    monkeypatch.setattr(roundcores, "WHAT", ALL)
    monkeypatch.setattr(roundcores, "pool", lambda: None)
    written, was = [], roundcores._saved_job
    monkeypatch.setattr(roundcores, "_saved_job", lambda data, n, *a: written.append(n) or was(data, n, *a))
    assert cad._broken_when_saved(_asm(faces[:4])) == set() and sum(written) == 4
    assert cad._broken_when_saved(_asm(faces)) == set() and sum(written) == 6
    cad._cache["saved"][cad._face_key(faces[2])] = True         # (a face found broken before stays so)
    assert cad._broken_when_saved(_asm(faces)) == {2} and sum(written) == 6


def test_a_kept_answer_of_the_read_back_is_asked_again_by_the_check(faces, monkeypatch):
    monkeypatch.setattr(cad, "_ROUND_FACES", True)
    monkeypatch.setattr(keptcheck, "ON", True)
    monkeypatch.setattr(roundcores, "WHAT", ALL)
    monkeypatch.setattr(roundcores, "pool", lambda: None)
    said = []
    monkeypatch.setattr(keptcheck, "same", lambda store, was, fresh, *a, **k: said.append((store, was, fresh)))
    cad._broken_when_saved(_asm(faces))
    cad._cache["saved"][cad._face_key(faces[1])] = True
    cad._broken_when_saved(_asm(faces))
    said = [(a, b) for s, a, b in said if s == "faces read back"]
    assert len(said) == 6 and [x for x in said if x[0] != x[1]] == [(True, False)]


def test_the_checks_ahead_go_by_the_key_a_face_carries(faces, monkeypatch):
    """A face taken over is a copy with other bytes: asked by those, every one would be checked again in every round."""
    monkeypatch.setattr(roundcores, "pool", lambda: None)
    asked, was = [], roundcores._checks_job
    monkeypatch.setattr(roundcores, "_checks_job", lambda data, n: asked.append(n) or was(data, n))
    first = roundcores.checks_ahead(_asm(faces))
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
    from OCP.TopoDS import TopoDS

    copies = [TopoDS.Face(BRepBuilderAPI_Copy(f, True, False).Shape()) for f in faces]
    again = roundcores.checks_ahead(_asm(copies), lambda asm, r, f: first[r])
    assert again == first and sum(asked) == 6 and set(first.values()) <= cad._cache["sound"]


def test_a_border_refused_in_a_worker_is_made_here_at_a_corner_loosened_since(monkeypatch):
    made = []
    monkeypatch.setattr(roundcores, "_put", lambda *a: made.append(1) or True)
    chain = SimpleNamespace(id=0, verts=[3, 5])
    got = {"turned_down": True, "from": [0.1, 0.2]}
    asm = SimpleNamespace(vtol={3: 0.1, 5: 0.2}, ahead={0: got})
    assert roundcores.put(asm, chain) and made
    asm.ahead, asm.vtol[5] = {0: got}, 0.3
    assert not roundcores.put(asm, chain)


@pytest.mark.parametrize("off", [False, True])
def test_no_shell_is_built_for_a_strip_trial(monkeypatch, off):
    tried = []
    monkeypatch.setattr(cad, "_NO_STRIP_TRIAL", off)
    monkeypatch.setattr(cad, "_self_crossing_regions", lambda asm: {0})
    monkeypatch.setattr(cad.Segmenter, "_absorb_self_crossing_strips", lambda self, *a, **k: tried.append(1) and False)
    cad.build_cad_shell(shaft.shaft(), shaft.TOL, shaft.Log())
    assert bool(tried) is not off


@pytest.mark.parametrize("faces_on", ["0", "1"])
def test_none_one_and_four_processes_give_the_same(faces_on):
    code = ("import sys; sys.path.insert(0, sys.argv[1]); sys.path.insert(0, sys.argv[2])\n"
            "import mms2c, time\n"
            "from _pytest.monkeypatch import MonkeyPatch\n"
            "import test_round_faces as t\n"
            "from mms2c import workers\n"
            "from mmm import roundcores as c\n"
            "if __name__ == '__main__':\n"
            "    c.BORDERS_LEAST, c.READ_FACES, c.TESS_FACES = 1, 3, 2\n"
            "    n = int(sys.argv[3])\n"
            "    if n:\n"
            "        workers._start(n); workers.get(wait=True)\n"
            "        end = time.time() + 60\n"
            "        while c.pool() is None and time.time() < end: time.sleep(0.1)\n"
            "    else:\n"
            "        workers.start = lambda *a: None\n"
            "    print('SHA', t.digest(t.build(MonkeyPatch(), sys.argv[4] == '1', times=2)[1]))\n"
            "    print('N', c._count.get('jobs in the workers', 0), c._count.get('jobs here', 0))\n"
            "    workers.finish(); workers.stop()\n")
    here, sha, by = os.path.dirname(os.path.abspath(__file__)), {}, {}
    env = {**os.environ, "EFF_ROUND_CORES": "1", "DESIGN_READ_SPLIT": "1", "DESIGN_ROUND_FACES": faces_on, "OPENBLAS_NUM_THREADS": "1"}
    for n in ("0", "1", "4"):
        p = subprocess.run([sys.executable, "-B", "-s", "-c", code, ROOT, here, n, faces_on], capture_output=True, text=True, env=env,
                           stdin=subprocess.DEVNULL, timeout=200)
        lines = {x.split()[0]: x.split()[1:] for x in p.stdout.splitlines() if x.startswith(("SHA ", "N "))}
        assert "SHA" in lines, p.stderr[-2000:]
        sha[n], by[n] = lines["SHA"], [int(x) for x in lines["N"]]
    print(by)
    assert sha["0"] == sha["1"] == sha["4"]
    assert by["0"][0] == 0 and by["4"][0] > 0


def _walls():
    """Three walls within 0.05 degrees of each other, each its own strip of triangles: tidied, they get one direction."""
    def wall(at, lean):
        x, z = np.meshgrid(np.linspace(0, 10, 4), np.linspace(0, 8, 4), indexing="ij")
        return np.c_[x.ravel(), (at + np.tan(np.radians(lean)) * z.ravel()), z.ravel()]
    V, F = np.vstack([wall(0.0, 0.0), wall(5.0, 0.05), wall(9.0, 0.02)]), []
    for w in range(3):
        for i in range(3):
            for j in range(3):
                a = 16 * w + 4 * i + j
                F += [(a, a + 4, a + 5), (a, a + 5, a + 1)]
    F = np.array(F)
    seg = SimpleNamespace(V=V, F=F, tol=0.02, fa=np.ones(len(F)), nb=np.full((len(F), 3), -1))
    regs = []
    for w in range(3):
        f = np.arange(18 * w, 18 * w + 18)
        regs.append(cad.Region(fitting.Plane.fit(V[np.unique(F[f])], None), f, 1.0))
    return seg, np.repeat(np.arange(3), 18), regs


def test_what_stands_isnt_moved_and_a_new_surface_settles_to_it(monkeypatch):
    monkeypatch.setenv("DESIGN_NOISE_VETO", "0")        # (these walls' corners lie on them exactly: the veto would let none turn)
    seg, labels, regs = _walls()
    first = [r.prim for r in regs]
    regular.regularise(seg, labels, regs, {id(regs[1])})        # (the leaning wall was settled by an earlier round)
    assert regs[1].prim is first[1]
    for k in (0, 2):
        assert abs(float(regs[k].prim.n @ first[1].n)) > 1.0 - 1e-14, k


def test_surfaces_are_tidied_until_nothing_moves(monkeypatch):
    seg, labels, regs = _walls()
    moves = [0.01, 0.01, 0.0, 0.0]

    def once(seg, labels, regions, held=()):
        d = moves.pop(0)
        if d:
            regions[0].prim = fitting.Plane(regions[0].prim.origin + d * regions[0].prim.n, regions[0].prim.n)

    monkeypatch.setattr(regular, "regularise", once)
    monkeypatch.setattr(regular, "_file_floor", lambda s: 1e-6)
    assert regular.regularise_to_rest(seg, labels, regs, (), 6) == 3
    moves[:] = [0.01] * 9
    assert regular.regularise_to_rest(seg, labels, regs, (), 6) == 6


def test_the_check_leaves_the_new_faces_in_the_files_they_are_in_without_it(faces, monkeypatch):
    """A verdict can hang on who else is in the file: with the kept faces among the new ones, the check asked another question."""
    monkeypatch.setattr(cad, "_ROUND_FACES", True)
    monkeypatch.setattr(roundcores, "WHAT", ALL)
    monkeypatch.setattr(roundcores, "pool", lambda: None)
    written, was = [], roundcores._saved_job
    monkeypatch.setattr(roundcores, "_saved_job", lambda data, n, *a: written.append(data) or was(data, n, *a))
    files = {}
    for on in (False, True):
        cad._cache_clear()
        monkeypatch.setattr(keptcheck, "ON", on)
        cad._broken_when_saved(_asm(faces[:4]))
        written.clear()
        cad._broken_when_saved(_asm(faces))
        files[on] = list(written)
    assert len(files[False]) == 1 and files[False][0] in files[True] and len(files[True]) == 2
