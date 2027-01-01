"""The FreeCAD add-on's side of the engine (freecad_addon/MeshMixS2C/s2c_engine.py): finding the installed app's
engine, the command line it is given and what is made of its answers. None of it needs FreeCAD."""
import json
import os
import stat
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "freecad_addon", "MeshMixS2C"))
import s2c_engine as E  # noqa: E402


def _program(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write("")
    os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR)
    return path


def test_the_installed_apps_engine_is_found(tmp_path):
    app = str(tmp_path / "Mesh Mix-S2C")
    exe = _program(os.path.join(app, "engine", E.ENGINE_EXE))
    cmd, where = E.find_engine("", env={}, folders=[str(tmp_path / "nowhere"), app])
    assert cmd == [exe] and where == exe


def test_a_chosen_engine_or_app_folder_is_used(tmp_path):
    app = str(tmp_path / "app")
    exe = _program(os.path.join(app, "engine", E.ENGINE_EXE))
    assert E.find_engine(exe, env={}, folders=[])[0] == [exe]
    assert E.find_engine(app, env={}, folders=[])[0] == [exe]
    assert E.find_engine(f'"{app}"', env={}, folders=[])[0] == [exe]
    cmd, why = E.find_engine(str(tmp_path / "other"), env={}, folders=[app])
    assert cmd is None and "other" in why   # a wrong choice isn't quietly replaced by the installed app


def test_a_development_copy_is_named_by_the_apps_own_variables(tmp_path):
    script = str(tmp_path / "mmm_engine.py")
    open(script, "w").close()
    cmd, _ = E.find_engine("", env={"MMM_ENGINE_PYTHON": "py", "MMM_ENGINE_SCRIPT": script}, folders=[])
    assert cmd == ["py", script]


def test_no_engine_says_where_to_get_the_app():
    cmd, why = E.find_engine("", env={}, folders=[], note="none")
    assert cmd is None and E.RELEASES in why and E.APP_NAME in why


def test_versions():
    assert E.parse_version("3.0.1\n") == (3, 0, 1)
    assert E.parse_version("3.1.0-beta2") == (3, 1, 0)
    assert E.parse_version("mmm") is None
    assert E.too_old("3.0.0") == "" and E.too_old("3.2") == "" and E.too_old("10.0.0") == ""
    assert "2.0.1" in E.too_old("2.0.1")


def test_the_engine_is_asked_its_version(tmp_path):
    script = str(tmp_path / "fake.py")
    with open(script, "w") as f:
        f.write("import sys\nprint('3.0.0' if sys.argv[1:] == ['version'] else 'no')\n")
    assert E.engine_version([sys.executable, script]) == ("3.0.0", "")
    with open(script, "w") as f:
        f.write("import sys\nsys.exit('it is broken')\n")
    version, why = E.engine_version([sys.executable, script])
    assert version is None and "broken" in why
    version, why = E.engine_version([str(tmp_path / "missing-program")])
    assert version is None and why


def test_the_command_line():
    assert E.convert_args("a.stl", "a.step") == ["convert", "a.stl", "-o", "a.step", "--preset", "cad", "--unit", "mm", "--json"]
    assert E.convert_args("a.stl", "a.step", "smooth", 0.4)[-2:] == ["--quality", "0.40"]
    assert E.convert_args("a.stl", "a.step", quality=7)[-1] == "1.00"
    a = E.convert_args("a.stl", "a.step", unit="in")
    assert a[a.index("--unit") + 1] == "in"
    for wrong in ({"preset": "auto"}, {"unit": "furlong"}):
        with pytest.raises(ValueError):
            E.convert_args("a.stl", "a.step", **wrong)


def test_a_mac_app_that_kept_its_old_name_is_looked_for(monkeypatch):
    import types

    monkeypatch.setattr(E, "os", types.SimpleNamespace(**{**{k: getattr(os, k) for k in ("path", "environ")}, "name": "posix"}))
    monkeypatch.setattr(E.sys, "platform", "darwin")
    found = E.app_folders({})
    assert any("Mesh Mix-S2C.app" in f for f in found) and any("Manifold Mesh Mix.app" in f for f in found)
    assert "Mesh Mix-S2C.app" in found[0]


def test_the_presets_are_the_apps_and_an_old_choice_is_read_as_cad():
    """CAD and Smooth only, CAD to start with, no repair setting (2026-12-29)."""
    assert [k for k, _ in E.PRESETS] == ["cad", "smooth"] and E.UNITS[0][0] == "mm"
    assert [E.known_preset(s) for s in ("", "auto", "precise", "cad", "smooth")] == ["cad", "cad", "cad", "cad", "smooth"]
    assert not hasattr(E, "REPAIRS") and "--repair" not in E.convert_args("a.stl", "a.step")


def test_events_arrive_in_pieces():
    ev = E.Events()
    data = (json.dumps({"event": "stage", "stage": "Réading", "progress": 0.1}, ensure_ascii=False) + "\n"
            + "some library chatter\n"
            + json.dumps({"event": "log", "message": "x"}) + "\n").encode("utf-8")
    cut = data.index("é".encode("utf-8")) + 1     # in the middle of a character
    got = ev.feed(data[:cut]) + ev.feed(data[cut:-1])
    assert [e["event"] for e in got] == ["stage"] and got[0]["stage"] == "Réading"
    assert [e["event"] for e in ev.feed(b"", last=True)] == ["log"]


def _result(**over):
    r = {"valid": True, "sound": True, "solids": 1, "faces": 188, "seconds": 24.97, "code_errors": [],
         "fidelity": {"ok": True, "tolerance": 0.0907, "p99": 0.01425, "max": 0.08746, "face_words": []}}
    r.update(over)
    return r


def test_a_good_result_is_summed_up():
    good, lines = E.summary(_result())
    assert good
    assert lines[0] == "1 solid, 188 faces, in 25 s."
    assert "0.014 mm" in lines[1] and "0.087 mm" in lines[1] and "0.091 mm" in lines[1]
    assert not any("Check" in s for s in lines)


def test_a_poor_result_says_why():
    good, lines = E.summary(_result(valid=False))
    assert not good and "isn't valid" in lines[-1]
    good, lines = E.summary(_result(sound=False))
    assert not good and "sound" in lines[-1]
    fit = dict(_result()["fidelity"], ok=False)
    good, lines = E.summary(_result(fidelity=fit))
    assert not good and "follow the mesh" in lines[-1]
    good, lines = E.summary(_result(code_errors=["x"], seconds=125))
    assert good and "2:05" in lines[0] and any("fault in the converter" in s for s in lines)


def test_the_engines_environment_is_its_own(tmp_path):
    env = E.clean_env(str(tmp_path), env={"PYTHONHOME": "freecad", "PYTHONPATH": "x", "PATH": "p"})
    assert "PYTHONHOME" not in env and "PYTHONPATH" not in env and env["PATH"] == "p"
    assert env["TMP"] == env["TEMP"] == env["TMPDIR"] == str(tmp_path)


OPENBLAS = "OpenBLAS error: Memory allocation still failed after 10 retries, giving up.\n"


@pytest.mark.parametrize("plug_in", ["freecad_addon", "fusion_addin"])
def test_little_memory(tmp_path, plug_in):
    """On 4 GB with 32 processors the engine ended before it had begun, and the user read twelve lines of OpenBLAS."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("an_engine_side", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", plug_in, "MeshMixS2C", "s2c_engine.py"))
    side = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(side)
    assert side.clean_env(env={"PATH": "p"})["OMP_NUM_THREADS"] == "4" and side.clean_env(env={"OMP_NUM_THREADS": "2"})["OMP_NUM_THREADS"] == "2"
    assert side.out_of_memory(OPENBLAS * 12) and side.out_of_memory("numpy._core._exceptions._ArrayMemoryError: Unable to allocate 3 GiB")
    assert side.out_of_memory("ImportError: DLL load failed while importing _multiarray_umath: The paging file is too small for this operation to complete.")
    assert not side.out_of_memory("") and not side.out_of_memory("ValueError: the mesh is empty")
    said = {"message": "Ran out of memory. Move the slider toward Faster, or convert fewer files at once (Advanced → Files at once).", "reason": "Very big meshes need a lot."}
    assert side.error_text(said) == side.OUT_OF_MEMORY and "Close other programs" in side.OUT_OF_MEMORY and "slider" not in side.OUT_OF_MEMORY
    assert side.error_text({"message": "The disk is full.", "reason": "Really."}) == "The disk is full. Really."
    script = tmp_path / "engine.py"
    script.write_text(f"import sys\nsys.stderr.write({OPENBLAS!r} * 12)\nsys.exit(1)\n")
    assert side.engine_version([sys.executable, str(script)]) == (None, side.OUT_OF_MEMORY)


def test_the_engines_words_for_it_are_the_ones_looked_for():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "engine", "mmm", "cli.py"), encoding="utf-8") as f:
        assert 'msg = "Ran out of memory. ' in f.read()


@pytest.mark.parametrize("errors, says, not_that", [(OPENBLAS * 12, "isn't enough free memory", "OpenBLAS"), ("KeyError: 'x'\n", "ended without a result (exit code 1)", "memory")],
                         ids=["no memory", "another failure"])
def test_what_the_window_in_freecad_says_when_the_engine_ends(freecad_plug_in, tmp_path, monkeypatch, errors, says, not_that):
    from conftest import wait_until
    script = tmp_path / "engine.py"
    script.write_text(f"import sys\nif sys.argv[1] == 'version':\n    print('5.0.0')\n    sys.exit()\nsys.stderr.write({errors!r})\nsys.exit(1)\n")
    monkeypatch.setenv("MMM_ENGINE_SCRIPT", str(script))
    d = freecad_plug_in.ConvertDialog([], [str(tmp_path / "part.stl")], None)
    d.show()
    d.start()
    assert wait_until(lambda: d.job is None and not d.running())
    text = d.log.toPlainText()
    assert says in text and not_that not in text and text.rstrip().endswith("Not converted: part.")
    d.close()


def test_the_engine_has_every_option_the_add_on_sends():
    """Read from the engine's own command line (engine/mmm/cli.py), which needs its packages to run."""
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
    with open(os.path.join(root, "engine", "mmm", "cli.py"), encoding="utf-8") as f:
        text = f.read()
    convert = text[text.index('sub.add_parser("convert"'):]
    for option in [a for a in E.convert_args("a.stl", "a.step", quality=0.5) if a.startswith("-")]:
        assert f'"{option}"' in convert, option
    for option, keys in (("--preset", [k for k, _ in E.PRESETS]), ("--unit", [k for k, _ in E.UNITS])):
        line = next(ln for ln in convert.splitlines() if f'"{option}"' in ln)
        assert all(f'"{k}"' in line for k in keys), (option, line)


def test_the_summary_speaks_in_the_files_unit():
    assert "0.014 in" in E.summary(_result(), "in")[1][1] and "mm" not in E.summary(_result(), "in")[1][1]


def test_the_note_of_the_installing_app_is_used_while_it_holds(tmp_path):
    note, app = str(tmp_path / "engine.json"), _program(str(tmp_path / "MeshMix.AppImage"))
    installed = str(tmp_path / "Mesh Mix-S2C")
    exe = _program(os.path.join(installed, "engine", E.ENGINE_EXE))
    with open(note, "w", encoding="utf-8") as f:
        json.dump({"command": [app, "--engine"]}, f)
    assert E.find_engine("", env={}, folders=[installed], note=note) == ([app, "--engine"], app)
    assert E.find_engine(installed, env={}, folders=[], note=note)[0] == [exe]           # (what the user chose comes first)
    os.remove(app)
    assert E.find_engine("", env={}, folders=[installed], note=note)[0] == [exe]         # (the app was moved: the usual places)
    for text in ("", "[]", '{"command": "x"}', '{"command": []}', '{"command": [1]}'):
        with open(note, "w", encoding="utf-8") as f:
            f.write(text)
        assert E.find_engine("", env={}, folders=[installed], note=note)[0] == [exe]


def test_on_linux_freecads_own_libraries_stay_out(monkeypatch):
    monkeypatch.setattr(E.sys, "platform", "linux")
    env = E.clean_env(env={"LD_LIBRARY_PATH": "/tmp/.mount_FreeCAD/usr/lib", "APPDIR": "/tmp/.mount_FreeCAD", "APPIMAGE": "/x/FreeCAD.AppImage", "PATH": "p"})
    assert env["PATH"] == "p" and not {"LD_LIBRARY_PATH", "APPDIR", "APPIMAGE"} & set(env)
