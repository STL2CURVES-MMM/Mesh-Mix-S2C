# Modified 2026-12-30 (EFF_SHARE_*, standing on): a line for the answers piecework.py has from the workers.
# Modified 2026-12-30 (EFF_TESS_SHAPE, standing on): a line for the triangles kept by a face's shape alone.
"""Does an answer the engine kept still hold? A check mode, off in use (2026-12-26).

The engine keeps many answers, to say them again when the same question comes: a border's curve, a face's triangles, what
a patch of the sketch came to. Each is found again by a key, and a key that lacks something the answer reads gives the
answer of another question. The sketch's memory was right when it was written; a skip added ten hours later read the
surfaces found so far, which its key did not hold, and for a month a part's faces could depend on what had been
converted before it in the same process. No test saw it, since every answer was a right one for somebody.

With MM_S2C_KEPT_CHECK set, every store that finds a kept answer also works it out afresh, and same() compares the two
to the last bit. A difference is reported with faults.event: it stands among the result's "engine_events", and neither
raises nor moves the exit code, so one conversion counts them all, and the conversion goes on. It goes on with the kept answer, so that the file is the
one the engine makes without the check, except in two stores whose question can only be asked by doing the work in its place
(the sketch's patches, a border's verdict): there, the fresh answer is used. Answers worked out ahead of their turn in the
worker processes are checked the same way when they are taken.

    MM_S2C_KEPT_CHECK=1       differences are reported on the result
    MM_S2C_KEPT_CHECK=FILE    and written with every store's count, by each process to a file of its own, FILE.<its number>
                                  (two processes appending to one file on Windows write over each other's lines)
    python -E -s -m mmm.keptcheck FILE     the counts, by store, of all of them

STORES lists every store asked, and what its key leaves out where that is known to be short. What the mode can't see:
a store nobody added a hook to (a test refuses a new one without a line), and what is wrong the same
way both times. It takes the time the stores save, and more; it is for tests and checks, never for use."""
import json
import os
import sys
import threading
import time

import numpy as np

from . import faults

NAME = "MM_S2C_KEPT_CHECK"          # environment: "1", or the file the counts are written to
_SET = os.environ.get(NAME, "")
ON = _SET not in ("", "0")
FILE = _SET if ON and _SET != "1" else None
EVENT = "a kept answer is not the one worked out afresh: "      # the fault's type, the store's name after it
DEPTH = 12                              # objects inside objects looked into, at most
SAID = 20                               # differences of one store written out in full, by one process

# Every store asked, and the open question's number where its key is known to be short ("" where it is held to be whole).
STORES = {
    "sketch patches": "",
    "which way round a shape is": "",
    "the saved file read back": "",
    "drawn outlines": "",
    "faces the mesher doesn't finish": "204",
    "three rings of a round": "205",
    "what a border came to": "206",
    "a border's verdict": "206",
    "the last round's check": "206",
    "flat strips as chords": "206",
    "known axes": "206",
    "corners solved": "",
    "corner looks, crossings": "",
    "corner looks, fitted curves": "",
    "face boxes": "",
    "face triangles": "",
    "face triangles with (u, v)": "",
    "face triangles by shape": "",
    "face areas": "",
    "curves on swept faces": "",
    "edge points searched on a swept surface": "",
    "faces checked for crossing wires": "",
    "faces checked valid": "",
    "faces read back": "",
    "faces taken over from the build before": "",
    "regions measured against the mesh": "",
    "faces with no stray edge curve": "",
    "feet on freeform surfaces": "",
    "borders laid on both surfaces": "",
    "borders made in the workers": "",
    "stated surfaces judged": "",
    "quad faces": "",
    "nearest points of the mesh": "",
    "the mesh as a surface": "",
    "grid step readings": "",
    "axes near a patch": "",
    "corners of a region": "",
    "surfaces tried as simpler ones": "",
    "seeds ahead": "",
    "seeds kept": "",
    "fits of a seed": "",
    "surface seeds ahead": "",
    "tubes through a neighbourhood": "",
    "seeds of freeform patches": "",
    "corners of facet lists": "",
    "cylinders grown over blends": "",
    "chains of fillet pieces that join nothing": "",
    "chains of fillet pieces joined ahead": "",
    "freeform areas ahead": "",
    "narrow patches beside freeform areas": "",
    "faces linked by a band": "",
    "rounded edges tried ahead": "",
    "rounded edges tried once": "",
    "flat facets merged by what changed": "",
    "claims ahead": "",
    "sketch pieces ahead": "",
    "threads sharpened ahead": "",
    "thread leads ahead": "",
    "pieces ahead": "",
    "flat groups of a mesh": "",
    "turned faces read": "",
    "thread axes ahead": "",
}

_lock = threading.Lock()
_asked, _differed = {}, {}              # store -> times, in this process
_could = {}                             # store -> times chance could have given another's answer, in this process (could)
_me = [None]                            # when this process first wrote (set then: a module's value may not differ from
                                        # process to process, or no run could take up another's saved stages)
_ending = [False]


# --- the comparison ---------------------------------------------------------

def _shape_bytes(shape):
    """A shape's exact binary form, its triangles left out."""
    import io
    from OCP.BinTools import BinTools, BinTools_FormatVersion
    s = io.BytesIO()
    BinTools.Write_s(shape, s, False, False, BinTools_FormatVersion.BinTools_FormatVersion_CURRENT)
    return s.getvalue()


def _occ_bytes(x):
    """An OpenCascade curve, surface or shape as bytes that hold all its numbers; None for any other object."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace
    from OCP.Geom import Geom_Curve, Geom_Plane, Geom_Surface
    from OCP.Geom2d import Geom2d_Curve
    from OCP.TopoDS import TopoDS_Shape
    from OCP.gp import gp_Ax3
    if isinstance(x, TopoDS_Shape):
        return _shape_bytes(x)
    if isinstance(x, Geom_Curve):
        return _shape_bytes(BRepBuilderAPI_MakeEdge(x).Edge())
    if isinstance(x, Geom2d_Curve):
        return _shape_bytes(BRepBuilderAPI_MakeEdge(x, Geom_Plane(gp_Ax3())).Edge())
    if isinstance(x, Geom_Surface):
        return _shape_bytes(BRepBuilderAPI_MakeFace(x, 1e-7).Face())
    return None


def differs(a, b, at="", depth=0):
    """Where the answers a and b first differ, in words, or None when they are the same to the last bit. Numbers by value
    (a list and a tuple of the same are the same, and so are 1 and np.int64(1)), NaN the same as NaN; surfaces and other
    objects of ours by type and by what they hold, but for the names starting with "_", which are what an object keeps
    for itself."""
    if a is b:
        return None
    if depth > DEPTH:
        return f"{at}: too deep to compare"
    if a is None or b is None:
        return f"{at}: {_short(a)} against {_short(b)}"
    if isinstance(a, np.ndarray) or isinstance(b, np.ndarray):
        if not isinstance(a, (np.ndarray, list, tuple)) or not isinstance(b, (np.ndarray, list, tuple)):
            return f"{at}: {_short(a)} against {_short(b)}"
        A, B = np.asarray(a), np.asarray(b)
        if A.shape != B.shape:
            return f"{at}: shape {A.shape} against {B.shape}"
        if A.dtype == object or B.dtype == object:
            return differs(A.ravel().tolist(), B.ravel().tolist(), at, depth + 1)
        num = A.dtype.kind in "fc" and B.dtype.kind in "fc"
        if np.array_equal(A, B, equal_nan=num):
            return None
        k = int(np.argmax((A != B).ravel()))
        return f"{at}[{k} of {A.size}]: {A.ravel()[k]!r} against {B.ravel()[k]!r}"
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        if len(a) != len(b):
            return f"{at}: {len(a)} items against {len(b)}"
        for k, (x, y) in enumerate(zip(a, b)):
            d = differs(x, y, f"{at}[{k}]", depth + 1)
            if d:
                return d
        return None
    if isinstance(a, dict) and isinstance(b, dict):
        if a.keys() != b.keys():
            return f"{at}: not the same names, {_short(sorted(map(str, a.keys() ^ b.keys())))}"
        for k in a:
            d = differs(a[k], b[k], f"{at}.{k}", depth + 1)
            if d:
                return d
        return None
    if isinstance(a, (bool, int, float, str, bytes, set, frozenset, np.generic)):
        try:
            same = bool(a == b) or (a != a and b != b)
        except Exception as e:
            faults.caught(e)
            same = False
        return None if same else f"{at}: {_short(a)} against {_short(b)}"
    if type(a) is not type(b):
        return f"{at}: a {type(a).__name__} against a {type(b).__name__}"
    if type(a).__module__.startswith("OCP"):
        A, B = _occ_bytes(a), _occ_bytes(b)
        if A is None:
            return f"{at}: a {type(a).__name__} can't be compared"
        return None if A == B else f"{at}: two {type(a).__name__} of other numbers"
    if callable(a) and not hasattr(a, "__dict__"):
        return None if a == b else f"{at}: another function"
    held = _held(a), _held(b)
    return differs(held[0], held[1], f"{at}({type(a).__name__})", depth + 1)


def _held(x):
    """What an object of ours holds, by name."""
    out = dict(getattr(x, "__dict__", {}))
    for c in type(x).__mro__:
        s = c.__dict__.get("__slots__", ())
        for n in (s,) if isinstance(s, str) else s:
            if hasattr(x, n):
                out[n] = getattr(x, n)
    return {k: v for k, v in out.items() if not k.startswith("_")}


def _short(x):
    if isinstance(x, np.ndarray):
        return f"an array {x.shape}"
    s = repr(x)
    return s if len(s) <= 80 else s[:77] + "..."


# --- what a store says ------------------------------------------------------

def same(store, was, fresh, at=""):
    """A store found ``was``; worked out afresh it is ``fresh``. Counts the question, and reports a difference (once a
    store on the result; every one, up to SAID, in the file). True when they are the same. at: where, for a reader."""
    if store not in STORES:
        raise KeyError(f"keptcheck.STORES has no line for {store!r}")
    try:
        why = differs(was, fresh)
    except Exception as e:      # (a comparison that fails is a difference to look at, never the conversion's end)
        faults.caught(e)
        why = f"the comparison failed: {type(e).__name__}: {e}"
    with _lock:
        n = _asked[store] = _asked.get(store, 0) + 1
        k = _differed[store] = _differed.get(store, 0) + bool(why)
    if FILE and not _ending[0]:
        _ending[0] = True
        # (a worker process ends without atexit: multiprocessing runs these instead, and the main process both)
        from multiprocessing.util import Finalize
        Finalize(None, _write_counts, exitpriority=1)
    if why:
        faults.event(EVENT + store, f"{at} {why}".strip())
        if FILE and k <= SAID:
            _line({"store": store, "at": str(at)[:200], "why": why[:300]})
    if FILE and (why or n & (n - 1) == 0):
        _write_counts()         # (at every doubling too: a worker can be ended without a word)
    return not why


def could(store, at, why):
    """A question that the store, as its key stands, could have answered wrongly by chance: no fault here and now, so none is
    reported. Counted, and written to the file with its spot, so that a file that differs can be laid to it, or not."""
    with _lock:
        k = _could[store] = _could.get(store, 0) + 1
    if FILE and k <= 10 * SAID:
        _line({"store": store, "could": True, "at": str(at)[:200], "why": why[:300]})


def counts():
    """{store: (times asked, times it differed)} in this process."""
    with _lock:
        return {s: (n, _differed.get(s, 0)) for s, n in _asked.items()}


def reset():
    """Counts from nought again. What was counted is written down first, under a mark of its own (read adds up the marks)."""
    if FILE and _asked:
        _write_counts()
    _me[0] = None
    with _lock:
        _asked.clear()
        _differed.clear()
        _could.clear()


def _write_counts():
    _line({"counts": {s: list(v) for s, v in counts().items()}})


def _line(row):
    if not FILE:
        return
    if _me[0] is None:
        _me[0] = time.time_ns()
    row = dict(row, process=f"{os.getpid()}.{_me[0]}", run=" ".join(os.path.basename(a) for a in sys.argv[1:4])[:120])
    try:
        # (a number the system gives a second time is appended to: the row's "process" tells the two apart)
        with open(f"{FILE}.{os.getpid()}", "a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
    except OSError:
        pass


def files(path):
    """The files the processes of the runs wrote for MM_S2C_KEPT_CHECK=path."""
    folder, name = os.path.split(os.path.abspath(path))
    return [os.path.join(folder, n) for n in sorted(os.listdir(folder))
            if n == name or (n.startswith(name + ".") and n[len(name) + 1:].isdigit())]


def read(path):
    """(asked, differed, the runs that differed, the differences' rows) by store, over every process's file: PATH.<number>,
    and PATH itself where there is one (a file put together from several)."""
    last, rows, runs = {}, [], {}
    for p in files(path):
        with open(p, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        for line in lines:
            try:
                r = json.loads(line)
            except ValueError:      # (a process ended in the middle of its last line)
                continue
            if "counts" in r:
                last[r["process"]] = r["counts"]        # (each process's counts only grow: its last line has them all)
                runs[r["process"]] = r["run"]
            else:
                rows.append(r)
    asked, differed, where = {}, {}, {}
    for p, c in last.items():
        for s, (n, k) in c.items():
            asked[s] = asked.get(s, 0) + n
            differed[s] = differed.get(s, 0) + k
            if k:
                where.setdefault(s, set()).add(runs[p])
    return asked, differed, where, rows


def main(argv=None):
    path = (sys.argv[1:] if argv is None else argv)[0]
    if not files(path):
        print(f"no process wrote to {path}: the mode was off, or no store was asked")
        return 2
    asked, differed, where, rows = read(path)
    print(f"{'store':<34} {'asked':>10} {'differed':>9} {'runs':>5}  row")
    for s, row in STORES.items():
        print(f"{s:<34} {asked.get(s, 0):>10,} {differed.get(s, 0):>9,} {len(where.get(s, ())):>5}  {row or '-'}")
    for r in dict.fromkeys((r["run"], r["store"], r["at"], r["why"]) for r in rows if r.get("could")):
        print("chance could have answered, " + r[1] + ": " + r[0] + ": " + r[2] + ": " + r[3])
    for s in where:
        print(f"\n{s}: " + ", ".join(sorted(where[s])[:40]))
        for r in [r for r in rows if r["store"] == s and not r.get("could")][:5]:
            print(f"  {r['run']}: {r['at']} {r['why']}")
    return 1 if any(differed.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
