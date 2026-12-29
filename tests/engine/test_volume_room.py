"""The room a solid's volume has over its mesh's (stepio.volume_near, mesh_room; casesag.cut_off; DESIGN_VOLUME_ROOM, standing on): a true
round shape of a coarse mesh passes, on its own side only, and flat shapes and wrong volumes are held as before."""
import math

import numpy as np
import pytest

import mms2c  # noqa: F401
from mms2c import casesag
from mmm import meshio, stepio


def around(profile, n):
    """A closed mesh turned round z: profile [(radius, height)] from bottom to top, its ends on the axis, n sides."""
    a = 2 * np.pi * np.arange(n) / n
    V, F, rings = [], [], []
    for r, z in profile:
        rings.append((len(V), 1 if r == 0 else n))
        V += [(0, 0, z)] if r == 0 else [(r * math.cos(t), r * math.sin(t), z) for t in a]
    for (i, m), (j, k) in zip(rings, rings[1:]):
        for s in range(n):
            t = (s + 1) % n
            if m > 1:
                F.append((i + s, i + t, j + (t if k > 1 else 0)))
            if k > 1:
                F.append((i + (s if m > 1 else 0), j + t, j + s))
    return np.array(V, float), np.array(F)


def ball(n, r=10.0, z=0.0):
    k = n // 2
    return around([(r * math.sin(math.pi * i / k) if 0 < i < k else 0, z - r * math.cos(math.pi * i / k)) for i in range(k + 1)], n)


def rod(n, r=10.0, h=30.0):
    return around([(0, 0), (r, 0), (r, h), (0, h)], n)


def volume(V, F):
    return meshio.signed_volume(V, F)


BALL, ROD = 4 / 3 * math.pi * 1000, math.pi * 3000


@pytest.mark.parametrize("make, true", [(ball, BALL), (rod, ROD)])
@pytest.mark.parametrize("n", [10, 12, 16, 24, 48])
def test_the_volume_cut_off_is_read(make, true, n):
    V, F = make(n)
    vm = volume(V, F)
    more, less = casesag.cut_off(V, F)
    assert vm > 0 and less < 1e-9 * vm
    assert 0.8 < more / (true - vm) < 1.15, (more / vm, true / vm - 1)
    Q = np.linalg.qr(np.random.default_rng(1).normal(size=(3, 3)))[0]
    Q[:, 0] *= np.sign(np.linalg.det(Q))
    for s in (1e-3, 1e3):                                            # (any size, place and turn)
        assert casesag.cut_off(s * V @ Q.T + s * np.array([5, -3, 40.0]), F)[0] / s ** 3 == pytest.approx(more, rel=1e-3)


def test_a_hollow_gives_room_the_other_way():
    V, F = ball(12)
    more, less = casesag.cut_off(V, F)
    in_, out = casesag.cut_off(V, F[:, ::-1])                        # (the same triangles facing in: a hollow in a block)
    assert in_ < 1e-9 * more and out == pytest.approx(more)
    B, G = np.array([[x, y, z] for x in (0, 9) for y in (0, 9) for z in (0, 9)], float), None
    from scipy.spatial import ConvexHull
    h = ConvexHull(B)
    G = np.array([t if np.dot(np.cross(B[t[1]] - B[t[0]], B[t[2]] - B[t[0]]), e[:3]) > 0 else t[::-1] for t, e in zip(h.simplices, h.equations)])
    assert casesag.cut_off(B, G) == (0.0, 0.0)                       # (a block has none)


def test_near_keeps_to_its_side_and_never_under_the_share():
    near = stepio.volume_near
    assert near(1.0499, 0.05) and near(0.9501, 0.05) and not near(1.051, 0.05) and not near(0.949, 0.05)
    room = (0.10, 0.0)
    assert near(1.12, 0.05, room) and not near(1.13, 0.05, room) and near(0.9501, 0.05, room) and not near(0.94, 0.05, room)
    assert near(1.0499, 0.05, (0.001, 0.001)) and not near(1.06, 0.05, (0.001, 0.001))


def save(tmp_path, shape):
    p = str(tmp_path / "x.step")
    stepio.write_step(shape, p)
    return p


@pytest.mark.parametrize("on", [True, False])
def test_the_saved_file(tmp_path, monkeypatch, on):
    """The witnesses: a ball of about 110 triangles, a rod of 11 sides. The true solid passes with the switch and is called unsound
    without; one a quarter too large, and a small one, are refused either way."""
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakeSphere
    monkeypatch.setattr(stepio, "VOLUME_ROOM", on)

    def sound(shape, V, F):
        p = save(tmp_path, shape)
        s = meshio.Shell(V, F)
        assert s.closed
        c = stepio.verify_step(p, expected_solids=1, mesh_volume=s.volume, shells=[s])
        w = stepio.final_word(c, p)
        assert any(i["code"] == "volume" for i in c["issues"]) == (not w["sound"])
        return w["sound"]
    B, R = ball(11), rod(11)
    assert BALL / volume(*B) > 1.05 and ROD / volume(*R) > 1.05
    assert sound(BRepPrimAPI_MakeSphere(10.0).Shape(), *B) is on
    assert sound(BRepPrimAPI_MakeCylinder(10.0, 30.0).Shape(), *R) is on
    for r in (11.5, 9.3):
        assert not sound(BRepPrimAPI_MakeSphere(r).Shape(), *B)
    # (a block a tenth too tall: no curve, no room)
    from scipy.spatial import ConvexHull
    X = np.array([[x, y, z] for x in (0, 20) for y in (0, 30) for z in (0, 10)], float)
    h = ConvexHull(X)
    G = np.array([t if np.dot(np.cross(X[t[1]] - X[t[0]], X[t[2]] - X[t[0]]), e[:3]) > 0 else t[::-1] for t, e in zip(h.simplices, h.equations)])
    assert sound(BRepPrimAPI_MakeBox(20.0, 30.0, 10.0).Shape(), X, G) and not sound(BRepPrimAPI_MakeBox(20.0, 30.0, 11.0).Shape(), X, G)


def test_a_reading_that_fails_gives_no_room(monkeypatch):
    monkeypatch.delenv("MM_S2C_STRICT", raising=False)
    monkeypatch.setattr(stepio, "VOLUME_ROOM", True)

    def broken(V, F):
        raise ValueError("planted")
    monkeypatch.setattr(casesag, "cut_off", broken)
    assert stepio.mesh_room([meshio.Shell(*ball(12))], 1.0) is None and stepio.mesh_room([], 5.0) is None


def test_every_check_of_a_saved_file_is_handed_the_shells():
    import inspect
    from mmm import pipeline
    src = inspect.getsource(pipeline)
    calls = src.split("stepio.verify_step(")[1:]
    assert len(calls) == 3 and all("shells=" in c[:420] for c in calls)
