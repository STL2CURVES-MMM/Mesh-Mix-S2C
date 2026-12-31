"""A part of a split 3MF project is told of as soon as it is finished (2026-12-29), so that a project stopped after 15 parts of 20 has shown 15. It was told
of only when all were done, since a later part's radii can change an earlier one's; with every part's radii read first (DESIGN_PARTS_FRONTS_FIRST) they
can't."""
import os

import pytest

import mms2c  # noqa: F401
from mms2c import merged
from mmm import pipeline, precision
from mmm.report import Reporter

from test_parts_mm import _project


class Order(Reporter):
    """Everything said, in order: ("part", place) or ("log", words)."""

    def __init__(self):
        super().__init__(quiet=True)
        self.order, self.parts = [], []

    def log(self, message):
        self.order.append(("log", message))

    warn = log

    def part(self, data):
        self.order.append(("part", data["part"]))
        self.parts.append(dict(data))


@pytest.fixture(autouse=True)
def one_at_a_time(monkeypatch):
    monkeypatch.setattr(merged, "PARTS_AT_ONCE", False)
    yield
    precision.set_file(None, pin=False)


def _convert(tmp_path, rep):
    outs = [str(tmp_path / f"p{k}.step") for k in (0, 1)]
    res = merged.convert_file(_project(tmp_path / "p.3mf"), outs[0], None, rep, preset="cad", base=pipeline.Options(split=True, part_outputs=outs, preset="cad"))
    return res, outs


def test_each_part_is_told_of_when_it_is_finished(tmp_path, monkeypatch):
    rep, there = Order(), []
    built = merged._one_part

    def one(src, dest, *a):
        got = built(src, dest, *a)
        if "_rims_read" not in got and got:
            there.append(len(rep.parts))        # (how many had been told of when this one was finished)
        return got

    monkeypatch.setattr(merged, "_one_part", one)
    res, outs = _convert(tmp_path, rep)
    assert there == [0, 1]                      # the first was told of before the second was finished
    assert sorted(p["part"] for p in rep.parts) == [0, 1] and all(os.path.exists(p["output"]) for p in rep.parts)
    assert [p["part"] for p in res["parts"]] == [0, 1] and [p["index"] for p in res["parts"]] == [0, 1]
    assert {p["name"] for p in rep.parts} == {p["name"] for p in res["parts"]}


def test_a_part_converted_again_is_told_of_again(tmp_path, monkeypatch):
    rep = Order()

    def again(jobs, outcomes, *a):
        got, seconds, e = outcomes[0]
        return [({**got, "faces": 99}, seconds, e)] + list(outcomes[1:])

    monkeypatch.setattr(merged, "_bridged_again", again)
    res, _ = _convert(tmp_path, rep)
    first = [p for p in rep.parts if p["part"] == 0]
    assert len(first) == 2 and first[-1]["faces"] == 99 and res["parts"][0]["faces"] == 99
    assert len([p for p in rep.parts if p["part"] == 1]) == 1


def test_where_a_later_part_can_still_change_one_nothing_is_told_early(tmp_path, monkeypatch):
    monkeypatch.setattr(merged, "PARTS_FRONTS_FIRST", False)
    monkeypatch.setattr(merged.convert.features_mod, "_bridging", lambda *a: True)
    rep, there, built = Order(), [], merged._one_part
    monkeypatch.setattr(merged, "_one_part", lambda *a: (built(*a), there.append(len(rep.parts)))[0])
    _convert(tmp_path, rep)
    assert there == [0, 0] and [p["part"] for p in rep.parts] == [0, 1]
