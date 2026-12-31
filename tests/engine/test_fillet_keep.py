"""EFF_FILLET_KEEP (fillets._Corners; 2026-12-28): the search for fillets keeps the corners
of a list of facets it asks about again, and finds the same fillets to the last bit. The part is made here; no mesh is stored."""
import copy
import math
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
m3 = pytest.importorskip("manifold3d")

import mms2c  # noqa: E402,F401
from mms2c import features, fillets  # noqa: E402
from mmm import keptcheck  # noqa: E402


def _part(posts):
    """A plate with rounded upright edges, a round boss that runs into it by a fillet, and ``posts`` x posts small square
    posts beside it, whose feet give the plate's top face a long border."""
    r, n = 3.0, 12
    arc = [(r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, math.pi / 2, n + 1)]
    outline = ([(57 + x, 37 + y) for x, y in arc] + [(3 - y, 37 + x) for x, y in arc]
               + [(3 - x, 3 - y) for x, y in arc] + [(57 + y, 3 - x) for x, y in arc])
    p = m3.Manifold.extrude(m3.CrossSection([outline]), 6.0)
    foot = [(0.0, 5.0), (8.0, 5.0), (8.0, 6.0)] + [(8.0 - 2 * math.sin(a), 8.0 - 2 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 9)][0:]
    boss = m3.Manifold.revolve(m3.CrossSection([foot + [(6.0, 14.0), (0.0, 14.0)]]), 48).translate([14.0, 20.0, 0.0])
    p = p + boss
    for i in range(posts):
        for j in range(posts):
            s = 26.0 / posts
            p = p + m3.Manifold.cube([0.5 * s, 0.5 * s, 3.0]).translate([28.0 + s * i, 7.0 + s * j, 5.0])
    mm = p.to_mesh()
    return np.asarray(mm.vert_properties, dtype=float)[:, :3], np.asarray(mm.tri_verts, dtype=np.int64)


def _bits(x, seen=None):
    seen = set() if seen is None else seen
    if isinstance(x, np.ndarray):
        return x.dtype.str, x.shape, x.tobytes()
    if isinstance(x, (list, tuple)):
        return [_bits(y, seen) for y in x]
    if isinstance(x, (float, np.floating)):
        return float(x).hex()
    if hasattr(x, "__dict__") and type(x).__module__.startswith(("mms2c", "mmm")):
        if id(x) in seen or type(x).__name__ == "Mesh":
            return type(x).__name__
        seen.add(id(x))
        return type(x).__name__, sorted((k, _bits(v, seen)) for k, v in x.__dict__.items())
    return repr(x) if not callable(x) else "function"


@pytest.mark.parametrize("posts", [2, 11])
def test_the_same_fillets(posts, monkeypatch):
    """As analyze asks for them, twice on the same mesh: with nothing kept and with everything. A short border and one long
    enough for the walk from the other side (LONG_BORDER)."""
    real, gather = fillets.find, fillets._Corners._of
    gathered, seen = [0], []
    monkeypatch.setattr(fillets._Corners, "_of", lambda self, gs: (gathered.__setitem__(0, gathered[0] + 1), gather(self, gs))[1])

    def both(mesh, regions, *a, **k):
        out = []
        for keep in (False, True):
            monkeypatch.setattr(fillets, "KEEP", keep)
            mine = copy.deepcopy(regions)
            gathered[0] = 0
            got = real(mesh, mine, *copy.deepcopy(a), **copy.deepcopy(k))
            out.append((_bits(got), _bits(mine), gathered[0], len(got)))
        seen.append(out)
        monkeypatch.setattr(fillets, "KEEP", False)
        return real(mesh, regions, *a, **k)

    monkeypatch.setattr(fillets, "find", both)
    features.analyze(*_part(posts))
    assert seen
    for (a, ra, na, found), (b, rb, nb, _) in seen:
        assert a == b and ra == rb
    assert max(s[0][3] for s in seen) >= 4                  # (the plate's four upright edges at least)
    assert sum(s[1][2] for s in seen) < 0.7 * sum(s[0][2] for s in seen)        # (and something was spared)


def _corners(n=300):
    rng = np.random.default_rng(4)
    pts = rng.normal(size=(900, 3))
    return fillets._Corners(type("Mesh", (), dict(pts=pts, fverts=[rng.integers(0, 900, 3 + k % 9) for k in range(n)]))())


def test_what_is_kept_is_bounded_and_can_not_be_written(monkeypatch):
    monkeypatch.setattr(fillets, "KEEP", True)
    monkeypatch.setattr(fillets, "KEEP_POINTS", 500)
    c = _corners()
    rng = np.random.default_rng(5)
    for _ in range(400):
        gs = rng.integers(0, 300, rng.integers(1, 40))
        P, first = c.of(gs)
        Q, start = c._of(gs)
        assert P.tobytes() == Q.tobytes() and first.tobytes() == start.tobytes()
        assert c.once(gs).tobytes() == c.mesh.pts[np.unique(np.concatenate([c.mesh.fverts[g] for g in gs]))].tobytes()
        assert c.size <= 500 or len(c.kept) == 1
        assert c.size == sum(len(v[0]) + len(k[1]) // 8 for k, v in c.kept.items())
    with pytest.raises(ValueError):
        P[0] = 0.0


def test_the_check_mode_asks_again(monkeypatch):
    monkeypatch.setattr(fillets, "KEEP", True)
    monkeypatch.setattr(keptcheck, "ON", True)
    c = _corners()
    c.of(np.array([3, 5]))
    c.of(np.array([3, 5]))
    assert keptcheck.counts()["corners of facet lists"] == (1, 0)
    keptcheck.reset()


def test_the_switch():
    """Read from the environment, and only "1" turns it on."""
    import subprocess
    code = "import mms2c; from mms2c import fillets; print(fillets.KEEP)"
    say = lambda v: subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=dict(os.environ, EFF_FILLET_KEEP=v), capture_output=True, text=True, check=True).stdout.split()[-1]       # noqa: E731
    assert (say("0"), say("1")) == ("False", "True")
