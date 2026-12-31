"""The judge fix (2026-12-09): fidelity.exact_in_order finds the exact
largest distance with no fixed count, and fidelity.triangle_sag bounds how far a tessellation triangle stands off its
face."""
import numpy as np
import pytest

import mms2c  # noqa: F401  (first: the workers' BLAS kernel)
from mmm import fidelity


def _case(seed, n=5000):
    rng = np.random.default_rng(seed)
    d = rng.random(n) * 0.05
    bound = rng.random(n) * 0.03
    true = np.clip(d + (rng.random(n) * 2 - 1) * bound, 0, None)     # (within judged +- bound)
    return d, bound, true


@pytest.mark.parametrize("seed", range(5))
def test_exact_in_order_returns_the_true_maximum_without_measuring_everything(seed):
    d, bound, true = _case(seed)
    calls = []

    def measure(idx):
        calls.append(len(idx))
        return true[idx]

    got, n, broke = fidelity.exact_in_order(d, bound, measure)
    assert got.max() == pytest.approx(true.max())
    assert broke == 0
    assert 0 < n < len(d)
    # (every point it did not measure keeps its judged distance, and could not have beaten the maximum)
    left = got == d
    assert np.all(d[left] + bound[left] <= got.max() + 1e-12)


def test_exact_in_order_counts_points_already_exact_and_skips_them():
    d, bound, true = _case(7)
    done = np.zeros(len(d), bool)
    done[np.argmax(true)] = True
    d = d.copy()
    d[done] = true[done]
    seen = set()

    def measure(idx):
        seen.update(int(i) for i in idx)
        return true[idx]

    got, _, _ = fidelity.exact_in_order(d, bound, measure, done=done)
    assert got.max() == pytest.approx(true.max())
    assert int(np.argmax(true)) not in seen


def test_exact_in_order_keeps_the_judged_value_where_no_face_answers():
    d = np.array([0.3, 0.2, 0.1])
    got, n, _ = fidelity.exact_in_order(d, np.zeros(3), lambda idx: np.full(len(idx), np.inf))
    assert np.array_equal(got, d) and n >= 1


def test_exact_in_order_raises_a_broken_bound_for_the_rest():
    # (the first point's true distance lies past its judged one plus its bound: the rest are allowed that much more)
    d = np.array([1.0, 0.9, 0.5])
    bound = np.array([0.0, 0.0, 0.0])
    true = np.array([1.2, 1.15, 0.5])
    got, _, broke = fidelity.exact_in_order(d, bound, lambda idx: true[idx], block=1)
    assert broke >= 1
    assert got.max() == pytest.approx(1.2)


def _cylinder_face(r=5.0, h=10.0):
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    solid = BRepPrimAPI_MakeCylinder(r, h).Shape()
    faces = []
    ex = TopExp_Explorer(solid, TopAbs_FACE)
    while ex.More():
        faces.append(TopoDS.Face(ex.Current()))
        ex.Next()
    return solid, faces


def test_triangle_sag_bounds_the_stand_off_of_a_coarse_cylinder_and_planes_stand_off_nothing():
    solid, faces = _cylinder_face()
    notes = {"want_uv": True}
    SV, SF, owner = fidelity.tessellate(solid, 0.2, notes=notes)
    s = fidelity.triangle_sag(fidelity._Faces(solid).faces, SV, SF, owner, notes["uv"])
    assert np.all(np.isfinite(s))
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Cylinder
    fl = fidelity._Faces(solid).faces
    side = np.array([BRepAdaptor_Surface(fl[int(k)]).GetType() == GeomAbs_Cylinder for k in owner])
    assert side.any() and (~side).any()
    # true stand-off of each side triangle's centroid and edge midpoints from the cylinder r = 5 about z
    T = SV[SF]
    for q in (T.mean(1), (T[:, 0] + T[:, 1]) / 2, (T[:, 1] + T[:, 2]) / 2, (T[:, 2] + T[:, 0]) / 2):
        off = np.abs(np.hypot(q[:, 0], q[:, 1]) - 5.0)
        assert np.all(s[side] >= off[side] * (1 - 1e-9))
    assert s[side].max() > 0
    # (the caps are planes)
    assert np.all(s[~side] == 0)


def test_triangle_sag_without_uv_gives_no_bound():
    s = fidelity.triangle_sag([], np.zeros((3, 3)), np.array([[0, 1, 2]]), np.array([0]), None)
    assert np.isinf(s).all()
