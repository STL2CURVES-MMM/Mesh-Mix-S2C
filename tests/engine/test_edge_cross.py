"""DESIGN_EDGE_CROSS: the edge between two right simple surfaces is their true meeting curve."""
import numpy as np
import pytest

from mmm import cad
from mmm.fitting import Cylinder, Sphere


@pytest.fixture(autouse=True)
def _no_readings_left():
    """The corner tests note each reading in a list that the next build in this process writes to its log: a test that asks
    them without a build empties it, or a later test finds this one's lines in its own log (test_parts_at_once did)."""
    yield
    cad._AXIS_READINGS.clear()


def test_cylinder_through_a_sphere_meets_it_in_a_known_circle(monkeypatch):
    sp = Sphere(np.array([1.0, 2.0, 3.0]), 15.0)
    cy = Cylinder(np.array([1.0, 2.0, -40.0]), np.array([0.0, 0.0, 1.0]), 3.0)
    P = np.array([[4.0, 2.0, 3.0 - np.sqrt(216.0)]])       # (a point of the lower circle)
    monkeypatch.setattr(cad, "_EDGE_CROSS", False)
    assert cad._known_curve([cy, sp], P) is None           # (off: as before)
    monkeypatch.setattr(cad, "_EDGE_CROSS", True)
    kind, c, n, r = cad._known_curve([sp, cy], P, 1e-6)
    assert kind == "circle" and abs(r - 3.0) < 1e-12
    assert np.allclose(c, [1.0, 2.0, 3.0 - np.sqrt(216.0)])
    # every point of the circle is on both surfaces
    u = np.array([1.0, 0.0, 0.0]); v = np.cross(n, u)
    t = np.linspace(0, 2 * np.pi, 13)
    S = c + r * (np.outer(np.cos(t), u) + np.outer(np.sin(t), v))
    assert np.abs(np.asarray(sp.distance(S))).max() < 1e-9 and np.abs(np.asarray(cy.distance(S))).max() < 1e-9
    # the upper circle, chosen by the border's points
    kind, c, n, r = cad._known_curve([cy, sp], P * [1, 1, -1] + [0, 0, 6.0], 1e-6)
    assert c[2] > 3.0


def test_cylinder_off_the_centre_has_no_known_circle(monkeypatch):
    monkeypatch.setattr(cad, "_EDGE_CROSS", True)
    sp = Sphere(np.array([0.0, 0.0, 0.0]), 15.0)
    cy = Cylinder(np.array([0.5, 0.0, 0.0]), np.array([0.0, 0.0, 1.0]), 3.0)
    assert cad._known_curve([cy, sp], np.zeros((1, 3)), 1e-3) is None


def test_equal_pipes_meet_in_half_ellipses_through_their_touching_points():
    a = Cylinder(np.array([0.0, 0.0, -20.0]), np.array([0.0, 0.0, 1.0]), 8.0)
    b = Cylinder(np.array([-30.0, 1e-8, 0.0]), np.array([1.0, 0.0, 0.0]), 8.0)
    hit = cad._equal_pipes_touch([a, b], 1e-4)
    assert hit is not None and np.allclose(sorted(p[1] for p in hit), [-8.0, 8.0], atol=1e-6)
    assert cad._equal_pipes_touch([a, b], 1e-9) is None          # (the axes pass 1e-8 apart)
    # a border through x > 0, z > 0: the half in the plane z = x
    P = np.array([[0.0, -8.0, 0.0], [8.0 * np.cos(0.5), -8.0 * np.sin(0.5), 8.0 * np.cos(0.5)], [8.0, 0.0, 8.0], [0.0, 8.0, 0.0]])
    kind, c, n, x, major, minor = cad._equal_pipes_ellipse([a, b], P, 1e-4)
    assert kind == "ellipse" and abs(minor - 8.0) < 1e-12 and abs(major - 8.0 * np.sqrt(2.0)) < 1e-9
    y = np.cross(n, x)
    t = np.linspace(-np.pi / 2, np.pi / 2, 9)
    S = c + np.outer(major * np.cos(t), x) + np.outer(minor * np.sin(t), y)
    assert np.abs(np.asarray(a.distance(S))).max() < 1e-6 and np.abs(np.asarray(b.distance(S))).max() < 1e-6
    assert np.abs(S[:, 0] - S[:, 2]).max() < 1e-6 or np.abs(S[:, 0] + S[:, 2]).max() < 1e-6


def test_unequal_or_parallel_pipes_have_no_touching_points():
    a = Cylinder(np.array([0.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0]), 8.0)
    assert cad._equal_pipes_touch([a, Cylinder(np.array([0.0, 0.0, 0.0]), np.array([1.0, 0.0, 0.0]), 5.0)], 1e-4) is None
    assert cad._equal_pipes_touch([a, Cylinder(np.array([20.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0]), 8.0)], 1e-4) is None


def test_two_crossing_fillets_and_a_pin_meet_at_their_touching_point():
    pin = Cylinder(np.array([94.5618, 206.6582, 0.0]), np.array([0.0, 0.0, 1.0]), 0.5)
    fillet = Cylinder(np.array([95.5618, 0.0, 11.5]), np.array([0.0, -1.0, 0.0]), 0.5)
    t = cad._touch_point([pin, fillet], 1e-6)
    assert t is not None and np.allclose(t, [95.0618, 206.6582, 11.5], atol=1e-9)
    # (axes passing further apart than the radii: no touching point)
    away = Cylinder(np.array([95.6618, 0.0, 11.5]), np.array([0.0, -1.0, 0.0]), 0.5)
    assert cad._touch_point([pin, away], 1e-6) is None


class _Free:
    """A freeform surface as the build sees one: kind and geom()."""
    kind = "freeform"

    def __init__(self, g):
        self._g = g

    def geom(self):
        return self._g


def _bspline_plane(z):
    """The plane z = const as a B-spline surface over [-50, 50]^2."""
    from OCP.Geom import Geom_Plane
    from OCP.GeomConvert import GeomConvert
    from OCP.Geom import Geom_RectangularTrimmedSurface
    from OCP.gp import gp_Pln, gp_Pnt, gp_Dir
    pl = Geom_Plane(gp_Pln(gp_Pnt(0.0, 0.0, z), gp_Dir(0.0, 0.0, 1.0)))
    return GeomConvert.SurfaceToBSplineSurface_s(Geom_RectangularTrimmedSurface(pl, -50.0, 50.0, -50.0, 50.0))


def test_a_border_point_with_a_freeform_side_is_laid_where_the_surfaces_meet():
    tol = 0.01
    cy = Cylinder(np.array([0.0, 0.0, -20.0]), np.array([0.0, 0.0, 1.0]), 5.0)
    fr = _Free(_bspline_plane(2.0))
    # crossing: on both
    x = cad._laid_point(np.array([5.02, 0.0, 2.01]), [cy, fr], 4 * tol, tol)
    assert x is not None and cad._off_both(x, [cy, fr]) < 1e-6
    # near-tangent (a cylinder lying under the plane 0.5 tol below): the middle, a quarter tol off each
    cy2 = Cylinder(np.array([-20.0, 0.0, 2.0 - 0.005 - 5.0]), np.array([1.0, 0.0, 0.0]), 5.0)
    x = cad._laid_point(np.array([0.3, 0.004, 2.003]), [cy2, fr], 4 * tol, tol, np.array([1.0, 0.0, 0.0]))
    assert x is not None and abs(cad._off_both(x, [cy2, fr]) - 0.0025) < 2e-4
    assert abs(x[0] - 0.3) < 1e-9                                  # (held across the border: no slide along it)
    # too far: refused
    assert cad._laid_point(np.array([5.5, 0.0, 2.5]), [cy, fr], 4 * tol, tol) is None


def test_a_plane_slanting_across_a_cone_cuts_a_known_ellipse(monkeypatch):
    from mmm.fitting import Cone, Plane
    co = Cone(np.array([1.0, -2.0, -5.0]), np.array([0.0, 0.0, 1.0]), np.radians(7.5))
    pl = Plane(np.array([1.0, -2.0, 20.0]), np.array([0.0, np.sin(np.radians(30.0)), np.cos(np.radians(30.0))]))
    monkeypatch.setattr(cad, "_EDGE_CROSS", False)
    assert cad._known_curve([pl, co], np.zeros((1, 3))) is None          # (off: as before)
    monkeypatch.setattr(cad, "_EDGE_CROSS", True)
    known = cad._known_curve([co, pl], np.zeros((1, 3)))
    assert known[0] == "ellipse"
    # points of both surfaces, each found on its own ray of the cone: on the known ellipse
    P = []
    for t in np.linspace(0, 2 * np.pi, 17)[:-1]:
        g = np.cos(co.alpha) * co.d + np.sin(co.alpha) * np.array([np.cos(t), np.sin(t), 0.0])
        k = float(pl.n @ (pl.origin - co.apex)) / float(pl.n @ g)
        P.append(co.apex + k * g)
    assert cad._curve_gap(known, np.array(P)) < 1e-9
    # a plane along the cone's side cuts no ellipse
    side = Plane(np.array([1.0, -2.0, 20.0]), np.array([0.0, np.cos(np.radians(5.0)), np.sin(np.radians(5.0))]))
    assert cad._known_curve([side, co], np.zeros((1, 3))) is None


def test_a_laid_curve_keeps_the_mesh_corners_within_the_tolerance():
    from OCP.GC import GC_MakeSegment
    from OCP.gp import gp_Pnt
    curve = GC_MakeSegment(gp_Pnt(0.0, 0.0, 0.0), gp_Pnt(10.0, 0.0, 0.0)).Value()
    tol = 0.01
    assert cad._keeps_corners(curve, np.array([[2.0, 0.009, 0.0], [7.0, 0.0, -0.009]]), tol)
    assert not cad._keeps_corners(curve, np.array([[2.0, 0.0, 0.0], [7.0, 0.015, 0.0]]), tol)   # (one corner 1.5 tol off)
    assert cad._keeps_corners(curve, np.zeros((0, 3)), tol)                                       # (two corners only)


def test_seeded_bounds_are_never_nearer_and_the_largest_is_the_same_to_the_bit():
    """(EFF_SEEDED_FOOT) On a curved freeform surface, every bound found from a seed is no nearer than the whole search's
    foot, and _off_max gives the very largest _off_both."""
    from OCP.Geom import Geom_RectangularTrimmedSurface, Geom_SphericalSurface
    from OCP.GeomConvert import GeomConvert
    from OCP.gp import gp_Ax3, gp_Dir, gp_Pnt
    sph = Geom_SphericalSurface(gp_Ax3(gp_Pnt(0.0, 0.0, 0.0), gp_Dir(0.0, 0.0, 1.0)), 10.0)
    fr = _Free(GeomConvert.SurfaceToBSplineSurface_s(Geom_RectangularTrimmedSurface(sph, 0.2, 2.8, -1.2, 1.2)))
    cy = Cylinder(np.array([0.0, 0.0, -20.0]), np.array([0.0, 0.0, 1.0]), 9.9)
    t = np.linspace(0.3, 2.7, 61)
    S = np.c_[10.02 * np.cos(t), 10.02 * np.sin(t), 0.3 * np.sin(3 * t)]       # a wavy border near both
    exact = np.array([cad._off_both(s, [cy, fr]) for s in S])
    ub = cad._off_bounds(S, [cy, fr])
    assert np.all(ub >= exact - 1e-12)
    assert cad._off_max(S, [cy, fr], ub) == exact.max()


def test_a_plane_and_a_cone_a_hair_off_one_axis_meet_in_the_circle(monkeypatch):
    """(DESIGN_EDGE_CROSS) The test part 11's end plane and chamfer cone, coaxial as drawn, fitted 2e-10 off parallel in
    cosine: the circle when it holds within what the border is held to, not a near-circle ellipse; and only then."""
    from mmm.fitting import Cone, Plane
    monkeypatch.setattr(cad, "_EDGE_CROSS", True)
    tilt = np.sqrt(2 * 2.2e-10)                                           # 1 - cos = 2.2e-10
    d = np.array([np.sin(tilt), 0.0, np.cos(tilt)])
    co = Cone(np.array([5.0, 5.75, -2.8867513]), d, np.radians(60.0))
    pl = Plane(np.array([5.0, 5.75, 0.0]), np.array([0.0, 0.0, 1.0]))
    P = np.array([[10.0, 5.75, 0.0]])
    got = cad._known_curve([pl, co], P, 1e-3)
    assert got is not None and got[0] == "circle" and abs(got[3] - 5.0) < 1e-5
    assert np.allclose(got[2] / np.linalg.norm(got[2]), d)
    # (held to far less than the tilt lifts it: the ellipse, as before)
    got = cad._known_curve([pl, co], P, 1e-9)
    assert got is not None and got[0] == "ellipse"


def _plate_rack_hole(deg=0.33):
    """test part 7's edge 127: a hole of radius 0.5 whose fitted axis leans 0.33 degrees off the plate's normal."""
    from mmm.fitting import Plane
    t = np.radians(deg)
    cy = Cylinder(np.array([0.0, 0.0, -5.0]), np.array([np.sin(t), 0.0, np.cos(t)]), 0.5)
    pl = Plane(np.array([0.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0]))
    return pl, cy, np.array([[0.5, 0.0, 0.0]])


def _frame(d):
    d = np.asarray(d, float) / np.linalg.norm(d)
    e1 = np.cross(d, [1.0, 0.0, 0.0] if abs(d[0]) < 0.9 else [0.0, 1.0, 0.0])
    e1 /= np.linalg.norm(e1)
    return d, e1, np.cross(d, e1)


def _ring_corners(centre, n, radii, k=24):
    """Corners on a plane, in rings round a point."""
    _, e1, e2 = _frame(n)
    t = np.linspace(0, 2 * np.pi, k, endpoint=False)
    return np.vstack([centre + r * (np.outer(np.cos(t), e1) + np.outer(np.sin(t), e2)) for r in radii])


def _wall_corners(a, d, radius_at, heights, k=24):
    """Corners on a surface of revolution about the line through a along d: radius_at(h) at each height h."""
    d, e1, e2 = _frame(d)
    t = np.linspace(0, 2 * np.pi, k, endpoint=False)
    return np.vstack([a + h * d + radius_at(h) * (np.outer(np.cos(t), e1) + np.outer(np.sin(t), e2)) for h in heights])


def _plate_rack_corners(pl, cy):
    """Corners as the file has them where the hole leans in it: on the leaning hole's wall, and on the plate round it."""
    return (_ring_corners(pl.origin, pl.n, [0.8, 1.2, 2.0]), _wall_corners(cy.a, cy.d, lambda h: 0.5, [4.0, 4.5, 5.0]))


def test_a_leaning_hole_gets_its_circle_only_within_the_files_limit(monkeypatch):
    """(the ellipse rule) The circle square to the axis stands r sin(angle) = 0.0029 off the plate: within the
    border's tolerance (3e-3) but past a file limit of 1.2e-4, so the exact ellipse; under a limit above 0.0029, the circle."""
    monkeypatch.setattr(cad, "_EDGE_CROSS", True)
    pl, cy, P = _plate_rack_hole()
    lean = 0.5 * np.sin(np.radians(0.33))
    centre = cy.a + (float((pl.origin - cy.a) @ pl.n) / float(pl.n @ cy.d)) * cy.d   # (the axis where it meets the plate)
    assert abs(cad._circle_off(("circle", centre, cy.d, 0.5), [pl, cy]) - lean) < 1e-6
    square = lambda got: np.allclose(np.asarray(got[2]) / np.linalg.norm(got[2]), cy.d)      # (the circle square to the axis)
    flat = lambda got: np.allclose(np.asarray(got[2]) / np.linalg.norm(got[2]), pl.n)       # (the circle in the plate)
    got = cad._known_curve([pl, cy], P, 3e-3)                               # (no file limit given: as an earlier version)
    assert got[0] == "circle" and square(got)
    C = _plate_rack_corners(pl, cy)
    got = cad._known_curve([pl, cy], P, 3e-3, 1.01 * lean, corners=C)       # (just within the limit: the square circle)
    assert got[0] == "circle" and square(got)
    # (just past it, the corners showing the lean: the exact ellipse, whose axes differ by 0.5 (1/cos - 1) = 8.3e-6, under
    # that limit: so the circle in the plate, on it exactly, and within half that of the hole)
    assert cad._on_one_axis([pl, cy], C, 0.99 * lean) is False
    got = cad._known_curve([pl, cy], P, 3e-3, 0.99 * lean, corners=C)
    assert got[0] == "circle" and flat(got)
    assert cad._circle_off(got, [pl, cy]) < 0.5 * 0.5 * (1 / np.cos(np.radians(0.33)) - 1) + 1e-9
    got = cad._known_curve([pl, cy], P, 3e-3, 1e-6, corners=C)              # (a limit under the axes' difference: the ellipse)
    assert got[0] == "ellipse" and got[4] >= got[5] and abs(got[5] - 0.5) < 1e-12
    # (with no corners to say, the circle held as before the rule)
    got = cad._known_curve([pl, cy], P, 3e-3, 1e-6)
    assert got[0] == "circle" and square(got)


def test_a_hole_square_in_the_file_but_fitted_leaning_keeps_its_circle(monkeypatch):
    """(the ellipse rule) The test part 3's case: the file's corners lie on a hole square to the plate, and only
    the fit leans (0.33 degrees). On one shared axis the corners of both stand as near as on the two fits (nearer), so the
    pair is on one axis and the circle stands, though it stands 0.0029 off the fitted surfaces' exact crossing."""
    monkeypatch.setattr(cad, "_EDGE_CROSS", True)
    pl, cy, P = _plate_rack_hole()
    lean = 0.5 * np.sin(np.radians(0.33))
    C = (_ring_corners(pl.origin, pl.n, [0.8, 1.2, 2.0]), _wall_corners(np.array([0.0, 0.0, -1.0]), pl.n, lambda h: 0.5,
                                                                        [0.0, 0.5, 1.0]))
    assert cad._on_one_axis([pl, cy], C, 0.01 * lean) is True
    cad._NEAR_AXIS_ACTS.clear()
    acted = []
    got = cad._known_curve([pl, cy], P, 3e-3, 0.01 * lean, corners=C, acted=acted)
    assert got[0] == "circle" and np.allclose(np.asarray(got[2]) / np.linalg.norm(got[2]), cy.d)
    assert acted == [] and [x[0] for x in cad._NEAR_AXIS_ACTS] == ["kept on one axis"]
    cad._NEAR_AXIS_ACTS.clear()


def test_a_surface_with_too_few_corners_keeps_the_circle(monkeypatch):
    monkeypatch.setattr(cad, "_EDGE_CROSS", True)
    pl, cy, P = _plate_rack_hole()
    full = _plate_rack_corners(pl, cy)
    assert cad._on_one_axis([pl, cy], (full[0], full[1][:5]), 1e-6) is None      # (a cylinder's own fit settles 5)
    assert cad._on_one_axis([pl, cy], (full[0][:3], full[1]), 1e-6) is None      # (a plane's, 3)
    got = cad._known_curve([pl, cy], P, 3e-3, 1e-6, corners=(full[0], full[1][:5]))
    assert got[0] == "circle"


def test_back_puts_the_circle_held_before_the_rule(monkeypatch):
    """A border whose face the rule's choice left with a negative area goes back: the circle as held before the rule, and
    no in-plane circle either."""
    monkeypatch.setattr(cad, "_EDGE_CROSS", True)
    pl, cy, P = _plate_rack_hole()
    C = _plate_rack_corners(pl, cy)
    acted = []
    got = cad._known_curve([pl, cy], P, 3e-3, 1e-6, corners=C, back=True, acted=acted)
    assert got[0] == "circle" and np.allclose(np.asarray(got[2]) / np.linalg.norm(got[2]), cy.d) and acted == []
    acted = []
    cad._known_curve([pl, cy], P, 3e-3, 0.5 * 0.5 * np.sin(np.radians(0.33)), corners=C, acted=acted)
    assert acted == ["refused", "in plane"]
    cad._NEAR_AXIS_ACTS.clear()


def test_cone_and_cylinder_on_one_axis_by_their_corners():
    """A countersink: a cylinder of radius 1.7 and a 64-degree cone, coaxial in the file, fitted 0.2 degrees apart: on one
    axis. The same pair with the cone's corners leaning 0.2 degrees in the file: not."""
    from mmm.fitting import Cone
    t = np.radians(0.2)
    cy = Cylinder(np.zeros(3), np.array([0.0, 0.0, 1.0]), 1.7)
    al = np.radians(64.0)
    co_fit = Cone(np.array([0.0, 0.0, 2.0]), np.array([np.sin(t), 0.0, -np.cos(t)]), al)
    Cc = _wall_corners(np.zeros(3), [0, 0, 1], lambda h: 1.7, [-3.0, -2.0, -1.0, 1.0])
    Co_true = _wall_corners(np.array([0.0, 0.0, 2.0]), [0, 0, -1], lambda h: h * np.tan(al), [0.2, 0.5, 0.8])
    assert cad._on_one_axis([cy, co_fit], (Cc, Co_true), 1e-5) is True
    Co_lean = _wall_corners(co_fit.apex, co_fit.d, lambda h: h * np.tan(al), [0.2, 0.5, 0.8])
    assert cad._on_one_axis([cy, co_fit], (Cc, Co_lean), 1e-5) is False


def test_coaxial_cone_and_plane_leaning_a_hair_are_saved_as_the_circle_in_the_plane(monkeypatch):
    """(the ellipse rule) A plane and a cone of radius 5 at the plane whose fitted axis leans so the square
    circle stands 1e-4 off the plane: past a file limit of 3.8e-6 (test part 11's float32 file), the exact ellipse is a
    near-circle, and is saved as the circle in the plane, never one whose minor comes out over its major."""
    from mmm.fitting import Cone, Plane
    monkeypatch.setattr(cad, "_EDGE_CROSS", True)
    tilt = 1e-4 / 5.0                                                       # (r sin(tilt) = 1e-4)
    d = np.array([np.sin(tilt), 0.0, np.cos(tilt)])
    co = Cone(np.array([0.0, 0.0, -2.8867513]), d, np.radians(60.0))
    pl = Plane(np.array([0.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0]))
    P = np.array([[5.0, 0.0, 0.0]])
    cad._NEAR_AXIS_ACTS.clear()
    C = (_ring_corners(pl.origin, pl.n, [6.0, 7.0, 8.0]), _wall_corners(co.apex, co.d, lambda h: h * np.tan(co.alpha), [1.0, 2.0, 2.8]))
    got = cad._known_curve([pl, co], P, 1e-3, 3.8e-6, corners=C)
    assert got is not None and got[0] == "circle"
    assert np.allclose(np.asarray(got[2]) / np.linalg.norm(got[2]), [0.0, 0.0, 1.0])     # (in the plane)
    assert abs(got[1][2]) < 1e-12 and abs(got[3] - 5.0) < 1e-3
    assert cad._circle_off(got, [pl, co]) < 3.8e-6
    assert len(cad._NEAR_AXIS_ACTS) == 1                                    # (the square circle was refused, and said so)
    cad._NEAR_AXIS_ACTS.clear()


def test_the_ellipse_rule_records_where_it_acted(monkeypatch):
    monkeypatch.setattr(cad, "_EDGE_CROSS", True)
    pl, cy, P = _plate_rack_hole()
    cad._NEAR_AXIS_ACTS.clear()
    C = _plate_rack_corners(pl, cy)
    cad._known_curve([pl, cy], P, 3e-3, 0.01, corners=C)
    assert cad._NEAR_AXIS_ACTS == []
    cad._known_curve([pl, cy], P, 3e-3, 1.2e-4, corners=C)
    assert len(cad._NEAR_AXIS_ACTS) == 1
    what, pair, r, off, lim = cad._NEAR_AXIS_ACTS[0]
    assert what == "refused" and pair == "plane-cylinder" and r == 0.5
    assert abs(off - 0.5 * np.sin(np.radians(0.33))) < 1e-6 and lim == 1.2e-4
    cad._NEAR_AXIS_ACTS.clear()


def _segment(a, b):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
    from OCP.gp import gp_Pnt
    return BRepBuilderAPI_MakeEdge(gp_Pnt(*map(float, a)), gp_Pnt(*map(float, b))).Edge()


def test_corner_distances_take_the_foot_within_the_edge_or_its_end():
    e = _segment([0, 0, 0], [2, 0, 0])
    d = cad._corner_distances(np.array([[1.0, 0.5, 0.0], [3.0, 0.0, 0.0], [-1.0, 0.0, 1.0]]), [e])
    assert np.allclose(d, [0.5, 1.0, np.sqrt(2.0)])


def test_cross_off_puts_the_switch_back(monkeypatch):
    monkeypatch.setattr(cad, "_EDGE_CROSS", True)
    with cad._cross_off():
        assert cad._EDGE_CROSS is False
    assert cad._EDGE_CROSS is True


class _Chain:
    def __init__(self):
        self.verts, self.left, self.right, self.closed, self.edges = [0, 1, 2], 0, 1, False, []


class _Stub:
    """Just what _held_by_corners reads of an assembler: today's edge along the mesh's corners when the crossing rules
    are off, and the crossing's edge offset by `shift` when on."""

    def __init__(self, today_off, shift, lim=1e-5):
        from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
        from OCP.gp import gp_Pnt

        class R:
            def __init__(self, prim):
                self.prim, self.kind = prim, prim.kind
        self.regions = [R(Cylinder(np.zeros(3), np.array([0.0, 0.0, 1.0]), 1.0)),
                        R(Cylinder(np.zeros(3), np.array([1.0, 0.0, 0.0]), 1.0))]
        self.V_mesh = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [2.0, 0.0, 0.0]])
        self.V = self.V_mesh.copy()         # (the corners as solved)
        self.vtol = np.zeros(3)
        self._v = [BRepBuilderAPI_MakeVertex(gp_Pnt(*p)).Vertex() for p in self.V_mesh]
        self.laid_keys, self.held_decided, self.held_refused = set(), {}, []
        self.held_tally = {"kept": 0, "refused": 0}
        self.edge_limit, self.ext = lim, 2.0
        self.today_off, self.shift, self.built = today_off, shift, []

    def vertex(self, vi):
        return self._v[vi]

    def _build_chain_edges(self, chain):
        y = self.shift if cad._EDGE_CROSS else self.today_off
        self.built.append("new" if cad._EDGE_CROSS else "today")
        chain.edges = [_segment([0, y, 0], [2, y, 0])]


def _held(stub, chain):
    cad.CADAssembler._held_by_corners(stub, chain)
    return float(cad._corner_distances(stub.V_mesh, chain.edges).max())


def test_a_crossing_off_the_corners_held_by_todays_edge_is_refused(monkeypatch):
    """test part 1's laid freeform crossings moved edges off corners held exactly: today's
    edge is built instead, the verdict kept for the later rounds, and the refusal recorded with its farthest corner."""
    monkeypatch.setattr(cad.keptcheck, "ON", False)     # (the builds are counted: the check mode builds each again)
    monkeypatch.setattr(cad, "_EDGE_CROSS", True)
    st, ch = _Stub(today_off=0.0, shift=1e-3), _Chain()
    assert _held(st, ch) < 1e-12 and st.built == ["new", "today"]
    assert st.held_tally == {"kept": 0, "refused": 1} and st.held_refused[0][-1] == 3      # (3 corners lost, as test part 1's)
    st.built.clear()
    assert _held(st, _Chain()) < 1e-12 and st.built == ["today"]                          # (the verdict kept: one build)


def test_a_verdict_is_taken_again_when_a_face_or_a_corner_changes(monkeypatch):
    """(12-17) A verdict is kept only while both surfaces and the border's corners are what they were: a
    round that refits a face, or moves a corner, has it taken again."""
    monkeypatch.setattr(cad.keptcheck, "ON", False)     # (the builds are counted: the check mode builds each again)
    monkeypatch.setattr(cad, "_EDGE_CROSS", True)
    st = _Stub(today_off=0.0, shift=1e-3)
    _held(st, _Chain())
    st.built.clear()
    st.regions[1].prim = Cylinder(np.zeros(3), np.array([1.0, 0.0, 0.0]), 1.25)      # (the face fitted again)
    _held(st, _Chain())
    assert st.built == ["new", "today"]
    st.built.clear()
    st.V_mesh = st.V_mesh + np.array([0.0, 0.0, 1e-9])                              # (a corner moved)
    _held(st, _Chain())
    assert st.built == ["new", "today"]
    st.built.clear()
    _held(st, _Chain())
    assert st.built == ["today"]


class _FreeSide:
    """A surface the crossing rules see as freeform: no parameters of its own, `geom` a method (as on some of ours)."""
    kind = "freeform"

    def __init__(self, lift):
        self.lift = lift

    def geom(self):
        raise AssertionError("not to be built for a key")

    def distance(self, Q):
        return np.abs(np.asarray(Q)[:, 2] - self.lift)


def test_a_freeform_side_is_keyed_by_where_it_stands_not_by_its_object():
    P = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [2.0, 0.0, 0.0]])
    assert cad._surface_content(_FreeSide(0.0), P) == cad._surface_content(_FreeSide(0.0), P)   # (another object, same place)
    assert cad._surface_content(_FreeSide(0.0), P) != cad._surface_content(_FreeSide(1e-9), P)  # (fitted again: moved)


def test_a_crossing_nearer_the_corners_than_todays_edge_is_kept(monkeypatch):
    monkeypatch.setattr(cad.keptcheck, "ON", False)     # (the builds are counted: the check mode builds each again)
    monkeypatch.setattr(cad, "_EDGE_CROSS", True)
    st, ch = _Stub(today_off=1e-3, shift=5e-4), _Chain()
    assert abs(_held(st, ch) - 5e-4) < 1e-12 and st.held_tally == {"kept": 1, "refused": 0}
    st.built.clear()
    _held(st, _Chain())
    assert st.built == ["new"]


def test_a_crossing_within_the_files_limit_needs_no_second_build(monkeypatch):
    monkeypatch.setattr(cad, "_EDGE_CROSS", True)
    st, ch = _Stub(today_off=1e-3, shift=1e-6), _Chain()
    _held(st, ch)
    assert st.built == ["new"] and st.held_tally == {"kept": 0, "refused": 0}


def test_no_trading_one_corner_for_another_within_an_edge(monkeypatch):
    """A crossing that brings some corners within the limit but takes one held exactly past it is refused (e366 on test part 1
    gained 4 and failed: no trading within an edge)."""
    monkeypatch.setattr(cad, "_EDGE_CROSS", True)
    st, ch = _Stub(today_off=0.0, shift=0.0), _Chain()

    def build(chain):
        st.built.append("new" if cad._EDGE_CROSS else "today")
        chain.edges = [_segment([0, 0, 0], [2, 1e-3, 0])] if cad._EDGE_CROSS else [_segment([0, 0, 0], [2, 0, 0])]
    st._build_chain_edges = build
    _held(st, ch)
    assert st.held_tally["refused"] == 1


def test_a_touch_point_is_taken_only_beside_a_mesh_corner():
    """a design vertex has a mesh corner on it; a point with none near is left alone."""
    s = _Stub(0.0, 0.0, lim=1e-5)
    assert cad.CADAssembler._touch_held(s, np.array([1.0, 0.0, 5e-6]))
    assert not cad.CADAssembler._touch_held(s, np.array([1.0, 0.0, 2e-5]))
    assert s.touch_tally["held"] == 1 and s.touch_tally["refused"] == 1


def test_a_touch_point_stands_without_an_edge_limit():
    s = _Stub(0.0, 0.0, lim=1e-5)
    s.edge_limit = None
    assert cad.CADAssembler._touch_held(s, np.array([9.0, 9.0, 9.0]))


def test_points_the_build_added_are_no_evidence(monkeypatch):
    """(test part 3, 12-17) a border through a point the build added past the mesh's own is measured by the mesh's corners
    alone; one with none of the mesh's corners is built as today's edge."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
    from OCP.gp import gp_Pnt
    monkeypatch.setattr(cad, "_EDGE_CROSS", True)

    def grown():
        s = _Stub(0.0, 1e-3)
        s.V = np.vstack([s.V, [[3.0, 0.0, 0.0]]])          # (a point the build added: index 3, past the mesh's 3)
        s.vtol = np.zeros(4)
        s._v.append(BRepBuilderAPI_MakeVertex(gp_Pnt(3.0, 0.0, 0.0)).Vertex())
        return s
    s = grown()
    c = _Chain()
    c.verts = [0, 1, 2, 3]
    cad.CADAssembler._held_by_corners(s, c)
    assert s.built[-1] == "today"                          # (the mesh's own three corners hold today's edge, not the shifted one)
    s = grown()
    c = _Chain()
    c.verts = [3, 3]
    cad.CADAssembler._held_by_corners(s, c)
    assert s.built == ["today"]                            # (no mesh corner on it: nothing to check, today's edge)
