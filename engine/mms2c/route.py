# Modified 2026-12-27: a field may be one that no indication rests on alone
# (Field.beside); the register refuses an indication that does (_within).
# Modified 2026-12-26 last: Tray.region, a tray for one region of a body.
# Modified 2026-12-26: a register that lists what each reading can say refuses an
# indication no file could meet (Registry.field, _answerable), and notes an answer nobody listed.
# Modified 2026-12-26 later: the engine's register fills itself at its
# first reading, whoever reads it, and one that isn't whole is an error (RegisterNotWhole): until then a body's tray was made with no cart
# to choose from unless something had loaded carts.py before. A tray's record names the carts it looked at at the start (looked_at).
# Modified 2026-12-17: Case.line says of an undecided exporter
# whether it was read in full or from the header only; Case.booked gives a field as booked, without the Asker's later reading.
# Modified 2026-12-17: a case may carry an Asker that reads a costly field
# (origin, mesh, the full exporter where the header left it open, units...) when, and only when, an indication of an adopted or
# asked-for cart or instrument needs it (_indicated), once per file; trial carts nobody asked for read nothing; an asked-for
# cart's note says whether its indication is met; the fitted corners' "remeshed ruled out" counts for the origin (Tray.later);
# the line tells decided, undecided (with why) and not read apart. With the route off nothing is read. A cart asked for
# "if indicated" ("?name" in MM_S2C_CARTS) is laid only where its indication is met, now or after a later reading.
# Modified 2026-12-26: other_tools(tray, general) names what the
# general cart would do differently on a body, so a second pass is made only for that (Instrument.acts, where a tool can't).
# Modified 2026-12-15: general(tray) gives the general cart's tray
# for a redo; FORCE_CARTS names carts asked for from outside (a benchmark arm, a test), laid as pull's forced ones.
"""The case, the cart and the tray: how the engine picks its tools from a reading of the mesh.

The frame (2026-12-13) is a surgical case. The case is defined first (how the mesh was made: identify's verdict),
a cart is pulled with the instruments that case is expected to need, one instrument is used per step, and something
unexpected means asking for one extra instrument by name. Here:

  Case        the readings of a file, a body or a region, each with its evidence; a body falls back on its file, a
              region on its body. Never changed in place: a finding made on the way gives a new case (amended).
  Instrument  one single-purpose tool, with its indication: the readings it requires. An undecided reading never
              stands for a value (the undecided rule), but it still carries what it rules out, and an indication
              may ask for exactly that (Not): "not a remesh" can be known where the exporter is not.
  Cart        a named list of instruments for one kind of file, with its own indication.
  Tray        what one body's conversion works from: the case, the carts pulled, the instruments laid out. Engine code
              asks it `has("name")` where it now reads a DESIGN_ switch, asks `call_for("name", why)` for an extra
              instrument, and tells it what each instrument did (`used`). `report()` is the record for the card.

An environment switch still wins over the cart (the surgeon's preference): the instrument's switch set to 1 lays it out
whatever the case, 0 keeps it away, unset leaves it to the cart. So every benchmark arm of today still runs as it does.
ROUTE_SWITCH unset or "off" pulls the general cart only: the engine as adopted, which is how this starts (report-only).

Nothing here looks at a mesh. The readings come from mms2c/identify (the verdict) and from the engine's own
measurements; this module only holds them, matches them and keeps the record. It imports nothing heavy, so the workers
and the app can load it, and a tray travels to a worker process as plain data (state / from_state)."""
import contextlib
import os
from dataclasses import dataclass, field, replace
from typing import Callable, Mapping, Optional, Tuple, Union

UNDECIDED = "undecided"
ROUTE_SWITCH = "MM_S2C_ROUTE"     # unset or "off": the general cart only; "on": carts by the case
STANDING_MARK = "MM_S2C_STANDING_SET"   # the switches mms2c/__init__.py STANDING set itself (not the user)
GENERAL = "general"                   # the cart every case gets: the engine as adopted
FORCE_CARTS = "MM_S2C_CARTS"      # carts asked for from outside (a benchmark arm, a test), comma-separated; a name
#                                       written "?name" is asked for if indicated: laid only where its indication is met
IF_INDICATED = "?"
TEST_FAIL_SWITCH = "MM_S2C_TEST_FAIL_CHECK"   # the test-only instrument's switch (carts.py test_fail_check; 1 forces it)
NOT_READ = "not read"                 # a field no reader looked at: undecided too
# Why a reading is undecided (the reader should tell the two apart). Too little: the part has not
# enough of what the field is read from (few curved rims), so tools that depend on the field have little to act on.
# Conflicting: enough was read and it disagrees, so the file is likely not one clean export.
TOO_LITTLE = "too little evidence"
CONFLICTING = "conflicting evidence"
LEVELS = ("file", "object", "body", "region")   # a case's level; each falls back on the one before it. "object": a 3MF
#                                       project's object, with its own exporter, precision and units; "body": the
#                                       ENGINE's body, after repair and the split, never a reader's own split
WITH_THE_FILE = "with the file"         # (Instrument.acts) asked only as the file is read, which a second pass doesn't repeat
WHERE_INDICATED = "where indicated"     # (Instrument.acts) its code does nothing where its indication is not met
STATES = ("adopted", "trial", "built", "planned")   # an instrument's or cart's standing; only "adopted" is laid out
#                                       without its switch: a trial instrument needs its switch or a forced cart


@dataclass(frozen=True)
class Reading:
    """One reading: its value, the evidence in one short line of plain words, how sure (0 to 1; None: not given), and
    `data`: the measurement behind it as plain data (numbers, lists, dicts), kept out of the log.

    The contract for whoever writes a reading: an undecided value is exactly UNDECIDED (or NOT_READ, or None). What was
    seen on the way to "undecided" goes in the evidence, never in the value: "undecided (Fusion on 2 of 3 objects)" as
    a value would count as decided and could pull a cart. A file whose objects or bodies disagree is undecided at the
    file's level, and each object or body carries its own value."""
    value: object
    evidence: str = ""
    sure: Optional[float] = None
    data: object = None
    ruled_out: Tuple = ()     # values the reader excludes though it can't name the value ("undecided
    #                           is still useful information because it ostensibly rules out certain things")

    because: str = ""         # why an undecided reading is undecided: TOO_LITTLE or CONFLICTING ("" if not said)

    @property
    def decided(self):
        return self.value is not None and self.value not in (UNDECIDED, NOT_READ)

    def rules_out(self, value):
        """Whether this reading excludes `value`: it names another value, or it is undecided but lists `value` among
        what it has ruled out. "Not read" excludes nothing."""
        if self.decided:
            return self.value != value
        return value in self.ruled_out


@dataclass(frozen=True)
class Case:
    """The readings of one file, body or region. `parent` is the case it falls back on for a field it doesn't read."""
    level: str
    name: str
    readings: Mapping[str, Reading] = field(default_factory=dict)
    parent: Optional["Case"] = None
    ask: Optional[object] = field(default=None, compare=False, repr=False)   # an Asker: the costly readings on demand

    def _asker(self):
        c = self
        while c is not None:
            if c.ask is not None:
                return c.ask
            c = c.parent
        return None

    def reading(self, key, ask=False):
        """The reading of a field, falling back on the parent case. ask: when nobody has read it yet (or only its cheap
        stand-in, the header's exporter, which left it open), read it now through the case's Asker and keep it. Only an
        indication asks (_indicated); the line and the record never read anything."""
        c, r = self, None
        while c is not None:
            r = c.readings.get(key)
            if r is not None:
                break
            c = c.parent
        a = self._asker()
        if a is not None:
            got = a.got(key) if not ask else (a.get(key) if a.may(key, r) else None)
            if got is not None:
                # (what was ruled out before the read, by a later reading, stays ruled out)
                more = tuple(v for v in (r.ruled_out if r is not None else ()) if v not in got.ruled_out)
                return replace(got, ruled_out=got.ruled_out + more) if more and not got.decided else got
        return r if r is not None else Reading(NOT_READ, "no reader looked at this")

    def booked(self, key):
        """The reading as booked, never what the Asker read later (the exporter from the header alone): for what must not
        start on a reading the route made fuller (booking.generator, while threads are parked)."""
        c = self
        while c is not None:
            if key in c.readings:
                return c.readings[key]
            c = c.parent
        return Reading(NOT_READ, "no reader looked at this")

    def get(self, key):
        return self.reading(key).value

    def decided(self, key):
        return self.reading(key).decided

    def rules_out(self, key, value):
        return self.reading(key).rules_out(value)

    def conflicting(self, key):
        """Whether this field is undecided because its evidence disagrees with itself: the file is then likely not
        one clean export, and what it was is asked of each object or body, not of the file."""
        return self.reading(key).because == CONFLICTING

    def amended(self, why, **readings):
        """A new case with these readings changed, for a finding made on the way (a region turns out noisy, a thread
        library is recognised). `why` goes into each new reading's evidence when it gives none."""
        new = dict(self.readings)
        for k, v in readings.items():
            r = v if isinstance(v, Reading) else Reading(v, why)
            new[k] = r if r.evidence else replace(r, evidence=why)
        return replace(self, readings=new)

    def child(self, level, name, **readings):
        assert LEVELS.index(level) > LEVELS.index(self.level), "a case's child is a finer level"
        return Case(level, name, {k: v if isinstance(v, Reading) else Reading(v) for k, v in readings.items()}, self)

    def line(self, keys=("origin", "exporter", "precision", "content", "mesh")):
        """The case in one line, three kinds apart: the decided readings first, then the undecided ones (read, with
        why: too little or conflicting evidence, and what they rule out), then those nobody read. A field whose booked
        reading is a cheap stand-in (the exporter from the header) says which it is when undecided: "read in full" when
        the full reading left it open too, "header only; full reading not asked" when nothing asked for the full one.
        Reads nothing."""
        rs = {k: self.reading(k) for k in keys}
        a = self._asker()

        def how(k):
            if a is None or k not in a.reread:
                return ""
            return "read in full" if a.got(k) is not None else "header only; full reading not asked"
        said = [f"{k} {r.value}" for k, r in rs.items() if r.decided]
        und = [k + (" (" + "; ".join(x for x in (how(k), r.because, "rules out " + ", ".join(map(str, r.ruled_out))
                                                 if r.ruled_out else "") if x) + ")"
                    if how(k) or r.because or r.ruled_out else "")
               for k, r in rs.items() if not r.decided and r.value != NOT_READ]
        nr = [k + (f" ({', '.join(map(str, r.ruled_out))} ruled out)" if r.ruled_out else "")
              for k, r in rs.items() if r.value == NOT_READ]
        parts = [", ".join(said)] if said else []
        parts += ["undecided: " + ", ".join(und)] if und else []
        parts += ["not read: " + ", ".join(nr)] if nr else []
        return "; ".join(parts)

    def as_dict(self):
        rd, booked = dict(self.readings), {}
        if self.ask is not None:          # (the readings read on demand travel as plain readings; the reader stays here)
            for k, r in self.ask.read().items():
                if k in self.readings:    # (the stand-in it replaced travels too: Case.booked must still give it)
                    booked[k] = self.readings[k]
                rd[k] = self.reading(k)

        def plain(r):
            return {"value": r.value, "evidence": r.evidence, "sure": r.sure, "data": r.data,
                    "ruled_out": list(r.ruled_out), "because": r.because}
        d = {"level": self.level, "name": self.name, "readings": {k: plain(r) for k, r in rd.items()},
             "parent": self.parent.as_dict() if self.parent else None}
        if booked:
            d["booked"] = {k: plain(r) for k, r in booked.items()}
        return d

    @staticmethod
    def from_dict(d):
        if d is None:
            return None
        def rdg(v):
            return Reading(v.get("value"), v.get("evidence", ""), v.get("sure"), v.get("data"),
                           tuple(v.get("ruled_out") or ()), _because(v))
        rd = {k: rdg(v) for k, v in d["readings"].items()}
        booked = {k: rdg(v) for k, v in (d.get("booked") or {}).items()}
        ask = None
        if booked:                        # (the fuller readings back in a reader-less Asker, the stand-ins as booked)
            ask = Asker(None, tuple(booked), tuple(booked))
            ask.cache = {k: rd[k] for k in booked}
            rd.update(booked)
        return Case(d["level"], d["name"], rd, Case.from_dict(d.get("parent")), ask=ask)

    @staticmethod
    def from_verdict(fields, level="file", name="the file", parent=None):
        """A case from identify's fields ({"origin": {"value", "evidence", "sure", "data"},...}); a field that isn't
        such a mapping is kept as a value without evidence. Evidence that isn't a line of text is the measurement, and
        goes to `data`."""
        rd = {}
        for k, v in fields.items():
            if isinstance(v, Mapping) and "value" in v:
                ev, data = v.get("evidence", ""), v.get("data")
                if not isinstance(ev, str):
                    ev, data = "", (ev if data is None else data)
                rd[k] = Reading(v["value"], ev, v.get("sure"), data, tuple(v.get("ruled_out") or ()), _because(v))
            else:
                rd[k] = Reading(v)
        return Case(level, name, rd, parent)


def _because(v):
    """A field's stated reason for being undecided. Only the two known reasons pass; anything else is a reader's
    fault and stops the run, so a third wording can't slip through unread."""
    b = v.get("because") or ""
    if b not in ("", TOO_LITTLE, CONFLICTING):
        raise ValueError(f"an undecided reading is because of {TOO_LITTLE!r} or {CONFLICTING!r}, not {b!r}")
    return b


@dataclass(frozen=True)
class Not:
    """An indication by exclusion: the field must rule these values out, whether or not its own value is known.
    `needs={"origin": Not("remeshed")}` is met by a file read as primary and by one whose origin is undecided but
    shown not to be a remesh; it is not met by a file nobody could rule a remesh out for."""
    values: Tuple

    def __init__(self, *values):
        object.__setattr__(self, "values", tuple(values))


Need = Union[Tuple, Callable[[object], bool], Not]


class Asker:
    """The costly readings of one file, read on demand ("a cart that needs one will ask for it"): `read_fn(key)`
    gives a Reading; each is read once and kept. `keys`: the fields it may read; `reread`: fields whose booking-time
    reading is a cheap stand-in that may be replaced when it left the field open (the exporter from the header alone).
    `times`: seconds per field. Pickled, it keeps what it read and drops the reader."""

    def __init__(self, read_fn, keys, reread=()):
        self.read_fn, self.keys, self.reread = read_fn, tuple(keys), tuple(reread)
        self.cache, self.times = {}, {}

    def may(self, key, r):
        if key not in self.keys:
            return False
        if key in self.cache:
            return True
        return r is None or r.value == NOT_READ or (key in self.reread and not r.decided)

    def got(self, key):
        return self.cache.get(key)

    def get(self, key):
        if key not in self.cache:
            import time
            t0 = time.perf_counter()
            self.cache[key] = self.read_fn(key)
            self.times[key] = round(time.perf_counter() - t0, 3)
        return self.cache[key]

    def read(self):
        return dict(self.cache)

    def __getstate__(self):
        return {"read_fn": None, "keys": self.keys, "reread": self.reread, "cache": self.cache, "times": self.times}

    def __setstate__(self, st):
        self.__dict__.update(st)
        if self.read_fn is None:
            self.keys = tuple(k for k in self.keys if k in self.cache)    # (no reader here: only what was read)


def _indicated(needs, case):
    """Whether a case meets an indication, and why not. A field's allowance is a tuple of values or a test of the
    value (the field must then be decided), or Not(...) (the field must rule those values out, decided or not). An
    empty indication is met by every case. A field nobody has read is read now when the case can (its Asker)."""
    for key, allow in needs.items():
        r = case.reading(key, ask=True)
        if isinstance(allow, Not):
            left = [v for v in allow.values if not r.rules_out(v)]
            if left:
                return False, f"{key} does not rule out {', '.join(map(str, left))}"
            continue
        if not r.decided:
            return False, f"{key} is undecided"
        ok = allow(r.value) if callable(allow) else r.value in allow
        if not ok:
            return False, f"{key} is {r.value}"
    return True, ""


@dataclass(frozen=True)
class Instrument:
    """One tool. name: what engine code asks the tray for. stage: where in the conversion it works (the engine map's
    rows). does: one line in plain words, for the user's log. needs: its indication. switch: the environment variable
    that forces it (1) or keeps it away (0). on_demand: may be called for on the way though no cart laid it out.
    state: its standing (STATES). routed: its engine code asks the tray (has) in place of reading its switch, so with
    the route on a "1" that STANDING set is not the user's and the route decides. acts: why a second
    pass on the general cart can't feel this tool though the two trays answer differently on it (WITH_THE_FILE,
    WHERE_INDICATED; other_tools); "" claims nothing, and such a tool earns the body its second pass."""
    name: str
    stage: str
    does: str
    needs: Mapping[str, Need] = field(default_factory=dict)
    switch: Optional[str] = None
    on_demand: bool = False
    state: str = "trial"
    routed: bool = False
    acts: str = ""

    def indicated(self, case):
        return _indicated(self.needs, case)


@dataclass(frozen=True)
class Cart:
    """A named list of instruments for one kind of file. needs: the readings that call it. adds: the instruments it
    lays out besides the general cart's. order: stages run in another order than the general cart's (None: the same)."""
    name: str
    needs: Mapping[str, Need] = field(default_factory=dict)
    adds: Tuple[str, ...] = ()
    order: Optional[Tuple[str, ...]] = None
    state: str = "trial"


class RegisterNotWhole(RuntimeError):
    """The register was read before everything was entered, or something was entered after it was read. Never taken for
    "no cart fits this case": the two looked alike once, and a route that chose nothing passed for one that changed nothing."""


class UnknownReading(ValueError):
    """An indication asks for a field or an answer no reader gives, or a reader gave an answer nobody listed. Never taken for
    "not met": a cart whose condition was misspelt was simply never laid, on any file, and nothing said so (2026-12-26)."""


@dataclass(frozen=True)
class Field:
    """What one field of the case can say. answers: the values its reader gives when it decides; rules_out: values it can
    only exclude (the fitted corners exclude "remeshed" and never name an origin); whole: `answers` is the full list. Not
    whole: the reader puts numbers or names of its own into the value (the precision), and `answers` holds one of each form.
    beside: None, or the readings one of which an indication on this field must ask for too, each with the answers that will do. Empty: no
    reading will do, and nothing can be chosen on the field (it is for the record and the user)."""
    answers: Tuple = ()
    rules_out: Tuple = ()
    whole: bool = True
    beside: Optional[Mapping[str, Tuple]] = None


class Registry:
    """Every instrument and cart, by name. fill: what enters them all and then closes the register (the engine's: carts.py,
    _fill_engine); it is called at the first reading of.instruments or.carts, so no reader has to load anything first and
    none can find the register unfilled. Without fill (a test's own register) it holds what was entered so far."""

    def __init__(self, fill=None):
        self._fill, self._whole = fill, fill is None
        self._clear()

    def _clear(self):
        self._instruments, self._carts, self._fields = {}, {GENERAL: Cart(GENERAL, state="adopted")}, {}

    def _filled(self):
        if not self._whole:
            try:
                self._fill()
            finally:
                if not self._whole:
                    self._clear()           # (entered again from the start at the next reading, never half; the error goes on)
            if not self._whole:
                raise RegisterNotWhole("the register of tools and carts was read before all of them were entered")
        return self

    @property
    def instruments(self):
        return self._filled()._instruments

    @property
    def carts(self):
        return self._filled()._carts

    def close(self):
        """Everything is entered (carts.py's last word). An empty register can't be closed."""
        if not self._instruments or len(self._carts) < 2:
            raise RegisterNotWhole("nothing was entered in the register of tools and carts")
        for x in (*self._instruments.values(), *self._carts.values()):      # (again: an entry may stand before its fields)
            self._answerable(x.name, x.needs)
        self._whole = True

    def _open(self, name):
        if self._fill is not None and self._whole:
            raise RegisterNotWhole(f"{name} was entered after the register was closed: trays made before would miss it")

    def field(self, name, answers=(), rules_out=(), whole=True, beside=None):
        """Enters what a field of the case can say. Once a register holds any field, every indication in it is checked
        against them (_answerable); a register without one (a test's own) takes any."""
        self._open(name)
        assert name not in self._fields, f"field {name} is entered twice"
        self._fields[name] = Field(tuple(answers), tuple(rules_out), whole, beside)

    def _answerable(self, name, needs):
        """Stops at an indication no file could ever meet: a field nobody reads, a value its reader never gives, a test
        that no answer passes."""
        for key, allow in needs.items() if self._fields else ():
            f = self._fields.get(key)
            if f is None:
                raise UnknownReading(f"{name} asks for the reading {key!r}, which no reader makes (known: {', '.join(sorted(self._fields))})")
            if f.beside is not None and not any(self._within(needs.get(k), k, ok) for k, ok in f.beside.items()):
                also = " or ".join(f"{k} {', '.join(map(repr, ok))}" for k, ok in f.beside.items())
                raise UnknownReading(f"{name} rests on the reading {key!r}, which may not choose a tool by itself: " +
                                     (f"it must ask for {also} too" if also else "no reading we have backs it"))
            if callable(allow) and not isinstance(allow, Not):
                if not any(allow(a) for a in f.answers):
                    raise UnknownReading(f"{name} tests {key} in a way that none of its answers passes: {', '.join(map(repr, f.answers))}")
                continue
            if isinstance(allow, str):
                raise UnknownReading(f"{name} gives {key} one word where a list of answers belongs: ({allow!r},)")
            can = f.answers + (f.rules_out if isinstance(allow, Not) else ())
            for v in allow.values if isinstance(allow, Not) else allow:
                if v not in can:
                    raise UnknownReading(f"{name} asks for {key} {v!r}, which its reader never says (it can say: {', '.join(map(repr, can))})")

    def _within(self, allow, key, ok):
        """Whether an indication on `key` can be met by the answers `ok` alone (Field.beside)."""
        if allow is None or isinstance(allow, (Not, str)) or key not in self._fields:
            return False
        if callable(allow) and not self._fields[key].whole:
            return False           # (a test may let an answer through that the list doesn't hold)
        met = [a for a in self._fields[key].answers if allow(a)] if callable(allow) else list(allow)
        return bool(met) and all(a in ok for a in met)

    def _listed(self, case):
        """Notes on a case's answers that its field's list doesn't hold: the reader's wording moved, and an indication that
        names the old one would never be met again. Stops a strict run (tests, benchmarks); reads nothing."""
        out = []
        for key, f in self._fields.items():
            r = case.reading(key)
            if f.whole and r.decided and r.value not in f.answers:
                out.append((key, f"{r.value!r} is not among the answers listed for it in carts.py"))
        if out and os.environ.get("MM_S2C_STRICT") == "1":
            raise UnknownReading("; ".join(f"{k}: {w}" for k, w in out))
        return out

    def instrument(self, name, stage, does, needs=None, switch=None, on_demand=False, state="trial", routed=False,
                   acts=""):
        self._open(name)
        assert name not in self._instruments, f"instrument {name} is registered twice"
        assert state in STATES and acts in ("", WITH_THE_FILE, WHERE_INDICATED)
        self._answerable(name, dict(needs or {}))
        ins = Instrument(name, stage, does, dict(needs or {}), switch, on_demand, state, routed, acts)
        self._instruments[name] = ins
        return ins

    def cart(self, name, needs=None, adds=(), order=None, state="trial"):
        self._open(name)
        assert name not in self._carts, f"cart {name} is registered twice"
        assert state in STATES
        for a in adds:
            assert a in self._instruments, f"cart {name} adds an instrument nobody registered: {a}"
        self._answerable(name, dict(needs or {}))
        c = Cart(name, dict(needs or {}), tuple(adds), order, state)
        self._carts[name] = c
        return c

    def pull(self, case, forced=(), env=None, wanted=()):
        """The tray for a case. With the route off, the general cart only. Otherwise every adopted cart whose
        indication the case meets, plus the carts in `forced` (a preset, a user's choice, a benchmark arm), each named
        with why. Adopted instruments with an indication of their own are laid out when the case meets it. `wanted`
        (and "?name" in FORCE_CARTS): carts asked for if indicated, laid only where the case meets their indication,
        now or after a later reading, whether the route is on or not."""
        env = os.environ if env is None else env
        names = [c.strip() for c in env.get(FORCE_CARTS, "").split(",") if c.strip()]
        forced = tuple(forced) + tuple(c for c in names if not c.startswith(IF_INDICATED))
        wanted = tuple(wanted) + tuple(c[len(IF_INDICATED):].strip() for c in names if c.startswith(IF_INDICATED))
        self._filled()                    # (route on or off: an engine without its tools stops here)
        for c in forced + wanted:
            assert c in self.carts, f"a cart nobody registered was asked for: {c}"
        tray = Tray(case, self, env=env)
        tray.wanted = tuple(c for c in wanted if c not in forced)
        tray.note("cart", GENERAL, "every case")
        if env.get(ROUTE_SWITCH, "off") != "on" and not forced and not tray.wanted:
            tray.note("route", "off", f"{ROUTE_SWITCH} is not on: the engine as adopted")
            return tray
        self._lay_met(tray, forced)
        tray.looked_at = [name for what, name, _ in tray.events if what in ("cart", "cart left") and name != GENERAL]
        return tray

    def _lay_met(self, tray, forced=(), keys=None, after=""):
        """Lays out on the tray the carts and instruments its case now calls for that it doesn't hold yet. keys: only
        those whose indication reads one of these fields (a later reading; None: all). after: said in the reason."""
        when = f" after {after}" if after else ""
        full = tray.env.get(ROUTE_SWITCH, "off") == "on" or bool(forced)   # (as before: the route on, or a cart forced)
        if len(self.carts) < 2 and not self.instruments:
            raise RegisterNotWhole("a tray was asked for from a register with nothing in it")
        for c in self.carts.values():
            if c.name == GENERAL or c.name in tray.carts or (keys is not None and not set(c.needs) & set(keys)):
                continue
            wanted = c.name in tray.wanted
            if c.name not in forced and not wanted and c.state != "adopted":
                continue          # (a trial cart nobody asked for: its fields are not read for it)
            if not wanted and not full:
                continue          # (route off and nothing forced: only the carts asked for if indicated)
            ok, why_not = _indicated(c.needs, tray.case)
            if c.name in forced:
                tray.lay(c, "asked for" + ("" if not c.needs else "; its indication is met" + when if ok else
                                           f"; its indication is not met: {why_not}{when}"))
            elif wanted and ok:
                tray.lay(c, "asked for if indicated; its indication is met" + when)
            elif wanted:
                tray.note("cart left", c.name, f"asked for if indicated; {why_not}{when}")
            elif c.state == "adopted" and ok:
                tray.lay(c, "its indication is met" + when)
            elif c.state == "adopted":
                tray.note("cart left", c.name, why_not + when)
        for ins in self.instruments.values() if full else ():
            if ins.state == "adopted" and ins.needs and ins.name not in tray.laid and \
                    (keys is None or set(ins.needs) & set(keys)):
                ok, why_not = ins.indicated(tray.case)
                if ok:
                    tray.laid[ins.name] = "its indication is met" + when
        said = {name for what, name, _ in tray.events if what == "answer not listed"}      # (once a field: every later reading looks again)
        for key, why in self._listed(tray.case) if full else ():
            if key not in said:
                tray.note("answer not listed", key, why + when)


class Tray:
    """What one body's conversion works from. Engine code never reads the registry or the case's fields to decide on a
    tool: it asks the tray, and the tray keeps the record."""

    def __init__(self, case, registry, env=None):
        self.case, self.registry = case, registry
        self.env = os.environ if env is None else env
        self.carts, self.laid, self.events = [GENERAL], {}, []
        self.order, self.order_from = None, None      # (stage order asked for by a laid cart; None: the general one)
        self.wanted = ()                               # (carts asked for if indicated: looked at again after a later reading)
        self.looked_at = None                          # (the special carts weighed when the tray was made; None: nothing chosen, the route off)

    def note(self, what, name, why=""):
        self.events.append((what, name, why))

    def lay(self, cart, why):
        self.carts.append(cart.name)
        self.note("cart", cart.name, why)
        for a in cart.adds:
            self.laid.setdefault(a, f"on the {cart.name} cart")
        if cart.order is not None:
            # A file belongs to several groups at once, so several carts are laid together. Their tools add up, but
            # the stages can run in one order only: two carts that each ask for their own are a fault in the
            # registry, to be settled there (one cart for the combination), never by whichever came first.
            if self.order is not None and self.order != cart.order:
                raise ValueError(f"the carts {self.order_from} and {cart.name} each ask for their own stage order")
            self.order, self.order_from = cart.order, cart.name

    def later(self, stage, name=None, **readings):
        """A reading made on the way, after `stage` (a measurement the engine has only once that stage has run: the
        chords' sag against the fit tolerance once the features gave the mesh's accuracy; later, the refined origin and
        the thread answers). Returns a new tray working from the case with these readings (a body's own case: name,
        when given, names it; several of the engine's bodies can share their part's tray, so this one is never changed
        in place). It keeps what this tray laid out, which a tool may have used already, and with the route on adds the
        carts and instruments whose indication reads one of these fields and is now met. With the route off the
        reading is only recorded: the engine as adopted. Measured whatever the route decides."""
        fitted = readings.get("fitted")
        if isinstance(fitted, Reading) and "remeshed" in fitted.ruled_out and "origin" not in readings:
            # (the fitted corners rule a remesh out: that counts for the origin, so Not("remeshed") is met; the
            # origin's own value, read or not, stays as it was)
            o = self.case.reading("origin")
            if not o.decided and "remeshed" not in o.ruled_out:
                readings = dict(readings, origin=replace(
                    o, ruled_out=o.ruled_out + ("remeshed",),
                    evidence=(o.evidence + "; " if o.evidence else "") + "remeshed ruled out by the fitted corners"))
        case = self.case.amended(f"read after {stage}", **readings)
        if name is not None and name != case.name:
            case = replace(case, name=name)
        t = Tray(case, self.registry, env=self.env)
        t.carts, t.laid, t.events = list(self.carts), dict(self.laid), list(self.events)
        t.order, t.order_from = self.order, self.order_from
        t.wanted, t.looked_at = self.wanted, self.looked_at
        for k in readings:
            r = case.readings[k]
            t.note("reading", k, f"{r.value} (after {stage})")
        if self.env.get(ROUTE_SWITCH, "off") == "on" or self.wanted:
            self.registry._lay_met(t, keys=tuple(readings), after=stage)
        return t

    def region(self, name):
        """A tray for one region of this tray's body: a case of its own under the body's, with everything laid out here. Readings of
        the region then go on it with `later`, and this tray stays as it is (step 6)."""
        t = Tray(self.case.child("region", name), self.registry, env=self.env)
        t.carts, t.laid, t.events = list(self.carts), dict(self.laid), list(self.events)
        t.order, t.order_from, t.wanted, t.looked_at = self.order, self.order_from, self.wanted, self.looked_at
        return t

    def has(self, name):
        """Whether this instrument is to be used on this case: its switch decides when set (1 or 0), else whether a
        cart laid it out. An unknown name is a bug, not a quiet "no"."""
        ins = self.registry.instruments[name]
        forced = self.forced(ins)
        if forced == "1":
            return True
        if forced == "0":
            return False
        return name in self.laid

    def forced(self, ins):
        """The instrument's switch as the user set it: "1", "0" or None. A routed instrument's switch set by STANDING (not
        the user) counts as unset when the route is on, so the route decides."""
        if not ins.switch:
            return None
        v = self.env.get(ins.switch)
        if ins.routed and self.env.get(ROUTE_SWITCH, "off") == "on" and \
                ins.switch in self.env.get(STANDING_MARK, "").split(","):
            return None
        return v

    def call_for(self, name, why):
        """An extra instrument, asked for on the way because of a finding. Given when the instrument is one that may
        be called for and its switch doesn't keep it away; noted either way, with the reason, for the user's log."""
        ins = self.registry.instruments[name]
        if self.has(name):
            return True
        kept_away = self.forced(ins) == "0"
        if ins.on_demand and ins.state in ("adopted", "trial") and not kept_away:
            self.laid[name] = f"called for: {why}"
            self.note("called for", name, why)
            return True
        self.note("refused", name, why + ("" if ins.on_demand else " (not an instrument to call for)"))
        return False

    def used(self, name, outcome, why=""):
        """What an instrument did: "used", "declined" (it looked and left things as they were) or "failed"."""
        assert outcome in ("used", "declined", "failed")
        assert name in self.registry.instruments
        self.note(outcome, name, why)

    def report(self):
        """The record for the card and the user's log: the case in a line, the carts, what was laid out and why, and
        what each instrument did. looked_at: the special carts weighed when the tray was made, laid or left; None where
        nothing was to be chosen (the route off). A proof of the route counts them."""
        return {"case": self.case.line(), "carts": list(self.carts), "looked_at": self.looked_at, "laid": dict(self.laid),
                "events": [list(e) for e in self.events]}

    def state(self):
        """Plain data for a worker process (the register fills itself there at its first reading)."""
        return {"case": self.case.as_dict(), "carts": list(self.carts), "laid": dict(self.laid), "wanted": list(self.wanted),
                "looked_at": self.looked_at}

    @staticmethod
    def from_state(state, registry, env=None):
        t = Tray(Case.from_dict(state["case"]), registry, env=env)
        t.carts, t.laid = list(state["carts"]), dict(state["laid"])
        t.wanted, t.looked_at = tuple(state.get("wanted") or ()), state.get("looked_at")
        return t


def general(tray, why="redone on the general cart after a failed check"):
    """The general cart's tray for this tray's case: the engine as adopted, exactly as with the
    route off (every switch as the user and STANDING set it, no cart asked for), for a body redone once on it."""
    env = dict(tray.env)
    env[ROUTE_SWITCH] = "off"
    env.pop(FORCE_CARTS, None)
    t = Tray(tray.case, tray.registry, env=env)
    t.note("cart", GENERAL, why)
    return t



def other_tools(tray, other):
    """What converting this tray's body again from `other` (its general cart's tray) would do differently: the names of the
    instruments the two trays answer differently on, and the order of the stages when that differs. Empty: a second pass
    would repeat the first. The standing switches give the general cart nearly every tool the special carts lay, so with
    the route on 4 of 46 files were converted twice to the same shape, for 8 to 484 s each (12-26).
    A different answer is left out only where the instrument's own mark says a second pass can't feel it: asked as the
    file is read (WITH_THE_FILE), or a tool the first pass left away where its reading is not met and its code does
    nothing (WHERE_INDICATED). An instrument nobody marked counts."""
    out = []
    for name, ins in tray.registry.instruments.items():
        if tray.has(name) == other.has(name) or ins.acts == WITH_THE_FILE:
            continue
        if ins.acts == WHERE_INDICATED and not tray.has(name) and not ins.indicated(tray.case)[0]:
            continue
        out.append(name)
    if tray.order != other.order:
        out.append("the order of the stages")
    return out


def _fill_engine():
    from . import carts  # noqa: F401  (enters every tool and cart of the engine as it is imported, and closes the register)


REGISTRY = Registry(fill=_fill_engine)
_NOW = [None]


def current():
    """The tray of the body being converted in this process, or a general tray when none was set (a tool run alone, a
    test): the engine as adopted."""
    if _NOW[0] is None:
        return Tray(Case("file", "no case read"), REGISTRY)
    return _NOW[0]


@contextlib.contextmanager
def working_from(tray):
    """This process converts from this tray until the block ends (one body at a time per process)."""
    before, _NOW[0] = _NOW[0], tray
    try:
        yield tray
    finally:
        _NOW[0] = before


def has(name):
    return current().has(name)
