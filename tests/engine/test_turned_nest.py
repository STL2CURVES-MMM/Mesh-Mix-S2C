"""sweep.TURNED_NEST (12-23): the turned profile's fit (sweep._fit_turned_about) stops adding knots one pole past MAX_POLES. A
fit with more poles was always refused, but only after it had run to its end, and scipy adds knots one at a time with a
fit for each: on one part 8,859 rows that were no curve cost 77 minutes without ending. The stop must change no result:
a fit that ends within MAX_POLES poles is the same spline, and one that needs more is refused as before.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import mms2c  # noqa: E402,F401  (first: the engine's own BLAS kernel)
import numpy as np  # noqa: E402
import scipy.interpolate  # noqa: E402
from mmm import sweep  # noqa: E402

LIM = 1e-4      # the file's limit the profile is held to
TOL = 0.02      # the segmenter's tolerance


def _turned(r, z, turns=16):
    """Corners of a surface of revolution about z through the origin: each profile point (r, z) at `turns` angles."""
    ang = np.linspace(0.0, 2 * np.pi, turns, endpoint=False)
    return np.c_[(r[:, None] * np.cos(ang)).ravel(), (r[:, None] * np.sin(ang)).ravel(), np.repeat(z, turns)]


def _fit(X, nest):
    # (the fit over the corners alone, which the stop is about: DESIGN_TURNED_PROFILE, standing on since 12-24, reads the
    # profile along the triangles instead and refuses a face handed over without them)
    old = sweep.TURNED_NEST, sweep.TURNED_PROFILE
    sweep.TURNED_NEST, sweep.TURNED_PROFILE = nest, False
    try:
        return sweep._fit_turned_about(sweep.Motion("revolution", [0, 0, 0], [0, 0, 1]), X, TOL, LIM, 0.05)
    finally:
        sweep.TURNED_NEST, sweep.TURNED_PROFILE = old


def _spline(curve):
    """The fitted spline's knots and poles, open (a BSpline) or closed (a tck)."""
    if getattr(curve, "closed", False):
        t, c, _ = curve.tck
        return np.asarray(t), np.asarray(c)
    return np.asarray(curve.spl.t), np.asarray(curve.spl.c)


def test_the_stop_is_one_pole_past_the_most():
    # a cubic has 4 more knots than poles: stopped at MAX_POLES + 5 knots the fit has MAX_POLES + 1 poles and is refused
    assert sweep.TURNED_NEST == sweep.MAX_POLES + 5


def test_an_open_profile_within_the_poles_is_the_same_spline():
    z = np.linspace(0.0, 20.0, 240)
    r = 10.0 + 1.5 * np.sin(z / 3.0) + 0.02 * z ** 2
    X = _turned(r, z)
    a, wa, why_a = _fit(X, sweep.TURNED_NEST)
    b, wb, why_b = _fit(X, None)
    assert why_a == why_b == "taken"
    assert wa == wb
    (ta, ca), (tb, cb) = _spline(a.curve), _spline(b.curve)
    assert np.array_equal(ta, tb) and np.array_equal(ca, cb)
    assert len(ta) - 4 <= sweep.MAX_POLES


def test_a_closed_profile_within_the_poles_is_the_same_spline():
    a_ = np.linspace(0.0, 2 * np.pi, 200, endpoint=False)
    r, z = 10.0 + 2.0 * np.cos(a_), 1.2 * np.sin(a_)
    X = _turned(r, z)
    a, wa, why_a = _fit(X, sweep.TURNED_NEST)
    b, wb, why_b = _fit(X, None)
    assert why_a == why_b == "taken"          # (the closed branch: a loop of 200 rows, 36 knots)
    assert wa == wb
    assert a.curve.closed
    (ta, ca), (tb, cb) = _spline(a.curve), _spline(b.curve)
    assert np.array_equal(ta, tb) and all(np.array_equal(x, y) for x, y in zip(ca, cb))


def test_rows_that_are_no_curve_are_refused_the_same_way_and_the_knots_stop(monkeypatch):
    # rows along a straight profile, scattered several limits to either side: no curve of MAX_POLES poles holds them
    rng = np.random.default_rng(7)
    n = 640
    r = np.linspace(10.0, 30.0, n)
    z = 5.0 + rng.uniform(-6 * LIM, 6 * LIM, n)
    X = _turned(r, z, turns=4)
    seen = []
    real = scipy.interpolate.make_splprep

    def watched(*args, **kw):
        out = real(*args, **kw)
        if kw.get("s", 0) > 0:
            seen.append(len(out[0].t))
        return out

    monkeypatch.setattr(scipy.interpolate, "make_splprep", watched)
    a, wa, why_a = _fit(X, sweep.TURNED_NEST)
    capped = list(seen)
    del seen[:]
    b, wb, why_b = _fit(X, None)
    assert a is None and b is None
    assert why_a == why_b == "past the limit"
    assert wa == wb
    assert capped and max(capped) <= sweep.TURNED_NEST          # the stop held
    assert max(seen) > sweep.TURNED_NEST                        # and without it the same rows ran on past it
