"""Halving a freeform area must not reach for facets that aren't in it (2026-12-24).

pipes.add_pipes can give one loose facet to two chains, so a facet of an area may name a piece that lies partly outside
it. blends._freeform_pieces then looked the outside facet up in its table of sides, and the KeyError ended the whole
conversion (a test part 2, after 677 s). The shape is made here; no mesh is stored."""
import os
import sys
from types import SimpleNamespace

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from mms2c import blends  # noqa: E402

ROUND = 24      # facets round the half tube
ALONG = 6       # and along it


def _half_tube():
    """The facets of a half tube, two triangles a cell, as the few arrays the halving reads."""
    a, z = np.linspace(0, np.pi, ROUND + 1), np.linspace(0, 12.0, ALONG + 1)
    pts = np.array([(5 * np.cos(t), 5 * np.sin(t), h) for t in a for h in z])
    at = lambda i, j: i * (ALONG + 1) + j
    tris = np.array([t for i in range(ROUND) for j in range(ALONG)
                     for t in ((at(i, j), at(i + 1, j), at(i + 1, j + 1)), (at(i, j), at(i + 1, j + 1), at(i, j + 1)))])
    n = np.cross(pts[tris[:, 1]] - pts[tris[:, 0]], pts[tris[:, 2]] - pts[tris[:, 0]])
    area = np.linalg.norm(n, axis=1) / 2
    sides = {}
    for k, t in enumerate(tris):
        for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            sides.setdefault(tuple(sorted(map(int, e))), []).append(k)
    nbrs = [[] for _ in tris]
    for pair in sides.values():
        if len(pair) == 2:
            nbrs[pair[0]].append(pair[1])
            nbrs[pair[1]].append(pair[0])
    return SimpleNamespace(pts=pts, fverts=list(tris), fn=n / (2 * area[:, None]), farea=area, nbrs=nbrs,
                           fcent=pts[tris].mean(1))


def _halved(monkeypatch, mesh, facets, unit):
    """The pieces of the area when the whole of it fits no surface and any half does."""
    monkeypatch.setattr(blends.freeform, "fit",
                        lambda m, f: (None, None) if len(f) > len(facets) * 0.7 else ("fits", 0.0))
    return [sorted(p[0].tolist()) for p in blends._freeform_pieces(mesh, facets, unit)]


def test_a_piece_that_reaches_out_of_the_area_counts_with_what_it_has_in_it(monkeypatch):
    mesh = _half_tube()
    outside = len(mesh.farea) - 1
    facets = np.arange(outside)         # (all but the last facet)
    piece = [3, 4, 5, outside]          # what two features listing one facet look like from inside the area
    pieces = _halved(monkeypatch, mesh, facets, lambda a: list(piece) if a in piece else [int(a)])
    assert len(pieces) == 2
    assert sorted(x for p in pieces for x in p) == facets.tolist()
    assert any(set(piece[:3]) <= set(p) for p in pieces)


def test_where_no_piece_reaches_out_the_halves_are_the_same(monkeypatch):
    mesh = _half_tube()
    facets = np.arange(len(mesh.farea))
    asked = []

    def unit(a):
        asked.append(a)
        return [0, 1, 2, 3] if a in (0, 1, 2, 3) else [int(a)]

    areas = blends._areas
    given = []
    monkeypatch.setattr(blends, "_areas", lambda m, free, u: given.append(u) or areas(m, free, u))
    pieces = _halved(monkeypatch, mesh, facets, unit)
    assert len(pieces) == 2 and sum(map(len, pieces)) == len(facets)
    assert given and all(u is unit for u in given)      # the caller's own grouping, untouched
