"""Onboard time for all contiguous rides along one bus corridor."""


def generate(seed, n):
    """Return the loops and journey time expression for n consecutive legs."""
    # The timetable catalogue uses an even increase in seconds per leg.
    code, running_band = divmod(seed * 73, 8)
    code, congestion = divmod(code, 5)
    _, stop_band = divmod(code, 5)
    first_seconds = 60 + 10 * running_band
    half_increase = 1 + congestion
    dwell = 15 + 5 * stop_band

    last = ("var", 0)
    first = ("var", 1)
    intermediate = ("-", last, first)
    legs = ("+", intermediate, 1)
    mean_seconds = ("+", first_seconds, ("*", half_increase, ("+", last, first)))
    seconds = ("+", ("*", legs, mean_seconds), ("*", dwell, intermediate))
    return ((n,), (1, 1)), seconds


def direct(bounds, expr):
    """Accumulate one duration per boarding and alighting pair."""
    _, running, waiting = expr
    _, first_seconds, ramp = running[2]
    half_increase = ramp[1]
    dwell = waiting[1]
    leg_count = bounds[0][0]
    offset, slope = bounds[1]
    total = 0
    for last in range(leg_count):
        for first in range(offset + slope * last):
            intermediate = last - first
            mean_seconds = first_seconds + half_increase * (last + first)
            total += (intermediate + 1) * mean_seconds + dwell * intermediate
    return total
