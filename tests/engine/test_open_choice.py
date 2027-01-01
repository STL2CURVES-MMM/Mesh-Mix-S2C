"""Which of the two mesh repairs is kept, on a file whose own surface doesn't close (DESIGN_OPEN_CHOICE). The
choice was made by the enclosed volume, which a file with a hole doesn't have: the sum changes when the part is moved."""
import mms2c  # noqa: F401  (first, for the BLAS kernel)
import numpy as np
import pytest

from mms2c import convert
from mms2c import merged as M
from mms2c import repair as R
from mmm.meshio import NULL


def block(n=6, size=(30.0, 20.0, 10.0)):
    """A box with n x n squares on each side: (points, triangles)."""
    P, T = [], []
    for ax in range(3):
        for end in (0.0, 1.0):
            g = np.linspace(0, 1, n + 1)
            u, v = np.meshgrid(g, g, indexing="ij")
            p = np.zeros((u.size, 3))
            p[:, ax], p[:, (ax + 1) % 3], p[:, (ax + 2) % 3] = end, u.ravel(), v.ravel()
            i = (np.arange(n)[:, None] * (n + 1) + np.arange(n)).ravel()
            t = np.concatenate([np.c_[i, i + n + 1, i + n + 2], np.c_[i, i + n + 2, i + 1]])
            T.append((t if end else t[:, ::-1]) + sum(map(len, P)))
            P.append(p * np.array(size))
    pts, inv = np.unique(np.round(np.vstack(P), 9), axis=0, return_inverse=True)
    return pts, inv.reshape(-1)[np.vstack(T)]


def turned():
    k = np.array([1.0, 2.0, 3.0]) / 14 ** 0.5
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(0.7) * K + (1 - np.cos(0.7)) * K @ K


def write(path, pts, tris):
    r = np.zeros(len(tris), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    r["v"] = pts[tris]
    path.write_bytes(bytes(80) + np.uint32(len(tris)).tobytes() + r.tobytes())
    return str(path)


def places(pts):
    return {"as it lies": pts, "moved": pts + 400.0, "turned": pts @ turned().T}


def test_a_closed_mesh_states_a_volume_and_an_open_or_turned_one_does_not():
    pts, tris = block()
    assert M._states_volume(tris)
    assert not M._states_volume(tris[1:])
    one = tris.copy()
    one[0] = one[0, ::-1]
    assert not M._states_volume(one)


def test_surface_lost_is_the_same_wherever_the_part_lies():
    pts, tris = block()
    i = np.arange(len(tris))
    kept = ~((i < 20) | ((i >= 36) & (i < 56)))      # (20 whole squares of the first side lost)
    got = [M._surface_off(p, tris, p, tris[kept]) for p in places(pts).values()]
    assert got[0][0] > 0.05 and got[0][1] > 0.02
    for other in got[1:]:
        assert other == pytest.approx(got[0], rel=1e-6)
    assert M._surface_off(pts, tris, pts, tris) == (0.0, 0.0)


def test_other_triangles_on_the_same_surface_are_no_loss():
    a, ta = block(6)
    b, tb = block(5)
    assert M._surface_off(a, ta, b, tb)[0] < 1e-9


def test_a_wall_taken_out_on_purpose_is_not_lost():
    pts, tris = block()
    sheet = np.array([[5.0, 5.0, 14.0], [25.0, 5.0, 14.0], [25.0, 15.0, 14.0]])
    p = np.vstack([pts, sheet])
    t = np.vstack([tris, [[len(pts), len(pts) + 1, len(pts) + 2]]])
    assert M._surface_off(p, t, pts, tris)[0] > 0.01
    assert M._surface_off(p, t, pts, tris, [sheet[None]]) == (0.0, 0.0)


def test_the_repair_names_the_walls_it_takes_out(monkeypatch):
    monkeypatch.setattr(R, "OPEN_CHOICE", True)
    pts, tris = block()
    p = np.vstack([pts, [[5.0, 5.0, 14.0], [25.0, 5.0, 14.0], [25.0, 15.0, 14.0]]])
    n = len(pts)
    t = np.vstack([tris, [[n, n + 1, n + 2], [n, n + 2, n + 1]]])
    q, u, _ = R.repair(p.copy(), t.copy())
    assert len(R.repair.walls) and sum(len(w) for w in R.repair.walls) >= 1
    assert M._surface_off(p, t, q, u, R.repair.walls)[0] < 1e-6


@pytest.mark.parametrize("place", ["as it lies", "moved", "turned"])
def test_a_hole_our_repair_closes_keeps_our_repair(tmp_path, monkeypatch, place):
    monkeypatch.setattr(M, "OPEN_CHOICE", True)
    asked = []
    monkeypatch.setattr(M.mio, "load_and_prepare", lambda *a, **k: asked.append(1))
    pts, tris = block()
    # (one side taken out whole but for its rim: a tenth of the volume's sum goes with it, or more, by where the part lies)
    f = write(tmp_path / "hole.stl", places(pts)[place], tris[72:])
    parts, info, _ = M._mended(f, _options(), NULL)
    assert not asked
    vol = abs(sum(M._signed_volume(p[0].pts, p[0].body_tris) for p in parts))
    assert vol == pytest.approx(6000.0, rel=1e-4)
    assert "repair_walls" not in info


def _options():
    from mmm.pipeline import Options
    return Options()


@pytest.mark.parametrize("place", ["as it lies", "moved", "turned"])
def test_a_repair_that_lost_much_of_the_surface_is_caught(tmp_path, monkeypatch, place):
    """The cap of thin walls the second repair was brought in for (ours split 4,825 of 5,196 triangles away), with a hole."""
    monkeypatch.setattr(M, "OPEN_CHOICE", True)
    real = convert.repair

    def loses(pts, tris):
        p, t, notes = real(pts, tris)
        return p, t[len(t) // 3:], notes
    loses.left, loses.moved, loses.walls = [], [], []
    monkeypatch.setattr(convert, "repair", loses)
    said = []

    class Report:
        def log(self, m, *a, **k):
            said.append(str(m))

        def __getattr__(self, name):
            return lambda *a, **k: None
    pts, tris = block()
    f = write(tmp_path / "hole.stl", places(pts)[place], tris[1:])
    _, info, _ = M._mended(f, _options(), Report())
    assert info["repairs"][0].startswith("the second mesh repair (the first lost ")
    assert len(info["repairs"]) > 1 and info["repairs"][1]          # (the second repair's own words)
    assert any("doesn't close by itself" in s for s in said)


def test_off_by_default():
    import os
    if os.environ.get("DESIGN_OPEN_CHOICE") != "1":
        assert not M.OPEN_CHOICE and not R.OPEN_CHOICE
