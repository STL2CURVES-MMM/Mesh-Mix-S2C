"""DESIGN_WELD_3MF (2026-12-26): the corners of a 3MF are joined as an STL's are, by distance at the
precision of the numbers written, object by object and before placing; not in cells of 0.0001 mm."""
import zipfile

import numpy as np
import pytest

import mms2c  # noqa: F401
from mms2c import read3mf

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
CUBE = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], float)
FACES = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6],
                  [3, 0, 4], [3, 4, 7]])


def _object(k, V, F, fmt):
    v = "".join('<vertex x="%s" y="%s" z="%s"/>' % tuple(fmt(float(c)) for c in p) for p in V)
    t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in F)
    return f'<object id="{k}" type="model"><mesh><vertices>{v}</vertices><triangles>{t}</triangles></mesh></object>'


def _read(path, meshes, fmt=repr, unit="millimeter", transform="", one_object=False):
    body = "".join(_object(k + 1, V, F, fmt) for k, (V, F) in enumerate(meshes))
    ids = [k + 1 for k in range(len(meshes))]
    if one_object:
        body += '<object id="99" type="model"><components>' + "".join(f'<component objectid="{k}"/>' for k in ids) + "</components></object>"
        ids = [99]
    place = f' transform="{transform}"' if transform else ""
    items = "".join(f'<item objectid="{k}"{place}/>' for k in ids)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("3D/3dmodel.model", f'<?xml version="1.0" encoding="UTF-8"?><model unit="{unit}" xmlns="{CORE}">'
                                       f'<resources>{body}</resources><build>{items}</build></model>')
    return read3mf.read_3mf(str(path))


def _loose(V, F, nudge=0.0):
    """Every triangle with corners of its own, as float32 numbers; every second triangle's moved by nudge along x."""
    P = V[F].reshape(-1, 3).copy()
    P[np.repeat(np.arange(len(F)) % 2 == 1, 3), 0] += nudge
    return P.astype(np.float32).astype(float), np.arange(3 * len(F)).reshape(-1, 3)


def _open(T):
    e = np.sort(np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], axis=1)
    return int((np.unique(e, axis=0, return_counts=True)[1] != 2).sum())


@pytest.fixture(params=[True, False], ids=["on", "off"])
def weld(request, monkeypatch):
    monkeypatch.setattr(read3mf, "WELD", request.param)
    return request.param


def _ball(level, radius):
    import trimesh
    s = trimesh.creation.icosphere(level, radius=radius)
    return np.asarray(s.vertices).astype(np.float32).astype(float), np.asarray(s.faces)


def test_a_small_object_keeps_its_distinct_corners(tmp_path, weld):
    V, F = _ball(4, 0.0015)             # (corners about 0.0001 apart: a watch part in inches, or a model in metres read as mm)
    (_, P, T, _), = _read(tmp_path / "a.3mf", [(V, F)])
    assert (len(P) == len(V) and len(T) == len(F)) is weld


def test_a_large_object_closes(tmp_path, weld):
    # one corner written twice, two float32 steps apart at 5,000 mm: 0.001 mm, ten of today's cells
    V = CUBE * 900 + 4100.0
    P, F = _loose(V, FACES, 2 * float(np.spacing(np.float32(5000.0))))
    (_, _, T, _), = _read(tmp_path / "a.3mf", [(P, F)])
    assert (_open(T) == 0) is weld


def test_two_corners_either_side_of_a_cell_edge_join(tmp_path, weld):
    # one float32 step apart at 30 mm (1.9e-6), the edge of a cell of 1e-4 between them
    a = np.float32(30.00005)
    b = np.nextafter(a, np.float32(0)) if np.round(float(a) * 1e4) > 300000 else np.nextafter(a, np.float32(99))
    assert np.round(float(a) * 1e4) != np.round(float(b) * 1e4)
    V = np.array([[a, 0, 0], [0, 20, 0], [0, 0, 20], [b, 0, 0], [0, 0, 20], [0, -20, 0]], float)
    (_, P, _, _), = _read(tmp_path / "a.3mf", [(V, np.array([[0, 1, 2], [3, 4, 5]]))])
    assert (len(P) == 4) is weld


def test_the_last_decimal_is_no_reason_to_join(tmp_path, monkeypatch):
    # distinct corners one step of the last decimal apart, in a file of 5 decimals: kept, on a closed mesh
    monkeypatch.setattr(read3mf, "WELD", True)
    V, F = _ball(4, 23.7)
    V = np.round(V, 5)
    a, b = F[0][0], F[0][1]
    V[b] = V[a] + [1e-5, 0, 0]
    (_, P, T, _), = _read(tmp_path / "a.3mf", [(V, F)], fmt=lambda x: f"{x:.5f}")
    assert len(P) == len(V) and len(T) == len(F) and _open(T) == 0


@pytest.mark.parametrize("unit", ["millimeter", "inch", "meter", "micron"])
def test_the_unit_and_the_placement_change_nothing(tmp_path, monkeypatch, unit):
    monkeypatch.setattr(read3mf, "WELD", True)
    P, F = _loose(CUBE * 9 + 13.7, FACES, 2 * float(np.spacing(np.float32(20.0))))
    for place in ("", "0.8 0.6 0 -0.6 0.8 0 0 0 1 17.25 -3.5 2.125", "0.01 0 0 0 0.01 0 0 0 0.01 900 0 0"):
        (_, Q, T, _), = _read(tmp_path / "a.3mf", [(P, F)], unit=unit, transform=place)
        assert len(Q) == 8 and len(T) == 12 and _open(T) == 0


def test_two_parts_of_one_object_keep_their_own_corners(tmp_path, weld):
    # two cubes that touch: each part's corners are its own; today they share those that coincide
    (_, P, T, L), = _read(tmp_path / "a.3mf", [(CUBE * 10, FACES), (CUBE * 10 + [10, 0, 0], FACES)], one_object=True)
    assert len(P) == (16 if weld else 12)
    assert not weld or not set(T[L == 0].ravel()) & set(T[L == 1].ravel())
    assert _open(T[L == 0]) == _open(T[L == 1]) == 0


def test_where_the_same_corners_join_nothing_moves(tmp_path, monkeypatch):
    """The same points, numbers and triangles as before, so the conversion is the same."""
    V, F = _ball(4, 23.7)
    meshes = [(V + [31.3, -12.9, 40.1], F), _loose(CUBE * 20, FACES)]
    monkeypatch.setattr(read3mf, "WELD", False)
    off = _read(tmp_path / "a.3mf", meshes)
    monkeypatch.setattr(read3mf, "WELD", True)
    on = _read(tmp_path / "a.3mf", meshes)
    for (_, P, T, L), (_, Q, U, M) in zip(off, on):
        assert np.array_equal(P, Q) and np.array_equal(T, U) and np.array_equal(L, M)


def test_broken_numbers_are_left_apart(tmp_path, monkeypatch):
    monkeypatch.setattr(read3mf, "WELD", True)
    V = np.r_[CUBE * 10, [[np.nan, 0, 0]], CUBE[:1] * 10]
    lab = read3mf._same_corners(V, FACES)
    assert lab[9] == lab[0] and len(set(lab)) == 9
