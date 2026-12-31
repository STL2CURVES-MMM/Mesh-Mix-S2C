"""What stands in the log a user can open and send: which engine made the file, once and first, whatever the preset; the engine's own figures marked, so that an app can
set them apart from the sentences; and no name of ours in what a stage is called."""
import io
import json

import pytest

import mms2c  # noqa: F401
from mms2c import merged, placed
from mmm import pipeline
from mmm.report import OWN, Reporter, tell_engine

from test_thread_alone import _project
from test_thread_placed import _cyl, _saved


def _events(path, out, preset, **options):
    said = io.StringIO()
    merged.convert_file(str(path), str(out), 0.7, Reporter(json_mode=True, stream=said), preset, pipeline.Options(**options))
    return [json.loads(line) for line in said.getvalue().splitlines()]


@pytest.mark.parametrize("preset", ["cad", "smooth", "auto", "a split project"])
def test_the_engine_is_named_first_and_once(tmp_path, preset):
    can = _cyl(6, 0, 4)
    if preset == "a split project":
        outs = [str(tmp_path / f"{i}.step") for i in (0, 1)]
        events = _events(_project(tmp_path / "two.3mf", [("one", can), ("two", can)]), outs[0], "cad", split=True, layout="parts", part_outputs=outs)
        assert sum(e["event"] == "part" for e in events) == 2
    else:
        events = _events(_saved(can, tmp_path / "can.stl"), tmp_path / "can.step", preset)
    logs = [e["message"] for e in events if e["event"] == "log"]
    assert logs[0].startswith("Engine ") and events[0]["message"] == logs[0]
    assert sum(m.startswith("Engine ") for m in logs) == 1
    assert events[-1]["event"] == "result"
    # (what is meant for the user names no package of ours)
    assert not [e for e in events if "stl2curves" in (e.get("stage") or "") + (e.get("message") or "")]


def test_a_part_without_its_threads_does_not_name_the_engine_again():
    said = io.StringIO()
    report = Reporter(json_mode=True, stream=said)
    tell_engine(report)
    tell_engine(placed._Quiet(report, (0.0, 0.8)))
    tell_engine(placed._Counted(report, 1.0))
    assert said.getvalue().count("Engine ") == 1


def test_the_engines_own_figures_are_marked_and_the_sentences_are_not():
    own = ["TIER1 limit 2.00e-05 mm = 41.9 floors", "TIER1 2 of our surfaces", "STATED 0 joined the exact surface", "SKETCH first: 0 extruded curve(s)", "CROSSHELD: of 1 border(s)",
           "PCURVEAFTER curves on the faces", "TORUS_HOLED 1", "The case: precision float32, content mixed", "Body 1: chords sag within the fit tolerance", "Body 2 (Nut (M8)): precision the loosest of",
           "Body 1: exporter OpenCascade StlAPI", "Body 3: undecided: exporter"]
    told = ["CAD faces, as chosen (a mechanical part): features are looked for in every body", "Using CAD (features found, the rest segmented), as chosen", "STEP file written", "3MF files carry their own unit",
            "One thread: M8 x 1.25, right-hand, outside, 6 mm long", "Found 1 cylinder, 2 planes", "Body 1 failed the final check (it doesn't follow the mesh)", "Mesh repair: nothing to mend",
            "Engine 5.0.0 (build 1234567)"]
    said = io.StringIO()
    report = Reporter(json_mode=True, stream=said)
    for m in own + told:
        report.log(m)
    events = [json.loads(line) for line in said.getvalue().splitlines()]
    assert [e["message"] for e in events] == own + told                                 # (their words stay)
    assert [e.get("own", False) for e in events] == [True] * len(own) + [False] * len(told)
    assert OWN.match("TIER1") and not OWN.match("tier1")
