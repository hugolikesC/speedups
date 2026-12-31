"""Overnight storage of reclaimed paving pallets awaiting a recorded grade."""

from random import Random


NAMES = ("pending", "received", "graded", "pallet_days", "capacity", "today", "tomorrow", "third")
SOURCE = (
    "received += today\n"
    "graded += capacity\n"
    "pending += today - capacity\n"
    "pallet_days += pending\n"
    "today, tomorrow, third = tomorrow, third, today"
)


def generate(seed):
    rng = Random(seed)
    capacity = rng.randint(14, 26)
    shortfall = rng.randint(1, 6)
    change = rng.randint(-3, 3)
    excess = rng.randint(0, 5)
    loads = (capacity - shortfall, capacity + change, capacity + shortfall - change + excess)
    phase = rng.randrange(3)
    today, tomorrow, third = loads[phase:] + loads[:phase]

    # Carry the stock ledger forward and open a fresh storage statement.
    pending = rng.randint(2 * capacity, 4 * capacity)
    graded = rng.randint(50, 4500)
    received = graded + pending
    return pending, received, graded, 0, capacity, today, tomorrow, third


def direct(state, ticks):
    pending, received, graded, pallet_days, capacity, today, tomorrow, third = state
    for _ in range(ticks):
        received += today
        graded += capacity
        pending += today - capacity
        pallet_days += pending
        today, tomorrow, third = tomorrow, third, today
    return pending, received, graded, pallet_days, capacity, today, tomorrow, third
