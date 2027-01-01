"""Total night surcharges paid to a bus operator in whole dollars.

The line runs around the clock. Departures are spaced in half-hour slots,
with the first offset measured from 22:00. A negative offset starts earlier.
The surcharge applies from 22:00 up to, but excluding, the morning cutoff.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    spacing = rng.randint(1, 4)
    first = rng.randint(-20, 23)
    night_slots = rng.randint(12, 16)
    surcharge = rng.randint(8, 24)
    return n, spacing, first, night_slots, surcharge


def total(n, spacing, first, night_slots, surcharge):
    total = 0
    for i in range(n):
        if (spacing * i + first) % 48 < night_slots:
            total += surcharge
    return total


def check(n, spacing, first, night_slots, surcharge):
    # Track minutes on a midnight-based clock and count qualifying departures.
    minute = 22 * 60 + first * 30
    if minute >= 24 * 60:
        minute -= 24 * 60
    cutoff = night_slots * 30 - 2 * 60  # Two hours precede midnight.
    departures = 0
    for _ in range(n):
        if minute >= 22 * 60 or minute < cutoff:
            departures += 1
        minute += spacing * 30
        if minute >= 24 * 60:
            minute -= 24 * 60
    return departures * surcharge
