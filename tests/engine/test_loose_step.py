"""DESIGN_LOOSE_STEP: the loose-length figure's limit counts the step a file's corners were rounded to (pipeline._loose_limit).
A file rounded to thousandths of an inch was held to float32's spacing, hundreds of times too fine. A figure of the report only."""
import math

import numpy as np
import pytest

from mmm import pipeline, precision

HALF = math.sqrt(3) / 2


def _ball(step, n=40):
    """A turned, off-centre ball of n rings, its corners rounded to this step (None: not rounded), as float32 triangles."""
    a, b = np.meshgrid(np.linspace(0.05, np.pi - 0.05, n), np.linspace(0, 2 * np.pi, n), indexing="ij")
    P = 31.7 * np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a)], -1) + [41.3, 7.9, 55.1]
    P = P if step is None else np.round(P / step) * step
    q = np.stack([P[:-1, :-1], P[1:, :-1], P[1:, 1:], P[:-1, :-1], P[1:, 1:], P[:-1, 1:]], 2)
    return q.reshape(-1, 3, 3).astype("<f4")


def _stl(path, T):
    r = np.zeros(len(T), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    r["v"] = T
    path.write_bytes(b"made".ljust(80) + np.uint32(len(T)).tobytes() + r.tobytes())
    return str(path)


def _limits(path, monkeypatch):
    got = []
    for on in (False, True):
        monkeypatch.setattr(pipeline, "LOOSE_STEP", on)
        got.append(pipeline._loose_limit(path))
    return got


@pytest.fixture(autouse=True)
def _standing(monkeypatch):
    monkeypatch.setattr(precision, "GRID_STEP", True)


@pytest.mark.parametrize("step", [0.0254, 0.002, 0.0013])
def test_a_step_that_is_no_power_of_ten_is_counted(tmp_path, monkeypatch, step):
    off, on = _limits(_stl(tmp_path / "p.stl", _ball(step)), monkeypatch)
    assert on == pytest.approx(8 * HALF * step, rel=1e-4)
    assert off < on


def test_a_decimal_step_and_no_step_read_as_before(tmp_path, monkeypatch):
    off, on = _limits(_stl(tmp_path / "p.stl", _ball(0.001)), monkeypatch)
    assert off == pytest.approx(8 * HALF * 0.001, rel=1e-4) and on == pytest.approx(off, rel=1e-6)
    off, on = _limits(_stl(tmp_path / "q.stl", _ball(None)), monkeypatch)
    assert on == off and off < 1e-3


def test_a_3mf_is_not_measured_either_way(tmp_path, monkeypatch):
    assert _limits(str(tmp_path / "p.3mf"), monkeypatch) == [None, None]


def test_no_exit_code_reads_the_figure():
    from mms2c import merged

    for fit, code in (({"ok": True}, merged.EXIT_DONE), ({"ok": False}, merged.EXIT_POOR)):
        res = {"valid": True, "sound": True, "fidelity": fit}
        assert merged.exit_code(res) == merged.exit_code(dict(res, loose_length={"limit": 1e-9, "edges": 9, "past": 9, "share": 1.0})) == code
