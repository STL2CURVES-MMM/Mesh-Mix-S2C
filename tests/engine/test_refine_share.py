"""EFF_REFINE_SHARE: Surface.nearest's threads refine in runs an eighth the size, so eight full runs aren't in
memory at once (00003619's recheck: 17.8 GB private against 6.6 GB unsplit). A point's answer doesn't depend on the run it is in, and a
lone point is still skipped only past the full REFINE_PAIRS: the distances and triangles are identical."""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import mms2c  # noqa: E402,F401
from mmm import fidelity  # noqa: E402


def _sphere(n=60):
    t, p = np.meshgrid(np.linspace(0, np.pi, n), np.linspace(0, 2 * np.pi, 2 * n, endpoint=False), indexing="ij")
    V = np.c_[np.sin(t).ravel() * np.cos(p).ravel(), np.sin(t).ravel() * np.sin(p).ravel(), np.cos(t).ravel()] * 10
    F = []
    for i in range(n - 1):
        for j in range(2 * n):
            a, b, c, d = i * 2 * n + j, i * 2 * n + (j + 1) % (2 * n), (i + 1) * 2 * n + j, (i + 1) * 2 * n + (j + 1) % (2 * n)
            F += [[a, b, d], [a, d, c]]
    return V, np.array(F)


def test_shared_runs_give_the_same_distances(monkeypatch):
    V, F = _sphere()
    rng = np.random.default_rng(2)
    P = rng.normal(size=(30_000, 3)) * 6          # (points inside and outside, many far from the surface)
    S = fidelity.Surface(V, F, 0.5, np.random.default_rng(0))
    monkeypatch.setattr(fidelity, "_REFINE_SHARE", False)
    d0, t0 = S.nearest(P)
    monkeypatch.setattr(fidelity, "_REFINE_SHARE", True)
    monkeypatch.setattr(fidelity, "REFINE_PAIRS", 50_000)      # (small runs, so the shared ones are many)
    S2 = fidelity.Surface(V, F, 0.5, np.random.default_rng(0))
    d1, t1 = S2.nearest(P)
    assert np.array_equal(d0, d1) and np.array_equal(t0, t1)
