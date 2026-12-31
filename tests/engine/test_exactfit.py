"""exactfit.fit_chain: lines and circles judged at the file's rounding, the counts that make a claim, the full distance to a
circle in space, and decisions that don't depend on how the chain is written (mirrored, reversed, reordered, turned, scaled)."""
import math

import numpy as np
import pytest

from mms2c import exactfit as X

U = 2.0 ** -24 * 16      # float32's half step for coordinates between 16 and 32 mm (about 9.5e-7 mm)


def rounded(P, u=U):
    """P written by a file that rounds to a grid of step 2u: every coordinate within u of the true one."""
    return np.round(np.asarray(P, float) / (2 * u)) * (2 * u)


def arc(centre, r, a0, a1, n, normal=(0, 0, 1)):
    nrm = np.asarray(normal, float) / np.linalg.norm(normal)
    e1 = np.cross(nrm, [1.0, 0.0, 0.0])
    if np.linalg.norm(e1) < 1e-9:
        e1 = np.cross(nrm, [0.0, 1.0, 0.0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(nrm, e1)
    t = np.linspace(a0, a1, n)
    return np.asarray(centre, float) + r * (np.outer(np.cos(t), e1) + np.outer(np.sin(t), e2))


def test_a_rounded_line_is_an_exact_line_and_a_claim():
    P = rounded(np.outer(np.linspace(0, 1, 7), [3.0, 4.0, 12.0]) + [17.0, 18.0, 19.0])
    got = X.fit_chain(P, U)
    assert got["kind"] == "line" and got["claim"] and got["exact"]
    assert got["residual"] <= X.EXACT
    assert got["residual_mm"] == pytest.approx(got["residual"] * U)


def test_two_points_are_a_line_but_not_a_claim():
    got = X.fit_chain([[20.0, 0, 0], [21.0, 1.0, 0]], U)
    assert got["kind"] == "line" and not got["claim"] and got["exact"]


def test_three_points_off_a_line_are_a_circle_but_not_a_claim():
    got = X.fit_chain(arc((20, 20, 20), 5.0, 0.0, 1.0, 3), U)
    assert got["kind"] == "circle" and not got["claim"]


def test_a_rounded_arc_is_an_exact_circle_with_its_radius_and_span():
    P = rounded(arc((20.0, 21.0, 22.0), 6.0, 0.2, 1.4, 9, normal=(1, 2, 3)))
    got = X.fit_chain(P, U)
    assert got["kind"] == "circle" and got["claim"] and got["exact"]
    # (the rounding moves the radius by up to about r x (roundings / the arc's sagitta): 1.1e-5 mm on this 1.2 rad arc)
    sag = 6.0 * (1 - math.cos(0.6))
    assert got["radius"] == pytest.approx(6.0, abs=6.0 * X.EXACT * U / sag)
    assert got["span"] == pytest.approx(1.2, abs=1e-5)
    assert abs(float(np.dot(got["normal"], np.array([1, 2, 3]) / math.sqrt(14)))) == pytest.approx(1.0, abs=1e-9)


def test_a_chain_off_its_plane_is_not_exact():
    # (in-plane it is a perfect circle; one point stands 5 roundings off the plane the rest lie in)
    P = arc((20.0, 20.0, 20.0), 6.0, 0.0, 1.5, 10)
    P[4, 2] += 5 * U
    got = X.fit_chain(P, U)
    assert got["kind"] is None and got["circle_residual"] > X.EXACT


def test_a_corner_is_neither_a_line_nor_a_circle():
    a = np.outer(np.linspace(0, 1, 5), [1.0, 0, 0])
    b = np.outer(np.linspace(0, 1, 5)[1:], [0.3, 1.0, 0]) + [1.0, 0, 0]
    got = X.fit_chain(rounded(np.r_[a, b] + 20.0), U)
    assert got["kind"] is None and got["line_residual"] > X.EXACT and got["circle_residual"] > X.EXACT


def test_the_four_corners_of_an_isosceles_trapezoid_are_a_circle():
    # (any isosceles trapezoid is cyclic: a caller reading a profile must rule it out itself, as a thread profile's
    # no-overhang rule does; the function only says what the points hold)
    P = np.array([[0.0, 0.0], [1.0, 2.0], [2.0, 2.0], [3.0, 0.0]]) + 20.0
    assert X.fit_chain(P, U)["kind"] == "circle"


def test_points_in_two_columns_are_taken_as_lying_in_a_plane():
    P = arc((20.0, 20.0, 0.0), 3.0, 0.0, 2.0, 8)
    a, b = X.fit_chain(P[:, :2], U), X.fit_chain(P, U)
    assert a["kind"] == b["kind"] == "circle" and a["radius"] == pytest.approx(b["radius"])


def test_a_closed_chain_is_a_whole_circle_never_a_line():
    P = arc((20.0, 20.0, 20.0), 4.0, 0.0, 2 * math.pi, 25)[:-1]
    got = X.fit_chain(rounded(P), U, closed=True)
    assert got["kind"] == "circle" and got["span"] == pytest.approx(2 * math.pi)
    assert X.fit_chain([[20.0, 0, 0], [21.0, 0, 0], [22.0, 0, 0]], U, closed=True)["kind"] != "line"


def test_u_must_be_given():
    with pytest.raises(ValueError):
        X.fit_chain([[0.0, 0, 0], [1.0, 0, 0]], 0.0)


CHAINS = {
    "line": lambda: rounded(np.outer(np.linspace(0, 2, 6), [1.0, 2.0, 2.0]) + 20.0),
    "two points": lambda: np.array([[20.0, 20.0, 20.0], [21.0, 22.0, 20.5]]),
    "arc": lambda: rounded(arc((20.0, 21.0, 22.0), 2.5, 0.1, 1.9, 12, normal=(0.3, -1, 2))),
    "arc off its plane": lambda: arc((20.0, 20.0, 20.0), 6.0, 0.0, 1.5, 10) + np.r_[[[0, 0, 0]] * 4, [[0, 0, 5 * U]], [[0, 0, 0]] * 5],
    "corner": lambda: rounded(np.r_[np.outer(np.linspace(0, 1, 4), [1.0, 0, 0]),
                                    np.outer(np.linspace(0, 1, 4)[1:], [0.0, 1.0, 0]) + [1.0, 0, 0]] + 20.0),
    "three on an arc": lambda: arc((20.0, 20.0, 20.0), 5.0, 0.0, 1.0, 3),
}


def _turn(P):
    a, b = 0.7, -1.1
    Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    return P @ (Rx @ Rz).T


WRITINGS = {
    "as written": lambda P, u: (P, u),
    "mirrored": lambda P, u: (P * [-1.0, 1.0, 1.0], u),
    "reversed": lambda P, u: (P[::-1], u),
    "reordered": lambda P, u: (P[np.random.default_rng(5).permutation(len(P))], u),
    "turned": lambda P, u: (_turn(P), u),
    "x1000": lambda P, u: (P * 1000.0, u * 1000.0),
    "x1/1000": lambda P, u: (P / 1000.0, u / 1000.0),
}


@pytest.mark.parametrize("chain", sorted(CHAINS))
def test_decisions_do_not_depend_on_how_the_chain_is_written(chain):
    P0 = CHAINS[chain]()
    base = X.fit_chain(P0, U)
    for name, w in WRITINGS.items():
        P, u = w(P0, U)
        got = X.fit_chain(P, u)
        assert (got["kind"], got["claim"], got["exact"]) == (base["kind"], base["claim"], base["exact"]), (chain, name)
        if base["residual"] is not None:
            # (a rounding is a rounding at any size: the residual in u agrees well inside the decision's margin)
            assert got["residual"] == pytest.approx(base["residual"], abs=0.05), (chain, name)
        for key in ("radius_unc", "centre_unc", "point_unc"):
            if key in base:
                assert got[key] / u == pytest.approx(base[key] / U, rel=0.05), (chain, name, key)
        for key in ("normal_unc", "direction_unc"):
            if key in base:
                assert got[key] == pytest.approx(base[key], rel=0.05), (chain, name, key)


def _unit(rng):
    v = rng.normal(size=3)
    return v / np.linalg.norm(v)


@pytest.mark.parametrize("span", [0.2, 0.5, 1.5, 2 * math.pi])
def test_the_uncertainties_hold_when_a_circle_is_rounded(span):
    # (a known circle anywhere against the grid, rounded as a file rounds it: the fitted radius, centre and normal must
    # each lie within its bound in every trial; 0.2 rad is the shortest kind of rim met on ABC's exports, 11.4 degrees)
    rng = np.random.default_rng(int(span * 1000))
    r = 6.0
    closed = span == 2 * math.pi
    n = max(4, int(math.ceil(span / 0.05)) + 1)
    for _ in range(100):
        nrm = _unit(rng)
        centre = 20.0 + rng.uniform(0.0, 1.0, 3)
        a0 = rng.uniform(0.0, 2 * math.pi)
        P = arc(centre, r, a0, a0 + span, n, normal=nrm)
        if closed:
            P = P[:-1]
        got = X.fit_chain(rounded(P), U, closed=closed)
        assert got["kind"] == "circle"
        assert abs(got["radius"] - r) <= got["radius_unc"]
        dc = got["centre"] - centre
        assert np.linalg.norm(dc - (dc @ nrm) * nrm) <= got["centre_unc"]
        tilt = math.acos(min(1.0, abs(float(got["normal"] @ nrm))))
        assert tilt <= got["normal_unc"] + 1e-12


def test_a_shorter_arc_is_less_certain():
    rng = np.random.default_rng(3)
    unc = []
    for span in (2.0, 0.8, 0.3):
        n = int(math.ceil(span / 0.05)) + 1
        got = X.fit_chain(rounded(arc((20.3, 20.7, 20.1), 6.0, 0.4, 0.4 + span, n, normal=_unit(rng))), U)
        unc.append(got["radius_unc"])
    assert unc[0] < unc[1] < unc[2]


def test_the_uncertainties_hold_when_a_line_is_rounded():
    rng = np.random.default_rng(11)
    for _ in range(100):
        t = _unit(rng)
        start = 20.0 + rng.uniform(0.0, 1.0, 3)
        P = start + np.outer(np.linspace(0.0, rng.uniform(0.5, 5.0), int(rng.integers(3, 12))), t)
        got = X.fit_chain(rounded(P), U)
        assert got["kind"] == "line"
        tilt = math.acos(min(1.0, abs(float(got["direction"] @ t))))
        assert tilt <= got["direction_unc"] + 1e-12
        w = got["point"] - start
        assert np.linalg.norm(w - (w @ t) * t) <= got["point_unc"]
