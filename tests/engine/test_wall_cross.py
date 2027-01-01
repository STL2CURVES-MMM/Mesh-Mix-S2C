"""mmm/cad.py _fitted_crossing (DESIGN_WALL_CROSS): a border fitted as a circle within the build tolerance can pass its corners by that much. In memory the edge's tolerance covers it;
a file keeps none, and read back the outline crosses itself at the corner. The fitted border is named, and only it, so that it alone is drawn through its own points."""
import os
import sys
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from OCP.BRep import BRep_Builder  # noqa: E402
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeWire  # noqa: E402
from OCP.BRepCheck import BRepCheck_Analyzer  # noqa: E402
from OCP.Geom import Geom_Circle  # noqa: E402
from OCP.gp import gp_Ax2, gp_Dir, gp_Pln, gp_Pnt  # noqa: E402
from OCP.TopoDS import TopoDS_Vertex  # noqa: E402

from mmm import cad  # noqa: E402

TOL = 0.02                                                  # the build tolerance the fitted circle was held to
V = np.array([[0.0, 0.0, 0.0], [2.1, -0.69, 0.0], [4.0, 0.0, 0.0]])
BULGE = (-0.16, 0.37, 0.37)                                 # each border's middle, off its chord to the right (one of the 121 in 1,500 random walls that are sound in memory and broken read back)


def _arc(a, b, bulge):
    """The circle through a and b whose middle stands ``bulge`` off their chord, to the right of a -> b: (centre, radius, its sense, the angles of a and b in that sense)."""
    d = b - a
    n = np.array([d[1], -d[0], 0.0]) / np.linalg.norm(d)
    h, side = 0.5 * np.linalg.norm(d), float(np.sign(bulge))
    r = (h * h + bulge * bulge) / (2 * abs(bulge))
    c = 0.5 * (a + b) + n * (bulge - side * r)
    t0, t1 = (side * float(np.arctan2(p[1] - c[1], p[0] - c[0])) for p in (a, b))
    return c, float(r), side, t0, t1 if t1 > t0 else t1 + 2 * np.pi


def _wall(miss, through_points=False):
    """A flat wall of three arcs, as the assembler holds it: two that meet their corners, and the third fitted as a circle ``miss`` inside of its corners (or drawn through its own points)."""
    B, vs = BRep_Builder(), []
    for p in V:
        v = TopoDS_Vertex()
        B.MakeVertex(v, gp_Pnt(*map(float, p)), TOL if miss else 1e-7)
        vs.append(v)
    edges = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        c, r, side, t0, t1 = _arc(V[i], V[j], BULGE[i])
        if i == 2 and through_points:
            ts = side * np.linspace(t0, t1, 9)
            P = np.stack([c[0] + r * np.cos(ts), c[1] + r * np.sin(ts), 0 * ts], axis=1)
            P[0], P[-1] = V[i], V[j]
            g, _ = cad.fit_chain_curve(P, TOL, through=True)
            t0, t1 = g.FirstParameter(), g.LastParameter()
        else:
            g = Geom_Circle(gp_Ax2(gp_Pnt(*map(float, c)), gp_Dir(0, 0, side), gp_Dir(1, 0, 0)), r - (miss if i == 2 else 0.0))
        edges.append(BRepBuilderAPI_MakeEdge(g, vs[i], vs[j], t0, t1).Edge())
    if miss:
        B.UpdateEdge(edges[2], TOL)
    w = BRepBuilderAPI_MakeWire()
    for e in edges:
        w.Add(e)
    face = BRepBuilderAPI_MakeFace(gp_Pln(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), w.Wire(), True).Face()
    chains = [SimpleNamespace(verts=[i, (i + 1) % 3], edges=[e]) for i, e in enumerate(edges)]
    return SimpleNamespace(region_faces={0: face}, V=V, vertex=lambda i: vs[i], edge_limit=1e-5,
                           rg=SimpleNamespace(region_loops=[[[(0, True), (1, True), (2, True)]]], chains=chains))


def test_the_fitted_border_is_named_and_only_it():
    asm = _wall(0.0067)
    assert BRepCheck_Analyzer(asm.region_faces[0]).IsValid()                            # (in memory its tolerance covers the miss)
    assert not BRepCheck_Analyzer(cad._read_alone(asm.region_faces[0])).IsValid()       # (a file keeps none)
    assert cad._cusp_crossing(asm, 0) == []                                             # (the ends stand further apart than CUSP_NEAR)
    assert cad._fitted_crossing(asm, 0) == {(2, 0)}


def test_drawn_through_its_points_the_wall_reads_back_sound():
    asm = _wall(0.0, through_points=True)
    assert BRepCheck_Analyzer(cad._read_alone(asm.region_faces[0])).IsValid()
    assert cad._fitted_crossing(asm, 0) == set()


def test_borders_that_meet_their_corners_are_left():
    assert cad._fitted_crossing(_wall(0.0), 0) == set()


def test_a_miss_within_the_edge_limit_is_no_fit_to_undo():
    asm = _wall(0.0067)
    asm.edge_limit = 0.02
    assert cad._fitted_crossing(asm, 0) == set()


@pytest.mark.parametrize("died", [True, False])
def test_a_check_that_names_nothing_changes_nothing(monkeypatch, died):
    from mmm import meshguard

    monkeypatch.setattr(meshguard, "self_crossings", lambda faces, flag=False: [[meshguard.Crossing(died=True) if died else meshguard.Crossing(None, None, None)]])
    assert cad._fitted_crossing(_wall(0.0067), 0) == set()


def test_through_its_points_means_every_point():
    """The smoothing curve may pass a border's inner points by a quarter of the build tolerance; asked to run through them, the curve meets each."""
    from OCP.GeomAPI import GeomAPI_ProjectPointOnCurve
    ts = np.linspace(0, 1.6, 12)
    P = np.stack([3 * np.cos(ts), 2 * np.sin(ts) + 0.002 * (-1.0) ** np.arange(12), 0 * ts], axis=1)

    def worst(curve):
        return max(GeomAPI_ProjectPointOnCurve(gp_Pnt(*map(float, p)), curve).LowerDistance() for p in P)

    assert worst(cad.fit_chain_curve(P, TOL)[0]) > 1e-4
    assert worst(cad.fit_chain_curve(P, TOL, through=True)[0]) < 1e-9


def _child(env):
    """WALL_CROSS as a fresh program reads it, with only ``env`` set of the engine's switches."""
    import subprocess
    e = {k: v for k, v in os.environ.items() if not k.startswith(("DESIGN_", "MM_S2C_"))}
    e.update(env, PYTHONPATH=os.path.join(ROOT, "engine"))
    r = subprocess.run([sys.executable, "-s", "-c", "import mms2c; from mmm import cad; print(cad.WALL_CROSS)"], env=e, capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-2000:]
    return r.stdout.strip().splitlines()[-1]


def test_stands_on_and_0_turns_it_off():
    """Stands on (mms2c.STANDING); "0" gives the old build."""
    import mms2c
    assert mms2c.STANDING["DESIGN_WALL_CROSS"] == "1"
    assert _child({}) == "True"
    assert _child({"DESIGN_WALL_CROSS": "0"}) == "False"


class _Log:
    def __init__(self):
        self.lines = []

    def log(self, m, *a, **k):
        self.lines.append(m)

    def progress(self, *a, **k):
        pass

    def __getattr__(self, name):
        return lambda *a, **k: None


def test_the_repairs_rebuild_does_not_tidy_the_body_again(monkeypatch):
    """A rebuild for one border keeps the regions the assembly had. Tidied once more, a body changes where nothing asked for it: on a private part one repaired border cost 8 planes elsewhere."""
    import trimesh

    from mmm import meshio

    can = trimesh.creation.cylinder(radius=5.0, height=8.0, sections=48)
    sh = meshio.Shell(np.asarray(can.vertices, float), np.asarray(can.faces, np.int64))
    tidied, asked = [], []
    broken = cad._broken_when_saved
    monkeypatch.setattr(cad, "WALL_CROSS", True)
    for name in ("regularise", "regularise_to_rest"):       # (the second with DESIGN_ROUND_FACES)
        monkeypatch.setattr(cad, name, lambda *a, real=getattr(cad, name), **k: (tidied.append(1), real(*a, **k))[1])
    monkeypatch.setattr(cad, "_broken_when_saved", lambda asm, *a, **k: (asked.append(1), {0} if len(asked) == 1 else broken(asm, *a, **k))[1])
    # (a border that is nowhere in the part, so the rebuild itself is all that could change anything)
    monkeypatch.setattr(cad, "_fitted_crossing", lambda asm, r: {(10 ** 6, 10 ** 6 + 1)} if len(asked) == 1 else set())
    log = _Log()
    asm, faces, regions = cad.build_cad_shell(sh, TOL, log)
    assert any(m.startswith("WALLCROSS: 1 border") for m in log.lines) and len(asked) >= 2
    assert len(tidied) == 1
    assert sorted(r.kind for r in regions) == ["cylinder", "plane", "plane"]
