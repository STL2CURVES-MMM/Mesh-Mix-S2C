"""(2026-12-27; DESIGN_PART_STEP, standing on): a part of a split project takes the step its own
written object states, wherever the split layout puts it; one without such a reading is read from its corners before the engine mends
them. The projects are made here; no mesh is stored."""
import math
import zipfile

import numpy as np
import pytest

import mms2c  # noqa: F401
from mms2c import merged, read3mf
from mmm import gridstep as G, meshio, pipeline as mpipe, precision as P, threemf

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
TURN = np.array([[math.cos(0.3), math.sin(0.3), 0], [-math.sin(0.3), math.cos(0.3), 0], [0, 0, 1]])


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setattr(P, "GRID_STEP", True)
    monkeypatch.setattr(read3mf, "WELD", True)
    monkeypatch.setattr(merged, "PART_STEP", True)
    for m in (meshio, threemf):
        monkeypatch.setattr(m, "PART_EXACT", True)
    P.set_file(None, pin=False)
    yield
    P.set_file(None, pin=False)


def _ball(step=None, radius=20.0, at=(1.2345678, 0.7654321, 0.3141593)):
    """A ball off round numbers, its corners rounded to step (None: float32 numbers)."""
    import trimesh
    s = trimesh.creation.icosphere(3, radius=radius)
    V = np.asarray(s.vertices) * [1.0, 1.013, 0.991] + at
    return (np.round(V / step) * step if step else V.astype(np.float32).astype(float)), np.asarray(s.faces)


def _project(path, objects, items, unit="millimeter"):
    """objects: meshes, or lists of (object number, 4 x 4 on row vectors) for one made of others. items: (object number, 4 x 4)."""
    say = lambda M: " ".join("%.12g" % x for x in np.asarray(M)[:, :3].ravel())
    held = ""
    for k, o in enumerate(objects, 1):
        if isinstance(o, list):
            inner = "<components>" + "".join(f'<component objectid="{q}" transform="{say(M)}"/>' for q, M in o) + "</components>"
        else:
            V, F = o
            inner = ("<mesh><vertices>" + "".join('<vertex x="%.9g" y="%.9g" z="%.9g"/>' % tuple(p) for p in V) + "</vertices><triangles>"
                     + "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(t) for t in F) + "</triangles></mesh>")
        held += f'<object id="{k}" type="model" name="part {k}">{inner}</object>'
    build = "".join(f'<item objectid="{k}" transform="{say(M)}"/>' for k, M in items)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("3D/3dmodel.model", f'<model unit="{unit}" xmlns="{CORE}"><resources>{held}</resources><build>{build}</build></model>')
    return str(path)


def _at(L=np.eye(3), t=(0.0, 0.0, 0.0)):
    M = np.eye(4)
    M[:3, :3], M[3, :3] = L, t
    return M


def _steps(path, tmp_path, monkeypatch, touching="split"):
    """The step each part is handed; nothing is converted."""
    got = []

    def turn(jobs, *a, **k):
        for j in jobs:
            got.append(j.writer.step)
            yield None, 0.0, ValueError("not converted here")

    for name in ("PARTS_AT_ONCE", "PARTS_SMALL_FIRST", "PARTS_FRONTS_FIRST"):
        monkeypatch.setattr(merged, name, False)
    monkeypatch.setattr(merged, "_parts_in_turn", turn)
    with pytest.raises(mpipe.ConversionError):
        merged._convert_parts(path, str(tmp_path / "out.step"), None, None, "auto", mpipe.Options(split=True, touching_parts=touching))
    return got


def test_each_part_takes_its_own_objects_step_wherever_it_is_put(on, tmp_path, monkeypatch):
    path = _project(tmp_path / "p.3mf", [_ball(0.002), _ball(0.01), _ball()],
                    [(1, _at(t=(135.0, 7.7, 0))), (2, _at(TURN, (300.0, 0, 0))), (3, _at(t=(500.0, 0, 0)))])
    a, b, c = _steps(path, tmp_path, monkeypatch)
    assert a["step"] == pytest.approx(0.002, rel=1e-5) and b["step"] == pytest.approx(0.01, rel=1e-5) and c is None


def test_the_step_goes_with_the_parts_scale_and_unit(on, tmp_path, monkeypatch):
    """One object placed twice at two sizes: each part has the step at its own size."""
    path = _project(tmp_path / "p.3mf", [_ball(0.002)], [(1, _at(0.65 * TURN, (135.0, 0, 0))), (1, _at(t=(900.0, 0, 0)))])
    assert [s["step"] for s in _steps(path, tmp_path, monkeypatch)] == pytest.approx([0.0013, 0.002], rel=1e-5)
    path = _project(tmp_path / "q.3mf", [_ball(0.002), _ball()], [(1, _at(t=(9.0, 0, 0))), (2, _at(t=(90.0, 0, 0)))], unit="centimeter")
    assert _steps(path, tmp_path, monkeypatch)[0]["step"] == pytest.approx(0.02, rel=1e-5)


def test_the_parts_of_one_object_each_take_their_own(on, tmp_path, monkeypatch):
    path = _project(tmp_path / "p.3mf", [_ball(0.002), _ball(0.01), [(1, _at(t=(5.0, 0, 0))), (2, _at(TURN, (80.0, 0, 0)))]], [(3, _at(t=(33.0, 0, 0)))])
    assert [s["step"] for s in _steps(path, tmp_path, monkeypatch)] == pytest.approx([0.002, 0.01], rel=1e-5)


def test_without_an_objects_reading_the_corners_are_read_as_cut(on):
    """Objects that differ, or none known: read from the part as it is cut. A corner moved by mending would take the step away."""
    V, F = _ball(0.002)
    key, other = ("3D/a.model", "1"), ("3D/a.model", "2")
    same = [(key, 1.0, np.eye(4))]
    assert merged._step_by_object(V, F, same, {key: None})["step"] == pytest.approx(0.002, rel=1e-5)
    assert merged._step_by_object(V, F, [None], {})["own"]
    W = V.copy()
    W[7] += [0.0007, 0.0009, 0.0]
    assert G.read(W, F) is None
    own = {key: G.read(V, F), other: G.read(_ball(0.01)[0], F)}
    assert merged._step_by_object(W, F, same, own)["step"] == pytest.approx(0.002, rel=1e-5)       # (the object's holds)
    assert merged._step_by_object(W, F, same + [(other, 1.0, np.eye(4))], own) is None              # (joined from two that differ)


def test_a_part_made_of_corners_mending_moved_keeps_its_step_to_the_end(on):
    """The reading handed over is the one the mended body is asked by (precision.whole_grid)."""
    V, F = _ball(0.002)
    key = ("3D/a.model", "1")
    w = merged._part_reading(P.read_file(V, tris=F), V, [], exact=True, F=F, made_of=[(key, 1.0, np.eye(4))], own={key: G.read(V, F)})
    W = V.copy()
    W[7] += [0.0007, 0.0009, 0.0]
    P.set_file(w, pin=True)
    assert P.whole_grid(W, F)[0] == pytest.approx(0.002, rel=1e-5)


def test_switched_off_a_moved_part_is_read_as_before(on, tmp_path, monkeypatch):
    monkeypatch.setattr(merged, "PART_STEP", False)
    path = _project(tmp_path / "p.3mf", [_ball(0.002), _ball(0.01)], [(1, _at(t=(135.0, 7.7, 0))), (2, _at(t=(300.0, 0, 0)))])
    assert _steps(path, tmp_path, monkeypatch) == [None, None]


def test_the_report_of_a_split_file_can_be_written():
    """The parts' origins hold placements (numpy arrays), which no report can: they stay out of it, with the switch off too."""
    import json
    from mmm.meshio import MeshInfo
    info = MeshInfo()
    info.part_made_of.append([(("3D/a.model", "1"), np.eye(3), np.zeros(3))])
    assert "part_made_of" not in json.loads(json.dumps(info.as_dict()))
