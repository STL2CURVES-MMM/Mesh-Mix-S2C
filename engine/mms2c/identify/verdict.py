# Modified 2026-12-26 (with DESIGN_UNITS_SCREEN=1, off by default): the units come from a quick
# screen of sizes (units.py) in place of the design grid: the unit written, the system designed in, the sizes of the other system.
# Modified 2026-12-27 (with DESIGN_LIST_ORDER=1, off by default): the field
# list_order (listorder.py), whose order the triangles are listed in, for a file whose exporter stays undecided.
# identify/verdict.py: new 2026-12-13. Report-only: nothing in the engine
# routes on it.
# Modified 2026-12-26 (fault 2; with DESIGN_ORIGIN_STEP=1, off by default): the origin is
# read at the step the engine reads the file at (Reader._step), which read_body passes on.
# Modified 2026-12-14 (after the decided-"primary" re-score; report-only): the origin field names the improving-off
# corners in its evidence and its undecided counts.
# Modified 2026-12-14: every field is route.Reading's
# shape (value exactly "undecided" or "not read" when not decided, one line of evidence, sure, data); parts that disagree
# leave the file undecided; the "route" field is gone; a Reader reads one field at a time, the cheap ones apart from the
# costly ones; read_body reads a body given from outside (the engine's own); a 3MF object's build placement is read
# (units stay as written; the placed reading and a uniform scale are data).
# Modified 2026-12-14: a field may carry ruled_out; an
# undecided origin rules "remeshed" out where an exporter's arc rule holds on the body (_arc_rule; measured).
# Modified 2026-12-14: an undecided field says
# which (because), with the count behind it in its data.
# Modified 2026-12-14: a new field "corners", always
# undecided, rules "moved" out where a body's curved crease corners lie on their circles (creases.py; measured).
# The other fields are untouched.
"""The verdict: how a mesh file was made, per body and per file.

    python -m mms2c.identify FILE [FILE...]          one statement line per file
    python -m mms2c.identify --json FILE              the whole reading, with every field's evidence
    python -m mms2c.identify --jsonl OUT --list LIST  one JSON row per file (resumes; LIST: one path per line)

Fields, each {"value", "evidence", "sure", "data"} (route.Reading's shape), "undecided" allowed everywhere:
  origin     primary / remeshed / undecided (origin.py: do the corners lie on one smooth surface to the file's rounding?)
  exporter   the writer and its settings (exporter.py: the header or text format first, then the triangles' arc rules)
  exporter_header  the writer from its traces alone (the header, the number format): the cheap reading of the exporter
  precision  how the numbers were written and the floor that follows, in file units and in float32 steps (mmm.precision)
  units      the file's own, inch values written in mm, mm values written in inches, or bridged (grid.py's design grid);
             with DESIGN_UNITS_SCREEN=1 "written in millimetres, designed in inches" and the like, from sizes alone (units.py)
  content    mostly flat / mixed / mostly curved, by the flat share of the area (cues.flats)
  mesh       clean / coarse / scan (MMM's mesh kind at the CAD tolerance)
  grid       (a) coordinate grid, (b) surface grid: rings, lattice, regular remesh grid, (c) design grid (grid.py)
  layout     exporter layout / regular remesh grid / uniform triangles / quads (cues.layout)
  remesh     the kind of remesh where the origin and the layout tell it
  list_order  whose order the triangles are listed in (listorder.py; DESIGN_LIST_ORDER, off): who wrote the first mesh, never whether
             the file is untouched; read only where the exporter stays undecided, and used by no other field
  generator  not read: no generator reader in this base
The cheap fields (CHEAP: exporter_header, precision, content) are what the front reads of every file; the costly
ones (COSTLY) are read when a cart needs them (Reader.field). A file whose origin and exporter stay undecided and which is
mostly flat is "simple: origin not readable": it needs planes and exact arcs only, which no origin changes.

The three cues that pointed to "primary" on undecided files of certain origin (exporter layout with shared
values, the regular remesh grid, an exporter's arc rule) are reported as evidence on an undecided origin, never as
"primary": only 32 remeshes of certain origin stand behind them. An undecided origin takes the plain path."""
import hashlib
import json
import math
import os
import re
import sys
import time
import zipfile

import numpy as np

from . import cues as C
from . import exporter as FP
from . import grid as G
from . import listorder as LO
from . import creases as K
from . import origin as O
from . import units as U

UNDECIDED = "undecided"     # (route.UNDECIDED's value: a reading not decided is exactly this)
NOT_READ = "not read"       # (route.NOT_READ's value: no reader looked)
TOO_LITTLE = "too little evidence"      # (route.TOO_LITTLE: no reading reached a decision)
CONFLICTING = "conflicting evidence"   # (route.CONFLICTING: readings that each decide disagree)
BODIES_MAX = G.BODIES_MAX   # bodies read one by one, the largest first
EXPORTER_SURE = 0.5         # exporter confidence under which it is undecided (a choice)
SIMPLE_FLAT = 0.5           # flat share over which an unreadable file counts as "simple" (the cross-table's measured rule)
POPULAR_CUE = 0.5           # two-popular-coordinate share of the "shared values" cue (a choice, 189 / 0 wrong)
ARCS_CUE = 3                # arcs on an exporter's rule, at least, for the arc cue (a choice, 41 / 0 wrong)
ARCS_CONF = 0.9             # ... with the exporter read this surely
BLOCKS = 0.9                # right-angled and three-popular shares over this, with a remesh grid: blocks (1.00)
SCALE_TOL = 1e-6           # relative: a placement this close to s x a turn has the uniform scale s
PLACE_DEPTH = 8             # 3MF components followed this deep at most (a guard against a loop of references)


def key_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:16]


# ================================================================== loading
def _obj(path):
    vt, vs, fs, comments = [], [], [], []
    with open(path, "rb") as f:
        for line in f:
            if line[:2] == b"v ":
                p = line.split()[1:4]
                vt.extend(x.decode("latin-1") for x in p)
                vs.append([float(x) for x in p])
            elif line[:2] == b"f ":
                idx = [int(t.split(b"/")[0]) for t in line.split()[1:]]
                idx = [i - 1 if i > 0 else len(vs) + i for i in idx]
                for j in range(1, len(idx) - 1):
                    fs.append([idx[0], idx[j], idx[j + 1]])
            elif line[:1] == b"#" and len(comments) < 5:
                c = line[1:].decode("latin-1", "replace").strip()
                if c:
                    comments.append(c)
    V = np.array(vs, float).reshape(-1, 3)
    F = np.array(fs, np.int64).reshape(-1, 3)
    return [{"name": "obj", "tris": V[F], "tokens": vt, "comments": comments}]



def _matrix(s):
    """A 3MF transform ("m00 m01 m02 m10 m11 m12 m20 m21 m22 m30 m31 m32", row vectors: [x y z 1] @ M) as 4 x 4."""
    try:
        m = [float(x) for x in (s or "").split()]
    except ValueError:  # not engine work: a transform that doesn't parse is no placement
        return None
    if len(m) != 12:
        return None
    M = np.eye(4)
    M[:3, :3] = np.reshape(m[:9], (3, 3))
    M[3, :3] = m[9:]
    return M


def _attr(attrs, name):
    m = re.search(r'(?:^|\s)(?:\w+:)?' + name + r'="([^"]*)"', attrs)
    return m.group(1) if m else None


def _3mf(path):
    """The mesh objects of a 3MF, each in its own frame as written, with its placement: the first build item that
    reaches it, through components (transforms composed), or None when no item places it or the placement is the
    identity."""
    out, app = [], None
    comps, items = {}, []           # (model file, id) -> [(model file, id, M)]; [(model file, id, M)]
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            if not n.lower().endswith(".model"):
                continue
            t = z.read(n).decode("utf-8", "replace")
            if app is None:
                m = re.search(r'<(?:\w+:)?metadata\s+name="Application"[^>]*>([^<]*)<', t)
                app = m.group(1).strip() if m else None
            for om in re.finditer(r"<(?:\w+:)?object\b([^>]*)>(.*?)</(?:\w+:)?object>", t, re.S):
                body = om.group(2)
                oid = _attr(om.group(1), "id")
                for cm in re.finditer(r"<(?:\w+:)?component\b([^>]*?)/?>", body):
                    p = _attr(cm.group(1), "path")
                    comps.setdefault((n, oid), []).append((p.lstrip("/") if p else n, _attr(cm.group(1), "objectid"),
                                                           _matrix(_attr(cm.group(1), "transform"))))
                vs = re.findall(r'<(?:\w+:)?vertex\s+x="([^"]+)"\s+y="([^"]+)"\s+z="([^"]+)"', body)
                ts = re.findall(r'<(?:\w+:)?triangle\s+v1="(\d+)"\s+v2="(\d+)"\s+v3="(\d+)"', body)
                if not vs or not ts:
                    continue
                V = np.array(vs, float)
                F = np.array(ts, np.int64)
                out.append({"name": f"{os.path.basename(n)}#{oid if oid else '?'}", "key": (n, oid), "tris": V[F],
                            "tokens": [x for v in vs for x in v]})
            bm = re.search(r"<(?:\w+:)?build\b[^>]*>(.*?)</(?:\w+:)?build>", t, re.S)
            for im in re.finditer(r"<(?:\w+:)?item\b([^>]*?)/?>", bm.group(1) if bm else ""):
                items.append((n, _attr(im.group(1), "objectid"), _matrix(_attr(im.group(1), "transform"))))
    place, count = {}, {}

    def walk(key, M, depth):
        if depth > PLACE_DEPTH:
            return
        count[key] = count.get(key, 0) + 1
        place.setdefault(key, M)
        for f, oid, Mc in comps.get(key, []):
            walk((f, oid), (Mc if Mc is not None else np.eye(4)) @ M, depth + 1)
    for f, oid, Mi in items:
        walk((f, oid), Mi if Mi is not None else np.eye(4), 0)
    for o in out:
        o["application"] = app
        key = o.pop("key")
        M = place.get(key)
        o["place"] = None if M is None or np.array_equal(M, np.eye(4)) else M
        o["instances"] = count.get(key, 0)
    return out


def load(path):
    """{"container", "objects": [{"name", "tris" (n, 3, 3) in file order,...}], "st" (an STL's parse)}. A 3MF's mesh
    objects are read one by one, in their own frames as written; "place" is the build's placement (4 x 4) or None."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".stl":
        st = FP.read_stl(path)
        return {"container": "stl", "st": st, "objects": [{"name": "stl", "tris": st["tris"]}]}
    if ext == ".obj":
        return {"container": "obj", "objects": _obj(path)}
    if ext == ".3mf":
        return {"container": "3mf", "objects": _3mf(path)}
    raise ValueError(f"not a mesh file this reader knows: {ext}")


# ================================================================== the readers, each timed and guarded
def _run(times, fails, name, fn, *a):
    from mmm import faults
    t0 = time.perf_counter()
    try:
        return fn(*a)
    except Exception as e:
        faults.caught(e)
        fails[name] = repr(e)[:300]
        return None
    finally:
        times[name] = times.get(name, 0.0) + time.perf_counter() - t0


def _field(value, evidence="", sure=None, data=None, ruled_out=(), because=None, counts=None):
    """A reading in route.Reading's shape: the value (exactly UNDECIDED or NOT_READ when it is not decided), one short
    line of evidence, how sure (0 to 1, or None where no figure is calibrated), the measurement as plain data, and
    ruled_out: values of the field an undecided reading has shown it is not, held to a decision's standard.
    because (an undecided value only): CONFLICTING where readings that each decide disagree, else TOO_LITTLE (no
    reading reached a decision); counts: what stands behind it (how much was read, which readings disagree), put in
    the data under "undecided"."""
    if value is None or (isinstance(value, str) and value.startswith(UNDECIDED)):
        value = UNDECIDED
    if value == UNDECIDED:
        because = because or TOO_LITTLE
        assert because in (TOO_LITTLE, CONFLICTING), because
        if counts is not None:
            data = dict(data) if isinstance(data, dict) else ({"readings": data} if data is not None else {})
            data["undecided"] = counts
    else:
        because = None
    return {"value": value, "evidence": evidence, "sure": sure, "data": data, "ruled_out": list(ruled_out),
            "because": because}


def _exporter_field(ex):
    if ex is None:
        return _field(NOT_READ, "the reader failed")
    name, conf = ex.get("exporter"), ex.get("confidence") or 0.0
    data = {"evidence": list(ex.get("evidence") or []), "read": ex.get("mode") or "full",
            "number_format": ex.get("number_format")}
    if ex.get("saved_by"):
        data["saved_by"] = ex["saved_by"]        # (DESIGN_HEADER_NAMES: who saved the file last, which is not who made it)
    how = "the writer's traces alone" if ex.get("mode") == "header" else "the writer's traces and the triangles"
    if not name or name in ("unknown", UNDECIDED) or conf < EXPORTER_SURE:
        # (conflicting: the writer's traces and the triangles each decide, on different families)
        w = ex.get("writer") or {}
        gv = (ex.get("geometry_verdict") or [(None, 0.0)])[0]
        head = w.get("exporter") if (w.get("strength") or 0) >= EXPORTER_SURE else None
        tri = gv[0] if gv and (gv[1] or 0) >= EXPORTER_SURE else None
        both = head and tri and head.split()[0] != str(tri).split()[0]
        return _field(UNDECIDED, f"best reading {name!r} at confidence {conf:.2f} (under {EXPORTER_SURE}), from {how}",
                      conf, data, because=CONFLICTING if both else TOO_LITTLE,
                      counts={"header": [w.get("exporter"), w.get("strength")], "triangles": list(gv) if gv else None})
    return _field(name, f"confidence {conf:.2f}, from {how}", conf, data)


def _precision_field(vals):
    from mmm import precision as PR
    v = np.asarray(vals, float).ravel()
    v = v[np.isfinite(v)]
    if not len(v):
        return _field(UNDECIDED, "no values")
    top = float(np.abs(v).max())
    w = PR.read_writer(v)
    if w is None:
        return _field(UNDECIDED, "all values zero")
    step = float(np.spacing(np.float32(top)))
    floor = w.floor_terms(top)
    return _field(w.kind, f"floor {floor:.3g} file units = {floor / step:.3g} x float32's step at the largest coordinate "
                          f"{top:.4g}", None, {"floor": floor, "top": top, "float32_step": step, "writer": repr(w)})


def _units_value(dg):
    """(value, evidence) of one design-grid reading."""
    if not dg:
        return UNDECIDED, "the design grid was not read"
    if dg.get("bridged_readings"):
        return "bridged", f"round values in the readings {dg['bridged_readings']} beside the file's own"
    t = dg.get("type")
    if t != "round values":
        return UNDECIDED, f"design grid {t}: no round values beyond chance"
    r, s = dg.get("reading"), dg.get("step")
    name = {"own": "the file's own", "/25.4": "inch values written in mm", "x25.4": "mm values written in inches"}.get(r, r)
    return name, f"round at step {s} in the reading {r}; {dg.get('distinct_share')} of the distinct values"


def uniform_scale(place):
    """The uniform scale of a placement (4 x 4, row vectors), or None when it turns or stretches unevenly too much to
    call one scale (|M M^T - s^2 I| over SCALE_TOL of s^2) or is the identity's scale."""
    if place is None:
        return None
    M = np.asarray(place, float)[:3, :3]
    s = abs(float(np.linalg.det(M))) ** (1 / 3)
    if s == 0 or np.abs(M @ M.T - s * s * np.eye(3)).max() > SCALE_TOL * s * s:
        return None
    return None if abs(s - 1) <= SCALE_TOL else s


def _units_field(dg, placed_dg=None, place=None):
    """The units as written, in the object's own frame (a slicer's plate position and turn say nothing of the
    designer's). A 3MF object's placed reading is data; a uniform scale in its placement (25.4, 0.001, a user's resize)
    is data too, "scaled by s as placed", never folded into the value."""
    v, ev = _units_value(dg)
    data = {"design": dg}
    if place is not None:
        data["placed"] = _units_value(placed_dg)[0]
        data["placed_design"] = placed_dg
        s = uniform_scale(place)
        if s is not None:
            data["scale"] = s
            ev += f"; scaled by {s:.6g} as placed"
    return _field(v, ev, None, data)


def _screen_field(T, precision, place=None):
    """(DESIGN_UNITS_SCREEN) The units from the sizes alone (units.py). T: the triangles as written; precision: their precision
    field (a size is told to float32's step or the file's own floor, whichever is coarser); place: a 3MF object's placement, whose
    uniform scale is data here too, never folded into the value."""
    d = precision.get("data") or {}
    a = U.read(T, max(d.get("float32_step") or 0.0, d.get("floor") or 0.0))
    if a is None:
        return _field(UNDECIDED, "nothing to read a size from")
    ev = (f"{a['sizes']} sizes; margin {a['margin_written']:g} for the unit written, {a['margin_system']:g} for the system "
          f"(decided from {U.MARGIN:g})")
    if a["other_sizes"]:
        ev += "; of the other system: " + ", ".join(f"{v:.5g}" for v in a["other_sizes"][:5]) + \
              (f" and {len(a['other_sizes']) - 5} more" if len(a["other_sizes"]) > 5 else "") + " (file units)"
    s = uniform_scale(place)
    if s is not None:
        a["scale"] = s
        ev += f"; scaled by {s:.6g} as placed"
    return _field(U.words(a), ev, None, a)


def _screen_file_field(fs):
    """(DESIGN_UNITS_SCREEN) The file's units from its objects' fields: each of the two words by itself (units.joined), so objects
    that agree on both are not called different because one of them also holds a size of the other system."""
    read = [f["data"] for f in fs if f["data"]]
    if not read:
        return _field(UNDECIDED, "nothing to read a size from")
    a = U.joined(read)
    said = sorted({f["value"] for f in fs})
    split = [name for k, name in (("written", "the unit written"), ("system", "the system"))
             if len({d[k] for d in read if d[k] is not None}) > 1]
    ev = f"{len(fs)} objects, {a['sizes']} sizes: " + ("; ".join(said) if len(said) <= 3 else f"{len(said)} different answers")
    if split:
        ev += "; they differ on " + " and ".join(split)
    value = U.words(a)
    return _field(value, ev, None, {**a, "readings": read[:3]}, because=CONFLICTING if value is None and split else None)


def _grid_field(coord, surface, design):
    a = (coord or {}).get("type") or NOT_READ
    if (coord or {}).get("grid") is not None:
        a = f"{a} {coord['grid']}"
    b = []
    for part in ("rings", "lattice", "remesh"):
        t = ((surface or {}).get(part) or {}).get("type")
        if t not in (None, "none", UNDECIDED):
            b.append(t)
    b = "+".join(b) or (NOT_READ if not surface else "none")
    c = (design or {}).get("type") or NOT_READ
    if c == "round values":
        c = f"round at {design.get('step')} ({design.get('reading')})"
    return _field({"a": a, "b": b, "c": c}, f"a {a}; b {b}; c {c}", None,
                  {"coordinate": coord, "surface": {k: (surface or {}).get(k) for k in ("rings", "lattice", "remesh")},
                   "design": design})


def _primary_cues(lay, topo, ex):
    """The cues that point to primary on an undecided origin, as evidence only."""
    out = []
    if lay == "E" and topo and (topo.get("two_popular_coords") or 0) >= POPULAR_CUE:
        out.append(f"exporter layout with shared values ({topo['two_popular_coords']:.2f} of corners on two popular "
                   f"coordinates; certain undecided files: 189 decided, 0 wrong)")
    if lay == "G":
        out.append("regular remesh grid: meshed again from the design (certain undecided files: 656 decided, 2 wrong)")
    arc = _arc_rule(ex)
    if arc:
        out.append(arc)
    return out


ARC_RULES = {"Onshape": "onshape", "Fusion": "fusion", "OpenCascade": "occ", "FreeCAD": "freecad", "OpenSCAD": "openscad", "Gmsh": "gmsh"}     # a program's own arc rule (exporter.geometry)


def _arc_rule(ex):
    """The arc cue's line, or None: ARCS_CUE arcs or more on an exporter's own rule, the exporter read ARCS_CONF surely.
    It is the one cue that rules "remeshed" out of an undecided origin. Measured (12-14):
    on the library's undecided files of certain origin it holds on 186 of 1,385 primaries and on none of 31 remeshes;
    on 185 remeshes made here of real primary parts (Instant Meshes, midpoint subdivision, smoothing, corners moved;
    21 of them of parts it holds on) it holds on none. The shared-values cue is not used so: it survived midpoint
    subdivision on 25 of 27 parts."""
    g = (ex or {}).get("geometry") or {}
    n = g.get("rule_arcs") or 0
    if FP.SURER:
        # (rule_arcs are the arcs that were tried. Four drums of another program under FreeCAD's header read '4 arcs on FreeCAD Mesh.export's rule', and none was)
        key = ARC_RULES.get(str((ex or {}).get("exporter")).split(" ")[0])
        n = max([(g.get("rules") or {}).get(key, {}).get(k) or 0 for k in ("consistent", "full_circles")], default=0) if (ex or {}).get("geometry_agrees", True) else 0
    if n >= ARCS_CUE and ((ex or {}).get("confidence") or 0) >= ARCS_CONF:
        return (f"{n} arcs on {ex.get('exporter')}'s rule at confidence {ex['confidence']:.2f} "
                f"(certain undecided files: 41 decided, 0 wrong)")
    return None


def _remesh_kind(origin, lay, topo):
    if lay == "G" and topo and topo.get("right_angle", 0) >= BLOCKS and topo.get("three_popular_coords", 0) >= BLOCKS:
        return _field("4 not a smooth surface (blocks)", f"remesh grid, right-angled {topo['right_angle']:.2f}, three "
                                                         f"popular coordinates {topo['three_popular_coords']:.2f}")
    if origin == "primary":
        return _field("1 primary-like", "origin primary")
    if origin != "remeshed":
        return _field(NOT_READ, "origin undecided")
    if lay in ("G", "U"):
        return _field("2 on the input's chords (likely)", f"remeshed, layout {C.LAYOUTS[lay]}")
    if lay == "Q":
        return _field("3 moved freely (field-aligned quads)", "remeshed, quads")
    return _field("3 moved freely (likely), or a tool that kept the exporter's layout",
                  f"remeshed, layout {C.LAYOUTS.get(lay, lay)}")


def _origin_field(o, cue, arc=None):
    if o is None:
        return _field(NOT_READ, "the reader failed")
    st = (f"{o['stall']:.2f} of {o['n']} corners stalled, 95% interval [{o['ci95'][0]:.2f}, {o['ci95'][1]:.2f}] against "
          f"the split {O.SPLIT}; {o['diverged']} diverging; {o.get('improving_off', 0)} improving but off; rounding {o['format']}"
          if o.get("n") else "")
    v = o["verdict"]
    data = {"reading": o}
    if v.startswith(UNDECIDED):
        why = v.split(":", 1)[1].strip() if ":" in v else v
        if cue:
            data["cues"] = cue
        out = ("remeshed",) if arc else ()
        # (one reading that didn't decide: too few corners read, or an interval across the split; the counts say which)
        return _field(UNDECIDED, "; ".join(x for x in (why, st, "plain path; cues toward primary, not used: " +
                                                        "; ".join(cue) if cue else "",
                                                        "remeshed ruled out: an exporter's arc rule holds" if arc else "")
                                           if x), None, data, out, TOO_LITTLE,
                      {"corners_read": o.get("n", 0), "needed": O.MIN_N, "interval": o.get("ci95"), "split": O.SPLIT,
                       "improving_off": o.get("improving_off", 0)})
    return _field(v, st, None, data)


def _corners_field(c):
    """Whether the crease corners were moved: never decided here; "moved" ruled out when the curved crease corners lie on
    their circles (creases.read_mesh). A decimation keeps the source's corners: the arc rule is read apart."""
    if c is None:
        return _field(NOT_READ, "the reader failed")
    lo, hi = c["ci95"]
    ev = (f"{c['n'] - c['off']} of {c['n']} curved crease corners on their circle within {K.ON_R:g} r, off share 95% "
          f"interval [{lo:.2f}, {hi:.2f}] against {K.LOW}; {c['lines']} on straight creases not counted; rounding {c['format']}")
    if c["moved_ruled_out"]:
        return _field(UNDECIDED, ev + "; moved ruled out: curved crease corners as the source's (a decimation keeps them)",
                      None, c, ("moved",), TOO_LITTLE, {"curved_corners": c["n"], "needed": K.MIN_N})
    return _field(UNDECIDED, ev, None, c, (), TOO_LITTLE, {"curved_corners": c["n"], "needed": K.MIN_N})


def _mesh_field(me):
    if me is None:
        return _field(NOT_READ, "the reader failed")
    return _field(me.get("kind", NOT_READ), ", ".join(f"{k} {me[k]:.3g}" for k in ("noise", "thin", "deflection", "tolerance")
                                                      if isinstance(me.get(k), (int, float))), None, me)


# ================================================================== one body: the engine's own bodies read here too
BODY_FIELDS = ("content", "mesh", "origin", "layout", "remesh", "corners")


def read_body(V, F, keys=BODY_FIELDS, surface=None, ex=None, times=None, fails=None, memo=None, step=None):
    """The readings of one body (corners V, triangles F), only those named in keys (and what they need): content (the
    flat share: cheap), mesh, origin, layout, remesh (costly). surface: the body's surface-grid reading, which the layout
    uses when given; ex: the exporter reading, whose arc cue an undecided origin names. Returns {key: field} plus the
    measurements under "_topology", "_flats". memo: a dict kept between calls on the same body. step: the step
    the body's values lie on, where the caller has read it (origin.read_mesh)."""
    times = {} if times is None else times
    fails = {} if fails is None else fails
    m = {} if memo is None else memo

    def get(name, fn):
        if name not in m:
            m[name] = _run(times, fails, name, fn, V, F)
        return m[name]
    out = {}
    need = set(keys)
    if "remesh" in need:
        need |= {"origin", "layout"}
    if {"origin", "layout"} & need:
        topo = get("topology", C.topology)
    if "content" in need:
        fl = get("flats", C.flats)
        ct, cev = C.content((fl or {}).get("flat_share"))
        out["content"] = _field(ct, cev, None, {"flat_share": (fl or {}).get("flat_share"), "flat_area": (fl or {}).get("area")})
        out["_flats"] = fl
    if "mesh" in need:
        out["mesh"] = _mesh_field(get("mesh", C.mesh))
    if {"origin", "layout"} & need:
        rg = ((surface or {}).get("remesh") or {}).get("type")
        lay, why = C.layout(topo, rg) if topo else ("?", "topology not read")
        out["layout"] = _field(C.LAYOUTS.get(lay, lay), why)
        out["_layout_code"] = lay
        out["_topology"] = topo
    if "origin" in need:
        og = get("origin", lambda V, F: O.read_mesh(V, F, step=step))
        lay = out["_layout_code"]
        cue = _primary_cues(lay, topo, ex) if og and og["verdict"].startswith(UNDECIDED) else []
        out["origin"] = _origin_field(og, cue, _arc_rule(ex) if cue else None)
    if "corners" in need:
        out["corners"] = _corners_field(get("creases", K.read_mesh))
    if "remesh" in need:
        out["remesh"] = _remesh_kind(out["origin"]["value"], out["_layout_code"], topo)
    return {k: v for k, v in out.items() if k in keys or k.startswith("_")}


def _agree(values, what, strict=False):
    """One value for the file from its parts' (objects' or bodies'): (value, note, because, counts). Parts that decide
    differently leave the file UNDECIDED with CONFLICTING evidence, the values named in the note; parts none of which
    decide leave it undecided with TOO_LITTLE. strict: a value some parts leave undecided leaves the file undecided too,
    with too little evidence (an exporter is the file's writer: one object's reading is not the file's). counts: the
    parts' values and how many hold each."""
    from collections import Counter
    counts = {"parts": len(values), "values": dict(Counter(map(str, values)))}
    vs = [v for v in values if v not in (UNDECIDED, NOT_READ, None)]
    if not vs:
        return UNDECIDED, "", TOO_LITTLE, counts
    if len(set(map(str, vs))) > 1:
        return UNDECIDED, f"the {what} differ: {', '.join(sorted(set(map(str, vs))))}", CONFLICTING, counts
    if strict and len(vs) < len(values):
        return UNDECIDED, f"{vs[0]} on {len(vs)} of {len(values)} {what}, the rest undecided", TOO_LITTLE, counts
    return vs[0], "", None, None


# ================================================================== a file, one reading at a time
CHEAP = ("exporter_header", "precision", "content")    # read at the front for every file
COSTLY = ("units", "exporter", "origin", "mesh", "layout", "remesh", "grid", "corners", "list_order")   # read when a cart or tool needs them


class Reader:
    """One file's readings, each made when it is first asked for and kept. The cheap ones (CHEAP) are what the front
    reads of every file: the writer's header, the precision and the flat share. The costly ones (COSTLY) read the
    triangles at length: the units (the design grid rests on the surface grid's patch: 17 s on a big file), the
    exporter's arc rules, the origin, the mesh kind, the layout. field(key) gives the file's reading of one field; read() gives them all (verdict.read's row).

    Which frame a 3MF object is read in: every reading reads the object as written, in its own frame, before placing:
    the exporter, the precision and the grids read how the numbers were written, the shape readings (origin, content,
    mesh, layout) read a shape a rigid placement doesn't change (the origin compares the corners with their own
    rounding, which placing would blur), and the units are the designer's, whose frame a slicer's plate position and
    turn say nothing of. The units reading keeps the placed reading as data, and a uniform scale of the placement."""

    def __init__(self, path):
        self.path = path
        self.times, self.fails = {}, {}
        self._m = {}

    def _memo(self, key, fn):
        if key not in self._m:
            self._m[key] = fn()
        return self._m[key]

    def _run(self, name, fn, *a):
        return _run(self.times, self.fails, name, fn, *a)

    # ---------------------------------------------------------------- loading and the objects
    def loaded(self):
        return self._memo("load", lambda: self._run("load", load, self.path))

    def objects(self):
        def make():
            out = []
            for ob in (self.loaded() or {}).get("objects") or []:
                T = np.asarray(ob["tris"], float)
                out.append(dict(ob, T=T[np.isfinite(T).all(axis=(1, 2))]))
            return out
        return self._memo("objects", make)

    def _exporter(self, i, mode):
        def make():
            ld, ob = self.loaded(), self.objects()[i]
            name = "exporter_header" if mode == "header" else "exporter"
            if ld["container"] == "stl":
                return self._run(name, FP._read_st, ld["st"], mode)
            return self._run(name, FP.read_mesh, ob["T"], ld["container"], ob.get("tokens"), ob.get("comments"),
                             ob.get("application"), mode)
        # (each mode its own reading, whatever was asked before: until 2026-12-27 the header's field gave the full reading's name once that had
        # been made, so "Fusion", told from the triangles)
        return self._memo(("exporter", i, mode), make)

    def _precision(self, i):
        return self._memo(("precision", i), lambda: self._run("precision", _precision_field, self.objects()[i]["T"])
                          or _field(NOT_READ, self.fails.get("precision", "")))

    def _bodies(self, i):
        """(V, F, [(name, Vb, Fb)]) of object i: welded exactly and split into connected bodies, the largest first."""
        def make():
            T = self.objects()[i]["T"]
            if not len(T):
                return None, None, []
            w = self._run("weld", FP.weld, T)
            if w is None:
                return None, None, []
            V, F = w
            bs = self._run("bodies", G.bodies_of, V, F) or []
            many = len(self.objects()) > 1
            name = self.objects()[i]["name"]
            return V, F, [(f"{name}:{k}" if many else str(k), Vb, Fb) for k, (Vb, Fb) in enumerate(bs)]
        return self._memo(("bodies", i), make)

    def _grid(self, i):
        def make():
            V, F, named = self._bodies(i)
            if V is None:
                return {"file": {}, "bodies": {}}
            return self._run("grid", G.read_bodies, named, V, True, self.objects()[i].get("place")) or \
                {"file": {}, "bodies": {}}
        return self._memo(("grid", i), make)

    def _units(self, i):
        if U.SCREEN:
            ob = self.objects()[i]
            return self._memo(("units", i), lambda: self._run("units", _screen_field, ob["T"], self._precision(i), ob.get("place"))
                              or _field(NOT_READ, self.fails.get("units", "")))
        g = self._grid(i)["file"]
        return _units_field(g.get("design"), g.get("design_placed"), self.objects()[i].get("place"))

    def _body_list(self):
        """[(object index, name, Vb, Fb)] of the bodies read one by one (each object's BODIES_MAX largest)."""
        return [(i, n, Vb, Fb) for i in range(len(self.objects())) for n, Vb, Fb in self._bodies(i)[2][:BODIES_MAX]]

    def _step(self, i, name, Vb, Fb):
        """(DESIGN_ORIGIN_STEP) The step body `name` of object i was rounded to, by the engine's own reading and in its order
        (precision.step_of): the written object's; where that has none, the body's (shells rounded, then moved apart)."""
        from mmm import gridstep
        V, F, _ = self._bodies(i)
        r = self._memo(("step", i), lambda: self._run("step", gridstep.read, V, F))
        if r is None:
            r = self._memo(("step", i, name), lambda: self._run("step", gridstep.read, Vb, Fb))
        return r["step"] if r else None

    def _body(self, i, name, Vb, Fb, keys):
        mm = self._m.setdefault(("body", name), {})
        surface = self._grid(i)["bodies"].get(name, {}).get("surface") if {"layout", "origin", "remesh"} & set(keys) \
            else None
        ex = self._exporter(i, "full") if "origin" in keys or "remesh" in keys else None
        step = self._step(i, name, Vb, Fb) if O.STEP and {"origin", "remesh"} & set(keys) else None
        return read_body(Vb, Fb, keys, surface, ex, self.times, self.fails, mm, step)

    def _list_order(self):
        """(DESIGN_LIST_ORDER) Asked only where the exporter's reader, read in full, names no program."""
        if not LO.ON:
            return _field(NOT_READ, "switched off (DESIGN_LIST_ORDER)")
        if self.loaded()["container"] != "stl":
            return _field(NOT_READ, "read for STLs only")
        ex = self.field("exporter")["value"]
        if ex != UNDECIDED:
            return _field(NOT_READ, f"not asked: the exporter reads {ex}")
        got = self._memo("list_order", lambda: self._run("list_order", LO.read, self.objects()[0]["T"]))
        if got is None:
            return _field(NOT_READ, "the reader failed: " + self.fails.get("list_order", ""))
        return _field(got[0], got[1], None, got[2])

    # ---------------------------------------------------------------- one field of the file
    def field(self, key):
        """The file's reading of one field (a CHEAP or COSTLY key), made now if it wasn't."""
        objs = self.objects()
        if not objs:
            return _field(NOT_READ, "not read: " + (self.fails.get("load") or "no mesh objects"))
        if key in ("exporter", "exporter_header"):
            fs = [_exporter_field(self._exporter(i, "header" if key == "exporter_header" else "full"))
                  for i in range(len(objs))]
            v, note, bc, ct = _agree([f["value"] for f in fs], "objects", strict=True)
            f0 = fs[0]
            if len(fs) == 1:
                return f0
            return _field(v, note or f0["evidence"], None, [f["data"] for f in fs][:3], because=bc, counts=ct)
        if key == "list_order":
            return self._list_order()
        if key == "precision":
            fs = [self._precision(i) for i in range(len(objs))]
            if len(fs) == 1:
                return fs[0]
            v, note, bc, ct = _agree([f["value"] for f in fs], "objects")
            return _field(v, note or fs[0]["evidence"], None, [f["data"] for f in fs][:3], because=bc, counts=ct)
        if key == "units":
            fs = [self._units(i) for i in range(len(objs))]
            if len(fs) == 1:
                return fs[0]
            if U.SCREEN:
                return _screen_file_field(fs)
            v, note, bc, ct = _agree([f["value"] for f in fs], "objects")
            return _field(v, note or fs[0]["evidence"], None, [f["data"] for f in fs][:3], because=bc, counts=ct)
        if key == "grid":
            fs = [(lambda g: _grid_field(g.get("coord"), None, g.get("design")))(self._grid(i)["file"])
                  for i in range(len(objs))]
            return fs[0] if len(fs) == 1 else _field("per object", f"{len(fs)} objects", None, [f["value"] for f in fs][:3])
        bodies = [(i, n, len(Fb), self._body(i, n, Vb, Fb, (key,))) for i, n, Vb, Fb in self._body_list()]
        if key == "content":
            area = sum((b[3].get("_flats") or {}).get("area") or 0.0 for b in bodies)
            share = (sum(((b[3].get("_flats") or {}).get("flat_share") or 0.0) * ((b[3].get("_flats") or {}).get("area")
                                                                                  or 0.0) for b in bodies) / area) \
                if area > 0 else None
            left = sum(max(0, len(self._bodies(i)[2]) - BODIES_MAX) for i in range(len(objs)))
            if FP.SURER and left:
                # (the bodies past the first BODIES_MAX are those with the fewest triangles, not the smallest: a box's six plain panels behind 24 screws. The flat share is cheap)
                rest = [self._memo(("flats", i, n), lambda Vb=Vb, Fb=Fb: self._run("content", C.flats, Vb, Fb)) or {} for i in range(len(objs)) for n, Vb, Fb in self._bodies(i)[2][BODIES_MAX:]]
                area, flat = area + sum(r.get("area") or 0.0 for r in rest), (share or 0.0) * area + sum((r.get("flat_share") or 0.0) * (r.get("area") or 0.0) for r in rest)
                share, left = flat / area if area > 0 else None, 0
            ct, cev = C.content(share)
            return _field(ct, cev + (f"; {left} small bodies not read" if left else ""), None, {"flat_share": share})
        if key == "origin":
            v, note, bc, ct = _agree([b[3]["origin"]["value"] for b in bodies], "bodies")
            if v == UNDECIDED and bc == TOO_LITTLE and len(bodies) == 1:
                bc, ct = bodies[0][3]["origin"]["because"], (bodies[0][3]["origin"].get("data") or {}).get("undecided")
            big = sorted(bodies, key=lambda b: -b[2])
            first = big[0] if big else None
            if FP.SURER and big:
                first = next((b for b in big if b[3]["origin"]["value"] == v), first)      # (the body that says so, not only the largest)
            ev = note or (f"{'largest body' if first is big[0] else 'body'} {first[1]} ({first[2]} triangles): {first[3]['origin']['evidence']}" if first
                          else "no bodies")
            # (a value is ruled out for the file when every body rules it out: a body undecided with it in ruled_out, or
            # one decided otherwise; a body not read rules nothing out)
            unread = FP.SURER and any(len(self._bodies(i)[2]) > BODIES_MAX for i in range(len(objs)))
            ruled = [x for x in ("primary", "remeshed") if v == UNDECIDED and bodies and not unread and all(
                x in (b[3]["origin"].get("ruled_out") or []) or
                b[3]["origin"]["value"] not in (UNDECIDED, NOT_READ, x) for b in bodies)]
            return _field(v, ev + (f"; {', '.join(ruled)} ruled out on every body" if ruled else ""), None,
                          [{"body": b[1], "triangles": b[2], "origin": b[3]["origin"]["value"],
                            "ruled_out": b[3]["origin"].get("ruled_out")} for b in big[:5]], ruled, bc, ct)
        if key == "corners":
            # ("moved" is ruled out for the file when every body rules it out; a body not read rules nothing out)
            big = sorted(bodies, key=lambda b: -b[2])
            if not big:
                return _field(NOT_READ, "no bodies")
            ruled = ["moved"] if all("moved" in (b[3]["corners"].get("ruled_out") or []) for b in big) else []
            f0 = big[0][3]["corners"]
            return _field(UNDECIDED, f"largest body {big[0][1]}: {f0['evidence']}" +
                          (f"; moved ruled out on every body ({len(big)})" if ruled and len(big) > 1 else
                           "; not ruled out on every body" if len(big) > 1 and not ruled else ""), None,
                          [{"body": b[1], "triangles": b[2], "ruled_out": b[3]["corners"].get("ruled_out")} for b in big[:5]],
                          ruled, TOO_LITTLE, (f0.get("data") or {}).get("undecided"))
        if key in ("mesh", "layout", "remesh"):
            big = sorted(bodies, key=lambda b: -b[2])
            if not big:
                return _field(NOT_READ, "no bodies")
            vs = sorted({str(b[3][key]["value"]) for b in big})
            f0 = big[0][3][key]
            return _field(f0["value"], f"largest body: {f0['evidence']}" + (f"; bodies differ: {vs}" if len(vs) > 1
                                                                            else ""), f0["sure"], f0["data"])
        raise KeyError(f"no such reading: {key}")

    def cheap(self):
        """The cheap readings of the file: what the front reads of every file."""
        return {k: self.field(k) for k in CHEAP}

    # ---------------------------------------------------------------- the whole reading (verdict.read's row)
    def read(self):
        t0 = time.perf_counter()
        out = {"path": self.path, "key": key_of(self.path), "bytes": os.path.getsize(self.path)}
        ld = self.loaded()
        if ld is None or not ld["objects"]:
            out.update(file={"statement": "not read: " + (self.fails.get("load") or "no mesh objects")}, bodies=[],
                       times=self.times, fails=self.fails)
            return out
        out["container"] = ld["container"]
        objs, bodies = [], []
        for i, ob in enumerate(self.objects()):
            orec = {"object": ob["name"], "triangles": int(len(ob["T"]))}
            ex = self._exporter(i, "full")
            orec["exporter"] = _exporter_field(ex)
            orec["exporter_settings"] = (ex or {}).get("settings")
            orec["number_format"] = (ex or {}).get("number_format")
            orec["precision"] = self._precision(i)
            if ob.get("place") is not None:
                orec["placement"] = {"matrix": ob["place"], "instances": ob.get("instances")}
            elif ld["container"] == "3mf":
                orec["placement"] = "placed where it was drawn" if FP.SURER and ob.get("instances") else "not placed by the build (read as written)"
            if len(ob["T"]) == 0:
                objs.append(orec)
                continue
            V, F, named = self._bodies(i)
            gr = self._grid(i)
            orec["grid"] = _grid_field(gr["file"].get("coord"), None, gr["file"].get("design"))
            orec["units"] = self._units(i)
            orec["bodies"] = len(named)
            for name, Vb, Fb in named[:BODIES_MAX]:
                rb = self._body(i, name, Vb, Fb, ("content",) + BODY_FIELDS)
                gb = gr["bodies"].get(name) or {}
                fl = rb.get("_flats") or {}
                b = {"body": name, "triangles": int(len(Fb)), "corners": int(len(Vb)),
                     "size": float(np.linalg.norm(Vb.max(0) - Vb.min(0))) if len(Vb) else 0.0,
                     "origin": rb["origin"], "layout": rb["layout"], "remesh": rb["remesh"], "content": rb["content"],
                     "corners": rb["corners"],
                     "mesh": rb["mesh"], "grid": _grid_field(gb.get("coord"), gb.get("surface"), gb.get("design")),
                     "units": self._run("units", _screen_field, Vb[Fb], self._precision(i)) if U.SCREEN else
                     _units_field(gb.get("design")), "topology": rb.get("_topology"),
                     "flat_area": fl.get("area"), "flat_share": fl.get("flat_share"), "object": ob["name"]}
                bodies.append(b)
            orec["bodies_not_read"] = max(0, len(named) - BODIES_MAX)
            orec["triangles_not_read"] = int(sum(len(Fb) for _, _, Fb in named[BODIES_MAX:]))
            objs.append(orec)
        out["objects"] = objs
        out["bodies"] = bodies
        f = {k: self.field(k) for k in ("exporter", "precision", "units", "origin", "content", "mesh", "layout", "remesh",
                                        "grid", "corners")}
        if LO.ON:
            f["list_order"] = self.field("list_order")
        f["exporter_settings"] = objs[0].get("exporter_settings") if objs else None
        f["flat_share"] = f["content"]["data"]["flat_share"]
        f["generator"] = _field(NOT_READ, "no generator reader in this base (threads.scad's lives in compare/ probes)")
        share = f["flat_share"]
        f["simple"] = bool(f["origin"]["value"] == UNDECIDED and f["exporter"]["value"] in (UNDECIDED, NOT_READ)
                           and share is not None and share > SIMPLE_FLAT)
        f["statement"] = statement(f)
        out["file"] = f
        self.times["total"] = self.times.get("total", 0.0) + time.perf_counter() - t0
        out["times"] = {k: round(v, 3) for k, v in self.times.items()}
        out["fails"] = self.fails
        out["triangles"] = int(sum(o["triangles"] for o in objs))
        return out


def read(path):
    """The verdict of one file: {"path", "key", "file": fields, "bodies": [per body], "objects", "times", "fails"}."""
    return Reader(path).read()


def statement(f):
    """The one line: exporter, precision, origin, content, mesh, grid."""
    ex = f["exporter"]["value"]
    s = f.get("exporter_settings") or {}
    if ex.startswith("Fusion") and s.get("preset"):
        ex = f"{ex} ({', '.join(map(str, s['preset']))}, t {s.get('t')})"
    parts = ["simple: origin not readable" if f.get("simple") else None,
             f"{ex} export" if ex not in (UNDECIDED, NOT_READ) else f"exporter {ex}",
             f"precision {f['precision']['value']}",
             f"origin {f['origin']['value']}" + (", plain path" if f["origin"]["value"] == UNDECIDED else ""),
             f"remesh kind {f['remesh']['value']}" if f["origin"]["value"] == "remeshed" else None,
             f"layout {f['layout']['value']}",
             f"{f['content']['value']}" + (f" (flat {f['flat_share']:.2f})" if f.get("flat_share") is not None else ""),
             f"mesh {f['mesh']['value']}",
             f"units {f['units']['value']}"]
    g = (f.get("grid") or {}).get("value")
    if isinstance(g, dict):
        parts.append(f"grid a {g['a']}, c {g['c']}")
    return ", ".join(p for p in parts if p)


# ================================================================== output
def _plain(o):
    if isinstance(o, dict):
        return {str(k): _plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, set)):
        return [_plain(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating, float)):
        x = float(o)
        return None if math.isnan(x) else (x if math.isfinite(x) else ("inf" if x > 0 else "-inf"))
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, np.ndarray):
        return _plain(o.tolist())
    if isinstance(o, bytes):
        return o.decode("latin-1")
    return o


def main(argv):
    if argv[:1] == ["--jsonl"]:
        out, lst = argv[1], argv[3] if argv[2:3] == ["--list"] else None
        paths = [ln.strip() for ln in open(lst, encoding="utf-8") if ln.strip()] if lst else argv[2:]
        done = set()
        if os.path.exists(out):
            for ln in open(out, encoding="utf-8"):
                try:
                    done.add(json.loads(ln)["path"])
                except ValueError:  # (a line cut short by a stop)
                    pass
        for p in paths:
            if p in done:
                continue
            try:
                r = read(p)
            except Exception as e:  # not engine work: the top of the program records a file it could not read
                r = {"path": p, "fails": {"row": repr(e)[:300]}}
            with open(out, "a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(_plain(r)) + "\n")
            print(os.path.basename(p), "|", (r.get("file") or {}).get("statement"), "|",
                  (r.get("times") or {}).get("total"), "s", list(r.get("fails") or {}), flush=True)
        return 0
    js = argv[:1] == ["--json"]
    for p in argv[1:] if js else argv:
        r = read(p)
        if js:
            print(json.dumps(_plain(r), indent=1))
        else:
            print(f"{os.path.basename(p)}: {r['file']['statement']}")
            for b in r["bodies"][:5] if len(r["bodies"]) > 1 else []:
                print(f"   body {b['body']} ({b['triangles']} triangles): origin {b['origin']['value']}, layout "
                      f"{b['layout']['value']}, {b['content']['value']}, mesh {b['mesh']['value']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
