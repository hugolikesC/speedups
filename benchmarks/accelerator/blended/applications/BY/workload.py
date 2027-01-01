"""Budget ferry departures and waiting vouchers in whole dollars.

Day x has a growing batch of group tickets ready for the first departure.
Each sailing has a fixed number of group spaces. Full boats leave first.
Each group earns a voucher for every departure it has to wait through.

Peak season raises the cost per sailing, including both boundary dates.
Crews earn overtime beyond the regular daily schedule. Some ports also
charge a single opening fee on days that need the late shift.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    capacity = 2 * rng.randint(7, 14)
    initial = rng.randint(6, capacity)
    growth = rng.randint(1, 3)
    # Round the number of sailings up, including a partial last boat.
    offset = initial + capacity - 1

    start = rng.randint(14, 40)
    end = start + rng.randint(60, 105)
    normal = rng.randint(120, 210)
    peak = normal + rng.randint(20, 55)
    price = ("if", "x", "<=", 1, -(start + end), start * end, peak, normal)
    departures = ("*", price, "y")

    # After boat j leaves, tickets - j*capacity groups are still waiting.
    # Sum across the first y-1 departures. Capacity is always even.
    tickets = ("+", initial, ("*", growth, "x"))
    waiting = ("*", ("-", "y", 1), ("-", tickets, ("*", capacity // 2, "y")))
    vouchers = ("*", rng.randint(1, 4), waiting)

    regular = rng.randint(3, 6)
    overtime = ("*", rng.randint(25, 60), ("-", "y", regular))
    late = 0
    if rng.randrange(2):
        cutoff = regular + rng.randint(2, 4)
        late = ("if", "y", ">", 0, 1, -cutoff, rng.randint(70, 145), 0)
    crew = ("if", "y", ">", 0, 1, -regular, ("+", overtime, late), 0)

    return n, growth, offset, capacity, ("+", ("+", departures, vouchers), crew)


def direct(n, a, b, d, expr):
    """Charge full boats and leftover groups separately for each day."""
    _, daily, crew = expr
    _, departures, vouchers = daily
    _, _, _, _, v, w, peak, normal = departures[1]
    span = isqrt(v * v - 4 * w)
    start, end = (-v - span) // 2, (-v + span) // 2
    regular = -crew[5]
    _, overtime, late = crew[6]
    voucher_rate, overtime_rate = vouchers[1], overtime[1]
    groups = b - d + 1
    total = 0
    for day in range(n):
        full, remaining = divmod(groups, d)
        boats = full + (remaining > 0)
        total += boats * (peak if start <= day <= end else normal)
        # Groups on the full boats wait 0 through full-1 departures.
        waits = d * full * (full - 1) // 2 + remaining * full
        total += voucher_rate * waits
        if boats > regular:
            total += overtime_rate * (boats - regular)
            if late and boats > -late[5]:
                total += late[6]
        groups += a
    return total
