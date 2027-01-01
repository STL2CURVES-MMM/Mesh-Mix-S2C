"""EFF_CYLINDER_STEPS and DESIGN_CYLINDER_LOOK (features.corner_surface, cylinderlook.py; 2026-12-30): the cylinder through the corners of an
area is looked for from many starts at once, and refused at once where none holds them; the Jacobians of the fits are worked out in one go,
to the last bit. The areas are made here; no mesh is stored."""
import math
import os
import subprocess
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import mms2c  # noqa: E402,F401
from mms2c import cylinderlook, features  # noqa: E402
from mmm import keptcheck  # noqa: E402
from oldway import old_way  # noqa: E402,F401  (each test turns its own switch on)


def _area(kind, seed):
    """(mesh, its facets): a few slanting triangles on a cylinder, a saddle or a ball, turned any way."""
    rng = np.random.default_rng(seed)
    n = int(rng.integers(4, 7))
    x, y = (g.ravel() for g in np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n)))
    inner = (abs(x) < 1) & (abs(y) < 1)
    x, y = x + inner * rng.uniform(-0.15, 0.15, n * n), y + inner * rng.uniform(-0.15, 0.15, n * n)
    r = float(rng.uniform(1.3, 6.0))
    z = {"cylinder": np.sqrt(r * r - x * x), "saddle": 0.4 * x * y, "ball": np.sqrt(4.0 - x * x - y * y)}[kind]
    turn = np.linalg.qr(rng.normal(size=(3, 3)))[0]
    turn[:, 0] *= np.linalg.det(turn)
    P = np.c_[x, y, z] @ turn + rng.uniform(-20, 20, 3)
    k = np.arange(n * n).reshape(n, n)
    a, b, c, d = (v.ravel() for v in (k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]))
    mesh = features.Mesh(P, np.r_[np.c_[a, b, c], np.c_[a, c, d]])
    return mesh, np.arange(len(mesh.farea)), r


KINDS = [("cylinder", s) for s in range(6)] + [("saddle", s) for s in range(3)] + [("ball", s) for s in range(3)]


def _found(kind, seed, monkeypatch, steps=False, look=0):
    monkeypatch.setattr(cylinderlook, "STEPS", steps)
    monkeypatch.setattr(cylinderlook, "LOOK", look)
    mesh, facets, r = _area(kind, seed)
    return features.corner_surface(mesh, facets), r


@pytest.mark.parametrize("steps, look", [(True, 0), (False, 1), (True, 1)])
def test_the_same_cylinder(steps, look, monkeypatch):
    held = 0
    for kind, seed in KINDS:
        was, _ = _found(kind, seed, monkeypatch)
        got, _ = _found(kind, seed, monkeypatch, steps, look)
        assert keptcheck.differs(was, got) is None
        held += was is not None
    assert held >= 5


def test_a_fit_gets_the_jacobian_scipy_would_work_out():
    from scipy.optimize._numdiff import approx_derivative
    rng = np.random.default_rng(5)
    for _ in range(200):
        P = rng.normal(size=(int(rng.integers(5, 60)), 3)) * 3 + rng.uniform(-50, 50, 3)
        c0 = P.mean(axis=0)
        d, e1, e2 = features._frame(rng.normal(size=3) / 1.0)

        def cylinder(x):        # (features.corner_surface's own)
            dd = d + x[0] * e1 + x[1] * e2
            dd = dd / np.linalg.norm(dd)
            w = P - (c0 + x[2] * e1 + x[3] * e2)
            w -= np.outer(w @ dd, dd)
            return np.linalg.norm(w, axis=1) - x[4]
        x = rng.normal(size=5) * rng.choice([0.0, 0.1, 5.0, 100.0], 5)
        was, got = approx_derivative(cylinder, x, method="2-point", f0=cylinder(x)), cylinderlook.nudged(P, c0, d, e1, e2)(x)
        assert was.tobytes() == got.tobytes() and was.flags.f_contiguous == got.flags.f_contiguous


def test_the_looks_own_cylinder(monkeypatch):
    """=2: what the look holds is what was made, no further from the corners than the twelve fits' and found without them."""
    was = {k: _found(*k, monkeypatch)[0] for k in KINDS}
    monkeypatch.setattr("scipy.optimize.least_squares", None)
    for kind, seed in KINDS:
        got, r = _found(kind, seed, monkeypatch, look=2)
        assert (got is None) == (was[kind, seed] is None)
        if kind == "cylinder":
            assert abs(got.model.line[0] / r - 1) < 1e-5 and got.convex == was[kind, seed].convex
            P = _area(kind, seed)[0].pts
            assert np.abs(got.model.signed(P)).max() <= np.abs(was[kind, seed].model.signed(P)).max() + 1e-6


GENTLE = [[-2.1913, -2.9292, -3.9962], [-18.5448, -18.4655, -5.0343], [4.9764, 5.1143, 1.3664], [13.6078, 10.9683, -0.4075], [-1.6218, -1.3325, -1.3556], [2.9299, 3.6826, 1.8797],
          [10.4144, 10.0715, 3.4336], [-11.6628, -8.9061, 1.62], [17.1419, 14.9041, 3.2579], [-15.0497, -13.1076, -0.7639]]
GENTLE_T = [[4, 0, 1], [3, 4, 8], [0, 4, 3], [6, 5, 7], [5, 9, 7], [9, 4, 1], [4, 9, 5], [4, 2, 8], [2, 4, 5], [2, 6, 8], [6, 2, 5]]


@pytest.mark.parametrize("steps, held", [(cylinderlook.MOST_STEPS, True), (40, False)])
def test_a_gentle_curve_of_few_corners_is_not_refused_on_the_way(steps, held, monkeypatch):
    """Made corners on a cylinder of radius 301 over 16 degrees: after 40 steps the look had still not reached it, and refused what the fits hold."""
    monkeypatch.setattr(cylinderlook, "MOST_STEPS", steps)
    mesh = features.Mesh(np.array(GENTLE), np.array(GENTLE_T))
    monkeypatch.setattr(cylinderlook, "LOOK", 0)
    was = features.corner_surface(mesh, np.arange(11))
    monkeypatch.setattr(cylinderlook, "LOOK", 1)
    got = features.corner_surface(mesh, np.arange(11))
    assert abs(was.model.line[0] - 300.73) < 0.01
    assert keptcheck.differs(was, got) is None if held else got is None


def test_no_cylinder_is_refused_without_a_fit(monkeypatch):
    asked = []
    monkeypatch.setattr("scipy.optimize.least_squares", lambda *a, **k: asked.append(a))
    for kind, seed in KINDS[6:]:
        assert _found(kind, seed, monkeypatch, look=1)[0] is None
    assert not asked


def test_the_look_knows_no_unit():
    """The same area a thousand times as large, or as small, gives the same cylinder, as much larger."""
    mesh, _, r = _area("cylinder", 1)
    for by in (1e-3, 1.0, 1e3):
        P = mesh.pts * by
        d = np.array([0.0, 0.0, 1.0])
        miss, _, _, got, _ = cylinderlook.look(P, P.mean(axis=0), mesh.fn.mean(axis=0), [features._frame(d)])
        assert miss < 1e-6 * by and math.isclose(got, r * by, rel_tol=1e-5)


def test_the_switches():
    code = "import mms2c; from mms2c import cylinderlook as c; print(c.STEPS, c.LOOK)"
    say = lambda **v: subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=dict(os.environ, **v), capture_output=True, text=True, check=True).stdout.split()[-2:]       # noqa: E731
    assert say(EFF_CYLINDER_STEPS="0", DESIGN_CYLINDER_LOOK="0") == ["False", "0"]
    assert say(EFF_CYLINDER_STEPS="1", DESIGN_CYLINDER_LOOK="2") == ["True", "2"]
