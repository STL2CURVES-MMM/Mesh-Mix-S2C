"""Every flag the engine starts itself with (a built program's children: sys.executable, "--...") is listed in
children.FLAGS, which a built program's entry point hands on (children.run). The installed 3.0.0 program missed
--mesh-child, so every meshing ran unwatched. And a child that can't be started is
remembered for the rest of the conversion instead of being started again at every call."""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import mms2c  # noqa: E402,F401
from mmm import children, meshguard  # noqa: E402

STARTS = re.compile(r"""sys\.executable\s*,\s*["'](--[a-z][a-z0-9-]*)["']""")


def test_every_flag_the_engine_starts_itself_with_is_listed():
    found = set()
    for path in glob.glob(os.path.join(ROOT, "engine", "**", "*.py"), recursive=True):
        with open(path, encoding="utf-8") as fh:
            found |= set(STARTS.findall(fh.read()))
    assert {"--mesh-child", "--remesh-child"} <= found      # (the pattern still finds them where they are started)
    assert found <= set(children.FLAGS), sorted(found - set(children.FLAGS))
    assert all(callable(f) for f in children.FLAGS.values())


def test_run_hands_a_child_flag_on_and_lets_anything_else_through(monkeypatch):
    seen = []
    monkeypatch.setitem(children.FLAGS, "--mesh-child", lambda argv: seen.append(argv))
    try:
        children.run(["prog", "--mesh-child", "a", "b"])
        raise AssertionError("run() returned after a child's flag")
    except SystemExit as e:
        assert e.code == 0
    assert seen == [["a", "b"]]
    children.run(["prog", "part.stl"])          # (not a child: it returns)
    children.run(["prog"])


def test_a_child_that_cannot_start_is_not_started_again_in_the_conversion(monkeypatch, tmp_path):
    starts = []

    class Gone:
        def __init__(self, *a, **k):
            starts.append(1)
            raise OSError("no such program")
    monkeypatch.setattr(meshguard.subprocess, "Popen", Gone)
    writes = []
    monkeypatch.setattr(meshguard, "_write", lambda shape: writes.append(1) or str(tmp_path / "x.bin"))
    meshguard._Child.drop()
    meshguard.use(None)
    try:
        assert meshguard._watch("x.bin", 0.1, False, 0.5, True, 1.0) == "nochild"
        assert meshguard._watch("x.bin", 0.1, False, 0.5, True, 1.0) == "nochild"
        assert len(starts) == 1 and meshguard._Child.failed
        meshguard.start()
        assert len(starts) == 1                  # (start() doesn't try again either)
        meshguard.use(None)                      # (the next conversion tries once more)
        assert not meshguard._Child.failed
        assert meshguard._watch("x.bin", 0.1, False, 0.5, True, 1.0) == "nochild"
        assert len(starts) == 2
    finally:
        meshguard._Child.failed = False
        meshguard._Child.drop()
