# Added 2026-12-30 (used by EFF_PIPES_KEPT and EFF_FREEFORM_SHARED, standing on): pieces of work that go in order, tried ahead of their turn.
"""Work that must be settled in order, its pieces tried ahead of their turn in the worker processes and here.

Each piece reads what the pieces before it changed (which facets or fillet pieces are taken). It is tried ahead from what is taken by
then, some pieces ahead of the turn and no more (DEEP), since what is found meanwhile makes many of the later ones pointless. At its turn the
answer counts if nothing it read has changed since; else the piece is worked out again, here and now. So the result is that of one after
another, whatever was handed out when, and to how many processes.

While the next answer is not there yet, this process tries a piece ahead itself. On a computer with four processors there are two workers,
and a main process that waits for them leaves a third of the machine idle."""
import collections

from mmm import faults

AHEAD = 1               # pieces handed out beyond one for each worker, so that none waits while this process is in the middle of one
DEEP = 6                # pieces under way or waiting for their turn, for each worker: one piece can take as long as forty others (3 s and 0.07 s among a large
                        # part's chains), and with no more than the pieces at work the others stood idle behind it, 18 of 29 s


class Entry:
    """A piece on its way: its item, the worker's job or None, and its answer once there (None: to be worked out at its turn)."""
    __slots__ = ("item", "job", "answer")

    def __init__(self, item, job=None, answer=None):
        self.item, self.job, self.answer = item, job, answer


def gone_through(items, skip, submit, ahead, stands, settle, up):
    """settle(item, answer or None) for each item in order, but for those that skip(item) by then.

    skip must stay true once it is. submit(item): the job handed to a worker (its result is the answer), or None to leave the item to its
    turn; ahead(item): the answer worked out here, or None likewise; stands(answer): whether it still holds; up(): how many workers there are (0: each piece is left to its turn)."""
    out, at, items = collections.deque(), 0, list(items)

    def room():
        """Whether to go further ahead. (An item left to its turn costs nothing yet, and hides none behind it.)"""
        return at < len(items) and len(out) < 4 * DEEP * (n + 1) and sum(e.job is not None or e.answer is not None for e in out) < DEEP * (n + 1)

    def following():
        nonlocal at
        while at < len(items):
            at += 1
            if not skip(items[at - 1]):
                return items[at - 1]
        return None
    try:
        while at < len(items) or out:
            n = up()
            busy = sum(e.job is not None and not e.job.done() for e in out)
            while n and busy < n + AHEAD and room():
                item = following()
                if item is not None:
                    out.append(Entry(item, submit(item)))
                    busy += out[-1].job is not None
                n = up()
            if not out:
                item = following()
                if item is not None:
                    settle(item, None)
                continue
            first = out[0]
            if first.job is not None and not first.job.done():
                item = following() if room() else None
                if item is not None:
                    out.append(Entry(item, answer=ahead(item)))
                    continue
            if first.job is not None and not first.job.cancel() and faults.clean(first.job):    # (waits for it; what failed is made again at its turn)
                first.answer = first.job.result()
            first.job = None
            out.popleft()
            if not skip(first.item):
                settle(first.item, first.answer if first.answer is not None and stands(first.answer) else None)
    finally:
        for e in out:
            if e.job is not None:
                e.job.cancel()
