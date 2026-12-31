"""What each seed of a segmentation came to, kept for the next time the same mesh is segmented (EFF_SEEDS_KEPT, standing on; 2026-12-30, stl2curves merged engine).

Why: one shell is segmented several times over. With our surfaces in it and once more without the unsure ones (merged._seeded_segmenter), again where a turned face came out folded, and
all of that again when a part is converted a second time for its threads. Every time the same seeds are solved, and most of them meet the same surroundings as before.

How: a seed's answer (Segmenter._decide_seed) hangs on three things only, as the workers' answers ahead rest on already (Segmenter._seeds_ahead): the segmenter's own numbers (the
mesh, the limits), which of the triangles it looked at were taken or open to a surface, and the known axes near it. The first is a fingerprint over every field but those named in NOT_ASKED;
the other two are kept with the answer and compared before it is used. So an answer is taken only where solving again would give it to the last bit. It is kept packed, so that
marks a later step sets on a surface never reach the next one that gets it.

MM_S2C_KEPT_CHECK=1 solves every one again and compares (store "seeds kept").
"""
import collections
import hashlib
import os
import pickle
import sys

import numpy as np

ON = os.environ.get("EFF_SEEDS_KEPT") == "1"
KEEP_BYTES = 256 * 2**20    # bytes kept in all; past it the segmenters longest not asked for go first (measured: 3 to 7 MB for all passes of a part, the largest of 52,550 triangles)
VARIANTS = 6                # answers of one seed kept, each for other surroundings; the oldest goes first

# Fields that tell a seed nothing. Marks of the run and of later steps:
NOT_ASKED = {"ask_first", "no_turn", "tier1", "_stated_opened", "patch_evidence", "patch_seed_src", "_turned_answers", "_t1_held",
             # scratch, and numbers worked out from the mesh when first wanted:
             "_stamp", "_stamp_id", "_cen_all", "_cen_of", "_sf_index", "_sf_area", "_sf_order", "_corner_memo", "_strip_memo",
             # (made by a step between two loops or not, by which switches are on: a loop would not know the segmenter again)
             "_corner_uses", "_vertex_degree", "_strip_scratch", "_turned_body", "_seeds_key", "_axes_whole",
             # and what is said with each question (the loop's kind):
             "_strict", "_gathering", "_keep"}

_kept = collections.OrderedDict()       # fingerprint -> {seed: [answer,...]}
_bytes = [0]


def counted(what):
    """One more seed asked, found or put (counted.of; this process, for the log and the tests). Not a value of the module: those are in the key of a saved
    segmentation (stagekey.state_items), and a count that had gone on meant that none was ever taken up again."""
    counted.of[what] += 1


counted.of = collections.Counter()


class Answer:
    __slots__ = ("reads", "taken", "open_", "near", "packed", "size")


def _feed(h, v, depth=0):
    if isinstance(v, np.ndarray) and v.dtype != object:
        h.update(f"{v.dtype.str}{v.shape}".encode())
        h.update(np.ascontiguousarray(v).data if v.size else b"")
    elif v is None or isinstance(v, (bool, int, float, str, bytes, np.generic)):
        h.update(f"{type(v).__name__}:{v!r};".encode())
    elif isinstance(v, (list, tuple)):
        h.update(f"{len(v)}[".encode())
        for x in v:
            _feed(h, x, depth + 1)
    elif isinstance(v, dict):
        h.update(f"{len(v)}{{".encode())
        for k in v:
            _feed(h, k, depth + 1)
            _feed(h, v[k], depth + 1)
    elif isinstance(v, (set, frozenset)):
        _feed(h, sorted(v), depth + 1)
    elif callable(v) and not isinstance(v, type):
        h.update(os.urandom(16))        # (two functions can't be told apart by what they show: never known again, which costs a solve. No field holds one today)
    elif hasattr(v, "__dict__") and depth < 6:
        h.update(type(v).__qualname__.encode())
        _feed(h, vars(v), depth + 1)
    else:
        h.update(pickle.dumps(v, protocol=5))


def fingerprint(seg, not_shared):
    """The segmenter's own numbers, as one: of every field that isn't left out by name (a field nobody has thought of counts, and at worst costs a solve)."""
    h = hashlib.blake2b(digest_size=16)
    h.update(type(seg).__qualname__.encode())
    for m in ("cad", "fitting"):        # (their limits too: another accuracy, or a test, sets them anew within one process)
        for k, v in sorted(vars(sys.modules[f"{__package__}.{m}"]).items()):
            if k.isupper() and isinstance(v, (bool, int, float, str, tuple)):
                h.update(f"{m}.{k}={v!r};".encode())
    for k in sorted(vars(seg)):
        if k not in NOT_ASKED and k not in not_shared:
            h.update(k.encode())
            _feed(h, vars(seg)[k])
    return h.digest()


class Keep:
    """The answers of one segmenter's seeds."""

    def __init__(self, seg, not_shared):
        key = fingerprint(seg, not_shared)
        self.of = _kept.setdefault(key, {})
        _kept.move_to_end(key)

    def find(self, seed, taken, open_, near):
        """The answer kept for this seed in these surroundings: (its open triangles' surface and so on as _decide_seed gives it, the triangles it read, the axes it tried), or None.
        taken, open_: a boolean a triangle. near: a call that gives the known axes near the seed."""
        counted("asked")
        for a in reversed(self.of.get(seed, ())):
            if (np.array_equal(np.packbits(taken[a.reads]), a.taken) and _same_open(a.open_, None if open_ is None else open_[a.reads])
                    and _same_axes(a.near, near())):
                counted("found")
                return pickle.loads(a.packed), a.reads.astype(np.int64), a.near
        return None

    def put(self, seed, taken, open_, near, reads, answer):
        """taken, open_: as they stood at the triangles in reads, a boolean each."""
        a = Answer()
        a.reads = np.asarray(reads).astype(np.int32)
        a.taken = np.packbits(taken)
        a.open_ = None if open_ is None or not open_.any() else np.packbits(open_)
        a.near = near
        a.packed = pickle.dumps(answer, protocol=5)
        a.size = a.reads.nbytes + 2 * a.taken.nbytes + len(a.packed) + 500
        row = self.of.setdefault(seed, [])
        row.append(a)
        _bytes[0] += a.size
        counted("put")
        if len(row) > VARIANTS:
            _bytes[0] -= row.pop(0).size
        while _bytes[0] > KEEP_BYTES and len(_kept) > 1:
            _, old = _kept.popitem(last=False)
            _bytes[0] -= sum(x.size for r in old.values() for x in r)


def _same_open(kept, now):
    """(no open patches at all, and none among what the seed read, are the same to it)"""
    if now is None or not now.any():
        return kept is None
    return kept is not None and np.array_equal(np.packbits(now), kept)


def _same_axes(x, y):
    x, y = x or [], y or []
    return len(x) == len(y) and all(p[0] == q[0] and np.array_equal(p[1], q[1]) and np.array_equal(p[2], q[2]) for p, q in zip(x, y))


def size():
    """bytes kept now"""
    return _bytes[0]


def forget():
    """A conversion has ended (merged.convert_file)."""
    _kept.clear()
    _bytes[0] = 0
