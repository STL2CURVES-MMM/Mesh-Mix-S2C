"""EFF_SHARE_SWEEP: share files carry their writer's process id, and the pool's first start removes those whose
writer is gone, and older leftovers (share files without an id, parts and mesh folders) once they are a day old. A live writer's
file, this process's own among them, is never removed."""
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import mms2c  # noqa: E402,F401
from mms2c import workers  # noqa: E402


def _touch(path, age_s=0.0):
    with open(path, "wb") as f:
        f.write(b"x")
    t = time.time() - age_s
    os.utime(path, (t, t))


def test_a_dead_writers_files_go_and_a_live_ones_stay(tmp_path):
    gone = subprocess.run([sys.executable, "-c", "import os; print(os.getpid())"], capture_output=True, text=True)
    dead = int(gone.stdout.strip())
    assert not workers._alive(dead)
    assert workers._alive(os.getpid())
    d = str(tmp_path)
    mine = os.path.join(d, f"stl2curves-{os.getpid()}-abc.pkl")
    theirs = os.path.join(d, f"stl2curves-{dead}-def.pkl")
    old_form_old = os.path.join(d, "mms2c_ghi.pkl")
    old_form_new = os.path.join(d, "mms2c_p1234_ab.pkl")   # (an older name that looks like an id: kept while fresh)
    for p in (mine, theirs, old_form_new):
        _touch(p)
    _touch(old_form_old, age_s=2 * 86400)
    folder_old = tmp_path / "mms2c_parts_x"
    folder_old.mkdir()
    (folder_old / "a.stl").write_bytes(b"x")
    t = time.time() - 2 * 86400
    os.utime(folder_old, (t, t))
    folder_new = tmp_path / "mms2c_mesh_y"
    folder_new.mkdir()
    n = workers.sweep(d)
    assert n == 3
    assert os.path.exists(mine) and os.path.exists(old_form_new) and folder_new.exists()
    assert not os.path.exists(theirs) and not os.path.exists(old_form_old) and not folder_old.exists()


def test_share_names_carry_the_writer_when_on(monkeypatch):
    monkeypatch.setattr(workers, "SHARE_SWEEP", True)
    key = workers.share({"a": 1})
    try:
        assert os.path.basename(key).startswith(f"stl2curves-{os.getpid()}-")
        assert workers.load(key) == {"a": 1}
    finally:
        workers.unshare(key)
    monkeypatch.setattr(workers, "SHARE_SWEEP", False)
    key = workers.share({"b": 2})
    try:
        assert os.path.basename(key).startswith("mms2c_")
    finally:
        workers.unshare(key)
