"""Precise is retired: older scripts and saved settings may still ask for it, and must get Auto and be told why."""
import pytest
import trimesh

from mmm import pipeline
from mmm.report import Reporter


class Notes(Reporter):
    def __init__(self):
        super().__init__()
        self.notes = []

    def warn(self, message, *args, **kwargs):
        self.notes.append(message)


@pytest.mark.parametrize("asked", ["precise", "exact"])
def test_asking_for_a_retired_preset_gets_auto(asked):
    opts = pipeline.Options(preset=asked)
    assert opts.preset == "auto" and opts.retired_preset == asked
    # (the pipeline copies its options for a denser try: the copy must stay Auto too)
    assert pipeline.Options(**opts.__dict__).preset == "auto"


def test_the_presets_still_offered_keep_their_names():
    for name in ("auto", "cad", "smooth"):
        opts = pipeline.Options(preset=name)
        assert opts.preset == name and opts.retired_preset is None
    assert "precise" not in pipeline.PRESETS


def test_the_tight_tolerance_stays_for_auto():
    # (a clean mesh's CAD faces go down to it: taking it out would change what Auto makes)
    assert pipeline.auto_tolerance(100.0, "tight", 0.7) == pytest.approx(1.6e-4 * 100 * (1.4 - 0.6 * 0.7))


def test_a_retired_preset_converts_as_auto_and_says_so(tmp_path):
    path = str(tmp_path / "box.stl")
    trimesh.creation.box((20, 20, 20)).export(path)
    report = Notes()
    asked = pipeline.convert(path, str(tmp_path / "a.step"), pipeline.Options(preset="precise"), report)
    auto = pipeline.convert(path, str(tmp_path / "b.step"), pipeline.Options(preset="auto"), Notes())
    assert any("Precise mode has been retired" in n for n in report.notes)
    assert asked["preset"] == auto["preset"] and asked["faces"] == auto["faces"] and asked["valid"]


def test_a_retired_preset_on_an_obj_goes_the_way_auto_does(tmp_path, monkeypatch):
    from mms2c import merged

    path = str(tmp_path / "box.obj")
    trimesh.creation.box((20, 20, 20)).export(path)
    seen = []
    monkeypatch.setattr(merged, "_convert_other", lambda p, o, q, r, preset, base=None: seen.append(preset) or {})
    merged.convert_file(path, str(tmp_path / "a.step"), preset="precise")
    assert seen == ["precise"]      # (the conversion it hands on to says it is retired, and makes it Auto)
