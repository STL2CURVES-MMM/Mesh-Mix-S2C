"""mmm/fewsides.py: an octagon and a cylinder drawn in eight sides are the same triangles, and the engine makes them a cylinder. The user is told where a round stands that the file draws in
eight flat sides or fewer, once those sides stand further off it than the fit check lets any face stray. Small true holes of few sides, and fine parts, are passed over in silence."""
import io
import json
import os
import re
import struct
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from mms2c import merged  # noqa: E402
from mmm import fewsides  # noqa: E402
from mmm.pipeline import Options  # noqa: E402
from mmm.report import Reporter  # noqa: E402

ASKS = "flat sides in this file"


def _plate(n, top=None, hole=None):
    """A round plate of r 12 and n sides; top: (sides, r below, r above) of a stub on it; hole: (sides, r) of a hole beside it."""
    import manifold3d

    m = manifold3d.Manifold.cylinder(4, 12.0, 12.0, n)
    if top:
        m = m + manifold3d.Manifold.cylinder(6, top[1], top[2], top[0]).translate([0, 0, 4])
    if hole:
        m = m - manifold3d.Manifold.cylinder(8, hole[1], hole[1], hole[0]).translate([8, 0, -2])
    m = m.to_mesh()
    return np.asarray(m.vert_properties)[:, :3].astype("<f4")[np.asarray(m.tri_verts)]


def _told(T, tmp_path, **options):
    """(the sentences the user reads about flat sides in the finished shape, the result, the radii of its cylinders and the kinds of its faces)"""
    said = []

    class Rec(Reporter):
        def __init__(self):
            super().__init__(quiet=True)

        def warn(self, message):
            said.append(str(message))

        def log(self, message):
            assert ASKS not in str(message), "it is a warning: in the log alone nobody sees it"

    with open(tmp_path / "o.stl", "wb") as f:
        f.write(b"\0" * 80 + struct.pack("<I", len(T)))
        for t in T:
            f.write(struct.pack("<3f", 0, 0, 0) + t.tobytes() + b"\0\0")
    res = merged.convert_file(str(tmp_path / "o.stl"), str(tmp_path / "o.step"), report=Rec(), preset="cad", base=Options(**options) if options else None)
    return [s for s in said if ASKS in s], res, _rounds(tmp_path / "o.step")


def _rounds(path):
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Cone, GeomAbs_Cylinder
    from OCP.STEPControl import STEPControl_Reader
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    r = STEPControl_Reader()
    r.ReadFile(str(path))
    r.TransferRoots()
    x, out = TopExp_Explorer(r.OneShape(), TopAbs_FACE), []
    while x.More():
        s = BRepAdaptor_Surface(TopoDS.Face(x.Current()))
        x.Next()
        if s.GetType() == GeomAbs_Cylinder:
            out.append(round(s.Cylinder().Radius(), 2))
        elif s.GetType() == GeomAbs_Cone:
            out.append("cone")
    return out


@pytest.mark.parametrize("n", [15, 16, 17, 18, 20, 24])
def test_an_octagon_made_round_is_named(tmp_path, n):
    """Said where the octagon became a cylinder, and only there: beside some plates its sides stay apart, and then there is nothing to ask."""
    said, res, rounds = _told(_plate(n, top=(8, 6.0, 6.0)), tmp_path)
    assert len(said) == (6.0 in rounds), (said, rounds)
    if said:
        assert "only 8 flat sides" in said[0] and "0.46 mm off" in said[0] and ("(0.0, 0.0, 4.0)" in said[0] or "(0.0, 0.0, 10.0)" in said[0])
    if n in (16, 18, 24):
        assert said


def test_a_body_far_away_silences_nothing(tmp_path):
    """Each body is asked at its own tolerance. By the whole file's, the octagon's sides beside a cube 200 away would be no further off than a face may stray."""
    import manifold3d

    c = manifold3d.Manifold.cube([5.0, 5.0, 5.0]).translate([200.0, 0, 0]).to_mesh()
    cube = np.asarray(c.vert_properties)[:, :3].astype("<f4")[np.asarray(c.tri_verts)]
    said, res, rounds = _told(np.concatenate([_plate(24, top=(8, 6.0, 6.0)), cube]), tmp_path)
    assert res["solids"] == 2 and 6.0 in rounds and len(said) == 1 and "0.46 mm off" in said[0], (said, rounds)


@pytest.mark.parametrize("unit, size, place, off", [("m", 1e-3, r"\(0\.0000, 0\.0000, 0\.0(040|100)\)", "0.00046 m off"), ("in", 1 / 25.4, r"\(0\.000, 0\.000, 0\.(157|394)\)", "0.018 in off")])
def test_the_place_is_as_near_in_any_unit(tmp_path, unit, size, place, off):
    """A tenth of a millimeter, in meters and inches too: at one decimal every place within 50 mm of a part in meters read (0.0, 0.0, 0.0)."""
    said, res, rounds = _told(_plate(24, top=(8, 6.0, 6.0)) * np.float32(size), tmp_path, unit=unit)
    assert len(said) == 1 and re.search(place, said[0]) and off in said[0], (said, rounds)


def test_a_warning_moves_no_verdict_and_no_exit_code(tmp_path, monkeypatch):
    """The same part with the look switched off: the same file, the same result but for its times, the same exit code."""
    T = _plate(24, top=(8, 6.0, 6.0))
    said, res, _ = _told(T, tmp_path)
    file = (tmp_path / "o.step").read_bytes()
    monkeypatch.setattr(fewsides, "rounds", lambda *a: [])
    none, was, _ = _told(T, tmp_path)
    assert said and not none and merged.exit_code(res) == merged.exit_code(was) == merged.EXIT_DONE
    for k in ("valid", "sound", "check_ok", "checks", "faces", "edges", "volume", "fidelity"):
        assert res[k] == was[k], k
    strip = lambda b: re.sub(rb"FILE_NAME\s*\(.*?\)\s*;", b"", b, count=1, flags=re.S)
    assert strip(file) == strip((tmp_path / "o.step").read_bytes())


def _three_parts(path):
    from mmm.meshio import Shell, write_3mf

    parts = []
    for name, T, x in (("one", _plate(24, top=(8, 6.0, 6.0)), 0.0), ("round", _plate(48), 40.0), ("two", _plate(24, top=(8, 6.0, 6.0)), 80.0)):
        V, F = np.unique((T + np.float32([x, 0, 0])).reshape(-1, 3), axis=0, return_inverse=True)
        parts.append((name, [[Shell(V.astype(float), F.reshape(-1, 3).astype(np.int64))]]))
    write_3mf(path, parts)


def _warnings(stream):
    """The warnings as the app reads them, from the events: a split project's parts are converted in processes of their own."""
    return [e["message"] for e in map(json.loads, stream.getvalue().splitlines()) if ASKS in e.get("message", "") and e["event"] == "warning"]


def test_a_split_project_is_warned_once_for_each_file_it_saves(tmp_path):
    """Three parts, two with an octagon made round: each saved file's own warning, which names its part, and none for the third."""
    _three_parts(str(tmp_path / "three.3mf"))
    stream = io.StringIO()
    res = merged.convert_file(str(tmp_path / "three.3mf"), str(tmp_path / "three.step"), report=Reporter(json_mode=True, stream=stream), preset="cad", base=Options(split=True))
    said = _warnings(stream)
    assert [6.0 in _rounds(f) for f in res["outputs"]] == [True, False, True]
    assert len(res["outputs"]) == 3 and len(said) == 2, said
    assert said[0].startswith("A round near (0.0, 0.0, ") and " of “one” has" in said[0] and said[1].startswith("A round near (80.0, 0.0, ") and " of “two” has" in said[1]
    assert merged.exit_code(res) == merged.EXIT_DONE


def test_the_engines_own_split_says_it_once_for_all_parts(tmp_path, monkeypatch):
    """pipeline.convert splitting by itself, in one process: one warning after the last part. What the look finds is given, as this way makes no octagon round."""
    from mmm import pipeline

    _three_parts(str(tmp_path / "three.3mf"))
    asked = []

    def found(shapes, bodies):
        (V, tol), = bodies
        asked.append((len(shapes), round(float(V[:, 0].mean())), tol))
        return [] if 30 < V[:, 0].mean() < 50 else [(8, 0.4 + V[:, 0].mean() / 1000, V.mean(0), 0)]
    monkeypatch.setattr(fewsides, "rounds", found)
    stream = io.StringIO()
    res = pipeline.convert(str(tmp_path / "three.3mf"), str(tmp_path / "three.step"), Options(split=True, preset="cad"), Reporter(json_mode=True, stream=stream))
    said = _warnings(stream)
    assert len(res["outputs"]) == 3 and [(n, x) for n, x, _ in asked] == [(1, 0), (1, 40), (1, 80)] and max(t for _, _, t in asked) < 0.03
    assert len(said) == 1 and said[0].startswith("2 rounds have only 8 flat sides") and "the most near (80.0, " in said[0] and "of “two”" in said[0], said


def test_a_tapered_octagon_made_a_cone_is_named(tmp_path):
    said, res, rounds = _told(_plate(24, top=(8, 6.0, 4.5)), tmp_path)
    assert len(said) == ("cone" in rounds) == 1 and "only 8 flat sides" in said[0], (said, rounds)


@pytest.mark.parametrize("n, more, kept", [(48, {"top": (48, 6.0, 6.0)}, 6.0), (24, {"top": (12, 6.0, 6.0)}, 6.0), (48, {"hole": (8, 1.2)}, 1.2)])
def test_silent_on_fine_rounds_and_small_true_holes(tmp_path, n, more, kept):
    """Twelve sides have the sentence of their own (kinds._said_coarse); eight sides of a hole of r 1.2 stand 0.09 off, less than any face may stray."""
    said, res, rounds = _told(_plate(n, **more), tmp_path)
    assert not said and kept in rounds and res["check_ok"], (said, rounds)


@pytest.mark.parametrize("bodies, drawn", [(1, 1), (40, 3)])
def test_each_rim_is_looked_for_once_however_many_bodies(monkeypatch, bodies, drawn):
    """Forty posts saved as one shape, three of them drawn in eight sides: two looks a post, not two for each of the forty bodies, and each find is its own body's."""
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
    from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt

    from mmm.brep import make_compound

    shapes, asked, looks, look = [], [], [], fewsides._look
    for k in range(bodies):
        n, x = 8 if k < drawn else 48, 30.0 * k
        t = 2 * np.pi * np.arange(n) / n
        ring = np.stack([x + 6 * np.cos(t), 6 * np.sin(t), 0 * t], axis=1)
        asked.append((np.concatenate([ring, ring + [0, 0, 5.0]]), 0.01 * (1 + k % 3)))
        shapes.append(BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x, 0, 0), gp_Dir(0, 0, 1)), 6.0, 5.0).Shape())
    monkeypatch.setattr(fewsides, "_look", lambda *a: looks.append(1) or look(*a))
    got = fewsides.rounds([make_compound(shapes)] if bodies > 1 else shapes, asked)
    assert len(looks) == 2 * bodies
    assert sorted(k for _, _, _, k in got) == list(range(drawn)) and all(n == 8 and abs(off - 0.4567) < 1e-3 and abs(at[0] - 30.0 * k) < 1e-6 for n, off, at, k in got)


def test_a_failing_look_stops_nothing(tmp_path, monkeypatch):
    def fails(*a):
        raise RuntimeError("can't be read")
    monkeypatch.setattr(fewsides, "rounds", fails)
    said, res, rounds = _told(_plate(24, top=(8, 6.0, 6.0)), tmp_path)
    assert not said and res["sound"]


def test_the_words():
    at = np.array([-0.0, 3.04, 4.0])
    assert fewsides.sentence([], "mm") is None
    one = fewsides.sentence([(8, 0.4567, at, 0.0152, None)], "mm")
    assert one.startswith("A round near (0.0, 3.0, 4.0) has only 8 flat sides in this file. We made it a true round, and the sides stand up to 0.46 mm off it.")
    two = fewsides.sentence([(8, 0.4567, at, 0.0152, "lid"), (6, 0.2, at + 1, 0.0152, None)], "in")
    assert two.startswith("2 rounds have only 6 to 8 flat sides in this file.") and "up to 0.46 in off, the most near (0.0, 3.0, 4.0) of “lid”." in two
    assert "near (0, 3, 4) has" in fewsides.sentence([(8, 20.0, at, 0.5, None)], "mm") and "near (0.0000, 3.0400, 4.0000) has" in fewsides.sentence([(8, 0.0005, at, 1.5e-5, None)], "m")
    for s in (one, two):
        assert s.endswith("finished model.") and "can't tell us" in s
