"""The case, the cart and the tray (mms2c/route.py): the undecided rule, the switch as the last word, an extra
instrument on demand, a region's fall-back on its body, and the trip to a worker as plain data."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from mms2c import route as R  # noqa: E402

ON = {R.ROUTE_SWITCH: "on"}


def _registry():
    g = R.Registry()
    g.instrument("digit_floor", "precision", "the floor of a file written with few digits",
                 needs={"precision": lambda v: "digits" in str(v)}, switch="X_DIGITS", state="adopted")
    g.instrument("lattice", "freeform", "freeform faces on the exporter's lattice",
                 needs={"exporter": ("Onshape", "Fusion")}, switch="X_LATTICE", state="trial")
    g.instrument("noise_fit", "surfaces", "a surface through noise", needs={}, switch="X_NOISE", on_demand=True)
    g.instrument("planned_tool", "surfaces", "not built", state="planned", on_demand=True)
    g.cart("parasolid", needs={"origin": ("primary",), "exporter": ("Onshape", "Fusion")}, adds=("lattice",),
           state="adopted")
    g.cart("smooth", adds=("noise_fit",), order=("quick cad", "freeform"), state="trial")
    return g


def _case(**kw):
    return R.Case.from_verdict({k: {"value": v, "evidence": "test"} for k, v in kw.items()})


def test_route_off_is_the_general_cart_only():
    g = _registry()
    t = g.pull(_case(origin="primary", exporter="Fusion", precision="6 digits"), env={})
    assert t.carts == [R.GENERAL] and not t.laid
    assert not t.has("lattice") and not t.has("digit_floor")


def test_an_adopted_cart_is_pulled_when_its_indication_is_met():
    g = _registry()
    t = g.pull(_case(origin="primary", exporter="Fusion", precision="float32"), env=ON)
    assert t.carts == [R.GENERAL, "parasolid"] and t.has("lattice") and not t.has("digit_floor")


def test_an_undecided_reading_never_indicates():
    g = _registry()
    t = g.pull(_case(origin=R.UNDECIDED, exporter="Fusion", precision="6 digits"), env=ON)
    assert t.carts == [R.GENERAL] and not t.has("lattice")
    assert ("cart left", "parasolid", "origin is undecided") in t.events
    assert t.has("digit_floor")           # (an adopted instrument with its own indication, which this case meets)
    assert "undecided: origin" in t.case.line()


def test_a_field_never_read_is_undecided():
    g = _registry()
    t = g.pull(_case(origin="primary"), env=ON)
    assert t.carts == [R.GENERAL]


def test_the_switch_has_the_last_word():
    g = _registry()
    case = _case(origin="primary", exporter="Fusion", precision="float32")
    assert not g.pull(case, env={**ON, "X_LATTICE": "0"}).has("lattice")
    assert g.pull(_case(origin=R.UNDECIDED), env={"X_LATTICE": "1"}).has("lattice")


def test_a_trial_cart_comes_only_when_asked_for():
    g = _registry()
    case = _case(origin="primary")
    assert "smooth" not in g.pull(case, env=ON).carts
    t = g.pull(case, forced=("smooth",), env={})
    assert t.carts == [R.GENERAL, "smooth"] and t.has("noise_fit")


def test_an_extra_instrument_is_called_for_and_noted():
    g = _registry()
    t = g.pull(_case(origin="primary"), env=ON)
    assert not t.has("noise_fit")
    assert t.call_for("noise_fit", "region 7 is noisy")
    assert t.has("noise_fit") and ("called for", "noise_fit", "region 7 is noisy") in t.events
    assert not t.call_for("lattice", "wanted")            # (not an instrument to call for)
    assert not t.call_for("planned_tool", "wanted")       # (not built)
    assert not g.pull(_case(), env={"X_NOISE": "0"}).call_for("noise_fit", "noisy")


def test_an_unknown_instrument_is_a_bug():
    with pytest.raises(KeyError):
        _registry().pull(_case(), env={}).has("no_such_tool")


def test_a_region_falls_back_on_its_body_and_its_file():
    f = _case(origin="primary", exporter="Fusion")
    b = f.child("body", "body 2", content="mostly curved")
    r = b.child("region", "region 7", mesh="scan")
    assert r.get("origin") == "primary" and r.get("content") == "mostly curved" and r.get("mesh") == "scan"
    assert not f.decided("mesh")
    with pytest.raises(AssertionError):
        r.child("body", "wrong way")


def test_a_finding_amends_the_case_without_changing_it():
    f = _case(origin="primary")
    g = f.amended("the thread library's profile was recognised", generator="threads.scad")
    assert not f.decided("generator") and g.get("generator") == "threads.scad"
    assert g.reading("generator").evidence == "the thread library's profile was recognised"


def test_a_tray_goes_to_a_worker_as_plain_data():
    import json
    g = _registry()
    f = _case(origin="primary", exporter="Onshape", precision="float32")
    t = g.pull(f.child("body", "body 1", content="mixed"), env=ON)
    t.call_for("noise_fit", "noisy")
    back = R.Tray.from_state(json.loads(json.dumps(t.state())), g, env=ON)
    assert back.carts == t.carts and back.laid == t.laid
    assert back.case.get("origin") == "primary" and back.case.get("content") == "mixed"
    assert back.has("lattice") and back.has("noise_fit")


def test_the_record_names_what_each_instrument_did():
    g = _registry()
    t = g.pull(_case(origin="primary", exporter="Fusion", precision="float32"), env=ON)
    t.used("lattice", "declined", "no freeform face in this body")
    rep = t.report()
    assert rep["carts"] == [R.GENERAL, "parasolid"] and ["declined", "lattice", "no freeform face in this body"] in rep["events"]
    with pytest.raises(AssertionError):
        t.used("lattice", "great")


def test_with_no_tray_set_the_engine_is_as_adopted():
    assert R.current().carts == [R.GENERAL]
    g = _registry()
    t = g.pull(_case(origin="primary", exporter="Fusion", precision="float32"), env=ON)
    with R.working_from(t):
        assert R.current() is t
    assert R.current().carts == [R.GENERAL]


def test_a_cart_cannot_add_an_instrument_nobody_registered():
    with pytest.raises(AssertionError):
        _registry().cart("bad", adds=("nothing",))


def test_not_read_and_evidence_that_is_data():
    c = R.Case.from_verdict({"origin": {"value": R.NOT_READ, "evidence": "no corners"},
                             "grid": {"value": "lattice", "evidence": {"a": 1, "b": [2, 3]}, "sure": 0.8}})
    assert not c.decided("origin") and not c.decided("never_named")
    g = c.reading("grid")
    assert g.evidence == "" and g.data == {"a": 1, "b": [2, 3]} and g.sure == 0.8
    assert R.Case.from_dict(c.as_dict()).reading("grid").data == {"a": 1, "b": [2, 3]}


def test_a_3mf_object_sits_between_the_file_and_the_engines_bodies():
    f = _case(origin=R.UNDECIDED)                  # (the plate's objects disagree: undecided for the file)
    o = f.child("object", "bracket.stl", exporter="Fusion", origin="primary")
    b = o.child("body", "body 1", mesh="clean")
    assert b.get("exporter") == "Fusion" and b.get("origin") == "primary" and not f.decided("origin")


def test_every_instrument_entered_names_a_switch_the_engine_reads():
    """mms2c/carts.py may name only switches that exist in the engine's source: an invented name would be a
    tool nobody can turn on."""
    import re
    from mms2c import carts  # noqa: F401
    src = Path(__file__).resolve().parents[2] / "engine"
    text = "\n".join(p.read_text(encoding="utf-8") for p in src.rglob("*.py") if p.name != "carts.py")
    for ins in R.REGISTRY.instruments.values():
        assert ins.switch and re.search(r'["\']' + ins.switch + r'["\']', text), ins.name


def _never_laid(g):
    """The adopted, routed instruments the route can never lay: no indication of their own and no adopted cart adds them. A
    routed tool's standing switch counts as unset with the route on, so such a tool would be off on every file."""
    on_a_cart = {a for c in g.carts.values() if c.state == "adopted" for a in c.adds}
    return [i.name for i in g.instruments.values()
            if i.state == "adopted" and i.routed and not i.needs and i.name not in on_a_cart]


def test_no_adopted_tool_is_switched_off_by_the_route():
    from mms2c import carts  # noqa: F401
    assert _never_laid(R.REGISTRY) == []
    # planted: each way a tool can be entered, and only the lost one is named
    g = R.Registry()
    env = {**ON, "X_T": "1", R.STANDING_MARK: "X_T"}
    g.instrument("lost", "s", "t", switch="X_T", state="adopted", routed=True)
    g.instrument("on_trial_cart", "s", "t", switch="X_T", state="adopted", routed=True)
    g.instrument("on_cart", "s", "t", switch="X_T", state="adopted", routed=True)
    g.instrument("asks", "s", "t", needs={"origin": ("primary",)}, switch="X_T", state="adopted", routed=True)
    g.instrument("not_routed", "s", "t", switch="X_T", state="adopted")
    g.cart("adopted cart", adds=("on_cart",), state="adopted")
    g.cart("trial cart", adds=("on_trial_cart",), state="trial")
    assert _never_laid(g) == ["lost", "on_trial_cart"]
    t = g.pull(_case(origin="primary"), env=env)
    assert [n for n in g.instruments if not t.has(n)] == ["lost", "on_trial_cart"]     # (and the route does lose them)


def test_the_route_keeps_the_adopted_tools_that_judge_by_themselves():
    """assembly_split and bridged_units are on whatever the origin and the units read, and neither makes the
    route read them; the user's 0 still turns them off."""
    from mms2c import carts  # noqa: F401
    names = {"assembly_split": "DESIGN_ASM_SPLIT", "bridged_units": "DESIGN_RIM_BRIDGED"}
    std = {**{s: "1" for s in names.values()}, R.STANDING_MARK: ",".join(names.values())}
    for r in (R.Reading("primary"), R.Reading("remeshed"), R.Reading(R.UNDECIDED, because=R.TOO_LITTLE),
              R.Reading(R.UNDECIDED, ruled_out=("remeshed",), because=R.TOO_LITTLE)):
        for route in ({}, ON):
            asked = []
            ask = R.Asker(lambda k: (asked.append(k), r if k == "origin" else R.Reading(R.UNDECIDED))[1], ("origin", "units", "mesh"))
            t = R.REGISTRY.pull(R.Case("file", "f", {}, None, ask), env={**route, **std})
            assert all(t.has(n) for n in names) and asked == [], (r, route, asked)
            off = R.REGISTRY.pull(R.Case("file", "f", {}, None, ask), env={**route, **std, "DESIGN_ASM_SPLIT": "0"})
            assert not off.has("assembly_split") and off.has("bridged_units")


def test_todays_carts_follow_the_case_and_the_standing_switches():
    from mms2c import carts  # noqa: F401
    g = R.REGISTRY
    digits = _case(origin="primary", precision="6 significant digits (a float32 copy of a text print)", mesh="clean")
    t = g.pull(digits, env=ON)
    assert "digit-rounded file" in t.carts and t.has("print_reading") and "chords past the fit tolerance" not in t.carts
    assert "primary CAD export" not in t.carts and not t.has("source_check")      # (a trial cart: only when asked for)
    plain = g.pull(_case(origin=R.UNDECIDED, precision="float32, rounded to nearest", mesh="clean"), env=ON)
    assert plain.carts == [R.GENERAL] and not plain.has("print_reading")
    # as the engine runs today: the standing switch is "1" for every conversion, and the switch has the last word
    assert g.pull(_case(), env={"DESIGN_WRITER_PRINT": "1"}).has("print_reading")


def test_undecided_still_rules_things_out():
    """An undecided reading is still information where it excludes something. A tool for files that
    are not remeshes is indicated by a file read as primary, and by one whose exporter and origin nobody can name but
    which is shown not to be a remesh; never by a file where a remesh can't be excluded, nor by one never read."""
    g = R.Registry()
    g.instrument("exact_corners", "corners", "corners at the file's floor", needs={"origin": R.Not("remeshed")},
                 state="adopted")
    g.instrument("remesh_allowance", "corners", "an allowance for moved corners", needs={"origin": ("remeshed",)},
                 state="adopted")
    primary = _case(origin="primary")
    open_ = R.Case.from_verdict({"origin": {"value": R.UNDECIDED, "evidence": "too few curved corners"}})
    not_remesh = R.Case.from_verdict({"origin": {"value": R.UNDECIDED, "evidence": "an exporter's arc rule holds",
                                                 "ruled_out": ["remeshed"]}})
    remesh = _case(origin="remeshed")
    has = lambda c: (g.pull(c, env=ON).has("exact_corners"), g.pull(c, env=ON).has("remesh_allowance"))  # noqa: E731
    assert has(primary) == (True, False)
    assert has(not_remesh) == (True, False)
    assert has(open_) == (False, False)
    assert has(remesh) == (False, True)
    assert has(_case()) == (False, False)                       # (never read: nothing is ruled out)
    back = R.Case.from_dict(not_remesh.as_dict())
    assert back.rules_out("origin", "remeshed") and not back.decided("origin")


def test_a_file_belongs_to_several_groups():
    """A file belongs to several groups at once, some of them yes or no. Every cart whose reading
    is met is laid, their tools add up, and a yes-or-no field needs no special handling: ruling one answer out is
    naming the other. Two carts that each want their own stage order can't both be obeyed, and that stops the run."""
    import pytest
    g = R.Registry()
    for n in ("a", "b", "c"):
        g.instrument(n, "stage", n, state="adopted")
    g.cart("rounded", needs={"precision": ("digit-rounded",)}, adds=("a",), state="adopted")
    g.cart("no remesh", needs={"origin": R.Not("remeshed")}, adds=("b",), state="adopted")
    g.cart("threaded", needs={"threads": (True,)}, adds=("c",), state="adopted")
    t = g.pull(_case(precision="digit-rounded", origin="primary", threads=False), env=ON)
    assert (t.has("a"), t.has("b"), t.has("c")) == (True, True, False)
    assert set(t.carts) >= {"rounded", "no remesh"} and "threaded" not in t.carts
    g.cart("one order", needs={"precision": ("digit-rounded",)}, order=("x", "y"), state="adopted")
    g.cart("other order", needs={"origin": ("primary",)}, order=("y", "x"), state="adopted")
    with pytest.raises(ValueError):
        g.pull(_case(precision="digit-rounded", origin="primary"), env=ON)


def test_an_undecided_reading_says_why():
    """The reader tells too little evidence from conflicting evidence. The reason travels with the
    case, and a third wording is a reader's fault that stops the run."""
    import pytest
    few = R.Case.from_verdict({"exporter": {"value": R.UNDECIDED, "evidence": "2 curved rims", "because": R.TOO_LITTLE}})
    mixed = R.Case.from_verdict({"exporter": {"value": R.UNDECIDED, "evidence": "Fusion on 2 bodies, OpenSCAD on 1",
                                              "because": R.CONFLICTING}})
    assert not few.conflicting("exporter") and mixed.conflicting("exporter")
    assert R.Case.from_dict(mixed.as_dict()).conflicting("exporter")
    assert not few.decided("exporter") and not mixed.decided("exporter")
    with pytest.raises(ValueError):
        R.Case.from_verdict({"exporter": {"value": R.UNDECIDED, "because": "unsure"}})


def test_a_later_reading_lays_what_it_calls_for_and_keeps_the_rest():
    """A reading made after a stage (Tray.later) gives a new tray for the body, with the carts and
    instruments that reading now calls for added (route on) and nothing taken away; the tray it came from, which other
    bodies of the part may share, is left as it was. With the route off the reading is only recorded."""
    g = _registry()
    g.instrument("past_tool", "surfaces", "a tool for chords past the tolerance", switch="X_PAST", state="adopted")
    g.cart("past chords", needs={"chords": ("past",)}, adds=("past_tool",), state="adopted")
    base = g.pull(_case(origin="primary", exporter="Fusion"), env=ON)
    assert "parasolid" in base.carts and not base.has("past_tool")
    t = base.later("the features", name="body 2", chords=R.Reading("past", "sag 0.05 > 0.01"))
    assert t.has("past_tool") and "past chords" in t.carts and t.has("lattice")        # (added; nothing taken away)
    assert t.case.name == "body 2" and t.case.get("chords") == "past" and t.case.get("origin") == "primary"
    assert not base.has("past_tool") and base.case.get("chords") == R.NOT_READ           # (the shared tray unchanged)
    assert ("reading", "chords", "past (after the features)") in t.events
    within = base.later("the features", chords=R.Reading("within"))
    assert not within.has("past_tool") and ("cart left", "past chords", "chords is within after the features") in \
        within.events
    off = g.pull(_case(origin="primary"), env={}).later("the features", chords=R.Reading("past"))
    assert not off.has("past_tool") and off.carts == [R.GENERAL] and off.case.get("chords") == "past"


def test_the_stated_rules_past_the_tolerance_follow_the_chords():
    """stated_on_coarse is routed on the "chords" reading booked after the features (carts.py): with the route on and
    the switch set only by STANDING, the reading decides; a switch the user set has the last word."""
    from mms2c import carts as K
    std = {"DESIGN_STATED_COARSE": "1", R.STANDING_MARK: "DESIGN_STATED_COARSE"}
    for env, reading, want in (({**ON, **std}, K.CHORDS_PAST, True), ({**ON, **std}, K.CHORDS_WITHIN, False),
                               ({**ON, **std}, None, False), (std, K.CHORDS_WITHIN, True),
                               ({**ON, "DESIGN_STATED_COARSE": "1"}, K.CHORDS_WITHIN, True),
                               ({**ON, "DESIGN_STATED_COARSE": "0"}, K.CHORDS_PAST, False), ({}, K.CHORDS_PAST, False)):
        t = R.REGISTRY.pull(_case(), env=env)
        if reading is not None:
            t = t.later("the features", chords=R.Reading(reading))
        assert t.has("stated_on_coarse") is want, (env, reading)
        assert (("chords past the fit tolerance" in t.carts) is (reading == K.CHORDS_PAST and env.get(R.ROUTE_SWITCH)
                                                                == "on"))
