"""Joining level planes (mmm/cad.py _join_level_planes) leaves what it was given as it was: build_cad_shell
keeps those labels and regions to go back to when a later try is refused. Altered in place they stopped
agreeing, the next demotion left triangles of test part 34 with no region, and CAD faces failed for
the whole part (2026-11-03). The shape is made here; no mesh is stored."""
import numpy as np

import mms2c  # noqa: F401  (pins OpenBLAS before numpy is used)
from mmm import cad, meshio
from mmm.fitting import Plane
from mmm.pipeline import auto_tolerance
from mmm.report import NULL


def _cube():
    V = np.array([[0, 0, 0], [10, 0, 0], [10, 10, 0], [0, 10, 0], [0, 0, 10], [10, 0, 10], [10, 10, 10], [0, 10, 10]], float)
    F = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4],
                  [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]])
    return V, F


def _regions(seg):
    """Each side of the cube a region, the top in two, its triangles' own."""
    groups = [[0, 1], [2], [3], [4, 5], [6, 7], [8, 9], [10, 11]]
    labels = np.zeros(len(seg.F), dtype=np.int64)
    regions = []
    for r, g in enumerate(groups):
        g = np.array(g, dtype=np.int64)
        labels[g] = r
        P = seg.V[seg.F[g]]
        n = np.cross(P[0, 1] - P[0, 0], P[0, 2] - P[0, 0])
        prim = Plane(P[0, 0], n)
        regions.append(cad.Region(prim, g, seg.sense_of(prim, g)))
    return labels, regions


def test_joining_level_planes_leaves_its_input_as_it_was():
    V, F = _cube()
    sh = meshio.Shell(V, F)
    tol = auto_tolerance(float(np.linalg.norm(V.max(0) - V.min(0))), "cad", 0.9)
    seg = cad.Segmenter(sh.V, sh.F, sh.topo, tol, NULL)
    labels, regions = _regions(seg)
    labels_before = labels.copy()
    faces_before = [np.array(r.faces) for r in regions]

    out_labels, out_regions = cad._join_level_planes(seg, labels, regions)

    # (it did join the two halves of the top)
    assert len(out_regions) == len(regions) - 1
    assert out_labels[2] == out_labels[3]
    # (and what it was given still agrees with itself)
    assert np.array_equal(labels, labels_before)
    assert len(regions) == len(faces_before)
    for r, before in zip(regions, faces_before):
        assert np.array_equal(r.faces, before)
    for r, reg in enumerate(regions):
        assert (labels[np.asarray(reg.faces)] == r).all()
