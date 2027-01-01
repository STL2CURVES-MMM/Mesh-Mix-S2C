"""A part that is nothing but thread (a set screw, a threaded rod) has no plain part whose verdict it could take over: alone and in a split project, in any order. And
what the user is told while a thread is placed: the progress runs on to its end, also where the thread is refused and the usual way begins."""
import io
import json
import zipfile

import numpy as np
import pytest

import mms2c  # noqa: F401
from mms2c import merged, placed, threadnames
from mmm import pipeline, stepio
from mmm.report import Reporter

from test_thread_placed import _bolt, _cyl, _fake_engine, _plain, _raw, _read, _rod, _saved
from test_thread_units import CORE


def _project(path, parts):
    """A 3MF of several objects, each at its own place on the plate."""
    objects = items = ""
    for i, (name, m) in enumerate(parts, 1):
        V, F = _raw(m)
        corners = "".join('<vertex x="%.7g" y="%.7g" z="%.7g"/>' % tuple(p) for p in V + [30.0 * i, 0, 0])
        sides = "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(t) for t in F)
        objects += f'<object id="{i}" name="{name}" type="model"><mesh><vertices>{corners}</vertices><triangles>{sides}</triangles></mesh></object>'
        items += f'<item objectid="{i}"/>'
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" '
                   'ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" '
                   'Id="r" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr("3D/3dmodel.model", f'<?xml version="1.0"?><model unit="millimeter" xmlns="{CORE}"><resources>{objects}</resources><build>{items}</build></model>')
    return str(path)


@pytest.mark.parametrize("names", [("screw", "block"), ("block", "screw"), ("screw", "screw")], ids="-".join)
def test_a_set_screw_in_a_split_project(monkeypatch, tmp_path, names):
    monkeypatch.setattr(placed, "ON", True)
    monkeypatch.setattr(threadnames, "ON", True)
    make = {"screw": lambda: _rod(0, 4), "block": lambda: _cyl(6, 0, 4)}
    path = _project(tmp_path / "project.3mf", [(f"{n} {i}", make[n]()) for i, n in enumerate(names)])
    outs, said = [str(tmp_path / f"part{i}.step") for i in (0, 1)], io.StringIO()
    res = merged.convert_file(path, outs[0], 0.7, Reporter(json_mode=True, stream=said), "cad", pipeline.Options(split=True, layout="parts", part_outputs=outs))
    events = [json.loads(line) for line in said.getvalue().splitlines()]
    parts = {e["part"]: e for e in events if e["event"] == "part"}
    assert [e["event"] for e in events].count("result") == 1 and res["valid"] and res["solids"] == 2 and res["presets"] == ["cad"]
    for i, name in enumerate(names):
        found = parts[i]["threads"]["found"]
        assert [t["size"] for t in found] == (["M8 x 1.25"] if name == "screw" else []), parts[i]
        assert parts[i]["fidelity"]["ok"] and parts[i]["fidelity"]["max"] < 0.02 and stepio.is_valid(stepio.read_step(outs[i]))
        # (what the app writes of a result: its shares are measured, none is above one, and the 99% lies under the farthest)
        assert 0.9 < parts[i]["fidelity"]["within"] <= parts[i]["fidelity"]["within2"] <= 1 and 0 < parts[i]["fidelity"]["p99"] <= parts[i]["fidelity"]["max"]
    assert res["fidelity"]["ok"] and res["fidelity"]["max"] == max(p["fidelity"]["max"] for p in parts.values())
    assert res["fidelity"]["within"] == min(p["fidelity"]["within"] for p in parts.values())


@pytest.mark.parametrize("how", ["placed", "refused at the check", "refused before", "no thread"])
def test_the_progress_runs_on_to_its_end(monkeypatch, tmp_path, how):
    monkeypatch.setattr(threadnames, "ON", True)
    mesh, t, on = _read(_bolt(), True, 0, 6)
    engine, calls = _fake_engine(monkeypatch, mesh, t, on, _plain(7, -3, 0))
    ways = []

    def usual(p, o, r, b):
        ways.append(p)
        with r.section(0.0, 0.08):
            r.step("Reading the file", 0.0, 0.5)
        if how != "no thread" or len(ways) > 1:
            res = engine(p, o, r, b)
        r.stage("Recognizing CAD features", 0.1, 0.8)
        r.progress(1.0)
        r.note("Comparing the CAD faces with the mesh")
        r.stage("Generating preview", 0.97, 1.0)
        r.progress(1.0)
        return res if len(ways) > 1 else {"way": "usual"}

    def no(*a, **k):
        raise placed.NotPlaced("made to be refused")
    if how.startswith("refused"):
        monkeypatch.setattr(placed, "_confirmed" if how == "refused at the check" else "_seat", no)
    said = io.StringIO()
    res = placed.convert(str(_saved(_bolt(), tmp_path / "bolt.stl")), str(tmp_path / "o.step"), 0.9, Reporter(json_mode=True, stream=said), usual, pipeline.Options())
    events = [e for e in map(json.loads, said.getvalue().splitlines()) if "progress" in e]
    told, stages = [e["progress"] for e in events], [e["stage"] for e in events if e["event"] == "stage"]
    assert told == sorted(told) and told[-1] == pytest.approx(1.0), told
    assert ("Placing the thread" in stages) == (how in ("placed", "refused at the check"))
    assert ("threads" in res) == (how == "placed") and len(ways) == {"placed": 2, "refused at the check": 3, "refused before": 2, "no thread": 1}[how]
    if how == "refused at the check":           # (each stage of the way that follows is still a step further)
        after = stages.index("Placing the thread") + 1
        steps = [e["progress"] for e in events if e["event"] == "stage"][after:]
        assert stages[after] == "Reading the file" and steps == sorted(set(steps)), steps
    if how == "no thread":
        assert told[0] == 0 and 0.1 in told                     # (nothing is squeezed)


def test_the_article_goes_by_how_a_size_is_said():
    for size in ("M8 x 1.25", "R 1/2", "8", "11/16", "18"):
        assert threadnames._with_article(size) == "an " + size
    for size in ("G 1/2", "Tr8 x 1.5", "1/4-20 UNC", "#8-32 UNC", "1 1/8-7 UNC", "1-8 UNC", "110", "1/2 NPT", "5/16-18 UNC"):
        assert threadnames._with_article(size) == "a " + size
    inch = threadnames.Thread(major=8 / 25.4, minor=6.647 / 25.4, lead=1.25 / 25.4, length=0.25, angle=60.0, land=0.125)
    assert ", an M8 x 1.25 if the file was drawn in inches" in threadnames.told(inch).words
