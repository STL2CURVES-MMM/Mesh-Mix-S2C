# SPDX-License-Identifier: AGPL-3.0-or-later
"""DESIGN_TURNED_FOOT (cad._foot_held, 2026-12-24, off by default): a far point's foot by projection serves only
the faces whose surface a profile reading held to the file's limit. DESIGN_FOOT_ANY serves every face, and a loosely fitted freeform
face it measured rightly then stayed as first built: test part 33, a part with no turned face, lost 3 corners."""
import os
import sys
from types import SimpleNamespace

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

pytest.importorskip("OCP")

from mmm import cad  # noqa: E402

HELD, LOOSE = SimpleNamespace(prim=SimpleNamespace(lim=3e-5)), SimpleNamespace(prim=SimpleNamespace())


def _bspline_face():
    """A cylinder's wall of radius 10 over 60 degrees as a B-spline face."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
    from OCP.Geom import Geom_CylindricalSurface, Geom_RectangularTrimmedSurface
    from OCP.GeomConvert import GeomConvert
    from OCP.gp import gp_Ax3

    s = Geom_RectangularTrimmedSurface(Geom_CylindricalSurface(gp_Ax3(), 10.0), 0.0, np.pi / 3, 0.0, 5.0)
    return BRepBuilderAPI_MakeFace(GeomConvert.SurfaceToBSplineSurface_s(s), 1e-7).Face()


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setattr(cad, "_TURNED_FOOT", True)
    monkeypatch.setattr(cad, "_FOOT_ANY", False)


def test_only_a_held_surface_counts(on):
    assert cad._foot_held([LOOSE, HELD], 1)
    assert not cad._foot_held([LOOSE, HELD], 0)
    assert not cad._foot_held([LOOSE, HELD], 2) and not cad._foot_held([LOOSE, HELD], -1)
    assert not cad._foot_held(None, 0) and not cad._foot_held([None], 0)


def test_off_nothing_is_held(monkeypatch):
    monkeypatch.setattr(cad, "_TURNED_FOOT", False)
    assert not cad._foot_held([HELD], 0)


def test_the_build_check_asks_the_foot_of_the_held_face_only(on, monkeypatch):
    asked = []
    real = cad._FootOnFace

    def spy(face, any_surface=None):
        asked.append(bool(any_surface))
        return real(face, any_surface)
    monkeypatch.setattr(cad, "_FootOnFace", spy)
    monkeypatch.setattr(cad, "_SPAN_SINGLE", True)
    f = _bspline_face()
    P = np.array([[10.2 * np.cos(0.5), 10.2 * np.sin(0.5), 2.0]] * 2)
    d = np.full(2, 1.0)
    cad._measure_on_own_face({0: f, 1: f}, np.array([0, 1]), P, d, 0.05, np.random.default_rng(0), [LOOSE, HELD])
    assert asked == [False, True]
    assert np.allclose(d, 0.2, atol=1e-6)
    asked.clear()
    cad._measure_on_own_face({0: f}, np.array([0, 0]), P, np.full(2, 1.0), 0.05, np.random.default_rng(0))
    assert asked == [False], "a caller that names no regions gets today's measure"


def test_a_b_spline_face_has_a_foot_only_when_asked(on):
    f = _bspline_face()
    p = (10.2 * np.cos(0.5), 10.2 * np.sin(0.5), 2.0)
    assert cad._FootOnFace(f).distance(p) is None
    assert cad._FootOnFace(f, True).distance(p) == pytest.approx(0.2, abs=1e-6)
