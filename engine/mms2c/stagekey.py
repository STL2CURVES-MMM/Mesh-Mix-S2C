"""What a saved stage depends on, where that can't be the whole source of a module (a development aid for stages.py).

MMM's segmentation lives in mmm/cad.py beside the build, 17,000 lines in one file: keyed on the whole file, every edit
to the build would throw away a segmentation that took twenty minutes. So the saved segmentation (stages.segment) is
keyed on the code it can reach, found by reading the source, and on the values of everything that code reads:

reach(roots)
    The static closure of some functions: everything in this package their source can call or read, followed from
    name to definition. Units are a module's top-level functions, each method of a class with the class's own header
    (its bases, decorators and class-level statements), and a module's top-level statements. A name is followed
    through the module's imports (top-level and inside functions); `module.name` through that module. A module
    reached brings in its top-level statements, its packages' and its module-level __getattr__ (that one without
    what it names); an import inside a function reached brings in the module it imports, used or not (its top level
    runs the first time), while a module's own top-level imports are followed only where what they import is used,
    since stages.py refuses to save when a module outside the closure is first imported while segmenting. An attribute
    on anything else (`self.run`, `prim.distance`) can't be told statically, so it is matched by name against every
    method of every class reached (and all the dunder methods of a class reached are in: Python calls them unseen).
    A class is reached when its name is, when it is the base of one reached, or when an object of it is in the inputs
    or in a module value read (digest collects those types). String constants that are identifiers count as
    attribute names too, so getattr(x, k) over a tuple of names is covered. Statements at a module's top that do
    something besides naming a value (a call, a registration, an `if` that sets the environment) are in whenever the
    module is. Over-inclusion only costs a recomputation; under-inclusion is the danger, so where the source reads
    something dynamically (getattr with a computed name, globals(), eval, the environment by a computed name) the
    unit is listed in `holes`, and the environment falls back to every switch (stages._Segment._env_names). The route
    instruments the code asks about by name (tray.has("x"), registry.instruments["x"], a parameter's default and the
    names its callers pass) are collected, so that only their switches join the key (instrument_switches); one asked
    about by a name worked out otherwise brings in every registered switch.

digest(obj)
    A digest of a value, objects and all: numbers by repr, arrays by their bytes, containers in order (sets in any
    order), objects by their class and attributes, functions by their code, defaults and closure cells, OpenCascade
    surfaces and curves by points sampled on them. Only what can't be seen into (a lock, a pool, a shape) goes by its
    type name, and is counted in `opaque`. os.environ is a token: what of the environment counts is env_names' job.

    A walk can leave out given attributes of given objects (skip_of) and can record each object's own attributes and
    content as it goes (record): stages.py compares its input before and after segmenting with them, to keep the marks
    segmenting adds to the seeds' surfaces (prim.exact, prim.loose_x) and to name a field it changed.

Only stages.py imports this module, and only with MM_S2C_CACHE set.

Written 2026-12-22. 2026-12-23: skip_of and record, for the marks.
2026-12-23: a set is keyed by its members in an order of their own, as said above (it was keyed in the
order it iterates, which for strings is the process's hash seed's).
"""

import ast
import collections
import hashlib
import math
import os
import re
import sys
import types
from pathlib import Path

from mmm import faults

PACKAGE_DIR = Path(__file__).resolve().parent
PACKAGE = __name__.rsplit(".", 1)[0]

# modules whose code and state never change what a segmentation comes to, and are left out of the closure, its state
# and the check of what ran: the worker pool (a run with workers is identical to one without), the faults
# recorder (stages.segment refuses to save when it recorded anything), progress and the report (what is said, which
# stages.segment says again), the mesher's guard (whether a face is meshed here or in a watched child), and the saved
# stages themselves, and the check of the kept answers (its counts; whether it is on is a switch, and keyed as one)
EXEMPT = frozenset({f"{PACKAGE}.workers", f"{PACKAGE}.progress", f"{PACKAGE}.stages", f"{PACKAGE}.stagekey",
                    f"{PACKAGE}.mmm.faults", f"{PACKAGE}.mmm.keptcheck", f"{PACKAGE}.mmm.report", f"{PACKAGE}.mmm.meshguard",
                    f"{PACKAGE}.mmm.children"})
# kept answers that a segmentation fills as it goes: each is stored under everything it reads, so it can save time and change nothing (the check mode asks each again,
# mmm/keptcheck.py), and with it in the state no second segmentation would ever be the first one's. Whoever adds one says there what its key holds (test_stores_listed.py).
ANSWERS = frozenset({(f"{PACKAGE}.mmm.gridstep", "_kept"), (f"{PACKAGE}.mmm.planar", "_kept"), (f"{PACKAGE}.mmm.seedkeep", "_kept"), (f"{PACKAGE}.mmm.seedkeep", "_bytes")})
# the environment's switch names, as string constants in the source
SWITCH_NAME = re.compile(r"^(DESIGN|EFF|MMM|STL2CURVES|MM_S2C|OPENBLAS|OMP|MKL)_[A-Z0-9_]+$")
IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z_0-9]*$")
# dynamic reads of the environment known to be harmless, by (module, unit), with the reason: anything else dynamic makes
# the key take every switch
KNOWN_ENV = {
    (f"{PACKAGE}.mmm.cad", "Segmenter._sketch_key"):
        "every DESIGN_/EFF_ value, only as the key of this process's own memo of sketch analyses; the analysis reads "
        "its switches by name",
    (f"{PACKAGE}.route", "Tray.forced"):
        "an instrument's switch by its registered name: the switches of the instruments the closure asks about are "
        "in the key (instrument_switches), every registered one when it asks about one by a name it works out",
    (f"{PACKAGE}.mmm.faultlog", "begin"):
        "every value, written into the fault file for the record; nothing is decided by it",
}
MODULE_DUNDERS = ("__getattr__", "__dir__")    # module-level functions Python calls on a module unasked
INSTRUMENT_CALLS = ("has", "call_for")          # route calls that read an instrument's switch, by the instrument's name
NODE_BUDGET = 20_000_000      # objects one digest walks at most (a bound on the work: past it, TooBig)
# OpenCascade objects a surface model builds the first time it is asked for them and keeps, from its own numbers (its
# geom(), bare() or surface()): (module, class) -> attributes. A digest leaves them out (whether one was built yet says
# nothing about the surface), and a saved segmentation drops them, to be built again from the same numbers when the
# build asks (stages.py checks, before it saves, that they come out the same)
LAZY = {
    (f"{PACKAGE}.mmm.freeform", "FreeformSurface"): ("_geom",),
    (f"{PACKAGE}.mmm.sweep", "SweptSurface"): ("_geom",),
    (f"{PACKAGE}.mmm.quadface", "QuadSurface"): ("_geom", "_bare"),
    (f"{PACKAGE}.freeform", "Freeform"): ("_surface",),
    (f"{PACKAGE}.pipes", "Pipe"): ("_cache", "_surface"),
    (f"{PACKAGE}.extrude", "Extrusion"): ("_cache", "_surface"),
}
SAMPLES = 5                   # points each way an OpenCascade surface is sampled at (curves: SAMPLES + 2)


class TooBig(RuntimeError):
    """A value too big to digest within NODE_BUDGET objects."""


# ---------------------------------------------------------------------------------------------------------------------
# The package's source, as units
# ---------------------------------------------------------------------------------------------------------------------

class Unit:
    """One piece of a module's source: a top-level function, a method, a class's header, or a top-level statement."""

    def __init__(self, module, uid, nodes, text, always=False):
        self.module, self.uid, self.nodes, self.text, self.always = module, uid, nodes, text, always
        self.names = set()          # names it reads or writes (followed to definitions)
        self.pairs = set()          # (name, attribute) for `name.attribute`
        self.attrs = set()          # attribute names, and identifier-like string constants
        self.env = set()            # environment names it reads by a constant
        self.env_by_name = set()    # names whose runtime value (a module constant) is an environment name it reads
        self.switch_strings = set() # switch-like string constants in it: the names a read by a local name may mean
        self.dynamic_env = []       # (line, what) reads of the environment by a computed name, or the whole of it
        self.dynamic = []           # (line, what) attribute or name lookups by a computed name
        self.aliases = {}           # imports inside it: name -> target
        self.instruments = set()    # route instruments it asks about by a constant name (tray.has("x"), instruments["x"])
        self.instrument_params = set()  # its own name, when it asks about an instrument named by its parameter
        self.instrument_dynamic = []    # (line, what) instruments asked about by a name worked out otherwise
        self.str_args = collections.defaultdict(set)    # callee name -> string constants passed to it
        self.key = (module, uid)


class Module:
    def __init__(self, name, path):
        self.name, self.path = name, path
        self.source = path.read_text(encoding="utf-8")
        self.tree = ast.parse(self.source)
        self.units = {}             # uid -> Unit
        self.top = collections.defaultdict(list)    # top-level name -> uids defining it
        self.aliases = {}           # top-level imports: name -> target
        self.classes = {}           # class name -> {method name: uid}
        self.always = []            # uids in whenever the module is
        self.is_package = path.name == "__init__.py"
        self.spans = None           # (first line, last line, uid) of each unit's nodes, made by unit_at
        self._read()

    def _segment(self, node):
        lines = self.source.splitlines(keepends=True)
        first = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
        return "".join(lines[first - 1:node.end_lineno])

    def _add(self, uid, nodes, text, always=False):
        u = Unit(self.name, uid, nodes, text, always)
        self.units[uid] = u
        if always:
            self.always.append(uid)
        return u

    def _read(self):
        body = self.tree.body
        for i, node in enumerate(body):
            if i == 0 and isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
                continue        # (the docstring)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self._add(node.name, [node], self._segment(node))
                self.top[node.name].append(node.name)
            elif isinstance(node, ast.ClassDef):
                self._read_class(node)
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                self.aliases.update(_imports(node, self))
            else:
                uid = f"@{node.lineno}"
                defined = _defined_names(node)
                always = _acts(node)
                u = self._add(uid, [node], self._segment(node), always)
                for n in defined:
                    self.top[n].append(uid)
                for sub in ast.walk(node):
                    if isinstance(sub, (ast.Import, ast.ImportFrom)):
                        # (an import inside a top-level if/try names a module-level value too)
                        for name, target in _imports(sub, self).items():
                            self.aliases.setdefault(name, target)
                            self.top[name].append(uid)
                u.always = always

    def _read_class(self, node):
        methods = {}
        header_nodes, pieces = [], []
        lines = self.source.splitlines(keepends=True)
        first = min([node.lineno] + [d.lineno for d in node.decorator_list])
        body_start = node.body[0].lineno if node.body else node.end_lineno + 1
        # (the decorators and the class line, up to its first statement)
        pieces.append("".join(lines[first - 1:max(first, body_start - 1)]))
        header_nodes += list(node.decorator_list) + list(node.bases) + [k.value for k in node.keywords]
        for stmt in node.body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                uid = f"{node.name}.{stmt.name}"
                self._add(uid, [stmt], self._segment(stmt))
                methods[stmt.name] = uid
            else:
                header_nodes.append(stmt)
                pieces.append(self._segment(stmt))
        self._add(node.name, header_nodes, "".join(pieces))
        self.top[node.name].append(node.name)
        self.classes[node.name] = methods


def _defined_names(node):
    out = set()
    for sub in ast.walk(node):
        if isinstance(sub, ast.Name) and isinstance(sub.ctx, (ast.Store, ast.Del)):
            out.add(sub.id)
        elif isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(sub.name)
    return out


def _acts(node):
    """Whether a top-level statement does something besides naming values: a call on its own, an assignment into an
    object (an item or an attribute), a deletion, or an import (an import's module runs)."""
    for sub in ast.walk(node):
        if isinstance(sub, ast.Expr) and not isinstance(sub.value, ast.Constant):
            return True
        if isinstance(sub, (ast.Delete, ast.Global)):
            return True
        if isinstance(sub, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
            targets = sub.targets if isinstance(sub, ast.Assign) else [sub.target]
            for t in targets:
                for tt in ast.walk(t):
                    if isinstance(tt, (ast.Subscript, ast.Attribute)) and isinstance(tt.ctx, ast.Store):
                        return True
    return False


def _resolve_relative(module, level, name):
    """The absolute name of a relative import in `module`."""
    if level == 0:
        return name
    parts = module.name.split(".")
    base = parts if module.is_package else parts[:-1]
    base = base[:len(base) - (level - 1)] if level > 1 else base
    return ".".join(base + ([name] if name else []))


def _imports(node, module):
    """name -> target for an import statement: ("module", name) or ("member", module, attribute); modules outside
    this package as ("external", name)."""
    out = {}
    if isinstance(node, ast.Import):
        for a in node.names:
            name = a.asname or a.name.split(".")[0]
            target = a.name if a.asname else a.name.split(".")[0]
            out[name] = ("module", target) if target.split(".")[0] == PACKAGE else ("external", target)
        return out
    base = _resolve_relative(module, node.level, node.module or "")
    for a in node.names:
        if a.name == "*":
            continue
        name = a.asname or a.name
        if base.split(".")[0] != PACKAGE:
            out[name] = ("external", f"{base}.{a.name}")
        elif _module_path(f"{base}.{a.name}") is not None:
            out[name] = ("module", f"{base}.{a.name}")
        else:
            out[name] = ("member", base, a.name)
    return out


def _module_path(name):
    if name.split(".")[0] != PACKAGE:
        return None
    rel = name.split(".")[1:]
    p = PACKAGE_DIR.joinpath(*rel)
    if p.with_suffix(".py").is_file():
        return p.with_suffix(".py")
    if (p / "__init__.py").is_file():
        return p / "__init__.py"
    return None


_MODULES = {}


def module(name):
    """The package module of this name, read and cut into units (once per process), or None."""
    if name not in _MODULES:
        path = _module_path(name)
        _MODULES[name] = Module(name, path) if path is not None else None
        if _MODULES[name] is not None:
            for u in _MODULES[name].units.values():
                _scan(u, _MODULES[name])
    return _MODULES[name]


def _terminal(node):
    """The last name of a dotted expression (`os.environ` -> environ, `self.env` -> env), or None."""
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Call):
        return _terminal(node.func)
    return None


def _scan(u, mod):
    """What one unit reads, from its source."""
    for top in u.nodes:
        for node in ast.walk(top):
            if isinstance(node, ast.Name):
                u.names.add(node.id)
            elif isinstance(node, ast.Attribute):
                u.attrs.add(node.attr)
                if isinstance(node.value, ast.Name):
                    u.pairs.add((node.value.id, node.attr))
                if node.attr in ("items", "keys", "values", "copy") and _terminal(node.value) in ("environ", "env"):
                    u.dynamic_env.append((node.lineno, f"the whole environment ({ast.unparse(node)[:60]})"))
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                if SWITCH_NAME.match(node.value):
                    u.switch_strings.add(node.value)
                if IDENTIFIER.match(node.value):
                    u.attrs.add(node.value)
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                u.aliases.update(_imports(node, mod))
            elif isinstance(node, (ast.Global, ast.Nonlocal)):
                u.names.update(node.names)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node is not top:
                u.names.add(node.name)
            if isinstance(node, ast.Call):
                _scan_call(u, node)
                _scan_instrument(u, node, top)
            elif isinstance(node, ast.Subscript) and isinstance(node.value, ast.Attribute) \
                    and node.value.attr == "instruments":
                _instrument_name(u, node.slice, node.lineno, top)
            elif isinstance(node, ast.Subscript) and _terminal(node.value) == "environ":
                _env_key(u, node.slice, node.lineno, "environ[...]")
            elif isinstance(node, ast.Compare) and any(isinstance(o, (ast.In, ast.NotIn)) for o in node.ops) \
                    and any(_terminal(c) == "environ" for c in node.comparators):
                _env_key(u, node.left, node.lineno, "... in environ")


def _scan_instrument(u, node, top):
    """A call that asks the route about an instrument by name, and the string constants every call passes (where an
    instrument is named by a parameter's default, its callers' constants are the other names it may be)."""
    f = node.func
    name = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else None)
    if name is None:
        return
    for a in list(node.args) + [k.value for k in node.keywords]:
        if isinstance(a, ast.Constant) and isinstance(a.value, str):
            u.str_args[name].add(a.value)
    if name in INSTRUMENT_CALLS and node.args:
        _instrument_name(u, node.args[0], node.lineno, top)


def _instrument_name(u, arg, line, top):
    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
        u.instruments.add(arg.value)
        return
    if isinstance(arg, ast.Name) and isinstance(top, (ast.FunctionDef, ast.AsyncFunctionDef)):
        a = top.args
        params = a.posonlyargs + a.args
        defaults = dict(zip([x.arg for x in params[len(params) - len(a.defaults):]], a.defaults))
        defaults.update({x.arg: d for x, d in zip(a.kwonlyargs, a.kw_defaults) if d is not None})
        d = defaults.get(arg.id)
        if isinstance(d, ast.Constant) and isinstance(d.value, str):
            u.instruments.add(d.value)
            u.instrument_params.add(top.name)
            return
    u.instrument_dynamic.append((line, f"an instrument by a name worked out ({ast.unparse(arg)[:40]})"))


def _env_key(u, arg, line, what):
    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
        u.env.add(arg.value)
    elif isinstance(arg, ast.Name):
        u.env_by_name.add(arg.id)       # (a module constant naming the variable: its value is read at key time)
    else:
        u.dynamic_env.append((line, f"{what} by a computed name"))


def _scan_call(u, node):
    f = node.func
    name = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else None)
    if name in ("getattr", "hasattr", "setattr", "delattr") and len(node.args) >= 2:
        a = node.args[1]
        if isinstance(a, ast.Constant) and isinstance(a.value, str):
            u.attrs.add(a.value)
        else:
            u.dynamic.append((node.lineno, f"{name} by a computed name"))
    elif name in ("globals", "vars", "eval", "exec", "locals") and isinstance(f, ast.Name):
        u.dynamic.append((node.lineno, f"{name}()"))
    elif name in ("__import__", "import_module") and node.args and not isinstance(node.args[0], ast.Constant):
        u.dynamic.append((node.lineno, f"{name} by a computed name"))
    elif name == "dict" and node.args and _terminal(node.args[0]) == "environ":
        u.dynamic_env.append((node.lineno, "the whole environment (dict(environ))"))
    if isinstance(f, ast.Attribute) and f.attr == "get" and _terminal(f.value) in ("environ", "env") and node.args:
        _env_key(u, node.args[0], node.lineno, f"{_terminal(f.value)}.get")
    elif name == "getenv" and node.args:
        _env_key(u, node.args[0], node.lineno, "getenv")


# ---------------------------------------------------------------------------------------------------------------------
# The closure
# ---------------------------------------------------------------------------------------------------------------------

class Closure:
    """The units reached from some roots (see reach), and what they read."""

    def __init__(self):
        self.units = {}             # (module, uid) -> Unit
        self.classes = set()        # (module, class name)
        self.modules = set()
        self.attrs = set()
        self.data = set()           # (module, name): module-level values read (their runtime values are digested)
        self.env = set()
        self.holes = []             # (module, uid, line, what): dynamic lookups the closure can't follow
        self.env_holes = []         # (module, uid, line, what): dynamic environment reads not in KNOWN_ENV
        self.unresolved = set()     # (module, name): `from x import name` that names nothing found in x's source
        self.instruments = set()    # route instruments asked about by name (outside the route module itself)
        self.shallow = set()        # units in without what they name (a module's __getattr__ or __dir__)
        self.instrument_holes = []  # (module, uid, line, what): instruments asked about by a name worked out

    def digest(self):
        """The source of everything reached, as one digest."""
        h = hashlib.sha256()
        for key in sorted(self.units):
            u = self.units[key]
            h.update(f"{u.module}\0{u.uid}\0".encode())
            h.update(u.text.encode())
            h.update(b"\1")
        return h.hexdigest()

    def unit_digests(self):
        return {f"{m}:{uid}": hashlib.sha256(u.text.encode()).hexdigest()[:16] for (m, uid), u in sorted(self.units.items())}


def unit_of(obj):
    """(module, uid) of a function or class of this package, the top-level unit holding it for a nested one; None for
    anything else."""
    mod = getattr(obj, "__module__", None)
    qual = getattr(obj, "__qualname__", None)
    if not mod or not qual or mod.split(".")[0] != PACKAGE or mod in EXEMPT:
        return None
    return unit_for(mod, qual)


def unit_at(modname, line):
    """The unit of module `modname` whose source holds this line (the smallest), or None: where a code object that
    ran (its co_firstlineno) belongs, lambdas and nested functions included."""
    m = module(modname)
    if m is None:
        return None
    if m.spans is None:
        m.spans = sorted((min([n.lineno] + [d.lineno for d in getattr(n, "decorator_list", [])]), n.end_lineno, uid)
                         for uid, u in m.units.items() for n in u.nodes if hasattr(n, "lineno"))
    best = None
    for a, b, uid in m.spans:
        if a > line:
            break
        if a <= line <= b and (best is None or b - a < best[0]):
            best = (b - a, uid)
    return None if best is None else (modname, best[1])


def module_of_file(path):
    """The package module a source file is, or None."""
    try:
        rel = Path(path).resolve().relative_to(PACKAGE_DIR)
    except (ValueError, OSError):
        return None
    parts = list(rel.with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join([PACKAGE] + parts)


def unit_for(modname, qualname):
    """The unit of module `modname` that holds the code named `qualname` (a code object's co_qualname), or None."""
    m = module(modname)
    if m is None:
        return None
    q = qualname.split(".<locals>", 1)[0]
    parts = q.split(".")
    while parts:
        uid = ".".join(parts)
        if uid in m.units:
            return (modname, uid)
        if len(parts) == 1 and parts[0] in m.top:
            return (modname, m.top[parts[0]][0])
        parts = parts[:-1]
    return None


def reach(roots, classes=()):
    """The closure of `roots` (functions, classes or (module, uid) keys) and of the classes `classes` (objects met in
    the inputs: (module, class name)). See the module's docstring."""
    c = Closure()
    todo = []

    def add(key, shallow=False):
        if key is None:
            return
        if key in c.units:
            if not shallow and key in c.shallow:
                c.shallow.discard(key)      # (reached in full after all: what it names is followed now)
                todo.append(key)
            return
        mod, uid = key
        if mod in EXEMPT:
            return
        m = module(mod)
        if m is None or uid not in m.units:
            return
        c.units[key] = m.units[uid]
        if shallow:
            c.shallow.add(key)
        todo.append(key)
        enter(mod)
        if uid in m.classes and (mod, uid) not in c.classes:
            add_class(mod, uid)

    def enter(mod):
        # (a module reached: what its import runs, and what Python calls on it unasked, a module-level __getattr__ or
        # __dir__ (`from package import name` asks the package's __getattr__ first), these without what they name
        # (stl2curves' own would bring in the whole front end): what they call when they run is caught as code
        # outside the closure, see stages._Segment._outside; and so for each package it sits in, whose __init__ runs
        # before it)
        while mod and mod not in c.modules and mod not in EXEMPT:
            m = module(mod)
            if m is None:
                return
            c.modules.add(mod)
            for a in m.always:
                add((mod, a))
            for d in MODULE_DUNDERS:
                for uid in m.top.get(d, ()):
                    add((mod, uid), shallow=True)
            mod = mod.rsplit(".", 1)[0] if "." in mod else ""

    def add_class(mod, name):
        if (mod, name) in c.classes:
            return
        c.classes.add((mod, name))
        m = module(mod)
        add((mod, name))
        for meth, uid in m.classes[name].items():
            if (meth.startswith("__") and meth.endswith("__")) or meth in c.attrs:
                add((mod, uid))

    def add_target(target, attr=None):
        kind = target[0]
        if kind == "external":
            return
        if kind == "module":
            mod = target[1]
            if mod in EXEMPT:
                return
            if module(mod) is None:
                return
            enter(mod)
            if attr is not None:
                add_member(mod, attr)
            return
        add_member(target[1], target[2])

    def add_member(mod, name, depth=0):
        if mod in EXEMPT or depth > 20:
            return
        m = module(mod)
        if m is None:
            return
        if m.is_package and _module_path(f"{mod}.{name}") is not None:
            add_target(("module", f"{mod}.{name}"))
            return
        if name in m.top:
            for uid in m.top[name]:
                add((mod, uid))
                if uid.startswith("@"):
                    c.data.add((mod, name))
            if name in m.classes:
                add_class(mod, name)
            return
        if name in m.aliases:
            t = m.aliases[name]
            if t[0] == "member":
                add_member(t[1], t[2], depth + 1)
            else:
                add_target(t)
            return
        c.unresolved.add((mod, name))

    for r in roots:
        add(r if isinstance(r, tuple) else unit_of(r))
    for mod, name in classes:
        m = module(mod)
        if m is not None and name in m.classes and mod not in EXEMPT:
            add_class(mod, name)
    while todo:
        while todo:
            key = todo.pop()
            u = c.units[key]
            m = module(key[0])
            for line, what in u.dynamic:
                c.holes.append((key[0], key[1], line, what))
            for line, what in u.dynamic_env:
                if key not in KNOWN_ENV:
                    c.env_holes.append((key[0], key[1], line, what))
            c.env |= u.env
            if key[0] != f"{PACKAGE}.route":
                # (the route's own code passes the names it is handed on: its callers name the instruments)
                c.instruments |= u.instruments
                for line, what in u.instrument_dynamic:
                    c.instrument_holes.append((key[0], key[1], line, what))
            for n in u.env_by_name:
                v = _runtime_value(key[0], n, u, m)
                if isinstance(v, str) and SWITCH_NAME.match(v):
                    c.env.add(v)
                elif u.switch_strings:
                    # (a read by a local name, `environ.get(k)` over a tuple of names: the unit's own switch-like strings)
                    c.env |= u.switch_strings
                elif key not in KNOWN_ENV:
                    c.env_holes.append((key[0], key[1], 0, f"the environment by the local name {n}"))
            if key in c.shallow:
                continue
            if not key[1].startswith("@"):
                # (an import inside a function runs the module's top level the first time; a module's own top-level
                # imports are followed only where what they import is used)
                for t in u.aliases.values():
                    if t[0] == "module":
                        add_target(t)
                    elif t[0] == "member":
                        add_target(("module", t[1]))
                        if _module_path(f"{t[1]}.{t[2]}") is not None:
                            add_target(("module", f"{t[1]}.{t[2]}"))
            new_attrs = u.attrs - c.attrs
            if new_attrs:
                c.attrs |= new_attrs
                for mod, cls in list(c.classes):
                    for meth, uid in module(mod).classes[cls].items():
                        if meth in new_attrs:
                            add((mod, uid))
            for name in u.names:
                if name in u.aliases:
                    add_target(u.aliases[name])
                elif name in m.aliases:
                    add_target(m.aliases[name])
                elif name in m.top:
                    add_member(key[0], name)
                else:
                    live = sys.modules.get(key[0])
                    if live is not None and name in vars(live) and not name.startswith("__"):
                        c.data.add((key[0], name))      # (a module value set by `global` in a function)
            for name, attr in u.pairs:
                t = u.aliases.get(name) or m.aliases.get(name)
                if t is not None and t[0] == "module":
                    add_target(t, attr)
                elif t is not None and t[0] == "member":
                    # (`from. import x` where x is a module the import names as a member of the package)
                    sub = f"{t[1]}.{t[2]}"
                    if _module_path(sub) is not None:
                        add_target(("module", sub), attr)
    # (an instrument named by a parameter's default, `def f(self, instrument="x")`, may be any name f's callers pass)
    params = set().union(*(u.instrument_params for u in c.units.values()))
    for u in c.units.values():
        for f in params:
            c.instruments |= u.str_args.get(f, set())
    return c


def _runtime_value(modname, name, unit, m):
    """The live value of a module-level name read by a unit (a constant naming an environment variable)."""
    live = sys.modules.get(modname)
    t = unit.aliases.get(name) or m.aliases.get(name)
    if t is not None and t[0] == "member":
        live, name = sys.modules.get(t[1]), t[2]
    return getattr(live, name, None) if live is not None else None


def instrument_switches(names=None):
    """(the switches of the instruments named (None: every one known), names none could be found for): from the live
    registry, and from the registrations in the carts module's source for instruments not registered yet (carts
    registers them on import, which can come while segmenting)."""
    found = {}
    route = sys.modules.get(f"{PACKAGE}.route")
    if route is not None:
        found.update({n: ins.switch for n, ins in route.REGISTRY.instruments.items()})
    m = module(f"{PACKAGE}.carts")
    if m is not None:
        consts = {}
        for node in m.tree.body:
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                for t in node.targets:
                    if isinstance(t, ast.Name):
                        consts[t.id] = node.value.value
        for node in ast.walk(m.tree):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "instrument"
                    and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
                continue
            sw = None
            for k in node.keywords:
                if k.arg == "switch":
                    sw = k.value.value if isinstance(k.value, ast.Constant) else consts.get(getattr(k.value, "id", None), "?")
            found.setdefault(node.args[0].value, sw)
    switches_, unknown = set(), set()
    for n in (found if names is None else names):
        if n not in found:
            unknown.add(n)
        elif found[n] == "?":
            unknown.add(n)
        elif found[n]:
            switches_.add(found[n])
    return switches_, unknown


def registry_switches():
    """Every switch an instrument of the route is registered with (route.Tray.forced reads them by name)."""
    route = sys.modules.get(f"{PACKAGE}.route")
    if route is None:
        return set()
    return {ins.switch for ins in route.REGISTRY.instruments.values() if getattr(ins, "switch", None)}


# ---------------------------------------------------------------------------------------------------------------------
# Digests of values
# ---------------------------------------------------------------------------------------------------------------------

_ATOMS = (type(None), bool, int, float, complex, str, bytes)


class Digest:
    """A digest of values (see the module's docstring). types: the classes and functions of this package met;
    opaque: type name -> how many objects went by their type name only.

    skip_of: {id(object): attribute names} left out of those objects only (stages.py: the marks a segmentation added
    to its input, so that what is left can be compared with the input as it was). record: also note, as the walk goes,
    each object's own attributes (instances: (memo number, object, names)), a signature of each object's own content
    (sigs: its atoms by value, the objects it holds by identity, an array by a hash of its bytes) and how it was
    reached (links), so that stages.py can tell which marks were added and name the first field that changed. keep[i]
    is the object of memo number i: a walk of an equal value numbers its objects alike, which is how a saved mark finds
    its object in another run's input. Recording adds no bytes to the digest."""

    def __init__(self, skip_attrs=(), skip_of=None, record=False):
        self.h = hashlib.blake2b(digest_size=20)
        self.skip_attrs = frozenset(skip_attrs)
        self.skip_of = skip_of or {}
        self.record = record
        self.memo = {}
        self.keep = []
        self.nodes = 0
        self.types = set()
        self.opaque = collections.Counter()
        self.instances = []     # (memo number, object, names of the attributes walked), with record
        self.sigs = {}          # id -> (memo number, kind, signature), in the order walked, with record
        self.links = {}         # id -> (id of the object it was first reached from, how: ".name", "[3]"), with record
        self._temp = set()      # (ids of the dicts this walk made of an object's attributes: not the value's own)

    def _sig(self, v):
        """A value as its holder's signature carries it: an atom by value, anything else by identity (in one process,
        an object rebound is another identity, one changed in place has a signature of its own)."""
        t = type(v)
        if t in _ATOMS:
            return (t.__name__, repr(v))
        np = sys.modules.get("numpy")
        if np is not None and isinstance(v, np.generic):
            return ("npg", v.dtype.str, v.tobytes())
        return ("id", id(v))

    def _note(self, x, kind, sig, children=()):
        if id(x) in self._temp:
            return
        self.sigs[id(x)] = (self.memo[id(x)], kind, sig)
        for how, c in children:
            if type(c) not in _ATOMS:
                self.links.setdefault(id(c), (id(x), how))

    def obj(self, i):
        """The object of memo number i (see the class's docstring)."""
        return self.keep[i]

    def hexdigest(self):
        return self.h.hexdigest()

    def _emit(self, b):
        self.h.update(b)

    def add(self, obj):
        stack = [obj]
        np = sys.modules.get("numpy")
        while stack:
            x = stack.pop()
            if isinstance(x, _Token):
                self._emit(x.data)
                continue
            self.nodes += 1
            if self.nodes > NODE_BUDGET:
                raise TooBig(f"more than {NODE_BUDGET:,} objects")
            t = type(x)
            if t in _ATOMS:
                self._emit(f"{t.__name__}:{x!r};".encode())
                continue
            if np is not None and isinstance(x, np.generic):
                self._emit(f"npg:{x.dtype.str}:".encode() + x.tobytes() + b";")
                continue
            i = self.memo.get(id(x))
            if i is not None:
                self._emit(f"@{i};".encode())
                continue
            self.memo[id(x)] = len(self.memo)
            self.keep.append(x)
            stack.extend(reversed(self._parts(x, t, np)))

    def _parts(self, x, t, np):
        """Emit x's header; return the values to digest after it, in order (Tokens are emitted as they come)."""
        if np is not None and isinstance(x, np.ndarray):
            self._emit(f"nd:{x.dtype.str}:{x.shape};".encode())
            if x.dtype.hasobject:
                items = list(x.ravel())
                if self.record:
                    self._note(x, "array", (x.dtype.str, x.shape, tuple(self._sig(c) for c in items)),
                               ((f"[{k}]", c) for k, c in enumerate(items)))
                return items
            data = memoryview(np.ascontiguousarray(x)).cast("B")
            self._emit(data)
            if self.record:
                self._note(x, "array", (x.dtype.str, x.shape, hashlib.blake2b(data, digest_size=16).digest()))
            return []
        if x is os.environ:
            self._emit(b"os.environ;")
            return []
        if t in (list, tuple):
            self._emit(f"{t.__name__}:{len(x)};".encode())
            if self.record:
                self._note(x, "seq", tuple(self._sig(c) for c in x), ((f"[{k}]", c) for k, c in enumerate(x)))
            return list(x)
        if isinstance(x, dict):
            self._emit(f"dict:{_name(t)}:{len(x)};".encode())
            out = []
            if isinstance(x, collections.defaultdict):
                out.append(x.default_factory)
            for k, v in list(x.items()):
                out += [k, v]
            if self.record:
                self._note(x, "dict", tuple((self._sig(k), self._sig(v)) for k, v in x.items()),
                           ((f"[{k!r}]", v) for k, v in x.items()))
            return out
        if isinstance(x, (set, frozenset)):
            # (by its members, in an order of their own (_set_order), not the order it iterates. A set of strings
            # iterates in the order of the process's hash seed, and a set of objects in the order of their addresses:
            # keyed in that order, a value like repair.REPAIRABLE gave every process a key of its own, so nothing saved
            # was ever taken up by another run (cause 4). A result that hung on that order
            # would already differ between two runs of one input, which the store's recurrence check shows.)
            self._emit(f"set:{_name(t)}:{len(x)};".encode())
            if self.record:
                self._note(x, "set", tuple(self._sig(c) for c in x))
            return _set_order(x, self.skip_attrs)
        if isinstance(x, (list, tuple)):        # (subclasses: their class, then as a sequence, then their attributes)
            self._emit(f"seq:{_name(t)}:{len(x)};".encode())
            self._class(t)
            if not hasattr(x, "__dict__"):
                if self.record:
                    self._note(x, "seq", tuple(self._sig(c) for c in x), ((f"[{k}]", c) for k, c in enumerate(x)))
                return list(x)
            own = self.skip_of.get(id(x))
            attrs = {k: v for k, v in vars(x).items() if not own or k not in own}
            if self.record:
                self._temp.add(id(attrs))
                self.instances.append((self.memo[id(x)], x, frozenset(attrs)))
                self._note(x, "seq", tuple(self._sig(c) for c in x) + tuple(("attr", k, self._sig(v)) for k, v in attrs.items()),
                           [(f"[{k}]", c) for k, c in enumerate(x)] + [(f".{k}", v) for k, v in attrs.items()])
            return list(x) + [_Token(b"attrs;"), attrs]
        if isinstance(x, types.FunctionType):
            self._class(x)
            self._emit(f"fn:{x.__module__}.{x.__qualname__};".encode())
            out = [x.__code__, x.__defaults__, x.__kwdefaults__]
            for cell in (x.__closure__ or ()):
                try:
                    out.append(cell.cell_contents)
                except ValueError:
                    out.append(_Token(b"empty cell;"))
            return out
        if isinstance(x, types.CodeType):
            self._emit(f"code:{x.co_qualname}:".encode() + x.co_code + f":{x.co_names}:{x.co_varnames};".encode())
            return list(x.co_consts)
        if isinstance(x, types.MethodType):
            self._emit(b"method;")
            return [x.__func__, x.__self__]
        if isinstance(x, (types.BuiltinFunctionType, types.BuiltinMethodType)):
            self._emit(f"builtin:{getattr(x, '__module__', None)}.{getattr(x, '__qualname__', x.__name__)};".encode())
            s = getattr(x, "__self__", None)
            return [] if s is None or isinstance(s, types.ModuleType) else [s]
        if isinstance(x, type):
            self._class(x)
            self._emit(f"type:{_name(x)};".encode())
            return []
        if isinstance(x, types.ModuleType):
            self._emit(f"module:{x.__name__};".encode())
            return []
        if isinstance(x, (staticmethod, classmethod)):
            self._emit(f"{t.__name__};".encode())
            return [x.__func__]
        if isinstance(x, BaseException):
            self._emit(f"exception:{_name(t)};".encode())
            return [x.args]
        mod = getattr(t, "__module__", "") or ""
        if mod.split(".")[0] == "OCP":
            return self._occ(x, t)
        functools = sys.modules.get("functools")
        if functools is not None and isinstance(x, functools.partial):
            self._emit(b"partial;")
            return [x.func, x.args, x.keywords]
        if mod in EXEMPT:
            # (an object of an exempt module by its class only, as the module's code and state are left out: report.NULL,
            # which eight modules hold, carries the clock it was made at, cause 4)
            self._emit(f"exempt:{_name(t)};".encode())
            return []
        self._class(t)
        state = getattr(x, "__dict__", None)
        slots = _slots(t)
        if state is not None or slots:
            self._emit(f"obj:{_name(t)};".encode())
            out = []
            sig, children = [], []
            if state is not None:
                skip = self.skip_attrs | lazy_attrs(x)
                own = self.skip_of.get(id(x))
                if own:
                    skip = skip | own
                attrs = {k: v for k, v in state.items() if k not in skip}
                out.append(attrs)
                if self.record:
                    self._temp.add(id(attrs))
                    self.instances.append((self.memo[id(x)], x, frozenset(attrs)))
                    sig += [("attr", k, self._sig(v)) for k, v in attrs.items()]
                    children += [(f".{k}", v) for k, v in attrs.items()]
            for s in slots:
                if hasattr(x, s):
                    out += [_Token(f"slot:{s};".encode()), getattr(x, s)]
                    if self.record:
                        sig.append(("attr", s, self._sig(getattr(x, s))))
                        children.append((f".{s}", getattr(x, s)))
            if self.record:
                self._note(x, "obj", tuple(sig), children)
            return out
        try:
            red = x.__reduce_ex__(4)
        except (TypeError, ValueError, AttributeError, NotImplementedError, RuntimeError):
            red = None      # (what can't be reduced, a lock or an extension's handle, goes by its type name alone)
        if isinstance(red, tuple) and red:
            self._emit(f"reduce:{_name(t)};".encode())
            return [r if not hasattr(r, "__next__") else list(r) for r in red]
        self.opaque[_name(t)] += 1
        self._emit(f"opaque:{_name(t)};".encode())
        return []

    def _class(self, obj):
        mod = getattr(obj, "__module__", None)
        if isinstance(mod, str) and mod.split(".")[0] == PACKAGE:
            self.types.add(obj)

    def _occ(self, x, t):
        """An OpenCascade object: a surface or curve by points sampled on it, a point or vector by its coordinates,
        anything else by its type name (opaque)."""
        name = _name(t)
        try:
            if hasattr(x, "Bounds") and hasattr(x, "Value") and hasattr(x, "IsUPeriodic"):
                u0, u1, v0, v1 = x.Bounds()
                us, vs = _span(u0, u1, SAMPLES), _span(v0, v1, SAMPLES)
                pts = []
                for u in us:
                    for v in vs:
                        p = x.Value(u, v)
                        pts.append((p.X(), p.Y(), p.Z()))
                self._emit(f"occ-surface:{name}:{(u0, u1, v0, v1)!r}:{pts!r};".encode())
                return []
            if hasattr(x, "FirstParameter") and hasattr(x, "LastParameter") and hasattr(x, "Value"):
                a, b = x.FirstParameter(), x.LastParameter()
                pts = []
                for s in _span(a, b, SAMPLES + 2):
                    p = x.Value(s)
                    pts.append((p.X(), p.Y(), p.Z()))
                self._emit(f"occ-curve:{name}:{(a, b)!r}:{pts!r};".encode())
                return []
            if all(hasattr(x, k) for k in ("X", "Y", "Z")) and not hasattr(x, "Location"):
                self._emit(f"occ-xyz:{name}:{(x.X(), x.Y(), x.Z())!r};".encode())
                return []
        except Exception as e:      # (a surface that can't be evaluated there is digested by its type name alone)
            faults.caught(e)
        self.opaque[name] += 1
        self._emit(f"opaque:{name};".encode())
        return []


class _Token:
    __slots__ = ("data",)

    def __init__(self, data):
        self.data = data


_LAZY_OF = {}


def lazy_attrs(x):
    """The attributes of x that are OpenCascade objects it builds on demand from its own numbers (LAZY)."""
    t = type(x)
    if t not in _LAZY_OF:
        out = ()
        for (mod, cls), attrs in LAZY.items():
            m = sys.modules.get(mod)
            k = getattr(m, cls, None) if m is not None else None
            if isinstance(k, type) and issubclass(t, k):
                out += attrs
        _LAZY_OF[t] = frozenset(out)
    return _LAZY_OF[t]


def _name(t):
    return f"{getattr(t, '__module__', '?')}.{getattr(t, '__qualname__', getattr(t, '__name__', '?'))}"


def _slots(t):
    out = []
    for k in getattr(t, "__mro__", ()):
        s = k.__dict__.get("__slots__", ())
        if isinstance(s, str):
            s = (s,)
        out += [n for n in s if n not in ("__dict__", "__weakref__") and n not in out]
    return out


def _span(a, b, n):
    """n parameters across [a, b], an infinite or huge end clamped to the unit square's (a plane's domain)."""
    big = 1e6
    a = -1.0 if not math.isfinite(a) or abs(a) > big else a
    b = 1.0 if not math.isfinite(b) or abs(b) > big else b
    if b <= a:
        return [a]
    return [a + (b - a) * k / (n - 1) for k in range(n)]


def _set_order(s, skip_attrs=()):
    """A set's members in an order every process gives alike: atoms by type and value, anything else by a digest of
    its own (members equal by digest keep the order they iterate in: they emit the same bytes either way)."""
    def key(c):
        t = type(c)
        if t in _ATOMS:
            return (0, t.__name__, repr(c))
        return (1, digest(c, skip_attrs)[0], "")
    return sorted(s, key=key)


def walk(obj, skip_attrs=(), skip_of=None, record=False):
    """The Digest of one value, kept whole (its memo numbers, and with record its instances, signatures and links)."""
    d = Digest(skip_attrs, skip_of, record)
    d.add(obj)
    return d


def digest(obj, skip_attrs=()):
    """(hex digest, the package's classes and functions met, opaque type counts) of one value."""
    d = walk(obj, skip_attrs)
    return d.hexdigest(), d.types, d.opaque


def type_name(t):
    """A class's full name, as the saved marks record the class of the object each belongs on."""
    return _name(t)


# ---------------------------------------------------------------------------------------------------------------------
# Module state
# ---------------------------------------------------------------------------------------------------------------------

def _data_value(v):
    """Whether a module or class value is data (a value a run can change), not code."""
    return not isinstance(v, (types.ModuleType, types.FunctionType, type, types.BuiltinFunctionType, staticmethod,
                              classmethod, property, types.MemberDescriptorType, types.GetSetDescriptorType))


def state_items(names=None):
    """The package's module-level data (and the class-level data of its classes) as {(module, name): value}; names:
    only these (module, name) pairs (class attributes as (module, "Class.attr"))."""
    out = {}
    for modname, mod in list(sys.modules.items()):
        if mod is None or modname.split(".")[0] != PACKAGE or modname in EXEMPT:
            continue
        for k, v in list(vars(mod).items()):
            if k.startswith("__") or not _data_value(v):
                if isinstance(v, type) and getattr(v, "__module__", None) == modname:
                    for ck, cv in list(vars(v).items()):
                        if ck.startswith("__") or not _data_value(cv):
                            continue
                        key = (modname, f"{k}.{ck}")
                        if names is None or key in names:
                            out[key] = cv
                continue
            if names is None or (modname, k) in names:
                out[(modname, k)] = v
    return out
