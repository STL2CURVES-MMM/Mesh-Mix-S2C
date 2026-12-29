"""OCC's wire check runs in meshguard's watched child (self_crossings): the same answer as in this
process, edges and all, and a face the check dies on fails only itself."""
from mmm import meshguard


def _face(points):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon
    from OCP.gp import gp_Pnt

    poly = BRepBuilderAPI_MakePolygon()
    for x, y in points:
        poly.Add(gp_Pnt(x, y, 0))
    poly.Close()
    return BRepBuilderAPI_MakeFace(poly.Wire(), True).Face()


def _answers(found):
    return [[(h.died, h.e1 is not None, h.e2 is not None) for h in hits] for hits in found]


def test_the_child_finds_the_same_crossings_as_this_process():
    bowtie = _face([(0, 0), (10, 10), (10, 0), (0, 10)])
    square = _face([(0, 0), (10, 0), (10, 10), (0, 10)])
    faces = [square, bowtie, square]
    old = meshguard.GUARD
    try:
        meshguard.GUARD = False
        here = meshguard.self_crossings(faces)
        meshguard.GUARD = True
        there = meshguard.self_crossings(faces)
    finally:
        meshguard.GUARD = old
    assert _answers(here) == _answers(there)
    assert [bool(h) for h in there] == [False, True, False]
    # (the edges named are the parent's own, from its copy)
    for a, b in zip(here[1], there[1]):
        assert a.e1.IsSame(b.e1) and a.e2.IsSame(b.e2)


def test_a_face_the_check_dies_on_fails_only_itself(monkeypatch):
    """The child dies on the second face: that face counts as crossing, the third is still checked."""
    square = _face([(0, 0), (10, 0), (10, 10), (0, 10)])
    bowtie = _face([(0, 0), (10, 10), (10, 0), (0, 10)])
    real = meshguard._watch
    calls = []

    def dying(path, *args, **kwargs):
        calls.append(kwargs.get("first"))
        if kwargs.get("first") == 0:
            kwargs["on_start"](0)
            kwargs["on_start"](1)
            return "died"
        return real(path, *args, **kwargs)
    monkeypatch.setattr(meshguard, "_watch", dying)
    found = meshguard.self_crossings([square, square, bowtie])
    assert calls == [0, 2]
    assert found[0] == [] and [h.died for h in found[1]] == [True] and found[2] and not found[2][0].died
