"""A file is read once for the mending and for the look back at it (2026-12-28): merged._mended had read it again, 0.1 to 0.4 s on small parts and seconds on large ones."""
import numpy as np

import mms2c  # noqa: F401  (first: the workers' BLAS kernel)
from mms2c import convert, features, merged
from mmm import pipeline as mpipe
from mmm import precision


def plate(path, lost=0):
    """A plate with a hole, by manifold3d, its first triangles left out."""
    import manifold3d as m3
    m = (m3.Manifold.cube([60, 40, 8]) - m3.Manifold.cylinder(20, 7, 7, 48).translate([20, 20, -5])).to_mesh64()
    T = np.asarray(m.vert_properties, float)[:, :3][np.asarray(m.tri_verts)][lost:]
    a = np.zeros(len(T), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    a["v"] = T
    path.write_bytes(b" " * 80 + np.uint32(len(a)).tobytes() + a.tobytes())
    return str(path)


def test_the_corners_handed_on_are_the_files_own(tmp_path):
    """Untouched by the mending of three lost triangles; and the reading of its numbers is the one a second look would give."""
    p = plate(tmp_path / "a.stl", lost=3)
    precision.set_file(None)
    got = convert.prepare(p, 0.01, mesh_only=True)
    kept, writer = [x.tobytes() for x in got.read], precision.file_writer()
    said = repr(writer), writer.step
    pts, tris = features.load_stl(p)
    again = precision.file_writer()
    assert kept == [pts.tobytes(), tris.tobytes()] and said == (repr(again), again.step)
    assert len(got.tris) == len(tris) + 3


def test_a_conversion_reads_its_file_once(tmp_path, monkeypatch):
    p, seen, real = plate(tmp_path / "a.stl"), [], convert.load_stl
    monkeypatch.setattr(convert, "load_stl", lambda q: seen.append(q) or real(q))
    r = merged.convert_file(p, str(tmp_path / "a.step"), None, None, base=mpipe.Options())
    assert len(seen) == 1 and r["valid"] and r["faces"] == 7
