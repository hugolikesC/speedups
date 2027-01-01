"""Exact skate rental costs and squared lobby waits for a rink."""

from math import gcd, isqrt


def _squares(start, step, count):
    """Sum squares along an arithmetic progression, including signed values."""
    last = start + (count - 1) * step
    return (count * start * last
            + step * step * count * (count - 1) * (2 * count - 1) // 6)


def solve_curve(data):
    n, tree = data
    _, holding, overflow = tree
    _, delivery, rental = overflow[5]
    _, rate, shortage = rental
    _, gap, decline = shortage
    _, drop, square = decline
    day = square[1][2]  # Both factors are x minus the peak day.

    # A van is needed only when drop times the squared offset is below gap.
    radius = isqrt((gap - 1) // drop)
    start = max(-day, -radius)
    stop = min(n - day, radius + 1)
    total = n * holding
    if stop <= start:
        return total
    days = stop - start
    pairs = days * gap - drop * _squares(start, 1, days)
    return total + delivery * days + rate * pairs


def solve_rounded(data):
    n, spacing, offset, interval, _ = data
    # The charge is the square of the wait until the next opening.
    # The ceiling offset includes interval - 1, and a tie costs zero.
    arrival = offset - interval + 1
    wait = (-arrival) % interval
    stride = gcd(interval, spacing)
    period = interval // stride
    cycles, left = divmod(n, period)

    # For a long prefix, subtract the shorter suffix from one more period.
    sign = 1
    if 2 * left > period:
        wait = (wait - spacing * left) % interval
        cycles += 1
        left = period - left
        sign = -1

    # One period visits every wait congruent to the first modulo stride once.
    total = cycles * _squares(wait % stride, stride, period) if cycles else 0
    # Between openings the wait falls by spacing. At most 35 seconds of
    # spacing and half a period left give at most 19 such runs.
    while left:
        run = min(left, wait // spacing + 1)
        total += sign * _squares(wait, -spacing, run)
        left -= run
        wait += interval - spacing * run
    return total
