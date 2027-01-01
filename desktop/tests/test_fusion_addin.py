"""The Fusion add-in's install, update and remove (mmm_app/fusion_addin.py), into a stand-in folder."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mmm_app import fusion_addin as fa  # noqa: E402


def test_self_test_passes_on_the_repository_add_in():
    r = fa.self_test(fa.bundled_folder())
    assert r["ok"], r["problems"]
    assert len(r["steps"]) >= 14


def test_finds_fusion_only_where_its_api_folder_is(tmp_path, monkeypatch):
    monkeypatch.setattr(fa.sys, "platform", "win32")
    env = {"APPDATA": str(tmp_path)}
    assert fa.find_addins_folder(env) is None
    (tmp_path / "Autodesk" / "Autodesk Fusion 360" / "API").mkdir(parents=True)
    assert fa.find_addins_folder(env) == str(tmp_path / "Autodesk" / "Autodesk Fusion 360" / "API" / "AddIns")


def test_no_fusion_on_linux(monkeypatch):
    monkeypatch.setattr(fa.sys, "platform", "linux")
    assert fa.candidate_data_folders() == []


def _fusion_engine():
    """The Fusion add-in's own engine module (pure Python, Fusion's API isn't needed for it)."""
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fusion_addin", "MeshMixS2C", "s2c_engine.py")
    spec = importlib.util.spec_from_file_location("fusion_s2c_engine", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_add_in_offers_the_apps_two_methods_and_no_repair_choice():
    # (5.0.0: no Automatic and no Mesh repair, as in the app; the engine mends what is broken by itself)
    E = _fusion_engine()
    assert [k for k, _ in E.PRESETS] == ["cad", "smooth"]
    assert not hasattr(E, "REPAIRS")
    assert E.convert_args("a.stl", "a.step") == ["convert", "a.stl", "-o", "a.step", "--preset", "cad", "--json"]
    assert E.convert_args("a.stl", "a.step", "smooth", 0.4)[-2:] == ["--quality", "0.40"]


def test_the_same_number_over_other_files_is_an_update(tmp_path):
    """A test build's add-in has the release's number. What Fusion itself writes, in the manifest, is no other add-in."""
    a = fa.FusionAddin(str(tmp_path), fa.bundled_folder())
    a.install()
    ours = fa.version_of(fa.bundled_folder())
    folder = tmp_path / fa.FOLDER
    (folder / "__pycache__").mkdir(exist_ok=True)
    (folder / "__pycache__" / "x.pyc").write_bytes(b"Fusion's own")
    manifest = folder / fa.MANIFEST
    manifest.write_text(manifest.read_text(encoding="utf-8").replace('"runOnStartup": true', '"runOnStartup": false'), encoding="utf-8")
    assert '"runOnStartup": false' in manifest.read_text(encoding="utf-8") and a.status() == (fa.INSTALLED, ours, ours)
    with open(folder / "s2c_engine.py", "a", encoding="utf-8") as f:
        f.write("# an older one")
    assert a.status() == (fa.UPDATE_AVAILABLE, ours, ours)
    a.install()
    assert a.status() == (fa.INSTALLED, ours, ours)


def test_the_closing_message_leaves_out_the_stages_whatever_they_are_called(monkeypatch):
    """The add-in knew the stages by a list of the engine's words: a stage that was renamed, or new, came up among the lines that matter."""
    import importlib.util
    import queue
    import types

    class Any(types.ModuleType):
        def __getattr__(self, name):
            if name.startswith("_"):
                raise AttributeError(name)
            return type(name, (), {}) if name[:1].isupper() else Any(name)

    for name in ("adsk", "adsk.core", "adsk.fusion"):
        monkeypatch.setitem(sys.modules, name, Any(name))
    adsk = sys.modules["adsk"]
    adsk.core, adsk.fusion, adsk.doEvents = sys.modules["adsk.core"], sys.modules["adsk.fusion"], lambda: None
    folder = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "fusion_addin", "MeshMixS2C")
    monkeypatch.syspath_prepend(folder)
    monkeypatch.delitem(sys.modules, "s2c_engine", raising=False)
    spec = importlib.util.spec_from_file_location("mesh_mix_addin", os.path.join(folder, "MeshMixS2C.py"))
    addin = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(addin)
    said = [{"event": "stage", "stage": "Getting the surfaces ready", "progress": 0.3}, {"event": "warning", "message": "Look at one face"}]
    lines = ["Using the engine"]
    run = types.SimpleNamespace(lines=queue.Queue(), done=lambda: True, proc=types.SimpleNamespace(returncode=1), readers=[], errors=b"")
    events = types.SimpleNamespace(feed=lambda data, last: said)
    progress = types.SimpleNamespace(update=lambda **k: None, cancelled=lambda: False)
    addin._follow(run, events, "no such file", "a part", progress, 0, 1, lines.append)
    assert "Getting the surfaces ready" in lines
    text = addin.report(lines)
    assert "Getting the surfaces ready" not in text and "Warning: Look at one face" in text and "Using the engine" in text
    # memory that ran out is told in words, not in OpenBLAS's
    for errors, says in ((b"OpenBLAS error: Memory allocation still failed after 10 retries, giving up.\n" * 12, "isn't enough free memory"), (b"KeyError\n", "exit code 1")):
        run.errors, events.feed, lines = errors, lambda data, last: [], []
        addin._follow(run, events, "no such file", "a part", progress, 0, 1, lines.append)
        assert says in "\n".join(lines) and ("OpenBLAS" in "\n".join(lines)) is False
    monkeypatch.delitem(sys.modules, "s2c_engine", raising=False)
