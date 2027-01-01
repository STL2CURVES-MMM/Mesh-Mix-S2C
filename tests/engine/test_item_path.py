"""(2026-12-28; DESIGN_ITEM_PATH, standing on): a 3MF's build item may name the model file its
object is in (p:path, the production extension); it is looked up there, in both readers. The projects are made here."""
import zipfile

import numpy as np
import pytest

import mms2c  # noqa: F401
from mms2c import merged, read3mf
from mmm import pipeline as mpipe, threemf
from mmm.report import Reporter

HEAD = ('<model unit="%s" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06">')


def _switch(monkeypatch, on):
    monkeypatch.setattr(read3mf, "ITEM_PATH", on)
    monkeypatch.setattr(threemf, "ITEM_PATH", on)


@pytest.fixture(params=[True, False], ids=["on", "off"])
def cured(request, monkeypatch):
    _switch(monkeypatch, request.param)
    return request.param


def _object(oid, name, size):
    F = [(0, 2, 1), (1, 2, 3), (4, 5, 6), (5, 7, 6), (0, 1, 4), (1, 5, 4), (2, 6, 3), (3, 6, 7), (0, 4, 2), (2, 4, 6), (1, 3, 5), (3, 7, 5)]
    return (f'<object id="{oid}" type="model" name="{name}"><mesh><vertices>'
            + "".join(f'<vertex x="{x * size}" y="{y * size}" z="{z * size}"/>' for z in (0, 1) for y in (0, 1) for x in (0, 1)) + "</vertices><triangles>"
            + "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % t for t in F) + "</triangles></mesh></object>")


def _project(path, root, items):
    """far.model holds object 7 (20 long) and object 8, made of it by a component."""
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("3D/3dmodel.model", HEAD % "millimeter" + f"<resources>{root}</resources><build>{items}</build></model>")
        z.writestr("3D/Objects/far.model", HEAD % "millimeter" + f'<resources>{_object(7, "far", 20)}<object id="8" type="model" name="held"><components>'
                   '<component objectid="7" transform="1 0 0 0 1 0 0 0 1 0 0 5"/></components></object></resources><build/></model>')
    return str(path)


def _read(path):
    """(name, volume, where its low corner is) of each part on the plate, by each reader; and the names of the parts listed apart."""
    size = lambda T: round(float(np.einsum("ij,ij->i", T[:, 0], np.cross(T[:, 1], T[:, 2])).sum() / 6), 6)
    a = [(n, size(P[T]), P.min(0).tolist()) for n, P, T, _ in read3mf.read_3mf(path)]
    b = [(p.name, size(p.tris), p.tris.reshape(-1, 3).min(0).tolist()) for p in threemf.read_3mf(path, layout="plate")]
    return a, b, [p.name for p in threemf.read_3mf(path)]


FAR = '<item objectid="%d" p:path="/3D/Objects/far.model" transform="1 0 0 0 1 0 0 0 1 50 0 0"/>'


@pytest.mark.parametrize("own", [False, True], ids=["the root has no object 7", "the root has another object 7"])
def test_the_object_is_taken_from_the_file_the_item_names(tmp_path, cured, own):
    path = _project(tmp_path / "p.3mf", _object(1, "near", 10) + (_object(7, "another", 3) if own else ""), '<item objectid="1"/>' + FAR % 7 + FAR % 8)
    right = [("near", 1000.0, [0, 0, 0]), ("far", 8000.0, [50, 0, 0]), ("held", 8000.0, [50, 0, 5])]
    wrong = right[:1] + ([("another", 27.0, [50, 0, 0])] if own else [])
    want = right if cured else wrong
    assert _read(path) == (want, want, [n for n, *_ in want])


def test_a_project_of_nothing_but_such_items_can_be_read(tmp_path, cured):
    path = _project(tmp_path / "p.3mf", "", FAR % 7)
    if cured:
        assert [len(x) for x in _read(path)] == [1, 1, 1]
    else:
        assert read3mf.read_3mf(path) == []
        with pytest.raises(threemf.ThreeMFError):
            threemf.read_3mf(path)


def _items(path, items, more="", **files):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("3D/3dmodel.model", HEAD % "millimeter" + f'<resources>{_object(1, "near", 10)}{more}</resources><build><item objectid="1"/>{items}</build></model>')
        z.writestr("3D/Objects/far.model", HEAD % "millimeter" + f'<resources>{_object(1, "far", 20)}</resources><build/></model>')
        for name, text in files.items():
            z.writestr(f"Metadata/{name}.config", text)
    return str(path)


def test_a_missing_file_costs_its_own_part_only_and_is_told(tmp_path, cured):
    path = _items(tmp_path / "p.3mf", '<item objectid="1" p:path="/3D/Objects/gone.model"/><item objectid="5" p:path="/3D/Objects/gone.model"/>')
    if not cured:
        assert [len(x) for x in _read(path)] == [2, 2, 1]       # (the root's own object 1 again, under the lost one's number)
        return
    assert _read(path) == ([("near", 1000.0, [0, 0, 0])],) * 2 + (["near"],)
    words = "2 part(s) of this 3MF project are not in the STEP file: the project says which file they are in, but that file isn't in it. Try saving the project again."
    for read in (lambda r: threemf.read_3mf(path, report=r), lambda r: threemf.read_3mf(path, layout="plate", report=r),
                 lambda r: merged.front(path, mpipe.Options(), r)):
        said = []
        rep = Reporter(quiet=True)
        rep.warn = said.append
        read(rep)
        assert said == [words]


def test_a_files_name_is_found_whatever_its_capitals(tmp_path, cured):
    held = '<object id="3" type="model" name="made of"><components><component p:path="/3d/objects/FAR.model" objectid="1"/></components></object>'
    path = _items(tmp_path / "p.3mf", '<item objectid="1" p:path="/3D/Objects/Far.model"/><item objectid="3"/>', held)
    if cured:
        assert [(n, v) for n, v, _ in _read(path)[0]] == [(n, v) for n, v, _ in _read(path)[1]] == [("near", 1000.0), ("far", 8000.0), ("made of", 8000.0)]
        assert [r[0].at for r in read3mf.read_3mf(path, with_raw=True)[1][1]] == [threemf.read_3mf(path)[1].made_of[0]] == [("3D/Objects/far.model", "1")]
    else:
        with pytest.raises(KeyError):
            read3mf.read_3mf(path)


@pytest.mark.parametrize("slicer", ["bambu", "prusa"])
def test_the_slicers_notes_are_for_the_root_files_objects(tmp_path, monkeypatch, cured, slicer):
    """Object 1 of another file is another object: it isn't called by the root's name, and none of the root's shifts or volumes is its."""
    for m in (read3mf, threemf):
        monkeypatch.setattr(m, "SLICER_PARTS", True)
    note = {"model_settings": '<config><object id="1"><metadata key="name" value="noted"/><part id="1" subtype="normal_part">'
            '<metadata key="source_offset_x" value="500"/></part></object></config>'} if slicer == "bambu" else {
            "Slic3r_PE_model": '<config><object id="1"><metadata type="object" key="name" value="noted"/><volume firstid="0" lastid="11">'
            '<metadata type="volume" key="name" value="all"/><metadata type="volume" key="volume_type" value="ModelPart"/></volume></object></config>'}
    path = _items(tmp_path / "p.3mf", FAR % 1, **note)
    a, b, _ = _read(path)
    if not cured:
        assert [v for _, v, _ in a] == [1000.0, 1000.0]
        return
    assert a == b == [("noted", 1000.0, [0, 0, 0]), ("far", 8000.0, [50, 0, 0])]
    assert [p.tris.reshape(-1, 3).min(0).tolist() for p in threemf.read_3mf(path)] == [[500 if slicer == "bambu" else 0, 0, 0], [0, 0, 0]]


def test_every_other_project_reads_as_before(tmp_path, monkeypatch):
    held = '<object id="3" type="model" name="made of"><components><component p:path="/3D/Objects/far.model" objectid="7"/><component objectid="1"/></components></object>'
    path = _project(tmp_path / "p.3mf", _object(1, "near", 10) + held, '<item objectid="3" transform="0 1 0 -1 0 0 0 0 1 5 6 7"/><item objectid="1"/>')
    got = []
    for on in (False, True):
        _switch(monkeypatch, on)
        got.append([x for name, *arrays in read3mf.read_3mf(path) for x in arrays]
                   + [p.tris for lay in ("plate", "parts") for p in threemf.read_3mf(path, layout=lay)])
    assert len(got[0]) == len(got[1]) == 12 and all(np.array_equal(a, b) for a, b in zip(*got))
