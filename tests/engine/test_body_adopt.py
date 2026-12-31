"""(2026-12-23): each body's stages after the analysis (snap, the flat net, the blends) run
with its own corner tolerance (features._mesh_tol) and tools (FRONT_TOL, SOURCE_CHECK, PIPE_SIMPLE), never the last body's.

convert._prepare_rest analyses every body first; each analysis writes its tolerance and its tray's answers into the module
(features.analyze, _ask_tools). The workers put back their body's (_adopt_tools, from mesh.tools); until 12-23 the main process
did not, so every body's snap and blends ran with the last analysed body's. Every body's are equal today (no file changed), so
here two bodies are made to disagree: the analysis is replaced by one that leaves each body's own values in the module, as the
real one does, and snap and the blends only record what they find there."""
from types import SimpleNamespace

import numpy as np
import pytest

from mms2c import convert, features

FLAGS = ("FRONT_TOL", "SOURCE_CHECK", "PIPE_SIMPLE")
TOOLS = [dict(FRONT_TOL=False, SOURCE_CHECK=True, PIPE_SIMPLE=False), dict(FRONT_TOL=True, SOURCE_CHECK=False, PIPE_SIMPLE=True)]
TOLS = [1e-3, 3.5e-5]


@pytest.fixture
def kept():
    """The module's values as they were, put back after the test."""
    was = {k: getattr(features, k) for k in FLAGS + ("_mesh_tol",)}
    yield
    for k, v in was.items():
        setattr(features, k, v)


def _seen():
    return (features._mesh_tol,) + tuple(getattr(features, k) for k in FLAGS)


def _own(i):
    return (TOLS[i],) + tuple(TOOLS[i][k] for k in FLAGS)


def _two_bodies(monkeypatch, bridging):
    """Two analysed bodies, analysed in turn as _prepare_rest does: the module holds the second one's values after."""
    meshes = [SimpleNamespace(tools=dict(t), name=f"body {i}") for i, t in enumerate(TOOLS)]
    seen = {"snap": [], "read": [], "set": [], "blends": []}

    def analyzed(pts, g, i, n, tray=None):
        features._mesh_tol = TOLS[i]
        vars(features).update(TOOLS[i])
        return meshes[i], [], TOLS[i]

    def snap(mesh, feats, round_unit=None, evidence=None, label=""):
        seen["snap"].append((mesh.name, _seen()))
        return 0

    def snap_read(mesh, feats, round_unit=None):
        seen["read"].append((mesh.name, _seen()))
        return mesh.name

    def snap_set(st, evidence=None, label=""):
        seen["set"].append((st, _seen()))
        return 0

    def blends(mesh, feats):
        seen["blends"].append((mesh.name, _seen()))
        return feats

    monkeypatch.setattr(convert, "_analyze_body", analyzed)
    monkeypatch.setattr(convert, "guess_size", lambda parts: None)
    monkeypatch.setattr(convert, "snap", snap)
    monkeypatch.setattr(convert, "add_blends", blends)
    monkeypatch.setattr(features, "snap_read", snap_read)
    monkeypatch.setattr(features, "snap_set", snap_set)
    monkeypatch.setattr(features, "file_evidence", lambda states, labels: None)
    monkeypatch.setattr(features, "_bridging", lambda unit: bridging)
    monkeypatch.setattr(features, "FLATNET", False)
    cache = SimpleNamespace(load=lambda name: None, save=lambda *a, **k: None)
    meshed = SimpleNamespace(pts=np.zeros((3, 3)), part=None, groups=[np.zeros((1, 3), int)] * 2,
                             info={"snapped": 0}, cache=cache, tris=None)
    parts, _, _ = convert._prepare_rest(meshed, True, False, True, None)
    assert [p[2] for p in parts] == TOLS
    return seen


def test_each_body_snaps_and_blends_with_its_own(monkeypatch, kept):
    seen = _two_bodies(monkeypatch, bridging=False)
    assert seen["snap"] == [("body 0", _own(0)), ("body 1", _own(1))]
    assert seen["blends"] == [("body 0", _own(0)), ("body 1", _own(1))]


def test_each_body_reads_and_sets_its_rims_with_its_own(monkeypatch, kept):
    """DESIGN_RIM_BRIDGED: every body's rims read first, then each body's radii set."""
    seen = _two_bodies(monkeypatch, bridging=True)
    assert seen["read"] == [("body 0", _own(0)), ("body 1", _own(1))]
    assert seen["set"] == [("body 0", _own(0)), ("body 1", _own(1))]
    assert seen["blends"] == [("body 0", _own(0)), ("body 1", _own(1))]


def test_adopt_body_takes_the_mesh_tools_and_tolerance(kept):
    features.adopt_body(SimpleNamespace(tools=dict(TOOLS[1])), TOLS[1])
    assert _seen() == _own(1)
    features.adopt_body(SimpleNamespace(), TOLS[0])        # (a mesh never analysed: no tools, the flags stay)
    assert _seen() == (TOLS[0],) + _own(1)[1:]
