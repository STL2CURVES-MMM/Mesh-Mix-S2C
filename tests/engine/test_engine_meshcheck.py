# From Manifold Mesh Mix 1.6.0 (desktop/tests/test_engine_meshcheck.py, AGPL-3.0), changed for this fork:
# the engine is imported as mmm, from engine/ (Mesh-Mix-S2C).
"""The engine's mesh check and fixer (engine/mmm/meshcheck.py): one broken
mesh per problem, what the check reports, and the second check of the
fixed mesh."""
import os
import subprocess
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "engine"))
pytest.importorskip("trimesh")
pytest.importorskip("pymeshfix")

from broken_meshes import cases  # noqa: E402
from mmm import meshcheck  # noqa: E402
from mmm.meshio import load_and_prepare, read_parts, winding_number, write_3mf, write_stl  # noqa: E402
from mmm.report import NULL  # noqa: E402

CASES = cases()

# name -> (issue codes with their status, bodies, closed bodies, ready after fixing)
EXPECTED = {
    "clean_box": ({}, 1, 1, True),
    "glued_internal_wall": ({"internal_walls": "fixed"}, 1, 1, True),
    "hole": ({"holes": "fixed"}, 1, 1, True),
    "flipped": ({"flipped": "fixed"}, 1, 1, True),
    "inside_out": ({"inside_out": "fixed"}, 1, 1, True),
    "duplicates": ({"duplicates": "fixed"}, 1, 1, True),
    "nan": ({"bad_numbers": "fixed"}, 1, 1, True),
    "corner_touch": ({"pinched": "fixed"}, 2, 2, True),
    "edge_touch": ({"pinched": "fixed"}, 2, 2, True),
    "self_crossing": ({"self_intersections": "not_fixed"}, 1, 1, False),
    "overlap": ({"overlaps": "action"}, 2, 2, True),
    "nested": ({}, 2, 2, True),
    "t_junction": ({"cracks": "fixed"}, 1, 1, True),
    "tiny_crack": ({"cracks": "fixed"}, 1, 1, True),
    "open_sheet": ({"open_surface": "not_fixed"}, 1, 0, True),
    "tiny_scale": ({"scale": "note"}, 1, 1, True),
}


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_each_problem_is_found_and_fixed(name):
    want, n_bodies, n_closed, ready = EXPECTED[name]
    bodies, info, issues = meshcheck.prepare_part(CASES[name], "auto", True, NULL, False)
    got = {i["code"]: i["status"] for i in issues}
    assert got == want
    assert len(bodies) == n_bodies
    assert sum(all(s.closed for s in b) for b in bodies) == n_closed
    ok, problems = meshcheck.verify_bodies(bodies, info.diag)
    assert ok == ready, problems
    for i in issues:
        assert i["problem"] and i["result"] and i["count"] >= 0


def test_fixed_box_keeps_its_volume():
    for name in ("glued_internal_wall", "flipped", "inside_out", "duplicates", "t_junction", "tiny_crack"):
        bodies, _, _ = meshcheck.prepare_part(CASES[name], "auto", True, NULL, False)
        vol = sum(s.volume for b in bodies for s in b)
        expected = 2000.0 if name == "glued_internal_wall" else 1000.0
        assert vol == pytest.approx(expected, rel=1e-3), name


def test_pieces_touching_along_an_edge_each_stay_closed():
    """Around an edge shared by four triangles, each one is paired with its
    neighbour on its inside, so both boxes close on their own instead of
    being joined across the edge by slivers."""
    from mmm.meshio import EdgeTopology, triangles_to_indexed

    V, F = triangles_to_indexed(CASES["edge_touch"])
    topo = EdgeTopology(V, F)
    assert topo.n_nonmanifold_edges == 8
    V2, F2, n = meshcheck.split_pinched(V, F, topo)
    t2 = EdgeTopology(V2, F2)
    assert n == 3 and t2.n_nonmanifold_edges == 0 and t2.n_boundary_edges == 0
    bodies, _, _ = meshcheck.prepare_part(CASES["edge_touch"], "auto", True, NULL, False)
    assert sorted(s.volume for b in bodies for s in b) == pytest.approx([1000.0, 1000.0], rel=1e-6)


def test_merge_overlaps_on_request():
    bodies, _, issues = meshcheck.prepare_part(CASES["overlap"], "auto", True, NULL, True)
    assert len(bodies) == 1 and bodies[0][0].closed
    assert {i["code"]: i["status"] for i in issues} == {"overlaps": "fixed"}
    # two 10 mm cubes overlapping by 5 x 5 x 10
    assert bodies[0][0].volume == pytest.approx(1750.0, rel=1e-4)


def test_repair_off_only_reports():
    _, _, issues = meshcheck.prepare_part(CASES["corner_touch"], "off", True, NULL, False)
    assert {i["code"]: i["status"] for i in issues} == {"pinched": "not_fixed"}


def test_summary_order_and_status():
    issues = [meshcheck._issue("a", 1, "fixed", "p", "r"), meshcheck._issue("b", 1, "not_fixed", "p", "r"),
              meshcheck._issue("c", 1, "action", "p", "r")]
    s = meshcheck.summarize(issues, {"ready": False, "problems": ["x"]})
    assert s["status"] == "problems" and [i["code"] for i in s["issues"]] == ["b", "c", "a"]
    assert meshcheck.summarize([])["status"] == "ok"
    assert meshcheck.summarize(issues[:1])["status"] == "fixed"
    assert meshcheck.summarize(issues[::2])["status"] == "action"


def test_self_intersection_count():
    t = CASES["self_crossing"]
    from mmm.meshio import triangles_to_indexed

    V, F = triangles_to_indexed(t)
    k, faces = meshcheck.self_intersections(V, F)
    assert k > 0 and len(faces) > 0
    V, F = triangles_to_indexed(CASES["clean_box"])
    assert meshcheck.self_intersections(V, F)[0] == 0


def test_winding_by_segment_crossings():
    """The inside test the self-crossing repair uses to compare solids."""
    from mmm.meshio import triangles_to_indexed

    V, F = triangles_to_indexed(CASES["clean_box"])
    rng = np.random.default_rng(1)
    P = rng.uniform(-8, 8, (500, 3))
    q = np.array([0.01, 0.02, 0.03])
    w = np.rint(winding_number(V, F, q[None])[0]) + meshcheck._signed_hits(q, P, V[F])
    assert np.array_equal(w >= 0.5, (np.abs(P) < 5).all(1))


def test_self_crossing_repair_never_changes_the_solid():
    """MeshFix's result is only kept where it doesn't add or remove material."""
    from mmm.meshio import Shell, triangles_to_indexed

    V, F = triangles_to_indexed(CASES["self_crossing"])
    s = Shell(V, F)
    fixed = meshcheck.fix_self_intersections(s)
    if fixed is not None:
        rng = np.random.default_rng(2)
        P = rng.uniform(V.min(0), V.max(0), (3000, 3))
        inside_before = np.abs(winding_number(V, F, P)) >= 0.5
        inside_after = np.abs(winding_number(fixed.V, fixed.F, P)) >= 0.5
        assert (inside_before != inside_after).mean() < 0.002


def test_write_stl_and_3mf_round_trip(tmp_path):
    bodies, _, _ = meshcheck.prepare_part(CASES["overlap"], "auto", True, NULL, False)
    stl = str(tmp_path / "fixed.stl")
    write_stl(stl, bodies)
    parts = read_parts(stl, NULL, "parts")
    assert len(parts) == 1 and np.asarray(parts[0][1]).reshape(-1, 9).shape[0] == 24
    tmf = str(tmp_path / "fixed.3mf")
    write_3mf(tmf, [("Left", bodies[:1]), ("Right", bodies[1:])])
    parts = read_parts(tmf, NULL, "parts")
    assert [p[0] for p in parts] == ["Left", "Right"]
    bodies2, info = load_and_prepare(tmf)
    assert info.mesh_check["verified"]["ready"] and len(bodies2) == 2


def test_cli_fix_and_inspect(tmp_path):
    src = str(tmp_path / "holey.stl")
    write_stl(src, [[_shell(CASES["hole"])]])
    out = str(tmp_path / "out.stl")
    env = dict(os.environ, PYTHONPATH=os.path.join(ROOT, "engine"))
    r = subprocess.run([sys.executable, "-m", "mmm.cli", "fix", src, "-o", out, "--json"], capture_output=True,
                       text=True, env=env, timeout=300)
    assert r.returncode == 0, r.stderr
    assert os.path.exists(out)
    assert '"mesh_check"' in r.stdout and '"holes"' in r.stdout
    r = subprocess.run([sys.executable, "-m", "mmm.cli", "inspect", out, "--json"], capture_output=True, text=True,
                       env=env, timeout=300)
    assert r.returncode == 0 and '"status": "ok"' in r.stdout


def _shell(tris):
    """An open shell straight from triangles (no fixing)."""
    from mmm.meshio import Shell, triangles_to_indexed

    return Shell(*triangles_to_indexed(tris))


# ---------------------------------------------------------------- cases from the code review

def _box_tris(extents=(10, 10, 10), at=(0, 0, 0)):
    import trimesh

    m = trimesh.creation.box(extents=extents)
    m.apply_translation(at)
    return np.asarray(m.vertices)[np.asarray(m.faces)].astype(float)


def test_cracks_with_a_coarse_face_dont_stack_triangles():
    """A coarse top face (2 triangles) on subdivided sides: T-junctions on
    two edges of the same triangle."""
    import trimesh
    from mmm.meshio import face_normals_areas, triangles_to_indexed

    t = _box_tris()
    top = np.all(t[:, :, 2] > 4.9, axis=1)
    rest = trimesh.Trimesh(*triangles_to_indexed(t[~top])).subdivide()
    tt = np.vstack([t[top], np.asarray(rest.vertices)[np.asarray(rest.faces)]])
    bodies, _, issues = meshcheck.prepare_part(tt, "auto", True, NULL, False)
    s = bodies[0][0]
    assert s.closed and s.volume == pytest.approx(1000.0)
    assert face_normals_areas(s.V, s.F)[1].sum() == pytest.approx(600.0)
    assert {i["code"] for i in issues} == {"cracks"}


def test_flipped_solid_is_not_a_wall():
    c = _box_tris()
    n = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0])
    neg = (n < -1e-9).any(1)
    c[neg] = c[neg][:, ::-1]
    big = _box_tris((20, 20, 20), at=(50, 0, 0))
    bodies, _, issues = meshcheck.prepare_part(np.vstack([big, c]), "auto", True, NULL, False)
    assert sorted(round(sum(s.volume for s in b)) for b in bodies) == [1000, 8000]
    assert "internal_walls" not in {i["code"] for i in issues}


def test_inside_out_self_crossing_isnt_repaired_into_another_shape():
    t = CASES["self_crossing"][:, ::-1]
    bodies, _, issues = meshcheck.prepare_part(t, "auto", True, NULL, False)
    assert {i["code"]: i["status"] for i in issues}["self_intersections"] == "not_fixed"
    assert sum(s.volume for b in bodies for s in b) == pytest.approx(533.33, rel=1e-3)


def test_merge_counts_with_a_self_crossing_piece():
    t3 = np.vstack([_box_tris(at=(-8, 0, 0)), CASES["self_crossing"], _box_tris(at=(8, 0, 0))])
    bodies, _, issues = meshcheck.prepare_part(t3, "auto", True, NULL, True)
    assert len(bodies) == 3  # the clean boxes don't overlap each other: nothing to merge
    ov = next(i for i in issues if i["code"] == "overlaps")
    assert ov["status"] == "not_fixed" and "still overlap" in ov["result"]


def test_equal_pieces_arent_debris():
    sq = np.array([[[0, 0, 0], [10, 0, 0], [10, 10, 0]], [[0, 0, 0], [10, 10, 0], [0, 10, 0]]], float)
    bodies, _, issues = meshcheck.prepare_part(np.vstack([sq, sq + [20, 0, 0]]), "auto", True, NULL, False)
    assert len(bodies) == 2 and "debris" not in {i["code"] for i in issues}


def test_status_follows_the_second_check():
    p = np.array([[0, 0, 0], [10, 0, 0], [10, 10, 0], [0, 10, 0]], float)
    up = p[[[0, 1, 2], [0, 2, 3]]]
    down = p[[[0, 3, 1], [1, 3, 2]]]
    bodies, info, issues = meshcheck.prepare_part(np.vstack([up, down]), "auto", True, NULL, False)
    ok, problems = meshcheck.verify_bodies(bodies, info.diag)
    assert not ok and "a part is still inside out" not in problems
    assert meshcheck.summarize(issues, {"ready": ok, "problems": problems})["status"] == "problems"
    assert "inside_out" not in {i["code"] for i in issues}


def test_long_thin_triangles_are_quick():
    """A plate whose bottom is a fan of long slivers (common in CAD exports)."""
    import time

    import trimesh

    top = trimesh.creation.box(extents=(100, 100, 5)).subdivide().subdivide().subdivide().subdivide()
    V, F = np.asarray(top.vertices), np.asarray(top.faces)
    t = time.time()
    assert meshcheck.self_intersections(V, F)[0] == 0
    assert time.time() - t < 20


def _cup_with_post(open_rim=True):
    """A cup with a post standing up out of it; the rim's top faces removed
    leaves two holes that a flat cap could only close by cutting the post."""
    m3 = pytest.importorskip("manifold3d")
    cup = m3.Manifold.cube([10, 10, 10]) - m3.Manifold.cube([8, 8, 10]).translate([1, 1, 1])
    post = m3.Manifold.cylinder(14, 1.0, 1.0, 24).translate([5, 5, 0.5])
    m = (cup + post).to_mesh()
    V = np.asarray(m.vert_properties[:, :3], float)
    F = np.asarray(m.tri_verts, np.int64)
    if open_rim:
        T = V[F]
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        rim = (np.abs(T[:, :, 2] - 10).max(1) < 1e-6) & (n[:, 2] > 0)
        F = F[~rim]
    return V, F


def test_hole_fills_never_cut_through_the_part():
    from mmm.meshio import Shell, fill_small_holes

    V, F = _cup_with_post()
    s = Shell(V, F)
    assert not s.closed and len(meshcheck._hole_loops(s)) == 2
    # a cap over either rim hole would pass through the post
    assert meshcheck.crossings_added(s, fill_small_holes(s)) > 0
    s2, cut = meshcheck.fill_holes_cleanly(s)
    assert cut == 2 and not s2.closed
    # the full check leaves it open and says why, instead of a solid that
    # passes through itself
    bodies, info = load_and_prepare_arrays(V, F)
    holes = next(i for i in info.mesh_check["issues"] if i["code"] == "holes")
    assert holes["status"] == "not_fixed" and "cut through the part" in holes["result"]
    assert not any(i["code"] == "self_intersections" for i in info.mesh_check["issues"])
    # an open box (nothing in the way) is still closed
    import trimesh

    t = CASES["hole"]
    bm = trimesh.Trimesh(vertices=t.reshape(-1, 3), faces=np.arange(len(t) * 3).reshape(-1, 3), process=True)
    s3, cut = meshcheck.fill_holes_cleanly(Shell(np.asarray(bm.vertices), np.asarray(bm.faces, np.int64)))
    assert cut == 0 and s3.closed


def load_and_prepare_arrays(V, F):
    import tempfile

    import trimesh

    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "m.stl")
        trimesh.Trimesh(V, F, process=False).export(p)
        return load_and_prepare(p)


def test_touching_parts_report_keeps_its_list_short():
    from mmm.meshcheck import touching_issue

    names = [f"Body{i}" for i in range(334)]
    issue = touching_issue([list(range(334))], names, "ask")
    assert "and 326 more" in issue["problem"] and "Body8," not in issue["problem"]


def test_a_merging_says_how_many_solids_it_gave():
    """15 pieces of a mount were "merged into one solid", and the file had three."""
    pair = CASES["overlap"]
    for T, said in ((pair, "one solid"), (np.concatenate([pair, pair + [100, 0, 0]]), "2 solids")):
        bodies, _, issues = meshcheck.prepare_part(T, "auto", True, NULL, True)
        assert [i["result"] for i in issues] == [f"Merged them into {said}."] and len(bodies) == len(T) // len(pair)
    say = lambda *a: meshcheck.touching_issue([[0, 1], [2, 3]], list("ABCD"), "merge", *a)
    assert say()["result"] == "Merged them into one solid." and say(2, 2)["result"] == "Merged them into 2 solids." and say(2, 2)["status"] == "fixed"
    assert "1 of 2 places" in say(1, 1)["result"] and say(1, 1)["status"] == "not_fixed"


@pytest.mark.parametrize("unit, stated", [(None, "millimeter"), ("in", "inch"), ("cm", "centimeter"), ("m", "meter")])
def test_a_fixed_mesh_states_the_unit_its_numbers_are_in(tmp_path, unit, stated):
    import zipfile

    from mmm import cli, threemf

    bodies, _, _ = meshcheck.prepare_part(CASES["overlap"], "auto", True, NULL, True)
    src, out, again = str(tmp_path / "a.stl"), str(tmp_path / "fixed.3mf"), str(tmp_path / "again.3mf")
    write_stl(src, bodies)
    size = np.ptp(np.concatenate([s.V for b in bodies for s in b]), axis=0)
    told = ["--unit", unit] if unit else []
    assert cli.main(["fix", src, "-o", out, "--json", *told]) == 0
    with zipfile.ZipFile(out) as z:
        assert f'unit="{stated}"' in z.read("3D/3dmodel.model").decode()
    k = {"millimeter": 1.0, "inch": 25.4, "centimeter": 10.0, "meter": 1000.0}[stated]
    assert np.ptp(threemf.read_3mf(out)[0].tris.reshape(-1, 3), axis=0) == pytest.approx(size * k, rel=1e-6)
    # (a 3MF was read in mm, whatever the setting says)
    assert cli.main(["fix", out, "-o", again, "--json", *told]) == 0
    assert np.ptp(threemf.read_3mf(again)[0].tris.reshape(-1, 3), axis=0) == pytest.approx(size * k, rel=1e-6)
