"""A seed's solve working out a set's corners once and its corners' distances once (2026-11-23, efficiency group
B; mmm/cad.py Segmenter._corners, face_error, with EFF_SOLVE_ONCE=1): the segmentation as it was, after each seed
loop and at the end. The shapes are test_seeds_ahead's; no mesh is stored."""
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
pytest.importorskip("manifold3d")

from mmm import cad  # noqa: E402
from test_seeds_ahead import _part, _segmented, _wave, _wave_holed  # noqa: E402


@pytest.mark.parametrize("shape,tiers,held", [(_part, "1", False), (_wave, "1", True), (_wave_holed, "0", False)])
def test_solving_once_leaves_the_segmentation_as_it_was(shape, tiers, held, monkeypatch):
    monkeypatch.setenv("DESIGN_TIERS", tiers)
    hashes = []
    monkeypatch.setattr(cad, "_SEG_HASH", True)
    monkeypatch.setattr(cad.Segmenter, "_seeds_note", lambda self, name, how, since: hashes.append(self._seg_hash()))
    sh = shape()
    monkeypatch.setattr(cad, "_SOLVE_ONCE", False)
    plain = _segmented(sh, False, monkeypatch, held)
    before, hashes[:] = list(hashes), []
    monkeypatch.setattr(cad, "_SOLVE_ONCE", True)
    once = _segmented(sh, False, monkeypatch, held)
    assert hashes == before and once._seg_hash() == plain._seg_hash()
    assert once.__dict__.get("_corner_memo") is not None, "the switch took no part"
