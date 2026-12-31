# Modified 2026-12-30 (speed only): with EFF_SAVED_ONCE=1 the saved file's second check takes the shape the first one read (read_again), and with
# EFF_CHECK_LOOPS=1 the preview reads each face's triangles once (_nodes, _triangles).
# Modified 2026-12-30 (with DESIGN_INSIDE_OUT=1): a solid isn't saved inside out and called sound. Closed shells that enclose nothing are left out
# (without_flakes), the sign is asked of every solid of the saved file (verify_step), and a file still inside out after the repairs is not sound (final_word).
# Modified 2026-12-29: with Units not on mm, a file of one body was saved
# 25.4, 10 or 1,000 times too big, and the build's checks threw good faces away. The readers put OpenCascade's working unit back
# (_in_model_unit), and a writer told no unit writes the model's. No switch: in mm nothing changes.
# Modified 2026-12-27 last (with DESIGN_VOLUME_ROOM=1, standing on):
# verify_step and final_word allow a solid the volume that the mesh's flat triangles cut off its curves (volume_near), where that is more than 5%.
# Modified 2026-12-27 (with DESIGN_NAME_UNCOUNTED=1, standing on): write_step sets OpenCascade's count in the
# product's name to 0 before the writer lays out its lines (_count_to_zero), then takes it off: it stayed in names of 25 letters or more.
# Modified 2026-12-27 (reached only with DESIGN_LOOSE_SAVED=1): verify_step is told how many named loose
# open surfaces the file was saved with (loose_surfaces). Their rims are no gaps and they are left out of the volume, so the saved file is not
# sent to repair for them, and final_word says what the file holds. The file is still not sound, as any file with an open surface.
# Modified 2026-12-22: verify_step
# takes loose_limit and then measures loose_length, the share of the file's edge length (as read back) whose stated tolerance is wider
# than that limit. A reported number only: nothing judged, nothing written changes.
# Modified 2026-12-18 (with DESIGN_TRUE_UNCERTAINTY=1, off by default): write_step and write_step_named state the file's
# uncertainty as max(the writer's average, the largest pcurve gap written) (readback.state_true; the values in STATED).
# Modified 2026-12-16 (with DESIGN_EXTRUDE_REACH=1, off by default): _edges_as_read names up
# to NAME_LOOSE loose edges, each with its faces' numbers in the file, for the result and the faults file.
# Modified 2026-12-10 (with DESIGN_EDGE_REPORT=1, off by default): verify_step also reads how far each edge stands from its own faces in the file as read back (_edges_as_read); a report only.
# Modified 2026-12-09: is_valid() goes through meshguard.valid (watched with DESIGN_CHECK_GUARD=1).
"""STEP writing, validation and preview export."""
# Modified 2026-12-02: the preview file also says what kind of surface each face is (facekind.py; the "KIND" block).
# Part of Manifold Mesh Mix (c) 2026 Tuna-The-First and Claude, AGPL-3.0, commit 4cf72ea.
# Modified 2026-12-06: OpenCascade's process-wide counts are taken out of what is written, so the same part's file is the same bytes whichever process wrote it: write_step takes the count off the product's name ('B 6' after other files, 'B 3' in a fresh process; _patch_header uncount), write_step_named numbers the assembly's usage occurrences 1, 2,... (renumber).
# Modified 2026-11-15 (design intent): the read-back check names each broken face (and which of its outlines, edges and corners fail; slivers called so, patch 97), where it is and why (_describe_bad_face; "bad_face_list" in the result).
# Modified 2026-11-04: messages and file metadata users see name the current program (Mesh Mix-S2C).
# Modified 2026-11-03 for the stl2curves merged engine: spindle tori and surfaces of revolution are saved
# as B-spline surfaces (_readable_everywhere), because Fusion misreads what OCC's writer makes of them.
# Modified 2026-11-02 for the stl2curves merged engine: verify_step also says whether the file
# reads back as sound solids (open_shells, sound), final_word turns that into the report's
# valid and an error the user sees, and open_up saves what doesn't close as OPEN_SHELL: a
# file of 2 tiny solids and 3 open shells, written as 5 CLOSED_SHELL, came back valid.
import contextlib
import os
# Modified 2026-11-02: the mesher goes through meshguard; broad handlers call faults.caught.
from . import faults
from . import meshguard
import re
import struct

import numpy as np

from OCP.BRep import BRep_Builder, BRep_Tool
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box
from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.Interface import Interface_Static
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Reader, STEPControl_Writer
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_REVERSED, TopAbs_SHELL, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS, TopoDS_Compound, TopoDS_Shell, TopoDS_Solid
from OCP.gp import gp_Identity

def quiet_occ():
    """Silence OpenCASCADE's console chatter (it would corrupt JSON output)."""
    try:
        from OCP.Message import Message, Message_Gravity

        for pr in list(Message.DefaultMessenger_s().Printers()):
            pr.SetTraceLevel(Message_Gravity.Message_Fail)
    except Exception as fault:
        faults.caught(fault)


quiet_occ()

# Creating the first STEP writer initialises the translator and resets all
# write.* parameters to their defaults, so do it once up front; settings
# made afterwards (no pcurves, units, product name) then actually apply.
STEPControl_Writer()

# Write each edge's 2D curve on its faces too. They are optional in STEP,
# but readers that rebuild them by projection can trim small faces
# differently from the original; with them the model reads back exactly.
# Costs a larger file.
PCURVES = True

UNIT_NAMES = {"mm": "MM", "cm": "CM", "m": "M", "in": "INCH", "inch": "INCH", "um": "UM", "ft": "FT"}


def count(shape, kind):
    """Number of distinct sub-shapes of a kind (shared edges counted once)."""
    try:
        from OCP.TopExp import TopExp
        from OCP.collections import IndexedMap_TopoDS_Shape_TopTools_ShapeMapHasher as _Map

        m = _Map()
        TopExp.MapShapes_s(shape, kind, m)
        return int(m.Size())
    except Exception as fault:
        faults.caught(fault)
        exp = TopExp_Explorer(shape, kind)
        n = 0
        while exp.More():
            n += 1
            exp.Next()
        return n


def shape_stats(shape):
    return {
        "solids": count(shape, TopAbs_SOLID),
        "shells": count(shape, TopAbs_SHELL),
        "faces": count(shape, TopAbs_FACE),
        "edges": count(shape, TopAbs_EDGE),
    }


def is_valid(shape):
    try:
        from . import meshguard
        return meshguard.valid(shape)       # (watched with DESIGN_CHECK_GUARD=1: a crash in OCC's check fails only this shape)
    except Exception as fault:
        faults.caught(fault)
        return False


def volume(shape, eps=1e-5):
    # adaptive integration: the default fixed-order rule is inaccurate on
    # trimmed periodic faces (tori, cones with seams)
    p = GProp_GProps()
    try:
        BRepGProp.VolumeProperties_s(shape, p, eps)
    except Exception as fault:
        faults.caught(fault)
        BRepGProp.VolumeProperties_s(shape, p)
    return float(p.Mass())


def area(shape, eps=1e-5):
    p = GProp_GProps()
    try:
        BRepGProp.SurfaceProperties_s(shape, p, eps)
    except Exception as fault:
        faults.caught(fault)
        BRepGProp.SurfaceProperties_s(shape, p)
    return float(p.Mass())


# metres per unit of the model's numbers
METRES_PER_UNIT = {"mm": 0.001, "cm": 0.01, "m": 1.0, "in": 0.0254, "ft": 0.3048, "um": 1e-6}


_model_unit = "mm"
_WORKING_UNIT = "xstep.cascade.unit"


def set_model_unit(unit):
    """The unit the model's numbers are in. STEP files are written in it
    (the numbers unchanged, labelled with the unit), and files read back to
    check them come back in it, so they compare with the mesh."""
    global _model_unit
    _model_unit = unit if unit in METRES_PER_UNIT else "mm"


@contextlib.contextmanager
def _in_model_unit():
    """OpenCascade's working unit set to the model's while a file is read, then put back. It is the whole process's: left on
    inches, every file written after a read came out 25.4 times too big, the front end's own too, and any other
    reader took its files in inches. Writing needs none: the writers put the numbers down as they are, under the unit's name.
    Enter it once the reader is made: making the first one resets the unit."""
    was = Interface_Static.CVal_s(_WORKING_UNIT)
    Interface_Static.SetCVal_s(_WORKING_UNIT, UNIT_NAMES[_model_unit])
    try:
        yield
    finally:
        Interface_Static.SetCVal_s(_WORKING_UNIT, was)


def _revolved_when_written(shape):
    """Whether the file would hold a surface of revolution. OpenCascade's writer makes one of any torus
    wider than its ring (a spindle torus, R < r), with a spline for its profile."""
    from OCP.BRep import BRep_Tool
    from OCP.Geom import Geom_RectangularTrimmedSurface, Geom_SurfaceOfRevolution, Geom_ToroidalSurface
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    ex = TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        s = BRep_Tool.Surface_s(TopoDS.Face(ex.Current()))
        ex.Next()
        if isinstance(s, Geom_RectangularTrimmedSurface):
            s = s.BasisSurface()
        if isinstance(s, Geom_SurfaceOfRevolution) or (isinstance(s, Geom_ToroidalSurface) and s.MajorRadius() < s.MinorRadius()):
            return True
    return False


def _readable_everywhere(shape):
    """The shape with what would be saved as a surface of revolution made a B-spline surface instead, the
    same shape exactly. Fusion can read a SURFACE_OF_REVOLUTION badly wrong
    where OpenCascade reads it correctly, so no check of ours sees it: stl2step's test part 25,
    127,622 mm3, had a volume of 358,236 in Fusion from one such face of 62 mm2, and 127,539 with it as a
    B-spline. ShapeCustom converts surfaces of revolution but not tori, so the shape goes through the writer
    first. Call this before setting the writer's unit: the file in between is plain millimetres, read straight
    back, which leaves the numbers as they are in any unit. A shape without such a surface comes back
    untouched, so its file doesn't change."""
    if not _revolved_when_written(shape):
        return shape
    import tempfile

    from OCP.ShapeCustom import ShapeCustom

    Interface_Static.SetCVal_s("write.step.schema", "AP214IS")
    Interface_Static.SetCVal_s("write.step.unit", "MM")
    Interface_Static.SetIVal_s("write.surfacecurve.mode", 1 if PCURVES else 0)
    fd, tmp = tempfile.mkstemp(suffix=".step")
    os.close(fd)
    try:
        w = STEPControl_Writer()
        if w.Transfer(shape, STEPControl_AsIs) != IFSelect_RetDone or w.Write(tmp) != IFSelect_RetDone:
            raise RuntimeError("STEP write failed on the way to B-spline surfaces")
        r = STEPControl_Reader()
        if r.ReadFile(tmp) != IFSelect_RetDone or not r.TransferRoots():
            raise RuntimeError("STEP read failed on the way to B-spline surfaces")
        return ShapeCustom.ConvertToBSpline_s(r.OneShape(), False, True, False, False)
    finally:
        os.remove(tmp)


def write_step_named(items, path, product_name="Part", unit=None):
    """Write [(shape, name)] as named parts (an assembly when there are
    several), so CAD browsers show meaningful part names. unit: as for write_step."""
    unit = unit or _model_unit
    items = [(_readable_everywhere(s), n) for s, n in items]
    from OCP.STEPCAFControl import STEPCAFControl_Writer
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDataStd import TDataStd_Name
    from OCP.TDocStd import TDocStd_Document
    from OCP.TopLoc import TopLoc_Location
    from OCP.XCAFApp import XCAFApp_Application
    from OCP.XCAFDoc import XCAFDoc_DocumentTool

    Interface_Static.SetCVal_s("write.step.schema", "AP214IS")
    Interface_Static.SetCVal_s("write.step.unit", UNIT_NAMES.get(unit, "MM"))
    Interface_Static.SetIVal_s("write.surfacecurve.mode", 1 if PCURVES else 0)
    app = XCAFApp_Application.GetApplication_s()
    doc = TDocStd_Document(TCollection_ExtendedString("MDTV-XCAF"))
    app.InitDocument(doc)
    # the document's numbers are in the model's unit (without this they'd
    # be taken as millimetres and scaled)
    XCAFDoc_DocumentTool.SetLengthUnit_s(doc, METRES_PER_UNIT.get(unit, 0.001))
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    if len(items) == 1:
        lab = st.AddShape(items[0][0], False)
        TDataStd_Name.Set_s(lab, TCollection_ExtendedString(_clean_name(items[0][1] or product_name), True))
    else:
        asm = st.NewShape()
        TDataStd_Name.Set_s(asm, TCollection_ExtendedString(_clean_name(product_name), True))
        used = {}
        for shape, name in items:
            nm = _clean_name(name or "Part")
            used[nm] = used.get(nm, 0) + 1
            if used[nm] > 1:
                nm = f"{nm} ({used[nm]})"
            lab = st.AddShape(shape, False)
            TDataStd_Name.Set_s(lab, TCollection_ExtendedString(nm, True))
            st.AddComponent(asm, lab, TopLoc_Location())
        st.UpdateAssemblies()
    w = STEPCAFControl_Writer()
    w.SetNameMode(True)
    w.SetColorMode(False)
    w.SetLayerMode(False)
    if not w.Transfer(doc, STEPControl_AsIs):
        raise RuntimeError("STEP transfer failed")
    tmp = path + ".part"
    st_ = w.Write(tmp)
    if st_ != IFSelect_RetDone:
        raise RuntimeError(f"STEP write failed ({st_})")
    _patch_header(tmp, product_name, renumber=True)
    _state_true(tmp, [sh for sh, _ in items])
    os.replace(tmp, path)


def read_step_named(path):
    """Read a STEP file the way write_step_named writes it: [(shape, part
    name)], one entry per part of an assembly (placed where it sits)."""
    from OCP.STEPCAFControl import STEPCAFControl_Reader
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDataStd import TDataStd_Name
    from OCP.TDF import TDF_Label
    from OCP.TDocStd import TDocStd_Document
    from OCP.XCAFApp import XCAFApp_Application
    from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ShapeTool
    from OCP.collections import Sequence_TDF_Label

    app = XCAFApp_Application.GetApplication_s()
    doc = TDocStd_Document(TCollection_ExtendedString("MDTV-XCAF"))
    app.InitDocument(doc)
    r = STEPCAFControl_Reader()
    r.SetNameMode(True)
    r.SetColorMode(False)
    r.SetLayerMode(False)
    XCAFDoc_DocumentTool.SetLengthUnit_s(doc, METRES_PER_UNIT[_model_unit])
    with _in_model_unit():
        if r.ReadFile(path) != IFSelect_RetDone or not r.Transfer(doc):
            raise RuntimeError("STEP read failed")
    tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())

    def name_of(lab):
        attr = TDataStd_Name()
        if lab.FindAttribute(TDataStd_Name.GetID_s(), attr):
            return attr.Get().ToExtString()
        return None

    items = []
    free = Sequence_TDF_Label()
    tool.GetFreeShapes(free)
    for i in range(1, free.Length() + 1):
        lab = free.Value(i)
        if XCAFDoc_ShapeTool.IsAssembly_s(lab):
            comps = Sequence_TDF_Label()
            XCAFDoc_ShapeTool.GetComponents_s(lab, comps, False)
            for j in range(1, comps.Length() + 1):
                comp = comps.Value(j)
                ref = TDF_Label()
                XCAFDoc_ShapeTool.GetReferredShape_s(comp, ref)
                items.append((XCAFDoc_ShapeTool.GetShape_s(comp), name_of(ref) or name_of(comp)))
        else:
            items.append((XCAFDoc_ShapeTool.GetShape_s(lab), name_of(lab)))
    if not items:
        raise RuntimeError("the STEP file has no shapes")
    return items


def _clean_name(s):
    s = str(s).strip() or "Part"
    return "".join(ch for ch in s if ch.isprintable())[:120]


def write_step(shape, path, product_name="Part", unit=None, schema="AP214"):
    """Write the shape, its numbers as they are, labelled with unit: the model's own where none is given, as read_step takes
    them. (The build's checks write and read back without naming one: labelled mm and read in inches, a part came back 25.4
    times too small, its faces were lined up with the wrong ones, and good planes and cylinders were called broken.)"""
    unit = unit or _model_unit
    shape = _readable_everywhere(shape)
    Interface_Static.SetCVal_s("write.step.schema", "AP214IS" if schema == "AP214" else schema)
    Interface_Static.SetCVal_s("write.step.unit", UNIT_NAMES.get(unit, "MM"))
    Interface_Static.SetIVal_s("write.surfacecurve.mode", 1 if PCURVES else 0)
    try:
        Interface_Static.SetCVal_s("write.step.product.name", product_name)
    except Exception as fault:
        faults.caught(fault)
    w = STEPControl_Writer()
    try:
        w.Model().SetWriteLengthUnit(1.0)
    except Exception as fault:
        faults.caught(fault)
    st = w.Transfer(shape, STEPControl_AsIs)
    if st != IFSelect_RetDone:
        raise RuntimeError(f"STEP transfer failed ({st})")
    zero = NAME_UNCOUNTED and _count_to_zero(w.Model())
    tmp = path + ".part"
    st = w.Write(tmp)
    if st != IFSelect_RetDone:
        raise RuntimeError(f"STEP write failed ({st})")
    _patch_header(tmp, product_name, uncount=not NAME_UNCOUNTED, zero=zero)
    _state_true(tmp, [shape])
    os.replace(tmp, path)


STATED = {}     # (DESIGN_TRUE_UNCERTAINTY) the last file's stated uncertainty: {"before": the writer's, "after": as saved}


def _state_true(path, shapes):
    """(DESIGN_TRUE_UNCERTAINTY) the file states the largest pcurve gap written when that is above the writer's
    average (readback.state_true: a reader at its default redraws every pcurve standing off by more than the stated
    value, and the redraw can be wrong)."""
    from . import readback
    STATED.clear()
    if not readback.ON:
        return
    got = readback.state_true(path, shapes)
    if got:
        STATED.update(before=got[0], after=got[1])


# The product's name as STEPControl_Writer writes it: write.step.product.name, a space and a count of the products this
# process has written ('Part 1', 'Part 2',...), in both of PRODUCT's name fields alike.
_COUNTED_PRODUCT = re.compile(rb"PRODUCT\('((?:[^']|'')*) (\d+)','((?:[^']|'')*) (\d+)'")


NAME_UNCOUNTED = os.environ.get("DESIGN_NAME_UNCOUNTED", "0") == "1"    # (standing on) see _count_to_zero


# The same with the count set to 0 beforehand, wherever the writer broke the line: before a name, before the comma after
# it, or inside one of over 70 letters.
_ZERO_PRODUCT = re.compile(rb"(PRODUCT\(\s*'(?:[^']|'')*?)\n? \n?0('\s*,\s*'(?:[^']|'')*?)\n? \n?0(?='\s*,)")


def _count_to_zero(model):
    """(DESIGN_NAME_UNCOUNTED) Set the count in the name of the one product about to be written to 0; True if it had one.
    Taken off the written text as it came (_COUNTED_PRODUCT), the count stayed in every name the writer had put on a line of
    its own, from 25 letters up ('.. 15' in Fusion's browser), and from 20 letters up the lines were broken by how many
    digits it had, so the file still hung on what its process had written before. With 0 in the model the lines are the same
    in any process, and _patch_header knows what to take off. (A name set without any count would do too, but it moves
    line breaks in files that are right today: 67 of the 210 known shapes.)"""
    from OCP.StepBasic import StepBasic_Product
    from OCP.TCollection import TCollection_HAsciiString
    for i in range(1, model.NbEntities() + 1):
        e = model.Entity(i)
        if not isinstance(e, StepBasic_Product):
            continue
        id_, name = e.Id(), e.Name()
        if name is None or id_ is None or not id_.IsSameString(name) or not re.search(r" \d+$", name.ToCString()):
            return False
        zero = name.SubString(1, name.SearchFromEnd(" "))
        zero.AssignCat(TCollection_HAsciiString("0"))
        e.SetId(zero)
        e.SetName(zero)
        return True
    return False


def _uncounted(m):
    if m.group(1) != m.group(3) or m.group(2) != m.group(4):
        return m.group(0)
    return b"PRODUCT('" + m.group(1) + b"','" + m.group(1) + b"'"


# An assembly's usage occurrence as the XCAF writer writes it: its id is another process-wide count ('146' converted in
# turn, '23' in a process of its own), and an id of more digits can push the entity past the writer's line width, so it
# is wrapped before its closing ");".
_COUNTED_NAUO = re.compile(rb"NEXT_ASSEMBLY_USAGE_OCCURRENCE\('(\d+)'(,[^;]*?)\);")


def _renumbered(data):
    k = [0]

    def one(m):
        k[0] += 1
        rest = re.sub(rb"\r?\n\s*", b"", m.group(2))
        return b"NEXT_ASSEMBLY_USAGE_OCCURRENCE('" + str(k[0]).encode() + b"'" + rest + b");"
    return _COUNTED_NAUO.sub(one, data)


def _patch_header(path, product_name, uncount=False, renumber=False, zero=False):
    """Replace OpenCASCADE's generic header strings with our own. OCC also numbers what it writes by counts kept for the
    whole process, so a file depended on how many STEP files its process wrote before it (a conversion's own read-back
    checks, a split project's earlier parts), its geometry the same: uncount (write_step) takes the count off the one
    product written ('B 6' converted in turn, 'B 3' in a process of its own); renumber (write_step_named) numbers the
    assembly's usage occurrences 1, 2,... in file order, each on one line."""
    with open(path, "rb") as fh:
        data = fh.read()
    head_end = data.find(b"ENDSEC;")
    if head_end < 0:
        return
    head = data[:head_end].decode("latin-1")
    head = head.replace("'Open CASCADE Model'", "'Converted from mesh by Mesh Mix-S2C'")
    head = head.replace("'Open CASCADE Shape Model'", "'" + _step_str(product_name) + "'")
    body = data[head_end:]
    if uncount:
        body = _COUNTED_PRODUCT.sub(_uncounted, body, count=1)
    if zero:
        body = _ZERO_PRODUCT.sub(rb"\1\2", body, count=1)      # (DESIGN_NAME_UNCOUNTED)
    if renumber:
        body = _renumbered(body)
    data = head.encode("latin-1") + body
    with open(path, "wb") as fh:
        fh.write(data)


def _step_str(s):
    s = "".join(ch if 32 <= ord(ch) < 127 else "_" for ch in s)
    return s.replace("'", "''")


SAVED_ONCE = os.environ.get("EFF_SAVED_ONCE", "0") == "1"       # (2026-12-30) speed only: what was read or measured a moment ago isn't asked again (read_again, pipeline.orient_like_mesh)
_READ_BACK = [None]             # (EFF_SAVED_ONCE) the file verify_step read last, as (path, hash of its bytes, unit, shape): for the one other look at the same file (read_again)


def _bytes_of(path):
    import hashlib
    with open(path, "rb") as f:
        return os.path.abspath(path), hashlib.file_digest(f, "blake2b").hexdigest(), _model_unit


def read_again(path):
    """The STEP file at path as read_step gives it: the shape verify_step has read already, where the file still holds the very bytes it read. Given out
    once, then let go. (The save's two checks each read the file: 2.5 s of one part.)"""
    kept, _READ_BACK[0] = _READ_BACK[0], None
    if kept is None or kept[0] != _bytes_of(path):
        return read_step(path)
    return kept[1]


def read_step(path):
    r = STEPControl_Reader()
    with _in_model_unit():
        st = r.ReadFile(path)
        if st != IFSelect_RetDone:
            raise RuntimeError("STEP read failed")
        r.TransferRoots()
        return r.OneShape()


# ----------------------------------------------------------------------------
# Checking a written STEP file
# ----------------------------------------------------------------------------


def _issue(code, level, message):
    return {"code": code, "level": level, "message": message}


SOUND_VOLUME = 0.05  # share of the mesh's volume a solid may differ by, on both figures, before it is called unsound
# (DESIGN_VOLUME_ROOM=1) A curve stands outside the flat triangles of a mesh of it, so a true ball of 112 triangles is 110% of its mesh and
# was refused. The room is the volume the triangles cut off (casesag.cut_off), a quarter more, and never less than the fixed share. On 800
# meshes of 100 made shapes the true solid was over 5% off on 12, and fits on all.
SAVED_VOLUME = 0.05     # share: how far a saved solid's volume may be from its mesh's, whatever the mesh
VOLUME_ROOM = os.environ.get("DESIGN_VOLUME_ROOM") == "1"
ROOM_MORE = 1.25        # times the volume read as cut off: on uneven meshes it reads up to a fifth low


def volume_near(ratio, share, room=None):
    """Whether a solid's volume over its mesh's is near enough to 1: within share, or within room (more, less: shares of the mesh's volume
    that its curves may stand outside and inside the triangles), each on its own side."""
    more, less = room or (0.0, 0.0)
    return -max(share, ROOM_MORE * less) <= ratio - 1.0 <= max(share, ROOM_MORE * more)


def mesh_room(shells, mesh_volume):
    """(more, less) for volume_near, from the closed shells a solid was made of; None where nothing can be read. It only gives room, so a
    reading that fails leaves the check as it was."""
    from mms2c.casesag import cut_off
    if not VOLUME_ROOM or not mesh_volume:
        return None
    try:
        got = [cut_off(s.V, s.F) for s in shells if s.closed]
        return tuple(float(sum(g[k] for g in got)) / abs(mesh_volume) for k in (0, 1)) if got else None
    except Exception as fault:
        faults.caught(fault)
        return None


def _shells(shape):
    out, exp = [], TopExp_Explorer(shape, TopAbs_SHELL)
    while exp.More():
        out.append(exp.Current())
        exp.Next()
    return out


def _tessellated_volume(shape):
    """The volume of a coarse tessellation of the shape's closed shells: a second figure, right
    where the exact integral goes astray on faces whose edges stray."""
    box = Bnd_Box()
    BRepBndLib.Add_s(shape, box)
    size = box.CornerMin().Distance(box.CornerMax())
    if meshguard.mesh(shape, max(size * 1e-3, 1e-4), False, 0.3, True).unmeshed:
        raise meshguard.Stuck("a face couldn't be meshed, so the sum over the triangles would be short")
    p = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, p, True, False, True)
    return float(p.Mass())


def final_word(check, path, open_parts=0):
    """What the report says of the saved file, once every repair has been tried: check with
    "valid" false, "ok" false and an error for the user if the file isn't sound solids (see
    verify_step's "sound"), or if its volume is far from the mesh's on both the exact and a
    tessellated figure. The volume warning goes where it says nothing: its comparison takes
    the whole file against the mesh's closed pieces only (open_parts), which read 16,000,000%
    on a Pi case, and where only the exact integral is far.

    It runs last because verify_step's result decides the repairs, and those must not change."""
    if not check.get("checked") or "sound" not in check:
        return check
    out = dict(check)
    issues = list(check["issues"])
    sound = bool(check["sound"])
    if any(i["code"] == "volume" for i in issues):
        try:
            r = None if open_parts else _tessellated_volume(read_step(path)) / abs(check["mesh_volume"])
        except Exception as fault:
            faults.caught(fault)
            r = None
        if open_parts or (r is not None and volume_near(r, SOUND_VOLUME, check.get("mesh_room"))):
            issues = [i for i in issues if i["code"] != "volume"]
        else:
            sound = False
    solids, opened = check.get("solids", 0), check.get("open_shells", 0)
    turned = INSIDE_OUT and check.get("inside_out", 0)
    sound = sound and not turned
    out["sound"] = sound
    if not sound:
        edges = check.get("open_edges", 0)
        gaps = f" ({edges} open edge{'s' if edges != 1 else ''})" if edges else ""
        if turned:
            word = ("This is not a sound solid: it is inside out" if solids == 1 else f"This is not a sound result: {turned} of its {solids} solids "
                    + ("is" if turned == 1 else "are") + " inside out") + " (its surfaces face inward), and no repair could turn it."
        elif not solids:
            word = "This is not a solid: the file holds only surfaces that don't close up" + gaps + ", with no volume."
        elif opened and check.get("loose_surfaces") == opened and solids >= check.get("expected_solids", 0):
            # (DESIGN_LOOSE_SAVED: every shell that is open is a loose surface the mesh itself holds, saved by name)
            word = None
            issues.append(_issue("not_sound", "error", (
                f"The file holds {opened} open surface{'s' if opened != 1 else ''} beside its solid{'s' if solids != 1 else ''}, "
                "as the mesh does, so it is not counted as a sound solid. " + ("Its solid closes" if solids == 1 else "Its solids close")
                + " up; delete the open surface" + ("s" if opened != 1 else "") + " in your CAD program if you don't need "
                + ("it." if opened == 1 else "them."))))
        elif opened:
            word = (f"This is not a sound solid: {opened} of its {check.get('shells', opened)} shells "
                    + ("doesn't" if opened == 1 else "don't") + " close up" + gaps
                    + f", and only {solids} solid{'s' if solids != 1 else ''} read{'s' if solids == 1 else ''} back, "
                    "so its volume and any Boolean with it can't be trusted.")
        elif check.get("expected_solids", 0) > solids:
            word = f"This is not a sound result: only {solids} of {check['expected_solids']} parts read back as solids."
        else:
            word = "This is not a sound solid: its volume is far from the mesh's, on both ways of measuring it."
        if word is not None:
            issues.append(_issue("not_sound", "error", word + " Check it in your CAD program before using it."))
        out["valid"] = False
        out["ok"] = False
    out["issues"] = issues
    return out


def open_up(shape):
    """The shape with every solid whose shell doesn't close taken apart into open shells, so the
    STEP writer saves OPEN_SHELL for them rather than a CLOSED_SHELL that isn't (the writer
    believes the shape's type and flag, and the reader then quietly drops the solid). The same
    faces; a shape with nothing to take apart comes back as it is."""
    keep, changed = [], False
    B = BRep_Builder()
    exp = TopExp_Explorer(shape, TopAbs_SOLID)
    while exp.More():
        solid = exp.Current()
        if all(BRep_Tool.IsClosed_s(sh) for sh in _shells(solid)):
            keep.append(solid)
        else:
            changed = True
            for sh in _shells(solid):
                new = TopoDS_Shell()
                B.MakeShell(new)
                f = TopExp_Explorer(sh, TopAbs_FACE)
                while f.More():
                    B.Add(new, f.Current())
                    f.Next()
                new.Closed(False)
                keep.append(new)
        exp.Next()
    if not changed:
        return shape
    exp = TopExp_Explorer(shape, TopAbs_SHELL, TopAbs_SOLID)
    while exp.More():
        keep.append(exp.Current())
        exp.Next()
    exp = TopExp_Explorer(shape, TopAbs_FACE, TopAbs_SHELL)
    while exp.More():
        keep.append(exp.Current())
        exp.Next()
    out = TopoDS_Compound()
    B.MakeCompound(out)
    for k in keep:
        B.Add(out, k)
    return out


NAME_FACES = 5      # broken faces named one by one in the message (all of them go into "bad_face_list")
SLIVER_AREA = 1e-4  # mm2: a face this small is a sliver (0.01 x 0.01 mm), whatever else is wrong with it
STRAY_POINTS = 101  # points along an edge at which its curve on a face is checked against the edge


EDGE_REPORT = os.environ.get("DESIGN_EDGE_REPORT", "0") == "1"   # (2026-12-10; off until adopted) see _edges_as_read
EDGE_NAMES = os.environ.get("DESIGN_EXTRUDE_REACH", "0") == "1"   #  every loose edge named, with its faces' numbers
NAME_LOOSE = 200        # edges named at most when EDGE_NAMES (loosest first): every loose edge of any part seen, bounded


def _edges_as_read(shape):
    """(DESIGN_EDGE_REPORT) How far each edge of the file as read back stands from its own faces: a STEP file keeps no
    tolerances, so the reader sets each edge's to cover the gap between its curve and its faces, and that number is the
    gap. Nothing else compared an edge with its faces: test part 25's fillet stopped short of its region with its border
    running on, the reader covered it with 0.146 (7 times the body's tolerance), and the build's fit check, BRepCheck,
    the read-back and the judge all passed it. Returns {"tolerances": every edge's, largest first, "named": the
    NAME_FACES loosest with their faces' kinds and where they are}."""
    from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface

    kinds = {"GeomAbs_Plane": "flat face", "GeomAbs_Cylinder": "cylinder", "GeomAbs_Cone": "cone",
             "GeomAbs_Sphere": "sphere", "GeomAbs_Torus": "torus"}
    edges = {}
    fe = TopExp_Explorer(shape, TopAbs_FACE)
    while fe.More():
        face = TopoDS.Face(fe.Current())
        ee = TopExp_Explorer(face, TopAbs_EDGE)
        while ee.More():
            e = TopoDS.Edge(ee.Current())
            edges.setdefault(hash(e), (e, []))[1].append(face)
            ee.Next()
        fe.Next()
    rows = sorted(((float(BRep_Tool.Tolerance_s(e)), k) for k, (e, _) in edges.items()), reverse=True)
    named = []
    face_no = {}
    if EDGE_NAMES:
        fe = TopExp_Explorer(shape, TopAbs_FACE)
        while fe.More():
            face_no.setdefault(hash(fe.Current()), len(face_no))
            fe.Next()
    for t, k in rows[:NAME_LOOSE if EDGE_NAMES else NAME_FACES]:
        e, faces = edges[k]
        c = BRepAdaptor_Curve(e)
        p = c.Value((c.FirstParameter() + c.LastParameter()) / 2)
        row = {"tolerance": t, "at": [round(p.X(), 6), round(p.Y(), 6), round(p.Z(), 6)],
               "faces": sorted(kinds.get(str(BRepAdaptor_Surface(f).GetType()).split(".")[-1], "freeform face")
                               for f in faces)}
        if EDGE_NAMES:
            # (the faces' numbers in the file's own order, as any reader lists them: which faces, not only what kind)
            row["face_numbers"] = sorted(face_no.get(hash(f), -1) for f in faces)
        named.append(row)
    return {"tolerances": [t for t, _ in rows], "named": named}


def loose_length(shape, limit):
    """The share of the edge length of a file as read back whose stated tolerance is wider than limit (a reader sets each edge's
    tolerance to cover the gap between its curve and its faces; a STEP file keeps none). Each edge is counted once, keyed by its
    forward orientation (a seam or a shared edge appears in two faces' loops); degenerate edges (a sphere's pole) have no length
    and are left out; a length is the arc length along the edge's curve. (The measure called
    "past J... of length", where limit is J = 8 times the file's floor). Returns {"limit", "edges",
    "past", "length", "past_length", "share"} or None when the shape has no edge of length."""
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.GCPnts import GCPnts_AbscissaPoint
    from OCP.TopAbs import TopAbs_FORWARD

    seen = {}
    fe = TopExp_Explorer(shape, TopAbs_FACE)
    while fe.More():
        ee = TopExp_Explorer(fe.Current(), TopAbs_EDGE)
        while ee.More():
            e = TopoDS.Edge(ee.Current())
            seen.setdefault(hash(e.Oriented(TopAbs_FORWARD)), e)
            ee.Next()
        fe.Next()
    tol, length = [], []
    for e in seen.values():
        if BRep_Tool.Degenerated_s(e):
            continue
        tol.append(BRep_Tool.Tolerance_s(e))
        length.append(GCPnts_AbscissaPoint.Length_s(BRepAdaptor_Curve(e)))
    tol, length = np.asarray(tol, float), np.asarray(length, float)
    total = float(length.sum())
    if not total:
        return None
    past = tol > limit
    return {"limit": float(limit), "edges": int(len(tol)), "past": int(past.sum()), "length": total,
            "past_length": float(length[past].sum()), "share": float(length[past].sum() / total)}


def _describe_bad_face(face):
    """What a broken face is, where it is and, as far as can be measured, why: {kind, area, centre, cause}."""
    from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Curve2d, BRepAdaptor_Surface
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.ShapeAnalysis import ShapeAnalysis_Wire
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_WIRE

    S = BRepAdaptor_Surface(face, False)
    kind = {"GeomAbs_Plane": "flat face", "GeomAbs_Cylinder": "cylinder", "GeomAbs_Cone": "cone",
            "GeomAbs_Sphere": "sphere", "GeomAbs_Torus": "torus"}.get(str(S.GetType()).split(".")[-1], "freeform face")
    g = GProp_GProps()
    BRepGProp.SurfaceProperties_s(face, g)
    area = float(g.Mass())
    c = g.CentreOfMass()
    centre = [c.X(), c.Y(), c.Z()]
    if abs(area) < 1e-9:
        # (a face with no area has no centre of mass: the middle of its corners says where it is; tried on the
        # rpi-5 slim-ports case, whose zero-area face was otherwise reported at (0, 0, 0))
        from OCP.TopAbs import TopAbs_VERTEX

        pts, exv = [], TopExp_Explorer(face, TopAbs_VERTEX)
        while exv.More():
            q = BRep_Tool.Pnt_s(TopoDS.Vertex(exv.Current()))
            pts.append((q.X(), q.Y(), q.Z()))
            exv.Next()
        if pts:
            centre = [float(v) for v in np.mean(np.asarray(pts), axis=0)]
    causes = []
    if abs(area) < 1e-9:
        causes.append("it has no area")
    elif abs(area) < SLIVER_AREA:
        causes.append(f"it has almost no area ({abs(area):.2g} mm2: a sliver)")
    if area < 0 and abs(area) >= 1e-9:
        causes.append("it is inside out")
    ex = TopExp_Explorer(face, TopAbs_WIRE)
    while ex.More():
        w = TopoDS.Wire(ex.Current())
        ex.Next()
        if ShapeAnalysis_Wire(w, face, 1e-6).CheckSelfIntersection():
            causes.append("its outline crosses itself")
            break
    worst = 0.0
    ex = TopExp_Explorer(face, TopAbs_EDGE)
    while ex.More():
        e = TopoDS.Edge(ex.Current())
        ex.Next()
        if BRep_Tool.Degenerated_s(e):
            continue
        c3, c2 = BRepAdaptor_Curve(e), BRepAdaptor_Curve2d(e, face)
        a3, b3, a2, b2 = c3.FirstParameter(), c3.LastParameter(), c2.FirstParameter(), c2.LastParameter()
        for k in range(STRAY_POINTS):
            t = k / (STRAY_POINTS - 1)
            q = c2.Value(a2 + t * (b2 - a2))
            d = c3.Value(a3 + t * (b3 - a3)).Distance(S.Value(q.X(), q.Y()))
            worst = max(worst, d - BRep_Tool.Tolerance_s(e))
    if worst > 0:
        causes.append(f"an edge's curve on it strays {worst:.3g} mm off the edge")
    # (which of its sub-shapes fail the face's own check: the only reading of BRepCheck's verdicts OCP gives)
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.TopAbs import TopAbs_VERTEX

    an = BRepCheck_Analyzer(face)
    for typ, words in ((TopAbs_WIRE, "outline"), (TopAbs_EDGE, "edge"), (TopAbs_VERTEX, "corner")):
        n = bad = 0
        ex = TopExp_Explorer(face, typ)
        while ex.More():
            n += 1
            bad += not an.IsValid(ex.Current())
            ex.Next()
        if bad:
            causes.append(f"{bad} of its {n} {words}s fail{'s' if bad == 1 else ''} the check on this face"
                          if n > 1 else f"its {words} fails the check on this face")
    return {"kind": kind, "area": round(abs(area), 6), "centre": [round(v, 3) for v in centre],
            "cause": "; ".join(causes) or "it fails OpenCascade's validity check for a reason not named here"}


def _say_bad_face(d):
    x, y, z = d["centre"]
    return f"a {d['kind']} of {d['area']:.3g} mm2 at ({x}, {y}, {z}), where {d['cause']}"


INSIDE_OUT = os.environ.get("DESIGN_INSIDE_OUT", "0") == "1"    # (2026-12-30) a solid is never saved inside out and called sound (without_flakes, verify_step, final_word)
NO_THICKNESS = 1e-7     # file units: OpenCascade's Precision::Confusion. Faces no further apart than this are one place to it, and what lies between them is no room


def without_flakes(shape):
    """(the shape, how many faces were left out): each solid without those of its closed shells that enclose nothing, faces lying on each other with no
    thickness between them. A mesh that touches itself can leave a paper-thin fin, which a STEP file keeps as a shell of its own beside the body's, as if
    it were a hollow. Where a corner of it stands a hair out of the body, OpenCascade's reader, looking from far away, meets that first and turns the
    whole solid inside out (the torque indicator: 6 faces of 0.7 mm2 in one plane beside 151; 2,344 mm3 in memory, -2,344 in the file; a made box with a
    corner 0.0005 out does the same). A solid of one shell isn't looked at, and a shape without a flake comes back as it is."""
    solids, gone = [], 0
    exp = TopExp_Explorer(shape, TopAbs_SOLID)
    while exp.More():
        solid = exp.Current()
        exp.Next()
        shells = _shells(solid)
        full = [sh for sh in shells if not (BRep_Tool.IsClosed_s(sh) and _encloses_nothing(sh))] if len(shells) > 1 else shells
        if 0 < len(full) < len(shells):
            gone += sum(count(sh, TopAbs_FACE) for sh in shells) - sum(count(sh, TopAbs_FACE) for sh in full)
            B, solid = BRep_Builder(), TopoDS_Solid()
            B.MakeSolid(solid)
            for sh in full:
                B.Add(solid, sh)
        solids.append(solid)
    if not gone:
        return shape, 0
    exp = TopExp_Explorer(shape, TopAbs_SHELL, TopAbs_SOLID)
    while exp.More():
        solids.append(exp.Current())
        exp.Next()
    if len(solids) == 1:
        return solids[0], gone
    B, out = BRep_Builder(), TopoDS_Compound()
    B.MakeCompound(out)
    for x in solids:
        B.Add(out, x)
    return out, gone


def _encloses_nothing(shell):
    """Whether what a closed shell encloses, spread over its own surface, is no thicker than nothing."""
    try:
        return 2.0 * abs(volume(shell)) <= NO_THICKNESS * area(shell)
    except Exception as fault:
        faults.caught(fault)
        return False


def _turned_solids(shape):
    """How many of a read file's solids with more than one shell enclose a negative volume. Those of one shell read back as they were written, and
    were measured before that (pipeline.outward_solids); where there is a second shell the reader decides anew which way the solid faces."""
    n, exp = 0, TopExp_Explorer(shape, TopAbs_SOLID)
    while exp.More():
        n += len(_shells(exp.Current())) > 1 and volume(exp.Current()) < 0
        exp.Next()
    return n


def _without_loose(shape, loose_surfaces):
    """(DESIGN_LOOSE_SAVED) The shape as read back without its named loose open surfaces, or None when they
    can't be told: they are the open shells outside every solid, and there must be exactly as many as were saved."""
    from OCP.TopoDS import TopoDS_Compound
    free, exp = [], TopExp_Explorer(shape, TopAbs_SHELL, TopAbs_SOLID)
    while exp.More():
        free.append(exp.Current())
        exp.Next()
    if sum(not BRep_Tool.IsClosed_s(sh) for sh in free) != loose_surfaces:
        return None
    B, rest = BRep_Builder(), TopoDS_Compound()
    B.MakeCompound(rest)
    exp = TopExp_Explorer(shape, TopAbs_SOLID)
    while exp.More():
        B.Add(rest, exp.Current())
        exp.Next()
    for sh in free:
        if BRep_Tool.IsClosed_s(sh):
            B.Add(rest, sh)
    return rest


def verify_step(path, expected_solids=1, mesh_volume=0.0, open_parts=0, loose_limit=None, loose_surfaces=0, shells=()):
    """Read a STEP file back the way a CAD program would and check it.

    Returns {"checked": True, "ok": bool, "issues": [...], "solids", ...}.
    Every issue has a code, a level ("error" or "warning") and a message
    written for the user. With loose_limit (a length in file units), "loose_length" is
    loose_length(the file as read back, loose_limit): reported, never an issue.
    loose_surfaces: how many named loose open surfaces the file was saved with beside its solids (merged._loose_bodies).
    They are meant to be open: where they can be told in the file (_without_loose), their rims are no gaps and the volume
    is the solids' alone, and "loose_surfaces" says how many were found. "sound" still counts them as open shells.
    shells: the mesh's, for the room its curves need (mesh_room; read only where the volume is past the fixed share)."""
    from OCP.ShapeAnalysis import ShapeAnalysis_FreeBounds

    out = {"checked": True, "ok": True, "issues": []}
    issues = out["issues"]
    _READ_BACK[0] = None
    try:
        was = _bytes_of(path) if SAVED_ONCE else None
        shape = read_step(path)
        if SAVED_ONCE:
            _READ_BACK[0] = (was, shape)
    except Exception as fault:
        faults.caught(fault)
        issues.append(_issue("unreadable", "error",
                             "The saved STEP file couldn't be opened again, so it may be damaged. Convert it again."))
        out["ok"] = False
        return out
    st = shape_stats(shape)
    out.update(solids=st["solids"], faces=st["faces"], shells=st["shells"], expected_solids=expected_solids,
               mesh_volume=mesh_volume)
    # (what a CAD program can use as a solid: BRepCheck passes open shells, so "valid" alone said
    # nothing of them. This doesn't touch "issues": they decide the repairs. See final_word)
    out["open_shells"] = sum(not BRep_Tool.IsClosed_s(sh) for sh in _shells(shape))
    out["sound"] = bool(st["solids"]) and not out["open_shells"] and st["solids"] >= expected_solids
    solids_only = _without_loose(shape, loose_surfaces) if loose_surfaces else None
    if solids_only is not None:
        out["loose_surfaces"] = loose_surfaces
    if st["faces"] == 0:
        issues.append(_issue("empty", "error", "The saved STEP file has no surfaces in it."))
        out["ok"] = False
        return out
    if open_parts:
        issues.append(_issue("open_mesh", "warning",
                             f"The mesh has holes, so {'that part was' if open_parts == 1 else f'{open_parts} parts were'} "
                             "saved as surfaces instead of a solid. The holes were too big to close automatically."))
    if expected_solids and st["solids"] == 0:
        issues.append(_issue("not_solid", "warning",
                             "Saved as surfaces, not as a solid: the surfaces don't close up completely. "
                             "CAD programs can open it, but you may have to stitch it into a solid before editing."))
    elif expected_solids and st["solids"] < expected_solids:
        issues.append(_issue("missing_solids", "warning",
                             f"Only {st['solids']} of {expected_solids} parts came out as solids; the others are open surfaces."))
    bad = 0
    named = []
    exp = TopExp_Explorer(shape, TopAbs_FACE)
    while exp.More():
        if not BRepCheck_Analyzer(exp.Current()).IsValid():
            bad += 1
            try:
                named.append(_describe_bad_face(TopoDS.Face(exp.Current())))
            except Exception as fault:
                faults.caught(fault)
        exp.Next()
    out["bad_faces"] = bad
    out["bad_face_list"] = named
    if EDGE_REPORT:
        try:
            out["edges_as_read"] = _edges_as_read(shape)
        except Exception as fault:
            faults.caught(fault)
    if loose_limit:
        try:
            out["loose_length"] = loose_length(shape, loose_limit)
        except Exception as fault:
            faults.caught(fault)
    out["valid"] = not bad and is_valid(shape)
    if bad:
        which = "; ".join(_say_bad_face(d) for d in named[:NAME_FACES])
        more = f"; and {bad - NAME_FACES} more" if bad > NAME_FACES else ""
        issues.append(_issue("bad_faces", "warning",
                             f"{bad} face{'s have' if bad > 1 else ' has'} small geometry errors"
                             + (f": {which}{more}" if which else "") + ". "
                             "Fusion and most CAD programs repair these automatically when importing."))
    elif not out["valid"]:
        issues.append(_issue("invalid", "warning",
                             "The solid's structure has a problem (for example faces that cross or don't line up). "
                             "Most CAD programs repair this when importing."))
    if expected_solids:
        try:
            fb = ShapeAnalysis_FreeBounds(shape if solids_only is None else solids_only)
            n_open = count(fb.GetClosedWires(), TopAbs_EDGE) + count(fb.GetOpenWires(), TopAbs_EDGE)
        except Exception as fault:
            faults.caught(fault)
            n_open = 0
        out["open_edges"] = n_open
        if n_open and st["solids"]:
            issues.append(_issue("gaps", "warning",
                                 f"There {'are' if n_open > 1 else 'is'} {n_open} open edge{'s' if n_open > 1 else ''} "
                                 "where neighbouring surfaces don't meet (small gaps in the surface)."))
    if st["solids"] and mesh_volume:
        v = volume(shape if solids_only is None else solids_only)
        out["volume"] = v
        if INSIDE_OUT:
            # (of several solids each is asked: a good one's volume hides a turned one's in the sum)
            out["inside_out"] = max(int(v < 0), _turned_solids(shape) if st["solids"] > 1 else 0)
        if v < 0 or out.get("inside_out"):
            issues.append(_issue("inside_out", "warning",
                                 "The solid is inside out (its surfaces face inward). Most CAD programs flip it automatically."))
        else:
            r = v / abs(mesh_volume)
            room = mesh_room(shells, mesh_volume) if VOLUME_ROOM and abs(r - 1.0) > SAVED_VOLUME else None
            if room is not None:
                out["mesh_room"] = room
            if not volume_near(r, SAVED_VOLUME, room):
                issues.append(_issue("volume", "warning",
                                     f"The solid's volume is {r * 100:.0f}% of the mesh's volume, "
                                     "so part of the shape may be missing or distorted. Compare the Mesh and STEP views."))
    out["ok"] = not any(i["level"] == "error" for i in issues)
    return out


# ----------------------------------------------------------------------------
# Preview export (simple binary format read by the macOS app)
# ----------------------------------------------------------------------------
#
#   magic  b"MMMP"            4 bytes
#   version uint32            = 1
#   n_verts uint32, n_tris uint32, n_line_pts uint32
#   positions float32[n_verts*3]
#   normals   float32[n_verts*3]
#   colors    uint8[n_verts*4]
#   indices   uint32[n_tris*3]
#   lines     float32[n_line_pts*3]   (pairs of points = segments)
#
# then, optional (readers that don't know it stop before it):
#   b"KIND"                    4 bytes
#   n_kinds uint32             the kinds are facekind.KINDS, in that order
#   faces   uint32[n_kinds]    how many faces of each kind
#   kinds   uint8[n_verts]     each vertex's face's kind


def _face_color(i):
    # Pleasant, well separated hues (golden-ratio walk), moderate saturation.
    h = (i * 0.61803398875 + 0.13) % 1.0
    s, v = 0.42, 0.86
    k = int(h * 6)
    f = h * 6 - k
    p, q, t = v * (1 - s), v * (1 - f * s), v * (1 - (1 - f) * s)
    r, g, b = [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)][k % 6]
    return int(r * 255), int(g * 255), int(b * 255)


def export_preview(shape, path, diag, max_faces_colored=200000):
    lin = max(diag * 0.0015, 1e-6)
    meshguard.mesh(shape, lin, False, 0.35, True)
    pos, nrm, col, idx = [], [], [], []
    faces, samples, counts = [], [], []
    base = 0
    exp = TopExp_Explorer(shape, TopAbs_FACE)
    fi = 0
    while exp.More():
        face = TopoDS.Face(exp.Current())
        faces.append(face)
        samples.append(None)
        counts.append(0)
        face, tri, loc = _face_triangulation(face, lin)
        if tri is not None:
            n = tri.NbNodes()
            trsf = loc.Transformation()
            if CHECK_LOOPS and loc.IsIdentity():
                P, T = _nodes(tri), _triangles(tri).copy()
            else:
                P = np.empty((n, 3))
                for i in range(1, n + 1):
                    p = tri.Node(i).Transformed(trsf)
                    P[i - 1] = (p.X(), p.Y(), p.Z())
                m = tri.NbTriangles()
                T = np.empty((m, 3), dtype=np.int64)
                for i in range(1, m + 1):
                    a, b, c = tri.Triangle(i).Get()
                    T[i - 1] = (a - 1, b - 1, c - 1)
            if face.Orientation() == TopAbs_REVERSED:
                T = T[:, ::-1]
            N = _surface_normals(face, tri, trsf, n)
            if N is not None and len(T):
                # Along a face's edges OpenCASCADE can leave tiny folded
                # slivers (the edge curve is a hair off the surface, within
                # its tolerance): seen from outside they are back faces and
                # showed as dark specks. They are turned to face the way the
                # surface does; at their size the shape doesn't change.
                g = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
                folded = (g * N[T].sum(1)).sum(1) < 0
                T[folded] = T[folded][:, ::-1]
            if N is None:
                # fall back to normals averaged from the triangles
                N = np.zeros_like(P)
                fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
                for k in range(3):
                    np.add.at(N, T[:, k], fn)
                ln = np.linalg.norm(N, axis=1)
                ln[ln == 0] = 1
                N /= ln[:, None]
            c = _face_color(fi) if fi < max_faces_colored else (200, 200, 200)
            pos.append(P)
            nrm.append(N)
            col.append(np.tile(np.array([*c, 255], dtype=np.uint8), (n, 1)))
            idx.append(T + base)
            base += n
            samples[-1] = (P, N)
            counts[-1] = n
        fi += 1
        exp.Next()
    _TRIS[:] = None, None, None
    lines = _edge_polylines(shape)
    _write_preview(path, pos, nrm, col, idx, lines, _vertex_kinds(faces, samples, counts))


def _vertex_kinds(faces, samples, counts):
    """The kind of surface of every face (facekind.py), as (faces of each kind, each vertex's kind), or None if it
    couldn't be worked out: the preview is then saved without it."""
    from . import facekind

    try:
        surfaces = {}
        seen = {}   # edge -> [(face index, normal there)]
        for i, face in enumerate(faces):
            eexp = TopExp_Explorer(face, TopAbs_EDGE)
            while eexp.More():
                e = TopoDS.Edge(eexp.Current())
                eexp.Next()
                seen.setdefault(hash(e), []).append((i, _face_normal_at(e, face, surfaces)))
        cos_smooth = np.cos(np.radians(facekind.SMOOTH_DEG))
        joins = [[] for _ in faces]
        for sides in seen.values():
            if len(sides) != 2 or sides[0][0] == sides[1][0]:
                continue
            (i, n1), (j, n2) = sides
            smooth = n1 is not None and n2 is not None and float(n1 @ n2) > cos_smooth
            joins[i].append((j, smooth))
            joins[j].append((i, smooth))
        kinds = facekind.kinds(faces, samples, joins)
        per_kind = np.bincount(np.asarray(kinds, dtype=np.int64), minlength=len(facekind.KINDS)).astype(np.uint32)
        per_vertex = np.repeat(np.asarray(kinds, dtype=np.uint8), counts)
        return per_kind, per_vertex
    except Exception as fault:
        faults.caught(fault)
        return None


def _tri_area(tri):
    if tri is None or tri.NbTriangles() == 0:
        return 0.0
    if CHECK_LOOPS:
        P, T = _nodes(tri), _triangles(tri)
        return 0.5 * float(np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1).sum())
    P = np.array([tri.Node(i).Coord() for i in range(1, tri.NbNodes() + 1)])
    T = np.array([tri.Triangle(i).Get() for i in range(1, tri.NbTriangles() + 1)]) - 1
    return 0.5 * float(np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1).sum())


CHECK_LOOPS = os.environ.get("EFF_CHECK_LOOPS", "0") == "1"     # (2026-12-30) speed only: the preview reads each face's triangles once, in one go
_TRIS = [None, None, None]      # (EFF_CHECK_LOOPS) the triangulation asked last, its nodes and its triangles: the preview asks for both twice


def _nodes(tri):
    if _TRIS[0] is not tri:
        _TRIS[:] = tri, np.array([tri.Node(i).Coord() for i in range(1, tri.NbNodes() + 1)]), np.array([tri.Triangle(i).Get() for i in range(1, tri.NbTriangles() + 1)], dtype=np.int64).reshape(-1, 3) - 1
    return _TRIS[1]


def _triangles(tri):
    _nodes(tri)
    return _TRIS[2]


def _face_triangulation(face, lin, share=0.8):
    """The face (or a copy of it), its triangles and their location from the shape's
    meshing. OpenCASCADE can leave a valid face partly or wholly without
    triangles at one fineness and mesh it fully at another (a thin strip on
    a wheel rim showed as a hole in the preview though the STEP was closed),
    so such a face is meshed again on its own, as a copy (meshing it in place
    reuses its edges' points and fails the same way), at other finenesses,
    and the most complete result is kept."""
    loc = TopLoc_Location()
    tri = BRep_Tool.Triangulation_s(face, loc)
    props = GProp_GProps()
    # (at its default precision OpenCASCADE gave a printed mount's thin face
    # 48 mm2 for its 15.5)
    BRepGProp.SurfaceProperties_s(face, props, 1e-6)
    area = abs(props.Mass())
    if not np.isfinite(area) or area <= 0 or _tri_area(tri) >= share * area:
        return face, tri, loc
    best, best_err = (face, tri, loc), abs(_tri_area(tri) / area - 1)
    for k in (1.0, 0.5, 0.25, 2.0, 4.0, 8.0):
        copy = TopoDS.Face(BRepBuilderAPI_Copy(face).Shape())
        meshguard.mesh(copy, lin * k, False, 0.35, True)
        cloc = TopLoc_Location()
        ctri = BRep_Tool.Triangulation_s(copy, cloc)
        got = _tri_area(ctri) / area
        # (a result much bigger than the face has triangles outside it)
        if got <= 1.1 and abs(got - 1) < best_err:
            best, best_err = (copy, ctri, cloc), abs(got - 1)
            if best_err < 0.03:
                break
    return best


def _surface_normals(face, tri, trsf, n):
    """Exact surface normals at the triangulation nodes, so neighbouring
    smooth faces shade as one continuous surface."""
    try:
        from OCP.BRepLib import BRepLib_ToolTriangulatedShape

        if not tri.HasNormals():
            BRepLib_ToolTriangulatedShape.ComputeNormals_s(face, tri)
        if not tri.HasNormals():
            return None
        if CHECK_LOOPS and trsf.Form() == gp_Identity:
            N = np.array([tri.Normal(i).Coord() for i in range(1, n + 1)])
        else:
            N = np.empty((n, 3))
            for i in range(1, n + 1):
                d = tri.Normal(i).Transformed(trsf)
                N[i - 1] = (d.X(), d.Y(), d.Z())
        if face.Orientation() == TopAbs_REVERSED:
            N = -N
        return N
    except Exception as fault:
        faults.caught(fault)
        return None


def _face_normal_at(edge, face, surfaces):
    """Outward normal of a face in the middle of one of its edges
    (``surfaces`` caches one surface evaluator per face)."""
    from OCP.GeomLProp import GeomLProp_SLProps

    try:
        key = hash(face)
        surf = surfaces.get(key)
        if surf is None:
            surf = surfaces[key] = BRep_Tool.Surface_s(face)
        pc = BRep_Tool.CurveOnSurface_s(edge, face, 0.0, 0.0)
        if pc is None:
            return None
        a, b = BRep_Tool.Range_s(edge, face)
        uv = pc.Value(0.5 * (a + b))
        props = GeomLProp_SLProps(surf, uv.X(), uv.Y(), 1, 1e-7)
        if not props.IsNormalDefined():
            return None
        d = props.Normal()
        v = np.array([d.X(), d.Y(), d.Z()])
        return -v if face.Orientation() == TopAbs_REVERSED else v
    except Exception as fault:
        faults.caught(fault)
        return None


def _edge_polylines(shape, max_edges=60000, sharp_deg=20.0):
    """Feature lines for the preview: sharp edges and open boundaries.
    Smooth joins (between merged surface patches, fillet tangents) and
    the seams of round faces are left out, like a CAD program shows a
    solid body."""
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.GCPnts import GCPnts_TangentialDeflection

    cos_sharp = np.cos(np.radians(sharp_deg))
    surfaces = {}
    info = {}  # edge hash -> [edge, [normals...], seam]
    fexp = TopExp_Explorer(shape, TopAbs_FACE)
    while fexp.More():
        face = TopoDS.Face(fexp.Current())
        fexp.Next()
        eexp = TopExp_Explorer(face, TopAbs_EDGE)
        while eexp.More():
            e = TopoDS.Edge(eexp.Current())
            eexp.Next()
            h = hash(e)  # orientation independent in OCP
            rec = info.get(h)
            if rec is None:
                if len(info) >= max_edges:
                    continue
                rec = info[h] = [e, [], False, set()]
            fh = hash(face)
            if fh in rec[3]:
                rec[2] = True  # the same face on both sides: a seam
                continue
            rec[3].add(fh)
            rec[1].append(_face_normal_at(e, face, surfaces))
    segs = []
    for e, normals, seam, _ in info.values():
        try:
            if BRep_Tool.Degenerated_s(e):
                continue
            if seam and len(normals) == 1:
                continue  # seam of a cylinder, sphere, ...
            if len(normals) == 2:
                n1, n2 = normals
                if n1 is not None and n2 is not None and float(n1 @ n2) > cos_sharp:
                    continue  # smooth join
            c = BRepAdaptor_Curve(e)
            d = GCPnts_TangentialDeflection(c, 0.15, 1e-3 * 1.0, 2)
            n = d.NbPoints()
            pts = [d.Value(i) for i in range(1, n + 1)]
            for a, b in zip(pts[:-1], pts[1:]):
                segs.append((a.X(), a.Y(), a.Z(), b.X(), b.Y(), b.Z()))
        except Exception as fault:
            faults.caught(fault)
            continue
    if not segs:
        return np.zeros((0, 3), dtype=np.float32)
    return np.asarray(segs, dtype=np.float32).reshape(-1, 3)


def _write_preview(path, pos, nrm, col, idx, lines, kinds=None):
    P = np.vstack(pos).astype(np.float32) if pos else np.zeros((0, 3), np.float32)
    N = np.vstack(nrm).astype(np.float32) if nrm else np.zeros((0, 3), np.float32)
    C = np.vstack(col).astype(np.uint8) if col else np.zeros((0, 4), np.uint8)
    I = np.vstack(idx).astype(np.uint32) if idx else np.zeros((0, 3), np.uint32)
    L = np.asarray(lines, dtype=np.float32).reshape(-1, 3)
    with open(path, "wb") as fh:
        fh.write(b"MMMP")
        fh.write(struct.pack("<IIII", 1, len(P), len(I), len(L)))
        fh.write(P.tobytes())
        fh.write(N.tobytes())
        fh.write(C.tobytes())
        fh.write(I.tobytes())
        fh.write(L.tobytes())
        if kinds is not None and len(kinds[1]) == len(P):
            fh.write(b"KIND")
            fh.write(struct.pack("<I", len(kinds[0])))
            fh.write(np.asarray(kinds[0], dtype=np.uint32).tobytes())
            fh.write(np.asarray(kinds[1], dtype=np.uint8).tobytes())


def export_mesh_preview(V, F, path, color=(150, 160, 175), edges=None):
    """Preview of a raw triangle mesh (input view)."""
    V = np.asarray(V, dtype=np.float64)
    F = np.asarray(F, dtype=np.int64)
    P = V[F].reshape(-1, 3)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    ln = np.linalg.norm(fn, axis=1)
    ln[ln == 0] = 1
    fn /= ln[:, None]
    N = np.repeat(fn, 3, axis=0)
    C = np.tile(np.array([*color, 255], dtype=np.uint8), (len(P), 1))
    I = np.arange(len(P), dtype=np.int64).reshape(-1, 3)
    L = np.zeros((0, 3)) if edges is None else edges
    _write_preview(path, [P], [N], [C], [I], L)
