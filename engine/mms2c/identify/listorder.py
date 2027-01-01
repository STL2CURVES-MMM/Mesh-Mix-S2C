# identify/listorder.py: new 2026-12-27 (with DESIGN_LIST_ORDER=1, off by default).
"""Whose order are a file's triangles listed in: Fusion's, Onshape's, or neither we know?

With equal corners made one and edge i of a triangle running from its corner i to the next (corners 0 to 2), a step from one triangle of
the file to the next is the pair (edge of this triangle, edge of the next) that is the same edge. Where too few steps share an edge (NEAR)
there is no answer; else the commonest pairs are looked up (WAYS), and pairs that aren't there are no answer.

What it says is who wrote the FIRST mesh. A program that edits the triangles and leaves the list as it was keeps the order: of 168 files
MeshLab made from 24 true exports, 167 still read as their first writer's. So the answer is never "exported by", and never "untouched":
  - the words for the user (SAYS) are true of an export and of a changed copy alike;
  - it is a reading of its own ("list_order"), no part of the exporter's, the origin's or the remesh's;
  - no tool or cart may be chosen on it unless another reading says the file is untouched. The register refuses it (route.Field.beside).
Where another program wrote the first mesh, and Fusion or Onshape only passed it on, it says nothing of that program.

Files of Autodesk's older kernel (header `STLB ASM`) get no answer.

STLs only: an OBJ's faces may have many sides, and cutting them into triangles is our own reader's order; a 3MF was never measured.

It was checked on small made shapes and on meshes of other programs, none of which got a wrong name. All of ours may come from one version
of each program.

The idea that an exporter's walk over a face can be read from the list is STL2STEP's (tools/stl_order.py, MIT licence). The rule and this
code are ours; no line of theirs is used."""
import os

import numpy as np

ON = os.environ.get("DESIGN_LIST_ORDER") == "1"
MOST = 200_000       # triangles read, from the start of the file: the order is the same all through, and this bounds time and memory
FEWEST = 20          # triangles: under this two commonest pairs are chance
NEAR = 0.75          # share of steps that share an edge (measured)
FUSION, ONSHAPE = "Fusion's order", "Onshape's order"
ANSWERS = (FUSION, ONSHAPE)
WAYS = {frozenset({(1, 0), (2, 0)}): FUSION, frozenset({(1, 0), (1, 2)}): ONSHAPE}
SAYS = {FUSION: "Its triangles are listed the way Fusion lists them.", ONSHAPE: "Its triangles are listed the way Onshape lists them."}


def steps(F):
    """(share of steps that share an edge, how often each of the 9 pairs of edges is the shared one, as a 3 x 3 table: edge of the
    triangle, edge of the next). F: triangles in the file's order, as numbers of corners made one. The edge may run either way in the
    next triangle: a turned one still follows its neighbour."""
    a, b = F[:-1], F[1:]
    way = np.full(len(a), -1)
    for i in range(3):
        for j in range(3):
            p, q, r, s = a[:, i], a[:, (i + 1) % 3], b[:, j], b[:, (j + 1) % 3]
            way[((p == s) & (q == r)) | ((p == r) & (q == s))] = 3 * i + j
    ok = way >= 0
    return (float(ok.mean()) if len(ok) else 0.0), np.bincount(way[ok], minlength=9).reshape(3, 3)


def read(tris):
    """(answer or None, one line of evidence, the numbers) for triangles (n, 3, 3) in the file's order."""
    from .exporter import weld
    n = min(len(tris), MOST)
    data = {"triangles": n, "of": len(tris)}
    if n < FEWEST:
        return None, f"{n} triangles, too few to tell an order (under {FEWEST})", data
    near, c = steps(weld(tris[:n])[1])
    top = np.argsort(-c.ravel(), kind="stable")[:3]
    pairs = [(int(k) // 3, int(k) % 3) for k in top]
    data.update(near=near, pairs=[[f"{i}-{j}", int(c[i, j])] for i, j in pairs])
    how = f"{near:.0%} of {n} triangles share an edge with the next in the list"
    if near < NEAR:
        return None, how + f" (under {NEAR:.0%})", data
    if c.ravel()[top[1]] == c.ravel()[top[2]]:
        return None, how + ", the second no commoner than the third", data
    got = WAYS.get(frozenset(pairs[:2]))
    return got, how + ("; tells who wrote the first mesh, not whether it was changed since" if got else ": no order we know"), data
