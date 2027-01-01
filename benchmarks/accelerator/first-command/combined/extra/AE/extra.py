"""Plan rental skate supplies and lobby admission times for an ice rink."""

import random as _random


def _skates(seed):
    rng = _random.Random(2 * seed)
    stock = rng.randint(45, 95)
    peak = stock + rng.randint(6, 36)
    day = rng.randint(5, 13)
    drop = rng.randint(1, 3)
    holding = rng.randint(4, 15)
    delivery = rng.randint(1200, 3500)
    rental = rng.randint(150, 450)
    return stock, peak, day, drop, holding, delivery, rental


def curve(seed, n):
    """Budget cents for stocked skates and daily overflow rentals at a holiday peak."""
    stock, peak, day, drop, holding, delivery, rental = _skates(seed)
    # Group demand falls by drop times the squared distance from peak day.
    # Exactly enough stock avoids both the van and the extra rental fees.
    offset = ("-", "x", day)
    shortage = ("-", peak - stock, ("*", drop, ("*", offset, offset)))
    charge = ("+", delivery, ("*", rental, shortage))
    overflow = ("if", ">", -drop, 2 * drop * day,
                peak - stock - drop * day * day, charge, 0)
    return n, ("+", stock * holding, overflow)


def curve_direct(seed, n):
    """Bill the rink once per delivery and once per extra pair that day."""
    stock, peak, day, drop, holding, delivery, rental = _skates(seed)
    total = 0
    for date in range(n):
        requested = max(0, peak - drop * (date - day)**2)
        total += stock * holding
        if requested > stock:
            total += delivery + rental * (requested - stock)
    return total


def _gate(seed):
    rng = _random.Random(2 * seed + 1)
    interval = 60 * rng.randint(2, 10)
    first = rng.randrange(interval)
    spacing = rng.randint(7, 35)
    return interval, first, spacing


def rounded(seed, n):
    """Sum squared lobby waits in seconds to compare admission schedules."""
    d, first, a = _gate(seed)
    # The gate admits everyone waiting at each opening. Rounding arrival
    # up gives the opening number y, including the current one on a tie.
    # Expand (d*y - first - a*x)^2 to give long waits extra weight.
    c = (first * first, 2 * first * a, -2 * first * d,
         a * a, -2 * a * d, d * d, 0, 0, 0, 0)
    return n, a, first + d - 1, d, c


def rounded_direct(seed, n):
    """Score each reserved skater's wait until the next opening."""
    interval, arrival, spacing = _gate(seed)
    total = 0
    for _ in range(n):
        since_opening = arrival % interval
        if since_opening:
            wait = interval - since_opening
            total += wait * wait
        arrival += spacing
    return total
