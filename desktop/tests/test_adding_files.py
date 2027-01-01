"""Adding files: what couldn't be read can be tried again, and what isn't taken is said."""
import os

import pytest

from conftest import wait_until
from mmm_app.model import JobStatus, unreadable_message
from mmm_app.widgets import IconButton
from test_model import add_and_read


def read(m):
    return wait_until(lambda: not any(j.status == JobStatus.INSPECTING for j in m.jobs))


def test_a_file_that_couldnt_be_read_can_be_tried_again(window, meshes):
    m = window.model
    m.add([meshes["slowread.stl"]])
    job = m.jobs[0]
    assert wait_until(lambda: job.progress > 0.3)
    job.task.proc.terminate()       # (ended from outside, as by a computer short of memory)
    assert wait_until(lambda: job.status == JobStatus.FAILED)
    assert not job.readable and "stopped unexpectedly" in job.error
    m.select(job.id)
    row = window.sidebar.rows[job.id]
    again = [b for b in row.findChildren(IconButton) if b.toolTip() == "Try again"]
    assert again
    again[0].click()
    assert job.status == JobStatus.INSPECTING and read(m)
    assert job.status == JobStatus.READY and job.readable and job.error is None


def test_adding_an_unreadable_file_again_reads_it_again(model, meshes):
    (job,) = add_and_read(model, meshes["broken.stl"])
    assert not job.readable
    assert job.error == "This file isn't a mesh the app can read."       # (the engine's own words stay)
    model.add([meshes["broken.stl"]])
    assert model.jobs == [job] and job.status == JobStatus.INSPECTING
    assert read(model) and not job.readable


def test_a_file_tried_again_converts_by_itself_if_that_is_set(model, settings, meshes, monkeypatch):
    from mmm_app import engine

    there = engine.engine_command
    monkeypatch.setattr(engine, "engine_command", lambda: None)
    model.add([meshes["one.stl"]])
    job = model.jobs[0]
    assert job.status == JobStatus.FAILED and not job.can_convert and model.engine_missing
    monkeypatch.setattr(engine, "engine_command", there)
    settings.convertOnDrop = True
    model.read_anew(job)
    assert not model.engine_missing
    assert wait_until(lambda: job.status == JobStatus.DONE)


def test_a_damaged_file_and_an_engine_that_ended_are_told_apart():
    assert "stopped unexpectedly" in unreadable_message(3) and "Try again" in unreadable_message(3)
    assert "damaged, or not a 3D mesh" in unreadable_message(0)


def test_what_isnt_added_is_said(window, meshes, tmp_path):
    m, note = window.model, window.sidebar.note
    step, zipped, folder = tmp_path / "part.step", tmp_path / "all.zip", tmp_path / "pictures"
    step.write_text("x")
    zipped.write_text("x")
    folder.mkdir()
    m.add([str(step)])
    assert note.isVisible() and note.text() == "“part.step” was left out: it isn't a mesh file (STL, 3MF, OBJ or PLY)."
    m.add([str(step), str(zipped), meshes["one.stl"]])
    assert note.text().startswith("2 files were left out") and len(m.jobs) == 1
    m.add([meshes["holes.stl"]])
    assert not note.isVisible()
    # one that is there already is selected, and the line says why nothing was added
    m.add([meshes["one.stl"]])
    assert m.selected_job.file_name == "one.stl" and note.text() == "“one.stl” is on the list already." and len(m.jobs) == 2
    m.add([str(folder)])
    assert note.text() == "No mesh files (STL, 3MF, OBJ or PLY) in “pictures”."
    m.add([str(tmp_path / "gone.stl")])
    assert note.text() == "“gone.stl” couldn't be found."


@pytest.mark.parametrize("twice", [True, False])
def test_a_folder_and_a_file_in_it_are_no_news(model, meshes, twice):
    said = []
    model.noted.connect(said.append)
    d = os.path.dirname(meshes["one.stl"])
    model.add([d, meshes["one.stl"]] if twice else [d])
    assert said == [""]
