"""Middle column: the 3D preview of the selected file (Mesh / STEP), its
part tabs, the check result and the export buttons."""
import html
import os
import threading
from collections import OrderedDict

from PySide6.QtCore import QObject, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QActionGroup, QColor, QFontMetrics, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QBoxLayout, QMenu, QScrollArea, QSizePolicy, QVBoxLayout, QWidget

from . import icons, system, theme
from .model import JobStatus, own_preset, result_unit, shown_unit
from .settings import FACETED_TIP
from .sidebar import format_bytes, format_int, format_time
from .theme import BOLD, MEDIUM, SEMIBOLD
from .viewport import PreviewMesh, Viewport
from .widgets import (AccentButton, Card, ChipRow, ElidedLabel, FileTab, GhostButton, IconLabel, Label, Pill,
                      Segmented, TabScroller, ThinProgress, clear_layout, hbox, vbox)

MESH_TINT = (0.62, 0.66, 0.72)
STEP_TINT = (0.78, 0.78, 0.78)

REPAIRED_TIP = ("Reading the STEP file back found small errors, so the app repaired them automatically, the way "
                "CAD programs like Fusion do when they import a file. The repaired file was checked again: it is a "
                "valid solid with the mesh's volume.")


# (colors by their names, asked for when they are painted: taken here, they stayed Dark's pale ones in Light)
MESH_PILL = {
    "ok": ("GOOD", "check"),
    "fixed": ("GOOD", "check"),
    "action": ("accent", "info"),
    "problems": ("WARN", "exclamation"),
}

ISSUE_ICONS = {
    "fixed": ("check-circle", "GOOD"),
    "not_fixed": ("warning", "WARN"),
    "action": ("info", "accent"),
    "note": ("info", "TEXT_DIM"),
}


def mesh_summary(mc):
    """Tooltip of the mesh check pill."""
    if not mc.issues:
        return "The mesh was checked for holes, flipped or tangled triangles, internal walls, self-crossings and " \
               "overlapping pieces, and nothing was wrong."
    lines = [f"• {i.problem[:1].upper()}{i.problem[1:]}: {i.result}" for i in mc.issues]
    if mc.ready is True:
        lines.append("Checked again after fixing: ready to convert.")
    elif mc.ready is False:
        lines.append("Checked again after fixing: " + "; ".join(mc.problems) + ".")
    return "\n".join(lines)


def repair_note(r):
    """First line of the check tooltip when a repair was tried but problems remain."""
    return "The app repaired what it could automatically; this is left:\n" if r.repaired else ""


def _chosen_preview(result, path):
    """The STEP preview of the version the user picked."""
    if result is not None and result.use_alternative and result.alternative is not None:
        return result.alternative.preview or None
    return path


class MeshCache(QObject):
    """Loads preview files in the background and keeps the last few."""

    loaded = Signal(str, object)
    _relay = Signal(str, object)

    def __init__(self, limit_bytes=600_000_000):
        super().__init__()
        self.limit = limit_bytes
        self.items = OrderedDict()
        self.loading = set()
        self._relay.connect(self._done, Qt.ConnectionType.QueuedConnection)

    def get(self, path):
        m = self.items.get(path)
        if m is not None:
            self.items.move_to_end(path)
        return m

    def request(self, path):
        if path in self.items:
            self.loaded.emit(path, self.items[path])
            return
        if path in self.loading:
            return
        self.loading.add(path)
        threading.Thread(target=lambda: self._relay.emit(path, PreviewMesh.load(path)), daemon=True).start()

    def _done(self, path, mesh):
        self.loading.discard(path)
        if mesh is not None:
            self.items[path] = mesh
            while len(self.items) > 1 and sum(m.nbytes for m in self.items.values()) > self.limit:
                self.items.popitem(last=False)
        self.loaded.emit(path, mesh)


class EmptyPreview(QWidget):
    """The start screen: one thing to press."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.ring = _Ring()
        self.title = title = Label("Convert 3D-print meshes into editable STEP files", 20, BOLD, wrap=True)
        sub = Label("Drop STL, 3MF, OBJ or PLY files, or a whole folder, anywhere in this window.", 13, color=theme.TEXT_DIM, wrap=True)
        self.add = AccentButton("Add Files…", "plus", expand=False)
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        # (a little above the middle, where the eye looks for it)
        lay = vbox(None, hbox(None, self.ring, None), 8, title, sub, 12, hbox(None, self.add, None), None, margins=theme.EDGES)
        lay.setStretch(0, 2)
        lay.setStretch(lay.count() - 1, 3)
        self.setLayout(lay)

    def resizeEvent(self, e):
        """In a narrow window the headline breaks in its middle, not before its last word."""
        super().resizeEvent(e)
        words = self.title.text().replace("\n", " ")
        fits = QFontMetrics(self.title.font()).horizontalAdvance(words) <= self.width() - 2 * theme.EDGE
        self.title.setText(words if fits else words.replace(" into", "\ninto"))

    def paintEvent(self, _):
        p = QPainter(self)
        g = QLinearGradient(0, 0, 0, self.height())
        g.setColorAt(0, theme.VIEWPORT_TOP)
        g.setColorAt(1, theme.VIEWPORT_BOTTOM)
        p.fillRect(self.rect(), g)
        p.setPen(QPen(theme.ink(0.035), 1))
        step = 32
        for x in range(0, self.width(), step):
            p.drawLine(x, 0, x, self.height())
        for y in range(0, self.height(), step):
            p.drawLine(0, y, self.width(), y)


class _Ring(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(110, 110)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        a = theme.accent()
        p.setBrush(theme.with_alpha(a, 0.10))
        p.setPen(QPen(theme.with_alpha(a, 0.35), 1))
        p.drawEllipse(QRectF(0.5, 0.5, 109, 109))
        p.drawPixmap(33, 33, icons.pixmap("cube-transparent", a, 44, max(1.0, self.devicePixelRatioF()), 1.0))


class _Bar(QWidget):
    """Overlay strip with a fade into the 3D view."""

    def __init__(self, top, parent=None):
        super().__init__(parent)
        self.top = top

    def paintEvent(self, _):
        p = QPainter(self)
        g = QLinearGradient(0, 0, 0, self.height())
        if self.top:
            g.setColorAt(0, theme.with_alpha(theme.BG, 0.9))
            g.setColorAt(1, theme.with_alpha(theme.BG, 0.0))
        else:
            g.setColorAt(0, theme.with_alpha(theme.BG, 0.0))
            g.setColorAt(1, theme.with_alpha(theme.BG, 0.85))
        p.fillRect(self.rect(), g)


# the ways the STEP view can color a result: (colorFaces, colorByType, name in the menu, what it is for)
COLORINGS = (
    (False, False, "One color", "The body in one color, the way a CAD program shows it"),
    (False, True, "By kind of surface", "Flat, cylinder, cone, fillet, thread, turned, extruded, freeform: a color for each kind, "
                                        "with a legend that counts the faces"),
    (True, False, "Every face its own", "Every face in a color of its own, to see how the surfaces were split up"),
)


class Legend(QWidget):
    """What each color of the "by surface type" view means, with how many faces of each kind the result has. It sits
    over the 3D view's left edge and lets the mouse through."""

    ROW, SWATCH, PAD = 20, 11, theme.PAD

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.rows = []
        self.hide()

    def set_rows(self, rows):
        """rows: (name, (r, g, b) from 0 to 1, faces)."""
        rows = list(rows)
        if rows != self.rows:
            self.rows = rows
            self.resize(self.sizeHint())
            self.update()
        self.setVisible(bool(rows))

    def sizeHint(self):
        from PySide6.QtCore import QSize

        name, count = QFontMetrics(theme.font(12, MEDIUM)), QFontMetrics(theme.font(12))
        w = max([name.horizontalAdvance(r[0]) + count.horizontalAdvance(format_int(r[2])) for r in self.rows] or [0])
        head = QFontMetrics(theme.font(11, SEMIBOLD)).horizontalAdvance("SURFACE TYPE  FACES") + 14
        return QSize(max(self.PAD * 2 + self.SWATCH + 8 + w + 18, self.PAD * 2 + head),
                     self.PAD * 2 + self.ROW * len(self.rows) + 18)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(QPen(theme.STROKE, 1))
        p.setBrush(theme.with_alpha(theme.BG, 0.82))
        p.drawRoundedRect(r, theme.R_MED, theme.R_MED)
        x, y = self.PAD, self.PAD
        p.setFont(theme.font(11, SEMIBOLD))
        p.setPen(theme.TEXT_FAINT)
        p.drawText(QRectF(x, y, self.width() - 2 * x, 14), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                   "SURFACE TYPE")
        p.drawText(QRectF(x, y, self.width() - 2 * x, 14), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                   "FACES")
        y += 18
        for name, rgb, faces in self.rows:
            p.setPen(QPen(theme.ink(0.35), 1))
            p.setBrush(QColor.fromRgbF(*rgb))
            p.drawRoundedRect(QRectF(x, y + (self.ROW - self.SWATCH) / 2, self.SWATCH, self.SWATCH), 2.5, 2.5)
            p.setPen(theme.TEXT)
            p.setFont(theme.font(12, MEDIUM))
            row = QRectF(x + self.SWATCH + 8, y, self.width() - 2 * x - self.SWATCH - 8, self.ROW)
            p.drawText(row, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, name)
            p.setPen(theme.TEXT_DIM)
            p.setFont(theme.font(12))
            p.drawText(row, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, format_int(faces))
            y += self.ROW


class Placeholder(QWidget):
    """Centered message over the 3D view (reading, converting, failed, ...)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.icon = IconLabel("cube-transparent", theme.TEXT_FAINT, 30, weight=1.2)
        self.spinner = ThinProgress()
        self.spinner.setFixedWidth(160)
        self.title = Label("", 13, SEMIBOLD)
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.text = Label("", 12, color=theme.TEXT_DIM, wrap=True)
        self.text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.text.setFixedWidth(380)
        self.setLayout(vbox(None, hbox(None, self.icon, None), hbox(None, self.spinner, None), hbox(None, self.title, None),
                            hbox(None, self.text, None), None, spacing=theme.PAD))

    def show_state(self, icon=None, color=None, title="", text="", busy=False):
        self.icon.setVisible(icon is not None and not busy)
        if icon:
            self.icon.set(icon, color or theme.TEXT_FAINT)
        self.spinner.setVisible(busy)
        self.spinner.set_value(0, indeterminate=busy)
        self.title.setVisible(bool(title))
        self.title.setText(title)
        self.text.setVisible(bool(text))
        self.text.setText(text)
        self.show()


class JobPreview(QWidget):
    def __init__(self, model, settings, cache, parent=None):
        super().__init__(parent)
        self.model = model
        self.settings = settings
        self.cache = cache
        self.job = None
        self.mode = "mesh"
        self.show_edges = True
        self.show_log = self.show_details = False
        self._tabs_key = None
        self._chips_key = None
        # what the rows of the cards below were last built from: they are built
        # again only when that changes, not on every progress update
        self._mesh_key = self._issues_key = self._log_key = None
        self._mesh_paths = (None, None)
        self.meshes = {}  # path -> PreviewMesh for the current job

        self.viewport = Viewport(self)
        self.viewport.reverse_zoom = bool(settings.reverseZoom)
        self.placeholder = Placeholder(self)
        self.legend = Legend(self)
        self.top = _Bar(True, self)
        self.bottom = _Bar(False, self)

        # --- top bar: tabs + view controls, then path / badges / split
        self.tab_area = TabScroller(32)
        self.tab_lay = self.tab_area.lay
        self.segment = Segmented(["Mesh", "STEP"])
        self.segment.changed.connect(lambda i: self.set_mode("result" if i else "mesh"))
        # (one named button for both ways to color the faces: as two bare icons beside each other nobody could tell them apart)
        self.colors_btn = GhostButton("Colors", "palette", checkable=True)
        self.colors_btn.setToolTip("Color the faces by their kind of surface, with a legend, or give every face its own color")
        self.colors_btn.setAccessibleName("Colors of the faces")
        self.colors_btn.clicked.connect(self._show_colors_menu)
        self.edges_btn = GhostButton(icon="cube", checkable=True)
        self.edges_btn.quiet = True
        self.edges_btn.setToolTip("Show edges")
        self.edges_btn.setChecked(True)
        self.edges_btn.toggled.connect(self._toggle_edges)
        self.reset_btn = GhostButton(icon="scope")
        self.reset_btn.setToolTip("Reset view (or double-click the view)")
        self.reset_btn.clicked.connect(self.viewport.reset_view)
        self.path = ElidedLabel("", 11, color=theme.TEXT_FAINT, mode=Qt.TextElideMode.ElideLeft)
        self.check_pill = Pill()
        self.mesh_pill = Pill()
        self.export_pill = Pill()
        self.split_btn = GhostButton("Split to parts", "split", checkable=True)
        self.split_btn.setFont(theme.font(12, MEDIUM))
        self.split_btn.clicked.connect(self._toggle_split)
        row1 = hbox(self.tab_area, self.segment, self.colors_btn, self.edges_btn, self.reset_btn)
        row1.setStretch(0, 1)
        row2 = hbox(self.path, self.mesh_pill, self.check_pill, self.export_pill, self.split_btn)
        row2.setStretch(0, 1)
        self.top.setLayout(vbox(row1, row2, margins=theme.EDGES))

        # --- bottom bar: mesh check / error, issues, log, stats and buttons
        self.mesh_card = Card()
        self.mesh_rows = vbox(spacing=theme.TIGHT)
        self.mesh_card.lay.addLayout(self.mesh_rows)
        self.merge_btn = GhostButton("Merge Overlapping Pieces", "stack", checkable=True)
        self.merge_btn.setFont(theme.font(12, MEDIUM))
        self.merge_btn.clicked.connect(self._toggle_merge)
        self.touch_btn = GhostButton("Merge Touching Parts", "split", checkable=True)
        self.touch_btn.setFont(theme.font(12, MEDIUM))
        self.touch_btn.clicked.connect(self._toggle_touching)
        self.unit_btn = GhostButton("Change Unit…")
        self.unit_btn.setFont(theme.font(12, MEDIUM))
        self.unit_btn.setToolTip("Say which unit this file was made in. The answer counts for this file alone.")
        self.unit_btn.clicked.connect(lambda: self.model.ask_unit_again(self.job))
        self.fixed_btn = GhostButton("Save Fixed Mesh…", "import")
        self.fixed_btn.setFont(theme.font(12, MEDIUM))
        self.fixed_btn.setToolTip("Save the checked and fixed mesh as an STL or 3MF file, for example for your slicer")
        self.fixed_btn.clicked.connect(self._save_fixed)
        self.mesh_buttons = hbox(None, self.unit_btn, self.touch_btn, self.merge_btn, self.fixed_btn)
        self.mesh_card.lay.addLayout(self.mesh_buttons)
        self._saving_fixed = None  # job whose fixed mesh is being saved
        self.error_card = Card()
        self.error_title = Label("", 12, SEMIBOLD, wrap=True)
        self.error_reason = Label("", 12, color=theme.TEXT_DIM, wrap=True)
        self.report_btn2 = GhostButton("Save Report…", "doc")
        self.report_btn2.setFont(theme.font(12, MEDIUM))
        self.report_btn2.setToolTip("Save a text file about this problem that you can send to the developer")
        self.report_btn2.clicked.connect(self._save_report)
        err_head = hbox(IconLabel("x-octagon", theme.BAD, 13), self.error_title)
        err_head.setStretch(1, 1)
        self.error_card.lay.addLayout(err_head)
        self.error_card.lay.addWidget(self.error_reason)
        self.error_card.lay.addLayout(hbox(None, self.report_btn2))
        # two versions to choose from (no method followed the mesh everywhere)
        # the engine takes the file for a sculpted shape while it is on CAD
        self.hint_card = Card()
        self.hint_text = Label("", 12, SEMIBOLD, wrap=True)
        self.hint_btn = GhostButton("Use Smooth", "drop")
        self.hint_btn.setFont(theme.font(12, MEDIUM))
        self.hint_btn.clicked.connect(lambda: self.model.set_preset_choice(
            self.job, None if self.job.preset_choice else "smooth"))
        self.hint_close = GhostButton(icon="x")
        self.hint_close.setToolTip("Don't show this again for this file")
        self.hint_close.setAccessibleName("Dismiss")
        self.hint_close.clicked.connect(lambda: self.model.dismiss_hint(self.job))
        hint_row = hbox(IconLabel("info", theme.accent(), 13), self.hint_text, self.hint_btn, self.hint_close)
        hint_row.setStretch(1, 1)
        self.hint_card.lay.addLayout(hint_row)
        self.choice_card = Card()
        self.choice_title = Label("Two versions were made", 12, SEMIBOLD)
        self.choice_text = Label("", 12, color=theme.TEXT_DIM, wrap=True)
        self.closest_btn = GhostButton("Closest to the mesh", "scope", checkable=True)
        self.valid_btn = GhostButton("Valid solid", "check-circle", checkable=True)
        for b, alt in ((self.closest_btn, False), (self.valid_btn, True)):
            b.setFont(theme.font(12, MEDIUM))
            b.clicked.connect(lambda _=False, a=alt: self._choose_version(a))
        choice_head = hbox(IconLabel("split", theme.WARN, 13), self.choice_title)
        choice_head.setStretch(1, 1)
        self.choice_card.lay.addLayout(choice_head)
        self.choice_card.lay.addWidget(self.choice_text)
        self.choice_card.lay.addLayout(hbox(None, self.closest_btn, self.valid_btn))
        self.issues = Card()
        self.log_card = Card(spacing=0)
        self.log_scroll = QScrollArea()
        self.log_scroll.setWidgetResizable(True)
        self.log_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.log_body = QWidget()
        self.log_lay = QVBoxLayout(self.log_body)
        self.log_lay.setContentsMargins(0, 0, 0, 0)
        self.log_lay.setSpacing(theme.TIGHT)
        self.log_scroll.setWidget(self.log_body)
        self.log_card.lay.addWidget(self.log_scroll)
        self.log_card.setFixedHeight(150)
        self.first_warning = None
        self.chips = ChipRow()
        self.log_btn = GhostButton(icon="text-left")
        self.log_btn.setToolTip("Show the conversion log")
        self.log_btn.clicked.connect(self._toggle_log)
        self.report_btn = GhostButton(icon="doc")
        self.report_btn.setToolTip("Save a report about this file that you can send to the developer")
        self.report_btn.clicked.connect(self._save_report)
        self.reveal_btn = GhostButton(system.REVEAL_LABEL, "folder")
        self.reveal_btn.clicked.connect(lambda: self.job and self.model.reveal_current(self.job))
        self.export_again_btn = GhostButton("Export Again…", "upload")
        self.export_again_btn.clicked.connect(self._export)
        # (quiet: the main button is the one in the right column, which exports them all)
        self.export_btn = GhostButton("Export This File…", "upload", tint="accent")
        self.export_btn.clicked.connect(self._export)
        self.result_buttons = hbox(None, self.log_btn, self.report_btn, self.reveal_btn, self.export_again_btn,
                                   self.export_btn)
        # (the figures beside the buttons, or in a line of their own where both don't fit: see _layout)
        self.figures = row = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        row.setSpacing(theme.GAP)
        row.addWidget(self.chips, 1)
        row.addLayout(self.result_buttons)
        # what the engine is doing, in both views: only the queue's row said so, and in a long queue it could be out of sight
        self.work = QWidget()
        self.work_text = ElidedLabel("", 12, MEDIUM)
        self.work_bar = ThinProgress()
        self.work.setLayout(vbox(self.work_text, self.work_bar, spacing=theme.TIGHT))
        self.bottom.setLayout(vbox(self.mesh_card, self.error_card, self.hint_card, self.choice_card, self.issues, self.log_card, self.work, row,
                                   margins=theme.EDGES))

        cache.loaded.connect(self._mesh_loaded)
        settings.changed.connect(self._setting_changed)

    # ------------------------------------------------------------------ layout

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._layout()

    def _layout(self):
        w, h = self.width(), self.height()
        self.viewport.setGeometry(0, 0, w, h)
        self.placeholder.setGeometry(0, 0, w, h)
        th = self.top.layout().sizeHint().height()
        self.top.setGeometry(0, 0, w, th)
        m = self.bottom.layout().contentsMargins()
        room = w - m.left() - m.right() - self.result_buttons.sizeHint().width() - self.figures.spacing()
        self.figures.setDirection(QBoxLayout.Direction.LeftToRight if self.chips.sizeHint().width() <= room
                                  else QBoxLayout.Direction.TopToBottom)
        bh = self.bottom.layout().heightForWidth(w) if self.bottom.layout().hasHeightForWidth() else self.bottom.layout().sizeHint().height()
        self.bottom.setGeometry(0, h - bh, w, bh)
        self.legend.move(theme.EDGE, th)
        self.legend.raise_()
        self.top.raise_()
        self.bottom.raise_()

    # ------------------------------------------------------------------ job

    def set_job(self, job):
        if self.job is job:
            return
        if self.job is not None:
            try:
                self.job.changed.disconnect(self.refresh)
            except (RuntimeError, TypeError):
                pass
        self.job = job
        self.meshes = {}
        self._tabs_key = None
        self._chips_key = None
        self._mesh_key = self._issues_key = self._log_key = None
        self.show_log = self.show_details = False
        self.show_edges = True
        self.edges_btn.blockSignals(True)
        self.edges_btn.setChecked(True)
        self.edges_btn.blockSignals(False)
        self._last_status = job.status if job else None
        self._last_part_preview = None
        self.mode = "result" if job is not None and job.status == JobStatus.DONE else "mesh"
        if job is not None:
            job.changed.connect(self.refresh)
        self.viewport.set_mesh(None, None)
        self.refresh()

    def set_mode(self, mode):
        if mode != self.mode:
            self.mode = mode
            self.refresh()

    def _part(self):
        return self.job.current_part if self.job else None

    def in_path(self):
        p = self._part()
        return (p.input_preview if p else None) or (self.job.input_preview if self.job else None)

    def out_path(self):
        j = self.job
        if j is None:
            return None
        if j.is_split:
            p = self._part()
            return _chosen_preview(p.result, p.output_preview) if p else None
        return _chosen_preview(j.result, j.output_preview)

    def base_result(self):
        """The result as the engine saved it (with any alternative)."""
        j = self.job
        if j is None:
            return None
        if j.is_split:
            p = self._part()
            return p.result if p else None
        return j.result

    def shown_result(self):
        """The version the user picked."""
        r = self.base_result()
        return r.chosen if r is not None else None

    def refresh(self):
        j = self.job
        if j is None:
            return
        # switch to the STEP view when the file (or a part of it) is ready
        if j.status != self._last_status:
            if j.status == JobStatus.DONE:
                self.mode = "result"
            self._last_status = j.status
        pp = self._part().output_preview if self._part() else None
        if pp != self._last_part_preview:
            if pp and j.status == JobStatus.CONVERTING:
                self.mode = "result"
            self._last_part_preview = pp
        self.segment.set_index(1 if self.mode == "result" else 0)
        result_mode = self.mode == "result"
        self.colors_btn.setVisible(result_mode)
        self.edges_btn.setVisible(result_mode)
        self.colors_btn.setChecked(self.settings.colorFaces or self.settings.colorByType)
        self._refresh_tabs()
        self._refresh_badges()
        self._refresh_bottom()
        self._refresh_meshes()
        self._layout()
        # rows just added to a card are shown a moment later (Qt shows new
        # children of a visible widget from the event loop); size again then
        QTimer.singleShot(0, self._layout)

    def _setting_changed(self, key):
        if key == "reverseZoom":
            self.viewport.reverse_zoom = bool(self.settings.reverseZoom)
        if key in ("colorFaces", "colorByType", "accent", "unit", "plateLayout", "preset"):
            self.build_anew()

    def build_anew(self):
        """After a setting or the theme changed: the tabs, figures and rows are made again, not only looked at."""
        self._chips_key = None
        self._tabs_key = None
        self._mesh_key = self._issues_key = self._log_key = None
        self.refresh()

    # tabs
    def _refresh_tabs(self):
        j = self.job
        if j.is_split:
            key = ("split", j.selected_part, tuple((p.name, self._tab_icon(p), self._tab_color(p).name(), p.exported_path)
                                                   for p in j.part_list), theme.accent().name())
        else:
            key = ("one", j.file_name, j.can_split, len(j.part_list), theme.accent().name())
        if key == self._tabs_key:
            return
        self._tabs_key = key
        had_focus = any(self.tab_lay.itemAt(k).widget() is not None and self.tab_lay.itemAt(k).widget().hasFocus()
                        for k in range(self.tab_lay.count()))
        clear_layout(self.tab_lay)
        if j.is_split:
            for i, p in enumerate(j.part_list):
                t = FileTab(p.name, self._tab_icon(p), self._tab_color(p), i == j.selected_part, max_width=170)
                tip = f"{p.name} · {format_int(p.triangles)} triangles"
                if p.exported_path:
                    tip += f" → {os.path.basename(p.exported_path)}"
                t.setToolTip(tip)
                t.clicked.connect(lambda _=False, k=i: self._select_part(k))
                self.tab_lay.addWidget(t)
        else:
            n = len(j.part_list)
            t = FileTab(j.file_name, "stack" if j.can_split else "doc", theme.TEXT_DIM, True,
                        badge=f"{n} parts" if j.can_split else None, alone=True)
            t.setToolTip(f"This 3MF has {n} parts, saved together in one STEP file." if j.can_split else j.file_name)
            self.tab_lay.addWidget(t)
        # (they come after the arrow on their left for the Tab key too; the one chosen by key keeps the focus)
        before = self.tab_area.back
        for k in range(self.tab_lay.count()):
            t = self.tab_lay.itemAt(k).widget()
            QWidget.setTabOrder(before, t)
            before = t
            if had_focus and t.selected:
                t.setFocus(Qt.FocusReason.TabFocusReason)
        self.tab_lay.addStretch(1)
        if j.is_split and 0 <= j.selected_part < self.tab_lay.count() - 1:
            w = self.tab_lay.itemAt(j.selected_part).widget()
            if w is not None:
                self.tab_area.show_widget(w)

    def _select_part(self, k):
        if self.job is not None and k != self.job.selected_part:
            self.job.selected_part = k
            self.job.touch()

    def _tab_icon(self, p):
        if p.result is not None:
            return "exclamation-circle" if p.result.chosen.has_issues else "check-circle"
        if self.job.status in (JobStatus.CONVERTING, JobStatus.QUEUED):
            return "clock"
        return "cube"

    def _tab_color(self, p):
        r = p.result.chosen if p.result is not None else None
        if r is not None:
            return theme.BAD if r.has_errors else (theme.WARN if r.has_issues else theme.GOOD)
        return theme.TEXT_DIM

    def _unit(self):
        return result_unit(self.job, self.settings)

    def _fit_line(self, r):
        if r.fidelity is None:
            return ""
        return "\nCompared with the mesh: " + r.fidelity.summary(self._unit()) + "." + r.fidelity.trouble()

    # badges
    def _refresh_badges(self):
        j = self.job
        self.path.setText(j.path)
        r = self.shown_result()
        pill = self.check_pill
        if r is None:
            pill.hide()
        elif r.has_errors:
            pill.set("Problem found", theme.BAD, "x")
            pill.setToolTip(repair_note(r) + "\n".join(c.message for c in r.checks) + self._fit_line(r))
            pill.show()
        elif r.checks:
            n = len(r.checks)
            pill.set("1 thing to check" if n == 1 else f"{n} things to check", theme.WARN, "exclamation")
            pill.setToolTip(repair_note(r) + "\n".join(c.message for c in r.checks) + self._fit_line(r))
            pill.show()
        elif r.off_mesh:
            pill.set("Doesn't match the mesh everywhere", theme.WARN, "exclamation")
            if r.fidelity.reasons:
                # (the engine says why: the figures alone can look close, as when a repair moved the mesh)
                pill.setToolTip("The shape was compared with the mesh: " + r.fidelity.summary(self._unit())
                                + "." + r.fidelity.trouble().replace(" But ", "\nBut ", 1))
            else:
                pill.setToolTip("The shape was compared with the mesh: " + r.fidelity.summary(self._unit())
                                + ".\nNo method followed it closely everywhere; this is the closest result. "
                                  "The other preset may do better.")
            pill.show()
        elif r.faceted:
            pill.set("Saved as flat faces", theme.accent(), "info")
            pill.setToolTip(FACETED_TIP + self._fit_line(r))
            pill.show()
        elif r.checked and r.repaired:
            pill.set("Repaired automatically", theme.GOOD, "check")
            pill.setToolTip(REPAIRED_TIP + self._fit_line(r))
            pill.show()
        elif r.checked:
            pill.set("File checked", theme.GOOD, "check")
            pill.setToolTip("The STEP file was read back and checked: it is a valid solid with the mesh's volume."
                            + self._fit_line(r))
            pill.show()
        elif r.valid is not None:
            pill.set("Valid solid" if r.valid else "Has small errors", theme.GOOD if r.valid else theme.WARN,
                     "check" if r.valid else "exclamation")
            pill.setToolTip("")
            pill.show()
        else:
            pill.hide()
        mc = j.mesh_check
        if mc is not None and self.mode == "mesh":
            color, icon = MESH_PILL.get(mc.status, ("TEXT_DIM", "info"))
            self.mesh_pill.set(mc.title, theme.color_of(color), icon)
            self.mesh_pill.setToolTip(mesh_summary(mc))
            self.mesh_pill.show()
        else:
            self.mesh_pill.hide()
        done = j.status == JobStatus.DONE and bool(j.result_files)
        some = len(j.exported_files)
        if done and j.is_split and some and not j.is_exported:
            self.export_pill.set(f"{some} of {len(j.result_files)} exported", theme.TEXT_DIM, "clock")
            self.export_pill.setToolTip("Saved so far:\n" + "\n".join(j.exported_files)
                                        + "\nPress Export to save the others.")
            self.export_pill.show()
        elif done and j.is_exported:
            self.export_pill.set("Exported", theme.TEXT_DIM, "upload")
            self.export_pill.setToolTip("Saved to:\n" + "\n".join(j.exported_files))
            self.export_pill.show()
        elif done:
            self.export_pill.set("Not exported yet", theme.TEXT_DIM, "clock")
            self.export_pill.setToolTip(f"The STEP {'files are' if j.is_split else 'file is'} ready. "
                                        "Look it over, then press Export to save it.")
            self.export_pill.show()
        else:
            self.export_pill.hide()
        show_split = j.can_split and self.model.split_available
        self.split_btn.setVisible(show_split)
        if show_split:
            self.split_btn.setChecked(j.split)
            self.split_btn.setEnabled(not (j.status.is_busy or j.status == JobStatus.QUEUED))
            self.split_btn.setToolTip(
                "Each part of this 3MF becomes its own STEP file. Click to put all parts in one STEP file instead."
                if j.split else "Click to save each part of this 3MF as its own STEP file, like “Split to parts” in the slicer.")

    def _toggle_merge(self):
        if self.job is not None:
            self.model.set_merge_overlaps(self.job, self.merge_btn.isChecked())
            self.merge_btn.setChecked(self.job.merge_overlaps)

    def _toggle_touching(self):
        if self.job is not None:
            self.model.set_touching_choice(self.job, "merge" if self.touch_btn.isChecked() else "split")
            self.touch_btn.setChecked(self.job.touching_choice == "merge")

    def _save_fixed(self):
        j = self.job
        win = self.window()
        if j is None or self._saving_fixed is not None or not hasattr(win, "save_fixed_mesh"):
            return

        def done(err, path):
            self._saving_fixed = None
            if not err:
                j.saved_fixed_mesh = path
            self.refresh()
        self._saving_fixed = j
        if not win.save_fixed_mesh(j, done):
            self._saving_fixed = None
        self.refresh()

    def _save_report(self):
        win = self.window()
        if self.job is not None and hasattr(win, "save_report"):
            win.save_report(self.job)

    def _early_part(self):
        """The index of the part on screen, when it is finished while other
        parts of its 3MF are still converting (it can be exported on its own)."""
        j = self.job
        p = self._part()
        if j is not None and p is not None and j.status == JobStatus.CONVERTING and p.output_path:
            return j.selected_part
        return None

    def _export(self):
        if self.job is not None:
            self.model.request_export([self.job], self._early_part())

    def _toggle_split(self):
        if self.job is not None:
            self.model.set_split(self.job, self.split_btn.isChecked())
            self.split_btn.setChecked(self.job.split)

    def colors_menu(self):
        """The ways to color the faces, one of them on."""
        m, s = QMenu(self), self.settings
        m.setToolTipsVisible(True)
        group = QActionGroup(m)
        now = (s.colorFaces and not s.colorByType, s.colorByType)
        for own, kind, name, tip in COLORINGS:
            a = m.addAction(name)
            a.setToolTip(tip)
            a.setCheckable(True)
            a.setChecked((own, kind) == now)
            a.triggered.connect(lambda _=False, o=own, k=kind: self.set_coloring(o, k))
            group.addAction(a)
        return m

    def _show_colors_menu(self):
        self.colors_menu().exec(self.colors_btn.mapToGlobal(self.colors_btn.rect().bottomLeft()))
        # (the click itself flipped the button: it shows whether a coloring is on)
        self.colors_btn.setChecked(self.settings.colorFaces or self.settings.colorByType)

    def set_coloring(self, own, kind):
        self.settings.colorFaces = own
        self.settings.colorByType = kind

    def _toggle_edges(self, on):
        self.show_edges = on
        self._refresh_meshes()

    def _toggle_log(self):
        self.show_log = not self.show_log
        self.refresh()
        if self.show_log:
            QTimer.singleShot(0, self._to_the_first_warning)        # (once the lines have their places)

    def _to_the_first_warning(self):
        """The number on the button counts the warnings, and they stand below all the engine's lines: the log opens there."""
        if self.first_warning is not None:
            self.log_scroll.verticalScrollBar().setValue(self.first_warning.y())

    def _toggle_details(self):
        self.show_details = not self.show_details
        self.refresh()

    def _log_lines(self, lines, color):
        """Puts them in the log; the first one's label, or None."""
        first = self.log_lay.count()
        for line in lines:
            lab = Label(line, 11, color=color, mono=True, wrap=True)
            lab.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            self.log_lay.addWidget(lab)
        return self.log_lay.itemAt(first).widget() if lines else None

    # bottom
    def _refresh_mesh_card(self):
        j = self.job
        mc = j.mesh_check
        show = (self.mode == "mesh" and mc is not None and (mc.issues or mc.problems or j.merge_error)
                and j.status != JobStatus.INSPECTING)
        self.mesh_card.setVisible(bool(show))
        if not show:
            return
        key = (tuple((i.status, i.part, i.problem, i.result) for i in mc.issues), j.merge_error, mc.ready,
               mc.fixed_anything, tuple(mc.problems))
        if key != self._mesh_key:
            self._mesh_key = key
            self._build_mesh_rows(j, mc)
        busy = j.status.is_busy or j.status == JobStatus.QUEUED
        self.merge_btn.setVisible(mc.has_overlaps or j.merge_overlaps)
        self.merge_btn.setChecked(j.merge_overlaps)
        self.merge_btn.setEnabled(not busy)
        self.merge_btn.setToolTip(
            "The overlapping pieces are joined. Click to keep them separate again."
            if j.merge_overlaps else
            "Join the pieces that overlap each other into one solid (the file is read again). Pieces that "
            "overlap on purpose, like parts of an assembly, are better kept separate.")
        self.touch_btn.setVisible(bool(j.touching))
        self.touch_btn.setChecked(j.touching_choice == "merge")
        self.touch_btn.setEnabled(not busy)
        self.touch_btn.setToolTip(
            "The touching parts are merged. Click to keep them as separate parts again."
            if j.touching_choice == "merge" else
            "Merge the parts that touch each other into one solid (the file is read again).")
        self.unit_btn.setVisible(self.model.unit_can_change(j))
        self.unit_btn.setEnabled(not busy)
        saving = self._saving_fixed is j
        self.fixed_btn.setVisible(mc.fixed_anything or j.merge_overlaps or j.touching_choice == "merge")
        self.fixed_btn.setEnabled(not saving and j.readable and j.status != JobStatus.INSPECTING)
        self.fixed_btn.setText("Saving…" if saving else ("Saved ✓  Save Again…" if j.saved_fixed_mesh
                                                          else "Save Fixed Mesh…"))

    def _build_mesh_rows(self, j, mc):
        clear_layout(self.mesh_rows)
        for i in mc.issues:
            icon, color = ISSUE_ICONS.get(i.status, ("info", "TEXT_DIM"))
            ic = IconLabel(icon, theme.color_of(color), 12, line=16)
            where = f"{html.escape(i.part)}: " if i.part else ""
            problem = html.escape(i.problem[:1].upper() + i.problem[1:])
            t = Label(f"{where}{problem}. <span style='color:{theme.css(theme.TEXT_DIM)}'>{html.escape(i.result)}</span>",
                      11.5, wrap=True)
            t.setTextFormat(Qt.TextFormat.RichText)
            row = hbox(ic, t)
            row.setStretch(1, 1)
            row.setAlignment(ic, Qt.AlignmentFlag.AlignTop)
            self.mesh_rows.addLayout(row)
        if j.merge_error:
            self.mesh_rows.addWidget(Label(f"Merging the overlapping pieces didn't work: {j.merge_error}", 12,
                                           color=theme.WARN, wrap=True))
        if mc.ready is not None and (mc.fixed_anything or mc.problems):
            if mc.ready:
                text, color = "Checked again after fixing: ready to convert.", theme.GOOD
            else:
                text, color = "Checked again after fixing: " + "; ".join(mc.problems) + ".", theme.WARN
            self.mesh_rows.addWidget(Label(text, 11, SEMIBOLD, color=color, wrap=True))

    def _refresh_error_card(self):
        j = self.job
        show = j.status == JobStatus.FAILED and bool(j.error) and j.readable
        self.error_card.setVisible(show)
        if show:
            self.error_title.setText(j.error)
            self.error_reason.setText(j.error_reason or "")
            self.error_reason.setVisible(bool(j.error_reason))

    def _refresh_bottom(self):
        j = self.job
        r = self.shown_result()
        self._refresh_mesh_card()
        self._refresh_error_card()
        self._refresh_hint_card()
        self._refresh_choice_card()
        if r is not None and r.checks and self.mode == "result":
            key = tuple((c.is_error, c.message) for c in r.checks)
            if key != self._issues_key:
                self._issues_key = key
                clear_layout(self.issues.lay)
                for c in r.checks:
                    ic = IconLabel("x-octagon" if c.is_error else "warning", theme.BAD if c.is_error else theme.WARN, 12, line=16)
                    t = Label(c.message, 12, wrap=True)
                    row = hbox(ic, t)
                    row.setStretch(1, 1)
                    row.setAlignment(ic, Qt.AlignmentFlag.AlignTop)
                    self.issues.lay.addLayout(row)
            self.issues.show()
        else:
            self.issues.hide()
        has_log = bool(j.log or j.warnings)
        self.log_btn.setVisible(has_log)
        trouble = (j.status == JobStatus.FAILED or bool(j.warnings) or (r is not None and r.has_issues)
                   or (j.mesh_check is not None and j.mesh_check.ready is False))
        self.report_btn.setVisible(trouble and not self.error_card.isVisibleTo(self))
        self.log_btn.setText(str(len(j.warnings)) if j.warnings else "")
        self.log_btn.tint = "WARN" if j.warnings else None
        if self.show_log and has_log:
            key = (tuple(j.log), tuple(j.warnings), self.show_details)
            if key != self._log_key:
                self._log_key = key
                clear_layout(self.log_lay)
                own = [line for line in j.log if getattr(line, "own", False)]
                self._log_lines([line for line in j.log if not getattr(line, "own", False)], theme.TEXT_DIM)
                self.first_warning = self._log_lines(["⚠ " + w for w in j.warnings], theme.WARN)
                if own:
                    # (figures like "TIER1 4 of our surfaces": of use to whoever reads a report, and a wall of code words to anybody else)
                    fold = GhostButton("Details for a report", "chevron-down" if self.show_details else "chevron-right")
                    fold.setToolTip("The engine's own figures. Save Report includes them, open or closed.")
                    fold.clicked.connect(self._toggle_details)
                    self.log_lay.addWidget(fold)
                    if self.show_details:
                        self._log_lines(own, theme.TEXT_DIM)
                self.log_lay.addStretch(1)
            self.log_card.show()
        else:
            self.log_card.hide()
        done = j.status == JobStatus.DONE and bool(j.result_files)
        early = self._early_part()
        if early is not None:
            # this part is finished while others still convert: it can be saved now
            saved = bool(j.part_list[early].exported_path)
            self.reveal_btn.setVisible(saved)
            self.reveal_btn.setToolTip(f"Show this part's exported STEP file in {system.FILE_MANAGER}")
            self.export_again_btn.setVisible(saved)
            self.export_again_btn.setToolTip("Save this part's STEP file somewhere else, or under another name")
            self.export_btn.setVisible(not saved)
            self.export_btn.setText("Export This Part…")
            self.export_btn.setToolTip("This part is finished: save its STEP file now, while the other parts convert")
        else:
            self.reveal_btn.setVisible(j.status == JobStatus.DONE and bool(j.exported_files))
            self.reveal_btn.setToolTip(f"Show this part's exported STEP file in {system.FILE_MANAGER}" if j.is_split
                                       else f"Show the exported STEP file in {system.FILE_MANAGER}")
            self.export_again_btn.setVisible(done and j.is_exported)
            self.export_again_btn.setToolTip(f"Save the STEP {'files' if j.is_split else 'file'} somewhere else, or under another name")
            self.export_btn.setVisible(done and not j.is_exported)
            n = len(j.pending_files())
            self.export_btn.setText(f"Export {n} File{'' if n == 1 else 's'}…" if j.is_split else "Export This File…")
            self.export_btn.setToolTip(f"Choose where to save the STEP {'files' if j.is_split else 'file'} ({system.MOD}+E)")
        self.export_btn.updateGeometry()
        self._refresh_chips()
        # (where there is nothing to look at yet, the middle of the view says it)
        self.work.setVisible(j.status == JobStatus.CONVERTING and (self.mode == "mesh" or bool(self.out_path())))
        self.work_text.setText(f"Converting · {j.stage}" if j.stage else "Converting")
        self.work_bar.set_value(j.progress)

    def _refresh_hint_card(self):
        """Smooth may suit this file better; or, once taken, that it goes with Smooth."""
        j = self.job
        hint = self.model.hint_smooth(j)
        taken = own_preset(j, self.settings) == "smooth" and not j.hint_dismissed
        self.hint_card.setVisible(hint or taken)
        busy = j.status == JobStatus.CONVERTING
        if hint:
            self.hint_text.setText("This looks like a sculpture or a rough scan: Smooth may suit it better.")
            self.hint_btn.setText("Stop and Use Smooth" if busy else "Use Smooth")
            self.hint_btn.set_icon_name("drop")
            self.hint_btn.setToolTip("Converts this one file with Smooth. On a shape without clear flats and holes, CAD can take hours. "
                                     "The other files keep the preset on the right.")
        elif taken:
            done = j.status == JobStatus.DONE
            self.hint_text.setText("This file was converted with Smooth, as you chose for it." if done else
                                   "This file is converted with Smooth.")
            self.hint_btn.setText("Stop and Use CAD" if busy else "Convert Again with CAD" if done else "Use CAD")
            self.hint_btn.set_icon_name("cube-transparent")
            self.hint_btn.setToolTip("Converts this file with the preset on the right again, like the others.")

    def _refresh_choice_card(self):
        base = self.base_result()
        if base is None or base.alternative is None or self.mode != "result":
            self.choice_card.hide()
            return
        unit = self._unit()

        def about(r):
            fit = r.fidelity.summary(unit) if r.fidelity is not None else "not measured"
            return ("a valid solid" if r.valid is True and not r.has_errors else "has errors that some programs "
                    "may not open") + f"; compared with the mesh: {fit}"

        self.choice_text.setText(
            "No method made a shape that follows the mesh everywhere, so both are kept for you to pick.\n"
            f"• Closest to the mesh: {about(base)}.\n"
            f"• Valid solid: {about(base.alternative)}.\n"
            "The one you pick is shown here and exported."
            + (" It was already exported: export again to save this one." if self.job.is_exported else ""))
        self.closest_btn.setChecked(not base.use_alternative)
        self.valid_btn.setChecked(base.use_alternative)
        self.choice_card.show()

    def _choose_version(self, alt):
        base = self.base_result()
        if base is not None and base.alternative is not None:
            base.use_alternative = alt
            self._chips_key = None
            self._tabs_key = None
            self.job.touch()

    def _refresh_chips(self):
        j = self.job
        p = self._part()
        r = self.shown_result()
        chips = []
        tri = p.triangles if p else j.triangles
        if tri is not None:
            chips.append(("Triangles", format_int(tri)))
        bb = (p.bbox_size if p else None) or j.bbox_size
        if bb and len(bb) == 3:
            chips.append(("Size", " × ".join(f"{v:.0f}" if v >= 100 else f"{v:.3g}" for v in bb) + " "
                          + shown_unit(j, self.settings)))
        if r is not None:
            # (the result's own figures first: the last ones are left out where the window is narrow)
            n, bodies = (r.solids, "Solid") if r.solids > 0 else (r.shells, "Shell")
            chips = [("Faces", format_int(r.faces)), (bodies if n == 1 else bodies + "s", str(n)),
                     *chips[1:], ("STEP file", format_bytes(r.file_size)), ("Time", format_time(r.seconds)),
                     ("Preset", r.preset_title), *chips[:1]]
        key = tuple(chips)
        if key == self._chips_key:
            return
        self._chips_key = key
        self.chips.set_chips(chips)

    # meshes
    def _refresh_meshes(self):
        a, b = self.in_path(), self.out_path()
        for path in (a, b):
            if path and path not in self.meshes:
                m = self.cache.get(path)
                if m is not None:
                    self.meshes[path] = m
                else:
                    self.cache.request(path)
        result_mode = self.mode == "result"
        path = b if result_mode else a
        mesh = self.meshes.get(path) if path else None
        by_type = result_mode and self.settings.colorByType
        self.viewport.set_style(result_mode and self.settings.colorFaces and not by_type,
                                result_mode and self.show_edges, STEP_TINT if result_mode else MESH_TINT, by_type)
        # (a preview made by an older engine doesn't name the kinds: no legend, and the view stays one color)
        self.legend.set_rows(mesh.legend() if by_type and mesh is not None else [])
        self.viewport.set_mesh(mesh, f"{self.mode}-{path}" if mesh is not None else None)
        self._refresh_placeholder(mesh is not None)

    def _mesh_loaded(self, path, mesh):
        if mesh is not None and path in (self.in_path(), self.out_path()):
            self.meshes[path] = mesh
            self._refresh_meshes()

    def _refresh_placeholder(self, has_mesh):
        j = self.job
        ph = self.placeholder
        if has_mesh:
            ph.hide()
            return
        if self.mode == "result":
            if j.status in (JobStatus.CONVERTING, JobStatus.QUEUED):
                ph.show_state(busy=True, text=j.stage or "Waiting…")
            elif j.status == JobStatus.FAILED:
                # the details are in the card below
                ph.show_state("x-octagon-line", theme.BAD, text="Conversion failed" if j.readable else
                              (j.error or "Conversion failed"))
            elif j.status == JobStatus.DONE and j.is_split:
                ph.show_state("warning-line", theme.WARN, text="This part couldn't be converted")
            elif j.status == JobStatus.DONE and self.out_path():
                ph.show_state(busy=True, text="Loading the preview…")
            else:
                ph.show_state("cube-transparent", theme.TEXT_FAINT, text="Convert to see the STEP result")
        elif j.status == JobStatus.INSPECTING:
            ph.show_state(busy=True, title="Checking the mesh", text=(j.stage + "…") if j.stage else "Reading the file…")
        elif not j.readable:
            ph.show_state("warning-line", theme.BAD, title="This file can't be read", text=j.error or "")
        elif self.in_path():
            ph.show_state(busy=True, text="Loading the preview…")
        else:
            ph.hide()
        self.placeholder.lower()
        self.viewport.lower()


class PreviewPanel(QWidget):
    def __init__(self, model, settings, parent=None):
        super().__init__(parent)
        self.model = model
        self.cache = MeshCache()
        self.empty = EmptyPreview()
        self.preview = JobPreview(model, settings, self.cache)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.empty)
        lay.addWidget(self.preview)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        model.selection_changed.connect(self.refresh)
        model.jobs_changed.connect(self.refresh)
        self.refresh()

    def refresh(self):
        job = self.model.selected_job
        self.empty.setVisible(job is None)
        self.preview.setVisible(job is not None)
        self.preview.set_job(job)

    @property
    def viewport(self):
        return self.preview.viewport
