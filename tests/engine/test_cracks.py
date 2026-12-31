"""Sealing hairline cracks (mms2c/cracks.py) on cases with known answers."""
import numpy as np
import pytest

pytest.importorskip("manifold3d")
pytest.importorskip("pymeshfix")

from mms2c import cracks  # noqa: E402

FACES = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4],
                  [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]])


def box(lo, hi):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    return np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
                     [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], float)


def joined(*boxes):
    V = np.vstack(boxes)
    F = np.vstack([FACES + 8 * i for i in range(len(boxes))])
    return V, F


def signed_volume(V, F):
    return float(np.einsum("ij,ij->i", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum() / 6)


def area(V, F):
    return float(np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1).sum() / 2)


def test_a_block_on_a_block_with_a_crack_between_becomes_one_solid():
    gap = 0.01
    V, F = joined(box((0, 0, 0), (10, 10, 10)), box((1, 1, 10 + gap), (9, 9, 12)))
    assert abs(signed_volume(V, F) - (1000 + 128 - 64 * gap)) < 1e-6
    res = cracks.seal(V, F)
    assert res is not None
    P, Q, _ = res
    # the crack's own space filled, and nothing else gained
    assert signed_volume(P, Q) == pytest.approx(1000 + 128, abs=1e-6)
    # the surface of the union: the walls (64 mm^2 each) are gone
    assert area(P, Q) == pytest.approx(600 - 64 + 64 + 4 * 8 * 2, abs=1.0)


def test_a_part_with_no_crack_is_left_alone():
    V, F = joined(box((0, 0, 0), (10, 10, 10)))
    assert cracks.seal(V, F) is None


def test_a_real_clearance_is_left_alone():
    # (0.2 mm between two blocks is a gap someone meant)
    V, F = joined(box((0, 0, 0), (10, 10, 10)), box((1, 1, 10.2), (9, 9, 12)))
    assert cracks.seal(V, F) is None
