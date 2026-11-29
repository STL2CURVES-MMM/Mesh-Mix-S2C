"""A 3MF with many parts: every tab can be reached, and a finished part can be
exported while the others are still converting."""
import os

from PySide6.QtWidgets import QPushButton

from conftest import wait_until
from mmm_app.model import JobStatus
from mmm_app.widgets import TabScroller
from test_model import add_and_read


def test_tab_row_gets_arrows_when_tabs_dont_fit(qapp):
    row = TabScroller(32)
    row.resize(400, 40)
    row.show()
    for k in range(3):
        b = QPushButton(f"Part {k}")
        b.setFixedWidth(100)
        row.lay.addWidget(b)
    assert wait_until(lambda: row.area.horizontalScrollBar().maximum() == 0, 2)
    assert not row.back.isVisible() and not row.more.isVisible()
    last = None
    for k in range(3, 22):
        last = QPushButton(f"Part {k}")
        last.setFixedWidth(100)
        row.lay.addWidget(last)
    bar = row.area.horizontalScrollBar()
    assert wait_until(lambda: bar.maximum() > 0 and row.more.isVisible(), 2)
    assert row.back.isVisible() and not row.back.isEnabled() and row.more.isEnabled()
    # the arrows walk to the last tab and back
    for _ in range(40):
        row.step(1)
    assert bar.value() == bar.maximum() and not row.more.isEnabled() and row.back.isEnabled()
    assert not last.visibleRegion().isEmpty()
    for _ in range(40):
        row.step(-1)
    assert bar.value() == 0
    row.show_widget(last)
    assert bar.value() > 0
    row.close()


def test_finished_part_exports_while_the_others_convert(model, settings, meshes, tmp_path):
    """The engine reports each part as it is saved; the first one can be
    exported before the file as a whole is done."""
    settings.outputMode = "custom"
    settings.outputFolder = str(tmp_path / "out")
    (job,) = add_and_read(model, meshes["parts_apart.3mf"])
    asked = []
    model.export_requested.connect(lambda jobs, part: asked.append((list(jobs), part)))
    model.enqueue(job)
    assert wait_until(lambda: job.part_list[0].output_path is not None)
    assert job.status == JobStatus.CONVERTING and job.part_list[1].output_path is None
    assert job.can_export and not job.is_exported and model.exportable_jobs == [job]
    model.request_export([job], 0)
    assert asked == [([job], 0)]
    items = model.export_items([job], 0)
    assert [(it.part, it.name) for it in items] == [(0, "parts_apart - Left")]
    done = []
    model.export(items, done.append)
    assert wait_until(lambda: bool(done)) and done == [[]]
    dest = os.path.join(settings.outputFolder, "parts_apart - Left.step")
    assert os.path.exists(dest) and job.part_list[0].exported_path == dest
    assert job.status == JobStatus.CONVERTING  # still running: the export didn't wait for it
    assert wait_until(lambda: job.status == JobStatus.DONE)
    # one part saved doesn't make the file look exported, and the next export is only what is left
    assert not job.is_exported and job.needs_export and model.unexported_jobs == [job]
    assert [it.part for it in model.export_items([job])] == [1]
    done.clear()
    model.export(model.export_items([job]), done.append)
    assert wait_until(lambda: bool(done))
    assert job.is_exported and not job.needs_export
    # once all are saved, exporting again offers every part
    assert [it.part for it in model.export_items([job])] == [0, 1]


def test_nothing_exports_from_a_plain_file_that_is_still_converting(model, meshes):
    (job,) = add_and_read(model, meshes["very_slow.stl"])
    model.enqueue(job)
    assert wait_until(lambda: job.status == JobStatus.CONVERTING)
    assert not job.can_export and model.exportable_jobs == []
    model.cancel(job)
    assert wait_until(lambda: job.status == JobStatus.CANCELLED)
