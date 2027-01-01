"""Saved stages of a conversion, for trying out changes quickly (a development aid).

With the environment variable MM_S2C_CACHE set to a folder, a conversion saves what
each of its first stages hands on, and a later conversion of the same file with the same
options takes it up from there instead of working it out again:

  mesh      the mended (and thinned) mesh, split into bodies
  analysis  the features found on each body, sized and snapped
  blends    with pipes, freeform surfaces and smooth blends added
  segment   MMM's segmentation of each shell (merged.seeded_segmenter, or build_cad_shell's
            own when it is handed none): the Segmenter the build starts from

Each saved stage is keyed to the input file's bytes, the options, the environment's
switches (switches(): every DESIGN_*, EFF_*, MMM_* and MM_S2C_* setting, MM_S2C_TRY
among them) and the source of the code that produces it (and everything before it), so a
stale one is never used: change build.py and all three are reused, blends.py the first two,
features.py only the mesh. The building, sewing and checking that follow are always run.

The switches were missing from the key until 2026-12-22: a run with a front-end DESIGN_*
switch on silently took the saved stages of a run with it off. All of them are in every
stage's key now, whether or not that stage reads them: one too many only costs working the
stage out again, one too few hands on another setting's result.

The segment stage (2026-12-22) is keyed more narrowly, so that a
change to the build alone, its code in mmm/cad.py or a switch only the build reads, takes the
segmentation up instead of making it again (twenty minutes on the ring): on the input's bytes
and the options (not the front end's code or switches: what they make of the input reaches
the segmentation as the shell, the seeds and module values, all in the key by value), the
shell and the seeds as values, the source of the code segmenting can reach, the switches that
code reads (with the route's instruments it asks about, and the BLAS library's settings), the
values of the module-level names it reads, and the versions of Python, numpy, scipy and
OpenCascade (_Segment, stagekey.py). Before it is saved it is checked: every piece of this
package's code that ran, and every module first imported while it ran, must lie in that
closure (watched with sys.monitoring, Python 3.12 or later), its input must be unchanged but
for attributes it added to objects of it (the marks, below), and no programming error caught;
otherwise it isn't saved, and says why (naming the first field of its input it changed). The
switches its code reads are asked again after it ran (a module it imported can register a route
instrument) and kept, and a run that would take it up with any of them otherwise makes it again.
What it hands on besides the Segmenter is put back when taken up: the module-level values it
changed, what it said to the report and printed, the modules it imported, and the marks.

The marks (2026-12-23): segmenting marks the seed surfaces it holds to
the mesh's corners (prim.exact, prim.loose_x: Segmenter._claim_locked), and until then every
segmentation of a part with our features was refused as having changed its input, so none was
ever saved. Those surfaces are the segmentation's regions' own, which the build reads the marks
from, and a take-up connects the regions to the live seeds; so the key stays the input as it was
before segmenting, the marks are saved by value, and a take-up sets them on the live seeds and
checks the input then digests as segmenting left it (_Segment._marks, _put_marks).

What each stage did is said in one line of the output, in a grammar the results store reads into a run's label
(2026-12-23): `stages: <stage> <taken up|saved|missed> (<file, or for missed the reason>)`,
one line per action (a stage of several bodies gives several), the stage's key in the file's name NAME.<stage>.<KEY>.pkl.
What else there is to say (marks set, a save refused, which part of the key changed) goes on lines that start
`stages note: `. A refused save prints no `saved` line. Nothing is printed with MM_S2C_CACHE unset.

The front stages' key holds the input, the options, every switch, the source of the modules listed in STAGES, a
digest of the whole engine copy (_engine: every source file of the package and the library versions), so a front stage
is taken up only by the copy that saved it: the list doesn't name everything a stage calls; and every module constant
of the package (an UPPERCASE name, the convention for tunable constants) as it stands when the conversion starts (_constants), so a constant set at run time without changing
the code (the store's SCONV_OVERRIDES) makes it missed, with the names said. The segment's key is the
code it can reach and the values it reads (stagekey), so a segmentation saved by another copy is taken up when all of
that is the same, which is what lets a change to the build be tried without segmenting again.

Known holes, none of which can make a stale segmentation look fresh except as said: code that
runs only in the worker processes is in the closure by the static reading alone (the main
process runs the same functions, but isn't made to), and the workers read the environment as
it was when the pool started; objects reached from a module value only through containers are
read back as copies; what segmenting prints from the worker processes, and Python's warnings,
are not printed again; the workers' pool, the faults recorder, progress, the report and the
mesher's guard (stagekey.EXEMPT) are outside the key by design. A module value the segmentation
reads that the front end left otherwise (a memo filled, a module imported or not) changes the
key: a run whose front stages were taken up can miss a segmentation saved by one that made
them, once, and then saves its own.
"""

import collections
import copy
import hashlib
import importlib
import inspect
import io
import json
import os
import pickle
import re
import sys
import types
from pathlib import Path

from . import restart
from mmm import faults

FOLDER = None       # (a development aid, off here: its keys look for mmm inside this package, and in this repository it lies beside it, so they
                    # would miss its changes and take up a stale stage. Where it lies inside: os.environ.get("MM_S2C_CACHE"))

# what each stage's result depends on, besides what the stages before it depend on:
# modules of this package (their whole source) or (module, function) for single functions
STAGES = {
    "mesh": ["repair", "simplify", "bodies", "read3mf", ("features", "load_stl"), ("features", "grid_noise"),
             ("convert", "_repair_parts")],
    # (every module the analysis's results depend on: screws.py finds the threads threads.py builds, and was left out, so a change
    # to the thread finder alone would have reused a stale analysis; it reads its allowance from MMM's fidelity check)
    "analysis": ["features", "fillets", "threads", "screws", "sizing", "symmetry", "accuracy", "mmm.fidelity",
                 ("mmm.pipeline", "auto_tolerance")],
    "blends": ["blends", "pipes", "freeform", "extrude"],
}
ORDER = list(STAGES)
TRANSIENT = ("shared_as",)      # (a handle on a worker processes' copy: not to be kept)
# environment settings in every stage's key: each name with one of these beginnings (the engine's switches, and the BLAS
# library's threads and kernel, which can change the last digits of a fit)
SWITCH_PREFIXES = ("DESIGN_", "EFF_", "MMM_", "MM_S2C_", "OPENBLAS_", "OMP_", "MKL_")
BLAS_PREFIXES = ("OPENBLAS_", "OMP_", "MKL_")   # of those, the BLAS library's own (in the segment stage's key too)
STANDING_MARK = "MM_S2C_STANDING_SET"       # route.STANDING_MARK: the switches STANDING set, not the user
# names with those beginnings that are a run's own files, never a setting (each run makes its own: in the key, no stage
# would ever be taken up again)
NOT_SWITCHES = frozenset({"MM_S2C_CACHE", "MM_S2C_FAULTS_FILE", "MM_S2C_FAULT_AUDIT",
                          "MM_S2C_FLATNET_FILE"})
FRONT = [None]      # (the input's name, a digest of its bytes and options), set by this conversion's Cache, or None
SEGMENT_FORMAT = 2  # the saved segmentation's layout (in its key, so a new layout never reads an old file)
# (2, 2026-12-23: with the marks segmenting leaves on its input, and the input's digests as it left it)
SAID = ("log", "warn", "error", "stage", "note", "step")    # report calls a segmentation taken up says again


def switches(environ=None):
    """The environment's switches, as sorted (name, value) pairs: what a stage's key carries of the environment."""
    env = os.environ if environ is None else environ
    return tuple(sorted((k, v) for k, v in env.items() if k.startswith(SWITCH_PREFIXES) and k not in NOT_SWITCHES))


_ENGINE = [None]    # (this engine copy's digest, made once: _engine)


def _engine():
    """A digest of this engine copy: every source file of the package, by its path and bytes, and the versions of Python,
    numpy, scipy and OpenCascade. It is in each front stage's key, whose module list (STAGES) doesn't name everything a
    stage calls: a front stage saved by another copy is then missed, never taken up stale."""
    if _ENGINE[0] is None:
        root = Path(__file__).resolve().parent
        h = hashlib.sha256()
        for p in sorted(root.rglob("*.py")):
            h.update(p.relative_to(root).as_posix().encode() + b"\0" + p.read_bytes() + b"\0")
        h.update(repr(_versions()).encode())
        _ENGINE[0] = h.hexdigest()[:24]
    return _ENGINE[0]


def _constant(v):
    """Whether a module value is a constant a run can be tuned by: a number, a string, a bool, None, or a tuple or frozenset
    of them. Lists, dicts and objects are left out: a run fills some of them as it goes (memos), and keyed they would make
    every stage missed."""
    if v is None or isinstance(v, (bool, int, float, complex, str, bytes)):
        return True
    return isinstance(v, (tuple, frozenset)) and all(_constant(x) for x in v)


def _constant_text(v):
    if isinstance(v, frozenset):
        return "frozenset(" + ", ".join(sorted(_constant_text(x) for x in v)) + ")"
    if isinstance(v, tuple):
        return "(" + ", ".join(_constant_text(x) for x in v) + ")"
    return f"{type(v).__name__}:{v!r}"


# a module constant's name, by the project's convention for tunable constants (UPPERCASE at the top of a module): a lower-case
# or private module value is a run's own state (merged._job, a Windows job handle, differs in every process)
TUNABLE = re.compile(r"^[A-Z][A-Z0-9_]*$")


def _constants():
    """{module.NAME: value as text} for every module-level constant (_constant, named as TUNABLE) of this package's
    modules loaded now, but the exempt ones (stagekey.EXEMPT: the worker pool, whose size is the machine's, progress, the report, the saved
    stages themselves). It is in each front stage's key (2026-12-23): a constant set at run time
    without changing the code, as the store's SCONV_OVERRIDES sets one, makes the stage missed, never taken up stale. A
    module imported later than the key is made is not in it; one the run imports to set a constant is."""
    from .stagekey import EXEMPT
    package = __package__
    out = {}
    for modname in sorted(m for m in list(sys.modules) if m.startswith(package + ".") and m not in EXEMPT):
        mod = sys.modules.get(modname)
        if mod is None:
            continue
        short = modname[len(package) + 1:]
        for k, v in list(vars(mod).items()):
            if not front_keyed(short, k, v):
                out[f"{short}.{k}"] = _constant_text(v)
    return out


def front_keyed(module, name, value):
    """Why a front stage's key would not see module.name holding value, or "" when it would. THE rule _constants keys by,
    and the one the store's sconv refuses an override by while MM_S2C_CACHE is on (front_sees), so the two can't
    drift apart (2026-12-23). module: its name inside the package ("features", "mmm.fidelity")."""
    from .stagekey import EXEMPT
    if f"{__package__}.{module}" in EXEMPT:
        return f"{module} is a module the stages' keys leave out (stagekey.EXEMPT)"
    if not TUNABLE.match(name):
        return f"{name} is not an UPPERCASE name (a lower-case or private module value is a run's own state)"
    if not _constant(value):
        return (f"{module}.{name} holds a {type(value).__name__}, not a number, string, bool or None, or a tuple or "
                f"frozenset of them")
    return ""


def front_sees(override):
    """For one override as the store's SCONV_OVERRIDES names it ("features.TOL", or "features.TOL=0.0005"): "" when a
    front stage's key sees it set at run time, else why not. The module is imported and the name looked up as the
    override runner does; the value it holds now is the one judged (the runner keeps its type)."""
    name = override.split("=", 1)[0].strip()
    module, _, attr = name.rpartition(".")
    if not module:
        return f"{name} names no module"
    try:
        mod = importlib.import_module(f"{__package__}.{module}")
    except ImportError as e:
        return f"no module {module} ({type(e).__name__})"
    if not hasattr(mod, attr):
        return f"{module} has no {attr}"
    return front_keyed(module, attr, getattr(mod, attr))


def sees_main(argv):
    """python -E -s -m stl2curves.stages OVERRIDES...: each override (sconv's form, "a.B=1,c.D=2", in one argument or
    several) on a line of its own, "seen" or "not seen: why". Exit code 0 when the front key sees every one, 1 otherwise:
    the store's sconv refuses the run while MM_S2C_CACHE is on. Run it in the engine copy the run uses."""
    names = [x for a in argv for x in a.split(",") if x.strip() and x.strip() != "-"]
    bad = 0
    for item in names:
        why = front_sees(item)
        print(f"{item.split('=', 1)[0].strip()}: " + ("seen" if not why else f"not seen: {why}"), flush=True)
        bad += bool(why)
    return 1 if bad else 0


def _source(item):
    package = __name__.rsplit(".", 1)[0]
    try:
        if isinstance(item, tuple):
            module = sys.modules.get(f"{package}.{item[0]}") or __import__(f"{package}.{item[0]}", fromlist=["_"])
            return inspect.getsource(getattr(module, item[1]))
        module = sys.modules.get(f"{package}.{item}") or __import__(f"{package}.{item}", fromlist=["_"])
        return Path(module.__file__).read_text(encoding="utf-8")
    except (OSError, TypeError):
        # (a built app has no source files; its code can't change between two of its
        # runs, so the program itself stands for the code: the merged engine and our own
        # run alongside it, which takes its stages up again, are the same program)
        return f"{item} {sys.executable} {os.path.getmtime(sys.executable)}"


# What each kept stage of a part (Ahead) does not depend on, of the needs a run can be started again with (restart.py). A
# need not named here is part of the stage's key, so the stage is made again for it: slow at worst, never another run's.
BLIND = {
    "mesh": ("evidence",),          # (the units rule acts on radii: after the mesh and the features are made)
    "features": ("evidence",),
}
KEPT_WORDS = {"mesh": "its mended mesh", "features": "its features"}      # (for the user: restart.run)


class Halt(BaseException):
    """The front of a split project's part has been read as far as asked (Ahead): the conversion ends here, on purpose. Not
    an Exception, so that no handler of a front that failed takes it for a failure."""


class Ahead:
    """What the front of a part found, kept on disk for another go at the same part. Two users: the off-ramp (restart.py;
    keep=True: every run saves what it makes, and one started again takes up what its new needs don't touch, BLIND); and
    the two rounds over the parts of a split 3MF project (DESIGN_PARTS_FRONTS_FIRST; merged._read_first). In the first (reading=True) the part's conversion runs until its rims are read,
    saves what it has here, leaves its evidence of the file's units in `rows` and stops (Halt). In the second it takes that
    up and goes on, with every part's evidence known. Two things are kept: the mended mesh split into bodies ("mesh") and
    each body's features before any radius is set ("features").
    Each is named by a digest of all that went into it (the file's bytes or the points and triangles, and the options), so
    a second round that came to another mesh would find nothing and work it out again: never another's. The engine and its
    switches are not in the name, as they are in Cache's: the folder is the run's own, and deleted with it. What can't be
    saved or read back is worked out again too: the same file, later."""

    def __init__(self, folder, reading, keep=False):
        self.folder, self.reading, self.keep, self.rows, self.has = Path(folder), reading, keep, None, set()

    def _file(self, stage, what):
        h = hashlib.sha256()

        def add(x):
            if isinstance(x, (list, tuple)):
                h.update(f"[{len(x)}".encode())
                for y in x:
                    add(y)
            elif hasattr(x, "tobytes"):
                h.update(f"{x.dtype.str}{x.shape}".encode())
                h.update(x.tobytes())
            else:
                h.update(repr(x).encode() + b";")
        add(what)
        add(sorted((k, pickle.dumps(v)) for k, v in restart.needs().items() if k not in BLIND.get(stage, ())))
        return self.folder / f"{stage}.{h.hexdigest()[:24]}.pkl"

    def load(self, stage, *what):
        """What the first round saved of a stage made from the same things, or None."""
        if self.reading:
            return None
        try:
            with open(self._file(stage, what), "rb") as f:
                got = pickle.load(f)
            self.has.add(stage)
            return got
        except FileNotFoundError:
            return None
        except Exception as e:
            faults.caught(e)
            return None

    def save(self, stage, value, *what, meshes=()):
        """Keep a stage's result, in the first round or for a run started again (meshes: as in Cache.save)."""
        if not (self.reading or self.keep):
            return
        held = [(m, {k: m.__dict__.pop(k) for k in TRANSIENT if k in m.__dict__}) for m in meshes]
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            tmp = self._file(stage, what).with_suffix(".tmp")
            with open(tmp, "wb") as f:
                pickle.dump(value, f, protocol=pickle.HIGHEST_PROTOCOL)
            os.replace(tmp, self._file(stage, what))
            self.has.add(stage)
        except Exception as e:      # (a full disk: the second round works it out again)
            faults.caught(e)
        finally:
            for m, kept in held:
                m.__dict__.update(kept)


    def words(self, needs):
        """What a run with these needs takes up, in words."""
        return [KEPT_WORDS[s] for s in KEPT_WORDS if s in self.has and set(needs) <= set(BLIND.get(s, ()))]


AHEAD = [None]      # the Ahead of the part this process is converting, or None (merged sets it round each part's conversion)


class Cache:
    """The saved stages of one conversion (a file and its options), or a no-op one."""

    def __init__(self, path, options):
        self.on = bool(FOLDER) and isinstance(path, (str, os.PathLike))
        FRONT[0] = None
        if not self.on:
            return
        self.folder = Path(FOLDER)
        self.folder.mkdir(parents=True, exist_ok=True)
        h = hashlib.sha256(Path(path).read_bytes())
        h.update(repr(options).encode())
        base = h.hexdigest()[:24]
        self.base = base
        self.switches = switches()
        h.update(repr(self.switches).encode())
        h.update(_engine().encode())
        # (the sources first: reading them imports the modules they name, whose constants are then in the key whether or
        # not the run had imported them yet)
        sources = {stage: [_source(item) for item in STAGES[stage]] for stage in ORDER}
        self.constants = _constants()
        h.update(repr(sorted(self.constants.items())).encode())
        self.keys = {}
        for stage in ORDER:
            for text in sources[stage]:
                h.update(text.encode())
            self.keys[stage] = h.copy().hexdigest()[:24]
        self.name = Path(path).stem
        # (the segment stage takes the input and options only: what the front end's code and switches make of them
        # reaches the segmentation as the shell, the seeds and module values, which its key holds by value; with
        # the whole front key there, a build switch tried would make it segment again)
        FRONT[0] = (self.name, base)

    def _file(self, stage):
        return self.folder / f"{self.name}.{stage}.{self.keys[stage]}.pkl"

    def load(self, stage):
        """The saved result of a stage, or None (said either way: _line)."""
        if not self.on:
            return None
        path = self._file(stage)
        if not path.exists():
            _line(stage, "missed", self._why_missed(stage))
            return None
        with open(path, "rb") as f:
            value = pickle.load(f)
        _line(stage, "taken up", path.name)
        return value

    def _why_missed(self, stage):
        """Why no saved stage matched, against the newest one saved for the same input and options (its.json)."""
        try:
            olds = sorted(self.folder.glob(f"{self.name}.{stage}.*.json"), key=lambda p: p.stat().st_mtime)
        except OSError:
            olds = []
        for p in reversed(olds):
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if d.get("base") != self.base:
                continue
            if d.get("engine") != _engine():
                return "another engine"
            was, now = dict(d.get("switches") or {}), dict(self.switches)
            ks = sorted(k for k in set(was) | set(now) if was.get(k) != now.get(k))
            if ks:
                return "the switches changed: " + ", ".join(ks[:8]) + (f" and {len(ks) - 8} more" if len(ks) > 8 else "")
            was, now = d.get("constants") or {}, self.constants
            ks = sorted(k for k in set(was) | set(now) if was.get(k) != now.get(k))
            if ks:
                return ("a module constant changed: " + ", ".join(ks[:8])
                        + (f" and {len(ks) - 8} more" if len(ks) > 8 else ""))
            return "the key changed"
        return "none saved yet"

    def save(self, stage, value, meshes=()):
        """Keep a stage's result (meshes: the Mesh objects in it, whose transient handles
        are left out of the copy), with what its key was made of beside it (.json: _why_missed)."""
        if not self.on:
            return
        held = [(m, {k: m.__dict__.pop(k) for k in TRANSIENT if k in m.__dict__}) for m in meshes]
        try:
            tmp = self._file(stage).with_suffix(".tmp")
            with open(tmp, "wb") as f:
                pickle.dump(value, f, protocol=pickle.HIGHEST_PROTOCOL)
            os.replace(tmp, self._file(stage))
        finally:
            for m, kept in held:
                m.__dict__.update(kept)
        side = self._file(stage).with_suffix(".json")
        tmp = side.with_suffix(".jtmp")
        tmp.write_text(json.dumps({"base": self.base, "engine": _engine(), "switches": dict(self.switches),
                                   "constants": self.constants}), encoding="utf-8")
        os.replace(tmp, side)
        _line(stage, "saved", self._file(stage).name)


# ---------------------------------------------------------------------------------------------------------------------
# The saved segmentation
# ---------------------------------------------------------------------------------------------------------------------


def segment(fn, shell, seeds, tol, more, report):
    """fn(shell, seeds, tol, more, report): one shell's segmentation by MMM's Segmenter, taken up from the one a run
    saved before when everything it depends on is as it was then (_Segment's key), else made, and saved when that can
    be done safely (_Segment.make). The callers (merged.seeded_segmenter, cad.build_cad_shell) call it only with
    FOLDER set; with it unset nothing here runs."""
    from . import stagekey
    try:
        stage = _Segment(fn, shell, seeds, tol, more)
    except stagekey.TooBig as e:
        _line("segment", "missed", f"what it depends on is too big to key: {e}")
        _note("segment not saved: what it depends on is too big to key")
        return fn(shell, seeds, tol, more, report)
    seg = stage.take_up(report)
    return seg if seg is not None else stage.make(report)


def _env_value(name, names):
    """A switch's value as the segment's key holds it. The standing mark (route.STANDING_MARK, the switches
    mms2c/__init__.py STANDING set rather than the user) is read only to ask whether an instrument's switch is in
    it (route.Tray.forced), and at the package's import: the key holds which of the switches its code reads are in it,
    so that a standing switch the user sets for the build alone doesn't make it segment again."""
    v = os.environ.get(name)
    if name == STANDING_MARK and v is not None:
        return ",".join(sorted(n for n in v.split(",") if n in names))
    return v


def _line(stage, action, what):
    """One stage action, in the grammar the results store reads (see the module's docstring):
    `stages: <stage> <taken up|saved|missed> (<file or reason>)`. (To the output, not the report: the report's log is the
    conversion's own, and is compared between runs.) Brackets in a reason stand for parentheses and commas for
    semicolons (the store splits joined actions on them), so the line parses."""
    what = str(what).replace("(", "[").replace(")", "]").replace(";", ",").replace("\n", " ")
    print(f"stages: {stage} {action} ({what})", flush=True)


def _note(message):
    """What else a stage has to say, on a line the store passes over."""
    print(f"stages note: {message}", flush=True)


def _sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


_ABSENT = "<absent from its module>"    # (the value keyed for a name the source reads that the module doesn't hold now)


def _read_values(closure):
    """{(module, name): value} for every module-level name the closure reads, and every class-level value of the
    classes it reaches (as (module, "Class.name"))."""
    from . import stagekey as K
    items = K.state_items()
    out = {key: items.get(key, _ABSENT) for key in closure.data if key not in K.ANSWERS}
    prefixes = collections.defaultdict(list)
    for m, cls in closure.classes:
        prefixes[m].append(cls + ".")
    for (m, n), v in items.items():
        if any(n.startswith(p) for p in prefixes.get(m, ())):
            out[(m, n)] = v
    return out


def _versions():
    from importlib import metadata
    out = [sys.version]
    for dist in ("numpy", "scipy", "cadquery-ocp"):
        try:
            out.append((dist, metadata.version(dist)))
        except metadata.PackageNotFoundError:
            out.append((dist, None))
    return out


def _rng_state():
    """The global random states (numpy's and Python's), for those loaded."""
    np = sys.modules.get("numpy")
    rnd = sys.modules.get("random")
    return (np.random.get_state() if np is not None else None, rnd.getstate() if rnd is not None else None)


class _Segment:
    """One shell's segmentation as a saved stage: its key, and taking it up or making and saving it.

    The key carries everything the segmentation depends on: the input's bytes and the options (FRONT), the shell and
    the seeds as values (stagekey.digest), the tolerance and fn's other numbers, the source of all the code fn can
    reach (stagekey.reach), the environment's value for every switch that code reads (_env_names: every switch, when
    it reads the environment by a name it works out), the values of every module-level name it reads and the
    class-level values of the classes it reaches, and the versions of Python, numpy, scipy and OpenCascade.

    What a segmentation hands on besides the Segmenter, and is put back when it is taken up: what it said to the
    report and printed (said and printed again), the module-level values it changed (left as it left them), the
    modules of this package it imported (imported again, in order), and the global random states if they moved."""

    def __init__(self, fn, shell, seeds, tol, more):
        from . import stagekey as K
        self.fn, self.shell, self.seeds_in, self.tol, self.more = fn, shell, seeds, tol, tuple(more)
        self.seeds = list(seeds)
        self.folder = Path(FOLDER)
        self.name = FRONT[0][0] if FRONT[0] else "shell"
        front = FRONT[0][1] if FRONT[0] else None
        # (each input walked once, recording: the walks are kept until the segmentation is made or taken up, to find
        # the marks segmenting adds to objects of its input, and the object a saved mark belongs on: _marks, _put_marks)
        self.walks = [K.walk(x, TRANSIENT, record=True) for x in (shell, self.seeds, self.more)]
        d_shell, d_seeds, d_more = (w.hexdigest() for w in self.walks)
        self.inputs = (d_shell, d_seeds, d_more)
        met = set().union(*(w.types for w in self.walks))
        opaque = sum((w.opaque for w in self.walks), collections.Counter())
        # (the closure from fn and from the classes and functions met in the inputs; the values it reads can hold
        # objects of more classes, so it is worked out again until none is new)
        seen, roots, classes = set(), [fn], set()
        while True:
            for t in met - seen:
                if isinstance(t, type):
                    classes.add((t.__module__, t.__qualname__))
                else:
                    roots.append(t)
            seen |= met
            closure = K.reach(roots, classes)
            # (12-23: a module the closure reaches is imported before its values are read. A run whose first stages were
            # taken up hadn't imported mmm.outline yet, which the front's own work imports; cause 2. Importing a module of this
            # package only reads switches into its constants; the segmentation imports it anyway.)
            for name in sorted(closure.modules):
                if name not in sys.modules and name.split(".")[0] == K.PACKAGE and name not in K.EXEMPT:
                    importlib.import_module(name)
            state = {}
            for key, v in _read_values(closure).items():
                d, t, o = K.digest(v, TRANSIENT)
                state[key] = d
                met, opaque = met | t, opaque + o
            if met <= seen:
                break
        self.closure = closure
        names = self._env_names()
        env = tuple(sorted((n, _env_value(n, names)) for n in names))
        self.parts = {
            "format": SEGMENT_FORMAT,
            "stage": f"{fn.__module__}.{fn.__qualname__}",
            "front": front,
            "shell": d_shell,
            "seeds": d_seeds,
            "numbers": f"{float(tol)!r} {d_more}",
            "code": closure.digest(),
            "env": _sha(repr(env)),
            "state": _sha(repr(sorted((f"{m}:{n}", d) for (m, n), d in state.items()))),
            "versions": repr(_versions()),
        }
        self.key = _sha(repr(sorted(self.parts.items())))[:24]
        self.path = self.folder / f"{self.name}.segment.{self.key}.pkl"
        self.detail = {
            "parts": self.parts,
            "stage": self.parts["stage"],
            "triangles": int(len(shell.F)),
            "units": closure.unit_digests(),
            "env": dict(env),
            "env_every_switch": bool(closure.env_holes),
            "state": {f"{m}:{n}": d for (m, n), d in sorted(state.items())},
            "holes": [f"{m}:{u} line {line}: {what}" for m, u, line, what in closure.holes],
            "env_holes": [f"{m}:{u} line {line}: {what}" for m, u, line, what in closure.env_holes],
            "opaque": dict(opaque),
        }

    def _env_names(self):
        """The switches the closure's code reads: those it names; if it reaches Tray.forced, the switches of the route
        instruments it asks about (every switch the registry holds, when it asks about one by a name it works out or
        one whose switch can't be found); and every switch if it reads the environment by a name it works out. The
        registry grows as modules are imported, which can come while segmenting, so this is asked again after the run
        and checked on take-up (make, take_up)."""
        from . import stagekey as K
        names = set(self.closure.env)
        if (f"{K.PACKAGE}.route", "Tray.forced") in self.closure.units:
            found, unknown = K.instrument_switches(self.closure.instruments)
            names |= found
            if self.closure.instrument_holes or unknown:
                names |= K.instrument_switches()[0]
        if self.closure.env_holes:
            names |= {k for k, _ in switches()}
        # (the BLAS library's threads and kernel, read by numpy and the library, not by this package: they can change
        # the last digits of a fit)
        names |= {k for k, _ in switches() if k.startswith(BLAS_PREFIXES)}
        return names

    # --- taking it up -------------------------------------------------------------------------------------------------

    def take_up(self, report):
        """The saved segmentation, with everything as the run that saved it left it; None when there is none or it
        can't be used as it is (nothing has been changed then, but this package's modules it imported, which the
        segmentation would import anyway)."""
        if not self.path.exists():
            self._why_missed()
            return None
        try:
            with open(self.path, "rb") as f:
                meta = pickle.load(f)
                if meta.get("format") != SEGMENT_FORMAT or meta.get("key") != self.key:
                    raise ValueError("written in another layout, or under another key")
                # (the switches as they were when it was made, as many as the registry held then: a module the
                # segmentation imported can register an instrument whose switch the key, made before, couldn't name)
                names = set(meta["env_after"])
                for name, was in sorted(meta["env_after"].items()):
                    now = _env_value(name, names)
                    if now != was:
                        _line("segment", "missed", f"it was made with {name}={was!r}, and it is {now!r} now")
                        return None
                for name in meta["modules"]:
                    importlib.import_module(name)
                payload = _Unpickler(f, self, report).load()
        except (pickle.UnpicklingError, EOFError, AttributeError, ImportError, IndexError, KeyError, TypeError,
                ValueError, OSError) as e:
            _line("segment", "missed", f"{self.path.name} can't be read: {type(e).__name__}: {e}")
            return None
        todo, why = self._to_put_back(meta, payload)
        if why:
            _line("segment", "missed", why)
            return None
        # (the marks before the module values: a take-up the marks refuse has changed nothing yet)
        why = self._put_marks(meta, payload)
        if why:
            _line("segment", "missed", why)
            return None
        for key, how, value in todo:
            _put_back(key, how, value)
        rng = payload.get("rng")
        if rng is not None:
            if rng[0] is not None:
                sys.modules["numpy"].random.set_state(rng[0])
            if rng[1] is not None:
                importlib.import_module("random").setstate(rng[1])
        if meta["stdout"]:
            sys.stdout.write(meta["stdout"])
            sys.stdout.flush()
        for name, a, k in meta["calls"]:
            getattr(report, name)(*a, **k)
        n = sum(len(a) for a in (payload.get("marks") or {}).values())
        _line("segment", "taken up", self.path.name)
        if n:
            _note(f"segment: {n} mark(s) set on its input as segmenting left them")
        return payload["seg"]

    def _to_put_back(self, meta, payload):
        """What to put back of the module-level values the segmentation changed, as (key, how, value); and why it
        can't be taken up, or None. A value already as the segmentation left it (an import made it so) is left."""
        from . import stagekey as K
        live = K.state_items()
        todo = []
        for key, (how, end) in meta["changed"].items():
            cur = live.get(key, _ABSENT)
            if cur is not _ABSENT and K.digest(cur, TRANSIENT)[0] == end:
                continue
            name = f"{key[0]}:{key[1]}"
            if key in payload["bound"]:
                value = payload["bound"][key]
                if K.digest(value, TRANSIENT)[0] != end:
                    return None, f"{name} wouldn't come back as the segmentation left it"
                todo.append((key, "bind", value))
            elif key in payload["contents"]:
                if cur is _ABSENT:
                    return None, f"{name} is missing"
                twin = _filled(cur, payload["contents"][key])
                if twin is None or K.digest(twin, TRANSIENT)[0] != end:
                    return None, f"{name} wouldn't come back as the segmentation left it"
                todo.append((key, "fill", payload["contents"][key]))
            else:
                return None, f"{name} was left changed, in a way that couldn't be kept and isn't so now"
        return todo, None

    def _why_missed(self):
        """Says which parts of the key changed against the newest segmentation saved for this name and shell (to the
        output only: a missed stage is made and saved as usual)."""
        try:
            olds = sorted(self.folder.glob(f"{self.name}.segment.*.json"), key=lambda p: p.stat().st_mtime)
        except OSError:
            return
        old = path = None
        for p in reversed(olds):
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if d.get("triangles") == self.detail["triangles"] and d.get("stage") == self.detail["stage"]:
                old, path = d, p
                break
        if old is None:
            _line("segment", "missed", "none saved yet")
            _note(f"segment: none saved yet for {self.name} ({self.detail['triangles']} triangles)")
            return
        diff = [k for k in self.parts if str(old.get("parts", {}).get(k)) != str(self.parts[k])]
        said = []
        for part, section in (("code", "units"), ("env", "env"), ("state", "state")):
            if part in diff:
                a, b = old.get(section, {}), self.detail[section]
                ks = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
                said.append(f"{part}: " + ", ".join(ks[:8]) + (f" and {len(ks) - 8} more" if len(ks) > 8 else ""))
        _line("segment", "missed", "the key changed in " + (", ".join(diff) or "nothing it records"))
        _note(f"segment: the key changed against {path.name} in " + (", ".join(diff) or "nothing it records")
              + ("; " + "; ".join(said) if said else ""))

    # --- making and saving it -----------------------------------------------------------------------------------------

    def make(self, report):
        """fn's segmentation, made now, and saved when everything checks: its input unchanged, no programming error
        caught on the way, every piece of this package's code that ran inside the closure the key was made from
        (sys.monitoring), and everything it hands on able to be kept."""
        from . import stagekey as K
        from mmm import faults
        try:
            before = _state_digests()
        except K.TooBig as e:
            _note(f"segment not saved: the modules' values are too big to compare ({e})")
            return self.fn(self.shell, self.seeds_in, self.tol, self.more, report)
        modules = set(sys.modules)
        found = len(faults._found)
        rng = K.digest(_rng_state())[0]
        tee = _Tee(sys.stdout)
        rec = _Recorder(report, tee)
        watch = _Monitor()
        watching = watch.start()
        sys.stdout = tee
        try:
            seg = self.fn(self.shell, self.seeds_in, self.tol, self.more, rec)
        finally:
            sys.stdout = tee.out
            watch.stop()
            rec.done, rec.tee = True, None
        names = self._env_names()
        self.env_after = {n: _env_value(n, names) for n in names}
        try:
            why = self._unsafe(before, found, watching, watch)
        except K.TooBig as e:
            why = f"the modules' values are too big to compare ({e})"
        if why:
            _note(f"segment not saved: {why}")
            return seg
        imported = [m for m in sys.modules if m not in modules and m.split(".")[0] == K.PACKAGE]
        moved = K.digest(_rng_state())[0] != rng
        try:
            unsaved = self._save(seg, rec, report, tee, imported, moved)
        except (pickle.PicklingError, TypeError, AttributeError, RecursionError, ValueError) as e:
            _note(f"segment not saved: it can't be kept ({type(e).__name__}: {e})"
                  + _where_unpicklable(seg, self, rec, report))
            return seg
        except OSError as e:
            _note(f"segment not saved: {type(e).__name__}: {e}")
            return seg
        n_marks = sum(len(a) for a in self.marks.values())
        names = ", ".join(sorted({n for a in self.marks.values() for n in a}))
        _line("segment", "saved", self.path.name)
        if unsaved:
            _note(f"segment: {len(unsaved)} module value(s) it changed couldn't be kept, and must come back by themselves "
                  f"when taken up: {', '.join(unsaved[:6])}")
        if n_marks:
            _note(f"segment: it leaves {n_marks} mark(s) on its input ({names}), set again when taken up")
        return seg

    def _unsafe(self, before, found, watching, watch):
        """Why this segmentation mustn't be saved, or None. Works out self.changed: the module-level values it changed,
        {(module, name): ("same" (changed in place) or "bound" (another object now), digest as it left them)}."""
        from . import stagekey as K
        from mmm import faults
        why = self._marks()
        if why:
            return why
        if len(faults._found) != found:
            return "a programming error was caught while segmenting"
        if not watching:
            return ("what runs can't be watched here (sys.monitoring needs Python 3.12 or later and a free tool id), so "
                    "the closure the key was made from can't be checked")
        outside = self._outside(watch.ran)
        if outside:
            return (f"code ran that the closure didn't reach ({len(outside)}): " + ", ".join(outside[:8])
                    + (" and more" if len(outside) > 8 else ""))
        after = K.state_items()
        gone = sorted(f"{m}:{n}" for m, n in set(before) - set(after))
        if gone:
            return "module values went while segmenting: " + ", ".join(gone[:8])
        self.changed = {}
        for key, v in after.items():
            d = K.digest(v, TRANSIENT)[0]
            b = before.get(key)
            if b is not None and b == (d, id(v)):
                continue
            same = b is not None and b[1] == id(v) and _fillable(v)
            self.changed[key] = ("same" if same else "bound", d)
        self.after = after
        return None

    # --- the marks it leaves on its input ----------------------------------------------------------------------------

    def _marks(self):
        """Why the input can't be kept as segmenting left it, or None; works out self.marks.

        Segmenting adds attributes to objects of its input: Segmenter._claim_locked marks each seed surface it holds
        to the mesh's corners with prim.exact (mmm/cad.py:1141) and, some, with prim.loose_x (:1062). Those surfaces
        are the segmentation's own regions' surfaces (merged._segment hands each seed's surface to its Region), and
        the build reads the marks there (regular.py's tidying, cad._chords_let_off); a take-up connects the regions to
        this run's live seeds (_Unpickler), so the marks must be set on the live seeds again (_put_marks), or the build
        would read none. An added attribute is a mark: kept by value (self.marks, {(input, memo number): {name:
        value}}) with the class of its object (self.mark_types), and the input as segmenting left it (self.inputs_after,
        the digests a take-up must arrive at). Anything else changed (a field's value, a field removed, an array
        written in place) still refuses, naming the first field that differs (_first_change).

        The input is walked once more here with the marks left out (a mark's value is not compared: it is new), and,
        only when there are marks, once more with them, for inputs_after."""
        from . import stagekey as K
        roots = (self.shell, self.seeds, self.more)
        marks, types, skip_of, seen = {}, {}, {}, set()
        for k, w in enumerate(self.walks):
            for i, obj, names in w.instances:
                if id(obj) in seen:
                    continue        # (an object in two inputs is marked once, where it was first met)
                seen.add(id(obj))
                left_out = TRANSIENT + tuple(K.lazy_attrs(obj))
                added = [a for a in vars(obj) if a not in names and a not in left_out]
                if added:
                    skip_of[id(obj)] = frozenset(added)
                    marks[(k, i)] = {a: vars(obj)[a] for a in added}
                    types[(k, i)] = K.type_name(type(obj))
        now = tuple(K.walk(x, TRANSIENT, skip_of).hexdigest() for x in roots)
        if now != self.inputs:
            return "segmenting changed its own input: " + self._first_change(roots, skip_of)
        self.marks, self.mark_types = marks, types
        self.inputs_after = tuple(K.walk(x, TRANSIENT).hexdigest() for x in roots) if marks else self.inputs
        return None

    def _first_change(self, roots, skip_of):
        """The first field of the input (in the order the key's walk met them) whose value segmenting changed, or that
        it removed: its path from the input (seeds[3][0].r), compared object by object with the walk made before. An
        object put in a field's place that digests the same as the one before is no change (an equal copy)."""
        from . import stagekey as K
        for k, (name, x) in enumerate(zip(("shell", "seeds", "more"), roots)):
            w0 = self.walks[k]
            w1 = K.walk(x, TRANSIENT, skip_of, record=True)
            if w1.hexdigest() == w0.hexdigest():
                continue

            def path(oid):
                parts = []
                while oid in w0.links:
                    oid, how = w0.links[oid]
                    parts.append(how)
                return name + "".join(reversed(parts))

            def same(a, b):
                if a == b:
                    return True
                if a[0] != "id" or b[0] != "id" or a[1] not in w0.memo or b[1] not in w1.memo:
                    return False
                return (K.digest(w0.obj(w0.memo[a[1]]), TRANSIENT)[0]
                        == K.digest(w1.obj(w1.memo[b[1]]), TRANSIENT)[0])

            for oid, (_, kind, sig) in w0.sigs.items():
                now = w1.sigs.get(oid)
                if now is None:
                    continue        # (no longer reached: a field above it was put to another object, met first)
                if now[2] == sig:
                    continue
                if kind == "array" and not isinstance(sig[2], tuple):
                    return f"{path(oid)} (an array) was written in place" if sig[:2] == now[2][:2] else \
                        f"{path(oid)} (an array) changed its shape or type"
                was = {e[1]: e[2] for e in sig if len(e) == 3 and e[0] == "attr"}
                got = {e[1]: e[2] for e in now[2] if len(e) == 3 and e[0] == "attr"}
                for a, v in was.items():
                    if a not in got:
                        return f"{path(oid)}.{a} was removed"
                    if not same(v, got[a]):
                        return f"{path(oid)}.{a} changed"
                items0 = [e for e in (sig[2] if kind == "array" else sig) if not (len(e) == 3 and e[0] == "attr")]
                items1 = [e for e in (now[2][2] if kind == "array" else now[2]) if not (len(e) == 3 and e[0] == "attr")]
                if len(items0) != len(items1):
                    return f"{path(oid)} changed its length ({len(items0)} -> {len(items1)})"
                for j, (a, b) in enumerate(zip(items0, items1)):
                    if kind == "dict":
                        if not (same(a[0], b[0]) and same(a[1], b[1])):
                            return f"{path(oid)}, its item {j}, changed"
                    elif not same(a, b):
                        return f"{path(oid)}[{j}] changed"
            return f"{name}, inside a value it can't name field by field ({', '.join(sorted(w0.opaque)) or 'no opaque types'})"
        return "the input (the shell, the seeds or its numbers)"

    def _put_marks(self, meta, payload):
        """Set the saved marks on this run's live input (a take-up), and check it then digests as the input the saving
        run's segmentation left; why not, or None. The live input digests as the saving run's did before segmenting
        (the key holds it), so its walk numbers its objects alike: memo number i is the same object (see
        stagekey.Digest). On any doubt the marks set are taken off again and nothing is changed."""
        from . import stagekey as K
        marks = payload.get("marks") or {}
        done = []

        def undo(why):
            for obj, a in reversed(done):
                try:
                    delattr(obj, a)
                except AttributeError:
                    pass
            return why
        for (k, i), attrs in marks.items():
            w = self.walks[k]
            obj = w.obj(i) if 0 <= i < len(w.keep) else None
            want = meta["mark_types"].get((k, i))
            if obj is None or K.type_name(type(obj)) != want:
                return undo(f"a mark's object ({want}) isn't where it was in the input")
            for a, v in attrs.items():
                if a in getattr(obj, "__dict__", {}):
                    return undo(f"a {want} of the input has its mark {a} already")
                setattr(obj, a, v)
                done.append((obj, a))
        now = tuple(K.walk(x, TRANSIENT).hexdigest() for x in (self.shell, self.seeds, self.more))
        if now != tuple(meta["inputs_after"]):
            return undo("its input wouldn't be left as segmenting left it")
        return None

    def _outside(self, ran):
        """The code of this package that ran (watch.ran) in no unit of the closure."""
        from . import stagekey as K
        out = set()
        for filename, qual, line, flags in ran:
            mod = K.module_of_file(filename)
            if mod is None or mod in K.EXEMPT:
                continue
            if not flags & inspect.CO_NEWLOCALS:
                # (a module's or a class's body: an import, which taking it up repeats; a module imported for the
                # first time while segmenting must be one the closure reached, so that its top level is in the key)
                if qual == "<module>" and mod not in self.closure.modules:
                    out.add(f"{mod} (imported, and its top level ran)")
                continue
            unit = K.unit_at(mod, line)
            if unit is None or unit not in self.closure.units:
                out.add(f"{mod}:{qual} (line {line})")
        return sorted(out)

    def _save(self, seg, rec, report, tee, imported, moved):
        """Write the segmentation and what it hands on; returns the changed module values that couldn't be kept."""
        bound, contents, unsaved = {}, {}, []
        rebound = {key for key, (how, _) in self.changed.items() if how == "bound"}
        for key, (how, _) in self.changed.items():
            v = self.after[key]
            value = v if how == "bound" else _contents(v)
            try:
                _Pickler(io.BytesIO(), self, rec, report, self.after, rebound).dump(value)
            except (pickle.PicklingError, TypeError, AttributeError, RecursionError, ValueError):
                unsaved.append(f"{key[0]}:{key[1]}")
                continue
            (bound if how == "bound" else contents)[key] = value
        meta = {"format": SEGMENT_FORMAT, "key": self.key, "modules": imported, "changed": self.changed,
                "calls": rec.calls, "stdout": "".join(tee.parts), "env_after": self.env_after,
                "mark_types": self.mark_types, "inputs_after": self.inputs_after}
        # (the marks in the payload, written with the segmentation by the same pickler: a mark whose value is an object
        # the segmentation holds too comes back as that one object)
        payload = {"seg": seg, "bound": bound, "contents": contents, "rng": _rng_state() if moved else None,
                   "marks": self.marks}
        self.folder.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        try:
            with open(tmp, "wb") as f:
                pickle.dump(meta, f, protocol=pickle.HIGHEST_PROTOCOL)
                _Pickler(f, self, rec, report, self.after, rebound).dump(payload)
            os.replace(tmp, self.path)
        finally:
            if tmp.exists():
                tmp.unlink()
        side = dict(self.detail, changed=[f"{m}:{n}" for m, n in self.changed], unsaved=unsaved, modules=imported,
                    env_after=self.env_after, marks={f"{k}:{i} {self.mark_types[(k, i)]}": sorted(a)
                                                     for (k, i), a in self.marks.items()})
        tmp = self.path.with_suffix(".jtmp")
        tmp.write_text(json.dumps(side, indent=1, default=str), encoding="utf-8")
        os.replace(tmp, self.path.with_suffix(".json"))
        return unsaved


def _state_digests():
    """{(module, name): (digest, id)} of this package's module-level and class-level values (stagekey.state_items)."""
    from . import stagekey as K
    return {key: (K.digest(v, TRANSIENT)[0], id(v)) for key, v in K.state_items().items()}


def _fillable(v):
    """Whether a value changed in place can be put back in place (the same object keeps other modules' references)."""
    np = sys.modules.get("numpy")
    return isinstance(v, (list, dict, set)) or (np is not None and isinstance(v, np.ndarray)) or hasattr(v, "__dict__")


def _contents(v):
    np = sys.modules.get("numpy")
    if isinstance(v, list):
        return list(v)
    if isinstance(v, dict):
        return dict(v)
    if isinstance(v, set):
        return set(v)
    if np is not None and isinstance(v, np.ndarray):
        return v.copy()
    return dict(vars(v))


def _fill(live, contents):
    np = sys.modules.get("numpy")
    if isinstance(live, list):
        live[:] = contents
    elif isinstance(live, (dict, set)):
        live.clear()
        live.update(contents)
    elif np is not None and isinstance(live, np.ndarray):
        live[...] = contents
    else:
        live.__dict__.clear()
        live.__dict__.update(contents)


def _filled(live, contents):
    """A copy of live with the saved contents in it (to check, before anything is changed, that putting them back
    leaves the value as the segmentation left it), or None."""
    try:
        twin = copy.copy(live)
        _fill(twin, contents)
    except (TypeError, ValueError, AttributeError, copy.Error):
        return None
    return twin


def _put_back(key, how, value):
    mod, name = key
    if how == "fill":
        _fill(_live_value(mod, name), value)
        return
    owner, attr = sys.modules[mod], name
    if "." in name:
        cls, attr = name.split(".", 1)
        owner = getattr(owner, cls)
    setattr(owner, attr, value)


def _live_value(mod, name):
    v = importlib.import_module(mod)
    for part in name.split("."):
        v = getattr(v, part)
    return v


def _rebuilt(cls, state):
    """A surface model read back without the OpenCascade objects it builds on demand (stagekey.LAZY)."""
    obj = cls.__new__(cls)
    obj.__dict__.update(state)
    return obj


def _same_when_rebuilt(obj, attrs):
    """Whether the OpenCascade objects obj built on demand come out the same when built again from its numbers now
    (they are dropped when it is saved, and built again when the build asks)."""
    from . import stagekey as K
    from mmm import faults
    builders = {"_geom": "geom", "_bare": "bare", "_surface": "surface"}
    twin = copy.copy(obj)
    for a in attrs:
        setattr(twin, a, None)
    for a in attrs:
        if getattr(obj, a, None) is None or a not in builders:
            continue        # (not built, or not OpenCascade's: a kd-tree, built again on demand)
        try:
            built = getattr(twin, builders[a])()
            made = getattr(twin, a, None)
            made = built if made is None else made
        except Exception as e:      # (a surface that won't build again: then it isn't kept)
            faults.caught(e)
            return False
        if K.digest(made)[0] != K.digest(getattr(obj, a))[0]:
            return False
    return True


_BY_VALUE = (type(None), bool, int, float, complex, str, bytes, tuple, frozenset, type, types.FunctionType,
             types.BuiltinFunctionType, types.ModuleType)


class _Pickler(pickle.Pickler):
    """Writes a segmentation with its live connections by name: the report, the seeds and the shell it was handed,
    this package's module-level objects (which stay what they are, so a region and a module share one object again
    when read back) and modules; and the surface models without the OpenCascade objects they build on demand."""

    def __init__(self, f, stage, rec, report, after, rebound):
        super().__init__(f, protocol=pickle.HIGHEST_PROTOCOL)
        from . import stagekey as K
        from mmm.report import NULL, Reporter
        self.K, self.rec, self.report, self.Reporter = K, rec, report, Reporter
        ids = {}
        for key, v in after.items():
            if key not in rebound and not isinstance(v, _BY_VALUE):
                ids.setdefault(id(v), ("global",) + key)
        for name, v in vars(stage.shell).items():
            if not isinstance(v, _BY_VALUE):
                ids[id(v)] = ("shell", name)
        ids[id(stage.shell)] = ("shell",)
        for i, pair in enumerate(stage.seeds):
            for j, v in enumerate(pair):
                if not isinstance(v, _BY_VALUE):
                    ids[id(v)] = ("seed", i, j)
        ids[id(stage.seeds_in)] = ("seeds",)
        ids[id(NULL)] = ("null",)
        ids[id(rec)] = ids[id(report)] = ("report",)
        self.ids = ids
        self.checked = {}

    def persistent_id(self, obj):
        pid = self.ids.get(id(obj))
        if pid is not None:
            return pid
        if isinstance(obj, types.ModuleType):
            return ("module", obj.__name__)
        t = type(obj)
        if t.__name__ == "_Held" and t.__module__ == f"{self.K.PACKAGE}.merged":
            if obj.report is self.rec or obj.report is self.report:
                return ("held",)
            raise pickle.PicklingError("a held report of another report than the conversion's")
        if isinstance(obj, self.Reporter):
            raise pickle.PicklingError("a reporter other than the conversion's")
        return None

    def reducer_override(self, obj):
        if isinstance(obj, type):
            return NotImplemented
        attrs = self.K.lazy_attrs(obj)
        if not attrs or not any(vars(obj).get(a) is not None for a in attrs):
            return NotImplemented
        ok = self.checked.get(id(obj))
        if ok is None:
            ok = self.checked[id(obj)] = _same_when_rebuilt(obj, attrs)
        if not ok:
            raise pickle.PicklingError(f"a {type(obj).__name__}'s OpenCascade surface isn't what its numbers build now")
        return _rebuilt, (type(obj), {k: (None if k in attrs else v) for k, v in vars(obj).items()})


class _Unpickler(pickle.Unpickler):
    """Reads what _Pickler wrote, connecting it to this run's report, seeds, shell and modules."""

    def __init__(self, f, stage, report):
        super().__init__(f)
        self.stage, self.report = stage, report

    def persistent_load(self, pid):
        kind = pid[0]
        if kind == "report":
            return self.report
        if kind == "null":
            from mmm.report import NULL
            return NULL
        if kind == "held":
            # (a trial segmentation's held report, whose messages were said already: what it is asked to say now is
            # held and never said, as in the run that saved it)
            return importlib.import_module(f"{__name__.rsplit('.', 1)[0]}.merged")._Held(self.report)
        if kind == "seed":
            return self.stage.seeds[pid[1]][pid[2]]
        if kind == "seeds":
            return self.stage.seeds_in
        if kind == "shell":
            return self.stage.shell if len(pid) == 1 else getattr(self.stage.shell, pid[1])
        if kind == "module":
            return importlib.import_module(pid[1])
        if kind == "global":
            return _live_value(pid[1], pid[2])
        raise pickle.UnpicklingError(f"an unknown connection {pid!r}")


def _where_unpicklable(seg, stage, rec, report, depth=6):
    """Where in the segmentation the first thing that can't be kept sits, as '; at seg.x[3].y (its type)', or ''."""
    def fails(v):
        try:
            _Pickler(io.BytesIO(), stage, rec, report, getattr(stage, "after", {}), set()).dump(v)
        except (pickle.PicklingError, TypeError, AttributeError, RecursionError, ValueError):
            return True
        return False

    path, v = "seg", seg
    for _ in range(depth):
        if isinstance(v, dict):
            children = [(f"[{k!r}]", x) for k, x in list(v.items())[:2000]]
        elif isinstance(v, (list, tuple)):
            children = [(f"[{i}]", x) for i, x in enumerate(v[:2000])]
        elif hasattr(v, "__dict__"):
            children = [(f".{k}", x) for k, x in vars(v).items()]
        else:
            break
        bad = next(((p, x) for p, x in children if fails(x)), None)
        if bad is None:
            break
        path, v = path + bad[0], bad[1]
    return f"; at {path} ({type(v).__module__}.{type(v).__qualname__})" if path != "seg" else ""


class _Recorder:
    """The report as a segmentation being made sees it: everything goes through, and what it says (SAID) is kept, to
    be said again by a run that takes the segmentation up. What the report prints itself isn't kept by the _Tee too.
    Once the segmentation is made it steps aside (done): the segmentation keeps it as its report, and what the build
    says through it then goes straight on, kept nowhere, as a run that takes the segmentation up says it to the report
    itself."""

    def __init__(self, report, tee=None):
        self._report, self.calls, self.tee, self.done = report, [], tee, False

    def __getattr__(self, name):
        attr = getattr(self._report, name)
        if self.done or name not in SAID or not callable(attr):
            return attr

        def said(*a, **k):
            self.calls.append((name, a, k))
            if self.tee is not None:
                self.tee.paused += 1
            try:
                return attr(*a, **k)
            finally:
                if self.tee is not None:
                    self.tee.paused -= 1
        return said


class _Tee:
    """sys.stdout while a segmentation is made: what is printed goes on to the output as ever and is kept too, to be
    printed again by a run that takes it up."""

    def __init__(self, out):
        self.out, self.parts, self.paused = out, [], 0

    def write(self, s):
        if not self.paused:
            self.parts.append(s)
        return self.out.write(s)

    def flush(self):
        return self.out.flush()

    def __getattr__(self, name):
        return getattr(self.out, name)


class _Monitor:
    """Which of this package's code runs in this process while a segmentation is made (sys.monitoring, Python 3.12
    and later): each code object is told once, then its event is switched off, so watching costs next to nothing."""

    TOOLS = (3, 4)      # (sys.monitoring ids no tool takes by convention: 0 debugger, 1 coverage, 2 profiler, 5 optimiser)

    def __init__(self):
        self.ran, self.tool = set(), None

    def start(self):
        mon = getattr(sys, "monitoring", None)
        if mon is None:
            return False
        for t in self.TOOLS:
            if mon.get_tool(t) is None:
                mon.use_tool_id(t, "stl2curves saved stages")
                self.tool = t
                break
        else:
            return False
        ran, off = self.ran, mon.DISABLE

        def told(code, offset):
            if "stl2curves" in code.co_filename and "site-packages" not in code.co_filename:
                ran.add((code.co_filename, code.co_qualname, code.co_firstlineno, code.co_flags))
            return off
        mon.register_callback(self.tool, mon.events.PY_START, told)
        mon.register_callback(self.tool, mon.events.PY_RESUME, told)
        mon.restart_events()        # (so code told in an earlier watch is told again)
        mon.set_events(self.tool, mon.events.PY_START | mon.events.PY_RESUME)
        return True

    def stop(self):
        if self.tool is None:
            return
        mon = sys.monitoring
        mon.set_events(self.tool, 0)
        mon.register_callback(self.tool, mon.events.PY_START, None)
        mon.register_callback(self.tool, mon.events.PY_RESUME, None)
        mon.free_tool_id(self.tool)
        self.tool = None


if __name__ == "__main__":
    # (the package's own module answers, not this second copy Python makes as __main__: merged.py's main guard, cause 1)
    from mms2c import stages as _stages
    raise SystemExit(_stages.sees_main(sys.argv[1:]))
