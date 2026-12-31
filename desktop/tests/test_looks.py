"""How the app looks: the theme's own colors everywhere, few text sizes, one main button at a time, a calm start and end."""
import pytest

from conftest import wait_until
from mmm_app import theme
from mmm_app.model import JobStatus


def add(window, meshes, *names):
    m = window.model
    before = len(m.jobs)
    m.add([meshes[n] for n in names])
    assert wait_until(lambda: len(m.jobs) == before + len(names) and not any(j.status == JobStatus.INSPECTING for j in m.jobs))
    return m.jobs[before:]


def every(top, *kinds):
    return [w for k in kinds for w in top.findChildren(k)]


@pytest.fixture(autouse=True)
def dark_again():
    yield
    theme.apply_theme("dark")
    theme.set_accent("matte")


# ---------------------------------------------------------------- the theme's own colors

@pytest.mark.parametrize("look", ["light", "original"])
def test_no_color_stays_behind_from_dark(window, meshes, look):
    """In Light "Mesh is clean", "Stop all" and a file's error kept the pale colors of Dark."""
    broken, slow, one = add(window, meshes, "broken.stl", "very_slow.stl", "one.stl")
    window.settings.theme = look
    window.model.select(one.id)
    window.model.enqueue(slow)
    jp, side = window.preview.preview, window.sidebar
    assert wait_until(lambda: side.stop.isVisible() and jp.mesh_pill.isVisible())
    assert jp.mesh_pill.color == theme.GOOD and theme.GOOD != theme.THEMES["dark"]["GOOD"]
    assert side.stop.color() == theme.BAD
    assert theme.css(theme.BAD) in side.rows[broken.id].error.styleSheet()
    window.model.cancel_all()
    assert wait_until(lambda: window.model.is_idle)


def test_the_rows_of_the_mesh_check_follow_the_theme(window, meshes):
    from mmm_app.widgets import IconLabel

    add(window, meshes, "holes.stl")
    jp = window.preview.preview
    window.settings.theme = "light"
    assert wait_until(lambda: jp.mesh_card.isVisible())
    rows = [jp.mesh_rows.itemAt(i).layout() for i in range(jp.mesh_rows.count())]
    icons = [r.itemAt(0).widget() for r in rows if r is not None]
    assert icons and all(isinstance(i, IconLabel) and i.color == theme.GOOD for i in icons)


# ---------------------------------------------------------------- the words

def test_few_text_sizes_and_none_too_small(window, meshes):
    from mmm_app.credits import CreditsDialog
    from mmm_app.export_dialog import ExportDialog
    from mmm_app.preferences import PreferencesDialog
    from mmm_app.widgets import ElidedLabel, FileTab, Label, Pill, SectionLabel, StatChip, _Button

    add(window, meshes, "my_parts.3mf", "holes.stl", "broken.stl")
    window.model.convert_all()
    assert wait_until(lambda: window.model.is_idle)
    tops = [window, CreditsDialog(window), PreferencesDialog(window.settings, window.updates, window),
            ExportDialog(window.model, window.settings, window.model.unexported_jobs, window)]
    sizes = {}
    for t in tops:
        for w in every(t, Label, ElidedLabel, Pill, SectionLabel, _Button):
            sizes.setdefault(w.font().pixelSize(), w)
        for w in t.findChildren(StatChip):
            sizes.setdefault(w.lf.pixelSize(), w), sizes.setdefault(w.vf.pixelSize(), w)
        for w in t.findChildren(FileTab):
            sizes.setdefault(w.bf.pixelSize(), w)
    assert set(sizes) <= set(theme.TEXT_SIZES) and min(theme.TEXT_SIZES) >= 11, sizes


def test_only_the_log_is_in_a_typewriters_font(window, meshes):
    """Paths, counts and the result's figures were in Courier New."""
    from mmm_app.widgets import ElidedLabel, Label, StatChip

    one, = add(window, meshes, "one.stl")
    window.model.enqueue(one)
    assert wait_until(lambda: one.status == JobStatus.DONE)
    fixed = theme.font(12, mono=True).families()[0]
    assert fixed != "Courier New" and fixed != theme.font(12).families()[0]
    jp = window.preview.preview
    jp._toggle_log()
    log = jp.log_body.findChildren(Label)
    assert log and all(x.font().families()[0] == fixed for x in log)
    others = [w.font() for w in every(window, Label, ElidedLabel) if w not in log] + [c.vf for c in window.findChildren(StatChip)]
    assert len(others) > 20 and not any(f.families()[:1] == [fixed] or f.family() == "Courier New" for f in others)


def test_the_headings_of_the_update_notes_are_not_larger_than_the_title(qapp):
    from PySide6.QtGui import QTextCursor, QTextDocument

    from mmm_app.update_ui import quiet_headings

    doc = QTextDocument()
    doc.setMarkdown("Before.\n\n# Big\n\n## Fixed\n\n- A thing\n")
    quiet_headings(doc)
    sizes = []
    for i in range(doc.blockCount()):
        c = QTextCursor(doc.findBlockByNumber(i))
        c.movePosition(QTextCursor.MoveOperation.Right)
        sizes.append(c.charFormat().font().pointSizeF())
    assert len(sizes) == 4 and len(set(sizes)) == 1


# ---------------------------------------------------------------- the accent color: what is chosen, and what to press next

def accent_pixels(w):
    """How much of a control is near the accent color's hue."""
    a = theme.accent().hslHueF()
    im = w.grab().toImage()
    near = 0
    for x in range(im.width()):
        for y in range(im.height()):
            c = im.pixelColor(x, y)
            near += c.hslSaturationF() > 0.35 and abs(c.hslHueF() - a) < 0.06
    return near / (im.width() * im.height())


def test_only_what_is_chosen_or_next_has_the_accent_color(window, meshes):
    """A finished file had it on its name, the edges button, a pill, its line in the queue and two of its figures as well."""
    window.settings.accent = "pink"
    window.settings.outputMode, window.settings.outputFolder = "custom", ""
    one, parts = add(window, meshes, "one.stl", "my_parts.3mf")
    m, jp = window.model, window.preview.preview
    m.convert_all()
    assert wait_until(lambda: m.is_idle)
    m.select(one.id)
    assert wait_until(lambda: jp.export_pill.isVisible() and jp.edges_btn.isVisible())
    name = jp.tab_lay.itemAt(0).widget()
    row = window.sidebar.rows[one.id]
    quiet = dict(name=name, edges=jp.edges_btn, pill=jp.export_pill, line=row.sub, figures=jp.chips)
    assert {k: round(accent_pixels(w), 3) for k, w in quiet.items() if accent_pixels(w) > 0} == {}
    assert accent_pixels(window.settings_panel.export) > 0.5 and accent_pixels(row) > 0
    # the parts of a project are a choice: the one on screen has it
    m.select(parts.id)
    assert wait_until(lambda: jp.tab_lay.count() > 2)
    assert accent_pixels(jp.tab_lay.itemAt(0).widget()) > 0 and accent_pixels(jp.tab_lay.itemAt(1).widget()) == 0


# ---------------------------------------------------------------- one main button at a time

def main_buttons(window):
    """The filled buttons that can be seen."""
    from mmm_app.widgets import AccentButton

    return [b.text() for b in window.findChildren(AccentButton) if b.isVisible() and b.prominent]


def test_the_one_main_button_is_the_next_thing_to_do(window, meshes, tmp_path):
    """A finished file had two filled export buttons, a dead Convert and a tinted Convert again in one corner."""
    m, s, panel = window.model, window.settings, window.settings_panel
    s.outputMode, s.outputFolder = "custom", str(tmp_path / "out")
    add(window, meshes, "one.stl", "holes.stl")
    assert main_buttons(window) == ["Convert 2 files"] and not panel.status_row.isVisible()
    m.enqueue(m.jobs[0])
    assert wait_until(lambda: m.jobs[0].status == JobStatus.DONE)
    assert main_buttons(window) == ["Convert 1 file"] and panel.export.isVisible()
    m.convert_all()
    assert wait_until(lambda: m.is_idle)
    assert main_buttons(window) == ["Export 2 STEP files…"] and not panel.convert.isVisible() and panel.again.isVisible()
    assert window.preview.preview.export_btn.isVisible() and window.preview.preview.export_btn.text() == "Export This File…"
    m.request_export(m.unexported_jobs)
    window.export_dialog.start_export()
    assert wait_until(lambda: window.export_dialog is None and m.jobs[1].is_exported)
    assert main_buttons(window) == [] and not panel.convert.isVisible()
    assert panel.status.text() == "Everything is exported" and panel.status_icon.isVisible()
    # one that failed can be tried again, but the results come first
    m.add([meshes["will_crash.stl"], meshes["overlap.stl"]])
    assert wait_until(lambda: len(m.jobs) == 4 and m.is_idle)
    m.convert_all()
    assert wait_until(lambda: m.is_idle)
    assert main_buttons(window) == ["Export 1 STEP file…"] and panel.convert.isVisible() and panel.convert.text() == "Convert 1 file"
    m.remove(m.jobs[2])
    # a new file: Convert is back
    add(window, meshes, "sculpt.stl")
    assert main_buttons(window) == ["Convert 1 file"]


def test_a_run_shows_how_far_it_is_where_the_button_was(window, meshes):
    m, s, panel = window.model, window.settings, window.settings_panel
    s.parallelJobs = 1
    first, = add(window, meshes, "one.stl")
    m.convert_all()
    assert wait_until(lambda: m.is_idle) and not panel.run_bar.isVisible()
    slow, wait = add(window, meshes, "very_slow.stl", "holes.stl")
    m.convert_all()
    assert wait_until(lambda: slow.status == JobStatus.CONVERTING and slow.progress > 0)
    assert panel.run_bar.isVisible() and panel.status.text() == "Converting 1 file · 1 waiting" and not panel.convert.isVisible()
    # the file finished before the run doesn't count
    assert panel.run_progress() == pytest.approx(slow.progress / 2)
    # a file that fails in it does
    m.cancel(wait)
    crash, = add(window, meshes, "will_crash.stl")
    s.parallelJobs = 2
    m.enqueue(crash)
    assert wait_until(lambda: crash.status == JobStatus.FAILED)
    m.enqueue(wait)
    m.cancel(wait)
    assert wait_until(lambda: panel.run_bar.value == pytest.approx((1 + slow.progress) / 2), 3)
    # (the ones stopped no longer count) and after the last one the bar goes and Convert is back
    assert panel.status.text() == "Converting 1 file" and panel.convert.text() == "Convert 2 files" and panel.run_bar.isVisible()
    m.cancel(slow)
    assert wait_until(lambda: m.is_idle and not panel.run_bar.isVisible())
    assert not panel.run_timer.isActive() and main_buttons(window) == ["Convert 3 files"] and panel.run_progress() is None


def test_a_file_that_cannot_be_read_is_said_below(window, meshes):
    add(window, meshes, "broken.stl")
    panel = window.settings_panel
    assert panel.status.text() == "1 file couldn't be read" and panel.status_icon.color == theme.WARN
    assert main_buttons(window) == []


# ---------------------------------------------------------------- the start screen, the presets and the drop area

def test_the_start_screen_has_one_thing_to_press(window, monkeypatch):
    """Three chips looked like buttons, and the only filled button, Convert, was dead."""
    from PySide6.QtWidgets import QFileDialog

    asked = []
    monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *a, **kw: asked.append(a) or ([], ""))
    assert main_buttons(window) == ["Add Files…"]
    window.preview.empty.add.click()
    assert len(asked) == 1


def test_choosing_a_preset_moves_nothing(window):
    """The check mark took its room from the words: the chosen card grew by a line, and all below it moved."""
    cards = window.settings_panel.preset_cards

    def heights():
        for c in cards:
            c.layout().invalidate()
        return [[c.layout().heightForWidth(w) for w in range(240, 900, 10)] for c in cards]

    before = heights()
    window.settings.preset = "smooth"
    assert heights() == before
    assert [c.check.isVisible() for c in cards] == [False, True]


def test_the_drop_area_makes_room_for_the_queue(window, meshes):
    drop = window.sidebar.drop
    tall = drop.height()
    one, = add(window, meshes, "one.stl")
    assert drop.height() < tall / 2
    drop.set_targeted(True)
    assert not drop.grab().isNull()         # (its line is drawn in both states)
    drop.set_targeted(False)
    window.model.remove(one)
    assert drop.height() == tall


# ---------------------------------------------------------------- the export window

def test_the_export_window_shows_a_folder_once(window, meshes, tmp_path):
    """The same long folder stood in every row, and the fourth of four files was cut off."""
    import shutil

    from mmm_app.export_dialog import ExportDialog

    m, s = window.model, window.settings
    s.outputMode = "subfolder"
    add(window, meshes, "one.stl", "holes.stl", "my_parts.3mf")
    other = tmp_path / "another folder" / "Lid.stl"
    other.parent.mkdir()
    shutil.copy(meshes["one.stl"], other)
    m.convert_all()
    assert wait_until(lambda: m.is_idle)
    d = ExportDialog(m, s, m.unexported_jobs, window)
    d.show()
    assert len(d.rows) == 4 and not any(r.dest_row.isVisible() for r in d.rows)
    assert d.where.isVisible() and d.where.text().endswith("STEP Files")
    d.layout().activate()
    wait_until(lambda: False, 0.1)
    assert all(r.visibleRegion().boundingRect().height() == r.height() for r in d.rows)
    # a chosen folder stands there already
    s.outputFolder, s.outputMode = str(tmp_path), "custom"
    assert not d.where.isVisible() and not any(r.dest_row.isVisible() for r in d.rows)
    s.outputMode = "subfolder"
    d.done(0)
    # files from two folders: each row says where its own goes
    m.add([str(other)])
    assert wait_until(lambda: m.jobs[-1].status == JobStatus.READY)
    m.enqueue(m.jobs[-1])
    assert wait_until(lambda: m.is_idle)
    d = ExportDialog(m, s, m.unexported_jobs, window)
    d.show()
    assert all(r.dest_row.isVisible() for r in d.rows) and not d.where.isVisible()
    assert "another folder" in d.rows[-1].dest.text()
    d.done(0)


# ---------------------------------------------------------------- one spacing grid

@pytest.mark.parametrize("size", [(1080, 640), (1280, 780)])
def test_the_three_columns_have_the_same_margins(window, meshes, size):
    """At the top and at the bottom they stood on 16, 12 and 16."""
    from PySide6.QtCore import QPoint

    window.resize(*size)
    one, = add(window, meshes, "one.stl")
    window.model.enqueue(one)
    assert wait_until(lambda: window.model.is_idle and window.preview.preview.export_btn.isVisible())
    wait_until(lambda: False, 0.2)
    side, jp, panel = window.sidebar, window.preview.preview, window.settings_panel
    below = {n: (col.height() - w.mapTo(col, QPoint(0, w.height())).y())
             for n, col, w in (("queue", side, side.add), ("view", jp, jp.export_btn), ("panel", panel, panel.again))}
    assert below == dict.fromkeys(below, theme.EDGE)
    left = {n: w.mapTo(col, QPoint(0, 0)).x() for n, col, w in
            (("queue", side, side.add), ("figures", jp, jp.chips), ("path", jp, jp.path), ("panel", panel, panel.again), ("cards", panel, panel.preset_cards[0]))}
    assert left == dict.fromkeys(left, theme.EDGE)


def test_the_cards_on_the_right_keep_their_width_when_the_column_scrolls(window):
    panel = window.settings_panel
    area, bar = panel.scroll, panel.scroll.verticalScrollBar()

    def beside_the_cards():
        return area.width() - area.viewport().width() + area.widget().layout().contentsMargins().right()

    window.resize(1280, 1000)
    assert wait_until(lambda: bar.maximum() == 0) and beside_the_cards() == theme.EDGE
    panel.adv_toggle.click()
    assert wait_until(lambda: bar.maximum() > 0)
    wait_until(lambda: False, 0.2)
    assert area.viewport().width() < area.width() and beside_the_cards() == theme.EDGE


def test_the_windows_fit_a_small_laptops_screen(window, meshes, tmp_path):
    """1920 x 1080 at 150 per cent leaves 672; and no window is higher than its words need."""
    import shutil

    from mmm_app.credits import CreditsDialog
    from mmm_app.export_dialog import ExportDialog
    from mmm_app.preferences import PreferencesDialog

    m = window.model
    window.settings.outputMode = "subfolder"
    paths = []
    for i in range(8):
        (tmp_path / str(i)).mkdir()
        paths.append(shutil.copy(meshes["one.stl"], tmp_path / str(i) / "Lid.stl"))
    m.add(paths)
    assert wait_until(lambda: len(m.jobs) == 8 and all(j.status == JobStatus.READY for j in m.jobs), 30)
    m.convert_all()
    assert wait_until(lambda: m.is_idle, 40)
    for d in (ExportDialog(m, window.settings, m.unexported_jobs, window), PreferencesDialog(window.settings, window.updates, window),
              CreditsDialog(window)):
        d.show()
        wait_until(lambda: False, 0.1)
        assert d.height() <= 640, type(d).__name__
        last = max(w.mapTo(d, w.rect().bottomLeft()).y() for w in d.children() if w.isWidgetType() and w.isVisible() and w.parentWidget() is d)
        assert d.height() - last <= theme.EDGE + 2, type(d).__name__
        d.done(0)


def test_in_the_smallest_window_nothing_is_cut_through(window, meshes, tmp_path):
    """The headline lost its first and last letter, and a single file's name was cut beside an arrow to no other tab."""
    import shutil

    window.resize(1080, 640)
    wait_until(lambda: False, 0.1)
    from mmm_app.widgets import Label

    for w in window.preview.empty.findChildren(Label):
        assert w.wordWrap() and w.width() <= window.preview.width() - 2 * theme.EDGE and w.height() >= w.heightForWidth(w.width())
    long = shutil.copy(meshes["one.stl"], tmp_path / "A mounting bracket with a rather long name.stl")
    window.model.add([str(long)])
    assert wait_until(lambda: window.model.jobs and window.model.jobs[0].status == JobStatus.READY)
    window.model.convert_all()
    jp = window.preview.preview
    assert wait_until(lambda: jp.export_btn.isVisible())
    wait_until(lambda: False, 0.2)
    tab, area = jp.tab_lay.itemAt(0).widget(), jp.tab_area
    assert not area.back.isVisible() and not area.more.isVisible() and tab.visibleRegion().boundingRect().width() == tab.width()


def test_a_long_error_in_the_queue_ends_with_dots(window, meshes):
    """It was cut through its first and its last line."""
    from PySide6.QtGui import QFontMetrics

    job, = add(window, meshes, "will_crash.stl")
    job.error = "The converter stopped unexpectedly. " * 12
    job.status = JobStatus.FAILED
    row = window.sidebar.rows[job.id]
    row.refresh()
    e = row.error
    assert wait_until(lambda: e.isVisible() and e.text().endswith("…"))
    wait_until(lambda: False, 0.1)
    assert e.text().endswith("…") and e.toolTip() == job.error and e.heightForWidth(e.width()) <= e.height() <= e.maximumHeight()
    assert e.maximumHeight() == 3 * QFontMetrics(e.font()).lineSpacing()
    # a short one is shown whole, on no more lines than it needs
    job.error = "Too thin."
    row.refresh()
    assert wait_until(lambda: e.text() == "Too thin." and e.height() < 30)


def test_the_accents_dots_are_the_accents_of_the_theme(window):
    """In Light, whose accents are deeper, the list showed Dark's."""
    from mmm_app.preferences import PreferencesDialog

    d = PreferencesDialog(window.settings, window.updates, window)
    dot = lambda i: d.accent.itemIcon(i).pixmap(20, 20).toImage().pixelColor(10, 10).name()
    for look in ("dark", "light", "original"):
        window.settings.theme = look
        for i in range(d.accent.count()):
            window.settings.accent = d.accent.itemData(i)
            assert dot(i) == theme.accent().name(), (look, d.accent.itemText(i))
    d.done(0)


def test_the_export_window_is_as_high_as_it_needs_at_once(window, meshes):
    """After "A folder I choose" it kept the height of the row that had gone, and its lines stood apart."""
    m, s = window.model, window.settings
    s.outputMode, s.outputFolder = "subfolder", ""
    m.add([meshes["one.stl"]])
    assert wait_until(lambda: m.jobs[0].status == JobStatus.READY)
    m.convert_all()
    assert wait_until(lambda: m.is_idle)
    m.request_export(m.jobs)
    d = window.export_dialog
    for mode in ("custom", "sameFolder", "subfolder", "custom"):
        s.outputMode = mode
        at_once = d.height()
        for _ in range(3):
            window.repaint()
            wait_until(lambda: False, 0.05)
        assert at_once == d.layout().heightForWidth(d.width()), mode
    d.reject()
