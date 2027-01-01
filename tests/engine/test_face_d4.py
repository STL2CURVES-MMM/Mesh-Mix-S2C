"""The face rule ("D4", DESIGN_FACE_D4, mmm/fidelity.py _face_off_d4): a simple face is judged at the mesh's
corners against the part's own tolerance, so a coarse mesh's chords never mark a right face, while a face whose surface misses
the corners is marked; the mesh's sag per triangle (_mesh_sag) reads a coarse cylinder's sagitta.
(2026-12-18.)"""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
trimesh = pytest.importorskip("trimesh")

import mms2c  # noqa: E402,F401  (first: the engine's own BLAS kernel)
from mmm import fidelity  # noqa: E402

R, H, N = 8.0, 10.0, 30      # mm, mm, sides: a coarse cylinder, sagitta R (1 - cos(pi / N)) = 0.0438 mm


def _cylinder_mesh(r):
    m = trimesh.creation.cylinder(radius=r, height=H, sections=N)
    m.apply_translation([0, 0, H / 2])          # (OCC's cylinder stands on z = 0)
    return np.asarray(m.vertices, float), np.asarray(m.faces)


def _cylinder_solid():
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
    return BRepPrimAPI_MakeCylinder(R, H).Shape()


def test_mesh_sag_reads_a_coarse_cylinder():
    V, F = _cylinder_mesh(R)
    tm = trimesh.Trimesh(V, F, process=False)
    sag = fidelity._mesh_sag(V, F, tm.vertex_faces, tm.face_normals, tm.area_faces)
    side = np.abs(tm.face_normals[:, 2]) < 0.5
    true = R * (1 - np.cos(np.pi / N))
    assert np.allclose(sag[side].max(), true, rtol=0.35)
    assert sag[~side].max() < 0.1 * true          # the flat ends bend nowhere


def test_surface_distance_of_a_cylinder():
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    ex = TopExp_Explorer(_cylinder_solid(), TopAbs_FACE)
    while ex.More():
        a = BRepAdaptor_Surface(TopoDS.Face(ex.Current()))
        f = fidelity._surface_distance(a)
        if a.GetType().name.endswith("Cylinder"):
            assert np.allclose(f(np.array([[R + 0.3, 0, 5], [0, R - 0.2, 1]])), [0.3, 0.2])
        ex.Next()


@pytest.fixture
def d4(monkeypatch):
    for k in ("FACE_D4", "VERDICT_FACE", "JUDGE_SURFACE"):
        monkeypatch.setattr(fidelity, k, True)


def test_a_right_face_on_a_coarse_mesh_is_not_marked(d4):
    # (the face stands off the mesh's flat sides by up to their sagitta, 4.4 times tol, but every corner is on it)
    r = fidelity.compare(_cylinder_solid(), [_cylinder_mesh(R)], 0.01, n_points=30000)
    assert r["face_off"] is None


def test_a_face_off_the_corners_is_marked(d4):
    # (the mesh's corners stand 0.2 off the face's surface, 20 times tol)
    r = fidelity.compare(_cylinder_solid(), [_cylinder_mesh(R + 0.2)], 0.01, n_points=30000)
    f = r["face_off"]
    assert f is not None and f["rule"] == "d4" and f["limit"] == 0.01
    assert f["distance"] > 0.15
