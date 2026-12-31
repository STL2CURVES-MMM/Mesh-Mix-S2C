"""Switches, shortcuts and choices that did nothing, or not all they say."""
import json

import pytest

from conftest import wait_until
from mmm_app.model import JobStatus
from test_model import add_and_read


def told(log, cmd):
    return [r for r in map(json.loads, log.read_text().splitlines()) if r[0] == cmd]


@pytest.fixture
def log(tmp_path, monkeypatch):
    p = tmp_path / "args.log"
    monkeypatch.setenv("FAKE_ENGINE_LOG", str(p))
    return p


def test_the_shortcuts_work_without_opening_the_menu(window, meshes):
    """Export and Stop were greyed until the Convert menu had been opened, and a greyed entry's shortcut is dead."""
    m = window.model
    assert not window.export_selected.isEnabled() and not window.stop_all.isEnabled()
    m.add([meshes["one.stl"], meshes["very_slow.stl"]])
    assert wait_until(lambda: all(j.status == JobStatus.READY for j in m.jobs))
    m.convert_all()
    assert window.stop_all.isEnabled()
    assert wait_until(lambda: m.jobs[0].status == JobStatus.DONE)
    assert window.export_selected.isEnabled() and window.export_all.isEnabled()
    m.select(m.jobs[1].id)
    assert not window.export_selected.isEnabled()
    window.stop_all.trigger()
    assert wait_until(lambda: m.is_idle) and not window.stop_all.isEnabled()


def test_more_files_at_once_starts_the_waiting_ones(window, meshes):
    m, s = window.model, window.settings
    s.parallelJobs = 1
    m.add([meshes["very_slow.stl"], meshes["very_slow_sculpt.stl"]])
    assert wait_until(lambda: all(j.status == JobStatus.READY for j in m.jobs))
    m.convert_all()
    assert [j.status for j in m.jobs] == [JobStatus.CONVERTING, JobStatus.QUEUED]
    s.parallelJobs = 2
    assert [j.status for j in m.jobs] == [JobStatus.CONVERTING, JobStatus.CONVERTING]
    s.parallelJobs = 1
    assert m.running_count == 2


# ---------------------------------------------------------------- the unit a file is in

@pytest.mark.parametrize("kind, unit, stated", [("holes.stl", "in", "in"), ("holes.stl", "mm", "mm"), ("holes.3mf", "in", "mm")])
def test_a_fixed_mesh_is_told_its_unit(model, settings, meshes, log, tmp_path, kind, unit, stated):
    """Save Fixed Mesh as 3MF wrote the inch numbers under "millimeter": 25.4 times too small in the slicer. The engine states the unit; a 3MF has its own."""
    (job,) = add_and_read(model, meshes[kind])
    settings.unit = unit
    done = []
    model.save_fixed_mesh(job, str(tmp_path / "fixed.3mf"), done.append)
    assert wait_until(lambda: done) and done == [None]
    (args,) = told(log, "fix")
    assert args[args.index("--unit") + 1] == stated


def test_a_gltf_file_is_in_meters(model, settings, log, tmp_path):
    from mmm_app.model import result_unit

    settings.unit = "in"        # (the Units setting is for files that don't say)
    p = tmp_path / "box.glb"
    p.write_text("x")
    (job,) = add_and_read(model, str(p))
    model.enqueue(job)
    assert wait_until(lambda: job.status == JobStatus.DONE)
    run = told(log, "convert")[0]
    assert run[run.index("--unit") + 1] == "m" and result_unit(job, settings) == "m"


# ---------------------------------------------------------------- choices kept, settings heeded

def test_a_files_own_split_choice_outlives_being_read_again(window, meshes):
    m, s = window.model, window.settings
    m.add([meshes["my_parts.3mf"]])
    job = m.jobs[0]
    assert wait_until(lambda: job.status == JobStatus.READY)
    m.set_split(job, False)
    s.removeDebris = False      # (reads the file again)
    assert job.status == JobStatus.INSPECTING
    assert wait_until(lambda: job.status == JobStatus.READY and len(job.part_list) == 2)
    assert not job.split
    # the setting, when it is changed later, counts for every file again
    s.splitParts = False
    s.splitParts = True
    assert job.split
    s.removeDebris = True
    assert wait_until(lambda: job.status == JobStatus.READY and len(job.part_list) == 2)
    assert job.split


def test_a_setting_changed_while_a_file_is_read_counts(window, meshes, log):
    """The Mesh view kept the reading with the old setting while the conversion used the new one."""
    m, s = window.model, window.settings
    m.add([meshes["slowread.stl"]])
    job = m.jobs[0]
    assert wait_until(lambda: job.progress > 0.3)
    s.removeDebris = False
    assert wait_until(lambda: job.status == JobStatus.READY)
    assert ["--keep-debris" in r for r in told(log, "inspect")] == [False, True]
    assert job.readable and job.error is None and job.triangles == 1234


# ---------------------------------------------------------------- one file's own preset, and the way back

def test_a_file_made_with_smooth_can_go_back_to_cad(window, meshes, boxes, log):
    """Once it was done the card with "Use CAD" was gone, and "Convert selected file again", which says "with the current
    preset", used Smooth again."""
    from mmm_app.sidebar import job_menu

    m, jp, panel = window.model, window.preview.preview, window.settings_panel
    m.add([meshes["sculpt.stl"]])
    job = m.jobs[0]
    assert wait_until(lambda: jp.hint_card.isVisible())
    assert jp.hint_btn.icon_name == "drop"
    jp.hint_btn.click()
    assert jp.hint_btn.text() == "Use CAD" and jp.hint_btn.icon_name == "cube-transparent"
    m.enqueue(job)
    assert wait_until(lambda: job.status == JobStatus.DONE)
    assert jp.hint_card.isVisible() and jp.hint_btn.text() == "Convert Again with CAD"
    assert "with Smooth, which you chose for this file" in panel.again.toolTip()
    jp.hint_btn.click()
    assert "hasn't been exported" in boxes.asked[0] and job.status == JobStatus.DONE and job.preset_choice == "smooth"
    # sent away, the card still leaves a way back in the file's menu
    jp.hint_close.click()
    assert not jp.hint_card.isVisible()
    boxes.answers = ["Convert"]
    next(a for a in job_menu(m, job, window).actions() if a.text() == "Use CAD for This File").trigger()
    assert wait_until(lambda: job.status == JobStatus.DONE)
    assert [r[r.index("--preset") + 1] for r in told(log, "convert")] == ["smooth", "cad"]
    assert "with the current preset" in panel.again.toolTip()


def test_a_unit_changed_while_a_file_converts_is_not_shown_beside_it(window, meshes, log):
    """The run goes on in the unit it began with; the size below the view changed to inches all the same."""
    m, s, v = window.model, window.settings, window.preview.preview
    size = lambda: next(c.value for c in v.chips.chips if c.label == "Size")
    note = lambda: next(i.result for i in job.mesh_check.issues if i.code == "scale")
    slow = meshes["small.stl"].replace("small", "very_slow_small")
    with open(slow, "w") as fh:
        fh.write("solid x\nendsolid x\n")
    add_and_read(m, slow)
    job = m.jobs[0]
    m.set_unit_choice(job, "mm")
    m.enqueue(job)
    assert wait_until(lambda: job.status == JobStatus.CONVERTING)
    s.unit = "in"
    assert job.run_settings["unit"] == "mm" and size().endswith(" mm") and "millimeters" in note()
    m.cancel(job)
    assert wait_until(lambda: job.status == JobStatus.CANCELLED)
    assert size().endswith(" in") and "inches" in note()        # (what it would run with now)
