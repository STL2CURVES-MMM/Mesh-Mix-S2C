"""The judge's floor for a 3MF project (judge fix (c)): the corners of a placed 3MF object are float64
numbers after placing, so reading the floor from their own format gave 2.8e-14 on a 127-unit part (test part 12) and the
limit fell to the measuring resolution, while the engine reads the same file's writing as 3.8e-6
(pipeline._declare, 5570256). The judge takes the floor as the engine does: each object's values as written, carried to
where they are placed, the loosest. The file is made here; no mesh is stored."""
import zipfile

import numpy as np
import pytest
import trimesh

import mms2c  # noqa: F401  (first: the workers' BLAS kernel)
from mms2c import judge as J
from mms2c import merged
from mmm import precision
from mms2c.read3mf import read_3mf

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"


def _write(path, transform):
    """A sphere of float32 values printed in full (as Bambu Studio writes them), placed by transform."""
    s = trimesh.creation.icosphere(4, radius=23.7)
    V = (np.asarray(s.vertices) + [31.3, -12.9, 40.1]).astype(np.float32)
    v = "".join('<vertex x="%s" y="%s" z="%s"/>' % tuple(repr(float(c)) for c in p) for p in V)
    t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in s.faces)
    model = (f'<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xmlns="{CORE}"><resources>'
             f'<object id="1" type="model"><mesh><vertices>{v}</vertices><triangles>{t}</triangles></mesh></object>'
             f'</resources><build><item objectid="1" transform="{transform}"/></build></model>')
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("3D/3dmodel.model", model)


TURNED = "0.8 0.6 0 -0.6 0.8 0 0 0 1 17.25 -3.5 2.125"


@pytest.mark.parametrize("transform", [TURNED, "1 0 0 0 1 0 0 0 1 0 0 0"])
def test_a_placed_3mf_floor_is_the_files_writing_as_the_engine_reads_it(tmp_path, transform):
    path = tmp_path / "plate.3mf"
    _write(path, transform)
    m = J.load_mesh(str(path), process=False)
    V, F = np.asarray(m.vertices, float), np.asarray(m.faces)
    floor = J.file_floor(str(path), V, F)
    # (the engine's reading: merged._plate_reading, then pipeline._declare's floor)
    objects, raws = read_3mf(str(path), with_raw=True)
    w = merged._plate_reading(objects, raws)
    top = float(np.abs(V).max())
    want = max(precision.of_mesh(V, np.zeros((0, 3), int), [], writer=w).floor(), w.floor_terms(top))
    assert floor == pytest.approx(want, rel=1e-12)
    size = float(np.linalg.norm(np.ptp(V, axis=0)))
    assert floor > 1e-8 * size      # (not the float64 spacing of placed values)
    if transform == TURNED:         # (the old reading, from the placed corners' own format: the fault, still there)
        assert J._floor(V, F) < 1e-10 * size


def test_an_stl_floor_is_as_before(tmp_path):
    """A mesh file that isn't a 3MF keeps the reading from its own values."""
    s = trimesh.creation.icosphere(3, radius=10.0)
    V = np.asarray(s.vertices).astype(np.float32).astype(float)
    F = np.asarray(s.faces)
    path = tmp_path / "p.stl"
    trimesh.Trimesh(V, F, process=False).export(path)
    assert J.file_floor(str(path), V, F) == J._floor(V, F)
