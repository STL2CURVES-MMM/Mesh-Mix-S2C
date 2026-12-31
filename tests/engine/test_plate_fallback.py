"""(2026-12-28; DESIGN_PLATE_FALLBACK, standing on): a 3MF plate converted without our front
end (it failed, or the model's size is outside what it works at) is still the whole plate, every copy at its place, in one file."""
import zipfile

import numpy as np
import pytest

import mms2c  # noqa: F401
from mms2c import merged
from mmm import pipeline as mpipe, precision
from mmm.meshio import load_and_prepare
from mmm.report import NULL


@pytest.fixture(params=[True, False], ids=["on", "off"])
def cured(request, monkeypatch):
    monkeypatch.setattr(merged, "PLATE_FALLBACK", request.param)
    yield request.param
    precision.set_file(None, pin=False)


def _plate(path, size=1.0):
    """One object, a box 40 x 20 x 10, four times on the plate."""
    F = [(0, 2, 1), (1, 2, 3), (4, 5, 6), (5, 7, 6), (0, 1, 4), (1, 5, 4), (2, 6, 3), (3, 6, 7), (0, 4, 2), (2, 4, 6), (1, 3, 5), (3, 7, 5)]
    held = ('<object id="1" type="model"><mesh><vertices>'
            + "".join(f'<vertex x="{x * 40 * size}" y="{y * 20 * size}" z="{z * 10 * size}"/>' for z in (0, 1) for y in (0, 1) for x in (0, 1)) + "</vertices><triangles>"
            + "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % t for t in F) + "</triangles></mesh></object>")
    items = "".join(f'<item objectid="1" transform="1 0 0 0 1 0 0 0 1 {60 * k * size} {5 * size} 0"/>' for k in range(4))
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("3D/3dmodel.model", '<model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
                   f"<resources>{held}</resources><build>{items}</build></model>")
    return str(path)


def _reaches(path, tmp_path, monkeypatch, split):
    """The low corner of each body that MMM's pipeline would convert, whether it would save them to several files, and whether our front end was asked."""
    got = []

    def convert(src, out, opts, report, front=None):
        if front is not None:
            bodies, info, _ = front(src, opts, report)
        else:       # (as pipeline.convert reads it then)
            bodies, info = load_and_prepare(src, repair=opts.repair, remove_debris=opts.remove_debris, report=report, layout=opts.layout,
                                            merge=opts.merge_overlaps, touching=opts.touching_parts)
        got.append(([np.vstack([s.V for s in b]).min(0).tolist() for b in bodies], bool(opts.split and info.parts > 1), front is not None))
        return {}

    monkeypatch.setattr(mpipe, "convert", convert)
    merged.convert_file(path, str(tmp_path / "p.step"), None, NULL, base=mpipe.Options(split=split))
    return got[0]


PLACES = [[0, 5, 0], [60, 5, 0], [120, 5, 0], [180, 5, 0]]


@pytest.mark.parametrize("split", [False, True], ids=["whole", "split asked"])
def test_when_our_front_end_fails(tmp_path, monkeypatch, cured, split):
    def fails(parts):
        raise ValueError("made to fail")

    monkeypatch.setattr(merged, "_fit_surfaces", fails)
    bodies, apart, asked = _reaches(_plate(tmp_path / "p.3mf"), tmp_path, monkeypatch, split)
    assert asked and not apart
    assert bodies == (PLACES if cured else [[0, 0, 0]])


@pytest.mark.parametrize("touching", ["ask", "merge"])
def test_objects_that_lie_against_each_other_stay_two(tmp_path, monkeypatch, cured, touching):
    """"Merge touching parts" is about the parts of one object: those are joined, as before; two objects are not."""
    monkeypatch.setattr(merged, "_fit_surfaces", lambda parts: 1 / 0)
    monkeypatch.setattr(merged.faults, "caught", lambda e: None)
    path = _plate(tmp_path / "p.3mf")
    with zipfile.ZipFile(path) as z:
        text = z.read("3D/3dmodel.model").decode()
    at = '<%s objectid="%d" transform="1 0 0 0 1 0 0 0 1 %d 0 0"/>'
    text = text[:text.index("</resources>")] + ('<object id="2" type="model"><components>' + at % ("component", 1, 0) + at % ("component", 1, 40) + "</components></object></resources><build>"
                                                + at % ("item", 1, 0) + at % ("item", 2, 40) + "</build></model>")
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("3D/3dmodel.model", text)
    got = []

    def convert(src, out, opts, report, front=None):
        bodies, info, _ = front(src, opts, report)
        got.extend((sorted(round(sum(s.volume for s in b), 3) for b in bodies), [t["parts"] for t in info.touching]))
        return {"solids": len(bodies)}

    monkeypatch.setattr(mpipe, "convert", convert)
    merged.convert_file(path, str(tmp_path / "p.step"), None, NULL, base=mpipe.Options(touching_parts=touching))
    # (joined before the front end is asked, merged._convert_joined, there is nothing left to report as touching)
    assert got == ([[8000.0, 16000.0], []] if touching == "merge" else [[8000.0] * 3, [[1, 2]]])


def test_when_the_model_is_too_small_for_it(tmp_path, monkeypatch, cured):
    k = 0.5 * merged.FRONT_SIZES[0] / 230
    bodies, apart, asked = _reaches(_plate(tmp_path / "p.3mf", k), tmp_path, monkeypatch, False)
    assert not asked and not apart
    assert np.allclose(np.array(bodies) / k, PLACES if cured else [[0, 0, 0]], atol=1e-3)


@pytest.mark.parametrize("split", [False, True], ids=["whole", "split asked"])
def test_when_nothing_fails_all_is_as_before(tmp_path, monkeypatch, cured, split):
    assert _reaches(_plate(tmp_path / "p.3mf"), tmp_path, monkeypatch, split) == (PLACES, False, True)
