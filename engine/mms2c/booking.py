# Modified 2026-12-27 (with DESIGN_LIST_ORDER=1, off by default): a file whose exporter stays
# undecided when read in full is asked whose order its triangles are listed in (identify/listorder.py).
# Modified 2026-12-27, night (with DESIGN_PRINT_COARSER=1, standing on): the precision reading hands on how far its print can put a value
# off, for the sentence the user reads (kinds._said_print).
# Modified 2026-12-26 later: the readings after the features are made from the table of
# kinds (kinds.py): after_features; region reads a kind on one region; a body's record names its columns on the engine map.
# Modified 2026-12-26 (data only): a 3MF's stated unit is kept in the file's and the object's case (stated_unit)
# and in the record; nothing reads it yet, and the case line doesn't name it.
# Modified 2026-12-25 (with DESIGN_GRID_STEP=1, standing on): written_step puts the step reading
# of the object a body was cut from on the body's case, and rounding asks from that case.
# Modified 2026-12-25: rounding, a body's "rounding" reading after the features, kept in the record beside its chords.
# Modified 2026-12-17: with the route on, file_case reads the full
# exporter at once where the header left it open; generator keeps to the header's exporter while threads are parked.
# Modified 2026-12-17: the file's case carries an Asker (asker) over
# identify's reader of the file, made at its first need, for the costly fields; a split part's copy may read only the shape;
# the record gives the seconds per field read on demand (read_on_demand).
# Modified 2026-12-15 (report-only): generator books the part's "generator" reading after the
# thread pass (only on OpenSCAD files with threads found); the later
# record and line carry it.
# Modified 2026-12-15 (the origin reading after the features, report-only): fitted books the part's
# "fitted" reading (identify/fitted.py) through route.Tray.later; the later record and line carry it beside the booking-time
# origin reading, the disagreement shown, nothing overwritten.
# Modified 2026-12-14: the precision on a case is the writer reading as measured, whatever the
# engine used (Writer.as_measured: the print reading's indication must not read the tool's own output); the record carries
# the tray's line for the print reading (print_reading).
# Modified 2026-12-14: each body's record carries the thread pass's own
# answer (threads), from its case's content data.
# booking.py: new 2026-12-14. Report-only: the cases and
# trays are made and travel with the work; nothing in the engine reads them yet.
"""The booking: the case of a file, of a 3MF project's objects and of each body the
engine converts, made from the cheap readings, and each body's tray (route.REGISTRY.pull: with the route off, the
general cart, which is the engine as adopted).

One measurement per field: the precision is the engine's own reading (mmm.precision's writer reading,
made when the file is loaded), never the reader's; the exporter is read from the writer's traces alone (identify,
header only, no triangles); the content (the flat share) is read on the engine's own bodies, after repair and the
split, where they are made (merged._Route). The costly readings (origin, the exporter's arc rules, units) are not read
here: a cart that needs one will ask for it.

A split project's part is converted in a process of its own on a copy of its mesh, whose header is ours: the file's
case and the part's object case are made in the starting process and handed in (hand), as the writer reading is."""
import contextlib
import os
from dataclasses import replace

import numpy as np

from . import route as R
from .kinds import AFTER_FEATURES, columns, measured
from mmm import faults

_HANDED = [None]   # {"file": a case as plain data, "object": one or None}: a split part's cases, from the starting process
LINE_KEYS = ("exporter", "precision", "content", "origin", "mesh")   # the readings the case line names (route.Case.line)


def hand(cases):
    """The cases the starting process made for this part (or None to drop them)."""
    _HANDED[0] = cases


def handed():
    return _HANDED[0]


def precision_reading(w, whose="the engine's own reading of the file"):
    if w is None:
        return R.Reading(R.UNDECIDED, "no writer reading: no values to read")
    m = w.as_measured()
    data = {"writer": repr(m)}
    if m is not w:
        data["used"] = repr(w)
    if getattr(w, "route_line", ""):
        data["route"] = w.route_line
    from . import kinds as K
    if K.SURER:
        data["drawn"] = bool((getattr(m, "step", None) or getattr(w, "step", None) or {}).get("drawn"))      # (drawn on round numbers: the file lost nothing; for kinds._said_print)
    if K.PRINT_COARSER:
        data["off"] = m.u_abs       # (how far the print alone can put a value off: half its last digit; for kinds._said_print)
    return R.Reading(m.kind, whose, None, data)


def stated_unit(words):
    """The "stated_unit" reading: the unit a 3MF itself names (words: what each mesh element's model part states, None
    where it states none; read3mf.Written.stated). It settles the unit the numbers are written in, never the system the
    part was designed in: an inch design is often written in millimetres. Undecided where the file states none or a word
    the format doesn't know (read as millimetres, the format's default), or where its elements differ. Data only."""
    from .read3mf import UNITS
    seen = sorted(set(words), key=lambda w: (w is not None, w or ""))
    data = {"stated": seen, "mm": [UNITS.get(w, 1.0) for w in seen]}
    if len(seen) > 1:
        return R.Reading(R.UNDECIDED, f"the objects differ: {', '.join('none stated' if w is None else w for w in seen)}",
                         None, data, (), R.CONFLICTING)
    w = seen[0]
    if w in UNITS:
        return R.Reading(w, "the 3MF states it", None, data)
    return R.Reading(R.UNDECIDED, ("the 3MF states no unit" if w is None else f"the 3MF states {w!r}, no unit of the format's")
                     + ": read as millimetres, the format's default", None, data, (), R.TOO_LITTLE)


COSTLY = ("units", "exporter", "origin", "mesh", "layout", "remesh", "grid", "corners", "list_order")   # (identify's COSTLY: read on demand)
SHAPE = ("origin", "mesh", "layout", "remesh", "corners")   # what a split part's copy can still tell (its header is ours)


def asker(path, keys, reread=()):
    """The file's costly readings on demand (route.Asker): identify's own reader of the file (made at the first need,
    so nothing is loaded or kept when nothing asks), one field at a time, each read once; only an indication of a cart
    or instrument the case is checked for asks (route._indicated), so with the route off and nothing asked for nothing
    is read. A reader that fails gives "not read" with the reason."""
    held = []

    def read(key):
        try:
            if not held:
                from .identify import verdict as VD
                held.append(VD.Reader(str(path)))
            f = held[0].field(key)
        except Exception as e:
            faults.caught(e)
            f = {"value": R.NOT_READ, "evidence": f"the {key} reader failed ({type(e).__name__})"}
        return R.Case.from_verdict({key: f}).readings[key]
    return R.Asker(read, keys, reread)


def file_case(path, writer, stated=()):
    """The file's case: the exporter from the writer's traces (header only), the precision from the engine's reading
    (writer), the unit a 3MF states (stated: stated_unit's words; none for any other file), and the costly fields on
    demand (asker; the full exporter reading where the header left it open). A split part's process gets the one handed
    in, and may read only the shape on its copy."""
    h = _HANDED[0]
    if h is not None:
        case = R.Case.from_dict(h["file"])
        a = asker(path, [k for k in SHAPE if case.reading(k).value == R.NOT_READ])
        if case.ask is not None:          # (what the starting process read in full beyond its booking stays read)
            a.cache.update(case.ask.cache)
            a.keys = a.keys + tuple(k for k in case.ask.cache if k not in a.keys)
            a.reread = tuple(case.ask.reread)
        return replace(case, ask=a)
    from .identify import verdict as VD
    try:
        ex = VD.Reader(str(path)).field("exporter_header")
    except Exception as e:
        faults.caught(e)
        ex = {"value": R.NOT_READ, "evidence": f"the header reader failed ({type(e).__name__})"}
    case = R.Case.from_verdict({"exporter": ex}, "file", os.path.basename(str(path)))
    case = case.amended("", precision=precision_reading(writer))
    if stated:
        case = case.amended("", stated_unit=stated_unit(stated))
    case = replace(case, ask=asker(path, COSTLY, ("exporter",)))
    if os.environ.get(R.ROUTE_SWITCH, "off") == "on" and not case.reading("exporter").decided:
        # With the route on, the case line is the statement the user reads ("a Fusion primary export,..."): the
        # exporter is read in full at once where the header left it open (0.1 to 1.8 s on the 16 parts and test part 12,
        # about 0 s when origin is read too), whether or not a cart asks for it.
        case.reading("exporter", ask=True)
        from .identify import listorder
        if listorder.ON and not case.reading("exporter").decided:
            case.reading("list_order", ask=True)     # (DESIGN_LIST_ORDER: for the record and the sentence alone; no cart may ask for it)
    return case


def object_case(file, name, writer, stated=()):
    """A 3MF object's case: its own precision (the engine's reading of its values as written, carried to where they are
    placed) and the unit stated for it (stated: stated_unit's words); the rest falls back on the file's."""
    own = {"stated_unit": stated_unit(stated)} if stated else {}
    return file.child("object", name, precision=precision_reading(writer, "the engine's reading of this object"), **own)


def handed_object():
    h = _HANDED[0]
    return R.Case.from_dict(h["object"]) if h is not None and h.get("object") else None


def body_cases(parents, pts, groups):
    """Each body's case, a child of its parent (the object's case, or the file's): the content read on the body's own
    triangles (groups: each body's triangles, rows of corner numbers into pts)."""
    from .identify import verdict as VD
    out = []
    for gi, (parent, g) in enumerate(zip(parents, groups)):
        try:
            used, inv = np.unique(np.asarray(g), return_inverse=True)
            content = VD.read_body(pts[used], inv.reshape(-1, 3), ("content",))["content"]
        except Exception as e:
            faults.caught(e)
            content = {"value": R.NOT_READ, "evidence": f"the content reader failed ({type(e).__name__})"}
        rd = R.Case.from_verdict({"content": content}).readings
        out.append(parent.child("body", f"body {gi + 1}", **rd))
    return out


def with_content(file, bodies):
    """The file's case with the content its bodies agree on (undecided where they differ, each body keeping its own)."""
    vs = {str(b.readings["content"].value) for b in bodies if b.readings["content"].decided}
    if len(vs) == 1 and all(b.readings["content"].decided for b in bodies):
        return file.amended("every body reads so", content=R.Reading(vs.pop(), "every body reads so"))
    return file.amended("", content=R.Reading(R.UNDECIDED, f"the bodies differ: {', '.join(sorted(vs))}" if vs else
                                              "no body read"))


def trays(cases):
    return [R.REGISTRY.pull(c) for c in cases]


def lines(file, trays_):
    """The log's lines: one for the file, one for each body whose case reads differently."""
    first = file.line(LINE_KEYS)
    out = [f"The case: {first}; carts: {', '.join(trays_[0].carts) if trays_ else R.GENERAL}"]
    for t in trays_:
        if t.case.line(LINE_KEYS) != first or t.carts != [R.GENERAL]:
            out.append(f"{t.case.name.capitalize()}"
                       + (f" ({t.case.parent.name})" if t.case.parent is not None and t.case.parent.level == "object" else "")
                       + f": {t.case.line(LINE_KEYS)}; carts: {', '.join(t.carts)}")
    return out


def record(file, trays_, seconds=None):
    """The record for the result and the bench card: the file's case line, each body's tray report, and the seconds
    the booking took (the time step 3 adds)."""
    pd = file.reading("precision").data
    a = file._asker()
    return {"file": file.line(LINE_KEYS), "seconds": seconds,
            "read_on_demand": dict(a.times) if a is not None else {},
            "stated_unit": _stated_entry(file),
            "print_reading": pd.get("route") if isinstance(pd, dict) else None, "bodies": [dict(t.report(), body=t.case.name,
                                                           object=t.case.parent.name if t.case.parent is not None and
                                                           t.case.parent.level == "object" else None,
                                                           threads=_threads(t.case))
                                                      for t in trays_]}


def _stated_entry(case):
    """The "stated_unit" reading for the record; None for a file that is no 3MF."""
    r = case.reading("stated_unit")
    return None if r.value == R.NOT_READ else {"value": r.value, "evidence": r.evidence, "data": r.data}


def _threads(case):
    """The thread pass's own answer for this body (features._thread_answer), or None where the pass didn't record one
    (an analysis taken up from the cache, a body too small to look at)."""
    d = case.reading("content").data
    return d.get("threads") if isinstance(d, dict) else None


def written_step(case, reading):
    """(DESIGN_GRID_STEP) The body's case with the step reading of the object it was cut from (mmm/gridstep.read, plain data;
    None: the object has none), where mmm/precision.written finds it at every later stage."""
    said = "no step" if reading is None else "drawn on round numbers" if reading["drawn"] else f"{reading['step']:.6g}"
    return case.amended("", written_step=R.Reading(said, reading["why"] if reading else "the object's values show none", None, reading))


def _measured(kind, tray, what):
    """A kind's own measurement (kinds.py) of a body or a region; one that fails is "not read", with the reason."""
    try:
        with R.working_from(tray) if tray is not None else contextlib.nullcontext():
            return kind.measure(what)
    except Exception as e:
        faults.caught(e)
        return R.Reading(R.NOT_READ, f"the {kind.reads} measurement failed ({type(e).__name__})")


def after_features(tray, body, tol, plain, acc, name, only=None, kinds=None):
    """Each kind of file that is measured on a body after its features (kinds.AFTER_FEATURES; the features give
    the mesh's accuracy, which tightens the fit tolerance) is read, and the tray pulled again for what it calls
    (route.Tray.later). tray None (a body front booked no case for): a general tray of its own. tol: the tolerance the
    pipeline gives the body's segmentation (body_tol, "cad"); plain: before the accuracy tightened it; acc: that accuracy (None:
    not measured). The kinds' order in the table is the order they are read in."""
    from . import kinds as K
    if tray is None:
        tray = R.REGISTRY.pull(R.Case("body", name))
    what = K.Body(tuple(body), tol, plain, acc)
    for k in K.measured(K.AFTER_FEATURES, K.KINDS if kinds is None else kinds):
        if only in (None, k.reads):
            tray = tray.later("the features", name=name, **{k.reads: _measured(k, tray, what)})
    return tray


def chords(tray, body, tol, plain, acc, name):
    """The body's "chords" reading alone."""
    return after_features(tray, body, tol, plain, acc, name, only="chords")


def rounding(tray, body, name):
    """The body's "rounding" reading alone."""
    return after_features(tray, body, None, None, None, name, only="rounding")


def region(tray, name, V, F, model=None, kinds=None):
    """The tray of one region of this tray's body: its case falls back on the body's, with each kind that is read for a region
    (kinds.PER_REGION) read on the region's own triangles. It holds what the body's tray holds and what these readings call for; the
    body's tray is left as it is. Where no kind is read for a region (today), the body's own tray, at no cost."""
    from . import kinds as K
    todo = K.measured(K.PER_REGION, K.KINDS if kinds is None else kinds)
    if not todo:
        return tray
    t, what = tray.region(name), K.Region(np.asarray(V, float), np.asarray(F), model)
    return t.later("the regions", **{k.reads: _measured(k, t, what) for k in todo})


def fitted(tray, mesh, features):
    """The part's "fitted" reading (identify/fitted.py), booked after the features: undecided, ruling "remeshed" out
    when most of its corners lie on the engine's exact fits to the file's rounding, else saying nothing. It never names
    a value and doesn't replace the booking-time origin reading: the two stand side by side (fitted_entry). Returns the
    new tray (route.Tray.later); with the route on it lays out whatever reads "fitted" (nothing yet)."""
    from .identify import fitted as FT
    try:
        r = FT.read(np.asarray(mesh.pts, float), FT.groups_of(mesh, features))
    except Exception as e:
        faults.caught(e)
        r = R.Reading(R.NOT_READ, f"the fitted-corner measurement failed ({type(e).__name__})")
    return tray.later("the features", fitted=r)


GENERATOR_FROM = ("OpenSCAD",)      # the exporters whose threads a generator reading is tried on (threads.scad is an OpenSCAD library)


def _exporter_is(value, names):
    """Whether an exporter reading names one of these programs, whatever version or backend follows the name (the reader
    writes "OpenSCAD 2021.01", "OpenSCAD 2026 snapshot", "OpenSCAD 2021.01 or 2026 (CGAL backend)")."""
    return isinstance(value, str) and any(value == n or value.startswith(n + " ") for n in names)


def _found_threads(features):
    """The threads the pass found, as threads.find gives them: (feature indices, the threads.Helical, its facets), one
    entry per Helical in the order first met. A thread may be one feature (the Helical) or several (its Flank pieces,
    each holding the Helical as.thread); read_found takes the Helical with all of its facets."""
    from . import threads as TH
    out, at = [], {}
    for i, f in enumerate(features):
        m = getattr(f, "model", None)
        h = m if isinstance(m, TH.Helical) else getattr(m, "thread", None) if isinstance(m, TH.Flank) else None
        if h is None:
            continue
        if id(h) not in at:
            at[id(h)] = len(out)
            out.append(([], h, []))
        idx, _, fac = out[at[id(h)]]
        idx.append(i)
        fac.extend(int(x) for x in np.asarray(f.facets).ravel())
    return [(idx, h, np.asarray(fac, dtype=np.int64)) for idx, h, fac in out]


def generator(tray, mesh, features):
    """The part's "generator" reading, booked after the thread pass (Tray.later "the threads"): which thread generator
    made the threads, read by gen_threads_scad.read_found on each thread the pass found. A costly
    field: read only when the file's exporter reads OpenSCAD and the pass found threads, else NOT_READ with the reason.
    Per thread the record says certified, or "no" with a prefix: "kind:" where the library's rule is shown not to hold
    (no slab count of its range steps the spikes onto spikes, the steps go the other hand, the end corners miss its
    width, no construction fits within the limit), "read:" where a fit or count failed, which says nothing of the
    generator. So: the value is the generator when any thread is certified; "threads.scad" is ruled out only when every
    thread's "no" is a "kind:" one; anything else is undecided, the "no" texts carried verbatim in because. data: one
    entry per thread (its feature indices, facet count, the record: read_found's, whose "failed:" marks a caught bug, undecided
    here too). Report-only: no cart reads it yet."""
    # Its own condition: the exporter as booked from the header, never the full reading the route adds (file_case). Threads are left as they are for now, so a fuller exporter reading must not start this on more files.
    e = tray.case.booked("exporter")
    if not _exporter_is(e.value, GENERATOR_FROM):
        return tray.later("the threads", generator=R.Reading(
            R.NOT_READ, f"read only on {', '.join(GENERATOR_FROM)} files (exporter {e.value})"))
    found = _found_threads(features)
    if not found:
        return tray.later("the threads", generator=R.Reading(R.NOT_READ, "the thread pass found no thread"))
    try:
        from . import gen_threads_scad as G
    except ImportError:
        G = None
    if G is None or not hasattr(G, "read_found"):
        return tray.later("the threads", generator=R.Reading(R.NOT_READ, "this build has no threads.scad reader"))
    rows = []
    for idx, h, fac in found:
        try:
            rec = G.read_found(mesh, h, fac)
        except Exception as ex:
            faults.caught(ex)
            rec = {"certified": False, "no": f"read: the reader failed ({type(ex).__name__})"}
        rows.append({"features": idx, "facets": int(len(fac)), **(rec or {"certified": False, "no": "read: no record"})})
    data = {"threads": rows}
    yes = [r for r in rows if r.get("certified")]
    if yes:
        names = sorted({str(r.get("generator") or "threads.scad") for r in yes})
        return tray.later("the threads", generator=R.Reading(
            names[0] if len(names) == 1 else R.UNDECIDED,
            f"{len(yes)} of {len(rows)} threads certified ({', '.join(names)})", None, data,
            (), "" if len(names) == 1 else R.CONFLICTING))
    nos = [str(r.get("no") or "") for r in rows]
    if all(n.startswith("kind:") for n in nos):
        return tray.later("the threads", generator=R.Reading(
            R.UNDECIDED, f"no thread is threads.scad's: {'; '.join(nos)}", None, data, ("threads.scad",)))
    return tray.later("the threads", generator=R.Reading(
        R.UNDECIDED, f"no thread certified, none shown not to be threads.scad's: {'; '.join(nos)}", None, data, (),
        R.TOO_LITTLE))


def generator_entry(case):
    """The "generator" reading for the record; None where it wasn't read."""
    r = case.reading("generator")
    if r.value == R.NOT_READ and not r.ruled_out:
        return None
    return {"value": r.value, "ruled_out": list(r.ruled_out), "because": r.because, "evidence": r.evidence,
            "data": r.data}


def fitted_entry(case):
    """The "fitted" reading for the record, beside the origin reading the case holds from booking time (decided, or not
    read: the reader's origin is a costly field read when a cart asks for it). against: the two disagree (the
    booking reading named "remeshed", the later one rules it out); None where there is nothing to compare."""
    r, o = case.reading("fitted"), case.reading("origin")
    if r.value == R.NOT_READ and not r.ruled_out:
        return None
    data = {k: v for k, v in (r.data or {}).items() if k != "rows"}
    against = (o.value == "remeshed" and "remeshed" in r.ruled_out) if o.decided else None
    return {"value": r.value, "ruled_out": list(r.ruled_out), "because": r.because, "evidence": r.evidence, "data": data,
            "origin_at_booking": o.value, "origin_evidence": o.evidence, "against": against}


def later_record(rec, bi, tray):
    """The record of a body's later readings (one entry per engine body, in the order converted): what was read and
    what the tray holds now, for the result and the bench card."""
    if rec is None:
        return
    r = tray.case.reading("chords")
    rec.setdefault("later", []).append({"body": bi, "case": tray.case.name, "chords": r.value, "evidence": r.evidence,
                                        "data": r.data, "fitted": fitted_entry(tray.case),
                                        "rounding": [tray.case.reading("rounding").value, tray.case.reading("rounding").evidence],
                                        "generator": generator_entry(tray.case), "carts": list(tray.carts),
                                        "columns": columns(tray.case),
                                        "read": {k.reads: [tray.case.reading(k.reads).value, tray.case.reading(k.reads).evidence]
                                                 for k in measured(AFTER_FEATURES)},
                                        "laid": dict(tray.laid), "line": later_line(tray)})


def later_line(tray):
    """One line for the log and the card: the reading and whether the stated rules hold past the tolerance here."""
    r = tray.case.reading("chords")
    ins = tray.registry.instruments["stated_on_coarse"]
    used = tray.has("stated_on_coarse")
    forced = tray.forced(ins)
    why = (f"{ins.switch}={forced}" if forced in ("0", "1") else tray.laid.get("stated_on_coarse", "not laid out"))
    line = (f"{tray.case.name.capitalize()}: chords {r.value} ({r.evidence}); stated rules past the tolerance "
            f"{'used' if used else 'not used'}: {why}")
    f = fitted_entry(tray.case)
    if f is not None:
        line += ("; fitted corners: " + ("remeshed ruled out" if f["ruled_out"] else "nothing ruled out")
                 + f" ({f['evidence']})" + (f"; against the booking-time origin ({f['origin_at_booking']})" if f["against"] else ""))
    g = generator_entry(tray.case)
    if g is not None:
        line += (f"; thread generator: {g['value']}" + (f", ruling out {', '.join(g['ruled_out'])}" if g["ruled_out"] else "")
                 + f" ({g['evidence']})")
    return line


_LEFT = [None]     # (trays per MMM body, the record): what front booked, for MMM's pipeline (left, taken)


def left(trays_by_body, rec):
    """front leaves the trays of the bodies it hands MMM (one per MMM body, its part's) and the record."""
    _LEFT[0] = (trays_by_body, rec)


def taken():
    """The trays and the record front left, once (None, None) when it booked nothing: a file front doesn't read."""
    got, _LEFT[0] = _LEFT[0], None
    return got if got is not None else (None, None)
