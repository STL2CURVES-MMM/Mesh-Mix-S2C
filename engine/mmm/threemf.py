# Modified 2026-12-28 (with DESIGN_ITEM_PATH=1, standing on): a build item that names the model file its object is in
# is looked up there, as in read3mf.py, whatever its capitals (spelled); the slicer's notes are for the root file's objects alone; a part whose file is missing is told.
# Modified 2026-12-28 (with DESIGN_TURN_MIRRORED=1, standing on): the triangles of a part that its placement mirrors
# are turned round, as in read3mf.py (faced).
# Modified 2026-12-28 (with DESIGN_SLICER_PARTS=1, standing on): PrusaSlicer's notes on an object's volumes hold
# for its further copies too, and where they don't fit the mesh each connected piece goes to the volume that claims most of it, and the user is told
# (volume_ranges); a negative part typed "other" is counted; the words on what was left out are a function, which merged.py uses too (tell_left_out).
# Modified 2026-12-28 (with DESIGN_ONE_SHIFT=1, standing on): the parts of one object get one shift back, not one
# each, so none moves against another, and none gets back a shift that its placement holds already (_object_shift).
# Modified 2026-12-27 (data only): Part.made_of names the written mesh a part is made of.
"""3MF reader (core spec + production extension + slicer project files).

Handles project files from Bambu Studio, OrcaSlicer / Snapmaker Orca and
PrusaSlicer, as well as plain 3MF exports:

* objects stored in separate model files (``p:path`` components)
* nested components and their transforms
* build items (plate instances) and their transforms
* slicer part types: only *normal* parts are geometry; modifiers, support
  blockers/enforcers are skipped and negative parts are reported
* unit attribute (micron ... meter), converted to millimetres

What "one part" means for CAD: identical copies on the build plate are
converted once, in the part's original orientation (the slicer's plate
placement is removed), with any scaling done in the slicer kept. Each part
becomes its own named body.
"""
# Part of Manifold Mesh Mix (c) 2026 Tuna-The-First and Claude, AGPL-3.0, commit 4cf72ea.
# Modified 2026-12-26 (with DESIGN_PART_EXACT=1, standing on): a mesh's corners that are one corner by
# read3mf's rule (_same_corners) are written with one value, the one read3mf keeps, so a part converted alone starts from the
# corners it has on the whole plate. And, without a switch, data only: a Part carries the unit its model file states (stated).
# Modified 2026-10-26 for the stl2curves merged engine: limits against files that ask for
# more memory than any real project (MAX_MODEL_BYTES, MAX_VERTICES, MAX_TRIANGLES,
# MAX_PIECES: a 2 kB file of components nested ten deep took 12 GB in 60 s), numbers kept
# in flat arrays while parsing (a vertex as a tuple of strings took ~300 bytes, now 24),
# and triangle corners checked against the vertex list (a negative index counted back
# from the end and made up triangles).
import array
import collections
import os
import re
import zipfile
import xml.etree.ElementTree as ET

import numpy as np

CORE = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
PROD = "{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}"

UNIT_MM = {
    "micron": 0.001,
    "millimeter": 1.0,
    "centimeter": 10.0,
    "inch": 25.4,
    "foot": 304.8,
    "meter": 1000.0,
}

SKIP_PART_TYPES = {
    "modifier_part",
    "support_blocker",
    "support_enforcer",
    "parametermodifier",
    "supportblocker",
    "supportenforcer",
    "modifier",
}
PART_EXACT = os.environ.get("DESIGN_PART_EXACT") == "1"     # (2026-12-26, standing on) one value per corner, by read3mf's rule
NEGATIVE_PART_TYPES = {"negative_part", "negativevolume"}
SLICER_PARTS = os.environ.get("DESIGN_SLICER_PARTS") == "1"     # (2026-12-28, standing on) volume_ranges
ITEM_PATH = os.environ.get("DESIGN_ITEM_PATH") == "1"     # (2026-12-28, standing on) a build item's own model file
TURN_MIRRORED = os.environ.get("DESIGN_TURN_MIRRORED") == "1"   # (2026-12-28, standing on) see read3mf.TURN_MIRRORED
ONE_SHIFT = os.environ.get("DESIGN_ONE_SHIFT") == "1"       # (2026-12-28, standing on) _object_shift


class ThreeMFError(Exception):
    pass


# Limits far above real projects (the biggest slicer projects seen hold a few million
# triangles), below what would take the machine's memory:
MAX_MODEL_BYTES = 4 << 30       # one .model file, unpacked (bytes)
MAX_VERTICES = 50_000_000       # vertices in one .model file
MAX_TRIANGLES = 50_000_000      # triangles over all parts, every component copy counted
MAX_PIECES = 100_000            # meshes placed, every component copy counted
MAX_VISITS = 1_000_000          # objects visited expanding the components (meshes or not)

_TOO_BIG = ("This 3MF project is too big to convert: {what}. Split it into smaller projects, or export the parts "
            "you need as STL files.")


class Part:
    def __init__(self, name, tris, frame=0, stated=None, made_of=None):
        self.name = name
        self.tris = tris  # (n, 3, 3) float64, millimetres
        # parts with the same frame share coordinates (the parts of one
        # object; with the whole build plate, every part)
        self.frame = frame
        # the unit its model file states, word for word (None: it states none)
        self.stated = stated
        # the written mesh it is made of: ((its model file, its object id), that file's unit in mm, its placement, 4 x 4 on
        # column vectors, without the shift the slicer remembers), for the step its values were rounded to
        self.made_of = made_of


def _kept(entry):
    """(DESIGN_PART_EXACT) For each corner of an object's mesh, the corner whose value it takes: the last written of those that
    are one corner by read3mf's rule, as read3mf keeps it. Worked out once a mesh, however many copies are placed."""
    if "kept" not in entry:
        from mms2c.read3mf import _same_corners
        V, T = entry["mesh"]
        lab = _same_corners(V, T)
        last = np.zeros(len(V), dtype=np.int64)
        last[lab] = np.arange(len(V))
        entry["kept"] = last[lab]
    return entry["kept"]


def _parse_transform(s):
    if not s:
        return np.eye(4)
    v = [float(x) for x in s.split()]
    if len(v) != 12:
        return np.eye(4)
    M = np.eye(4)
    # 3MF stores the 3x4 matrix row-major for row vectors: p' = p * M
    M[:3, :3] = np.array(v[:9]).reshape(3, 3).T
    M[:3, 3] = v[9:12]
    return M


def _apply(M, P):
    return P @ M[:3, :3].T + M[:3, 3]


class _ModelFile:
    """Objects of one .model file: id -> (mesh or components, attributes)."""

    def __init__(self, zf, path):
        self.path = path
        self.objects = {}
        self.build = []
        self.unit = 1.0
        self.stated = None      # the unit's word as written; None: none stated
        self.n_vertices = 0
        try:
            size = zf.getinfo(path.lstrip("/")).file_size
        except KeyError:
            size = 0        # (zf.open below says it's missing)
        if size > MAX_MODEL_BYTES:
            raise ThreeMFError(_TOO_BIG.format(what=f"its model file unpacks to {size / 2**30:.1f} GB"))
        with zf.open(path.lstrip("/")) as fh:
            self._parse(fh)

    def _parse(self, fh):
        cur = None
        verts = array.array("d")
        tris = array.array("q")
        comps = []
        for event, el in ET.iterparse(fh, events=("start", "end")):
            tag = el.tag
            if event == "start":
                if tag == CORE + "model":
                    self.unit = UNIT_MM.get(el.get("unit", "millimeter"), 1.0)
                    self.stated = el.get("unit")
                elif tag == CORE + "object":
                    cur = dict(el.attrib)
                    verts, tris, comps = array.array("d"), array.array("q"), []
                continue
            # end events
            if tag == CORE + "vertex":
                # (a missing or broken number raises here: the reader calls the file damaged)
                verts.extend((float(el.get("x")), float(el.get("y")), float(el.get("z"))))
                self.n_vertices += 1
                if self.n_vertices > MAX_VERTICES:
                    raise ThreeMFError(_TOO_BIG.format(what=f"more than {MAX_VERTICES:,} vertices"))
            elif tag == CORE + "triangle":
                tris.extend((int(el.get("v1")), int(el.get("v2")), int(el.get("v3"))))
            elif tag == CORE + "component":
                comps.append(
                    {
                        "objectid": el.get("objectid"),
                        "path": el.get(PROD + "path"),
                        "transform": _parse_transform(el.get("transform")),
                    }
                )
            elif tag == CORE + "object" and cur is not None:
                oid = cur.get("id")
                entry = {"attrib": cur, "mesh": None, "components": comps}
                if verts and tris:
                    V = np.frombuffer(verts, dtype=np.float64).reshape(-1, 3)
                    T = np.frombuffer(tris, dtype=np.int64).reshape(-1, 3)
                    if T.min() < 0 or T.max() >= len(V):
                        raise ThreeMFError("This 3MF file is damaged: some of its triangles use corners that "
                                           "aren't in it. Try exporting it again.")
                    entry["mesh"] = (V, T)
                self.objects[oid] = entry
                cur = None
                el.clear()
            elif tag == CORE + "item":
                self.build.append(
                    {
                        "objectid": el.get("objectid"),
                        "path": el.get(PROD + "path") if ITEM_PATH else None,
                        "transform": _parse_transform(el.get("transform")),
                        "printable": el.get("printable", "1"),
                    }
                )
            if tag in (CORE + "vertex", CORE + "triangle"):
                el.clear()


def _read_config(zf):
    """Slicer part types/names: {(object_id, part_id): (type, name)} plus
    object names, from Bambu/Orca or PrusaSlicer config files."""
    names = {}
    parts = {}
    offsets = {}
    prusa_volumes = {}
    sources = {}
    files = set(zf.namelist())
    if "Metadata/model_settings.config" in files:
        try:
            root = ET.fromstring(zf.read("Metadata/model_settings.config"))
            for obj in root.findall("object"):
                oid = obj.get("id")
                for md in obj.findall("metadata"):
                    if md.get("key") == "name":
                        names[oid] = md.get("value")
                for part in obj.findall("part"):
                    pid = part.get("id")
                    ptype = (part.get("subtype") or "normal_part").lower()
                    pname = None
                    off = np.zeros(3)
                    for md in part.findall("metadata"):
                        k = md.get("key")
                        if k == "name":
                            pname = md.get("value")
                        elif k == "source_file" and md.get("value"):
                            sources.setdefault(oid, md.get("value"))
                        elif k in ("source_offset_x", "source_offset_y", "source_offset_z"):
                            try:
                                off["xyz".index(k[-1])] = float(md.get("value"))
                            except (TypeError, ValueError):
                                pass
                    parts[(oid, pid)] = (ptype, pname)
                    offsets[(oid, pid)] = off
        except ET.ParseError:
            pass
    for cfg in ("Metadata/Slic3r_PE_model.config", "Metadata/PrusaSlicer_model.config"):
        if cfg in files:
            try:
                root = ET.fromstring(zf.read(cfg))
                for obj in root.findall("object"):
                    oid = obj.get("id")
                    for md in obj.findall("metadata"):
                        if md.get("key") == "name":
                            names[oid] = md.get("value")
                    vols = []
                    for vol in obj.findall("volume"):
                        first = int(vol.get("firstid", "0"))
                        last = int(vol.get("lastid", "-1"))
                        vtype, vname = "modelpart", None
                        for md in vol.findall("metadata"):
                            k = md.get("key")
                            if k == "volume_type":
                                vtype = (md.get("value") or "ModelPart").lower()
                            elif k == "modifier" and md.get("value") == "1":
                                vtype = "parametermodifier"
                            elif k == "name":
                                vname = md.get("value")
                        vols.append((first, last, vtype, vname))
                    prusa_volumes[oid] = vols
            except ET.ParseError:
                pass
    # objects with a meaningless name ("export", "Object 3", "Body") are
    # better known by the file they were imported from
    for oid, src in sources.items():
        if _generic_name(names.get(oid)):
            names[oid] = os.path.basename(src)
    return names, parts, prusa_volumes, offsets


def spelled(names, part):
    """(DESIGN_ITEM_PATH) A model file's name as the zip has it: the package standard takes names that differ only in capitals for one."""
    return part if part in names else min((n for n in names if n.casefold() == part.casefold()), default=part)


def volume_ranges(vols, T):
    """(DESIGN_SLICER_PARTS) The volumes of one written mesh by PrusaSlicer's notes on it (_read_config: first and last triangle,
    type and name of each): ([(which of its triangles T, type, name)], whether the notes fit). They fit where they share the
    triangles out one volume after another, as the slicer writes them. Where they don't, another program has changed the mesh
    since. The slicer gives each volume corners of its own, so a connected piece lies in one volume: it goes to the one that claims most
    of its triangles, and what nobody claims is material. (Thrown away instead, for one triangle too few, the notes let a hole in as a plug.)"""
    vols = [(max(first, 0), last, kind, name) for first, last, kind, name in vols or [] if last >= first]      # (an empty volume says nothing)
    if not vols or not len(T):
        return [], True
    order = sorted(v[:2] for v in vols)
    if [first for first, _ in order] + [len(T)] == [0] + [last + 1 for _, last in order]:
        return [(slice(first, last + 1), kind, name) for first, last, kind, name in vols], True
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    claim = np.zeros(len(T), dtype=np.int64)        # (0: nobody's)
    for k, (first, last, *_) in enumerate(vols, 1):
        claim[first:last + 1] = k
    n, many = int(T.max()) + 1, len(vols) + 1
    links = coo_matrix((np.ones(2 * len(T), dtype=np.int8), (T[:, :2].ravel(), T[:, 1:].ravel())), shape=(n, n))
    piece = connected_components(links, directed=False)[1][T[:, 0]]
    pair, count = np.unique(piece * many + claim, return_counts=True)
    pair = pair[np.argsort(count, kind="stable")]       # (the most last: it is the one that stays)
    most = np.zeros(n, dtype=np.int64)
    most[pair // many] = pair % many
    sorts = [(np.flatnonzero(most[piece] == k % many), kind, name) for k, (_, _, kind, name) in enumerate(vols + [(0, 0, "modelpart", None)], 1)]
    return [s for s in sorts if len(s[0])], False


def tell_left_out(report, left, once=False):
    """What the slicer's project marks as no material, or doesn't hold, and so isn't in the STEP file. left: {(why, which part): how many copies of it the
    plate holds}. once: each part is converted once however many copies there are, so it is counted once."""
    n = collections.Counter()
    for (why, _), copies in left.items():
        n[why] += 1 if once else copies
    if n["skipped"]:
        report.log(f"Skipped {n['skipped']} modifier or support part(s) from the slicer project")
    if n["negative"]:
        report.warn(f"{n['negative']} negative part(s) from the slicer (shapes that cut holes) were ignored, so those holes are not in the STEP file.")
    if n["missing"]:
        report.warn(f"{n['missing']} part(s) of this 3MF project are not in the STEP file: the project says which file they are in, but that file isn't in it. "
                    "Try saving the project again.")
    if n["unsure"]:
        report.warn("The slicer's notes on which parts of this project are solid don't fit its mesh exactly: another program has changed it since. "
                    "They were followed as far as they go, so check that no part is missing and no hole is filled.")


def _generic_name(name):
    import re

    if not name:
        return True
    stem = os.path.splitext(name.strip())[0]
    return bool(re.fullmatch(r"(export|object|body|mesh|part|model|untitled|default|solid|shape|component|stl)[\s_-]*\d*", stem, re.I))


def _object_shift(comps, oid, M, offsets):
    """(DESIGN_ONE_SHIFT) What brings an object back to where it was drawn, the same for all its parts; None where none states a
    shift. Bambu Studio and Orca centre each part and remember by how much, but the placements may hold those shifts already: in
    an object of several parts always (less the object's middle), in one of a single part where the slicer hasn't centred the
    object too (14 of the 57 in our own projects). Added once more, two parts drawn 20 apart stood 40 apart, and a ball drawn on
    the ground stood above it by its radius. So the first part that states a shift is put where it was drawn (its shift less the
    place its middle has now, which a turn of the part doesn't change), and the others go with it. M: the object's placement."""
    for c in comps:
        off = offsets.get((oid, c["objectid"]))
        if off is not None and off.any():
            return off - (M @ c["transform"])[:3, 3]
    return None


def faced(V, F, M):
    """(DESIGN_TURN_MIRRORED) The triangles F of a mesh as written (corners V), with its outside outside where M places it: turned round
    where M mirrors it. But not where it was written inside out: such a mesh stands right once mirrored. (Turned blindly, its
    small voids became solids.) The volume is measured about the mesh's own middle, so a small gap doesn't change its sign."""
    if not len(F) or np.linalg.det(M[:3, :3]) >= 0:
        return F
    C = V[F] - V[F].mean(axis=(0, 1))
    return F if np.einsum("ij,ij->", C[:, 0], np.cross(C[:, 1], C[:, 2])) < 0 else F[:, ::-1]


def _mkey(M):
    return tuple(np.round(M[:3, :4].ravel(), 4).tolist())


def _polar_scale(M):
    """Symmetric stretch part S of the linear map L = R S (keeps slicer
    scaling, drops rotation and translation)."""
    L = M[:3, :3]
    out = np.eye(4)
    if np.linalg.det(L) < 0:
        # mirrored in the slicer: keep the mirror (and so the plate's turn too)
        out[:3, :3] = L
        return out
    U, sv, Vt = np.linalg.svd(L)
    S = Vt.T @ np.diag(sv) @ Vt
    if np.abs(S - np.eye(3)).max() > 1e-4:  # ignore float noise
        out[:3, :3] = S
    return out


def read_3mf(path, layout="parts", report=None):
    """Return a list of Part objects.

    layout="parts": each distinct part once, original orientation (default)
    layout="plate": every instance where it sits on the build plate
    layout="objects": the plate too, but only parts of one object share a frame, so no two objects are taken for touching (merged.PLATE_FALLBACK)
    """
    try:
        zf = zipfile.ZipFile(path)
    except zipfile.BadZipFile:
        raise ThreeMFError("This doesn't look like a valid 3MF file (it may be damaged or incomplete).")
    with zf:
        names_in = set(zf.namelist())
        main = None
        for cand in ("3D/3dmodel.model", "3D/3DModel.model"):
            if cand in names_in:
                main = cand
                break
        if main is None:
            # find the root model through the package relationships
            try:
                rels = zf.read("_rels/.rels").decode("utf-8", "replace")
                m = re.search(r'Target="([^"]+\.model)"', rels)
                if m:
                    main = m.group(1).lstrip("/")
            except KeyError:
                pass
        if main is None:
            models = [n for n in names_in if n.lower().endswith(".model")]
            if not models:
                raise ThreeMFError("This 3MF file has no 3D model in it.")
            main = models[0]
        files = {}

        def model_file(p):
            p = p.lstrip("/")
            if ITEM_PATH:
                p = spelled(names_in, p)
            if p not in files:
                files[p] = _ModelFile(zf, p)
            return files[p]

        root = model_file(main)
        cfg_names, cfg_parts, prusa_volumes, cfg_offsets = _read_config(zf)
        unit = root.unit
        placed = {"pieces": 0, "triangles": 0, "visits": 0}

        def budget(n_tris):
            """Count one more mesh placed, before its corners are copied: components
            can place a mesh in many copies, nested many deep (each level multiplies)."""
            placed["pieces"] += 1
            placed["triangles"] += n_tris
            if placed["pieces"] > MAX_PIECES:
                raise ThreeMFError(_TOO_BIG.format(what=f"its components place more than {MAX_PIECES:,} meshes"))
            if placed["triangles"] > MAX_TRIANGLES:
                raise ThreeMFError(_TOO_BIG.format(what=f"its parts hold more than {MAX_TRIANGLES:,} triangles"))

        def expand(mf, oid, M, top_oid, depth=0):
            """Yield (tris, name, part_type) for an object, recursing into
            components. ``top_oid`` is the build-level object id."""
            if depth > 16:
                return
            # (components that place nothing still multiply: ten each, nested to the depth
            # limit, would be visited 1e16 times)
            placed["visits"] += 1
            if placed["visits"] > MAX_VISITS:
                raise ThreeMFError(_TOO_BIG.format(what=f"its components nest more than {MAX_VISITS:,} copies"))
            obj = mf.objects.get(oid)
            if obj is None:
                return
            otype = obj["attrib"].get("type", "model").lower()
            if otype in ("support", "solidsupport", "other"):
                kind = cfg_parts.get((top_oid, oid), ("",))[0]
                if SLICER_PARTS and kind in SKIP_PART_TYPES | NEGATIVE_PART_TYPES:
                    yield None, None, kind, (mf.path, oid, 0), None      # (nothing to read, only to be counted and told)
                return
            if obj["mesh"] is not None:
                V, T = obj["mesh"]
                budget(len(T))
                face = lambda F: faced(V, F, M) if TURN_MIRRORED else F
                if PART_EXACT:
                    V = V[_kept(obj)]
                Vt = _apply(M, V)
                if shift is not None:
                    Vt = Vt + shift
                elif layout == "parts" and (top_oid, oid) in cfg_offsets:
                    # Bambu/Orca centre imported meshes and remember by how
                    # much: adding it back restores the original coordinates
                    Vt = Vt + cfg_offsets[(top_oid, oid)]
                Vt = Vt * unit
                made = ((str(mf.path).lstrip("/"), oid), unit, M)
                ptype, pname = cfg_parts.get((top_oid, oid), ("normal_part", None))
                vols = prusa_volumes.get(top_oid) if not SLICER_PARTS else None
                # (the notes are on the object that holds the mesh. A second copy on the plate is an object of its own, made
                # of the first: looked up by its number, there were none, and modifiers and holes came in as material)
                notes, fit = volume_ranges(prusa_volumes.get(oid) if mf is root else None, T) if SLICER_PARTS else ([], True)
                if not fit:
                    left["unsure", (mf.path, oid)] += 1
                if notes:
                    for vi, (which, vtype, vname) in enumerate(notes):      # (each volume is a written mesh of its own: read3mf._volumes)
                        yield Vt[face(T[which])], vname, vtype, (mf.path, oid, vi, _mkey(M)), ((*made[0], vi), unit, M)
                elif vols:
                    for vi, (first, last, vtype, vname) in enumerate(vols):
                        sub = T[first:last + 1] if last >= first else T
                        yield Vt[face(sub)], vname, vtype, (mf.path, oid, vi, _mkey(M)), made
                else:
                    yield Vt[face(T)], pname, ptype, (mf.path, oid, 0, _mkey(M)), made
            for c in obj["components"]:
                cmf = model_file(c["path"]) if c["path"] else mf
                yield from expand(cmf, c["objectid"], M @ c["transform"], top_oid, depth + 1)

        items = root.build
        if not items:
            items = [{"objectid": oid, "transform": np.eye(4), "printable": "1"} for oid in root.objects]

        parts = []
        seen = {}
        left = collections.Counter()        # (tell_left_out's)
        shift = None        # (DESIGN_ONE_SHIFT: the object's, read by expand)
        for item_no, it in enumerate(items):
            oid = it["objectid"]
            if it.get("path") and spelled(names_in, it["path"].lstrip("/")) not in names_in:
                left["missing", (it["path"], oid)] += 1
                continue
            src = model_file(it["path"]) if it.get("path") else root
            top = oid if src is root else None      # (the slicer's notes go by the root file's numbers; another file's object 1 is another)
            M_item = it["transform"]
            if layout == "parts":
                M_use = _polar_scale(M_item)
            else:
                M_use = M_item
            if ONE_SHIFT and layout == "parts":
                shift = _object_shift(src.objects.get(oid, {}).get("components", ()), top, M_use, cfg_offsets)
            pieces = list(expand(src, oid, M_use, top))
            normal = []
            idents = []
            for tris, pname, ptype, ident, made in pieces:
                pt = (ptype or "normal_part").lower()
                if pt in SKIP_PART_TYPES:
                    left["skipped", ident[:3]] += 1
                    continue
                if pt in NEGATIVE_PART_TYPES:
                    left["negative", ident[:3]] += 1
                    continue
                normal.append((tris, pname, model_file(ident[0]).stated, made))
                idents.append(ident)
            if not normal:
                continue
            obj_name = cfg_names.get(top) or src.objects.get(oid, {}).get("attrib", {}).get("name") or f"Part {oid}"
            obj_name = os.path.splitext(obj_name)[0] if obj_name.lower().endswith((".stl", ".obj", ".step", ".stp", ".3mf")) else obj_name
            if layout == "parts":
                # copies of the same part (same mesh, same scaling) once
                key = tuple(sorted(idents))
                if key in seen:
                    continue
                seen[key] = True
            for k, (tris, pname, stated, made) in enumerate(normal):
                nm = obj_name if len(normal) == 1 else f"{obj_name} - {pname or f'part {k + 1}'}"
                parts.append(Part(nm, tris, 0 if layout == "plate" else item_no, stated, made))
        if report is not None:
            tell_left_out(report, left, once=SLICER_PARTS and layout == "parts")
            report.log(f"3MF project: {len(parts)} part(s) from {len(items)} object(s) on the plate")
        if not parts:
            raise ThreeMFError("This 3MF project has no printable parts (only modifiers or support blockers).")
        return parts
