# Changed 2026-12-24: causes() works out the chord rule's
# cause distances ahead over the same workers, by the judge's own _Faces.distance on faces each worker reads from the STEP as
# the judge read it (a binary copy of the faces moved distances in the last bits: the identity table, 12-24 03:38).
"""The judge's closest-point pool (2026-12-23).

Why: on test part 2's saved pair (222,957 triangles, 1,086 faces) a sampled profile of the pinned
judge put 818 of its 1,234 s (66%) in trimesh's closest point, called by judge._closest: the face sweep's 1,594,486
points against the mesh, edge_corners' triangle centres and rule 1's samples against the judge's tessellation. Nearly all of it is
Python loops over single points: the R-tree's count for the memory guard (_candidates, 205 s), its candidate lists (265 s), the
candidates' distances (245 s), and trimesh's cache hashing (78 s).

How: each point's answer is its own. Its candidates are the triangles whose boxes meet its own search box, their distances are
row-by-row arithmetic, and its pick is an argsort of its own distances (trimesh.proximity.closest_point; judge._closest_raw's
batches already rely on this: "answers are each point's own, so the batches change no number"). So the points are cut into ordered
chunks, each chunk goes to a worker process that holds the same mesh (the same float64 corners and faces, shared once through
shared memory and copied, built with process=False as the judge builds its unit copy), each worker runs the judge's own
_closest_raw on its chunk, and the answers are joined back in the points' order. Nothing on the card changes, and no field is added:
the pool reports on stderr only.

The pool lives for one judge() call (session) and starts at the first call with at least POOL_LEAST points. Its size is one of
SIZES, the largest that memory allows with FREE_KEEP of it left free, and never follows the machine's load: a pool sized down
by the load made a big job slower than the single process it replaced (test part 2 on 4 workers; a count on 1). Whoever starts
the judge states its processors to the gate (GATE_CORES), and the gate makes the start wait
for room. Where memory allows none of SIZES the pool runs thin, down to THIN at most, and says so. JUDGE_WORKERS=N forces N
workers; JUDGE_WORKERS=1 keeps every call in the judge's own process. A pool that fails is a bug (faults.caught: it stops a
strict run) and otherwise the call is answered in the judge's own process, the same numbers. Each worker reports its own peak
memory with its answers, and the pool prints the most and the median beside its estimate when it closes.

The cause distances (causes, 2026-12-24): the chord rule's cause (judge.inscribed_left) asks for a sweep point's mesh corners'
distances to faces, each worked out on its own by judge._Faces.distance (two projectors set up once per face, a trim test, and
BRepExtrema for a foot off the trim). On test part 1 they were 116 s of a 235 s judge, nearly all of it BRepExtrema. The judge
lists every pair its searches could ask for before they run; causes() sends the pairs, grouped by face, to the workers, which
read the faces from the STEP as the judge read it (judge.read_framed with the same frame and reader's ceiling), once per call,
and work each pair out by the same _Faces.distance; the searches then run in the judge's own process with the answers served
as they ask. Not a binary copy of the faces: a BinTools round trip moved 41 of test part 1's 16,260 distances in the last bits
(up to 9e-15), while the faces read from the file in another process gave all 16,260 bit for bit (2026-12-24; the faces as read
carry no triangulation, and the judge's own numbers don't depend on it). A worker reports the seconds each pair took, which the
card's cause seconds then show."""
import math
import os
import sys
import time
import uuid
from contextlib import contextmanager

import numpy as np

from mmm import faults

SIZES = (16, 8)           # workers: the largest of these that memory allows (a fixed useful size: 16 where
                          # memory allows and 8 otherwise)
THIN = 4                  # workers at most where memory allows none of SIZES (the pool says so; fewer if memory allows fewer)
FREE_KEEP = 0.20          # share of memory left free (the gate's floor)
TASKS_PER_WORKER = 4      # chunks per worker, so a slow chunk doesn't leave the others idle at the end
POOL_LEAST = 4096         # points: a call with fewer is answered in the judge's own process (a pool's start costs seconds)
CHUNK_LEAST = 1024        # points in a chunk, at least
BASE_BYTES = 400 * 2**20  # a worker before any mesh: Python, numpy, trimesh, OpenCascade and the judge (to be measured)
TRIANGLE_BYTES = 450      # a worker's bytes per triangle of a mesh it holds: corners, faces, triangles, normals, R-tree, kd-tree
HELD = 2                  # meshes a worker keeps (the judge's tessellation and the mesh); older ones are dropped
CAUSE_LEAST = 512         # cause distances worth the pool: about 4.5 s in the judge's own process at test part 1's 8.7 ms a distance
                          # (12-24), the order of a pool's start (picked); a call with fewer is answered where the judge asks
CAUSE_CHUNK_LEAST = 64    # cause distances in a chunk, at least

_S = {"on": 0, "pool": None, "workers": 0, "shared": {}, "broken": False, "calls": 0, "points": 0, "seconds": 0.0,
      "peaks": {}, "per": 0, "cause_calls": 0, "cause_pairs": 0, "cause_seconds": 0.0}
      # (peaks: each worker's own peak memory, as it reports it with its answers; per: the estimate)


def _say(text):
    print(f"judge pool: {text}", file=sys.stderr, flush=True)


@contextmanager
def session():
    """One judge() call: the pool (if any call asks for it) lives until this ends, and its shared memory is freed."""
    _S["on"] += 1
    try:
        yield
    finally:
        _S["on"] -= 1
        if not _S["on"]:
            _close()


def _close():
    pool, _S["pool"] = _S["pool"], None
    if pool is not None:
        pool.shutdown(wait=True, cancel_futures=True)
        _say(f"{_S['calls']} pooled calls, {_S['points']} points, {_S['seconds']:.1f} s with {_S['workers']} workers")
        if _S["cause_calls"]:
            _say(f"{_S['cause_calls']} pooled cause calls, {_S['cause_pairs']} distances, {_S['cause_seconds']:.1f} s")
        if _S["peaks"]:
            # (measured, to hold the estimate that sizes the pool against: test part 2's 1,187 MB a worker left it 4 workers)
            pk = sorted(_S["peaks"].values())
            _say(f"workers' peak memory (their own reading): most {pk[-1] / 2**20:.0f} MB, median {pk[len(pk) // 2] / 2**20:.0f} MB, "
                 f"of {len(pk)} that answered; the estimate was {_S['per'] / 2**20:.0f} MB a worker")
    for _, handles, _ in _S["shared"].values():
        for h in handles:
            h.close()
            h.unlink()
    _S.update(shared={}, workers=0, broken=False, calls=0, points=0, seconds=0.0, peaks={}, per=0, cause_calls=0, cause_pairs=0,
              cause_seconds=0.0)


def _peak():
    """this process's peak physical memory in bytes (Windows: the peak working set; elsewhere the peak resident set), or 0"""
    try:
        if sys.platform == "win32":
            import ctypes
            from ctypes import wintypes

            class Counters(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
                    (n, ctypes.c_size_t) for n in ("peak_working_set", "working_set", "quota_peak_paged", "quota_paged",
                                                   "quota_peak_nonpaged", "quota_nonpaged", "pagefile", "peak_pagefile")]
            c = Counters()
            c.cb = ctypes.sizeof(Counters)
            k = ctypes.windll.kernel32
            k.GetCurrentProcess.restype = wintypes.HANDLE
            k.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
            return int(c.peak_working_set) if k.K32GetProcessMemoryInfo(k.GetCurrentProcess(), ctypes.byref(c), c.cb) else 0
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return int(peak) * (1 if sys.platform == "darwin" else 1024)     # (bytes on macOS, kilobytes on Linux)
    except Exception as e:
        faults.caught(e)
        return 0


def _memory():
    """(free bytes, total bytes) of physical memory, or (None, None)"""
    try:
        if sys.platform == "win32":
            import ctypes

            class Status(ctypes.Structure):
                _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
                    (n, ctypes.c_ulonglong) for n in ("total", "free", "total_page", "free_page", "total_virtual",
                                                      "free_virtual", "free_extended")]
            s = Status()
            s.length = ctypes.sizeof(Status)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)):
                return None, None
            return int(s.free), int(s.total)
        info = {}
        with open("/proc/meminfo") as f:
            for line in f:
                k, v = line.split(":", 1)
                info[k] = int(v.split()[0]) * 1024
        return info.get("MemAvailable"), info.get("MemTotal")
    except Exception as e:
        faults.caught(e)
        return None, None


def _size(triangles):
    """(workers, why) for a pool whose workers will hold meshes of about this many triangles in all: the largest of SIZES that
    memory and the processors allow, whatever the load (see the module's note); where none fits, up to THIN"""
    per = _S["per"] = BASE_BYTES + TRIANGLE_BYTES * triangles
    forced = os.environ.get("JUDGE_WORKERS")
    if forced:
        return max(1, int(forced)), "JUDGE_WORKERS"
    cpu = os.cpu_count() or 2
    free, total = _memory()
    by_mem = int((free - FREE_KEEP * total) // per) if free and total else SIZES[0]
    room = min(cpu - 2, by_mem)
    n = next((s for s in SIZES if s <= room), max(1, min(THIN, room)))
    return n, (f"{cpu} processors; {free / 2**30 if free else 0:.1f} GB free of {total / 2**30 if total else 0:.1f}, about "
               f"{per / 2**20:.0f} MB a worker (room for {by_mem}); sizes {SIZES}" + ("" if n in SIZES else "; thin: memory or the processors allow no more"))


def _share(mesh):
    """the mesh's corners and faces in shared memory, once per mesh object: (key, meta)"""
    held = _S["shared"].get(id(mesh))
    if held is not None and held[2] is mesh:
        return held[0]
    from multiprocessing import shared_memory
    meta, handles = {"key": uuid.uuid4().hex}, []
    for name, a in (("v", np.ascontiguousarray(mesh.vertices, dtype=np.float64)), ("f", np.ascontiguousarray(mesh.faces))):
        h = shared_memory.SharedMemory(create=True, size=max(1, a.nbytes))
        np.ndarray(a.shape, a.dtype, buffer=h.buf)[...] = a
        handles.append(h)
        meta[name] = (h.name, a.shape, a.dtype.str)
    _S["shared"][id(mesh)] = (meta, handles, mesh)   # (the mesh is held, so its id can't be reused while shared)
    return meta


def _start(triangles):
    if _S["pool"] is not None or _S["broken"]:
        return _S["pool"]
    n, why = _size(triangles)
    _S["workers"] = n
    if n <= 1:
        _S["broken"] = True     # (not broken: one worker is no pool; every call stays in the judge's own process)
        _say(f"no pool ({why})")
        return None
    import multiprocessing
    from concurrent.futures import ProcessPoolExecutor
    blas = os.environ.get("OPENBLAS_NUM_THREADS")
    os.environ["OPENBLAS_NUM_THREADS"] = "1"   # (the workers' numpy: one thread each, as the engine's workers)
    try:
        _S["pool"] = ProcessPoolExecutor(max_workers=n, mp_context=multiprocessing.get_context("spawn"))
    finally:
        if blas is None:
            os.environ.pop("OPENBLAS_NUM_THREADS", None)
        else:
            os.environ["OPENBLAS_NUM_THREADS"] = blas
    _say(f"{n} workers ({why})")
    return _S["pool"]


def closest(mesh, points, raw):
    """raw(mesh, points) (the judge's _closest_raw), its points answered over the pool in ordered chunks when a session is on
    and there are at least POOL_LEAST of them; the same (closest, distance, triangle) arrays either way"""
    points = np.asarray(points, dtype=np.float64)
    if not _S["on"] or len(points) < POOL_LEAST or _S["broken"]:
        return raw(mesh, points)
    t0 = time.time()
    try:
        pool = _start(len(mesh.faces) * HELD)
        if pool is None:
            return raw(mesh, points)
        meta = _share(mesh)
        size = max(CHUNK_LEAST, math.ceil(len(points) / (TASKS_PER_WORKER * _S["workers"])))
        futs = [pool.submit(_w_closest, meta, points[i:i + size]) for i in range(0, len(points), size)]
        parts = [f.result() for f in futs]
    except Exception as e:
        faults.caught(e)
        _say(f"the pool failed ({type(e).__name__}: {e}); this call and the rest run in the judge's own process")
        _S["broken"] = True
        return raw(mesh, points)
    _S["calls"] += 1
    _S["points"] += len(points)
    _S["seconds"] += time.time() - t0
    for p in parts:
        if len(p) > 3 and p[4]:
            _S["peaks"][p[3]] = max(_S["peaks"].get(p[3], 0), p[4])     # (a worker's process id and its peak so far)
    return tuple(np.concatenate([p[k] for p in parts]) for k in range(3))


def causes(read_as, n_faces, coords, js, triangles):
    """(distances, seconds): for each pair, point coords[n]'s distance to face js[n] by judge._Faces.distance and the seconds it
    took, worked out over the pool in the pairs' order; or None where the judge works them out itself as it asks (no session,
    fewer than CAUSE_LEAST pairs, no pool, or the pool failed). read_as: (STEP path, frame factor, reader's ceiling), the judge's
    own read_framed call; each worker reads the faces so (a BinTools copy of them moved 41 of test part 1's 16,260 distances in the
    last bits, up to 9e-15; read from the file in another process, none moved, 12-24) and checks it got n_faces. triangles sizes
    a pool started here, as closest() sizes one."""
    if not _S["on"] or len(js) < CAUSE_LEAST or _S["broken"]:
        return None
    t0 = time.time()
    try:
        pool = _start(triangles)
        if pool is None:
            return None
        meta = {"key": uuid.uuid4().hex, "read_as": tuple(read_as), "faces": int(n_faces)}
        order = np.argsort(js, kind="stable")    # (a face's pairs together: a worker sets up few faces' projectors)
        size = max(CAUSE_CHUNK_LEAST, math.ceil(len(js) / (TASKS_PER_WORKER * _S["workers"])))
        futs = [pool.submit(_w_causes, meta, coords[order[i:i + size]], js[order[i:i + size]]) for i in range(0, len(js), size)]
        parts = [f.result() for f in futs]
    except Exception as e:
        faults.caught(e)
        _say(f"the pool failed ({type(e).__name__}: {e}); this call and the rest run in the judge's own process")
        _S["broken"] = True
        return None
    got, took = np.empty(len(js)), np.empty(len(js))
    got[order] = np.concatenate([p[0] for p in parts])
    took[order] = np.concatenate([p[1] for p in parts])
    for p in parts:
        if p[3]:
            _S["peaks"][p[2]] = max(_S["peaks"].get(p[2], 0), p[3])
    _S["cause_calls"] += 1
    _S["cause_pairs"] += len(js)
    _S["cause_seconds"] += time.time() - t0
    _say(f"{len(js)} cause distances in {time.time() - t0:.1f} s ({float(took.sum()):.1f} s in the workers, each reading the "
         f"STEP itself)")
    return got, took


# --- in the workers ---

_W = {}   # key -> the worker's own copy of a shared mesh, oldest first


def _attach(spec):
    from multiprocessing import shared_memory
    name, shape, dtype = spec
    try:
        h = shared_memory.SharedMemory(name=name, track=False)   # (3.13+: the judge's process frees it, not this worker's tracker)
    except TypeError:
        h = shared_memory.SharedMemory(name=name)
    try:
        return np.array(np.ndarray(shape, np.dtype(dtype), buffer=h.buf))   # (a copy: trimesh may cache on its arrays)
    finally:
        h.close()


def _w_closest(meta, points):
    """a chunk's answers from the judge's own _closest_raw, on this worker's copy of the mesh"""
    m = _W.get(meta["key"])
    if m is None:
        import trimesh
        m = _W[meta["key"]] = trimesh.Trimesh(_attach(meta["v"]), _attach(meta["f"]), process=False)
        while len(_W) > HELD:
            _W.pop(next(iter(_W)))
    from .judge import _closest_raw
    return (*_closest_raw(m, points), os.getpid(), _peak())   # (the answers, then who answered and its peak memory)


_WF = {}  # key -> the worker's own faces (judge._Faces) for the call it serves; one call's at a time


def _w_causes(meta, coords, js):
    """a chunk's cause distances by the judge's own _Faces.distance, on faces this worker read from the file as the judge read it
    (read_framed with the same frame and ceiling), with each one's seconds"""
    from OCP.gp import gp_Pnt
    fd = _WF.get(meta["key"])
    if fd is None:
        from OCP.TopAbs import TopAbs_FACE
        from OCP.TopoDS import TopoDS
        from .judge import _Faces, listed, read_framed
        shape, _ = read_framed(*meta["read_as"])
        faces = [TopoDS.Face(f) for f in listed(shape, TopAbs_FACE)] if shape is not None and not shape.IsNull() else []
        if len(faces) != meta["faces"]:
            raise RuntimeError(f"the worker read {len(faces)} faces from {meta['read_as'][0]}, not the judge's {meta['faces']}")
        _WF.clear()
        fd = _WF[meta["key"]] = _Faces(faces)
    got, took = np.empty(len(js)), np.empty(len(js))
    for n, (p, j) in enumerate(zip(coords, js)):
        t0 = time.perf_counter()
        got[n] = fd.distance(gp_Pnt(*p), int(j))
        took[n] = time.perf_counter() - t0
    return got, took, os.getpid(), _peak()
