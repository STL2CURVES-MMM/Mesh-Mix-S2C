"""A limit's name says how many of the file's floors it is. "The file's limit" meant 4 in one place, 8 in another and 2
in a third; the old names stay for scripts outside the engine, and nothing in it may use them."""
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

import mms2c
from mmm import cad, precision

SRC = Path(mms2c.__file__).parent
OLD = {r"\.limit\(\)": "limit_e_or_scatter()", r"\bFILE_LIMIT_K\b": "J_FLOORS", r"\b(precision|_P|_prec)\.K\b": "E_FLOORS, or FORMAT_STEPS for joining points",
       r"\._?file_limit\b": "edge_limit (2 floors) or limit_e_or_scatter"}
KEEPS = {"judge.py": "one commit of it is pinned for the benchmark", "precision.py": "holds the old names"}


def code(path):
    """Its lines without comments and without what stands in quotes: a note may tell of an old name."""
    text = re.sub(r'(?s)""".*?"""', lambda m: "\n" * m.group().count("\n"), path.read_text(encoding="utf-8"))
    return [(i, re.sub(r"#.*", "", re.sub(r"\"[^\"\n]*\"|'[^'\n]*'", "", line))) for i, line in enumerate(text.split("\n"), 1)]


def test_the_engine_uses_no_old_name():
    found = [f"{p.relative_to(SRC)}:{i} write {new}" for p in SRC.rglob("*.py") if p.name not in KEEPS for i, line in code(p)
             for old, new in OLD.items() if re.search(old, line)]
    assert not found, "a limit under its old name, which didn't say its factor: " + "; ".join(found[:8])


def test_each_limit_is_its_factor_of_the_floor():
    p = precision.MeshPrecision("made", 1e-6, 1e-6, True, None, [], 0)
    assert precision.E_FLOORS == 4 and precision.J_FLOORS == 8 and p.floor() == 1e-6
    assert p.limit_e_or_scatter() == p.limit() == pytest.approx(4e-6) and p.limit_j() == pytest.approx(8e-6)
    p.seen_q25 = 5e-6                                                  # (the flats scatter more than the file: E gives way to them, J doesn't)
    assert p.limit_e_or_scatter() == pytest.approx(2e-5) and p.limit_j() == pytest.approx(8e-6)


def test_the_edge_limit_is_two_floors_and_says_so(monkeypatch):
    monkeypatch.delenv("DESIGN_LIMIT_FLOORS", raising=False)
    s = SimpleNamespace(precision=precision.MeshPrecision("made", 1e-6, 1e-6, True, None, [], 0))
    assert cad.Segmenter._assembly_limit(s) == pytest.approx(2e-6) and cad._edge_floors() == "2 floors"
    monkeypatch.setenv("DESIGN_LIMIT_FLOORS", "3")
    assert cad.Segmenter._assembly_limit(s) == pytest.approx(3e-6) and cad._edge_floors() == "3 floors"
