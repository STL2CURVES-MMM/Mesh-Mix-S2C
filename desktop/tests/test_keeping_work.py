"""Nothing that took time to convert is thrown away without a question."""
import os

from PySide6.QtGui import QCloseEvent

from conftest import wait_until
from mmm_app.model import JobStatus
from test_model import add_and_read


def converted(model, path):
    job = add_and_read(model, path)[-1]
    model.enqueue(job)
    assert wait_until(lambda: job.status == JobStatus.DONE)
    return job


def test_converting_again_asks_before_the_result_goes(model, meshes):
    job = converted(model, meshes["one.stl"])
    out = job.output_path
    model.ui.confirm = False
    model.reconvert(job)
    assert model.ui.asked == [(1, "Convert")] and job.status == JobStatus.DONE and os.path.exists(out)
    model.ui.confirm = True
    model.reconvert(job)
    assert job.status in (JobStatus.QUEUED, JobStatus.CONVERTING) and not os.path.exists(out)


def test_split_to_parts_asks_before_the_result_goes(model, meshes):
    job = converted(model, meshes["my_parts.3mf"])
    model.ui.confirm = False
    model.set_split(job, False)
    assert model.ui.asked == [(1, "Change")] and job.split and job.status == JobStatus.DONE and len(job.result_files) == 2


def test_an_exported_result_is_converted_again_without_a_question(model, settings, meshes, tmp_path):
    job = converted(model, meshes["one.stl"])
    settings.outputMode, settings.outputFolder = "custom", str(tmp_path / "out")
    done = []
    model.export(model.export_items([job]), done.append)
    assert wait_until(lambda: done)
    model.reconvert(job)
    assert model.ui.asked == []


def test_removing_a_file_that_converts_asks(window, meshes, boxes):
    m = window.model
    m.add([meshes["very_slow.stl"]])
    job = m.jobs[0]
    assert wait_until(lambda: job.status == JobStatus.READY)
    m.enqueue(job)
    assert wait_until(lambda: job.status == JobStatus.CONVERTING)
    window._delete_selected()
    assert job in m.jobs and job.status == JobStatus.CONVERTING and "still being converted" in boxes.asked[0]
    boxes.answers = ["Stop and Remove"]
    window._delete_selected()
    assert m.jobs == []


def test_closing_while_a_file_converts_asks(window, meshes, boxes):
    m, s = window.model, window.settings
    s.parallelJobs = 1
    m.add([meshes["one.stl"], meshes["very_slow.stl"], meshes["with_issues.stl"]])
    assert wait_until(lambda: all(j.status == JobStatus.READY for j in m.jobs))
    m.convert_all()
    assert wait_until(lambda: m.jobs[1].status == JobStatus.CONVERTING)
    e = QCloseEvent()
    window.closeEvent(e)
    assert not e.isAccepted() and m.jobs[1].status == JobStatus.CONVERTING
    # one converts, one waits, one is done and not exported: all three are in the question
    assert "Quit while 2 files are still converting?" in boxes.asked[0] and "A converted file hasn't been exported" in boxes.asked[0]


def test_closing_with_nothing_to_lose_asks_nothing(window, meshes, boxes):
    m = window.model
    m.add([meshes["one.stl"]])
    assert wait_until(lambda: m.jobs[0].status == JobStatus.READY)
    assert window._confirm_leaving("Quit", "Cancel", "Quit Anyway") and boxes.asked == []
