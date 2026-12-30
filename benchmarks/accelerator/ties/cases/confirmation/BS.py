"""Select early achievements from a board game award history."""

from random import Random


TITLE = "Board game bronze badges by unlock round"
DESCRIPTION = "A board game gallery sorts a bronze-only award log by ascending tier and unlock round, keeping newer awards first on ties."

_BADGES = ("First Bridge", "Market Circuit", "Twin Towers", "Harbor Link",
           "Trade Route", "Full Workshop", "Grand Junction", "Open Road")


def make(n, seed):
    rng = Random(seed)
    # The descending tier export contains only bronze (tier 1), so award
    # numbers still run from newest to oldest across the entire log.
    return tuple((1, rng.randint(1, 12), award, rng.choice(_BADGES))
                 for award in range(n, 0, -1))


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return min(20, n)
