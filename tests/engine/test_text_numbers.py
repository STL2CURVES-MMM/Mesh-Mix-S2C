"""DESIGN_TEXT_NUMBERS (2026-12-31, mmm/meshio.py _numbers_meant): a mesh saved as text is read with the numbers the program held. The decimal print of a 32-bit number is another double
than the number, some 1e-9 beside it, and a part of 39 faces came out as 2,244 flat ones for it. The meshes are made here."""
import struct

import mms2c  # noqa: F401  (first, before numpy: it pins the numbers library)
import numpy as np
import pytest

from mmm import meshio, precision


@pytest.fixture(autouse=True)
def on(monkeypatch):
    monkeypatch.setattr(meshio, "TEXT_NUMBERS", True)


def _tube(n=60, r=8.3, h=21.7, at=(3.1, -4.7, 2.9)):
    """Triangles of a round wall whose corners are no round numbers, as doubles."""
    a = 2 * np.pi * np.arange(n + 1) / n
    rows = [np.c_[r * np.cos(a), r * np.sin(a), np.full(n + 1, z)] + at for z in np.linspace(0.0, h, 5)]
    out = []
    for low, top in zip(rows, rows[1:]):
        for i in range(n):
            out += [(low[i], low[i + 1], top[i + 1]), (low[i], top[i + 1], top[i])]
    return np.array(out)


def _binary(path, T):
    with open(path, "wb") as f:
        f.write(b"\0" * 80 + struct.pack("<I", len(T)))
        for t in np.asarray(T, dtype="<f4"):
            f.write(b"\0" * 12 + t.tobytes() + b"\0\0")
    return meshio.read_any(str(path))


def _text(path, T, form):
    """T written as text, by the file's extension."""
    P = np.asarray(T).reshape(-1, 3)
    word = lambda p: " ".join(form(x) for x in p)
    n, kind = len(T), path.suffix
    if kind == ".stl":
        rows = ["solid part"]
        for t in P.reshape(-1, 3, 3):
            rows += ["facet normal 0 0 0", "outer loop"] + ["vertex " + word(p) for p in t] + ["endloop", "endfacet"]
        rows.append("endsolid part")
    elif kind == ".obj":
        rows = ["v " + word(p) for p in P] + ["f %d %d %d" % (3 * k + 1, 3 * k + 2, 3 * k + 3) for k in range(n)]
    elif kind == ".off":
        rows = ["OFF", f"{3 * n} {n} 0"] + [word(p) for p in P] + ["3 %d %d %d" % (3 * k, 3 * k + 1, 3 * k + 2) for k in range(n)]
    else:
        rows = ["ply", "format ascii 1.0", f"element vertex {3 * n}"] + [f"property double {c}" for c in "xyz"]
        rows += [f"element face {n}", "property list uchar int vertex_indices", "end_header"]
        rows += [word(p) for p in P] + ["3 %d %d %d" % (3 * k, 3 * k + 1, 3 * k + 2) for k in range(n)]
    path.write_text("\n".join(rows) + "\n", encoding="ascii")
    return meshio.read_any(str(path))


@pytest.mark.parametrize("kind", [".stl", ".obj", ".off", ".ply"])
@pytest.mark.parametrize("form", ["%.9g", "%.8e", "%.12g"])
def test_a_text_file_holds_the_numbers_of_the_binary_one(tmp_path, kind, form):
    T = _tube().astype(np.float32)
    held = _binary(tmp_path / "b.stl", T)
    got = _text(tmp_path / f"t{kind}", T, lambda x: form % x)
    assert got.dtype == np.float64 and np.array_equal(got, held)
    # ... and so the file's precision is read the same (without the cure one was "printed in full", the other "rounded to nearest")
    assert precision.read_writer(got).kind == precision.read_writer(held).kind


def test_off_it_is_the_file_as_written(tmp_path, monkeypatch):
    T = _tube().astype(np.float32)
    monkeypatch.setattr(meshio, "TEXT_NUMBERS", False)
    got = _text(tmp_path / "t.obj", T, lambda x: "%.9g" % x)
    assert not np.array_equal(got, T.astype(float)) and np.abs(got - T).max() < 1e-7


def test_six_decimals_of_32_bit_numbers_are_what_a_binary_file_of_them_holds(tmp_path):
    """The rounding stays: nobody can tell what stood behind the sixth decimal."""
    T = _tube(at=(31.0, -47.0, 62.0)).astype(np.float32)
    got = _text(tmp_path / "t.stl", T, lambda x: "%.6f" % x)
    assert np.array_equal(got, _binary(tmp_path / "b.stl", np.round(T.astype(float), 6)))


@pytest.mark.parametrize("form", ["%.4f", "%.6g", "%.10f", "%.15g", "%.16g", "%.17g"])
def test_numbers_that_are_no_32_bit_numbers_stay_as_written(tmp_path, form):
    """A CAD program's doubles, and prints of few digits, which say nothing of what was behind them."""
    T = _tube()
    got = _text(tmp_path / "t.stl", T, lambda x: form % x)
    assert np.array_equal(got, np.array([float(form % x) for x in T.ravel()]).reshape(T.shape))


def test_round_sizes_stay_as_written(tmp_path):
    """A box of 0.1, 12.7 and 33.3: its few short decimals prove nothing."""
    q = np.array([[0.1, 0.1, 0.1], [12.7, 0.1, 0.1], [12.7, 33.3, 0.1], [0.1, 33.3, 0.1]])
    T = np.array([q[[0, 1, 2]], q[[0, 2, 3]]])
    assert np.array_equal(_text(tmp_path / "t.obj", T, lambda x: "%g" % x), T)


def test_broken_numbers_pass_through(tmp_path):
    """What isn't a number is the next step's to drop, as before."""
    T = _tube().astype(np.float32)
    P = T.astype(float).copy()
    P[3, 1, 2] = np.nan
    got = _text(tmp_path / "t.stl", P, lambda x: "nan" if np.isnan(x) else "%.9g" % x)
    assert np.isnan(got[3, 1, 2]) and np.array_equal(np.delete(got, 3, 0), np.delete(T.astype(float), 3, 0))


@pytest.mark.parametrize("piece", [1 << 18, 100])
def test_a_number_put_in_by_hand_stays(tmp_path, monkeypatch, piece):
    """Among prints of 32-bit numbers a few that are none, whoever was asked for the proof: here none of them was."""
    monkeypatch.setattr(meshio, "MEANT_SAMPLE", 1000)
    monkeypatch.setattr(meshio, "MEANT_PIECE", piece)
    T = _tube().astype(np.float32)
    v = T.astype(float).reshape(-1)
    asked = set(np.linspace(0, len(v) - 1, 1000).astype(int).tolist())
    odd = [i for i in range(len(v)) if i not in asked][5::90]
    v[odd] += np.linspace(1.234567890123e-3, 7.7e-3, len(odd))
    got = _text(tmp_path / "t.obj", v.reshape(T.shape), lambda x: "%.9g" % x if x == np.float32(x) else "%.15g" % x).reshape(-1)
    wrote = np.array([float("%.15g" % x) for x in v[odd]])
    assert len(odd) > 10 and np.array_equal(got[odd], wrote)
    rest = np.setdiff1d(np.arange(len(v)), odd)
    assert np.array_equal(got[rest], T.astype(float).reshape(-1)[rest])


@pytest.mark.parametrize("prints", [("digits", 9), ("digits", 8), ("decimals", 6), ("decimals", 9)])
def test_given_back_is_the_print_read_the_other_way(prints):
    """Held against Python's own printing, over many sizes of numbers, with zeros, whole numbers and negative ones."""
    r = np.random.default_rng(1)
    f = (r.normal(size=6000) * 10.0 ** r.integers(-5, 6, 6000)).astype(np.float32).astype(float)
    f = np.r_[f, 0.0, 1.0, -10.0, 1000.0, 0.5, 9.9999999, 99999.99].astype(np.float32).astype(float)
    form = "%%.%dg" % prints[1] if prints[0] == "digits" else "%%.%df" % prints[1]
    v = np.array([float(form % x) for x in f])
    near = v.astype(np.float32).astype(float)
    back = np.array([float(form % x) for x in near]) == v
    want = np.where(back, near, v)
    got = precision.given_back(v, prints)
    assert np.count_nonzero(got != want) <= 1 and back.mean() > 0.99       # (a tie may fall the other way: such a number stays as written)
    if prints == ("digits", 9):
        assert np.count_nonzero(got != f) <= 1
