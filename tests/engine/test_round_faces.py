"""DESIGN_ROUND_FACES (2026-12-30): a building round takes over the faces the round before didn't change, with what
was found out about them, and builds, settles, checks and measures only the others (mmm/roundfaces.py).

The part is a stepped shaft: its faces touch in a row, so one that is fitted again has two neighbours and the rest must stand."""
import hashlib
import os
import subprocess
import sys

import numpy as np
import pytest

from mmm import cad, keptcheck, meshio, roundfaces

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOL = 0.02
STEPS = ((3.0, 4.0), (5.0, 3.0), (4.0, 5.0), (6.0, 2.0), (3.5, 4.0), (5.5, 3.0))      # radius, length


class Log:
    def __init__(self):
        self.lines = []

    def log(self, m="", *a, **k):
        self.lines.append(str(m))

    def __getattr__(self, name):
        return lambda *a, **k: None


def shaft(n=48):
    """The steps on one axis, closed at both ends; the triangles face outward."""
    rows, z = [], 0.0
    for r, length in STEPS:
        rows += [(r, z), (r, z + length)]
        z += length
    a = np.arange(n) * 2 * np.pi / n
    V = np.vstack([np.c_[r * np.cos(a), r * np.sin(a), np.full(n, h)] for r, h in rows] + [[[0, 0, 0]], [[0, 0, z]]])
    i, j = np.arange(n), (np.arange(n) + 1) % n
    F = []
    for k in range(len(rows) - 1):
        F += [np.c_[k * n + i, k * n + j, (k + 1) * n + j], np.c_[k * n + i, (k + 1) * n + j, (k + 1) * n + i]]
    last = (len(rows) - 1) * n
    F += [np.c_[np.full(n, len(V) - 2), j, i], np.c_[np.full(n, len(V) - 1), last + i, last + j]]
    return meshio.Shell(V, np.vstack(F).astype(np.int64))


def build(monkeypatch, on, times=1, look=None):
    """The shaft built, its third cylinder sent back ``times`` times as one that strays: the last assembler, its faces and
    regions, and the store."""
    made, asked = [], []
    monkeypatch.setattr(cad, "_ROUND_FACES", on)
    real, init, asm_build = cad._inaccurate_regions, roundfaces.RoundFaces.__init__, cad.CADAssembler.build

    def strays(seg, labels, asm, *a, **k):
        out = real(seg, labels, asm, *a, **k)
        if k.get("afresh"):
            return out
        asked.append(1)
        r = next((r for r, reg in enumerate(asm.regions) if reg.kind == "cylinder" and abs(reg.prim.r - 4.0) < 1e-3), None)
        return out | {r} if len(asked) <= times and r is not None else out

    def born(self):
        init(self)
        made.append(self)

    def built(self, progress=None):
        if look is not None:
            look(self, "before")
        got = asm_build(self, progress)
        if look is not None:
            look(self, "after")
        return got

    monkeypatch.setattr(cad, "_inaccurate_regions", strays)
    monkeypatch.setattr(roundfaces.RoundFaces, "__init__", born)
    monkeypatch.setattr(cad.CADAssembler, "build", built)
    asm, faces, regions = cad.build_cad_shell(shaft(), TOL, Log())
    monkeypatch.undo()
    return asm, faces, regions, made[0] if made else None


def valid(faces):
    from OCP.BRepCheck import BRepCheck_Analyzer
    return all(BRepCheck_Analyzer(f).IsValid() for f in faces)


def digest(faces):
    return hashlib.sha256(b"".join(cad._binary(f) for f in faces)).hexdigest()


def test_the_faces_away_from_the_change_are_taken_over(monkeypatch):
    asm, faces, regions, store = build(monkeypatch, True)
    n = store.counts
    # (the face fitted again and the two steps beside it are built anew; every other face stands)
    assert 0 < n["faces taken"] and n["faces"] - n["faces taken"] - len(shaft_faces()) <= 6
    assert valid(faces) and len(faces) == len(regions)
    _, was, before, none = build(monkeypatch, False)
    assert none is None
    assert sorted(r.kind for r in regions) == sorted(r.kind for r in before)


def shaft_faces():
    return range(2 * len(STEPS) + 1)


def test_kept_answers_are_the_ones_worked_out_afresh(monkeypatch):
    said = []
    monkeypatch.setattr(keptcheck, "ON", True)
    same = keptcheck.same

    def told(store, was, fresh, *a, **k):
        said.append((store, was, fresh))
        return same(store, was, fresh, *a, **k)

    monkeypatch.setattr(keptcheck, "same", told)
    with monkeypatch.context() as m:
        build(m, True, times=2)
    asked = {s for s, _, _ in said}
    assert {"faces read back", "faces checked valid", "regions measured against the mesh", "faces taken over from the build before"} <= asked
    for store, was, fresh in said:
        if store in ("faces read back", "faces checked valid", "faces checked for crossing wires", "regions measured against the mesh",
                     "faces taken over from the build before"):
            assert was == fresh, store


def test_the_build_taken_from_is_left_as_it_was(monkeypatch):
    """A trial that is refused goes back to the build before it: nothing the trial did may show there."""
    seen, was = [], {}

    def look(asm, when):
        if when == "before" and seen:
            last = seen[-1]
            was[id(last)] = {r: cad._face_key(f) for r, f in last.region_faces.items()}
        if when == "after":
            seen.append(asm)

    build(monkeypatch, True, look=look)
    assert len(seen) >= 2 and was
    for asm in seen[:-1]:
        assert {r: cad._face_key(f) for r, f in asm.region_faces.items()} == was[id(asm)]


def test_a_taken_face_carries_its_key_and_shares_its_borders(monkeypatch):
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopExp import TopExp_Explorer

    asm, faces, regions, store = build(monkeypatch, True)
    held = {}
    for f in faces:
        x = TopExp_Explorer(f, TopAbs_EDGE)
        mine = set()
        while x.More():
            mine.add(x.Current().__hash__())
            x.Next()
        for h in mine:
            held[h] = held.get(h, 0) + 1
    # (each circle bounds two faces, each seam and half circle its own: no border was left with a copy on each side)
    assert store.counts["faces taken"] and all(1 <= k <= 2 for k in held.values())
    borders = {e.__hash__() for c in asm.rg.chains for e in c.edges or ()}
    assert borders and all(held[h] == 2 for h in borders)


def test_a_surface_stands_only_for_the_triangles_it_was_tidied_for():
    from mmm import fitting

    store = roundfaces.RoundFaces()
    plane = fitting.Plane([0, 0, 0], [0, 0, 1])
    whole, half = cad.Region(plane, np.arange(8), 1.0), cad.Region(plane, np.arange(4), 1.0)
    assert not store.standing([whole])
    store.were_tidied([whole])
    assert store.standing([whole, half]) == {id(whole)}


@pytest.mark.parametrize("cores", ["4"])
def test_one_process_and_several_give_the_same(cores):
    code = ("import sys; sys.path.insert(0, sys.argv[1]); sys.path.insert(0, sys.argv[2])\n"
            "import mms2c\n"
            "from _pytest.monkeypatch import MonkeyPatch\n"
            "import test_round_faces as t\n"
            "from mms2c import workers\n"
            "if __name__ == '__main__':\n"
            "    if sys.argv[3] == 'pool':\n"
            "        workers.start(500000); workers.get(wait=True)\n"
            "    print('SHA', t.digest(t.build(MonkeyPatch(), True, times=2)[1]))\n"
            "    workers.finish(); workers.stop()\n")
    got = []
    here = os.path.dirname(os.path.abspath(__file__))
    for how in ("alone", "pool"):
        p = subprocess.run([sys.executable, "-X", f"cpu_count={cores if how == 'pool' else 1}", "-B", "-s", "-c", code, ROOT, here, how],
                           capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=200)
        got.append([x for x in p.stdout.splitlines() if x.startswith("SHA")])
        assert got[-1], p.stderr[-2000:]
    assert got[0] == got[1]


def test_the_check_sees_a_taken_face_that_is_out_of_its_place(monkeypatch):
    """(the check itself: a border taken over that lies a ten-thousandth of the part off)"""
    said, run = [], roundfaces._borders_run
    monkeypatch.setattr(roundfaces, "_borders_run", lambda asm, r: [(n, P + (1e-4 * asm.ext if asm._taken else 0.0)) for n, P in run(asm, r)])
    monkeypatch.setattr(cad.CADAssembler, "_taken", {}, raising=False)
    monkeypatch.setattr(keptcheck, "ON", True)
    monkeypatch.setattr(keptcheck, "same", lambda store, was, fresh, *a, **k: said.append((store, isinstance(was, str) and was == fresh)))
    with monkeypatch.context() as m:
        build(m, True)
    said = [ok for store, ok in said if store == "faces taken over from the build before"]
    assert said and not any(said)


def test_a_new_border_at_a_taken_corner_is_judged_by_the_corners_own_tolerance(monkeypatch):
    """A corner that ended loose in the build before let a border pass that didn't fit there: a straight border of a coarse cylinder
    came out as an arc, and both its faces failed."""
    from OCP.BRep import BRep_Tool

    loose, seen, ended = 0.4, [], []
    tolerances = cad.CADAssembler.compute_vertex_tolerances

    def begun(self):
        tolerances(self)
        seen.append([(float(self.vtol[v]), BRep_Tool.Tolerance_s(self._verts[v])) for v in getattr(self, "_ended", {}) if v in self._verts])

    def look(asm, when):
        if when == "after":
            ended.append([(float(asm.vtol[v]), BRep_Tool.Tolerance_s(x[1])) for v, x in getattr(asm, "_ended", {}).items() if asm._verts.get(v) is x[1]])
            for v, vertex in asm._verts.items():
                asm.vtol[v] = loose
                asm.B.UpdateVertex(vertex, 1.5 * loose)

    monkeypatch.setattr(cad.CADAssembler, "compute_vertex_tolerances", begun)
    store = build(monkeypatch, True, look=look)[3]
    assert store.counts["faces taken"] and any(seen) and any(ended)
    assert all(t < 0.1 * loose and own < 0.1 * loose for build_ in seen for t, own in build_)
    # (and the corner has it again once the borders are made: the faces taken over were found sound with it)
    assert all(t >= loose and own >= 1.5 * loose for build_ in ended for t, own in build_)


@pytest.mark.parametrize("why", ["not valid", "crosses itself", "broken once saved", "none made"])
def test_the_surface_of_a_face_that_failed_does_not_stand(why):
    """It failed the same way again on the same surface: a cylinder of 2,741 triangles ended as five freeform faces."""
    from types import SimpleNamespace

    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox

    from mmm import fitting, roundcores

    faces = roundcores._faces_in(BRepPrimAPI_MakeBox(2.0, 3.0, 4.0).Shape())[:2]
    regs = [cad.Region(fitting.Plane([0, 0, k], [0, 0, 1]), np.arange(4 * k, 4 * k + 4), 1.0) for k in range(2)]
    keys = [cad._face_key(f) for f in faces]
    store = roundfaces.RoundFaces()
    store.were_tidied(regs)
    asm = SimpleNamespace(regions=regs, region_faces=dict(enumerate(faces)), face_keys=None)
    store.chains = SimpleNamespace(asm=asm, regions={roundfaces._region_id(reg): r for r, reg in enumerate(regs)})
    cad._cache_clear()
    try:
        cad._cache["sound"].update(keys)
        assert store.standing(regs) == {id(r) for r in regs}
        if why == "not valid":
            cad._cache["sound"].discard(keys[1])
        elif why == "none made":
            del asm.region_faces[1]
            asm.face_keys = None
        else:
            cad._cache["cross" if why == "crosses itself" else "saved"][keys[1]] = True
        assert store.standing(regs) == {id(regs[0])}
    finally:
        cad._cache_clear()


def test_a_surface_widened_in_place_has_another_name():
    class Swept:
        kind, s_range, t_range = "freeform", (0.0, 1.0), (0.0, 1.0)

    s, store = Swept(), roundfaces.RoundFaces()
    was = store._prim(s)
    assert store._prim(s) == was
    s.t_range = (0.0, 2.0)
    assert store._prim(s) != was
