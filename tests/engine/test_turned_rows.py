"""cad._turned_rows (DESIGN_TURNED_ROWS): corners in a profile plane grouped into rows, those within the limit of each other,
chained. It listed every pair within the limit, and corners round a circle fall on one profile point: a row of k corners has
k squared over two pairs (a coaxial cylinder piece of 20,000 corners: 1.6 GB). Since 12-23 the pairs are counted first and
listed only within cad.ROW_PAIRS_MAX; past it the rows are found cell by cell (cad._turned_rows_by_cells). Both ways must
give the same rows, numbered the same."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import mms2c  # noqa: E402,F401  (first: the engine's own BLAS kernel)
import numpy as np  # noqa: E402
from scipy.sparse import coo_matrix  # noqa: E402
from scipy.sparse.csgraph import connected_components  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402
from mmm import cad  # noqa: E402

LIM = 6.1e-5


def _listed(Q, lim):
    """The rows as the listing finds them (the function as it was before 12-23): (count, each corner's row)."""
    pr = cKDTree(Q).query_pairs(lim, output_type="ndarray").reshape(-1, 2)
    return connected_components(coo_matrix((np.ones(len(pr)), (pr[:, 0], pr[:, 1])), shape=(len(Q), len(Q))), directed=False)


def _cases():
    rng = np.random.default_rng(11)
    out = {}
    # scattered corners, some within the limit of each other, across many cells
    out["scattered"] = rng.uniform(0, 40 * LIM, (600, 2)) + [10.0, 5.0]
    # dense: every corner has many neighbours within the limit
    out["dense"] = rng.uniform(0, 6 * LIM, (900, 2)) + [3.0, -2.0]
    # a turned piece: 30 rows, each of 40 corners round the turn, a billionth of the limit apart
    rows = np.c_[10.0 + 0.37 * np.arange(30), np.linspace(0.0, 4.0, 30)]
    out["rings"] = np.repeat(rows, 40, axis=0) + rng.uniform(-1e-9 * LIM, 1e-9 * LIM, (1200, 2))
    # one long chain, each corner 0.9 limits from the next: one row, through many cells
    out["chain"] = np.c_[5.0 + 0.9 * LIM * np.arange(400), np.full(400, 1.0)]
    # the same 1.1 limits apart: every corner a row of its own
    out["apart"] = np.c_[5.0 + 1.1 * LIM * np.arange(400), np.full(400, 1.0)]
    # a slanted chain and clusters straddling cell borders, shuffled
    t = np.arange(300)
    slant = np.c_[2.0 + 0.6 * LIM * t, 7.0 + 0.6 * LIM * t]
    blobs = np.repeat(rng.uniform(0, 30 * LIM, (25, 2)) + [2.0, 7.0], 20, axis=0) + rng.normal(0, 0.2 * LIM, (500, 2))
    mixed = np.vstack([slant, blobs])
    out["mixed"] = mixed[rng.permutation(len(mixed))]
    # negative coordinates, and a single corner
    out["negative"] = rng.uniform(-20 * LIM, 20 * LIM, (500, 2)) - [4.0, 9.0]
    out["one"] = np.array([[1.0, 2.0]])
    return out


def test_the_cells_give_the_listing_s_rows_numbered_alike():
    for name, Q in _cases().items():
        n0, lab0 = _listed(Q, LIM)
        n1, lab1 = cad._turned_rows_by_cells(Q, LIM)
        assert n0 == n1, name
        assert np.array_equal(lab0, lab1), name


def test_both_ways_give_the_same_count_and_means(monkeypatch):
    for name, Q in _cases().items():
        monkeypatch.setattr(cad, "ROW_PAIRS_MAX", 10 ** 12)
        n_list, m_list = cad._turned_rows(Q, LIM), cad._turned_rows(Q, LIM, means=True)
        monkeypatch.setattr(cad, "ROW_PAIRS_MAX", -1)
        n_cell, m_cell = cad._turned_rows(Q, LIM), cad._turned_rows(Q, LIM, means=True)
        assert n_list == n_cell, name
        assert np.array_equal(m_list, m_cell), name


def test_a_piece_with_more_pairs_than_the_budget_goes_by_cells(monkeypatch):
    # two rows of 2,400 corners each: 5.8 million pairs, past the 2 million listed at most
    rng = np.random.default_rng(3)
    Q = np.repeat(np.array([[12.0, 0.0], [12.0, 3.0]]), 2400, axis=0) + rng.uniform(-1e-3 * LIM, 1e-3 * LIM, (4800, 2))
    calls = []
    real = cad._turned_rows_by_cells
    monkeypatch.setattr(cad, "_turned_rows_by_cells", lambda Q, lim: calls.append(len(Q)) or real(Q, lim))
    assert cad._turned_rows(Q, LIM) == 2
    assert calls == [4800]
    # and a small piece still goes by the list
    del calls[:]
    assert cad._turned_rows(Q[::40], LIM) == 2
    assert calls == []


def test_no_corners_are_no_rows():
    assert cad._turned_rows(np.zeros((0, 2)), LIM) == 0
    assert cad._turned_rows(np.zeros((0, 2)), LIM, means=True).shape == (0, 2)
