"""The merged engine's two packages find each other in the repository's layout (engine/mmm
and engine/mms2c): the imports resolve, and the rival conversions start their child
processes in the folder holding both. Quick: nothing is converted here."""
import os

import pytest

pytest.importorskip("OCP")
pytest.importorskip("trimesh")

ENGINE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "engine")


def test_merged_engine_imports_the_top_level_mmm_package():
    from mms2c import merged, rivals

    import mmm.pipeline
    assert merged.mpipe is mmm.pipeline
    assert os.path.samefile(os.path.dirname(os.path.dirname(rivals.__file__)), ENGINE)


def test_child_processes_start_where_both_packages_are():
    from mms2c import rivals

    assert os.path.samefile(rivals.ROOT, ENGINE)
    for module in ("mmm/cli.py", "mms2c/judge.py", "mms2c/__main__.py", "mms2c/merged.py"):
        assert os.path.isfile(os.path.join(rivals.ROOT, module))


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
