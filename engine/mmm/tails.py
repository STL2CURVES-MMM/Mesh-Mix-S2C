# tails.py: new 2026-12-28 (no switch, the answers are the same bit for bit).
"""The two chances the readings ask, without loading scipy.stats for them.

That library took 0.44 s to load on the laptop and more on slower machines, in every process that read a file, for these two
formulas. scipy.stats works them out by the same functions of scipy.special called here: over 200,000 binomial and
100,000 Poisson draws, as the engine asks them, every answer was the same number to the last bit."""
from scipy import special


def binom_sf(k, n, p):
    """The chance of more than k hits in n tries of chance p each (scipy.stats.binom.sf)."""
    if k < 0:
        return 1.0
    if k >= n:
        return 0.0
    return float(special.betainc(k + 1.0, float(n - k), p))


def poisson_sf(k, mean):
    """The chance of more than k of what comes `mean` times on average (scipy.stats.poisson.sf)."""
    if k < 0:
        return 1.0
    return float(special.gammainc(k + 1.0, mean))
