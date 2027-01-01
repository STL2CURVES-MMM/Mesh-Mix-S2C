"""(2026-12-26; DESIGN_NO_SIZE, off by default): a file too big or too small for any
candidate size gets no size claimed, not an error that throws the features away; every other file's guess stays as it was."""
import numpy as np
import pytest

import mms2c  # noqa: F401
from mms2c import sizing


class _Mesh:
    def __init__(self, across):
        self.pts = np.array([[0.0, 0, 0], [across, 0, 0], [0, across, 0], [0, 0, across]])
        self.tris = np.array([[0, 1, 2], [0, 1, 3]])


def _guess(monkeypatch, across, values, on):
    monkeypatch.setattr(sizing, "NO_SIZE", on)
    monkeypatch.setattr(sizing, "measurements", lambda parts: (np.asarray(values, float), np.ones(len(values))))
    return sizing.guess_size([(_Mesh(across), [])])


@pytest.mark.parametrize("across", [20001.0, 88080.0, 1e7, 0.0009])
def test_a_file_no_candidate_fits_gets_no_size(monkeypatch, across):
    values = np.array([3.0, 5.0, 12.5]) * across / 50
    assert _guess(monkeypatch, across, values, True) is None
    with pytest.raises(ValueError):          # (off: as the base had it)
        _guess(monkeypatch, across, values, False)


@pytest.mark.parametrize("across", [0.002, 0.06, 1.0, 50.0, 900.0, 1999.0, 2500.0, 19999.0])
def test_every_other_file_is_guessed_as_before(monkeypatch, across):
    values = np.array([3.0, 5.0, 12.5]) * across / 50
    on, off = (_guess(monkeypatch, across, values, x) for x in (True, False))
    assert on is not None and on == off
