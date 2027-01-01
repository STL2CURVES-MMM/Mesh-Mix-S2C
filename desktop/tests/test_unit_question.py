"""Once, over an earlier version's settings: is the unit meant? The mouse wheel could change it unnoticed."""
import os
import subprocess
import sys

import pytest
from PySide6.QtCore import QSettings

from mmm_app.settings import Settings

DESKTOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def stored(path, **values):
    """A settings file as an earlier version leaves it: it holds only what was changed."""
    s = QSettings(str(path), QSettings.Format.IniFormat)
    for name, value in values.items():
        s.setValue(name, value)
    s.sync()
    return s


@pytest.fixture
def start(window, tmp_path):
    """Opens the app's window over a settings file, as a start of the app does."""
    def go(path):
        window.settings = Settings(QSettings(str(path), QSettings.Format.IniFormat))
        window.ask_whether_the_unit_is_meant()
        return window.settings
    return go


@pytest.mark.parametrize("unit, name", [("in", "inches"), ("cm", "centimeters"), ("m", "meters")])
@pytest.mark.parametrize("answer, becomes", [("No, use millimeters", "mm"), ("Yes, keep", None), (None, None)], ids=["millimeters", "keep", "closed"])
def test_asked_once_whatever_the_answer(start, boxes, tmp_path, unit, name, answer, becomes):
    path = tmp_path / "old.ini"
    stored(path, unit=unit, theme="light")
    boxes.answers += [answer] if answer else []
    assert start(path).unit == (becomes or unit)
    (said,) = boxes.asked
    assert said.startswith(f"Are your files in {name}?") and f"Units is set to {name}, for STL, OBJ and PLY files." in said and "mouse wheel" in said
    again = start(path)
    assert again.unit == (becomes or unit) and again.theme == "light" and len(boxes.asked) == 1


def test_a_new_install_and_old_settings_in_millimeters_are_not_asked(start, boxes, tmp_path):
    stored(tmp_path / "old.ini", theme="light", parallelJobs=1)
    stored(tmp_path / "mm.ini", unit="mm")
    for name in ("none.ini", "old.ini", "mm.ini"):
        assert start(tmp_path / name).unit == "mm"
    # nor is someone who chooses inches from now on
    s = start(tmp_path / "none.ini")
    s.unit = "in"
    s.sync()
    assert start(tmp_path / "none.ini").unit == "in" and not boxes.asked


@pytest.mark.parametrize("unit, selftest, asks", [("in", False, True), ("mm", False, False), ("in", True, False)], ids=["inches", "millimeters", "self-test"])
def test_the_app_asks_at_its_start_before_it_reads_a_file(tmp_path, unit, selftest, asks):
    """The app itself, started with a file; nothing of it reaches the screen."""
    path = tmp_path / "old.ini"
    stored(path, unit=unit)
    part = tmp_path / "part.stl"
    part.write_bytes(b"")
    script = tmp_path / "start.py"
    script.write_text(f"""
import sys
sys.path.insert(0, {DESKTOP!r})
from PySide6.QtWidgets import QApplication, QMessageBox
from mmm_app import app, selftest
from mmm_app.model import AppModel
def answer(box):
    print("ASKED", box.text(), flush=True)
    next(b for b in box.buttons() if b.text().startswith("No")).click()
    return 0
QMessageBox.exec = answer
AppModel.add = lambda self, files, *a, **k: print("READS", len(files), "in", self.settings.unit, flush=True)
QApplication.exec = lambda *a: 0
selftest.SelfTest.start = lambda self: None
app.main(["app", {str(part)!r}])
print("DONE", flush=True)
import os
os._exit(0)
""", encoding="utf-8")
    # (the self-test starts on settings of its own, which hold nothing: nobody is there to answer)
    env = {k: v for k, v in os.environ.items() if k not in ("MMM_SELFTEST", "MMM_SETTINGS_FILE")}
    env.update(MMM_SETTINGS_FILE=str(path), QT_QPA_PLATFORM="offscreen", MMM_NO_SINGLE_INSTANCE="1", PYTHONIOENCODING="utf-8")
    if selftest:
        env["MMM_SELFTEST"] = str(tmp_path)
    r = subprocess.run([sys.executable, str(script)], env=env, capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=120)
    said = [x for x in r.stdout.splitlines() if x.split(" ")[0] in ("ASKED", "READS", "DONE")]
    assert said == (["ASKED Are your files in inches?"] if asks else []) + ["READS 1 in mm", "DONE"], r.stdout + r.stderr
