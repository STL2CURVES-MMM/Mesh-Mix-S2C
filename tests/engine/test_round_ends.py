"""The rims of a plain coarse cylinder are circles on its wall (DESIGN_ROUND_ENDS, cad._past_own_chords).

A coarse cylinder of 12 sides came out with a true round wall, one round end and one twelve-sided end, 0.34 off the wall, and was called good
(2026-12-30; 3.0.0 as well). The circle was worked out rightly at both ends and refused for standing past the mesh's chords; the curve through the
corners that stood in went to straight pieces where a flat band of no width leaves two corners in one place."""
import math
import struct

import numpy as np
import pytest

from mms2c import merged
from mmm import cad, stepio

R, H = 10.0, 20.0
TURNS = {"standing": np.eye(3), "lying": np.array([[0.0, 0.0, 1.0], [0.0, 1.0, 0.0], [-1.0, 0.0, 0.0]]),
         "turned": np.array([[0.8, -0.6, 0.0], [0.6 * 0.28, 0.8 * 0.28, -0.96], [0.6 * 0.96, 0.8 * 0.96, 0.28]])}


def _cylinder(path, n, turn, twice=False):
    """A coarse cylinder, its caps fanned from their middles. twice: one corner of the top's rim stands a second time 6e-7 beside
    itself, joined by the flat band of a bevel of 0."""
    a = 2 * np.pi * np.arange(n) / n
    ring = np.c_[R * np.cos(a), R * np.sin(a)]
    low, top = np.c_[ring, np.zeros(n)], np.c_[ring, np.full(n, H)]
    cap = top.copy()
    if twice:
        cap[0, 1] += 6e-7
    tris = []
    for i in range(n):
        j = (i + 1) % n
        tris += [(low[i], low[j], top[j]), (low[i], top[j], top[i]), (low[j], low[i], (0, 0, 0)), (cap[i], cap[j], (0, 0, H))]
        if twice:
            tris += [(top[i], top[j], cap[j]), (top[i], cap[j], cap[i])]
    T = (np.array(tris, float) @ TURNS[turn].T + ((0.0, 0.0, 0.0) if twice else (3.0, -7.0, 5.0))).astype("<f4")
    with open(path, "wb") as f:
        f.write(b"\0" * 80 + struct.pack("<I", len(T)))
        for t in T:
            f.write(struct.pack("<3f", 0, 0, 0) + t.tobytes() + b"\0\0")


def _edges(step):
    """(kind, how far its places stand off a cylinder of radius R round the part's axis) of each edge that isn't straight."""
    from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Circle, GeomAbs_Cylinder, GeomAbs_Line
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    out, x = [], TopExp_Explorer(stepio.read_step(str(step)), TopAbs_FACE)
    while x.More():
        s = BRepAdaptor_Surface(TopoDS.Face(x.Current()))
        if s.GetType() == GeomAbs_Cylinder:
            o, d = s.Cylinder().Axis().Location(), s.Cylinder().Axis().Direction()
            o, d = np.array([o.X(), o.Y(), o.Z()]), np.array([d.X(), d.Y(), d.Z()])
            e = TopExp_Explorer(x.Current(), TopAbs_EDGE)
            while e.More():
                c = BRepAdaptor_Curve(TopoDS.Edge(e.Current()))
                if c.GetType() != GeomAbs_Line:
                    P = np.array([(p.X(), p.Y(), p.Z()) for p in (c.Value(float(t)) for t in np.linspace(c.FirstParameter(), c.LastParameter(), 97))]) - o
                    out.append((c.GetType() == GeomAbs_Circle, float(np.abs(np.linalg.norm(np.cross(P, d), axis=1) - s.Cylinder().Radius()).max())))
                e.Next()
        x.Next()
    return out


@pytest.mark.parametrize("n, turn, twice", [(12, "standing", True), (12, "turned", False), (18, "lying", False), (18, "turned", False),
                                            (32, "standing", True), (32, "lying", False)])
def test_both_ends_are_circles(tmp_path, monkeypatch, n, turn, twice):
    monkeypatch.setattr(cad, "_ROUND_ENDS", True)
    _cylinder(tmp_path / "c.stl", n, turn, twice)
    res = merged.convert_file(str(tmp_path / "c.stl"), str(tmp_path / "c.step"))
    ends = _edges(tmp_path / "c.step")
    assert res["sound"] and res["faces"] == 3
    assert len(ends) == 2 and all(circle for circle, _ in ends), ends
    assert max(off for _, off in ends) < 1e-6


def test_a_chord_is_let_off_its_own_depth_and_no_more():
    a = np.radians([0.0, 30.0, 70.0, 100.0])        # (chords of unlike turn)
    P = np.c_[5 * np.cos(a), 5 * np.sin(a), 0 * a]
    t = np.linspace(a[0], a[-1], 200)
    S = np.c_[5 * np.cos(t), 5 * np.sin(t), 0 * t]
    assert cad._polyline_distance(S, P) == pytest.approx(5 * (1 - math.cos(math.radians(20.0))), rel=1e-3)
    assert cad._past_own_chords(S, t, P, a, 5.0) < 1e-12
    out = S * [1.02, 1.02, 1.0]                     # (a circle 0.1 too large is told by 0.1, whatever the chords)
    assert cad._past_own_chords(out, t, P, a, 5.0) == pytest.approx(0.1, rel=0.05)


def test_eight_sides_are_let_off_nothing():
    for n, off in ((8, True), (9, False)):
        a = 2 * np.pi * np.arange(n + 1) / n
        P = np.c_[5 * np.cos(a), 5 * np.sin(a), 0 * a]
        t = np.linspace(0, 2 * np.pi, 400)
        S = np.c_[5 * np.cos(t), 5 * np.sin(t), 0 * t]
        past = cad._past_own_chords(S, t, P, a, 5.0)
        assert (past > 0.3) if off else (past < 1e-12), (n, past)


def test_an_octagon_on_a_round_boss_is_no_clean_cylinder(tmp_path, monkeypatch):
    """Its sides turn no more than twice the boss's, so its wall is taken for a round: the rims must not agree to that, or a wrong part is called good."""
    import manifold3d

    monkeypatch.setattr(cad, "_ROUND_ENDS", True)
    whole = manifold3d.Manifold.cylinder(10, 12, 12, 16) + manifold3d.Manifold.cylinder(8, 9, 9, 8).translate([0, 0, 10])
    m = whole.rotate([11, 7, 23]).translate([31, -17, 9]).to_mesh()
    T = np.asarray(m.vert_properties)[:, :3].astype("<f4")[np.asarray(m.tri_verts)]
    with open(tmp_path / "o.stl", "wb") as f:
        f.write(b"\0" * 80 + struct.pack("<I", len(T)))
        for t in T:
            f.write(struct.pack("<3f", 0, 0, 0) + t.tobytes() + b"\0\0")
    res = merged.convert_file(str(tmp_path / "o.stl"), str(tmp_path / "o.step"))
    assert not (res["sound"] and res["check_ok"] and res["faces"] == 5), "the octagon was made a cylinder and called good"
