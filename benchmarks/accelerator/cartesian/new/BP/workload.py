"""Scrap mass for canvas tote panels arranged three across the fabric."""

from random import Random


def _stock(rng):
    width = rng.choice((1450, 1500, 1520, 1550)) + rng.randint(-4, 4)
    gsm = rng.choice((220, 240, 280, 320))
    edge = 10 if gsm <= 240 else 14
    left = edge + rng.randrange(5)
    right = edge + rng.randrange(5)
    return left, width - left - right, right, gsm


def _panel(rng):
    width = 5 * rng.randint(76, 88)
    body = width + rng.choice((-70, -30, 0, 30, 60))
    hem = rng.choice((25, 30, 40))
    notch = rng.choice((25, 35, 45, 50))
    return width, body, hem, notch


def _order(rng):
    # Plies are paired face to face. Only the final row may be incomplete.
    rows = rng.randint(1, 20)
    last = rng.choice((1, 2, 3, 3, 3))
    plies = 2 * rng.randint(1, 7)
    lays = rng.choice((1, 1, 1, 2, 3))
    return rows, last, plies, lays


def _cut(rng):
    lead = rng.randint(45, 80)
    tail = lead + rng.randint(-10, 10)
    gap = rng.randint(2, 8)
    strip = rng.choice((0, 25, 32, 40, 50))
    return lead, tail, gap, strip


def _scrap_mass():
    left, usable, right, gsm = (("col", 0, k) for k in range(4))
    width, body, hem, notch = (("col", 1, k) for k in range(4))
    rows, last, plies, lays = (("col", 2, k) for k in range(4))
    lead, tail, gap, strip = (("col", 3, k) for k in range(4))

    full_rows = ("-", rows, 1)
    pieces = ("+", ("*", 3, full_rows), last)
    height = ("+", body, hem)
    span = ("+", ("*", rows, height), ("*", full_rows, gap))
    roll_width = ("+", ("+", left, usable), right)
    gross = ("*", roll_width, ("+", span, ("+", lead, tail)))

    # Two square bottom corners are removed. A continuous strip alongside
    # the panels can be kept for binding, excluding both end trims.
    area = ("-", ("*", width, height), ("*", 2, ("*", notch, notch)))
    kept = ("+", ("*", pieces, area), ("*", strip, span))
    return ("*", ("-", gross, kept), ("*", gsm, ("*", plies, lays)))


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 to 8192 choices per table")
    rng = Random(seed)
    tables = tuple(tuple(draw(rng) for _ in range(n))
                   for draw in (_stock, _panel, _order, _cut))
    return tables, _scrap_mass()
