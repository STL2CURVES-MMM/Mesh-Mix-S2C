# Added 2026-12-30 (EFF_AXES_AHEAD, standing on): the thread search's axes tested ahead of their turn in the worker processes.
"""The axes screws.motions looks for a thread round, tested ahead of their turn, with the rows of going through them one after another.

An axis's test (screws._axis_read) reads the surface, the axis, whether it may scan, and the points it draws. Two of these hang on the axes
before it: a thread found makes later axes needless or keeps them from scanning, and all axes draw from one random stream. On most axes
nothing is found, and then both are known beforehand: the order goes on as it is, and an axis that draws takes 3 numbers for each of its
points, so the stream is simply moved on by as many for the next one (the stream can be moved without drawing).

So the coming axes are worked out on the guess that nothing is found, and handed to the workers with the stream's state at their turn. An
axis's answer is taken only if it was asked with just the state, the axis and the leave to scan it has at its turn; after a thread is found
the rest is worked out anew. The main process tests axes too: the one whose turn it is, or while a worker is at that one, a later one.

Tried and left out: a stream of its own for each axis, so that an answer stays good when a thread is found before it. On 51 made threads and
15 shapes that only look like threads it read as many right and wrong as today's stream, and as today's stream from another seed; but it
saved nothing on the two parts timed, since few axes are out when a thread is found, and it changes the last digits."""
import os

import numpy as np

from mmm import faults, keptcheck

ON = os.environ.get("EFF_AXES_AHEAD", "0") == "1"
AHEAD = 2               # axes handed out beyond one for each worker, so that none waits while the main process is at an axis itself

busy = [False]          # axes are out with the workers: an axis tested here meanwhile keeps its few lead trials to itself (screws._trials), or they would wait behind them


def _state(rng):
    return rng.bit_generator.state["state"]["state"]


def _key(ax, may, rng):
    """Everything an axis's test reads besides the surface."""
    return (_state(rng), *may, np.asarray(ax["c"], float).tobytes(), np.asarray(ax["a"], float).tobytes(),
            None if ax["ring"] is None else tuple(map(float, ax["ring"])), tuple((float(L), int(h)) for L, h in ax["readings"]))


def _axis_job(key, ax, state, may):
    """In a worker: one axis of the surface shared under key: (its rows, whether its points were drawn)."""
    from . import screws, workers
    S = workers.load(key)
    S.workers = 1           # (the worker's tree queries on its own core: its siblings have the others)
    rng = np.random.default_rng(0)
    rng.bit_generator.state = state
    return screws._axis_read(S, np.asarray(S.V, float), np.asarray(S.F), ax, rng, *may)


def _pool(S):
    """(the workers, the key S is shared under), or (None, None): none up yet, or not of this process's arithmetic."""
    from . import workers
    pool = workers.get(wait=False)
    if pool is None or not workers.same_numbers(pool):
        return None, None
    key = getattr(S, "_pool_key", None)
    if key is None:
        try:
            key = S._pool_key = workers.share(S)
        except Exception as fault:
            faults.caught(fault)
            return None, None
    return pool, key


def gone_through(S, V, F, in_turn, chances, out, upto, rng):
    """out, with the rows of every axis in_turn() gives added in order. in_turn reads out as far as upto says; chances(axis, rank): the leave to scan."""
    from . import screws
    drawn = 3 * (screws.TEST_POINTS + screws.SCAN_POINTS)
    big = {}                # (does an axis's ring hold enough triangles to draw from?)
    asked = {}              # key -> [the worker's job or None, the axis, its stream's state, may, the answer or None]
    turns = []              # len(out) when each axis so far was asked for

    def rank_after(rank, ax):
        return ax["seed_rank"] if "seed_rank" in ax else rank + (ax["n"] >= 0)

    def draws(ax):
        if not ax["ring"]:
            return True
        at = np.asarray(ax["c"], float).tobytes(), np.asarray(ax["a"], float).tobytes(), tuple(map(float, ax["ring"]))
        if at not in big:
            big[at] = len(screws._in_ring(V, F, ax["c"], ax["a"], ax["ring"])) >= 30
        return big[at]

    def coming():
        """The axes from the next one on, if nothing more is found, one by one: (key, axis, stream, may). The order is gone through again from its start, each axis
        so far asked for with the threads known then."""
        order = in_turn()
        rank = -1
        for n in turns:
            upto[0] = n
            rank = rank_after(rank, next(order))
        upto[0] = None
        ahead = np.random.default_rng(0)
        ahead.bit_generator.state = rng.bit_generator.state
        return onward(order, rank, ahead, len(out))

    def onward(order, rank, ahead, n):
        while True:
            upto[0] = n
            ax = next(order, None)
            upto[0] = None
            if ax is None:
                return
            rank = rank_after(rank, ax)
            if draws(ax):
                upto[0] = n
                may = chances(ax, rank)
                upto[0] = None
                yield _key(ax, may, ahead), ax, ahead.bit_generator.state, may
                ahead.bit_generator.advance(drawn)

    def hand_out():
        nonlocal later
        pool, key = _pool(S)
        if pool is None:
            return
        room = len(getattr(pool, "_processes", None) or ()) + AHEAD
        while sum(e[0] is not None and not e[0].done() for e in asked.values()) < room:
            told = next(later, None)
            if told is None:
                return
            k, ax, state, may = told
            if k not in asked:
                try:
                    asked[k] = [pool.submit(_axis_job, key, ax, state, may), ax, state, may, None]
                except Exception as fault:
                    faults.caught(fault)
                    return

    def here(ax, state, may):
        r = np.random.default_rng(0)
        r.bit_generator.state = state
        busy[0] = any(e[0] is not None and not e[0].done() for e in asked.values())
        try:
            return screws._axis_read(S, V, F, ax, r, *may)
        finally:
            busy[0] = False

    def answer(k, ax, state, may):
        e = asked.pop(k, None)
        while e is not None and e[4] is None:
            job = e[0]
            if not job.done():
                # (a worker is at it, or about to be: meanwhile the next axis nobody has. The pool takes up a job more than it has workers, so none could be called back)
                told = next(later, None)
                if told is not None:
                    if told[0] not in asked:
                        asked[told[0]] = [None, *told[1:], here(*told[1:])]
                    hand_out()
                    continue
            try:
                e[4] = job.result() if faults.clean(job) else None
            except Exception as fault:
                faults.caught(fault)
            break
        if e is None or e[4] is None:
            return here(ax, state, may)
        if keptcheck.ON:
            keptcheck.same("thread axes ahead", e[4], here(ax, state, may), f"lead readings {ax['readings'][:2]}")
        return e[4]

    order, rank, later = in_turn(), -1, None
    while True:
        turns.append(len(out))
        ax = next(order, None)
        if ax is None:
            break
        rank = rank_after(rank, ax)
        may = chances(ax, rank)
        if not draws(ax):
            continue
        got, _ = answer(_key(ax, may, rng), ax, rng.bit_generator.state, may)
        rng.bit_generator.advance(drawn)
        out += got
        if got or later is None:
            later = coming()
            if got:         # (what no turn will ask for any more)
                still = {told[0] for told in _some(coming(), len(asked) + 8)}
                for k in [k for k in asked if k not in still]:
                    job = asked.pop(k)[0]
                    if job is not None:
                        job.cancel()
        hand_out()
    for e in asked.values():
        if e[0] is not None:
            e[0].cancel()
    return out


def _some(it, n):
    for _ in range(n):
        told = next(it, None)
        if told is None:
            return
        yield told
