"""Overflow parking and baggage transfer at a passenger ferry terminal."""

from random import Random as _Random


def _cars(seed):
    # Minute of the rush peak, cars above normal capacity at the peak,
    # drop per squared minute away from the peak, and overflow spaces.
    rng = _Random(seed)
    return rng.randint(6, 16), rng.randint(25, 75), rng.randint(1, 2), rng.randint(8, 24)


def curve(seed, n):
    """Count occupied car-minutes in the overflow lot during a sailing rush."""
    peak, excess, drop, spaces = _cars(seed)
    # The queue above normal capacity is excess - drop*(x - peak)**2.
    a, b, c = -drop, 2 * drop * peak, excess - drop * peak**2
    delta = ("-", "x", peak)
    queue = ("-", excess, ("*", drop, ("*", delta, delta)))
    return n, ("if", "<=", a, b, c, 0,
               ("if", ">=", a, b, c - spaces, spaces, queue))


def curve_direct(seed, n):
    """Cars beyond the overflow limit are diverted to another lot."""
    peak, excess, drop, spaces = _cars(seed)
    total = 0
    for minute in range(n):
        waiting = excess - drop * (minute - peak)**2
        if waiting > 0:
            total += min(waiting, spaces)
    return total


def _bags(seed):
    rng = _Random(seed)
    capacity = rng.randint(16, 40)
    return rng.randrange(capacity), rng.randint(3, 13), capacity


def rounded(seed, n):
    """Sum bag-minutes on the dock after dispatching full carts each minute."""
    initial, rate, capacity = _bags(seed)
    # Minute zero includes the first intake. Each of y carts takes capacity bags.
    first = initial + rate
    return n, rate, first, capacity, (first, rate, -capacity, 0, 0, 0, 0, 0, 0, 0)


def rounded_direct(seed, n):
    """A minute brings fewer bags than one cart holds, so at most one leaves."""
    waiting, rate, capacity = _bags(seed)
    total = 0
    for _ in range(n):
        waiting += rate
        if waiting >= capacity:
            waiting -= capacity
        total += waiting
    return total
