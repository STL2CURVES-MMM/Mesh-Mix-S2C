# test_stated_unit.py: new 2026-12-26.
"""The unit a 3MF states stays with its case (booking.stated_unit), word for word, beside the numbers converted as
before: a stated millimetre is told from a file that states nothing or a word the format doesn't know, objects that
differ leave the file undecided and keep their own, and an STL has no such reading. The projects are made here; no mesh
is stored."""
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from mms2c import booking, merged, read3mf  # noqa: E402
from mms2c import route as R  # noqa: E402
from mmm import pipeline as mpipe  # noqa: E402

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
PROD = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
BOX = np.array([[x, y, z] for z in (0, 1) for y in (0, 1) for x in (0, 1)], float)
SIDES = [(0, 2, 3), (0, 3, 1), (4, 5, 7), (4, 7, 6), (0, 1, 5), (0, 5, 4), (2, 6, 7), (2, 7, 3), (0, 4, 6), (0, 6, 2),
         (1, 3, 7), (1, 7, 5)]


def _box(oid, size):
    v = "".join('<vertex x="%g" y="%g" z="%g"/>' % tuple(p) for p in BOX * size)
    t = "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % s for s in SIDES)
    return (f'<object id="{oid}" type="model" name="box {oid}"><mesh><vertices>{v}</vertices><triangles>{t}</triangles>'
            '</mesh></object>')


def _model(unit, resources, build=""):
    said = "" if unit is None else f'unit="{unit}" '
    return (f'<?xml version="1.0" encoding="UTF-8"?><model {said}xmlns="{CORE}" xmlns:p="{PROD}"><resources>{resources}'
            f'</resources><build>{build}</build></model>')


def _one(path, unit, size=(20.0, 12.0, 6.0)):
    """One model file with two boxes well apart."""
    far = 'transform="1 0 0 0 1 0 0 0 1 %g 0 0"' % (3 * size[0])
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("3D/3dmodel.model", _model(unit, _box(1, size) + _box(2, size),
                                              f'<item objectid="1"/><item objectid="2" {far}/>'))
    return str(path)


def _two(path, first, second):
    """Two objects, each in a model file of its own with its own unit (as slicers keep them), under a root in mm."""
    def held(oid, n):
        return (f'<object id="{oid}" type="model" name="held {oid}"><components><component p:path="/3D/Objects/o{n}.model" '
                f'objectid="1"/></components></object>')
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("3D/3dmodel.model", _model("millimeter", held(11, 1) + held(12, 2), '<item objectid="11"/>'
                                              '<item objectid="12" transform="1 0 0 0 1 0 0 0 1 900 0 0"/>'))
        z.writestr("3D/Objects/o1.model", _model(first, _box(1, (20.0, 12.0, 6.0))))
        z.writestr("3D/Objects/o2.model", _model(second, _box(1, (20.0, 12.0, 6.0))))
    return str(path)


def _booked(path):
    """The file's case and its objects', as _Route._book makes them from the plate."""
    booking.hand(None)
    merged._plate(path)
    plate = merged._PLATE_OBJECTS[0]
    try:
        file = booking.file_case(path, None, [w for o in plate for w in o[4]])
        return file, [booking.object_case(file, o[0], o[3], o[4]) for o in plate]
    finally:
        merged._PLATE_OBJECTS[0] = None
        merged.precision.set_file(None, pin=False)


@pytest.mark.parametrize("unit", sorted(read3mf.UNITS))
def test_a_stated_unit_is_kept_word_for_word(tmp_path, unit):
    path = _one(tmp_path / "a.3mf", unit)
    file, objects = _booked(path)
    assert file.get("stated_unit") == unit and all(o.get("stated_unit") == unit for o in objects)
    P = read3mf.read_3mf(path)[0][1]                 # (the numbers: converted to millimetres, as before)
    assert np.ptp(P, axis=0) == pytest.approx(np.array([20.0, 12.0, 6.0]) * read3mf.UNITS[unit], abs=1e-4)


@pytest.mark.parametrize("unit, says", [(None, "states no unit"), ("inches", "'inches'")])
def test_no_unit_or_an_unknown_word_is_not_a_stated_millimetre(tmp_path, unit, says):
    file, _ = _booked(_one(tmp_path / "a.3mf", unit))
    r = file.reading("stated_unit")
    assert r.value == R.UNDECIDED and r.because == R.TOO_LITTLE
    assert says in r.evidence and "read as millimetres" in r.evidence and r.data == {"stated": [unit], "mm": [1.0]}


def test_objects_that_differ_keep_their_own(tmp_path):
    file, objects = _booked(_two(tmp_path / "a.3mf", "inch", "millimeter"))
    r = file.reading("stated_unit")
    assert r.value == R.UNDECIDED and r.because == R.CONFLICTING and "inch, millimeter" in r.evidence
    assert [o.get("stated_unit") for o in objects] == ["inch", "millimeter"]


def test_an_stl_has_no_stated_unit(tmp_path):
    p = tmp_path / "a.stl"
    p.write_bytes(b"")
    booking.hand(None)
    assert booking.file_case(str(p), None).get("stated_unit") == R.NOT_READ


def test_no_cart_or_instrument_asks_for_it():
    """(it is data: a tool that comes to read it needs a table of its own, and this test changed)"""
    from mms2c import carts  # noqa: F401  (lays the registry out)
    g = R.REGISTRY
    assert g.instruments and g.carts
    assert not [x.name for x in (*g.instruments.values(), *g.carts.values()) if "stated_unit" in x.needs]


@pytest.mark.parametrize("split", [False, True])
def test_the_record_of_a_conversion_carries_it(tmp_path, monkeypatch, split):
    monkeypatch.setattr(merged, "PARTS_AT_ONCE", False)
    path = _one(tmp_path / "a.3mf", "inch", (2.0, 1.0, 0.5))
    res = merged.convert_file(path, str(tmp_path / "a.step"), None, None, base=mpipe.Options(split=split))
    records = res["route"]["parts"] if split else [res["route"]]
    assert len(records) == (2 if split else 1)
    assert [r["stated_unit"]["value"] for r in records] == ["inch"] * len(records)
