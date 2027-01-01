"""The steps of EFF_SMOOTH_ARRAYS and EFF_SMOOTH_NEAR that a fault could hide in (2026-12-31). A trial planted 14 faults
in them on 12-29, and nine passed test_smooth_arrays.py. First the riskiest: while a face's edge curves are drawn again, its soundness is carried from
edge to edge instead of being asked twice for each."""
import collections
import os
import random
import subprocess
import sys

import numpy as np
import pytest
from scipy import sparse

import mms2c  # noqa: F401
from mmm import cad, freeform, smooth, smootharrays

from test_smooth_arrays import ROOT, _round, _surface

TOL = 1e-3
CORNERS = [(2, 2), (5, 1.5), (8, 2.5), (8.5, 6), (5.5, 8), (1.5, 7)]


def _face(off=()):
    """One face of six edges on a bent surface, each edge's curve on it running ahead of its 3D curve, so that every one strays. The 3D curves of the
    edges in ``off`` stand 1.5 tolerances off the surface."""
    from OCP.BRep import BRep_Builder, BRep_Tool
    from OCP.BRepAdaptor import BRepAdaptor_Curve2d
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeWire
    from OCP.BRepLib import BRepLib
    from OCP.collections import Array1_double, Array1_gp_Pnt2d, Array1_int
    from OCP.Geom2d import Geom2d_BSplineCurve, Geom2d_Line
    from OCP.gp import gp_Dir2d, gp_Pnt2d, gp_Trsf, gp_Vec

    surface = _surface(_round).geom()
    wire = BRepBuilderAPI_MakeWire()
    for p, q in zip(CORNERS, CORNERS[1:] + CORNERS[:1]):
        dx, dy = q[0] - p[0], q[1] - p[1]
        wire.Add(BRepBuilderAPI_MakeEdge(Geom2d_Line(gp_Pnt2d(*p), gp_Dir2d(dx, dy)), surface, 0.0, float(np.hypot(dx, dy))).Edge())
    face = BRepBuilderAPI_MakeFace(surface, wire.Wire(), True).Face()
    BRepLib.BuildCurves3d_s(face)
    B = BRep_Builder()
    for i, e in enumerate(_edges(face)):
        old = BRep_Tool.CurveOnSurface_s(e, face, 0.0, 0.0)
        c2 = BRepAdaptor_Curve2d(e, face)
        a, b = c2.FirstParameter(), c2.LastParameter()
        p, q = old.Value(a), old.Value(b)
        poles, knots, mults = Array1_gp_Pnt2d(1, 3), Array1_double(1, 2), Array1_int(1, 2)
        for k, s in ((1, 0.0), (2, 0.6), (3, 1.0)):
            poles.SetValue(k, gp_Pnt2d(p.X() + s * (q.X() - p.X()), p.Y() + s * (q.Y() - p.Y())))
        for k, t in ((1, a), (2, b)):
            knots.SetValue(k, t)
            mults.SetValue(k, 3)
        B.UpdateEdge(e, Geom2d_BSplineCurve(poles, knots, mults, 2), face, TOL)
        B.Range(e, face, a, b)
        if i in off:
            shift = gp_Trsf()
            shift.SetTranslation(gp_Vec(0, 0, 1.5 * TOL))
            curve = BRep_Tool.Curve_s(e, 0.0, 0.0).Transformed(shift)
            B.UpdateEdge(e, curve, TOL)
    return face


def _edges(face):
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    exe, out = TopExp_Explorer(face, TopAbs_EDGE), []
    while exe.More():
        out.append(TopoDS.Edge(exe.Current()))
        exe.Next()
    return out


def _state(face):
    """Each edge as it stands on the face: which curve it has (its number of control points tells how many points it was drawn through) and its tolerance."""
    from OCP.BRep import BRep_Tool

    return tuple((BRep_Tool.CurveOnSurface_s(e, face, 0.0, 0.0).NbPoles(), round(BRep_Tool.Tolerance_s(e) / TOL, 6)) for e in _edges(face))


class _Script:
    """What OpenCascade and the measuring would say, made up: it hangs on the face's own state and on nothing else, as the real answers do. So whoever
    carries an answer over has to have carried it over the same state."""

    def __init__(self, monkeypatch, seed, faults=True):
        self.seed, self.faults, self.asked, self.redraws, self.fresh_after_fault = seed, faults, 0, 0, []
        script = self

        class Check:
            def __init__(self, face):
                self.face = face

            def IsValid(self, *_):
                script.asked += 1
                return script.sound(_state(self.face))

        monkeypatch.setattr("OCP.BRepCheck.BRepCheck_Analyzer", Check)
        monkeypatch.setattr(cad, "_pcurve_stray", self.stray)
        self.curves = {}

    def say(self, *what):
        return random.Random(repr((self.seed, what))).random()

    def sound(self, state):
        return self.say("sound", state) < 0.45

    def stray(self, e, face, n=0, enough=float("inf")):
        i = next(k for k, x in enumerate(_edges(face)) if x.IsSame(e))
        poles = _state(face)[i][0]
        if poles == 3:
            return (1.3 if self.say("old", i) < 0.4 else 40) * TOL         # (the curve it came with)
        x = self.say("stray", i, poles)
        if self.faults and x < 0.12:
            raise ValueError("made up: the measuring ended in an error")
        return (0.5 if x < 0.5 else 1.4 if x < 0.75 else 3.0) * TOL      # (1.4: within a raised limit, but worse than some old curves)


def _run(monkeypatch, seed, on, off=(), faults=True):
    with monkeypatch.context() as m:
        m.setattr(cad, "_SMOOTH_ARRAYS", on)
        m.setattr(cad, "_PCURVE_GAP_COVER", bool(off))
        m.setattr(cad, "_PCURVE_MORE", True)
        m.setattr(cad._redraw_pcurve, "__defaults__", (9, None, None))         # (9, 33 and 129 points instead of 101, 401 and 1,601)
        m.setattr(cad.faults, "caught", lambda *a, **k: None)
        cad._cache["clean"].clear()
        face = _face(off)
        script = _Script(m, seed, faults)
        real, carried = cad._redraw_through, collections.Counter()

        def through(B, e, f, n, lim, sound=None):
            script.redraws += 1
            if sound:
                now = script.sound(_state(f))
                carried[f"{sound[-1]} for {now}"] += 1
            return real(B, e, f, n, lim, sound)

        m.setattr(cad, "_redraw_through", through)
        done = cad._redraw_strays(face)
        kept = len(cad._cache["clean"])
        cad._cache["clean"].clear()
        return (done, kept, _state(face)), carried, script


@pytest.mark.parametrize("off", [(), (0, 2, 3)])
def test_the_carried_soundness_is_the_one_a_fresh_check_gives(monkeypatch, off):
    """Off, every redraw asks for the face's soundness before and after; on, it is carried. For made-up verdicts that hang on the face's state alone both
    must keep and refuse the same curves, in every order of sound and unsound, of refusals, second tries and errors on the way."""
    carried, asked, seen = collections.Counter(), [0, 0], set()
    for seed in range(120):
        old, _, a = _run(monkeypatch, seed, False, off)
        new, c, b = _run(monkeypatch, seed, True, off)
        assert old == new, (seed, off)
        carried += c
        asked[0] += a.asked
        asked[1] += b.asked
        seen.add(old[0])
    assert carried["True for False"] == carried["False for True"] == 0, carried
    assert carried["True for True"] > 100 and carried["False for False"] > 100, carried        # (at work, and with both answers)
    assert asked[1] < 0.8 * asked[0], asked
    assert len(seen) > 3        # (some faces had none of their curves drawn again, some many)


def test_a_grown_tolerance_ends_what_was_carried(monkeypatch):
    """Where the 3D curve stands off the surface its edge's tolerance is raised, and stays raised when the curve is put back: the face isn't what it was."""
    grown = 0
    for seed in range(60):
        old, _, _ = _run(monkeypatch, seed, False, (0, 1, 2, 3, 4, 5), faults=False)
        new, _, _ = _run(monkeypatch, seed, True, (0, 1, 2, 3, 4, 5), faults=False)
        assert old == new, seed
        grown += sum(poles == 3 and tol > 1 for poles, tol in new[2])
    assert grown > 50, grown


def test_after_an_error_the_face_is_asked_afresh(monkeypatch):
    """An error can come at any place of a redraw. Whatever was carried until then is let go of."""
    monkeypatch.setattr(cad, "_SMOOTH_ARRAYS", True)
    monkeypatch.setattr(cad.faults, "caught", lambda *a, **k: None)
    lists, n = [], [0]

    def redraw(B, e, face, strayed=None, sound=None):
        n[0] += 1
        lists.append(list(sound))
        sound.append(True)
        if n[0] == 3:
            raise ValueError("made up")
        return True

    monkeypatch.setattr(cad, "_redraw_pcurve", redraw)
    cad._cache["clean"].clear()
    cad._redraw_strays(_face())
    cad._cache["clean"].clear()
    assert [len(x) for x in lists] == [0, 1, 2, 0, 1, 2], lists


def test_the_measuring_that_stops_early_answers_the_same_question():
    """How far a curve strays is measured no further than the caller asks: over the limit it says so, under it it gives the full number."""
    from OCP.BRep import BRep_Tool

    face, over = _face(), 0
    for e in _edges(face):
        for n in (9, 101):
            full = cad._pcurve_stray(e, face, n)
            assert full > BRep_Tool.Tolerance_s(e)
            for enough in (0.0, TOL, 0.3 * full, 0.999 * full, full, 1.5 * full):
                quick = cad._pcurve_stray(e, face, n, enough=enough)
                assert quick == full if full <= enough else enough < quick <= full
                over += quick < full
    assert over > 10


@pytest.mark.parametrize("script, drawn", [((True,), 0), ((False, True), 1), ((False, False), 1)])
def test_a_borders_second_curve_is_drawn_when_the_first_wont_do(monkeypatch, script, drawn):
    """The interpolation through a border's points is drawn only if the approximation is refused; the curve that comes out is the same."""
    t = np.linspace(0, 3, 14)
    P = np.c_[t, np.sin(2 * t), 0.2 * t * t]
    got = []
    for on in (False, True):
        with monkeypatch.context() as m:
            m.setattr(cad, "_SMOOTH_ARRAYS", on)
            said, count, real = list(script), [], cad._interpolated
            m.setattr(cad, "_monotonic_along", lambda *a: said.pop(0))
            m.setattr(cad, "_interpolated", lambda *a: count.append(1) or real(*a))
            curve, dev = cad.fit_chain_curve(P, 0.05)
            got.append((type(curve).__name__, cad._sample_curve(curve, 50).tolist(), dev))
            assert not said and (len(count) == drawn if on else len(count) == 1)
    assert got[0] == got[1]


def test_a_cells_three_solves_share_one_factoring(monkeypatch):
    x, y = np.meshgrid(np.arange(13.0), np.arange(13.0), indexing="ij")
    V = np.c_[x.ravel(), y.ravel(), 0.03 * (x.ravel() - 6) ** 2]
    a = (np.arange(12)[:, None] * 13 + np.arange(12)).ravel()
    F = np.concatenate([np.c_[a, a + 13, a + 1], np.c_[a + 13, a + 14, a + 1]])
    got, asked = [], []
    for on in (False, True):
        with monkeypatch.context() as m:
            m.setattr(freeform, "ARRAYS", on)
            n = collections.Counter()
            for name in ("splu", "spsolve"):
                m.setattr(freeform, name, lambda *k, _f=getattr(freeform, name), _n=name: n.update([_n]) or _f(*k))
            s = freeform.fit_cell(V, F, np.arange(len(F)), np.array([0, 0, 1.0]), 1e-4)
            got.append(s)
            asked.append(n)
    assert np.array_equal(got[0].ctrl, got[1].ctrl) and got[0].dev == got[1].dev
    assert asked[0]["splu"] == 0 and asked[1]["spsolve"] == 0 and asked[0]["spsolve"] == 3 * asked[1]["splu"] > 0


def test_the_walk_over_arrays_is_the_one_used(monkeypatch):
    from test_smooth_arrays import _grid

    _, F, cen, nb = _grid(8)
    n = []
    monkeypatch.setattr(freeform, "ARRAYS", True)
    monkeypatch.setattr(freeform.heapq, "heappop", lambda *a: n.append(1))
    parts = freeform._geodesic_split(np.arange(len(F)), cen, nb)
    assert not n and sum(map(len, parts)) == len(F)


def test_the_cage_is_solved_in_the_ordering_for_symmetric_matrices(monkeypatch):
    line = sparse.diags([-np.ones(29), 2.01 * np.ones(30), -np.ones(29)], [-1, 0, 1])
    A = sparse.kronsum(line, line).tocsr()
    asked, real = [], smooth.splu
    monkeypatch.setattr(smooth, "splu", lambda *a, **k: asked.append(k.get("permc_spec")) or real(*a, **k))
    for on in (False, True):
        monkeypatch.setattr(smooth, "NEAR", on)
        smooth._solve(A, np.ones((900, 3)), np.ones((900, 3)))
    assert asked == ["MMD_AT_PLUS_A"]


def test_a_wavy_surface_has_no_nearest_foot_without_the_bend(monkeypatch):
    """A gently waved surface (found by trying 6,000): Newton's walk from the point's own place ends in one hollow, and another is 0.86 nearer. The
    surface leans so little everywhere that only the bound on its bending can say no."""
    z = np.array([1.2142, 1.4779, 2.6109, 1.4083, 0.6145, 1.2642, 1.4583])
    s = _surface(lambda u, v: np.stack([u, v, np.broadcast_to(z[:, None], u.shape)], 2), 7)
    P = np.array([[4.066, 4.832, -5.333]])
    d, proven = smootharrays.feet(s, P)
    monkeypatch.setattr(freeform, "NEAR", False)
    old = s.distance(P)
    assert np.isfinite(d[0]) and d[0] - old[0] > 0.5 and not proven[0]
    monkeypatch.setattr(freeform, "NEAR", True)
    assert np.array_equal(s.distance(P), old)


@pytest.mark.parametrize("value, on", [(None, True), ("1", True), ("0", False)])
def test_the_switch_is_read_and_stands_on(value, on):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("EFF_", "DESIGN_", "MM_S2C_"))}
    env |= {} if value is None else {"EFF_SMOOTH_ARRAYS": value}
    code = "import mms2c; from mmm import cad, freeform, smooth; print(freeform.ARRAYS, cad._SMOOTH_ARRAYS, freeform.NEAR, smooth.NEAR)"
    out = subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert out.stdout.split() == [str(on), str(on), "False", "False"], out.stderr[-500:]


def test_opencascade_is_asked_only_for_the_feet_without_a_proof(monkeypatch):
    s = _surface(_round)
    q = np.random.default_rng(1).uniform(1, 9, (60, 2))
    P = np.concatenate([s.evaluate(q[:, 0], q[:, 1]) + [0, 0, 0.02], [[-1.0, 5, 1], [11, 5, 1]]])
    asked, real = [], freeform.GeomAPI_ProjectPointOnSurf
    monkeypatch.setattr(freeform, "GeomAPI_ProjectPointOnSurf", lambda *a: asked.append(1) or real(*a))
    monkeypatch.setattr(freeform, "NEAR", True)
    s.distance(P)
    assert len(asked) == int((~smootharrays.feet(s, P)[1]).sum()) < 10
