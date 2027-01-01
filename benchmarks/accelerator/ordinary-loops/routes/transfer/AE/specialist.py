"""Count simultaneous departures by solving for the later service's index."""

from math import gcd


def total(bus_first, bus_stop, bus_gap, tram_first, tram_stop, tram_gap):
    # Use the later start as index zero. Both closing minutes are exclusive.
    start, gap = bus_first, bus_gap
    other, step = tram_first, tram_gap
    if other > start:
        start, other = other, start
        gap, step = step, gap
    span = min(bus_stop, tram_stop) - start
    if span <= 0:
        return 0
    if gap == step == 1:
        return span

    # At index k, start + gap*k must equal other modulo step.
    # Divide out the common factor to get one residue per period.
    delta = other - start
    common = gcd(gap, step)
    if delta % common:
        return 0
    last = (span - 1) // gap
    period = step // common
    if period == 1:
        return last + 1
    first = (delta // common) * pow(gap // common, -1, period) % period

    # If first exceeds last the quotient is -1, giving zero matches.
    return 1 + (last - first) // period
