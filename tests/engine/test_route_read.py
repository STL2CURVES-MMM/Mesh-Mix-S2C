"""The costly readings on demand (route.Asker, booking.asker): a field nobody read is read when, and only when, an indication of an adopted or asked-for cart or instrument
needs it; once; the line tells decided, undecided and not read apart; the fitted corners' "remeshed ruled out" counts
for the origin; what was read travels to a worker as plain data."""
import pickle
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from mms2c import route as R  # noqa: E402

ON = {R.ROUTE_SWITCH: "on"}


def _registry(state="adopted"):
    g = R.Registry()
    g.instrument("src", "features", "a primary-only tool", state="trial")
    g.instrument("claim", "segmenter", "not on a remesh", needs={"origin": R.Not("remeshed")}, state="adopted")
    g.cart("primary", needs={"origin": ("primary",), "mesh": ("clean",)}, adds=("src",), state=state)
    return g


def _asking(values):
    asked = []

    def read(key):
        asked.append(key)
        v = values.get(key, R.UNDECIDED)
        return R.Reading(v, "read", None, None, (), R.TOO_LITTLE if v == R.UNDECIDED else "")
    return R.Asker(read, ("origin", "mesh", "exporter"), ("exporter",)), asked


def _case(values, **cheap):
    a, asked = _asking(values)
    rd = {k: R.Reading(v, "cheap") for k, v in cheap.items()}
    return R.Case("file", "f", rd, None, a), asked


def test_route_off_reads_nothing():
    case, asked = _case({"origin": "primary", "mesh": "clean"})
    t = _registry().pull(case, env={})
    assert asked == [] and t.carts == [R.GENERAL]
    assert "not read: origin" in t.case.line(("origin", "mesh"))


def test_an_adopted_cart_reads_what_it_needs_once():
    case, asked = _case({"origin": "primary", "mesh": "clean"})
    t = _registry().pull(case, env=ON)
    assert "primary" in t.carts and t.has("src")
    assert asked.count("origin") == 1 and asked.count("mesh") == 1
    _registry().pull(case, env=ON)
    assert asked.count("origin") == 1        # (kept: read once per file)
    assert t.case.line(("origin", "mesh")) == "origin primary, mesh clean"


def test_a_trial_cart_nobody_asked_for_reads_nothing():
    g = _registry(state="trial")
    g.instruments.pop("claim")
    case, asked = _case({"origin": "primary", "mesh": "clean"})
    t = g.pull(case, env=ON)
    assert asked == [] and t.carts == [R.GENERAL]


def test_an_asked_for_cart_reads_and_says_whether_it_is_indicated():
    g = _registry(state="trial")
    for values, met in (({"origin": "primary", "mesh": "clean"}, True), ({"origin": "remeshed"}, False),
                        ({"origin": R.UNDECIDED}, False)):
        case, asked = _case(values)
        t = g.pull(case, forced=("primary",), env={})
        assert "origin" in asked
        why = [e[2] for e in t.events if e[0] == "cart" and e[1] == "primary"][0]
        assert ("its indication is met" in why) == met, why


def test_a_cart_asked_for_if_indicated_is_laid_only_where_it_is_met():
    g = _registry(state="trial")
    for values, met in (({"origin": "primary", "mesh": "clean"}, True), ({"origin": "remeshed", "mesh": "clean"}, False),
                        ({"origin": R.UNDECIDED, "mesh": "clean"}, False)):
        case, asked = _case(values)
        t = g.pull(case, env={R.FORCE_CARTS: "?primary"})        # (route off: the asked-for form works without it)
        assert ("primary" in t.carts) == met and t.has("src") == met and "origin" in asked
        assert not t.has("claim")              # (route off, nothing forced: adopted instruments stay as adopted)


def test_if_indicated_is_looked_at_again_after_a_later_reading():
    g = R.Registry()
    g.instrument("claim", "segmenter", "not on a remesh", state="trial")
    g.cart("not remesh", needs={"origin": R.Not("remeshed")}, adds=("claim",), state="trial")
    t = g.pull(R.Case("body", "b"), env={R.FORCE_CARTS: "?not remesh"})
    assert "not remesh" not in t.carts
    t2 = t.later("the features", fitted=R.Reading(R.UNDECIDED, "fitted", None, None, ("remeshed",)))
    assert "not remesh" in t2.carts and t2.has("claim")
    back = R.Tray.from_state(t.state(), g)
    assert back.wanted == ("not remesh",)


def test_forcing_still_lays_whatever_the_case():
    g = _registry(state="trial")
    case, _ = _case({"origin": "remeshed"})
    t = g.pull(case, env={R.FORCE_CARTS: "primary"})
    assert "primary" in t.carts


def test_the_line_tells_three_kinds_apart():
    case, _ = _case({"origin": R.UNDECIDED}, exporter=R.UNDECIDED)
    _registry().pull(case, env=ON)           # (reads origin for the adopted ones; the mesh is read too, by the cart)
    line = case.line(("origin", "exporter", "precision"))
    assert "undecided: origin (too little evidence)" in line and "not read: precision" in line


def test_an_undecided_header_exporter_is_read_in_full_only_when_asked():
    case, asked = _case({"exporter": "Fusion"}, exporter=R.UNDECIDED)
    assert case.get("exporter") == R.UNDECIDED and asked == []
    assert case.reading("exporter", ask=True).value == "Fusion" and asked == ["exporter"]
    case2, asked2 = _case({"exporter": "Onshape"}, exporter="Fusion")
    assert case2.reading("exporter", ask=True).value == "Fusion" and asked2 == []    # (the header decided it)


def test_fitted_rules_a_remesh_out_for_the_origin():
    g = _registry()
    case = R.Case("body", "b", {"content": R.Reading("mixed")})
    t = g.pull(case, env=ON)
    assert not t.has("claim")
    t2 = t.later("the features", fitted=R.Reading(R.UNDECIDED, "fitted", None, None, ("remeshed",)))
    assert t2.case.rules_out("origin", "remeshed") and t2.has("claim")
    assert "remeshed ruled out" in t2.case.line(("origin",))


def test_a_read_origin_keeps_the_fitted_exclusion():
    case, asked = _case({"origin": R.UNDECIDED})
    t = R.Registry().pull(case, env={})
    t2 = t.later("the features", fitted=R.Reading(R.UNDECIDED, "fitted", None, None, ("remeshed",)))
    r = t2.case.reading("origin", ask=True)
    assert asked == ["origin"] and r.value == R.UNDECIDED and "remeshed" in r.ruled_out


def test_what_was_read_travels_as_plain_data():
    case, _ = _case({"origin": "primary", "mesh": "clean"})
    t = _registry().pull(case, env=ON)
    back = R.Tray.from_state(t.state(), _registry())
    assert back.case.get("origin") == "primary"
    p = pickle.loads(pickle.dumps(case))
    assert p.ask.read_fn is None and p.get("origin") == "primary"
    assert p.reading("units", ask=True).value == R.NOT_READ      # (no reader there: nothing new is read)


def test_booking_reads_what_identify_reads(tmp_path):
    import trimesh
    from mms2c import booking
    from mms2c.identify import verdict as VD
    m = trimesh.creation.cylinder(radius=7.0, height=12.0, sections=48)
    m.vertices = np.asarray(m.vertices, np.float32).astype(float)
    p = tmp_path / "cyl.stl"
    m.export(p)
    booking.hand(None)
    case = booking.file_case(p, None)
    assert case.get("origin") == R.NOT_READ          # (nothing asked yet)
    rd = VD.Reader(str(p))
    for k in ("origin", "mesh", "exporter"):
        assert case.reading(k, ask=True).value == rd.field(k)["value"], k


def test_an_undecided_exporter_says_whether_it_was_read_in_full():
    # (decided, undecided after a full read, and not asked stay three states apart)
    decided, _ = _case({}, exporter="Fusion")
    assert decided.line(("exporter",)) == "exporter Fusion"
    full, _ = _case({}, exporter=R.UNDECIDED)
    assert full.reading("exporter", ask=True).value == R.UNDECIDED
    assert "undecided: exporter (read in full; too little evidence)" in full.line(("exporter",))
    left, asked = _case({}, exporter=R.UNDECIDED)
    assert "undecided: exporter (header only; full reading not asked)" in left.line(("exporter",)) and asked == []


def _fake_reader(header, full, asked):
    class Reader:
        def __init__(self, path):
            pass

        def field(self, key):
            asked.append(key)
            if key == "exporter_header":
                return {"value": header, "evidence": "header"}
            if key == "exporter":
                return {"value": full, "evidence": "full"}
            return {"value": R.UNDECIDED, "evidence": "fake"}
    return Reader


def test_with_the_route_on_booking_reads_an_open_exporter_in_full(monkeypatch, tmp_path):
    from mms2c import booking
    from mms2c.identify import verdict as VD
    p = tmp_path / "x.stl"
    p.write_bytes(b"")
    booking.hand(None)
    for env, header, want, reads in (("on", R.UNDECIDED, "OpenSCAD", True), ("off", R.UNDECIDED, R.UNDECIDED, False),
                                     ("on", "Fusion", "Fusion", False)):
        asked = []
        monkeypatch.setattr(VD, "Reader", _fake_reader(header, "OpenSCAD", asked))
        monkeypatch.setenv(R.ROUTE_SWITCH, env)
        case = booking.file_case(p, None)
        assert case.get("exporter") == want and ("exporter" in asked) == reads, (env, header)
        assert case.booked("exporter").value == header         # (what the generator reading keys on: the header's)


def test_the_header_exporter_travels_beside_the_full_one():
    from mms2c import booking
    case, _ = _case({"exporter": "OpenSCAD"}, exporter=R.UNDECIDED)
    case.reading("exporter", ask=True)
    back = R.Case.from_dict(case.as_dict())
    assert back.get("exporter") == "OpenSCAD" and back.booked("exporter").value == R.UNDECIDED
    assert "exporter OpenSCAD" in back.line(("exporter",))
    booking.hand({"file": case.as_dict(), "object": None})
    try:
        split = booking.file_case("unused.stl", None)          # (a split part's process: the handed case)
    finally:
        booking.hand(None)
    assert split.get("exporter") == "OpenSCAD" and split.booked("exporter").value == R.UNDECIDED
