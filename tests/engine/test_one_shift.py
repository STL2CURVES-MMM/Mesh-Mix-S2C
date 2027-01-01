"""(2026-12-28; DESIGN_ONE_SHIFT, standing on): the parts of one Bambu Studio or Orca object, converted
one by one, stand to each other as they were drawn. The projects are made here as the slicer makes them: each part centred, its shift
remembered as source_offset, the object centred, the placements holding what is left. No mesh is stored."""
import math
import zipfile

import numpy as np
import pytest

import mms2c  # noqa: F401
from mmm import meshio, threemf

HEAD = ('<model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06">')
F = [(0, 2, 1), (1, 2, 3), (4, 5, 6), (5, 7, 6), (0, 1, 4), (1, 5, 4), (2, 6, 3), (3, 6, 7), (0, 4, 2), (2, 4, 6), (1, 3, 5), (3, 7, 5)]
QUARTER = np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1.0]])
LEAN = np.array([[math.cos(0.3), math.sin(0.3), 0], [-math.sin(0.3), math.cos(0.3), 0], [0, 0, 1.0]])


@pytest.fixture(params=[True, False], ids=["on", "off"])
def cured(request, monkeypatch):
    monkeypatch.setattr(threemf, "ONE_SHIFT", request.param)
    return request.param


def _say(L, t):
    return " ".join("%.12g" % x for x in [*np.asarray(L, float).ravel(), *t])


def _project(path, drawn, turns={}, items=((np.eye(3), (128.0, 128.0, 2.0)),), unstated=(), off=(0, 0, 0)):
    """drawn: boxes (low corner, size) at the places they were drawn. turns: {part's place: a turn made in the slicer}.
    unstated: parts made in the slicer itself, which state no shift. off: every part's placement moved by this too."""
    B = np.array([[lo, np.add(lo, size)] for lo, size in drawn], float)
    middle = (B[:, 0].min(0) + B[:, 1].max(0)) / 2
    held = comps = notes = ""
    for k, (lo, hi) in enumerate(B, 1):
        c, h = (lo + hi) / 2, (hi - lo) / 2
        V = [[x * h[0], y * h[1], z * h[2]] for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)]
        held += (f'<object id="{k}" type="model"><mesh><vertices>' + "".join('<vertex x="%.9g" y="%.9g" z="%.9g"/>' % tuple(v) for v in V)
                 + "</vertices><triangles>" + "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % t for t in F) + "</triangles></mesh></object>")
        comps += f'<component p:path="/3D/Objects/o.model" objectid="{k}" transform="{_say(turns.get(k - 1, np.eye(3)), c - middle + off)}"/>'
        notes += f'<part id="{k}" subtype="normal_part"><metadata key="name" value="p{k}"/>' + ("" if k - 1 in unstated else "".join(
            f'<metadata key="source_offset_{a}" value="{x:.9g}"/>' for a, x in zip("xyz", c))) + "</part>"
    build = "".join(f'<item objectid="99" transform="{_say(L, t)}"/>' for L, t in items)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("3D/3dmodel.model", HEAD + f'<resources><object id="99" type="model"><components>{comps}</components></object></resources>'
                   f"<build>{build}</build></model>")
        z.writestr("3D/Objects/o.model", HEAD + f"<resources>{held}</resources><build/></model>")
        z.writestr("Metadata/model_settings.config", f'<config><object id="99"><metadata key="name" value="thing"/>{notes}</object></config>')
    return str(path)


def _middles(path, layout="parts"):
    P = [p.tris.reshape(-1, 3) for p in threemf.read_3mf(path, layout=layout)]
    return np.array([(p.min(0) + p.max(0)) / 2 for p in P])


SIGN = [((0, 0, 0), (60, 40, 4)), ((3, 27, 2), (10, 10, 2)), ((60, 0, 0), (20, 40, 4))]        # (a sign, a letter let into it, a block beside it)


def test_the_parts_stand_as_they_were_drawn(tmp_path, cured):
    path = _project(tmp_path / "p.3mf", SIGN)
    drawn = np.array([np.add(lo, np.divide(size, 2)) for lo, size in SIGN])
    got, plate = _middles(path), _middles(path, "plate")
    assert np.allclose(plate - plate[0], drawn - drawn[0])
    assert np.allclose(got, drawn) == cured
    assert np.allclose(got - got[0], (drawn - drawn[0]) * (1 if cured else 2))         # (off: twice as far apart)


def test_on_the_plate_every_part_stands_where_its_placements_put_it(tmp_path, cured):
    """The shift is for parts converted one by one: on the plate it would move the object off its place."""
    path = _project(tmp_path / "p.3mf", SIGN, items=((np.eye(3), (128.0, 100.0, 2.0)),))
    assert np.allclose(_middles(path, "plate"), [(118, 100, 2), (96, 112, 3), (158, 100, 2)])


def test_touching_parts_are_offered_for_joining(tmp_path, cured):
    path = _project(tmp_path / "p.3mf", [((0, 0, 0), (20, 20, 20)), ((20, 0, 0), (20, 20, 20))])
    assert [g["parts"] for g in meshio.load_and_prepare(path)[1].touching] == ([[0, 1]] if cured else [])
    assert meshio.load_and_prepare(path, touching="merge")[1].parts == (1 if cured else 2)


@pytest.mark.parametrize("which", [0, 1])
@pytest.mark.parametrize("turn", [QUARTER, LEAN], ids=["quarter", "lean"])
def test_a_part_turned_in_the_slicer_moves_no_other(tmp_path, cured, which, turn):
    """The slicer turns a part about its middle, which stays where it was."""
    path = _project(tmp_path / "p.3mf", SIGN, {which: turn})
    got, plate = _middles(path), _middles(path, "plate")
    assert np.allclose(got - got[0], plate - plate[0]) == cured
    assert np.allclose(got[0], (30, 20, 2)) == cured


@pytest.mark.parametrize("L", [2.0 * np.eye(3), np.diag([1.0, 1.5, 0.5]), np.diag([-1.0, 1, 1])], ids=["bigger", "stretched", "mirrored"])
def test_an_object_scaled_or_mirrored_keeps_its_parts_together(tmp_path, cured, L):
    path = _project(tmp_path / "p.3mf", SIGN, items=((L, (128.0, 0, 0)), (np.eye(3), (0.0, 0, 0))))
    got, plate = _middles(path), _middles(path, "plate")
    assert len(got) == 6
    for k in (0, 3):        # (the two copies on the plate differ in size: each by itself)
        assert np.allclose(got[k:k + 3] - got[k], plate[k:k + 3] - plate[k]) == cured
        assert np.allclose(got[k], (30, 20, 2)) == cured


def test_a_part_made_in_the_slicer_stays_by_the_others(tmp_path, cured):
    """It states no shift, so it was the only one left where it stood."""
    path = _project(tmp_path / "p.3mf", SIGN, unstated=(0,))
    got, plate = _middles(path), _middles(path, "plate")
    assert np.allclose(got - got[0], plate - plate[0]) == cured


@pytest.mark.parametrize("turn", [np.eye(3), LEAN], ids=["as drawn", "turned"])
def test_a_part_alone_stands_where_it_was_drawn(tmp_path, cured, turn):
    """Where the slicer has centred its object, its placement is nought and the shift is all of it. Where it hasn't, as in the projects
    Bambu Studio's command line saves, the placement holds the shift already: given back once more, the part stood twice as far out."""
    centred = _middles(_project(tmp_path / "a.3mf", SIGN[1:2], {0: turn}))
    held = _middles(_project(tmp_path / "b.3mf", SIGN[1:2], {0: turn}, off=(8, 32, 3)))
    assert np.allclose(centred, [(8, 32, 3)])
    assert np.allclose(held, [(8, 32, 3)] if cured else [(16, 64, 6)])


@pytest.mark.parametrize("notes", ["one part", "several, none states a shift"])
def test_everything_else_reads_as_before_to_the_last_bit(tmp_path, monkeypatch, notes):
    one = notes == "one part"
    path = _project(tmp_path / "p.3mf", SIGN[1:2] if one else SIGN, {0: LEAN}, ((1.3 * LEAN, (128.0, 7.7, 2.0)),), () if one else (0, 1, 2), (0, 0, 0) if one else (3.3, 0.7, 1.1))
    got = []
    for on in (False, True):
        monkeypatch.setattr(threemf, "ONE_SHIFT", on)
        got.append([(p.name, p.frame, p.tris) for lay in ("parts", "plate") for p in threemf.read_3mf(path, layout=lay)])
    assert len(got[0]) == len(got[1])
    for a, b in zip(*got):
        assert a[:2] == b[:2] and np.array_equal(a[2], b[2])
