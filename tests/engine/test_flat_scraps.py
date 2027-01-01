"""DESIGN_FILL_SCRAPS (2026-12-27; off by default): a loose patch lying in a hole, closed by the hole
filling into a body of no thickness, leaves the mesh. Each shape here is made with a known answer."""
import numpy as np
import pytest

import mms2c  # noqa: F401  (first: the workers' BLAS kernel)
from mms2c import repair


def _cup(n=24, r=10.0, h=20.0):
    """A cylinder without its top: the wall and the bottom's fan, one open ring at z = h."""
    w = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = np.r_[np.c_[r * np.cos(w), r * np.sin(w), 0 * w], np.c_[r * np.cos(w), r * np.sin(w), 0 * w + h], [[0, 0, 0]]]
    F = [t for i in range(n) for t in ((i, (i + 1) % n, n + (i + 1) % n), (i, n + (i + 1) % n, n + i), (2 * n, (i + 1) % n, i))]
    return V, np.array(F)


def _patch(x, z=20.0, bulge=0.0, s=1.5):
    """A loose square patch of four triangles round a middle corner, lying at height z."""
    V = np.array([[x - s, -s, z], [x + s, -s, z], [x + s, s, z], [x - s, s, z], [x, 0, z + bulge]], float)
    return V, np.array([[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]])


def _sheet(at):
    """A closed sheet as a file can write it: a square's two facings on corners of their own middles, enclosing nothing."""
    V = np.array([[0, 0, 0], [3, 0, 0], [3, 3, 0], [0, 3, 0], [1.5, 1.5, 0], [1.2, 1.5, 0]], float) + at
    up = [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]]
    return V, np.array(up + [[1, 0, 5], [2, 1, 5], [3, 2, 5], [0, 3, 5]])


@pytest.fixture(autouse=True)
def _rims_apart(monkeypatch):
    """This switch alone: with DESIGN_RIMS_TOGETHER on a patch lying in the lost face becomes part of that face before
    any scrap is looked for (the last test here asks for both)."""
    monkeypatch.setattr(repair, "RIMS_TOGETHER", False)


def _both(*meshes):
    off = np.cumsum([0] + [len(v) for v, _ in meshes])
    return np.vstack([v for v, _ in meshes]).astype(np.float32).astype(float), np.vstack([f + o for (_, f), o in zip(meshes, off)])


def _mend(monkeypatch, on, *meshes):
    monkeypatch.setattr(repair, "FILL_SCRAPS", on)
    P, T, notes = repair.repair(*_both(*meshes))
    return P, T, notes


def _volume(P, T):
    return float(np.einsum("ij,ij->i", P[T[:, 0]], np.cross(P[T[:, 1]], P[T[:, 2]])).sum() / 6)


def test_patches_lying_in_the_hole_leave_the_mesh(monkeypatch):
    """An open cup and two loose patches in its mouth: without the switch three pieces, with it the cup alone, closed."""
    parts = _cup(), _patch(-4.0), _patch(4.0)
    P, T, notes = _mend(monkeypatch, False, *parts)
    assert len(np.unique(repair._pieces(T))) == 3 and not any("scrap" in n for n in notes)
    P2, T2, notes = _mend(monkeypatch, True, *parts)
    assert len(np.unique(repair._pieces(T2))) == 1 and not len(repair._open_edges(T2))
    assert _volume(P2, T2) == pytest.approx(_volume(P, T)) and "2 flat scraps left in holes removed" in notes
    # (told as taken out on purpose, so that the choice between the repairs doesn't count them as surface lost)
    assert sum(len(w) for w in repair.repair.walls) == len(T) - len(T2)


def test_a_patch_that_encloses_something_stays(monkeypatch):
    """The same patch bulging by 0.5: closed, it encloses more than a step of the file can account for."""
    P, T, notes = _mend(monkeypatch, True, _cup(), _patch(0.0, bulge=0.5))
    assert len(np.unique(repair._pieces(T))) == 2 and not any("scrap" in n for n in notes)


def test_a_sheet_the_file_wrote_closed_is_never_asked():
    """Asked directly (the wall sealing, an earlier step, may take such a sheet by its own rule): the cup, closed by the filling, and
    a sheet of no thickness the file wrote closed. Only what had an open edge before is asked; told that the sheet had, it goes."""
    P, T = _both(_cup(), _sheet((30.0, 0, 0)))
    before = repair._open_edges(T)
    P, T, filled = repair._fill_holes(P, T)
    assert filled == 1 and repair._flat_scraps(P, T, before)[1] == 0
    sheet = P[T].min(axis=(1, 2)) >= 0
    sheet &= P[T][:, :, 0].min(axis=1) > 20
    mask, many = repair._flat_scraps(P, T, np.vstack([before, T[sheet][:1, :2]]))
    assert many == 1 and np.array_equal(mask, sheet)


def test_a_file_that_is_all_flat_is_left_as_it_is(monkeypatch):
    """Two loose patches and nothing else: no body would stay, so nothing goes."""
    a, b = (_mend(monkeypatch, on, _patch(-4.0), _patch(4.0)) for on in (False, True))
    assert np.array_equal(a[1], b[1]) and a[2] == b[2]


def test_the_scrap_goes_whatever_the_part_s_size(monkeypatch):
    """A step is the file's own: the same cup and patches a thousand times smaller and larger."""
    for k in (0.02, 1000.0):
        (V, F), patch = _cup(), _patch(4.0)
        P, T, notes = _mend(monkeypatch, True, (V * k, F), (patch[0] * k, patch[1]))
        assert len(np.unique(repair._pieces(T))) == 1, k


def test_off_never_asks(monkeypatch):
    monkeypatch.setattr(repair, "_flat_scraps", lambda *a, **k: pytest.fail("asked with the switch off"))
    _mend(monkeypatch, False, _cup(), _patch(0.0))


def test_beside_a_closed_body_a_loose_surface_is_saved_and_a_scrap_alone_goes(monkeypatch):
    """With the loose surfaces kept as well (DESIGN_LOOSE_SAVED, asked first): the patches in the mouth of the file's one body are
    scraps; a tube beside a closed body is a loose surface, set aside before any filling and never asked."""
    monkeypatch.setattr(repair, "LOOSE", True)
    P, T, notes = _mend(monkeypatch, True, _cup(), _patch(-4.0))
    assert repair.repair.loose is None and "1 flat scrap left in holes removed" in notes
    (V, F), (B, G) = _cup(), _cup()
    P, T, notes = repair.repair(*_both((V, np.vstack([F, [(24, 24 + i, 25 + i) for i in range(1, 23)]])), (B + [40.0, 0, 0], G[np.arange(len(G)) % 3 != 2])))
    assert repair.repair.loose is not None and not any("scrap" in n for n in notes)


def test_with_the_rims_read_together_a_patch_in_the_lost_face_is_part_of_it(monkeypatch):
    """Both switches on, the cup's own volume known. A patch in the mouth's plane that faces as the lost face
    did is what the remesher left of that face: the lid is laid round it, one closed body, and where it bulges the body bulges with it.
    A patch facing the other way, or lying below the rim, is no part of it: a scrap if it encloses nothing, as with this switch alone."""
    monkeypatch.setattr(repair, "RIMS_TOGETHER", True)
    cup = _volume(*_mend(monkeypatch, True, _cup())[:2])
    for patches, more in (((_patch(-4.0), _patch(4.0)), 0.0), ((_patch(0.0, bulge=0.5),), 1.5), ((_patch(0.0, bulge=-0.5),), -1.5)):
        P, T, notes = _mend(monkeypatch, True, _cup(), *patches)
        assert len(np.unique(repair._pieces(T))) == 1 and not len(repair._open_edges(T))
        assert _volume(P, T) == pytest.approx(cup + more, abs=1e-3) and not any("scrap" in n for n in notes)
    V, F = _patch(0.0)
    for patch in ((V, F[:, ::-1]), _patch(0.0, z=19.7)):
        P, T, notes = _mend(monkeypatch, True, _cup(), patch)
        assert len(np.unique(repair._pieces(T))) == 1 and _volume(P, T) == pytest.approx(cup, abs=1e-3)
        assert "1 flat scrap left in holes removed" in notes
