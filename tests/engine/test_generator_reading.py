"""The "generator" reading (booking.generator): read only on OpenSCAD files where the thread pass found threads; certified -> the generator; every
thread's "no" a "kind:" one -> threads.scad ruled out; a "read:" or any other "no" -> undecided, nothing ruled out."""
import sys
import types
from types import SimpleNamespace

import numpy as np

from mms2c import booking, route as R, threads as TH


def _thread():
    prof = np.array([[0.0, 4.0], [0.5, 5.0], [1.0, 4.0]])
    return SimpleNamespace(model=TH.Helical([0, 0, 0], [0, 0, 1.0], 1.0 / (2 * np.pi), prof, False), facets=[1, 2, 3])


def _tray(exporter="OpenSCAD"):
    file = R.Case("file", "f.stl", readings={"exporter": R.Reading(exporter, "header")})
    return R.REGISTRY.pull(R.Case("body", "body 1", parent=file))


def _reader(monkeypatch, *records):
    it = iter(records)
    mod = types.ModuleType("mms2c.gen_threads_scad")
    mod.read_found = lambda mesh, thread, facets: next(it)
    monkeypatch.setitem(sys.modules, "mms2c.gen_threads_scad", mod)


def _read(tray, feats):
    return booking.generator(tray, None, feats).case.reading("generator")


def test_not_read_off_openscad_or_without_threads(monkeypatch):
    _reader(monkeypatch)
    assert _read(_tray("Fusion"), [_thread()]).value == R.NOT_READ
    assert _read(_tray(), [SimpleNamespace(model=None, facets=[1])]).value == R.NOT_READ


def test_a_build_without_the_reader_reads_nothing(monkeypatch):
    monkeypatch.setitem(sys.modules, "mms2c.gen_threads_scad", types.ModuleType("mms2c.gen_threads_scad"))
    assert _read(_tray(), [_thread()]).value == R.NOT_READ


def test_certified_names_the_generator(monkeypatch):
    _reader(monkeypatch, {"generator": "threads.scad", "certified": True})
    r = _read(_tray(), [_thread()])
    assert r.value == "threads.scad" and r.data["threads"][0]["facets"] == 3


def test_kind_refusals_rule_threads_scad_out(monkeypatch):
    _reader(monkeypatch, {"certified": False, "no": "kind: the steps go the other hand"},
            {"certified": False, "no": "kind: no n of 25-50 steps the spikes onto spikes"})
    r = _read(_tray(), [_thread(), _thread()])
    assert r.value == R.UNDECIDED and r.ruled_out == ("threads.scad",) and "other hand" in r.evidence


def test_a_read_failure_rules_nothing_out(monkeypatch):
    _reader(monkeypatch, {"certified": False, "no": "kind: the steps go the other hand"},
            {"certified": False, "no": "read: 0 families holding a one-slab pair"})
    r = _read(_tray(), [_thread(), _thread()])
    assert r.value == R.UNDECIDED and r.ruled_out == () and r.because == R.TOO_LITTLE


def test_the_record_and_line_carry_it(monkeypatch):
    _reader(monkeypatch, {"generator": "threads.scad", "certified": True})
    t = booking.generator(_tray(), None, [_thread()])
    e = booking.generator_entry(t.case)
    assert e["value"] == "threads.scad"
    assert booking.generator_entry(_tray().case) is None


def test_a_thread_in_pieces_is_read_once_with_all_its_facets(monkeypatch):
    seen = []
    mod = types.ModuleType("mms2c.gen_threads_scad")
    mod.read_found = lambda mesh, thread, facets: seen.append((thread, list(facets))) or {"certified": False, "no": "read: x"}
    monkeypatch.setitem(sys.modules, "mms2c.gen_threads_scad", mod)
    h = _thread().model
    pieces = [SimpleNamespace(model=TH.Flank(h, [0.0, 4.0], [0.5, 5.0]), facets=[1, 2]),
              SimpleNamespace(model=None, facets=[9]),
              SimpleNamespace(model=TH.Flank(h, [0.5, 5.0], [1.0, 4.0]), facets=[3, 4])]
    r = _read(_tray(), pieces)
    assert len(seen) == 1 and seen[0][0] is h and seen[0][1] == [1, 2, 3, 4]
    assert r.data["threads"][0]["features"] == [0, 2] and r.data["threads"][0]["facets"] == 4


def test_the_exporter_matches_by_name_whatever_version(monkeypatch):
    _reader(monkeypatch, {"generator": "threads.scad", "certified": True}, {"generator": "threads.scad", "certified": True})
    assert _read(_tray("OpenSCAD 2021.01 or 2026 (CGAL backend)"), [_thread()]).value == "threads.scad"
    assert _read(_tray("OpenSCAD 2026 snapshot"), [_thread()]).value == "threads.scad"
    assert _read(_tray("OpenSCADish"), [_thread()]).value == R.NOT_READ


def test_a_full_exporter_reading_does_not_start_it(monkeypatch):
    # (2026-12-16: the route's full exporter reading (OpenSCAD where the header said
    # nothing) must not start the generator reading; it keys on the header's exporter alone)
    _reader(monkeypatch, {"certified": True, "generator": "threads.scad"})
    a = R.Asker(lambda k: R.Reading("OpenSCAD", "full"), ("exporter",), ("exporter",))
    file = R.Case("file", "f.stl", readings={"exporter": R.Reading(R.UNDECIDED, "header")}, ask=a)
    assert file.reading("exporter", ask=True).value == "OpenSCAD"
    tray = R.REGISTRY.pull(R.Case("body", "body 1", parent=file))
    assert _read(tray, [_thread()]).value == R.NOT_READ
