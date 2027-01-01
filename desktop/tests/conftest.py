"""Shared test setup: no real window system, the fake engine, a throwaway
settings file."""
import os
import sys
import time

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
DESKTOP = os.path.dirname(HERE)
sys.path.insert(0, DESKTOP)

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["MMM_ENGINE_PYTHON"] = sys.executable
os.environ["MMM_ENGINE_SCRIPT"] = os.path.join(HERE, "fake_engine.py")
os.environ["MMM_NO_SINGLE_INSTANCE"] = "1"
os.environ.pop("MMM_SELFTEST", None)
# (a window that stays open 4 seconds looks for a newer version: at an address nothing listens on, never at GitHub)
os.environ["MMM_UPDATE_URL"] = "http://127.0.0.1:9/latest"
os.environ.pop("APPIMAGE", None)
# (never the Fusion of whoever runs the tests: a folder that is not there)
os.environ["MMM_FUSION_ADDINS"] = os.path.join(HERE, "no-fusion-here", "AddIns")
# (never the FreeCAD of whoever runs the tests: a folder that is not there)
os.environ["MMM_FREECAD_MOD"] = os.path.join(HERE, "no-freecad-here", "Mod")


def pytest_configure(config):
    config.addinivalue_line("markers", "opens_windows: may reach the screen of the computer it runs on (the build machine)")


@pytest.fixture(scope="session", autouse=True)
def a_temporary_folder_of_their_own(tmp_path_factory):
    """The app tidies up folders that earlier sessions left in the temporary folder: not in that of whoever runs the tests."""
    import tempfile

    tempfile.tempdir = str(tmp_path_factory.mktemp("temp"))


@pytest.fixture(autouse=True)
def nothing_reaches_the_user(request, monkeypatch):
    """The tests also run on people's own computers: no Explorer window, browser, file dialog or message box opens there.
    Whatever would open one fails its test instead (Qt swallows an exception raised in a slot, so it is noted too)."""
    if request.node.get_closest_marker("opens_windows"):
        yield
        return
    from PySide6.QtGui import QDesktopServices
    from PySide6.QtWidgets import QDialog, QFileDialog, QMessageBox

    from mmm_app import system

    opened = []

    def refuse(what):
        def stand_in(*a, **kw):
            opened.append((what, [str(x)[:120] for x in a]))
            raise AssertionError(f"this test would have opened {what} on the user's screen")
        return stand_in

    if sys.platform == "win32":
        monkeypatch.setattr(os, "startfile", refuse("a program"))
    monkeypatch.setattr(system, "_open_and_select", refuse("an Explorer window"))
    monkeypatch.setattr(system, "popen_detached", refuse("a program"))
    monkeypatch.setattr(QDesktopServices, "openUrl", refuse("a browser"))
    for name in ("getOpenFileName", "getOpenFileNames", "getSaveFileName", "getExistingDirectory"):
        monkeypatch.setattr(QFileDialog, name, refuse("a file dialog"))
    for name in ("information", "warning", "critical", "question", "about"):
        monkeypatch.setattr(QMessageBox, name, refuse("a message box"))
    monkeypatch.setattr(QDialog, "exec", refuse("a dialog"))
    yield
    assert not opened, opened


@pytest.fixture(scope="session")
def qapp():
    from PySide6.QtCore import QLocale
    from PySide6.QtWidgets import QApplication

    # (the app writes numbers as the computer's language does: "1,234 triangles" was "1234" on a build machine with none set)
    QLocale.setDefault(QLocale(QLocale.Language.English, QLocale.Country.UnitedStates))
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture
def settings(qapp, tmp_path):
    from PySide6.QtCore import QSettings

    from mmm_app.settings import Settings

    return Settings(QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat))


@pytest.fixture
def window(qapp, tmp_path, monkeypatch):
    monkeypatch.setenv("MMM_SETTINGS_FILE", str(tmp_path / "window.ini"))
    from mmm_app import theme
    from mmm_app.main_window import MainWindow
    from mmm_app.settings import Settings

    s = Settings()
    qapp.setStyleSheet(theme.stylesheet())
    w = MainWindow(s)
    w.show()
    yield w
    w.updating = True  # skip the "quit without exporting" question
    w.close()


@pytest.fixture
def freecad_plug_in(qapp, monkeypatch):
    """The FreeCAD add-on's module (meshmix_freecad), with stand-ins for what it takes from FreeCAD. ``settings`` in it: what it finds stored."""
    import importlib
    import types

    import PySide6
    from PySide6 import QtCore, QtGui, QtWidgets

    from mmm_app import freecad_addon

    kept = {"Method": "cad", "Quality": 70, "QualityByHand": True}
    get = lambda name, default=None: kept.get(name, default)                # noqa: E731
    put = kept.__setitem__
    params = types.SimpleNamespace(GetString=get, GetInt=get, GetBool=get, SetString=put, SetInt=put, SetBool=put)
    app = types.SimpleNamespace(ParamGet=lambda path: params, Placement=lambda: None, ActiveDocument=None, listDocuments=dict)
    for name, module in (("FreeCAD", app), ("FreeCADGui", types.SimpleNamespace(getMainWindow=lambda: None)), ("PySide", PySide6),
                         ("PySide.QtCore", QtCore), ("PySide.QtGui", QtGui), ("PySide.QtWidgets", QtWidgets)):
        monkeypatch.setitem(sys.modules, name, module)
    monkeypatch.syspath_prepend(freecad_addon.bundled_folder())
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    own = ("meshmix_freecad", "s2c_engine")
    for name in own:
        monkeypatch.delitem(sys.modules, name, raising=False)
    yield importlib.import_module("meshmix_freecad")
    for name in own:
        sys.modules.pop(name, None)


@pytest.fixture
def boxes(monkeypatch):
    """Message boxes answered at once, without being shown: ``answers`` holds the start of a button's text for each, in order
    (none left: the button Escape stands for), ``asked`` what they said."""
    from PySide6.QtWidgets import QMessageBox

    class Boxes:
        answers, asked = [], []

    seen = Boxes()
    seen.answers, seen.asked = [], []

    def answer(box):
        want = seen.answers.pop(0) if seen.answers else None
        seen.asked.append(" ".join((box.text(), box.informativeText())))
        no = box.escapeButton() or next((b for b in box.buttons() if box.buttonRole(b) == QMessageBox.ButtonRole.RejectRole), box.buttons()[0])
        (no if want is None else next(b for b in box.buttons() if b.text().startswith(want))).click()
        return 0

    monkeypatch.setattr(QMessageBox, "exec", answer)
    for name in ("information", "warning"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(lambda parent, title, text, *a: seen.asked.append(text)))
    return seen


class FakeUI:
    def __init__(self):
        self.confirm = True
        self.asked = []
        self.folder = None
        self.touching = "split"

    def confirm_discard(self, count, action):
        self.asked.append((count, action))
        return self.confirm

    def choose_output_folder(self):
        return self.folder

    def ask_touching(self, job):
        self.asked.append(("touching", job.file_name))
        return self.touching


@pytest.fixture
def model(qapp, settings):
    from mmm_app.model import AppModel

    m = AppModel(settings, ui=FakeUI())
    yield m
    m.shutdown()


def wait_until(cond, timeout=20.0):
    from PySide6.QtWidgets import QApplication

    end = time.time() + timeout
    while time.time() < end:
        QApplication.processEvents()
        if cond():
            return True
        time.sleep(0.02)
    QApplication.processEvents()
    return cond()


@pytest.fixture
def meshes(tmp_path):
    """Input files the fake engine reacts to (by name)."""
    d = tmp_path / "in"
    d.mkdir()
    out = {}
    for name in ("one.stl", "my_parts.3mf", "will_crash.stl", "has_error.stl", "very_slow.stl", "broken.stl",
                 "with_issues.stl", "Part.stl", "Part.3mf", "dense_sculpt.stl",
                 "was_repaired.stl", "repaired_issues.stl", "holes.stl", "overlap.stl", "overlap_mergefail.stl",
                 "crossing.stl", "touching.3mf", "slowread.stl", "rough.stl",
                 "rough_twoways.stl", "twoways_parts.3mf", "parts_apart.3mf",
                 "tiny.stl", "tiny.obj", "tiny.3mf", "huge.stl", "small.stl",
                 "figures.stl", "holes.3mf", "sculpt.stl", "latejudge_sculpt.stl", "longjudge.stl", "judgecrash.stl", "very_slow_sculpt.stl"):
        p = d / name
        p.write_text("solid x\nendsolid x\n")
        out[name] = str(p)
    return out
