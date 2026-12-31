"""fidelity.sample_on_faces (DESIGN_JUDGE_SURFACE): the judge's shape points lie on the faces' own surfaces, not on the
triangles that stand in for them, and every face gets its share however small (Profile Surfaces, 2026-11-26)."""
import numpy as np

import mms2c  # noqa: F401  (imported before the engine's modules, as everywhere)
from mmm import fidelity


def _cylinder(r=5.0, h=10.0):
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
    return BRepPrimAPI_MakeCylinder(r, h).Shape()


def _radial(P):
    return np.linalg.norm(P[:, :2], axis=1)


def test_points_lie_on_the_surface_where_the_triangles_cut_inside():
    shape = _cylinder()
    notes = {"want_uv": True}
    # (meshed coarsely on purpose: its triangles cut well inside the round wall, as a rough tessellation does)
    SV, SF, owner = fidelity.tessellate(shape, 0.5, angle=1.0, notes=notes)
    assert len(notes["uv"]) == len(SV)
    side = [fi for fi, f in notes["meshed_from"].items()
            if str(__import__("OCP.BRepAdaptor", fromlist=["BRepAdaptor_Surface"]).BRepAdaptor_Surface(f).GetType()).endswith("Cylinder")]
    assert side
    rng = np.random.default_rng(0)
    Q, qtri = fidelity.sample(SV, SF, 20000, rng)
    on_side = np.isin(owner[qtri], side)
    assert (5.0 - _radial(Q[on_side])).max() > 0.05          # the triangles' points stand inside the wall
    rng = np.random.default_rng(0)
    Q2, qtri2, placed = fidelity.sample_on_faces(SV, SF, 20000, rng, notes["uv"], owner, notes["meshed_from"])
    on_side2 = np.isin(owner[qtri2], side)
    assert placed.all()
    assert np.abs(_radial(Q2[on_side2]) - 5.0).max() < 1e-9  # every point on the surface itself
    assert Q2[:, 2].min() >= -1e-9 and Q2[:, 2].max() <= 10.0 + 1e-9


def test_a_small_face_gets_its_share():
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    shape = BRepPrimAPI_MakeBox(100.0, 100.0, 0.05).Shape()   # (four side faces of 5 mm2 against two of 10,000)
    notes = {"want_uv": True}
    SV, SF, owner = fidelity.tessellate(shape, 0.01, notes=notes)
    rng = np.random.default_rng(0)
    Q, qtri, placed = fidelity.sample_on_faces(SV, SF, 30000, rng, notes["uv"], owner, notes["meshed_from"])
    per_face = np.bincount(owner[qtri], minlength=owner.max() + 1)
    assert per_face.min() >= fidelity.FACE_MIN_POINTS


def _face_verdict(shape, V, F, tol, monkeypatch):
    monkeypatch.setattr(fidelity, "JUDGE_SURFACE", True)
    monkeypatch.setattr(fidelity, "VERDICT_FACE", True)
    r = fidelity.compare(shape, [(V, F)], tol)
    return fidelity.Verdict(r, max(float(r.get("allow", tol)), 1e-9))


def _box(dz):
    """A 20 mm cube's mesh, and a box dz taller as the converted shape (its top face dz off the mesh)."""
    import trimesh
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    m = trimesh.creation.box(extents=(20, 20, 20))
    m.apply_translation((10, 10, 10))
    return BRepPrimAPI_MakeBox(20.0, 20.0, 20.0 + dz).Shape(), np.asarray(m.vertices, float), np.asarray(m.faces, np.int64)


def test_a_face_far_off_its_mesh_makes_the_result_poor(monkeypatch):
    shape, V, F = _box(0.3)
    v = _face_verdict(shape, V, F, 0.02, monkeypatch)
    assert v.face_poor and v.face_off["distance"] > fidelity.FACE_OFF_LIMIT
    assert "plane face" in v.face_words() and v.as_dict()["ok"] is False and v.as_dict()["face_poor"]


def test_a_face_nearer_than_the_limit_does_not(monkeypatch):
    # (the fixed 0.25 mm rule of 3.0.0, FACE_OFF_LIMIT, the way back with D4 and D4a off; standing since 2026-12-18, D4
    # judges against the part's own tolerance instead: see the test below)
    monkeypatch.setattr(fidelity, "FACE_D4", False)
    monkeypatch.setattr(fidelity, "D4A", False)
    shape, V, F = _box(0.2)
    v = _face_verdict(shape, V, F, 0.02, monkeypatch)
    assert not v.face_poor and v.face_words() == ""


def test_the_face_rule_judges_against_the_parts_own_tolerance(monkeypatch):
    """D4 with D4a: the top 0.2 off (10 x tol 0.02, under the old 0.25 mm) is
    marked; a top 0.01 off (half tol) is not."""
    monkeypatch.setattr(fidelity, "FACE_D4", True)
    monkeypatch.setattr(fidelity, "D4A", True)
    shape, V, F = _box(0.2)
    v = _face_verdict(shape, V, F, 0.02, monkeypatch)
    assert v.face_poor and "plane face" in v.face_words()
    shape, V, F = _box(0.01)
    v = _face_verdict(shape, V, F, 0.02, monkeypatch)
    assert not v.face_poor and v.face_words() == ""


def test_a_true_round_on_a_coarse_mesh_is_not_poor(monkeypatch):
    """A cylinder r 5 meshed as a hexagonal prism: the true surface stands 0.67 mm off the flat sides (their chords' sag),
    every mesh corner on it; the face rule lets the chords off as the dense column does."""
    import trimesh
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
    m = trimesh.creation.cylinder(radius=5.0, height=10.0, sections=6)
    m.apply_translation((0, 0, 5))
    v = _face_verdict(BRepPrimAPI_MakeCylinder(5.0, 10.0).Shape(), np.asarray(m.vertices, float),
                      np.asarray(m.faces, np.int64), 0.02, monkeypatch)
    assert not v.face_poor
