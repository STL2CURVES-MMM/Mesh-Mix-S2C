"""The parts of a 3MF project split into parts, converted several at a time in processes of their own
(2026-11-22, efficiency group B; merged._parts_in_processes, with EFF_PARTS_AT_ONCE=1): the same STEP
files but for one number in each (see _body), and the same results and messages in the same order, as one
part after another. The project is made here; no mesh is stored."""
import io
import json
import os
import re
import sys
import zipfile

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
m3 = pytest.importorskip("manifold3d")

from mms2c import merged  # noqa: E402
from mmm import pipeline as mpipe  # noqa: E402
from mmm.report import Reporter  # noqa: E402
from test_seeds_ahead import _blas_core  # noqa: E402

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"


def _object(oid, shape):
    mm = shape.to_mesh()
    V, F = np.asarray(mm.vert_properties, dtype=float)[:, :3], np.asarray(mm.tri_verts, dtype=np.int64)
    v = "".join(f'<vertex x="{x!r}" y="{y!r}" z="{z!r}"/>' for x, y, z in V.tolist())
    t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in F.tolist())
    return f'<object id="{oid}" type="model" name="part {oid}"><mesh><vertices>{v}</vertices><triangles>{t}</triangles></mesh></object>'


def _project(path):
    """Three parts well apart: a block, a block with a hole, and an L."""
    block = m3.Manifold.cube([20.0, 12.0, 6.0])
    holed = m3.Manifold.cube([24.0, 24.0, 5.0]) - m3.Manifold.cylinder(9.0, 5.0, 5.0, 48).translate([12.0, 12.0, -2.0])
    ell = m3.Manifold.cube([20.0, 8.0, 4.0]) + m3.Manifold.cube([6.0, 8.0, 14.0])
    model = (f'<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xmlns="{CORE}"><resources>'
             f'{_object(1, block)}{_object(2, holed)}{_object(3, ell)}</resources><build>'
             '<item objectid="1" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>'
             '<item objectid="2" transform="1 0 0 0 1 0 0 0 1 60 0 0"/>'
             '<item objectid="3" transform="1 0 0 0 1 0 0 0 1 0 60 0"/>'
             '</build></model>')
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("3D/3dmodel.model", model)


def _events(stream):
    """Every event written but the progress steps (those depend on the clock), without the times."""
    rows = [json.loads(line) for line in stream.getvalue().splitlines()]
    return [{k: v for k, v in r.items() if k not in ("t", "seconds", "progress")} for r in rows if r.get("event") != "progress"]


def _body(path):
    """The file past its header, without the number OpenCascade's writer puts after the product's name: it counts
    the STEP files the process has written so far (the checks' too), so a part converted after others in one
    process is "part 2 6" and in a process of its own "part 2 3", as when it is converted alone."""
    data = open(path, "rb").read()
    return re.sub(rb"(= PRODUCT\('[^']*?) \d+','[^']*? \d+'", rb"\1','", data[data.find(b"ENDSEC;"):])


def _converted(src, folder, at_once, monkeypatch):
    monkeypatch.setattr(merged, "PARTS_AT_ONCE", at_once)
    monkeypatch.setattr(merged, "PARTS_PER_CORES", 1)
    os.makedirs(folder)
    stream = io.StringIO()
    rep = Reporter(json_mode=True, stream=stream)
    res = merged.convert_file(str(src), os.path.join(folder, "plate.step"), None, rep, base=mpipe.Options(split=True))
    return res, _events(stream)


def _plain(x, folder):
    """A result or an event without what must differ: the folder's name, the seconds, and the file's size (the
    number after the product's name has as many digits as the process has written files, see _body)."""
    if isinstance(x, dict):
        return {k: _plain(v, folder) for k, v in x.items() if k not in ("seconds", "t", "file_size")}
    if isinstance(x, (list, tuple)):
        return [_plain(v, folder) for v in x]
    return x.replace(folder, "") if isinstance(x, str) else x


def _same_kernel(monkeypatch):
    if "OPENBLAS_CORETYPE" not in os.environ:
        # (pytest loads numpy before stl2curves can pin the kernel: the parts' processes are told to run this one's)
        core = _blas_core()
        if core is None:
            pytest.skip("the parts' processes can't be put on this process's BLAS kernel")
        monkeypatch.setenv("OPENBLAS_CORETYPE", core)


def test_parts_at_once_give_the_files_of_parts_in_turn(tmp_path, monkeypatch):
    _same_kernel(monkeypatch)
    src = tmp_path / "plate.3mf"
    _project(src)
    one, two = str(tmp_path / "turn"), str(tmp_path / "once")
    res1, ev1 = _converted(src, one, False, monkeypatch)
    res2, ev2 = _converted(src, two, True, monkeypatch)
    assert len(res1["outputs"]) == 3 and [os.path.basename(p) for p in res1["outputs"]] == [os.path.basename(p) for p in res2["outputs"]]
    for a, b in zip(res1["outputs"], res2["outputs"]):
        assert _body(a) == _body(b)
    assert _plain(res1, one) == _plain(res2, two)
    said = [e for e in ev2 if "at a time" in str(e.get("message", ""))]
    assert said and not any("after all" in str(e.get("message", "")) for e in ev2)
    assert [_plain(e, one) for e in ev1] == [_plain(e, two) for e in ev2 if e not in said]


def test_a_process_that_ends_right_after_its_last_word_loses_nothing(tmp_path, monkeypatch):
    """On Windows a line whose other end has closed can't be asked whether more is on it: poll() raises BrokenPipeError. A part's
    process that had ended by the time its last word was read took the whole project with it that way (seen on
    GitHub's machines, 2026-12-31). Here every process is given the time to end before its last word is handed on."""
    from multiprocessing import connection
    line = getattr(connection, "PipeConnection", connection.Connection)
    recv, waited = line.recv, []

    def slow(self):
        word = recv(self)
        if isinstance(word, tuple) and len(word) == 3 and word[1] == "done":
            for _ in range(600):
                try:
                    if self.poll(0.05):
                        break           # (elsewhere than on Windows a closed line reads as one with something on it)
                except OSError:
                    break
            waited.append(word[0])
        return word

    monkeypatch.setattr(line, "recv", slow)
    monkeypatch.setattr(merged, "_parts_at_once", lambda jobs, share=1: len(jobs))     # (however busy the computer is with other engines)
    _same_kernel(monkeypatch)
    src = tmp_path / "plate.3mf"
    _project(src)
    res, events = _converted(src, str(tmp_path / "once"), True, monkeypatch)
    assert len(waited) >= 3 and len(res["outputs"]) == 3 and all(os.path.getsize(p) for p in res["outputs"])
    assert not any("ended early" in str(e.get("message", "")) for e in events)


def test_a_part_that_fails_in_its_own_process_is_reported_as_in_turn():
    """The exception's type name and message reach the user, and a programming error stays one."""
    from mmm import faults
    e = merged._as_raised("ConversionError", "nothing could be made of it", None)
    assert type(e).__name__ == "ConversionError" and str(e) == "nothing could be made of it" and faults.kind(e) is None
    assert faults.kind(merged._as_raised("NameError", "name 'x' is not defined", "code")) == "code"
    assert faults.kind(merged._as_raised("MemoryError", "", "memory")) == "memory"
