"""Whose order a file's triangles are listed in (mms2c/identify/listorder.py; DESIGN_LIST_ORDER, off): the rule
on strips made in each program's way, where it gives no answer, that it is asked only for a file whose exporter stays open, that no tool
may be chosen on it and no other reading feels it, and that the user reads only what is true of a changed copy too."""
import re
import struct
from pathlib import Path

import numpy as np
import pytest

import mms2c
from mms2c import booking, kinds as K, route as R
from mms2c.identify import listorder as LO, verdict as VD

SRC = Path(mms2c.__file__).parent


def strips(order, rows=12, cols=40):
    """A wavy sheet in strips, one a row; the triangles' first corners as Fusion or Onshape would turn them."""
    x, y = np.meshgrid(np.arange(cols, dtype=float), np.arange(rows + 1, dtype=float))
    x, y = x + 0.013 * x ** 2, 4 * y + 0.37 * y ** 2          # (uneven, so that no mesher's even spacing is read into it)
    P = np.stack([x, y, 2 * np.sin(x / 7.3) * np.cos(y / 3.1)], 2)
    T = []
    for r in range(rows):
        s = np.stack([P[r], P[r + 1]], 1).reshape(-1, 3)       # (the strip's corners, side to side)
        for k in range(len(s) - 2):
            a, b, c = s[k:k + 3]
            if order == "Fusion":
                T.append((a, b, c) if k % 2 == 0 else (b, a, c))            # (always begins with the edge shared with the last one)
            else:
                T.append((a, b, c) if k % 2 == 0 else (a, c, b))
    return np.array(T)


def write(path, T, header=b""):
    rec = np.zeros(len(T), np.dtype([("n", "<f4", 3), ("p", "<f4", (3, 3)), ("a", "<u2")]))
    rec["p"] = T
    path.write_bytes(header.ljust(80, b"\0") + struct.pack("<I", len(T)) + rec.tobytes())
    return str(path)


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setattr(LO, "ON", True)


@pytest.mark.parametrize("who, says", [("Fusion", LO.FUSION), ("Onshape", LO.ONSHAPE)])
def test_each_programs_strips_are_told(who, says):
    T = strips(who)
    got, how, data = LO.read(T)
    assert got == says and data["near"] > 0.9, how
    assert "not whether it was changed" in how
    # (some triangles taken out, or the whole part turned: the list is still the first writer's)
    assert LO.read(np.delete(T, np.arange(30, 60), axis=0))[0] == says
    assert LO.read(T[:, :, [1, 2, 0]])[0] == says


def test_no_answer_where_nothing_shows_it():
    T = strips("Fusion")
    assert LO.read(T[np.random.default_rng(0).permutation(len(T))])[0] is None      # (not in strips)
    assert LO.read(T[:LO.FEWEST - 1])[0] is None and LO.read(T[:0])[0] is None       # (too few)
    assert LO.read(np.roll(T, 1, axis=1))[0] is None                                 # (strips, turned in no way we know)
    a = np.round(np.stack([np.cos(np.arange(41) * .1), np.sin(np.arange(41) * .1), np.zeros(41)], 1), 9)
    got, how, _ = LO.read(np.array([[np.zeros(3), a[k], a[k + 1]] for k in range(40)]))
    assert got is None, how                                                          # (one pair alone: the second is no commoner than the third)


def test_only_the_first_triangles_are_read(monkeypatch):
    monkeypatch.setattr(LO, "MOST", 300)
    T = strips("Onshape")
    got, _, data = LO.read(np.concatenate([T, T[::-1]]))
    assert got == LO.ONSHAPE and data["triangles"] == 300 and data["of"] == 2 * len(T)


def test_asked_only_where_the_exporter_stays_open(tmp_path, on):
    T = strips("Fusion")
    plain, signed = write(tmp_path / "a.stl", T), write(tmp_path / "b.stl", T, b"STLB ATF 14.8.0.2 COLOR=")
    rd = VD.Reader(plain)
    f = rd.field("list_order")
    assert rd.field("exporter")["value"] == VD.UNDECIDED and f["value"] == LO.FUSION, f
    assert VD.Reader(signed).field("exporter")["value"] == "Fusion"
    f = VD.Reader(signed).field("list_order")
    assert f["value"] == VD.NOT_READ and "Fusion" in f["evidence"]
    assert VD.read(plain)["file"]["list_order"]["value"] == LO.FUSION


@pytest.mark.parametrize("first", ["exporter_header", "exporter", "list_order"])
def test_the_signatures_column_holds_signatures_only(tmp_path, on, monkeypatch, first):
    """The header's reading is the header's own, whatever was asked before: a name told from the triangles never stands there."""
    from mms2c.identify import exporter as FP
    monkeypatch.setattr(FP, "geometry_verdict", lambda g: ([("Fusion", 0.9)], ["planted"]))
    T = strips("Fusion")
    for header, says in ((b"", VD.UNDECIDED), (b"STLB ATF 14.8.0.2 COLOR=", "Fusion")):
        rd = VD.Reader(write(tmp_path / "a.stl", T, header))
        rd.field(first)
        assert rd.field("exporter_header")["value"] == says and rd.field("exporter")["value"] == "Fusion"
        assert rd.field("exporter_header")["value"] == says


@pytest.mark.parametrize("names", [True, False])
def test_headers_of_kernels_and_mesh_editors(tmp_path, monkeypatch, names):
    from mms2c.identify import exporter as FP
    monkeypatch.setattr(FP, "HEADER_NAMES", names)
    f = VD.Reader(write(tmp_path / "a.stl", strips("Fusion"), b"STLB ASM 223.0.1.1000 COLOR=")).field("exporter_header")
    assert f["value"] == (FP.ASM if names else VD.UNDECIDED)
    for head, who in ((b"Exported from Blender-2.92.0", "Blender"), (b"VCG", "MeshLab"), (b"MESHMIXER-STL-BINARY-FORMAT-----", "Meshmixer")):
        f = VD.Reader(write(tmp_path / "b.stl", strips("Fusion"), head)).field("exporter_header")
        assert f["value"] == VD.UNDECIDED and f["data"].get("saved_by") == (who if names else None)
        assert not names or "saved the file last" in str(f["data"]["evidence"])


def test_an_obj_is_not_read(tmp_path, on):
    """(its faces may have many sides, and our reader cuts them: the order would be ours)"""
    p = tmp_path / "a.obj"
    T = strips("Fusion")
    p.write_text("".join(f"v {x} {y} {z}\n" for x, y, z in T.reshape(-1, 3).tolist()) +
                 "".join(f"f {3 * i + 1} {3 * i + 2} {3 * i + 3}\n" for i in range(len(T))))
    assert VD.Reader(str(p)).field("list_order")["value"] == VD.NOT_READ


@pytest.mark.parametrize("switch", [True, False])
def test_the_case_and_the_user(tmp_path, monkeypatch, switch):
    """With the switch on the case holds the answer and the user reads a sentence that names no exporter; off, nothing is read or said."""
    monkeypatch.setattr(LO, "ON", switch)
    monkeypatch.setenv(R.ROUTE_SWITCH, "on")
    case = booking.file_case(write(tmp_path / "a.stl", strips("Onshape")), None)
    assert not case.reading("exporter").decided
    assert case.get("list_order") == (LO.ONSHAPE if switch else R.NOT_READ)
    body = R.Case.from_dict(case.as_dict()).child("body", "body 1")                  # (as a split part's process gets it)
    assert K.told(body) == ([LO.SAYS[LO.ONSHAPE]] if switch else [])
    assert K.columns(body) == [] and "Onshape" not in body.line()                    # (no column of the map: that is the owner's to say)


def test_the_words_hold_for_a_changed_copy():
    assert set(LO.SAYS) == set(LO.ANSWERS)
    for s in LO.SAYS.values():
        assert "listed the way" in s and not re.search(r"export|written|wrote|made (by|in|with)|from ", s, re.I)


# ---- what may not rest on it

def test_no_tool_or_cart_may_rest_on_it():
    """The engine's own fields: every way of asking is refused, with whatever other reading beside it, since none says "untouched"."""
    f = R.REGISTRY._filled()._fields
    assert f["list_order"].beside is not None and set(f["list_order"].answers) == set(LO.ANSWERS)
    g = R.Registry()
    g._fields = dict(f)
    for needs in ({"list_order": (LO.FUSION,)}, {"list_order": lambda v: v == LO.FUSION}, {"list_order": R.Not(LO.FUSION)},
                  {"list_order": LO.ANSWERS, "origin": ("primary",)}, {"list_order": (LO.ONSHAPE,), "remesh": ("1 primary-like",)}):
        with pytest.raises(R.UnknownReading, match="may not choose a tool by itself"):
            g.instrument("trusts_corners", "stage", "x", needs=needs)
        with pytest.raises(R.UnknownReading, match="may not choose a tool by itself"):
            g.cart("Fusion's files", needs=needs)
    assert not any("list_order" in x.needs for x in (*R.REGISTRY.instruments.values(), *R.REGISTRY.carts.values()))
    assert not any("list_order" in k.needs for k in K.KINDS)


def test_a_reading_that_says_untouched_lets_it_through():
    g = R.Registry()
    g.field("touched", ("untouched", "edited", "unlike any"))
    g.field("open", ("untouched",), whole=False)
    g.field("order", ("A", "B"), beside={"touched": ("untouched",), "open": ("untouched",)})
    g.instrument("ok", "stage", "x", needs={"order": ("A",), "touched": ("untouched",)})
    g.instrument("ok too", "stage", "x", needs={"order": ("A",), "touched": lambda v: v == "untouched"})
    for i, beside in enumerate(({}, {"touched": ("untouched", "edited")}, {"touched": R.Not("edited")}, {"touched": lambda v: v != "edited"},
                                {"open": lambda v: v == "untouched"})):
        with pytest.raises(R.UnknownReading, match="must ask for"):
            g.instrument(f"no {i}", "stage", "x", needs={"order": ("A",), **beside})


def test_no_other_reading_feels_the_order(tmp_path, monkeypatch):
    """Every other field of the file, the origin and the remesh among them, is the same with the switch off, on, and with a rule that lies."""
    p = write(tmp_path / "a.stl", strips("Fusion"))
    seen = []
    for sw, rule in ((False, LO.read), (True, LO.read), (True, lambda T: (LO.ONSHAPE, "planted", {}))):
        monkeypatch.setattr(LO, "ON", sw)
        monkeypatch.setattr(LO, "read", rule)
        rd = VD.Reader(p)
        rd.field("exporter")               # (read in full in every arm: the header's field gives the full reading's words from then on)
        order = rd.field("list_order")["value"]                                      # (first, so that a later field could see it)
        seen.append((order, repr({k: rd.field(k) for k in VD.CHEAP + VD.COSTLY if k != "list_order"})))
    assert [s[0] for s in seen] == [VD.NOT_READ, LO.FUSION, LO.ONSHAPE] and len({s[1] for s in seen}) == 1


def test_the_engine_reads_it_nowhere_else():
    """A tool could also ask the case itself, past the register: only these files name the reading or its module."""
    names = {p.relative_to(SRC).as_posix() for p in SRC.rglob("*.py") if re.search(r"list_order|listorder", p.read_text(encoding="utf-8"))}
    assert names == {"identify/listorder.py", "identify/verdict.py", "booking.py", "carts.py", "kinds.py"}
