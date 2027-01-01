# New 2026-12-31: tests of sweep._Laid.
"""A long profile's dense points are laid out again when asked for, no longer held by every curve and surface (60 turned
faces held 50 MB each, and every worker its own copy: 19 GB). That may never change a number: what is laid out again is
held here, bit by bit, against the points as the engine laid them out and held them before."""
import pickle
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pytest
from scipy.interpolate import make_splprep, splprep
from scipy.spatial import cKDTree

import mms2c  # noqa: F401  (the engine's own BLAS kernel first)
from mms2c import workers
from mmm import sweep

AXIS = sweep.Motion("revolution", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
LONG = 50_000
RANGE = (-0.013, 1.0271)


@pytest.fixture(autouse=True)
def _nothing_laid():
    sweep._laid.clear()
    yield
    sweep._laid.clear()


def _curve(kind, n=LONG):
    x = np.linspace(0, 2 * np.pi, 60)
    if kind == "closed":
        P = np.c_[10 + 3 * np.cos(x), 2 * np.sin(x)][:-1]
        spline, _ = splprep(np.vstack([P, P[:1]]).T, u=np.linspace(0, 1, 60), k=3, per=1, s=1e-6)
    else:
        P = np.c_[10 + np.sin(x), 3 * x]
        spline, _ = make_splprep(P.T, u=np.linspace(0, 1, 60), k=3, s=1e-6)
    return sweep.ProfileCurve.from_spline(P, 0.01, kind == "closed", spline, n)


def _surface(curve):
    return sweep.SweptSurface(AXIS, curve, RANGE, (0.0, 1.0), 0.01)


def _as_before(curve, s_range=None, n=LONG):
    """the points, parameters and nearest places as they were worked out while every curve and surface held them"""
    ts = np.linspace(0.0, 1.0, n, endpoint=not curve.closed) if s_range is None else np.linspace(s_range[0], s_range[1], max(400, 2 * n))
    S = curve.at(ts)
    d, s = sweep._on_polyline(cKDTree(S), S, ts, _asked(), curve.closed and s_range is None)
    return [x.tobytes() for x in (S, ts, d, s)]


def _asked():
    return np.random.default_rng(3).uniform((5, -4), (15, 20), (4000, 2))


def _now(o):
    """the same of a curve or a surface as it stands"""
    curve = isinstance(o, sweep.ProfileCurve)
    d, s = o.nearest(_asked()) if curve else o._nearest(_asked())
    return [np.asarray(x).tobytes() for x in ((o.S, o.ts) if curve else (o.SS, o.ss)) + (d, s)]


def _in_a_worker(data):
    curve, surf = pickle.loads(data)
    assert not sweep._laid          # (nothing came with them)
    return _now(curve), _now(surf)


@pytest.mark.parametrize("kind", ["open", "closed"])
def test_laid_again_to_the_last_bit_here_and_in_a_worker(kind):
    curve = _curve(kind)
    surf = _surface(curve)
    want = _as_before(curve), _as_before(curve, RANGE)
    assert (_now(curve), _now(surf)) == want
    sweep._laid.clear()             # (let go of, and laid out again)
    assert (_now(curve), _now(surf)) == want
    data = pickle.dumps((curve, surf), protocol=5)
    assert len(data) < 20_000       # (8.5 MB of points and search trees went along)
    sweep._laid.clear()
    came = pickle.loads(data)
    assert (_now(came[0]), _now(came[1])) == want
    with ProcessPoolExecutor(1) as pool:
        assert pool.submit(_in_a_worker, data).result() == want


def test_a_short_one_holds_its_points_as_ever():
    curve = _curve("open", 1000)
    surf = _surface(curve)
    assert {"S", "ts", "tree"} <= set(vars(curve)) and {"SS", "ss", "tree"} <= set(vars(surf)) and not sweep._laid
    assert (_now(curve), _now(surf)) == (_as_before(curve, n=1000), _as_before(curve, RANGE, 1000))


def test_a_few_are_kept_and_no_more(monkeypatch):
    monkeypatch.setattr(sweep, "LAID_KEPT", 4 * LONG)
    a = _curve("open")
    sa = _surface(a)
    assert "S" not in vars(a) and "SS" not in vars(sa) and len(sweep._laid) == 2
    first, was = a.tree, sa.tree
    assert pickle.loads(pickle.dumps(a)).tree is first          # (the same numbers are laid out once, whoever asks)
    b = _curve("closed")
    assert sum(len(x[1]) for x in sweep._laid.values()) == 4 * LONG
    _surface(b)
    assert sum(len(x[1]) for x in sweep._laid.values()) <= 4 * LONG
    assert sa.tree is not was and _now(sa) == _as_before(a, RANGE)          # (the one asked for longest ago went)
    monkeypatch.setattr(sweep, "LAID_KEPT", 10)
    assert _now(b) == _as_before(b) and _now(a) == _as_before(a) and len(sweep._laid) <= 2
    sweep._laid.clear()
    assert _now(sa) == _as_before(a, RANGE) and len(sweep._laid) == 1           # (the one in hand, however long)


def test_a_worker_keeps_fewer(monkeypatch):
    monkeypatch.setattr(sweep, "LAID_KEPT_WORKER", LONG)
    _curve("open"), _curve("closed")
    assert len(sweep._laid) == 2
    sweep._laid.clear()
    monkeypatch.setattr(workers, "_a_worker", True)
    _curve("open"), _curve("closed")
    assert len(sweep._laid) == 1


def test_other_numbers_are_other_points():
    a, b = _curve("open"), _curve("open", LONG + 1)
    c = _curve("open")
    c.spl.c[7, 0] = np.nextafter(c.spl.c[7, 0], np.inf)
    names = {x._points()[2] for x in (a, b)}
    assert len(names) == 2
    c._lay(0.0, 1.0, LONG)
    assert c.laid_name.tobytes() != a.laid_name.tobytes()
    assert _surface(a).laid_name.tobytes() != sweep.SweptSurface(AXIS, a, (0.0, 1.0), (0.0, 1.0), 0.01).laid_name.tobytes()


def test_a_curve_of_another_kind_holds_its_points():
    class Other(sweep.ProfileCurve):
        pass
    c = _curve("open")
    o = Other.__new__(Other)
    o.tol, o.closed, o.dim, o.spl, o.tangent_ends = c.tol, False, 2, c.spl, True
    o._lay(0.0, 1.0, LONG)
    assert "S" in vars(o) and "SS" in vars(_surface(o))


def test_what_cannot_be_laid_is_refused_at_once():
    c = _curve("open")
    c.spl.c[7, 0] = np.nan
    with pytest.raises(ValueError):
        c._lay(0.0, 1.0, LONG)


def test_a_field_it_has_not_is_an_attribute_error():
    c = _curve("open")
    assert not hasattr(c, "lim") and not hasattr(_surface(c), "S")
