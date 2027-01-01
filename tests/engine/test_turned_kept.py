"""A candidate's reading as a turned face, kept from one segmentation of a body to the next (EFF_TURNED_KEPT) and worked out side by side (EFF_SHARE_TURNED); the flat groups of a mesh
kept (EFF_FLATS_KEPT); a strip's outline without an array of the whole mesh (EFF_STRIP_SCRATCH). 2026-12-30. Each gives what the question gives when it is asked anew."""
import mms2c  # noqa: F401  (first, before numpy: it pins the numbers library)
import numpy as np
import pytest

import test_piecework as tubes
import test_turned_profile as made
from mms2c import workers
from mmm import cad, keptcheck, meshio, piecework, planar, sweep
from mmm.meshio import face_normals_areas
from mmm.report import NULL
from oldway import old_way  # noqa: E402,F401  (each test turns its own switch on)

AXIS = sweep.Motion("revolution", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0))


def _two_faces():
    """Two turned faces about one axis, one above the other, the second a little off a turned one: (a segmenter, their triangles)."""
    V, F = made._ring_mesh(made._top_between_fillets())
    W = V + [0, 0, 60.0]
    W[:, :2] *= 1.0 + np.random.default_rng(1).uniform(-2e-3, 2e-3, len(W))[:, None]
    sh = meshio.Shell(np.vstack([V, W]), np.vstack([F, F + len(V)]))
    seg = cad.Segmenter(sh.V, sh.F, sh.topo, 0.02, NULL)
    seg._turned_lim = 1e-4
    seg._turned_rule_got = {"verdict": "no rule"}
    return seg, [np.arange(len(F)), np.arange(len(F)) + len(F)]


def _said(got):
    surf, off, why = got
    return why, off, None if surf is None else (surf.curve.at(np.linspace(0, 1, 50)).tobytes(), surf.motion.a.tobytes(), surf.motion.d.tobytes())


@pytest.fixture
def clean(monkeypatch):
    monkeypatch.setattr(cad, "_turned_kept", {})
    monkeypatch.setattr(cad, "_TURNED_PROFILE", True)
    monkeypatch.setattr(cad, "_TURNED_KEPT", False)
    monkeypatch.setattr(piecework, "TURNED", False)
    yield
    workers.stop()


def test_a_turned_face_is_read_once_for_a_body(clean, monkeypatch):
    seg, faces = _two_faces()
    plain = [_said(seg._turned_read(f, AXIS)) for f in faces]
    assert plain[0][0] != plain[1][0]
    monkeypatch.setattr(cad, "_TURNED_KEPT", True)
    asked = []
    fit = cad.Segmenter._turned_fit
    monkeypatch.setattr(cad.Segmenter, "_turned_fit", lambda self, *a: asked.append(1) or fit(self, *a))
    got = [_two_faces()[0]._turned_read(f, AXIS) for f in faces] + [_two_faces()[0]._turned_read(f, AXIS) for f in faces]
    assert [_said(g) for g in got] == plain + plain and len(asked) == 2
    taken = [g[0] for g in got if g[0] is not None]
    assert len(taken) == 2 and taken[0] is not taken[1]       # (a surface of its own for each asker)
    # another body, limit or axis is another question
    seg._turned_lim = 2e-4
    seg._turned_read(faces[0], AXIS)
    seg._turned_read(faces[0], sweep.Motion("revolution", (0.0, 0.0, 1.0), (0.0, 0.0, 1.0)))
    assert len(asked) == 4
    seg.__dict__.pop("_turned_body")
    seg.V = seg.V + 1e-9
    seg._turned_read(faces[0], AXIS)
    assert len(asked) == 5 and len(cad._turned_kept) == 1


@pytest.mark.parametrize("n", [2, 6])
def test_candidates_read_side_by_side_read_the_same(clean, monkeypatch, n):
    seg, faces = _two_faces()
    plain = [_said(seg._turned_read(f, AXIS)) for f in faces]
    monkeypatch.setattr(piecework, "TURNED", True)
    monkeypatch.setattr(workers, "WORKERS", n)
    monkeypatch.setattr(workers, "_free_memory", lambda: None)
    workers.start(100)
    if not workers.same_numbers(workers.get()):
        pytest.skip("numpy was loaded before the engine here, so the workers' last digits differ")
    seg, faces = _two_faces()
    seg._turned_ahead(faces, [AXIS, AXIS])
    assert len(cad._turned_kept) == 2
    assert [_said(seg._turned_read(f, AXIS)) for f in faces] == plain


def test_the_flat_groups_of_a_mesh_are_found_once(monkeypatch):
    V, F, _ = tubes._tubes(3)
    sh = meshio.Shell(V, F)
    fn, fa = face_normals_areas(sh.V, sh.F)
    old = planar.planar_regions(sh.V, sh.F, sh.topo, fn, fa, 1e-6)
    monkeypatch.setattr(planar, "FLATS_KEPT", True)
    monkeypatch.setattr(planar, "_kept", {})
    made_, find = [], planar._planar_regions
    monkeypatch.setattr(planar, "_planar_regions", lambda *a: made_.append(1) or find(*a))
    first = planar.planar_regions(sh.V, sh.F, sh.topo, fn, fa, 1e-6)
    first[0][:] = 7         # (what one asker does to its labels is its own)
    again = planar.planar_regions(sh.V.copy(), sh.F, sh.topo, fn, fa, 1e-6)
    assert keptcheck.differs(old, again) is None and len(made_) == 1
    planar.planar_regions(sh.V, sh.F, sh.topo, fn, fa, 1e-3)
    planar.planar_regions(sh.V + 1e-9, sh.F, sh.topo, fn, fa, 1e-6)
    assert len(made_) == 3 and len(planar._kept) == planar.KEPT


def test_a_strip_is_told_the_same_without_an_array_of_the_mesh(monkeypatch):
    seg = tubes._seg()
    rng = np.random.default_rng(3)
    groups = [np.sort(rng.choice(len(seg.F), n, replace=False)) for n in (1, 2, 2, 5, 40)] + [np.arange(k, k + 2) for k in range(0, 60, 2)] + [np.nonzero(seg.label == 0)[0]]
    said = []
    for on in (False, True):
        monkeypatch.setattr(cad, "_STRIP_SCRATCH", on)
        said.append([bool(seg._strip_like(g)) for g in groups])
    assert said[0] == said[1] and len(set(said[0])) == 2
    assert not seg._strip_scratch.any()
