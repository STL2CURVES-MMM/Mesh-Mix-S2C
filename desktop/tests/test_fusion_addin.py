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
