"""EFF_CHECK_LOOPS and EFF_SAVED_ONCE, speed only: the last checks' loops in a cheaper form give the same numbers to the last bit, and an answer kept from a moment ago is
given only for the very thing it was the answer to."""
import numpy as np
import pytest

import mms2c  # noqa: F401  (before numpy's threads are set)
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakeSphere
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec
from OCP.TopLoc import TopLoc_Location
from mmm import fidelity, keptcheck, pipeline, readback, stepio


@pytest.fixture(scope="module")
def part():
    """A box with a slanting hole and a round hollow in its top."""
    s = BRepPrimAPI_MakeBox(gp_Pnt(0, 0, 0), 20.0, 14.0, 9.0).Shape()
    s = BRepAlgoAPI_Cut(s, BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(6, 7, -5), gp_Dir(0.2, 0.1, 1)), 3.0, 30.0).Shape()).Shape()
    return BRepAlgoAPI_Cut(s, BRepPrimAPI_MakeSphere(gp_Pnt(15, 7, 10), 4.0).Shape()).Shape()


def both(monkeypatch, f):
    out = []
    for new in (False, True):
        monkeypatch.setattr(fidelity, "CHECK_LOOPS", new)
        monkeypatch.setattr(stepio, "CHECK_LOOPS", new)
        fidelity._SEEDED[0] = (None, None, None, {})
        fidelity._FACE_DIST[0], fidelity._FACE_DIST[1] = None, {}
        out.append(f())
    return out


def bits(x):
    if isinstance(x, dict):
        return {k: bits(v) for k, v in x.items() if "second" not in str(k)}
    if isinstance(x, (list, tuple)):
        return [bits(v) for v in x]
    return x.tobytes() if isinstance(x, np.ndarray) else repr(x)


def mesh_of(shape, coarse=0.2):
    V, F = fidelity.tessellate(shape, coarse)[:2]
    return np.asarray(V, float), np.asarray(F)


def test_farther_says_what_the_length_says():
    rng = np.random.default_rng(1)
    for _ in range(300):
        P = rng.normal(size=(12, 3)) * 10 ** rng.uniform(-3, 3)
        q, seeds = P[0], list(range(1, 1 + int(rng.integers(0, 11))))
        gap = float(np.linalg.norm(P[seeds[0]] - q)) * (1 + rng.choice([0, 1e-16, -1e-16, 1e-10, -1e-10, 0.1, -0.1])) if seeds else 1.0
        assert fidelity._farther(q, P, seeds, gap) == all(np.linalg.norm(q - P[s]) > gap for s in seeds)


def test_each_face_gets_its_own_points_in_the_same_order(monkeypatch):
    rng = np.random.default_rng(2)
    fid, good = rng.integers(0, 40, 3000), rng.random(3000) > 0.2
    good[fid == 7] = False
    a, b = both(monkeypatch, lambda: {int(f): k.tolist() for f, k in fidelity._by_face(fid, good) if len(k)})
    assert a == b and 7 not in a and len(a) == 39


def test_areas_are_the_same_to_the_last_bit():
    rng = np.random.default_rng(4)
    for scale in (1e-6, 1.0, 1e5):
        P, T = rng.normal(size=(500, 3)) * scale + 30.0, rng.integers(0, 500, (4001, 3))
        assert (fidelity._areas(P, T) == 0.5 * np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1)).all()
    assert len(fidelity._areas(np.zeros((3, 3)), np.zeros((0, 3), int))) == 0


def test_small_faces_get_their_least_points_the_same_way(part, monkeypatch):
    """The draw for faces with too few points goes through the same random numbers and lands in the same triangles."""
    notes = {"want_uv": True}
    V, F, owner = fidelity.tessellate(part, 0.2, notes=notes)[:3]
    floors = []

    def draw():
        fl = []
        got = fidelity.sample_on_faces(V, F, 300, np.random.default_rng(5), notes["uv"], owner, notes["meshed_from"], floor_out=fl)
        floors.append(fl[0].sum())
        return got
    a, b = both(monkeypatch, draw)
    assert bits(list(a)) == bits(list(b)) and floors[0] == floors[1] > 50


def test_the_whole_check_gives_the_same_numbers(part, monkeypatch):
    V, F = mesh_of(part)
    V = V + 0.01 * np.sin(np.arange(V.size)).reshape(V.shape)
    for how in ({}, {"n_points": 90000, "seed": 1, "fine": True}):
        a, b = both(monkeypatch, lambda: fidelity.compare(part, [(V, F)], 0.02, **how))
        a, b = bits({k: v for k, v in a.items() if k != "buried"}), bits({k: v for k, v in b.items() if k != "buried"})
        assert a == b and len(a) > 10


def test_a_point_the_surface_cannot_give_costs_only_itself(part, monkeypatch):
    """The points of a face are asked for in one go; where one fails, the others are placed one by one as before."""
    from mmm import faults
    notes = {"want_uv": True}
    V, F, owner = fidelity.tessellate(part, 0.2, notes=notes)[:3]
    import OCP.BRepAdaptor as A
    real, failed = A.BRepAdaptor_Surface, []

    class Sulky:
        def __init__(self, face):
            self.s, self.n = real(face), 0

        def Value(self, u, v):
            self.n += 1
            if self.n == 5:
                failed.append(1)
                raise RuntimeError("no such point")
            return self.s.Value(u, v)
    monkeypatch.setattr(A, "BRepAdaptor_Surface", Sulky)
    monkeypatch.setattr(faults, "caught", lambda e: None)
    monkeypatch.setattr(fidelity.faults, "caught", lambda e: None)
    monkeypatch.setattr(fidelity, "CHECK_LOOPS", True)
    P, tri, placed = fidelity.sample_on_faces(V, F, 4000, np.random.default_rng(0), notes["uv"], owner, notes["meshed_from"])
    assert failed and placed.sum() > 0.95 * len(P)


@pytest.mark.parametrize("moved", [False, True])
def test_the_preview_is_the_same_file(part, tmp_path, monkeypatch, moved):
    if moved:
        t = gp_Trsf()
        t.SetTranslation(gp_Vec(3, 4, 5))
        part = part.Moved(TopLoc_Location(t))
    path = tmp_path / "a.mmmp"

    def made():
        stepio.export_preview(part, str(path), 30.0)
        return path.read_bytes()
    a, b = both(monkeypatch, made)
    assert a == b and len(a) > 1000


# --- what is kept -------------------------------------------------------------------------------------------------------------------------------


@pytest.fixture
def once(monkeypatch):
    monkeypatch.setattr(stepio, "SAVED_ONCE", True)
    stepio._READ_BACK[0] = pipeline._RIGHT_WAY[0] = None
    yield
    stepio._READ_BACK[0] = pipeline._RIGHT_WAY[0] = None


def test_the_saved_file_is_read_once_and_only_that_file(part, tmp_path, monkeypatch, once):
    reads, real = [], stepio.read_step
    monkeypatch.setattr(stepio, "read_step", lambda p: reads.append(p) or real(p))
    path = str(tmp_path / "a.step")
    stepio.write_step(part, path, product_name="a")
    stepio.verify_step(path, 1, 1.0)
    first = readback.faces_as_read([part], path, stepio.read_again)
    assert len(reads) == 1 and bits(first) == bits(readback.faces_as_read([part], path, real)) and first["unmatched"] == 0
    stepio.read_again(path)
    assert len(reads) == 2                      # (given out once)


def test_a_file_changed_after_it_was_checked_is_read_afresh(part, tmp_path, once):
    """The fault this check is for: another file than the one that was saved. It must still be seen."""
    path = str(tmp_path / "a.step")
    stepio.write_step(part, path, product_name="a")
    stepio.verify_step(path, 1, 1.0)
    stepio.write_step(BRepPrimAPI_MakeBox(20.0, 14.0, 9.0).Shape(), path, product_name="a")
    got = readback.faces_as_read([part], path, stepio.read_again)
    assert got["read"] == 6 and got["unmatched"] > 0


def test_a_file_read_in_another_unit_is_read_afresh(part, tmp_path, monkeypatch, once):
    path = str(tmp_path / "a.step")
    stepio.write_step(part, path, product_name="a")
    stepio.verify_step(path, 1, 1.0)
    monkeypatch.setattr(stepio, "_model_unit", "in")
    assert stepio.volume(stepio.read_again(path)) < 1.0


def test_which_way_round_is_measured_once_for_the_very_shape(part, monkeypatch, once):
    asked, real = [], stepio.volume
    monkeypatch.setattr(stepio, "volume", lambda s, *a: asked.append(1) or real(s, *a))
    assert pipeline.orient_like_mesh(part, 100.0) is part and pipeline.orient_like_mesh(part, 100.0) is part
    assert len(asked) == 1
    pipeline.orient_like_mesh(part, 100.0)
    assert len(asked) == 2                      # (kept for the next asking only)
    pipeline.orient_like_mesh(BRepPrimAPI_MakeBox(1.0, 1.0, 1.0).Shape(), 100.0)
    assert len(asked) == 3                      # (another shape)


def test_a_turned_solid_is_still_turned_back(part, once):
    turned = pipeline._rebuilt_solid(part if part.ShapeType().name == "TopAbs_SOLID" else first_solid(part), flip=True)
    assert stepio.volume(turned) < 0
    pipeline.orient_like_mesh(part, 100.0)
    got = pipeline.orient_like_mesh(turned, 100.0)
    assert stepio.volume(got) > 0
    pipeline._RIGHT_WAY[0] = got
    pipeline.fix_shape(got, 0.01, 100.0)
    assert pipeline._RIGHT_WAY[0] is None       # (healing may have touched it)


def first_solid(shape):
    from OCP.TopAbs import TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    return TopoDS.Solid(TopExp_Explorer(shape, TopAbs_SOLID).Current())


@pytest.fixture
def compared(monkeypatch, tmp_path):
    """The mode that works every kept answer out again, with a record of its own: the wrong answer planted here is no fault of the suite's."""
    monkeypatch.setattr(keptcheck, "ON", True)
    monkeypatch.setattr(keptcheck, "FILE", str(tmp_path / "kept.jsonl"))
    keptcheck.reset()
    yield
    keptcheck.reset()


def test_the_check_of_kept_answers_measures_all_the_same_and_sees_a_wrong_one(part, monkeypatch, once, compared):
    name = "which way round a shape is"
    n, bad = keptcheck.counts().get(name, (0, 0))
    pipeline.orient_like_mesh(part, 100.0)
    pipeline.orient_like_mesh(part, 100.0)
    assert keptcheck.counts()[name] == (n + 1, bad)
    pipeline._RIGHT_WAY[0] = part
    real = stepio.volume
    monkeypatch.setattr(stepio, "volume", lambda s, *a: -real(s, *a))
    pipeline.orient_like_mesh(part, 100.0)
    assert keptcheck.counts()[name] == (n + 2, bad + 1)


def test_nothing_is_kept_with_the_switch_off(part, tmp_path, monkeypatch):
    monkeypatch.setattr(stepio, "SAVED_ONCE", False)
    stepio._READ_BACK[0] = pipeline._RIGHT_WAY[0] = None
    path = str(tmp_path / "a.step")
    stepio.write_step(part, path, product_name="a")
    stepio.verify_step(path, 1, 1.0)
    pipeline.orient_like_mesh(part, 100.0)
    assert stepio._READ_BACK[0] is None and pipeline._RIGHT_WAY[0] is None


def test_the_triangle_a_point_lies_over_is_the_same_asked_together(part, monkeypatch):
    """Far points beside a coarse mesh, many nearest one triangle, some exactly over an edge, a corner or a flat sliver: the same triangle for each, of its face's own alone, with and without a direction."""
    trimesh = pytest.importorskip("trimesh")
    V, F = mesh_of(part, 0.8)
    V, F = np.vstack([V, V[F[0, :2]].mean(0)]), np.vstack([F, [F[0, 0], F[0, 1], len(V)]])      # (one triangle without area)
    tm, rng = trimesh.Trimesh(V, F, process=False), np.random.default_rng(3)
    tri = rng.integers(0, len(F), 6000)
    w = rng.dirichlet((1, 1, 1), len(tri))
    w[:600] = np.eye(3)[rng.integers(0, 3, 600)]
    w[600:1200, 0], w[600:1200, 1:] = 0.0, 0.5
    P = np.einsum("ij,ijk->ik", w, V[F[tri]]) + rng.normal(size=(len(tri), 3)) * np.where(np.arange(len(tri)) % 3, 0.3, 0.0)[:, None]
    face = rng.normal(size=P.shape)
    face[1200:1500] = np.nan        # (a surface without a direction there)
    picked = 0
    for own in (set(range(len(F))), set(np.unique(tri[tri % 2 == 0]).tolist())):
        here = np.isin(tri, sorted(own))
        for toward in (None, face[here]):
            a, b = both(monkeypatch, lambda: fidelity._nearest_under(P[here], tri[here], own, V, F, tm.vertex_faces, tm.face_normals, toward))
            assert np.array_equal(a, b) and set(b.tolist()) <= own
            picked += int((b != tri[here]).sum())
    assert picked > 500         # (the question isn't idle: many lie over another than their nearest)
    monkeypatch.setattr(fidelity, "UNDER_PAIRS", 50)
    assert np.array_equal(b, fidelity._nearest_under(P[here], tri[here], own, V, F, tm.vertex_faces, tm.face_normals, toward))


def test_a_freeform_face_off_the_mesh_is_judged_the_same(part, monkeypatch):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_NurbsConvert, BRepBuilderAPI_Transform

    V, F = mesh_of(part, 0.8)
    t = gp_Trsf()
    t.SetTranslation(gp_Vec(0.05, 0.12, 0.07))
    off = BRepBuilderAPI_Transform(BRepBuilderAPI_NurbsConvert(part, True).Shape(), t, True).Shape()
    monkeypatch.setattr(fidelity, "FACE_D4", True)
    inner, got = fidelity._face_off_d4, []
    monkeypatch.setattr(fidelity, "_face_off_d4", lambda *a, **k: got.append(inner(*a, **k)) or got[-1])
    both(monkeypatch, lambda: fidelity.compare(off, [(V, F)], 0.02))
    assert bits(got[0]) == bits(got[1]) and got[1]["kind"].startswith("bspline") and got[1]["points"] > 100
