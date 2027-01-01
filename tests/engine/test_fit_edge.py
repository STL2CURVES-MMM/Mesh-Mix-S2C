"""DESIGN_FIT_EDGE: the freeform and pipe fits' limit in proportion to the fitted region's own facet edge.
Off, the limit is today's FIT_DEV exactly; on, it is today's times the region's median edge over EDGE0, so a copy at any
scale gets the limit in its own units, and the file's own limit is a floor."""
import importlib

import numpy as np
import pytest

from mms2c import fitedge


class _Mesh:
    def __init__(self, pts, tris, E=0.0):
        self.pts, self.tris = np.asarray(pts, float), np.asarray(tris, np.int64)
        self._fit_edge_E = E          # (4 floors or the flats' scatter, as limit_e_or_scatter keeps it)


def strip(edge, n=10):
    """a flat strip of 2 n right triangles, legs of the given length"""
    pts = [(i * edge, j * edge, 0.0) for i in range(n + 1) for j in range(2)]
    tris = [(2 * i, 2 * i + 2, 2 * i + 1) for i in range(n)] + [(2 * i + 1, 2 * i + 2, 2 * i + 3) for i in range(n)]
    return pts, tris


def test_off_the_limit_is_todays(monkeypatch):
    monkeypatch.setattr(fitedge, "SWITCH", False)
    pts, tris = strip(1.7)
    assert fitedge.limit(_Mesh(pts, tris), np.asarray(tris), 0.01) == 0.01


def test_on_the_limit_is_todays_at_edge0(monkeypatch):
    monkeypatch.setattr(fitedge, "SWITCH", True)
    pts, tris = strip(fitedge.EDGE0)
    assert fitedge.limit(_Mesh(pts, tris), np.asarray(tris), 0.01) == pytest.approx(0.01, rel=1e-12)


@pytest.mark.parametrize("k", [0.5, 2.0, 1 / 1000, 1024.0])
def test_on_a_copy_gets_the_limit_in_its_own_units(monkeypatch, k):
    monkeypatch.setattr(fitedge, "SWITCH", True)
    pts, tris = strip(0.3)
    full = fitedge.limit(_Mesh(pts, tris), np.asarray(tris), 0.01)
    scaled = fitedge.limit(_Mesh(np.asarray(pts) * k, tris), np.asarray(tris), 0.01)
    assert scaled == pytest.approx(full * k, rel=1e-12)


def test_on_only_the_fitted_regions_facets_count(monkeypatch):
    # (a fine region beside coarse ones: the limit is the fine region's)
    monkeypatch.setattr(fitedge, "SWITCH", True)
    pts, tris = strip(0.2)
    coarse_pts, coarse_tris = strip(5.0)
    off = len(pts)
    allp = np.r_[np.asarray(pts), np.asarray(coarse_pts) + [0, 100, 0]]
    allt = np.r_[np.asarray(tris), np.asarray(coarse_tris) + off]
    lim = fitedge.limit(_Mesh(allp, allt), np.asarray(tris), 0.01)
    assert lim == pytest.approx(0.01 * 0.2 / fitedge.EDGE0, rel=1e-12)


def test_on_the_files_own_limit_is_a_floor(monkeypatch):
    monkeypatch.setattr(fitedge, "SWITCH", True)
    pts, tris = strip(0.01)
    assert fitedge.limit(_Mesh(pts, tris, E=0.003), np.asarray(tris), 0.01) == 0.003


# Level 2: the fits' own lengths in model units on the same yardstick.

@pytest.mark.parametrize("value,level", [("", 0), ("0", 0), ("1", 1), ("2", 2), ("3", 3), ("4", 0), ("yes", 0)])
def test_the_level_comes_from_the_environment(monkeypatch, value, level):
    import importlib
    monkeypatch.setenv("DESIGN_FIT_EDGE", value)
    try:
        importlib.reload(fitedge)
        assert (fitedge.LEVEL, fitedge.SWITCH, fitedge.LENGTHS) == (level, level >= 1, level >= 2)
    finally:
        monkeypatch.delenv("DESIGN_FIT_EDGE")
        importlib.reload(fitedge)


def test_below_level_2_the_lengths_are_todays(monkeypatch):
    monkeypatch.setattr(fitedge, "LENGTHS", False)
    pts, tris = strip(1.7)
    assert fitedge.lengths(_Mesh(pts, tris), np.asarray(tris)) == 1.0


@pytest.mark.parametrize("k", [0.5, 2.0, 1 / 1000])
def test_at_level_2_the_lengths_follow_the_regions_edge(monkeypatch, k):
    monkeypatch.setattr(fitedge, "LENGTHS", True)
    pts, tris = strip(0.3)
    assert fitedge.lengths(_Mesh(pts, tris), np.asarray(tris)) == pytest.approx(0.3 / fitedge.EDGE0, rel=1e-12)
    assert fitedge.lengths(_Mesh(np.asarray(pts) * k, tris), np.asarray(tris)) == pytest.approx(k * 0.3 / fitedge.EDGE0, rel=1e-12)


def _cylinder_patch(k, r=10.0, span=1.0, length=12.0, nu=14, nv=10):
    """a patch of a cylinder (radius r, span radians, length), every length times k: a features.Mesh and its facets"""
    from mms2c import features
    a = np.linspace(0.0, span, nu + 1)
    z = np.linspace(0.0, length, nv + 1)
    pts = np.array([(r * np.cos(t), r * np.sin(t), h) for h in z for t in a]) * k
    idx = lambda i, j: j * (nu + 1) + i
    tris = [(idx(i, j), idx(i + 1, j), idx(i + 1, j + 1)) for j in range(nv) for i in range(nu)]
    tris += [(idx(i, j), idx(i + 1, j + 1), idx(i, j + 1)) for j in range(nv) for i in range(nu)]
    m = features.Mesh(pts, np.asarray(tris, np.int64))
    return m, list(range(len(m.ftris)))


def test_at_level_2_a_freeform_fit_is_the_same_at_any_scale(monkeypatch):
    # (the replay's finding on ring_cut, in small: the same region at half and twice the size decides alike and its
    # deviation goes exactly as the size, once the limit and the fit's own lengths both follow the region's edge)
    from mms2c import freeform
    monkeypatch.setattr(fitedge, "SWITCH", True)
    monkeypatch.setattr(fitedge, "LENGTHS", True)
    got = {}
    for k in (0.5, 1.0, 2.0):
        m, facets = _cylinder_patch(k)
        m._fit_edge_E = 0.0
        model, dev = freeform.fit(m, facets)
        got[k] = dev
    assert got[1.0] is not None
    for k in (0.5, 2.0):
        assert got[k] is not None
        assert got[k] == pytest.approx(k * got[1.0], rel=1e-6, abs=1e-12)


# DESIGN_FIT_EDGE_SHARE: the limit's share of the region's edge as a parameter.

@pytest.mark.parametrize("value,share", [("", 0.025), ("0.005", 0.005), ("0.001", 0.001), ("0", 0.025), ("2", 0.025),
                                         ("x", 0.025)])
def test_the_share_comes_from_the_environment(monkeypatch, value, share):
    import importlib
    monkeypatch.setenv("DESIGN_FIT_EDGE_SHARE", value)
    try:
        importlib.reload(fitedge)
        assert fitedge.SHARE == pytest.approx(share, rel=1e-12)
    finally:
        monkeypatch.delenv("DESIGN_FIT_EDGE_SHARE")
        importlib.reload(fitedge)


def test_the_share_sets_the_limit_in_edges_at_the_default_accuracy(monkeypatch):
    monkeypatch.setattr(fitedge, "SWITCH", True)
    monkeypatch.setattr(fitedge, "SHARE", 0.005)
    pts, tris = strip(0.3)
    assert fitedge.limit(_Mesh(pts, tris), np.asarray(tris), 0.01) == pytest.approx(0.005 * 0.3, rel=1e-12)
    # (twice the accuracy's FIT_DEV, twice the limit)
    assert fitedge.limit(_Mesh(pts, tris), np.asarray(tris), 0.02) == pytest.approx(0.01 * 0.3, rel=1e-12)


def test_off_the_share_changes_nothing(monkeypatch):
    monkeypatch.setattr(fitedge, "SWITCH", False)
    monkeypatch.setattr(fitedge, "SHARE", 0.001)
    pts, tris = strip(0.3)
    assert fitedge.limit(_Mesh(pts, tris), np.asarray(tris), 0.01) == 0.01


# DESIGN_FIT_EDGE=3 (12-24 01:25): level 2 that may only tighten.
@pytest.fixture
def level3(monkeypatch):
    monkeypatch.setenv("DESIGN_FIT_EDGE", "3")
    importlib.reload(fitedge)
    yield fitedge
    monkeypatch.delenv("DESIGN_FIT_EDGE")
    importlib.reload(fitedge)


@pytest.mark.parametrize("edge, share", [(6.2, 1.0), (0.41, 1.0), (0.4, 1.0), (0.1, 0.25)])
def test_at_level_3_a_coarse_region_keeps_todays_and_a_fine_one_is_tightened(level3, edge, share):
    pts, tris = strip(edge)
    m, T = _Mesh(pts, tris), np.asarray(tris)
    e = level3.region_edge(m, T)
    want = min(1.0, e / level3.EDGE0)
    assert (want == 1.0) == (share == 1.0)
    assert level3.limit(m, T, 0.01) == pytest.approx(0.01 * want, rel=1e-12)
    assert level3.lengths(m, T) == pytest.approx(want, rel=1e-12)


def test_at_level_3_the_files_own_limit_does_not_loosen_past_todays(level3):
    pts, tris = strip(0.01)
    assert level3.limit(_Mesh(pts, tris, E=0.003), np.asarray(tris), 0.01) == 0.003      # (a floor, as at level 2)
    assert level3.limit(_Mesh(pts, tris, E=0.03), np.asarray(tris), 0.01) == 0.01        # (but today's is the ceiling)


@pytest.mark.parametrize("value, edge", [("1", 6.2), ("2", 6.2)])
def test_levels_1_and_2_still_loosen_on_a_coarse_region(monkeypatch, value, edge):
    monkeypatch.setenv("DESIGN_FIT_EDGE", value)
    importlib.reload(fitedge)
    try:
        pts, tris = strip(edge)
        assert fitedge.limit(_Mesh(pts, tris), np.asarray(tris), 0.01) > 0.15
    finally:
        monkeypatch.delenv("DESIGN_FIT_EDGE")
        importlib.reload(fitedge)
