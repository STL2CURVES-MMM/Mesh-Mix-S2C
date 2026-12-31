"""DESIGN_LOOK_BESIDE (cad._second_look): the second look fits several faces again in one trial. Where that made another face fail, the whole trial was thrown away, and
of 10 to 13 faces of test part 1 past the near limit none was ever mended. Now only the refits beside the face that went bad are given up. The building and measuring are left out here."""
import os
import sys
import types

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import mms2c  # noqa: E402,F401
from mmm import cad, lookpredict  # noqa: E402

N = 7           # regions in a row along x, four triangles each; each shares a side with the next


def _row():
    V = np.array([[x, y, 0.0] for x in range(2 * N + 1) for y in (0, 1)])
    F = np.array([t for i in range(2 * N) for t in ([2 * i, 2 * i + 2, 2 * i + 1], [2 * i + 1, 2 * i + 2, 2 * i + 3])])
    seg = types.SimpleNamespace(V=V, F=F, fa=np.full(len(F), 0.5), label=np.repeat(np.arange(N), 4), precision=types.SimpleNamespace(floor=lambda: 1e-6))
    seg.regions = [_region(np.nonzero(seg.label == r)[0]) for r in range(N)]
    return seg


def _region(T):
    return types.SimpleNamespace(prim=object(), faces=T, kind="freeform")


def _look(monkeypatch, on, sent, breaks, worse=()):
    """The second look at the faces ``sent``. breaks: {a face fitted again: the faces its refit makes fail}. worse: those whose refit is farther off.
    Returns the faces that ended fitted again, how often the shell was built, and what is said of the others."""
    seg, before, builds = _row(), types.SimpleNamespace(region_faces={}), []

    def refit(labels, regions, rs):
        labels, regions = labels.copy(), list(regions)
        for r in sorted(rs):
            T = np.nonzero(labels == r)[0]
            labels[T[2:]] = len(regions)
            regions[r] = _region(T[:2])
            regions.append(_region(T[2:]))
        return labels, regions

    def build(labels, regions):
        again = {r for r in range(N) if (labels == r).sum() == 2}
        builds.append(again)
        return labels, regions, types.SimpleNamespace(region_faces={}, again=again), None, {b for r in again for b in breaks.get(r, ())}

    monkeypatch.setattr(cad, "_LOOK_BESIDE", on)
    monkeypatch.setattr(lookpredict, "ON", False)
    monkeypatch.setattr(cad, "_look_witnesses", lambda *a: ({r: 0.5 for r in sent}, set()))
    monkeypatch.setattr(cad, "_look_measure", lambda s, a, lab, T, *rest: 1.0 if a is before else 2.0 if int(seg.label[T[0]]) in worse else 0.1)
    monkeypatch.setattr(cad, "_inaccurate_regions", lambda *a, **k: (cad._NEAR_WIT.clear(), [])[1])
    report = types.SimpleNamespace(log=lambda *a: None, note=lambda *a: None, warn=lambda *a: None)
    lab, regs, asm, _, bad = cad._second_look(seg, seg.label.copy(), seg.regions, before, None, set(), 0.01, build, report, None, refit)
    return getattr(asm, "again", set()), len(builds), {q["region"]: q["why"] for q in cad._LOOK_LAST if not q["kept"]}


@pytest.mark.parametrize("on, kept", [(False, set()), (True, {5})])
def test_a_failed_neighbour_costs_only_the_refit_beside_it(monkeypatch, on, kept):
    again, builds, why = _look(monkeypatch, on, sent=(1, 5), breaks={1: (2,)})
    assert again == kept and builds == (2 if on else 1)
    assert "beside it" in why[1] if on else "another face" in why[1] and "another face" in why[5]


def test_a_failure_with_no_refit_beside_it_still_loses_all(monkeypatch):
    again, builds, why = _look(monkeypatch, True, sent=(0, 1), breaks={0: (4,)})
    assert again == set() and builds == 1 and set(why) == {0, 1}


def test_two_failures_need_a_refit_beside_each(monkeypatch):
    assert _look(monkeypatch, True, sent=(1, 5), breaks={1: (2, 3)})[0] == set()             # (3 touches neither)
    assert _look(monkeypatch, True, sent=(0, 2, 5), breaks={0: (1,), 2: (3,)})[0] == {5}


def test_a_refit_that_lost_by_itself_takes_the_blame_too(monkeypatch):
    again, builds, why = _look(monkeypatch, True, sent=(1, 5), breaks={1: (2,)}, worse=(1,))
    assert again == {5} and builds == 2 and "rule A" in why[1]


def test_what_breaks_only_in_the_second_build_loses_all(monkeypatch):
    calls = []

    class Second(dict):
        def get(self, r, d=()):
            calls.append(r)
            return (2,) if r == 1 else (6,) if len(calls) > 2 else ()
    again, builds, _ = _look(monkeypatch, True, sent=(1, 5), breaks=Second())
    assert again == set() and builds == 2


def test_nothing_broken_is_as_before(monkeypatch):
    for on in (False, True):
        assert _look(monkeypatch, on, sent=(1, 5), breaks={})[:2] == ({1, 5}, 1)
        assert _look(monkeypatch, on, sent=(1, 5), breaks={}, worse=(1,))[:2] == ({5}, 2)
