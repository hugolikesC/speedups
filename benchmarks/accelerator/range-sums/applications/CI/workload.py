"""Total onboard seconds for every contiguous ride on a local train."""


def generate(seed, n):
    first_run = 90 + 15 * (seed & 7)
    half_increment = 2 + ((seed >> 3) & 3)
    dwell = 20 + 5 * ((seed >> 5) & 7)

    last = ("var", 0)
    first = ("var", 1)
    stops = ("-", last, first)
    legs = ("+", stops, 1)
    mean_run = ("+", first_run, ("*", half_increment, ("+", first, last)))
    expr = ("+", ("*", legs, mean_run), ("*", dwell, stops))
    return ((n,), (1, 1)), expr


def direct(bounds, expr):
    ((n,), (offset, coefficient)) = bounds
    _, riding, stationary = expr
    _, first_run, increment_term = riding[2]
    half_increment = increment_term[1]
    dwell = stationary[1]
    total = 0
    for last in range(n):
        for first in range(offset + coefficient * last):
            stops = last - first
            total += (stops + 1) * (first_run + half_increment * (first + last)) + dwell * stops
    return total
