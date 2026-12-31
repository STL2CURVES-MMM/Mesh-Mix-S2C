# 12-21 (DESIGN_TURNED_CHORD): a surface a profile reading held to the file's limit is let off the
# mesh's chords as a simple surface is, bounded by the triangle's own sag on it; an unheld surface or a point past the sag is not.
import types

import numpy as np

from mmm import cad


class _Round:
    """A cylinder of radius R about z, standing in for a held profile surface (distance and lim only)."""
    def __init__(self, R, lim):
        self.R, self.lim = R, lim

    def distance(self, P):
        P = np.asarray(P, float).reshape(-1, 3)
        return np.hypot(P[:, 0], P[:, 1]) - self.R


def _case(lim):
    R, n = 5.0, 12
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = np.array([(R * np.cos(t), R * np.sin(t), z) for z in (0.0, 1.0) for t in a])
    F = np.array([(i, (i + 1) % n, n + i) for i in range(n)])
    seg = types.SimpleNamespace(V=V, F=F, tol=1e-3, tol_mid=1e-3)
    reg = types.SimpleNamespace(prim=_Round(R, lim), kind="freeform")
    sag = R - R * np.cos(np.pi / n)
    return seg, [reg], sag


def test_held_profile_let_off_its_chords(monkeypatch):
    monkeypatch.setattr(cad, "_TURNED_CHORD", True)
    seg, regs, sag = _case(3e-5)
    tris = np.array([0, 1, 2])
    d = np.array([0.5 * sag, 0.9 * sag, sag + 5 * seg.tol])
    cad._held_chords_let_off(seg, regs, np.zeros(3, dtype=np.int64), tris, d, 1e-4)
    assert d[0] == 0.0 and d[1] == 0.0 and d[2] > 0.0
    assert cad._let_off_reach(regs[0], seg.tol_mid) is None


def test_unheld_or_off_gets_nothing(monkeypatch):
    seg, regs, sag = _case(0.0)
    d = np.array([0.5 * sag])
    monkeypatch.setattr(cad, "_TURNED_CHORD", True)
    cad._held_chords_let_off(seg, regs, np.zeros(1, dtype=np.int64), np.array([0]), d, 1e-4)
    assert d[0] > 0.0
    seg, regs, sag = _case(3e-5)
    monkeypatch.setattr(cad, "_TURNED_CHORD", False)
    d = np.array([0.5 * sag])
    cad._chords_let_off(seg, regs, np.zeros(1, dtype=np.int64), np.array([0]), d, 1e-4)
    assert d[0] > 0.0
    assert cad._let_off_reach(regs[0], seg.tol_mid) == 0.0


def test_corner_off_the_held_surface_refused(monkeypatch):
    monkeypatch.setattr(cad, "_TURNED_CHORD", True)
    seg, regs, sag = _case(3e-5)
    seg.V = seg.V.copy()
    seg.V[1, :2] *= 1.001     # (one corner 5 microns off: past the limit)
    d = np.array([0.5 * sag])
    cad._held_chords_let_off(seg, regs, np.zeros(1, dtype=np.int64), np.array([0]), d, 1e-4)
    assert d[0] > 0.0


class _Ball:
    def __init__(self, R):
        self.R = R

    def distance(self, P):
        return np.linalg.norm(np.asarray(P, float).reshape(-1, 3), axis=1) - self.R


def test_greatest_sag_is_found_not_sampled():
    # an acute, uneven triangle on a sphere: the deepest point is the centre's foot on its plane (the circumcentre), which none
    # of the 13 samples is; the cap there is R - sqrt(R^2 - rc^2)
    R = 10.0
    dirs = np.array([[1.0, 0.0, 6.0], [-0.4, 1.1, 6.0], [-0.7, -0.9, 6.0]])
    T = R * dirs / np.linalg.norm(dirs, axis=1)[:, None]
    a, b, c = (np.linalg.norm(T[i] - T[j]) for i, j in ((1, 2), (2, 0), (0, 1)))
    area = 0.5 * np.linalg.norm(np.cross(T[1] - T[0], T[2] - T[0]))
    rc = a * b * c / (4 * area)
    cap = R - np.sqrt(R * R - rc * rc)
    got = cad._greatest_sag(_Ball(R), T[None])[0]
    sampled = np.abs(_Ball(R).distance(np.einsum("kj,jd->kd", cad._LAND_SAMPLES, T))).max()
    assert sampled < cap * (1 - 1e-4)
    assert abs(got - cap) <= 1e-6 * cap
