"""threadplace: a thread built from its numbers is closed, sound also when read back, has the volume the numbers state, and its crest and
root are true cylinders (cones). Known answers: the numbers themselves."""
import math

import numpy as np
import pytest

import mms2c  # noqa: F401  (before numpy's threads are set up elsewhere)
from mms2c import threadplace as tp
from mmm import stepio
from mms2c.threadplace import CantPlace, Thread, exact_volume, flanks, iso, pipe, place, radius

from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
from OCP.gp import gp_Pnt

BOTTLE = flanks(3, 14, 13, 20, 45, 0.8)
CASES = {
    "square ends": Thread(1.25, iso(8, 1.25), 0, 10),
    "chamfers, left": Thread(1.25, iso(8, 1.25), 0, 10, hand=-1, end0=("cone", 3.2, 1.0), end1=("cone", 3.5, 0.5)),
    "sharp crest": Thread(1.25, flanks(1.25, 4, 3.3, 30, 30, 0), 0, 8),
    "square thread": Thread(3, flanks(3, 8, 6.5, 0, 0, 1.5), 0, 14, end1=("cone", 6.3, 1.0)),
    "3 starts": Thread(9, flanks(3, 8, 6.25, 15, 15, 1.1), 0, 20, starts=3),
    "pipe": Thread(1.337, pipe(13.157, 1.337), 0, 8, end1=("cone", 5.6, 1.0)),
    "tapered": Thread(1.8, flanks(1.8, 10, 8.65, 30, 30, 0.2), 0, 12, taper=1 / 32, end1=("cone", 8.4, 1.0)),
    "runs out": Thread(1.5, iso(10, 1.5), 0, 18, end1=("out", 6, 0.5, "crest")),
    "tapered, left, runs out": Thread(1.8, flanks(1.8, 10, 8.65, 30, 30, 0.2), 0, 14, hand=-1, taper=1 / 32, end1=("out", 5, 0.6, "crest")),
    "ridge, 2 starts, fades at both ends": Thread(6, BOTTLE, 0, 18, starts=2, end0=("out", 0.6, 0.4, "root"), end1=("out", 2, 0.4, "root")),
    "ridge with flat ends": Thread(3, BOTTLE, 0, 14, end0=("out", 0.9, 0, "root"), end1=("out", 2.6, 0, "root")),
    "countersunk tool": Thread(1.25, iso(8, 1.25), 0, 10, end0=("cone", 4.4, -1.0), end1=("cone", 3.8, -1.0)),
    "cone from just above the root": Thread(4.9128, flanks(4.9128 / 3, 5.1374, 4.31857, 8.9, 20.6, 0), 0, 20, starts=3, taper=1 / 32, end0=("cone", 4.3232, 0.7115)),
}


def kinds(shape):
    out, e = [], TopExp_Explorer(shape, TopAbs_FACE)
    while e.More():
        out.append(str(BRepAdaptor_Surface(TopoDS.Face(e.Current())).GetType()).rsplit("_", 1)[-1])
        e.Next()
    return out


@pytest.mark.parametrize("name", CASES)
def test_sound_and_of_the_stated_volume(name, tmp_path):
    solid, said = place(CASES[name])
    assert said["valid"] and abs(said["volume"] / said["exact"] - 1) < 1e-4
    assert said["off"] < 1e-6                                                   # borders lie on their faces
    stepio.write_step(solid, str(tmp_path / "t.step"))
    back = stepio.read_step(str(tmp_path / "t.step"))
    assert BRepCheck_Analyzer(back).IsValid() and stepio.count(back, TopAbs_SOLID) == 1 and stepio.count(back, TopAbs_FACE) == said["faces"]
    assert abs(stepio.volume(back) / said["exact"] - 1) < 1e-4


def test_one_face_a_flank_and_start():
    for t, flank, bed in ((CASES["square ends"], 2, "Cylinder"), (CASES["3 starts"], 6, "Cylinder"), (CASES["tapered"], 2, "Cone")):
        k = kinds(place(t)[0])
        assert k.count("BSplineSurface") == flank and set(k) <= {"BSplineSurface", "Plane", "Cone", bed}


def test_noise_in_the_radii_leaves_the_cylinders():
    t = Thread(1.25, [(z, r + 2e-8 * i) for i, (z, r) in enumerate(iso(8, 1.25))], 0, 10)
    assert kinds(place(t)[0]).count("BSplineSurface") == 2


def test_it_stands_where_the_numbers_say():
    t = Thread(1.25, iso(8, 1.25), 0, 10, hand=-1, origin=(5, -3, 2), axis=(0, 1, 0), xdir=(0, 0, 1))
    solid, said = place(t)
    from OCP.BRepClass3d import BRepClass3d_SolidClassifier
    from OCP.TopAbs import TopAbs_IN, TopAbs_OUT
    x, y, d = np.array([0, 0, 1.0]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0])   # (y = axis x xdir)
    for a, z in ((0.3, 2.0), (2.5, 4.4), (4.0, 7.7), (5.9, 5.1)):
        r = float(radius(t, a, z))
        for dr, want in ((-1e-3, TopAbs_IN), (1e-3, TopAbs_OUT)):
            p = np.array([5, -3, 2]) + z * d + (r + dr) * (math.cos(a) * x + math.sin(a) * y)
            assert BRepClass3d_SolidClassifier(solid, gp_Pnt(*p.tolist()), 1e-7).State() == want


def test_it_cuts_a_nut():
    t = Thread(1.25, iso(8, 1.25), -2, 8)
    nut = BRepAlgoAPI_Cut(BRepPrimAPI_MakeBox(gp_Pnt(-8, -8, 0), gp_Pnt(8, 8, 6)).Shape(), place(t)[0]).Shape()
    assert BRepCheck_Analyzer(nut).IsValid()
    assert stepio.volume(nut) == pytest.approx(16 * 16 * 6 - exact_volume(Thread(1.25, iso(8, 1.25), 0, 6)), rel=1e-6)


@pytest.mark.parametrize("t, why", [
    (Thread(1.25, iso(8, 3), 0, 10), "fit"),
    (Thread(1.5, iso(10, 1.5), 0, 0.3), "short"),
    (Thread(1.337, pipe(13.157, 1.337), 0, 12, end1=("out", 5, 0.5, "crest")), "flat"),
    (Thread(3, [(0, 5), (1, 6), (0.5, 7), (2, 5)], 0, 12), "undercut"),
])
def test_numbers_that_make_no_thread_are_refused(t, why):
    with pytest.raises(CantPlace, match=why):
        place(t)


def test_a_wrong_solid_is_not_handed_out(monkeypatch):
    monkeypatch.setattr(tp, "exact_volume", lambda t: 1.0)
    with pytest.raises(CantPlace, match="isn't the one"):
        place(CASES["square ends"])
