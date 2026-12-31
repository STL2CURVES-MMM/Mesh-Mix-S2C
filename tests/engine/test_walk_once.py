"""EFF_WALK_ONCE (sweep._projected_once; 2026-12-28): an edge that stands off its swept surface is
searched for on it once a point, not again at every refinement, and its curve is the same to the last bit. The surfaces and
edges are made here; no mesh is stored."""
import math
import os
import subprocess
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import mms2c  # noqa: E402,F401
from mmm import faults, keptcheck, sweep  # noqa: E402

TOL = 0.01


def _surface(kind, closed=False):
    """A swept surface of one motion with a profile that bends both ways."""
    s = np.linspace(0.0, 1.0, 120)
    if closed:
        a = 2 * math.pi * s[:-1]
        C = np.c_[(8 + 0.6 * np.cos(5 * a)) * np.cos(a), (8 + 0.6 * np.cos(5 * a)) * np.sin(a)]
    elif kind == "extrusion":
        C = np.c_[12 * s, 1.5 * np.sin(4 * s) + 0.3 * np.sin(17 * s)]
    else:
        C = np.c_[6 + 1.2 * np.sin(3 * s), 9 * s]           # (radius, height) about the axis
    motion = sweep.Motion(kind, (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), pitch=2.5 if kind == "helix" else 0.0)
    curve = sweep.ProfileCurve(C, TOL, closed=closed)
    t = (0.0, 7.0) if kind == "extrusion" else (0.1, 1.9)
    return sweep.SweptSurface(motion, curve, (0.0, 1.0), t, TOL)


def _edge(sw, off, way="across", turned=False):
    """An edge along the surface, across its profile, along its motion or askew, standing ``off`` it on one side; or, with
    ``off`` a pair, from the first distance to the second."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
    from OCP.GeomAPI import GeomAPI_Interpolate
    from OCP.collections import HArray1_gp_Pnt
    from OCP.gp import gp_Pnt

    n = 60
    w = np.linspace(0.12, 0.88, n)
    s0, s1 = sw.s_range
    t0, t1 = sw.t_range
    s = s0 + (s1 - s0) * (w if way != "along" else np.full(n, 0.41))
    t = t0 + (t1 - t0) * (w if way != "across" else np.full(n, 0.37))
    P = np.array([sw.X(np.array([a]), np.array([b]))[0] for a, b in zip(s, t)])
    N = sw.normal(P) if hasattr(sw, "normal") else np.zeros_like(P)
    d = np.linspace(*off, n) if isinstance(off, tuple) else np.full(n, off)
    P = P + d[:, None] * np.asarray(N, float).reshape(-1, 3)
    if turned:
        P = P[::-1]
    H = HArray1_gp_Pnt(1, n)
    for i, p in enumerate(P):
        H.SetValue(i + 1, gp_Pnt(*map(float, p)))
    it = GeomAPI_Interpolate(H, False, 1e-9)
    it.Perform()
    assert it.IsDone()
    return BRepBuilderAPI_MakeEdge(it.Curve()).Edge()


CASES = [("extrusion", False, 0.0, "askew"), ("extrusion", False, 0.03, "askew"), ("extrusion", False, 0.03, "across"),
         ("extrusion", False, (0.0, 0.05), "askew"), ("extrusion", True, 0.02, "across"), ("extrusion", False, 0.0006, "along"),
         ("revolution", False, 0.03, "askew"), ("revolution", False, 0.03, "along"), ("revolution", False, (0.04, 0.0), "across"),
         ("helix", False, 0.02, "askew"), ("helix", False, 0.0, "along")]


class _Seen:
    """Every step of the walk, and every search over the whole surface, as they were made."""

    def __init__(self, monkeypatch):
        import OCP.ShapeAnalysis as SA

        self.steps, self.searched = [], []
        walk, me, real = sweep._walk_uv, self, SA.ShapeAnalysis_Surface

        class Counted(real):
            def ValueOfUV(self, p, tol):
                me.searched.append((p.X(), p.Y(), p.Z()))
                return super().ValueOfUV(p, tol)

        def noted(g, sas, prev, p, *k):
            q = walk(g, sas, prev, p, *k)
            me.steps.append((p.X(), p.Y(), p.Z(), q.X(), q.Y()))
            return q

        monkeypatch.setattr(SA, "ShapeAnalysis_Surface", Counted)
        monkeypatch.setattr(sweep, "_walk_uv", noted)


def _curve(pc):
    if pc is None:
        return None
    return ([(pc.Pole(i).X(), pc.Pole(i).Y()) for i in range(1, pc.NbPoles() + 1)],
            [(pc.Knot(i), pc.Multiplicity(i)) for i in range(1, pc.NbKnots() + 1)], pc.Degree())


def _both_ways(monkeypatch, case, turned=False):
    kind, closed, off, way = case
    monkeypatch.setattr(sweep, "SWEPT_PCURVE", True)
    monkeypatch.setattr(sweep, "SWEPT_PCURVE_RESEAT", True)
    out = []
    for once in (False, True):
        sw = _surface(kind, closed)
        edge = _edge(sw, off, way, turned)
        with monkeypatch.context() as m:
            seen = _Seen(m)
            m.setattr(sweep, "WALK_ONCE", once)
            out.append((_curve(sw.pcurve(edge)), seen.steps, seen.searched))
    return out


@pytest.mark.parametrize("turned", [False, True])
@pytest.mark.parametrize("case", CASES, ids=lambda c: "-".join(str(x) for x in c).replace(" ", ""))
def test_every_step_and_the_curve_are_the_same_bits(monkeypatch, case, turned):
    (c0, steps0, asked0), (c1, steps1, asked1) = _both_ways(monkeypatch, case, turned)
    assert c0 is not None and steps0                      # (the walk was used at all)
    assert steps1 == steps0                               # every point's (u, v), at every refinement
    assert c1 == c0                                       # the curve: poles, knots, degree
    assert len(asked1) == len(set(asked1)) == len(set(asked0))      # each point searched once, and no other point


def test_an_edge_off_its_surface_is_refined_to_the_end_and_searched_once_a_point(monkeypatch):
    (_, steps, asked0), (_, _, asked1) = _both_ways(monkeypatch, ("extrusion", False, 0.03, "askew"))
    assert len(steps) == 40 + 79 + 157 + 313 + 625        # it never comes within the target
    assert len(asked0) == len(steps)                      # and today each step of each refinement is a search
    assert len(asked1) == 625


def test_a_held_edge_asks_for_nothing(monkeypatch):
    (_, steps, asked0), (_, _, asked1) = _both_ways(monkeypatch, ("extrusion", False, 0.0, "askew"))
    assert steps and not asked0 and not asked1


def test_the_switch_turns_it_off_and_on():
    """Asked for by name both ways, so it holds whether or not the switch stands on (mms2c/__init__.py)."""
    code = "from mmm import sweep; print(sweep.WALK_ONCE)"
    say = lambda v: subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=dict(os.environ, EFF_WALK_ONCE=v), capture_output=True, text=True, check=True).stdout.split()[-1]
    assert (say("0"), say("1")) == ("False", "True")


def test_two_points_a_bit_apart_are_two_points():
    from OCP.gp import gp_Pnt, gp_Pnt2d

    class Sas:
        n = 0

        def ValueOfUV(self, p, tol):
            Sas.n += 1
            return gp_Pnt2d(Sas.n, 0.0)

    asked, x = {}, 1.0
    a = sweep._projected_once(Sas(), gp_Pnt(x, 0.0, 0.0), asked)
    b = sweep._projected_once(Sas(), gp_Pnt(np.nextafter(x, 2.0), 0.0, 0.0), asked)
    assert a != b and sweep._projected_once(Sas(), gp_Pnt(x, 0.0, 0.0), asked) == a and Sas.n == 2


def test_the_check_mode_sees_a_wrong_kept_point(monkeypatch):
    """MM_S2C_KEPT_CHECK: a kept answer is worked out afresh and held against the kept one."""
    from OCP.gp import gp_Pnt, gp_Pnt2d

    class Sas:
        def ValueOfUV(self, p, tol):
            return gp_Pnt2d(p.X(), p.Y())

    monkeypatch.setattr(keptcheck, "ON", True)
    keptcheck.reset()
    told = lambda: [x for x in faults.collected() if x["type"] == keptcheck.EVENT + "edge points searched on a swept surface"]
    p, asked = gp_Pnt(1.0, 2.0, 3.0), {}
    n0 = len(told())
    for _ in range(2):
        assert sweep._projected_once(Sas(), p, asked) == (1.0, 2.0)
    assert len(told()) == n0                              # right: nothing said
    asked[next(iter(asked))] = (1.0, np.nextafter(2.0, 3.0))
    sweep._projected_once(Sas(), p, asked)
    assert len(told()) == n0 + 1
    keptcheck.reset()
