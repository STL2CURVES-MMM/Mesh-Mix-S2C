"""Small words can be read in every theme and with every accent: at least 4.5 to 1 against what they stand on (WCAG 2 AA). The
help texts had 2.7 to 3.8, and "File checked" 2.7 in Light."""
import pytest
from PySide6.QtGui import QColor

from mmm_app import theme

GROUNDS = ("BG", "PANEL", "CARD", "CARD_HOVER")


def over(c, ground):
    """A half-transparent colour as it looks on the ground."""
    a = c.alphaF()
    return QColor.fromRgbF(*(min(1.0, x * a + y * (1 - a)) for x, y in zip(c.getRgbF()[:3], ground.getRgbF()[:3])))


def luminance(c):
    r, g, b = (v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c.getRgbF()[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(words, ground):
    a, b = sorted((luminance(over(words, ground)), luminance(ground)))
    return (b + 0.05) / (a + 0.05)


@pytest.fixture(params=["dark", "light", "original"])
def look(request, qapp):
    theme.apply_theme(request.param)
    yield request.param
    theme.apply_theme("dark")
    theme.set_accent("matte")


def test_the_measure_itself():
    assert contrast(QColor("#000000"), QColor("#ffffff")) == pytest.approx(21.0)
    assert contrast(QColor("#767676"), QColor("#ffffff")) == pytest.approx(4.54, abs=0.01)     # (the well-known least grey)


def test_words_on_every_ground(look):
    low = {(t, g): round(contrast(getattr(theme, t), getattr(theme, g)), 2)
           for t in ("TEXT", "TEXT_DIM", "TEXT_FAINT", "GOOD", "WARN", "BAD") for g in GROUNDS
           if contrast(getattr(theme, t), getattr(theme, g)) < theme.CONTRAST}
    assert low == {}


def test_pills_and_the_words_on_a_filled_button(look):
    """A pill's words stand on a wash of their own colour (widgets.Pill), a button's on the accent (widgets.AccentButton)."""
    colors = {t: getattr(theme, t) for t in ("GOOD", "WARN", "BAD")}
    low = {}
    for a in theme.ACCENT_COLORS:
        theme.set_accent(a)
        colors[a] = theme.accent()
        words = contrast(theme.with_alpha(theme.on_accent(), 0.88), theme.accent())
        if words < theme.CONTRAST:
            low["on " + a] = round(words, 2)
    for name, c in colors.items():
        r = contrast(c, over(theme.with_alpha(c, 0.12), theme.BG))
        if r < theme.CONTRAST:
            low[name] = round(r, 2)
    assert low == {}
