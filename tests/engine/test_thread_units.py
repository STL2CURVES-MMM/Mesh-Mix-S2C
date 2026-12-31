"""DESIGN_THREAD_PLACED with Units not on mm: a made M8 bolt and nut whose numbers are in millimetres, centimetres, inches or metres, as an STL (the unit is the
setting's) and as a 3MF of one part (the unit is the file's), through the command line, as the app converts. What is
saved is held against what was drawn: the size and volume a CAD program reads, the thread's name, and the numbers of the result."""
import json
import math
import re
import zipfile

import numpy as np
import pytest

from mms2c import merged, placed, threadnames
from mms2c import convert as front
from mmm import cli, pipeline, stepio

from test_thread_placed import _bolt, _nut, _raw
from test_units_saved import _as_a_new_process, _size_in_mm  # noqa: F401  (the fixture: OpenCascade's unit as in a new process)

MM = {"mm": 1.0, "cm": 10.0, "in": 25.4, "m": 1000.0}
STATED = {"mm": "millimeter", "cm": "centimeter", "in": "inch", "m": "meter"}
# (the front end takes no model smaller than 0.1 of its unit: in metres the same thread is made 64 across)
BIG = {"mm": 1, "cm": 1, "in": 1, "m": 8}
CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
MADE = {"bolt": (_bolt, (14, 14, 9)), "nut": (_nut, (14, 14, 5))}


def _write(path, V, F, unit):
    if str(path).endswith(".stl"):
        merged._write_stl(path, V, F)
        return
    corners = "".join('<vertex x="%.7g" y="%.7g" z="%.7g"/>' % tuple(p) for p in V)
    sides = "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(t) for t in F)
    model = (f'<?xml version="1.0"?><model unit="{STATED[unit]}" xmlns="{CORE}"><resources><object id="1" type="model"><mesh><vertices>{corners}</vertices>'
             f'<triangles>{sides}</triangles></mesh></object></resources><build><item objectid="1"/></build></model>')
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" '
                   'ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" '
                   'Id="r" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr("3D/3dmodel.model", model)


def through_the_command(monkeypatch, folder, what, unit, kind, setting=None, on=True):
    """(the saved file, its result, the log's lines, the drawn mesh's volume in mm3, its size in mm)."""
    make, size = MADE[what]
    V, F = _raw(make())
    k = BIG[unit]
    V = V * k / MM[unit]
    path, out, got = folder / f"{what}{kind}", folder / f"{what}_{unit}_{kind[1:]}_{'on' if on else 'off'}.step", []
    _write(path, V, F, unit)
    T = V[F] * MM[unit]
    drawn = float(np.einsum("ij,ij->i", T[:, 0], np.cross(T[:, 1], T[:, 2])).sum() / 6)
    monkeypatch.setattr(placed, "ON", on)
    monkeypatch.setattr(threadnames, "ON", on)
    said, inner = [], merged.convert_file

    def convert(i, o, q, rep, **kw):
        monkeypatch.setattr(merged, "convert_file", inner)
        real = rep.log
        rep.log = lambda m, *a: (said.append(m), real(m, *a))
        got.append(inner(i, o, q, rep, **kw))
        return got[-1]
    monkeypatch.setattr(merged, "convert_file", convert)
    setting = setting or (unit if kind == ".stl" else "mm")
    assert cli.main(["convert", str(path), "-o", str(out), "--unit", setting, "--quality", "0.7", "--json"]) == 0
    return out, got[0], said, drawn, np.array(size, float) * k


@pytest.mark.parametrize("kind", [".stl", ".3mf"])
@pytest.mark.parametrize("unit", list(MM))
@pytest.mark.parametrize("what", ["bolt", "nut"])
def test_a_placed_thread_keeps_the_units(monkeypatch, tmp_path, what, unit, kind):
    out, res, said, drawn, size = through_the_command(monkeypatch, tmp_path, what, unit, kind)
    assert res.get("placed_threads"), [m for m in said if "thread" in m]
    k, by = BIG[unit], MM[unit] if kind == ".stl" else 1.0           # (a 3MF is saved in millimetres)
    assert _size_in_mm(str(out)) == pytest.approx(size, rel=2e-3)
    shape = front.read_step(str(out))
    # (a mesh of 48 flats a turn holds a little less than what it was made from)
    assert stepio.volume(shape) == pytest.approx(drawn, rel=0.01)
    assert res["volume"] * by ** 3 == pytest.approx(stepio.volume(shape), rel=1e-6)
    assert res["mesh_volume"] * by ** 3 == pytest.approx(drawn, rel=1e-5)
    assert res["input"]["diag"] * by == pytest.approx(math.hypot(*size), rel=5e-3)
    assert res["tolerance"] == pytest.approx(pipeline.auto_tolerance(res["input"]["diag"], "cad", pipeline.Options().quality), rel=1e-6)
    found = res["threads"]["found"][0]
    if k == 1:
        assert found["size"] == "M8 x 1.25" and any("M8 x 1.25" in m for m in said)
    assert res["valid"] and res["sound"] and res["solids"] == 1
    json.dumps(res)


def test_the_setting_has_no_say_over_a_3mf(monkeypatch, tmp_path):
    out, res, said, drawn, size = through_the_command(monkeypatch, tmp_path, "nut", "mm", ".3mf", setting="in")
    assert res.get("placed_threads") and _size_in_mm(str(out)) == pytest.approx(size, rel=2e-3)
    assert res["threads"]["found"][0]["size"] == "M8 x 1.25"
    assert any("carry their own unit" in m for m in said)
    assert re.search(r"SI_UNIT\(\.MILLI\.,\.METRE\.\)", out.read_text(errors="replace"))
