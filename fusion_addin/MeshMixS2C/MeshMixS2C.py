# SPDX-License-Identifier: MIT -- Copyright (c) 2026 Duvdivan and Tuna-The-First. The Fusion add-in is MIT-licensed (LICENSE in this folder); the Mesh Mix-S2C app and engine it starts are AGPL-3.0.
"""Mesh Mix-S2C for Autodesk Fusion: turn mesh bodies (or STL / 3MF / OBJ / PLY files) into solid bodies
with true curved surfaces.

The add-in is a front end to the conversion engine the Mesh Mix-S2C app installs (s2c_engine.py, the
same file as the FreeCAD add-on's): it writes each selected mesh body to an STL file, runs the engine
on it as a separate program, shows the engine's stages in a progress dialog with a Stop button, and
imports the STEP file it saves into the design. So Fusion gives the same result as the app, and
nothing is installed into Fusion or its Python. (The engine needs its own OpenCascade and packages
Fusion's Python doesn't have: it can't run inside Fusion.)

The command only collects the options. The work is done after it ends, from a custom event: a
conversion takes minutes, and importing a file is a command of Fusion's own, which can't run inside
ours. Fusion's window is kept alive meanwhile (adsk.doEvents), with the progress dialog in front.

A mesh body's triangles are written in the design's own coordinates, in millimetres (Fusion keeps
lengths in centimetres), and the STEP is imported into the root component, so the solid lies where
the mesh does.
"""
import json
import os
import queue
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
import traceback

import adsk.core
import adsk.fusion

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import s2c_engine as engine  # noqa: E402

COMMAND = "MeshMixS2C_Convert"
EVENT = "MeshMixS2C_Run"
TITLE = "Mesh to Curved Solid (Mesh Mix-S2C)"
DIALOG_WIDTH = 420        # px: wide enough for the title, the labels and "2 selected" on macOS
DIALOG_HEIGHT = 480       # px: the inputs without a scroll bar
PANELS = ("InsertPanel", "SolidScriptsAddinsPanel")   # where the button goes: Insert, and Utilities > Add-Ins
# ... and beside Fusion's own mesh-to-solid command on the Mesh tab, wherever that panel is: a control whose id holds both
# words (found at start, not by a panel id written here: Autodesk renames panels between releases)
BESIDE = ("mesh", "convert")
MESH_FILES = "*.stl;*.3mf;*.obj;*.ply;*.off"
CM_TO_MM = 10.0
POLL_S = 0.05                 # seconds between looks at the engine's output while Fusion's window is kept alive
STDERR_KEEP = 32_000          # bytes of the engine's error output kept, for the report when it crashes
STDERR_SHOWN = 12             # lines of it shown then
IMPORT_TRIES = 3              # times the STEP import is tried when Fusion refuses it and nothing came in
IMPORT_WAIT_S = 1.0           # seconds between those tries
TRIAL = os.path.join(HERE, "trial.json")   # a test's job list (see trial()); absent in normal use

handlers = []                 # kept so Python doesn't collect them
state = {"job": None, "busy": False, "event": None, "placed": []}


def _settings_file():
    base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), "Library", "Application Support")
    return os.path.join(base, "MeshMixS2C-Fusion", "settings.json")


def load_settings():
    s = {"preset": "auto", "repair": "auto", "by_hand": False, "quality": 70, "hide": True, "engine": ""}
    try:
        with open(_settings_file(), encoding="utf-8") as f:
            s.update({k: v for k, v in json.load(f).items() if k in s})
    except (OSError, ValueError):
        pass
    return s


def save_settings(s):
    try:
        os.makedirs(os.path.dirname(_settings_file()), exist_ok=True)
        with open(_settings_file(), "w", encoding="utf-8") as f:
            json.dump(s, f, indent=1)
    except OSError:
        pass


def say(text):
    """A line in Fusion's Text Commands window (View > Show Text Commands), where the whole log goes."""
    try:
        palette = adsk.core.Application.get().userInterface.palettes.itemById("TextCommands")
        if palette:
            palette.writeText(text)
    except Exception:
        pass


def mesh_triangles(body):
    """(coordinates in mm as a flat list, triangles as a flat list of corner numbers) of a mesh body. Quads are
    cut in two; faces with more corners can't be written and are counted."""
    last = None
    for name in ("mesh", "displayMesh"):
        try:
            m = getattr(body, name)
        except Exception as e:
            last = e
            continue
        if m is None:
            continue
        coords = [c * CM_TO_MM for c in m.nodeCoordinatesAsDouble]
        if hasattr(m, "triangleNodeIndices"):
            tris = list(m.triangleNodeIndices)
            quads = list(m.quadNodeIndices) if m.quadCount else []
            for i in range(0, len(quads), 4):
                a, b, c, d = quads[i:i + 4]
                tris += [a, b, c, a, c, d]
            other = m.polygonCount
        else:
            tris, other = list(m.nodeIndices), 0
        if tris:
            return coords, tris, other
    raise RuntimeError(f"the mesh body {body.name} has no triangles to read" + (f" ({last})" if last else ""))


def _box(coords):
    return [min(coords[k::3]) for k in range(3)] + [max(coords[k::3]) for k in range(3)]


def _apply(matrix, coords):
    """coords (mm, flat list) moved by a Fusion Matrix3D (its translation in cm)."""
    a = list(matrix.asArray())
    out = []
    for i in range(0, len(coords), 3):
        x, y, z = coords[i], coords[i + 1], coords[i + 2]
        out += [a[0] * x + a[1] * y + a[2] * z + a[3] * CM_TO_MM,
                a[4] * x + a[5] * y + a[6] * z + a[7] * CM_TO_MM,
                a[8] * x + a[9] * y + a[10] * z + a[11] * CM_TO_MM]
    return out


def world_coords(body, coords, log=lambda text: None):
    """A mesh body's corners in the design's own coordinates, where the solid is imported (the root component). A body in a
    moved component gives its triangles in that component's own coordinates (the 12-03 trial: a mesh in a component moved
    by (50, 20, 10) mm came out as a solid at the unmoved place). The body's bounding box, which Fusion gives in the
    design's coordinates, decides: the corners as read, or moved by the occurrence's transform, or by each occurrence's
    up the chain, whichever lands on it; if none does, the corners are used as read and the log says so."""
    try:
        box = body.boundingBox
        want = [box.minPoint.x, box.minPoint.y, box.minPoint.z, box.maxPoint.x, box.maxPoint.y, box.maxPoint.z]
        want = [v * CM_TO_MM for v in want]
    except Exception:
        return coords
    reach = max(0.05, 1e-4 * max(want[3] - want[0], want[4] - want[1], want[5] - want[2]))

    def fits(c):
        return all(abs(u - v) <= reach for u, v in zip(_box(c), want))

    if fits(coords):
        return coords
    occ = getattr(body, "assemblyContext", None)
    tries = []
    if occ is not None:
        try:
            tries.append(("its occurrence's transform", _apply(occ.transform2, coords)))
        except Exception:
            pass
        try:
            c, o = coords, occ
            while o is not None:
                c = _apply(o.transform2, c)
                o = getattr(o, "assemblyContext", None)
            tries.append(("each occurrence's transform up to the root", c))
        except Exception:
            pass
    for how, c in tries:
        if fits(c):
            log(f"  ({body.name} lies in a moved component: its corners were moved by {how})")
            return c
    log(f"  Warning: {body.name}'s corners don't land on its bounding box in the design (off by up to "
        f"{max(abs(u - v) for u, v in zip(_box(coords), want)):.3g} mm); the solid may not lie where the mesh does")
    return coords


def size_text(coords):
    """"150 x 150 x 10 mm" for a mesh's coordinates (a flat list, in mm). A mesh inserted with the wrong unit shows up
    here: the owner's 150 mm plate stood in his design at 1,500 mm, and the solid came out that size too."""
    if not coords:
        return ""
    spans = [max(coords[k::3]) - min(coords[k::3]) for k in range(3)]
    return " x ".join(f"{v:,.4g}" for v in spans) + " mm"


def body_size_text(body):
    """The size of a mesh body from its bounding box, for the dialog ("" if Fusion doesn't give one)."""
    try:
        box = body.boundingBox
        lo, hi = box.minPoint, box.maxPoint
        spans = [(hi.x - lo.x) * CM_TO_MM, (hi.y - lo.y) * CM_TO_MM, (hi.z - lo.z) * CM_TO_MM]
        return " x ".join(f"{v:,.4g}" for v in spans) + " mm"
    except Exception:
        return ""


def write_stl(path, coords, tris):
    """A binary STL file. The normals are left zero: readers work them out from the corners."""
    n = len(tris) // 3
    out = bytearray(b"Mesh Mix-S2C from Autodesk Fusion".ljust(80, b" "))
    out += struct.pack("<I", n)
    zero = struct.pack("<3f", 0.0, 0.0, 0.0)
    for t in range(n):
        out += zero
        for k in tris[3 * t:3 * t + 3]:
            out += struct.pack("<3f", coords[3 * k], coords[3 * k + 1], coords[3 * k + 2])
        out += b"\0\0"
    with open(path, "wb") as f:
        f.write(out)
    return n


def _safe(text):
    keep = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in text).strip("_")
    return keep[:40] or "mesh"


class Run:
    """One engine process, read without blocking Fusion's main thread."""

    def __init__(self, command, args, temp):
        self.lines = queue.Queue()
        self.errors = bytearray()
        self.proc = subprocess.Popen(list(command) + args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, env=engine.clean_env(temp), cwd=temp,
                                     creationflags=engine.NO_WINDOW)
        self.readers = [threading.Thread(target=self._out, daemon=True), threading.Thread(target=self._err, daemon=True)]
        for t in self.readers:
            t.start()

    def _out(self):
        for raw in iter(self.proc.stdout.readline, b""):
            self.lines.put(raw)
        self.proc.stdout.close()

    def _err(self):
        for chunk in iter(lambda: self.proc.stderr.read(4096), b""):
            self.errors += chunk
            if len(self.errors) > 2 * STDERR_KEEP:
                del self.errors[:-STDERR_KEEP]
        self.proc.stderr.close()

    def done(self):
        return self.proc.poll() is not None and not any(t.is_alive() for t in self.readers) and self.lines.empty()

    def kill(self):
        if self.proc.poll() is None:
            try:
                self.proc.kill()      # the engine's worker processes end with it (engine/mmm_engine.py)
            except OSError:
                pass


class Progress:
    """Fusion's progress dialog, used so that a call it refuses can't end a conversion: on the first try by hand
    Fusion answered "failed to find product" to a progress update (most likely the active document changing under
    it, as another add-in was opening and closing documents then). A refused call is noted once in the log, and
    the dialog is put up again."""

    RESHOW_S = 2.0            # seconds between tries to put a lost dialog back up

    def __init__(self, ui, log, where=lambda: ""):
        self.ui, self.log, self.where = ui, log, where
        self.dialog = None
        self.value, self.text = 0, "Starting"
        self.noted = False
        self.tried = 0.0
        self.show()

    def show(self):
        self.tried = time.time()
        try:
            d = self.ui.createProgressDialog()
            d.cancelButtonText = "Stop"
            d.isBackgroundTranslucent = False
            d.isCancelButtonShown = True
            d.show(TITLE, self.text, 0, 1000, 0)
            d.progressValue = self.value
            self.dialog = d
        except Exception as e:
            self.lost(e)

    def lost(self, e):
        if not self.noted:
            self.noted = True
            self.log(f"  (Fusion refused a call to the progress dialog: {str(e)[:120]}. The conversion goes on.{self.where()})")
        try:
            if self.dialog is not None:
                self.dialog.hide()
        except Exception:
            pass
        self.dialog = None

    def update(self, value=None, text=None):
        if value is not None:
            self.value = value
        if text is not None:
            self.text = text
        if self.dialog is None:
            if time.time() - self.tried > self.RESHOW_S:
                self.show()
            return
        try:
            if value is not None:
                self.dialog.progressValue = value
            if text is not None:
                self.dialog.message = text
        except Exception as e:
            self.lost(e)

    def cancelled(self):
        if self.dialog is None:
            return False
        try:
            return bool(self.dialog.wasCancelled)
        except Exception as e:
            self.lost(e)
            return False

    def hide(self):
        try:
            if self.dialog is not None:
                self.dialog.hide()
        except Exception:
            pass
        self.dialog = None


def convert_one(app, command, mesh, step, label, opts, progress, done, total, temp, log):
    """Run the engine on one mesh file. Returns (result event or None, stopped)."""
    quality = opts["quality"] / 100.0 if opts["by_hand"] else None
    run = Run(command, engine.convert_args(mesh, step, opts["preset"], opts["repair"], quality), temp)
    events = engine.Events()
    head = f"{label} ({done + 1} of {total})" if total > 1 else label
    try:
        return _follow(run, events, step, head, progress, done, total, log)
    except BaseException:
        run.kill()            # whatever goes wrong here, the engine must not be left running
        raise


def _follow(run, events, step, head, progress, done, total, log):
    """Read the engine's events until it ends or is stopped, keeping Fusion's window alive."""
    result, said_error, stopped = None, False, False
    stage, last = "Starting", ""
    began = time.time()
    while True:
        finished = run.done()
        data = b""
        while True:
            try:
                data += run.lines.get_nowait()
            except queue.Empty:
                break
        for ev in events.feed(data, last=finished):
            kind = ev["event"]
            if kind in ("stage", "progress"):
                if ev.get("stage") and ev["stage"] != stage:
                    stage = ev["stage"]
                    if kind == "stage":
                        log(stage)
                if ev.get("progress") is not None:
                    p = min(1.0, max(0.0, float(ev["progress"])))
                    progress.update(value=int(1000 * (done + p) / max(1, total)))
            elif kind == "log":
                last = str(ev.get("message", ""))
                log("    " + last)
            elif kind == "warning":
                log("  Warning: " + str(ev.get("message", "")))
            elif kind == "error":
                said_error = True
                log(engine.error_text(ev))
            elif kind == "result":
                result = ev
        if finished:
            break
        s = int(time.time() - began)
        progress.update(text=f"{head}\n{stage}\n{last[:90]}\n{s // 60}:{s % 60:02d}")
        if progress.cancelled() or state.pop("stop_now", False):   # (stop_now: a test asking for Stop)
            stopped = True
            log("Stopping …")
            run.kill()
            run.proc.wait()
            for t in run.readers:
                t.join(5)
            break
        adsk.doEvents()
        time.sleep(POLL_S)
    if stopped:
        return None, True
    if result is None or not os.path.isfile(step):
        if not said_error:
            code = run.proc.returncode
            log(f"The conversion ended without a result (exit code {code}).")
            tail = bytes(run.errors).decode("utf-8", "replace").strip().splitlines()[-STDERR_SHOWN:]
            for line in tail:
                log("    " + line)
        return None, False
    return result, False


def _new_occurrences(root, before):
    """The occurrences added to root since it held before of them. Fusion appends an import's occurrence at the end.
    (By count: the 12-02 trial's file import came in as "base 3", 169 faces, after Fusion had refused all three tries,
    and the add-in, comparing entityToken strings, which Fusion doesn't promise to keep the same from one read to the
    next, found nothing new and reported a failure.)"""
    try:
        occ = root.occurrences
        return [occ.item(i) for i in range(before, occ.count)]
    except Exception:
        return []


def _documents(app, design):
    """The names of the document in front and of the design's own, for the log when Fusion refuses a call."""
    def name(get):
        try:
            return get().name
        except Exception as e:
            return f"? ({str(e)[:40]})"
    def kind():
        try:
            return app.activeProduct.productType
        except Exception as e:
            return f"? ({str(e)[:40]})"
    return (f"in front: {name(lambda: app.activeDocument)}; the design's: {name(lambda: design.parentDocument)};"
            f" product in front: {kind()}")


def import_step(app, design, step, name, log):
    """Bring the STEP file into the design's root component, and name what came in. Returns how many bodies.

    Fusion can answer "failed to find product" to the import (seen on both trials of 2026-12-02 after a conversion
    of most of a minute), and once did so although the solid had come in. So what counts is whether something new
    is in the design: the import is tried up to IMPORT_TRIES times, each after bringing the design's own document
    to the front, and an error is passed on only if nothing came in."""
    im = app.importManager
    root = design.rootComponent
    if _part_document(design):
        # (a Part document holds one component, and the STEP import adds one: Fusion refused it three times on
        # Tuna's Mac, 2026-12-14, "Part Design documents can only contain one component". Bodies don't need one)
        return import_as_bodies(design, step, name, log)
    before = root.occurrences.count
    new, last = [], None
    for attempt in range(IMPORT_TRIES):
        try:
            document = design.parentDocument
            if app.activeDocument != document:
                document.activate()           # (an import goes into the document in front)
        except Exception:
            pass
        adsk.doEvents()
        try:
            options = im.createSTEPImportOptions(step)
            try:
                im.importToTarget2(options, root)
            except AttributeError:
                im.importToTarget(options, root)
        except Exception as e:
            last = e
            log(f"  (Fusion refused the import, try {attempt + 1}: {str(e)[:120]}; {_documents(app, design)})")
        adsk.doEvents()
        new = _new_occurrences(root, before)
        if new:
            break
        time.sleep(IMPORT_WAIT_S)
    if not new:
        # (the import as a component is refused or brings nothing in: the same solid as bodies of the root component)
        log("  (bringing the solid in as bodies of the design's own component instead)")
        try:
            return import_as_bodies(design, step, name, log)
        except Exception as e:
            raise last if last is not None else e
    bodies = 0
    for o in new:
        try:
            o.component.name = name
        except Exception:
            pass
        bodies += bodies_in(o)
    return bodies


def _part_document(design):
    """Whether the design is a Part document, which may hold only one component (newer Fusion: Part, Assembly and
    Hybrid documents; older Fusion has no such property, and every design takes components)."""
    try:
        intent = design.designIntent
        return intent == adsk.fusion.DesignIntentTypes.PartDesignIntentType
    except Exception:
        return False


def import_as_bodies(design, step, name, log):
    """Bring the STEP file's solids in as bodies of the root component, with no component of their own: the way a Part
    document allows. In a design with a history they go in as one base feature. Returns how many bodies."""
    root = design.rootComponent
    solids = _solids_from_step(design, step, log)
    if not solids:
        raise RuntimeError("the STEP file held no solid Fusion could read")
    parametric = design.designType == adsk.fusion.DesignTypes.ParametricDesignType
    base = None
    if parametric:
        base = root.features.baseFeatures.add()
        base.startEdit()
    added = 0
    try:
        for k, solid in enumerate(solids):
            body = root.bRepBodies.add(solid, base) if base is not None else root.bRepBodies.add(solid)
            if body is not None:
                try:
                    body.name = name if len(solids) == 1 else f"{name} {k + 1}"
                except Exception:
                    pass
                added += 1
    finally:
        if base is not None:
            base.finishEdit()
            try:
                base.name = name
            except Exception:
                pass
    return added


def _solids_from_step(design, step, log):
    """Loose copies of the STEP file's solids (TemporaryBRepManager bodies), in the file's own coordinates.

    TemporaryBRepManager.createFromFile reads only Fusion's own and ACIS files (SMT, SMB, SAT): given the STEP it
    answered "3 : invalid argument filename" on Tuna's Mac, 2026-12-14. So the STEP is imported into a document of
    its own, which may hold components, its solids are copied out (each placed by its occurrence), and that
    document is closed unsaved. The design's own document is brought back to the front after."""
    app = adsk.core.Application.get()
    manager = adsk.fusion.TemporaryBRepManager.get()
    log("  (reading the STEP file in a document of its own, to copy its solids into this one)")
    opened = app.importManager.importToNewDocument(app.importManager.createSTEPImportOptions(step))
    document = opened if isinstance(opened, adsk.core.Document) else app.activeDocument
    solids = []
    try:
        if document is None or document == design.parentDocument:
            raise RuntimeError("Fusion didn't open the STEP file in a document of its own")
        product = document.products.itemByProductType("DesignProductType")
        root = adsk.fusion.Design.cast(product).rootComponent
        for k in range(root.bRepBodies.count):
            solids.append(manager.copy(root.bRepBodies.item(k)))
        for k in range(root.allOccurrences.count):
            occurrence = root.allOccurrences.item(k)   # (in the root's context: its transform places it there)
            bodies = occurrence.component.bRepBodies
            for j in range(bodies.count):
                solid = manager.copy(bodies.item(j))
                try:
                    place = occurrence.transform2
                except AttributeError:
                    place = occurrence.transform
                manager.transform(solid, place)
                solids.append(solid)
    finally:
        if document is not None and document != design.parentDocument:
            try:
                document.close(False)
            except Exception as e:
                log(f"  (Fusion didn't close the document it read the STEP file into: {str(e)[:80]})")
        try:
            design.parentDocument.activate()
        except Exception:
            pass
        adsk.doEvents()
    return solids


def bodies_in(occurrence):
    """The solid bodies an imported occurrence holds. A file of several solids comes in as a component holding one component
    per solid: the 12-03 trial's obj_3_top, 7 solids, was reported as "0 bodies"."""
    try:
        c = occurrence.component
        return c.bRepBodies.count + sum(c.allOccurrences.item(k).component.bRepBodies.count for k in range(c.allOccurrences.count))
    except Exception:
        return 0


def work(app, job):
    """Convert everything in the job and import the results. job: {"bodies": [mesh bodies], "files": [paths],
    "options": settings}. Returns the lines of the report."""
    ui = app.userInterface
    opts = job["options"]
    lines = []

    def log(text):
        lines.append(text)
        say(text)

    design = adsk.fusion.Design.cast(app.activeProduct)
    if design is None:
        return ["Open a design first: the solid is put into the active design."], False
    command, where = engine.find_engine(opts["engine"])
    if command is None:
        return [where], False
    version, problem = engine.engine_version(command)
    if version is None:
        return [f"The engine at {where} couldn't be started: {problem}"], False
    old = engine.too_old(version)
    if old:
        return [old], False
    log(f"Using the {engine.APP_NAME} {version} engine ({where}).")

    tmp = tempfile.mkdtemp(prefix="meshmix_s2c_")
    temp = os.path.join(tmp, "temp")
    os.makedirs(temp)
    todo = []                                   # (label, mesh file, STEP file, mesh body or None)
    try:
        for i, body in enumerate(job["bodies"]):
            coords, tris, other = mesh_triangles(body)
            coords = world_coords(body, coords, log)
            path = os.path.join(tmp, f"{_safe(body.name)}_{i + 1}.stl")
            n = write_stl(path, coords, tris)
            log(f"{body.name}: {n:,} triangles, {size_text(coords)}"
                + (f" ({other} faces with more than four corners left out)" if other else ""))
            todo.append((body.name, path, os.path.join(tmp, f"{_safe(body.name)}_{i + 1}.step"), body))
        for i, f in enumerate(job["files"]):
            label = os.path.splitext(os.path.basename(f))[0]
            todo.append((label, f, os.path.join(tmp, f"{_safe(label)}_f{i + 1}.step"), None))
        if not todo:
            return ["Nothing to convert."], False

        progress = Progress(ui, log, lambda: " " + _documents(app, design))
        added, good_all, stopped = [], True, False
        try:
            for k, (label, mesh, step, body) in enumerate(todo):
                log("")
                log(label)
                result, stopped = convert_one(app, command, mesh, step, label, opts, progress, k, len(todo), temp, log)
                if stopped:
                    log("Stopped.")
                    break
                if result is None:
                    good_all = False
                    log(f"Not converted: {label}.")
                    continue
                good, summary = engine.summary(result)
                good_all = good_all and good
                for line in summary:
                    log(line)
                progress.update(text=f"{label}\nBringing the solid into the design")
                adsk.doEvents()
                try:
                    bodies = import_step(app, design, step, f"{label} solid", log)
                except Exception as e:
                    good_all = False
                    keep = os.path.join(tempfile.gettempdir(), f"{_safe(label)}_meshmix_s2c.step")
                    shutil.copyfile(step, keep)
                    log(f"Fusion couldn't bring the solid in ({str(e)[:160]}). The STEP file is kept at {keep}")
                    continue
                log(f"Added {label} solid ({bodies} {'body' if bodies == 1 else 'bodies'}).")
                added.append(label)
                if body is not None and opts["hide"]:
                    try:
                        body.isLightBulbOn = False
                    except Exception:
                        pass
        finally:
            progress.hide()
        job["added"] = added
        job["stopped"] = stopped
        return lines, good_all and bool(added) and not stopped
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def report(lines):
    """What the user is told at the end: the lines that matter, not the engine's whole log (that is in the Text
    Commands window)."""
    keep = [s for s in lines if s and not s.startswith("    ")]
    stages = {"Reading the mesh", "Handing the features", "Segmenting", "Recognising", "Comparing", "Checking", "Writing"}
    keep = [s for s in keep if not any(s.startswith(x) for x in stages)]
    return "\n".join(keep[-18:])


class RunHandler(adsk.core.CustomEventHandler):
    def notify(self, args):
        app = adsk.core.Application.get()
        job, state["job"] = state["job"], None
        if job is None or state["busy"]:
            return
        state["busy"] = True
        try:
            lines, good = work(app, job)
            job["lines"], job["good"] = lines, good
            if job.get("quiet"):
                return
            text = report(lines) + "\n\nThe whole log is in the Text Commands window (View > Show Text Commands)."
            app.userInterface.messageBox(text, TITLE)
        except Exception:
            job["lines"], job["good"] = [traceback.format_exc()], False
            if not job.get("quiet"):
                app.userInterface.messageBox("The add-in failed:\n" + traceback.format_exc(), TITLE)
        finally:
            state["busy"] = False
            if job.get("after"):
                try:
                    job["after"](job)
                except Exception:
                    pass


class ExecuteHandler(adsk.core.CommandEventHandler):
    def notify(self, args):
        app = adsk.core.Application.get()
        ui = app.userInterface
        try:
            inputs = args.command.commandInputs
            sel = inputs.itemById("meshes")
            from_files = inputs.itemById("files").value
            bodies = [] if from_files else [sel.selection(i).entity for i in range(sel.selectionCount)]
            opts = {"preset": engine.PRESETS[inputs.itemById("preset").selectedItem.index][0],
                    "repair": engine.REPAIRS[inputs.itemById("repair").selectedItem.index][0],
                    "by_hand": inputs.itemById("by_hand").value,
                    "quality": int(inputs.itemById("quality").valueOne),
                    "hide": inputs.itemById("hide").value,
                    "engine": _engine_input(inputs).value.strip()}
            save_settings(opts)
            files = []
            if from_files:
                dialog = ui.createFileDialog()
                dialog.title = "Meshes to convert"
                dialog.filter = f"Meshes ({MESH_FILES});;All files (*.*)"
                dialog.isMultiSelectEnabled = True
                if dialog.showOpen() != adsk.core.DialogResults.DialogOK:
                    return
                files = list(dialog.filenames)
            if state["busy"]:
                ui.messageBox("A conversion is still running.", TITLE)
                return
            state["job"] = {"bodies": bodies, "files": files, "options": opts}
            app.fireCustomEvent(EVENT)
        except Exception:
            ui.messageBox("The add-in failed:\n" + traceback.format_exc(), TITLE)


class ChangedHandler(adsk.core.InputChangedEventHandler):
    def notify(self, args):
        try:
            if args.input.id == "by_hand":
                args.inputs.itemById("quality").isEnabled = args.input.value
            if args.input.id == "files":
                _selection_rule(args.inputs.itemById("meshes"), args.input.value)
            if args.input.id in ("files", "meshes"):
                _show_sizes(args.inputs)
        except Exception:
            pass


def _show_sizes(inputs):
    """Say in the dialog how big the picked mesh bodies are, so a mesh inserted in the wrong unit is seen before it is
    converted at ten times its size."""
    try:
        box = inputs.itemById("size")
        sel = inputs.itemById("meshes")
        if box is None or sel is None:
            return
        lines = []
        if sel.isVisible:
            for i in range(min(sel.selectionCount, 4)):
                body = sel.selection(i).entity
                size = body_size_text(body)
                if size:
                    lines.append(f"{body.name}: {size}")
            if sel.selectionCount > 4:
                lines.append(f"and {sel.selectionCount - 4} more")
        box.text = "\n".join(lines)
        try:
            box.numRows = max(1, len(lines))     # (a fixed two rows showed one body cut off behind a scroll bar)
        except Exception:
            pass
        box.isVisible = bool(lines)
    except Exception:
        pass


def _engine_input(inputs):
    """The engine field, inside its "Engine location" group (or at the top, in a dialog made before the group)."""
    found = inputs.itemById("engine")
    if found is None:
        group = adsk.core.GroupCommandInput.cast(inputs.itemById("more"))
        if group:
            found = group.children.itemById("engine")
    return found


def _selection_rule(sel, from_files):
    """Mesh bodies must be picked unless mesh files are asked for."""
    sel.isVisible = not from_files
    sel.setSelectionLimits(0 if from_files else 1, 0)


def design_meshes(design):
    """The mesh bodies a user can see in the design: the root component's own, then each occurrence's."""
    found = []
    try:
        root = design.rootComponent
        found += [b for b in root.meshBodies if getattr(b, "isVisible", True)]
        for occ in root.allOccurrences:
            found += [b.createForAssemblyContext(occ) for b in occ.component.meshBodies if getattr(b, "isVisible", True)]
    except Exception:
        pass
    return found


class ActivateHandler(adsk.core.CommandEventHandler):
    """When the command opens with nothing picked and the design holds one mesh body, that body is picked: a user
    who has just inserted a mesh means that one."""

    def notify(self, args):
        try:
            sel = args.command.commandInputs.itemById("meshes")
            if sel.selectionCount or not sel.isVisible:
                return
            design = adsk.fusion.Design.cast(adsk.core.Application.get().activeProduct)
            meshes = design_meshes(design) if design else []
            if len(meshes) == 1:
                sel.addSelection(meshes[0])
            _show_sizes(args.command.commandInputs)
        except Exception:
            pass


class CreatedHandler(adsk.core.CommandCreatedEventHandler):
    def notify(self, args):
        try:
            cmd = args.command
            cmd.okButtonText = "Convert"
            try:
                # (Fusion's default width cut the title, the labels and "2 selected" short on macOS: Tuna, 2026-12-14)
                cmd.setDialogMinimumSize(DIALOG_WIDTH, DIALOG_HEIGHT)
                cmd.setDialogInitialSize(DIALOG_WIDTH, DIALOG_HEIGHT)
            except Exception:
                pass                      # (an older Fusion without these: the default size)
            s = load_settings()
            inputs = cmd.commandInputs
            sel = inputs.addSelectionInput("meshes", "Mesh bodies", "The mesh bodies to convert")
            sel.addSelectionFilter("MeshBodies")
            _selection_rule(sel, False)
            try:
                size = inputs.addTextBoxCommandInput("size", "Size", "", 2, True)
                size.isVisible = False
            except Exception:
                pass                      # (the dialog works without the size line)
            files = inputs.addBoolValueInput("files", "Use mesh files", True, "", False)
            files.tooltip = ("Convert mesh files instead: choose STL, 3MF, OBJ, PLY or OFF files, instead of mesh bodies in "
                             "this design")
            method = inputs.addDropDownCommandInput("preset", "Method", adsk.core.DropDownStyles.TextListDropDownStyle)
            for key, name in engine.PRESETS:
                method.listItems.add(name, key == s["preset"])
            method.tooltip = ("Automatic: flat, round and threaded areas become true CAD faces, and the rest smooth freeform faces. "
                              "CAD faces: the same, for a part known to be designed in CAD. "
                              "Smooth surfaces: the whole shape as smooth patches, for sculpted or organic models.")
            repair = inputs.addDropDownCommandInput("repair", "Mesh repair", adsk.core.DropDownStyles.TextListDropDownStyle)
            for key, name in engine.REPAIRS:
                repair.listItems.add(name, key == s["repair"])
            repair.tooltip = "How hard to mend a mesh with holes, flipped or crossing triangles before converting it"
            by_hand = inputs.addBoolValueInput("by_hand", "Detail by hand", True, "", bool(s["by_hand"]))
            by_hand.tooltip = "Set the detail by hand. Left off, the engine sets the detail by the mesh's size"
            quality = inputs.addIntegerSliderCommandInput("quality", "Detail (%)", 0, 100, False)
            quality.valueOne = int(s["quality"])
            quality.isEnabled = bool(s["by_hand"])
            hide = inputs.addBoolValueInput("hide", "Hide meshes after", True, "", bool(s["hide"]))
            hide.tooltip = "Hide the mesh bodies once their solids are made"
            # (rarely needed, and a blank box with no word on it puzzled a user: in a group of its own, closed unless set)
            more = inputs.addGroupCommandInput("more", "Engine location")
            more.isExpanded = bool(s["engine"])
            where = more.children.addStringValueInput("engine", "Engine", s["engine"])
            where.tooltip = (f"Leave empty to use the {engine.APP_NAME} app installed on this computer. "
                             f"Or enter the app's folder, or its engine program ({engine.ENGINE_EXE}).")
            for handler, event in ((ExecuteHandler(), cmd.execute), (ChangedHandler(), cmd.inputChanged),
                                   (ActivateHandler(), cmd.activate)):
                event.add(handler)
                handlers.append(handler)
        except Exception:
            adsk.core.Application.get().userInterface.messageBox("The add-in failed:\n" + traceback.format_exc(), TITLE)


def trial(app):
    """A test of the add-in from outside Fusion (compare/fusion in the development copy). If trial.json lies beside
    this file when the add-in is started (Run, in Scripts and Add-Ins), it is taken away first, before anything else,
    and each job it lists is done in a new document that is closed unsaved afterwards; what happened is written to the
    file it names. Absent in normal use. A job: {"path": mesh} or {"paths": [meshes]} (several bodies in one run), with
    "as_file" (converted from the file, not a mesh body), "unit": "cm" (the mesh inserted in centimetres: ten times its
    size), "moved": [x, y, z] mm (the bodies put in a component moved that far), "stop_after": seconds."""
    with open(TRIAL, encoding="utf-8") as f:
        spec = json.load(f)
    os.replace(TRIAL, TRIAL + ".taken")
    out = spec["result"]
    ui = app.userInterface
    rows = [{"placed": list(state.get("placed", [])), "mesh_panels": mesh_panels(ui), "taken": not os.path.exists(TRIAL)}]

    def write():
        with open(out + ".tmp", "w", encoding="utf-8") as f:
            json.dump(rows, f, indent=1)
        os.replace(out + ".tmp", out)

    write()
    todo = list(spec["meshes"])

    def box_of(b):
        box = b.boundingBox
        return [round(v * CM_TO_MM, 3) for v in (box.minPoint.x, box.minPoint.y, box.minPoint.z,
                                                 box.maxPoint.x, box.maxPoint.y, box.maxPoint.z)]

    def step(done=None):
        try:
            if done is not None:
                design = adsk.fusion.Design.cast(done["doc"].products.itemByProductType("DesignProductType"))
                root = design.rootComponent
                solids = []
                for occ in root.allOccurrences:
                    for b in occ.component.bRepBodies:
                        solids.append({"name": occ.component.name, "faces": b.faces.count, "solid": b.isSolid,
                                       "volume_mm3": b.volume * 1000.0, "box_mm": box_of(b)})
                rows.append({"job": done["item"], "good": done.get("good"), "added": done.get("added"),
                             "stopped": done.get("stopped"), "meshes_found": done.get("meshes_found"),
                             "fusion_mesh_box_mm": done["fusion_boxes"], "mesh_hidden": [not b.isLightBulbOn for b in done["bodies"]],
                             "solids": solids, "seconds": round(time.time() - done["t0"], 1), "lines": done.get("lines", [])})
                write()
                try:
                    done["doc"].close(False)
                except Exception as e:
                    rows[-1]["close_error"] = str(e)[:200]
                    write()
            if not todo:
                rows.append({"finished": True, "trigger_gone": not os.path.exists(TRIAL)})
                write()
                return
            item = todo.pop(0)
            doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
            design = adsk.fusion.Design.cast(app.activeProduct)
            design.designType = adsk.fusion.DesignTypes.DirectDesignType
            paths = item.get("paths") or [item["path"]]
            bodies, files, boxes = [], [], []
            if item.get("as_file"):
                files = list(paths)
            else:
                unit = adsk.fusion.MeshUnits.CentimeterMeshUnit if item.get("unit") == "cm" else adsk.fusion.MeshUnits.MillimeterMeshUnit
                root = design.rootComponent
                where, occ = root, None
                if item.get("moved"):
                    m = adsk.core.Matrix3D.create()
                    m.translation = adsk.core.Vector3D.create(*[v / CM_TO_MM for v in item["moved"]])
                    occ = root.occurrences.addNewComponent(m)
                    where = occ.component
                for path in paths:
                    made = where.meshBodies.add(path, unit)
                    for i in range(made.count):
                        b = made.item(i)
                        bodies.append(b.createForAssemblyContext(occ) if occ else b)
                boxes = [box_of(b) for b in bodies]
                item["meshes_found"] = len(design_meshes(design))
            opts = dict(load_settings(), hide=True, engine="", by_hand=False, preset="auto", repair="auto")
            job = {"bodies": bodies, "files": files, "options": opts, "quiet": True, "after": step, "item": item,
                   "t0": time.time(), "fusion_boxes": boxes, "doc": doc, "meshes_found": item.get("meshes_found")}
            if item.get("stop_after"):
                threading.Timer(item["stop_after"], lambda: state.__setitem__("stop_now", True)).start()
            state["job"] = job
            app.fireCustomEvent(EVENT)
        except Exception:
            rows.append({"error": traceback.format_exc()})
            write()

    step()


def _places(ui):
    """[(panel, id of the control to sit after, or "")] for the button: beside each control of Fusion's own whose id holds
    every word of BESIDE (the Mesh tab's convert command), then the PANELS."""
    out, seen = [], set()
    try:
        for i in range(ui.allToolbarPanels.count):
            panel = ui.allToolbarPanels.item(i)
            try:
                ids = [panel.controls.item(k).id for k in range(panel.controls.count)]
            except Exception:
                continue
            for cid in ids:
                if cid != COMMAND and all(w in cid.lower() for w in BESIDE) and panel.id not in seen:
                    out.append((panel, cid))
                    seen.add(panel.id)
                    break
    except Exception:
        pass
    for panel_id in PANELS:
        panel = ui.allToolbarPanels.itemById(panel_id)
        if panel and panel.id not in seen:
            out.append((panel, ""))
            seen.add(panel.id)
    return out


def mesh_panels(ui):
    """The toolbar panels whose id or name speaks of meshes, with their controls' ids: what a trial reports, so the
    button's place is checked in Fusion rather than guessed."""
    found = []
    try:
        for i in range(ui.allToolbarPanels.count):
            panel = ui.allToolbarPanels.item(i)
            name = getattr(panel, "name", "") or ""
            if "mesh" in panel.id.lower() or "mesh" in name.lower():
                try:
                    ids = [panel.controls.item(k).id for k in range(panel.controls.count)]
                except Exception as e:
                    ids = [f"? {e}"]
                found.append({"id": panel.id, "name": name, "controls": ids})
    except Exception as e:
        found.append({"error": str(e)[:200]})
    return found


def run(context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    try:
        state["event"] = app.registerCustomEvent(EVENT)
        handler = RunHandler()
        state["event"].add(handler)
        handlers.append(handler)
        definition = ui.commandDefinitions.itemById(COMMAND)
        if definition:
            definition.deleteMe()
        definition = ui.commandDefinitions.addButtonDefinition(
            COMMAND, TITLE,
            "Turn mesh bodies (or mesh files) into solid bodies with true curved surfaces: holes, fillets, chamfers, "
            f"threads and smooth areas become real CAD faces. Uses the conversion engine of the {engine.APP_NAME} app.",
            os.path.join(HERE, "resources"))
        handler = CreatedHandler()
        definition.commandCreated.add(handler)
        handlers.append(handler)
        state["placed"] = []
        for panel, after in _places(ui):
            if panel.controls.itemById(COMMAND):
                continue
            try:
                panel.controls.addCommand(definition, after, False) if after else panel.controls.addCommand(definition)
            except Exception:
                panel.controls.addCommand(definition)
            state["placed"].append(panel.id)
        if os.path.isfile(TRIAL):
            trial(app)
    except Exception:
        ui.messageBox("Mesh Mix-S2C couldn't start:\n" + traceback.format_exc(), TITLE)


def stop(context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    try:
        for panel_id in set(state.get("placed", [])) | set(PANELS):
            panel = ui.allToolbarPanels.itemById(panel_id)
            control = panel.controls.itemById(COMMAND) if panel else None
            if control:
                control.deleteMe()
        definition = ui.commandDefinitions.itemById(COMMAND)
        if definition:
            definition.deleteMe()
        if state["event"] is not None:
            for h in handlers:
                try:
                    state["event"].remove(h)
                except Exception:
                    pass
            app.unregisterCustomEvent(EVENT)
        handlers.clear()
    except Exception:
        pass
