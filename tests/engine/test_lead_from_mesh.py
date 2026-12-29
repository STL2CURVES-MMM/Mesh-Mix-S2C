"""DESIGN_LEAD_FROM_MESH (2026-12-03, off by default): the thread scan's shortest lead read from the mesh's own
triangles round the axis (screws._shortest_lead), not a fixed 0.15 in file units, which no inch thread's lead reaches (a 1/4-20's
is 0.05 in)."""
import types

import numpy as np

import mms2c  # noqa: F401  (first: the workers' BLAS kernel)
from mms2c import screws


def _cylinder_mesh(r, length, rings, around, scale=1.0):
    """A tube of radius r and this length about z, `rings` rows of `around` corners: its triangles' axial extent is
    length / (rings - 1)."""
    t = np.linspace(0, 2 * np.pi, around, endpoint=False)
    zs = np.linspace(0, length, rings)
    V = np.array([[r * np.cos(a), r * np.sin(a), z] for z in zs for a in t]) * scale
    F = []
    for i in range(rings - 1):
        for j in range(around):
            p, q = i * around + j, i * around + (j + 1) % around
            F += [[p, q, p + around], [q, q + around, p + around]]
    return V.astype(np.float32).astype(float), np.array(F)


def _shortest(V, F, spacing=0.123):
    S = types.SimpleNamespace(V=V, F=F, spacing=spacing)
    rel = V
    rho = np.linalg.norm(rel[:, :2], axis=1)
    return screws._shortest_lead(S, np.array([0, 0, 1.0]), np.zeros(3), rho, V[:, 2])


def test_the_shortest_lead_is_the_triangles_axial_extent():
    V, F = _cylinder_mesh(3.0, 10.0, 21, 24)
    assert abs(_shortest(V, F) - 0.5) < 1e-5


def test_the_same_at_any_scale():
    """No length is fixed: x0.1, x1 and x25.4 give the shortest lead scaled with the part (an inch thread read as mm, and back)."""
    got = []
    for s in (0.1, 1.0, 25.4):
        V, F = _cylinder_mesh(3.0, 10.0, 21, 24, s)
        got.append(_shortest(V, F) / s)
    assert max(got) - min(got) < 1e-5 * max(got), got


def test_an_inch_threads_lead_is_scanned():
    """A 1/4-20 drawn in inches (radius 0.125, lead 0.05) on a mesh fine enough to draw it (8 rows a lead): the shortest lead
    scanned is under its lead, where the fixed 0.15 was three times over it."""
    V, F = _cylinder_mesh(0.125, 0.5, 81, 48)
    assert _shortest(V, F) < 0.05 < screws.SHORTEST_LEAD


def test_off_by_default():
    import os
    assert screws.LEAD_FROM_MESH is False or os.environ.get("DESIGN_LEAD_FROM_MESH") == "1"
