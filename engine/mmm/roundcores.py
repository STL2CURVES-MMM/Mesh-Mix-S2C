"""EFF_ROUND_CORES: a building round's work on the cores there are (standing on, off by default in the code; "1" for all that keeps the file the very same one; with
DESIGN_READ_SPLIT=1 beside it, or as "all", the readback too, which can change it; or some of the names in ALL with commas between, for measuring).

The rounds of cad.build_cad_shell build the whole shell again up to nine times over, and nearly all of it ran in one process: on a part of 1,185
faces 1.15 cores were busy on a computer with 32 threads. Most of that work is about one face or one border alone, so the worker processes
the engine already has (workers.py) can do it. What is handed out:

  borders    the edges of each border (CADAssembler.chain_edges_or_fail). The worker gets the surfaces, the corners and the borders, builds the border as this
             process would, and sends back the few numbers its edges come from: which corners a line joins, a circle's centre, a B-spline's poles.
             This process puts the edges together from them, border after border in the old order, because each border also raises the
             tolerance of its two corners. The same edges, to the last bit: a border's work asks those tolerances only where OpenCascade refuses a
             curve that ends too far from its corner. One refused so in a worker, whose corners stand as they were before the first border, is made here
             at its turn if a border before it has loosened its corners.
  checks     each face's validity, and whether it has blown up.
  readback   whether a face comes back broken from a saved file. The faces are written to files of READ_FACES faces in place of one file of them all,
             and each states the uncertainty that one file would. The only part of this that can change a file: a face whose edges stand off it
             by just what their tolerance allows can read back sound or broken by who else is in the file (broken_when_saved).
  strays     whether any edge's curve on a face strays from the edge: only faces where one does are looked at again here, and mended.
  triangles  each face's triangles with their (u, v), for the measuring against the mesh.
  pcurves    the curves of swept faces' edges (EFF_PCURVE_POOL) whose edge is a line or a circle: OpenCascade makes their directions unit length again
             as it reads them, which moves the last digit, and the pool refused them. The edge goes as the points the drawing asks it for. Nobody
             waits for the curves: this process builds the faces meanwhile, and asks for a curve when it comes to it.
  climbs     the way up from a high point of a freeform face to its worst spot (worstspot.up, DESIGN_NEAR_CLIMB), cut by starting points, for one face can hold
             a fifth of them. Each worker makes the mesh's search tree once.
  corners    how far each corner of a face up for a second look, and each point under its triangles, stands from the faces there (EFF_LOOK_CORES, a switch of its own, 2026-12-30): one OpenCascade
             question a point, 1 to 60 ms each, and none asks for another's answer.
  looks      no work for a worker, but work saved on the one core: two edges leaving a corner to either side of a line through it can't cross
             (apart), and the points drawn on the faces are sorted by face once, not looked through once for each face (by_owner).

**The answer doesn't depend on the number of processes.** Each job is a function of what it is sent, and what it is sent, and how the work is
cut, depends on the part alone. This process does the same jobs when there are no workers: a border on a bench of its own (_bench_here), and
where a face read back from bytes could answer otherwise than the face itself (checks, strays), the same question about the same bytes. While it waits it takes jobs itself, from the end of the list.

**It never waits without limit.** A worker can be held by one job for as long as OpenCascade likes, one of these or one given up elsewhere
(workers.abandoned). Once this process has done its own share and nothing at all has come back for LATE_SECONDS, what is late is done here, and
nothing more is sent until the workers answer again (_give_up). Triangles that a worker finished, but not within the time the mesher's guard gives
one face, are made again here too: only here is the guard, which stops such a face (a made thread flank: 7,199 triangles and a word to the user; a
worker went on to 3.5 million and said nothing)."""
import io
import os
import pickle
import time
from types import SimpleNamespace

import numpy as np

from . import faults, keptcheck

ALL = ("borders", "checks", "readback", "strays", "triangles", "pcurves", "climbs", "looks")
_SET = os.environ.get("EFF_ROUND_CORES", "0")
_READ_SPLIT = os.environ.get("DESIGN_READ_SPLIT", "0") == "1"    # with EFF_ROUND_CORES=1: the readback too, a switch of its own because it can change a file
WHAT = frozenset(ALL if _SET == "all" else (w for w in ALL if w != "readback" or _READ_SPLIT) if _SET == "1" else (w for w in _SET.split(",") if w in ALL))
BORDERS_JOB = 16        # borders in a job, at most: some take 1 ms, some 2 s
JOBS_A_WORKER = 6       # jobs of borders for each worker, about: fewer leave the others waiting for the last, more are sent for nothing
BORDERS_LEAST = 24      # borders: with fewer to make they are worked out here (the surfaces have to be sent)
READ_FACES = 32         # faces in one saved file: a file costs some 2 ms however few are in it
STRAY_FACES = 16        # faces in a job of the look for stray curves
TESS_FACES = 8          # faces in a job of triangles
CLIMB_JOB = 100         # starting points in a job of climbs, at least: some 0.1 s
CORNERS_JOB = 20        # corners or points in a job of the second look, at least: 1 to 60 ms each
CORNERS_JOBS = 4        # jobs of corners for each worker, at most: each carries the faces
CLIMB_JOBS = 2          # jobs of climbs for each worker, at most: each carries the mesh and its faces
SAMPLE_LEVELS = 5       # times SweptSurface._pcurve_fine takes a finer row of points, at most (40 to 625): on a part of 437 faces the lines and circles needed 1 or all 5
LATE_SECONDS = 20.0     # s: nothing at all has come back from the workers for so long, this process's own share done: what is late is done here (as
                        # cad.TESS_POOL_SECONDS and meshguard's limit for one face). It decides the seconds only, never the answer
WARM_WAIT = 0.2         # s: how long a worker that has loaded the package holds on to its warm-up job
_count = {}             # what was done where, for tests and measurements


def on(what):
    return what in WHAT


def digest(key):
    """A short name for a key of numbers, bytes and tuples: the same in every process."""
    import hashlib

    h = hashlib.blake2b(digest_size=20)

    def feed(x):
        if isinstance(x, tuple):
            h.update(b"(%d" % len(x))
            for y in x:
                feed(y)
        elif isinstance(x, bytes):
            h.update(b"b%d:" % len(x))
            h.update(x)
        else:
            h.update((repr(float(x)) if isinstance(x, (float, np.floating)) else repr(x)).encode() + b";")

    feed(key)
    return h.digest()


def count(what, n=1):
    _count[what] = _count.get(what, 0) + n


_warming = []           # [the pool, its warm-up jobs, the job that says what its workers' numbers come to (workers.numbers)] once warm() was called
_probe = []             # [the pool, a job that ends at once], sent when jobs were given up: until it is done, every worker is held


def _warm_job():
    """In a worker: this package loaded, which takes a new worker 2 to 4 s. The wait lets the other workers come for a job of their own."""
    from . import cad, stepio       # noqa: F401
    time.sleep(WARM_WAIT)
    return os.getpid()


def warm():
    """As a shell's building begins: every worker is told to load what the jobs need, and nobody waits for it."""
    from mms2c import workers

    p = workers.get(wait=False) if WHAT else None
    if p is None or (_warming and _warming[0] is p):
        return
    try:
        _warming[:] = [p, [p.submit(_warm_job) for _ in range(len(p._processes))], p.submit(workers.numbers)]
    except Exception as fault:
        faults.caught(fault)
        workers.broken()


def pool():
    """The worker processes, if they are up, have loaded what a job needs, and compute the same bits as this one; else None. (Which it is changes the
    seconds only. A job sent to a worker still loading held up a part of 140 triangles for longer than its whole building takes.)"""
    from mms2c import workers

    warm()
    p = workers.get(wait=False)
    if p is None or not _warming or _warming[0] is not p or not all(j.done() for j in (*_warming[1], _warming[2])) or not _answers(p):
        return None
    if getattr(p, "_same_numbers", None) is None:       # (workers.same_numbers would wait for a worker to say it, however long all are held)
        p._same_numbers = faults.clean(_warming[2]) and _warming[2].result() == workers.numbers()
    return p if p._same_numbers and all(faults.clean(j) for j in _warming[1]) else None


def _answers(p):
    """Whether a worker of this pool is free to answer, as far as is known: False from the time jobs were given up until one does."""
    return not _probe or _probe[0] is not p or _probe[1].done()


def _give_up(p):
    """Nothing has come back for LATE_SECONDS: the workers are asked for a sign of life, which is waited for but a moment."""
    from concurrent.futures import wait

    from mms2c import workers

    count("times the workers were given up")
    try:
        _probe[:] = [p, p.submit(os.getpid)]
        wait(_probe[1:], timeout=WARM_WAIT)
    except Exception as fault:
        faults.caught(fault)
        workers.broken()


def _back(job):
    """Waits for this one job, at most LATE_SECONDS, and not at all while every worker is held. False: it is to be done here instead."""
    from concurrent.futures import wait

    from mms2c import workers

    if job.done():
        return True
    p = workers.get(wait=False)
    if p is None or not _answers(p):
        return False
    if wait([job], timeout=LATE_SECONDS)[0]:
        return True
    _give_up(p)
    workers.abandoned()
    return False


def hand_out(fn, jobs, p):
    """[fn(*job)] in the jobs' order. The workers begin at the front of the list; this process takes from its end whatever no worker has begun.
    A job a worker failed at is done again here, where its fault is raised and seen, and so is one that is late (LATE_SECONDS)."""
    from concurrent.futures import FIRST_COMPLETED, wait

    from mms2c import workers

    out = [None] * len(jobs)
    sent = {}
    if p is not None and len(jobs) > 1:
        try:
            for i, job in enumerate(jobs):
                sent[i] = p.submit(fn, *job)
        except Exception as fault:      # (the workers broke down: what they haven't got is done here)
            faults.caught(fault)
            workers.broken()
    for i in range(len(jobs) - 1, -1, -1):
        if i not in sent or sent[i].cancel():
            sent.pop(i, None)
            out[i] = fn(*jobs[i])
            count("jobs here")
    late = set(sent.values())
    while late:
        began = time.perf_counter()
        done, late = wait(late, timeout=LATE_SECONDS, return_when=FIRST_COMPLETED)
        _count["longest wait, s"] = max(_count.get("longest wait, s", 0.0), time.perf_counter() - began)
        if not done:
            _give_up(p)
            break
    for i, job in sent.items():
        if job in late and (job.cancel() or not job.done()):        # (one that came back meanwhile is taken)
            out[i] = fn(*jobs[i])
            count("jobs late, done here")
        elif faults.clean(job):
            out[i] = job.result()
            count("jobs in the workers")
        else:
            out[i] = fn(*jobs[i])
            count("jobs done again here")
    if any(not job.done() for job in late):
        workers.abandoned()         # (a worker still at it is restarted after this part)
    return out


# ---------------------------------------------------------------- faces as bytes
def _bundle(faces):
    """Faces as OpenCascade's binary form of one compound, which keeps what they share."""
    from OCP.BinTools import BinTools, BinTools_FormatVersion
    from OCP.BRep import BRep_Builder
    from OCP.TopoDS import TopoDS_Compound

    B, comp = BRep_Builder(), TopoDS_Compound()
    B.MakeCompound(comp)
    for f in faces:
        B.Add(comp, f)
    s = io.BytesIO()
    BinTools.Write_s(comp, s, False, False, BinTools_FormatVersion.BinTools_FormatVersion_CURRENT)
    return s.getvalue()


def _faces_in(shape):
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    out, ex = [], TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        out.append(TopoDS.Face(ex.Current()))
        ex.Next()
    return out


def _unbundle(data):
    from OCP.BinTools import BinTools
    from OCP.TopoDS import TopoDS_Shape

    s = TopoDS_Shape()
    BinTools.Read_s(s, io.BytesIO(data))
    return _faces_in(s)


# ---------------------------------------------------------------- validity, and the file read back
class _Some:
    """A few faces, held the way the check of the saved file (cad._broken_when_saved) asks an assembler for them."""
    face_keys = None

    def __init__(self, faces):
        self.region_faces = dict(enumerate(faces))


def _checks_job(data, n):
    """For each face: whether it is valid and hasn't blown up, and how far its edges' curves on it stand off the edges (readback.written_gap)."""
    from OCP.BRepCheck import BRepCheck_Analyzer

    from . import readback
    from .fidelity import face_blown_up

    faces = _unbundle(data)
    if len(faces) != n:
        return [(False, 0.0)] * n
    return [(bool(BRepCheck_Analyzer(f).IsValid() and not face_blown_up(f)), readback.written_gap([f]) if readback.ON else 0.0) for f in faces]


def _saved_job(data, n, unit, gap):
    """The places of the faces broken once saved, in a file that states ``gap`` as it would for the whole part."""
    from . import cad, readback, stepio

    faces = _unbundle(data)
    if len(faces) != n:
        return frozenset()
    was, own = stepio._model_unit, readback.written_gap
    stepio.set_model_unit(unit)
    readback.written_gap = lambda shapes: gap
    try:
        return frozenset(cad._broken_when_saved(_Some(faces)))
    finally:
        stepio.set_model_unit(was)
        readback.written_gap = own


def _check(asm, keys):
    """{face key: _checks_job's answer} for these faces, those not asked about before in the workers."""
    from . import cad

    known = cad._cache.setdefault("checked", {})
    ask = [r for r in sorted(asm.region_faces) if keys[r] not in known]
    groups = [ask[i:i + READ_FACES] for i in range(0, len(ask), READ_FACES)]
    jobs = [(_bundle([asm.region_faces[r] for r in g]), len(g)) for g in groups]
    for g, got in zip(groups, hand_out(_checks_job, jobs, pool() if jobs else None)):
        known.update(zip((keys[r] for r in g), got))
    return known


def checks_ahead(asm, key=None):
    """Before the rounds' loop over the faces' validity: the faces found sound are marked so (cad._cache["sound"]), and the loop passes them by.
    The others it asks and mends as before. Returns the faces' keys. ``key``: how a face's key is told where not by its bytes (roundfaces.RoundFaces.key)."""
    from . import cad

    keys = {r: cad._face_key(f) if key is None else key(asm, r, f) for r, f in asm.region_faces.items()}
    known = _check(asm, keys)
    cad._cache["sound"].update(k for k in keys.values() if known[k][0])
    return keys


def broken_when_saved(asm):
    """cad._broken_when_saved, the faces in files of READ_FACES each. A file states one uncertainty, the largest distance of any edge from its curve on a
    face (DESIGN_TRUE_UNCERTAINTY), and a reader draws anew what stands off by more: so each file states what the file of all faces would. On
    5,751 faces of five builds of two parts the verdicts were those of the one file but for one face: a freeform one whose edges stand 0.475 off it
    under a tolerance of 0.48, which reads back sound or broken by who else is in the file (sound among 48, broken among 40, and broken alone).
    A file that can't be lined up with its faces says nothing about those alone, where the one file of all of them then said nothing about any.
    With DESIGN_ROUND_FACES a face read back in an earlier round isn't asked about again (cad._cache["saved"], by the face's key), and the files
    hold the others alone."""
    from . import cad, stepio

    saved, keys = cad._cache.setdefault("saved in files", {}), cad._round_keys(asm)
    known = _check(asm, keys)
    gap = max((known[keys[r]][1] for r in asm.region_faces), default=0.0)
    held = cad._cache["saved"] if cad._ROUND_FACES and cad._CHECK_KEEP else {}
    was = {r: held[keys[r]] for r in asm.region_faces if keys[r] in held}
    rs = sorted(r for r in asm.region_faces if r not in was)
    cad._cache["n"]["faces kept as read back"] += len(asm.region_faces) - len(rs)
    # (the check asks about the kept ones again in files of their own: with them among the new, these would stand in other files than without it)
    groups = [part[i:i + READ_FACES] for part in (rs, sorted(was) if keptcheck.ON else []) for i in range(0, len(part), READ_FACES)]
    names = [(gap,) + tuple(keys[r] for r in g) for g in groups]
    ask = [k for k, name in enumerate(names) if name not in saved or groups[k][0] in was]
    jobs = [(_bundle([asm.region_faces[r] for r in groups[k]]), len(groups[k]), stepio._model_unit, gap) for k in ask]
    for k, got in zip(ask, hand_out(_saved_job, jobs, pool() if jobs else None)):
        saved[names[k]] = got
    out = {g[i] for g, name in zip(groups, names) for i in saved[name]}
    if keptcheck.ON:
        for r, yes in was.items():
            keptcheck.same("faces read back", yes, r in out, f"region {r}")
    held.update((keys[r], r in out) for r in rs)
    return {r for r, yes in was.items() if yes} | {r for r in out if r not in was}


# ---------------------------------------------------------------- curves that stray from their edges
def _strays_job(data, n):
    """For each face whether no edge's curve on it strays past the edge's tolerance (as cad._redraw_strays asks), nothing mended."""
    from OCP.BRep import BRep_Tool
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    from . import cad

    faces = _unbundle(data)
    if len(faces) != n:
        return [False] * n
    points = 4 * (cad.PCURVE_CHECK_POINTS - 1) + 1 if cad._PCURVE_GATE else cad.PCURVE_CHECK_POINTS
    out = []
    for f in faces:
        ok, ex = True, TopExp_Explorer(f, TopAbs_EDGE)
        try:
            while ok and ex.More():
                e = TopoDS.Edge(ex.Current())
                ex.Next()
                if not (BRep_Tool.Degenerated_s(e) or BRep_Tool.IsClosed_s(e, f)):
                    lim = BRep_Tool.Tolerance_s(e)
                    ok = cad._pcurve_stray(e, f, points, enough=lim) <= lim
        except Exception as fault:      # (asked again here, at the face's turn)
            faults.caught(fault)
            ok = False
        out.append(ok)
    return out


def strays_ahead(shape):
    """Before cad._redraw_strays: the faces where no curve strays are marked so (cad._cache["clean"]), and it passes them by."""
    from OCP.BRep import BRep_Tool
    from OCP.Geom import Geom_Plane

    from . import cad

    clean = cad._cache["clean"]
    want = {}
    for f in _faces_in(shape):
        if not isinstance(BRep_Tool.Surface_s(f), Geom_Plane):
            key = cad._face_key(f)
            if key not in clean:
                want.setdefault(key, f)
    if len(want) < 2:
        return      # (one face alone, as the rounds settle a broken one: at its turn)
    keys = list(want)
    parts = [keys[i:i + STRAY_FACES] for i in range(0, len(keys), STRAY_FACES)]
    for part, ok in zip(parts, hand_out(_strays_job, [(_bundle([want[k] for k in part]), len(part)) for part in parts], pool())):
        clean.update(k for k, yes in zip(part, ok) if yes)


# ---------------------------------------------------------------- triangles
def _triangles_job(text, deflection, n):
    """For each face (points, triangles, the points' (u, v), what held them to the face: fidelity.same_triangles), or None where it is to be meshed in the process that asked: all of them,
    where a worker took longer than the mesher's guard, which only that process has, lets one face take."""
    from . import cad, meshguard
    from .fidelity import tessellate_faces

    comp = cad._brep_from_text(text)
    faces = [] if comp is None else _faces_in(comp)
    if len(faces) != n:
        return [None] * n
    notes = {"want_uv": True}
    clock, work = time.perf_counter(), time.process_time()
    Vm, Fm, im = tessellate_faces(faces, deflection, notes=notes, as_read=True, blown=[False] * n)
    # (the shorter of the two: a worker starved by others isn't slow, nor one whose mesher used several threads)
    if meshguard._in_worker() and min(time.perf_counter() - clock, time.process_time() - work) > meshguard.FACE_SECONDS:
        return [None] * n
    bad = set(notes.get("coarse", {})) | set(notes.get("unmeshed", [])) | notes.get("retried", set()) | notes.get("touched", set())
    UV, out, base = notes.get("uv"), [], 0
    for m in range(n):
        k = notes.get("nodes", {}).get(m)
        if k is None:
            out.append(None)
            continue
        out.append(None if m in bad or UV is None or len(UV) != len(Vm) else (Vm[base:base + k].copy(), Fm[im == m] - base, UV[base:base + k].copy(), notes.get("held", {}).get(m)))
        base += k
    return out


def triangles(faces, deflection, held=None):
    """For each face what cad._tessellated_uv keeps of it, (points, triangles, (u, v), the face meshed), or None where it is to be meshed here. None for
    all without workers: each face is meshed as a copy of its own, read from the same text either way, so it is the same. ``held``, a dict if given, receives what held
    each face's triangles to it."""
    from . import cad, meshguard, screwlook
    from .fidelity import face_blown_up

    p = pool() if len(faces) > TESS_FACES and not meshguard._learned else None
    if p is None:
        return None
    # (a blown-up face is meshed as it is, and a thread's face makes its own triangles: both here)
    own = screwlook.triangles_of(cad.make_compound(faces), deflection, 0.25)
    ok = [i for i, f in enumerate(faces) if i not in own and not face_blown_up(f)]
    parts = [ok[i:i + TESS_FACES] for i in range(0, len(ok), TESS_FACES)]
    texts = [cad._brep_text(cad.make_compound([faces[i] for i in part])) for part in parts]
    out = [None] * len(faces)
    for part, text, got in zip(parts, texts, hand_out(_triangles_job, [(t, float(deflection), len(q)) for t, q in zip(texts, parts)], p)):
        # (the surface the (u, v) belong to: the face as the worker read it)
        read = _faces_in(cad._brep_from_text(text)) if any(x is not None for x in got) else []
        for i, x, f in zip(part, got, read):
            if x is not None:
                out[i] = x[:3] + (f,)
                if held is not None and x[3] is not None:
                    held[i] = x[3]
    return out


# ---------------------------------------------------------------- the climbs to a face's worst spot
_tree = [None, None]    # (in a worker) the mesh asked about last, by its name, and its search tree


def _climbs_job(name, V, F, spacing, data, numbers, start, allow):
    """worstspot.up for some starting points, on the faces of ``data`` (numbers: what each is called)."""
    from . import worstspot
    from .fidelity import Surface

    if _tree[0] != name:
        _tree[:] = name, Surface(V, F, spacing, np.random.default_rng(1))       # (as fidelity.mesh_surface makes it)
    mesh = _tree[1]
    skins = {i: worstspot._Skin(f, worstspot.FINEST * allow) for i, f in zip(numbers, _unbundle(data), strict=True)}
    return worstspot.up(skins, *start, lambda Y: mesh.nearest(Y, exact_above=0.5 * allow), allow)


def climbs(faces, of, uv, step, here, top, on_, mesh, spacing, allow):
    """worstspot.climb's ``share``: the starts in the workers, where there are enough of them. The same answers, for each start is climbed for itself on the very
    same surface (the binary form keeps every bit)."""
    from . import worstspot

    p = pool() if on("climbs") and len(of) >= 2 * CLIMB_JOB else None
    if p is None:
        skins = {i: worstspot._Skin(f, worstspot.FINEST * allow) for i, f in faces.items()}
        return worstspot.up(skins, of, uv, step, here, top, on_, lambda Y: mesh.nearest(Y, exact_above=0.5 * allow), allow)
    V, F = np.asarray(mesh.V), np.asarray(mesh.F)
    name = digest((V.tobytes(), F.tobytes(), repr(spacing)))
    jobs = []
    for k in np.array_split(np.arange(len(of)), min(len(of) // CLIMB_JOB, CLIMB_JOBS * len(p._processes))):
        mine = np.unique(of[k]).tolist()
        jobs.append((name, V, F, spacing, _bundle([faces[i] for i in mine]), mine, tuple(x[k] for x in (of, uv, step, here, top, on_)), allow))
    got = hand_out(_climbs_job, jobs, p)
    return tuple(np.concatenate([g[i] for g in got]) for i in range(3))


# ---------------------------------------------------------------- the second look's corners
def _corners_job(data, footed, P):
    from . import cad

    return cad._corners_from(_unbundle(data), footed, P)


def _nearest_job(data, footed, own, P):
    from . import cad

    faces = _unbundle(data)
    return cad._look_nearest_max(faces, P, own, None, [cad._FootOnFace(faces[i], True) for i in footed])


def _by_points(fn, faces, *rest, P):
    """[(where they stand among P, fn(faces as bytes, *rest, these points))], or None where the points are few or nobody is there to share them with. Every n-th point goes to a job:
    the dear ones lie together, and so each job gets its part of them."""
    p = pool() if len(P) >= 2 * CORNERS_JOB else None
    if p is None:
        return None
    data = _bundle(faces)
    n = min(len(P) // CORNERS_JOB, CORNERS_JOBS * len(p._processes))
    return [(slice(k, None, n), got) for k, got in enumerate(hand_out(fn, [(data, *rest, P[k::n]) for k in range(n)], p))]


def corners(faces, footed, P):
    """(EFF_LOOK_CORES) cad._corners_from, the points in the workers: the same numbers, for the binary form of the faces keeps every bit."""
    from . import cad

    got = _by_points(_corners_job, faces, footed, P=P)
    if got is None:
        return cad._corners_from(faces, footed, P)
    out = np.empty(len(P))
    for at, d in got:
        out[at] = d
    return out


def nearest_max(faces, footed, own, P):
    """(EFF_LOOK_CORES) cad._look_nearest_max where the whole figure is wanted: the largest of the jobs' own largest."""
    from . import cad

    got = _by_points(_nearest_job, faces, footed, own, P=P)
    if got is None:
        return cad._look_nearest_max(faces, P, own, None, [cad._FootOnFace(faces[i], True) for i in footed])
    return max(d for _, d in got)


# ---------------------------------------------------------------- the curves of lines and circles on swept faces
class Sampled:
    """An edge's curve as SweptSurface._pcurve_fine asks for it, by the points it asks for, taken from the edge beforehand."""

    def __init__(self, a, b, at):
        self.a, self.b, self.at = a, b, at

    def Value(self, t):
        from OCP.gp import gp_Pnt

        if t not in self.at:
            raise MorePoints(t)
        return gp_Pnt(*self.at[t])


def sampled(edge, n=40):
    """What Sampled needs of an edge: its range, and its points at the places the drawing asks for (each time its number of points is doubled,
    the points themselves and the middles between them)."""
    from OCP.BRepAdaptor import BRepAdaptor_Curve

    c = BRepAdaptor_Curve(edge)
    a, b, at, m = c.FirstParameter(), c.LastParameter(), {float(c.FirstParameter()): None}, n
    for _ in range(SAMPLE_LEVELS):
        ts = np.linspace(a, b, m)
        for t in (*ts, *((ts[1:] + ts[:-1]) / 2)):
            at.setdefault(float(t))
        m = 2 * (m - 1) + 1
    return a, b, {t: c.Value(t).Coord() for t in at}


def by_points(swept):
    """Whether this surface draws an edge's curve from nothing but points of the edge."""
    from . import sweep

    return sweep.SWEPT_PCURVE and type(swept).pcurve is sweep.SweptSurface.pcurve and type(swept)._pcurve_fine is sweep.SweptSurface._pcurve_fine


class MorePoints(Exception):
    """The drawing went on to more points than were sent: the curve is drawn in the process that asked."""


def drawn_from(swept, sample):
    """swept.pcurve for an edge given by its points (sampled)."""
    a, b, at = sample
    return swept._pcurve_fine(Sampled(a, b, at), a, b, 40)


def draw_ahead(fn, swept, mine, state, surf, edges, p):
    """Sends out the curves of these edges on one swept surface, one to a job. False when the workers broke down."""
    from mms2c import workers
    from . import cad

    pending = cad._cache.setdefault("drawing", {})
    try:
        for (key, _), data in zip(mine, edges):
            pending[key] = swept, p.submit(fn, type(swept), state, surf, [data])
    except Exception as fault:      # (what they haven't got is drawn at its face's turn)
        faults.caught(fault)
        workers.broken()
        return False
    return True


def drawn_ahead(key, swept):
    """(surface, curve) as cad._cache["pcurve"] holds it, from the worker it was sent to. None where it wasn't sent, no worker has begun it, or it came
    back undrawn: it is then drawn here."""
    from . import cad

    who, job = cad._cache.get("drawing", {}).pop(key, (None, None))
    # (a key names the surface by its place in memory, which another can have taken since)
    if who is not swept or job.cancel() or not _back(job) or not faults.clean(job):
        return None
    got = job.result()[0]
    if got is None:
        count("swept curves sent for nothing")
        return None
    count("swept curves from the workers")
    return swept, None if got[0] is None else cad._curve2d_of(got[0])


# ---------------------------------------------------------------- work saved
def apart(A, B):
    """Whether the points A lie all on one side of a line through the corner (the origin of the plane they are in) and the points B all on the other: the
    two lines of points then can't cross, and there is nothing to work out. The line asked is the one between the directions of their far ends."""
    s = A[-1] / max(np.hypot(*A[-1]), 1e-300) - B[-1] / max(np.hypot(*B[-1]), 1e-300)
    n = max(np.hypot(*s), 1e-300)
    # (by more than the rounding of the products)
    return bool((A @ s > 1e-9 * n * np.hypot(A[:, 0], A[:, 1])).all() and (B @ s < -1e-9 * n * np.hypot(B[:, 0], B[:, 1])).all())


def by_owner(owner, ok):
    """A function giving, for an owner, the places where owner is that and ok holds, in order."""
    k = np.nonzero(ok)[0]
    k = k[np.argsort(owner[k], kind="stable")]
    so = owner[k]
    return lambda o: k[np.searchsorted(so, o):np.searchsorted(so, o, side="right")]


# ---------------------------------------------------------------- borders
class _Pickler(pickle.Pickler):
    """The surfaces, their OpenCascade B-splines in the binary form, which keeps every number of one. Any other OpenCascade object is refused."""

    def reducer_override(self, o):
        if type(o).__module__.startswith("OCP"):
            from OCP.Geom import Geom_BSplineSurface

            if not isinstance(o, Geom_BSplineSurface):
                raise pickle.PicklingError(f"{type(o).__name__} isn't sent to a worker")
            return _surface_from, (_surface_bytes(o),)
        return NotImplemented


def _surface_bytes(s):
    from OCP.BRep import BRep_Builder
    from OCP.TopoDS import TopoDS_Face

    from . import cad

    sent = cad._cache.setdefault("sent", {})        # (id(surface) -> (surface, its bytes): the rounds bring most back)
    got = sent.get(id(s))
    if got is None or got[0] is not s:
        face = TopoDS_Face()
        BRep_Builder().MakeFace(face, s, 1e-7)
        data = cad._binary(face)
        if cad._from_binary(data) is None:
            raise pickle.PicklingError("a surface that doesn't come through to the last bit")
        got = sent[id(s)] = (s, data)
    return got[1]


def _surface_from(data):
    from OCP.BRep import BRep_Tool
    from OCP.TopoDS import TopoDS

    from . import cad

    return BRep_Tool.Surface_s(TopoDS.Face(cad._from_binary(data)))


def _dumps(o):
    s = io.BytesIO()
    _Pickler(s, pickle.HIGHEST_PROTOCOL).dump(o)
    return s.getvalue()


def _region_copy(reg, prim):
    from .cad import Region

    r = Region(prim, np.asarray(reg.faces), reg.sense)
    r.facet, r.cut = reg.facet, reg.cut
    return r


class _NoSurface:
    """Stands for a surface that can't be sent: its borders are made in the process that asked."""
    kind = "not sent"


def _rest(asm):
    """What a border's work reads of the assembler, but for the surfaces."""
    return {"V": asm.V.copy(), "V_mesh": asm.V_mesh, "vtol": asm.vtol.copy(), "tol": asm.tol, "ext": asm.ext, "touch": asm.touch, "horn_floor": asm.horn_floor,
            "edge_limit": getattr(asm, "edge_limit", None), "fit_instead": set(asm.fit_instead), "curve_instead": set(asm.curve_instead),
            "lay_refused": set(asm.lay_refused), "axis_back": set(getattr(asm, "axis_back", ())), "decided": dict(asm.held_decided), "F": asm.rg.F,
            "loops": asm.rg.region_loops, "chains": [(c.id, c.verts, c.left, c.right, bool(c.closed)) for c in asm.rg.chains],
            "regions": [_region_copy(r, None) for r in asm.regions]}


def _context(asm, chains):
    """(the shared file's key, the surfaces that can't be sent) for this build's surfaces and borders."""
    from mms2c import workers

    prims, bad = [r.prim for r in asm.regions], set()
    for c in chains:
        for r in (c.left, c.right):
            p = prims[r] if r >= 0 else None
            if p is not None and hasattr(p, "geom") and id(p) not in bad:
                try:
                    p.geom()        # (made here, as the border's work would, and sent: some take seconds to make)
                except Exception as fault:
                    faults.caught(fault)
                    bad.add(id(p))
    try:
        data = _dumps([_NoSurface() if id(p) in bad else p for p in prims]) if not bad else None
    except Exception as fault:      # not engine work: (one that can't be sent is found below, by itself)
        data = None
    if data is None:
        seen = {}
        for p in prims:
            if id(p) not in seen and id(p) not in bad:
                seen[id(p)] = p
                try:
                    _dumps(p)
                except Exception as fault:      # not engine work: (its borders are worked out here)
                    bad.add(id(p))
        data = _dumps([_NoSurface() if id(p) in bad else p for p in prims])
    return workers.share((data, _rest(asm))), bad


def _bench(key):
    """In a worker: the assembler the borders of this build are made on, as the process that asked holds it, but recording."""
    from mms2c import workers

    workers.at("building")       # (what the segmentation's jobs kept in this worker is let go of)
    got = workers.load(key)
    if isinstance(got, tuple):
        data, rest = got
        for r, p in zip(rest["regions"], pickle.loads(data)):
            r.prim = p
        got = workers._loaded[key] = _set_up(rest)
    return got


def _set_up(rest):
    chains = [SimpleNamespace(id=i, verts=list(v), left=a, right=b, closed=closed, edges=[]) for i, v, a, b, closed in rest["chains"]]
    asm = _bench_class()(rest["V"], SimpleNamespace(F=rest["F"], chains=chains, region_loops=rest["loops"]), rest["regions"], rest["tol"])
    for k in ("V_mesh", "vtol", "ext", "touch", "horn_floor", "edge_limit", "fit_instead", "curve_instead", "lay_refused", "axis_back"):
        setattr(asm, k, rest[k])
    asm.axis_acted, asm.held_decided = {}, rest["decided"]
    asm.made, asm.by_id = [], {c.id: c for c in chains}
    return asm


def _bench_here(asm):
    """The same in this process, on the surfaces themselves."""
    rest = _rest(asm)
    for r, reg in zip(rest["regions"], asm.regions):
        r.prim = reg.prim
    return _set_up(rest)


_CLASS = []


def _bench_class():
    """CADAssembler, noting how each edge was made (made: [edge, how, the deviation its tolerance was set to])."""
    if _CLASS:
        return _CLASS[0]
    from . import cad

    class Bench(cad.CADAssembler):
        def note(self, e, how):
            if e is not None:
                self.made.append([e, how, None])
            return e

        def chain_edges_or_fail(self, chain):
            raise RuntimeError("a worker makes one border at a time")

        def _line_edge(self, i, j):
            return self.note(super()._line_edge(i, j), ("line", i, j))

        def _polyline_edges(self, verts):
            out = super()._polyline_edges(verts)
            self.lines = (out, list(verts))
            return out

        def _circle_edge(self, chain, c, n, r, exact=False):
            return self.note(super()._circle_edge(chain, c, n, r, exact=exact), ("circle", c, n, r, exact))

        def _ellipse_edge(self, chain, known):
            return self.note(super()._ellipse_edge(chain, known), ("ellipse", known))

        def _set_edge_tol(self, e, chain, dev):
            super()._set_edge_tol(e, chain, dev)
            for m in self.made:
                if m[0] is e:
                    m[2] = dev

    _CLASS.append(Bench)
    return Bench


def _spline_numbers(curve):
    """A 3D B-spline curve as its numbers, or None for any other curve."""
    from OCP.Geom import Geom_BSplineCurve

    if not isinstance(curve, Geom_BSplineCurve):
        return None
    n = curve.NbPoles()
    return ([curve.Pole(i + 1).Coord() for i in range(n)], [curve.Weight(i + 1) for i in range(n)] if curve.IsRational() else None,
            [(curve.Knot(i + 1), curve.Multiplicity(i + 1)) for i in range(curve.NbKnots())], curve.Degree(), bool(curve.IsPeriodic()))


def _spline_from(numbers):
    from OCP.collections import Array1_double, Array1_gp_Pnt, Array1_int
    from OCP.Geom import Geom_BSplineCurve
    from OCP.gp import gp_Pnt

    poles, weights, knots, degree, periodic = numbers
    P, K, M = Array1_gp_Pnt(1, len(poles)), Array1_double(1, len(knots)), Array1_int(1, len(knots))
    for i, x in enumerate(poles):
        P.SetValue(i + 1, gp_Pnt(*x))
    for i, (k, m) in enumerate(knots):
        K.SetValue(i + 1, k)
        M.SetValue(i + 1, m)
    if weights is None:
        return Geom_BSplineCurve(P, K, M, degree, periodic)
    W = Array1_double(1, len(weights))
    for i, w in enumerate(weights):
        W.SetValue(i + 1, w)
    return Geom_BSplineCurve(P, W, K, M, degree, periodic)


def _packed(asm, value):
    """What a border came to (cad._work_out_chain), its curve as numbers; None where it can't be."""
    if value[0] == "none" and len(value) > 1:       # (MM_S2C_KEPT_CHECK keeps beside it what no edge could be made of)
        inside = _packed(asm, value[1])
        return None if inside is None else ("none", inside)
    if value[0] != "curve":
        return value
    numbers = _spline_numbers(value[1])
    return None if numbers is None else ("curve", numbers)


def _unpacked(value):
    if value[0] == "none" and len(value) > 1:
        return "none", _unpacked(value[1])
    return ("curve", _spline_from(value[1])) if value[0] == "curve" else value


def _borders_job(key, moved, cids):
    """In a worker: for each border the numbers its edges come from and everything else its making changed; None where the process that asked is to make it."""
    asm = _bench(key)
    at, X, T = moved
    was = asm.V[at].copy(), asm.vtol[at].copy()
    asm.V[at], asm.vtol[at] = X, T
    try:
        return [_one_border(asm, asm.by_id[cid]) for cid in cids]
    finally:
        asm.V[at], asm.vtol[at] = was


def _one_border(asm, chain):
    from OCP.BRep import BRep_Tool
    from OCP.BRepAdaptor import BRepAdaptor_Curve

    from . import cad

    vs = list(dict.fromkeys(chain.verts))
    V0, t0 = asm.V[vs].copy(), asm.vtol[vs].copy()
    acts, readings = cad._NEAR_AXIS_ACTS[:], cad._AXIS_READINGS[:]
    cad._NEAR_AXIS_ACTS.clear()
    cad._AXIS_READINGS.clear()
    asm.held_tally, asm.held_refused = {"kept": 0, "refused": 0}, []
    asm.laid_keys, asm.axis_acted, asm.worked_out = set(), {}, {}
    asm.laid_edges = asm.edges_on_both = 0
    asm.made, asm.lines, asm.held_new = [], (None, None), []
    decided = asm.held_decided
    asm.held_decided = _Decided(decided)
    began = time.perf_counter()
    make, refused = cad.BRepBuilderAPI_MakeEdge, []

    def watched(*a):
        mk = make(*a)
        if not mk.IsDone():
            refused.append(1)
        return mk
    cad.BRepBuilderAPI_MakeEdge = watched
    chain.edges = []
    try:
        asm.build_chain_edges(chain)
        edges = []
        if chain.edges is asm.lines[0] and len(chain.edges) > 1:
            edges = ("poly", asm.lines[1])
        else:
            for e in chain.edges:
                how = next((m for m in reversed(asm.made) if m[0] is e), None)
                if how is not None:
                    edges.append(how[1] + ((how[2],) if how[1][0] == "line" else ()))
                    continue
                c = BRepAdaptor_Curve(e)
                numbers = _spline_numbers(BRep_Tool.Curve_s(e, 0.0, 1.0))
                if numbers is None:
                    return None
                edges.append(("spline", numbers, c.FirstParameter(), c.LastParameter(), BRep_Tool.Tolerance_s(e)))
        worked = {k: _packed(asm, v) for k, v in asm.worked_out.items()}
        # (a freeform surface goes by its object in these keys, which is another here: the border is worked out again when it is next asked)
        worked = {k: v for k, v in worked.items() if v is not None and k[5][0] != "other" and k[6][0] != "other"}
        return {"edges": edges, "vtol": {vi: float(asm.vtol[vi]) for vi, t in zip(vs, t0) if asm.vtol[vi] != t}, "worked": worked,
                "decided": asm.held_decided.new, "tally": asm.held_tally, "refused": asm.held_refused, "laid": asm.laid_keys, "acted": asm.axis_acted,
                "acts": cad._NEAR_AXIS_ACTS[:], "readings": cad._AXIS_READINGS[:], "laid_edges": asm.laid_edges, "on_both": asm.edges_on_both,
                "took": time.perf_counter() - began, "turned_down": bool(refused), "from": [float(t) for t in t0]}
    except Exception as fault:      # (made again by the process that asked, where it fails its faces as before)
        faults.caught(fault)
        return None
    finally:
        cad.BRepBuilderAPI_MakeEdge = make
        asm.held_decided = decided
        cad._NEAR_AXIS_ACTS[:], cad._AXIS_READINGS[:] = acts, readings
        chain.edges = []
        asm.V[vs], asm.vtol[vs] = V0, t0
        asm._verts.clear()


class _Decided:
    """The verdicts on borders known when the build began, and those this border added. What was known is never changed: the other
    borders of the job read it too. The check of kept answers takes a verdict out to ask again (pop), and then it is gone for this border."""

    def __init__(self, known):
        self.known, self.new, self.gone = known, {}, set()

    def get(self, k, d=None):
        return self.new.get(k, d if k in self.gone else self.known.get(k, d))

    def __setitem__(self, k, v):
        self.new[k] = v

    def pop(self, k, *d):
        if k not in self.new and k not in self.gone and k in self.known:
            self.gone.add(k)
            return self.known[k]
        return self.new.pop(k, *d)

    def setdefault(self, k, v):
        return self.new.setdefault(k, v)


def _flat(asm, chain):
    """A border between planes, or of a plane with nothing beside it: made in no time where it is."""
    return asm.regions[chain.left].kind == "plane" and (chain.right < 0 or asm.regions[chain.right].kind == "plane")


def _shares(asm, want, workers_up):
    """The borders in jobs of about equal length, the longest first, so that no long one is begun last. By what each took in the build before, or, not
    made before, by its kind: with a freeform face beside it a border takes some ten times as long. Only the seconds depend on it."""
    from . import cad

    took = cad._cache.setdefault("took", {})        # (a border's end corners) -> the seconds it took when it was last made

    def takes(c):
        free = any(r >= 0 and hasattr(asm.regions[r].prim, "geom") for r in (c.left, c.right))
        return took.get((c.verts[0], c.verts[-1]), 0.02 if free else 0.002)

    want = sorted(want, key=lambda c: -takes(c))
    most = sum(takes(c) for c in want) / (JOBS_A_WORKER * max(1, workers_up))
    out, room = [], 0.0
    for c in want:
        if not out or room < takes(c) or len(out[-1]) >= BORDERS_JOB:
            out.append([])
            room = most
        out[-1].append(c)
        room -= takes(c)
    return out


def borders_ahead(asm, chains):
    """Before these borders' edges are made one by one: what each comes to (asm.ahead, by border), worked out in the workers, or here on a bench."""
    from . import cad

    # (asm.makes: with Smooth a net's borders are laid with the net. Made here too, they stood in for the net's own edges, no face met them, and the piece fell back to patches)
    want = [c for c in chains if len(c.verts) >= 2 and c.left >= 0 and asm.makes(c) and not _flat(asm, c)]
    asm.ahead = {}
    p = pool() if len(want) >= BORDERS_LEAST else None
    at = asm.__dict__.setdefault("_at_work", {})
    if p is not None:
        if "sent" not in at:
            at["sent"] = _context(asm, want) + (asm.V.copy(), asm.vtol.copy())
        key, bad, V0, t0 = at["sent"]
        k = np.nonzero((asm.V != V0).any(axis=1) | (asm.vtol != t0))[0]
        moved = k, asm.V[k].copy(), asm.vtol[k].copy()
        prims = [r.prim for r in asm.regions]
        send = [c for c in want if id(prims[c.left]) not in bad and (c.right < 0 or id(prims[c.right]) not in bad)]
        parts = _shares(asm, send, len(p._processes))
        for part, got in zip(parts, hand_out(_borders_job, [(key, moved, [c.id for c in part]) for part in parts], p)):
            for c, g in zip(part, got):
                if g is not None:
                    asm.ahead[c.id] = g
                    cad._cache["took"][c.verts[0], c.verts[-1]] = g["took"]
        count("borders worked out in the workers", len(asm.ahead))
    left = [c for c in want if c.id not in asm.ahead]
    if left or (keptcheck.ON and want):
        bench = at.get("here")
        if bench is None:
            bench = at["here"] = _bench_here(asm)
        bench.V[:], bench.vtol[:] = asm.V, asm.vtol
        for c in left:
            g = _one_border(bench, bench.by_id[c.id])
            if g is not None:
                asm.ahead[c.id] = g
        count("borders worked out here", len(left))
        if keptcheck.ON:
            for c in want:
                if c not in left:
                    mine, theirs = ({k: v for k, v in (g or {}).items() if k != "took"} for g in (_one_border(bench, bench.by_id[c.id]), asm.ahead[c.id]))
                    keptcheck.same("borders made in the workers", mine, theirs, f"{len(c.verts)} corners from {c.verts[0]} to {c.verts[-1]}")


def forget(asm):
    """The build's borders are made: the shared file goes, and this process's own copy of it."""
    from mms2c import workers

    at = asm.__dict__.pop("_at_work", None) or {}
    asm.__dict__.pop("ahead", None)
    if "sent" in at:
        workers.unshare(at["sent"][0])
        workers._loaded.pop(at["sent"][0], None)


def put(asm, chain):
    """This border's edges, put together from what was worked out. False where there is nothing for it, or an edge can't be made of it: it is
    then made as always."""
    got = asm.ahead.pop(chain.id, None)
    if got is None:
        return False
    if got["turned_down"] and any(asm.vtol[vi] != t for vi, t in zip(dict.fromkeys(chain.verts), got["from"])):
        count("borders made again here, a corner loosened since")
        return False
    return _put(asm, chain, got)


def _put(asm, chain, got):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge

    from . import cad

    def raised():
        for vi, t in got["vtol"].items():
            if t > asm.vtol[vi]:
                asm.vtol[vi] = t
            asm.B.UpdateVertex(asm.vertex(vi), max(cad.MIN_TOL, 1.5 * asm.vtol[vi] + 1e-9))

    if got["edges"] and got["edges"][0] == "poly":
        edges = asm._polyline_edges(got["edges"][1])
    else:
        edges = []
        for how in got["edges"]:
            if how[0] == "line":
                e = asm._line_edge(how[1], how[2])
                if how[3] is not None:
                    asm._set_edge_tol(e, chain, how[3])
            elif how[0] == "circle":
                e = asm._circle_edge(chain, *how[1:4], exact=how[4])
            elif how[0] == "ellipse":
                e = asm._ellipse_edge(chain, how[1])
            else:
                raised()
                curve = _spline_from(how[1])
                mk = BRepBuilderAPI_MakeEdge(curve, asm.vertex(chain.verts[0]), asm.vertex(chain.verts[-1]), how[2], how[3])
                e = mk.Edge() if mk.IsDone() else None
                if e is not None:
                    asm.B.UpdateEdge(e, how[4])
            if e is None:
                count("borders made again here")
                return False
            edges.append(e)
    raised()
    chain.edges = edges
    fresh = [k for k in got["worked"] if k not in asm.worked_out]
    for k in fresh:
        asm.worked_out[k] = _unpacked(got["worked"][k])
    if fresh or not got["worked"]:
        # (said once for each border, as when a later round finds it already worked out)
        cad._NEAR_AXIS_ACTS.extend(got["acts"])
        cad._AXIS_READINGS.extend(got["readings"])
        asm.__dict__.setdefault("axis_acted", {}).update(got["acted"])
    asm.held_decided.update(got["decided"])
    for k, n in got["tally"].items():
        asm.held_tally[k] += n
    asm.held_refused.extend(got["refused"])
    asm.laid_keys |= got["laid"]
    if got["laid_edges"]:
        asm.laid_edges = getattr(asm, "laid_edges", 0) + got["laid_edges"]
    if got["on_both"]:
        asm.edges_on_both = getattr(asm, "edges_on_both", 0) + got["on_both"]
    count("borders put together")
    return True
