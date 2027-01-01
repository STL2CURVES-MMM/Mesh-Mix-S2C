"""Left column: brand, drop area, the queue of files."""
from PySide6.QtCore import QLocale, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import QMenu, QScrollArea, QVBoxLayout, QWidget

from . import icons, system, theme
from .model import JobStatus, own_preset
from .settings import preset_title
from .theme import BOLD, MEDIUM, SEMIBOLD
from .widgets import (Card, Clickable, ElidedLabel, GhostButton, IconButton, IconLabel, Label,
                      SectionLabel, ThinProgress, brand_mark, discard, hbox, vbox)

NOTE_MS = 15000     # how long the line under the drop area stays, in milliseconds


def format_int(n):
    return QLocale().toString(int(n))


def format_bytes(n):
    """Like the Mac's file-size formatter (1 KB = 1000 bytes)."""
    n = int(n or 0)
    if n < 1000:
        return f"{n} bytes"
    loc = QLocale()
    for unit, div, digits in (("KB", 1e3, 0), ("MB", 1e6, 1), ("GB", 1e9, 2)):
        if n < div * 1000 or unit == "GB":
            return f"{loc.toString(n / div, 'f', digits)} {unit}"
    return f"{n} bytes"


def format_time(seconds):
    """1.5 s, 12 s, 3 min 20 s, 2 h 2 min."""
    if round(seconds, 1) < 10:
        return f"{seconds:.1f} s"
    s = round(seconds)
    if s < 60:
        return f"{s} s"
    if s < 3600:
        return f"{s // 60} min {s % 60} s"
    m = round(s / 60)
    return f"{m // 60} h {m % 60} min"


class BrandHeader(QWidget):
    update_clicked = Signal()
    settings_clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        title = Label("Mesh Mix-S2C", 16, BOLD)
        sub = Label("STL, 3MF, OBJ → STEP", 11, color=theme.TEXT_DIM)
        self.update_button = IconButton("update", "Check for updates", size=26)
        self.update_button.clicked.connect(self.update_clicked)
        # (Settings, with the theme and accent, is otherwise only in the File menu, where
        # testers of 2.0.0-test.2 didn't find it)
        self.settings_button = IconButton("gear", "Settings: theme, accent color, updates", size=26)
        self.settings_button.clicked.connect(self.settings_clicked)
        self.badge = False
        lay = hbox(brand_mark(), vbox(title, sub, spacing=2), None, self.settings_button, self.update_button)
        lay.setContentsMargins(0, 0, 0, 2)
        self.setLayout(lay)

    def set_update_available(self, version, can_install=True):
        self.badge = bool(version)
        self.update_button.setToolTip(f"Version {version} is available" + (": click to install" if can_install else "")
                                      if version else "Check for updates")
        self.update_button.color = theme.accent() if version else None
        self.update_button.update()
        self.update()

    def paintEvent(self, e):
        super().paintEvent(e)
        if self.badge:
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            g = self.update_button.geometry()
            p.setPen(QPen(theme.PANEL, 2))
            p.setBrush(theme.accent())
            p.drawEllipse(QRectF(g.right() - 6, g.top() - 1, 8, 8))


class UpdateBanner(Clickable):
    """"Version X is available" note under the brand (shown after the quiet
    check at launch finds a newer version)."""

    def __init__(self, parent=None):
        super().__init__(parent, vertical=False, spacing=theme.PAD)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.icon = IconLabel("update", theme.accent(), 18, weight=1.8)
        self.title = Label("", 12, SEMIBOLD)
        self.sub = Label("Click to install. The app restarts by itself.", 11, color=theme.TEXT_DIM, wrap=True)
        self.lay.addWidget(self.icon)
        self.lay.addLayout(vbox(self.title, self.sub, spacing=2), 1)
        self.hide()

    def set_version(self, version, can_install=True):
        self.setVisible(bool(version))
        if version:
            self.sub.setText("Click to install. The app restarts by itself." if can_install else
                             "Click to see how to get it: this copy can't update itself.")
            self.title.setText(f"Version {version} is available")
            self.icon.set(color=theme.accent())
            self.set_highlighted(True, theme.accent())


class DropZone(Card):
    clicked = Signal()

    TALL, LOW = 100, 44

    def __init__(self, parent=None):
        super().__init__(parent, padding=0, radius=theme.R_BIG)
        self.targeted = False
        self.small = False      # one line, once there are files: the queue gets the room
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(self.TALL)
        self.setAccessibleName("Add files")
        self.setToolTip("Click to choose files or folders")

    def set_small(self, on):
        if on != self.small:
            self.small = on
            self.setFixedHeight(self.LOW if on else self.TALL)
            self.update()

    def set_targeted(self, on):
        self.targeted = on
        self.update()

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        a = theme.accent()
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        p.setBrush(theme.with_alpha(a, 0.08) if self.targeted else theme.CARD)
        pen = QPen(a if self.targeted else theme.STROKE_STRONG, 1.3)
        pen.setDashPattern([6 / 1.3, 5 / 1.3])
        p.setPen(pen)
        p.drawRoundedRect(r, theme.R_BIG, theme.R_BIG)
        if self.small:
            self._paint_line(p, a)
            return
        ic = icons.pixmap("arrow-down-circle" if self.targeted else "import", a if self.targeted else theme.TEXT_DIM, 24,
                          max(1.0, self.devicePixelRatioF()), 1.6)
        p.drawPixmap(int((self.width() - 24) / 2), 18, ic)
        p.setFont(theme.font(13, SEMIBOLD))
        p.setPen(theme.TEXT)
        p.drawText(QRectF(0, 48, self.width(), 18), Qt.AlignmentFlag.AlignCenter,
                   "Release to add" if self.targeted else "Drop files or folders here")
        p.setFont(theme.font(11))
        p.setPen(theme.TEXT_FAINT)
        p.drawText(QRectF(0, 68, self.width(), 16), Qt.AlignmentFlag.AlignCenter, "or click to browse · STL, 3MF, OBJ, PLY")

    def _paint_line(self, p, a):
        words = "Release to add" if self.targeted else "Drop more files, or click to browse"
        p.setFont(theme.font(12, MEDIUM))
        wide = QFontMetrics(p.font()).horizontalAdvance(words)
        x = (self.width() - wide - 24) / 2
        color = a if self.targeted else theme.TEXT_DIM
        p.drawPixmap(QPointF(x, (self.height() - 16) / 2), icons.pixmap("import", color, 16, max(1.0, self.devicePixelRatioF()), 1.8))
        p.setPen(theme.TEXT if self.targeted else theme.TEXT_DIM)
        p.drawText(QRectF(x + 24, 0, wide + 4, self.height()), Qt.AlignmentFlag.AlignVCenter, words)


def status_color(job):
    s = job.status
    if s == JobStatus.DONE:
        r = job.result
        if r is not None and r.has_errors:
            return theme.BAD
        if r is not None and r.has_issues:
            return theme.WARN
        return theme.GOOD
    if s == JobStatus.FAILED:
        return theme.BAD
    if s in (JobStatus.CONVERTING, JobStatus.INSPECTING):
        return theme.accent()
    if s == JobStatus.CANCELLED:
        return theme.TEXT_FAINT
    return theme.TEXT_DIM


def status_icon(job):
    s = job.status
    if s == JobStatus.DONE:
        return "exclamation-circle" if (job.result and job.result.has_issues) else "check-circle"
    return {JobStatus.FAILED: "x-octagon", JobStatus.CONVERTING: "gears", JobStatus.INSPECTING: "doc-search",
            JobStatus.QUEUED: "clock", JobStatus.CANCELLED: "stop-circle", JobStatus.READY: "cube"}[s]


def status_words(job):
    """What the row's icon stands for."""
    if job.status == JobStatus.DONE:
        r = job.result
        return "Converted, with a problem" if r and r.has_errors else "Converted, with something to check" if r and r.has_issues \
            else "Converted"
    if job.status == JobStatus.READY:
        return "Ready to convert"
    if job.status == JobStatus.FAILED:
        return "Couldn't be converted" if job.readable else "Couldn't be read"
    return job.status.title


def job_subtitle(job):
    if job.status == JobStatus.DONE and job.result is not None:
        r = job.result
        parts = f" · {len(job.part_list)} files" if job.is_split else ""
        state = "Ready to export · " if job.needs_export else ("Exported · " if job.is_exported else "")
        return f"{state}{r.preset_title}{parts} · {format_int(r.faces)} faces · {format_bytes(r.file_size)}"
    if job.triangles is not None:
        s = f"{format_int(job.triangles)} triangles"
        if job.can_split:
            n = len(job.part_list)
            s += f" · {n} parts → {f'{n} STEP files' if job.split else '1 STEP file'}"
        elif job.parts and job.parts > 1:
            s += f" · {job.parts} parts"
        elif job.bodies and job.bodies > 1:
            s += f" · {job.bodies} bodies"
        if job.open_shells:
            s += " · has holes"
        # (a waiting or a stopped file read just like a new one)
        return f"{job.status.title} · {s}" if job.status in (JobStatus.QUEUED, JobStatus.CANCELLED) else s
    if job.status == JobStatus.FAILED and not job.readable:
        return "Can't be read"
    return job.status.title


class FewLines(Label):
    """A text that wraps, on a few lines at most, with "…" where it goes on. (A long one was cut through its first and its last
    line; the tooltip and the card below the 3D view have it whole.)"""

    LINES = 3

    def __init__(self, size, color):
        super().__init__("", size, color=color, wrap=True)
        self.whole = ""
        self.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.setMaximumHeight(QFontMetrics(self.font()).lineSpacing() * self.LINES)

    def setText(self, text):
        self.whole = text
        self.setToolTip(text)
        self._fit()

    def _fit(self):
        # (a line loses up to a long word at its end)
        fm = QFontMetrics(self.font())
        room, flags = max(60, self.width()), int(Qt.TextFlag.TextWordWrap)
        words = self.whole.split(" ")
        text = self.whole
        while len(words) > 1 and fm.boundingRect(0, 0, room, 10000, flags, text).height() > self.maximumHeight():
            words.pop()
            text = " ".join(words).rstrip(" .,;:") + "…"
        if text != self.text():
            super().setText(text)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._fit()


class JobRow(Clickable):
    stepped = Signal(int)       # up (-1) or down (1) was pressed

    def __init__(self, model, job, parent=None):
        super().__init__(parent)
        self.model = model
        self.job = job
        self.selected = False
        self.icon = IconLabel("cube", theme.TEXT_DIM, 14)
        self.name = ElidedLabel(job.file_name, 13, SEMIBOLD, mode=Qt.TextElideMode.ElideMiddle)
        self.sub = ElidedLabel("", 11, color=theme.TEXT_DIM)
        self.buttons = QWidget()
        self.buttons.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.button_lay = hbox(spacing=theme.TIGHT)
        self.buttons.setLayout(self.button_lay)
        top = hbox(self.icon, vbox(self.name, self.sub, spacing=2), self.buttons)
        top.setStretch(1, 1)
        self.lay.addLayout(top)
        self.progress = ThinProgress()
        self.stage = ElidedLabel("", 11, color=theme.TEXT_DIM)
        self.error = FewLines(11, theme.BAD)
        for w in (self.progress, self.stage, self.error):
            self.lay.addWidget(w)
        self._button_key = None
        self.clicked.connect(lambda: model.select(job.id))
        self.right_clicked.connect(self.show_menu)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.PreventContextMenu)
        job.changed.connect(self.refresh)
        self.refresh()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            self.stepped.emit(-1 if e.key() == Qt.Key.Key_Up else 1)
        elif e.key() == Qt.Key.Key_Menu or (e.key() == Qt.Key.Key_F10 and e.modifiers() & Qt.KeyboardModifier.ShiftModifier):
            self.show_menu(self.mapToGlobal(self.rect().center()))
        else:
            super().keyPressEvent(e)

    def set_selected(self, on):
        self.selected = on
        self.refresh()

    def on_hover(self, on):
        self.refresh()

    def refresh(self):
        j = self.job
        self.icon.set(status_icon(j), status_color(j))
        self.icon.setToolTip(status_words(j))
        self.name.setText(j.file_name)
        self.setAccessibleName(f"{j.file_name}, {status_words(j)}")
        sub = job_subtitle(j)
        self.sub.setText(sub)
        self.sub.extra_tooltip = None
        conv = j.status == JobStatus.CONVERTING
        reading = j.status == JobStatus.INSPECTING
        self.progress.setVisible(conv or reading)
        # reading: the bar moves once the engine says how far the check is
        self.progress.set_value(j.progress if conv or reading else 0, indeterminate=reading and j.progress <= 0)
        self.stage.setVisible(conv or (reading and bool(j.stage)))
        self.stage.setText(j.stage)
        failed = j.status == JobStatus.FAILED and bool(j.error)
        self.error.setVisible(failed)
        if failed:
            self.error.setText(j.error)
        self._update_buttons()
        self.set_highlighted(self.selected, theme.accent())

    def _update_buttons(self):
        j = self.job
        show = self.hover or self.selected
        key = (show, j.status, j.needs_export, j.is_exported, j.readable)
        if key == self._button_key:
            return
        self._button_key = key
        while self.button_lay.count():
            w = self.button_lay.takeAt(0).widget()
            if w:
                if w.hasFocus():
                    self.setFocus(Qt.FocusReason.TabFocusReason)    # (pressed by key, and gone: stay in this row)
                discard(w)
        self.buttons.setVisible(show and j.status != JobStatus.INSPECTING)     # (hidden, the line of text has its room too)
        if not show:
            return
        m = self.model
        specs = []
        if j.status == JobStatus.DONE:
            if j.needs_export:
                specs.append(("upload", "Export the STEP file", lambda: m.request_export([j])))
            elif j.is_exported:
                specs.append(("folder", f"Show the exported STEP file in {system.FILE_MANAGER}", lambda: m.reveal(j)))
        elif j.status in (JobStatus.CONVERTING, JobStatus.QUEUED):
            specs.append(("x", "Stop", lambda: m.cancel(j)))
        elif j.status in (JobStatus.READY, JobStatus.FAILED, JobStatus.CANCELLED):
            if j.readable:
                ready = j.status == JobStatus.READY
                specs.append(("play" if ready else "refresh", "Convert this file" if ready else "Try again",
                              lambda: m.enqueue(j)))
            else:
                specs.append(("refresh", "Try again", lambda: m.read_anew(j)))
            specs.append(("trash", "Remove from the list", lambda: m.remove(j)))
        before = self
        for icon, tip, fn in specs:
            b = IconButton(icon, tip)
            b.clicked.connect(fn)
            self.button_lay.addWidget(b)
            QWidget.setTabOrder(before, b)
            before = b

    def show_menu(self, pos):
        menu = job_menu(self.model, self.job, self)
        if not menu.isEmpty():
            menu.exec(pos)


def job_menu(model, job, parent):
    m = QMenu(parent)
    if job.status == JobStatus.DONE:
        if job.result_files:
            m.addAction("Export Again…" if job.is_exported else "Export…", lambda: model.request_export([job]))
        if job.is_exported:
            m.addAction(system.REVEAL_LABEL, lambda: model.reveal(job))
            m.addAction("Open STEP File", lambda: model.open_output(job))
        m.addAction("Convert Again", lambda: model.reconvert(job))
    if own_preset(job, model.settings):
        # (the way back when the card that offers it was sent away)
        title = f"Use {preset_title(model.settings.preset)} for This File"
        m.addAction(title, lambda: model.set_preset_choice(job, None))
    if job.can_convert:
        m.addAction("Convert" if job.status == JobStatus.READY else "Try Again", lambda: model.enqueue(job))
    if not job.readable and job.status == JobStatus.FAILED:
        m.addAction("Try Again", lambda: model.read_anew(job))
    if job.can_split and model.split_available:
        a = m.addAction("Split to Parts")
        a.setCheckable(True)
        a.setChecked(job.split)
        a.setEnabled(not (job.status.is_busy or job.status == JobStatus.QUEUED))
        a.toggled.connect(lambda on: model.set_split(job, on))
    if job.status in (JobStatus.CONVERTING, JobStatus.QUEUED):
        m.addAction("Stop", lambda: model.cancel(job))
    m.addSeparator()
    if job.status != JobStatus.INSPECTING and hasattr(parent.window(), "save_report"):
        m.addAction("Save Report…", lambda: parent.window().save_report(job))
    m.addAction("Remove from List", lambda: model.remove(job))
    return m


class Sidebar(QWidget):
    add_clicked = Signal()

    def __init__(self, model, parent=None):
        super().__init__(parent)
        self.model = model
        self.rows = {}
        self.setAutoFillBackground(True)
        self.retheme()
        self.header = BrandHeader()
        self.update_banner = UpdateBanner()
        self.drop = DropZone()
        self.drop.clicked.connect(self.add_clicked)
        self.note = Label("", 11, color=theme.TEXT_DIM, wrap=True)
        self.note.hide()
        self.note_time = QTimer(self)
        self.note_time.setSingleShot(True)
        self.note_time.setInterval(NOTE_MS)
        self.note_time.timeout.connect(self.note.hide)
        model.noted.connect(self.show_note)
        self.count = Label("", 11, color=theme.TEXT_FAINT)
        self.empty = QWidget()      # (keeps the queue's place while there is none)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)      # (its rows take the keyboard: the area itself was a stop with nothing to see)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list = QWidget()
        self.list_lay = QVBoxLayout(self.list)
        self.list_lay.setContentsMargins(0, 0, 0, 8)
        self.list_lay.setSpacing(theme.GAP)
        self.list_lay.addStretch(1)
        self.scroll.setWidget(self.list)
        self.add = GhostButton("Add", "plus")
        self.add.setToolTip(f"Add files or folders ({system.MOD}+O)")
        self.add.clicked.connect(self.add_clicked)
        self.clear = GhostButton("Clear finished")
        self.clear.clicked.connect(model.clear_finished)
        self.stop = GhostButton("Stop all", tint="BAD")
        self.stop.clicked.connect(model.cancel_all)
        lay = vbox(self.header, self.update_banner, vbox(self.drop, self.note), hbox(SectionLabel("Queue"), None, self.count), self.empty,
                   self.scroll, hbox(self.add, None, self.clear, self.stop), spacing=theme.EDGE, margins=theme.EDGES)
        lay.setStretch(4, 1)
        lay.setStretch(5, 1)
        self.setLayout(lay)
        model.jobs_changed.connect(self.rebuild)
        model.state_changed.connect(self.refresh_footer)
        model.state_changed.connect(self._keep_in_view)
        self._in_view = None        # (the selected file and its state, when its row was last brought into view)
        model.selection_changed.connect(self.refresh_selection)
        self.rebuild()

    def paintEvent(self, e):
        p = QPainter(self)
        p.fillRect(self.rect(), theme.PANEL)

    def show_note(self, text):
        self.note.setText(text)
        self.note.setVisible(bool(text))
        self.note_time.start()

    def rebuild(self):
        ids = {j.id for j in self.model.jobs}
        for jid in list(self.rows):
            if jid not in ids:
                row = self.rows.pop(jid)
                self.list_lay.removeWidget(row)
                discard(row)
        for i, j in enumerate(self.model.jobs):
            row = self.rows.get(j.id)
            if row is None:
                row = self.rows[j.id] = JobRow(self.model, j)
                row.stepped.connect(lambda by, r=row: self.step(r, by))
            else:
                self.list_lay.removeWidget(row)  # re-inserted below, in queue order
            self.list_lay.insertWidget(i, row)
        # (Tab goes through the rows from the top, each with its buttons, then on to those below the queue)
        before = self.header.update_button
        for j in self.model.jobs:
            row = self.rows[j.id]
            for w in [row] + [row.button_lay.itemAt(k).widget() for k in range(row.button_lay.count())]:
                self.setTabOrder(before, w)
                before = w
        n = len(self.model.jobs)
        self.count.setText(f"{n} file{'' if n == 1 else 's'}" if n else "")
        self.empty.setVisible(n == 0)
        self.drop.set_small(n > 0)
        self.add.setVisible(n > 0)      # (before that the start screen has the button for it)
        self.scroll.setVisible(n > 0)
        self.refresh_selection()
        self.refresh_footer()

    def step(self, row, by):
        """Up or down in the queue by the keyboard: the next file is selected and gets the focus."""
        jobs = self.model.jobs
        i = jobs.index(row.job) + by
        if 0 <= i < len(jobs):
            self.model.select(jobs[i].id)
            self.rows[jobs[i].id].setFocus(Qt.FocusReason.TabFocusReason)

    def refresh_selection(self):
        for jid, row in self.rows.items():
            row.set_selected(jid == self.model.selection)
        self._show_selected()

    def _keep_in_view(self):
        """The selected row grows when its file starts to convert, and what it is doing ended up below the list's edge: brought
        into view, unless the user has scrolled it away."""
        j = self.model.selected_job
        now = (j.id, j.status) if j else None
        if now == self._in_view:
            return
        self._in_view = now
        row = self.rows.get(j.id) if j else None
        if row is not None and not row.visibleRegion().isEmpty():
            # (once the layout has given the row its new height)
            QTimer.singleShot(50, self, self._show_selected)

    def _show_selected(self):
        row = self.rows.get(self.model.selection)
        if row is not None:
            self.scroll.ensureWidgetVisible(row, 0, 8)

    def refresh_footer(self):
        jobs = self.model.jobs
        self.clear.setVisible(any(j.status == JobStatus.DONE for j in jobs))
        self.stop.setVisible(any(j.status in (JobStatus.CONVERTING, JobStatus.QUEUED) for j in jobs))

    def retheme(self):
        self.setStyleSheet(f"Sidebar {{ background: {theme.css(theme.PANEL)}; }}")

    def refresh_theme(self):
        for row in self.rows.values():
            row.refresh()
        self.update()
