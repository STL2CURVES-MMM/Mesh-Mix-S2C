"""The origin reading after the features (identify/fitted.py, booking.fitted): corners on the engine's exact fits to the
file's rounding rule "remeshed" out; corners off them say nothing; the record keeps the booking-time origin beside it. The
shapes are made here; no mesh is stored."""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from mms2c import booking, route as R  # noqa: E402
from mms2c.identify import fitted as FT  # noqa: E402


class _Cylinder:
    """An exact cylinder about z: signed distance from its surface."""
    kind = "cylinder"

    def __init__(self, r):
        self.r = r

    def signed(self, p):
        p = np.atleast_2d(p)
        return np.hypot(p[:, 0], p[:, 1]) - self.r


def _rim(r, sides, rows, h=20.0, off=0.0, seed=0):
    """Corners of a coarse exported cylinder, float32 like a binary STL; off: a remesher's displacement (file units)."""
    t = 2 * np.pi * np.arange(sides) / sides
    P = np.array([(r * np.cos(a), r * np.sin(a), z) for z in np.linspace(0, h, rows) for a in t])
    if off:
        P[:, :2] *= (1 + np.random.default_rng(seed).uniform(-off, off, len(P)) / r)[:, None]
    return P.astype(np.float32).astype(float)


def test_corners_on_their_fit_rule_remeshed_out():
    V = _rim(10.0, 24, 3)
    r = FT.read(V, [(_Cylinder(10.0), np.arange(len(V)))])
    assert r.value == R.UNDECIDED and r.ruled_out == ("remeshed",) and r.because == ""
    assert r.data["on"] == len(V) and r.data["share"] == 1.0


def test_corners_off_their_fit_say_nothing():
    V = _rim(10.0, 24, 3, off=0.05)
    r = FT.read(V, [(_Cylinder(10.0), np.arange(len(V)))])
    assert r.value == R.UNDECIDED and r.ruled_out == () and r.because == ""
    assert not r.rules_out("remeshed") and not r.rules_out("primary")


def test_a_minority_of_held_corners_rules_nothing_out():
    on, off = _rim(10.0, 24, 2), _rim(20.0, 24, 4, off=0.1, seed=1)
    V = np.vstack([on, off])
    groups = [(_Cylinder(10.0), np.arange(len(on))), (_Cylinder(20.0), len(on) + np.arange(len(off)))]
    r = FT.read(V, groups)
    assert r.data["share"] < FT.MAJORITY and r.ruled_out == ()


def test_too_few_corners_is_too_little():
    V = _rim(10.0, 8, 2)
    assert len(V) < FT.MIN_N
    r = FT.read(V, [(_Cylinder(10.0), np.arange(len(V)))])
    assert r.because == R.TOO_LITTLE and r.ruled_out == ()


def test_the_record_keeps_the_booking_origin_and_shows_a_disagreement():
    V = _rim(10.0, 24, 3)
    fit = FT.read(V, [(_Cylinder(10.0), np.arange(len(V)))])
    booked = R.Case("body", "body 1", readings={"origin": R.Reading("remeshed", "the stall test")})
    later = booked.amended("read after the features", fitted=fit)
    e = booking.fitted_entry(later)
    assert e["origin_at_booking"] == "remeshed" and e["against"] is True and e["ruled_out"] == ["remeshed"]
    assert later.reading("origin").value == "remeshed"          # (not overwritten)
    unread = R.Case("body", "body 1").amended("read after the features", fitted=fit)
    assert booking.fitted_entry(unread)["against"] is None
