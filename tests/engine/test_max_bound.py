"""DESIGN_MAX_BOUND (mmm/fidelity.py compare, Verdict.summary, as_dict; pipeline.fidelity_summary): below half the
allowance the shape -> mesh side is measured only by the quick guess, which reads high, so the largest distance is then a bound.
It is said so ("under"), and a largest distance past half the allowance, measured exactly, is not. Off, nothing changes.
(2026-12-18, test part 18 read 0.0088 where brute force gives 0.0006.)"""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import mms2c  # noqa: E402,F401  (first: the engine's own BLAS kernel)
from mmm import fidelity, pipeline  # noqa: E402


def _box_and_mesh(shift=0.0):
    import trimesh
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    shape = BRepPrimAPI_MakeBox(10.0, 10.0, 10.0).Shape()
    m = trimesh.creation.box(extents=(10.0, 10.0, 10.0))
    V = np.asarray(m.vertices, float) + 5.0
    V[:, 2] += shift
    return shape, V, np.asarray(m.faces)


def test_a_close_fit_reads_as_a_bound_only_with_the_switch(monkeypatch):
    shape, V, F = _box_and_mesh()
    monkeypatch.setattr(fidelity, "MAX_BOUND", False)
    r0 = fidelity.compare(shape, [(V, F)], 0.05)
    assert not r0["max_bound"]
    assert "under" not in fidelity.Verdict(r0, 0.05).summary()
    monkeypatch.setattr(fidelity, "MAX_BOUND", True)
    r1 = fidelity.compare(shape, [(V, F)], 0.05)
    assert r1["max_bound"] and r1["worst_distance"] < 0.5 * r1["allow"]
    v = fidelity.Verdict(r1, 0.05)
    assert "largest gap under" in v.summary()
    d = v.as_dict()
    assert d["max_under"] and d["max"] == r1["worst_distance"]
    # (the same distances and verdict either way: only the wording and the worst point's side)
    assert r1["worst_distance"] == r0["worst_distance"] and v.ok == fidelity.Verdict(r0, 0.05).ok


def test_a_far_gap_is_measured_and_not_a_bound(monkeypatch):
    monkeypatch.setattr(fidelity, "MAX_BOUND", True)
    shape, V, F = _box_and_mesh(shift=0.2)
    r = fidelity.compare(shape, [(V, F)], 0.05)
    assert r["worst_distance"] > 0.5 * r["allow"]
    assert not r["max_bound"]
    assert "under" not in fidelity.Verdict(r, 0.05).summary()


def test_the_summary_of_bodies_keeps_the_bound_of_the_largest():
    a = {"ok": True, "tolerance": 0.02, "within": 1.0, "within2": 1.0, "p99": 0.001, "max": 0.01, "wrong_way": 0.0,
         "max_under": True}
    b = dict(a, max=0.005)
    b.pop("max_under")
    assert pipeline.fidelity_summary([a, b]).get("max_under")
    c = dict(b, max=0.03)
    assert not pipeline.fidelity_summary([a, c]).get("max_under")
