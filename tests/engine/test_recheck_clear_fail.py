"""EFF_RECHECK_CLEAR_FAIL: a fail that one measure decides by MARGIN past its limit gets no second look,
which can't bring it back under (a second look moved p99 by under 5% of the tolerance on 28 gate rechecks). A fail by a hair
still gets one. compare is replaced by a counter: no mesh is needed."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import mms2c  # noqa: E402,F401
from mmm import fidelity  # noqa: E402


def _r(p99=0.5, local=0.0, ww_points=0.0, ww=0.0):
    return {"to_shape": {"p99": p99, "p999": p99, "max": p99}, "to_mesh": {"p99": p99, "p999": p99}, "wrong_way": ww,
            "wrong_way_shape": 0.0, "wrong_way_points": ww_points, "within": 1.0, "within2": 1.0, "worst_distance": p99,
            "worst": None, "local_max": local, "allow": 1.0, "n_points": 1000}


def _judge(monkeypatch, r):
    calls = []

    def compare(shape, meshes, tol, n_points=None, seed=0, fine=False, corners=None):
        calls.append(fine)
        return dict(r)
    monkeypatch.setattr(fidelity, "compare", compare)

    class Shell:
        V = F = None
    v = fidelity.judge(None, [Shell()], 1.0)
    return v, calls


def test_a_clear_fail_gets_no_second_look_with_its_switch(monkeypatch):
    monkeypatch.setattr(fidelity, "RECHECK_CLEAR_FAIL", True)
    clear = _r(p99=fidelity.Verdict.P99_K * 1.5, local=fidelity.Verdict.LOCAL_K + 1)
    v, calls = _judge(monkeypatch, clear)
    assert not v.ok and calls == [False]
    hair = _r(p99=fidelity.Verdict.P99_K * 1.02, local=fidelity.Verdict.LOCAL_K + 1)
    v, calls = _judge(monkeypatch, hair)
    assert not v.ok and calls == [False, True]
    monkeypatch.setattr(fidelity, "RECHECK_CLEAR_FAIL", False)
    v, calls = _judge(monkeypatch, clear)
    assert calls == [False, True]


def test_a_pass_still_gets_its_second_look(monkeypatch):
    monkeypatch.setattr(fidelity, "RECHECK_CLEAR_FAIL", True)
    close = _r(p99=fidelity.Verdict.P99_K * 0.98)
    v, calls = _judge(monkeypatch, close)
    assert v.ok and calls == [False, True]
