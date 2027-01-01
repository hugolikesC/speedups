"""Plan extra ticket desk work and feeder pickups for a scenic railway."""

from random import Random


def _tickets(seed):
    draw = Random(2 * seed).randint
    peak = draw(5, 13)
    crest = draw(20, 37)
    spare = draw(6, 18)
    setup = draw(4, 11)
    per_ticket = draw(1, 3)
    return peak, crest, spare, setup, per_ticket


def curve(seed, n):
    """Count staff minutes to rebook riders beyond the seats left on each train."""
    peak, crest, spare, setup, per_ticket = _tickets(seed)
    margin = crest - spare
    delta = ("-", "x", peak)
    overflow = ("-", margin, ("*", delta, delta))
    work = ("+", setup, ("*", per_ticket, overflow))
    return n, ("if", ">", -1, 2 * peak, margin - peak * peak, work, 0)


def curve_direct(seed, n):
    """Open the extra desk only when walk-up demand exceeds spare seats."""
    peak, crest, spare, setup, per_ticket = _tickets(seed)
    minutes = 0
    for departure in range(n):
        walkups = max(0, crest - (departure - peak) ** 2)
        if walkups > spare:
            minutes += setup + (walkups - spare) * per_ticket
    return minutes


def _pickups(seed):
    draw = Random(2 * seed + 1).randint
    initial = draw(11, 47)
    growth = draw(1, 6)
    seats = draw(12, 28)
    gap = 2 * draw(2, 6)
    return initial, growth, seats, gap


def rounded(seed, n):
    """Sum passenger waiting minutes for successive, larger groups of arrivals."""
    initial, growth, seats, gap = _pickups(seed)
    half_gap = gap // 2
    # With y full shuttles the remaining riders leave after y gaps.
    linear = half_gap * (2 * initial - seats)
    cross = gap * growth
    square = -half_gap * seats
    return n, growth, initial, seats, (0, 0, linear, 0, cross, square, 0, 0, 0, 0)


def rounded_direct(seed, n):
    """Each train gets a fresh shuttle queue with the first pickup immediate."""
    initial, growth, seats, gap = _pickups(seed)
    minutes = 0
    for train in range(n):
        riders = initial + train * growth
        full, remaining = divmod(riders, seats)
        full_wait = gap * full * (full - 1) // 2
        minutes += seats * full_wait + remaining * full * gap
    return minutes
