"""One "never a scan" rule (fidelity.flats_rule_out_scan, the owner's: a mesh mostly of exactly flat facets is never a
scan), which the Segmenter and identify's reader both apply. The shapes are made here; no mesh is stored."""
import os
import sys
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
m3 = pytest.importorskip("manifold3d")

from mmm import fidelity, meshio  # noqa: E402


def _shell(man):
    mm = man.to_mesh()
    return meshio.Shell(np.asarray(mm.vert_properties, dtype=float)[:, :3], np.asarray(mm.tri_verts, dtype=np.int64))


def _rule(sh, tol=0.01):
    fn, fa = meshio.face_normals_areas(sh.V, sh.F)
    ext = float(np.linalg.norm(sh.V.max(0) - sh.V.min(0)))
    return fidelity.flats_rule_out_scan(sh.V, sh.F, sh.topo, fn, fa, tol, ext)


def test_flat_facets_rule_a_scan_out_and_curved_ones_do_not():
    assert _rule(_shell(m3.Manifold.cube((10, 10, 10)))) == (True, pytest.approx(1.0))
    # a 12-sided cylinder: each side a pair of triangles in one plane, so all of it is in flat facets
    assert _rule(_shell(m3.Manifold.cylinder(20, 10, 10, 12)))[0]
    ruled, share = _rule(_shell(m3.Manifold.sphere(10, 96)))
    assert not ruled and share < fidelity.SCAN_COPLANAR


def test_mesh_kind_applies_the_rule_only_where_it_was_measured():
    M = SimpleNamespace(noise=1.0, thin=0.0, deflection=0.0)
    assert fidelity.mesh_kind(M, 0.01) == "scan"           # (the engine's other callers: as before)
    M.flats_rule_out_scan = True
    assert fidelity.mesh_kind(M, 0.01) == "clean"
    M.deflection = 0.05
    assert fidelity.mesh_kind(M, 0.01) == "coarse"


def test_the_segmenter_and_the_reader_call_the_same_rule(monkeypatch):
    from mms2c.identify import cues
    from mmm import cad
    from mmm.report import NULL
    calls = []
    real = fidelity.flats_rule_out_scan
    monkeypatch.setattr(fidelity, "flats_rule_out_scan", lambda *a: calls.append(a) or real(*a))
    monkeypatch.setattr(fidelity, "scan_signs", lambda M, tol: True)
    sh = _shell(m3.Manifold.cube((10, 10, 10)))
    assert cues.mesh(sh.V, sh.F)["kind"] != "scan" and len(calls) == 1
    monkeypatch.setattr(fidelity, "mesh_noise", lambda V, F: 1.0)     # (the Segmenter's own first test fires)
    seg = cad.Segmenter(sh.V, sh.F, sh.topo, 0.01, NULL)
    assert not seg.scan and len(calls) == 2


def test_the_engines_other_kinds_apply_the_rule_only_with_the_switch(monkeypatch):
    """DESIGN_SCAN_FLATS (standing on; code default off): the front's, the judge's and screws' mesh kind (fidelity.kind_of) apply the
    rule where the scan signs fire; without it, mesh_kind as it was. The cached Surface is left unchanged."""
    sh = _shell(m3.Manifold.cube((10, 10, 10)))
    M = SimpleNamespace(noise=1.0, thin=0.0, deflection=0.0)
    monkeypatch.setattr(fidelity, "SCAN_FLATS", False)
    assert fidelity.kind_of(M, 0.01, sh.V, sh.F) == "scan"
    monkeypatch.setattr(fidelity, "SCAN_FLATS", True)
    assert fidelity.kind_of(M, 0.01, sh.V, sh.F) == "clean" and not hasattr(M, "flats_rule_out_scan")
    ball = _shell(m3.Manifold.sphere(10, 96))
    assert fidelity.kind_of(M, 0.01, ball.V, ball.F) == "scan"
