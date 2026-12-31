"""The Smooth preset's open nets, their borders held on the plain surfaces the quick sweep finds (mmm/smoothborder.py, DESIGN_SMOOTH_BORDER, 2026-12-29). Every mesh is made here."""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import mms2c  # noqa: E402,F401
from mmm import remesh_guard, smooth, smoothborder as S  # noqa: E402
from mmm.meshio import Shell  # noqa: E402

DOWN = np.array([0, 0, -1.0])


def egg(low=-0.7, nt=48, nz=28, square=0.0):
    """An egg cut flat at the angle low (-pi/2: a whole one), its foot a fan; square: the foot's outline a square with sharp corners."""
    q = np.linspace(low, np.pi / 2, nz)
    t = 2 * np.pi * np.arange(nt) / nt
    whole = low <= -np.pi / 2
    rings = []
    for a in q[1:-1] if whole else q[:-1]:
        s = square * np.clip((0.6 - a) / (0.6 - low), 0, 1)
        r = 20 * np.cos(a) * ((1 - s) + s / np.maximum(np.abs(np.cos(t)), np.abs(np.sin(t))))
        rings.append(np.stack([r * np.cos(t), r * np.sin(t), np.full(nt, 26 * np.sin(a))], 1))
    V = np.vstack(rings + [[[0, 0, 26.0]], [[0, 0, 26 * np.sin(low)]]])
    a = np.arange(nt)
    b = np.roll(a, -1)
    F = []
    for k in range(len(rings) - 1):
        F += [np.stack([k * nt + a, k * nt + b, k * nt + nt + b], 1), np.stack([k * nt + a, k * nt + nt + b, k * nt + nt + a], 1)]
    e = (len(rings) - 1) * nt
    n = len(rings) * nt
    F += [np.stack([e + a, e + b, np.full(nt, n)], 1), np.stack([b, a, np.full(nt, n + 1)], 1)]
    return Shell(V.astype(np.float32).astype(float), np.vstack(F))


def foot_area(sh):
    t = sh.V[sh.F]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) / 2
    return float(np.linalg.norm(n[-48:].sum(0)))


def planes_of(shape):
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Plane
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    out, ex = [], TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face(ex.Current())
        if BRepAdaptor_Surface(f).GetType() == GeomAbs_Plane:
            out.append(f)
        ex.Next()
    return out


def grid_net(n=6):
    g = np.arange(n + 1)
    V = np.array([[x, y, 0.0] for y in g for x in g])
    a = np.array([y * (n + 1) + x for y in range(n) for x in range(n)])
    return V, np.stack([a, a + 1, a + n + 2, a + n + 1], 1)


def test_the_border_curve_stays_in_the_plane_whatever_the_net_does():
    V, Q = grid_net()
    loops = S.border_loops(Q)
    assert len(loops) == 1 and len(loops[0]) == 24
    cage = S.OpenCage(V, Q, loops)
    X = cage.V.copy()
    X[~cage.held] += np.random.default_rng(1).normal(0, 0.3, (int((~cage.held).sum()), 3))
    B = (cage.bezier @ X).reshape(-1, 4, 4, 3)
    seen = {}
    for f in range(len(Q)):
        for k in range(4):
            key = tuple(sorted((int(Q[f, k]), int(Q[f, (k + 1) % 4]))))
            seen.setdefault(key, []).append(smooth._side_points(B[f], k))
    for sides in seen.values():
        if len(sides) == 1:
            assert np.abs(sides[0][:, 2]).max() < 1e-12
        else:                       # (neighbours share their edge's points: the net can't gape)
            assert np.allclose(sides[0], sides[1][::-1], atol=1e-12)
    assert np.allclose(cage.bezier @ np.ones(len(X)), 1)


def test_the_border_follows_a_square_rim_into_its_corners():
    t = np.linspace(-10, 10, 13)[:-1]
    P = np.vstack([np.stack([t, 0 * t - 10], 1), np.stack([0 * t + 10, t], 1), np.stack([-t, 0 * t + 10], 1), np.stack([0 * t - 10, -t], 1)])
    a = 2 * np.pi * (np.arange(40) + 0.3) / 40
    X = np.column_stack([11 * np.cos(a), 11 * np.sin(a), 0.4 * np.sin(5 * a)])        # (as the remesher leaves it: off the plane, no point at a corner)
    B, kind, off, gap = S.fit_border(flat_rim(np.column_stack([P, np.zeros(len(P))])), X)
    corner = kind == S.CORNER
    assert corner.sum() == 4 and off < 1e-9 and gap < 1e-12
    assert np.allclose(np.sort(np.abs(B[corner][:, :2]), axis=None), 10) and np.abs(B[:, 2]).max() < 1e-12


def flat_rim(P, pin=False):
    return S.HeldRim([(P, lambda x: x * [1, 1, 0], (np.zeros(3), DOWN), pin, None)])


def circle(n, r=10.0, z=0.0, at=0.0):
    a = 2 * np.pi * (np.arange(n) + at) / n
    return np.column_stack([r * np.cos(a), r * np.sin(a), np.full(n, z)])


def test_a_round_walls_rim_is_held_on_its_circle_and_passes_a_given_place():
    """The mesh states the rim as a polygon; the curve lies on the wall between its corners too, and goes smoothly through the seam's end."""
    def lift(p):
        return np.column_stack([10 * p[:, :2] / np.linalg.norm(p[:, :2], axis=1)[:, None], p[:, 2]])
    P = circle(24)
    rim = S.HeldRim([(P, lift, None, True, lambda p: p * [0.1, 0.1, 0])])
    B, kind, _, gap = S.fit_border(rim, circle(40, 10.5, 0.2, 0.4))
    assert gap < 1e-4 < 10 * (1 - np.cos(np.pi / 24))           # (a polygon's side stands 0.09 off)
    k = np.nonzero(kind == S.PIN)[0]
    assert len(k) == 1 and (kind == S.FREE).sum() == 39
    k = int(k[0])
    assert np.allclose((B[k - 1] + 4 * B[k] + B[(k + 1) % 40]) / 6, P[0], atol=1e-9)


def test_a_long_rim_costs_no_more_memory_than_a_short_one():
    """A thin slice's rim has thousands of corners; the points were looked at 2,000 at a time however long it was, half a gigabyte an array."""
    import tracemalloc

    t = np.linspace(0, 2 * np.pi, 6000, endpoint=False)
    rim = S.Rim(np.c_[20 * np.cos(t), 20 * np.sin(t), 0 * t])
    X = np.random.default_rng(0).normal(0, 20, (3000, 3))
    tracemalloc.start()
    d, place = rim.nearest(X)
    most = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert most < 60e6
    assert d == pytest.approx(np.hypot(np.hypot(X[:, 0], X[:, 1]) - 20, X[:, 2]), abs=1e-4)
    assert np.linalg.norm(rim.point(place) - X, axis=1) == pytest.approx(d, abs=1e-9)


def test_every_corner_of_a_rim_gets_a_border_point_and_the_order_stays():
    P = np.array([[0, 0, 0], [20, 0, 0], [20, 1, 0], [0, 1, 0]], float)       # (two corners a twentieth of the length apart)
    P = np.vstack([np.linspace(a, b, 9)[:-1] for a, b in zip(P, np.roll(P, -1, 0))])
    rim = flat_rim(P)
    s, kind = S.place_border(rim, rim.point(np.arange(60) * rim.length / 60 + 0.3))
    assert sorted(np.round(np.mod(s[kind == S.CORNER], rim.length), 6)) == [0, 20, 21, 41]
    assert (np.diff(s) > 0).all() and s[-1] - s[0] < rim.length
    with pytest.raises(S.NoBorder):
        S.place_border(rim, rim.point(np.arange(3) * rim.length / 3))
    with pytest.raises(S.NoBorder):
        S.place_border(rim, rim.point(-np.arange(60) * rim.length / 60))


def test_long_triangles_are_cut_and_the_others_left():
    V = np.array([[0, 0, 0], [20, 0, 0], [20, 1, 0], [0, 1, 0]], float)
    F = np.array([[0, 1, 2], [0, 2, 3]])
    W, G = S._filled(V, F, 1.0)
    t = W[G]
    assert np.linalg.norm(t - np.roll(t, 1, axis=1), axis=2).max() <= 2.0
    assert np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum() / 2 == pytest.approx(20)
    assert S._filled(V, F, 100.0)[1] is F


def test_a_net_off_the_mesh_is_seen_from_its_own_side():
    V, Q = grid_net()
    cage = S.OpenCage(V, Q, S.border_loops(Q))
    tri = np.vstack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
    assert S._off_mesh(cage, cage.V, V, tri) < 1e-12
    X = cage.V.copy()
    X[24, 2] += 1.5             # (the middle point: the skin bulges by 4/9 of that at its top, seen at places beside it)
    assert 0.3 < S._off_mesh(cage, X, V, tri) < 1.5 * 4 / 9 + 1e-9


def test_a_net_over_a_flat_is_none_through_it():
    """A net 6 by 6 that rises from below z = 0 to above it along x = 3: through a square flat there, past one beside it, and over one that lies lower."""
    V, Q = grid_net()
    cage = S.OpenCage(V, Q, S.border_loops(Q))
    X = cage.V.copy()
    X[:, 2] = X[:, 0] - 3
    square = np.array([[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0]], float)

    def through(x, z=0.0, room=0.1):
        c = np.array([x, 3.0, z])
        return S._through(cage, X, [(c, np.array([0, 0, 1.0]), [square + c])], room)
    assert through(3) and not through(3, room=2.0)
    assert not through(5) and not through(3, z=-5.0)


def test_how_far_the_mesh_lies_off_a_net_is_read_true():
    """Half a millimetre above a flat net, at corners that are none of the net's sampled places: a nearest place alone would read more."""
    V, Q = grid_net()
    cage = S.OpenCage(V, Q, S.border_loops(Q))
    tri = np.vstack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
    inner = V[(V[:, :2] > 0.5).all(1) & (V[:, :2] < 5.5).all(1)] + [0.013, 0.021, 0.5]
    flat = np.array([[0, 1, 6]])
    assert S.corners_off(cage, cage.V, inner, flat).max() == pytest.approx(0.5, abs=1e-9)
    assert S.corners_off(cage, cage.V, V, tri).max() < 1e-9


def test_a_net_folded_back_is_seen():
    V, Q = grid_net()
    cage = S.OpenCage(V, Q, S.border_loops(Q))
    tri = np.vstack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
    X = cage.V.copy()
    assert S._folded(cage, X, V, tri) == 0
    X[24, 0] += 3.0             # (the middle point past its next two neighbours, in the same plane: no distance shows it)
    assert S._off_mesh(cage, X, V, tri) < 1e-9 and S._folded(cage, X, V, tri) > 0


def test_the_foot_of_a_thin_plate_is_not_folded():
    """Its few triangles have their middles farther off than the many of the upper side."""
    from mmm.fitting import Plane

    V, Q = grid_net()
    low = np.array([[-6.0, -6, 0], [12, -6, 0], [12, 12, 0], [-6, 12, 0]])
    g = np.linspace(0, 6, 25)
    a = np.arange(25 * 25).reshape(25, 25)
    a, b, c, d = a[:-1, :-1].ravel(), a[:-1, 1:].ravel(), a[1:, 1:].ravel(), a[1:, :-1].ravel()
    up = np.stack([*np.meshgrid(g, g), np.full((25, 25), 0.2)], 2).reshape(-1, 3)
    W = np.vstack([low, up])
    F = np.vstack([[[0, 2, 1], [0, 3, 2]], 4 + np.c_[a, b, c], 4 + np.c_[a, c, d]])        # (below facing down, above facing up)
    P = Q[:, ::-1]
    cage = S.OpenCage(V, P, S.border_loops(P))          # (a net under the plate, facing down)
    foot = Plane(np.zeros(3), np.array([0, 0, -1.0]))
    assert S._folded(cage, cage.V, W, F) > 0
    assert S._folded(cage, cage.V, W, F, [(foot, 1)], 0.01) == 0
    assert S._folded(cage, cage.V, W, F, [(foot, -1)], 0.01) > 0


@pytest.mark.parametrize("closed, taken", [(1.0, True), (0.0, False)])
def test_a_folded_net_is_taken_only_where_a_closed_one_folds_more(monkeypatch, closed, taken):
    """At a sharp inner corner every net folds: the one that folds least stands, unless one closed net folds less."""
    from mmm import smooth

    real, areas = S.fit_net, iter([0.5, 0.2, 0.4, 0.3, 0.6, 0.7, 0.9])

    def fit(*a, **k):
        raise S.Folds(real(*a, **k), next(areas))
    folds = S._folded
    monkeypatch.setattr(S, "fit_net", fit)
    monkeypatch.setattr(S, "_folded", lambda cage, *a: folds(cage, *a) if isinstance(cage, S.OpenCage) else closed)
    asked = []
    net = smooth.closed_net
    monkeypatch.setattr(smooth, "closed_net", lambda *a, **k: asked.append(1) or net(*a, **k))
    shape, lines = convert(egg(), monkeypatch, True)
    assert asked
    assert any("folds least is taken (0.2)" in m for m in lines) == taken, lines
    assert (kinds_of(shape).get("plane", 0) == 1) == taken


@pytest.mark.parametrize("cells", ["do", "too many", "not good", "too many, and then no net at all"])
def test_a_net_that_folds_is_a_reserve_behind_the_cells(monkeypatch, cells):
    """On a ball with blunt spikes every net folds, and freeform cells cover it cleanly: they are asked before a folded net is taken. It is still there where they fail, and it isn't
    laid a second time."""
    from mmm import quicksweep

    real, laid = S.fit_net, []

    def fit(*a, **k):
        laid.append(1)
        if "no net at all" in cells and len(laid) > 5:      # (as on a bent pipe: denser ones and the simpler layout can't be laid)
            raise S.NoBorder("the open net is not usable")
        raise S.Folds(real(*a, **k), 0.2)
    folds = S._folded
    monkeypatch.setattr(S, "fit_net", fit)
    monkeypatch.setattr(S, "_folded", lambda cage, *a: folds(cage, *a) if isinstance(cage, S.OpenCage) else 1.0)
    if "too many" in cells:
        monkeypatch.setattr(quicksweep, "cover", lambda *a: None)
    if cells == "not good":
        whole = quicksweep._with_cells
        monkeypatch.setattr(quicksweep, "_with_cells", lambda *a: (whole(*a), stop.append(1))[0])
        ok, stop = smooth._shell_ok, []
        monkeypatch.setattr(smooth, "_shell_ok", lambda sh: False if stop and stop.pop() else ok(sh))
    shape, lines = convert(egg(), monkeypatch, True, cells=True)
    taken = any("folds least is taken (0.2)" in m for m in lines)
    assert len(planes_of(shape)) == 1 and taken == (cells != "do"), lines
    assert len(laid) <= len(S.COARSER + (1.0,) + S.DENSER)
    assert any("failed the checks" in m for m in lines) == (cells == "not good")


def test_a_mesh_the_remesher_cannot_lay_gets_the_simpler_layout(monkeypatch, tmp_path):
    """After three densities (coarse twice, then the asked number and the densest; a finely fluted vase took 37 tries for nothing) the net is laid as Smooth's own second
    way lays it, and the foot is still one plane."""
    from OCP.BRepCheck import BRepCheck_Analyzer
    from mmm import stepio
    asked = []

    def none(V, F, target, n_loops, use, report=None, budget=None, denser=()):
        asked.append((target, tuple(denser)))
        raise S.NoBorder("the open net is not usable")
    monkeypatch.setattr(S, "remesh_open", none)
    sh = egg()
    shape, lines = convert(sh, monkeypatch, True)
    assert len(asked) <= 3 and asked[-1][1] == S.DENSER[-1:]
    assert any("a simpler patch layout is tried" in m for m in lines)
    stepio.write_step(shape, str(tmp_path / "a.step"))
    back = stepio.read_step(str(tmp_path / "a.step"))
    assert BRepCheck_Analyzer(back).IsValid(), lines
    assert kinds_of(back).get("plane", 0) == 1, lines
    assert stepio.volume(back) == pytest.approx(sh.volume, rel=0.01)


def test_a_net_in_two_pieces_or_touching_itself_is_no_net():
    """Where a body is nearly pinched off the remesher cuts it in two: each half has a border, and as many as were asked for."""
    V, Q = grid_net()
    n = len(V)
    assert S.check_open(V, Q, 1)[0] is not None
    assert S._parts(Q) == 1 and S._fans(Q) == n
    two = np.vstack([V, V + [100, 0, 0]]), np.vstack([Q, Q + n])
    assert S.check_open(*two, 2) == (None, "in 2 pieces")
    # (two inner points, far apart on the net, made one: every edge still has its two quads)
    a, b = 16, 32
    W, P = np.delete(V, b, axis=0), np.where(Q == b, a, Q)
    P = np.where(P > b, P - 1, P)
    assert S.check_open(W, P, 1) == (None, "it touches itself at a corner")


def test_the_coarsest_net_that_holds_the_tolerance_is_taken(monkeypatch):
    """The faces rise with the net's points: a loose tolerance gives fewer, a tight one more, and both hold it."""
    asked = []
    real = S.remesh_open
    monkeypatch.setattr(S, "remesh_open", lambda V, F, target, *a, **k: (asked.append(target), real(V, F, target, *a, **k))[1])
    sh = egg()
    _, lines = convert(sh, monkeypatch, True, 0.06)
    assert asked == sorted(asked) and any("Built 1 plain" in m for m in lines), lines
    off = [float(m.split("max ")[1]) for m in lines if m.startswith("Surface deviation")]
    assert len(off) > 1 and off[-1] <= 0.06 and all(o > 0.06 for o in off[:-1])


def test_the_remesher_is_told_of_borders_only_when_asked(monkeypatch):
    got = []

    def child(V, F, tv, crease, command=None, **kw):
        got.append(kw)
        return np.zeros((4, 3)), np.array([[0, 1, 2, 3]])
    monkeypatch.setattr(remesh_guard, "run_child", child)
    remesh_guard.remesh(np.zeros((3, 3)), np.array([[0, 1, 2]]), 50)
    remesh_guard.remesh(np.zeros((3, 3)), np.array([[0, 1, 2]]), 50, align=True)
    assert got == [{}, {"align": True}]


def convert(sh, monkeypatch, on, tol=0.03, cells=False, calm=False):
    """on: the net that ends at the finds; cells: the freeform cells where it fails; calm: a calm net first (the switches, however they stand outside)."""
    from OCP.BRep import BRep_Builder
    from mmm import calmnet, quicksweep
    from mmm.pipeline import Options
    from test_remesh_guard import Log

    monkeypatch.setattr(smooth, "BORDER", on)
    monkeypatch.setattr(quicksweep, "ON", cells)
    monkeypatch.setattr(calmnet, "ON", calm)
    log = Log()
    log.progress = lambda *a: None
    return smooth.convert_body_smooth(BRep_Builder(), [sh], tol, Options(quality=0.3), log, []), log.lines


@pytest.mark.parametrize("square", [0.0, 1.0])
def test_a_foot_becomes_one_plane_of_a_sound_solid(monkeypatch, tmp_path, square):
    from OCP.BRepCheck import BRepCheck_Analyzer
    from mmm import stepio

    sh = egg(square=square)
    shape, lines = convert(sh, monkeypatch, True)
    stepio.write_step(shape, str(tmp_path / "a.step"))
    back = stepio.read_step(str(tmp_path / "a.step"))
    planes = planes_of(back)
    assert BRepCheck_Analyzer(back).IsValid() and len(planes) == 1, lines
    assert stepio.area(planes[0]) == pytest.approx(foot_area(sh), rel=0.01)
    assert stepio.volume(back) == pytest.approx(sh.volume, rel=0.01)


def test_a_net_that_fails_leaves_the_closed_one(monkeypatch):
    def fails(*a, **k):
        raise S.NoBorder("on purpose")
    sh = egg()
    monkeypatch.setattr(S, "remesh_open", fails)
    monkeypatch.setattr(S, "simple_open", fails)
    shape, lines = convert(sh, monkeypatch, True)
    assert not planes_of(shape) and any("on purpose" in m for m in lines)
    today, plain = convert(sh, monkeypatch, False)
    assert lines[-len(plain):] == plain


def test_first_the_net_then_the_cells_then_a_closed_net(monkeypatch):
    """The order inside: the net between the finds, the cells where it fails, one closed net last."""
    from mmm import quicksweep

    def fails(*a, **k):
        raise S.NoBorder("on purpose")
    sh = egg()
    monkeypatch.setattr(quicksweep, "cover", lambda *a: pytest.fail("the net stands: no cell is asked for"))
    shape, lines = convert(sh, monkeypatch, True, cells=True)
    assert len(planes_of(shape)) == 1 and any("Built 1 plain" in m for m in lines)
    monkeypatch.undo()
    monkeypatch.setattr(S, "net_shell", fails)
    shape, lines = convert(sh, monkeypatch, True, cells=True)
    assert len(planes_of(shape)) == 1 and any("Freeform surfaces between the plain ones are tried instead" in m for m in lines)
    monkeypatch.setattr(quicksweep, "cover", lambda *a: None)
    shape, lines = convert(sh, monkeypatch, True, cells=True)
    assert not planes_of(shape) and any("its flats too" in m for m in lines)


def test_a_shell_with_a_face_missing_is_no_result(monkeypatch):
    """Each face is sound, and the volume of what is left is near the mesh's: only the open edges tell."""
    from mmm import brep

    whole = brep.BRepAssembler.shell_from_faces
    small = lambda self, faces: whole(self, sorted(faces, key=foot_area_of)[1:])        # noqa: E731
    sh = egg()
    today, plain = convert(sh, monkeypatch, False)
    monkeypatch.setattr(brep.BRepAssembler, "shell_from_faces", small)
    shape, lines = convert(sh, monkeypatch, True, cells=True)
    assert any("a face is missing" in m for m in lines) and any("A face of it is missing" in m for m in lines)
    assert not planes_of(shape) and lines[-len(plain):] == plain


def foot_area_of(face):
    from mmm import stepio
    return stepio.area(face)


@pytest.mark.parametrize("preset, asked", [("smooth", True), ("auto", False)])
def test_plain_surfaces_are_looked_for_where_smooth_was_chosen(monkeypatch, tmp_path, preset, asked):
    """Auto sends a sculpted body Smooth's way too; it gets one closed net there."""
    import trimesh
    from mmm import pipeline, quicksweep
    from mmm.report import Reporter

    looked = []
    monkeypatch.setattr(quicksweep, "ON", True)
    monkeypatch.setattr(smooth, "BORDER", True)
    monkeypatch.setattr(quicksweep, "swept_shell", lambda *a, **k: looked.append(1))
    monkeypatch.setattr(pipeline, "choose_preset_body", lambda *a, **k: ("smooth", None))
    sh = egg(nt=24, nz=14)
    trimesh.Trimesh(sh.V, sh.F, process=False).export(str(tmp_path / "egg.stl"))
    res = pipeline.convert(str(tmp_path / "egg.stl"), str(tmp_path / "egg.step"), pipeline.Options(preset=preset, quality=0.3), Reporter(quiet=True))
    assert res["preset"] == "smooth" and bool(looked) == asked


def block_with_a_bump(round_=False, n=24):
    """A flat part with one freeform top, its walls four planes, or one cylinder (round_), that end in it."""
    import manifold3d as m3

    g = np.linspace(-1, 1, n + 1)
    x, y = np.meshgrid(g * 20, g * 14, indexing="ij")
    T = np.stack([x, y, 12 + 1.5 * np.sin(x / 7) * np.cos(y / 6)], 2).reshape(-1, 3)
    i = np.arange((n + 1) ** 2).reshape(n + 1, n + 1)
    a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
    rim = np.r_[i[:-1, 0], i[-1, :-1], i[:0:-1, -1], i[0, :0:-1]]
    k, m = len(T), len(rim)
    e = np.arange(m)
    f = (e + 1) % m
    F = np.vstack([np.c_[a, b, c], np.c_[a, c, d], np.c_[k + e, k + f, rim[f]], np.c_[k + e, rim[f], rim[e]], np.c_[np.full(m, k + m), k + f, k + e]])
    V = np.vstack([T, T[rim] * [1, 1, 0], [[0, 0, 0]]])
    if round_:
        s = m3.Manifold(m3.Mesh(vert_properties=V.astype(np.float32), tri_verts=F.astype(np.uint32))) ^ m3.Manifold.cylinder(40, 11, 11, 360).translate([0, 0, -10])
        o = s.to_mesh()
        V, F = np.asarray(o.vert_properties, float)[:, :3], np.asarray(o.tri_verts, np.int64)
    return Shell(V, F)


@pytest.mark.parametrize("round_, plain", [(False, {"plane": 5}), (True, {"plane": 1, "cylinder": 1})])
def test_a_net_ends_at_walls_that_meet_at_edges_and_at_a_round_wall(monkeypatch, tmp_path, round_, plain):
    from OCP.BRepCheck import BRepCheck_Analyzer
    from mmm import stepio

    sh = block_with_a_bump(round_)
    assert sh.closed and sh.volume > 0
    shape, lines = convert(sh, monkeypatch, True)
    stepio.write_step(shape, str(tmp_path / "a.step"))
    back = stepio.read_step(str(tmp_path / "a.step"))
    assert BRepCheck_Analyzer(back).IsValid(), lines
    kinds = kinds_of(back)
    assert {k: kinds.get(k, 0) for k in plain} == plain, (kinds, lines)
    assert stepio.volume(back) == pytest.approx(sh.volume, rel=0.003)


def kinds_of(shape):
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_BSplineSurface, GeomAbs_Cylinder, GeomAbs_Plane
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    names = {GeomAbs_Plane: "plane", GeomAbs_Cylinder: "cylinder", GeomAbs_BSplineSurface: "smooth"}
    out, ex = {}, TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        k = names.get(BRepAdaptor_Surface(TopoDS.Face(ex.Current())).GetType(), "other")
        out[k] = out.get(k, 0) + 1
        ex.Next()
    return out


def test_off_nothing_looks_for_plain_surfaces(monkeypatch):
    from mmm import quicksweep

    monkeypatch.setattr(quicksweep, "ON", False)
    monkeypatch.setattr(quicksweep, "find", lambda *a: pytest.fail("asked"))
    convert(egg(-np.pi / 2), monkeypatch, False)
