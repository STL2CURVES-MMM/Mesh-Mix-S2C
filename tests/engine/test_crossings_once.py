"""The search for crossing triangles during the mending (repair.py; 2026-12-31): made once for one and the same mesh, and a
large mesh's shared among threads. The pairs, and the mended mesh, are those of asking every time on one thread."""
import numpy as np
import pytest

import mms2c  # noqa: F401
from mms2c import repair

from test_repair_scaled import _by_every_pair, _loose_triangles
from test_thin_memory import _slab


def _counted(monkeypatch):
    calls, real = [], repair.crossing_triangles
    monkeypatch.setattr(repair, "crossing_triangles", lambda pts, tris: calls.append(len(tris)) or real(pts, tris))
    return calls


def test_a_sound_mesh_is_searched_once(monkeypatch):
    calls = _counted(monkeypatch)
    pts, tris = _slab(6)
    _, mended, notes = repair.repair(pts, tris)
    assert np.array_equal(mended, tris) and not notes and calls == [len(tris)]


def test_a_changed_mesh_is_searched_again_and_the_last_two_are_known(monkeypatch):
    calls = _counted(monkeypatch)
    pts, tris = _loose_triangles(60, 0.3)
    ask, whole = repair._Crossings(), _by_every_pair(pts, tris)
    assert len(whole) and np.array_equal(ask(pts, tris), whole) and np.array_equal(ask(pts.copy(), tris.copy()), whole) and len(calls) == 1
    fewer = tris[len(tris) // 2:]
    assert np.array_equal(ask(pts, fewer), _by_every_pair(pts, fewer)) and len(calls) == 2
    assert np.array_equal(ask(pts, tris), whole) and len(calls) == 2            # (a refused weld goes back to the mesh before)
    pts[0] += 5         # (changed in place: the numbers are compared, not the array's name)
    assert np.array_equal(ask(pts, tris), _by_every_pair(pts, tris)) and len(calls) == 3
    assert np.array_equal(ask(pts, tris[::-1]), _by_every_pair(pts, tris[::-1])) and len(calls) == 4


@pytest.mark.parametrize("run, threads", [(1, 3), (500, 4), (500, 1), (10 ** 9, 4)])
def test_shared_among_threads_the_pairs_are_the_same(monkeypatch, run, threads):
    monkeypatch.setattr(repair, "CROSS_CELLS", True)
    monkeypatch.setattr(repair, "CROSS_RUN", run)
    monkeypatch.setattr(repair, "CROSS_THREADS", threads)
    for n, spread in ((300, 0.6), (60, 0.3)):
        pts, tris = _loose_triangles(n, spread)
        whole = _by_every_pair(pts, tris)
        assert len(whole) and np.array_equal(repair.crossing_triangles(pts, tris), whole)


@pytest.mark.parametrize("below, joined", [(0.005, 1), (0.5, 0)])
def test_the_weld_does_the_same_with_the_answers_kept(monkeypatch, below, joined):
    """Corners written twice, joined where that ends the crossing and left where they are too far apart (test_repair_scaled's two meshes); what
    the weld asked last is known afterwards, for the report of what is left."""
    monkeypatch.setattr(repair, "SCALED", True)
    monkeypatch.setattr(repair, "_LIMITS", {"shift": 0.02, "worst": 0.04, "shows": 0.04})
    pts = np.array([[2, 1, 0], [4, 0, 0], [2, 3, 0], [2.01, 1.01, -below], [3, 1.5, 0.5], [3.5, 2, 0.5]], dtype=float)
    tris = np.array([[0, 1, 2], [3, 4, 5], [1, 5, 4], [1, 2, 5]], dtype=np.int64)
    plain, n = repair._weld_crossings(pts, tris)
    calls = _counted(monkeypatch)
    ask = repair._Crossings()
    ask(pts, tris)
    kept, k = repair._weld_crossings(pts, tris, ask)
    assert n == k == joined and np.array_equal(plain, kept)
    left = ask(pts, kept)
    assert len(calls) == 1 + joined and np.array_equal(left, repair.crossing_triangles(pts, kept))
