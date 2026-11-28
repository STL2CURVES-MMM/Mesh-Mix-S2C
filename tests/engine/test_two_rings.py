"""The two-ring rule's ring count (stated._rings; DESIGN_TWO_RING_RULE, DESIGN_SIMPLE_SAG). A band whose corners lie on two
circles round its axis doesn't determine its surface; three rings do."""
import numpy as np

import mms2c  # noqa: F401  (before numpy-heavy imports, as the engine's scripts do)
from mmm import stated

AXIS = (np.zeros(3), np.array([0.0, 0.0, 1.0]))


def _circle(rho, z, n=24, phase=0.0):
    t = phase + np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.c_[rho * np.cos(t), rho * np.sin(t), np.full(n, z)]


def test_two_coaxial_circles_are_two_rings():
    P = np.r_[_circle(5.0, 0.0), _circle(6.0, 2.0)]
    assert stated._rings(*AXIS, P) == 2


def test_three_circles_are_three_rings():
    P = np.r_[_circle(5.0, 0.0), _circle(6.0, 2.0), _circle(6.5, 3.0)]
    assert stated._rings(*AXIS, P) == 3


def test_a_tubes_flat_rims_with_spread_radii_are_two_rings():
    """el-box-cover_r4: a torus R 0.629 r 0.25 through a step wall's two rims. Every corner lies at the tube's top or
    bottom (h = +-r), where the torus is flat, so corners whose radii spread 0.626-0.660 mm all lie on it within
    microns. By RING_MM they read as 8 rings, so the band counted as determined; by a fifth of the tube, 2."""
    R, r = 0.62868709, 0.25003872
    rho = np.array([0.6258, 0.6263, 0.6283, 0.6301, 0.6303, 0.6305, 0.6307, 0.6335, 0.6336, 0.66])
    P = np.r_[[(x, 0.0, -r) for x in rho], [(x, 0.0, r) for x in rho]]
    # (every corner on the torus within 2 microns, as on the mesh)
    d = np.abs(np.hypot(np.hypot(P[:, 0], P[:, 1]) - R, P[:, 2]) - r)
    assert d.max() < 2.5e-3
    assert stated._rings(*AXIS, P) > 2           # (radius split at RING_MM alone: the old count)
    assert stated._rings(*AXIS, P, tube=r) == 2


def test_mirrored_tube_rows_at_one_height_stay_two_rings():
    """Rows at tube angles 60 and 120 degrees share a height but stand r apart in radius: two rings, not one."""
    R, r = 10.0, 1.0
    h = r * np.sin(np.radians(60))
    P = np.r_[_circle(R + r * np.cos(np.radians(60)), h), _circle(R + r * np.cos(np.radians(120)), h)]
    assert stated._rings(*AXIS, P, tube=r) == 2


def _cylinder_band(rings_z, R=10.0, n=16):
    """A cylinder r R meshed with n flat strips round it, rows of corners at the heights rings_z."""
    from types import SimpleNamespace
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    rows = [np.c_[R * np.cos(t), R * np.sin(t), np.full(n, z)] for z in rings_z]
    V = np.vstack(rows)
    F = []
    for r in range(len(rows) - 1):
        for i in range(n):
            a, b = r * n + i, r * n + (i + 1) % n
            F += [[a, b, b + n], [a, b + n, a + n]]
    F = np.array(F)
    seg = SimpleNamespace(V=V, F=F, tol=0.01, tol_mid=0.05, tiers=True, exact_lim=1e-6)
    return seg, F


def test_the_sag_let_off_takes_a_determined_rounds_own_chord_and_no_more(monkeypatch):
    """DESIGN_SIMPLE_SAG: on a cylinder its corners determine (three rings), a point standing off a strip's triangle by
    that triangle's own sag on the cylinder is the chord; one past the sag plus tol is not."""
    from types import SimpleNamespace
    from mmm import cad
    from mmm.fitting import Cylinder
    monkeypatch.setattr(cad, "_SIMPLE_SAG", True)
    seg, F = _cylinder_band([0.0, 5.0, 10.0])
    prim = Cylinder([0, 0, 0], [0, 0, 1], 10.0)
    regions = [SimpleNamespace(kind="cylinder", prim=prim, faces=np.arange(len(F)))]
    sag = 10.0 * (1 - np.cos(np.pi / 16))       # (a 22.5 degree chord on r 10: 0.096 mm, past tol_mid 0.05)
    d = np.array([0.9 * sag, sag + 0.02])
    cad._chords_let_off(seg, regions, np.array([0, 0]), np.array([0, 0]), d, 0.03)
    assert d[0] == 0.0, "within its own sag: the chord"
    assert d[1] > 0.0, "past its sag plus tol: not a chord"


def test_the_sag_let_off_gives_nothing_to_a_band_on_two_rings(monkeypatch):
    """A band whose corners lie on two rings doesn't determine its surface, so it gets no let-off past tol_mid."""
    from types import SimpleNamespace
    from mmm import cad
    from mmm.fitting import Cylinder
    monkeypatch.setattr(cad, "_SIMPLE_SAG", True)
    seg, F = _cylinder_band([0.0, 5.0])
    prim = Cylinder([0, 0, 0], [0, 0, 1], 10.0)
    regions = [SimpleNamespace(kind="cylinder", prim=prim, faces=np.arange(len(F)))]
    d = np.array([0.09])
    cad._chords_let_off(seg, regions, np.array([0]), np.array([0]), d, 0.03)
    assert d[0] == 0.09
