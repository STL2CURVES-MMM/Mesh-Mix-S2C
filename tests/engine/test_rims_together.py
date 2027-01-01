"""DESIGN_RIMS_TOGETHER (2026-12-27; standing on): the rims of one lost flat face that had holes
in it are closed by one face with holes. Each shape is made with a known count of through-holes and hollows."""
import numpy as np
import pytest

import mms2c  # noqa: F401  (first: the workers' BLAS kernel)
from mms2c import repair

m3 = pytest.importorskip("manifold3d")
M = m3.Manifold


def _cyl(r, h, z=0.0, x=0.0, y=0.0, n=24):
    return M.cylinder(h, r, r, n).translate([x, y, z])


BOX = M.cube([60, 40, 10])


def _lost(shape, *planes, turn=None):
    """The shape's triangles less those lying in the planes (axis, height); turned, and written as a file would (float32)."""
    q = shape.to_mesh()
    V = np.asarray(q.vert_properties, dtype=float)[:, :3]
    F = np.asarray(q.tri_verts, dtype=np.int64)
    for axis, h in planes:
        F = F[~(np.abs(V[F][:, :, axis] - h) < 1e-4).all(axis=1)]
    if turn is not None:
        c, s = np.cos(turn), np.sin(turn)
        V = V @ np.array([[c, s * s, s * c], [0, c, -s], [-s, c * s, c * c]]) + [101.3, -57.7, 33.1]
    return V.astype(np.float32).astype(float), F


def _openings(P, T):
    """(shells, through-holes) of a closed mesh: V - F/2 = 2 (shells - holes), corners counted once a shell."""
    e = np.sort(repair._edges(T), axis=1)
    assert (np.unique(e, axis=0, return_counts=True)[1] == 2).all(), "not closed"
    k = repair._pieces(T)
    n = len(np.unique(k))
    return n, n - (len(np.unique(T)) - len(T) // 2) // 2


def _mend(monkeypatch, on, V, F):
    monkeypatch.setattr(repair, "RIMS_TOGETHER", on)
    P, T, notes = repair.repair(V, F)
    return P, T, notes


PLATE = BOX - _cyl(5, 30, -5, 15, 20) - _cyl(4, 30, -5, 40, 12)
BORE = BOX - _cyl(6, 30, 4, 30, 20)
TUBE = _cyl(12, 30) - _cyl(8, 40, -5)
BOSS = BOX + _cyl(7, 20, 5, 30, 20)


@pytest.mark.parametrize("turn", [None, 0.7])
@pytest.mark.parametrize("name, shape, plane, before, after, words", [
    ("a plate's top with two through-holes", PLATE, (2, 10), (1, 0), (1, 2), ", 2 holes in it left open"),
    ("a blind bore's mouth in a box's top", BORE, (2, 10), (2, 0), (1, 0), "; 1 loose piece of the mesh lying there was joined to it, standing off by up to 6 mm"),
    ("a tube's end ring", TUBE, (2, 30), (1, 0), (1, 1), ", 1 hole in it left open"),
    ("the face a boss stands on", BOSS, (2, 10), (2, 0), (1, 0), "; 1 loose piece of the mesh lying there was joined to it, standing off by up to 15 mm"),
])
def test_a_lost_face_with_holes_comes_back_as_one(name, shape, plane, before, after, words, turn, monkeypatch):
    """Today the holes are shut (before); with the switch the part has the openings it was drawn with."""
    V, F = _lost(shape, plane, turn=turn)
    assert _openings(*_mend(monkeypatch, False, V, F)[:2]) == before
    P, T, notes = _mend(monkeypatch, True, V, F)
    assert _openings(P, T) == after and "1 of them a missing flat face, closed as one face" + words in notes
    assert repair._signed_volume(P, T) == pytest.approx(shape.volume(), rel=1e-5)


@pytest.mark.parametrize("name, shape, planes", [
    ("two round ends in one plane, two faces", M.cube([60, 40, 5]) + _cyl(5, 9, 4, 15, 20) + _cyl(5, 9, 4, 40, 20), [(2, 13)]),
    ("a tube's two end rings, a face each", TUBE, [(2, 0), (2, 30)]),
    ("a cup inside a cup, each lost its floor's outside", _cyl(20, 20) - _cyl(18, 30, 2) + (_cyl(10, 20) - _cyl(8, 30, 2)), [(2, 0)]),
    ("a box's top and bottom", BOX, [(2, 0), (2, 10)]),
])
def test_what_were_separate_faces_stay_separate(name, shape, planes, monkeypatch):
    """The openings are the shape's own, whether its lost faces have holes or not: faces apart are never joined to one."""
    q = shape.to_mesh()
    want = _openings(np.asarray(q.vert_properties, dtype=float)[:, :3], np.asarray(q.tri_verts, dtype=np.int64))
    V, F = _lost(shape, *planes)
    P, T, notes = _mend(monkeypatch, True, V, F)
    assert _openings(P, T) == want


def test_two_rims_a_step_apart_keep_a_lid_each(monkeypatch):
    """A counterbore without its step: the rims lie in two planes, so nothing is joined (said on the row: this stays as it was)."""
    shape = BOX - _cyl(8, 10, 6, 30, 20) - _cyl(4, 30, -5, 30, 20)
    V, F = _lost(shape, (2, 6), (2, 10))
    keep = ~(np.abs(V[F][:, :, 2] - 6) < 1e-4).all(axis=1)
    a, b = (_mend(monkeypatch, on, V, F[keep]) for on in (False, True))
    assert not any("closed as one" in n for n in a[2]) and _openings(*b[:2])[1] >= 0


def test_a_loose_patch_lying_flat_in_the_lost_face_becomes_part_of_it(monkeypatch):
    """A remesher's loose patch in the hole it left: an island of the closed face, one body, nothing thrown away."""
    V, F = _lost(BOX, (2, 10))
    n = len(V)
    V = np.vstack([V, [[20, 15, 10], [26, 15, 10], [26, 22, 10], [20, 22, 10]]]).astype(np.float32).astype(float)
    P, T, notes = _mend(monkeypatch, True, V, np.vstack([F, [[n, n + 1, n + 2], [n, n + 2, n + 3]]]))
    assert _openings(P, T) == (1, 0) and repair._signed_volume(P, T) == pytest.approx(BOX.volume(), rel=1e-6)


def test_the_user_is_told_how_far_a_joined_piece_stands_off(monkeypatch):
    """No limit on the bulge, and the sentence says it was joined and how far it stands off. One patch flat, one
    bulging by 0.5, one by 9, and all of them beside a bore that stays open."""
    V, F = _lost(BOX - _cyl(5, 30, -5, 15, 20), (2, 10))
    for bulge, words in (((0.0,), "1 loose piece of the mesh lying there was joined to it, flat in the face"),
                         ((0.5,), "1 loose piece of the mesh lying there was joined to it, standing off by up to 0.5 mm"),
                         ((0.5, 9.0, 0.0), "3 loose pieces of the mesh lying there were joined to it, standing off by up to 9 mm")):
        W, G = [V], [F]
        for k, b in enumerate(bulge):
            x, m = 30 + 8 * k, sum(len(w) for w in W)
            W.append(np.array([[x, 15, 10], [x + 4, 15, 10], [x + 4, 19, 10], [x, 19, 10], [x + 2, 17, 10 + b]], np.float32).astype(float))
            G.append(np.array([[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]]) + m)
        P, T, notes = _mend(monkeypatch, True, np.vstack(W), np.vstack(G))
        assert _openings(P, T) == (1, 1) and "1 of them a missing flat face, closed as one face, 1 hole in it left open; " + words in notes


def test_two_faces_are_told_in_one_sentence():
    assert repair._rims_words([(2, [], 1e-6), (0, [0.25], 1e-6)]) == ("2 of them missing flat faces, closed as one face each, 2 holes in them left open; "
                                                                     "1 loose piece of the mesh lying there was joined to them, standing off by up to 0.25 mm")


@pytest.mark.parametrize("scale", [0.02, 1000.0])
def test_the_part_s_size_makes_no_difference(scale, monkeypatch):
    V, F = _lost(PLATE.scale([scale] * 3), (2, 10 * scale))
    if scale < 1:       # (_lost's own 1e-4 is a length)
        q = PLATE.to_mesh()
        W, F = np.asarray(q.vert_properties, dtype=float)[:, :3], np.asarray(q.tri_verts, dtype=np.int64)
        V, F = (W * scale).astype(np.float32).astype(float), F[~(np.abs(W[F][:, :, 2] - 10) < 1e-4).all(axis=1)]
    assert _openings(*_mend(monkeypatch, True, V, F)[:2]) == (1, 2)


def test_off_never_asks(monkeypatch):
    monkeypatch.setattr(repair, "_rims_together", lambda *a, **k: pytest.fail("asked with the switch off"))
    _mend(monkeypatch, False, *_lost(PLATE, (2, 10)))
