"""Budget a locker clearance route and the handling of returns at the depot."""

from random import Random


def _shift(seed):
    """Minutes per visit, regular minutes left and two pay rates in cents per minute."""
    draw = Random(2 * seed).randint
    minutes = draw(4, 12)
    remaining = draw(15, 70)
    regular = 2 * draw(15, 30)
    return minutes, remaining, regular, regular * 3 // 2


def curve(seed, n):
    """Price equal locker visits, splitting the visit that crosses into overtime."""
    minutes, remaining, regular, overtime = _shift(seed)
    # Only the part of a crossing visit after the cutoff earns the premium.
    overrun = ("+", ("*", minutes, "x"), minutes - remaining)
    split = ("+", regular * minutes, ("*", overtime - regular, overrun))
    late = ("if", ">=", 0, minutes, -remaining, overtime * minutes, split)
    return n, ("if", "<=", 0, minutes, minutes - remaining, regular * minutes, late)


def curve_direct(seed, n):
    """Spend the remaining regular minutes as the courier completes each visit."""
    minutes, remaining, regular, overtime = _shift(seed)
    cents = 0
    for _ in range(n):
        if remaining >= minutes:
            cents += regular * minutes
            remaining -= minutes
        else:
            cents += remaining * regular + (minutes - remaining) * overtime
            remaining = 0
    return cents


def _depot(seed):
    """Initial parcel load, growth per wave, cage capacity and bay distances in cm."""
    draw = Random(2 * seed + 1).randint
    load = draw(6, 40)
    growth = draw(1, 9)
    capacity = draw(12, 30)
    first = draw(300, 1200)
    spacing = draw(90, 140)
    return load, growth, capacity, first, spacing


def rounded(seed, n):
    """Sum porter walking distances for growing waves of returned parcels.

    Each wave starts with empty bays. The porter parks each cage in the next
    bay and walks back to the loading point. A partial cage also needs a bay.
    """
    load, growth, capacity, first, spacing = _depot(seed)
    # With y cages the round trips cover twice the sum of y bay distances.
    c = (0, 0, 2 * first - spacing, 0, 0, spacing, 0, 0, 0, 0)
    return n, growth, load + capacity - 1, capacity, c


def rounded_direct(seed, n):
    """Pair the nearest and farthest bay distances for each wave of cages."""
    load, growth, capacity, first, spacing = _depot(seed)
    distance = 0
    for _ in range(n):
        full, loose = divmod(load, capacity)
        cages = full + (loose != 0)
        last = first + (cages - 1) * spacing
        distance += cages * (first + last)
        load += growth
    return distance
