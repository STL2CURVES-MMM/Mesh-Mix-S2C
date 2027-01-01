"""(2026-12-28; DESIGN_SLICER_PARTS, standing on): what a slicer's project marks as a modifier, a support
helper or a negative volume is no material, also where PrusaSlicer wrote the project (all volumes of an object in one mesh, told apart by
Metadata/Slic3r_PE_model.config), and the user is told of the holes left out. The projects are made here; no mesh is stored."""
import collections
import math
import zipfile

import numpy as np
import pytest

import mms2c  # noqa: F401
from mms2c import merged, read3mf
from mmm import pipeline as mpipe, precision, threemf
from mmm.report import Reporter

HEAD = ('<model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06">')
ONE = "1 0 0 0 1 0 0 0 1 "


@pytest.fixture(params=[True, False], ids=["on", "off"])
def cured(request, monkeypatch):
    _switch(monkeypatch, request.param)
    return request.param


def _switch(monkeypatch, on):
    monkeypatch.setattr(read3mf, "SLICER_PARTS", on)
    monkeypatch.setattr(threemf, "SLICER_PARTS", on)


class Heard(Reporter):
    def __init__(self):
        super().__init__(quiet=True)
        self.warned = []

    def warn(self, message):
        self.warned.append(message)


def _box(size, at=(0, 0, 0)):
    V = np.array([[x, y, z] for z in (0, 1) for y in (0, 1) for x in (0, 1)], float) * size + at
    return V, np.array([[0, 2, 1], [1, 2, 3], [4, 5, 6], [5, 7, 6], [0, 1, 4], [1, 5, 4], [2, 6, 3], [3, 6, 7], [0, 4, 2], [2, 4, 6], [1, 3, 5], [3, 7, 5]])


def _ball(step, at):
    import trimesh
    s = trimesh.creation.icosphere(3, radius=20.0)
    return np.round((np.asarray(s.vertices) * [1.0, 1.013, 0.991] + at) / step) * step, np.asarray(s.faces)


def _mesh(V, F):
    return ("<mesh><vertices>" + "".join('<vertex x="%.9g" y="%.9g" z="%.9g"/>' % tuple(p) for p in V) + "</vertices><triangles>"
            + "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(t) for t in F) + "</triangles></mesh>")


PLATE, BOSS = ("plate", *_box((40, 40, 10)), "ModelPart"), ("boss", *_box((10, 10, 10), (0, 0, 10)), "ModelPart")
HOLE = ("hole", *_box((6, 6, 20), (20, 20, -5)), "NegativeVolume")
HELPERS = [("walls", *_box((12, 12, 10), (17, 17, 0)), "ParameterModifier"), ("blocker", *_box((5, 5, 5), (50, 0, 0)), "SupportBlocker"),
           ("enforcer", *_box((5, 5, 5), (60, 0, 0)), "SupportEnforcer")]


def _prusa(path, volumes, copies=1, ranges=None, orphan=False):
    """As PrusaSlicer writes it. copies: further ones are objects made of the first, and the notes don't name them. ranges: (first, last)
    of each volume as the notes have it, where another program has changed the mesh. orphan: a corner no triangle uses."""
    V, F, notes, nv, nt = [], [], "", 0, 0
    for k, (name, v, f, kind) in enumerate(volumes):
        first, last = ranges[k] if ranges else (nt, nt + len(f) - 1)
        notes += (f'<volume firstid="{first}" lastid="{last}"><metadata type="volume" key="name" value="{name}"/>'
                  + ('<metadata type="volume" key="modifier" value="1"/>' if kind == "ParameterModifier" else "")
                  + f'<metadata type="volume" key="volume_type" value="{kind}"/></volume>')
        V.append(v)
        F.append(f + nv)
        nv, nt = nv + len(v), nt + len(f)
    V = np.vstack(V + ([[[99.0, 99.0, 99.0]]] if orphan else []))
    more = "".join(f'<object id="{k}" type="model"><components><component objectid="1"/></components></object>' for k in range(2, copies + 1))
    build = "".join(f'<item objectid="{k}" transform="{ONE}{100 * k} 0 0"/>' for k in range(1, copies + 1))
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("3D/3dmodel.model", HEAD + f'<resources><object id="1" type="model">{_mesh(V, np.vstack(F))}</object>{more}</resources><build>{build}</build></model>')
        z.writestr("Metadata/Slic3r_PE_model.config", f'<config><object id="1" instances_count="{copies}"><metadata type="object" key="name" value="bracket"/>{notes}</object></config>')
    return str(path)


def _bambu(path, parts):
    """As Bambu Studio writes it: every part an object of its own, those that are no material typed "other"."""
    held = "".join(f'<object id="{k}" type="{"model" if p[3] == "normal_part" else "other"}">{_mesh(p[1], p[2])}</object>' for k, p in enumerate(parts, 1))
    comps = "".join(f'<component p:path="/3D/Objects/o.model" objectid="{k}" transform="{ONE}0 0 0"/>' for k in range(1, len(parts) + 1))
    notes = "".join(f'<part id="{k}" subtype="{p[3]}"><metadata key="name" value="{p[0]}"/></part>' for k, p in enumerate(parts, 1))
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("3D/3dmodel.model", HEAD + f'<resources><object id="99" type="model"><components>{comps}</components></object></resources>'
                   f'<build><item objectid="99" transform="{ONE}128 128 2"/></build></model>')
        z.writestr("3D/Objects/o.model", HEAD + f"<resources>{held}</resources><build/></model>")
        z.writestr("Metadata/model_settings.config", f'<config><object id="99"><metadata key="name" value="thing"/>{notes}</object></config>')
    return str(path)


def _volume(T):
    return float(np.einsum("ij,ij->i", T[:, 0], np.cross(T[:, 1], T[:, 2])).sum() / 6)


def _material(path):
    """The volumes of material by read3mf's labels, object by object."""
    return [[round(_volume(P[T[L == k]]), 6) for k in np.unique(L)] for _, P, T, L in read3mf.read_3mf(path)]


def _by_threemf(path, layout):
    return [round(_volume(p.tris), 6) for p in threemf.read_3mf(path, layout=layout)]


def test_only_the_real_volumes_are_material_each_a_part(tmp_path, cured):
    path = _prusa(tmp_path / "p.3mf", [PLATE, BOSS, HOLE, *HELPERS])
    every = 16000 + 1000 + 720 + 1440 + 125 + 125
    assert _material(path) == ([[16000, 1000]] if cured else [[every]])
    assert _by_threemf(path, "plate") == [16000, 1000]
    if cured:
        (name, P, T, _), = read3mf.read_3mf(path)
        assert name == "bracket" and len(P) == 16                    # (no corner of the hole or a helper is left)
        assert np.array_equal(P[T], np.vstack([PLATE[1][PLATE[2]], BOSS[1][BOSS[2]]]) + [100, 0, 0])      # (the triangles in the file's order)


def test_a_second_copy_is_read_as_the_first(tmp_path, cured):
    """An object made of the first, which the notes don't name: in both readers. Split into parts it was one part more, helpers and all."""
    path = _prusa(tmp_path / "p.3mf", [PLATE, BOSS, HOLE, *HELPERS], copies=2)
    every = 16000 + 1000 + 720 + 1440 + 125 + 125
    assert _material(path) == ([[16000, 1000]] * 2 if cured else [[every]] * 2)
    assert _by_threemf(path, "plate") == ([16000, 1000] * 2 if cured else [16000, 1000, every])
    assert _by_threemf(path, "parts") == ([16000, 1000] if cured else [16000, 1000, every])


UNSURE = "The slicer's notes on which parts of this project are solid don't fit its mesh exactly"
NOTHING = ("empty", np.zeros((0, 3)), np.zeros((0, 3), int), "ParameterModifier")


@pytest.mark.parametrize("volumes, ranges, told", [
    ([PLATE, BOSS, HOLE], [(0, 11), (12, 23), (24, 36)], True), ([PLATE, BOSS, HOLE], [(0, 11), (12, 23), (24, 34)], True),
    ([PLATE, BOSS, HOLE], [(0, 12), (13, 24), (25, 36)], True), ([PLATE, BOSS, HOLE], [(0, 12), (12, 24), (24, 36)], True),
    ([HOLE, BOSS, PLATE], [(0, 10), (11, 22), (23, 34)], True), ([PLATE, HOLE, BOSS], [(0, 11), (12, 23), (0, -1)], True),
    ([PLATE, BOSS, HOLE, NOTHING], None, False), ([PLATE, NOTHING, BOSS, HOLE], None, False)],
    ids=["one triangle fewer", "one more", "one gone from the first", "they overlap", "one more in the first", "a volume nobody notes", "an empty one last", "an empty one between"])
def test_notes_that_do_not_fit_are_followed_as_far_as_they_go(tmp_path, cured, volumes, ranges, told):
    """Thrown away instead, they let the hole in as a plug in a split project too, which without the switch is right for one triangle, and
    the warning was gone. The plate's readers agree, and the user is told where another program has changed the mesh."""
    path = _prusa(tmp_path / "p.3mf", volumes, ranges=ranges)
    if not cured:
        assert _material(path) == [[17720]]
        return
    assert sorted(_material(path)[0]) == [1000, 16000]
    left = collections.Counter()
    read3mf.read_3mf(path, left=left)
    assert sorted(why for why, _ in left) == ["negative"] + ["unsure"] * told
    for layout in ("parts", "plate"):
        heard = Heard()
        assert sorted(round(_volume(p.tris), 6) for p in threemf.read_3mf(path, layout=layout, report=heard)) == [1000, 16000]
        assert [w[:len(UNSURE)] for w in heard.warned].count(UNSURE) == told and any(w.startswith("1 negative part(s)") for w in heard.warned)


def test_the_notes_order_is_no_matter(tmp_path, cured):
    """Out of order they still fit: each volume's triangles are its own, exactly as noted."""
    vols, T = [(12, 23, "modelpart", "b"), (0, 11, "modelpart", "a")], np.vstack([PLATE[2], BOSS[2] + 8])
    assert threemf.volume_ranges(vols, T) == ([(slice(12, 24), "modelpart", "b"), (slice(0, 12), "modelpart", "a")], True)
    assert threemf.volume_ranges(None, T) == threemf.volume_ranges([(0, -1, "modelpart", "")], T) == ([], True)


def test_the_notes_are_the_root_files(tmp_path, cured):
    """An object of the same number in another model file is another object."""
    path = _prusa(tmp_path / "p.3mf", [PLATE, HOLE])
    with zipfile.ZipFile(path) as z:
        held = {n: z.read(n).decode() for n in z.namelist()}
    held["3D/3dmodel.model"] = held["3D/3dmodel.model"].replace("</resources><build>", '<object id="2" type="model"><components><component p:path="/3D/o.model" objectid="1"/>'
                                                                '</components></object></resources><build><item objectid="2"/>')
    held["3D/o.model"] = HEAD + f'<resources><object id="1" type="model">{_mesh(*(np.vstack(x) for x in ((PLATE[1], HOLE[1]), (PLATE[2], HOLE[2] + 8))))}</object></resources><build/></model>'
    with zipfile.ZipFile(path, "w") as z:
        for n, t in held.items():
            z.writestr(n, t)
    assert _material(path) == ([[16720], [16000]] if cured else [[16720], [16720]])
    assert _by_threemf(path, "plate") == [16720, 16000]


def _split(path, tmp_path, monkeypatch, report=None):
    """What a split project's parts are handed; nothing is converted."""
    got = []

    def turn(jobs, *a, **k):
        for j in jobs:
            got.append(j)
            yield None, 0.0, ValueError("not converted here")

    for name in ("PARTS_AT_ONCE", "PARTS_SMALL_FIRST", "PARTS_FRONTS_FIRST"):
        monkeypatch.setattr(merged, name, False)
    monkeypatch.setattr(merged, "_parts_in_turn", turn)
    with pytest.raises(mpipe.ConversionError):
        merged._convert_parts(path, str(tmp_path / "out.step"), None, report, "auto", mpipe.Options(split=True))
    return got


@pytest.mark.parametrize("slicer", ["prusa", "bambu"])
def test_the_user_is_told_of_the_holes_left_out(tmp_path, monkeypatch, cured, slicer):
    name = {"ModelPart": "normal_part", "NegativeVolume": "negative_part", "ParameterModifier": "modifier_part"}
    parts = [PLATE, BOSS, HOLE, HELPERS[0]]
    path = _prusa(tmp_path / "p.3mf", parts) if slicer == "prusa" else _bambu(tmp_path / "p.3mf", [(*p[:3], name[p[3]]) for p in parts])
    words = "1 negative part(s) from the slicer (shapes that cut holes) were ignored, so those holes are not in the STEP file."
    whole, split, listed = Heard(), Heard(), Heard()
    merged.front(path, mpipe.Options(), whole)
    _split(path, tmp_path, monkeypatch, split)
    threemf.read_3mf(path, report=listed)
    assert whole.warned.count(words) == split.warned.count(words) == (1 if cured else 0)
    assert listed.warned.count(words) == (1 if cured or slicer == "prusa" else 0)        # (typed "other", Bambu's was not even counted)


def test_what_is_left_out_is_told_once(tmp_path, monkeypatch, cured):
    """Where our front end fails, MMM's reader reads the project again and tells it. Split, each part is converted once, so a hole of
    an object that stands on the plate three times is one; on the whole plate three are missing."""
    path = _prusa(tmp_path / "p.3mf", [PLATE, HOLE], copies=3)
    negative = lambda heard: [int(w.split()[0]) for w in heard.warned if "negative part(s)" in w]
    whole, split, listed, failed = Heard(), Heard(), Heard(), Heard()
    merged.front(path, mpipe.Options(), whole)
    _split(_prusa(tmp_path / "two.3mf", [PLATE, BOSS, HOLE], copies=3), tmp_path, monkeypatch, split)
    threemf.read_3mf(path, report=listed)
    monkeypatch.setattr(merged, "_fit_surfaces", lambda *a, **k: 1 / 0)
    monkeypatch.setattr(merged.faults, "caught", lambda e: None)
    merged.front(path, mpipe.Options(layout="plate"), failed)
    assert [negative(h) for h in (whole, split, listed, failed)] == ([[3], [1], [1], [3]] if cured else [[], [], [1], [1]])


def test_each_volume_is_read_at_its_own_step(tmp_path, monkeypatch, cured):
    """Two volumes of one written mesh, rounded to different steps: a split part takes its own volume's, and the plate's too."""
    monkeypatch.setattr(precision, "GRID_STEP", True)
    monkeypatch.setattr(merged, "PART_STEP", True)
    path = _prusa(tmp_path / "p.3mf", [("a", *_ball(0.002, (1.2345678, 0.7654321, 0.3141593)), "ModelPart"),
                                       ("b", *_ball(0.01, (81.2345678, 0.7654321, 0.3141593)), "ModelPart"), HOLE])
    steps = [j.writer.step for j in _split(path, tmp_path, monkeypatch)]
    assert [s["step"] for s in steps] == pytest.approx([0.002, 0.01], rel=1e-5)
    if cured:
        assert not any(s.get("own") for s in steps)                 # (the written volume's, not one read from the part's own corners)
        objects, raws = read3mf.read_3mf(path, with_raw=True)
        assert [r[0].at for r in raws[0]] == [("3D/3dmodel.model", "1", 0), ("3D/3dmodel.model", "1", 1)]
        assert [len(r[0]) for r in raws[0]] == [642, 642] and all(r[0].tris.max() == 641 for r in raws[0])
    precision.set_file(None, pin=False)


@pytest.mark.parametrize("what", ["prusa, one volume", "bambu", "plain"])
def test_sound_projects_read_as_before_to_the_last_bit(tmp_path, monkeypatch, what):
    turn = f"{math.cos(0.3)} {math.sin(0.3)} 0 {-math.sin(0.3)} {math.cos(0.3)} 0 0 0 1 "
    ball = ("ball", *_ball(0.002, (1.2345678, 0.7654321, 0.3141593)), "ModelPart")
    if what == "prusa, one volume":
        path = _prusa(tmp_path / "p.3mf", [ball], copies=2, orphan=True)
    elif what == "bambu":
        path = _bambu(tmp_path / "p.3mf", [(*ball[:3], "normal_part"), (*BOSS[:3], "normal_part")])
    else:
        path = str(tmp_path / "p.3mf")
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("3D/3dmodel.model", HEAD + f'<resources><object id="1" type="model">{_mesh(*ball[1:3])}</object><object id="2" type="model">{_mesh(*BOSS[1:3])}'
                       f'</object></resources><build><item objectid="1" transform="{turn}5 6 7"/><item objectid="2"/></build></model>')
    got = []
    for on in (False, True):
        _switch(monkeypatch, on)
        objects, raws = read3mf.read_3mf(path, with_raw=True)
        got.append([a for (_, *arrays), elems in zip(objects, raws) for a in (*arrays, *(x for r, s, M in elems for x in (np.asarray(r), r.tris, M)))]
                   + [p.tris for lay in ("parts", "plate") for p in threemf.read_3mf(path, layout=lay)] + list(merged._plate(path)))
    assert len(got[0]) == len(got[1])
    assert all(np.array_equal(a, b) for a, b in zip(*got))
    precision.set_file(None)
