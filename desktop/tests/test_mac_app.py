"""The Mac app is written apart, in Swift, and can't be run here: what both apps must have in common, held together by its source.
(The presets, the question on the unit and the credits are in test_misc.py and test_credits.py.)"""
import os
import re

import pytest

SOURCES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "app", "Sources")


def swift(name):
    with open(os.path.join(SOURCES, name + ".swift"), encoding="utf-8") as fh:
        return fh.read()


@pytest.fixture(scope="module")
def models():
    return swift("Models")


def test_states_have_the_same_names(models):
    from mmm_app.model import JobStatus

    body = re.search(r"enum JobStatus: Equatable \{(.*?)\n\}", models, re.S).group(1)
    assert set(re.findall(r'case \.\w+: return "(.*?)"', body)) == {s.title for s in JobStatus}


def test_files_that_state_their_unit(models):
    from mmm_app.model import STATED_UNIT

    found = re.search(r"statedUnit: \[String: OutputUnit\] = \[(.*?)\]", models).group(1)
    assert dict(re.findall(r'"(\w+)": \.(\w+)', found)) == STATED_UNIT


def test_advice_is_the_same(models):
    from mmm_app.model import crash_message, unreadable_message
    from mmm_app.settings import FACETED_TIP

    for said in (FACETED_TIP, unreadable_message(3), unreadable_message(0), crash_message(3).replace("3", "\\(status)"),
                 "Move the slider toward Better, or try CAD.", "The other preset, Smooth, may do better.",
                 "If that is too big, scale it in the program that made it."):
        assert said in models, said


# ---------------------------------------------------------------- the looks: one palette, one grid, five text sizes

NAMES = {"bg": "BG", "panel": "PANEL", "card": "CARD", "cardHover": "CARD_HOVER", "text": "TEXT", "textDim": "TEXT_DIM",
         "textFaint": "TEXT_FAINT", "good": "GOOD", "warn": "WARN", "bad": "BAD"}


def color(written):
    """A colour of Theme.swift as Qt has it."""
    from mmm_app import theme

    m = re.fullmatch(r"hex\(0x(\w{6})\)", written)
    if m:
        return theme.hexc("#" + m.group(1))
    m = re.fullmatch(r"Color\.white\.opacity\(([\d.]+)\)", written)
    if m:
        return theme.white(float(m.group(1)))
    return theme.rgbf(*(float(v) for v in re.fullmatch(r"Color\(red: ([\d.]+), green: ([\d.]+), blue: ([\d.]+)\)", written).groups()))


@pytest.mark.parametrize("name", ["dark", "light", "original"])
def test_the_themes_have_the_same_colors(name):
    from mmm_app import theme

    body = re.search(rf'name: "{name}", (.*?)viewportTop', swift("Theme"), re.S).group(1)
    found = dict(re.findall(r"(\w+): (hex\(0x\w+\)|Color\([^)]*\)|Color\.\w+\.opacity\([\d.]+\))", body))
    apart = {k: found[k] for k, v in NAMES.items() if color(found[k]).getRgb() != theme.THEMES[name][v].getRgb()}
    assert apart == {}


def test_the_accents_have_the_same_colors():
    """Those of Light, dark enough to be read (test_contrast.py holds that for both apps)."""
    from mmm_app import theme

    found = dict(re.findall(r"case \.(\w+): return (hex\(0x\w+\))", swift("Theme")))
    assert {k: color(v).name() for k, v in found.items()} == {k: v.name() for k, v in theme.LIGHT_ACCENTS.items()}


def test_the_spacing_grid_and_the_text_sizes():
    from mmm_app import theme

    grid = dict(re.findall(r"static let (tight|gap|pad|edge): CGFloat = (\d+)", swift("Theme")))
    assert [int(grid[k]) for k in ("tight", "gap", "pad", "edge")] == [theme.TIGHT, theme.GAP, theme.PAD, theme.EDGE]
    odd = []
    for name in ("Theme", "Panels", "ContentView", "Export", "UpdateView", "Credits", "FusionAddinRow"):
        text = swift(name)
        for m in re.finditer(r"\.system\(size: ([\d.]+)", text):
            before = text[:m.start()]
            if before.rfind("Image(") > max(before.rfind("Text("), before.rfind("Label("), before.rfind("configuration.label")):
                continue        # (a drawing's size, not a text's)
            if float(m.group(1)) not in theme.TEXT_SIZES:
                odd.append((name, before.count("\n") + 1, m.group(1)))
    assert odd == []


def test_the_kinds_of_surface_have_the_same_names_and_colors():
    """The preview file holds places in this list, so the order counts too."""
    from mmm_app.viewport import KINDS

    found = re.findall(r'SurfaceKind\("(\w+)", "([^"]+)", ([\d.]+), ([\d.]+), ([\d.]+)\)', swift("Viewport"))
    assert [(k, name, tuple(float(v) for v in rgb)) for k, name, *rgb in found] == list(KINDS)


def test_the_ways_to_color_the_faces_have_the_same_words():
    from mmm_app.preview import COLORINGS

    body = re.search(r"enum FaceColoring: CaseIterable \{(.*?)\n\}", swift("Viewport"), re.S).group(1)
    said = re.findall(r'case \.\w+: return "(.*?)"', body)
    assert said == [c[2] for c in COLORINGS] + [c[3] for c in COLORINGS]
