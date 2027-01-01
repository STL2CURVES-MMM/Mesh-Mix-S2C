"""DESIGN_STATED_FLOOR, off by default (2026-12-20 and 2026-12-25): the tier-1 limit takes the
file's own limit on a body rounded to one decimal grid through and through (precision.whole_grid, the case's "rounding" reading),
and on no other body. Off, the limit is exactly as it was."""
import math
from types import SimpleNamespace

import numpy as np
import pytest

import mms2c  # noqa: F401
from mms2c import booking, carts, route
from mmm import cad, precision


def _dome(step=0.001, n=24, move=0.0):
    """A shallow dome's corners (all inside one curved surface but the rim's), rounded to a grid, moved, saved as float32."""
    g = np.linspace(-10.0, 10.0, n)
    X, Y = np.meshgrid(g, g)
    P = np.c_[X.ravel(), Y.ravel(), np.sqrt(40.0 ** 2 - X.ravel() ** 2 - Y.ravel() ** 2)]
    if step:
        P = np.round(P / step) * step
    k = np.arange(n * n).reshape(n, n)
    F = np.r_[np.c_[k[:-1, :-1].ravel(), k[1:, :-1].ravel(), k[1:, 1:].ravel()],
              np.c_[k[:-1, :-1].ravel(), k[1:, 1:].ravel(), k[:-1, 1:].ravel()]]
    return (P + move).astype(np.float32).astype(np.float64), F


def _chamfered_box():
    """A block with one chamfer, drawn on whole millimetres: every corner on a grid of 1, which is the design's."""
    out = np.array([[0, 0], [21, 0], [21, 8], [18, 11], [0, 11]], float)
    V = np.r_[np.c_[out, np.zeros(5)], np.c_[out, np.full(5, 33.0)]]
    F = [[0, 2, 1], [0, 3, 2], [0, 4, 3], [5, 6, 7], [5, 7, 8], [5, 8, 9]]
    for i in range(5):
        j = (i + 1) % 5
        F += [[i, j, j + 5], [i, j + 5, i + 5]]
    return V, np.asarray(F)


def test_a_mesh_rounded_through_and_through_is_whole():
    step, why = precision.whole_grid(*_dome())
    assert step == pytest.approx(0.001) and "every corner" in why


def test_a_rounded_mesh_moved_through_float32_is_still_whole():
    # (moved by a round amount at large coordinates: each corner is off the step by up to float32's spacing there)
    assert precision.whole_grid(*_dome(move=170.0))[0] == pytest.approx(0.001)


def test_a_mesh_cut_after_its_rounding_is_not_whole():
    V, F = _dome()
    V = V.copy()
    V[::15] += 0.00037      # (one corner in fifteen between the steps, as test part 22's 7%)
    step, why = precision.whole_grid(V, F)
    assert step is None and "off the 0.001 grid" in why


def test_a_float32_mesh_has_no_grid():
    assert precision.whole_grid(*_dome(step=None)) == (None, "no decimal grid")


def test_a_design_on_round_numbers_is_not_a_rounded_file(monkeypatch):
    V, F = _chamfered_box()
    assert precision._grid(V, F) == 1.0             # (the engine's own reading names a grid there)
    for on, said in ((False, "design's round numbers"), (True, "drawn on round numbers (1): no grid")):
        monkeypatch.setattr(precision, "GRID_STEP", on)     # (the same answer by either reading, each in its own words)
        step, why = precision.whole_grid(V, F)
        assert step is None and said in why


def test_nothing_to_read():
    assert precision.whole_grid(np.zeros((0, 3)), np.zeros((0, 3), int))[0] is None


def _tray(env, reading=None):
    t = route.REGISTRY.pull(route.Case("body", "body 1"), env=env)
    return t.later("the features", rounding=route.Reading(reading)) if reading else t


def _exact_flats_rounded_walls():
    """Twelve flat groups written exactly (each on one z value) on a 0.001 grid with round x and y: test part 4's signature, small."""
    pts, tris, lab = [], [], []
    for gi in range(12):
        g = np.round(np.linspace(0.0, 3.0 + gi, 4) + 0.001 * (gi + 1), 3)
        X, Y = np.meshgrid(g, g)
        k = np.arange(16).reshape(4, 4)
        t = np.r_[np.c_[k[:-1, :-1].ravel(), k[1:, :-1].ravel(), k[1:, 1:].ravel()],
                  np.c_[k[:-1, :-1].ravel(), k[1:, 1:].ravel(), k[:-1, 1:].ravel()]]
        tris.append(t + 16 * gi)
        pts.append(np.c_[X.ravel() + 40 * gi, Y.ravel(), np.full(16, 1.001 + gi)])
        lab += [gi] * len(t)
    return np.concatenate(pts).astype(np.float32).astype(np.float64), np.concatenate(tris), np.asarray(lab)


@pytest.mark.parametrize("solved", [False, True])               # (DESIGN_PLANES_SOLVED solves planes, on or off it moves no limit)
@pytest.mark.parametrize("env, reading, raised", [
    ({"DESIGN_STATED_FLOOR": "1"}, carts.ROUNDED_WHOLE, True),
    ({"DESIGN_STATED_FLOOR": "1"}, carts.ROUNDED_NOT, False),       # (the switch alone never moves another kind of file)
    ({"DESIGN_STATED_FLOOR": "1"}, None, False),
    ({}, carts.ROUNDED_WHOLE, False),                               # (off by default, whatever the reading)
    ({"DESIGN_STATED_FLOOR": "0", route.ROUTE_SWITCH: "on"}, carts.ROUNDED_WHOLE, False),
])
def test_the_limit_is_raised_only_by_the_switch_and_the_reading(monkeypatch, env, reading, raised, solved):
    V, F, lab = _exact_flats_rounded_walls()
    monkeypatch.setattr(precision, "_FILE", [None, False])
    monkeypatch.setattr(precision, "GRID_CURVED", False)
    monkeypatch.setattr(cad, "_PLANES_SOLVED", solved)
    seg = SimpleNamespace(V=V, F=F, tol=0.05, scan=False, _strip_like=lambda f: False)
    before = max(4.0 * float(np.spacing(np.float32(np.abs(V).max()))), 2e-5)
    monkeypatch.setattr(route, "current", lambda: _tray(env, reading))
    got = cad.Segmenter._stated_accuracy(seg, lab)
    assert seg.precision.grid == pytest.approx(0.001)
    assert got == pytest.approx(4.0 * math.sqrt(3) * 0.0005 if raised else before)


def test_a_bodys_rounding_is_booked_and_kept_for_the_record():
    good, cut = SimpleNamespace(**dict(zip("VF", _dome()))), SimpleNamespace(**dict(zip("VF", _dome(step=None))))
    t = booking.rounding(_tray({}), [good], "body 1")
    assert t.case.get("rounding") == carts.ROUNDED_WHOLE and t.case.reading("rounding").data["steps"] == [pytest.approx(0.001)]
    assert booking.rounding(_tray({}), [good, cut], "body 2").case.get("rounding") == carts.ROUNDED_NOT     # (every shell)
    rec = {}
    booking.later_record(rec, 0, t)
    assert rec["later"][0]["rounding"][0] == carts.ROUNDED_WHOLE
    assert "stated_floor" not in t.laid             # (on trial: no cart lays it by itself)
