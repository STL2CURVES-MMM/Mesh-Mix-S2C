"""precision.holds_on_interior: a surface holds on its interior corners, by
their worst, on at least two per parameter; the claim rule's switch is off unless set and never on a remeshed reading."""
import os

import numpy as np

import mms2c  # noqa: F401  (tools import mms2c first)
from mms2c import carts  # noqa: F401  (registers the instruments)
from mms2c import route
from mmm import precision as P


def _tube(n_around=16, n_along=6, r=2.0, h=5.0):
    """A cylinder of radius r round z as a triangle strip: corners on the surface, rows along z."""
    a = np.linspace(0, 2 * np.pi, n_around, endpoint=False)
    z = np.linspace(0, h, n_along)
    V = np.array([(r * np.cos(t), r * np.sin(t), zz) for zz in z for t in a])
    F = []
    for i in range(n_along - 1):
        for j in range(n_around):
            p, q = i * n_around + j, i * n_around + (j + 1) % n_around
            F += [(p, q, q + n_around), (p, q + n_around, p + n_around)]
    return V, np.array(F)


def _dist(r):
    return lambda P_: np.hypot(P_[:, 0], P_[:, 1]) - r


def test_holds_on_interior_corners():
    V, F = _tube()
    lab = np.zeros(len(F), dtype=np.int64)
    lab[: 2 * 16] = 1                       # (the first row is another region: its corners are border or not ours)
    faces = np.nonzero(lab == 0)[0]
    around = P.corner_regions(F, lab)
    ok, n, worst = P.holds_on_interior(_dist(2.0), "cylinder", V, F, faces, 0, around, 1e-9)
    assert ok and n == 4 * 16 and worst < 1e-12       # (the open end counts, all its triangles ours)


def test_one_interior_corner_off_fails():
    V, F = _tube()
    lab = np.zeros(len(F), dtype=np.int64)
    V = V.copy()
    V[2 * 16 + 3, 0] += 1e-6                # (an interior corner off the surface by 1e-6)
    ok, n, worst = P.holds_on_interior(_dist(2.0), "cylinder", V, F, np.arange(len(F)), 0, P.corner_regions(F, lab), 1e-7)
    assert not ok and worst > 1e-7


def test_border_corners_are_not_judged():
    V, F = _tube()
    lab = np.zeros(len(F), dtype=np.int64)
    lab[: 2 * 16] = 1
    V = V.copy()
    V[16 + 5, 0] += 1e-3                    # (a corner shared with region 1: a border corner, not judged)
    ok, _, _ = P.holds_on_interior(_dist(2.0), "cylinder", V, F, np.nonzero(lab == 0)[0], 0, P.corner_regions(F, lab), 1e-9)
    assert ok


def test_too_few_corners_do_not_hold():
    V, F = _tube(n_around=3, n_along=3)     # (9 corners, all interior, under the 10 a cylinder needs)
    lab = np.zeros(len(F), dtype=np.int64)
    ok, n, _ = P.holds_on_interior(_dist(2.0), "cylinder", V, F, np.arange(len(F)), 0, P.corner_regions(F, lab), 1e-9)
    assert n == 9 and not ok


def test_unknown_kind_never_holds():
    V, F = _tube()
    lab = np.zeros(len(F), dtype=np.int64)
    ok, _, _ = P.holds_on_interior(_dist(2.0), "freeform", V, F, np.arange(len(F)), 0, P.corner_regions(F, lab), 1.0)
    assert not ok


def test_switch_off_by_default_and_needs_not_remeshed(monkeypatch):
    monkeypatch.delenv("DESIGN_CLAIM_INTERIOR", raising=False)
    assert not route.Tray(route.Case("file", "x"), route.REGISTRY).has("claim_interior")
    monkeypatch.setenv("DESIGN_CLAIM_INTERIOR", "1")
    assert route.Tray(route.Case("file", "x"), route.REGISTRY).has("claim_interior")
    ins = route.REGISTRY.instruments["claim_interior"]
    assert ins.switch == "DESIGN_CLAIM_INTERIOR" and ins.state == "trial"
    assert os.environ["DESIGN_CLAIM_INTERIOR"] == "1"
