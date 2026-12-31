"""DESIGN_LOOK_ANYPAST (cad._look_anypast, 12-20, off by default; only with DESIGN_LOOK_COUNT and DESIGN_FOOT_ANY): the second look
also takes every face that isn't simple, isn't witnessed past near and has a corner past the judge's J, all its corners measured.
"""
import os
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import mms2c  # noqa: E402,F401  (first: the engine's own BLAS kernel)
import numpy as np  # noqa: E402
from mmm import cad, precision  # noqa: E402


class _Report:
    def __init__(self):
        self.lines = []

    def log(self, s):
        self.lines.append(s)


def test_off_by_default():
    assert os.environ.get("DESIGN_LOOK_ANYPAST", "0") != "1" or cad._LOOK_ANYPAST


def test_takes_only_unwitnessed_non_simple_faces_with_a_corner_past_j(monkeypatch):
    # four triangles, one region each: 0 witnessed already, 1 simple, 2 its corners within J, 3 one corner past J, 4 in bad
    V = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0], [2, 0, 0], [2, 1, 0], [3, 0, 0]], float)
    F = np.array([[0, 1, 2], [1, 3, 2], [1, 4, 3], [4, 5, 3], [4, 6, 5]])
    seg = types.SimpleNamespace(V=V, F=F)
    labels = np.arange(5)
    regions = [None] * 5
    asm = types.SimpleNamespace(region_faces={r: object() for r in range(5)})
    J = 1.0
    monkeypatch.setattr(precision, "of_mesh", lambda *a, **k: types.SimpleNamespace(floor=lambda: J / precision.J_FLOORS))
    monkeypatch.setattr(precision, "read_writer", lambda V: None)
    monkeypatch.setattr(cad, "_look_simple", lambda asm, r: r == 1)
    far = {2: 0.5, 3: 2.5}
    seen = []

    def measure(seg_, asm_, lab, T, C, U, mesh, density, key, which):
        assert which == "corner_array" and len(C) == len(np.unique(F[T]))      # every corner, unsampled
        r = int(lab[T[0]])
        seen.append(r)
        out = np.zeros(len(C))
        out[0] = far[r]
        return out
    monkeypatch.setattr(cad, "_look_measure", measure)
    rep = _Report()
    got = cad._look_anypast(seg, labels, regions, asm, {4}, {0: 9.0}, rep)
    assert got == {3: 2.5}
    assert sorted(seen) == [2, 3]
    assert "1 with a corner past J" in rep.lines[0]
