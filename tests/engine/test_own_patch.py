"""DESIGN_OWN_PATCH (2026-12-03): a speck patch's recorded move counts only the patch over its own hole. _fill_holes closes
every open loop at once, so the triangles it adds also hold the file's other holes: test part 25 recorded its speck patch as
moving the surface 200 mm, measured from a fill 190 mm away; the patch itself moves it about 0.3 mm. Topology only, so
the verdict is the same at any scale (the test is on corner numbers alone)."""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from mms2c import repair as R  # noqa: E402


def test_a_speck_patch_records_only_its_own_hole():
    cut_tris = np.array([[0, 1, 2], [1, 3, 2]])
    own = np.array([[0, 1, 3], [0, 3, 2]])          # (the patch over the cut's hole: the cut's own corners)
    other = np.array([[10, 11, 12], [11, 13, 12]])  # (a fill of another hole, far away)
    got = R._own_patch(np.vstack([own, other]), cut_tris)
    assert {tuple(t) for t in got.tolist()} == {tuple(t) for t in own.tolist()}
    added = np.array([[0, 1, 20], [1, 3, 20], [3, 2, 20], [2, 0, 20]])   # (a patch with a corner of its own added)
    assert len(R._own_patch(np.vstack([added, other]), cut_tris)) == 4


def test_off_by_default():
    assert R.OWN_PATCH is False or os.environ.get("DESIGN_OWN_PATCH") == "1"
