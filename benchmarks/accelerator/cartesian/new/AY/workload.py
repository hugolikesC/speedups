"""Squared coverage error of a standard marine paint kit across pontoon jobs."""

from random import Random


def _pontoon(rng):
    # Dimensions in decimetres and masked bottom fittings in square decimetres.
    length = rng.randint(48, 64)
    beam = length // 3 + rng.randint(1, 5)
    side = 3 + beam // 10 + rng.randrange(2)
    masked = rng.randint(2, 8) * rng.randint(2, 5)
    return length, beam, side, masked


def _trial(rng):
    # A more absorbent roller retains more paint and lays down a thicker film.
    roller = rng.randrange(5)
    fill = 5000 + rng.randint(-30, 30)
    residue = 100 + 35 * roller + rng.randint(-15, 15)
    spread = 910 - 35 * roller + rng.randint(-15, 15)
    stripe = rng.choice((1, 1, 1, 2))
    return fill, residue, spread, stripe


def _formula():
    length, beam, side, masked = (("col", 0, k) for k in range(4))
    fill, residue, spread, stripe = (("col", 1, k) for k in range(4))

    perimeter = ("*", 2, ("+", length, beam))
    bottom = ("-", ("*", length, beam), masked)
    shell = ("+", bottom, ("*", perimeter, side))
    demand = ("+", ("*", 2, shell), ("*", perimeter, stripe))

    # Millilitres times square decimetres per litre gives thousandths of dm².
    supply = ("*", ("-", fill, residue), spread)
    gap = ("-", supply, ("*", 1000, demand))
    return "*", gap, gap


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected an integer from 1 through 8192")
    rng = Random(seed)
    hulls = tuple(_pontoon(rng) for _ in range(n))
    trials = tuple(_trial(rng) for _ in range((n + 1) // 2))
    return (hulls, trials), _formula()
