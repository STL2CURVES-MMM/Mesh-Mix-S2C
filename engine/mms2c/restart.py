"""The off-ramp: leaving a run whose work won't be used, for the run that will be (2026-12-26).


A *run* is one go at a piece of work: a part (merged.convert_file), or anything else entered through run(). A step that
finds something which means that this run's result will not be used calls

    restart.leave("why, in plain words", name=value,...)

and the run ends there. It starts again at once with what was found: each name=value is a *need*, which the step that
decides the matter reads with restart.asked(name). What was made before and doesn't depend on the need is taken up instead
of made again (stages.Ahead, whose BLIND says for each kept stage which needs it doesn't depend on; a need it doesn't name
is taken to touch everything, so a new one is slow at worst, never wrong). The user is told what was found, that the part
starts again, and what is kept.

A new user of it writes, then: the leave() call where the finding is made; asked() where the run decides by it; and, if the
kept stages don't depend on it, its name in stages.BLIND.

leave() comes back, with False, where there is no run to leave, where the run was already made with just that need (leaving
would make the same run again), and after MOST restarts. The step then goes on as it would without an off-ramp, so nothing
can go round in circles. In a worker process there is never a run to leave.

Where several parts are converted at a time, each in a process of its own, a finding in one can end another's run:
restart.tell(kind, value) hands it to the process that started them, whose rule for that kind (merged.RULES) says which
parts in work it makes useless (merged._parts_in_processes ends them and starts them again).

Leave is not an Exception, so none of the engine's many handlers of failed geometry takes it for a failure."""
import contextlib
import os
import pickle

ON = os.environ.get("DESIGN_OFFRAMP") == "1"    # standing on
MOST = 3            # restarts of one run, at most: a finding each, and the fourth goes on as without an off-ramp

_runs = []          # the runs this process is in, outermost first
TOLD = [None]       # where tell() hands a finding: a function (kind, value), set in a part's own process (merged._part_process)


class Leave(BaseException):
    def __init__(self, run, why, needs):
        super().__init__(why)
        self.run, self.why, self.needs = run, why, needs


class _Run:
    def __init__(self, level, needs):
        self.level, self.needs, self.times = level, dict(needs), 0


def _same(a, b):
    try:
        return pickle.dumps(a) == pickle.dumps(b)
    except Exception:       # not engine work: (a need that can't be compared is taken for a new one; MOST still holds)
        return False


def run(level, work, report, kept=None, before_again=None):
    """work(), and again each time a step in it leaves this run (leave). level: its name ("part"), for the steps that say
    which run they leave. kept(needs): what is taken up by a run with these needs, in words, for the user.
    before_again(): what must be cleared of the run that was left (its worker processes)."""
    if not ON:
        return work()
    this = _Run(level, {})
    with _once(report, this):
        return _goes(this, level, work, report, kept, before_again)


@contextlib.contextmanager
def _once(report, this):
    """A run started again reads the same mesh and would give the same warnings: each is given once."""
    warn, given = report.warn, set()

    def once(message):
        if not (this.times and message in given):
            given.add(message)
            warn(message)
    report.warn = once
    try:
        yield
    finally:
        del report.warn


def _goes(this, level, work, report, kept, before_again):
    while True:
        depth = len(_runs)
        _runs.append(this)
        try:
            return work()
        except Leave as e:
            if e.run is not this:
                raise
            this.needs.update(e.needs)
            this.times += 1
            why = e.why
        finally:
            del _runs[depth:]
        if before_again is not None:
            before_again()
        held = kept(this.needs) if kept is not None else []
        report.log(f"{why}. What is being made now would not be used, so this {level} is stopped here and started again "
                   "with that known" + (f"; {' and '.join(held)} are kept" if held else ""))


def leave(why, level=None, **needs):
    """End the run in hand (level: the innermost of that name) and start it again with these needs (see above). Comes
    back, with False, if there is nothing to leave or nothing would change."""
    if not ON:
        return False
    for this in reversed(_runs):
        if level is not None and this.level != level:
            continue
        if this.times >= MOST or all(k in this.needs and _same(this.needs[k], v) for k, v in needs.items()):
            return False
        raise Leave(this, why, needs)
    return False


def asked(name, default=None):
    """What the run in hand was asked to be made with, or default."""
    for this in reversed(_runs):
        if name in this.needs:
            return this.needs[name]
    return default


def needs():
    """Every need of the runs in hand, the innermost's value where two name the same."""
    out = {}
    for this in _runs:
        out.update(this.needs)
    return out


def tell(kind, value):
    """Hand a finding that may matter to other parts to the process that started this one, if any did."""
    if ON and TOLD[0] is not None:
        TOLD[0](kind, value)
