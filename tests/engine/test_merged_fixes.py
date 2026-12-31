"""The merged engine's fixes of 2026-10-26: edges four triangles share are split before
the shells go to MMM (mms2c/merged.py _split_pinches), the faces are checked once
written as a shell (mmm/cad.py _broken_when_saved), and the direction thin triangles must
face (mmm/cad.py Segmenter.cos_ok) is unchanged on meshes not taken for scans."""
import os
import sys
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
pytest.importorskip("trimesh")

from mms2c import merged  # noqa: E402
from mmm import cad, meshio  # noqa: E402
from mmm.report import NULL  # noqa: E402

CUBE = [((0, 0, 0), (1, 1, 0), (1, 0, 0)), ((0, 0, 0), (0, 1, 0), (1, 1, 0)),
        ((0, 0, 1), (1, 0, 1), (1, 1, 1)), ((0, 0, 1), (1, 1, 1), (0, 1, 1)),
        ((0, 0, 0), (1, 0, 0), (1, 0, 1)), ((0, 0, 0), (1, 0, 1), (0, 0, 1)),
        ((0, 1, 0), (1, 1, 1), (1, 1, 0)), ((0, 1, 0), (0, 1, 1), (1, 1, 1)),
        ((0, 0, 0), (0, 0, 1), (0, 1, 1)), ((0, 0, 0), (0, 1, 1), (0, 1, 0)),
        ((1, 0, 0), (1, 1, 0), (1, 1, 1)), ((1, 0, 0), (1, 1, 1), (1, 0, 1))]


def _welded(*corners):
    """Unit cubes at the given corners, as one mesh with shared points welded."""
    P = np.array([p for at in corners for t in CUBE for p in t], dtype=float)
    P += np.repeat(np.array(corners, dtype=float), 3 * len(CUBE), axis=0)
    V, inv = np.unique(P, axis=0, return_inverse=True)
    return V, inv.reshape(-1, 3)


def test_two_cubes_sharing_an_edge_are_split_apart_along_it():
    """Two cubes touching along one edge: its four triangles pair up within each cube
    (across material, not crosswise), so the edge is two-sided again, each cube is a
    closed piece of its own, and every triangle keeps its row."""
    V, F = _welded((0, 0, 0), (1, 1, 0))
    before = meshio.EdgeTopology(V, F)
    assert before.nonmanifold_he.sum() == 4
    V2, F2 = merged._split_pinches(V, F)
    after = meshio.EdgeTopology(V2, F2)
    assert after.nonmanifold_he.sum() == 0 and after.boundary_he.sum() == 0
    assert len(V2) == len(V) + 2
    assert np.allclose(V2[F2], V[F])  # same triangles, same rows
    n, lab = meshio.face_components(F2, after)
    assert n == 2 and set(lab[:12]) != set(lab[12:])


def test_a_mesh_without_shared_edges_is_left_as_it_is():
    V, F = _welded((0, 0, 0))
    V2, F2 = merged._split_pinches(V, F)
    assert V2 is V and F2 is F


def test_a_box_written_as_a_shell_reads_back_with_no_broken_faces():
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    faces = {}
    exp = TopExp_Explorer(BRepPrimAPI_MakeBox(10.0, 20.0, 30.0).Shape(), TopAbs_FACE)
    while exp.More():
        faces[2 * len(faces)] = TopoDS.Face(exp.Current())
        exp.Next()
    assert cad._broken_when_saved(SimpleNamespace(region_faces=faces), shell=True) == set()


def test_thin_triangles_must_face_the_surface_as_before_on_a_clean_mesh():
    """Only a mesh taken for a scan gives thin triangles a looser limit; on a clean one
    every triangle faces within normal_deg, tiny ones any way, as MMM had it."""
    import trimesh

    m = trimesh.creation.cylinder(radius=5.0, height=10.0, sections=64)
    sh = meshio.Shell(np.asarray(m.vertices, float), np.asarray(m.faces, np.int64))
    seg = cad.Segmenter(sh.V, sh.F, sh.topo, 0.01, NULL)
    assert not seg.scan
    assert np.array_equal(seg.cos_ok, np.where(seg.tiny, -1.0, seg.cos_n))


def _square_with_touching_hole():
    """A flat 10 x 10 square with a triangular hole whose corner touches its left side at (0, 5)."""
    V = np.array([(0, 0, 0), (10, 0, 0), (10, 10, 0), (0, 10, 0), (0, 5, 0), (3, 4, 0), (3, 6, 0)], float)
    F = np.array([(0, 1, 5), (1, 6, 5), (1, 2, 6), (2, 3, 6), (3, 4, 6), (4, 0, 5)], np.int64)
    topo = meshio.EdgeTopology(V, F)
    t = topo.twin.reshape(-1, 3)
    T = V[F]
    fa = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2
    seg = SimpleNamespace(F=F, V=V, topo=topo, nb=np.where(t >= 0, t // 3, -1), fa=fa, tol=0.01)
    from mmm.fitting import Plane
    r = cad.Region(Plane(np.zeros(3), np.array([0.0, 0.0, 1.0])), np.arange(len(F)), 1, False)
    return seg, r


def test_a_plane_pinched_at_a_vertex_loses_only_the_wedge_beside_the_touch():
    seg, r = _square_with_touching_hole()
    labels, regions = cad.split_pinched_regions(seg, np.zeros(len(seg.F), np.int64), [r])
    assert sorted(len(x.faces) for x in regions) == [1, 5]
    lone = next(x for x in regions if len(x.faces) == 1)
    # (the wedge touches the point, and stays its own face however lonely)
    assert 4 in seg.F[lone.faces[0]] and int(lone.faces[0]) in seg.cusps
    # and no piece is pinched any more
    again, more = cad.split_pinched_regions(seg, labels, regions)
    assert len(more) == 2 and np.array_equal(again, labels)


def test_points_inside_a_polygon_and_paths_that_fold():
    square = np.array([(0, 0), (4, 0), (4, 4), (0, 4)], float)
    assert cad._inside_polygon(np.array([(1.0, 1.0), (5.0, 1.0)]), square).tolist() == [True, False]
    assert not cad._polyline_folds(np.array([(0, 0), (1, 0), (1, 1), (2, 1)], float))
    assert cad._polyline_folds(np.array([(0, 0), (2, 2), (2, 0), (0, 2)], float))  # crosses
    assert cad._polyline_folds(np.array([(0, 0), (2, 0), (1, 0)], float))  # doubles back


def test_a_designed_plane_keeps_to_the_triangles_on_it():
    """A flat wall of two large triangles and beside it a strip sloping 0.02 mm off its plane over
    2 mm, well within the tolerance: the strip stays out of the wall."""
    V = np.array([[0, 0, 0], [40, 0, 0], [40, 20, 0], [0, 20, 0], [0, -2, 0.02], [40, -2, 0.02]], dtype=float)
    F = np.array([[0, 1, 2], [0, 2, 3], [4, 1, 0], [4, 5, 1]], dtype=np.int64)
    sh = meshio.Shell(V, F)
    seg = cad.Segmenter(sh.V, sh.F, sh.topo, 0.05, NULL)
    seg.run()
    wall = seg.regions[seg.label[0]]
    assert wall.kind == "plane"
    assert sorted(np.asarray(wall.faces).tolist()) == [0, 1]
    assert seg.label[2] != seg.label[0]


def test_the_faces_read_back_are_lined_up_with_those_written_when_one_was_cut():
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
    from OCP.gp import gp_Dir, gp_Pln, gp_Pnt

    def rect(x0, x1):
        return BRepBuilderAPI_MakeFace(gp_Pln(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), x0, x1, 0.0, 10.0).Face()

    written = [rect(0, 10), rect(20, 30), rect(40, 50)]
    read = [rect(0, 10), rect(20, 24), rect(24, 30), rect(40, 50)]
    assert cad._read_back_pieces(written, read) == [[0], [1, 2], [3]]
    # (one left out by the reader)
    assert cad._read_back_pieces(written, [rect(0, 10), rect(40, 50)]) == [[0], [], [1]]
    # (something that belongs to none: they can't be lined up)
    assert cad._read_back_pieces(written, [rect(60, 70)]) is None
    # (one read back bigger than written: its own and broken, and the faces after it keep theirs;
    # allen-key's inside-out torus left 33 sound faces without their pieces)
    grown = set()
    assert cad._read_back_pieces(written, [rect(0, 10), rect(15, 35), rect(40, 50)], grown=grown) == [[0], [1], [2]]
    assert grown == {1}
    grown = set()
    assert cad._read_back_pieces(written, [rect(0, 10), rect(20, 30), rect(35, 55)], grown=grown) == [[0], [1], [2]]
    assert grown == {2}


def test_corners_a_hair_apart_where_triangles_cross_are_joined_not_cut(monkeypatch):
    """A triangle's corner pokes 0.005 mm through another beside that one's own corner, in one
    piece (a third triangle links them): the two corners are joined and the crossing goes.
    Further apart than CROSS_WELD, nothing is touched."""
    from mms2c import repair

    # (_weld_crossings reads the speck limits repair._speck_limits set for the last mesh mended; repair
    # sets them before every weld, but this test calls the weld alone, so a mesh mended by an earlier
    # test (test_repair_scaled) left its own, tighter shift limit and the join was refused. Start from
    # none, as a fresh process does. 2026-12-15)
    monkeypatch.setattr(repair, "_LIMITS", {})

    def mesh(below):
        pts = np.array([[2, 1, 0], [4, 0, 0], [2, 3, 0], [2.01, 1.01, -below], [3, 1.5, 0.5], [3.5, 2, 0.5]], dtype=float)
        tris = np.array([[0, 1, 2], [3, 4, 5], [1, 5, 4], [1, 2, 5]], dtype=np.int64)
        return pts, tris

    pts, tris = mesh(0.005)
    assert len(repair.crossing_triangles(pts, tris))
    new, joined = repair._weld_crossings(pts, tris)
    assert joined == 1 and not len(repair.crossing_triangles(pts, new))
    pts, tris = mesh(0.5)
    if len(repair.crossing_triangles(pts, tris)):
        assert repair._weld_crossings(pts, tris)[1] == 0


def test_an_edge_on_a_plane_takes_its_measured_distance_as_its_tolerance_and_no_more():
    """A square face whose one side stands 0.003 mm off its plane: invalid until settled, then
    valid with that side's tolerance about 0.003, not padded, and the others untouched."""
    from OCP.BRep import BRep_Builder, BRep_Tool
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeWire
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.gp import gp_Dir, gp_Pln, gp_Pnt

    def edge(a, b):
        return BRepBuilderAPI_MakeEdge(gp_Pnt(*a), gp_Pnt(*b)).Edge()

    off = 0.003
    corners = [(0, 0, 0), (10, 0, 0), (10, 10, off), (0, 10, off)]
    B = BRep_Builder()
    verts = [BRepBuilderAPI_MakeEdge(gp_Pnt(*corners[i]), gp_Pnt(*corners[(i + 1) % 4])).Vertex1() for i in range(4)]
    for v in verts:
        B.UpdateVertex(v, 0.01)
    edges = [BRepBuilderAPI_MakeEdge(verts[i], verts[(i + 1) % 4]).Edge() for i in range(4)]
    mw = BRepBuilderAPI_MakeWire()
    for e in edges:
        mw.Add(e)
    face = BRepBuilderAPI_MakeFace(gp_Pln(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), mw.Wire(), True).Face()
    cad._plane_edges_measured(face)
    assert abs(BRep_Tool.Tolerance_s(edges[2]) - off) < 1e-6
    assert BRep_Tool.Tolerance_s(edges[0]) < 1e-6

