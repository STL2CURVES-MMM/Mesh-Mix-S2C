"""A saved analysis gives back each body's thread answer when it is taken up (convert._threads_said / _threads_put, 12-23).
features._thread_answer writes the thread pass's answer into the content reading of the body's tray while analyze runs; a
run that took the analysis up from its saved stage skipped that, so its report lacked the answer and the segment stage's key,
which holds the tray, never matched the run that saved it (cause 2)."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import mms2c  # noqa: E402,F401  (first: the engine's own BLAS kernel)
from mms2c import convert, features, route  # noqa: E402


class _Hook:
    """An analyze hook as merged's: a `trays` slot, one tray a body."""
    def __init__(self, trays):
        self.trays = trays


def _tray(content=None):
    readings = {"content": content} if content is not None else {}
    return route.Tray(route.Case("body", "body 1", readings), route.REGISTRY)


def _answer(hook, i, motions, found):
    """What features._thread_answer leaves in body i's tray."""
    before = route._NOW[0]
    route._NOW[0] = hook.trays[i]
    try:
        features._thread_answer(motions, found)
    finally:
        route._NOW[0] = before


def test_the_answers_said_come_back_into_a_fresh_run_s_trays():
    made = _Hook([_tray(route.Reading("mostly flat", "flat 0.84 of the area", data={"flat_share": 0.84})), _tray()])
    _answer(made, 0, 0, 0)
    _answer(made, 1, 3, 2)
    said = convert._threads_said(made, 2)
    assert said == [{"value": "no thread", "motions": 0, "found": 0}, {"value": "threads: 2", "motions": 3, "found": 2}]
    # a later run takes the analysis up: its trays are made afresh, without the answers
    taken = _Hook([_tray(route.Reading("mostly flat", "flat 0.84 of the area", data={"flat_share": 0.84})), _tray()])
    assert convert._threads_said(taken, 2) == [None, None]
    convert._threads_put(taken, said)
    for a, b in zip(made.trays, taken.trays):
        assert a.case.reading("content") == b.case.reading("content")
    # the content's other data stays as it was
    assert taken.trays[0].case.reading("content").data["flat_share"] == 0.84


def test_no_answer_and_no_tray_change_nothing():
    taken = _Hook([_tray(route.Reading("mostly flat", data={"flat_share": 0.5}))])
    before = taken.trays[0].case
    convert._threads_put(taken, [None])
    assert taken.trays[0].case == before
    convert._threads_put(None, [{"value": "no thread", "motions": 0, "found": 0}])     # no hook: nothing to give back
    assert convert._threads_said(None, 2) == [None, None]
