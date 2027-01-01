# New file 2027-01-01 for Mesh-Mix-S2C's merged engine (AGPL-3.0) (DESIGN_CORNER_PARTED).
"""mmm/cornerparted.py: a face is drawn as a hole when two of its borders cross beside the corner they share; the corner is parted in two where they cross. The block here is made for it: a slab of
10 x 10 x 4 whose top has one side drawn as a curve that leaves its corner on the wrong side of its neighbour, crosses it a tenth further on, and is the wall's upper border too. Its volume is known."""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import mms2c  # noqa: E402,F401
from mmm import cornerparted, stepio  # noqa: E402

LOOSE = 0.125           # the tolerance of the drawn border's two corners, which hides the loop while the part is built


class Report:
    def __init__(self):
        self.said, self.notes = [], []

    def note(self, text):
        self.notes.append(text)

    def log(self, text, **_):
        self.said.append(text)

    warn = log


def _line(a, b):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge

    return BRepBuilderAPI_MakeEdge(a, b).Edge()


def _corner(x, y, z):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
    from OCP.gp import gp_Pnt

    return BRepBuilderAPI_MakeVertex(gp_Pnt(float(x), float(y), float(z))).Vertex()


def _through(points, a, b):
    """An edge from corner a to corner b on a curve through the points."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
    from OCP.GeomAPI import GeomAPI_Interpolate
    from OCP.collections import HArray1_gp_Pnt
    from OCP.gp import gp_Pnt

    row = HArray1_gp_Pnt(1, len(points))
    for i, p in enumerate(points, 1):
        row.SetValue(i, gp_Pnt(*map(float, p)))
    fit = GeomAPI_Interpolate(row, False, 1e-9)
    fit.Perform()
    return BRepBuilderAPI_MakeEdge(fit.Curve(), a, b).Edge()


def _face(surface, edges):
    """A face of the surface inside the edges, each given with the way it is walked (True: as it was made)."""
    from OCP.BRep import BRep_Builder
    from OCP.ShapeFix import ShapeFix_Edge
    from OCP.TopoDS import TopoDS, TopoDS_Face, TopoDS_Wire

    B, f, w = BRep_Builder(), TopoDS_Face(), TopoDS_Wire()
    B.MakeFace(f, surface, 1e-7)
    B.MakeWire(w)
    for e, fwd in edges:
        ShapeFix_Edge().FixAddPCurve(e, f, False, 1e-7)
        B.Add(w, e if fwd else TopoDS.Edge(e.Reversed()))
    w.Closed(True)
    B.Add(f, w)
    return f


def _block(dip=0.05, through=None):
    """The slab. The upper border of its side from (10, 0) to (10, 10) leaves the corner towards y < 0 and comes back over the front side's 2 dip further on: with dip 0 it is straight.
    through: other points for it to pass."""
    from OCP.BRep import BRep_Builder, BRep_Tool
    from OCP.BRepLib import BRepLib
    from OCP.Geom import Geom_Plane, Geom_TrimmedCurve
    from OCP.GeomFill import GeomFill
    from OCP.ShapeFix import ShapeFix_ShapeTolerance
    from OCP.TopoDS import TopoDS_Shell, TopoDS_Solid
    from OCP.gp import gp_Dir, gp_Pnt

    lo = [_corner(x, y, 0) for x, y in ((0, 0), (10, 0), (10, 10), (0, 10))]
    up = [_corner(x, y, 4) for x, y in ((0, 0), (10, 0), (10, 10), (0, 10))]
    low = [_line(lo[k], lo[(k + 1) % 4]) for k in range(4)]
    top = [_line(up[k], up[(k + 1) % 4]) for k in range(4)]
    posts = [_line(lo[k], up[k]) for k in range(4)]
    if dip:
        top[1] = _through(through or [(10, 0, 4), (10 - dip, -dip / 4, 4), (10 - 2 * dip, 0, 4), (10 - 2 * dip, dip, 4), (10 - dip, 2, 4), (10, 5, 4), (10, 10, 4)], up[1], up[2])
    plane = lambda p, n: Geom_Plane(gp_Pnt(*p), gp_Dir(*n))
    bow = GeomFill.Surface_s(Geom_TrimmedCurve(BRep_Tool.Curve_s(low[1], 0.0, 1.0), 0.0, 10.0), BRep_Tool.Curve_s(top[1], 0.0, 1.0)) if dip else plane((10, 0, 0), (1, 0, 0))
    walls = [plane((0, 0, 0), (0, -1, 0)), bow, plane((0, 10, 0), (0, 1, 0)), plane((0, 0, 0), (-1, 0, 0))]
    faces = [_face(plane((0, 0, 4), (0, 0, 1)), [(e, True) for e in top]), _face(plane((0, 0, 0), (0, 0, -1)), [(e, False) for e in reversed(low)])]
    faces += [_face(walls[k], [(low[k], True), (posts[(k + 1) % 4], True), (top[k], False), (posts[k], False)]) for k in range(4)]
    B, shell, solid = BRep_Builder(), TopoDS_Shell(), TopoDS_Solid()
    B.MakeShell(shell)
    for f in faces:
        B.Add(shell, f)
    shell.Closed(True)
    B.MakeSolid(solid)
    B.Add(solid, shell)
    BRepLib.SameParameter_s(solid, 1e-6, True)
    ShapeFix_ShapeTolerance().SetTolerance(solid, 1e-6)
    if dip:
        B.UpdateVertex(up[1], LOOSE)
        B.UpdateVertex(up[2], LOOSE)
    return solid


def _saved(shape, path, report=None, verify=None):
    """(the items, the check and the report after the last step, the file's bytes before it)"""
    report, items = report or Report(), [(shape, None)]

    def write(its, p):
        stepio.write_step(its[0][0], p)

    def plain(p):
        return stepio.verify_step(p, expected_solids=1, mesh_volume=abs(stepio.volume(shape)))
    write(items, path)
    was, check = open(path, "rb").read(), plain(path)
    got = cornerparted.mended_file(items, path, check, write, verify or plain, report)
    return *got[:2], report, was


def _tops(shape):
    """The areas of the faces at z 4."""
    return [abs(stepio.area(f)) for f in cornerparted._faces(shape) if abs(cornerparted._middle(f)[2] - 4) < 1e-6]


def _laid(shape, d=14.7 * 0.0015):
    """(the area the mesher lays on each face, the face's own), at the fineness of the app's preview"""
    from OCP.BRep import BRep_Tool
    from OCP.TopLoc import TopLoc_Location

    from mmm import meshguard

    meshguard.mesh(shape, d, False, 0.35, True)
    out = []
    for f in cornerparted._faces(shape):
        t, a = BRep_Tool.Triangulation_s(f, TopLoc_Location()), 0.0
        if t is not None:
            P = np.array([t.Node(i).Coord() for i in range(1, t.NbNodes() + 1)])
            T = np.array([t.Triangle(i).Get() for i in range(1, t.NbTriangles() + 1)]) - 1
            a = float(np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1).sum() / 2)
        out.append((a, abs(stepio.area(f))))
    return out


@pytest.fixture(scope="module")
def mended(tmp_path_factory):
    path = str(tmp_path_factory.mktemp("parted") / "block.step")
    shape = _block()
    return (shape, path, *_saved(shape, path))


def test_the_block_has_the_fault_it_is_made_for(tmp_path):
    path = str(tmp_path / "block.step")
    stepio.write_step(_block(), path)
    shape = stepio.read_step(path)
    bare = [f for f, _ in cornerparted.bare_faces(shape)]
    assert stepio.is_valid(shape) and len(bare) == 1 and abs(cornerparted._middle(bare[0])[2] - 4) < 1e-6
    assert [a for a, own in _laid(shape) if own > 50].count(0.0) == 1           # (the hole a viewer draws: the whole top)
    crossings = cornerparted._crossings_of(bare[0])
    assert len(crossings) == 1 and np.allclose(crossings[0]["corner"], (10, 0, 4)) and 0.05 < crossings[0]["wide"] < 0.4


def test_the_hole_is_filled_and_the_solid_stays_whole(mended):
    shape, path, items, check, report, was = mended
    got = stepio.read_step(path)
    assert cornerparted.bare_faces(got) == []
    assert check["valid"] and check["sound"] and check["faces"] == 6 and not check["open_edges"] and check["volume"] == stepio.verify_step(path, 1, 400.0)["volume"]
    assert all(abs(a / own - 1) < 1e-2 for a, own in _laid(got))                # (each face is laid whole, and with what is its own)
    assert len(report.said) == 1 and "would have been drawn as a hole" in report.said[0]
    assert sorted(os.listdir(os.path.dirname(path))) == ["block.step"]          # (no file left beside it)


def test_nothing_moves(mended):
    shape, path, items, check, report, was = mended
    got = stepio.read_step(path)
    before = {tuple(np.round(cornerparted._middle(f), 1)): abs(stepio.area(f)) for f in cornerparted._faces(shape)}
    after = {tuple(np.round(cornerparted._middle(f), 1)): abs(stepio.area(f)) for f in cornerparted._faces(got)}
    assert before.keys() == after.keys() and all(abs(after[k] - before[k]) < 0.05 for k in before)
    assert abs(stepio.volume(got) - stepio.volume(shape)) < 0.05
    edges = lambda s: len({hash(e) for f in cornerparted._faces(s) for e in cornerparted._edges(f)})
    assert (edges(shape), edges(items[0][0]), edges(got)) == (12, 13, 13)       # (one border cut in two)


def test_the_shape_handed_in_is_not_changed(mended):
    shape, path, items, check, report, was = mended
    again = path + ".again.step"
    try:
        stepio.write_step(shape, again)
        assert len(cornerparted.bare_faces(stepio.read_step(again))) == 1 and not items[0][0].IsPartner(shape)
    finally:
        os.remove(again)


def test_a_part_without_a_hole_keeps_its_file_byte_for_byte(tmp_path):
    path, shape = str(tmp_path / "plain.step"), _block(dip=0)
    asked = []
    items, check, report, was = _saved(shape, path, verify=lambda p: asked.append(p))
    assert items[0][0] is shape and open(path, "rb").read() == was and not report.said and not asked


@pytest.mark.parametrize("worse", [{"open_edges": 3}, {"valid": False}, {"sound": False}, {"faces": 7}, {"solids": 0}, {"issues": [{"code": "volume", "level": "warning", "message": ""}]}])
def test_a_file_that_checks_worse_is_not_taken(tmp_path, worse):
    path, shape = str(tmp_path / "block.step"), _block()
    items, check, report, was = _saved(shape, path, verify=lambda p: {**stepio.verify_step(p, expected_solids=1, mesh_volume=400.0), **worse})
    assert items[0][0] is shape and open(path, "rb").read() == was and check["valid"] and check["faces"] == 6
    assert len(report.said) == 1 and "may draw a hole there: at (4.99" in report.said[0]
    assert os.listdir(tmp_path) == ["block.step"]


def test_a_fault_in_the_middle_leaves_the_file_as_it_was(tmp_path):
    path, shape = str(tmp_path / "block.step"), _block()

    def breaks(p):
        raise RuntimeError("the disk is full")
    items, check, report, was = _saved(shape, path, verify=breaks)
    assert items[0][0] is shape and "stopped early (the disk is full)" in report.said[0] and "may draw a hole" in report.said[1]
    now = open(path, "rb").read()
    stepio.write_step(shape, path + ".again.step")
    assert now.split(b"DATA;")[1] == open(path + ".again.step", "rb").read().split(b"DATA;")[1]
    os.remove(path + ".again.step")
    assert os.listdir(tmp_path) == ["block.step"]


def _turn(shape, bare):
    return cornerparted._Turn([(shape, None)], {}, [(f, frozenset((0,))) for f in bare], None, {}, 0)


def test_another_face_that_goes_bare_is_told():
    solid = _block()
    face = {tuple(np.round(cornerparted._middle(f), 0)): f for f in cornerparted._faces(solid)}
    lid, floor, wall = face[5, 5, 4], face[5, 5, 0], face[10, 5, 2]
    was = cornerparted._Was(solid, _turn(solid, [lid]))
    once = frozenset((0,))
    assert was.same(solid, []) and was.same(solid, [(lid, frozenset((0, 2)))])
    assert not was.same(solid, [(floor, once)]) and not was.same(solid, [(lid, once), (wall, once)])        # (the floor is a plane too, and the wall has two corners of the lid's)


def test_what_counts_in_a_hole():
    solid = _block()
    lid = next(f for f in cornerparted._faces(solid) if cornerparted._middle(f)[2] > 4 - 1e-6)
    row = [(0, 1), (0,), (2,), ()]                                              # (the settings at which the lid is bare, the worst first: our preview's and FreeCAD's come before the fine one)
    was = cornerparted._Was(solid, cornerparted._Turn([(solid, None)], {}, [(lid, frozenset((0, 1)))], None, {}, 0))
    holes = [cornerparted._Turn([], {}, [(lid, frozenset(at))] if at else [], None, {}, 0).holes(was) for at in row]
    assert holes == sorted(holes, reverse=True) and len(set(holes)) == 4 and [h[2] for h in holes] == [False, False, True, False]


def test_a_part_that_has_moved_is_told():
    solid, other = _block(), _moved(_block(), 0.3, 0, 0)
    was = cornerparted._Was(solid, _turn(solid, [cornerparted._faces(solid)[0]]))
    assert was.same(solid, []) and not was.same(other, [])


def test_a_file_in_which_another_face_goes_bare_is_not_taken(tmp_path, monkeypatch):
    path, shape, real = str(tmp_path / "block.step"), _block(), cornerparted.bare_faces
    looks = []

    def look(s):
        looks.append(s)
        return real(s) if len(looks) == 1 else [(next(f for f in cornerparted._faces(s) if cornerparted._middle(f)[2] < 1e-6), frozenset((0,)))]      # (from the second look on it is the floor)
    monkeypatch.setattr(cornerparted, "bare_faces", look)
    items, check, report, was = _saved(shape, path)
    assert len(looks) == 2 and items[0][0] is shape and open(path, "rb").read() == was and "may draw a hole" in report.said[0]


def test_a_round_that_leaves_as_many_holes_is_not_taken(tmp_path, monkeypatch):
    path, shape, real, count = str(tmp_path / "block.step"), _block(), cornerparted.bare_faces, []
    lid = lambda s: next(f for f in cornerparted._faces(s) if cornerparted._middle(f)[2] > 4 - 1e-6)
    monkeypatch.setattr(cornerparted, "bare_faces", lambda s: count.extend([real(s)] * (not count)) or [(lid(s), count[0][0][1])])
    items, check, report, was = _saved(shape, path)
    assert items[0][0] is shape and open(path, "rb").read() == was and len(report.said) == 1 and "may draw a hole" in report.said[0]


def test_what_the_writer_states_is_of_the_file_that_stands(tmp_path):
    path, shape = str(tmp_path / "block.step"), _block()
    writes = []

    def verify(p):
        writes.append(dict(stepio.STATED))
        return {**stepio.verify_step(p, expected_solids=1, mesh_volume=400.0), "open_edges": 5 * (len(writes) > 1)}
    _saved(shape, path, verify=verify)
    assert len(writes) >= 1 and stepio.STATED == _stated(shape, str(tmp_path / "again.step"))


def _stated(shape, path):
    stepio.write_step(shape, path)
    return dict(stepio.STATED)


def test_a_full_disk_leaves_nothing_beside_the_file(tmp_path, monkeypatch):
    path, shape, real = str(tmp_path / "block.step"), _block(), stepio.write_step
    real(shape, path)
    was, check = open(path, "rb").read(), stepio.verify_step(path, expected_solids=1, mesh_volume=400.0)

    def full(items, p):
        open(p + ".part", "wb").write(b"half of a file")
        stepio.STATED["after"] = 1.0
        raise OSError(28, "No space left on device")
    said = dict(stepio.STATED)
    assert not cornerparted.mended_file([(shape, None)], path, check, full, None, Report())[2]
    assert os.listdir(tmp_path) == ["block.step"] and open(path, "rb").read() == was and stepio.STATED == said


WAVY = [(10, 0, 4), (9.7858, -0.0744, 3.9913), (9.8405, 0.0532, 4.0303), (9.654, 0.1936, 4.0306), (9.8, 2.0, 4.141), (10, 5, 4), (10, 10, 4)]


def _widest(shape):
    """The farthest any edge's curve on a face stands from its curve in space."""
    return max(cornerparted._gap(e, f, np.linspace(*sorted(cornerparted._ends(e)), 89)) for f in cornerparted._faces(shape) for e in cornerparted._edges(f))


def test_no_edge_comes_out_looser_than_the_corner_was(tmp_path, monkeypatch):
    # (a wavy border: the leftover stretch lies 0.06 from its new neighbour, and its curve there, once drawn, 0.23 off. The corner allows 0.125, and nothing in the file stood off more than 0.163)
    path, shape = str(tmp_path / "wavy.step"), _block(0.2, through=WAVY)
    items, check, report, was = _saved(shape, path)
    assert items[0][0] is shape and open(path, "rb").read() == was and "may draw a hole" in report.said[0]
    real = cornerparted._built
    monkeypatch.setattr(cornerparted, "_built", lambda *a: real(*a[:-2], 9.0, 9.0))
    items, check, report, was = _saved(shape, path)
    assert _widest(stepio.read_step(path)) > 0.2                                # (what the limit is there for)


def test_a_face_that_is_not_sound_is_not_used(tmp_path, monkeypatch):
    from mmm import meshguard

    path, shape = str(tmp_path / "block.step"), _block()
    monkeypatch.setattr(meshguard, "valid", lambda f: False)
    items, check, report, was = _saved(shape, path)
    assert items[0][0] is shape and open(path, "rb").read() == was and len(report.said) == 1


@pytest.mark.parametrize("key, worse", [("solids", 2), ("shells", 2), ("faces", 5), ("bad_faces", 1), ("open_edges", 1), ("open_shells", 1), ("ok", False), ("valid", False), ("sound", False),
                                         ("issues", [{"code": "gaps"}])])
def test_what_makes_a_file_worse(key, worse):
    old = {"solids": 1, "shells": 1, "faces": 6, "bad_faces": 0, "open_edges": 0, "open_shells": 0, "ok": True, "valid": True, "sound": True, "issues": []}
    assert cornerparted.better(old, old) and not cornerparted.better({**old, key: worse}, old)


def _row(n):
    from OCP.BRep import BRep_Builder
    from OCP.TopoDS import TopoDS_Compound

    row, B = TopoDS_Compound(), BRep_Builder()
    B.MakeCompound(row)
    for k in range(n):
        B.Add(row, _moved(_block(), 20 * k, 0, 0))
    return row


def _refusing(n, *bad):
    """A check that takes no file in which the lid of one of these blocks was touched; and how many files it saw."""
    seen = []

    def verify(p):
        shape, got = stepio.read_step(p), stepio.verify_step(p, expected_solids=n, mesh_volume=400.0 * n)
        seen.append(sorted(os.listdir(os.path.dirname(p))))
        corners = [c for f in cornerparted._faces(shape) if cornerparted._middle(f)[2] > 4 - 1e-6 for c in cornerparted._corners(f)]
        return {**got, "open_edges": got["open_edges"] + sum(not any(np.allclose(c, (20 * k + 10, 0, 4), atol=1e-6) for c in corners) for k in bad)}
    return verify, seen


def test_one_bad_corner_costs_only_itself(tmp_path):
    path = str(tmp_path / "row.step")
    verify, seen = _refusing(4, 2)
    items, check, report, was = _saved(_row(4), path, verify=verify)
    left = [cornerparted._middle(f)[0] for f, _ in cornerparted.bare_faces(stepio.read_step(path))]
    assert len(left) == 1 and 40 < left[0] < 50 and "3 face(s) would have been drawn as a hole" in report.said[0] and len(report.said) == 2
    assert max(map(len, seen)) <= 3 and os.listdir(tmp_path) == ["row.step"]    # (the file that stands, the best one and the one being tried: what has lost is gone at once)


def test_where_no_half_stands_nothing_more_is_tried(tmp_path):
    path = str(tmp_path / "row.step")
    verify, seen = _refusing(6, *range(6))
    items, check, report, was = _saved(_row(6), path, verify=verify)
    assert open(path, "rb").read() == was and len(seen) == 3 and report.notes == ["Mending 6 face(s) that other programs would show as holes"]


def test_a_fault_later_on_keeps_what_was_mended(tmp_path, monkeypatch):
    path, shape = str(tmp_path / "two.step"), _block(through=BOTH_ENDS)
    real, looks = cornerparted.bare_faces, []

    def look(s):        # (the first parting fills the lid at one of its settings, and the second can't be written)
        looks.append(s)
        return [(f, frozenset((0, 1)) if len(looks) == 1 else frozenset((1,))) for f, _ in real(s)]
    monkeypatch.setattr(cornerparted, "bare_faces", look)

    def verify(p):
        if len(looks) > 1:
            raise OSError(28, "No space left on device")
        return stepio.verify_step(p, expected_solids=1, mesh_volume=abs(stepio.volume(shape)))
    items, check, report, was = _saved(shape, path, verify=verify)
    edges = len({hash(e) for f in cornerparted._faces(stepio.read_step(path)) for e in cornerparted._edges(f)})
    assert edges == 13 and items[0][0] is not shape and check["valid"] and "stopped early" in report.said[0] and os.listdir(tmp_path) == ["two.step"]


def _moved(shape, *way):
    from OCP.TopLoc import TopLoc_Location
    from OCP.gp import gp_Trsf, gp_Vec

    t = gp_Trsf()
    t.SetTranslation(gp_Vec(*map(float, way)))
    return shape.Located(TopLoc_Location(t))


def _inside_out(solid):
    from OCP.BRep import BRep_Builder
    from OCP.TopoDS import TopoDS_Shell, TopoDS_Solid

    B, shell, out = BRep_Builder(), TopoDS_Shell(), TopoDS_Solid()
    B.MakeShell(shell)
    for f in cornerparted._faces(solid):
        B.Add(shell, f.Reversed())
    shell.Closed(True)
    B.MakeSolid(out)
    B.Add(out, shell)
    return out


def test_a_solid_that_the_writer_turns_round(tmp_path):
    from mmm.pipeline import outward_solids

    path, shape = str(tmp_path / "block.step"), _inside_out(_block())

    def write(its, p):
        stepio.write_step(outward_solids(its[0][0]), p)
    write([(shape, None)], path)
    plain = lambda p: stepio.verify_step(p, expected_solids=1, mesh_volume=400.0)
    assert stepio.volume(shape) < 0 < plain(path)["volume"]
    items, check, did = cornerparted.mended_file([(shape, None)], path, plain(path), write, plain, Report())
    assert did and check["valid"] and check["volume"] > 0 and cornerparted.bare_faces(stepio.read_step(path)) == [] and stepio.volume(items[0][0]) < 0


BOTH_ENDS = [(10, 0, 4), (9.95, -0.0125, 4), (9.9, 0, 4), (9.9, 0.05, 4), (9.95, 2, 4), (10, 5, 4), (9.98, 8, 4), (9.96, 9.98, 4), (9.96, 10, 4), (9.98, 10.005, 4), (10, 10, 4)]


def test_a_face_with_a_loop_at_two_corners(tmp_path):
    path, shape = str(tmp_path / "two.step"), _block(through=BOTH_ENDS)
    lid = next(f for f in cornerparted._faces(shape) if cornerparted._middle(f)[2] > 4 - 1e-6)
    wide = [c["wide"] for c in cornerparted._crossings_of(lid)]
    assert len(wide) == 2 and wide[0] > 1.5 * wide[1] > 0                       # (the widest goes first)
    written = []

    def verify(p):
        written.append(len({hash(e) for f in cornerparted._faces(stepio.read_step(p)) for e in cornerparted._edges(f)}))
        return stepio.verify_step(p, expected_solids=1, mesh_volume=abs(stepio.volume(shape)))
    items, check, report, was = _saved(shape, path, verify=verify)
    assert cornerparted.bare_faces(stepio.read_step(path)) == [] and check["valid"] and check["sound"] and written == [13, 14] and "(2 corner(s))" in report.said[0]


def test_a_border_that_crosses_its_neighbour_three_times():
    shape = _block(through=[(10, 0, 4), (9.9, -0.03, 4), (9.8, 0.03, 4), (9.7, -0.03, 4), (9.6, 0.05, 4), (9.8, 2, 4), (10, 5, 4), (10, 10, 4)])
    lid = next(f for f in cornerparted._faces(shape) if cornerparted._middle(f)[2] > 4 - 1e-6)
    (cross,) = cornerparted._crossings_of(lid)
    assert 0.3 < cross["wide"] < 0.4                                            # (the farthest of the three: the whole tangle goes)


def test_the_new_corner_stands_where_neither_border_slides():
    from OCP.BRepAdaptor import BRepAdaptor_Curve

    e1, e2 = _line(_corner(0, 0, 0), _corner(10, 0, 0)), _line(_corner(5.02, -3, 0.1), _corner(5.02, 3, 0.1))
    X = cornerparted._new_corner(e1, 5.0, e2, 3.01)                             # (at the crossing the borders have (5, 0, 0) and (5.02, 0.01, 0.1))
    assert np.allclose(X, (5, 0.01, 0.05), atol=1e-9) or np.allclose([cornerparted._nearest(e1, (X[0], 0, 0), 0), cornerparted._nearest(e2, (5.02, X[1], 0.1), 0)], (5.0, 3.01), atol=1e-9)
    assert abs(X[0] - 5) < 1e-9 and abs(X[1] - 0.01) < 1e-9 and BRepAdaptor_Curve(e1).FirstParameter() == 0
    far = cornerparted._new_corner(e1, 5.0, _line(_corner(0, 0.001, 0.1), _corner(10, 0, 0.1)), 5.02)
    assert np.linalg.norm(far - (5.01, 0.0005, 0.05)) < 0.2                     # (two borders side by side: it stays between them)


def test_borders_that_close_like_scissors_are_cut_before_they_cross():
    from OCP.TopoDS import TopoDS

    e1, apart = _line(_corner(0, 0, 0), _corner(10, 0, 0)), 0.1
    for turn in (180, 175, 150, 90, 30, 0):                                     # (degrees from where the one comes to where the other goes: 180 is straight back beside it)
        way = np.array([np.cos(np.radians(turn)), np.sin(np.radians(turn)), 0])
        ends = [_corner(*((5, 0, apart) + s * way)) for s in (-4, 4)]
        for e2, at in ((_line(*ends), 4.0), (TopoDS.Edge(_line(*ends[::-1]).Reversed()), 4.0)):
            t1, t2 = cornerparted._before_the_crossing(e1, 5.0, e2, at)
            back = apart * max(0.0, -np.cos(np.radians(turn)))
            assert np.allclose((5 - t1, abs(t2 - at)), back, atol=1e-6)         # (nothing where they cross square or run on into each other)
            assert np.linalg.norm(cornerparted._point(e1, t1) - cornerparted._point(e2, t2)) <= 1.13 * apart
    assert abs(cornerparted._along(e1, 0.1, 0.0, 5.0) - 0.05) < 1e-4            # (never past the middle of what is left of a border)


@pytest.mark.parametrize("fills", [True, False])
def test_the_cut_before_the_crossing_is_only_for_a_hole_that_is_left(tmp_path, monkeypatch, fills):
    path, shape, real, looks, cuts = str(tmp_path / "block.step"), _block(), cornerparted.bare_faces, [], []
    lid = lambda s: next(f for f in cornerparted._faces(s) if cornerparted._middle(f)[2] > 4 - 1e-6)

    def look(s):        # (cut at the crossing the lid is bare at a fine setting still; cut before it, at none, or as before)
        looks.append(s)
        return real(s) if len(looks) == 1 else [(lid(s), frozenset((2,) if len(looks) == 2 else (0, 1, 2)))] if len(looks) == 2 or not fills else []
    monkeypatch.setattr(cornerparted, "bare_faces", look)
    (cross,) = cornerparted._crossings_of(lid(shape))

    def sooner(e1, t1, e2, t2):             # (the slab's borders are not apart where they cross, so its own step would be none)
        cuts.append(t1)
        return cornerparted._along(e1, t1, cornerparted._ends(e1)[0], 0.01), cornerparted._along(e2, t2, cornerparted._ends(e2)[1], 0.01)
    monkeypatch.setattr(cornerparted, "_before_the_crossing", sooner)
    items, check, report, was = _saved(shape, path)
    assert len(looks) == 3 and len(cuts) == 1 and check["valid"] and items[0][0] is not shape and os.listdir(tmp_path) == ["block.step"]
    new = [c for c in cornerparted._corners(lid(stepio.read_step(path))) if 9.5 < c[0] < 9.99 and c[1] < 0.1]
    at = max(float(np.linalg.norm(c - cross["points"][0])) for c in new)
    assert ("are filled" in report.said[0]) == fills and (at > 5e-3 if fills else at < 1e-4)


def test_a_cut_curve_ends_where_it_is_cut():
    from OCP.BRep import BRep_Tool

    lid = next(f for f in cornerparted._faces(_block()) if cornerparted._middle(f)[2] > 4 - 1e-6)
    bow = next(e for e in cornerparted._edges(lid) if "BSpline" in type(BRep_Tool.Curve_s(e, 0.0, 1.0)).__name__)
    a, b = sorted(cornerparted._ends(bow))
    t = a + 0.3 * (b - a)
    X = _corner(*cornerparted._point(bow, t))
    for start, ends in ((True, (a, t)), (False, (t, b))):
        new = cornerparted._cut(bow, t, X, start == (cornerparted._ends(bow)[0] == a))
        c = BRep_Tool.Curve_s(new, 0.0, 1.0)
        assert np.allclose((c.FirstParameter(), c.LastParameter()), ends) and np.allclose(sorted(cornerparted._ends(new)), ends)
    assert np.allclose(sorted(cornerparted._ends(bow)), (a, b))                 # (the edge itself is as it was)


def test_the_nearer_stretch_is_tried_first_and_no_corner_with_one_neighbour(monkeypatch):
    solid = _block()
    held = cornerparted._Held([(solid, None)])
    lid = next(f for f in held.faces if cornerparted._middle(f)[2] > 4 - 1e-6)
    (cross,) = cornerparted._crossings_of(lid)
    tried = []
    monkeypatch.setattr(cornerparted, "_built", lambda *a: tried.append(a[-3]))
    at = cornerparted._same_borders(held, cross)
    assert cornerparted._part(held, *at) is None and len(tried) == 2 and tried[0] < tried[1]
    monkeypatch.setattr(cornerparted._Held, "across", lambda self, i, e: 3)
    assert cornerparted._part(held, *at) is None and len(tried) == 2            # (one face across both borders: not asked)


def test_a_solid_that_stands_elsewhere_in_its_file(tmp_path):
    path, shape = str(tmp_path / "moved.step"), _moved(_block(), 30, -20, 7)
    items, check, report, was = _saved(shape, path)
    got = stepio.read_step(path)
    assert cornerparted.bare_faces(got) == [] and check["valid"] and check["sound"] and "drawn as a hole" in report.said[0]
    lid = next(f for f in cornerparted._faces(got) if abs(cornerparted._middle(f)[2] - 11) < 1e-6)
    assert np.allclose(cornerparted._middle(lid)[:2], (35, -15), atol=0.1)


def test_only_the_lesser_loop_goes():
    from OCP.Geom import Geom_Plane
    from OCP.gp import gp_Dir, gp_Pnt

    at = [_corner(*p) for p in ((0, 0, 0), (10, 0, 0), (0, 10, 0))]
    tri = _face(Geom_Plane(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), [(_line(at[k], at[(k + 1) % 3]), True) for k in range(3)])
    edges = cornerparted._edges(tri)
    (a1, v1), (v2, b2) = cornerparted._ends(edges[0]), cornerparted._ends(edges[1])
    assert cornerparted._loop_is_the_lesser(edges, 0, (v1 + 0.1 * (a1 - v1), v2 + 0.1 * (b2 - v2)), tri)            # (a loop beside the corner)
    assert not cornerparted._loop_is_the_lesser(edges, 0, (v1 + 0.9 * (a1 - v1), v2 + 0.9 * (b2 - v2)), tri)        # (what runs through the corner is the face itself)


def test_the_engine_asks_only_with_the_switch(monkeypatch, tmp_path):
    from mmm import pipeline

    shape, asked = _block(dip=0), []
    monkeypatch.setattr(cornerparted, "mended_file", lambda items, path, check, *a: asked.append(path) or (items, check, True))
    report, path = Report(), str(tmp_path / "plain.step")
    report.stage = lambda *a: None

    def save():
        return pipeline._save_checked([(shape, None)], path, lambda its, p: stepio.write_step(its[0][0], p), lambda p: stepio.verify_step(p, expected_solids=1, mesh_volume=400.0), 0.01, report,
                                      (("check", 0, 1), ("mend", 0, 1)))
    for on, told in ((False, []), (True, [cornerparted.STEP])):
        monkeypatch.setattr(cornerparted, "ON", on)
        items, check, done = save()
        assert check["valid"] and items[0][0] is shape and done == told
    assert asked == [path]
