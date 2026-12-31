"""One border that can't be made fails the faces beside it, not the whole body (2026-11-04, mmm/brep.py chain_edges_or_fail, _polyline_edges).
test part 19: one border whose two ends are one point, and the part went to 1,823 flat faces, invalid, against 178 now."""
import os
import sys
from types import SimpleNamespace

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from OCP.BRep import BRep_Builder  # noqa: E402

from mmm.brep import BRepAssembler  # noqa: E402


def _assembler(V, vtol=1e-3):
    a = object.__new__(BRepAssembler)
    a.V = np.asarray(V, dtype=float)
    a.vtol = np.full(len(V), vtol)
    a.B = BRep_Builder()
    a._verts = {}
    a.failed_regions = []
    a.broken_borders = set()
    return a


def test_a_border_whose_two_ends_are_one_point_fails_only_its_faces():
    """What really happened: no edge can join a point to itself, and OpenCascade refuses."""
    a = _assembler([[1, 2, 3], [1, 2, 3 + 1e-9], [1, 2, 3 + 1e-8]])
    a.build_chain_edges = lambda chain: setattr(chain, "edges", a._polyline_edges(chain.verts))
    chain = SimpleNamespace(left=3, right=7, edges=None, verts=[0, 1, 2])
    a.chain_edges_or_fail(chain)
    assert chain.edges == []
    assert a.broken_borders == {3, 7}


def test_a_border_that_fails_takes_only_its_own_faces():
    a = _assembler([[0, 0, 0], [1, 0, 0]])

    def boom(chain):
        raise RuntimeError("edge failed")

    a.build_chain_edges = boom
    chain = SimpleNamespace(left=3, right=7, edges=None)
    a.chain_edges_or_fail(chain)
    assert chain.edges == []
    assert a.broken_borders == {3, 7}
    assert sorted(r for r, _ in a.failed_regions) == [3, 7]


def test_an_open_border_has_one_face_to_fail():
    a = _assembler([[0, 0, 0], [1, 0, 0]])

    def boom(chain):
        raise RuntimeError("edge failed")

    a.build_chain_edges = boom
    a.chain_edges_or_fail(SimpleNamespace(left=2, right=-1, edges=None))
    assert a.broken_borders == {2}
