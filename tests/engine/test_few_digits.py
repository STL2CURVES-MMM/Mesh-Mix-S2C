"""The number format told on few values (DESIGN_FEW_DIGITS): what a print is, and what only looks like one."""
import numpy as np
import pytest

import mms2c  # noqa: F401  (before numpy's libraries start their threads)
from mmm import precision


def values(k, low, high, seed=1):
    """k numbers spread evenly over the decades from low to high."""
    return 10.0 ** np.random.default_rng(seed).uniform(np.log10(low), np.log10(high), k)


def as32(x, fmt):
    return np.array([float(fmt % q) for q in x]).astype(np.float32).astype(float)


def read(v, on, monkeypatch):
    monkeypatch.setattr(precision, "FEW_DIGITS_ON", on)
    return precision.read_writer(v)


def same(v, monkeypatch):
    a, b = read(v, False, monkeypatch), read(v, True, monkeypatch)
    assert (a.kind, a.u_abs, a.steps) == (b.kind, b.u_abs, b.steps)


def test_sixty_numbers_of_a_six_digit_print_are_read(monkeypatch):
    v = as32(values(60, .2, 60), "%.6g")
    assert "too few" in read(v, False, monkeypatch).kind
    w = read(v, True, monkeypatch)
    assert w.kind.startswith("6 significant digits") and w.u_abs == pytest.approx(0.5e-4)


@pytest.mark.parametrize("fmt", ["%.0f", "%.1f", "%.2f", "%.3f", "%.4f", "%.3g"])
def test_a_design_on_round_numbers_is_no_print(fmt, monkeypatch):
    v = as32(values(150, .2, 200), fmt)
    v = v[v != 0]
    same(v, monkeypatch)


def test_numbers_of_one_size_stay_undecided(monkeypatch):
    v = as32(values(150, 10, 99), "%.6g")
    same(v, monkeypatch)


def test_few_plain_float32_numbers_are_no_print(monkeypatch):
    v = values(150, .2, 60).astype(np.float32).astype(float)
    same(v, monkeypatch)


def test_float32_numbers_printed_with_six_decimals_between_16_and_32(monkeypatch):
    v = np.array([float("%.6f" % q) for q in np.r_[values(400, 16.1, 31.9), values(20, .1, 9)].astype(np.float32)])
    assert read(v, False, monkeypatch).kind == "fixed 6 decimals"
    assert read(v, True, monkeypatch).kind == "float32 values printed in full"


def test_64_bit_numbers_printed_with_six_decimals_stay_a_print(monkeypatch):
    v = np.array([float("%.6f" % q) for q in np.r_[values(400, 16.1, 31.9), values(20, .1, 9)]])
    assert read(v, True, monkeypatch).kind == "fixed 6 decimals"
