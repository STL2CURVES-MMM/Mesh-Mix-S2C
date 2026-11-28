"""DESIGN_VERDICT_FACE's second half: a result whose mesh repair moved the surface farther than fidelity.FACE_OFF_LIMIT to
patch a self-crossing spot is marked poor, as a face that far off would be (Profile Surfaces, 2026-11-26). Repair itself
only records how far each kept patch strays; its output is unchanged."""
import numpy as np

import mms2c  # noqa: F401  (imported before the engine's modules, as everywhere)
from mms2c import merged, repair
from mmm import fidelity


class _Said:
    def __init__(self):
        self.warned = []

    def warn(self, text):
        self.warned.append(text)


def _result(distance):
    return {"fidelity": {"ok": True, "max": 0.01}, "mesh_check": {"status": "ok", "issues": [], "repairs": [],
                                                                  "repair_moved": {"distance": distance, "at": [1.0, 2.0, 3.0]}}}


def test_a_repair_that_moved_the_surface_far_marks_the_result_poor(monkeypatch):
    monkeypatch.setattr(fidelity, "VERDICT_FACE", True)
    said = _Said()
    res = merged._mark_repair_moved(_result(0.27), said)
    assert res["fidelity"]["ok"] is False and res["fidelity"]["face_poor"]
    assert "0.27 mm" in res["fidelity"]["face_words"][0] and said.warned
    assert merged.exit_code(res) == merged.EXIT_POOR


def test_a_small_patch_does_not(monkeypatch):
    monkeypatch.setattr(fidelity, "VERDICT_FACE", True)
    said = _Said()
    res = merged._mark_repair_moved(_result(0.16), said)
    assert res["fidelity"]["ok"] is True and "face_poor" not in res["fidelity"] and not said.warned


def test_nothing_is_marked_with_the_switch_off(monkeypatch):
    monkeypatch.setattr(fidelity, "VERDICT_FACE", False)
    res = merged._mark_repair_moved(_result(0.9), _Said())
    assert res["fidelity"]["ok"] is True


def test_a_clean_mesh_records_no_patch():
    import trimesh
    m = trimesh.creation.box(extents=(10, 10, 10))
    repair.repair(np.asarray(m.vertices, float), np.asarray(m.faces, np.int64))
    assert repair.repair.moved == []
