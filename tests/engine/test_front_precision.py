"""DESIGN_FRONT_PRECISION (2026-12-03, constants programme M1): the front end's corner tolerance and grid noise read the mesh's
measured precision, so they scale with the file: the same part at x0.1, x1 and x25.4 gets tolerances in proportion and the
same grid reading, where TOL (0.001 mm) and grid_noise's fixed steps did not. The shapes are made here; no mesh is stored."""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from mms2c import features as F  # noqa: E402


def _box_with_hole(scale, rounded=None):
    """A box 40 x 30 x 10 with a cylindrical hole of r 6 (48 sides), in triangles, scaled and written as 32-bit floats."""
    from mmm import meshio  # noqa: F401  (the engine's numeric kernel first)
    import trimesh
    box = trimesh.creation.box((40, 30, 10))
    hole = trimesh.creation.cylinder(radius=6, height=12, sections=48)
    try:
        m = box.difference(hole, engine="manifold")
    except Exception:  # not engine work (a test's shape maker)
        pytest.skip("no boolean engine")
    P = np.asarray(m.vertices, float) * scale + np.array([3.1, 2.7, 1.3]) * scale
    if rounded:
        P = np.round(P, rounded)
    return P.astype(np.float32).astype(float), np.asarray(m.faces)


@pytest.mark.parametrize("scale", [0.1, 1.0, 25.4])
def test_the_front_tolerance_scales_with_the_part(monkeypatch, scale):
    monkeypatch.setattr(F, "FRONT_TOL", True)
    P0, T = _box_with_hole(1.0)
    P, _ = _box_with_hole(scale)
    t0 = F._front_tol(F.Mesh(P0, T))
    t = F._front_tol(F.Mesh(P, T))
    # (float32 spacing steps in powers of two, so the ratio holds within a factor of two)
    assert 0.5 * scale <= t / t0 <= 2.0 * scale


@pytest.mark.parametrize("scale", [0.1, 1.0, 10.0])
def test_a_rounded_files_grid_is_read_at_any_scale(monkeypatch, scale):
    monkeypatch.setattr(F, "FRONT_TOL", True)
    P, T = _box_with_hole(1.0, rounded=3)
    m = F.Mesh(P * scale, T)
    assert m.grid == pytest.approx(0.001 * scale)
    assert m.noise == pytest.approx(0.001 * scale * np.sqrt(3) / 2)




@pytest.mark.parametrize("scale", [0.1, 1.0, 25.4])
def test_needles_on_a_flat_face_join_it_whatever_their_normals(monkeypatch, scale):
    # (test part 13's base: needle triangles whose computed normals stand up to 39 degrees off the plane all their corners lie
    # on. The facets are joined by where the corners lie, not by the angle between normals)
    monkeypatch.setattr(F, "FRONT_PRECISION", True)
    g = np.linspace(0, 20, 5)
    X, Y = np.meshgrid(g, g)
    P = [list(p) for p in np.c_[X.ravel() + 3.1, Y.ravel() + 2.7, np.full(25, 1.3)]]
    T = []
    for r in range(4):
        for c in range(4):
            a, b, d, e = r * 5 + c, r * 5 + c + 1, (r + 1) * 5 + c, (r + 1) * 5 + c + 1
            if (r, c) == (1, 1):
                # (this cell's lower edge a-b gets a corner q a hair inside it and a hair above the plane: the needle
                # a-b-q has a normal tilted by degrees, its corners on the plane within the file's rounding)
                q = len(P)
                P.append([P[a][0] + 2.5, P[a][1] + 1e-6, 1.3 + 2e-7])
                T += [[a, b, q], [a, q, e], [q, b, e], [a, e, d]]
            else:
                T += [[a, b, e], [a, e, d]]
    P = (np.array(P) * scale).astype(np.float32).astype(float)
    T = np.array(T)
    m = F.Mesh(P, T)
    tn = m.tn[np.argmin(m.tarea)]
    assert abs(tn[2]) < np.cos(np.radians(0.5)) or scale != 1.0     # (the needle's normal is off at x1)
    assert len(m.ftris) == 1


def test_the_merge_alone_keeps_todays_corner_tolerance_and_noise(monkeypatch):
    # (12-04: the flat merge stays on while the corner tolerance from flats alone is off: DESIGN_FRONT_TOL)
    monkeypatch.setattr(F, "FRONT_PRECISION", True)
    monkeypatch.setattr(F, "FRONT_TOL", False)
    P, T = _box_with_hole(1.0, rounded=3)
    m = F.Mesh(P, T)
    assert m.noise == F.grid_noise(P)
