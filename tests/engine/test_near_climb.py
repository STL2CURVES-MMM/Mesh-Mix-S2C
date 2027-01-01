"""DESIGN_NEAR_CLIMB (worstspot.py, cad._climbed_witnesses): whether a freeform face standing past the near limit gets a second look must not hang on
where the points drawn on it fall. The face here is flat but for one small hill whose top alone lies past the limit, so many draws miss it."""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import mms2c  # noqa: E402,F401
from mmm import cad, fidelity, roundcores, worstspot  # noqa: E402

TOP, WIDE, SIZE, AT = 0.128, 0.5, 10.0, (4.0, 5.5)      # the hill: how high, its spread, the square it stands on, where
PLATE = 30.0
ALLOW = 0.0412
NEAR = 3 * ALLOW


def _height(x, y):
    return TOP * np.exp(-((x - AT[0]) ** 2 + (y - AT[1]) ** 2) / (2 * WIDE ** 2))


def _hill(z=0.0, box=None, size=SIZE):
    """The square with its hill as one B-spline face, or the part of it over box (x0, x1, y0, y1)."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
    from OCP.GeomAPI import GeomAPI_PointsToBSplineSurface
    from OCP.collections import Array2_gp_Pnt
    from OCP.gp import gp_Pnt

    n = int(4 * size) + 1
    g = np.linspace(0.0, size, n)
    A = Array2_gp_Pnt(1, n, 1, n)
    for i, x in enumerate(g):
        for j, y in enumerate(g):
            A.SetValue(i + 1, j + 1, gp_Pnt(float(x), float(y), float(z + _height(x, y))))
    f = GeomAPI_PointsToBSplineSurface()
    f.Interpolate(A)
    s = f.Surface()
    u0, u1, v0, v1 = s.Bounds()
    x0, x1, y0, y1 = (b / size for b in box or (0.0, size, 0.0, size))
    return BRepBuilderAPI_MakeFace(s, u0 + x0 * (u1 - u0), u0 + x1 * (u1 - u0), v0 + y0 * (v1 - v0), v0 + y1 * (v1 - v0), 1e-7).Face()


def _drawn(face, seed, density=6.0):
    """The face's triangles and points drawn on it, as a round draws them."""
    SV, SF, owner, UV, mf = cad._tessellated_uv([face], ALLOW * 0.25, None)
    area = fidelity.surface_areas(SV, SF, UV, owner, mf)
    Q, qt, placed, _ = fidelity.sample_owned(SV, SF, density, owner, {0: seed}, 200, UV, mf, area=area)
    assert placed.all()
    return SV, SF, UV, owner, area, Q, qt


def _flat(X):
    """The distance to the mesh, here the plane z = 0."""
    return np.abs(X[:, 2]), np.zeros(len(X), np.int64)


def test_every_draw_leads_to_the_top_of_the_hill():
    face, drawn, climbed = _hill(), [], []
    for seed in range(20):
        SV, SF, UV, owner, area, Q, qt = _drawn(face, seed)
        d = _flat(Q)[0]
        of, X, h, _ = worstspot.climb({0: face}, SV, SF, UV, owner, area, Q, qt, d, _flat, ALLOW)
        drawn.append(d.max())
        climbed.append(h.max())
        assert np.allclose(np.abs(X[:, 2]), h) and (of == 0).all()
        assert np.allclose(_height(X[:, 0], X[:, 1]), X[:, 2], atol=1e-3)            # (on the face, not beside it)
    assert 0 < sum(x > NEAR for x in drawn) < 20                                    # (some draws hit it, some don't)
    assert min(climbed) == pytest.approx(TOP, abs=5e-4)


def test_it_stays_inside_the_outline():
    """The hill's top cut away: the highest place left is on the cut, and nothing of the surface beyond it counts."""
    cut = AT[0] + 0.3
    face, best = _hill(box=(cut, SIZE, 0.0, SIZE)), _height(cut, AT[1])
    assert ALLOW < best < NEAR
    for seed in range(5):
        SV, SF, UV, owner, area, Q, qt = _drawn(face, seed)
        of, X, h, _ = worstspot.climb({0: face}, SV, SF, UV, owner, area, Q, qt, _flat(Q)[0], _flat, ALLOW)
        assert X[:, 0].min() >= SV[:, 0].min() - 1e-6            # (the cut, as the face has it)
        assert h.max() == pytest.approx(best, abs=1e-3)


def test_a_face_with_a_start_past_the_limit_is_not_climbed():
    """The question is answered then. The other face's starts are climbed all the same, and a start that doesn't settle its face (a chord, let off) settles nothing."""
    face = _hill()
    SV, SF, UV, owner, area, Q, qt = next(x for x in (_drawn(face, s) for s in range(20)) if _flat(x[5])[0].max() > NEAR)
    two = (np.vstack([SV, SV]), np.vstack([SF, SF + len(SV)]), np.vstack([UV, UV]), np.r_[owner, owner + 1], np.r_[area, area], np.vstack([Q, Q]), np.r_[qt, qt + len(SF)])
    asked = []

    def ask(settled):
        asked.clear()
        return worstspot.climb({0: face, 1: face}, *two[:5], *two[5:], _flat(two[5])[0], lambda X: asked.append(len(X)) or _flat(X), ALLOW, settled=settled)
    of, X, h, _ = ask(lambda of, X, d, t: (d > NEAR) & (of == 0))
    first, both = sum(asked), ask(None)
    assert first < sum(asked) and (both[0] == of).all()
    assert h[of == 1].max() == both[2][of == 1].max() == pytest.approx(TOP, abs=5e-4)
    assert NEAR < h[of == 0].max() <= both[2][of == 0].max()                         # (as its highest start stands)
    assert np.allclose(_height(X[:, 0], X[:, 1]), X[:, 2], atol=1e-3)
    assert (ask(lambda of, X, d, t: np.zeros(len(of), bool))[2] == both[2]).all()


@pytest.mark.parametrize("workers", [1, 3])
def test_starts_climbed_in_workers_end_at_the_same_places(monkeypatch, workers):
    """To the last bit, however the starts are cut; each job has the mesh and the faces it needs, in their binary form."""
    from concurrent.futures import Future
    from types import SimpleNamespace

    face, flat = _hill(), np.array([[-5.0, -5, 0], [20, -5, 0], [20, 20, 0], [-5, 20, 0]])
    mesh = fidelity.Surface(flat, np.array([[0, 1, 2], [0, 2, 3]]), 1.0, np.random.default_rng(1))
    sent = []

    def submit(fn, *job):
        f = Future()
        sent.append(len(job[6][0]))
        f.set_running_or_notify_cancel()
        f.set_result(fn(*job))
        return f
    pool = SimpleNamespace(submit=submit, _processes=range(workers))
    n = 40
    rng = np.random.default_rng(5)
    s = worstspot._Skin(face, 0.01)
    u0, u1, v0, v1 = (float(x) for x in s.s.Surface().Surface().Bounds())
    uv = np.c_[u0 + (u1 - u0) * rng.uniform(0.25, 0.55, n), v0 + (v1 - v0) * rng.uniform(0.4, 0.7, n)]
    here = np.array([s.at(*q) for q in uv])
    top, on = mesh.nearest(here, exact_above=0.0)
    start = np.array([3, 8])[np.arange(n) % 2], uv, np.full(n, 0.4), here, top, on
    monkeypatch.setattr(roundcores, "on", lambda what: True)
    monkeypatch.setattr(roundcores, "CLIMB_JOB", 5)
    ways = []
    for p in (None, pool):
        monkeypatch.setattr(roundcores, "pool", lambda p=p: p)
        ways.append(roundcores.climbs({3: face, 8: face}, *start, mesh, 1.0, ALLOW))
    assert len(sent) == 2 * workers and sum(sent) == n
    assert all(np.array_equal(a, b) for a, b in zip(*ways, strict=True))
    assert ways[0][1].max() == pytest.approx(TOP, abs=5e-4) and (ways[0][1] >= top).all()


def test_a_point_beside_the_face_is_no_start():
    """Triangles that spill over the outline: the face is cut beside the hill, its triangles are those of the whole."""
    whole, cut = _hill(), _hill(box=(AT[0] + 2.0, SIZE, 0.0, SIZE))
    SV, SF, UV, owner, area, Q, qt = _drawn(whole, 3)
    assert _flat(Q)[0].max() > ALLOW
    of, X, h, _ = worstspot.climb({0: cut}, SV, SF, UV, owner, area, Q, qt, _flat(Q)[0], _flat, ALLOW)
    assert len(of) == 0
    assert len(worstspot.climb({0: whole}, SV, SF, UV, owner, area, Q, qt, _flat(Q)[0], _flat, ALLOW)[0]) > 0


def test_a_face_within_the_tolerance_has_no_start():
    face = _hill()
    SV, SF, UV, owner, area, Q, qt = _drawn(face, 3)

    def low(X):
        return np.full(len(X), 0.5 * ALLOW), np.zeros(len(X), np.int64)

    of, X, h, t = worstspot.climb({0: face}, SV, SF, UV, owner, area, Q, qt, low(Q)[0], low, ALLOW)
    assert len(of) == len(X) == len(h) == len(t) == 0


def test_of_points_equally_high_one_starts():
    P = np.array([[0.0, 0, 0], [0.1, 0, 0], [0.2, 0, 0], [5.0, 0, 0]])
    assert worstspot.starts(P, np.array([1.0, 1.0, 0.9, 0.8]), 1.0, 0.5).tolist() == [0, 3]


@pytest.fixture(scope="module")
def plate(tmp_path_factory):
    """A plate built as a round builds it, its top then given the face with the hill (the mesh stays flat). So wide that a round's 20,000 points lie about as
    thin on it as on a real part."""
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    from mmm.meshio import load_and_prepare
    from mmm.report import NULL
    from test_engine_fidelity import _stl

    p = _stl(BRepPrimAPI_MakeBox(PLATE, PLATE, 3.0).Shape(), str(tmp_path_factory.mktemp("hill") / "plate.stl"), 0.5, 0.5)
    sh = load_and_prepare(p, report=NULL)[0][0][0]
    seg = cad.Segmenter(sh.V, sh.F, sh.topo, ALLOW, NULL)
    regions = seg.run()
    labels = seg.label.copy()
    asm = cad.CADAssembler(sh.V, cad.RegionGraph(sh.V, sh.F, labels, sh.topo), regions, ALLOW, NULL)
    asm.build(lambda f: None)
    r = next(r for r in asm.region_faces if (sh.V[sh.F[np.nonzero(labels == r)[0]]][:, :, 2] > 3.0 - 1e-6).all())
    asm.region_faces[r] = _hill(z=3.0, size=PLATE)
    asm.face_keys = None
    return seg, labels, asm, r


@pytest.mark.parametrize("on", [False, True])
def test_the_witness_of_a_round(plate, monkeypatch, on):
    """Six draws of the same check: without the climb the hill is seen in some of them, with it in all."""
    seg, labels, asm, r = plate
    if not (cad._NEAR_LOOK and cad._BUILD_SURFACE and cad._CHECK_KEEP):
        pytest.skip("the second look's switches are off")
    real, salt, seen = fidelity.own_seed, [0], []
    monkeypatch.setattr(fidelity, "own_seed", lambda *k: real(*k, np.int64(salt[0])))
    monkeypatch.setattr(cad, "_NEAR_CLIMB", on)
    for salt[0] in range(6):
        monkeypatch.setitem(cad._cache, "judged", {})           # (what an earlier check found of the same face)
        out = cad._inaccurate_regions(seg, labels, asm, ALLOW)
        assert r not in out
        seen.append(cad._NEAR_WIT.get(r, 0.0))
        assert set(cad._NEAR_WIT) <= {r}                        # (no other face is a witness)
    if on:
        assert NEAR < min(seen) and max(seen) <= TOP + 1e-3     # (the highest point drawn, where one is past the limit; else the top)
    else:
        assert 0 < sum(w > 0 for w in seen) < 6


def test_what_is_let_off_settles_nothing(plate, monkeypatch):
    """A start past the limit that is the mesh's own chord is no witness, and doesn't spare its face the climb either."""
    seg, labels, asm, r = plate
    if not (cad._NEAR_LOOK and cad._BUILD_SURFACE and cad._CHECK_KEEP):
        pytest.skip("the second look's switches are off")
    climbed, real = [], roundcores.climbs
    monkeypatch.setattr(roundcores, "climbs", lambda faces, *k: climbed.append(set(faces)) or real(faces, *k))
    monkeypatch.setattr(cad, "_NEAR_CLIMB", True)
    monkeypatch.setitem(cad._cache, "judged", {})
    cad._inaccurate_regions(seg, labels, asm, ALLOW)
    assert r in cad._NEAR_WIT
    monkeypatch.setattr(cad, "_chords_let_off", lambda seg, regs, reg, tri, d, near, labels=None: d.__setitem__(d > near, 0.0))
    climbed.clear()
    monkeypatch.setitem(cad._cache, "judged", {})
    cad._inaccurate_regions(seg, labels, asm, ALLOW)
    assert r not in cad._NEAR_WIT and len(climbed) == 1
