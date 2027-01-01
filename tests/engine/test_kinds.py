"""One test over the table of kinds (mms2c/kinds.py): every entry is told from a mesh that
looks like it, isn't read on another kind's mesh, lays its cart, never on "undecided", asks for what its reader can say, and has its
column. And what the table makes: the carts, the booking, a region's tray, the record's columns."""
import os
import re
from pathlib import Path

import numpy as np
import pytest

import mms2c
from mms2c import booking, kinds as K, route as R
from mmm import meshio, precision

from kinds_made import MADE, blocks, dome, drum

ON = {R.ROUTE_SWITCH: "on"}
TOLD = [k for k in K.KINDS if k.tools or k.measure]         # (told from a mesh here: a named kind without either is not)
SRC = Path(mms2c.__file__).parent.parent      # engine/, with both packages


def read(V, F, tol, env=ON, **kw):
    """The body's tray after every reading the engine makes of it: the file's precision, then the kinds read after the features."""
    case = R.Case("file", "made", {"precision": booking.precision_reading(precision.read_file(V[F].reshape(-1, 3)))}).child("body", "body 1")
    return booking.after_features(R.REGISTRY.pull(case, env=env), [meshio.Shell(V, F)], tol, tol, None, "body 1", **kw)


@pytest.mark.parametrize("sentences", ["by what a user can act on", "as before"])
@pytest.mark.parametrize("kind", TOLD, ids=lambda k: k.name)
def test_a_kind_is_told_and_its_cart_laid(monkeypatch, kind, sentences):
    """(sentences: with DESIGN_COARSE_SIDES, DESIGN_PRINT_COARSER and DESIGN_NAMES_SURER, and without; whichever way they stand)"""
    monkeypatch.setattr(K, "COARSE_SIDES", sentences != "as before")
    monkeypatch.setattr(K, "PRINT_COARSER", sentences != "as before")
    monkeypatch.setattr(K, "SURER", sentences != "as before")
    assert kind.name in MADE, "give tests/engine/kinds_made.py a made mesh of it and one that looks like it and isn't"
    made, alike = (read(*make()) for make in MADE[kind.name])
    laid = bool(kind.tools) and kind.state == "adopted"
    assert (kind.name in made.carts) is laid and all((t in made.laid) is laid for t in kind.tools), made.report()
    assert R._indicated(kind.needs, made.case)[0] and kind.column in K.columns(made.case)
    assert kind.name not in alike.carts and not R._indicated(kind.needs, alike.case)[0], alike.report()
    says = kind.said(K._Seen(made.case), kind.says) if kind.said else kind.says
    assert says and says in K.told(made.case) and not {says, kind.says} & set(K.told(alike.case))
    assert sentences != "as before" or says == kind.says


@pytest.mark.parametrize("kind", TOLD, ids=lambda k: k.name)
def test_no_other_kinds_mesh_reads_as_this_one(kind):
    for other in TOLD:
        if other.name != kind.name and other.name not in kind.overlaps:
            t = read(*MADE[other.name][0]())
            assert not R._indicated(kind.needs, t.case)[0], f"a mesh made as {other.name!r} reads as {kind.name!r} too: an overlap to state"


@pytest.mark.parametrize("kind", K.KINDS, ids=lambda k: k.name)
def test_an_entry_is_whole(kind):
    g = R.REGISTRY
    assert kind.column in K.COLUMNS and kind.says.endswith(".") and kind.read in K.MOMENTS and kind.state in R.STATES
    g._answerable(kind.name, kind.needs)                               # (a reading and answers that exist)
    for r in (R.Reading(R.UNDECIDED), R.Reading(R.NOT_READ)):
        assert kind.needs and not R._indicated(kind.needs, R.Case("body", "b", {f: r for f in kind.needs}))[0]
    assert (kind.read == K.BY_A_READER) == (kind.measure is None)
    if kind.measure is not None:
        assert kind.reads in kind.needs and set(g._filled()._fields[kind.reads].answers) == set(kind.answers)
    assert all(o in K.KIND and kind.name in K.KIND[o].overlaps for o in kind.overlaps), "an overlap is stated on both entries: each names the other in `overlaps`"
    text = "\n".join(p.read_text(encoding="utf-8") for p in SRC.rglob("*.py"))
    for tool in kind.tools:
        assert not g.instruments[tool].routed or re.search(r'has\("' + tool + r'"\)', text), f"nothing in the engine asks for {tool}"
    assert (kind.name in g.carts) == bool(kind.tools)
    if kind.tools:
        c = g.carts[kind.name]
        assert (c.needs, c.adds, c.state) == (kind.needs, kind.tools, kind.state)


def test_a_measurement_that_fails_reads_nothing(monkeypatch):
    """(outside a strict run, where faults.caught stops it)"""
    monkeypatch.delenv("MM_S2C_STRICT", raising=False)
    def broken(b):
        raise ValueError("planted")
    k = K.Kind("planted", "block", "x.", needs={"rounding": (K.ROUNDED_WHOLE,)}, read=K.AFTER_FEATURES, reads="rounding", measure=broken)
    t = read(*MADE["digit-rounded file"][0](), kinds=(k,))
    assert t.case.get("rounding") == R.NOT_READ and "ValueError" in t.case.reading("rounding").evidence


def test_the_record_names_the_columns_and_reads_nothing_for_them():
    asked = []
    a = R.Asker(lambda k: asked.append(k), ("exporter", "remesh", "mesh"))
    case = R.Case("body", "b", {"precision": R.Reading("6 significant digits"), "chords": R.Reading(K.CHORDS_PAST)}, None, a)
    assert K.columns(case) == ["scad", "dig"] and asked == []
    assert K.columns(R.Case("file", "f", {"exporter": R.Reading("OpenSCAD 2021.01")})) == ["scad"]
    assert K.columns(R.Case("file", "f")) == []
    rec = {}
    t = read(*MADE["chords past the fit tolerance"][0]())
    booking.later_record(rec, 0, t)
    assert "scad" in rec["later"][0]["columns"] and rec["later"][0]["read"]["chords"][0] == K.CHORDS_PAST
    assert set(rec["later"][0]["read"]) == {k.reads for k in K.measured(K.AFTER_FEATURES)}
    # (a kind that is only named is in the record and not told to the user)
    assert K.told(R.Case("file", "f", {"exporter": R.Reading("OpenSCAD 2021.01")})) == []


def test_blocks_are_told_by_their_stairs():
    """(a plain cube on a grid, and one cube of two triangles a side, have the squares and no stairs)"""
    for full in (np.ones((6, 6, 6)), np.ones((1, 1, 1))):
        half, tread, _ = K._treads(*blocks(full, 2.0))
        assert half == 1.0 and tread == 0.0
    full = np.ones((20, 4, 20), bool)
    for i in range(20):
        full[i, :, 20 - i:] = False                                    # (one long flight of stairs, and flat sides)
    half, tread, h = K._treads(*blocks(full, 0.25))
    assert half == 1.0 and h == 0.25 and tread > 0.1
    assert K._treads(np.zeros((0, 3)), np.zeros((0, 3), int)) == (0.0, 0.0, 0.0)


# ---- a kind read for a region: no such kind is in the table yet, so the test brings one of its own

def _worst_bend(r):
    """The region's largest bend between two of its triangles, in degrees."""
    T = r.V[r.F]
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    n /= np.linalg.norm(n, axis=1)[:, None]
    at = {}
    for i, f in enumerate(r.F):
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            at.setdefault((min(a, b), max(a, b)), []).append(i)
    b = max((float(np.degrees(np.arccos(np.clip(n[p[0]] @ n[p[1]], -1, 1)))) for p in at.values() if len(p) == 2), default=0.0)
    return R.Reading("rough", f"bends of {b:.1f} degrees") if b > 10 else R.Reading("even", f"bends of {b:.1f} degrees")


def test_a_kind_is_read_for_a_region_and_its_tool_laid_there_alone():
    """A block with a dome: noise on the dome, none on the flats. The tool is laid on the dome's region only; the body's tray and the
    flat's stay as they were, and the region still sees what is known of its body."""
    rough = K.Kind("rough area", "scan", "Part of this mesh is noisy.", needs={"surface": ("rough",)}, read=K.PER_REGION,
                   tools=("smooth_over",), state="adopted", reads="surface", answers=("rough", "even"), measure=_worst_bend)
    g = R.Registry()
    g.field("surface", rough.answers)
    g.field("precision", ("float32, rounded to nearest",))
    g.instrument("smooth_over", "freeform", "a surface through the noise", state="adopted", needs=rough.needs)
    g.cart(rough.name, needs=rough.needs, adds=rough.tools, state=rough.state)
    V, F = dome(24)
    top = np.arange(24 * 24)
    V = V.copy()
    V[top, 2] += np.random.default_rng(3).normal(0, 0.15, len(top))
    on_top = np.isin(F, top).all(1)
    body = g.pull(R.Case("body", "body 1", {"precision": R.Reading("float32, rounded to nearest")}), env=ON)
    noisy = booking.region(body, "region 1", V, F[on_top], kinds=(rough,))
    flat = booking.region(body, "region 2", V, F[-10:], kinds=(rough,))
    assert noisy.has("smooth_over") and rough.name in noisy.carts and noisy.case.level == "region"
    assert not flat.has("smooth_over") and not body.has("smooth_over") and body.carts == [R.GENERAL]
    assert noisy.case.get("precision") == "float32, rounded to nearest"
    assert K.columns(noisy.case, (rough,)) == ["scan"] and K.columns(body.case, (rough,)) == []
    with R.working_from(noisy):
        assert R.has("smooth_over")
    back = R.Tray.from_state(noisy.state(), g, env=ON)                   # (to a worker and back)
    assert back.has("smooth_over") and back.case.get("surface") == "rough"
    clean_V, clean_F = dome(24)                                            # (the look-alike: the same dome without noise)
    assert not booking.region(body, "region 1", clean_V, clean_F[on_top], kinds=(rough,)).has("smooth_over")


def test_no_kind_for_a_region_costs_nothing():
    t = R.REGISTRY.pull(R.Case("body", "b"), env=ON)
    assert K.measured(K.PER_REGION) == [] and booking.region(t, "region 1", None, None) is t


def test_the_coarse_sentence_asks_about_flat_sides_only_with_its_switch():
    import os
    import subprocess
    import sys
    code = "from mms2c import kinds as K; print([k.says for k in K.KINDS if k.name == K._COARSE][0])"
    said = {}
    for on in ("0", "1"):
        env = dict(os.environ, DESIGN_COARSE_ASKS=on)
        said[on] = subprocess.run([sys.executable, "-E", "-s", "-c", code], env=env, capture_output=True, text=True, check=True,
                                  cwd=SRC).stdout.strip()
    assert said["0"] == "Any curve in this mesh is coarse: its triangles cut across it by more than the usual allowance."
    assert "true rounds" in said["1"] and "flat sides" in said["1"] and said["1"].endswith(".")


def _prism(n, r=10.0, h=8.0, turn=0.1, arc=360.0):
    """A closed prism of n sides (arc under 360: a slab whose one end is an arc of n strips, as a fillet is meshed)."""
    a = np.radians(turn) + np.radians(arc) * np.arange(n if arc >= 360 else n + 1) / n
    P = np.c_[r * np.cos(a), r * np.sin(a)]
    if arc < 360:
        P = np.vstack([P, [[-3 * r, P[-1, 1]], [-3 * r, P[0, 1]]]])
    m = len(P)
    V = np.vstack([np.c_[P, np.zeros(m)], np.c_[P, np.full(m, h)]])
    F = [(i, (i + 1) % m, m + (i + 1) % m) for i in range(m)] + [(i, m + (i + 1) % m, m + i) for i in range(m)]
    F += [(0, i + 1, i) for i in range(1, m - 1)] + [(m, m + i, m + i + 1) for i in range(1, m - 1)]
    return V, np.array(F)


@pytest.mark.parametrize("sides, says", [(10, "10"), (12, "12"), (16, "16"), (17, None), (24, None), (60, None)])
def test_the_coarse_sentence_goes_by_the_sides_of_a_full_round(monkeypatch, sides, says):
    monkeypatch.setattr(K, "COARSE_SIDES", True)
    t = read(*_prism(sides), tol=1e-4)
    assert t.case.reading("chords").data["rounds"] == [sides]
    got = [s for s in K.told(t.case) if "flat sides" in s]
    assert got == [] if says is None else len(got) == 1 and f"only {says} flat sides" in got[0] and got[0].endswith(".")


def test_a_fillet_of_a_few_strips_is_no_full_round(monkeypatch):
    monkeypatch.setattr(K, "COARSE_SIDES", True)
    t = read(*_prism(6, arc=180.0), tol=1e-4)
    assert t.case.get("chords") == K.CHORDS_PAST and t.case.reading("chords").data["rounds"] == [] and not K.told(t.case)


def test_two_rounds_are_told_in_one_sentence(monkeypatch):
    monkeypatch.setattr(K, "COARSE_SIDES", True)
    (V, F), (W, G) = _prism(10), _prism(14)
    t = read(np.vstack([V, W + [40.0, 0.0, 0.0]]), np.vstack([F, G + len(V)]), tol=1e-4)
    assert [s for s in K.told(t.case) if "only 10 to 14 flat sides" in s]


def test_the_sag_is_the_same_with_its_rounds_asked():
    from mms2c.casesag import sag
    for n in (5, 12, 40):
        V, F = _prism(n)
        rounds = []
        assert sag(V, F, rounds) == sag(V, F) and rounds == ([n] if n > 9 else rounds)


@pytest.mark.parametrize("digits, size, told", [("%.3f", 100.0, True), ("%.6g", 100.0, True), ("%.12e", 100.0, False), ("%.5f", 3000.0, False)])
def test_the_rounded_sentence_only_where_the_print_is_coarser_than_32_bits(monkeypatch, digits, size, told):
    monkeypatch.setattr(K, "PRINT_COARSER", True)
    V, F = _prism(90, r=size, h=size)
    t = read(np.array([float(digits % x) for x in V.ravel()]).reshape(-1, 3), F, tol=1e-9)
    assert K._digits(t.case.get("precision")), t.report()              # (it is read as a print in each of the four)
    assert any("arrived with rounded numbers" in s for s in K.told(t.case)) is told
    monkeypatch.setattr(K, "PRINT_COARSER", False)
    assert any("arrived with rounded numbers" in s for s in K.told(t.case))


def test_without_the_switches_nothing_is_added_to_the_record(monkeypatch):
    monkeypatch.setattr(K, "COARSE_SIDES", False)
    monkeypatch.setattr(K, "PRINT_COARSER", False)
    c = read(*_prism(12), tol=1e-4).case
    assert not {"off"} & set(c.reading("precision").data) and not {"rounds", "top"} & set(c.reading("chords").data)


# (what the base 587a6aa1 answers: volume-room took the reading apart and the sentence's switch asks it for more; neither may move it)
SAG_TODAY = {5: (0.0, 0), 12: (0.33879333779300236, 12), 16: (0.19152947576010534, 16), 40: (0.03081081484323736, 40)}


@pytest.mark.parametrize("sides", SAG_TODAY)
def test_the_sag_answers_as_before_it_was_taken_apart(sides):
    from mms2c.casesag import sag
    V, F = _prism(sides)
    got, bends = sag(V, F)
    assert bends == SAG_TODAY[sides][1] and got == pytest.approx(SAG_TODAY[sides][0], rel=1e-9)
    rounds = []
    assert sag(V, F, rounds) == (got, bends) and rounds == ([sides] if sides > 9 else [])


def test_the_lists_order_and_a_rounds_sides_are_both_told(monkeypatch):
    from mms2c.identify import listorder as LO
    monkeypatch.setattr(LO, "ON", True)
    monkeypatch.setattr(K, "COARSE_SIDES", True)
    case = R.Case("file", "made", {"list_order": R.Reading(LO.FUSION)}).child("body", "body 1")
    V, F = _prism(12)
    c = booking.after_features(R.REGISTRY.pull(case, env=ON), [meshio.Shell(V, F)], 1e-4, 1e-4, None, "body 1").case
    said = K.told(c)
    assert len(said) == 2 and "only 12 flat sides" in said[0] and said[1] == LO.SAYS[LO.FUSION]
