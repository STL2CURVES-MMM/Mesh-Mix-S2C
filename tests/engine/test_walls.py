"""mms2c/walls.py: flat walls of a mesh lying on each other, removed exactly."""
import numpy as np

from mms2c import repair, walls


def box(x0, y0, z0, x1, y1, z1, start=0):
    """A closed box as (corners, triangles)."""
    P = np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
                  [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], dtype=np.float64)
    T = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7],
                  [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5],
                  [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]])
    return P, T + start


def join(*parts):
    pts, tris, n = [], [], 0
    for P, T in parts:
        pts.append(P)
        tris.append(T + n)
        n += len(P)
    return np.vstack(pts), np.vstack(tris)


def weld(pts, tris):
    u, inv = np.unique(np.round(pts, 9), axis=0, return_inverse=True)
    return u, inv.ravel()[tris]


def uses(tris):
    e = np.sort(np.vstack([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]]), axis=1)
    _, c = np.unique(e, axis=0, return_counts=True)
    return set(c.tolist())


def area(pts, tris):
    return float(walls._areas(pts, tris).sum())


def test_a_body_resting_flush_on_another_becomes_one_closed_surface():
    pts, tris = weld(*join(box(0, 0, 0, 10, 10, 5), box(2, 3, 5, 6, 8, 9)))
    new_pts, new_tris, gone, planes = walls.seal(pts, tris, within_bodies=False)
    assert planes == 1
    assert abs(gone - 2 * 20.0) < 1e-6                  # the 4 x 5 contact, on both bodies
    assert uses(new_tris) == {2}
    assert abs(walls._volume(new_pts, new_tris) - (500.0 + 80.0)) < 1e-9
    assert abs(area(new_pts, new_tris) - (area(pts, tris) - 40.0)) < 1e-6


def test_nothing_of_the_contact_is_left_facing_either_way():
    pts, tris = weld(*join(box(0, 0, 0, 10, 10, 5), box(2, 3, 5, 6, 8, 9)))
    new_pts, new_tris, _, _ = walls.seal(pts, tris, within_bodies=False)
    t = new_pts[new_tris]
    flat = np.abs(t[:, :, 2] - 5.0).max(axis=1) < 1e-9
    n = np.cross(t[flat][:, 1] - t[flat][:, 0], t[flat][:, 2] - t[flat][:, 0])
    assert (n[:, 2] > 0).all()                          # only the lower body's top, around the contact
    assert abs(0.5 * np.linalg.norm(n, axis=1).sum() - (100.0 - 20.0)) < 1e-6


def test_outlines_that_cross_get_a_corner_and_neighbours_split_there():
    # the upper body hangs over the lower's edge, so their outlines cross where neither has a corner
    pts, tris = weld(*join(box(0, 0, 0, 10, 10, 5), box(7, 2, 5, 14, 7, 9)))
    new_pts, new_tris, gone, planes = walls.seal(pts, tris, within_bodies=False)
    assert planes == 1
    assert len(new_pts) == len(pts) + 2
    assert abs(gone - 2 * 15.0) < 1e-6
    assert uses(new_tris) == {2}
    assert abs(walls._volume(new_pts, new_tris) - (500.0 + 140.0)) < 1e-9


def test_a_mesh_without_such_walls_comes_back_as_it_was():
    pts, tris = weld(*box(0, 0, 0, 10, 10, 5))
    new_pts, new_tris, gone, planes = walls.seal(pts, tris, within_bodies=False)
    assert planes == 0 and gone == 0.0
    assert new_pts.shape == pts.shape and (new_tris == tris).all()


def test_two_walls_with_a_gap_are_left_alone():
    # a slot, not a double wall
    pts, tris = weld(*join(box(0, 0, 0, 10, 10, 5), box(0, 0, 5.01, 10, 10, 9)))
    _, new_tris, _, planes = walls.seal(pts, tris, within_bodies=False)
    assert planes == 0 and (new_tris == tris).all()


def test_triangles_not_in_the_plane_keep_their_order():
    pts, tris = weld(*join(box(0, 0, 0, 10, 10, 5), box(2, 3, 5, 6, 8, 9)))
    new_pts, new_tris, _, _ = walls.seal(pts, tris, within_bodies=False)
    inplane = np.abs(pts[tris][:, :, 2] - 5.0).max(axis=1) < 1e-9
    assert (new_tris[:(~inplane).sum()] == tris[~inplane]).all()


def slit_block():
    """A block 10 x 10 x 4 with a slit of no width cut 6 mm in from one side, its two walls triangulated differently."""
    from manifold3d import triangulate

    outline = np.array([[0, 0], [10, 0], [10, 10], [0, 10], [0, 5], [6, 5], [0, 5]], dtype=np.float64)
    top = np.asarray(triangulate([outline]))
    pts = np.vstack([np.c_[outline, np.zeros(7)], np.c_[outline, np.full(7, 4.0)]])
    tris = [t[::-1].tolist() for t in top] + [(t + 7).tolist() for t in top]
    for i in range(7):
        j = (i + 1) % 7
        # (the slit's two walls run opposite ways, so their diagonals differ: same corners, other triangles)
        tris += [[i, j, j + 7], [i, j + 7, i + 7]]
    pts, tris = weld(pts, np.array(tris))
    return pts, tris[(tris[:, 0] != tris[:, 1]) & (tris[:, 1] != tris[:, 2]) & (tris[:, 2] != tris[:, 0])]


def test_walls_of_one_body_are_sealed():
    pts, tris = slit_block()
    new_pts, new_tris, gone, planes = walls.seal(pts, tris)
    assert planes == 1
    assert abs(gone - 2 * 24.0) < 1e-6                   # the 6 x 4 slit, both walls
    assert uses(new_tris) == {2}
    assert abs(walls._volume(new_pts, new_tris) - 400.0) < 1e-9


def test_two_closed_bodies_resting_flush_stay_two():
    # (built apart, and may be what the designer drew: test part 21's stacked plates)
    pts, tris = weld(*join(box(0, 0, 0, 10, 10, 5), box(2, 3, 5, 6, 8, 9)))
    _, new_tris, gone, planes = walls.seal(pts, tris)
    assert planes == 0 and gone == 0.0 and (new_tris == tris).all()


def test_repair_seals_them_and_says_so():
    pts, tris = slit_block()
    new_pts, new_tris, notes = repair.repair(pts, tris)
    assert any("flat walls lying on each other" in n for n in notes)
    assert uses(new_tris) == {2}


def test_loops_tell_their_facing_by_nesting_alone():
    P = np.array([[0, 0], [10, 0], [10, 10], [0, 10], [2, 2], [2, 4], [4, 4], [4, 2], [12, 0], [12, 2], [14, 2], [14, 0]], dtype=np.float64)
    # a wall facing up with a hole in it (the hole runs clockwise), and beside it a wall facing down (clockwise, on its own)
    (a, holes_a, up_a), (b, holes_b, up_b) = walls._regions([[0, 1, 2, 3], [4, 5, 6, 7], [8, 9, 10, 11]], P)
    assert up_a and holes_a == [[4, 5, 6, 7]] and a == [0, 1, 2, 3]
    assert not up_b and not holes_b and walls._loop_area(b, P) > 0


def test_a_figure_of_eight_comes_apart():
    assert sorted(len(x) for x in walls._simple([1, 2, 3, 4, 5, 3, 6])) == [3, 4]


def test_doubled_names_the_triangles_on_each_other_and_no_neighbour():
    # (a box resting on a bigger one: its floor and the triangles of the lid under it; the lid's corner far from it is not)
    P, T = join(box(0, 0, 0, 40, 40, 5), box(1, 1, 5, 4, 4, 9))
    got = walls.doubled(P, T)
    low = {i for i in range(len(T)) if (P[T[i]][:, 2] == 5).all()}
    small = {i for i in low if P[T[i]][:, 0].max() <= 4}
    assert small <= set(got.tolist()) <= low
    shifted = P + 0.0
    shifted[8:, 2] += 1.0       # (lifted off: nothing lies on anything)
    assert not len(walls.doubled(shifted, T))


def test_doubled_finds_a_hair_spread_over_two_places():
    # (each strip shares less than OVERLAP_MM2, the two together more: the split part that had such a hair)
    w = 0.7 * walls.OVERLAP_MM2 / 3
    P, T = join(box(0, 0, 0, 40, 40, 5), box(10, 40 - w, 5, 13, 45, 9), box(20, 40 - w, 5, 23, 45, 9))
    got = walls.doubled(P, T)
    floors = {i for i in range(12, len(T)) if (P[T[i]][:, 2] == 5).all()}
    assert len(floors) == 4 and {i // 12 for i in got if i >= 12} == {1, 2}
