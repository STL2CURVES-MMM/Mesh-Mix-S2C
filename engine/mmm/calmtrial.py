"""The calm net's trial turns, reckoned before they are solved (EFF_CALM_TRIALS, standing on; 2026-12-30, stl2curves merged engine).

Why: calmnet.calm_field cancels irregular points by trying quarter turns, one linear solve a trial and, on a body with holes, one more for each closed path
round a hole. Nearly all trials are thrown away: only how much the whole field would turn is read of them.

How: the field's angles t are linear in the turns asked for, and its turning E is a square of them. So for turns p + d

    E(p + d) = E(p) - 2 TURN (w left. d + reg t. y) + TURN^2 (d. w d - b. y - reg y. y),      b = D^T (w d),  L y = b

where left is the turn left now, L the factored matrix, D the differences across edges, w their weights and reg the hair that keeps L solvable. The last bracket
doesn't hang on p: it is worked out once for a path, and never again. For two paths together only products of what is known already are missing, so the paths
round holes cost one solve each for the whole search in place of one a trial. The last bracket is never negative, so a trial whose first term doesn't fall
can't help, and is passed over without any solve.

The answers stay those of before, to the last bit: a trial that is taken is solved as it always was, and where a comparison is closer than the rounding could
turn (NEAR), the trials are solved as before. Only the losers are never solved.
"""
import os

import numpy as np

ON = os.environ.get("EFF_CALM_TRIALS") == "1"
NEAR = 1e-7         # share of the field's turning: two figures closer than this are told apart by solving (see the test for how far the two ways of working one out agree)


class Unsure(Exception):
    """two figures too close to tell apart by reckoning"""


class Way:
    """Turns on a few edges, and what the field answers to them (worked out when first asked)."""

    def __init__(self, trials, at, much):
        self.trials, self.at, self.much = trials, at, much      # places among m.one, and how many quarter turns each
        self._y = None

    def bend(self):
        """the last bracket, for this way alone"""
        if self._y is None:
            fl, tr = self.trials.fl, self.trials
            wd = fl.w[self.at] * self.much
            self.b = np.zeros(fl.m.n)
            np.add.at(self.b, tr.g[self.at], wd)
            np.subtract.at(self.b, tr.f[self.at], wd)
            self._y = fl.lu.solve(self.b)
            tr.solves += 1
            self.own = float(wd @ self.much - self.b @ self._y - tr.reg * (self._y @ self._y))
        return self.own

    @property
    def y(self):
        self.bend()
        return self._y

    def back(self):
        """the same edges turned the other way: nothing new to solve"""
        self.bend()
        w = Way(self.trials, self.at, -self.much)
        w.b, w._y, w.own = -self.b, -self._y, self.own
        return w


class Trials:
    def __init__(self, fl):
        self.fl, m = fl, fl.m
        self.f, self.g = m.one // 3, m.twin[m.one] // 3
        self.place = np.full(3 * m.n, -1)
        self.place[m.one] = np.arange(len(m.one))
        self.reg = 1e-9 * fl.w.mean()           # (as in calmnet.Field)
        self.turn = np.pi / 2
        self.solves = 0
        self._edges = {}

    def now(self, t, left, E):
        """the field as it stands: what every trial from here on starts from"""
        self.t, self.E = t, E
        self.pull = self.fl.w * left[self.fl.m.one]

    def way(self, half, s):
        """s quarter turns over these half-edges, one after the other (as calm_field's turned)"""
        half = np.asarray(half)
        at = self.place[half]
        back = at < 0
        at = np.where(back, self.place[self.fl.m.twin[half]], at)
        at, i = np.unique(at, return_inverse=True)
        return Way(self, at, np.bincount(i, np.where(back, -s, s), len(at)))

    def edge(self, h, s):
        """one half-edge (kept: the same edges are asked in every round)"""
        k = int(h), int(s)
        if k not in self._edges:
            self._edges[k] = self.way([k[0]], s)
        return self._edges[k]

    def fall(self, way):
        """the first term, but for the hair's part"""
        return -2 * self.turn * float(self.pull[way.at] @ way.much)

    def alone(self, way):
        """the whole field's turning with this way turned"""
        return self.E + self.fall(way) - 2 * self.turn * self.reg * float(self.t @ way.y) + self.turn ** 2 * way.bend()

    def cross(self, x, y):
        """what two ways turned together add to the sum of their figures"""
        both = np.zeros(len(self.fl.w))
        both[x.at] = x.much
        w = float((both[y.at] * self.fl.w[y.at]) @ y.much)
        return 2 * self.turn ** 2 * (w - float(x.b @ y.y) - self.reg * float(x.y @ y.y))

    def below(self, a, b):
        """a < b, or Unsure"""
        if abs(a - b) <= NEAR * max(abs(self.E), abs(a), abs(b)):
            raise Unsure
        return a < b

    def helps(self, way, limit):
        """Whether this way brings the turning under limit. The first term is asked first: it costs nothing, and the rest can only add to it."""
        if self.E + self.fall(way) > limit + NEAR * abs(self.E):
            return False
        return self.below(self.alone(way), limit)

    def least(self, ways):
        """The way with the least turning: (its place, the figure); Unsure where the two least are too close."""
        E = [self.alone(w) for w in ways]
        o = np.argsort(E, kind="stable")
        if len(o) > 1:
            self.below(E[o[0]], E[o[1]])
        return int(o[0]), E[o[0]]

    def with_loops(self, way, loops):
        """A way with each loop added that makes the field turn less than what stands before it, in their order: (the places of the loops taken, the figure)."""
        E, took = self.alone(way), []
        for i, r in enumerate(loops):
            E2 = E + self.alone(r) - self.E + self.cross(way, r) + sum(self.cross(loops[k], r) for k in took)
            if self.below(E2, E):
                E = E2
                took.append(i)
        return took, E
