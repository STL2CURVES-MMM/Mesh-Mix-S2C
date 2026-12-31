"""The mesh's corners that a net of Smooth's leaves far by its own reading are measured on the finished shape by the last check (DESIGN_NET_CORNERS): a small detail that was
flattened is never called good. (A pimple 0.4 wide and 0.3 high, 0.26 off for a tolerance of 0.045, and no random point on it.)"""
import numpy as np
import pytest
from test_calm_net import ball
from test_smooth_border import egg

import mms2c  # noqa: F401
from mmm import calmnet, fidelity, pipeline, smooth
from mmm.meshio import Shell
from mmm.report import Reporter

if not all((fidelity.NET_CORNERS, fidelity.FACE_D4, smooth.BORDER)):
    pytest.skip("the standing switches are off", allow_module_level=True)


def pimple(V, F, v, high, wide=0.15):
    """The mesh with corner v pulled out by so much, and as it was from ``wide`` of the way to its neighbours on."""
    mine = (F == v).any(1)
    F, ring = F[~mine], F[mine]
    n = np.arange(len(ring))
    k = np.argmax(ring == v, axis=1)
    a, b = ring[n, (k + 1) % 3], ring[n, (k + 2) % 3]
    at = {int(x): len(V) + i for i, x in enumerate(a)}
    a2, b2 = (np.array([at[int(x)] for x in y]) for y in (a, b))
    N = np.cross(V[a] - V[v], V[b] - V[v]).sum(0)
    V = np.vstack([V, V[v] + wide * (V[a] - V[v])])
    V[v] = V[v] + high * N / np.linalg.norm(N)
    return V, np.vstack([F, np.c_[np.full(len(n), v), a2, b2], np.c_[a2, a, b], np.c_[a2, b, b2]])


def freeform_ball(r=20.0):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_NurbsConvert
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeSphere

    return BRepBuilderAPI_NurbsConvert(BRepPrimAPI_MakeSphere(r).Shape(), True).Shape()


def outward(V):
    return int(np.argmax(V @ [0.3, 0.5, 0.8]))


def test_a_corner_no_random_point_falls_on_makes_the_file_poor():
    V, F = ball(4, bumps=False)
    v = outward(V)
    V, F = pimple(V, F, v, 0.3, wide=0.01)
    blind = fidelity.judge(freeform_ball(), [Shell(V, F)], 0.05, n_points=4000)
    seen = fidelity.judge(freeform_ball(), [Shell(V, F)], 0.05, n_points=4000, corners=V[[v, 7]])
    assert blind.as_dict()["ok"] and blind.certainty == 1.0             # (what the user was told)
    d = seen.as_dict()
    assert not d["ok"] and d["face_poor"] and d["max"] == pytest.approx(0.3, abs=2e-3) and "max_under" not in d
    assert np.allclose(d["worst"], V[v]) and np.allclose(d["face_off"]["at"], V[v], atol=1e-3)
    assert seen.r["corners"]["n"] == 2 and d["face_off"]["points"] == 1
    # a witness, not a new rule: the shares are the random points' alone
    for k in ("to_shape", "to_mesh", "within", "within2", "wrong_way", "local_max", "allow"):
        assert blind.r[k] == seen.r[k]


@pytest.mark.parametrize("past, marked", ((0.5, False), (1.5, True)))
def test_a_freeform_face_is_allowed_the_sag_of_the_mesh_there_too(past, marked):
    """as for the face rule's own points: the tolerance, and the sag of the mesh's triangles"""
    import trimesh

    V, F = ball(3, bumps=False)
    v, tol = outward(V), 0.04
    tm = trimesh.Trimesh(V, F, process=False)
    sag = fidelity._mesh_sag(V, F, tm.vertex_faces, tm.face_normals, tm.area_faces)[(F == v).any(1)].max()
    V[v] *= 1 + (tol + past * sag) / 20
    r = fidelity.compare(freeform_ball(), [(V, F)], tol, n_points=4000, corners=V[[v]])
    assert r["corners"]["distance"] == pytest.approx(tol + past * sag, rel=0.05)
    assert (r["face_off"] is not None) == marked and r["corners"]["face_off"] == r["face_off"]


def test_the_farthest_corner_and_the_one_past_its_allowance_are_two_things():
    """The distance told is the farthest corner's, let off or not; the face is marked by the one farthest past what is allowed there."""
    import trimesh

    V, F = ball(3, bumps=False)
    v, w, tol = outward(V), int(np.argmin(V @ [0.3, 0.5, 0.8])), 0.04
    tm = trimesh.Trimesh(V, F, process=False)
    sag = fidelity._mesh_sag(V, F, tm.vertex_faces, tm.face_normals, tm.area_faces)[(F == v).any(1)].max()
    V[v] *= 1 + (tol + 0.5 * sag) / 20
    V, F = pimple(V, F, w, 1.2 * tol, wide=0.01)
    r = fidelity.compare(freeform_ball(), [(V, F)], tol, n_points=4000, corners=V[[v, w]])
    assert np.allclose(r["corners"]["at"], V[v]) and r["corners"]["distance"] == pytest.approx(tol + 0.5 * sag, rel=0.05)
    assert np.allclose(r["face_off"]["at"], V[w]) and r["face_off"]["distance"] == pytest.approx(1.2 * tol, rel=0.05)


def test_the_second_closer_check_measures_them_too(monkeypatch):
    monkeypatch.setattr(fidelity.Verdict, "RECHECK_BELOW", 2.0)
    V, F = ball(3, bumps=False)
    v = outward(V)
    V, F = pimple(V, F, v, 0.3, wide=0.01)
    r = fidelity.judge(freeform_ball(), [Shell(V, F)], 0.05, n_points=2000, corners=V[[v]])
    assert r.rechecked and not r.as_dict()["ok"]


def test_a_corner_on_a_wall_buried_in_the_part_is_left_out(monkeypatch):
    V, F = ball(3, bumps=False)
    v = outward(V)
    V, F = pimple(V, F, v, 0.3, wide=0.01)
    monkeypatch.setattr(fidelity, "buried_points", lambda shape, MV, MF, P, N, region=None: (np.ones(len(P), bool), True))
    r = fidelity.compare(freeform_ball(), [(V, F)], 0.05, n_points=2000, corners=V[[v]])
    assert r["corners"] is None and r["face_off"] is None


def test_a_poor_file_is_not_called_poor_more_exactly(monkeypatch):
    """Once a face is marked, only a corner farther off than the worst so far is measured."""
    V, F = ball(3, bumps=False)
    v = outward(V)
    V[v] *= 1.05                                            # (1 off, with large triangles round it: the random points see 0.9 of it)
    w = int(np.argmin(V @ [0.3, 0.5, 0.8]))
    V[w] *= 1.01
    asked = []
    real = fidelity.exact_in_order
    monkeypatch.setattr(fidelity, "exact_in_order", lambda d, *a, **k: asked.append(len(d)) or real(d, *a, **k))
    r = fidelity.compare(freeform_ball(), [(V, F)], 0.02, n_points=4000, corners=V[[v, w]])
    assert asked[-1] == 1 and r["face_off"]["distance"] == r["worst_distance"] == pytest.approx(1.0, abs=1e-3)
    r = fidelity.compare(freeform_ball(), [(V, F)], 0.02, n_points=4000, corners=V[[w]])
    assert r["corners"] is None and r["face_off"]["distance"] > 0.5


def test_a_corner_that_lies_on_the_shape_after_all_says_nothing():
    """the net's reading is only a reason to look"""
    V, F = ball(4, bumps=False)
    a, b = (fidelity.compare(freeform_ball(), [(V, F)], 0.05, n_points=4000, corners=c) for c in (None, V[:5]))
    assert b["corners"] is None
    assert a["face_off"] == b["face_off"] and a["worst_distance"] == b["worst_distance"]


@pytest.mark.parametrize("calm", (True, False))
@pytest.mark.parametrize("flat", (False, True))
def test_every_net_hands_on_the_corner_it_flattens(tmp_path, monkeypatch, flat, calm):
    """The whole way with the preset Smooth: a closed net and one that ends at a flat, the calm one and the remesher's."""
    import trimesh

    monkeypatch.setattr(calmnet, "ON", calm)
    V, F = ball(4)
    if flat:                    # (an egg that stands on its foot)
        V, F = egg().V, egg().F
    v = outward(V)
    V, F = pimple(V, F, v, 0.3)
    path = str(tmp_path / "pimple.stl")
    trimesh.Trimesh(V, F, process=False).export(path)
    handed = []
    real = fidelity.judge
    monkeypatch.setattr(fidelity, "judge", lambda *a, corners=(), **k: handed.append(corners) or real(*a, corners=corners, **k))
    res = pipeline.convert(path, str(tmp_path / "pimple.step"), pipeline.Options(preset="smooth", quality=0.7), Reporter(quiet=True))
    assert len(handed) == 1 and np.linalg.norm(handed[0] - V[v], axis=1).min() < 1e-4
    assert not res["fidelity"]["ok"] and res["fidelity"]["max"] > res["fidelity"]["tolerance"]


def test_a_second_version_made_after_saving_is_looked_at_the_same_way(tmp_path, monkeypatch):
    """A saved file with errors is converted again, denser: that net's corners are handed on, not the first one's."""
    import trimesh

    monkeypatch.setattr(calmnet, "ON", False)
    V, F = ball(3)
    v = outward(V)
    V, F = pimple(V, F, v, 0.3)
    path = str(tmp_path / "pimple.stl")
    trimesh.Trimesh(V, F, process=False).export(path)
    nets, handed = [], []
    laid, look = smooth.convert_body_smooth, fidelity.judge
    monkeypatch.setattr(smooth, "convert_body_smooth", lambda *a, far=None, **k: nets.append(far) or laid(*a, far=far, **k))
    monkeypatch.setattr(fidelity, "judge", lambda *a, corners=(), **k: handed.append(corners) or look(*a, corners=corners, **k))

    def again(items, item_bodies, item_presets, bodies, path, check, write, verify, convert_alt, *a, **k):
        convert_alt(item_bodies[0], item_presets[0])
        return items, item_presets, check, []
    monkeypatch.setattr(pipeline, "_fix_broken_parts", again)
    pipeline.convert(path, str(tmp_path / "pimple.step"), pipeline.Options(preset="smooth", quality=0.7), Reporter(quiet=True))
    assert len(nets) == len(handed) == 2 and nets[0] is not nets[1]
    assert all(np.array_equal(np.vstack(n), h) and np.linalg.norm(h - V[v], axis=1).min() < 1e-4 for n, h in zip(nets, handed))


@pytest.mark.parametrize("on, preset", ((False, "smooth"), (True, "auto")))
def test_only_the_preset_smooth_asks_for_it(tmp_path, monkeypatch, on, preset):
    import trimesh

    monkeypatch.setattr(fidelity, "NET_CORNERS", on)
    V, F = ball(3)
    V, F = pimple(V, F, outward(V), 0.3)
    path = str(tmp_path / "pimple.stl")
    trimesh.Trimesh(V, F, process=False).export(path)
    asked, handed = [], []
    real, look = smooth.convert_body_smooth, fidelity.judge
    monkeypatch.setattr(smooth, "convert_body_smooth", lambda *a, **k: asked.append("far" in k) or real(*a, **k))
    monkeypatch.setattr(fidelity, "judge", lambda *a, **k: handed.append("corners" in k) or look(*a, **k))
    pipeline.convert(path, str(tmp_path / "pimple.step"), pipeline.Options(preset=preset, quality=0.7), Reporter(quiet=True))
    assert asked and not any(asked) and handed and not any(handed)
