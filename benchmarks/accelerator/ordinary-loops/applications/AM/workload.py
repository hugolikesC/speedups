"""Price backup van seats at a shuttle and ferry interchange.

The shuttle desk books ahead by rounding to the nearest departure, with
ties rounded up. The ferry desk counts only departures already made.
While bookings lead sailings, a van holds seats for the transfer. Each
seat costs base cents for the first minute and rise cents more each
subsequent minute of the hold.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    headway = rng.randint(5, 9)
    advance = headway // 2
    # Spread a small docking allowance over the scheduled ferry trips.
    # Even a short observation uses at least one complete timetable slot.
    allowance = rng.randint(1, 2)
    trips = max(1, (n - allowance) // headway)
    span = headway * trips + allowance
    seats = rng.randint(6, 16)
    base = rng.randint(3, 8)
    rise = rng.randint(1, 3)
    return n, headway, advance, trips, span, seats, base, rise


def total(minutes, headway, advance, trips, span, seats, base, rise):
    cents = 0
    for minute in range(minutes):
        if (minute + advance) // headway > (trips * minute) // span:
            cents += seats * (
                base + rise * (minute + advance - headway * ((minute + advance) // headway))
            )
    return cents


def check(minutes, headway, advance, trips, span, seats, base, rise):
    # Price each reservation as an arithmetic progression. The matching
    # ferry clears it on the first whole minute at or after sailing.
    cost = 0
    booking = 0
    for start in range(headway - advance, minutes, headway):
        booking += 1
        cleared = (booking * span + trips - 1) // trips
        held = max(0, min(minutes, start + headway, cleared) - start)
        cost += seats * (base * held + rise * held * (held - 1) // 2)
    return cost
