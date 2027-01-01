"""Exporting: names, two files with one name, and files that are gone when they are looked for."""
import os

from conftest import wait_until
from mmm_app import system
from mmm_app.model import JobStatus


def converted(window, *paths):
    m = window.model
    m.add(list(paths))
    assert wait_until(lambda: all(j.status == JobStatus.READY for j in m.jobs))
    m.convert_all()
    assert wait_until(lambda: m.is_idle)
    return m.jobs


def export(window, jobs):
    window.model.request_export(jobs)
    window.export_dialog.start_export()
    assert wait_until(lambda: window.export_dialog is None)


def test_a_name_typed_with_its_ending_gets_one(window, meshes, tmp_path):
    s = window.settings
    s.outputMode, s.outputFolder = "custom", str(tmp_path / "out")
    jobs = converted(window, meshes["one.stl"])
    for typed in ("Bracket.step", "Lid.STP", "Mr. Step"):
        window.model.request_export(jobs)
        window.export_dialog.rows[0]._edited(typed)
        window.export_dialog.start_export()
        assert wait_until(lambda: window.export_dialog is None)
    assert sorted(os.listdir(s.outputFolder)) == ["Bracket.step", "Lid.step", "Mr. Step.step"]
    # taken: the name offered instead is a sound one too
    window.model.request_export(jobs)
    d = window.export_dialog
    d.rows[0]._edited("Bracket.step")
    d.start_export()
    assert d.clash.isVisible() and d.clash.name.text() == "Bracket 2" and "already exists" in d.clash.title.text()
    d.cancel_clash()
    d.reject()


def test_two_files_of_one_export_with_the_same_name(window, meshes, tmp_path):
    """It said "There is already a file with this name in “out”", and the folder was empty."""
    s = window.settings
    s.outputMode, s.outputFolder = "custom", str(tmp_path / "out")
    jobs = converted(window, meshes["one.stl"], meshes["with_issues.stl"])
    window.model.request_export(jobs)
    d = window.export_dialog
    d.rows[0]._edited("Lid")
    d.rows[1]._edited("lid" if system.IS_WINDOWS else "Lid")
    d.start_export()
    assert d.clash.title.text().startswith("Two files are named") and "Another file of this export" in d.clash.text.text()
    assert d.clash.replace.text() == "Keep Only This One"
    d.rename_clash()
    assert wait_until(lambda: window.export_dialog is None)
    assert sorted(x.lower() for x in os.listdir(s.outputFolder)) == ["lid 2.step", "lid.step"]


def test_an_exported_file_that_is_gone_is_said_and_can_be_exported_again(window, meshes, tmp_path, boxes, monkeypatch):
    m, s = window.model, window.settings
    s.outputMode, s.outputFolder = "custom", str(tmp_path / "out")
    (job,) = converted(window, meshes["one.stl"])
    export(window, [job])
    shown = []
    monkeypatch.setattr(system, "reveal", shown.append)
    m.reveal(job)
    assert shown == [[job.exported_path]] and boxes.asked == []
    os.remove(job.exported_path)
    m.reveal_current(job)
    assert len(shown) == 1 and "“one.step” isn't in “out” any more" in boxes.asked[0]
    assert job.needs_export and m.unexported_jobs == [job]
    export(window, [job])
    os.remove(job.exported_path)
    m.open_output(job)
    assert len(boxes.asked) == 2 and not job.is_exported


def test_the_buttons_name_as_many_files_as_the_window_lists(window, meshes, tmp_path):
    """One part of two exported: "Export 1 Files…" stood below the view and "Export 2 STEP files…" on the right."""
    m, s = window.model, window.settings
    s.outputMode, s.outputFolder = "custom", str(tmp_path / "out")
    (job,) = converted(window, meshes["my_parts.3mf"])
    here, right = window.preview.preview.export_btn, window.settings_panel.export
    assert (here.text(), right.text()) == ("Export 2 Files…", "Export 2 STEP files…")
    m.request_export([job], 0)
    window.export_dialog.start_export()
    assert wait_until(lambda: window.export_dialog is None)
    assert (here.text(), right.text()) == ("Export 1 File…", "Export 1 STEP file…")
    m.request_export(m.unexported_jobs)
    assert len(window.export_dialog.items) == 1
    window.export_dialog.reject()


def test_a_folder_of_parts_that_is_gone_is_gone_for_every_part(window, meshes, tmp_path, boxes):
    """Only the part on screen was looked at, and "1 of 2 exported" stayed."""
    s = window.settings
    s.outputMode, s.outputFolder = "custom", str(tmp_path / "out")
    (job,) = converted(window, meshes["my_parts.3mf"])
    export(window, [job])
    files = list(job.exported_files)
    assert len(files) == 2
    for f in files:
        os.remove(f)
    window.model.reveal_current(job)
    assert len(boxes.asked) == 1 and job.exported_files == [] and job.needs_export


def test_one_part_that_is_gone_leaves_the_others_exported(window, meshes, tmp_path, boxes):
    s = window.settings
    s.outputMode, s.outputFolder = "custom", str(tmp_path / "out")
    (job,) = converted(window, meshes["my_parts.3mf"])
    export(window, [job])
    os.remove(job.part_list[0].exported_path)
    window.model.reveal_current(job)
    assert len(boxes.asked) == 1 and [bool(p.exported_path) for p in job.part_list] == [False, True]
