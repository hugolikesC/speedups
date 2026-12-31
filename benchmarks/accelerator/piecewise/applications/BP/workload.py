"""Booked dispatch capacity and waiting charges for a parcel depot."""

from random import Random


def _quantity(value):
    """Represent a large order count with small integer leaves."""
    if value <= 1_000_000:
        return value
    high, low = divmod(value, 1_000_000)
    scaled = ("*", _quantity(high), 1_000_000)
    return ("+", scaled, low) if low else scaled


def generate(seed, n):
    rng = Random(seed)
    first = rng.randint(8, 24)
    pairs = rng.randint(1, 3)
    full = n * rng.randint(38, 55) // 100
    residue = rng.choice((0, rng.randint(1, first)))
    orders = full * (first + pairs * (full - 1)) + residue
    deadline = n * rng.randint(17, 30) // 100

    dispatch_fee = rng.randint(90, 240)
    slot_fee = rng.randint(3, 8)
    regular = rng.randint(1, 4)
    late = regular + rng.randint(3, 9)

    # Through k waves, capacity is k * (first + pairs * (k - 1)).
    # Book wave x only if the first x waves leave some parcels behind.
    capacity = ("+", first, ("*", 2 * pairs, "x"))
    cost = ("+", dispatch_fee, ("*", slot_fee, capacity))
    booked = ("if", ">", -pairs, pairs - first, orders, cost, 0)

    # Waiting is charged after serving wave x, one wave later than booking.
    served = ("*", ("+", "x", 1), ("+", first, ("*", pairs, "x")))
    remaining = ("-", _quantity(orders), served)
    waiting = ("if", ">", -pairs, -first - pairs, orders - first, remaining, 0)
    rate = ("if", ">=", 0, 1, -deadline, late, regular)
    return n, ("+", booked, ("*", waiting, rate))


def direct(n, expr):
    _, booked, penalties = expr
    outstanding = booked[4]
    _, dispatch_fee, reservation = booked[5]
    _, slot_fee, capacity = reservation
    spaces, increase = capacity[1], capacity[2][1]
    rate = penalties[2]
    deadline, late, regular = -rate[4], rate[5], rate[6]

    if outstanding == 0:
        return 0
    total = 0
    for wave in range(n):
        total += dispatch_fee + slot_fee * spaces
        outstanding -= spaces
        if outstanding <= 0:
            break
        total += outstanding * (regular if wave < deadline else late)
        spaces += increase
    return total
