"""Passenger delay and fleet recovery time for a town bus dispatch board."""

from random import Random as _Random


def _diversion(seed):
    rng = _Random(2 * seed)
    first = rng.randint(1, 6)
    last = first + rng.randint(2, 7)
    marshal = rng.randint(first + 1, last)
    normal = rng.randint(9, 24)
    peak = normal + rng.randint(15, 29)
    initial = rng.randint(18, 35)
    buildup = rng.randint(3, 14)
    managed = rng.randint(5, 15)
    return first, last, marshal, normal, peak, initial, buildup, managed


def curve(seed, n):
    """Passenger-seconds lost at a diversion across n departures."""
    first, last, marshal, normal, peak, initial, buildup, managed = _diversion(seed)
    # A school release fills buses from departure first through last.
    riders = ("if", "<=", 1, -first-last, first*last, peak, normal)
    # Queues grow until an assigned marshal starts directing the buses.
    delay = ("if", "<", 0, 1, -marshal, ("+", initial, ("*", buildup, "x")), managed)
    return n, ("*", riders, delay)


def curve_direct(seed, n):
    """Charge each passenger the delay of their departure."""
    first, last, marshal, normal, peak, initial, buildup, managed = _diversion(seed)
    total = 0
    for trip in range(n):
        aboard = peak if first <= trip <= last else normal
        seconds = initial + buildup * trip if trip < marshal else managed
        total += aboard * seconds
    return total


def _service(seed):
    rng = _Random(2 * seed + 1)
    circuit = rng.randint(1800, 5400)
    extra = rng.randint(7, 43)
    headway = 60 * rng.randint(4, 15)
    return circuit, extra, headway


def rounded(seed, n):
    """Total spare vehicle-seconds across n possible circuit times."""
    circuit, extra, headway = _service(seed)
    # At a fixed headway, round the circuit up to whole bus slots.
    # Each of y buses waits y*headway - circuit - extra*x seconds
    # before its next departure. Count one return per bus per scenario.
    c = (0, 0, -circuit, 0, -extra, headway, 0, 0, 0, 0)
    return n, extra, circuit + headway - 1, headway, c


def rounded_direct(seed, n):
    """Assign the smallest feasible fleet and total its terminal waits."""
    circuit, extra, headway = _service(seed)
    total = 0
    for scenario in range(n):
        duration = circuit + extra * scenario
        slots, leftover = divmod(duration, headway)
        buses = slots + (leftover != 0)
        total += buses * (buses * headway - duration)
    return total
