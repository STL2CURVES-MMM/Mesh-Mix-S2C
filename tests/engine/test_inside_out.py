"""DESIGN_INSIDE_OUT, off by default: a solid is never saved inside out and called sound. A closed piece that encloses nothing, faces lying on each other, makes
OpenCascade's reader turn the whole solid it is saved with (the torque indicator, 2026-12-30); it is left out, and a file that is inside out all the same isn't sound."""
import pytest

import mms2c  # noqa: F401  (before numpy's threads are set)
from OCP.BRep import BRep_Builder
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.gp import gp_Pnt
from OCP.TopoDS import TopoDS_Shell, TopoDS_Solid
from mmm import pipeline, repair, stepio
from mmm.brep import make_compound
from mmm.readback import _faces
from mmm.report import NULL


def box(at=(0, 0, 0), size=10.0):
    return BRepPrimAPI_MakeBox(gp_Pnt(*map(float, at)), size, size, size).Shape()


def flake():
    """Two faces on the same four edges, one looking down and one up, inside box(); one corner stands 0.0005 out of its wall, as the torque
    indicator's did. The reader, looking from far away, meets that corner first and takes the whole solid to be inside out."""
    mk = BRepBuilderAPI_MakePolygon()
    for x, y in ((10.0005, 5.0), (8.0, 6.0), (6.0, 5.0), (8.0, 4.0)):
        mk.Add(gp_Pnt(x, y, 5.0))
    mk.Close()
    one, two = (BRepBuilderAPI_MakeFace(mk.Wire(), True).Face() for _ in range(2))
    return [one.Reversed(), two]


def _shell_of(faces):
    B, sh = BRep_Builder(), TopoDS_Shell()
    B.MakeShell(sh)
    for f in faces:
        B.Add(sh, f)
    sh.Closed(True)
    return sh


def solid(*pieces):
    B, so = BRep_Builder(), TopoDS_Solid()
    B.MakeSolid(so)
    for faces in pieces:
        B.Add(so, _shell_of(faces))
    return so


def faces(shape):
    return _faces(shape)


def saved(shape, path, expected=1, mesh=1000.0):
    write = pipeline._step_writer("made", "mm", NULL)
    write([(shape, None)], path)
    return stepio.final_word(stepio.verify_step(path, expected_solids=expected, mesh_volume=mesh), path)


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setattr(stepio, "INSIDE_OUT", True)


def test_a_flake_beside_a_solid_no_longer_turns_the_file(tmp_path, monkeypatch):
    made = solid(faces(box()), flake())
    assert stepio.volume(made) == pytest.approx(1000.0)
    monkeypatch.setattr(stepio, "INSIDE_OUT", False)
    was = saved(made, str(tmp_path / "off.step"))
    assert was["volume"] == pytest.approx(-1000.0) and was["sound"]         # (the fault: right in memory, turned in the file, and called sound)
    monkeypatch.setattr(stepio, "INSIDE_OUT", True)
    now = saved(made, str(tmp_path / "on.step"))
    assert now["volume"] == pytest.approx(1000.0) and now["sound"] and now["ok"] and now["shells"] == 1 and now["faces"] == 6


def test_a_file_that_is_inside_out_is_not_sound(tmp_path, monkeypatch):
    path = str(tmp_path / "turned.step")
    stepio.write_step(solid(faces(box()), flake()), path, product_name="made")       # (straight to the file, past the cure)
    for switch, sound in ((False, True), (True, False)):
        monkeypatch.setattr(stepio, "INSIDE_OUT", switch)
        check = stepio.final_word(stepio.verify_step(path, expected_solids=1, mesh_volume=1000.0), path)
        assert check["volume"] == pytest.approx(-1000.0) and check["sound"] is sound
    assert check["valid"] is False and any(i["code"] == "not_sound" and "inside out" in i["message"] for i in check["issues"])


def test_a_good_body_doesnt_hide_a_turned_one(tmp_path, on):
    path = str(tmp_path / "two.step")
    stepio.write_step(make_compound([box((50, 0, 0), 20.0), solid(faces(box()), flake())]), path, product_name="made")       # (straight to the file, past the cure)
    check = stepio.final_word(stepio.verify_step(path, expected_solids=2, mesh_volume=9000.0), path)
    assert check["volume"] == pytest.approx(7000.0) and check["inside_out"] == 1 and not check["sound"]
    assert any("1 of its 2 solids is inside out" in i["message"] for i in check["issues"])


def test_what_has_no_flake_comes_back_as_it_is(tmp_path, on):
    inner = [f.Reversed() for f in faces(box((3, 3, 3), 4.0))]
    hollow, two = solid(faces(box()), inner), solid(faces(box()), faces(box((20, 0, 0))))
    thin = solid(faces(box()), faces(BRepPrimAPI_MakeBox(gp_Pnt(20, 0, 0), 5.0, 5.0, 1e-4).Shape()))
    for shape in (box(), hollow, two, thin, make_compound([box(), box((20, 0, 0))]), _shell_of(flake())):
        got, n = stepio.without_flakes(shape)
        assert got is shape and n == 0
    check = saved(hollow, str(tmp_path / "hollow.step"), mesh=936.0)
    assert check["volume"] == pytest.approx(1000.0 - 64.0) and check["shells"] == 2 and check["inside_out"] == 0 and check["sound"]


def test_the_flake_goes_whichever_shell_comes_first(on):
    for shape in (solid(flake(), faces(box())), make_compound([box((20, 0, 0)), solid(faces(box()), flake())])):
        got, n = stepio.without_flakes(shape)
        assert n == 2 and stepio.volume(got) == pytest.approx(stepio.volume(shape)) and stepio.is_valid(got)
        assert stepio.shape_stats(got)["solids"] == stepio.shape_stats(shape)["solids"]


@pytest.mark.parametrize("switch", [False, True])
def test_a_file_that_reads_back_inside_out_is_mended(tmp_path, monkeypatch, switch):
    """A fin joined to the body becomes a shell of its own only in the file, so the first save is turned; reading it and saving again mends it, if that is allowed to count."""
    monkeypatch.setattr(stepio, "INSIDE_OUT", switch)
    path, made = str(tmp_path / "turned.step"), solid(faces(box()), flake())
    stepio.write_step(made, path, product_name="made")
    verify = lambda p: stepio.verify_step(p, expected_solids=1, mesh_volume=1000.0)
    items, check, done = repair.repair([(made, None)], path, verify(path), pipeline._step_writer("made", "mm", NULL), verify, 0.01)
    assert (bool(done), check["volume"] > 0, stepio.volume(stepio.read_step(path)) > 0) == (switch,) * 3
    if switch:
        kept = stepio.shape_stats(items[0][0])
        assert (kept["solids"], kept["shells"], kept["faces"], check["faces"]) == (1, 1, 6, 6)


def test_a_mended_file_must_still_be_the_same_shape(monkeypatch):
    turned = {"issues": [{"code": "inside_out", "level": "warning"}], "solids": 1, "volume": -1000.0, "valid": True}
    good = {"issues": [], "solids": 1, "valid": True}
    for switch, volume, better in ((True, 1000.5, True), (True, 990.0, False), (True, -1000.0, True), (False, 1000.0, False)):
        monkeypatch.setattr(stepio, "INSIDE_OUT", switch)
        assert repair._better(dict(good, volume=volume), turned) is better


def test_a_solid_of_nothing_but_a_flake_is_left_to_the_other_checks(on):
    only = solid(flake())
    assert stepio.without_flakes(only) == (only, 0)
