"""cli inspect --suits (2026-12-29): which preset suits a file that was only read, by the judgement Auto makes per body (pipeline.choose_preset_body), in
an event of its own after the result. The app offers Smooth on "smooth"; one mechanical body is enough for "cad"."""
import io
import json
import types

import numpy as np
import trimesh

import mms2c  # noqa: F401
from mmm import cli, pipeline
from mmm.report import Reporter


def _blob(seed=0, at=(0, 0, 0)):
    """A closed bumpy shape with no flats, no axis and no simple surface in it."""
    m = trimesh.creation.icosphere(subdivisions=5, radius=10.0)
    V = np.asarray(m.vertices)
    rng, r = np.random.default_rng(seed), np.zeros(len(V))
    for _ in range(9):
        k = rng.normal(size=3) * 0.45
        r += rng.uniform(0.4, 1.0) * np.sin(V @ k + rng.uniform(0, 6))
    return trimesh.Trimesh(V * (1 + 0.09 * r)[:, None] + np.asarray(at, float), m.faces, process=False)


def _read(path, tmp_path, suits=True):
    out = io.StringIO()
    args = types.SimpleNamespace(input=str(path), repair="auto", keep_debris=False, layout="parts", merge_overlaps=False, touching_parts="ask",
                                 preview=None, part_previews=None, suits=suits)
    cli._inspect(args, Reporter(json_mode=True, stream=out))
    return [json.loads(x) for x in out.getvalue().splitlines()]


def _save(tmp_path, *meshes):
    p = tmp_path / "m.stl"
    trimesh.util.concatenate(meshes).export(p)
    return p


def test_a_sculpted_shape_suits_smooth_and_it_is_said_after_the_result(tmp_path):
    ev = _read(_save(tmp_path, _blob()), tmp_path)
    assert [e["event"] for e in ev[-2:]] == ["result", "suits"] and ev[-1]["preset"] == "smooth"


def test_mechanical_parts_suit_cad(tmp_path):
    for m in (trimesh.creation.box((30, 20, 10)), trimesh.creation.cylinder(8, 20, sections=96), trimesh.creation.icosphere(4, 10.0),
              trimesh.creation.annulus(5, 9, 12, sections=96)):
        last = _read(_save(tmp_path, m), tmp_path)[-1]
        assert (last["event"], last["preset"]) == ("suits", "cad")


def test_one_mechanical_body_beside_a_sculpted_one_is_enough_for_cad(tmp_path):
    assert _read(_save(tmp_path, _blob(), trimesh.creation.box((6, 6, 6)).apply_translation((40, 0, 0))), tmp_path)[-1]["preset"] == "cad"
    assert _read(_save(tmp_path, _blob(), _blob(3, (45, 0, 0))), tmp_path)[-1]["preset"] == "smooth"


def test_nobody_who_did_not_ask_is_told(tmp_path):
    """The Mac app reads a file without --suits: the result stays the last event, and nothing is judged."""
    assert _read(_save(tmp_path, trimesh.creation.box((3, 3, 3))), tmp_path, suits=False)[-1]["event"] == "result"


def test_it_is_autos_own_judgement(tmp_path, monkeypatch):
    asked = []
    real = pipeline.choose_preset_body
    monkeypatch.setattr(pipeline, "choose_preset_body", lambda body, tol, q, rep, **k: (asked.append((len(body), tol, q)), real(body, tol, q, rep, **k))[1])
    _read(_save(tmp_path, _blob(1)), tmp_path)
    assert len(asked) == 1 and asked[0][0] == 1 and asked[0][1] > 0 and asked[0][2] in (0.9, 0.8, 0.7, 0.6, 0.5)
