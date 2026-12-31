# Added 2026-12-30 (EFF_SEED_TURNS, standing on): a surface pass shared out in small turns, the main process working too.
"""A surface pass (features._seed_pass) shared out in small turns, with exactly the result of going through it in order.

The older way (features._seed_slice, _seed_replay) cuts a region into slices of 400 facets and hands them all out at once, each to be
tried from the region as it stood when the pass began. Three things are lost by that. A patch that reaches over ten slices is grown ten
times. A seed beside a patch found meanwhile is tried a second time, in the main process, one after another. And the main process waits
while the workers are at it: with two workers that is a third of the machine.

Here a worker is handed a few seeds at a time, and only when it is about to need them, with the region as it is by then: what the main
process has settled, and what the workers have found ahead of it. And while no answer is due, the main process tries seeds itself: at the
region's own turn if nothing of it is out, or else further ahead, as a worker would.

What makes the result the same is the older way's own rule. Each answer carries the facets its try asked about and whether each was free.
At the seed's turn the answer is taken only if every one of them stands so; else the seed is tried again, on the spot. So it doesn't matter
what was handed out when, or from which state, and the turns may be cut by the clock (TURN_S).

Trying again on the spot is work no other process shares. Where many small patches lie side by side (the loose pass) it held the main process
up for 48 of 57 seconds. So the answers in hand are gone through ahead of their turn (foretell), and the seeds whose ground has changed go
out to the workers once more, before the main process comes to them.

Regions don't affect one another. Within one, the seeds are settled in order. The fits a try needed (Region.tube_fits: a function of the
region's corners alone) come back with the answers, and go out with the next pass."""
import collections
import concurrent.futures
import itertools
import os
import time

import numpy as np

from mmm import faults, keptcheck

ON = os.environ.get("EFF_SEED_TURNS", "0") == "1"
LOG = os.environ.get("EFF_SEED_LOG", "0") == "1"        # (measurement) a line for each pass: what the main process did
TURN_S = 1.0            # s of work a turn is meant to take: long, since seeds near one another in the list ask about the same facets, and two turns out side by side spoil each other's answers (a tenth of this: 4,865 seeds tried again on a large part, not 3,164)
SHARE = 3               # a turn is at most this part of a worker's share of what is left
FIRST_FACETS = 16       # facets in a turn before a region's pace is known
MOST_FACETS = 400       # facets in a turn at most (the older slice)
AHEAD = 2               # turns handed out beyond one for each worker (or half as many as there are workers, if more), so that none waits while the main process
                        # is at a turn itself
ALONE_S = 0.05          # s a pass goes on here before the workers are asked: some passes over thousands of facets are done in 0.02 s (no axis near them)
FIRST_S = 4e-5          # s a triangle that the first sharing in an analysis costs (every worker reads the mesh and builds up its regions, while this process tries what they will
                        # try again): a pass with less than that to save, by the pace it has, stays here. On a made housing of 244,568 triangles, one region with four short
                        # passes, they took 15 s here and 23 s with six workers
HERE_S = 0.03           # s the main process works before it looks whether an answer has come
GROWN = 4               # times the pace a turn may grow by from one to the next (a stretch of facets that are all taken goes by in no time)

_mine = {}              # (in a worker) the regions built from the mesh and lists shared last


class _Turn:
    """Some seeds handed out: facets lo to hi of a region, and what came back: got, {(i, j): (the patch found or None, the facets asked about,
    whether each was free, those marked explored)}, None as long as it is out. sent: facets of it that are out once more (foretell); before: the
    region (free, explored) where the turn begins, as foretold."""

    def __init__(self, lo, hi, got=None):
        self.lo, self.hi, self.got = lo, hi, got
        self.sent, self.before = frozenset(), None


class _Work:
    """One region's pass: `front`, the next facet to settle; `next`, the next to hand out; `out`, the turns between them; `told`, how many of those
    have been gone through ahead (foretell), and `sim` the region (free, explored) as it will be after them if nothing changes."""

    def __init__(self, k, region):
        self.k, self.region, self.n = k, region, len(region.facets)
        self.front = self.next = self.told = 0
        self.out = collections.deque()
        self.found = []
        self.size = FIRST_FACETS    # facets in the next turn
        self.sim = None

    def ahead(self):
        """(free, explored) after the turns gone through ahead; a pair of its own."""
        if self.told and self.sim is not None:
            return self.sim
        self.told = 0
        self.sim = self.region.free.copy(), self.region.explored.copy()
        return self.sim

    def state(self):
        """(free, explored) as they will be where the next turn begins, as far as is known: what the answers in hand found and marked is reckoned with."""
        free, explored = (x.copy() for x in self.ahead())
        for turn in itertools.islice(self.out, self.told, None):
            for best, _, _, marks in (turn.got or {}).values():
                if best:
                    free[best[1]] = False
                for idx in marks:
                    explored[idx] = True
        return free, explored

    def paced(self, facets, seconds):
        """The next turn's size, from how long this one took."""
        self.size = int(min(max(TURN_S * facets / max(seconds, 1e-6), 1), GROWN * max(self.size, 1), MOST_FACETS))

    def end(self, up):
        """Where the next turn ends: the turns grow shorter towards the region's end, so that all are done at about the same time."""
        return min(self.n, self.next + max(1, min(self.size, int((self.n - self.next) / (SHARE * (up + 1))))))


def _tries(F, mesh, region, how, i, stop, more=lambda: True):
    """The seeds of facets i to stop gone through in order from the region as it stands, until more() says no: the answers (_Turn.got), and the facet it came to."""
    out = {}
    try:
        while i < stop:
            for j in F._seeds(region, i, how):
                if not F._open(region, i, j, how):
                    continue
                region.reads, region.marks = [], []
                best = F._seed_try(mesh, region, i, j, how)
                reads = F._uniq(np.concatenate(region.reads)).astype(np.int32)
                out[i, j] = best, reads, region.free[reads], region.marks
                if best:
                    region.free[best[1]] = False
                    break
            i += 1
            if not more():
                break
    finally:
        region.reads = region.marks = None
    return out, i


def _turn_job(mesh_key, regions_key, pass_key, pieces):
    """In a worker: the turns `pieces`, one after another: [(answers, new fits, seconds)]. A piece is (region, free, explored, facets, finds): from the region
    as given, the seeds of `facets` (a range, or some facets in order); finds, [(facet, facets taken)]: what other seeds of the turn took before them."""
    from . import features as F
    from . import workers
    workers.at("front")
    mesh = workers.load(mesh_key)
    F._adopt_tools(mesh)
    how, fits = workers.load(pass_key)
    if _mine.get("key") != (mesh_key, regions_key):
        _mine.clear()
        _mine.update(key=(mesh_key, regions_key), regions={}, given=None)
    if _mine["given"] != pass_key:
        _mine["given"] = pass_key
        _mine["fits"] = fits
        for k, region in _mine["regions"].items():
            region.tube_fits.update(fits.get(k, {}))
    out = []
    for k, free, explored, facets, finds in pieces:
        t = time.perf_counter()
        region = _mine["regions"].get(k)
        if region is None:
            own, nbrs = workers.load(regions_key)[k]
            region = _mine["regions"][k] = F.Region(mesh, own)
            region.nbrs = nbrs          # (in the order they have in the main process: it decides what is tried)
            region.tube_fits = dict(_mine["fits"].get(k, {}))
            t = time.perf_counter()     # (built once: no part of the pace)
        n = len(region.facets)
        region.free[:] = np.unpackbits(np.frombuffer(free, np.uint8), count=n).astype(bool)
        region.explored[:] = np.unpackbits(np.frombuffer(explored, np.uint8), count=n).astype(bool)
        had = len(region.tube_fits)     # (a dict keeps the order things were added in)
        with F._Settings(how):
            if isinstance(facets, range):
                got, _ = _tries(F, mesh, region, how, facets.start, facets.stop)
            else:
                got, at = {}, 0
                for i in facets:
                    while at < len(finds) and finds[at][0] < i:
                        region.free[finds[at][1]] = False
                        at += 1
                    got.update(_tries(F, mesh, region, how, i, i + 1)[0])
        new = dict(itertools.islice(region.tube_fits.items(), had, None))
        out.append((got, new, time.perf_counter() - t))
    return out


def _kept(mesh, regions):
    """Whether these are the regions shared last."""
    kept = _shared.kept
    return kept is not None and kept[0] == mesh.__dict__.get("shared_as") and len(kept[1]) == len(regions) and all(a is b for a, b in zip(kept[1], regions))


def _shared(mesh, regions):
    """The keys of the mesh and of its regions' facets and neighbour lists, written once for all the passes of an analysis."""
    from . import workers
    if "shared_as" not in mesh.__dict__:
        mesh.shared_as = workers.share(mesh)
    kept = _shared.kept
    if not _kept(mesh, regions):
        if kept is not None:
            workers.unshare(kept[2])
        kept = _shared.kept = (mesh.shared_as, list(regions), workers.share([(r.facets, r.nbrs) for r in regions]))
    return kept


_shared.kept = None


def forget():
    """The regions shared for the last analysis aren't needed any more."""
    from . import workers
    if _shared.kept is not None:
        workers.unshare(_shared.kept[2])
        _shared.kept = None


class _Pool:
    """The worker processes, taken up as soon as one is there (nobody waits for them) and there is enough left to do. `up`: how many; 0: none yet, or none to be had."""

    def __init__(self, mesh, regions, how, work):
        self.mesh, self.regions, self.how, self.work = mesh, regions, how, work
        self.pool = self.keys = None
        self.gone = False
        self.began = time.perf_counter()
        self.first = 0.0 if _kept(mesh, regions) else FIRST_S * len(mesh.tris)
        self.all = sum(len(regions[k].facets) for k in work)

    def up(self, left):
        from . import features as F
        from . import workers
        if self.gone:
            return 0
        if self.pool is None:
            spent, rest = time.perf_counter() - self.began, sum(w.n - w.next for w in left)
            if spent < max(ALONE_S, self.first / 8) or rest < F.FEWER_FACETS:        # (a region's first facets say little about its pace)
                return 0
            pool = workers.get(wait=False)
            if pool is None:
                return 0
            n = len(getattr(pool, "_processes", None) or ())
            if spent * rest / max(1, self.all - rest) * n / (n + 1) < self.first:       # (what sharing the rest would save, against what it costs)
                return 0
            if not workers.same_numbers(pool):
                self.gone = True        # (their answers would differ from this process's in the last digits)
                return 0
            t = time.perf_counter()
            try:
                kept = _shared(self.mesh, self.regions)
                # (a pass on known axes asks for none, and the fits of a large part are tens of MB)
                fits = {k: self.regions[k].__dict__.get("tube_fits", {}) for k in self.work} if self.how[0] == "pairs" else {}
                self.keys = kept[0], kept[2], workers.share((self.how, fits))
            except Exception as fault:
                faults.caught(fault)
                self.gone = True
                return 0
            self.pool = pool
            if LOG:
                print(f"SEEDTURNS {self.how[0]} shared after {t - self.began:.2f} s, in {time.perf_counter() - t:.2f} s, {len(self.mesh.tris)} triangles", flush=True)
        return len(getattr(self.pool, "_processes", None) or ())

    def submit(self, pieces):
        try:
            return self.pool.submit(_turn_job, *self.keys, pieces)
        except Exception as fault:
            faults.caught(fault)
            self.broke()
            job = concurrent.futures.Future()
            job.set_exception(fault)
            return job

    def broke(self):
        """(The rest is done here: the regions stand as the pass has come, so nothing is to be put back.)"""
        from . import workers
        if not self.gone:
            self.gone = True
            workers.broken()

    def end(self):
        from . import workers
        if self.keys is not None:
            workers.unshare(self.keys[2])


def seed_pass(mesh, regions, how, work):
    """{region: its features} of a pass over the regions `work`, whose own state is left as features._seed_region leaves it."""
    from . import features as F
    if how[0] == "axis" or how[1] is not None:         # (passes that start with nothing explored)
        for region in regions:
            region.explored[:] = False
    works = {k: _Work(k, regions[k]) for k in work}
    pool = _Pool(mesh, regions, how, work)
    try:
        with F._Settings(how):
            _gone_through(F, mesh, how, works, pool)
    finally:
        pool.end()
    return {k: w.found for k, w in works.items()}


def _bits(x):
    return np.packbits(x).tobytes()


def _gone_through(F, mesh, how, works, pool):
    left = [w for w in works.values() if w.front < w.n]
    did = collections.Counter()
    jobs = {}           # (a worker's job -> [(work, turn, whether it is the turn itself or seeds of it tried once more)], not yet looked at)

    def hand_out():
        while True:
            up = pool.up(left)
            if not up:
                return
            for w in left:
                foretell(w)
            # (seeds sent out once more are few at a time: counted as turns they kept half the workers of an axis pass idle)
            if sum(turns[0][2] for turns in jobs.values()) >= up + max(AHEAD, up // 2):
                return
            pieces, turns, planned = [], [], 0.0
            while planned < 0.5:        # (small regions go several to a turn)
                w = widest()
                if w is None:
                    break
                free, explored = w.state()
                turn = _Turn(w.next, w.end(up))
                pieces.append((w.k, _bits(free), _bits(explored), range(turn.lo, turn.hi), ()))
                turns.append((w, turn, True))
                planned += (turn.hi - turn.lo) / w.size
                w.out.append(turn)
                w.next = turn.hi
            if not pieces:
                return
            jobs[pool.submit(pieces)] = turns

    def widest():
        """The region with most left to hand out for each turn it has out."""
        return max((w for w in left if w.next < w.n), key=lambda w: (w.n - w.next) / (1 + len(w.out)), default=None)

    def foretell(w):
        """The turns in hand gone through as they will be settled, as far as they follow one another: where the ground has changed since a seed was tried, it goes
        out again (but not for the turn that is next: the main process is there sooner)."""
        region = w.region
        while w.told < len(w.out) and w.out[w.told].got is not None:
            turn = w.out[w.told]
            free, explored = w.ahead()
            turn.before = free.copy(), explored.copy()
            again, finds = [], []
            stands = region.free, region.explored
            region.free, region.explored = free, explored
            try:
                for i in range(max(turn.lo, w.front), turn.hi):
                    for j in F._seeds(region, i, how):
                        if not F._open(region, i, j, how):
                            continue
                        got = turn.got.get((i, j))
                        if got is None or not (got[2] == free[got[1]]).all():
                            again.append(i)
                            break
                        for idx in got[3]:
                            explored[idx] = True
                        if got[0]:
                            free[got[0][1]] = False
                            finds.append((i, got[0][1]))
                            break
            finally:
                region.free, region.explored = stands
            w.told += 1
            if again and w.told > 1 and not turn.sent:      # (what is out for it already is waited for: when it comes, the turn is gone through once more)
                turn.sent = frozenset(again)
                jobs[pool.submit([(w.k, *map(_bits, turn.before), again, finds)])] = [(w, turn, False)]
                did["sent again"] += len(again)

    def look():
        """The answers that have come are read, and reckoned with from now on."""
        for job in [j for j in jobs if j.done()]:
            turns = jobs.pop(job)
            clean = not job.cancelled() and faults.clean(job)       # (cancelled: the pool was stopped)
            if job.cancelled() or isinstance(job.exception(), concurrent.futures.BrokenExecutor):
                pool.broke()
            for at, (w, turn, whole) in enumerate(turns):
                got, fits, seconds = job.result()[at] if clean else ({}, {}, None)      # (no answer: its seeds are tried at their turn, here)
                w.region.__dict__.setdefault("tube_fits", {}).update(fits)
                if whole:
                    turn.got = got
                    if clean:
                        w.paced(turn.hi - turn.lo, seconds)
                else:
                    turn.got.update(got)
                    turn.sent = frozenset()
                    at_ = next((n for n, x in enumerate(itertools.islice(w.out, w.told)) if x is turn), 0)
                    if at_:             # (what follows it was foretold without these answers)
                        w.told, w.sim = at_, tuple(x.copy() for x in turn.before)

    def settle(w):
        """The region's next turn, whose answers are there: each seed's taken if it still holds, or worked out again. Stops in between to hand out more."""
        turn, region = w.out[0], w.region
        until = time.perf_counter() + HERE_S
        for i in range(turn.lo, turn.hi):
            for j in F._seeds(region, i, how):
                if not F._open(region, i, j, how):
                    continue
                got = turn.got.get((i, j))
                if got is not None and (got[2] == region.free[got[1]]).all():
                    best = got[0]
                    did["taken"] += 1
                    if keptcheck.ON:
                        _check(F, mesh, region, i, j, how, best, got[3])
                    for idx in got[3]:
                        region.explored[idx] = True
                else:
                    t = time.perf_counter()
                    best = F._seed_try(mesh, region, i, j, how)
                    did["again, never tried" if got is None else "again"] += 1
                    did["s again"] += time.perf_counter() - t
                    if best and w.told:
                        w.sim[0][best[1]] = False
                if best:
                    feature, idx, _ = best
                    region.free[idx] = False
                    w.found.append(feature)
                    break
            w.front = i + 1
            if time.perf_counter() > until and i + 1 < turn.hi:
                look()
                hand_out()
                until = time.perf_counter() + HERE_S
        w.out.popleft()
        w.told = max(w.told - 1, 0)

    def here(w):
        """At the region's own turn, nothing of it handed out: its seeds tried as they come, for a moment."""
        region, until = w.region, time.perf_counter() + HERE_S
        i = first = w.front
        t = time.perf_counter()
        while i < w.n:
            for j in F._seeds(region, i, how):
                if F._open(region, i, j, how):
                    best = F._seed_try(mesh, region, i, j, how)
                    if best:
                        feature, idx, _ = best
                        region.free[idx] = False
                        w.found.append(feature)
                        break
            i += 1
            if time.perf_counter() > until and not pool.gone:
                break
        w.front = w.next = i
        w.told = 0
        w.paced(i - first, time.perf_counter() - t)
        did["s at its turn"] += time.perf_counter() - t

    def further(w):
        """A turn ahead of the region's own, tried here as a worker would: from what is reckoned to be left by then."""
        region, t = w.region, time.perf_counter()
        stands = region.free, region.explored
        region.free, region.explored = w.state()
        try:
            got, hi = _tries(F, mesh, region, how, w.next, w.end(1), lambda: time.perf_counter() - t < TURN_S / 2)
        finally:
            region.free, region.explored = stands
        w.out.append(_Turn(w.next, hi, got))
        w.next = hi
        did["s further"] += time.perf_counter() - t

    while left:
        look()
        hand_out()
        ready = [w for w in left if w.out and w.out[0].got is not None]
        if ready:
            # (seeds of the next turn are out once more: better something else meanwhile than the same here)
            for w in [w for w in ready if not w.out[0].sent] or (ready if widest() is None else ()):
                settle(w)
            if all(w.out and w.out[0].sent for w in ready) and widest() is not None:
                further(widest())
        else:
            idle = [w for w in left if not w.out]
            if idle:
                here(min(idle, key=lambda w: w.n - w.front))
            elif widest() is not None:
                further(widest())
            elif jobs:
                t = time.perf_counter()
                concurrent.futures.wait(jobs, return_when=concurrent.futures.FIRST_COMPLETED)
                did["s waited"] += time.perf_counter() - t
        left = [w for w in left if w.front < w.n]
    for job in jobs:            # (seeds sent out again that weren't waited for)
        job.cancel()
    if LOG:
        print("SEEDTURNS", how[0], {k: round(v, 2) for k, v in did.items()}, flush=True)


def _check(F, mesh, region, i, j, how, best, marks):
    """(keptcheck.py) The answer taken for this seed against the one worked out here."""
    was = region.explored.copy()
    fresh = F._seed_try(mesh, region, i, j, how)
    marked = region.explored.copy()
    region.explored[:] = was
    for idx in marks:
        was[idx] = True
    keptcheck.same("surface seeds ahead", (best, was), (fresh, marked), f"facets {i} and {j}")
