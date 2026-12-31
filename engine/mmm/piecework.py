# Part of Mesh Mix-S2C, AGPL-3.0. New file 2026-12-30 (review w17, segmenting; every switch below stands on).
"""Pieces of the segmentation worked out side by side: the steps between and after the seed loops, which ran on one core.

Joining neighbours, judging, freeform cells and the claim of our own surfaces are each some hundreds or thousands of small questions, and a question reads only
the mesh, the limits and the one or two regions it is about. So they can be asked ahead, all of a pass at once, in the worker processes (workers.py) and in this
one; the pass then takes the answers one by one in the order it always took them, and skips those it would not have asked. Nothing is decided in here.

    ahead = run(seg, "union", questions, regs, extra)      the answers of all of them, as far as sharing pays
    ahead.take(k)                                          question k's answer; worked out here and now if nobody has yet

WHAT TRAVELS. Plain numbers only: an array comes out of a worker with the bits it had, an OpenCascade shape does not. The segmenter's large arrays go once for each
segmenter, in a file every worker reads (workers.share), and its small values with each pass. A region whose surface holds anything else than numbers (a freeform
surface of ours, with OpenCascade's in it) stays here, and so do the questions about it. A surface that comes back is named where it is one of the regions' own
("the surface of region 7"), so that the caller gets the very object it holds: later code asks for that object, and two regions may share it.

THE SAME ANSWER ON ANY NUMBER OF PROCESSES. A question asked in a worker, here beside the workers, or here because there are none, is worked by the same function
on the same numbers. One thing had to be cut for that: which flat strips are chords is remembered by the surface rounded to six digits (cad._chord_strip), so an
answer could depend on what had been asked before it. Each question here starts with that memory empty and leaves none behind (_alone).

NOBODY WAITS FOR NOTHING. The heaviest questions go out first, and this process works from the other end of the list, so two workers are three pairs of hands. When
all that is left is under way it waits for it, unless the workers are still loading: then it works on that too and takes whichever is done first. So a pass takes
hardly longer than on one core at the worst.

A SMALL PASS STAYS HERE. The turning point (LEAST) is reckoned from how many questions there are and the triangles they are about, which the caller has in hand.

With MM_S2C_KEPT_CHECK every answer from a worker is worked out here as well and compared (keptcheck.py). EFF_SHARE_LOG=1 prints each pass's seconds."""
import collections
import contextlib
import copy
import os
import time
import weakref
from concurrent import futures

import numpy as np

from . import faults, keptcheck
from .fitting import Cone, Cylinder, Plane, Sphere, Torus
from .report import NULL


# (each read by its own name: a saved segmentation's key holds the switches its code names, stagekey.py)
JOINS = os.environ.get("EFF_SHARE_JOINS", "0") == "1"      # neighbours tried as one surface (cad._pool_pieces)
JUDGE = os.environ.get("EFF_SHARE_JUDGE", "0") == "1"      # does a surface hold its corners (stated.judge)
CELLS = os.environ.get("EFF_SHARE_CELLS", "0") == "1"      # freeform cells fitted (cad.fit_freeform_cells)
CLAIM = os.environ.get("EFF_SHARE_CLAIM", "0") == "1"      # our own surfaces solved on their corners (cad._claim_locked, _pool_locked)
LOOSE = os.environ.get("EFF_SHARE_LOOSE", "0") == "1"      # crossing corners measured (cad._loose_measured)
TURNED = os.environ.get("EFF_SHARE_TURNED", "0") == "1"    # candidates read as turned faces (cad._turned_ahead)
LOG = os.environ.get("EFF_SHARE_LOG", "0") == "1"          # print what each pass came to

BIG_BYTES = 1 << 16     # an array of the segmenter from this size on travels once for each segmenter, a smaller one with every pass
LOADING = 3.0       # s: a worker's first question of this kind waits while it loads the engine's modules (2 to 3 s measured)
CHUNKS = 6              # lots handed out for each worker: enough that they end together, few enough that handing out costs nothing
# A question costs about as much whatever its size (a fit looks at 500 corners at most, and is tried several times), and a little more for each triangle: so it weighs
# its triangles and this many more.
EACH = 300
LEAST = 8 * EACH        # what a pass weighs from which it is shared out: eight small questions, some 50 to 100 ms, against 5 to 10 ms for handing them out
# (measurements: review w17, segmenting)

# What a worker's copy of the segmenter goes without: what the passes change as they go, or hold for others.
LEFT_OUT = frozenset(("report", "regions", "label", "tier1", "_stamp", "_open_too", "_strip_memo", "_corner_memo", "_reads", "_near_read", "_spec", "_seeds_key",
                      "_pool_failed", "pool_stats", "_stated_opened", "ask_first", "claim_dry", "_axes", "_axes_n"))
# What the segmenter worked out from the mesh alone and keeps: not sent, a worker that needs it works it out once and keeps it too (_away).
CACHES = ("_cen_all", "_cen_of", "_sf_order", "_vertex_degree", "_corner_uses", "_strip_scratch")
SURFACES = (Plane, Cylinder, Cone, Sphere, Torus)
_SCALARS = (float, int, bool, str, bytes, type(None), np.generic)


class LeftOut(LookupError):
    """A question asked for something the worker's copy of the segmenter goes without: it is worked out in the main process instead."""


# --- what travels -----------------------------------------------------------

def _plain(x, depth=0):
    """Whether x is numbers and words only, however nested."""
    if isinstance(x, _SCALARS):
        return True
    if isinstance(x, np.ndarray):
        return x.dtype != object
    if depth > 4:
        return False
    if isinstance(x, (tuple, list, set, frozenset)):
        return len(x) < 4096 and all(_plain(y, depth + 1) for y in x)
    if isinstance(x, dict):
        return len(x) < 4096 and all(_plain(k, depth + 1) and _plain(v, depth + 1) for k, v in x.items())
    return type(x).__module__.endswith(".precision") and all(_plain(v, depth + 1) for v in getattr(x, "__dict__", {None: x}).values())


def travels(prim):
    """Whether this surface is one of the simple kinds and holds numbers only."""
    return isinstance(prim, SURFACES) and all(_plain(v) for v in prim.__dict__.values())


class _Own:
    """In an answer: the surface of region i, or what that surface holds under this name."""
    __slots__ = ("i", "name")

    def __init__(self, i, name=None):
        self.i, self.name = i, name


class _New:
    """In an answer: a surface made by the question."""
    __slots__ = ("cls", "held")

    def __init__(self, cls, held):
        self.cls, self.held = cls, held


def _pack(x, own):
    if isinstance(x, SURFACES):
        if id(x) in own:
            return own[id(x)]
        return _New(type(x), [(k, own.get(id(v), v) if not isinstance(v, _SCALARS) else v) for k, v in x.__dict__.items()])
    if type(x) in (tuple, list):
        return type(x)(_pack(y, own) for y in x)
    if getattr(getattr(x, "prim", None), "_geom", None) is not None:
        # (a freeform cell whose distances were asked has made its OpenCascade surface: it stays here, and is made again from the same numbers when asked for)
        x = copy.copy(x)
        x.prim = copy.copy(x.prim)
        x.prim._geom = None
    return x


def _unpack(x, regs):
    if isinstance(x, _Own):
        p = regs[x.i].prim
        return p if x.name is None else p.__dict__[x.name]
    if isinstance(x, _New):
        p = x.cls.__new__(x.cls)
        for k, v in x.held:
            p.__dict__[k] = _unpack(v, regs) if isinstance(v, _Own) else v
        return p
    if type(x) in (tuple, list):
        return type(x)(_unpack(y, regs) for y in x)
    return x


def _owned(regs):
    """{id of a surface, or of an array or list it holds: where the main process finds the same one}."""
    own = {}
    for i, r in regs.items():
        for k, v in r.prim.__dict__.items():
            if not isinstance(v, _SCALARS):
                own.setdefault(id(v), _Own(i, k))
        own.setdefault(id(r.prim), _Own(i))
    return own


_big = weakref.WeakKeyDictionary()      # segmenter -> [the share file's key, {name: the array in it}, its finalizer]


def _share(seg, regs, extra):
    """(the key of the segmenter's large arrays, the key of this pass's small values, regions and extras)."""
    from mms2c import workers
    held = {k: v for k, v in seg.__dict__.items() if k not in LEFT_OUT and k not in CACHES}
    kept = _big.get(seg)
    if kept is None:
        big = {k: v for k, v in held.items() if isinstance(v, np.ndarray) and v.nbytes >= BIG_BYTES or k == "topo"}
        key = workers.share(big)
        kept = _big[seg] = [key, big, weakref.finalize(seg, workers.unshare, key)]
    small, left = {}, set(LEFT_OUT)
    for k, v in held.items():
        if kept[1].get(k) is v and v is not None:
            continue            # (the very array the file holds. The ones the passes write into are in LEFT_OUT)
        if _plain(v):
            small[k] = v
        else:
            left.add(k)
    return kept[0], workers.share((small, frozenset(left), regs, extra))


def _read(answer):
    """An answer as the check compares it. A turned face's comes as bytes, and the same numbers can be packed in two ways: which of them were one object is written down too, and a worker,
    which got its question through a pipe, has other ones than this process."""
    import pickle
    return pickle.loads(answer) if isinstance(answer, bytes) else answer


def forget(seg):
    """The segmenter's arrays aren't needed by the workers any more: their file goes now, not when the program ends."""
    kept = _big.pop(seg, None)
    if kept is not None:
        kept[2]()


# --- in a worker ------------------------------------------------------------

_away_class = [None]


def _away(big, small):
    """The worker's copy of the segmenter and the regions, kept for the pass."""
    from mms2c import workers
    from . import cad
    workers.at("segmentation")
    kept = workers.memo.get("piecework")
    if kept is not None and kept[0] == (big, small):
        return kept[1:]
    if _away_class[0] is None:
        class Away(cad.Segmenter):
            """A segmenter's copy that says so when it is asked for what was left out of it, rather than passing for one that never had it."""

            def __getattr__(self, name):
                if name in self.__dict__.get("_left", ()):
                    raise LeftOut(name)
                raise AttributeError(name)
        _away_class[0] = Away
    arrays = workers.load(big)
    few, left, regs, extra = workers.load(small)
    seg = _away_class[0].__new__(_away_class[0])
    was = kept[1] if kept is not None and kept[0][0] == big else None
    if was is not None:         # (what an earlier pass worked out from the mesh alone)
        for k in CACHES:
            if k in was.__dict__:
                seg.__dict__[k] = was.__dict__[k]
    seg.__dict__.update(arrays)
    seg.__dict__.update(few)
    seg.report, seg._left = NULL, left - {"report"}
    own = _owned(regs)
    workers.memo["piecework"] = ((big, small), seg, regs, extra, own)
    return seg, regs, extra, own


def _job(big, small, work, lot):
    """In a worker: this lot's questions, [(place, question)]. Returns ([(place, answer)], seconds); a question that failed or asked for what isn't here has no answer
    and is worked out in the main process, where its failure is met in its turn."""
    t0 = time.perf_counter()
    seg, regs, extra, own = _away(big, small)
    out = []
    for k, q in lot:
        try:
            with _alone(seg):
                out.append((k, _pack(WORK[work](seg, regs, extra, *q), own)))
        except LeftOut:
            continue
        except Exception as e:
            faults.caught(e)
    return out, time.perf_counter() - t0


# --- in the main process ----------------------------------------------------

@contextlib.contextmanager
def _alone(seg):
    """One question by itself: the memory of which strips are chords starts empty and ends as it was (see the module's note)."""
    was = seg.__dict__.pop("_strip_memo", None)
    try:
        yield
    finally:
        seg.__dict__.pop("_strip_memo", None)
        if was is not None:
            seg._strip_memo = was


class Ahead:
    """The answers of one pass, by place."""

    def __init__(self, seg, work, questions, regs, extra):
        self.seg, self.work, self.questions, self.regs, self.extra = seg, work, questions, regs, extra
        self.got = {}

    def _here(self, k):
        with _alone(self.seg):
            return WORK[self.work](self.seg, self.regs, self.extra, *self.questions[k])

    def take(self, k):
        if k not in self.got:
            self.got[k] = self._here(k)
        return self.got[k]


def run(seg, work, questions, regs, extra=None, about=None, weight=None):
    """The questions of one pass, each a tuple of plain values, asked ahead where that pays. regs: the regions by number, as the caller holds them. about(q): the
    numbers of the regions q is about (default: q's first entry, one number or several). weight(q): its triangles (default: of the regions it is about)."""
    ahead = Ahead(seg, work, questions, regs, extra)
    if len(questions) < 2 or os.environ.get("DESIGN_AUDIT_TRACE") or os.environ.get("DESIGN_TRACE_PTS"):
        return ahead            # (the traces print from where the work is done)
    about = about or (lambda q: q[0] if isinstance(q[0], (tuple, list)) else (q[0],))
    size = {}
    heavy = []
    for q in questions:
        for i in about(q):
            if i not in size:
                size[i] = len(regs[i].faces)
        heavy.append(EACH + (weight(q) if weight is not None else sum(size[i] for i in about(q))))
    if sum(heavy) < LEAST:
        return ahead
    from mms2c import workers
    pool = workers.get(wait=False)
    if pool is None or not workers.same_numbers(pool):
        return ahead
    t0 = time.perf_counter()
    from .cad import Region
    sent = {}
    for i in size:
        if travels(regs[i].prim):
            r = sent[i] = Region(regs[i].prim, np.asarray(regs[i].faces, dtype=np.int64), regs[i].sense, regs[i].weak)
            r.facet = regs[i].facet
    away = sorted((k for k, q in enumerate(questions) if all(i in sent for i in about(q))), key=lambda k: -heavy[k])
    if len(away) < 2:
        return ahead
    nw = max(1, len(getattr(pool, "_processes", None) or ()))
    lots, full = [[]], sum(heavy[k] for k in away) / (CHUNKS * nw)
    load = 0
    for k in away:
        lots[-1].append((k, questions[k]))
        load += heavy[k]
        if load >= full:
            lots.append([])
            load = 0
    lots = [x for x in lots if x]
    big, small = _share(seg, sent, extra)
    jobs = []
    busy = 0.0
    try:
        for x in lots:
            jobs.append(pool.submit(_job, big, small, work, x))
    except Exception as fault:
        faults.caught(fault)
        workers.broken()
    t1 = time.perf_counter()
    got, here = ahead.got, 0

    def collect(j):
        nonlocal busy
        job, jobs[j] = jobs[j], None
        try:
            if faults.clean(job):
                answers, s = job.result()
                busy += s
                for k, a in answers:
                    if k not in got:
                        got[k] = _unpack(a, regs)
                        if keptcheck.ON:
                            keptcheck.same("pieces ahead", _read(got[k]), _read(ahead._here(k)), f"{work}, question {k}")
        except Exception as fault:
            faults.caught(fault)
            from concurrent.futures.process import BrokenProcessPool
            if isinstance(fault, BrokenProcessPool):
                workers.broken()

    def look():
        """The lots that have come in are taken up; how many are still away."""
        for i, job in enumerate(jobs):
            if job is not None and job.done():
                collect(i)
        return sum(job is not None for job in jobs)

    weight_of = [sum(heavy[k] for k, _ in x) for x in lots]
    mine_s = mine_w = 0.0           # seconds worked here, and what was worked in them
    j = len(jobs) - 1
    while j >= 0:
        # (from the light end: a lot nobody has begun is taken back and worked here)
        away_now = look()
        if jobs[j] is None:
            j -= 1
            continue
        mine = jobs[j].cancel()
        if mine:
            jobs[j] = None
        elif away_now <= nw and (busy > 0.0 or mine_w and mine_s / mine_w * weight_of[j] > LOADING):
            # (all that is left is under way, and the workers are awake, or have begun something longer than their waking: they end sooner than a start from here)
            futures.wait([job for job in jobs if job is not None], return_when=futures.FIRST_COMPLETED)
            continue
        for k, _ in lots[j]:
            # (under way, or waiting in a worker's queue, or the workers are still loading: worked here too, until its answers are in)
            if not mine:
                look()
                if jobs[j] is None:
                    break
            if k in got:
                continue
            b = time.perf_counter()
            try:
                got[k] = ahead._here(k)
                here += 1
            except Exception as fault:      # (it fails again in its turn, where the caller meets it)
                faults.caught(fault)
            mine_s += time.perf_counter() - b
            mine_w += heavy[k]
        jobs[j] = None
        j -= 1
    workers.unshare(small)
    if LOG:
        print(f"EFF pieces, {work}: {len(questions)} questions, {sum(heavy) - EACH * len(heavy)} triangles, {len(lots)} lots to {nw} workers, {here} worked here; handing out "
              f"{t1 - t0:.3f} s, all {time.perf_counter() - t0:.3f} s, the workers' own {busy:.2f} s", flush=True)
    return ahead


# --- the questions ----------------------------------------------------------

def _union(seg, regs, extra, members, kinds):
    from .cad import fit_union
    fixed, own, held, exact_at = extra
    tally = collections.Counter()
    return fit_union(seg, regs, members, fixed, own, held, exact_at, kinds, tally), tally


def _cluster(seg, regs, extra, members):
    from .cad import cells_instead
    own, held, exact_at = extra
    tally = collections.Counter()
    return cells_instead(seg, regs, members, own, held, exact_at, tally), tally


def _judge(seg, regs, extra, i):
    from .stated import judge
    return judge(seg, regs[i])


class _Said:
    """Holds what a question says to the report, to be said in its turn."""

    def __init__(self):
        self.lines = []

    def __getattr__(self, name):
        return lambda *words: self.lines.append((name, words))


def _claim(seg, regs, extra, which):
    """Segmenter._claim_one for the regions `which`, which hold one surface between them: ([(new surface or None, triangles kept or None, lines for the log, how many
    were held by their inner corners)] by region, {the marks set on the surface they came with})."""
    from .cad import Region
    lim, t1_in, t1_refit, label = extra
    came = regs[which[0]].prim
    prim = copy.copy(came)
    was = {k: seg.__dict__[k] for k in ("report", "label", "_t1_held") if k in seg.__dict__}
    each = []
    try:
        if label is not None:
            seg.label = label
        for i in which:
            r = regs[i]
            reg = Region(prim, r.faces, r.sense, r.weak)
            seg.report, seg._t1_held = _Said(), 0
            keep = seg._claim_one(i, reg, lim, t1_in, t1_refit)
            each.append((None if reg.prim is prim else reg.prim, keep, seg.report.lines, seg._t1_held))
    finally:
        for k in ("report", "label", "_t1_held"):
            seg.__dict__.pop(k, None)
        seg.__dict__.update(was)
    return each, {k: v for k, v in prim.__dict__.items() if k not in came.__dict__ or came.__dict__[k] is not v}


def _loose(seg, regs, extra, i):
    return seg._loose_measured_on(regs[i])


def _cells(seg, regs, extra, faces):
    from .cad import fit_freeform_cells
    return fit_freeform_cells(seg, faces) if len(faces) else []


def _cell(seg, regs, extra, faces, n, splits):
    from .cad import _cells_from
    return _cells_from(seg, [(faces, n)], splits)


def _turned(seg, regs, extra, faces, mot, half):
    """A candidate's reading as a turned face, pickled as cad._turned_keep keeps it; None where the sweep pass wouldn't ask for it, or the answer can't travel."""
    import pickle

    from . import turned_profile
    from .sweep import turned_closed_round
    if turned_closed_round(seg.V[seg.F[faces]].mean(1), seg.V[np.unique(seg.F[faces])], seg.tol, mot) or seg._revolved_analytic(faces) is not None:
        return None
    lim, rule = extra
    turned_profile.LAST.clear()
    got = seg._turned_fit(faces, mot, lim, rule, half)
    said = dict(turned_profile.LAST)
    turned_profile.LAST.clear()
    return pickle.dumps((got, said), protocol=5) if getattr(got[0], "_geom", None) is None else None


WORK = {"turned": _turned, "union": _union, "judge": _judge, "loose": _loose, "claim": _claim, "cells": _cells, "cell": _cell, "cluster": _cluster}
