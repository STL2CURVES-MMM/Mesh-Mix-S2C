"""The FreeCAD add-on's install, update and remove (mmm_app/freecad_addon.py), into stand-in folders, never the real one."""
import json
import os
import sys
import xml.etree.ElementTree as ET

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mmm_app import __version__, app  # noqa: E402
from mmm_app import freecad_addon as fc  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def test_self_test_passes_on_the_repository_add_on():
    r = fc.self_test(fc.bundled_folder())
    assert r["ok"], r["problems"]
    assert len(r["steps"]) >= 15


def test_its_version_is_the_apps():
    with open(os.path.join(ROOT, "VERSION"), encoding="utf-8") as f:
        assert fc.version_of(fc.bundled_folder()) == f.read().strip().split("-")[0] == __version__.split("-")[0]


def test_its_manifest_is_whole_and_points_at_what_a_user_can_open():
    """Every file it names is there, FreeCAD is led to the folder that holds InitGui.py, and no link goes to a private place."""
    folder = fc.bundled_folder()
    root = ET.parse(os.path.join(folder, "package.xml")).getroot()
    ns = {"p": "https://wiki.freecad.org/Package_Metadata"}
    assert root.find("p:name", ns).text == fc.NAME and root.find("p:license", ns).text == "AGPL-3.0-only"
    assert os.path.isfile(os.path.join(folder, root.find("p:license", ns).get("file")))
    assert os.path.isfile(os.path.join(folder, root.find("p:icon", ns).text))
    bench = root.find("p:content/p:workbench", ns)
    inside = os.path.join(folder, bench.find("p:subdirectory", ns).text)
    assert os.path.isfile(os.path.join(inside, "InitGui.py")) and os.path.isfile(os.path.join(inside, bench.find("p:icon", ns).text))
    urls = [u.text for u in root.findall("p:url", ns)]
    assert len(urls) == 3 and all(u.startswith("https://github.com/Mesh-Mix-S2C/Mesh-Mix-S2C") for u in urls)
    for name in os.listdir(folder):
        if name.endswith((".py", ".xml")):
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                assert "stl2curves-mmm" not in f.read(), name


@pytest.mark.parametrize("platform, base", [("win32", ("Roaming",)), ("darwin", ("home", "Library", "Application Support")), ("linux", ("home", ".local", "share"))])
def test_where_freecad_looks(tmp_path, monkeypatch, platform, base):
    """1.0: Mod in the data folder. From 1.1: in the newest version's folder, where there is one (FreeCAD, ApplicationDirectories.cpp)."""
    monkeypatch.setattr(fc.sys, "platform", platform)
    env, home = {"APPDATA": str(tmp_path / "Roaming")}, str(tmp_path / "home")
    data = tmp_path.joinpath(*base, "FreeCAD")
    assert fc.find_mod_folder(env, home) is None                # (FreeCAD was never started)
    data.mkdir(parents=True)
    assert fc.find_mod_folder(env, home) == str(data / "Mod")
    for name in ("v1-1", "v1-9", "v1-10", "v2", "vx-1", "Mod"):
        (data / name).mkdir()
    (data / "v3-0").write_text("a file, no folder")
    assert fc.find_mod_folder(env, home) == str(data / "v1-10" / "Mod")


def test_linux_and_freecads_own_variables(tmp_path, monkeypatch):
    monkeypatch.setattr(fc.sys, "platform", "linux")
    (tmp_path / "xdg" / "FreeCAD").mkdir(parents=True)
    (tmp_path / "own" / "v1-1").mkdir(parents=True)
    env = {"XDG_DATA_HOME": str(tmp_path / "xdg")}
    assert fc.find_mod_folder(env, str(tmp_path)) == str(tmp_path / "xdg" / "FreeCAD" / "Mod")
    assert fc.find_mod_folder({**env, "FREECAD_USER_HOME": str(tmp_path / "own")}, str(tmp_path)) == str(tmp_path / "own" / "Mod")
    assert fc.find_mod_folder({**env, "FREECAD_USER_DATA": str(tmp_path / "gone")}, str(tmp_path)) == str(tmp_path / "xdg" / "FreeCAD" / "Mod")


def test_the_same_number_over_other_files_is_an_update(tmp_path):
    """A test build's add-on has the release's number: whoever installed it is still offered the release's."""
    a = fc.FreecadAddon(str(tmp_path / "Mod"), fc.bundled_folder(), ["engine"])
    a.install()
    folder = tmp_path / "Mod" / fc.FOLDER
    (folder / "__pycache__").mkdir()
    (folder / "__pycache__" / "x.pyc").write_bytes(b"FreeCAD's own")
    (folder / fc.SWITCHED_OFF).write_text("")
    ours = fc.version_of(fc.bundled_folder())
    assert a.status() == (fc.INSTALLED, ours, ours)
    icon = folder / "Resources" / "icons" / "MeshMixS2C.svg"
    icon.write_text("<svg/>")
    assert a.status() == (fc.UPDATE_AVAILABLE, ours, ours)
    icon.unlink()
    assert a.status() == (fc.UPDATE_AVAILABLE, ours, ours)
    a.install()
    assert a.status() == (fc.INSTALLED, ours, ours)


def test_where_freecad_shows_the_command(monkeypatch):
    """On a toolbar of its own and in Tools, in every workbench but the empty one FreeCAD starts through; FreeCAD's answers stand in."""
    import importlib
    import types

    import PySide6
    from PySide6 import QtCore, QtGui, QtWidgets
    asked = []
    workbench = types.SimpleNamespace(GetClassName=lambda: workbench.kind, kind="Gui::NoneWorkbench")
    gui = types.SimpleNamespace(activeWorkbench=lambda: workbench, addCommand=lambda name, command: asked.append(name),
                                addWorkbenchManipulator=asked.append)
    notes = {}
    app_ = types.SimpleNamespace(ParamGet=lambda path: types.SimpleNamespace(GetBool=lambda name, default: notes.get(name, default)))
    for name, module in (("FreeCAD", app_), ("FreeCADGui", gui), ("PySide", PySide6), ("PySide.QtCore", QtCore),
                         ("PySide.QtGui", QtGui), ("PySide.QtWidgets", QtWidgets)):
        monkeypatch.setitem(sys.modules, name, module)
    monkeypatch.syspath_prepend(fc.bundled_folder())
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    later = []
    monkeypatch.setattr(QtCore.QTimer, "singleShot", lambda ms, what: later.append(what))
    for name in ("meshmix_freecad", "s2c_engine"):
        monkeypatch.delitem(sys.modules, name, raising=False)
    try:
        plug = importlib.import_module("meshmix_freecad")
        plug.setup()
        command, places = asked
        assert command == plug.COMMAND and os.path.isfile(plug.ICON) and later == [plug._place_toolbar]
        assert places.modifyToolBars() == []
        workbench.kind = "PartDesignGui::Workbench"
        assert places.modifyToolBars() == [{"append": plug.TOOLBAR, "toolBar": ""}, {"append": command, "toolBar": plug.TOOLBAR}]
        assert {"append": command, "menuItem": "Std_DlgCustomize"} in places.modifyMenuBar()
        for shown in (True, False):           # (FreeCAD has noted it: it stays where the user left it)
            notes[plug.TOOLBAR] = shown
            plug.setup()
        assert len(later) == 1
    finally:
        for name in ("meshmix_freecad", "s2c_engine"):
            sys.modules.pop(name, None)


def test_a_failed_move_leaves_the_old_copy_working(tmp_path, monkeypatch):
    mod = tmp_path / "Mod"
    a = fc.FreecadAddon(str(mod), fc.bundled_folder())
    a.install()
    mark = mod / fc.FOLDER / "old.txt"
    mark.write_text("the old copy")
    real, calls = os.rename, []

    def rename(x, y):
        calls.append(x)
        if len(calls) == 2:
            raise OSError("in use")
        real(x, y)
    monkeypatch.setattr(fc.os, "rename", rename)
    with pytest.raises(OSError):
        a.install()
    assert mark.read_text() == "the old copy" and os.listdir(tmp_path) == ["Mod"] and os.listdir(mod) == [fc.FOLDER]


def test_the_app_leaves_its_engines_command(tmp_path, monkeypatch):
    fc.FreecadAddon(str(tmp_path / "Mod"), fc.bundled_folder(), ["/home/é/MeshMix.AppImage", "--engine"]).install()
    with open(tmp_path / "Mod" / fc.FOLDER / "engine.json", encoding="utf-8") as f:
        assert json.load(f) == {"command": ["/home/é/MeshMix.AppImage", "--engine"]}
    monkeypatch.setattr(fc.sys, "frozen", True, raising=False)
    monkeypatch.setenv("APPIMAGE", "/home/x/MeshMix.AppImage")
    assert fc.how_to_start_the_engine() == ["/home/x/MeshMix.AppImage", "--engine"]


def test_the_app_can_be_the_engine(tmp_path, monkeypatch):
    """MeshMix.AppImage --engine ...: the engine's own output and exit code, and no window."""
    script = tmp_path / "engine.py"
    script.write_text("import sys\nopen(sys.argv[1], 'w').write(' '.join(sys.argv[2:]))\nsys.exit(7)\n")
    from mmm_app import engine
    monkeypatch.setattr(engine, "engine_command", lambda: [sys.executable, str(script)])
    out = str(tmp_path / "said.txt")
    if sys.platform == "win32":
        code = app.main(["MeshMix", "--engine", out, "convert", "a b.stl"])
    else:
        pid = os.fork()
        if not pid:
            app.main(["MeshMix", "--engine", out, "convert", "a b.stl"])
        code = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
    assert code == 7
    with open(out) as f:
        assert f.read() == "convert a b.stl"


def test_the_settings_row(tmp_path, monkeypatch):
    """Its words and buttons in each state; nothing is copied before a click."""
    from PySide6.QtWidgets import QApplication

    from mmm_app.settings_panel import FreecadAddonRow
    QApplication.instance() or QApplication([])
    mod = tmp_path / "Mod"
    monkeypatch.setenv("MMM_FREECAD_MOD", str(mod))
    row = FreecadAddonRow()

    def shown():
        return row.state.text(), [b.text() for b in (row.install, row.update_btn, row.remove) if not b.isHidden()]
    assert shown() == ("Not installed", ["Install"]) and not mod.exists()
    row.install.click()
    v = fc.version_of(fc.bundled_folder())
    assert shown() == (f"Installed (version {v})", ["Remove"])
    assert all(word in row.note.text() for word in ("next start", "every workbench", "Tools > Mesh to Curved Solid"))
    manifest = mod / fc.FOLDER / "package.xml"
    manifest.write_text(manifest.read_text(encoding="utf-8").replace(f"<version>{v}<", "<version>0.0.1<"), encoding="utf-8")
    row.refresh()
    assert shown() == (f"Update available (0.0.1 → {v})", ["Update", "Remove"])
    row.update_btn.click()
    assert shown() == (f"Installed (version {v})", ["Remove"])
    (mod / fc.FOLDER / "InitGui.py").write_text("# an older one with the same number")
    row.refresh()
    assert shown() == ("Update available", ["Update", "Remove"])      # (the note of the last click still stands in this row)
    assert "isn’t the same as this app’s" in FreecadAddonRow().note.text()
    row.remove.click()
    assert shown() == ("Not installed", ["Install"]) and not (mod / fc.FOLDER).exists()
    monkeypatch.delenv("MMM_FREECAD_MOD")
    monkeypatch.setattr(fc, "find_mod_folder", lambda: None)
    row = FreecadAddonRow()
    assert shown() == ("FreeCAD not found", []) and "Start FreeCAD once" in row.note.text()
