# test_second_weld.py: new 2026-12-26 (DESIGN_SECOND_WELD, off by default).
"""DESIGN_SECOND_WELD: MMM's mesh repair joins an STL's corners by our loader's rule, at the file's precision. Its own join reaches a
share of the part's size (8 float32 steps of the largest coordinate), takes distinct corners of the design for one, and puts the
joined corner at their mean, a value the file never wrote."""
import os
import struct

import numpy as np
import pytest

import mms2c
from mms2c import features
from mmm import meshio


def box(size, at=(0.0, 0.0, 0.0)):
    """A closed box's triangles (12, 3, 3)."""
    P = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)], float) * size + np.asarray(at, float)
    T = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    return P[np.array(T)]


def write(path, tris):
    d = np.zeros(len(tris), np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    d["v"] = tris
    path.write_bytes(b" " * 80 + struct.pack("<I", len(tris)) + d.tobytes())
    return str(path)


def steps(value, k):
    """value moved up by k float32 steps"""
    v = np.float32(value)
    for _ in range(k):
        v = np.nextafter(v, np.float32(np.inf))
    return float(v)


def corners(path, on, monkeypatch):
    monkeypatch.setattr(meshio, "SECOND_WELD", on)
    bodies, _ = meshio.load_and_prepare(path, repair="auto", remove_debris=False, file_corners=True)
    return np.unique(np.vstack([s.V for b in bodies for s in b]), axis=0)


def off_the_file(P, tris):
    """How far the farthest corner of P stands from the nearest corner written"""
    C = np.unique(np.asarray(tris, np.float32).reshape(-1, 3).astype(float), axis=0)
    return max(np.linalg.norm(C - p, axis=1).min() for p in P)


def two_close(tmp_path):
    """A box of 100 with a chamfer six float32 steps wide along one edge: two rows of corners the design keeps apart."""
    w = steps(100.0, 6) - 100.0
    a, b = 100.0 - w, 100.0
    # (the section of the prism, counter-clockwise, with the chamfer from (100, a) to (a, 100))
    S = np.array([[0, 0], [b, 0], [b, a], [a, b], [0, b]], float)
    lo, hi = np.c_[S, np.zeros(5)], np.c_[S, np.full(5, 100.0)]
    T = [t for i in range(5) for j in [(i + 1) % 5] for t in ((lo[i], lo[j], hi[j]), (lo[i], hi[j], hi[i]))]
    T += [t for i in range(1, 4) for t in ((lo[0], lo[i + 1], lo[i]), (hi[0], hi[i], hi[i + 1]))]
    T = np.array(T)
    return T, write(tmp_path / "chamfer.stl", T)


def test_corners_the_design_keeps_apart_stay_apart(tmp_path, monkeypatch):
    T, f = two_close(tmp_path)
    off, on = corners(f, False, monkeypatch), corners(f, True, monkeypatch)
    assert len(on) == 10 and off_the_file(on, T) == 0
    assert len(off) == 8 and off_the_file(off, T) > 0          # (today: the chamfer is gone, its corners at the mean)


def test_a_corner_written_twice_a_step_apart_is_one_still(tmp_path, monkeypatch):
    T = box(100.0)
    T[5, 2] = np.where(T[5, 2] == 100.0, steps(100.0, 1), T[5, 2])      # (one triangle's copy of a corner, a float32 step off)
    f = write(tmp_path / "noise.stl", T)
    on = corners(f, True, monkeypatch)
    assert len(on) == 8 and off_the_file(on, T) == 0
    monkeypatch.setattr(meshio, "SECOND_WELD", True)
    bodies, _ = meshio.load_and_prepare(f, file_corners=True)
    assert len(bodies) == 1 and all(s.closed for s in bodies[0])


def test_it_starts_from_the_corners_our_own_repair_starts_from(tmp_path, monkeypatch):
    for T, f in (two_close(tmp_path), (box(3.0, (50, 7, 1)), write(tmp_path / "b.stl", box(3.0, (50, 7, 1))))):
        P, _ = features.load_stl(f)
        one = np.unique(features.one_value(meshio.read_stl(f)).reshape(-1, 3), axis=0)
        assert np.array_equal(one, np.unique(P, axis=0))


@pytest.mark.parametrize("scale", [1 / 1024, 1, 1024])
def test_the_rule_follows_the_size(tmp_path, monkeypatch, scale):
    T, _ = two_close(tmp_path)
    f = write(tmp_path / "s.stl", T * scale)
    assert len(np.unique(features.one_value(meshio.read_stl(f)).reshape(-1, 3), axis=0)) == 10


def test_broken_triangles_are_left_for_the_repair_to_count(tmp_path, monkeypatch):
    T = np.vstack([box(10.0), np.full((1, 3, 3), np.nan)])
    one = features.one_value(T)
    assert one.shape == T.shape and np.isnan(one[-1]).all() and np.array_equal(one[:-1], T[:-1])
    monkeypatch.setattr(meshio, "SECOND_WELD", True)
    bodies, info = meshio.load_and_prepare(write(tmp_path / "nan.stl", T), file_corners=True)
    assert len(bodies) == 1 and any("broken" in str(i) for i in info.mesh_check["issues"])


def test_only_the_second_repair_asks_for_it(tmp_path, monkeypatch):
    """The app's mesh check, its "save the fixed mesh" and the OBJ, PLY and OFF path keep the wider join (File and Mesh's reading,
    12-26: test part 13's check was left with 84 crossings by the switch)."""
    T, f = two_close(tmp_path)
    monkeypatch.setattr(meshio, "SECOND_WELD", True)
    bodies, _ = meshio.load_and_prepare(f, repair="auto", remove_debris=False)
    assert len(np.unique(np.vstack([s.V for b in bodies for s in b]), axis=0)) == 8       # (as with the switch off)
    src = os.path.dirname(mms2c.__file__)
    asks = [(os.path.basename(p), l.strip()) for d, _, fs in os.walk(src) for p in (os.path.join(d, n) for n in fs if n.endswith(".py"))
            for l in open(p, encoding="utf-8") if "file_corners=True" in l]
    assert [a for a, _ in asks] == ["merged.py"], asks


def test_it_follows_its_switch():      # (whether it stands on or not)
    assert meshio.SECOND_WELD == (os.environ.get("DESIGN_SECOND_WELD") == "1")


@pytest.mark.parametrize("kept", [False, True])
def test_it_takes_the_loaders_value_whichever_it_keeps(tmp_path, monkeypatch, kept):
    """A corner written two ways: the value the loader keeps (the last written, or with DESIGN_KEPT_VALUES the most often written)
    is the one this repair starts from. The two switches were made apart and first met in the ninth candidate."""
    monkeypatch.setattr(features, "ORDER_FREE", False)
    monkeypatch.setattr(features, "KEPT_VALUES", kept)
    T = box(10.0, (1.0, 1.0, 1.0))
    at = np.argwhere((T == 11.0).all(axis=2))
    assert len(at) > 2
    T[at[-1][0], at[-1][1], 0] = steps(11.0, 1)       # (once, and last in the file)
    f = write(tmp_path / "twice.stl", T)
    pts, tris = features.load_stl(f)
    one = np.unique(features.one_value(meshio.read_stl(f)).reshape(-1, 3), axis=0)
    assert np.array_equal(one, np.unique(pts, axis=0)) and len(one) == 8
    assert (one[:, 0].max() == 11.0) == kept
