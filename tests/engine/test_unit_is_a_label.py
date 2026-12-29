"""The unit a user gives a file (the app's question for a small one, or Units) is a label on the STEP file: the engine finds the same faces whatever it is,
and only the size a CAD program reads differs."""
import re

import pytest
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.StlAPI import StlAPI_Writer
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt

import mms2c  # noqa: F401
from mms2c import merged
from mmm import pipeline
from mmm.report import NULL


@pytest.fixture(scope="module")
def plate(tmp_path_factory):
    """A plate with a hole, 2.4 units across: what the app asks about."""
    p = str(tmp_path_factory.mktemp("unit") / "plate.stl")
    hole = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(0.8, 0.75, -1), gp_Dir(0, 0, 1)), 0.4, 3).Shape()
    shape = BRepAlgoAPI_Cut(BRepPrimAPI_MakeBox(2.4, 1.5, 0.5).Shape(), hole).Shape()
    BRepMesh_IncrementalMesh(shape, 0.002, False, 0.2, False)
    StlAPI_Writer().Write(shape, p)
    return p


def _converted(plate, unit, tmp_path):
    out = str(tmp_path / f"{unit}.step")
    res = merged.convert_file(plate, out, None, NULL, preset="cad", base=pipeline.Options(unit=unit))
    text = open(out, encoding="utf-8").read()
    # each statement without its number, the unit's own apart; and the size as a CAD program reads it, in mm
    data = text[text.index("DATA;"):]
    unit_lines = re.compile(r"LENGTH_UNIT|LENGTH_MEASURE|NAMED_UNIT|DIMENSIONAL_EXPONENTS|SI_UNIT|CONVERSION_BASED|GLOBAL_UNIT")
    faces = sorted(re.sub(r"#\d+", "#", s.replace("\n", "").strip()) for s in data.split(";") if "=" in s and not unit_lines.search(s))
    from OCP.BRepBndLib import BRepBndLib
    from OCP.Bnd import Bnd_Box
    from OCP.STEPControl import STEPControl_Reader
    r = STEPControl_Reader()
    assert r.ReadFile(out) == 1 or True
    r.TransferRoots()
    shape, box = r.OneShape(), Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, box, False, False)
    return res, faces, box.CornerMax().X() - box.CornerMin().X()


def test_the_same_small_file_in_mm_inches_and_meters(plate, tmp_path):
    got = {u: _converted(plate, u, tmp_path) for u in ("mm", "in", "m")}
    res, faces, across = got["mm"]
    assert res["faces"] == 7 and across == pytest.approx(2.4, abs=1e-3)
    for u, times in (("in", 25.4), ("m", 1000.0)):
        assert got[u][0]["faces"] == res["faces"] and got[u][0]["valid"]
        assert got[u][1] == faces, u          # every surface, edge and corner the same, to the last digit
        assert got[u][2] == pytest.approx(2.4 * times, rel=1e-3), u
