"""How a file wrote its numbers, read from its values (mmm/precision.read_writer, 2026-12-06, the floor step): a binary
file's last bits (rounded to nearest: nothing changes; a sticky last bit: u a whole step; a coarser grid: half of it),
a text file's digits (fixed decimals, significant digits, float32 printed in full, the double itself), and the one
reading kept per file (set_file, held through a pin). The values are made here; no mesh is stored."""
import math
import os
import sys
import tempfile

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from mmm import precision  # noqa: E402


def _values(n=6000, lo=0.5, hi=150.0, seed=1):
    """Coordinates spread over four decades, as (n, 3) float64."""
    rng = np.random.default_rng(seed)
    return np.exp(rng.uniform(math.log(lo), math.log(hi), (n, 3))) * rng.choice([-1.0, 1.0], (n, 3))


def _floor(V, w):
    F = np.arange(len(V) // 3 * 3).reshape(-1, 3)
    return precision.of_mesh(V, F, [], writer=w), precision.of_mesh(V, F, [], writer=None)


def _bits(V, set_mask=0, clear_mask=0):
    b = V.astype(np.float32).view(np.uint32)
    b = (b | np.uint32(set_mask)) & ~np.uint32(clear_mask)
    return b.view(np.float32).astype(np.float64)


def test_float32_rounded_to_nearest_changes_nothing():
    V = _values().astype(np.float32).astype(np.float64)
    w = precision.read_writer(V)
    assert w.values32 and w.kind == "float32, rounded to nearest" and w.u(150.0) == 0.0
    p, q = _floor(V, w)
    assert p.floor() == q.floor() and p.rounding == q.rounding and p.grid == q.grid


def test_a_sticky_last_bit_makes_u_a_whole_step():
    V = _bits(_values(), set_mask=1)
    w = precision.read_writer(V)
    assert "sticky" in w.kind and w.steps == 1.0
    p, q = _floor(V, w)
    top = float(np.abs(V).max())
    assert p.floor() == pytest.approx(math.sqrt(3) * float(np.spacing(np.float32(top))))
    assert q.floor() == pytest.approx(float(np.spacing(np.float32(top))))


def test_a_coarser_grid_makes_u_half_the_grid():
    V = _bits(_values(), clear_mask=3)          # two trailing zero bits: a grid of 4 float32 steps
    w = precision.read_writer(V)
    assert "coarser grid" in w.kind
    top = float(np.abs(V).max())
    step = 2.0 ** (math.floor(math.log2(top)) - 23)
    assert w.u_abs == pytest.approx(2 * step)
    p, _ = _floor(V, w)
    assert p.floor() == pytest.approx(math.sqrt(3) * 2 * step)


def test_too_few_values_read_as_before(monkeypatch):
    # (a box on whole millimetres: a few distinct values, no binade holds enough to show a writer's bits)
    V = np.array([[x, y, z] for x in (0.0, 10.0, 20.0) for y in (0.0, 5.0) for z in (0.0, 3.0)])
    w = precision.read_writer(V)
    assert w.values32 and w.u(20.0) == 0.0
    monkeypatch.setattr(precision, "GRID_STEP", False)
    p, q = _floor(V, w)
    assert p.floor() == q.floor() and p.grid == q.grid
    # (with DESIGN_GRID_STEP the older reading's grid of 1, a floor of 0.87, is known for the design's own round numbers: the
    # corners state what float32 holds there, read by itself or with the writer as the engine hands it on, body_writer)
    monkeypatch.setattr(precision, "GRID_STEP", True)
    F = np.arange(len(V)).reshape(-1, 3)
    p, q = _floor(V, precision.body_writer(V, F))
    assert p.grid is None and q.grid is None
    assert p.floor() == q.floor() == pytest.approx(float(np.spacing(np.float32(20.0))))


def test_fixed_decimals():
    V = np.vectorize(lambda x: float(f"{x:.6f}"))(_values())
    w = precision.read_writer(V)
    assert w.kind == "fixed 6 decimals" and w.u_abs == pytest.approx(5e-7) and w.grid == pytest.approx(1e-6)
    p, q = _floor(V, w)
    assert p.grid == pytest.approx(1e-6) and p.floor() == pytest.approx(math.sqrt(3) * 5e-7)
    assert q.floor() < 1e-12          # (as before: read as 64-bit values on no grid, the floor step's reason)


def test_significant_digits():
    V = np.vectorize(lambda x: float(f"{x:.6e}"))(_values())
    w = precision.read_writer(V)
    assert w.kind == "7 significant digits" and w.u_abs == pytest.approx(0.5e-4) and w.grid is None
    p, _ = _floor(V, w)
    assert p.floor() == pytest.approx(math.sqrt(3) * 0.5e-4)


def test_float32_printed_in_full():
    V = np.vectorize(lambda x: float(f"{x:.8e}"))(_values().astype(np.float32).astype(np.float64))
    w = precision.read_writer(V)
    assert w.kind == "float32 values printed in full" and w.f32 and not w.values32
    p, _ = _floor(V, w)
    top = float(np.abs(V).max())
    assert p.f32 and p.rounding == float(np.spacing(np.float32(top)))


def test_the_double_written_in_full():
    V = _values()                               # (doubles written as repr writes them: 17 digits where needed)
    w = precision.read_writer(V)
    assert w.kind.startswith("64-bit values written in full") and w.u(150.0) == 0.0
    p, _ = _floor(V, w)
    assert p.floor() == pytest.approx(float(np.spacing(float(np.abs(V).max()))))


def test_one_reading_per_file_held_through_a_pin():
    a, b = precision.Writer("a", True, True, 1.0, 0.0), precision.Writer("b", True, True, 0.0, 0.0)
    precision.set_file(a)
    assert precision.file_writer() is a
    precision.set_file(b, pin=True)
    precision.set_file(a)                       # (the loader of the copy made from b's file: held off)
    assert precision.file_writer() is b
    precision.set_file(None, pin=False)
    assert precision.file_writer() is None


def test_the_loader_reads_the_files_writer():
    from mms2c import features
    V = np.vectorize(lambda x: float(f"{x:.6f}"))(_values(900))
    tris = V.reshape(-1, 3, 3)
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "fixed6.stl")
        with open(path, "w", encoding="ascii", newline="\n") as fh:
            fh.write("solid t\n")
            for t in tris:
                fh.write("facet normal 0 0 1\nouter loop\n")
                for v in t:
                    fh.write(f"vertex {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
                fh.write("endloop\nendfacet\n")
            fh.write("endsolid t\n")
        features.load_stl(path)
    assert precision.file_writer().kind == "fixed 6 decimals"


# ---------------------------------------------------------------- 3MF (the floor step's second half)

def _fixed6(n=3000, seed=4):
    return np.round(_values(n, seed=seed), 6)


def _turn(deg):
    a = math.radians(deg)
    M = np.eye(4)
    M[:2, :2] = [[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]
    return M


def test_a_turned_object_keeps_its_u_and_loses_its_grid():
    V = _fixed6()
    w = precision.read_writer(V)
    assert w.kind == "fixed 6 decimals" and w.grid == pytest.approx(1e-6)
    p = precision.placed(w, 1.0, _turn(30.0), float(np.abs(V).max()))
    assert p.grid is None and not p.values32
    assert p.u_abs == pytest.approx(5e-7)
    assert p.floor_terms(200.0) == pytest.approx(w.floor_terms(150.0))     # (sqrt3 x 0.5e-6 = 1e-6 x sqrt3 / 2)


def test_a_translation_keeps_the_grid_only_on_whole_steps():
    V = _fixed6()
    w = precision.read_writer(V)
    on, off = np.eye(4), np.eye(4)
    on[3, :3] = [128.0, 64.000003, -5.0]
    off[3, :3] = [128.0, 64.0000003, -5.0]
    top = float(np.abs(V).max())
    assert precision.placed(w, 1.0, on, top).grid == pytest.approx(1e-6)
    assert precision.placed(w, 1.0, off, top).grid is None


def test_a_scaled_object_scales_its_u_and_a_unit_too():
    V = _fixed6()
    w = precision.read_writer(V)
    top = float(np.abs(V).max())
    M = np.eye(4)
    M[:3, :3] *= 2.5
    assert precision.placed(w, 1.0, M, top).u_abs == pytest.approx(2.5 * 5e-7)
    assert precision.placed(w, 25.4, np.eye(4), top).u_abs == pytest.approx(25.4 * 5e-7)


def test_float32_values_placed_carry_their_spacing():
    V = _values().astype(np.float32).astype(np.float64)
    w = precision.read_writer(V)
    top = float(np.abs(V).max())
    p = precision.placed(w, 1.0, _turn(15.0), top)
    assert p.spacing_abs == pytest.approx(float(np.spacing(np.float32(top))))
    F = np.arange(len(V) // 3 * 3).reshape(-1, 3)
    assert precision.of_mesh(V + 300.0, F, [], writer=p).rounding >= p.spacing_abs


def test_the_loosest_of_a_plate_names_each_object():
    a = precision.placed(precision.read_writer(_fixed6()), 1.0, np.eye(4), 150.0)
    V = _values(seed=7).astype(np.float32).astype(np.float64)
    b = precision.placed(precision.read_writer(V), 1.0, _turn(10.0), float(np.abs(V).max()))
    w = precision.loosest([("bracket", a), ("knob", b)])
    assert "bracket" in w.kind and "knob" in w.kind
    assert w.u_abs == max(a.u_abs, b.u_abs) and w.spacing_abs == max(a.spacing_abs, b.spacing_abs)
    assert w.grid is None
    assert precision.loosest([("bracket", a)]) is a and precision.loosest([("x", None)]) is None


def _write_3mf(path, objects):
    """A minimal 3MF: objects [(vertex lines as written, triangles, transform text or None)]."""
    import zipfile
    core = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
    res, build = [], []
    for i, (verts, tris, tr) in enumerate(objects, start=1):
        vs = "".join(f'<vertex x="{x}" y="{y}" z="{z}"/>' for x, y, z in verts)
        ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in tris)
        res.append(f'<object id="{i}" type="model" name="obj{i}"><mesh><vertices>{vs}</vertices>'
                   f'<triangles>{ts}</triangles></mesh></object>')
        build.append(f'<item objectid="{i}"' + (f' transform="{tr}"' if tr else "") + "/>")
    xml = (f'<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xmlns="{core}"><resources>{"".join(res)}'
           f'</resources><build>{"".join(build)}</build></model>')
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("3D/3dmodel.model", xml)


def test_a_plate_takes_its_objects_loosest_reading():
    from mms2c import merged, read3mf
    V1 = _fixed6(600, seed=11)
    V2 = np.round(_values(600, seed=12), 3)
    t1 = [(f"{x:.6f}", f"{y:.6f}", f"{z:.6f}") for x, y, z in V1]
    t2 = [(f"{x:.3f}", f"{y:.3f}", f"{z:.3f}") for x, y, z in V2]
    tris = [(i, i + 1, i + 2) for i in range(0, 597, 3)]
    turn = "0.866025403784 0.5 0 -0.5 0.866025403784 0 0 0 1 10 20 0"
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "plate.3mf")
        _write_3mf(path, [(t1, tris, None), (t2, tris, turn)])
        assert isinstance(read3mf.read_3mf(path), list)        # (the default return is unchanged)
        objects, raws = read3mf.read_3mf(path, with_raw=True)
        assert len(objects) == len(raws) == 2 and raws[1][0][1] == 1.0
        merged._plate(path)
    w = precision.file_writer()
    assert "obj1" in w.kind and "obj2" in w.kind and "fixed 6 decimals" in w.kind and "fixed 3 decimals" in w.kind
    assert w.u_abs == pytest.approx(5e-4)       # (the 3-decimal object, turned: half its last decimal)
    assert w.grid is None


def test_a_split_part_holds_the_file_and_its_float32_copy():
    from mms2c import merged
    file_w = precision.placed(precision.read_writer(_fixed6()), 1.0, np.eye(4), 150.0)
    V = np.array([[100.0, 120.0, 5.0], [130.0, 121.0, 6.0], [101.0, 140.0, 7.0]])
    w = merged._part_reading(file_w, V, [])    # (no elements known: the part's step is read from its own corners, later)
    assert w.spacing_abs == pytest.approx(float(np.spacing(np.float32(140.0))))
    assert w.u_abs == pytest.approx(5e-7)
    assert merged._part_reading(None, V).spacing_abs == w.spacing_abs
