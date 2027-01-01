"""Mesh Mix-S2C for FreeCAD: turn mesh objects (or STL / 3MF / OBJ / PLY files) into solids with true
curved surfaces.

The add-on is a front end to the conversion engine the Mesh Mix-S2C app installs (s2c_engine.py): it
writes each mesh to a file, runs the engine on it as a separate program, shows what the engine says
as it works, and loads the STEP file it saves. So FreeCAD gives the same result as the app, nothing
is installed into FreeCAD or its Python, FreeCAD stays responsive, and Stop ends the conversion and
its worker processes outright. (FreeCAD's own OpenCascade isn't the build the engine is written for,
and the engine needs packages FreeCAD's Python doesn't have: it can't run inside FreeCAD.)

A mesh is converted in its own coordinates (the frame its holes and faces are usually lined up with,
which the engine snaps axes to) and the solid given the mesh's placement.
"""
import os
import re
import shutil
import tempfile
import traceback

import FreeCAD as App
import FreeCADGui as Gui
from PySide import QtCore, QtGui, QtWidgets

import s2c_engine as engine

HERE = os.path.dirname(os.path.abspath(__file__))
ICON = os.path.join(HERE, "Resources", "icons", "MeshMixS2C.svg")
PARAMS = "User parameter:BaseApp/Preferences/Mod/MeshMixS2C"
COMMAND = "MeshMixS2C_Convert"
TITLE = "Mesh to Curved Solid (Mesh Mix-S2C)"
TOOLBAR = "Mesh Mix-S2C"      # our toolbar's name, as View > Toolbars lists it
MESH_FILES = (".stl", ".3mf", ".obj", ".ply", ".off")
STDERR_KEEP = 32_000          # bytes of the engine's error output kept, for the report when it crashes
STDERR_SHOWN = 12             # lines of it shown then


def _params():
    return App.ParamGet(PARAMS)


def _guarded(slot):
    """A slot that reports its own errors in the dialog (an exception escaping a Qt slot only reaches
    FreeCAD's console and leaves the dialog stuck half-way)."""
    takes = slot.__code__.co_argcount - 1     # Qt passes extras (clicked's "checked")

    def run(self, *args, **kwargs):
        try:
            return slot(self, *args[:takes], **kwargs)
        except Exception:
            self.say(traceback.format_exc())
            self.queue = []
            self._idle()
    run.__name__ = slot.__name__
    return run


def _remove(folder, tries=5):
    """Delete a folder, retrying for a while: worker processes of a stopped conversion can hold their
    files open for a moment after it ends."""
    shutil.rmtree(folder, ignore_errors=True)
    if os.path.exists(folder) and tries > 1:
        QtCore.QTimer.singleShot(3000, lambda: _remove(folder, tries - 1))


def _safe(text):
    return re.sub(r"[^\w\-]+", "_", text).strip("_")[:40] or "mesh"


class ComboBox(QtWidgets.QComboBox):
    """One that the wheel passes over (Qt's own takes it, and the unit changes under the mouse)."""

    def __init__(self):
        super().__init__()
        self.setFocusPolicy(QtCore.Qt.StrongFocus)      # (nor does the wheel bring the keyboard here)

    def wheelEvent(self, event):
        event.ignore()


class Slider(QtWidgets.QSlider):
    def wheelEvent(self, event):              # (as above)
        event.ignore()


class Job:
    """One mesh to convert: the file the engine reads, the STEP it writes, and where the solid goes."""

    def __init__(self, label, mesh, step, placement, doc_name=None, mesh_name=None, unit="mm"):
        self.label, self.mesh, self.step, self.placement, self.unit = label, mesh, step, placement, unit
        self.doc_name, self.mesh_name = doc_name, mesh_name
        self.result = None
        self.failed = False


class ConvertDialog(QtWidgets.QDialog):
    """Options, then the conversion's progress as it runs; the results go into the document."""

    def __init__(self, objects, files, doc_name):
        super().__init__(Gui.getMainWindow())
        self.setWindowTitle(TITLE)
        self.setWindowIcon(QtGui.QIcon(ICON))
        self.objects = [(o.Document.Name, o.Name) for o in objects]
        self.files = list(files)
        self.doc_name = doc_name
        self.proc = None
        self.tmp = None
        self.queue = []
        self.jobs = []
        self.job = None
        self.created = []
        self.stopped = False
        self.last_stage = None
        p = _params()

        if objects:
            what = ", ".join(o.Label for o in objects[:4]) + (f" and {len(objects) - 4} more" if len(objects) > 4 else "")
            source = f"Converts {'the mesh' if len(objects) == 1 else f'{len(objects)} meshes'}: {what}"
        else:
            source = "Converts " + ", ".join(os.path.basename(f) for f in files[:4]) + \
                     (f" and {len(files) - 4} more" if len(files) > 4 else "")
        top = QtWidgets.QLabel(source)
        top.setWordWrap(True)

        options = QtWidgets.QGroupBox("Options")
        form = QtWidgets.QFormLayout(options)
        self.preset = ComboBox()
        for key, name in engine.PRESETS:
            self.preset.addItem(name, key)
        self.preset.setCurrentIndex(max(0, self.preset.findData(engine.known_preset(p.GetString("Method", "")))))
        self.preset.setToolTip("CAD: flat, round and threaded areas become true CAD faces, and the rest\n"
                               "smooth freeform faces.\n"
                               "Smooth: for sculpted or organic models. Smooth patches follow the shape, and\n"
                               "clear flat and round areas become true CAD faces.")
        self.unit = ComboBox()     # (mm each time, the last choice isn't kept: hardly a file needs another)
        for key, name in engine.UNITS:
            self.unit.addItem(name, key)
        self.unit.setToolTip("What one unit in the mesh file is: STL, OBJ and PLY files don't say it.\n"
                             "The solid comes in at that size.")
        self.by_hand = QtWidgets.QCheckBox("Set by hand:")
        self.by_hand.setChecked(p.GetBool("QualityByHand", False))
        self.by_hand.setToolTip("Left off, the engine sets the detail by the mesh's size")
        self.quality = Slider(QtCore.Qt.Horizontal)
        self.quality.setRange(0, 100)
        self.quality.setValue(p.GetInt("Quality", 70))
        self.quality_text = QtWidgets.QLabel()
        self.quality_text.setMinimumWidth(110)
        self.quality.valueChanged.connect(self._show_quality)
        self.by_hand.toggled.connect(self._show_quality)
        detail = QtWidgets.QHBoxLayout()
        detail.addWidget(self.by_hand)
        detail.addWidget(self.quality, 1)
        detail.addWidget(self.quality_text)
        self.hide = QtWidgets.QCheckBox("Hide the meshes afterwards")
        self.hide.setChecked(p.GetBool("HideMeshes", True))
        self.hide.setVisible(bool(objects))
        self.engine_path = QtWidgets.QLineEdit(p.GetString("Engine", ""))
        self.engine_path.setPlaceholderText(f"The installed {engine.APP_NAME} app")
        self.engine_path.setToolTip(f"Leave empty to use the {engine.APP_NAME} app installed on this computer.\n"
                                    f"Or choose the app's folder, or its engine program ({engine.ENGINE_EXE}).")
        browse = QtWidgets.QPushButton("Browse…")
        browse.clicked.connect(self._browse_engine)
        row = QtWidgets.QHBoxLayout()
        row.addWidget(self.engine_path)
        row.addWidget(browse)
        form.addRow("Preset:", self.preset)
        form.addRow("Detail:", detail)
        form.addRow(self.hide)
        form.addRow("Engine:", row)
        if self.files:                        # (a mesh in a document is in mm already)
            form.addRow("File units:", self.unit)
        self._show_quality()

        self.log = QtWidgets.QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMinimumHeight(220)
        self.stage = QtWidgets.QLabel()
        self.stage.setWordWrap(True)
        self.bar = QtWidgets.QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setVisible(False)
        self.clock = QtCore.QElapsedTimer()
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self._tick)

        self.convert_button = QtWidgets.QPushButton("Convert")
        self.convert_button.setDefault(True)
        self.convert_button.clicked.connect(self.start)
        self.stop_button = QtWidgets.QPushButton("Stop")
        self.stop_button.clicked.connect(self.stop)
        self.stop_button.setVisible(False)
        self.close_button = QtWidgets.QPushButton("Close")
        self.close_button.clicked.connect(self.close)
        buttons = QtWidgets.QHBoxLayout()
        buttons.addWidget(self.bar, 1)
        buttons.addWidget(self.convert_button)
        buttons.addWidget(self.stop_button)
        buttons.addWidget(self.close_button)

        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(top)
        layout.addWidget(options)
        layout.addWidget(self.log, 1)
        layout.addWidget(self.stage)
        layout.addLayout(buttons)
        self.resize(720, 580)

    def _show_quality(self, *_):
        on = self.by_hand.isChecked()
        self.quality.setEnabled(on)
        v = self.quality.value()
        self.quality_text.setText(f"{v}% ({'faster' if v < 50 else 'finer'})" if on else "by the mesh's size")

    # ---- running ----------------------------------------------------------------------

    def running(self):
        return self.proc is not None and self.proc.state() != QtCore.QProcess.NotRunning

    def say(self, text):
        self.log.appendPlainText(text.rstrip("\n"))
        self.log.verticalScrollBar().setValue(self.log.verticalScrollBar().maximum())

    @_guarded
    def start(self):
        p = _params()
        p.SetString("Method", self.preset.currentData())
        p.SetBool("QualityByHand", self.by_hand.isChecked())
        p.SetInt("Quality", self.quality.value())
        p.SetBool("HideMeshes", self.hide.isChecked())
        p.SetString("Engine", self.engine_path.text().strip())
        command, where = engine.find_engine(self.engine_path.text())
        if command is None:
            self.say(where)
            return
        QtWidgets.QApplication.setOverrideCursor(QtCore.Qt.WaitCursor)
        try:
            version, problem = engine.engine_version(command)
        finally:
            QtWidgets.QApplication.restoreOverrideCursor()
        if version is None:
            self.say(f"The engine at {where} couldn't be started: {problem}")
            return
        old = engine.too_old(version)
        if old:
            self.say(old)
            return
        self.say(f"Using the {engine.APP_NAME} {version} engine ({where}).")
        self.command = command
        self._prepare()
        if not self.jobs:
            self.say("Nothing left to convert (the meshes were deleted).")
            return
        self.queue = list(self.jobs)
        self.stopped = False
        self.convert_button.setEnabled(False)
        self.stop_button.setVisible(True)
        self.bar.setValue(0)
        self.bar.setVisible(True)
        self.clock.start()
        self.timer.start(1000)
        self._next()

    def _prepare(self):
        """Write the selected meshes to files and list the jobs."""
        if self.tmp:
            _remove(self.tmp)
        self.tmp = tempfile.mkdtemp(prefix="meshmix_s2c_")
        out = os.path.join(self.tmp, "out")
        os.makedirs(out)
        os.makedirs(os.path.join(self.tmp, "temp"))
        self.jobs = []
        for i, (doc_name, name) in enumerate(self.objects):
            doc = App.listDocuments().get(doc_name)
            o = doc and doc.getObject(name)
            if o is None:
                continue
            stem = f"{_safe(o.Label)}_{i + 1}"
            mesh = o.Mesh.copy()
            mesh.Placement = App.Placement()  # its own coordinates; the solid gets its placement
            path = os.path.join(self.tmp, stem + ".stl")
            mesh.write(path)
            self.jobs.append(Job(o.Label, path, os.path.join(out, stem + ".step"), o.getGlobalPlacement(),
                                 doc_name, name))
        for i, f in enumerate(self.files):
            label = os.path.splitext(os.path.basename(f))[0]
            self.jobs.append(Job(label, f, os.path.join(out, f"{_safe(label)}_f{i + 1}.step"), App.Placement(),
                                 unit=self.unit.currentData()))

    def _next(self):
        if not self.queue:
            self._all_done()
            return
        self.job = self.queue.pop(0)
        n = len(self.jobs)
        if n > 1:
            self.say(f"\n{self.jobs.index(self.job) + 1} of {n}: {self.job.label}")
        else:
            self.say(f"\n{self.job.label}")
        quality = self.quality.value() / 100.0 if self.by_hand.isChecked() else None
        args = engine.convert_args(self.job.mesh, self.job.step, self.preset.currentData(), quality, self.job.unit)
        self.events = engine.Events()
        self.errors = bytearray()
        self.said_error = False
        self.last_stage = None
        self.proc = QtCore.QProcess(self)
        qenv = QtCore.QProcessEnvironment()
        for k, v in engine.clean_env(os.path.join(self.tmp, "temp")).items():
            qenv.insert(k, v)
        self.proc.setProcessEnvironment(qenv)
        self.proc.setWorkingDirectory(self.tmp)
        self.proc.readyReadStandardOutput.connect(self._output)
        self.proc.readyReadStandardError.connect(self._errors)
        self.proc.finished.connect(self._finished)
        self.proc.errorOccurred.connect(self._error)
        self.proc.start(self.command[0], list(self.command[1:]) + args)

    def _progress(self, fraction):
        done = self.jobs.index(self.job) if self.job in self.jobs else 0
        self.bar.setValue(int(1000 * (done + min(1.0, max(0.0, fraction))) / max(1, len(self.jobs))))

    @_guarded
    def _output(self, last=False):
        for ev in self.events.feed(bytes(self.proc.readAllStandardOutput()), last):
            kind = ev["event"]
            if kind in ("stage", "progress"):
                if ev.get("stage"):
                    self.stage.setText(ev["stage"])
                    if kind == "stage" and ev["stage"] != self.last_stage:
                        self.last_stage = ev["stage"]
                        self.say(ev["stage"])
                if ev.get("progress") is not None:
                    self._progress(float(ev["progress"]))
            elif kind == "log":
                self.say("    " + str(ev.get("message", "")))
            elif kind == "warning":
                self.say("  Warning: " + str(ev.get("message", "")))
            elif kind == "error":
                self.said_error = True
                self.say(engine.error_text(ev))
            elif kind == "result":
                self.job.result = ev

    @_guarded
    def _errors(self):
        self.errors += bytes(self.proc.readAllStandardError())
        if len(self.errors) > 2 * STDERR_KEEP:
            del self.errors[:-STDERR_KEEP]

    def _tick(self):
        s = self.clock.elapsed() // 1000
        self.bar.setFormat(f"%p%   {s // 60}:{s % 60:02d}")
        self.bar.setTextVisible(True)

    def _idle(self):
        self.timer.stop()
        self.bar.setVisible(False)
        self.stage.setText("")
        self.stop_button.setVisible(False)
        self.convert_button.setEnabled(True)

    @_guarded
    def _error(self, error):
        if error == QtCore.QProcess.FailedToStart:
            self.say(f"Couldn't start {self.proc.program()}: {self.proc.errorString()}")
            if self.job is not None:
                self.job.failed = True
            self.queue = []
            self._all_done()

    @_guarded
    def _finished(self, code, status):
        self._output(last=True)
        self._errors()
        job = self.job
        crashed = status != QtCore.QProcess.NormalExit
        if self.stopped:
            self.say("Stopped.")
            self.queue = []
        elif job.result is not None and os.path.isfile(job.step):
            for line in engine.summary(job.result, job.unit)[1]:
                self.say(line)
        else:
            job.failed = True
            errors = bytes(self.errors).decode("utf-8", "replace")
            if not self.said_error and engine.out_of_memory(errors):
                self.say(engine.OUT_OF_MEMORY)
            elif not self.said_error:
                self.say("The conversion crashed." if crashed else
                         f"The conversion ended without a result (exit code {code}).")
                tail = errors.strip().splitlines()[-STDERR_SHOWN:]
                if tail:
                    self.say("\n".join("    " + s for s in tail))
        self._progress(1.0)
        self._next()

    def _all_done(self):
        self._idle()
        self.job = None
        self._take_results()
        if self.tmp:
            _remove(self.tmp)
            self.tmp = None

    def _take_results(self):
        new = []
        docs = set()
        for job in self.jobs:
            if job.result is None or not os.path.isfile(job.step):
                continue
            doc = App.listDocuments().get(job.doc_name or self.doc_name or "")
            if doc is None:
                if job.doc_name:
                    continue                  # the mesh's document was closed meanwhile
                doc = App.newDocument()
                self.doc_name = doc.Name
            try:
                o = self._add(doc, job.step, f"{job.label} solid", job.placement)
            except Exception:
                self.say(f"FreeCAD couldn't read the STEP file of {job.label}:\n{traceback.format_exc()}")
                continue
            new.append(o)
            docs.add(doc)
            mesh = doc.getObject(job.mesh_name) if job.mesh_name else None
            if mesh is not None and self.hide.isChecked() and mesh.ViewObject is not None:
                mesh.ViewObject.Visibility = False
        for doc in docs:
            doc.recompute()
        self.created = new        # (before the view is fitted: that lets other events run)
        if new:
            Gui.Selection.clearSelection()
            for o in new:
                Gui.Selection.addSelection(o)
            self.say("\nAdded " + ", ".join(o.Label for o in new) + ".")
            try:
                Gui.SendMsgToActiveView("ViewFit")
            except Exception:
                pass
        failed = [j.label for j in self.jobs if j.failed]
        if failed:
            self.say("\nNot converted: " + ", ".join(failed) + ".")

    def _add(self, doc, step, label, placement):
        import Part
        shape = Part.Shape()
        shape.read(step)
        doc.openTransaction("Mesh Mix-S2C")
        o = doc.addObject("Part::Feature", "CurvedSolid")
        o.Shape = shape
        o.Label = label
        o.Placement = placement
        doc.commitTransaction()
        return o

    def stop(self):
        if self.running():
            self.stopped = True
            self.say("Stopping …")
            self.proc.kill()      # the engine's worker processes end with it (engine/mmm_engine.py)

    def _browse_engine(self):
        start = self.engine_path.text() or os.path.expanduser("~")
        path, _ = QtWidgets.QFileDialog.getOpenFileName(self, f"The {engine.APP_NAME} engine ({engine.ENGINE_EXE})",
                                                        start, f"Engine ({engine.ENGINE_EXE});;All files (*)")
        if path:
            self.engine_path.setText(path)

    def reject(self):
        """Esc closes the window as its cross does: it used to hide it, and a running conversion with it."""
        self.close()

    def closeEvent(self, event):
        if self.running():
            if QtWidgets.QMessageBox.question(self, TITLE, "Stop the conversion?") != QtWidgets.QMessageBox.Yes:
                event.ignore()
                return
            self.stop()
            self.proc.waitForFinished(5000)
        _open.discard(self)
        event.accept()


_open = set()       # dialogs shown (modeless: kept here so Python doesn't collect them)


def open_dialog(objects=None, files=None):
    if objects is None and files is None:
        objects = [o for o in Gui.Selection.getSelection() if o.isDerivedFrom("Mesh::Feature")]
        files = []
        if not objects:
            p = _params()
            patterns = " ".join(f"*{e} *{e.upper()}" for e in MESH_FILES)
            files, _ = QtWidgets.QFileDialog.getOpenFileNames(
                Gui.getMainWindow(), "Meshes to convert (or select mesh objects first)",
                p.GetString("LastFolder", os.path.expanduser("~")), f"Meshes ({patterns});;All files (*)")
            if not files:
                return None
            p.SetString("LastFolder", os.path.dirname(files[0]))
    objects, files = objects or [], files or []
    doc = objects[0].Document.Name if objects else (App.ActiveDocument.Name if App.ActiveDocument else None)
    dialog = ConvertDialog(objects, files, doc)
    _open.add(dialog)
    dialog.show()
    return dialog


class ConvertCommand:
    def GetResources(self):
        return {"Pixmap": ICON,
                "MenuText": TITLE + "…",
                "ToolTip": "Turn the selected meshes (or mesh files, if none is selected) into solids with true\n"
                           "curved surfaces: holes, fillets, chamfers, threads and smooth areas become real\n"
                           "cylinders, cones, tori, screw surfaces and freeform faces.\n"
                           f"Uses the conversion engine of the {engine.APP_NAME} app."}

    def IsActive(self):
        return True

    def Activated(self):
        open_dialog()


class MenuManipulator:
    """Puts the command where it is found from any workbench: on a toolbar of its own and at the end of the Tools menu. And
    in the menus of the workbenches that have mesh-to-shape commands of FreeCAD's own (Part, Mesh), next to those.

    FreeCAD asks for these at each change of workbench and builds its menus and toolbars anew from them, so nothing comes
    twice; and it keeps our toolbar where the user puts it, or hidden, as it does its own."""

    def modifyMenuBar(self):
        return [{"append": "Separator", "menuItem": "Std_DlgCustomize"},      # (an item of Tools in every workbench)
                {"append": COMMAND, "menuItem": "Std_DlgCustomize"},
                {"insert": COMMAND, "menuItem": "Part_ShapeFromMesh", "after": ""},
                {"insert": COMMAND, "menuItem": "Mesh_FromPartShape", "after": ""}]

    def modifyToolBars(self):
        # (at its start FreeCAD passes through a workbench without toolbars before it has a window. A toolbar shown there is noted
        # as not visible, and stays hidden from then on)
        if Gui.activeWorkbench().GetClassName() == "Gui::NoneWorkbench":
            return []
        # (the list of toolbars itself has the empty name, so what is appended to that is a new toolbar: FreeCAD 1.0 to 1.1,
        # src/Gui/ToolBarManager.cpp, ToolBarItem::findItem. Where that no longer holds, the Tools menu still has the command)
        return [{"append": TOOLBAR, "toolBar": ""},
                {"append": COMMAND, "toolBar": TOOLBAR}]


def _place_toolbar(tries=20):
    """FreeCAD puts a new toolbar behind all others, where in some workbenches it has a row to itself. Ours goes beside one of
    FreeCAD's own, which every workbench has."""
    window = Gui.getMainWindow()
    bars = {b.objectName(): b for b in window.findChildren(QtWidgets.QToolBar)      # (one can also lie in the status bar)
            if b.isVisible() and window.toolBarArea(b) != QtCore.Qt.NoToolBarArea}
    if TOOLBAR in bars:
        beside = next((bars[name] for name in ("Help", "Structure", "View", "File") if name in bars), None)
        if beside is not None:
            window.insertToolBar(beside, bars[TOOLBAR])
    elif tries > 1:                           # (FreeCAD is still starting)
        QtCore.QTimer.singleShot(500, lambda: _place_toolbar(tries - 1))


def setup():
    Gui.addCommand(COMMAND, ConvertCommand())
    Gui.addWorkbenchManipulator(MenuManipulator())
    shown = App.ParamGet("User parameter:BaseApp/MainWindow/Toolbars")       # (where FreeCAD notes which toolbars are shown)
    if shown.GetBool(TOOLBAR, True) != shown.GetBool(TOOLBAR, False):        # (no note of ours, each answer is the default: the
        QtCore.QTimer.singleShot(0, _place_toolbar)                          # first start with it. Later it is where the user left it)
