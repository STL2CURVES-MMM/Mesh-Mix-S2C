# 12-21 (DESIGN_SWEPT_PCURVE_RESEAT): a walked edge point that stuck (on a crease of the profile) and left
# the edge is put back by a global projection, moved by whole periods to lie next to the previous point; a point the walk holds stays.
import math

import mms2c  # noqa: F401  (stl2curves before numpy and OCP, as everywhere)
from OCP.Geom import Geom_CylindricalSurface, Geom_Plane
from OCP.gp import gp_Ax3, gp_Dir, gp_Pnt, gp_Pnt2d
from OCP.ShapeAnalysis import ShapeAnalysis_Surface

from mmm import sweep


class _Stuck:
    """A walk that never leaves the previous point (what NextValueOfUV did on the ring's crease); the global projection is real."""
    def __init__(self, g):
        self.sas = ShapeAnalysis_Surface(g)

    def NextValueOfUV(self, prev, p, tol):
        return gp_Pnt2d(prev.X(), prev.Y())

    def ValueOfUV(self, p, tol):
        return self.sas.ValueOfUV(p, tol)


def test_stuck_walk_reseated_on_a_plane():
    g = Geom_Plane(gp_Ax3(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)))
    q = sweep._walk_uv(g, _Stuck(g), gp_Pnt2d(0.0, 0.0), gp_Pnt(3.0, 4.0, 0.0), 1e-3)
    assert abs(q.X() - 3.0) < 1e-9 and abs(q.Y() - 4.0) < 1e-9


def test_reseat_keeps_to_the_previous_period():
    g = Geom_CylindricalSurface(gp_Ax3(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), 5.0)
    prev = gp_Pnt2d(2 * math.pi - 0.01, 1.0)
    p = gp_Pnt(5.0 * math.cos(0.01), 5.0 * math.sin(0.01), 1.0)
    q = sweep._walk_uv(g, _Stuck(g), prev, p, 1e-3)
    assert abs(q.X() - (2 * math.pi + 0.01)) < 1e-6 and abs(q.Y() - 1.0) < 1e-9


def test_a_held_walk_stays():
    g = Geom_Plane(gp_Ax3(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)))
    sas = ShapeAnalysis_Surface(g)
    q = sweep._walk_uv(g, sas, gp_Pnt2d(0.0, 0.0), gp_Pnt(0.1, 0.2, 0.0), 1e-3)
    assert abs(q.X() - 0.1) < 1e-9 and abs(q.Y() - 0.2) < 1e-9
