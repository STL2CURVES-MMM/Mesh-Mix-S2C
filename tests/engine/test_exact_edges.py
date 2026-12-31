"""Corners and edges worked out from the surfaces (cad._meet, regular.contact), on cases with known answers."""
import numpy as np

import mms2c  # noqa: F401  (pins OpenBLAS before numpy is used)
from mmm.cad import _meet
from mmm.fitting import Cone, Cylinder, Plane, Torus
from mmm.regular import contact, contact_rows


def test_three_planes_meet_at_their_one_point():
    prims = [Plane([1, 0, 0], [1, 0, 0]), Plane([0, 2, 0], [0, 1, 0]), Plane([0, 0, 3], [0, 0, 1])]
    x = _meet(np.array([1.01, 2.02, 2.97]), prims, 1.0)
    assert np.allclose(x, [1, 2, 3], atol=1e-12)


def test_a_point_too_far_stays_unsolved():
    prims = [Plane([1, 0, 0], [1, 0, 0]), Plane([0, 2, 0], [0, 1, 0]), Plane([0, 0, 3], [0, 0, 1])]
    assert _meet(np.array([1.5, 2.5, 3.5]), prims, 0.1) is None


def test_nearly_tangent_planes_dont_throw_the_point_along_their_line():
    # two planes 0.2 degrees apart: their exact meeting line is 0.57 mm from the point, 0.002 off each
    a = np.radians(0.2)
    prims = [Plane([0, 0, 0], [0, 0, 1]), Plane([1.0, 0, 0], [np.sin(a), 0, np.cos(a)])]
    x0 = np.array([0.43, 0, 0.002])
    x = _meet(x0, prims, 0.05)
    assert x is not None and np.linalg.norm(x - x0) < 0.01


def test_a_plane_and_a_cylinder_touch_along_a_line():
    pl = Plane([0, 0, 0], [0, 0, 1])
    cy = Cylinder([0, 0, 2], [1, 0, 0], 2.0)
    kind, q, d = contact(pl, cy)
    assert kind == "line"
    assert np.allclose(q, [0, 0, 0], atol=1e-9) and abs(abs(d[0]) - 1) < 1e-12


def test_a_cylinder_a_little_off_touching_has_no_contact():
    assert contact(Plane([0, 0, 0], [0, 0, 1]), Cylinder([0, 0, 2.001], [1, 0, 0], 2.0)) is None


def test_a_corner_on_a_tangent_join_lands_on_the_line_of_contact():
    # plane z = 0, cylinder of r 2 touching it along the x axis, cut off by the plane x = 5
    prims = [Plane([0, 0, 0], [0, 0, 1]), Cylinder([0, 0, 2], [1, 0, 0], 2.0), Plane([5, 0, 0], [1, 0, 0])]
    x = _meet(np.array([5.01, 0.03, 0.001]), prims, 1.0)
    assert np.allclose(x, [5, 0, 0], atol=1e-9)
    assert contact_rows(prims, x) != []


def test_a_torus_at_a_floor_touches_it_along_a_circle():
    t = Torus([0, 0, 1], [0, 0, 1], 5.0, 1.0)
    kind, c, d, r = contact(Plane([0, 0, 0], [0, 0, 1]), t)
    assert kind == "circle" and abs(r - 5) < 1e-12 and np.allclose(c, [0, 0, 0], atol=1e-9)


def test_a_cone_beside_a_flat_chamfer_touches_it_along_a_line():
    alpha = np.radians(30)
    # a plane through the apex, tangent to the cone: its normal is alpha off square to the axis
    n = np.array([np.cos(alpha), 0, -np.sin(alpha)])
    cone = Cone([0, 0, 0], [0, 0, 1], alpha)
    kind, q, d = contact(Plane([0, 0, 0], n), cone)
    assert kind == "line" and abs(float(d @ n)) < 1e-9
    # the line of contact lies on the cone
    assert float(cone.distance((q + 3 * d)[None])[0]) < 1e-9
