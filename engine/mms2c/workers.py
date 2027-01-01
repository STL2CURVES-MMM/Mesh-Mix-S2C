# Modified 2026-12-31 (for EFF_POOL_SMALL): on a small mesh the workers are counted by what they take there, and this process with them (_workers_for);
# a pool that breaks down while it is still being filled is no fault of the program (_start).
# Modified 2026-12-30: answers() waits for the workers' answers as long as any come back.
# Modified 2026-12-30 (MM_S2C_FILES_AT_ONCE, not set by default): a program that converts several files at a time says how many, and each engine takes its share of the free memory only.
# Modified 2026-12-30 (DESIGN_READING_SHARED, standing on): what is shared carries how the file wrote its numbers, so that a worker measures a mesh as this process does (share, load).
# Modified 2026-12-30 (EFF_SAY_REFUSED, standing on): a pool whose workers' last digits differ from this process's is said to be unused, once (same_numbers).
# Modified 2026-12-26 (with DESIGN_SUM_PIECES=1, standing on): the long product of numbers summed in pieces (longsum.product), so that
# neither the number of threads nor the library's block length changes a digit.
# Modified 2026-12-04: start() refuses to run in a worker importing an unguarded script;
# a pool whose worker was stopped for that raises UnguardedScript (a programming error) from get(), and a start failure is printed.
# Modified 2026-12-01: EFF_SHARE_SWEEP on by default from 5.0.0; =0 for the old way.
# Modified 2026-12-01 (with EFF_SHARE_SWEEP=1): share files carry their writer's process id, and
# the pool's first start sweeps those whose writer is gone, and older leftovers (share files, parts and mesh folders) past a day.
# Modified 2026-11-24 (profile surfaces; measurement only, EFF_POOL_LATE=1): get(wait=False) finds no pool, as before the pool has started.
"""
Worker processes for the slow steps that split into independent pieces: the surface
passes over separate smooth regions (features.py) and the blend fills (build.py).

OpenCascade, and numpy on the small arrays this program mostly handles, keep hold of
Python's lock while they work, so threads take turns rather than run at once; separate
processes don't. Starting them takes a second or so each on Windows, so they are started
in the background as a conversion begins (start), while the mesh is repaired and its
first surfaces found. Big data they all need (the mesh) is written once to a file
(share) and read by each worker once (load).
"""
import atexit
from mmm import faults
import multiprocessing
import os
import pickle
import contextlib
import sys
import tempfile
import threading
# (imported before stop is registered to run at exit: exit handlers run last-registered
# first, and multiprocessing's own one waits for every worker to end by itself, which
# workers still waiting for jobs never do)
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from .longsum import product

WORKERS = max(1, min(16, (os.cpu_count() or 2) - 2))     # processes working at once, at most
# Each worker holds its own copy of the mesh and what is worked out from it; on a big
# mesh that is gigabytes apiece. They are only as many as the free memory takes
# (measured 2026-10-18 on a 920k-triangle mesh, every triangle nearly a facet of its
# own: the mesh read back in a worker 3.2 GB, 0.6 GB once packed, 1.35 GB with its edge
# tables rebuilt, see features.Mesh.__getstate__; at 1.5 KB a triangle and unpacked, 16
# workers took 5-7 GB each, and the machine ran out of memory and page file; packed,
# each peaked at 2.34 GB in its seed passes):
WORKER_MB = 300             # MB a worker takes besides the mesh (its working set, imports done)
WORKER_KB = 2.6             # KB a worker takes per triangle of the part (2.34 GB seen at 920k)
MAIN_KB = 6.0               # KB this process takes per triangle (4.6 GB seen at 920k)
MEMORY_SHARE = ONE_SHARE = 0.75     # share of the free memory the conversion may take (the first is cut into parts below and in a split project's processes)
# (on a mesh of a few thousand triangles at most, where the mesh itself is nothing. From 303 recorded conversions, 2026-12-31: a worker takes 282 MB at the fullest
# moment, the most 429 on the average of a run's; this process grows by up to 950 in 95 of 100 once it has started, by 1,560 in 99. Counted as above, 2 GB free
# gave 5 workers)
SMALL_UNDER = 5000          # triangles
SMALL_WORKER_MB = 390       # MB
SMALL_MAIN_MB = 950         # MB this process, and each other one converting at this time, may yet grow by


def _files_at_once():
    """How many files are being converted at this time, this one counted: MM_S2C_FILES_AT_ONCE, set by the program that starts the engines (1 when it says nothing, or
    nothing that can be read). Each engine starts its own workers by the memory it finds free, and two that start together both find the same gigabytes: with 4 GB free
    and 8 processors, a part of 50,000 triangles starts 6 workers and takes 2.8 GB, and two such take 5.6. An engine can't know of the others by itself, and what they have yet to take can't be seen; the program that starts them knows. Only the memory is
    shared out: while one file is at a step for one core, the other may use them all, and a worker that waits takes none."""
    try:
        return max(1, int(os.environ.get("MM_S2C_FILES_AT_ONCE") or 1))
    except ValueError:
        return 1


MEMORY_SHARE = MEMORY_SHARE / _files_at_once()
SHARE_SWEEP = os.environ.get("EFF_SHARE_SWEEP", "1") == "1"   # (on from 5.0.0) share files carry their writer's process id, and those whose writer is gone are swept as the pool first starts
SAY_REFUSED = os.environ.get("EFF_SAY_REFUSED", "0") == "1"   # say so when the workers are refused for their last digits (same_numbers)
READING_SHARED = os.environ.get("DESIGN_READING_SHARED", "0") == "1"   # the file's reading (mmm/precision.py reading) goes to the workers with whatever is shared
SWEEP_OLD_HOURS = 24.0      # hours: a leftover with no process id in its name (an older run's share file, a parts or mesh folder) older than this belongs to no live run
SHARE_PREFIX = "mms2c_"   # the share files' name, in the temporary folder (with EFF_SHARE_SWEEP "stl2curves-<pid>-": a hyphen never
                               # appears in mkstemp's random part, so no older name can read as a process id)
SWEEP_DIRS = ("mms2c_parts_", "mms2c_mesh_")   # temporary folders a conversion makes (merged.py) and a killed one leaves

_pool = None                        # the pool, once its workers are all up
_launching = None                   # the pool while its workers are being launched
_starting = None                    # the thread launching them
_cancel = False                     # stop() was called while they were being launched
_leftovers = False
_unguarded = None                   # UnguardedScript once a worker was stopped for an unguarded script (raised by get)
_files = []
_swept = False                       # (EFF_SHARE_SWEEP) this process has swept the leftovers once
_job = None                         # (Windows) the job object the workers are put in
_guarded = set()                    # pids of the workers put in it
_loaded = {}                        # (in a worker) key -> object, the few read last (a job may put what it made of one in its place: mmm/roundcores.py)
_read_as = {}                       # (in a worker) key -> the file's reading as it was when that object was shared
memo = {}                           # (in a worker) anything worth keeping between jobs
_a_worker = False                   # this process is one of the pool's
_stage = [None]                     # (in a worker) the part of the conversion its last job belonged to (at)


def start(triangles=0):
    """Start the worker processes in the background (no-op if running or not wanted),
    as many as fit in the free memory for a part of this many triangles. They are kept
    for further parts and stopped when the program ends."""
    global _starting, _cancel, _swept
    faults.refuse_unguarded()
    if SHARE_SWEEP and not _swept:
        _swept = True
        sweep()
    n = _workers_for(triangles)
    if n > 1 and _pool is None and _starting is None:
        _cancel = False
        _starting = threading.Thread(target=_start, args=(n,), daemon=True)
        _starting.start()


def _workers_for(triangles):
    free = _free_memory()
    if free is None:
        return WORKERS
    if 0 < triangles < SMALL_UNDER:
        at_once = ONE_SHARE / MEMORY_SHARE      # (files and parts being converted now, this one counted)
        return max(1, min(WORKERS, int(MEMORY_SHARE * (free - at_once * SMALL_MAIN_MB * 2**20) // (SMALL_WORKER_MB * 2**20))))
    each = WORKER_MB * 2**20 + WORKER_KB * 2**10 * triangles
    return max(1, min(WORKERS, int((MEMORY_SHARE * free - MAIN_KB * 2**10 * triangles) // each)))


def _free_memory():
    """Bytes of physical memory free now, or None if that can't be found out."""
    try:
        if os.name == "nt":
            import ctypes

            class Status(ctypes.Structure):
                _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
                    (name, ctypes.c_ulonglong) for name in ("total", "free", "total_page", "free_page",
                                                             "total_virtual", "free_virtual", "free_extended")]
            status = Status()
            status.length = ctypes.sizeof(Status)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return None
            return status.free
        # (Linux counts the files it has cached as used, and gives them up when asked: on a machine that has run a
        # while almost nothing is "free", and going by that alone the engine gave itself one worker, or none.
        # MemAvailable is what a program can still have)
        try:
            with open("/proc/meminfo", encoding="ascii") as f:
                for line in f:
                    if line.startswith("MemAvailable:"):
                        return int(line.split()[1]) * 1024
        except (OSError, ValueError, IndexError):
            pass
        return os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    except (AttributeError, OSError, ValueError):
        return None


def _start(n):
    global _pool, _launching, _unguarded
    seen = {}
    # (one BLAS thread in each worker: the parallel work is the processes themselves, and
    # OpenBLAS sets aside buffers for a thread per core as numpy loads, 1.5 GB of
    # committed memory per worker that was never touched, which with 16 workers on a big
    # mesh ran Windows out of page file. Read by the workers as they start; numpy here
    # in this process has loaded already and keeps its own threads)
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    try:
        pool = _launching = ProcessPoolExecutor(n, initializer=_begin_worker)
        _quiet_when_stopped(pool)
        # (on Windows a worker is only launched when a job finds none idle, one at a
        # time, in the middle of sending work out: they are all launched here instead,
        # one by one, minding stop() meanwhile. Each launch takes a second or so, however
        # it is done (16 took 16-18 s), so the pool is handed out as soon as its first
        # worker answers and the rest join it as they come up: waiting for all of them,
        # a 7,600-triangle part spent 11 of its 30 s waiting)
        pool._adjust_process_count = lambda *args: None
        try:
            while len(pool._processes) < n and not _cancel:
                pool._spawn_process()
                seen.update(pool._processes)
                _guard(pool)
                if _pool is None and not _cancel:
                    pool.submit(int).result()
                    _pool = pool
        except Exception as fault:      # not engine work: broken() may end the pool while it is still being filled, and has said so then
            if getattr(pool, "_stopping_on_purpose", False):
                return
            faults.caught(fault)
            if _pool is None and _stopped_unguarded(seen):
                raise faults.UnguardedScript(faults.UNGUARDED) from fault
        _guard(pool)
        if _pool is None and not _cancel and pool._processes:
            pool.submit(int).result()
            _pool = pool
    except faults.UnguardedScript as fault:
        _pool = None
        _unguarded = fault          # (raised by get() in the conversion's own thread: this one is a background thread)
    except Exception as fault:
        faults.caught(fault)
        _pool = None                # (no worker processes to be had: the work is done here)
        faults.event("the worker processes couldn't be started, so everything was done on one core, which takes longer")
        sys.stderr.write(f"stl2curves: the worker processes couldn't be started ({type(fault).__name__}: {fault}), "
                         "so everything is done on one core, which takes longer\n")


def _stopped_unguarded(seen):
    """Whether a worker ended with faults.UNGUARDED_EXIT (faults.refuse_unguarded): the script that
    started this program lacks its `if __name__ == "__main__"` guard. (`seen` holds every worker
    launched: the pool forgets them once it breaks.)"""
    for proc in seen.values():
        proc.join(5)                # (a worker that failed to start has ended, or ends in a moment)
        if proc.exitcode == faults.UNGUARDED_EXIT:
            return True
    return False


def get(wait=True):
    """The pool of worker processes once started, or None. If it is still starting, wait
    for it (wait True) or not (None: small jobs are quicker done in this process)."""
    global _starting, _unguarded
    if not wait and os.environ.get("EFF_POOL_LATE") == "1":
        return None     # (measurement: every caller that won't wait finds no pool, as when it hasn't started yet)
    if _starting is not None:
        # (usable once its first worker is up: see _start)
        while _pool is None and _starting.is_alive():
            if not wait:
                return None
            _starting.join(0.02)
        if not _starting.is_alive():
            _starting = None
    if _unguarded is not None:
        e, _unguarded = _unguarded, None
        raise e                     # (once, here in the conversion's thread: a programming error, see faults.refuse_unguarded)
    if _pool is not None:
        _guard(_pool)               # (the pool replaces a worker that died)
    return _pool


def abandoned():
    """A job was given up while still running (an overrunning fill or fuse): the workers
    are restarted after this part (see finish), not left grinding into the next one."""
    global _leftovers
    _leftovers = True


def answers(jobs, seconds, late=None):
    """The answers of jobs sent to the pool, in the jobs' order. They are waited for as long as any come back: a limit for all of them together would give up a large part's
    many jobs just where the workers are needed most. Once none has come back for ``seconds``, those still out are given up, all of them before anything else is done, and a
    worker still at one is restarted after this part (abandoned). For each job given up, and each a worker failed at, late(its place in jobs) stands in its place: the work
    done in this process, where meshguard watches the mesher and a fault is seen; without ``late`` it is None. An answer that comes after that isn't used."""
    out = set(jobs)
    while out:
        came, out = wait(out, timeout=seconds, return_when=FIRST_COMPLETED)
        if not came:
            break
    if any([not (job.cancel() or job.done()) for job in out]):      # (a list: every one of them is taken back, not just those before the first that can't be)
        abandoned()
    return [job.result() if job not in out and faults.clean(job) else late(k) if late is not None else None for k, job in enumerate(jobs)]


def finish():
    """At the end of a part: keep the workers for the next one, unless jobs were given up."""
    global _leftovers
    if _leftovers:
        _leftovers = False
        stop()


def broken():
    """The pool failed: stop using it (the work falls back to this process, slower, with the
    same results)."""
    global _pool
    pool, _pool = _pool, None
    if pool is not None:
        faults.event("the worker processes broke down, so the rest was done on one core, which takes longer")
        _terminate(pool)


def stop():
    """Stop the worker processes (any still grinding on an overrunning job included, and
    any still being launched)."""
    global _pool, _launching, _starting, _cancel
    _cancel = True
    if _starting is not None:
        _starting.join()            # (at most the one launch under way)
        _starting = None
    pools = {id(p): p for p in (_pool, _launching) if p is not None}
    _pool = _launching = None
    for pool in pools.values():
        _terminate(pool)
    for path in _files:
        try:
            os.remove(path)
        except OSError:
            pass
    _files.clear()
    _guarded.clear()


atexit.register(stop)


def _stop_launching():
    """At interpreter shutdown, before concurrent.futures' own handler: stop launching
    workers (the one under way finished) and stop them. That handler tells the workers it knows of to
    quit and waits for them all, so one launched after it looked never heard and the
    program never ended (a part converted in 11 s, its workers still coming up, then
    hung)."""
    global _cancel
    _cancel = True
    if _starting is not None:
        _starting.join()
    # (and the workers stopped outright: told to quit, each still coming up finished
    # loading first, 5 s on a small part's exit)
    stop()


# (threading's exit handlers run last-registered first: this one before the pool's)
threading._register_atexit(_stop_launching)


def _quiet_when_stopped(pool):
    """The pool's call queue says nothing when its pipe fails because the pool is being stopped on purpose: the
    workers are terminated at once (_terminate), and the queue's feeder thread may still be writing a cancelled job
    into a worker's pipe, which then fails with "handle is closed" and printed a traceback into the log (two parts
    of 278 in a full run, results unharmed). Every other feeder error goes to the queue's own hook as before."""
    q = getattr(pool, "_call_queue", None)
    if q is None:
        return
    orig = q._on_queue_feeder_error

    def on_error(e, obj):
        if getattr(pool, "_stopping_on_purpose", False) and isinstance(e, OSError):
            return
        orig(e, obj)

    q._on_queue_feeder_error = on_error


def _terminate(pool):
    pool._stopping_on_purpose = True
    for p in list((getattr(pool, "_processes", None) or {}).values()):
        p.terminate()
    pool.shutdown(wait=False, cancel_futures=True)


def _guard(pool):
    """Tie the pool's workers to this process's life. Exit handlers (stop) don't run when
    this process is killed outright (Task Manager, a closed window, a stopped batch), and
    Windows leaves children running when their parent dies: the workers sat waiting for
    jobs for good, each holding its copy of the mesh. On Windows they go in a job object
    that kills them when its last handle, held only by this process, closes (only the
    workers: put in the job, a host program like FreeCAD would take its own later
    children down with it). Elsewhere each worker watches for its parent itself."""
    global _job
    if os.name != "nt":
        return
    try:
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        if _job is None:
            kernel.CreateJobObjectW.restype = wintypes.HANDLE
            job = kernel.CreateJobObjectW(None, None)      # (handle not inherited)
            if not job:
                return

            class Limits(ctypes.Structure):
                _fields_ = [("per_process_time", ctypes.c_int64), ("per_job_time", ctypes.c_int64),
                            ("flags", wintypes.DWORD), ("min_ws", ctypes.c_size_t),
                            ("max_ws", ctypes.c_size_t), ("active", wintypes.DWORD),
                            ("affinity", ctypes.c_size_t), ("priority", wintypes.DWORD),
                            ("scheduling", wintypes.DWORD)]

            class Extended(ctypes.Structure):
                _fields_ = [("basic", Limits), ("io", ctypes.c_uint64 * 6)] + [
                    (name, ctypes.c_size_t) for name in ("process_memory", "job_memory",
                                                         "peak_process_memory", "peak_job_memory")]
            info = Extended()
            info.basic.flags = 0x2000           # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            if not kernel.SetInformationJobObject(wintypes.HANDLE(job), 9,  # extended limits
                                                  ctypes.byref(info), ctypes.sizeof(info)):
                kernel.CloseHandle(wintypes.HANDLE(job))
                return
            _job = job
        for pid, p in list((getattr(pool, "_processes", None) or {}).items()):
            if pid not in _guarded and p.is_alive():
                # (a Process's sentinel on Windows is its process handle)
                if kernel.AssignProcessToJobObject(wintypes.HANDLE(_job), wintypes.HANDLE(p.sentinel)):
                    _guarded.add(pid)
    except Exception as fault:
        faults.caught(fault)                        # (no job: the workers are only stopped at a normal exit)


def _begin_worker():
    """The first thing a worker does. (A project's part has a process of its own too, which watches its parent like a worker, but converts, and reads its file itself.)"""
    global _a_worker
    _a_worker = True
    _watch_parent()


def _watch_parent():
    """In a worker: end when the parent process does (outside Windows the job object of
    _guard isn't there; the wait is on the parent's handle or pipe, no polling)."""
    parent = multiprocessing.parent_process()
    if parent is not None and os.name != "nt":
        def watch():
            parent.join()
            os._exit(1)
        threading.Thread(target=watch, daemon=True).start()


def _alive(pid):
    """Whether a process of this id is running (EFF_SHARE_SWEEP). On Windows os.kill(pid, 0) would end the process, so the
    process is opened and its exit code read instead; a process that can't be opened for lack of rights is running."""
    if pid == os.getpid():
        return True
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, int(pid))       # (PROCESS_QUERY_LIMITED_INFORMATION)
        if not h:
            return ctypes.GetLastError() == 5            # (ERROR_ACCESS_DENIED: it exists)
        try:
            code = ctypes.c_ulong()
            return bool(k.GetExitCodeProcess(h, ctypes.byref(code))) and code.value == 259    # (STILL_ACTIVE)
        finally:
            k.CloseHandle(h)
    try:
        os.kill(int(pid), 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


RUNNING = "stl2curves_running_"     # a file of this name and the process's id lies in the temporary folder for as long as an engine converts
_converting = 0                     # conversions under way in this process, one inside the other (a split project's parts, in turn)
part_of_another = False             # this process converts one part for another, which has the file


@contextlib.contextmanager
def converting(told=True):
    """(EFF_PARTS_AT_ONCE) While this process converts, other engines can see that it does (others): the app starts an engine for each file, and each read the whole machine
    as its own. told: False leaves it out. No file can be laid: nobody sees this one, and all goes on as before."""
    global _converting
    path = os.path.join(tempfile.gettempdir(), RUNNING + str(os.getpid()))
    mine = told and not part_of_another and not _converting
    _converting += 1
    try:
        if mine:
            try:
                open(path, "w").close()
            except OSError:
                pass
        yield
    finally:
        _converting -= 1
        if mine:
            try:
                os.remove(path)
            except OSError:
                pass


def others():
    """How many other engines are converting on this machine now. A file whose process is gone was left by a killed one, and is removed."""
    import glob
    n = 0
    for path in glob.glob(os.path.join(tempfile.gettempdir(), RUNNING + "*")):
        pid = os.path.basename(path)[len(RUNNING):]
        if not pid.isdigit() or int(pid) == os.getpid():
            continue
        if _alive(int(pid)):
            n += 1
            continue
        try:
            os.remove(path)
        except OSError:
            pass
    return n


def sweep(folder=None, now=None):
    """(EFF_SHARE_SWEEP) Remove what killed conversions left in the temporary folder: share files whose writer's process is gone
    (the id is in the name, "stl2curves-<pid>-..."), and those of the older form, and the parts and mesh folders, once they are
    SWEEP_OLD_HOURS old (nothing tells whose they are). A run killed mid-pass never reaches stop(): 6,602 files, 64 GB, had
    gathered in a week (2026-11-30). Returns how many it removed."""
    import glob
    import shutil
    import time
    folder = folder or tempfile.gettempdir()
    now = time.time() if now is None else now
    old = SWEEP_OLD_HOURS * 3600.0
    gone = 0
    for path in glob.glob(os.path.join(folder, "stl2curves-*-*.pkl")):
        head = os.path.basename(path).split("-")[1]
        try:
            if head.isdigit() and not _alive(int(head)):
                os.remove(path)
                gone += 1
        except OSError:
            pass            # (being read or removed by its owner this moment: left)
    for path in glob.glob(os.path.join(folder, SHARE_PREFIX + "*.pkl")):
        try:
            if now - os.path.getmtime(path) > old:
                os.remove(path)
                gone += 1
        except OSError:
            pass
    for prefix in SWEEP_DIRS:
        for path in glob.glob(os.path.join(folder, prefix + "*")):
            try:
                if os.path.isdir(path) and now - os.path.getmtime(path) > old:
                    shutil.rmtree(path, ignore_errors=True)
                    gone += 1
            except OSError:
                pass
    return gone


def share(obj):
    """Write obj where every worker can read it (once each): its key for load(). With DESIGN_READING_SHARED the file's reading goes with it."""
    # (whichever job reads it: a job that forgot to ask for the reading would measure the mesh otherwise than this process, and the answer would hang on who gave it)
    precision = sys.modules.get("mmm.precision") if READING_SHARED else None
    said = precision.reading() if precision is not None else None
    # (EFF_SHARE_SWEEP: the writer's process id in the name, so a later run can tell a killed run's file from a live one's)
    prefix = f"stl2curves-{os.getpid()}-" if SHARE_SWEEP else SHARE_PREFIX
    fd, path = tempfile.mkstemp(prefix=prefix, suffix=".pkl")
    with os.fdopen(fd, "wb") as f:
        pickle.dump((said, obj), f, protocol=pickle.HIGHEST_PROTOCOL)
    _files.append(path)
    return path


def unshare(key):
    """A shared object isn't needed any more: its file is removed now, not at stop() (a segmenter is shared for
    every seed loop of every segmentation, and on a big mesh each file is hundreds of megabytes). A file a worker
    is reading at this moment stays until stop()."""
    _loaded.pop(key, None)      # (read here too, where this process has worked beside the workers)
    _read_as.pop(key, None)
    try:
        os.remove(key)
        _files.remove(key)
    except (OSError, ValueError):
        pass


def load(key):
    """In a worker: the object shared under this key (read once, then kept), and the file's reading as it was when it was shared put in place."""
    if key not in _loaded:
        while len(_loaded) >= 3:    # (the mesh and what the current pass needs)
            old = next(iter(_loaded))
            del _loaded[old]
            _read_as.pop(old, None)
        with open(key, "rb") as f:
            _read_as[key], _loaded[key] = pickle.load(f)
    else:
        _loaded[key] = _loaded.pop(key)     # (most recently used last)
    said = _read_as.get(key)
    if said is not None and _a_worker:      # (this process reads shares too, where it works beside the workers: it has the reading)
        from mmm import precision
        precision.read_as(said)
    return _loaded[key]


def at(stage):
    """In a worker, at the start of a job of the steps that keep much from job to job ("front": regions, neighbour lists, fits; "segmentation": the segmenter's arrays): what the
    other stage's jobs kept is let go of. Each of these steps kept its own to the end, and all together they came to twice what _workers_for reckons for a worker."""
    if _stage[0] == stage:
        return
    if _stage[0] is not None:
        memo.clear()
        _loaded.clear()
        _read_as.clear()
        turns = sys.modules.get(f"{__package__}.seedturns")
        if turns is not None:
            turns._mine.clear()
    _stage[0] = stage


def numbers():
    """A fingerprint of this process's linear algebra: the bits a few small fits' worth of sums, solves and
    decompositions come to. Two processes on the same OpenBLAS kernel give the same one (the thread count doesn't
    change sums this small); a worker on another kernel than the process that started it (numpy loaded there before
    stl2curves could pin it, see mms2c/__init__.py) doesn't, and its answers differ in the last digits."""
    import hashlib

    import numpy as np
    rng = np.random.default_rng(7)
    A = rng.standard_normal((400, 6))
    b = rng.standard_normal(400)
    M = product(A.T, A)
    parts = [M, A @ b[:6], b @ b, np.linalg.svd(A, full_matrices=False)[1], np.linalg.lstsq(A, b, rcond=None)[0],
             np.linalg.eigh(M)[0], np.linalg.solve(M, b[:6]), np.linalg.norm(A, axis=1)]
    return hashlib.md5(b"".join(np.ascontiguousarray(x, dtype=float).tobytes() for x in parts)).hexdigest()


def same_numbers(pool):
    """Whether this pool's workers compute the same bits as this process (asked of one worker, once a pool): only
    then may an answer worked out there stand for the one worked out here."""
    same = getattr(pool, "_same_numbers", None)
    if same is None:
        try:
            job = pool.submit(numbers)
            same = bool(faults.clean(job) and job.result() == numbers())
        except Exception as fault:
            faults.caught(fault)
            same = False
        pool._same_numbers = same
        if SAY_REFUSED and not same:
            # (until now nothing said so, and a large part took 396 s where it takes 195: measured when a script had loaded numpy before the engine)
            faults.event("the worker processes round the last digit otherwise than this process, so they weren't used and much was done on one core, which takes longer")
            if sys.stderr is not None:       # (None in an app without a console)
                sys.stderr.write("stl2curves: the worker processes round the last digit otherwise than this process, so they aren't used and much is done on one core, "
                                 "which takes longer. A numpy loaded before stl2curves does that.\n")
    return same
