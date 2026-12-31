"""What a conversion is doing now, for the studio's page: a long analysis otherwise
looks hung (a threaded part spent half an hour in one step, with nothing to show for
it). The pipeline names each step as it starts; the studio's page asks for it while it
waits. Only the main process reports (workers only help within a step).

A step that may fail without costing the others goes through alone(), which says so here and
puts what stands without it in its place.
"""
import time

from mmm import faults

_now = {"step": "", "since": 0.0, "within": ""}
_listener = None


def listen(tell):
    """tell(text) hears each step as it starts, for what shows steps rather than asking; None stops it."""
    global _listener
    _listener = tell


def step(text):
    """The conversion is now doing this (plain words, e.g. "finding screw threads")."""
    _now["step"], _now["since"] = text, time.time()
    if _listener is not None:
        _listener(current()[0])


def within(text):
    """Steps from now on are part of this (e.g. "body 2 of 5"); "" for none."""
    _now["within"] = text


def current():
    """(what it is doing, seconds since that started), or ("", 0) before anything."""
    if not _now["step"]:
        return "", 0.0
    text = f"{_now['within']}: {_now['step']}" if _now["within"] else _now["step"]
    return text, time.time() - _now["since"]


def alone(what, run, instead):
    """run(), or instead() where it fails: the failure of one area, or of one step over all of them, costs that and not
    every feature found so far (2026-12-24: one facet that two pipes had both taken ended a test part 2's whole feature
    finding after 677 s). `what` names the work, in plain words ("fitting one freeform area"). A programming error is
    still recorded, told to the user and raised in strict mode (faults.caught); running out of memory is passed on."""
    try:
        return run()
    except MemoryError:
        raise
    except Exception as e:
        faults.caught(e, 2)         # (written down as caught by the step that asked, not here)
        step(f"{what} didn't work and is left out ({type(e).__name__}: {e})")
        return instead()
