"""(2026-12-23): a shell's touching distance (DESIGN_TOUCH_FILE: 2 of its file's floors) travels with
the shell, never in the module.

Until 12-23 it was regular._TOUCH, set by each Segmenter as it was made: whatever read it afterwards in that process used the
floor of the Segmenter made LAST, whichever shell it belonged to. A body whose shells are all segmented before any is built, a
worker given two bodies, a 3MF built part by part, the next test (test_exact_edges failed after test_booking): each took
another mesh's floor. Here two copies of one torus, written as float32 at sizes 1 and 25.4 (floors 32 times apart), are
segmented in one process, the second after the first, as a multi-shell body's are."""
import numpy as np
import pytest

from mms2c import workers
from mmm import cad, fitting, meshio, regular

TOL = 0.034


def _torus(k, R=25.0, r=6.0, nu=36, nv=14):
    u = np.linspace(0, 2 * np.pi, nu, endpoint=False)
    v = np.linspace(0, 2 * np.pi, nv, endpoint=False)
    U, V = np.meshgrid(u, v, indexing="ij")
    pts = np.c_[((R + r * np.cos(V)) * np.cos(U)).ravel(), ((R + r * np.cos(V)) * np.sin(U)).ravel(),
                (r * np.sin(V)).ravel()]
    pts = (k * pts).astype(np.float32).astype(np.float64)       # (written as float32: the floor follows the size)
    i, j = np.meshgrid(np.arange(nu), np.arange(nv), indexing="ij")
    a, b = i * nv + j, ((i + 1) % nu) * nv + j
    c, d = ((i + 1) % nu) * nv + (j + 1) % nv, i * nv + (j + 1) % nv
    tris = np.stack([np.c_[a.ravel(), b.ravel(), c.ravel()], np.c_[a.ravel(), c.ravel(), d.ravel()]], 1).reshape(-1, 3)
    return meshio.Shell(pts, tris.astype(np.int64))


@pytest.fixture
def two(monkeypatch):
    monkeypatch.setattr(regular, "TOUCH_FILE", True)
    monkeypatch.setattr(workers, "start", lambda *a, **k: None)
    small, big = _torus(1.0), _torus(25.4)
    first = cad.Segmenter(small.V, small.F, small.topo, TOL)
    second = cad.Segmenter(big.V, big.F, big.topo, 25.4 * TOL)      # (made after the first, as a body's next shell is)
    return small, first, second


def test_each_shell_keeps_its_own_distance(two):
    small, first, second = two
    assert first.touch == 2.0 * regular._file_floor(first)
    assert second.touch == 2.0 * regular._file_floor(second)
    assert second.touch > 4.0 * first.touch, (first.touch, second.touch)
    # (a plane and a cylinder 5 of the first shell's touching distances apart, 10 of its floors: apart on the first shell's
    # own reading; on the second's, which every reader used once the second shell was made, they touched)
    gap = 5.0 * first.touch
    plane, cyl = fitting.Plane([0, 0, 0], [0, 0, 1]), fitting.Cylinder([0, 0, 2.0 + gap], [1, 0, 0], 2.0)
    assert regular.contact(plane, cyl, first.touch) is None
    assert regular.contact(plane, cyl, second.touch) is not None


def test_a_shell_is_built_on_its_own_distance(two):
    small, first, second = two
    first.detail = 0.6
    first.run()
    unset = regular.TOUCH_UNSET[0]
    asm, faces, regions = cad.build_cad_shell(small, TOL, seg=first)
    assert asm.touch == first.touch != second.touch
    # (every contact() of the build was given its shell's distance: none fell back to TOUCHING)
    assert regular.TOUCH_UNSET[0] == unset


def test_without_a_shell_the_fixed_distance(monkeypatch):
    monkeypatch.setattr(regular, "TOUCH_FILE", True)
    big = _torus(25.4)
    seg = cad.Segmenter(big.V, big.F, big.topo, 25.4 * TOL)     # (a shell made in this process: its distance is its own)
    gap = 0.5 * seg.touch
    plane, cyl = fitting.Plane([0, 0, 0], [0, 0, 1]), fitting.Cylinder([0, 0, 2.0 + gap], [1, 0, 0], 2.0)
    assert regular.contact(plane, cyl, seg.touch) is not None
    # (given no shell, TOUCHING, whatever shell was made before: test_exact_edges' case, which took the last shell's)
    assert regular.contact(plane, cyl) is None
