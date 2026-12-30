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
    # (3.1: no Automatic and no Mesh repair, as in the app; the engine mends what is broken by itself)
    E = _fusion_engine()
    assert [k for k, _ in E.PRESETS] == ["cad", "smooth"]
    assert not hasattr(E, "REPAIRS")
    assert E.convert_args("a.stl", "a.step") == ["convert", "a.stl", "-o", "a.step", "--preset", "cad", "--json"]
    assert E.convert_args("a.stl", "a.step", "smooth", 0.4)[-2:] == ["--quality", "0.40"]
