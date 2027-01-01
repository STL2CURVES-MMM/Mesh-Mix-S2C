"""The wheel scrolls, and never changes a value.

On the way down the settings column the wheel changed what lay under the mouse, and saved it: Units went from millimeters to centimeters, meters and inches, and every file after that came
out 10, 1,000 or 25.4 times too big. Here it is turned over every widget of every window, whatever its kind, as a mouse turns it (through the window, not handed to the widget)."""
import ast
import inspect
import os

import pytest
from PySide6 import QtWidgets
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (QAbstractButton, QAbstractSlider, QAbstractSpinBox, QApplication, QComboBox, QDial, QLineEdit, QScrollArea, QScrollBar, QTabBar, QTabWidget,
                               QWidget)

from conftest import wait_until
from mmm_app import freecad_addon as fc
from mmm_app.widgets import ComboBox

APP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mmm_app")
HOLD_A_VALUE = (QComboBox, QAbstractSpinBox, QAbstractSlider)


def turn(top, at, notches):
    QTest.wheelEvent(top.windowHandle(), QPointF(at), QPoint(0, 120 * notches))
    QApplication.processEvents()


def what_stands(tops, settings):
    """Every setting, and what every control of these windows shows."""
    seen = [(n, getattr(settings, n)) for n in settings.fields()]
    name = lambda w: type(w).__name__ + " " + w.accessibleName()        # noqa: E731
    for w in (w for t in tops for w in t.findChildren(QWidget)):
        if isinstance(w, QComboBox):
            seen.append((name(w), w.currentIndex()))
        elif isinstance(w, QAbstractSlider) and not isinstance(w, QScrollBar):
            seen.append((name(w), w.value()))
        elif isinstance(w, QAbstractSpinBox):
            seen.append((name(w), w.text()))
        elif isinstance(w, QAbstractButton):
            seen.append((name(w), w.isChecked()))
        elif isinstance(w, QLineEdit):
            seen.append((name(w), w.text()))
        elif isinstance(w, QTabBar):
            seen.append((name(w), w.currentIndex()))
        elif hasattr(w, "options") and hasattr(w, "index"):         # (the switch between the mesh and the STEP)
            seen.append((name(w), w.index))
    return seen


def column_of(w, top):
    while w is not None and w is not top:
        w = w.parentWidget()
        if isinstance(w, QScrollArea) and w.verticalScrollBar().maximum() > 0:
            return w
    return None


def over_everything(top, settings):
    """Turns the wheel over the middle of every widget that can be seen; the controls with a value it came over."""
    QApplication.processEvents()
    met = []
    first = what_stands([top], settings)
    focus = QApplication.focusWidget()
    for w in [x for x in top.findChildren(QWidget) if x.isVisible() and not isinstance(x, QScrollBar)]:
        column = column_of(w, top)
        if column is not None and w is not column.viewport() and column.widget() is not w:
            column.ensureWidgetVisible(w, 0, 20)
        at = w.mapTo(top, w.rect().center())
        there = top.childAt(at)
        while there is not None and there is not w:
            there = there.parentWidget()
        if there is None:
            continue                # (it is scrolled out of sight, or something lies over its middle)
        for notches in (-1, 1, -1, -1):
            turn(top, at, notches)
            assert what_stands([top], settings) == first, f"the wheel over a {type(w).__name__} ({w.accessibleName() or w.objectName()}) changed something"
        assert QApplication.focusWidget() is focus, f"the wheel over a {type(w).__name__} took the keyboard"
        if isinstance(w, HOLD_A_VALUE):
            met.append(w)
    return met


@pytest.fixture
def full(window, meshes):
    """The main window with two files, one of them converted, and Advanced open."""
    m = window.model
    m.add([meshes["my_parts.3mf"], meshes["one.stl"]])
    assert wait_until(lambda: m.jobs and m.is_idle and all(j.status.name == "READY" for j in m.jobs))
    m.convert_all()
    assert wait_until(lambda: m.is_idle)
    window.settings_panel._toggle_advanced()
    window.settings.useCustomTolerance = True
    window.settings_panel.setFixedWidth(560)        # (without a screen there are no fonts, and every word takes twice its room: boxes lay outside the column)
    window.settings.preset, window.settings.autoQuality = "smooth", False           # (the slider is there only then)
    window.resize(1500, window.minimumHeight())
    bar = window.settings_panel.scroll.verticalScrollBar()
    assert wait_until(lambda: bar.maximum() > 200), (bar.maximum(), window.size())
    return window


def test_over_the_main_window(full):
    met = over_everything(full, full.settings)
    panel = full.settings_panel
    assert {panel.unit, panel.layout_combo, panel.max_faces, panel.parallel, panel.tol, panel.slider} <= set(met)
    assert set(met) == {w for w in full.findChildren(QWidget) if isinstance(w, HOLD_A_VALUE) and w.isVisible() and not isinstance(w, QScrollBar)}


def test_the_settings_column_scrolls_from_wherever_the_mouse_is(full):
    column = full.settings_panel.scroll
    bar = column.verticalScrollBar()
    over = set()
    for w in [x for x in column.widget().findChildren(QWidget) if x.isVisible()]:
        column.ensureWidgetVisible(w, 0, 60)
        for notches in (-1, 1):             # (down, or up for what stands at the end of the column)
            before = bar.value()
            at = w.mapTo(full, w.rect().center())
            if column.viewport().rect().contains(w.mapTo(column.viewport(), w.rect().center())):
                turn(full, at, notches)
                if bar.value() != before:
                    over.add(w)
                    break
    still = [w for w in column.widget().findChildren(QWidget) if w.isVisible() and w not in over and column.viewport().rect().contains(w.mapTo(column.viewport(), w.rect().center()))]
    assert not still, [(type(w).__name__, w.accessibleName()) for w in still]
    assert len(over) > 40


@pytest.mark.parametrize("left_on", ["the arrow", "the boxes"])
def test_the_way_down_to_the_plug_ins(full, left_on):
    """What was done to find it: Advanced opened with its arrow, the mouse left there, the wheel turned down."""
    panel, settings = full.settings_panel, full.settings
    bar = panel.scroll.verticalScrollBar()
    bar.setValue(0)
    panel.scroll.ensureWidgetVisible(panel.adv_toggle)
    QApplication.processEvents()
    before = what_stands([full], settings)
    at = panel.adv_toggle.mapTo(full, panel.adv_toggle.rect().center())
    if left_on == "the boxes":
        at.setX(panel.unit.mapTo(full, panel.unit.rect().center()).x())
    for _ in range(60):
        turn(full, at, -1)
    assert bar.value() == bar.maximum()
    assert what_stands([full], settings) == before and settings.unit == "mm" and settings.parallelJobs == 2 and settings.plateLayout == "parts"


def test_over_the_other_windows(full):
    from mmm_app.credits import CreditsDialog
    from mmm_app.export_dialog import ExportDialog
    from mmm_app.preferences import PreferencesDialog
    from mmm_app.update_ui import UpdateDialog

    m, s = full.model, full.settings
    met = {}
    for d in (CreditsDialog(full), PreferencesDialog(s, full.updates, full), ExportDialog(m, s, m.unexported_jobs, full), UpdateDialog(full.updates, full)):
        d.show()
        met[type(d).__name__] = len(over_everything(d, s))
        d.close()
    assert met["PreferencesDialog"] == 4, met


def test_over_the_window_in_freecad(freecad_plug_in, settings):
    d = freecad_plug_in.ConvertDialog([], ["part.stl"], None)
    d.show()
    met = over_everything(d, settings)
    assert {d.preset, d.unit, d.quality} == set(met)
    d.close()


def test_an_open_list_still_scrolls(qapp):
    box = ComboBox()
    box.addItems([str(i) for i in range(200)])
    box.setMaxVisibleItems(8)
    box.show()
    box.showPopup()
    QApplication.processEvents()
    view = box.view()
    bar = view.verticalScrollBar()
    assert bar.maximum() > 0 and bar.value() == 0
    top = view.window()
    turn(top, view.viewport().mapTo(top, view.viewport().rect().center()), -1)
    assert bar.value() > 0 and box.currentIndex() == 0
    box.hidePopup()
    box.close()


def test_a_click_and_the_arrow_keys_still_change_it(full):
    panel = full.settings_panel
    for box, key, before in ((panel.unit, Qt.Key.Key_Down, "mm"), (panel.parallel, Qt.Key.Key_Up, 2)):
        panel.scroll.ensureWidgetVisible(box)
        box.setFocus()
        QTest.keyClick(box, key)
        assert (full.settings.unit if box is panel.unit else full.settings.parallelJobs) != before
    assert box.focusPolicy() == Qt.FocusPolicy.StrongFocus


def test_no_window_makes_qts_own():
    """One added later in a window that the tests above don't open is found here: whatever Qt has that takes the wheel is made only by way of the app's own kinds."""
    takes = {n for n, c in inspect.getmembers(QtWidgets, inspect.isclass) if issubclass(c, (*HOLD_A_VALUE, QTabBar, QTabWidget)) and c is not QScrollBar}
    assert {"QComboBox", "QFontComboBox", "QSpinBox", "QDoubleSpinBox", "QDateEdit", "QSlider", "QDial", "QTabWidget"} <= takes and issubclass(QDial, QAbstractSlider)
    made, files = [], [os.path.join(APP, n) for n in os.listdir(APP) if n.endswith(".py")] + [os.path.join(fc.bundled_folder(), "meshmix_freecad.py")]
    for path in files:
        with open(path, encoding="utf-8") as f:
            tree = ast.parse(f.read())
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                name = getattr(node.func, "attr", getattr(node.func, "id", None))
                if name in takes:
                    made.append((os.path.basename(path), node.lineno, name))
            if isinstance(node, ast.ClassDef) and takes & {getattr(b, "attr", getattr(b, "id", None)) for b in node.bases}:
                hands_on = any(getattr(b, "id", None) == "HandsOnTheWheel" for b in node.bases) or any(isinstance(x, ast.FunctionDef) and x.name == "wheelEvent" for x in node.body)
                if not hands_on:
                    made.append((os.path.basename(path), node.lineno, node.name))
    assert len(files) > 20 and not made, made
