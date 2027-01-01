"""DESIGN_PLANE_LEVEL (2026-12-19): a plane whose direction regular._directions snaps keeps its level on
its own corners. test part 43's plane 125: six corners on the plane and one corner of a sliver 38 file limits off it; the plain mean carried
the plane 5.5 file limits off the six. The area-weighted level stays on them, and a snap that would put a corner farther off than
before by more than the file's limit is refused."""
import types

import numpy as np

from mmm import regular
from mmm.fitting import Plane

LIM = 3.05e-05


def _seg():
    # six corners on z = 3 over two big triangles' worth of area, and one corner of a sliver 38 limits below
    V = np.array([[0, 0, 3], [10, 0, 3], [10, 10, 3], [0, 10, 3], [5, 0, 3], [5, 10, 3], [5, 5, 3 - 38 * LIM]], float)
    F = np.array([[0, 4, 5], [0, 5, 3], [4, 1, 2], [4, 2, 5], [4, 6, 5]])
    a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    a[-1] = 1e-6            # the sliver: next to no area

    def region_points(faces, w):
        vid, inv = np.unique(F[faces].reshape(-1), return_inverse=True)
        W = np.zeros(len(vid))
        for k in range(3):
            np.add.at(W, inv.reshape(-1, 3)[:, k], a[faces] / 3)
        return V[vid], None, None, W

    return types.SimpleNamespace(V=V, F=F, region_points=region_points, _limit_e_or_scatter=lambda: LIM)


def test_level_stays_on_the_corners_not_their_mean():
    seg = _seg()
    reg = types.SimpleNamespace(kind="plane", faces=np.arange(5), prim=Plane([5, 5, 3], [0, 0, 1]))
    mean = regular._on_faces(seg, reg).mean(0)
    assert abs(mean[2] - 3) > 5 * LIM                      # the plain mean: 5.4 limits off
    mid = regular._plane_mid(seg, reg)
    assert abs(mid[2] - 3) < 0.01 * LIM                    # weighted: on the six


def test_snap_refused_where_a_corner_goes_farther_off():
    seg = _seg()
    reg = types.SimpleNamespace(kind="plane", faces=np.arange(5), prim=Plane([5, 5, 3], [0, 0, 1]))
    assert regular._plane_keeps(seg, reg, Plane(regular._plane_mid(seg, reg), [0, 0, 1]))
    tilt = np.array([1e-4, 0, 1.0])
    assert not regular._plane_keeps(seg, reg, Plane([5, 5, 3], tilt))     # 10 mm x 1e-4 = 33 limits at the edge
    assert not regular._plane_keeps(seg, reg, Plane([5, 5, 3 - 5 * LIM], [0, 0, 1]))


def test_off_by_default():
    assert regular.PLANE_LEVEL is False or __import__("os").environ.get("DESIGN_PLANE_LEVEL") == "1"


def test_no_creep_over_build_rounds():
    """Each round compares with the plane its corners fit, not only with where the last round left it: steps of 0.6 limits each,
    every one within a limit of the plane as it stands, are refused once the plane is a limit off its corners' own plane."""
    seg = _seg()
    faces = np.arange(4)                                   # the six corners on z = 3, no sliver
    reg = types.SimpleNamespace(kind="plane", faces=faces, prim=Plane([5, 5, 3], [0, 0, 1]))
    taken = 0
    for k in range(1, 6):
        p = Plane([5, 5, 3 + 0.6 * k * LIM], [0, 0, 1])
        if not regular._plane_keeps(seg, reg, p):
            break
        reg.prim, taken = p, k
    assert taken == 1                                       # 0.6 taken, 1.2 refused
