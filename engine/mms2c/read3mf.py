# Modified 2026-12-28 (with DESIGN_ITEM_PATH=1, standing on): a build item that names the model file its object is in
# is looked up there, whatever its capitals; the slicer's notes are for the root file's objects alone; a part whose file is missing is counted (_read_zip).
# Modified 2026-12-28 (with DESIGN_TURN_MIRRORED=1, standing on): the triangles of a part that its placement mirrors
# are turned round, so its outside stays outside (_read_zip).
# Modified 2026-12-28 (with DESIGN_SLICER_PARTS=1, standing on): PrusaSlicer's notes are read too, so its modifiers,
# support helpers and negative volumes are no material and each real volume is a part (_volumes); what is left out is counted.
# Modified 2026-12-27 (data only): Written.at says where a mesh element is written.
# Modified 2026-12-26 (with DESIGN_PLACE_UNIT=1, off by default): the offset of a placement is read in the
# unit of the model file that states it, as the corners are (_matrix).
# Modified 2026-12-26 (with DESIGN_WELD_3MF=1, off by default): the corners of a 3MF are joined as an STL's
# are, by distance at the precision of the numbers written, one written object at a time and before it is placed (_same_corners).
# Modified 2026-12-26 (data only): a mesh element's values carry the unit its model part states, word for word
# (Written.stated); the numbers are converted as before.
# Modified 2026-12-25 (with DESIGN_GRID_STEP=1, standing on): with_raw's values carry
# their element's triangles (Written), to read the step they were rounded to.
"""
Reading 3MF files (the 3D Manufacturing Format slicers save projects in).

A 3MF file is a zip of XML parts. Its build lists the objects to print, each placed by
a transform; an object is a mesh, or made of components (other objects, each with its
own transform, possibly kept in other files of the zip, as Bambu Studio and OrcaSlicer
do). Every printed object comes out as one mesh, in millimetres, laid out as on the
plate. Bambu Studio also marks the parts of an object as modifiers, negative volumes or
support blockers/enforcers (Metadata/model_settings.config); only the real parts
(normal_part) count, the others aren't material. PrusaSlicer writes all of them into one
mesh and notes whose the triangles are (Metadata/Slic3r_PE_model.config; read with
DESIGN_SLICER_PARTS). Each triangle is labelled with the
part (mesh) it came from: parts may overlap, and are then joined by a boolean union,
not by mending one mesh that crosses itself.
"""
import collections
import os
import re
import zipfile
import xml.etree.ElementTree as ET

import numpy as np

from mmm import threemf

CORE = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
PRODUCTION = "{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}"
UNITS = {"micron": 0.001, "millimeter": 1.0, "centimeter": 10.0, "inch": 25.4, "foot": 304.8, "meter": 1000.0}
PLACE_UNIT = os.environ.get("DESIGN_PLACE_UNIT") == "1"     # (2026-12-26, off) a placement's offset is in its model file's unit: _matrix
SLICER_PARTS = os.environ.get("DESIGN_SLICER_PARTS") == "1"     # (2026-12-28, standing on) _volumes, and what is left out is counted
ITEM_PATH = os.environ.get("DESIGN_ITEM_PATH") == "1"     # (2026-12-28, standing on) a build item's own model file
TURN_MIRRORED = os.environ.get("DESIGN_TURN_MIRRORED") == "1"   # (2026-12-28, standing on) a mirrored part's triangles are turned round
WELD = os.environ.get("DESIGN_WELD_3MF") == "1"     # (2026-12-26, off) corners joined by _same_corners instead of on cells of 1e-4 mm


def _matrix(text, unit=1.0):
    """A 3MF transform ("m00 m01 m02 m10... m32") as a 4 x 4 matrix acting on row vectors in millimetres. unit: the millimetres
    in one unit of the model file that states it. Its last row is a length in that unit (DESIGN_PLACE_UNIT): left as it was
    written, a part 3 inches from another stood 3 mm from it, inside it."""
    if not text:
        return np.eye(4)
    m = np.array([float(x) for x in text.split()]).reshape(4, 3)
    if PLACE_UNIT:
        m[3] *= unit
    return np.c_[m, [0, 0, 0, 1]]


class Written(np.ndarray):
    """One mesh element's values as written (k, 3), with its triangles (rows of these values) as.tris and the unit its
    model part states, word for word, as.stated (None: it states none), and where it is written, (model file, object id), as.at. The scale alone can't tell a stated millimetre
    from a missing or unknown word, which are read as millimetres too."""
    tris = None
    stated = None
    at = None


def read_3mf(path, with_raw=False, left=None):
    """[(name, points (n, 3), triangles (m, 3), part of each triangle (m,))]: every object
    the file's build prints. with_raw: also, per object, its mesh elements as written,
    [(values as parsed (k, 3), unit, composed transform 4 x 4)], for reading how the file
    wrote its numbers before placing (mmm/precision.read_writer, placed); returns
    (objects, raws). The values carry their element's triangles and stated unit (Written).
    left: a Counter given is told (DESIGN_SLICER_PARTS) which of the slicer's parts are no material, for threemf.tell_left_out:
    ("negative", the part) for shapes that cut holes, ("skipped", the part) for modifiers and support helpers; and (DESIGN_ITEM_PATH)
    ("missing", the part) where the file that holds it isn't in the zip."""
    with zipfile.ZipFile(path) as z:      # (closed after reading: an open handle keeps Windows from moving or deleting
        return _read_zip(z, with_raw, collections.Counter() if left is None else left)     # the file)


def _volumes(raw, F, at, notes, left):
    """(DESIGN_SLICER_PARTS) A written mesh as [(values, triangles, where it is written)], one for each volume of material that
    PrusaSlicer's notes name in it (threemf.volume_ranges), with the corners it uses: taken whole, a modifier came out as a
    second solid and a hole as a plug, and nobody was told. The others are counted in left."""
    out = []
    for k, (which, kind, _) in enumerate(notes):
        f = F[which]
        if kind in threemf.SKIP_PART_TYPES | threemf.NEGATIVE_PART_TYPES:
            left["negative" if kind in threemf.NEGATIVE_PART_TYPES else "skipped", at + (k,)] += 1
        elif len(f) == len(F):
            out.append((raw, F, at + (k,)))
        else:
            used, f = np.unique(f, return_inverse=True)
            out.append((raw[used], f.reshape(-1, 3), at + (k,)))
    return out


def _read_zip(z, with_raw, left):
    """read_3mf on an open zip."""
    names = set(z.namelist())
    root = "3D/3dmodel.model"
    if "_rels/.rels" in names:
        for rel in ET.fromstring(z.read("_rels/.rels")).iter():
            if rel.get("Type", "").endswith("/3dmodel") and rel.get("Target"):
                root = rel.get("Target").lstrip("/")
    models = {}

    def model(part):
        if part not in models:
            xml = ET.fromstring(z.read(part))
            models[part] = (UNITS.get(xml.get("unit", "millimeter"), 1.0),
                            {o.get("id"): o for o in xml.iter(CORE + "object")}, xml)
        return models[part]

    # Bambu Studio's notes on each object: its name, and what each of its parts is
    titles, kinds = {}, {}
    if "Metadata/model_settings.config" in names:
        for obj in ET.fromstring(z.read("Metadata/model_settings.config")).iter("object"):
            for md in obj.findall("metadata"):
                if md.get("key") == "name":
                    titles[obj.get("id")] = md.get("value")
            for part in obj.iter("part"):
                kinds[(obj.get("id"), part.get("id"))] = part.get("subtype", "normal_part")
    volumes = {}
    if SLICER_PARTS:
        named, _, volumes, _ = threemf._read_config(z)
        titles.update({oid: named[oid] for oid in volumes if named.get(oid)})

    def collect(part, oid, M, top, P, T, L, J, R=None):
        scale, objects, xml = model(part)
        obj = objects.get(oid)
        if obj is None or obj.get("type", "model") != "model":
            return
        mesh = obj.find(CORE + "mesh")
        if mesh is not None:
            raw = np.array([[float(v.get(a)) for a in "xyz"] for v in mesh.iter(CORE + "vertex")])
            F = np.array([[int(t.get(a)) for a in ("v1", "v2", "v3")] for t in mesh.iter(CORE + "triangle")])
            at = (str(part).lstrip("/"), oid)
            notes, fit = threemf.volume_ranges(volumes.get(oid) if part == root else None, F) if SLICER_PARTS else ([], True)
            if not fit:
                left["unsure", at] += 1
            for raw, F, at in _volumes(raw, F, at, notes, left) if notes else [(raw, F, at)]:
                V = raw * scale
                if not (len(V) and len(F)):
                    continue
                if R is not None:
                    raw = raw.view(Written)
                    raw.tris = F
                    raw.stated = xml.get("unit")
                    raw.at = at
                    R.append((raw, scale, M))
                if WELD:
                    J.append(_same_corners(np.asarray(raw), F) + sum(len(p) for p in P))
                if TURN_MIRRORED:
                    # (placed so, the triangles run the other way round: a sound part came in inside out, its volume taken from the
                    # others' on the plate, and small voids in it became solids)
                    F = threemf.faced(np.asarray(raw), F, M)
                T.append(F + sum(len(p) for p in P))
                P.append((np.c_[V, np.ones(len(V))] @ M)[:, :3])
                L.append(np.full(len(F), len(L)))
        comps = obj.find(CORE + "components")
        for c in comps if comps is not None else []:
            kind = kinds.get((top, c.get("objectid")), "normal_part")
            sub = (c.get(PRODUCTION + "path") or part).lstrip("/")
            if ITEM_PATH:
                sub = threemf.spelled(names, sub)
            if kind != "normal_part":
                if SLICER_PARTS:
                    left["negative" if kind == "negative_part" else "skipped", (sub, c.get("objectid"))] += 1
                continue                    # a modifier, negative volume or support helper
            collect(sub, c.get("objectid"), _matrix(c.get("transform"), scale) @ M, top, P, T, L, J, R)

    out, seen, raws = [], {}, []
    for item in model(root)[2].iter(CORE + "item"):
        oid = item.get("objectid")
        P, T, L, J, R = [], [], [], [], []
        # (the production extension lets an item say which file its object is in; asked for in the root, it was not there, or was another)
        src = threemf.spelled(names, (item.get(PRODUCTION + "path") or root).lstrip("/")) if ITEM_PATH else root
        if ITEM_PATH and src not in names:
            left["missing", (src, oid)] += 1
            continue
        top = oid if src == root else None      # (the slicer's notes go by the root file's numbers; another file's object 1 is another)
        collect(src, oid, _matrix(item.get("transform"), model(root)[0]), top, P, T, L, J, R if with_raw else None)
        if not T:
            continue
        raws.append(R)
        name = titles.get(top) or model(src)[1][oid].get("name") or f"object {oid}"
        name = re.sub(r'[<>:"/\\|?*]+', "_", name).strip() or f"object {oid}"
        seen[name] = seen.get(name, 0) + 1
        if seen[name] > 1:
            name = f"{name} ({seen[name]})"
        out.append((name,) + _weld(np.vstack(P), np.vstack(T), np.concatenate(L),
                                   np.concatenate(J) if WELD else None))
    return (out, raws) if with_raw else out


def _same_corners(raw, tris):
    """(DESIGN_WELD_3MF) One label per corner of a written object, corners that are one corner sharing it: the rule STL files
    have (features._weld_grid's step, features._distance_labels), on the values as written, before the unit and the placement.
    The step is precision.FORMAT_STEPS spacings of the number format, float32's where the values are float32 numbers: one corner a
    program worked out twice differs by that. The last decimal written is no reason to join: rounding writes one corner
    the same way twice, and keeps different ones a decimal apart (a finely cut scan bracket written to 5 decimals has corners
    1.4 of them apart, on a closed mesh). A wider crack is left to the repair's crack step, which joins open edges only.
    In cells of 0.0001 mm, a part 0.3 mm across lost 14 triangles, and on one of 200 mm which corners joined hung on where a
    cell's edge fell."""
    from scipy.spatial import cKDTree

    from . import features
    from mmm import precision

    lab = np.arange(len(raw))
    ok = np.isfinite(raw).all(axis=1)
    if not ok.any():
        return lab
    v = raw[ok]
    step = precision.FORMAT_STEPS * float(np.spacing(np.float32(np.abs(v).max())))
    u = np.unique(v, axis=0)
    if len(u) > 1 and len(cKDTree(u).query_pairs(step, output_type="ndarray")):
        # (how the values were written is read only where it can matter: reading the digits is the slow part. Float32's spacing is
        # the widest the rule can take)
        step = precision.FORMAT_STEPS * precision.of_mesh(raw, tris, [], name="the object's corners",
                                               writer=precision.read_writer(v)).rounding
    # (each group's label is its first corner's number)
    _, first, inv = np.unique(features._distance_labels(v, step), return_index=True, return_inverse=True)
    lab[ok] = np.nonzero(ok)[0][first[inv.ravel()]]
    return lab


def _weld(verts, tris, labels, joined=None):
    """Merge corners that coincide (as load_stl does for an STL's loose triangles). joined: a label per corner, equal for
    those that are one (_same_corners); None: those in one cell of 1e-4 mm are."""
    key = np.round(verts * 1e4).astype(np.int64)
    if joined is None:
        uniq, inv = np.unique(key, axis=0, return_inverse=True)
        n = len(uniq)
    else:
        _, inv = np.unique(joined, return_inverse=True)
        inv = inv.ravel()
        n = int(inv.max()) + 1
        kept = np.zeros((n, 3))
        kept[inv] = verts                   # (the value written last, as below)
        cell = np.round(kept * 1e4).astype(np.int64)
        # (numbered as before, by cell: which corners join no longer hangs on it, and an object that joins the same ones
        # comes out with the same numbers. Corners that share a cell go by their values)
        order = np.lexsort((kept[:, 2], kept[:, 1], kept[:, 0], cell[:, 2], cell[:, 1], cell[:, 0]))
        number = np.empty(n, dtype=np.int64)
        number[order] = np.arange(n)
        inv = number[inv]
    pts = np.zeros((n, 3))
    pts[inv.ravel()] = verts
    tris = inv.ravel()[tris]
    keep = (tris[:, 0] != tris[:, 1]) & (tris[:, 1] != tris[:, 2]) & (tris[:, 2] != tris[:, 0])
    return pts, tris[keep], labels[keep]
