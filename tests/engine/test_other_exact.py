"""An OBJ, PLY or OFF file is converted from its corners as written, not from a 32-bit STL of them (DESIGN_OTHER_EXACT): a 6-decimal OBJ more than 128 units out had corners moved by up to 17 of its own steps."""
import mms2c  # noqa: F401  (first, for the BLAS kernel)
import numpy as np
import pytest

from mms2c import features as F
from mms2c import merged as M
from mms2c import repair as R
from mmm import meshio, precision
from mmm.meshio import NULL

FAR = 300.123457        # where the box stands: 32-bit numbers are 3.1e-5 apart there


def box():
    V = np.array([[x, y, z] for x in (0, 10) for y in (0, 20) for z in (0, 7)], float) + [FAR, 0.654321, 0.111111]
    T = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
    return np.round(V, 6), T


def write_obj(path, V, T):
    path.write_text("".join("v %.6f %.6f %.6f\n" % tuple(p) for p in V) + "".join("f %d %d %d\n" % tuple(t + 1) for t in T))
    return str(path)


def write_off(path, V, T):
    path.write_text(f"OFF\n{len(V)} {len(T)} 0\n" + "".join("%.6f %.6f %.6f\n" % tuple(p) for p in V) + "".join("3 %d %d %d\n" % tuple(t) for t in T))
    return str(path)


@pytest.fixture
def handed(monkeypatch):
    """What _convert_other hands on: the copy read by each of the two readers, and its reading, while it is there."""
    got = {}

    def convert_file(src, out, *a, **k):
        got["head"] = meshio._head(src)
        got["ours"] = F.load_stl(src)
        got["writer"] = precision.file_writer()
        bodies, _ = meshio.load_and_prepare(src, file_corners=True, report=NULL)
        got["second"] = np.vstack([s.V for b in bodies for s in b])
    monkeypatch.setattr(M, "convert_file", convert_file)
    return got


def places(P):
    return {tuple(p) for p in np.round(P, 12).tolist()}


@pytest.mark.parametrize("write, name", [(write_obj, "box.obj"), (write_off, "box.off")])
def test_the_corners_are_the_files_own(tmp_path, monkeypatch, handed, write, name):
    V, T = box()
    f = write(tmp_path / name, V, T)
    monkeypatch.setattr(M, "OTHER_EXACT", True)
    M._convert_other(f, "out.step", None, NULL, "auto")
    assert places(handed["ours"][0]) == places(V) and places(handed["second"]) == places(V)
    monkeypatch.setattr(M, "OTHER_EXACT", False)
    M._convert_other(f, "out.step", None, NULL, "auto")
    assert handed["head"] != meshio.COPY_HEAD
    assert np.abs(handed["ours"][0][:, 0].max() - V[:, 0].max()) > 1e-6       # (the fault: a corner off by more than a step)


def test_the_files_own_step_is_held_either_way(tmp_path, monkeypatch, handed):
    V, T = box()
    f = write_obj(tmp_path / "box.obj", V, T)
    said = []
    for on in (True, False):
        monkeypatch.setattr(M, "OTHER_EXACT", on)
        M._convert_other(f, "out.step", None, NULL, "auto")
        said.append(handed["writer"].kind)
    assert said[0] == said[1]


def test_a_corner_written_twice_is_still_joined(tmp_path, monkeypatch, handed):
    """Not taken for a split part's copy, whose corners the 3MF reader joined before."""
    monkeypatch.setattr(M, "OTHER_EXACT", True)
    monkeypatch.setattr(meshio, "SECOND_WELD", True)
    V, T = box()
    V, T = np.vstack([V, V[7] + [1e-6, 0, 0]]), T.copy()
    T[2, 2] = 8         # (one triangle writes corner 7 one step off)
    f = write_obj(tmp_path / "box.obj", V, T)
    M._convert_other(f, "out.step", None, NULL, "auto")
    # (the loader leaves two corners a step apart to the repair, as in any file whose numbers can tell them apart; the 32-bit
    # copy ran them together by its rounding)
    p, t, notes = R.repair(*(np.array(x) for x in handed["ours"]))
    assert len(np.unique(t)) == 8 and not R.leftovers() and any("crack" in n for n in notes)
    assert len(places(handed["second"])) == 8


def test_a_parts_copy_and_a_files_copy_are_told_apart(tmp_path):
    V, T = box()
    a, b = str(tmp_path / "a.stl"), str(tmp_path / "b.stl")
    M._write_exact(a, V, T)
    M._write_exact(b, V, T, meshio.COPY_HEAD)
    assert meshio.is_exact(a) and meshio.is_exact(b)
    assert meshio.is_joined(a) and not meshio.is_joined(b)
    assert np.array_equal(meshio.read_stl(a), meshio.read_stl(b))
    assert len(meshio.EXACT_HEAD) == len(meshio.COPY_HEAD) == 80


def test_off_by_default():
    import os
    if os.environ.get("DESIGN_OTHER_EXACT") != "1":
        assert not M.OTHER_EXACT
