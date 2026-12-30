"""Settings, preview files, version, and the window itself."""
import os
import re
import struct

import numpy as np
import pytest
from PySide6.QtCore import QSettings

from conftest import wait_until
from mmm_app import __version__
from mmm_app.model import JobStatus
from mmm_app.settings import Settings
from mmm_app.viewport import PreviewMesh

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_version_matches_version_file():
    with open(os.path.join(ROOT, "VERSION"), encoding="utf-8") as fh:
        assert fh.read().strip() == __version__


def test_every_version_number_is_the_same():
    """Six files hold the version. The engine's two are in every report and log; by the plug-ins' two the app sees that an
    installed copy is older than its own, so one left behind means that nobody is offered the new plug-in."""
    def read(name, pattern):
        with open(os.path.join(ROOT, *name.split("/")), encoding="utf-8") as fh:
            return re.search(pattern, fh.read(), re.M).group(1)
    whole = read("VERSION", r"\A(\S+)")
    found = {n: read(n, r'^__version__ = "([^"]+)"')
             for n in ("desktop/mmm_app/version.py", "engine/mmm/__init__.py", "engine/mms2c/__init__.py")}
    assert found == dict.fromkeys(found, whole)
    # (a test build's ending, 3.1.0-test.1, isn't written into the plug-ins)
    found = {"Fusion": read("fusion_addin/MeshMixS2C/MeshMixS2C.manifest", r'"version": "([^"]+)"'),
             "FreeCAD": read("freecad_addon/MeshMixS2C/package.xml", r"<version>([^<]+)</version>")}
    assert found == dict.fromkeys(found, whole.split("-")[0])


def test_settings_defaults_and_persistence(qapp, tmp_path):
    path = str(tmp_path / "s.ini")
    s = Settings(QSettings(path, QSettings.Format.IniFormat))
    assert (s.preset, s.quality, s.subfolderName, s.splitParts, s.parallelJobs, s.checkUpdates) == \
        ("cad", 0.7, "STEP Files", True, 2, True)
    changed = []
    s.changed.connect(changed.append)
    s.preset = "smooth"
    s.quality = 0.33
    s.replaceExisting = True
    s.parallelJobs = 99
    s.preset = "smooth"  # no change, no signal
    s.sync()
    assert changed == ["preset", "quality", "replaceExisting", "parallelJobs"]
    t = Settings(QSettings(path, QSettings.Format.IniFormat))
    assert (t.preset, t.quality, t.replaceExisting, t.parallelJobs) == ("smooth", 0.33, True, 6)


def test_settings_ignore_bad_values(qapp, tmp_path):
    q = QSettings(str(tmp_path / "bad.ini"), QSettings.Format.IniFormat)
    for k, v in {"preset": "turbo", "quality": "abc", "replaceExisting": "maybe", "parallelJobs": "-3",
                 "unit": "furlong", "maxFaces": "x"}.items():
        q.setValue(k, v)
    s = Settings(q)
    assert (s.preset, s.quality, s.replaceExisting, s.parallelJobs, s.unit, s.maxFaces) == ("cad", 0.7, False, 1, "mm", 0)


def write_preview(path, P, I, L=(), N=None, C=None):
    P = np.asarray(P, np.float32).reshape(-1, 3)
    I = np.asarray(I, np.uint32).reshape(-1, 3)
    L = np.asarray(L, np.float32).reshape(-1, 3)
    N = np.zeros_like(P) if N is None else N
    C = np.full((len(P), 4), 255, np.uint8) if C is None else C
    with open(path, "wb") as fh:
        fh.write(b"MMMP" + struct.pack("<IIII", 1, len(P), len(I), len(L)))
        for a in (P, N, C, I, L):
            fh.write(np.ascontiguousarray(a).tobytes())


def test_preview_mesh_load(tmp_path):
    p = tmp_path / "ok.mmmp"
    write_preview(p, [0, 0, 0, 1, 0, 0, 0, 2, 3], [0, 1, 2], [0, 0, 0, 1, 0, 0])
    m = PreviewMesh.load(str(p))
    assert (m.vertex_count, m.triangle_count, m.line_count) == (3, 1, 2)
    assert list(m.bbox_min) == [0, 0, 0] and list(m.bbox_max) == [1, 2, 3]


def test_preview_mesh_rejects_damaged_files(tmp_path):
    bad_index = tmp_path / "idx.mmmp"
    write_preview(bad_index, [0, 0, 0, 1, 0, 0, 0, 1, 0], [0, 1, 7])
    assert PreviewMesh.load(str(bad_index)) is None
    short = tmp_path / "short.mmmp"
    write_preview(short, [0, 0, 0, 1, 0, 0, 0, 1, 0], [0, 1, 2])
    short.write_bytes(short.read_bytes()[:-5])
    assert PreviewMesh.load(str(short)) is None
    (tmp_path / "junk.mmmp").write_bytes(b"not a preview at all")
    assert PreviewMesh.load(str(tmp_path / "junk.mmmp")) is None
    assert PreviewMesh.load(str(tmp_path / "missing.mmmp")) is None


def add_kinds(path, faces, kinds):
    """The block the engine adds after a result's preview: how many faces of each kind, and each vertex's kind."""
    with open(path, "ab") as fh:
        fh.write(b"KIND" + struct.pack("<I", len(faces)))
        fh.write(np.asarray(faces, np.uint32).tobytes() + np.asarray(kinds, np.uint8).tobytes())


def test_preview_mesh_reads_the_kinds_of_surface(tmp_path):
    from mmm_app.viewport import KINDS

    p = tmp_path / "kinds.mmmp"
    write_preview(p, [0, 0, 0, 1, 0, 0, 0, 2, 3], [0, 1, 2])
    # 2 flat faces, 5 fillets, 1 thread; the three vertices are on a flat, a fillet and a thread
    add_kinds(p, [2, 0, 0, 0, 0, 5, 1, 0, 0], [0, 5, 6])
    m = PreviewMesh.load(str(p))
    assert m.legend() == [("Fillet", KINDS[5][2], 5), ("Flat", KINDS[0][2], 2), ("Thread or helix", KINDS[6][2], 1)]
    colors = m.kind_colors()
    assert colors.shape == (3, 4) and colors.dtype == np.uint8
    assert [tuple(c[:3]) for c in colors] == [tuple(int(round(v * 255)) for v in KINDS[k][2]) for k in (0, 5, 6)]


def test_preview_mesh_without_kinds_has_no_legend(tmp_path):
    """An input mesh's preview, or a result from an older engine: no kinds, so no legend and no colors by type."""
    p = tmp_path / "plain.mmmp"
    write_preview(p, [0, 0, 0, 1, 0, 0, 0, 2, 3], [0, 1, 2])
    m = PreviewMesh.load(str(p))
    assert m.legend() == [] and m.kind_colors() is None
    # a block cut short is left out; the rest of the preview still loads
    add_kinds(p, [1, 0, 0, 0, 0, 0, 0, 0, 0], [0, 0, 0])
    p.write_bytes(p.read_bytes()[:-2])
    m = PreviewMesh.load(str(p))
    assert m is not None and m.vertex_count == 3 and m.kind_colors() is None


def test_a_kind_from_a_newer_engine_is_shown_as_other(tmp_path):
    from mmm_app.viewport import KINDS

    p = tmp_path / "newer.mmmp"
    write_preview(p, [0, 0, 0, 1, 0, 0, 0, 2, 3], [0, 1, 2])
    add_kinds(p, [1] + [0] * (len(KINDS) - 1) + [4], [0, len(KINDS), len(KINDS)])
    m = PreviewMesh.load(str(p))
    assert ("Other", KINDS[-1][2], 4) in m.legend()
    assert tuple(m.kind_colors()[1][:3]) == tuple(int(round(v * 255)) for v in KINDS[-1][2])


@pytest.fixture
def window(qapp, tmp_path, monkeypatch):
    monkeypatch.setenv("MMM_SETTINGS_FILE", str(tmp_path / "window.ini"))
    from mmm_app import theme
    from mmm_app.main_window import MainWindow

    s = Settings()
    qapp.setStyleSheet(theme.stylesheet())
    w = MainWindow(s)
    w.show()
    yield w
    w.updating = True  # skip the "quit without exporting" question
    w.close()


def test_the_colors_button_offers_both_colorings(window, meshes):
    """One named button in the STEP view: one color, by kind of surface, or every face its own; one of them is on."""
    m, s, jp = window.model, window.settings, window.preview.preview
    m.add([meshes["one.stl"]])
    assert wait_until(lambda: m.jobs[0].status == JobStatus.READY)
    m.convert_all()
    assert wait_until(lambda: m.is_idle)
    m.select(m.jobs[0].id)
    assert wait_until(lambda: jp.colors_btn.isVisible())
    assert jp.colors_btn.text() == "Colors" and not jp.colors_btn.isChecked()

    def on():
        return [a.text() for a in jp.colors_menu().actions() if a.isChecked()]

    def pick(name):
        next(a for a in jp.colors_menu().actions() if a.text() == name).trigger()

    assert [a.text() for a in jp.colors_menu().actions()] == ["One color", "By kind of surface", "Every face its own"]
    assert on() == ["One color"]
    pick("By kind of surface")
    assert (s.colorFaces, s.colorByType) == (False, True) and on() == ["By kind of surface"] and jp.colors_btn.isChecked()
    pick("Every face its own")
    assert (s.colorFaces, s.colorByType) == (True, False) and on() == ["Every face its own"] and jp.colors_btn.isChecked()
    pick("One color")
    assert (s.colorFaces, s.colorByType) == (False, False) and not jp.colors_btn.isChecked()
    jp.set_mode("mesh") if hasattr(jp, "set_mode") else jp.segment.set_index(0, emit=True)
    assert wait_until(lambda: not jp.colors_btn.isVisible())


def test_the_mac_app_offers_and_asks_the_same():
    """The two apps are written apart: the presets with their words, the size up to which the unit is asked, and what a custom
    tolerance is measured in are held together here."""
    import re

    from mmm_app.model import ASK_UNIT_BELOW, MM
    from mmm_app.settings import PRESETS

    with open(os.path.join(ROOT, "app", "Sources", "Models.swift"), encoding="utf-8") as fh:
        swift = fh.read()
    assert re.search(r"enum Preset: .*?\{\s*case (.*?)\n", swift, re.S).group(1).split(", ") == [p.value for p in PRESETS]
    for p in PRESETS:
        assert f'return "{p.title}"' in swift and f'return "{p.subtitle}"' in swift
    assert float(re.search(r"askUnitBelow = ([\d.]+)", swift).group(1)) == ASK_UNIT_BELOW
    units = dict(re.findall(r"\.(\w+): ([\d.]+)", re.search(r"millimeters: \[OutputUnit: Double\] = \[(.*?)\]", swift).group(1)))
    assert {k: float(v) for k, v in units.items()} == MM
    assert "String(s.customTolerance * typed / own)" in swift


def test_reverse_scroll_to_zoom(window):
    """Preferences > Controls: scrolling up zooms in, or out when it is reversed; the setting counts at once."""
    from PySide6.QtCore import QPoint

    class Up:
        def angleDelta(self):
            return QPoint(0, 120)

        def accept(self):
            pass

    vp, s = window.preview.preview.viewport, window.settings
    vp.size, vp.dist = 100.0, 100.0
    assert not s.reverseZoom
    vp.wheelEvent(Up())
    closer = vp.dist
    s.reverseZoom = True
    vp.wheelEvent(Up())
    assert closer < 100.0 and vp.dist == pytest.approx(100.0)


def test_the_hint_for_a_sculpted_shape(window, meshes):
    m, s, jp = window.model, window.settings, window.preview.preview
    m.add([meshes["sculpt.stl"], meshes["one.stl"]])
    assert wait_until(lambda: all(j.status == JobStatus.READY and j.hint_task is None for j in m.jobs))
    sculpt, part = m.jobs
    m.select(part.id)
    assert wait_until(lambda: jp.job is part) and not jp.hint_card.isVisible()
    m.select(sculpt.id)
    assert wait_until(lambda: jp.hint_card.isVisible())
    assert jp.hint_text.text() == "This looks like a sculpted shape: Smooth may suit it better."
    jp.hint_btn.click()
    assert sculpt.preset_choice == "smooth" and s.preset == "cad" and part.preset_choice is None
    assert wait_until(lambda: jp.hint_text.text() == "This file is converted with Smooth.") and jp.hint_btn.text() == "Use CAD"
    jp.hint_btn.click()
    assert sculpt.preset_choice is None and wait_until(lambda: jp.hint_btn.text() == "Use Smooth")
    jp.hint_close.click()
    assert wait_until(lambda: not jp.hint_card.isVisible())


def test_two_presets_and_what_moved_in_the_settings(window):
    from PySide6.QtWidgets import QLabel

    panel = window.settings_panel
    assert [c.preset.title for c in panel.preset_cards] == ["CAD", "Smooth"]
    assert list(window.preset_actions) == ["cad", "smooth"]
    assert not hasattr(panel, "repair")
    inside = [w.text() for w in panel.adv_body.findChildren(QLabel)]
    assert "Units" in inside and "Mesh repair" not in inside
    assert panel.unit.currentData() == "mm"
    # nothing in the panel names what was taken out
    assert not [w.text() for w in panel.findChildren(QLabel) if "Mesh repair" in w.text() or w.text() == "Auto"]


def test_window_full_flow(window, meshes, tmp_path):
    """Add, convert, export with a name clash, in the real window."""
    m, s = window.model, window.settings
    s.outputMode = "custom"
    s.outputFolder = str(tmp_path / "out")
    m.add([meshes["one.stl"], meshes["my_parts.3mf"]])
    assert wait_until(lambda: all(j.status == JobStatus.READY for j in m.jobs))
    assert window.settings_panel.convert.text() == "Convert 2 files"
    m.convert_all()
    assert wait_until(lambda: m.is_idle)
    assert window.settings_panel.export.text() == "Export 3 STEP files…"
    os.makedirs(s.outputFolder)
    open(os.path.join(s.outputFolder, "one.step"), "w").close()
    s.replaceExisting = False
    m.request_export(m.unexported_jobs)
    d = window.export_dialog
    assert d is not None and len(d.items) == 3
    d.start_export()
    assert d.clash.isVisible() and d.clash.name.text() == "one 2"
    d.rename_clash()
    assert wait_until(lambda: window.export_dialog is None)
    assert sorted(os.listdir(s.outputFolder)) == ["my_parts - Left.step", "my_parts - Right.step", "one 2.step", "one.step"]
    assert not m.unexported_jobs


def test_export_dialog_replace_and_cancel(window, meshes, tmp_path):
    m, s = window.model, window.settings
    s.outputMode = "custom"
    s.outputFolder = str(tmp_path / "out")
    os.makedirs(s.outputFolder)
    target = os.path.join(s.outputFolder, "one.step")
    with open(target, "w") as fh:
        fh.write("old")
    m.add([meshes["one.stl"]])
    assert wait_until(lambda: m.jobs[0].status == JobStatus.READY)
    m.convert_all()
    assert wait_until(lambda: m.is_idle)
    s.replaceExisting = False
    m.request_export(m.jobs)
    d = window.export_dialog
    d.start_export()
    assert d.clash.isVisible()
    d.cancel_clash()
    assert not d.clash.isVisible() and d.isVisible()
    d.start_export()
    d.replace_clash()
    assert wait_until(lambda: window.export_dialog is None)
    with open(target) as fh:
        assert fh.read() != "old"


def test_export_dialog_needs_folder(window, meshes):
    m, s = window.model, window.settings
    m.add([meshes["one.stl"]])
    assert wait_until(lambda: m.jobs[0].status == JobStatus.READY)
    m.convert_all()
    assert wait_until(lambda: m.is_idle)
    s.outputMode = "custom"
    s.outputFolder = ""
    m.request_export(m.jobs)
    d = window.export_dialog
    assert not d.export_btn.isEnabled() and d.footer_text.text() == "Choose a folder first"
    d.items[0].name = "  "
    s.outputMode = "sameFolder"
    d.refresh_footer()
    assert not d.export_btn.isEnabled()
    d.reject()


def test_accent_change_restyles(window):
    window.settings.accent = "pink"
    from mmm_app import theme

    assert theme.accent().name() == theme.ACCENT_COLORS["pink"].name()


def test_theme_defaults_upgrade_and_bad_values(qapp, tmp_path):
    """New users and 1.6.0 users get Dark with Matte blue; an accent someone chose is
    kept; an unknown theme falls back to Dark."""
    s = Settings(QSettings(str(tmp_path / "new.ini"), QSettings.Format.IniFormat))
    assert (s.theme, s.accent) == ("dark", "matte")
    q = QSettings(str(tmp_path / "old.ini"), QSettings.Format.IniFormat)
    q.setValue("accent", "orange")      # chosen in 1.6.0 (unchosen ones were never stored)
    q.setValue("theme", "neon")
    t = Settings(q)
    assert (t.theme, t.accent) == ("dark", "orange")


def test_theme_change_restyles_live(window):
    from PySide6.QtWidgets import QApplication

    from mmm_app import icons, theme

    window.settings.theme = "light"
    assert theme.current() == "light" and theme.is_light()
    assert theme.TEXT.lightnessF() < 0.3 and theme.CARD.lightnessF() > 0.9
    assert icons.KNOCKOUT == "#ffffff" and theme.ink(0.1).red() == 0
    assert theme.css(theme.TEXT) in QApplication.instance().styleSheet()
    window.settings.accent = "lime"
    # pale accents get a deeper shade on Light, for text and thin lines
    assert theme.accent().lightnessF() < theme.ACCENT_COLORS["lime"].lightnessF()
    window.settings.theme = "original"
    assert not theme.is_light() and theme.BG.name() == "#0a0b0e"
    window.settings.theme = "dark"
    assert theme.BG.name() == "#0e1116"


def test_match_system_follows_the_computer():
    from mmm_app import theme

    assert theme.resolve("system", system_dark=True) == "dark"
    assert theme.resolve("system", system_dark=False) == "light"
    assert theme.resolve("bogus") == "dark"


def test_preview_switches_to_step_view(window, meshes):
    m = window.model
    m.add([meshes["one.stl"]])
    assert wait_until(lambda: m.jobs[0].status == JobStatus.READY)
    jp = window.preview.preview
    assert jp.mode == "mesh"
    m.convert_all()
    assert wait_until(lambda: m.is_idle)
    assert jp.mode == "result" and jp.export_btn.isVisible() and jp.check_pill.isVisible()


def test_repaired_badge(window, meshes):
    """A file the engine had to repair says so; one it couldn't fully repair
    lists what's left."""
    from mmm_app.preview import REPAIRED_TIP

    m = window.model
    m.add([meshes["was_repaired.stl"], meshes["repaired_issues.stl"], meshes["one.stl"]])
    assert wait_until(lambda: all(j.status == JobStatus.READY for j in m.jobs))
    m.convert_all()
    assert wait_until(lambda: m.is_idle)
    jp = window.preview.preview
    by_name = {j.file_name: j for j in m.jobs}
    assert by_name["was_repaired.stl"].result.repaired == ["read back and saved again"]
    assert by_name["one.stl"].result.repaired == []
    m.select(by_name["was_repaired.stl"].id)
    assert wait_until(lambda: jp.check_pill._text == "Repaired automatically")
    tip = jp.check_pill.toolTip()
    assert tip.startswith(REPAIRED_TIP) and "Compared with the mesh: 99.8% of the surface" in tip
    m.select(by_name["repaired_issues.stl"].id)
    assert wait_until(lambda: jp.check_pill._text == "1 thing to check")
    assert jp.check_pill.toolTip().startswith("The app repaired what it could")
    m.select(by_name["one.stl"].id)
    assert wait_until(lambda: jp.check_pill._text == "File checked")


def test_badge_when_the_shape_strays_from_the_mesh(window, meshes):
    m = window.model
    m.add([meshes["rough.stl"]])
    assert wait_until(lambda: all(j.status == JobStatus.READY for j in m.jobs))
    m.convert_all()
    assert wait_until(lambda: m.is_idle)
    jp = window.preview.preview
    m.select(m.jobs[0].id)
    assert wait_until(lambda: jp.check_pill._text == "Doesn't match the mesh everywhere")
    assert "the largest gap is 1.3 mm" in jp.check_pill.toolTip()


def test_fine_detail_estimate_matches_engine():
    import sys

    sys.path.insert(0, os.path.join(ROOT, "engine"))
    smooth = pytest.importorskip("mmm.smooth")
    from mmm_app import detail

    assert (detail.FINE_START, detail.FINE_TRIS_PER_CAGE_VERT, detail.FINE_MAX_CAGE) == (
        smooth.FINE_START, smooth.FINE_TRIS_PER_CAGE_VERT, smooth.FINE_MAX_CAGE)
    for n in (10_000, 600_000, 2_060_000, 20_000_000):
        for q in (0.0, 0.7, 0.85, 0.9, 0.97, 1.0):
            assert detail.fine_patches(n, q) == 4 * smooth.fine_cage_budget(n, q)


def test_fine_detail_mac_app_matches():
    """The Mac app has its own copy of the numbers (app/Sources/Models.swift)."""
    import re

    from mmm_app import detail

    with open(os.path.join(ROOT, "app", "Sources", "Models.swift"), encoding="utf-8") as fh:
        swift = fh.read()

    def const(name):
        return float(re.search(rf"static let {name} = ([0-9.]+)", swift).group(1))

    assert const("start") == detail.FINE_START
    assert const("trianglesPerCageVertex") == detail.FINE_TRIS_PER_CAGE_VERT
    assert const("maxCage") == detail.FINE_MAX_CAGE
    assert const("kbPerPatch") == detail.KB_PER_PATCH
    assert const("normalPatches") == detail.NORMAL_PATCHES
    assert const("warnRatio") == detail.WARN_RATIO


@pytest.mark.parametrize("stored", ["auto", "precise", "exact", "smooth", "cad"])
def test_a_preset_an_older_app_stored(qapp, tmp_path, stored):
    """The app has two presets: whatever else a version before 3.1 stored (Auto for nearly everybody) becomes CAD."""
    from mmm_app.settings import PRESETS, Settings, preset_title

    store = QSettings(str(tmp_path / "old.ini"), QSettings.Format.IniFormat)
    store.setValue("preset", stored)
    assert [p.value for p in PRESETS] == ["cad", "smooth"]
    assert Settings(store).preset == ("smooth" if stored == "smooth" else "cad")
    assert preset_title("precise") == "Precise"     # (a result an older engine reported still reads rightly)


@pytest.mark.parametrize("stored", ["off", "aggressive", "auto"])
def test_a_stored_mesh_repair_is_ignored(qapp, tmp_path, stored):
    from mmm_app.settings import Settings

    store = QSettings(str(tmp_path / "old.ini"), QSettings.Format.IniFormat)
    store.setValue("repair", stored)
    s = Settings(store)
    assert "repair" not in s.fields() and not hasattr(s, "repair")


def test_fine_detail_estimate():
    from mmm_app import detail

    assert detail.estimate(2_060_000, 0.7, "smooth") is None  # default quality: no fine detail
    patches, mb = detail.estimate(2_060_000, 1.0, "smooth")
    assert patches > 150_000 and 80 < mb < 200
    assert detail.estimate(2_060_000, 1.0, "cad") is None
    assert detail.estimate(2_060_000, 1.0, "smooth", max_faces=4000) is None
    assert detail.estimate(100_000, 1.0, "smooth") is None  # small meshes stay normal
    assert detail.estimate(None, 1.0, "smooth") is None


def test_fine_detail_warning_in_panel(window, meshes):
    """Only Smooth has the detail slider, so only Smooth at its top warns of a big file."""
    m, s, panel = window.model, window.settings, window.settings_panel
    s.preset = "smooth"
    s.quality = 1.0
    m.add([meshes["one.stl"]])
    assert wait_until(lambda: all(j.status == JobStatus.READY for j in m.jobs))
    assert panel.detail_warning.isHidden()
    m.add([meshes["dense_sculpt.stl"]])
    assert wait_until(lambda: all(j.status == JobStatus.READY for j in m.jobs))
    assert not panel.detail_warning.isHidden()
    text = panel.detail_text.text()
    assert "dense_sculpt.stl" in text and "million triangles" in text and " MB" in text
    s.quality = 0.7
    assert panel.detail_warning.isHidden()
    s.quality = 1.0
    s.preset = "cad"                                    # the quality comes from the size there
    assert panel.detail_warning.isHidden()
    s.preset = "smooth"
    assert not panel.detail_warning.isHidden()
    m.remove(next(j for j in m.jobs if "dense" in j.path))
    assert wait_until(lambda: panel.detail_warning.isHidden())


def test_quality_slider_only_for_smooth(window, meshes):
    """CAD takes the quality from each file's size and hides the slider
    (the owners, 2026-11-01); Smooth shows it and uses it for every file."""
    m, s, panel = window.model, window.settings, window.settings_panel
    s.quality = 0.4
    m.add([meshes["dense_sculpt.stl"]])
    assert wait_until(lambda: all(j.status == JobStatus.READY for j in m.jobs))
    m.select(m.jobs[0].id)
    s.preset = "cad"
    panel.refresh()
    assert panel.quality_card.isHidden()
    assert s.quality_for(m.jobs[0].triangles) == 0.6
    s.preset = "smooth"
    panel.refresh()
    assert not panel.quality_card.isHidden() and panel.slider.value() == 400
    panel.slider.setValue(250)
    assert s.quality == 0.25 and s.quality_for(m.jobs[0].triangles) == 0.25
    assert panel.quality_word.text() == "Fast"


def test_choosing_the_valid_version(window, meshes):
    m = window.model
    m.add([meshes["rough_twoways.stl"], meshes["one.stl"]])
    assert wait_until(lambda: all(j.status == JobStatus.READY for j in m.jobs))
    m.convert_all()
    assert wait_until(lambda: m.is_idle)
    jp = window.preview.preview
    job = next(j for j in m.jobs if j.file_name == "rough_twoways.stl")
    m.select(job.id)
    assert wait_until(lambda: jp.choice_card.isVisible())
    assert "Two versions" in jp.choice_title.text() and "Valid solid" in jp.choice_text.text()
    assert jp.closest_btn.isChecked() and not jp.valid_btn.isChecked()
    assert jp.check_pill._text == "Problem found" and jp.out_path() == job.output_preview
    jp.valid_btn.click()
    assert job.result.use_alternative and jp.valid_btn.isChecked() and not jp.closest_btn.isChecked()
    assert jp.out_path() == job.result.alternative.preview
    assert wait_until(lambda: jp.check_pill._text != "Problem found")
    jp.closest_btn.click()
    assert not job.result.use_alternative
    # a file with nothing to choose shows no choice
    m.select(next(j for j in m.jobs if j.file_name == "one.stl").id)
    assert wait_until(lambda: not jp.choice_card.isVisible())


def test_long_lists_of_touching_parts_are_cut_short():
    """A 3MF of 334 touching parts listed every name in the question, and
    its buttons were off the screen."""
    from mmm_app.main_window import short_name_list

    assert short_name_list([["A", "B"], ["C"]]) == "A, B; C"
    names = [[f"Body{i}" for i in range(334)]]
    text = short_name_list(names)
    assert text == "Body0, Body1, Body2, Body3, Body4, Body5, Body6, Body7 and 326 more"
    assert short_name_list([["A", "B", "C"], ["D", "E"]], limit=4) == "A, B, C; D and 1 more"


def test_open_window_starts_in_the_last_folder(settings, tmp_path):
    """Add Files opens where the last one picked from, while that folder exists;
    else the selected file's folder, else the home folder."""
    from types import SimpleNamespace

    from mmm_app.main_window import MainWindow
    last = tmp_path / "meshes"
    last.mkdir()
    job = SimpleNamespace(path=str(tmp_path / "other" / "a.stl"))
    fake = SimpleNamespace(settings=settings, model=SimpleNamespace(selected_job=job))
    assert settings.lastOpenFolder == ""
    assert MainWindow._last_dir(fake) == str(tmp_path / "other")
    settings.lastOpenFolder = str(last)
    assert MainWindow._last_dir(fake) == str(last)
    last.rmdir()                       # (gone: back to the selected file's folder)
    assert MainWindow._last_dir(fake) == str(tmp_path / "other")
    fake.model.selected_job = None
    assert MainWindow._last_dir(fake) == os.path.expanduser("~")
