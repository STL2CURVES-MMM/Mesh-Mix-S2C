"""The app without a mouse: Tab reaches every control, one sees where it is, and the arrows go through the queue."""
import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from conftest import wait_until
from mmm_app.model import JobStatus
from mmm_app.sidebar import JobRow
from mmm_app.widgets import FileTab, IconButton, PresetCard, Segmented


@pytest.fixture
def filled(window, meshes):
    m = window.model
    m.add([meshes["one.stl"], meshes["my_parts.3mf"], meshes["holes.stl"]])
    assert wait_until(lambda: all(j.status == JobStatus.READY for j in m.jobs))
    m.select(m.jobs[1].id)
    window.activateWindow()
    assert wait_until(lambda: window.isActiveWindow() and window.preview.preview.segment.isVisible())
    return window


def press(key):
    QTest.keyClick(QApplication.focusWidget(), key)
    QApplication.processEvents()


def changed(w):
    """How many pixels of the control the keyboard is on say so."""
    on = w.grab().toImage()
    w.clearFocus()
    off = w.grab().toImage()
    w.setFocus(Qt.FocusReason.TabFocusReason)
    return sum(on.pixel(x, y) != off.pixel(x, y) for x in range(on.width()) for y in range(on.height()))


def test_tab_reaches_everything_and_shows_where_it_is(filled):
    stops, unseen = [], []
    QTest.keyClick(filled, Qt.Key.Key_Tab)
    while QApplication.focusWidget() not in stops:
        w = QApplication.focusWidget()
        stops.append(w)
        if not changed(w):
            unseen.append((type(w).__name__, w.accessibleName()))
        press(Qt.Key.Key_Tab)
    kinds = [type(w) for w in stops]
    assert kinds.count(JobRow) == 3 and kinds.count(PresetCard) == 2 and kinds.count(FileTab) == 2 and Segmented in kinds
    assert filled.settings_panel.convert in stops
    # in the order one reads: the queue, the parts' tabs, the view, the presets, Convert; the selected row's buttons after it
    order = [kinds.index(JobRow), kinds.index(FileTab), kinds.index(Segmented), kinds.index(PresetCard)]
    order.append(stops.index(filled.settings_panel.convert))
    assert order == sorted(order)
    row = stops.index(filled.sidebar.rows[filled.model.jobs[1].id])
    assert kinds[row + 1] is IconButton
    assert unseen == []


def test_the_queue_goes_by_the_arrows(filled):
    m, rows = filled.model, filled.sidebar.rows
    rows[m.jobs[0].id].setFocus(Qt.FocusReason.TabFocusReason)
    press(Qt.Key.Key_Space)
    assert m.selection == m.jobs[0].id
    press(Qt.Key.Key_Down)
    press(Qt.Key.Key_Down)
    press(Qt.Key.Key_Down)
    assert m.selection == m.jobs[2].id and QApplication.focusWidget() is rows[m.jobs[2].id]
    press(Qt.Key.Key_Up)
    assert m.selection == m.jobs[1].id


def test_presets_view_and_tabs_answer_to_keys(filled):
    s, jp = filled.settings, filled.preview.preview
    filled.settings_panel.preset_cards[1].setFocus(Qt.FocusReason.TabFocusReason)
    press(Qt.Key.Key_Space)
    assert s.preset == "smooth"
    jp.segment.setFocus(Qt.FocusReason.TabFocusReason)
    press(Qt.Key.Key_Right)
    assert jp.mode == "result"
    press(Qt.Key.Key_Left)
    assert jp.mode == "mesh"
    # a part chosen by key keeps the focus, though its tab is made anew
    jp.tab_lay.itemAt(1).widget().setFocus(Qt.FocusReason.TabFocusReason)
    press(Qt.Key.Key_Space)
    f = QApplication.focusWidget()
    assert filled.model.jobs[1].selected_part == 1 and isinstance(f, FileTab) and f.title == "Right"


def test_a_click_draws_no_line(filled):
    row = filled.sidebar.rows[filled.model.jobs[2].id]
    QTest.mouseClick(row, Qt.MouseButton.LeftButton)
    assert filled.model.selection == filled.model.jobs[2].id and not row.by_key


def test_what_the_keyboard_is_on_is_scrolled_into_view(filled):
    """In the smallest window, with everything in the right column open."""
    filled.resize(1080, 640)
    filled.settings.preset, filled.settings.useCustomTolerance = "smooth", True
    filled.settings_panel.adv_toggle.click()
    QApplication.processEvents()
    seen, hidden = [], []
    QTest.keyClick(filled, Qt.Key.Key_Tab)
    while QApplication.focusWidget() not in seen:
        w = QApplication.focusWidget()
        seen.append(w)
        if w.visibleRegion().boundingRect().height() < w.height():
            hidden.append((type(w).__name__, w.accessibleName()))
        press(Qt.Key.Key_Tab)
    assert len(seen) > 25 and hidden == []
