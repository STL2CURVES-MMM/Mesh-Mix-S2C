"""The tier-1 claim's strips (mmm/cad.py Segmenter._claim_strips, DESIGN_CLAIM_STRIP; 2026-11-29).

A mesher can place one row of corners less precisely than the rest: on ABC 1913 a torus face's seam row stood 1.2e-4 to
6.8e-4 mm off a surface its other corners held to 2e-7. The claim, at its exact limit, released the strip of triangles along
that row, and the Segmenter fitted its crumbs as cylinders of the tube's radius. The rule keeps such a strip with its surface
when every corner lies within the mesh's tolerance and the strip is enclosed by the surface's kept triangles. A row further
off than the tolerance, or a strip along the region's border, still goes. The torus is made here; no mesh is stored."""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from mmm import cad, meshio  # noqa: E402
from mmm.fitting import Torus  # noqa: E402
from mmm.report import NULL  # noqa: E402

R, r = 30.0, 6.0
NP, NT = 120, 36          # corners round the axis and round the tube
TOL = 0.01                # mm: the mesh's tolerance the Segmenter is given
LIM = 2e-5                # mm: the claim's exact limit


def _torus(row_off=0.0, row=0):
    """A welded torus grid; the corners of one row round the axis (phi index `row`) moved row_off along the tube's normal."""
    ph = 2 * np.pi * np.arange(NP) / NP
    th = 2 * np.pi * np.arange(NT) / NT
    P, T = np.meshgrid(ph, th, indexing="ij")
    rr = np.full(P.shape, r)
    rr[row] += row_off
    V = np.stack([(R + rr * np.cos(T)) * np.cos(P), (R + rr * np.cos(T)) * np.sin(P), rr * np.sin(T)], -1).reshape(-1, 3)
    idx = np.arange(NP * NT).reshape(NP, NT)
    F = []
    for i in range(NP):
        for j in range(NT):
            a, b, c, d = idx[i, j], idx[(i + 1) % NP, j], idx[(i + 1) % NP, (j + 1) % NT], idx[i, (j + 1) % NT]
            F += [[a, b, c], [a, c, d]]
    sh = meshio.Shell(V, np.asarray(F, dtype=np.int64))
    return cad.Segmenter(sh.V, sh.F, sh.topo, TOL, NULL)


def _claim(seg, faces):
    prim = Torus(np.zeros(3), np.array([0.0, 0.0, 1.0]), R, r)
    d = np.abs(prim.distance(seg.V[seg.F[faces]].reshape(-1, 3))).reshape(-1, 3).max(1)
    keep = d <= LIM
    return keep, seg._claim_strips(prim, faces, keep)


def test_an_enclosed_loose_row_within_the_tolerance_stays():
    seg = _torus(row_off=7e-4, row=40)
    faces = np.arange(len(seg.F))
    keep, kept = _claim(seg, faces)
    released = ~keep
    assert released.sum() == 4 * NT          # (the two triangles each side of every corner of the row)
    assert kept[released].all() and not kept[keep].any()


def test_a_row_further_off_than_the_tolerance_goes():
    seg = _torus(row_off=2 * TOL, row=40)
    faces = np.arange(len(seg.F))
    keep, kept = _claim(seg, faces)
    assert (~keep).sum() > 0 and not kept.any()


def test_a_strip_along_the_region_border_goes():
    # the region holds the half of the torus with phi index 41 and up: the loose row 40 runs along its border, where the
    # strip's outer edges border triangles outside the region, so it is not enclosed
    seg = _torus(row_off=7e-4, row=40)
    phi_row = np.repeat(np.arange(NP), 2 * NT)
    faces = np.nonzero((phi_row >= 40) & (phi_row < 100))[0]
    keep, kept = _claim(seg, faces)
    assert (~keep).sum() > 0 and not kept.any()
