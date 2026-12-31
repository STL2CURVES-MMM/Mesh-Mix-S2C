"""EFF_LOOK_CORES: the second look's corners measured in the worker processes, the same numbers to the last bit (roundcores.corners, cad._corners_from)."""
import types

import numpy as np
import pytest

from mmm import cad, roundcores


def _box_and_cylinder():
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    out = []
    for s in (BRepPrimAPI_MakeBox(4.0, 3.0, 2.0).Shape(), BRepPrimAPI_MakeCylinder(1.0, 5.0).Shape()):
        ex = TopExp_Explorer(s, TopAbs_FACE)
        while ex.More():
            out.append(TopoDS.Face(ex.Current()))
            ex.Next()
    return out


class _Pool:
    """Three workers that aren't there: what is sent to them is done at once, from the very bytes."""
    _processes = (1, 2, 3)

    def __init__(self):
        self.sent = 0

    def submit(self, fn, *job):
        from concurrent.futures import Future
        import pickle

        self.sent += 1
        f = Future()
        f.set_running_or_notify_cancel()
        f.set_result(pickle.loads(pickle.dumps(fn(*pickle.loads(pickle.dumps(job))))))
        return f


@pytest.mark.parametrize("n, sent", [(7, 0), (39, 0), (40, 2), (501, 12)])
@pytest.mark.parametrize("footed", [[], [0, 6]])
def test_the_same_numbers_in_the_same_order(monkeypatch, n, sent, footed):
    faces, P = _box_and_cylinder(), np.random.default_rng(3).uniform(-3, 6, (n, 3))
    one = cad._corners_from(faces, footed, P)
    p = _Pool()
    monkeypatch.setattr(roundcores, "pool", lambda: p)
    assert np.array_equal(roundcores.corners(faces, footed, P), one) and p.sent == sent
    monkeypatch.setattr(roundcores, "pool", lambda: None)
    assert np.array_equal(roundcores.corners(faces, footed, P), one)


@pytest.mark.parametrize("foot_any, turned", [(False, False), (False, True), (True, False)])
def test_the_second_look_asks_as_it_did(monkeypatch, foot_any, turned):
    """Region 0 holds the triangle, 1 is beside it, 2 has no face and 3 is elsewhere."""
    faces = _box_and_cylinder()
    asm = types.SimpleNamespace(region_faces={0: faces[0], 1: faces[6], 3: faces[2]}, regions=[None] * 4)
    seg = types.SimpleNamespace(F=np.array([[0, 1, 2], [2, 1, 3], [2, 3, 4], [5, 6, 7]]))
    C = np.random.default_rng(4).uniform(-3, 6, (45, 3))
    monkeypatch.setattr(cad, "_FOOT_ANY", foot_any)
    monkeypatch.setattr(cad, "_TURNED_FOOT", turned)
    monkeypatch.setattr(cad, "_foot_held", lambda regions, r: r == 1)
    monkeypatch.setattr(roundcores, "pool", lambda: None)
    got = []
    for on in (False, True):
        monkeypatch.setattr(cad, "_LOOK_CORES", on)
        got.append(cad._look_measure(seg, asm, np.array([0, 1, 2, 3]), np.array([0]), C, C, None, 0.0, "00", "corner_array"))
    assert np.array_equal(*got) and got[0].shape == (45,)


@pytest.mark.parametrize("footed", [[], [0, 6]])
@pytest.mark.parametrize("own", [[0], [0, 6]])
def test_the_largest_of_the_jobs_is_the_largest(monkeypatch, own, footed):
    faces, P = _box_and_cylinder(), np.random.default_rng(5).uniform(-3, 6, (200, 3))
    one, p = cad._look_nearest_max(faces, P, own, None, [cad._FootOnFace(faces[i], True) for i in footed]), _Pool()
    assert one == cad._corners_from(faces, footed, P).max() > 0
    monkeypatch.setattr(roundcores, "pool", lambda: p)
    assert roundcores.nearest_max(faces, footed, own, P) == one and p.sent == 10
    monkeypatch.setattr(roundcores, "pool", lambda: None)
    assert roundcores.nearest_max(faces, footed, own, P) == one


@pytest.mark.parametrize("against, shared", [(None, True), ((0.0, 9.0), False)])
def test_only_a_whole_figure_is_shared(monkeypatch, against, shared):
    """(a trial's figure ends at the first point that loses: that is quick, and depends on the points' order)"""
    faces = _box_and_cylinder()
    asm = types.SimpleNamespace(region_faces={0: faces[0], 1: faces[6]}, regions=[None] * 2)
    seg = types.SimpleNamespace(F=np.array([[0, 1, 2], [2, 1, 3]]))
    U = np.random.default_rng(6).uniform(-3, 6, (45, 3))
    asked = []
    real = roundcores.nearest_max
    monkeypatch.setattr(roundcores, "nearest_max", lambda *a: asked.append(1) or real(*a))
    for name, on in (("_LOOK_SEEDED", True), ("_LOOK_STOP", True), ("_FOOT_ANY", False), ("_TURNED_FOOT", False)):
        monkeypatch.setattr(cad, name, on)
    got = []
    for on in (False, True):
        monkeypatch.setattr(cad, "_LOOK_CORES", on)
        got.append(cad._look_measure(seg, asm, np.array([0, 1]), np.array([0]), U[:3], U, None, 0.0, "00", "under", against))
    assert got[0] == got[1] > 0 and bool(asked) == shared


@pytest.mark.parametrize("foot_any, turned, asked_of", [(False, False, set()), (False, True, {6}), (True, False, {0, 6})])
def test_a_nearer_foot_counts_on_the_faces_it_is_asked_of(monkeypatch, foot_any, turned, asked_of):
    faces, asked = _box_and_cylinder(), []
    asm = types.SimpleNamespace(region_faces={0: faces[0], 1: faces[6]}, regions=[None] * 2)
    seg = types.SimpleNamespace(F=np.array([[0, 1, 2], [2, 1, 3]]))
    monkeypatch.setattr(cad, "_FootOnFace", lambda face, any_surface=None: types.SimpleNamespace(face=face, distance=lambda p: asked.append(next(i for i, f in enumerate(faces) if f.IsSame(face))) or 1e-3))
    monkeypatch.setattr(cad, "_foot_held", lambda regions, r: r == 1)
    monkeypatch.setattr(roundcores, "pool", lambda: None)
    for name, on in (("_LOOK_CORES", True), ("_LOOK_SEEDED", True), ("_LOOK_STOP", True), ("_FOOT_ANY", foot_any), ("_TURNED_FOOT", turned)):
        monkeypatch.setattr(cad, name, on)
    P = np.random.default_rng(7).uniform(7, 9, (5, 3))
    d = cad._look_measure(seg, asm, np.array([0, 1]), np.array([0]), P, P, None, 0.0, "00", "corner_array")
    assert set(asked) == asked_of and (d == 1e-3).all() == bool(asked_of)
    asked.clear()
    d = cad._look_measure(seg, asm, np.array([0, 1]), np.array([0]), P, P, None, 0.0, "00", "under")
    assert set(asked) == asked_of and (d == 1e-3) == bool(asked_of)
