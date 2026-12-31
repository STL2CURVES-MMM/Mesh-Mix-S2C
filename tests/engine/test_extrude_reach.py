"""DESIGN_EXTRUDE_REACH: an extruded surface is widened along its direction to the corners
its region holds when it is built, only where they lie on it as well as its other corners do; nothing is touched where no corner
lies past its range. On a mount three extruded faces ended 0.36 to 0.49 file units short of corners on the same
extrusion continued straight."""
import os
import sys
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import mms2c  # noqa: E402,F401
import numpy as np  # noqa: E402
from mmm import cad  # noqa: E402
from mmm.sweep import Motion, fit_swept  # noqa: E402

R, ARC, TOL = 10.0, np.radians(60), 0.01


def _grid(z0, z1, nz, na=13):
    a = np.linspace(0, ARC, na)
    z = np.linspace(z0, z1, nz)
    A, Z = np.meshgrid(a, z, indexing="ij")
    V = np.c_[R * np.cos(A.ravel()), R * np.sin(A.ravel()), Z.ravel()]
    F = []
    for i in range(na - 1):
        for j in range(nz - 1):
            p, q, r, s = i * nz + j, (i + 1) * nz + j, (i + 1) * nz + j + 1, i * nz + j + 1
            F += [(p, q, r), (p, r, s)]
    return V, np.array(F)


def _surface():
    V, F = _grid(0.0, 10.0, 11)
    C = V[F].mean(1)
    N = np.c_[C[:, 0], C[:, 1], np.zeros(len(C))]
    N /= np.linalg.norm(N, axis=1)[:, None]
    surf, dev = fit_swept(C, N, np.ones(len(C)), TOL, X=V, motion=Motion("extrusion", [0, 0, 0], [0, 0, 1]))
    assert surf is not None and dev < TOL
    return surf


def _run(surf, V, F):
    said = []
    stub = SimpleNamespace(regions=[SimpleNamespace(prim=surf, faces=np.arange(len(F)))], rg=SimpleNamespace(F=F), V=V,
                           report=SimpleNamespace(log=said.append))
    cad.CADAssembler._extrusions_reach(stub)
    return said


def test_corners_past_the_end_on_the_extrusion_widen_it():
    surf = _surface()
    t0, t1 = surf.t_range
    assert t1 < 11.0
    V, F = _grid(0.0, 14.0, 15)          # (the region took four more rows along the extrusion)
    said = _run(surf, V, F)
    lo, hi = surf.t_range
    assert lo == t0 and hi >= 14.0
    assert surf._geom is None
    assert said and "1 extruded surface(s) widened" in said[0]


def test_nothing_past_the_range_touches_nothing():
    surf = _surface()
    before = surf.t_range
    g = surf.geom()
    V, F = _grid(0.0, 10.0, 11)
    assert _run(surf, V, F) == []
    assert surf.t_range == before and surf.geom() is g


def test_a_corner_off_the_surface_past_the_end_leaves_that_side():
    surf = _surface()
    before = surf.t_range
    V, F = _grid(0.0, 14.0, 15)
    far = int(np.argmax(V[:, 2]))
    V[far, :2] *= (R + 0.05) / R          # (one corner past the end stands 0.05 off the extrusion: someone else's)
    said = _run(surf, V, F)
    assert surf.t_range == before
    assert any("left: " in s and "past its end" in s for s in said)


def test_a_swept_surface_with_no_motion_is_passed_over():
    # (test part 1, 12-17: a fillet's PipeSurface is a SweptSurface whose motion is None; the reach read its kind and stopped
    # the conversion)
    surf = _surface()
    surf.motion = None
    V, F = _grid(0.0, 14.0, 15)
    assert _run(surf, V, F) == []
