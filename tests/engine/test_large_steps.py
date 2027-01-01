"""EFF_BODIES_AT_ONCE (bodies.py) and EFF_MERGE_OUTLINE (features._merge_same_surface; 2026-12-30): two steps that went through the whole mesh in Python, or
again for each piece of a surface, do it in one go, with the same result. The meshes are made here; none is stored."""
import copy
import os
import subprocess
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import mms2c  # noqa: E402,F401
from mms2c import bodies, features  # noqa: E402
from mmm import keptcheck  # noqa: E402
from oldway import old_way  # noqa: E402,F401  (each test turns its own switch on)


def _box(at, size=1.0):
    """A closed box of twelve triangles."""
    P = np.array([(x, y, z) for z in (0, 1) for y in (0, 1) for x in (0, 1)], float) * size + at
    q = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    return P, np.array([t for a, b, c, d in q for t in ((a, b, c), (a, c, d))])


def _joined(boxes):
    P = np.vstack([p for p, _ in boxes])
    T = np.vstack([t + 8 * k for k, (_, t) in enumerate(boxes)])
    _, first, inv = np.unique(np.round(P, 9), axis=0, return_index=True, return_inverse=True)
    return P[first], inv.ravel()[T]


MESHES = {
    "one": _joined([_box((0, 0, 0))]),
    "apart": _joined([_box((0, 0, 0)), _box((5, 0, 0)), _box((0, 7, 1), 2.0)]),
    "one in another": _joined([_box((0, 0, 0), 9.0), _box((3, 3, 3))]),
    "touching along an edge": _joined([_box((0, 0, 0)), _box((1, 1, 0))]),
    "touching along a wall": _joined([_box((0, 0, 0)), _box((1, 0, 0))]),
    "with a loose corner": (lambda p, t: (np.vstack([[(9.0, 9.0, 9.0)], p]), t + 1))(*_box((0, 0, 0))),
    "open": (lambda p, t: (p, t[2:]))(*_box((0, 0, 0))),
}


@pytest.mark.parametrize("thin", [False, True])
@pytest.mark.parametrize("name", MESHES)
def test_the_same_bodies(name, thin, monkeypatch):
    pts, tris = MESHES[name]
    monkeypatch.setattr(bodies, "THIN_FILE", thin)
    was = bodies.split_bodies(pts, tris), bodies.touching(pts, tris, 1e-6)
    monkeypatch.setattr(bodies, "AT_ONCE", True)
    assert keptcheck.differs(was, (bodies.split_bodies(pts, tris), bodies.touching(pts, tris, 1e-6))) is None


def test_one_piece_is_told_without_the_search(monkeypatch):
    monkeypatch.setattr(bodies, "AT_ONCE", True)
    parents = []
    one = bodies._union_find
    monkeypatch.setattr(bodies, "_union_find", lambda n: (lambda pf: (parents.append((pf[0], pf[0].copy())), pf)[1])(one(n)))
    bodies.split_bodies(*MESHES["one"])
    assert all((now == then).all() for now, then in parents)
    monkeypatch.setattr(bodies, "PACKED_POINTS", 4)     # (a mesh too large for the packed numbers goes the old way)
    assert bodies.touching(*MESHES["touching along a wall"], 1e-6) is not None


def _pipe(rows=8, around=48):
    """(mesh, one cylinder's wall in pieces): each `rows` rings of the wall, cut in quarters."""
    u, z = np.meshgrid(np.linspace(0, 2 * np.pi, around, endpoint=False), np.linspace(0, 20, rows * 4 + 1))
    P = np.c_[5 * np.cos(u.ravel()), 5 * np.sin(u.ravel()), z.ravel()]
    T = []
    for r in range(rows * 4):
        for c in range(around):
            a, b = r * around + c, r * around + (c + 1) % around
            T += [(a, b, b + around), (a, b + around, a + around)]
    mesh = features.Mesh(P, np.array(T), np.arange(len(T)))
    features._mesh_tol = 1e-3
    model = features.Revolved(np.zeros(3), np.array([0, 0, 1.0]), line=(5.0, 0.0))
    found = []
    for r in range(4):
        for q in range(4):
            facets = [2 * ((r * rows + y) * around + x) + s for y in range(rows) for x in range(q * around // 4, (q + 1) * around // 4) for s in (0, 1)]
            found.append(features._described(mesh, copy.deepcopy(model), np.array(facets), True))
    return mesh, found


def test_the_same_joined_patches(monkeypatch):
    """Sixteen pieces of one wall come out as one patch, its outline counted out from the triangles for the first pieces alone."""
    mesh, found = _pipe()
    counted, one = [0], features._edge_counts
    monkeypatch.setattr(features, "_edge_counts", lambda t, n: (counted.__setitem__(0, counted[0] + len(t)), one(t, n))[1])
    was = features._merge_same_surface(mesh, found)
    before, counted[0] = counted[0], 0
    assert len(was) == 1 and len(was[0].facets) == len(mesh.farea)
    monkeypatch.setattr(features, "MERGE_OUTLINE", True)
    monkeypatch.setattr(features, "OUTLINE_FACETS", 0)
    got = features._merge_same_surface(mesh, found)
    assert keptcheck.differs(was, got) is None
    assert counted[0] < 0.35 * before


def test_an_outline_is_not_put_together_where_it_can_not_be():
    mesh, found = _pipe()
    lines = features._Outlines(mesh)
    a, b = found[0], found[1]
    uniq, counts = features._edge_counts(np.concatenate([mesh.tris[mesh.ftris[f]] for f in np.r_[a.facets, b.facets]]), len(mesh.pts))
    assert (lines.together(a, b) == uniq[counts == 1]).all()
    c = copy.copy(b)
    c.facets = np.r_[b.facets, a.facets[:1]]
    assert lines.together(a, c) is None                 # (a facet in both)
    lines.plain = False
    assert lines.together(a, b) is None                 # (a mesh with edges of three triangles)


@pytest.mark.parametrize("switch, name", [("EFF_BODIES_AT_ONCE", "bodies.AT_ONCE"), ("EFF_MERGE_OUTLINE", "features.MERGE_OUTLINE")])
def test_the_switches(switch, name):
    code = f"import mms2c; from mms2c import bodies, features; print({name})"
    say = lambda v: subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=dict(os.environ, **{switch: v}), capture_output=True, text=True, check=True).stdout.split()[-1]       # noqa: E731
    assert (say("0"), say("1")) == ("False", "True")
