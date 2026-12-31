# test_place_unit.py: new 2026-12-26.
"""DESIGN_PLACE_UNIT: a 3MF's placements state their offsets in the unit of the model file they stand in, as its corners do. The projects
are made here, so where each part must stand is known; MMM's own reader (mmm/threemf.py) is the second method."""
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from mms2c import merged, read3mf  # noqa: E402
from mmm import precision, threemf  # noqa: E402

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
PROD = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
BOX = np.array([[x, y, z] for z in (0, 1) for y in (0, 1) for x in (0, 1)], float)
SIDES = [(0, 2, 3), (0, 3, 1), (4, 5, 7), (4, 7, 6), (0, 1, 5), (0, 5, 4), (2, 6, 7), (2, 7, 3), (0, 4, 6), (0, 6, 2),
         (1, 3, 7), (1, 7, 5)]
MM = {"inch": 25.4, "meter": 1000.0, "centimeter": 10.0, "millimeter": 1.0}
TURN = "0 1 0 -1 0 0 0 0 1"         # a quarter turn about z


@pytest.fixture(params=[True, False], ids=["on", "off"])
def cured(request, monkeypatch):
    monkeypatch.setattr(read3mf, "PLACE_UNIT", request.param)
    return request.param


def _model(unit, resources, items=""):
    return (f'<?xml version="1.0"?><model unit="{unit}" xmlns="{CORE}" xmlns:p="{PROD}"><resources>{resources}</resources>'
            f"<build>{items}</build></model>")


def _box(points=BOX):
    v = "".join('<vertex x="%r" y="%r" z="%r"/>' % tuple(map(float, p)) for p in points)
    t = "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % s for s in SIDES)
    return f'<object id="1" type="model"><mesh><vertices>{v}</vertices><triangles>{t}</triangles></mesh></object>'


def _parts(objects):
    return [P[np.unique(T[L == k])] for _, P, T, L in objects for k in np.unique(L)]


def _project(path, unit):
    """Two unit boxes in one object, the second 3 units off in x; and the object again, turned a quarter and 7 units off in y."""
    held = '<object id="2" type="model"><components><component objectid="1"/><component objectid="1" transform="1 0 0 0 1 0 0 0 1 3 0 0"/></components></object>'
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("3D/3dmodel.model", _model(unit, _box() + held, f'<item objectid="2"/><item objectid="2" transform="{TURN} 0 7 0"/>'))
    return str(path)


@pytest.mark.parametrize("unit", list(MM))
def test_parts_stand_where_the_file_puts_them(tmp_path, cured, unit):
    path, k = _project(tmp_path / "p.3mf", unit), MM[unit]
    got = _parts(read3mf.read_3mf(path))
    low = np.array([p.min(0) for p in got]) / k
    known = [[0, 0, 0], [3, 0, 0], [-1, 7, 0], [-1, 10, 0]]
    assert np.allclose(low, known, atol=1e-9) == (cured or unit == "millimeter")
    second = [np.unique(p.tris.reshape(-1, 3), axis=0) for p in threemf.read_3mf(path, layout="plate")]
    same = all(np.allclose(a[np.lexsort(a.T)], b[np.lexsort(b.T)], atol=1e-9 * k) for a, b in zip(got, second))
    assert same == (cured or unit == "millimeter")
    assert all(np.allclose(np.ptp(p, axis=0), k) for p in got)      # (each part's own size was never wrong)


def test_a_nested_file_states_its_own_offsets(tmp_path, cured):
    """An inch file held by a millimetre root: the root's offset is in mm, the inner one's in inches."""
    held = '<object id="2" type="model"><components><component objectid="1" transform="1 0 0 0 1 0 0 0 1 3 0 0"/></components></object>'
    with zipfile.ZipFile(tmp_path / "p.3mf", "w") as z:
        z.writestr("3D/Objects/o.model", _model("inch", _box() + held))
        z.writestr("3D/3dmodel.model", _model("millimeter", '<object id="9" type="model"><components><component p:path="/3D/Objects/o.model" objectid="2" '
                   'transform="1 0 0 0 1 0 0 0 1 100 0 0"/></components></object>', '<item objectid="9"/>'))
    (p,) = _parts(read3mf.read_3mf(str(tmp_path / "p.3mf")))
    assert p[:, 0].min() == pytest.approx(100 + 3 * 25.4 if cured else 103)


def test_the_files_grid_is_kept_by_a_move_of_whole_steps(cured):
    """precision.placed: a file on a grid of 0.001 inch keeps it when moved by 3 inches, which are 3000 of its steps."""
    w = precision.Writer("fixed 3 decimals", False, False, 0.0, 0.0005, 0.001)
    M = read3mf._matrix("1 0 0 0 1 0 0 0 1 3 0 0", 25.4)
    got = precision.placed(w, 25.4, M, 1.0).grid
    assert got == (pytest.approx(0.0254) if cured else None)


def test_a_millimetre_file_reads_the_same_to_the_last_bit(tmp_path, monkeypatch):
    path = _project(tmp_path / "p.3mf", "millimeter")
    got = []
    for on in (False, True):
        monkeypatch.setattr(read3mf, "PLACE_UNIT", on)
        got.append(merged._plate(path))
    assert all(np.array_equal(a, b) for a, b in zip(*got))


def test_an_inch_project_is_saved_with_its_parts_apart(tmp_path, cured):
    """Four boxes of one cubic inch. With the offsets left as written each stood almost wholly inside the next, and nothing said so: four
    sound solids of the right volume. So the saved file is asked where its corners are."""
    import re
    out = tmp_path / "p.step"
    res = merged.convert_file(_project(tmp_path / "p.3mf", "inch"), str(out))
    assert res["volume"] == pytest.approx(4 * 25.4 ** 3, rel=1e-6) and res["solids"] == 4
    text = out.read_text(encoding="utf-8", errors="replace")
    ids = set(re.findall(r"VERTEX_POINT\s*\(\s*'[^']*'\s*,\s*(#\d+)", text))
    at = {k: [float(c) for c in v.split(",")] for k, v in re.findall(r"(#\d+)\s*=\s*CARTESIAN_POINT\s*\(\s*'[^']*'\s*,\s*\(([^)]*)\)", text) if k in ids}
    span = np.ptp(np.array(list(at.values())), axis=0) / 25.4
    assert np.allclose(span, [5.0, 11.0, 1.0], atol=1e-6) == cured
