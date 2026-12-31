"""DESIGN_RADIUS_REFUTED (2026-12-28): a cylinder is not brought to a round or shared radius that its own
corners refute; where they can't tell, that radius wins as before. The shapes are made here, with known answers."""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
m3 = pytest.importorskip("manifold3d")

from mms2c import merged  # noqa: E402
from mmm import cad, fitting, meshio, planar  # noqa: E402
from mmm.pipeline import auto_tolerance  # noqa: E402

AT = [(12.0 * i - 30.0, 7.0 * j - 10.0) for i in range(3) for j in range(2)]      # where the six holes stand


def _plate(radius, sides=48, times=1.0, decimals=None):
    """A plate 90 across with six holes of one radius; float32, as a file has it. times: the whole plate enlarged;
    decimals: its corners written to so many."""
    s = m3.Manifold.cube([80.0, 40.0, 5.0], True)
    for x, y in AT:
        s = s - m3.Manifold.cylinder(20.0, radius, radius, sides, True).translate([x, y, 0.0])
    m = s.to_mesh()
    V = np.asarray(m.vert_properties, dtype=float)[:, :3] * times
    V = (V if decimals is None else np.round(V, decimals)).astype(np.float32).astype(float)
    return meshio.Shell(V, np.asarray(m.tri_verts, dtype=np.int64))


def _segmenter(radius, readings, sides=48, times=1.0, decimals=None):
    """The plate's Segmenter, its regions the six holes, each a cylinder of the radius read there."""
    sh = _plate(radius, sides, times, decimals)
    tol = auto_tolerance(float(np.linalg.norm(sh.V.max(0) - sh.V.min(0))), "cad", 0.8)
    s = cad.Segmenter(sh.V, sh.F, sh.topo, tol)
    s.sf_lab, _ = planar.planar_regions(sh.V, sh.F, sh.topo, s.fn, s.fa, max(min(tol * 0.05, 2e-6 * s.ext), 1e-9))
    s._stated_accuracy(s.sf_lab)
    cen = s.V[s.F].mean(1)
    side = np.abs(s.fn[:, 2]) < 0.5
    s.regions, s.label = [], np.full(len(s.F), -1, dtype=np.int64)
    for (x, y), r in zip(AT, readings):
        f = np.nonzero(side & (np.hypot(cen[:, 0] - x * times, cen[:, 1] - y * times) < 1.1 * radius * times))[0]
        c = fitting.Cylinder(np.array([x * times, y * times, 0.0]), np.array([0.0, 0.0, 1.0]), r)
        s.label[f] = len(s.regions)
        s.regions.append(cad.Region(c, f, s.sense_of(c, f)))
    assert all(len(r.faces) == 2 * sides for r in s.regions)
    return s


def _radii(s):
    return [round(float(r.prim.r), 6) for r in s.regions]


def _off(s):
    """The farthest a hole's own corner stands from its cylinder."""
    return max(float(r.prim.distance(s.V[np.unique(s.F[r.faces])]).max()) for r in s.regions)


def test_a_radius_the_corners_state_is_kept(monkeypatch):
    """ABC 00004381: drawn with 0.256, saved with 0.25. Without the switch the round value wins (the fault itself)."""
    s = _segmenter(0.256, [0.256] * 6)
    monkeypatch.setattr(merged, "RADIUS_REFUTED", False)
    merged._motifs(s)
    assert _radii(s) == [0.25] * 6 and _off(s) > 20 * s._turned_limit()
    s = _segmenter(0.256, [0.256] * 6)
    monkeypatch.setattr(merged, "RADIUS_REFUTED", True)
    assert merged._motifs(s) == 0
    assert _radii(s) == [0.256] * 6 and _off(s) <= s._turned_limit()


@pytest.mark.parametrize("on", [False, True])
def test_copies_read_loosely_still_get_the_size_they_share(monkeypatch, on):
    """What the step is for (x-end-idler: drawn at 3.0, read from 2.95 to 3.04): none of these readings holds its corners."""
    s = _segmenter(3.0, [2.97, 2.99, 2.995, 3.005, 3.01, 3.02])
    monkeypatch.setattr(merged, "RADIUS_REFUTED", on)
    assert merged._motifs(s) == 6
    assert _radii(s) == [3.0] * 6 and _off(s) <= s._turned_limit()


def test_readings_within_the_files_rounding_still_become_one(monkeypatch):
    """Each reading holds its corners, and so does the one they share: copies come out alike, as before."""
    s = _segmenter(2.013, [2.013 + d for d in (-6e-6, -4e-6, -1e-6, 1e-6, 4e-6, 6e-6)])
    lim = s._turned_limit()
    assert len(set(_radii(s))) > 1 and _off(s) <= lim
    monkeypatch.setattr(merged, "RADIUS_REFUTED", True)
    assert merged._motifs(s) == 6
    assert len(set(_radii(s))) == 1 and _off(s) <= lim


@pytest.mark.parametrize("on,sixth", [(False, 2.9875), (True, 3.0)])
def test_loose_copies_do_not_pull_a_stated_one(monkeypatch, on, sixth):
    """Five copies read loosely have a middle radius of 2.9875; the sixth hole, read as it was drawn, went there with them."""
    s = _segmenter(3.0, [2.97, 2.98, 2.985, 2.99, 2.995, 3.0])
    monkeypatch.setattr(merged, "RADIUS_REFUTED", on)
    merged._motifs(s)
    assert _radii(s) == [2.9875] * 5 + [sixth]


def test_a_radius_drawn_round_stays_round_and_its_enlarged_copy_says_what_the_file_says(monkeypatch):
    """The same plate drawn at 0.25, read a hair off, and enlarged 1.024 times (the research's Onshape meshes): 0.25 in the
    one file, 0.256 in the other."""
    monkeypatch.setattr(merged, "RADIUS_REFUTED", True)
    s = _segmenter(0.25, [0.25 + d for d in (-3e-6, -2e-6, -1e-6, 1e-6, 2e-6, 3e-6)])
    merged._motifs(s)
    assert _radii(s) == [0.25] * 6
    s = _segmenter(0.25, [0.256] * 6, times=1.024)
    merged._motifs(s)
    assert _radii(s) == [0.256] * 6


@pytest.mark.parametrize("on", [False, True])
def test_a_file_with_three_decimals_refutes_nothing(monkeypatch, on):
    """Holes of 0.5 in a file written to 0.001: each hole's corners read as another radius by a few ten-thousandths, and copies read loosely stand beside
    them. What the file can't tell stays as before: all come out at 0.5."""
    s = _segmenter(0.5, [0.4994, 0.5005, 0.5002, 0.4998, 0.508, 0.493], decimals=3)
    assert max(float(r.prim.distance(s.V[np.unique(s.F[r.faces])]).max()) for r in s.regions[:4]) <= s._turned_limit()     # (each of the four holds its own corners)
    assert s._turned_limit() > 0.002
    monkeypatch.setattr(merged, "RADIUS_REFUTED", on)
    merged._motifs(s)
    assert _radii(s) == [0.5] * 6


def _refuses(own, new, places, far=0.0):
    """What the rule says of a hole of radius 2.0 whose corners stand in so many places, at the radii own and new and with
    a limit of 0.001; far: how much farther out every second place stands."""
    t = np.linspace(0, 2 * np.pi, places, endpoint=False)
    r = 2.0 + far * (np.arange(places) % 2)
    ring = np.c_[r * np.cos(t), r * np.sin(t)]
    P = np.r_[np.c_[ring, np.zeros(places)], np.c_[ring, np.ones(places)]]
    a, d = np.zeros(3), np.array([0.0, 0.0, 1.0])
    return merged._refuted(fitting.Cylinder(a, d, own), fitting.Cylinder(a, d, new), P, 0.001)


def test_what_refutes_a_radius():
    assert _refuses(2.0, 2.003, 12)                             # three limits off, and its own dead on
    assert not _refuses(2.0, 2.0009, 12)                        # within the limit
    assert not _refuses(2.0 + 0.00093, 2.0 - 0.00101, 12)       # test part 42's 0.6: 1.01 limits against 0.93
    assert not _refuses(2.0, 2.0016, 12, far=0.0009)            # 1.6 limits against 0.9: no clear word
    assert not _refuses(2.0012, 2.01, 12)                       # its own radius misses its corners: it states nothing
    assert _refuses(2.0, 2.003, 6)
    assert not _refuses(2.0, 2.003, 5)                          # five places, two rims each: too few to refute anything


def test_off_by_default():
    assert os.environ.get("DESIGN_RADIUS_REFUTED") == "1" or not merged.RADIUS_REFUTED
