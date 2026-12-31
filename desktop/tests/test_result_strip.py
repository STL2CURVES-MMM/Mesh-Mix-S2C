"""The strip below the 3D view: figures whole or not at all, and what a running conversion is doing."""
import pytest

from conftest import wait_until
from mmm_app.model import JobStatus


def shown(jp):
    return [c.label for c in jp.chips.chips if c.isVisible()]


@pytest.mark.parametrize("width, at_least", [(1080, 3), (1280, 5), (1700, 7)])
def test_no_figure_is_cut_through(window, meshes, tmp_path, width, at_least):
    """At the start size Time was cut off; after exporting everything past Faces was gone."""
    m, s, jp = window.model, window.settings, window.preview.preview
    s.outputMode, s.outputFolder = "custom", str(tmp_path / "out")
    window.resize(width, 780)
    m.add([meshes["one.stl"]])
    assert wait_until(lambda: m.jobs[0].status == JobStatus.READY)
    m.convert_all()
    assert wait_until(lambda: m.is_idle and len(shown(jp)) >= at_least)
    m.request_export(m.jobs)
    window.export_dialog.start_export()
    assert wait_until(lambda: window.export_dialog is None and jp.reveal_btn.isVisible())
    wait_until(lambda: False, 0.2)
    # (the most wanted first)
    assert shown(jp)[:at_least] == ["Faces", "Solid", "Size", "STEP file", "Time", "Preset", "Triangles"][:at_least]
    for c in jp.chips.chips:
        if c.isVisible():
            assert c.geometry().right() < jp.chips.width() and c.width() == c.sizeHint().width()
            assert not c.visibleRegion().isEmpty()
    # nothing lies over a button, and the tooltip has every figure
    line = jp.chips.geometry()
    assert not any(b.isVisible() and b.geometry().intersects(line) for b in (jp.reveal_btn, jp.export_again_btn, jp.log_btn))
    assert all(f"{k}: " in jp.chips.toolTip() for k in ("Faces", "Size", "Time", "Triangles", "Preset"))


def test_the_view_says_what_a_running_conversion_does(window, meshes):
    m, jp = window.model, window.preview.preview
    m.add([meshes["very_slow.stl"]])
    job = m.jobs[0]
    assert wait_until(lambda: job.status == JobStatus.READY) and not jp.work.isVisible()
    m.enqueue(job)
    assert wait_until(lambda: jp.work.isVisible() and jp.work_text.text() == "Converting · Reading the mesh" and jp.work_bar.value > 0.05)
    # the STEP view has nothing to show yet: its middle says it, once
    jp.set_mode("result")
    assert wait_until(lambda: jp.placeholder.isVisible() and not jp.work.isVisible())
    jp.set_mode("mesh")
    m.cancel(job)
    assert wait_until(lambda: job.status == JobStatus.CANCELLED) and not jp.work.isVisible()


def test_the_selected_row_stays_in_view_when_it_grows(window, meshes):
    m, side = window.model, window.sidebar
    names = [n for n in meshes if n.endswith(".stl") and not n.startswith(("tiny", "small", "slowread"))]
    window.resize(1080, 640)
    m.add([meshes[n] for n in names if n != "very_slow.stl"] + [meshes["very_slow.stl"]])
    assert wait_until(lambda: not any(j.status == JobStatus.INSPECTING for j in m.jobs), 40)
    job = m.jobs[-1]
    m.select(job.id)
    wait_until(lambda: False, 0.2)
    m.enqueue(job)
    row = side.rows[job.id]
    assert wait_until(lambda: row.stage.isVisible())
    assert wait_until(lambda: row.visibleRegion().boundingRect().height() == row.height(), 3)
    m.cancel(job)
    assert wait_until(lambda: job.status == JobStatus.CANCELLED)
