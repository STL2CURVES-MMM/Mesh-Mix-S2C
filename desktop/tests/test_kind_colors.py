"""The Colors view's kinds of surface stay apart, also for color-blind people: every pair differs by a distance in OKLab
(x100) of at least MIN_FULL in full color vision and MIN_CVD under protanopia and deuteranopia (Machado, Oliveira and
Fernandes 2009, severity 1), and thread and turned stay clear of fillet's orange: each read like it before, thread in the
lit view and turned (then brown) where one of the two lies in shadow."""
import itertools
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mmm_app.viewport import KINDS  # noqa: E402

MIN_FULL = 14.5       # OKLab x100: the closest pair in full color vision (fillet and other, 14.6)
MIN_CVD = 7.2         # the closest pair under protanopia or deuteranopia (torus and extruded, deuteranopia, 7.2)
THREAD_FILLET = 25.0  # thread against fillet, in full color vision (crimson had 18.9, teal has 31.5)
SHADED_FILLET = 10.0  # thread and turned against fillet, one lit and one at 60% light (brown turned had 3.4, raspberry 11.7)

_M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
                [0.0883024619, 0.2817188376, 0.6299787005]])
_M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
                [0.0259040371, 0.7827717662, -0.8086757660]])
_PROTAN = np.array([[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]])
_DEUTAN = np.array([[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]])


def _linear(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _srgb(lin):
    lin = np.clip(lin, 0.0, 1.0)
    return np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * lin ** (1 / 2.4) - 0.055)


def _distance(a, b, seen=None):
    """OKLab distance x100 between two sRGB colors, as seen with a color vision matrix (None: full)."""
    if seen is not None:
        a, b = _srgb(seen @ _linear(a)), _srgb(seen @ _linear(b))
    lab = [_M2 @ np.cbrt(_M1 @ _linear(c)) for c in (a, b)]
    return 100 * float(np.linalg.norm(lab[0] - lab[1]))


def test_the_checker_measures_known_answers():
    assert abs(_distance((1, 1, 1), (0, 0, 0)) - 100) < 0.1           # white to black is OKLab 1.0
    assert _distance((0.5, 0.5, 0.5), _srgb(_PROTAN @ _linear((0.5, 0.5, 0.5)))) < 0.01   # greys look the same
    # the palette as it was on 2026-12-29, with thread crimson, gave the numbers viewport.py's comment states
    before = {k: rgb for k, _, rgb in KINDS}
    before["thread"] = (0.757, 0.176, 0.404)
    before["turned"] = (0.525, 0.278, 0.176)
    worst = [min(_distance(before[a], before[b], seen) for a, b in itertools.combinations(before, 2))
             for seen in (None, _DEUTAN)]
    assert abs(worst[0] - 14.7) < 0.15 and abs(worst[1] - 7.2) < 0.1, worst


def test_every_pair_of_kinds_stays_apart():
    colors = {k: rgb for k, _, rgb in KINDS}
    for seen, least in ((None, MIN_FULL), (_PROTAN, MIN_CVD), (_DEUTAN, MIN_CVD)):
        worst = min((_distance(colors[a], colors[b], seen), a, b) for a, b in itertools.combinations(colors, 2))
        assert worst[0] >= least, worst


def test_thread_stays_clear_of_fillet():
    colors = {k: rgb for k, _, rgb in KINDS}
    assert _distance(colors["thread"], colors["fillet"]) >= THREAD_FILLET


def test_thread_and_turned_stay_clear_of_fillet_in_shadow():
    colors = {k: np.array(rgb) for k, _, rgb in KINDS}
    for kind in ("thread", "turned"):
        worst = min(_distance(colors[kind] * s, colors["fillet"] * t) for s in (1.0, 0.6) for t in (1.0, 0.6))
        assert worst >= SHADED_FILLET, (kind, worst)
