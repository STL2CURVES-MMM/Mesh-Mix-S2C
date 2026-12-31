"""DESIGN_TOUCH_FILE (2026-12-12): two surfaces touch when within 2 of the file's floors, at any scale.

The pair is test part 26's: a cylinder of radius 3.3 on an axis at z 16.7, drawn tangent to a plane at z 13.4, both written as
float32 (16.6999998 and 13.3999996), which misses the tangent by 1.9e-7: 1e-7 called it apart. The same pair at a tenth and at
25.4 times the size must read the same, and a pair 10 floors apart must not touch."""
import types

import numpy as np

from mmm import regular


def _pair(k, gap_floors=0.0, floor=None):
    f32 = lambda x: float(np.float32(x))
    plane = types.SimpleNamespace(kind="plane", origin=np.array([10.0 * k, 20.4 * k, f32(13.4 * k)]),
                                  n=np.array([0.0, 0.0, -1.0]))
    axis_z = f32(16.7 * k) + gap_floors * (floor or 0.0)
    cyl = types.SimpleNamespace(kind="cylinder", a=np.array([0.0, f32(16.7 * k), axis_z]), d=np.array([1.0, 0.0, 0.0]),
                                r=f32(3.3 * k))
    return plane, cyl


def _seg(floor):
    return types.SimpleNamespace(precision=types.SimpleNamespace(floor=lambda: floor))


def _floor(k):
    """A float32 file's floor at the part's size (test part 26's largest coordinate is about 82): its spacing there."""
    return float(np.spacing(np.float32(82.0 * k)))


def test_designed_tangent_touches_at_every_scale(monkeypatch):
    monkeypatch.setattr(regular, "TOUCH_FILE", True)
    for k in (0.1, 1.0, 25.4):
        seg = _seg(_floor(k))
        regular.set_touch_floor(seg)
        plane, cyl = _pair(k)
        assert regular.contact(plane, cyl, seg.touch) is not None, k


def test_a_pair_ten_floors_apart_does_not_touch(monkeypatch):
    monkeypatch.setattr(regular, "TOUCH_FILE", True)
    for k in (0.1, 1.0, 25.4):
        f = _floor(k)
        seg = _seg(f)
        regular.set_touch_floor(seg)
        plane, cyl = _pair(k, gap_floors=10.0, floor=f)
        assert regular.contact(plane, cyl, seg.touch) is None, k


def test_switch_off_keeps_the_fixed_distance(monkeypatch):
    monkeypatch.setattr(regular, "TOUCH_FILE", False)
    plane, cyl = _pair(1.0)
    assert regular.contact(plane, cyl) is None       # (the miss this switch is for: 1.9e-7 > 1e-7)
