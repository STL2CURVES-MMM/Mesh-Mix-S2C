"""The window behind the gear, "Settings" (the Mac app's Settings window, plus updates)."""
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QCheckBox, QComboBox, QDialog, QSpinBox, QVBoxLayout

from . import __version__, system, theme
from .settings import ACCENTS, PRESETS, THEMES
from .settings_panel import number_room, set_checked, set_combo
from .widgets import Card, GhostButton, Label, SectionLabel, hbox, vbox


def _dot(color):
    pm = QPixmap(20, 20)
    pm.fill(QColor(0, 0, 0, 0))
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(color)
    p.setPen(QColor(0, 0, 0, 0))
    p.drawEllipse(5, 5, 10, 10)
    p.end()
    return QIcon(pm)


class PreferencesDialog(QDialog):
    def __init__(self, settings, updates, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.updates = updates
        self.setWindowTitle("Settings")
        self.setFixedWidth(440)
        s = settings

        self.accent = QComboBox()
        for a in ACCENTS:
            self.accent.addItem(a.title, a.value)
        self.accent.currentIndexChanged.connect(lambda: setattr(s, "accent", self.accent.currentData()))
        self.theme = QComboBox()
        for t in THEMES:
            self.theme.addItem(t.title, t.value)
        self.theme.currentIndexChanged.connect(lambda: setattr(s, "theme", self.theme.currentData()))
        appearance = self._group("Appearance", hbox(Label("Theme", 12), None, self.theme),
                                 hbox(Label("Accent color", 12), None, self.accent))

        self.preset = QComboBox()
        for p in PRESETS:
            self.preset.addItem(p.title, p.value)
        for box in (self.accent, self.theme, self.preset):
            box.setFixedWidth(150)          # ("Matte blue" beside its dot was cut off)
        self.preset.currentIndexChanged.connect(lambda: setattr(s, "preset", self.preset.currentData()))
        self.parallel = QSpinBox()
        self.parallel.setRange(1, 6)
        self.parallel.setFixedWidth(64)
        number_room(self.parallel)
        self.parallel.valueChanged.connect(lambda v: setattr(s, "parallelJobs", v))
        self.on_drop = QCheckBox("Convert as soon as files are added")
        self.on_drop.toggled.connect(lambda on: setattr(s, "convertOnDrop", on))
        conversion = self._group("Conversion", hbox(Label("Default preset", 12), None, self.preset),
                                 hbox(Label("Files at once", 12), None, self.parallel), self.on_drop)

        self.replace = QCheckBox("Replace existing files without asking")
        self.replace.toggled.connect(lambda on: setattr(s, "replaceExisting", on))
        self.reveal = QCheckBox(f"{system.REVEAL_LABEL} after exporting")
        self.reveal.toggled.connect(lambda on: setattr(s, "revealWhenDone", on))
        self.split = QCheckBox("Split 3MF projects into parts")
        self.split.toggled.connect(lambda on: setattr(s, "splitParts", on))
        export = self._group("Export", self.replace, self.reveal, self.split)

        self.reverse_zoom = QCheckBox("Reverse scroll to zoom")
        self.reverse_zoom.setToolTip("Scrolling up zooms out instead of in, as in Fusion and some other CAD programs.")
        self.reverse_zoom.toggled.connect(lambda on: setattr(s, "reverseZoom", on))
        controls = self._group("Controls", self.reverse_zoom)

        self.auto_check = QCheckBox("Check for updates when the app opens")
        self.auto_check.setToolTip("Only looks: an update is installed when you click Install.")
        self.auto_check.toggled.connect(lambda on: setattr(s, "checkUpdates", on))
        check_now = GhostButton("Check for Updates…", "update")
        check_now.clicked.connect(self._check_now)
        updates_box = self._group("Updates", hbox(Label(f"Version {__version__}", 12, color=theme.TEXT_DIM), None, check_now),
                                  self.auto_check)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(*theme.EDGES)
        lay.setSpacing(theme.PAD)
        for g in (appearance, conversion, export, controls, updates_box):
            lay.addLayout(g)
        settings.changed.connect(self.refresh)
        self.refresh()

    def _group(self, title, *rows):
        card = Card()
        for r in rows:
            card.lay.addWidget(r) if r.isWidgetType() else card.lay.addLayout(r)
        return vbox(SectionLabel(title), card)

    def _check_now(self):
        parent = self.parent()
        self.accept()
        if parent is not None and hasattr(parent, "check_for_updates"):
            parent.check_for_updates()

    def done(self, r):
        try:
            self.settings.changed.disconnect(self.refresh)
        except (RuntimeError, TypeError):
            pass
        super().done(r)

    def refresh(self, *_):
        s = self.settings
        set_combo(self.theme, s.theme)
        set_combo(self.accent, s.accent)
        for i, a in enumerate(ACCENTS):
            self.accent.setItemIcon(i, _dot(theme.accent_named(a.value)))       # (Light has deeper ones)
        set_combo(self.preset, s.preset)
        if self.parallel.value() != s.parallelJobs:
            self.parallel.blockSignals(True)
            self.parallel.setValue(s.parallelJobs)
            self.parallel.blockSignals(False)
        set_checked(self.on_drop, s.convertOnDrop)
        set_checked(self.replace, s.replaceExisting)
        set_checked(self.reveal, s.revealWhenDone)
        set_checked(self.split, s.splitParts)
        self.split.setEnabled(s.plateLayout == "parts")
        self.split.setToolTip("" if s.plateLayout == "parts" else "A whole build plate is kept in one STEP file "
                              "(Advanced > 3MF projects, in the column on the right).")
        set_checked(self.reverse_zoom, s.reverseZoom)
        set_checked(self.auto_check, s.checkUpdates)
