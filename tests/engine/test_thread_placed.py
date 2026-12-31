"""Threads taken out of the mesh and joined on again from their numbers (mms2c/placed.py, DESIGN_THREAD_PLACED)."""
import math

import manifold3d as m3
import numpy as np
import pytest

from mms2c import features, merged, placed, threads

TAU = 2 * math.pi
LEAD, CREST = 1.25, 4.0
ROOT = CREST - 0.541266 * LEAD
NODES = [(0, ROOT), (5 * LEAD / 16, CREST), (7 * LEAD / 16, CREST), (3 * LEAD / 4, ROOT)]     # an ISO turn, as the rod that fills it


def _rod(z0, z1, n=48, step=0.0, nodes=NODES):
    """A threaded rod cut square at z0 and z1, n flats a turn, as a manifold. step: made of slabs, as threads.scad does it, each beginning
    this much higher than the last one ended."""
    if step:
        n *= 2                  # (every other flat is a step between two slabs, in one place round the axis)
    turn = (lambda j: j / n) if not step else (lambda j: j // 2 * 2 / n)
    N, V, at = (math.ceil((z1 - z0) / LEAD) + 3) * n, [], {}
    for i, (z, r) in enumerate(nodes):
        for j in range(N + 1 + (n if i == 0 else 0)):
            at[i, j] = len(V)
            V.append((r * math.cos(TAU * turn(j)), r * math.sin(TAU * turn(j)), z0 - 2 * LEAD + z + LEAD * turn(j) + step * (j % 2)))
    F = []
    for i in range(4):
        for j in range(N):
            c, d = (at[i + 1, j], at[i + 1, j + 1]) if i < 3 else (at[0, j + n], at[0, j + n + 1])
            F += [(at[i, j], at[i, j + 1], d), (at[i, j], d, c)]
    for j0, way in ((0, 1), (N, -1)):
        V.append((0, 0, z0 - 1.5 * LEAD + LEAD * j0 / n))
        A, ring = len(V) - 1, [at[i, j0] for i in range(4)] + [at[0, j0 + n]]
        F += [t[::way] for t in [(A, a, b) for a, b in zip(ring, ring[1:])] + [(A, at[0, j + 1], at[0, j]) for j in range(j0, j0 + n)]]
    m = m3.Manifold(m3.Mesh64(vert_properties=np.array(V, float), tri_verts=np.array(F, np.uint64)))
    assert m.status() == m3.Error.NoError and m.volume() > 0
    return m ^ _cyl(20, z0, z1)


def _cyl(r, z0, z1, r2=None, n=96):
    return m3.Manifold.cylinder(z1 - z0, r, r if r2 is None else r2, n).translate((0, 0, z0))


def _bolt(n=48, tip=96):
    end = _cyl(5, -1, 4.1, n=tip) + _cyl(5, 4, 7, 2, tip)            # (a chamfer at 45 degrees from the crest's 4 at height 5 to 3 at 6)
    return (_rod(0, 6, n) ^ end) + _cyl(7, -3, 0)


def _nut():
    return _cyl(7, 0, 5) - _rod(-2.5, 7) - _cyl(5.4, -1, 1.2, 3.2) - _cyl(3.2, 3.8, 6, 5.4)


def _read(m, inside, z0, z1):
    """(mesh, thread, facets) as the thread search gives them, from the known numbers: only the search itself is left out."""
    q = m.to_mesh64()
    V, F = np.asarray(q.vert_properties)[:, :3].astype(np.float32).astype(float), np.asarray(q.tri_verts).astype(np.int64)
    mesh = features.Mesh(V, F)
    t = threads.Helical(np.zeros(3), np.array([0, 0, 1.0]), LEAD / TAU, NODES + [(NODES[0][0] + LEAD, NODES[0][1])], inside)
    # (heights of the profile are for the angle 0 of the thread's own frame, the rod's for the angle 0 of x)
    turn = math.atan2(*(np.array([1.0, 0, 0]) @ np.c_[t.e2, t.e1]))
    t = threads.Helical(np.zeros(3), np.array([0, 0, 1.0]), LEAD / TAU,
                        [(z - turn * LEAD / TAU, r) for z, r in NODES + [(NODES[0][0] + LEAD, NODES[0][1])]], inside)
    t.outer = CREST
    off = np.abs(t.signed(V)) <= threads.piece_tol(t)
    on = [f for f in range(len(mesh.farea)) if off[mesh.fverts[f]].all() and abs(mesh.fn[f][2]) < 0.99
          and V[mesh.fverts[f], 2].min() > z0 - 1e-3 and V[mesh.fverts[f], 2].max() < z1 + 1e-3]
    return mesh, t, np.concatenate([mesh.ftris[f] for f in on])


def _plain(r, z0, z1, bore=0.0):
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
    from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
    up = gp_Ax2(gp_Pnt(0, 0, z0), gp_Dir(0, 0, 1))
    s = BRepPrimAPI_MakeCylinder(up, r, z1 - z0).Shape()
    return BRepAlgoAPI_Cut(s, BRepPrimAPI_MakeCylinder(up, bore, z1 - z0).Shape()).Shape() if bore else s


def _wholes(shape):
    """For each face the number of the one it is a piece of: a crest or a root is made in pieces, neighbours on one cylinder or cone parted by a line along its axis."""
    import collections

    from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Cone, GeomAbs_Cylinder, GeomAbs_Line
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    ex, on, lines = TopExp_Explorer(shape, TopAbs_FACE), [], collections.defaultdict(set)
    while ex.More():
        a = BRepAdaptor_Surface(TopoDS.Face(ex.Current()))
        kind = a.GetType()
        on.append(round(a.Cylinder().Radius(), 5) if kind == GeomAbs_Cylinder else tuple(round(x, 4) for x in a.Cone().Apex().Coord()) if kind == GeomAbs_Cone else None)
        e = TopExp_Explorer(ex.Current(), TopAbs_EDGE)
        while e.More():
            if BRepAdaptor_Curve(TopoDS.Edge(e.Current())).GetType() == GeomAbs_Line:
                lines[hash(e.Current())].add(len(on) - 1)
            e.Next()
        ex.Next()
    whole = list(range(len(on)))
    for two in lines.values():
        a, b = min(two), max(two)
        if a != b and on[a] is not None and on[a] == on[b]:
            whole = [whole[a] if w == whole[b] else w for w in whole]
    return whole


def _faces(shape):
    return len(set(_wholes(shape)))


def _areas(shape):
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    from mmm import fidelity
    out = {}
    for f, whole in zip(fidelity._Faces(shape).faces, _wholes(shape)):
        g = GProp_GProps()
        BRepGProp.SurfaceProperties_s(f, g)
        out[whole] = out.get(whole, 0.0) + g.Mass()
    return list(out.values())


def test_a_bolts_thread_is_read_taken_out_and_joined_on():
    mesh, t, on = _read(_bolt(), True, 0, 6)
    s = placed._seat(mesh, t, on)
    assert s.outside and s.bore == 0 and s.z[1] - s.z[0] == pytest.approx(6, abs=1e-5)
    (za, ra, zb, rb), = s.cones
    assert (rb - ra) / (zb - za) == pytest.approx(-1, abs=1e-3) and rb == pytest.approx(3, abs=1e-3)
    left = placed._emptied(placed._as_manifold(mesh.pts, mesh.tris), s)
    assert s.open == [False, True]
    assert left.volume() == pytest.approx(_cyl(7, -3, 0).volume(), rel=1e-5)       # (the head alone: the free end needs no rod)
    shape = placed._joined(_plain(7, -3, 0), [s])
    assert _faces(shape) <= 9                      # head 3, thread 4, chamfer, end
    there, back = placed._confirmed(shape, mesh, [s], 0.01)
    assert there < 0.01


def test_a_nuts_thread_is_filled_and_cut_again():
    mesh, t, on = _read(_nut(), False, 0, 5)
    s = placed._seat(mesh, t, on)
    assert not s.outside and len(s.cones) == 2
    left = placed._emptied(placed._as_manifold(mesh.pts, mesh.tris), s)
    assert s.open == [True, True]
    assert left.volume() == pytest.approx((_cyl(7, 0, 5) - placed._tube(s, 0, s.core, -5, 5)).volume(), rel=1e-4)
    shape = placed._joined(_plain(7, 0, 5, s.core), [s])
    assert _faces(shape) <= 10                     # outside 3, thread 4, two countersinks, and a chip of a flank
    placed._confirmed(shape, mesh, [s], 0.01)


def test_a_solid_with_no_thread_or_another_is_refused():
    mesh, t, on = _read(_bolt(), True, 0, 6)
    s = placed._seat(mesh, t, on)
    with pytest.raises(placed.NotPlaced):
        placed._confirmed(_plain(4, 0, 6), mesh, [s], 0.01)
    s.nodes = [(z + LEAD / 3, r, b) for z, r, b in s.nodes]      # (a third of a turn off: the volume can't tell)
    shape = placed._joined(_plain(7, -3, 0), [s])
    with pytest.raises(placed.NotPlaced, match="stands|chamfer"):
        placed._confirmed(shape, mesh, [s], 0.01)


def test_what_reaches_into_a_thread_leaves_it_to_the_usual_way():
    mesh, t, on = _read(_bolt() - _cyl(1, -9, 9).rotate((90, 0, 0)).translate((0, 0, 2.5)), True, 0, 6)      # (a cross hole)
    with pytest.raises(placed.NotPlaced):
        placed._seat(mesh, t, on)


def test_a_thread_on_a_thin_shaft_leaves_the_shaft_in_one_piece():
    shaft = _rod(0, 6) + _cyl(2, -4, 0.5) + _cyl(2, 5.5, 10)
    mesh, t, on = _read(shaft, True, 0, 6)
    left = placed._emptied(placed._as_manifold(mesh.pts, mesh.tris), placed._seat(mesh, t, on))
    assert len(left.decompose()) == 1


def test_half_a_thread_is_not_made_whole():
    half = _bolt() - m3.Manifold.cube((20, 20, 20), True).translate((10, 0, 0))      # (the cut face has all its corners on the thread)
    mesh, t, on = _read(half, True, 0, 6)
    with pytest.raises(placed.NotPlaced, match="reaches into it"):
        placed._seat(mesh, t, np.arange(len(mesh.tris))[(np.abs(t.signed(mesh.pts)) <= threads.piece_tol(t))[mesh.tris].all(1)])


def _saved(m, path):
    q = m.to_mesh64()
    merged._write_stl(path, np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts).astype(np.int64))
    return path


@pytest.mark.parametrize("on", [False, True])
def test_the_switch(monkeypatch, tmp_path, on):
    path, asked, usual = _saved(_bolt(), tmp_path / "bolt.stl"), [], []
    monkeypatch.setattr(placed, "ON", on)
    monkeypatch.setattr(placed, "convert", lambda *a: asked.append(a) or {"placed": True})
    monkeypatch.setattr(merged, "_convert_usual", lambda *a: usual.append(a) or {"placed": False})
    assert merged.convert_file(path, tmp_path / "bolt.step") == {"placed": on}
    assert len(asked) == int(on) and len(usual) == int(not on)


class _Log:
    def __init__(self):
        self.lines = []

    def log(self, m, *a):
        self.lines.append(m)
    warn = log

    def result(self, res):
        pass

    def stage(self, *a):
        pass
    progress = stage


def _fake_engine(monkeypatch, mesh, t, on, rest):
    """The engine as convert calls it, without its hours: its front asks look on the bolt, its plain part is `rest`."""
    from mmm import stepio
    calls = []
    monkeypatch.setattr(threads, "find", lambda m, pool, told=None: calls.append("find") or [(t, np.unique(m.facet_of[on]))])

    def usual(p, o, r, b):
        calls.append("usual")
        if len(calls) != 1 and "plain" not in str(p):
            return {"way": "usual"}
        if "plain" in str(p):
            stepio.write_step(rest, str(o), "plain")
            return {"valid": True, "sound": True, "fidelity": {"ok": True}}
        placed.front(None, [mesh.tris], {"repairs": ["1 hole filled"]}, None)          # (as convert._prepare_rest says it)
        return placed.look(features.Mesh(mesh.pts, mesh.tris), mesh.tris, np.arange(len(mesh.farea)), {}) and {"way": "usual"}
    return usual, calls


@pytest.mark.parametrize("choice", ["real", "plain"])
def test_a_found_thread_stops_the_conversion_and_is_placed(monkeypatch, tmp_path, choice):
    from mms2c import threadnames
    from mmm import pipeline, stepio
    monkeypatch.setattr(threadnames, "ON", True)
    mesh, t, on = _read(_bolt(), True, 0, 6)
    usual, calls = _fake_engine(monkeypatch, mesh, t, on, _plain(7, -3, 0))
    out = tmp_path / "bolt.step"
    res = placed.convert(str(_saved(_bolt(), tmp_path / "bolt.stl")), str(out), 0.9, _Log(), usual, pipeline.Options(threads=choice))
    assert calls == ["usual", "find", "usual"]                      # (the search is asked once)
    assert res["threads"]["given"] == choice and res["threads"]["found"][0]["size"] == "M8 x 1.25"
    assert res["threads"]["found"][0]["length"] == pytest.approx(6, abs=1e-4)
    assert res["mesh_check"]["repairs"] == ["1 hole filled"] and res["solids"] == 1       # (what was mended is the file's, not the plain part's)
    shape = stepio.read_step(str(out))
    assert stepio.is_valid(shape) and (b"M8 x 1.25 crest" in out.read_bytes()) == (choice == "real")
    if choice == "plain":
        want = math.pi * (49 * 3 + 16 * 5 + (16 + 12 + 9) / 3)      # (head, rod of 8, chamfer from 4 to 3)
        assert stepio.volume(shape) == pytest.approx(want, rel=1e-3)


def test_a_thread_that_cant_be_placed_goes_the_usual_way_unasked_again(monkeypatch, tmp_path):
    from mmm import pipeline
    mesh, t, on = _read(_bolt(), True, 0, 6)
    usual, calls = _fake_engine(monkeypatch, mesh, t, on, None)
    monkeypatch.setattr(placed, "_seat", lambda *a: (_ for _ in ()).throw(placed.NotPlaced("not here")))
    log = _Log()
    res = placed.convert(str(_saved(_bolt(), tmp_path / "bolt.stl")), str(tmp_path / "o.step"), 0.9, log, usual, pipeline.Options())
    assert res == {"way": "usual"} and calls == ["usual", "find", "usual"] and any("not here" in m for m in log.lines)
    placed._watch["known"] = (mesh, "the same", {})
    assert placed.look(features.Mesh(mesh.pts, mesh.tris), mesh.tris, np.arange(len(mesh.farea)), {}) == "the same"
    placed._watch["known"] = None


def test_the_numbers_are_read_from_the_corners():
    mesh, t, on = _read(_bolt(), True, 0, 6)
    off = threads.Helical(t.a, t.d, t.pitch * 1.0003, t.profile, True)      # (as far out as the search leaves a lead)
    off.outer = CREST
    new, tris, bulges = placed._numbers(mesh, off, np.unique(mesh.facet_of[on]))
    assert new.lead == pytest.approx(LEAD, abs=1e-6) and len(tris) > 0.9 * len(on) and not any(bulges) and new.k == 0
    V = mesh.pts[np.unique(mesh.tris[on])]
    assert np.median(np.abs(new.signed(V))) < 1e-6          # (corners a cut left on the flats' edges stand inside the thread)


@pytest.mark.parametrize("taper", [0.0, 1 / 32])
def test_a_rounded_or_tapered_thread_is_built_too(taper):
    from mms2c import threadplace
    from mmm import stepio
    s = placed.Seat()
    s.a, s.d, s.x, s.y = np.array([1.0, 2, 3]), np.array([0, 0, 1.0]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
    s.lead, s.hand, s.k, s.off, s.cones = 2.0, -1.0, taper, 1e-6, []
    s.nodes = [(*n, 0.0)[:3] for n in threadplace.pipe(20, 2.0)]
    solid = placed._solid(s, -4.0, 4.0)
    want = threadplace.exact_volume(threadplace.Thread(lead=2.0, profile=s.nodes, z0=-4, z1=4, hand=-1, taper=taper))
    assert stepio.is_valid(solid) and stepio.volume(solid) == pytest.approx(want, rel=1e-3)


def _sweep(nodes, u0, u1, n=48):
    """A closed outline screwed from u0 to u1, as a manifold (its flats' two triangles split one way)."""
    U, V, F, m = np.linspace(u0, u1, math.ceil((u1 - u0) / TAU * n) + 1), [], [], len(nodes)
    for u in U:
        V += [(r * math.cos(u), r * math.sin(u), h + 4 * u / TAU) for h, r in nodes]
    for j in range(len(U) - 1):
        for i in range(m):
            a, b, c, d = j * m + i, j * m + (i + 1) % m, (j + 1) * m + i, (j + 1) * m + (i + 1) % m
            F += [(a, c, d), (a, d, b)]
    for j, way in ((0, 1), (len(U) - 1, -1)):
        F += [(j * m, j * m + i, j * m + i + 1)[::way] for i in range(1, m - 1)]
    s = m3.Manifold(m3.Mesh64(vert_properties=np.array(V, float), tri_verts=np.array(F, np.uint64)))
    if s.status() != m3.Error.NoError or s.volume() < 0:
        s = m3.Manifold(m3.Mesh64(vert_properties=np.array(V, float), tri_verts=np.array(F, np.uint64)[:, ::-1]))
    assert s.status() == m3.Error.NoError and s.volume() > 0
    return s


@pytest.mark.parametrize("outside", [True, False])
def test_a_ridge_with_two_flat_ends_on_a_wall_is_placed(outside):
    """A bottle's neck and its lid: the ridge begins and ends in the middle of a round wall."""
    wall, tip, into = (18, 20, 17) if outside else (20, 18, 21)
    ridge = _sweep([(-0.3, into), (0.6, tip), (1.9, tip), (2.8, into)], 0, 1.5 * TAU)
    part = (m3.Manifold.cylinder(14, 18, 18, 48).translate((0, 0, -3)) + ridge - _cyl(15, -9, 20)) if outside \
        else m3.Manifold.cylinder(14, 23, 23, 96).translate((0, 0, -3)) - (m3.Manifold.cylinder(30, 20, 20, 48).translate((0, 0, -9)) - ridge)
    q = part.to_mesh64()
    V, F = np.asarray(q.vert_properties)[:, :3].astype(np.float32).astype(float), np.asarray(q.tri_verts).astype(np.int64)
    mesh = features.Mesh(V, F)
    slope = 0.9 / 3
    low = [0.6 - slope * 2, 1.9 + slope * 2]
    t = threads.Helical(np.zeros(3), np.array([0, 0, 1.0]), 4 / TAU, [(0, wall), (1, tip), (2, wall), (4, wall)], outside)
    turn = math.atan2(*(np.array([1.0, 0, 0]) @ np.c_[t.e2, t.e1]))
    prof = np.array([(low[0], wall), (0.6, tip), (1.9, tip), (low[1], wall), (low[0] + 4, wall)]) - [turn * 4 / TAU, 0]
    t = threads.Helical(np.zeros(3), np.array([0, 0, 1.0]), 4 / TAU, prof, outside)
    t.outer = 20
    r = np.hypot(V[:, 0], V[:, 1])
    up = np.abs(r - wall) > 0.5
    on = np.nonzero((np.abs(t.signed(V)) < 0.05)[F].all(1) & up[F].any(1) & (np.abs(mesh.tn[:, 2]) < 0.999))[0]
    on = on[np.abs(np.einsum("ij,ij->i", mesh.tn[on], np.cross([0, 0, 1.0], V[F[on]].mean(1) * [1, 1, 0]))) < 0.5 * 20]
    s = placed._seat(mesh, t, on)
    assert len(s.ridges) == 1 and s.wall == wall and s.ridges[0][2] - s.ridges[0][1] == pytest.approx(1.5 * TAU, abs=1e-4)
    left = placed._emptied(placed._as_manifold(V, F), s)
    assert len(left.decompose()) == 1
    assert tuple(np.add(s.z, s.a[2])) == pytest.approx((-3, 11), abs=1e-5)
    rest = _plain(s.core, -3, 11, 15) if outside else _plain(23, -3, 11, s.core)
    shape = placed._joined(rest, [s])
    assert _faces(shape) <= 10                      # wall, crest, two flanks, two ends, the bore or the skin, two rings, and one for a seam
    placed._confirmed(shape, mesh, [s], 0.02)


def test_a_thread_made_of_slabs_is_placed():
    """threads.scad's own: its slabs miss each other by a hair, and the steps between them face round the axis as a cut's face does."""
    mesh, t, on = _read(_rod(0, 6, 48, 0.0006), True, 0, 6)
    along = np.abs(np.einsum("ij,ij->i", mesh.tn, np.cross([0, 0, 1.0], mesh.pts[mesh.tris].mean(1) * [1, 1, 0]))) / np.linalg.norm(mesh.pts[mesh.tris].mean(1)[:, :2], axis=1).clip(1e-9)
    assert (along > 0.99).sum() > 100
    s = placed._seat(mesh, t, on)
    shape = placed._joined(None, [s])
    assert _faces(shape) == 6
    placed._confirmed(shape, mesh, [s], 0.01, 0.0, mesh.pts)


def test_a_thread_cut_square_on_a_longer_shaft_ends_where_it_is_cut():
    """The shaft is as thick as the thread's root, and is read with it."""
    n = 48
    shaft = m3.Manifold.cylinder(14, ROOT, ROOT, n).translate((0, 0, -4))
    mesh, t, on = _read(_rod(0, 6, n) + shaft, True, -4, 10)
    s = placed._seat(mesh, t, on)
    assert tuple(np.add(s.z, s.a[2])) == pytest.approx((0, 6), abs=1e-5)
    left = placed._emptied(placed._as_manifold(mesh.pts, mesh.tris), s)
    assert len(left.decompose()) == 1
    placed._confirmed(placed._joined(_plain(ROOT, -4, 10), [s]), mesh, [s], 0.01)


def test_a_thread_the_mesh_does_not_confirm_is_not_kept_from_the_other_steps(monkeypatch):
    from types import SimpleNamespace
    from mmm import threadkept
    monkeypatch.setattr(threadkept, "KEPT", True)
    for sure in (True, False):
        t = threads.Helical(np.zeros(3), np.array([0, 0, 1.0]), LEAD / TAU, NODES + [(LEAD, ROOT)], True)
        t.unsure = not sure
        crest = threads.Flank(t, NODES[1], NODES[2])
        assert threadkept.own(merged._thread_flat(crest)) == sure and threadkept.own(SimpleNamespace(model=crest)) == sure


def _turn(*deg):
    a, b, c = np.radians(deg)
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Z @ Y @ X


def _read_turned(m, inside, z0, z1, R):
    """_read of the part turned by R, about the origin and moved."""
    mesh, t, on = _read(m, inside, z0, z1)
    at = np.array([3.0, -7.0, 11.0])
    V = (mesh.pts @ R.T + at).astype(np.float32).astype(float)
    new = threads.Helical(at, R @ np.array([0, 0, 1.0]), LEAD / TAU, t.profile, inside)
    angle = lambda h, x: math.atan2(x @ h.e2, x @ h.e1)
    # (a Helical's heights are along its axis from the origin, not from its own point)
    shift = (angle(t, np.array([1.0, 0, 0])) - angle(new, R @ np.array([1.0, 0, 0]))) * LEAD / TAU + float(at @ new.d)
    shift -= LEAD * math.floor((t.profile[0][0] + shift) / LEAD)         # (and its outline starts within the first lead)
    new = threads.Helical(at, R @ np.array([0, 0, 1.0]), LEAD / TAU, t.profile + [shift, 0], inside)
    new.outer = CREST
    return features.Mesh(V, mesh.tris), new, on


def _solid_of(rods, R):
    """The plain part [(radius, from, to, bore)] turned as _read_turned turns its mesh."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
    from OCP.gp import gp_Trsf
    shape = None
    for r, z0, z1, bore in rods:
        one = _plain(r, z0, z1, bore)
        shape = one if shape is None else BRepAlgoAPI_Fuse(shape, one).Shape()
    T, M = gp_Trsf(), np.c_[R, [3.0, -7.0, 11.0]]
    T.SetValues(*M.ravel().tolist())
    return BRepBuilderAPI_Transform(shape, T, True).Shape()


def _spun(*outline):
    """An outline [(radius, height)] turned round the axis: one solid (two that only touch keep stray corners between them)."""
    return m3.CrossSection([list(outline)], m3.FillRule.NonZero).revolve(96)


PAST = 0.05             # how far the flanks of a cutter run on past the crest, so that the crest is the shaft's own wall
CUTTER = [NODES[0], (NODES[1][0] + PAST / 0.541266 * 5 / 16, CREST + PAST), (NODES[2][0] - PAST / 0.541266 * 5 / 16, CREST + PAST), NODES[3]]


def _grooved(shaft, *ring):
    """A shaft with the thread's groove cut into it where the ring (an outline [(radius, height)]) lets the cutter reach."""
    low, high = min(z for _, z in ring), max(z for _, z in ring)
    return shaft - (_spun(*ring) - _rod(LEAD * math.floor(low / LEAD - 1), high + LEAD, 96, 0.0, CUTTER))


def _runout_bolt(length=10.0):
    """Head, a smooth shank as thick as the crest, a groove that runs out over a cone at the shank, a chamfer at the tip."""
    shaft = _spun((0, -7), (7, -7), (7, -4), (CREST, -4), (CREST, length - 1), (CREST - 1, length), (0, length))
    return _grooved(shaft, (CREST - 1, 1), (6, -2), (6, length + 1), (CREST - 1, length + 1))


def _headed_bolt(wide, tall):
    """An ordinary hex bolt's end at its head: the groove runs out over a cone that goes on past the crest to the head's underside."""
    low = ROOT - 0.3
    shaft = _spun((0, -7), (7, -7), (7, -tall), (wide, -tall), (low, -tall + (wide - low)), (0, -tall + (wide - low)))
    rod = _spun((0, -4), (CREST, -4), (CREST, 9), (CREST - 1, 10), (0, 10)) - (_spun((low, -4.5), (6, -4.5), (6, 11), (low, 11)) - _rod(LEAD * -6, 11 + LEAD, 96, 0.0, CUTTER))
    return rod + shaft


def _runout_stud():
    return _grooved(_cyl(CREST, -4, 14), (CREST - 1, 1), (6, -2), (6, 12), (CREST - 1, 9))


def _runout_nut():
    """The groove runs in to a bore as wide as the thread's own."""
    hole = _rod(-2.5, 8, 96) ^ (_cyl(6, -3, 6) + _cyl(ROOT + 2, 6, 8, ROOT))
    return _cyl(9, 0, 10) - hole - _cyl(ROOT, 7.9, 11)


@pytest.mark.parametrize("R", [np.eye(3), _turn(31, -47, 12)], ids=["plain", "turned"])
@pytest.mark.parametrize("part, inside, ends, chamfers, runouts, plain, faces", [
    (_runout_bolt(), True, (0, 10), 1, 1, [(CREST, -4, 0, 0), (7, -7, -4, 0)], 11),
    (_runout_stud(), True, (0, 10), 0, 2, [(CREST, -4, 0, 0), (CREST, 10, 14, 0), ("core", 0, 10, 0)], 10),
    (_runout_nut(), False, (0, 8), 0, 1, [(9, 0, 8, "core"), (9, 8, 10, ROOT)], 9),
    (_runout_bolt(3.4), True, (0, 3.4), 1, 1, [(CREST, -4, 0, 0), (7, -7, -4, 0)], 11),
    (_headed_bolt(4.2, 1.5), True, (-1.5, 10), 1, 1, [(7, -7, -1.5, 0)], 10)], ids=["bolt", "stud", "nut", "short", "head"])
def test_a_groove_that_runs_out_over_a_cone(part, inside, ends, chamfers, runouts, plain, faces, R):
    """A chamfer is cut away, a run-out is a cone the thread keeps; which is which the mesh says, at either end."""
    mesh, t, on = _read_turned(part, inside, *ends, R)
    s = placed._seat(mesh, t, on)
    assert (len(s.cones), len(s.runouts)) == (chamfers, runouts)
    assert s.z[1] - s.z[0] == pytest.approx(ends[1] - ends[0], abs=1e-4)
    left = placed._emptied(placed._as_manifold(mesh.pts, mesh.tris), s)
    assert len(left.decompose()) == 1
    rods = [tuple(s.core if x == "core" else x for x in rod) for rod in plain]
    shape = placed._joined(_solid_of(rods, R), [s])
    placed._confirmed(shape, mesh, [s], 0.01)
    assert _faces(shape) <= faces + runouts and min(_areas(shape)) > 0.01         # (each may part a flank in two)


def test_a_cone_that_touches_no_end_of_the_thread_is_the_parts():
    """A cone round the middle of a thread is neither its chamfer nor its run-out: what stands in it goes the usual way."""
    m = _rod(0, 10, 96) + _cyl(ROOT - 0.2, 4, 5, CREST) + _cyl(CREST, 5, 6, ROOT - 0.2)
    mesh, t, on = _read(m, True, 0, 10)
    with pytest.raises(placed.NotPlaced):
        placed._seat(mesh, t, on)


def test_a_collars_chamfer_behind_a_flat_ring_is_not_the_threads():
    collar = _cyl(CREST - 0.6, -0.6, 0, CREST)
    mesh, t, on = _read(_rod(0, 6, 96) + collar, True, 0, 6)
    s = placed._seat(mesh, t, on)
    assert not s.cones and not s.runouts and tuple(np.add(s.z, s.a[2])) == pytest.approx((0, 6), abs=1e-5)


def test_a_chamfer_that_goes_on_over_a_stub_ends_the_thread_at_its_ledge():
    """The thread is cut square at 6, a plain cone goes on from there: the same cone cuts both."""
    tip = _cyl(5, -1, 5.01) + _cyl(4.7, 5, 9, 0.7)
    mesh, t, on = _read(((_rod(0, 6, 96) + _spun((0, 5), (1, 5), (1, 6), (ROOT + 0.5, 6), (ROOT + 0.5, 7.5), (0, 7.5))) ^ tip) + _cyl(7, -3, 0), True, 0, 6)
    s = placed._seat(mesh, t, on)
    assert s.z[1] + s.a[2] == pytest.approx(6, abs=1e-4) and len(s.cones) == 1


def test_chips_in_the_threads_own_surface_go_with_it():
    """A Boolean leaves needles whose normal says nothing: one such chip turned away a whole bolt."""
    mesh, t, on = _read(_bolt(), True, 0, 6)
    V, F = mesh.pts, mesh.tris
    s = placed._seat(mesh, t, on)
    cone = np.nonzero(s.tris & ~np.isin(np.arange(len(F)), on))[0]
    k = int(cone[np.argmax(mesh.tarea[cone])])
    a, b, c = V[F[k]]
    chip = np.array([a * 0.5 + b * 0.5, a * 0.5 + b * 0.5 + (b - a) * 1e-6, c * 0.999 + a * 0.001])
    n = len(V)
    mesh2 = features.Mesh(np.vstack([V, chip]), np.vstack([F, [[n, n + 1, n + 2]]]))
    s2 = placed._seat(mesh2, t, on)
    assert s2.tris[-1] and s2.z == s.z


def _pulled_bolt(up=False, floor_only=False, n=96, grown=None, root=None, under=-4.0):
    """Head, shank, thread, chamfer; the cutter is drawn straight out of the groove over the last 150 degrees before the shank. up: head and shank at the
    high end. floor_only: only the groove's floor rises, its flanks stay. grown: the cutter isn't drawn out but grows, about the axis' point this far above its middle.
    root: the corners between the flanks [(height, radius)] in place of a flat. under: the height of the head's underside."""
    past = PAST / 0.541266 * 5 / 16
    G = np.array([(7 * LEAD / 16 - past, CREST + PAST), (3 * LEAD / 4, ROOT), (LEAD, ROOT), (21 * LEAD / 16 + past, CREST + PAST)])
    if root is not None:
        G = np.array([G[0], *root, G[-1]])
    U = np.arange(-2 * n, 14 * n) * TAU / n
    x = np.clip((math.radians(150) - U) / math.radians(150), 0, None)
    out = 1.1 * (CREST - ROOT) * x ** 1.5
    U, out = U[out < 1.2 * (CREST - ROOT)], out[out < 1.2 * (CREST - ROOT)]
    V, F, m = [], [], len(G)
    for u, e in zip(U, out):
        if grown is not None:
            by, m0 = 1 + e / ROOT, 7 * LEAD / 8 + grown
            V += [(r * by * math.cos(u), r * by * math.sin(u), m0 + (h - m0) * by + LEAD * u / TAU) for h, r in G]
            continue
        V += [((r + (e if not floor_only or r < CREST else 0)) * math.cos(u), (r + (e if not floor_only or r < CREST else 0)) * math.sin(u), h + LEAD * u / TAU) for h, r in G]
    for j in range(len(U) - 1):
        for i in range(m):
            a, b, c, d = j * m + i, j * m + (i + 1) % m, (j + 1) * m + i, (j + 1) * m + (i + 1) % m
            F += [(a, c, d), (a, d, b)]
    for j, way in ((0, 1), (len(U) - 1, -1)):
        F += [(j * m, j * m + i, j * m + i + 1)[::way] for i in range(1, m - 1)]
    tool = m3.Manifold(m3.Mesh64(vert_properties=np.array(V, float), tri_verts=np.array(F, np.uint64)))
    if tool.volume() < 0:
        tool = m3.Manifold(m3.Mesh64(vert_properties=np.array(V, float), tri_verts=np.array(F, np.uint64)[:, ::-1]))
    assert tool.status() == m3.Error.NoError and tool.volume() > 0
    bolt = _spun((0, -7), (7, -7), (7, under), (CREST, under), (CREST, 9), (CREST - 1, 10), (0, 10)) - tool
    # (half a turn about x keeps a thread's hand, and turns each height and angle about)
    return bolt.rotate((180, 0, 0)) if up else bolt


@pytest.mark.parametrize("grown", [None, 0.0, 0.05], ids=["lifted", "grown", "grown about another point"])
@pytest.mark.parametrize("R", [np.eye(3), _turn(31, -47, 12)], ids=["plain", "turned"])
@pytest.mark.parametrize("up", [False, True], ids=["shank below", "shank above"])
def test_a_groove_the_tool_was_pulled_out_of(up, R, grown):
    """The groove's own profile, moved straight outward by one amount for each angle, till it leaves the shank; or grown there about a point of the axis, radii and heights by
    one factor, as a CAD program sweeps a cutter of growing scale. The corners say which."""
    mesh, t, on = _read_turned(_pulled_bolt(grown=grown), True, 1.5, 10, R)
    if up:                                          # (the same mesh and thread, seen along the axis from the other end)
        flip = _turn(180, 0, 0)
        mesh = features.Mesh(mesh.pts @ flip.T, mesh.tris)
        new = threads.Helical(flip @ t.a, flip @ t.d, t.pitch, t.profile, True)
        shift = (math.atan2((flip @ t.e1) @ new.e2, (flip @ t.e1) @ new.e1)) * LEAD / TAU
        prof = t.profile - [shift, 0]
        new = threads.Helical(flip @ t.a, flip @ t.d, t.pitch, prof - [LEAD * math.floor(prof[0, 0] / LEAD), 0], True)
        new.outer = CREST
        t = new
    s = placed._seat(mesh, t, on)
    assert len(s.pulls) == 1 and len(s.cones) == 1 and not s.runouts
    pull = s.pulls[0]
    w = np.radians([30, 75, 120])                   # (how far past its first move)
    begins = np.radians(150) * -pull.up             # (the made one's own place, by the angle of the made frame: only the amounts are compared)
    line, first, gone, move, amount = pull.grooves[0]
    assert type(move) is (placed._Lifted if grown is None else placed._Grown)
    grid = np.linspace(first, gone, 2000)
    made = 1.1 * (CREST - ROOT) * (w / math.radians(150)) ** 1.5
    at = np.interp(made[0], amount(grid), grid)
    assert np.allclose(amount(at + w - w[0]), made, atol=0.01)
    left = placed._emptied(placed._as_manifold(mesh.pts, mesh.tris), s)
    assert len(left.decompose()) == 1
    # (the plain part ends where the thread begins: its shank is made to that height)
    ends = sorted(float(x) for x in s.z)
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
    from OCP.gp import gp_Trsf
    plain = _solid_of([(CREST, -4, 10 - (ends[1] - ends[0]), 0), (7, -7, -4, 0)], R)
    if up:
        T, M = gp_Trsf(), np.c_[_turn(180, 0, 0), [0, 0, 0]]
        T.SetValues(*M.ravel().tolist())
        plain = BRepBuilderAPI_Transform(plain, T, True).Shape()
    shape = placed._joined(plain, [s])
    placed._confirmed(shape, mesh, [s], 0.01)
    # (head 3, shank, thread 4, the groove on its way out 3, chamfer, tip; and the round wall's own seam may cut the crest beside the run-out twice)
    assert _faces(shape) <= 15 and min(_areas(shape)) > 0.2


def test_a_groove_whose_floor_alone_rises_is_no_pulled_out_one():
    mesh, t, on = _read(_pulled_bolt(floor_only=True), True, 1.5, 10)
    with pytest.raises(placed.NotPlaced):
        placed._seat(mesh, t, on)


@pytest.mark.parametrize("error", [IndexError, RuntimeError, MemoryError])
@pytest.mark.parametrize("where, name", [
    ("placed", "_numbers"), ("placed", "_seat"), ("placed", "_as_manifold"), ("placed", "_emptied"), ("placed", "_told"), ("placed", "_joined"),
    ("placed", "_confirmed"), ("features", "load_stl"), ("merged", "_write_stl"), ("threadnames", "say"), ("threadnames", "finish"), ("stepio", "read_step"),
    ("stepio", "write_step"), ("stepio", "verify_step"), ("stepio", "volume"), ("stepio", "shape_stats"), ("pipeline", "auto_tolerance"), (None, "plain part")])
def test_whatever_step_breaks_the_part_goes_the_usual_way(monkeypatch, tmp_path, where, name, error):
    """In the shipped app: strict mode raises a bug again, so that a test run stops on it."""
    from mms2c import threadnames
    from mmm import pipeline, stepio
    monkeypatch.setenv("MM_S2C_STRICT", "0")
    monkeypatch.setattr(threadnames, "ON", True)
    mesh, t, on = _read(_bolt(), True, 0, 6)
    usual, calls = _fake_engine(monkeypatch, mesh, t, on, _plain(7, -3, 0))
    path = str(_saved(_bolt(), tmp_path / "bolt.stl"))

    def breaks(*a, **k):
        raise error("made to break")
    if where is None:
        way = lambda p, o, r, b: breaks() if "plain" in str(p) else usual(p, o, r, b)
    else:
        way, made = usual, []
        module = dict(placed=placed, features=features, merged=merged, threadnames=threadnames, stepio=stepio, pipeline=pipeline)[where]
        real = getattr(module, name)

        def once(*a, **k):
            # (the plain part's stand-in writes its file with the same function: that one is the engine's, not this way's)
            if made or (name == "write_step" and "plain" in str(a[1])):
                return real(*a, **k)
            made.append(1)
            breaks()
        monkeypatch.setattr(module, name, once)
    log = _Log()
    res = placed.convert(path, str(tmp_path / "o.step"), 0.9, log, way, pipeline.Options())
    assert res == {"way": "usual"} and any("made to break" in m and "usual way" in m for m in log.lines), log.lines
    assert placed._watch["known"] is None and not placed._watch["on"]


def test_a_hole_tapped_through_two_walls_leaves_the_gap_between_them_empty():
    """One thread, two stretches: a tube filled in from end to end once stood in the gap."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
    walls = _cyl(7, 0, 3) + _cyl(7, 5, 9) + (_cyl(7, 0, 9) - _cyl(6, -1, 10))
    mesh, t, on = _read(walls - _rod(-2.5, 11), False, 0, 9)
    seats = placed._seats(mesh, t, on)
    assert [tuple(round(float(z + s.a[2]), 4) for z in s.z) for s in seats] == [(0, 3), (5, 9)]
    m = placed._as_manifold(mesh.pts, mesh.tris)
    for s in seats:
        m = placed._emptied(m, s)
    assert m.volume() == pytest.approx((walls - _cyl(seats[0].core, -1, 10)).volume(), rel=1e-4)
    plain = None
    for z0, z1, bore in ((0, 3, seats[0].core), (5, 9, seats[1].core), (0, 9, 6)):
        one = _plain(7, z0, z1, bore)
        plain = one if plain is None else BRepAlgoAPI_Fuse(plain, one).Shape()
    shape = placed._joined(plain, seats)
    placed._confirmed(shape, mesh, seats, 0.01)
    with pytest.raises(placed.NotPlaced):                       # (as one stretch: what was built once)
        whole = placed._seat(mesh, t, on)
        placed._emptied(placed._as_manifold(mesh.pts, mesh.tris), whole)
        placed._confirmed(placed._joined(BRepAlgoAPI_Fuse(plain, _plain(whole.reach, 0, 9, whole.core)).Shape(), [whole]), mesh, [whole], 0.01)


def test_a_countersunk_heads_cone_is_the_threads_only_a_little_way():
    """The groove runs out over the head's own cone, which goes on to twice the crest: that is the part's."""
    mesh, t, on = _read(_headed_bolt(6.9, 3.95), True, -3, 10)
    s = placed._seat(mesh, t, on)
    (z0, r0, z1, r1), = s.runouts
    assert r0 == pytest.approx(CREST + (CREST - ROOT) / 2, abs=1e-3) and s.z[0] == pytest.approx(z0) and (r1 - r0) / (z1 - z0) == pytest.approx(-1, abs=2e-3)


def test_a_chamfers_thin_triangle_with_a_corner_a_hair_off_goes_with_the_thread():
    """An exported nut: where crest and chamfer meet, a corner stood 0.0008 off the cone, and tilted a triangle half a degree wide out of the cone's own lean."""
    mesh, t, on = _read(_nut(), False, 0, 5)
    s = placed._seat(mesh, t, on)
    z0, r0, z1, r1 = s.cones[-1]                    # (one of the countersinks, from the crest out to the nut's face)
    ring = lambda a, h, q: s.a + h * s.d + q * (math.cos(a) * s.x + math.sin(a) * s.y)
    a, w = 0.7, 0.004
    chip = np.array([ring(a, z0, r0), ring(a + w, z1, r1), ring(a + w / 2, (z0 + z1) / 2 + s.off, (r0 + r1) / 2 + s.off)])
    n = len(mesh.pts)
    F = np.vstack([mesh.tris, [[n, n + 1, n + 2]]])
    s2 = placed._seat(features.Mesh(np.vstack([mesh.pts, chip]), F), t, on)
    assert s2.tris[-1] and s2.z == pytest.approx(s.z)


def test_a_section_pulled_straight_in_the_middle_of_a_hole_is_no_thread():
    """A part made longer by ten whole turns, its section stretched: the long triangles there have every corner on the thread, at one end or the other."""
    low, high = _rod(-2.5, 4), _rod(-2.5, 7 + 2.5) ^ _cyl(20, 4, 20)
    cut = low.slice(4 - 1e-6)                                   # (the thread's own section where it was parted)
    pulled = cut.extrude(4 * LEAD).translate((0, 0, 4))
    hole = low + pulled + high.translate((0, 0, 4 * LEAD))
    top = 7 + 4 * LEAD
    mesh, t, on = _read(_cyl(7, 0, top) - hole, False, 0, top)
    seats = placed._seats(mesh, t, on)
    assert [tuple(round(float(z + s.a[2]), 3) for z in s.z) for s in seats] == [(0, 4), (4 + 4 * LEAD, top)]
    h = mesh.pts[mesh.tris][:, :, 2]
    straight = (h.min(1) < 4.1) & (h.max(1) > 3.9 + 4 * LEAD)
    assert straight.any() and not any(s.tris[straight].any() for s in seats)


def _stepped(bore):
    """A threaded hole that opens through a countersink into a smooth bore: (mesh, thread, its triangles, the plain part for a core radius)."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
    from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
    sink = _spun((0, 5), (3.2, 5), (3.2, 6), (5.4, 8.2), (bore, 8.2), (bore, 13), (0, 13))
    mesh, t, on = _read(_cyl(9, 0, 12) - (_rod(-2.5, 10) ^ _cyl(20, -3, 8)) - sink, False, 0, 8)

    def plain(core):
        s = _plain(9, 0, 12, core)
        return BRepAlgoAPI_Cut(s, BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(0, 0, 8.2), gp_Dir(0, 0, 1)), bore, 5).Shape()).Shape()
    return mesh, t, on, plain


@pytest.mark.parametrize("bore, free", [(5.4, 5.39), (5.45, 5.4), (7.5, None)])
def test_a_countersink_cuts_no_groove_into_the_bore_behind_it(bore, free):
    mesh, t, on, plain = _stepped(bore)
    s = placed._seat(mesh, t, on)
    placed._emptied(placed._as_manifold(mesh.pts, mesh.tris), s)
    assert len(s.cones) == 1 and s.free == ([None] if free is None else [pytest.approx(free, abs=0.01)])
    rest = plain(s.core)
    shape = placed._joined(rest, [s])
    placed._confirmed(shape, mesh, [s], 0.01, rest=rest)
    assert _faces(shape) <= 11 and min(_areas(shape)) > 0.1         # (wall, two ends, thread 4, countersink, shoulder, bore, and one for a seam; no crumbs)


@pytest.mark.parametrize("bore", [5.4, 5.45])
def test_the_check_sees_a_groove_nobody_drew(bore):
    """The cure above taken out: the cone runs on into the bore's wall. Every corner of the mesh still lies on the solid."""
    mesh, t, on, plain = _stepped(bore)
    s = placed._seat(mesh, t, on)
    placed._emptied(placed._as_manifold(mesh.pts, mesh.tris), s)
    s.free, rest = [None], plain(s.core)
    with pytest.raises(placed.NotPlaced, match="the part without its threads"):
        placed._confirmed(placed._joined(rest, [s]), mesh, [s], 0.01, rest=rest)


def test_a_big_parts_tolerance_hides_nothing_in_a_small_thread():
    """A flat filed 0.15 deep into a thread, judged with the tolerance of a part 450 wide."""
    mesh, t, on = _read(_bolt(), True, 0, 6)
    s = placed._seat(mesh, t, on)
    shape = placed._joined(_plain(7, -3, 0), [s])
    placed._confirmed(shape, mesh, [s], 0.27)
    filed = _bolt() - m3.Manifold.cube((4, 10, 4)).translate((CREST - 0.15, -5, 1))
    mesh2, _, _ = _read(filed, True, 0, 6)
    s.tris = np.zeros(len(mesh2.tris), bool)
    s.tris[(mesh2.pts[mesh2.tris][:, :, 2].min(1) > -1e-3)] = True
    with pytest.raises(placed.NotPlaced, match="stands|chamfer"):
        placed._confirmed(shape, mesh2, [s], 0.27)


def test_a_tapered_thread_can_be_cut_once_it_is_saved(tmp_path, monkeypatch):
    """Two pipe threads that went through the last merging were valid, and gave the whole part back when they were cut lengthwise."""
    from mms2c import threadplace
    from mmm import stepio
    s = placed.Seat()
    s.a, s.d, s.x, s.y = np.array([1.0, 2, 3]), np.array([0, 0, 1.0]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
    s.lead, s.hand, s.k, s.off, s.sag, s.cones, s.outside, s.bore, s.z = 1.4, 1.0, 1 / 32, 1e-4, 0.01, [], True, 0.0, (-5.0, 5.0)
    s.nodes = [(*n, 0.0)[:3] for n in threadplace.pipe(13.7, 1.4)]
    s.top = max(q for _, q, _ in s.nodes) + 0.2
    s.floor, s.reach, s.core = s.top - 1.4, s.top + 1, s.top / 2
    shape = placed._joined(None, [s])
    path = str(tmp_path / "pipe.step")
    stepio.write_step(shape, path, "pipe")
    from OCP.StlAPI import StlAPI_Writer

    from mmm import meshguard
    meshguard.mesh(shape, 0.005, 0.1)
    StlAPI_Writer().Write(shape, str(tmp_path / "pipe.stl"))
    V, F = features.load_stl(tmp_path / "pipe.stl")
    mesh = features.Mesh(V, F)
    s.tris = np.ones(len(F), bool)
    placed._cuts(path, mesh, [s], 0.02)
    for back in (shape, _plain(0.001, 0, 0.001)):               # (all of it, or nothing)
        monkeypatch.setattr(placed, "_boolean", lambda *a, **k: back)
        with pytest.raises(placed.NotPlaced, match="can't be cut"):
            placed._cuts(path, mesh, [s], 0.02)


def test_one_misread_start_takes_the_outline_of_the_others():
    p, one = 4.0, [(0.2, 12.0), (2.0, 15.0), (2.4, 15.0)]
    rows = [(h + j * p + 0.001 * (j % 2), r) for j in range(6) for h, r in one]
    spiked = rows[:7] + [(p * 2 + 2.2, 15.4)] + rows[9:]                                 # (the third start's flat read as a spike)
    made = lambda r: threads.Helical(np.zeros(3), np.array([0, 0, 1.0]), 6 * p / TAU, r + [(r[0][0] + 6 * p, r[0][1])], False)
    even = placed._evened(made(spiked), 0.02)
    assert len(even.profile) == 19 and even.profile[:, 1].max() == 15.0
    assert np.allclose(np.asarray(even.profile[:-1]), [(h + j * p, r) for j in range(6) for h, r in one], atol=2e-3)
    alone = made([(0.0, 12.0), (3.0, 12.0), (5.0, 15.0), (11.0, 14.0), (20.0, 13.0)])
    assert placed._evened(alone, 0.02) is alone                                         # (one start, or none alike: left as it is)


@pytest.mark.parametrize("found", [True, False])
def test_a_failed_try_counts_in_the_seconds_told(monkeypatch, tmp_path, found):
    """The usual way starts its own clock: what was spent before it is added, once, to what is told and to what is returned."""
    import time

    from mmm import pipeline
    mesh, t, on = _read(_bolt(), True, 0, 6)
    way, calls = _fake_engine(monkeypatch, mesh, t, on, None)
    told = []

    def usual(p, o, r, b):
        if found and not calls:
            return way(p, o, r, b)
        res = {"way": "usual", "seconds": 5.0}
        r.result(res)
        return res

    def slowly(*a):
        time.sleep(0.3)
        raise placed.NotPlaced("not here")
    monkeypatch.setattr(placed, "_seat", slowly)
    log = _Log()
    log.result = lambda res: told.append(dict(res))
    before = time.time()
    res = placed.convert(str(_saved(_bolt(), tmp_path / "bolt.stl")), str(tmp_path / "o.step"), 0.9, log, usual, pipeline.Options())
    spent = time.time() - before
    assert told == [res] and res["way"] == "usual"
    if found:
        assert 5.3 <= res["seconds"] <= 5.01 + spent
    else:
        assert res["seconds"] == 5.0                        # (no thread, no try)


def _tapped(size=16.0):
    """A block, x and y from -8 to 8, z from 0 to 5, with an M8 hole tapped through it."""
    return m3.Manifold.cube((size, size, 5)).translate((-size / 2, -size / 2, 0)) - _rod(-2.5, 7.5)


def _raw(m):
    q = m.to_mesh64()
    return np.asarray(q.vert_properties)[:, :3].copy(), np.asarray(q.tri_verts).astype(np.int64)


def _beside(V, F, x=8.0, width=6.0):
    """A block that shares the whole wall at x with the mesh, the wall written once by each, triangle for triangle."""
    wall = F[(np.abs(V[F][:, :, 0] - x) < 1e-9).all(1)]
    ring = {(a, b) for t in wall for a, b in zip(t, np.roll(t, -1))}
    ring = [(a, b) for a, b in sorted(ring) if (b, a) not in ring]
    near = np.unique(wall)
    far = {v: len(V) + i for i, v in enumerate(near)}
    # (its near wall faces back at the mesh, its far one away from it, and its sides go round the edge of both)
    more = [t[::-1] for t in wall] + [[far[v] for v in t] for t in wall] + [t for a, b in ring for t in ([a, b, far[b]], [a, far[b], far[a]])]
    return np.vstack([V, V[near] + [width, 0, 0]]), np.vstack([F, np.array(more)])


def _two(kind):
    """(corners, triangles) of a tapped block and what lies beside it."""
    V, F = _raw(_tapped())
    if kind == "alone":
        return V, F
    if kind == "touching along a wall":
        return _beside(V, F)
    if kind == "a loose surface":
        W, G = np.array([[12.0, -8, 0], [20, -8, 0], [20, 8, 3], [12, 8, 3]]), np.array([[0, 1, 2], [0, 2, 3]])
    else:
        at, size = {"overlapping": ((6.5, -5, 1), (6, 10, 3)), "apart": ((12, -5, 1), (6, 10, 3)), "touching along an edge": ((8, 8, 0), (6, 10, 5))}[kind]
        W, G = _raw(m3.Manifold.cube(size).translate(at))
    return np.vstack([V, W]), np.vstack([F, G + len(V)])


@pytest.mark.parametrize("kind", ["alone", "touching along a wall", "touching along an edge", "overlapping", "apart", "a loose surface"])
def test_a_thread_is_placed_only_where_the_file_is_one_body(monkeypatch, tmp_path, kind):
    """The wall between two bodies was lost on the thread's way, and the check, which counted on the welded mesh, saw one body before and after. Now the front itself
    says what the file holds, and where that is more than one closed body the conversion goes on as if no thread were ever placed: once, from its start to its end."""
    from mmm import pipeline, report
    monkeypatch.setattr(placed, "ON", True)
    merged._write_stl(tmp_path / "two.stl", *_two(kind))
    asked, said, log = [], [], report.Reporter(quiet=True)
    monkeypatch.setattr(log, "log", lambda m, *a: said.append(m))

    def usual(p, o, r, b):
        asked.append(str(p))
        opts = pipeline.Options()
        opts.preset, opts.quality = "cad", 0.9
        bodies = merged._front(str(p), opts, r)[0]
        return {"bodies": len(bodies), "open": sum(not all(s.closed for s in b) for b in bodies)}

    def tried(*a):
        raise placed.NotPlaced("the thread's way was gone")
    monkeypatch.setattr(placed, "_seats", tried)
    res = placed.convert(str(tmp_path / "two.stl"), str(tmp_path / "o.step"), 0.9, log, usual, pipeline.Options())
    why = [m for m in said if "threads are not placed from their numbers here" in m]
    if kind == "alone":
        assert len(asked) == 2 and not why and any("the thread's way was gone" in m for m in said)
        assert res == {"bodies": 1, "open": 0}
    else:
        assert len(asked) == 1 and len(why) == 1
        assert res == {"bodies": 2, "open": int(kind == "a loose surface")}
        assert ("loose" in why[0]) == (kind == "a loose surface")


def _saved_as_text(m, path):
    """As OpenSCAD writes it: text, six digits a number."""
    V, F = _raw(m)
    with open(path, "w") as fh:
        fh.write("solid OpenSCAD_Model\n")
        for t in V[F]:
            fh.write("  facet normal 0 0 0\n    outer loop\n" + "".join("      vertex %g %g %g\n" % tuple(p) for p in t) + "    endloop\n  endfacet\n")
        fh.write("endsolid OpenSCAD_Model\n")
    return path


def test_the_plain_part_is_told_what_the_file_says_of_itself(monkeypatch, tmp_path):
    """How the file wrote its numbers and which program wrote it, held while the plain part is converted and no longer: seven of twenty parts were text of six digits, and
    their plain parts went through as files of 32-bit numbers, without the tool for theirs."""
    from mms2c import booking
    from mmm import meshio, pipeline, precision, report
    monkeypatch.setattr(placed, "ON", True)
    # (off the round numbers, which six digits write in full)
    path, seen = _saved_as_text(_bolt().rotate((0, 0, 11)).scale((1.0123457,) * 3), tmp_path / "bolt.stl"), []

    def usual(p, o, r, b):
        if "placed_" in str(p):
            seen.append((precision.file_writer(), booking.handed(), precision._FILE[1]))
            # (its numbers are the file's own, and its corners are still to be joined: the cut leaves steps of a millionth)
            assert meshio.is_exact(p) and not meshio.is_joined(p)
            raise RuntimeError("seen enough")
        if seen:
            return {"way": "usual"}
        opts = pipeline.Options()
        opts.preset, opts.quality = "cad", 0.9
        return merged._front(str(p), opts, r)
    res = placed.convert(str(path), str(tmp_path / "o.step"), 0.9, report.Reporter(quiet=True), usual, pipeline.Options())
    assert res == {"way": "usual"} and len(seen) == 1
    writer, handed, held = seen[0]
    assert "6 significant digits" in writer.kind and held and "OpenSCAD" in str(handed["file"])
    assert booking.handed() is None and not precision._FILE[1]


def test_a_split_projects_part_keeps_what_it_was_handed():
    from mms2c import booking
    from mmm import precision
    handed = {"file": {"handed": 1}, "object": None}
    try:
        booking.hand(handed)
        precision.set_file("the project's reading", pin=True)
        with placed._as_the_file(None):
            assert booking.handed() is handed and precision._FILE == ["the project's reading", True]
        assert booking.handed() is handed and precision._FILE == ["the project's reading", True]
    finally:
        booking.hand(None)
        precision.set_file(None, pin=False)


def test_a_refused_thread_goes_its_old_way():
    """The one switch turns on the placing and the words, and nothing that changes a thread which isn't placed: such a part's file is the one it always was."""
    import os
    import subprocess
    import sys
    env = {k: v for k, v in os.environ.items() if not k.startswith(("DESIGN_", "EFF_"))}
    code = ("import mms2c; from mms2c import placed, threadfind, threadnames; from mmm import screwlook, threadkept; "
            "print(placed.ON, threadnames.ON, threadfind.ON, threadkept.KEPT, screwlook.ON)")
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    said = subprocess.run([sys.executable, "-c", code], env={**env, "DESIGN_THREAD_PLACED": "1"}, cwd=root, capture_output=True, text=True, timeout=300)
    assert said.stdout.split()[-5:] == ["True", "True", "False", "False", "False"], said.stderr[-500:]


def test_what_the_user_is_told_of_the_plain_part_stays_true(monkeypatch, tmp_path):
    """Its record of failed faces is kept beside the saved file, under that file's name, and what a 3MF left out is still told: the first lay in a folder thrown away while
    the user was told to look into it, the second is told by the front only after the features."""
    import json

    from mmm import pipeline, stepio
    mesh, t, on = _read(_bolt(), True, 0, 6)
    first, _ = _fake_engine(monkeypatch, mesh, t, on, _plain(7, -3, 0))

    def usual(p, o, r, b):
        res = first(p, o, r, b)
        if "plain" in str(p):
            res["faults_file"] = str(o).replace(".step", ".faults.json")
            with open(res["faults_file"], "w", encoding="utf-8") as fh:
                json.dump({"input": {"file": "plain.stl"}, "summary": "1 face failed"}, fh)
            r.warn("1 face failed. The details are in plain.faults.json.")
            r.warn("something else")
        return res
    plate = tmp_path / "bolt.3mf"
    monkeypatch.setattr(merged, "_plate", lambda p: (merged._PLATE_LEFT.__setitem__(0, {("negative", 1): 2}), mesh.pts, mesh.tris)[1:] + (np.zeros(len(mesh.tris)),))
    log, out = _Log(), tmp_path / "bolt.step"
    res = placed.convert(str(plate), str(out), 0.9, log, usual, pipeline.Options())
    kept = tmp_path / "bolt.faults.json"
    assert res["placed_threads"] and res["faults_file"] == str(kept)
    assert json.loads(kept.read_text())["input"]["file"] == "bolt.3mf"
    said = "\n".join(log.lines)
    assert "The details are in bolt.faults.json." in said and "plain.faults" not in said and "something else" in said
    assert "2 negative part(s)" in said and stepio.is_valid(stepio.read_step(str(out)))


def test_a_placed_thread_is_measured_by_its_formula_and_nothing_else_is(monkeypatch):
    """OpenCascade's triangles on a thread's face stood 0.03 off the face itself, and an M6 bolt was refused for them. The usual way keeps its own measuring."""
    from mmm import fidelity, screwlook
    mesh, t, on = _read(_bolt(), True, 0, 6)
    seats = placed._seats(mesh, *placed._numbers(mesh, t, np.unique(mesh.facet_of[on])))
    m = placed._as_manifold(mesh.pts, mesh.tris)
    for s in seats:
        m = placed._emptied(m, s)
    shape, asked, real = placed._joined(_plain(7, -3, 0), seats), [], fidelity.tessellate
    monkeypatch.setattr(screwlook, "ON", False)
    monkeypatch.setattr(fidelity, "tessellate", lambda *a, **k: asked.append(screwlook.ON) or real(*a, **k))
    placed._confirmed(shape, mesh, seats, 0.01)
    assert asked and all(asked) and not screwlook.ON
    assert all(getattr(placed, name).__wrapped__ for name in ("_confirmed", "_cuts", "_sound_once_mended"))
    asked.clear()
    with pytest.raises(placed.NotPlaced):
        placed._confirmed(_plain(7, -3, 6), mesh, seats, 0.01)
    assert not screwlook.ON                                             # (put back when it refuses, too)


def _drawn_bolt():
    """As a CAD program may draw one: a smooth shank as thick as the crest, a groove that ends square at a flat ring at both ends, the second right under the chamfered tip."""
    shaft = _spun((0, -13), (7, -13), (7, -8), (CREST, -8), (CREST, 12), (CREST - 1, 13), (0, 13))
    return _grooved(shaft, (CREST - 1, 0), (6, 0), (6, 12), (CREST - 1, 12))


def _drawn_hole():
    """A hole drilled right through and tapped half way: its wall is as wide as the thread's crest, and goes on past the thread's end."""
    return _cyl(8, -6, 6) - _cyl(ROOT, -7, 7) - (_rod(-2.5, 8.75, 96) ^ _cyl(6, 0, 7))


def _drawn_bolts_plain():
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCone
    from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
    tip = BRepPrimAPI_MakeCone(gp_Ax2(gp_Pnt(0, 0, 12), gp_Dir(0, 0, 1)), CREST, CREST - 1, 1).Shape()
    # (what holds it to the shank is the core the thread is put back round)
    shape = tip
    for r, z0, z1 in ((7, -13, -8), (CREST, -8, 0), (CREST / 2, 0, 12)):
        shape = BRepAlgoAPI_Fuse(shape, _plain(r, z0, z1)).Shape()
    return shape


@pytest.mark.parametrize("R", [np.eye(3), _turn(31, -47, 12), _turn(110, -12, 5), _turn(-164, -180, -163)], ids=["plain", "turned", "turned 2", "turned 3"])
@pytest.mark.parametrize("part, inside, ends, plain, faces", [
    (_drawn_bolt, True, (0, 12), _drawn_bolts_plain, 12), (_drawn_hole, False, (0, 6), lambda: _plain(8, -6, 6, ROOT), 9)], ids=["bolt", "hole"])
def test_a_groove_that_ends_square_on_a_wall_as_wide_as_its_crest(part, inside, ends, plain, faces, R):
    """The shank and the crest are one round wall in the mesh, and the wall's triangles run past the groove's end: the plainest bolt drawn in Fusion was refused for them."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
    from OCP.gp import gp_Trsf
    mesh, t, on = _read_turned(part(), inside, *ends, R)
    at = np.array([3.0, -7.0, 11.0])
    h = ((mesh.pts - at) @ R[:, 2])[mesh.tris]
    assert ((h.min(1) < -0.1) & (h.max(1) > 0.01)).any()                # (some do run past it)
    s, = placed._seats(mesh, *placed._numbers(mesh, t, np.unique(mesh.facet_of[on])))
    assert not s.cones and not s.runouts and not s.pulls
    assert tuple(np.add(s.z, (s.a - at) @ R[:, 2])) == pytest.approx(ends, abs=1e-3)
    left = placed._emptied(placed._as_manifold(mesh.pts, mesh.tris), s)
    assert len(left.decompose()) == 1 and s.open == ([False, False] if inside else [False, True])
    T, M = gp_Trsf(), np.c_[R, at]
    T.SetValues(*M.ravel().tolist())
    rest = BRepBuilderAPI_Transform(plain(), T, True).Shape()
    if not inside:                                                      # (a hole's thread is filled to its core before the rest is converted)
        from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
        rest = BRepAlgoAPI_Fuse(rest, BRepBuilderAPI_Transform(_plain(ROOT + 0.1, 0, 6, s.core), T, True).Shape()).Shape()
    shape = placed._joined(rest, [s])
    placed._confirmed(shape, mesh, [s], 0.01)
    assert faces <= _faces(shape) <= faces + 2 and min(_areas(shape)) > 0.01


def _round_faces(shape, a, d):
    """(kind, least radius, greatest radius, how far it stands off the cone through it) of every face that runs round the axis (a, d)."""
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    from mmm import fidelity
    ex, rows = TopExp_Explorer(shape, TopAbs_FACE), []
    while ex.More():
        f = TopoDS.Face(ex.Current())
        ex.Next()
        P = np.asarray(fidelity.tessellate(f, 0.005)[0]) - a
        h, r = P @ d, np.linalg.norm(np.cross(P, d), axis=1)
        if np.ptp(h) > 1e-3:
            rows.append((str(BRepAdaptor_Surface(f).GetType()).split("_")[-1], r.min(), r.max(), np.abs(r - np.polyval(np.polyfit(h, r, 1), h)).max()))
    return rows


def _shared(shape):
    """Every edge that ends one face of the shape only, seams left out."""
    from OCP.BRep import BRep_Tool
    from OCP.collections import IndexedDataMap_TopoDS_Shape_List_TopoDS_Shape_TopTools_ShapeMapHasher as Map
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE
    from OCP.TopExp import TopExp
    from OCP.TopoDS import TopoDS
    faces = Map()
    TopExp.MapShapesAndAncestors_s(shape, TopAbs_EDGE, TopAbs_FACE, faces)
    return [i for i in range(1, faces.Extent() + 1) if faces.FindFromIndex(i).Extent() != 2 and not BRep_Tool.Degenerated_s(TopoDS.Edge(faces.FindKey(i)))
            and not BRep_Tool.IsClosed_s(TopoDS.Edge(faces.FindKey(i)), TopoDS.Face(faces.FindFromIndex(i).First()))]


@pytest.mark.parametrize("what", ["bolt", "nut", "left", "six starts", "corners a hair apart", "taper"])
def test_crest_and_root_are_true_cylinders(tmp_path, what):
    """A user clicks on a thread's crest and reads its diameter, or takes its axis. A freeform face gives neither, however exact its radius: the plate drawn in Fusion had
    two. Each is a cylinder (on a taper a cone) in pieces of less than a turn, and shares its edges with the flanks, in the saved file as well."""
    from mmm import stepio
    s = type("S", (placed.Seat,), {})()
    s.a, s.d, s.x, s.y = np.array([3.0, -7.0, 11.0]), *(np.eye(3)[[2, 0, 1]])
    s.outside, s.hand, s.k, s.lead, s.off = what != "nut", -1.0 if what == "left" else 1.0, 1 / 32 if what == "taper" else 0.0, LEAD, 1e-4
    s.nodes, s.z, s.cones, s.open, s.core, s.bore = [(z, r, 0.0) for z, r in NODES], (0.0, 6.0), [], [True, True], 0.0, 0.0
    if what == "six starts":
        s.lead, s.nodes = 6 * LEAD, [(z + i * LEAD, r, 0.0) for i in range(6) for z, r in NODES]
    if what == "corners a hair apart":
        s.nodes = [(z, r + e, 0.0) for (z, r, _), e in zip(s.nodes, (0, 9e-5, -5e-5, 6e-5))]
    s.top, s.floor, s.reach = CREST, ROOT, CREST + 0.5
    shape = placed._joined(None, [s]) if s.outside else placed._joined(_solid_of([(7, 0, 6, 2)], np.eye(3)), [s])
    stepio.write_step(shape, str(tmp_path / "t.step"), "t")
    limit = 5e-3
    for got in (shape, stepio.read_step(str(tmp_path / "t.step"))):
        assert stepio.is_valid(got) and not _shared(got)
        rows = _round_faces(got, s.a, s.d)
        freeform = [r for r in rows if r[0] == "BSplineSurface"]
        assert len(freeform) == 2 * len(s.nodes) // 4                   # (the flanks alone)
        assert all((hi - lo > limit) if not s.k else (off > limit) for _, lo, hi, off in freeform)
        true = [r for r in rows if r[0] == ("Cone" if s.k else "Cylinder") and r[1] > ROOT - 0.01 and r[2] < CREST + 0.2 + 0.01]
        assert len(true) >= 2 * len(s.nodes) // 4
        if not s.k:
            assert {round(r[2], 2) for r in true} == {round(ROOT, 2), round(CREST, 2)}
        assert placed._loosest(got, s) <= placed._loose(type("L", (), {"sag": 0.0, "off": s.off, "nodes": s.nodes})(), 0.01)


def test_a_flat_left_in_two_is_made_one_and_a_crest_is_left_in_its_pieces():
    """A scrap of the ring at a tapped hole's closed end stood as a face of its own, a seam a user sees; a crest's pieces must stay."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
    s = type("S", (placed.Seat,), {})()
    s.a, s.d, s.x, s.y = np.zeros(3), *(np.eye(3)[[2, 0, 1]])
    s.outside, s.hand, s.k, s.lead, s.off, s.z = True, 1.0, 0.0, LEAD, 1e-5, (0.0, 6.0)
    s.nodes, s.top, s.floor = [(z, r, 0.0) for z, r in NODES], CREST, ROOT
    rod = placed._solid(s, *s.z)
    # (two half rods under it, so that the flat round the thread's foot is in two pieces)
    halves = [placed._boolean(BRepAlgoAPI_Fuse, h, [rod], CREST) for h in (_half(1), _half(-1))]
    whole = placed._boolean(BRepAlgoAPI_Fuse, halves[0], [halves[1]], CREST)
    kinds = lambda x: [k for k, *_ in _round_faces(x, s.a, s.d)].count("Cylinder")
    from mmm import stepio
    before, after = stepio.shape_stats(whole)["faces"], stepio.shape_stats(placed._tidied(whole, [s]))["faces"]
    flat = _plain(7, -3, 0)
    want = stepio.shape_stats(placed._boolean(BRepAlgoAPI_Fuse, flat, [rod], CREST))["faces"]
    assert before > want and after == want and kinds(placed._tidied(whole, [s])) >= 8


def _half(way):
    """Half of a rod of 7 from -3 to 0."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    from OCP.gp import gp_Pnt
    return BRepAlgoAPI_Common(_plain(7, -3, 0), BRepPrimAPI_MakeBox(gp_Pnt(-9, 0, -9), gp_Pnt(9, 9 * way, 9)).Shape()).Shape()


def _tip(flats, slope=1.0):
    """The end of a bolt alone, as a mesh whose corners lie on what was drawn: a chamfer from the radius 4 at height 5 to 3 at 6, in so many flats, and the end face, drawn
    from rim to rim. (mesh, a seat with that chamfer)"""
    at = np.arange(flats) * TAU / flats
    ring = lambda r, z: np.c_[r * np.cos(at), r * np.sin(at), np.full(flats, z)]
    V = np.vstack([ring(4.0, 5.0), ring(3.0, 6.0), [[0, 0, 5.0]]])
    j = np.arange(flats)
    k = (j + 1) % flats
    F = np.vstack([np.c_[j, k, flats + k], np.c_[j, flats + k, flats + j], np.c_[np.full(flats, 2 * flats), k, j], np.array([(flats, flats + i, flats + i + 1) for i in range(1, flats - 1)])])
    s = type("S", (placed.Seat,), {})()
    s.a, s.d, s.off, s.cones = np.zeros(3), np.array([0, 0, 1.0]), 1e-3, [(5.0, 4.0, 6.0, 3.0)]
    return features.Mesh(V, F), s


def test_a_chamfers_flat_is_allowed_its_own_chord_and_nothing_else_is():
    """Two flats of 23 degrees at a bolt's tip stood 0.044 inside their cone, for a thread's limit of 0.028, with every corner on it."""
    mesh, s = _tip(16)
    flats = placed._flats(mesh, s)
    (_, line, mine), = flats
    level = np.ptp(mesh.pts[mesh.tris][:, :, 2], axis=1) < 1e-9
    assert mine.sum() == 32 and not (mine & level).any()                 # (the chamfer's own; the end face's corners lie on its rim, and it is no flat of it)
    tri = np.arange(len(mesh.tris))
    P = mesh.pts[mesh.tris].mean(1)
    out = P * [1.2, 1.2, 1.0]
    got = placed._chord(P, tri, out, flats)
    z, r = P[:, 2], np.hypot(P[:, 0], P[:, 1])
    want = (4.0 - (z - 5.0) - r) / math.sqrt(2)
    assert np.allclose(got[mine], want[mine]) and (got[mine] > 0.01).all() and (got[~mine] == 0).all()
    assert got.max() <= 4.0 * (1 - math.cos(math.pi / 16)) / math.sqrt(2) + 1e-9          # (never more than the flat's own height)
    assert (placed._chord(P, tri, P * [0.9, 0.9, 1.0], flats) == 0).all()                    # (the solid on the wrong side of it)
    # a cone read 5% too steep has none of the mesh's flats on it, and is allowed nothing
    s.cones = [(5.0, 4.0, 6.0, 2.95)]
    assert not placed._flats(mesh, s)[0][2].any()


def test_a_chamfer_is_asked_for_on_its_own_cone_between_its_rims():
    """Near a bolt's end the end face is nearer to a flat's middle than the cone the flat stands for."""
    mesh, s = _tip(16)
    (_, line, mine), = placed._flats(mesh, s)
    P = placed._spread(mesh.pts, mesh.tris[mine], 4000, np.random.default_rng(0))
    for turned in (False, True):                    # (a bolt's tip, and a countersink that widens upwards)
        if turned:
            P, line = P * [1, 1, -1], (-6.0, 3.0, -5.0, 4.0)
        C = placed._on_cone(P, s, line)
        gap, r = placed._inside_cone(P, s, line)
        z, up = np.abs(P[:, 2]) + gap / math.sqrt(2), np.abs(C[:, 2])
        assert np.allclose(np.hypot(C[:, 0], C[:, 1]), 9.0 - up) and up.min() >= 5 - 1e-9 and up.max() <= 6 + 1e-9
        assert gap.max() > 0.05 and 0 < (z > 6 + 1e-9).sum() == len(P) - len(C)          # (those that land past the rim are the end face's)
        assert np.allclose(C, (P + (gap / math.sqrt(2))[:, None] * np.c_[P[:, :2] / r[:, None], np.sign(P[:, 2])])[z <= 6 + 1e-9])


@pytest.mark.parametrize("n, tip", [(48, 96), (16, 16)], ids=["fine", "coarse"])
@pytest.mark.parametrize("spoil", [None, "steep", "deep", "missing"])
def test_a_wrong_chamfer_is_refused_where_the_threads_own_limit_would_let_it_by(spoil, n, tip):
    """coarse: the flats' middles stand 0.05 inside the cone, and the right bolt was refused for those beside its end face."""
    mesh, t, on = _read(_bolt(n, tip), True, 0, 6)
    s, = placed._seats(mesh, *placed._numbers(mesh, t, np.unique(mesh.facet_of[on])))
    s.sag = max(s.sag, 0.05)                        # (as a coarse thread has it)
    assert len(s.cones) == 1 and placed._flats(mesh, s)[0][2].any()
    left = placed._emptied(placed._as_manifold(mesh.pts, mesh.tris), s)
    assert len(left.decompose()) == 1
    import copy
    built = copy.copy(s)
    z0, r0, z1, r1 = s.cones[0]
    built.cones = {None: s.cones, "steep": [(z0, r0, z1, r0 - 1.05 * (r0 - r1))], "deep": [(z0 - 0.04, r0, z1 - 0.04, r1)], "missing": []}[spoil]
    built.free = [None] * len(built.cones)
    shape = placed._joined(_plain(7, -3, 0), [built])
    if spoil is None:
        placed._confirmed(shape, mesh, [s], 0.01)
        return
    with pytest.raises(placed.NotPlaced, match="chamfer"):
        placed._confirmed(shape, mesh, [s], 0.01)


def _root(places, radius=0.1443 * LEAD, flat=False):
    """Corners of a rounding between the made cutter's two flanks (at 30 degrees to either side of the groove's middle), at these angles from its lowest point; its two ends
    besides."""
    slope = (3 * LEAD / 4 - 7 * LEAD / 16) / (CREST - ROOT)                 # (the flanks' own, height over radius)
    lean = math.atan(slope)
    middle = 7 * LEAD / 8
    tip = ROOT - (LEAD / 8) / slope                                          # (where the flanks would meet)
    centre = tip + radius / math.sin(lean)
    turn = [-(math.pi / 2 - lean), *map(math.radians, places), math.pi / 2 - lean]
    return [(middle + radius * math.sin(a), centre - radius * math.cos(a)) for a in turn]


def test_a_rounded_root_is_told_from_a_few_corners():
    """one sculpture's M10 bolt has three corners in its root, one short of what the reader asks for an arc; an arc that touches both flanks has only its radius left to say."""
    past = PAST / 0.541266 * 5 / 16
    crest = [(7 * LEAD / 16, CREST), (21 * LEAD / 16, CREST)]
    outline = lambda root: [(z, r, 0.0) for z, r in [crest[0], *root, crest[1]]]
    for places in ((-33, 13), (-40, -5, 22), (5, 30)):
        got = placed._rounded(outline(_root(places)), LEAD, 1e-4)
        arcs = [(a, b) for a, b in zip(got, got[1:] + got[:1]) if a[2]]
        assert len(got) == 4 and len(arcs) == 1
        (a, b), = arcs
        chord = math.hypot((b[0] - a[0]) % LEAD, b[1] - a[1])
        assert chord / 2 / math.sin(2 * math.atan(abs(a[2]))) == pytest.approx(0.1443 * LEAD, rel=2e-3) and a[2] < 0        # (hollow towards the axis' far side)
    # corners alike on both sides suit an arc whatever was drawn; corners that say two radii, one corner alone, and a flat state none
    odd = _root((-33, 13))
    odd[1] = (odd[1][0], odd[1][1] + 0.004)
    for root in (_root((-20, 20)), odd, _root((13,)), [(3 * LEAD / 4, ROOT), (LEAD, ROOT)]):
        assert placed._rounded(outline(root), LEAD, 1e-4) == outline(root)
    assert past > 0


@pytest.mark.parametrize("places", [tuple(range(-51, 58, 12)), (-33, 13)], ids=["near", "far"])
@pytest.mark.parametrize("grown", [None, 0.0], ids=["lifted", "grown"])
def test_a_rounded_root_is_one_face_in_the_turns_and_on_its_way_out(grown, places):
    """places: where the root has its corners. With them far apart the arc lies farther from the mesh's chords across it than the mesh's other flats explain, and the check
    would refuse it: the root stays as it was read."""
    mesh, t, on = _read(_pulled_bolt(grown=grown, root=_root(places)), True, 1.5, 10)
    turn = math.atan2(*(np.array([1.0, 0, 0]) @ np.c_[t.e2, t.e1])) * LEAD / TAU
    line = [(7 * LEAD / 16, CREST), *_root(places), (21 * LEAD / 16, CREST)]
    line = [(z - turn, r) for z, r in line]
    t = threads.Helical(np.zeros(3), np.array([0, 0, 1.0]), LEAD / TAU, line + [(line[0][0] + LEAD, CREST)], True)
    t.outer = CREST
    V, F = mesh.pts, mesh.tris
    near = np.abs(t.signed(V)) <= 2e-3
    on = np.nonzero(near[F].all(1) & (V[F][:, :, 2].min(1) > 1.4) & (V[F][:, :, 2].max(1) < 10.001) & (np.abs(mesh.tn[:, 2]) < 0.99))[0]
    s = placed._seat(mesh, t, on)
    assert len(s.pulls) == 1 and sum(1 for q in placed._outline(s) if q[2]) == (len(places) > 2)
    left = placed._emptied(placed._as_manifold(mesh.pts, mesh.tris), s)
    assert len(left.decompose()) == 1
    ends = sorted(float(x) for x in np.add(s.z, s.a[2]))
    shape = placed._joined(_solid_of([(CREST, -4, ends[0], 0), (7, -7, -4, 0)], np.eye(3)).Moved(_back()), [s])
    placed._confirmed(shape, mesh, [s], 0.01)
    freeform = [k for k, *_ in _round_faces(shape, s.a, s.d)].count("BSplineSurface")
    assert freeform == (6 if len(places) > 2 else 10)          # (two flanks and one root, or the three strips it was read as, in the turns and on the way out)


def _back():
    """The move that takes _solid_of's place back to the origin."""
    from OCP.gp import gp_Trsf, gp_Vec
    from OCP.TopLoc import TopLoc_Location
    T = gp_Trsf()
    T.SetTranslation(gp_Vec(-3.0, 7.0, -11.0))
    return TopLoc_Location(T)


@pytest.mark.parametrize("under, all_of_it", [(-4.0, False), (0.5, True)])
def test_a_short_shank_goes_with_the_thread_up_to_the_head(under, all_of_it):
    """Cut half way, a shank 0.3 long left a stub whose rim ran over the flats of the mesh: 22 of 90 slices through it went wrong."""
    mesh, t, on = _read(_pulled_bolt(under=under), True, 1.5, 10)
    s = placed._seat(mesh, t, on)
    low = float(s.z[0] + s.a[2])
    assert len(s.pulls) == 1 and (low == pytest.approx(under, abs=1e-5)) == all_of_it
    left = placed._emptied(placed._as_manifold(mesh.pts, mesh.tris), s)
    top = float(np.asarray(left.to_mesh64().vert_properties)[:, 2].max())
    assert len(left.decompose()) == 1 and top == pytest.approx(under if all_of_it else low, abs=1e-5)
