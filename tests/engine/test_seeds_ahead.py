"""Seeds worked out ahead in the worker processes (2026-11-22, efficiency group B; mmm/cad.py
Segmenter._seeds_ahead, with EFF_SEEDS_AHEAD=1): the segmentation must come out as the plain loops
give it, seed for seed, whichever answers arrive in time. The shapes are made here; no mesh is stored."""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
m3 = pytest.importorskip("manifold3d")

from mms2c import merged, workers  # noqa: E402
from mmm import cad, meshio  # noqa: E402
from mmm.pipeline import auto_tolerance  # noqa: E402
from mmm.report import NULL  # noqa: E402


def _part():
    """A plate with holes of several sizes, chamfered and plain, a ball and a cone standing on it, and a torus
    let into it: flat faces, rounds on shared and separate axes, and seeds that take each other's triangles."""
    p = m3.Manifold.cube([90.0, 60.0, 6.0]).translate([-45.0, -30.0, 0.0])
    e = 0.001
    for k, (x, y, r) in enumerate([(-30, -15, 3.0), (-30, 15, 4.0), (-10, -15, 2.5), (-10, 15, 5.0), (10, -15, 3.5)]):
        p = p - m3.Manifold.cylinder(8.0, r, r, 48).translate([x, y, -1.0])
        if k % 2 == 0:
            p = p - m3.Manifold.cylinder(0.4 + e, r, r + 0.4 + e, 48).translate([x, y, 6.0 - 0.4])
    p = p + m3.Manifold.sphere(6.0, 64).translate([12.0, 14.0, 6.0])
    p = p + m3.Manifold.cylinder(9.0, 7.0, 2.0, 64).translate([32.0, 0.0, 5.0])
    ring = m3.CrossSection.circle(1.5, 32).translate([8.0, 0.0])
    p = p - m3.Manifold.revolve(ring, 64).translate([32.0, 0.0, 6.0])
    mm = p.to_mesh()
    V, F = np.asarray(mm.vert_properties, dtype=float)[:, :3], np.asarray(mm.tri_verts, dtype=np.int64)
    return meshio.Shell(V, F)


def _wave(nx=16, ny=12):
    """A block with a wavy top no simple surface fits: every triangle of the top is a seed of its own, most of
    them end as a facet or are put off, and each reads the ones before it."""
    x, y = np.meshgrid(np.linspace(0.0, 40.0, nx + 1), np.linspace(0.0, 30.0, ny + 1), indexing="ij")
    top = np.c_[x.ravel(), y.ravel(), (8.0 + 1.5 * np.sin(x / 6.0) * np.cos(y / 4.0) + 0.02 * x * y / 30.0).ravel()]
    bottom = np.c_[x.ravel(), y.ravel(), np.zeros(x.size)]
    V = np.r_[top, bottom]
    at = lambda i, j: i * (ny + 1) + j      # noqa: E731
    n = len(top)
    F = []
    for i in range(nx):
        for j in range(ny):
            a, b, c, d = at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)
            F += [(a, b, c), (a, c, d), (n + a, n + c, n + b), (n + a, n + d, n + c)]
    rim = ([at(i, 0) for i in range(nx)] + [at(nx, j) for j in range(ny)] + [at(i, ny) for i in range(nx, 0, -1)]
           + [at(0, j) for j in range(ny, 0, -1)])
    for a, b in zip(rim, rim[1:] + rim[:1]):
        F += [(a, n + a, n + b), (a, n + b, b)]
    return meshio.Shell(V, np.array(F, dtype=np.int64))


def _wave_holed():
    """The wavy block with two holes through it: once a hole's wall is found its axis is known, and every seed
    near it is also tried on that axis (Segmenter._axis_hypotheses), which an answer worked out ahead must have
    tried on the same axes."""
    sh = _wave()
    block = m3.Manifold(m3.Mesh(vert_properties=np.asarray(sh.V, dtype=np.float32), tri_verts=np.asarray(sh.F, dtype=np.uint32)))
    for x, y, r in ((12.0, 10.0, 4.0), (29.0, 19.0, 3.0)):
        block = block - m3.Manifold.cylinder(30.0, r, r, 40).translate([x, y, -5.0])
    mm = block.to_mesh()
    return meshio.Shell(np.asarray(mm.vert_properties, dtype=float)[:, :3], np.asarray(mm.tri_verts, dtype=np.int64))


class _WaveModel:
    """The wavy top as one of our freeform models (merged.OurSurface asks it for signed() and normal())."""
    kind = "freeform"

    def signed(self, P):
        return P[:, 2] - (8.0 + 1.5 * np.sin(P[:, 0] / 6.0) * np.cos(P[:, 1] / 4.0) + 0.02 * P[:, 0] * P[:, 1] / 30.0)

    def normal(self, P):
        gx = 1.5 / 6.0 * np.cos(P[:, 0] / 6.0) * np.cos(P[:, 1] / 4.0) + 0.02 * P[:, 1] / 30.0
        gy = -1.5 / 4.0 * np.sin(P[:, 0] / 6.0) * np.sin(P[:, 1] / 4.0) + 0.02 * P[:, 0] / 30.0
        n = np.c_[-gx, -gy, np.ones(len(P))]
        return n / np.linalg.norm(n, axis=1)[:, None]


def _hold_patches(seg):
    """Two areas of the wavy top held as freeform patches of ours, as merged._segment puts our features in: with
    patch 119 their triangles are taken, yet open to a surface the corners state."""
    c = seg.V[seg.F].mean(1)
    for x0, x1, y0, y1 in ((8, 20, 6, 18), (26, 36, 14, 26)):
        patch = np.nonzero((seg.fn[:, 2] > 0.5) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1))[0]
        assert len(patch) > 10
        prim = merged.OurSurface(_WaveModel(), None, 1.0)
        seg.label[patch] = len(seg.regions)
        seg.regions.append(cad.Region(prim, patch, seg.sense_of(prim, patch)))


LIGHT = [False]     # whether the workers' labels are one byte a triangle (EFF_SEED_LIGHT)


def _segmented(sh, ahead, monkeypatch, held=False):
    monkeypatch.setattr(cad, "_SEEDS_AHEAD", ahead)
    monkeypatch.setattr(cad, "_CLAIM_POOL", False)
    monkeypatch.setattr(cad, "_CLAIM_OPEN", held)
    monkeypatch.setattr(cad, "_SEED_LIGHT", ahead and LIGHT[0])
    tol = auto_tolerance(float(np.linalg.norm(sh.V.max(0) - sh.V.min(0))), "cad", 0.9)
    seg = cad.Segmenter(sh.V, sh.F, sh.topo, tol, NULL)
    if held:
        _hold_patches(seg)
    seg.run()
    return seg


def _fresh_workers():
    """Stops the workers an earlier test left, which would be on the kernel they pinned for themselves, and on Linux
    the fork server too. Python starts worker processes there from one server process, launched with the first pool
    and kept: it hands every later worker the environment it was launched in, so a kernel set afterwards never
    reached them, and their numbers weren't this process's."""
    workers.stop()
    try:
        from multiprocessing import forkserver

        forkserver._forkserver._stop()
    except (ImportError, AttributeError):
        pass


def _blas_core():
    """The OpenBLAS kernel family numpy runs in this process, or None if it can't be asked."""
    import ctypes
    import glob
    for path in glob.glob(os.path.join(os.path.dirname(os.path.dirname(np.__file__)), "numpy.libs", "*openblas*")):
        try:
            lib = ctypes.CDLL(path)
        except OSError:
            continue
        for name in ("scipy_openblas_get_corename64_", "openblas_get_corename64_", "scipy_openblas_get_corename",
                     "openblas_get_corename"):
            f = getattr(lib, name, None)
            if f is not None:
                f.restype = ctypes.c_char_p
                return f().decode()
    return None


def test_bits_reads_packbits():
    rng = np.random.default_rng(3)
    a = rng.random(1003) < 0.4
    at = rng.integers(0, len(a), 500)
    assert np.array_equal(cad._bits(np.packbits(a), at), a[at])


def test_workers_on_another_kernel_are_not_used():
    """A pool whose worker's numbers differ from this process's is left alone: the plain loop runs."""
    class Pool:
        def submit(self, f):
            import concurrent.futures
            job = concurrent.futures.Future()
            job.set_result("other")
            return job

    pool = Pool()
    assert workers.same_numbers(pool) is False and pool._same_numbers is False
    assert len(workers.numbers()) == 32 and workers.numbers() == workers.numbers()


@pytest.mark.parametrize("shape,tiers,held", [(_part, "1", False), (_wave, "0", False), (_wave, "1", True),
                                               (_wave_holed, "0", False)])
def test_seeds_ahead_give_the_plain_loops_segmentation(shape, tiers, held, monkeypatch):
    """With and without the tier-1 claim, and with freeform patches of ours open to it: the same labels, surfaces
    and triangles as one seed after another, after each loop and at the end, twice over (which answers are in time
    differs from run to run)."""
    monkeypatch.setenv("DESIGN_TIERS", tiers)
    if "OPENBLAS_CORETYPE" not in os.environ:
        # (pytest loads numpy before stl2curves can pin the kernel, and a worker, importing stl2curves first, would
        # pin it for itself: the workers are told to run the kernel this process runs)
        core = _blas_core()
        if core is None:
            pytest.skip("the workers can't be put on this process's BLAS kernel")
        monkeypatch.setenv("OPENBLAS_CORETYPE", core)
    if workers.WORKERS < 2:
        # (a machine of two or three cores keeps one worker, and workers.start starts no pool for one: GitHub's
        # Linux machine for private repositories is such a machine, and these tests failed there as "the workers
        # never took part", 2026-12-01, with or without the change under test)
        pytest.skip("this machine has too few cores for a worker pool (workers.WORKERS is 1)")
    _fresh_workers()
    monkeypatch.setattr(cad, "SEEDS_AHEAD_MIN", 8)
    monkeypatch.setattr(cad, "CLAIM_POOL_SEEDS", 8)
    sh = shape()
    hashes = []
    monkeypatch.setattr(cad, "_SEG_HASH", True)
    monkeypatch.setattr(cad.Segmenter, "_seeds_note", lambda self, name, how, since: hashes.append(self._seg_hash()))
    plain = _segmented(sh, False, monkeypatch, held)
    plain_hashes, hashes[:] = list(hashes), []
    used = []
    real = cad.Segmenter._seeds_ahead

    def counted(self, *a, **k):
        out = real(self, *a, **k)
        used.append(out is not None)
        return out

    monkeypatch.setattr(cad.Segmenter, "_seeds_ahead", counted)
    try:
        for light in (False, True):     # (the second time with EFF_SEED_LIGHT: one byte a triangle in the workers)
            LIGHT[0] = light
            ahead = _segmented(sh, True, monkeypatch, held)
            assert hashes == plain_hashes       # (after the claim, the main loop and the seeds put off)
            hashes[:] = []
            assert np.array_equal(ahead.label, plain.label)
            assert ahead._seg_hash() == plain._seg_hash()
            assert [r.kind for r in ahead.regions] == [r.kind for r in plain.regions]
    finally:
        workers.stop()
    if not any(used):       # (say why, since it differs by machine: too little free memory, or other numbers)
        free = workers._free_memory()
        workers.start(len(sh.F))
        pool = workers.get()
        why = (f"free memory {None if free is None else round(free / 2**30, 2)} GB, {workers._workers_for(len(sh.F))} of "
               f"{workers.WORKERS} workers wanted, pool {'up' if pool is not None else 'not up'}, same numbers "
               f"{None if pool is None else workers.same_numbers(pool)}")
        workers.stop()
        raise AssertionError("the workers never took part: the test showed nothing (" + why + ")")
