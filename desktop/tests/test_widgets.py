"""Small pieces of the window: rows that are thrown away must never show up
as windows of their own."""
from PySide6.QtCore import QEvent, QObject
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from mmm_app.widgets import Label, clear_layout, hbox


class _Shown(QObject):
    """Notes every window that is shown, other than the one we opened."""

    def __init__(self, ours):
        super().__init__()
        self.ours = ours
        self.strays = []

    def eventFilter(self, obj, ev):
        if ev.type() == QEvent.Type.Show and isinstance(obj, QWidget) and obj.isWindow() and obj is not self.ours:
            self.strays.append(obj.metaObject().className())
        return False


def test_cleared_rows_never_become_windows(qapp):
    """A row added to a visible card and cleared again before the event loop
    ran (two progress updates in a row) flashed on screen as a small blank
    window of its own: 154 times in 104 seconds in a recording, up to 13 at
    once. Rows are in a plain layout and in a nested one, as in the cards."""
    win = QWidget()
    lay = QVBoxLayout(win)
    win.show()
    qapp.processEvents()
    watch = _Shown(win)
    qapp.installEventFilter(watch)
    try:
        for _ in range(3):
            lay.addWidget(Label("The surface passes through itself in 254 places."))
            lay.addLayout(hbox(Label("icon"), Label("348 duplicate triangles.")))
            clear_layout(lay)
        for _ in range(5):
            qapp.processEvents()
        assert watch.strays == []
        assert [w for w in QApplication.topLevelWidgets() if w.isVisible() and w is not win] == []
        assert lay.count() == 0
    finally:
        qapp.removeEventFilter(watch)
        win.close()


def test_no_stray_windows_through_a_whole_conversion(qapp, tmp_path, monkeypatch, meshes):
    """The real window, reading and converting files whose cards have rows
    (mesh problems, checks, a log): nothing but the window itself is shown."""
    from conftest import wait_until
    from mmm_app import theme
    from mmm_app.main_window import MainWindow
    from mmm_app.model import JobStatus
    from mmm_app.settings import Settings

    monkeypatch.setenv("MMM_SETTINGS_FILE", str(tmp_path / "window.ini"))
    qapp.setStyleSheet(theme.stylesheet())
    w = MainWindow(Settings())
    w.show()
    qapp.processEvents()
    watch = _Shown(w)
    qapp.installEventFilter(watch)
    try:
        m = w.model
        m.add([meshes["crossing.stl"], meshes["holes.stl"], meshes["with_issues.stl"], meshes["my_parts.3mf"]])
        assert wait_until(lambda: all(j.status == JobStatus.READY for j in m.jobs))
        for j in m.jobs:
            m.select(j.id)
            w.preview.preview.show_log = True
            for _ in range(20):  # progress updates arriving faster than the event loop turns
                j.touch()
            qapp.processEvents()
        m.convert_all()
        assert wait_until(lambda: m.is_idle)
        for j in m.jobs:
            m.select(j.id)
            for _ in range(20):
                j.touch()
            qapp.processEvents()
        assert watch.strays == []
    finally:
        qapp.removeEventFilter(watch)
        w.updating = True
        w.close()
