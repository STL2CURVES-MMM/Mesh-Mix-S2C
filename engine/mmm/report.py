"""Progress / log reporting.

Part of Manifold Mesh Mix (c) 2026 Tuna-The-First and Claude, AGPL-3.0, commit 4cf72ea.
Modified 2026-10-25 for the stl2curves merged engine: JSON events carry their time ("t").
Modified 2026-12-30: the engine's own figures are marked in the log ("own"), and tell_engine says once a run which engine is at work.

The macOS app runs the engine as a subprocess and reads one JSON object per
line from stdout. When run by hand, messages are printed as plain text.
"""
import json
import re
import sys
import time

# Log lines that are the engine's own figures, not sentences for the user: they begin with a step's code word (TIER1, STATED), or give a file's or a body's reading.
# They stay as they are, for whoever reads a report, and their events say "own": true, so that an app can set them apart
OWN = re.compile(r"[A-Z][A-Z0-9_]{4,}\b|The case: |Body \d+(?: \(.*?\))?: (?:origin|exporter|precision|content|mesh|undecided|not read|chords sag)\b")


class Reporter:
    engine_told = False     # (tell_engine)

    def __init__(self, json_mode=False, quiet=False, stream=None):
        self.json_mode = json_mode
        self.stream = stream or sys.stdout
        self.quiet = quiet
        self.t0 = time.time()
        self._stage = ""
        self._lo = 0.0
        self._hi = 1.0
        self._last_emit = 0.0

    def _emit(self, obj):
        if self.json_mode:
            # (seconds since the start, for timing the stages: stl2curves merged engine)
            obj.setdefault("t", round(time.time() - self.t0, 2))
            self.stream.write(json.dumps(obj) + "\n")
            self.stream.flush()
        elif not self.quiet:
            kind = obj.get("event")
            if kind == "stage":
                print(f"[{time.time() - self.t0:7.2f}s] {obj['stage']}", flush=True)
            elif kind == "log":
                print(f"           {obj['message']}", flush=True)
            elif kind == "warning":
                print(f"  WARNING  {obj['message']}", flush=True)

    def stage(self, name, lo, hi):
        """Start a stage that covers the [lo, hi] slice of overall progress."""
        self._stage, self._lo, self._hi = name, lo, hi
        self._p = lo
        self._emit({"event": "stage", "stage": name, "progress": lo})

    _p = 0.0

    def note(self, name):
        """Say what the current stage is doing now (progress stays where it
        is): a check of the result, a second check, another method."""
        self._stage = name
        self._emit({"event": "stage", "stage": name, "progress": self._p})

    # Nested progress: section(a, b) narrows the slice that step() calls
    # share to [a, b] of the current one, so a routine can report its steps
    # without knowing where it sits in the whole job.
    _window = (0.0, 1.0)

    def section(self, a, b):
        rep = self

        class _Section:
            def __enter__(self):
                lo, hi = rep._window
                self.saved = rep._window
                rep._window = (lo + a * (hi - lo), lo + b * (hi - lo))
                return rep

            def __exit__(self, *exc):
                rep._window = self.saved
                return False

        return _Section()

    def step(self, name, a, b):
        """A stage covering [a, b] of the current section."""
        lo, hi = self._window
        self.stage(name, lo + a * (hi - lo), lo + b * (hi - lo))

    def progress(self, frac):
        """Fractional progress within the current stage (rate limited)."""
        now = time.time()
        if now - self._last_emit < 0.1 and frac < 1.0:
            return
        self._last_emit = now
        p = self._lo + (self._hi - self._lo) * max(0.0, min(1.0, frac))
        self._p = max(self._p, p)
        if self.json_mode:
            self._emit({"event": "progress", "stage": self._stage, "progress": p})

    def log(self, message):
        self._emit({"event": "log", "message": message, **({"own": True} if OWN.match(str(message)) else {})})

    def warn(self, message):
        self._emit({"event": "warning", "message": message})

    def result(self, data):
        self._emit({"event": "result", **data})

    def suits(self, preset):
        """Which preset suits the file just read, by Auto's own judgement (cli inspect --suits). Comes after the result."""
        self._emit({"event": "suits", "preset": preset})

    def part(self, data):
        """One part of a split conversion is finished (its STEP is written)."""
        self._emit({"event": "part", **data})
        if not self.json_mode and not self.quiet:
            print(f"           Part {data.get('name')}: {data.get('output')}", flush=True)

    def error(self, message, reason=None, details=None):
        """message: what went wrong; reason: why, in plain words; details:
        technical information for a bug report."""
        ev = {"event": "error", "message": message}
        if reason:
            ev["reason"] = reason
        if details:
            ev["details"] = details
        self._emit(ev)


NULL = Reporter(json_mode=False, quiet=True)


def tell_engine(report):
    """The log's first line, whatever the preset: the engine's version and the commit it was built from, so that a report shows which build made a file. Once a run:
    the parts of a split project, and a part converted a second time or without its threads, don't say it again."""
    if getattr(report, "engine_told", False):
        return
    report.engine_told = True
    from . import __version__, build_id

    b = build_id()
    report.log(f"Engine {__version__}" + (f" (build {b})" if b else ""))
