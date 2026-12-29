"""The front's three trial tools ask the tray (features._ask_tools): each acts when a
cart lays it, stays off when none does, and obeys its DESIGN_ switch when the user set one; with the route off and no
switch, off, as before. The answer travels to the workers on the shared mesh."""
import pickle
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from mms2c import carts, features as F, route as R  # noqa: E402,F401

SW = {"FRONT_TOL": "DESIGN_FRONT_TOL", "SOURCE_CHECK": "DESIGN_SOURCE_CHECK", "PIPE_SIMPLE": "DESIGN_PIPE_SIMPLE"}


def _case(origin="primary", mesh="clean", content="mostly flat"):
    return R.Case.from_verdict({k: {"value": v, "evidence": "test"} for k, v in
                                (("origin", origin), ("mesh", mesh), ("content", content))})


def _tools(tray):
    keep = {f: getattr(F, f) for f in SW}
    try:
        with R.working_from(tray):
            return F._ask_tools()
    finally:
        for f, v in keep.items():
            setattr(F, f, v)


def test_off_with_the_route_off_and_no_switch():
    t = R.REGISTRY.pull(_case(), env={})
    assert _tools(t) == {f: False for f in SW}


def test_on_where_a_cart_lays_them():
    t = R.REGISTRY.pull(_case(), env={R.FORCE_CARTS: "?primary CAD export"})
    got = _tools(t)
    assert got["SOURCE_CHECK"] and got["PIPE_SIMPLE"] and not got["FRONT_TOL"]
    t2 = R.REGISTRY.pull(_case(origin="remeshed"), env={R.FORCE_CARTS: "?primary CAD export"})
    assert not any(_tools(t2).values())


def test_the_switch_has_the_last_word():
    on = R.REGISTRY.pull(_case(), env={"DESIGN_FRONT_TOL": "1"})
    assert _tools(on)["FRONT_TOL"]
    off = R.REGISTRY.pull(_case(), env={R.FORCE_CARTS: "?primary CAD export", "DESIGN_SOURCE_CHECK": "0"})
    got = _tools(off)
    assert not got["SOURCE_CHECK"] and got["PIPE_SIMPLE"]


def test_the_answer_travels_on_the_mesh():
    import numpy as np
    m = F.Mesh(np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]], float),
               np.array([[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]]))
    m.tools = {"SOURCE_CHECK": True, "PIPE_SIMPLE": False, "FRONT_TOL": False}
    keep = F.SOURCE_CHECK
    try:
        F._adopt_tools(pickle.loads(pickle.dumps(m)))
        assert F.SOURCE_CHECK is True
    finally:
        F.SOURCE_CHECK = keep
