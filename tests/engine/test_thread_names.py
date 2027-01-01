"""A found thread said in words (threadnames.py, DESIGN_THREAD_NAMES)."""
import math

import numpy as np
import pytest

import mms2c  # noqa: F401
from mms2c import merged, threadnames as N
from mmm import pipeline, stepio

IN = 25.4


def thread(major, pitch, starts=1, angle=60.0, depth=0.6134, outside=True, length=None, **kw):
    return N.told(N.Thread(major, major - 2 * depth * pitch, pitch * starts, starts, True, outside, length or 10 * pitch * starts, angle, **kw))


@pytest.mark.parametrize("size, major, pitch, kw", [
    ("M8 x 1.25", 8, 1.25, {}), ("M8 x 1.25", 8.016, 1.25, {}), ("M8 x 1", 8, 1, {}), ("M2.5 x 0.45", 2.5, .45, {}), ("M3.5 x 0.6", 3.5, .6, {}),
    ("M5 x 0.8", 5, .8, {}), ("#10-32 UNF", 4.826, IN / 32, {}), ("1/4-20 UNC", 6.35, 1.27, {}), ("M8 x 1.25", 7.866, 1.25, {}),
    ("M20 x 2.5", 20.1, 2.5, dict(outside=False)), ("G 1/2", 20.955, IN / 14, dict(angle=55, depth=.64)),
    ("3/4-14 NPT", 26.7, 1.814, dict(taper=.0625, depth=.7)), ("R 1/2", 21.1, IN / 14, dict(taper=.0625, angle=55, depth=.64)),
    ("Tr8 x 2", 8, 2, dict(angle=30, depth=.5, starts=4, land=.36)), ("1/2-10 Acme", 12.7, 2.54, dict(angle=29, depth=.5))])
def test_a_standard_size_is_told(size, major, pitch, kw):
    t = thread(major, pitch, **kw)
    assert t.size == size and t.standard and not t.off_size and t.words.startswith(size + ",")


def test_the_words():
    assert thread(8, 1.25, length=16).words == "M8 x 1.25, right-hand, outside, 16 mm long"
    assert thread(10, 1.5, starts=2, length=20).words == "M10 x 1.5, two starts (lead 3 mm), right-hand, outside, 20 mm long"
    t = thread(7.5, 1.25, length=16)
    assert t.words == "M8 x 1.25, drawn 0.5 mm thinner than that size, right-hand, outside, 16 mm long" and t.plain_diameter == 7.5


@pytest.mark.parametrize("major, pitch, kw", [
    (16, 3, dict(angle=30, depth=.5)), (16, 3, dict(angle=90)), (16, 2, dict(angle=0, depth=.5)), (28, 3, {}), (8, 1.25, dict(angle=None)),
    (20, 4, dict(angle=30, depth=.5, land=0)), (8, 1.25, dict(depth=.1)), (30, 1.814, dict(taper=.2))])
def test_no_size_is_invented(major, pitch, kw):
    t = thread(major, pitch, **kw)
    assert t.standard is None and t.size == f"diameter {N._num(major)} mm x pitch {N._num(pitch)} mm"


def test_two_answers_are_told_as_two():
    # under a turn and a half long, a #3-56 and an M2.5 can't be told apart
    t = thread(2.508, .452, length=.5)
    assert t.standard is None and sorted(t.could_be) == ["#3-56 UNF", "M2.5 x 0.45"] and "could be" in t.words


def test_a_file_in_inches():
    t = thread(.25, .05, length=.5, unit="in")
    assert t.words == "1/4-20 UNC, right-hand, outside, 0.5 in long" and abs(t.plain_diameter - .25) < 1e-9


def test_the_plain_diameter():
    assert thread(8.016, 1.25).plain_diameter == 8
    assert abs(thread(8, 1.25, outside=False, depth=.5413).plain_diameter - 6.647) < 1e-3       # (ISO 724's D1 of an M8)


class _Model:
    k = zref = 0.0
    inside = True
    arcs = curves = ()

    def __init__(self, starts=1, right=True):
        P, one = 1.5469, [(0, 3.2), (.65, 4), (.75, 4), (1.4, 3.2)]
        self.lead, self.a, self.d = P * starts, np.zeros(3), np.array([0, 0, 1.0])
        self.profile = np.array([(z + j * P, r) for j in range(starts) for z, r in one] + [(P * starts, 3.2)])
        self.pitch = (1 if right else -1) * self.lead / 2 / math.pi


def test_the_numbers_of_a_model():
    t = N.of_model(_Model(3, right=False), np.array([[4, 0, 1.0], [4, 0, 13]]))
    assert (t.starts, t.right, t.length, t.major) == (3, False, 12, 8) and abs(t.pitch - 1.5469) < 1e-9
    assert abs(t.angle - 2 * math.degrees(math.atan(.65 / .8))) < 1e-6


class _Report:
    def __init__(self):
        self.lines = []

    def log(self, m):
        self.lines.append(m)
    warn = log


def test_the_names_reach_the_step_file_and_nothing_else_changes(tmp_path):
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
    path = str(tmp_path / "rod.step")
    stepio.write_step(BRepPrimAPI_MakeCylinder(4.0, 16.0).Shape(), path)
    before = stepio.volume(stepio.read_step(path))
    t = N.told(N.Thread(8, 6.5, 1.25, length=16, angle=60, axis=([0, 0, 0], [0, 0, 1]), ends=(0, 16)))
    assert N.into_step(path, [t]) == t.faces == 1
    text = open(path).read()
    assert text.count("ADVANCED_FACE('M8 x 1.25 crest'") == 1 and "MANIFOLD_SOLID_BREP('part with thread M8 x 1.25'" in text
    assert stepio.is_valid(stepio.read_step(path)) and stepio.volume(stepio.read_step(path)) == before
    # another rod, beside the thread's axis: not the thread's
    t.axis, t.faces = ([5, 0, 0], [0, 0, 1]), 0
    assert N.into_step(path, [t]) == 0


def test_a_part_drawn_in_inches_and_read_as_mm():
    t = thread(.25, .05, length=.5)
    assert t.standard is None and "a 1/4-20 UNC if the file was drawn in inches" in t.words


def test_a_tapers_crest_is_told_from_its_flanks(tmp_path):
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCone
    path = str(tmp_path / "cone.step")
    stepio.write_step(BRepPrimAPI_MakeCone(13.0, 13.35, 11.2).Shape(), path)
    t = N.told(N.Thread(26.7, 24.4, IN / 14, length=11.2, angle=60, taper=.0625, axis=([0, 0, 0], [0, 0, 1]), ends=(0, 11.2)))
    assert N.into_step(path, [t]) == 1 and "ADVANCED_FACE('3/4-14 NPT crest'" in open(path).read()


def test_a_plain_rod_is_never_given_in_silence():
    rep = _Report()
    t = thread(8, 1.25, length=16)
    assert N.result([t], "plain", rep)["given"] == "real" and "could not be made here" in rep.lines[0]
    N.gave(t, 8.0)
    got = N.result([t], "plain", rep)
    assert got["given"] == "plain" and got["found"][0]["hand"] == "right" and "plain rod of 8 mm" in rep.lines[1]


def test_the_choice_is_not_offered_unless_its_switch_says_so(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(N, "ON", True)
    monkeypatch.setattr(N, "CHOICE", False)
    with pytest.raises(SystemExit):
        merged.main([str(tmp_path / "x.stl"), "--threads", "plain"])
    assert "--threads" in capsys.readouterr().err


def test_the_choice_reaches_the_conversion(monkeypatch, tmp_path):
    monkeypatch.setattr(N, "ON", True)
    monkeypatch.setattr(N, "CHOICE", True)
    seen = {}
    monkeypatch.setattr(merged, "convert_file", lambda *a: seen.update(base=a[5]) or {"valid": True})
    merged.main([str(tmp_path / "x.stl"), "--threads", "plain"])
    assert N.wanted(seen["base"]) == "plain" and N.wanted(pipeline.Options(**seen["base"].__dict__)) == "plain"
