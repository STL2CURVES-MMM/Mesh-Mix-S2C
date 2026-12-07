"""The built app starts the engine's helper processes as the program itself with a flag (sys.executable is
mmm-engine there), so engine/mmm_engine.py must handle every such flag. 3.0.0 lacked --mesh-child: the meshing
and wire-check watch's child exited with an argument error in every installed app, and meshing ran unwatched.
No source run showed it, because from source the children start with Python."""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ENGINE = os.path.join(ROOT, "engine")
ENTRY = os.path.join(ENGINE, "mmm_engine.py")


def _started_flags():
    """Every flag a module of the engine starts the program itself with ([sys.executable, "--flag", ...])."""
    flags = {}
    for folder, _, files in os.walk(ENGINE):
        for name in files:
            if name.endswith(".py") and name != "mmm_engine.py":
                path = os.path.join(folder, name)
                with open(path, encoding="utf-8") as f:
                    for flag in re.findall(r'sys\.executable,\s*"(--[a-z][a-z-]*)"', f.read()):
                        flags.setdefault(flag, os.path.relpath(path, ROOT))
    return flags


def test_every_flag_the_engine_starts_itself_with_is_handled():
    flags = _started_flags()
    assert {"--mesh-child", "--remesh-child", "--run-module"} <= set(flags)     # (the search itself works)
    with open(ENTRY, encoding="utf-8") as f:
        entry = f.read()
    missing = {f: where for f, where in flags.items() if f'sys.argv[1] == "{f}"' not in entry}
    assert not missing, f"started with these flags but not handled by engine/mmm_engine.py: {missing}"


def test_the_mesh_child_starts_from_the_entry_point():
    # (as the built app runs it: the entry point with --mesh-child; with nothing to do it says "ready" and ends
    # when its input closes, where 3.0.0 printed "unrecognized arguments" and exited 2)
    env = dict(os.environ, PYTHONPATH=ENGINE)
    run = subprocess.run([sys.executable, ENTRY, "--mesh-child"], input="", capture_output=True, text=True,
                         timeout=300, env=env)
    assert run.returncode == 0, run.stderr[-2000:]
    assert run.stdout.splitlines()[:1] == ["ready"], (run.stdout[-500:], run.stderr[-2000:])
