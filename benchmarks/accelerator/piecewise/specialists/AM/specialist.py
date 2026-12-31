"""Exact overtime cents for the warehouse overflow expression."""

from math import isqrt


def _first_above(growth, level):
    """First nonnegative day x with growth * x * (x + 1) > level."""
    return (isqrt(4 * (level // growth) + 1) + 1) // 2


def _rise(start, stop, gap, growth):
    """Uncapped pallets booked on the half-open interval."""
    delta = stop * (stop * stop - 1) - start * (start * start - 1)
    return gap * (stop - start) + growth * (delta // 3)


def solve(n, expr):
    _, _, growth, _, gap, charge, _ = expr
    first = _first_above(growth, -gap)
    if n <= first:
        return 0

    _, callout, labor = charge
    _, pallets, unit = labor
    _, minutes, rate = unit
    limit = pallets[6]
    change = -rate[4]
    old, new = rate[5], rate[6]

    # Equality with the booking limit already belongs to the capped part.
    stop = min(n, _first_above(growth, limit - 1 - gap))
    rising = _rise(first, stop, gap, growth)

    if change >= stop:
        # All days at the new rate are fully booked.
        weighted = old * (rising + limit * (change - stop))
        weighted += new * limit * (n - change)
    else:
        weighted = new * (rising + limit * (n - stop))
        if change > first:
            early = _rise(first, change, gap, growth)
            weighted -= (new - old) * early

    return callout * (n - first) + minutes * weighted
