"""What the app says must be so: its words beside what the engine does, and advice that can be followed."""
import pytest

from conftest import wait_until
from mmm_app import bugreport
from mmm_app.model import JobStatus
from test_model import add_and_read


def read(window, *paths):
    m = window.model
    m.add(list(paths))
    assert wait_until(lambda: not any(j.status == JobStatus.INSPECTING for j in m.jobs))
    return m.jobs[-len(paths):]


# ---------------------------------------------------------------- merging

def test_a_merged_file_says_so_with_either_preset(window, meshes):
    """With CAD the STEP file still had two solids, and the app had to say so; now the engine merges them with CAD too."""
    m, s, jp = window.model, window.settings, window.preview.preview
    (job,) = read(window, meshes["overlap.stl"])
    m.select(job.id)
    m.set_merge_overlaps(job, True)
    assert wait_until(lambda: job.status == JobStatus.READY and jp.mesh_card.isVisible())
    for s.preset in ("cad", "smooth"):
        assert job.mesh_check.issues[0].result == "Merged them into one solid." and jp.mesh_pill._text == "Mesh fixed"
        assert "Smooth" not in jp.merge_btn.toolTip() and "Merged them into one solid" in bugreport.build(job, s)


def test_a_merged_file_keeps_its_row_after_converting():
    """CAD's own report lists only what it mended: the merged pieces' row went, and with it the button that takes it back."""
    from mmm_app.model import MeshCheck

    before = MeshCheck.from_event({"status": "fixed", "issues": [
        {"code": "overlaps", "status": "fixed", "problem": "2 pieces overlapping each other", "result": "Merged them into one solid."},
        {"code": "holes", "status": "fixed", "problem": "1 hole", "result": "Filled it."}]})
    after = MeshCheck.from_event({"status": "ok", "issues": [], "repairs": ["1 hole filled"]}).after_converting(before)
    assert [i.code for i in after.issues] == ["mended", "overlaps"]


def test_the_question_on_touching_parts(window, meshes, boxes):
    window.settings.preset = "cad"
    boxes.answers = ["Merge"]
    (job,) = read(window, meshes["touching.3mf"])
    assert wait_until(lambda: job.touching_choice == "merge" and job.status == JobStatus.READY)
    assert "merge them into one solid?" in boxes.asked[0] and "Smooth" not in boxes.asked[0]
    assert job.mesh_check.issues[0].result == "Merged them into one solid."


# ---------------------------------------------------------------- the log

@pytest.mark.parametrize("warnings", [["Some rounds in this file arrived with only 8 flat sides."] + ["Another."] * 15, []], ids=["sixteen", "none"])
def test_the_log_opens_at_its_first_warning(window, meshes, warnings):
    """The amber number counts the warnings, and the log opened at its first line, far above them."""
    jp = window.preview.preview
    (job,) = read(window, meshes["one.stl"])
    window.model.select(job.id)
    job.log, job.warnings = [f"line {i}" for i in range(40)], warnings
    jp.refresh()
    bar = jp.log_scroll.verticalScrollBar()
    for _ in range(2):                          # (the second time the lines are there already)
        jp.log_btn.click()
        if not warnings:
            assert wait_until(lambda: bar.maximum() > 0) and not wait_until(lambda: bar.value() > 0, 0.3) and jp.first_warning is None
        else:
            assert wait_until(lambda: bar.value() > 0) and "8 flat sides" in jp.first_warning.text()
            seen = jp.first_warning.visibleRegion().boundingRect()
            assert seen.top() == 0 and seen.height() > 8 and bar.value() < bar.maximum()
        bar.setValue(0)
        jp.log_btn.click()
        assert not jp.log_card.isVisible()


def test_the_engines_own_figures_lie_behind_a_fold(window, meshes):
    """"TIER1 4 of our surfaces" is for whoever reads a report. It stood between the sentences for the user."""
    from PySide6.QtWidgets import QLabel

    m, jp = window.model, window.preview.preview
    (job,) = read(window, meshes["figures.stl"])
    m.select(job.id)
    m.enqueue(job)
    assert wait_until(lambda: job.status == JobStatus.DONE and jp.log_btn.isVisible())

    def shown():
        assert wait_until(lambda: jp.log_card.isVisible())
        return [w.text() for w in jp.log_body.findChildren(QLabel) if not w.isHidden()], [b for b in jp.log_body.findChildren(type(jp.log_btn)) if b.text() == "Details for a report"]

    jp.log_btn.click()
    lines, folds = shown()
    assert "1 thread placed" in lines and not any("TIER1" in line for line in lines) and len(folds) == 1
    folds[0].click()
    lines, folds = shown()
    assert "TIER1 4 of our surfaces" in lines and "1 thread placed" in lines
    folds[-1].click()
    assert not any("TIER1" in line for line in shown()[0])
    # the report holds all of it, in its order
    text = bugreport.build(job, window.settings)
    assert text.index("TIER1 4 of our surfaces") < text.index("1 thread placed")


# ---------------------------------------------------------------- numbers and advice

def test_numbers_are_written_as_people_write_them():
    from mmm_app.model import length, plain
    from mmm_app.sidebar import format_time

    assert [plain(v) for v in (5000, 12345.6, 40, 1.25, 0.8, 0.00005, 999.7)] == ["5,000", "12,300", "40", "1.25", "0.8", "0.00005", "1,000"]
    assert [length(v) for v in (20.32, 2 * 25.4, 5000, 1234567, 800)] == ["20.32 mm", "50.8 mm", "5 m", "1,235 m", "800 mm"]
    assert [format_time(v) for v in (1.5, 9.97, 12.3, 59.6, 200, 3599.7, 7321.4)] == \
        ["1.5 s", "10 s", "12 s", "1 min 0 s", "3 min 20 s", "1 h 0 min", "2 h 2 min"]


def test_a_very_large_model_gets_advice_that_can_be_followed(model, settings, meshes):
    """It said "5e+03 units across. If it was made in a smaller unit than millimeters, change Units": there is none."""
    (job,) = add_and_read(model, meshes["huge.stl"])
    want = "Read as millimeters: 5 m across. If that is too big, scale it in the program that made it."
    row = next(i for i in job.mesh_check.issues if i.code == "scale")
    assert (row.problem, row.result) == ("The model is 5,000 units across", want)
    says = model._in_the_apps_words
    engine = "The model is 5e+03 units across. If it was made in a smaller unit than millimeters, change Units in the settings."
    assert says(job, engine, "cad") == "The model is 5,000 units across. " + want
    # a 3MF states its unit: the setting has no say there
    (project,) = add_and_read(model, meshes["tiny.3mf"])[1:]
    row = next(i for i in project.mesh_check.issues if i.code == "scale")
    assert (row.problem, row.result) == ("The model is 0.8 mm across", "That is by the unit the file states.")


def test_the_engines_advice_fits_the_window(model, meshes):
    (job,) = add_and_read(model, meshes["one.stl"])
    says = model._in_the_apps_words
    poor = "The converted shape doesn't follow the mesh everywhere. Try a higher quality, or another preset."
    assert says(job, poor, "cad").endswith("everywhere. The other preset, Smooth, may do better.")       # (CAD has no slider)
    assert says(job, poor, "smooth").endswith("Move the slider toward Better, or try CAD.")
    assert says(job, "3 faces failed. The details are in result.faults.json.", "cad") == "3 faces failed."
    assert says(job, "Something else.", "cad") == "Something else."


def test_how_close_it_is_never_contradicts_itself():
    from mmm_app.model import Fidelity

    text = Fidelity.from_event({"tolerance": 0.0125, "within2": 1.0, "max": 0.034}).summary()
    assert text == "Nearly all of the surface is within 0.025 mm of the mesh; the largest gap is 0.034 mm"
    text = Fidelity.from_event({"tolerance": 0.0125, "within2": 1.0, "max": 3.4e-11}).summary()
    assert text == "100.0% of the surface is within 0.025 mm of the mesh; the largest gap is less than 0.0001 mm"
    text = Fidelity.from_event({"tolerance": 2.6e-5, "within2": 1.0, "max": 1e-5}).summary("m")
    assert "within 0.000052 m" in text and "0.00001 m" in text


# ---------------------------------------------------------------- names and tips

def test_the_gear_its_window_and_its_menu_entry_have_one_name(window):
    from mmm_app.preferences import PreferencesDialog

    d = PreferencesDialog(window.settings, window.updates, window)
    entries = [a.text() for m in window.menuBar().actions() for a in m.menu().actions()]
    assert d.windowTitle() == "Settings" and "Settings…" in entries and "Preferences…" not in entries
    assert window.sidebar.header.settings_button.toolTip() == "Settings: theme, accent color, updates"
    # a whole build plate isn't split: the box is greyed here as it is in the column on the right
    window.settings.plateLayout = "plate"
    assert not d.split.isEnabled() and not window.settings_panel.split.isEnabled()
    window.settings.plateLayout = "parts"
    assert d.split.isEnabled()
    d.done(0)
    d.deleteLater()


def test_advanced_says_what_it_does(window):
    p = window.settings_panel
    assert p.adv_toggle.toolTip() == p.adv_toggle.accessibleName() == "Show the advanced settings"
    p.adv_toggle.click()
    assert p.adv_toggle.accessibleName() == "Hide the advanced settings"
    window.settings.useCustomTolerance = True
    p.tol.setValue(0)
    assert p.tol.text() == "Automatic" and "with CAD and with Smooth" in p.custom_tol.toolTip()


def test_the_update_note_promises_only_what_this_copy_can_do(window, monkeypatch):
    from types import SimpleNamespace

    from mmm_app import updater

    banner, c = window.sidebar.update_banner, window.updates
    c.info = SimpleNamespace(version="9.9.9")
    monkeypatch.setattr(updater, "install_target", lambda: (True, ""))
    c._set(state="available")
    assert "The app restarts by itself" in banner.sub.text() and "click to install" in window.sidebar.header.update_button.toolTip()
    monkeypatch.setattr(updater, "install_target", lambda: (False, "why"))
    c._set(state="available")
    assert "can't update itself" in banner.sub.text() and "install" not in window.sidebar.header.update_button.toolTip()


def test_a_long_folder_can_be_broken_into_lines():
    from mmm_app.settings_panel import breakable

    assert breakable(r"no: 'C:\\Users\\me'").replace("\u200b", "|") == "no: 'C:\\|Users\\|me'"


def test_the_start_screen_names_every_kind_of_file(window):
    from PySide6.QtWidgets import QLabel

    text = " ".join(w.text() for w in window.preview.empty.findChildren(QLabel))
    assert all(kind in text for kind in ("STL", "3MF", "OBJ", "PLY"))


# ---------------------------------------------------------------- states, and the report

def test_the_rows_say_which_files_wait_and_which_were_stopped(window, meshes):
    from mmm_app.sidebar import job_menu, job_subtitle

    m = window.model
    window.settings.parallelJobs = 1
    slow, one = read(window, meshes["very_slow.stl"], meshes["one.stl"])
    row = window.sidebar.rows[one.id]
    assert job_subtitle(one) == "1,234 triangles" and row.icon.toolTip() == "Ready to convert"
    m.convert_all()
    assert job_subtitle(one) == "Waiting · 1,234 triangles" and row.icon.toolTip() == "Waiting"
    m.select(one.id)
    # one word for one thing: Stop on the row, in its menu and below the queue
    assert [row.button_lay.itemAt(k).widget().toolTip() for k in range(row.button_lay.count())] == ["Stop"]
    assert "Stop" in [a.text() for a in job_menu(m, one, row).actions()]
    m.cancel(one)
    assert job_subtitle(one) == "Stopped · 1,234 triangles" and row.icon.toolTip() == "Stopped"
    m.cancel(slow)
    assert wait_until(lambda: m.is_idle) and slow.status.title == "Stopped"


def test_a_report_can_be_saved_on_a_file_without_a_problem(window, meshes, boxes, tmp_path, monkeypatch):
    """The release notes send people to Save Report for a result that looks wrong to them: it was offered only for a file the app
    itself found fault with."""
    from PySide6.QtWidgets import QFileDialog

    from mmm_app import system
    from mmm_app.sidebar import job_menu

    m = window.model
    assert not window.report_selected.isEnabled()
    (job,) = read(window, meshes["one.stl"])
    m.enqueue(job)
    assert wait_until(lambda: job.status == JobStatus.DONE)
    row = window.sidebar.rows[job.id]
    assert "Save Report…" in [a.text() for a in job_menu(m, job, row).actions()] and window.report_selected.isEnabled()
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a: (str(tmp_path / "r.txt"), "")))
    monkeypatch.setattr(system, "reveal", lambda paths: True)
    window.report_selected.trigger()
    assert "one.stl" in (tmp_path / "r.txt").read_text(encoding="utf-8") and "The report was saved" in boxes.asked[0]


def test_no_setting_is_named_that_the_app_doesnt_have(model, meshes):
    from mmm_app.model import take_error

    (job,) = add_and_read(model, meshes["one.stl"])
    take_error(job, {"message": "Windows didn't allow reading this file or saving the STEP file in that folder. Choose another "
                                "output folder in Save STEP files to."})
    assert job.error == "Windows didn't allow reading this file or saving the STEP file in that folder."
