"""The kind of surface each face is, for the app's "color by surface type" view (mmm/facekind.py), and the block
of the preview file that carries it."""
import struct

import numpy as np
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt

import mms2c  # noqa: F401  (before numpy-heavy imports, as the engine's scripts do)

from mmm import facekind, stepio  # noqa: E402
from mmm.facekind import KINDS  # noqa: E402


def _preview(shape, tmp_path, diag=60.0):
    """The preview file of a shape, as (faces of each kind by name, each vertex's kind, the bytes before the block)."""
    path = str(tmp_path / "p.mmmp")
    stepio.export_preview(shape, path, diag)
    d = open(path, "rb").read()
    nv, nt, nl = struct.unpack_from("<III", d, 8)
    end = 20 + nv * 28 + nt * 12 + nl * 12
    assert d[end:end + 4] == b"KIND"
    (nk,) = struct.unpack_from("<I", d, end + 4)
    assert nk == len(KINDS)
    faces = np.frombuffer(d, np.uint32, nk, end + 8)
    kinds = np.frombuffer(d, np.uint8, nv, end + 8 + nk * 4)
    assert len(d) == end + 8 + nk * 4 + nv
    return {KINDS[i]: int(n) for i, n in enumerate(faces) if n}, kinds, d[:end]


def _rounded_box():
    box = BRepPrimAPI_MakeBox(30.0, 20.0, 10.0).Shape()
    f = BRepFilletAPI_MakeFillet(box)
    e = TopExp_Explorer(box, TopAbs_EDGE)
    seen = set()
    while e.More():
        edge = TopoDS.Edge(e.Current())
        e.Next()
        if hash(edge) not in seen:
            seen.add(hash(edge))
            f.Add(2.0, edge)
    return f.Shape()


def test_a_box_with_every_edge_rounded_has_fillets_and_flats(tmp_path):
    faces, kinds, _ = _preview(_rounded_box(), tmp_path)
    # 6 flats; 12 rounded edges and 8 rounded corners, all fillets
    assert faces == {"plane": 6, "fillet": 20}
    assert set(np.unique(kinds)) == {facekind.PLANE, facekind.FILLET}


def test_a_hole_is_a_cylinder_not_a_fillet(tmp_path):
    plate = BRepPrimAPI_MakeBox(30.0, 20.0, 5.0).Shape()
    hole = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(15, 10, -1), gp_Dir(0, 0, 1)), 4.0, 7.0).Shape()
    faces, _, _ = _preview(BRepAlgoAPI_Cut(plate, hole).Shape(), tmp_path)
    assert faces == {"plane": 6, "cylinder": 1}


def test_a_bars_round_end_is_a_cylinder_not_a_fillet(tmp_path):
    """A half cylinder running smoothly into two flats, like a slot's end: it turns through 180 degrees."""
    bar = BRepPrimAPI_MakeBox(30.0, 10.0, 5.0).Shape()
    end = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(30, 5, 0), gp_Dir(0, 0, 1)), 5.0, 5.0).Shape()
    faces, _, _ = _preview(BRepAlgoAPI_Fuse(bar, end).Shape(), tmp_path)
    assert faces.get("fillet", 0) == 0
    assert faces.get("cylinder", 0) >= 1


def test_older_readers_find_the_same_file_before_the_block(tmp_path):
    """The block is added after everything the header counts, so a reader that doesn't know it reads what it did."""
    _, kinds, before = _preview(_rounded_box(), tmp_path)
    nv, nt, nl = struct.unpack_from("<III", before, 8)
    assert len(before) == 20 + nv * 28 + nt * 12 + nl * 12
    assert len(kinds) == nv


def _screw_surface(turns, radius=5.0, pitch=1.5, n=40, flank=0.6):
    """Points and normals on a thread flank: a line leaning out from the axis, carried along a screw."""
    t = np.linspace(0, 2 * np.pi * turns, int(60 * turns) + 4)
    s = np.linspace(0, 1, 6)
    T, S = np.meshgrid(t, s)
    h = pitch / (2 * np.pi)
    r = radius + S
    P = np.stack([r * np.cos(T), r * np.sin(T), h * T + flank * S], axis=-1).reshape(-1, 3)
    dT = np.stack([-r * np.sin(T), r * np.cos(T), np.full_like(T, h)], axis=-1).reshape(-1, 3)
    dS = np.stack([np.cos(T), np.sin(T), np.full_like(T, flank)], axis=-1).reshape(-1, 3)
    N = np.cross(dT, dS)
    return P, N / np.linalg.norm(N, axis=1)[:, None]


def test_a_thread_flank_is_a_screw_with_its_axis_and_lead():
    P, N = _screw_surface(1.0)
    s = facekind.slippage(P, N)
    assert s.kind == "screw"
    assert abs(abs(float(s.axis[2])) - 1) < 1e-6
    assert abs(abs(s.lead) - 1.5 / (2 * np.pi)) < 1e-3
    assert s.winds > 300
    assert facekind.screws([s]) == {0}


def test_a_cylinder_a_plane_and_a_cone_are_not_screws():
    t = np.linspace(0, 2, 40)
    z = np.linspace(0, 3, 8)
    T, Z = np.meshgrid(t, z)
    cyl = np.stack([4 * np.cos(T), 4 * np.sin(T), Z], axis=-1).reshape(-1, 3)
    cyl_n = np.stack([np.cos(T), np.sin(T), 0 * T], axis=-1).reshape(-1, 3)
    assert facekind.slippage(cyl, cyl_n).kind == "many"
    X, Y = np.meshgrid(np.linspace(0, 5, 10), np.linspace(0, 3, 10))
    flat = np.stack([X, Y, 0 * X], axis=-1).reshape(-1, 3)
    assert facekind.slippage(flat, np.tile([0.0, 0.0, 1.0], (len(flat), 1))).kind == "many"
    r = 2 + 0.5 * Z
    cone = np.stack([r * np.cos(T), r * np.sin(T), Z], axis=-1).reshape(-1, 3)
    cone_n = np.stack([np.cos(T), np.sin(T), np.full_like(T, -0.5)], axis=-1).reshape(-1, 3)
    cone_n /= np.linalg.norm(cone_n, axis=1)[:, None]
    assert facekind.slippage(cone, cone_n).kind == "turn"


def test_a_bumpy_patch_slides_no_way():
    rng = np.random.default_rng(3)
    X, Y = np.meshgrid(np.linspace(0, 4, 14), np.linspace(0, 4, 14))
    Z = 0.4 * np.sin(1.7 * X) * np.cos(2.3 * Y) + 0.2 * np.sin(3.1 * X + Y)
    P = np.stack([X, Y, Z], axis=-1).reshape(-1, 3) + rng.normal(0, 1e-6, (X.size, 3))
    zx = 0.4 * 1.7 * np.cos(1.7 * X) * np.cos(2.3 * Y) + 0.2 * 3.1 * np.cos(3.1 * X + Y)
    zy = -0.4 * 2.3 * np.sin(1.7 * X) * np.sin(2.3 * Y) + 0.2 * np.cos(3.1 * X + Y)
    N = np.stack([-zx, -zy, np.ones_like(zx)], axis=-1).reshape(-1, 3)
    N /= np.linalg.norm(N, axis=1)[:, None]
    assert facekind.slippage(P, N).kind is None


def test_a_short_screw_patch_counts_only_with_others_on_the_same_screw():
    """A small freeform patch fits some screw by chance (pockets on a dome did): alone it is no thread; three pieces of
    one screw motion, like a helical gear's teeth or a thread cut into arcs, are."""
    def piece(start, shift=0.0):
        P, N = _screw_surface(0.12)
        c, s = np.cos(start), np.sin(start)
        R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
        h = 1.5 / (2 * np.pi)
        return facekind.slippage(P @ R.T + [shift, 0, h * start], N @ R.T)

    a, b, c = piece(0.0), piece(2.0), piece(4.0)
    assert a.kind == b.kind == c.kind == "screw"
    assert a.winds < facekind.SCREW_WINDS
    assert facekind.screws([a]) == set()
    assert facekind.screws([a, b, c]) == {0, 1, 2}
    # the same pieces on axes of their own share nothing
    assert facekind.screws([a, piece(2.0, 40.0), piece(4.0, -55.0)]) == set()


def _turned_surface(start, stop, bulge=1.0, noise=0.0):
    """Points and normals on a barrel turned round the z axis, over a part of the turn."""
    T, Z = np.meshgrid(np.linspace(start, stop, 40), np.linspace(-4, 4, 12))
    r = 9 + bulge * np.sin(0.5 * Z) + 0.3 * Z
    dr = 0.5 * bulge * np.cos(0.5 * Z) + 0.3
    P = np.stack([r * np.cos(T), r * np.sin(T), Z], axis=-1).reshape(-1, 3)
    N = np.stack([np.cos(T), np.sin(T), -dr], axis=-1).reshape(-1, 3)
    return P, N / np.linalg.norm(N, axis=1)[:, None]


def test_a_turned_profile_is_turned_and_its_axis_is_found():
    s = facekind.slippage(*_turned_surface(0.2, 2.6))
    assert s.kind == "turn" and facekind.turned(s)
    assert abs(abs(float(s.axis[2])) - 1) < 1e-6 and abs(float(np.hypot(*s.point[:2]))) < 1e-5
    # a loose fit is taken only well round its axis
    assert facekind.turned(facekind.Slide("turn", rms=0.004, winds=300.0))
    assert not facekind.turned(facekind.Slide("turn", rms=0.004, winds=20.0))
    # and a shallow one, which other turns slide nearly as well, only if it is exact
    assert facekind.turned(facekind.Slide("turn", rms=1e-6, winds=20.0, alone=False))
    assert not facekind.turned(facekind.Slide("turn", rms=1e-4, winds=20.0, alone=False))
    assert not facekind.turned(facekind.Slide("screw", rms=0.0, winds=350.0)) and not facekind.turned(None)


def test_a_wall_under_a_drawn_outline_is_straight_along_its_height():
    X, Z = np.meshgrid(np.linspace(0, 9, 40), np.linspace(0, 5, 6))
    P = np.stack([X, np.sin(X), Z], axis=-1).reshape(-1, 3)
    N = np.stack([-np.cos(X), np.ones_like(X), 0 * X], axis=-1).reshape(-1, 3)
    s = facekind.slippage(P, N / np.linalg.norm(N, axis=1)[:, None])
    assert s.kind == "straight" and abs(abs(float(s.axis[2])) - 1) < 1e-9
    # leaning by a tenth of a degree more at its far end it is no longer one
    N[:, 2] = np.radians(0.1) * P[:, 0] / 9
    assert facekind.slippage(P, N / np.linalg.norm(N, axis=1)[:, None]).kind != "straight"


def test_a_plane_and_a_ball_saved_as_splines_are_neither_turned_nor_extruded():
    X, Y = np.meshgrid(np.linspace(0, 5, 10), np.linspace(0, 3, 10))
    flat = np.stack([X, Y, 0 * X], axis=-1).reshape(-1, 3)
    assert facekind.slippage(flat, np.tile([0.0, 0.0, 1.0], (len(flat), 1))).kind == "many"
    T, F = np.meshgrid(np.linspace(0, 2, 20), np.linspace(-0.6, 0.6, 12))
    ball = np.stack([np.cos(F) * np.cos(T), np.cos(F) * np.sin(T), np.sin(F)], axis=-1).reshape(-1, 3)
    s = facekind.slippage(7 * ball, ball)
    assert s.kind == "many" and not facekind.turned(s)


def _spline_faces(shape):
    """The shape with every surface written as a spline, as the engine saves a turned or extruded face."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_NurbsConvert
    return BRepBuilderAPI_NurbsConvert(shape, True).Shape()


def test_the_preview_names_turned_and_extruded_faces(tmp_path):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeWire
    from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism, BRepPrimAPI_MakeRevol
    from OCP.GeomAPI import GeomAPI_Interpolate
    from OCP.collections import HArray1_gp_Pnt
    from OCP.gp import gp_Ax1, gp_Vec

    def curve(points):
        h = HArray1_gp_Pnt(1, len(points))
        for i, p in enumerate(points, 1):
            h.SetValue(i, gp_Pnt(*map(float, p)))
        c = GeomAPI_Interpolate(h, False, 1e-7)
        c.Perform()
        return BRepBuilderAPI_MakeEdge(c.Curve()).Edge()

    def line(a, b):
        return BRepBuilderAPI_MakeEdge(gp_Pnt(*map(float, a)), gp_Pnt(*map(float, b))).Edge()

    def face(wave, corners):
        w = BRepBuilderAPI_MakeWire(curve(wave))
        path = [wave[-1], *corners, wave[0]]
        for a, b in zip(path[:-1], path[1:]):
            w.Add(line(a, b))
        return BRepBuilderAPI_MakeFace(w.Wire()).Face()

    x = np.linspace(0, 20, 9)
    wall = BRepPrimAPI_MakePrism(face(np.c_[x, 8 + np.sin(x), 0 * x], [(20, 0, 0), (0, 0, 0)]), gp_Vec(0, 0, 6)).Shape()
    faces, _, _ = _preview(_spline_faces(wall), tmp_path)
    assert faces["extruded"] == 1 and "turned" not in faces
    z = np.linspace(0, 20, 9)
    vase = BRepPrimAPI_MakeRevol(face(np.c_[8 + np.sin(z / 3), 0 * z, z], [(0, 0, 20), (0, 0, 0)]),
                                 gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1))).Shape()
    faces, _, _ = _preview(_spline_faces(vase), tmp_path)
    assert faces["turned"] >= 1 and "extruded" not in faces


def test_a_thread_root_saved_as_a_straight_wall_is_part_of_the_thread():
    """A root is a strip of a cylinder along the thread's axis; saved as an extruded wall it is still the thread's, and a
    wall along another direction beside the same flank is not."""
    class Ad:
        def GetType(self):
            return facekind.GeomAbs_BSplineSurface

    def wall(axis):
        t = np.linspace(0, 1.5, 40)
        T, Z = np.meshgrid(t, np.linspace(0, 1, 6))
        P = np.stack([5 * np.cos(T) + 0.2 * np.sin(5 * T), 5 * np.sin(T), Z], axis=-1).reshape(-1, 3)
        N = np.stack([np.cos(T), np.sin(T) + 0.2 * np.cos(5 * T), 0 * T], axis=-1).reshape(-1, 3)
        N /= np.linalg.norm(N, axis=1)[:, None]
        return (P, N) if axis == "z" else (P[:, [2, 0, 1]], N[:, [2, 0, 1]])

    real = facekind.base_kind
    facekind.base_kind = lambda face: (facekind.FREEFORM, Ad())
    try:
        joins = [[(1, False), (2, False)], [(0, False)], [(0, False)]]
        out = facekind.kinds([None] * 3, [_screw_surface(1.0), wall("z"), wall("x")], joins)
        # the same root with no thread beside it is a wall
        lone = facekind.kinds([None], [wall("z")], [[]])
    finally:
        facekind.base_kind = real
    assert out == [facekind.THREAD, facekind.THREAD, facekind.EXTRUDED] and lone == [facekind.EXTRUDED]


def test_the_apps_table_has_the_same_kinds_in_the_same_order():
    import ast
    import os
    app = os.path.join(os.path.dirname(__file__), "..", "..", "desktop", "mmm_app", "viewport.py")
    if not os.path.exists(app):
        import pytest
        pytest.skip("the app isn't in this repository")
    tree = ast.parse(open(app, encoding="utf-8").read())
    table = next(n.value for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "KINDS")
    assert tuple(ast.literal_eval(table.elts[i].elts[0]) for i in range(len(table.elts))) == KINDS
