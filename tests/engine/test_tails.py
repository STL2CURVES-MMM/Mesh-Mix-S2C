"""mmm/tails.py (2026-12-28): the engine's two chances are scipy.stats' own numbers, bit for bit, without loading it."""
import os
import subprocess
import sys

import numpy as np

from mmm import tails


def test_the_numbers_are_the_same_to_the_last_bit():
    from scipy.stats import binom, poisson
    r = np.random.default_rng(3)
    for _ in range(3000):
        n = int(10 ** r.uniform(0, 5.5))
        k, p = int(r.uniform(-0.02, 1.02) * n), float(10 ** r.uniform(-12, 0))
        assert tails.binom_sf(k - 1, n, p) == float(binom.sf(k - 1, n, p)), (k, n, p)
        q, m = int(r.integers(0, 60)), float(10 ** r.uniform(-6, 2.5))
        assert tails.poisson_sf(q - 1, m) == float(poisson.sf(q - 1, m)), (q, m)
    assert tails.binom_sf(4, 5, 1.0) == 1.0 and tails.binom_sf(5, 5, 1.0) == 0.0


def test_reading_a_file_does_not_load_it(tmp_path):
    """In a process of its own: a text of 300 different numbers and a binary copy, and the case's reader of grids."""
    code = ("import sys, numpy as np, mms2c\nfrom mms2c import features\nfrom mms2c.identify import grid\n"
            "r = np.random.default_rng(1); T = r.uniform(1, 90, (60, 3, 3)); p = sys.argv[1]\n"
            "open(p, 'w').write('solid a\\n' + ''.join('facet normal 0 0 0\\nouter loop\\n' + ''.join('vertex %.6f %.6f %.6f\\n' % tuple(v) for v in t) + 'endloop\\nendfacet\\n' for t in T) + 'endsolid a\\n')\n"
            "features.load_stl(p)\n"
            "a = np.zeros(60, dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]); a['v'] = np.round(T, 3); open(p, 'wb').write(b' ' * 80 + np.uint32(60).tobytes() + a.tobytes())\n"
            "features.load_stl(p)\nprint('scipy.stats' in sys.modules)")
    out = subprocess.run([sys.executable, "-c", code, str(tmp_path / "a.stl")], capture_output=True, text=True, cwd=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), timeout=300)
    assert out.stdout.strip().endswith("False"), out.stdout + out.stderr[-800:]
