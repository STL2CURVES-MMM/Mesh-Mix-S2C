"""The engine's assembly limit (Segmenter._assembly_limit, asm.edge_limit) is two floors of the body's own rounding step by
default; DESIGN_LIMIT_FLOORS=k gives k floors and "limit" the reading before (precision.limit_e_or_scatter()). Every other
reader of the file's limit (Segmenter._limit_e_or_scatter: variant (a)'s reach, the plane cure) keeps precision.limit_e_or_scatter()."""
from types import SimpleNamespace

from mmm import cad


class _Prec:
    def floor(self):
        return 3.0e-5

    def limit_e_or_scatter(self):
        return 4 * 5.0e-5


def _limit(monkeypatch, value):
    if value is None:
        monkeypatch.delenv("DESIGN_LIMIT_FLOORS", raising=False)
    else:
        monkeypatch.setenv("DESIGN_LIMIT_FLOORS", value)
    return cad.Segmenter._assembly_limit(SimpleNamespace(precision=_Prec()))


def test_two_floors_by_default(monkeypatch):
    assert cad.LIMIT_FLOORS == 2.0
    assert abs(_limit(monkeypatch, None) - 6.0e-5) < 1e-15


def test_k_floors_when_set(monkeypatch):
    assert abs(_limit(monkeypatch, "4") - 1.2e-4) < 1e-15
    assert abs(_limit(monkeypatch, "1") - 3.0e-5) < 1e-15


def test_the_reading_before(monkeypatch):
    assert abs(_limit(monkeypatch, "limit") - 2.0e-4) < 1e-15


def test_redraw_reach_keeps_the_reading_before(monkeypatch):
    # (variant (a)'s gate reads precision.limit_e_or_scatter(), whatever the assembly limit is set to)
    for value in (None, "1", "limit"):
        _limit(monkeypatch, value)
        assert abs(cad.Segmenter._redraw_reach(SimpleNamespace(precision=_Prec())) - 2.0e-4) < 1e-15


def test_pcurve_any_off_by_default():
    import os
    if os.environ.get("DESIGN_PCURVE_ANY", "0") != "1":
        assert cad.PCURVE_ANY is False


def test_limit_e_or_scatter_keeps_the_reading_before(monkeypatch):
    for value in (None, "1", "8", "limit"):
        _limit(monkeypatch, value)
        assert abs(cad.Segmenter._limit_e_or_scatter(SimpleNamespace(precision=_Prec())) - 2.0e-4) < 1e-15


def test_plane_cure_keeps_the_reading_before(monkeypatch):
    # (the plane cure's snap refusal, regular._limit_e_or_scatter(seg), reads the shell's _limit_e_or_scatter: precision.limit_e_or_scatter())
    from mmm import regular
    seg = SimpleNamespace(precision=_Prec())
    seg._limit_e_or_scatter = lambda: cad.Segmenter._limit_e_or_scatter(seg)
    for value in (None, "1", "limit"):
        _limit(monkeypatch, value)
        assert abs(regular._limit_e_or_scatter(seg) - 2.0e-4) < 1e-15
    assert regular._limit_e_or_scatter(SimpleNamespace()) is None
