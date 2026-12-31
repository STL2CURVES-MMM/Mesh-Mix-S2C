"""DESIGN_RIM_AREA (2026-12-28; off by default): a rim of more than 60 corners that isn't flat
is closed by the smallest area, as a shorter one is, not by a flat lid across the part."""
import numpy as np
import pytest

import mms2c  # noqa: F401  (first: the workers' BLAS kernel)
from mms2c import repair

triangulate = pytest.importorskip("manifold3d").triangulate


def _prism(outline, h, lost):
    """The outline drawn up by h, as an exporter writes it (each wall two triangles), without the walls lost: (corners, triangles, volume)."""
    m = len(outline)
    cap = np.asarray(triangulate([outline]), dtype=np.int64)
    V = np.vstack([np.c_[outline, np.zeros(m)], np.c_[outline, np.full(m, h)]])
    walls = [t for i in range(m) if i not in lost for j in [(i + 1) % m] for t in ((i, j, m + j), (i, m + j, m + i))]
    x, y = outline.T
    return V, np.vstack([cap[:, ::-1], m + cap, walls]), h * abs(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)) / 2


def _half_round_end(n, s=1.0):
    """A plate 60 x 30 x 8 whose one end is a half round of n steps, that end's wall lost: a rim of 2 n + 2 corners."""
    t = np.linspace(-np.pi / 2, np.pi / 2, n + 1)
    return _prism(s * np.vstack([[(-30, 15), (-30, -15)], np.c_[30 + 15 * np.cos(t), 15 * np.sin(t)]]), 8 * s, range(2, 2 + n))


def _rounded_edge(n, r=15.0, h=20.0):
    """A block 50 x 50 x 20 with one upright edge rounded at r in n steps, the rounded face lost."""
    t = np.linspace(0, np.pi / 2, n + 1)
    return _prism(np.vstack([[(0, 50), (0, 0), (50, 0)], np.c_[50 - r + r * np.cos(t), 50 - r + r * np.sin(t)]]), h, range(3, 3 + n))


def _mend(monkeypatch, on, V, F):
    monkeypatch.setattr(repair, "RIM_AREA", on)
    return repair.repair(V.astype(np.float32).astype(float), F)


@pytest.mark.parametrize("shape, n", [(_half_round_end, 36), (_half_round_end, 90), (_rounded_edge, 40)])
def test_a_lost_round_wall_comes_back_round_from_a_fine_file_too(shape, n, monkeypatch):
    V, F, volume = shape(n)
    P, T, _ = _mend(monkeypatch, False, V, F)
    assert abs(repair._signed_volume(P, T) / volume - 1) > 0.005
    P, T, notes = _mend(monkeypatch, True, V, F)
    assert repair._signed_volume(P, T) == pytest.approx(volume, rel=1e-6) and not repair.leftovers() and "1 hole filled" in notes
    # (a coarse file's wall comes back without the switch: the limit was one of cost)
    V, F, volume = shape(12)
    assert repair._signed_volume(*_mend(monkeypatch, False, V, F)[:2]) == pytest.approx(volume, rel=1e-6)


@pytest.mark.parametrize("scale", [1 / 25.4, 0.001, 1000.0])
def test_the_part_s_size_makes_no_difference(scale, monkeypatch):
    V, F, volume = _half_round_end(36, scale)
    assert repair._signed_volume(*_mend(monkeypatch, True, V, F)[:2]) == pytest.approx(volume, rel=1e-5)


@pytest.mark.parametrize("turn", [0.0, 0.7])
def test_a_flat_rim_keeps_its_flat_filling(turn, monkeypatch):
    """A cup's mouth of 100 corners, turned and written as an STL holds it: the same triangles in the same order as before."""
    w = 2 * np.pi * np.arange(100) / 100
    V = np.vstack([np.c_[20 * np.cos(w), 20 * np.sin(w), 0 * w], np.c_[20 * np.cos(w), 20 * np.sin(w), 0 * w + 15], [[0, 0, 0]]])
    F = np.array([t for i in range(100) for j in [(i + 1) % 100] for t in ((i, j, 100 + j), (i, 100 + j, 100 + i), (200, j, i))])
    c, s = np.cos(turn), np.sin(turn)
    V = V @ np.array([[c, s * s, s * c], [0, c, -s], [-s, c * s, c * c]])
    monkeypatch.setattr(repair, "_smallest", lambda *a: pytest.fail("a flat rim isn't asked"))
    a, b = (_mend(monkeypatch, on, V, F) for on in (False, True))
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1]) and a[2] == b[2] and not repair.leftovers()


def _wavy(k):
    w = 2 * np.pi * np.arange(k) / k
    return np.c_[20 * np.cos(w), 20 * np.sin(w), 6 * np.sin(3 * w) + np.random.default_rng(k).normal(size=k)]


def _areas(P, T):
    return float(np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1).sum() / 2)


def test_it_is_the_short_rims_rule():
    """At 45 corners, where both can be asked, the areas and the chords are the ones the old loops find; barred chords too."""
    P, k = _wavy(45), 45
    level = np.zeros((k, 3))      # (no neighbour to fold back over)
    free = repair._triangulate(P, list(range(k)))
    chords = {(min(a, b), max(a, b)) for a, b in repair._edges(free).tolist() if (b - a) % k not in (1, k - 1)}
    for taken in (frozenset(), frozenset(sorted(chords)[::3])):
        old = repair._triangulate(P, list(range(k)), taken)
        best, _ = repair._smallest(P, np.array([[(min(i, j), max(i, j)) in taken for j in range(k)] for i in range(k)]), level)
        assert best[0, k - 1] == pytest.approx(_areas(P, old), rel=1e-12)


def test_a_long_rim_runs_no_edge_a_second_time_and_past_the_limit_nothing_changes(monkeypatch):
    P, rim = _wavy(80), list(range(80))
    flat, first = repair._triangulate(P, rim), repair._triangulate(P, rim, beside=np.zeros((80, 3)))
    assert len(first) == 78 and _areas(P, first) < _areas(P, flat)
    chords = {(min(a, b), max(a, b)) for a, b in repair._edges(first).tolist() if (b - a) % 80 not in (1, 79)}
    taken = frozenset(sorted(chords)[::4])
    again = repair._triangulate(P, rim, taken, np.zeros((80, 3)))
    assert len(again) == 78 and not taken & {(min(a, b), max(a, b)) for a, b in repair._edges(again).tolist()}
    # (the rim's own edges are the mesh's too, the closing one as well: they bar nothing)
    rims = frozenset((min(a, b), max(a, b)) for a, b in zip(rim, rim[1:] + rim[:1]))
    assert np.array_equal(repair._triangulate(P, rim, rims, np.zeros((80, 3))), first)
    V, F, _ = _half_round_end(36)
    monkeypatch.setattr(repair, "RIM_MOST", 73)
    a, b = (_mend(monkeypatch, on, V, F) for on in (False, True))
    assert np.array_equal(a[1], b[1])


def test_whether_a_flap_may_go_is_asked_as_before(monkeypatch):
    """_worth_dropping's trial fillings (zone given) know nothing of the switch."""
    V, F, _ = _half_round_end(36)
    fill = []
    for on in (False, True):
        monkeypatch.setattr(repair, "RIM_AREA", on)
        fill.append(repair._fill_holes(V, F, np.ones(len(V), bool))[1])
    assert np.array_equal(*fill)


def test_sound_files_come_out_as_before(monkeypatch):
    for shape in (_half_round_end, _rounded_edge):
        V, F, _ = shape(40)
        whole = _mend(monkeypatch, True, V, F)
        a, b = (_mend(monkeypatch, on, whole[0], whole[1]) for on in (False, True))
        assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1]) and np.array_equal(a[1], whole[1]) and not a[2] and not b[2]


@pytest.mark.parametrize("r, h", [(5.0, 20.0), (2.0, 20.0), (2.0, 60.0)])
def test_a_long_rounded_edge_comes_back_round(r, h, monkeypatch):
    """Past some 3.6 radii the round wall is larger than a flat chord and two lids folded back over the sound end faces."""
    V, F, volume = _rounded_edge(40, r, h)
    P, T, _ = _mend(monkeypatch, False, V, F)
    assert abs(repair._signed_volume(P, T) / volume - 1) > 1e-4
    P, T, _ = _mend(monkeypatch, True, V, F)
    assert repair._signed_volume(P, T) == pytest.approx(volume, rel=1e-6) and not repair.leftovers()


@pytest.mark.parametrize("sweep", [180, 300])
@pytest.mark.parametrize("shift", [0, 1, 50])
def test_a_long_round_end_comes_back_round_wherever_the_rim_begins(sweep, shift, monkeypatch):
    """A rod's end 30 radii long. The rim's first and last edge are one triangle's or two, by the corner it begins at."""
    t = np.radians(np.linspace(-sweep / 2, sweep / 2, 41))
    arc = 5 * np.c_[np.cos(t), np.sin(t)]
    V, F, volume = _prism(np.vstack([[(-20, arc[-1, 1]), (-20, arc[0, 1])], arc]), 150.0, range(2, 42))
    P, T, _ = _mend(monkeypatch, True, V, np.roll(F, shift, axis=0))
    assert repair._signed_volume(P, T) == pytest.approx(volume, rel=1e-6)


def test_the_second_try_keeps_the_rule(monkeypatch):
    """Where the mesh's own edges leave no way round them, the rim is closed without that bar, by the smallest area still."""
    V, F, volume = _rounded_edge(40, 5.0, 20.0)
    fill, tries = repair._triangulate, []
    def barred(pts, loop, taken=frozenset(), beside=None):
        tries.append(bool(taken))
        return None if taken else fill(pts, loop, taken, beside)
    monkeypatch.setattr(repair, "_triangulate", barred)
    P, T, _ = _mend(monkeypatch, True, V, F)
    assert tries == [True, False] and repair._signed_volume(P, T) == pytest.approx(volume, rel=1e-6)


@pytest.mark.parametrize("seed", range(6))
def test_what_lies_folded_back_is_counted_on_every_rim_edge(seed):
    """Neighbours facing any way: the cost found is the patch's area and one step of the penalty for each of its triangles that is turned back
    over the neighbour at a rim edge, the first, the last and the closing edge too."""
    k, rng = 20, np.random.default_rng(seed)
    P, rim = _wavy(k), list(range(k))
    flat = repair._triangulate(P, rim)
    beside = np.zeros((k, 3))
    for t in flat.tolist():         # (half of the edges: a neighbour the smallest patch would lie folded on)
        for a, b in zip(t, t[1:] + t[:1]):
            if b == (a + 1) % k and (rng.random() < 0.5 or a == k - 1):
                n = np.cross(P[t[1]] - P[t[0]], P[t[2]] - P[t[0]])
                beside[a] = -n / np.linalg.norm(n)
    best, _ = repair._smallest(P, np.zeros((k, k), bool), beside)
    patch, folds = repair._triangulate(P, rim, beside=beside), 0
    for t in patch.tolist():
        n = np.cross(P[t[1]] - P[t[0]], P[t[2]] - P[t[0]])
        folds += sum(n @ beside[a] < -repair.RIM_FOLD * np.linalg.norm(n) for a, b in zip(t, t[1:] + t[:1]) if b == (a + 1) % k)
    fold = k * ((P.max(axis=0) - P.min(axis=0)) ** 2).sum()
    assert best[0, k - 1] == pytest.approx(_areas(P, patch) + folds * fold, rel=1e-9)
    assert folds < np.abs(beside).any(axis=1).sum() and _areas(P, patch) > _areas(P, flat)
