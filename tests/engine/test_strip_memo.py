"""_chord_strip's memo stays bounded on a sculpted part (2026-11-30, faults/ka4_forced_cad_memory). The memo is keyed by
the round tried and a flat group. On a sculpted surface every refit is a new round and every triangle its own flat group,
so a memo that lived for the whole segmentation only grew: 2.6 million entries in five minutes on a 50,000-triangle
sculpt, copied into every worker's snapshot, and the conversion took all the machine's memory. It now lives for one seed
decision, keeps no group of one triangle, and is not shared with the workers. The shape is made here; no mesh is stored."""
import numpy as np
import pytest

import mms2c  # noqa: F401  (before numpy-heavy imports, as the engine's scripts do)

m3 = pytest.importorskip("manifold3d")

from mmm import cad, meshio  # noqa: E402
from mmm.report import NULL  # noqa: E402

BOUND = 500         # entries: the most the memo may hold at once on this part (it held 4,154 before, 14 after, 2026-11-30)
SEGMENTS = 24       # segments round the blob's sphere: 334 triangles in all, about ten seconds


def _sculpt():
    """A slab with a lumpy blob on top: a sphere pushed in and out by a few waves, so no simple surface fits it."""
    slab = m3.Manifold.cube([60.0, 60.0, 6.0]).translate([-30.0, -30.0, -6.0])

    def bump(p):
        x, y, z = p
        r = (x * x + y * y + z * z) ** 0.5 or 1.0
        k = 1.0 + 0.18 * np.sin(3.1 * x / r + 0.7) * np.cos(2.3 * y / r) + 0.12 * np.sin(4.7 * z / r)
        return (x * k * 1.3, y * k, z * k * 0.8)
    blob = m3.Manifold.sphere(18.0, SEGMENTS).warp(bump)
    return slab + blob


def test_strip_memo_bounded():
    body = _sculpt()
    mm = body.to_mesh()
    V, F = np.asarray(mm.vert_properties, dtype=float)[:, :3], np.asarray(mm.tri_verts, dtype=np.int64)
    sh = meshio.Shell(V, F)
    seg = cad.Segmenter(sh.V, sh.F, sh.topo, 0.02, NULL)
    seen = [0]
    orig = cad._chord_strip

    def watched(s, prim, tris, bound=False):
        r = orig(s, prim, tris, bound=bound)
        seen[0] = max(seen[0], len(s.__dict__.get("_strip_memo", {})))
        return r
    cad._chord_strip = watched
    try:
        seg.run()
    finally:
        cad._chord_strip = orig
    assert seen[0] <= BOUND, f"_chord_strip's memo held {seen[0]} entries at once"


def test_strip_memo_not_shared():
    """The workers' snapshots leave the memo out: each copy would carry the main process's into every worker."""
    assert "_strip_memo" in cad._SEEDS_NOT_SHARED
    assert "_strip_memo" in cad._CLAIM_NOT_SHARED
