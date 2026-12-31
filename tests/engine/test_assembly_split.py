"""(2026-12-23): DESIGN_ASM_SPLIT. A simple surface the fit check sends back keeps the triangles its
own corners show it to hold; only the rest is fitted again, and a refit that holds fewer of its corners is put back.

The case it was found on: test part 1's torus, right to the file's precision on 85 corners of its region, carried a strip of triangles
of its neighbour's; the refit replaced the whole region with one freeform surface that held none of the 85."""
import numpy as np
import pytest

from mms2c import route
from mmm import cad, fitting, meshio, precision

TOL = 0.05
LIMIT = 1e-6


class Log:
    def __init__(self):
        self.lines = []

    def log(self, m="", *a, **k):
        self.lines.append(str(m))

    def __getattr__(self, name):
        return lambda *a, **k: None


def _tray(monkeypatch, on=True, **case):
    if on:
        monkeypatch.setenv("DESIGN_ASM_SPLIT", "1")
    else:
        monkeypatch.delenv("DESIGN_ASM_SPLIT", raising=False)
    return route.Tray(route.Case("file", "x", {k: route.Reading(v, "the test's") for k, v in case.items()}), route.REGISTRY)


def _torus_seg(strip=2, nu=36, nv=14, R=25.0, r=6.0, push=0.5):
    """A whole torus, one region, `strip` rows of corners (across the tube, all round it) pushed off it."""
    u, v = np.arange(nu) * 2 * np.pi / nu, np.arange(nv) * 2 * np.pi / nv
    rr = np.full((nu, nv), r)
    rr[3:3 + strip] += push
    U, W = np.meshgrid(u, v, indexing="ij")
    V = np.c_[((R + rr * np.cos(W)) * np.cos(U)).ravel(), ((R + rr * np.cos(W)) * np.sin(U)).ravel(), (rr * np.sin(W)).ravel()]
    i, j = np.meshgrid(np.arange(nu), np.arange(nv), indexing="ij")
    a, b = i * nv + j, ((i + 1) % nu) * nv + j
    c, d = ((i + 1) % nu) * nv + (j + 1) % nv, i * nv + (j + 1) % nv
    F = np.stack([np.c_[a.ravel(), b.ravel(), c.ravel()], np.c_[a.ravel(), c.ravel(), d.ravel()]], 1).reshape(-1, 3)
    sh = meshio.Shell(V, F.astype(np.int64))
    seg = cad.Segmenter(sh.V, sh.F, sh.topo, TOL, Log())
    seg.regions = [cad.Region(fitting.Torus([0, 0, 0], [0, 0, 1], R, r), np.arange(len(sh.F)), 1.0)]
    seg.label = np.zeros(len(sh.F), dtype=np.int64)
    return seg


def _on(seg, prim):
    """The triangles with every corner on the surface, counted without the engine's code."""
    d = np.abs(prim.distance(seg.V))
    return {t for t in range(len(seg.F)) if all(d[c] <= LIMIT for c in seg.F[t])}


def test_a_torus_keeps_what_its_corners_hold():
    seg = _torus_seg()
    was = seg.regions[0]
    labels, regions, rest, stay, record = cad._split_by_corners(seg, seg.label, seg.regions, {0}, LIMIT)
    good = _on(seg, was.prim)
    assert 0 < len(good) < len(seg.F)
    assert regions[0].kind == "torus" and regions[0].prim is was.prim and set(regions[0].faces.tolist()) == good
    assert not stay and rest == {1} and set(regions[1].faces.tolist()) == set(range(len(seg.F))) - good
    # (every triangle in one region, the labels to match, and what came in untouched)
    assert sorted(np.concatenate([r.faces for r in regions]).tolist()) == list(range(len(seg.F)))
    assert all((labels[r.faces] == i).all() for i, r in enumerate(regions))
    assert len(seg.regions) == 1 and (seg.label == 0).all() and len(was.faces) == len(seg.F)
    assert record[0][0] == 0 and record[0][2] == int((np.abs(was.prim.distance(seg.V)) <= LIMIT).sum())


def test_a_freeform_region_and_flat_facets_take_the_path_before():
    seg = _torus_seg()

    class Free(fitting.Torus):
        kind = "freeform"

    for change in ("freeform", "facet"):
        reg = cad.Region(seg.regions[0].prim, seg.regions[0].faces, 1.0)
        if change == "freeform":
            reg.prim = Free([0, 0, 0], [0, 0, 1], 25.0, 6.0)
        else:
            reg.facet = True
        labels, regions, rest, stay, record = cad._split_by_corners(seg, seg.label, [reg], {0}, LIMIT)
        assert labels is seg.label and regions[0] is reg and len(regions) == 1 and not (rest or stay or record)


def test_too_few_interior_corners_take_the_path_before():
    seg = _torus_seg(strip=33)      # (3 rows of corners left on it, one of them interior to what it would keep)
    prim = seg.regions[0].prim
    good = np.array(sorted(_on(seg, prim)))
    assert len(good) == 2 * 2 * 14
    lab = np.zeros(len(seg.F), dtype=np.int64)
    lab[good] = 1
    lo, hi = precision.corner_regions(seg.F, lab)
    n = int(((lo == 1) & (hi == 1)).sum())
    assert n == 14 == 2 * precision.PARAMS["torus"]
    assert cad._split_by_corners(seg, seg.label, seg.regions, {0}, LIMIT)[4]        # (2k interior corners: just enough)
    seg.V[np.nonzero((lo == 1) & (hi == 1))[0][0]] += 0.3                           # (one corner fewer on it: under 2k)
    labels, regions, rest, stay, record = cad._split_by_corners(seg, seg.label, seg.regions, {0}, LIMIT)
    assert len(regions) == 1 and regions[0] is seg.regions[0] and not (rest or stay or record)


def test_nothing_off_it_stays():
    seg = _torus_seg(strip=0)
    labels, regions, rest, stay, record = cad._split_by_corners(seg, seg.label, seg.regions, {0}, LIMIT)
    assert stay == {0} and not rest and not record and regions[0] is seg.regions[0]


def test_split_before_to_no_effect_stays():
    seg = _torus_seg()
    asked = {cad._split_key(seg.regions[0]): seg.regions[0]}
    _, regions, rest, stay, record = cad._split_by_corners(seg, seg.label, seg.regions, {0}, LIMIT, asked)
    assert stay == {0} and not rest and not record and len(regions) == 1


def test_a_refit_holding_fewer_corners_is_named():
    seg = _torus_seg()
    was = seg.regions[0]
    labels, regions, rest, _, record = cad._split_by_corners(seg, seg.label, seg.regions, {0}, LIMIT)
    assert cad._split_refused(seg, labels, regions, record, LIMIT) == {}
    # (the piece it kept given to another surface: its corners are lost, and the refit is refused)
    regions[0] = cad.Region(fitting.Torus([0, 0, 0], [0, 0, 1], 25.0, 6.2), regions[0].faces, 1.0)
    lost = cad._split_refused(seg, labels, regions, record, LIMIT)
    assert set(lost) == {0} and lost[0][0] == record[0][2] > lost[0][1]


def test_switch_off_by_default_and_not_on_a_remesh(monkeypatch):
    seg = _torus_seg(strip=0)
    for on, origin, wanted in ((False, "primary", False), (True, "primary", True), (True, "remeshed", True)):
        with route.working_from(_tray(monkeypatch, on=on, origin=origin)):
            limit = cad._split_limit(seg)
        assert (limit is not None) == wanted, (on, origin, limit)
    p = precision.of_mesh(seg.V, seg.F, [])
    with route.working_from(_tray(monkeypatch, origin="primary")):
        assert cad._split_limit(seg) == precision.J_FLOORS * p.floor() > 0


def _can(n=24, rows=6, r=5.0, h=6.0, ch=0.3, strip=7):
    """A closed can with a chamfered top; the cylinder's region also holds `strip` segments of the chamfer."""
    a = np.arange(n) * 2 * np.pi / n
    ring = lambda q, z: np.c_[q * np.cos(a), q * np.sin(a), np.full(n, z)]
    V = np.vstack([ring(r, z) for z in np.linspace(0, h, rows)] + [ring(r - ch, h + ch), [[0, 0, 0]], [[0, 0, h + ch]]])
    at = lambda k, i: k * n + i % n
    bot, top = len(V) - 2, len(V) - 1
    F, own = [], []
    for k in range(rows):
        for i in range(n):
            F += [(at(k, i), at(k, i + 1), at(k + 1, i + 1)), (at(k, i), at(k + 1, i + 1), at(k + 1, i))]
            own += [0, 0] if k < rows - 1 or i < strip else [1, 1]
    for i in range(n):
        F += [(at(rows, i), at(rows, i + 1), top), (bot, at(0, i + 1), at(0, i))]
        own += [2, 3]
    sh = meshio.Shell(V, np.array(F, dtype=np.int64))
    log = Log()
    seg = cad.Segmenter(sh.V, sh.F, sh.topo, TOL, log)
    seg.detail = 0.6
    own = np.array(own, dtype=np.int64)
    prims = [fitting.Cylinder([0, 0, 0], [0, 0, 1], r), fitting.Cone([0, 0, h + r], [0, 0, -1], np.pi / 4),
             fitting.Plane([0, 0, h + ch], [0, 0, 1]), fitting.Plane([0, 0, 0], [0, 0, -1])]
    seg.regions = [cad.Region(q, np.nonzero(own == i)[0], seg.sense_of(q, np.nonzero(own == i)[0])) for i, q in enumerate(prims)]
    seg.label = own
    return sh, seg, log


@pytest.mark.parametrize("on", [False, True])
def test_the_build_keeps_the_cylinder(monkeypatch, on):
    """The whole path: the fit check sends the cylinder back for the strip; off, all of it goes to freeform cells; on, it keeps
    its side and only the strip is fitted again."""
    from OCP.BRepCheck import BRepCheck_Analyzer
    sh, seg, log = _can()
    real, calls = cad._inaccurate_regions, []

    def check(seg_, labels, asm, tol, *a, **k):
        calls.append(1)
        got = real(seg_, labels, asm, tol, *a, **k)
        return got | {0} if len(calls) == 1 else got

    monkeypatch.setattr(cad, "_inaccurate_regions", check)
    with route.working_from(_tray(monkeypatch, on=on, origin="primary")):
        asm, faces, regions = cad.build_cad_shell(sh, TOL, log, seg=seg)
    side = [r for r in regions if r.kind == "cylinder"]
    corners = {c for r in side for t in r.faces for c in sh.F[t]}
    if on:
        assert len(side) == 1 and set(range(6 * 24)) <= corners, [(r.kind, len(r.faces)) for r in regions]
        assert any("ASMSPLIT region 0" in m and "keeps its surface on 1 piece" in m for m in log.lines)
        assert all(BRepCheck_Analyzer(f).IsValid() for f in faces)
    else:
        assert not side and not any("ASMSPLIT" in m for m in log.lines)


def test_the_build_puts_back_a_worse_refit(monkeypatch):
    """Part 2 in the build: a refit made to hold fewer corners is put back once, said, and not asked again."""
    sh, seg, log = _can()
    monkeypatch.setattr(cad, "_inaccurate_regions", lambda s, labels, *a, **k: {int(labels[0])})
    monkeypatch.setattr(cad, "_split_refused", lambda s, l, r, record, lim: {q[0]: (q[2], 0) for q in record})
    with route.working_from(_tray(monkeypatch, origin="primary")):
        asm, faces, regions = cad.build_cad_shell(sh, TOL, log, seg=seg)
    said = [m for m in log.lines if "ASMSPLIT" in m]
    assert len(said) == 2 and "left as it is" in said[0] and "stay as they are" in said[1], said
    assert [r.kind for r in regions].count("cylinder") == 1 and "freeform" not in [r.kind for r in regions]
