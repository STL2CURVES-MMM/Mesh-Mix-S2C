# identify/listorder.py: new 2026-12-27 (with DESIGN_LIST_ORDER=1, off by default).
"""Whose order are a file's triangles listed in: Fusion's, Onshape's, or neither we know?

Both programs mesh a face in strips, so a triangle nearly always shares an edge with the next one in the file, and each program turns the
corners from one triangle to the next in a way of its own. With equal corners made one and edge i of a triangle running from its
corner i to the next (corners 0 to 2), a step is the pair (edge of this triangle, edge of the next) that is the same edge:

  - fewer than NEAR of the steps share an edge: no strips, no answer;
  - else the two commonest pairs: 1-0 and 2-0 is Fusion's order, 1-0 and 1-2 is Onshape's, any other two are no answer.

What it says is who wrote the FIRST mesh. A program that edits the triangles and leaves the list as it was keeps the order: of 168 files
MeshLab made from 24 true exports, 167 still read as their first writer's. So the answer is never "exported by", and never "untouched":
  - the words for the user (SAYS) are true of an export and of a changed copy alike;
  - it is a reading of its own ("list_order"), no part of the exporter's, the origin's or the remesh's;
  - no tool or cart may be chosen on it unless another reading says the file is untouched. The register refuses it (route.Field.beside).
Where another program wrote the first mesh, and Fusion or Onshape only passed it on, it says nothing of that program.

For files whose header would read `STLB ATF`, Autodesk's present writer: 21 public files of its older kernel (`STLB ASM`) aren't listed in
strips (5% to 59% of the steps share an edge) and get no answer.

STLs only: an OBJ's faces may have many sides, and cutting them into triangles is our own reader's order; a 3MF was never measured.

Figures: 25 of the 26 Fusion and Onshape meshes the exporter's
reader leaves open, 12 of 12 read after the rule was fixed, no wrong name on 709 meshes of other programs. Our Fusion files are small
made shapes, and all may come from one version of each program.

The idea that an exporter's walk over a face can be read from the list is STL2STEP's (tools/stl_order.py, MIT licence). The rule and this
code are ours; no line of theirs is used."""
import os

import numpy as np

ON = os.environ.get("DESIGN_LIST_ORDER") == "1"
MOST = 200_000       # triangles read, from the start of the file: the order is the same all through, and this bounds time and memory
FEWEST = 20          # triangles: under this two commonest pairs are chance
NEAR = 0.75          # share of steps that share an edge: Fusion's and Onshape's exports 0.83 to 1.0. OpenSCAD's reach 1.0 too: the pairs tell those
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
        return None, how + f" (under {NEAR:.0%}: not listed in strips)", data
    how += f", most often as {pairs[0][0]}-{pairs[0][1]} and {pairs[1][0]}-{pairs[1][1]}"
    if c.ravel()[top[1]] == c.ravel()[top[2]]:
        return None, how + ", the second no commoner than the third", data
    got = WAYS.get(frozenset(pairs[:2]))
    return got, how + ("; tells who wrote the first mesh, not whether it was changed since" if got else ": no order we know"), data
