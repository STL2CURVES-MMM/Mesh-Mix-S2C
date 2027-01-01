"""A freeform piece of ours that lies on the surface beside it joins it before the segmentation, not after a whole one
(2026-12-26; merged._seeded_segmenter with DESIGN_LOOSE_FIRST=1). The part is made here; no mesh is stored."""
import numpy as np
import pytest

m3 = pytest.importorskip("manifold3d")

from mms2c import merged  # noqa: E402
from mmm import fitting, meshio  # noqa: E402

R, X, TOL = 6.0, 10.0, 0.02


class _Log:
    def __init__(self):
        self.logs = []

    def log(self, m):
        self.logs.append(m)

    def __getattr__(self, name):
        return lambda *a, **k: None


def _plate():
    p = m3.Manifold.cube([60.0, 40.0, 8.0], True) - m3.Manifold.cylinder(20.0, R, R, 64, True).translate([X, 0.0, 0.0])
    mm = p.to_mesh()
    return meshio.Shell(np.asarray(mm.vert_properties, dtype=float)[:, :3], np.asarray(mm.tri_verts, dtype=np.int64))


def _seeds(shell, off):
    """The hole's wall in two pieces, as our feature finding leaves it when it didn't reach the end: two thirds a cylinder,
    the rest a piece that stands for a freeform one (.free). off: how far the cylinder's radius is from the wall's."""
    c = shell.V[shell.F].mean(1)
    n = np.cross(shell.V[shell.F[:, 1]] - shell.V[shell.F[:, 0]], shell.V[shell.F[:, 2]] - shell.V[shell.F[:, 0]])
    wall = np.nonzero((np.abs(n[:, 2]) < 1e-9 * np.linalg.norm(n, axis=1)) & (np.hypot(c[:, 0] - X, c[:, 1]) < R + 0.1))[0]
    turn = np.abs(np.degrees(np.arctan2(c[wall, 1], c[wall, 0] - X)))
    out = []
    for r, faces in ((R + off, wall[turn <= 120]), (R, wall[turn > 120])):
        prim = fitting.Cylinder(np.array([X, 0.0, 0.0]), np.array([0.0, 0.0, 1.0]), r)
        prim.locked = True
        out.append((prim, faces))
    out[1][0].free = True
    return out


def _run(monkeypatch, on, off=0.0):
    """The regions, and for each pass the seeds it was given and whether it was finished (an ended one leaves the flats)."""
    monkeypatch.setenv("DESIGN_TIERS", "1")
    monkeypatch.setattr(merged, "_freeform", lambda surf: getattr(surf, "free", False))
    monkeypatch.setattr(merged, "LOOSE_FIRST", on)
    passes, real = [], merged._segment

    def segment(shell, seeds, *a, **k):
        seg = real(shell, seeds, *a, **k)
        passes.append((len(seeds), bool((seg.label >= 0).all())))
        return seg
    monkeypatch.setattr(merged, "_segment", segment)
    shell, log = _plate(), _Log()
    seg = merged._seeded_segmenter(shell, _seeds(shell, off), TOL, 0.5, log)
    monkeypatch.undo()
    regions = sorted((r.kind, tuple(sorted(np.asarray(r.faces).tolist()))) for r in seg.regions)
    return regions, passes, [m for m in log.logs if "beside them, so they join it" in m]


def test_a_piece_on_the_surface_beside_it_joins_before_the_pass(monkeypatch):
    today, passes, said = _run(monkeypatch, False)
    assert passes == [(2, True), (1, True)] and len(said) == 1
    first, passes, said_first = _run(monkeypatch, True)
    assert passes == [(2, False), (1, True)] and said_first == said
    assert first == today and sum(kind == "cylinder" for kind, _ in first) == 1


def test_a_part_without_such_a_piece_is_segmented_once_as_before(monkeypatch):
    """The cylinder stands 0.2 off the wall, so the piece doesn't lie on it."""
    today, passes, said = _run(monkeypatch, False, off=0.2)
    assert passes[0] == (2, True) and not said
    first, passes_first, said = _run(monkeypatch, True, off=0.2)
    assert passes_first == passes and not said and first == today
