"""DESIGN_SKETCH_FLAT_HELD (2026-12-27): a big flat the file states exactly is never open to the sketch
step, however long and thin; a flat that is a strip of a curve still is. The shapes are made here, with known answers."""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
m3 = pytest.importorskip("manifold3d")

from mmm import cad, meshio, planar  # noqa: E402
from mmm.pipeline import auto_tolerance  # noqa: E402

LONG, HIGH = 60.0, 40.0


def _outline(chords):
    """Anticlockwise: a flat bottom 12 wide (z 0), and over it a round of radius 20 drawn in that many chords."""
    a = np.linspace(np.arcsin(6.0 / 20.0) - np.pi / 2, 1.5 * np.pi - np.arcsin(6.0 / 20.0), chords + 1)
    return np.c_[20.0 * np.cos(a), 20.0 * np.sin(a) + 20.0 * np.cos(np.arcsin(6.0 / 20.0))]


def _bar(chords, notched=True, slant=False):
    """The outline pushed LONG far, its bottom crossed by small pockets (corners all over it); float32, as a file has it."""
    s = m3.Manifold.extrude(m3.CrossSection([_outline(chords).tolist()]), LONG)
    if notched:
        for k in range(5):
            s = s - m3.Manifold.cube([1.0 + 0.3 * k, 2.0, 3.0]).translate([-4.0 + 1.4 * k, -1.0, 6.0 + 10.0 * k])
    if slant:
        s = s.trim_by_plane([0.35, 0.2, -1.0], -LONG + 8.0)
    m = s.to_mesh()
    V = np.asarray(m.vert_properties, dtype=np.float32)[:, :3].astype(float)
    return meshio.Shell(V, np.asarray(m.tri_verts, dtype=np.int64))


def _segmenter(sh):
    tol = auto_tolerance(float(np.linalg.norm(sh.V.max(0) - sh.V.min(0))), "cad", 0.8)
    s = cad.Segmenter(sh.V, sh.F, sh.topo, tol)
    fine = max(min(tol * 0.05, 2e-6 * s.ext), 1e-9)
    s.sf_lab, _ = planar.planar_regions(sh.V, sh.F, sh.topo, s.fn, s.fa, fine)
    s._stated_accuracy(s.sf_lab)
    return s


def _groups(s):
    """Its strip-like flats of two triangles and more: (triangles, whether it is the bottom)."""
    for g in np.unique(s.sf_lab):
        f = np.nonzero(s.sf_lab == g)[0]
        if len(f) >= 2 and s._strip_like(f):
            yield f, bool(np.abs(s.V[s.F[f]][:, :, 1]).max() < 1e-4 and abs(s.fn[f[0]][1]) > 0.99)


@pytest.mark.parametrize("chords", [24, 90])
def test_the_flat_is_held_and_every_strip_of_the_round_is_open(chords):
    s = _segmenter(_bar(chords))
    seen = {True: 0, False: 0}
    for f, bottom in _groups(s):
        own = s._stated_flat(f)
        seen[bottom] += 1
        assert len(own) == (len(f) if bottom else 0)
    assert seen[True] == 1 and seen[False] >= chords // 2


@pytest.mark.parametrize("chords", [24, 90])
def test_strips_cut_off_at_a_slant_are_open(chords):
    """Their corners stand at three and four places, as a flat's do: what tells them is how little they would sag."""
    s = _segmenter(_bar(chords, slant=True))
    many = 0
    for f, bottom in _groups(s):
        if bottom:
            continue
        P = s.V[np.unique(s.F[f])]
        many += len(np.unique(np.round(P[:, 2], 3))) >= 3
        assert not len(s._stated_flat(f))
    assert many >= chords // 4, "no slanted strip: the test showed nothing"


@pytest.mark.parametrize("chords", [24, 90])
def test_a_curves_last_chord_is_open(chords):
    """The round cut off by a flat side: its last strips have the round on one side and a sharp corner on the other, and
    holes through them put corners all over them."""
    s = m3.Manifold.extrude(m3.CrossSection([_outline(chords).tolist()]), LONG)
    a = _outline(chords)
    k = int(np.argmax(a[:, 0]))      # (the point farthest out: the cut runs through it, up along the round's side)
    s = s.trim_by_plane([-1.0, 0.0, 0.0], -float(a[k + 2, 0]))
    mid = 0.5 * (a[k + 2] + a[k + 3])
    for z in (12.0, 25.0, 41.0):
        s = s - m3.Manifold.cube([4.0, 0.3, 3.0], True).translate([float(mid[0]), float(mid[1]), z])
    m = s.to_mesh()
    seg = _segmenter(meshio.Shell(np.asarray(m.vert_properties, dtype=np.float32)[:, :3].astype(float), np.asarray(m.tri_verts, dtype=np.int64)))
    last = 0
    for f, bottom in _groups(seg):
        n = seg.fn[f[0]]
        if bottom or abs(n[0]) > 0.9999 or abs(n[2]) > 0.5 or float(seg.fa[f].sum()) < 0.5 * LONG * 20.0 * 2.0 * np.pi / chords * 0.5:
            continue
        P = seg.V[np.unique(seg.F[f])]
        last += len(P) > 8
        assert not len(seg._stated_flat(f))
    assert last, "no strip with holes: the test showed nothing"


def test_only_what_is_exactly_flat_is_held():
    """A corner of the flat moved by ten of the file's steps, too little to leave the flat group: its triangles are not held."""
    sh = _bar(90)
    s = _segmenter(sh)
    f = next(f for f, bottom in _groups(s) if bottom)
    big = f[np.argmax(s.fa[f])]
    v = next(v for v in np.unique(sh.F[f]) if v not in sh.F[big])
    s.V = s.V.copy()
    s.V[v, 1] += 10.0 * max(s.precision.floor(), float(np.spacing(np.float32(np.abs(s.V).max()))))
    own = s._stated_flat(f)
    assert 0 < len(own) < len(f) and not (sh.F[own] == v).any()


def test_a_mesh_without_a_curve_holds_nothing():
    s = _segmenter(_bar(90))
    f = next(f for f, bottom in _groups(s) if bottom)
    s.deflection_hi = 0.0
    assert not len(s._stated_flat(f))


@pytest.mark.parametrize("on", [False, True])
def test_the_step_is_told(on, monkeypatch):
    """Through the sketch step itself: with the switch the flat's triangles are held and it says so; without, neither."""
    monkeypatch.setenv("DESIGN_TIERS", "1")
    monkeypatch.setenv("DESIGN_SKETCH", "1")
    monkeypatch.setattr(cad, "_SKETCH_FLAT_HELD", on)
    monkeypatch.setattr(cad, "_SKETCH_KEEP", {})
    s = _segmenter(_bar(90))
    said = []

    class Say(type(s.report)):
        def log(self, m, *a, **k):
            said.append(str(m))
    s.report = Say()
    s.run()
    assert any("long flat face(s) alone" in m for m in said) == on
