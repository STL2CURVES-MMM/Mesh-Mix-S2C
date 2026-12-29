# test_units_screen.py: new 2026-12-26 (DESIGN_UNITS_SCREEN, off by default).
"""The units reading from sizes alone (identify/units.py): plates with holes drawn here in one system and written in another
unit. Two answers, kept apart: the unit written and the system designed in. Never a committed mesh."""
import os
import struct
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import mms2c  # noqa: E402,F401  (first, before numpy's kernels)
from mms2c import booking, route  # noqa: E402
from mms2c.identify import units, verdict  # noqa: E402

IN = 25.4
METRIC = ((80.0, 50.0, 6.0), ((-25.0, 10.0, 5.0), (20.0, -8.0, 8.0), (5.0, 12.0, 12.0)))          # sides; holes (x, y, diameter), mm
INCH = ((3.25, 2.0, 0.375), ((-1.0, 0.5, 0.25), (0.875, -0.375, 0.5), (0.25, 0.5, 0.3125)))       # the same in inches


def _loop(x, y, d, n=48):
    a = np.arange(n) * 2 * np.pi / n
    return np.c_[x + d / 2 * np.cos(a), y + d / 2 * np.sin(a)]


def _plate(sides, holes, k):
    """A plate with round holes through it, its triangles times k. The top and the bottom are cut by OpenCascade's mesher."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
    from OCP.BRep import BRep_Tool
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS
    from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
    from mmm import meshguard
    a, b, h = (s * k for s in sides)
    s = BRepPrimAPI_MakeBox(gp_Pnt(-a / 2, -b / 2, 0), gp_Pnt(a / 2, b / 2, h)).Shape()
    for x, y, d in holes:
        c = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x * k, y * k, -h), gp_Dir(0, 0, 1)), d * k / 2, 3 * h).Shape()
        s = BRepAlgoAPI_Cut(s, c).Shape()
    meshguard.mesh(s, 1e-4 * a, False, 0.2, False)
    out, e = [], TopExp_Explorer(s, TopAbs_FACE)
    while e.More():
        f, loc = TopoDS.Face(e.Current()), TopLoc_Location()
        t = BRep_Tool.Triangulation_s(f, loc)
        P = np.array([[t.Node(i).X(), t.Node(i).Y(), t.Node(i).Z()] for i in range(1, t.NbNodes() + 1)])
        F = np.array([t.Triangle(i).Get() for i in range(1, t.NbTriangles() + 1)]) - 1
        out.append(P[F[:, ::-1] if f.Orientation() == TopAbs_REVERSED else F])
        e.Next()
    return np.float32(np.concatenate(out))


def _step(T):
    return float(np.spacing(np.float32(np.abs(T).max())))


def _read(T):
    return units.read(T, _step(T))


# the file's unit, the design's system, the plate, and what turns its numbers into the file's
CASES = [("mm", "mm", METRIC, 1.0), ("mm", "in", INCH, IN), ("in", "in", INCH, 1.0), ("in", "mm", METRIC, 1 / IN),
         ("m", "mm", METRIC, 1e-3), ("m", "in", INCH, IN / 1e3)]


@pytest.mark.parametrize("written,system,plate,k", CASES)
def test_the_unit_and_the_system_are_read_apart(written, system, plate, k):
    a = _read(_plate(*plate, k))
    assert (a["written"], a["system"]) == (written, system) and not a["other_sizes"], a
    assert units.words(a) == f"written in {units.NAMES[written]}, designed in {units.NAMES[system]}"


def test_where_the_part_stands_and_how_it_is_turned_do_not_matter():
    T = _plate(*METRIC, 1.0).astype(float)
    c, s = np.cos(0.53), np.sin(0.53)
    R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, s, -c], [0, c, s]])
    a = _read(np.float32(T @ R + [31.7, -12.3, 88.1]))
    assert (a["written"], a["system"]) == ("mm", "mm"), a


def test_a_quarter_inch_hole_in_a_metric_plate_is_the_other_systems():
    """6.35 mm is round in both systems (a step of 0.05 mm, a quarter of an inch): it used to be dropped for that."""
    sides, holes = METRIC
    a = _read(_plate(sides, holes + ((-10.0, -12.0, 6.35),), 1.0))
    assert (a["written"], a["system"]) == ("mm", "mm") and np.allclose(a["other_sizes"], [6.35], atol=1e-3), a
    assert units.words(a).endswith(", bridged")


def test_a_part_with_nothing_round_is_undecided_and_names_no_size():
    a = _read(_plate(METRIC[0], METRIC[1], 1.0372913))
    assert a["system"] is None and not a["other_sizes"], a
    rng = np.random.default_rng(3)
    b = units.judge([(float(v), 1e-5) for v in np.sort(rng.uniform(3, 70, 12))], 70.0)
    assert b["system"] is None and not b["other_sizes"], b


def test_nothing_to_read_is_no_answer():
    assert units.read(np.zeros((0, 3, 3)), 1e-6) is None and units.read(np.zeros((4, 3, 3)), 1e-6) is None
    a = units.judge([], 60.0)
    assert a["written"] is None and a["system"] is None and units.words(a) is None
    assert verdict._screen_field(np.zeros((0, 3, 3)), {"data": None})["value"] == verdict.UNDECIDED


def test_the_time_is_bounded_by_the_largest_triangles(monkeypatch):
    """Past TOP triangles only the largest are looked at: the plate's own answer stands among many small ones."""
    T = _plate(*METRIC, 1.0)
    monkeypatch.setattr(units, "TOP", len(T))
    small = np.float32(np.random.default_rng(5).normal(0, 1e-3, (4 * len(T), 3, 3)) + [0, 0, 3])
    a = _read(np.concatenate([small, T]))
    assert (a["written"], a["system"]) == ("mm", "mm"), a


def _write(path, T):
    with open(path, "wb") as f:
        f.write(b"\0" * 80 + struct.pack("<I", len(T)))
        rec = np.zeros(len(T), np.dtype([("n", "<f4", (3,)), ("v", "<f4", (3, 3)), ("a", "<u2")]))
        rec["v"] = T
        f.write(rec.tobytes())
    return path


def test_the_reader_and_the_case_give_it_with_the_switch_only(tmp_path, monkeypatch):
    p = _write(tmp_path / "plate.stl", _plate(*INCH, IN))
    monkeypatch.setattr(units, "SCREEN", False)
    assert "written in" not in verdict.Reader(str(p)).field("units")["value"]        # (the design grid's words, as before)
    monkeypatch.setattr(units, "SCREEN", True)
    r = verdict.Reader(str(p))
    f = r.field("units")
    assert f["value"] == "written in millimetres, designed in inches" and "grid" not in r.times and not r.fails
    c = booking.file_case(str(p), None)
    assert c.reading("units").value == route.NOT_READ                               # (nobody asked: nothing is read)
    assert c.reading("units", ask=True).value == f["value"]


def _answer(written, system, other=(), margin=9.0):
    return {"written": written, "system": system, "margin_written": margin if written else 1.0,
            "margin_system": margin if system else 1.0, "other_sizes": list(other), "sizes": 5}


def test_a_files_objects_are_joined_word_by_word():
    j = units.joined
    a = j([_answer("mm", "in"), _answer("mm", "in", [9.65], 6.0), _answer(None, None)])
    assert units.words(a) == "written in millimetres, designed in inches, bridged"      # (one object's foreign size flags the file)
    assert a["margin_written"] == 6.0 and a["other_sizes"] == [9.65] and a["sizes"] == 15
    a = j([_answer("mm", "in", [9.65]), _answer("mm", "mm")])
    assert units.words(a) == "written in millimetres, system undecided" and a["margin_system"] == 0.0 and not a["other_sizes"]
    assert units.words(j([_answer(None, None)] * 2)) is None


def _threemf(path, *objects):
    """A 3MF holding each (triangles) as an object of its own."""
    import zipfile
    res = ""
    for i, T in enumerate(objects, 1):
        V, F = np.unique(T.reshape(-1, 3), axis=0, return_inverse=True)
        res += (f'<object id="{i}" type="model"><mesh><vertices>' + "".join(f'<vertex x="{x:.9g}" y="{y:.9g}" z="{z:.9g}"/>' for x, y, z in V)
                + "</vertices><triangles>" + "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in F.reshape(-1, 3))
                + "</triangles></mesh></object>")
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("3D/3dmodel.model", '<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" '
                   'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources>' + res + "</resources><build>"
                   + "".join(f'<item objectid="{i}"/>' for i in range(1, len(objects) + 1)) + "</build></model>")
    return str(path)


def test_a_3mf_whose_objects_agree_is_not_undecided_for_one_foreign_size(tmp_path, monkeypatch):
    """Seen on a real file: two objects read alike, a third the same with a size of the other system; the file came out undecided."""
    monkeypatch.setattr(units, "SCREEN", True)
    mixed = (METRIC[0], METRIC[1] + ((-10.0, -12.0, 6.35),))                        # (a quarter-inch hole in a metric plate)
    r = verdict.Reader(_threemf(tmp_path / "two.3mf", _plate(*METRIC, 1.0), _plate(*mixed, 1.0)))
    each = [r._units(i)["value"] for i in range(2)]
    assert each == ["written in millimetres, designed in millimetres", "written in millimetres, designed in millimetres, bridged"], each
    f = r.field("units")
    assert f["value"] == each[1] and f["data"]["system"] == "mm" and not r.fails, f
    r = verdict.Reader(_threemf(tmp_path / "differ.3mf", _plate(*INCH, IN), _plate(*METRIC, 1.0)))
    f = r.field("units")
    assert f["value"] == "written in millimetres, system undecided" and "differ on the system" in f["evidence"], f


def test_the_whole_reading_holds_it_for_the_file_and_its_body(tmp_path, monkeypatch):
    monkeypatch.setattr(units, "SCREEN", True)
    r = verdict.read(str(_write(tmp_path / "plate.stl", _plate(*METRIC, 1.0))))
    want = "written in millimetres, designed in millimetres"
    assert not r["fails"] and r["file"]["units"]["value"] == want and r["bodies"][0]["units"]["value"] == want


def test_the_switch_is_off_unless_it_is_set():
    assert "DESIGN_UNITS_SCREEN" not in mms2c.STANDING
    assert units.SCREEN == (os.environ.get("DESIGN_UNITS_SCREEN") == "1")
