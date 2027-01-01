# Added 2026-12-30 (EFF_FILLETS_SHARED, standing on, speed only): the tries of fillets.find in the worker processes, each with a note of what it read.
"""The search for rounded edges between flat faces (fillets.find) with its tries made ahead, giving exactly what it gives in order.

fillets.find goes through pairs of faces, the biggest first, and tries to lay a rolling ball between each two. What one try gives can
change what a later one sees in two ways only: a fillet found takes its facets, and one that fits closely vouches for its radius.
So a try can be made ahead of its turn, in a worker process or here, and notes what its answer leaned on (Note):
the facets that had to be free for it, and the radii it asked of the vouched ones. At its turn the answer stands if those facets are still
free and those radii would be told the same. If not, the try is made again, here and now. A facet that was refused is refused as well once
it is taken, so only the free ones count: of 950 long tries on a large part 944 stood.

The pairs are handed out a few at a time, each with what is taken by then, and not all at the start: a fillet of thirty strips takes
hundreds of pairs of its own strips out of the list, and on a housing of 60,000 triangles the workers spent 9 s on those, where the
whole search takes 1 s. While no answer is due, this process makes tries ahead itself, so with two workers it is the third.

The same note spares the second round, in which every pair without a close fit is tried once more with all the radii in hand: where the
note stands, the first answer is the answer. That holds on one core too.

A worker gives back numbers only: facets, a side, a surface, a radius, a misfit. The feature is made of them here, in order."""
import collections
import math
import time

import numpy as np

from . import features as F
from . import fillets
from .features import Revolved
from mmm import faults, keptcheck

TURN_S = 0.04           # s of work a turn of pairs is meant to take: long beside what handing it out costs (about 0.3 ms)
FIRST_PAIRS = 8         # pairs in a turn before the pace is known...
MOST_PAIRS = 200        # ... and at most
AHEAD = 2               # turns handed out beyond one for each worker, so that none waits while this process is in the middle of a try
ALONE_S = 0.15          # s the search goes on here before the workers are asked: each needs 0.1 to 0.6 s to take in a mesh of 60,000 to 250,000 triangles
SHARE_PAIRS = 200       # pairs left from which on the workers are asked
FACES = 32              # faces whose surroundings a worker walks at a time (fillets._links)
SHARE_FACES = 1500      # faces from which on their surroundings are shared out (0.5 ms each here, 2026-12-30)


class Note:
    """What one try's answer leaned on."""

    def __init__(self):
        self.free, self.radii = [], []

    def leans(self, facets):
        """These facets are free, and the answer might be another if one of them weren't."""
        if len(facets):
            self.free.append(np.asarray(facets, dtype=np.int32))

    def radius(self, r):
        """It asked whether a vouched radius near r fits."""
        self.radii.append(float(r))


class Answer:
    """What a pair came to: `could`, whether the faces could be joined at all (False: they are passed over in both rounds); `got`,
    (facets, side, surface, radius, misfit) or None; `area`, the smaller side's; and the note."""

    __slots__ = ("could", "got", "area", "free", "radii")

    def __init__(self, could, got=None, area=0.0, note=None):
        self.could, self.got, self.area = could, got, area
        self.free = np.unique(np.concatenate(note.free)) if note is not None and note.free else None
        self.radii = tuple(note.radii) if note is not None else ()

    def __getstate__(self):
        return self.could, self.got, self.area, self.free, self.radii

    def __setstate__(self, state):
        self.could, self.got, self.area, self.free, self.radii = state


def _told(r, vouched):
    """The vouched radii that fillets._radius looks at for a band whose own is r."""
    return [v for v in vouched if abs(v - r) <= fillets.PRIOR_RANGE * v]


class _Sides:
    """What fillets._feature asks of a pair's section: how big its two sides are."""

    def __init__(self, area):
        self.area_A = self.area_B = area


class Search:
    """One analysis's search: the mesh with what the tries read of it. In a worker, as it stood when the round began."""

    def __init__(self, mesh, nbrs, used, vouched):
        self.mesh, self.nbrs, self.used, self.vouched = mesh, nbrs, used, vouched
        self.corners = fillets._Corners(mesh)
        self.cache = np.full(len(mesh.farea), -1.0)     # (verdicts on facets, reset after each try)
        self.noise = getattr(mesh, "noise", 0.0)
        self.exact = 2 * F._tol() + 2 * self.noise
        self.skip = mesh.__dict__.get("mirror_skip")
        self.shared = None      # the key its neighbour lists are shared under, once they are
        self.start(())

    def start(self, walls):
        self.walls, self.groups, self.lists, self.tol = walls, {}, None, F._mesh_tol

    def coplanar(self, X, note):
        """Every free facet lying in face X's plane, X first (a floor round a boss is often several facets, split by what stands on
        it, and a fillet round the boss can border any of them)."""
        mesh, got = self.mesh, self.groups.get(X)
        if got is None:
            near = np.nonzero((mesh.fn @ mesh.fn[X] > math.cos(math.radians(fillets.COPLANAR_DEG)))
                              & (np.abs((mesh.fcent - self.plane_pt[X]) @ mesh.fn[X]) <= self.exact) & ~self.used)[0]
            got = self.groups[X] = np.r_[X, near[near != X]].astype(int)
        got = got[~self.used[got]]
        note.leans(got)
        return got

    class _Points:
        """A flat facet's first corner, by its number."""

        def __init__(self, mesh):
            self.mesh = mesh

        def __getitem__(self, f):
            return self.mesh.pts[self.mesh.fverts[f][0]]

    @property
    def plane_pt(self):
        return Search._Points(self.mesh)

    def passed(self, A, B):
        """Whether the pair is passed over at its turn: a face of it is taken, or both are on the far side of a mirror plane (found mirrored)."""
        if self.used[A] or B >= 0 and self.used[B]:
            return True
        return B >= 0 and self.skip is not None and bool(self.skip[A] and self.skip[B])

    def tried(self, A, B, first=True):
        """The pair's answer as things stand. first: the faces are looked at by themselves before (the first round does)."""
        mesh, at = self.mesh, self.plane_pt
        lo_c, hi_c, square, _ = fillets._angles()
        note = Note()

        def lay(sec):
            return fillets._fillet(mesh, self.nbrs, self.used, sec, at, self.noise, self.vouched, self.corners, self.cache, note)
        if B < 0:                                # (a flat face and a wall)
            X = self.walls[-1 - B]
            if abs(mesh.fn[A] @ X.model.d) >= square:
                sec = fillets._Wall(mesh, A, X, at, self.coplanar(A, note), self.corners)
            else:
                sec = fillets._Beside(mesh, A, X, at, self.coplanar(A, note), self.corners)
                if not lo_c <= sec.meet <= hi_c:
                    return Answer(False)
            got = lay(sec)
        else:
            if first and not fillets._could_join(mesh, A, B, at):
                return Answer(False)
            for X, Y in ((A, B), (B, A)):        # (from either face, each as its own facet: see fillets.find)
                sec = fillets._Flat(mesh, X, Y, at, np.array([X]), np.array([Y]), self.corners)
                got = lay(sec)
                if got is not None:
                    break
        return Answer(True, got, min(sec.area_A, sec.area_B), note)

    def stands(self, answer, vouched):
        """Whether an answer worked out earlier, with these radii vouched for, is what the try would give now."""
        if answer.free is not None and self.used[answer.free].any():
            return False
        return vouched == self.vouched or all(_told(r, vouched) == _told(r, self.vouched) for r in answer.radii)


def _worker_search(mesh_key, nbrs_key, walls_key):
    """In a worker: the search on this mesh, with these walls (kept from turn to turn, and its corners from the flat faces to the walls)."""
    from . import workers
    workers.at("front")
    mesh = workers.load(mesh_key)
    F._adopt_tools(mesh)
    key, search = workers.memo.get("fillets", (None, None))
    if key != (mesh_key, walls_key):
        tol, walls, faces, links = workers.load(walls_key)
        F._mesh_tol = tol
        if key is None or key[0] != mesh_key:
            search = Search(mesh, workers.load(nbrs_key).unpack(), np.zeros(len(mesh.farea), bool), [])
        search.start(walls)
        search.faces, search.links = faces, links
        workers.memo["fillets"] = (mesh_key, walls_key), search
    F._mesh_tol = search.tol
    return search


class _Ordered(dict):
    """Pairs in the order they were first added."""

    def add(self, pair):
        self[pair] = None


def _links_job(mesh_key, nbrs_key, walls_key, lo, hi):
    """In a worker: fillets._links from faces lo to hi, in the order found, as things stood when the walls were shared."""
    search = _worker_search(mesh_key, nbrs_key, walls_key)
    used, is_face, wall_of = search.links
    if search.lists is None:
        search.lists = fillets._link_lists(search.mesh, used, is_face, wall_of)
    return list(fillets._links(search.mesh, search.nbrs, used, search.faces[lo:hi], search.lists, search.walls, _Ordered()))


def _pairs_job(mesh_key, nbrs_key, walls_key, used, vouched, pairs, first):
    """In a worker: each pair's answer, with these facets (packed bits) taken and these radii vouched for; and the seconds it took."""
    t = time.perf_counter()
    search = _worker_search(mesh_key, nbrs_key, walls_key)
    began = time.perf_counter()
    search.used[:] = np.unpackbits(np.frombuffer(used, np.uint8), count=len(search.used)).astype(bool)
    search.vouched = vouched
    out = [search.tried(A, B, first) for A, B in pairs]
    return out, time.perf_counter() - began, began - t


class _Pool:
    """The worker processes, if there are any and once there is enough to do."""

    def __init__(self, search, faces, is_face, wall_of):
        self.search, self.key, self.pool, self.gone = search, None, None, False
        self.state = F._mesh_tol, search.walls, faces, (search.used.copy(), is_face, wall_of)
        self.began = time.perf_counter()

    def up(self):
        """How many workers there are to hand something to (0: none, or none yet)."""
        from . import workers
        if self.pool is None and not self.gone:
            pool = workers.get(wait=False)
            if pool is None:
                return 0
            if not workers.same_numbers(pool):
                self.gone = True            # (their answers would differ from this process's in the last digits)
                return 0
            mesh = self.search.mesh
            try:
                if "shared_as" not in mesh.__dict__:
                    mesh.shared_as = workers.share(mesh)
                if self.search.shared is None:
                    # (worked out in each worker from the mesh's table of edges they took longer than the tries of a middle part; as
                    # lists, in the order the sets here have)
                    self.search.shared = workers.share(F._Packed.lists([list(s) for s in self.search.nbrs], np.int64))
                self.key = workers.share(self.state)
            except Exception as fault:
                faults.caught(fault)
                self.gone = True
                return 0
            self.pool = pool
        return 0 if self.gone else len(getattr(self.pool, "_processes", None) or ())

    def submit(self, job, *args):
        """The job handed out, or None: the workers broke down, and what they haven't got is done here."""
        from . import workers
        if self.gone:
            return None
        try:
            return self.pool.submit(job, self.search.mesh.shared_as, self.search.shared, self.key, *args)
        except Exception as fault:
            faults.caught(fault)
            self.gone = True
            workers.broken()
            return None

    def end(self):
        from . import workers
        if self.key is not None:
            workers.unshare(self.key)
            self.key = None


def _linked(search, faces, is_face, wall_of, pool):
    """fillets._links from every face, the biggest pairs first. The lists are put together in the faces' order: where two pairs are
    as big, the order they were found in decides. The workers begin at the end and this process at the start."""
    mesh, used = search.mesh, search.used
    cuts, jobs, up = list(range(0, len(faces), FACES)), {}, False
    if len(faces) >= SHARE_FACES and pool.up():
        jobs = {lo: pool.submit(_links_job, lo, lo + FACES) for lo in reversed(cuts)}
    pairs = set()

    def here(lo):
        if search.lists is None:
            search.lists = fillets._link_lists(mesh, used, is_face, wall_of)
        return list(fillets._links(mesh, search.nbrs, used, faces[lo:lo + FACES], search.lists, search.walls, _Ordered()))
    for lo in cuts:
        job = jobs.get(lo)
        up = up or any(j is not None and j.done() and not j.cancelled() for j in jobs.values())
        # (one a worker holds is waited for only if the workers have shown that they are at work: the first may still be reading the mesh)
        if job is None or job.cancel() or not (up or job.done()) or not faults.clean(job):
            got = here(lo)
        else:
            got = job.result()
            if keptcheck.ON:
                keptcheck.same("faces linked by a band", got, here(lo), f"faces from {lo}")
        for pair in got:
            pairs.add(pair)
    return [(int(A), int(B)) for _, A, B in fillets._by_size(mesh, pairs, wall_of is None)]


class _Turn:
    """Some pairs taken from the list, in order: [[A, B, answer or None, the radii vouched for when it was made]]. job: the worker's, for the
    pairs at `asked`; None once its answers are in place."""

    def __init__(self, items, asked):
        self.items, self.asked, self.job, self.vouched = items, asked, None, None


def _gone_through(search, items, first, settle, pool):
    """Each item [A, B, answer, vouched] given to settle(item) at its turn, unless the pair is passed over by then, its answer the one a
    try at that moment gives."""
    out, at, size = collections.deque(), 0, FIRST_PAIRS
    began = time.perf_counter()

    def next_turn():
        """The next pairs: as many as make a turn's work, those whose answer in hand stands coming along for nothing."""
        nonlocal at
        turn = _Turn([], [])
        while at < len(items) and len(turn.asked) < size:
            item = items[at]
            at += 1
            if search.passed(item[0], item[1]):
                continue                    # (what is taken stays taken)
            if item[2] is None or not search.stands(item[2], item[3]):
                turn.asked.append(len(turn.items))
            turn.items.append(item)
        return turn

    def put(turn, answers, seconds):
        nonlocal size
        for i, answer in zip(turn.asked, answers):
            turn.items[i][2:] = answer, turn.vouched
        if turn.asked:
            size = int(min(max(TURN_S * len(turn.asked) / max(seconds, 1e-6), 1), 2 * size, MOST_PAIRS))

    def ahead(turn):
        """The turn's tries made here, until the first turn handed out has come back; what is left of them is tried at its turn."""
        t, turn.vouched, answers = time.perf_counter(), search.vouched, []
        for i in turn.asked:
            answers.append(search.tried(*turn.items[i][:2], first))
            if out[0].job.done():
                break
        put(turn, answers, (time.perf_counter() - t) * len(turn.asked) / max(1, len(answers)))

    def hand_out():
        nonlocal at
        if len(items) - at < SHARE_PAIRS and not out or time.perf_counter() - began < ALONE_S:
            return
        while at < len(items) and sum(t.job is not None for t in out) < pool.up() + AHEAD and pool.up():
            turn = next_turn()
            if turn.asked:
                turn.vouched = search.vouched
                turn.job = pool.submit(_pairs_job, np.packbits(search.used).tobytes(), turn.vouched, [tuple(turn.items[i][:2]) for i in turn.asked], first)
            if turn.items:
                out.append(turn)
            if pool.gone:
                return

    def now(item):
        if search.passed(item[0], item[1]):
            return
        if item[2] is None or not search.stands(item[2], item[3]):
            item[2:] = search.tried(item[0], item[1], first), search.vouched
        elif keptcheck.ON:
            fresh, at_ = search.tried(item[0], item[1], first), f"faces {item[0]} and {item[1]}"
            if first:
                keptcheck.same("rounded edges tried ahead", (item[2].could, item[2].got), (fresh.could, fresh.got), at_)
            else:
                keptcheck.same("rounded edges tried once", (item[2].could, item[2].got), (fresh.could, fresh.got), at_)
        settle(item)

    while at < len(items) or out:
        hand_out()
        if not out:
            now(items[at])
            at += 1
            continue
        turn = out[0]
        if turn.job is not None and not turn.job.done():
            if at < len(items) and sum(t.job is None for t in out) <= AHEAD:
                more = next_turn()
                if more.items:
                    ahead(more)
                    out.append(more)
                continue
            if turn.job.cancel():
                turn.job = None
        if turn.job is not None:
            if faults.clean(turn.job):      # (waits for it; one that failed is made again at its turn)
                answers, seconds, _ = turn.job.result()
                put(turn, answers, seconds)
            turn.job = None
        out.popleft()
        for item in turn.items:
            now(item)


def _taken(search, pairs, pool):
    """The fillets of these pairs, in order: first those that fit closely (they vouch for their radius), then the rest, with every
    radius vouched for in hand."""
    mesh, close = search.mesh, fillets.CONFIDENT_TOL + search.noise
    found, waiting = [], []

    def take(item):
        answer = item[2]
        facets, sign, model, r, err = answer.got
        feature = fillets._feature(mesh, _Sides(answer.area), model, sign, facets)
        if feature is None:
            return
        search.used[facets] = True
        found.append(feature)
        if err <= close:
            search.vouched = sorted(set(search.vouched) | {round(r, 6)})

    def close_ones(item):
        answer = item[2]
        if answer.could:
            if answer.got is None or answer.got[4] > close:
                waiting.append(item)        # (taken in the second round, if at all)
            else:
                take(item)

    def the_rest(item):
        if item[2].could and item[2].got is not None:
            take(item)
    _gone_through(search, [[A, B, None, None] for A, B in pairs], True, close_ones, pool)
    _gone_through(search, waiting, False, the_rest, pool)
    return found


def find(mesh, nbrs, used, faces, known, walls):
    """fillets.find from where its faces are known: the same features in the same order."""
    from . import workers
    search = Search(mesh, nbrs, used, sorted(set(round(float(r), 6) for r in known if r > 0)))
    is_face = np.zeros(len(mesh.farea), bool)
    is_face[faces] = True
    faces = [int(f) for f in faces]

    def between(wall_of):
        pool = _Pool(search, faces, is_face, wall_of)
        try:
            return _taken(search, _linked(search, faces, is_face, wall_of, pool), pool)
        finally:
            pool.end()
    try:
        found = between(None)
        walls = fillets._join_walls(mesh, [X for X in list(walls) + found if isinstance(X.model, Revolved) and X.model.line],
                                    search.exact + fillets.FILLET_TOL / 2)
        if walls:
            wall_of = np.full(len(mesh.farea), -1)
            for k, X in enumerate(walls):
                wall_of[X.facets] = k
            search.start(walls)
            found += between(wall_of)
        return found
    finally:
        if search.shared is not None:
            workers.unshare(search.shared)
