"""What a user asks for beside CAD faces, held against the saved file, read back: pieces that overlap or touch joined into one solid ("Merge overlapping pieces",
"Merge touching parts"), and tiny loose pieces kept ("Remove tiny floating pieces" off). The app's mesh check said "Merged them into one solid" over a STEP file of
two, and the tiny piece was gone without a word. Nothing changes for a file whose user asked for neither."""
import io
import json
import zipfile
from collections import Counter

import manifold3d as m3
import numpy as np
import pytest

import mms2c  # noqa: F401
from mms2c import merged
from mmm import meshio, pipeline, stepio
from mmm.report import NULL, Reporter

from test_thread_placed import _bolt, _cyl, _raw

OVERLAP, TOUCH, KEEP = {"merge_overlaps": True}, {"touching_parts": "merge"}, {"remove_debris": False}


def _box(x, y, z, at=(0, 0, 0)):
    return m3.Manifold.cube((x, y, z)).translate(at)


def _soup(*pieces):
    return np.concatenate([V[F] for V, F in map(_raw, pieces)])


def _stl(path, T):
    merged._write_stl(path, T.reshape(-1, 3), np.arange(3 * len(T)).reshape(-1, 3))
    return str(path)


def _obj(path, T):
    path.write_text("".join("v %.6f %.6f %.6f\n" % tuple(p) for p in T.reshape(-1, 3)) + "".join("f %d %d %d\n" % (3 * i + 1, 3 * i + 2, 3 * i + 3) for i in range(len(T))))
    return str(path)


def _3mf(path, *pieces, one=True):
    """The pieces as parts of one object, or as objects of their own."""
    held = "".join(f'<object id="{i}" type="model" name="p{i}"><mesh><vertices>' + "".join('<vertex x="%.7g" y="%.7g" z="%.7g"/>' % tuple(p) for p in V) + "</vertices><triangles>"
                   + "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(t) for t in F) + "</triangles></mesh></object>" for i, (V, F) in enumerate(map(_raw, pieces), 1))
    ids, n = range(1, len(pieces) + 1), len(pieces) + 1
    if one:
        held += f'<object id="{n}" type="model"><components>' + "".join(f'<component objectid="{i}"/>' for i in ids) + "</components></object>"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("3D/3dmodel.model", '<model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
                   f"<resources>{held}</resources><build>" + "".join(f'<item objectid="{i}"/>' for i in ([n] if one else ids)) + "</build></model>")
    return str(path)


def _kinds(shape):
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    n, e = Counter(), TopExp_Explorer(shape, TopAbs_FACE)
    while e.More():
        n[str(BRepAdaptor_Surface(TopoDS.Face(e.Current())).GetType()).rsplit("_", 1)[-1]] += 1
        e.Next()
    return dict(n)


def _convert(src, tmp_path, preset="cad", **asked):
    """(the result, the saved file read back, its solids, what the user was told)"""
    out, said = str(tmp_path / "out.step"), io.StringIO()
    res = merged.convert_file(src, out, 0.7, Reporter(json_mode=True, stream=said), preset, pipeline.Options(preset=preset, **asked))
    told = [json.loads(line) for line in said.getvalue().splitlines()]
    assert [e["event"] for e in told].count("result") == 1
    shape = stepio.read_step(out)
    return res, shape, stepio.shape_stats(shape)["solids"], [str(e.get("message") or e.get("stage")) for e in told]


CUBES = _box(10, 10, 10), _box(10, 10, 10, (5, 5, 0))
SIDE = _box(10, 10, 10), _box(10, 10, 10, (10, 0, 0))
PIPES = _cyl(6, -20, 20), _cyl(4, 0, 20).rotate((90, 0, 0))


@pytest.mark.parametrize("make, asked, faces, volume", [
    (lambda p: _stl(p / "a.stl", _soup(*CUBES)), OVERLAP, {"Plane": 10}, 1750),
    (lambda p: _stl(p / "a.stl", _soup(*PIPES)), OVERLAP, {"Plane": 3, "Cylinder": 2}, None),
    (lambda p: _obj(p / "a.obj", _soup(*PIPES)), OVERLAP, {"Plane": 3, "Cylinder": 2}, None),
    (lambda p: _3mf(p / "a.3mf", *SIDE), TOUCH, {"Plane": 6}, 2000),
    (lambda p: _3mf(p / "a.3mf", *SIDE), {**TOUCH, "split": True}, {"Plane": 6}, 2000),
    (lambda p: _3mf(p / "a.3mf", *PIPES), {**TOUCH, "unit": "in"}, {"Plane": 3, "Cylinder": 2}, None),
    (lambda p: _3mf(p / "a.3mf", *SIDE, one=False), {**TOUCH, "layout": "plate"}, {"Plane": 6}, 2000)],
    ids=["stl cubes", "stl pipes", "obj pipes", "3mf", "3mf split", "3mf pipes, unit in", "3mf plate"])
def test_one_solid_where_it_is_asked_for(tmp_path, make, asked, faces, volume):
    src = make(tmp_path)
    res, shape, solids, told = _convert(src, tmp_path, **asked)
    assert solids == res["solids"] == 1 and res["valid"] and res["fidelity"]["ok"] and _kinds(shape) == faces
    if volume is None:      # (a round's own volume is more than its mesh's, which stands inside it)
        volume = 5245.4
        assert res["mesh_volume"] == pytest.approx((PIPES[0] + PIPES[1]).volume(), rel=1e-5)
    assert stepio.volume(shape) == pytest.approx(volume, rel=1e-4)
    assert any("into one solid" in m for m in told)


@pytest.mark.parametrize("make, asked", [
    (lambda p: _stl(p / "a.stl", _soup(*CUBES)), {}), (lambda p: _3mf(p / "a.3mf", *SIDE), {}), (lambda p: _3mf(p / "a.3mf", *SIDE), {"touching_parts": "split"}),
    (lambda p: _3mf(p / "a.3mf", *SIDE, one=False), TOUCH), (lambda p: _stl(p / "a.stl", _soup(CUBES[0], _box(4, 4, 4, (30, 0, 0)))), OVERLAP)],
    ids=["stl", "3mf", "3mf split", "objects side by side", "apart"])
def test_two_solids_where_it_is_not(tmp_path, make, asked):
    """"""
    res, shape, solids, told = _convert(make(tmp_path), tmp_path, **asked)
    assert solids == res["solids"] == 2 and _kinds(shape) == {"Plane": 12} and not any("into one solid." in m for m in told)


@pytest.mark.parametrize("third, volume", [(_box(10, 10, 10, (10, 0, 0)), 2750), (_box(10, 6, 6, (10, 2, 2)), 2110), (_box(3, 3, 3, (6, 6, 3)), 1777)],
                         ids=["a whole wall", "part of a wall", "inside"])
def test_a_piece_that_overlaps_nothing_stays_a_solid_of_its_own(tmp_path, third, volume):
    """The mesh check took the wall between two bodies that touch for one left inside a part, and made them one, before it looked for overlaps."""
    res, shape, solids, _ = _convert(_stl(tmp_path / "a.stl", _soup(CUBES[0], _box(10, 10, 10, (-5, -5, 0)), third)), tmp_path, **OVERLAP)
    assert solids == res["solids"] == 2 and res["valid"] and stepio.volume(shape) == pytest.approx(volume) and set(_kinds(shape)) == {"Plane"}


def test_a_piece_the_overlap_test_cannot_read_is_joined_too(tmp_path):
    """Its walls face the wrong way in one place, so no solid could be made of it before it was mended: that is no sign that it overlaps nothing."""
    from mmm import meshcheck
    third = _soup(_box(10, 10, 10, (8, 8, 0)))
    third[0] = third[0][::-1]
    T = np.concatenate([_soup(CUBES[0], _box(10, 10, 10, (-5, -5, 0))), third])
    assert len(meshcheck.overlapping_bodies(meshcheck.prepare_part(T)[0])[0]) == 3
    assert merged._aside(T, True)[1] is None
    res, shape, solids, _ = _convert(_stl(tmp_path / "a.stl", T), tmp_path, **OVERLAP)
    assert solids == res["solids"] == 1 and res["valid"] and stepio.volume(shape) == pytest.approx(3000 - 250 - 40)


@pytest.mark.parametrize("words, asked", [
    ([], None), (["--merge-overlaps"], {"merge_overlaps": True}), (["--touching-parts", "merge"], {"touching_parts": "merge"}), (["--keep-debris"], {"remove_debris": False})],
    ids=["none", "overlaps", "touching", "tiny"])
def test_the_command_line_hands_the_wish_on(tmp_path, monkeypatch, words, asked):
    got = []
    monkeypatch.setattr(merged, "convert_file", lambda src, out, quality, report, preset, base: got.append(base) or {"valid": True})
    merged.main([str(tmp_path / "a.stl"), "--json", *words])
    usual = pipeline.Options().__dict__
    assert (got[0] is None) if asked is None else {k: v for k, v in got[0].__dict__.items() if v != usual[k]} == asked


def test_a_file_without_the_wish_goes_the_way_it_went(tmp_path, monkeypatch):
    monkeypatch.setattr(merged, "_convert_joined", lambda *a: pytest.fail("asked"))
    monkeypatch.setattr(merged.placed, "convert", lambda *a: "as before")
    src = _stl(tmp_path / "a.stl", _soup(*CUBES))
    for base in (None, pipeline.Options(), pipeline.Options(touching_parts="split")):
        assert merged.convert_file(src, str(tmp_path / "out.step"), None, NULL, "cad", base) == "as before"


def test_a_thread_on_a_piece_is_still_placed(tmp_path):
    res, shape, solids, _ = _convert(_stl(tmp_path / "a.stl", _soup(_bolt(), _box(30, 30, 4, (-15, -15, -5)))), tmp_path, **OVERLAP)
    assert solids == 1 and [t["size"] for t in res["threads"]["found"]] == ["M8 x 1.25"] and res["fidelity"]["ok"]


def _dome(at, n=48, rings=8):
    """An open cap of a ball of 6: a surface with a rim, no solid."""
    a, b = np.linspace(0, 2 * np.pi, n + 1)[:-1], np.linspace(0, 0.45 * np.pi, rings + 1)[1:]
    V = np.array([[0, 0, 6.0]] + [[6 * np.sin(q) * np.cos(p), 6 * np.sin(q) * np.sin(p), 6 * np.cos(q)] for q in b for p in a]) + at
    on = lambda i, j: 1 + i * n + j % n
    F = [[0, on(0, j), on(0, j + 1)] for j in range(n)]
    F += [t for i in range(rings - 1) for j in range(n) for t in ([on(i, j), on(i + 1, j), on(i, j + 1)], [on(i, j + 1), on(i + 1, j), on(i + 1, j + 1)])]
    return V[np.array(F)]


@pytest.mark.parametrize("at", [(40, 5, 0), (3, 3, 7)], ids=["beside", "through the part"])
def test_a_loose_surface_is_neither_closed_nor_joined(tmp_path, at):
    """The mesh check closes an open piece before it looks for overlaps: a construction face through the part would become a solid, and then a bump on it."""
    res, shape, solids, told = _convert(_stl(tmp_path / "a.stl", np.concatenate([_soup(*CUBES), _dome(at)])), tmp_path, **OVERLAP)
    assert solids == 1 and res["shells"] == 2 and _kinds(shape) == {"Plane": 10, "Sphere": 1} and res["mesh_volume"] == pytest.approx(1750)
    assert any("Loose surface 1" in m for m in told)


def test_what_was_mended_before_joining_is_told(tmp_path):
    res, _, solids, _ = _convert(_stl(tmp_path / "a.stl", _soup(*CUBES)[1:]), tmp_path, **OVERLAP)
    assert solids == 1 and res["mesh_volume"] == pytest.approx(1750)
    assert len(res["mesh_check"]["repairs"]) == 1 and "1 hole in the surface" in res["mesh_check"]["repairs"][0]


@pytest.mark.parametrize("why", ["fails", "can't"])
def test_where_the_pieces_cannot_be_joined_the_user_is_told(tmp_path, monkeypatch, why):
    real = meshio.load_and_prepare

    def load(path, **kw):
        if why == "fails":
            raise meshio.MeshError("made to fail")
        bodies, info = real(path, **kw)
        info.joined = 0
        return bodies, info

    monkeypatch.setattr(meshio, "load_and_prepare", load)
    _, _, solids, told = _convert(_stl(tmp_path / "a.stl", _soup(*CUBES)), tmp_path, **OVERLAP)
    assert solids == 2 and sum("they stay separate solids" in m for m in told) == 1


@pytest.mark.parametrize("beside", [(), (_box(3, 3, 3, (30, 0, 0)),)], ids=["alone", "beside another"])
@pytest.mark.parametrize("write", ["stl", "3mf"])
@pytest.mark.parametrize("second, clasp", [(_box(10, 10, 10, (10, 10, 0)), _box(6, 6, 6, (7, 7, 7))), (_box(10, 10, 10, (10, 10, 10)), _box(6, 6, 8, (2, 7, 6)) + _box(10, 6, 4, (2, 7, 11)))],
                         ids=["along an edge", "at a corner"])
def test_a_joined_part_that_touches_itself_is_one_solid(tmp_path, second, clasp, write, beside):
    """Two blocks that only touch, along an edge or at a corner, held together by a third. The corners there are one in value and two in number, and a file has no
    numbers: read from the joined copy, the mesh had edges of four triangles, and a mount with 188 such corners came out as open surfaces."""
    pieces = CUBES[0], second, clasp, *beside
    src = _stl(tmp_path / "a.stl", _soup(*pieces)) if write == "stl" else _3mf(tmp_path / "a.3mf", *pieces)
    whole = m3.Manifold.batch_boolean(list(pieces), m3.OpType.Add).volume()
    res, shape, solids, told = _convert(src, tmp_path, **(OVERLAP if write == "stl" else TOUCH))
    assert solids == 1 + len(beside) and res["valid"] and stepio.volume(shape) == pytest.approx(whole, rel=1e-6) and set(_kinds(shape)) == {"Plane"}, told
    assert not any("stay separate" in m for m in told)


@pytest.mark.parametrize("write", ["stl", "3mf"])
def test_the_joined_mesh_is_taken_where_our_repair_cannot_close_its_copy(tmp_path, monkeypatch, write):
    """As with the mount: our repair takes triangles out of the copy and leaves edges of three; the check, reading the copy again, does no better."""
    def of_the_copy(path):
        return "mms2c_joined_" in str(path)

    prepare, load, front, seen = merged.convert.prepare, meshio.load_and_prepare, merged._mended, []

    def mended(path, *a, **k):
        seen.append(of_the_copy(path))
        return front(path, *a, **k)

    def spoils(source, *a, **k):
        got = prepare(source, *a, **k)
        if k.get("mesh_only") and seen[-1]:
            got.groups[0] = got.groups[0][1:]
            got.info["mesh_left"] = ["3 edges shared by three or more triangles"]
        return got

    def reads(path, **k):
        if of_the_copy(path):
            raise meshio.MeshError("read again")
        return load(path, **k)

    monkeypatch.setattr(merged, "_mended", mended)
    monkeypatch.setattr(merged.convert, "prepare", spoils)
    monkeypatch.setattr(meshio, "load_and_prepare", reads)
    src = _stl(tmp_path / "a.stl", _soup(*CUBES)) if write == "stl" else _3mf(tmp_path / "a.3mf", *CUBES)
    res, shape, solids, told = _convert(src, tmp_path, **(OVERLAP if write == "stl" else TOUCH))
    assert seen == [True] and solids == 1 and res["valid"] and _kinds(shape) == {"Plane": 10} and stepio.volume(shape) == pytest.approx(1750)
    assert "The joined mesh touches itself, and is used as it was joined" in told


@pytest.mark.parametrize("why", ["not closed", "no solid", "errors", "no file"])
@pytest.mark.parametrize("write", ["stl", "3mf"])
def test_a_wish_that_fails_leaves_the_file_as_without_it(tmp_path, monkeypatch, write, why):
    """A mount of 15 pieces, 15 solids without merging, came out as two open surfaces with it."""
    pieces, asked = (CUBES, OVERLAP) if write == "stl" else (SIDE, TOUCH)
    make = lambda p: _stl(p / "a.stl", _soup(*pieces)) if write == "stl" else _3mf(p / "a.3mf", *pieces)
    (tmp_path / "plain").mkdir()
    plain = _convert(make(tmp_path / "plain"), tmp_path / "plain")
    usual, tries = merged._convert_usual, []

    def joined_fails(path, out, quality, report, preset, base, *rest):
        tries.append(base.open_before)
        if base.open_before is None:
            return usual(path, out, quality, report, preset, base, *rest)
        if why == "no file":
            raise pipeline.ConversionError("made to fail")
        if why == "not closed":     # (our repair opens the copy up: a triangle short)
            monkeypatch.setattr(merged, "bodies_from", lambda *a: [_open(b) for b in bodies_from(*a)])
        res = usual(path, out, quality, merged._Withheld(report), preset, base, *rest)
        res.update({"no solid": {"solids": 0, "valid": False}, "errors": {"valid": False}}.get(why, {}))
        report.warn("a word on a file that is not kept")
        report.result(res)
        return res

    def _open(body):
        body.shells[0] = meshio.Shell(body.shells[0].V, body.shells[0].F[1:])
        return body

    bodies_from = merged.bodies_from
    monkeypatch.setattr(merged, "_convert_usual", joined_fails)
    usual_again = merged.placed.convert

    def once_more(*a, **k):
        monkeypatch.setattr(merged, "bodies_from", bodies_from)
        return usual_again(*a, **k)

    monkeypatch.setattr(merged.placed, "convert", once_more)
    res, shape, solids, told = _convert(make(tmp_path), tmp_path, **asked)
    assert len(tries) == 2 and tries[0] == 0 and tries[1] is None
    assert solids == res["solids"] == 2 and res["valid"] and _kinds(shape) == _kinds(plain[1])
    assert sum("so they stay separate solids" in m for m in told) == 1 and not any("not kept" in m or "merged them" in m for m in told)
    text = [(d / "out.step").read_text().split("DATA;")[1] for d in (tmp_path, tmp_path / "plain")]
    assert text[0] == text[1]       # (the very file that no wish gives)


@pytest.mark.parametrize("write", ["stl", "3mf"])
@pytest.mark.parametrize("asked, want", [({}, 1), (KEEP, 2)], ids=["removed", "kept"])
def test_a_tiny_piece_stays_where_the_user_keeps_them(tmp_path, write, asked, want):
    pieces = _box(100, 100, 100), _box(0.3, 0.3, 0.3, (150, 0, 0))
    src = _stl(tmp_path / "a.stl", _soup(*pieces)) if write == "stl" else _3mf(tmp_path / "a.3mf", *pieces)
    res, shape, solids, _ = _convert(src, tmp_path, **asked)
    assert solids == want and res["valid"] and stepio.volume(shape) == pytest.approx(1e6 + (want - 1) * 0.027, abs=1e-4)


@pytest.mark.parametrize("asked, told_of", [({}, 0), (KEEP, 1)], ids=["removed", "kept"])
def test_a_scrap_that_is_no_solid_is_left_out_and_told_of(tmp_path, asked, told_of):
    scrap = np.array([[[150, 0, 0], [150.2, 0, 0], [150, 0.2, 0]]], float)
    res, _, solids, told = _convert(_stl(tmp_path / "a.stl", np.concatenate([_soup(_box(100, 100, 100)), scrap])), tmp_path, **asked)
    assert solids == res["shells"] == 1 and res["valid"] and sum("encloses no volume" in m for m in told) == told_of
