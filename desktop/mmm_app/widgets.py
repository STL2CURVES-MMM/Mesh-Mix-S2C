"""Small custom-drawn controls that give the app the same look as the Mac version."""
from PySide6.QtCore import QCoreApplication, QEvent, QPointF, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (QAbstractButton, QComboBox, QDoubleSpinBox, QFrame, QHBoxLayout, QLabel, QLayout,
                               QPushButton, QScrollArea, QSizePolicy, QSlider, QSpinBox, QVBoxLayout, QWidget)

from . import icons, theme
from .theme import MEDIUM, SEMIBOLD


def _dpr(w):
    return max(1.0, w.devicePixelRatioF())


def rounded(rect, r):
    p = QPainterPath()
    p.addRoundedRect(QRectF(rect), r, r)
    return p


BY_KEY = (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason, Qt.FocusReason.ShortcutFocusReason)
# the focus comes back to where it was, however it had got there
CAME_BACK = (Qt.FocusReason.ActiveWindowFocusReason, Qt.FocusReason.PopupFocusReason, Qt.FocusReason.MenuBarFocusReason)


class KeyFocus:
    """For the controls that paint themselves: a line round the one the keyboard is on. Only when the keyboard brought it
    there: a click shows itself what was pressed. In the colour of the words, as the accent marks what is chosen."""

    by_key = False

    def focusInEvent(self, e):
        if e.reason() not in CAME_BACK:
            self.by_key = e.reason() in BY_KEY
        super().focusInEvent(e)
        self.update()

    def focusOutEvent(self, e):
        super().focusOutEvent(e)
        self.update()

    def draw_ring(self, p, radius):
        if self.by_key and self.hasFocus():
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setPen(QPen(theme.TEXT, 1.5))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), radius, radius)


class HandsOnTheWheel:
    """For the controls that hold a value: the wheel over one scrolls the column it is in, and never changes it.

    Qt's own take the wheel under the mouse. On the way down the settings column that made Units centimeters, then meters, then inches, and saved it: every file
    after that came out 25 times too big. A click and the arrow keys change a value; an open list still scrolls, as it is a window of its own.
    So no window makes Qt's own (tests/test_wheel.py)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.focusPolicy() == Qt.FocusPolicy.WheelFocus:       # (nor does it bring the keyboard along, from the field someone is typing in)
            self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def wheelEvent(self, e):
        e.ignore()


class ComboBox(HandsOnTheWheel, QComboBox):
    pass


class SpinBox(HandsOnTheWheel, QSpinBox):
    pass


class DoubleSpinBox(HandsOnTheWheel, QDoubleSpinBox):
    pass


class Slider(HandsOnTheWheel, QSlider):
    pass


class Card(QFrame):
    """Rounded card with a hairline border; highlighted cards get an accent border."""

    def __init__(self, parent=None, padding=theme.PAD, radius=theme.R_BIG, highlighted=False, accent=None, spacing=theme.GAP, vertical=True):
        super().__init__(parent)
        self.radius = radius
        self.highlighted = highlighted
        self.accent = accent  # None: the theme accent
        self.fill = None
        self.border = None
        lay = QVBoxLayout(self) if vertical else QHBoxLayout(self)
        lay.setContentsMargins(padding, padding, padding, padding)
        lay.setSpacing(spacing)
        self.lay = lay

    def set_highlighted(self, on, accent=None):
        if on != self.highlighted or accent != self.accent:
            self.highlighted = on
            self.accent = accent
            self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        fill = self.fill or (theme.CARD_HOVER if self.highlighted else theme.CARD)
        if self.border is not None:
            border, width = self.border, 1.0
        elif self.highlighted:
            border, width = theme.with_alpha(self.accent or theme.accent(), 0.85), 1.2
        else:
            border, width = theme.STROKE, 1.0
        p.setPen(QPen(border, width))
        p.setBrush(fill)
        p.drawRoundedRect(r, self.radius, self.radius)


class SectionLabel(QLabel):
    """Small uppercase section label."""

    def __init__(self, text, parent=None):
        super().__init__(text.upper(), parent)
        f = theme.font(11, SEMIBOLD)
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.0)
        self.setFont(f)
        self.retheme()

    def retheme(self):
        self.setStyleSheet(f"color: {theme.css(theme.TEXT_FAINT)}; background: transparent;")


class Label(QLabel):
    def __init__(self, text="", size=12, weight=QFont.Weight.Normal, color=None, mono=False, wrap=False, parent=None):
        super().__init__(text, parent)
        self.setFont(theme.font(size, weight, mono))
        self.set_color(color or theme.TEXT)
        if wrap:
            self.setWordWrap(True)

    def set_color(self, c):
        self._token, self._color = theme.token_of(c), c
        self.setStyleSheet(f"color: {theme.css(c)}; background: transparent;")

    def retheme(self):
        self.set_color(theme.color_of(self._token, self._color))


class ElidedLabel(QWidget):
    """One line of text, cut off with "…" (at the end, middle or start) and
    with the whole text as a tooltip when it doesn't fit."""

    clicked = Signal()

    def __init__(self, text="", size=12, weight=QFont.Weight.Normal, color=None, mono=False,
                 mode=Qt.TextElideMode.ElideRight, parent=None, tooltip=None):
        super().__init__(parent)
        self._text = text
        self.color = color or theme.TEXT
        self._token = theme.token_of(self.color)   # (the theme colour it is, kept across themes)
        self.mode = mode
        self.extra_tooltip = tooltip
        self.setFont(theme.font(size, weight, mono))
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    def text(self):
        return self._text

    def setText(self, t):
        if t != self._text:
            self._text = t
            self.updateGeometry()
            self.update()

    def set_color(self, c):
        self.color = c
        self._token = theme.token_of(c)
        self.update()

    def retheme(self):
        self.set_color(theme.color_of(self._token, self.color))

    def sizeHint(self):
        fm = QFontMetrics(self.font())
        # +3: room for underscores and descenders below the line
        return QSize(fm.horizontalAdvance(self._text) + 4, fm.height() + 3)

    def minimumSizeHint(self):
        fm = QFontMetrics(self.font())
        return QSize(min(40, fm.horizontalAdvance(self._text)), fm.height() + 3)

    def is_truncated(self):
        return QFontMetrics(self.font()).horizontalAdvance(self._text) > self.width() + 0.5

    def event(self, e):
        if e.type() == QEvent.Type.ToolTip:
            tip = self._text if self.is_truncated() else (self.extra_tooltip or "")
            self.setToolTip(tip)
        return super().event(e)

    def mousePressEvent(self, e):
        self.clicked.emit()
        super().mousePressEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setFont(self.font())
        p.setPen(self.color)
        fm = QFontMetrics(self.font())
        t = fm.elidedText(self._text, self.mode, self.width())
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, t)


class Pill(QWidget):
    """Rounded "pill" used for status and stats."""

    def __init__(self, text="", color=None, icon=None, filled=False, parent=None):
        super().__init__(parent)
        self._text = text
        self.color = color or theme.TEXT_DIM
        self.icon = icon
        self.filled = filled
        self.setFont(theme.font(11, SEMIBOLD))
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    def set(self, text, color=None, icon=None):
        self._text = text
        if color is not None:
            self.color = color
        self.icon = icon
        self.updateGeometry()
        self.update()

    def sizeHint(self):
        fm = QFontMetrics(self.font())
        w = fm.horizontalAdvance(self._text) + 14 + (13 if self.icon else 0)
        return QSize(w, fm.height() + 6)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        rad = theme.R_MED
        if self.filled:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(self.color)
        else:
            p.setPen(QPen(theme.with_alpha(self.color, 0.25), 1))
            p.setBrush(theme.with_alpha(self.color, 0.12))
        p.drawRoundedRect(r, rad, rad)
        fg = theme.with_alpha(theme.on_accent(), 0.85) if self.filled else self.color
        x = 7
        if self.icon:
            pm = icons.pixmap(self.icon, fg, 9, _dpr(self), 3.0)
            p.drawPixmap(QPointF(x, (self.height() - 9) / 2), pm)
            x += 13
        p.setFont(self.font())
        p.setPen(fg)
        p.drawText(QRectF(x, 0, self.width() - x - 6, self.height()), Qt.AlignmentFlag.AlignVCenter, self._text)


class _Button(KeyFocus, QPushButton):
    def __init__(self, text="", icon=None, parent=None):
        super().__init__(text, parent)
        self.icon_name = icon
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)

    def set_icon_name(self, name):
        self.icon_name = name
        self.updateGeometry()
        self.update()

    def _content_width(self, fm, icon_size):
        w = fm.horizontalAdvance(self.text()) if self.text() else 0
        if self.icon_name:
            w += icon_size + (6 if self.text() else 0)
        return w

    def _draw_content(self, p, color, icon_size):
        fm = QFontMetrics(self.font())
        w = self._content_width(fm, icon_size)
        x = (self.width() - w) / 2
        if self.icon_name:
            pm = icons.pixmap(self.icon_name, color, icon_size, _dpr(self))
            p.drawPixmap(QPointF(x, (self.height() - icon_size) / 2), pm)
            x += icon_size + 6
        if self.text():
            p.setFont(self.font())
            p.setPen(color)
            avail = self.width() - x - 4
            p.drawText(QRectF(x, 0, max(0, avail), self.height()), Qt.AlignmentFlag.AlignVCenter,
                       fm.elidedText(self.text(), Qt.TextElideMode.ElideRight, int(max(0, avail))))


class GhostButton(_Button):
    """Subtle button: faint fill, hairline border, dim text."""

    def __init__(self, text="", icon=None, tint=None, parent=None, checkable=False):
        super().__init__(text, icon, parent)
        self.tint = tint  # None: dim text color; "accent": the theme accent; or a theme color by its name ("BAD")
        self.quiet = False  # on looks pressed in, without the accent color: for a switch that is nearly always on
        self.setFont(theme.font(12, MEDIUM))
        self.setCheckable(checkable)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def color(self):
        if self.isCheckable() and self.isChecked():
            c = theme.TEXT if self.quiet else theme.accent()
        else:
            c = theme.color_of(self.tint or "TEXT_DIM")
        if not self.isEnabled():
            c = theme.with_alpha(c, 0.35)
        return c

    def sizeHint(self):
        fm = QFontMetrics(self.font())
        return QSize(self._content_width(fm, 13) + 18, max(fm.height(), 13) + 10)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        if self.quiet and self.isChecked():
            fill, border = theme.ink(0.16), theme.STROKE_STRONG
        elif self.isCheckable() and self.isChecked():
            fill = theme.with_alpha(theme.accent(), 0.2 if self.isDown() else 0.14)
            border = theme.with_alpha(theme.accent(), 0.5)
        else:
            a = 0.12 if self.isDown() else (0.09 if self.underMouse() and self.isEnabled() else 0.05)
            fill, border = theme.ink(a), theme.STROKE
        p.setPen(QPen(border, 1))
        p.setBrush(fill)
        p.drawRoundedRect(r, theme.R_SMALL, theme.R_SMALL)
        self._draw_content(p, self.color(), 13)
        self.draw_ring(p, theme.R_SMALL)


class AccentButton(_Button):
    """Primary button in the accent color (prominent), or a tinted one."""

    def __init__(self, text="", icon=None, prominent=True, parent=None, expand=True):
        super().__init__(text, icon, parent)
        self.prominent = prominent
        self.setFont(theme.font(13, SEMIBOLD))
        self.setSizePolicy(QSizePolicy.Policy.Expanding if expand else QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def set_prominent(self, on):
        if on != self.prominent:
            self.prominent = on
            self.update()

    def sizeHint(self):
        fm = QFontMetrics(self.font())
        return QSize(self._content_width(fm, 14) + 30, fm.height() + 18)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        a = theme.accent()
        on = self.isEnabled()
        if self.prominent:
            alpha = (0.75 if self.isDown() else (0.9 if self.underMouse() else 1.0)) if on else 0.3
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(theme.with_alpha(a, alpha))
            fg = theme.with_alpha(theme.on_accent(), 0.88 if on else 0.5)
        else:
            p.setPen(QPen(theme.with_alpha(a, 0.35 if on else 0.15), 1))
            p.setBrush(theme.with_alpha(a, (0.22 if self.isDown() else (0.17 if self.underMouse() else 0.12)) if on else 0.05))
            fg = a if on else theme.with_alpha(a, 0.4)
        p.drawRoundedRect(r, theme.R_SMALL, theme.R_SMALL)
        self._draw_content(p, fg, 14)
        self.draw_ring(p, theme.R_SMALL)


class IconButton(KeyFocus, QAbstractButton):
    """Small icon button (row actions), square like the other buttons."""

    def __init__(self, icon, tooltip, parent=None, size=22):
        super().__init__(parent)
        self.icon_name = icon
        self._size = size
        self.setToolTip(tooltip)
        self.setAccessibleName(tooltip)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setFixedSize(size, size)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.color = None

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        a = 0.16 if self.isDown() else (0.12 if self.underMouse() else 0.07)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(theme.ink(a))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), theme.R_SMALL, theme.R_SMALL)
        s = round(self._size * 0.56)
        pm = icons.pixmap(self.icon_name, self.color or (theme.TEXT if self.underMouse() else theme.TEXT_DIM), s, _dpr(self), 2.0)
        p.drawPixmap(QPointF((self.width() - s) / 2, (self.height() - s) / 2), pm)
        self.draw_ring(p, theme.R_SMALL)


class IconLabel(QWidget):
    """Just an icon. line: the height of the line of text it stands beside, where that text may go on below it."""

    def __init__(self, icon, color, size=14, parent=None, weight=2.0, line=None):
        super().__init__(parent)
        self.icon_name = icon
        self.color = color
        self._token = theme.token_of(color)
        self.size_ = size
        self.weight = weight
        self.setFixedSize(size, max(size, line or 0))
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    def set(self, icon=None, color=None):
        if icon:
            self.icon_name = icon
        if color is not None:
            self.color = color
            self._token = theme.token_of(color)
        self.update()

    def retheme(self):
        self.set(color=theme.color_of(self._token, self.color))

    def paintEvent(self, _):
        if not self.icon_name:
            return
        p = QPainter(self)
        p.drawPixmap(QPointF(0, (self.height() - self.size_) / 2), icons.pixmap(self.icon_name, self.color, self.size_, _dpr(self), self.weight))


class ThinProgress(QWidget):
    """Thin accent progress bar; indeterminate mode sweeps a highlight."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.value = 0.0
        self.indeterminate = False
        self.phase = 0.0
        self.setFixedHeight(4)
        self.timer = QTimer(self)
        self.timer.setInterval(30)
        self.timer.timeout.connect(self._tick)

    def set_value(self, v, indeterminate=False):
        self.value = max(0.0, min(1.0, v))
        if indeterminate != self.indeterminate:
            self.indeterminate = indeterminate
            if indeterminate:
                self.timer.start()
            else:
                self.timer.stop()
        self.update()

    def hideEvent(self, e):
        self.timer.stop()
        super().hideEvent(e)

    def showEvent(self, e):
        if self.indeterminate:
            self.timer.start()
        super().showEvent(e)

    def _tick(self):
        self.phase = (self.phase + 0.025) % 1.0
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        clip = rounded(self.rect(), h / 2)
        p.setClipPath(clip)
        p.fillPath(clip, theme.ink(0.07))
        a = theme.accent()
        if self.indeterminate:
            bw = w * 0.35
            x = (w * 1.35) * self.phase - bw
            g = QLinearGradient(x, 0, x + bw, 0)
            g.setColorAt(0, theme.with_alpha(a, 0))
            g.setColorAt(0.5, a)
            g.setColorAt(1, theme.with_alpha(a, 0))
            p.fillRect(QRectF(x, 0, bw, h), g)
        else:
            p.fillPath(rounded(QRectF(0, 0, max(4.0, w * self.value), h), h / 2), a)


class StatChip(QWidget):
    """One figure: the number, and below it in small print what it is."""

    def __init__(self, label, value, parent=None):
        super().__init__(parent)
        self.label = label
        self.value = value
        self.lf = theme.font(11)
        self.vf = theme.font(13, SEMIBOLD)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    def sizeHint(self):
        a, b = QFontMetrics(self.lf), QFontMetrics(self.vf)
        return QSize(max(a.horizontalAdvance(self.label), b.horizontalAdvance(self.value)) + 2, a.height() + b.height())

    def paintEvent(self, _):
        p = QPainter(self)
        h = QFontMetrics(self.vf).height()
        p.setFont(self.vf)
        p.setPen(theme.TEXT)
        p.drawText(QRectF(0, 0, self.width(), h), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.value)
        p.setFont(self.lf)
        p.setPen(theme.TEXT_FAINT)
        p.drawText(QRectF(0, h, self.width(), self.height() - h), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.label)


class ChipRow(QWidget):
    """The figures of a file on one strip, the most wanted first. One that doesn't fit whole is left out; the tooltip has them
    all. (In a scroll area without a bar they were cut through the middle, and nobody could know.)"""

    PAD, GAP, HIGH = theme.PAD, 20, 6       # at the strip's ends, between two figures, above and below them

    def __init__(self, parent=None):
        super().__init__(parent)
        self.chips = []
        self.end = 0        # where the last figure shown ends, with its margin
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    def set_chips(self, figures):
        """figures: (label, value)."""
        for c in self.chips:
            discard(c)
        self.chips = [StatChip(*f, parent=self) for f in figures]
        words = "\n".join(f"{label}: {value}" for label, value in figures)
        self.setToolTip(words)
        for c in self.chips:
            c.setToolTip(words)
        self.updateGeometry()
        self._place()

    def sizeHint(self):
        sizes = [c.sizeHint() for c in self.chips]
        if not sizes:
            return QSize(0, 40)
        return QSize(sum(s.width() + self.GAP for s in sizes) - self.GAP + 2 * self.PAD, sizes[0].height() + 2 * self.HIGH)

    def minimumSizeHint(self):
        return QSize(0, self.sizeHint().height())

    def _place(self):
        x, fits, self.end = self.PAD, True, 0
        for c in self.chips:
            s = c.sizeHint()
            fits = fits and x + s.width() + self.PAD <= self.width()
            c.setGeometry(x, self.HIGH, s.width(), s.height())
            c.setVisible(fits)
            if fits:
                self.end = x + s.width() + self.PAD
            x += s.width() + self.GAP
        self.update()

    def paintEvent(self, _):
        if self.end:
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setPen(QPen(theme.STROKE, 1))
            p.setBrush(theme.with_alpha(theme.CARD, 0.92))
            p.drawRoundedRect(QRectF(0.5, 0.5, self.end - 1, self.height() - 1), theme.R_MED, theme.R_MED)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._place()


class FileTab(KeyFocus, QAbstractButton):
    """A tab in the preview header: a file, or one part of a 3MF project. alone: there is nothing to choose from, so it is a
    name and not a choice, and has no accent color."""

    def __init__(self, title, icon, icon_color=None, selected=False, badge=None, max_width=260, alone=False, parent=None):
        super().__init__(parent)
        self.title = title
        self.icon_name = icon
        self.icon_color = icon_color or theme.TEXT_DIM
        self.selected = selected
        self.alone = alone
        self.badge = badge
        self.max_w = max_width
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setAccessibleName(title)
        if alone:
            self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        self.bf = theme.font(11, MEDIUM)
        self._fonts()

    def _fonts(self):
        self.setFont(theme.font(13, SEMIBOLD if self.selected else MEDIUM))

    def set_state(self, title=None, icon=None, color=None, selected=None, badge=None):
        if title is not None:
            self.title = title
        if icon is not None:
            self.icon_name = icon
        if color is not None:
            self.icon_color = color
        if selected is not None:
            self.selected = selected
            self._fonts()
        self.badge = badge
        self.updateGeometry()
        self.update()

    def _badge_w(self):
        return QFontMetrics(self.bf).horizontalAdvance(self.badge) + 10 if self.badge else 0

    def sizeHint(self):
        fm = QFontMetrics(self.font())
        w = 20 + 11 + 6 + fm.horizontalAdvance(self.title) + 6 + (6 + self._badge_w() if self.badge else 0)
        return QSize(min(self.max_w, w), fm.height() + 12)

    def minimumSizeHint(self):
        # (a name alone gets shorter where the window is narrow; arrows to other tabs would lead nowhere)
        s = self.sizeHint()
        return QSize(min(80, s.width()), s.height()) if self.alone else s

    def is_truncated(self):
        return self.sizeHint().width() >= self.max_w or self.width() < self.sizeHint().width()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        a = theme.accent()
        if self.alone:
            fill, border = theme.with_alpha(theme.CARD, 0.92), theme.STROKE
        elif self.selected:
            fill, border = theme.with_alpha(a, 0.14), theme.with_alpha(a, 0.7)
        else:
            fill = theme.ink(0.06) if self.underMouse() else theme.with_alpha(theme.CARD, 0.7)
            border = theme.STROKE
        p.setPen(QPen(border, 1))
        p.setBrush(fill)
        p.drawRoundedRect(r, theme.R_MED, theme.R_MED)
        x = 10
        p.drawPixmap(QPointF(x, (self.height() - 11) / 2), icons.pixmap(self.icon_name, self.icon_color, 11, _dpr(self), 2.4))
        x += 17
        fm = QFontMetrics(self.font())
        bw = self._badge_w()
        avail = self.width() - x - 10 - (bw + 6 if self.badge else 0)
        p.setFont(self.font())
        p.setPen(theme.TEXT if self.selected else theme.TEXT_DIM)
        t = fm.elidedText(self.title, Qt.TextElideMode.ElideMiddle, int(max(0, avail)))
        p.drawText(QRectF(x, 0, avail, self.height()), Qt.AlignmentFlag.AlignVCenter, t)
        if self.badge:
            bx = x + fm.horizontalAdvance(t) + 6
            bf = QFontMetrics(self.bf)
            br = QRectF(bx, (self.height() - bf.height() - 2) / 2, bw, bf.height() + 2)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(theme.ink(0.07))
            p.drawRoundedRect(br, theme.R_SMALL, theme.R_SMALL)
            p.setFont(self.bf)
            p.setPen(theme.TEXT_DIM)
            p.drawText(br, Qt.AlignmentFlag.AlignCenter, self.badge)
        self.draw_ring(p, theme.R_MED)


class TabScroller(QWidget):
    """A row of tabs that can be longer than the window: arrows appear at both
    ends when some tabs don't fit, and the mouse wheel moves the row too. (A
    3MF with 22 parts showed its first few tabs and no way to the others.)"""

    def __init__(self, height=32, parent=None):
        super().__init__(parent)
        self.area = QScrollArea()
        self.area.setWidgetResizable(True)
        self.area.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.area.setFrameShape(QScrollArea.Shape.NoFrame)
        self.area.setStyleSheet("background: transparent;")
        self.holder = QWidget()
        self.holder.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.lay = hbox(spacing=theme.TIGHT)
        self.holder.setLayout(self.lay)
        self.area.setWidget(self.holder)
        self.area.setFixedHeight(height)
        self.area.viewport().installEventFilter(self)
        self.back = GhostButton(icon="chevron-left")
        self.back.setToolTip("Earlier parts")
        self.back.clicked.connect(lambda: self.step(-1))
        self.more = GhostButton(icon="chevron-right")
        self.more.setToolTip("More parts")
        self.more.clicked.connect(lambda: self.step(1))
        for b in (self.back, self.more):
            b.setAutoRepeat(True)
            b.hide()
        self.setLayout(hbox(self.back, self.area, self.more, spacing=theme.TIGHT))
        self.layout().setStretch(1, 1)
        bar = self.area.horizontalScrollBar()
        bar.rangeChanged.connect(lambda *_: self._arrows())
        bar.valueChanged.connect(lambda *_: self._arrows())

    def _arrows(self):
        bar = self.area.horizontalScrollBar()
        # (measured without the arrows: once there they took the room themselves, and stayed beside a row that fits)
        over = self.holder.minimumSizeHint().width() > self.width()
        self.back.setVisible(over)
        self.more.setVisible(over)
        self.back.setEnabled(bar.value() > bar.minimum())
        self.more.setEnabled(bar.value() < bar.maximum())

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._arrows()

    def step(self, direction):
        """Moves the row by most of what is in view."""
        bar = self.area.horizontalScrollBar()
        bar.setValue(bar.value() + direction * max(80, int(self.area.viewport().width() * 0.7)))

    def show_widget(self, w):
        self.area.ensureWidgetVisible(w, 20, 0)

    def eventFilter(self, obj, ev):
        if ev.type() == QEvent.Type.Wheel and obj is self.area.viewport():
            d = ev.angleDelta()
            delta = d.x() if abs(d.x()) > abs(d.y()) else d.y()
            bar = self.area.horizontalScrollBar()
            if delta and bar.maximum() > bar.minimum():
                bar.setValue(bar.value() - delta)
                return True
        return super().eventFilter(obj, ev)


class Segmented(KeyFocus, QWidget):
    """Two-way switch (Mesh | STEP)."""

    changed = Signal(int)

    def __init__(self, options, parent=None):
        super().__init__(parent)
        self.options = options
        self.index = 0
        self.setFont(theme.font(12, MEDIUM))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(120, 26)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setAccessibleName(" or ".join(options) + " view")

    def set_index(self, i, emit=False):
        if i != self.index:
            self.index = i
            self.update()
            if emit:
                self.changed.emit(i)

    def mousePressEvent(self, e):
        i = min(len(self.options) - 1, int(e.position().x() / (self.width() / len(self.options))))
        self.set_index(i, emit=True)

    def keyPressEvent(self, e):
        last = len(self.options) - 1
        to = {Qt.Key.Key_Left: max(0, self.index - 1), Qt.Key.Key_Right: min(last, self.index + 1),
              Qt.Key.Key_Space: (self.index + 1) % (last + 1)}.get(e.key())
        if to is None:
            super().keyPressEvent(e)
        else:
            self.set_index(to, emit=True)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(QPen(theme.STROKE_STRONG, 1))
        p.setBrush(theme.with_alpha(theme.CARD, 0.92))
        p.drawRoundedRect(r, theme.R_SMALL, theme.R_SMALL)
        w = r.width() / len(self.options)
        sel = QRectF(r.x() + w * self.index + 2, r.y() + 2, w - 4, r.height() - 4)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(theme.ink(0.16))
        p.drawRoundedRect(sel, theme.R_SMALL - 1, theme.R_SMALL - 1)
        p.setFont(self.font())
        for i, o in enumerate(self.options):
            p.setPen(theme.TEXT if i == self.index else theme.TEXT_DIM)
            p.drawText(QRectF(r.x() + w * i, r.y(), w, r.height()), Qt.AlignmentFlag.AlignCenter, o)
        self.draw_ring(p, theme.R_SMALL)


class Clickable(KeyFocus, Card):
    """A card that reacts to clicks and hover (preset cards, job rows), and to Space and Enter when Tab brought the focus."""

    clicked = Signal()
    right_clicked = Signal(object)

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.hover = False

    def enterEvent(self, e):
        self.hover = True
        self.on_hover(True)
        super().enterEvent(e)

    def leaveEvent(self, e):
        self.hover = False
        self.on_hover(False)
        super().leaveEvent(e)

    def on_hover(self, on):
        self.update()

    def paintEvent(self, e):
        super().paintEvent(e)
        self.draw_ring(QPainter(self), self.radius)

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter) and not e.modifiers() & ~Qt.KeyboardModifier.KeypadModifier:
            self.clicked.emit()
        else:
            super().keyPressEvent(e)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        elif e.button() == Qt.MouseButton.RightButton:
            self.right_clicked.emit(e.globalPosition().toPoint())
        super().mousePressEvent(e)


class PresetCard(Clickable):
    def __init__(self, preset, parent=None):
        super().__init__(parent, vertical=False, spacing=theme.PAD)
        self.preset = preset
        self.selected = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(f"{preset.title} preset")
        self.icon_box = _IconBox(preset.icon, self)
        self.lay.addWidget(self.icon_box, 0, Qt.AlignmentFlag.AlignVCenter)
        col = QVBoxLayout()
        col.setSpacing(2)
        col.setContentsMargins(0, 0, 0, 0)
        self.title = Label(preset.title, 13, SEMIBOLD)
        self.sub = Label(preset.subtitle, 11, color=theme.TEXT_DIM, wrap=True)
        # (the check stands beside the name and keeps its place: it took a line from the words, and the panel jumped by a line at
        # every change)
        self.check = IconLabel("check-circle", theme.accent(), 16)
        keep = self.check.sizePolicy()
        keep.setRetainSizeWhenHidden(True)
        self.check.setSizePolicy(keep)
        col.addLayout(hbox(self.title, None, self.check))
        col.addWidget(self.sub)
        self.lay.addLayout(col, 1)
        self.refresh()

    def set_selected(self, on):
        self.selected = on
        self.refresh()

    def on_hover(self, on):
        self.refresh()

    def refresh(self):
        a = theme.accent()
        self.icon_box.selected = self.selected
        self.icon_box.update()
        self.check.setVisible(self.selected)
        self.check.set(color=a)
        if self.selected:
            self.set_highlighted(True, a)
        else:
            self.set_highlighted(self.hover, theme.STROKE_STRONG)


class _IconBox(QWidget):
    def __init__(self, icon, parent=None):
        super().__init__(parent)
        self.icon_name = icon
        self.selected = False
        self.setFixedSize(32, 32)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        a = theme.accent()
        on = self.selected
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(theme.with_alpha(a, 0.18) if on else theme.ink(0.05))
        p.drawRoundedRect(QRectF(self.rect()), theme.R_MED, theme.R_MED)
        p.drawPixmap(QPointF(9.5, 9.5), icons.pixmap(self.icon_name, a if on else theme.TEXT_DIM, 13, _dpr(self)))


class Divider(QFrame):
    def __init__(self, vertical=False, parent=None):
        super().__init__(parent)
        if vertical:
            self.setFixedWidth(1)
        else:
            self.setFixedHeight(1)
        self.retheme()

    def retheme(self):
        self.setStyleSheet(f"background: {theme.css(theme.STROKE)}; border: none;")


def _fill(lay, items, spacing, margins):
    lay.setSpacing(spacing)
    lay.setContentsMargins(*margins)
    for w in items:
        if w is None:
            lay.addStretch(1)
        elif isinstance(w, int):
            lay.addSpacing(w)
        elif isinstance(w, QLayout):
            lay.addLayout(w)
        else:
            lay.addWidget(w)
    return lay


def hbox(*items, spacing=theme.GAP, margins=(0, 0, 0, 0)):
    """Row of widgets / layouts; None = stretch, int = fixed space."""
    return _fill(QHBoxLayout(), items, spacing, margins)


def vbox(*items, spacing=theme.GAP, margins=(0, 0, 0, 0)):
    """Column of widgets / layouts; None = stretch, int = fixed space."""
    return _fill(QVBoxLayout(), items, spacing, margins)


def fit_height(window):
    """A window as high as its words need at its width. (adjustSize guesses for the ones that wrap, and left a gap.)"""
    lay = window.layout()
    # (what was just shown or hidden deeper inside is only told to the layouts around it by an event still waiting)
    QCoreApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest.value)
    lay.activate()
    window.resize(window.width(), max(lay.heightForWidth(window.width()), lay.minimumSize().height())
                  if lay.hasHeightForWidth() else lay.sizeHint().height())


def discard(w):
    """Removes a widget for good. It is hidden first and keeps its parent until
    Qt deletes it: a widget just added to a visible parent has a "show me"
    waiting in the event loop, and one cut loose with setParent(None) before
    that runs is shown as a window of its own, which flashes on screen until it
    is deleted (on Windows it even gets a taskbar preview)."""
    w.hide()
    w.deleteLater()


def clear_layout(lay):
    while lay.count():
        item = lay.takeAt(0)
        w = item.widget()
        if w is not None:
            discard(w)
        elif item.layout() is not None:
            clear_layout(item.layout())


def brand_mark(parent=None):
    return _BrandMark(parent)


class _BrandMark(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(34, 34)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        a = theme.accent()
        g = QLinearGradient(0, 0, 34, 34)
        g.setColorAt(0, theme.with_alpha(a, 0.9))
        g.setColorAt(1, theme.with_alpha(a, 0.45))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(g)
        p.drawRoundedRect(QRectF(0, 0, 34, 34), 9, 9)
        p.drawPixmap(QPointF(8.5, 8.5), icons.pixmap("logo", QColor.fromRgbF(0, 0, 0, 0.8), 17, _dpr(self)))

