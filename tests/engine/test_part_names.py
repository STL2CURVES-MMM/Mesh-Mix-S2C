"""(2026-12-28; DESIGN_PART_NAMES, standing on): two parts of a split 3MF project whose
names differ only in capitals are saved to two files, since Windows and macOS take such names for one."""
import os

import pytest

import mms2c  # noqa: F401
from mmm import pipeline as mpipe


@pytest.fixture(params=[True, False], ids=["on", "off"])
def cured(request, monkeypatch):
    monkeypatch.setattr(mpipe, "PART_NAMES", request.param)
    return request.param


def _named(folder, names, used=None):
    used = set() if used is None else used
    return [mpipe._part_output_path(str(folder / "case.step"), n, used) for n in names]


def test_names_that_differ_in_capitals_get_files_of_their_own(tmp_path, cured):
    paths = _named(tmp_path, ["Lid", "lid", "LID", "Base"])
    assert [os.path.basename(p) for p in paths] == (["case - Lid.step", "case - lid (2).step", "case - LID (3).step", "case - Base.step"] if cured else
                                                    ["case - Lid.step", "case - lid.step", "case - LID.step", "case - Base.step"])
    for k, p in enumerate(paths):
        with open(p, "w") as fh:
            fh.write(str(k))
    if cured:
        assert [open(p).read() for p in paths] == ["0", "1", "2", "3"]        # (each part's file is still its own)
    elif os.path.exists(tmp_path / "CASE - LID.STEP"):          # (a disk that doesn't tell them apart: the first was written over)
        assert open(paths[0]).read() == "2"


def test_a_file_the_caller_named_is_kept_too(tmp_path, cured):
    given = str(tmp_path / "Case - Lid.step")
    (got,) = _named(tmp_path, ["lid"], {given})
    assert os.path.basename(got) == ("case - lid (2).step" if cured else "case - lid.step")


def test_other_names_come_out_as_before(tmp_path, monkeypatch):
    names = ["Lid", "Lid", "Lid (2)", "Bracket: left", "Bracket- left", "Ö", "x" * 120, "x" * 130, " . ", "Part"]
    got = []
    for on in (False, True):
        monkeypatch.setattr(mpipe, "PART_NAMES", on)
        got.append(_named(tmp_path, names))
    assert got[0] == got[1] and len(set(got[1])) == len(names)
