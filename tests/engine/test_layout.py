"""The merged engine's two packages find each other in the repository's layout (engine/mmm
and engine/mms2c): the imports resolve, and the watched children start in the folder
holding both. Quick: nothing is converted here."""
import json
import os

import pytest

pytest.importorskip("OCP")
pytest.importorskip("trimesh")

ENGINE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "engine")


def test_merged_engine_imports_the_top_level_mmm_package():
    from mms2c import merged

    import mmm.pipeline
    assert merged.mpipe is mmm.pipeline
    assert os.path.samefile(os.path.dirname(os.path.dirname(merged.__file__)), ENGINE)


def test_child_processes_start_where_both_packages_are():
    from mmm import remesh_guard

    assert any(os.path.samefile(p, ENGINE) for p in json.loads(remesh_guard.child_paths()) if os.path.isdir(p))


def test_no_import_of_mmm_goes_through_mms2c():
    """The fork's layout has MMM inside the package (stl2curves.mmm): nothing here may still say so."""
    folder = os.path.join(ENGINE, "mms2c")
    for name in sorted(os.listdir(folder)):
        if name.endswith(".py"):
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                text = f.read()
            assert "mms2c.mmm" not in text and "stl2curves.mmm" not in text, name
            assert "from .mmm" not in text, name


def test_the_standing_settings_reach_mmm_when_it_is_imported_alone():
    """The app's engine and these tests import mmm directly. Its modules read the standing settings as they are
    imported, and mms2c's __init__ sets them, so mmm must load mms2c first (mmm/__init__.py). A fresh process shows
    it: there the settings are in the environment after `import mmm` alone, and mmm.cad has read one of them."""
    import subprocess
    import sys

    code = ("import os, sys\n"
            f"sys.path.insert(0, {ENGINE!r})\n"
            "import mmm\n"
            "missing = [k for k, v in sys.modules['mms2c'].STANDING.items() if os.environ.get(k) != v]\n"
            "import mmm.cad as cad\n"
            "print(len(missing), cad.TIER_STRIPS == int(sys.modules['mms2c'].STANDING['DESIGN_TIER_STRIPS']))\n")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("DESIGN_", "EFF_")) and k != "MM_S2C_NO_STANDING"}
    out = subprocess.run([sys.executable, "-E", "-s", "-c", code], env=env, capture_output=True, text=True, timeout=300)
    assert out.stdout.split() == ["0", "True"], out.stdout + out.stderr


def test_every_import_in_the_engine_can_be_made():
    """Also those inside functions, which run only on some parts: a wrong one is caught by the engine's fallbacks, and the
    part comes out poorer. (POSIX's own module, the build's stamp, and a reader that is not part of this repository may be missing.)"""
    import ast
    import importlib

    may_miss = {"resource", "gen_threads_scad", "_build", "BUILD"}
    failed, made = [], 0
    for folder, _, files in os.walk(ENGINE):
        if "build" in os.path.relpath(folder, ENGINE).split(os.sep):
            continue
        for name in files:
            if not name.endswith(".py"):
                continue
            path = os.path.join(folder, name)
            here = os.path.relpath(path, ENGINE)[:-3].replace(os.sep, ".")
            package = here[:-len(".__init__")] if here.endswith(".__init__") else here.rpartition(".")[0]
            with open(path, encoding="utf-8") as f:
                tree = ast.parse(f.read())
            for x in ast.walk(tree):
                if isinstance(x, ast.Import):
                    wanted = [(a.name, None) for a in x.names]
                elif isinstance(x, ast.ImportFrom):
                    wanted = [("." * x.level + (x.module or ""), a.name) for a in x.names]
                else:
                    continue
                for module, what in wanted:
                    made += 1
                    try:
                        m = importlib.import_module(module, package if module.startswith(".") else None)
                        if what not in (None, "*") and not hasattr(m, what):
                            importlib.import_module(f"{m.__name__}.{what}")
                    except ImportError as e:
                        if module not in may_miss and what not in may_miss:
                            failed.append(f"{here}:{x.lineno}: {module} {what or ''}: {e}")
    assert made > 1000 and not failed, failed
