"""A mesh is a polyhedron inscribed in the design (2026-11-04). Its chords' error isn't a face's (mmm/cad.py _chords_let_off), a surface left out of
the fit check is left out on both sides, and a run of flats with very uneven steps isn't a tessellated round
(_even_strips). The shapes are made here; no mesh is stored."""
import os
import sys
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from mmm import cad  # noqa: E402
from mmm.fitting import Cylinder  # noqa: E402


def _seg():
    """Two triangles of a 16-sided cylinder's strip, the first with its corners on the cylinder, the second with one off it."""
    R = 10.0
    a = np.pi / 8
    V = np.array([[R, 0, 0], [R * np.cos(a), R * np.sin(a), 0], [R, 0, 5], [R, 0.0, 0], [R * np.cos(a), R * np.sin(a), 0], [R + 0.5, 0, 5]])
    F = np.array([[0, 1, 2], [3, 4, 5]])
    return SimpleNamespace(V=V, F=F, tol=0.01, tol_mid=0.5)


def _regions(prim, kind="cylinder"):
    return [SimpleNamespace(kind=kind, prim=prim)]


def test_a_far_point_on_a_triangle_with_its_corners_on_the_surface_is_the_chord():
    seg, d = _seg(), np.array([0.2, 0.2])
    cad._chords_let_off(seg, _regions(Cylinder([0, 0, 0], [0, 0, 1], 10.0)), np.array([0, 0]), np.array([0, 1]), d, 0.05)
    assert d[0] == 0.0, "its corners are on the cylinder: the mesh's chord"
    assert d[1] == 0.2, "a corner stands off it: that's the face's error, or the mesh's real shape"


def test_past_the_most_a_chord_can_stand_off_it_is_no_chord():
    seg, d = _seg(), np.array([0.8, 0.2])
    cad._chords_let_off(seg, _regions(Cylinder([0, 0, 0], [0, 0, 1], 10.0)), np.array([0, 0]), np.array([0, 1]), d, 0.05)
    assert d[0] == 0.8


def test_a_freeform_surface_gets_no_such_allowance():
    """It can really bulge between its corners: that's what the check is for."""
    prim = SimpleNamespace(geom=lambda: None, distance=lambda P: np.zeros(len(P)))
    seg, d = _seg(), np.array([0.2, 0.2])
    cad._chords_let_off(seg, _regions(prim, "freeform"), np.array([0, 0]), np.array([0, 1]), d, 0.05)
    assert d.tolist() == [0.2, 0.2]


def _segmenter_strips(steps_deg, R=11.0, H=26.0):
    """Flat strips round a cylinder at these angular steps."""
    angles = np.radians(np.r_[0.0, np.cumsum(steps_deg)])
    ring = np.c_[R * np.cos(angles), R * np.sin(angles)]
    V = np.vstack([np.c_[ring, np.zeros(len(ring))], np.c_[ring, np.full(len(ring), H)]])
    n = len(ring)
    F, strips = [], []
    for i in range(n - 1):
        F += [[i, i + 1, n + i + 1], [i, n + i + 1, n + i]]
        strips.append(np.array([2 * i, 2 * i + 1]))
    seg = SimpleNamespace(V=V, F=np.array(F), tol_sag=0.03)
    return seg, strips


@pytest.mark.parametrize("steps, even", [([30.0] * 6, True), ([34.0, 6.0] * 4, False), ([10.0, 30.0, 30.0, 30.0, 30.0, 12.0], True)])
def test_strips_past_the_ordinary_sag_have_one_width(steps, even):
    """Even steps, flats with small chamfers between them, and even steps with both end strips cut short by what they run into."""
    seg, strips = _segmenter_strips(steps)
    assert cad.Segmenter._even_strips(seg, Cylinder([0, 0, 0], [0, 0, 1], 11.0), strips) is even


def test_a_strip_reaching_a_cones_apex_has_its_width_from_its_other_corners():
    """A corner on the axis has no angle. Eight even strips of a cone, all meeting at its apex."""
    a = np.radians(np.arange(0.0, 361.0, 45.0))
    ring = np.c_[10 * np.cos(a), 10 * np.sin(a), np.full(len(a), 10.0)]
    V = np.vstack([ring, [[0.0, 0.0, 0.0]]])
    F = np.array([[i, i + 1, len(ring)] for i in range(len(ring) - 1)])
    seg = SimpleNamespace(V=V, F=F, tol_sag=0.03)
    from mmm.fitting import Cone
    assert cad.Segmenter._even_strips(seg, Cone([0.0, 0.0, 0.0], [0.0, 0.0, 1.0], np.pi / 4), [np.array([i]) for i in range(len(F))]) is True


def test_uneven_strips_below_the_ordinary_sag_are_not_asked():
    seg, strips = _segmenter_strips([1.0, 0.2] * 4)
    assert cad.Segmenter._even_strips(seg, Cylinder([0, 0, 0], [0, 0, 1], 11.0), strips) is True
