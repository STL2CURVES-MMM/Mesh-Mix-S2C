"""DESIGN_FLATNET (2026-12-03), the "is it simply flat" net: a curved surface about to take facets whose corners one
plane holds at the file's precision is refused and noted; a real curve whose corners reject the plane is kept with no
note; the same at x0.1, x1 and x25.4. The shapes are made here; no mesh is stored."""
import json
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from mms2c import features as F  # noqa: E402


@pytest.fixture
def net(monkeypatch, tmp_path):
    path = tmp_path / "flatnet.jsonl"
    monkeypatch.setattr(F, "FLATNET", True)
    monkeypatch.setenv(F.FLATNET_FILE, str(path))
    return path


def _patch(scale, sag_r=None):
    """A 4 x 4 grid of corners over 8 x 2 (x, y) in pieces of two triangles each (each cell its own facet), flat at z = 0, or
    on a cylinder of radius sag_r along x (z = sag_r - sqrt(sag_r^2 - y^2)); plus a flat plate far away so the file's
    precision can be measured. 32-bit corners, scaled."""
    xs, ys = np.linspace(0, 8, 4) + 0.37, np.linspace(-1, 1, 4)
    X, Y = np.meshgrid(xs, ys)
    Z = np.zeros_like(Y) if sag_r is None else sag_r - np.sqrt(sag_r ** 2 - Y ** 2)
    P = np.c_[X.ravel(), Y.ravel(), Z.ravel()]
    T, lab = [], []
    for r in range(3):
        for c in range(3):
            a, b, d, e = r * 4 + c, r * 4 + c + 1, (r + 1) * 4 + c, (r + 1) * 4 + c + 1
            T += [[a, b, e], [a, e, d]]
            lab += [len(lab) // 2] * 2
    g = np.linspace(0, 9, 4)
    GX, GY = np.meshgrid(g, g)
    Q = np.c_[GX.ravel() * 1.0371 + 40.123, GY.ravel() * 0.9913 + 0.3457, np.full(16, 3.2718)]
    for r in range(3):
        for c in range(3):
            a, b, d, e = 16 + r * 4 + c, 16 + r * 4 + c + 1, 16 + (r + 1) * 4 + c, 16 + (r + 1) * 4 + c + 1
            T += [[a, b, e], [a, e, d]]
            lab += [9, 9]
    P = (np.r_[P, Q] * scale).astype(np.float32).astype(float)
    return F.Mesh(P, np.array(T), np.array(lab)), list(range(9))


@pytest.mark.parametrize("scale", [0.1, 1.0, 25.4])
def test_a_huge_cylinder_over_a_flat_patch_in_pieces_is_refused_and_noted(net, scale):
    mesh, fids = _patch(scale)
    R = 9000.0 * scale
    model = F.Revolved(np.array([0.0, 0.0, R]), np.array([1.0, 0.0, 0.0]), line=(R, 0))
    assert F._flat_net(mesh, model, fids, "test")
    rows = [json.loads(x) for x in open(net)]
    assert len(rows) == 1 and rows[0]["refused"] and rows[0]["kind"] == "cylinder" and rows[0]["facets"] == 9
    from types import SimpleNamespace
    kept = F.flat_net_filter(mesh, [SimpleNamespace(kind="revolve", model=model, facets=np.array(fids))], "test")
    assert kept == [] and len([json.loads(x) for x in open(net)]) == 2


@pytest.mark.parametrize("scale", [0.1, 1.0, 25.4])
def test_a_real_shallow_curve_is_kept_and_makes_no_note(net, scale):
    mesh, fids = _patch(scale, sag_r=20.0 * scale)
    model = F.Revolved(np.array([0.0, 0.0, 20.0 * scale]), np.array([1.0, 0.0, 0.0]), line=(20.0 * scale, 0))
    assert not F._flat_net(mesh, model, fids, "test")
    from types import SimpleNamespace
    f = SimpleNamespace(kind="revolve", model=model, facets=np.array(fids))
    assert F.flat_net_filter(mesh, [f], "test") == [f]
    assert not net.exists() or not open(net).read()
