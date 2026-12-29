"""A failure while using the features found costs that part its features, not the whole file: the other way of
segmenting is still there to try."""
import trimesh

from mmm import faults, meshio, pipeline
from mmm.report import Reporter


class Notes(Reporter):
    def __init__(self):
        super().__init__()
        self.notes = []

    def warn(self, message, *args, **kwargs):
        self.notes.append(message)


def _front(bad):
    def front(path, opts, report):
        bodies, info = meshio.load_and_prepare(path, repair=opts.repair, remove_debris=opts.remove_debris, report=report,
                                               layout=opts.layout, merge=opts.merge_overlaps, touching=opts.touching_parts)
        return bodies, info, {k: bad for k in range(len(bodies))}
    return front


def _broken(tol):
    raise ValueError("Invalid input data")


def test_a_failed_seed_still_gives_a_solid(tmp_path, monkeypatch):
    monkeypatch.delenv(faults.STRICT, raising=False)
    path = str(tmp_path / "box.stl")
    trimesh.creation.box((20, 20, 20)).export(path)
    for preset in ("auto", "cad"):
        report = Notes()
        res = pipeline.convert(path, str(tmp_path / f"{preset}.step"), pipeline.Options(preset=preset), report, front=_front(_broken))
        assert res["valid"] and res["faces"] == 6
        assert any("segmented without them" in n for n in report.notes)
