"""One face OCC can't bound exactly fails only itself (2026-12-04): cad._face_box falls back to the plain box (tolerances
included) when BRepBndLib.AddOptimal raises, as it did with Standard_RangeError on test part 44, where the whole
CAD attempt then fell to flat faces. The face is made here; no mesh is stored."""
import os
import sys
from types import SimpleNamespace

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from mmm import cad  # noqa: E402


def _box_face():
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
    from OCP.gp import gp_Pln
    return BRepBuilderAPI_MakeFace(gp_Pln(), 0.0, 10.0, 0.0, 5.0).Face()


def test_the_exact_box_of_a_plain_face():
    lo, hi = cad._face_box(_box_face())
    assert np.allclose(lo, [0, 0, 0], atol=1e-6) and np.allclose(hi, [10, 5, 0], atol=1e-6)


def test_a_face_whose_exact_box_raises_gets_its_plain_box(monkeypatch):
    import OCP.BRepBndLib as real
    from OCP.Standard import Standard_RangeError

    def refuse(*a):
        raise Standard_RangeError("NCollection_Array1::Resize")
    fake = SimpleNamespace(BRepBndLib=SimpleNamespace(AddOptimal_s=refuse, Add_s=real.BRepBndLib.Add_s))
    monkeypatch.setitem(sys.modules, "OCP.BRepBndLib", fake)
    lo, hi = cad._face_box(_box_face())
    assert (lo <= [1e-6, 1e-6, 1e-6]).all() and (hi >= [10 - 1e-6, 5 - 1e-6, -1e-6]).all()
    assert (hi - lo).max() < 10.1


# (2026-12-13) A face with nothing to bound: its box is void, and CornerMin raised Standard_ConstructionError, ending test part 21
# 's whole CAD attempt on its main body. The empty box (lowest corner above highest) fails only that face.

def _empty_face():
    from OCP.BRep import BRep_Builder
    from OCP.TopoDS import TopoDS_Face
    f = TopoDS_Face()
    BRep_Builder().MakeFace(f)
    return f


def test_a_face_with_nothing_to_bound_gets_the_empty_box():
    lo, hi = cad._face_box(_empty_face())
    assert (lo > hi).all()


def _plane_face(x0):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
    from OCP.gp import gp_Pln
    return BRepBuilderAPI_MakeFace(gp_Pln(), x0, x0 + 10.0, 0.0, 5.0).Face()


def test_an_empty_piece_read_back_leaves_the_line_up_whole(monkeypatch):
    # (the empty piece fits inside every face; the rule that a piece fitting this face and the next is the next's gives it
    # to b. Either way each face keeps its own piece and nothing is left over)
    monkeypatch.setitem(cad._cache, "box", {})
    a, b = _plane_face(0.0), _plane_face(100.0)
    got = cad._read_back_pieces([a, b], [a, _empty_face(), b], keys=["a", "b"])
    assert got is not None and got[0][0] == 0 and got[1][-1] == 2 and sorted(got[0] + got[1]) == [0, 1, 2]


def test_an_empty_written_face_takes_no_piece(monkeypatch):
    monkeypatch.setitem(cad._cache, "box", {})
    a, b = _plane_face(0.0), _plane_face(100.0)
    got = cad._read_back_pieces([a, _empty_face(), b], [a, b], keys=["a", "e", "b"])
    assert got == [[0], [], [1]]
