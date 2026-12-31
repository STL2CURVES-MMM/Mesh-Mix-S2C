"""The card's repairs entry for a fallback to the second mesh repair says why (merged._why_second, 2026-12-12): the volume both
repairs moved, or what ours left unclosed with its count. It said "the first moved the volume too far" for every fallback,
also where the volume was unmoved and ours had left edges of three or more triangles (six of seven on 262 meshes)."""
import mms2c  # noqa: F401  (first, for the BLAS kernel)
from mms2c import merged as M


def test_volume_moved_gives_both_shares():
    s = M._why_second(120.0, 110.0, 100.0, {"mesh_left": []}, False)
    assert s == "the first moved the enclosed volume +20.0%, the second +10.0%"


def test_unclosed_gives_the_count_left():
    info = {"mesh_left": ["3 edges shared by three or more triangles", "2 pairs of triangles crossing each other"]}
    assert M._why_second(100.0, 100.0, 100.0, info, True) == "the first left 3 edges shared by three or more triangles"


def test_unclosed_with_open_edges_names_both():
    info = {"mesh_left": ["1 edge shared by three or more triangles", "4 open edges"]}
    assert M._why_second(100.5, 100.0, 100.0, info, True) == \
        "the first left 1 edge shared by three or more triangles and 4 open edges"


def test_volume_and_unclosed_says_both():
    info = {"mesh_left": ["2 edges shared by three or more triangles"]}
    s = M._why_second(80.0, 99.0, 100.0, info, True)
    assert s == "the first moved the enclosed volume -20.0%, the second -1.0%; the first also left 2 edges shared by three or more triangles"


def test_the_entry_is_built_from_it():
    src = open(M.__file__, encoding="utf-8").read()
    assert "the first moved the volume too far" not in src.split("def _why_second")[0]
    assert 'f"the second mesh repair ({_why_second(mine, theirs, raw, info, unclosed)})"' in src
