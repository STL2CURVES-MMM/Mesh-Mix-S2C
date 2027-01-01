"""(2026-12-28; DESIGN_PARTS_MM, standing on): a 3MF states its unit and the reader makes it
mm, so the parts of a split project are saved in mm whatever the Units setting, as the whole plate is. The projects are made here."""
import zipfile

import numpy as np
import pytest

import mms2c  # noqa: F401
from mms2c import merged
from mmm import meshio, pipeline as mpipe, precision, stepio
from mmm.report import Reporter

WORDS = "3MF files carry their own unit, so the STEP file is in millimeters"


@pytest.fixture(params=[True, False], ids=["on", "off"])
def cured(request, monkeypatch):
    monkeypatch.setattr(merged, "PARTS_MM", request.param)
    for name in ("PARTS_AT_ONCE", "PARTS_SMALL_FIRST", "PARTS_FRONTS_FIRST"):
        monkeypatch.setattr(merged, name, False)
    yield request.param
    precision.set_file(None, pin=False)


def _project(path, unit="millimeter", size=1):
    """Two boxes, 40 and 30 long in the file's unit (size: this many times)."""
    F = [(0, 2, 1), (1, 2, 3), (4, 5, 6), (5, 7, 6), (0, 1, 4), (1, 5, 4), (2, 6, 3), (3, 6, 7), (0, 4, 2), (2, 4, 6), (1, 3, 5), (3, 7, 5)]
    held = "".join(f'<object id="{k}" type="model" name="box {k}"><mesh><vertices>'
                   + "".join(f'<vertex x="{x * long * size}" y="{y * 20 * size}" z="{z * 10 * size}"/>' for z in (0, 1) for y in (0, 1) for x in (0, 1)) + "</vertices><triangles>"
                   + "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % t for t in F) + "</triangles></mesh></object>" for k, long in ((1, 40), (2, 30)))
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("3D/3dmodel.model", f'<model unit="{unit}" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources>{held}</resources><build>'
                   f'<item objectid="1"/><item objectid="2" transform="1 0 0 0 1 0 0 0 1 {100 * size} 0 0"/></build></model>')
    return str(path)


class Heard(Reporter):
    def __init__(self):
        super().__init__(quiet=True)
        self.said = []

    def log(self, message):
        self.said.append(message)

    warn = log


@pytest.mark.parametrize("setting", ["in", "cm", "mm"])
@pytest.mark.parametrize("split", [True, False], ids=["split", "whole"])
def test_the_unit_each_step_is_saved_in(tmp_path, monkeypatch, cured, split, setting):
    """The real way in, up to the line that fixes the STEP's unit; nothing is built."""
    seen = []

    def noted(unit):
        seen.append(unit)
        raise mpipe.ConversionError("stopped by the test")

    monkeypatch.setattr(stepio, "set_model_unit", noted)
    rep = Heard()
    with pytest.raises(mpipe.ConversionError):
        merged.convert_file(_project(tmp_path / "p.3mf"), str(tmp_path / "p.step"), None, rep, base=mpipe.Options(unit=setting, split=split))
    assert seen == ([("mm" if cured else setting)] * 2 if split else ["mm"])
    assert rep.said.count(WORDS) == (1 if setting != "mm" and (cured or not split) else 0)


@pytest.mark.parametrize("split", [True, False], ids=["split", "whole"])
@pytest.mark.parametrize("unit, size", [("millimeter", 0.005), ("foot", 1)], ids=["small", "large"])
def test_nobody_is_sent_to_the_units_setting_for_a_3mf(tmp_path, monkeypatch, cured, split, unit, size):
    """It changes nothing there. The size is still told, in the unit it is in."""
    heard = []
    monkeypatch.setattr(merged, "_part_reporter", lambda report, job: heard.append(Heard()) or heard[-1])
    monkeypatch.setattr(stepio, "set_model_unit", lambda u: 1 / 0)
    heard.append(Heard())
    with pytest.raises((mpipe.ConversionError, ZeroDivisionError)):
        merged.convert_file(_project(tmp_path / "p.3mf", unit, size), str(tmp_path / "p.step"), None, heard[0], base=mpipe.Options(unit="in", split=split))
    told = [m for h in heard for m in h.said if "units across" in m or "mm across" in m]
    assert len(told) == (2 if split else 1)
    assert all(("by the unit the 3MF file states" in m) == cured and ("change Units" in m) != cured for m in told)
    monkeypatch.setattr(meshio, "PARTS_MM", cured)          # (the app's mesh check says it too)
    notes = [i["result"] for i in meshio.load_and_prepare(str(tmp_path / "p.3mf"))[1].mesh_check["issues"] if i["code"] == "scale"]
    assert len(notes) == 2 and all(("change Units" in n) != cured for n in notes)


def test_a_file_that_states_no_unit_is_told_as_before(tmp_path, monkeypatch, cured):
    F = np.array([(0, 2, 1), (1, 2, 3), (4, 5, 6), (5, 7, 6), (0, 1, 4), (1, 5, 4), (2, 6, 3), (3, 6, 7), (0, 4, 2), (2, 4, 6), (1, 3, 5), (3, 7, 5)])
    V = 0.3 * np.array([[x, y, z] for z in (0, 1) for y in (0, 1) for x in (0, 1)], float)
    merged._write_stl(str(tmp_path / "p.stl"), V, F)
    monkeypatch.setattr(mpipe, "convert", lambda *a, **k: {})
    rep = Heard()
    merged.convert_file(str(tmp_path / "p.stl"), str(tmp_path / "p.step"), None, rep, base=mpipe.Options(unit="in"))
    assert [m for m in rep.said if "across" in m] == ["The model is 0.52 units across. If it was made in inches or meters, change Units in the settings."]


def test_a_parts_size_is_the_files(tmp_path, monkeypatch, cured):
    """A project in inches, Units on inches too: 40 inches are 1016 mm, not 1016 inches. All else a part is handed is as before."""
    got = []

    def turn(jobs, *a, **k):
        for j in jobs:
            got.append(j)
            yield None, 0.0, ValueError("not converted here")

    monkeypatch.setattr(merged, "_parts_in_turn", turn)
    read = []
    real = merged._part_reading
    monkeypatch.setattr(merged, "_part_reading", lambda r, V, *a, **k: (read.append(np.ptp(V, axis=0)), real(r, V, *a, **k))[1])
    base = mpipe.Options(unit="in", split=True, tolerance=0.02, repair="off", preset="cad", preview=None)
    with pytest.raises(mpipe.ConversionError):
        merged._convert_parts(_project(tmp_path / "p.3mf", "inch"), str(tmp_path / "p.step"), None, None, "auto", base)
    assert np.allclose(read, [[1016, 508, 254], [762, 508, 254]])
    assert [j.sub.unit for j in got] == ["mm" if cured else "in"] * 2 and base.unit == "in"
    assert all((j.sub.tolerance, j.sub.repair, j.sub.preset, j.sub.split) == (0.02, "off", "cad", False) for j in got)
